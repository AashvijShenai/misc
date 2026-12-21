#!/usr/bin/env python3
"""Parametric FreeCAD Precision Internals, OpenCASCADE Collision Simulator & Base Exporter
for the Modular Robotic Soot Sprite (Susuwatari) — v3.0 Option A (Sculpted Fluffy All-SG90).

Hybrid Pipeline:
  1. `soot_sprite.py` (this script):
     - Builds all precision mechanical B-Rep solids in FreeCAD OpenCASCADE:
       * `c1_coaster_base` (sleek 12 mm tall x Ø 78 mm low-profile weighted coaster plinth
         housing stationary VL53L0X ToF + A3144 Hall sensors in the front dark bezel — ZERO
         chin hole on the character! — twin ballast pockets, SG90 #1 Yaw, and flush underside
         24 x 0.50 mm cartouche Maker's Mark via tools/maker_mark.py).
       * `c1_yaw_turntable` & `c1_pitch_dock` (2-axis SG90 gimbal tucked completely INSIDE
         the plump lower soot belly — zero visible lollipop neck! — w/ 3-lug C1/C3 bayonet).
       * `core_electronics_tray` (spacious rear deck for ESP32-C3 SuperMini, optional HW-566,
         optional 600 mAh LiPo, optional 10 mm coin vibro cup, wide Dupont wire pass-throughs).
       * `eye_carrier_mech` (mounts completely INSIDE the soot dome — ZERO external visor or
         exposed face screws! — holding 2x standard SG90 eye servos + dual eyeball bearings).
       * `eyeball_left/right` (HUGE Ø 26.0 mm glossy orbs at 28.0 mm close-set Ghibli pitch w/
         chunky m~1.32 mm sector gears), `pupil_left/right` (Ø 11.4 mm matte-black domes), AND
         `catchlight_left/right` (Ø 2.6 mm glossy white specular sparkle pins!).
       * `servo_gear_left/right` (chunky sector gears locking onto standard nylon SG90 horns!).
       * `lcd_inner_cradle` (Optional Plate 4: mounts 51x20 mm Waveshare 0.71" Double-Eye LCD
         completely from the INSIDE behind the exact same two Ø 27.1 mm circular eye sockets!).
       * `arm_left/right` (seamless tucked-in organic stick arms w/ 3-finger paws, zero giant
         shoulder balls!), `foot_left/right` (adorable tiny stubby soot feet peeking under the
         front lower skirt!), `konpeito_bottom/top` (6x2 mm magnet pocket), & `coal_chunk`.
     - Exports exact FreeCAD precision interior cutter/insert STLs (`shell_upper_inner_insert.stl`,
       `shell_lower_bayonet_insert.stl`, `eye_socket_cutters.stl`, etc.) for `sculpt_soot_shell.py`
       so the sculpted Blender fluffy soot shell mates with Swiss-watch accuracy!
     - Runs STRICT OpenCASCADE static, 4x SG90 hardware keep-out, +/-35 deg eyeball/gear-mesh,
       and +/-45 deg yaw x +/-14 deg pitch gimbal collision verification (target = 0.0000 mm³).
  2. `sculpt_soot_shell.py` (run in Blender right after):
     - Sculpts ~230 organic, print-friendly Studio Ghibli soot-flame tufts over the plump
       Ø 96 x 84 mm oblate body, performs Exact Boolean union/subtraction with the FreeCAD
       precision interior cavities & bayonet lock, audits 100% watertightness + zero collision
       against ALL moving parts across full range of motion, packs `soot_sprite_a1_plates.3mf`
       (with Fuzzy Skin metadata), and renders multi-view studio diagnostics!

Run:
    python3 projects/soot_sprite/soot_sprite.py
"""

import math
import os
import sys

for _fc_dir in ("/usr/lib/freecad-python3/lib", "/usr/lib/freecad/lib"):
    if os.path.isdir(_fc_dir) and _fc_dir not in sys.path:
        sys.path.append(_fc_dir)

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import FreeCAD as App
import Mesh
import Part

from maker_mark import apply_maker_mark

# ==============================================================================
# 1. TOP-LEVEL PARAMETRIC DIMENSIONS & BAMBU LAB A1 TOLERANCES (mm)
# ==============================================================================
NOZZLE_DIA = 0.40
LINE_WIDTH = 0.42
WALL_4P = 1.68          # 4 solid perimeters (4 * 0.42)
WALL_3P = 1.26          # 3 solid perimeters (3 * 0.42)
CLEAR_SLIDE = 0.20      # Sliding / rotating / bayonet clearance
CLEAR_SNAP = 0.15       # Snug snap-fit clearance
CLEAR_POCKET = 0.25     # Electronic module / servo housing pocket clearance
M2_TAP_DIA = 1.65       # Direct M2 self-tapping pilot hole
M2_CLEAR_DIA = 2.25     # M2 free-pass clearance hole

# Global Assembly Coordinates (-Y = Front, +Y = Rear, +Z = Up, Z=0 = Desk)
# Plump Mochi-Shaped Oblate Superellipsoid Base Shell:
#   (r / RX_OUTER)^P_BODY + (|z - Z_BODY| / RZ_OUTER)^P_BODY = 1
RX_OUTER = 48.0         # 96.0 mm smooth core width (~106 mm across sculpted soot tufts!)
RZ_OUTER = 41.0         # 82.0 mm core height (~92 mm w/ fluffy crown tufts!)
RX_INNER = RX_OUTER - 2.2  # 45.8 mm clear inner horizontal radius (robust under tufts!)
RZ_INNER = RZ_OUTER - 2.2  # 38.8 mm clear inner vertical radius
P_BODY = 2.45           # Plump Studio Ghibli mochi curve!
Z_BODY = 56.5           # Center of plump soot body (crown ~97.5 mm, tufts ~103 mm!)
Z_SPLIT = 46.5          # Clean horizontal shell split hidden inside fluffy soot tufts!
Z_SKIRT_BOT = 22.8      # Low skirt rim hovering ~10.8 mm over 12 mm coaster (clears +/-14 deg!)

# Standard SG90 / MG90S Servo Envelope (ALL 4 SERVOS ARE IDENTICAL SG90s!)
SG90_L = 22.5
SG90_W = 12.0
SG90_H = 22.5
SG90_TAB_L = 32.2
SG90_TAB_Z = 15.8
SG90_TAB_T = 2.5
SG90_SHAFT_OFF = 5.9

# Soulful HUGE Close-Set Studio Ghibli Eyes (ZERO external visor or face screws!)
EYE_DIA = 26.0
EYE_R = EYE_DIA / 2.0        # 13.0 mm
MECH_EYE_HALF_PITCH = 14.0   # 28.0 mm center-to-center (only 2.0 mm soot bridge between eyes!!)
Z_EYE = 61.0                 # Soulful expressive center-front eye height
Y_EYEBALL = -34.4            # Front pole at Y = -47.4 mm (bold glossy orbs peeking out of tufts!)
EYE_APERTURE_R = EYE_R + 0.55  # 13.55 mm -> Ø 27.1 mm seamless circular soot openings
PUPIL_DIA = 11.4             # Large adorable anime/Ghibli black pupil (44% of eye dia!)
CATCHLIGHT_DIA = 2.6         # Snap-in white specular sparkle dot on upper-right of each pupil!

# Module A: 2x Standard SG90 Eye Servos upright directly behind eyeballs (shaft on INNER end!)
SERVO_EYE_X_INNER = 5.6       # Inner body edge (tabs at +/-0.75 -> 1.5 mm center gap!)
SERVO_EYE_X_SHAFT = SERVO_EYE_X_INNER + SG90_SHAFT_OFF  # +/-11.5 mm
SERVO_EYE_Y_CENTER = -14.8    # Body Y spans -20.8 .. -8.8 mm (+2.0 mm behind eyeballs at -22.8!)
SERVO_EYE_Z_BOT = 51.0        # Sits cleanly above equator tray (Z=48.2 mm)
SERVO_EYE_Z_TOP = SERVO_EYE_Z_BOT + SG90_H  # 73.5 mm (SG90 shaft reaches 77.7 mm!)
GEAR_Z_BOT = 76.4             # 0.40 mm clear above eye_carrier_mech upper_bar (76.0 mm)!
GEAR_THICK = 3.0
GEAR_CD = math.hypot(SERVO_EYE_X_SHAFT - MECH_EYE_HALF_PITCH, SERVO_EYE_Y_CENTER - Y_EYEBALL)
GEAR_PITCH_R = 0.5 * GEAR_CD  # Exact 1:1 meshing pitch radius (~10.57 mm -> chunky m~1.32 mm!)

# Module B: Optional Waveshare 0.71" Double-Eye LCD (51.0 x 20.0 mm, 31.0 mm eye pitch)
# Fits 100% INSIDE the exact same Ø 27.1 mm circular soot openings from the rear!
LCD_EYE_HALF_PITCH = 15.5
LCD_PCB_T = 4.2
LCD_APERTURE_DIA = 18.2

# Sleek Low-Profile Weighted Coaster Base + Hidden 2-Axis SG90 Gimbal
COASTER_R = 39.0        # Ø 78.0 mm sleek gallery-style dark coaster plinth
COASTER_H = 12.0        # 12.0 mm tall — houses VL53L0X + A3144 cleanly inside front dark bezel!
BASE_FLOOR_T = 3.0      # Solid Z=0 floor for flush 24 x 0.50 mm cartouche Maker's Mark
SG90_YAW_Z_BOT = 3.2    # SG90 #1 upright inside coaster center (top at 25.7 mm, hidden in belly!)
Z_TURNTABLE_BOT = 26.8
Z_PITCH_AXIS = 35.6     # Horizontal pitch pivot axis (Y=0, Z=35.6); SG90 #2 Z = 29.6..41.6 mm
SG90_PITCH_X0 = -12.5   # Centered SG90 #2 X = -12.5..+10.0 mm
MAX_PITCH_SWEEP = 14.0  # Expressive +/-14 deg lean forward/back while hiding gimbal completely!

# Standardized C1/C3 3-Lug Twist-Lock Bayonet Interface
BAYONET_Z0 = 43.2
BAYONET_R_IN = 23.6
BAYONET_R_RING = 25.4
BAYONET_LUG_R = 27.4
BAYONET_LUG_ANG_DEG = 24.0

# Interactive Props
KONPEITO_R = 12.5
MAGNET_DIA = 6.0
MAGNET_H = 2.0


# ==============================================================================
# 2. GEOMETRY HELPERS
# ==============================================================================
def make_superellipsoid_revolve(rx, rz, p_exp, z_center, n_pts=48):
    """Build a smooth plump mochi-like oblate superellipsoid via 360-deg B-Rep revolution."""
    pts = []
    for i in range(n_pts + 1):
        t = -0.5 * math.pi + math.pi * (i / float(n_pts))
        ct = max(0.0, math.cos(t))
        st = math.sin(t)
        r = rx * (ct ** (2.0 / p_exp))
        z = z_center + rz * math.copysign(abs(st) ** (2.0 / p_exp), st)
        pts.append(App.Vector(r, 0.0, z))
    pts[0] = App.Vector(0.0, 0.0, z_center - rz)
    pts[-1] = App.Vector(0.0, 0.0, z_center + rz)
    # Close along Z-axis
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.revolve(App.Vector(0, 0, z_center), App.Vector(0, 0, 1), 360.0)


