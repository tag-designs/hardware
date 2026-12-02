# UIUCTagv2 tag case

A base (adapter), a standard lid and a no-battery lid for
`BoardDesigns/Tags/UIUCTagv2`. The board is a 16.75 × 9.5 body with a
2.75 × 3.975 tab at the pogo end, 19.5 × 9.5 overall. The case is for the
single-pin-pair tag base (`6pin_tagpoints_new_offset`).

```
make            # UIUCTagv2-base.stl, UIUCTagv2-lid.stl, UIUCTagv2-lid-nobattery.stl
make check      # quick OpenSCAD interference check against a box model of the tag
make assembly   # full fit check in FreeCAD against the real parts (see below)
```

`make check` also fails on any OpenSCAD `WARNING`. To see the parts assembled,
with the tag drawn as simple solids, run with `-D makeassembly=true`. Add
`-D lid_no_battery=true` to show the second lid instead.

Coordinates are board-centred, with +x toward the pogo/battery end:

- case x = KiCad x − 148.75
- case y = 108.25 − KiCad y
- z = 0 is the board underside

## Relation to `Mechanical/UIUCTag`

UIUCTagv2 has the same circuit as UIUCTag on a smaller board (−10.4 % area).
The far edge is unchanged in KiCad. The pogo end was cut back 2.25 mm and the
cell end became a tab. J201 moved 1.5 mm toward the far end and now sits under
J401's pads. J401 itself did not move, so the cell now sits over the tab. The
designer confirmed on 2026-12-02 that the tab is the **battery support and
end stop** (`BoardDesigns/Tags/UIUCTagv2/UIUCTagv2-design-review.md`, Q1).

The base is keyed to J201, so relative to the board the posts, dowels, pogo
window and inserts all move 1.75 mm toward the far end.

| | UIUCTag | here | why |
|---|---|---|---|
| Board | 19 × 10 rectangle, centre KiCad (148.5, 108) | body x −9.75…7.0, y ±4.75; tab x 7.0…9.75, y ±2.0; centre (148.75, 108.25) | New outline |
| Board groove | rectangle + 0.038 | `board_outline_2d()` + 0.038, tab included; square inside corners where the board has radius-1 fillets | Groove follows the board |
| `pogo_center` (J201) | x 6.9 | x 5.15 | Moved |
| Harness holes | x −8.07 / 5.78, y ±3.75 | x −8.32 / 5.53, y 3.5 average (J301 −3.44, J302 3.56, J303 −3.42, J304 3.56) | Moved |
| B.Cu envelope | x −8.22…3.79, y −3.95…3.92 | x −8.47…3.54, y −3.70…3.55 | From `board_geometry.py` |
| Battery-end stop | Base wall across the board end | Base walls on three sides of the tab: the tip is the stop, and the sides locate it in y. The tab rests on the base | The tab is the battery support and end stop |
| Battery relief | Starts at the board end | Starts at the body end (x 7.0) | The cells overhang the base beside the tab, which would otherwise stand at z 1 |
| Cell centres | MS621 x 9.3, MS920 x 11.33 | x 9.05, x 11.08 | J401 at x 4.05 |
| Lid pogo-end block | Centred on J201, wholly on the cell | x 6.0…8.0, wholly on the cell, 0.85…2.85 beyond J201 | A block centred on J201 (x 4.15…6.15) would land on the cell's rim, which starts at x 5.37 |
| No-battery lid pogo block | Over J201, ±2.95 | Over J201, ±2.62 | 0.25 clear of the nearest pogo-end hole (J301, y −3.44) |
| Lid far block | x −9.25…−7.82 | x −9.5…−8.07 | 0.25 in from the board end and 0.25 clear of C7 (now x −7.82) |
| `case_margin_width` | 7 | 7.5 | Keeps the base 17.08 wide, so the base marker keeps 0.54 clearance to the relief arc and to the edge |
| Lid body width | `board_width` (10.08) | 10.08, fixed | Keeps the margin around the no-battery lid's `TEST` text (9.08 long) |
| Text | `UIUC` | `UIUCv2` (12.33 long; about 13 fits) | v1 and v2 cases must not be confused |
| Top-side parts model | | Re-read from `board_geometry.py` | Every part moved by (−0.25, +0.25) in case coordinates |

Unchanged from UIUCTag:

