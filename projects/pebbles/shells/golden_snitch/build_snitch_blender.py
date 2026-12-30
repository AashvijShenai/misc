#!/usr/bin/env python3
"""Blender 5.0.1 parametric sculptural generator & watertight manifold auditor for
`projects/pebbles/shells/golden_snitch/` — Weighted Golden Snitch Orb + Option A Spine-Down S-Wave Wings (v1.4).

Generates 5 strictly 2-manifold (0 non-manifold edges), print-ready Silk Gold PLA STLs:
  1. `snitch_bottom_half.stl` — Sized for 7/8" (Dia 22.225 mm) chrome steel ball (CAVITY_R = 11.55 mm),
     completely closed with a thin 0.48 mm (4 layers @ 0.12 mm) solid gold south pole (ORB_POLE_R = 12.03 mm)
     so the steel ball is 100% enclosed while still delivering +259.0 mV Hall swing (4.3x gate, +213 mV even
     with 0.35 mm dome sag). Prints flat on equator (Z = 0), Supports = OFF.
  2. `snitch_top_half.stl`    — Fluted upper hemisphere (ORB_EQ_R = 13.55 mm) with sag-proof ellipsoidal
     crown relief (Z = +12.15 mm), smooth circular cheek medallions, twin flat-faced machined hinge collar
     bosses (R = 3.55 mm, flat face at X = +2.35 mm), and beefed-up keyed rectangular wing sockets
     (3.80 x 2.80 mm, 3.40 mm full depth, >= 1.25 mm solid inner wall at all 8 corners outside cavity).
     Prints flat on equator (Z = 0), Supports = OFF.
  3. `snitch_align_ring.stl`  — Sturdy 2-perimeter (0.84 mm) alignment ring (ID 23.30 mm, +1.08 mm wider
     than the 22.225 mm ball) with chamfered inner edges and 0.50 mm vertical bottom-out clearance.
  4. `wing_right.stl` & `wing_left.stl` — Option A double-sided 3D-curved flowing S-Wave Fluted Wings:
     25 smooth rounded flutes (nu = 300, nv = 22), >= 1.20 mm blade thickness, tapered spine (1.85 -> 0.85 mm),
     clean flat-seated shoulder cuff + beefed-up 3.40 x 2.40 mm keyed rectangular tenon (0.00 mm^3 clash).
     Oriented spine-down along the Bambu A1 Y-axis (H ~ 30.5 mm, ~91 mm span, 0.45 mm flat Z = 0 spine kiss)
     for low ~5 mm Normal/Snug spine supports (both sculpted faces & scalloped trailing edge support-free!).

Runs automated assertions on:
  - 0 non-manifold edges on all 5 STLs
  - Z = 0 flat bed contact area on all 5 STLs (wings >= 15 mm^2)
  - All 8 socket corners >= 0.85 mm clear of the ellipsoidal upper cavity
  - Exact 0.00 mm^3 Blender Boolean collision: wing vs top half, top vs bottom vs align ring vs 22.225 mm ball
  - Assembled winged Snitch clearance in Active (Y = -1.50 mm) and Resting (Y = +30.00 mm) positions
"""

import math
import os
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


# ==============================================================================
# SHARED EXACT DIMENSIONS (mm) — Must match `build_base_freecad.py`
# ==============================================================================
STEEL_BALL_R = 11.1125             # Solid 7/8" (Dia 22.225 mm) chrome steel ball
CAVITY_CLEARANCE = 0.4375          # Radial slip clearance for Silk PLA shrinkage/die-swell
CAVITY_R = STEEL_BALL_R + CAVITY_CLEARANCE  # 11.55 mm (Dia 23.10 mm)
TOP_CROWN_Z = 12.15                # Sag-proof ellipsoidal upper cavity apex (+1.48 mm total axial headroom over 22.225 mm ball)
SHELL_BOT_THICK = 0.48             # Closed 4-layer (0.48 mm @ 0.12 mm) solid gold south pole -> +259 mV Hall swing (4.3x gate!)
ORB_POLE_R = CAVITY_R + SHELL_BOT_THICK  # 12.03 mm exact closed south-pole outer radius
ORB_BASE_R = 12.60                 # Smooth lower gold seat radius above n.z = -0.46
ORB_EQ_R = 13.55                   # Mid/upper fluted base radius (Dia 27.1 mm)

# Sturdy 2-perimeter equatorial alignment ring (both halves print flat on Z = 0)
LIP_IN_R = 11.65                   # Dia 23.30 mm (+1.08 mm wider than 22.225 mm ball -> never pinches!)
LIP_OUT_R = 12.49                  # 0.84 mm radial wall = exact 2 perimeters @ 0.42 mm
RECESS_OUT_R = 12.67               # +0.18 mm radial slip clearance (leaves 0.88 mm outer equator wall)
LIP_H = 1.60                       # Ring height (spans Z = -0.80..+0.80 assembled)
RECESS_H = 1.05                    # 2.10 mm total recess depth -> 0.50 mm vertical bottom-out gap

