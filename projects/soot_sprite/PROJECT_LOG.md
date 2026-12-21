# Project: Soot Sprite (`soot_sprite`) — Modular Robotic Susuwatari

## 1. Goal & Requirements
- **Purpose**: Build an adorable, expressive robotic *Spirited Away* Soot Sprite (Susuwatari) that looks like a museum-grade Studio Ghibli collectible **straight off the Bambu Lab A1** (sculpted organic soot tufts + Fuzzy Skin — zero wool/glue needed!), powered by an ultra-simple on-hand electronics stack (**ESP32-C3 SuperMini + `4×` standard SG90 servos**, zero discrete transistors!).
- **Key Dimensions / Envelopes (v3.0 Option A — Sculpted Fluffy All-SG90)**:
  - **Sculpted Plump Mochi Body:** `Ø 96 × 82 mm` oblate superellipsoid core (`~106 × 92 mm` tip-to-tip across `367` sculpted organic soot tufts), resting low over a sleek **`Ø 78 × 12 mm`** seamless-top gallery coaster plinth (zero visible lollipop neck!).
  - **Soulful Close-Set Eyes:** **`Ø 26.0 mm`** glossy white rotating orbs at `28.0 mm` center-to-center pitch (`2.0 mm` fluff bridge!), **`Ø 11.4 mm`** snap-in matte-black pupils, and **`Ø 2.6 mm`** snap-in glossy white specular catchlight sparkles — **zero external visor or exposed face screws!**
  - **Stationary Coaster Sensors:** `VL53L0X` ToF hand sensor + `A3144` Konpeito Hall sensor hidden discreetly inside the underside of the `12 mm` coaster plinth front rim — **zero square robot-mouth hole on the character!**
  - **Standardized C1/C3 Bayonet Interface:** `R_ring = 25.4 mm`, `R_lug = 27.4 mm`, 3 lugs locked at `90° / 210° / 330°` in `Z = 42.9..44.7 mm` slot.
- **Target Printer**: Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width, Textured PEI plate). See **[PRINT_SETTINGS.md](PRINT_SETTINGS.md)** for mandatory manual Fuzzy Skin & per-plate verification!
- **Maker's Mark**: `cartouche` mode (flush raised emblem inside a recessed stadium pocket, `22.0 mm` wide × `0.50 mm` deep) centered on the **flat `Z = 0` underside of `c1_coaster_base`** via `tools/maker_mark.py`.

---

## 2. Component Breakdown (Hybrid FreeCAD + Blender Pipeline)
- [x] **Sculpted Fluffy Soot Shell (`sculpt_soot_shell.py` — Blender BMesh + Voxel Remesh + Exact Boolean)**:
  - `upper_soot_body`: `261` organic print-friendly (`≤ 45°` upward-sweeping) soot-flame tufts + dedicated plush eye-framing ring & signature eyebrow cowlick tuft + dense cheek seam-camouflage band, Exact-Booleaned with FreeCAD precision interior cavity, `Ø 27.1 mm` seamless eye bores, hidden cheek arm sockets, and rear USB-C slot.
  - `lower_soot_skirt`: `106` outward/downward-sweeping fringe tufts (prints inverted on flat `Z_SPLIT` rim for zero supports!), Exact-Booleaned with FreeCAD alignment lip, 3-lug C1/C3 bayonet receiver, and twin underside foot sockets.
- [x] **Precision Mechanical Internals (`soot_sprite.py` — FreeCAD OpenCASCADE)**:
  - `c1_coaster_base`: Seamless-top `Ø 78 × 12 mm` gallery plinth with underside-loaded `VL53L0X` + `A3144` sensor pockets, twin underside `Ø 19 mm` washer/weight ballast pockets, hidden upright `SG90 #1` Yaw pedestal, and flush `22 × 0.50 mm` underside `cartouche` Maker's Mark.
  - `c1_yaw_turntable` & `c1_pitch_dock`: Compact `2× SG90` Yaw (`±45°`) + Pitch (`±14°`) gimbal swallowed completely inside the plump lower belly.
  - `core_electronics_tray`: Spacious rear Dupont-friendly deck supporting bare ESP32-C3 SuperMini, optional `HW-566`, optional `600 mAh` LiPo, and reserved optional `10 mm` coin-vibro cup.
  - `eye_carrier_mech`: Internal dual-SG90 pivot frame (mounts 100% from inside — zero exposed face screws!).
  - `eyeball_left/right` (`Ø 26 mm` w/ integrated chunky `m ≈ 1.32 mm` sector gears), `pupil_left/right` (`Ø 11.4 mm`), `catchlight_left/right` (`Ø 2.6 mm` sparkle dots), and `servo_gear_left/right` (capture standard nylon SG90 single-arm horns!).
  - `lcd_inner_cradle` *(Optional Plate 5)*: Internal rear mount placing the `51 × 20 mm` Waveshare `0.71"` Double-Eye LCD cleanly behind the exact same two `Ø 27.1 mm` circular eye sockets!
  - `arm_left/right` (seamless tucked-in 3-finger stick arms, zero giant shoulder balls), `foot_left/right` (adorable tiny stubby soot feet peeking beneath the front skirt), `konpeito_bottom/top` (split magnetic candy), & `coal_chunk`.

