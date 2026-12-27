"""Yearly Overview (2027), Yearly Goals, 8 Goal Breakouts, and Year-in-Review Balance Wheel."""

import calendar
import datetime
import math

from reportlab.pdfgen.canvas import Canvas

from chrome import (
    add_link,
    begin_page,
    draw_chrome,
    draw_dot_grid,
    draw_lined_area,
    draw_page_header,
    draw_progress_bar,
    draw_section_card,
    draw_square_grid,
)
from config import (
    CARD_BG,
    CARD_TINT,
    CONTENT_BOTTOM,
    CONTENT_H,
    CONTENT_LEFT,
    CONTENT_RIGHT,
    CONTENT_TOP,
    CONTENT_W,
    FONT_SANS,
    FONT_SANS_BOLD,
    FONT_SANS_MED,
    FONT_SANS_SEMI,
    FONT_SERIF_BOLD,
    INK,
    INK_FAINT,
    INK_MUTED,
    INK_SOFT,
    LINE_LIGHT,
    LINE_STRONG,
    MONTH_THEMES,
    NEUTRAL_PRIMARY,
    NEUTRAL_SOFT,
    NUM_GOALS,
    PAPER,
    WHITE,
    YEAR,
)
from page_registry import PageRegistry


def draw_yearly_overview(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "yearly")
    draw_chrome(
        c,
        reg,
        active_top="yearly",
        accent=NEUTRAL_PRIMARY,
        accent_soft=NEUTRAL_SOFT,
        context_pills=[
            ("Overview", "yearly", True),
            ("Yearly Goals", "yearly_goals", False),
            ("Year Review", "year_review", False),
        ],
    )
    y_top = draw_page_header(
        c,
        f"{YEAR} Yearly Overview",
        "",
        NEUTRAL_PRIMARY,
        art_filename="doodle_celebrate.png",
    )

    # 4 columns x 3 rows of mini-months
    cols, rows = 4, 3
    gx, gy = 10.0, 9.0
    mw = (CONTENT_W - (cols - 1) * gx) / cols
    mh = (y_top - CONTENT_BOTTOM - (rows - 1) * gy) / rows

    cal = calendar.Calendar(firstweekday=0)  # Monday start
    weekdays = ["M", "T", "W", "T", "F", "S", "S"]

    for m in range(1, 13):
        theme = MONTH_THEMES[m]
        r = (m - 1) // cols
        col = (m - 1) % cols
        mx = CONTENT_LEFT + col * (mw + gx)
        my = y_top - (r + 1) * mh - r * gy

        # Card
        c.setFillColor(CARD_BG)
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.6)
        c.roundRect(mx, my, mw, mh, 5.0, fill=1, stroke=1)

        # Month header band
        hh = 21.0
        c.setFillColor(theme.pale)
        c.roundRect(mx + 0.5, my + mh - hh, mw - 1.0, hh - 0.5, 4.5, fill=1, stroke=0)
        c.rect(mx + 0.5, my + mh - hh, mw - 1.0, 5.0, fill=1, stroke=0)
        c.setStrokeColor(theme.soft)
        c.setLineWidth(0.5)
        c.line(mx, my + mh - hh, mx + mw, my + mh - hh)

        c.setFillColor(theme.primary)
        c.setFont(FONT_SERIF_BOLD, 10.5)
        c.drawString(mx + 9.0, my + mh - 14.5, theme.name)
        c.setFont(FONT_SANS_BOLD, 6.4)
        c.drawRightString(mx + mw - 8.0, my + mh - 13.5, f"{m:02d} →")
        add_link(c, (mx, my + mh - hh, mx + mw, my + mh), reg, f"month:{m:02d}")

        # Weekday header row (left 20pt reserved for week badge)
        wk_col_w = 21.0
        day_area_w = mw - wk_col_w - 10.0
        cell_w = day_area_w / 7.0
        wd_y = my + mh - hh - 12.5
        c.setFont(FONT_SANS_BOLD, 6.0)
        c.setFillColor(INK_FAINT)
        c.drawCentredString(mx + 5.0 + wk_col_w / 2.0, wd_y, "WK")
        for i, wd in enumerate(weekdays):
            c.setFillColor(theme.primary if i >= 5 else INK_MUTED)
            c.drawCentredString(mx + 5.0 + wk_col_w + (i + 0.5) * cell_w, wd_y, wd)

        # Month date rows (up to 6 weeks)
        month_weeks = cal.monthdatescalendar(YEAR, m)
        grid_top = wd_y - 4.0
        grid_bot = my + 5.0
        row_h = (grid_top - grid_bot) / 6.0

        for wr_idx, week_dates in enumerate(month_weeks):
            ry = grid_top - (wr_idx + 1) * row_h
            # Find week info from first in-year day of this row
            in_year_days = [d for d in week_dates if d.year == YEAR]
            if in_year_days:
                # Pick first day belonging to month m for accurate week link
                in_m = [d for d in in_year_days if d.month == m]
                ref_day = in_m[0] if in_m else in_year_days[0]
                winfo = reg.week_for_date(ref_day)
                bx = mx + 4.5
                c.setFillColor(theme.pale)
                c.roundRect(bx, ry + 1.5, wk_col_w - 3.0, row_h - 3.0, 2.0, fill=1, stroke=0)
                c.setFillColor(theme.primary)
                c.setFont(FONT_SANS_SEMI, 5.6)
                c.drawCentredString(bx + (wk_col_w - 3.0) / 2.0, ry + row_h / 2.0 - 2.0, winfo.label)
                add_link(c, (bx, ry, bx + wk_col_w - 1.0, ry + row_h), reg, f"week:{winfo.index:02d}")

            for d_idx, dt in enumerate(week_dates):
                if dt.month != m:
                    continue
                dx = mx + 5.0 + wk_col_w + d_idx * cell_w
                c.setFillColor(theme.primary if d_idx >= 5 else INK_SOFT)
                c.setFont(FONT_SANS_MED, 6.8)
                c.drawCentredString(dx + cell_w / 2.0, ry + row_h / 2.0 - 2.3, str(dt.day))
                add_link(c, (dx, ry, dx + cell_w, ry + row_h), reg, f"day:{dt.isoformat()}")

    c.showPage()


