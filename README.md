<p align="center">
  <img src="assets/app-icon.png" width="96" height="96" alt="Ref Integrity Checker App Icon" />
</p>

<h1 align="center">Ref Integrity Checker</h1>

<p align="center">
  <strong>Four-Database Academic Reference Integrity &amp; Retraction Checker</strong><br/>
  <sub>参考文献撤稿与真实性四库联合核查工具 · PubMed · Crossref · OpenAlex · Retraction Watch</sub>
</p>

<p align="center">
  <strong>English</strong> &nbsp;|&nbsp; <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/JOA0O/ref-integrity-checker/releases"><img src="https://img.shields.io/badge/release-v2.0.1-0F2942?style=flat-square" alt="Release v2.0.1" /></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+" />
  <a href="docs/BENCHMARK.en.md"><img src="https://img.shields.io/badge/Bench--26_Accuracy-100%25_(26%2F26)-2E7D32?style=flat-square" alt="Benchmark 100%" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MITNC--1.1-475569?style=flat-square" alt="License: MITNC-1.1" /></a>
</p>

---

**Ref Integrity Checker** is an automated bibliography auditing tool built for journal editors, peer reviewers, and academic authors. By cross-referencing **PubMed**, **Crossref**, **OpenAlex**, and the **Retraction Watch Database** in a unified four-stage pipeline, it screens manuscripts for **retracted papers**, **Expressions of Concern (EoC)**, **LLM-hallucinated / fabricated citations**, and **severe author/year metadata mismatches**—tracing in-text citation contexts back to the manuscript body and delivering color-coded Excel workbooks, structured Word reports, and JSON exports.

> **中文简介**：面向学术期刊编辑、审稿人与科研作者的自动化参考文献完整性核查工具。联合检索 **PubMed · Crossref · OpenAlex · Retraction Watch** 四大权威数据库，一次性筛查 **已撤稿文献**、**关注声明 (EoC)**、**AI 编造/卷页劫持假文献** 与 **作者/年份严重错引**，支持 PDF（单/双栏）/ Word / TXT 批量核查、正文引用上下文回扫、桌面 GUI 与免安装 Windows EXE。完整中文说明请查看 **[README.zh-CN.md](README.zh-CN.md)**。

---

## Desktop UI Preview (Windows 11 Fluent Design)

![Ref Integrity Checker Win11 Fluent UI](.stitch/designs/batch-check.png)

> **v2.0.0 Modern Desktop App (`desktop_app.py` + React/TypeScript/Vite + pywebview)**: Frameless Windows 11 Fluent Design with translucent Mica sidebar, drag-and-drop **PDF / DOCX / BibTeX / RIS / TXT** import, inline DOI quick-lookup, 4 semantic KPI cards, sortable data table, docked **Evidence Inspector** drawer (Submitted vs. Authoritative metadata diff + in-text citation context), Light/Dark mode, and EN/ZH toggle — preserving 100% of existing CLI, batch resume, and Excel/Word/JSON deliverables. See [DESIGN.md](DESIGN.md) for the full design system.

---

## System Architecture

![Ref Integrity Checker Architecture](docs/architecture.en.svg)

<details>
<summary>View GitHub-native Mermaid Four-Database Pipeline</summary>

```mermaid
flowchart LR
    A["Multi-Format Inputs<br/>PDF (1/2-col) · DOCX · TXT/MD"] --> B["Layout & Field Parser<br/>extractor.py"]
    B --> C["Stage 1: PubMed<br/>Two-pass ecitmatch + efetch<br/>Catches Vol/Page Hijacking"]
    C -->|"High-confidence match"| E["Stage 3: OpenAlex<br/>Batch is_retracted (40 DOI/req)<br/>+ Dual Deep Check"]
    C -->|"Unmatched / Non-biomed / Conflict"| D["Stage 2: Crossref<br/>DOI lookup + bibliographic<br/>ThreadPool + resume cache"]
    D --> E
    E --> F["Stage 4: Retraction Watch<br/>74k+ Triple In-Memory Index<br/>DOI · NormTitle · Alnum"]
    F --> G["5-Level Risk Verdict +<br/>In-Text Context Tracing"]
    G --> H["4-Sheet Excel · Word Report · JSON · GUI"]
```

</details>

