"""Trip Planner section: Master Index + 5 Complete 5-Page Trip Dossiers."""

from typing import List, Tuple

from reportlab.pdfgen.canvas import Canvas

from chrome import (
    add_link,
    begin_page,
    draw_checkbox,
    draw_chrome,
    draw_dot_grid,
    draw_lined_area,
    draw_page_header,
    draw_progress_bar,
    draw_section_card,
    draw_table,
)
from config import (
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
    FONT_SERIF_BOLD,
    INK,
    INK_FAINT,
    INK_MUTED,
    INK_SOFT,
    LINE_LIGHT,
    LINE_STRONG,
    MONTH_THEMES,
    NUM_TRIPS,
    PAPER,
    TRIPS_PRIMARY,
    TRIPS_SOFT,
    WHITE,
    YEAR,
)
from page_registry import PageRegistry

TRIPS_PALE = MONTH_THEMES[7].pale


def _trip_subtabs(t: int, active_p: int) -> List[Tuple[str, str, bool]]:
    return [
        ("← Trips", "trips", False),
        ("1 Overview", f"trip:{t:02d}:1", active_p == 1),
        ("2 Booking", f"trip:{t:02d}:2", active_p == 2),
        ("3 Budget/FX", f"trip:{t:02d}:3", active_p == 3),
        ("4 Itinerary", f"trip:{t:02d}:4", active_p == 4),
        ("5 Packing", f"trip:{t:02d}:5", active_p == 5),
    ]


