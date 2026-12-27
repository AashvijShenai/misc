"""Journal Vault (10p), Bottom Secret Bar Plain Canvases (14 x 3 = 42p), and Lean Template Closet (6p)."""

import textwrap

from reportlab.lib.colors import HexColor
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
    FONT_SANS_ITALIC,
    FONT_SANS_MED,
    FONT_SANS_SEMI,
    FONT_SERIF_BOLD,
    GRID_STEP,
    HEALTH_PRIMARY,
    INK,
    INK_FAINT,
    INK_MUTED,
    INK_SOFT,
    JOURNAL_PRIMARY,
    JOURNAL_SOFT,
    LINE_LIGHT,
    LINE_STRONG,
    MONTH_THEMES,
    NEUTRAL_PRIMARY,
    NEUTRAL_SOFT,
    NUM_JOURNAL_LONG,
    PAGES_PER_SECRET,
    PAPER,
    PROJECTS_PRIMARY,
    SECRET_TAB_COLORS,
    WHITE,
    YEAR,
)
from page_registry import PageRegistry

JOURNAL_PALE = MONTH_THEMES[2].pale


# =============================================================================
# 1. JOURNAL VAULT (10 pages)
# =============================================================================

def draw_journal_hub(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "journal")
    draw_chrome(
        c,
        reg,
        active_top="journal",
        accent=JOURNAL_PRIMARY,
        accent_soft=JOURNAL_SOFT,
        context_pills=[
            ("Highlights", "journal", True),
            ("Lessons", "journal_lessons", False),
            ("Long-Form #01", "journal_long:01", False),
        ],
    )
    y_top = draw_page_header(
        c,
        f"Journal Vault & Monthly Highlights · {YEAR}",
        "",
        JOURNAL_PRIMARY,
        art_filename="doodle_journal.png",
    )

    # Bottom strip: 8 Long-Form Journal jumps
    lf_h = 54.0
    lf_y = CONTENT_BOTTOM
    grid_y = lf_y + lf_h + 10.0
    grid_h = y_top - grid_y

    # 4 x 3 Monthly Highlights cards
    cols, rows = 4, 3
    gx, gy = 9.0, 9.0
    cw = (CONTENT_W - 3 * gx) / cols
    ch = (grid_h - 2 * gy) / rows
    for m in range(1, 13):
        theme = MONTH_THEMES[m]
        r = (m - 1) // cols
        col = (m - 1) % cols
        x = CONTENT_LEFT + col * (cw + gx)
        y = y_top - (r + 1) * ch - r * gy
        b = draw_section_card(c, x, y, cw, ch, f"{theme.name.upper()} HIGHLIGHT", theme.primary, theme.pale)
        # Month link pill in header
        add_link(c, (x, y + ch - 19.0, x + cw, y + ch), reg, f"month:{m:02d}")
        draw_dot_grid(c, x + 5, y + 5, cw - 10, b - y - 9)

    # Bottom Long-Form Vault bar
    bl = draw_section_card(c, CONTENT_LEFT, lf_y, CONTENT_W, lf_h, "LONG-FORM JOURNAL ENTRIES", JOURNAL_PRIMARY, JOURNAL_PALE)
    pw = (CONTENT_W - 18.0 - (NUM_JOURNAL_LONG - 1) * 6.0) / NUM_JOURNAL_LONG
    for j in range(1, NUM_JOURNAL_LONG + 1):
        px = CONTENT_LEFT + 9.0 + (j - 1) * (pw + 6.0)
        py = lf_y + 7.0
        c.setFillColor(JOURNAL_PALE)
        c.setStrokeColor(JOURNAL_SOFT)
        c.roundRect(px, py, pw, 21.0, 3.5, fill=1, stroke=1)
        c.setFillColor(JOURNAL_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 7.0)
        c.drawCentredString(px + pw / 2.0, py + 7.5, f"ENTRY #{j:02d}")
        add_link(c, (px, py - 1, px + pw, py + 22.0), reg, f"journal_long:{j:02d}")

    c.showPage()