def make_stadium_prism_y(lobe_x, lobe_r, y0, y1, z_center):
    length = y1 - y0
    c_l = Part.makeCylinder(lobe_r, length, App.Vector(-lobe_x, y0, z_center), App.Vector(0, 1, 0))
    c_r = Part.makeCylinder(lobe_r, length, App.Vector(lobe_x, y0, z_center), App.Vector(0, 1, 0))
    box = Part.makeBox(2.0 * lobe_x, length, 2.0 * lobe_r, App.Vector(-lobe_x, y0, z_center - lobe_r))
    return c_l.fuse(c_r).fuse(box).removeSplitter()


def make_stadium_prism_z(half_dx, lobe_r, z0, z1, cx=0.0, cy=0.0):
    h = z1 - z0
    c_l = Part.makeCylinder(lobe_r, h, App.Vector(cx - half_dx, cy, z0), App.Vector(0, 0, 1))
    c_r = Part.makeCylinder(lobe_r, h, App.Vector(cx + half_dx, cy, z0), App.Vector(0, 0, 1))
    box = Part.makeBox(2.0 * half_dx, 2.0 * lobe_r, h, App.Vector(cx - half_dx, cy - lobe_r, z0))
    return c_l.fuse(c_r).fuse(box).removeSplitter()


def make_box_centered_xy(lx, ly, lz, cx=0.0, cy=0.0, z0=0.0):
    return Part.makeBox(lx, ly, lz, App.Vector(cx - 0.5 * lx, cy - 0.5 * ly, z0))


def make_chamfered_cylinder(r, h, z0=0.0, chamfer_bot=0.5, chamfer_top=0.0):
    pts = [App.Vector(0.0, 0.0, z0)]
    if chamfer_bot > 0:
        pts.append(App.Vector(r - chamfer_bot, 0.0, z0))
        pts.append(App.Vector(r, 0.0, z0 + chamfer_bot))
    else:
        pts.append(App.Vector(r, 0.0, z0))
    if chamfer_top > 0:
        pts.append(App.Vector(r, 0.0, z0 + h - chamfer_top))
        pts.append(App.Vector(r - chamfer_top, 0.0, z0 + h))
    else:
        pts.append(App.Vector(r, 0.0, z0 + h))
    pts.append(App.Vector(0.0, 0.0, z0 + h))
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).revolve(App.Vector(0, 0, z0), App.Vector(0, 0, 1), 360.0)


def make_sector_gear(
    cx, cy, z0, thickness, pitch_r, n_teeth_equiv,
    aim_angle_deg, arc_span_deg, hub_r=4.2, bore_r=0.0,
    phase_shift_teeth=0.0, backlash_mm=0.26
):
    m = (2.0 * pitch_r) / float(n_teeth_equiv)
    addendum = 0.72 * m
    dedendum = 1.05 * m
    r_tip = pitch_r + addendum
    r_root = max(hub_r + 0.40, pitch_r - dedendum)
    tooth_pitch_rad = 2.0 * math.pi / float(n_teeth_equiv)
    ang_backlash = backlash_mm / pitch_r
    half_tooth_pitch = 0.25 * tooth_pitch_rad - 0.5 * ang_backlash
    half_tooth_tip = half_tooth_pitch * 0.56
    half_tooth_root = half_tooth_pitch * 1.18

    aim_rad = math.radians(aim_angle_deg)
    half_span = math.radians(0.5 * arc_span_deg)
    solid = Part.makeCylinder(hub_r, thickness, App.Vector(cx, cy, z0), App.Vector(0, 0, 1))

    n_arc = 28
    rim_pts = [App.Vector(cx, cy, z0)]
    for i in range(n_arc + 1):
        a = (aim_rad - half_span) + (2.0 * half_span) * (i / float(n_arc))
        rim_pts.append(App.Vector(cx + r_root * math.cos(a), cy + r_root * math.sin(a), z0))
    rim_pts.append(rim_pts[0])
    solid = solid.fuse(Part.Face(Part.makePolygon(rim_pts)).extrude(App.Vector(0, 0, thickness)))

    k_max = int(math.ceil(half_span / tooth_pitch_rad)) + 1
    for k in range(-k_max, k_max + 1):
        a_c = aim_rad + (k + phase_shift_teeth) * tooth_pitch_rad
        if abs(a_c - aim_rad) > half_span - 0.35 * tooth_pitch_rad:
            continue
        r_in = r_root - 0.8
        t_pts = [
            App.Vector(cx + r_in * math.cos(a_c - half_tooth_root), cy + r_in * math.sin(a_c - half_tooth_root), z0),
            App.Vector(cx + r_root * math.cos(a_c - half_tooth_root), cy + r_root * math.sin(a_c - half_tooth_root), z0),
            App.Vector(cx + r_tip * math.cos(a_c - half_tooth_tip), cy + r_tip * math.sin(a_c - half_tooth_tip), z0),
            App.Vector(cx + r_tip * math.cos(a_c + half_tooth_tip), cy + r_tip * math.sin(a_c + half_tooth_tip), z0),
            App.Vector(cx + r_root * math.cos(a_c + half_tooth_root), cy + r_root * math.sin(a_c + half_tooth_root), z0),
            App.Vector(cx + r_in * math.cos(a_c + half_tooth_root), cy + r_in * math.sin(a_c + half_tooth_root), z0),
        ]
        t_pts.append(t_pts[0])
        solid = solid.fuse(Part.Face(Part.makePolygon(t_pts)).extrude(App.Vector(0, 0, thickness)))

    if bore_r > 0:
        solid = solid.cut(Part.makeCylinder(bore_r, thickness + 2.0, App.Vector(cx, cy, z0 - 1.0)))
    return solid.removeSplitter()


def arm_socket_axis(side=+1):
    """Hidden tucked cheek arm socket axis emerging cleanly from between side soot tufts!"""
    s = float(side)
    p_in = App.Vector(s * 39.5, -18.5, 52.8)
    p_out = App.Vector(s * 48.0, -22.5, 51.8)
    return p_in, p_out


def make_arm(side=+1):
    """Graceful tucked Studio Ghibli stick arm (NO bulbous robot shoulder!) arching inward
    with delicate 3-finger splayed paws framing the front chest/coal chunk."""
    s = float(side)
    p_in, p_out = arm_socket_axis(side)
    axis = p_out.sub(p_in).normalize()
    p0 = p_in.add(axis.multiply(1.6))       # Snap-in root peg inside dome socket
    p1 = p_out.add(axis.multiply(3.0))      # Smooth exit past soot tuft tips!
    p2 = App.Vector(s * 46.5, -36.5, 43.0)  # Gentle elbow bend
    p3 = App.Vector(s * 24.5, -49.5, 39.5)  # Delicate wrist poised to cradle coal!

    def _capsule(a, b, r):
        vec = b.sub(a)
        return Part.makeCylinder(r, vec.Length, a, vec).fuse(Part.makeSphere(r, a)).fuse(Part.makeSphere(r, b))

    plug_vec = p1.sub(p0)
    plug = Part.makeCylinder(2.00, plug_vec.Length, p0, plug_vec)
    arm = plug.fuse(_capsule(p1, p2, 1.95)).fuse(_capsule(p2, p3, 1.65)).fuse(Part.makeSphere(2.25, p3))

    # Cute dainty 3-finger paws curved warmly inward
    f_specs = [
        (App.Vector(-s * 5.2, -2.2, 2.2), 0.95),
        (App.Vector(-s * 6.5, -2.8, 0.0), 1.00),
        (App.Vector(-s * 5.4, -2.0, -2.0), 0.95),
    ]
    for dv, fr in f_specs:
        arm = arm.fuse(_capsule(p3, p3.add(dv), fr))

    return arm.removeSplitter()


def foot_socket_pos(side=+1):
    """Underside front skirt socket for tiny dangling stubby soot feet."""
    return App.Vector(float(side) * 14.5, -22.8, Z_SKIRT_BOT)


def make_foot(side=+1):
    """Adorable tiny stubby black Ghibli soot foot peeking out beneath the lower front tufts!
    Tiptoes cleanly at Z = 19.6 mm so even at full 14 deg forward lean it clears Z = 12.0 coaster!"""
    s = float(side)
    top = foot_socket_pos(side)
    peg = Part.makeCylinder(1.85, 3.6, App.Vector(top.x, top.y, top.z + 0.25))
    p_ank_top = App.Vector(top.x, top.y, top.z - 0.15)
    p_heel = App.Vector(top.x + s * 0.6, top.y - 1.2, 20.3)
    p_toe = App.Vector(top.x + s * 1.8, top.y - 5.6, 20.3)

    def _cap(a, b, r):
        v = b.sub(a)
        return Part.makeCylinder(r, v.Length, a, v).fuse(Part.makeSphere(r, a)).fuse(Part.makeSphere(r, b))

    leg = _cap(p_ank_top, p_heel, 1.75)
    foot_pad = _cap(p_heel, p_toe, 1.85)
    bulb = Part.makeSphere(2.05, p_toe)
    foot = peg.fuse(leg).fuse(foot_pad).fuse(bulb)
    foot = foot.common(Part.makeBox(120, 120, 40, App.Vector(-60, -80, 19.3)))
    return foot.removeSplitter()


