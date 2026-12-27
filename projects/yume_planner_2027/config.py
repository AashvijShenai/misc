"""Central configuration, smooth pastel palettes, typography, doodles & layout geometry for shvij planner v1.0."""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Brand & Directories
APP_NAME = "shvij planner"
APP_VERSION = "v1.0"
APP_FULL_TITLE = f"{APP_NAME} {APP_VERSION}"

ROOT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = ROOT_DIR / "assets"
OUTPUT_DIR = ROOT_DIR / "output"
PREVIEWS_DIR = ROOT_DIR / "previews"
OUTPUT_PDF = OUTPUT_DIR / "shvij_planner_v1.0.pdf"

YEAR = 2027

# 11-inch iPad Air Landscape (2360 x 1640 -> 1.439:1)
PAGE_W = 850.0
PAGE_H = 590.0

# Chrome & Safe Content Bounds (zero-overlap layout contract)
TOP_BAR_Y = PAGE_H - 28.0       # 562
TOP_BAR_H = 20.0
TOP_DIVIDER_Y = PAGE_H - 35.0   # 555

RIGHT_RAIL_X = PAGE_W - 27.0    # 823
RIGHT_RAIL_W = 23.0
RIGHT_RAIL_BOTTOM = 30.0
RIGHT_RAIL_TOP = 551.0

SECRET_BAR_Y = 5.0
SECRET_BAR_H = 17.0
SECRET_BAR_LEFT = 18.0
SECRET_BAR_RIGHT = 816.0
NUM_SECRET_SECTIONS = 14
PAGES_PER_SECRET = 3

CONTENT_LEFT = 22.0
CONTENT_RIGHT = 812.0
CONTENT_W = CONTENT_RIGHT - CONTENT_LEFT   # 790.0
CONTENT_BOTTOM = 30.0
CONTENT_TOP = 548.0
CONTENT_H = CONTENT_TOP - CONTENT_BOTTOM   # 518.0

# Tighter, neater Japanese techo grid pitch (~3.9mm physical on 11" iPad Air)
GRID_STEP = 14.5

# Smooth, Eye-Soothing Archival Pastel Paper Palette
PAPER_HEX = "#F7F5F0"
PAPER = HexColor(PAPER_HEX)
CARD_BG = HexColor("#FDFCF9")
CARD_TINT = HexColor("#F3F0E9")
INK = HexColor("#3A3733")          # Gentle warm charcoal (softer than harsh black)
INK_SOFT = HexColor("#57524C")
INK_MUTED = HexColor("#857F77")
INK_FAINT = HexColor("#B2ACA3")
LINE_STRONG = HexColor("#D8D2C8")
LINE_LIGHT = HexColor("#EAE5DC")
GRID_LINE = HexColor("#E7E2D8")
DOT_COLOR = HexColor("#C3BCB0")
WHITE = HexColor("#FFFFFF")

# Smooth Pastel Hub Accents
NEUTRAL_PRIMARY = HexColor("#6F8391")
NEUTRAL_SOFT = HexColor("#E5ECEF")
NEUTRAL_PALE = HexColor("#F2F6F8")

HEALTH_PRIMARY = HexColor("#6D9B84")
HEALTH_SOFT = HexColor("#E0EFE7")
HEALTH_PALE = HexColor("#F1F8F4")

TRIPS_PRIMARY = HexColor("#6893B0")
TRIPS_SOFT = HexColor("#DFECF4")
TRIPS_PALE = HexColor("#F0F6FA")

JOURNAL_PRIMARY = HexColor("#9E7F94")
JOURNAL_SOFT = HexColor("#EFE4EB")
JOURNAL_PALE = HexColor("#F8F2F6")

PROJECTS_PRIMARY = HexColor("#738294")
PROJECTS_SOFT = HexColor("#E5EAEF")
PROJECTS_PALE = HexColor("#F2F5F8")


