# Assemble the IMUTag case with imutag-smps and check the fit.
#
#   make assembly        (exports the tag STEP from KiCad, then runs this)
#
# Run from this directory with freecadcmd. Builds IMUTag-assembly.FCStd and
# prints interference volumes and gaps. Coordinates match IMUTag.scad: centred
# on J201, +x toward the pogo end, z = 0 at the board underside.
import os
import FreeCAD as App
import Import
import Mesh
import Part
from FreeCAD import Matrix, Placement, Rotation, Vector

HERE = os.getcwd()
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
COMPONENTS = os.path.join(REPO, "Mechanical", "Components")
PACKAGES = os.path.join(REPO, "BoardDesigns", "libraries", "packages3D")

# Mirrors IMUTag.scad.
POGO_FREE_HEIGHT = 6.27
POGO_MAX_STROKE = 1.40
COMPRESSION = 1.0
SEAT = POGO_FREE_HEIGHT - COMPRESSION
INSULATOR_BOTTOM = 0.51
INSULATOR_TOP = 0.51 + 3.78        # the STEP model's insulator is drawn too tall
INSULATOR = (3.0, 6.73)
POST_X = -5.0
POST_Y = 10.0
POST_TOP = 1.0                     # base_top_z
PIN = (-8.5, 10.0)                 # lipo-base alignment pins
BASE_PCB_THICKNESS = 1.6
BOARD_TOP = 0.4
LID_DROP = {False: 4.09 - BOARD_TOP,        # lid_battery_z (pouch top) - board top
            True: 2.8 - BOARD_TOP}          # lid_nb_z - board top
POUCH_X = (-15.0, -6.0)                     # lipo_min/max x, for the tilt
FEET = [((-1.99, -1.29), (-5.5, -2.2)),
        ((-1.99, -1.29), (-0.16, 5.5)),
        ((1.57, 2.25), (-3.45, 3.45))]
FAR_BLOCK = ((-18.75, -15.75), (-2.7, 2.9))  # no-battery lid, on the J401 pads
INSERT_PROUD_ALLOWANCE = 1.0
LIPO_GAP_MIN = 0.3

TOL = 1e-3                         # mm^3; boolean noise on meshed solids

doc = App.newDocument("IMUTag_assembly")
fails = []