def draw_journal_lessons(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "journal_lessons")
    draw_chrome(
        c,
        reg,
        active_top="journal",
        accent=JOURNAL_PRIMARY,
        accent_soft=JOURNAL_SOFT,
        context_pills=[
            ("Highlights", "journal", False),
            ("Lessons", "journal_lessons", True),
            ("Long-Form #01", "journal_long:01", False),
        ],
    )
    y_top = draw_page_header(
        c,
        f"Lessons, Books & Turning Points · {YEAR}",
        "",
        JOURNAL_PRIMARY,
        art_filename="doodle_reading.png",
    )

    quads = [
        ("LESSONS & MENTAL MODELS LEARNED", MONTH_THEMES[2]),
        ("BOOKS, ARTICLES & MEDIA THAT STAYED WITH ME", MONTH_THEMES[5]),
        ("FAVORITE QUOTES & IDEAS", MONTH_THEMES[11]),
        ("PEOPLE, CONVERSATIONS & GRATITUDE", MONTH_THEMES[4]),
    ]
    gx, gy = 10.0, 10.0
    cw = (CONTENT_W - gx) / 2.0
    ch = (y_top - CONTENT_BOTTOM - gy) / 2.0
    for i, (title, theme) in enumerate(quads):
        r = i // 2
        col = i % 2
        x = CONTENT_LEFT + col * (cw + gx)
        y = y_top - (r + 1) * ch - r * gy
        b = draw_section_card(c, x, y, cw, ch, title, theme.primary, theme.pale)
        draw_dot_grid(c, x + 6, y + 6, cw - 12, b - y - 10)
    c.showPage()


def draw_journal_long(c: Canvas, reg: PageRegistry, j: int) -> None:
    prev_k = f"journal_long:{j-1:02d}" if j > 1 else None
    next_k = f"journal_long:{j+1:02d}" if j < NUM_JOURNAL_LONG else None
    begin_page(c, reg, f"journal_long:{j:02d}")
    draw_chrome(
        c,
        reg,
        active_top="journal",
        accent=JOURNAL_PRIMARY,
        accent_soft=JOURNAL_SOFT,
        context_pills=[
            ("← Vault", "journal", False),
            ("< Prev", prev_k, False),
            (f"Entry #{j:02d}", f"journal_long:{j:02d}", True),
            ("Next >", next_k, False),
        ],
    )

    # Minimal editorial title line + full open 5mm dot-grid canvas
    hdr_y = CONTENT_TOP - 22.0
    c.setFillColor(JOURNAL_PRIMARY)
    c.setFont(FONT_SERIF_BOLD, 14.0)
    c.drawString(CONTENT_LEFT, hdr_y + 4.0, f"Journal Entry #{j:02d}")
    c.setFillColor(INK_FAINT)
    c.setFont(FONT_SANS_MED, 7.6)
    c.drawString(CONTENT_LEFT + 122.0, hdr_y + 5.5, "TITLE: ___________________________________________________________     DATE: ___________________")
    c.setStrokeColor(JOURNAL_SOFT)
    c.setLineWidth(0.75)
    c.line(CONTENT_LEFT, hdr_y - 4.0, CONTENT_RIGHT, hdr_y - 4.0)

    draw_dot_grid(c, CONTENT_LEFT, CONTENT_BOTTOM, CONTENT_W, hdr_y - 8.0 - CONTENT_BOTTOM, step=GRID_STEP)
    long_doodles = ["doodle_journal_wm.png", "doodle_coffee_wm.png", "doodle_reading_wm.png", "doodle_music_wm.png", "doodle_sleeping_wm.png", "doodle_umbrella_wm.png", "doodle_gardening_wm.png", "doodle_celebrate_wm.png"]
    draw_doodle(c, long_doodles[(j - 1) % len(long_doodles)], CONTENT_RIGHT - 72.0, CONTENT_BOTTOM + 6.0, 64.0, 52.0, align_x="right", align_y="bottom")
    c.showPage()


# =============================================================================
# 2. BOTTOM SECRET BAR — PLAIN CANVASES (14 sections x 3 completely plain pages)
# =============================================================================

