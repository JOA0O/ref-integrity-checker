"""Common utilities: text normalization, similarity metrics, author/year matching, and HTTP client."""

from __future__ import annotations

import json
import os
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from difflib import SequenceMatcher
from typing import Any, Iterable

from . import __version__

STOPWORDS = {
    "a", "an", "the", "of", "in", "on", "for", "to", "and", "or", "with", "by",
    "from", "at", "as", "into", "via", "through", "based", "using", "study",
    "between", "during", "after", "under", "over", "its", "their", "this", "that",
}

REPO_URL = "https://github.com/JOA0O/ref-integrity-checker"
DEFAULT_MAILTO = os.environ.get("REFCHECK_MAILTO", "").strip()
DEFAULT_UA = (
    f"RefIntegrityChecker/{__version__} ({REPO_URL}; mailto:{DEFAULT_MAILTO})"
    if DEFAULT_MAILTO
    else f"RefIntegrityChecker/{__version__} ({REPO_URL})"
)


def norm_text(s: str | None) -> str:
    """Lowercase, strip diacritics (NFKD), and normalize punctuation/dashes to ASCII spaces."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.lower()
    s = (
        s.replace("\u2010", "-")
        .replace("\u2011", "-")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2212", "-")
    )
    s = (
        s.replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def alnum_only(s: str | None) -> str:
    """Keep only lowercase ASCII alphanumerics after stripping diacritics (immune to PDF split words)."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s.lower())


def clean_doi(doi: str | None) -> str:
    """Normalize a DOI string to lowercase bare identifier (10.xxxx/...)."""
    if not doi:
        return ""
    d = doi.strip()
    d = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", d, flags=re.I)
    d = re.sub(r"^doi:\s*", "", d, flags=re.I)
    d = d.rstrip(".)];,")
    return d.lower().strip()


def token_scores(query: str, candidate: str) -> tuple[float, float]:
    """Return (jaccard, content_word_f1) between two titles."""
    nq, nc = norm_text(query), norm_text(candidate)
    if not nq or not nc:
        return 0.0, 0.0
    wq = [w for w in nq.split() if len(w) > 1]
    wc = [w for w in nc.split() if len(w) > 1]
    if not wq or not wc:
        return 0.0, 0.0
    sq, sc = set(wq), set(wc)
    cq = {w for w in sq if w not in STOPWORDS} or sq
    cc = {w for w in sc if w not in STOPWORDS} or sc
    jac = len(sq & sc) / len(sq | sc)
    rec = len(cq & cc) / len(cq)
    prec = len(cq & cc) / len(cc)
    f1 = (2 * rec * prec / (rec + prec)) if (rec + prec) > 0 else 0.0
    return jac, f1


def char_similarity(a: str | None, b: str | None) -> float:
    """Character-level similarity on alphanumeric-only strings (catches PDF split words)."""
    sa, sb = alnum_only(a), alnum_only(b)
    if not sa or not sb:
        return 0.0
    if len(sa) >= 20 and len(sb) >= 20:
        if sa in sb or sb in sa:
            ratio = SequenceMatcher(None, sa, sb).ratio()
            contain_bonus = min(len(sa), len(sb)) / max(len(sa), len(sb)) + 0.15
            return min(1.0, max(ratio, contain_bonus))
    return SequenceMatcher(None, sa, sb).ratio()


def title_contained_in_raw(candidate_title: str | None, raw_ref: str | None) -> bool:
    """Return True if candidate title's alphanumeric string is embedded inside raw reference."""
    ct = alnum_only(candidate_title)
    rt = alnum_only(raw_ref)
    return len(ct) >= 20 and ct in rt


