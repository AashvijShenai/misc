#!/usr/bin/env python3
"""Parametric FreeCAD builder, printability auditor, Hall physics verifier & kinematic collision simulator
for `marble_tray` (Iteration 4.0 — Solo Pebble 8-Bit Edition).

Key Architectural & Engineering Highlights (v4.0):
  1. Compact Palm-Sized Squircle Pebble (`122.0 x 114.0 x 22.0 mm`, R=20.0 mm corners):
     - Single centered kinematic thumb-roll saddle channel (`X = 0.0 mm`, `Y = +13.0 <-> -21.0 mm`,
       `34.0 mm` stroke over a `2.20 mm` cosine detent) cradling one weighted `Dia 22.0 mm` (7/8")
       solid ferromagnetic chrome steel / magnetic hematite sphere.
     - Minimalist gallery stone face with zero channel pips and a centered `30.0 x 0.60 mm`
       subtractive Maker's Mark (`tools/maker_mark.py`) on the top header (`Y = +40.0 mm`).
  2. Standard 8-Bit WS2812B Halo Optics (`OD = 32.0 mm`, `ID = 18.0 mm`, LED pitch `R = 12.50 mm`):
     - Top-Face-Down Textured PEI printing (`top_deck.stl`, `Supports = OFF`, 0 floating islands)
       delivers a seamless `0.40 mm` (2-layer) cross-ply subsurface halo window (`R = 11.90..16.30 mm`)
       directly hugging the active sphere rim.
     - Raised `Z = 10.40 mm` NeoPixel seat (`8.35 mm` throw) + `8` `45-deg` V-notched shadowless
       radial baffles + interlocking walnut labyrinth dam.
  3. Offset Nodal Flux-Nulling Hall Tower (`base_plinth.stl`, `TOWER_OUTER_R = 8.40 mm`, 0 supports):
     - Fits cleanly inside the `ID = 18.0 mm` 8-Bit LED ring (`0.60 mm` radial slip clearance) while
       retaining the proven offset `Dia 6x3 mm` bias magnet (`dy = -3.92 mm`) + centered `SS49E`
       nodal flux-nulling geometry (`+11.2 G` idle bias, `+241.5 mV` solid `Dia 22 mm` sphere swing).
  4. Uncut SYB-170 Mini Breadboard Flank Bays + Captive ESP32-C3 SuperMini Rear Cradle:
     - Twin flat `35.7 x 46.5 mm` bays (`Z = 2.20 mm` floor, `17.20 mm` jumper headroom inside
       `top_deck`) drop in an uncut peeled `SYB-170` (`35 x 45 mm`) breadboard on either flank,
       paired with a centered rear `ESP32-C3 SuperMini` cradle and walnut USB-C bezel.
"""

import math
import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

TOOLS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.append(TOOLS_DIR)

import FreeCAD as App
import Mesh
import MeshPart
import Part
from maker_mark import apply_maker_mark


# ==============================================================================
# TOP-LEVEL PARAMETRIC DIMENSIONS (mm) — Bambu Lab A1 (0.40mm Nozzle, 0.42mm LW)
# ==============================================================================
NOZZLE_DIA = 0.40
LINE_WIDTH = 0.42

# Compact Palm-Sized Squircle Pebble Envelope
TRAY_W = 122.00                    # X: -61.00 .. +61.00 mm
TRAY_D = 114.00                    # Y: -57.00 .. +57.00 mm
CORNER_RADIUS_XY = 20.00           # Sweeping G1 stadium-pebble corners

# Vertical Z Stackup (in assembled frame, Z=0.00 is plinth foot plane)
PLINTH_WAIST_Z = 10.00             # Z = 10.00 mm unbroken 360-deg walnut/ivory horizon seam
RABBET_H = 2.00                    # Z = 10.00 .. 12.00 mm interlocking perimeter tongue
DECK_TOP_Z = 22.00                 # Z = 22.00 mm top stone surface (`top_deck` height = 12.00 mm)

# Clearances & Wall Multiples of 0.42 mm Line Width
FIT_CLEARANCE = 0.22               # Slip-fit radial clearance on perimeter rabbet & light labyrinth
WALL_OUTER = 3.36                  # 8 perimeters @ 0.42 mm solid outer perimeter wall
SEPTUM_WALL = 0.84                 # 2 perimeters @ 0.42 mm internal optical vanes

# Concentric Corner M3 Fastener Bosses (7.07 mm from R=20 corner arc centers at +/-41, +/-37)
BOSS_POS = [(-46.0, -42.0), (46.0, -42.0), (-46.0, 42.0), (46.0, 42.0)]
M3_CLEAR_R = 1.65                  # Dia 3.30 mm M3 free-pass clearance hole
M3_CBORE_R = 3.20                  # Dia 6.40 mm socket-head counterbore (covered by Dia 10mm silicone feet)
M3_TAP_R = 1.425                   # Dia 2.85 mm direct M3 thread-forming bore (ready for heat-set insert)

# Single Centered Kinematic Thumb-Roll Saddle Channel
MARBLE_DIA = 22.00                 # Standard 7/8" (22.0 mm) solid chrome steel or magnetic hematite sphere
MARBLE_R = MARBLE_DIA / 2.0        # 11.00 mm
CHANNEL_XS = [0.00]                # Single centered presence track
Y_FRONT = -21.00                   # Front Active Nest Y (signals peer + subsurface halo)
Y_REAR = 13.00                     # Rear Home Nest Y (rest/park position; 34.0 mm thumb-roll stroke)
NEST_DEPTH_BALL = 6.80             # Sphere bottom pole at Z = 15.20 mm (31% nestled; Z_c = 26.20 mm)
SADDLE_LIFT_Z = 2.20               # Smooth cosine detent hump at Y_MID = -4.00 mm (prevents accidental roll)
POLE_AIR_GAP = 0.18                # South-pole clearance above narrow 8.75 mm track floor (silent 45-deg rails)