def draw_trips_index(c: Canvas, reg: PageRegistry) -> None:
    begin_page(c, reg, "trips")
    draw_chrome(
        c,
        reg,
        active_top="trips",
        accent=TRIPS_PRIMARY,
        accent_soft=TRIPS_SOFT,
        context_pills=[(f"Trip {t}", f"trip:{t:02d}:1", False) for t in range(1, NUM_TRIPS + 1)],
    )
    y_top = draw_page_header(
        c,
        f"Trip Planner · {YEAR}",
        "5 Trip Dossiers: Overview & Cellular · Booking Timeline · Budget & FX · Itinerary · Packing",
        TRIPS_PRIMARY,
        art_filename="doodle_travel.png",
    )

    # 5 Trip Dossier Cards stacked neatly + Travel Profile Card at bottom
    prof_h = 84.0
    cards_area = y_top - (CONTENT_BOTTOM + prof_h + 10.0)
    gap = 7.0
    card_h = (cards_area - (NUM_TRIPS - 1) * gap) / NUM_TRIPS
    trip_themes = [MONTH_THEMES[7], MONTH_THEMES[3], MONTH_THEMES[9], MONTH_THEMES[5], MONTH_THEMES[1]]

    for t in range(1, NUM_TRIPS + 1):
        theme = trip_themes[(t - 1) % len(trip_themes)]
        cy = y_top - t * card_h - (t - 1) * gap
        c.setFillColor(CARD_BG)
        c.setStrokeColor(theme.soft)
        c.setLineWidth(0.75)
        c.roundRect(CONTENT_LEFT, cy, CONTENT_W, card_h, 5.0, fill=1, stroke=1)

        # Left color badge
        c.setFillColor(theme.primary)
        c.roundRect(CONTENT_LEFT, cy, 56.0, card_h, 5.0, fill=1, stroke=0)
        c.rect(CONTENT_LEFT + 50.0, cy, 6.0, card_h, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont(FONT_SANS_BOLD, 6.8)
        c.drawCentredString(CONTENT_LEFT + 28.0, cy + card_h / 2.0 + 4.0, "TRIP")
        c.setFont(FONT_SERIF_BOLD, 15.0)
        c.drawCentredString(CONTENT_LEFT + 28.0, cy + card_h / 2.0 - 11.0, f"0{t}")
        add_link(c, (CONTENT_LEFT, cy, CONTENT_LEFT + 56.0, cy + card_h), reg, f"trip:{t:02d}:1")

        # Middle writable fields: Destination, Dates, Budget, Progress Bar
        mx = CONTENT_LEFT + 66.0
        c.setFillColor(INK_FAINT)
        c.setFont(FONT_SANS_BOLD, 6.0)
        c.drawString(mx, cy + card_h - 12.0, "DESTINATION")
        c.drawString(mx + 210.0, cy + card_h - 12.0, "DATES")
        c.drawString(mx + 336.0, cy + card_h - 12.0, "BUDGET EST")
        c.setStrokeColor(LINE_LIGHT)
        c.setLineWidth(0.45)
        c.line(mx, cy + card_h - 28.0, mx + 200.0, cy + card_h - 28.0)
        c.line(mx + 210.0, cy + card_h - 28.0, mx + 326.0, cy + card_h - 28.0)
        c.line(mx + 336.0, cy + card_h - 28.0, mx + 422.0, cy + card_h - 28.0)

        # Readiness progress bar along bottom-left of card
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS_SEMI, 6.0)
        c.drawString(mx, cy + 12.0, "PREP PROGRESS:")
        draw_progress_bar(c, mx + 64.0, cy + 9.0, 155.0, 9.5, segments=10, accent=theme.primary, soft=theme.soft)

        # Right side: 5 direct sub-page jump pills!
        sub_labels = [("1 Info", 1), ("2 Book", 2), ("3 FX/$", 3), ("4 Plan", 4), ("5 Pack", 5)]
        pw = 52.0
        pgap = 4.0
        sx0 = CONTENT_RIGHT - (5 * pw + 4 * pgap) - 8.0
        for idx_s, (slbl, sp) in enumerate(sub_labels):
            px = sx0 + idx_s * (pw + pgap)
            py = cy + (card_h - 24.0) / 2.0
            c.setFillColor(theme.pale if sp > 1 else theme.primary)
            c.setStrokeColor(theme.soft)
            c.setLineWidth(0.55)
            c.roundRect(px, py, pw, 24.0, 3.5, fill=1, stroke=1)
            c.setFillColor(WHITE if sp == 1 else theme.primary)
            c.setFont(FONT_SANS_BOLD, 6.6)
            c.drawCentredString(px + pw / 2.0, py + 9.0, slbl)
            add_link(c, (px, py - 2, px + pw, py + 26.0), reg, f"trip:{t:02d}:{sp}")

    # Bottom Travel Profile / Frequent Flyer / eSIM / Forex Reference Card
    bp = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, CONTENT_W, prof_h, "PERMANENT TRAVEL REFERENCE (PASSPORT · FOREX CARDS · FAVORITE eSIM · LOYALTY IDs)", TRIPS_PRIMARY, TRIPS_PALE)
    c.setFillColor(INK_SOFT)
    c.setFont(FONT_SANS_MED, 7.2)
    c.drawString(CONTENT_LEFT + 12, bp - 18.0, "Passport Exp: ______________     Zero-FX / Forex Cards: _______________________________     Favorite eSIM App: _______________________")
    c.drawString(CONTENT_LEFT + 12, bp - 38.0, "Frequent Flyer / Hotel IDs: ___________________________________________     Travel Insurance / Emergency #: _________________________")
    c.drawString(CONTENT_LEFT + 12, bp - 56.0, "Offline Must-Haves:   [ ] Google Maps Regions   [ ] Translate Offline Pack   [ ] Local Transit App   [ ] Digital Copies of Passport/Visa in Cloud")

    c.showPage()


