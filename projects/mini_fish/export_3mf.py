#!/usr/bin/env python3
"""Package 3x 5.0 x 2.5 mm side-lying relief fish into a Bambu Lab A1 .3mf plate."""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from bambu_3mf_packager import ZERO_SUPPORT, pack_bambu_3mf

FILAMENTS = [
    {"id": 1, "name": "Coral / Basic PLA (3x Mini Fish)", "hex": "#EB4F29"},
]

FISH_OVERRIDES = {
    **ZERO_SUPPORT,
    "layer_height": "0.08",
    "wall_generator": "arachne",
    "wall_loops": "3",
    "outer_wall_speed": "45",
    "inner_wall_speed": "60",
    "sparse_infill_density": "15%",
    "brim_type": "outer_only",
    "brim_width": "4",
    "brim_object_gap": "0.12",
}

PART_SPECS = [
    {
        "name": "Mini_Fish_5x2.5mm",
        "stl": "mini_fish_single.stl",
        "extruder": 1,
        "overrides": FISH_OVERRIDES,
    },
]

# Place 3 copies 18 mm apart around the center of the 256 x 256 mm A1 bed
# (13 mm clear gap gives each tiny layer cooling time between hops + room for 4 mm brim)
PLATES = [
    {
        "plate_id": 1,
        "name": "P1_3x_Mini_Fish_5x2.5mm",
        "short_title": "Plate 1: 3x Side-Lying Relief Fish (5.0 x 2.5 x 1.5 mm)",
        "subtitle": "0.08 mm Extra Fine | Arachne | 4 mm Outer Brim | 45 mm/s Outer Wall | 0 Supports",
        "items": [
            ("Mini_Fish_5x2.5mm", 110.0, 128.0),
            ("Mini_Fish_5x2.5mm", 128.0, 128.0),
            ("Mini_Fish_5x2.5mm", 146.0, 128.0),
        ],
        "gap_mm": 10.0,
    },
]

PROJECT_SETTINGS_OVERRIDES = {
    "print_settings_id": "0.08mm Extra Fine @BBL A1",
    "layer_height": "0.08",
    "initial_layer_print_height": "0.16",
    "wall_generator": "arachne",
    "wall_loops": "3",
    "outer_wall_speed": "45",
    "inner_wall_speed": "60",
    "sparse_infill_density": "15%",
    "brim_type": "outer_only",
    "brim_width": "4",
    "brim_object_gap": "0.12",
}


def main() -> None:
    pack_bambu_3mf(
        namespace_tag="mini_fish.v1",
        title="Mini Side-Lying Relief Fish (3x, 5.0 x 2.5 x 1.5 mm) - Bambu Lab A1",
        subtitle="3x Copies Spaced 18 mm Apart | 0.08 mm Extra Fine | Arachne | 4 mm Brim | 0 Supports",
        filaments=FILAMENTS,
        part_specs=PART_SPECS,
        plate_defs=PLATES,
        parts_dir=PROJECT_DIR,
        out_3mf=os.path.join(PROJECT_DIR, "model.3mf"),
        out_sheet=os.path.join(PROJECT_DIR, "previews", "a1_plate_sheet.png"),
        project_settings_overrides=PROJECT_SETTINGS_OVERRIDES,
    )


if __name__ == "__main__":
    main()
