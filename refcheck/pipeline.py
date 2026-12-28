"""Four-database joint verification pipeline: PubMed + Crossref + OpenAlex + Retraction Watch."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from .db_crossref import query_crossref
from .db_openalex import batch_check_dois, search_openalex_by_title
from .db_pubmed import batch_ecitmatch, fetch_pubmed_records
from .db_retraction_watch import RetractionWatchDB
from .extractor import find_in_text_contexts
from .utils import (
    HttpClient,
    author_match,
    char_similarity,
    clean_doi,
    title_contained_in_raw,
    token_scores,
    year_diff,
)


def _classify_retraction_severity(signals: list[str], rw_hits: list[dict[str, Any]]) -> str:
    """
    Distinguish hard RETRACTED vs EXPRESSION_OF_CONCERN vs non-retraction (e.g. pure Correction).
    Returns 'RETRACTED', 'EXPRESSION_OF_CONCERN', or ''.
    """
    has_retract = False
    has_concern = False

    for rec in rw_hits:
        nat = (rec.get("nature") or "").lower()
        if "retract" in nat or "withdraw" in nat:
            has_retract = True
        elif "concern" in nat:
            has_concern = True
        elif "correction" in nat or "corrigendum" in nat or "erratum" in nat:
            continue
        else:
            has_retract = True

    for s in signals:
        sl = s.lower()
        if sl.startswith("rw_"):
            # Already handled via rw_hits above; guard if rw_hits wasn't passed
            if "expression of concern" in sl:
                has_concern = True
            elif "correction" in sl and "retract" not in sl:
                continue
            else:
                has_retract = True
        elif "expression of concern" in sl or "expressionofconcern" in sl:
            has_concern = True
        elif any(k in sl for k in ("retract", "withdraw", "is_retracted=true")):
            has_retract = True

    if has_retract:
        return "RETRACTED"
    if has_concern:
        return "EXPRESSION_OF_CONCERN"
    return ""


def _evaluate_match_quality(
    q_title: str,
    raw: str,
    ref_authors: str,
    ref_year: str,
    cand_title: str,
    cand_authors: list[str],
    cand_year: str,
) -> dict[str, Any]:
    jac, f1 = token_scores(q_title, cand_title)
    if f1 < 0.78 and raw:
        jac2, f12 = token_scores(cand_title, raw)
        if f12 > f1:
            jac, f1 = jac2, f12
    cs = char_similarity(q_title, cand_title)
    if title_contained_in_raw(cand_title, raw):
        cs = max(cs, 0.96)
    aok = author_match(ref_authors or raw, cand_authors)
    if aok is False and raw and ref_authors and raw != ref_authors:
        # Fallback to full raw string in case parser mis-split the author prefix
        if author_match(raw, cand_authors) is True:
            aok = True
    yd = year_diff(cand_year, ref_year)
    return {
        "jac": round(jac, 3),
        "f1": round(f1, 3),
        "char_sim": round(cs, 3),
        "author_ok": aok,
        "year_diff": yd,
    }


def run_pipeline(
    documents: list[dict[str, Any]],
    rw_db: RetractionWatchDB,
    client: HttpClient,
    cache_dir: Path | None = None,
    workers: int = 8,
    skip_context: bool = False,
) -> dict[str, Any]:
    """
    Execute 4-database reference integrity audit across one or more extracted documents.
    """
    t0 = time.time()
    if cache_dir:
        cache_dir.mkdir(parents=True, exist_ok=True)

    # Flatten all references with unique occurrence IDs
    doc_map = {d["doc_id"]: d for d in documents}
    all_refs: list[dict[str, Any]] = []
    for doc in documents:
        for r in doc["refs"]:
            occ_id = f"{doc['doc_id']}#{r['num']}"
            item = dict(r)
            item["occ_id"] = occ_id
            item["doc_id"] = doc["doc_id"]
            item["doc_title"] = doc.get("title", "")
            all_refs.append(item)

    total_refs = len(all_refs)
    print(f"\n[Pipeline] 共 {len(documents)} 篇文档，{total_refs} 条参考文献，开始四库联合核查...", flush=True)
    if total_refs == 0:
        return {"summary": {}, "documents": documents, "rows": []}

    # =========================================================================
    # Stage 1: PubMed batch ecitmatch + efetch XML
    # =========================================================================
    t_s1 = time.time()
    print(f"\n=== [Stage 1/4] PubMed 批量检索 (ecitmatch + efetch) ===", flush=True)
    ecit_map = batch_ecitmatch(client, all_refs)
    hit_pmids = [v["pmid"] for v in ecit_map.values() if v.get("pmid")]
    pm_records = fetch_pubmed_records(client, hit_pmids) if hit_pmids else {}
    print(
        f"  PubMed 命中 PMID: {len(hit_pmids)}/{total_refs} (唯一 PMID: {len(pm_records)}, 耗时 {time.time() - t0:.1f}s)",
        flush=True,
    )

    stage1_info: dict[str, dict[str, Any]] = {}
    need_stage2: list[dict[str, Any]] = []

    for r in all_refs:
        oid = r["occ_id"]
        ec = ecit_map.get(oid) or {}
        pmid = ec.get("pmid") or ""
        pm = pm_records.get(pmid) if pmid else None

        q_title = r["title"] if len(r.get("title") or "") >= 6 else r["raw"][:220]
        pm_eval = None
        vp_conflict = ""
        pm_verified = False

        if pm:
            pm_eval = _evaluate_match_quality(
                q_title, r["raw"], r.get("authors") or "", r.get("year") or "",
                pm["title"], pm["authors"], pm["year"],
            )
            best_sim = max(pm_eval["f1"], pm_eval["char_sim"])
            if best_sim >= 0.78 and pm_eval["author_ok"] is not False and (pm_eval["year_diff"] is None or pm_eval["year_diff"] <= 2):
                pm_verified = True
            elif best_sim >= 0.88 and (pm_eval["year_diff"] is None or pm_eval["year_diff"] <= 2):
                pm_verified = True
            elif best_sim < 0.45:
                # Same Journal + Year + Volume + First Page in PubMed belongs to a totally different paper!
                vp_conflict = (
                    f"卷期页码冲突: PubMed PMID:{pmid} ({pm['year']}, {pm['journal']} "
                    f"{pm['volume']}:{pm['pages']}) 实际为 {pm['authors'][:2]}《{pm['title'][:90]}》"
                )

        stage1_info[oid] = {
            "pm": pm,
            "pm_eval": pm_eval,
            "pm_verified": pm_verified,
            "vp_conflict": vp_conflict,
            "ecit_mode": ec.get("match_mode", "none"),
        }
        if not pm_verified:
            need_stage2.append(r)

    print(
        f"  Stage 1 直接确认: {total_refs - len(need_stage2)}/{total_refs} | "
        f"转入 Crossref 核验: {len(need_stage2)}",
        flush=True,
    )

    s1_elapsed = round(time.time() - t_s1, 2)
    # =========================================================================
    # Stage 2: Crossref concurrent lookup (with optional cache)
    # =========================================================================
    t_s2 = time.time()
    print(f"\n=== [Stage 2/4] Crossref 并发核验 ({len(need_stage2)} 条) ===", flush=True)
    cr_cache_path = cache_dir / "cache_crossref.json" if cache_dir else None
    cr_map: dict[str, Any] = {}
    if cr_cache_path and cr_cache_path.exists():
        try:
            cr_map = json.loads(cr_cache_path.read_text(encoding="utf-8"))
        except Exception:
            cr_map = {}

    todo_cr = [r for r in need_stage2 if r["occ_id"] not in cr_map]
    if todo_cr:
        done = 0
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(query_crossref, client, r, False): r["occ_id"] for r in todo_cr}
            for fut in as_completed(futs):
                oid = futs[fut]
                try:
                    cr_map[oid] = fut.result()
                except Exception:
                    cr_map[oid] = None
                done += 1
                if done % 50 == 0 or done == len(todo_cr):
                    print(f"  Crossref [{done}/{len(todo_cr)}] elapsed={time.time() - t0:.1f}s", flush=True)
                    if cr_cache_path:
                        cr_cache_path.write_text(json.dumps(cr_map, ensure_ascii=False), encoding="utf-8")

    s2_elapsed = round(time.time() - t_s2, 2)
    # =========================================================================
    # Stage 3: OpenAlex batch DOI retraction scan + deep fallback for unresolved
    # =========================================================================
    t_s3 = time.time()
    print(f"\n=== [Stage 3/4] OpenAlex 批量 DOI 撤稿扫描与深度补查 ===", flush=True)
    all_dois: set[str] = set()
    for r in all_refs:
        oid = r["occ_id"]
        if r.get("doi"):
            all_dois.add(clean_doi(r["doi"]))
        pm = stage1_info[oid].get("pm")
        if pm and pm.get("doi"):
            all_dois.add(clean_doi(pm["doi"]))
        cr = cr_map.get(oid)
        if cr and cr.get("doi"):
            all_dois.add(clean_doi(cr["doi"]))

    oa_doi_cache = cache_dir / "cache_openalex_dois.json" if cache_dir else None
    oa_by_doi: dict[str, Any] = {}
    if oa_doi_cache and oa_doi_cache.exists():
        try:
            oa_by_doi = json.loads(oa_doi_cache.read_text(encoding="utf-8"))
        except Exception:
            oa_by_doi = {}

    miss_dois = [d for d in sorted(all_dois) if d and d not in oa_by_doi]
    if miss_dois:
        oa_new = batch_check_dois(client, miss_dois)
        oa_by_doi.update(oa_new)
        if oa_doi_cache:
            oa_doi_cache.write_text(json.dumps(oa_by_doi, ensure_ascii=False), encoding="utf-8")

    oa_ret_count = sum(1 for v in oa_by_doi.values() if v.get("is_retracted"))
    print(
        f"  OpenAlex DOI 批量核验: 命中 {len(oa_by_doi)}/{len(all_dois)} 个唯一 DOI "
        f"(其中 is_retracted=True: {oa_ret_count})",
        flush=True,
    )

    # Identify still-unresolved refs for deep Crossref query.title + OpenAlex search
    deep_candidates: list[dict[str, Any]] = []
    for r in need_stage2:
        oid = r["occ_id"]
        cr = cr_map.get(oid)
        q_title = r["title"] if len(r.get("title") or "") >= 6 else r["raw"][:220]
        cr_ok = False
        if cr and cr.get("title"):
            ev = _evaluate_match_quality(
                q_title, r["raw"], r.get("authors") or "", r.get("year") or "",
                cr["title"], cr.get("authors") or [], cr.get("year") or "",
            )
            if max(ev["f1"], ev["char_sim"]) >= 0.80 and ev["author_ok"] is not False and (ev["year_diff"] is None or ev["year_diff"] <= 2):
                cr_ok = True
            elif ev["char_sim"] >= 0.90 and (ev["year_diff"] is None or ev["year_diff"] <= 2):
                cr_ok = True
        if not cr_ok:
            deep_candidates.append(r)

    deep_cr_map: dict[str, Any] = {}
    deep_oa_map: dict[str, Any] = {}
    if deep_candidates:
        print(f"  对 {len(deep_candidates)} 条未确认文献执行深度复核 (Crossref title + OpenAlex search)...", flush=True)
        with ThreadPoolExecutor(max_workers=min(workers, 6)) as ex:
            f_cr = {ex.submit(query_crossref, client, r, True): r["occ_id"] for r in deep_candidates}
            f_oa = {ex.submit(search_openalex_by_title, client, r): r["occ_id"] for r in deep_candidates}
            for fut in as_completed(f_cr):
                oid = f_cr[fut]
                try:
                    deep_cr_map[oid] = fut.result()
                except Exception:
                    deep_cr_map[oid] = None
            for fut in as_completed(f_oa):
                oid = f_oa[fut]
                try:
                    deep_oa_map[oid] = fut.result()
                except Exception:
                    deep_oa_map[oid] = None

        # Fetch OpenAlex is_retracted for any brand-new DOIs discovered in deep check
        extra_dois = []
        for oid in deep_cr_map:
            d = clean_doi((deep_cr_map.get(oid) or {}).get("doi"))
            if d and d not in oa_by_doi:
                extra_dois.append(d)
        if extra_dois:
            oa_by_doi.update(batch_check_dois(client, extra_dois))

    s3_elapsed = round(time.time() - t_s3, 2)
    # =========================================================================
    # Stage 4: Retraction Watch cross-check + unified verdict + in-text context
    # =========================================================================
    t_s4 = time.time()
    print(f"\n=== [Stage 4/4] Retraction Watch 交叉核验与综合判定 ===", flush=True)
    final_rows: list[dict[str, Any]] = []

    for r in all_refs:
        oid = r["occ_id"]
        s1 = stage1_info[oid]
        pm = s1["pm"]
        q_title = r["title"] if len(r.get("title") or "") >= 6 else r["raw"][:220]

        # Gather all candidate matches
        candidates: list[dict[str, Any]] = []

        if pm:
            ev = s1["pm_eval"] or _evaluate_match_quality(
                q_title, r["raw"], r.get("authors") or "", r.get("year") or "",
                pm["title"], pm["authors"], pm["year"],
            )
            candidates.append({
                "source": "PubMed",
                "doi": pm["doi"],
                "pmid": pm["pmid"],
                "title": pm["title"],
                "year": pm["year"],
                "journal": pm["journal"],
                "volume": pm["volume"],
                "page": pm["pages"],
                "authors": pm["authors"],
                **ev,
                "retraction_signals": list(pm.get("retraction_signals") or []),
            })

        for src_label, cand in (
            ("Crossref", cr_map.get(oid)),
            ("Crossref_Deep", deep_cr_map.get(oid)),
            ("OpenAlex", deep_oa_map.get(oid)),
        ):
            if not cand or not cand.get("title"):
                continue
            ev = _evaluate_match_quality(
                q_title, r["raw"], r.get("authors") or "", r.get("year") or "",
                cand["title"], cand.get("authors") or [], cand.get("year") or "",
            )
            candidates.append({
                "source": src_label,
                "doi": cand.get("doi") or "",
                "pmid": "",
                "title": cand["title"],
                "year": cand.get("year") or "",
                "journal": cand.get("journal") or "",
                "volume": cand.get("volume") or "",
                "page": cand.get("page") or "",
                "authors": cand.get("authors") or [],
                **ev,
                "retraction_signals": list(cand.get("retraction_signals") or []),
            })

        # Select best candidate
        best: dict[str, Any] | None = None
        if candidates:
            def _rank(c: dict[str, Any]) -> float:
                sim = max(c["f1"], c["char_sim"])
                bonus = 0.0
                if c["author_ok"] is True:
                    bonus += 0.14
                elif c["author_ok"] is False:
                    bonus -= 0.08
                if c["year_diff"] == 0:
                    bonus += 0.05
                elif c["year_diff"] is not None and c["year_diff"] >= 3:
                    bonus -= 0.06
                if c["source"] == "PubMed" and sim >= 0.78:
                    bonus += 0.02
                return sim + bonus

            candidates.sort(key=_rank, reverse=True)
            best = candidates[0]

        best_sim = max(best["f1"], best["char_sim"]) if best else 0.0
        best_doi = (best.get("doi") or "") if best else ""
        ref_doi = clean_doi(r.get("doi"))
        effective_doi = best_doi if best_sim >= 0.65 else ref_doi

        # Collect retraction signals across ALL 4 databases
        ret_signals: list[str] = []
        db_hits = {
            "PubMed": False,
            "Crossref": False,
            "OpenAlex": False,
            "RetractionWatch": False,
        }

        # 1) PubMed
        if pm and pm.get("is_retracted"):
            pm_ev = s1["pm_eval"] or {"f1": 0, "char_sim": 0}
            if max(pm_ev["f1"], pm_ev["char_sim"]) >= 0.65:
                db_hits["PubMed"] = True
                ret_signals.extend(pm.get("retraction_signals") or [])

        # 2) Crossref
        for c in candidates:
            if c["source"].startswith("Crossref") and c.get("retraction_signals") and max(c["f1"], c["char_sim"]) >= 0.65:
                db_hits["Crossref"] = True
                ret_signals.extend(c["retraction_signals"])

        # 3) OpenAlex
        if effective_doi and (oa_by_doi.get(effective_doi) or {}).get("is_retracted"):
            db_hits["OpenAlex"] = True
            ret_signals.append(f"OpenAlex:is_retracted=True({effective_doi})")
        for c in candidates:
            if c["source"] == "OpenAlex" and c.get("retraction_signals") and max(c["f1"], c["char_sim"]) >= 0.65:
                db_hits["OpenAlex"] = True
                ret_signals.extend(c["retraction_signals"])

        # 4) Retraction Watch (DOI + parsed_title + best_title)
        titles_for_rw = [r.get("title") or ""]
        if best and best_sim >= 0.65:
            titles_for_rw.append(best["title"])
        rw_hits = rw_db.lookup(doi=effective_doi, titles=titles_for_rw)
        for rec in rw_hits:
            nat = (rec.get("nature") or "").lower()
            if "correction" in nat and "retract" not in nat and "concern" not in nat:
                continue
            db_hits["RetractionWatch"] = True
            ret_signals.append(rw_db.format_signal(rec))

        ret_signals = sorted(set(ret_signals))
        ret_severity = _classify_retraction_severity(ret_signals, rw_hits)

        # Determine final status & diagnostic reason
        vp_conflict = s1["vp_conflict"]
        status = "VERIFIED"
        verdict_cn = "真实有效"
        risk_note = ""

        if ret_severity == "RETRACTED":
            status = "RETRACTED"
            verdict_cn = "已撤稿"
            hit_dbs = [k for k, v in db_hits.items() if v]
            risk_note = f"命中撤稿数据库: {', '.join(hit_dbs)}"
        elif ret_severity == "EXPRESSION_OF_CONCERN":
            status = "EXPRESSION_OF_CONCERN"
            verdict_cn = "关注声明(EoC)"
            hit_dbs = [k for k, v in db_hits.items() if v]
            risk_note = f"命中关注声明: {', '.join(hit_dbs)}"
        else:
            # Authenticity / fabrication decision
            aok = best["author_ok"] if best else None
            yd = best["year_diff"] if best else None

            if best and (
                (best_sim >= 0.80 and aok is not False and (yd is None or yd <= 2))
                or (best["char_sim"] >= 0.90 and aok is None and (yd is None or yd <= 2))
            ):
                status = "VERIFIED"
                verdict_cn = "真实有效"
                if vp_conflict and best["source"] != "PubMed":
                    risk_note = f"提示: 文献本身真实({best['source']}), 但原稿卷页可能写错({vp_conflict})"
            elif best and best_sim >= 0.65 and not (vp_conflict and aok is False and best_sim < 0.78):
                # Title partially matches, check author/year mismatch
                issues = []
                if aok is False:
                    issues.append("作者不符")
                if yd is not None and yd >= 3:
                    issues.append(f"年份相差{yd}年")
                if best_sim < 0.80:
                    issues.append(f"标题相似度偏低({best_sim:.2f})")
                if vp_conflict:
                    issues.append(vp_conflict)
                status = "SUSPICIOUS_MISMATCH"
                verdict_cn = "疑似元数据不符/错引"
                risk_note = "; ".join(issues)
            else:
                status = "SUSPICIOUS_FABRICATED"
                verdict_cn = "高危疑似虚假文献"
                reasons = [f"四大数据库均无可靠匹配(最高相似度 {best_sim:.2f})"]
                if vp_conflict:
                    reasons.append(vp_conflict)
                risk_note = "; ".join(reasons)

        # Extract RW structured details if any
        rw_date = ""
        rw_reason = ""
        rw_ret_doi = ""
        rw_nature = ""
        if rw_hits:
            rw_date = "; ".join(sorted({x["retraction_date"] for x in rw_hits if x.get("retraction_date")}))
            rw_reason = "; ".join(sorted({x["reason"] for x in rw_hits if x.get("reason")}))
            rw_ret_doi = "; ".join(sorted({x["retraction_doi"] for x in rw_hits if x.get("retraction_doi")}))
            rw_nature = "; ".join(sorted({x["nature"] for x in rw_hits if x.get("nature")}))

        # Extract in-text citation contexts for flagged references
        contexts: list[dict[str, Any]] = []
        if not skip_context and status != "VERIFIED":
            contexts = find_in_text_contexts(doc_map[r["doc_id"]], r["num"])

        final_rows.append({
            "occ_id": oid,
            "doc_id": r["doc_id"],
            "doc_title": r["doc_title"],
            "ref_num": r["num"],
            "ref_page": r.get("page", 0),
            "status": status,
            "verdict_cn": verdict_cn,
            "risk_note": risk_note,
            "raw": r["raw"],
            "parsed_authors": r.get("authors", ""),
            "parsed_title": r.get("title", ""),
            "parsed_journal": r.get("journal", ""),
            "parsed_year": r.get("year", ""),
            "parsed_volume": r.get("volume", ""),
            "parsed_pages": r.get("pages", ""),
            "parsed_doi": r.get("doi", ""),
            "best_source": best["source"] if best else "NONE",
            "best_f1": best["f1"] if best else 0.0,
            "best_char_sim": best["char_sim"] if best else 0.0,
            "best_author_ok": best["author_ok"] if best else None,
            "best_year_diff": best["year_diff"] if best else None,
            "best_doi": best_doi,
            "best_pmid": (best.get("pmid") or (pm["pmid"] if pm and best_sim >= 0.65 else "")) if best else "",
            "best_title": best["title"] if best else "",
            "best_journal": best["journal"] if best else "",
            "best_year": best["year"] if best else "",
            "best_authors": best["authors"] if best else [],
            "vp_conflict": vp_conflict,
            "db_retraction_hits": db_hits,
            "retraction_signals": ret_signals,
            "rw_nature": rw_nature,
            "rw_date": rw_date,
            "rw_reason": rw_reason,
            "rw_retraction_doi": rw_ret_doi,
            "in_text_contexts": contexts,
        })

    s4_elapsed = round(time.time() - t_s4, 2)
    counts = {
        "total_docs": len(documents),
        "total_refs": total_refs,
        "VERIFIED": sum(1 for x in final_rows if x["status"] == "VERIFIED"),
        "RETRACTED": sum(1 for x in final_rows if x["status"] == "RETRACTED"),
        "EXPRESSION_OF_CONCERN": sum(1 for x in final_rows if x["status"] == "EXPRESSION_OF_CONCERN"),
        "SUSPICIOUS_FABRICATED": sum(1 for x in final_rows if x["status"] == "SUSPICIOUS_FABRICATED"),
        "SUSPICIOUS_MISMATCH": sum(1 for x in final_rows if x["status"] == "SUSPICIOUS_MISMATCH"),
        "elapsed_sec": round(time.time() - t0, 1),
        "stage_timings": {
            "stage1_pubmed_sec": s1_elapsed,
            "stage2_crossref_sec": s2_elapsed,
            "stage3_openalex_sec": s3_elapsed,
            "stage4_verdict_sec": s4_elapsed,
        },
    }
    print(
        f"\n[Pipeline] 核查完成 ({counts['elapsed_sec']}s): "
        f"总计 {counts['total_refs']} | 真实有效 {counts['VERIFIED']} | "
        f"已撤稿 {counts['RETRACTED']} | 关注声明 {counts['EXPRESSION_OF_CONCERN']} | "
        f"高危疑似虚假 {counts['SUSPICIOUS_FABRICATED']} | 元数据不符 {counts['SUSPICIOUS_MISMATCH']}",
        flush=True,
    )

    return {
        "summary": counts,
        "documents": [
            {
                "doc_id": d["doc_id"],
                "title": d["title"],
                "file_path": d["file_path"],
                "ref_count": d["ref_count"],
                "missing_nums": d.get("missing_nums", []),
            }
            for d in documents
        ],
        "rows": final_rows,
    }
