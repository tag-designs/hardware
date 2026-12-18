#!/usr/bin/env python3
"""Draft orders.toml entries from PCBWay orders saved by the fab-orders skill.

Each argument is one saved order, data/orders/pcbway/<order>/, holding the
detail page as details.txt and each product's files under <product>/. Prints
one [[order]] entry per board product (W...):

  - fab_order is PCBWay's order number (G..., YK...); the board's product
    number is in the note;
  - the design is the BoardDesigns directory holding the layout named by the
    gerbers' ProjectId (as jlcpcb_order.py finds it); "" when there is none;
  - ordered is the order date and shipped the logistics shipping time;
  - quantity counts single boards, also when panelised; the assembly product
    (T-...) makes it assembled, and assembled_quantity is given when PCBWay
    assembled fewer boards than it made;
  - solder mask and silkscreen colour come from the board's View link, which
    pcbway-harvest.js appends to details.txt;
  - board_text is left empty: read it from gerber_silk.py's pictures.

  python3 pcbway_order.py <data>/orders/pcbway/<order> [...]

The detail pages hold prices, addresses and tracking numbers: nothing from
them but the fields above is printed.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jlcpcb_order import design_for, project_id  # noqa: E402

FINISH = {"Immersion gold": "ENIG", "Immersion Silver": "immersion silver",
          "HASL with lead": "HASL (leaded)", "HASL lead free": "HASL (lead-free)", "OSP": "OSP"}


def products(text: str) -> list[tuple[str, str]]:
    body = text.split("Product Information", 1)[-1].split("Total Amount", 1)[0]
    parts = re.split(r"^\s*Product No\.:", body, flags=re.M)[1:]
    return [(p.split()[0], p) for p in parts]


def entry(order_dir: Path, text: str, num: str, block: str, assembly: str | None, view: str) -> str:
    order = order_dir.name
    spec = re.search(r"(\d+) Layers,Thickness:([\d.]+) mm,.*Surface finish:([^\n]+)", block)
    layers, thickness, finish = spec.group(1), float(spec.group(2)), spec.group(3).strip()
    panel = re.search(r"total (\d+)sets=(\d+)pcs", block)
    qty = int(panel.group(2)) if panel else int(re.search(r"^\t(\d+)", block, re.M).group(1))
    assembled_qty = int(re.search(r"^\t(\d+)", assembly, re.M).group(1)) if assembly else 0
    ordered = re.search(r"^Order date.*\n(\d{4})/(\d+)/(\d+)", text, re.M)
    shipped = re.search(r"Shipping Time\n.*\t(\d{4}-\d\d-\d\d)\s*$", text, re.M)
    colours = re.search(rf"^{re.escape(num)}: .*solder mask ([^,]+), silkscreen (.+)$", view, re.M)
    mask = colours.group(1).strip().lower().replace("matt ", "matte ") if colours else ""
    silk = colours.group(2).strip().lower() if colours else ""
    zips = sorted((order_dir / num).glob("*.zip"))
    zip_name = zips[0].name if zips else ""
    project = project_id(zips[0]) if zips else ""
    design = design_for(project) if project else ""
    lines = [] if design else [f"# no design directory for project {project or '(no gerbers)'}"]
    lines += [
        "[[order]]",
        f'id = "pcbway-{order.lower()}"',
        'fab = "PCBWay"',
        f'fab_order = "{order}"',
        f'fab_project = "{re.sub(r"\.zip$", "", zip_name)}"',
        f'design = "{design}"',
        'release = ""',
        'board_text = ""',
        f"ordered = {ordered.group(1)}-{int(ordered.group(2)):02d}-{int(ordered.group(3)):02d}",
    ]
    if shipped:
        lines.append(f"shipped = {shipped.group(1)}")
    lines.append(f"quantity = {qty}")
    lines.append(f"assembled = {'true' if assembly else 'false'}")
    if assembly and assembled_qty < qty:
        lines.append(f"assembled_quantity = {assembled_qty}")
    lines.append(f'spec = {{ layers = {layers}, thickness_mm = {thickness}, '
                 f'finish = "{FINISH.get(finish, finish)}", mask = "{mask}", silk = "{silk}" }}')
    notes = [f"Board {num}" + (f", assembly {assembly.split()[0]}" if assembly else "") + "."]
    if panel:
        notes.append(f"Delivered as {panel.group(1)} panels of {qty // int(panel.group(1))}.")
    lines.append(f'note = "{" ".join(notes)}"')
    return "\n".join(lines)


def main() -> int:
    for arg in sys.argv[1:]:
        order_dir = Path(arg)
        text = (order_dir / "details.txt").read_text()
        view = text.split("Gerber View", 1)[-1]
        prods = products(text)
        boards = [(n, b) for n, b in prods if n.startswith("W")]
        assemblies = [n + " " + b for n, b in prods if n.startswith("T-")]
        for i, (num, block) in enumerate(boards):
            assembly = assemblies[i] if i < len(assemblies) and len(boards) == len(assemblies) else (
                assemblies[0] if len(boards) == 1 and assemblies else None)
            print(entry(order_dir, text, num, block, assembly, view) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
