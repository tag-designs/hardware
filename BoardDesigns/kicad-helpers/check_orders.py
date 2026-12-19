#!/usr/bin/env python3
"""Check the order database, BoardDesigns/orders.toml, against the designs.

For each order:
  - the fields are present and well formed, ids are unique, dates in order;
  - the design directory exists and holds one layout;
  - an assembled order gives assembled_quantity, at most the quantity, and
    an unassembled one does not;
  - the ordered copper layer count matches the layout's;
  - an ordered thickness that differs from the layout's carries a
    thickness_note saying why;
  - each substitution's references are in the design's schematic;
  - each order names its release's source commit and how it is known; the
    commit exists, the orders of one release agree on it, and the release's
    hw/ tag, where it has been made, points at it (hw_release.py). The commit
    checks need the history: in a shallow clone they are skipped, said so.

A substitution whose design_mpn is no longer what the schematic says is
reported, not failed: the design may have changed since the order.
Fields that would publish money or addresses are refused outright.

Reads the KiCad files directly; needs no KiCad.

  python3 BoardDesigns/kicad-helpers/check_orders.py

Exit status: 0 the database is consistent, 1 it is not.
"""
from __future__ import annotations

import datetime
import re
import subprocess
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from board_facts import board_facts, child, parse  # noqa: E402

BOARDS = Path(__file__).resolve().parents[1]
ORDERS = BOARDS / "orders.toml"

FABS = {"JLCPCB", "PCBWay", "CircuitHub"}
REQUIRED = {
    "id": str, "fab": str, "fab_order": str, "fab_project": str, "design": str,
    "release": str, "board_text": str, "ordered": datetime.date, "quantity": int,
    "assembled": bool, "spec": dict,
}
OPTIONAL = {
    "shipped": datetime.date, "received": datetime.date, "received_quantity": int,
    "assembled_quantity": int,
    "thickness_note": str, "note": str, "substitution": list,
    "source": str, "evidence": str, "uncertain": str, "package": int,
}
EVIDENCE = {"released", "committed", "rebuilt", "plotted", "holes", "assumed"}
SPEC = {"layers": int, "thickness_mm": float, "finish": str, "mask": str, "silk": str}
SUBSTITUTION = {"refs": list, "design_mpn": str, "fitted": list, "chosen_by": str,
                "certain": bool, "note": str}
# This repository is public: an order's price, invoice or address belongs in
# the private data repository with the fab's downloads.
PRIVATE = ("price", "cost", "value", "invoice", "address", "tracking", "payment")


def layout(design: Path) -> Path:
    """The design's one .kicad_pcb."""
    pcbs = sorted(p for p in design.glob("*.kicad_pcb"))
    if len(pcbs) != 1:
        raise ValueError(f"{design.relative_to(BOARDS)}: expected one .kicad_pcb, found {len(pcbs)}")
    return pcbs[0]


def symbols(design: Path) -> dict[str, str]:
    """Reference -> MPN for every placed symbol in the design's schematics."""
    found: dict[str, str] = {}

    def walk(node):
        if not isinstance(node, list) or not node:
            return
        if node[0] == "symbol" and child(node, "lib_id"):
            props = {p[1]: p[2] for p in node[1:]
                     if isinstance(p, list) and len(p) > 2 and p[0] == "property"}
            ref = props.get("Reference", "")
            if ref and not ref.startswith("#"):
                found[ref] = props.get("MPN", "")
            return
        for item in node[1:]:
            walk(item)

    for sch in design.glob("*.kicad_sch"):
        walk(parse(sch.read_text()))
    return found


def typed(where: str, table: dict, required: dict, optional: dict, errors: list) -> None:
    for key, kind in required.items():
        if key not in table:
            errors.append(f"{where}: missing {key}")
    for key, value in table.items():
        kind = required.get(key) or optional.get(key)
        if any(word in key.lower() for word in PRIVATE):
            errors.append(f"{where}: {key} does not belong in a public file")
        elif kind is None:
            errors.append(f"{where}: unknown field {key}")
        elif kind is float and isinstance(value, int) and not isinstance(value, bool):
            continue
        elif not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
            errors.append(f"{where}: {key} should be {kind.__name__}")


