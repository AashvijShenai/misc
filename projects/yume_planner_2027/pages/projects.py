"""Projects Hub overhaul: 5 categories, 90 workspaces (3D Printing 30, Electronics 30, Coding 10, Household 10, Website 10)."""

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
    draw_progress_bar,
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
    CONTENT_TOP,
    CONTENT_W,
    FONT_SANS,
    FONT_SANS_BOLD,
    FONT_SANS_ITALIC,
    FONT_SANS_MED,
    FONT_SANS_SEMI,
    FONT_SERIF_BOLD,
    GRID_STEP,
    INK,
    INK_FAINT,
    INK_MUTED,
    INK_SOFT,
    LINE_LIGHT,
    LINE_STRONG,
    PAPER,
    PROJECT_CAT_MAP,
    PROJECT_CATEGORIES,
    PROJECTS_PRIMARY,
    PROJECTS_SOFT,
    ProjectCategory,
    WHITE,
)
from page_registry import PageRegistry


def _project_context_pills(active_key: str) -> List[Tuple[str, str, bool]]:
    pills: List[Tuple[str, str, bool]] = [("Hub", "projects", active_key == "projects")]
    for cat in PROJECT_CATEGORIES:
        pills.append((cat.short, f"proj_idx:{cat.key}:1", active_key == f"cat:{cat.key}"))
    pills.append(("Kanban", "projects_kanban", active_key == "kanban"))
    return pills