# Subsurface Halo Optics & Standard 8-Bit WS2812B Ring (OD=32.0mm, ID=18.0mm, LED pitch R=12.50mm)
RING_OD = 32.00                    # Standard Robu.in 8-Bit WS2812 5050 ring outer diameter
RING_ID = 18.00                    # Standard Robu.in 8-Bit WS2812 5050 ring inner cutout diameter
RING_OUTER_R = RING_OD / 2.0       # 16.00 mm
RING_INNER_R = RING_ID / 2.0       # 9.00 mm
HALO_DIFFUSER_THICK = 0.40         # 2 cross-ply PEI-flat 0.20mm layers = ~6x brighter liquid glow, 0 pinholes!
HALO_INNER_R = 11.90               # Tightly hugs Front Nest rim (r_rim=11.36mm; >=0.94mm solid cup wall at Z=21.6)
HALO_OUTER_R = 16.30               # 4.40mm eclipse-like window right over 8-Bit LED circle + reflector
WS2812_SHELF_Z = 10.40             # Raised NeoPixel seat (LED top at Z=13.25mm -> only 8.35mm throw to window!)
NUM_HALO_VANES = 8                 # 8 45-deg V-notched baffles matching the 8-Bit WS2812 ring
DIMPLE_FLOOR_THICK = 1.00          # 5 solid layers under Front Nest floor (Z = 13.95 .. 14.95 mm)

# Offset Flux-Nulling Hall Tower Parameters (`SS49E` + `Dia 6x3 mm` Neodymium Magnet)
TOWER_OUTER_R = 8.40               # Fits inside 8-Bit WS2812 ID=18.0mm (R=9.00mm) with 0.60mm slip clearance!
MAG_POCKET_R = 3.08                # Dia 6.16 mm snug press-fit for Dia 6.0x3.0 mm magnet (1.40mm wall at -Y!)
MAG_OFFSET_Y = -3.92               # Exact B_z nodal root (+11.2 G idle bias -> +241.5 mV solid sphere swing!)
MAG_BOT_Z = 8.95                   # Magnet spans Z = 8.95 .. 11.95 mm (safely below SS49E floor at Z = 12.05 mm)
HALL_OFFSET_Y = 0.15               # SS49E centered at Y = Y_FRONT + 0.15 mm, Z_pocket = 12.05 .. 13.70 mm

# Flanking Uncut SYB-170 Breadboard Bay Dimensions (`35.0 x 45.0 x 8.5 mm` peeled mini breadboard)
BREADBOARD_BAY_X_IN = 18.50        # Clears R=18.10mm labyrinth groove with 0.40mm solid margin
BREADBOARD_BAY_X_OUT = 54.50       # 36.00 mm wide bay (0.72mm solid wall to rabbet groove at X=55.22)
BREADBOARD_BAY_Y_HALF = 24.00      # 48.00 mm long (`Y = -24.00 .. +24.00 mm`; 12.6mm clear of corner bosses!)


def make_rounded_rect_wire(w, d, r_corner, z):
    """Creates an exact G1-continuous closed rounded-rectangle Part.Wire at height `z`."""
    hw, hd = w / 2.0, d / 2.0
    r = max(0.8, min(float(r_corner), min(hw, hd) - 0.8))
    ix, iy = hw - r, hd - r
    k = r * (1.0 - math.sqrt(0.5))

    p_b0 = App.Vector(-ix, -hd, z)
    p_b1 = App.Vector( ix, -hd, z)
    p_r0 = App.Vector( hw, -iy, z)
    p_r1 = App.Vector( hw,  iy, z)
    p_t0 = App.Vector( ix,  hd, z)
    p_t1 = App.Vector(-ix,  hd, z)
    p_l0 = App.Vector(-hw,  iy, z)
    p_l1 = App.Vector(-hw, -iy, z)

    m_br = App.Vector( hw - k, -hd + k, z)
    m_tr = App.Vector( hw - k,  hd - k, z)
    m_tl = App.Vector(-hw + k,  hd - k, z)
    m_bl = App.Vector(-hw + k, -hd + k, z)

    edges = [
        Part.LineSegment(p_b0, p_b1).toShape(),
        Part.Arc(p_b1, m_br, p_r0).toShape(),
        Part.LineSegment(p_r0, p_r1).toShape(),
        Part.Arc(p_r1, m_tr, p_t0).toShape(),
        Part.LineSegment(p_t0, p_t1).toShape(),
        Part.Arc(p_t1, m_tl, p_l0).toShape(),
        Part.LineSegment(p_l0, p_l1).toShape(),
        Part.Arc(p_l1, m_bl, p_b0).toShape(),
    ]
    return Part.Wire(edges)


def make_loft_prism(wires, ruled=True):
    return Part.makeLoft(wires, True, ruled)


def make_annular_rounded_ring(w_out, d_out, r_out, w_in, d_in, r_in, z0, height):
    """Builds a true perimeter ring prism (outer minus inner) without gutting the central core."""
    outer = Part.Face(make_rounded_rect_wire(w_out, d_out, r_out, z0)).extrude(App.Vector(0, 0, height))
    inner = Part.Face(make_rounded_rect_wire(w_in, d_in, r_in, z0 - 0.2)).extrude(App.Vector(0, 0, height + 0.4))
    return outer.cut(inner)


def saddle_ball_center_z(y):
    """Returns exact sphere center Z along the thumb-roll saddle track for `y in [Y_FRONT, Y_REAR]`."""
    z_nest_c = (DECK_TOP_Z - NEST_DEPTH_BALL) + MARBLE_R  # 15.20 + 11.00 = 26.20 mm
    if y <= Y_FRONT or y >= Y_REAR:
        return z_nest_c
    u = (y - Y_FRONT) / (Y_REAR - Y_FRONT)
    hump = SADDLE_LIFT_Z * 0.5 * (1.0 - math.cos(2.0 * math.pi * u))
    return z_nest_c + hump


