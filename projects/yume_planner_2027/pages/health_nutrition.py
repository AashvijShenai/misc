"""Health, Nutrition & Multi-Year Blood Work / Biomarkers Hub (17 pages)."""

import calendar
from typing import List, Tuple

from reportlab.pdfgen.canvas import Canvas

from chrome import (
    add_link,
    begin_page,
    draw_checkbox,
    draw_chrome,
    draw_doodle,
    draw_dot_grid,
    draw_lined_area,
    draw_page_header,
    draw_section_card,
    draw_square_grid,
    draw_table,
)
from config import (
    CARD_BG,
    CARD_TINT,
    CONTENT_BOTTOM,
    CONTENT_LEFT,
    CONTENT_RIGHT,
    CONTENT_W,
    FONT_SANS,
    FONT_SANS_BOLD,
    FONT_SANS_ITALIC,
    FONT_SANS_MED,
    FONT_SANS_SEMI,
    FONT_SERIF_BOLD,
    HEALTH_PRIMARY,
    HEALTH_SOFT,
    INK,
    INK_FAINT,
    INK_MUTED,
    INK_SOFT,
    LINE_LIGHT,
    LINE_STRONG,
    MONTH_THEMES,
    PAPER,
    WHITE,
    YEAR,
)
from page_registry import PageRegistry

HEALTH_PALE = MONTH_THEMES[3].pale


def _health_pills(active: str) -> List[Tuple[str, str, bool]]:
    return [
        ("Hub", "health", active == "hub"),
        ("Blood Work", "health_blood", active == "blood"),
        ("Fitness", "health_fitness", active == "fitness"),
        ("Habits", "health_habits:1", active == "habits"),
        ("Nutrition", "health_nutrition", active == "nutrition"),
        ("Meals", "health_mealprep", active == "meals"),
        ("Quarterly", "health_q:1", active == "quarterly"),
    ]


def draw_health_hub(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "health")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=_health_pills("hub"),
    )
    y_top = draw_page_header(
        c,
        "Health, Nutrition & Biomarkers",
        "",
        HEALTH_PRIMARY,
        art_filename="doodle_barbell.png",
    )

    # 3x3 Navigation Portal Grid with joyful whimsical doodles on every card!
    tiles = [
        ("Blood Work & Biomarkers", "Multi-year Lipid panel (HDL, TG, VLDL, LDL) + Vit D, B12, Iron, Calcium", "health_blood", MONTH_THEMES[10], "doodle_labs.png"),
        ("Fitness Goals & PRs", "Strength benchmarks, cardio times, mobility targets & Q1–Q4 check-ins", "health_fitness", MONTH_THEMES[3], "doodle_barbell.png"),
        ("Workout Split & Routine", "Weekly Mon–Sun training split + warmup & mobility template", "health_split", MONTH_THEMES[6], "doodle_running.png"),
        ("Yearly Habit Grid (H1)", "Jan–Jun daily consistency streaks for workout, nutrition, water & sleep", "health_habits:1", MONTH_THEMES[1], "doodle_water.png"),
        ("Yearly Habit Grid (H2)", "Jul–Dec daily consistency streaks across the second half of 2027", "health_habits:2", MONTH_THEMES[8], "doodle_bicycle.png"),
        ("Nutrition & Supplements", "Daily protein/macro/hydration targets + supplement timing protocol", "health_nutrition", MONTH_THEMES[11], "doodle_lettuce.png"),
        ("Weekly Meal Prep", "Repeatable high-protein meal rotation & Sunday prep workflow", "health_mealprep", MONTH_THEMES[9], "doodle_mealprep.png"),
        ("Groceries & Recipes", "Core pantry staples checklist + 8 Go-To Healthy Recipe cards", "health_groceries", MONTH_THEMES[5], "doodle_gardening.png"),
        ("Quarterly Reviews & Notes", "Q1–Q4 health, sleep & energy reviews + medical visit notes", "health_q:1", MONTH_THEMES[12], "doodle_stretching.png"),
    ]

    cols, rows = 3, 3
    gx, gy = 10.0, 10.0
    tw = (CONTENT_W - 2 * gx) / cols
    th = (y_top - CONTENT_BOTTOM - 2 * gy - 54.0) / rows

    for i, (title, desc, key, theme, doodle) in enumerate(tiles):
        r = i // cols
        col = i % cols
        x = CONTENT_LEFT + col * (tw + gx)
        y = y_top - (r + 1) * th - r * gy
        c.setFillColor(CARD_BG)
        c.setStrokeColor(theme.soft)
        c.setLineWidth(0.75)
        c.roundRect(x, y, tw, th, 5.0, fill=1, stroke=1)
        c.setFillColor(theme.primary)
        c.roundRect(x, y, 4.5, th, 2.0, fill=1, stroke=0)

        c.setFillColor(theme.primary)
        c.setFont(FONT_SERIF_BOLD, 11.0)
        c.drawString(x + 13.0, y + th - 22.0, title)

        words = desc.split()
        lines, cur = [], ""
        for w in words:
            if len(cur + " " + w) > 34:
                lines.append(cur.strip())
                cur = w
            else:
                cur += " " + w
        if cur:
            lines.append(cur.strip())
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS, 7.1)
        for li, ln in enumerate(lines[:3]):
            c.drawString(x + 13.0, y + th - 38.0 - li * 10.5, ln)

        draw_doodle(c, doodle, x + tw - 76.0, y + 22.0, 68.0, 58.0, align_x="right", align_y="bottom")
        c.setFillColor(theme.primary)
        c.setFont(FONT_SANS_BOLD, 7.0)
        c.drawRightString(x + tw - 11.0, y + 9.0, "OPEN →")
        add_link(c, (x, y, x + tw, y + th), reg, key)

    # Bottom quick-link strip to secondary pages
    strip_y = CONTENT_BOTTOM
    strip_h = 42.0
    c.setFillColor(HEALTH_PALE)
    c.setStrokeColor(HEALTH_SOFT)
    c.roundRect(CONTENT_LEFT, strip_y, CONTENT_W, strip_h, 4.5, fill=1, stroke=1)
    c.setFillColor(HEALTH_PRIMARY)
    c.setFont(FONT_SANS_BOLD, 7.2)
    c.drawString(CONTENT_LEFT + 12.0, strip_y + 17.0, "QUICK JUMPS:")
    qlinks = [
        ("Recipes 1", "health_recipes:1"),
        ("Recipes 2", "health_recipes:2"),
        ("Q1 Review", "health_q:1"),
        ("Q2 Review", "health_q:2"),
        ("Q3 Review", "health_q:3"),
        ("Q4 Review", "health_q:4"),
        ("Notes 1", "health_notes:1"),
        ("Notes 2", "health_notes:2"),
    ]
    qx = CONTENT_LEFT + 82.0
    qw = (CONTENT_RIGHT - qx - 10.0 - 7 * 5.0) / len(qlinks)
    for lbl, key in qlinks:
        c.setFillColor(CARD_BG)
        c.setStrokeColor(LINE_LIGHT)
        c.roundRect(qx, strip_y + 10.0, qw, 22.0, 3.5, fill=1, stroke=1)
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_SEMI, 6.8)
        c.drawCentredString(qx + qw / 2.0, strip_y + 18.0, lbl)
        add_link(c, (qx, strip_y + 9.0, qx + qw, strip_y + 33.0), reg, key)
        qx += qw + 5.0

    c.showPage()