def draw_projects_hub(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "projects")
    draw_chrome(
        c,
        reg,
        active_top="projects",
        accent=PROJECTS_PRIMARY,
        accent_soft=PROJECTS_SOFT,
        context_pills=_project_context_pills("projects"),
    )
    total_proj = sum(cat.count for cat in PROJECT_CATEGORIES)
    y_top = draw_page_header(
        c,
        f"Projects Hub · {total_proj} Workspaces",
        "3D Printing (30) · Electronics (10) · Coding (10) · Household (10) · Website (10)",
        PROJECTS_PRIMARY,
        art_filename="doodle_3dprint.png",
    )

    # Top row: 5 category portal cards
    cards_h = 122.0
    cy = y_top - cards_h
    gap = 8.0
    cw = (CONTENT_W - 4 * gap) / 5.0
    for i, cat in enumerate(PROJECT_CATEGORIES):
        x = CONTENT_LEFT + i * (cw + gap)
        c.setFillColor(cat.pale)
        c.setStrokeColor(cat.soft)
        c.setLineWidth(0.75)
        c.roundRect(x, cy, cw, cards_h, 5.0, fill=1, stroke=1)

        # Top color stripe
        c.setFillColor(cat.primary)
        c.roundRect(x, cy + cards_h - 6.0, cw, 6.0, 3.0, fill=1, stroke=0)

        c.setFillColor(cat.primary)
        c.setFont(FONT_SERIF_BOLD, 12.0)
        c.drawString(x + 9.0, cy + cards_h - 24.0, cat.label)

        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS, 6.4)
        # Wrap subtitle cleanly
        parts = cat.subtitle.split(" · ")
        c.drawString(x + 9.0, cy + cards_h - 38.0, " · ".join(parts[:2]))
        if len(parts) > 2:
            c.drawString(x + 9.0, cy + cards_h - 48.0, " · ".join(parts[2:]))

        # Project count readout + playful category doodle on right side of card!
        c.setFillColor(INK)
        c.setFont(FONT_SANS_BOLD, 18.0)
        c.drawString(x + 9.0, cy + 38.0, str(cat.count))
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS_MED, 7.0)
        c.drawString(x + 34.0, cy + 41.0, "projects")
        draw_doodle(c, cat.doodle, x + cw - 56.0, cy + 32.0, 48.0, 40.0, align_x="right", align_y="bottom")

        # Bottom jump buttons (2 buttons for 30-project categories, 1 wide button for 10-project categories)
        if cat.count > 15:
            bw = (cw - 22.0) / 2.0
            for idx_p, lbl in [(1, "#01–15 →"), (2, "#16–30 →")]:
                bx = x + 9.0 + (idx_p - 1) * (bw + 4.0)
                c.setFillColor(cat.primary if idx_p == 1 else CARD_BG)
                c.setStrokeColor(cat.primary)
                c.setLineWidth(0.6)
                c.roundRect(bx, cy + 9.0, bw, 19.0, 3.5, fill=1, stroke=1)
                c.setFillColor(WHITE if idx_p == 1 else cat.primary)
                c.setFont(FONT_SANS_BOLD, 6.6)
                c.drawCentredString(bx + bw / 2.0, cy + 16.0, lbl)
                add_link(c, (bx, cy + 8.0, bx + bw, cy + 29.0), reg, f"proj_idx:{cat.key}:{idx_p}")
            # Card body jumps to index page 1
            add_link(c, (x, cy + 30.0, x + cw, cy + cards_h), reg, f"proj_idx:{cat.key}:1")
        else:
            bx = x + 9.0
            bw = cw - 18.0
            c.setFillColor(cat.primary)
            c.roundRect(bx, cy + 9.0, bw, 19.0, 3.5, fill=1, stroke=0)
            c.setFillColor(WHITE)
            c.setFont(FONT_SANS_BOLD, 6.8)
            c.drawCentredString(bx + bw / 2.0, cy + 16.0, "OPEN #01–10 →")
            add_link(c, (x, cy, x + cw, cy + cards_h), reg, f"proj_idx:{cat.key}:1")

    # Bottom section: Active Spotlight Table (8 active cross-category focus slots with progress bars!)
    spot_y = CONTENT_BOTTOM
    spot_h = cy - 12.0 - spot_y
    bs = draw_section_card(
        c,
        CONTENT_LEFT,
        spot_y,
        CONTENT_W,
        spot_h,
        "ACTIVE PROJECTS SPOTLIGHT (TRACK TOP IN-FLIGHT BUILDS ACROSS ALL CATEGORIES)",
        PROJECTS_PRIMARY,
        PROJECTS_SOFT,
    )
    # Kanban button in header
    kx = CONTENT_RIGHT - 118.0
    c.setFillColor(PROJECTS_PRIMARY)
    c.roundRect(kx, spot_y + spot_h - 16.0, 110.0, 12.5, 2.5, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont(FONT_SANS_BOLD, 6.3)
    c.drawCentredString(kx + 55.0, spot_y + spot_h - 12.2, "OPEN KANBAN BOARD →")
    add_link(c, (kx - 2, spot_y + spot_h - 19, CONTENT_RIGHT, spot_y + spot_h), reg, "projects_kanban")

    # Spotlight column headers
    hdr_y = bs - 16.0
    c.setFillColor(CARD_TINT)
    c.rect(CONTENT_LEFT + 0.5, hdr_y, CONTENT_W - 1.0, 15.5, fill=1, stroke=0)
    c.setStrokeColor(LINE_LIGHT)
    c.line(CONTENT_LEFT, hdr_y, CONTENT_RIGHT, hdr_y)

    cols_def = [
        (CONTENT_LEFT + 10.0, "CAT / #"),
        (CONTENT_LEFT + 72.0, "PROJECT NAME"),
        (CONTENT_LEFT + 286.0, "CURRENT MILESTONE / NEXT UNBLOCK"),
        (CONTENT_LEFT + 540.0, "TARGET"),
        (CONTENT_LEFT + 608.0, "PROGRESS (SHADE 10% BLOCKS)"),
    ]
    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_BOLD, 6.6)
    for cx_pos, clbl in cols_def:
        c.drawString(cx_pos, hdr_y + 5.0, clbl)

    num_spot = 10
    row_h = (hdr_y - spot_y - 4.0) / num_spot
    for r in range(num_spot):
        ry = hdr_y - (r + 1) * row_h
        if r < num_spot - 1:
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.4)
            c.line(CONTENT_LEFT + 6.0, ry, CONTENT_RIGHT - 6.0, ry)
        # Subtle slot number
        c.setFillColor(INK_FAINT)
        c.setFont(FONT_SANS_MED, 6.8)
        c.drawString(CONTENT_LEFT + 10.0, ry + row_h / 2.0 - 2.5, f"{r+1:02d} · _____")
        # Progress bar on right
        draw_progress_bar(
            c,
            CONTENT_LEFT + 608.0,
            ry + (row_h - 10.0) / 2.0,
            CONTENT_RIGHT - (CONTENT_LEFT + 608.0) - 12.0,
            10.0,
            segments=10,
            accent=PROJECTS_PRIMARY,
            soft=PROJECTS_SOFT,
        )

    c.showPage()


