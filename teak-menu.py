#!/usr/bin/env python3
"""teak-menu.py — Parse the Compass Group JSON menu, filter by diet, and print.

Reads the menu JSON from stdin.
Expects these environment variables:
  TEAK_MODE      "today" | "tomorrow" | "week" | "raw"
  TEAK_SHOW_ALL  "true" | "false"
  TEAK_PREFS     space-separated diet codes, or "all"
"""

import json
import os
import re
import sys
from datetime import date, datetime, timedelta

BOLD = "\033[1m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
DIM = "\033[2m"
RESET = "\033[0m"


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


def fmt_date(date_str: str) -> str:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    days_fi = ["Maanantai", "Tiistai", "Keskiviikko", "Torstai",
               "Perjantai", "Lauantai", "Sunnuntai"]
    return f"{days_fi[dt.weekday()]} {dt.day}.{dt.month}.{dt.year}"


def main() -> None:
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        print(f"\n  {BOLD}\033[31mFailed to parse the menu response.{RESET}\n")
        sys.exit(1)
    if "error" in data:
        print(f"\n  {BOLD}\033[31m{data['error']}{RESET}\n")
        sys.exit(1)

    mode = os.environ.get("TEAK_MODE", "today")
    show_all = os.environ.get("TEAK_SHOW_ALL", "false") == "true"
    prefs_str = os.environ.get("TEAK_PREFS", "all")
    required_codes: set[str] = set()
    if prefs_str != "all" and not show_all:
        required_codes = set(prefs_str.split())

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
    print(f"{BOLD}🎭  {restaurant}  ·  Haapaniemenkatu 6{RESET}")
    if required_codes:
        print(f"{DIM}    Diet: {', '.join(sorted(required_codes))}{RESET}")
    print(f"{DIM}    {GREEN}⟳{DIM}  Menu cached for 1 hour  |  {DIM}teak-menu --help{RESET}")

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
            components = sm.get("Components", [])
            filtered = [format_dish(c) for c in components if is_compatible(c, required_codes)]
            if filtered:
                matching_menus.append((name, price, filtered))

        if not matching_menus:
            continue
        any_found = True
        print()
        print(f"{BOLD}📅  {fmt_date(target)}{RESET}")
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
        print(f"{YELLOW}  🍽️  No menu data found for the requested date(s).{RESET}")
        print()
        print("  Possible reasons:")
        print("    • The restaurant is closed today")
        print("    • The weekly menu hasn't been published yet")
        print("    • It's the weekend or a holiday")
        print()
    else:
        print(f"{DIM}  💡  Tip: run 'teak-menu --setup' to change dietary preferences.{RESET}")
        print()

if __name__ == "__main__":
    main()