def draw_trip_p1_overview(c: Canvas, reg: PageRegistry, t: int) -> None:
    """Page 1: Overview, Flights/Trains/Stays, Cellular & Connectivity Setup."""
    begin_page(c, reg, f"trip:{t:02d}:1")
    draw_chrome(c, reg, active_top="trips", accent=TRIPS_PRIMARY, accent_soft=TRIPS_SOFT, context_pills=_trip_subtabs(t, 1))
    y_top = draw_page_header(
        c,
        f"Trip {t:02d} · Overview, Logistics & Cellular",
        "",
        TRIPS_PRIMARY,
        art_filename="doodle_travel.png",
    )

    # Top snapshot bar
    snap_h = 44.0
    sy = y_top - snap_h
    c.setFillColor(TRIPS_PALE)
    c.setStrokeColor(TRIPS_SOFT)
    c.roundRect(CONTENT_LEFT, sy, CONTENT_W, snap_h, 4.5, fill=1, stroke=1)
    c.setFillColor(INK_SOFT)
    c.setFont(FONT_SANS_SEMI, 7.2)
    c.drawString(CONTENT_LEFT + 10, sy + 27.0, "DESTINATION: ___________________________________     DATES: ________________________     DAYS / NIGHTS: ________")
    c.drawString(CONTENT_LEFT + 10, sy + 10.0, "COMPANIONS: ___________________________     WEATHER / SEASON: _____________________     VISA / ETA:  [ ] Not Needed  [ ] Applied  [ ] Approved")

    body_top = sy - 8.0
    body_h = body_top - CONTENT_BOTTOM
    gap = 10.0
    lw = 468.0
    rw = CONTENT_W - lw - gap
    rx = CONTENT_LEFT + lw + gap

    # Left top: Flights & Inter-City Transit table
    f_h = body_h * 0.50
    fy = body_top - f_h
    bf = draw_section_card(c, CONTENT_LEFT, fy, lw, f_h, "FLIGHTS, TRAINS & MAJOR TRANSIT BOOKINGS", TRIPS_PRIMARY, TRIPS_PALE)
    draw_table(
        c,
        CONTENT_LEFT + 6,
        fy + 6,
        lw - 12,
        bf - fy - 11,
        headers=[("LEG / ROUTE", 0.28), ("CARRIER / #", 0.20), ("DATE & TIME", 0.24), ("PNR / CONF", 0.18), ("SEAT", 0.10)],
        num_rows=6,
        accent=TRIPS_PRIMARY,
        header_bg=TRIPS_PALE,
        header_h=16.0,
    )

    # Left bottom: Stays / Hotels table
    s_h = fy - 8.0 - CONTENT_BOTTOM
    bs = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, lw, s_h, "ACCOMMODATION & STAYS", TRIPS_PRIMARY, TRIPS_PALE)
    draw_table(
        c,
        CONTENT_LEFT + 6,
        CONTENT_BOTTOM + 6,
        lw - 12,
        bs - CONTENT_BOTTOM - 11,
        headers=[("HOTEL / STAY & AREA", 0.36), ("CHECK-IN / OUT", 0.24), ("CONF # / PIN", 0.22), ("PAID", 0.18)],
        num_rows=6,
        accent=TRIPS_PRIMARY,
        header_bg=TRIPS_PALE,
        header_h=16.0,
        checkbox_cols=[3],
    )

    # Right top: CELLULAR, eSIM & CONNECTIVITY CARD (explicit user ask!)
    cel_h = 236.0
    cy = body_top - cel_h
    bc = draw_section_card(c, rx, cy, rw, cel_h, "CELLULAR, eSIM & CONNECTIVITY", TRIPS_PRIMARY, TRIPS_PALE)
    cel_lines = [
        ("Plan Type:", "[ ] eSIM   [ ] Local SIM   [ ] Roaming Pack"),
        ("Provider / Plan:", "_____________________________________"),
        ("Data / Validity / Cost:", "_____________________________________"),
        ("APN / Activation Code:", "_____________________________________"),
        ("Power Plug & Voltage:", "Type: _____   Voltage: _____V  Adapter: [ ]"),
    ]
    ly = bc - 16.0
    for k_lbl, val in cel_lines:
        c.setFillColor(TRIPS_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 6.8)
        c.drawString(rx + 10, ly, k_lbl)
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS, 6.8)
        c.drawString(rx + 10, ly - 10.5, val)
        ly -= 25.0

    c.setStrokeColor(LINE_LIGHT)
    c.line(rx + 8, ly + 8.0, rx + rw - 8, ly + 8.0)
    c.setFillColor(TRIPS_PRIMARY)
    c.setFont(FONT_SANS_BOLD, 6.6)
    c.drawString(rx + 10, ly - 4.0, "PRE-DEPARTURE TECH CHECKS:")
    tech_checks = [
        "Turn OFF Primary SIM Data Roaming (keep SMS/OTP)",
        "Install eSIM before flight & save QR screenshot offline",
        "Download Offline Google Maps + Offline Translate pack",
        "Install local Transit / Cab / Rail apps & test login",
    ]
    ty = ly - 18.0
    for tc in tech_checks:
        draw_checkbox(c, rx + 10, ty - 1.0, 7.2, TRIPS_PRIMARY)
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS, 6.5)
        c.drawString(rx + 21, ty + 0.5, tc)
        ty -= 14.5

    # Right bottom: Emergency, Insurance & Local Notes
    em_h = cy - 8.0 - CONTENT_BOTTOM
    be = draw_section_card(c, rx, CONTENT_BOTTOM, rw, em_h, "EMERGENCY, INSURANCE & ENTRY NOTES", TRIPS_PRIMARY, TRIPS_PALE)
    draw_dot_grid(c, rx + 6, CONTENT_BOTTOM + 6, rw - 12, be - CONTENT_BOTTOM - 10)
    c.showPage()


