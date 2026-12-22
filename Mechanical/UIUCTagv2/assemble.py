# Fit check of the UIUCTagv2 case against the real parts.
#
#   make assembly        (exports the tag STEP from KiCad, then runs this)
#
# Run from this directory with freecadcmd. Builds
# UIUCTagv2-assembly.FCStd, writes assembly.log, and exits non-zero if
# any requirement fails. The machinery is in ../tools/fitcheck.py. Coordinates
# match the .scad: board-centred, +x toward the pogo/battery end, z = 0 at the
# board underside.
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "..", "tools"))
from fitcheck import (Fit, StlPart, Tag, TagBase, POGO_FREE_HEIGHT, POGO_MID_STROKE,  # noqa: E402
                      box, common, compound, ms920, Part, Vector)

NAME = "UIUCTagv2"

# Mirrors UIUCTagv2.scad.
POGO = (5.025, 0.0)                 # pogo_center (J201)
PINS = [(-5.0, -6.5), (-5.0, 6.5)]  # alignment_pin_offset, single-pair base
J401_X = 152.8 - 148.875            # J401 origin, case x; the cell lies toward +x
LID_BODY_WIDTH = 10 + 2 * 0.003 * 25.4
LID_POGO_BLOCK_DROP = 1.95
LID_NB_POGO_BLOCK_DROP = 2.6
# The standard lid's pogo-end block is on the cell, x 6..8, not over J201.
POGO_BLOCK = ((5.875, 7.875), (-(LID_BODY_WIDTH - 1) / 2, (LID_BODY_WIDTH - 1) / 2))
NB_POGO_BLOCK = ((POGO[0] - 1, POGO[0] + 1), (-2.37, 2.37))  # lid_nb_pogo_block_width 5.24
FAR_BLOCK = ((-9.375, -8.20), (-2.35, 2.35))                    # lid_far_block_x, _width
POGO_HOLES = [(5.405, -3.19), (5.405, 3.31)]                   # J301/J302
HOLE_RADIUS = 0.55
BOARD_END_X = 9.625                 # tab tip
TAB_Y = 2.0                        # tab half-width

# Margins this case is held to (README.md, Settled).
MIN_CELL_GAP = 0.1                 # base to either cell
MIN_TOP_PART_GAP = 0.3             # no-battery lid underside to any top-side part
MIN_HOLE_GAP = 0.25                # no-battery pogo block to the harness holes

fit = Fit(NAME)

tag = Tag("tag-board.step")
cells = [("MS621", tag.cell),
         ("MS920SE", ms920(J401_X, tag.cell.BoundBox.ZMin))]
side = TagBase(POGO, POGO_FREE_HEIGHT - POGO_MID_STROKE, PINS)
base = StlPart(NAME + "-base.stl")
lid = StlPart(NAME + "-lid.stl")
lid_nb = StlPart(NAME + "-lid-nobattery.stl")

fit.out("Board top %.3f (underside 0); %s" % (tag.body_top, ", ".join(
    "%s top %.3f" % (n, c.BoundBox.ZMax) for n, c in cells)))

fit.section("Base:")
fit.tag_base_checks(base.solid, tag, side)
for name, cell in cells:
    fit.clear("base vs %s" % name, base.solid, cell, MIN_CELL_GAP)
# The under-cell tab leaves the board edge flat at board-top height, so the
# battery-end stop wall must not stand above the board top.
fit.end_stop("battery-end stop (tab tip)", base.solid, tag,
             box(((BOARD_END_X, BOARD_END_X + 0.3), (-TAB_Y, TAB_Y)), -10, 10),
             max_wall_top=tag.body_top)
# The groove walls either side of the tab locate it in y.
for s in (-1, 1):
    y0 = s * TAB_Y
    fit.end_stop("tab side wall at %sy" % ("-" if s < 0 else "+"), base.solid, tag,
                 box(((7.5, 9.5), (min(y0, y0 + s * 0.3), max(y0, y0 + s * 0.3))), -10, 10),
                 max_wall_top=tag.body_top)
# The body's shoulders either side of the tab (x 7.0) are stops too. No cap
# on their height: the cell's tabs cross only the tab tip, and where a cell
# overhangs a shoulder the relief cuts the wall down (base vs cell, above).
for s in (-1, 1):
    fit.end_stop("shoulder wall at %sy" % ("-" if s < 0 else "+"), base.solid, tag,
                 box(((6.875, 7.175), (min(s * 3.2, s * 4.25), max(s * 3.2, s * 4.25))), -10, 10))
# The tab rests on the base: battery support.
fit.need("base under the tab (mm3)",
         base.solid.common(box(((7.5, 9.5), (-1.5, 1.5)), -1, 0)).Volume, lo=1.0)

seated = {}
for name, cell in cells:
    # The lid floats on its screws: its pogo-end block lands on the cell.
    z = compound([tag.shape, cell])
    seat = common(z, POGO_BLOCK).BoundBox.ZMax
    lid_c = lid.at((0, 0, seat + LID_POGO_BLOCK_DROP))
    seated[name] = lid_c
    fit.section("Lid on %s, pogo block on z %.3f:" % (name, seat))
    fit.clear("lid vs board and components", lid_c.solid, tag.shape)
    fit.need("lid vs %s overlap (seated by construction, mm3)" % name,
             lid_c.solid.common(cell).Volume, hi=1e-3)
    fit.block_gap("far block to board top", lid_c.solid, FAR_BLOCK, tag.shape)
    fit.lid_checks("lid", lid_c.solid, base.solid, side)

# The no-battery lid lands on the board directly over the pogo pads.
seat = common(tag.shape, NB_POGO_BLOCK).BoundBox.ZMax
nb = lid_nb.at((0, 0, seat + LID_NB_POGO_BLOCK_DROP))
fit.section("No-battery lid, pogo block on z %.3f:" % seat)
fit.clear("no-battery lid vs board and components", nb.solid, tag.shape)
fit.clear("no-battery lid vs top-side parts", nb.solid, tag.components, MIN_TOP_PART_GAP)
fit.block_gap("pogo block to board top (seated)", nb.solid, NB_POGO_BLOCK, tag.shape, lo=0.0, hi=0.01)
fit.block_gap("far block to board top", nb.solid, FAR_BLOCK, tag.shape)
holes = compound(Part.makeCylinder(HOLE_RADIUS, 2, Vector(x, y, -0.5)) for x, y in POGO_HOLES)
fit.clear("no-battery lid vs J301/J302 holes", nb.solid, holes, MIN_HOLE_GAP)
fit.lid_checks("no-battery lid", nb.solid, base.solid, side)

group = fit.group("Tag")
fit.add_tag(tag, group=group, cells=cells)
fit.add("Base", base)
fit.add("Lid", seated["MS621"])
fit.add("Lid_no_battery", nb.at((0, 30, 0)))  # displaced so it does not hide the lid
fit.add_tag_base(side, group=fit.group("TagBase"))
fit.finish()
