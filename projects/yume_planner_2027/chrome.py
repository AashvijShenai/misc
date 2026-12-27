"""Shared visual primitives, chrome, grids, progress bars, and cached image loader."""

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from reportlab.lib.colors import Color, HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from config import (
    ASSETS_DIR,
    CARD_BG,
    CARD_TINT,
    CONTENT_BOTTOM,
    CONTENT_H,
    CONTENT_LEFT,
    CONTENT_RIGHT,
    CONTENT_TOP,
    CONTENT_W,
    DOT_COLOR,
    FONT_SANS,
    FONT_SANS_BOLD,
    FONT_SANS_ITALIC,
    FONT_SANS_LIGHT,
    FONT_SANS_MED,
    FONT_SANS_SEMI,
    FONT_SERIF,
    FONT_SERIF_BOLD,
    GRID_LINE,
    GRID_STEP,
    INK,
    INK_FAINT,
    INK_MUTED,
    INK_SOFT,
    LINE_LIGHT,
    LINE_STRONG,
    MONTH_THEMES,
    NEUTRAL_PRIMARY,
    NEUTRAL_SOFT,
    NUM_SECRET_SECTIONS,
    PAGE_H,
    PAGE_W,
    PAPER,
    RIGHT_RAIL_BOTTOM,
    RIGHT_RAIL_TOP,
    RIGHT_RAIL_W,
    RIGHT_RAIL_X,
    SECRET_BAR_H,
    SECRET_BAR_LEFT,
    SECRET_BAR_RIGHT,
    SECRET_BAR_Y,
    SECRET_TAB_COLORS,
    TOP_BAR_H,
    TOP_BAR_Y,
    TOP_DIVIDER_Y,
    WHITE,
)
from page_registry import PageRegistry

# Cache ImageReader objects by path so ReportLab embeds each image XObject ONCE
_IMAGE_CACHE: Dict[str, Optional[ImageReader]] = {}


def get_image(filename: str) -> Optional[ImageReader]:
    """Load and cache an asset image from ASSETS_DIR (reused as single PDF XObject)."""
    if filename in _IMAGE_CACHE:
        return _IMAGE_CACHE[filename]
    path = ASSETS_DIR / filename
    if path.exists():
        reader = ImageReader(str(path))
        _IMAGE_CACHE[filename] = reader
        return reader
    _IMAGE_CACHE[filename] = None
    return None


def draw_doodle(
    c: Canvas,
    filename: str,
    x: float,
    y: float,
    max_w: float,
    max_h: float,
    align_x: str = "right",
    align_y: str = "bottom",
) -> None:
    """Place a transparent whimsical doodle neatly fitted inside (x, y, max_w, max_h)."""
    img = get_image(filename)
    if img is None:
        return
    iw, ih = img.getSize()
    scale = min(max_w / iw, max_h / ih)
    dw, dh = iw * scale, ih * scale
    if align_x == "right":
        dx = x + max_w - dw
    elif align_x == "center":
        dx = x + (max_w - dw) / 2.0
    else:
        dx = x
    if align_y == "top":
        dy = y + max_h - dh
    elif align_y == "center":
        dy = y + (max_h - dh) / 2.0
    else:
        dy = y
    c.drawImage(img, dx, dy, width=dw, height=dh, mask="auto", preserveAspectRatio=True)


def add_link(c: Canvas, rect: Tuple[float, float, float, float], reg: PageRegistry, target_key: str) -> None:
    """Create a validated internal PDF GoTo hyperlink annotation."""
    x1, y1, x2, y2 = rect
    # Clamp strictly inside page bounds and guarantee positive area
    x1 = max(0.0, min(PAGE_W, x1))
    x2 = max(0.0, min(PAGE_W, x2))
    y1 = max(0.0, min(PAGE_H, y1))
    y2 = max(0.0, min(PAGE_H, y2))
    if x2 <= x1 or y2 <= y1:
        raise ValueError(f"Degenerate link rect {rect} -> {target_key}")
    c.linkRect("", reg.dest(target_key), (x1, y1, x2, y2), relative=0, thickness=0)


