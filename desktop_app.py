#!/usr/bin/env python3
"""
Ref Integrity Checker v2.0.1 — Modern Windows 11 Fluent Desktop Application
Powered by React + Vite + Tailwind CSS inside a frameless pywebview window,
backed by the full 4-database Python refcheck engine (PubMed · Crossref · OpenAlex · Retraction Watch).

Modes:
  - Default        : Launch native frameless Windows 11 Fluent desktop window
  - <file/folder>  : Launch desktop window prefilled with dropped path
  - --cli ...      : Run headless CLI mode (delegates directly to check_refs.py)
  - --web          : Run local Flask UI server and open in default browser
"""

from __future__ import annotations

import contextlib
import ctypes
import json
import logging
import os
import re
import socket
import sys
import tempfile
import threading
import time
import traceback
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any


def get_user_state_dir() -> Path:
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        base = Path(os.environ["APPDATA"]) / "RefIntegrityChecker"
    else:
        base = Path.home() / ".ref-integrity-checker"
    base.mkdir(parents=True, exist_ok=True)
    return base


class _SafeFileStream:
    """Fallback stdout/stderr writer when running as a console=False Windows EXE."""

    def __init__(self, log_file: Path) -> None:
        self._path = log_file
        self._lock = threading.Lock()
        self.encoding = "utf-8"

    def write(self, msg: str) -> int:
        if not msg:
            return 0
        try:
            with self._lock, open(self._path, "a", encoding="utf-8", errors="replace") as f:
                f.write(msg)
        except Exception:
            pass
        return len(msg)

    def flush(self) -> None:
        pass

    def isatty(self) -> bool:
        return False


def _ensure_safe_stdio() -> Path:
    """Guarantee sys.stdout and sys.stderr are never None in windowed EXE mode."""
    log_path = get_user_state_dir() / "app.log"
    if "--cli" not in sys.argv:
        stream = _SafeFileStream(log_path)
        if sys.stdout is None:
            sys.stdout = stream  # type: ignore[assignment]
        if sys.stderr is None:
            sys.stderr = stream  # type: ignore[assignment]
    return log_path


APP_LOG_PATH = _ensure_safe_stdio()

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.serving import make_server

from check_refs import SUPPORTED_EXTS, collect_input_files, main as cli_main
from refcheck import __version__
from refcheck.db_crossref import query_crossref
from refcheck.db_retraction_watch import RetractionWatchDB, get_app_dir
from refcheck.extractor import extract_document, parse_single_reference
from refcheck.pipeline import run_pipeline
from refcheck.reporter import build_excel_report, build_word_report
from refcheck.utils import DEFAULT_MAILTO, HttpClient, clean_doi


def get_frontend_dist_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "frontend" / "dist"
    return Path(__file__).resolve().parent / "frontend" / "dist"


def get_app_icon_path() -> Path | None:
    candidates: list[Path] = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "assets" / "app-icon.ico")
    candidates.append(get_app_dir() / "assets" / "app-icon.ico")
    candidates.append(Path(__file__).resolve().parent / "assets" / "app-icon.ico")
    for p in candidates:
        if p.exists() and p.is_file():
            return p
    return None


def _show_win_error(title: str, message: str) -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
        except Exception:
            pass


def _set_windows_app_id() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "JOA0O.RefIntegrityChecker.Desktop.2"
            )
        except Exception:
            pass


CONFIG_PATH = get_user_state_dir() / "settings.json"
HISTORY_PATH = get_user_state_dir() / "history.json"

DEFAULT_SETTINGS: dict[str, Any] = {
    "proxy": "",
    "no_proxy": False,
    "mailto": DEFAULT_MAILTO,
    "workers": 8,
    "default_output_dir": "",
    "recursive": False,
    "resume": True,
    "skip_context": False,
}


def load_settings() -> dict[str, Any]:
    data = dict(DEFAULT_SETTINGS)
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update({k: loaded[k] for k in DEFAULT_SETTINGS if k in loaded})
        except Exception:
            pass
    return data


