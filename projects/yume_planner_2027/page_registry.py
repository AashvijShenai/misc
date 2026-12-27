"""Two-pass symbolic page registry with 2-day landscape daily spreads and exact 2027 week mapping."""

import calendar
import datetime
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from config import (
    APP_FULL_TITLE,
    NUM_GOALS,
    NUM_JOURNAL_LONG,
    NUM_SECRET_SECTIONS,
    NUM_TRIPS,
    PAGES_PER_SECRET,
    PROJECT_CATEGORIES,
    YEAR,
)


@dataclass
class WeekInfo:
    index: int                # 1..53
    label: str                # "W01" .. "W53"
    start_date: datetime.date
    end_date: datetime.date
    primary_month: int
    days: List[datetime.date]


@dataclass
class DaySpread:
    index: int                            # 1..183
    key: str                              # "day_spread:001" .. "day_spread:183"
    left_date: datetime.date
    right_date: Optional[datetime.date]   # None on Dec 31 (paired with Year-End Notes)


def build_2027_weeks() -> Tuple[List[WeekInfo], Dict[datetime.date, int]]:
    """Build Monday-start weeks covering Jan 1 .. Dec 31 of YEAR cleanly."""
    weeks: List[WeekInfo] = []
    date_to_week: Dict[datetime.date, int] = {}

    d = datetime.date(YEAR, 1, 1)
    end_of_year = datetime.date(YEAR, 12, 31)
    idx = 1

    while d <= end_of_year:
        days: List[datetime.date] = []
        while d <= end_of_year:
            days.append(d)
            if d.weekday() == 6:
                d += datetime.timedelta(days=1)
                break
            d += datetime.timedelta(days=1)

        month_counts: Dict[int, int] = {}
        for day in days:
            month_counts[day.month] = month_counts.get(day.month, 0) + 1
        primary_month = max(month_counts.items(), key=lambda kv: (kv[1], kv[0]))[0]

        w = WeekInfo(
            index=idx,
            label=f"W{idx:02d}",
            start_date=days[0],
            end_date=days[-1],
            primary_month=primary_month,
            days=days,
        )
        weeks.append(w)
        for day in days:
            date_to_week[day] = idx
        idx += 1

    return weeks, date_to_week


def build_day_spreads() -> List[DaySpread]:
    """Pair all 365 days of YEAR into 183 crisp 2-day landscape spreads."""
    all_days: List[datetime.date] = []
    d = datetime.date(YEAR, 1, 1)
    end = datetime.date(YEAR, 12, 31)
    while d <= end:
        all_days.append(d)
        d += datetime.timedelta(days=1)

    spreads: List[DaySpread] = []
    for i in range(0, len(all_days), 2):
        idx = i // 2 + 1
        left = all_days[i]
        right = all_days[i + 1] if i + 1 < len(all_days) else None
        spreads.append(DaySpread(index=idx, key=f"day_spread:{idx:03d}", left_date=left, right_date=right))
    return spreads


@dataclass
class PageSpec:
    key: str
    title: str
    outline_group: Optional[str] = None
    outline_level: int = 0
    page_num: int = 0  # 1-indexed once registered


