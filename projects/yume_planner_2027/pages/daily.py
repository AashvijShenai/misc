"""2-Day Landscape Daily Spreads (183 spreads covering all 365 days of 2027).

Tight, mathematically grid-snapped 60% Square Grid (Fitness + Tasks) / 40% Dot Grid (Journal),
smooth pastel monthly palettes, zero clutter subtext, and rotating whimsical happy doodles.
"""

import datetime
from typing import Optional

from reportlab.pdfgen.canvas import Canvas

from chrome import (
    add_link,
    begin_page,
    draw_checkbox,
    draw_chrome,
    draw_doodle,
    draw_dot_grid,
    draw_square_grid,
    get_image,
)
from config import (
    ALL_DAILY_DOODLES,
    CARD_BG,
    CONTENT_BOTTOM,
    CONTENT_LEFT,
    CONTENT_RIGHT,
    CONTENT_TOP,
    CONTENT_W,
    DOT_COLOR,
    FONT_SANS,
    FONT_SANS_BOLD,
    FONT_SANS_MED,
    FONT_SANS_SEMI,
    FONT_SERIF_BOLD,
    GRID_STEP,
    HEALTH_PRIMARY,
    INK,
    INK_FAINT,
    INK_MUTED,
    INK_SOFT,
    LINE_LIGHT,
    LINE_STRONG,
    MONTH_THEMES,
    WHITE,
    YEAR,
)
from page_registry import DaySpread, PageRegistry

# Exact 2-day spread geometry (all grid coordinates snapped to exact integer multiples of GRID_STEP = 14.5pt)
GUTTER = 14.0
HALF_W = (CONTENT_W - GUTTER) / 2.0  # 388.0 pt per day half
GRID_COLS = 26
GRID_W = GRID_COLS * GRID_STEP        # 377.0 pt
GRID_PAD_X = (HALF_W - GRID_W) / 2.0  # 5.5 pt exact symmetric left/right margin

TASK_ROWS = 16                        # 16 * 14.5 = 232.0 pt (with Fitness strip -> 60% of body)
JOURNAL_ROWS = 11                     # 11 * 14.5 = 159.5 pt (~40% of body)


