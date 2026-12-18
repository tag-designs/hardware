#!/usr/bin/env python3
"""Publish the order database as data: docs/src/data/orders.json and orders.csv.

BoardDesigns/orders.toml is the only home of the orders (decision 0014 on the
project site). This writes it out for the hardware site, which renders its
Orders page from orders.json, and publishes both files at
/hardware/data/orders.json and /hardware/data/orders.csv. The CSV has one row
per order, for a spreadsheet; its substitutions column summarises each one.

Orders are sorted by date ordered, then id. Pure Python, no KiCad.

  python3 BoardDesigns/kicad-helpers/order_data.py           # write both
  python3 BoardDesigns/kicad-helpers/order_data.py --check   # fail if stale

Run it after changing orders.toml; the documentation workflow runs --check.
check_orders.py checks the orders themselves.

Exit status: 0 written or current, 1 stale or unreadable.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORDERS = ROOT / "BoardDesigns/orders.toml"
OUT = ROOT / "docs/src/data"
JSON_OUT = OUT / "orders.json"
CSV_OUT = OUT / "orders.csv"
DESIGN_URL = "https://github.com/tag-designs/hardware/tree/main/BoardDesigns/"

COLUMNS = [
    "id", "fab", "fab_order", "fab_project", "group", "design", "release",
    "source", "evidence", "uncertain", "board_text", "ordered", "shipped", "received", "quantity", "assembled",
    "assembled_quantity", "received_quantity", "layers", "thickness_mm",
    "finish", "mask", "silk", "thickness_note", "substitutions", "note",
]


def substitution_text(sub: dict) -> str:
    """One substitution in a line: refs: design -> fitted (who, how sure)."""
    sure = "certain" if sub.get("certain") else "approved"
    fitted = " or ".join(sub.get("fitted", []))
    return (f"{' '.join(sub.get('refs', []))}: {sub.get('design_mpn', '')} -> {fitted} "
            f"({sub.get('chosen_by', '')}, {sure})")


def build() -> dict:
    data = tomllib.loads(ORDERS.read_text())
    orders = []
    for o in data.get("order", []):
        entry = {k: (v.isoformat() if hasattr(v, "isoformat") else v)
                 for k, v in o.items() if k != "substitution"}
        entry["group"] = o["design"].split("/")[0]
        entry["design_url"] = DESIGN_URL + o["design"]
        entry["substitutions"] = [dict(s) for s in o.get("substitution", [])]
        orders.append(entry)
    orders.sort(key=lambda e: (e["ordered"], e["id"]))
    return {
        "schema": 1,
        "generated_by": "BoardDesigns/kicad-helpers/order_data.py",
        "source": "BoardDesigns/orders.toml",
        "orders": orders,
    }


def as_json(data: dict) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def as_csv(data: dict) -> str:
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    for o in data["orders"]:
        row = {k: o.get(k, "") for k in COLUMNS}
        row.update({k: o["spec"].get(k, "") for k in ("layers", "thickness_mm", "finish", "mask", "silk")})
        row["assembled"] = "yes" if o["assembled"] else "no"
        row["substitutions"] = "; ".join(substitution_text(s) for s in o["substitutions"])
        w.writerow(row)
    return out.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if the files are not current")
    args = parser.parse_args()
    try:
        data = build()
    except (OSError, tomllib.TOMLDecodeError, KeyError) as exc:
        print(f"{ORDERS.relative_to(ROOT)}: {exc}", file=sys.stderr)
        return 1
    wanted = {JSON_OUT: as_json(data), CSV_OUT: as_csv(data)}
    if args.check:
        stale = [p for p, text in wanted.items() if not p.exists() or p.read_text() != text]
        for p in stale:
            print(f"{p.relative_to(ROOT)} is not current: run {Path(__file__).relative_to(ROOT)}",
                  file=sys.stderr)
        return 1 if stale else 0
    for p, text in wanted.items():
        p.write_text(text)
        print(f"wrote {p.relative_to(ROOT)}")
    print(f"{len(data['orders'])} orders")
    return 0


if __name__ == "__main__":
    sys.exit(main())
