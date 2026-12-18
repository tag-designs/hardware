#!/usr/bin/env python3
"""Match each fabrication order to the design commit its files came from.

For every order in BoardDesigns/orders.toml whose gerbers were saved (in the
private data repository, orders/<fab>/...), this compares the drilled holes
the fab was sent with the vias and drilled pads of every committed version of
the design's layout. Holes do not depend on how or with which KiCad the files
were plotted, and change whenever the routing does, so they identify a layout
version without re-plotting it.

The drill file's origin and KiCad's downward y are allowed for: the two hole
sets are aligned by the translation that matches the most holes. A commit
matches when every hole of each set has a partner within 0.02 mm.

For each order it reports the plot date (the gerbers' CreationDate), every
commit whose holes match, and its verdict:

  exact        the latest matching commit is at or before the plot date
  later        holes match only a commit made after the plot: the files were
               plotted from work committed afterwards
  none         no committed version matches
  no-history   the design has no committed layout (or the order predates it)
  no-files     no gerbers were saved for the order (CircuitHub, or lost)

Holes alone cannot tell apart two commits that changed only copper or
silkscreen; the plot date then picks among them, and the report lists them.

  python3 BoardDesigns/kicad-helpers/match_orders.py --data ../data/orders
  python3 BoardDesigns/kicad-helpers/match_orders.py --data ../data/orders --json out.json

Reads the order files without extracting them; writes nothing but its report.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import re
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from board_facts import parse  # noqa: E402

BOARDS = Path(__file__).resolve().parents[1]
REPO = BOARDS.parent
TOL = 0.02  # mm


# ---------------------------------------------------------------- drill files

def read_excellon(text: str) -> list[tuple[float, float, float]]:
    """Holes (x, y, diameter) in mm, in the file's own coordinates."""
    inch = bool(re.search(r"^\s*INCH", text, re.M))
    scale = 25.4 if inch else 1.0
    implied = 10 ** (4 if inch else 3)  # KiCad's implied-decimal formats: 2.4 inch, 3.3 mm
    tools: dict[str, float] = {}
    holes = []
    tool = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        m = re.match(r"^T(\d+)C([\d.]+)", line)
        if m:
            tools[m.group(1).lstrip("0") or "0"] = float(m.group(2)) * scale
            continue
        m = re.match(r"^T(\d+)$", line)
        if m:
            tool = m.group(1).lstrip("0") or "0"
            continue
        m = re.match(r"^X([-\d.]+)Y([-\d.]+)$", line)
        if m and tool in tools:
            def num(s):
                return float(s) if "." in s else int(s) / implied
            holes.append((num(m.group(1)) * scale, num(m.group(2)) * scale, tools[tool]))
        # Slots (G85, routed) are rare on these boards and ignored.
    return holes


def order_holes(zpath: Path) -> tuple[list, str | None]:
    """Every hole in a gerber zip's drill files, and the plot date."""
    zf = zipfile.ZipFile(zpath)
    holes, date = [], None
    for name in zf.namelist():
        low = name.lower()
        data = zf.read(name).decode("latin-1") if zf.getinfo(name).file_size < 5_000_000 else ""
        if date is None:
            m = re.search(r"TF\.CreationDate,([0-9T:+\-]+)", data)
            if m:
                date = m.group(1)
        if low.endswith((".drl", ".xln")) and "M48" in data[:200]:
            holes += read_excellon(data)
    return holes, date


# ---------------------------------------------------------------- layouts

def _child(node, name):
    for item in node[1:]:
        if isinstance(item, list) and item and item[0] == name:
            return item
    return None


def layout_holes(text: str) -> list[tuple[float, float, float]]:
    """Vias and drilled pads (x, y, drill) in KiCad's page coordinates, mm."""
    board = parse(text)
    holes = []
    for item in board[1:]:
        if not isinstance(item, list) or not item:
            continue
        if item[0] == "via":
            at, drill = _child(item, "at"), _child(item, "drill")
            if at and drill:
                holes.append((float(at[1]), float(at[2]), float(drill[1])))
        elif item[0] in ("footprint", "module"):
            at = _child(item, "at")
            fx, fy = float(at[1]), float(at[2])
            frot = math.radians(float(at[3])) if len(at) > 3 else 0.0
            for pad in item[1:]:
                if not (isinstance(pad, list) and pad and pad[0] == "pad"):
                    continue
                if len(pad) < 3 or pad[2] not in ("thru_hole", "np_thru_hole"):
                    continue
                pat, drill = _child(pad, "at"), _child(pad, "drill")
                if not (pat and drill):
                    continue
                size = [d for d in drill[1:] if not isinstance(d, list) and d != "oval"]
                if not size:
                    continue
                px, py = float(pat[1]), float(pat[2])
                # KiCad's y runs down, so a positive angle turns clockwise on screen.
                x = fx + px * math.cos(frot) + py * math.sin(frot)
                y = fy - px * math.sin(frot) + py * math.cos(frot)
                holes.append((x, y, float(size[0])))
    return holes


