#!/usr/bin/env python3
"""
参考文献撤稿与真实性四库联合核查工具 — 桌面图形界面入口 (适配 PyInstaller 单文件 EXE)
支持双击打开 GUI、直接拖拽文件/文件夹到 EXE 图标，以及 --cli 命令行模式。
"""

from __future__ import annotations

import json
import os
import queue
import sys
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from check_refs import SUPPORTED_EXTS, collect_input_files, main as cli_main
from refcheck import __version__
from refcheck.db_retraction_watch import RetractionWatchDB, get_app_dir
from refcheck.extractor import extract_document
from refcheck.pipeline import run_pipeline
from refcheck.reporter import build_excel_report, build_word_report
from refcheck.utils import DEFAULT_MAILTO, HttpClient

BRAND_GREEN = "#1F4E3D"
BRAND_GREEN_HOVER = "#163A2D"
BG_LIGHT = "#F6F8F7"
CARD_BG = "#FFFFFF"


class QueueStream:
    """Redirect print() stdout/stderr into a thread-safe queue for the Tk log widget."""

    def __init__(self, log_queue: queue.Queue[str]) -> None:
        self.log_queue = log_queue

    def write(self, msg: str) -> int:
        if msg:
            self.log_queue.put(msg)
        return len(msg)

    def flush(self) -> None:
        pass