def save_settings(payload: dict[str, Any]) -> dict[str, Any]:
    cur = load_settings()
    for k in DEFAULT_SETTINGS:
        if k in payload:
            cur[k] = payload[k]
    cur["workers"] = max(1, min(16, int(cur.get("workers") or 8)))
    CONFIG_PATH.write_text(json.dumps(cur, ensure_ascii=False, indent=2), encoding="utf-8")
    return cur


def load_history() -> list[dict[str, Any]]:
    if HISTORY_PATH.exists():
        try:
            items = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            if isinstance(items, list):
                return items[:50]
        except Exception:
            pass
    return []


def append_history(entry: dict[str, Any]) -> None:
    items = load_history()
    items.insert(0, entry)
    HISTORY_PATH.write_text(json.dumps(items[:50], ensure_ascii=False, indent=2), encoding="utf-8")


class JobLogStream:
    """Thread-safe stdout capture that appends lines into a background job record."""

    def __init__(self, job: dict[str, Any], lock: threading.Lock) -> None:
        self.job = job
        self.lock = lock
        self._buf = ""

    def write(self, msg: str) -> int:
        if not msg:
            return 0
        self._buf += msg
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            line = line.rstrip("\r")
            if line:
                with self.lock:
                    self.job["logs"].append(line)
                    if "=== [" in line:
                        self.job["stage"] = line.strip("= ")
        return len(msg)

    def flush(self) -> None:
        if self._buf.strip():
            with self.lock:
                self.job["logs"].append(self._buf.strip())
            self._buf = ""


class BackendState:
    def __init__(self, initial_path: str = "") -> None:
        self.initial_path = initial_path
        self.lock = threading.Lock()
        self.jobs: dict[str, dict[str, Any]] = {}
        self._rw_db: RetractionWatchDB | None = None
        self._rw_path: Path | None = None
        self._rw_lock = threading.Lock()

    def get_rw_status(self) -> dict[str, Any]:
        rw_file = RetractionWatchDB.resolve_local_file()
        if not rw_file or not rw_file.exists():
            return {
                "ready": False,
                "source_label": "Not Downloaded",
                "file_path": "",
                "updated_at": "",
                "record_count": 0,
            }
        mtime = datetime.fromtimestamp(rw_file.stat().st_mtime).strftime("%Y-%m-%d")
        source_label = (
            "Bundled Retraction Watch (CC0 .gz)"
            if rw_file.suffix.lower() == ".gz"
            else "Local Retraction Watch (CC0 .csv)"
        )
        rec_count = self._rw_db.record_count if (self._rw_db and self._rw_path == rw_file) else 74408
        return {
            "ready": True,
            "source_label": source_label,
            "file_path": str(rw_file),
            "updated_at": mtime,
            "record_count": rec_count,
        }

    def get_or_load_rw(self, proxy: str | None = None, force_reload: bool = False) -> RetractionWatchDB:
        with self._rw_lock:
            rw_path = RetractionWatchDB.ensure_csv(proxy=proxy, force_update=force_reload)
            if not force_reload and self._rw_db is not None and self._rw_path == rw_path:
                return self._rw_db
            db = RetractionWatchDB(rw_path)
            db.load()
            self._rw_db = db
            self._rw_path = rw_path
            return db

    def preload_rw_silent(self) -> None:
        """Warm up local Retraction Watch index in background without touching the network."""
        try:
            local_file = RetractionWatchDB.resolve_local_file()
            if local_file and local_file.exists():
                with self._rw_lock:
                    if self._rw_db is None:
                        db = RetractionWatchDB(local_file)
                        with open(os.devnull, "w", encoding="utf-8") as dn, contextlib.redirect_stdout(dn):
                            db.load()
                        self._rw_db = db
                        self._rw_path = local_file
        except Exception:
            pass

    def create_job(self, stage: str) -> dict[str, Any]:
        job_id = uuid.uuid4().hex[:12]
        job: dict[str, Any] = {
            "job_id": job_id,
            "state": "running",
            "stage": stage,
            "logs": [],
            "error": None,
            "result": None,
        }
        with self.lock:
            self.jobs[job_id] = job
        return job