def add(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


def add_mesh(name, mesh):
    o = doc.addObject("Mesh::Feature", name)
    o.Mesh = mesh
    return o


def stl_part(path):
    # The checks need solids; the document gets the mesh (UIUCTag/assemble.py).
    m = Mesh.Mesh(path)
    s = Part.Shape()
    s.makeShapeFromMesh(m.Topology, 0.01)
    return m, Part.Solid(Part.Shell(s.Faces)).removeSplitter()


def moved_mesh(mesh, offset):
    m = mesh.copy()
    m.translate(*offset)
    return m


def step_shape(path):
    s = Part.Shape()
    s.read(path)
    return s


def transformed(shape, matrix):
    s = shape.copy()
    s.transformShape(matrix, True)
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


def must_clear(label, a, b, min_gap=0.0):
    v = a.common(b).Volume
    gap = a.distToShape(b)[0]
    ok = v < TOL and gap >= min_gap - 1e-6
    print("  %-50s overlap %8.4f mm3  gap %.3f  %s" % (label, v, gap, "ok" if ok else "FAIL"))
    if not ok:
        fails.append(label)
    return gap


def top_under(shape, rect):
    """Highest point of `shape` inside the xy rectangle ((x0, x1), (y0, y1))."""
    (x0, x1), (y0, y1) = rect
    c = shape.common(Part.makeBox(x1 - x0, y1 - y0, 40, Vector(x0, y0, -20)))
    return c.BoundBox.ZMax if c.Solids else None


def bbox(s):
    b = s.BoundBox
    return "x[%.2f, %.2f] y[%.2f, %.2f] z[%.2f, %.2f]" % (b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax)


# --- Tag ---------------------------------------------------------------------

tmp = App.newDocument("tag_import")
Import.insert(os.path.join(HERE, "tag-board.step"), tmp.Name)
parts = {}
for o in tmp.Objects:
    if o.TypeId == "Part::Feature" and o.Shape.Solids:
        s = o.Shape.copy()
        s.Placement = o.getGlobalPlacement()
        parts[o.Label] = s
App.closeDocument(tmp.Name)
pcb_name = next(k for k in parts if k.endswith("_PCB"))
pad_name = next(k for k in parts if k.endswith("_pad"))
# KiCad puts the board body at z >= 0 with bottom copper below it.
z_shift = -min(parts[pcb_name].BoundBox.ZMin, parts[pad_name].BoundBox.ZMin)
for s in parts.values():
    s.translate(Vector(0, 0, z_shift))
pcb = parts[pcb_name]
board_top = max(pcb.BoundBox.ZMax, parts[pad_name].BoundBox.ZMax)
tag = Part.makeCompound(list(parts.values()))
components = Part.makeCompound([s for k, s in parts.items() if k not in (pcb_name, pad_name)])
bottom = Part.makeCompound([s for k, s in parts.items()
                            if s.BoundBox.ZMax <= z_shift + 1e-3 and k != pad_name])
# The pouch rests on the tallest part under it (L1; the import names its
# model "part001", so find it by height, not label).
l1_top = top_under(components, ((-15.0, -6.0), (-5.15, 5.35)))

# LiPo: lipo.step as the board's (hidden) J401 model places it -- model x
# runs to -x, model y is the thickness (down), model z across the board --
# raised so the pouch rests on L1 rather than through it.
lipo_raw = step_shape(os.path.join(PACKAGES, "lipo.step"))
lipo = transformed(lipo_raw, axes_matrix((-1, -3, -2), (-16.0, 0.1, l1_top - 0.4)))
pouch = lipo.common(Part.makeBox(20, 20, 20, Vector(-15.5, -10, l1_top - 0.01)))

for k, s in parts.items():
    add("tag_%s" % k.replace("-", "_").replace(".", "_"), s)
add("LiPo", lipo)

print("board top %.3f; L1 top %.3f; LiPo %s, pouch top %.3f"
      % (board_top, l1_top, bbox(lipo), pouch.BoundBox.ZMax))

# --- Case and base side ------------------------------------------------------

base_mesh, base = stl_part(os.path.join(HERE, "IMUTag-base.stl"))
lid_mesh, lid_raw = stl_part(os.path.join(HERE, "IMUTag-lid.stl"))
lid_nb_mesh, lid_nb_raw = stl_part(os.path.join(HERE, "IMUTag-lid-nobattery.stl"))

base_pcb = step_shape(os.path.join(COMPONENTS, "tag-pins-double-screws.step"))
base_pcb.Placement = Placement(Vector(0, 0, -SEAT), Rotation(Vector(0, 0, 1), -90))
pogo = transformed(step_shape(os.path.join(COMPONENTS, "mill-max-855-22-006-10-001101.step")),
                   axes_matrix((3, 1, 2), (1.4986, -3.3655, -SEAT + 4.4196)))
insulator = Part.makeBox(INSULATOR[0], INSULATOR[1], INSULATOR_TOP - INSULATOR_BOTTOM,
                         Vector(-INSULATOR[0] / 2, -INSULATOR[1] / 2, -SEAT + INSULATOR_BOTTOM))
dowel_raw = step_shape(os.path.join(COMPONENTS, "dowel_pin.step"))
dowels = []
for side in (-1, 1):
    d = dowel_raw.copy()
    d.translate(Vector(PIN[0], side * PIN[1], -SEAT - BASE_PCB_THICKNESS - dowel_raw.BoundBox.ZMin))
    dowels.append(d)
dowel_top = max(d.BoundBox.ZMax for d in dowels)

print("seat %.2f, compression %.2f of %.2f max; insulator top z %.3f; dowel tops z %.3f"
      % (SEAT, COMPRESSION, POGO_MAX_STROKE, -SEAT + INSULATOR_TOP, dowel_top))
print("base PCB %s" % bbox(base_pcb))

print("\nbase:")
must_clear("base vs board and components", base, tag)
must_clear("base vs LiPo", base, lipo)
must_clear("pogo insulator (drawing) vs bottom parts", insulator, bottom, 0.1)
must_clear("pogo connector (model) vs base", pogo, base)
for d in dowels:
    must_clear("dowel at y %+.1f vs tag" % d.BoundBox.Center.y, d, tag)
# End stops: the base walls the board edges.
for label, box in (("pogo end", Part.makeBox(0.5, 4, 10, Vector(2.5, -2, -5))),
                   ("far end", Part.makeBox(0.5, 4, 10, Vector(-19.5, -2, -5)))):
    wall = base.common(box)
    print("  %-50s board edge to wall %.3f, wall top z %.3f"
          % (label + " stop", pcb.distToShape(wall)[0], wall.BoundBox.ZMax))

proud = Part.makeCompound([Part.makeCylinder(3.0, INSERT_PROUD_ALLOWANCE, Vector(POST_X, s * POST_Y, POST_TOP))
                           for s in (-1, 1)])
for nb, label, mesh, raw in ((True, "no-battery lid", lid_nb_mesh, lid_nb_raw),
                             (False, "battery lid", lid_mesh, lid_raw)):
    # Seats where its feet first meet the board.
    seat_z = max(top_under(tag, f) for f in FEET)
    z = seat_z + LID_DROP[nb]
    print("\n%s: feet on z %.3f, underside z %.3f, %.3f above the post tops" % (label, seat_z, z, z - POST_TOP))
    if not nb:
        # The underside bears on the pouch top. Where the pouch stands proud
        # of the design height, the lid tilts about the feet onto it; check
        # it raised by that much, which only opens the gaps at the pogo end.
        proud_by = pouch.BoundBox.ZMax - z
        span = (POUCH_X[0] + POUCH_X[1]) / 2 - FEET[0][0][0]
        print("    pouch top %.3f: %+.3f against the design height; lid tilt %.2f deg"
              % (pouch.BoundBox.ZMax, proud_by, abs(proud_by / span) * 57.2958))
        z += max(proud_by, 0) + 0.001
    lid = raw.copy()
    lid.translate(Vector(0, 0, z))
    must_clear("%s vs components (feet 0.2 clear)" % label, lid, components, 0.2)
    must_clear("%s vs board and pads" % label, lid,
               Part.makeCompound([pcb, parts[pad_name]]).translated(Vector(0, 0, -0.001)))
    if not nb:
        must_clear("%s vs LiPo (bears on the pouch top)" % label, lid, lipo)
        # Everything but the flat underside keeps LIPO_GAP_MIN from the
        # pouch's sides and tab.
        must_clear("%s vs LiPo sides and tab" % label, lid,
                   lipo.cut(Part.makeBox(40, 40, 1, Vector(-30, -20, pouch.BoundBox.ZMax - 0.5))),
                   LIPO_GAP_MIN)
    must_clear("%s vs base" % label, lid, base)
    for d in dowels:
        must_clear("%s vs dowel at y %+.1f" % (label, d.BoundBox.Center.y), lid, d)
    must_clear("%s vs inserts %.1f proud" % (label, INSERT_PROUD_ALLOWANCE), lid, proud, 0.5)
    if nb:
        (x0, x1), (y0, y1) = FAR_BLOCK
        far = lid.common(Part.makeBox(x1 - x0 - 0.1, y1 - y0 - 0.1, 20, Vector(x0 + 0.05, y0 + 0.05, -5)))
        print("    %-48s %.3f" % ("far block to J401 pads",
                                     far.BoundBox.ZMin - top_under(tag, FAR_BLOCK)))
    if not nb:
        add_mesh("Lid", moved_mesh(mesh, (0, 0, z)))

add_mesh("Base", base_mesh)
add("BasePCB", base_pcb)
add("Pogo", pogo)
for i, d in enumerate(dowels):
    add("Dowel%d" % i, d)

doc.recompute()
doc.saveAs(os.path.join(HERE, "IMUTag-assembly.FCStd"))
print("\n%s" % ("ALL CLEAR" if not fails else "FAILED: " + ", ".join(fails)))