# ==============================================================================
# 3. HARDWARE KEEP-OUT SOLIDS (ALL 4x SG90s + Coaster Sensors + Core MCU)
# ==============================================================================
def build_hardware_keepouts():
    hw = {}

    # 1. Bare ESP32-C3 SuperMini (18.0 x 22.5 x 4.5 mm), USB-C facing +Y rear
    hw["esp32c3_supermini"] = make_box_centered_xy(18.0, 22.5, 4.5, cx=0.0, cy=17.5, z0=50.8)

    # 2. Optional HW-566 Expansion Board (37.8 x 22.6 x 11.7 mm)
    hw["expansion_hw566"] = make_box_centered_xy(37.8, 22.6, 11.7, cx=0.0, cy=17.5, z0=50.8)

    # 3. Optional 600 mAh LiPo (40.0 x 25.0 x 7.0 mm) perched cleanly above MCU bay
    hw["lipo_600mah"] = make_box_centered_xy(40.0, 25.0, 7.0, cx=0.0, cy=16.5, z0=65.5)

    # 4. VL53L0X ToF (13.3 x 3.0 x 9.6 mm) tucked STATIONARY inside underside pocket of c1_coaster_base!
    hw["vl53l0x"] = make_box_centered_xy(13.3, 3.0, 9.6, cx=0.0, cy=-34.0, z0=0.4)

    # 5. A3144 Hall Sensor (4.2 x 3.0 x 4.2 mm) tucked inside front underside rim of c1_coaster_base
    hw["hall_a3144"] = make_box_centered_xy(4.2, 3.0, 4.2, cx=12.5, cy=-33.0, z0=2.5)

    # 6. Optional 10 mm Coin Vibromotor cup reserved on tray right flank (skip in Stage 1!)
    hw["coin_vibro_opt"] = Part.makeCylinder(5.0, 3.0, App.Vector(28.0, 12.0, 50.8))

    # 7. 2x Standard SG90 Eye Servos (shaft on INNER end X = +/-11.5 mm)
    for side, tag in ((-1, "L"), (+1, "R")):
        x0 = SERVO_EYE_X_INNER if side > 0 else -(SERVO_EYE_X_INNER + SG90_L)
        body = Part.makeBox(
            SG90_L, SG90_W, SG90_H,
            App.Vector(x0, SERVO_EYE_Y_CENTER - 0.5 * SG90_W, SERVO_EYE_Z_BOT)
        )
        tabs = Part.makeBox(
            SG90_TAB_L, SG90_W, SG90_TAB_T,
            App.Vector(x0 - 0.5 * (SG90_TAB_L - SG90_L), SERVO_EYE_Y_CENTER - 0.5 * SG90_W, SERVO_EYE_Z_BOT + SG90_TAB_Z)
        )
        shaft = Part.makeCylinder(
            2.4, 4.2, App.Vector(side * SERVO_EYE_X_SHAFT, SERVO_EYE_Y_CENTER, SERVO_EYE_Z_TOP)
        )
        hw[f"servo_eye_{tag}"] = body.fuse(tabs).fuse(shaft)

    # 8. Optional Waveshare 0.71" Double-Eye LCD PCB (51.0 x 20.0 x 4.2 mm stadium)
    #    Mounted cleanly from the INSIDE directly behind the two seamless circular eye sockets!
    hw["waveshare_dual_lcd"] = make_stadium_prism_y(
        LCD_EYE_HALF_PITCH, 10.0, -39.5, -39.5 + LCD_PCB_T, Z_EYE
    )

    # 9. SG90 #1 (Yaw Servo) upright inside c1_coaster_base, shaft at (0, 0)
    y_body0 = -SG90_SHAFT_OFF
    s_yaw_body = Part.makeBox(SG90_W, SG90_L, SG90_H, App.Vector(-0.5 * SG90_W, y_body0, SG90_YAW_Z_BOT))
    s_yaw_tabs = Part.makeBox(
        SG90_W, SG90_TAB_L, SG90_TAB_T,
        App.Vector(-0.5 * SG90_W, y_body0 - 0.5 * (SG90_TAB_L - SG90_L), SG90_YAW_Z_BOT + SG90_TAB_Z)
    )
    s_yaw_shaft = Part.makeCylinder(2.4, 4.0, App.Vector(0.0, 0.0, SG90_YAW_Z_BOT + SG90_H))
    hw["servo_yaw"] = s_yaw_body.fuse(s_yaw_tabs).fuse(s_yaw_shaft)

    # 10. SG90 #2 (Pitch Servo) horizontal inside c1_yaw_turntable
    s_pit_body = Part.makeBox(
        SG90_H, SG90_L, SG90_W,
        App.Vector(SG90_PITCH_X0, -SG90_SHAFT_OFF, Z_PITCH_AXIS - 0.5 * SG90_W)
    )
    s_pit_tabs = Part.makeBox(
        SG90_TAB_T, SG90_TAB_L, SG90_W,
        App.Vector(
            SG90_PITCH_X0 + SG90_TAB_Z,
            -SG90_SHAFT_OFF - 0.5 * (SG90_TAB_L - SG90_L),
            Z_PITCH_AXIS - 0.5 * SG90_W,
        )
    )
    s_pit_shaft = Part.makeCylinder(
        2.4, 4.2, App.Vector(SG90_PITCH_X0 + SG90_H, 0.0, Z_PITCH_AXIS), App.Vector(1, 0, 0)
    )
    hw["servo_pitch"] = s_pit_body.fuse(s_pit_tabs).fuse(s_pit_shaft)

    return hw


# ==============================================================================
# 4. CAD PART GENERATORS (Precision B-Rep Core + Shell Reference Envelopes)
# ==============================================================================
def build_smooth_shell_envelopes():
    """Build exact B-Rep smooth upper & lower plump soot shells (used for OpenCASCADE
    collision checks AND exported as exact interior/cavity guides for Blender tuft sculpting!)."""
    outer = make_superellipsoid_revolve(RX_OUTER, RZ_OUTER, P_BODY, Z_BODY)
    inner = make_superellipsoid_revolve(RX_INNER, RZ_INNER, P_BODY, Z_BODY)

    # Gentle interior conical zenith so top ceiling prints cleanly support-free
    roof_cone = Part.makeCone(16.0, 0.6, 13.0, App.Vector(0, 0, Z_BODY + RZ_INNER - 13.0))
    inner_cav = inner.common(
        Part.makeBox(140, 140, (Z_BODY + RZ_INNER - 3.5), App.Vector(-70, -70, 0)).fuse(roof_cone)
    )

    shell = outer.cut(inner_cav)
    upper = shell.common(Part.makeBox(140, 140, 90, App.Vector(-70, -70, Z_SPLIT)))

    # Cut ONLY TWO seamless circular eye openings (Ø 27.1 mm) — ZERO ski-goggle visor, ZERO face screws!
    eye_cutters = None
    for side in (-1, +1):
        ec = Part.makeCylinder(
            EYE_APERTURE_R, 30.0,
            App.Vector(side * MECH_EYE_HALF_PITCH, Y_EYEBALL - 26.0, Z_EYE), App.Vector(0, 1, 0)
        )
        eye_cutters = ec if eye_cutters is None else eye_cutters.fuse(ec)
    upper = upper.cut(eye_cutters)

    # Cheek arm sockets hidden neatly in the side soot wall
    arm_cutters = None
    for side in (-1, +1):
        p_in, p_out = arm_socket_axis(side)
        vec = p_out.sub(p_in)
        pad = Part.makeCylinder(3.8, vec.Length, p_in, vec).common(outer).common(Part.makeBox(140, 140, 90, App.Vector(-70, -70, Z_SPLIT + 0.2)))
        bore = Part.makeCylinder(2.22, vec.Length + 12.0, p_in, vec)
        upper = upper.fuse(pad).cut(bore)
        arm_cutters = bore if arm_cutters is None else arm_cutters.fuse(bore)

    # Rear USB-C service slot (+Y side, hidden cleanly in back tufts)
    usbc_cut = Part.makeBox(16.0, 26.0, 10.0, App.Vector(-8.0, 32.0, 49.5))
    upper = upper.cut(usbc_cut)

    # Lower plump skirt extending down to Z_SKIRT_BOT = 22.8 mm (hides entire 2-axis SG90 gimbal!)
    lower = shell.common(Part.makeBox(140, 140, Z_SPLIT - Z_SKIRT_BOT - 0.05, App.Vector(-70, -70, Z_SKIRT_BOT)))

    # Internal alignment step lip rising 1.8 mm into upper dome
    # Calculate exact inner radius of superellipsoid at Z_SPLIT = 46.5 mm (dz = 10.0 mm)
    f_split = (1.0 - (abs(Z_SPLIT - Z_BODY) / RZ_INNER) ** P_BODY) ** (1.0 / P_BODY)
    r_in_split = RX_INNER * f_split  # ~45.05 mm
    r_lip_out = r_in_split - 0.30
    r_lip_in = r_lip_out - WALL_3P
    lip = (
        Part.makeCylinder(r_lip_out, 1.8, App.Vector(0, 0, Z_SPLIT - 0.1))
        .cut(Part.makeCylinder(r_lip_in, 2.4, App.Vector(0, 0, Z_SPLIT - 0.3)))
        .cut(Part.makeBox(28, 25, 5, App.Vector(-14, 34, Z_SPLIT - 1)))
    )

    # Standardized 3-lug Bayonet Receiver Ring (Z = 41.2 .. 46.3 mm)
    r_bay_clear = BAYONET_R_RING + CLEAR_SLIDE       # 25.60 mm
    r_bay_lug_clear = BAYONET_LUG_R + CLEAR_SLIDE    # 27.60 mm

    ring_upper = (
        Part.makeCylinder(RX_INNER + 2.0, 1.6, App.Vector(0, 0, 44.75))
        .cut(Part.makeCylinder(r_bay_clear, 2.2, App.Vector(0, 0, 44.5)))
        .common(outer)
    )
    hook_ring = (
        Part.makeCylinder(RX_INNER + 2.0, 1.7, App.Vector(0, 0, 41.2))
        .cut(Part.makeCylinder(r_bay_clear, 2.2, App.Vector(0, 0, 41.0)))
        .common(outer)
    )
    hooks = None
    for deg in (90.0, 210.0, 330.0):
        a0 = math.radians(deg - 16.0)
        a1 = math.radians(deg + 16.0)
        pts = [
            App.Vector(0, 0, 41.0),
            App.Vector(55.0 * math.cos(a0), 55.0 * math.sin(a0), 41.0),
            App.Vector(55.0 * math.cos(0.5 * (a0 + a1)), 55.0 * math.sin(0.5 * (a0 + a1)), 41.0),
            App.Vector(55.0 * math.cos(a1), 55.0 * math.sin(a1), 41.0),
            App.Vector(0, 0, 41.0),
        ]
        wedge = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, 0, 2.2))
        h_sec = hook_ring.common(wedge)
        a_stop = math.radians(deg + 14.0)
        stop = Part.makeCylinder(
            1.3, 3.6,
            App.Vector((r_bay_lug_clear - 0.2) * math.cos(a_stop), (r_bay_lug_clear - 0.2) * math.sin(a_stop), 41.2)
        )
        h_sec = h_sec.fuse(stop)
        hooks = h_sec if hooks is None else hooks.fuse(h_sec)

    bayonet_receiver = ring_upper.fuse(hooks).cut(Part.makeCylinder(r_bay_lug_clear, 1.95, App.Vector(0, 0, 42.88)))

    # Underside bosses & sockets for the 2 cute little dangling soot feet!
    foot_cutters = None
    foot_pads = None
    for side in (-1, +1):
        fp = foot_socket_pos(side)
        fpad = Part.makeCylinder(3.6, 4.6, App.Vector(fp.x, fp.y, fp.z)).common(outer)
        fbore = Part.makeCylinder(2.05, 5.2, App.Vector(fp.x, fp.y, fp.z - 0.5))
        foot_pads = fpad if foot_pads is None else foot_pads.fuse(fpad)
        foot_cutters = fbore if foot_cutters is None else foot_cutters.fuse(fbore)

    lower_insert = lip.fuse(bayonet_receiver).fuse(foot_pads).cut(foot_cutters)
    lower = lower.fuse(lower_insert).cut(foot_cutters)

    # Also build exact cutter bundle for Blender sculpting pipeline!
    upper_cutters = inner_cav.fuse(eye_cutters).fuse(arm_cutters).fuse(usbc_cut)
    lower_cutters = inner_cav.fuse(foot_cutters).fuse(Part.makeCylinder(r_bay_lug_clear, 25.0, App.Vector(0, 0, 18.0)))

    return {
        "upper_soot_body": upper.removeSplitter(),
        "lower_soot_skirt": lower.removeSplitter(),
        "blender_upper_cutters": upper_cutters,
        "blender_lower_cutters": lower_cutters,
        "blender_lower_insert": lower_insert.removeSplitter(),
    }