class PageRegistry:
    """Assigns symbolic page keys (plus day aliases) to exact 1-based page numbers."""

    def __init__(self) -> None:
        self.pages: List[PageSpec] = []
        self.key_to_page: Dict[str, int] = {}
        self.aliases: Dict[str, str] = {}  # e.g. "day:2027-01-01" -> "day_spread:001"
        self.weeks, self.date_to_week = build_2027_weeks()
        self.week_by_index: Dict[int, WeekInfo] = {w.index: w for w in self.weeks}
        self.day_spreads: List[DaySpread] = build_day_spreads()
        self._register_all()

    def add(self, key: str, title: str, outline_group: Optional[str] = None, outline_level: int = 0) -> None:
        if key in self.key_to_page:
            raise ValueError(f"Duplicate page key: {key}")
        page_num = len(self.pages) + 1
        spec = PageSpec(key=key, title=title, outline_group=outline_group, outline_level=outline_level, page_num=page_num)
        self.pages.append(spec)
        self.key_to_page[key] = page_num

    def resolve_key(self, key: str) -> str:
        return self.aliases.get(key, key)

    def dest(self, key: str) -> str:
        """Return validated PDF named destination string for a symbolic page key or day alias."""
        canonical = self.resolve_key(key)
        if canonical not in self.key_to_page:
            raise KeyError(f"Unknown page key referenced in link: {key}")
        return f"dest_{canonical}"

    def page_number(self, key: str) -> int:
        canonical = self.resolve_key(key)
        if canonical not in self.key_to_page:
            raise KeyError(f"Unknown page key: {key}")
        return self.key_to_page[canonical]

    def week_for_date(self, d: datetime.date) -> WeekInfo:
        return self.week_by_index[self.date_to_week[d]]

    def _register_all(self) -> None:
        # 1. Cover, Master Index & Yearly
        self.add("cover", f"{APP_FULL_TITLE} ({YEAR})", outline_group="Root", outline_level=0)
        self.add("index", "Master Index", outline_group="Root", outline_level=0)
        self.add("guide", "Quick Guide & Pastel Palette", outline_group="Root", outline_level=1)
        self.add("yearly", f"{YEAR} Yearly Overview", outline_group="Yearly", outline_level=0)
        self.add("yearly_goals", "Yearly Goals & Intentions", outline_group="Yearly", outline_level=1)
        for g in range(1, NUM_GOALS + 1):
            self.add(f"goal:{g:02d}", f"Goal #{g:02d} Breakout", outline_group="Yearly", outline_level=2)
        self.add("year_review", "Year in Review & Balance Wheel", outline_group="Yearly", outline_level=1)

        # 2. Monthly Views (12)
        for m in range(1, 13):
            mname = calendar.month_name[m]
            self.add(f"month:{m:02d}", f"{mname} {YEAR}", outline_group="Months", outline_level=1)

        # 3. Weekly Reviews (53)
        for w in self.weeks:
            span = f"{w.start_date.strftime('%b %d')}–{w.end_date.strftime('%b %d')}"
            self.add(f"week:{w.index:02d}", f"Weekly Review {w.label} ({span})", outline_group="Weekly Reviews", outline_level=1)

        # 4. Daily Views (183 crisp 2-day landscape spreads; every ISO date aliased cleanly!)
        for sp in self.day_spreads:
            if sp.right_date is not None:
                title = f"{sp.left_date.strftime('%d %b')} & {sp.right_date.strftime('%d %b %Y')}"
            else:
                title = f"{sp.left_date.strftime('%d %b %Y')} & Year-End"
            self.add(sp.key, title)
            self.aliases[f"day:{sp.left_date.isoformat()}"] = sp.key
            if sp.right_date is not None:
                self.aliases[f"day:{sp.right_date.isoformat()}"] = sp.key

        # 5. Projects Hub (Master + Kanban + Category Indexes + 70 Workspaces x 2p)
        self.add("projects", "Projects Hub", outline_group="Projects", outline_level=0)
        self.add("projects_kanban", "Active Projects Kanban", outline_group="Projects", outline_level=1)
        for cat in PROJECT_CATEGORIES:
            pages_needed = 2 if cat.count > 15 else 1
            for ip in range(1, pages_needed + 1):
                suffix = f" ({ip}/{pages_needed})" if pages_needed > 1 else ""
                self.add(
                    f"proj_idx:{cat.key}:{ip}",
                    f"{cat.label} Index{suffix}",
                    outline_group="Projects",
                    outline_level=1,
                )
        for cat in PROJECT_CATEGORIES:
            for n in range(1, cat.count + 1):
                self.add(f"proj:{cat.key}:{n:02d}:p1", f"{cat.label} #{n:02d} Overview")
                self.add(f"proj:{cat.key}:{n:02d}:p2", f"{cat.label} #{n:02d} Build Log")

        # 6. Health, Nutrition & Blood Work Hub
        self.add("health", "Health & Nutrition Hub", outline_group="Health & Nutrition", outline_level=0)
        self.add("health_blood", "Blood Work & Biomarkers", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_fitness", "Fitness Goals & PRs", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_split", "Workout Split & Routine", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_habits:1", "Yearly Habit & Workout Grid (Jan–Jun)", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_habits:2", "Yearly Habit & Workout Grid (Jul–Dec)", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_nutrition", "Nutrition Targets & Supplements", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_mealprep", "Weekly Meal Prep & Rotation", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_groceries", "Core Grocery Staples & Pantry", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_recipes:1", "Go-To Healthy Recipes (1/2)", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_recipes:2", "Go-To Healthy Recipes (2/2)", outline_group="Health & Nutrition", outline_level=1)
        for q in range(1, 5):
            self.add(f"health_q:{q}", f"Q{q} Health, Sleep & Nutrition Review", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_notes:1", "Health & Medical Notes (1/2)", outline_group="Health & Nutrition", outline_level=1)
        self.add("health_notes:2", "Health & Medical Notes (2/2)", outline_group="Health & Nutrition", outline_level=1)

        # 7. Trip Planner Section (Index + 5 Trips x 5 pages)
        self.add("trips", "Trips Master Index", outline_group="Trip Planner", outline_level=0)
        for t in range(1, NUM_TRIPS + 1):
            self.add(f"trip:{t:02d}:1", f"Trip {t:02d} — Overview & Cellular", outline_group="Trip Planner", outline_level=1)
            self.add(f"trip:{t:02d}:2", f"Trip {t:02d} — Booking Timeline & Tasks")
            self.add(f"trip:{t:02d}:3", f"Trip {t:02d} — Budget & Currencies")
            self.add(f"trip:{t:02d}:4", f"Trip {t:02d} — Day-by-Day Itinerary")
            self.add(f"trip:{t:02d}:5", f"Trip {t:02d} — Packing & Pre-Flight")

        # 8. Journalling Vault
        self.add("journal", "Journal Vault & Monthly Highlights", outline_group="Journal Vault", outline_level=0)
        self.add("journal_lessons", "Lessons & Reflections of 2027", outline_group="Journal Vault", outline_level=1)
        for j in range(1, NUM_JOURNAL_LONG + 1):
            self.add(f"journal_long:{j:02d}", f"Long-Form Journal #{j:02d}")

        # 9. Bottom Secret Bar Plain Canvases (14 x 3 pages)
        for s in range(1, NUM_SECRET_SECTIONS + 1):
            for p in range(1, PAGES_PER_SECRET + 1):
                og = "Secret Bar" if p == 1 else None
                self.add(f"secret:{s:02d}:p{p}", f"Secret #{s:02d} (Page {p})", outline_group=og, outline_level=1)

        # 10. Lean Template Closet (6 pages)
        self.add("templates", "Template Closet — Index", outline_group="Templates", outline_level=0)
        self.add("tpl:grid", "Template — Square Grid")
        self.add("tpl:dots", "Template — Dot Grid")
        self.add("tpl:daily_blank", "Template — 2-Day 60/40 Blank")
        self.add("tpl:project_blank", "Template — Extra Project Sheet")
        self.add("tpl:checklist", "Template — Checklist & Tracker")
