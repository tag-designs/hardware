---
type: readme
status: current
summary: The IMUTag case for imutag-smps on the lipo tag base, listing the parts to print, what was wrong with the legacy August case, derived geometry and checks; the LDO imutag is not covered.
---

# IMUTag case (imutag-smps)

## What to print

| part | engraved | use |
|---|---|---|
| `IMUTag-base.stl` | `IMUTAG` (underside), `*` at the pogo end | every board |
| `IMUTag-lid.stl` | `IMUTAG` | board with its LiPo fitted |
| `IMUTag-lid-nobattery.stl` | `IMUTAG` `TEST` | board without a LiPo |

The base and lids fit `BoardDesigns/Tags/imutag-smps` (21.5 × 11.5 × 0.4) on
the lipo tag base (`6pin_tagpoints_double_screws`). The LDO `imutag`, an 18 × 9
board, is not covered.

At the pogo end both lids press the board through the same two feet. At the
far end the battery lid bears on the LiPo pouch with its flat underside, and
the no-battery lid bears on the bare J401 pads, where the pouch tab would be.

```
make            # base and both lids
make check      # OpenSCAD interference check against a box model of the tag
make assembly   # FreeCAD fit check against the real board and LiPo model
```

Replaces the August case, kept in `legacy/` with its STLs, FreeCAD model and
STEP files. Coordinates are centred on **J201** (KiCad 159, 107.25): case x =
KiCad x − 159, case y = 107.25 − KiCad y, z = 0 at the board underside.

## What was wrong with the old case

| | old (`legacy/`) | new |
|---|---|---|
| pogo window in the committed `IMUTag-base.stl` | x 7.25 from board centre: **1 mm off J201** (8.25). The `.scad` was corrected after the STLs were exported, and they were never rebuilt | on J201 |
| pogo compression | 0.8 | 1.0: 0.3 past mid stroke, 0.4 short of the stop |
| lid pogo block | 2 × 10.5 across x 7.25…9.25. It came down on **U2 (BMM350 magnetometer)**, C4, C505 and C506 | two feet on bare board, straddling the pins, ≥ 0.25 clear of every courtyard |
| lid far block | underside z 2.8 at x −7.8…−5.8 (board centre): **onto the edge of the LiPo** (pouch top ~4.1) | battery lid: its flat underside bears on the pouch top. No-battery lid: a block on the J401 pads |
| no-battery lid | none | yes |
| text | regular 2 mm, 0.5 deep (prints too thin) | bold, 0.8 deep |

## Derived geometry

- **Seat height** 5.27 = 6.27 − 1.0 (855 drawing tip 4.72 + 1.55). With 1.0
  compression the pins reach their rated working point even with the board
  0.3 high. The insulator top is at z −0.98, which clears C12 (0402 under the
  insulator corner) by 0.44.
- **Groove**: the board outline (1 mm corners) + 0.076 (3 mil) per edge. Both board
  ends are walled to the base top (z 1.0).
- **Under-board pocket**: the B.Cu envelope + 0.2, 1.5 deep. The deepest part
  is U6, 0.86. The pocket runs into both harness slots, so no free-standing
  bars are left.
- **Harness slots** cover J301–J304 (r 0.55). The pogo-end slot stops at x 2.2,
  leaving a ledge under the board end.
- **Alignment pins**: the lipo base's (−8.5, ±10) pair, carried in the
  secondary post bosses. The (−5, ±6.5) pair would fall inside this board's
  groove.
- **LiPo** (`lipo.step`, 9 × 10.5 × 2.5): lies flat on the board top at
  x −15…−6, |y| ≤ 5.35, with its tab on J401. It rests on L1, the tallest part
  under it, so its top is at z 4.09. The KiCad model floats it 0.3 lower,
  through L1.

### The lids

The board top over the pins is full (U2, C4, C505, C506, R2, R3), so each lid
presses bare board through two feet, one on each side of the pins:

| foot | x | y | clear of |
|---|---|---|---|
| inboard | −1.99…−1.29 | −5.5…−2.2 and −0.16…5.5 | U3, U2, R2/R3 (0.25) |
| outboard | 1.57…2.25 | ±3.45 | C4, J301/J302, board end (0.25) |

Because the feet straddle the pins they hold the board flat without a moment.
Above the parts (U3 is the tallest there, top z 1.21) the feet join a slab
whose underside is at z 1.6.

The lids float on their screws, which are at x −5, between the feet and the
far end, so tightening the screws loads both ends. Each lid ends at its far
bearing area: the battery lid at the pouch's far edge (x −15), the no-battery
lid at its J401 block (x −18.75).

- **Battery lid.** Its flat underside bears on the pouch top, across the whole
  9 × 10.5 pouch. A pouch sitting high or low only tilts the lid, by about 1°
  per 0.15, and the feet still reach the board. Nothing else on the lid comes
  within 0.3 of the pouch's sides or tab, for any placement within ±1.0.
- **No-battery lid.** A far block bears on the bare J401 pads (x −18.75…−15.75,
  y −2.7…2.9, 0.25 in from the board end). It is 0.2 short, so the pogo end
  seats first and screw tension closes the gap.

| | battery lid | no-battery lid |
|---|---|---|
| underside, seated | z 4.09 (on the pouch) | z 2.8 |
| above the post tops | 3.09 | 1.8 (inserts may stand 1.0 proud with 0.5 to spare) |
| dowel tops (3/8″, z 2.66) | clear | through r 1.1 relief holes |
| screw stack, lid top to post top | 6.1 | 4.8 |

## Checks

**`make check` passes.** It covers the base against the box-model tag and the
LiPo, with the LiPo moved ±1.0 in x and y for hand placement. It checks the
insulator against the bottom parts, and both lids against:
- the board;
- every part, grown 0.2;
- the base;
- inserts 1.0 proud plus 0.5;
- the dowel tops.

The battery lid is also checked against the LiPo grown 0.3 on its sides and
flush on top, where it bears. The compression
band (0.7…1.1) and the no-battery lid's insert clearance are encoded as rules.

Negative controls, each of which must produce geometry (all do):

| override | fails on |
|---|---|
| `lid_battery_z=3.9` | battery lid 0.2 into the pouch |
| `lid_nb_z=2.0` | no-battery lid on 1.0-proud inserts |
| `lid_foot_minus_x=[-1.2,-0.5]` | foot on U2 / R2 |
| `lid_far_block_gap=-0.1` | far block into the J401 pads |
| `pogo_compression=0.6` | compression rule |

**`make assembly`**, 2026-11-03, against the KiCad STEP export (every model)
and `lipo.step` resting on L1: **ALL CLEAR.**

| | gap |
|---|---|
| base vs board and parts | 0.040 (groove floor; sides 0.076) |
| base vs LiPo | 0.74 |
| insulator vs bottom parts | 0.44 |
| 855 model vs base | 0.10 |
| end stops, board edge to wall | 0.076 both ends, walls to z 1.0 |
| lid feet vs nearest part | 0.315 |
| battery lid on the pouch | the model pouch stands 0.09 proud (L1 1.63 tall, board 0.35 in KiCad's STEP): lid tilts 0.6° |
| battery lid vs pouch sides and tab | 0.50 |
| no-battery lid vs dowels / 1.0-proud inserts | 0.42 / 0.75 |
| no-battery far block to J401 pads | 0.16 |

## Not covered / limits

- **The LiPo model is a hand-drawn block.** The real pouch is soft, placed by
  hand and may swell. The battery lid bears on it, so a different thickness
  only changes the tilt. Anything beyond about 0.3 should go into
  `lipo_thickness`, to keep the lid level and the screws reaching.
- **Dowel length on the lipo base is assumed 3/8″.** Either way the lids have
  relief holes over the dowels.
- **Lid feet are 0.68–0.70 wide** and stand 1.2 below the slab. They are
  printed pointing up with the lid, so they are loaded in compression.
- The base-PCB model (`Components/tag-pins-double-screws.step`) is placed for
  the picture only; no check depends on it.