def build_core_electronics_tray():
    """Spacious equator electronics deck (Z = 48.2 .. 50.4 mm) cradling ESP32-C3 SuperMini,
    optional HW-566, optional 600 mAh LiPo, optional 10 mm coin vibro cup, and wide Dupont slots!"""
    z_bot = 48.20
    t_plate = 2.10  # Top at 50.30 mm
    r_tray = 43.0

    plate = Part.makeCylinder(r_tray, t_plate, App.Vector(0, 0, z_bot))
    # Keep front open ahead of Y = -6.0 mm so eye_carrier_mech (ending at Y=-7.2 mm) drops cleanly in!
    plate = plate.cut(Part.makeBox(100.0, 50.0, 5.0, App.Vector(-50.0, -56.0, z_bot - 1.0)))

    # Wide wire pass-through slots for SG90 gimbal + coaster VL53L0X/A3144 Dupont cables!
    plate = plate.cut(make_stadium_prism_z(3.8, 3.0, z_bot - 1.0, z_bot + 3.5, cx=-28.0, cy=10.0))
    plate = plate.cut(make_stadium_prism_z(4.5, 2.5, z_bot - 1.0, z_bot + 3.5, cx=0.0, cy=-1.5))

    mcu_cy = 17.5
    wall_h = 3.2
    rail_w = WALL_3P
    for sx in (-1, +1):
        plate = plate.fuse(make_box_centered_xy(
            rail_w, 13.0, wall_h, cx=sx * (0.5 * 38.4 + 0.5 * rail_w), cy=mcu_cy + 1.5, z0=z_bot + t_plate
        ))
    for sx in (-1, +1):
        plate = plate.fuse(make_box_centered_xy(
            6.5, rail_w, wall_h, cx=sx * 11.5, cy=mcu_cy + 11.6 + 0.5 * rail_w, z0=z_bot + t_plate
        ))
    for sx in (-1, +1):
        for sy in (-1, +1):
            plate = plate.fuse(make_box_centered_xy(
                2.4, 2.4, 0.38, cx=sx * 7.2, cy=mcu_cy + sy * 8.2, z0=z_bot + t_plate
            ))

    # Optional 10 mm Coin Vibro cup reserved on right flank
    vib_outer = Part.makeCylinder(5.9, 2.8, App.Vector(28.0, 12.0, z_bot + t_plate))
    vib_inner = Part.makeCylinder(5.18, 3.4, App.Vector(28.0, 12.0, z_bot + t_plate - 0.2))
    vib_notch = Part.makeBox(3.0, 4.5, 3.6, App.Vector(26.5, 7.0, z_bot + t_plate - 0.2))
    plate = plate.fuse(vib_outer).cut(vib_inner).cut(vib_notch)

    # Twin LiPo Battery Support Struts (optional 600 mAh LiPo at Z = 65.5 mm)
    for sx in (-1, +1):
        post = make_box_centered_xy(2.2, 6.0, 15.0, cx=sx * 22.5, cy=21.5, z0=z_bot + t_plate)
        shelf = make_box_centered_xy(4.8, 16.0, 1.4, cx=sx * 21.2, cy=16.5, z0=63.8)
        ear = make_box_centered_xy(1.6, 12.0, 4.4, cx=sx * 21.0, cy=16.5, z0=65.2)
        plate = plate.fuse(post).fuse(shelf).fuse(ear)

    # 2x front M2 screw tabs at X = +/-16, Y = -4.5 for cleanly bolting eye_carrier_mech from inside!
    safe_cav = make_superellipsoid_revolve(RX_INNER - 0.70, RZ_INNER - 0.70, P_BODY, Z_BODY)
    plate = plate.common(safe_cav)
    plate = plate.cut(make_box_centered_xy(38.2, 23.0, 12.2, cx=0.0, cy=17.5, z0=50.70))
    plate = plate.cut(Part.makeCylinder(5.15, 3.5, App.Vector(28.0, 12.0, 50.70)))
    return plate.removeSplitter()


def build_eye_carrier_mech():
    """Internal Dual-SG90 & Huge Ø 26 mm Eyeball Pivot Frame (mounts 100% INSIDE the dome —
    ZERO visible faceplate visor or external face screws!)."""
    z_shelf = 48.20   # Sits cleanly at equator tray height!
    shelf_t = 2.60    # Servo floor top at 50.80 mm (0.20 mm clear below SG90 bottom 51.0 mm!)

    # Eyeball lower bearing bridge centered at Y_EYEBALL = -35.8, Z = 45.4..47.4? Wait: keep >= 46.8!
    # Eyeball bottom is Z_EYE - EYE_R = 61.0 - 13.0 = 48.0 mm!
    # Wait: lower bearing cup sits at Z = 46.7 .. 48.0 mm (cleanly above Z_SPLIT = 46.5 mm!).
    front_bar = make_box_centered_xy(36.0, 5.4, 2.2, cx=0.0, cy=Y_EYEBALL, z0=46.65)
    # Servo floor tray at Y = -22.0 .. -7.6 mm, Z = 48.20 .. 50.80 mm
    servo_floor = make_box_centered_xy(60.0, 14.4, shelf_t, cx=0.0, cy=SERVO_EYE_Y_CENTER, z0=z_shelf)

    carrier = front_bar.fuse(servo_floor)
    for rx in (-14.0, 0.0, +14.0):
        # Connect front_bar (Z=46.65..48.85) cleanly to servo_floor (Z=48.2..50.8)
        carrier = carrier.fuse(make_box_centered_xy(3.6, 17.5, 2.2, cx=rx, cy=-26.0, z0=46.65))

    # Vertical SG90 pocket walls wrapping 2x standard SG90 servos (Y = -20.8 .. -8.8 mm)
    wall_z_top = SERVO_EYE_Z_BOT + SG90_TAB_Z - 0.15  # 66.65 mm (0.15 mm clear below SG90 tabs!)
    wall_h = wall_z_top - (z_shelf + shelf_t)
    y_p_min = SERVO_EYE_Y_CENTER - 0.5 * SG90_W - 0.22   # -21.02 mm
    y_p_max = SERVO_EYE_Y_CENTER + 0.5 * SG90_W + 0.22   # -8.58 mm

    for yw in (y_p_min - WALL_3P, y_p_max):
        carrier = carrier.fuse(Part.makeBox(64.0, WALL_3P, wall_h, App.Vector(-32.0, yw, z_shelf + shelf_t)))

    # Center divider & outer screw blocks for SG90 mounting tabs
    center_div = Part.makeBox(10.8, (y_p_max - y_p_min) + 2.0 * WALL_3P, wall_h, App.Vector(-5.4, y_p_min - WALL_3P, z_shelf + shelf_t))
    carrier = carrier.fuse(center_div)
    for sx in (-1, +1):
        x_blk = 28.35 if sx > 0 else -33.0
        carrier = carrier.fuse(Part.makeBox(4.65, (y_p_max - y_p_min) + 2.0 * WALL_3P, wall_h, App.Vector(x_blk, y_p_min - WALL_3P, z_shelf + shelf_t)))

    # Slim central vertical spine strictly between the two Ø 26 mm eyeballs (X = -0.85..+0.85?
    # Wait: eyeballs at X = +/-14.0, R = 13.0 -> gap at Y=-35.8 is X = [-1.0, +1.0] (2.0 mm)!
    # Move the vertical spine slightly rearward to Y = -29.0..-22.0 where the circular eyeballs narrow,
    # giving a rock-solid 4.0 mm thick spine with ZERO touch on the eyeballs!)
    center_spine = Part.makeBox(3.6, 8.0, 29.0, App.Vector(-1.8, -28.0, 47.0))
    # Upper eyeball journal bridge at Z = 74.2 .. 76.0 mm (0.2 mm clear above eyeball top Z = 74.0 mm!)
    upper_bar = make_box_centered_xy(35.0, 5.4, 1.8, cx=0.0, cy=Y_EYEBALL, z0=74.2)
    # Connect upper_bar cleanly back to center_spine!
    upper_web = make_box_centered_xy(4.2, 13.0, 1.8, cx=0.0, cy=-31.0, z0=74.2)
    carrier = carrier.fuse(center_spine).fuse(upper_bar).fuse(upper_web)

    # Cut coaxial pivot bores + 13.55 mm spherical eyeball clearance relief!
    for side in (-1, +1):
        ex = side * MECH_EYE_HALF_PITCH
        lo_bore = Part.makeCylinder(1.95, 2.5, App.Vector(ex, Y_EYEBALL, 46.95))
        up_bore = Part.makeCylinder(2.25, 3.2, App.Vector(ex, Y_EYEBALL, 73.6))
        ball_clear = Part.makeSphere(EYE_R + 0.55, App.Vector(ex, Y_EYEBALL, Z_EYE))
        carrier = carrier.cut(lo_bore).cut(up_bore).cut(ball_clear)

    # Cut clean SG90 cavities (+0.30 mm clearance), tab seats, M2 pilot holes & wire holes
    for side in (-1, +1):
        x0 = (SERVO_EYE_X_INNER - 0.20) if side > 0 else -(SERVO_EYE_X_INNER + SG90_L + 0.20)
        cav = Part.makeBox(SG90_L + 0.40, SG90_W + 0.44, SG90_H + 5.0, App.Vector(x0, y_p_min, SERVO_EYE_Z_BOT - 0.15))
        tab_x0 = (SERVO_EYE_X_INNER - 0.5 * (SG90_TAB_L - SG90_L) - 0.25) if side > 0 else -(SERVO_EYE_X_INNER + SG90_L + 0.5 * (SG90_TAB_L - SG90_L) + 0.25)
        tab_cav = Part.makeBox(SG90_TAB_L + 0.50, SG90_W + 0.50, SG90_TAB_T + 1.0, App.Vector(tab_x0, y_p_min - 0.03, SERVO_EYE_Z_BOT + SG90_TAB_Z - 0.15))
        x_mid = side * (SERVO_EYE_X_INNER + 0.5 * SG90_L)
        for dx_m in (-13.7, +13.7):
            carrier = carrier.cut(Part.makeCylinder(M2_TAP_DIA / 2.0, 8.0, App.Vector(x_mid + dx_m, SERVO_EYE_Y_CENTER, 59.5)))
        wcut = make_box_centered_xy(10.0, 6.0, 5.0, cx=side * 16.5, cy=SERVO_EYE_Y_CENTER, z0=z_shelf - 1.5)
        carrier = carrier.cut(cav).cut(tab_cav).cut(wcut)

    # Clip strictly inside inner soot shell (0.70 mm clearance!) and cleanly ahead of tray (Y <= -6.4 mm!)
    safe_cav = make_superellipsoid_revolve(RX_INNER - 0.70, RZ_INNER - 0.70, P_BODY, Z_BODY)
    carrier = carrier.common(safe_cav).common(Part.makeBox(120, 60, 80, App.Vector(-60, -66.4, 46.65)))
    return carrier.removeSplitter()


