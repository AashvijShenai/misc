#!/usr/bin/env python3
"""Export Bambu Lab A1 native 3-plate `.3mf` project for `projects/pebbles/shells/golden_snitch/`."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Matte Dark Walnut / Charcoal PLA (Octagon Base)", "hex": "#3B322C"},
    {"id": 2, "name": "Natural / Translucent White PLA (Frosted Diffuser)", "hex": "#F4F2EC"},
    {"id": 3, "name": "Silk Gold PLA (Golden Snitch & S-Wave Wings)", "hex": "#E2B447"},
]

BASE_OVERRIDES = {
    **ZERO_SUPPORT,
    "layer_height": "0.20",
    "wall_loops": "3",
    "wall_generator": "arachne",
    "sparse_infill_density": "10%",
    "outer_wall_speed": "150",
}

DIFFUSER_OVERRIDES = {
    **ZERO_SUPPORT,
    "layer_height": "0.20",
    "wall_loops": "2",
    "wall_generator": "arachne",
    "sparse_infill_density": "100%",
    "sparse_infill_pattern": "rectilinear",
    "bottom_shell_layers": "2",
    "top_shell_layers": "2",
    "outer_wall_speed": "120",
}

SNITCH_ORB_OVERRIDES = {
    **ZERO_SUPPORT,
    "layer_height": "0.12",
    "wall_loops": "2",
    "wall_generator": "arachne",
    "sparse_infill_density": "10%",
    "outer_wall_speed": "60",  # Slow outer wall keeps Silk Gold glossy & metallic!
}

SNITCH_WING_OVERRIDES = {
    "enable_support": "1",
    "support_type": "normal(auto)",
    "support_style": "snug",
    "support_on_build_plate_only": "1",
    "support_threshold_angle": "35",
    "support_top_z_distance": "0.16",
    "support_interface_top_layers": "2",
    "support_interface_spacing": "0.15",
    "support_interface_pattern": "concentric",
    "layer_height": "0.12",
    "wall_loops": "3",
    "wall_generator": "arachne",
    "sparse_infill_density": "100%",
    "sparse_infill_pattern": "rectilinear",
    "outer_wall_speed": "60",  # Glossy Silk Gold finish on both sculpted sides!
    "brim_type": "outer_only",
    "brim_width": "8",
}

PART_SPECS = [
    {"name": "Top_Deck_FaceDown",   "stl": "top_deck.stl",           "extruder": 1, "overrides": BASE_OVERRIDES},
    {"name": "Base_Plinth",         "stl": "base_plinth.stl",        "extruder": 1, "overrides": BASE_OVERRIDES},
    {"name": "Halo_Cup_Diffuser",   "stl": "halo_cup_diffuser.stl",  "extruder": 2, "overrides": DIFFUSER_OVERRIDES},
    {"name": "Snitch_Top_Half",     "stl": "snitch_top_half.stl",    "extruder": 3, "overrides": SNITCH_ORB_OVERRIDES},
    {"name": "Snitch_Bottom_Half",  "stl": "snitch_bottom_half.stl", "extruder": 3, "overrides": SNITCH_ORB_OVERRIDES},
    {
        "name": "Snitch_Align_Ring",
        "stl": "snitch_align_ring.stl",
        "extruder": 3,
        "overrides": {**SNITCH_ORB_OVERRIDES, "sparse_infill_density": "100%"},
    },
    {"name": "Wing_Right_SWave",    "stl": "wing_right.stl",         "extruder": 3, "overrides": SNITCH_WING_OVERRIDES},
    {"name": "Wing_Left_SWave",     "stl": "wing_left.stl",          "extruder": 3, "overrides": SNITCH_WING_OVERRIDES},
]

PLATES = [
    {
        "plate_id": 1,
        "name": "P1_Dark_Octagon_Base",
        "short_title": "Plate 1: Slim Octagon Base",
        "subtitle": "Matte Walnut/Charcoal | 0.20 mm | 3 Walls | 0 Supports",
        "auto_items": ["Top_Deck_FaceDown", "Base_Plinth"],
    },
    {
        "plate_id": 2,
        "name": "P2_Frosted_Diffuser",
        "short_title": "Plate 2: Frosted Halo Diffuser",
        "subtitle": "Natural/White PLA | 0.20 mm | 100% | 0.40 mm Halo | 0 Supports",
        "auto_items": ["Halo_Cup_Diffuser"],
    },
    {
        "plate_id": 3,
        "name": "P3_Golden_Snitch_Silk_Gold",
        "short_title": "Plate 3: Golden Snitch & Wings",
        "subtitle": "Silk Gold PLA | 0.12 mm | 60 mm/s | 100% Solid | Snug Spine Supports",
        "auto_items": ["Snitch_Top_Half", "Snitch_Bottom_Half", "Snitch_Align_Ring", "Wing_Right_SWave", "Wing_Left_SWave"],
    },
]


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="pebbles.golden_snitch.v14",
        title="Pebbles — Golden Snitch Edition (Slim Octagon + S-Wave Wings) — Bambu A1",
        subtitle="3 Plates (94.2 mm Octagon + Frosted Diffuser + Silk Gold Snitch) | Soldered-Only",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "golden_snitch_a1_plates.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_3mf_plates_sheet.png"),
    )


if __name__ == "__main__":
    main()