def draw_projects_kanban(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "projects_kanban")
    draw_chrome(
        c,
        reg,
        active_top="projects",
        accent=PROJECTS_PRIMARY,
        accent_soft=PROJECTS_SOFT,
        context_pills=_project_context_pills("kanban"),
    )
    y_top = draw_page_header(
        c,
        "Active Projects Kanban",
        "Visual flow across 3D Printing, Electronics, Coding, Household & Website projects",
        PROJECTS_PRIMARY,
    )

    cols = [
        ("BACKLOG / IDEAS", PROJECT_CAT_MAP["coding"]),
        ("ACTIVE / BUILDING", PROJECT_CAT_MAP["3d"]),
        ("BLOCKED / WAITING PARTS", PROJECT_CAT_MAP["electronics"]),
        ("SHIPPED / COMPLETED", PROJECT_CAT_MAP["household"]),
    ]
    gap = 9.0
    cw = (CONTENT_W - 3 * gap) / 4.0
    ch = y_top - CONTENT_BOTTOM
    for i, (title, cat) in enumerate(cols):
        x = CONTENT_LEFT + i * (cw + gap)
        body = draw_section_card(c, x, CONTENT_BOTTOM, cw, ch, title, cat.primary, cat.pale)
        draw_square_grid(c, x + 5, CONTENT_BOTTOM + 5, cw - 10, body - CONTENT_BOTTOM - 9)
        # Subtle card slot separators (7 sticky-note lanes per column)
        lane_h = (body - CONTENT_BOTTOM - 10.0) / 7.0
        c.setStrokeColor(cat.soft)
        c.setLineWidth(0.55)
        for ln in range(1, 7):
            ly = body - 5.0 - ln * lane_h
            c.line(x + 7.0, ly, x + cw - 7.0, ly)

    c.showPage()


