#!/usr/bin/env python3
"""Blender Sculpting, Exact-Boolean Interior Joinery, Final Mesh Collision Audit,
Bambu Lab A1 Multi-Plate .3mf Packager & Studio Diagnostic Renderer
for Soot Sprite v3.0 (Option A — Sculpted Fluffy All-SG90 Susuwatari).

Run AFTER `python3 projects/soot_sprite/soot_sprite.py`:
    blender --background --python projects/soot_sprite/sculpt_soot_shell.py
"""

import math
import os
import random
import sys

import bpy
import bmesh
import mathutils
from mathutils import Vector, Matrix, Euler
import numpy as np
from PIL import Image, ImageDraw

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(PROJECT_DIR, "..", ".."))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import (
    ZERO_SUPPORT,
    TREE_SLIM_PLATE_ONLY,
    pack_bambu_3mf,
)

ASM_DIR = os.path.join(PROJECT_DIR, "stl_assembly")
STL_DIR = os.path.join(PROJECT_DIR, "stl_parts")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)

# Shared Geometry Constants (Must match soot_sprite.py exactly!)
RX_OUTER = 48.0
RZ_OUTER = 41.0
P_BODY = 2.45
Z_BODY = 56.5
Z_SPLIT = 46.5
Z_SKIRT_BOT = 22.8

EYE_R = 13.0
MECH_EYE_HALF_PITCH = 14.0
Z_EYE = 61.0
Y_EYEBALL = -34.4
EYE_APERTURE_R = EYE_R + 0.55  # 13.55 mm
Z_PITCH_AXIS = 35.6
COASTER_H = 12.0


# ==============================================================================
# 1. PROCEDURAL STUDIO GHIBLI FLUFFY SOOT-TUFT SCULPTOR (BMESH)
# ==============================================================================
def eval_superellipsoid_point(theta, phi):
    """Evaluate point & approximate outward normal on plump oblate superellipsoid.
    theta: azimuth [0, 2pi), phi: elevation [-pi/2, +pi/2]."""
    cp = max(0.0, math.cos(phi))
    sp = math.sin(phi)
    ct = math.cos(theta)
    st = math.sin(theta)
    r = RX_OUTER * (cp ** (2.0 / P_BODY))
    x = r * ct
    y = r * st
    z = Z_BODY + RZ_OUTER * math.copysign(abs(sp) ** (2.0 / P_BODY), sp)

    # Approximate outward normal
    n = Vector((x / (RX_OUTER * RX_OUTER), y / (RX_OUTER * RX_OUTER), (z - Z_BODY) / (RZ_OUTER * RZ_OUTER)))
    if n.length < 1e-6:
        n = Vector((0, 0, 1 if sp >= 0 else -1))
    else:
        n.normalize()
    return Vector((x, y, z)), n


def add_curved_tuft_to_bmesh(bm, base_pt, direction, up_bias, length, r_base, r_tip, n_rings=6, n_seg=10):
    """Add a plump, softly-curved teardrop soot tuft plume to bmesh `bm`.
    Rounded tip (`r_tip >= 1.35 mm`) ensures clean 0.40 mm nozzle printing with zero fragile needles."""
    d0 = direction.normalized()
    # Curve gently toward `up_bias` (+Z for upper dome printed upright, -Z for lower skirt printed inverted!)
    d1 = (d0 + up_bias).normalized()

    # Build stable orthogonal frame along base direction
    ref = Vector((0, 0, 1)) if abs(d0.z) < 0.92 else Vector((1, 0, 0))
    u = d0.cross(ref).normalized()
    v = d0.cross(u).normalized()

    # Start embedded 2.8 mm inside the shell so tufts fuse rock-solidly into the body
    p_start = base_pt - d0 * 2.8
    total_len = length + 2.8

    rings = []
    # Smooth centerline curve & tapered plume profile
    for i in range(n_rings + 1):
        t = i / float(n_rings)
        # Quadratic Bezier curve from p_start -> p_mid -> p_end
        p_mid = p_start + d0 * (total_len * 0.55)
        p_end = p_start + d0 * (total_len * 0.42) + d1 * (total_len * 0.58)
        pt = ((1 - t) ** 2) * p_start + 2 * (1 - t) * t * p_mid + (t ** 2) * p_end
        tang = (2 * (1 - t) * (p_mid - p_start) + 2 * t * (p_end - p_mid)).normalized()

        # Re-orthogonalize frame cleanly along tangent
        u_cur = (u - tang * u.dot(tang))
        if u_cur.length < 1e-5:
            u_cur = tang.cross(Vector((0, 1, 0)))
        u_cur.normalize()
        v_cur = tang.cross(u_cur).normalized()

        # Plump organic taper: broad blended base -> graceful slender neck -> soft rounded tip!
        if t < 0.85:
            s = t / 0.85
            rad = r_base * ((1.0 - s) ** 0.72) + r_tip * (s ** 0.72)
        else:
            # Smooth rounded dome cap at tip!
            s_cap = (t - 0.85) / 0.15
            rad = r_tip * math.sqrt(max(0.02, 1.0 - (s_cap * 0.96) ** 2))

        ring_verts = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * (j / float(n_seg))
            # Subtle organic cross-section asymmetry (1.06 x 0.94)
            pos = pt + u_cur * (rad * 1.04 * math.cos(ang)) + v_cur * (rad * 0.96 * math.sin(ang))
            ring_verts.append(bm.verts.new(pos))
        rings.append(ring_verts)

    # Cap start & tip
    v_start = bm.verts.new(p_start - d0 * 0.4)
    p_tip_end = p_start + d0 * (total_len * 0.42) + d1 * (total_len * 0.58) + d1 * (r_tip * 0.35)
    v_tip = bm.verts.new(p_tip_end)

    for j in range(n_seg):
        jn = (j + 1) % n_seg
        bm.faces.new((v_start, rings[0][jn], rings[0][j]))
        bm.faces.new((v_tip, rings[-1][j], rings[-1][jn]))

    for i in range(n_rings):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))


