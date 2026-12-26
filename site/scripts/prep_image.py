#!/usr/bin/env python3
"""
Prepare product photos for the storefront:
  1. Applies EXIF rotation so portrait phone shots stay upright.
  2. Strips ALL EXIF, GPS, and camera metadata.
  3. Resizes proportionally to max edge (default 1600px).
  4. Saves compressed WebP into site/public/assets/media/<slug>/<name>.webp.

Usage:
  python3 site/scripts/prep_image.py photo.jpg --slug rotating-organizer --name main
"""

import argparse
from pathlib import Path
import re
import sys

try:
    from PIL import Image, ImageOps
except ImportError:
    print("Error: Pillow is required. Install with: pip install Pillow", file=sys.stderr)
    sys.exit(1)

REPO_SITE_MEDIA = Path(__file__).resolve().parents[1] / "public" / "assets" / "media"


def clean_token(val: str) -> str:
    cleaned = re.sub(r"[^a-z0-9-]+", "-", val.strip().lower()).strip("-")
    if not cleaned:
        raise ValueError(f"Invalid identifier: {val!r}")
    return cleaned


def prep_image(src_path: Path, slug: str, name: str, max_px: int, quality: int) -> Path:
    safe_slug = clean_token(slug)
    safe_name = clean_token(name)

    out_dir = REPO_SITE_MEDIA / safe_slug
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{safe_name}.webp"

    with Image.open(src_path) as img:
        # Bake orientation into pixel data before dropping EXIF completely
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")

        # Create clean pixel copy with zero metadata/EXIF/ICC chunks
        clean_img = Image.new(img.mode, img.size)
        clean_img.paste(img)
        clean_img.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
        clean_img.save(out_path, format="WEBP", quality=quality, method=6)

    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Optimize & EXIF-strip a product photo to WebP.")
    parser.add_argument("input", type=Path, help="Path to source image (.jpg, .png, .webp)")
    parser.add_argument("--slug", required=True, help="Product slug (e.g. rotating-organizer)")
    parser.add_argument("--name", default="main", help="Output filename stem (e.g. main, night, detail-1)")
    parser.add_argument("--max-px", type=int, default=1600, help="Maximum width/height in pixels (default 1600)")
    parser.add_argument("--quality", type=int, default=84, help="WebP quality 1-100 (default 84)")
    args = parser.parse_args()

    if not args.input.is_file():
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    out_path = prep_image(args.input, args.slug, args.name, args.max_px, args.quality)
    rel_url = f"/assets/media/{clean_token(args.slug)}/{out_path.name}"
    size_kb = out_path.stat().st_size / 1024
    print(f"Saved: {out_path} ({size_kb:.1f} KB, EXIF stripped)")
    print(f'Catalog media entry: {{ "src": "{rel_url}", "alt": "Describe photo", "role": "primary" }}')


if __name__ == "__main__":
    main()
