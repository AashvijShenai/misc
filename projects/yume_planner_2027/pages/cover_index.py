"""Cover, Master Index, and Quick Guide & Pastel Palette pages for shvij planner v1.0."""

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from chrome import (
    add_link,
    begin_page,
    draw_chrome,
    draw_doodle,
    draw_page_header,
    draw_section_card,
    get_image,
)
from config import (
    APP_FULL_TITLE,
    APP_NAME,
    APP_VERSION,
    CARD_BG,
    CARD_TINT,
    CONTENT_BOTTOM,
    CONTENT_LEFT,
    CONTENT_RIGHT,
    CONTENT_W,
    FONT_SANS,
    FONT_SANS_BOLD,
    FONT_SANS_MED,
    FONT_SANS_SEMI,
    FONT_SERIF,
    FONT_SERIF_BOLD,
    HEALTH_PRIMARY,
    HEALTH_SOFT,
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
    NUM_SECRET_SECTIONS,
    NUM_TRIPS,
    PAGE_H,
    PAGE_W,
    PAPER,
    PAPER_HEX,
    PROJECT_CATEGORIES,
    PROJECTS_PRIMARY,
    PROJECTS_SOFT,
    SECRET_TAB_COLORS,
    TRIPS_PRIMARY,
    TRIPS_SOFT,
    WHITE,
    YEAR,
)
from page_registry import PageRegistry


def draw_cover(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "cover")

    # Soft pastel book-binding left spine strip
    spine_w = 54.0
    c.setFillColor(HexColor("#EFECE4"))
    c.rect(0, 0, spine_w, PAGE_H, fill=1, stroke=0)
    c.setStrokeColor(HexColor("#E1DDD2"))
    c.setLineWidth(1.0)
    c.line(spine_w, 0, spine_w, PAGE_H)

    # Spine typography
    c.saveState()
    c.translate(31.0, 74.0)
    c.rotate(90)
    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_MED, 8.5)
    c.drawString(0, 0, f"SHVIJ PLANNER  ·  {YEAR}  ·  {APP_VERSION}")
    c.restoreState()

    # Serene watercolor landscape in lower-left
    img = get_image("cover_art.png")
    if img is not None:
        iw, ih = img.getSize()
        draw_w = PAGE_W - spine_w
        draw_h = draw_w * (ih / iw)
        if draw_h > PAGE_H:
            draw_h = PAGE_H
            draw_w = draw_h * (iw / ih)
        c.drawImage(img, spine_w, 0, width=draw_w, height=draw_h, mask="auto", preserveAspectRatio=True)

    # Joyful whimsical companion doodle perched cheerfully in the lower-right
    draw_doodle(c, "doodle_celebrate.png", PAGE_W - 195.0, 32.0, 145.0, 125.0, align_x="right", align_y="bottom")

    # Editorial Title Block in the clean upper-right
    rx = PAGE_W - 64.0
    # Soft pastel v1.0 pill
    v_w = 48.0
    c.setFillColor(MONTH_THEMES[3].soft)
    c.roundRect(rx - v_w, PAGE_H - 96.0, v_w, 16.0, 4.0, fill=1, stroke=0)
    c.setFillColor(MONTH_THEMES[3].primary)
    c.setFont(FONT_SANS_BOLD, 8.0)
    c.drawCentredString(rx - v_w / 2.0, PAGE_H - 90.8, APP_VERSION)

    c.setFillColor(INK)
    c.setFont(FONT_SERIF_BOLD, 44.0)
    c.drawRightString(rx, PAGE_H - 144.0, APP_NAME)

    c.setFillColor(MONTH_THEMES[1].primary)
    c.setFont(FONT_SERIF, 62.0)
    c.drawRightString(rx, PAGE_H - 210.0, str(YEAR))

    # Minimalist rule & clean subtitle
    c.setStrokeColor(LINE_STRONG)
    c.setLineWidth(0.75)
    c.line(rx - 220.0, PAGE_H - 228.0, rx, PAGE_H - 228.0)

    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_MED, 9.2)
    c.drawRightString(rx, PAGE_H - 248.0, "Landscape  ·  Monday Start  ·  2-Day Spreads")
    c.setFont(FONT_SANS, 8.6)
    c.drawRightString(rx, PAGE_H - 265.0, "Planning  ·  Projects (70)  ·  Health & Labs  ·  Trips  ·  Journal")

    # Soft pastel "OPEN MASTER INDEX" pill button
    btn_w, btn_h = 156.0, 32.0
    bx, by = rx - btn_w, PAGE_H - 320.0
    c.setFillColor(MONTH_THEMES[1].primary)
    c.roundRect(bx, by, btn_w, btn_h, 6.0, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont(FONT_SANS_BOLD, 9.5)
    c.drawCentredString(bx + btn_w / 2.0, by + 11.8, "OPEN MASTER INDEX  →")
    add_link(c, (bx - 4, by - 4, bx + btn_w + 4, by + btn_h + 4), reg, "index")

    # Quick launch pills
    quick = [
        ("2027 Overview", "yearly"),
        ("Projects", "projects"),
        ("Health", "health"),
        ("Trips", "trips"),
    ]
    qx = rx
    for label, key in reversed(quick):
        tw = c.stringWidth(label, FONT_SANS_MED, 7.8) + 16.0
        qx -= tw
        c.setFillColor(CARD_BG)
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.6)
        c.roundRect(qx, by - 32.0, tw, 20.0, 4.0, fill=1, stroke=1)
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_MED, 7.8)
        c.drawCentredString(qx + tw / 2.0, by - 24.8, label)
        add_link(c, (qx - 1, by - 34.0, qx + tw + 1, by - 10.0), reg, key)
        qx -= 6.0

    add_link(c, (PAGE_W - 320.0, PAGE_H - 275.0, PAGE_W - 40.0, PAGE_H - 70.0), reg, "index")
    c.showPage()


