#!/usr/bin/env python3
"""Draft orders.toml entries from JLCPCB orders saved by the fab-orders skill.

Each argument is one saved order, data/orders/jlcpcb/<batch>/, holding the
details page as details.txt and each item's files under <item>/. Prints one
[[order]] entry per PCB item that was made, ready to check and paste:

  - fab_order is the PCB item's number (Y<n>-..., P<n>-...);
  - the design is the BoardDesigns directory holding the layout named by the
    gerbers' ProjectId, preferring one outside Obsolete/; "" when there is none;
  - ordered and shipped are the batch's submitted and shipped dates;
  - quantity counts single boards, also when panelised; an assembly item that
    follows the PCB makes it assembled, and assembled_quantity is given when
    JLCPCB assembled fewer boards than it made (an assembly of panels counts
    each panel's boards);
  - board_text is left empty: read it from gerber_silk.py's pictures.

  python3 jlcpcb_order.py <data>/orders/jlcpcb/<batch> [...]

The details pages hold prices, addresses and tracking: nothing from them but
the fields above is printed.
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

BOARDS = Path(__file__).resolve().parents[1]
FINISH = {"HASL(with lead)": "HASL (leaded)", "HASL(lead free)": "HASL (lead-free)",
          "LeadFree HASL": "HASL (lead-free)", "ENIG": "ENIG", "OSP": "OSP"}


def field(block: str, name: str) -> str:
    m = re.search(rf"^{re.escape(name)}:[ \t]*(.*)$", block, re.M)
    return m.group(1).strip() if m else ""


def date_after(text: str, label: str) -> str:
    m = re.search(rf"^{label}\s*\n\s*\n?(\d{{4}}-\d\d-\d\d)", text, re.M)
    return m.group(1) if m else ""


def status_qty(block: str) -> tuple[str, int]:
    m = re.search(r"^([A-Z][A-Za-z ]+)\n(\d+) pcs", block, re.M)
    return (m.group(1).strip(), int(m.group(2))) if m else ("", 0)


def project_id(zpath: Path) -> str:
    with zipfile.ZipFile(zpath) as z:
        for name in z.namelist():
            if name.endswith("/") or name.endswith(".gz"):
                continue
            m = re.search(rb"TF\.ProjectId,([^,*]+)", z.read(name)[:4000])
            if m:
                return m.group(1).decode()
    return ""


def design_for(project: str) -> str:
    hits = sorted(p.parent for p in BOARDS.rglob(f"{project}.kicad_pcb")
                  if "Archive" not in p.relative_to(BOARDS).parts and "backups" not in str(p))
    if len(hits) > 1:  # a copy kept with an obsolete design does not count
        hits = [h for h in hits if "Obsolete" not in h.relative_to(BOARDS).parts] or hits
    if len(hits) > 1:  # a copy nested inside the design's own directory does not count
        depth = min(len(h.parts) for h in hits)
        hits = [h for h in hits if len(h.parts) == depth]
    return str(hits[0].relative_to(BOARDS)) if len(hits) == 1 else ""


def items(batch: Path):
    text = (batch / "details.txt").read_text()
    body = text.split("Item Details", 1)[-1]
    parts = re.split(r"(?=^Order Number: )", body, flags=re.M)
    pcbs, smts = [], []
    for i, block in enumerate(parts[1:], 1):
        num = field(block, "Order Number")
        prev = [l.strip() for l in parts[i - 1].strip().splitlines() if l.strip()]
        status, qty = status_qty(block)
        if num.startswith("SMT"):
            smts.append({"num": num, "owner": prev[-1] if prev else "", "status": status, "qty": qty})
        elif "Gerber file:" in block and "PCB Qty:" in block:  # a stencil (SO...) has none
            gerber = block.split("Gerber file:", 1)[1].strip().splitlines()[0].strip()
            pcbs.append({"num": num, "gerber": gerber, "status": status, "panels": qty, "block": block})
    return text, pcbs, smts


def entry(batch: Path, text: str, pcb: dict, smts: list) -> str:
    b = pcb["block"]
    pieces = re.search(r"(\d+) Panels?, (\d+) Single Pieces", field(b, "PCB Qty"))
    quantity = int(pieces.group(2)) if pieces else int(re.match(r"\d+", field(b, "PCB Qty")).group())
    per_panel = quantity // int(pieces.group(1)) if pieces else 1
    smt = next((s for s in smts if s["owner"] == pcb["gerber"] and "Cancel" not in s["status"]), None)
    zips = sorted((batch / pcb["num"]).glob("*.zip")) if (batch / pcb["num"]).is_dir() else []
    project = project_id(zips[0]) if zips else ""
    design = design_for(project) if project else ""
    lines = []
    if not design:
        lines.append(f"# no design directory for project {project or '(no gerbers)'}")
    fab_order = pcb["num"]
    lines += [
        "[[order]]",
        f'id = "jlcpcb-{fab_order.lower()}"',
        'fab = "JLCPCB"',
        f'fab_order = "{fab_order}"',
        f'fab_project = "{re.sub(r"_[YP]\d+$", "", pcb["gerber"])}"',
        f'design = "{design}"',
        'release = ""',
        'board_text = ""',
        f"ordered = {date_after(text, 'Submitted')}",
    ]
    shipped = date_after(text, "Shipped")
    if shipped:
        lines.append(f"shipped = {shipped}")
    lines.append(f"quantity = {quantity}")
    lines.append(f"assembled = {'true' if smt else 'false'}")
    if smt and smt["qty"] * per_panel < quantity:
        lines.append(f"assembled_quantity = {smt['qty'] * per_panel}")
    th = re.match(r"[\d.]+", field(b, "PCB Thickness")).group()
    finish = FINISH.get(field(b, "Surface Finish"), field(b, "Surface Finish"))
    lines.append(f'spec = {{ layers = {field(b, "Layers")}, thickness_mm = {float(th)}, '
                 f'finish = "{finish}", mask = "{field(b, "PCB Color").lower()}", '
                 f'silk = "{field(b, "Silkscreen").lower()}" }}')
    notes = [f"Batch {batch.name}."]
    if smt:
        notes.append(f"Assembly {smt['num']}" + (f": {smt['qty']} panels of {per_panel}." if pieces else "."))
    if pieces:
        notes.append(f"Delivered as {pieces.group(1)} panels of {per_panel}.")
    lines.append(f'note = "{" ".join(notes)}"')
    return "\n".join(lines)


def main() -> int:
    for arg in sys.argv[1:]:
        batch = Path(arg)
        text, pcbs, smts = items(batch)
        for pcb in pcbs:
            if "Cancel" in pcb["status"]:
                print(f"# {pcb['num']}: cancelled, not recorded\n")
                continue
            print(entry(batch, text, pcb, smts) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
