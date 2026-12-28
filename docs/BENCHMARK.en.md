# Benchmark Report

> **English** | [简体中文](BENCHMARK.md)

This report presents end-to-end verification metrics for **Ref Integrity Checker v1.1.0** on **`RefIntegrity-Public-Bench-26`**, a 100% public, anonymized, and reproducible benchmark suite.

> Full dataset, ground truth labels, and raw JSON output are committed in [`benchmarks/benchmark_refs.txt`](../benchmarks/benchmark_refs.txt), [`benchmarks/ground_truth.json`](../benchmarks/ground_truth.json), and [`benchmarks/benchmark_results.json`](../benchmarks/benchmark_results.json).

---

## 1. Benchmark Suite Design

### 1.1 Offline Unit Tests (`tests/test_core.py`)
12 deterministic tests with zero network dependency (**12 / 12 passed in `0.007 s`**):
- Unicode NFKD diacritic normalization & DOI cleaning
- `Token F1` vs `char_sim` disambiguation under PDF split-word noise
- Author surname matching & year-difference checks
- Vancouver, APA, and short-title reference parsing
- Generic Open Access footer cleaning & range citation bracket parsing (`[3, 8, 11–15]`)
- Retraction Watch `.csv.gz` loading, DOI lookup, and split-safe `alnum` title lookup
- Retraction severity classification (isolating routine `Correction` / `Erratum`)

### 1.2 Live 4-Database Benchmark (`RefIntegrity-Public-Bench-26`)
26 public/synthetic references covering all 5 verdict levels and real-world editorial pitfalls:

| Verdict Class | Cases | Representative Scenarios |
|---|---:|---|
| `VERIFIED` | 10 | Vancouver & APA styles, missing DOIs, ultra-short title (*Deep learning*), non-PubMed CS conference (CVPR), and simulated PDF split-word noise (*engineer ing / CRIS PR-Cas9*) |
| `RETRACTED` | 7 | 6 landmark retractions (including diacritic author `Schön` & split-word no-DOI `Potti`) + 1 non-PubMed IEEE conference retraction |
| `EXPRESSION_OF_CONCERN` | 2 | 2 public pure Expressions of Concern in *Nature* & *Science* (not retracted) |
| `SUSPICIOUS_FABRICATED` | 4 | 2 fully hallucinated LLM citations + 2 **volume/page hijacking fakes** reusing real *Nature* / *Science* volume/page slots with fabricated authors & titles |
| `SUSPICIOUS_MISMATCH` | 3 | Real titles paired with fabricated authors, an 8-year publication error, or altered title + wrong year |

---

## 2. Measured Performance Summary

- **Tool Version**: `v1.1.0`
- **Run Timestamp (UTC)**: `2026-12-28T06:58:58Z`
- **Retraction Watch Snapshot**: `74,408` records (`114,203` DOI keys, `71,117` alnum title keys)

### 2.1 Overall Metrics

| Metric | Measured Result |
|---|---|
| **5-Class Exact Accuracy** | **26 / 26 (100.0%)** |
| **Binary Issue Detection Precision / Recall** | **100.0% / 100.0%** (TP=16, FP=0, FN=0, TN=10) |
| **False Positive Rate (Valid Refs)** | **0.0%** (0 / 10) |
| **High-Risk Recall** (`RETRACTED` + `EoC` + `FABRICATED`) | **100.0%** (13 / 13) |
| **Volume/Page Hijacking (`vp_conflict`) Caught** | **2 / 2 (100.0%)** |

### 2.2 Per-Class Precision, Recall & F1

| Verdict Class | Support | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `VERIFIED` | 10 | 10 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `RETRACTED` | 7 | 7 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `EXPRESSION_OF_CONCERN` | 2 | 2 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `SUSPICIOUS_FABRICATED` | 4 | 4 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| `SUSPICIOUS_MISMATCH` | 3 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 |

---

## 3. Single-Database vs. Four-Database Complementarity (9 Retraction / EoC Cases)

*(Note: Items confirmed with high confidence in Stage 1 PubMed route directly to Stage 3, so Crossref is invoked only on non-biomedical or unresolved entries.)*