def draw_trip_p2_booking(c: Canvas, reg: PageRegistry, t: int) -> None:
    """Page 2: When to Start Booking Timeline & All Small Pre-Trip Tasks."""
    begin_page(c, reg, f"trip:{t:02d}:2")
    draw_chrome(c, reg, active_top="trips", accent=TRIPS_PRIMARY, accent_soft=TRIPS_SOFT, context_pills=_trip_subtabs(t, 2))
    y_top = draw_page_header(
        c,
        f"Trip {t:02d} · Booking Timeline & Pre-Trip Tasks",
        "",
        TRIPS_PRIMARY,
        art_filename="doodle_packing.png",
    )

    # Top Readiness Progress Bar Strip
    pb_h = 38.0
    pby = y_top - pb_h
    c.setFillColor(CARD_BG)
    c.setStrokeColor(TRIPS_SOFT)
    c.roundRect(CONTENT_LEFT, pby, CONTENT_W, pb_h, 4.5, fill=1, stroke=1)
    c.setFillColor(TRIPS_PRIMARY)
    c.setFont(FONT_SANS_BOLD, 7.2)
    c.drawString(CONTENT_LEFT + 12, pby + 20.0, "TRIP READINESS PROGRESS")
    c.setFillColor(INK_MUTED)
    c.setFont(FONT_SANS, 6.4)
    c.drawString(CONTENT_LEFT + 12, pby + 8.0, "Departure Date: ___________________")
    draw_progress_bar(c, CONTENT_LEFT + 185.0, pby + 14.0, CONTENT_W - 200.0, 13.0, segments=20, accent=TRIPS_PRIMARY, soft=TRIPS_SOFT, show_ticks=True)

    # 2x2 Grid of Countdown Milestone Phases
    phases = [
        (
            "PHASE 1 · T-3+ MONTHS (START BOOKING EARLY)",
            MONTH_THEMES[1],
            [
                "Check passport validity (6+ months remaining) & blank pages",
                "Research & apply for Visa / ETA / entry permits",
                "Set flight price alerts & book main outbound/return flights",
                "Book key hotels / refundable anchor stays",
                "Block PTO / calendar & arrange pet/house coverage",
            ],
        ),
        (
            "PHASE 2 · T-1 TO 2 MONTHS (LOCK LOGISTICS)",
            MONTH_THEMES[3],
            [
                "Book inter-city trains, passes (e.g. JR/Eurail) or rental car",
                "Reserve timed-entry museums, parks & popular restaurants",
                "Buy travel medical & trip-delay insurance (save policy PDF)",
                "Check vaccination / prescription medication rules",
                "Map neighborhoods & pin key spots in Google Maps",
            ],
        ),
        (
            "PHASE 3 · T-1 TO 2 WEEKS (MONEY, CELLULAR & TECH)",
            MONTH_THEMES[7],
            [
                "Purchase & pre-install eSIM (or pre-order airport local SIM)",
                "Load Forex / zero-FX cards & order starter local cash",
                "Enable international usage / travel notices on bank cards",
                "Select flight seats & confirm baggage weight limits",
                "Download offline maps, translate packs, PDFs & playlists",
            ],
        ),
        (
            "PHASE 4 · T-1 DAY & DEPARTURE (FINAL & HOME PREP)",
            MONTH_THEMES[9],
            [
                "Complete online check-in & save boarding passes to Wallet",
                "Charge iPad, Apple Pencil, power bank, watch & headphones",
                "Share itinerary & hotel contacts with family/trusted contact",
                "Home lock-up: empty trash/perishables, water plants, unplug",
                "Verify locks, smart plugs/AC, keys & airport cab booking",
            ],
        ),
    ]

    area_top = pby - 8.0
    area_h = area_top - CONTENT_BOTTOM
    gx, gy = 10.0, 10.0
    cw = (CONTENT_W - gx) / 2.0
    ch = (area_h - gy) / 2.0

    for i, (title, theme, items) in enumerate(phases):
        r = i // 2
        col = i % 2
        x = CONTENT_LEFT + col * (cw + gx)
        y = area_top - (r + 1) * ch - r * gy
        b = draw_section_card(c, x, y, cw, ch, title, theme.primary, theme.pale)

        # Start-by date line right under header
        c.setFillColor(INK_MUTED)
        c.setFont(FONT_SANS_BOLD, 6.4)
        c.drawString(x + 10, b - 12.0, "START BY DATE: ______________________")
        c.setStrokeColor(LINE_LIGHT)
        c.line(x + 8, b - 17.0, x + cw - 8, b - 17.0)

        cy = b - 31.0
        for item in items:
            draw_checkbox(c, x + 10, cy - 1.0, 7.6, theme.primary)
            c.setFillColor(INK_SOFT)
            c.setFont(FONT_SANS_MED, 6.9)
            c.drawString(x + 22, cy + 0.5, item)
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.35)
            c.line(x + 22, cy - 3.5, x + cw - 10, cy - 3.5)
            cy -= 17.5

        # Custom blank checkboxes for trip-specific tasks
        draw_lined_area(c, x + 10, y + 6, cw - 20, cy - y + 4, step=17.5, checkboxes=True)

    c.showPage()


