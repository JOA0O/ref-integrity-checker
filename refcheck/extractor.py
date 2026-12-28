"""Extract reference lists and in-text citation contexts from PDF, DOCX, and TXT/MD files."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .utils import clean_doi

FOOTER_NOISE_PATTERNS = [
    re.compile(r"This is an Open Access article distributed under the terms.*?properly cited\.?", re.S),
    re.compile(
        r"[A-Z][A-Za-z &\-]{3,60},\s*(?:19|20)\d{2},\s*\d+,\s*\d+[–-]\d+\s+"
        r"https?://(?:dx\.)?doi\.org/10\.\d{4,9}/\S+\s*"
        r"(?:Research Article|Review|Perspective|Editorial|Commentary|Original Article)?",
        re.I,
    ),
    re.compile(r"©\s*The Author\(s\)\s*(?:19|20)\d{2}\..*?Press\.?", re.S),
]

REF_SECTION_HEADERS = re.compile(
    r"^(?:\d+\.?\s*)?(?:References|REFERENCES|Bibliography|BIBLIOGRAPHY|Works\s+Cited|参考文献)\s*$"
)
POST_REF_HEADERS = re.compile(
    r"^(?:Author\s+Query|AUTHOR\s+QUERY|Query\s+No\.|Graphical\s+Abstract|Q1\s+Please|"
    r"Appendix|APPENDIX|Supplementary|Supporting\s+Information|Figure\s+Captions?|Tables?)\b",
    re.I,
)


ILLEGAL_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_footer_noise(s: str) -> str:
    s = s.replace("\xad", "").replace("\u00ad", "")
    s = ILLEGAL_XML_RE.sub("", s)
    for pat in FOOTER_NOISE_PATTERNS:
        s = pat.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def parse_single_reference(raw: str, num: int, page: int = 0) -> dict[str, Any]:
    """Parse authors, first_author, title, journal, year, volume, pages, DOI from a raw ref string."""
    raw = clean_footer_noise(raw)

    # DOI
    doi_m = re.search(r"(10\.\d{4,9}/[^\s,;]+)", raw)
    ref_doi = clean_doi(doi_m.group(1)) if doi_m else ""

    # Year (prefer last 4-digit year 1950-2029)
    year_matches = list(re.finditer(r"\b(19[5-9]\d|20[0-2]\d)\b", raw))
    ref_year = year_matches[-1].group(1) if year_matches else ""

    title_guess = ""
    journal_guess = ""
    vol_guess = ""
    pages_guess = ""
    authors_guess = ""

    # Pattern A: Vancouver / Oxford / Nature numeric style:
    # "Authors. Title. Journal Year;Vol(Issue):Pages."
    jy_m = re.search(r"\.\s+([^.]{2,95}?)\s+(19\d{2}|20\d{2})\s*[;:,]\s*([^.]+?)(?:\.|$)", raw)
    if jy_m:
        journal_guess = jy_m.group(1).strip()
        ref_year = jy_m.group(2)
        vp_part = jy_m.group(3).strip()
        vp_m = re.match(r"([A-Za-z0-9]+)(?:\([^)]*\))?\s*[:]\s*([A-Za-z0-9\-–—]+)", vp_part)
        if vp_m:
            vol_guess = vp_m.group(1)
            pages_guess = vp_m.group(2)
        else:
            vol_guess = vp_part[:30]
        before_j = raw[: jy_m.start()].strip()
        # Split authors vs title on period
        split_idx = None
        for pm in re.finditer(r"\.\s+", before_j):
            cand_auth = before_j[: pm.start()].strip()
            cand_title = before_j[pm.end() :].strip()
            if len(cand_title) >= 6 and len(cand_auth) >= 4:
                split_idx = pm
                break
        if split_idx:
            authors_guess = before_j[: split_idx.start()].strip()
            title_guess = before_j[split_idx.end() :].strip()
        else:
            title_guess = before_j
    else:
        # Pattern B: APA / Elsevier / Year-in-parentheses style:
        # "Authors (2023). Title. Journal, Vol(Issue), Pages."
        apa_m = re.search(r"\(\s*(19\d{2}|20\d{2})[a-z]?\s*\)\.?\s*(.+)", raw)
        if apa_m:
            authors_guess = raw[: apa_m.start()].strip().rstrip(".,")
            ref_year = apa_m.group(1)
            rest = apa_m.group(2).strip()
            # Title is usually up to first ". " or "? "
            t_m = re.search(r"^(.{12,}?)[.?]\s+(.+)$", rest)
            if t_m:
                title_guess = t_m.group(1).strip()
                j_part = t_m.group(2).strip()
                jm = re.match(r"([^,;0-9]{2,80})[,;\s]+(\d+)(?:\([^)]*\))?[,:\s]+([A-Za-z0-9\-–—]+)?", j_part)
                if jm:
                    journal_guess = jm.group(1).strip()
                    vol_guess = jm.group(2) or ""
                    pages_guess = jm.group(3) or ""
            else:
                title_guess = rest[:220]
        else:
            # Pattern C: generic sentence split
            parts = [p.strip() for p in re.split(r"\.\s+", raw) if p.strip()]
            if len(parts) >= 3:
                authors_guess = parts[0]
                title_guess = parts[1]
                journal_guess = re.sub(r"\b(19|20)\d{2}\b.*", "", parts[2]).strip(" ,;:")
            elif len(parts) == 2:
                authors_guess = parts[0]
                title_guess = parts[1]
            else:
                title_guess = raw[:200]

    # Clean title_guess
    title_guess = re.sub(r"https?://\S+", "", title_guess).strip(" .\"'“”")

    # First author surname
    first_author = ""
    if authors_guess:
        first_chunk = re.split(r"[,;]", authors_guess)[0].strip()
        toks = [t for t in first_chunk.split() if len(t) >= 2 and not re.fullmatch(r"[A-Z]{1,3}\.?", t)]
        if toks:
            first_author = toks[0].rstrip(",.")
        else:
            first_author = first_chunk.split()[0].rstrip(",.") if first_chunk.split() else ""
    elif raw:
        first_author = raw.split()[0].rstrip(",.")

    fpage = (pages_guess or "").split("-")[0].split("\u2013")[0].split("\u2014")[0].strip()

    return {
        "num": num,
        "page": page,
        "raw": raw,
        "authors": authors_guess,
        "first_author": first_author,
        "title": title_guess,
        "journal": journal_guess,
        "year": ref_year,
        "volume": vol_guess,
        "pages": pages_guess,
        "fpage": fpage,
        "doi": ref_doi,
    }


def _detect_is_two_column(page: Any) -> bool:
    """Line-level heuristic to decide if a PDF page uses a two-column layout."""
    w = page.rect.width
    h = page.rect.height
    d = page.get_text("dict")
    left_only = 0
    right_only = 0
    spanning = 0
    for b in d.get("blocks", []):
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            x0, y0, x1, y1 = ln["bbox"]
            if y0 < h * 0.06 or y0 > h * 0.93:
                continue
            lw = x1 - x0
            if lw < 25:
                continue
            if x1 < w * 0.53:
                left_only += 1
            elif x0 > w * 0.45:
                right_only += 1
            elif lw > w * 0.56:
                spanning += 1
    return (left_only >= 4 and right_only >= 4) and (left_only + right_only) > spanning * 1.5


def _extract_page_lines(page: Any, two_col: bool | None = None) -> list[tuple[int, float, float, str]]:
    """Extract cleaned lines in reading order from a PyMuPDF page."""
    w = page.rect.width
    h = page.rect.height
    if two_col is None:
        two_col = _detect_is_two_column(page)
    mid_x = w * 0.48
    d = page.get_text("dict")
    col_lines: dict[int, list[tuple[float, float, float, float, str]]] = {0: [], 1: []}

    for b in d.get("blocks", []):
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            x0, y0, x1, y1 = ln["bbox"]
            # Skip running headers/footers
            if y0 < h * 0.055 or y0 > h * 0.935:
                continue
            # Skip rotated vertical text
            dir_vec = ln.get("dir", (1, 0))
            if abs(dir_vec[1]) > 0.5:
                continue
            txt = "".join(sp["text"] for sp in ln.get("spans", [])).strip()
            txt = ILLEGAL_XML_RE.sub("", txt.replace("\xad", "").replace("\u00ad", ""))
            if not txt:
                continue
            # Skip margin line numbers
            if re.fullmatch(r"\d{1,3}", txt):
                width_ln = x1 - x0
                if width_ln < 24 and (x0 < w * 0.08 or (w * 0.44 < x0 < w * 0.53) or x0 > w * 0.91):
                    continue
            # Skip common OA footer / journal banner lines
            if (
                txt.startswith("This is an Open Access article")
                or txt.startswith("Creative Commons Attribution")
                or txt.startswith("which permits unrestricted reuse")
                or txt.startswith("original work is properly cited")
                or txt in ("Research Article", "Review", "Perspective", "Editorial", "Commentary")
                or txt.startswith("© The Author")
                or (
                    (y0 < h * 0.14 or y0 > h * 0.88)
                    and (
                        re.fullmatch(r"[A-Z][A-Za-z &\-]{3,60},\s*(?:19|20)\d{2},\s*\d+(?:\(\d+\))?,\s*\d+[–-]\d+", txt)
                        or re.fullmatch(r"https?://(?:dx\.)?doi\.org/10\.\d{4,9}/\S+", txt, re.I)
                    )
                )
            ):
                continue
            # Strip stray single margin artifact letter before ref number
            txt = re.sub(r"^[A-Z]\s+(\d{1,3}\.\s+[A-Z])", r"\1", txt)

            col = (0 if x0 < mid_x else 1) if two_col else 0
            col_lines[col].append((y0, x0, x1, y1, txt))

    ordered: list[tuple[int, float, float, str]] = []
    cols = (0, 1) if two_col else (0,)
    for col in cols:
        items = sorted(col_lines[col], key=lambda t: (round(t[0], 1), t[1]))
        merged: list[tuple[float, float, float, float, str]] = []
        for y0, x0, x1, y1, txt in items:
            if merged and abs(y0 - merged[-1][0]) < 2.8:
                py0, px0, px1, py1, ptxt = merged[-1]
                sep = "" if (ptxt.endswith("-") or txt.startswith((".", ",", ";", ":", ")"))) else " "
                merged[-1] = (py0, min(px0, x0), max(px1, x1), max(py1, y1), ptxt + sep + txt)
            else:
                merged.append((y0, x0, x1, y1, txt))
        for item in merged:
            ordered.append((col, item[0], item[1], item[4]))
    return ordered


def _join_raw_lines(raw_lines: list[str]) -> str:
    joined = ""
    for ln in raw_lines:
        ln = ln.strip()
        if not ln:
            continue
        if not joined:
            joined = ln
        elif joined.endswith("-") and not joined.endswith(" -") and not re.search(r"\d-$", joined):
            if "10." in joined[-25:] or "http" in joined[-35:]:
                joined = joined + ln
            elif re.search(r"[a-z]{3}-$", joined) and re.match(r"^[a-z]{2,}", ln):
                joined = joined[:-1] + ln
            else:
                joined = joined + ln
        else:
            joined = joined + " " + ln
    return joined


def _extract_pdf_title(doc: Any) -> str:
    art_page_idx = 0
    for i in range(min(5, len(doc))):
        t = doc[i].get_text("text")
        if "Author Query Form" in t or "AUTHOR QUERY FORM" in t:
            art_page_idx = i + 1
        else:
            break
    if art_page_idx >= len(doc):
        art_page_idx = 0

    p1 = doc[0].get_text("text")
    tm = re.search(r"Article Title:\s*(.+?)(?:\n|Author Query|$)", p1, re.S)
    if tm:
        return " ".join(tm.group(1).split())

    p_dict = doc[art_page_idx].get_text("dict")
    size_buckets: dict[float, list[tuple[float, float, str]]] = {}
    for b in p_dict.get("blocks", []):
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            y0 = ln["bbox"][1]
            if y0 > doc[art_page_idx].rect.height * 0.45:
                continue
            ltxt = "".join(sp["text"] for sp in ln.get("spans", [])).strip()
            if (
                not ltxt
                or re.match(r"^https?://(?:dx\.)?doi\.org/", ltxt, re.I)
                or re.match(r"^[A-Z][A-Za-z &\-]{3,60},\s*(?:19|20)\d{2},\s*\d+", ltxt)
            ):
                continue
            if ltxt.lower() in ("research article", "review", "perspective", "editorial", "commentary"):
                continue
            for sp in ln.get("spans", []):
                t = sp["text"].strip()
                if not t:
                    continue
                sz = round(sp["size"], 1)
                if sz >= 11.0:
                    size_buckets.setdefault(sz, []).append((y0, sp["bbox"][0], t))

    if size_buckets:
        best_sz = max(size_buckets.keys())
        spans = []
        for sz, lst in size_buckets.items():
            if sz >= best_sz - 1.8:
                spans.extend(lst)
        spans.sort(key=lambda x: (round(x[0], 1), x[1]))
        return re.sub(r"\s+", " ", " ".join(x[2] for x in spans).replace("\xad", "")).strip()
    return ""


def _split_numbered_lines(ref_lines: list[tuple[int, int, float, float, str]]) -> list[dict[str, Any]]:
    """Group reference lines into individual numbered references (supports '1. ', '[1] ', '(1) ')."""
    col_x0_samples: dict[int, list[float]] = {0: [], 1: []}
    for _, col, _, x0, _ in ref_lines:
        col_x0_samples.setdefault(col, []).append(x0)
    col_min_x0 = {
        c: (sorted(xs)[max(0, int(len(xs) * 0.05))] if xs else 0.0)
        for c, xs in col_x0_samples.items()
    }

    num_pat = re.compile(r"^(?:\[(\d{1,4})\]|\((\d{1,4})\)|(\d{1,4})\.)\s+(.*)$")
    refs: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    expected_num = 1

    for pno, col, _y0, x0, txt in ref_lines:
        m = num_pat.match(txt)
        is_new_ref = False
        num = 0
        rest = ""
        if m:
            num_str = m.group(1) or m.group(2) or m.group(3)
            num = int(num_str)
            rest = m.group(4).strip()
            near_left = (x0 - col_min_x0.get(col, 0.0)) < 26.0
            if num == expected_num:
                is_new_ref = True
            elif near_left and expected_num < num <= expected_num + 5:
                is_new_ref = True
            elif cur is None and num == 1:
                is_new_ref = True

        if is_new_ref:
            if cur is not None:
                refs.append(cur)
            cur = {"num": num, "page": pno, "raw_lines": [rest]}
            expected_num = num + 1
        elif cur is not None:
            cur["raw_lines"].append(txt.strip())

    if cur is not None:
        refs.append(cur)

    # Fallback: if no numbered refs detected (e.g., APA alphabetical list), treat each non-empty line/block as 1 ref
    if not refs and ref_lines:
        idx = 1
        for pno, _col, _y0, _x0, txt in ref_lines:
            if len(txt.strip()) >= 25:
                refs.append({"num": idx, "page": pno, "raw_lines": [txt.strip()]})
                idx += 1

    return refs


def extract_from_pdf(pdf_path: Path) -> dict[str, Any]:
    import pymupdf

    doc = pymupdf.open(str(pdf_path))
    n_pages = len(doc)
    title = _extract_pdf_title(doc)

    ref_lines: list[tuple[int, int, float, float, str]] = []
    in_refs = False
    ref_start_page = None

    for pno in range(n_pages):
        page = doc[pno]
        pt = page.get_text("text")
        if "Author Query Form" in pt or "AUTHOR QUERY FORM" in pt:
            if in_refs:
                in_refs = False
            continue
        lines = _extract_page_lines(page)
        for col, y0, x0, txt in lines:
            if not in_refs:
                if REF_SECTION_HEADERS.match(txt.strip()):
                    in_refs = True
                    ref_start_page = pno + 1
                    continue
            else:
                if POST_REF_HEADERS.match(txt.strip()):
                    in_refs = False
                    break
                ref_lines.append((pno + 1, col, y0, x0, txt))

    # If no explicit "References" header was found, check if the entire PDF is a standalone reference list
    if not ref_lines:
        for pno in range(n_pages):
            lines = _extract_page_lines(doc[pno])
            for col, y0, x0, txt in lines:
                ref_lines.append((pno + 1, col, y0, x0, txt))
        ref_start_page = 1

    doc.close()

    grouped = _split_numbered_lines(ref_lines)
    parsed = [parse_single_reference(_join_raw_lines(r["raw_lines"]), r["num"], r["page"]) for r in grouped]

    expected = set(range(1, parsed[-1]["num"] + 1)) if parsed else set()
    actual = {r["num"] for r in parsed}
    missing_nums = sorted(expected - actual)

    return {
        "doc_id": pdf_path.stem,
        "file_path": str(pdf_path),
        "file_type": "pdf",
        "title": title or pdf_path.stem,
        "ref_start_page": ref_start_page,
        "ref_count": len(parsed),
        "missing_nums": missing_nums,
        "refs": parsed,
    }


def extract_from_docx(docx_path: Path) -> dict[str, Any]:
    import docx

    d = docx.Document(str(docx_path))
    paras = [p.text.strip() for p in d.paragraphs if p.text and p.text.strip()]
    title = paras[0][:200] if paras else docx_path.stem

    in_refs = False
    ref_paras: list[str] = []
    for text in paras:
        if not in_refs:
            if REF_SECTION_HEADERS.match(text):
                in_refs = True
                continue
        else:
            if POST_REF_HEADERS.match(text):
                break
            ref_paras.append(text)

    if not ref_paras:
        # Standalone reference list in DOCX
        ref_paras = paras

    parsed: list[dict[str, Any]] = []
    num_pat = re.compile(r"^(?:\[(\d{1,4})\]|\((\d{1,4})\)|(\d{1,4})\.)\s+(.*)$")
    auto_idx = 1
    for p in ref_paras:
        if len(p) < 20:
            continue
        m = num_pat.match(p)
        if m:
            num = int(m.group(1) or m.group(2) or m.group(3))
            body = m.group(4).strip()
            auto_idx = num + 1
        else:
            num = auto_idx
            body = p
            auto_idx += 1
        parsed.append(parse_single_reference(body, num, page=0))

    return {
        "doc_id": docx_path.stem,
        "file_path": str(docx_path),
        "file_type": "docx",
        "title": title,
        "ref_start_page": None,
        "ref_count": len(parsed),
        "missing_nums": [],
        "refs": parsed,
    }


def extract_from_text(txt_path: Path) -> dict[str, Any]:
    text = txt_path.read_text(encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    # Find References header if present
    start_idx = 0
    for i, ln in enumerate(lines):
        if REF_SECTION_HEADERS.match(ln.lstrip("# ").strip()):
            start_idx = i + 1
            break

    ref_lines = lines[start_idx:]
    num_pat = re.compile(r"^(?:\[(\d{1,4})\]|\((\d{1,4})\)|(\d{1,4})\.)\s+(.*)$")
    parsed: list[dict[str, Any]] = []
    auto_idx = 1
    for ln in ref_lines:
        if len(ln) < 20:
            continue
        m = num_pat.match(ln)
        if m:
            num = int(m.group(1) or m.group(2) or m.group(3))
            body = m.group(4).strip()
            auto_idx = num + 1
        else:
            num = auto_idx
            body = ln
            auto_idx += 1
        parsed.append(parse_single_reference(body, num, page=0))

    return {
        "doc_id": txt_path.stem,
        "file_path": str(txt_path),
        "file_type": txt_path.suffix.lstrip(".").lower(),
        "title": txt_path.stem,
        "ref_start_page": None,
        "ref_count": len(parsed),
        "missing_nums": [],
        "refs": parsed,
    }


def _extract_first_author_surname(authors_str: str) -> str:
    if not authors_str:
        return ""
    first = re.split(r"\s+and\s+|;", authors_str, maxsplit=1, flags=re.I)[0].strip()
    if "," in first:
        return first.split(",", 1)[0].strip().strip("{}")
    toks = [t.strip("{},.") for t in first.split() if len(t.strip("{},.")) >= 2]
    return toks[-1] if toks else ""


def extract_from_bibtex(bib_path: Path) -> dict[str, Any]:
    """Parse standard BibTeX (.bib) entries without external dependencies."""
    text = bib_path.read_text(encoding="utf-8", errors="replace")
    entry_starts = [m.start() for m in re.finditer(r"@\w+\s*\{", text)]
    parsed: list[dict[str, Any]] = []

    for idx, start in enumerate(entry_starts):
        end = entry_starts[idx + 1] if idx + 1 < len(entry_starts) else len(text)
        block = text[start:end]
        if re.match(r"@(?:comment|preamble|string)\b", block, re.I):
            continue

        fields: dict[str, str] = {}
        for fm in re.finditer(
            r"\b([a-zA-Z][a-zA-Z0-9_-]*)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|\"([^\"]*)\"|(\d+))",
            block,
            re.S,
        ):
            key = fm.group(1).lower()
            val = fm.group(2) if fm.group(2) is not None else (fm.group(3) if fm.group(3) is not None else (fm.group(4) or ""))
            val = re.sub(r"\s+", " ", val.replace("{", "").replace("}", "")).strip()
            fields[key] = val

        title = fields.get("title", "")
        authors = fields.get("author", "")
        journal = fields.get("journal") or fields.get("booktitle") or ""
        year = re.sub(r"[^\d]", "", fields.get("year", ""))[:4]
        volume = fields.get("volume", "")
        pages = fields.get("pages", "").replace("--", "-")
        doi = clean_doi(fields.get("doi", ""))
        if not title and not doi:
            continue

        fpage = pages.split("-")[0].split("\u2013")[0].strip() if pages else ""
        raw_parts = [p for p in (authors, title, f"{journal} {year}".strip(), f"{volume}:{pages}".strip(":"), f"doi:{doi}" if doi else "") if p]
        parsed.append({
            "num": len(parsed) + 1,
            "page": 0,
            "raw": ". ".join(raw_parts),
            "authors": authors,
            "first_author": _extract_first_author_surname(authors),
            "title": title,
            "journal": journal,
            "year": year,
            "volume": volume,
            "pages": pages,
            "fpage": fpage,
            "doi": doi,
        })

    return {
        "doc_id": bib_path.stem,
        "file_path": str(bib_path),
        "file_type": "bib",
        "title": bib_path.stem,
        "ref_start_page": None,
        "ref_count": len(parsed),
        "missing_nums": [],
        "refs": parsed,
    }


def extract_from_ris(ris_path: Path) -> dict[str, Any]:
    """Parse standard RIS (.ris) bibliographic files."""
    text = ris_path.read_text(encoding="utf-8", errors="replace")
    records: list[dict[str, Any]] = []
    cur: dict[str, Any] = {"authors": []}

    def _flush() -> None:
        title = cur.get("title", "")
        doi = clean_doi(cur.get("doi", ""))
        if not title and not doi:
            return
        authors_list = cur.get("authors", [])
        authors = "; ".join(authors_list)
        journal = cur.get("journal", "")
        year = cur.get("year", "")
        volume = cur.get("volume", "")
        sp = cur.get("sp", "")
        ep = cur.get("ep", "")
        pages = f"{sp}-{ep}" if (sp and ep and sp != ep) else sp
        raw_parts = [p for p in (authors, title, f"{journal} {year}".strip(), f"{volume}:{pages}".strip(":"), f"doi:{doi}" if doi else "") if p]
        records.append({
            "num": len(records) + 1,
            "page": 0,
            "raw": ". ".join(raw_parts),
            "authors": authors,
            "first_author": _extract_first_author_surname(authors),
            "title": title,
            "journal": journal,
            "year": year,
            "volume": volume,
            "pages": pages,
            "fpage": sp,
            "doi": doi,
        })

    for line in text.splitlines():
        m = re.match(r"^([A-Z0-9]{2})\s{1,2}-\s*(.*)$", line.strip())
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if tag == "ER":
            _flush()
            cur = {"authors": []}
        elif tag in ("AU", "A1"):
            cur["authors"].append(val)
        elif tag in ("TI", "T1") and not cur.get("title"):
            cur["title"] = val
        elif tag in ("JO", "JF", "T2", "JA") and not cur.get("journal"):
            cur["journal"] = val
        elif tag in ("PY", "Y1") and not cur.get("year"):
            ym = re.search(r"(19|20)\d{2}", val)
            if ym:
                cur["year"] = ym.group(0)
        elif tag == "VL" and not cur.get("volume"):
            cur["volume"] = val
        elif tag == "SP" and not cur.get("sp"):
            cur["sp"] = val
        elif tag == "EP" and not cur.get("ep"):
            cur["ep"] = val
        elif tag == "DO" and not cur.get("doi"):
            cur["doi"] = val
    _flush()

    return {
        "doc_id": ris_path.stem,
        "file_path": str(ris_path),
        "file_type": "ris",
        "title": ris_path.stem,
        "ref_start_page": None,
        "ref_count": len(records),
        "missing_nums": [],
        "refs": records,
    }


def extract_document(path: Path) -> dict[str, Any]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return extract_from_pdf(path)
    if ext == ".docx":
        return extract_from_docx(path)
    if ext in (".txt", ".md"):
        return extract_from_text(path)
    if ext == ".bib":
        return extract_from_bibtex(path)
    if ext == ".ris":
        return extract_from_ris(path)
    raise ValueError(f"Unsupported input format: {path}")


def _citation_bracket_contains(bracket_inner: str, target_num: int) -> bool:
    """Return True if a citation bracket like '12, 15-18' includes target_num."""
    for part in re.split(r"[,;]", bracket_inner):
        part = part.strip()
        if not part:
            continue
        rng = re.match(r"^(\d+)\s*[-–—]\s*(\d+)$", part)
        if rng:
            lo, hi = int(rng.group(1)), int(rng.group(2))
            if lo <= target_num <= hi:
                return True
        elif part.isdigit() and int(part) == target_num:
            return True
    return False


def find_in_text_contexts(
    doc_info: dict[str, Any],
    ref_num: int,
    max_hits: int = 4,
) -> list[dict[str, Any]]:
    """Locate sentences in the manuscript body that cite [ref_num] (supports ranges like [10-14])."""
    fp = Path(doc_info["file_path"])
    ftype = doc_info.get("file_type", "")
    pages_text: list[tuple[int, str]] = []

    if ftype == "pdf" and fp.exists():
        import pymupdf

        doc = pymupdf.open(str(fp))
        ref_start = doc_info.get("ref_start_page") or (len(doc) + 1)
        for pno in range(len(doc)):
            txt = doc[pno].get_text("text").replace("\xad", "")
            if pno + 1 >= ref_start:
                idx = txt.find("References")
                if idx != -1:
                    pages_text.append((pno + 1, txt[:idx]))
                break
            pages_text.append((pno + 1, txt))
        doc.close()
    elif ftype == "docx" and fp.exists():
        import docx

        d = docx.Document(str(fp))
        buf = []
        for p in d.paragraphs:
            t = p.text.strip()
            if REF_SECTION_HEADERS.match(t):
                break
            if t:
                buf.append(t)
        pages_text.append((0, "\n".join(buf)))
    else:
        return []

    bracket_pat = re.compile(r"\[(\d+(?:\s*[-–—,;\s]\s*\d+)*)\]")
    hits: list[dict[str, Any]] = []
    for pno, txt in pages_text:
        flat = re.sub(r"\s+", " ", txt)
        for m in bracket_pat.finditer(flat):
            if _citation_bracket_contains(m.group(1), ref_num):
                s = max(0, m.start() - 140)
                e = min(len(flat), m.end() + 140)
                snippet = flat[s:e].strip()
                hits.append({"page": pno, "marker": m.group(0), "snippet": snippet})
                if len(hits) >= max_hits:
                    return hits
    return hits