def begin_page(c: Canvas, reg: PageRegistry, page_key: str) -> None:
    """Register the named destination anchor and paint warm archival paper."""
    c.bookmarkPage(reg.dest(page_key), fit="Fit")
    c.setFillColor(PAPER)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)


def draw_chrome(
    c: Canvas,
    reg: PageRegistry,
    active_top: Optional[str] = None,
    active_month: Optional[int] = None,
    active_secret: Optional[int] = None,
    accent: Color = NEUTRAL_PRIMARY,
    accent_soft: Color = NEUTRAL_SOFT,
    context_pills: Optional[List[Tuple[str, Optional[str], bool]]] = None,
) -> None:
    """Draw persistent top utility bar, right month tabs, and bottom 14-slot secret bar.

    context_pills: list of (label, target_key_or_None, is_active) rendered on top-right.
    """
    # 1. Top Utility Bar (left side)
    top_tabs = [
        ("INDEX", "index", "index"),
        ("2027", "yearly", "yearly"),
        ("PROJECTS", "projects", "projects"),
        ("HEALTH", "health", "health"),
        ("TRIPS", "trips", "trips"),
        ("JOURNAL", "journal", "journal"),
        ("TEMPLATES", "templates", "templates"),
    ]
    x = 18.0
    gap = 5.0
    for label, target_key, tag in top_tabs:
        c.setFont(FONT_SANS_BOLD if active_top == tag else FONT_SANS_MED, 7.2)
        tw = c.stringWidth(label, FONT_SANS_BOLD if active_top == tag else FONT_SANS_MED, 7.2)
        pw = max(44.0, tw + 16.0)
        is_act = active_top == tag
        if is_act:
            c.setFillColor(accent)
            c.roundRect(x, TOP_BAR_Y, pw, TOP_BAR_H, 4.0, fill=1, stroke=0)
            c.setFillColor(WHITE)
        else:
            c.setFillColor(CARD_TINT)
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.5)
            c.roundRect(x, TOP_BAR_Y, pw, TOP_BAR_H, 4.0, fill=1, stroke=1)
            c.setFillColor(INK_SOFT)
        c.drawCentredString(x + pw / 2.0, TOP_BAR_Y + 7.0, label)
        add_link(c, (x - 1, TOP_BAR_Y - 2, x + pw + 1, TOP_BAR_Y + TOP_BAR_H + 2), reg, target_key)
        x += pw + gap

    # 2. Contextual Pills (top right, aligned to CONTENT_RIGHT)
    if context_pills:
        # Measure from right to left
        pill_widths = []
        for label, target, is_act in context_pills:
            font = FONT_SANS_BOLD if is_act else FONT_SANS_MED
            tw = c.stringWidth(label, font, 7.2)
            pill_widths.append(max(30.0, tw + 14.0))
        total_w = sum(pill_widths) + 4.5 * (len(context_pills) - 1)
        cx = CONTENT_RIGHT - total_w
        for (label, target, is_act), pw in zip(context_pills, pill_widths):
            if is_act:
                c.setFillColor(accent_soft)
                c.setStrokeColor(accent)
                c.setLineWidth(0.7)
                c.roundRect(cx, TOP_BAR_Y + 0.5, pw, TOP_BAR_H - 1.0, 4.0, fill=1, stroke=1)
                c.setFillColor(accent)
                c.setFont(FONT_SANS_BOLD, 7.2)
            elif target is not None:
                c.setFillColor(CARD_BG)
                c.setStrokeColor(LINE_LIGHT)
                c.setLineWidth(0.5)
                c.roundRect(cx, TOP_BAR_Y + 0.5, pw, TOP_BAR_H - 1.0, 4.0, fill=1, stroke=1)
                c.setFillColor(INK_SOFT)
                c.setFont(FONT_SANS_MED, 7.2)
            else:
                c.setFillColor(INK_FAINT)
                c.setFont(FONT_SANS_MED, 7.2)
            c.drawCentredString(cx + pw / 2.0, TOP_BAR_Y + 7.0, label)
            if target is not None:
                add_link(c, (cx - 1, TOP_BAR_Y - 2, cx + pw + 1, TOP_BAR_Y + TOP_BAR_H + 2), reg, target)
            cx += pw + 4.5

    # Subtle hairline under top bar
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.6)
    c.line(18.0, TOP_DIVIDER_Y, CONTENT_RIGHT, TOP_DIVIDER_Y)

    # 3. Right-Side Vertical Month Tab Rail (JAN top -> DEC bottom)
    rail_h = RIGHT_RAIL_TOP - RIGHT_RAIL_BOTTOM
    slot_h = rail_h / 12.0
    for idx in range(12):
        m = idx + 1
        theme = MONTH_THEMES[m]
        ty_top = RIGHT_RAIL_TOP - idx * slot_h
        ty_bot = ty_top - slot_h + 2.2
        th = ty_top - ty_bot
        is_act = active_month == m
        tx = RIGHT_RAIL_X - (3.0 if is_act else 0.0)
        tw = RIGHT_RAIL_W + (3.0 if is_act else 0.0)

        if is_act:
            c.setFillColor(theme.primary)
            c.roundRect(tx, ty_bot, tw, th, 3.0, fill=1, stroke=0)
            c.setFillColor(WHITE)
            font_name = FONT_SANS_BOLD
        else:
            c.setFillColor(theme.soft)
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.4)
            c.roundRect(tx, ty_bot, tw, th, 3.0, fill=1, stroke=1)
            c.setFillColor(theme.primary)
            font_name = FONT_SANS_SEMI

        # Rotate label neatly vertically (reading bottom-to-top) or crisp horizontal 3-letter abbr
        c.setFont(font_name, 6.7)
        c.drawCentredString(tx + tw / 2.0, ty_bot + th / 2.0 - 2.4, theme.abbr)
        add_link(c, (RIGHT_RAIL_X - 4.0, ty_bot - 1.0, PAGE_W - 1.0, ty_top + 1.0), reg, f"month:{m:02d}")

    # 4. Bottom Secret Bar (14 subtle plain-section tabs)
    bar_total_w = SECRET_BAR_RIGHT - SECRET_BAR_LEFT
    seg_step = bar_total_w / NUM_SECRET_SECTIONS
    seg_gap = 3.0
    for s in range(1, NUM_SECRET_SECTIONS + 1):
        sx = SECRET_BAR_LEFT + (s - 1) * seg_step
        sw = seg_step - seg_gap
        fill_hex, text_hex = SECRET_TAB_COLORS[(s - 1) % len(SECRET_TAB_COLORS)]
        is_act = active_secret == s

        if is_act:
            c.setFillColor(HexColor(text_hex))
            c.roundRect(sx, SECRET_BAR_Y, sw, SECRET_BAR_H + 2.5, 3.0, fill=1, stroke=0)
            c.setFillColor(WHITE)
            c.setFont(FONT_SANS_BOLD, 6.6)
        else:
            c.setFillColor(HexColor(fill_hex))
            c.roundRect(sx, SECRET_BAR_Y, sw, SECRET_BAR_H - 1.0, 2.8, fill=1, stroke=0)
            c.setFillColor(HexColor(text_hex))
            c.setFont(FONT_SANS_MED, 6.4)
        c.drawCentredString(sx + sw / 2.0, SECRET_BAR_Y + 5.2, f"{s:02d}")
        add_link(c, (sx - 1.0, 1.0, sx + sw + 1.0, SECRET_BAR_Y + SECRET_BAR_H + 4.0), reg, f"secret:{s:02d}:p1")