def score(fab: list, design: list) -> tuple[int, int, int]:
    """(matched, fab holes, design holes) at the best alignment.

    The drill file is flipped to KiCad's downward y, then every pairing of a
    fab hole with a design hole of the same size proposes a translation; the
    one that matches the most holes wins."""
    if not fab or not design:
        return 0, len(fab), len(design)
    f = [(x, -y, d) for x, y, d in fab]
    best = 0
    anchors = f[: min(len(f), 6)]
    for ax, ay, ad in anchors:
        for bx, by, bd in design:
            if abs(ad - bd) > 0.03:
                continue
            dx, dy = bx - ax, by - ay
            used = set()
            n = 0
            for x, y, d in f:
                for j, (u, v, e) in enumerate(design):
                    if j in used or abs(d - e) > 0.03:
                        continue
                    if abs(x + dx - u) <= TOL and abs(y + dy - v) <= TOL:
                        used.add(j)
                        n += 1
                        break
            best = max(best, n)
    return best, len(fab), len(design)


# ---------------------------------------------------------------- history

def git(*args) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True,
                          text=True, check=True).stdout


def history(design_dir: str) -> list[dict]:
    """Every commit that changed the design's layout, newest first, with the
    layout's path in that commit (renames followed)."""
    pcbs = sorted((BOARDS / design_dir).glob("*.kicad_pcb"))
    if len(pcbs) != 1:
        return []
    path = pcbs[0].relative_to(REPO).as_posix()
    out = git("log", "--follow", "--format=@%H %aI", "--name-only", "--", path)
    commits, cur = [], None
    for line in out.splitlines():
        if line.startswith("@"):
            sha, date = line[1:].split(" ", 1)
            cur = {"commit": sha, "date": date, "path": None}
            commits.append(cur)
        elif line.strip() and cur is not None and cur["path"] is None:
            cur["path"] = line.strip()
    return [c for c in commits if c["path"]]


def find_zip(data: Path, order: dict) -> Path | None:
    fab = order["fab"].lower()
    if fab == "circuithub":
        return None
    hits = sorted(data.glob(f"{fab}/*/{order['fab_order']}/*.zip"))   # JLCPCB: batch/item
    if not hits:
        hits = sorted(data.glob(f"{fab}/{order['fab_order']}/*/*.zip"))  # PCBWay: order/item
    return hits[0] if hits else None


def when(iso: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(iso)


def match(order: dict, data: Path, cache: dict) -> dict:
    result = {"id": order["id"], "design": order["design"], "plotted": None,
              "verdict": None, "commit": None, "matching": [], "holes": None}
    zpath = find_zip(data, order)
    if zpath is None:
        result["verdict"] = "no-files"
        return result
    fab, plotted = order_holes(zpath)
    result["plotted"] = plotted
    result["holes"] = len(fab)
    if not fab:
        result["verdict"] = "no-files"
        result["note"] = "no drill file in the zip"
        return result
    commits = history(order["design"])
    if not commits:
        result["verdict"] = "no-history"
        return result
    for c in commits:
        key = (c["commit"], c["path"])
        if key not in cache:
            try:
                cache[key] = layout_holes(git("show", f"{c['commit']}:{c['path']}"))
            except (subprocess.CalledProcessError, ValueError, IndexError):
                cache[key] = []
        n, nf, nd = score(fab, cache[key])
        c["score"] = (n, nf, nd)
        if n == nf == nd:
            result["matching"].append({"commit": c["commit"][:10], "date": c["date"][:10]})
    if not result["matching"]:
        best = max(commits, key=lambda c: c["score"][0] / max(c["score"][1], c["score"][2], 1))
        n, nf, nd = best["score"]
        result["verdict"] = "none"
        result["note"] = (f"closest {best['commit'][:10]} {best['date'][:10]}: "
                          f"{n} of {nf} fab holes, {nd} in the layout")
        if when(plotted) < when(commits[-1]["date"]):
            result["verdict"] = "no-history"
            result["note"] += "; plotted before the layout's first commit"
        return result
    stamp = when(plotted) if plotted else None
    before = [m for m, c in zip(result["matching"], [c for c in commits if c["score"][0] == c["score"][1] == c["score"][2]])
              if stamp and when(c["date"]) <= stamp]
    if before:
        result["verdict"], result["commit"] = "exact", before[0]["commit"]
    else:
        result["verdict"], result["commit"] = "later", result["matching"][-1]["commit"]
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, required=True, help="the data repository's orders/ folder")
    ap.add_argument("--json", type=Path, help="also write the results as JSON")
    ap.add_argument("--only", help="only orders whose id contains this")
    args = ap.parse_args()
    orders = tomllib.loads((BOARDS / "orders.toml").read_text())["order"]
    if args.only:
        orders = [o for o in orders if args.only in o["id"]]
    orders.sort(key=lambda o: (o["design"], str(o["ordered"])))
    cache: dict = {}
    results = []
    for o in orders:
        r = match(o, args.data, cache)
        results.append(r)
        hits = ", ".join(f"{m['commit']} {m['date']}" for m in r["matching"][:4])
        more = f" (+{len(r['matching']) - 4})" if len(r["matching"]) > 4 else ""
        print(f"{r['id']:28s} {r['design']:40s} {str(r['plotted'] or '')[:10]:10s} "
              f"{r['verdict']:10s} {r['commit'] or '':10s} {hits}{more} {r.get('note', '')}")
    if args.json:
        args.json.write_text(json.dumps(results, indent=1) + "\n")
    counts = {}
    for r in results:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    print("\n" + ", ".join(f"{v}: {n}" for v, n in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
