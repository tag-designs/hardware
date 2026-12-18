---
type: review
status: current
summary: Design review (2026-12-02) of UIUCTagv2, a layout-only shrink of UIUCTag to 19.5 x 9.5 mm, finding it ready to fabricate but needing a new case and a fab package carrying v1's JLCPCB rotation fixes.
---

# UIUCTagv2 Design Review

**Project:** UIUCTagv2 (KiCad 10, single sheet, 4-layer 0.4 mm PCB, 19.5 × 9.5 mm overall)
**Date:** 2026-12-02
**Baseline:** UIUCTag (v1), reviewed 2026-10-14 (`../UIUCTag/UIUCTag-design-review.md`),
committed on `main` as `51ecf78`.
**Analyzers run:** `analyze_schematic.py`, `analyze_pcb.py --full`, `cross_analysis.py`,
`analyze_emc.py`, `analyze_thermal.py --ambient 38`. All ran as run
`2026-12-02_1329`, and both `project_settings.source` and `rules_source` are
`UIUCTagv2.kicad_pro`. That run is the **rerun** after the designer moved C3 and R2
away from the top edge and answered Q1 (both 2026-12-02). The first pass was
`2026-12-02_1305`.
**Also run:**
- KiCad DRC (`--schematic-parity`, on the saved fill and with `--refill-zones`) and ERC
- `padnet_crosscheck.py` and `stm32_pinmap.py`
- `analysis/helpers/u2_fit_check.py` and `Mechanical/tools/board_geometry.py`
- netlist and BOM exports through `kicad-cli`, diffed against v1
- the deep-review evidence gate

## Overview

UIUCTagv2 is a **layout-only** revision of UIUCTag, made to shrink the board. The
designer's statement that nothing electrical changed is **raw-file verified**: the
`kicad-cli` netlist and BOM exports of v1 and v2 are identical, with the same 27 parts,
the same nets, values, footprints, MPNs and LCSC numbers. That includes the C4/C404
change to Murata GRM155R60J226ME11D made on v1 on 2026-11-17. Every electrical finding
of the v1 review therefore carries over unchanged. This review covers what the new
layout changes.

## Verdict

**Electrically and as a PCB, the board is ready to fabricate.** These all came back
clean:

- **DRC:** 0 violations, 0 unconnected and 0 parity, on the saved fill and with
  refilled zones.
- **ERC:** 0.
- **Pad nets:** 0 mismatches between schematic and PCB.
- **Pin map:** identical to v1's.
- **Inner planes:** both are still single regions.

All of these held on the rerun after C3 and R2 were moved.

Two things stand between this board and a deployed tag. Neither is a PCB defect:

1. **The v1 case does not fit (W1).** The outline, the J201 pogo pads and the battery
   stop have all moved relative to the board, so `Mechanical/UIUCTag` needs a v2
   successor.
2. **There is no fab package yet (W2).** You removed the production files, as intended.
   Before exporting, add v1's three JLCPCB rotation corrections and re-check stock for
   U1, U302 and U501.

## Critical Findings

