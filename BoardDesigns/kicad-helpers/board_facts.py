#!/usr/bin/env python3
"""Write docs/src/data/boards.json: the facts about each fabricated tag board.

BoardDesigns/boards.toml holds what cannot be read from the design files
(family, cells, the board's page, a measured mass). This script adds what can
be read from each board's .kicad_pcb, so it is never copied by hand:

  outline    width and height of the board outline (Edge.Cuts), in mm
  thickness  board thickness from the layout's stackup, in mm
  copper     number of copper layers
  render     the published top and bottom renders, if present
  schematic  the published schematic PDF, if present

The hardware site and the project site read the JSON (the project site from
https://tag-designs.github.io/hardware/data/boards.json), so a board's size
appears in one place.

  board_facts.py           regenerate docs/src/data/boards.json
  board_facts.py --check   exit 1 if it is not current (CI runs this)

Standard library only, and no KiCad: it parses the layout's S-expressions.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BOARD_DESIGNS = REPO / "BoardDesigns"
SOURCE = BOARD_DESIGNS / "boards.toml"
OUTPUT = REPO / "docs/src/data/boards.json"
SITE = REPO / "docs/src"
SCHEMA = 1

TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')


def parse(text: str) -> list:
    """Parse a KiCad S-expression file into nested lists of strings."""
    stack: list[list] = [[]]
    for tok in TOKEN.findall(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(tok[1:-1] if tok.startswith('"') else tok)
    return stack[0][0]


def child(node: list, name: str) -> list | None:
    for item in node[1:]:
        if isinstance(item, list) and item and item[0] == name:
            return item
    return None


def point(node: list, name: str) -> tuple[float, float] | None:
    c = child(node, name)
    return (float(c[1]), float(c[2])) if c else None


def edge_items(board: list) -> list[list[tuple[float, float]]]:
    """The points of every top-level drawing on Edge.Cuts, one list per item."""
    items = []
    for item in board[1:]:
        if not (isinstance(item, list) and item and item[0] in ("gr_line", "gr_arc", "gr_rect", "gr_circle", "gr_poly")):
            continue
        layer = child(item, "layer")
        if not layer or layer[1] != "Edge.Cuts":
            continue
        kind = item[0]
        if kind == "gr_circle":
            (cx, cy), (ex, ey) = point(item, "center"), point(item, "end")
            r = ((ex - cx) ** 2 + (ey - cy) ** 2) ** 0.5
            pts = [(cx - r, cy - r), (cx + r, cy + r)]
        elif kind == "gr_poly":
            pts = [(float(p[1]), float(p[2])) for p in child(item, "pts")[1:] if p[0] == "xy"]
        else:
            pts = [p for p in (point(item, n) for n in ("start", "mid", "end")) if p]
            if kind == "gr_rect":
                (x0, y0), (x1, y1) = pts
                pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        items.append(pts)
    return items


def outlines(items: list[list[tuple[float, float]]]) -> list[list[tuple[float, float]]]:
    """Join Edge.Cuts items that share an endpoint into separate outlines."""
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen: dict[tuple, int] = {}
    for i, pts in enumerate(items):
        for x, y in pts:
            key = (round(x, 2), round(y, 2))
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i
    groups: dict[int, list] = {}
    for i, pts in enumerate(items):
        groups.setdefault(find(i), []).extend(pts)
    return list(groups.values())


def footprint_positions(board: list) -> list[tuple[float, float]]:
    return [p for p in (point(item, "at") for item in board[1:]
                        if isinstance(item, list) and item and item[0] == "footprint") if p]


def board_outline(board: list, where: str) -> tuple[float, float]:
    """Width and height of the outline that holds the board's parts.

    A layout's Edge.Cuts can hold more than the board (a panel frame, a
    breakaway rail); the board is the smallest outline whose bounding box
    contains nearly all the footprints.
    """
    parts = footprint_positions(board)
    best = None
    for pts in outlines(edge_items(board)):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        inside = sum(x0 <= x <= x1 and y0 <= y <= y1 for x, y in parts)
        if parts and inside < 0.9 * len(parts):
            continue
        area = (x1 - x0) * (y1 - y0)
        if best is None or area < best[0]:
            best = (area, x1 - x0, y1 - y0)
    if best is None:
        raise ValueError(f"{where}: no Edge.Cuts outline contains the board's footprints")
    return round(best[1], 2), round(best[2], 2)


def board_facts(pcb: Path) -> dict:
    board = parse(pcb.read_text(encoding="utf-8"))
    where = pcb.relative_to(REPO).as_posix()
    width, height = board_outline(board, where)
    general = child(board, "general")
    thickness = child(general, "thickness") if general else None
    if not thickness:
        raise ValueError(f"{where}: no (general (thickness ...))")
    layers = child(board, "layers")
    copper = sum(1 for item in layers[1:] if isinstance(item, list) and len(item) > 1 and str(item[1]).endswith(".Cu"))
    return {"outline_mm": [width, height], "thickness_mm": float(thickness[1]), "copper_layers": copper}


def published(path: str) -> str | None:
    """The path relative to the site root, if the file is in docs/src."""
    return path if (SITE / path).is_file() else None


def build() -> dict:
    source = tomllib.loads(SOURCE.read_text(encoding="utf-8"))
    cells = source.get("cells", {})
    boards = {}
    for key, entry in source["boards"].items():
        for cell in entry["cells"]:
            if cell not in cells:
                raise ValueError(f"{SOURCE.name}: board {key} names unknown cell {cell!r}")
        if not (SITE / entry["page"]).is_file():
            raise ValueError(f"{SOURCE.name}: board {key} page {entry['page']!r} is not in docs/src")
        pcb = BOARD_DESIGNS / entry["pcb"]
        stem = pcb.stem
        facts = {
            "name": entry["name"],
            "family": entry["family"],
            "page": entry["page"],
            "pcb": f"BoardDesigns/{entry['pcb']}",
            **board_facts(pcb),
            "cells": entry["cells"],
            "production": bool(entry.get("production", False)),
            "render_top": published(f"images/boards/{stem}-top.png"),
            "render_bottom": published(f"images/boards/{stem}-bottom.png"),
            "schematic": published(f"schematics/{stem}.pdf"),
        }
        for optional in ("mass_g", "mass_note"):
            if optional in entry:
                facts[optional] = entry[optional]
        boards[key] = facts
    return {
        "schema": SCHEMA,
        "generated_by": "BoardDesigns/kicad-helpers/board_facts.py from BoardDesigns/boards.toml and each board's .kicad_pcb",
        "site": "https://tag-designs.github.io/hardware/",
        "boards": boards,
        "cells": cells,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="exit 1 if boards.json is not current")
    args = ap.parse_args()
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    rel = OUTPUT.relative_to(REPO).as_posix()
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.is_file() else ""
        if current != text:
            print(f"{rel} is not current; run python3 BoardDesigns/kicad-helpers/board_facts.py", file=sys.stderr)
            return 1
        print(f"{rel} is current")
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"wrote {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
