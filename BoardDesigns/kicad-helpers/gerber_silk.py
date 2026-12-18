#!/usr/bin/env python3
"""Render the silkscreen layers of a gerber zip to PNG, to read the board text.

KiCad plots silkscreen text as strokes, so the text an order's boards carry
(orders.toml's board_text) is read from a picture of the layer. Used by the
fab-orders skill for orders whose gerbers came from the fab.

  python3 gerber_silk.py <gerbers.zip> <out-prefix> [px_per_mm]

Writes <out-prefix>-top.png and <out-prefix>-bottom.png (the bottom mirrored,
as seen from below). Draws lines, arcs, flashes and regions; aperture macros
are drawn as 0.1 mm dots. Plain Python: no Pillow or numpy.
"""
import gzip, math, re, struct, sys, zipfile, zlib

TOP = re.compile(r"(F[._]Silk|SilkTop|\.gto$|Legend,Top)", re.I)
BOT = re.compile(r"(B[._]Silk|SilkBottom|\.gbo$|Legend,Bot)", re.I)


def parse(text):
    """Yield ('seg', x0, y0, x1, y1, w) / ('flash', x, y, w) / ('poly', pts) in mm."""
    unit = 1.0
    fx = fy = (4, 6)
    aps, ap = {}, 0.1
    x = y = 0.0
    mode, region, pts = "G01", False, []
    for cmd in re.split(r"[*%\n\r]+", text):
        cmd = cmd.strip()
        if not cmd or cmd.startswith("G04") or cmd.startswith("TF") or cmd.startswith("TA") or cmd.startswith("TO") or cmd.startswith("TD"):
            continue
        if cmd.startswith("FS"):
            m = re.search(r"X(\d)(\d)Y(\d)(\d)", cmd)
            fx, fy = (int(m[1]), int(m[2])), (int(m[3]), int(m[4]))
            continue
        if cmd == "MOIN":
            unit = 25.4; continue
        if cmd == "MOMM":
            unit = 1.0; continue
        m = re.match(r"ADD(\d+)([A-Za-z_][\w.]*),?([\d.X]*)", cmd)
        if m:
            p = [float(v) for v in m[3].split("X") if v] if m[3] else []
            aps[int(m[1])] = (max(p[:2]) if p else 0.1) * unit if m[2] in "CROP" else 0.1 * unit
            continue
        for g in re.findall(r"G0?([123]|36|37)(?!\d)", cmd):
            g = int(g)
            if g in (1, 2, 3): mode = f"G0{g}"
            elif g == 36: region, pts = True, []
            elif g == 37:
                if len(pts) > 2: yield ("poly", pts)
                region, pts = False, []
        m = re.match(r"^(?:G54)?D(\d+)$", cmd)
        if m and int(m[1]) >= 10:
            ap = aps.get(int(m[1]), 0.1); continue
        m = re.match(r"^(?:G0?[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0?([123])$", cmd)
        if not m:
            continue
        nx = int(m[1]) / 10 ** fx[1] * unit if m[1] else x
        ny = int(m[2]) / 10 ** fy[1] * unit if m[2] else y
        i = int(m[3]) / 10 ** fx[1] * unit if m[3] else 0.0
        j = int(m[4]) / 10 ** fy[1] * unit if m[4] else 0.0
        d = int(m[5])
        if d == 1:
            path = [(nx, ny)]
            if mode in ("G02", "G03"):
                cx, cy = x + i, y + j
                r = math.hypot(x - cx, y - cy)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                if mode == "G03" and a1 <= a0: a1 += 2 * math.pi
                if mode == "G02" and a1 >= a0: a1 -= 2 * math.pi
                n = max(4, int(abs(a1 - a0) * r / 0.05))
                path = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(1, n + 1)]
            px, py = x, y
            for qx, qy in path:
                if region: pts.append((qx, qy))
                else: yield ("seg", px, py, qx, qy, ap)
                px, py = qx, qy
        elif d == 2:
            if region:
                if len(pts) > 2: yield ("poly", pts)
                pts = [(nx, ny)]
        elif d == 3:
            yield ("flash", nx, ny, ap)
        x, y = nx, ny
        if region and d == 2 and not pts: pts = [(x, y)]


def render(items, bbox, scale, mirror):
    x0, y0, x1, y1 = bbox
    W, H = int((x1 - x0) * scale) + 1, int((y1 - y0) * scale) + 1
    img = bytearray(b"\xff" * (W * H))
    def P(x, y):
        X = (x - x0) * scale
        if mirror: X = W - 1 - X
        return X, (y1 - y) * scale
    def dot_seg(ax, ay, bx, by, r):
        r = max(r, 0.6)
        lo_x, hi_x = int(max(0, min(ax, bx) - r)), int(min(W - 1, max(ax, bx) + r))
        lo_y, hi_y = int(max(0, min(ay, by) - r)), int(min(H - 1, max(ay, by) + r))
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        r2 = r * r
        for py in range(lo_y, hi_y + 1):
            row = py * W
            for px in range(lo_x, hi_x + 1):
                t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
                ex, ey = px - (ax + t * dx), py - (ay + t * dy)
                if ex * ex + ey * ey <= r2: img[row + px] = 0
    for it in items:
        if it[0] == "seg":
            a, b = P(it[1], it[2]), P(it[3], it[4])
            dot_seg(*a, *b, it[5] * scale / 2)
        elif it[0] == "flash":
            a = P(it[1], it[2]); dot_seg(*a, *a, it[3] * scale / 2)
        else:
            q = [P(*p) for p in it[1]]
            ys = [p[1] for p in q]
            for py in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
                xs = []
                for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
                    if (ay <= py < by) or (by <= py < ay):
                        xs.append(ax + (py - ay) * (bx - ax) / (by - ay))
                xs.sort()
                for s, e in zip(xs[::2], xs[1::2]):
                    for px in range(max(0, int(s)), min(W, int(e) + 1)): img[py * W + px] = 0
    return W, H, img


def png(path, W, H, img):
    raw = b"".join(b"\x00" + bytes(img[r * W:(r + 1) * W]) for r in range(H))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 0, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    zpath, out = sys.argv[1], sys.argv[2]
    scale = float(sys.argv[3]) if len(sys.argv) > 3 else 20
    z = zipfile.ZipFile(zpath)
    names = [n for n in z.namelist() if not n.endswith("/") and not n.startswith("__MACOSX")]
    for side, pat, mirror in (("top", TOP, False), ("bottom", BOT, True)):
        hits = [n for n in names if pat.search(n)]
        if not hits:
            print(f"{side}: no silkscreen"); continue
        hits.sort(key=lambda n: n.endswith(".gz"))
        data = z.read(hits[0])
        if hits[0].endswith(".gz"): data = gzip.decompress(data)
        items = list(parse(data.decode("latin-1")))
        if not items:
            print(f"{side}: {hits[0]}: empty"); continue
        xs = [v for it in items for v in ((it[1], it[3]) if it[0] == "seg" else (it[1],) if it[0] == "flash" else [p[0] for p in it[1]])]
        ys = [v for it in items for v in ((it[2], it[4]) if it[0] == "seg" else (it[2],) if it[0] == "flash" else [p[1] for p in it[1]])]
        bbox = (min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1)
        W, H, img = render(items, bbox, scale, mirror)
        png(f"{out}-{side}.png", W, H, img)
        print(f"{side}: {hits[0]} -> {out}-{side}.png {W}x{H}")


if __name__ == "__main__":
    main()