def draw_trip_p3_budget(c: Canvas, reg: PageRegistry, t: int) -> None:
    """Page 3: Budget, Cost Breakdown & Currencies Needed."""
    begin_page(c, reg, f"trip:{t:02d}:3")
    draw_chrome(c, reg, active_top="trips", accent=TRIPS_PRIMARY, accent_soft=TRIPS_SOFT, context_pills=_trip_subtabs(t, 3))
    y_top = draw_page_header(
        c,
        f"Trip {t:02d} · Budget, Cost Breakdown & Currencies",
        "",
        TRIPS_PRIMARY,
        art_filename="doodle_coffee.png",
    )

    body_h = y_top - CONTENT_BOTTOM
    gap = 10.0
    lw = 266.0
    rw = CONTENT_W - lw - gap
    rx = CONTENT_LEFT + lw + gap

    # --- Left: Currencies & Money Cheat Sheet ---
    cur_h = 264.0
    cy = y_top - cur_h
    bc = draw_section_card(c, CONTENT_LEFT, cy, lw, cur_h, "CURRENCIES NEEDED & FX CHEAT SHEET", TRIPS_PRIMARY, TRIPS_PALE)
    fields = [
        "Local Currency & Code: _______________________",
        "Exchange Rate (1 Home = _____ Local)",
        "Cash to Carry: ___________   Card Split: ____%",
        "Primary Zero-FX Card: _______________________",
        "Backup Card: _______________________________",
        "ATM / Tipping Customs: ______________________",
    ]
    fy = bc - 16.0
    for f in fields:
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_MED, 6.9)
        c.drawString(CONTENT_LEFT + 10, fy, f)
        fy -= 17.5

    # Quick mental-math conversion ladder
    c.setFillColor(TRIPS_PRIMARY)
    c.setFont(FONT_SANS_BOLD, 6.6)
    c.drawString(CONTENT_LEFT + 10, fy - 4.0, "QUICK CONVERSION LADDER (LOCAL → HOME)")
    draw_table(
        c,
        CONTENT_LEFT + 8,
        cy + 8,
        lw - 16,
        fy - 10.0 - (cy + 8),
        headers=[("LOCAL AMT", 0.45), ("HOME EQUIV", 0.55)],
        num_rows=6,
        accent=TRIPS_PRIMARY,
        header_bg=TRIPS_PALE,
        header_h=15.0,
    )
    ladder = ["10", "50", "100", "500", "1,000", "5,000"]
    la_h = (fy - 10.0 - (cy + 8)) - 15.0
    lrh = la_h / 6.0
    for i, amt in enumerate(ladder):
        lry = (cy + 8) + la_h - (i + 1) * lrh
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_BOLD, 7.0)
        c.drawString(CONTENT_LEFT + 14.0, lry + lrh / 2.0 - 2.3, amt)

    # Left bottom: Budget Summary & Daily Burn Rate
    sum_h = cy - 8.0 - CONTENT_BOTTOM
    bs = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, lw, sum_h, "BUDGET SUMMARY & DAILY BURN RATE", TRIPS_PRIMARY, TRIPS_PALE)
    s_lines = [
        "Total Target Budget: _______________________",
        "Pre-Paid Before Trip: _______________________",
        "On-Trip Spend: ____________________________",
        "Final Actual Total: _________________________",
        "Variance (+/-): ____________________________",
        "Avg Cost Per Day: __________________________",
    ]
    sy = bs - 18.0
    for sl in s_lines:
        c.setFillColor(INK_SOFT)
        c.setFont(FONT_SANS_SEMI, 7.0)
        c.drawString(CONTENT_LEFT + 10, sy, sl)
        sy -= 25.0

    # --- Right: Full Category Cost Breakdown Table ---
    br = draw_section_card(c, rx, CONTENT_BOTTOM, rw, body_h, "DETAILED COST BREAKDOWN", TRIPS_PRIMARY, TRIPS_PALE)
    cats_budget = [
        "Flights (Outbound + Return)",
        "Accommodation / Hotels",
        "Inter-City Trains / Car / Fuel",
        "Local Transit / Cabs / Metro",
        "Food, Dining & Cafes",
        "Activities, Tickets & Tours",
        "Cellular / eSIM / Wi-Fi",
        "Visa & Travel Insurance",
        "Shopping & Souvenirs",
        "Buffer / Emergency / Tips",
        "",
        "",
        "TOTAL",
    ]
    draw_table(
        c,
        rx + 6,
        CONTENT_BOTTOM + 6,
        rw - 12,
        br - CONTENT_BOTTOM - 11,
        headers=[("CATEGORY / ITEM", 0.34), ("ESTIMATED", 0.16), ("PRE-PAID", 0.15), ("ACTUAL", 0.16), ("CURR", 0.10), ("PAID", 0.09)],
        num_rows=len(cats_budget),
        accent=TRIPS_PRIMARY,
        header_bg=TRIPS_PALE,
        header_h=18.0,
        checkbox_cols=[5],
    )
    ra = (br - CONTENT_BOTTOM - 11) - 18.0
    rh = ra / len(cats_budget)
    for i, clbl in enumerate(cats_budget):
        ry = (CONTENT_BOTTOM + 6) + ra - (i + 1) * rh
        is_tot = clbl == "TOTAL"
        if is_tot:
            c.saveState()
            c.setFillColor(TRIPS_PALE)
            c.setFillAlpha(0.65)
            c.rect(rx + 6.5, ry + 0.5, rw - 13.0, rh - 0.5, fill=1, stroke=0)
            c.restoreState()
        c.setFillColor(TRIPS_PRIMARY if is_tot else INK_SOFT)
        c.setFont(FONT_SANS_BOLD if is_tot else FONT_SANS_MED, 7.2)
        c.drawString(rx + 12.0, ry + rh / 2.0 - 2.4, clbl)

    c.showPage()


