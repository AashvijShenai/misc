#!/usr/bin/env python3
"""Generates `previews/diagnostic_views.png` (4-view orthographic + isometric sheet),
`previews/studio_render.png` (ray-traced hero shot in Active & Resting comparison), and
`previews/exploded_diagram.png` (labeled exploded assembly diagram) directly from the
actual exported printable STLs of `projects/pebbles/shells/golden_snitch/`.
"""

import json
import math
import os
import subprocess
import textwrap
from PIL import Image, ImageDraw, ImageFont


def render_all(proj_dir: str) -> None:
    prev_dir = os.path.join(proj_dir, "previews")
    os.makedirs(prev_dir, exist_ok=True)

    bscript = f"""
import bpy, json, math, os, sys
from mathutils import Euler, Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

PROJ = {repr(proj_dir)}
PREV = {repr(prev_dir)}
sys.path.insert(0, PROJ)
import build_snitch_blender as sb

def set_in(bsdf, k, v):
    if k in bsdf.inputs: bsdf.inputs[k].default_value = v

def make_mat(name, col, rough=0.48, met=0.02, coat=0.05, emit=None, estr=0.0):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes.get("Principled BSDF")
    set_in(b, "Base Color", (*col, 1.0))
    set_in(b, "Roughness", rough)
    set_in(b, "Metallic", met)
    set_in(b, "Coat Weight", coat)
    if emit:
        set_in(b, "Emission Color", (*emit, 1.0))
        set_in(b, "Emission Strength", estr)
    return m

def make_wood(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 5.5, 5.5)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 0.85; wv.inputs["Distortion"].default_value = 4.8
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (0.24, 0.145, 0.088, 1.0)
    mx.inputs[7].default_value = (0.12, 0.068, 0.040, 1.0)
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], mx.inputs[0])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    set_in(b, "Roughness", 0.56)
    return m

def smooth_obj(obj):
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()

def import_stl(fn, mat, smooth=True):
    bpy.ops.wm.stl_import(filepath=os.path.join(PROJ, fn))
    o = bpy.context.selected_objects[0]
    o.data.materials.append(mat)
    if smooth: smooth_obj(o)
    return o

def setup_world(bg=(0.94, 0.93, 0.91), strength=0.65, studio=False):
    w = bpy.data.worlds.new("W"); nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg_n = nt.nodes.new("ShaderNodeBackground")
    if studio:
        tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        rmp = nt.nodes.new("ShaderNodeValToRGB"); el = rmp.color_ramp.elements
        el[0].position, el[0].color = 0.0, (0.12, 0.11, 0.11, 1.0)
        el[1].position, el[1].color = 0.36, (0.36, 0.33, 0.31, 1.0)
        e2 = el.new(0.64); e2.color = (0.20, 0.21, 0.24, 1.0)
        e3 = el.new(0.88); e3.color = (0.60, 0.56, 0.52, 1.0)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], rmp.inputs["Fac"])
        nt.links.new(rmp.outputs["Color"], bg_n.inputs["Color"])
    else:
        bg_n.inputs["Color"].default_value = (*bg, 1.0)
    bg_n.inputs["Strength"].default_value = strength
    nt.links.new(bg_n.outputs["Background"], out.inputs["Surface"])
    return w

def init_scene(rx, ry, samples=48, studio=False, transparent=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8; sc.cycles.glossy_bounces = 4
    sc.render.resolution_x = rx; sc.render.resolution_y = ry
    sc.render.film_transparent = transparent
    if "AgX" in [e.identifier for e in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items]:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast" if studio else "None"
    sc.world = setup_world(studio=studio, strength=1.05 if studio else 0.72)
    return sc

def add_studio_lights(target=(0, 0, 35)):
    for nm, loc, col, en, sz in [
        ("Key",  (-240, -280, 290), (1.0, 0.95, 0.89), 260000.0, 320.0),
        ("Fill", ( 300, -180, 220), (0.85, 0.91, 1.0), 160000.0, 360.0),
        ("Rim",  (  40,  290, 240), (1.0, 0.91, 0.78), 220000.0, 300.0),
        ("Top",  (   0,  -40, 420), (0.98, 0.97, 1.0), 210000.0, 520.0),
    ]:
        ld = bpy.data.lights.new(nm, type="AREA"); ld.color, ld.energy, ld.size = col, en, sz
        lo = bpy.data.objects.new(nm, ld); lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(lo)

def add_assembled_snitch(center, m_gold, m_wing):
    # Rebuild exact assembled Snitch directly from build_snitch_blender constants for zero transform drift
    root = bpy.data.objects.new("SnitchAsm", None); root.location = center
    bpy.context.collection.objects.link(root)
    top_o, bot_o, _ = sb.build_snitch_hemispheres()
    for o in (top_o, bot_o):
        o.data.materials.append(m_gold); o.parent = root; smooth_obj(o)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=sb.STEEL_BALL_R, location=(0, 0, 0))
    ball_o = bpy.context.active_object; smooth_obj(ball_o)
    ball_o.data.materials.append(make_mat("ChromeBall", (0.84, 0.86, 0.90), rough=0.10, met=0.98))
    ball_o.parent = root
    wr = sb.build_swave_wing_right("WR_Asm")
    wl = wr.copy(); wl.data = wr.data.copy()
    bpy.context.collection.objects.link(wl)
    wr.data.materials.append(m_wing); wr.parent = root; wr.matrix_basis = sb.wing_basis_matrix(+1)
    wl.data.materials.append(m_wing); wl.parent = root; wl.matrix_basis = sb.wing_basis_matrix(-1)
    return root

# ==============================================================================
# 1. STUDIO HERO RENDER (Assembled Exact STLs + Glowing Frosted Halo)
# ==============================================================================
sc = init_scene(1440, 1000, samples=72, studio=True)
sc.view_settings.exposure = 0.25
add_studio_lights((0, -4, 34))
bpy.ops.mesh.primitive_plane_add(size=2400, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(make_wood("Desk"))
bpy.ops.mesh.primitive_plane_add(size=2400, location=(0, 440, 320), rotation=(math.radians(84), 0, 0))
bpy.context.active_object.data.materials.append(make_mat("Bg", (0.095, 0.094, 0.105), rough=0.92))

m_dark = make_mat("DarkWalnut", (0.080, 0.064, 0.056), rough=0.54)
m_gold = make_mat("SilkGold",   (0.99, 0.77, 0.24), rough=0.19, met=0.97, coat=0.25)
m_wing = make_mat("ChampGold",  (0.99, 0.82, 0.34), rough=0.18, met=0.97, coat=0.26)
m_glow = make_mat("GlowHalo",   (0.98, 0.94, 1.0), rough=0.35, emit=(1.0, 0.60, 0.22), estr=10.5)

import_stl("base_plinth.stl", m_dark, smooth=False)
dk = import_stl("top_deck.stl", m_dark, smooth=False)
dk.rotation_euler = (math.pi, 0, 0); dk.location = (0, 0, 18.0)
df = import_stl("halo_cup_diffuser.stl", m_glow, smooth=True)
df.rotation_euler = (math.pi, 0, 0); df.location = (0, -1.5, 18.0)

for k in range(8):
    a = 2 * math.pi * k / 8.0
    ld = bpy.data.lights.new(f"L{{k}}", type="POINT"); ld.energy = 1900.0; ld.color = (1.0, 0.60, 0.22); ld.shadow_soft_size = 4.0
    lo = bpy.data.objects.new(f"L{{k}}", ld); lo.location = (13.2*math.cos(a), -1.5 + 13.2*math.sin(a), 20.5)
    bpy.context.collection.objects.link(lo)

add_assembled_snitch(Vector((0, -1.5, sb.ORB_CENTER_ACTIVE_Z)), m_gold, m_wing)

cd = bpy.data.cameras.new("C"); cd.lens = 52.0; cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6
c = bpy.data.objects.new("C", cd); c.location = (-66, -290, 112)
tgt = Vector((0, -4, 34))
cd.dof.focus_distance = (tgt - c.location).length
c.rotation_euler = (tgt - c.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.collection.objects.link(c); sc.camera = c
sc.render.filepath = os.path.join(PREV, "studio_render.png")
bpy.ops.render.render(write_still=True)

# ==============================================================================
# 2. 4-VIEW ORTHOGRAPHIC + ISOMETRIC DIAGNOSTIC SHEET (From exact assembled parts!)
# ==============================================================================
sc_d = init_scene(800, 600, samples=32, studio=False)
add_studio_lights((0, 0, 28))
m_dark2 = make_mat("DW", (0.14, 0.12, 0.11), rough=0.52)
m_gold2 = make_mat("SG", (0.96, 0.74, 0.24), rough=0.22, met=0.92, coat=0.2)
m_diff2 = make_mat("DF", (0.96, 0.94, 0.88), rough=0.38, emit=(1.0, 0.70, 0.32), estr=3.0)
import_stl("base_plinth.stl", m_dark2, smooth=False)
dk2 = import_stl("top_deck.stl", m_dark2, smooth=False)
dk2.rotation_euler = (math.pi, 0, 0); dk2.location = (0, 0, 18.0)
df2 = import_stl("halo_cup_diffuser.stl", m_diff2, smooth=True)
df2.rotation_euler = (math.pi, 0, 0); df2.location = (0, -1.5, 18.0)
add_assembled_snitch(Vector((0, -1.5, sb.ORB_CENTER_ACTIVE_Z)), m_gold2, m_gold2)

oc_d = bpy.data.cameras.new("OC"); oc_d.type = "ORTHO"
oc = bpy.data.objects.new("OC", oc_d); bpy.context.collection.objects.link(oc); sc_d.camera = oc
views = [
    ("_v_iso.png",   (-210, -240, 175), (0, -4, 34), 210.0),
    ("_v_front.png", (0, -300, 42),     (0, 0, 40),  205.0),
    ("_v_side.png",  (300, 0, 42),      (0, 0, 40),  170.0),
    ("_v_top.png",   (0, 0, 320),       (0, 0, 0),   210.0),
]
for fn, loc, t, scale in views:
    oc_d.ortho_scale = scale; oc.location = loc
    if fn == "_v_top.png":
        oc.rotation_euler = (0.0, 0.0, 0.0)
    else:
        oc.rotation_euler = (Vector(t) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc_d.render.filepath = os.path.join(PREV, fn)
    bpy.ops.render.render(write_still=True)

# Also render Base Plinth interior close-up showing flared SS49E leg-splay funnel, 11mm drop-well & 10x17mm cap bay!
sc_i = init_scene(800, 600, samples=36, studio=False)
add_studio_lights((0, 6, 8))
import_stl("base_plinth.stl", make_mat("DWi", (0.20, 0.17, 0.15), rough=0.48), smooth=False)
ic_d = bpy.data.cameras.new("IC"); ic_d.type = "ORTHO"; ic_d.ortho_scale = 112.0
ic = bpy.data.objects.new("IC", ic_d); ic.location = (48, 86, 128)
ic.rotation_euler = (Vector((-2, 4, 5)) - ic.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.collection.objects.link(ic); sc_i.camera = ic
sc_i.render.filepath = os.path.join(PREV, "base_interior_closeup.png")
bpy.ops.render.render(write_still=True)

# ==============================================================================
# 3. EXPLODED ASSEMBLY DIAGRAM (Transparent PNG + exact 2D anchor projection)
# ==============================================================================
sc_e = init_scene(1800, 1360, samples=48, studio=False, transparent=True)
add_studio_lights((0, 0, 62))
m_dw = make_mat("DW3", (0.12, 0.10, 0.09), rough=0.50)
m_sg = make_mat("SG3", (0.98, 0.76, 0.24), rough=0.20, met=0.95, coat=0.2)
m_wh = make_mat("WH3", (0.96, 0.94, 0.89), rough=0.35, emit=(1.0, 0.72, 0.34), estr=2.2)
m_st = make_mat("ST3", (0.82, 0.84, 0.88), rough=0.10, met=0.98)
m_pc = make_mat("PC3", (0.07, 0.09, 0.14), rough=0.35)
m_cp = make_mat("CP3", (0.10, 0.22, 0.44), rough=0.28, met=0.4)

Z_FEET, Z_PL, Z_EL, Z_DF, Z_DK, Z_SB, Z_BALL, Z_ST = -16.0, 0.0, 30.0, 48.0, 76.0, 122.0, 146.0, 170.0

import_stl("base_plinth.stl", m_dw, smooth=False).location = (0, 0, Z_PL)
for bx, by in [(-26,-26),(26,-26),(-26,26),(26,26)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=5.0, depth=2.0, location=(bx, by, Z_FEET))
    bpy.context.active_object.data.materials.append(make_mat("Ft",(0.14,0.14,0.15),rough=0.8))

# Virtual soldered electronics: 8-Bit ring + ESP32-C3 + 470uF cap + SS49E + magnet
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=16.0, depth=1.6, location=(0, -1.5, Z_EL))
rr = bpy.context.active_object
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=9.0, depth=4.0, location=(0, -1.5, Z_EL))
ri = bpy.context.active_object
md = rr.modifiers.new("H","BOOLEAN"); md.operation="DIFFERENCE"; md.object=ri
bpy.context.view_layer.objects.active=rr; bpy.ops.object.modifier_apply(modifier="H"); bpy.data.objects.remove(ri,do_unlink=True)
rr.data.materials.append(m_pc)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 31.4, Z_EL + 2.0)); esp = bpy.context.active_object; esp.scale=(18.0,22.5,3.2); esp.data.materials.append(m_pc)
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=5.0, depth=17.0, location=(-28.0, -1.75, Z_EL + 2.0), rotation=(math.pi/2,0,0)); bpy.context.active_object.data.materials.append(m_cp)

dk_e = import_stl("top_deck.stl", m_dw, smooth=False); dk_e.rotation_euler=(math.pi,0,0); dk_e.location=(0, 0, Z_DK + 18.0)
df_e = import_stl("halo_cup_diffuser.stl", m_wh, smooth=True); df_e.rotation_euler=(math.pi,0,0); df_e.location=(0, -1.5, Z_DF + 18.0)

sb_o = import_stl("snitch_bottom_half.stl", m_sg, smooth=True); sb_o.rotation_euler=(math.pi,0,0); sb_o.location=(0, -1.5, Z_SB)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=sb.STEEL_BALL_R, location=(0, -1.5, Z_BALL))
bl = bpy.context.active_object; smooth_obj(bl); bl.data.materials.append(m_st)
st_o = import_stl("snitch_top_half.stl", m_sg, smooth=True); st_o.location=(0, -1.5, Z_ST)

ec_d = bpy.data.cameras.new("EC"); ec_d.type="ORTHO"; ec_d.ortho_scale=275.0
ec = bpy.data.objects.new("EC", ec_d); ec.location=(-180, -240, 175)
et = Vector((48, 0, 80))
ec.rotation_euler = (et - ec.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.collection.objects.link(ec); sc_e.camera = ec
bpy.context.view_layer.update()

def proj(wx, wy, wz):
    co = world_to_camera_view(sc_e, ec, Vector((wx, wy, wz)))
    return [int(round(co.x * 1800)), int(round((1.0 - co.y) * 1360))]

anc = {{
    "snitch": proj(12, -0.5, Z_ST + 6),
    "ball":   proj(11, -0.5, Z_BALL),
    "deck":   proj(38, -20, Z_DK + 15),
    "diff":   proj(16, -0.5, Z_DF + 16),
    "elec":   proj(18,  20, Z_EL + 2),
    "plinth": proj(38, -20, Z_PL + 6),
}}
with open(os.path.join(PREV, "_anc.json"), "w") as f: json.dump(anc, f)
sc_e.render.filepath = os.path.join(PREV, "_raw_exp.png")
bpy.ops.render.render(write_still=True)
print("BLENDER_PREVIEWS_DONE")
"""
    res = subprocess.run(["blender", "--background", "--python-exit-code", "1", "--python-expr", bscript], capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stdout[-1500:]); print(res.stderr[-1500:])
        raise RuntimeError("Blender preview script failed")

    def lf(sz):
        for p in ("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if os.path.exists(p): return ImageFont.truetype(p, sz)
        return ImageFont.load_default()
    def lr(sz):
        for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"):
            if os.path.exists(p): return ImageFont.truetype(p, sz)
        return ImageFont.load_default()

    # Compose 4-view diagnostic sheet + underside inset strip
    pad, cap = 16, 34
    sheet = Image.new("RGB", (2*800 + 3*pad, 64 + 2*(600+cap) + 3*pad), (242, 240, 236))
    dr = ImageDraw.Draw(sheet)
    dr.text((pad, 16), "Golden Snitch Pebble — 4-View Diagnostic Sheet (94.2 × 94.2 × 18 mm Octagon + 165 mm Span)", font=lf(24), fill=(26, 28, 30))
    panels = [("_v_iso.png", "Isometric"), ("_v_front.png", "Front Orthographic"), ("_v_side.png", "Right Side Orthographic"), ("_v_top.png", "Top Orthographic")]
    for i, (fn, lbl) in enumerate(panels):
        r, c = divmod(i, 2)
        x = pad + c*(800+pad); y = 64 + pad + r*(600+cap+pad)
        sheet.paste(Image.open(os.path.join(prev_dir, fn)).convert("RGB"), (x, y))
        dr.rectangle([x, y+600, x+800, y+600+cap], fill=(34, 36, 40))
        dr.text((x+12, y+607), lbl, font=lf(16), fill=(242, 240, 236))
    # Paste crisp small base-interior inset in bottom-left (keeps both swept-back wingtips unobstructed)
    bot_im = Image.open(os.path.join(prev_dir, "base_interior_closeup.png")).convert("RGB").resize((220, 165), Image.Resampling.LANCZOS)
    bx, by = pad + 800 + pad + 14, 64 + pad + 600 + cap + pad + 600 - 165 - 14
    sheet.paste(bot_im, (bx, by))
    dr.rectangle([bx, by, bx+220, by+165], outline=(40, 42, 46), width=2)
    dr.text((bx+6, by+144), "Interior Wire Trench & Cap", font=lf(12), fill=(24, 24, 24))
    sheet.save(os.path.join(prev_dir, "diagnostic_views.png"))

    # Compose labeled exploded diagram
    with open(os.path.join(prev_dir, "_anc.json")) as f: anc = json.load(f)
    raw = Image.open(os.path.join(prev_dir, "_raw_exp.png")).convert("RGBA")
    bg = Image.new("RGBA", raw.size, (245, 244, 240, 255)); bg.paste(raw, (0, 0), raw)
    exp = bg.convert("RGB"); ed = ImageDraw.Draw(exp)
    ed.text((44, 30), "Golden Snitch Pebble — Exploded Assembly (Soldered-Only Edition)", font=lf(32), fill=(24, 26, 28))
    ed.text((44, 72), "94.2 × 94.2 × 18.0 mm Slim Octagon  |  0.000000 mm³ Collision  |  +244.8 mV Hall Swing  |  Option A Spine-Down Wings", font=lr(18), fill=(80, 86, 92))
    callouts = [
        (anc["snitch"], 150, "1. Fluted Golden Snitch Top Half + Option A Wings", "Silk Gold PLA (0.12 mm, 60 mm/s, 100% solid). Flat-faced 3.4×2.4 mm keyed sockets + 25-flute smooth spine-down wings."),
        (anc["ball"],   335, "2. Solid 7/8\" (Ø 22.225 mm) Steel Core + Align Ring", "45 g ball fully enclosed inside closed 0.48 mm (4-layer) gold bottom for +244.8 mV Hall detection (4.1× gate)."),
        (anc["deck"],   520, "3. Slim Clean Octagon Top Deck (top_deck.stl)", "Prints Top-Face-Down on Textured PEI (0 supports). Front-center 26×0.5 mm Maker's Mark, rear dimple & 11.4 mm wire notch."),
        (anc["diff"],   705, "4. Retained 1-Piece Frosted Halo+Cup Diffuser", "Natural White PLA (0.40 mm halo + self-centering snug cradle, 0.40 mm lead-in chamfer, 0.10 mm pole relief)."),
        (anc["elec"],   890, "5. Direct-Soldered Electronics (Zero Breadboard)", "8-Bit WS2812B ring + SS49E + Ø6×3 magnet, rear ESP32-C3 SuperMini, left 470 µF 25V (Ø10×17 mm) cap, right 330 Ω."),
        (anc["plinth"], 1075,"6. Base Plinth + Flared Wire Trench (base_plinth.stl)", "Flared 8.5→10.5→11 mm trench (13.4 mm ceiling clearance; 10.6 mm under rear dimple) for 6 wires + splayed SS49E legs."),
    ]
    box_x, box_w, box_h = 1010, 740, 108
    for (tx, ty), by, title, sub in callouts:
        ay = by + 34
        ed.line([(tx, ty), (box_x - 32, ay), (box_x, ay)], fill=(255, 255, 255), width=6)
        ed.line([(tx, ty), (box_x - 32, ay), (box_x, ay)], fill=(52, 58, 66), width=3)
        ed.ellipse([tx-7, ty-7, tx+7, ty+7], fill=(214, 152, 42), outline=(255,255,255), width=2)
        ed.rounded_rectangle([box_x, by, box_x+box_w, by+box_h], radius=10, fill=(255,255,255), outline=(202,202,196), width=2)
        ed.text((box_x+16, by+12), title, font=lf(19), fill=(22,24,28))
        for li, line in enumerate(textwrap.wrap(sub, width=74)[:3]):
            ed.text((box_x+16, by+44 + li*21), line, font=lr(15), fill=(76,82,88))
    exp.save(os.path.join(prev_dir, "exploded_diagram.png"))

    for tmp in ("_v_iso.png","_v_front.png","_v_side.png","_v_top.png","_raw_exp.png","_anc.json"):
        p = os.path.join(prev_dir, tmp)
        if os.path.exists(p): os.remove(p)
    print("ALL_PREVIEWS_SAVED")


if __name__ == "__main__":
    render_all(os.path.dirname(os.path.abspath(__file__)))