def build_eyeball_pupil_catchlight(side=+1):
    """HUGE Ø 26.0 mm glossy white eyeball w/ integrated chunky 96-deg sector gear,
    bold Ø 11.4 mm snap-in matte-black pupil, AND tiny Ø 2.6 mm glossy white catchlight sparkle!"""
    ex = side * MECH_EYE_HALF_PITCH
    center = App.Vector(ex, Y_EYEBALL, Z_EYE)

    ball = Part.makeSphere(EYE_R, center)
    lo_pin = Part.makeCylinder(1.70, 2.8, App.Vector(ex, Y_EYEBALL, 47.15))
    up_stem = Part.makeCylinder(2.00, 4.6, App.Vector(ex, Y_EYEBALL, 72.5))

    dx = side * SERVO_EYE_X_SHAFT - ex
    dy = SERVO_EYE_Y_CENTER - Y_EYEBALL
    aim_deg = math.degrees(math.atan2(dy, dx))
    gear = make_sector_gear(
        cx=ex, cy=Y_EYEBALL, z0=GEAR_Z_BOT, thickness=GEAR_THICK,
        pitch_r=GEAR_PITCH_R, n_teeth_equiv=16,
        aim_angle_deg=aim_deg, arc_span_deg=96.0,
        hub_r=2.55, bore_r=0.0, phase_shift_teeth=0.0, backlash_mm=0.26
    )
    eyeball = ball.fuse(lo_pin).fuse(up_stem).fuse(gear)

    # Front polar pupil recess (Ø 11.7 mm x 1.6 mm deep + Ø 3.0 mm alignment bore)
    pupil_r_cut = 0.5 * PUPIL_DIA + 0.15
    recess = Part.makeCylinder(pupil_r_cut, 2.8, App.Vector(ex, Y_EYEBALL - EYE_R - 1.0, Z_EYE), App.Vector(0, 1, 0))
    pin_hole = Part.makeCylinder(1.50, 4.0, App.Vector(ex, Y_EYEBALL - EYE_R - 0.2, Z_EYE), App.Vector(0, 1, 0))
    eyeball = eyeball.cut(recess).cut(pin_hole).removeSplitter()

    # Snap-In Matte Black Pupil Dome (Ø 11.3 mm, +0.40 mm proud glossy comic contour)
    p_sphere = Part.makeSphere(EYE_R + 0.40, center)
    p_cyl = Part.makeCylinder(0.5 * PUPIL_DIA - 0.05, 5.0, App.Vector(ex, Y_EYEBALL - EYE_R - 1.8, Z_EYE), App.Vector(0, 1, 0))
    p_trim = Part.makeBox(28.0, 4.8, 28.0, App.Vector(ex - 14.0, Y_EYEBALL - EYE_R - 3.30, Z_EYE - 14.0))
    pupil_cap = p_sphere.common(p_cyl).common(p_trim)
    p_peg = Part.makeCylinder(1.32, 3.2, App.Vector(ex, Y_EYEBALL - EYE_R + 0.3, Z_EYE), App.Vector(0, 1, 0))
    pupil = pupil_cap.fuse(p_peg)

    # Tiny Glossy White Specular Catchlight Dot (Ø 2.6 mm) offset upper-right (+2.3 X, +2.3 Z) on pupil!
    cl_x = ex + 2.35
    cl_z = Z_EYE + 2.35
    cl_r_cut = 0.5 * CATCHLIGHT_DIA + 0.15
    cl_hole = Part.makeCylinder(cl_r_cut, 4.0, App.Vector(cl_x, Y_EYEBALL - EYE_R - 2.0, cl_z), App.Vector(0, 1, 0))
    pupil = pupil.cut(cl_hole).removeSplitter()

    cl_sphere = Part.makeSphere(EYE_R + 0.62, center)
    cl_cyl = Part.makeCylinder(0.5 * CATCHLIGHT_DIA - 0.05, 5.0, App.Vector(cl_x, Y_EYEBALL - EYE_R - 2.0, cl_z), App.Vector(0, 1, 0))
    cl_trim = Part.makeBox(10.0, 3.6, 10.0, App.Vector(cl_x - 5.0, Y_EYEBALL - EYE_R - 2.4, cl_z - 5.0))
    catchlight = cl_sphere.common(cl_cyl).common(cl_trim).removeSplitter()

    return eyeball, pupil, catchlight


def build_servo_gear(side=+1):
    """Chunky printable 1:1 meshing sector gear (m~1.32 mm) w/ recessed underside slot
    for the standard nylon SG90 single-arm horn!"""
    sx = side * SERVO_EYE_X_SHAFT
    sy = SERVO_EYE_Y_CENTER
    ex = side * MECH_EYE_HALF_PITCH
    ey = Y_EYEBALL
    aim_deg = math.degrees(math.atan2(ey - sy, ex - sx))

    gear = make_sector_gear(
        cx=sx, cy=sy, z0=GEAR_Z_BOT, thickness=GEAR_THICK,
        pitch_r=GEAR_PITCH_R, n_teeth_equiv=16,
        aim_angle_deg=aim_deg, arc_span_deg=102.0,
        hub_r=4.2, bore_r=0.0, phase_shift_teeth=0.5, backlash_mm=0.26
    )

    horn_hub = Part.makeCylinder(3.25, 1.8, App.Vector(sx, sy, GEAR_Z_BOT - 0.2))
    horn_arm = Part.makeBox(10.8, 4.4, 1.8, App.Vector(sx, sy - 2.2, GEAR_Z_BOT - 0.2))
    horn_arm.rotate(App.Vector(sx, sy, GEAR_Z_BOT), App.Vector(0, 0, 1), aim_deg)
    center_screw = Part.makeCylinder(1.6, GEAR_THICK + 1.5, App.Vector(sx, sy, GEAR_Z_BOT - 0.5))
    gear = gear.cut(horn_hub).cut(horn_arm).cut(center_screw)

    safe_cav = make_superellipsoid_revolve(RX_INNER - 0.70, RZ_INNER - 0.70, P_BODY, Z_BODY)
    return gear.common(safe_cav).removeSplitter()


def build_lcd_inner_cradle():
    """Optional Plate 4: Internal Drop-In Cradle for the Waveshare 0.71" Double-Eye LCD PCB
    (51.0 x 20.0 mm). Mounts 100% from the INSIDE behind the exact same two Ø 27.1 mm circular
    soot eye openings — zero exterior seams or screws!"""
    # Stadium housing sitting behind Y = -40.8 mm with matte-black inner mask rings framing the 18.2 mm screens
    body = make_stadium_prism_y(LCD_EYE_HALF_PITCH, 11.4, -40.8, -34.6, Z_EYE)
    # Two forward bezel barrels extending gently into the Ø 27.1 mm eye sockets (R = 13.1 mm -> 0.45 mm clear!)
    for side in (-1, +1):
        b = Part.makeCylinder(
            EYE_R + 0.05, 5.2,
            App.Vector(side * MECH_EYE_HALF_PITCH, -43.5, Z_EYE), App.Vector(0, 1, 0)
        )
        body = body.fuse(b)

    # Bottom support legs fused BEFORE carving the PCB pocket so they never overlap the Waveshare PCB!
    leg_l = Part.makeBox(5.0, 5.0, 6.0, App.Vector(-22.0, -39.5, 48.2))
    leg_r = Part.makeBox(5.0, 5.0, 6.0, App.Vector(17.0, -39.5, 48.2))
    body = body.fuse(leg_l).fuse(leg_r)

    # Cut recessed rear PCB pocket for 51.0 x 20.0 mm Waveshare PCB (+0.25 mm clear)
    body = body.cut(make_stadium_prism_y(LCD_EYE_HALF_PITCH, 10.22, -39.65, -33.0, Z_EYE))

    # Cut two crisp 18.2 mm round IPS viewports at X = +/-15.5 mm
    for side in (-1, +1):
        body = body.cut(Part.makeCylinder(
            LCD_APERTURE_DIA / 2.0, 16.0,
            App.Vector(side * LCD_EYE_HALF_PITCH, -48.0, Z_EYE), App.Vector(0, 1, 0)
        ))

    # Bottom SH1.0 11-pin ribbon cable relief slot
    body = body.cut(Part.makeBox(14.0, 6.0, 5.0, App.Vector(-7.0, -39.5, Z_EYE - 12.2)))

    # Clip strictly inside inner cavity (except the two forward bezel barrels that nest inside the eye openings!)
    safe_cav = make_superellipsoid_revolve(RX_INNER - 0.50, RZ_INNER - 0.50, P_BODY, Z_BODY)
    eye_barrels = Part.makeCylinder(EYE_APERTURE_R - 0.25, 16.0, App.Vector(-MECH_EYE_HALF_PITCH, -46.0, Z_EYE), App.Vector(0, 1, 0)).fuse(
        Part.makeCylinder(EYE_APERTURE_R - 0.25, 16.0, App.Vector(+MECH_EYE_HALF_PITCH, -46.0, Z_EYE), App.Vector(0, 1, 0))
    )
    body = body.common(safe_cav.fuse(eye_barrels))
    return body.removeSplitter()