def draw_trip_p4_itinerary(c: Canvas, reg: PageRegistry, t: int) -> None:
    """Page 4: Day-by-Day Itinerary & Must-Visit Pins."""
    begin_page(c, reg, f"trip:{t:02d}:4")
    draw_chrome(c, reg, active_top="trips", accent=TRIPS_PRIMARY, accent_soft=TRIPS_SOFT, context_pills=_trip_subtabs(t, 4))
    y_top = draw_page_header(
        c,
        f"Trip {t:02d} · Day-by-Day Itinerary & Spots",
        "",
        TRIPS_PRIMARY,
        art_filename="doodle_picnic.png",
    )

    body_h = y_top - CONTENT_BOTTOM
    gap = 10.0
    lw = 568.0
    rw = CONTENT_W - lw - gap
    rx = CONTENT_LEFT + lw + gap

    bl = draw_section_card(c, CONTENT_LEFT, CONTENT_BOTTOM, lw, body_h, "DAY-BY-DAY SCHEDULE (10 DAYS)", TRIPS_PRIMARY, TRIPS_PALE)
    draw_table(
        c,
        CONTENT_LEFT + 6,
        CONTENT_BOTTOM + 6,
        lw - 12,
        bl - CONTENT_BOTTOM - 11,
        headers=[("DAY / DATE", 0.13), ("MORNING", 0.23), ("AFTERNOON", 0.23), ("EVENING", 0.23), ("STAY / TRANSIT", 0.18)],
        num_rows=10,
        accent=TRIPS_PRIMARY,
        header_bg=TRIPS_PALE,
        header_h=17.0,
    )
    ra = (bl - CONTENT_BOTTOM - 11) - 17.0
    rh = ra / 10.0
    for i in range(10):
        ry = (CONTENT_BOTTOM + 6) + ra - (i + 1) * rh
        c.setFillColor(TRIPS_PRIMARY)
        c.setFont(FONT_SANS_BOLD, 6.8)
        c.drawString(CONTENT_LEFT + 11.0, ry + rh - 12.0, f"Day {i+1:02d}")

    # Right sidebar: Must-Visit / Food / Local Phrases & Tips
    h1 = body_h * 0.52
    h2 = body_h - h1 - 8.0
    y1 = y_top - h1
    b1 = draw_section_card(c, rx, y1, rw, h1, "FOOD SPOTS, CAFES & MUST-SEE PINS", TRIPS_PRIMARY, TRIPS_PALE)
    draw_lined_area(c, rx + 9, y1 + 7, rw - 18, b1 - y1 - 12, step=17.5, checkboxes=True)

    b2 = draw_section_card(c, rx, CONTENT_BOTTOM, rw, h2, "LOCAL TIPS, TRANSIT & NOTES", TRIPS_PRIMARY, TRIPS_PALE)
    draw_dot_grid(c, rx + 6, CONTENT_BOTTOM + 6, rw - 12, b2 - CONTENT_BOTTOM - 10)
    c.showPage()


