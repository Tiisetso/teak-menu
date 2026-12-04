# teak-menu

Check today's lunch at **Kookos** — the student restaurant at Teatterikorkeakoulu
(Haapaniemenkatu 6, Helsinki), right next to Hive.

Fetches the menu from the Compass Group / Food&Co JSON API, then filters it by
your dietary requirements, preferred menu types, price tier, and language.
Runs as a single CLI command.

## Quick start

```bash
# Clone and run
git clone https://github.com/Tiisetso/teak-menu.git
cd teak-menu
./teak-menu
```

The first run walks you through a **7‑step setup wizard**.  After that every
invocation shows today's lunch, filtered to your preferences.

```bash
./teak-menu              # today, filtered
./teak-menu --week       # Mon–Fri
./teak-menu --tomorrow   # tomorrow
./teak-menu --all        # bypass all filters, show full prices
./teak-menu --setup      # re-run the wizard
./teak-menu --raw        # dump the raw API JSON
./teak-menu --help       # usage
```

## Setup wizard

| Step | What you choose |
|------|-----------------|
| 1/7  | Dietary restrictions — L (lactose-free), M (milk-free), G (gluten-free), Veg (vegan), ILM (no garlic), or none |
| 2/7  | Menu types — vegan, vegetarian, regular (meat/fish), or all |
| 3/7  | Price role — student, staff, or visitor |
| 4/7  | Dessert — show or hide Jälkiruoka |
| 5/7  | Language — Finnish, Swedish, or English |
| 6/7  | Emoji — show or hide decorative symbols |
| 7/7  | Tooltips — show or hide filter summary, cache line, and bottom tip |

Preferences are saved to `~/.config/teak-menu/preferences`.

## Example output

```
🎭  Kookos  ·  Haapaniemenkatu 6
    Diet: G, L  ·  Menu: Vegan  ·  Price: Opiskelija
    ⟳  Menu cached for 1 hour  |  teak-menu --help

📅  Perjantai 4.12.2026
    ⏰  Lunch: 10:30–14:30

  Vegaaninen lounas
  Opiskelija 2,50 €
    • Mausteista kasvispataa
      (*, A, G, ILM, L, M, Veg)
    • Tummaa riisiä
      (*, G, L, M, Veg)

  Jälkiruoka
  0,70 €
    • Mangovaahtoa
      (A, G, L, M, Veg)

  💡  Tip: run 'teak-menu --setup' to change preferences.
```

## Requirements

- **python3** — JSON parsing and filtering
- **curl** or **wget** — API fetching
- Bash (the default shell on macOS and most Linux distributions)

## How it works

1. `teak-menu` (bash wrapper) reads your preferences from
   `~/.config/teak-menu/preferences`, fetches the menu JSON from the
   Compass Group API (`costNumber=3067`, which is Kookos), and caches it
   for one hour in `~/.cache/teak-menu/`.

2. `teak-menu.py` (Python helper) parses the JSON, classifies each
   SetMenu by type (vegan / vegetarian / regular / dessert), filters
   individual dishes by dietary codes, extracts the price for your role,
   localises weekday names, and prints the result.

3. The setup wizard builds the config file line by line.  Old config
   formats are auto-detected and migrated.

## Dietary codes

The restaurant marks each dish with a trailing parenthetical, e.g.
`(*, G, L, M, Veg)`.  A dish is shown only when it carries **all** of the
codes you selected during setup.

| Code | Meaning |
|------|---------|
| L    | Lactose-free (Laktoositon) |
| M    | Milk-free (Maidoton) |
| G    | Gluten-free (Gluteeniton) |
| Veg  | Vegan (Vegaani) |
| ILM  | No garlic (Ilman valkosipulia) |
| *    | Contains additives / preservatives (informational) |
| A    | Contains allergens (informational) |

## Languages

The menu can be displayed in Finnish, Swedish, or English.  The language
choice affects the API query, so dish names, menu categories, role labels,
and weekday names all appear in the selected language.  Multi-language
keyword lists ensure that classification (`vegan` ↔ `vegaaninen` ↔
`vegansk`, etc.) still works correctly.
