#!/usr/bin/env python3
"""Print the board geometry a tag case needs, in case coordinates.

    python3 Mechanical/tools/board_geometry.py BoardDesigns/Tags/<board>/<board>.kicad_pcb
    python3 Mechanical/tools/board_geometry.py <board>.kicad_pcb --scad board_outline.scad
    python3 Mechanical/tools/board_geometry.py <board>.kicad_pcb --json geometry.json

With --scad it also writes the Edge.Cuts outline, lines and arcs chained into
one closed polygon in case coordinates, as an OpenSCAD include:

    board_outline = [[x, y], ...];      // polygon(board_outline)

Use it for the base's board groove on any board that is not a plain rounded
rectangle, so the groove is the board's real shape (tabs, fillets, notches)
rather than a hand-drawn approximation.

Case coordinates are board-centred: x = kicad_x - cx, y = cy - kicad_y (KiCad's
y runs down the screen; the case's runs up). +x should be the pogo/battery end;
if J201 comes out at negative x, the board is drawn the other way round and
every x needs negating.

Extents are courtyards where the footprint has one, else pads. They are what
sizes the under-board pocket (B.Cu), the lid blocks (F.Cu) and the harness
slots (J30x holes).
"""
import math
import re
import sys


def balanced(text, i):
    """Return the s-expression starting at text[i] == '('."""
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "(":
            depth += 1
        elif text[j] == ")":
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
    raise ValueError("unbalanced s-expression")


def blocks(text, head, top_level=True):
    """Yield each s-expression starting with `head` (top level: one indent in).

    KiCad 7+ indents with a tab, KiCad 6 (e.g. BitTagv8) with two spaces.
    """
    key = re.compile((r"\n(?:\t|  )\(" if top_level else r"\(") + re.escape(head) + r"[\s)]")
    i = 0
    while True:
        m = key.search(text, i)
        if not m:
            return
        b = balanced(text, text.index("(", m.start()))
        yield b
        i = m.start() + len(b)


def nums(s):
    return [float(v) for v in s.split()]