def _pick_via_tk(is_folder: bool) -> str:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        if is_folder:
            return filedialog.askdirectory(title="Select Folder / 选择文件夹") or ""
        return (
            filedialog.askopenfilename(
                title="Select Document / 选择待核查文件",
                filetypes=[
                    ("Supported Files", "*.pdf *.docx *.bib *.ris *.txt *.md"),
                    ("PDF Files", "*.pdf"),
                    ("Word Documents", "*.docx"),
                    ("BibTeX / RIS", "*.bib *.ris"),
                    ("Text Files", "*.txt *.md"),
                ],
            )
            or ""
        )
    finally:
        root.destroy()


def create_app(state: BackendState) -> Flask:
    dist_dir = get_frontend_dist_dir()
    app = Flask(__name__, static_folder=str(dist_dir), static_url_path="")
    # Silence werkzeug console access logs in desktop mode
    logging.getLogger("werkzeug").setLevel(logging.ERROR)

    @app.get("/")
    def index() -> Any:
        return send_from_directory(str(dist_dir), "index.html")

    @app.get("/api/health")
    def api_health() -> Any:
        return jsonify({"ok": True, "version": __version__})

    @app.get("/api/bootstrap")
    def api_bootstrap() -> Any:
        return jsonify({
            "rw_status": state.get_rw_status(),
            "settings": load_settings(),
            "history": load_history(),
            "initial_path": state.initial_path,
            "version": __version__,
        })

    @app.post("/api/settings")
    def api_settings() -> Any:
        payload = request.get_json(force=True, silent=True) or {}
        saved = save_settings(payload)
        return jsonify(saved)

    @app.post("/api/dialog/file")
    def api_dialog_file() -> Any:
        return jsonify({"path": _pick_via_tk(is_folder=False)})

    @app.post("/api/dialog/folder")
    def api_dialog_folder() -> Any:
        return jsonify({"path": _pick_via_tk(is_folder=True)})

    @app.post("/api/open-path")
    def api_open_path() -> Any:
        payload = request.get_json(force=True, silent=True) or {}
        raw_p = (payload.get("path") or "").strip()
        if not raw_p:
            return ("Missing path", 400)
        p = Path(raw_p)
        if not p.exists():
            return (f"Path does not exist: {p}", 404)
        if sys.platform == "win32":
            os.startfile(str(p))
        return jsonify({"ok": True})

    @app.post("/api/history/load")
    def api_history_load() -> Any:
        payload = request.get_json(force=True, silent=True) or {}
        jp = Path((payload.get("json_path") or "").strip())
        if not jp.exists():
            return (f"History JSON not found: {jp}", 404)
        data = json.loads(jp.read_text(encoding="utf-8"))
        return jsonify(data)

    @app.get("/api/jobs/<job_id>")
    def api_job_status(job_id: str) -> Any:
        with state.lock:
            job = state.jobs.get(job_id)
            if not job:
                return ("Job not found", 404)
            return jsonify({
                "job_id": job["job_id"],
                "state": job["state"],
                "stage": job["stage"],
                "logs": list(job["logs"]),
                "error": job["error"],
                "result": job["result"],
            })

    def _run_batch_job(
        job: dict[str, Any],
        input_path: Path,
        output_dir_str: str,
        recursive: bool,
        resume: bool,
        skip_context: bool,
        proxy: str | None,
        no_proxy: bool,
        mailto: str,
        workers: int,
    ) -> None:
        stream = JobLogStream(job, state.lock)
        try:
            with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
                files = collect_input_files(input_path.resolve(), recursive=recursive)
                if not files:
                    raise ValueError(
                        f"No supported documents found in {input_path} "
                        f"(supported: {', '.join(sorted(SUPPORTED_EXTS))})"
                    )

                if output_dir_str:
                    out_dir = Path(output_dir_str).resolve()
                else:
                    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    parent = input_path.resolve().parent if input_path.is_file() else input_path.resolve()
                    out_dir = parent / f"ref_audit_{stamp}"
                out_dir.mkdir(parents=True, exist_ok=True)

                print(f"[Audit] Target files: {len(files)} | Output: {out_dir}", flush=True)
                rw_db = state.get_or_load_rw(proxy=None if no_proxy else proxy, force_reload=False)

                print("\n=== [Stage 0/4] Extracting Document References ===", flush=True)
                documents = []
                for f in files:
                    try:
                        doc_info = extract_document(f)
                        documents.append(doc_info)
                        print(f"  ✓ {f.name}: {doc_info['ref_count']} references", flush=True)
                    except Exception as e:
                        print(f"  ✗ {f.name}: extraction failed ({e})", flush=True)

                if not documents:
                    raise RuntimeError("Failed to extract references from all selected files.")

                client = HttpClient(
                    proxy=None if no_proxy else proxy,
                    mailto=mailto,
                    disable_system_proxy=no_proxy,
                )
                cache_dir = (out_dir / "_cache") if resume else None
                result = run_pipeline(
                    documents=documents,
                    rw_db=rw_db,
                    client=client,
                    cache_dir=cache_dir,
                    workers=max(1, min(16, workers)),
                    skip_context=skip_context,
                )

                json_path = out_dir / "ref_audit_result.json"
                xlsx_path = out_dir / "参考文献撤稿与真实性核查明细表.xlsx"
                docx_path = out_dir / "参考文献撤稿与真实性核查报告.docx"

                json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
                build_excel_report(result, xlsx_path)
                build_word_report(result, docx_path)

                deliverables = {
                    "out_dir": str(out_dir),
                    "xlsx_path": str(xlsx_path),
                    "docx_path": str(docx_path),
                    "json_path": str(json_path),
                }
                result["deliverables"] = deliverables

                append_history({
                    "id": job["job_id"],
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "input_label": input_path.name if input_path.is_file() else f"{input_path.name}/ ({len(files)} files)",
                    "summary": result["summary"],
                    "deliverables": deliverables,
                })
                print(f"\n[Done] Deliverables written to {out_dir}", flush=True)

            stream.flush()
            with state.lock:
                job["result"] = result
                job["stage"] = "Completed"
                job["state"] = "done"
        except Exception as e:
            stream.flush()
            with state.lock:
                job["error"] = str(e)
                job["state"] = "error"

    @app.post("/api/audit/start")
    def api_audit_start() -> Any:
        payload = request.get_json(force=True, silent=True) or {}
        raw_in = (payload.get("input_path") or "").strip().strip('"')
        if not raw_in:
            return ("Missing input_path", 400)
        input_path = Path(raw_in)
        if not input_path.exists():
            return (f"Path does not exist: {input_path}", 400)

        job = state.create_job("Starting 4-DB batch verification...")
        threading.Thread(
            target=_run_batch_job,
            args=(
                job,
                input_path,
                (payload.get("output_dir") or "").strip(),
                bool(payload.get("recursive")),
                bool(payload.get("resume", True)),
                bool(payload.get("skip_context", False)),
                (payload.get("proxy") or "").strip() or None,
                bool(payload.get("no_proxy", False)),
                (payload.get("mailto") or "").strip(),
                int(payload.get("workers") or 8),
            ),
            daemon=True,
        ).start()
        return jsonify({"job_id": job["job_id"]})

    @app.post("/api/audit/upload")
    def api_audit_upload() -> Any:
        uploaded = request.files.getlist("files")
        if not uploaded:
            return ("No files uploaded", 400)
        opts_raw = request.form.get("options") or "{}"
        try:
            opts = json.loads(opts_raw)
        except Exception:
            opts = load_settings()

        drop_dir = Path(tempfile.mkdtemp(prefix="refcheck_drop_"))
        saved_paths: list[Path] = []
        for f in uploaded:
            if not f.filename:
                continue
            safe_name = Path(f.filename).name
            dest = drop_dir / safe_name
            f.save(str(dest))
            saved_paths.append(dest)
        if not saved_paths:
            return ("No valid files received", 400)

        target = saved_paths[0] if len(saved_paths) == 1 else drop_dir
        job = state.create_job("Starting verification for dropped file(s)...")
        threading.Thread(
            target=_run_batch_job,
            args=(
                job,
                target,
                (opts.get("default_output_dir") or "").strip(),
                bool(opts.get("recursive", False)),
                bool(opts.get("resume", True)),
                bool(opts.get("skip_context", False)),
                (opts.get("proxy") or "").strip() or None,
                bool(opts.get("no_proxy", False)),
                (opts.get("mailto") or "").strip(),
                int(opts.get("workers") or 8),
            ),
            daemon=True,
        ).start()
        return jsonify({"job_id": job["job_id"], "saved_path": str(target)})

    @app.post("/api/lookup/start")
    def api_lookup_start() -> Any:
        payload = request.get_json(force=True, silent=True) or {}
        query = (payload.get("query") or "").strip()
        if not query:
            return ("Missing query", 400)
        proxy = (payload.get("proxy") or "").strip() or None
        no_proxy = bool(payload.get("no_proxy", False))
        mailto = (payload.get("mailto") or "").strip()

        job = state.create_job("Running single 4-DB lookup...")

        def _worker() -> None:
            stream = JobLogStream(job, state.lock)
            try:
                with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
                    rw_db = state.get_or_load_rw(proxy=None if no_proxy else proxy, force_reload=False)
                    client = HttpClient(
                        proxy=None if no_proxy else proxy,
                        mailto=mailto,
                        disable_system_proxy=no_proxy,
                    )

                    cleaned_doi = clean_doi(query)
                    if re.fullmatch(r"10\.\d{4,9}/\S+", cleaned_doi):
                        ref_obj = {
                            "num": 1,
                            "page": 0,
                            "raw": f"DOI: {cleaned_doi}",
                            "authors": "",
                            "first_author": "",
                            "title": "",
                            "journal": "",
                            "year": "",
                            "volume": "",
                            "pages": "",
                            "fpage": "",
                            "doi": cleaned_doi,
                        }
                        cr_meta = query_crossref(client, ref_obj, deep_title_search=False)
                        if cr_meta and cr_meta.get("title"):
                            auths_str = ", ".join(cr_meta.get("authors") or [])
                            pg_str = cr_meta.get("page") or ""
                            ref_obj.update({
                                "raw": f"{auths_str}. {cr_meta['title']}. {cr_meta.get('journal', '')} {cr_meta.get('year', '')}. doi:{cleaned_doi}",
                                "authors": auths_str,
                                "first_author": (cr_meta.get("authors") or [""])[0],
                                "title": cr_meta["title"],
                                "journal": cr_meta.get("journal") or "",
                                "year": cr_meta.get("year") or "",
                                "volume": cr_meta.get("volume") or "",
                                "pages": pg_str,
                                "fpage": pg_str.split("-")[0].strip() if pg_str else "",
                            })
                    else:
                        ref_obj = parse_single_reference(query, num=1, page=0)

                    doc_info = {
                        "doc_id": "SingleLookup",
                        "file_path": "",
                        "file_type": "txt",
                        "title": "Single 4-DB Lookup",
                        "ref_start_page": None,
                        "ref_count": 1,
                        "missing_nums": [],
                        "refs": [ref_obj],
                    }

                    result = run_pipeline(
                        documents=[doc_info],
                        rw_db=rw_db,
                        client=client,
                        cache_dir=None,
                        workers=4,
                        skip_context=True,
                    )
                stream.flush()
                with state.lock:
                    job["result"] = result
                    job["stage"] = "Completed"
                    job["state"] = "done"
            except Exception as e:
                stream.flush()
                with state.lock:
                    job["error"] = str(e)
                    job["state"] = "error"

        threading.Thread(target=_worker, daemon=True).start()
        return jsonify({"job_id": job["job_id"]})

    @app.post("/api/rw/update")
    def api_rw_update() -> Any:
        payload = request.get_json(force=True, silent=True) or {}
        proxy = None if payload.get("no_proxy") else ((payload.get("proxy") or "").strip() or None)
        job = state.create_job("Downloading latest Retraction Watch CSV...")

        def _worker() -> None:
            stream = JobLogStream(job, state.lock)
            try:
                with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
                    target = get_app_dir() / "data" / "retraction_watch.csv"
                    res = RetractionWatchDB.ensure_csv(target, proxy=proxy, force_update=True)
                    if not res or not res.exists():
                        raise RuntimeError("Failed to download Retraction Watch CSV. Check network or proxy.")
                    state.get_or_load_rw(proxy=proxy, force_reload=False)
                stream.flush()
                with state.lock:
                    job["stage"] = "Retraction Watch Updated"
                    job["state"] = "done"
            except Exception as e:
                stream.flush()
                with state.lock:
                    job["error"] = str(e)
                    job["state"] = "error"

        threading.Thread(target=_worker, daemon=True).start()
        return jsonify({"job_id": job["job_id"]})

    @app.post("/api/databases/ping")
    def api_db_ping() -> Any:
        payload = request.get_json(force=True, silent=True) or {}
        no_proxy = bool(payload.get("no_proxy", False))
        proxy = None if no_proxy else ((payload.get("proxy") or "").strip() or None)
        client = HttpClient(proxy=proxy, disable_system_proxy=no_proxy, timeout=8)

        probes = [
            (
                "pubmed",
                "PubMed (NCBI E-utilities)",
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi?db=pubmed&retmode=json",
                "Two-pass ecitmatch (with & without author) + efetch XML official retraction tags",
            ),
            (
                "crossref",
                "Crossref REST API",
                "https://api.crossref.org/works?rows=1",
                "Direct DOI lookup, bibliographic search, deep title fallback & update-to signals",
            ),
            (
                "openalex",
                "OpenAlex REST API",
                "https://api.openalex.org/works?per-page=1",
                "Batch 40-DOI is_retracted scanning & full-discipline title search fallback",
            ),
        ]

        out_dbs: list[dict[str, Any]] = []
        for pid, name, url, detail in probes:
            t0 = time.time()
            raw = client.get_bytes(url, timeout=8, retries=1)
            ms = int((time.time() - t0) * 1000)
            out_dbs.append({
                "id": pid,
                "name": name,
                "endpoint": url.split("?")[0],
                "status": "online" if raw else "offline",
                "latency_ms": ms if raw else None,
                "detail": detail,
            })

        rw = state.get_rw_status()
        out_dbs.append({
            "id": "retraction_watch",
            "name": "Retraction Watch Database",
            "endpoint": "https://gitlab.com/crossref/retraction-watch-data",
            "status": "ready" if rw["ready"] else "offline",
            "latency_ms": 0 if rw["ready"] else None,
            "detail": f"Local triple-indexed CC0 dataset ({rw['record_count']:,} records)",
        })
        return jsonify({"rw_status": rw, "databases": out_dbs})

    return app


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_for_port(port: int, timeout_sec: float = 5.0) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.25):
                return True
        except OSError:
            time.sleep(0.05)
    return False