def make_kinematic_roll_channel_cutter(cx, pad_xy=0.0, pad_down_z=0.0):
    """Builds a 100% <=45-deg self-supporting hourglass kinematic saddle track cutter."""
    z_top_cut = DECK_TOP_Z + 1.20
    c45 = (MARBLE_R + pad_xy) * math.sqrt(0.5)

    # 1. End-cap 45-deg truncated cones at Y_FRONT and Y_REAR
    z_c_end = saddle_ball_center_z(Y_FRONT)
    z_fl_end = z_c_end - (MARBLE_R + POLE_AIR_GAP + pad_down_z)
    r_fl_end = max(1.20, c45 - ((z_c_end - c45) - z_fl_end))
    h_cone = z_top_cut - z_fl_end
    r_top_end = r_fl_end + h_cone

    cone_front = Part.makeCone(r_fl_end, r_top_end, h_cone, App.Vector(cx, Y_FRONT, z_fl_end))
    cone_rear = Part.makeCone(r_fl_end, r_top_end, h_cone, App.Vector(cx, Y_REAR, z_fl_end))

    # 2. Multi-station lofted trapezoidal 45-deg saddle prism between Y_FRONT and Y_REAR
    n_stations = 32
    L_span = Y_REAR - Y_FRONT
    section_wires = []
    for i in range(n_stations + 1):
        u = i / float(n_stations)
        yv = Y_FRONT + L_span * u
        zc = saddle_ball_center_z(yv)
        dz_dy = SADDLE_LIFT_Z * (math.pi / L_span) * math.sin(2.0 * math.pi * u)
        c45_env = (MARBLE_R + 0.03 + pad_xy) * 0.5 * math.sqrt(2.0 + dz_dy * dz_dy)
        z_fl = zc - (MARBLE_R + POLE_AIR_GAP + pad_down_z)
        r_fl = max(1.20, c45_env - ((zc - c45_env) - z_fl))
        r_tp = r_fl + (z_top_cut - z_fl)
        pts = [
            App.Vector(cx - r_fl, yv, z_fl),
            App.Vector(cx + r_fl, yv, z_fl),
            App.Vector(cx + r_tp, yv, z_top_cut),
            App.Vector(cx - r_tp, yv, z_top_cut),
            App.Vector(cx - r_fl, yv, z_fl),
        ]
        section_wires.append(Part.makePolygon(pts))

    saddle_body = Part.makeLoft(section_wires, True, True)
    return saddle_body.fuse(cone_front).fuse(cone_rear)


