#!/usr/bin/env python3
"""teak-menu.py — Parse the Compass Group JSON menu, filter by diet / menu
type / dessert preference, and print with role-appropriate pricing.

Reads the menu JSON from stdin.
Environment variables:
  TEAK_MODE            "today" | "tomorrow" | "week" | "raw"
  TEAK_SHOW_ALL        "true" | "false"
  TEAK_PREFS           space-separated diet codes, or "all"
  TEAK_MENU_TYPES      space-separated menu categories, or "all"
  TEAK_ROLE            "student" | "staff" | "visitor"
  TEAK_SHOW_DESSERT    "true" | "false"
  TEAK_LANG            "fi" | "sv" | "en"
  TEAK_SHOW_EMOJI      "true" | "false"
  TEAK_SHOW_TOOLTIPS   "true" | "false"
"""

import json
import os
import re
import sys
from datetime import date, datetime, timedelta


# ── ANSI helpers ──────────────────────────────────────────────────────────
BOLD = "\033[1m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
DIM = "\033[2m"
RESET = "\033[0m"


# ── multi-language keywords ───────────────────────────────────────────────
VEGAN_KW = ["vegaani", "vegaaninen", "vegansk", "vegan"]
VEGETARIAN_KW = ["kasvis", "vegetarisk", "vegetarian"]
DESSERT_KW = ["jälkiruoka", "efterrätt", "dessert"]

ROLE_KW: dict[str, tuple[str, str, str]] = {
    "fi": ("Opiskelija", "Henkilökunta", "Vierailija"),
    "sv": ("Studerande", "Personal", "Besökare"),
    "en": ("Student", "Staff", "Visitor"),
}

MENU_LABELS = {"vegan": "Vegan", "vegetarian": "Kasvis", "regular": "Lounas"}
ROLE_LABELS = {
    "fi": {"student": "Opiskelija", "staff": "Henkilökunta", "visitor": "Vierailija"},
    "sv": {"student": "Studerande", "staff": "Personal", "visitor": "Besökare"},
    "en": {"student": "Student", "staff": "Staff", "visitor": "Visitor"},
}


# ── dietary code helpers ──────────────────────────────────────────────────

def extract_codes(component: str) -> set[str]:
    flat = component.replace("\\n", " ").replace("\n", " ")
    last_open = flat.rfind("(")
    last_close = flat.rfind(")")
    if last_open == -1 or last_close == -1 or last_open > last_close:
        return set()
    inside = flat[last_open + 1 : last_close]
    return {c.strip().strip("\"'") for c in inside.split(",") if c.strip()}


def format_dish(component: str) -> tuple[str, str]:
    codes = extract_codes(component)
    codes_str = ", ".join(sorted(codes)) if codes else ""
    flat = component.replace("\\n", " ").replace("\n", " ")
    flat = re.sub(r"\s+", " ", flat).strip()
    display = re.sub(r"\s*\([^)]*\)\s*$", "", flat).strip()
    return display, codes_str


def is_compatible(component: str, required_codes: set[str]) -> bool:
    if not required_codes:
        return True
    return required_codes.issubset(extract_codes(component))


# ── menu-type classification ──────────────────────────────────────────────

def classify_menu(name: str) -> str:
    nl = name.lower()
    for kw in DESSERT_KW:
        if kw in nl:
            return "dessert"
    for kw in VEGAN_KW:
        if kw in nl:
            return "vegan"
    for kw in VEGETARIAN_KW:
        if kw in nl:
            return "vegetarian"
    return "regular"


def is_dessert_menu(name: str) -> bool:
    nl = name.lower()
    return any(kw in nl for kw in DESSERT_KW)


# ── price extraction ──────────────────────────────────────────────────────

def extract_price(price_str: str, role: str, lang: str = "fi") -> str:
    if not price_str:
        return ""
    keywords = ROLE_KW.get(lang, ROLE_KW["fi"])
    idx = {"student": 0, "staff": 1, "visitor": 2}.get(role, 0)
    keyword = keywords[idx]
    parts = re.split(r"\s*/\s*", price_str)
    for part in parts:
        if keyword in part:
            return part.strip()
    return price_str


# ── date helpers ──────────────────────────────────────────────────────────

def fmt_date(date_str: str, lang: str = "fi") -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    days = {
        "fi": ["Maanantai", "Tiistai", "Keskiviikko", "Torstai",
               "Perjantai", "Lauantai", "Sunnuntai"],
        "sv": ["Måndag", "Tisdag", "Onsdag", "Torsdag",
               "Fredag", "Lördag", "Söndag"],
        "en": ["Monday", "Tuesday", "Wednesday", "Thursday",
               "Friday", "Saturday", "Sunday"],
    }
    day_names = days.get(lang, days["fi"])
    return f"{day_names[dt.weekday()]} {dt.day}.{dt.month}.{dt.year}"


# ── main ──────────────────────────────────────────────────────────────────

