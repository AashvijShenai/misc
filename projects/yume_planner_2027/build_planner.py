"""Main builder: generates the complete YumePlanner_2027.pdf with native bookmarks & hyperlinks."""

import datetime
import time

from reportlab.pdfgen.canvas import Canvas

from config import (
    APP_FULL_TITLE,
    NUM_GOALS,
    NUM_JOURNAL_LONG,
    NUM_SECRET_SECTIONS,
    NUM_TRIPS,
    OUTPUT_DIR,
    OUTPUT_PDF,
    PAGE_H,
    PAGE_W,
    PAGES_PER_SECRET,
    PROJECT_CATEGORIES,
    YEAR,
    register_fonts,
)
from page_registry import PageRegistry
from pages.cover_index import draw_cover, draw_guide, draw_index
from pages.daily import draw_day_spread
from pages.health_nutrition import (
    draw_health_blood,
    draw_health_fitness,
    draw_health_groceries,
    draw_health_habits,
    draw_health_hub,
    draw_health_mealprep,
    draw_health_notes,
    draw_health_nutrition,
    draw_health_quarterly,
    draw_health_recipes,
    draw_health_split,
)
from pages.journal_secret_templates import (
    draw_journal_hub,
    draw_journal_lessons,
    draw_journal_long,
    draw_secret_plain,
    draw_templates_index,
    draw_tpl_checklist,
    draw_tpl_daily_blank,
    draw_tpl_dots,
    draw_tpl_grid,
    draw_tpl_project_blank,
)
from pages.monthly import draw_monthly
from pages.projects import (
    draw_project_category_index,
    draw_project_p1,
    draw_project_p2,
    draw_projects_hub,
    draw_projects_kanban,
)
from pages.trips import (
    draw_trip_p1_overview,
    draw_trip_p2_booking,
    draw_trip_p3_budget,
    draw_trip_p4_itinerary,
    draw_trip_p5_packing,
    draw_trips_index,
)
from pages.weekly_review import draw_weekly_review
from pages.yearly import (
    draw_goal_breakout,
    draw_year_review,
    draw_yearly_goals,
    draw_yearly_overview,
)


