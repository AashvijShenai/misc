#!/usr/bin/env python3
"""Parametric 5.0 x 2.5 mm side-lying relief fish generator (Blender Python).

Builds a clean, print-optimized miniature side-lying relief fish for Bambu Lab A1
(0.40 mm nozzle + Arachne, 0.08 mm Extra Fine layers, Supports = OFF):
  - Overall envelope: 5.00 mm (L) x 2.50 mm (W) x 1.50 mm (Z)
  - Planar Z = 0.00 mm bed-adhesion back covering the entire silhouette
  - Plump domed body tapering cleanly to a reinforced >= 0.88 mm tail peduncle
  - Flared forked caudal tail fin (rounded lobes >= 0.68 mm wide)
  - Swept dorsal fin (+Y) and ventral/pelvic fin (-Y) defining exact 2.50 mm span
  - Subtle sculpted side pectoral fin relief nestled into the upper flank

Run headlessly:
    blender -b -P build_mini_fish.py
"""

import math
import os
import sys

import bmesh
import bpy
import mathutils

# ==============================================================================
# 1. PARAMETRIC DIMENSIONS (all units in millimeters)
# ==============================================================================
TARGET_LENGTH_MM = 5.00       # X: tail tips (0.00) -> snout tip (5.00)
TARGET_WIDTH_MM = 2.50        # Y: ventral fin (-1.25) -> dorsal crest (+1.25)
TARGET_HEIGHT_MM = 1.50       # Z: flat bed back (0.00) -> body flank apex (1.50)

NOZZLE_DIA_MM = 0.40
LINE_WIDTH_MM = 0.42
SKIRT_HEIGHT_MM = 0.28        # Crisp vertical edge rim before top dome curves in

# Body dimensions (X = 1.12 .. 5.00 mm, shifted slightly to Y = -0.14 for asymmetric side profile)
BODY_Y_OFFSET = -0.14         # Shifts body slightly down so dorsal fin is prominently taller than ventral fin
BODY_X_START = 1.12           # Extends smoothly into tail fin (zero abrupt rear step!)
BODY_X_NECK = 1.52            # Tail peduncle narrowest station
BODY_X_PEAK = 3.44            # Station of maximum body depth and Z dome
BODY_X_END = 5.00             # Rounded nose extremity
BODY_HALF_Y_NECK = 0.44       # Tail peduncle width = 0.88 mm (> 2 line widths)
BODY_HALF_Y_PEAK = 0.88       # Body belly-to-back depth = 1.76 mm (Y = -1.02 .. +0.74)
BODY_Z_START = 0.68           # Blends seamlessly inside tail fin height (0.74 mm)
BODY_Z_PEAK = 1.50            # Peak flank height

# Fin relief heights (sculpted lower than plump body, with generous pillowed dome bevel)
TAIL_FIN_Z = 0.76
DORSAL_FIN_Z = 0.78
VENTRAL_FIN_Z = 0.72
PECTORAL_PEAK_Z = 1.42        # Subtle swept pectoral fin on lower-front flank

# Plate layout for 3 copies (spaced apart so each tiny layer cools between hops)
COPY_COUNT = 3
TRIO_SPACING_MM = 18.0        # Center-to-center spacing in model.3mf (13 mm gap)
PREVIEW_TRIO_SPACING_MM = 3.8 # Tight showcase spacing for studio trio render

BASE_EMBED_Z = -0.12          # Temporary Z extension below 0 for clean non-coplanar union