_ACTIVE_WINDOW: Any = None
_WINDOW_MAXIMIZED: bool = False


class DesktopWindowBridge:
    """
    JS-to-Python bridge exposed as window.pywebview.api.
    IMPORTANT: Keep ZERO non-callable instance attributes on this class so pywebview's
    recursive API introspector never traverses .NET WinForms/WebView2 COM objects.
    """

    def minimize(self) -> None:
        if _ACTIVE_WINDOW is not None:
            _ACTIVE_WINDOW.minimize()

    def toggle_maximize(self) -> bool:
        global _WINDOW_MAXIMIZED
        if _ACTIVE_WINDOW is None:
            return False
        if _WINDOW_MAXIMIZED:
            _ACTIVE_WINDOW.restore()
            _WINDOW_MAXIMIZED = False
        else:
            _ACTIVE_WINDOW.maximize()
            _WINDOW_MAXIMIZED = True
        return _WINDOW_MAXIMIZED

    def close(self) -> None:
        if _ACTIVE_WINDOW is not None:
            _ACTIVE_WINDOW.destroy()

    def pick_file(self) -> str:
        if _ACTIVE_WINDOW is None:
            return _pick_via_tk(is_folder=False)
        import webview

        file_types = (
            "Supported Files (*.pdf;*.docx;*.bib;*.ris;*.txt;*.md)",
            "PDF Files (*.pdf)",
            "Word Documents (*.docx)",
            "BibTeX / RIS (*.bib;*.ris)",
            "All files (*.*)",
        )
        res = _ACTIVE_WINDOW.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=file_types)
        if res and len(res) > 0:
            return str(res[0])
        return ""

    def pick_folder(self) -> str:
        if _ACTIVE_WINDOW is None:
            return _pick_via_tk(is_folder=True)
        import webview

        res = _ACTIVE_WINDOW.create_file_dialog(webview.FOLDER_DIALOG)
        if res and len(res) > 0:
            return str(res[0])
        return ""