def draw_health_blood(c: Canvas, reg: PageRegistry) -> None:
    """Multi-year longitudinal Blood Work & Biomarkers spread (Lipids + Vitamins/Minerals)."""
    accent = MONTH_THEMES[10].primary
    soft = MONTH_THEMES[10].soft
    pale = MONTH_THEMES[10].pale

    begin_page(c, reg, "health_blood")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=accent,
        accent_soft=soft,
        context_pills=_health_pills("blood"),
    )
    y_top = draw_page_header(
        c,
        "Blood Work & Biomarkers",
        "6-month longitudinal lipid & micronutrient log",
        accent,
        art_filename="doodle_labs.png",
    )

    body_h = y_top - CONTENT_BOTTOM
    gap = 10.0
    side_w = 212.0
    tbl_w = CONTENT_W - side_w - gap
    sx = CONTENT_LEFT + tbl_w + gap

    # --- Left: Comprehensive Longitudinal Biomarker Table ---
    # Columns: Biomarker | Ref / Target | Prior 1 | Prior 2 | 2027 H1 | 2027 H2 | Trend
    col_defs = [
        ("BIOMARKER", 0.28),
        ("REF / OPTIMAL", 0.16),
        ("PRIOR 1\n(__/__/__)", 0.12),
        ("PRIOR 2\n(__/__/__)", 0.12),
        ("2027 H1\n(__/__/27)", 0.12),
        ("2027 H2\n(__/__/27)", 0.12),
        ("TREND", 0.08),
    ]
    col_ws = [tbl_w * wt for _, wt in col_defs]

    c.setFillColor(CARD_BG)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.65)
    c.roundRect(CONTENT_LEFT, CONTENT_BOTTOM, tbl_w, body_h, 5.0, fill=1, stroke=1)

    hdr_h = 28.0
    hy = y_top - hdr_h
    c.setFillColor(pale)
    c.roundRect(CONTENT_LEFT + 0.5, hy, tbl_w - 1.0, hdr_h - 0.5, 4.5, fill=1, stroke=0)
    c.rect(CONTENT_LEFT + 0.5, hy, tbl_w - 1.0, 5.0, fill=1, stroke=0)
    c.setStrokeColor(soft)
    c.line(CONTENT_LEFT, hy, CONTENT_LEFT + tbl_w, hy)

    cx = CONTENT_LEFT
    for i, ((lbl, _), cw) in enumerate(zip(col_defs, col_ws)):
        c.setFillColor(accent)
        c.setFont(FONT_SANS_BOLD, 6.4)
        lines = lbl.split("\n")
        if len(lines) == 1:
            c.drawString(cx + 5.0, hy + 10.5, lines[0])
        else:
            c.drawCentredString(cx + cw / 2.0, hy + 15.5, lines[0])
            c.setFillColor(INK_MUTED)
            c.setFont(FONT_SANS, 5.8)
            c.drawCentredString(cx + cw / 2.0, hy + 5.5, lines[1])
        if i > 0:
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.45)
            c.line(cx, CONTENT_BOTTOM, cx, y_top)
        cx += cw

    # Rows specification: ("SECTION", label) or ("ROW", name, ref_hint, highlight)
    entries = [
        ("SECTION", "LIPID / FAT PANEL (PRIMARY FOCUS)"),
        ("ROW", "HDL Cholesterol", "> 50–60 mg/dL", True),
        ("ROW", "Triglycerides", "< 100–150 mg/dL", True),
        ("ROW", "VLDL Cholesterol", "< 20–30 mg/dL", True),
        ("ROW", "LDL Cholesterol", "< 100 mg/dL", False),
        ("ROW", "Total Cholesterol", "< 200 mg/dL", False),
        ("ROW", "Non-HDL Cholesterol", "< 130 mg/dL", False),
        ("ROW", "TG / HDL Ratio", "< 1.5–2.0 optimal", True),
        ("ROW", "ApoB / Lp(a) (optional)", "", False),
        ("SECTION", "VITAMINS & MINERALS"),
        ("ROW", "Vitamin D (25-OH)", "40–60 ng/mL", True),
        ("ROW", "Vitamin B12", "400–900 pg/mL", True),
        ("ROW", "Serum Iron", "60–170 µg/dL", True),
        ("ROW", "Ferritin / TIBC", "50–150 ng/mL", False),
        ("ROW", "Calcium (Total)", "8.6–10.2 mg/dL", True),
        ("SECTION", "ADDITIONAL METABOLIC / CUSTOM MARKERS"),
        ("ROW", "HbA1c / Fasting Glucose", "< 5.5% / < 95", False),
        ("ROW", "TSH / Thyroid", "0.5–4.0 mIU/L", False),
        ("ROW", "", "", False),
        ("ROW", "", "", False),
    ]

    # Allocate exact vertical heights: section banners = 16.5pt, rows split remainder evenly
    num_sec = sum(1 for e in entries if e[0] == "SECTION")
    num_rows = sum(1 for e in entries if e[0] == "ROW")
    sec_h = 16.5
    row_h = (hy - CONTENT_BOTTOM - num_sec * sec_h) / num_rows

    # Draw vertical column borders first across data area; section banners cleanly cover them
    cx = CONTENT_LEFT
    for cw in col_ws[:-1]:
        cx += cw
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.4)
        c.line(cx, CONTENT_BOTTOM, cx, hy)

    cur_y = hy
    for item in entries:
        if item[0] == "SECTION":
            cur_y -= sec_h
            c.setFillColor(CARD_TINT)
            c.rect(CONTENT_LEFT + 0.5, cur_y, tbl_w - 1.0, sec_h, fill=1, stroke=0)
            c.setStrokeColor(LINE_STRONG)
            c.setLineWidth(0.5)
            c.line(CONTENT_LEFT, cur_y, CONTENT_LEFT + tbl_w, cur_y)
            c.line(CONTENT_LEFT, cur_y + sec_h, CONTENT_LEFT + tbl_w, cur_y + sec_h)
            c.setFillColor(accent)
            c.setFont(FONT_SANS_BOLD, 6.6)
            c.drawString(CONTENT_LEFT + 7.0, cur_y + 5.2, item[1])
        else:
            _, name, ref, is_hi = item
            cur_y -= row_h
            if is_hi:
                c.saveState()
                c.setFillColor(pale)
                c.setFillAlpha(0.42)
                c.rect(CONTENT_LEFT + 0.5, cur_y, tbl_w - 1.0, row_h, fill=1, stroke=0)
                c.restoreState()
                # Re-draw vertical dividers softly inside highlighted row
                vx = CONTENT_LEFT
                c.setStrokeColor(LINE_LIGHT)
                c.setLineWidth(0.4)
                for cw in col_ws[:-1]:
                    vx += cw
                    c.line(vx, cur_y, vx, cur_y + row_h)
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.4)
            c.line(CONTENT_LEFT, cur_y, CONTENT_LEFT + tbl_w, cur_y)

            # Crisp vector accent marker dot for key priority biomarkers
            text_x = CONTENT_LEFT + 7.0
            if is_hi:
                c.setFillColor(accent)
                c.circle(CONTENT_LEFT + 10.0, cur_y + row_h / 2.0, 2.2, fill=1, stroke=0)
                text_x = CONTENT_LEFT + 16.5
            c.setFillColor(INK if is_hi else INK_SOFT)
            c.setFont(FONT_SANS_BOLD if is_hi else FONT_SANS_MED, 7.2)
            c.drawString(text_x, cur_y + row_h / 2.0 - 2.5, name)

            c.setFillColor(INK_FAINT)
            c.setFont(FONT_SANS, 6.2)
            c.drawString(CONTENT_LEFT + col_ws[0] + 5.0, cur_y + row_h / 2.0 - 2.2, ref)

            # Subtle up/down trend hint in last column
            trend_x = CONTENT_LEFT + sum(col_ws[:-1]) + col_ws[-1] / 2.0
            c.setFillColor(LINE_STRONG)
            c.setFont(FONT_SANS, 6.5)
            c.drawCentredString(trend_x, cur_y + row_h / 2.0 - 2.2, "↑  ·  ↓")

    # --- Right Sidebar: Schedule + Supplement Protocol Adjustments + Doctor Notes ---
    h_sched = 104.0
    h_proto = 166.0
    h_notes = body_h - h_sched - h_proto - 16.0

    y1 = y_top - h_sched
    b1 = draw_section_card(c, sx, y1, side_w, h_sched, "6-MONTH TEST SCHEDULE", accent, pale)
    lines_s = [
        "2027 H1 Due: ___________________",
        "2027 H2 Due: ___________________",
        "Lab / Clinic: ___________________",
        "[ ] 10–12h Fasting   [ ] Morning draw",
    ]
    ly = b1 - 16.0
    for ln in lines_s:
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_MED, 7.0)
        c.drawString(sx + 10.0, ly, ln)
        ly -= 18.0

    y2 = y1 - 8.0 - h_proto
    b2 = draw_section_card(c, sx, y2, side_w, h_proto, "DIET & SUPPLEMENT ADJUSTMENTS", HEALTH_PRIMARY, HEALTH_PALE)
    # Link to Nutrition & Supplements
    c.setFillColor(HEALTH_PRIMARY)
    c.setFont(FONT_SANS_BOLD, 6.0)
    c.drawRightString(sx + side_w - 8, y2 + h_proto - 12.5, "SUPPS →")
    add_link(c, (sx + side_w - 48, y2 + h_proto - 19, sx + side_w, y2 + h_proto), reg, "health_nutrition")
    draw_lined_area(c, sx + 9, y2 + 7, side_w - 18, b2 - y2 - 12, step=17.5, checkboxes=True)

    y3 = CONTENT_BOTTOM
    b3 = draw_section_card(c, sx, y3, side_w, h_notes, "DOCTOR & LAB ACTION NOTES", accent, pale)
    draw_dot_grid(c, sx + 6, y3 + 6, side_w - 12, b3 - y3 - 10)

    c.showPage()


