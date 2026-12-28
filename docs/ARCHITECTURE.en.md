# Technical Architecture & Core Algorithms

> **English** | [简体中文](ARCHITECTURE.md)

![Ref Integrity Checker Architecture](./architecture.en.svg)

## 1. Module Overview

| Module Path | Responsibility |
|---|---|
| [check_refs.py](../check_refs.py) | CLI entry point: argument parsing, batch document discovery, caching, and multi-format report export |
| [gui_app.py](../gui_app.py) | Desktop GUI (Tkinter): double-click launch, file/folder drag-and-drop, live KPI cards, thread-safe log stream, and `--cli` fallback |
| [refcheck/extractor.py](../refcheck/extractor.py) | Multi-format document extractor: 1/2-column PDF reading order restoration, header/footer & Author Query stripping, multi-style field parsing, and in-text citation context tracing |
| [refcheck/db_pubmed.py](../refcheck/db_pubmed.py) | **Database 1 — PubMed**: two-pass `ecitmatch` batch queries (with author + authorless) + `efetch` XML metadata and official retraction tag parser |
| [refcheck/db_crossref.py](../refcheck/db_crossref.py) | **Database 2 — Crossref**: direct `/works/{doi}`, `query.bibliographic`, deep `query.title`, and `update-to` / `relation` retraction signal extraction |
| [refcheck/db_openalex.py](../refcheck/db_openalex.py) | **Database 3 — OpenAlex**: batch DOI `is_retracted` scan (40 DOIs/request) and title-search fallback for unresolved items |
| [refcheck/db_retraction_watch.py](../refcheck/db_retraction_watch.py) | **Database 4 — Retraction Watch**: manages official Crossref CC0 CSV (supports `.csv` & bundled `.csv.gz`) with triple in-memory indexing (`DOI`, `NormTitle`, `Alnum`) |
| [refcheck/pipeline.py](../refcheck/pipeline.py) | Four-stage verification orchestrator: concurrent workers, `--resume` checkpointing, candidate ranking, similarity disambiguation, and 5-level classification |
| [refcheck/reporter.py](../refcheck/reporter.py) | Deliverable renderer: 4-Sheet color-coded Excel workbook (`.xlsx`) and structured Word audit report (`.docx`) |
| [refcheck/utils.py](../refcheck/utils.py) | Core utilities: Unicode NFKD diacritic normalization, DOI cleaning, Token F1 & `char_sim`, author/year comparison, and thread-safe `HttpClient` |

---

## 2. Progressive Four-Stage Pipeline

```mermaid
flowchart TB
    Input["Input Documents<br/>PDF (1/2-col) · DOCX · TXT/MD"] --> Ext["Extraction & Structuring<br/>extractor.py<br/>Authors / Title / Journal / Year / Vol-Page / DOI"]

    Ext --> S1["Stage 1: PubMed Batch Lookup<br/>Pass 1: ecitmatch with first author<br/>Pass 2: authorless ecitmatch (Vol/Page Hijacking trap)<br/>efetch XML official retraction metadata"]

    S1 -->|"High-confidence match<br/>(sim ≥ 0.78, author & year consistent)"| S3
    S1 -->|"Unmatched / Non-biomed / Conflict"| S2["Stage 2: Crossref Concurrent Lookup<br/>1. Direct /works/{doi} lookup<br/>2. Fallback query.bibliographic<br/>JSON cache for --resume recovery"]

    S2 --> S3["Stage 3: OpenAlex Batch Scan + Deep Check<br/>1. Scan all collected DOIs (40/req) for is_retracted<br/>2. Run Crossref query.title + OpenAlex search on unresolved refs"]

    S3 --> S4["Stage 4: Retraction Watch Cross-Check & Verdict<br/>In-memory triple index: DOI · NormTitle · Alnum<br/>Exclude pure Correction/Erratum noise<br/>Aggregate all 4 DBs into 5-level verdict"]

    S4 -->|"Flagged (non-VERIFIED) refs"| Ctx["In-Text Citation Context Tracer<br/>Locates page & [12]/[10-14] citing sentences"]
    S4 --> Out["Audit Deliverables<br/>4-Sheet Excel · Word Report · JSON · GUI"]
    Ctx --> Out
```