def draw_yearly_goals(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "yearly_goals")
    draw_chrome(
        c,
        reg,
        active_top="yearly",
        accent=NEUTRAL_PRIMARY,
        accent_soft=NEUTRAL_SOFT,
        context_pills=[
            ("Overview", "yearly", False),
            ("Yearly Goals", "yearly_goals", True),
            ("Year Review", "year_review", False),
        ],
    )
    y_top = draw_page_header(
        c,
        f"{YEAR} Goals & Intentions",
        "",
        NEUTRAL_PRIMARY,
        art_filename="doodle_stretching.png",
    )

    # Top North Star / Theme of the Year banner
    banner_h = 56.0
    by = y_top - banner_h
    b_top = draw_section_card(c, CONTENT_LEFT, by, CONTENT_W, banner_h, "2027 WORD / THEME OF THE YEAR & CORE INTENTION", NEUTRAL_PRIMARY, NEUTRAL_SOFT)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.45)
    c.line(CONTENT_LEFT + 12, by + 13.0, CONTENT_RIGHT - 12, by + 13.0)

    # 8 Linked Goal Cards (4 cols x 2 rows)
    grid_top = by - 10.0
    grid_h = grid_top - CONTENT_BOTTOM
    cols, rows = 4, 2
    gx, gy = 10.0, 10.0
    cw = (CONTENT_W - (cols - 1) * gx) / cols
    ch = (grid_h - (rows - 1) * gy) / rows

    goal_accents = [
        MONTH_THEMES[1], MONTH_THEMES[3], MONTH_THEMES[5], MONTH_THEMES[7],
        MONTH_THEMES[9], MONTH_THEMES[10], MONTH_THEMES[11], MONTH_THEMES[12],
    ]

    for g in range(1, NUM_GOALS + 1):
        theme = goal_accents[(g - 1) % len(goal_accents)]
        r = (g - 1) // cols
        col = (g - 1) % cols
        x = CONTENT_LEFT + col * (cw + gx)
        y = grid_top - (r + 1) * ch - r * gy

        body = draw_section_card(c, x, y, cw, ch, f"GOAL #{g:02d}", theme.primary, theme.pale)
        # Open link pill in top-right of card header
        ox = x + cw - 46.0
        oy = y + ch - 16.0
        c.setFillColor(theme.primary)
        c.roundRect(ox, oy, 39.0, 12.5, 2.5, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont(FONT_SANS_BOLD, 6.2)
        c.drawCentredString(ox + 19.5, oy + 3.8, "OPEN →")
        add_link(c, (x, y + ch - 21.0, x + cw, y + ch), reg, f"goal:{g:02d}")

        # Goal title & why lines
        c.setFillColor(INK_FAINT)
        c.setFont(FONT_SANS_SEMI, 6.2)
        c.drawString(x + 9, body - 11.0, "GOAL / OUTCOME")
        draw_lined_area(c, x + 9, y + 48.0, cw - 18.0, body - 14.0 - (y + 48.0), step=17.0)

        # Target date + Progress Bar at bottom of card
        c.setFillColor(INK_FAINT)
        c.setFont(FONT_SANS_SEMI, 6.0)
        c.drawString(x + 9, y + 36.0, "TARGET DATE: _______________")
        c.drawString(x + 9, y + 23.0, "PROGRESS (0–100%)")
        draw_progress_bar(c, x + 9, y + 10.0, cw - 18.0, 9.5, segments=10, accent=theme.primary, soft=theme.soft)

    c.showPage()


def draw_goal_breakout(c: Canvas, reg: PageRegistry, g: int) -> None:
    theme = MONTH_THEMES[((g - 1) % 12) + 1]
    prev_key = f"goal:{g-1:02d}" if g > 1 else None
    next_key = f"goal:{g+1:02d}" if g < NUM_GOALS else None
    begin_page(c, reg, f"goal:{g:02d}")
    draw_chrome(
        c,
        reg,
        active_top="yearly",
        accent=theme.primary,
        accent_soft=theme.soft,
        context_pills=[
            ("← All Goals", "yearly_goals", False),
            (f"< G{g-1:02d}" if prev_key else "<", prev_key, False),
            (f"Goal #{g:02d}", f"goal:{g:02d}", True),
            (f"G{g+1:02d} >" if next_key else ">", next_key, False),
        ],
    )
    y_top = draw_page_header(
        c,
        f"Goal #{g:02d} Breakout",
        "",
        theme.primary,
    )

    # Top Title + 20-segment progress bar strip
    strip_h = 56.0
    sy = y_top - strip_h
    draw_section_card(c, CONTENT_LEFT, sy, CONTENT_W, strip_h, "", theme.primary)
    c.setFillColor(INK_FAINT)
    c.setFont(FONT_SANS_BOLD, 6.6)
    c.drawString(CONTENT_LEFT + 12, sy + strip_h - 14.0, "GOAL TITLE")
    c.setStrokeColor(LINE_LIGHT)
    c.line(CONTENT_LEFT + 12, sy + 14.0, CONTENT_LEFT + 410.0, sy + 14.0)

    c.drawString(CONTENT_LEFT + 430, sy + strip_h - 14.0, "OVERALL PROGRESS (SHADE 5% BLOCKS)")
    draw_progress_bar(c, CONTENT_LEFT + 430, sy + 20.0, CONTENT_RIGHT - (CONTENT_LEFT + 430) - 14.0, 14.0, segments=20, accent=theme.primary, soft=theme.soft, show_ticks=True)

    # Two columns below
    body_h = sy - 10.0 - CONTENT_BOTTOM
    left_w = 390.0
    right_w = CONTENT_W - left_w - 12.0
    rx = CONTENT_LEFT + left_w + 12.0

    # Left top: Why & Definition of Done
    why_h = 128.0
    wy = CONTENT_BOTTOM + body_h - why_h
    bw = draw_section_card(c, CONTENT_LEFT, wy, left_w, why_h, "WHY THIS MATTERS & DEFINITION OF DONE", theme.primary, theme.pale)
    draw_dot_grid(c, CONTENT_LEFT + 6, wy + 6, left_w - 12, bw - wy - 12)

    # Left bottom: Action Milestones Checklist
    mh = wy - 10.0 - CONTENT_BOTTOM
    bm = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, left_w, mh, "KEY MILESTONES & ACTION STEPS", theme.primary, theme.pale)
    draw_lined_area(c, CONTENT_LEFT + 10, CONTENT_BOTTOM + 8, left_w - 20, bm - CONTENT_BOTTOM - 14, step=18.5, checkboxes=True)

    # Right top: Obstacles & Systems / Habits
    ob_h = 170.0
    oy = CONTENT_BOTTOM + body_h - ob_h
    bo = draw_section_card(c, rx, oy, right_w, ob_h, "SYSTEMS, HABITS & POTENTIAL BLOCKERS", theme.primary, theme.pale)
    draw_lined_area(c, rx + 10, oy + 8, right_w - 20, bo - oy - 14, step=18.0)

    # Right bottom: Check-In & Reflection Log
    rh = oy - 10.0 - CONTENT_BOTTOM
    br = draw_section_card(c, rx, CONTENT_BOTTOM, right_w, rh, "QUARTERLY / MONTHLY CHECK-INS & NOTES", theme.primary, theme.pale)
    draw_square_grid(c, rx + 6, CONTENT_BOTTOM + 6, right_w - 12, br - CONTENT_BOTTOM - 12)

    c.showPage()


