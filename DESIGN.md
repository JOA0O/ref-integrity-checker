# Design System: Ref Integrity Checker — Win11 Fluent Desktop
**Project ID:** 15647269826421712535  
**Design System Asset:** `assets/12246616679167271729` (Version 2)  
**Primary Reference Screen:** `projects/15647269826421712535/screens/5acda9fd7aee4a7ba2bd76391d17aa9f`

---

## 1. Visual Theme & Atmosphere

**Scholarly Fluent Precision** — an authoritative, calm, high-contrast Windows 11 desktop environment engineered for editorial screening and scientific integrity verification.

The atmosphere balances **modern Microsoft Fluent Design translucency** (a cool, frosted Mica left navigation rail and crisp frameless window chrome) with the **clean typographic clarity of scientific publishing tools**. Dense bibliographic tables remain effortless to scan because visual noise is eliminated: surfaces rely on subtle one-pixel hairline borders, disciplined tonal separation between the cool slate-white canvas and pure-white elevated cards, and color strictly reserved for semantic risk signals. Zero perspective distortion, zero ornamental clutter—every pixel serves verification speed and evidential trust.

---

## 2. Color Palette & Roles

### Brand & Surface Neutrals (Light Mode — Default)
- **Deep Scholarly Navy (`#0F2942`)** — Primary container accent for primary call-to-action buttons (`Run 4-DB Check`), active filter pills, and app shield branding.
- **Midnight Ink Navy (`#001428`)** — Hover state for primary buttons, active sidebar title emphasis, and high-trust anchor links (DOI strings).
- **Crisp Light Slate-White Canvas (`#F8FAFC` / Stitch `#F8F9FF`)** — Main application workspace canvas background providing calm contrast beneath elevated data cards.
- **Pure Paper White (`#FFFFFF`)** — Elevated card containers (KPI summary tiles, data table surface, docked Evidence Inspector drawer, import bar).
- **Translucent Cool Mica (`#EFF4FF` at 85% opacity with 24px backdrop blur)** — Left navigation sidebar and frameless Windows 11 title bar chrome.
- **Soft Ice Tint (`#E5EEFF`)** — Active navigation item background, secondary button surface, and subtle badge containers.
- **Selected Ice Wash (`#D1E4FF` at 40% opacity)** — Active table row selection fill paired with a crisp 2px Deep Navy left accent rail.
- **Deep Slate Ink (`#0B1C30`)** — Primary headings, paper titles, KPI numerals, and authoritative body text.
- **Muted Editorial Slate (`#43474D` / `#64748B`)** — Secondary author subtitles, table column headers, helper captions, and inactive icons.
- **Hairline Structural Border (`#C3C6CE` at 60–70% opacity)** — Subtle 1px dividers separating the Mica rail, cards, table rows, and Evidence Inspector sections.

### Semantic Risk & Integrity Palette
- **Emerald Trust Green (`#059669` / Stitch `#006C4A`)** on **Soft Mint Tint (`#ECFDF5` / `#82F5C1` at 40%)** — `VERIFIED` status badges, database online indicators, matched author confirmation, and Verified KPI card.
- **Crimson Retraction Red (`#DC2626` / Stitch `#BA1A1A`)** on **Blush Alert Container (`#FEF2F2` / `#FFDAD6`)** — `RETRACTED` status badges, Retraction Watch Notice evidence panels, window close hover state, and Retracted KPI card.
- **Warm Amber Warning (`#D97706`)** on **Soft Amber Wash (`#FFFBEB` / `#FEF3C7`)** — `SUSPICIOUS_FABRICATED`, `SUSPICIOUS_MISMATCH`, and `EXPRESSION_OF_CONCERN` warning badges, author/year mismatch highlights, and Suspected Fake KPI card.
- **Deep Crimson Text (`#93000A`)** & **Deep Ochre Text (`#92400E`)** — High-contrast pill label text ensuring WCAG AA+ legibility inside status badges and highlighted in-text citation brackets.

### Dark Mode Pairing (Full `dark:` Support)
- **Obsidian Slate Canvas (`#0B1220`)**, **Elevated Charcoal Card (`#111B2E`)**, **Frosted Dark Mica Sidebar (`#0F172A` at 90% opacity)**, **Luminous Ice Primary (`#38BDF8` / `#60A5FA`)**, and calibrated dark semantic badge washes so every component adapts seamlessly when users toggle Dark Mode.

---

## 3. Typography Rules

- **UI & Editorial Sans-Serif (`Inter`, fallback `'Segoe UI Variable', 'Segoe UI', 'Microsoft YaHei UI', sans-serif`)**:
  - **Window Title & Panel Headings**: Semi-bold to Bold (`600`–`700`), tight tracking (`-0.01em`), sizes `12px`–`18px` for compact native desktop density.
  - **Table Rows & Body**: `12px`–`13px` (`400`–`600`) with `1.4`–`1.5` line height; titles in Bold (`600`), author lists in Regular (`400`) muted slate.
  - **Uppercase Section Micro-Labels**: `10px`–`11px`, Semi-bold (`600`), wide letter spacing (`0.05em`) for sidebar groups, table column headers, and Evidence Inspector field labels.
