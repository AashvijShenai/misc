#!/usr/bin/env python3
"""Parametric FreeCAD builder, Hall physics verifier & OpenCASCADE collision auditor for
`projects/pebbles/shells/golden_snitch/` — Base 3 (Slim Clean Octagon, Soldered-Only, Zero Breadboard).

Hardware Envelope (all soldered directly with 26-28 AWG silicone wire):
  - Slim Clean Octagon: circumradius R = 51.0 mm (94.24 mm flat-to-flat x 18.00 mm tall)
    (~49% smaller footprint and 4.0 mm slimmer than the original v4.0 breadboard box!)
  - Active Nest at (0.0, -1.50 mm):
      * 1x 8-Bit WS2812B Ring (OD 32.0 / ID 18.0 mm, R_led = 12.50 mm) at Z = 10.20..13.00 mm
      * 1x Central Offset Nodal Flux-Nulling Hall Tower (R = 8.40 mm):
          - Dia 6.0x3.0 mm Neodymium bias magnet at dy = -3.92 mm, Z = 6.30..9.30 mm
          - Bare TO-92 SS49E linear Hall sensor at dy = +0.15 mm, Z = 9.40..11.00 mm
      * 1x Snap-in 1-piece frosted White PLA `halo_cup_diffuser.stl` (0.40 mm glowing halo rim +
        0.80 mm thin cup bowl floor above SS49E; inserts from underneath top_deck so it never pops out)
  - Resting Dimple at (0.0, +30.00 mm): quiet sunken spherical pocket on the rear octagon face (above ESP32-C3; direct-soldered wires only)
  - Rear ESP32-C3 SuperMini cradle (18.0 x 22.52 mm) at X = 0, Y = +19.92..+42.84 mm with flush USB-C bezel
  - Left flank bay: 470 uF 25V electrolytic cap (fits Dia 8x12 through Dia 10x17 mm, laid flat) retaining ribs
  - 4x recessed M3x12 counterbored corner bosses at (+/-26.0, +/-26.0 mm) under Dia 10 mm silicone feet
  - Maker's Mark: `subtractive` deboss (26.0 x 0.50 mm) centered on the front top flat of `top_deck` at (0.0, -31.5 mm)
"""

import math
import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

TOOLS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.append(TOOLS_DIR)

import FreeCAD as App
import Mesh
import MeshPart
import Part
from maker_mark import apply_maker_mark


# ==============================================================================
# TOP-LEVEL PARAMETRIC DIMENSIONS (mm) — Bambu Lab A1 (0.40 mm Nozzle, 0.42 mm LW)
# ==============================================================================
LINE_WIDTH = 0.42
FIT_CLEARANCE = 0.22               # Perimeter rabbet & light-baffle slip clearance
DIFFUSER_CLEARANCE = 0.16          # Retained flush halo_cup_diffuser clearance

# Slim Clean Octagon Envelope (flat faces parallel to X and Y axes!)
OCT_R = 51.00                      # Circumradius (vertices at 22.5 + k*45 deg)
OCT_APOTHEM = OCT_R * math.cos(math.pi / 8.0)  # 47.1178 mm -> flat-to-flat = 94.24 mm
PLINTH_WAIST_Z = 10.00             # Z = 0..10.00 mm lower plinth; Z = 10.00..18.00 mm upper deck
RABBET_H = 2.00                    # Interlocking perimeter tongue Z = 10.00..12.00 mm
DECK_TOP_Z = 18.00                 # Total base height = 18.00 mm
WALL_OUTER = 2.94                  # 7 perimeters @ 0.42 mm
CHAMFER_BED = 0.60                 # 45-deg bottom chamfer against elephant's foot
CHAMFER_TOP = 2.00                 # Crisp 45-deg architectural top chamfer (matches Base 3 render!)

# 4x Concentric Corner M3 Fastener Bosses (hidden under Dia 10 mm silicone feet)
BOSS_POS = [(-26.0, -26.0), (26.0, -26.0), (-26.0, 26.0), (26.0, 26.0)]
M3_CLEAR_R = 1.65                  # Dia 3.30 mm free-pass bore
M3_CBORE_R = 3.20                  # Dia 6.40 mm socket-head counterbore
M3_TAP_R = 1.425                   # Dia 2.85 mm direct M3 thread-forming bore

# Active Nest & Resting Dimple Centers (X = 0)
Y_ACTIVE = -1.50                   # Visually centered glowing Snitch nest (+1 mm extra wire-bend room in front of ESP32)
Y_REST = 30.00                     # Quiet rear sunken resting dimple (dead-center on rear flat strip, above ESP32-C3)

# Weighted Golden Snitch Shell & Steel Core Reference (shared with build_snitch_blender.py!)
STEEL_BALL_R = 11.1125             # Solid 7/8" (Dia 22.225 mm) chrome steel ball (44-45 g)
SNITCH_SHELL_BOT_THICK = 0.48      # Closed 4-layer (0.48 mm @ 0.12 mm) solid gold south pole -> +259 mV Hall swing (4.3x gate!)
SNITCH_ORB_POLE_R = 12.03          # CAVITY_R (11.55) + 0.48 mm exact closed south-pole outer radius
SNITCH_ORB_BASE_R = 12.60          # Smooth lower gold seat radius above n.z = -0.46
SNITCH_EQUATOR_R = 13.55           # Dia 27.1 mm outer fluted Snitch orb equator
SNITCH_POLE_RELIEF = 0.10          # Protective cushion under thin 0.48 mm south pole so Snitch seats on 360-deg cradle
CUP_FLOOR_THICK = 0.80             # 4 solid layers above SS49E (0.15 mm air gap below floor)
CUP_SEAT_R = 12.25                 # Existing top_deck rear resting dimple radius (kept unchanged for Plate 1 compatibility!)