def build_top_deck(print_orientation=False):
    """Builds `top_deck` (`Z_asm = 10.00 .. 22.00 mm`).

    When `print_orientation=True`, flips 180 deg around X (`Z_print = 22.00 - Z_asm`) so the flat
    top stone deck sits directly on `Z_bed = 0.00 mm` (Textured PEI) with zero mid-air overhangs.
    """
    z0 = PLINTH_WAIST_Z   # 10.00 mm
    z1 = DECK_TOP_Z       # 22.00 mm

    # 1. Outer Soft-Pebble Slab with <=45-deg G1-Tangent Top Shoulder (`Z = 18.46 .. 22.00 mm`)
    R_edge = 5.00
    ang_max = math.radians(45.0)
    z_curve_h = R_edge * math.sin(ang_max)
    z_vert_top = z1 - z_curve_h

    bot_chamf = make_loft_prism([
        make_rounded_rect_wire(TRAY_W - 0.80, TRAY_D - 0.80, CORNER_RADIUS_XY - 0.40, z0),
        make_rounded_rect_wire(TRAY_W, TRAY_D, CORNER_RADIUS_XY, z0 + 0.40),
    ], ruled=True)
    mid_prism = Part.Face(make_rounded_rect_wire(TRAY_W, TRAY_D, CORNER_RADIUS_XY, z0 + 0.40)).extrude(
        App.Vector(0, 0, z_vert_top - (z0 + 0.40))
    )
    arc_wires = [make_rounded_rect_wire(TRAY_W, TRAY_D, CORNER_RADIUS_XY, z_vert_top)]
    n_arc = 14
    for i in range(1, n_arc + 1):
        theta = ang_max * (i / float(n_arc))
        zi = z_vert_top + R_edge * math.sin(theta)
        ins = R_edge * (1.0 - math.cos(theta))
        arc_wires.append(
            make_rounded_rect_wire(TRAY_W - 2.0 * ins, TRAY_D - 2.0 * ins, CORNER_RADIUS_XY - ins, zi)
        )
    top_shoulder = make_loft_prism(arc_wires, ruled=True)
    deck = bot_chamf.fuse(mid_prism).fuse(top_shoulder)

    # 2. Carve Single Centered Kinematic Thumb-Roll Saddle Channel (`X = 0.0 mm`, no channel pips!)
    for cx in CHANNEL_XS:
        deck = deck.cut(make_kinematic_roll_channel_cutter(cx))

    # 3. Cut True Perimeter Rabbet Groove (`Z = 10.00 .. 12.25 mm`)
    rab_out_in = WALL_OUTER - FIT_CLEARANCE        # 3.14 mm from outer wall
    rab_in_in = WALL_OUTER + 2.20 + FIT_CLEARANCE  # 5.78 mm from outer wall
    rabbet_groove = make_annular_rounded_ring(
        TRAY_W - 2.0 * rab_out_in, TRAY_D - 2.0 * rab_out_in, CORNER_RADIUS_XY - rab_out_in,
        TRAY_W - 2.0 * rab_in_in,  TRAY_D - 2.0 * rab_in_in,  CORNER_RADIUS_XY - rab_in_in,
        z0 - 0.20, RABBET_H + 0.45
    )
    deck = deck.cut(rabbet_groove)

    # 4. Cut High-Output 8-Bit Annular Subsurface Halo Vault (`0.40 mm` 2-layer PEI window) + 8 V-Arch Baffles
    z_halo_ceil = z1 - HALO_DIFFUSER_THICK           # 21.60 mm
    r_mid_led = 0.5 * (HALO_INNER_R + HALO_OUTER_R)  # 14.10 mm
    half_span_r = 0.5 * (HALO_OUTER_R - HALO_INNER_R)  # 2.20 mm
    r_pcb_in = RING_INNER_R - 0.25                   # 8.75 mm
    r_pcb_out = RING_OUTER_R + 0.35                  # 16.35 mm
    r_lab_out = r_pcb_out + 1.75                     # 18.10 mm

    for cx in CHANNEL_XS:
        v_out = Part.makeCylinder(HALO_OUTER_R, z_halo_ceil - (z0 - 0.30), App.Vector(cx, Y_FRONT, z0 - 0.30))
        v_in = Part.makeCylinder(HALO_INNER_R, z_halo_ceil - (z0 - 0.60) + 0.20, App.Vector(cx, Y_FRONT, z0 - 0.60))
        # Guard shell clipped strictly to `+Y` saddle corridor (`Y >= Y_FRONT + 2.50`) so front 260-deg halo is unchoked
        full_guard = make_kinematic_roll_channel_cutter(cx, pad_xy=1.25, pad_down_z=1.25)
        corridor_clip = Part.makeBox(44.0, 48.0, 26.0, App.Vector(cx - 22.0, Y_FRONT + 2.50, 0.0))
        saddle_guard = full_guard.common(corridor_clip)
        annular_vault = v_out.cut(v_in).cut(saddle_guard)

        # 8 radial baffles (`Z = 16.70 .. 21.20 mm`) with 45-deg V-arch blending notch under R=14.10mm:
        # Leaves a 2.60 mm shadow-free optical mixing gap behind the 0.40 mm window while growing at <=45 deg!
        z_vane_bot = 16.70
        z_vane_wall_top = z_halo_ceil - 0.40             # 21.20 mm
        z_vane_arch_dip = z_vane_wall_top - half_span_r  # 19.00 mm (exact 45-deg slope!)
        vane_pts = [
            App.Vector(HALO_INNER_R - 0.35, -0.5 * SEPTUM_WALL, z_vane_bot),
            App.Vector(HALO_OUTER_R + 0.35, -0.5 * SEPTUM_WALL, z_vane_bot),
            App.Vector(HALO_OUTER_R + 0.35, -0.5 * SEPTUM_WALL, z_vane_wall_top),
            App.Vector(HALO_OUTER_R,        -0.5 * SEPTUM_WALL, z_vane_wall_top),
            App.Vector(r_mid_led,           -0.5 * SEPTUM_WALL, z_vane_arch_dip),
            App.Vector(HALO_INNER_R,        -0.5 * SEPTUM_WALL, z_vane_wall_top),
            App.Vector(HALO_INNER_R - 0.35, -0.5 * SEPTUM_WALL, z_vane_wall_top),
            App.Vector(HALO_INNER_R - 0.35, -0.5 * SEPTUM_WALL, z_vane_bot),
        ]
        vane_proto = Part.Face(Part.makePolygon(vane_pts)).extrude(App.Vector(0.0, SEPTUM_WALL, 0.0))
        for k in range(NUM_HALO_VANES):
            ang_deg = (k + 0.5) * (360.0 / NUM_HALO_VANES)
            vane = vane_proto.copy()
            vane.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang_deg)
            vane.translate(App.Vector(cx, Y_FRONT, 0.0))
            annular_vault = annular_vault.cut(vane)

        deck = deck.cut(annular_vault)

        # Lower 8-Bit WS2812B PCB chamber (`R = 8.75..16.35`, `Z = 10.00..13.55`) + 45-deg self-supporting reflector
        # funnel (`Z = 13.55..16.70` widening inner bore from `R=8.75` to `R=11.90` at exact 45-deg!)
        shelf_rec = Part.makeCylinder(r_lab_out, 0.85, App.Vector(cx, Y_FRONT, z0 - 0.20))
        ring_cham = Part.makeCylinder(r_pcb_out, 3.75, App.Vector(cx, Y_FRONT, z0 - 0.20)).cut(
            Part.makeCylinder(r_pcb_in, 4.20, App.Vector(cx, Y_FRONT, z0 - 0.40))
        )
        h_funnel = HALO_INNER_R - r_pcb_in  # 3.15 mm -> exact 45.0-deg inner reflector wall!
        ring_funnel = Part.makeCone(r_pcb_out, HALO_OUTER_R, h_funnel, App.Vector(cx, Y_FRONT, 13.55)).cut(
            Part.makeCone(r_pcb_in, HALO_INNER_R, h_funnel, App.Vector(cx, Y_FRONT, 13.55))
        )
        # Protect `+Y` saddle wall from funnel cut too
        ring_funnel = ring_funnel.cut(saddle_guard)
        deck = deck.cut(shelf_rec).cut(ring_cham).cut(ring_funnel)

        # Interlocking optical labyrinth groove (`R = 16.35 .. 18.10 mm`, `Z = 10.00 .. 14.45 mm`)
        lab_groove = Part.makeCylinder(r_lab_out, 4.65, App.Vector(cx, Y_FRONT, z0 - 0.20)).cut(
            Part.makeCylinder(r_pcb_out, 5.10, App.Vector(cx, Y_FRONT, z0 - 0.40))
        )
        deck = deck.cut(lab_groove)

        # Central underside sensor tower clearance pocket (`R = 8.75 mm`, `Z = 10.00 .. 13.95 mm`)
        sens_rec = Part.makeCylinder(TOWER_OUTER_R + 0.35, 13.95 - (z0 - 0.30), App.Vector(cx, Y_FRONT, z0 - 0.30))
        deck = deck.cut(sens_rec)

    # 5. Twin Uncut SYB-170 Flanking Breadboard Bays + Rear ESP32-C3 Headroom Vault (`Supports = OFF` skyward pockets!)
    #    - Left & Right flanking bays (`X = +/-18.60 .. +/-54.30`, `Y = -23.25 .. +23.25`, `Z = 10.00 .. 19.40 mm`):
    #      `35.70 x 46.50 mm` footprint with `17.20 mm` clear height above `Z = 2.20 mm` plinth floor!
    #    - Rear ESP32-C3 vault (`X = -32.0 .. +32.0`, `Y = +27.50 .. +49.50`, `Z = 10.00 .. 19.40 mm`):
    #      `17.20 mm` clear height over MCU header pins while keeping `2.00 mm` opaque stone beneath the `0.60 mm` logo!
    bay_w = BREADBOARD_BAY_X_OUT - BREADBOARD_BAY_X_IN  # 35.70 mm
    bay_d = 2.0 * BREADBOARD_BAY_Y_HALF                 # 46.50 mm
    bay_cx = 0.5 * (BREADBOARD_BAY_X_IN + BREADBOARD_BAY_X_OUT)  # 36.45 mm
    for sgn in (-1.0, 1.0):
        side_vault = Part.Face(make_rounded_rect_wire(bay_w, bay_d, 1.2, z0 - 0.30)).extrude(App.Vector(0, 0, 9.70))
        side_vault.translate(App.Vector(sgn * bay_cx, 0.0, 0.0))
        deck = deck.cut(side_vault)

    rear_vault = Part.Face(make_rounded_rect_wire(64.0, 22.0, 4.0, z0 - 0.30)).extrude(App.Vector(0, 0, 9.70))
    rear_vault.translate(App.Vector(0.0, 38.50, 0.0))
    deck = deck.cut(rear_vault)

    # Wire routing tunnels (`Z = 10.00 .. 13.85 mm`) linking the 8-Bit ring & Hall tower to both side bays and rear MCU
    wt_center = Part.makeBox(8.0, 38.0, 4.15, App.Vector(-4.0, Y_FRONT + 8.5, z0 - 0.30))
    wt_cross = Part.makeBox(46.0, 8.0, 4.15, App.Vector(-23.0, 22.5, z0 - 0.30))
    deck = deck.cut(wt_center).cut(wt_cross)

    # 6. Four Concentric Corner M3 Blind Tap / Heat-Set Bosses at `(+/-46.0, +/-42.0)`
    for bx, by in BOSS_POS:
        relief = Part.makeCylinder(5.40, 0.45, App.Vector(bx, by, z0 - 0.20))
        tap = Part.makeCylinder(M3_TAP_R, 9.40, App.Vector(bx, by, z0 - 0.20))
        lead_chamf = Part.makeCone(M3_TAP_R + 0.65, M3_TAP_R, 0.65, App.Vector(bx, by, z0 + 0.25))
        deck = deck.cut(relief).cut(tap).cut(lead_chamf)

    deck = deck.removeSplitter()

    # 7. Apply Mandatory Maker's Mark (`subtractive`, `30.0 mm` wide x `0.60 mm` deep = 3 PEI layers)
    #    Centered cleanly on the top stone header above the single track (`Y = +40.00 mm`)!
    deck = apply_maker_mark(
        deck,
        mode="subtractive",
        width_mm=30.0,
        depth_mm=0.60,
        origin=(0.0, 40.00, DECK_TOP_Z),
        normal=(0.0, 0.0, 1.0),
        up_dir=(0.0, 1.0, 0.0),
    )

    if print_orientation:
        deck.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180.0)
        deck.translate(App.Vector(0.0, 0.0, DECK_TOP_Z))
    return deck


