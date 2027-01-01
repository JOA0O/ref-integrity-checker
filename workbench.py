"""Local manuscript triage. Run without arguments for the desktop picker."""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent
ENGINES = {
    "数字": ("num-integrity-checker", "check_digits.py", "数字分布与随机数检测明细.json"),
    "图像": ("fig-clone-checker", "check_figures.py", "图像与谱图复用取证明细.json"),
}
HIGH = {"RETRACTED", "EXPRESSION_OF_CONCERN", "HIGH_ANOMALY", "HIGH_CLONE"}
GUIDE = {
    "文献": "回看原始条目及出版社公告，区分更正、撤稿和引用撤稿研究的语境。",
    "数字": "核对单位、样本量、舍入精度、数据独立性与原始表格。",
    "图像": "对照图注、比例尺及原图，排除局部放大、共享对照及多通道成像。",
}


def issue(engine, code, location, reason, action="", proof=""):
    if isinstance(action, list):
        action = "\n".join(map(str, action))
    priority = "1 优先" if code in HIGH else "3 提示" if code == "ROUNDING_BIAS" else "2 常规"
    return [priority, engine, location, code, reason, action or GUIDE[engine], proof]


def reference_checks(doc, previous=None):
    refs = doc["refs"]
    seen = defaultdict(list)
    numbers = []
    flags = []
    for row in refs:
        num = int(row["num"])
        numbers.append(num)
        doi = (row.get("doi") or "").strip().casefold()
        if doi:
            seen[doi].append(str(num))
    for doi, hits in seen.items():
        if len(hits) > 1:
            flags.append(issue("文献", "DUPLICATE_DOI", "编号 " + "、".join(hits), doi,
                               "核对是否重复著录，或不同条目误用了同一 DOI。"))
    missing = sorted(set(range(1, min(10000, max(numbers, default=0)))) - set(numbers))
    if missing:
        flags.append(issue("文献", "NUMBER_GAP", "参考文献", "疑似缺号 " + str(missing[:50]),
                           "检查起始编号及分栏解析是否遗漏，自动编号可能不可靠。"))
    if len(numbers) != len(set(numbers)):
        flags.append(issue("文献", "REPEATED_NUMBER", "参考文献", "编号重复，请核对原稿。"))
    coverage = f"解析 {len(refs)} 条，唯一 DOI {len(seen)} 个。自动编号或正文误提取需人工确认。"
    if previous is not None:
        rows = previous["rows"]
        keys = [(r["num"], r["raw"]) for r in refs]
        if not refs or previous["summary"]["total_docs"] != 1 or keys != [
                (r["ref_num"], r["raw"]) for r in rows]:
            raise ValueError("四库结果与当前文献编号或原文不一致，拒绝合并")
        for row in rows:
            if row["status"] != "VERIFIED":
                flags.append(issue("文献", row["status"], f"编号 {row['ref_num']}",
                                   f"{row['risk_note']} | {row['raw']}"))
        coverage += " 已匹配既有四库结果，未刷新。"
    else:
        coverage += " 未导入四库结果。"
    return coverage, flags


def local_notices(doc, path):
    from refcheck.db_retraction_watch import RetractionWatchDB
    from refcheck.utils import clean_doi
    database = RetractionWatchDB(path)
    database.load()
    if not database.by_doi:
        raise ValueError("本地 CSV 中没有可用的 DOI 索引")
    alerts = []
    checked = 0
    for row in doc["refs"]:
        doi = clean_doi(row.get("doi"))
        if not doi:
            continue
        checked += 1
        for hit in database.lookup(doi=doi):
            # RW also indexes notice DOIs. Citing a notice is not citing its subject.
            if doi != hit["original_doi"]:
                continue
            nature = hit["nature"].strip().lower()
            kind = {"retraction": "RETRACTED", "expression of concern": "EXPRESSION_OF_CONCERN",
                    "correction": "CORRECTION"}.get(nature, "OTHER_NOTICE")
            alerts.append(issue("文献", kind, f"编号 {row['num']} · RW",
                                f"{doi} | {hit['nature']} {hit['retraction_date']} | 公告 DOI {hit['retraction_doi']}"))
    return ("完成" if checked else "覆盖不足",
            f"{path.name}，库内 {database.record_count} 行。匹配 {checked} 条含 DOI 的文献，仅比对原文 DOI，未联网更新。",
            alerts)