# 8-Bit WS2812B Ring & Offset Nodal Flux-Nulling Hall Tower
RING_OUTER_R = 16.00               # OD 32.0 mm
RING_INNER_R = 9.00                # ID 18.0 mm
WS2812_SHELF_Z = 10.20             # Ring PCB + LEDs span Z = 10.20..13.00 mm
TOWER_OUTER_R = 8.40               # Fits inside ID 18.0 mm ring with 0.60 mm radial clearance
MAG_POCKET_R = 3.08                # Snug press-fit for Dia 6.0x3.0 mm magnet
MAG_OFFSET_Y = -3.92               # Nodal flux-nulling Y offset (+11.2 G idle bias)
MAG_BOT_Z = 6.30                   # Magnet spans Z = 6.30..9.30 mm
HALL_OFFSET_Y = 0.15               # SS49E centered at Y_ACTIVE + 0.15 mm
HALL_BOT_Z = 9.40                  # SS49E body spans Z = 9.40..11.00 mm (die center Z = 10.15 mm)
TOWER_TOP_Z = 11.00

# Diffuser & Active Cup Vertical Anchor (v1.5 self-centering cradle holds Snitch 0.10 mm off Z=11.95 floor -> +245 mV!)
CUP_FLOOR_BOT_Z = 11.15            # 0.15 mm clearance above SS49E / tower top
CUP_FLOOR_TOP_Z = CUP_FLOOR_BOT_Z + CUP_FLOOR_THICK  # 11.95 mm
SNITCH_ACTIVE_BOT_Z = CUP_FLOOR_TOP_Z + SNITCH_POLE_RELIEF  # 12.05 mm nominal seated south-pole Z
STEEL_BALL_ACTIVE_Z = SNITCH_ACTIVE_BOT_Z + SNITCH_SHELL_BOT_THICK + STEEL_BALL_R  # 23.6425 mm (+245 mV!)
CUP_CENTER_ACTIVE_Z = SNITCH_ACTIVE_BOT_Z + SNITCH_ORB_POLE_R  # 24.08 mm nominal seated orb center

# Resting Dimple Depth (3.60 mm below Z = 18.00 mm -> rim radius = 8.70 mm)
REST_DEPTH = 3.60
CUP_CENTER_REST_Z = DECK_TOP_Z - REST_DEPTH + CUP_SEAT_R  # 26.65 mm

# Retained 1-Piece Frosted Halo+Cup Diffuser Dimensions
DIFF_HALO_OUT_R = 16.20            # Visible glowing outer radius at Z = 18.00 mm
DIFF_FLANGE_OUT_R = 17.50          # Retained underside lip captured under top_deck (Z = 16.40..17.20 mm)
DIFF_HALO_MEMBRANE_T = 0.40        # Exact 2 x 0.20 mm cross-ply glowing membrane (Z = 17.60..18.00 mm)
DIFF_CUP_OUT_R = CUP_SEAT_R + 0.80 # 13.05 mm spherical bowl outer radius
DIFF_CUP_WALL_T = 1.00             # Sturdy 2-perimeter frosted bowl wall (clears R_in = 9.00 mm LED ring by >1.6 mm)
DIFF_LEAD_CHAMFER = 0.40           # 45-deg top inner lead-in absorbs PEI elephant's foot & self-centers drop-in
DIFF_CRADLE_Z0 = 15.40             # Bottom of 360-deg precision cradle band (transitions to 45-deg support-free cone)


def make_octagon_wire(apothem, z):
    """Creates a closed regular octagon wire at height `z` with flat faces perpendicular to X and Y."""
    r_circ = float(apothem) / math.cos(math.pi / 8.0)
    pts = []
    for k in range(8):
        ang = math.pi / 8.0 + k * (math.pi / 4.0)
        pts.append(App.Vector(r_circ * math.cos(ang), r_circ * math.sin(ang), z))
    pts.append(pts[0])
    return Part.makePolygon(pts)


def make_octagon_prism(apothem, z0, height):
    return Part.Face(make_octagon_wire(apothem, z0)).extrude(App.Vector(0, 0, height))


def make_octagon_frustum(ap0, z0, ap1, z1):
    return Part.makeLoft([make_octagon_wire(ap0, z0), make_octagon_wire(ap1, z1)], True, True)


def make_octagon_ring(ap_out, ap_in, z0, height):
    return make_octagon_prism(ap_out, z0, height).cut(make_octagon_prism(ap_in, z0 - 0.1, height + 0.2))