def main() -> None:
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        print(f"\n  {BOLD}\033[31m✗  Failed to parse the menu response.{RESET}\n")
        sys.exit(1)
    if "error" in data:
        print(f"\n  {BOLD}\033[31m✗  {data['error']}{RESET}\n")
        sys.exit(1)

    mode = os.environ.get("TEAK_MODE", "today")
    show_all = os.environ.get("TEAK_SHOW_ALL", "false") == "true"
    lang = os.environ.get("TEAK_LANG", "fi")

    prefs_str = os.environ.get("TEAK_PREFS", "all")
    required_codes: set[str] = set()
    if prefs_str != "all" and not show_all:
        required_codes = set(prefs_str.split())

    menu_types_str = os.environ.get("TEAK_MENU_TYPES", "all")
    allowed_menu_types: set[str] = set()
    if menu_types_str != "all" and not show_all:
        allowed_menu_types = set(menu_types_str.split())

    show_dessert = os.environ.get("TEAK_SHOW_DESSERT", "true") == "true"
    if show_all:
        show_dessert = True

    role = os.environ.get("TEAK_ROLE", "student")

    show_emoji = os.environ.get("TEAK_SHOW_EMOJI", "true") == "true"
    show_tooltips = os.environ.get("TEAK_SHOW_TOOLTIPS", "true") == "true"

    E_THEATRE = "🎭  " if show_emoji else ""
    E_CALENDAR = "📅  " if show_emoji else ""
    E_FOOD = "🍽️  " if show_emoji else ""
    E_TIP = "💡  " if show_emoji else ""
    E_REFRESH = "⟳" if show_emoji else ""

    restaurant = data.get("RestaurantName", "Kookos")
    menus: list[dict] = data.get("MenusForDays", [])

    if mode == "raw":
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return

    today = date.today()
    target_dates: list[str] = []
    if mode == "today":
        target_dates = [today.isoformat()]
    elif mode == "tomorrow":
        target_dates = [(today + timedelta(days=1)).isoformat()]
    elif mode == "week":
        wd = today.weekday()
        if wd >= 5:
            monday = today + timedelta(days=(7 - wd))
        else:
            monday = today - timedelta(days=wd)
        for i in range(5):
            target_dates.append((monday + timedelta(days=i)).isoformat())

    print()
    print(f"{BOLD}{E_THEATRE}{restaurant}  ·  Haapaniemenkatu 6{RESET}")

    if show_tooltips:
        filters: list[str] = []
        if required_codes:
            filters.append(f"Diet: {', '.join(sorted(required_codes))}")
        if allowed_menu_types:
            labels = [MENU_LABELS.get(t, t) for t in sorted(allowed_menu_types)]
            filters.append(f"Menu: {', '.join(labels)}")
        if not show_dessert:
            filters.append("Desserts: hidden")
        if not show_all:
            rlabels = ROLE_LABELS.get(lang, ROLE_LABELS["fi"])
            filters.append(f"Price: {rlabels.get(role, role)}")
        if filters:
            print(f"{DIM}    {'  ·  '.join(filters)}{RESET}")
        print(
            f"{DIM}    {GREEN}{E_REFRESH} {DIM} Menu cached for 1 hour"
            f"  |  {DIM}teak-menu --help{RESET}"
        )

    any_found = False
    for target in target_dates:
        day_data = None
        for m in menus:
            if m.get("Date", "").startswith(target):
                day_data = m
                break
        if day_data is None:
            continue
        set_menus = day_data.get("SetMenus", [])
        if not set_menus:
            continue
        lunch_time = day_data.get("LunchTime") or "?"

        matching_menus: list[tuple[str, str, list[tuple[str, str]]]] = []
        for sm in set_menus:
            name = sm.get("Name", "")
            price = sm.get("Price", "")

            if is_dessert_menu(name):
                if not show_dessert:
                    continue
            else:
                if allowed_menu_types:
                    cat = classify_menu(name)
                    if cat not in allowed_menu_types:
                        continue

            components = sm.get("Components", [])
            filtered = [format_dish(c) for c in components if is_compatible(c, required_codes)]
            if not filtered:
                continue

            if not show_all:
                display_price = extract_price(price, role, lang)
            else:
                display_price = price

            matching_menus.append((name, display_price, filtered))

        if not matching_menus:
            continue
        any_found = True
        print()
        day_label = fmt_date(target, lang)
        print(f"{BOLD}{E_CALENDAR}{day_label}{RESET}")
        print(f"{DIM}    ⏰  Lunch: {lunch_time}{RESET}")
        print()
        for mname, mprice, dishes in matching_menus:
            print(f"  {BOLD}{mname}{RESET}")
            if mprice:
                print(f"  {DIM}{mprice}{RESET}")
            for dname, codes_str in dishes:
                print(f"    • {dname}")
                if codes_str:
                    print(f"      {DIM}({codes_str}){RESET}")
            print()

    if not any_found:
        print()
        print(f"{YELLOW}  {E_FOOD}No menu data found for the requested date(s).{RESET}")
        print()
        print("  Possible reasons:")
        print("    • The restaurant is closed today")
        print("    • The weekly menu hasn't been published yet")
        print("    • It's the weekend or a holiday")
        print("    • Your filter settings exclude everything — try --all")
        print()
    else:
        if show_tooltips:
            print(
                f"{DIM}  {E_TIP}Tip: run 'teak-menu --setup'"
                f" to change preferences.{RESET}"
            )
            print()


if __name__ == "__main__":
    main()
