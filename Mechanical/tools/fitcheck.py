# Fit check for the tag cases: the OpenSCAD parts against the real parts.
#
# Each case's assemble.py loads its parts through this module, states its
# requirements, and calls finish(). Run it with freecadcmd from the case
# folder (`make assembly`). It builds <case>-assembly.FCStd, writes the report
# to assembly.log, and exits non-zero if any requirement fails, so a shrinking
# margin stops the build instead of scrolling past.
#
# Every measured number is a requirement: a clearance (no overlap, and a gap of
# at least min_gap) or a value with bounds. Numbers that are only of interest
# go through info(), which records them without judging them.
#
# Coordinates are each case's: z = 0 at the board underside, +x toward the
# pogo end. Gotchas behind the details are in TAGCASE-PROCESS.md, step 8.
import os
import sys

import FreeCAD as App
import Import
import Mesh
import Part
from FreeCAD import Matrix, Placement, Rotation, Vector

HERE = os.getcwd()
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
COMPONENTS = os.path.join(REPO, "Mechanical", "Components")
PACKAGES = os.path.join(REPO, "BoardDesigns", "libraries", "packages3D")

TOL = 1e-3                         # mm^3; boolean noise on meshed solids

# 855-22-006-10-001101, from its drawing (BoardDesigns/libraries/datasheets/
# 855_10_001101_0.svg) rather than the STEP model, whose insulator is drawn
# too tall.
POGO_FREE_HEIGHT = 6.27            # tip above the base PCB top: 4.72 + 1.55
POGO_MAX_STROKE = 1.40
POGO_MID_STROKE = 0.70
INSULATOR_BOTTOM = 0.51            # floats on the pin collars
INSULATOR_TOP = 0.51 + 3.78
INSULATOR = (3.0, 6.73)
BASE_PCB_THICKNESS = 1.6
J201_PITCH = (1.27, 1.27)          # 2 x 3 pads, x across the pair, y along the row

# Tag-base PCBs, by footprint (TAGCASE-PROCESS.md, step 3).
SINGLE_PAIR = "tag-pins.step"                  # 6pin_tagpoints_new_offset
DOUBLE_SCREWS = "tag-pins-double-screws.step"  # 6pin_tagpoints_double_screws


# --- Shapes ------------------------------------------------------------------

def step_shape(path):
    s = Part.Shape()
    s.read(path)
    return s


def transformed(shape, matrix):
    s = shape.copy()
    s.transformShape(matrix, True)
    return s


def moved(shape, offset):
    s = shape.copy()
    s.translate(Vector(*offset))
    return s


def axes_matrix(rows, offset):
    """rows[i] gives output axis i as a signed input-axis index (1=x, 2=y, 3=z)."""
    m = Matrix()
    vals = [[0.0] * 3 for _ in range(3)]
    for i, r in enumerate(rows):
        vals[i][abs(r) - 1] = 1.0 if r > 0 else -1.0
    m.A11, m.A12, m.A13 = vals[0]
    m.A21, m.A22, m.A23 = vals[1]
    m.A31, m.A32, m.A33 = vals[2]
    m.A14, m.A24, m.A34 = offset
    return m


def box(rect, z0=-20, z1=20):
    """A box over the xy rectangle ((x0, x1), (y0, y1))."""
    (x0, x1), (y0, y1) = rect
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def compound(shapes):
    return Part.makeCompound(list(shapes))


def common(shape, rect, z0=-20, z1=20):
    """The part of `shape` over the rectangle, or None."""
    c = shape.common(box(rect, z0, z1))
    return c if c.Solids else None


def top_under(shape, rect):
    """Highest point of `shape` inside the xy rectangle ((x0, x1), (y0, y1))."""
    c = common(shape, rect)
    return c.BoundBox.ZMax if c else None


def inset(rect, d=0.05):
    """A rectangle shrunk by d per side. A probe flush with a block's faces
    gives an empty common."""
    (x0, x1), (y0, y1) = rect
    return (x0 + d, x1 - d), (y0 + d, y1 - d)


def bbox(s):
    b = s.BoundBox
    return "x[%.2f, %.2f] y[%.2f, %.2f] z[%.2f, %.2f]" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)