def _draw_exact_dot_lattice(c: Canvas, x: float, y_bot: float, cols: int, rows: int, step: float) -> None:
    """Draw dots centered cleanly at every exact lattice cell intersection."""
    c.saveState()
    c.setStrokeColor(DOT_COLOR)
    c.setLineCap(1)
    c.setLineWidth(1.35)
    c.setDash([0.05, step - 0.05])
    x0 = x + step * 0.5
    x1 = x + (cols - 0.5) * step + 0.1
    p = c.beginPath()
    for r in range(rows):
        cy = y_bot + (r + 0.5) * step
        p.moveTo(x0, cy)
        p.lineTo(x1, cy)
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def _draw_single_day_column(c: Canvas, reg: PageRegistry, d: datetime.date, x0: float) -> None:
    """Render one complete day inside [x0 .. x0 + HALF_W, CONTENT_BOTTOM .. CONTENT_TOP]."""
    theme = MONTH_THEMES[d.month]
    winfo = reg.week_for_date(d)
    doy = d.timetuple().tm_yday

    # --- 1. Clean Minimalist Day Header (y = 517 .. 548, zero seasonal subtext!) ---
    hdr_bot = 518.0
    c.setFillColor(theme.primary)
    c.setFont(FONT_SERIF_BOLD, 21.0)
    c.drawString(x0 + 2.0, hdr_bot + 7.5, f"{d.day:02d}")

    c.setFillColor(INK)
    c.setFont(FONT_SERIF_BOLD, 13.0)
    c.drawString(x0 + 34.0, hdr_bot + 15.2, theme.name)

    # Crisp pastel weekday pill
    wd_str = d.strftime("%A").upper()
    c.setFillColor(theme.soft)
    c.roundRect(x0 + 34.0, hdr_bot + 1.0, 56.0, 10.5, 2.5, fill=1, stroke=0)
    c.setFillColor(theme.primary)
    c.setFont(FONT_SANS_BOLD, 6.0)
    c.drawCentredString(x0 + 62.0, hdr_bot + 4.0, wd_str)

    # Clickable week pill right next to weekday
    wk_x = x0 + 95.0
    c.setFillColor(theme.pale)
    c.setStrokeColor(theme.soft)
    c.setLineWidth(0.5)
    c.roundRect(wk_x, hdr_bot + 1.0, 34.0, 10.5, 2.5, fill=1, stroke=1)
    c.setFillColor(theme.primary)
    c.setFont(FONT_SANS_SEMI, 5.8)
    c.drawCentredString(wk_x + 17.0, hdr_bot + 4.0, winfo.label)
    add_link(c, (wk_x - 1, hdr_bot, wk_x + 35.0, hdr_bot + 13.0), reg, f"week:{winfo.index:02d}")

    # Subtle seasonal botanical accent on far right of day header
    draw_doodle(c, theme.art_filename, x0 + HALF_W - 68.0, hdr_bot + 1.0, 66.0, 27.0, align_x="right", align_y="center")

    # Delicate pastel divider rule
    c.setStrokeColor(theme.primary)
    c.setLineWidth(0.8)
    c.line(x0, hdr_bot - 2.0, x0 + 44.0, hdr_bot - 2.0)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.5)
    c.line(x0 + 44.0, hdr_bot - 2.0, x0 + HALF_W, hdr_bot - 2.0)

    # --- 2. Compact Two-Row Fitness & Health Strip (y = 478 .. 512, 34 pt) ---
    fit_y = 478.0
    fit_h = 34.0
    c.setFillColor(theme.pale)
    c.setStrokeColor(theme.soft)
    c.setLineWidth(0.6)
    c.roundRect(x0, fit_y, HALF_W, fit_h, 4.0, fill=1, stroke=1)

    # Row 1: Fitness workout checkbox + generous writable line
    draw_checkbox(c, x0 + 7.5, fit_y + 20.5, 7.6, HEALTH_PRIMARY)
    c.setFillColor(HEALTH_PRIMARY)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawString(x0 + 19.0, fit_y + 22.0, "FITNESS:")
    c.setStrokeColor(LINE_STRONG)
    c.setLineWidth(0.45)
    c.line(x0 + 56.0, fit_y + 20.0, x0 + HALF_W - 10.0, fit_y + 20.0)

    # Subtle mid separator inside strip
    c.setStrokeColor(theme.soft)
    c.setLineWidth(0.4)
    c.line(x0 + 6.0, fit_y + 16.5, x0 + HALF_W - 6.0, fit_y + 16.5)

    # Row 2: Nutrition + Water (6 bubbles) + Sleep + Energy
    draw_checkbox(c, x0 + 7.5, fit_y + 4.5, 7.2, theme.primary)
    c.setFillColor(INK_SOFT)
    c.setFont(FONT_SANS_SEMI, 6.2)
    c.drawString(x0 + 18.0, fit_y + 6.0, "NUTRITION")

    c.drawString(x0 + 74.0, fit_y + 6.0, "WATER:")
    for wi in range(6):
        c.setStrokeColor(theme.primary)
        c.setLineWidth(0.5)
        c.circle(x0 + 109.0 + wi * 9.0, fit_y + 8.0, 2.8, fill=0, stroke=1)

    c.setFillColor(INK_SOFT)
    c.drawString(x0 + 174.0, fit_y + 6.0, "SLEEP: _____h")
    c.drawString(x0 + 252.0, fit_y + 6.0, "ENERGY:")
    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_MED, 6.2)
    c.drawString(x0 + 290.0, fit_y + 6.0, "1  2  3  4  5")

    # --- 3. TOP 60%: TASKS (Exact Integer Grid-Snapped 26×16 Square Grid!) ---
    # Exact grid rect: 26 cols * 14.5 = 377.0 wide, 16 rows * 14.5 = 232.0 tall
    tasks_hdr_h = 16.0
    tasks_grid_h = TASK_ROWS * GRID_STEP  # 232.0
    tasks_card_h = tasks_hdr_h + tasks_grid_h + 6.0  # 254.0
    tasks_y = fit_y - 6.0 - tasks_card_h             # 218.0

    c.setFillColor(CARD_BG)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.6)
    c.roundRect(x0, tasks_y, HALF_W, tasks_card_h, 4.5, fill=1, stroke=1)

    # Rounded pale header band
    th_y = tasks_y + tasks_card_h - tasks_hdr_h
    c.setFillColor(theme.pale)
    c.roundRect(x0 + 0.5, th_y, HALF_W - 1.0, tasks_hdr_h - 0.5, 4.0, fill=1, stroke=0)
    c.rect(x0 + 0.5, th_y, HALF_W - 1.0, 5.0, fill=1, stroke=0)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.45)
    c.line(x0, th_y, x0 + HALF_W, th_y)

    c.setFillColor(theme.primary)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawString(x0 + 9.0, th_y + 5.0, "TASKS")

    # Exact grid placement (zero partial cells!)
    gx = x0 + GRID_PAD_X
    gy = tasks_y + 3.0
    g_top = gy + tasks_grid_h
    draw_square_grid(c, gx, gy, GRID_W, tasks_grid_h, step=GRID_STEP, border=True, border_color=LINE_LIGHT)

    # Rows 0, 1, 2: Priority numbers 1, 2, 3 centered DEAD-ON in cell (col=0, row=r)
    col0_cx = gx + GRID_STEP * 0.5
    for r in range(3):
        cell_cy = g_top - (r + 0.5) * GRID_STEP
        c.setFillColor(theme.soft)
        c.circle(col0_cx, cell_cy, 4.7, fill=1, stroke=0)
        c.setFillColor(theme.primary)
        c.setFont(FONT_SANS_BOLD, 6.2)
        c.drawCentredString(col0_cx, cell_cy - 2.2, str(r + 1))

    # Crisp pastel rule ON exact grid line separating Top 3 from task checklist
    sep_y = g_top - 3 * GRID_STEP
    c.setStrokeColor(theme.soft)
    c.setLineWidth(0.9)
    c.line(gx, sep_y, gx + GRID_W, sep_y)

    # Rows 3..15: Checkboxes centered DEAD-ON in cell (col=0, row=r)
    cb_size = 7.4
    for r in range(3, TASK_ROWS):
        cell_cy = g_top - (r + 0.5) * GRID_STEP
        draw_checkbox(c, col0_cx - cb_size / 2.0, cell_cy - cb_size / 2.0, cb_size, LINE_STRONG)

    # --- 4. BOTTOM 40%: JOURNAL (Exact Integer 26×11 Dot-Grid Lattice!) ---
    j_y = CONTENT_BOTTOM
    j_h = tasks_y - 7.0 - j_y  # 181.0 pt
    j_hdr_h = 16.0

    c.setFillColor(CARD_BG)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.6)
    c.roundRect(x0, j_y, HALF_W, j_h, 4.5, fill=1, stroke=1)

    # Soft pastel left accent ribbon
    c.setFillColor(theme.soft)
    c.roundRect(x0, j_y, 3.4, j_h, 2.0, fill=1, stroke=0)

    # Clean header bar — JUST "JOURNAL", zero subtext clutter!
    jh_y = j_y + j_h - j_hdr_h
    c.setFillColor(theme.pale)
    c.roundRect(x0 + 3.0, jh_y, HALF_W - 3.5, j_hdr_h - 0.5, 4.0, fill=1, stroke=0)
    c.rect(x0 + 3.0, jh_y, HALF_W - 3.5, 5.0, fill=1, stroke=0)
    c.rect(x0 + 3.0, jh_y, 5.0, j_hdr_h - 0.5, fill=1, stroke=0)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.45)
    c.line(x0 + 3.4, jh_y, x0 + HALF_W, jh_y)

    c.setFillColor(theme.primary)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawString(x0 + 10.0, jh_y + 5.0, "JOURNAL")

    # Exact dot lattice aligned with top grid x-coordinates (26 cols x 11 rows)
    dot_bot = j_y + (jh_y - j_y - JOURNAL_ROWS * GRID_STEP) / 2.0
    _draw_exact_dot_lattice(c, gx, dot_bot, GRID_COLS, JOURNAL_ROWS, GRID_STEP)

    # Rotating joyful whimsical doodle tucked gently in the bottom-right corner (unique across 24 days!)
    doodle_name = ALL_DAILY_DOODLES[(doy - 1) % len(ALL_DAILY_DOODLES)]
    wm_name = doodle_name.replace(".png", "_wm.png")
    draw_doodle(c, wm_name, x0 + HALF_W - 58.0, j_y + 4.0, 52.0, 42.0, align_x="right", align_y="bottom")