> For the 5-level decision tree and anti-false-positive algorithm details, see **[Architecture Guide (docs/ARCHITECTURE.en.md)](docs/ARCHITECTURE.en.md)** ([中文版](docs/ARCHITECTURE.md)).

---

## Key Features

### 1. Complementary Four-Database Coverage

| Database | Query Strategy | Primary Role |
|---|---|---|
| **PubMed** (NCBI E-utilities) | Two-pass `ecitmatch` (with author + authorless) + `efetch` XML | Ultra-fast biomedical resolution; parses official `Retracted Publication` & `Expression of Concern` tags; **authorless Pass 2 catches LLM-fabricated citations that hijack real journal volume/page numbers** |
| **Crossref** (REST API) | Direct `/works/{doi}` + `query.bibliographic` + deep `query.title` | Full-discipline STEM, CS, conference & humanities DOI coverage; parses `update-to`, `relation`, and title retraction prefixes |
| **OpenAlex** (REST API) | Batch DOI filter (40 DOIs/request) + title search fallback | High-throughput `is_retracted` scanning across all DOIs plus fallback verification for Crossref misses |
| **Retraction Watch** (Crossref CC0 CSV) | Local triple index (`DOI` + `NormTitle` + `Alnum`) | Millisecond local lookup across 74,000+ records with retraction date, nature, reasons & notice DOI; matches even without DOIs or with broken PDF words |

### 2. Battle-Tested Anti-False-Positive & Anti-Miss Design
- **Smart 1-Column / 2-Column PDF Parsing**: Automatically detects column layout, reconstructs reading order, filters headers/footers, margin line numbers, Author Query Forms, and generic Open Access banners, and flags missing reference numbers.
- **`char_sim` Disambiguation + NFKD Diacritic Normalization**: Eliminates false alarms from PDF line-break word splits (e.g., `CRIS PR-Cas9`), European diacritics (e.g., `Schön`), and ultra-short classic titles (e.g., *Deep learning*).
- **Pure Correction Filtering**: Cleanly separates genuine retractions & EoCs from routine `Correction` / `Corrigendum` / `Erratum` notices.
- **In-Text Citation Context Tracing**: Automatically scans the manuscript body for every flagged reference, locating page numbers and exact citing sentences for `[12]`, `[10-14]`, and `[11, 13]` markers.

### 3. Clear Five-Level Verdicts & Multi-Format Deliverables
- **Five Verdicts**: `RETRACTED` · `EXPRESSION_OF_CONCERN` · `SUSPICIOUS_FABRICATED` · `SUSPICIOUS_MISMATCH` · `VERIFIED`
- **Deliverables**: **4-Sheet Color-Coded Excel Workbook (`.xlsx`)** + **Structured Word Audit Report (`.docx`)** + **Full JSON (`.json`)**
- **Interfaces**: **Tkinter Desktop GUI**, **Standalone Windows EXE** (zero Python install), and **CLI** with `--resume` checkpointing.

---

## Benchmark Results

Evaluated on **`RefIntegrity-Public-Bench-26`**, a fully public, reproducible 26-reference benchmark covering all 5 verdict classes, Vancouver/APA styles, short titles, PDF split-word noise, non-PubMed IEEE retractions, pure EoCs, LLM volume/page hijacking fakes, and author/year mismatches:

| Metric | Measured Result |
|---|---|
| **Offline Unit Tests** (`tests/test_core.py`) | **12 / 12 passed** (`0.007 s`) |
| **5-Class Exact Accuracy** | **26 / 26 (100.0%)** |
| **Issue Detection Precision / Recall / FPR** | **100.0% / 100.0% / 0.0%** |
| **High-Risk Recall** (`RETRACTED` + `EoC` + `FABRICATED`) | **100.0%** (13 / 13) |
| **Volume/Page Hijacking (`vp_conflict`) Caught** | **2 / 2 (100.0%)** |
| **Retraction / EoC Cross-DB Coverage** | PubMed `8/9` · OpenAlex `6/9` · Crossref routed `1/9` · Retraction Watch `9/9` → **4-DB Joint `9/9 (100%)`** |

> Full confusion matrix, per-database hit breakdown, stage latencies, and one-command reproduction: **[Benchmark Report (docs/BENCHMARK.en.md)](docs/BENCHMARK.en.md)** ([中文版](docs/BENCHMARK.md)).