# ---------------------------------------------------------------------------
# Reusable Drawing Helpers
# ---------------------------------------------------------------------------

def draw_square_grid(
    c: Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    step: float = GRID_STEP,
    color: Color = GRID_LINE,
    line_width: float = 0.35,
    border: bool = False,
    border_color: Color = LINE_LIGHT,
) -> None:
    """Draw a crisp 5mm-feel square grid batched into a single vector PDF path."""
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(line_width)
    p = c.beginPath()
    # Vertical lines
    cx = x + step
    while cx < x + w - 1.0:
        p.moveTo(cx, y)
        p.lineTo(cx, y + h)
        cx += step
    # Horizontal lines (aligned from top downward so top writing rows feel uniform)
    cy = y + h - step
    while cy > y + 1.0:
        p.moveTo(x, cy)
        p.lineTo(x + w, cy)
        cy -= step
    c.drawPath(p, stroke=1, fill=0)
    if border:
        c.setStrokeColor(border_color)
        c.setLineWidth(0.6)
        c.rect(x, y, w, h, fill=0, stroke=1)
    c.restoreState()


def draw_dot_grid(
    c: Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    step: float = GRID_STEP,
    color: Color = DOT_COLOR,
    radius: float = 0.65,
) -> None:
    """Draw a serene dot grid using round-cap dashed vector lines (~50x smaller PDF & faster in Notability)."""
    c.saveState()
    c.setStrokeColor(color)
    c.setLineCap(1)  # Round cap -> crisp perfect vector circles
    c.setLineWidth(radius * 2.15)
    c.setDash([0.05, step - 0.05])
    x0 = x + step * 0.75
    x1 = x + w - 4.0
    if x1 > x0:
        p = c.beginPath()
        cy = y + h - step * 0.75
        while cy >= y + 4.0:
            p.moveTo(x0, cy)
            p.lineTo(x1, cy)
            cy -= step
        c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def draw_lined_area(
    c: Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    step: float = 18.0,
    color: Color = LINE_LIGHT,
    checkboxes: bool = False,
    checkbox_color: Color = LINE_STRONG,
) -> None:
    """Draw clean horizontal writing lines (optionally with left checkboxes)."""
    c.saveState()
    cy = y + h - step
    while cy >= y + 2.0:
        c.setStrokeColor(color)
        c.setLineWidth(0.45)
        line_x = x + (14.0 if checkboxes else 0.0)
        c.line(line_x, cy, x + w, cy)
        if checkboxes:
            c.setStrokeColor(checkbox_color)
            c.setLineWidth(0.65)
            c.roundRect(x + 1.5, cy + 2.2, 8.0, 8.0, 1.5, fill=0, stroke=1)
        cy -= step
    c.restoreState()