def build_base_plinth():
    """Builds the lower dark walnut/charcoal octagonal plinth (Z = 0..10.00 mm + rabbet tongue)."""
    # 1. Outer clean chamfered octagon shell
    bed_chamf = make_octagon_frustum(OCT_APOTHEM - CHAMFER_BED, 0.0, OCT_APOTHEM, CHAMFER_BED)
    main_body = make_octagon_prism(OCT_APOTHEM, CHAMFER_BED, PLINTH_WAIST_Z - CHAMFER_BED)
    plinth = bed_chamf.fuse(main_body)

    # 2. Raised interlocking perimeter rabbet tongue (Z = 10.00..12.00 mm)
    rab_out = OCT_APOTHEM - WALL_OUTER            # 44.18 mm
    rab_in = rab_out - 2.00                       # 42.18 mm
    tongue = make_octagon_ring(rab_out, rab_in, PLINTH_WAIST_Z - 0.2, RABBET_H + 0.2)
    plinth = plinth.fuse(tongue)

    # Hollow interior cavity down to Z = 2.20 mm floor
    pan_cut = make_octagon_prism(rab_in, 2.20, PLINTH_WAIST_Z + RABBET_H + 1.0)
    plinth = plinth.cut(pan_cut)

    # 3. Four concentric M3 corner standoffs with recessed counterbores (hidden under Dia 10 mm silicone feet)
    for bx, by in BOSS_POS:
        plinth = plinth.fuse(Part.makeCylinder(5.00, PLINTH_WAIST_Z - 2.00, App.Vector(bx, by, 2.00)))
    for bx, by in BOSS_POS:
        thru = Part.makeCylinder(M3_CLEAR_R, 13.0, App.Vector(bx, by, -0.5))
        cb_cyl = Part.makeCylinder(M3_CBORE_R, 3.80, App.Vector(bx, by, -0.1))
        cb_cone = Part.makeCone(M3_CBORE_R, M3_CLEAR_R, M3_CBORE_R - M3_CLEAR_R, App.Vector(bx, by, 3.70))
        plinth = plinth.cut(thru.fuse(cb_cyl).fuse(cb_cone))

    # 4. Centered Raised 8-Bit WS2812B Shelf (Z = 10.20 mm), Light Dam & Offset Hall Tower (R = 8.40 mm)
    r_dam_in = RING_OUTER_R + 0.50                # 16.50 mm (0.50 mm clearance around OD 32 mm ring)
    r_dam_out = r_dam_in + 1.26                   # 17.76 mm (3 perimeters)
    shelf = Part.makeCylinder(r_dam_out, WS2812_SHELF_Z - 2.00, App.Vector(0.0, Y_ACTIVE, 2.00))
    dam = Part.makeCylinder(r_dam_out, 13.60 - WS2812_SHELF_Z, App.Vector(0.0, Y_ACTIVE, WS2812_SHELF_Z)).cut(
        Part.makeCylinder(r_dam_in, 5.00, App.Vector(0.0, Y_ACTIVE, WS2812_SHELF_Z - 0.20))
    )

    tower = Part.makeCylinder(TOWER_OUTER_R, TOWER_TOP_Z - 2.00, App.Vector(0.0, Y_ACTIVE, 2.00))
    mag_pocket = Part.makeCylinder(MAG_POCKET_R, TOWER_TOP_Z + 0.5 - MAG_BOT_Z, App.Vector(0.0, Y_ACTIVE + MAG_OFFSET_Y, MAG_BOT_Z))
    y_hall_c = Y_ACTIVE + HALL_OFFSET_Y
    ss49_pocket = Part.makeBox(4.80, 3.35, 2.20, App.Vector(-2.40, y_hall_c - 1.675, HALL_BOT_Z))

    # Wide, open-topped flared SS49E leg-splay funnel & full-depth 6-wire exit trench (Z = 2.20 mm to top, ZERO supports!):
    #   - Two tiny 0.70 mm rear shoulder stops (3.60 mm throat) right at y_hall_c + 1.675..+2.38 keep the SS49E body locked forward.
    #   - Immediately behind the stops, flares cleanly from 8.50 mm -> 10.50 mm wide so all 3 splayed legs + heat-shrink fit easily.
    #   - Merges into an 11.0 mm wide x 11.4 mm tall rear exit & deep 8.0 mm solder-pad drop-well beneath the 8-Bit ring's pads!
    y_back_chip = y_hall_c + 1.675
    pin_throat = Part.makeBox(3.60, 1.10, 12.00, App.Vector(-1.80, y_back_chip - 0.15, 2.20))
    y_flare0 = y_back_chip + 0.70                 # 0.70 mm behind SS49E plastic body
    y_flare1 = Y_ACTIVE + 10.00
    flare_pts = [
        App.Vector(-4.25, y_flare0, 2.20),        # 8.50 mm wide right behind shoulder stops
        App.Vector( 4.25, y_flare0, 2.20),
        App.Vector( 5.25, y_flare1, 2.20),        # 10.50 mm wide under LED ring
        App.Vector(-5.25, y_flare1, 2.20),
        App.Vector(-4.25, y_flare0, 2.20),
    ]
    splay_funnel = Part.Face(Part.makePolygon(flare_pts)).extrude(App.Vector(0, 0, 12.00))
    rear_drop_well = Part.makeBox(11.00, 10.50, 12.00, App.Vector(-5.50, Y_ACTIVE + 9.50, 2.20))

    plinth = plinth.fuse(
        shelf.fuse(dam).fuse(tower)
        .cut(mag_pocket)
        .cut(ss49_pocket)
        .cut(pin_throat)
        .cut(splay_funnel)
        .cut(rear_drop_well)
    )

    # 5. Rear Flush USB-C Bezel & Captive ESP32-C3 SuperMini Cradle (18.00 x 22.52 mm PCB at Z = 3.20..4.80 mm)
    y_back = OCT_APOTHEM
    y_bulkhead_front = y_back - 2.60 - 1.68       # +42.84 mm (PCB rear stop)
    y_pcb_front = y_bulkhead_front - 22.92        # +19.92 mm

    usb_bulkhead = Part.makeBox(22.00, 1.68, PLINTH_WAIST_Z - 2.00, App.Vector(-11.00, y_bulkhead_front, 2.00))
    usb_bezel = Part.makeBox(13.60, 4.00, 10.00, App.Vector(-6.80, y_back - 2.60, 2.80))
    plinth = plinth.fuse(usb_bulkhead).cut(usb_bezel)

    # Clear the rabbet tongue & rear inner wall strictly inside the ESP32-C3 bay (stops right at y_bulkhead_front!)
    plinth = plinth.cut(Part.makeBox(18.40, 3.50, 12.00, App.Vector(-9.20, y_bulkhead_front - 3.50, 2.20)))
    plinth = plinth.cut(Part.makeBox(14.00, 6.00, 6.00, App.Vector(-7.00, y_back - 5.20, PLINTH_WAIST_Z - 0.1)))

    # USB-C receptacle pass-through (10.0 mm wide, Z = 4.30..8.30 + 45-deg self-supporting V-top)
    usb_pts = [
        App.Vector(-5.00, y_back - 2.00, 4.30),
        App.Vector( 5.00, y_back - 2.00, 4.30),
        App.Vector( 5.00, y_back - 2.00, 8.30),
        App.Vector( 3.30, y_back - 2.00, 10.05),
        App.Vector(-3.30, y_back - 2.00, 10.05),
        App.Vector(-5.00, y_back - 2.00, 8.30),
        App.Vector(-5.00, y_back - 2.00, 4.30),
    ]
    usb_ap = Part.Face(Part.makePolygon(usb_pts)).extrude(App.Vector(0, -3.50, 0))
    plinth = plinth.cut(usb_ap)

    # Side ledges & retaining walls for ESP32-C3 SuperMini
    for sgn in (-1.0, 1.0):
        ledge = Part.makeBox(1.60, 22.92, 1.20, App.Vector(sgn * 8.40 - 0.80, y_pcb_front, 2.00))
        wall = Part.makeBox(1.68, 22.92, 4.00, App.Vector(sgn * (9.20 + 0.84) - 0.84, y_pcb_front, 2.00))
        # Front stop nib positioned on outer corners (|X| = 7.2..9.8) to stay >3 mm clear of the round LED dam
        stop = Part.makeBox(2.60, 1.60, 3.20, App.Vector(sgn * 8.50 - 1.30, y_pcb_front - 1.60, 2.00))
        plinth = plinth.fuse(ledge).fuse(wall).fuse(stop)

    # 6. Flat-laid 470 uF 25V Capacitor Cradle Ribs in Left Flank Bay (fits both Dia 8x12 & bulky Dia 10x17 mm caps!)
    for sx in (-1.0, 1.0):
        rib = Part.makeBox(1.68, 17.50, 3.60, App.Vector(-28.0 + sx * (5.25 + 0.84) - 0.84, -10.50, 2.00))
        plinth = plinth.fuse(rib)

    # 7. Subtle 330-ohm Resistor / Wire-Tie Saddle in Right Flank Bay (X = +27.5, Y = -2.0)
    for sx in (-1.0, 1.0):
        rib = Part.makeBox(1.68, 10.00, 2.40, App.Vector(27.5 + sx * (2.60 + 0.84) - 0.84, -7.0, 2.00))
        plinth = plinth.fuse(rib)

    return plinth.removeSplitter()


