# Fit check of the IMUTag case with imutag-smps against the real parts.
#
#   make assembly        (exports the tag STEP from KiCad, then runs this)
#
# Run from this directory with freecadcmd. Builds IMUTag-assembly.FCStd,
# writes assembly.log, and exits non-zero if any requirement fails. The
# machinery is in ../tools/fitcheck.py. Coordinates match IMUTag.scad: centred
# on J201, +x toward the pogo end, z = 0 at the board underside.
import os
import sys

sys.path.insert(0, os.path.join(os.getcwd(), "..", "tools"))
from fitcheck import (Fit, StlPart, Tag, TagBase, DOUBLE_SCREWS, PACKAGES,  # noqa: E402
                      POGO_FREE_HEIGHT, POGO_MAX_STROKE, axes_matrix, bbox, box, compound,
                      step_shape, top_under, transformed, Part, Vector)

# Mirrors IMUTag.scad.
POGO = (0.0, 0.0)
COMPRESSION = 1.0
POST_X = -5.0
POST_Y = 10.0
POST_TOP = 1.0                     # base_top_z
PINS = [(-8.5, -10.0), (-8.5, 10.0)]  # lipo-base alignment pins
BOARD_TOP = 0.4
LID_DROP = {False: 4.09 - BOARD_TOP,  # lid_battery_z (pouch top) - board top
            True: 2.8 - BOARD_TOP}    # lid_nb_z - board top
POUCH_X = (-15.0, -6.0)               # lipo_min/max x, for the tilt
FEET = [((-1.99, -1.29), (-5.5, -2.2)),
        ((-1.99, -1.29), (-0.16, 5.5)),
        ((1.57, 2.25), (-3.45, 3.45))]
FAR_BLOCK = ((-18.75, -15.75), (-2.7, 2.9))  # no-battery lid, on the J401 pads
END_STOPS = [("pogo-end stop", box(((2.5, 3.0), (-2, 2)), -5, 5)),
             ("far-end stop", box(((-19.5, -19.0), (-2, 2)), -5, 5))]

# Margins.
INSERT_PROUD_ALLOWANCE = 1.0
MIN_INSERT_GAP = 0.5
MIN_FOOT_GAP = 0.2                 # lid feet and underside to every component
MIN_LIPO_GAP = 0.3                 # lid to the pouch's sides and tab
MIN_BASE_LIPO_GAP = 0.1

fit = Fit("IMUTag")
tag = Tag("tag-board.step", cell_prefix=None)

# The pouch rests on the tallest part under it (L1; the import names its
# model "part001", so find it by height, not label).
l1_top = top_under(tag.components, ((-15.0, -6.0), (-5.15, 5.35)))
# LiPo: lipo.step as the board's (hidden) J401 model places it -- model x
# runs to -x, model y is the thickness (down), model z across the board --
# raised so the pouch rests on L1 rather than through it.
lipo = transformed(step_shape(os.path.join(PACKAGES, "lipo.step")),
                   axes_matrix((-1, -3, -2), (-16.0, 0.1, l1_top - 0.4)))
pouch = lipo.common(Part.makeBox(20, 20, 20, Vector(-15.5, -10, l1_top - 0.01)))
side = TagBase(POGO, POGO_FREE_HEIGHT - COMPRESSION, PINS, pcb=DOUBLE_SCREWS)
base = StlPart("IMUTag-base.stl")
lids = {False: StlPart("IMUTag-lid.stl"), True: StlPart("IMUTag-lid-nobattery.stl")}

fit.out("board top %.3f; L1 top %.3f; LiPo %s, pouch top %.3f"
        % (tag.copper_top, l1_top, bbox(lipo), pouch.BoundBox.ZMax))
fit.out("seat %.2f, compression %.2f of %.2f max" % (side.seat, side.compression, POGO_MAX_STROKE))

fit.section("Base:")
fit.tag_base_checks(base.solid, tag, side)
fit.clear("base vs LiPo", base.solid, lipo, MIN_BASE_LIPO_GAP)
for label, probe in END_STOPS:
    fit.end_stop(label, base.solid, tag, probe)

proud = compound(Part.makeCylinder(3.0, INSERT_PROUD_ALLOWANCE, Vector(POST_X, s * POST_Y, POST_TOP))
                 for s in (-1, 1))
board = compound([tag.pcb, tag.pads]).translated(Vector(0, 0, -0.001))
for nb, label in ((True, "no-battery lid"), (False, "battery lid")):
    # Seats where its feet first meet the board.
    seat = max(top_under(tag.shape, f) for f in FEET)
    z = seat + LID_DROP[nb]
    fit.section("%s: feet on z %.3f, underside z %.3f, %.3f above the post tops"
                % (label, seat, z, z - POST_TOP))
    if not nb:
        # The underside bears on the pouch top. Where the pouch stands proud
        # of the design height, the lid tilts about the feet onto it; check
        # it raised by that much, which only opens the gaps at the pogo end.
        proud_by = pouch.BoundBox.ZMax - z
        span = (POUCH_X[0] + POUCH_X[1]) / 2 - FEET[0][0][0]
        fit.info("pouch top %.3f against the design height" % pouch.BoundBox.ZMax, "%+.3f" % proud_by)
        fit.info("lid tilt onto the pouch (deg)", abs(proud_by / span) * 57.2958)
        z += max(proud_by, 0) + 0.001
    placed = lids[nb].at((0, 0, z))
    s = placed.solid
    fit.clear("%s vs components" % label, s, tag.components, MIN_FOOT_GAP)
    fit.clear("%s vs board and pads" % label, s, board)
    if not nb:
        fit.clear("%s vs LiPo (bears on the pouch top)" % label, s, lipo)
        # Everything but the flat underside keeps MIN_LIPO_GAP from the
        # pouch's sides and tab.
        fit.clear("%s vs LiPo sides and tab" % label, s,
                  lipo.cut(Part.makeBox(40, 40, 1, Vector(-30, -20, pouch.BoundBox.ZMax - 0.5))),
                  MIN_LIPO_GAP)
    fit.lid_checks(label, s, base.solid, side)
    fit.clear("%s vs inserts %.1f proud" % (label, INSERT_PROUD_ALLOWANCE), s, proud, MIN_INSERT_GAP)
    if nb:
        fit.block_gap("%s: far block to J401 pads" % label, s, FAR_BLOCK, tag.shape)
    else:
        fit.add("Lid", placed)

fit.add_tag(tag, "tag_", cells=[("LiPo", lipo)])
fit.add("Base", base)
fit.add_tag_base(side)
fit.finish()
