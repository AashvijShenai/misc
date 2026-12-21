# Bambu Studio Print Settings — Soot Sprite v3.0 (Bambu Lab A1)

> [!IMPORTANT]
> **Bambu Studio frequently drops or resets imported `.3mf` Fuzzy Skin settings** when loading projects or switching system presets. Before slicing **`soot_sprite_a1_plates.3mf`**, verify these exact per-plate settings in Bambu Studio (especially **Plate 1 Fuzzy Skin** and **Plate 3 Fine Layer Height**!).

- **Printer:** Bambu Lab A1 (`0.40 mm` nozzle, `0.42 mm` line width)
- **Build Plate:** Textured PEI Plate (`65 °C`)
- **Filament Temp:** `220 °C` nozzle / `65 °C` bed (Matte PLA / Basic PLA)

---

## Plate-by-Plate Manual Verification Table

| Plate | Filament | Objects | Layer Height | Walls | Infill | Outer Speed | Supports | Fuzzy Skin (CRITICAL!) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| **Plate 1** | **Matte Charcoal / Black PLA** | `upper_soot_body`, `lower_soot_skirt` *(pre-inverted!)* | **`0.16 mm`** | **`3`** (`1.26 mm`) | **`10%` Gyroid** *(keeps head featherweight for SG90 pitch!)* | `60 mm/s` | **`OFF`** *(all sculpted tufts sweep upward `≤ 45°`!)* | **`Contour`**<br>Thickness: **`0.15 mm`**<br>Point Dist: **`0.35 mm`**<br>First Layer: **`OFF (0)`** |
| **Plate 2** | **Matte Black PLA** *(or Dark Walnut for coaster)* | `c1_coaster_base`, `core_electronics_tray`, `eye_carrier_mech`, `c1_yaw_turntable`, `c1_pitch_dock`, `servo_gear_L/R`, `pupil_L/R`, `arm_L/R`, `foot_L/R`, `coal_chunk` | **`0.20 mm`** *(or `0.16 mm` on gears/pupils)* | **`3`** (`4` on `servo_gear_L/R`) | `15%` Gyroid (`25%` on gears) | `100–120 mm/s` (`55 mm/s` on gears/pupils) | **Per-object `Tree Slim` (Build Plate Only)** on `tray`, `eye_carrier`, `turntable`, `pitch_dock`, `arms`; **`OFF`** on `c1_coaster_base`, `gears`, `pupils`, `feet`, `coal` | **`OFF`** *(NEVER enable Fuzzy Skin on gears, SG90 pockets, bayonet lugs, or underside Maker's Mark!)* |
| **Plate 3** | **Basic Glossy White PLA** | `eyeball_left`, `eyeball_right`, `4×` `catchlight` *(incl. 2 spares)* | **`0.12 mm`** *(or `0.08 mm`!)* | **`3`** | `12%` Gyroid | **`45 mm/s`** | **`Tree Slim` (Build Plate Only)**, Top Z `0.20 mm` on eyeballs; **`OFF`** on catchlights | **`OFF`** |
| **Plate 4** | **Pastel Pink / Yellow / Mint PLA** | `konpeito_bottom`, `konpeito_top` | **`0.16 mm`** | **`3`** | `15%` Gyroid | `80 mm/s` | **`OFF`** | **`OFF`** |
| **Plate 5** *(Optional)* | **Matte Black PLA** | `lcd_inner_cradle` *(skip for Stage 1!)* | **`0.20 mm`** | **`3`** | `15%` Gyroid | `120 mm/s` | **`OFF`** | **`OFF`** |

---

## Critical Bambu Studio Checklist Before Clicking Slice
1. **Plate 1 Fuzzy Skin Check:** Select `upper_soot_body` and `lower_soot_skirt` → **Others → Fuzzy Skin → `Contour`** (NOT `All walls`, so interior cavities & bayonet tracks stay silky smooth!), **Point Distance = `0.35 mm`**, **Thickness = `0.15 mm`**, **Fuzzy Skin on First Layer = `Unchecked`**!
2. **Plate 2 Coaster Maker's Mark:** Keep `c1_coaster_base` flat `Z = 0` on the Textured PEI plate with **NO supports and NO raft** so the flush `22 × 0.50 mm` underside `cartouche` Maker's Mark prints razor-sharp. *(The twin `Ø 19 mm` ballast pockets and front sensor pocket bridge cleanly underneath without supports.)*
3. **Plate 3 Glossy Eyeballs:** Override Plate 3 layer height to **`0.12 mm`** (or **`0.08 mm`**) so the `Ø 26 mm` white spheres look glass-smooth! Use a `3–4 mm` outer brim ONLY on the 4 tiny `Ø 2.6 mm` catchlight dots if your PEI plate is dusty.
4. **Optional Flexible Arms:** Reprint `arm_left` and `arm_right` in **Black TPU 95A** if you want soft bendable paws.
