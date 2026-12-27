#!/usr/bin/env python3
"""Generates a high-resolution, labeled 3D Exploded Assembly Diagram (`previews/exploded_diagram.png`)
and Physically Ray-Traced Subsurface Studio Render (`previews/studio_render.png`) for `projects/marble_tray/`
(Iteration 4.0 — Solo Pebble 8-Bit Edition).
"""

import json
import os
import subprocess
import textwrap
from PIL import Image, ImageDraw, ImageFont


def render_blender_scenes(proj_dir):
    exploded_raw = os.path.join(proj_dir, "previews", "_raw_exploded.png")
    anchors_json = os.path.join(proj_dir, "previews", "_anchors.json")
    studio_out = os.path.join(proj_dir, "previews", "studio_render.png")

    bscript = f"""
import bpy, json, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

PROJ = {repr(proj_dir)}

def make_mat(name, rgba, rough=0.44, metallic=0.0, emission_rgba=None, emission_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if emission_rgba and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission_rgba
        bsdf.inputs["Emission Strength"].default_value = emission_str
    return m

def make_pei_stone_mat(name, trans=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    out_node = nt.nodes.get("Material Output")
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.84, 0.80, 0.73, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.56

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 420.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if trans:
        transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
        transl.inputs["Color"].default_value = (0.98, 0.94, 0.88, 1.0)
        nt.links.new(bump.outputs["Normal"], transl.inputs["Normal"])
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = 0.56
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(transl.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
    return m

def smooth_cad_obj(obj, deg=34.0):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if hasattr(bpy.ops.object, "shade_smooth_by_angle"):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))
    else:
        bpy.ops.object.shade_smooth()
    obj.select_set(False)

def make_palette(trans_stone=False):
    return {{
        "ivory":    make_pei_stone_mat("BoneIvoryPEI", trans=trans_stone),
        "sleeve":   make_mat("Breadboard",    (0.88, 0.86, 0.82, 1.0), rough=0.42),
        "walnut":   make_mat("DarkWalnut",    (0.10, 0.07, 0.05, 1.0), rough=0.46),
        "hematite": make_mat("SatinHematite", (0.28, 0.30, 0.34, 1.0), rough=0.18, metallic=0.94),
        "steel":    make_mat("ChromeSteel",   (0.82, 0.84, 0.87, 1.0), rough=0.10, metallic=0.97),
        "pcb_blk":  make_mat("BlackPCB",      (0.05, 0.06, 0.07, 1.0), rough=0.35),
        "pcb_c3":   make_mat("SuperMiniPCB",  (0.08, 0.10, 0.14, 1.0), rough=0.36),
        "led_cor":  make_mat("WS2812Coral",   (1.0, 0.55, 0.20, 1.0), rough=0.20, emission_rgba=(1.0, 0.38, 0.06, 1.0), emission_str=18.0),
        "led_tea":  make_mat("WS2812Teal",    (0.30, 0.96, 0.92, 1.0), rough=0.20, emission_rgba=(0.04, 0.85, 0.78, 1.0), emission_str=18.0),
        "sensor":   make_mat("HallSensor",    (0.08, 0.08, 0.09, 1.0), rough=0.38),
        "magnet":   make_mat("NeoMagnet",     (0.74, 0.77, 0.80, 1.0), rough=0.16, metallic=0.94),
        "bumpon":   make_mat("SiliconeFoot",  (0.12, 0.12, 0.13, 1.0), rough=0.78),
        "guide":    make_mat("GuideDash",     (0.38, 0.41, 0.46, 1.0), rough=0.60),
    }}

def setup_scene(bg_color=(0.94, 0.93, 0.91, 1.0), bg_strength=0.60, key_e=1.55, samples=96):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 12
    scene.cycles.transmission_bounces = 10
    scene.view_settings.view_transform = "AgX" if "AgX" in [e.identifier for e in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = bg_color
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = bg_strength

    for name, loc, rot, energy in [
        ("Key",  (-155, -175, 220), (math.radians(52), 0, math.radians(-32)), key_e),
        ("Fill", ( 165, -145, 135), (math.radians(64), 0, math.radians( 36)), 0.68),
        ("Rim",  (  15,  180, 185), (math.radians(-44), 0, 0),                0.90),
    ]:
        ld = bpy.data.lights.new(name, type="SUN")
        ld.energy = energy
        ld.angle = math.radians(9)
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = rot
        bpy.context.collection.objects.link(lo)
    return scene

# ==============================================================================
# SCENE 1: LABELED 3D EXPLODED ASSEMBLY DIAGRAM (V4.0 SOLO PEBBLE 8-BIT)
# ==============================================================================
scene = setup_scene(bg_strength=0.58, key_e=1.48, samples=72)
scene.render.film_transparent = True
W, H = 1980, 1480
scene.render.resolution_x = W
scene.render.resolution_y = H
pal = make_palette(trans_stone=False)

Z_FEET    = -28.0
Z_SCREWS  = -16.0
Z_PLINTH  =   0.0
Z_ELEC    =  28.0
Z_RINGS   =  54.0
Z_DECK    =  88.0
Z_MARBLES = 128.0

# 1. Base Plinth (`base_plinth.stl` at Z = 0)
bpy.ops.wm.stl_import(filepath=f"{{PROJ}}/base_plinth.stl")
plinth_obj = bpy.context.selected_objects[0]
plinth_obj.location = (0, 0, Z_PLINTH)
plinth_obj.data.materials.append(pal["walnut"])
smooth_cad_obj(plinth_obj, 34.0)

# 2. 4x Recessed M3x12 Screws + 4x Dia 10mm Silicone Anti-Slip Feet at (+/-46.0, +/-42.0)
for bx, by in [(-46.0, -42.0), (46.0, -42.0), (-46.0, 42.0), (46.0, 42.0)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.5, depth=11.0, location=(bx, by, Z_SCREWS + 5.5))
    sh = bpy.context.active_object; sh.data.materials.append(pal["steel"])
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=2.75, depth=3.0, location=(bx, by, Z_SCREWS))
    hd = bpy.context.active_object; hd.data.materials.append(pal["steel"])
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=5.0, depth=2.0, location=(bx, by, Z_FEET))
    ft = bpy.context.active_object; ft.data.materials.append(pal["bumpon"])

# 3. 1x Offset Dia 6x3mm Magnet + 1x Centered SS49E Hall Sensor at (0, -21.0)
bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=3.0, depth=3.0, location=(0.0, -21.0 - 3.92, Z_ELEC))
mg = bpy.context.active_object; mg.data.materials.append(pal["magnet"])
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -21.0 + 0.15, Z_ELEC + 6.5))
ss = bpy.context.active_object; ss.scale = (4.1, 3.0, 1.55); ss.data.materials.append(pal["sensor"])
for lx in (-1.27, 0.0, 1.27):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.22, depth=5.5, location=(lx, -21.0 + 2.6, Z_ELEC + 4.0))
    ld = bpy.context.active_object; ld.data.materials.append(pal["steel"])

# 4. ESP32-C3 SuperMini (Rear Cradle) + Uncut SYB-170 Mini Breadboard (`35 x 45 x 8.5 mm`) in Right Bay
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 40.0, Z_ELEC + 3.0))
mcu = bpy.context.active_object; mcu.scale = (18.0, 22.5, 1.6); mcu.data.materials.append(pal["pcb_c3"])
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 49.2, Z_ELEC + 5.2))
usb = bpy.context.active_object; usb.scale = (8.9, 7.3, 3.2); usb.data.materials.append(pal["steel"])
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(36.45, 0.0, Z_ELEC + 4.2))
bb_obj = bpy.context.active_object; bb_obj.scale = (35.0, 45.0, 8.5); bb_obj.data.materials.append(pal["sleeve"])

# 5. 1x 8-Bit WS2812B Ring (OD 32mm / ID 18mm, R_led = 12.50mm)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=16.0, depth=1.6, location=(0.0, -21.0, Z_RINGS))
outer_r = bpy.context.active_object
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=9.0, depth=4.0, location=(0.0, -21.0, Z_RINGS))
inner_c = bpy.context.active_object
mod = outer_r.modifiers.new("Hole", type="BOOLEAN")
mod.operation = "DIFFERENCE"; mod.object = inner_c
bpy.context.view_layer.objects.active = outer_r
bpy.ops.object.modifier_apply(modifier="Hole")
bpy.data.objects.remove(inner_c, do_unlink=True)
outer_r.data.materials.append(pal["pcb_blk"])
for k in range(8):
    ang = 2.0 * math.pi * k / 8.0
    lx = 12.5 * math.cos(ang)
    ly = -21.0 + 12.5 * math.sin(ang)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx, ly, Z_RINGS + 1.1), rotation=(0, 0, ang))
    pkg = bpy.context.active_object; pkg.scale = (2.8, 2.8, 0.9)
    pkg.data.materials.append(pal["led_cor"] if k < 4 else pal["led_tea"])

# 6. Gallery Stone Top Deck (`top_deck.stl` flipped from Top-Face-Down print orientation into assembled frame!)
bpy.ops.wm.stl_import(filepath=f"{{PROJ}}/top_deck.stl")
deck_obj = bpy.context.selected_objects[0]
deck_obj.rotation_euler = (math.pi, 0.0, 0.0)
deck_obj.location = (0, 0, Z_DECK + 12.0)
deck_obj.data.materials.append(pal["ivory"])
smooth_cad_obj(deck_obj, 34.0)

# 7. Single Solid Chrome Steel / Satin Hematite Presence Sphere (Dia 22.0 mm) above Front Active Nest
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=11.0, location=(0.0, -21.0, Z_MARBLES))
sp = bpy.context.active_object; bpy.ops.object.shade_smooth(); sp.data.materials.append(pal["hematite"])

for gx, gy, z_lo, z_hi in [
    (  0.0, -21.0, 13.7, Z_MARBLES - 11.0),
    (-46.0, -42.0, Z_FEET + 1.0, Z_DECK + 1.0),
    ( 46.0, -42.0, Z_FEET + 1.0, Z_DECK + 1.0),
]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.28, depth=(z_hi - z_lo), location=(gx, gy, 0.5 * (z_lo + z_hi)))
    gl = bpy.context.active_object; gl.data.materials.append(pal["guide"])

cam_d = bpy.data.cameras.new("OrthoCam")
cam_d.type = "ORTHO"
cam_d.ortho_scale = 290.0
cam = bpy.data.objects.new("OrthoCam", cam_d)
target = bpy.data.objects.new("Target", None)
target.location = (56.0, 0.0, 52.0)
bpy.context.collection.objects.link(target)
cam.location = (-165.0, -225.0, 185.0)
bpy.context.collection.objects.link(cam)
tr = cam.constraints.new(type="TRACK_TO")
tr.target = target; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
scene.camera = cam
bpy.context.view_layer.update()

def proj_px(wx, wy, wz):
    co = world_to_camera_view(scene, cam, Vector((wx, wy, wz)))
    return [int(round(co.x * W)), int(round((1.0 - co.y) * H))]

anchors = {{
    "spheres": proj_px( 10.0, -21.0, Z_MARBLES),
    "deck":    proj_px( 38.0,  22.0, Z_DECK + 9.0),
    "rings":   proj_px( 15.0, -21.0, Z_RINGS + 1.0),
    "sensors": proj_px(  3.0, -21.0, Z_ELEC + 5.5),
    "mcu":     proj_px( 42.0,   5.0, Z_ELEC + 4.5),
    "plinth":  proj_px( 46.0, -42.0, Z_PLINTH + 6.0),
}}
with open({repr(anchors_json)}, "w") as f:
    json.dump(anchors, f)

scene.render.filepath = {repr(exploded_raw)}
bpy.ops.render.render(write_still=True)

# ==============================================================================
# SCENE 2: PHYSICALLY RAY-TRACED SUBSURFACE STUDIO HERO RENDER (SOLO PEBBLE)
# ==============================================================================
scene2 = setup_scene(bg_color=(0.13, 0.11, 0.10, 1.0), bg_strength=0.32, key_e=0.85, samples=128)
scene2.render.film_transparent = False
scene2.render.resolution_x = 1480
scene2.render.resolution_y = 1040
pal2 = make_palette(trans_stone=True)

area_d = bpy.data.lights.new("WarmKey", type="AREA")
area_d.energy = 28000.0
area_d.size = 220.0
area_d.color = (1.0, 0.95, 0.88)
area_o = bpy.data.objects.new("WarmKey", area_d)
area_o.location = (-135.0, -165.0, 185.0)
area_o.rotation_euler = (math.radians(48), 0, math.radians(-30))
bpy.context.collection.objects.link(area_o)

bpy.ops.mesh.primitive_plane_add(size=1200.0, location=(0, 0, -0.4))
fl = bpy.context.active_object
fl.data.materials.append(make_mat("WalnutDesk", (0.18, 0.12, 0.08, 1.0), rough=0.50))

bpy.ops.wm.stl_import(filepath=f"{{PROJ}}/base_plinth.stl")
p2 = bpy.context.selected_objects[0]; p2.data.materials.append(pal2["walnut"])
smooth_cad_obj(p2, 34.0)

bpy.ops.wm.stl_import(filepath=f"{{PROJ}}/top_deck.stl")
d2 = bpy.context.selected_objects[0]
d2.rotation_euler = (math.pi, 0.0, 0.0)
d2.location = (0, 0, 22.0)
d2.data.materials.append(pal2["ivory"])
smooth_cad_obj(d2, 34.0)

# Real physical 8-Bit WS2812B LED point emitters INSIDE the hidden vault (`R = 14.0 mm`, `Z = 19.6 mm`)
for k in range(8):
    ang_deg = k * 45.0
    if 70.0 <= ang_deg <= 110.0:
        continue
    ang = math.radians(ang_deg)
    lx = 14.0 * math.cos(ang)
    ly = -21.0 + 14.0 * math.sin(ang)
    # Warm coral-amber orbital wave gradient
    pl_d = bpy.data.lights.new(f"LED_{{k}}", type="POINT")
    pl_d.energy = 240.0
    pl_d.color = (1.0, 0.36, 0.05)
    pl_d.shadow_soft_size = 2.2
    pl_o = bpy.data.objects.new(f"LED_{{k}}", pl_d)
    pl_o.location = (lx, ly, 19.6)
    bpy.context.collection.objects.link(pl_o)

# Single Solid Brushed Steel / Satin Hematite Sphere (Dia 22.0 mm) resting in Front Active Nest
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=11.0, location=(0.0, -21.0, 26.26))
sp = bpy.context.active_object; bpy.ops.object.shade_smooth(); sp.data.materials.append(pal2["hematite"])

cam2_d = bpy.data.cameras.new("HeroCam"); cam2_d.lens = 56
cam2 = bpy.data.objects.new("HeroCam", cam2_d)
cam2.location = (-72.0, -172.0, 172.0)
t2 = bpy.data.objects.new("T2", None); t2.location = (0.0, 2.0, 14.0)
bpy.context.collection.objects.link(t2); bpy.context.collection.objects.link(cam2)
tr2 = cam2.constraints.new(type="TRACK_TO"); tr2.target = t2; tr2.track_axis = "TRACK_NEGATIVE_Z"; tr2.up_axis = "UP_Y"
scene2.camera = cam2
scene2.render.filepath = {repr(studio_out)}
bpy.ops.render.render(write_still=True)
print("Finished both v4.0 Solo Pebble Blender Cycles renders!")
"""
    res = subprocess.run(
        ["blender", "--background", "--python-exit-code", "1", "--python-expr", bscript],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        print(res.stdout[-1500:])
        print(res.stderr[-1500:])
        raise RuntimeError("Blender render failed")

    with open(anchors_json) as f:
        anc = json.load(f)

    raw = Image.open(exploded_raw).convert("RGBA")
    canvas = Image.new("RGBA", raw.size, (245, 244, 240, 255))
    canvas.paste(raw, (0, 0), raw)
    out = canvas.convert("RGB")
    draw = ImageDraw.Draw(out)

    f_title = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", 33)
    f_sub   = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    f_lbl   = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", 19)
    f_desc  = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)

    draw.text((46, 32), "Paired Presence Pebble (v4.0 Solo 8-Bit Edition) — Exploded Architecture", font=f_title, fill=(24, 26, 28))
    draw.text((46, 76), "122 × 114 × 22 mm  |  1× Ø 22 mm Sphere  |  8-Bit WS2812 (32 mm)  |  Uncut SYB-170 Bay  |  Zero Supports", font=f_sub, fill=(82, 88, 94))

    callouts = [
        (anc["spheres"],  150, "1. Single Weighted Chrome Steel / Hematite Sphere (Ø 22.0 mm)",
         "44 g off-the-shelf solid ferromagnetic sphere (+242 mV Hall swing). Roll forward to signal, double-roll to ping!"),
        (anc["deck"],     350, "2. Branded Textured-PEI Stone Deck (top_deck.stl — 0.40 mm Halo)",
         "Center-top 30×0.6 mm subtractive Maker Logo, clean pipless track, 2-layer (0.40 mm) eclipse halo & 17.2 mm vaults."),
        (anc["rings"],    555, "3. 8-Bit WS2812B LED Ring (OD 32 / ID 18 mm) + 8 V-Arch Baffles",
         "Raised Z=10.4 mm seat (8.35 mm throw) hugs the Ø 22 mm sphere tightly for Steady, Breathe, Pulse, Wave & Ping FX."),
        (anc["sensors"],  760, "4. Offset Flux-Nulling Hall Tower (1× SS49E + Ø 6×3 mm Magnet)",
         "Compact R=8.4 mm tower fits inside 18 mm ring cutout; -3.92 mm offset keeps idle B_z at +11 G (zero ADC clipping)."),
        (anc["mcu"],      965, "5. Captive ESP32-C3 Cradle + Uncut SYB-170 Breadboard Flank Bays",
         "Rear USB-C SuperMini cradle + twin 35.7×46.5 mm flat bays fit an uncut peeled SYB-170 breadboard (17.2 mm headroom)."),
        (anc["plinth"],  1170, "6. Floating Cove Walnut Plinth + Silicone Feet (base_plinth.stl)",
         "<=45° contoured plinth with concentric (±46, ±42) M3 counterbores (+1.65 mm head recess) under Ø 10 mm silicone feet."),
    ]

    box_x = 1120
    box_w = 815
    box_h = 112
    for (tx, ty), by, title, sub in callouts:
        mid_x = box_x - 36
        anchor_y = by + 36
        draw.line([(tx, ty), (mid_x, anchor_y), (box_x, anchor_y)], fill=(255, 255, 255), width=6)
        draw.line([(tx, ty), (mid_x, anchor_y), (box_x, anchor_y)], fill=(52, 58, 66), width=3)
        draw.ellipse([tx - 7, ty - 7, tx + 7, ty + 7], fill=(218, 92, 42), outline=(255, 255, 255), width=2)
        draw.rounded_rectangle([box_x, by, box_x + box_w, by + box_h], radius=10, fill=(255, 255, 255), outline=(202, 202, 196), width=2)
        draw.text((box_x + 18, by + 12), title, font=f_lbl, fill=(20, 22, 25))
        wrapped = textwrap.wrap(sub, width=82)
        for li, line in enumerate(wrapped[:3]):
            draw.text((box_x + 18, by + 44 + li * 21), line, font=f_desc, fill=(76, 82, 88))

    final_path = os.path.join(proj_dir, "previews", "exploded_diagram.png")
    out.save(final_path)
    for tmp in (exploded_raw, anchors_json):
        try:
            os.remove(tmp)
        except OSError:
            pass
    print(f"[Rendered] {final_path} & {studio_out}")


if __name__ == "__main__":
    render_blender_scenes(os.path.dirname(os.path.abspath(__file__)))