def _smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _snitch_lower_r_at(zi, zc):
    """Exact horizontal radius of the smooth closed v1.4 Snitch lower hemisphere at height `zi`."""
    if zi <= zc - SNITCH_ORB_POLE_R:
        return 0.0
    # Bisect elevation angle ang in [-pi/2, 0] such that zc + r(ang)*sin(ang) == zi
    lo, hi = -0.5 * math.pi, 0.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        nz = math.sin(mid)
        if nz < -0.46:
            r = SNITCH_ORB_POLE_R + (SNITCH_ORB_BASE_R - SNITCH_ORB_POLE_R) * _smoothstep(-0.98, -0.46, nz)
        else:
            r = SNITCH_ORB_BASE_R + (SNITCH_EQUATOR_R - SNITCH_ORB_BASE_R) * _smoothstep(-0.46, 0.0, nz)
        if zc + r * nz < zi:
            lo = mid
        else:
            hi = mid
    ang = 0.5 * (lo + hi)
    nz = math.sin(ang)
    if nz < -0.46:
        r = SNITCH_ORB_POLE_R + (SNITCH_ORB_BASE_R - SNITCH_ORB_POLE_R) * _smoothstep(-0.98, -0.46, nz)
    else:
        r = SNITCH_ORB_BASE_R + (SNITCH_EQUATOR_R - SNITCH_ORB_BASE_R) * _smoothstep(-0.46, 0.0, nz)
    return r * math.cos(ang)