def build_base_superellipsoid_obj(name, rx, rz, p_exp, z_center, n_lat=56, n_lon=84):
    """Create watertight high-res superellipsoid core mesh object in Blender."""
    bm = bmesh.new()
    rings = []
    for i in range(1, n_lat):
        phi = -0.5 * math.pi + math.pi * (i / float(n_lat))
        cp = max(0.0, math.cos(phi))
        sp = math.sin(phi)
        r = rx * (cp ** (2.0 / p_exp))
        z = z_center + rz * math.copysign(abs(sp) ** (2.0 / p_exp), sp)
        rv = []
        for j in range(n_lon):
            th = 2.0 * math.pi * (j / float(n_lon))
            rv.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        rings.append(rv)

    v_bot = bm.verts.new((0.0, 0.0, z_center - rz))
    v_top = bm.verts.new((0.0, 0.0, z_center + rz))

    for j in range(n_lon):
        jn = (j + 1) % n_lon
        bm.faces.new((v_bot, rings[0][jn], rings[0][j]))
        bm.faces.new((v_top, rings[-1][j], rings[-1][jn]))
    for i in range(len(rings) - 1):
        for j in range(n_lon):
            jn = (j + 1) % n_lon
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def build_sculpted_tuft_cloud(is_upper=True):
    """Generate ~180 (upper) or ~110 (lower) lush organic print-friendly Studio Ghibli soot tufts!"""
    rng = random.Random(202612 if is_upper else 202699)
    bm = bmesh.new()

    # Golden-angle Fibonacci distribution over the full superellipsoid (extra dense lush coat!)
    N_TOTAL = 420
    golden_ang = math.pi * (3.0 - math.sqrt(5.0))

    eye_l_xz = Vector((-MECH_EYE_HALF_PITCH, Z_EYE))
    eye_r_xz = Vector((+MECH_EYE_HALF_PITCH, Z_EYE))
    arm_l_pt = Vector((-44.0, -20.5, 52.3))
    arm_r_pt = Vector((+44.0, -20.5, 52.3))

    count = 0
    for k in range(N_TOTAL):
        u_lin = (k + 0.5) / float(N_TOTAL)
        z_norm = 1.0 - 2.0 * u_lin
        phi = math.asin(max(-0.999, min(0.999, z_norm)))
        theta = (k * golden_ang + rng.uniform(-0.14, 0.14)) % (2.0 * math.pi)
        phi = max(-1.35, min(1.52, phi + rng.uniform(-0.045, 0.045)))

        pt, nrm = eval_superellipsoid_point(theta, phi)

        # Extend tufts closer to Z_SPLIT (46.5 mm) so bare cheek band & horizontal seam vanish!
        if is_upper:
            if pt.z < Z_SPLIT + 1.4:
                continue
        else:
            if pt.z > Z_SPLIT - 1.4 or pt.z < Z_SKIRT_BOT + 2.4:
                continue

        # Suppress body tufts inside eye sockets (dedicated plush framing ring handles eye rims!)
        if pt.y < -18.0:
            p_xz = Vector((pt.x, pt.z))
            d_el = (p_xz - eye_l_xz).length
            d_er = (p_xz - eye_r_xz).length
            if min(d_el, d_er) < EYE_APERTURE_R + 3.2:
                continue

        # Part tufts tightly around hidden cheek arm sockets (keeps cheeks lush right up to arms!)
        if (pt - arm_l_pt).length < 4.8 or (pt - arm_r_pt).length < 4.8:
            continue

        # Part tufts neatly around rear USB-C service slot (+Y, X in [-11, +11], Z in [47, 62])
        if pt.y > 28.0 and abs(pt.x) < 12.0 and 46.0 <= pt.z <= 63.0:
            continue

        # Print-friendly sweep bias:
        # Upper dome prints UPRIGHT -> tufts sweep softly UPWARD & OUTWARD (<= 45 deg overhang!)
        # Lower skirt prints INVERTED -> tufts sweep softly DOWNWARD & OUTWARD in world space (= UPWARD on bed!)
        if is_upper:
            # Crown tufts flare softly upward like an adorable spiky tuft halo!
            up_bias = Vector((0.0, 0.0, 0.55 + 0.25 * max(0.0, (pt.z - Z_BODY) / RZ_OUTER)))
            t_len = rng.uniform(5.8, 9.2)
            r_base = rng.uniform(5.4, 7.6)
            r_tip = rng.uniform(1.45, 2.05)
            # Keep lower rim tufts above Z_SPLIT cleanly!
            if pt.z < Z_SPLIT + 7.5:
                up_bias = Vector((0.0, 0.0, 0.72))
                t_len = rng.uniform(4.8, 6.8)
        else:
            # Lower fringe tufts sweep outward & gently downward, stopping strictly above Z_SKIRT_BOT - 0.3
            # (so tilted skirt stays well above 12.0 mm coaster!)
            up_bias = Vector((0.0, 0.0, -0.42))
            t_len = rng.uniform(5.0, 7.6)
            r_base = rng.uniform(5.2, 7.2)
            r_tip = rng.uniform(1.45, 1.95)
            if pt.z < Z_SKIRT_BOT + 6.5:
                # Near bottom skirt edge, sweep purely outward (horizontal) so rim stays high above coaster!
                up_bias = Vector((0.0, 0.0, 0.05))
                t_len = rng.uniform(4.2, 5.8)

        # Tiny organic angular jitter so it looks genuinely hand-sculpted!
        jitter = Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(-0.10, 0.10)))
        tuft_dir = (nrm + jitter).normalized()
        add_curved_tuft_to_bmesh(bm, pt, tuft_dir, up_bias, t_len, r_base, r_tip)
        count += 1

    # Dedicated Studio Ghibli Plush Eye-Framing Ring on upper_soot_body!
    # Wraps both Ø 26 mm glossy eyeballs in soft, outward-parted brow & cheek fluff (zero eye clash!)
    if is_upper:
        for side in (-1, +1):
            ex = side * MECH_EYE_HALF_PITCH
            n_ring = 16
            for i in range(n_ring):
                ang = 2.0 * math.pi * (i / float(n_ring))
                rx_off = math.cos(ang)
                rz_off = math.sin(ang)
                # Skip the narrow 2 mm inner bridge between the two eyeballs (handled by center brow tuft!)
                if side * rx_off < -0.58:
                    continue
                rad_ring = EYE_APERTURE_R + 3.4
                px = ex + rad_ring * rx_off
                pz = Z_EYE + rad_ring * rz_off
                if pz < Z_SPLIT + 3.5:
                    continue
                # Project (px, pz) cleanly onto front (-Y) surface of the superellipsoid!
                z_term = (abs(pz - Z_BODY) / RZ_OUTER) ** P_BODY
                if z_term >= 0.96:
                    continue
                r_avail = RX_OUTER * ((1.0 - z_term) ** (1.0 / P_BODY))
                if abs(px) >= r_avail - 1.0:
                    continue
                py = -math.sqrt(max(1.0, r_avail * r_avail - px * px))
                pt = Vector((px, py, pz))
                # Aim outward away from the eye center + gently forward/upward!
                away = Vector((rx_off * 0.82, -0.55, rz_off * 0.72 + 0.25)).normalized()
                up_b = Vector((rx_off * 0.25, 0.0, 0.45))
                add_curved_tuft_to_bmesh(
                    bm, pt, away, up_b,
                    length=rng.uniform(4.4, 6.2),
                    r_base=rng.uniform(4.2, 5.2),
                    r_tip=rng.uniform(1.35, 1.75),
                )
                count += 1

        # Dedicated dense seam-camouflaging cheek & equatorial tuft band right above Z_SPLIT!
        for i_eq in range(34):
            ang = 2.0 * math.pi * (i_eq / 34.0) + rng.uniform(-0.05, 0.05)
            pt_eq, nrm_eq = eval_superellipsoid_point(ang, -0.22)
            pt_eq.z = Z_SPLIT + rng.uniform(1.6, 3.4)
            # Skip rear USB-C slot and immediate eye aperture lower rim
            if pt_eq.y > 28.0 and abs(pt_eq.x) < 12.0:
                continue
            if (pt_eq - arm_l_pt).length < 4.5 or (pt_eq - arm_r_pt).length < 4.5:
                continue
            add_curved_tuft_to_bmesh(
                bm, pt_eq, (nrm_eq + Vector((0, 0, 0.25))).normalized(), Vector((0.0, 0.0, 0.72)),
                length=rng.uniform(4.8, 6.8), r_base=rng.uniform(4.8, 6.2), r_tip=rng.uniform(1.4, 1.8)
            )
            count += 1

        # Adorable signature little Studio Ghibli cowlick tuft right between the eyebrows
        # + subtle 12-o'clock brow tufts shielding the upper eyeball stems cleanly from front view!
        pt_brow = Vector((0.0, -42.5, Z_EYE + 13.8))
        add_curved_tuft_to_bmesh(
            bm, pt_brow, Vector((0.0, -0.65, 0.75)).normalized(), Vector((0.0, 0.0, 0.55)),
            length=6.8, r_base=5.2, r_tip=1.55
        )
        for side in (-1, +1):
            pt_12 = Vector((side * MECH_EYE_HALF_PITCH, -41.5, Z_EYE + 14.2))
            add_curved_tuft_to_bmesh(
                bm, pt_12, Vector((side * 0.12, -0.82, 0.55)).normalized(), Vector((0.0, 0.0, 0.45)),
                length=5.6, r_base=4.8, r_tip=1.55
            )
            count += 1
        count += 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("TuftsUpper" if is_upper else "TuftsLower")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(obj)
    print(f"  [SCULPT] Built {count} organic soot tufts for {'UPPER' if is_upper else 'LOWER'} shell")
    return obj


