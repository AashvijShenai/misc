# Bambu Studio Print Settings: `mini_fish` (3× 5.0 × 2.5 × 1.5 mm)

Because each fish is only **`5.00 × 2.50 × 1.50 mm`** (`8.07 mm²` PEI footprint, `7.86 mm³` volume), standard `0.20 mm` fast defaults will blur the dome and can knock the tiny parts off the plate. Verify these overrides in Bambu Studio after opening [`model.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/model.3mf).

## Plate 1 — `3× Mini_Fish_5x2.5mm` (Bambu Lab A1, `0.40 mm` Nozzle, Textured PEI)

| Setting | Recommended Value | Why It Matters at `5.0 × 2.5 mm` |
| :--- | :--- | :--- |
| **Layer Height** | **`0.08 mm` Extra Fine** *(alt: `0.12 mm` Fine)* | Gives ~17 smooth relief layers across `1.50 mm` Z height; all 3 fish still print in ~3–5 min. |
| **Initial Layer Height** | **`0.16 mm`** | Better Textured PEI first-layer adhesion than `0.08 mm` without losing upper-dome smoothness. |
| **Wall Generator** | **`Arachne`** *(Required)* | Essential so the `0.88 mm` tail peduncle and `~0.68 mm` tail lobes slice continuously with a `0.40 mm` nozzle. |
| **Wall Loops** | **`3`** | Effectively 100% solid across the `2.50 mm` width. |
| **Outer / Inner Wall Speed** | **`45 / 60 mm/s`** | Prevents thermal mushing on tiny layers while moving smoothly over fine curves. |
| **Part Cooling Fan** | **`100%`** *(after Layer 1)* | Keeps tiny cross-sections crisp; combined with the `18 mm` spacing between the 3 fish for natural layer cooling. |
| **Brim Type** | **`Outer brim only`** | Critical to anchor the `8.07 mm²` footprints to Textured PEI. |
| **Brim Width / Gap** | **`4 mm` / `0.12 mm` gap** | Holds firmly during printing while peeling cleanly with tweezers/flush cutters afterward. |
| **Supports** | **`OFF`** | Dead-flat `Z = 0` back and `0°` domed relief slopes require zero supports. |
| **Fuzzy Skin** | **`OFF`** | Keep smooth to preserve fine fin contours. |

> **Tip (`0.20 mm` Nozzle Optional):** If you happen to swap to a `0.20 mm` Bambu A1 nozzle, use `0.06 mm` High Quality + Arachne + `3 mm` outer brim for razor-sharp miniature relief detail.