def draw_secret_plain(c: Canvas, reg: PageRegistry, sec: int, page: int) -> None:
    fill_hex, text_hex = SECRET_TAB_COLORS[(sec - 1) % len(SECRET_TAB_COLORS)]
    accent = HexColor(text_hex)
    soft = HexColor(fill_hex)

    begin_page(c, reg, f"secret:{sec:02d}:p{page}")
    pills = [(f"P{p}", f"secret:{sec:02d}:p{p}", p == page) for p in range(1, PAGES_PER_SECRET + 1)]
    pills.insert(0, ("Secret Dir", "index", False))
    draw_chrome(
        c,
        reg,
        active_top=None,
        active_secret=sec,
        accent=accent,
        accent_soft=soft,
        context_pills=pills,
    )

    # Whisper-quiet micro header ONLY — rest of the entire canvas is 100% pure plain paper!
    c.setFillColor(soft)
    c.roundRect(CONTENT_LEFT, CONTENT_TOP - 15.0, 56.0, 14.0, 3.0, fill=1, stroke=0)
    c.setFillColor(accent)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawCentredString(CONTENT_LEFT + 28.0, CONTENT_TOP - 10.6, f"SECRET {sec:02d}")

    c.setFillColor(INK_FAINT)
    c.setFont(FONT_SANS, 6.8)
    c.drawString(CONTENT_LEFT + 64.0, CONTENT_TOP - 10.5, f"Page {page}/{PAGES_PER_SECRET}")

    # Subtle faint writable topic line (unobtrusive, leaves 97% of page completely plain!)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.4)
    c.line(CONTENT_LEFT + 106.0, CONTENT_TOP - 12.0, CONTENT_LEFT + 340.0, CONTENT_TOP - 12.0)

    c.showPage()


# =============================================================================
# 3. LEAN TEMPLATE CLOSET (6 Copy-Paste Master Pages for Notability)
# =============================================================================

def _tpl_pills(active: str):
    return [
        ("Index", "templates", active == "index"),
        ("Grid", "tpl:grid", active == "grid"),
        ("Dots", "tpl:dots", active == "dots"),
        ("2-Day Daily", "tpl:daily_blank", active == "daily"),
        ("Project", "tpl:project_blank", active == "project"),
        ("Checklist", "tpl:checklist", active == "checklist"),
    ]


def draw_templates_index(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "templates")
    draw_chrome(c, reg, active_top="templates", accent=NEUTRAL_PRIMARY, accent_soft=NEUTRAL_SOFT, context_pills=_tpl_pills("index"))
    y_top = draw_page_header(
        c,
        "Template Closet · Copy & Paste Masters",
        "",
        NEUTRAL_PRIMARY,
        art_filename="doodle_music.png",
    )

    items = [
        ("Square Grid Master", "Full crisp square grid for sketching & notes", "tpl:grid", MONTH_THEMES[1]),
        ("Dot Grid Master", "Serene open dot-grid journaling & notes sheet", "tpl:dots", MONTH_THEMES[2]),
        ("2-Day 60/40 Daily Blank", "Undated two-day landscape spread (Tasks + Journal)", "tpl:daily_blank", MONTH_THEMES[3]),
        ("Extra Project Sheet", "Universal project header + 20-segment progress bar", "tpl:project_blank", MONTH_THEMES[9]),
        ("Master Checklist & Tracker", "Two-column tickable checklists with status boxes", "tpl:checklist", MONTH_THEMES[7]),
        ("Plain Open Canvas (Secret Bar)", "Any of your 14×3 bottom Secret Bar pages are plain", "secret:01:p1", MONTH_THEMES[11]),
    ]

    cols, rows = 3, 2
    gx, gy = 10.0, 10.0
    cw = (CONTENT_W - 2 * gx) / cols
    ch = (y_top - CONTENT_BOTTOM - gy) / rows
    for i, (title, desc, key, theme) in enumerate(items):
        r = i // cols
        col = i % cols
        x = CONTENT_LEFT + col * (cw + gx)
        y = y_top - (r + 1) * ch - r * gy
        b = draw_section_card(c, x, y, cw, ch, title.upper(), theme.primary, theme.pale)
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS, 7.4)
        wrapped = textwrap.wrap(desc, width=42)
        for wi, wline in enumerate(wrapped[:2]):
            c.drawString(x + 10, b - 18.0 - wi * 11.0, wline)

        # Mini visual schematic preview inside each tile
        px, py, pw, ph = x + 12, y + 32, cw - 24, b - 42 - (y + 32)
        c.setFillColor(PAPER)
        c.setStrokeColor(LINE_LIGHT)
        c.roundRect(px, py, pw, ph, 3.0, fill=1, stroke=1)
        if key == "tpl:grid":
            draw_square_grid(c, px + 3, py + 3, pw - 6, ph - 6, step=12.0)
        elif key == "tpl:dots":
            draw_dot_grid(c, px + 3, py + 3, pw - 6, ph - 6, step=12.0)
        elif key == "tpl:daily_blank":
            split = py + ph * 0.40
            draw_square_grid(c, px + 3, split + 2, pw - 6, py + ph - split - 5, step=11.0)
            draw_dot_grid(c, px + 3, py + 3, pw - 6, split - py - 5, step=11.0)
        elif key == "tpl:project_blank":
            draw_progress_bar(c, px + 8, py + ph - 18, pw - 16, 8.0, segments=10, accent=theme.primary, soft=theme.soft)
            draw_square_grid(c, px + 3, py + 3, pw - 6, ph - 26, step=12.0)
        elif key == "tpl:checklist":
            draw_lined_area(c, px + 8, py + 6, pw - 16, ph - 12, step=14.0, checkboxes=True)

        c.setFillColor(theme.primary)
        c.setFont(FONT_SANS_BOLD, 7.2)
        c.drawRightString(x + cw - 12, y + 11.0, "OPEN MASTER →")
        add_link(c, (x, y, x + cw, y + ch), reg, key)

    c.showPage()