---

## 3. Parametric Design Variables & Tolerances
| Parameter | Value | Rationale |
| :--- | :--- | :--- |
| `NOZZLE_DIA` / `LINE_WIDTH` | `0.40 mm` / `0.42 mm` | Standard Bambu Lab A1 profile |
| `RX_OUTER` / `RZ_OUTER` / `P_BODY` | `48.0 / 41.0 mm / 2.45` | Plump mochi superellipsoid swallowing gimbal & `2×` eye SG90s |
| `EYE_DIA` / `MECH_EYE_HALF_PITCH` | `26.0 mm` / `14.0 mm` | Huge soulful Ghibli eyes (`2.0 mm` bridge!) + `Ø 11.4 mm` pupils + `Ø 2.6 mm` catchlights |
| `CLEAR_SLIDE` / `CLEAR_SNAP` | `0.20 mm` / `0.15 mm` | Smooth bayonet/pivot fits & snug pupil/catchlight snap-fits |
| `CLEAR_POCKET` | `0.25 mm` | Drop-in pockets for all `4× SG90` servos & coaster sensors |
| `GEAR_PITCH_R` / `backlash_mm` | `10.57 mm` / `0.26 mm` | Chunky `m ≈ 1.32 mm` 16-tooth sector gears w/ nylon SG90 horn slot |
| `FUZZY_SKIN` *(Plate 1 only)* | `Contour`, `0.15 / 0.35 mm` | Velvety charcoal soot micro-texture over sculpted tufts (see `PRINT_SETTINGS.md`) |

---

## 4. Current Status
- **Current Phase**: **Iteration 3.0 Complete — Option A Sculpted Fluffy All-SG90 Ready to Print!**
- **Active Deliverables**:
  - FreeCAD Precision Generator & OpenCASCADE Verifier: [`soot_sprite.py`](soot_sprite.py)
  - Blender Sculptor, Exact-Boolean Verifier, 3MF Packager & Renderer: [`sculpt_soot_shell.py`](sculpt_soot_shell.py)
  - Mandatory Bambu Studio Fuzzy Skin & Slicer Sheet: [`PRINT_SETTINGS.md`](PRINT_SETTINGS.md)
  - Complete Hardware, Wiring & Build Handbook: [`BUILD_AND_WIRING_GUIDE.md`](BUILD_AND_WIRING_GUIDE.md)
  - ESP32-C3 SuperMini Firmware: [`firmware/soot_sprite.ino`](firmware/soot_sprite.ino) *(whitelisted in `.gitignore`)*
  - Bambu Lab A1 5-Plate Slicer File: [`soot_sprite_a1_plates.3mf`](soot_sprite_a1_plates.3mf) (`5` plates, `23` unique meshes, `25` instances)
  - Studio & Diagnostic Previews: [`previews/hero_studio_render.png`](previews/hero_studio_render.png), [`previews/diagnostic_views.png`](previews/diagnostic_views.png), [`previews/a1_3mf_plates_sheet.png`](previews/a1_3mf_plates_sheet.png), [`previews/underside_maker_mark.png`](previews/underside_maker_mark.png)

---

## 5. Iteration Log & Learnings