def draw_health_fitness(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "health_fitness")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=[
            ("← Hub", "health", False),
            ("Goals & PRs", "health_fitness", True),
            ("Workout Split", "health_split", False),
            ("Habit Grid", "health_habits:1", False),
        ],
    )
    y_top = draw_page_header(
        c,
        "Fitness Goals, Benchmarks & PRs",
        "",
        HEALTH_PRIMARY,
        art_filename="doodle_barbell.png",
    )

    body_h = y_top - CONTENT_BOTTOM
    top_h = 128.0
    ty = y_top - top_h
    gap = 10.0
    w_half = (CONTENT_W - gap) / 2.0

    b1 = draw_section_card(c, CONTENT_LEFT, ty, w_half, top_h, "2027 FITNESS GOALS & NON-NEGOTIABLES", HEALTH_PRIMARY, HEALTH_PALE)
    draw_lined_area(c, CONTENT_LEFT + 10, ty + 8, w_half - 20, b1 - ty - 13, step=18.5, checkboxes=True)

    b2 = draw_section_card(c, CONTENT_LEFT + w_half + gap, ty, w_half, top_h, "BODY & RECOVERY BENCHMARKS (Q1 → Q4)", HEALTH_PRIMARY, HEALTH_PALE)
    draw_table(
        c,
        CONTENT_LEFT + w_half + gap + 6,
        ty + 6,
        w_half - 12,
        b2 - ty - 11,
        headers=[("METRIC (WT / RHR / VO2 / WAIST)", 0.44), ("START", 0.14), ("Q2", 0.14), ("Q3", 0.14), ("Q4", 0.14)],
        num_rows=5,
        accent=HEALTH_PRIMARY,
        header_bg=HEALTH_PALE,
        header_h=15.0,
    )

    bot_h = ty - 10.0 - CONTENT_BOTTOM
    b3 = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, CONTENT_W, bot_h, "PERSONAL RECORDS & PROGRESSION LOG (STRENGTH · CARDIO · MOBILITY)", HEALTH_PRIMARY, HEALTH_PALE)
    draw_table(
        c,
        CONTENT_LEFT + 6,
        CONTENT_BOTTOM + 6,
        CONTENT_W - 12,
        b3 - CONTENT_BOTTOM - 11,
        headers=[("MOVEMENT / BENCHMARK", 0.28), ("BASELINE", 0.13), ("Q1 PR", 0.13), ("Q2 PR", 0.13), ("Q3 PR", 0.13), ("Q4 PR / GOAL", 0.20)],
        num_rows=12,
        accent=HEALTH_PRIMARY,
        header_bg=HEALTH_PALE,
        header_h=17.0,
    )
    c.showPage()