def build_halo_cup_diffuser(print_orientation=False):
    """Builds the v1.5 1-piece frosted White PLA snap-in glowing halo + self-centering snug cradle.
    Keeps the exact same outer flange (R = 16.20 / 17.50 mm) for Plate 1 `top_deck` compatibility,
    while hugging the closed v1.4 Snitch snugly across a 360-deg tapered band (Z = 15.40..17.60 mm)
    with a 0.40 mm x 45-deg PEI anti-elephant's-foot lead-in chamfer and 0.20 mm south-pole relief.
    """
    z_cradle_top = DECK_TOP_Z - DIFF_LEAD_CHAMFER   # 17.60 mm
    z_cradle_bot = DIFF_CRADLE_Z0                   # 15.40 mm

    def cradle_in_r(zi):
        t = max(0.0, min(1.0, (zi - z_cradle_bot) / (z_cradle_top - z_cradle_bot)))
        # 0.05 mm slip margin at Z = 15.40 tapering to exact 0.00 mm self-centering contact at Z = 17.60 mm
        return _snitch_lower_r_at(zi, CUP_CENTER_ACTIVE_Z) + 0.05 * (1.0 - t)

    r_cradle_bot = cradle_in_r(z_cradle_bot)        # ~8.70 mm
    r_cradle_top = cradle_in_r(z_cradle_top)        # ~10.71 mm
    r_rim_in = r_cradle_top + DIFF_LEAD_CHAMFER     # ~11.11 mm (45-deg lead-in at Z = 18.00 mm)
    # Exact 45.0-deg self-supporting lower cone down to Z = 11.95 mm floor (Dia ~10.5 mm bridge, 0 supports!)
    r_pole_flat = r_cradle_bot - (z_cradle_bot - CUP_FLOOR_TOP_Z)  # ~5.25 mm

    pts = []
    pts.append(App.Vector(0.0, 0.0, CUP_FLOOR_TOP_Z))
    pts.append(App.Vector(r_pole_flat, 0.0, CUP_FLOOR_TOP_Z))

    # 360-deg precision conforming cradle band (Z = 15.40..17.60 mm, max overhang <= 48 deg upside-down)
    n_arc = 18
    for i in range(n_arc + 1):
        t = i / float(n_arc)
        zi = z_cradle_bot + (z_cradle_top - z_cradle_bot) * t
        pts.append(App.Vector(cradle_in_r(zi), 0.0, zi))

    # 0.40 mm x 45-deg lead-in chamfer up to flush glowing top halo face at Z = 18.00 mm (~5.09 mm visible width!)
    pts.append(App.Vector(r_rim_in, 0.0, DECK_TOP_Z))
    pts.append(App.Vector(DIFF_HALO_OUT_R, 0.0, DECK_TOP_Z))

    # Exact unchanged retained underside flange (Z = 17.20 -> 16.40 mm) for Plate 1 top_deck compatibility
    pts.append(App.Vector(DIFF_HALO_OUT_R, 0.0, 17.20))
    pts.append(App.Vector(DIFF_FLANGE_OUT_R, 0.0, 17.20))
    pts.append(App.Vector(DIFF_FLANGE_OUT_R, 0.0, 16.40))
    # Step inward underneath halo membrane (Z = 17.60 mm for 0.40 mm luminous glow!)
    pts.append(App.Vector(DIFF_HALO_OUT_R - 0.84, 0.0, 16.40))
    z_mem = DECK_TOP_Z - DIFF_HALO_MEMBRANE_T
    pts.append(App.Vector(DIFF_HALO_OUT_R - 0.84, 0.0, z_mem))

    # Outer bowl wall (1.00 mm radial wall = sturdy 2 perimeters; strictly clears R_in = 9.00 mm LED ring!)
    for i in range(n_arc, -1, -1):
        t = i / float(n_arc)
        zi = z_cradle_bot + (z_mem - z_cradle_bot) * t
        pts.append(App.Vector(cradle_in_r(zi) + DIFF_CUP_WALL_T, 0.0, zi))

    # Parallel 45-deg outer cone down to Z = 11.15 mm floor bottom (r_out = ~6.25 mm -> 1.65 mm clear of LED ring ID!)
    r_outer_bot = (r_cradle_bot + DIFF_CUP_WALL_T) - (z_cradle_bot - CUP_FLOOR_BOT_Z)
    pts.append(App.Vector(r_outer_bot, 0.0, CUP_FLOOR_BOT_Z))
    pts.append(App.Vector(0.0, 0.0, CUP_FLOOR_BOT_Z))
    pts.append(pts[0])

    wire = Part.makePolygon(pts)
    face = Part.Face(wire)
    solid = face.revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)

    if print_orientation:
        # Flip upside-down so the flat glowing halo face (Z_asm = 18.00 mm) prints flat on Textured PEI Z_p = 0!
        solid.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
        solid.translate(App.Vector(0, 0, DECK_TOP_Z))
    else:
        solid.translate(App.Vector(0.0, Y_ACTIVE, 0.0))
    return solid.removeSplitter()