def build_c1_coaster_base():
    """Sleek low-profile Ø 78 mm x 12 mm dark gallery coaster plinth:
      - Houses stationary VL53L0X ToF + A3144 Hall sensors discreetly in the front rim
        (ZERO ugly square hole in the Soot Sprite's face!)
      - Twin Ø 19 mm underside ballast pockets for M8 steel washers / nuts / weights
      - Hidden upright SG90 #1 Yaw pedestal tucked completely inside the fluffy lower skirt
      - Flush 22.0 x 0.50 mm underside cartouche Maker's Mark on Z = 0.0!
    """
    foot = make_chamfered_cylinder(COASTER_R, COASTER_H, z0=0.0, chamfer_bot=0.5, chamfer_top=1.8)
    # Hidden central SG90 #1 pedestal rising into the hollow belly of lower_soot_skirt (Z = 12.0..25.2 mm)
    neck_cyl_f = Part.makeCylinder(9.0, 25.2 - COASTER_H, App.Vector(0.0, -4.5, COASTER_H))
    neck_cyl_r = Part.makeCylinder(10.5, 25.2 - COASTER_H, App.Vector(0.0, 12.5, COASTER_H))
    neck_bridge = Part.makeBox(18.0, 17.0, 25.2 - COASTER_H, App.Vector(-9.0, -4.5, COASTER_H))
    base = foot.fuse(neck_cyl_f).fuse(neck_cyl_r).fuse(neck_bridge)

    # SG90 #1 (Yaw) pocket + mounting tab seat
    y_body0 = -SG90_SHAFT_OFF
    s_body_cut = Part.makeBox(SG90_W + 0.50, SG90_L + 0.50, 26.0, App.Vector(-0.5 * SG90_W - 0.25, y_body0 - 0.25, BASE_FLOOR_T))
    tab_y0 = y_body0 - 0.5 * (SG90_TAB_L - SG90_L)
    s_tab_cut = Part.makeBox(
        SG90_W + 0.60, SG90_TAB_L + 0.60, 10.0,
        App.Vector(-0.5 * SG90_W - 0.30, tab_y0 - 0.30, SG90_YAW_Z_BOT + SG90_TAB_Z - 0.15)
    )
    base = base.cut(s_body_cut).cut(s_tab_cut)

    for ym in (tab_y0 + 2.4, tab_y0 + SG90_TAB_L - 2.4):
        base = base.cut(Part.makeCylinder(M2_TAP_DIA / 2.0, 7.0, App.Vector(0.0, ym, 12.0)))

    # Rear wire exit channel (+Y, Z = 0.0 .. 6.5 mm from bottom -> clean solid coaster top!)
    base = base.cut(Part.makeBox(9.0, 30.0, 6.5, App.Vector(-4.5, 14.0, -0.5)))

    # Discreet Front Rim Sensor Bay opened cleanly from the UNDERSIDE (Z = 0.0 .. 10.4 mm)!
    # Leaves the entire Z = 12.0 mm coaster top surface 100% seamless & hole-free!
    tof_pkt = make_box_centered_xy(14.0, 3.8, 10.6, cx=0.0, cy=-34.0, z0=-0.2)
    tof_slit = Part.makeBox(8.2, 8.0, 5.8, App.Vector(-4.1, -41.0, 3.5))
    hall_pkt = make_box_centered_xy(5.0, 3.8, 8.8, cx=12.5, cy=-33.0, z0=-0.2)
    # Internal wire tunnel running from front sensors back to central SG90 hollow (Z=2.0..8.2 keeps Z=0 & Z=12 clean!)
    sensor_chase = Part.makeBox(18.0, 28.0, 6.2, App.Vector(-6.0, -33.5, 2.0))
    base = base.cut(tof_pkt).cut(tof_slit).cut(hall_pkt).cut(sensor_chase)

    # Twin underside ballast pockets (Ø 19.0 mm x 9.6 mm deep, opened cleanly from bottom
    # strictly outside the centered 22 x 0.50 mm Maker's Mark -> X = +/-26.5, Y = +0.5 -> +3.9 mm flat margin!)
    for sx in (-1, +1):
        base = base.cut(Part.makeCylinder(9.5, 9.8, App.Vector(sx * 26.5, 0.5, -0.2)))

    # Mandatory Maker's Mark in flush 'cartouche' mode on flat Z=0 underside (22.0 x 0.50 mm)!
    base = apply_maker_mark(base, mode="cartouche", face="bottom", width_mm=22.0, depth_mm=0.50)
    return base.removeSplitter()


def build_c1_yaw_turntable():
    """Rotating Yaw Hub & Centered Pitch-Servo Cradle (Z = 26.8 .. 41.6 mm, rotates +/-45 deg)."""
    disc = make_chamfered_cylinder(19.5, 2.7, z0=Z_TURNTABLE_BOT, chamfer_bot=0.4, chamfer_top=0.0)
    horn_hub = Part.makeCylinder(3.4, 2.0, App.Vector(0.0, 0.0, Z_TURNTABLE_BOT - 0.1))
    horn_bar = make_box_centered_xy(28.0, 4.6, 1.9, cx=0.0, cy=0.0, z0=Z_TURNTABLE_BOT - 0.1)
    center_screw = Part.makeCylinder(1.8, 3.6, App.Vector(0.0, 0.0, Z_TURNTABLE_BOT - 0.5))
    disc = disc.cut(horn_hub).cut(horn_bar).cut(center_screw)

    cradle_z0 = 29.4
    cradle_h = 12.0
    front_cheek = Part.makeBox(22.0, 2.0, cradle_h, App.Vector(SG90_PITCH_X0, -8.2, cradle_z0))
    rear_cheek = Part.makeBox(22.0, 2.0, cradle_h, App.Vector(SG90_PITCH_X0, 16.9, cradle_z0))
    backstop = Part.makeBox(1.2, 16.0, cradle_h, App.Vector(SG90_PITCH_X0 - 1.45, -2.0, cradle_z0))

    left_tower = Part.makeBox(3.0, 8.6, 10.6, App.Vector(-16.8, -4.3, 29.0))
    left_boss = Part.makeCylinder(4.3, 3.0, App.Vector(-16.8, 0.0, Z_PITCH_AXIS), App.Vector(1, 0, 0))
    left_bridge = Part.makeBox(5.0, 8.6, 2.7, App.Vector(-16.8, -4.3, Z_TURNTABLE_BOT))

    turntable = disc.fuse(front_cheek).fuse(rear_cheek).fuse(backstop).fuse(left_tower).fuse(left_boss).fuse(left_bridge)

    p_body_cut = Part.makeBox(
        SG90_H + 0.50, SG90_L + 0.50, SG90_W + 1.0,
        App.Vector(SG90_PITCH_X0 - 0.25, -SG90_SHAFT_OFF - 0.25, Z_PITCH_AXIS - 0.5 * SG90_W - 0.15)
    )
    tab_y0 = -SG90_SHAFT_OFF - 0.5 * (SG90_TAB_L - SG90_L)
    p_tab_cut = Part.makeBox(
        SG90_TAB_T + 0.60, SG90_TAB_L + 0.60, SG90_W + 1.0,
        App.Vector(SG90_PITCH_X0 + SG90_TAB_Z - 0.30, tab_y0 - 0.30, Z_PITCH_AXIS - 0.5 * SG90_W - 0.15)
    )
    turntable = turntable.cut(p_body_cut).cut(p_tab_cut)
    turntable = turntable.cut(Part.makeCylinder(2.2, 6.0, App.Vector(-18.0, 0.0, Z_PITCH_AXIS), App.Vector(1, 0, 0)))

    for ym in (tab_y0 + 2.4, tab_y0 + SG90_TAB_L - 2.4):
        fl = make_box_centered_xy(2.2, 4.4, 7.6, cx=SG90_PITCH_X0 + SG90_TAB_Z + SG90_TAB_T + 1.4, cy=ym, z0=31.8)
        hl = Part.makeCylinder(M2_TAP_DIA / 2.0, 4.0, App.Vector(SG90_PITCH_X0 + SG90_TAB_Z + 1.5, ym, Z_PITCH_AXIS), App.Vector(1, 0, 0))
        turntable = turntable.fuse(fl).cut(hl)

    turntable = turntable.common(Part.makeCylinder(22.8, 20.0, App.Vector(0, 0, Z_TURNTABLE_BOT - 1.0)))
    return turntable.removeSplitter()


def build_c1_pitch_dock():
    """Tilting Bayonet Dock (pivots +/-14 deg about Y=0, Z=Z_PITCH_AXIS=35.6 mm)."""
    r_arm_x0 = 14.4
    r_arm_t = 2.8
    r_arm_boss = Part.makeCylinder(4.8, r_arm_t, App.Vector(r_arm_x0, 0.0, Z_PITCH_AXIS), App.Vector(1, 0, 0))
    r_arm_bar = Part.makeBox(r_arm_t, 7.6, 9.6, App.Vector(r_arm_x0, -3.8, Z_PITCH_AXIS))
    r_arm = (
        r_arm_boss.fuse(r_arm_bar)
        .cut(Part.makeCylinder(3.2, 1.5, App.Vector(r_arm_x0 - 0.1, 0.0, Z_PITCH_AXIS), App.Vector(1, 0, 0)))
        .cut(Part.makeBox(1.5, 4.2, 13.0, App.Vector(r_arm_x0 - 0.1, -2.1, Z_PITCH_AXIS - 2.0)))
        .cut(Part.makeCylinder(1.8, 4.5, App.Vector(r_arm_x0 - 0.5, 0.0, Z_PITCH_AXIS), App.Vector(1, 0, 0)))
    )

    l_arm_x0 = -19.6
    l_arm_t = 2.6
    l_arm_boss = Part.makeCylinder(4.3, l_arm_t, App.Vector(l_arm_x0, 0.0, Z_PITCH_AXIS), App.Vector(1, 0, 0))
    l_arm_bar = Part.makeBox(l_arm_t, 7.2, 9.6, App.Vector(l_arm_x0, -3.6, Z_PITCH_AXIS))
    l_pin = Part.makeCylinder(1.98, 2.9, App.Vector(l_arm_x0 + l_arm_t - 0.2, 0.0, Z_PITCH_AXIS), App.Vector(1, 0, 0))
    l_arm = l_arm_boss.fuse(l_arm_bar).fuse(l_pin)

    ring_z0 = BAYONET_Z0
    lug_h = 1.35
    hoop = (
        Part.makeCylinder(BAYONET_R_RING, 3.2, App.Vector(0, 0, ring_z0))
        .cut(Part.makeCylinder(BAYONET_R_IN, 3.8, App.Vector(0, 0, ring_z0 - 0.3)))
    )
    for deg in (90.0, 210.0, 330.0):
        a0 = math.radians(deg - 0.5 * BAYONET_LUG_ANG_DEG)
        a1 = math.radians(deg + 0.5 * BAYONET_LUG_ANG_DEG)
        pts = [App.Vector(0, 0, ring_z0)]
        for i in range(11):
            a = a0 + (a1 - a0) * (i / 10.0)
            pts.append(App.Vector(BAYONET_LUG_R * math.cos(a), BAYONET_LUG_R * math.sin(a), ring_z0))
        pts.append(pts[0])
        lug = Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, 0, lug_h))
        lug = lug.cut(Part.makeCylinder(BAYONET_R_IN, 3.0, App.Vector(0, 0, ring_z0 - 0.5)))
        hoop = hoop.fuse(lug)

    r_strut = Part.makeBox(10.0, 7.6, 2.2, App.Vector(15.2, -3.8, ring_z0 + 1.0))
    l_strut = Part.makeBox(8.2, 7.2, 2.2, App.Vector(-25.2, -3.6, ring_z0 + 1.0))
    dock = hoop.fuse(r_arm).fuse(r_strut).fuse(l_arm).fuse(l_strut)

    upper_trim = Part.makeCylinder(BAYONET_R_RING, 10.0, App.Vector(0, 0, ring_z0 + lug_h))
    lower_keep = Part.makeBox(100, 100, ring_z0 + lug_h, App.Vector(-50, -50, 0))
    return dock.common(upper_trim.fuse(lower_keep)).removeSplitter()