def draw_trip_p5_packing(c: Canvas, reg: PageRegistry, t: int) -> None:
    """Page 5: Master Packing & Carry Checklist (6 categorized checklists with Qty + tick boxes)."""
    begin_page(c, reg, f"trip:{t:02d}:5")
    draw_chrome(c, reg, active_top="trips", accent=TRIPS_PRIMARY, accent_soft=TRIPS_SOFT, context_pills=_trip_subtabs(t, 5))
    y_top = draw_page_header(
        c,
        f"Trip {t:02d} · Master Packing & Carry Checklists",
        "",
        TRIPS_PRIMARY,
        art_filename="doodle_packing.png",
    )

    sections = [
        (
            "DOCUMENTS & MONEY",
            MONTH_THEMES[1],
            ["Passport + Visa / ETA printout", "Driver's license / backup ID", "Zero-FX & backup credit cards", "Local cash + small bills", "Travel insurance PDF & pen", "Hotel / flight confirmations"],
        ),
        (
            "TECH, POWER & CELLULAR",
            MONTH_THEMES[7],
            ["iPad Air + Apple Pencil", "Phone + eSIM QR backup", "GaN multi-port charger + cables", "Power bank (carry-on only!)", "Universal travel plug adapter", "Headphones + AirTags + SIM pin"],
        ),
        (
            "CLOTHING & FOOTWEAR",
            MONTH_THEMES[3],
            ["Tops / T-shirts", "Bottoms / Pants / Shorts", "Warm layer / Weather jacket", "Undergarments & Socks", "Workout clothes & Sleepwear", "Walking shoes + Slip-ons"],
        ),
        (
            "TOILETRIES & MEDS",
            MONTH_THEMES[5],
            ["Toothbrush, paste & floss", "Skincare, sunscreen & lip balm", "Deodorant / fragrance / comb", "Daily supplements & vitamins", "Pain, GI, allergy & motion meds", "Band-aids, wipes & sanitizer"],
        ),
        (
            "CARRY-ON & DAYPACK",
            MONTH_THEMES[9],
            ["Reusable water bottle (empty)", "Sunglasses & compact umbrella", "Packable tote / daypack", "Protein snacks / electrolytes", "Hoodie / scarf for cold flights", "Earplugs / eye mask"],
        ),
        (
            "TRIP-SPECIFIC & CUSTOM GEAR",
            MONTH_THEMES[11],
            [],  # Pure open checklist for camera, hiking, winter, beach, etc.
        ),
    ]

    cols, rows = 3, 2
    gx, gy = 10.0, 10.0
    cw = (CONTENT_W - 2 * gx) / cols
    ch = (y_top - CONTENT_BOTTOM - gy) / rows

    for i, (title, theme, items) in enumerate(sections):
        r = i // cols
        col = i % cols
        x = CONTENT_LEFT + col * (cw + gx)
        y = y_top - (r + 1) * ch - r * gy
        b = draw_section_card(c, x, y, cw, ch, title, theme.primary, theme.pale)

        # Tiny QTY header on far right
        c.setFillColor(INK_FAINT)
        c.setFont(FONT_SANS_BOLD, 5.8)
        c.drawRightString(x + cw - 10.0, y + ch - 12.2, "QTY")

        cy = b - 17.5
        for item in items:
            draw_checkbox(c, x + 9, cy - 1.0, 7.6, theme.primary)
            c.setFillColor(INK_SOFT)
            c.setFont(FONT_SANS_MED, 7.0)
            c.drawString(x + 21, cy + 0.6, item)
            # Qty mini-line on right
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.4)
            c.line(x + 21, cy - 3.5, x + cw - 28, cy - 3.5)
            c.rect(x + cw - 24, cy - 1.5, 15.0, 9.0, fill=0, stroke=1)
            cy -= 18.0

        # Remaining blank checkboxes down to card bottom
        while cy >= y + 9.0:
            draw_checkbox(c, x + 9, cy - 1.0, 7.6, LINE_STRONG)
            c.setStrokeColor(LINE_LIGHT)
            c.setLineWidth(0.4)
            c.line(x + 21, cy - 3.5, x + cw - 28, cy - 3.5)
            c.rect(x + cw - 24, cy - 1.5, 15.0, 9.0, fill=0, stroke=1)
            cy -= 18.0

    c.showPage()