def engine_checks(engine, data, out):
    s = data["summary"]
    flags = []
    if s["total_docs"] != 1:
        raise ValueError("预期单稿结果")
    if engine == "数字":
        units = data["units"]
        if len(units) != s["total_units"]:
            raise ValueError("数字单元数量不一致")
        insufficient = sum(u["verdict"] == "INSUFFICIENT_DATA" for u in units)
        detail = f"{s['total_numbers']} 个数值，{len(units)} 个分析单元，数据不足 {insufficient} 个"
        usable = len(units) > insufficient and s["total_numbers"] > 0
        for u in units:
            if u["verdict"] in ("NORMAL", "INSUFFICIENT_DATA"):
                continue
            page = f"p.{u['page']} " if u.get("page") else ""
            flags.append(issue(engine, u["verdict"], page + u["unit_title"],
                               f"{u['n_numbers']} 个数值 | {u['summary_zh']}",
                               u.get("benign_guidance_zh") or GUIDE[engine]))
    else:
        if len(data["findings"]) != s["total_findings"]:
            raise ValueError("图像线索数量不一致")
        counts = [s[k] for k in ("photo_panels", "total_wb_strips", "total_vector_curves")]
        detail = "可分析照片 {}，条带 {}，矢量曲线 {}".format(*counts)
        usable = any(counts) or bool(data["findings"])
        for f in data["findings"]:
            proof = ""
            if f.get("proof_image"):
                path = Path(f["proof_image"]).resolve()
                if path.is_relative_to(out.resolve()) and path.is_file() and path.suffix == ".png":
                    proof = path.relative_to(out.parent).as_posix()
            flags.append(issue(engine, f["verdict"], f["finding_id"] + " · " + f["title"],
                               f"{f['metric_text']} | {f['summary_zh']}", proof=proof))
    return "完成" if usable else "覆盖不足", detail, flags


def run_engine(engine, source, folder):
    repo, script, result = ENGINES[engine]
    home = ROOT.parent / repo
    target = folder / repo
    target.mkdir()
    if not (home / script).is_file():
        raise FileNotFoundError(f"缺少同级项目 {repo}/{script}")
    with (target / "run.log").open("wb") as log:
        run = subprocess.run([sys.executable, "-X", "utf8", str(home / script),
                              str(source), "-o", str(target), "--json-only"],
                             cwd=home, stdout=log, stderr=subprocess.STDOUT,
                             timeout=3600, check=False)
    if run.returncode:
        raise RuntimeError(f"退出码 {run.returncode}，见 {repo}/run.log")
    return engine_checks(engine, json.loads((target / result).read_text(encoding="utf-8")), target)


def sheet(book, title, headers, widths, rows):
    ws = book.create_sheet(title)
    ws.freeze_panes = "C2"
    ws.sheet_view.showGridLines = False
    for j, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = width
    for i, row in enumerate([headers, *rows], 1):
        ws.row_dimensions[i].height = 30 if i == 1 else (215 if title == "复核清单" else 82)
        for j, value in enumerate(row, 1):
            cell = ws.cell(i, j)
            # All imported strings are literals, even manuscript text starting with '='.
            cell.value = re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", str(value))[:32767]
            cell.data_type = "s"
            bg = "183449" if i == 1 else ("EFF5F6" if i % 2 == 0 else "FFFFFF")
            if i > 1 and title == "复核清单":
                if j == 1:
                    bg = {"1": "FADCD4", "2": "FCECC8", "3": "D7EBF2"}[row[0][0]]
                if j >= 8:
                    bg = "E2F4E9"
                if j == 7 and value:
                    cell.hyperlink = str(value)
                    cell.value = "查看证据图"
            cell.fill = PatternFill("solid", fgColor=bg)
            cell.font = Font(name="Microsoft YaHei", size=10, bold=i == 1,
                             color="FFFFFF" if i == 1 else "183449")
            cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.auto_filter.ref = ws.dimensions
    return ws


def report(folder, source, statuses, flags):
    book = Workbook()
    book.remove(book.active)
    sheet(book, "核查概览", ["项目", "状态", "范围与限制", "线索数"], [18, 21, 79, 13],
          [["稿件", "本地处理", source.name, len(flags)], *statuses,
           ["判读", "仅供人工筛查", "优先级表示复核顺序。线索数不等于独立事件数，不能据此认定学术不端。未检出也不能排除问题。", ""],
           ["操作", "绿色列可填写", "按优先级查看复核清单，记录处理意见和依据。选择误报时注明原因。证据图片请与本表一起保留。", ""]])
    ws = sheet(book, "复核清单", ["优先级", "来源", "位置", "原始标记", "依据", "建议核对",
                                "证据", "复核状态", "复核人", "备注 / 误报原因"],
               [14, 11, 29, 27, 55, 45, 18, 19, 15, 44],
               [r + ["待复核", "", ""] for r in sorted(flags, key=lambda r: r[0])])
    dv = DataValidation(type="list", formula1='"待复核,需原始材料,有合理解释,误报,建议进一步核查"',
                        showErrorMessage=True)
    ws.add_data_validation(dv)
    dv.add(f"H2:H{max(2, len(flags)+1)}")
    path = folder / "综合核查.xlsx"
    book.save(path)
    return path


