# Project Log: Pebbles — Golden Snitch Edition (`shells/golden_snitch`)

## 1. Goal & Requirements
- **Concept (`v1.2` — Modular Collectible Shell for `projects/pebbles`)**: Replaces the original boxy `122 × 114 × 22 mm` breadboard enclosure with a **sleek, restrained, zero-trim Slim Clean Octagon (`94.2 × 94.2 × 18.0 mm`, `~49%` smaller footprint, `4 mm` slimmer)** supporting a **movie-accurate weighted Golden Snitch** with **double-sided flowing S-Wave fluted gold wings (`163.4 mm` span)**.
- **Direct-Soldered Only (No Breadboard)**: Drops the `SYB-170` mini breadboard entirely. Houses `ESP32-C3 SuperMini`, `1× 8-Bit WS2812B` ring (`OD 32 / ID 18 mm`), bare `SS49E` TO-92 Hall sensor, `Ø 6×3 mm` offset bias magnet, flat-laid `470 µF 25V` cap (widened `10.50 × 17.50 mm` cradle ribs, fits both `Ø 8 × 12 mm` and bulky `Ø 10 × 17 mm` caps), and `330 Ω` resistor wired directly (including thick 6-wire bundles + heat-shrink via the open-topped flared wire trench).
- **Shared Firmware & Cloud**: Uses the exact existing shape-agnostic **`v4.2.0`** firmware ([`firmware/`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/firmware/)) — place the Golden Snitch in the rear dimple for **`Set Resting`**, and in the centered glowing frosted halo bowl for **`Set Active`**.
- **Maker's Mark**: `subtractive` engraved deboss (`26.0 × 0.50 mm`) via `tools/maker_mark.py`, centered on the visible front flat strip of `top_deck` at `(0.0, -31.5 mm)` (`7.90 mm` from front chamfer, `7.92 mm` from halo rim; applied before flipping Top-Face-Down so it reads right-side up when viewed from the front; leaves `1.90 mm` solid plastic above the `Z = 15.60 mm` interior ceiling).

---