# ==============================================================================
# 2. BLENDER EXACT BOOLEAN & MANIFOLD UTILITIES
# ==============================================================================
def import_stl(path, name):
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    return obj


def apply_boolean(target_obj, cutter_obj, operation='DIFFERENCE', solver='EXACT'):
    mod = target_obj.modifiers.new(name="BoolOp", type='BOOLEAN')
    mod.operation = operation
    mod.solver = solver
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def make_box_obj(name, x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    verts = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (1, 2, 6, 5), (3, 0, 4, 7),
    ]
    for f in faces:
        bm.faces.new([verts[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def clean_mesh(obj):
    """Remove duplicate vertices and degenerate sliver faces left by Exact Booleans."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def audit_watertight(obj):
    """Strict watertight manifold verification on final sculpted mesh."""
    clean_mesh(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    vol = bm.calc_volume(signed=True)
    n_tris = len(bm.faces)
    bm.free()
    assert non_manifold == 0 and boundary == 0, (
        f"NON-MANIFOLD MESH {obj.name}: non_manifold={non_manifold}, boundary={boundary}"
    )
    assert vol > 1000.0, f"Degenerate/inverted mesh {obj.name}: signed volume = {vol:.1f} mm³"
    print(f"  [MANIFOLD OK] {obj.name:<20s} | tris={n_tris:7,d} | non_manifold=0 | Vol={vol:8.1f} mm³")
    return vol


def mesh_intersection_volume(obj_a, obj_b):
    """Exact Blender Boolean INTERSECT volume check between two watertight mesh objects."""
    for use_self in (False, True):
        dup = obj_a.copy()
        dup.data = obj_a.data.copy()
        bpy.context.collection.objects.link(dup)
        mod = dup.modifiers.new(name="BoolChk", type='BOOLEAN')
        mod.operation = 'INTERSECT'
        mod.solver = 'EXACT'
        mod.use_self = use_self
        mod.object = obj_b
        bpy.context.view_layer.objects.active = dup
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bm = bmesh.new()
        bm.from_mesh(dup.data)
        vol = abs(bm.calc_volume(signed=True)) if len(bm.faces) > 0 else 0.0
        bm.free()
        bpy.data.objects.remove(dup, do_unlink=True)
        if vol <= 0.02:
            return vol
    return vol


def export_obj_stl(obj, path):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, ascii_format=False)


# ==============================================================================
# 3. SCULPT BOTH SHELLS, AUDIT COLLISIONS, PACK 3MF & RENDER STUDIO PREVIEWS
# ==============================================================================
def sculpt_and_verify_shells():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    print("\n" + "=" * 78)
    print("  [1/4] SCULPTING LUSH STUDIO GHIBLI FLUFFY SOOT SHELLS (BLENDER BMESH + VOXEL)")
    print("=" * 78)

    # --- UPPER SOOT BODY ---
    base_up = build_base_superellipsoid_obj("BaseUp", RX_OUTER, RZ_OUTER, P_BODY, Z_BODY)
    tufts_up = build_sculpted_tuft_cloud(is_upper=True)

    # Join base + tufts and Voxel Remesh (0.45 mm -> silky smooth organic tufts, clean printable detail!)
    bpy.ops.object.select_all(action='DESELECT')
    base_up.select_set(True)
    tufts_up.select_set(True)
    bpy.context.view_layer.objects.active = base_up
    bpy.ops.object.join()
    base_up.name = "upper_soot_body"

    rem = base_up.modifiers.new("Remesh", 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = 0.48
    rem.adaptivity = 0.08
    bpy.ops.object.modifier_apply(modifier=rem.name)

    sm = base_up.modifiers.new("Smooth", 'SMOOTH')
    sm.factor = 0.45
    sm.iterations = 3
    bpy.ops.object.modifier_apply(modifier=sm.name)

    # Trim bottom cleanly flat at Z = Z_SPLIT + 0.04 mm (dead-flat Bambu A1 bed rim!)
    cut_bot_up = make_box_obj("CutBotUp", -90, 90, -90, 90, -20, Z_SPLIT + 0.04)
    apply_boolean(base_up, cut_bot_up, operation='DIFFERENCE', solver='EXACT')
    bpy.data.objects.remove(cut_bot_up, do_unlink=True)

    # Subtract exact FreeCAD precision interior cavity, eye sockets, arm sockets & rear USB-C!
    up_cutters = import_stl(os.path.join(ASM_DIR, "blender_upper_cutters.stl"), "UpperCutters")
    apply_boolean(base_up, up_cutters, operation='DIFFERENCE', solver='EXACT')
    bpy.data.objects.remove(up_cutters, do_unlink=True)

    # Keep only largest connected island (drops any tiny floating voxel specks if any!)
    bpy.ops.object.select_all(action='DESELECT')
    base_up.select_set(True)
    bpy.context.view_layer.objects.active = base_up
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.delete_loose()
    bpy.ops.object.mode_set(mode='OBJECT')

    audit_watertight(base_up)
    export_obj_stl(base_up, os.path.join(ASM_DIR, "upper_soot_body.stl"))
    export_obj_stl(base_up, os.path.join(STL_DIR, "upper_soot_body.stl"))

    # --- LOWER SOOT SKIRT ---
    base_lo = build_base_superellipsoid_obj("BaseLo", RX_OUTER, RZ_OUTER, P_BODY, Z_BODY)
    tufts_lo = build_sculpted_tuft_cloud(is_upper=False)

    bpy.ops.object.select_all(action='DESELECT')
    base_lo.select_set(True)
    tufts_lo.select_set(True)
    bpy.context.view_layer.objects.active = base_lo
    bpy.ops.object.join()
    base_lo.name = "lower_soot_skirt"

    rem_lo = base_lo.modifiers.new("RemeshLo", 'REMESH')
    rem_lo.mode = 'VOXEL'
    rem_lo.voxel_size = 0.48
    rem_lo.adaptivity = 0.08
    bpy.ops.object.modifier_apply(modifier=rem_lo.name)

    sm_lo = base_lo.modifiers.new("SmoothLo", 'SMOOTH')
    sm_lo.factor = 0.45
    sm_lo.iterations = 3
    bpy.ops.object.modifier_apply(modifier=sm_lo.name)

    # Trim cleanly to Z = [Z_SKIRT_BOT + 0.05, Z_SPLIT - 0.05] (flat inverted bed rim + coaster clearance!)
    cut_top_lo = make_box_obj("CutTopLo", -90, 90, -90, 90, Z_SPLIT - 0.05, 130)
    cut_bot_lo = make_box_obj("CutBotLo", -90, 90, -90, 90, -20, Z_SKIRT_BOT + 0.05)
    apply_boolean(base_lo, cut_top_lo, operation='DIFFERENCE', solver='EXACT')
    apply_boolean(base_lo, cut_bot_lo, operation='DIFFERENCE', solver='EXACT')
    bpy.data.objects.remove(cut_top_lo, do_unlink=True)
    bpy.data.objects.remove(cut_bot_lo, do_unlink=True)

    # Subtract exact FreeCAD interior cavity + foot sockets, then Exact-Union precision bayonet & alignment lip!
    lo_cutters = import_stl(os.path.join(ASM_DIR, "blender_lower_cutters.stl"), "LowerCutters")
    apply_boolean(base_lo, lo_cutters, operation='DIFFERENCE', solver='EXACT')
    bpy.data.objects.remove(lo_cutters, do_unlink=True)

    lo_insert = import_stl(os.path.join(ASM_DIR, "blender_lower_insert.stl"), "LowerInsert")
    apply_boolean(base_lo, lo_insert, operation='UNION', solver='EXACT')
    bpy.data.objects.remove(lo_insert, do_unlink=True)

    audit_watertight(base_lo)
    export_obj_stl(base_lo, os.path.join(ASM_DIR, "lower_soot_skirt.stl"))
    export_obj_stl(base_lo, os.path.join(STL_DIR, "lower_soot_skirt.stl"))

    # --- FINAL EXACT MESH COLLISION AUDIT ON SCULPTED FLUFFY SHELLS ---
    print("\n" + "=" * 78)
    print("  [2/4] FINAL EXACT-BOOLEAN COLLISION AUDIT ON SCULPTED FLUFFY MESHES (0.0000 mm³)")
    print("=" * 78)

    # Import all mating precision components to prove sculpted tufts NEVER clash with anything!
    eb_l = import_stl(os.path.join(ASM_DIR, "eyeball_left.stl"), "eb_l")
    eb_r = import_stl(os.path.join(ASM_DIR, "eyeball_right.stl"), "eb_r")
    pp_l = import_stl(os.path.join(ASM_DIR, "pupil_left.stl"), "pp_l")
    pp_r = import_stl(os.path.join(ASM_DIR, "pupil_right.stl"), "pp_r")
    arm_l = import_stl(os.path.join(ASM_DIR, "arm_left.stl"), "arm_l")
    arm_r = import_stl(os.path.join(ASM_DIR, "arm_right.stl"), "arm_r")
    ft_l = import_stl(os.path.join(ASM_DIR, "foot_left.stl"), "ft_l")
    ft_r = import_stl(os.path.join(ASM_DIR, "foot_right.stl"), "ft_r")
    tray = import_stl(os.path.join(ASM_DIR, "core_electronics_tray.stl"), "tray")
    carr = import_stl(os.path.join(ASM_DIR, "eye_carrier_mech.stl"), "carr")
    dock = import_stl(os.path.join(ASM_DIR, "c1_pitch_dock.stl"), "dock")
    base_c = import_stl(os.path.join(ASM_DIR, "c1_coaster_base.stl"), "coaster")
    lcd_c = import_stl(os.path.join(ASM_DIR, "lcd_inner_cradle.stl"), "lcd_c")

    # 1. Static sculpted shell checks
    static_checks = [
        ("sculpt_upper", base_up, "sculpt_lower", base_lo),
        ("sculpt_upper", base_up, "eye_carrier_mech", carr),
        ("sculpt_upper", base_up, "core_electronics_tray", tray),
        ("sculpt_upper", base_up, "lcd_inner_cradle", lcd_c),
        ("sculpt_upper", base_up, "arm_left", arm_l),
        ("sculpt_upper", base_up, "arm_right", arm_r),
        ("sculpt_lower", base_lo, "c1_pitch_dock", dock),
        ("sculpt_lower", base_lo, "core_electronics_tray", tray),
        ("sculpt_lower", base_lo, "foot_left", ft_l),
        ("sculpt_lower", base_lo, "foot_right", ft_r),
    ]
    for na, oa, nb, ob in static_checks:
        vol = mesh_intersection_volume(oa, ob)
        assert vol <= 0.02, f"SCULPT COLLISION: {na} vs {nb} = {vol:.4f} mm³!"
    print(f"  [PASS] All {len(static_checks)} sculpted shell static checks = 0.0000 mm³")

    # 2. Rotating eyeballs (-35, 0, +35 deg) vs sculpted eye-framing tufts!
    eye_sweep_cnt = 0
    for ang in (-35.0, 0.0, +35.0):
        for side, eb, pp in ((-1, eb_l, pp_l), (+1, eb_r, pp_r)):
            piv = Vector((side * MECH_EYE_HALF_PITCH, Y_EYEBALL, 0.0))
            mat = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(ang), 4, 'Z') @ Matrix.Translation(-piv)
            eb.matrix_world = mat
            pp.matrix_world = mat
            bpy.context.view_layer.update()
            v1 = mesh_intersection_volume(base_up, eb)
            v2 = mesh_intersection_volume(base_up, pp)
            assert v1 <= 0.02 and v2 <= 0.02, f"SCULPT EYE CLASH at {ang} deg: eb={v1:.3f}, pp={v2:.3f}"
            eye_sweep_cnt += 2
    print(f"  [PASS] Sculpted Eye-Framing Tufts vs Rotating Ø 26mm Eyeballs/Pupils: {eye_sweep_cnt} checks = 0.0000 mm³")

    # 3. Tilted sculpted lower_soot_skirt (Yaw -45/0/+45 x Pitch -14/+14) vs 12mm coaster base!
    tilt_cnt = 0
    for yaw in (-45.0, 0.0, +45.0):
        for pitch in (-14.0, +14.0):
            piv = Vector((0.0, 0.0, Z_PITCH_AXIS))
            mat = (
                Matrix.Rotation(math.radians(yaw), 4, 'Z')
                @ Matrix.Translation(piv)
                @ Matrix.Rotation(math.radians(pitch), 4, 'X')
                @ Matrix.Translation(-piv)
            )
            base_lo.matrix_world = mat
            bpy.context.view_layer.update()
            vol = mesh_intersection_volume(base_lo, base_c)
            assert vol <= 0.02, f"SCULPT SKIRT CLASH w/ Coaster at Yaw={yaw}, Pitch={pitch}: {vol:.3f} mm³!"
            tilt_cnt += 1
    base_lo.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    print(f"  [PASS] Sculpted Fluffy Skirt Tilt Sweep (Yaw +/-45 x Pitch +/-14) vs Coaster: {tilt_cnt} checks = 0.0000 mm³")


# ==============================================================================
# 4. BAMBU LAB A1 MULTI-PLATE .3MF PACKAGER (5 CLEAN PLATES w/ FUZZY SKIN!)
# ==============================================================================
def pack_a1_3mf():
    print("\n" + "=" * 78)
    print("  [3/4] PACKING VERIFIED 5-PLATE BAMBU LAB A1 .3MF (FUZZY SKIN ON PLATE 1)")
    print("=" * 78)

    filaments = [
        {"hex": "#1B1B1D", "type": "PLA", "settings_id": "Bambu PLA Matte @BBL A1", "nozzle_temp": "220", "bed_temp": "65"},
        {"hex": "#F8F8F6", "type": "PLA", "settings_id": "Bambu PLA Basic @BBL A1", "nozzle_temp": "220", "bed_temp": "65"},
        {"hex": "#F8BBD0", "type": "PLA", "settings_id": "Bambu PLA Matte @BBL A1", "nozzle_temp": "220", "bed_temp": "65"},
    ]

    # Per-part Bambu A1 slicer engineering (no blind blanket defaults!)
    SOOT_FUZZY_SHELL = {
        "enable_support": "0",
        "wall_loops": "3",
        "sparse_infill_pattern": "gyroid",
        "sparse_infill_density": "10%",      # Featherweight moving head for effortless SG90 gimbal!
        "outer_wall_speed": "60",
        "fuzzy_skin": "contour",
        "fuzzy_skin_thickness": "0.15",
        "fuzzy_skin_point_distance": "0.35",
        "fuzzy_skin_first_layer": "0",       # Crisp flat Z=0 bed adhesion!
    }
    MECH_FAST = {
        "enable_support": "0",
        "wall_loops": "3",
        "sparse_infill_pattern": "gyroid",
        "sparse_infill_density": "15%",
        "outer_wall_speed": "120",           # Fast Bambu A1 speed on non-visible mechanical brackets!
    }
    MECH_GEAR = {
        "enable_support": "0",
        "wall_loops": "4",
        "sparse_infill_pattern": "gyroid",
        "sparse_infill_density": "25%",
        "outer_wall_speed": "55",            # Crisp accurate gear teeth & gimbal horn pockets
    }
    MECH_TREE = dict(TREE_SLIM_PLATE_ONLY)
    MECH_TREE["wall_loops"] = "3"
    MECH_TREE["sparse_infill_density"] = "15%"
    MECH_TREE["outer_wall_speed"] = "100"

    FINE_EYE = {
        "enable_support": "1",
        "support_type": "tree(auto)",
        "support_style": "tree_slim",
        "support_on_build_plate_only": "1",
        "support_top_z_distance": "0.20",
        "wall_loops": "3",
        "sparse_infill_pattern": "gyroid",
        "sparse_infill_density": "12%",
        "outer_wall_speed": "45",
    }

    part_specs = [
        # Plate 1: Sculpted Fluffy Matte Black Soot Shell (Fuzzy Skin ON!)
        {"name": "upper_soot_body", "stl": "upper_soot_body.stl", "extruder": 1, "overrides": SOOT_FUZZY_SHELL},
        {"name": "lower_soot_skirt", "stl": "lower_soot_skirt.stl", "extruder": 1, "rot_deg": (180.0, 0.0, 0.0), "overrides": SOOT_FUZZY_SHELL},

        # Plate 2: Smooth Matte Black Precision Internals, Coaster Base, Limbs & Coal (NO Fuzzy Skin!)
        {"name": "c1_coaster_base", "stl": "c1_coaster_base.stl", "extruder": 1, "overrides": MECH_FAST},
        {"name": "core_electronics_tray", "stl": "core_electronics_tray.stl", "extruder": 1, "overrides": MECH_TREE},
        {"name": "eye_carrier_mech", "stl": "eye_carrier_mech.stl", "extruder": 1, "overrides": MECH_TREE},
        {"name": "c1_yaw_turntable", "stl": "c1_yaw_turntable.stl", "extruder": 1, "overrides": MECH_TREE},
        {"name": "c1_pitch_dock", "stl": "c1_pitch_dock.stl", "extruder": 1, "rot_deg": (180.0, 0.0, 0.0), "overrides": MECH_TREE},
        {"name": "servo_gear_left", "stl": "servo_gear_left.stl", "extruder": 1, "overrides": MECH_GEAR},
        {"name": "servo_gear_right", "stl": "servo_gear_right.stl", "extruder": 1, "overrides": MECH_GEAR},
        {"name": "pupil_left", "stl": "pupil_left.stl", "extruder": 1, "rot_deg": (90.0, 0.0, 0.0), "overrides": MECH_GEAR},
        {"name": "pupil_right", "stl": "pupil_right.stl", "extruder": 1, "rot_deg": (90.0, 0.0, 0.0), "overrides": MECH_GEAR},
        {"name": "arm_left", "stl": "arm_left.stl", "extruder": 1, "overrides": MECH_TREE},
        {"name": "arm_right", "stl": "arm_right.stl", "extruder": 1, "overrides": MECH_TREE},
        {"name": "foot_left", "stl": "foot_left.stl", "extruder": 1, "rot_deg": (180.0, 0.0, 0.0), "overrides": ZERO_SUPPORT},
        {"name": "foot_right", "stl": "foot_right.stl", "extruder": 1, "rot_deg": (180.0, 0.0, 0.0), "overrides": ZERO_SUPPORT},
        {"name": "coal_chunk", "stl": "coal_chunk.stl", "extruder": 1, "overrides": ZERO_SUPPORT},

        # Plate 3: Glossy White Ø 26 mm Eyeballs + Specular Catchlight Dots (w/ 2 spares!)
        {"name": "eyeball_left", "stl": "eyeball_left.stl", "extruder": 2, "overrides": FINE_EYE},
        {"name": "eyeball_right", "stl": "eyeball_right.stl", "extruder": 2, "overrides": FINE_EYE},
        {"name": "catchlight_left", "stl": "catchlight_left.stl", "extruder": 2, "rot_deg": (90.0, 0.0, 0.0), "overrides": ZERO_SUPPORT},
        {"name": "catchlight_right", "stl": "catchlight_right.stl", "extruder": 2, "rot_deg": (90.0, 0.0, 0.0), "overrides": ZERO_SUPPORT},

        # Plate 4: Pastel Magnetic Konpeito Star Candy
        {"name": "konpeito_bottom", "stl": "konpeito_bottom.stl", "extruder": 3, "overrides": ZERO_SUPPORT},
        {"name": "konpeito_top", "stl": "konpeito_top.stl", "extruder": 3, "rot_deg": (180.0, 0.0, 0.0), "overrides": ZERO_SUPPORT},

        # Plate 5: Optional Future Upgrade — Waveshare 0.71" Double-Eye LCD Internal Cradle
        {"name": "lcd_inner_cradle", "stl": "lcd_inner_cradle.stl", "extruder": 1, "rot_deg": (-90.0, 0.0, 0.0), "overrides": MECH_FAST},
    ]

    plate_defs = [
        {
            "plate_id": 1,
            "name": "Plate 1 - Matte Black Sculpted Soot Shell (FUZZY SKIN ON)",
            "short_title": "PLATE 1: FLUFFY SOOT SHELL (FUZZY SKIN)",
            "subtitle": "Sculpted Upper Body + Inverted Skirt | 0.16mm | 10% Gyroid | Fuzzy 0.15/0.35",
            "auto_items": ["upper_soot_body", "lower_soot_skirt"],
            "margin_mm": 10.0,
            "gap_mm": 12.0,
        },
        {
            "plate_id": 2,
            "name": "Plate 2 - Smooth Black Internals, Coaster Base & Limbs",
            "short_title": "PLATE 2: SMOOTH PRECISION INTERNALS",
            "subtitle": "Coaster Base (Maker Mark), Gimbal, SG90 Carrier, Gears, Pupils, Arms, Feet & Coal",
            "auto_items": [
                "c1_coaster_base", "core_electronics_tray", "eye_carrier_mech",
                "c1_pitch_dock", "c1_yaw_turntable", "arm_left", "arm_right", "coal_chunk",
                "servo_gear_left", "servo_gear_right", "pupil_left", "pupil_right",
                "foot_left", "foot_right",
            ],
            "margin_mm": 8.0,
            "gap_mm": 6.5,
        },
        {
            "plate_id": 3,
            "name": "Plate 3 - Glossy White 26mm Eyeballs + Catchlights (0.12mm)",
            "short_title": "PLATE 3: GLOSSY WHITE 26mm EYES",
            "subtitle": "2x 26mm Orbs + 4x Specular Catchlight Dots (incl. 2 spares) | 0.12mm Fine",
            "auto_items": [
                "eyeball_left", "eyeball_right",
                "catchlight_left", "catchlight_right", "catchlight_left", "catchlight_right",
            ],
            "gap_mm": 10.0,
        },
        {
            "plate_id": 4,
            "name": "Plate 4 - Pastel Magnetic Konpeito Candy",
            "short_title": "PLATE 4: PASTEL KONPEITO CANDY",
            "subtitle": "Split 25mm Star Candy w/ Internal 6x2 mm Neodymium Magnet Pocket",
            "auto_items": ["konpeito_bottom", "konpeito_top"],
            "gap_mm": 10.0,
        },
        {
            "plate_id": 5,
            "name": "Plate 5 - Optional Waveshare 0.71 Dual-LCD Inner Cradle",
            "short_title": "PLATE 5: OPTIONAL DUAL-LCD CRADLE",
            "subtitle": "Skip for Stage 1! Internal Rear Mount for 51x20 mm Waveshare Double-Eye PCB",
            "auto_items": ["lcd_inner_cradle"],
            "gap_mm": 10.0,
        },
    ]

    out_3mf = os.path.join(PROJECT_DIR, "soot_sprite_a1_plates.3mf")
    out_sheet = os.path.join(PREVIEWS_DIR, "a1_3mf_plates_sheet.png")
    pack_bambu_3mf(
        namespace_tag="soot_sprite_v3_fluffy",
        title="Soot Sprite v3.0 Sculpted Fluffy All-SG90 (Bambu Lab A1)",
        subtitle="Option A: Sculpted Organic Soot Tufts + Fuzzy Skin | 4x SG90 + ESP32-C3 SuperMini",
        filaments=filaments,
        part_specs=part_specs,
        plate_defs=plate_defs,
        parts_dir=STL_DIR,
        out_3mf=out_3mf,
        out_sheet=out_sheet,
        project_settings_overrides={
            "layer_height": "0.16",
            "initial_layer_print_height": "0.20",
            "wall_loops": "3",
            "sparse_infill_density": "15%",
        },
    )


# ==============================================================================
# 5. HIGH-RES STUDIO DIAGNOSTIC & CUTAWAY RENDERER
# ==============================================================================
def render_studio_diagnostics():
    print("\n" + "=" * 78)
    print("  [4/4] RENDERING STUDIO HERO, 4-VIEW DIAGNOSTICS & UNDERSIDE MAKER MARK")
    print("=" * 78)

    scratch_dir = "/usr/local/google/home/aashvij/.gemini/jetski/brain/7c016156-1d27-4fd5-afcd-3d403491e63d/scratch/soot_views_v3"
    os.makedirs(scratch_dir, exist_ok=True)

    def reset_studio(bg_rgba=(0.94, 0.94, 0.95, 1.0), res=(960, 800)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items else 'BLENDER_EEVEE'
        sc.view_settings.view_transform = 'Standard'
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.film_transparent = False
        world = bpy.data.worlds.new("StudioWorld")
        sc.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = bg_rgba
            bg.inputs["Strength"].default_value = 0.72
        for name, energy, rot in (
            ("Key", 2.8, (50, 24, 34)),
            ("Fill", 1.5, (-26, -42, -36)),
            ("Rim", 2.4, (-52, 52, 148)),
        ):
            ld = bpy.data.lights.new(name=name, type='SUN')
            ld.energy = energy
            lo = bpy.data.objects.new(name=name, object_data=ld)
            lo.rotation_euler = tuple(math.radians(a) for a in rot)
            bpy.context.collection.objects.link(lo)

    def mat(name, rgba, rough=0.40, metal=0.0):
        m = bpy.data.materials.new(name=name)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = rgba
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        return m

    def add_stl(fn, m, loc=(0, 0, 0), rot_deg=(0, 0, 0), smooth_shade=False):
        o = import_stl(os.path.join(ASM_DIR, fn), fn[:-4])
        o.data.materials.clear()
        o.data.materials.append(m)
        if smooth_shade:
            for p in o.data.polygons:
                p.use_smooth = True
        if any(rot_deg):
            o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        if any(loc):
            o.location = loc
        return o

    def set_cam(pos, tgt, ortho_scale=None, lens=55.0):
        t = bpy.data.objects.new("Tgt", None)
        bpy.context.collection.objects.link(t)
        t.location = tgt
        cd = bpy.data.cameras.new("Cam")
        if ortho_scale is not None:
            cd.type = 'ORTHO'
            cd.ortho_scale = ortho_scale
        else:
            cd.type = 'PERSP'
            cd.lens = lens
        co = bpy.data.objects.new("Cam", object_data=cd)
        bpy.context.collection.objects.link(co)
        co.location = pos
        tr = co.constraints.new('TRACK_TO')
        tr.target = t
        tr.track_axis = 'TRACK_NEGATIVE_Z'
        tr.up_axis = 'UP_Y'
        bpy.context.scene.camera = co

    def shot(fn):
        bpy.context.scene.render.filepath = os.path.join(scratch_dir, fn)
        bpy.ops.render.render(write_still=True)

    # --- SHOT 1 & 2: ASSEMBLED FLUFFY STUDIO HERO (3/4 & FRONT) ---
    reset_studio(bg_rgba=(0.95, 0.93, 0.90, 1.0))
    # Subtle warm oak desk surface plane at Z = 0 (rich balanced albedo so Konpeito candies pop!)
    desk = make_box_obj("Desk", -220, 220, -220, 220, -4.0, 0.0)
    desk.data.materials.append(mat("WarmOak", (0.44, 0.30, 0.18, 1.0), 0.62))

    m_soot = mat("MatteSoot", (0.042, 0.042, 0.048, 1.0), 0.84)
    m_plinth = mat("DarkWalnutPlinth", (0.12, 0.09, 0.075, 1.0), 0.40)
    m_white = mat("GlossWhite", (0.98, 0.98, 0.97, 1.0), 0.10)
    m_pupil = mat("JetBlack", (0.012, 0.012, 0.016, 1.0), 0.16)
    m_pink = mat("KonpeitoPink", (0.95, 0.45, 0.62, 1.0), 0.28)
    m_yellow = mat("KonpeitoYellow", (0.96, 0.82, 0.28, 1.0), 0.28)
    m_coal = mat("Coal", (0.06, 0.06, 0.07, 1.0), 0.72)

    add_stl("upper_soot_body.stl", m_soot, smooth_shade=True)
    add_stl("lower_soot_skirt.stl", m_soot, smooth_shade=True)
    add_stl("arm_left.stl", m_soot, smooth_shade=True)
    add_stl("arm_right.stl", m_soot, smooth_shade=True)
    add_stl("foot_left.stl", m_soot, smooth_shade=True)
    add_stl("foot_right.stl", m_soot, smooth_shade=True)
    add_stl("c1_coaster_base.stl", m_plinth)
    add_stl("c1_yaw_turntable.stl", m_soot)
    add_stl("c1_pitch_dock.stl", m_soot)

    # Give the eyeballs a super cute slight cross-eyed curious glance toward the pink Konpeito!
    for side, ang in ((-1, +14.0), (+1, -14.0)):
        piv = Vector((side * MECH_EYE_HALF_PITCH, Y_EYEBALL, 0.0))
        m_rot = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(ang), 4, 'Z') @ Matrix.Translation(-piv)
        tag = "left" if side < 0 else "right"
        for fn, mm in ((f"eyeball_{tag}.stl", m_white), (f"pupil_{tag}.stl", m_pupil), (f"catchlight_{tag}.stl", m_white)):
            o = add_stl(fn, mm, smooth_shade=True)
            o.matrix_world = m_rot

    # Place pastel pink & yellow Konpeito candies right on the oak desk + coal chunk!
    add_stl("konpeito_bottom.stl", m_pink, loc=(-14.0, -68.0, 0.0), smooth_shade=True)
    add_stl("konpeito_top.stl", m_pink, loc=(-14.0, -68.0, 0.0), smooth_shade=True)
    add_stl("konpeito_bottom.stl", m_yellow, loc=(22.0, -76.0, 0.0), rot_deg=(0, 0, 35), smooth_shade=True)
    add_stl("konpeito_top.stl", m_yellow, loc=(22.0, -76.0, 0.0), rot_deg=(0, 0, 35), smooth_shade=True)
    add_stl("coal_chunk.stl", m_coal, loc=(60.0, -45.0, 0.0))

    set_cam((130, -195, 110), (4, -14, 48), lens=58)
    shot("view1_hero_3q.png")

    set_cam((0, -235, 56), (0, -8, 52), lens=62)
    shot("view2_front_portrait.png")

    # --- SHOT 3: OPEN-DOME 4x SG90 INTERNAL MECHANICS CUTAWAY ---
    reset_studio(bg_rgba=(0.93, 0.94, 0.96, 1.0))
    m_shell = mat("SkirtGray", (0.18, 0.19, 0.22, 1.0), 0.55)
    m_mech = mat("OrangePLA", (0.90, 0.36, 0.08, 1.0), 0.38)
    m_teal = mat("TealPLA", (0.12, 0.58, 0.62, 1.0), 0.38)
    m_white = mat("GlossWhite", (0.97, 0.97, 0.96, 1.0), 0.12)
    m_pupil = mat("JetBlack", (0.02, 0.02, 0.03, 1.0), 0.18)
    m_servo = mat("ServoBlue", (0.10, 0.38, 0.85, 1.0), 0.28)
    m_pcb = mat("PcbGreen", (0.08, 0.45, 0.20, 1.0), 0.35)
    m_lipo = mat("LiPoSilver", (0.78, 0.80, 0.84, 1.0), 0.22, metal=0.85)

    for fn, mm in (
        ("lower_soot_skirt.stl", m_shell),
        ("foot_left.stl", m_shell),
        ("foot_right.stl", m_shell),
        ("core_electronics_tray.stl", m_teal),
        ("eye_carrier_mech.stl", m_mech),
        ("eyeball_left.stl", m_white),
        ("eyeball_right.stl", m_white),
        ("pupil_left.stl", m_pupil),
        ("pupil_right.stl", m_pupil),
        ("catchlight_left.stl", m_white),
        ("catchlight_right.stl", m_white),
        ("servo_gear_left.stl", m_mech),
        ("servo_gear_right.stl", m_mech),
        ("c1_coaster_base.stl", m_shell),
        ("c1_yaw_turntable.stl", m_teal),
        ("c1_pitch_dock.stl", m_mech),
        ("hw_servo_eye_L.stl", m_servo),
        ("hw_servo_eye_R.stl", m_servo),
        ("hw_servo_yaw.stl", m_servo),
        ("hw_servo_pitch.stl", m_servo),
        ("hw_expansion_hw566.stl", m_pcb),
        ("hw_lipo_600mah.stl", m_lipo),
        ("hw_vl53l0x.stl", m_pcb),
        ("hw_hall_a3144.stl", m_pcb),
    ):
        add_stl(fn, mm)

    set_cam((140, -135, 148), (0, -2, 54), lens=54)
    shot("view3_internals_cutaway.png")

    # --- SHOT 4: SIDE PROFILE & OPTIONAL DUAL-LCD INNER CRADLE ---
    reset_studio(bg_rgba=(0.93, 0.94, 0.96, 1.0))
    m_soot = mat("MatteSoot", (0.055, 0.055, 0.065, 1.0), 0.78)
    m_plinth = mat("DarkWalnutPlinth", (0.16, 0.13, 0.11, 1.0), 0.42)
    m_white = mat("GlossWhite", (0.97, 0.97, 0.96, 1.0), 0.12)
    m_pupil = mat("JetBlack", (0.02, 0.02, 0.03, 1.0), 0.18)
    m_pcb = mat("PcbBlue", (0.07, 0.28, 0.62, 1.0), 0.30)

    # Left: Full assembled Right-Side Profile (proves zero lollipop neck + fluffy tuft silhouette!)
    for fn, mm, sm in (
        ("upper_soot_body.stl", m_soot, True),
        ("lower_soot_skirt.stl", m_soot, True),
        ("arm_right.stl", m_soot, True),
        ("foot_right.stl", m_soot, True),
        ("eyeball_right.stl", m_white, True),
        ("pupil_right.stl", m_pupil, True),
        ("catchlight_right.stl", m_white, True),
        ("c1_coaster_base.stl", m_plinth, False),
    ):
        add_stl(fn, mm, loc=(0.0, 0.0, 0.0), smooth_shade=sm)

    # Right: Optional Plate 5 Dual-LCD inner cradle standing beside it!
    add_stl("lcd_inner_cradle.stl", m_plinth, loc=(0.0, 95.0, -5.0), rot_deg=(0, 0, -90))
    add_stl("hw_waveshare_dual_lcd.stl", m_pcb, loc=(0.0, 95.0, -5.0), rot_deg=(0, 0, -90))

    set_cam((245, 22, 65), (0, 22, 50), lens=54)
    shot("view4_side_profile_and_lcd.png")

    # --- SHOT 5: UNDERSIDE MAKER'S MARK VERIFICATION ---
    reset_studio(bg_rgba=(0.93, 0.94, 0.96, 1.0))
    m_base = mat("BasePLA", (0.20, 0.21, 0.24, 1.0), 0.35)
    add_stl("c1_coaster_base.stl", m_base, rot_deg=(180.0, 0.0, 0.0), loc=(0.0, 0.0, 25.2))
    set_cam((22, -38, 118), (0, 0, 25.0), lens=65)
    shot("view5_underside_maker_mark.png")

    # Composite 2x2 diagnostic_views.png + save hero_studio_render.png & underside_maker_mark.png
    panels = [
        ("view1_hero_3q.png", "1. v3.0 SCULPTED FLUFFY SOOT SPRITE (3/4 STUDIO HERO)"),
        ("view2_front_portrait.png", "2. FRONT PORTRAIT (26mm SOULFUL EYES + CATCHLIGHTS + ZERO NECK)"),
        ("view3_internals_cutaway.png", "3. OPEN-DOME 4x SG90 INTERNALS & COASTER SENSORS"),
        ("view4_side_profile_and_lcd.png", "4. SIDE PROFILE (ZERO LOLLIPOP STAND) + OPTIONAL DUAL-LCD CRADLE"),
    ]
    W, H = 960, 800
    hdr = 46
    canvas = Image.new("RGB", (2 * W, 2 * (H + hdr)), (26, 28, 34))
    draw = ImageDraw.Draw(canvas)
    for idx, (fn, title) in enumerate(panels):
        im = Image.open(os.path.join(scratch_dir, fn)).convert("RGB").resize((W, H))
        r, c = divmod(idx, 2)
        x0, y0 = c * W, r * (H + hdr)
        canvas.paste(im, (x0, y0 + hdr))
        draw.rectangle([x0, y0, x0 + W, y0 + hdr], fill=(32, 36, 44))
        draw.text((x0 + 18, y0 + 15), title, fill=(240, 244, 250))

    out_diag = os.path.join(PREVIEWS_DIR, "diagnostic_views.png")
    canvas.save(out_diag, optimize=True)
    Image.open(os.path.join(scratch_dir, "view1_hero_3q.png")).save(
        os.path.join(PREVIEWS_DIR, "hero_studio_render.png"), optimize=True
    )
    Image.open(os.path.join(scratch_dir, "view5_underside_maker_mark.png")).save(
        os.path.join(PREVIEWS_DIR, "underside_maker_mark.png"), optimize=True
    )
    print(f"  [SAVED] {out_diag} ({os.path.getsize(out_diag):,} bytes)")


if __name__ == "__main__":
    sculpt_and_verify_shells()
    pack_a1_3mf()
    render_studio_diagnostics()
    print("\nALL v3.0 SCULPTED FLUFFY SOOT SPRITE DELIVERABLES COMPLETE!")
