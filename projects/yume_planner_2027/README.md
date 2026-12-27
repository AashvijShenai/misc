# shvij planner v1.1 (2027 Landscape Notability Edition)

Bespoke, programmatically generated **511-page** hyperlinked digital planner tailored for **11-inch iPad Air (Landscape)** in **Notability**, built with Python + ReportLab + PyMuPDF.

## Quick Summary
- **Output PDF**: `output/shvij_planner_v1.1.pdf` (**511 pages**, ~15.8 MB, **21,122 verified internal hyperlinks**, 127 native PDF outline bookmarks, `/PageLayout /SinglePage`)
- **Format**: 11" iPad Air Landscape (`850 × 590 pt`, `1.44:1`), smooth soothing pastel palettes on warm archival paper, **Monday start**
- **37 Bespoke Illustrations**: 12 seasonal watercolor botanicals + Cover art + **24 joyful, whimsical sketchbook character doodles** rotated across daily spreads, weekly reviews, and every hub so nothing feels repetitive

## Structure
- **Cover, Master Index & 2027 Seasonal Gallery** (3 pages) — full-page 12-month pastel botanical gallery with writable monthly words/intentions & Secret Bar directory
- **Yearly Overview, Goals & Balance Wheel** (11 pages) — 2027 12-month grid with links to every month, week review & day + 8 goal breakouts + Level 10 wheel
- **Monthly Views** (12 pages) — pastel monthly palettes, seasonal botanicals, clickable date pills → 2-Day Daily spreads, `W##` badges → Weekly Reviews
- **Weekly Reviews** (53 pages) — Wins, Friction/Lessons, Health/Fitness check-in, Projects pulse, grid-snapped Next Week's Top 3 & rotating happy doodles
- **Daily Views — 2 Days Per Landscape Spread** (183 spreads covering all 365 days + Dec 31 Year-End Celebration):
  - No mini-calendar, no clutter subtext
  - Mathematically integer-snapped `14.5 pt` lattice (`26 × 16` top grid / `26 × 11` bottom dot grid) — every priority badge (`1`, `2`, `3`) and checkbox sits dead-center inside its grid cell
  - **Top 60%**: Compact Fitness/Nutrition/Water/Sleep/Energy strip + clean Square Grid Tasks
  - **Bottom 40%**: Calm Dot-Grid Journal + rotating whimsical character doodle
- **Projects Hub** (148 pages — **70 workspaces × 2 pages** + Master Hub + Kanban + Category Indexes with 10% & 5% fillable progress bars):
  - **3D Printing** (30 workspaces), **Electronics** (10), **Coding** (10), **Household** (10), **Website** (10)
- **Health, Nutrition & Biomarkers Hub** (17 pages) — multi-year **6-Month Blood Work & Biomarkers** spread (HDL, Triglycerides, VLDL, TG/HDL ratio, Vitamin D, B12, Serum Iron, Calcium), Fitness PRs, Workout Split, Yearly Habit Grids, Nutrition & Supplements, Meal Prep, Groceries, 8 Recipes, Q1–Q4 Reviews
- **Trip Planner** (26 pages — Master Index + **5 complete 5-page Trip Dossiers**): Overview & Cellular/eSIM, Booking Timeline & Pre-Trip Tasks, Budget/FX & Currencies, Day-by-Day Itinerary, Master Packing Checklists
- **Journal Vault** (10 pages) — Monthly Highlights, Lessons of 2027, 8 open dot-grid long-form pages
- **Bottom Secret Bar** (42 pages) — **14 completely plain warm-paper sections × 3 linked pages each** for overarching tasks, thoughts & mind palaces
- **Template Closet** (6 pages) — copy-paste masters for Notability

## Regenerate (or Bump to 2028+)
1. Edit `YEAR = 2027` (or palettes, grid pitch, project counts) in `config.py`.
2. Rebuild and run the full automated link & visual audit:
   ```bash
   .venv/bin/python build_planner.py && .venv/bin/python verify_planner.py
   ```