def build_top_deck(print_orientation=False):
    """Builds the slim clean dark octagon upper shell (Z = 10.00..18.00 mm, crisp 2.0 mm top chamfer)."""
    # 1. Outer clean chamfered octagon shell
    wall_band = make_octagon_prism(OCT_APOTHEM, PLINTH_WAIST_Z, DECK_TOP_Z - PLINTH_WAIST_Z - CHAMFER_TOP)
    top_chamf = make_octagon_frustum(OCT_APOTHEM, DECK_TOP_Z - CHAMFER_TOP, OCT_APOTHEM - CHAMFER_TOP, DECK_TOP_Z)
    deck = wall_band.fuse(top_chamf)

    # 2. Hollow interior cavity up to Z = 15.60 mm (2.40 mm rigid top deck ceiling!)
    cav_ap = OCT_APOTHEM - WALL_OUTER - 2.00 - FIT_CLEARANCE   # 41.96 mm
    deck = deck.cut(make_octagon_prism(cav_ap, PLINTH_WAIST_Z - 0.5, 15.60 - PLINTH_WAIST_Z + 0.5))

    # 3. Mating perimeter rabbet groove (Z = 10.00..12.25 mm)
    g_out = OCT_APOTHEM - WALL_OUTER + FIT_CLEARANCE           # 44.40 mm
    g_in = OCT_APOTHEM - WALL_OUTER - 2.00 - FIT_CLEARANCE     # 41.96 mm
    deck = deck.cut(make_octagon_ring(g_out, g_in, PLINTH_WAIST_Z - 0.2, RABBET_H + 0.45))

    # Also pocket the rear rabbet wall in top_deck over the USB-C cable bezel if needed (Z=10..12)
    # Wait: top_deck rabbet groove clears rab_out..rab_in; check USB-C cable top (Z=9.5 < 10.0) -> clear!
    # 4. Internal resting-dimple boss so the rear sunken cup has a thick 1.60 mm solid floor (0.0 hole!)
    rest_boss = Part.makeCylinder(10.80, 15.80 - 12.80, App.Vector(0.0, Y_REST, 12.80))
    deck = deck.fuse(rest_boss)

    # 5. Circular light-baffle skirt around the 8-Bit ring (traps 100% of light inside the glowing halo!)
    r_flange_bore = DIFF_FLANGE_OUT_R + DIFFUSER_CLEARANCE     # 17.66 mm
    r_baffle_out = r_flange_bore + 1.26                        # 18.92 mm
    baffle = Part.makeCylinder(r_baffle_out, 16.00 - 13.85, App.Vector(0.0, Y_ACTIVE, 13.85)).cut(
        Part.makeCylinder(r_flange_bore, 3.00, App.Vector(0.0, Y_ACTIVE, 13.60))
    )
    # Wide rear baffle notch (11.4 x 2.6 mm) -> 13.4 mm vertical clearance to Z = 15.60 ceiling (10.6 mm under rear rest_boss)
    baffle = baffle.cut(Part.makeBox(11.40, 6.00, 2.80, App.Vector(-5.70, Y_ACTIVE + 13.50, 13.50)))
    deck = deck.fuse(baffle)

    # 6. Stepped circular aperture for the retained `halo_cup_diffuser.stl` (inserts from underneath!)
    r_vis_bore = DIFF_HALO_OUT_R + DIFFUSER_CLEARANCE          # 16.36 mm
    deck = deck.cut(Part.makeCylinder(r_vis_bore, 5.00, App.Vector(0.0, Y_ACTIVE, 14.50)))
    # Underside retention recess (Z = 15.00..17.20 mm, R = 17.66 mm)
    deck = deck.cut(Part.makeCylinder(r_flange_bore, 17.25 - 14.50, App.Vector(0.0, Y_ACTIVE, 14.50)))

    # 7. Quiet sunken rear resting dimple (Y = +30.00 mm, depth = 3.60 mm)
    rest_sph = Part.makeSphere(CUP_SEAT_R, App.Vector(0.0, Y_REST, CUP_CENTER_REST_Z))
    deck = deck.cut(rest_sph)

    # 8. Four concentric M3 threaded bosses descending to Z = 10.05 mm (0.05 mm seam closure gap)
    for bx, by in BOSS_POS:
        boss = Part.makeCylinder(4.60, 16.00 - 10.05, App.Vector(bx, by, 10.05))
        deck = deck.fuse(boss)
    for bx, by in BOSS_POS:
        # Blind M3 direct-tap bore Z = 9.90..15.80 mm (5.9 mm thread engagement; keeps 2.2 mm unbroken top skin!)
        deck = deck.cut(Part.makeCylinder(M3_TAP_R, 15.80 - 9.90, App.Vector(bx, by, 9.90)))

    # 9. Mandatory Maker's Mark: Visible subtractive deboss centered on the clean front top flat (applied BEFORE flip!)
    deck = apply_maker_mark(
        deck,
        mode="subtractive",
        face="top",
        width_mm=26.0,
        depth_mm=0.50,
        offset_uv=(0.0, -31.5),
    )

    if print_orientation:
        # Flip Top-Face-Down so the minimalist top octagon prints flat on Textured PEI (Z_p = 0)!
        deck.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
        deck.translate(App.Vector(0, 0, DECK_TOP_Z))
    return deck.removeSplitter()