class RefCheckerApp(tk.Tk):
    def __init__(self, initial_path: str = "") -> None:
        super().__init__()
        self.title(f"参考文献撤稿与真实性四库核查工具 v{__version__}")
        self.geometry("880x680")
        self.minsize(780, 600)
        self.configure(bg=BG_LIGHT)
        try:
            ico_candidate = get_app_dir() / "assets" / "app-icon.ico"
            if not ico_candidate.exists() and hasattr(sys, "_MEIPASS"):
                ico_candidate = Path(sys._MEIPASS) / "assets" / "app-icon.ico"
            if ico_candidate.exists():
                self.iconbitmap(str(ico_candidate))
        except Exception:
            pass

        self.log_queue: queue.Queue[str] = queue.Queue()
        self.is_running = False
        self.last_out_dir: Path | None = None
        self.last_xlsx: Path | None = None
        self.last_docx: Path | None = None

        self.var_input = tk.StringVar(value=initial_path)
        self.var_output = tk.StringVar(value="")
        self.var_proxy = tk.StringVar(value="")
        self.var_recursive = tk.BooleanVar(value=False)
        self.var_resume = tk.BooleanVar(value=True)
        self.var_skip_ctx = tk.BooleanVar(value=False)
        self.var_workers = tk.IntVar(value=8)

        self._build_ui()
        self._refresh_rw_status()
        self.after(100, self._poll_logs)

    def _build_ui(self) -> None:
        # Header banner
        header = tk.Frame(self, bg=BRAND_GREEN, height=68)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        tk.Label(
            header,
            text="参考文献撤稿与真实性四库联合核查工具",
            bg=BRAND_GREEN,
            fg="white",
            font=("Microsoft YaHei UI", 15, "bold"),
        ).pack(anchor="w", padx=18, pady=(10, 2))
        tk.Label(
            header,
            text="整合 PubMed · Crossref · OpenAlex · Retraction Watch | 支持 PDF / Word / TXT 单篇与批量核查",
            bg=BRAND_GREEN,
            fg="#D6EAE2",
            font=("Microsoft YaHei UI", 9),
        ).pack(anchor="w", padx=18)

        body = tk.Frame(self, bg=BG_LIGHT, padx=16, pady=12)
        body.pack(fill=tk.BOTH, expand=True)

        # Input / Output Card
        io_card = tk.LabelFrame(
            body,
            text=" 1. 选择待核查文档或文件夹 ",
            bg=CARD_BG,
            fg=BRAND_GREEN,
            font=("Microsoft YaHei UI", 10, "bold"),
            padx=12,
            pady=10,
        )
        io_card.pack(fill=tk.X, pady=(0, 10))

        # Row 1: Input
        r1 = tk.Frame(io_card, bg=CARD_BG)
        r1.pack(fill=tk.X, pady=3)
        tk.Label(r1, text="待查路径：", bg=CARD_BG, width=10, anchor="w", font=("Microsoft YaHei UI", 10)).pack(side=tk.LEFT)
        tk.Entry(r1, textvariable=self.var_input, font=("Microsoft YaHei UI", 10)).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        tk.Button(r1, text="选文件", width=8, command=self._pick_file).pack(side=tk.LEFT, padx=(0, 4))
        tk.Button(r1, text="选文件夹", width=9, command=self._pick_folder).pack(side=tk.LEFT)

        # Row 2: Output
        r2 = tk.Frame(io_card, bg=CARD_BG)
        r2.pack(fill=tk.X, pady=3)
        tk.Label(r2, text="输出目录：", bg=CARD_BG, width=10, anchor="w", font=("Microsoft YaHei UI", 10)).pack(side=tk.LEFT)
        tk.Entry(r2, textvariable=self.var_output, font=("Microsoft YaHei UI", 10)).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        tk.Button(r2, text="选目录", width=8, command=self._pick_output).pack(side=tk.LEFT)
        tk.Label(r2, text="（留空则在原文件同级目录自动生成）", bg=CARD_BG, fg="#666666", font=("Microsoft YaHei UI", 9)).pack(side=tk.LEFT, padx=(6, 0))

        # Row 3: Options & Proxy
        r3 = tk.Frame(io_card, bg=CARD_BG)
        r3.pack(fill=tk.X, pady=(6, 2))
        tk.Checkbutton(r3, text="递归扫描子文件夹", variable=self.var_recursive, bg=CARD_BG, font=("Microsoft YaHei UI", 9)).pack(side=tk.LEFT, padx=(0, 12))
        tk.Checkbutton(r3, text="断点续传缓存", variable=self.var_resume, bg=CARD_BG, font=("Microsoft YaHei UI", 9)).pack(side=tk.LEFT, padx=(0, 12))
        tk.Checkbutton(r3, text="跳过正文引文回扫", variable=self.var_skip_ctx, bg=CARD_BG, font=("Microsoft YaHei UI", 9)).pack(side=tk.LEFT, padx=(0, 16))

        tk.Label(r3, text="代理(可选)：", bg=CARD_BG, font=("Microsoft YaHei UI", 9)).pack(side=tk.LEFT)
        tk.Entry(r3, textvariable=self.var_proxy, width=22, font=("Consolas", 9)).pack(side=tk.LEFT)
        tk.Label(r3, text="默认直连，如用代理填 http://127.0.0.1:端口", bg=CARD_BG, fg="#777777", font=("Microsoft YaHei UI", 8)).pack(side=tk.LEFT, padx=(6, 0))

        # Action bar
        act_bar = tk.Frame(body, bg=BG_LIGHT)
        act_bar.pack(fill=tk.X, pady=(0, 10))

        self.btn_start = tk.Button(
            act_bar,
            text="▶ 开始四库联合核查",
            bg=BRAND_GREEN,
            fg="white",
            activebackground=BRAND_GREEN_HOVER,
            activeforeground="white",
            font=("Microsoft YaHei UI", 11, "bold"),
            padx=18,
            pady=6,
            relief=tk.FLAT,
            cursor="hand2",
            command=self._start_audit,
        )
        self.btn_start.pack(side=tk.LEFT)

        self.btn_update_rw = tk.Button(
            act_bar,
            text="↻ 在线更新撤稿库",
            font=("Microsoft YaHei UI", 10),
            padx=10,
            pady=5,
            command=self._update_rw_async,
        )
        self.btn_update_rw.pack(side=tk.LEFT, padx=(10, 0))

        self.lbl_rw = tk.Label(act_bar, text="", bg=BG_LIGHT, fg="#444444", font=("Microsoft YaHei UI", 9))
        self.lbl_rw.pack(side=tk.LEFT, padx=(12, 0))

        self.progress = ttk.Progressbar(act_bar, mode="indeterminate", length=140)
        self.progress.pack(side=tk.RIGHT)

        # Summary KPI bar
        kpi_frame = tk.Frame(body, bg=BG_LIGHT)
        kpi_frame.pack(fill=tk.X, pady=(0, 10))
        self.kpi_labels: dict[str, tk.Label] = {}
        kpi_specs = [
            ("total_refs", "文献总数", "#333333", "#EAEFEF"),
            ("RETRACTED", "已撤稿", "#9C0006", "#FFC7CE"),
            ("EXPRESSION_OF_CONCERN", "关注声明", "#806000", "#FFE699"),
            ("SUSPICIOUS_FABRICATED", "疑似虚假", "#990000", "#F4CCCC"),
            ("SUSPICIOUS_MISMATCH", "元数据不符", "#7F6000", "#FFF2CC"),
            ("VERIFIED", "真实有效", "#375623", "#E2EFDA"),
        ]
        for key, title, fg, bg in kpi_specs:
            box = tk.Frame(kpi_frame, bg=bg, bd=1, relief=tk.SOLID, padx=8, pady=6)
            box.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=3)
            tk.Label(box, text=title, bg=bg, fg=fg, font=("Microsoft YaHei UI", 9)).pack()
            val_lbl = tk.Label(box, text="-", bg=bg, fg=fg, font=("Microsoft YaHei UI", 14, "bold"))
            val_lbl.pack()
            self.kpi_labels[key] = val_lbl

        # Log area
        log_card = tk.LabelFrame(
            body,
            text=" 2. 实时核查日志 ",
            bg=CARD_BG,
            fg=BRAND_GREEN,
            font=("Microsoft YaHei UI", 10, "bold"),
            padx=8,
            pady=6,
        )
        log_card.pack(fill=tk.BOTH, expand=True)

        self.txt_log = scrolledtext.ScrolledText(
            log_card,
            font=("Consolas", 10),
            bg="#181C1B",
            fg="#E6EFEA",
            insertbackground="white",
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.txt_log.pack(fill=tk.BOTH, expand=True)

        # Bottom result buttons
        bot = tk.Frame(body, bg=BG_LIGHT)
        bot.pack(fill=tk.X, pady=(8, 0))
        self.btn_open_dir = tk.Button(bot, text="打开结果文件夹", state=tk.DISABLED, command=lambda: self._open_path(self.last_out_dir))
        self.btn_open_dir.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_open_xlsx = tk.Button(bot, text="打开 Excel 明细表", state=tk.DISABLED, command=lambda: self._open_path(self.last_xlsx))
        self.btn_open_xlsx.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_open_docx = tk.Button(bot, text="打开 Word 审阅报告", state=tk.DISABLED, command=lambda: self._open_path(self.last_docx))
        self.btn_open_docx.pack(side=tk.LEFT)

    def _refresh_rw_status(self) -> None:
        rw_file = RetractionWatchDB.resolve_local_file()
        if rw_file:
            mtime = datetime.fromtimestamp(rw_file.stat().st_mtime).strftime("%Y-%m-%d")
            tag = "内置撤稿库" if rw_file.suffix.lower() == ".gz" else "本地新版撤稿库"
            self.lbl_rw.config(text=f"撤稿库就绪：{tag} ({mtime})")
        else:
            self.lbl_rw.config(text="未检测到本地撤稿库（首次运行将自动下载）")

    def _pick_file(self) -> None:
        p = filedialog.askopenfilename(
            title="选择待核查论文或文献列表",
            filetypes=[("支持的文档", "*.pdf *.docx *.txt *.md"), ("PDF 文件", "*.pdf"), ("Word 文档", "*.docx"), ("文本文件", "*.txt *.md")],
        )
        if p:
            self.var_input.set(p)

    def _pick_folder(self) -> None:
        p = filedialog.askdirectory(title="选择包含多篇论文的文件夹")
        if p:
            self.var_input.set(p)

    def _pick_output(self) -> None:
        p = filedialog.askdirectory(title="选择核查结果输出目录")
        if p:
            self.var_output.set(p)

    def _append_log(self, text: str) -> None:
        self.txt_log.config(state=tk.NORMAL)
        self.txt_log.insert(tk.END, text)
        self.txt_log.see(tk.END)
        self.txt_log.config(state=tk.DISABLED)

    def _poll_logs(self) -> None:
        try:
            while True:
                msg = self.log_queue.get_nowait()
                self._append_log(msg)
        except queue.Empty:
            pass
        self.after(100, self._poll_logs)

    def _set_busy(self, busy: bool) -> None:
        self.is_running = busy
        state = tk.DISABLED if busy else tk.NORMAL
        self.btn_start.config(state=state)
        self.btn_update_rw.config(state=state)
        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()

    def _open_path(self, p: Path | None) -> None:
        if p and p.exists():
            os.startfile(str(p))

    def _update_rw_async(self) -> None:
        if self.is_running:
            return
        self._set_busy(True)
        proxy = self.var_proxy.get().strip() or None

        def _worker() -> None:
            old_out, old_err = sys.stdout, sys.stderr
            sys.stdout = sys.stderr = QueueStream(self.log_queue)  # type: ignore[assignment]
            try:
                target = get_app_dir() / "data" / "retraction_watch.csv"
                res = RetractionWatchDB.ensure_csv(target, proxy=proxy, force_update=True)
                if res and res.exists():
                    self.after(0, self._refresh_rw_status)
                    self.after(0, lambda: messagebox.showinfo("更新完成", f"Retraction Watch 撤稿库已更新至：\n{res}"))
                else:
                    self.after(0, lambda: messagebox.showwarning("更新失败", "无法下载最新版撤稿库，请检查网络或填写代理后重试。"))
            finally:
                sys.stdout, sys.stderr = old_out, old_err
                self.after(0, lambda: self._set_busy(False))

        threading.Thread(target=_worker, daemon=True).start()

    def _start_audit(self) -> None:
        if self.is_running:
            return
        raw_in = self.var_input.get().strip().strip('"')
        if not raw_in:
            messagebox.showwarning("提示", "请先选择要核查的文件或文件夹！")
            return
        input_path = Path(raw_in)
        if not input_path.exists():
            messagebox.showerror("路径不存在", f"找不到指定路径：\n{input_path}")
            return

        # Clear logs & reset KPIs
        self.txt_log.config(state=tk.NORMAL)
        self.txt_log.delete("1.0", tk.END)
        self.txt_log.config(state=tk.DISABLED)
        for lbl in self.kpi_labels.values():
            lbl.config(text="-")
        self.btn_open_dir.config(state=tk.DISABLED)
        self.btn_open_xlsx.config(state=tk.DISABLED)
        self.btn_open_docx.config(state=tk.DISABLED)

        self._set_busy(True)

        out_str = self.var_output.get().strip().strip('"')
        proxy = self.var_proxy.get().strip() or None
        recursive = self.var_recursive.get()
        resume = self.var_resume.get()
        skip_ctx = self.var_skip_ctx.get()
        workers = max(1, min(16, self.var_workers.get()))

        def _worker() -> None:
            old_out, old_err = sys.stdout, sys.stderr
            sys.stdout = sys.stderr = QueueStream(self.log_queue)  # type: ignore[assignment]
            try:
                files = collect_input_files(input_path.resolve(), recursive=recursive)
                if not files:
                    print(f"未在 {input_path} 中找到可处理的文档（支持: {', '.join(sorted(SUPPORTED_EXTS))}）。")
                    return

                if out_str:
                    out_dir = Path(out_str).resolve()
                else:
                    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    parent = input_path.resolve().parent if input_path.is_file() else input_path.resolve()
                    out_dir = parent / f"ref_audit_{stamp}"
                out_dir.mkdir(parents=True, exist_ok=True)

                print(f"待核查文档数: {len(files)}")
                print(f"输出目录    : {out_dir}")
                print(f"网络连接    : {proxy or '直连'}")

                rw_path = RetractionWatchDB.ensure_csv(proxy=proxy, force_update=False)
                rw_db = RetractionWatchDB(rw_path)
                rw_db.load()

                print("\n=== [提取阶段] 解析文档参考文献 ===", flush=True)
                documents = []
                for f in files:
                    try:
                        doc_info = extract_document(f)
                        documents.append(doc_info)
                        miss_note = f" (缺号: {doc_info['missing_nums']})" if doc_info.get("missing_nums") else ""
                        print(f"  ✓ {f.name}: 提取 {doc_info['ref_count']} 条参考文献{miss_note}", flush=True)
                    except Exception as e:
                        print(f"  ✗ {f.name}: 提取失败 ({e})", flush=True)

                if not documents:
                    print("未能成功提取任何文档。")
                    return

                client = HttpClient(proxy=proxy, mailto=DEFAULT_MAILTO)
                cache_dir = (out_dir / "_cache") if resume else None
                result = run_pipeline(
                    documents=documents,
                    rw_db=rw_db,
                    client=client,
                    cache_dir=cache_dir,
                    workers=workers,
                    skip_context=skip_ctx,
                )

                json_path = out_dir / "ref_audit_result.json"
                xlsx_path = out_dir / "参考文献撤稿与真实性核查明细表.xlsx"
                docx_path = out_dir / "参考文献撤稿与真实性核查报告.docx"

                json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                build_excel_report(result, xlsx_path)
                build_word_report(result, docx_path)

                print("\n============================================================")
                print("核查完成！已生成交付文件：")
                print(f"  1. Excel 明细表 : {xlsx_path}")
                print(f"  2. Word  报告   : {docx_path}")
                print("============================================================")

                summary = result.get("summary") or {}
                self.last_out_dir = out_dir
                self.last_xlsx = xlsx_path
                self.last_docx = docx_path

                def _finish_ui() -> None:
                    for k, lbl in self.kpi_labels.items():
                        lbl.config(text=str(summary.get(k, 0)))
                    self.btn_open_dir.config(state=tk.NORMAL)
                    self.btn_open_xlsx.config(state=tk.NORMAL)
                    self.btn_open_docx.config(state=tk.NORMAL)
                    messagebox.showinfo(
                        "核查完成",
                        f"共核查 {summary.get('total_refs', 0)} 条参考文献：\n"
                        f"• 已撤稿：{summary.get('RETRACTED', 0)} 条\n"
                        f"• 关注声明：{summary.get('EXPRESSION_OF_CONCERN', 0)} 条\n"
                        f"• 高危疑似虚假：{summary.get('SUSPICIOUS_FABRICATED', 0)} 条\n"
                        f"• 元数据不符：{summary.get('SUSPICIOUS_MISMATCH', 0)} 条\n"
                        f"• 真实有效：{summary.get('VERIFIED', 0)} 条\n\n"
                        f"报告已保存至：\n{out_dir}",
                    )

                self.after(0, _finish_ui)
            except Exception as e:
                print(f"\n[错误] 核查过程发生异常：{e}")
                self.after(0, lambda err=str(e): messagebox.showerror("运行出错", f"核查过程中发生异常：\n{err}"))
            finally:
                sys.stdout, sys.stderr = old_out, old_err
                self.after(0, lambda: self._set_busy(False))

        threading.Thread(target=_worker, daemon=True).start()


def main() -> int:
    # Support optional --cli mode for automation
    if "--cli" in sys.argv:
        sys.argv.remove("--cli")
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        return cli_main()

    initial = ""
    if len(sys.argv) >= 2 and Path(sys.argv[1]).exists():
        initial = sys.argv[1]

    app = RefCheckerApp(initial_path=initial)
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
