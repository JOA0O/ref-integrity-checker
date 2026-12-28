"""Database 4: OpenAlex REST API (batch DOI retraction check + fallback title search)."""

from __future__ import annotations

import time
import urllib.parse
from typing import Any

from .utils import (
    HttpClient,
    author_match,
    clean_doi,
    token_scores,
    year_diff,
)


def batch_check_dois(
    client: HttpClient,
    dois: list[str],
    batch_size: int = 40,
    sleep_sec: float = 0.25,
) -> dict[str, dict[str, Any]]:
    """
    Batch-query OpenAlex for a list of DOIs (40 per request) to check `is_retracted`
    and retrieve canonical metadata.
    """
    unique = sorted({clean_doi(d) for d in dois if clean_doi(d)})
    out: dict[str, dict[str, Any]] = {}
    for i in range(0, len(unique), batch_size):
        chunk = unique[i : i + batch_size]
        flt = "|".join(f"https://doi.org/{d}" for d in chunk)
        url = (
            "https://api.openalex.org/works?filter=doi:"
            + urllib.parse.quote(flt)
            + "&per-page=50&select=doi,title,is_retracted,publication_year,primary_location,authorships"
        )
        res = client.get_json(url, timeout=25)
        for w in (res or {}).get("results") or []:
            wd = clean_doi(w.get("doi"))
            if not wd:
                continue
            auths = []
            for a in (w.get("authorships") or [])[:8]:
                nm = ((a.get("author") or {}).get("display_name") or "").strip()
                if nm:
                    auths.append(nm.split()[-1])
            src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
            out[wd] = {
                "doi": wd,
                "title": w.get("title") or "",
                "year": str(w.get("publication_year") or ""),
                "journal": src,
                "authors": auths,
                "is_retracted": bool(w.get("is_retracted")),
            }
        if i + batch_size < len(unique):
            time.sleep(sleep_sec)
    return out


def search_openalex_by_title(
    client: HttpClient,
    ref: dict[str, Any],
) -> dict[str, Any] | None:
    """Fallback OpenAlex search by title for refs not resolved by PubMed or Crossref."""
    title = (ref.get("title") or "").strip()
    raw = (ref.get("raw") or "").strip()
    q_title = title if len(title) >= 6 else raw[:200]
    if not q_title:
        return None

    url = (
        "https://api.openalex.org/works?search="
        + urllib.parse.quote(q_title[:220])
        + "&per-page=4&select=doi,title,is_retracted,publication_year,primary_location,authorships,biblio"
    )
    res = client.get_json(url, timeout=20)
    items = (res or {}).get("results") or []
    if not items:
        return None

    best: dict[str, Any] | None = None
    best_sc = -1.0
    for w in items:
        ct = w.get("title") or ""
        jac, f1 = token_scores(q_title, ct)
        if f1 < 0.78 and raw:
            jac2, f12 = token_scores(ct, raw)
            if f12 > f1:
                jac, f1 = jac2, f12
        auths = []
        for a in (w.get("authorships") or [])[:8]:
            nm = ((a.get("author") or {}).get("display_name") or "").strip()
            if nm:
                auths.append(nm.split()[-1])
        aok = author_match(ref.get("authors") or raw, auths)
        cy = str(w.get("publication_year") or "")
        yd = year_diff(cy, ref.get("year"))
        bib = w.get("biblio") or {}
        vol = bib.get("volume") or ""
        fp = bib.get("first_page") or ""
        lp = bib.get("last_page") or ""
        pg = f"{fp}-{lp}" if (fp and lp and fp != lp) else fp
        doi = clean_doi(w.get("doi"))
        sigs = [f"OpenAlex:is_retracted=True({doi})"] if w.get("is_retracted") else []
        sc = f1 + (0.14 if aok is True else (-0.06 if aok is False else 0.0)) + (0.05 if yd == 0 else 0.0)
        if sc > best_sc:
            best_sc = sc
            best = {
                "source": "OpenAlex",
                "doi": doi,
                "title": ct,
                "year": cy,
                "journal": ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "",
                "volume": vol,
                "page": pg,
                "authors": auths,
                "author_ok": aok,
                "year_diff": yd,
                "jac": round(jac, 3),
                "f1": round(f1, 3),
                "score": round(sc, 4),
                "is_retracted": bool(w.get("is_retracted")),
                "retraction_signals": sigs,
            }
    return best