def draw_tpl_grid(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "tpl:grid")
    draw_chrome(c, reg, active_top="templates", accent=NEUTRAL_PRIMARY, accent_soft=NEUTRAL_SOFT, context_pills=_tpl_pills("grid"))
    c.setFillColor(INK_FAINT)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawString(CONTENT_LEFT, CONTENT_TOP - 10.0, "TITLE: ______________________________________________________")
    draw_square_grid(c, CONTENT_LEFT, CONTENT_BOTTOM, CONTENT_W, CONTENT_TOP - 18.0 - CONTENT_BOTTOM, step=GRID_STEP, border=True)
    c.showPage()


def draw_tpl_dots(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "tpl:dots")
    draw_chrome(c, reg, active_top="templates", accent=NEUTRAL_PRIMARY, accent_soft=NEUTRAL_SOFT, context_pills=_tpl_pills("dots"))
    c.setFillColor(INK_FAINT)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawString(CONTENT_LEFT, CONTENT_TOP - 10.0, "TITLE: ______________________________________________________")
    draw_dot_grid(c, CONTENT_LEFT, CONTENT_BOTTOM, CONTENT_W, CONTENT_TOP - 18.0 - CONTENT_BOTTOM, step=GRID_STEP)
    c.showPage()


def draw_tpl_daily_blank(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "tpl:daily_blank")
    draw_chrome(c, reg, active_top="templates", accent=NEUTRAL_PRIMARY, accent_soft=NEUTRAL_SOFT, context_pills=_tpl_pills("daily"))
    gutter = 14.0
    half_w = (CONTENT_W - gutter) / 2.0
    for idx in range(2):
        x0 = CONTENT_LEFT + idx * (half_w + gutter)
        c.setFillColor(INK)
        c.setFont(FONT_SERIF_BOLD, 13.0)
        c.drawString(x0 + 2.0, 526.0, "DATE: _______________________")
        fit_y = 482.0
        c.setFillColor(NEUTRAL_SOFT)
        c.roundRect(x0, fit_y, half_w, 30.0, 4.0, fill=1, stroke=0)
        draw_checkbox(c, x0 + 8, fit_y + 18, 7.2, HEALTH_PRIMARY)
        c.setFillColor(HEALTH_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 6.6)
        c.drawString(x0 + 19, fit_y + 19.5, "FITNESS: ______________________________________")
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_SEMI, 6.0)
        c.drawString(x0 + 8, fit_y + 5.0, "[ ] NUTRITION    WATER: ○○○○○○    SLEEP: ____h    ENERGY: 1–5")
        b1 = draw_section_card(c, x0, 220.0, half_w, 256.0, "TASKS", NEUTRAL_PRIMARY, NEUTRAL_SOFT)
        gx = x0 + (half_w - 26 * GRID_STEP) / 2.0
        draw_square_grid(c, gx, 224.0, 26 * GRID_STEP, 16 * GRID_STEP, step=GRID_STEP, border=True)
        b2 = draw_section_card(c, x0, CONTENT_BOTTOM, half_w, 183.0, "JOURNAL", NEUTRAL_PRIMARY, NEUTRAL_SOFT)
        draw_dot_grid(c, gx, CONTENT_BOTTOM + 4.0, 26 * GRID_STEP, b2 - CONTENT_BOTTOM - 8.0, step=GRID_STEP)
    c.showPage()