def draw_progress_bar(
    c: Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    segments: int = 10,
    accent: Color = NEUTRAL_PRIMARY,
    soft: Color = NEUTRAL_SOFT,
    show_ticks: bool = False,
) -> None:
    """Draw a fillable segmented progress bar designed for Notability highlighter fill."""
    c.saveState()
    gap = 1.6 if segments <= 12 else 1.2
    seg_w = (w - gap * (segments - 1)) / segments
    c.setStrokeColor(accent)
    c.setLineWidth(0.55)
    for i in range(segments):
        sx = x + i * (seg_w + gap)
        # Subtle alternation at quartile boundaries for easy visual scanning
        c.setFillColor(CARD_BG)
        c.roundRect(sx, y, seg_w, h, 1.5, fill=1, stroke=1)
    if show_ticks:
        c.setFont(FONT_SANS, 5.6)
        c.setFillColor(INK_FAINT)
        for pct, frac in [("0%", 0.0), ("25%", 0.25), ("50%", 0.5), ("75%", 0.75), ("100%", 1.0)]:
            tx = x + w * frac
            if frac == 0.0:
                c.drawString(tx, y - 7.5, pct)
            elif frac == 1.0:
                c.drawRightString(tx, y - 7.5, pct)
            else:
                c.drawCentredString(tx, y - 7.5, pct)
    c.restoreState()


def draw_section_card(
    c: Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str = "",
    accent: Color = NEUTRAL_PRIMARY,
    header_fill: Optional[Color] = None,
    fill: Color = CARD_BG,
    radius: float = 5.0,
) -> float:
    """Draw a clean rounded stationery card with optional header band; returns body top y."""
    c.saveState()
    c.setFillColor(fill)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.65)
    c.roundRect(x, y, w, h, radius, fill=1, stroke=1)
    body_top = y + h
    if title:
        hh = 19.0
        if header_fill is not None:
            c.setFillColor(header_fill)
            c.roundRect(x + 0.5, y + h - hh, w - 1.0, hh - 0.5, radius - 0.5, fill=1, stroke=0)
            # Square bottom corners of header
            c.rect(x + 0.5, y + h - hh, w - 1.0, 5.0, fill=1, stroke=0)
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.5)
        c.line(x, y + h - hh, x + w, y + h - hh)
        c.setFillColor(accent)
        c.setFont(FONT_SANS_BOLD, 7.6)
        c.drawString(x + 9.0, y + h - hh + 6.2, title)
        body_top = y + h - hh
    c.restoreState()
    return body_top