def build_konpeito_candy():
    """Iconic Japanese spiky star sugar candy (Konpeito, ~25 mm) split w/ 6x2 mm magnet pocket."""
    core = Part.makeSphere(8.8, App.Vector(0, 0, KONPEITO_R))
    dirs = [
        (0, 0, 1), (0, 0, -1),
        (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0),
        (0.7, 0.7, 0.7), (-0.7, 0.7, 0.7), (0.7, -0.7, 0.7), (-0.7, -0.7, 0.7),
        (0.7, 0.7, -0.7), (-0.7, 0.7, -0.7), (0.7, -0.7, -0.7), (-0.7, -0.7, -0.7),
    ]
    candy = core
    for dx, dy, dz in dirs:
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        ux, uy, uz = dx / L, dy / L, dz / L
        p_base = App.Vector(ux * 5.7, uy * 5.7, KONPEITO_R + uz * 5.7)
        p_tip = App.Vector(ux * 10.6, uy * 10.6, KONPEITO_R + uz * 10.6)
        candy = candy.fuse(Part.makeCone(3.7, 2.1, p_tip.sub(p_base).Length, p_base, p_tip.sub(p_base)))
        candy = candy.fuse(Part.makeSphere(2.1, p_tip))

    candy = candy.common(Part.makeBox(44, 44, 44, App.Vector(-22, -22, 0.7)))
    candy.translate(App.Vector(0, 0, -0.7))
    z_split_c = KONPEITO_R - 0.7

    bot = candy.common(Part.makeBox(44, 44, z_split_c, App.Vector(-22, -22, 0.0)))
    top = candy.common(Part.makeBox(44, 44, 34.0, App.Vector(-22, -22, z_split_c)))
    bot = bot.cut(Part.makeCylinder(0.5 * MAGNET_DIA + 0.18, MAGNET_H + 0.35, App.Vector(0, 0, z_split_c - MAGNET_H - 0.35)))
    bot = bot.cut(Part.makeCylinder(4.80, 1.2, App.Vector(0, 0, z_split_c - 1.2)))
    top = top.fuse(Part.makeCylinder(4.60, 1.0, App.Vector(0, 0, z_split_c - 1.0)))
    return bot.removeSplitter(), top.removeSplitter()


def build_coal_chunk():
    """Faceted boiler-room charcoal lump (~26 mm) sized nicely for the sprite's tucked paws."""
    coal = Part.makeSphere(14.0, App.Vector(0, 0, 12.0))
    planes = [
        (App.Vector(0, 0, 0.0), App.Vector(0, 0, -1)),
        (App.Vector(0, 0, 23.0), App.Vector(0, 0, 1)),
        (App.Vector(11.2, 0, 12.0), App.Vector(1, 0.25, 0.3)),
        (App.Vector(-11.0, 0, 12.0), App.Vector(-1, -0.2, 0.35)),
        (App.Vector(0, 10.8, 12.0), App.Vector(-0.2, 1, 0.2)),
        (App.Vector(0, -11.2, 12.0), App.Vector(0.3, -1, 0.25)),
        (App.Vector(7.8, 7.8, 18.2), App.Vector(0.7, 0.6, 0.8)),
        (App.Vector(-8.0, 7.2, 17.8), App.Vector(-0.6, 0.7, 0.75)),
        (App.Vector(7.0, -8.0, 18.0), App.Vector(0.65, -0.65, 0.8)),
        (App.Vector(-7.4, -7.4, 18.6), App.Vector(-0.7, -0.6, 0.7)),
        (App.Vector(8.2, 8.0, 5.2), App.Vector(0.8, 0.7, -0.5)),
        (App.Vector(-8.2, -7.8, 5.2), App.Vector(-0.8, -0.7, -0.5)),
    ]
    for pt, nrm in planes:
        coal = coal.cut(Part.makeCylinder(50.0, 50.0, pt, nrm.normalize()))
    return coal.removeSplitter()


# ==============================================================================
# 5. RIGOROUS OPENCASCADE COLLISION & KINEMATIC MOTION VERIFICATION
# ==============================================================================
def check_collision(name_a, shape_a, name_b, shape_b, tol_mm3=0.01):
    inter = shape_a.common(shape_b)
    vol = inter.Volume
    if vol > tol_mm3:
        bb = inter.BoundBox
        raise AssertionError(
            f"COLLISION DETECTED: {name_a} vs {name_b} = {vol:.4f} mm³ "
            f"(BBox X=[{bb.XMin:.2f},{bb.XMax:.2f}] Y=[{bb.YMin:.2f},{bb.YMax:.2f}] Z=[{bb.ZMin:.2f},{bb.ZMax:.2f}])"
        )
    return vol