def arc_points(a, m, b, step_deg=3.0):
    """Points from a to b (inclusive) along the circle through a, m, b."""
    ax, ay = a
    mx, my = m
    bx, by = b
    d = 2 * (ax * (my - by) + mx * (by - ay) + bx * (ay - my))
    ux = ((ax**2 + ay**2) * (my - by) + (mx**2 + my**2) * (by - ay) + (bx**2 + by**2) * (ay - my)) / d
    uy = ((ax**2 + ay**2) * (bx - mx) + (mx**2 + my**2) * (ax - bx) + (bx**2 + by**2) * (mx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    t0, tm, t1 = (math.atan2(p[1] - uy, p[0] - ux) for p in (a, m, b))

    def ccw(t):                     # angle from t0, counter-clockwise, in [0, 2pi)
        return (t - t0) % (2 * math.pi)
    sweep = ccw(t1) if ccw(tm) < ccw(t1) else ccw(t1) - 2 * math.pi
    n = max(2, int(math.ceil(abs(math.degrees(sweep)) / step_deg)))
    return [(ux + r * math.cos(t0 + sweep * i / n), uy + r * math.sin(t0 + sweep * i / n))
            for i in range(n + 1)]


def outline_polygon(t, tol=1e-3):
    """Chain the Edge.Cuts lines and arcs into one closed polygon (KiCad mm)."""
    segs = []
    for head in ("gr_line", "gr_arc"):
        for g in blocks(t, head):
            if '(layer "Edge.Cuts")' not in g:
                continue
            p = {k: tuple(nums(v)) for k, v in re.findall(r"\((start|mid|end) ([^)]+)\)", g)}
            if p["start"] == p["end"]:
                continue
            segs.append(arc_points(p["start"], p["mid"], p["end"]) if "mid" in p
                        else [p["start"], p["end"]])
    if any(blocks(t, "gr_rect")) or any(blocks(t, "gr_circle")):
        for head in ("gr_rect", "gr_circle"):
            for g in blocks(t, head):
                if '(layer "Edge.Cuts")' in g:
                    raise SystemExit("Edge.Cuts %s not supported by --scad" % head)

    def near(p, q):
        return abs(p[0] - q[0]) < tol and abs(p[1] - q[1]) < tol
    poly = list(segs.pop(0))
    while segs:
        for i, sg in enumerate(segs):
            if near(sg[0], poly[-1]):
                poly += sg[1:]
            elif near(sg[-1], poly[-1]):
                poly += sg[::-1][1:]
            else:
                continue
            segs.pop(i)
            break
        else:
            raise SystemExit("Edge.Cuts does not chain into one closed outline at %s" % (poly[-1],))
    if not near(poly[0], poly[-1]):
        raise SystemExit("Edge.Cuts outline is not closed")
    return poly[:-1]


def geometry(t):
    """The board's geometry in case coordinates: size, centre, thickness,
    outline (where Edge.Cuts chains into one polygon) and each footprint's
    extent. What --json writes, and what decision 0014 compares between
    releases."""
    thickness = re.search(r"\(general\s*\(thickness ([\d.]+)\)", t)

    # Board outline from Edge.Cuts endpoints; zero-length strays are skipped.
    xs, ys = [], []
    for head in ("gr_line", "gr_arc", "gr_rect"):
        for g in blocks(t, head):
            if '(layer "Edge.Cuts")' not in g:
                continue
            ends = [nums(m) for m in re.findall(r"\((?:start|mid|end) ([^)]+)\)", g)]
            if len(ends) == 2 and ends[0] == ends[1]:
                continue
            for x, y in ends:
                xs.append(x)
                ys.append(y)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2

    rows = []
    for f in blocks(t, "footprint"):
        name = re.search(r'\(footprint "([^"]+)"', f).group(1)
        layer = re.search(r'\(layer "([^"]+)"\)', f).group(1)
        at = nums(re.search(r"\(at ([^)]+)\)", f).group(1))
        # KiCad 7+: (property "Reference" ...); KiCad 6: (fp_text reference ...).
        ref = re.search(r'\((?:property "Reference"|fp_text reference) "([^"]+)"', f).group(1)
        ox, oy, rot = at[0], at[1], (at[2] if len(at) > 2 else 0.0)
        a = math.radians(rot)

        def xf(x, y):
            kx = ox + x * math.cos(a) + y * math.sin(a)
            ky = oy - x * math.sin(a) + y * math.cos(a)
            return kx - cx, cy - ky

        pts = []
        for head in ("fp_line", "fp_rect", "fp_poly"):
            for g in blocks(f, head, top_level=False):
                if not re.search(r'\(layer "[FB]\.CrtYd"\)', g):
                    continue
                for m in re.findall(r"\((?:start|end|xy) ([-\d.]+ [-\d.]+)\)", g):
                    pts.append(xf(*nums(m)))
        if not pts:
            for m in re.finditer(r'\(pad "[^"]*" \w+ \w+\s*\(at ([^)]+)\)\s*\(size ([^)]+)\)', f):
                pa, sz = nums(m.group(1)), nums(m.group(2))
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        pts.append(xf(pa[0] + sx * sz[0] / 2, pa[1] + sy * sz[1] / 2))
        if not pts:
            continue
        px, py = [p[0] for p in pts], [p[1] for p in pts]
        rows.append({"side": layer, "ref": ref, "footprint": name,
                     "origin": [ox - cx, cy - oy], "rotation": rot,
                     "x": [min(px), max(px)],
                     "y": [min(py), max(py)]})
    try:
        outline = [[x - cx, cy - y] for x, y in outline_polygon(t)]
    except SystemExit:
        outline = None
    return {"size": [round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4)],
            "centre_kicad": [cx, cy],
            "thickness": float(thickness.group(1)) if thickness else None,
            "outline": outline,
            "footprints": sorted(rows, key=lambda r: (r["side"], r["ref"]))}


def main(path, scad=None, json_out=None):
    t = open(path).read()
    g = geometry(t)
    cx, cy = g["centre_kicad"]
    print("Board %s: %.3f x %.3f mm, centre KiCad (%.3f, %.3f), thickness %s"
          % (path.split("/")[-1], g["size"][0], g["size"][1], cx, cy,
             g["thickness"] if g["thickness"] is not None else "?"))
    print()

    if scad:
        poly = outline_polygon(t)
        with open(scad, "w") as f:
            f.write("// Generated by Mechanical/tools/board_geometry.py from %s.\n"
                    "// Edge.Cuts outline in case coordinates (x = kicad_x - %.3f,\n"
                    "// y = %.3f - kicad_y), arcs at 3 degree steps. Do not edit.\n"
                    % (path.split("/")[-1], cx, cy))
            f.write("board_outline = [\n%s\n];\n" % ",\n".join(
                "    [%.4f, %.4f]" % (x - cx, cy - y) for x, y in poly))
        print("Wrote %s: %d vertices" % (scad, len(poly)))
        print()

    if json_out:
        import json
        with open(json_out, "w") as f:
            def rounded(v):
                if isinstance(v, float):
                    return round(v, 4)
                if isinstance(v, list):
                    return [rounded(x) for x in v]
                if isinstance(v, dict):
                    return {k: rounded(x) for k, x in v.items()}
                return v
            json.dump(rounded({"board": path.split("/")[-1], **g}), f, indent=1)
            f.write("\n")
        print("Wrote %s" % json_out)
        print()

    for side in ("F.Cu", "B.Cu"):
        sel = [r for r in g["footprints"] if r["side"] == side]
        print("%s  (ref, origin, rotation, x-extent, y-extent, footprint)" % side)
        for r in sorted(sel, key=lambda r: r["ref"]):
            print("  %-5s (%6.2f,%6.2f) %4.0f  x[%6.2f,%6.2f] y[%6.2f,%6.2f]  %s"
                  % (r["ref"], r["origin"][0], r["origin"][1], r["rotation"],
                     r["x"][0], r["x"][1], r["y"][0], r["y"][1], r["footprint"]))
        if side == "B.Cu":
            parts = [r for r in sel if not r["ref"].startswith("J")]
            if parts:
                print("  B.Cu parts envelope (excluding J*): x[%.2f, %.2f] y[%.2f, %.2f]"
                      % (min(r["x"][0] for r in parts), max(r["x"][1] for r in parts),
                         min(r["y"][0] for r in parts), max(r["y"][1] for r in parts)))
        print()


if __name__ == "__main__":
    args = sys.argv[1:]
    opts = {}
    for flag in ("--scad", "--json"):
        if flag in args:
            i = args.index(flag)
            opts[flag[2:]] = args[i + 1]
            del args[i:i + 2]
    main(args[0], opts.get("scad"), opts.get("json"))