def draw_health_split(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "health_split")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=[
            ("← Hub", "health", False),
            ("Goals & PRs", "health_fitness", False),
            ("Workout Split", "health_split", True),
            ("Habit Grid", "health_habits:1", False),
        ],
    )
    y_top = draw_page_header(
        c,
        "Weekly Workout Split & Routine",
        "",
        HEALTH_PRIMARY,
        art_filename="doodle_running.png",
    )

    body_h = y_top - CONTENT_BOTTOM
    top_h = body_h * 0.68
    bot_h = body_h - top_h - 10.0
    ty = y_top - top_h

    # 7 vertical day cards (Mon..Sun)
    days = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    gap = 6.0
    dw = (CONTENT_W - 6 * gap) / 7.0
    for i, dl in enumerate(days):
        dx = CONTENT_LEFT + i * (dw + gap)
        bd = draw_section_card(c, dx, ty, dw, top_h, dl, HEALTH_PRIMARY, HEALTH_PALE)
        c.setFillColor(INK_FAINT)
        c.setFont(FONT_SANS_BOLD, 5.8)
        c.drawString(dx + 6, bd - 10.0, "FOCUS:")
        c.setStrokeColor(LINE_LIGHT)
        c.line(dx + 6, bd - 21.0, dx + dw - 6, bd - 21.0)
        draw_square_grid(c, dx + 4, ty + 4, dw - 8, bd - 24.0 - ty - 4.0)

    # Bottom 2 cards: Warmup & Mobility | Cardio / Progressive Overload Rules
    w2 = (CONTENT_W - 10.0) / 2.0
    b1 = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, w2, bot_h, "WARMUP, MOBILITY & PREHAB CHECKLIST", HEALTH_PRIMARY, HEALTH_PALE)
    draw_lined_area(c, CONTENT_LEFT + 10, CONTENT_BOTTOM + 7, w2 - 20, b1 - CONTENT_BOTTOM - 12, step=17.5, checkboxes=True)

    b2 = draw_section_card(c, CONTENT_LEFT + w2 + 10.0, CONTENT_BOTTOM, w2, bot_h, "CARDIO ZONES, RECOVERY & PROGRESSION NOTES", HEALTH_PRIMARY, HEALTH_PALE)
    draw_dot_grid(c, CONTENT_LEFT + w2 + 16.0, CONTENT_BOTTOM + 6, w2 - 12, b2 - CONTENT_BOTTOM - 10)
    c.showPage()


