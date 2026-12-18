#!/usr/bin/env python3
"""Write a board's contract: what the firmware has to know about the board.

The contract is read from the board's schematic, so the firmware's board files
can be checked against the design rather than copied from it by hand:

  mcu      the processor: reference, part, and the alternate-function table
           used (af_tables/<family>.json)
  pins     every GPIO of the processor: package pin, net, what else is on the
           net (part, pin, pin name), and the pin's alternate functions
  devices  every part with a part number, with its datasheets, found through
           libraries/datasheets/index.toml
  stamp    SHA-256 of each input: the schematic sheets, the AF table and the
           datasheet index

The contracts are written to docs/src/data/contracts/<board>.json and published
at https://tag-designs.github.io/hardware/data/contracts/<board>.json. The
firmware's board directories (software/embedded/boards/<board>/hardware.json)
name the contract they follow, and software's check_board_contract.py compares
each board-customizations.json against it.

  board_contract.py KEY...      regenerate these designs' contracts (needs kicad-cli)
  board_contract.py --all       regenerate every contract
  board_contract.py --check     exit 1 if a contract is stale or missing
                                (CI runs this; it needs no KiCad)

KEY is a key of BoardDesigns/contracts.toml, which names each design's
schematic and, where the design has two STM32s, which one the firmware runs on.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BOARD_DESIGNS = REPO / "BoardDesigns"
BOARDS = BOARD_DESIGNS / "contracts.toml"
AF_TABLES = Path(__file__).resolve().parent / "af_tables"
DATASHEETS = BOARD_DESIGNS / "libraries/datasheets"
DATASHEET_INDEX = DATASHEETS / "index.toml"
OUTPUT = REPO / "docs/src/data/contracts"
REPO_URL = "https://github.com/tag-designs/hardware/blob/main/"
SCHEMA = 1

KICAD_CLI = [
    os.environ.get("KICAD_CLI", ""),
    "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
    shutil.which("kicad-cli") or "",
]


def rel(path: Path) -> str:
    return path.resolve().relative_to(REPO).as_posix()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def kicad_cli() -> str:
    for candidate in KICAD_CLI:
        if candidate and Path(candidate).is_file():
            return candidate
    sys.exit("kicad-cli not found: set KICAD_CLI to its path")


def netlist(schematic: Path) -> ET.Element:
    """Export the schematic's netlist with kicad-cli and parse it."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "netlist.xml"
        subprocess.run(
            [kicad_cli(), "sch", "export", "netlist", "--format", "kicadxml",
             "--output", str(out), str(schematic)],
            check=True, capture_output=True,
        )
        return ET.parse(out).getroot()


def sheets(root: ET.Element, schematic: Path) -> list[Path]:
    """The schematic's sheet files: the root and every hierarchical sheet."""
    files = {schematic.resolve()}
    for sheet in root.iter("sheet"):
        source = next((s.text for s in sheet.iter("source") if s.text), None)
        if source:
            path = Path(source)
            files.add((path if path.is_absolute() else schematic.parent / path).resolve())
    return sorted(files)


def af_table(part: str, name: str | None) -> tuple[Path, dict]:
    """The named alternate-function table, or the one whose name is the longest
    prefix of the part number."""
    if name:
        path = AF_TABLES / f"{name}.json"
    else:
        matches = [p for p in AF_TABLES.glob("*.json") if part.lower().startswith(p.stem.lower())]
        if not matches:
            sys.exit(f"no alternate-function table in {rel(AF_TABLES)} for {part}; "
                     "generate one with af_tables/generate.py")
        path = max(matches, key=lambda p: len(p.stem))
    return path, json.loads(path.read_text(encoding="utf-8"))


def datasheet_index() -> dict[str, list[str]]:
    raw = tomllib.loads(DATASHEET_INDEX.read_text(encoding="utf-8"))
    index = {}
    for prefix, files in raw.items():
        files = [files] if isinstance(files, str) else list(files)
        for f in files:
            if not (DATASHEETS / f).is_file():
                sys.exit(f"{rel(DATASHEET_INDEX)}: {prefix!r} names {f!r}, which is not there")
        index[prefix.upper()] = files
    return index


def datasheets_for(mpn: str, field: str | None, index: dict, project: Path) -> list[str]:
    """Repository paths of a part's datasheets: the index's, else its field's."""
    match = max((p for p in index if mpn.upper().startswith(p)), key=len, default=None)
    if match:
        return [rel(DATASHEETS / f) for f in index[match]]
    if field and field not in ("~", ""):
        if field.startswith(("http://", "https://")):
            return [field]
        local = Path(field.replace("${KIPRJMOD}", str(project)))
        if local.is_file():
            return [rel(local)]
    return []


def fields(comp: ET.Element) -> dict[str, str]:
    return {f.get("name"): (f.text or "").strip() for f in comp.iter("field")}