def draw_checkbox(c: Canvas, x: float, y: float, size: float = 8.0, color: Color = LINE_STRONG) -> None:
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(0.65)
    c.roundRect(x, y, size, size, 1.5, fill=0, stroke=1)
    c.restoreState()


def draw_table(
    c: Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    headers: List[Tuple[str, float]],
    num_rows: int,
    accent: Color,
    header_bg: Color,
    header_h: float = 18.0,
    checkbox_cols: Optional[List[int]] = None,
) -> None:
    """Draw a clean vector table with proportional column widths (weights sum to ~1.0)."""
    c.saveState()
    total_wt = sum(wt for _, wt in headers)
    col_widths = [w * (wt / total_wt) for _, wt in headers]
    checkbox_cols = checkbox_cols or []

    # Outer box
    c.setFillColor(CARD_BG)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.65)
    c.roundRect(x, y, w, h, 4.0, fill=1, stroke=1)

    # Header band
    c.setFillColor(header_bg)
    c.rect(x + 0.5, y + h - header_h, w - 1.0, header_h - 0.5, fill=1, stroke=0)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.55)
    c.line(x, y + h - header_h, x + w, y + h - header_h)

    # Column labels & vertical dividers
    cx = x
    c.setFont(FONT_SANS_BOLD, 6.8)
    for i, ((label, _), cw) in enumerate(zip(headers, col_widths)):
        c.setFillColor(accent)
        if i in checkbox_cols:
            c.drawCentredString(cx + cw / 2.0, y + h - header_h + 6.0, label)
        else:
            c.drawString(cx + 5.0, y + h - header_h + 6.0, label)
        if i > 0:
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.45)
            c.line(cx, y, cx, y + h)
        cx += cw

    # Horizontal rows
    body_h = h - header_h
    row_h = body_h / max(1, num_rows)
    for r in range(num_rows):
        ry = y + body_h - (r + 1) * row_h
        if r < num_rows - 1:
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.4)
            c.line(x, ry, x + w, ry)
        if checkbox_cols:
            cx = x
            for i, cw in enumerate(col_widths):
                if i in checkbox_cols:
                    draw_checkbox(c, cx + cw / 2.0 - 3.8, ry + row_h / 2.0 - 3.8, 7.6, LINE_STRONG)
                cx += cw

    c.restoreState()


def draw_page_header(
    c: Canvas,
    title: str,
    subtitle: str,
    accent: Color,
    art_filename: Optional[str] = None,
    right_note: Optional[str] = None,
) -> float:
    """Draw a clean editorial page header; returns y-coordinate just below header."""
    has_sub = bool(subtitle)
    y_title = CONTENT_TOP - (21.0 if has_sub else 24.0)
    c.setFillColor(INK)
    c.setFont(FONT_SERIF_BOLD, 18.0)
    c.drawString(CONTENT_LEFT, y_title, title)

    if has_sub:
        c.setFillColor(accent)
        c.setFont(FONT_SANS_SEMI, 8.0)
        c.drawString(CONTENT_LEFT, y_title - 12.5, subtitle)

    if art_filename:
        draw_doodle(c, art_filename, CONTENT_RIGHT - 130.0, CONTENT_TOP - 37.0, 130.0, 39.0, align_x="right", align_y="center")
    elif right_note:
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS_MED, 7.8)
        c.drawRightString(CONTENT_RIGHT, y_title + 2.0, right_note)

    y_rule = CONTENT_TOP - (39.0 if has_sub else 34.0)
    c.setStrokeColor(accent)
    c.setLineWidth(0.85)
    c.line(CONTENT_LEFT, y_rule, CONTENT_LEFT + 68.0, y_rule)
    c.setStrokeColor(LINE_LIGHT)
    c.setLineWidth(0.55)
    c.line(CONTENT_LEFT + 68.0, y_rule, CONTENT_RIGHT, y_rule)
    return y_rule - 8.0