def build_base_plinth():
    """Builds dark walnut `base_plinth` (`Z = 0.00 .. 14.15 mm`, prints flat on `Z_bed = 0.00`, 0 supports)."""
    max_inset = 2.80
    c_bed = 0.45

    def inset_wire(ins, z):
        return make_rounded_rect_wire(
            TRAY_W - 2.0 * ins,
            TRAY_D - 2.0 * ins,
            CORNER_RADIUS_XY - ins,
            z,
        )

    # 1. Contoured <=45-deg Floating Cove Plinth up to `PLINTH_WAIST_Z = 10.00 mm`
    bed_chamf = make_loft_prism([inset_wire(max_inset + c_bed, 0.0), inset_wire(max_inset, c_bed)])
    foot_prism = Part.Face(inset_wire(max_inset, c_bed)).extrude(App.Vector(0, 0, 2.00 - c_bed))

    cove_wires = []
    n_steps = 8
    z_c0, z_c1 = 2.00, 6.80
    for i in range(n_steps + 1):
        t = i / float(n_steps)
        smooth_t = 0.5 - 0.5 * math.cos(math.pi * t)
        ins = max_inset * (1.0 - smooth_t)
        zc = z_c0 + (z_c1 - z_c0) * t
        cove_wires.append(inset_wire(ins, zc))
    cove_solid = make_loft_prism(cove_wires)
    waist_band = Part.Face(inset_wire(0.0, z_c1)).extrude(App.Vector(0, 0, PLINTH_WAIST_Z - z_c1))
    plinth = bed_chamf.fuse(foot_prism).fuse(cove_solid).fuse(waist_band)

    # 2. Raised Perimeter Rabbet Tongue (`Z = 10.00 .. 12.00 mm`, width = 2.20 mm)
    rab_t_out = WALL_OUTER                         # 3.36 mm inward from outer edge
    rab_t_in = WALL_OUTER + 2.20                   # 5.56 mm inward from outer edge
    tongue = make_annular_rounded_ring(
        TRAY_W - 2.0 * rab_t_out, TRAY_D - 2.0 * rab_t_out, CORNER_RADIUS_XY - rab_t_out,
        TRAY_W - 2.0 * rab_t_in,  TRAY_D - 2.0 * rab_t_in,  CORNER_RADIUS_XY - rab_t_in,
        PLINTH_WAIST_Z - 0.20, RABBET_H + 0.20
    )
    plinth = plinth.fuse(tongue)

    # Hollow interior pan down to `Z = 2.20 mm` (clean flat floor across both flanking breadboard bays!)
    pan_in = rab_t_in
    pan_cut = Part.Face(
        make_rounded_rect_wire(TRAY_W - 2.0 * pan_in, TRAY_D - 2.0 * pan_in, CORNER_RADIUS_XY - pan_in, 2.20)
    ).extrude(App.Vector(0, 0, PLINTH_WAIST_Z + RABBET_H + 1.0))
    plinth = plinth.cut(pan_cut)

    # 3. Four Concentric Corner M3 Standoffs + Deep-Recessed Counterbores (`+1.65 mm` screw head clearance!)
    for bx, by in BOSS_POS:
        pil = Part.makeCylinder(5.00, PLINTH_WAIST_Z - 2.00, App.Vector(bx, by, 2.00))
        plinth = plinth.fuse(pil)
    for bx, by in BOSS_POS:
        thru = Part.makeCylinder(M3_CLEAR_R, 14.0, App.Vector(bx, by, -0.5))
        cb_cyl = Part.makeCylinder(M3_CBORE_R, 4.30, App.Vector(bx, by, -0.1))
        cb_cone = Part.makeCone(M3_CBORE_R, M3_CLEAR_R, M3_CBORE_R - M3_CLEAR_R, App.Vector(bx, by, 4.20))
        plinth = plinth.cut(thru.fuse(cb_cyl).fuse(cb_cone))

    # 4. Single Centered Raised 8-Bit WS2812B Cradle (`Z = 10.40 mm`), Light Dam & Offset Hall Tower (`R = 8.40 mm`)
    r_dam_in = RING_OUTER_R + 0.60   # 16.60 mm (0.60 mm radial clearance around OD=32.0mm ring)
    r_dam_out = r_dam_in + 1.26      # 17.86 mm (3 walls @ 0.42mm; fits `R=18.10mm` groove with 0.24mm clearance)
    for cx in CHANNEL_XS:
        shelf = Part.makeCylinder(r_dam_out, WS2812_SHELF_Z - 2.00, App.Vector(cx, Y_FRONT, 2.00))
        dam = Part.makeCylinder(r_dam_out, 14.15 - WS2812_SHELF_Z, App.Vector(cx, Y_FRONT, WS2812_SHELF_Z)).cut(
            Part.makeCylinder(r_dam_in, 5.00, App.Vector(cx, Y_FRONT, WS2812_SHELF_Z - 0.20))
        )
        # Rear wire exit slot in dam (`+Y` facing central wire tunnel)
        dam = dam.cut(Part.makeBox(6.80, 6.00, 5.00, App.Vector(cx - 3.40, Y_FRONT + 14.00, WS2812_SHELF_Z - 0.30)))

        # Central Sensor & Offset-Magnet Tower (`R = 8.40 mm`, fits inside 8-Bit ID=18.0mm!)
        tower = Part.makeCylinder(TOWER_OUTER_R, 13.70 - 2.00, App.Vector(cx, Y_FRONT, 2.00))

        # Pocket A: Offset Dia 6x3 mm Bias Magnet (`Y = Y_FRONT - 3.92 mm`, `Z = 8.95 .. 11.95 mm`)
        mag_pocket = Part.makeCylinder(MAG_POCKET_R, 13.90 - MAG_BOT_Z, App.Vector(cx, Y_FRONT + MAG_OFFSET_Y, MAG_BOT_Z))
        # Pocket B: Centered SS49E Horizontal Seat (`4.80 x 3.35 mm`, `Z = 12.05 .. 13.70 mm`)
        y_hall_c = Y_FRONT + HALL_OFFSET_Y
        ss49_pocket = Part.makeBox(4.80, 3.35, 2.00, App.Vector(cx - 2.40, y_hall_c - 1.675, 12.05))
        lead_slot = Part.makeBox(3.80, 7.50, 9.80, App.Vector(cx - 1.90, y_hall_c + 1.20, 4.20))
        under_ring_wire_ch = Part.makeBox(4.40, 18.50, 2.50, App.Vector(cx - 2.20, y_hall_c + 1.20, WS2812_SHELF_Z - 2.20))

        sub_assy = shelf.fuse(dam).fuse(tower).cut(mag_pocket).cut(ss49_pocket).cut(lead_slot).cut(under_ring_wire_ch)
        plinth = plinth.fuse(sub_assy)

    # 5. Rear Stadium USB-C Bezel (100% inside Walnut Plinth) & Captive ESP32-C3 SuperMini Cradle
    y_back = TRAY_D / 2.0  # +57.00 mm
    usb_bezel = Part.makeBox(13.60, 5.00, 9.80, App.Vector(-6.80, y_back - 3.80, 3.00))
    usb_bulkhead = Part.makeBox(22.00, 1.68, PLINTH_WAIST_Z - 2.00, App.Vector(-11.00, y_back - 3.80 - 1.68, 2.00))
    plinth = plinth.fuse(usb_bulkhead).cut(usb_bezel)

    # Inner USB-C receptacle pass-through (`10.0 mm` wide, `Z = 4.70..8.70` + 45-deg self-supporting V-top)
    usb_pts = [
        App.Vector(-5.00, y_back - 3.50, 4.70),
        App.Vector( 5.00, y_back - 3.50, 4.70),
        App.Vector( 5.00, y_back - 3.50, 8.70),
        App.Vector( 3.70, y_back - 3.50, 10.05),
        App.Vector(-3.70, y_back - 3.50, 10.05),
        App.Vector(-5.00, y_back - 3.50, 8.70),
        App.Vector(-5.00, y_back - 3.50, 4.70),
    ]
    usb_aperture = Part.Face(Part.makePolygon(usb_pts)).extrude(App.Vector(0, -3.00, 0))
    plinth = plinth.cut(usb_aperture)

    # Precision Stepped ESP32-C3 SuperMini Cradle (`18.00 x 22.52 mm` PCB seated at `Z = 3.60 .. 5.20 mm`)
    y_pcb_rear = y_back - 3.80 - 1.68  # +51.52 mm
    y_pcb_front = y_pcb_rear - 22.92   # +28.60 mm
    for sgn in (-1.0, 1.0):
        ledge = Part.makeBox(1.60, 22.92, 1.60, App.Vector(sgn * 8.40 - 0.80, y_pcb_front, 2.00))
        wall = Part.makeBox(1.68, 22.92, 4.20, App.Vector(sgn * (9.20 + 0.84) - 0.84, y_pcb_front, 2.00))
        stop = Part.makeBox(3.60, 1.80, 3.50, App.Vector(sgn * 8.20 - 1.80, y_pcb_front - 1.80, 2.00))
        plinth = plinth.fuse(ledge).fuse(wall).fuse(stop)

    return plinth.removeSplitter()