@dataclass(frozen=True)
class MonthTheme:
    month: int
    abbr: str
    name: str
    primary_hex: str      # Soft readable dusty pastel (headers, borders, active tab)
    secondary_hex: str    # Harmonizing silky pastel
    soft_hex: str         # Airy pastel fill (inactive tabs, soft badges)
    pale_hex: str         # Whisper-light pastel card wash
    art_filename: str

    @property
    def primary(self) -> HexColor:
        return HexColor(self.primary_hex)

    @property
    def secondary(self) -> HexColor:
        return HexColor(self.secondary_hex)

    @property
    def soft(self) -> HexColor:
        return HexColor(self.soft_hex)

    @property
    def pale(self) -> HexColor:
        return HexColor(self.pale_hex)


# 12 Smooth, Dreamy Pastel Monthly Themes
MONTH_THEMES: Dict[int, MonthTheme] = {
    1:  MonthTheme(1,  "JAN", "January",   "#6E8EA8", "#91B0A8", "#E0EAF2", "#F2F6FA", "month_01_jan.png"),
    2:  MonthTheme(2,  "FEB", "February",  "#B48296", "#CCA0AE", "#F2E3E9", "#FAF2F5", "month_02_feb.png"),
    3:  MonthTheme(3,  "MAR", "March",     "#7BA184", "#A4BD98", "#E1EFE4", "#F2F8F3", "month_03_mar.png"),
    4:  MonthTheme(4,  "APR", "April",     "#C98C9B", "#B8A29C", "#F8E6EA", "#FDF4F6", "month_04_apr.png"),
    5:  MonthTheme(5,  "MAY", "May",       "#8E83B5", "#8EAE95", "#E9E6F5", "#F5F3FA", "month_05_may.png"),
    6:  MonthTheme(6,  "JUN", "June",      "#7297B5", "#82B0B0", "#E0ECF5", "#F1F7FB", "month_06_jun.png"),
    7:  MonthTheme(7,  "JUL", "July",      "#639BB8", "#D4B379", "#DCEEF6", "#EFF7FB", "month_07_jul.png"),
    8:  MonthTheme(8,  "AUG", "August",    "#98A167", "#D4B06E", "#EEF0DF", "#F8F9F0", "month_08_aug.png"),
    9:  MonthTheme(9,  "SEP", "September", "#C9886B", "#D6A774", "#F7E6DD", "#FCF4F0", "month_09_sep.png"),
    10: MonthTheme(10, "OCT", "October",   "#BF776B", "#D6B067", "#F5E2DF", "#FBF2F0", "month_10_oct.png"),
    11: MonthTheme(11, "NOV", "November",  "#9E816F", "#8DA182", "#EFE6E0", "#F8F3F0", "month_11_nov.png"),
    12: MonthTheme(12, "DEC", "December",  "#6B9486", "#BA7982", "#DFEDE8", "#F1F7F5", "month_12_dec.png"),
}


@dataclass(frozen=True)
class ProjectCategory:
    key: str
    label: str
    short: str
    count: int
    primary_hex: str
    soft_hex: str
    pale_hex: str
    subtitle: str
    doodle: str

    @property
    def primary(self) -> HexColor:
        return HexColor(self.primary_hex)

    @property
    def soft(self) -> HexColor:
        return HexColor(self.soft_hex)

    @property
    def pale(self) -> HexColor:
        return HexColor(self.pale_hex)


# 70 Project Workspaces (3D Printing 30, Electronics 10, Coding 10, Household 10, Website 10)
PROJECT_CATEGORIES: List[ProjectCategory] = [
    ProjectCategory("3d", "3D Printing", "3D PRINT", 30, "#C98463", "#F6E4DA", "#FCF4EF", "CAD · Slicer · Tolerances · Fit", "doodle_3dprint.png"),
    ProjectCategory("electronics", "Electronics", "ELECTRONICS", 10, "#6897A6", "#DFEEF2", "#F1F8FA", "BOM · Pinouts · Schematics · Bring-up", "doodle_electronics.png"),
    ProjectCategory("coding", "Coding", "CODING", 10, "#8184BA", "#E6E7F6", "#F4F4FB", "Architecture · MVP · Sprint · Debug", "doodle_coding.png"),
    ProjectCategory("household", "Household", "HOUSEHOLD", 10, "#7BA184", "#E1EFE4", "#F2F8F3", "Budget · Materials · Dimensions · Steps", "doodle_household.png"),
    ProjectCategory("website", "Website", "WEBSITE", 10, "#B48296", "#F2E3E9", "#FAF2F5", "Sitemap · Wireframes · Launch QA", "doodle_website.png"),
]
PROJECT_CAT_MAP: Dict[str, ProjectCategory] = {c.key: c for c in PROJECT_CATEGORIES}

