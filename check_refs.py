#!/usr/bin/env python3
"""
参考文献撤稿与真实性四库联合核查工具 (CLI)
整合四大权威数据库：PubMed + Crossref + OpenAlex + Retraction Watch

用法示例：
  python check_refs.py "path/to/paper.pdf"
  python check_refs.py "path/to/manuscripts_folder" --output "./audit_out"
  python check_refs.py "refs.txt" --proxy http://127.0.0.1:7890
  python check_refs.py "paper.pdf" --update-rw
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from datetime import datetime
from pathlib import Path

# Ensure UTF-8 console output on Windows GBK terminals (safe when sys.stdout is None in windowed EXE)
if sys.platform == "win32":
    if getattr(sys.stdout, "buffer", None) is not None:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    if getattr(sys.stderr, "buffer", None) is not None:
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

from refcheck import __version__
from refcheck.db_retraction_watch import RetractionWatchDB
from refcheck.extractor import extract_document
from refcheck.pipeline import run_pipeline
from refcheck.reporter import build_excel_report, build_word_report
from refcheck.utils import DEFAULT_MAILTO, HttpClient

SUPPORTED_EXTS = {".pdf", ".docx", ".txt", ".md", ".bib", ".ris"}
BASE_DIR = Path(__file__).resolve().parent


def collect_input_files(target: Path, recursive: bool = False) -> list[Path]:
    if target.is_file():
        if target.suffix.lower() not in SUPPORTED_EXTS:
            raise ValueError(f"不支持的文件类型: {target.suffix}（支持: {', '.join(sorted(SUPPORTED_EXTS))}）")
        return [target]
    if target.is_dir():
        it = target.rglob("*") if recursive else target.glob("*")
        files = sorted(p for p in it if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS and not p.name.startswith("~$"))
        return files
    raise FileNotFoundError(f"找不到输入路径: {target}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="参考文献撤稿与真实性四库联合核查工具 (PubMed + Crossref + OpenAlex + Retraction Watch)"
    )
    parser.add_argument("input", help="输入文件（PDF/DOCX/TXT/MD）或包含多篇文档的目录")
    parser.add_argument("-o", "--output", help="输出目录（默认在输入同级目录或当前工作目录下创建 audit_output_<时间>）")
    parser.add_argument("-r", "--recursive", action="store_true", help="输入为目录时递归扫描子目录")
    parser.add_argument("--proxy", default="", help="可选 HTTP/HTTPS 代理（如 http://127.0.0.1:7890；留空跟随系统网络设置）")
    parser.add_argument("--no-proxy", action="store_true", help="强制直连，忽略系统代理环境变量")
    parser.add_argument("--mailto", default=DEFAULT_MAILTO, help="可选 Crossref/OpenAlex 礼貌池联系邮箱（也可设置环境变量 REFCHECK_MAILTO）")
    parser.add_argument("--workers", type=int, default=8, help="Crossref/OpenAlex 并发线程数（默认 8）")
    parser.add_argument("--rw-csv", help="指定本地 retraction_watch.csv 路径")
    parser.add_argument("--update-rw", action="store_true", help="强制从 Crossref GitLab 重新下载最新版 retraction_watch.csv")
    parser.add_argument("--resume", action="store_true", help="复用输出目录内的缓存文件实现断点续传")
    parser.add_argument("--skip-context", action="store_true", help="跳过正文引文上下文回扫（加速纯参考文献清单核查）")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    files = collect_input_files(input_path, recursive=args.recursive)
    if not files:
        print(f"未在 {input_path} 中找到可处理的文档（支持 PDF/DOCX/TXT/MD）。")
        return 1

    if args.output:
        out_dir = Path(args.output).resolve()
    else:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_parent = input_path.parent if input_path.is_file() else input_path
        out_dir = base_parent / f"ref_audit_{stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)

    proxy = None if args.no_proxy else (args.proxy.strip() or None)
    client = HttpClient(proxy=proxy, mailto=args.mailto, disable_system_proxy=args.no_proxy)

    print("=" * 72)
    print(f"  参考文献撤稿与真实性四库联合核查工具 v{__version__}")
    print("  数据库：PubMed · Crossref · OpenAlex · Retraction Watch")
    print("=" * 72)
    print(f"输入文件数: {len(files)}")
    print(f"输出目录  : {out_dir}")
    print(f"网络模式  : {'强制直连' if args.no_proxy else (proxy or '系统默认 / 直连')}")

    # 1. Prepare Retraction Watch CSV (supports user-updated .csv or bundled .csv.gz)
    rw_target = Path(args.rw_csv) if args.rw_csv else None
    rw_path = RetractionWatchDB.ensure_csv(rw_target, proxy=proxy, force_update=args.update_rw)
    rw_db = RetractionWatchDB(rw_path)
    rw_db.load()

    # 2. Extract references from all input documents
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
        print("没有成功提取任何文档，程序结束。")
        return 1

    # 3. Run 4-database verification pipeline
    cache_dir = (out_dir / "_cache") if args.resume else None
    result = run_pipeline(
        documents=documents,
        rw_db=rw_db,
        client=client,
        cache_dir=cache_dir,
        workers=args.workers,
        skip_context=args.skip_context,
    )

    # 4. Save JSON + Excel + Word deliverables
    json_path = out_dir / "ref_audit_result.json"
    xlsx_path = out_dir / "参考文献撤稿与真实性核查明细表.xlsx"
    docx_path = out_dir / "参考文献撤稿与真实性核查报告.docx"

    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    build_excel_report(result, xlsx_path)
    build_word_report(result, docx_path)

    print("\n" + "=" * 72)
    print("  核查完成！已生成以下交付文件：")
    print(f"  1. Excel 明细表 : {xlsx_path}")
    print(f"  2. Word  报告   : {docx_path}")
    print(f"  3. JSON  数据   : {json_path}")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