class StlPart:
    """An OpenSCAD part. The checks need a solid, the document gets the mesh:
    converting a mesh makes one planar face per triangle, slow to draw and
    heavy to store. removeSplitter() merges coplanar triangles (4992 faces to
    1251 for the UIUCTag base) without changing volume or distance, and halves
    the time the checks take; curved walls stay faceted."""

    def __init__(self, path, mesh=None, solid=None):
        self.path = path
        if mesh is None:
            mesh = Mesh.Mesh(path)
            s = Part.Shape()
            s.makeShapeFromMesh(mesh.Topology, 0.01)
            solid = Part.Solid(Part.Shell(s.Faces)).removeSplitter()
        self.mesh, self.solid = mesh, solid

    def at(self, offset):
        m = self.mesh.copy()
        m.translate(*offset)
        return StlPart(self.path, m, moved(self.solid, offset))


# --- The tag -----------------------------------------------------------------

class Tag:
    """A board as kicad-cli exports it (`pcb export step --include-pads`):
    every component model, the board body and its copper, keyed by label.

    KiCad puts the board body at z >= 0 with bottom copper below it, so the
    parts are shifted until the lowest board feature sits on z = 0. The body
    is thinner than nominal (0.31 + copper for a 0.4 board).

    Coin cells are split out into `cells`, so `parts` and `shape` are the
    board and everything else on it."""

    def __init__(self, step, cell_prefix="Seiko_MS621F"):
        tmp = App.newDocument("tag_import")
        Import.insert(os.path.join(HERE, step), tmp.Name)
        parts = {}
        for o in tmp.Objects:
            if o.TypeId == "Part::Feature" and o.Shape.Solids:
                # Import.insert gives each part its local placement.
                s = o.Shape.copy()
                s.Placement = o.getGlobalPlacement()
                parts[o.Label] = s
        App.closeDocument(tmp.Name)
        self.pcb_name = next(k for k in parts if k.endswith("_PCB"))
        self.pad_name = next(k for k in parts if k.endswith("_pad"))
        self.z_shift = -min(parts[self.pcb_name].BoundBox.ZMin, parts[self.pad_name].BoundBox.ZMin)
        for s in parts.values():
            s.translate(Vector(0, 0, self.z_shift))
        cells = [k for k in parts if k.startswith(cell_prefix)] if cell_prefix else []
        # Some footprints carry the cell model twice.
        self.cell = parts[cells[0]] if cells else None
        for k in cells:
            parts.pop(k)
        self.parts = parts
        self.pcb = parts[self.pcb_name]
        self.pads = parts[self.pad_name]
        self.shape = compound(parts.values())
        self.components = compound(s for k, s in parts.items() if k not in (self.pcb_name, self.pad_name))
        self.bottom = compound(s for k, s in parts.items()
                               if s.BoundBox.ZMax <= self.z_shift + 1e-3 and k != self.pad_name)

    @property
    def body_top(self):
        """Top of the board body: what the cases call the board top."""
        return self.pcb.BoundBox.ZMax

    @property
    def copper_top(self):
        """Top of the top copper, where a block lands on pads."""
        return max(self.pcb.BoundBox.ZMax, self.pads.BoundBox.ZMax)

    def without(self, rect):
        """The tag less what lies over rect: a part a block is meant to bear on."""
        return self.shape.cut(box(rect))


def ms920(j401_x, floor):
    """MS920SE-FL27E soldered to the J401 pads, the cell toward +x. Model:
    thickness along +y, tabs toward -z, feet z -8.05..-6.0 centred on x = 0;
    `floor` is the bottom of the feet (the KiCad MS621's, on the same pads)."""
    foot_mid = -(8.05 + 6.0) / 2
    return transformed(step_shape(os.path.join(PACKAGES, "MS920SE-FL27E.STEP")),
                       axes_matrix((3, 1, 2), (j401_x - foot_mid, 0, floor)))


# --- The tag base --------------------------------------------------------------