NUM_TRIPS = 5
NUM_GOALS = 8
NUM_JOURNAL_LONG = 8

# 14 Soft Pastel Bottom Secret Bar Tones (fill, text)
SECRET_TAB_COLORS: List[Tuple[str, str]] = [
    ("#EBE6DC", "#756E61"),
    ("#E2ECF2", "#5D7A8C"),
    ("#F4E5DF", "#8F6B5D"),
    ("#E3EFE5", "#5D8065"),
    ("#F5E5EA", "#946A78"),
    ("#EAE7F5", "#6E6791"),
    ("#E1EFF0", "#598082"),
    ("#F3EEDF", "#877B58"),
    ("#F6E6DD", "#966E58"),
    ("#E5EFE1", "#65805B"),
    ("#EFE5EF", "#826582"),
    ("#E1EBF2", "#5D778C"),
    ("#F2ECE2", "#827864"),
    ("#E2EFEA", "#5B8073"),
]

# 24 Whimsical Joyful Doodles (rotated across daily spreads, weekly reviews & hubs so nothing repeats!)
ALL_DAILY_DOODLES: List[str] = [
    "doodle_barbell.png",
    "doodle_lettuce.png",
    "doodle_coffee.png",
    "doodle_running.png",
    "doodle_journal.png",
    "doodle_3dprint.png",
    "doodle_stretching.png",
    "doodle_bicycle.png",
    "doodle_reading.png",
    "doodle_coding.png",
    "doodle_water.png",
    "doodle_mealprep.png",
    "doodle_music.png",
    "doodle_gardening.png",
    "doodle_electronics.png",
    "doodle_sleeping.png",
    "doodle_picnic.png",
    "doodle_travel.png",
    "doodle_umbrella.png",
    "doodle_household.png",
    "doodle_website.png",
    "doodle_labs.png",
    "doodle_packing.png",
    "doodle_celebrate.png",
]

# Font registration names
FONT_SERIF = "NotoSerifDisplay"
FONT_SERIF_BOLD = "NotoSerifDisplay-Bold"
FONT_SERIF_ITALIC = "NotoSerifDisplay-Italic"
FONT_SANS = "Lato"
FONT_SANS_LIGHT = "Lato-Light"
FONT_SANS_MED = "Lato-Medium"
FONT_SANS_SEMI = "Lato-Semibold"
FONT_SANS_BOLD = "Lato-Bold"
FONT_SANS_ITALIC = "Lato-Italic"

_FONTS_REGISTERED = False


def register_fonts() -> None:
    """Register crisp system TTF fonts once per process."""
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return

    font_files = {
        FONT_SERIF: "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Regular.ttf",
        FONT_SERIF_BOLD: "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf",
        FONT_SERIF_ITALIC: "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Italic.ttf",
        FONT_SANS: "/usr/share/fonts/truetype/lato/Lato-Regular.ttf",
        FONT_SANS_LIGHT: "/usr/share/fonts/truetype/lato/Lato-Light.ttf",
        FONT_SANS_MED: "/usr/share/fonts/truetype/lato/Lato-Medium.ttf",
        FONT_SANS_SEMI: "/usr/share/fonts/truetype/lato/Lato-Semibold.ttf",
        FONT_SANS_BOLD: "/usr/share/fonts/truetype/lato/Lato-Bold.ttf",
        FONT_SANS_ITALIC: "/usr/share/fonts/truetype/lato/Lato-Italic.ttf",
    }
    for name, path in font_files.items():
        pdfmetrics.registerFont(TTFont(name, path))
    _FONTS_REGISTERED = True
