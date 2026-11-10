# Fit check of the BitTag-family case with every board it serves.
#
#   make assembly        (exports the tag STEPs from KiCad, then runs this)
#
# Run from this directory with freecadcmd. Builds BitTag-assembly.FCStd,
# writes assembly.log, and exits non-zero if any requirement fails. The
# machinery is in ../tools/fitcheck.py. Coordinates match BitTag.scad: centred
# on J201, +x toward the tongue/cell end, z = 0 at the board underside.
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "..", "tools"))
from fitcheck import (Fit, StlPart, Tag, TagBase, POGO_FREE_HEIGHT, POGO_MAX_STROKE,  # noqa: E402
                      box, compound, ms920, top_under, Part, Vector)

# Mirrors BitTag.scad.
POGO = (0.0, 0.0)
POST_X = -5.0
POST_Y = 10.0
POST_TOP = 1.0                     # base_top_z
PINS = [(-5.0, -6.5), (-5.0, 6.5)]
LID_NB_DROP = 2.4                  # lid_nb_pogo_block_drop
LID_DROP = 2.85 + 0.2              # lid_pogo_block_drop: MS920 stack + gap
BLOCK = ((-0.9, 0.9), (-2.375, 2.375))  # lid_pogo_block_x, +-lid_pogo_block_halfwidth
FAR_BLOCK = ((-10.885, -9.35), (-2.3, -1.43))
# The battery lid's block rests on the cell's tab foot, and the tab rises to
# the cell top by x ~1.5; that much of the cell is left out of its clearance.
CELL_TAB = ((-2.0, 1.6), (-10, 10))
SHOULDER_PROBE = box(((2.38, 2.88), (2.6, 6.6)), -5, 5)  # body shoulder at x 2.365

# Margins.
INSERT_PROUD_ALLOWANCE = 1.0       # inserts may stand this far above the post tops
MIN_INSERT_GAP = 0.5
MIN_CELL_GAP = 0.1                 # base to either cell
MIN_LID_CELL_GAP = 0.2             # battery lid over the cell, tab excluded
MIN_TOP_PART_GAP = 0.3             # lids to top-side parts away from the pogo block

BASES = {
    "deep": ("BitTag-base.stl", 1.0),
    "prestagv6": ("BitTag-base-prestagv6.stl", 0.8),
}
# step, J401 x (cell tab pads), the bases it is checked on
BOARDS = [
    ("BitTagv7", "tag-BitTagv7.step", 0.17, ["deep", "prestagv6"]),
    ("BitTagNG", "tag-BitTagNG.step", 0.38, ["deep", "prestagv6"]),
    ("PresTag", "tag-PresTag.step", 0.17, ["deep", "prestagv6"]),
    ("PresTag_v5", "tag-PresTag-v5.step", 0.17, ["deep", "prestagv6"]),
    ("PresTag_v6", "tag-PresTag-v6.step", 0.17, ["prestagv6"]),
]

fit = Fit("BitTag")
bases = {k: (StlPart(f), c) for k, (f, c) in BASES.items()}
lid = StlPart("BitTag-lid.stl")
lid_nb = StlPart("BitTag-lid-nobattery.stl")
proud = compound(Part.makeCylinder(3.0, INSERT_PROUD_ALLOWANCE, Vector(POST_X, s * POST_Y, POST_TOP))
                 for s in (-1, 1))

for name, step, j401_x, base_keys in BOARDS:
    tag = Tag(step)
    cells = [("MS621", tag.cell), ("MS920SE", ms920(j401_x, tag.cell.BoundBox.ZMin))]
    off_block = tag.without(BLOCK)
    group = fit.group(name)
    fit.add_tag(tag, name + "_", group, cells)
    fit.section("=== %s: board top %.3f, %s" % (name, tag.copper_top, ", ".join(
        "%s top %.3f" % (n, c.BoundBox.ZMax) for n, c in cells)))

    for bk in base_keys:
        base, compression = bases[bk]
        side = TagBase(POGO, POGO_FREE_HEIGHT - compression, PINS)
        fit.section("-- %s on the %s base (seat %.2f, compression %.2f of %.2f max):"
                    % (name, bk, side.seat, compression, POGO_MAX_STROKE))
        fit.tag_base_checks(base.solid, tag, side)
        for cname, cell in cells:
            fit.clear("base vs %s" % cname, base.solid, cell, MIN_CELL_GAP)
        fit.end_stop("shoulder stop", base.solid, tag, SHOULDER_PROBE)

        # Lids: each seats where its pogo block first meets the tag.
        poses = [("no-battery lid", lid_nb, LID_NB_DROP, tag.shape, None)]
        for cname, cell in cells:
            poses.append(("battery lid, %s" % cname, lid, LID_DROP, compound([tag.shape, cell]), cell))
        for label, part, drop, contact, cell in poses:
            seat = top_under(contact, BLOCK)
            placed = part.at((0, 0, seat + drop))
            s = placed.solid
            fit.info("%s: block on z %.3f, underside z %.3f" % (label, seat, seat + drop),
                     "%.3f above the post tops" % (seat + drop - POST_TOP))
            fit.clear("%s vs board, off the block" % label, s, off_block)
            fit.clear("%s vs top-side parts, off the block" % label, s,
                      tag.components.cut(box(BLOCK)), MIN_TOP_PART_GAP)
            if cell is not None:
                fit.clear("%s vs cell (tab excluded)" % label, s, cell.cut(box(CELL_TAB)), MIN_LID_CELL_GAP)
            fit.lid_checks(label, s, base.solid, side)
            fit.clear("%s vs inserts %.1f proud" % (label, INSERT_PROUD_ALLOWANCE), s, proud, MIN_INSERT_GAP)
            fit.block_gap("%s: far block to board top" % label, s, FAR_BLOCK, tag.shape)
            if bk == base_keys[0] and label == "battery lid, MS621":
                fit.add(name + "_Lid", placed, group)

        if bk == base_keys[0]:
            fit.add("%s_Base_%s" % (name, bk), base, group)
            fit.add_tag_base(side, name + "_", group)

fit.finish()
