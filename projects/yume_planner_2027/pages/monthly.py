"""Monthly calendar spreads (12 smooth pastel themes, Monday start, clean headers + joyful doodles)."""

import calendar

from reportlab.pdfgen.canvas import Canvas

from chrome import (
    add_link,
    begin_page,
    draw_chrome,
    draw_doodle,
    draw_dot_grid,
    draw_lined_area,
    draw_page_header,
    draw_section_card,
)
from config import (
    ALL_DAILY_DOODLES,
    CARD_BG,
    CONTENT_BOTTOM,
    CONTENT_LEFT,
    CONTENT_W,
    FONT_SANS,
    FONT_SANS_BOLD,
    HEALTH_PRIMARY,
    INK_FAINT,
    INK_SOFT,
    LINE_LIGHT,
    MONTH_THEMES,
    WHITE,
    YEAR,
)
from page_registry import PageRegistry

# Playful seasonal doodle pairing for each month's Reflection corner
MONTH_DOODLES = {
    1: "doodle_coffee.png",
    2: "doodle_reading.png",
    3: "doodle_gardening.png",
    4: "doodle_bicycle.png",
    5: "doodle_stretching.png",
    6: "doodle_umbrella.png",
    7: "doodle_picnic.png",
    8: "doodle_water.png",
    9: "doodle_running.png",
    10: "doodle_music.png",
    11: "doodle_journal.png",
    12: "doodle_celebrate.png",
}