| Severity | Issue | Section |
|---|---|---|
| — | No critical findings | |
| WARNING | `Mechanical/UIUCTag` does not fit v2; a new case is needed before deployment | [W1](#w1--a-new-case-is-needed) |
| WARNING | No fab package; the CPL rotation corrections and stock problems from v1 still apply | [W2](#w2--fab-package-rotations-and-stock) |
| CLOSED | ~~Purpose of the pogo-end tab~~. It is a battery support and end stop (designer) | [Q1](#q1--the-pogo-end-tab) |
| CLOSED | ~~C3/R2 0.58 mm from the top edge, narrowing the case ledge~~. Moved 0.625 mm inboard by the designer; now 1.20 mm | [PCB Layout](#pcb-layout) |

## Previous Review Delta

| Change from v1 | Status |
|---|---|
| Schematic, BOM, netlist | **Identical** (raw-file verified, `kicad-cli` export diff) |
| Outline: 19.0 × 10.0 rectangle → 16.75 × 9.5 body + 2.75 × 3.975 tab | New. Area 189.1 → **169.5 mm² (−10.4 %)**; see [PCB Layout](#pcb-layout) |
| J201 moved −1.5 mm x, +0.25 mm y | Pad nets unchanged. Changes the case (W1) |
| J302/J304 moved +0.5 mm y with the top edge | DRC clean |
| J401, U2, C1, C6, C7, C404 moved +0.25 mm y | U2 decoupling distances unchanged |
| C3, R2 moved +0.625 mm y, away from the top edge (C3 also +0.05 mm x); made after the first pass of this review | Courtyards 1.20 mm from the edge (v1 1.08). PM-002 gone |
| Routing: 290 → 281 segments, 35 → 33 vias; 26 vias at the same positions | DRC, parity and padnet clean |
| Design rules and net classes | Identical to v1 |
| Silkscreen `UIUCv1` → `UIUCv2` | |
| Fab packages | Removed (designer). See W2 |

**Analyzer deltas against v1's run** (`2026-10-14_0954`):
- **Schematic:** 19 findings, the same set as v1.
- **EMC:** 54 findings, 47 suppressed and 7 info, the same as v1.
- **Thermal:** 0 findings.
- **Cross-analysis:** 10 → 7 findings. Three plane-split false positives dropped out.
- **PCB:** 34 → 35 findings. The addition is one more CC-002 (SWCLK), triaged below.
  The first pass also had two PM-002 warnings (C3, R2 0.58 mm from the edge). The
  designer then moved both parts, and the rerun no longer reports them.
- **Schematic, rerun:** the same 19 findings. One RC-DET pairs R2 with C3 instead of
  C5. They are identical 0.1 µF caps on `LPS_VDD`, so this is analyzer ordering, not a
  change.

**Deep review:** one finding superseded, three new, and 13 still open. The superseded
finding is "board extended 1 mm, case built", now restated for v2. The 13 still-open
findings are all firmware contracts or house conventions carried over from v1, not
defects.

## Component Summary

27 footprints, 19 on top and 8 on the bottom, the same parts on the same sides as v1:
12 capacitors, 2 resistors, 1 diode, 1 transistor, 5 ICs, plus the J201 pogo pads,
the J301–J304 NPTH harness holes and the J401 MS621 cell. All 21 assembled parts carry
an MPN and an LCSC number.

## Power Tree

Unchanged from v1. The cell (J401, MS621) feeds VBAT, which passes through D401
(CDBQC0130L-HF Schottky) to VIN/VCC. VIN is unregulated, running from about 3.1 V on
a fresh cell down to about 1.9 V at end of life, and carries 91 µF of bulk capacitance.
It supplies U302, U2, U1 and U501 directly, and U3 through R2 gated by PB1. See the v1
review for the per-rail checks.

## Analyzer Verification

- **Component count:** 27 schematic = 27 PCB footprints.
- **Pin-to-net:** `padnet_crosscheck.py` reports 27 footprints and **0 mismatches**.
  KiCad schematic parity reports 0 issues.
- **Netlist:** identical to v1 (`kicad-cli` XML export diff, every node).
- **Pin map:** `stm32_pinmap.py` output is identical to v1's, so the
  [v1 STM32L432KC pin map](../UIUCTag/UIUCTag-design-review.md#stm32l432kc-pin-map) and
  `.kicad-happy.json → mating_design.host_pin_map` stand as written. The tool still
  reports the three SPI1 "collisions" (LPS vs AT25). They are resolved by putting the
  flash on SPI3 (AF6), as before.
- **Stale analysis avoided:** `analysis/` arrived as a copy of v1's, with its manifest
  naming `UIUCTag.kicad_pro`. That run was moved out of the tree, and a fresh one was
  made against `UIUCTagv2.kicad_pro`.
- **Gerber verification:** not applicable, since there are no fabrication outputs.

## Deep Review

The gate verified all 16 findings (one partial) and quarantined none
(`analysis/deep_review.json`, run `2026-12-02_1329`). What changed for v2:

- **Far end unchanged** (restates v1's case-room finding). The far edge stayed at KiCad
  x 139, and U2 moved together with its capacitors. `u2_fit_check.py` gives the same
  numbers on v1 and v2:
  - U2's body is 1.93 mm from the far edge.
  - The far-end base ledge is 0.82 mm, limited by the harness slot.
  - The lid's far block is 1.43 mm, clear of C7.

  *Raw-file verified.* The helper now finds the board file in its own directory instead
  of having `UIUCTag.kicad_pcb` hard-coded.
- **ADXL362 decoupling unchanged:**
  - U2.1 has C7 at 0.10 mm.
  - U2.14 has C6 at 0.81 mm, C404 at 0.87 mm and C1 at 1.13 mm.

  These still meet the datasheet (ADI Rev. G p.39). *Datasheet + raw-file verified.*
- **New:** W1 (case) and W2 (fab package).

## PCB Layout

**Outline and size** (raw-file verified, shoelace area over Edge.Cuts):

| | v1 | v2 |
|---|---|---|
| Shape | 19.0 × 10.0 rectangle, rounded corners | 16.75 × 9.5 body + 2.75 × 3.975 tab at the pogo end, 1 mm corner radii |
| Overall | 19.0 × 10.0 mm | 19.5 × 9.5 mm |
| Area | 189.1 mm² | **169.5 mm²** |
| Far edge (KiCad x) | 139.0 | 139.0 (unchanged) |
| Top edge (KiCad y) | 103.0 | 103.5 |
| Body pogo end / tab end | 158.0 | 155.75 / 158.5 |

**Stackup, rules and routing:**
- **Stackup:** 4 layers, 0.4 mm. In1 is a solid VIN plane (99.8 mm², was 118.2) and In2
  a solid GND plane (110.0 mm², was 127.3). Each is **one fill region** and follows the
  tab.
- **Rules:** identical to v1. Edge clearance 0.3 mm, annular ring 0.1524 mm, vias
  0.5048/0.2 mm, track and space 0.1016 mm (advanced process).
- **Routing:** complete. 281 segments and 33 vias.
- **U302 exposed pad:** the same two vias as on v1. TV-001 is suppressed in the config,
  since dissipation is in microwatts.

**KiCad DRC:** 0 violations, 0 unconnected, 0 parity, both on the saved fill and with
`--refill-zones`, so the saved fill is current. The board file was checksummed before
and after to confirm DRC didn't modify it. **ERC:** 0.

**C3 and R2 edge proximity, closed.** On the first pass these two bottom-side 0201
parts sat at KiCad y 104.425, with their courtyards 0.58 mm from the new top edge
(PM-002). That would have narrowed the case's base ledge on that side to about 0.38 mm.
The designer moved both parts 0.625 mm inboard, to y 105.05. Their courtyards are now
**1.20 mm** from the edge, more than v1's 1.08, and the rerun no longer reports PM-002.
C3 stays on `LPS_VDD` beside U3. Pad nets, DRC and parity are all clean after the move.

## Findings

### W1 — a new case is needed

`Mechanical/UIUCTag` was built for v1's 19 × 10 mm rectangle. Against v2, from
`board_geometry.py` (case coordinates, +x toward the pogo end):

| | v1 | v2 | Effect on the case |
|---|---|---|---|
| Board groove | 19.0 × 10.0 rectangle | Body plus tab, 0.5 mm narrower | The groove must follow the new outline, including the tab |
| J201 (pogo pads, B.Cu) | x 5.63…8.17 | **x 3.88…6.42** | The pogo window moves 1.5 mm toward the body, and J201 now lies *under* J401 |
| J401 (cell tabs) | x 3.30…5.30 | x 3.05…5.05 | Unchanged in KiCad x. The MS621 centre (KiCad x ≈ 157.8) is now over the tab |
| Lid pogo-end block | Bore on the cell's positive contact above the pogo pins | — | Re-derive it: the pins are now under J401's tabs, not under the cell's centre |
| B.Cu envelope | x −8.22…3.79, y −3.95…3.92, edge at ±5.00 | x −8.47…3.54, y −3.70…3.55, edge at ±4.75 | Side ledges (pocket = envelope + 0.2): **1.00 / 0.85 mm** (v1 0.88 / 0.85) |
| Far end | | Unchanged | The far-end ledge (0.82) and lid far block (1.43) carry over |
| Tab | — | x 7.0…9.75, y ±1.99 | **Battery support and end stop** (designer). The base groove must take the tab, which gives the battery end the positive stop the principles ask for |

**Recommendation:**
1. Build `Mechanical/UIUCTagv2` from `Mechanical/UIUCTag` per `TAGCASE-PROCESS.md`,
   regenerating the geometry with `tools/board_geometry.py`.
2. Register the battery end on the tab.
3. Re-derive the lid's pogo-end block, now that J201 sits under J401.
4. Run `make check` and `make assembly`.

Thanks to the C3/R2 move, the side ledges need no local notch.

The J201 footprint (`tagpoints6`) is unchanged, so the base's pogo array still matches
the pad pattern. Only the board's position over the array changes.

### W2 — fab package, rotations and stock

The production files were removed for v2 by intent. `jlcpcb/` is empty, and
`pcbway_production/` holds only a `.DS_Store`. Before exporting:

- **Rotation corrections.** v1's JLCPCB CPL (commit `51ecf78`) was hand-corrected after
  your check of the placement preview. The JLCPCB plugin's corrections database has no
  entry for any of these footprints, so a fresh export will repeat the error. Add these
  in its Corrections Manager:

  | Part | Footprint regex | Correction |
  |---|---|---|
  | U1 | `^adesto_wlcsp12` | −90 |
  | U2 | `^ADXL362` | −90 |
  | Q501 | `^SOT-883` | +180 |

- **Stock.** The plugin's parts library on 2026-11-17 showed:

  | Part | LCSC | Stock |
  |---|---|---|
  | U1 | C1858339 | 0 |
  | U302 | C1337280 | 4 |
  | U501 | C46471039 | not listed |

  Re-check, then decide between consigning your own parts, substituting, or fitting
  them by hand.
- **Origin.** The aux/drill origin is at the lower-left corner, (139, 113), as on v1, so
  CPL coordinates come out board-relative.

### Q1 — the pogo-end tab (closed)

The 2.75 × 3.975 mm tab (KiCad x 155.75…158.5) carries no components, tracks, vias or
holes, only the inner planes (raw-file verified). J401 hasn't moved in x, so the MS621
centre sits over it. **Designer, 2026-12-02: the tab is a battery support and an end
stop.** The v2 case should register on it (W1).

## EMC / Cross-Domain

- **EMC:** 54 findings. 47 are suppressed by the config with recorded reasons, and the 7
  left are info. Unchanged from v1.
- **Cross-analysis:** 7 warnings, six RP-002 and one PS-002, "GND split into 6 islands".
  Both inner planes are single fill regions and KiCad reports 0 unconnected, so this is
  the house union-find false positive (suppressed in the config). v1 had three more of
  these, which the new routing dropped.

## Thermal

`analyze_thermal.py` at 38 °C ambient reports 0 findings. No part dissipates
meaningful power.

## Manufacturing / DFM

- **Process:** advanced (0.1016 mm track/space, 0.2 mm drills, 0.4 mm board), as on v1
  and accepted in the config (DFM-001).
- **Fiducials and test points:** none on the board (FD-001, TE-001). The fab adds
  fiducials, and test access is through J201. Both are house conventions, suppressed.
- **Panel and depaneling:** the tab and the 1 mm corner radii are routed features. No
  V-score is possible on this outline, so expect routed tabs or mouse-bites from the
  fab.

## False Positives / Reviewer Overrides

| Finding | Disposition |
|---|---|
| PM-002, C3/R2 0.58 mm from edge (first pass only) | Fixed on the board: the parts moved inboard, now 1.20 mm |
| CC-002, SWCLK now among the 0.1016 mm nets | House convention: about 10 µA typical. Suppressed |
| PS-002 / RP-002, plane "splits" | Single-region planes and DRC 0 unconnected. Union-find false positive |
| PP-001, U3 VDD/VDDIO "no DC path" | U3 is power-gated through R2 from PB1. By design (config) |
| PR-002 / PU-001 / RS-001 | AT25 CS internal pull-up, unused push-pull INT1, connector-sourced VBAT. House conventions (config) |
| FD-001, TE-001, TV-001, DFM-001 | Suppressed in the config with reasons |

## Not Performed / Review Limits

- **SPICE:** not run. No simulator is installed (ngspice, LTspice and Xyce were
  checked), and the only analog subcircuit is the R2/C3/C5 gate ramp, unchanged from v1.
- **Gerber analysis:** not applicable. The fab outputs were removed by intent (W2).
- **Lifecycle audit:** not run, since no distributor API credentials are configured.
  Stock figures are from the JLCPCB plugin's local library of 2026-11-17, not a fresh
  query.
- **Datasheet re-reading:** none. The netlist is identical to v1, so v1's pin-level
  datasheet verification (U2 against ADI Rev. G, and the parts carried from
  BitPresTagBMP585) applies unchanged. No part was re-read today.
- **Case fit:** not checked against a real case, because no v2 case exists yet (W1).

## Positive Findings

1. The board area is 10.4 % smaller, and the body 2.25 mm shorter, with no electrical
   change, no rule relaxation and no new DRC exceptions.
2. The far end, where the large ADXL362 sits, was left alone, so its decoupling and
   case room are unchanged.
3. Both inner planes survived the re-outline as single regions, including in the tab.
4. The re-route came out clean first time: 0 pad-net mismatches and 0 parity issues.

## Housekeeping

- **v1 files copied into this directory.** `archive/` (BitPresTagBMP581 files plus
  `panel.kicad_pro`) and the duplicate `um2237…(1).pdf` came across with the copy. The
  two `.kicad_pro` files in `archive/` are one level down and did not reach the analyzer
  (`rules_source` is correct). A copy of v1's report, `UIUCTag-design-review.md`, also
  came across; it was deleted on 2026-12-02 so it isn't mistaken for this board's. The
  original is in `../UIUCTag/`.
- **`datasheets/`** arrived as a 95 MB copy of the shared store, byte-identical, and was
  restored to the house symlink `../../libraries/datasheets` on 2026-12-02.
- **Schematic title block.** It still reads "BitTag with External Memory and BMP585",
  dated 2026-08-19, inherited through v1.
- **`CMakeLists.txt`** said `add_board_renders(UIUCTag)` and now says
  `add_board_renders(UIUCTagv2)`. `BoardDesigns/CMakeLists.txt` does not include this
  board yet.
- **`.kicad-happy.json`** has the v2 outline, the review pointer and the open items
  added. Its v1 history is kept.