def build_pdf() -> None:
    t0 = time.perf_counter()
    register_fonts()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    reg = PageRegistry()
    print(f"Registered {len(reg.pages)} symbolic pages ({len(reg.weeks)} weekly reviews).")

    c = Canvas(str(OUTPUT_PDF), pagesize=(PAGE_W, PAGE_H), pageCompression=1)
    c.setTitle(f"{APP_FULL_TITLE} ({YEAR}) — Landscape Edition")
    c.setAuthor("Aashvij")
    c.setSubject("Hyperlinked Landscape Digital Planner for Notability (iPad Air)")

    # Helper to attach native PDF outline entries on the right pages
    outline_by_key = {
        p.key: (p.title, p.outline_level)
        for p in reg.pages
        if p.outline_group is not None
    }
    outline_parents_added = set()

    def maybe_outline(key: str) -> None:
        if key in outline_by_key:
            title, lvl = outline_by_key[key]
            # Collapse deep groups cleanly in sidebar
            c.addOutlineEntry(title, reg.dest(key), level=min(lvl, 2), closed=(lvl == 0 and key != "cover"))

    # 1. Cover, Index, Guide, Yearly
    draw_cover(c, reg); maybe_outline("cover")
    draw_index(c, reg); maybe_outline("index")
    draw_guide(c, reg); maybe_outline("guide")
    draw_yearly_overview(c, reg); maybe_outline("yearly")
    draw_yearly_goals(c, reg); maybe_outline("yearly_goals")
    for g in range(1, NUM_GOALS + 1):
        draw_goal_breakout(c, reg, g); maybe_outline(f"goal:{g:02d}")
    draw_year_review(c, reg); maybe_outline("year_review")

    # 2. Monthly Views (12)
    for m in range(1, 13):
        draw_monthly(c, reg, m); maybe_outline(f"month:{m:02d}")

    # 3. Weekly Reviews (53)
    for w in reg.weeks:
        draw_weekly_review(c, reg, w); maybe_outline(f"week:{w.index:02d}")

    # 4. Daily Views (183 crisp 2-day landscape spreads)
    for sp in reg.day_spreads:
        draw_day_spread(c, reg, sp)

    # 5. Projects Hub & 90 Workspaces
    draw_projects_hub(c, reg); maybe_outline("projects")
    draw_projects_kanban(c, reg); maybe_outline("projects_kanban")
    for cat in PROJECT_CATEGORIES:
        pages_needed = 2 if cat.count > 15 else 1
        for ip in range(1, pages_needed + 1):
            draw_project_category_index(c, reg, cat, ip)
            maybe_outline(f"proj_idx:{cat.key}:{ip}")
    for cat in PROJECT_CATEGORIES:
        for n in range(1, cat.count + 1):
            draw_project_p1(c, reg, cat, n)
            draw_project_p2(c, reg, cat, n)

    # 6. Health, Nutrition & Blood Work Hub
    draw_health_hub(c, reg); maybe_outline("health")
    draw_health_blood(c, reg); maybe_outline("health_blood")
    draw_health_fitness(c, reg); maybe_outline("health_fitness")
    draw_health_split(c, reg); maybe_outline("health_split")
    draw_health_habits(c, reg, 1); maybe_outline("health_habits:1")
    draw_health_habits(c, reg, 2); maybe_outline("health_habits:2")
    draw_health_nutrition(c, reg); maybe_outline("health_nutrition")
    draw_health_mealprep(c, reg); maybe_outline("health_mealprep")
    draw_health_groceries(c, reg); maybe_outline("health_groceries")
    draw_health_recipes(c, reg, 1); maybe_outline("health_recipes:1")
    draw_health_recipes(c, reg, 2); maybe_outline("health_recipes:2")
    for q in range(1, 5):
        draw_health_quarterly(c, reg, q); maybe_outline(f"health_q:{q}")
    draw_health_notes(c, reg, 1); maybe_outline("health_notes:1")
    draw_health_notes(c, reg, 2); maybe_outline("health_notes:2")

    # 7. Trip Planner Section (Index + 5 Trips x 5p)
    draw_trips_index(c, reg); maybe_outline("trips")
    for t in range(1, NUM_TRIPS + 1):
        draw_trip_p1_overview(c, reg, t); maybe_outline(f"trip:{t:02d}:1")
        draw_trip_p2_booking(c, reg, t)
        draw_trip_p3_budget(c, reg, t)
        draw_trip_p4_itinerary(c, reg, t)
        draw_trip_p5_packing(c, reg, t)

    # 8. Journal Vault
    draw_journal_hub(c, reg); maybe_outline("journal")
    draw_journal_lessons(c, reg); maybe_outline("journal_lessons")
    for j in range(1, NUM_JOURNAL_LONG + 1):
        draw_journal_long(c, reg, j)

    # 9. Bottom Secret Bar Plain Canvases (14 x 3)
    for s in range(1, NUM_SECRET_SECTIONS + 1):
        for p in range(1, PAGES_PER_SECRET + 1):
            draw_secret_plain(c, reg, s, p)
            if p == 1:
                maybe_outline(f"secret:{s:02d}:p1")

    # 10. Lean Template Closet (6)
    draw_templates_index(c, reg); maybe_outline("templates")
    draw_tpl_grid(c, reg)
    draw_tpl_dots(c, reg)
    draw_tpl_daily_blank(c, reg)
    draw_tpl_project_blank(c, reg)
    draw_tpl_checklist(c, reg)

    built_pages = c.getPageNumber() - 1
    assert built_pages == len(reg.pages), f"Page count mismatch! Built {built_pages} vs registered {len(reg.pages)}"

    c.save()

    # Optimize PDF object streams & set /PageLayout /SinglePage for book-style viewers
    import pymupdf
    tmp_path = OUTPUT_PDF.with_suffix(".opt.pdf")
    doc = pymupdf.open(str(OUTPUT_PDF))
    doc.xref_set_key(doc.pdf_catalog(), "PageLayout", "/SinglePage")
    doc.save(str(tmp_path), garbage=4, deflate=True, use_objstms=True)
    doc.close()
    tmp_path.replace(OUTPUT_PDF)

    dt = time.perf_counter() - t0
    size_mb = OUTPUT_PDF.stat().st_size / (1024 * 1024)
    print(f"SUCCESS: Built {OUTPUT_PDF} ({built_pages} pages, {size_mb:.2f} MB) in {dt:.2f}s")


if __name__ == "__main__":
    build_pdf()