def draw_project_category_index(c: Canvas, reg: PageRegistry, cat: ProjectCategory, page_idx: int) -> None:
    pages_needed = 2 if cat.count > 15 else 1
    start_num = 1 if page_idx == 1 else 16
    end_num = min(cat.count, start_num + 14)

    pills = _project_context_pills(f"cat:{cat.key}")
    begin_page(c, reg, f"proj_idx:{cat.key}:{page_idx}")
    draw_chrome(
        c,
        reg,
        active_top="projects",
        accent=cat.primary,
        accent_soft=cat.soft,
        context_pills=pills,
    )

    range_str = f"Projects #{start_num:02d}–{end_num:02d} of {cat.count}  ·  {cat.subtitle}"
    y_top = draw_page_header(
        c,
        f"{cat.label} Projects",
        range_str,
        cat.primary,
        art_filename=None if pages_needed == 2 else cat.doodle,
    )

    # Page 1 / Page 2 toggle pills for 30-project categories (plus category doodle neatly left of pills)
    if pages_needed == 2:
        draw_doodle(c, cat.doodle, CONTENT_RIGHT - 256.0, y_top + 10.0, 62.0, 38.0, align_x="right", align_y="center")
        for p_i, lbl in [(1, "Projects #01–15"), (2, "Projects #16–30")]:
            pw = 88.0
            px = CONTENT_RIGHT - (2 - p_i + 1) * pw - (2 - p_i) * 5.0
            py = y_top + 14.0
            is_cur = p_i == page_idx
            c.setFillColor(cat.primary if is_cur else cat.pale)
            c.setStrokeColor(cat.primary)
            c.setLineWidth(0.6)
            c.roundRect(px, py, pw, 17.0, 3.5, fill=1, stroke=1)
            c.setFillColor(WHITE if is_cur else cat.primary)
            c.setFont(FONT_SANS_BOLD, 6.8)
            c.drawCentredString(px + pw / 2.0, py + 5.8, lbl)
            add_link(c, (px, py - 1, px + pw, py + 18.0), reg, f"proj_idx:{cat.key}:{p_i}")

    # Main Index Table Card
    tbl_h = y_top - CONTENT_BOTTOM
    c.setFillColor(CARD_BG)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.65)
    c.roundRect(CONTENT_LEFT, CONTENT_BOTTOM, CONTENT_W, tbl_h, 5.0, fill=1, stroke=1)

    hdr_h = 20.0
    hdr_y = y_top - hdr_h
    c.setFillColor(cat.pale)
    c.roundRect(CONTENT_LEFT + 0.5, hdr_y, CONTENT_W - 1.0, hdr_h - 0.5, 4.5, fill=1, stroke=0)
    c.rect(CONTENT_LEFT + 0.5, hdr_y, CONTENT_W - 1.0, 5.0, fill=1, stroke=0)
    c.setStrokeColor(cat.soft)
    c.line(CONTENT_LEFT, hdr_y, CONTENT_RIGHT, hdr_y)

    # Column x-positions
    x_id = CONTENT_LEFT + 8.0
    x_name = CONTENT_LEFT + 54.0
    x_meta = CONTENT_LEFT + 286.0
    x_stat = CONTENT_LEFT + 414.0
    x_prog = CONTENT_LEFT + 538.0
    x_open = CONTENT_RIGHT - 86.0

    meta_hdr = {
        "3d": "FILAMENT / VER",
        "electronics": "MCU / BOARD",
        "coding": "STACK / REPO",
        "household": "ROOM / BUDGET",
        "website": "DOMAIN / STACK",
    }[cat.key]

    c.setFillColor(cat.primary)
    c.setFont(FONT_SANS_BOLD, 6.7)
    c.drawString(x_id, hdr_y + 6.5, "ID")
    c.drawString(x_name, hdr_y + 6.5, "PROJECT NAME")
    c.drawString(x_meta, hdr_y + 6.5, meta_hdr)
    for s_i, s_lbl in enumerate(["IDEA", "ACT", "BLK", "DONE"]):
        c.drawCentredString(x_stat + 10.0 + s_i * 28.0, hdr_y + 6.5, s_lbl)
    c.drawString(x_prog, hdr_y + 6.5, "PROGRESS (0–100%)")
    c.drawString(x_open, hdr_y + 6.5, "WORKSPACE")

    rows = end_num - start_num + 1
    row_h = (hdr_y - CONTENT_BOTTOM - 2.0) / rows
    prefix = {"3d": "3D", "electronics": "EL", "coding": "CD", "household": "HH", "website": "WB"}[cat.key]

    for i in range(rows):
        pnum = start_num + i
        ry = hdr_y - (i + 1) * row_h
        if i % 2 == 1:
            c.setFillColor(PAPER)
            c.rect(CONTENT_LEFT + 1.0, ry, CONTENT_W - 2.0, row_h, fill=1, stroke=0)
        if i < rows - 1:
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.4)
            c.line(CONTENT_LEFT, ry, CONTENT_RIGHT, ry)

        # Clickable ID badge
        badge_h = min(17.0, row_h - 6.0)
        by = ry + (row_h - badge_h) / 2.0
        c.setFillColor(cat.soft)
        c.roundRect(x_id, by, 38.0, badge_h, 3.0, fill=1, stroke=0)
        c.setFillColor(cat.primary)
        c.setFont(FONT_SANS_BOLD, 7.0)
        c.drawCentredString(x_id + 19.0, by + badge_h / 2.0 - 2.5, f"{prefix}-{pnum:02d}")
        add_link(c, (x_id - 2, ry + 1, x_id + 40.0, ry + row_h - 1), reg, f"proj:{cat.key}:{pnum:02d}:p1")

        # Subtle vertical column dividers
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.35)
        for vx in (x_meta - 6, x_stat - 6, x_prog - 6, x_open - 6):
            c.line(vx, ry, vx, ry + row_h)

        # 4 Status checkboxes (Idea / Act / Blk / Done)
        for s_i in range(4):
            draw_checkbox(c, x_stat + 6.0 + s_i * 28.0, ry + (row_h - 8.0) / 2.0, 8.0, LINE_STRONG)

        # 10-segment fillable Progress Bar
        bar_h = min(10.5, row_h - 10.0)
        draw_progress_bar(
            c,
            x_prog,
            ry + (row_h - bar_h) / 2.0,
            x_open - x_prog - 12.0,
            bar_h,
            segments=10,
            accent=cat.primary,
            soft=cat.soft,
        )

        # OPEN P1 + LOG P2 pills
        btn_h = min(16.0, row_h - 6.0)
        bty = ry + (row_h - btn_h) / 2.0
        c.setFillColor(cat.primary)
        c.roundRect(x_open, bty, 44.0, btn_h, 3.0, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont(FONT_SANS_BOLD, 6.2)
        c.drawCentredString(x_open + 22.0, bty + btn_h / 2.0 - 2.2, "OPEN →")
        add_link(c, (x_open - 1, ry + 1, x_open + 45.0, ry + row_h - 1), reg, f"proj:{cat.key}:{pnum:02d}:p1")

        c.setFillColor(cat.pale)
        c.setStrokeColor(cat.soft)
        c.setLineWidth(0.5)
        c.roundRect(x_open + 48.0, bty, 30.0, btn_h, 3.0, fill=1, stroke=1)
        c.setFillColor(cat.primary)
        c.drawCentredString(x_open + 63.0, bty + btn_h / 2.0 - 2.2, "LOG")
        add_link(c, (x_open + 47.0, ry + 1, CONTENT_RIGHT - 2.0, ry + row_h - 1), reg, f"proj:{cat.key}:{pnum:02d}:p2")

    c.showPage()


def _draw_project_header_banner(
    c: Canvas,
    reg: PageRegistry,
    cat: ProjectCategory,
    num: int,
    page_num: int,
) -> float:
    """Shared top project title + 20-segment progress bar header for P1 and P2."""
    prefix = {"3d": "3D", "electronics": "EL", "coding": "CD", "household": "HH", "website": "WB"}[cat.key]
    idx_page = 1 if num <= 15 else 2
    prev_k = f"proj:{cat.key}:{num-1:02d}:p{page_num}" if num > 1 else None
    next_k = f"proj:{cat.key}:{num+1:02d}:p{page_num}" if num < cat.count else None

    draw_chrome(
        c,
        reg,
        active_top="projects",
        accent=cat.primary,
        accent_soft=cat.soft,
        context_pills=[
            (f"← {cat.short}", f"proj_idx:{cat.key}:{idx_page}", False),
            ("<", prev_k, False),
            ("P1 Overview", f"proj:{cat.key}:{num:02d}:p1", page_num == 1),
            ("P2 Build Log", f"proj:{cat.key}:{num:02d}:p2", page_num == 2),
            (">", next_k, False),
        ],
    )

    banner_h = 54.0
    by = CONTENT_TOP - banner_h
    c.setFillColor(CARD_BG)
    c.setStrokeColor(cat.soft)
    c.setLineWidth(0.8)
    c.roundRect(CONTENT_LEFT, by, CONTENT_W, banner_h, 5.0, fill=1, stroke=1)

    # Category color tag on far left
    c.setFillColor(cat.primary)
    c.roundRect(CONTENT_LEFT, by, 72.0, banner_h, 5.0, fill=1, stroke=0)
    c.rect(CONTENT_LEFT + 66.0, by, 6.0, banner_h, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont(FONT_SANS_BOLD, 7.2)
    c.drawCentredString(CONTENT_LEFT + 36.0, by + 33.0, cat.short)
    c.setFont(FONT_SERIF_BOLD, 14.0)
    c.drawCentredString(CONTENT_LEFT + 36.0, by + 14.0, f"{prefix}-{num:02d}")

    # Writable Project Title + Start/Target Date
    tx = CONTENT_LEFT + 82.0
    c.setFillColor(INK_FAINT)
    c.setFont(FONT_SANS_BOLD, 6.2)
    c.drawString(tx, by + banner_h - 12.0, "PROJECT TITLE" + (" · BUILD LOG & SCRATCHPAD" if page_num == 2 else ""))
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.55)
    c.line(tx, by + 23.0, CONTENT_LEFT + 448.0, by + 23.0)

    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS_SEMI, 6.4)
    c.drawString(tx, by + 9.0, "START: ____________   TARGET: ____________   STATUS:   [ ] Idea   [ ] Active   [ ] Blocked   [ ] Done")

    # Large 20-segment Progress Bar (5% per segment) on right side of header
    px = CONTENT_LEFT + 464.0
    pw = CONTENT_RIGHT - px - 12.0
    c.setFillColor(cat.primary)
    c.setFont(FONT_SANS_BOLD, 6.6)
    c.drawString(px, by + banner_h - 13.0, "PROGRESS BAR (20 × 5% — SHADE WITH HIGHLIGHTER)")
    draw_progress_bar(c, px, by + 18.0, pw, 14.5, segments=20, accent=cat.primary, soft=cat.soft, show_ticks=True)

    return by - 8.0