## 2. Component Breakdown & Print Plates
| File | Print BBox (`X × Y × Z`) | Tris | Volume | Non-Manifold | Role & Filament |
| :--- | :--- | ---: | ---: | :---: | :--- |
| [`golden_snitch_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/golden_snitch_a1_plates.3mf) | 3 Bambu Lab A1 Plates | — | `0.98 MiB` | PASS | **Preferred Slicer Project (Git-tracked)** — 8 unique meshes, per-object overrides pre-embedded. |
| `base_plinth.stl` | `94.24 × 94.24 × 13.60 mm` | — | `37.58 cm³` | `0` | Matte Dark Walnut/Charcoal PLA — flat on `Z = 0` (`7,041.9 mm²`), untouched rear `ESP32-C3` cradle & USB-C bulkhead, `R = 8.4 mm` Hall tower with `0.70 mm` rear shoulder stops (`3.60 mm` throat) + open-topped flared wire trench (`8.50 → 10.50 → 11.00 mm`, `Z = 2.20 mm` floor, `8.00 mm` deep drop-well beneath the ring's pads), widened `470 µF 25V` cap cradle (`10.50 × 17.50 mm`), `330 Ω` saddle, `4×` M3 counterbores (`Supports = OFF`). |
| `top_deck.stl` | `94.24 × 94.24 × 8.00 mm` | — | `23.86 cm³` | `0` | Matte Dark Walnut/Charcoal PLA — **Top-Face-Down (`Z = 0`, `5,620.9 mm²`)**, visible `26.0 × 0.50 mm` front-center Maker's Mark on `Z = 0`, `2.0 mm` top chamfer, sunken rear resting dimple (`Y = +30.00 mm`, above `ESP32-C3` — direct-soldered wires only, no tall vertical headers), 360° light-baffle skirt with `11.40 mm` wide rear wire notch (`13.40 mm` clear at exit; `10.60 mm` clear under rear dimple boss `Z = 2.20 .. 12.80 mm`, `Supports = OFF`). |
| `halo_cup_diffuser.stl` | `34.99 × 35.00 × 6.85 mm` | — | `0.81 cm³` | `0` | Natural/Translucent White PLA — **upside-down on `Z = 0` (`473.8 mm²`)**, `0.40 mm` glowing halo rim + `0.80 mm` cup floor above `SS49E`. Inserts from underneath `top_deck` (`Supports = OFF`). |
| `snitch_top_half.stl` | `28.76 × 26.16 × 12.67 mm` | `17,510` | `1.30 cm³` | `0` | Silk Gold PLA (`0.12 mm`, `60 mm/s`) — fluted upper orb, cheek medallions, raised hinge collars, twin keyed wing sockets (`2.80 × 2.12 mm`, `0.88 mm` wall outside steel ball). Flat on equator (`Supports = OFF`). |
| `snitch_bottom_half.stl` | `25.68 × 25.94 × 12.20 mm` | `15,188` | `1.04 cm³` | `0` | Silk Gold PLA (`0.12 mm`, `60 mm/s`) — fluted lower orb with smooth **`1.00 mm` thin south pole** (`+182.7 mV` Hall swing). Flat on equator (`Supports = OFF`). |
| `snitch_align_ring.stl` | `23.44 × 23.44 × 2.00 mm` | `384` | `0.07 cm³` | `0` | Silk Gold PLA — drops into both equatorial grooves to keep top/bottom hemispheres concentric when gluing around the `Ø 22.0 mm` (`44 g`) steel ball (`Supports = OFF`). |
| `wing_right.stl` | `53.34 × 19.80 × 77.08 mm` | `15,017` | `2.25 cm³` | `0` | Silk Gold PLA (`0.12 mm`, `60 mm/s`) — double-sided 3D-curved flowing S-Wave fluted wing + keyed tenon (`2.48 × 1.80 mm`). Angled upright for **`Tree Slim` supports (build plate only)**. |
| `wing_left.stl` | `53.34 × 19.80 × 77.08 mm` | `15,017` | `2.25 cm³` | `0` | Mirrored double-sided S-Wave wing (`Tree Slim`, build plate only). |

### Printer & Slicer Profile (Bambu Lab A1)
- See exact per-plate / per-object slicer overrides (including Silk Gold `60 mm/s` outer wall speed, `0.12 mm` vs `0.20 mm` layer heights, and `Tree Slim` wing supports) in [`PRINT_SETTINGS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/PRINT_SETTINGS.md).

### Key Parametric Variables & Clearances
| Variable | Value | Script | Rationale |
| :--- | :--- | :--- | :--- |
| `OCT_R` / flat-to-flat | `51.00 mm` / `94.24 mm` | [`build_base_freecad.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/build_base_freecad.py) | Slim clean octagon fitting rear `ESP32-C3` + centered ring + front dimple |
| `DECK_TOP_Z` / `PLINTH_WAIST_Z` | `18.00 mm` / `10.00 mm` | `build_base_freecad.py` | Compact `18 mm` profile; keeps full USB-C port inside `base_plinth` |
| `FIT_CLEARANCE` / `DIFFUSER_CLEARANCE` | `0.22 mm` / `0.16 mm` | `build_base_freecad.py` | Clean perimeter rabbet slip fit & flush retained diffuser ring |
| `BOSS_POS` | `(±26.0, ±26.0) mm` | `build_base_freecad.py` | `4× M3 × 12 mm` counterbored under `Ø 10 mm` silicone feet (`0.59 mm` clear of rabbet) |
| `Y_ACTIVE` / `Y_REST` | `-1.50` / `+30.00 mm` | `build_base_freecad.py` | Active nest shifted `1.0 mm` forward for wire-bend room; resting dimple centered on rear flat strip (`6.47 / 6.44 mm` margins) |
| `CAVITY_R` / `SHELL_BOT_THICK` | `11.22 mm` / `1.00 mm` | [`build_snitch_blender.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/build_snitch_blender.py) | `0.22 mm` clearance on `Ø 22 mm` steel ball; `1.00 mm` smooth bottom pole for strong Hall swing |
| `SOCKET_CLEAR` (wing tenon) | `0.16 mm` | `build_snitch_blender.py` | Rectangular keyed press-fit (`2.48 × 1.80` → `2.80 × 2.12 mm`); prevents droop/spin |