---

## 3. Five-Level Verdict Decision Tree

```mermaid
flowchart TD
    Start["Aggregate candidates & retraction signals across all 4 DBs<br/>Pick top-ranked candidate `best`"] --> RCheck{"Any retraction signal?<br/>(PubMed / Crossref / OpenAlex / RW;<br/>pure Correction/Erratum excluded)"}

    RCheck -->|"Retract / Withdraw in any DB"| V1["RETRACTED<br/>Red · High Risk"]
    RCheck -->|"Expression of Concern"| V2["EXPRESSION_OF_CONCERN<br/>Amber · Medium Risk"]
    RCheck -->|"No retraction/EoC signal"| SimCheck{"Best title similarity<br/>best_sim = max(Token F1, char_sim)"}

    SimCheck -->|"best_sim ≥ 0.80 & author_ok ≠ False & |Δyear| ≤ 2<br/>OR char_sim ≥ 0.90 & author_ok is None & |Δyear| ≤ 2"| V5["VERIFIED<br/>Green · Authentic"]
    SimCheck -->|"best_sim ≥ 0.65 (and NOT vp_conflict + author_ok=False + best_sim < 0.78)"| V4["SUSPICIOUS_MISMATCH<br/>Yellow · Metadata Conflict"]
    SimCheck -->|"best_sim < 0.65 or Vol/Page Hijacking confirmed"| V3["SUSPICIOUS_FABRICATED<br/>Dark Red · High Risk<br/>Attaches PubMed vp_conflict proof if found"]
```

---

## 4. Anti-False-Positive & Anti-Miss Mechanisms

### 4.1 Smart 1-Column / 2-Column PDF Layout Restoration
- **Line-level column heuristic (`_detect_is_two_column`)**: Evaluates left-only, right-only, and full-width spans to reconstruct natural reading order (left column top-to-bottom, then right column) without interleaving lines across columns.
- **Noise filtering**: Strips running headers/footers, rotated vertical banners, margin review line numbers, Author Query Forms, and generic Open Access copyright statements, while carefully preserving wrapped DOI lines inside reference entries.
- **Missing number detection**: Checks `1..N` sequence continuity and reports skipped reference numbers (`missing_nums`).

### 4.2 Authorless PubMed Pass 2: Catching LLM Volume/Page Hijacking
LLM-hallucinated references frequently combine a **real journal, real year, and real volume/page range** with **completely fabricated authors and title**.
- **Pass 1 (`ecitmatch` with first author)** fails because the author is fabricated.
- **Pass 2 (authorless `ecitmatch`)** retries unmatched entries that have `Journal + Year + Volume + FirstPage`.
- If PubMed resolves that exact volume/page to a completely different real article (`best_sim < 0.45`), the pipeline emits a `vp_conflict` proof identifying the real occupant article, preventing keyword coincidence from downgrading a fabricated reference into a minor mismatch.

### 4.3 `char_sim` Disambiguation & Unicode NFKD Normalization
- **Split-word resilience**: PDF hyphenation or kerning breaks (e.g., `genome engineer ing with CRIS PR-Cas9`) depress word-level `Token F1`. By combining `Token F1` with alphanumeric character-level similarity (`char_sim`) and substring containment (`title_contained_in_raw`), broken-word false positives are eliminated.
- **Diacritic normalization**: `norm_text()` and `alnum_only()` apply `unicodedata.normalize("NFKD")` to strip combining marks (`Schön` → `schon`, `Müller` → `muller`), preventing false author mismatches on non-ASCII surnames.
- **Author fallback check**: If structured author parsing misses a surname due to an unusual citation format, `_evaluate_match_quality()` performs a fallback check against the full raw reference string before concluding `author_ok = False`.

### 4.4 Retraction Watch Triple Index & Correction Isolation
- Loads 74,000+ records from Crossref's CC0 CSV in ~1.7 seconds into three in-memory hash tables: `by_doi`, `by_norm_title`, and `by_alnum_title` (punctuation/space-stripped, resilient to broken PDF words and missing DOIs).
- `_classify_retraction_severity()` cleanly isolates routine `Correction` / `Corrigendum` / `Erratum` records from genuine retractions and Expressions of Concern.