def draw_year_review(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "year_review")
    draw_chrome(
        c,
        reg,
        active_top="yearly",
        accent=NEUTRAL_PRIMARY,
        accent_soft=NEUTRAL_SOFT,
        context_pills=[
            ("Overview", "yearly", False),
            ("Yearly Goals", "yearly_goals", False),
            ("Year Review", "year_review", True),
        ],
    )
    y_top = draw_page_header(
        c,
        f"{YEAR} Balance Wheel & Year in Review",
        "",
        NEUTRAL_PRIMARY,
        art_filename="doodle_music.png",
    )

    body_h = y_top - CONTENT_BOTTOM
    left_w = 376.0
    right_w = CONTENT_W - left_w - 12.0
    rx = CONTENT_LEFT + left_w + 12.0

    # Left: Level 10 Life / Balance Wheel
    bw = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, left_w, body_h, "LIFE BALANCE WHEEL (LEVEL 10)", NEUTRAL_PRIMARY, NEUTRAL_SOFT)
    cx = CONTENT_LEFT + left_w / 2.0
    cy = CONTENT_BOTTOM + (bw - CONTENT_BOTTOM) / 2.0 + 6.0
    max_r = min(left_w, bw - CONTENT_BOTTOM) * 0.365

    spokes = [
        "Health & Fitness",
        "Nutrition & Labs",
        "Projects & Craft",
        "Engineering / Work",
        "Relationships",
        "Travel & Adventure",
        "Finance",
        "Mind & Joy",
    ]
    n = len(spokes)

    # Concentric rings 1..10
    for ring in range(1, 11):
        rr = max_r * (ring / 10.0)
        c.setStrokeColor(LINE_STRONG if ring in (5, 10) else LINE_LIGHT)
        c.setLineWidth(0.8 if ring == 10 else (0.55 if ring == 5 else 0.4))
        c.circle(cx, cy, rr, fill=0, stroke=1)
        if ring in (2, 4, 6, 8, 10):
            c.setFillColor(INK_FAINT)
            c.setFont(FONT_SANS, 5.5)
            c.drawString(cx + 2.0, cy + rr - 6.0, str(ring))

    # Spokes & labels
    for i, label in enumerate(spokes):
        angle = math.radians(90.0 - i * (360.0 / n))
        ex = cx + max_r * math.cos(angle)
        ey = cy + max_r * math.sin(angle)
        c.setStrokeColor(LINE_STRONG)
        c.setLineWidth(0.55)
        c.line(cx, cy, ex, ey)

        # Mid-wedge label
        mid_ang = math.radians(90.0 - (i + 0.5) * (360.0 / n))
        lx = cx + (max_r + 24.0) * math.cos(mid_ang)
        ly = cy + (max_r + 24.0) * math.sin(mid_ang)
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_BOLD, 6.8)
        c.drawCentredString(lx, ly - 2.0, label)

    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS, 6.8)
    c.drawCentredString(cx, CONTENT_BOTTOM + 14.0, "Tip: Shade Start-of-Year in one highlighter color & End-of-Year in another.")

    # Right: 4 reflection cards stacked
    prompts = [
        ("BIGGEST WINS & PROUDEST BUILDS OF 2027", MONTH_THEMES[3]),
        ("HEALTH, HABITS & PERSONAL GROWTH", MONTH_THEMES[6]),
        ("CHALLENGES & HARD-EARNED LESSONS", MONTH_THEMES[9]),
        ("LEAVING BEHIND · CARRYING INTO 2028", MONTH_THEMES[12]),
    ]
    ph = (body_h - 3 * 8.0) / 4.0
    for i, (ptitle, theme) in enumerate(prompts):
        py = y_top - (i + 1) * ph - i * 8.0
        bp = draw_section_card(c, rx, py, right_w, ph, ptitle, theme.primary, theme.pale)
        draw_dot_grid(c, rx + 6, py + 6, right_w - 12, bp - py - 10)

    c.showPage()