def draw_health_habits(c: Canvas, reg: PageRegistry, half: int) -> None:
    months = list(range(1, 7)) if half == 1 else list(range(7, 13))
    span = "Jan – Jun" if half == 1 else "Jul – Dec"
    begin_page(c, reg, f"health_habits:{half}")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=[
            ("← Hub", "health", False),
            ("H1 (Jan–Jun)", "health_habits:1", half == 1),
            ("H2 (Jul–Dec)", "health_habits:2", half == 2),
        ],
    )
    y_top = draw_page_header(
        c,
        f"Yearly Habit & Workout Grid ({span} {YEAR})",
        "",
        HEALTH_PRIMARY,
        art_filename="doodle_water.png" if half == 1 else "doodle_bicycle.png",
    )

    # 6 stacked horizontal month bands (each has 4 habit rows x 31 day cells!)
    body_h = y_top - CONTENT_BOTTOM
    gap = 6.0
    mh = (body_h - 5 * gap) / 6.0
    lbl_w = 128.0
    grid_w = CONTENT_W - lbl_w - 14.0
    cell_w = grid_w / 31.0
    default_habits = ["Workout / Move", "Nutrition / Protein", "Supps & Water", "Sleep 7h+ / Custom"]

    for idx, m in enumerate(months):
        theme = MONTH_THEMES[m]
        my = y_top - (idx + 1) * mh - idx * gap
        c.setFillColor(CARD_BG)
        c.setStrokeColor(theme.soft)
        c.setLineWidth(0.65)
        c.roundRect(CONTENT_LEFT, my, CONTENT_W, mh, 4.0, fill=1, stroke=1)

        # Left month color band (clickable -> month page!)
        c.setFillColor(theme.primary)
        c.roundRect(CONTENT_LEFT, my, 24.0, mh, 4.0, fill=1, stroke=0)
        c.rect(CONTENT_LEFT + 19.0, my, 5.0, mh, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont(FONT_SANS_BOLD, 7.2)
        c.drawCentredString(CONTENT_LEFT + 12.0, my + mh / 2.0 - 2.5, theme.abbr)
        add_link(c, (CONTENT_LEFT, my, CONTENT_LEFT + 25.0, my + mh), reg, f"month:{m:02d}")

        # Day numbers header (1..31)
        hdr_y = my + mh - 13.0
        gx0 = CONTENT_LEFT + lbl_w + 6.0
        c.setFillColor(theme.primary)
        c.setFont(FONT_SANS_BOLD, 5.6)
        for day_n in range(1, 32):
            c.drawCentredString(gx0 + (day_n - 0.5) * cell_w, hdr_y + 2.5, str(day_n))

        # 4 habit rows (subtly shade non-existent calendar days like Feb 29-31, Apr 31)
        days_in_m = calendar.monthrange(YEAR, m)[1]
        row_area = hdr_y - my - 3.0
        rh = row_area / 4.0
        for r_i, h_lbl in enumerate(default_habits):
            ry = hdr_y - (r_i + 1) * rh
            c.setFillColor(INK_SOFT)
            c.setFont(FONT_SANS_MED, 6.5)
            c.drawString(CONTENT_LEFT + 30.0, ry + rh / 2.0 - 2.2, h_lbl)
            # Grid boxes for days 1..31
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.45)
            for day_idx in range(31):
                bx = gx0 + day_idx * cell_w
                if day_idx + 1 > days_in_m:
                    c.setFillColor(CARD_TINT)
                    c.rect(bx + 1.0, ry + 1.5, cell_w - 2.0, rh - 3.0, fill=1, stroke=1)
                else:
                    c.rect(bx + 1.0, ry + 1.5, cell_w - 2.0, rh - 3.0, fill=0, stroke=1)

    c.showPage()