def draw_tpl_project_blank(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "tpl:project_blank")
    draw_chrome(c, reg, active_top="templates", accent=PROJECTS_PRIMARY, accent_soft=NEUTRAL_SOFT, context_pills=_tpl_pills("project"))
    by = CONTENT_TOP - 52.0
    c.setFillColor(CARD_BG)
    c.setStrokeColor(LINE_LIGHT)
    c.roundRect(CONTENT_LEFT, by, CONTENT_W, 52.0, 5.0, fill=1, stroke=1)
    c.setFillColor(INK_FAINT)
    c.setFont(FONT_SANS_BOLD, 6.4)
    c.drawString(CONTENT_LEFT + 12, by + 38.0, "EXTRA PROJECT WORKSPACE · TITLE & CATEGORY")
    c.setStrokeColor(LINE_LIGHT)
    c.line(CONTENT_LEFT + 12, by + 16.0, CONTENT_LEFT + 430.0, by + 16.0)
    c.drawString(CONTENT_LEFT + 450.0, by + 38.0, "PROGRESS (20 × 5%)")
    draw_progress_bar(c, CONTENT_LEFT + 450.0, by + 16.0, CONTENT_RIGHT - (CONTENT_LEFT + 450.0) - 12.0, 14.0, segments=20, accent=PROJECTS_PRIMARY, soft=NEUTRAL_SOFT, show_ticks=True)

    rem = by - 8.0 - CONTENT_BOTTOM
    gh = rem * 0.58
    dh = rem - gh - 8.0
    b1 = draw_section_card(c, CONTENT_LEFT, by - 8.0 - gh, CONTENT_W, gh, "PLANNING, SKETCHES & CHECKLIST", PROJECTS_PRIMARY, NEUTRAL_SOFT)
    draw_square_grid(c, CONTENT_LEFT + 4, by - 8.0 - gh + 4, CONTENT_W - 8, b1 - (by - 8.0 - gh) - 8, step=GRID_STEP)
    b2 = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, CONTENT_W, dh, "NOTES & LOG", PROJECTS_PRIMARY, NEUTRAL_SOFT)
    draw_dot_grid(c, CONTENT_LEFT + 4, CONTENT_BOTTOM + 4, CONTENT_W - 8, b2 - CONTENT_BOTTOM - 8, step=GRID_STEP)
    c.showPage()


def draw_tpl_checklist(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "tpl:checklist")
    draw_chrome(c, reg, active_top="templates", accent=NEUTRAL_PRIMARY, accent_soft=NEUTRAL_SOFT, context_pills=_tpl_pills("checklist"))
    y_top = draw_page_header(c, "Master Checklist & Tracker", "Two-column tickable list for errands, builds, or custom tracking", NEUTRAL_PRIMARY)
    w2 = (CONTENT_W - 10.0) / 2.0
    ch = y_top - CONTENT_BOTTOM
    b1 = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, w2, ch, "LIST A: ____________________________________", NEUTRAL_PRIMARY, NEUTRAL_SOFT)
    draw_lined_area(c, CONTENT_LEFT + 10, CONTENT_BOTTOM + 8, w2 - 20, b1 - CONTENT_BOTTOM - 14, step=18.5, checkboxes=True)
    b2 = draw_section_card(c, CONTENT_LEFT + w2 + 10.0, CONTENT_BOTTOM, w2, ch, "LIST B: ____________________________________", NEUTRAL_PRIMARY, NEUTRAL_SOFT)
    draw_lined_area(c, CONTENT_LEFT + w2 + 20.0, CONTENT_BOTTOM + 8, w2 - 20, b2 - CONTENT_BOTTOM - 14, step=18.5, checkboxes=True)
    c.showPage()
