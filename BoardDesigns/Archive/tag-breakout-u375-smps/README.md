# tag-breakout-u375-smps (archived)

**This is not the SMPS breakout. It is an unmodified copy of
`tag-breakout-u375-v2` that was never developed, and it was never fabricated.**

The SMPS breakout that was designed and built is
[`Bases/tag-breakout-u375-smps-v1`](../../Bases/tag-breakout-u375-smps-v1/), ordered on
2026-08-21. Use that board, or [`Bases/tag-breakout-u375-v2`](../../Bases/tag-breakout-u375-v2/),
for anything real.

## What this directory contains

It was created on 2026-08-18 (commit `4086182`, "added smps breakout board") by copying
`u375-v2`'s directory. It was then left alone while the work went into `smps-v1`.
Compared with `u375-v2` on 2026-11-05:

- **Schematic.** The same components and the same nets. There is no buck converter: the
  tag supply is still the SiP32432 load switch and the TPS7A0218 LDO.
- **PCB.** The same 55 footprints in the same places, all 576 tracks and vias, the same
  outline and stackup, and the same silkscreen, down to the title "BitTag Breakout U375
  1v8 V2" and the date 7/28/26.
- **Fab outputs.** `jlcpcb/production_files/` holds only copies of the `u375-v2` and
  `l432-u375-lipo-v1` packages. Nothing in it was generated from this project.
- **Design review.** `tag-breakout-l432-u375-lipo-v1-design-review.md` is that board's
  review, copied in. It is not a review of this board.

Only the file names differ (`tag-breakout-u375-smps.*`). That is why the directory was
easy to mistake for the SMPS design.

## Why it is kept, not deleted

It is kept so that history and old references still resolve. Commits before 2026-11-05
refer to it as `BoardDesigns/Bases/tag-breakout-u375-smps`, and the UIUCBreakout design
review lists it in its analyzer survey. It is not built by `BoardDesigns/CMakeLists.txt`.

It sits at the same depth as the `Bases/` boards, so its `${KIPRJMOD}/../../` library
tables and its `datasheets` symlink still resolve, and it still opens in KiCad.

See [`Bases/README.md`](../../Bases/README.md) for the full comparison of the U375 and
L432 breakouts.