---

## 3. Verification Audits
1. **OpenCASCADE Boolean Collision Simulation (34 Pairs)**: `top_deck ∩ base_plinth`, `halo_cup_diffuser`, `8-Bit WS2812B` ring, `Ø 6×3` magnet, `SS49E`, `ESP32-C3` PCB + USB-C + cable overmold, full bulky `Ø 10.0 × 17.0 mm` `470 µF 25V` cap (`3.35 mm` headroom below `Z = 15.60 mm` ceiling, open-ended ribs with `14.0 mm` clear to rear-left boss for leads), `6.0 × 6.0 mm` thick 6-wire bundle clearance probe, and Snitch lower seat spheres in both Active & Resting positions → **`0.000000 mm³` across all 34 pairs**.
2. **3D Kelvin-Inversion Hall Magnetostatics**:
   - Idle bias at `SS49E`: **`+11.2 G`** (`< 2%` of linear range).
   - Occupied swing (`Ø 22 mm` steel ball inside `1.00 mm` shell bottom + `0.80 mm` diffuser cup floor): **`+126.0 G` (`+182.7 mV`, `3.0×` above firmware's `60 mV` calibration gate)**.
   - Resting dimple crosstalk (`Y = +30.00 mm`): **`+0.08 G` (`+0.12 mV`)** — negligible.
3. **Assembled Wing Clearance Simulation (`163.4 mm` span)**:
   - Active nest (`Y = -1.50 mm`): lowest wing `Z = 26.28 mm` (**`+8.28 mm`** above `Z = 18.00 mm` deck).
   - Resting dimple (`Y = +30.00 mm`): lowest wing `Z = 28.73 mm` (**`+10.73 mm`** above `Z = 18.00 mm` deck).
   - Wing socket inner wall thickness outside `Ø 22.44 mm` steel-ball cavity: **`0.88 mm`**.
4. **Watertight Manifold & `.3mf` Plate Audit**:
   - All 5 Blender sculptural STLs verified **`0` non-manifold edges**; all 3 FreeCAD solids valid B-Reps (`1` solid, `0` floating islands).
   - `golden_snitch_a1_plates.3mf`: **3 plates, 8 unique meshes, 8 instances, min bed margin `23.7 mm`, min part gap `6.0 mm`**.

### Visual Previews
- **Studio Hero Render**: [`previews/studio_render.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/previews/studio_render.png)
- **4-View Diagnostic Sheet (+ Interior Wire Trench & Cap Inset)**: [`previews/diagnostic_views.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/previews/diagnostic_views.png)
- **Base Interior Close-Up (Wire Trench & Capacitor Bay)**: [`previews/base_interior_closeup.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/previews/base_interior_closeup.png)
- **Exploded Assembly Diagram**: [`previews/exploded_diagram.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/previews/exploded_diagram.png)
- **Bambu Lab A1 3-Plate Sheet**: [`previews/a1_3mf_plates_sheet.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/previews/a1_3mf_plates_sheet.png)

---

## 4. Assembly Order (Soldered-Only)
1. **Snitch**: Drop `snitch_align_ring` into `snitch_bottom_half`, seat the `Ø 22 mm` chrome steel ball inside, apply a tiny dab of CA glue along the equator rim, and cap with `snitch_top_half`. Press `wing_right` and `wing_left` keyed tenons into the cheek sockets (add a tiny dot of CA glue).
2. **Base Electronics**: Press the `Ø 6×3 mm` magnet into the offset pocket (`dy = -3.92 mm`), drop the `SS49E` into its seat in front of the two `0.70 mm` rear shoulder stops, and splay its 3 soldered/heat-shrunk leads rearward into the open-topped `8.5 → 10.5 mm` flared trench. Drop the `8-Bit WS2812B` ring over the tower with its solder pads aligned over the `11.0 mm` rear drop-well (`GPIO6` via `330 Ω`, `5V`, `GND`), lay the `470 µF 25V` cap flat in the left ribs (leads sweep out the open rear end toward `ESP32-C3`), and seat the `ESP32-C3 SuperMini` in the rear cradle with its USB-C port flush against the bulkhead.
3. **Close Enclosure**: Drop `halo_cup_diffuser` into `top_deck` **from underneath**, seat `top_deck` onto `base_plinth`, fasten `4× M3 × 12 mm` screws from underneath, and stick `4× Ø 10 mm` silicone bumper feet over the counterbores.

---

## 5. Iteration Log
- **v1.0 (2026-12-29)**: Initial complete Golden Snitch modular shell (`Base 3` slim clean octagon + double-sided S-Wave fluted Silk Gold wings + 1-piece retained frosted diffuser + bottom Maker's Mark). All 31 OpenCASCADE collision pairs (`0.000000 mm³`), Hall physics (`+182.7 mV`), wing clearances (`+8.28 / +10.73 mm`), watertightness (`0` non-manifold edges), and `.3mf` plate verification passed. Ready to slice and print on Bambu Lab A1.
- **v1.1 (2026-12-29)**: Moved Maker's Mark to the visible top rear header of `top_deck` (`(0, +31.5 mm)`, `26.0 × 0.50 mm` subtractive deboss). Replaced the narrow sensor/ring wire channel with two `0.70 mm` rear `SS49E` shoulder stops (`3.60 mm` throat) feeding an open-topped flared `8.50 → 10.50 mm` leg-splay trench (`Z = 2.20 mm` floor) and an `11.00 mm` wide rear exit + `8.00 mm` deep under-ring drop-well, matched with an `11.40 mm` `top_deck` light-baffle notch (`13.40 mm` total vertical clearance from `Z = 2.20` floor to `Z = 15.60 mm` ceiling). Shifted `Y_ACTIVE` / `Y_REST` forward `1.0 mm` (`-1.50 / -30.50 mm`) while keeping `ESP32-C3` cradle walls untouched. Widened the left-flank `470 µF 25V` capacitor cradle to `10.50 × 17.50 mm` (verified against a bulky `Ø 10.0 × 17.0 mm` cap). Re-audited all 34 OpenCASCADE pairs (`0.000000 mm³`, including `6 × 6 mm` wire bundle probe), Hall physics (`+182.7 mV`), re-packed `golden_snitch_a1_plates.3mf`, and visually verified updated renders.
- **v1.2 (2026-12-29)**: Swapped Maker's Mark and resting dimple on `top_deck` (`base_plinth`, diffuser, and Snitch/wing STLs unchanged). Maker's Mark (`26.0 × 0.50 mm` subtractive deboss) is now front-and-center at `(0.0, -31.5 mm)` so it stays unobstructed in front of the glowing halo; resting dimple moved to `Y_REST = +30.00 mm` dead-center on the rear flat strip (`7.95 mm` above `ESP32-C3` PCB, `4.75 mm` above USB-C shell, `10.60 mm` clear underneath for the 6-wire bundle — direct-soldered wires only, no tall vertical pin headers). Note: while resting, the `Ø 22 mm` steel ball sits `~11.7 mm` from the `ESP32-C3 SuperMini` ceramic Wi-Fi antenna (`Y ≈ +21.5 mm`). Added resting-dimple Hall crosstalk check (`+0.08 G / +0.12 mV`). Re-audited all 34 OpenCASCADE pairs (`0.000000 mm³`), re-packed `golden_snitch_a1_plates.3mf`, fixed `Top Orthographic` orientation and exploded-diagram captions in `render_previews.py`, and visually inspected updated previews.