def draw_monthly(c: Canvas, reg: PageRegistry, month: int) -> None:
    theme = MONTH_THEMES[month]
    prev_m = f"month:{month-1:02d}" if month > 1 else None
    next_m = f"month:{month+1:02d}" if month < 12 else None

    begin_page(c, reg, f"month:{month:02d}")
    draw_chrome(
        c,
        reg,
        active_top=None,
        active_month=month,
        accent=theme.primary,
        accent_soft=theme.soft,
        context_pills=[
            (f"< {MONTH_THEMES[month-1].abbr}" if prev_m else "<", prev_m, False),
            (f"{theme.abbr} {YEAR}", f"month:{month:02d}", True),
            (f"{MONTH_THEMES[month+1].abbr} >" if next_m else ">", next_m, False),
        ],
    )
    # Clean header — zero motif subtext clutter!
    y_top = draw_page_header(
        c,
        f"{theme.name} {YEAR}",
        "",
        theme.primary,
        art_filename=theme.art_filename,
    )

    body_h = y_top - CONTENT_BOTTOM
    side_w = 186.0
    gap = 10.0
    cal_w = CONTENT_W - side_w - gap
    cal_x = CONTENT_LEFT
    side_x = cal_x + cal_w + gap

    # --- Left: Main Calendar Grid ---
    c.setFillColor(CARD_BG)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.65)
    c.roundRect(cal_x, CONTENT_BOTTOM, cal_w, body_h, 5.0, fill=1, stroke=1)

    wk_col_w = 28.0
    day_col_w = (cal_w - wk_col_w) / 7.0
    wd_bar_h = 22.0
    wd_y = y_top - wd_bar_h

    c.setFillColor(theme.pale)
    c.roundRect(cal_x + 0.5, wd_y, cal_w - 1.0, wd_bar_h - 0.5, 4.5, fill=1, stroke=0)
    c.rect(cal_x + 0.5, wd_y, cal_w - 1.0, 5.0, fill=1, stroke=0)
    c.setStrokeColor(theme.soft)
    c.setLineWidth(0.6)
    c.line(cal_x, wd_y, cal_x + cal_w, wd_y)

    c.setFillColor(theme.primary)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawCentredString(cal_x + wk_col_w / 2.0, wd_y + 7.5, "REV")
    days_hdr = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    for i, label in enumerate(days_hdr):
        c.setFillColor(theme.primary if i >= 5 else INK_SOFT)
        c.setFont(FONT_SANS_BOLD, 7.6)
        c.drawCentredString(cal_x + wk_col_w + (i + 0.5) * day_col_w, wd_y + 7.5, label)

    cal = calendar.Calendar(firstweekday=0)
    month_weeks = cal.monthdatescalendar(YEAR, month)
    num_rows = len(month_weeks)
    grid_h = wd_y - CONTENT_BOTTOM
    row_h = grid_h / num_rows

    c.saveState()
    c.setFillColor(theme.pale)
    c.setFillAlpha(0.45)
    c.rect(cal_x + wk_col_w + 5 * day_col_w, CONTENT_BOTTOM + 0.5, 2 * day_col_w - 0.5, grid_h - 0.5, fill=1, stroke=0)
    c.restoreState()

    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.5)
    c.line(cal_x + wk_col_w, CONTENT_BOTTOM, cal_x + wk_col_w, y_top)
    for i in range(1, 7):
        lx = cal_x + wk_col_w + i * day_col_w
        c.line(lx, CONTENT_BOTTOM, lx, wd_y)

    for r_idx, week_dates in enumerate(month_weeks):
        ry = wd_y - (r_idx + 1) * row_h
        if r_idx < num_rows - 1:
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.5)
            c.line(cal_x, ry, cal_x + cal_w, ry)

        in_m = [d for d in week_dates if d.year == YEAR and d.month == month]
        if in_m:
            winfo = reg.week_for_date(in_m[0])
            bx = cal_x + 3.5
            by = ry + row_h / 2.0 - 11.0
            c.setFillColor(theme.soft)
            c.roundRect(bx, by, wk_col_w - 7.0, 22.0, 3.0, fill=1, stroke=0)
            c.setFillColor(theme.primary)
            c.setFont(FONT_SANS_BOLD, 6.6)
            c.drawCentredString(bx + (wk_col_w - 7.0) / 2.0, by + 8.0, winfo.label)
            add_link(c, (cal_x, ry + 2.0, cal_x + wk_col_w, ry + row_h - 2.0), reg, f"week:{winfo.index:02d}")

        for d_idx, dt in enumerate(week_dates):
            dx = cal_x + wk_col_w + d_idx * day_col_w
            if dt.month != month:
                c.setFillColor(INK_FAINT)
                c.setFont(FONT_SANS, 7.2)
                c.drawString(dx + 6.0, ry + row_h - 13.0, str(dt.day))
                continue

            pill_w, pill_h = 21.0, 15.0
            px = dx + 4.0
            py = ry + row_h - pill_h - 3.5
            c.setFillColor(theme.primary if d_idx >= 5 else theme.soft)
            c.roundRect(px, py, pill_w, pill_h, 3.0, fill=1, stroke=0)
            c.setFillColor(WHITE if d_idx >= 5 else theme.primary)
            c.setFont(FONT_SANS_BOLD, 7.6)
            c.drawCentredString(px + pill_w / 2.0, py + 4.4, f"{dt.day:02d}")
            add_link(c, (dx + 1.0, py - 4.0, dx + pill_w + 10.0, ry + row_h), reg, f"day:{dt.isoformat()}")

            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.3)
            line_y = py - 12.0
            while line_y > ry + 7.0:
                c.line(dx + 5.0, line_y, dx + day_col_w - 5.0, line_y)
                line_y -= 15.0

    # --- Right Sidebar ---
    h_focus = 132.0
    h_proj = 104.0
    h_health = 92.0
    h_notes = body_h - h_focus - h_proj - h_health - 24.0

    fy = y_top - h_focus
    bf = draw_section_card(c, side_x, fy, side_w, h_focus, "MONTHLY FOCUS", theme.primary, theme.pale)
    draw_lined_area(c, side_x + 9, fy + 8, side_w - 18, bf - fy - 14, step=18.5, checkboxes=True)

    py = fy - 8.0 - h_proj
    bp = draw_section_card(c, side_x, py, side_w, h_proj, "PROJECTS", theme.primary, theme.pale)
    c.setFillColor(theme.primary)
    c.setFont(FONT_SANS_BOLD, 6.2)
    c.drawRightString(side_x + side_w - 8, py + h_proj - 12.5, "HUB →")
    add_link(c, (side_x + side_w - 42, py + h_proj - 19, side_x + side_w, py + h_proj), reg, "projects")
    draw_lined_area(c, side_x + 9, py + 8, side_w - 18, bp - py - 14, step=18.0, checkboxes=True)

    hy = py - 8.0 - h_health
    bh = draw_section_card(c, side_x, hy, side_w, h_health, "HEALTH & NUTRITION", HEALTH_PRIMARY, theme.pale)
    c.setFillColor(HEALTH_PRIMARY)
    c.setFont(FONT_SANS_BOLD, 6.2)
    c.drawRightString(side_x + side_w - 8, hy + h_health - 12.5, "GRID →")
    habit_key = "health_habits:1" if month <= 6 else "health_habits:2"
    add_link(c, (side_x + side_w - 42, hy + h_health - 19, side_x + side_w, hy + h_health), reg, habit_key)
    draw_lined_area(c, side_x + 9, hy + 8, side_w - 18, bh - hy - 14, step=17.0, checkboxes=True)

    ny = CONTENT_BOTTOM
    bn = draw_section_card(c, side_x, ny, side_w, h_notes, "NOTES", theme.primary, theme.pale)
    draw_dot_grid(c, side_x + 6, ny + 6, side_w - 12, bn - ny - 10)
    # Cheerful whimsical doodle tucked gently in bottom-right of Notes card
    doodle_wm = MONTH_DOODLES[month].replace(".png", "_wm.png")
    draw_doodle(c, doodle_wm, side_x + side_w - 52.0, ny + 4.0, 46.0, 38.0, align_x="right", align_y="bottom")

    c.showPage()