def draw_index(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "index")
    draw_chrome(
        c,
        reg,
        active_top="index",
        accent=NEUTRAL_PRIMARY,
        accent_soft=NEUTRAL_SOFT,
        context_pills=[("Quick Guide & Hex", "guide", False)],
    )
    y_top = draw_page_header(
        c,
        f"{APP_FULL_TITLE} · {YEAR}",
        "",
        NEUTRAL_PRIMARY,
        art_filename="doodle_coffee.png",
    )

    secret_h = 104.0
    secret_y = CONTENT_BOTTOM
    cols_y = secret_y + secret_h + 10.0
    cols_h = y_top - cols_y

    gap = 12.0
    col_w = (CONTENT_W - 2 * gap) / 3.0
    c1x = CONTENT_LEFT
    c2x = c1x + col_w + gap
    c3x = c2x + col_w + gap

    # --- Column 1: Calendar & Planning ---
    b1 = draw_section_card(c, c1x, cols_y, col_w, cols_h, "CALENDAR & PLANNING", NEUTRAL_PRIMARY, NEUTRAL_SOFT)
    plan_links = [
        ("2027 Yearly Overview", "All 12 months & week jumps", "yearly"),
        ("Yearly Goals & 8 Breakouts", "Big targets & progress bars", "yearly_goals"),
        ("Year in Review & Balance Wheel", "Level 10 reflection", "year_review"),
    ]
    cy = b1 - 8.0
    for title, desc, key in plan_links:
        rh = 30.0
        ry = cy - rh
        c.setFillColor(PAPER)
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.5)
        c.roundRect(c1x + 8, ry, col_w - 16, rh, 4.0, fill=1, stroke=1)
        c.setFillColor(INK)
        c.setFont(FONT_SANS_BOLD, 8.2)
        c.drawString(c1x + 15, ry + 16.5, title)
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS, 6.8)
        c.drawString(c1x + 15, ry + 6.0, desc)
        c.setFillColor(NEUTRAL_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 8.0)
        c.drawRightString(c1x + col_w - 14, ry + 12.0, "→")
        add_link(c, (c1x + 8, ry, c1x + col_w - 8, ry + rh), reg, key)
        cy = ry - 5.0

    # 12 Pastel Month Tiles (clean month name only — no subtext!)
    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawString(c1x + 10, cy - 8.0, "MONTHS")
    grid_top = cy - 14.0
    grid_bot = cols_y + 38.0
    mgap = 5.0
    mtw = (col_w - 16 - 2 * mgap) / 3.0
    mth = (grid_top - grid_bot - 3 * mgap) / 4.0
    for m in range(1, 13):
        theme = MONTH_THEMES[m]
        row = (m - 1) // 3
        col = (m - 1) % 3
        mx = c1x + 8 + col * (mtw + mgap)
        my = grid_top - (row + 1) * mth - row * mgap
        c.setFillColor(theme.pale)
        c.setStrokeColor(theme.soft)
        c.setLineWidth(0.6)
        c.roundRect(mx, my, mtw, mth, 3.5, fill=1, stroke=1)
        c.setFillColor(theme.primary)
        c.roundRect(mx, my, 3.2, mth, 1.5, fill=1, stroke=0)
        c.setFont(FONT_SANS_BOLD, 8.0)
        c.drawString(mx + 9.0, my + mth / 2.0 - 2.6, theme.name)
        add_link(c, (mx, my, mx + mtw, my + mth), reg, f"month:{m:02d}")

    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_BOLD, 6.4)
    c.drawString(c1x + 10, cols_y + 25.0, "WEEKLY REVIEWS:")
    q_starts = [("Q1 (W01)", "week:01"), ("Q2 (W14)", "week:14"), ("Q3 (W27)", "week:27"), ("Q4 (W40)", "week:40")]
    qw = (col_w - 16 - 12) / 4.0
    for idx, (ql, qk) in enumerate(q_starts):
        qx = c1x + 8 + idx * (qw + 4.0)
        qy = cols_y + 7.0
        c.setFillColor(CARD_TINT)
        c.roundRect(qx, qy, qw, 14.5, 3.0, fill=1, stroke=0)
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_SEMI, 6.2)
        c.drawCentredString(qx + qw / 2.0, qy + 4.8, ql)
        add_link(c, (qx, qy, qx + qw, qy + 14.5), reg, qk)

    # --- Column 2: Projects Hub (70 Workspaces) ---
    total_proj = sum(cat.count for cat in PROJECT_CATEGORIES)
    b2 = draw_section_card(c, c2x, cols_y, col_w, cols_h, f"PROJECTS HUB ({total_proj} WORKSPACES)", PROJECTS_PRIMARY, PROJECTS_SOFT)
    cy = b2 - 8.0
    for title, desc, key in [
        ("Projects Master Hub", "Category overview & active spotlight", "projects"),
        ("Active Projects Kanban", "Now · Next · Blocked · Shipped", "projects_kanban"),
    ]:
        rh = 30.0
        ry = cy - rh
        c.setFillColor(PAPER)
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.5)
        c.roundRect(c2x + 8, ry, col_w - 16, rh, 4.0, fill=1, stroke=1)
        c.setFillColor(INK)
        c.setFont(FONT_SANS_BOLD, 8.2)
        c.drawString(c2x + 15, ry + 16.5, title)
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS, 6.8)
        c.drawString(c2x + 15, ry + 6.0, desc)
        c.setFillColor(PROJECTS_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 8.0)
        c.drawRightString(c2x + col_w - 14, ry + 12.0, "→")
        add_link(c, (c2x + 8, ry, c2x + col_w - 8, ry + rh), reg, key)
        cy = ry - 6.0

    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_BOLD, 6.8)
    c.drawString(c2x + 10, cy - 6.0, "CATEGORIES")
    cy -= 13.0
    cat_h = (cy - (cols_y + 10.0) - 4 * 6.0) / 5.0
    for cat in PROJECT_CATEGORIES:
        ry = cy - cat_h
        c.setFillColor(cat.pale)
        c.setStrokeColor(cat.soft)
        c.setLineWidth(0.6)
        c.roundRect(c2x + 8, ry, col_w - 16, cat_h, 4.0, fill=1, stroke=1)
        c.setFillColor(cat.primary)
        c.roundRect(c2x + 8, ry, 4.5, cat_h, 2.0, fill=1, stroke=0)
        c.setFont(FONT_SANS_BOLD, 8.6)
        c.drawString(c2x + 18, ry + cat_h - 15.0, cat.label)
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS, 6.4)
        c.drawString(c2x + 18, ry + 6.5, cat.subtitle)
        bw = 54.0
        c.setFillColor(cat.primary)
        c.roundRect(c2x + col_w - 14 - bw, ry + cat_h - 19.5, bw, 13.5, 3.0, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont(FONT_SANS_BOLD, 6.4)
        c.drawCentredString(c2x + col_w - 14 - bw / 2.0, ry + cat_h - 15.0, f"{cat.count} projects")
        add_link(c, (c2x + 8, ry, c2x + col_w - 8, ry + cat_h), reg, f"proj_idx:{cat.key}:1")
        cy = ry - 6.0

    # --- Column 3: Health, Trips, Journal & Templates ---
    h_health = 172.0
    h_trips = 92.0
    h_other = cols_h - h_health - h_trips - 16.0

    hy = cols_y + cols_h - h_health
    bh = draw_section_card(c, c3x, hy, col_w, h_health, "HEALTH, NUTRITION & LABS", HEALTH_PRIMARY, HEALTH_SOFT)
    health_items = [
        ("Health & Nutrition Hub", "health"),
        ("Blood Work & Biomarkers (Lipids, D, B12, Fe, Ca)", "health_blood"),
        ("Fitness Goals, PRs & Workout Split", "health_fitness"),
        ("Yearly Workout & Habit Streak Grid", "health_habits:1"),
        ("Nutrition Targets & Daily Supplements", "health_nutrition"),
        ("Meal Prep, Staples & Go-To Recipes", "health_mealprep"),
        ("Quarterly Health & Sleep Reviews (Q1–Q4)", "health_q:1"),
    ]
    row_h = (bh - hy - 10.0) / len(health_items)
    for i, (lbl, key) in enumerate(health_items):
        ry = bh - 5.0 - (i + 1) * row_h
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_MED, 7.2)
        c.drawString(c3x + 12, ry + row_h / 2.0 - 2.5, lbl)
        c.setFillColor(HEALTH_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 7.2)
        c.drawRightString(c3x + col_w - 11, ry + row_h / 2.0 - 2.5, "→")
        if i < len(health_items) - 1:
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.35)
            c.line(c3x + 10, ry, c3x + col_w - 10, ry)
        add_link(c, (c3x + 6, ry, c3x + col_w - 6, ry + row_h), reg, key)

    ty = hy - 8.0 - h_trips
    bt = draw_section_card(c, c3x, ty, col_w, h_trips, "TRIP PLANNER (5 DOSSIERS)", TRIPS_PRIMARY, TRIPS_SOFT)
    c.setFillColor(PAPER)
    c.setStrokeColor(LINE_LIGHT)
    c.roundRect(c3x + 8, bt - 26.0, col_w - 16, 20.0, 3.5, fill=1, stroke=1)
    c.setFillColor(INK)
    c.setFont(FONT_SANS_BOLD, 7.6)
    c.drawString(c3x + 14, bt - 18.8, "Trips Master Index & Passport Info")
    c.setFillColor(TRIPS_PRIMARY)
    c.drawRightString(c3x + col_w - 14, bt - 18.8, "→")
    add_link(c, (c3x + 8, bt - 26.0, c3x + col_w - 8, bt - 6.0), reg, "trips")

    tw = (col_w - 16 - 4 * 4.0) / NUM_TRIPS
    for t in range(1, NUM_TRIPS + 1):
        tx = c3x + 8 + (t - 1) * (tw + 4.0)
        c.setFillColor(TRIPS_SOFT)
        c.roundRect(tx, ty + 10.0, tw, 28.0, 3.5, fill=1, stroke=0)
        c.setFillColor(TRIPS_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 7.4)
        c.drawCentredString(tx + tw / 2.0, ty + 25.0, f"TRIP {t}")
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS, 5.8)
        c.drawCentredString(tx + tw / 2.0, ty + 15.0, "5 pages")
        add_link(c, (tx, ty + 10.0, tx + tw, ty + 38.0), reg, f"trip:{t:02d}:1")

    oy = cols_y
    bo = draw_section_card(c, c3x, oy, col_w, h_other, "JOURNAL VAULT & TEMPLATES", JOURNAL_PRIMARY, JOURNAL_SOFT)
    other_links = [
        ("Journal Vault & Monthly Highlights", "journal"),
        ("Lessons & Reflections of 2027", "journal_lessons"),
        ("Template Closet (Copy & Paste)", "templates"),
        (f"Quick Guide & Palette ({PAPER_HEX})", "guide"),
    ]
    orow = (bo - oy - 8.0) / len(other_links)
    for i, (lbl, key) in enumerate(other_links):
        ry = bo - 4.0 - (i + 1) * orow
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_MED, 7.2)
        c.drawString(c3x + 12, ry + orow / 2.0 - 2.5, lbl)
        c.setFillColor(JOURNAL_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 7.2)
        c.drawRightString(c3x + col_w - 11, ry + orow / 2.0 - 2.5, "→")
        if i < len(other_links) - 1:
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.35)
            c.line(c3x + 10, ry, c3x + col_w - 10, ry)
        add_link(c, (c3x + 6, ry, c3x + col_w - 6, ry + orow), reg, key)

    # --- Bottom Secret Bar Directory ---
    bs = draw_section_card(
        c,
        CONTENT_LEFT,
        secret_y,
        CONTENT_W,
        secret_h,
        "SECRET BAR DIRECTORY (14 PLAIN CANVASES × 3 PAGES — OVERARCHING TASKS, THOUGHTS & MIND PALACE)",
        NEUTRAL_PRIMARY,
        CARD_TINT,
    )
    scols, srows = 7, 2
    sgap_x, sgap_y = 6.0, 6.0
    sw = (CONTENT_W - 18.0 - (scols - 1) * sgap_x) / scols
    sh = (bs - secret_y - 12.0 - sgap_y) / srows
    for s in range(1, NUM_SECRET_SECTIONS + 1):
        r = (s - 1) // scols
        col = (s - 1) % scols
        sx = CONTENT_LEFT + 9.0 + col * (sw + sgap_x)
        sy = bs - 6.0 - (r + 1) * sh - r * sgap_y
        fill_hex, text_hex = SECRET_TAB_COLORS[(s - 1) % len(SECRET_TAB_COLORS)]
        c.setFillColor(PAPER)
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.45)
        c.roundRect(sx, sy, sw, sh, 3.5, fill=1, stroke=1)
        c.setFillColor(HexColor(fill_hex))
        c.roundRect(sx + 3.0, sy + 3.0, 20.0, sh - 6.0, 2.5, fill=1, stroke=0)
        c.setFillColor(HexColor(text_hex))
        c.setFont(FONT_SANS_BOLD, 7.2)
        c.drawCentredString(sx + 13.0, sy + sh / 2.0 - 2.5, f"{s:02d}")
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.4)
        c.line(sx + 27.0, sy + 8.0, sx + sw - 5.0, sy + 8.0)
        add_link(c, (sx, sy, sx + 25.0, sy + sh), reg, f"secret:{s:02d}:p1")

    c.showPage()


