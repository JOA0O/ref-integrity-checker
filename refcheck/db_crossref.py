"""Database 3: Crossref REST API (DOI lookup + bibliographic search + deep title search)."""

from __future__ import annotations

import urllib.parse
from typing import Any

from .utils import (
    HttpClient,
    author_match,
    clean_doi,
    token_scores,
    year_diff,
)

CR_SELECT = (
    "DOI,title,author,container-title,published-print,published-online,"
    "issued,volume,page,article-number,type,update-to,relation"
)

TITLE_RETRACTION_MARKERS = (
    "retracted:",
    "retraction:",
    "retraction notice",
    "retraction of",
    "withdrawn:",
    "withdrawal:",
    "expression of concern",
)


def _extract_cr_item(
    it: dict[str, Any],
    q_title: str,
    raw_ref: str,
    ref_authors: str,
    ref_year: str,
) -> dict[str, Any]:
    ct = (it.get("title") or [""])[0] if isinstance(it.get("title"), list) else (it.get("title") or "")
    jac, f1 = token_scores(q_title, ct)
    if f1 < 0.78 and raw_ref:
        jac2, f12 = token_scores(ct, raw_ref)
        if f12 > f1:
            jac, f1 = jac2, f12

    auths = [a.get("family", "") for a in (it.get("author") or []) if a.get("family")]
    aok = author_match(ref_authors or raw_ref, auths)

    cy = ""
    for yk in ("published-print", "published-online", "issued"):
        dp = (it.get(yk) or {}).get("date-parts")
        if dp and dp[0] and dp[0][0]:
            cy = str(dp[0][0])
            break
    yd = year_diff(cy, ref_year)

    sigs: list[str] = []
    ct_low = ct.lower()
    if any(w in ct_low for w in TITLE_RETRACTION_MARKERS):
        sigs.append(f"CR_title:{ct[:80]}")
    for u in it.get("update-to") or []:
        ut = (u.get("type") or "").lower()
        if any(w in ut for w in ("retract", "withdraw", "concern")):
            sigs.append(f"CR_update:{ut}:{clean_doi(u.get('DOI'))}")
    rel = it.get("relation") or {}
    for rk in rel:
        if any(w in rk.lower() for w in ("retract", "withdraw", "concern")):
            sigs.append(f"CR_rel:{rk}")

    score = f1 + (0.14 if aok is True else (-0.06 if aok is False else 0.0)) + (0.05 if yd == 0 else 0.0)
    return {
        "source": "Crossref",
        "doi": clean_doi(it.get("DOI")),
        "title": ct,
        "year": cy,
        "journal": (it.get("container-title") or [""])[0] if it.get("container-title") else "",
        "volume": it.get("volume") or "",
        "page": it.get("page") or it.get("article-number") or "",
        "authors": auths[:8],
        "author_ok": aok,
        "year_diff": yd,
        "jac": round(jac, 3),
        "f1": round(f1, 3),
        "score": round(score, 4),
        "retraction_signals": sorted(set(sigs)),
    }


def query_crossref(
    client: HttpClient,
    ref: dict[str, Any],
    deep_title_search: bool = False,
) -> dict[str, Any] | None:
    """Query Crossref by DOI first, then bibliographic query, and optionally query.title."""
    title = (ref.get("title") or "").strip()
    raw = (ref.get("raw") or "").strip()
    q_title = title if len(title) >= 6 else raw[:220]
    doi = clean_doi(ref.get("doi"))

    raw_items: list[dict[str, Any]] = []
    seen_dois: set[str] = set()

    def _add_item(it: dict[str, Any]) -> None:
        d = clean_doi(it.get("DOI"))
        if d and d in seen_dois:
            return
        if d:
            seen_dois.add(d)
        raw_items.append(it)

    # 1. Direct DOI lookup
    if doi:
        dj = client.get_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}", timeout=14)
        if dj and isinstance(dj.get("message"), dict):
            _add_item(dj["message"])

    # 2. Bibliographic search (when DOI absent or didn't resolve)
    if not raw_items:
        q_cr = f"{q_title} {ref.get('first_author', '')} {ref.get('year', '')}".strip()[:280]
        url = (
            "https://api.crossref.org/works?query.bibliographic="
            + urllib.parse.quote(q_cr)
            + f"&rows=4&select={CR_SELECT}"
        )
        cr_j = client.get_json(url, timeout=16)
        for it in ((cr_j or {}).get("message") or {}).get("items") or []:
            _add_item(it)

    # 3. Deep title search (for suspicious/unmatched refs)
    if deep_title_search and len(q_title) >= 12:
        url_t = (
            "https://api.crossref.org/works?query.title="
            + urllib.parse.quote(q_title[:220])
            + f"&rows=3&select={CR_SELECT}"
        )
        cr_t = client.get_json(url_t, timeout=16)
        for it in ((cr_t or {}).get("message") or {}).get("items") or []:
            _add_item(it)

    if not raw_items:
        return None

    scored = [
        _extract_cr_item(it, q_title, raw, ref.get("authors") or "", ref.get("year") or "")
        for it in raw_items
    ]
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[0]