def draw_health_nutrition(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "health_nutrition")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=_health_pills("nutrition"),
    )
    y_top = draw_page_header(
        c,
        "Nutrition Targets & Supplements",
        "",
        HEALTH_PRIMARY,
        art_filename="doodle_lettuce.png",
    )

    body_h = y_top - CONTENT_BOTTOM
    gap = 10.0

    # Top row: 5 target KPI boxes
    kpi_h = 62.0
    ky = y_top - kpi_h
    kpis = ["DAILY CALORIES", "PROTEIN TARGET (g)", "FIBER TARGET (g)", "HEALTHY FATS / OMEGA-3", "HYDRATION (L)"]
    kw = (CONTENT_W - 4 * 8.0) / 5.0
    for i, kl in enumerate(kpis):
        kx = CONTENT_LEFT + i * (kw + 8.0)
        b = draw_section_card(c, kx, ky, kw, kpi_h, kl, HEALTH_PRIMARY, HEALTH_PALE)
        c.setStrokeColor(LINE_LIGHT)
        c.line(kx + 12, ky + 13.0, kx + kw - 12, ky + 13.0)

    # Bottom split: Left Supplements Table (58%) | Right Nutrition Principles & Lipid-Friendly Foods (42%)
    rem_h = ky - 10.0 - CONTENT_BOTTOM
    lw = CONTENT_W * 0.58
    rw = CONTENT_W - lw - gap
    rx = CONTENT_LEFT + lw + gap

    bs = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, lw, rem_h, "SUPPLEMENTS & VITAMINS PROTOCOL (LINKED TO BLOOD WORK)", HEALTH_PRIMARY, HEALTH_PALE)
    c.setFillColor(MONTH_THEMES[10].primary)
    c.setFont(FONT_SANS_BOLD, 6.3)
    c.drawRightString(CONTENT_LEFT + lw - 10, CONTENT_BOTTOM + rem_h - 12.5, "BLOOD WORK →")
    add_link(c, (CONTENT_LEFT + lw - 75, CONTENT_BOTTOM + rem_h - 19, CONTENT_LEFT + lw, CONTENT_BOTTOM + rem_h), reg, "health_blood")

    draw_table(
        c,
        CONTENT_LEFT + 6,
        CONTENT_BOTTOM + 6,
        lw - 12,
        bs - CONTENT_BOTTOM - 11,
        headers=[("SUPPLEMENT / VITAMIN", 0.30), ("DOSE", 0.16), ("TIMING (AM/PM/FOOD)", 0.24), ("TARGET MARKER", 0.22), ("ON", 0.08)],
        num_rows=12,
        accent=HEALTH_PRIMARY,
        header_bg=HEALTH_PALE,
        header_h=17.0,
        checkbox_cols=[4],
    )

    h1 = rem_h * 0.52
    h2 = rem_h - h1 - 8.0
    y1 = CONTENT_BOTTOM + rem_h - h1
    b1 = draw_section_card(c, rx, y1, rw, h1, "NUTRITION PRINCIPLES & LIPID-FRIENDLY HABITS", HEALTH_PRIMARY, HEALTH_PALE)
    draw_lined_area(c, rx + 10, y1 + 8, rw - 20, b1 - y1 - 13, step=18.0, checkboxes=True)

    b2 = draw_section_card(c, rx, CONTENT_BOTTOM, rw, h2, "FOODS TO PRIORITIZE / LIMIT & NOTES", HEALTH_PRIMARY, HEALTH_PALE)
    draw_dot_grid(c, rx + 6, CONTENT_BOTTOM + 6, rw - 12, b2 - CONTENT_BOTTOM - 10)
    c.showPage()