def build(key: str, board: dict) -> dict:
    schematic = BOARD_DESIGNS / board["schematic"]
    root = netlist(schematic)

    comps = {}
    for comp in root.iter("comp"):
        f = fields(comp)
        comps[comp.get("ref")] = {
            "value": comp.findtext("value") or "",
            "mpn": f.get("MPN", ""),
            "manufacturer": f.get("MFN") or f.get("MANUFACTURER", ""),
            "datasheet_field": comp.findtext("datasheet") or f.get("Datasheet", ""),
            "dnp": f.get("DNP") == "1" or f.get("Populate", "").lower() == "no",
        }

    def part(c: dict) -> str:
        return c["mpn"] if c["mpn"].upper().startswith("STM32") else c["value"]

    mcus = sorted(r for r, c in comps.items() if part(c).upper().startswith("STM32"))
    mcu_ref = board.get("mcu")
    if mcu_ref is None:
        if len(mcus) != 1:
            sys.exit(f"{key}: the schematic has STM32s {mcus}; name the firmware's in contracts.toml")
        mcu_ref = mcus[0]
    elif mcu_ref not in mcus:
        sys.exit(f"{key}: {mcu_ref} is not an STM32 in the schematic, which has {mcus}")
    mcu_part = part(comps[mcu_ref])
    af_path, af = af_table(mcu_part, board.get("af_table"))
    # A package pin can carry two ports (the F042's PA9/PA11 remap): each gets the net.
    ports_of_pin: dict[str, list[str]] = {}
    for port, pin in af["positions"].items():
        ports_of_pin.setdefault(pin, []).append(port)

    pins: dict[str, dict] = {
        port: {"pin": pin, "net": None, "connected": []}
        for port, pin in sorted(af["positions"].items(), key=lambda kv: (kv[0][:2], int(kv[0][2:])))
    }
    for net in root.iter("net"):
        nodes = [(n.get("ref"), n.get("pin"), n.get("pinfunction") or "") for n in net.iter("node")]
        mine = [n for n in nodes if n[0] == mcu_ref and n[1] in ports_of_pin]
        for port in (port for _, pin, _ in mine for port in ports_of_pin[pin]):
            entry = pins[port]
            name = net.get("name") or ""
            # A hierarchical net is named by its sheet path; the label is the last part.
            entry["net"] = None if name.startswith(("Net-(", "unconnected-(")) else name.split("/")[-1]
            entry["connected"] = [
                {"ref": r, "pin": p, "function": fn, "part": comps.get(r, {}).get("mpn") or comps.get(r, {}).get("value", "")}
                for r, p, fn in nodes if r != mcu_ref
            ]
    for port, entry in pins.items():
        entry["alternate"] = af["af"].get(port, {})
        entry["additional"] = af["additional"].get(port, [])

    index = datasheet_index()
    devices = []
    for ref, c in sorted(comps.items()):
        if not c["mpn"]:
            continue
        devices.append({
            "ref": ref,
            "value": c["value"],
            "mpn": c["mpn"],
            "manufacturer": c["manufacturer"],
            "fitted": not c["dnp"],
            "datasheets": datasheets_for(c["mpn"], c["datasheet_field"], index, schematic.parent),
        })

    inputs = sheets(root, schematic) + [af_path, DATASHEET_INDEX]
    return {
        "schema": SCHEMA,
        "board": key,
        "name": board["name"],
        "schematic": rel(schematic),
        "repository": REPO_URL,
        "mcu": {"ref": mcu_ref, "part": mcu_part, "af_table": rel(af_path)},
        "mcu_others": [r for r in mcus if r != mcu_ref],
        "pins": pins,
        "devices": devices,
        "stamp": {rel(p): sha256(p) for p in inputs},
    }


def dump(data: dict) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def check() -> int:
    stale = 0
    keys = tomllib.loads(BOARDS.read_text(encoding="utf-8"))
    for key in keys:
        if not (OUTPUT / f"{key}.json").is_file():
            print(f"{rel(BOARDS)}: {key} has no contract in {rel(OUTPUT)}")
            stale += 1
    for path in sorted(OUTPUT.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for name, digest in data["stamp"].items():
            source = REPO / name
            if not source.is_file() or sha256(source) != digest:
                print(f"{rel(path)}: {name} has changed since the contract was written")
                stale += 1
    if stale:
        print("Regenerate with: python3 BoardDesigns/kicad-helpers/board_contract.py BOARD")
        return 1
    print(f"{len(list(OUTPUT.glob('*.json')))} board contracts current")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("boards", nargs="*", help="keys of boards.toml")
    ap.add_argument("--all", action="store_true", help="every board in boards.toml")
    ap.add_argument("--check", action="store_true", help="exit 1 if a contract is stale")
    args = ap.parse_args()
    if args.check:
        return check()
    boards = tomllib.loads(BOARDS.read_text(encoding="utf-8"))
    keys = list(boards) if args.all else args.boards
    if not keys:
        ap.error("name a board, or give --all or --check")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for key in keys:
        if key not in boards:
            sys.exit(f"no board {key!r} in {rel(BOARDS)}; there are {sorted(boards)}")
        data = build(key, boards[key])
        out = OUTPUT / f"{key}.json"
        out.write_text(dump(data), encoding="utf-8")
        missing = [d["ref"] for d in data["devices"]
                   if d["fitted"] and not d["datasheets"] and not re.match(r"[RCL]\d", d["ref"])]
        print(f"wrote {rel(out)}" + (f"; no datasheet for {', '.join(missing)}" if missing else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
