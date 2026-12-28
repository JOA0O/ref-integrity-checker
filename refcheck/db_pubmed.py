"""Database 2: PubMed (NCBI E-utilities ecitmatch batch + efetch XML)."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from typing import Any

from .utils import HttpClient, clean_doi

ECITMATCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/ecitmatch.cgi"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

RETRACTION_PUBTYPES = {
    "retracted publication",
    "retraction of publication",
    "expression of concern",
}

RETRACTION_REFTYPES = {
    "retractionin",
    "retractionof",
    "expressionofconcernin",
    "expressionofconcernfor",
}


def batch_ecitmatch(
    client: HttpClient,
    refs: list[dict[str, Any]],
    batch_size: int = 100,
    sleep_sec: float = 0.35,
) -> dict[str, dict[str, Any]]:
    """
    Two-pass PubMed ecitmatch:
      Pass 1: journal|year|vol|fpage|first_author|occ_id|
      Pass 2 (for misses with valid journal+year+vol+fpage): omit author to detect
              volume/page occupied by another article (classic fabricated ref signal)
              or author diacritic/spelling diffs.
    Returns mapping occ_id -> {"pmid": str, "match_mode": "with_author"|"no_author"|"none", "raw_val": str}.
    """
    results: dict[str, dict[str, Any]] = {}

    # Pass 1: with first author
    for i in range(0, len(refs), batch_size):
        chunk = refs[i : i + batch_size]
        lines = []
        for r in chunk:
            j = (r.get("journal") or "").replace("|", " ").strip()
            y = (r.get("year") or "").replace("|", " ").strip()
            v = (r.get("volume") or "").replace("|", " ").strip()
            fp = (r.get("fpage") or "").replace("|", " ").strip()
            au = (r.get("first_author") or "").replace("|", " ").strip()
            lines.append(f"{j}|{y}|{v}|{fp}|{au}|{r['occ_id']}|")
        txt = client.post_form_text(
            ECITMATCH_URL,
            {"db": "pubmed", "retmode": "xml", "bdata": "\r".join(lines)},
        )
        for ln in txt.splitlines():
            parts = ln.split("|")
            if len(parts) >= 7:
                oid = parts[5].strip()
                val = parts[6].strip()
                if val.isdigit():
                    results[oid] = {"pmid": val, "match_mode": "with_author", "raw_val": val}
                else:
                    results[oid] = {"pmid": "", "match_mode": "none", "raw_val": val}
        if i + batch_size < len(refs):
            time.sleep(sleep_sec)

    # Pass 2: retry without author for misses that have journal+year+vol+fpage
    retry_refs = [
        r
        for r in refs
        if not (results.get(r["occ_id"]) or {}).get("pmid")
        and r.get("journal")
        and r.get("year")
        and r.get("volume")
        and r.get("fpage")
        and "INVALID_JOURNAL" not in ((results.get(r["occ_id"]) or {}).get("raw_val") or "")
    ]
    for i in range(0, len(retry_refs), batch_size):
        chunk = retry_refs[i : i + batch_size]
        lines = [
            f"{r['journal'].replace('|', ' ')}|{r['year']}|{r['volume']}|{r['fpage']}||{r['occ_id']}|"
            for r in chunk
        ]
        txt = client.post_form_text(
            ECITMATCH_URL,
            {"db": "pubmed", "retmode": "xml", "bdata": "\r".join(lines)},
        )
        for ln in txt.splitlines():
            parts = ln.split("|")
            if len(parts) >= 7:
                oid = parts[5].strip()
                val = parts[6].strip()
                if val.isdigit():
                    results[oid] = {"pmid": val, "match_mode": "no_author", "raw_val": val}
        if i + batch_size < len(retry_refs):
            time.sleep(sleep_sec)

    return results


def parse_pubmed_xml(xml_text: str) -> dict[str, dict[str, Any]]:
    """Parse PubMed efetch XML into dict[pmid -> metadata + retraction signals]."""
    out: dict[str, dict[str, Any]] = {}
    if not xml_text or "<PubmedArticle" not in xml_text:
        return out
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out

    for art in root.findall(".//PubmedArticle"):
        pmid_el = art.find(".//MedlineCitation/PMID")
        if pmid_el is None or not (pmid_el.text or "").strip():
            continue
        pmid = pmid_el.text.strip()

        title_el = art.find(".//Article/ArticleTitle")
        title = "".join(title_el.itertext()).strip() if title_el is not None else ""

        journal_el = art.find(".//Article/Journal/ISOAbbreviation")
        if journal_el is None or not (journal_el.text or "").strip():
            journal_el = art.find(".//Article/Journal/Title")
        journal = (journal_el.text or "").strip() if journal_el is not None else ""

        year = ""
        for yp in (
            ".//Article/Journal/JournalIssue/PubDate/Year",
            ".//Article/Journal/JournalIssue/PubDate/MedlineDate",
            ".//Article/ArticleDate/Year",
        ):
            yel = art.find(yp)
            if yel is not None and (yel.text or "").strip():
                txt = yel.text.strip()
                if len(txt) >= 4 and txt[:4].isdigit():
                    year = txt[:4]
                    break

        vol_el = art.find(".//Article/Journal/JournalIssue/Volume")
        volume = (vol_el.text or "").strip() if vol_el is not None else ""

        pg_el = art.find(".//Article/Pagination/MedlinePgn")
        pages = (pg_el.text or "").strip() if pg_el is not None else ""

        authors: list[str] = []
        for au in art.findall(".//Article/AuthorList/Author"):
            ln = au.find("LastName")
            if ln is not None and (ln.text or "").strip():
                authors.append(ln.text.strip())
            else:
                cn = au.find("CollectiveName")
                if cn is not None and (cn.text or "").strip():
                    authors.append(cn.text.strip())

        doi = ""
        for aid in art.findall(".//PubmedData/ArticleIdList/ArticleId"):
            if aid.attrib.get("IdType") == "doi" and (aid.text or "").strip():
                doi = clean_doi(aid.text)
                break
        if not doi:
            for eloc in art.findall(".//Article/ELocationID"):
                if eloc.attrib.get("EIdType") == "doi" and (eloc.text or "").strip():
                    doi = clean_doi(eloc.text)
                    break

        pub_types: list[str] = []
        retraction_signals: list[str] = []
        for pt in art.findall(".//Article/PublicationTypeList/PublicationType"):
            ptxt = (pt.text or "").strip()
            if ptxt:
                pub_types.append(ptxt)
                if ptxt.lower() in RETRACTION_PUBTYPES:
                    retraction_signals.append(f"PubMed_PubType:{ptxt}")

        retraction_comments: list[str] = []
        for cc in art.findall(".//MedlineCitation/CommentsCorrectionsList/CommentsCorrections"):
            rtype = (cc.attrib.get("RefType") or "").strip()
            if rtype.lower() in RETRACTION_REFTYPES:
                ref_src = (cc.findtext("RefSource") or "").strip()
                ref_pmid = (cc.findtext("PMID") or "").strip()
                retraction_comments.append(f"{rtype}:{ref_src}(PMID:{ref_pmid})")
                retraction_signals.append(f"PubMed_Comment:{rtype}:{ref_src}")

        out[pmid] = {
            "pmid": pmid,
            "doi": doi,
            "title": title,
            "journal": journal,
            "year": year,
            "volume": volume,
            "pages": pages,
            "authors": authors[:10],
            "pub_types": pub_types,
            "retraction_comments": retraction_comments,
            "is_retracted": bool(retraction_signals),
            "retraction_signals": sorted(set(retraction_signals)),
        }
    return out


def fetch_pubmed_records(
    client: HttpClient,
    pmids: list[str],
    batch_size: int = 180,
    sleep_sec: float = 0.35,
) -> dict[str, dict[str, Any]]:
    """Batch fetch PubMed XML metadata for a list of PMIDs."""
    unique_pmids = sorted({p for p in pmids if p and p.isdigit()})
    records: dict[str, dict[str, Any]] = {}
    for i in range(0, len(unique_pmids), batch_size):
        chunk = unique_pmids[i : i + batch_size]
        url = f"{EFETCH_URL}?db=pubmed&id={','.join(chunk)}&retmode=xml"
        xml_text = client.get_text(url, timeout=40)
        if xml_text:
            records.update(parse_pubmed_xml(xml_text))
        if i + batch_size < len(unique_pmids):
            time.sleep(sleep_sec)
    return records