def check_order(order: dict, errors: list, notes: list, cache: dict) -> None:
    where = order.get("id", "(no id)")
    typed(where, order, REQUIRED, OPTIONAL, errors)
    if errors and errors[-1].startswith(f"{where}: missing"):
        return

    if order["fab"] not in FABS:
        errors.append(f"{where}: fab {order['fab']} is not one of {', '.join(sorted(FABS))}")
    if order["id"] != f"{order['fab']}-{order['fab_order']}".lower():
        errors.append(f"{where}: id should be {order['fab']}-{order['fab_order']}, lower case")
    if order["release"] and not re.fullmatch(r"r[1-9][0-9]*", order["release"]):
        errors.append(f"{where}: release should be r<N>")
    if order["release"] and not order.get("source"):
        errors.append(f"{where}: a release needs its source commit")
    if order.get("source") and order.get("evidence") not in EVIDENCE:
        errors.append(f"{where}: evidence should be one of {', '.join(sorted(EVIDENCE))}")
    dates = [order.get(k) for k in ("ordered", "shipped", "received") if order.get(k)]
    if dates != sorted(dates):
        errors.append(f"{where}: dates are out of order")
    if order["assembled"]:
        if "assembled_quantity" not in order:
            errors.append(f"{where}: an assembled order needs assembled_quantity")
        elif order["assembled_quantity"] > order["quantity"]:
            errors.append(f"{where}: assembled_quantity is more than the boards made")
    elif "assembled_quantity" in order:
        errors.append(f"{where}: assembled_quantity on an order that was not assembled")
    spec = order["spec"]
    typed(f"{where} spec", spec, SPEC, {}, errors)

    design = BOARDS / order["design"]
    if not design.is_dir():
        errors.append(f"{where}: no design directory {order['design']}")
        return
    if design not in cache:
        try:
            cache[design] = (board_facts(layout(design)), symbols(design))
        except ValueError as exc:
            cache[design] = exc
    if isinstance(cache[design], Exception):
        errors.append(f"{where}: {cache[design]}")
        return
    facts, parts = cache[design]

    if spec.get("layers") != facts["copper_layers"]:
        errors.append(f"{where}: ordered {spec.get('layers')} layers, the layout has {facts['copper_layers']}")
    ordered, drawn = spec.get("thickness_mm"), facts["thickness_mm"]
    if ordered is not None and abs(float(ordered) - drawn) > 1e-6:
        if order.get("thickness_note"):
            notes.append(f"{where}: ordered {ordered} mm, the layout says {drawn} mm ({order['thickness_note']})")
        else:
            errors.append(f"{where}: ordered {ordered} mm, the layout says {drawn} mm; add a thickness_note")

    for i, sub in enumerate(order.get("substitution", [])):
        sw = f"{where} substitution {i + 1}"
        typed(sw, sub, {k: v for k, v in SUBSTITUTION.items() if k != "note"},
              {"note": str}, errors)
        if sub.get("chosen_by") not in ("fab", "us"):
            errors.append(f"{sw}: chosen_by should be fab or us")
        for ref in sub.get("refs", []):
            if ref not in parts:
                errors.append(f"{sw}: {ref} is not in the {order['design']} schematic")
            elif parts[ref] != sub.get("design_mpn"):
                notes.append(f"{sw}: {ref} is now {parts[ref] or '(no MPN)'} in the schematic, "
                             f"not {sub.get('design_mpn')}")


def check_releases(orders: list[dict], errors: list, notes: list) -> None:
    """One source per release; the source is a commit; a tag, if made, points at it."""
    from hw_release import git, resolve, tag_commit, tag_name
    shallow = git("rev-parse", "--is-shallow-repository", check=False) == "true"
    seen: dict[tuple, tuple] = {}
    for o in orders:
        if not o.get("release") or not o.get("source"):
            continue
        key = (o["design"], o["release"])
        if key in seen and seen[key][1] != o["source"]:
            errors.append(f"{o['id']}: {o['design']} {o['release']} has source {o['source']}, "
                          f"but {seen[key][0]} says {seen[key][1]}")
        seen.setdefault(key, (o["id"], o["source"]))
    by_source: dict[tuple, str] = {}
    for (design, release), (oid, source) in sorted(seen.items()):
        other = by_source.setdefault((design, source), release)
        if other != release:
            errors.append(f"{oid}: {design} {release} and {other} have the same source {source}; "
                          "a reorder is the same release")
    if shallow:
        notes.append("shallow clone: release commits and tags not checked")
        return
    for (design, release), (oid, source) in sorted(seen.items()):
        sha = resolve(source)
        if not sha:
            errors.append(f"{oid}: source {source} is not a commit in this repository")
            continue
        at = tag_commit(tag_name(design, release))
        if at and at != sha:
            errors.append(f"{oid}: tag {tag_name(design, release)} is at {at[:10]}, not {source}")


def main() -> int:
    try:
        data = tomllib.loads(ORDERS.read_text())
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"{ORDERS.relative_to(BOARDS.parent)}: {exc}", file=sys.stderr)
        return 1
    orders = data.get("order", [])
    errors: list[str] = []
    notes: list[str] = []
    cache: dict = {}
    ids = [o.get("id") for o in orders]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        errors.append(f"{dup}: listed more than once")
    for order in orders:
        check_order(order, errors, notes, cache)
    check_releases(orders, errors, notes)

    for line in notes:
        print(f"note: {line}")
    for line in errors:
        print(f"error: {line}", file=sys.stderr)
    print(f"{len(orders)} orders, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