def _draw_year_end_right_half(c: Canvas, reg: PageRegistry, x0: float) -> None:
    """Joyful right half paired with Dec 31: 2027 → 2028 Celebration & Free Notes."""
    theme = MONTH_THEMES[12]
    hdr_bot = 518.0
    c.setFillColor(theme.primary)
    c.setFont(FONT_SERIF_BOLD, 16.0)
    c.drawString(x0 + 2.0, hdr_bot + 10.0, f"{YEAR} – {YEAR + 1}")
    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_SEMI, 7.5)
    c.drawString(x0 + 110.0, hdr_bot + 12.0, "YEAR-END CELEBRATION & NOTES")
    c.setStrokeColor(theme.primary)
    c.setLineWidth(0.8)
    c.line(x0, hdr_bot - 2.0, x0 + 60.0, hdr_bot - 2.0)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.5)
    c.line(x0 + 60.0, hdr_bot - 2.0, x0 + HALF_W, hdr_bot - 2.0)

    card_h = hdr_bot - 8.0 - CONTENT_BOTTOM
    c.setFillColor(CARD_BG)
    c.setStrokeColor(LINE_LIGHT)
    c.roundRect(x0, CONTENT_BOTTOM, HALF_W, card_h, 4.5, fill=1, stroke=1)
    gx = x0 + GRID_PAD_X
    _draw_exact_dot_lattice(c, gx, CONTENT_BOTTOM + 8.0, GRID_COLS, 32, GRID_STEP)
    draw_doodle(c, "doodle_celebrate.png", x0 + HALF_W - 120.0, CONTENT_BOTTOM + 12.0, 110.0, 96.0, align_x="right", align_y="bottom")