def author_match(ref_authors: str | None, cand_surnames: Iterable[str] | None) -> bool | None:
    """Check whether any candidate surname appears in the reference's author text."""
    if not ref_authors or not cand_surnames:
        return None
    cand_list = [norm_text(x) for x in cand_surnames if x]
    if not cand_list:
        return None
    ra_words = set(norm_text(ref_authors).split())
    for cn in cand_list[:8]:
        toks = [t for t in cn.split() if len(t) >= 2]
        if any(t in ra_words for t in toks):
            return True
    fa_toks = [t for t in norm_text(ref_authors).split() if len(t) >= 3]
    if fa_toks:
        fa = fa_toks[0]
        if any(fa in cn or cn in fa for cn in cand_list[:4] if len(cn) >= 3):
            return True
    return False


def year_diff(y1: str | int | None, y2: str | int | None) -> int | None:
    """Absolute difference between two 4-digit publication years, or None."""
    s1 = str(y1 or "").strip()
    s2 = str(y2 or "").strip()
    if s1.isdigit() and s2.isdigit():
        return abs(int(s1) - int(s2))
    return None


class HttpClient:
    """Thread-safe urllib HTTP client supporting optional proxy, polite mailto, and retries."""

    def __init__(
        self,
        proxy: str | None = None,
        mailto: str = DEFAULT_MAILTO,
        timeout: int = 20,
        disable_system_proxy: bool = False,
    ) -> None:
        self.proxy = proxy.strip() if proxy else None
        self.disable_system_proxy = disable_system_proxy
        self.mailto = (mailto or "").strip()
        self.timeout = timeout
        self.ua = (
            f"RefIntegrityChecker/{__version__} ({REPO_URL}; mailto:{self.mailto})"
            if self.mailto
            else f"RefIntegrityChecker/{__version__} ({REPO_URL})"
        )
        self._tls = threading.local()

    def _get_opener(self) -> urllib.request.OpenerDirector:
        op = getattr(self._tls, "opener", None)
        if op is None:
            if self.proxy:
                handler = urllib.request.ProxyHandler({"http": self.proxy, "https": self.proxy})
                op = urllib.request.build_opener(handler)
            elif self.disable_system_proxy:
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            else:
                op = urllib.request.build_opener()
            op.addheaders = [("User-Agent", self.ua)]
            self._tls.opener = op
        return op

    def _append_mailto(self, url: str) -> str:
        if self.mailto and ("api.crossref.org" in url or "api.openalex.org" in url) and "mailto=" not in url:
            sep = "&" if "?" in url else "?"
            return f"{url}{sep}mailto={urllib.parse.quote(self.mailto)}"
        return url

    def get_bytes(self, url: str, timeout: int | None = None, retries: int = 3) -> bytes | None:
        url = self._append_mailto(url)
        op = self._get_opener()
        t = timeout or self.timeout
        for att in range(retries):
            try:
                with op.open(url, timeout=t) as resp:
                    return resp.read()
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                if e.code in (429, 500, 502, 503, 504) and att < retries - 1:
                    time.sleep(2.0 * (att + 1))
                    continue
                return None
            except Exception:
                if att < retries - 1:
                    time.sleep(1.2 * (att + 1))
                    continue
                return None
        return None

    def get_text(self, url: str, timeout: int | None = None, retries: int = 3) -> str:
        raw = self.get_bytes(url, timeout=timeout, retries=retries)
        return raw.decode("utf-8", errors="replace") if raw is not None else ""

    def get_json(self, url: str, timeout: int | None = None, retries: int = 3) -> Any:
        raw = self.get_bytes(url, timeout=timeout, retries=retries)
        if not raw:
            return None
        try:
            return json.loads(raw.decode("utf-8", errors="replace"))
        except Exception:
            return None

    def post_form_text(
        self,
        url: str,
        form_data: dict[str, str],
        timeout: int | None = None,
        retries: int = 3,
    ) -> str:
        data = urllib.parse.urlencode(form_data).encode("utf-8")
        op = self._get_opener()
        t = timeout or max(self.timeout, 35)
        for att in range(retries):
            try:
                req = urllib.request.Request(url, data=data)
                with op.open(req, timeout=t) as resp:
                    return resp.read().decode("utf-8", errors="replace")
            except Exception:
                if att < retries - 1:
                    time.sleep(2.0 * (att + 1))
                    continue
                return ""
        return ""