def build_marble_hemisphere_pair():
    """Builds zero-rattle Dia 22.00 mm printable test-sphere hemisphere + sleeve around a Dia 16.00 mm steel ball."""
    sph_f = Part.makeSphere(MARBLE_R, App.Vector(0, 0, 0)).common(
        Part.makeBox(26.0, 26.0, 14.0, App.Vector(-13.0, -13.0, 0.0))
    )
    z_split = 8.12 * math.sqrt(0.5)
    core_low = Part.makeSphere(8.12, App.Vector(0, 0, 0)).common(
        Part.makeBox(20.0, 20.0, z_split, App.Vector(-10.0, -10.0, 0.0))
    )
    core_cone = Part.makeCone(z_split, 0.80, z_split - 0.80, App.Vector(0, 0, z_split))
    core_cavity = core_low.fuse(core_cone)

    sleeve = Part.makeCylinder(9.75, 2.30, App.Vector(0, 0, 0.0)).cut(
        Part.makeCylinder(8.95, 3.00, App.Vector(0, 0, -0.2))
    )
    g_cyl = Part.makeCylinder(9.88, 1.30, App.Vector(0, 0, -0.05))
    g_cone = Part.makeCone(9.88, 8.82, 9.88 - 8.82, App.Vector(0, 0, 1.25))
    groove = g_cyl.fuse(g_cone).cut(Part.makeCylinder(8.82, 3.00, App.Vector(0, 0, -0.20)))
    hemi = sph_f.cut(groove).cut(core_cavity).removeSplitter()
    return hemi, sleeve


def build_marbles_plate():
    """Exports 1 complete test sphere (2 hemispheres + 1 alignment sleeve) for Solo Pebble."""
    hemi_proto, sleeve_proto = build_marble_hemisphere_pair()
    h1 = hemi_proto.copy()
    h1.translate(App.Vector(-13.5, 0.0, 0.0))
    h2 = hemi_proto.copy()
    h2.translate(App.Vector(13.5, 0.0, 0.0))
    s1 = sleeve_proto.copy()
    s1.translate(App.Vector(0.0, 24.0, 0.0))
    return [h1, h2, s1]


def make_channel_sphere(cx, t_norm, clearance_eps=0.06):
    """Places a Dia 22.00 mm sphere along channel `cx` at normalized stroke `t_norm in [0=Rear, 1=Front]`."""
    yv = Y_REAR + (Y_FRONT - Y_REAR) * t_norm
    zv = saddle_ball_center_z(yv) + clearance_eps
    return Part.makeSphere(MARBLE_R, App.Vector(cx, yv, zv))