- **Scientific Monospace (`JetBrains Mono`, fallback `'Cascadia Code', Consolas, monospace`)**:
  - Reserved exclusively for **DOI strings**, **PMIDs**, **publication years**, **volume/page numbers**, **KPI numeric counts** (with tabular numerals), **elapsed timing**, and the **Live Log terminal drawer**.

---

## 4. Component Stylings

- **Frameless Windows 11 Title Bar**: Slim `36px` top strip with draggable window region, compact `20px` Deep Navy shield emblem, version pill, live Retraction Watch database readiness badge, theme/language quick toggles, and native-proportioned `44px × 36px` Minimize, Maximize, and Close buttons (red hover fill on Close).
- **Translucent Mica Navigation Rail**: Fixed `220px` slim sidebar with five gently rounded (`8px`) navigation items; the active item uses a Soft Ice fill (`#E5EEFF`) anchored by a crisp `2px` left Deep Navy indicator bar. A pinned footer card displays live status dots for all four databases (PubMed, Crossref, OpenAlex, Retraction Watch) above a one-click `Update RW DB` button.
- **Buttons**: Gently rounded corners (`8px`, Fluent standard). Primary CTAs use solid Deep Scholarly Navy (`#0F2942`) with pure white labels and subtle active press scaling (`scale-[0.98]`). Secondary actions use Soft Ice fills with 1px hairline borders.
- **Cards & Containers**: Gently rounded (`8px`) pure-white surfaces with crisp 1px borders and whisper-soft ambient elevation shadows—no heavy drop shadows.
- **Inputs & Toggle Chips**: Clean 1px bordered inputs transitioning to a `1px` Deep Navy focus ring; quick option toggles (`Recursive`, `Resume Cache`, `In-Text Context`) render as compact pill-shaped chips (`rounded-full`) toggling between active Soft Ice and muted neutral states.
- **Data Table & Risk Badges**: Sticky compact column headers, sortable click indicators, subtle hairline row dividers, single-line clamped titles/authors for dense vertical capacity, monospace DOIs, and pill-shaped (`rounded-full`) semantic risk badges.
- **Docked Evidence Inspector Drawer**: Fixed `370px` right-hand panel split into a sticky verdict header (with 4-DB hit pills) and scrollable body containing a stacked/side-by-side **Submitted vs. Authoritative Metadata** diff card (highlighting mismatches in amber/crimson), a semantic **Retraction Notice / Conflict Evidence** callout box, and an **In-Text Citation Context** snippet card with highlighted bracket markers (`[12]`).
- **Live Log Terminal Drawer**: Toggleable bottom slide-up dark console (`#1E293B` surface, `#E2E8F0` monospace output) docked above the `28px` status bar so power users can inspect live 4-database pipeline logs without leaving the modern UI.

---

## 5. Layout Principles

- **Viewport-Locked Desktop Architecture (`100vw × 100vh`)**: Outer frame never scrolls; only the central data table body, the Evidence Inspector body, and secondary view panes scroll independently with slim `6px` rounded scrollbars.
- **Balanced Tri-Column Hierarchy**: Fixed `220px` Mica sidebar (navigation & 4-DB status) → Fluid central workspace (import/DOI bar, 4-column KPI strip, dense sortable table) → Fixed `370px` docked Evidence Inspector drawer (collapsible on narrower windows).
- **Disciplined Spacing Grid**: `12px`–`14px` outer workspace padding and inter-card gaps (`gap-3`), `10px`–`14px` internal card padding, keeping 16:9 widescreen screens (1280×720 up to 2560×1440) crisp, breathable, and immediately actionable.

---

## 6. Brand Identity & App Icon

- **Design Language**: Sculptural Apple macOS first-party aesthetic (inspired by Preview, Pages, and Notes) — zero shield clutter, zero cartoon stickers, zero text.
- **Asset Paths**:
  - High-resolution transparent PNG (`512×512`): `assets/app-icon.png` (and `frontend/public/app-icon.png`)
  - Multi-layer Windows Icon (`16 / 24 / 32 / 48 / 64 / 128 / 256 px`): `assets/app-icon.ico`
  - Stitch Master Reference (`1024×1024`): `.stitch/designs/app-icon-apple-raw.png` (`ed64ca4476364768ac1beb969ed1d03f`)
- **Material & Color Separation**:
  - **Squircle Container**: Deep Midnight Navy gradient (`#0F2942` → `#081828`) with subtle top-edge specular rim light for crisp legibility on both Light and Dark Windows 11 taskbars.
  - **Academic Document Motif**: Warm Matte Ivory Pearl (`#FCFBF7` → `#EAE6DC`) with gentle 3D thickness, soft top-right page curl, and three debossed warm-taupe geometric lines.
  - **Inspection Lens Motif**: Brushed Anodized Emerald-Jade (`#10B981` → `#047857`) metallic rim and handle framing a crystal-clear optical glass lens with realistic curved refraction.