def run_full_verification(parts, hw):
    print("\n" + "=" * 78)
    print("  [1/3] B-REP WATERTIGHT SOLIDITY AUDIT (v3.0 Sculpted Fluffy All-SG90)")
    print("=" * 78)
    for name, shp in parts.items():
        if name.startswith("blender_"):
            continue
        assert shp.isValid(), f"Invalid B-Rep solid: {name}"
        assert shp.Volume > 2.0, f"Degenerate/empty solid: {name} (V={shp.Volume})"
        bb = shp.BoundBox
        print(
            f"  [OK] {name:<24s} | Vol={shp.Volume:8.1f} mm³ | "
            f"Size={bb.XLength:5.1f} x {bb.YLength:5.1f} x {bb.ZLength:5.1f} mm"
        )

    print("\n" + "=" * 78)
    print("  [2/3] STATIC ASSEMBLY & 4x SG90 HARDWARE KEEP-OUT AUDIT (Target = 0.0000 mm³)")
    print("=" * 78)
    static_pairs = [
        ("upper_soot_body", parts["upper_soot_body"], "lower_soot_skirt", parts["lower_soot_skirt"]),
        ("upper_soot_body", parts["upper_soot_body"], "core_electronics_tray", parts["core_electronics_tray"]),
        ("lower_soot_skirt", parts["lower_soot_skirt"], "core_electronics_tray", parts["core_electronics_tray"]),
        ("upper_soot_body", parts["upper_soot_body"], "arm_left", parts["arm_left"]),
        ("upper_soot_body", parts["upper_soot_body"], "arm_right", parts["arm_right"]),
        ("lower_soot_skirt", parts["lower_soot_skirt"], "foot_left", parts["foot_left"]),
        ("lower_soot_skirt", parts["lower_soot_skirt"], "foot_right", parts["foot_right"]),
        ("upper_soot_body", parts["upper_soot_body"], "eye_carrier_mech", parts["eye_carrier_mech"]),
        ("core_electronics_tray", parts["core_electronics_tray"], "eye_carrier_mech", parts["eye_carrier_mech"]),
        ("eyeball_left", parts["eyeball_left"], "pupil_left", parts["pupil_left"]),
        ("eyeball_right", parts["eyeball_right"], "pupil_right", parts["pupil_right"]),
        ("pupil_left", parts["pupil_left"], "catchlight_left", parts["catchlight_left"]),
        ("pupil_right", parts["pupil_right"], "catchlight_right", parts["catchlight_right"]),
        ("eyeball_left", parts["eyeball_left"], "catchlight_left", parts["catchlight_left"]),
        ("eyeball_right", parts["eyeball_right"], "catchlight_right", parts["catchlight_right"]),
        ("eyeball_left", parts["eyeball_left"], "eyeball_right", parts["eyeball_right"]),
        # Optional Plate 4: Internal Dual-LCD cradle
        ("upper_soot_body", parts["upper_soot_body"], "lcd_inner_cradle", parts["lcd_inner_cradle"]),
        ("lcd_inner_cradle", parts["lcd_inner_cradle"], "hw_waveshare_dual_lcd", hw["waveshare_dual_lcd"]),
        ("upper_soot_body", parts["upper_soot_body"], "hw_waveshare_dual_lcd", hw["waveshare_dual_lcd"]),
        ("core_electronics_tray", parts["core_electronics_tray"], "hw_waveshare_dual_lcd", hw["waveshare_dual_lcd"]),
        # Electronics keep-outs
        ("upper_soot_body", parts["upper_soot_body"], "hw_esp32c3_supermini", hw["esp32c3_supermini"]),
        ("core_electronics_tray", parts["core_electronics_tray"], "hw_esp32c3_supermini", hw["esp32c3_supermini"]),
        ("upper_soot_body", parts["upper_soot_body"], "hw_expansion_hw566", hw["expansion_hw566"]),
        ("core_electronics_tray", parts["core_electronics_tray"], "hw_expansion_hw566", hw["expansion_hw566"]),
        ("upper_soot_body", parts["upper_soot_body"], "hw_lipo_600mah", hw["lipo_600mah"]),
        ("core_electronics_tray", parts["core_electronics_tray"], "hw_lipo_600mah", hw["lipo_600mah"]),
        ("hw_expansion_hw566", hw["expansion_hw566"], "hw_lipo_600mah", hw["lipo_600mah"]),
        ("core_electronics_tray", parts["core_electronics_tray"], "hw_coin_vibro_opt", hw["coin_vibro_opt"]),
        ("upper_soot_body", parts["upper_soot_body"], "hw_coin_vibro_opt", hw["coin_vibro_opt"]),
        # Coaster stationary sensors
        ("c1_coaster_base", parts["c1_coaster_base"], "hw_vl53l0x", hw["vl53l0x"]),
        ("c1_coaster_base", parts["c1_coaster_base"], "hw_hall_a3144", hw["hall_a3144"]),
        # Eye SG90s
        ("eye_carrier_mech", parts["eye_carrier_mech"], "hw_servo_eye_L", hw["servo_eye_L"]),
        ("eye_carrier_mech", parts["eye_carrier_mech"], "hw_servo_eye_R", hw["servo_eye_R"]),
        ("hw_servo_eye_L", hw["servo_eye_L"], "hw_servo_eye_R", hw["servo_eye_R"]),
        ("upper_soot_body", parts["upper_soot_body"], "hw_servo_eye_L", hw["servo_eye_L"]),
        ("upper_soot_body", parts["upper_soot_body"], "hw_servo_eye_R", hw["servo_eye_R"]),
        ("core_electronics_tray", parts["core_electronics_tray"], "hw_servo_eye_L", hw["servo_eye_L"]),
        ("core_electronics_tray", parts["core_electronics_tray"], "hw_servo_eye_R", hw["servo_eye_R"]),
        ("hw_expansion_hw566", hw["expansion_hw566"], "hw_servo_eye_L", hw["servo_eye_L"]),
        ("hw_lipo_600mah", hw["lipo_600mah"], "hw_servo_eye_L", hw["servo_eye_L"]),
        ("hw_lipo_600mah", hw["lipo_600mah"], "hw_servo_eye_R", hw["servo_eye_R"]),
        ("upper_soot_body", parts["upper_soot_body"], "servo_gear_left", parts["servo_gear_left"]),
        ("upper_soot_body", parts["upper_soot_body"], "servo_gear_right", parts["servo_gear_right"]),
        # Gimbal static fits
        ("c1_coaster_base", parts["c1_coaster_base"], "hw_servo_yaw", hw["servo_yaw"]),
        ("c1_coaster_base", parts["c1_coaster_base"], "c1_yaw_turntable", parts["c1_yaw_turntable"]),
        ("c1_yaw_turntable", parts["c1_yaw_turntable"], "hw_servo_pitch", hw["servo_pitch"]),
        ("c1_yaw_turntable", parts["c1_yaw_turntable"], "c1_pitch_dock", parts["c1_pitch_dock"]),
        ("c1_pitch_dock", parts["c1_pitch_dock"], "lower_soot_skirt", parts["lower_soot_skirt"]),
        ("c1_pitch_dock", parts["c1_pitch_dock"], "hw_servo_pitch", hw["servo_pitch"]),
        ("c1_pitch_dock", parts["c1_pitch_dock"], "core_electronics_tray", parts["core_electronics_tray"]),
        ("konpeito_bottom", parts["konpeito_bottom"], "konpeito_top", parts["konpeito_top"].translated(App.Vector(0, 0, 0.02))),
    ]

    max_v = 0.0
    for na, sa, nb, sb in static_pairs:
        v = check_collision(na, sa, nb, sb)
        max_v = max(max_v, v)
    print(f"  [PASS] All {len(static_pairs)} static & 4x SG90 hardware pairs verified: max overlap = {max_v:.4f} mm³")

    print("\n" + "=" * 78)
    print("  [3/3] FULL KINEMATIC RANGE-OF-MOTION COLLISION SWEEPS")
    print("=" * 78)

    eye_angles = (-35.0, -20.0, 0.0, 20.0, 35.0)
    eye_checks = 0
    for ang_l in eye_angles:
        for ang_r in (ang_l, -ang_l):
            eb_l = parts["eyeball_left"].copy()
            eb_l.rotate(App.Vector(-MECH_EYE_HALF_PITCH, Y_EYEBALL, 0), App.Vector(0, 0, 1), ang_l)
            pp_l = parts["pupil_left"].copy()
            pp_l.rotate(App.Vector(-MECH_EYE_HALF_PITCH, Y_EYEBALL, 0), App.Vector(0, 0, 1), ang_l)
            sg_l = parts["servo_gear_left"].copy()
            sg_l.rotate(App.Vector(-SERVO_EYE_X_SHAFT, SERVO_EYE_Y_CENTER, 0), App.Vector(0, 0, 1), -ang_l)

            eb_r = parts["eyeball_right"].copy()
            eb_r.rotate(App.Vector(+MECH_EYE_HALF_PITCH, Y_EYEBALL, 0), App.Vector(0, 0, 1), ang_r)
            pp_r = parts["pupil_right"].copy()
            pp_r.rotate(App.Vector(+MECH_EYE_HALF_PITCH, Y_EYEBALL, 0), App.Vector(0, 0, 1), ang_r)
            sg_r = parts["servo_gear_right"].copy()
            sg_r.rotate(App.Vector(+SERVO_EYE_X_SHAFT, SERVO_EYE_Y_CENTER, 0), App.Vector(0, 0, 1), -ang_r)

            tag = f"eyes(L={ang_l:+.0f},R={ang_r:+.0f})"
            check_collision(f"{tag}_ebL", eb_l, "eye_carrier_mech", parts["eye_carrier_mech"])
            check_collision(f"{tag}_ebR", eb_r, "eye_carrier_mech", parts["eye_carrier_mech"])
            check_collision(f"{tag}_ebL", eb_l, "upper_soot_body", parts["upper_soot_body"])
            check_collision(f"{tag}_ebR", eb_r, "upper_soot_body", parts["upper_soot_body"])
            check_collision(f"{tag}_ebL", eb_l, f"{tag}_ebR", eb_r)
            check_collision(f"{tag}_ppL", pp_l, "upper_soot_body", parts["upper_soot_body"])
            check_collision(f"{tag}_ppR", pp_r, "upper_soot_body", parts["upper_soot_body"])
            check_collision(f"{tag}_ebL", eb_l, f"{tag}_sgL", sg_l)
            check_collision(f"{tag}_ebR", eb_r, f"{tag}_sgR", sg_r)
            check_collision(f"{tag}_sgL", sg_l, f"{tag}_sgR", sg_r)
            check_collision(f"{tag}_sgL", sg_l, "upper_soot_body", parts["upper_soot_body"])
            check_collision(f"{tag}_sgR", sg_r, "upper_soot_body", parts["upper_soot_body"])
            eye_checks += 12
    print(f"  [PASS] Mechanical Ø 26mm Eye Yaw & SG90 Gear Mesh Sweep ([-35..+35 deg]): {eye_checks} checks = 0.0000 mm³")

    desk_slab = Part.makeBox(220.0, 220.0, 10.0, App.Vector(-110.0, -110.0, -10.0))
    gimbal_checks = 0
    min_skirt_z = 999.0
    min_foot_z = 999.0
    for yaw_deg in (-45.0, 0.0, +45.0):
        tt = parts["c1_yaw_turntable"].copy()
        tt.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), yaw_deg)
        sp = hw["servo_pitch"].copy()
        sp.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), yaw_deg)

        check_collision(f"yaw({yaw_deg:+.0f})_tt", tt, "c1_coaster_base", parts["c1_coaster_base"])
        check_collision(f"yaw({yaw_deg:+.0f})_sp", sp, "c1_coaster_base", parts["c1_coaster_base"])
        gimbal_checks += 2

        for pitch_deg in (-MAX_PITCH_SWEEP, -7.0, 0.0, +7.0, +MAX_PITCH_SWEEP):
            def _xform_core(shp):
                c = shp.copy()
                c.rotate(App.Vector(0, 0, Z_PITCH_AXIS), App.Vector(1, 0, 0), pitch_deg)
                c.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), yaw_deg)
                return c

            pd = _xform_core(parts["c1_pitch_dock"])
            sk = _xform_core(parts["lower_soot_skirt"])
            tr = _xform_core(parts["core_electronics_tray"])
            fl = _xform_core(parts["foot_left"])
            fr = _xform_core(parts["foot_right"])
            min_skirt_z = min(min_skirt_z, sk.BoundBox.ZMin)
            min_foot_z = min(min_foot_z, fl.BoundBox.ZMin, fr.BoundBox.ZMin)

            tag = f"gimbal(Y={yaw_deg:+.0f},P={pitch_deg:+.0f})"
            check_collision(f"{tag}_pd", pd, "tt", tt)
            check_collision(f"{tag}_pd", pd, "sp", sp)
            check_collision(f"{tag}_pd", pd, "base", parts["c1_coaster_base"])
            check_collision(f"{tag}_sk", sk, "base", parts["c1_coaster_base"])
            check_collision(f"{tag}_sk", sk, "tt", tt)
            check_collision(f"{tag}_sk", sk, "sp", sp)
            check_collision(f"{tag}_tr", tr, "sp", sp)
            check_collision(f"{tag}_fl", fl, "base", parts["c1_coaster_base"])
            check_collision(f"{tag}_fr", fr, "base", parts["c1_coaster_base"])
            check_collision(f"{tag}_sk", sk, "desk", desk_slab)
            gimbal_checks += 10

    print(
        f"  [PASS] C1 2-Axis Gimbal + Feet Sweep (Yaw [-45..+45], Pitch [-14..+14]): "
        f"{gimbal_checks} checks = 0.0000 mm³ | Min Skirt Z={min_skirt_z:.2f} mm | Min Foot Z={min_foot_z:.2f} mm"
    )


# ==============================================================================
# 6. EXPORT PRECISION INTERMEDIATE STLs FOR BLENDER SCULPT & 3MF PACKING
# ==============================================================================
def export_stl(shape, path, deflection=0.045):
    mesh = Mesh.Mesh()
    mesh.addFacets(shape.tessellate(deflection))
    mesh.write(path)
    return len(mesh.Facets)


def build_all():
    out_root = os.path.dirname(os.path.abspath(__file__))
    stl_dir = os.path.join(out_root, "stl_parts")
    asm_dir = os.path.join(out_root, "stl_assembly")
    previews_dir = os.path.join(out_root, "previews")
    os.makedirs(stl_dir, exist_ok=True)
    os.makedirs(asm_dir, exist_ok=True)
    os.makedirs(previews_dir, exist_ok=True)

    print("Building Soot Sprite v3.0 Precision FreeCAD Core & Internals...")
    shells = build_smooth_shell_envelopes()
    eb_l, pp_l, cl_l = build_eyeball_pupil_catchlight(side=-1)
    eb_r, pp_r, cl_r = build_eyeball_pupil_catchlight(side=+1)
    konp_bot, konp_top = build_konpeito_candy()

    parts = {
        "upper_soot_body": shells["upper_soot_body"],
        "lower_soot_skirt": shells["lower_soot_skirt"],
        "core_electronics_tray": build_core_electronics_tray(),
        "arm_left": make_arm(side=-1),
        "arm_right": make_arm(side=+1),
        "foot_left": make_foot(side=-1),
        "foot_right": make_foot(side=+1),
        "eye_carrier_mech": build_eye_carrier_mech(),
        "eyeball_left": eb_l,
        "eyeball_right": eb_r,
        "pupil_left": pp_l,
        "pupil_right": pp_r,
        "catchlight_left": cl_l,
        "catchlight_right": cl_r,
        "servo_gear_left": build_servo_gear(side=-1),
        "servo_gear_right": build_servo_gear(side=+1),
        "lcd_inner_cradle": build_lcd_inner_cradle(),
        "c1_coaster_base": build_c1_coaster_base(),
        "c1_yaw_turntable": build_c1_yaw_turntable(),
        "c1_pitch_dock": build_c1_pitch_dock(),
        "konpeito_bottom": konp_bot,
        "konpeito_top": konp_top,
        "coal_chunk": build_coal_chunk(),
    }
    hw = build_hardware_keepouts()

    run_full_verification(parts, hw)

    print("\nExporting precision mechanical STLs & Blender Boolean cutter guides...")
    for name, shp in parts.items():
        export_stl(shp, os.path.join(asm_dir, f"{name}.stl"))
        export_stl(shp, os.path.join(stl_dir, f"{name}.stl"))
    for name, shp in hw.items():
        export_stl(shp, os.path.join(asm_dir, f"hw_{name}.stl"), deflection=0.08)
    for bname in ("blender_upper_cutters", "blender_lower_cutters", "blender_lower_insert"):
        export_stl(shells[bname], os.path.join(asm_dir, f"{bname}.stl"), deflection=0.06)

    print("\n[OK] FreeCAD v3.0 Precision Core & 327 OpenCASCADE Collision Checks PASSED!")
    print("Next step: run `blender --background --python projects/soot_sprite/sculpt_soot_shell.py`")


if __name__ == "__main__":
    build_all()
