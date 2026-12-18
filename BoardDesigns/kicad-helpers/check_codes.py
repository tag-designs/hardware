#!/usr/bin/env python3
"""Check the board codes in BoardDesigns/boards.toml (decision 0016).

Every design's code is two capital letters, never I or O, printed on the
silkscreen followed by the release number (UT3 is UIUCTag r3). This checks:
  - each code has that form;
  - no two designs share a code, retired ones included, so none is reused;
  - each design in [codes] is a directory holding one .kicad_pcb, and each
    in [retired_codes] is not (a design that moved keeps its code under its
    new key; one that is gone moves to [retired_codes]);
  - every design an order names in orders.toml has a code;
  - a design whose .kicad_pro defines BOARD_CODE defines its own code.

Reads only text files; needs no KiCad.

  python3 BoardDesigns/kicad-helpers/check_codes.py

Exit status: 0 consistent, 1 not.
"""
from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

BOARDS = Path(__file__).resolve().parents[1]
FORM = re.compile(r"[A-HJ-NP-Z]{2}")


def main() -> int:
    data = tomllib.loads((BOARDS / "boards.toml").read_text())
    codes = data.get("codes", {})
    retired = data.get("retired_codes", {})
    errors: list[str] = []

    seen: dict[str, str] = {}
    for table, entries in (("codes", codes), ("retired_codes", retired)):
        for design, code in entries.items():
            if not isinstance(code, str) or not FORM.fullmatch(code):
                errors.append(f"[{table}] {design}: {code!r} is not two capital letters "
                              "without I or O")
            if code in seen:
                errors.append(f"[{table}] {design}: code {code} is also {seen[code]}'s")
            seen.setdefault(code, design)
            if design in codes and table == "retired_codes":
                errors.append(f"{design}: in both [codes] and [retired_codes]")

    for design, code in codes.items():
        root = BOARDS / design
        pcbs = sorted(root.glob("*.kicad_pcb")) if root.is_dir() else []
        if len(pcbs) != 1:
            errors.append(f"[codes] {design}: no design directory with one .kicad_pcb "
                          "(moved? change its key; gone? move it to [retired_codes])")
            continue
        for pro in root.glob("*.kicad_pro"):
            try:
                variables = json.loads(pro.read_text()).get("text_variables", {})
            except json.JSONDecodeError:
                continue
            if "BOARD_CODE" in variables and variables["BOARD_CODE"] != code:
                errors.append(f"{pro.relative_to(BOARDS)}: BOARD_CODE is "
                              f"{variables['BOARD_CODE']!r}, the registry says {code}")
    for design in retired:
        if (BOARDS / design).is_dir() and list((BOARDS / design).glob("*.kicad_pcb")):
            errors.append(f"[retired_codes] {design}: the design still exists")

    orders = tomllib.loads((BOARDS / "orders.toml").read_text()).get("order", [])
    ordered = {o["design"] for o in orders}
    # Past orders of designs now in Obsolete/ need no code: their boards are made.
    for design in sorted(ordered - codes.keys() - retired.keys()):
        if not design.startswith("Obsolete/"):
            errors.append(f"{design}: ordered (orders.toml), but has no code in [codes]")

    for line in errors:
        print(f"error: {line}", file=sys.stderr)
    print(f"{len(codes)} codes, {len(retired)} retired, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