- base block and length margin, pogo window and height (6.27 − 0.70 mid stroke)
- posts, insert and screw holes, alignment pins (−5, ±6.5) from J201, crossbar and boss reinforcement
- the pocket running on into the pogo-end slot
- battery stop and tab-notch heights, the 1.95 / 2.6 pogo-block drops, the 0.2 far-block gap
- text font and depth, marker sizes and placement rules

## Derived geometry

- **Coin cell.** The centres come from the tabs soldered to J401 (x 4.05):
  MS621F at x 9.05 and MS920SE-FL27E at x 11.08. The relief is the hull of
  both rims + 0.4.
- **Pogo-end slot.** The slot covers J301/J302 and spans x 4.88…7.38. That
  removes the base beside the body's shoulders at x 7.0, so the board's
  pogo-end location comes from the tab alone.
- **Tab support.** Base material under the tab runs from x 7.38 to the tip at
  9.75, 2.37 long, at the full depth below the board. The walls stand to
  z 0.35 on the sides and the tip, and to z 0.25 where the cell tabs cross
  the tip (|y| < 1.5).
- **Far-end ledge.** The board rests on 0.82 mm of base between the board
  groove (x −9.79) and the far harness slot (x −8.97). UIUCTag had 0.78.
- **Side ledges.** The pocket is the B.Cu envelope + 0.2, so the ledges are
  0.85 (−y) and 1.00 (+y).
- **Bottom-side parts.** The tallest is U2 (ADXL362), at 1.06. The 1.5 pocket
  leaves 0.44 under it.
- **Standard lid.** The pogo-end block sits on top of the cell at x 6…8 and
  sets the lid height: the underside is 1.95 above the cell top, as on
  UIUCTag, so the screws reach as before. The load goes through the cell's
  tabs to J401, 1.1 from J201, and through the board tab to the base beneath
  it. The far block's drop is 1.95 + 2.85 (the MS920 stack) − 0.2.
- **No-battery lid.** The pogo-end block bears on the board top directly above
  J201, with UIUCTag's 2.6 drop. The far block is 0.2 shorter than that.

## Checks

`make check` passes for both lids with no warnings. Each negative control
below must produce geometry:

| override | result |
|---|---|
| `battery_stop_height=1.0` (stop above the board top) | collides |
| `lid_far_block_x=[-9.25,-7.5]` (far block over C7) | collides |
| `lid_nb_pogo_block_drop=1.9` (no-battery lid lowered) | collides with U3 |
| `board_edge_clearance=-0.1` (groove smaller than the board, tab included) | collides |
| `-D lid_nb_far_block_drop=nope` (undefined value) | fails on the WARNING |

A control that moves an outline parameter such as `board_body_end_x` does
**not** collide, and that is expected: the tag model and the groove are drawn
from the same `board_outline_2d()`, so they move together.

`make assembly` runs in FreeCAD against KiCad's STEP of the board with every
component, both cells, the base PCB, the 855 connector and the dowels. Besides
UIUCTag's requirements it adds three of its own:

- a wall beyond the tab tip;
- walls on both sides of the tab, each no higher than the board top;
- base material under the tab.

Last run, 2026-12-02: **ALL CLEAR**.

| | MS621 | MS920SE | no battery |
|---|---|---|---|
| base vs board and components | 0.038 | 0.038 | — |
| base vs cell | 0.185 | 0.185 | — |
| tab tip and both tab sides to wall | 0.038 / 0.038 / 0.040, walls z 0.35 | same | — |
| base under the tab | 6.0 mm³ | same | — |
| lid vs board and components | 0.135 | 0.285 | seated on the board over J201 |
| lid far block to board top | 0.135 | 0.285 | 0.240 |
| lid vs base | 0.288 | 0.288 | 0.288 |
| lid vs dowels | 2.730 | 2.880 | 0.635 |
| no-battery lid vs top-side parts (U3) | — | — | 0.445 |
| no-battery pogo block to J301/J302 holes | — | — | 0.270 |

The pogo plungers land on the J201 pad centres, with 0.70 compression. The
connector clears the base by 0.101, the drawn insulator clears the bottom-side
parts by 0.808, and the dowels clear the board by 0.956.

## Settled

Carried over from UIUCTag:

- the 0.2 far-block gap
- the 2.6 no-battery drop
- the footprint on the tag base

They are recorded in `../UIUCTag/README.md`.