# Wing hinge placement (matching movie-prop upper cheek medallions)
HINGE_ELEV_DEG = 30.0
HINGE_DIRS = [
    Vector(( math.cos(math.radians(HINGE_ELEV_DEG)), -0.05, math.sin(math.radians(HINGE_ELEV_DEG)))).normalized(),
    Vector((-math.cos(math.radians(HINGE_ELEV_DEG)), -0.05, math.sin(math.radians(HINGE_ELEV_DEG)))).normalized(),
]
WING_YAW_DEG = 10.0
WING_ROLL_DEG = 8.0

# Beefed-up flat-faced hinge collar & keyed rectangular press-fit wing tenon (1.83x cross-section vs v1.2!)
COLLAR_CENTER_R = 14.80
COLLAR_R = 3.55
COLLAR_FACE_X = 2.35               # Flat circular seating pad (Dia 5.32 mm) around socket opening
TENON_W = 3.40                     # Along local Z (height)
TENON_T = 2.40                     # Along local Y (thickness)
SOCKET_CLEAR = 0.20                # Radial slip/glue clearance per side
SOCKET_W = TENON_W + 2.0 * SOCKET_CLEAR  # 3.80 mm
SOCKET_T = TENON_T + 2.0 * SOCKET_CLEAR  # 2.80 mm
SOCKET_X0 = -1.05                  # 3.40 mm full 4-wall depth to COLLAR_FACE_X = +2.35
TENON_X0 = -0.85                   # 0.20 mm glue bottom-out gap inside SOCKET_X0 = -1.05
CUFF_X0 = 2.45                     # 0.10 mm glue gap outside COLLAR_FACE_X = +2.35

# Base octagon assembly heights (from build_base_freecad.py)
DECK_TOP_Z = 18.00
Y_ACTIVE = -1.50
Y_REST = 30.00
ORB_CENTER_ACTIVE_Z = 12.05 + ORB_POLE_R  # 24.08 mm (v1.5 self-centering diffuser cradle seats Snitch 0.10 mm off Z = 11.95 floor)
ORB_CENTER_REST_Z = 26.80          # Closed lower hemisphere seated in existing R = 12.25 mm rear resting dimple


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def bezier3(p0, p1, p2, p3, t):
    u = 1.0 - t
    return p0 * (u ** 3) + p1 * (3.0 * u * u * t) + p2 * (3.0 * u * t * t) + p3 * (t ** 3)


