---
type: worklist
status: current
summary: Open work on the hardware documentation and board designs, including design reviews that name the wrong board, boards with no review, retired KiBot files, and a directory-name collision.
---

# Hardware Worklist

Delete an item when it is done.

## Design reviews

- **The u375 breakout review is the wrong board's.**
  `BoardDesigns/Bases/tag-breakout-u375-smps-v1/` carries
  `tag-breakout-l432-u375-lipo-v1-design-review.md`, copied from a sibling. It
  is not just misnamed: it analyses `SiP32432` (three mentions) and
  `TPS7A0218`, which is the LDO design. `-v1` actually carries a `TPS62840YBGR`
  and a 2.2 µH inductor, which is what the `-smps` in its name refers to. The
  page `docs/src/bases/tag-breakout-u375-smps-v1.md` was corrected to match the
  board; the review has not been. Rerunning it is the fix, not renaming the
  file.
- **The LiPo tag base review calls the board `tagbase-jlcpcb-v7`.** Four times
  in `BoardDesigns/Bases/tagbase-lipo-v1/tagbase-lipo-v1-design-review.md`, and
  again in `.kicad-happy.json` and `tagbase-lipo-v1.xml` beside it. Prose only
  — the file names and the analysis are right.
- **Six documented boards have no design review.** `BitTagv7`, `CompassTag`,
  `tagbase-jlcpcb-v3`, `tag-breakout-l432v2`, `IMUTagNandBMP581-breakout` and
  `steval-daughter-v2`. Each page says so rather than linking one, so nothing
  is broken; it is a gap, not a fault. `BitTagv7` and `CompassTag` are the
  ones most worth having, being the tags most built.
- **The PresTag-v6 review is open** (2026-12-19,
  `BoardDesigns/Tags/PresTag-v6/PresTag-v6-design-review.md`). Its release, r1
  (code PU1), waits on it. To close it:
  - **D1:** U1's MPN reads `AT25FF321A-UUN-T (Mouser)` and its value
    `at25ff321D-UUN`; both should name the AT25FF321A.
  - **D2:** no part has a Manufacturer or an LCSC number. Which the fab needs
    depends on the fab chosen for r1 (PCBWay: MPN and Manufacturer; JLCPCB:
    LCSC; CircuitHub: MPNs).
  - **R1:** C4 (47 µF, new in v6) leaks across the cell; the tag rests at
    0.11–0.13 µA. Measure an assembled v6 against a v5 at rest before a
    production run.
  - **R2:** C4's courtyard is 0.37 mm from the board edge on a 0.4 mm board
    delivered in panels; a cracked capacitor shorts the cell. Move it at least
    1 mm in, or ask the fab for routed tabs away from that edge.
  - **Questions for the designer:** why C4 was added; whether U2 is the
    LPS27HHWTR (value, footprint) or the LPS27HHTWTR (MPN, firmware); whether
    the connecting board's pogo fixture clears C4; whether PA3 tied to GND is
    intended. The answers go into the report's "Designer responses" and the
    durable ones into `.kicad-happy.json`.
  - Cleanups the report lists: the `+2V5` symbol on VIN, the `lib_fp` and
    Q501 library links, the leftover KiBot, KiCad 5 and `gerbers/` files.
  - Then the tag `review/PresTag-v6-<date>` (the `design-review` skill), and
    `docs/src/tags/prestag.md`, which still says no review has been written,
    links the report.

## Board designs

- **imutag-smps's bottom text prints backwards.** Its B.SilkS text
  "IMUTag v1" is not set to mirror in the layout, so it reads reversed on the
  boards (found reading the order gerbers, 2026-12-18). Mirror it at the next
  revision.

- **The container and the workstation disagree about how to draw a board.**
  A trial regeneration in a `kicad/kicad` container reproduced all thirteen
  schematic PDFs word for word but none of the nineteen renders. Two causes,
  both found:

  - models on footprints marked `dnp` were not drawn, so CompassTag's and
    BitPresTagBMP585's coin cells vanished and those renders lost 500+ pixels
    of height;
  - the board stackup's `Black` solder mask was ignored and came out green.

  Both are appearance defaults rather than anything broken: every model
  resolves, filename case matches on disk exactly, and `git ls-files` agrees
  with the working tree, so a Linux clone gets identical names.

  `--preset follow_pcb_editor` is now passed explicitly instead of relying on
  kicad-cli's `follow_plot_settings` default, which should settle the first.
  **This has not been verified** — it needs a local regeneration (do the
  committed figures change?) and then one container run. The stackup colour is
  unexplained; the KiCad version in the image has not been compared with the
  workstation's, and that is the first thing to check.

  Until it is settled, the weekly `Board figures (drift check)` job will report
  differences. That is the job working correctly, but a check that is always
  red gets ignored, so this is worth closing.