### Iteration 3.0 - 2026-12-20 (Option A — Visual & Sculptural Studio Ghibli Overhaul!)
- **Changes Made**:
  - Replaced bald ribbed billiard-ball shell with a lush **hybrid FreeCAD + Blender sculpted fluffy soot shell** (`367` curved, soft-tipped print-friendly `≤ 45°` soot tufts + plush eye-framing ring + eyebrow cowlick + dense seam-camouflage cheek band + Bambu Studio `Contour` Fuzzy Skin on Plate 1!).
  - Eliminated the "lollipop stand" neck by reshaping the body into a plump `Ø 96 × 82 mm` mochi superellipsoid dropping all the way down over a sleek **`Ø 78 × 12 mm` seamless-top dark coaster plinth** (`c1_coaster_base`), hiding the entire 2-axis SG90 gimbal inside the belly.
  - Opened the twin ballast pockets (`Ø 19 mm`, `X = ±26.5, Y = +0.5`) and front `VL53L0X`/`A3144` sensor bay from the **underside** of `c1_coaster_base` with generous `+3.9 mm` flat clearance around the centered `22 × 0.50 mm` Maker's Mark, keeping the entire top coaster deck 100% seamless!
  - Eliminated the exposed ski-goggle visor, forehead/chin screw ears, and square chin ToF cutout — both `eye_carrier_mech` and optional Plate 5 `lcd_inner_cradle` mount 100% from the **inside** behind two seamless circular `Ø 27.1 mm` eye openings.
  - Upgraded eyes to **`Ø 26.0 mm`** orbs (`28.0 mm` pitch), **`Ø 11.4 mm`** black pupils, and **`Ø 2.6 mm`** snap-in white catchlight sparkles, plus seamless tucked stick arms and adorable stubby dangling black soot feet!
  - Separated Fuzzy Skin Plate 1 (`upper_soot_body` + inverted `lower_soot_skirt`, `10%` lightweight Gyroid) from smooth precision Plate 2 internals and added mandatory [`PRINT_SETTINGS.md`](PRINT_SETTINGS.md).
- **Programmatic Verification Results**:
  - **FreeCAD OpenCASCADE Audit (`soot_sprite.py`):** `23/23` watertight B-Reps, `51/51` static & `4× SG90` keep-out checks = `0.0000 mm³`, `120/120` `Ø 26 mm` eyeball/gear-mesh checks (`-35°..+35°`) = `0.0000 mm³`, `156/156` gimbal + feet checks (`Yaw -45°..+45° × Pitch -14°..+14°`) = `0.0000 mm³` (`Min Skirt Z = 15.35 mm`, `Min Foot Z = 12.48 mm` above `12.0 mm` coaster).
  - **Blender Sculpted Mesh Audit (`sculpt_soot_shell.py`):** `upper_soot_body` & `lower_soot_skirt` verified `0` non-manifold edges, `0` boundary edges, and `28/28` Exact-Boolean static, rotating-eye, and tilted-skirt checks = **`0.0000 mm³`**!
  - **Bambu A1 5-Plate `.3mf` Audit:** `soot_sprite_a1_plates.3mf` verified (`5` plates, `23` unique meshes, `25` instances incl. `2` spare catchlight dots, zero fake `.gcode`, all parts `Z = 0` seated).
- **Learnings & Next Steps**:
  - Printing `upper_soot_body` upright (upward-sweeping tufts) and `lower_soot_skirt` inverted (downward-sweeping fringe tufts = upward on the bed!) eliminates external supports across the entire fluffy sculpted surface.
  - Moving `VL53L0X` & `A3144` to the underside-loaded front rim of the `12 mm` coaster keeps the Soot Sprite's face 100% pure Studio Ghibli AND puts the Konpeito magnet sensor right at desk surface height!
  - **Next physical milestone:** Print Plates 1–4 on Bambu Lab A1 (double-checking Plate 1 Fuzzy Skin per `PRINT_SETTINGS.md`), zero all 4 SG90s via Serial `'c'`, assemble & verify smooth motion!

### Iteration 2.0 - 2026-12-14 (All-SG90 `Ø 90 mm` Prototype Pivot)
- Pivoted to `4×` on-hand standard SG90 servos + ESP32-C3 SuperMini (`313/313` OpenCASCADE checks at `0.0000 mm³`); made coin vibromotor optional; whitelisted `!projects/**/*.ino` in `.gitignore`. Superseded aesthetically by v3.0 sculpted fluffy overhaul.

### Iteration 1.0 - 2026-12-12 (Initial Compact `Ø 70 mm` 3.7g Concept)
- Initial compact `Ø 70 mm` prototype (`302/302` OpenCASCADE checks at `0.0000 mm³`).