def draw_health_mealprep(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "health_mealprep")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=[
            ("← Hub", "health", False),
            ("Meal Prep", "health_mealprep", True),
            ("Groceries", "health_groceries", False),
            ("Recipes 1", "health_recipes:1", False),
            ("Recipes 2", "health_recipes:2", False),
        ],
    )
    y_top = draw_page_header(
        c,
        "Weekly Meal Prep & Rotation",
        "",
        HEALTH_PRIMARY,
        art_filename="doodle_mealprep.png",
    )

    body_h = y_top - CONTENT_BOTTOM
    top_h = body_h * 0.66
    bot_h = body_h - top_h - 10.0
    ty = y_top - top_h

    # Weekly rotation matrix (Mon..Sun x Breakfast/Lunch/Dinner/Snack)
    bm = draw_section_card(c, CONTENT_LEFT, ty, CONTENT_W, top_h, "WEEKLY MEAL ROTATION MATRIX", HEALTH_PRIMARY, HEALTH_PALE)
    draw_table(
        c,
        CONTENT_LEFT + 6,
        ty + 6,
        CONTENT_W - 12,
        bm - ty - 11,
        headers=[("DAY", 0.08), ("BREAKFAST", 0.23), ("LUNCH", 0.23), ("DINNER", 0.24), ("SNACKS / PROTEIN", 0.22)],
        num_rows=7,
        accent=HEALTH_PRIMARY,
        header_bg=HEALTH_PALE,
        header_h=17.0,
    )
    # Pre-label MON..SUN in column 0
    row_area = (bm - ty - 11) - 17.0
    rh = row_area / 7.0
    for i, dl in enumerate(["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]):
        ry = (ty + 6) + row_area - (i + 1) * rh
        c.setFillColor(HEALTH_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 7.2)
        c.drawString(CONTENT_LEFT + 12.0, ry + rh / 2.0 - 2.5, dl)

    # Bottom: Sunday Prep Checklist | Quick Emergency Meals
    w2 = (CONTENT_W - 10.0) / 2.0
    b1 = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, w2, bot_h, "BATCH COOKING / PREP CHECKLIST", HEALTH_PRIMARY, HEALTH_PALE)
    draw_lined_area(c, CONTENT_LEFT + 10, CONTENT_BOTTOM + 7, w2 - 20, b1 - CONTENT_BOTTOM - 12, step=17.5, checkboxes=True)

    b2 = draw_section_card(c, CONTENT_LEFT + w2 + 10.0, CONTENT_BOTTOM, w2, bot_h, "10-MINUTE HIGH-PROTEIN EMERGENCY MEALS", HEALTH_PRIMARY, HEALTH_PALE)
    draw_lined_area(c, CONTENT_LEFT + w2 + 20.0, CONTENT_BOTTOM + 7, w2 - 20, b2 - CONTENT_BOTTOM - 12, step=17.5)
    c.showPage()


def draw_health_groceries(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "health_groceries")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=[
            ("← Hub", "health", False),
            ("Meal Prep", "health_mealprep", False),
            ("Groceries", "health_groceries", True),
            ("Recipes 1", "health_recipes:1", False),
            ("Recipes 2", "health_recipes:2", False),
        ],
    )
    y_top = draw_page_header(
        c,
        "Core Grocery Staples & Pantry",
        "",
        HEALTH_PRIMARY,
        art_filename="doodle_gardening.png",
    )

    cats = [
        ("PROTEINS & DAIRY", MONTH_THEMES[3]),
        ("VEGETABLES & GREENS", MONTH_THEMES[8]),
        ("FRUITS & BERRIES", MONTH_THEMES[4]),
        ("HEALTHY FATS, NUTS & SEEDS", MONTH_THEMES[9]),
        ("GRAINS, LEGUMES & FIBER", MONTH_THEMES[11]),
        ("PANTRY, SPICES & SUPPLEMENTS", MONTH_THEMES[1]),
    ]
    cols, rows = 3, 2
    gx, gy = 10.0, 10.0
    cw = (CONTENT_W - 2 * gx) / cols
    ch = (y_top - CONTENT_BOTTOM - gy) / rows
    for i, (title, theme) in enumerate(cats):
        r = i // cols
        col = i % cols
        x = CONTENT_LEFT + col * (cw + gx)
        y = y_top - (r + 1) * ch - r * gy
        b = draw_section_card(c, x, y, cw, ch, title, theme.primary, theme.pale)
        draw_lined_area(c, x + 9, y + 7, cw - 18, b - y - 12, step=17.5, checkboxes=True)
    c.showPage()


def draw_health_recipes(c: Canvas, reg: PageRegistry, page_num: int) -> None:
    begin_page(c, reg, f"health_recipes:{page_num}")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=[
            ("← Hub", "health", False),
            ("Meal Prep", "health_mealprep", False),
            ("Groceries", "health_groceries", False),
            ("Recipes 1", "health_recipes:1", page_num == 1),
            ("Recipes 2", "health_recipes:2", page_num == 2),
        ],
    )
    y_top = draw_page_header(
        c,
        f"Go-To Healthy Recipes ({page_num}/2)",
        "",
        HEALTH_PRIMARY,
        art_filename="doodle_lettuce.png" if page_num == 1 else "doodle_picnic.png",
    )

    cols, rows = 2, 2
    gx, gy = 10.0, 10.0
    cw = (CONTENT_W - gx) / cols
    ch = (y_top - CONTENT_BOTTOM - gy) / rows
    start_r = 1 if page_num == 1 else 5

    for i in range(4):
        r = i // cols
        col = i % cols
        x = CONTENT_LEFT + col * (cw + gx)
        y = y_top - (r + 1) * ch - r * gy
        rn = start_r + i
        b = draw_section_card(c, x, y, cw, ch, f"RECIPE #{rn:02d}: ______________________________________", HEALTH_PRIMARY, HEALTH_PALE)

        # Macro bar
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS_SEMI, 6.4)
        c.drawString(x + 9, b - 12.0, "TIME: ______   KCAL: ______   PROTEIN: ______g   FIBER: ______g")
        c.setStrokeColor(LINE_LIGHT)
        c.line(x + 8, b - 17.5, x + cw - 8, b - 17.5)

        # Split inside card: Ingredients (42%) | Steps (58%)
        sp = x + cw * 0.42
        c.line(sp, y + 6, sp, b - 17.5)
        c.setFillColor(INK_FAINT)
        c.setFont(FONT_SANS_BOLD, 6.0)
        c.drawString(x + 9, b - 27.5, "INGREDIENTS")
        c.drawString(sp + 8, b - 27.5, "METHOD / NOTES")
        draw_lined_area(c, x + 9, y + 6, sp - x - 14, b - 31.0 - (y + 6), step=15.5)
        draw_dot_grid(c, sp + 6, y + 6, x + cw - sp - 12, b - 31.0 - (y + 6))

    c.showPage()