def draw_project_p1(c: Canvas, reg: PageRegistry, cat: ProjectCategory, num: int) -> None:
    begin_page(c, reg, f"proj:{cat.key}:{num:02d}:p1")
    y_top = _draw_project_header_banner(c, reg, cat, num, page_num=1)

    # Category-specific compact spec strip (26 pt)
    strip_h = 26.0
    sy = y_top - strip_h
    c.setFillColor(cat.pale)
    c.setStrokeColor(cat.soft)
    c.setLineWidth(0.6)
    c.roundRect(CONTENT_LEFT, sy, CONTENT_W, strip_h, 4.0, fill=1, stroke=1)
    c.setFillColor(INK_SOFT)
    c.setFont(FONT_SANS_SEMI, 7.0)

    if cat.key == "3d":
        c.drawString(
            CONTENT_LEFT + 10,
            sy + 9.5,
            "CAD:  [ ] FreeCAD   [ ] Blender      FILAMENT / COLOR: ________________________      NOZZLE: 0.4mm      EST WEIGHT / TIME: _______________",
        )
    elif cat.key == "electronics":
        c.drawString(
            CONTENT_LEFT + 10,
            sy + 9.5,
            "MCU / BOARD: _______________________      POWER RAIL / BATT: __________________      BUS (I2C/SPI/UART/BLE): _______________________",
        )
    elif cat.key == "coding":
        c.drawString(
            CONTENT_LEFT + 10,
            sy + 9.5,
            "STACK / LANG: _______________________      REPO / BRANCH: _____________________________      DEPLOY / TARGET: _____________________",
        )
    elif cat.key == "household":
        c.drawString(
            CONTENT_LEFT + 10,
            sy + 9.5,
            "ROOM / AREA: ________________________      BUDGET EST: ______________      ACTUAL COST: ______________      PRIORITY:  L  ·  M  ·  H",
        )
    else:  # website
        c.drawString(
            CONTENT_LEFT + 10,
            sy + 9.5,
            "DOMAIN / URL: _________________________      STACK / HOST: _______________________      GOAL / AUDIENCE: _________________________",
        )

    # Two-column tailored body below spec strip
    body_top = sy - 8.0
    body_h = body_top - CONTENT_BOTTOM
    gap = 10.0
    left_w = 408.0
    right_w = CONTENT_W - left_w - gap
    rx = CONTENT_LEFT + left_w + gap

    if cat.key == "3d":
        # Left top: Dimensions, Clearances & Hardware table
        t_h = 166.0
        ty = body_top - t_h
        bt = draw_section_card(c, CONTENT_LEFT, ty, left_w, t_h, "DIMENSIONS, CLEARANCES & HARDWARE / FASTENERS", cat.primary, cat.pale)
        draw_table(
            c,
            CONTENT_LEFT + 6,
            ty + 6,
            left_w - 12,
            bt - ty - 11,
            headers=[("FEATURE / PART", 0.36), ("DIM / TOL (mm)", 0.24), ("HARDWARE (M2-M5 / MAG)", 0.30), ("OK", 0.10)],
            num_rows=6,
            accent=cat.primary,
            header_bg=cat.pale,
            header_h=16.0,
            checkbox_cols=[3],
        )
        # Left bottom: CAD / Cross-section sketch grid
        sh = ty - 8.0 - CONTENT_BOTTOM
        bs = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, left_w, sh, "CONCEPT & CROSS-SECTION SKETCH", cat.primary, cat.pale)
        draw_square_grid(c, CONTENT_LEFT + 5, CONTENT_BOTTOM + 5, left_w - 10, bs - CONTENT_BOTTOM - 9)

        # Right top: 3D Printing Pipeline Milestones
        m_h = 166.0
        my = body_top - m_h
        bm = draw_section_card(c, rx, my, right_w, m_h, "BUILD PIPELINE & MILESTONES", cat.primary, cat.pale)
        preset_steps = [
            "Measure mating parts & define parametric tolerances",
            "Parametric CAD solid model & Maker's Mark placement",
            "Boolean collision check & watertight manifold audit",
            "Test / tolerance fit print on Bambu Lab A1",
            "Final production print & post-processing",
        ]
        cy = bm - 17.5
        for st in preset_steps:
            draw_checkbox(c, rx + 10, cy - 1.0, 8.0, cat.primary)
            c.setFillColor(INK_SOFT)
            c.setFont(FONT_SANS_MED, 7.2)
            c.drawString(rx + 23, cy + 0.5, st)
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.35)
            c.line(rx + 23, cy - 3.5, rx + right_w - 10, cy - 3.5)
            cy -= 17.5
        # 3 custom extra milestone lines
        draw_lined_area(c, rx + 10, my + 6, right_w - 20, cy - my + 2, step=17.5, checkboxes=True)

        # Right bottom: Iteration & Slicer Fit-Test Log
        lh = my - 8.0 - CONTENT_BOTTOM
        bl = draw_section_card(c, rx, CONTENT_BOTTOM, right_w, lh, "ITERATION & SLICER FIT-TEST LOG", cat.primary, cat.pale)
        draw_table(
            c,
            rx + 6,
            CONTENT_BOTTOM + 6,
            right_w - 12,
            bl - CONTENT_BOTTOM - 11,
            headers=[("VER", 0.12), ("LAYER / WALLS / INFILL", 0.34), ("FIT RESULT & TWEAKS", 0.54)],
            num_rows=9,
            accent=cat.primary,
            header_bg=cat.pale,
            header_h=16.0,
        )

    elif cat.key == "electronics":
        # Left top: BOM & Parts Procurement
        t_h = 192.0
        ty = body_top - t_h
        bt = draw_section_card(c, CONTENT_LEFT, ty, left_w, t_h, "BOM & PARTS PROCUREMENT", cat.primary, cat.pale)
        draw_table(
            c,
            CONTENT_LEFT + 6,
            ty + 6,
            left_w - 12,
            bt - ty - 11,
            headers=[("PART / COMPONENT", 0.40), ("QTY", 0.10), ("HAVE", 0.10), ("ORD", 0.10), ("GOT", 0.10), ("COST", 0.20)],
            num_rows=8,
            accent=cat.primary,
            header_bg=cat.pale,
            header_h=16.0,
            checkbox_cols=[2, 3, 4],
        )
        # Left bottom: Pinout / Schematic / Wiring Grid
        sh = ty - 8.0 - CONTENT_BOTTOM
        bs = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, left_w, sh, "PINOUT, WIRING & SCHEMATIC SKETCH", cat.primary, cat.pale)
        draw_square_grid(c, CONTENT_LEFT + 5, CONTENT_BOTTOM + 5, left_w - 10, bs - CONTENT_BOTTOM - 9)

        # Right top: Milestones Checklist
        m_h = 166.0
        my = body_top - m_h
        bm = draw_section_card(c, rx, my, right_w, m_h, "HARDWARE & FIRMWARE MILESTONES", cat.primary, cat.pale)
        draw_lined_area(c, rx + 10, my + 8, right_w - 20, bm - my - 13, step=18.0, checkboxes=True)

        # Right bottom: Bring-up & Debug Log
        lh = my - 8.0 - CONTENT_BOTTOM
        bl = draw_section_card(c, rx, CONTENT_BOTTOM, right_w, lh, "BRING-UP, MEASUREMENTS & DEBUG LOG", cat.primary, cat.pale)
        draw_table(
            c,
            rx + 6,
            CONTENT_BOTTOM + 6,
            right_w - 12,
            bl - CONTENT_BOTTOM - 11,
            headers=[("DATE", 0.16), ("RAIL / SIGNAL / MODULE", 0.34), ("ISSUE / FIX", 0.50)],
            num_rows=9,
            accent=cat.primary,
            header_bg=cat.pale,
            header_h=16.0,
        )

    elif cat.key == "coding":
        # Left top: Problem & MVP Scope
        p_h = 136.0
        py = body_top - p_h
        bp = draw_section_card(c, CONTENT_LEFT, py, left_w, p_h, "PROBLEM STATEMENT & MVP SCOPE", cat.primary, cat.pale)
        draw_dot_grid(c, CONTENT_LEFT + 6, py + 6, left_w - 12, bp - py - 10)

        # Left bottom: Architecture / Data-flow Grid
        ah = py - 8.0 - CONTENT_BOTTOM
        ba = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, left_w, ah, "ARCHITECTURE, API & DATA-FLOW SKETCH", cat.primary, cat.pale)
        draw_square_grid(c, CONTENT_LEFT + 5, CONTENT_BOTTOM + 5, left_w - 10, ba - CONTENT_BOTTOM - 9)

        # Right top: Sprint & Feature Tasks
        m_h = 218.0
        my = body_top - m_h
        bm = draw_section_card(c, rx, my, right_w, m_h, "SPRINT TASKS & FEATURE CHECKLIST", cat.primary, cat.pale)
        draw_table(
            c,
            rx + 6,
            my + 6,
            right_w - 12,
            bm - my - 11,
            headers=[("FEATURE / TASK", 0.64), ("DOING", 0.12), ("TEST", 0.12), ("DONE", 0.12)],
            num_rows=9,
            accent=cat.primary,
            header_bg=cat.pale,
            header_h=16.0,
            checkbox_cols=[1, 2, 3],
        )

        # Right bottom: Bugs, Decisions & Tech Debt
        lh = my - 8.0 - CONTENT_BOTTOM
        bl = draw_section_card(c, rx, CONTENT_BOTTOM, right_w, lh, "BUGS, DECISIONS & TECH DEBT LOG", cat.primary, cat.pale)
        draw_dot_grid(c, rx + 6, CONTENT_BOTTOM + 6, right_w - 12, bl - CONTENT_BOTTOM - 10)

    elif cat.key == "household":
        # Left top: Materials / Shopping & Budget
        t_h = 192.0
        ty = body_top - t_h
        bt = draw_section_card(c, CONTENT_LEFT, ty, left_w, t_h, "MATERIALS, TOOLS & SHOPPING LIST", cat.primary, cat.pale)
        draw_table(
            c,
            CONTENT_LEFT + 6,
            ty + 6,
            left_w - 12,
            bt - ty - 11,
            headers=[("ITEM / MATERIAL", 0.38), ("STORE", 0.20), ("QTY", 0.10), ("COST", 0.20), ("GOT", 0.12)],
            num_rows=8,
            accent=cat.primary,
            header_bg=cat.pale,
            header_h=16.0,
            checkbox_cols=[4],
        )
        # Left bottom: Dimensions / Floorplan Sketch
        sh = ty - 8.0 - CONTENT_BOTTOM
        bs = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, left_w, sh, "DIMENSIONS & LAYOUT SKETCH", cat.primary, cat.pale)
        draw_square_grid(c, CONTENT_LEFT + 5, CONTENT_BOTTOM + 5, left_w - 10, bs - CONTENT_BOTTOM - 9)

        # Right top: Step-by-Step Execution
        m_h = 224.0
        my = body_top - m_h
        bm = draw_section_card(c, rx, my, right_w, m_h, "EXECUTION STEPS (PREP → BUILD / INSTALL → FINISH)", cat.primary, cat.pale)
        draw_lined_area(c, rx + 10, my + 8, right_w - 20, bm - my - 13, step=18.5, checkboxes=True)

        # Right bottom: Notes / Maintenance / Vendors
        lh = my - 8.0 - CONTENT_BOTTOM
        bl = draw_section_card(c, rx, CONTENT_BOTTOM, right_w, lh, "NOTES, VENDORS & MAINTENANCE REMINDERS", cat.primary, cat.pale)
        draw_dot_grid(c, rx + 6, CONTENT_BOTTOM + 6, right_w - 12, bl - CONTENT_BOTTOM - 10)

    else:  # website
        # Left top: Wireframe / Sitemap Sketch with subtle browser dots
        wf_h = 266.0
        wy = body_top - wf_h
        bw = draw_section_card(c, CONTENT_LEFT, wy, left_w, wf_h, "SITEMAP & WIREFRAME SKETCH", cat.primary, cat.pale)
        # Subtle browser chrome dots in top-right of wireframe header
        for di in range(3):
            c.setFillColor(cat.soft)
            c.circle(CONTENT_LEFT + left_w - 28.0 + di * 8.0, wy + wf_h - 9.5, 2.3, fill=1, stroke=0)
        draw_square_grid(c, CONTENT_LEFT + 5, wy + 5, left_w - 10, bw - wy - 9)

        # Left bottom: Design Tokens & Assets
        dh = wy - 8.0 - CONTENT_BOTTOM
        bd = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, left_w, dh, "DESIGN TOKENS, ASSETS & COPY NOTES", cat.primary, cat.pale)
        draw_dot_grid(c, CONTENT_LEFT + 6, CONTENT_BOTTOM + 6, left_w - 12, bd - CONTENT_BOTTOM - 10)

        # Right top: Pages & Feature Checklist
        m_h = 220.0
        my = body_top - m_h
        bm = draw_section_card(c, rx, my, right_w, m_h, "PAGES, FEATURES & CONTENT CHECKLIST", cat.primary, cat.pale)
        draw_lined_area(c, rx + 10, my + 8, right_w - 20, bm - my - 13, step=18.0, checkboxes=True)

        # Right bottom: Launch QA & Iteration Log
        lh = my - 8.0 - CONTENT_BOTTOM
        bl = draw_section_card(c, rx, CONTENT_BOTTOM, right_w, lh, "LAUNCH QA & ITERATION LOG", cat.primary, cat.pale)
        qa_checks = ["Mobile & Tablet", "SEO / OG Tags", "Performance", "SSL / Domain", "Analytics"]
        qx = rx + 10.0
        qy = bl - 15.0
        for q_lbl in qa_checks:
            draw_checkbox(c, qx, qy, 7.2, cat.primary)
            c.setFillColor(INK_SOFT)
            c.setFont(FONT_SANS_SEMI, 6.2)
            c.drawString(qx + 10.0, qy + 1.2, q_lbl)
            qx += 70.0
        c.setStrokeColor(LINE_LIGHT)
        c.line(rx + 8, qy - 5.0, rx + right_w - 8, qy - 5.0)
        draw_dot_grid(c, rx + 6, CONTENT_BOTTOM + 6, right_w - 12, qy - 8.0 - CONTENT_BOTTOM)

    c.showPage()