---

## Quick Start

### Option 1: Standalone Windows EXE (No Python Required)
1. Download `RefIntegrityChecker-v2.0.1-win64.exe` from **[GitHub Releases](https://github.com/JOA0O/ref-integrity-checker/releases)** (bundles the Fluent Win11 UI and a compressed CC0 Retraction Watch snapshot for instant offline lookup).
2. Double-click to open the modern Fluent Desktop UI, drag & drop PDF / DOCX / BibTeX / RIS / TXT files or folders, or run `--cli` for headless automation.

### Option 2: Run from Python Source (Windows / macOS / Linux)
```bash
git clone https://github.com/JOA0O/ref-integrity-checker.git
cd ref-integrity-checker
pip install -r requirements.txt

# Build React UI (once) & launch Modern Win11 Fluent Desktop App
cd frontend && npm install && npm run build && cd ..
python desktop_app.py

# Or launch classic lightweight Tkinter GUI (no Node.js needed)
python gui_app.py

# Audit a single paper via CLI (supports PDF, DOCX, BibTeX, RIS, TXT, MD)
python check_refs.py "path/to/paper.pdf"

# Batch audit a folder with checkpoint resume
python check_refs.py "path/to/manuscripts" -o "./audit_out" --resume

# Optional proxy & polite pool email
export REFCHECK_MAILTO="your_email@example.org"
python check_refs.py "paper.pdf" --proxy http://127.0.0.1:7890

# Force-update the Retraction Watch database
python check_refs.py "paper.pdf" --update-rw
```

> Full CLI flag reference, polite pool configuration, report schema, and PyInstaller build steps: **[Usage Guide (docs/USAGE.en.md)](docs/USAGE.en.md)** ([中文版](docs/USAGE.md)).

---

## Project Structure

```text
ref-integrity-checker/
├── check_refs.py                 # CLI entry point
├── gui_app.py                    # Tkinter desktop GUI (supports drag-and-drop & --cli)
├── RefIntegrityChecker.spec      # PyInstaller single-file Windows EXE spec
├── build_exe.bat / run_check.bat # Windows build & drag-and-drop helper scripts
├── requirements.txt              # Only 3 runtime packages (pymupdf, python-docx, openpyxl)
├── refcheck/                     # Core 4-DB verification package
│   ├── extractor.py              # PDF (1/2-col) / DOCX / TXT parser & in-text context tracer
│   ├── db_pubmed.py              # PubMed two-pass ecitmatch + efetch XML
│   ├── db_crossref.py            # Crossref DOI / bibliographic / deep title search
│   ├── db_openalex.py            # OpenAlex batch DOI scan + title search fallback
│   ├── db_retraction_watch.py    # Retraction Watch CSV/GZ auto-updater & triple index
│   ├── pipeline.py               # 4-stage verification orchestrator & 5-level classifier
│   ├── reporter.py               # 4-Sheet Excel & Word audit report generator
│   └── utils.py                  # NFKD normalization, similarity metrics, thread-safe HttpClient
├── tests/test_core.py            # 12 offline unit tests
├── benchmarks/                   # Public 26-ref benchmark dataset, script & verified JSON results
└── docs/                         # Bilingual docs & vector architecture diagrams (EN & ZH)
```

---

## Data Sources & Acknowledgements

All four queried open scholarly data sources remain the property of their respective maintainers:
- **NCBI PubMed** — [E-utilities API](https://www.ncbi.nlm.nih.gov/books/NBK25501/)
- **Crossref** — [REST API](https://api.crossref.org/)
- **OpenAlex** — [OpenAlex API](https://docs.openalex.org/)
- **Retraction Watch Database** — maintained openly under **CC0 1.0 Public Domain** by [Crossref](https://www.crossref.org/) and [The Center for Scientific Integrity (Retraction Watch)](https://retractionwatch.com/) ([`crossref/retraction-watch-data`](https://gitlab.com/crossref/retraction-watch-data))

> **Disclaimer**: Automated audit results are intended to assist editorial screening and author self-checks. Final scholarly decisions—especially for non-English journals, unindexed book chapters, or web URLs—should always be verified manually against the original publications and official notices.

## License

Released under the **[MIT + No Capture License (MITNC-1.1)](LICENSE)** — Copyright © 2026 JOA0O.