def draw_health_quarterly(c: Canvas, reg: PageRegistry, q: int) -> None:
    q_months = {1: "Jan – Mar", 2: "Apr – Jun", 3: "Jul – Sep", 4: "Oct – Dec"}[q]
    theme = MONTH_THEMES[(q - 1) * 3 + 2]
    begin_page(c, reg, f"health_q:{q}")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=[
            ("← Hub", "health", False),
            ("Q1", "health_q:1", q == 1),
            ("Q2", "health_q:2", q == 2),
            ("Q3", "health_q:3", q == 3),
            ("Q4", "health_q:4", q == 4),
        ],
    )
    q_doodles = {1: "doodle_stretching.png", 2: "doodle_bicycle.png", 3: "doodle_umbrella.png", 4: "doodle_celebrate.png"}
    y_top = draw_page_header(
        c,
        f"Q{q} Health, Sleep & Nutrition Review",
        f"{q_months} {YEAR}",
        HEALTH_PRIMARY,
        art_filename=q_doodles[q],
    )

    body_h = y_top - CONTENT_BOTTOM
    gap = 10.0
    lw = CONTENT_W * 0.52
    rw = CONTENT_W - lw - gap
    rx = CONTENT_LEFT + lw + gap

    # Left top: 3-Month Metrics Snapshot Table
    t_h = 156.0
    ty = y_top - t_h
    bt = draw_section_card(c, CONTENT_LEFT, ty, lw, t_h, f"Q{q} MONTHLY SNAPSHOT", HEALTH_PRIMARY, HEALTH_PALE)
    m_start = (q - 1) * 3 + 1
    m_hdrs = [MONTH_THEMES[m_start + i].abbr for i in range(3)]
    draw_table(
        c,
        CONTENT_LEFT + 6,
        ty + 6,
        lw - 12,
        bt - ty - 11,
        headers=[("METRIC", 0.37), (m_hdrs[0], 0.21), (m_hdrs[1], 0.21), (m_hdrs[2], 0.21)],
        num_rows=6,
        accent=HEALTH_PRIMARY,
        header_bg=HEALTH_PALE,
        header_h=16.0,
    )
    # Pre-label rows
    row_labels = ["Workouts Completed", "Avg Sleep (hrs)", "Avg Energy (1–5)", "Nutrition Consistency", "Weight / Waist", "Supplements Streak"]
    ra = (bt - ty - 11) - 16.0
    rh = ra / 6.0
    for i, rl in enumerate(row_labels):
        ry = (ty + 6) + ra - (i + 1) * rh
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_MED, 6.8)
        c.drawString(CONTENT_LEFT + 11.0, ry + rh / 2.0 - 2.3, rl)

    # Left bottom: Wins & What Worked
    bh_l = ty - 10.0 - CONTENT_BOTTOM
    bl = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, lw, bh_l, "WHAT WORKED BEST THIS QUARTER", HEALTH_PRIMARY, HEALTH_PALE)
    draw_dot_grid(c, CONTENT_LEFT + 6, CONTENT_BOTTOM + 6, lw - 12, bl - CONTENT_BOTTOM - 10)

    # Right top: Friction / Recovery / Biomarker Notes
    r1_h = body_h * 0.50
    y1 = y_top - r1_h
    b1 = draw_section_card(c, rx, y1, rw, r1_h, "RECOVERY, INJURIES & BIOMARKER NOTES", HEALTH_PRIMARY, HEALTH_PALE)
    draw_dot_grid(c, rx + 6, y1 + 6, rw - 12, b1 - y1 - 10)

    # Right bottom: Adjustments for Next Quarter
    r2_h = y1 - 10.0 - CONTENT_BOTTOM
    b2 = draw_section_card(c, rx, CONTENT_BOTTOM, rw, r2_h, "ADJUSTMENTS FOR NEXT QUARTER", HEALTH_PRIMARY, HEALTH_PALE)
    draw_lined_area(c, rx + 10, CONTENT_BOTTOM + 8, rw - 20, b2 - CONTENT_BOTTOM - 13, step=18.5, checkboxes=True)
    c.showPage()


def draw_health_notes(c: Canvas, reg: PageRegistry, page_num: int) -> None:
    begin_page(c, reg, f"health_notes:{page_num}")
    draw_chrome(
        c,
        reg,
        active_top="health",
        accent=HEALTH_PRIMARY,
        accent_soft=HEALTH_SOFT,
        context_pills=[
            ("← Hub", "health", False),
            ("Blood Work", "health_blood", False),
            ("Notes 1", "health_notes:1", page_num == 1),
            ("Notes 2", "health_notes:2", page_num == 2),
        ],
    )
    y_top = draw_page_header(
        c,
        f"Health & Medical Notes ({page_num}/2)",
        "",
        HEALTH_PRIMARY,
        art_filename="doodle_sleeping.png" if page_num == 1 else "doodle_reading.png",
    )
    body_h = y_top - CONTENT_BOTTOM
    b = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, CONTENT_W, body_h, "NOTES", HEALTH_PRIMARY, HEALTH_PALE)
    draw_dot_grid(c, CONTENT_LEFT + 6, CONTENT_BOTTOM + 6, CONTENT_W - 12, b - CONTENT_BOTTOM - 10)
    c.showPage()