def verify_hall_magnetostatics():
    """Exact 3D Kelvin-inversion magnetostatics verification for the 1.00 mm Golden Snitch shell."""
    hx, hy, hz = 0.0, Y_ACTIVE + HALL_OFFSET_Y, HALL_BOT_Z + 0.75
    mx, my, mz = 0.0, Y_ACTIVE + MAG_OFFSET_Y, MAG_BOT_Z + 1.50
    cx, cy, cz = 0.0, Y_ACTIVE, STEEL_BALL_ACTIVE_Z
    rx, ry, rz = 0.0, Y_REST, DECK_TOP_Z - REST_DEPTH + 0.10 + SNITCH_SHELL_BOT_THICK + STEEL_BALL_R
    Br_T, R, L, nr, nphi = 1.25, 3.0, 3.0, 10, 28
    a = STEEL_BALL_R * 1e-3
    bz0 = bzi = bzr = 0.0
    for sgn, z_face in [(+1.0, mz + L / 2.0), (-1.0, mz - L / 2.0)]:
        for ir in range(nr):
            r_mid = (ir + 0.5) * (R / nr)
            dA = r_mid * (R / nr) * (2.0 * math.pi / nphi) * 1e-6
            qm = sgn * (Br_T / (4.0 * math.pi)) * dA
            for ip in range(nphi):
                phi = (ip + 0.5) * (2.0 * math.pi / nphi)
                sx, sy, sz = mx + r_mid * math.cos(phi), my + r_mid * math.sin(phi), z_face
                dx0, dy0, dz0 = (hx - sx)*1e-3, (hy - sy)*1e-3, (hz - sz)*1e-3
                bz0 += qm * dz0 / ((dx0*dx0 + dy0*dy0 + dz0*dz0) ** 1.5)
                for is_rest, (bx, by, bz) in ((False, (cx, cy, cz)), (True, (rx, ry, rz))):
                    vx, vy, vz = (sx - bx)*1e-3, (sy - by)*1e-3, (sz - bz)*1e-3
                    d = math.sqrt(vx*vx + vy*vy + vz*vz)
                    sq = -(a / d) * qm
                    fp = (a * a) / (d * d)
                    dxi, dyi, dzi = hx*1e-3 - (bx*1e-3 + fp*vx), hy*1e-3 - (by*1e-3 + fp*vy), hz*1e-3 - (bz*1e-3 + fp*vz)
                    delta = sq * dzi / ((dxi*dxi + dyi*dyi + dzi*dzi) ** 1.5)
                    dxc, dyc, dzc = (hx - bx)*1e-3, (hy - by)*1e-3, (hz - bz)*1e-3
                    delta += (-sq) * dzc / ((dxc*dxc + dyc*dyc + dzc*dzc) ** 1.5)
                    if is_rest:
                        bzr += delta
                    else:
                        bzi += delta
    b_bias = bz0 * 1e4
    db = bzi * 1e4
    dv = db * 1.45
    db_r = bzr * 1e4
    dv_r = db_r * 1.45
    print(f"  [Hall Physics] Idle Bias B_z = {b_bias:+.1f} G | Active dB_z = {db:+.1f} G (dV = {dv:+.1f} mV, gate >= 60 mV) | Resting dB_z = {db_r:+.2f} G (dV = {dv_r:+.2f} mV)")
    assert abs(b_bias) < 550.0 and abs(b_bias + db) < 620.0, "SS49E saturation!"
    assert abs(dv) >= 240.0, f"Hall swing too weak: {dv:.1f} mV"
    assert abs(dv_r) < 10.0, f"Resting crosstalk too high: {dv_r:.2f} mV"


def audit_bed_and_islands(shape, name, min_bed_area_mm2=150.0):
    bed_faces = [f for f in shape.Faces if abs(f.BoundBox.ZMin) <= 0.02 and abs(f.BoundBox.ZMax) <= 0.02]
    area = sum(f.Area for f in bed_faces)
    floating = [i for i, s in enumerate(shape.Solids) if s.BoundBox.ZMin > 0.02]
    print(f"  [Print Audit: {name}] Z=0 bed area = {area:.1f} mm^2 | solids = {len(shape.Solids)} | floating = {len(floating)}")
    assert area >= min_bed_area_mm2, f"{name} insufficient bed area ({area:.1f} mm^2)"
    assert len(floating) == 0, f"{name} floating solids: {floating}"