- **Fifty-six `.kibot.yaml` files are still in the tree.** KiBot no longer
  drives anything from CMake. They were left to run by hand if wanted; if that
  is not wanted, they are dead weight, and several are named for the board they
  were copied from rather than the one they sit beside.
- **Copied-directory artefacts more generally.** `CMakeLists.txt`, `kibot.yaml`
  and review files named for a sibling turned up repeatedly while the thirteen
  documented boards were being normalized. Only the documented boards were
  swept; the rest of `BoardDesigns/` has not been.

## Cases and orders

- **Case release codes and STEP files** (decision 0015 on the project site,
  proposed). Its plan, as separate work: the code alphabet, `Mechanical/cases.toml`
  and its check; stamping the identity into build123d's STEP export; porting
  each case to build123d, starting with UIUCTag, with a `release_code`
  engraving placed per part; print orders in `orders.toml` and the
  `fab-orders` skill, then the past plastic orders from JLCPCB and PCBWay;
  the first case release.
- **Tag the retroactive releases.** `orders.toml` now names every order's
  release and source commit (decision 0014, plan item 4), the uncertain ones
  marked. `hw_release.py tag --apply`, then push `refs/tags/hw/*`, once the
  user has looked them over.
- **Releases made by the packager** (decision 0016 on the project site). Done:
  `fab_package.py`, `fab-profiles.toml`, `jlcpcb-rotations.toml`, and
  `hw_release.py release` and `package`. Open:
  - the GitHub ruleset on `refs/tags/hw/*` (no update, no delete), needing the
    user's go-ahead;
  - **SOT-23 rotation, open:** orders until August 2026 were sent with 180,
    the December tables say 270; perhaps the SOT-23 footprints the newer
    designs use changed. Compare the footprints' pad orientation across those
    designs, and check in JLCPCB's preview. ADXL362 and the slide DIP switch
    likewise (`jlcpcb-rotations.toml`'s header);
  - **remove the committed plugin folders** (`jlcpcb/`, `pcbway_production/`,
    `production/`, now ignored) once nothing reads them: the files sent are
    in the data repository's `orders/`, and `fab_package.py selftest` falls
    back to them only without it;
  - each design's title blocks (`hw_release.py titles`) and silkscreen
    `${BOARD_CODE}${RELEASE_NUM}` text, set at its next release;
  - the rest of the `fab-orders` skill's rewrite (plan item 5);
  - release documentation (plan item 3): made by the packager now; still to
    do are publishing it for the tagged releases, `boards.json`'s latest
    release, the sites fetching the assets and `board_3d()`. Most documented
    boards have changed since their last release (`hw_release.py status`),
    some perhaps only by format upgrades or model paths: telling those from
    real changes (the geometry JSON and the netlist) decides what the pages
    can show;
  - CI rebuilding a tag (item 6).

## Documentation

- **The BitTag firmware still calls the board V6.** `BOARD_NAME` and
  `FIRMWARE_STRING` in `embedded/tags/BitTag/inc/custom.h` (software
  repository) read `BitTag V6`, and `BITTAG_V6` is recorded in
  `custom-defines.md` as informational or obsolete. The board is a v7, so every
  power measurement log and every `tag-info` identifies it by the wrong
  revision. Harmless until someone tries to match a measurement to a board —
  which cost an exchange while writing the power pages.

- **The umbrella's hardware link is still the placeholder.** `mkdocs.yml` in
  `tag-designs.github.io` points at `https://tag-designs.github.io/hardware/`
  under a single "Hardware Documentation" entry, agreed when the hardware site
  did not yet exist. It now has Tag Designs, Base Boards and Prototype Boards
  sections worth pointing at directly.
- **Tag assembly and `building/hardware/` have not moved** from the umbrella
  into the hardware site, which the umbrella strategy has as step 5.
- **The Licenses page has no citation.** `docs/license/index.md` carries a
  "Citation pending" admonition asking readers to get in touch. It needs the
  real preferred citation.

## Generated figures

- **Regenerating figures needs KiCad and Pillow locally.** `cmake --build
  build-boards --target board-docs` redraws the renders and re-exports the
  schematic PDFs; both are committed, because the workflow that publishes the
  site has no KiCad. The `Check board figures` job reports when a figure has
  fallen behind its design but cannot fix it. Running this in CI, in a
  `kicad/kicad` container, would remove the committed binaries and the manual
  step — it was deferred, not rejected.