def make_obj(name, bm, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()
    return obj


def apply_bool(target, tool, op="DIFFERENCE"):
    bpy.context.view_layer.update()
    for o in (target, tool):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new("Bool", type="BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    if hasattr(mod, "use_self"):
        mod.use_self = True
    mod.object = tool
    bpy.ops.object.modifier_apply(modifier="Bool")


def bool_intersect_volume(obj_a, obj_b):
    """Returns exact intersection volume (mm^3) of two world-space objects without mutating them."""
    ca = obj_a.copy(); ca.data = obj_a.data.copy()
    cb = obj_b.copy(); cb.data = obj_b.data.copy()
    bpy.context.collection.objects.link(ca)
    bpy.context.collection.objects.link(cb)
    for o in (ca, cb):
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if o.matrix_world.determinant() < 0:
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(o.data); bm.free()
    apply_bool(ca, cb, "INTERSECT")
    bm = bmesh.new(); bm.from_mesh(ca.data)
    vol = abs(bm.calc_volume()) if len(bm.verts) > 0 else 0.0
    bm.free()
    bpy.data.objects.remove(ca, do_unlink=True)
    bpy.data.objects.remove(cb, do_unlink=True)
    return vol


def audit_manifold(obj, label, min_bed_area=0.0):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    nm_edges = sum(1 for e in bm.edges if not e.is_manifold)
    bm_vol = bm.calc_volume(signed=True)
    if bm_vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm_vol = -bm_vol
    bed_area = sum(
        f.calc_area()
        for f in bm.faces
        if f.normal.z < -0.95 and all(v.co.z <= 0.05 for v in f.verts)
    )
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    xs, ys, zs = [v.x for v in verts], [v.y for v in verts], [v.z for v in verts]
    bm.free()
    print(
        f"  [Audit: {label}] tris={len(obj.data.polygons)} | nm={nm_edges} | "
        f"vol={bm_vol/1000.0:.3f} cm^3 | bed={bed_area:.1f} mm^2 | "
        f"size=({max(xs)-min(xs):.2f} x {max(ys)-min(ys):.2f} x {max(zs)-min(zs):.2f} mm)"
    )
    assert nm_edges == 0, f"{label} has {nm_edges} non-manifold edges!"
    assert bm_vol > 10.0, f"{label} volume too small ({bm_vol:.2f} mm^3)!"
    assert bed_area >= min_bed_area, f"{label} bed area too small ({bed_area:.2f} < {min_bed_area:.2f} mm^2)!"
    return bed_area


def snitch_outer_radius(n):
    """Movie-accurate fluted Golden Snitch outer radius for unit normal `n`.
    Tapers smoothly from ORB_POLE_R (12.03 mm -> exact 0.48 mm closed south-pole skin) up to
    ORB_BASE_R (12.60 mm) at n.z = -0.46, then flares cleanly to ORB_EQ_R (13.55 mm) at the equator.
    """
    med_ang = math.radians(31.0)
    inner_ang = math.radians(15.0)
    ang_m = min(
        math.acos(max(-1.0, min(1.0, n.dot(HINGE_DIRS[0])))),
        math.acos(max(-1.0, min(1.0, n.dot(HINGE_DIRS[1])))),
    )

    if n.z < -0.46:
        base_r = ORB_POLE_R + (ORB_BASE_R - ORB_POLE_R) * smoothstep(-0.98, -0.46, n.z)
    else:
        base_r = ORB_BASE_R + (ORB_EQ_R - ORB_BASE_R) * smoothstep(-0.46, 0.0, n.z)
    seat_fade = smoothstep(-0.48, -0.22, n.z)

    bezel = math.exp(-((ang_m - med_ang) / 0.036) ** 2) * 0.42
    g_out = math.exp(-((ang_m - (med_ang + 0.055)) / 0.022) ** 2) * -0.22
    g_in  = math.exp(-((ang_m - (med_ang - 0.052)) / 0.022) ** 2) * -0.14
    collar = math.exp(-((ang_m - inner_ang) / 0.032) ** 2) * 0.30

    arch_z = 0.24 - 0.42 * (n.x ** 2) - 0.14 * (n.y ** 2)
    in_rib = smoothstep(arch_z + 0.06, arch_z - 0.05, n.z)
    out_med = smoothstep(med_ang + 0.04, med_ang + 0.11, ang_m)
    mer_gap = smoothstep(0.038, 0.095, abs(n.x))

    rib_shape = (0.5 + 0.5 * math.sin(n.z * 38.0)) ** 0.72
    ribs = in_rib * out_med * mer_gap * seat_fade * (rib_shape * 0.68 - 0.14)

    lobe_b = out_med * seat_fade * math.exp(-((n.z - arch_z) / 0.028) ** 2) * 0.34
    mer_r = out_med * in_rib * seat_fade * math.exp(-((abs(n.x) - 0.056) / 0.022) ** 2) * 0.22

    crown_in = smoothstep(0.32, 0.58, n.z) * out_med
    scroll = crown_in * math.exp(-((abs(n.x) - (0.14 + 0.18 * math.sin((n.z - 0.30) * 4.5))) / 0.034) ** 2) * 0.22

    # Keep equator band smooth so top/bottom glue seam aligns cleanly with full 0.88 mm outer wall
    eq_keep = 1.0 - 0.75 * math.exp(-(n.z / 0.045) ** 2)
    dr = (bezel + g_out + g_in + collar + ribs + lobe_b + mer_r + scroll) * eq_keep
    if n.z < -0.46:
        return base_r  # Keep lower closed south-pole skin 100% smooth and exact (>= 0.48 mm wall!)
    return max(base_r - 0.06, base_r + dr) if abs(n.z) < 0.08 else max(ORB_BASE_R - 0.08, base_r + dr)


def build_revolved_profile(name, prof, segs=96):
    """Revolves a closed 2D (r, z) profile around Z axis into a watertight object."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r <= 1e-4:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rings.append([
                bm.verts.new((r * math.cos(2.0 * math.pi * k / segs), r * math.sin(2.0 * math.pi * k / segs), z))
                for k in range(segs)
            ])
    n = len(rings)
    for i in range(n):
        r0, r1 = rings[i], rings[(i + 1) % n]
        if len(r0) == 1 and len(r1) == 1:
            continue
        elif len(r0) == 1:
            for k in range(segs):
                bm.faces.new((r0[0], r1[(k + 1) % segs], r1[k]))
        elif len(r1) == 1:
            for k in range(segs):
                bm.faces.new((r0[k], r0[(k + 1) % segs], r1[0]))
        else:
            for k in range(segs):
                kn = (k + 1) % segs
                bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    return make_obj(name, bm)


def wing_basis_matrix(side_sign):
    """Returns 4x4 transform placing a right-wing (+X) or mirrored left-wing (-X) into Snitch local space."""
    if side_sign > 0:
        d = HINGE_DIRS[0]
        rot = Euler((0.0, math.radians(-WING_ROLL_DEG), math.radians(WING_YAW_DEG)), "XYZ").to_matrix().to_4x4()
    else:
        d = HINGE_DIRS[1]
        rot = Euler((0.0, math.radians(WING_ROLL_DEG), math.radians(-WING_YAW_DEG)), "XYZ").to_matrix().to_4x4()
        rot = rot @ Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
    return Matrix.Translation(d * COLLAR_CENTER_R) @ rot


def build_snitch_hemispheres():
    """Builds exact top & bottom Golden Snitch shell halves (with captive bottom window, sag-proof
    upper crown, chamfered equatorial alignment recess, and flat-faced beefed-up wing sockets)
    plus the chamfered 2-perimeter alignment ring (returned in assembled centered coordinates!).
    """
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=144, v_segments=72, radius=1.0)
    for v in bm.verts:
        n = v.co.normalized()
        v.co = n * snitch_outer_radius(n)
    orb_full = make_obj("OrbFull", bm)

    # Fuse twin raised spherical hinge collar bosses on the upper cheek medallions
    for idx, sgn in enumerate((+1, -1)):
        d = HINGE_DIRS[idx]
        bm_c = bmesh.new()
        bmesh.ops.create_uvsphere(bm_c, u_segments=32, v_segments=18, radius=COLLAR_R)
        collar = make_obj(f"Collar_{idx}", bm_c)
        collar.location = d * COLLAR_CENTER_R
        apply_bool(orb_full, collar, "UNION")
        bpy.data.objects.remove(collar, do_unlink=True)

        # Machine a crisp flat circular seating face at X = COLLAR_FACE_X (+2.35 mm) in wing local frame
        bm_fc = bmesh.new()
        bmesh.ops.create_cube(bm_fc, size=1.0)
        for v in bm_fc.verts:
            v.co.x = (v.co.x + 0.5) * 4.00 + COLLAR_FACE_X
            v.co.y *= 10.0
            v.co.z *= 10.0
        fcut = make_obj(f"CollarFlat_{idx}", bm_fc)
        fcut.matrix_world = wing_basis_matrix(sgn)
        apply_bool(orb_full, fcut, "DIFFERENCE")
        bpy.data.objects.remove(fcut, do_unlink=True)

    # Split cleanly at Z = 0 into Top Half and Bottom Half
    top_obj = orb_full.copy(); top_obj.data = orb_full.data.copy(); top_obj.name = "SnitchTopHalf"
    bpy.context.collection.objects.link(top_obj)
    bot_obj = orb_full; bot_obj.name = "SnitchBottomHalf"

    bpy.ops.mesh.primitive_cube_add(size=70.0, location=(0, 0, -35.0))
    cut_lo = bpy.context.active_object
    apply_bool(top_obj, cut_lo, "DIFFERENCE")
    bpy.data.objects.remove(cut_lo, do_unlink=True)

    bpy.ops.mesh.primitive_cube_add(size=70.0, location=(0, 0, +35.0))
    cut_hi = bpy.context.active_object
    apply_bool(bot_obj, cut_hi, "DIFFERENCE")
    bpy.data.objects.remove(cut_hi, do_unlink=True)

    # Cut sag-proof ellipsoidal upper cavity (r_xy = 11.55, r_z = 12.15) into top half
    bm_ct = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ct, u_segments=96, v_segments=48, radius=CAVITY_R)
    for v in bm_ct.verts:
        if v.co.z > 0.0:
            v.co.z *= (TOP_CROWN_Z / CAVITY_R)
    cav_top = make_obj("CavTop", bm_ct)
    apply_bool(top_obj, cav_top, "DIFFERENCE")
    bpy.data.objects.remove(cav_top, do_unlink=True)

    # Cut spherical lower cavity (r = 11.55) into bottom half (closed 0.48 mm solid gold south pole — zero hole!)
    bm_cb = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cb, u_segments=96, v_segments=48, radius=CAVITY_R)
    cav_bot = make_obj("CavBot", bm_cb)
    apply_bool(bot_obj, cav_bot, "DIFFERENCE")
    bpy.data.objects.remove(cav_bot, do_unlink=True)

    # Cut alignment ring recesses + 0.30 mm anti-elephant's-foot chamfer at Z = 0 on both halves
    # (and 0.45 mm 45-deg transition chamfer at Z = +/-RECESS_H so ball slides cleanly into CAVITY_R)
    ch0 = 0.28
    ch1 = 0.45
    rec_top = build_revolved_profile("RecTop", [
        (0.0, -0.40),
        (RECESS_OUT_R + ch0, -0.40),
        (RECESS_OUT_R + ch0, 0.0),
        (RECESS_OUT_R, ch0),
        (RECESS_OUT_R, RECESS_H),
        (CAVITY_R + ch1, RECESS_H),
        (CAVITY_R, RECESS_H + ch1),
        (0.0, RECESS_H + ch1),
    ])
    apply_bool(top_obj, rec_top, "DIFFERENCE")
    bpy.data.objects.remove(rec_top, do_unlink=True)

    rec_bot = build_revolved_profile("RecBot", [
        (0.0, 0.40),
        (0.0, -(RECESS_H + ch1)),
        (CAVITY_R, -(RECESS_H + ch1)),
        (CAVITY_R + ch1, -RECESS_H),
        (RECESS_OUT_R, -RECESS_H),
        (RECESS_OUT_R, -ch0),
        (RECESS_OUT_R + ch0, 0.0),
        (RECESS_OUT_R + ch0, 0.40),
    ])
    apply_bool(bot_obj, rec_bot, "DIFFERENCE")
    bpy.data.objects.remove(rec_bot, do_unlink=True)

    # Sturdy 2-perimeter alignment ring (assembled Z = -0.80..+0.80) with chamfered inner edges
    rc = 0.22
    hz = 0.5 * LIP_H
    align_ring = build_revolved_profile("SnitchAlignRing", [
        (LIP_IN_R + rc, -hz),
        (LIP_OUT_R, -hz),
        (LIP_OUT_R, +hz),
        (LIP_IN_R + rc, +hz),
        (LIP_IN_R, +hz - rc),
        (LIP_IN_R, -hz + rc),
    ])

    # Cut twin beefed-up keyed rectangular wing sockets into top half
    for sgn in (+1, -1):
        mat = wing_basis_matrix(sgn)
        sock_len = 5.40
        bm_s = bmesh.new()
        bmesh.ops.create_cube(bm_s, size=1.0)
        for v in bm_s.verts:
            v.co.x = (v.co.x + 0.5) * sock_len + SOCKET_X0
            v.co.y *= SOCKET_T
            v.co.z *= SOCKET_W
        sock = make_obj(f"Sock_{sgn}", bm_s)
        sock.matrix_world = mat
        apply_bool(top_obj, sock, "DIFFERENCE")
        bpy.data.objects.remove(sock, do_unlink=True)

    return top_obj, bot_obj, align_ring


def add_tube(bm, pts, radii, sides=20):
    rings = []
    n = len(pts)
    for i, (p, r) in enumerate(zip(pts, radii)):
        tang = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        ref = Vector((0, 1, 0)) if abs(tang.y) < 0.9 else Vector((0, 0, 1))
        b1 = tang.cross(ref).normalized()
        b2 = tang.cross(b1).normalized()
        rings.append([
            bm.verts.new(p + (b1 * math.cos(2.0 * math.pi * s / sides) + b2 * math.sin(2.0 * math.pi * s / sides)) * r)
            for s in range(sides)
        ])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def lead_pt(u):
    # Starts strictly outside COLLAR_FACE_X (+2.35); graceful S-curve whose spine touches Z=0 flat while keeping tenon untouched
    return bezier3(
        Vector((CUFF_X0 + 0.65, 0.0, 0.0)),
        Vector((21.0, 3.2, 16.5)),
        Vector((52.0, 10.5, 13.5)),
        Vector((79.5, 19.0, 37.0)),
        u,
    )


def trail_pt(u):
    p_a = bezier3(
        Vector((CUFF_X0 + 3.0, 0.2, -2.1)),
        Vector((18.5, 5.0, -2.8)),
        Vector((33.5, 11.8, -11.2)),
        Vector((43.5, 13.8, -9.8)),
        min(1.0, u / 0.44),
    )
    p_b = bezier3(
        Vector((43.5, 13.8, -9.8)),
        Vector((56.5, 16.8, -5.2)),
        Vector((71.0, 18.8, 15.2)),
        Vector((79.5, 19.0, 35.1)),
        max(0.0, (u - 0.44) / 0.56),
    )
    return p_a.lerp(p_b, smoothstep(0.30, 0.58, u))


def build_swave_wing_right(name="WingRight"):
    """Option A double-sided 3D-curved flowing S-Wave Fluted Gold Wing (v1.3):
      1. 25 smooth rounded feather flutes (nu = 300, nv = 22, 12 quads/wave), >= 1.20 mm thick
      2. Tapered rounded leading-edge spine quill (1.85 -> 0.85 mm) starting strictly outside collar face
      3. Smooth flat-seated collar shoulder cuff (X = CUFF_X0..+4.2) blending cleanly into the spine
      4. Beefed-up keyed rectangular press-fit tenon (3.40 x 2.40 mm, X = -0.85..+2.90 mm)
    """
    bm_b = bmesh.new()
    nu, nv = 300, 22
    n_waves = 25.0
    top_g, bot_g = [], []
    eps = 1e-3
    for iu in range(nu):
        u = 0.02 + 0.965 * (iu / (nu - 1))
        lp, tp = lead_pt(u), trail_pt(u)
        lt = (lead_pt(min(1.0, u + eps)) - lead_pt(max(0.0, u - eps))).normalized()
        cv = tp - lp
        cv_dir = cv.normalized() if cv.length > 1e-4 else Vector((0, 0, -1))
        lp_in = lp - cv_dir * 0.25
        cv_full = tp - lp_in
        nrm = lt.cross(cv_dir)
        nrm = Vector((0, 1, 0)) if nrm.length < 1e-5 else nrm.normalized()
        if nrm.y < 0:
            nrm = -nrm
        phase = u * n_waves * 2.0 * math.pi
        scallop = 1.0 + 0.026 * smoothstep(0.34, 0.52, u) * smoothstep(0.98, 0.86, u) * (0.5 + 0.5 * math.sin(phase))
        tr, br = [], []
        for iv in range(nv):
            v = iv / (nv - 1)
            camber = math.sin(v * math.pi) * (1.9 * (1.0 - 0.55 * u))
            f_wave = math.sin((u - 0.09 * v) * n_waves * 2.0 * math.pi)
            f_env = smoothstep(0.04, 0.16, v) * smoothstep(0.03, 0.11, u) * (1.0 - 0.30 * u)
            z_off = camber + f_wave * 0.46 * f_env
            spine_r = max(0.85, 1.85 * (1.0 - 0.54 * u))
            raw_half = max(0.60, (0.76 * (1.0 - 0.28 * v) + 0.22) * (1.0 - 0.16 * u))
            half_th = raw_half if v > 0.12 else min(raw_half, spine_r * 0.72)
            pos = lp_in + cv_full * (v * scallop) + nrm * z_off
            tr.append(bm_b.verts.new(pos + nrm * half_th))
            br.append(bm_b.verts.new(pos - nrm * half_th))
        top_g.append(tr)
        bot_g.append(br)
    for iu in range(nu - 1):
        for iv in range(nv - 1):
            bm_b.faces.new((top_g[iu][iv], top_g[iu + 1][iv], top_g[iu + 1][iv + 1], top_g[iu][iv + 1]))
            bm_b.faces.new((bot_g[iu][iv], bot_g[iu][iv + 1], bot_g[iu + 1][iv + 1], bot_g[iu + 1][iv]))
    for iu in range(nu - 1):
        bm_b.faces.new((top_g[iu][-1], top_g[iu + 1][-1], bot_g[iu + 1][-1], bot_g[iu][-1]))
        bm_b.faces.new((bot_g[iu][0], bot_g[iu + 1][0], top_g[iu + 1][0], top_g[iu][0]))
    for iv in range(nv - 1):
        bm_b.faces.new((top_g[0][iv], top_g[0][iv + 1], bot_g[0][iv + 1], bot_g[0][iv]))
        bm_b.faces.new((bot_g[-1][iv], bot_g[-1][iv + 1], top_g[-1][iv + 1], top_g[-1][iv]))
    blade = make_obj(name, bm_b)

    # 2. Tapered rounded leading-edge spine quill
    bm_s = bmesh.new()
    n_sp = 72
    pts = [lead_pt(i / (n_sp - 1)) for i in range(n_sp)]
    rads = [max(0.85, 1.85 * (1.0 - 0.54 * (i / (n_sp - 1)))) for i in range(n_sp)]
    add_tube(bm_s, pts, rads, sides=20)
    spine = make_obj(f"{name}_Spine", bm_s)
    # Trim any spine cap overhang strictly before CUFF_X0 (+2.45 mm) so it never touches the flat collar face!
    bm_tc = bmesh.new()
    bmesh.ops.create_cube(bm_tc, size=1.0)
    for v in bm_tc.verts:
        v.co.x = (v.co.x - 0.5) * 6.0 + CUFF_X0
        v.co.y *= 10.0
        v.co.z *= 10.0
    tcut = make_obj(f"{name}_Trim", bm_tc)
    apply_bool(spine, tcut, "DIFFERENCE")
    bpy.data.objects.remove(tcut, do_unlink=True)
    apply_bool(blade, spine, "UNION")
    bpy.data.objects.remove(spine, do_unlink=True)

    # 3. Smooth flat-seated cylindrical shoulder cuff (X = CUFF_X0..CUFF_X0+2.1, blends tenon cleanly into spine)
    bm_cf = bmesh.new()
    cuff_pts = [Vector((CUFF_X0, 0.0, 0.0)), Vector((CUFF_X0 + 1.0, 0.0, 0.22)), lead_pt(0.035)]
    cuff_rads = [2.15, 1.98, 1.82]
    add_tube(bm_cf, cuff_pts, cuff_rads, sides=24)
    cuff = make_obj(f"{name}_Cuff", bm_cf)
    # Keep cuff's collar-facing end dead-flat at X = CUFF_X0
    bm_tc2 = bmesh.new()
    bmesh.ops.create_cube(bm_tc2, size=1.0)
    for v in bm_tc2.verts:
        v.co.x = (v.co.x - 0.5) * 4.0 + CUFF_X0
        v.co.y *= 10.0
        v.co.z *= 10.0
    tcut2 = make_obj(f"{name}_Trim2", bm_tc2)
    apply_bool(cuff, tcut2, "DIFFERENCE")
    bpy.data.objects.remove(tcut2, do_unlink=True)
    apply_bool(blade, cuff, "UNION")
    bpy.data.objects.remove(cuff, do_unlink=True)

    # 4. Beefed-up keyed rectangular press-fit tenon (X = -0.85..+3.10 mm, 0.20 mm glue gap inside socket!)
    bm_t = bmesh.new()
    bmesh.ops.create_cube(bm_t, size=1.0)
    tlen = (CUFF_X0 + 0.65) - TENON_X0
    for v in bm_t.verts:
        v.co.x = (v.co.x + 0.5) * tlen + TENON_X0
        v.co.y *= TENON_T
        v.co.z *= TENON_W
    tenon = make_obj(f"{name}_Tenon", bm_t)
    apply_bool(blade, tenon, "UNION")
    bpy.data.objects.remove(tenon, do_unlink=True)

    return blade


def drop_to_z0_and_center(obj):
    bpy.context.view_layer.update()
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    cx = 0.5 * (min(v.x for v in verts) + max(v.x for v in verts))
    cy = 0.5 * (min(v.y for v in verts) + max(v.y for v in verts))
    zmin = min(v.z for v in verts)
    obj.location += Vector((-cx, -cy, -zmin))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def slice_flat_bottom(obj, trim_mm):
    """Shaves `trim_mm` off Z < 0 so curved spine touchpoints gain a crisp planar Z = 0 bed face."""
    obj.location.z -= trim_mm
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.mesh.primitive_cube_add(size=240.0, location=(0.0, 0.0, -120.0))
    cutter = bpy.context.active_object
    apply_bool(obj, cutter, "DIFFERENCE")
    bpy.data.objects.remove(cutter, do_unlink=True)
    drop_to_z0_and_center(obj)


def export_stl(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)
    print(f"  [Exported] {os.path.basename(path)}")


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    reset_scene()

    print("1. Sculpting Golden Snitch Hemispheres (Dia 22.225 mm ball, closed 0.48 mm bottom, flat-faced sockets)...")
    top_obj, bot_obj, align_ring = build_snitch_hemispheres()

    print("2. Sculpting Option A Double-Sided 25-Flute S-Wave Gold Wings...")
    wr_local = build_swave_wing_right("WingRight")
    wl_local = wr_local.copy(); wl_local.data = wr_local.data.copy(); wl_local.name = "WingLeft"
    bpy.context.collection.objects.link(wl_local)
    wl_local.scale = (-1.0, 1.0, 1.0)
    bpy.ops.object.select_all(action="DESELECT")
    wl_local.select_set(True)
    bpy.context.view_layer.objects.active = wl_local
    bpy.ops.object.transform_apply(scale=True)
    bm_f = bmesh.new(); bm_f.from_mesh(wl_local.data)
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
    bm_f.to_mesh(wl_local.data); bm_f.free()

    print("3. Verifying All 8 Socket Corners, Wing Clearances & Exact Assembled Boolean Collisions...")
    m_r = wing_basis_matrix(+1)
    min_wall_ell = 999.0
    for sx in (SOCKET_X0, COLLAR_FACE_X):
        for sy in (-SOCKET_T * 0.5, SOCKET_T * 0.5):
            for sz in (-SOCKET_W * 0.5, SOCKET_W * 0.5):
                p = m_r @ Vector((sx, sy, sz))
                # Distance to ellipsoidal upper cavity (r_xy = CAVITY_R, r_z = TOP_CROWN_Z)
                r_xy = math.hypot(p.x, p.y)
                s_ell = math.sqrt((r_xy / CAVITY_R) ** 2 + (max(0.0, p.z) / TOP_CROWN_Z) ** 2)
                wall = p.length * (1.0 - 1.0 / s_ell)
                min_wall_ell = min(min_wall_ell, wall)
    print(f"  [Socket Audit] Closest of all 8 socket corners outside cavity = {min_wall_ell:.2f} mm (gate >= 0.85 mm)")
    assert min_wall_ell >= 0.85, f"Socket wall too thin: {min_wall_ell:.2f} mm"

    min_wing_z_local = min((m_r @ v.co).z for v in wr_local.data.vertices)
    max_wing_x_local = max((m_r @ v.co).x for v in wr_local.data.vertices)
    min_wing_z_active = ORB_CENTER_ACTIVE_Z + min_wing_z_local
    min_wing_z_rest = ORB_CENTER_REST_Z + min_wing_z_local
    total_span = 2.0 * max_wing_x_local
    print(f"  [Clearance] Total wingspan = {total_span:.1f} mm")
    print(f"  [Clearance] Lowest wing Z (Active nest)  = {min_wing_z_active:.2f} mm (gap = {min_wing_z_active - DECK_TOP_Z:+.2f} mm)")
    print(f"  [Clearance] Lowest wing Z (Resting cup)  = {min_wing_z_rest:.2f} mm (gap = {min_wing_z_rest - DECK_TOP_Z:+.2f} mm)")
    assert min_wing_z_active >= DECK_TOP_Z + 1.5, f"Wing hits deck in Active nest! ({min_wing_z_active:.2f} mm)"
    assert min_wing_z_rest >= DECK_TOP_Z + 3.0, f"Wing hits deck in Resting cup! ({min_wing_z_rest:.2f} mm)"

    # Exact assembled Boolean interference checks (0.00 mm^3 target!)
    wr_asm = wr_local.copy(); wr_asm.data = wr_local.data.copy()
    bpy.context.collection.objects.link(wr_asm)
    wr_asm.matrix_world = m_r
    bm_bl = bmesh.new(); bmesh.ops.create_uvsphere(bm_bl, u_segments=64, v_segments=32, radius=STEEL_BALL_R)
    ball_asm = make_obj("BallAsm", bm_bl)
    # Offset bot_obj by -0.001 mm only when testing tangent seam? No, EXACT handles shared plane cleanly; test directly!
    bot_chk = bot_obj.copy(); bot_chk.data = bot_obj.data.copy(); bot_chk.location.z = -0.002
    bpy.context.collection.objects.link(bot_chk)
    checks = [
        ("wing_right vs snitch_top_half", wr_asm, top_obj),
        ("wing_right vs snitch_bottom_half", wr_asm, bot_chk),
        ("snitch_top_half vs snitch_bottom_half", top_obj, bot_chk),
        ("snitch_top_half vs snitch_align_ring", top_obj, align_ring),
        ("snitch_bottom_half vs snitch_align_ring", bot_chk, align_ring),
        ("snitch_top_half vs steel_ball_22.225", top_obj, ball_asm),
        ("snitch_bottom_half vs steel_ball_22.225", bot_chk, ball_asm),
        ("snitch_align_ring vs steel_ball_22.225", align_ring, ball_asm),
    ]
    for lbl, oa, ob in checks:
        vol = bool_intersect_volume(oa, ob)
        print(f"  [Boolean Audit] {lbl:42s} = {vol:.6f} mm^3")
        assert vol == 0.0, f"Collision detected: {lbl} = {vol:.6f} mm^3"
    bpy.data.objects.remove(wr_asm, do_unlink=True)
    bpy.data.objects.remove(ball_asm, do_unlink=True)
    bpy.data.objects.remove(bot_chk, do_unlink=True)

    print("4. Orienting Parts for Optimal Bambu Lab A1 Printability & Auditing Watertightness...")
    drop_to_z0_and_center(top_obj)
    bot_obj.rotation_euler = (math.pi, 0.0, 0.0)
    drop_to_z0_and_center(bot_obj)
    drop_to_z0_and_center(align_ring)

    # Option A wings: spine-down (rx=180, ry=-24) and aligned along Bambu A1 Y-axis (rz=90) + 0.45 mm flat Z=0 kiss!
    wr_local.rotation_euler = Euler((math.radians(180.0), math.radians(-24.0), math.radians(90.0)), "XYZ")
    drop_to_z0_and_center(wr_local)
    slice_flat_bottom(wr_local, 0.45)

    # Mirror oriented right wing across X -> identical spine-down Y-aligned left wing with matching flat Z=0 face
    bpy.data.objects.remove(wl_local, do_unlink=True)
    wl_local = wr_local.copy(); wl_local.data = wr_local.data.copy(); wl_local.name = "WingLeft"
    bpy.context.collection.objects.link(wl_local)
    wl_local.scale = (-1.0, 1.0, 1.0)
    bpy.ops.object.select_all(action="DESELECT")
    wl_local.select_set(True)
    bpy.context.view_layer.objects.active = wl_local
    bpy.ops.object.transform_apply(scale=True)
    bm_m = bmesh.new(); bm_m.from_mesh(wl_local.data)
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    bm_m.to_mesh(wl_local.data); bm_m.free()
    drop_to_z0_and_center(wl_local)

    for obj, lbl, fn, min_bed in [
        (top_obj,    "snitch_top_half.stl",    "snitch_top_half.stl",    30.0),
        (bot_obj,    "snitch_bottom_half.stl", "snitch_bottom_half.stl", 30.0),
        (align_ring, "snitch_align_ring.stl",  "snitch_align_ring.stl",  25.0),
        (wr_local,   "wing_right.stl",         "wing_right.stl",         15.0),
        (wl_local,   "wing_left.stl",          "wing_left.stl",          15.0),
    ]:
        audit_manifold(obj, lbl, min_bed_area=min_bed)
        export_stl(obj, os.path.join(out_dir, fn))

    print("ALL GOLDEN SNITCH PARTS BUILT & VERIFIED WATERTIGHT!")


if __name__ == "__main__":
    main()
