# Project Log: Mini Side-Lying Relief Fish (`mini_fish`)

## 1. Goal & Requirements
- **Purpose**: Ultra-miniature basic side-lying relief fish (`3×` copies per print) with clean sculpted fins and forked tail, tuned for reliable support-free FDM printing at millimeter scale on the Bambu Lab A1.
- **Target Envelope**: **`5.00 mm` (L) × `2.50 mm` (W) × `1.50 mm` (H)** per fish.
- **Form Factor**: Side-lying 3D bas-relief with a dead-flat `Z = 0.00 mm` print-bed back, plump domed body flank, asymmetric side-profile dorsal (`+Y`) and ventral (`-Y`) fins, flared forked caudal tail fin, and subtle low-flank swept pectoral fin. No micro-surface details (eyes/scales omitted for clean `0.40 mm` nozzle resolution).
- **Target Printer**: Bambu Lab A1 (`256 × 256 × 256 mm` Textured PEI plate, `0.40 mm` nozzle, `0.42 mm` line width).
- **Target Material**: PLA (any solid basic or matte PLA).
- **Maker's Mark**: Explicitly waived by user (`5.0 × 2.5 mm` envelope is smaller than the canonical logo's minimum printable footprint).

---

## 2. Component Breakdown & Deliverables
| File | Dimensions (`X × Y × Z`) | Triangles | Volume | Role |
| :--- | :--- | ---: | ---: | :--- |
| [`build_mini_fish.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/build_mini_fish.py) | Parametric source | — | — | Canonical Blender Python (`bpy`) generator, watertight auditor, and close-up trio studio renderer. |
| [`export_3mf.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/export_3mf.py) | Plate packager | — | — | Packages `3×` copies spaced `18.0 mm` apart on Bambu A1 Plate 1 via `tools/bambu_3mf_packager.py`. |
| [`model.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/model.3mf) | 1 Bambu A1 Plate (`3×` fish) | `6,580` / fish | `0.07 MiB` | **Preferred Slicer Project (Git-tracked)** — `3×` `Mini_Fish_5x2.5mm` centered at `(110, 128)`, `(128, 128)`, `(146, 128)` mm (`13.0 mm` gap, `107.5 mm` margin). |
| [`PRINT_SETTINGS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/PRINT_SETTINGS.md) | — | — | — | Exact manual Bambu Studio settings (`0.08 mm` Extra Fine, Arachne, slow outer walls, `4 mm` outer brim). |
| [`previews/studio_trio.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/previews/studio_trio.png) | `1200 × 850` | — | — | High-resolution close-up Cycles studio render of `3×` fish on a calibrated `1 mm / 5 mm` reference grid. |
| [`previews/diagnostic_views.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/previews/diagnostic_views.png) | `1600 × 1200` | — | — | 4-view orthographic + isometric diagnostic sheet (`Isometric`, `Top`, `Front`, `Right`). |
| [`previews/a1_plate_sheet.png`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/previews/a1_plate_sheet.png) | Plate preview | — | — | Bambu Lab A1 `256 × 256 mm` plate layout contact sheet showing the `3×` spaced instances. |

---

## 3. Parametric Design Variables & Printability Engineering ([`build_mini_fish.py`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/build_mini_fish.py))
| Parameter | Value | Engineering Rationale |
| :--- | :--- | :--- |
| `TARGET_LENGTH_MM × WIDTH × HEIGHT` | `5.00 × 2.50 × 1.50 mm` | Exact user-requested envelope; `1.50 mm` relief height gives strong 3D dome across `17` layers (`0.16 mm` first + `0.08 mm` upper). |
| `BODY_HALF_Y_NECK` (`× 2`) | `0.88 mm` | Reinforced tail peduncle (`> 2 × 0.42 mm` line width) so Arachne slices a continuous neck that resists snapping. |
| `BODY_Y_OFFSET` | `-0.14 mm` | Shifts body slightly ventral so the upper dorsal fin sweeps prominently taller than the smaller ventral fin while hitting exact `2.50 mm` span. |
| `SKIRT_HEIGHT_MM` | `0.28 mm` | Crisp vertical perimeter skirt above `Z = 0` before the dome curves smoothly inward (`0°` overhangs, `Supports = OFF`). |
| `TAIL / DORSAL / VENTRAL_FIN_Z` | `0.76 / 0.78 / 0.72 mm` | Sculpted lower than the `1.50 mm` body flank with `0.26–0.30 mm` rounded top bevels for clear 3D relief separation. |
| `TRIO_SPACING_MM` | `18.0 mm` (`13.0 mm` gap) | Gives each `8 mm³` fish inter-layer cooling time while the toolhead moves between copies and room for `4 mm` outer brims. |

---

## 4. Verification & Geometry Audit
- **Watertight 2-Manifold Audit (`bmesh` + `tools/mesh_audit.py`)**:
  - Envelope: **`5.000 × 2.500 × 1.500 mm`** (`PASS`)
  - Mesh topology: **`6,580` triangles / `3,292` vertices**, **`0` non-manifold edges**, **`0` non-manifold vertices** (`100% WATERTIGHT PASS`)
  - Volume: **`7.855 mm³`** per fish (**`23.566 mm³`** for all `3×` copies, `< 0.1 g` PLA)
  - `Z = 0` PEI bed contact area: **`8.065 mm²`** per fish (`Supports = OFF`)
- **Bambu Lab A1 `.3mf` Plate Audit (`tools/bambu_3mf_packager.py`)**:
  - [`model.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/model.3mf) (`0.07 MiB`): `1` plate, `1` unique mesh, **`3` instances**, min bed margin **`107.5 mm`**, min inter-part gap **`13.0 mm`** (zero collisions, exact `Z = 0` seating).

---

## 5. Current Status & Iteration Log

### Iteration 1.0 — Initial 5.0 × 2.5 mm Side-Lying Relief Fish (`2026-12-30`)
- **Status**: **MODELED, AUDITED, PACKAGED & RENDERED — READY FOR SLICING / PRINT**.
- **Changes Made**:
  - Built parametric Blender Python generator (`build_mini_fish.py`) using a smooth organic body loft, rounded dual-lobe forked caudal tail, asymmetric dorsal and ventral fins, and subtle low-flank swept pectoral fin fused via `EXACT` Boolean union and clipped cleanly at `Z = 0`.
  - Refined body-to-tail peduncle transition (`BODY_X_START = 1.12 mm`, `BODY_Z_START = 0.68 mm`) to eliminate the rear ridge step, shifted `BODY_Y_OFFSET = -0.14 mm` for natural dorsal/ventral side-profile asymmetry, lowered pectoral fin onto the lower-front flank, and softened fin bevels (`0.26–0.30 mm`, `7` segments).
  - Packaged `3×` spaced copies into `model.3mf` with `0.08 mm` Extra Fine + Arachne + `4 mm` outer brim overrides and generated `studio_trio.png`, `diagnostic_views.png`, and `a1_plate_sheet.png`.
- **Next Steps**:
  - Open [`model.3mf`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/model.3mf) in Bambu Studio, confirm the settings in [`PRINT_SETTINGS.md`](file:///usr/local/google/home/aashvij/playground/3d/projects/mini_fish/PRINT_SETTINGS.md) (especially **Arachne** and **Outer Brim**), preview the sliced toolpaths for the tail lobes/peduncle, and print.
