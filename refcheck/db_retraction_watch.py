"""Database 1: Retraction Watch (official Crossref GitLab CSV, supports .csv and bundled .csv.gz)."""

from __future__ import annotations

import csv
import gzip
import io
import shutil
import sys
import urllib.request
from pathlib import Path
from typing import Any

from .utils import DEFAULT_UA, alnum_only, clean_doi, norm_text

RW_URL = "https://gitlab.com/crossref/retraction-watch-data/-/raw/main/retraction_watch.csv"


def get_app_dir() -> Path:
    """Return the directory where the executable (or script) resides."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_bundled_data_dir() -> Path:
    """Return PyInstaller _MEIPASS data dir when frozen, else local data/ dir."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "data"
    return Path(__file__).resolve().parent.parent / "data"


class RetractionWatchDB:
    """In-memory index of Retraction Watch records by DOI, normalized title, and alnum title."""

    def __init__(self, csv_path: Path | None) -> None:
        self.csv_path = csv_path
        self.by_doi: dict[str, list[dict[str, Any]]] = {}
        self.by_norm_title: dict[str, list[dict[str, Any]]] = {}
        self.by_alnum_title: dict[str, list[dict[str, Any]]] = {}
        self.record_count = 0

    @classmethod
    def resolve_local_file(cls, custom_path: Path | None = None) -> Path | None:
        """
        Priority order:
          1. Explicit custom_path
          2. User-updated CSV next to exe/script: <app_dir>/data/retraction_watch.csv
          3. Bundled gzip inside exe or repo: <bundled_data>/retraction_watch.csv.gz
          4. Local uncompressed CSV in repo: <bundled_data>/retraction_watch.csv
        """
        candidates: list[Path] = []
        if custom_path:
            candidates.append(custom_path)
        app_data = get_app_dir() / "data"
        bundled = get_bundled_data_dir()
        candidates.extend([
            app_data / "retraction_watch.csv",
            app_data / "retraction_watch.csv.gz",
            bundled / "retraction_watch.csv.gz",
            bundled / "retraction_watch.csv",
        ])
        for p in candidates:
            if p.exists() and p.stat().st_size > 100_000:
                return p
        return None

    @classmethod
    def ensure_csv(
        cls,
        target_path: Path | None = None,
        proxy: str | None = None,
        force_update: bool = False,
    ) -> Path | None:
        """Return an existing local CSV/CSV.GZ, or download the latest CSV from Crossref GitLab."""
        if not force_update:
            found = cls.resolve_local_file(target_path)
            if found is not None:
                return found

        save_path = target_path or (get_app_dir() / "data" / "retraction_watch.csv")
        save_path.parent.mkdir(parents=True, exist_ok=True)

        proxies_to_try: list[str | None] = []
        if proxy:
            proxies_to_try.append(proxy)
        proxies_to_try.append(None)

        for px in proxies_to_try:
            try:
                if px:
                    opener = urllib.request.build_opener(
                        urllib.request.ProxyHandler({"http": px, "https": px})
                    )
                else:
                    opener = urllib.request.build_opener()
                opener.addheaders = [("User-Agent", DEFAULT_UA)]
                print(f"[RetractionWatch] 正在下载官方最新 CSV (proxy={px or '直连'})...", flush=True)
                with opener.open(RW_URL, timeout=60) as resp:
                    content = resp.read()
                if len(content) > 1_000_000:
                    save_path.write_bytes(content)
                    print(f"[RetractionWatch] 更新成功: {len(content):,} bytes -> {save_path}", flush=True)
                    return save_path
            except Exception as e:
                print(f"[RetractionWatch] 下载失败 (proxy={px or '直连'}): {e}", flush=True)

        return cls.resolve_local_file(target_path)

    def load(self) -> None:
        if not self.csv_path or not self.csv_path.exists():
            print("[RetractionWatch] 警告: 未找到本地撤稿库，将跳过 Retraction Watch 索引。", flush=True)
            return

        if self.csv_path.suffix.lower() == ".gz":
            raw_stream = gzip.open(self.csv_path, "rt", encoding="utf-8", errors="replace")
        else:
            raw_stream = open(self.csv_path, "r", encoding="utf-8", errors="replace")

        with raw_stream as f:
            reader = csv.DictReader(f)
            for row in reader:
                self.record_count += 1
                rec = {
                    "record_id": row.get("Record ID", ""),
                    "title": (row.get("Title") or "").strip(),
                    "journal": (row.get("Journal") or "").strip(),
                    "publisher": (row.get("Publisher") or "").strip(),
                    "author": (row.get("Author") or "").strip(),
                    "retraction_date": (row.get("RetractionDate") or "").strip(),
                    "original_date": (row.get("OriginalPaperDate") or "").strip(),
                    "retraction_doi": clean_doi(row.get("RetractionDOI")),
                    "original_doi": clean_doi(row.get("OriginalPaperDOI")),
                    "retraction_pmid": (row.get("RetractionPubMedID") or "").strip(),
                    "original_pmid": (row.get("OriginalPaperPubMedID") or "").strip(),
                    "nature": (row.get("RetractionNature") or "").strip(),
                    "reason": (row.get("Reason") or "").strip(),
                }
                for col in ("original_doi", "retraction_doi"):
                    d = rec[col]
                    if d and d not in ("unavailable", "none", "0", ""):
                        self.by_doi.setdefault(d, []).append(rec)
                nt = norm_text(rec["title"])
                if len(nt) >= 20:
                    self.by_norm_title.setdefault(nt, []).append(rec)
                na = alnum_only(rec["title"])
                if len(na) >= 25:
                    self.by_alnum_title.setdefault(na, []).append(rec)

        src_tag = "内置压缩库" if self.csv_path.suffix.lower() == ".gz" else str(self.csv_path.name)
        print(
            f"[RetractionWatch] 已加载 {self.record_count:,} 条记录 "
            f"(来源: {src_tag}, DOI索引 {len(self.by_doi):,}, 标题索引 {len(self.by_alnum_title):,})",
            flush=True,
        )

    def lookup(
        self,
        doi: str | None = None,
        titles: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Return deduplicated Retraction Watch records matching DOI or any candidate title."""
        hits: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        def _add(rec: dict[str, Any], match_via: str) -> None:
            key = f"{rec.get('record_id')}|{rec.get('original_doi')}|{rec.get('retraction_date')}"
            if key not in seen_ids:
                seen_ids.add(key)
                item = dict(rec)
                item["match_via"] = match_via
                hits.append(item)

        cd = clean_doi(doi)
        if cd and cd in self.by_doi:
            for rec in self.by_doi[cd]:
                _add(rec, "RW_DOI")

        for t in titles or []:
            if not t:
                continue
            nt = norm_text(t)
            if len(nt) >= 20 and nt in self.by_norm_title:
                for rec in self.by_norm_title[nt]:
                    _add(rec, "RW_TITLE")
            na = alnum_only(t)
            if len(na) >= 25 and na in self.by_alnum_title:
                for rec in self.by_alnum_title[na]:
                    _add(rec, "RW_ALNUM")

        return hits

    @staticmethod
    def format_signal(rec: dict[str, Any]) -> str:
        via = rec.get("match_via", "RW")
        nature = rec.get("nature") or "Retraction"
        rdate = rec.get("retraction_date") or ""
        odoi = rec.get("original_doi") or ""
        reason = (rec.get("reason") or "")[:120]
        return f"{via}:{nature}|{rdate}|{odoi}|{reason}"