| Ref # | Case | Expected | PubMed | Crossref | OpenAlex | Retraction Watch | 4-DB Joint Verdict |
|---:|---|---|:---:|:---:|:---:|:---:|:---:|
| #11 | Wakefield 1998 *Lancet* (no DOI) | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #12 | Mehra / Surgisphere 2020 *Lancet* | `RETRACTED` | ✅ | — | ❌ | ✅ | **RETRACTED** |
| #13 | Obokata 2014 *Nature* (no DOI) | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #14 | Hwang 2004 *Science* (no DOI) | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #15 | Schön 2001 *Nature* (diacritic author) | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #16 | Potti 2006 *Nat Med* (no DOI + split words) | `RETRACTED` | ✅ | — | ✅ | ✅ | **RETRACTED** |
| #17 | Wu et al. 2010 *Nature* | `EXPRESSION_OF_CONCERN` | ✅ | — | ❌ | ✅ | **EXPRESSION_OF_CONCERN** |
| #18 | Kolas et al. 2007 *Science* | `EXPRESSION_OF_CONCERN` | ✅ | — | ❌ | ✅ | **EXPRESSION_OF_CONCERN** |
| #26 | Krendzelak 2014 IEEE ICETA (non-PubMed) | `RETRACTED` | ❌ | ✅ | ✅ | ✅ | **RETRACTED** |
| **Total** | **Coverage Comparison** | **9 cases** | **8/9** | **1/9** *(routed)* | **6/9** | **9/9** | **9/9 (100%)** |

**Key Takeaways**:
- **PubMed alone** misses non-biomedical retractions such as IEEE conference papers (`#26`).
- **OpenAlex alone** does not expose `Expression of Concern` (`#17`, `#18`) and can miss certain retracted DOIs (`#12`).
- **Combining all 4 databases** delivers 100% cross-discipline coverage plus structured retraction dates, reasons, and retraction notice DOIs.

---

## 4. Notable Edge-Case Diagnostics

| Ref # | Edge Case | Token F1 | `char_sim` | Key Mechanism | Verdict |
|---:|---|---:|---:|---|---|
| #04 | Ultra-short title (*Deep learning*, 13 chars) | `1.00` | `1.00` | 6-char short-title threshold avoids raw-string fallback | `VERIFIED` ✅ |
| #09 | PDF split words (*engineer ing / CRIS PR-Cas9*) | `0.53` | `0.93` | `char_sim` secondary disambiguation prevents false alarm | `VERIFIED` ✅ |
| #15 | Diacritic surname (`Schön`) | `1.00` | `1.00` | NFKD diacritic normalization (`author_ok=True`) | `RETRACTED` ✅ |
| #16 | No DOI + split-word retracted paper | `0.50` | `1.00` | `char_sim` + Retraction Watch `alnum` index | `RETRACTED` ✅ |
| #21 / #22 | LLM volume/page hijacking (*Nature* / *Science*) | `0.46` / `0.67` | `0.43` / `0.56` | Authorless PubMed Pass 2 catches `vp_conflict` | `SUSPICIOUS_FABRICATED` ✅ |
| #23 | Authentic title & year with wrong authors | `1.00` | `1.00` | `author_ok=False` flags author misattribution | `SUSPICIOUS_MISMATCH` ✅ |

---

## 5. Stage Latency Breakdown

| Stage | Time | Notes |
|---|---:|---|
| Retraction Watch local index load | `1.74 s` | One-time load of `74,408` rows into 3 hash indices |
| Stage 1 · PubMed `ecitmatch` + `efetch` | `5.06 s` | 2 batch requests resolved 17/26 refs directly (65.4%) |
| Stage 2 · Crossref concurrent lookup (9 refs) | `39.06 s` | Includes 4 non-existent fakes triggering full search & retries |
| Stage 3 · OpenAlex batch DOI + 5 deep checks | `26.94 s` | Single batch for 23 DOIs; latency dominated by deep title fallbacks |
| Stage 4 · Retraction Watch cross-check & verdict | `< 0.01 s` | In-memory hash lookups |
| **Total Pipeline Time (excl. RW load)** | **`71.1 s`** | **`2.73 s / ref`** *(real manuscripts with few fake citations typically finish 100 refs in 20–40 s)* |

---

## 6. Reproducing the Benchmark

```bash
# 1. Offline unit tests (12 cases)
python -m unittest discover -s tests -v

# 2. Live 26-reference 4-database benchmark (optional: --proxy http://127.0.0.1:7890)
python benchmarks/run_benchmark.py
```

### Known Scope Limitations
1. Coverage focuses on English scholarly journals, conference proceedings, and preprints indexed by PubMed, Crossref, OpenAlex, or Retraction Watch. Non-English journals, unindexed book chapters, standards, and web URLs require manual verification.
2. End-to-end runtime depends on network latency and whether `REFCHECK_MAILTO` is configured for Crossref/OpenAlex polite pools.