def audit(source, output=None, references=None, rw=None, notify=print):
    source = Path(source).resolve()
    if not source.is_file() or source.suffix.lower() not in (".docx", ".pdf"):
        raise ValueError("请选择一份 PDF 或 DOCX 稿件")
    parent = Path(output).resolve() if output else source.parent
    parent.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("audit_%Y%m%d_%H%M%S_"), dir=parent))
    statuses, flags = [], []
    notify("文献 · 本地解析")
    try:
        from refcheck.extractor import extract_document
        doc = extract_document(source)
        detail, rows = reference_checks(doc)
        imported = False
        if references:
            try:
                old = json.loads(Path(references).read_text(encoding="utf-8-sig"))
                detail, rows = reference_checks(doc, old)
                imported = True
            except Exception as exc:
                statuses.append(["四库导入", "失败", str(exc), "—"])
        statuses.append(["文献", "已合并" if imported else
                         ("仅本地" if doc["refs"] else "覆盖不足"), detail, len(rows)])
        flags.extend(rows)
        if rw:
            try:
                state, note, extra = local_notices(doc, Path(rw))
                statuses.append(["本地 RW", state, note, len(extra)])
                flags.extend(extra)
            except Exception as exc:
                statuses.append(["本地 RW", "失败", str(exc), "—"])
        else:
            statuses.append(["本地 RW", "未启用", "未选择 Retraction Watch CSV，未做本地撤稿匹配。", "—"])
        sheet_data = [{"num": r["num"], "raw": r["raw"], "doi": r.get("doi")} for r in doc["refs"]]
        (folder / "references.json").write_text(json.dumps(sheet_data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        statuses.append(["文献", "失败", str(exc), "—"])
    for engine in ENGINES:
        notify(engine + " · 正在分析")
        try:
            state, detail, rows = run_engine(engine, source, folder)
            flags.extend(rows)
            statuses.append([engine, state, detail, len(rows)])
        except Exception as exc:
            statuses.append([engine, "失败", str(exc), "—"])
    (folder / "review.json").write_text(json.dumps({"coverage": statuses, "issues": flags},
                                                   ensure_ascii=False, indent=2), encoding="utf-8")
    path = report(folder, source, statuses, flags)
    return path, statuses


def desktop():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from threading import Thread
    from queue import Queue, Empty
    root = tk.Tk()
    root.title("学术诚信核查工作台")
    root.geometry("700x430")
    frame = ttk.Frame(root, padding=22)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(0, weight=1)
    ttk.Label(frame, text="文献  /  数字  /  图像", font=("Microsoft YaHei", 18, "bold")).grid(sticky="w")
    ttk.Label(frame, text="全程本地处理    ·    可选导入四库结果或本地 Retraction Watch 数据").grid(sticky="w", pady=10)
    source, refs, output, rw = [tk.StringVar() for _ in range(4)]
    for i, (label, var, pattern) in enumerate([("选择稿件", source, "*.pdf *.docx"),
                                              ("四库 JSON（可选）", refs, "*.json"),
                                              ("本地 RW（可选）", rw, "*.csv *.gz"),
                                              ("输出位置（可选）", output, "")], 2):
        def choose(v=var, p=pattern):
            name = filedialog.askopenfilename(filetypes=[("文件", p)]) if p else filedialog.askdirectory()
            if name:
                v.set(name)
        ttk.Entry(frame, textvariable=var).grid(row=i, column=0, sticky="ew", pady=6)
        ttk.Button(frame, text=label, command=choose, width=21).grid(row=i, column=1, padx=6)
    progress = tk.StringVar(value="默认在稿件旁新建独立结果目录，保留历次复核记录。")
    ttk.Label(frame, textvariable=progress, wraplength=580).grid(row=6, columnspan=2, sticky="w", pady=14)
    queue = Queue()

    def poll():
        try:
            item = queue.get_nowait()
        except Empty:
            root.after(150, poll)
            return
        if isinstance(item, str):
            progress.set(item)
            root.after(150, poll)
            return
        button.configure(state="normal")
        if isinstance(item, Exception):
            progress.set("任务未完成")
            messagebox.showerror("核查失败", str(item))
            return
        path, states = item
        progress.set("   ".join(row[0] + " · " + row[1] for row in states))
        if messagebox.askyesno("报告已生成", progress.get() + "\n\n" + str(path) + "\n\n打开综合核查表？"):
            import webbrowser
            webbrowser.open(path.as_uri())

    def start():
        args = source.get(), output.get(), refs.get(), rw.get()
        def worker():
            try:
                queue.put(audit(*args, notify=queue.put))
            except Exception as exc:
                queue.put(exc)
        button.configure(state="disabled")
        Thread(target=worker, daemon=False).start()
        root.after(150, poll)

    button = ttk.Button(frame, text="开始本地核查", command=start)
    button.grid(row=7, columnspan=2, sticky="ew", ipady=5)
    root.mainloop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?")
    parser.add_argument("-o", "--output")
    parser.add_argument("--references", help="Existing single-document ref_audit_result.json")
    parser.add_argument("--rw", help="Local Retraction Watch CSV or CSV.GZ")
    args = parser.parse_args()
    if not args.source:
        desktop()
    else:
        path, states = audit(args.source, args.output, args.references, args.rw)
        print(path, states)
        sys.exit(2 if any(row[1] == "失败" for row in states) else 0)