def draw_project_p2(c: Canvas, reg: PageRegistry, cat: ProjectCategory, num: int) -> None:
    begin_page(c, reg, f"proj:{cat.key}:{num:02d}:p2")
    y_top = _draw_project_header_banner(c, reg, cat, num, page_num=2)

    # Top 60%: Full Engineering 5mm Square Grid | Bottom 40%: 5mm Dot Grid Build Notes
    total_h = y_top - CONTENT_BOTTOM
    grid_h = total_h * 0.59
    dot_h = total_h - grid_h - 8.0

    gy = y_top - grid_h
    bg = draw_section_card(c, CONTENT_LEFT, gy, CONTENT_W, grid_h, "TECHNICAL SKETCHES, DIAGRAMS & MEASUREMENTS", cat.primary, cat.pale)
    draw_square_grid(c, CONTENT_LEFT + 5, gy + 5, CONTENT_W - 10, bg - gy - 9, step=GRID_STEP)

    bd = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, CONTENT_W, dot_h, "BUILD LOG, TROUBLESHOOTING & IDEAS", cat.primary, cat.pale)
    draw_dot_grid(c, CONTENT_LEFT + 5, CONTENT_BOTTOM + 5, CONTENT_W - 10, bd - CONTENT_BOTTOM - 9, step=GRID_STEP)

    c.showPage()