def draw_day_spread(c: Canvas, reg: PageRegistry, sp: DaySpread) -> None:
    """Render a 2-day landscape spread (left day + gentle spine fold + right day)."""
    left_d = sp.left_date
    right_d = sp.right_date
    theme = MONTH_THEMES[left_d.month]
    winfo = reg.week_for_date(left_d)

    prev_k = f"day_spread:{sp.index-1:03d}" if sp.index > 1 else None
    next_k = f"day_spread:{sp.index+1:03d}" if sp.index < len(reg.day_spreads) else None

    begin_page(c, reg, sp.key)
    draw_chrome(
        c,
        reg,
        active_top=None,
        active_month=left_d.month,
        accent=theme.primary,
        accent_soft=theme.soft,
        context_pills=[
            ("< Prev", prev_k, False),
            (theme.abbr, f"month:{left_d.month:02d}", False),
            (f"{winfo.label} Review", f"week:{winfo.index:02d}", False),
            ("Next >", next_k, False),
        ],
    )

    # Left Day
    _draw_single_day_column(c, reg, left_d, CONTENT_LEFT)

    # Gentle minimalist center fold line (open-book feel)
    mid_x = CONTENT_LEFT + HALF_W + GUTTER / 2.0
    c.saveState()
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.6)
    c.setDash([2.0, 3.0])
    c.line(mid_x, CONTENT_BOTTOM + 6.0, mid_x, CONTENT_TOP - 4.0)
    c.restoreState()

    # Right Day (or Dec 31 Year-End Wrap-Up)
    right_x0 = CONTENT_LEFT + HALF_W + GUTTER
    if right_d is not None:
        _draw_single_day_column(c, reg, right_d, right_x0)
    else:
        _draw_year_end_right_half(c, reg, right_x0)

    c.showPage()
