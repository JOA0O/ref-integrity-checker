# Enhanced Stitch Prompt — Ref Integrity Checker (Win11 Fluent Desktop)

## Original User Brief
> Modern Windows 11 desktop application UI mockup for an academic literature verification and retraction checking tool, Fluent Design aesthetic with subtle translucent Mica left sidebar and crisp light slate-white main canvas (#F8FAFC). Clean frameless desktop window featuring standard Windows minimize, maximize, and close controls in the top right. Slim left navigation sidebar with crisp icons and short labels: Batch Check, Single Lookup, History, Databases, Settings. Top area contains a sleek drag-and-drop PDF/BibTeX/RIS import bar paired with a DOI quick-search input and a deep navy primary action button. Below it, 4 compact KPI summary cards showing counts for Total, Verified (emerald green), Retracted (crimson red), and Suspected Fake (amber orange). Center workspace displays a clean, dense, sortable data table with paper titles, authors, monospace DOI strings, publication years, and pill-shaped risk status badges. Right side features a docked evidence inspector drawer comparing submitted metadata against authoritative database records, subtly highlighting author mismatches and retraction notices. Crisp modern sans-serif typography, balanced whitespace, trustworthy scholarly software look, high contrast, flat straight-on frontal UI screenshot, no perspective distortion, sharp rendering, 16:9.

---

## Stitch-Optimized Structural Prompt (Theme Applied at Project Design System Level)

A high-precision, trustworthy Windows 11 desktop workspace for academic literature verification and retraction screening ("Ref Integrity Checker"), designed in a crisp Fluent Design aesthetic with balanced whitespace, high readability, and scholarly authority.

**PLATFORM:** Desktop native Windows 11 application (16:9 widescreen, flat straight-on frontal UI, zero perspective distortion).

**PAGE STRUCTURE:**
1. **Frameless Windows 11 Title Bar (36px height):** Compact app shield-check icon and title "Ref Integrity Checker" on the left; subtle database status pill ("Retraction Watch: 74,408 records ready") in the center-right; standard crisp Windows 11 minimize, maximize, and close window caption controls flush top-right.
2. **Slim Translucent Mica Left Navigation Sidebar (216px width):** Frosted subtle Mica surface separated by a hairline border. Five crisp icon + short-label navigation items:
   - `Batch Check` (active pill indicator with subtle accent bar)
   - `Single Lookup`
   - `History`
   - `Databases`
   - `Settings`
   Footer pinned at bottom showing quick 4-database connection indicators (PubMed, Crossref, OpenAlex, RW) and an "Update RW DB" subtle button.
3. **Top Import & Quick-Lookup Action Bar:** Two-zone horizontal control strip inside the main canvas:
   - Left zone: Sleek dashed-border drag-and-drop import bar accepting PDF, DOCX, BibTeX, RIS, TXT, or folders, with compact secondary buttons ("Select File", "Select Folder") and quick toggles ("Recursive", "Resume Cache", "In-Text Context").
   - Right zone: Inline DOI quick-search input with monospace placeholder (`10.1038/s41586-021-03819-2`) paired with a prominent Deep Navy primary action button ("Run 4-DB Check").
4. **Compact KPI Summary Cards Row (4 equal columns):** Four crisp elevated cards with subtle 1px borders and clean numeric hierarchy:
   - **Total** (e.g., `26` — neutral slate)
   - **Verified** (e.g., `10` — emerald semantic indicator)
   - **Retracted** (e.g., `7` — crimson semantic indicator, plus subtle EoC count note)
   - **Suspected Fake** (e.g., `7` — amber semantic indicator covering fabricated & mismatch)
5. **Center Dense Sortable Data Table Workspace:** Occupies the central fluid column. Includes a compact table toolbar (search filter input, status filter pills, and export action buttons: "Excel", "Word", "JSON") above a clean, dense, sortable table with columns: `#`, `Title & Authors`, `DOI` (crisp monospace string), `Year`, `Source`, and `Status` (pill-shaped badges: Verified, Retracted, EoC, Suspected Fake, Mismatch). Include 7 realistic scholarly entries (e.g., AlphaFold 2021 Verified, Wakefield 1998 Retracted, Surgisphere 2020 Retracted, Wu 2010 EoC, Volume-Hijacked Hallucination Suspected Fake, Author-Mismatched AlphaFold Mismatch), with one Retracted or Mismatched row actively selected.
6. **Right Docked Evidence Inspector Drawer (360px fixed width):** Clean docked panel comparing the selected reference's **Submitted Metadata** side-by-side / stacked against **Authoritative Database Records** (PubMed / Crossref / OpenAlex / Retraction Watch). Includes:
   - Verdict banner with risk badge and matched database pills
   - Field-by-field comparison grid (Title, Authors, Journal, Year, Volume/Pages, DOI) subtly highlighting author mismatches or year discrepancies
   - Retraction Notice / Volume-Page Conflict evidence box with retraction date, reason, and notice DOI
   - In-text citation context card showing page number and highlighted citation bracket snippet (`P4 [12] ...`)
7. **Compact Bottom Pipeline Status Strip (32px height):** Unobtrusive status bar showing pipeline progress stage, elapsed time, and a toggle button to view the real-time verification log drawer.
