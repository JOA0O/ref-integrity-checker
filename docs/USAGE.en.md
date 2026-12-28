# Usage Guide

> **English** | [简体中文](USAGE.md)

Complete instructions for running the **Standalone Windows EXE**, **Python CLI / GUI**, configuring **proxies & polite pool email**, interpreting **audit deliverables**, and **building the EXE from source**.

---

## 1. Option 1: Standalone Windows EXE (Zero Setup)

Download `RefIntegrityChecker-v1.1.0-win64.exe` from **[GitHub Releases](https://github.com/JOA0O/ref-integrity-checker/releases)**.

### Ways to Launch
1. **Desktop GUI (Double-click)**:
   - Select a single manuscript (`.pdf` / `.docx` / `.txt` / `.md`) or an entire folder for batch auditing.
   - Toggle options as needed: recursive folder scan, `--resume` checkpoint cache, or skip in-text context tracing.
   - Optional proxy field (e.g., `http://127.0.0.1:7890`); leave blank to follow your system network settings.
   - Click **Start Audit** to monitor real-time logs and live 6-KPI status cards, then open the output folder, Excel workbook, or Word report directly from the bottom toolbar.
2. **Drag & Drop**: Drag any supported file or folder directly onto the EXE icon to prefill the input path.
3. **CLI Mode via EXE**:
   ```powershell
   .\RefIntegrityChecker-v1.1.0-win64.exe --cli "paper.pdf" -o ".\audit_out"
   ```

### Updating the Offline Retraction Watch Database
The Release EXE bundles a compressed CC0 Retraction Watch snapshot for immediate offline lookup. Click **Update Retraction Watch** in the GUI anytime to download the latest CSV from Crossref GitLab into `<exe_dir>/data/retraction_watch.csv` (automatically prioritized over the bundled snapshot).

---

## 2. Option 2: Python Source (Windows / macOS / Linux)

Requires **Python 3.10+** and only 3 runtime dependencies:

```bash
git clone https://github.com/JOA0O/ref-integrity-checker.git
cd ref-integrity-checker
pip install -r requirements.txt
```

### Launch GUI or CLI
```bash
# Desktop GUI
python gui_app.py

# Audit a single paper
python check_refs.py "path/to/paper.pdf"

# Batch audit a folder with checkpoint resume
python check_refs.py "path/to/manuscripts" -o "./audit_out" --resume

# Recursive folder scan
python check_refs.py "path/to/manuscripts" -r -o "./audit_out"

# Specify an HTTP/HTTPS proxy
python check_refs.py "paper.pdf" --proxy http://127.0.0.1:7890

# Force direct connection (bypass system proxy env vars)
python check_refs.py "paper.pdf" --no-proxy

# Force-download the latest Retraction Watch CSV
python check_refs.py "paper.pdf" --update-rw

# Standalone reference list (skip manuscript body context tracing)
python check_refs.py "refs.txt" --skip-context
```

### CLI Flag Reference

| Flag | Default | Description |
|---|---|---|
| `input` | *(required)* | Input file (`.pdf`/`.docx`/`.txt`/`.md`) or directory |
| `-o, --output` | `ref_audit_<timestamp>` | Output directory for reports & JSON |
| `-r, --recursive` | `False` | Recursively scan subdirectories when `input` is a folder |
| `--proxy` | *(empty — system default)* | Optional HTTP/HTTPS proxy URL (e.g., `http://127.0.0.1:7890`) |
| `--no-proxy` | `False` | Force direct connection and ignore system proxy settings |
| `--mailto` | `$REFCHECK_MAILTO` | Optional contact email for Crossref & OpenAlex Polite Pools |
| `--workers` | `8` | Concurrent worker threads for Crossref / OpenAlex queries |
| `--rw-csv` | *(auto-detect / download)* | Explicit path to a local `retraction_watch.csv` or `.csv.gz` |
| `--update-rw` | `False` | Force re-download of the latest Retraction Watch CSV |
| `--resume` | `False` | Reuse `_cache/` JSON files inside output dir to resume large batches |
| `--skip-context` | `False` | Skip in-text citation context tracing |

---

## 3. Polite Pool Configuration (Recommended for Batch Audits)

Crossref and OpenAlex offer free **Polite Pools** with more reliable rate limits when requests include a contact email. No email is hardcoded in this repository; configure your own via environment variable or `--mailto`:

```bash
# macOS / Linux
export REFCHECK_MAILTO="your_email@example.org"
python check_refs.py "paper.pdf"
```

```powershell
# Windows PowerShell
$env:REFCHECK_MAILTO = "your_email@example.org"
python check_refs.py "paper.pdf"
```

---

## 4. Audit Deliverables

Each run generates 3 deliverables in the output directory:

1. **`参考文献撤稿与真实性核查明细表.xlsx` (4-Sheet Color-Coded Excel Workbook)**
   - **Sheet 1 (Overview)**: Timestamp, document/reference totals, 5-level risk counts, and per-document breakdown with missing-number warnings.
   - **Sheet 2 (Retracted & EoC)**: All `RETRACTED` and `EXPRESSION_OF_CONCERN` hits with matching databases, retraction date/nature/reasons, original & notice DOIs, PMID, and in-text citing snippets.
   - **Sheet 3 (Suspicious & Mismatches)**: All `SUSPICIOUS_FABRICATED` and `SUSPICIOUS_MISMATCH` entries with diagnostic notes, `Token F1`, `char_sim`, author/year diffs, PubMed `vp_conflict` proof, and in-text snippets.
   - **Sheet 4 (All References)**: Complete audit trail across every extracted reference.
2. **`参考文献撤稿与真实性核查报告.docx` (Structured Word Audit Report)**
   - Ready-to-archive editorial summary table plus detailed per-item sections for flagged citations and their in-text contexts.
3. **`ref_audit_result.json`**
   - Machine-readable JSON with all structured fields and stage timings for downstream automation.

---

## 5. Building the Windows EXE from Source

```bash
pip install -r requirements.txt pyinstaller
```

*(Optional)* To bundle an offline Retraction Watch snapshot inside the EXE, first download `data/retraction_watch.csv` and gzip-compress it to `data/retraction_watch.csv.gz`:

```python
import gzip, shutil
with open("data/retraction_watch.csv", "rb") as f_in, gzip.open("data/retraction_watch.csv.gz", "wb") as f_out:
    shutil.copyfileobj(f_in, f_out)
```

Then run `build_exe.bat` or:

```bash
python -m PyInstaller --noconfirm --clean --workpath build --distpath dist RefIntegrityChecker.spec
```

The standalone executable will be generated at `dist/RefIntegrityChecker-v1.1.0-win64.exe`.

---

## 6. Troubleshooting FAQ

- **Scanned image-only PDFs return 0 references**: Extraction reads the PDF text layer via PyMuPDF. Run OCR first to add a text layer, or copy the bibliography into a `.txt` file.
- **Slow or timed-out requests**: Pass `--proxy http://127.0.0.1:<port>` if your network requires a proxy, and enable `--resume` for large multi-paper batches.
- **Book chapters, websites, or non-English citations flagged as `SUSPICIOUS_FABRICATED`**: Expected boundary of the four international scholarly APIs; verify non-DOI / non-English items manually.
- **Handling `SUSPICIOUS_MISMATCH`**: Usually indicates an authentic article cited with a typo in authors, a publication year error (≥ 3 years), or a modified title—compare the original entry against the closest database match in Sheet 3.