class TagBase:
    """The base side under a case: tag-base PCB, 855 connector, the drawing's
    insulator, and the dowels, for a board underside `seat` above the base PCB
    top (POGO_FREE_HEIGHT - compression)."""

    def __init__(self, pogo, seat, pins, pcb=SINGLE_PAIR):
        px, py = pogo
        self.pogo, self.seat = pogo, seat
        self.compression = POGO_FREE_HEIGHT - seat
        self.pcb = step_shape(os.path.join(COMPONENTS, pcb))
        self.pcb.Placement = Placement(Vector(px, py, -seat), Rotation(Vector(0, 0, 1), -90))
        # Pins along model x, rows along model z, plunger axis model +y. The
        # barrel shoulder (model y = -4.4196) sits on the base PCB top, which
        # puts the tip POGO_FREE_HEIGHT above it, as the drawing gives.
        self.connector = transformed(
            step_shape(os.path.join(COMPONENTS, "mill-max-855-22-006-10-001101.step")),
            axes_matrix((3, 1, 2), (px + 1.4986, py - 3.3655, -seat + 4.4196)))
        top = self.connector.BoundBox.ZMax
        self.plungers = [s for s in self.connector.Solids if abs(s.BoundBox.ZMax - top) < 1e-3]
        self.insulator = Part.makeBox(INSULATOR[0], INSULATOR[1], INSULATOR_TOP - INSULATOR_BOTTOM,
                                      Vector(px - INSULATOR[0] / 2, py - INSULATOR[1] / 2,
                                             -seat + INSULATOR_BOTTOM))
        dowel = step_shape(os.path.join(COMPONENTS, "dowel_pin.step"))
        self.dowels = [moved(dowel, (px + x, py + y, -seat - BASE_PCB_THICKNESS - dowel.BoundBox.ZMin))
                       for x, y in pins]

    @property
    def j201_pads(self):
        px, py = self.pogo
        return [(px + dx, py + dy) for dx in (-J201_PITCH[0] / 2, J201_PITCH[0] / 2)
                for dy in (-J201_PITCH[1], 0, J201_PITCH[1])]


# --- Requirements and report ----------------------------------------------------