def audit_print_overhangs_and_islands(shape, name, max_bridge_span_mm=9.5, min_bed_area_mm2=500.0):
    """Audits Z=0 bed adhesion, verifies zero mid-air floating islands, and bounds max bridge span."""
    bed_faces = [f for f in shape.Faces if abs(f.BoundBox.ZMin) <= 0.02 and abs(f.BoundBox.ZMax) <= 0.02]
    bed_area = sum(f.Area for f in bed_faces)
    print(f"  [Print Audit: {name}] Bed contact area at Z=0: {bed_area:.1f} mm^2 ({len(bed_faces)} face(s))")
    assert bed_area >= min_bed_area_mm2, f"{name} has insufficient Z=0 bed adhesion ({bed_area:.1f} mm^2)!"

    floating_solids = [i for i, s in enumerate(shape.Solids) if s.BoundBox.ZMin > 0.02]
    assert len(floating_solids) == 0, f"{name} has floating mid-air solids: {floating_solids}"

    bad_spans = []
    max_seen_span = 0.0
    for idx, f in enumerate(shape.Faces):
        bb = f.BoundBox
        if bb.ZMin > 0.85:
            u0, u1, v0, v1 = f.ParameterRange
            try:
                n = f.normalAt(0.5 * (u0 + u1), 0.5 * (v0 + v1))
                if n.z < -0.05:
                    ang_from_down = math.degrees(math.acos(max(-1.0, min(1.0, -n.z))))
                    overhang_from_vert = 90.0 - ang_from_down
                    if overhang_from_vert > 46.5:
                        span = min(bb.XLength, bb.YLength)
                        max_seen_span = max(max_seen_span, span)
                        if span > max_bridge_span_mm:
                            bad_spans.append((idx, round(span, 2), round(f.Area, 1), round(overhang_from_vert, 1)))
            except Exception:
                pass
    print(f"  [Print Audit: {name}] Max >46.5-deg bridge span: {max_seen_span:.2f} mm (limit <= {max_bridge_span_mm:.1f} mm) | Violations: {len(bad_spans)}")
    assert len(bad_spans) == 0, f"{name} exceeded bridge span limit: {bad_spans}"


def verify_hall_magnetostatics():
    """Verifies 3D Kelvin-inversion Hall sensor bias & return mV for v4.0 offset flux-nulling tower."""
    hall_pt = (0.0, Y_FRONT + HALL_OFFSET_Y, 12.80)
    mag_c = (0.0, Y_FRONT + MAG_OFFSET_Y, MAG_BOT_Z + 1.50)
    ball_c = (0.0, Y_FRONT, saddle_ball_center_z(Y_FRONT))
    Br_T = 1.25
    R, L = 3.0, 3.0
    nr, nphi = 10, 28

    def sim(a_mm):
        bz0 = bzi = 0.0
        hx, hy, hz = hall_pt
        mx, my, mz = mag_c
        cx, cy, cz = ball_c
        a = a_mm * 1e-3
        for sgn, z_face in [(+1.0, mz + L / 2.0), (-1.0, mz - L / 2.0)]:
            for ir in range(nr):
                r_mid = (ir + 0.5) * (R / nr)
                dA = r_mid * (R / nr) * (2.0 * math.pi / nphi) * 1e-6
                qm = sgn * (Br_T / (4.0 * math.pi)) * dA
                for ip in range(nphi):
                    phi = (ip + 0.5) * (2.0 * math.pi / nphi)
                    sx = mx + r_mid * math.cos(phi)
                    sy = my + r_mid * math.sin(phi)
                    sz = z_face
                    dx0, dy0, dz0 = (hx - sx) * 1e-3, (hy - sy) * 1e-3, (hz - sz) * 1e-3
                    bz0 += qm * dz0 / ((dx0*dx0 + dy0*dy0 + dz0*dz0) ** 1.5)
                    vx, vy, vz = (sx - cx) * 1e-3, (sy - cy) * 1e-3, (sz - cz) * 1e-3
                    d = math.sqrt(vx*vx + vy*vy + vz*vz)
                    sq = -(a / d) * qm
                    fp = (a * a) / (d * d)
                    dxi, dyi, dzi = hx*1e-3 - (cx*1e-3 + fp*vx), hy*1e-3 - (cy*1e-3 + fp*vy), hz*1e-3 - (cz*1e-3 + fp*vz)
                    bzi += sq * dzi / ((dxi*dxi + dyi*dyi + dzi*dzi) ** 1.5)
                    dxc, dyc, dzc = (hx - cx)*1e-3, (hy - cy)*1e-3, (hz - cz)*1e-3
                    bzi += (-sq) * dzc / ((dxc*dxc + dyc*dyc + dzc*dzc) ** 1.5)
        return bz0 * 1e4, bzi * 1e4

    b_bias, db_solid = sim(11.00)
    _, db_core16 = sim(8.00)
    mv_solid = db_solid * 1.45
    mv_core16 = db_core16 * 1.45
    print(f"  [Hall Physics] Bias B_z = {b_bias:+.1f} G (Linear range <650G: PASS)")
    print(f"  [Hall Physics] Solid Dia 22mm Sphere:   dB_z = {db_solid:+.1f} G -> dV = {mv_solid:+.1f} mV")
    print(f"  [Hall Physics] Dia 16mm-in-22mm Sphere: dB_z = {db_core16:+.1f} G -> dV = {mv_core16:+.1f} mV")
    assert abs(b_bias) < 550.0 and abs(b_bias + db_solid) < 620.0, "SS49E saturation limit exceeded!"
    assert abs(mv_solid) >= 180.0, f"Solid sphere swing too weak: {mv_solid:.1f} mV"