def draw_guide(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "guide")
    draw_chrome(
        c,
        reg,
        active_top="index",
        accent=NEUTRAL_PRIMARY,
        accent_soft=NEUTRAL_SOFT,
        context_pills=[("← Master Index", "index", False)],
    )
    y_top = draw_page_header(
        c,
        f"Quick Guide & Pastel Palette · {APP_FULL_TITLE}",
        "",
        NEUTRAL_PRIMARY,
        art_filename="doodle_gardening.png",
    )

    top_h = 148.0
    top_y = y_top - top_h
    left_w = 340.0
    right_w = CONTENT_W - left_w - 12.0

    bs = draw_section_card(c, CONTENT_LEFT, top_y, left_w, top_h, "NOTABILITY WHITE-OUT & PAPER HEX CODES", NEUTRAL_PRIMARY, NEUTRAL_SOFT)
    swatches = [
        ("Archival Paper (Background Mask)", PAPER_HEX),
        ("Lifted Card Fill", "#FDFCF9"),
        ("Subtle Tinted Header", "#F3F0E9"),
        ("Soft Charcoal Ink", "#3A3733"),
        ("Muted Taupe Text", "#857F77"),
    ]
    sy = bs - 22.0
    for name, hx in swatches:
        c.setFillColor(HexColor(hx))
        c.setStrokeColor(LINE_STRONG)
        c.setLineWidth(0.6)
        c.roundRect(CONTENT_LEFT + 12, sy, 26, 14, 3.0, fill=1, stroke=1)
        c.setFillColor(INK)
        c.setFont(FONT_SANS_BOLD, 7.6)
        c.drawString(CONTENT_LEFT + 46, sy + 4.0, hx)
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS, 7.5)
        c.drawString(CONTENT_LEFT + 96, sy + 4.0, name)
        sy -= 22.0

    rx = CONTENT_LEFT + left_w + 12.0
    bt = draw_section_card(c, rx, top_y, right_w, top_h, "NOTABILITY TIPS", NEUTRAL_PRIMARY, NEUTRAL_SOFT)
    tips = [
        ("Hyperlinks:", "Use finger tap or Hand / Read-Only mode to jump tabs, dates, projects, trips & secret pages."),
        ("Progress Bars:", "Use Notability's Highlighter (straight-line hold) to fill each 10% or 5% block."),
        ("Secret Bar (01–14):", "14 completely plain sections × 3 linked pages each for overarching tasks & mind palaces."),
        ("Copy-Paste Templates:", "Copy any sheet from TEMPLATES and paste at the end of your note to preserve all links."),
        ("2-Day 60/40 Spreads:", "Two days side-by-side: top 60% grid-snapped Fitness & Tasks, bottom 40% dot-grid Journal."),
    ]
    ty = bt - 18.0
    for head, body in tips:
        c.setFillColor(INK)
        c.setFont(FONT_SANS_BOLD, 7.5)
        c.drawString(rx + 12, ty, "• " + head)
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS, 7.2)
        c.drawString(rx + 22, ty - 10.0, body)
        ty -= 24.5

    bot_y = CONTENT_BOTTOM
    bot_h = top_y - 12.0 - bot_y
    bm = draw_section_card(c, CONTENT_LEFT, bot_y, CONTENT_W, bot_h, "12 MONTHLY PASTEL PALETTES", NEUTRAL_PRIMARY, CARD_TINT)
    cols, rows = 4, 3
    gx, gy = 8.0, 8.0
    cw = (CONTENT_W - 20.0 - (cols - 1) * gx) / cols
    ch = (bm - bot_y - 16.0 - (rows - 1) * gy) / rows
    for m in range(1, 13):
        theme = MONTH_THEMES[m]
        r = (m - 1) // cols
        col = (m - 1) % cols
        mx = CONTENT_LEFT + 10.0 + col * (cw + gx)
        my = bm - 8.0 - (r + 1) * ch - r * gy
        c.setFillColor(theme.pale)
        c.setStrokeColor(theme.soft)
        c.setLineWidth(0.65)
        c.roundRect(mx, my, cw, ch, 4.5, fill=1, stroke=1)

        c.setFillColor(theme.primary)
        c.roundRect(mx + 8, my + ch - 18, 12, 10, 2.0, fill=1, stroke=0)
        c.setFillColor(theme.secondary)
        c.roundRect(mx + 23, my + ch - 18, 12, 10, 2.0, fill=1, stroke=0)

        c.setFillColor(theme.primary)
        c.setFont(FONT_SERIF_BOLD, 11.0)
        c.drawString(mx + 42, my + ch - 16.5, theme.name)
        c.setFillColor(INK_FAINT)
        c.setFont(FONT_SANS, 6.0)
        c.drawString(mx + 8, my + 8.0, f"{theme.primary_hex}  ·  {theme.secondary_hex}")

        draw_doodle(c, theme.art_filename, mx + cw - 72.0, my + 5.0, 66.0, ch - 12.0, align_x="right", align_y="center")
        add_link(c, (mx, my, mx + cw, my + ch), reg, f"month:{m:02d}")

    c.showPage()
