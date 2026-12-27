"""Weekly Review spreads (53 weeks, smooth pastel themes, grid-snapped priorities & happy doodles)."""

from reportlab.pdfgen.canvas import Canvas

from chrome import (
    add_link,
    begin_page,
    draw_checkbox,
    draw_chrome,
    draw_doodle,
    draw_dot_grid,
    draw_page_header,
    draw_section_card,
    draw_square_grid,
    draw_table,
)
from config import (
    ALL_DAILY_DOODLES,
    CONTENT_BOTTOM,
    CONTENT_LEFT,
    CONTENT_W,
    FONT_SANS_BOLD,
    FONT_SANS_MED,
    FONT_SANS_SEMI,
    GRID_STEP,
    HEALTH_PRIMARY,
    INK_MUTED,
    INK_SOFT,
    LINE_LIGHT,
    LINE_STRONG,
    MONTH_THEMES,
)
from page_registry import PageRegistry, WeekInfo


def draw_weekly_review(c: Canvas, reg: PageRegistry, w: WeekInfo) -> None:
    theme = MONTH_THEMES[w.primary_month]
    prev_k = f"week:{w.index-1:02d}" if w.index > 1 else None
    next_k = f"week:{w.index+1:02d}" if w.index < len(reg.weeks) else None

    begin_page(c, reg, f"week:{w.index:02d}")
    draw_chrome(
        c,
        reg,
        active_top=None,
        active_month=w.primary_month,
        accent=theme.primary,
        accent_soft=theme.soft,
        context_pills=[
            (f"< W{w.index-1:02d}" if prev_k else "<", prev_k, False),
            (theme.abbr, f"month:{w.primary_month:02d}", False),
            (f"{w.label} Review", f"week:{w.index:02d}", True),
            (f"W{w.index+1:02d} >" if next_k else ">", next_k, False),
        ],
    )

    span_str = f"{w.start_date.strftime('%a %d %b')}  –  {w.end_date.strftime('%a %d %b %Y')}"
    # Rotate cheerful whimsical doodles across all 53 Weekly Reviews!
    wk_doodle = ALL_DAILY_DOODLES[(w.index - 1) % len(ALL_DAILY_DOODLES)]
    y_top = draw_page_header(
        c,
        f"Weekly Review · {w.label}",
        span_str,
        theme.primary,
        art_filename=wk_doodle,
    )

    # Quick-jump Day Strip
    day_strip_h = 22.0
    ds_y = y_top - day_strip_h
    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawString(CONTENT_LEFT, ds_y + 7.5, "DAYS:")
    dx = CONTENT_LEFT + 44.0
    pill_w = (CONTENT_W - 44.0 - 6 * 5.0) / 7.0
    for dt in w.days:
        c.setFillColor(theme.pale)
        c.setStrokeColor(theme.soft)
        c.setLineWidth(0.55)
        c.roundRect(dx, ds_y + 1.0, pill_w, day_strip_h - 2.0, 3.5, fill=1, stroke=1)
        c.setFillColor(theme.primary)
        c.setFont(FONT_SANS_BOLD, 7.2)
        c.drawCentredString(dx + pill_w / 2.0, ds_y + 7.5, dt.strftime("%a · %d %b"))
        add_link(c, (dx, ds_y, dx + pill_w, ds_y + day_strip_h), reg, f"day:{dt.isoformat()}")
        dx += pill_w + 5.0

    body_top = ds_y - 10.0
    body_h = body_top - CONTENT_BOTTOM
    gap = 12.0
    left_w = 404.0
    right_w = CONTENT_W - left_w - gap
    rx = CONTENT_LEFT + left_w + gap

    # --- Left Column ---
    h_wins = 136.0
    h_fric = 118.0
    h_next = body_h - h_wins - h_fric - 16.0

    wy = body_top - h_wins
    bw = draw_section_card(c, CONTENT_LEFT, wy, left_w, h_wins, "WINS & HIGHLIGHTS", theme.primary, theme.pale)
    draw_dot_grid(c, CONTENT_LEFT + 6, wy + 6, left_w - 12, bw - wy - 10)

    fy = wy - 8.0 - h_fric
    bf = draw_section_card(c, CONTENT_LEFT, fy, left_w, h_fric, "FRICTION & LESSONS", theme.primary, theme.pale)
    draw_dot_grid(c, CONTENT_LEFT + 6, fy + 6, left_w - 12, bf - fy - 10)

    ny = CONTENT_BOTTOM
    bn = draw_section_card(c, CONTENT_LEFT, ny, left_w, h_next, "NEXT WEEK'S TOP 3 & CARRYOVER", theme.primary, theme.pale)
    # Mathematically snapped grid inside Next Week card
    n_cols = int((left_w - 12.0) // GRID_STEP)
    n_rows = int((bn - ny - 10.0) // GRID_STEP)
    ng_w = n_cols * GRID_STEP
    ng_h = n_rows * GRID_STEP
    ngx = CONTENT_LEFT + (left_w - ng_w) / 2.0
    ngy = ny + (bn - ny - ng_h) / 2.0
    ng_top = ngy + ng_h
    draw_square_grid(c, ngx, ngy, ng_w, ng_h, step=GRID_STEP, border=True, border_color=LINE_LIGHT)
    for p in range(3):
        cy = ng_top - (p + 0.5) * GRID_STEP
        c.setFillColor(theme.soft)
        c.circle(ngx + GRID_STEP * 0.5, cy, 4.7, fill=1, stroke=0)
        c.setFillColor(theme.primary)
        c.setFont(FONT_SANS_BOLD, 6.2)
        c.drawCentredString(ngx + GRID_STEP * 0.5, cy - 2.2, str(p + 1))

    # --- Right Column ---
    h_health = 152.0
    h_proj = 172.0
    h_mind = body_h - h_health - h_proj - 16.0

    hy = body_top - h_health
    bh = draw_section_card(c, rx, hy, right_w, h_health, "HEALTH, FITNESS & NUTRITION", HEALTH_PRIMARY, theme.pale)
    habits = ["Workout / Movement", "Nutrition / Protein", "Sleep 7h+", "Hydration / Supps"]
    hx_lbl = rx + 10.0
    hx_grid = rx + 128.0
    day_step = (right_w - 138.0) / 7.0
    c.setFont(FONT_SANS_BOLD, 6.4)
    c.setFillColor(INK_MUTED)
    for i, dl in enumerate(["M", "T", "W", "T", "F", "S", "S"]):
        c.drawCentredString(hx_grid + (i + 0.5) * day_step, bh - 12.0, dl)

    row_y = bh - 26.0
    for hb in habits:
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_MED, 7.2)
        c.drawString(hx_lbl, row_y + 1.5, hb)
        for i in range(7):
            draw_checkbox(c, hx_grid + (i + 0.5) * day_step - 4.0, row_y, 8.0, LINE_STRONG)
        row_y -= 17.5

    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.45)
    c.line(rx + 10, hy + 38.0, rx + right_w - 10, hy + 38.0)
    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_SEMI, 7.0)
    c.drawString(rx + 10, hy + 24.0, "AVG ENERGY:   1   2   3   4   5          RECOVERY NOTE:")
    c.line(rx + 10, hy + 10.0, rx + right_w - 10, hy + 10.0)

    py = hy - 8.0 - h_proj
    bp = draw_section_card(c, rx, py, right_w, h_proj, "PROJECTS PULSE", theme.primary, theme.pale)
    c.setFillColor(theme.primary)
    c.setFont(FONT_SANS_BOLD, 6.4)
    c.drawRightString(rx + right_w - 9, py + h_proj - 12.5, "PROJECTS HUB →")
    add_link(c, (rx + right_w - 75, py + h_proj - 19, rx + right_w, py + h_proj), reg, "projects")
    draw_table(
        c,
        rx + 6,
        py + 6,
        right_w - 12,
        bp - py - 11,
        headers=[("PROJECT", 0.30), ("PROGRESS MADE", 0.38), ("NEXT UNBLOCK", 0.32)],
        num_rows=6,
        accent=theme.primary,
        header_bg=theme.pale,
        header_h=16.0,
    )

    my = CONTENT_BOTTOM
    bm = draw_section_card(c, rx, my, right_w, h_mind, "GRATITUDE & MIND RESET", theme.primary, theme.pale)
    draw_dot_grid(c, rx + 6, my + 6, right_w - 12, bm - my - 10)
    # Second contrasting doodle watermark in bottom-right of Gratitude
    doodle2 = ALL_DAILY_DOODLES[(w.index + 11) % len(ALL_DAILY_DOODLES)].replace(".png", "_wm.png")
    draw_doodle(c, doodle2, rx + right_w - 54.0, my + 4.0, 48.0, 38.0, align_x="right", align_y="bottom")

    c.showPage()
