"""Automated QA audit (100% link verification + geometry check) & PNG preview renderer."""

import sys
from typing import List, Tuple

import pymupdf

from config import OUTPUT_PDF, PAGE_H, PAGE_W, PREVIEWS_DIR
from page_registry import PageRegistry


def audit_pdf() -> None:
    if not OUTPUT_PDF.exists():
        print(f"ERROR: {OUTPUT_PDF} does not exist.")
        sys.exit(1)

    reg = PageRegistry()
    doc = pymupdf.open(str(OUTPUT_PDF))
    num_pages = len(doc)
    size_mb = OUTPUT_PDF.stat().st_size / (1024 * 1024)

    print(f"Auditing {OUTPUT_PDF.name}: {num_pages} pages, {size_mb:.2f} MB")
    assert num_pages == len(reg.pages), f"Page mismatch: PDF has {num_pages}, registry has {len(reg.pages)}"

    total_links = 0
    broken_links = []
    oob_links = []
    zero_area = []

    for pno in range(num_pages):
        page = doc[pno]
        rect = page.rect
        assert abs(rect.width - PAGE_W) < 0.5 and abs(rect.height - PAGE_H) < 0.5, (
            f"Page {pno+1} size mismatch: {rect.width}x{rect.height}"
        )
        for ln in page.get_links():
            total_links += 1
            r = pymupdf.Rect(ln["from"])
            if r.width <= 0.5 or r.height <= 0.5:
                zero_area.append((pno + 1, r))
            if r.x0 < -1 or r.y0 < -1 or r.x1 > PAGE_W + 1 or r.y1 > PAGE_H + 1:
                oob_links.append((pno + 1, r))

            kind = ln.get("kind")
            if kind == pymupdf.LINK_GOTO:
                tp = ln.get("page", -1)
                if tp < 0 or tp >= num_pages:
                    broken_links.append((pno + 1, f"Bad GoTo target page {tp}"))
            else:
                broken_links.append((pno + 1, f"Unexpected link kind {kind}: {ln}"))

    # Semantic link target spot-checks (verify exact 0-based page destinations from real pages!)
    def targets_on(key: str) -> set:
        p = doc[reg.page_number(key) - 1]
        return {ln["page"] + 1 for ln in p.get_links() if ln.get("kind") == pymupdf.LINK_GOTO}

    checks = [
        ("cover", "index"),
        ("index", "yearly"),
        ("index", "projects"),
        ("index", "health_blood"),
        ("index", "trips"),
        ("index", "secret:14:p1"),
        ("yearly", "month:01"),
        ("yearly", "month:12"),
        ("yearly", "day:2027-01-01"),
        ("yearly", "day:2027-12-31"),
        ("yearly", "week:01"),
        ("month:01", "day:2027-01-15"),
        ("month:01", "week:03"),
        ("day:2027-01-01", "day:2027-01-03"),
        ("day:2027-01-01", "month:01"),
        ("day:2027-01-01", "week:01"),
        ("projects", "proj_idx:3d:2"),
        ("projects", "proj_idx:electronics:1"),
        ("proj_idx:3d:2", "proj:3d:30:p1"),
        ("proj_idx:electronics:1", "proj:electronics:10:p2"),
        ("proj:3d:01:p1", "proj:3d:01:p2"),
        ("trips", "trip:05:5"),
        ("trip:01:1", "trip:01:3"),
        ("secret:07:p1", "secret:07:p3"),
    ]
    semantic_failures = []
    for src_k, dst_k in checks:
        expected_p = reg.page_number(dst_k)
        if expected_p not in targets_on(src_k):
            semantic_failures.append((src_k, dst_k, expected_p))

    # Check PDF TOC / Outlines & SinglePage viewer layout catalog hint
    toc = doc.get_toc()
    page_layout = doc.xref_get_key(doc.pdf_catalog(), "PageLayout")
    print(f"Total internal GoTo links verified: {total_links:,}")
    print(f"PDF Outline / Bookmark entries:     {len(toc)}")
    print(f"PDF Catalog PageLayout:             {page_layout[1]}")
    print(f"Broken links:                       {len(broken_links)}")
    print(f"Zero-area links:                    {len(zero_area)}")
    print(f"Out-of-bounds links:                {len(oob_links)}")
    print(f"Semantic route check failures:      {len(semantic_failures)}")
    assert page_layout[1] == "/SinglePage", f"Expected /SinglePage, got {page_layout}"

    if broken_links or zero_area or oob_links or semantic_failures:
        for item in (broken_links + zero_area + oob_links + semantic_failures)[:15]:
            print("  FAILURE:", item)
        sys.exit(1)

    # Render representative visual inspection sheets across every section & multiple months
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    samples: List[Tuple[str, str]] = [
        ("01_cover.png", "cover"),
        ("02_index.png", "index"),
        ("03_seasonal_gallery.png", "guide"),
        ("04_yearly.png", "yearly"),
        ("05_year_review.png", "year_review"),
        ("06_month_jan.png", "month:01"),
        ("07_month_apr.png", "month:04"),
        ("08_month_oct.png", "month:10"),
        ("09_weekly_review_w01.png", "week:01"),
        ("10_daily_jan01_02.png", "day:2027-01-01"),
        ("11_daily_jul15_16.png", "day:2027-07-15"),
        ("11b_daily_dec31_end.png", "day:2027-12-31"),
        ("12_projects_hub.png", "projects"),
        ("13_proj_idx_3d.png", "proj_idx:3d:1"),
        ("13b_proj_idx_elec.png", "proj_idx:electronics:1"),
        ("14_proj_3d_p1.png", "proj:3d:01:p1"),
        ("15_proj_elec_p1.png", "proj:electronics:01:p1"),
        ("16_proj_coding_p1.png", "proj:coding:01:p1"),
        ("17_proj_house_p1.png", "proj:household:01:p1"),
        ("18_proj_web_p1.png", "proj:website:01:p1"),
        ("19_health_hub.png", "health"),
        ("20_health_blood.png", "health_blood"),
        ("21_health_habits.png", "health_habits:1"),
        ("22_trips_index.png", "trips"),
        ("23_trip_p1_cellular.png", "trip:01:1"),
        ("24_trip_p2_booking.png", "trip:01:2"),
        ("25_trip_p3_budget.png", "trip:01:3"),
        ("26_trip_p5_packing.png", "trip:01:5"),
        ("27_secret_plain.png", "secret:01:p1"),
        ("28_templates.png", "templates"),
    ]
    mat = pymupdf.Matrix(1.5, 1.5)
    for fname, key in samples:
        pno = reg.page_number(key) - 1
        pix = doc[pno].get_pixmap(matrix=mat, alpha=False)
        pix.save(str(PREVIEWS_DIR / fname))
    print(f"Rendered {len(samples)} visual previews to {PREVIEWS_DIR}")
    doc.close()


if __name__ == "__main__":
    audit_pdf()
