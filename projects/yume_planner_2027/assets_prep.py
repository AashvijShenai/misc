"""Process all seasonal botanicals & 24 whimsical character doodles into seamless transparent PNG assets."""

import math
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw

from config import ALL_DAILY_DOODLES, ASSETS_DIR, PAPER_HEX, PREVIEWS_DIR

BRAIN_DIR = Path("/usr/local/google/home/aashvij/.gemini/jetski/brain/bc38352b-4235-46a4-8494-92bfe10c48ef")

BOTANICAL_PREFIXES: Dict[str, str] = {
    "cover_art.png": "cover_art_",
    "month_01_jan.png": "month_01_jan_",
    "month_02_feb.png": "month_02_feb_",
    "month_03_mar.png": "month_03_mar_",
    "month_04_apr.png": "month_04_apr_",
    "month_05_may.png": "month_05_may_",
    "month_06_jun.png": "month_06_jun_",
    "month_07_jul.png": "month_07_jul_",
    "month_08_aug.png": "month_08_aug_",
    "month_09_sep.png": "month_09_sep_",
    "month_10_oct.png": "month_10_oct_",
    "month_11_nov.png": "month_11_nov_",
    "month_12_dec.png": "month_12_dec_",
}


def find_latest(prefix: str) -> Path:
    matches = sorted(BRAIN_DIR.glob(f"{prefix}*.jpg"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not matches:
        raise FileNotFoundError(f"No source image matching {prefix}*.jpg in {BRAIN_DIR}")
    return matches[0]


def sample_corner_bg(im: Image.Image) -> Tuple[float, float, float]:
    w, h = im.size
    pts = [
        (5, 5), (w - 6, 5), (5, h - 6), (w - 6, h - 6),
        (w // 2, 5), (w // 2, h - 6), (5, h // 2), (w - 6, h // 2),
    ]
    pixels = [im.getpixel(p)[:3] for p in pts]
    pixels.sort(key=lambda rgb: rgb[0] + rgb[1] + rgb[2], reverse=True)
    top = pixels[:4]
    return (
        sum(p[0] for p in top) / len(top),
        sum(p[1] for p in top) / len(top),
        sum(p[2] for p in top) / len(top),
    )


def key_to_transparent(im: Image.Image, target_w: int, crop_tight: bool = True) -> Image.Image:
    """Convert flat warm cream paper background to smooth alpha transparency."""
    rgb = im.convert("RGB")
    bg_r, bg_g, bg_b = sample_corner_bg(rgb)
    w, h = rgb.size
    src = rgb.load()
    out = Image.new("RGBA", (w, h))
    dst = out.load()

    low_d = 10.0
    high_d = 38.0
    span = high_d - low_d

    for y in range(h):
        for x in range(w):
            r, g, b = src[x, y]
            dr = r - bg_r
            dg = g - bg_g
            db = b - bg_b
            dist = math.sqrt(dr * dr + dg * dg + db * db)
            if dist <= low_d:
                alpha = 0
            elif dist >= high_d:
                alpha = 255
            else:
                t = (dist - low_d) / span
                alpha = int(round(255 * (t * t * (3.0 - 2.0 * t))))
            dst[x, y] = (r, g, b, alpha)

    if crop_tight:
        bbox = out.getbbox()
        if bbox:
            pad = 10
            x0 = max(0, bbox[0] - pad)
            y0 = max(0, bbox[1] - pad)
            x1 = min(w, bbox[2] + pad)
            y1 = min(h, bbox[3] + pad)
            out = out.crop((x0, y0, x1, y1))

    cw, ch = out.size
    if cw > target_w:
        nh = max(1, int(round(ch * (target_w / cw))))
        out = out.resize((target_w, nh), Image.Resampling.LANCZOS)
    return out


def make_watermark(rgba: Image.Image, opacity: float = 0.42, max_w: int = 200) -> Image.Image:
    wm = rgba.copy()
    r, g, b, a = wm.split()
    a = a.point(lambda v: int(v * opacity))
    wm = Image.merge("RGBA", (r, g, b, a))
    if wm.size[0] > max_w:
        wm = wm.resize((max_w, max(1, int(round(wm.size[1] * (max_w / wm.size[0]))))), Image.Resampling.LANCZOS)
    return wm


def process_doodles_only() -> None:
    """Process all 24 whimsical character doodles and render a 6x4 contact sheet."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)

    processed: List[Tuple[str, Image.Image]] = []
    for fname in ALL_DAILY_DOODLES:
        stem = fname.replace(".png", "")
        src_path = find_latest(f"{stem}_")
        im = Image.open(src_path)
        rgba = key_to_transparent(im, target_w=340, crop_tight=True)
        out_path = ASSETS_DIR / fname
        rgba.save(out_path, format="PNG", optimize=True)

        wm = make_watermark(rgba, opacity=0.45, max_w=200)
        wm.save(ASSETS_DIR / fname.replace(".png", "_wm.png"), format="PNG", optimize=True)
        print(f"Processed {fname:24s} -> {rgba.size[0]}x{rgba.size[1]} ({out_path.stat().st_size/1024:.1f} KB)")
        processed.append((fname, rgba))

    # Build 6x4 contact sheet on exact #F7F5F0 warm paper
    bg_rgb = tuple(int(PAPER_HEX[i : i + 2], 16) for i in (1, 3, 5))
    cols, rows = 6, 4
    tile_w, tile_h = 240, 210
    sheet = Image.new("RGB", (cols * tile_w, rows * tile_h), bg_rgb)
    draw = ImageDraw.Draw(sheet)

    for idx, (name, rgba) in enumerate(processed):
        r = idx // cols
        c = idx % cols
        tx, ty = c * tile_w, r * tile_h
        draw.rectangle([tx + 3, ty + 3, tx + tile_w - 4, ty + tile_h - 4], outline=(228, 223, 214), width=1)
        thumb = rgba.copy()
        thumb.thumbnail((tile_w - 22, tile_h - 38), Image.Resampling.LANCZOS)
        ox = tx + (tile_w - thumb.size[0]) // 2
        oy = ty + (tile_h - 22 - thumb.size[1]) // 2 + 4
        sheet.paste(thumb, (ox, oy), thumb)
        draw.text((tx + 10, ty + tile_h - 20), name.replace("doodle_", "").replace(".png", ""), fill=(87, 82, 76))

    sheet_path = PREVIEWS_DIR / "doodles_contact_sheet.png"
    sheet.save(sheet_path)
    print(f"Saved 24-doodle contact sheet -> {sheet_path}")


if __name__ == "__main__":
    process_doodles_only()
