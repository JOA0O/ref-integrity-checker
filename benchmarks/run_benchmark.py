#!/usr/bin/env python3
"""
End-to-end reproducible benchmark for Ref Integrity Checker.

Runs the full 4-database pipeline on `benchmarks/benchmark_refs.txt`,
compares predictions against `benchmarks/ground_truth.json`, and saves
structured metrics to `benchmarks/benchmark_results.json`.

Usage:
  python benchmarks/run_benchmark.py
  python benchmarks/run_benchmark.py --proxy http://127.0.0.1:7890
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

if sys.platform == "win32":
    if getattr(sys.stdout, "buffer", None) is not None:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    if getattr(sys.stderr, "buffer", None) is not None:
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

from refcheck import __version__
from refcheck.db_retraction_watch import RetractionWatchDB
from refcheck.extractor import extract_document
from refcheck.pipeline import run_pipeline
from refcheck.utils import DEFAULT_MAILTO, HttpClient

LABELS = [
    "VERIFIED",
    "RETRACTED",
    "EXPRESSION_OF_CONCERN",
    "SUSPICIOUS_FABRICATED",
    "SUSPICIOUS_MISMATCH",
]
HIGH_RISK_LABELS = {"RETRACTED", "EXPRESSION_OF_CONCERN", "SUSPICIOUS_FABRICATED"}


def compute_metrics(cases: list[dict], pred_by_num: dict[int, dict]) -> dict:
    total = len(cases)
    correct = 0
    confusion: dict[str, dict[str, int]] = {g: {p: 0 for p in LABELS} for g in LABELS}
    per_class: dict[str, dict] = {}
    details: list[dict] = []

    db_hit_matrix: list[dict] = []
    vp_conflict_detected = 0
    vp_conflict_expected = 0

    for c in cases:
        num = c["ref_num"]
        gold = c["expected"]
        row = pred_by_num.get(num, {})
        pred = row.get("status", "UNKNOWN")
        ok = pred == gold
        if ok:
            correct += 1
        if gold in confusion and pred in confusion[gold]:
            confusion[gold][pred] += 1

        if "hijacking" in c.get("category", "").lower():
            vp_conflict_expected += 1
            if row.get("vp_conflict"):
                vp_conflict_detected += 1

        if gold in ("RETRACTED", "EXPRESSION_OF_CONCERN"):
            db_hit_matrix.append({
                "ref_num": num,
                "expected": gold,
                "predicted": pred,
                "note": c["note"],
                "db_hits": row.get("db_retraction_hits", {}),
                "signal_count": len(row.get("retraction_signals") or []),
            })

        details.append({
            "ref_num": num,
            "category": c["category"],
            "note": c["note"],
            "expected": gold,
            "predicted": pred,
            "correct": ok,
            "best_source": row.get("best_source", ""),
            "best_f1": row.get("best_f1", 0.0),
            "best_char_sim": row.get("best_char_sim", 0.0),
            "author_ok": row.get("best_author_ok"),
            "year_diff": row.get("best_year_diff"),
            "vp_conflict": bool(row.get("vp_conflict")),
            "risk_note": row.get("risk_note", ""),
        })

    for lbl in LABELS:
        tp = confusion[lbl][lbl]
        fp = sum(confusion[g][lbl] for g in LABELS if g != lbl)
        fn = sum(confusion[lbl][p] for p in LABELS if p != lbl)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        per_class[lbl] = {
            "support": tp + fn,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }

    # Binary risk detection: any non-VERIFIED flagged as non-VERIFIED
    bin_tp = sum(1 for d in details if d["expected"] != "VERIFIED" and d["predicted"] != "VERIFIED")
    bin_fp = sum(1 for d in details if d["expected"] == "VERIFIED" and d["predicted"] != "VERIFIED")
    bin_fn = sum(1 for d in details if d["expected"] != "VERIFIED" and d["predicted"] == "VERIFIED")
    bin_tn = sum(1 for d in details if d["expected"] == "VERIFIED" and d["predicted"] == "VERIFIED")

    # High-risk recall (RETRACTED + EoC + FABRICATED flagged as high-risk)
    hr_total = sum(1 for d in details if d["expected"] in HIGH_RISK_LABELS)
    hr_hit = sum(1 for d in details if d["expected"] in HIGH_RISK_LABELS and d["predicted"] in HIGH_RISK_LABELS)

    # Single-DB vs 4-DB retraction/EoC coverage comparison
    single_db_coverage = Counter()
    joint_coverage = 0
    for item in db_hit_matrix:
        hits = item["db_hits"]
        any_hit = False
        for db_name in ("PubMed", "Crossref", "OpenAlex", "RetractionWatch"):
            if hits.get(db_name):
                single_db_coverage[db_name] += 1
                any_hit = True
        if any_hit:
            joint_coverage += 1

    return {
        "total_cases": total,
        "exact_correct": correct,
        "overall_accuracy": round(correct / total, 4) if total else 0.0,
        "binary_issue_detection": {
            "tp": bin_tp,
            "fp": bin_fp,
            "fn": bin_fn,
            "tn": bin_tn,
            "precision": round(bin_tp / (bin_tp + bin_fp), 4) if (bin_tp + bin_fp) else 0.0,
            "recall": round(bin_tp / (bin_tp + bin_fn), 4) if (bin_tp + bin_fn) else 0.0,
            "false_positive_rate": round(bin_fp / (bin_fp + bin_tn), 4) if (bin_fp + bin_tn) else 0.0,
        },
        "high_risk_recall": round(hr_hit / hr_total, 4) if hr_total else 0.0,
        "vp_conflict_detection": {
            "detected": vp_conflict_detected,
            "expected": vp_conflict_expected,
        },
        "retraction_eoc_db_coverage": {
            "total_retraction_eoc_cases": len(db_hit_matrix),
            "PubMed": single_db_coverage["PubMed"],
            "Crossref": single_db_coverage["Crossref"],
            "OpenAlex": single_db_coverage["OpenAlex"],
            "RetractionWatch": single_db_coverage["RetractionWatch"],
            "FourDB_Joint": joint_coverage,
        },
        "per_class": per_class,
        "confusion_matrix": confusion,
        "db_hit_matrix": db_hit_matrix,
        "details": details,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run RefIntegrity-Public-Bench-26 end-to-end benchmark")
    parser.add_argument("--proxy", default="", help="Optional HTTP/HTTPS proxy URL")
    parser.add_argument("--no-proxy", action="store_true", help="Disable system proxy")
    parser.add_argument("--mailto", default=DEFAULT_MAILTO, help="Optional polite pool email")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent worker count")
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent / "benchmark_results.json"),
        help="Path to write JSON benchmark report",
    )
    args = parser.parse_args()

    bench_dir = Path(__file__).resolve().parent
    refs_path = bench_dir / "benchmark_refs.txt"
    gt_path = bench_dir / "ground_truth.json"
    gt = json.loads(gt_path.read_text(encoding="utf-8"))

    proxy = None if args.no_proxy else (args.proxy.strip() or None)
    client = HttpClient(proxy=proxy, mailto=args.mailto, disable_system_proxy=args.no_proxy)

    t_rw0 = time.time()
    rw_path = RetractionWatchDB.ensure_csv(proxy=proxy, force_update=False)
    rw_db = RetractionWatchDB(rw_path)
    rw_db.load()
    rw_load_sec = round(time.time() - t_rw0, 2)

    doc_info = extract_document(refs_path)
    result = run_pipeline(
        documents=[doc_info],
        rw_db=rw_db,
        client=client,
        cache_dir=None,
        workers=args.workers,
        skip_context=True,
    )

    pred_by_num = {r["ref_num"]: r for r in result["rows"]}
    metrics = compute_metrics(gt["cases"], pred_by_num)

    payload = {
        "benchmark": gt["dataset_name"],
        "tool_version": __version__,
        "run_timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rw_record_count": rw_db.record_count,
        "timings": {
            "rw_load_sec": rw_load_sec,
            "pipeline_total_sec": result["summary"]["elapsed_sec"],
            "sec_per_ref": round(result["summary"]["elapsed_sec"] / max(1, len(gt["cases"])), 2),
            **result["summary"].get("stage_timings", {}),
        },
        "metrics": metrics,
    }

    out_path = Path(args.out)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 72)
    print(f"Benchmark: {gt['dataset_name']}  |  Exact Accuracy: {metrics['exact_correct']}/{metrics['total_cases']} ({metrics['overall_accuracy']*100:.1f}%)")
    print(f"Binary Issue Detection -> Precision: {metrics['binary_issue_detection']['precision']*100:.1f}% | Recall: {metrics['binary_issue_detection']['recall']*100:.1f}% | FPR: {metrics['binary_issue_detection']['false_positive_rate']*100:.1f}%")
    print(f"High-Risk Recall: {metrics['high_risk_recall']*100:.1f}% | Volume/Page Hijack Detected: {metrics['vp_conflict_detection']['detected']}/{metrics['vp_conflict_detection']['expected']}")
    cov = metrics["retraction_eoc_db_coverage"]
    print(
        f"Retraction/EoC Coverage ({cov['total_retraction_eoc_cases']} cases) -> "
        f"PubMed: {cov['PubMed']} | Crossref: {cov['Crossref']} | OpenAlex: {cov['OpenAlex']} | "
        f"RetractionWatch: {cov['RetractionWatch']} | 4-DB Joint: {cov['FourDB_Joint']}"
    )
    print(f"Timings -> RW Load: {rw_load_sec}s | Pipeline: {payload['timings']['pipeline_total_sec']}s ({payload['timings']['sec_per_ref']}s/ref)")
    print("=" * 72)
    for d in metrics["details"]:
        mark = "PASS" if d["correct"] else "FAIL"
        print(
            f"  [{mark}] #{d['ref_num']:02d} exp={d['expected']:<22} pred={d['predicted']:<22} "
            f"src={d['best_source']:<13} f1={d['best_f1']:.2f} csim={d['best_char_sim']:.2f} "
            f"aok={str(d['author_ok']):<5} yd={str(d['year_diff']):<4} vp={d['vp_conflict']}"
        )
    print(f"\nSaved full JSON results to: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