def export_stl(shape, path, lin_defl=0.025, ang_defl=0.12):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=lin_defl, AngularDeflection=ang_defl, Relative=False)
    m.write(path)
    bb = shape.BoundBox
    print(f"  [Exported] {os.path.basename(path)} | {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm | Vol={shape.Volume/1000.0:.2f} cm^3")


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(out_dir, "previews"), exist_ok=True)

    print("1. Building Slim Clean Octagon Base Plinth (flared wire trench + 470 uF 25V cap bay)...")
    plinth = build_base_plinth()
    assert plinth.isValid(), "base_plinth invalid B-Rep!"

    print("2. Building Top Deck (Top-Face-Down & Assembled)...")
    deck_print = build_top_deck(print_orientation=True)
    deck_asm = build_top_deck(print_orientation=False)
    assert deck_print.isValid() and deck_asm.isValid(), "top_deck invalid B-Rep!"

    print("3. Building 1-Piece Frosted Halo+Cup Diffuser...")
    diff_print = build_halo_cup_diffuser(print_orientation=True)
    diff_asm = build_halo_cup_diffuser(print_orientation=False)
    assert diff_print.isValid() and diff_asm.isValid(), "halo_cup_diffuser invalid B-Rep!"

    print("4. Running Bed-Adhesion & Floating-Island Audits (Supports = OFF)...")
    audit_bed_and_islands(plinth, "base_plinth.stl", min_bed_area_mm2=4500.0)
    audit_bed_and_islands(deck_print, "top_deck.stl (Top-Face-Down)", min_bed_area_mm2=4500.0)
    audit_bed_and_islands(diff_print, "halo_cup_diffuser.stl (Upside-Down)", min_bed_area_mm2=320.0)

    print("5. Running 3D Kelvin-Inversion Hall Magnetostatics Verification...")
    verify_hall_magnetostatics()

    print("6. Running OpenCASCADE Boolean Interference Simulation (0.000000 mm^3 target)...")
    ring = Part.makeCylinder(RING_OUTER_R, 2.80, App.Vector(0.0, Y_ACTIVE, WS2812_SHELF_Z + 0.05)).cut(
        Part.makeCylinder(RING_INNER_R, 4.00, App.Vector(0.0, Y_ACTIVE, WS2812_SHELF_Z - 0.40))
    )
    mag = Part.makeCylinder(3.00, 3.00, App.Vector(0.0, Y_ACTIVE + MAG_OFFSET_Y, MAG_BOT_Z + 0.03))
    ss49 = Part.makeBox(4.10, 3.00, 1.55, App.Vector(-2.05, Y_ACTIVE + HALL_OFFSET_Y - 1.50, HALL_BOT_Z + 0.05))

    y_pcb_rear = OCT_APOTHEM - 2.60 - 1.68 - 0.10
    esp_pcb = Part.makeBox(18.00, 22.52, 1.60, App.Vector(-9.00, y_pcb_rear - 22.52, 3.25))
    esp_usbc = Part.makeBox(8.94, 7.30, 3.20, App.Vector(-4.47, y_pcb_rear - 6.00, 4.85))
    usb_cable = Part.makeBox(12.20, 18.00, 6.10, App.Vector(-6.10, OCT_APOTHEM - 2.40, 3.40))
    # Full bulky 470 uF 25V electrolytic cap (Dia 10.0 x 17.0 mm laid flat) + thick 6-wire bundle clearance probe (6.0 x 6.0 mm)
    cap_470 = Part.makeCylinder(5.00, 17.00, App.Vector(-28.0, -10.25, 7.25), App.Vector(0, 1, 0))
    wire_bundle_probe = Part.makeBox(6.00, (y_pcb_rear - 22.52 - 0.30) - (Y_ACTIVE + 4.00), 6.00, App.Vector(-3.00, Y_ACTIVE + 4.00, 2.40))
    # Revolved exact closed lower-hemisphere Snitch probes (ORB_POLE_R = 12.03 -> ORB_BASE_R = 12.60 -> ORB_EQ_R = 13.55)
    def make_closed_snitch_probe(yc, zc):
        ppts = [App.Vector(0.0, 0.0, zc - SNITCH_ORB_POLE_R)]
        for i in range(1, 37):
            ang = -0.5 * math.pi + (0.5 * math.pi) * (i / 36.0)
            nz = math.sin(ang)
            nr = math.cos(ang)
            if nz < -0.46:
                r = SNITCH_ORB_POLE_R + (SNITCH_ORB_BASE_R - SNITCH_ORB_POLE_R) * _smoothstep(-0.98, -0.46, nz)
            else:
                r = SNITCH_ORB_BASE_R + (SNITCH_EQUATOR_R - SNITCH_ORB_BASE_R) * _smoothstep(-0.46, 0.0, nz)
            ppts.append(App.Vector(r * nr, 0.0, zc + r * nz))
        ppts.append(App.Vector(0.0, 0.0, zc))
        ppts.append(ppts[0])
        s = Part.Face(Part.makePolygon(ppts)).revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360.0)
        s.translate(App.Vector(0.0, yc, 0.0))
        return s

    snitch_active_core = make_closed_snitch_probe(Y_ACTIVE, CUP_CENTER_ACTIVE_Z + 0.05)
    snitch_rest_core = make_closed_snitch_probe(Y_REST, 26.85)

    pairs = [
        ("top_deck", deck_asm, "base_plinth", plinth),
        ("top_deck", deck_asm, "halo_cup_diffuser", diff_asm),
        ("base_plinth", plinth, "halo_cup_diffuser", diff_asm),
        ("magnet", mag, "ss49e", ss49),
    ]
    for lbl, comp in [
        ("ws2812_8bit_ring", ring),
        ("magnet", mag),
        ("ss49e", ss49),
        ("esp32c3_pcb", esp_pcb),
        ("esp32c3_usbc", esp_usbc),
        ("usbc_cable_overmold", usb_cable),
        ("cap_470uF_25V_10x17", cap_470),
        ("thick_6wire_bundle_6x6", wire_bundle_probe),
        ("snitch_active_lower", snitch_active_core),
        ("snitch_rest_lower", snitch_rest_core),
    ]:
        pairs.append(("top_deck", deck_asm, lbl, comp))
        pairs.append(("base_plinth", plinth, lbl, comp))
        pairs.append(("halo_cup_diffuser", diff_asm, lbl, comp))

    collisions = []
    for n1, s1, n2, s2 in pairs:
        vol = s1.common(s2).Volume
        if vol > 0.0:
            bb = s1.common(s2).BoundBox
            print(f"  [COLLISION] {n1} vs {n2} = {vol:.6f} mm^3 | bb=({bb.XMin:.2f}..{bb.XMax:.2f}, {bb.YMin:.2f}..{bb.YMax:.2f}, {bb.ZMin:.2f}..{bb.ZMax:.2f})")
            collisions.append((n1, n2, vol))
    assert not collisions, f"{len(collisions)} collision(s) detected!"
    print(f"  PASS: 0.000000 mm^3 collision across all {len(pairs)} Boolean pairs!")

    print("7. Exporting Print-Ready STLs (no .FCStd/.step exported by default)...")
    export_stl(plinth, os.path.join(out_dir, "base_plinth.stl"))
    export_stl(deck_print, os.path.join(out_dir, "top_deck.stl"))
    export_stl(diff_print, os.path.join(out_dir, "halo_cup_diffuser.stl"))

    # Also write assembled-frame reference STLs to /tmp-style local names inside previews? No, export `_asm` to scratch!
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