class Fit:
    def __init__(self, name):
        self.name = name
        self.doc = App.newDocument(name + "_assembly")
        self.lines = []
        self.fails = []

    def out(self, line=""):
        print(line)
        sys.stdout.flush()
        self.lines.append(line)

    def section(self, title):
        self.out()
        self.out(title)

    def _result(self, label, text, ok):
        self.out("  %-52s %s  %s" % (label, text, "ok" if ok else "FAIL"))
        if not ok:
            self.fails.append(label)
        return ok

    def clear(self, label, a, b, min_gap=0.0):
        """a and b do not overlap, and are at least min_gap apart."""
        v = a.common(b).Volume
        gap = a.distToShape(b)[0]
        ok = v < TOL and gap >= min_gap - 1e-6
        need = " (min %.2f)" % min_gap if min_gap else ""
        self._result(label, "overlap %8.4f mm3  gap %.3f%s" % (v, gap, need), ok)
        return gap

    def need(self, label, value, lo=None, hi=None, unit=""):
        """value lies in [lo, hi]; either bound may be left open."""
        ok = value is not None and (lo is None or value >= lo - 1e-6) and (hi is None or value <= hi + 1e-6)
        rng = ("%s..%s" % ("" if lo is None else "%.3g" % lo, "" if hi is None else "%.3g" % hi))
        shown = "n/a" if value is None else "%.3f%s" % (value, unit)
        self._result(label, "%-26s need %s" % (shown, rng), ok)
        return value

    def info(self, label, value):
        self.out("  %-52s %s" % (label, value if isinstance(value, str) else "%.3f" % value))

    # Common requirement groups -------------------------------------------------

    def tag_base_checks(self, base, tag, side, min_insulator_gap=0.1, pad_miss=0.05):
        """The base against the tag and the base side under it."""
        self.clear("base vs board and components", base, tag.shape, 0.03)
        self.clear("pogo insulator (drawing) vs bottom parts", side.insulator, tag.bottom, min_insulator_gap)
        self.clear("pogo connector (model) vs base", side.connector, base, 0.05)
        miss = max(min(((p.BoundBox.Center.x - x) ** 2 + (p.BoundBox.Center.y - y) ** 2) ** 0.5
                       for x, y in side.j201_pads) for p in side.plungers)
        self.need("plungers to J201 pad centres (worst)", miss, hi=pad_miss)
        self.need("pogo compression", side.compression, lo=POGO_MID_STROKE, hi=POGO_MAX_STROKE)
        for d in side.dowels:
            c = d.BoundBox.Center
            self.need("dowel at (%+.1f, %+.1f) press fit in base (mm3)" % (c.x, c.y),
                      d.common(base).Volume, lo=0.1)
            self.clear("dowel at (%+.1f, %+.1f) vs tag" % (c.x, c.y), d, tag.shape)

    def lid_checks(self, label, lid, base, side, min_base_gap=0.1, min_dowel_gap=0.3):
        """A seated lid against the base and the dowels."""
        self.clear("%s vs base" % label, lid, base, min_base_gap)
        for d in side.dowels:
            c = d.BoundBox.Center
            self.clear("%s vs dowel at (%+.1f, %+.1f)" % (label, c.x, c.y), lid, d, min_dowel_gap)

    def block_gap(self, label, lid, rect, under, lo=0.0, hi=0.5):
        """Gap under a lid block over rect to the highest point of `under`
        there. Defaults: the pogo end must seat first (> 0) and screw tension
        must be able to close the gap (<= 0.5, which the screw-hole clearance
        allows as tilt)."""
        block = common(lid, inset(rect))
        floor = top_under(under, rect)
        gap = None if block is None or floor is None else block.BoundBox.ZMin - floor
        return self.need(label, gap, lo=lo, hi=hi)

    def end_stop(self, label, base, tag, probe, max_gap=0.1, max_wall_top=None):
        """The base wall that stops a board edge: its gap to the board, and how
        high it stands there (probe: a box at the edge). The gap is measured
        only from the board underside up, so the groove floor under the board
        (0.04 below it) is not mistaken for the wall."""
        wall = base.common(probe)
        if not wall.Solids:
            return self.need("%s: wall present" % label, None)
        b = probe.BoundBox
        side = wall.common(box(((b.XMin, b.XMax), (b.YMin, b.YMax)), tag.pcb.BoundBox.ZMin, b.ZMax))
        gap = tag.pcb.distToShape(side)[0] if side.Solids else None
        self.need("%s: board edge to wall" % label, gap, hi=max_gap)
        if max_wall_top is None:
            self.info("%s: wall top z" % label, wall.BoundBox.ZMax)
        else:
            self.need("%s: wall top z" % label, wall.BoundBox.ZMax, hi=max_wall_top)

    # Document ----------------------------------------------------------------

    def group(self, name):
        return self.doc.addObject("App::DocumentObjectGroup", name)

    def add(self, name, shape, group=None):
        """A solid, or an StlPart (added as its mesh)."""
        name = name.replace("-", "_").replace(".", "_").replace(" ", "_")
        if isinstance(shape, StlPart):
            o = self.doc.addObject("Mesh::Feature", name)
            o.Mesh = shape.mesh
        else:
            o = self.doc.addObject("Part::Feature", name)
            o.Shape = shape
        if group:
            group.addObject(o)
        return o

    def add_tag(self, tag, prefix="", group=None, cells=()):
        for k, s in tag.parts.items():
            self.add(prefix + k, s, group)
        for k, s in cells:
            self.add(prefix + k, s, group)

    def add_tag_base(self, side, prefix="", group=None):
        self.add(prefix + "BasePCB", side.pcb, group)
        self.add(prefix + "Pogo_855_22_006", side.connector, group)
        for i, d in enumerate(side.dowels):
            self.add(prefix + "Dowel%d" % i, d, group)

    def finish(self):
        self.doc.recompute()
        self.doc.saveAs(os.path.join(HERE, self.name + "-assembly.FCStd"))
        self.out()
        self.out("ALL CLEAR" if not self.fails
                 else "FAILED (%d): %s" % (len(self.fails), "; ".join(self.fails)))
        with open(os.path.join(HERE, "assembly.log"), "w") as f:
            f.write("\n".join(self.lines) + "\n")
        sys.exit(1 if self.fails else 0)