# ==============================================================================
# 2. GEOMETRY HELPERS
# ==============================================================================
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def eval_cubic_bezier(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(n):
        t = i / float(n - 1)
        mt = 1.0 - t
        x = (mt**3) * p0[0] + 3 * (mt**2) * t * p1[0] + 3 * mt * (t**2) * p2[0] + (t**3) * p3[0]
        y = (mt**3) * p0[1] + 3 * (mt**2) * t * p1[1] + 3 * mt * (t**2) * p2[1] + (t**3) * p3[1]
        pts.append((x, y))
    return pts


def ensure_ccw(pts):
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += (x1 * y2 - x2 * y1)
    return list(reversed(pts)) if area < 0.0 else list(pts)


def dedupe_loop(pts, tol=1e-4):
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= tol:
        out.pop()
    return out


def make_beveled_fin(name, outline_xy, top_z, bevel_w=0.22, bevel_segs=5):
    """Creates a watertight domed/beveled fin solid from a closed 2D outline."""
    pts = ensure_ccw(dedupe_loop(outline_xy))
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    bot_verts = [bm.verts.new((x, y, BASE_EMBED_Z)) for (x, y) in pts]
    top_verts = [bm.verts.new((x, y, top_z)) for (x, y) in pts]
    n = len(pts)

    bm.faces.new(list(reversed(bot_verts)))
    top_face = bm.faces.new(top_verts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Smoothly round the top perimeter edge into a sculpted relief dome
    top_edges = list(top_face.edges)
    bmesh.ops.bevel(
        bm,
        geom=top_edges,
        offset=bevel_w,
        offset_type='OFFSET',
        segments=bevel_segs,
        profile=0.52,
        affect='EDGES',
        clamp_overlap=True,
    )
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    bm.to_mesh(mesh)
    bm.free()
    return obj


def make_fish_body(name="FishBody"):
    """Creates a smooth organic lofted relief fish body from tail peduncle to rounded nose."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    # Build longitudinal stations: dense smooth sampling on both tail taper and nose cap
    n_tail = 26
    n_nose = 24
    stations = []  # (x, half_y, z_top, z_skirt)

    # 1. Rear tail-blend -> Peak belly/back (cosine-eased C1 smooth transition, zero rear cliff!)
    for i in range(n_tail):
        t = i / float(n_tail)
        x = BODY_X_START + (BODY_X_PEAK - BODY_X_START) * t
        ease = 0.5 - 0.5 * math.cos(math.pi * t)
        hy = BODY_HALF_Y_NECK + (BODY_HALF_Y_PEAK - BODY_HALF_Y_NECK) * ease
        zt = BODY_Z_START + (BODY_Z_PEAK - BODY_Z_START) * (ease ** 0.78)
        stations.append((x, hy, zt, SKIRT_HEIGHT_MM))

    # 2. Peak -> Rounded elliptical snout (angle theta in [0, pi/2))
    nose_len = BODY_X_END - BODY_X_PEAK
    for j in range(n_nose):
        theta = (math.pi * 0.5) * (j / float(n_nose))
        s_th = math.sin(theta)
        c_th = math.cos(theta)
        x = BODY_X_PEAK + nose_len * s_th
        hy = max(0.03, BODY_HALF_Y_PEAK * c_th)
        zt = SKIRT_HEIGHT_MM + (BODY_Z_PEAK - SKIRT_HEIGHT_MM) * (max(0.0, c_th) ** 0.65)
        stations.append((x, hy, zt, SKIRT_HEIGHT_MM))

    # Final tiny nose-cap ring right at BODY_X_END
    stations.append((BODY_X_END, 0.015, SKIRT_HEIGHT_MM + 0.02, SKIRT_HEIGHT_MM))

    # Cross-section template: flat bottom (BASE_EMBED_Z), crisp side skirts, smooth dome
    n_dome = 24  # points along dome from +hy to -hy
    bm = bmesh.new()
    rings = []

    for (x, hy, zt, zs) in stations:
        ring = []
        # Bottom-right -> Skirt-right -> Dome (+hy .. -hy) -> Skirt-left -> Bottom-left
        ring.append(bm.verts.new((x, BODY_Y_OFFSET + hy, BASE_EMBED_Z)))
        for k in range(n_dome + 1):
            ang = math.pi * (k / float(n_dome))  # 0 (+hy) -> pi (-hy)
            v = math.cos(ang)                    # +1 -> -1
            y = BODY_Y_OFFSET + hy * v
            # Super-elliptical pillowed cross-section (vertical side -> smooth dome)
            dome_s = math.sin(ang)
            z = zs + (zt - zs) * (dome_s ** 0.85)
            ring.append(bm.verts.new((x, y, z)))
        ring.append(bm.verts.new((x, BODY_Y_OFFSET - hy, BASE_EMBED_Z)))
        rings.append(ring)

    ring_len = len(rings[0])
    # Stitch side quads between consecutive stations
    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for k in range(ring_len):
            kn = (k + 1) % ring_len
            bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])

    # Cap rear peduncle end and nose tip end cleanly
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    bm.to_mesh(mesh)
    bm.free()
    return obj


def make_tail_lobe(name, sign=+1.0):
    """Creates one smooth rounded lobe of the forked caudal tail fin centered on BODY_Y_OFFSET."""
    yc = BODY_Y_OFFSET
    p_root_outer = (1.68, yc + sign * 0.42)
    p_mid_outer = (0.74, yc + sign * 0.82)
    p_tip_outer = (0.05, yc + sign * 0.90)
    p_tip_apex = (0.00, yc + sign * 0.68)
    p_tip_inner = (0.14, yc + sign * 0.42)
    p_notch = (0.60, yc + sign * 0.02)
    p_root_inner = (1.68, yc - sign * 0.14)

    pts = []
    pts.extend(eval_cubic_bezier(p_root_outer, (1.32, yc + sign * 0.60), (1.00, yc + sign * 0.74), p_mid_outer, 12))
    pts.extend(eval_cubic_bezier(p_mid_outer, (0.44, yc + sign * 0.94), (0.17, yc + sign * 0.98), p_tip_outer, 12)[1:])
    pts.extend(eval_cubic_bezier(p_tip_outer, (-0.01, yc + sign * 0.84), (-0.01, yc + sign * 0.76), p_tip_apex, 10)[1:])
    pts.extend(eval_cubic_bezier(p_tip_apex, (0.01, yc + sign * 0.56), (0.06, yc + sign * 0.48), p_tip_inner, 10)[1:])
    pts.extend(eval_cubic_bezier(p_tip_inner, (0.28, yc + sign * 0.28), (0.46, yc + sign * 0.14), p_notch, 10)[1:])
    pts.extend(eval_cubic_bezier(p_notch, (0.90, yc - sign * 0.04), (1.28, yc - sign * 0.10), p_root_inner, 8)[1:])
    pts.append(p_root_outer)

    return make_beveled_fin(name, pts, top_z=TAIL_FIN_Z, bevel_w=0.28, bevel_segs=7)


def make_dorsal_fin(name="DorsalFin"):
    """Creates a long, graceful swept dorsal fin along the upper back peaking at Y = +1.25 mm."""
    p_front_in = (3.88, 0.30)
    p_front_emerge = (3.80, 0.68)
    p_crest = (2.78, 1.25)
    p_rear_tip = (2.08, 1.06)
    p_rear_in = (1.88, 0.28)

    pts = []
    pts.extend(eval_cubic_bezier(p_front_in, (3.86, 0.46), (3.84, 0.58), p_front_emerge, 8))
    pts.extend(eval_cubic_bezier(p_front_emerge, (3.48, 1.06), (3.12, 1.26), p_crest, 18)[1:])
    pts.extend(eval_cubic_bezier(p_crest, (2.46, 1.25), (2.22, 1.18), p_rear_tip, 12)[1:])
    pts.extend(eval_cubic_bezier(p_rear_tip, (1.96, 0.90), (1.92, 0.60), p_rear_in, 10)[1:])
    pts.append(p_front_in)

    return make_beveled_fin(name, pts, top_z=DORSAL_FIN_Z, bevel_w=0.30, bevel_segs=7)


def make_ventral_fin(name="VentralFin"):
    """Creates a sleeker, smaller ventral/pelvic fin on the lower belly peaking at Y = -1.25 mm."""
    p_front_in = (3.12, -0.60)
    p_front_emerge = (3.04, -0.92)
    p_crest = (2.38, -1.25)
    p_rear_tip = (2.06, -1.10)
    p_rear_in = (1.98, -0.50)

    pts = []
    pts.extend(eval_cubic_bezier(p_front_in, (3.10, -0.74), (3.08, -0.84), p_front_emerge, 8))
    pts.extend(eval_cubic_bezier(p_front_emerge, (2.86, -1.12), (2.60, -1.26), p_crest, 16)[1:])
    pts.extend(eval_cubic_bezier(p_crest, (2.22, -1.25), (2.12, -1.18), p_rear_tip, 12)[1:])
    pts.extend(eval_cubic_bezier(p_rear_tip, (2.00, -0.96), (1.98, -0.72), p_rear_in, 10)[1:])
    pts.append(p_front_in)

    return make_beveled_fin(name, pts, top_z=VENTRAL_FIN_Z, bevel_w=0.26, bevel_segs=7)


def make_pectoral_fin_relief(name="PectoralFin"):
    """Creates a sleek swept side pectoral fin positioned naturally on the lower-front flank."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1.0, location=(0, 0, 0))
    fin = bpy.context.active_object
    fin.name = name

    # Teardrop fin: narrower leading attachment (+X), wider rounded trailing edge (-X)
    for v in fin.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        taper = 0.72 + 0.36 * (0.5 - 0.5 * x)
        nx = x * 0.48
        ny = y * 0.24 * taper
        nz = z * 0.22
        v.co = mathutils.Vector((nx, ny, nz))
    fin.data.update()

    # Swept slightly backward and downward on lower-front flank (clearly a fin, never looks like an eye)
    fin.rotation_euler = (math.radians(24.0), math.radians(-12.0), math.radians(26.0))
    fin.location = (3.24, -0.56, 1.08)
    bpy.context.view_layer.objects.active = fin
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return fin


def boolean_union_exact(target, tool):
    bpy.ops.object.select_all(action='DESELECT')
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new(name="BoolUnion", type='BOOLEAN')
    mod.operation = 'UNION'
    mod.solver = 'EXACT'
    mod.object = tool
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def clip_flat_bottom_z0(target):
    """Slices off temporary Z < 0 geometry via EXACT Boolean for a dead-flat Z = 0 base."""
    bpy.ops.mesh.primitive_cube_add(size=20.0, location=(2.5, 0.0, 10.0))
    clip_box = bpy.context.active_object
    clip_box.name = "ZClipBox"

    bpy.ops.object.select_all(action='DESELECT')
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new(name="ClipZ0", type='BOOLEAN')
    mod.operation = 'INTERSECT'
    mod.solver = 'EXACT'
    mod.object = clip_box
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(clip_box, do_unlink=True)


def normalize_exact_envelope(obj, target_x, target_y, target_z):
    """Translates and micro-normalizes bounding box to hit exact target dimensions with Z_min = 0."""
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)

    cur_x = max_x - min_x
    cur_y = max_y - min_y
    cur_z = max_z - min_z

    sx = target_x / cur_x
    sy = target_y / cur_y
    sz = target_z / cur_z
    cy = 0.5 * (min_y + max_y)

    for v in obj.data.vertices:
        v.co.x = (v.co.x - min_x) * sx
        v.co.y = (v.co.y - cy) * sy
        v.co.z = max(0.0, (v.co.z - min_z) * sz)
        if v.co.z < 1e-4:
            v.co.z = 0.0
    obj.data.update()


def audit_and_clean_mesh(obj):
    """Cleans degenerates, fixes normals, and asserts 100% 2-manifold watertightness."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    non_manifold_edges = [e for e in bm.edges if not e.is_manifold]
    non_manifold_verts = [v for v in bm.verts if not v.is_manifold]
    vol = bm.calc_volume(signed=True)

    # Compute Z=0 print-bed adhesion contact area
    bed_area = 0.0
    for f in bm.faces:
        if all(abs(v.co.z) < 1e-3 for v in f.verts):
            bed_area += f.calc_area()

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)

    assert len(non_manifold_edges) == 0, f"Non-manifold edges: {len(non_manifold_edges)}"
    assert len(non_manifold_verts) == 0, f"Non-manifold verts: {len(non_manifold_verts)}"
    assert vol > 0.0, f"Invalid/inverted volume: {vol}"
    assert abs(min(zs)) < 1e-4, f"Base not seated on Z=0: z_min={min(zs)}"
    assert abs(dx - TARGET_LENGTH_MM) < 1e-3, f"Length mismatch: {dx:.4f}"
    assert abs(dy - TARGET_WIDTH_MM) < 1e-3, f"Width mismatch: {dy:.4f}"
    assert abs(dz - TARGET_HEIGHT_MM) < 1e-3, f"Height mismatch: {dz:.4f}"

    print("=" * 64)
    print("  MINI FISH (5.0 x 2.5 x 1.5 mm) — WATER-TIGHTNESS & GEOMETRY AUDIT")
    print("=" * 64)
    print(f"  Envelope (X x Y x Z):    {dx:.3f} x {dy:.3f} x {dz:.3f} mm")
    print(f"  Triangles / Vertices:    {len(obj.data.polygons)} tris / {len(obj.data.vertices)} verts")
    print(f"  Volume (single fish):    {vol:.3f} mm³ (3x = {3*vol:.3f} mm³)")
    print(f"  Z=0 PEI Contact Area:    {bed_area:.3f} mm² (Supports = OFF)")
    print(f"  Non-Manifold Edges:      0 (100% WATERTIGHT PASS)")
    print("=" * 64)
    return {"dx": dx, "dy": dy, "dz": dz, "vol": vol, "bed_area": bed_area}


# ==============================================================================
# 3. HIGH-RES STUDIO RENDERER (CLOSE-UP TRIO + MILLIMETER REFERENCE GRID)
# ==============================================================================
def render_studio_trio(fish_obj, output_png):
    """Renders a crisp close-up studio hero shot of 3 fish on a 1 mm calibrated grid."""
    os.makedirs(os.path.dirname(os.path.abspath(output_png)), exist_ok=True)

    # Create 2 additional copies arranged nicely as a small school of 3 fish
    # (Clean showcase spacing inside the 1 mm / 5 mm calibrated grid; model.3mf uses 18 mm bed spacing)
    fish_objs = [fish_obj]
    fish_obj.location = (-2.6, 0.1, 0.0)
    fish_obj.rotation_euler = (0.0, 0.0, math.radians(5.0))

    placements = [
        ((-1.4, 3.8, 0.0), math.radians(-8.0)),
        ((-3.8, -3.5, 0.0), math.radians(12.0)),
    ]
    for idx, (loc, rot_z) in enumerate(placements, start=2):
        dup = fish_obj.copy()
        dup.data = fish_obj.data.copy()
        dup.name = f"MiniFish_{idx}"
        dup.location = loc
        dup.rotation_euler = (0.0, 0.0, rot_z)
        bpy.context.collection.objects.link(dup)
        fish_objs.append(dup)

    # Subtle satin coral-terracotta PLA material for fish (high contrast on pale stone grid)
    fish_mat = bpy.data.materials.new(name="CoralFishPLA")
    fish_mat.use_nodes = True
    bsdf = fish_mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.92, 0.31, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.32
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.58
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.12

    for fobj in fish_objs:
        fobj.data.materials.clear()
        fobj.data.materials.append(fish_mat)
        for poly in fobj.data.polygons:
            poly.use_smooth = True

    # Build a clean light studio baseplane with subtle 1 mm & 5 mm reference grid lines
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0.0, 0.0, -0.005))
    plane = bpy.context.active_object
    plane.name = "StudioFloor"
    floor_mat = bpy.data.materials.new("CalibratedMat")
    floor_mat.use_nodes = True
    nodes = floor_mat.node_tree.nodes
    links = floor_mat.node_tree.links
    f_bsdf = nodes.get("Principled BSDF")
    f_bsdf.inputs["Roughness"].default_value = 0.85

    # Procedural 1 mm grid shader (World Position -> Fract -> Thin crisp lines)
    geom = nodes.new("ShaderNodeNewGeometry")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Position"], sep.inputs["Vector"])

    def add_grid_axis(coord_socket, spacing, half_thick):
        div = nodes.new("ShaderNodeMath")
        div.operation = 'DIVIDE'
        div.inputs[1].default_value = spacing
        links.new(coord_socket, div.inputs[0])

        frac = nodes.new("ShaderNodeMath")
        frac.operation = 'FRACT'
        links.new(div.outputs["Value"], frac.inputs[0])

        sub = nodes.new("ShaderNodeMath")
        sub.operation = 'SUBTRACT'
        sub.inputs[1].default_value = 0.5
        links.new(frac.outputs["Value"], sub.inputs[0])

        absv = nodes.new("ShaderNodeMath")
        absv.operation = 'ABSOLUTE'
        links.new(sub.outputs["Value"], absv.inputs[0])

        gt = nodes.new("ShaderNodeMath")
        gt.operation = 'GREATER_THAN'
        gt.inputs[1].default_value = 0.5 - (half_thick / spacing)
        links.new(absv.outputs["Value"], gt.inputs[0])
        return gt.outputs["Value"]

    gx1 = add_grid_axis(sep.outputs["X"], 1.0, 0.028)
    gy1 = add_grid_axis(sep.outputs["Y"], 1.0, 0.028)
    m1 = nodes.new("ShaderNodeMath")
    m1.operation = 'MAXIMUM'
    links.new(gx1, m1.inputs[0])
    links.new(gy1, m1.inputs[1])

    gx5 = add_grid_axis(sep.outputs["X"], 5.0, 0.055)
    gy5 = add_grid_axis(sep.outputs["Y"], 5.0, 0.055)
    m5 = nodes.new("ShaderNodeMath")
    m5.operation = 'MAXIMUM'
    links.new(gx5, m5.inputs[0])
    links.new(gy5, m5.inputs[1])

    mix1 = nodes.new("ShaderNodeMix")
    mix1.data_type = 'RGBA'
    mix1.inputs["A"].default_value = (0.94, 0.945, 0.955, 1.0)
    mix1.inputs["B"].default_value = (0.82, 0.84, 0.87, 1.0)
    links.new(m1.outputs["Value"], mix1.inputs["Factor"])

    mix5 = nodes.new("ShaderNodeMix")
    mix5.data_type = 'RGBA'
    mix5.inputs["B"].default_value = (0.64, 0.68, 0.74, 1.0)
    links.new(mix1.outputs["Result"], mix5.inputs["A"])
    links.new(m5.outputs["Value"], mix5.inputs["Factor"])
    links.new(mix5.outputs["Result"], f_bsdf.inputs["Base Color"])
    plane.data.materials.append(floor_mat)

    # Studio 3-point Area Lighting + Soft World Background
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.95, 0.96, 0.98, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    def add_area_light(name, loc, rot_deg, energy, size, color=(1.0, 1.0, 1.0)):
        ldata = bpy.data.lights.new(name=name, type='AREA')
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        bpy.context.collection.objects.link(lobj)

    add_area_light("KeyLight", (12.0, -14.0, 16.0), (42.0, 12.0, 38.0), energy=1400.0, size=14.0, color=(1.0, 0.98, 0.95))
    add_area_light("FillLight", (-15.0, -8.0, 10.0), (54.0, -10.0, -58.0), energy=520.0, size=18.0, color=(0.90, 0.95, 1.0))
    add_area_light("RimLight", (-4.0, 16.0, 12.0), (-50.0, 0.0, 170.0), energy=750.0, size=12.0, color=(1.0, 0.96, 0.92))

    # Macro perspective camera focused cleanly on all 3 fish with generous margin
    target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(target)
    target.location = (-0.2, 0.15, 0.45)

    cam_data = bpy.data.cameras.new("MacroCam")
    cam_data.lens = 82.0
    cam_obj = bpy.data.objects.new("MacroCam", object_data=cam_data)
    cam_obj.location = (6.2, -21.5, 19.5)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    track = cam_obj.constraints.new(type='TRACK_TO')
    track.target = target
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 850
    scene.view_settings.view_transform = 'AgX'
    scene.render.filepath = output_png
    bpy.ops.render.render(write_still=True)
    print(f"[Renderer] Studio trio render saved: {output_png}")


# ==============================================================================
# 4. MAIN BUILD PIPELINE
# ==============================================================================
def build_all():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    previews_dir = os.path.join(out_dir, "previews")
    os.makedirs(previews_dir, exist_ok=True)

    reset_scene()

    # Build smooth relief sub-components
    body = make_fish_body("FishBody")
    tail_upper = make_tail_lobe("TailUpper", sign=+1.0)
    tail_lower = make_tail_lobe("TailLower", sign=-1.0)
    dorsal = make_dorsal_fin("DorsalFin")
    ventral = make_ventral_fin("VentralFin")
    pectoral = make_pectoral_fin_relief("PectoralFin")

    # Fuse all components with Blender EXACT Boolean solver
    for part in (tail_upper, tail_lower, dorsal, ventral, pectoral):
        boolean_union_exact(body, part)

    # Clip cleanly at Z = 0.0000 mm for dead-flat PEI bed adhesion
    clip_flat_bottom_z0(body)

    # Normalize to exact 5.000 x 2.500 x 1.500 mm envelope
    normalize_exact_envelope(body, TARGET_LENGTH_MM, TARGET_WIDTH_MM, TARGET_HEIGHT_MM)
    body.name = "MiniFish_5x2.5mm"

    # Watertightness & geometry verification
    audit_and_clean_mesh(body)

    # Export single-fish STL (intermediate for 3MF packaging & 4-view diagnostic render)
    single_stl = os.path.join(out_dir, "mini_fish_single.stl")
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.wm.stl_export(filepath=single_stl, export_selected_objects=True)
    print(f"Exported single fish STL: {single_stl}")

    # Render close-up studio trio with 1 mm / 5 mm calibrated reference grid
    studio_png = os.path.join(previews_dir, "studio_trio.png")
    render_studio_trio(body, studio_png)


if __name__ == "__main__":
    build_all()