def save_shape_files(solids_list, name, fcstd_path, stl_path):
    if not isinstance(solids_list, list):
        solids_list = list(solids_list.Solids)
    doc = App.newDocument(name)
    for idx, sol in enumerate(solids_list):
        feat = doc.addObject("Part::Feature", f"{name}_{idx+1}")
        feat.Shape = sol
    doc.recompute()
    doc.saveAs(fcstd_path)

    asm_mesh = Mesh.Mesh()
    for sol in solids_list:
        m = MeshPart.meshFromShape(Shape=sol, LinearDeflection=0.025, AngularDeflection=0.12, Relative=False)
        asm_mesh.addMesh(m)
    asm_mesh.write(stl_path)
    bb = asm_mesh.BoundBox
    vol = sum(s.Volume for s in solids_list)
    print(f"[Exported] {os.path.basename(stl_path)} | BBox: {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm | Vol: {vol/1000.0:.2f} cm^3")


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(out_dir, "previews"), exist_ok=True)

    print("1. Building Part 1: v4.0 Solo Pebble `top_deck` (Top-Face-Down PEI Print & Assembled)...")
    deck_print = build_top_deck(print_orientation=True)
    deck_asm = build_top_deck(print_orientation=False)
    assert deck_print.isValid() and deck_asm.isValid(), "top_deck invalid B-Rep!"

    print("2. Building Part 2: v4.0 Contoured Walnut `base_plinth`...")
    plinth = build_base_plinth()
    assert plinth.isValid(), "base_plinth invalid B-Rep!"

    print("3. Building Part 3: Zero-Rattle Dia 22.00 mm Test Sphere (`presence_marbles`)...")
    marbles_plate = build_marbles_plate()
    for s in marbles_plate:
        assert s.isValid(), "marble plate solid invalid!"

    print("4. Running Printability, Bed-Contact & Overhang Audits (`Supports = OFF`)...")
    audit_print_overhangs_and_islands(deck_print, "top_deck.stl (Top-Face-Down)", max_bridge_span_mm=9.5, min_bed_area_mm2=8000.0)
    audit_print_overhangs_and_islands(plinth, "base_plinth.stl", max_bridge_span_mm=6.5, min_bed_area_mm2=9500.0)
    audit_print_overhangs_and_islands(marbles_plate[0], "presence_marbles (hemisphere)", max_bridge_span_mm=2.0, min_bed_area_mm2=95.0)

    print("5. Running 3D Kelvin-Inversion Hall Flux-Nulling Physics Verification...")
    verify_hall_magnetostatics()

    print("6. Running Multi-Station Kinematic Track & Virtual Electronics Collision Simulation...")
    check_pairs = [
        ("top_deck", deck_asm, "base_plinth", plinth),
    ]

    # Virtual Electronics: 1x 8-Bit WS2812B ring (OD 32 / ID 18), 1x Bias Magnet, 1x SS49E
    for idx, cx in enumerate(CHANNEL_XS):
        ring = Part.makeCylinder(RING_OUTER_R, 2.80, App.Vector(cx, Y_FRONT, WS2812_SHELF_Z + 0.05)).cut(
            Part.makeCylinder(RING_INNER_R, 4.00, App.Vector(cx, Y_FRONT, WS2812_SHELF_Z - 0.40))
        )
        mag = Part.makeCylinder(3.00, 3.00, App.Vector(cx, Y_FRONT + MAG_OFFSET_Y, MAG_BOT_Z + 0.03))
        ss49 = Part.makeBox(4.10, 3.00, 1.55, App.Vector(cx - 2.05, Y_FRONT + HALL_OFFSET_Y - 1.50, 12.10))
        check_pairs.append((f"magnet_{idx+1}", mag, f"ss49e_{idx+1}", ss49))
        for label, comp in [(f"ws2812_8bit_ring_{idx+1}", ring), (f"magnet_{idx+1}", mag), (f"ss49e_{idx+1}", ss49)]:
            check_pairs.append(("top_deck", deck_asm, label, comp))
            check_pairs.append(("base_plinth", plinth, label, comp))

    # Virtual ESP32-C3 SuperMini PCB + USB-C receptacle + external USB-C cable overmold + UNCUT SYB-170 breadboard!
    y_back = TRAY_D / 2.0
    y_pcb_rear = y_back - 3.80 - 1.68 - 0.10
    esp_pcb = Part.makeBox(18.00, 22.52, 1.60, App.Vector(-9.00, y_pcb_rear - 22.52, 3.65))
    esp_usbc = Part.makeBox(8.94, 7.30, 3.20, App.Vector(-4.47, y_pcb_rear - 6.00, 5.25))
    usb_cable_overmold = Part.makeBox(12.20, 18.00, 6.10, App.Vector(-6.10, y_back - 3.50, 3.80))
    # Full UNCUT SYB-170 Mini Breadboard (`35.0 x 45.0 x 8.5 mm`) + `7.5 mm` Jumper Loop Headroom (`16.0 mm` total!)
    syb170_breadboard = Part.makeBox(35.00, 45.00, 16.00, App.Vector(19.00, -22.50, 2.25))
    for label, comp in [
        ("esp32c3_pcb", esp_pcb),
        ("esp32c3_usbc", esp_usbc),
        ("usbc_cable_overmold", usb_cable_overmold),
        ("uncut_syb170_and_jumpers", syb170_breadboard),
    ]:
        check_pairs.append(("top_deck", deck_asm, label, comp))
        check_pairs.append(("base_plinth", plinth, label, comp))

    # Kinematic range-of-motion sweep along Centered Thumb-Roll Track (`t = 0.00, 0.25, 0.50, 0.75, 1.00`)
    for t_step in [0.00, 0.25, 0.50, 0.75, 1.00]:
        sph_t = make_channel_sphere(0.0, t_step)
        check_pairs.append(("top_deck", deck_asm, f"rolling_sphere_t={t_step:.2f}", sph_t))

    for n1, s1, n2, s2 in check_pairs:
        inter = s1.common(s2)
        print(f"  Collision({n1} vs {n2}) = {inter.Volume:.6f} mm^3")
        assert inter.Volume == 0.0, f"Collision detected between {n1} and {n2}: {inter.Volume:.6f} mm^3!"
    print("PASS: 0.000000 mm^3 collision across all enclosure, 8-Bit ring, uncut SYB-170, USB-C overmold & kinematic roll stations!")

    # Export print-ready STLs & FCStd files
    save_shape_files([deck_print], "TopDeck", os.path.join(out_dir, "top_deck.FCStd"), os.path.join(out_dir, "top_deck.stl"))
    save_shape_files([plinth], "BasePlinth", os.path.join(out_dir, "base_plinth.FCStd"), os.path.join(out_dir, "base_plinth.stl"))
    save_shape_files(marbles_plate, "PresenceMarbles", os.path.join(out_dir, "presence_marbles.FCStd"), os.path.join(out_dir, "presence_marbles.stl"))

    # Full Assembled Showcase Model (Single sphere rolled forward into Front Active Nest!)
    m_active = make_channel_sphere(0.0, 1.0)
    asm_parts = [deck_asm, plinth, m_active]
    save_shape_files(asm_parts, "MarbleTrayAssembly", os.path.join(out_dir, "model.FCStd"), os.path.join(out_dir, "model.stl"))

    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
