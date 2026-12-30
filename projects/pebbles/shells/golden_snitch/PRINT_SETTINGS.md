# Bambu Lab A1 Print Settings — Golden Snitch Pebble (`v1.4`)

Target printer: **Bambu Lab A1** (`0.40 mm` nozzle, `0.42 mm` line width, Textured PEI plate, no AMS required).
Project file: [`golden_snitch_a1_plates.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/pebbles/shells/golden_snitch/golden_snitch_a1_plates.3mf).

> **Why this file exists**: Bambu Studio occasionally resets imported `.3mf` per-object overrides (especially support parameters and Silk PLA outer wall speeds) when switching system presets. Double-check the table below before clicking **Slice plate**.

## Per-Plate / Per-Object Overrides

| Plate | Object | Filament | Layer Height | Walls / Generator | Infill | Outer Wall Speed | Supports & Brim |
| :-: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **1** | `Top_Deck_FaceDown` *(already inverted on `Z = 0`, front-center Maker's Mark)* | Matte Dark Walnut / Charcoal PLA | `0.20 mm` | `3` / Arachne | `10%` Gyroid | `150 mm/s` | **Supports: OFF**, Brim: None |
| **1** | `Base_Plinth` *(flat on `Z = 0`)* | Matte Dark Walnut / Charcoal PLA | `0.20 mm` | `3` / Arachne | `10%` Gyroid | `150 mm/s` | **Supports: OFF**, Brim: None |
| **2** | `Halo_Cup_Diffuser` *(already inverted on `Z = 0`, widened cup for `Ø 22.225 mm` ball)* | Natural / Translucent White PLA | `0.20 mm` | `2` / Arachne | **`100%` Rectilinear** | `120 mm/s` | **Supports: OFF**, Brim: None |
| **3** | `Snitch_Top_Half` *(equator flat on `Z = 0`)* | Silk Gold PLA | **`0.12 mm`** | `2` / Arachne | `10%` Gyroid | **`60 mm/s`** | **Supports: OFF**, Brim: None |
| **3** | `Snitch_Bottom_Half` *(equator flat on `Z = 0`, closed `0.48 mm` 4-layer south pole)* | Silk Gold PLA | **`0.12 mm`** | `2` / Arachne | `10%` Gyroid | **`60 mm/s`** | **Supports: OFF**, Brim: None |
| **3** | `Snitch_Align_Ring` | Silk Gold PLA | **`0.12 mm`** | `2` / Arachne | `100%` | **`60 mm/s`** | **Supports: OFF**, Brim: None |
| **3** | `Wing_Right_SWave` *(spine-down along Y-axis, `29.7 mm` tall)* | Silk Gold PLA | **`0.12 mm`** | **`3`** / Arachne | **`100%` Rectilinear** | **`60 mm/s`** | **Normal (auto) — `Snug`**, **On build plate only**, Threshold `35°`, Top Z distance **`0.16 mm`**, Interface layers `2` (concentric, spacing `0.15 mm`), **Outer brim `8 mm`** |
| **3** | `Wing_Left_SWave` *(spine-down along Y-axis, `29.7 mm` tall)* | Silk Gold PLA | **`0.12 mm`** | **`3`** / Arachne | **`100%` Rectilinear** | **`60 mm/s`** | Same as `Wing_Right_SWave` |

## Key Slicing Tips
- **Keep Silk Gold glossy & snag-free**: Do **not** raise Plate 3 outer wall speed above `60 mm/s` — fast printing turns Silk Gold PLA dull/matte. Set Silk PLA nozzle temp to **`220 °C`**, and in Filament/Printer settings confirm **`Z-hop when retract = 0.4 mm`** so the nozzle can't clip the `29.7 mm` wings on travel moves.
- **Verify Plate 3 wing supports & Y-axis alignment**: Keep both wings oriented **front-to-back along the Bambu A1 Y-axis** (bed sling acceleration hits edge-on instead of broadside). The `8 mm` outer brims on the two wings merge into a single shared anchor, and `Normal (auto) / Snug` builds one tiny `~3.3 mm` tall support strip strictly under the shallow spine arch — double-check in Preview that neither sculpted face nor the scalloped top edge gets supports.
- **Keep the `0.40 mm` glowing halo spotless**: On Plate 2 (`Halo_Cup_Diffuser`), verify the glowing rim slices as **2 solid cross-ply `0.20 mm` layers** with zero gaps (`Bottom shell layers = 2`, `Top shell layers = 2`, `100%` rectilinear).
- **Wing support removal**: Let Plate 3 cool completely, peel the merged `8 mm` brim, and gently lift the single narrow `~3.3 mm` snug support ribbon off the underside of the thick spine.