def main() -> int:
    # Full backwards-compatible --cli automation mode
    if "--cli" in sys.argv:
        sys.argv.remove("--cli")
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        return cli_main()

    _set_windows_app_id()

    web_mode = "--web" in sys.argv
    if web_mode:
        sys.argv.remove("--web")

    initial = ""
    if len(sys.argv) >= 2 and Path(sys.argv[1]).exists():
        initial = str(Path(sys.argv[1]).resolve())

    state = BackendState(initial_path=initial)
    flask_app = create_app(state)
    port = _pick_free_port()
    url = f"http://127.0.0.1:{port}/"

    # Use Werkzeug make_server directly (avoids Flask CLI/Click/Colorama stdout crashes in windowed EXE)
    http_server = make_server("127.0.0.1", port, flask_app, threaded=True)
    server_thread = threading.Thread(target=http_server.serve_forever, daemon=True)
    server_thread.start()
    _wait_for_port(port, timeout_sec=5.0)

    if web_mode:
        import webbrowser

        print(f"Ref Integrity Checker Web UI running at {url}")
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            http_server.shutdown()
            return 0

    # Warm up local Retraction Watch index silently in background so first check is instant
    threading.Thread(target=state.preload_rw_silent, daemon=True).start()

    try:
        global _ACTIVE_WINDOW
        import webview

        icon_path = get_app_icon_path()
        wv_storage = get_user_state_dir() / "webview2_cache"
        wv_storage.mkdir(parents=True, exist_ok=True)

        bridge = DesktopWindowBridge()
        win = webview.create_window(
            title=f"Ref Integrity Checker v{__version__}",
            url=url,
            width=1360,
            height=840,
            min_size=(1060, 680),
            frameless=True,
            easy_drag=False,
            focus=True,
            js_api=bridge,
            background_color="#F8FAFC",
        )
        _ACTIVE_WINDOW = win
        # Passing icon= explicitly both sets the 7-size Apple-style Win11 icon AND bypasses
        # pywebview's winforms ExtractIconW -> Int32(hicon) 64-bit handle overflow crash.
        webview.start(
            debug=False,
            private_mode=False,
            storage_path=str(wv_storage),
            icon=str(icon_path) if icon_path else None,
        )
        http_server.shutdown()
        return 0
    except Exception:
        err_trace = traceback.format_exc()
        crash_log = get_user_state_dir() / "crash.log"
        crash_log.write_text(
            f"[{datetime.now().isoformat()}] Modern WebView2 startup failed:\n{err_trace}\n",
            encoding="utf-8",
        )
        try:
            from gui_app import main as tk_main

            return tk_main()
        except Exception:
            tk_trace = traceback.format_exc()
            crash_log.write_text(
                f"[{datetime.now().isoformat()}] Both WebView2 and Tkinter failed:\n{err_trace}\n\n{tk_trace}\n",
                encoding="utf-8",
            )
            _show_win_error(
                "Ref Integrity Checker Startup Error",
                f"Failed to launch desktop UI. Crash details saved to:\n{crash_log}",
            )
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
