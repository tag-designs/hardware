---
type: review
status: current
summary: Design review (2026-12-22) of UIUCTagv2 at 19.25 x 9.0 mm, UIUCTag's circuit on a smaller board, updated for release r2 (STM32L431 processor, two other part numbers, C2 and C3 grounding); ready to release, with one request to the fab about breakaway tabs near the flash chip.
---

# UIUCTagv2 Design Review

**Project:** UIUCTagv2 (KiCad 10, single sheet, 4-layer 0.4 mm PCB, 19.25 × 9.0 mm overall)
**Date:** 2026-12-22, updated the same day for r2 ([Changes since r1](#changes-since-r1)). Replaces the review of 2026-12-02, which covered the 19.5 × 9.5 mm layout (in git history).
**Baseline:** UIUCTag (v1), reviewed 2026-10-14 (`../UIUCTag/UIUCTag-design-review.md`).
**Reviewed state:** the layout committed together with this review.
**Analyzers run:** `analyze_schematic.py`, `analyze_pcb.py --full`, `cross_analysis.py`,
`analyze_emc.py`, `analyze_thermal.py --ambient 38`, as run `2026-12-22_1603`
(r1: `2026-12-22_0957`). Both
`project_settings.source` and `rules_source` are `UIUCTagv2.kicad_pro`.
**Also run:**
- KiCad DRC (`--schematic-parity`, on the saved fill and with `--refill-zones`) and ERC
- `padnet_crosscheck.py` and `stm32_pinmap.py`
- `analysis/helpers/u2_fit_check.py`, `analysis/helpers/edge_and_decoupling.py` and
  `Mechanical/tools/board_geometry.py`
- a netlist export through `kicad-cli`, compared with v1
- the case's `make check` and `make assembly`
- the deep-review evidence gate

## Overview

UIUCTagv2 is UIUCTag, a pressure and activity tag on an MS621 cell, on a smaller board.
The connections are identical to v1: 27 parts and 45 nets, pin for pin, with the same
footprints. Release r1 also had v1's part numbers. Since r1, three parts have new part
numbers, the processor among them ([Changes since r1](#changes-since-r1)). The electrical
findings of the v1 review otherwise carry over.

## Verdict

**The board is ready to release as r2.** There are no critical findings and no open defects.

- **DRC:** 0 violations, 0 unconnected and 0 parity, on the saved fill and refilled.
- **ERC:** 0, with two recorded exclusions.
- **Case:** `Mechanical/UIUCTagv2` fits in CAD, all clear.

One request should go with the order: keep breakaway tabs away from U1 ([W1](#w1--breakaway-tabs-near-u1)).
The rest are the normal release steps ([W2](#w2--before-ordering)).

## Critical Findings

| Severity | Kind | Issue | Section |
|---|---|---|---|
| — | | No critical findings | |
| WARNING | Risk | U1, D401 and U501 are about 0.8 mm from the bottom edge; keep breakaway tabs off that stretch | [W1](#w1--breakaway-tabs-near-u1) |
| WARNING | Release step | No fab package yet: confirm three rotations and check stock | [W2](#w2--before-ordering) |
| CLOSED | Defect | C4's ground trace only touched the edge of its moved pad | [Layout pass](#layout-pass-of-2026-12-22) |
| CLOSED | Risk | C3 was left with a 4.8 mm path to a ground via | [Layout pass](#layout-pass-of-2026-12-22) |
| CLOSED | — | A new case is needed (W1 of 2026-12-02) | [Case](#case) |

## Changes since r1

Release r1 (tag `hw/tag/UIUCTagv2/r1`, review `review/UIUCTagv2-2026-12-22`) was never
ordered. The designer then changed three part numbers for JLCPCB stock, and the grounding
of C2 and C3. A netlist export shows no change to any connection.

| Part | r1 | Now | Assessment |
|---|---|---|---|
| U302, processor | STM32L432KCU6TR, C1337280 | **STM32L431KCU6, C1341298** | Same pinout and memory; see below |
| U2, accelerometer | ADXL362BCCZ-RL, C59641 | ADXL362BCCZ-RL7, C192252 | The same part on a smaller reel |
| C6, 47 µF bulk | KYOCERA AVX 06036D476MAT2A, C2185054 | Murata GRM188R60J476ME15D, C140782 | Also 6.3 V, X5R, ±20 %, 0603. Nominally 0.8 mm tall (distributor listings), and U3 beside it is 1.96 mm, so the case is unaffected |

**STM32L431 for STM32L432.** Compared from ST's datasheets (DS11453 for the L431):

- The UFQFPN32 pinouts are the same, pin for pin (L431 Figure 14, L432 Figure 5).
- Every pin's alternate functions are the same except the USB ones (PA11, PA12, PA13),
  which the L431 lacks. `stm32_pinmap.py`, with ST's own pin data for the L431, gives the
  same map.
- Both have 256 KB of flash, 64 KB of RAM and a 1.71–3.6 V supply.
- The UIUCTag firmware has USB and the 48 MHz oscillator disabled, so the existing L432
  build should run unchanged. **It has not been run on an L431.**
- The host tools identify the processor by its device ID, 0x435, which this family
  shares. They will report an L431 tag as "STM32L432".

| Layout | r1 | Now |
|---|---|---|
| C3 (barometer VDD) | GND trace to its via 1.73 mm; supply trace to U3.4 2.88 mm | Turned 180° in place: **1.16 mm** and **1.84 mm** |
| C2 (MCU VDD) | GND trace to the nearest via 3.33 mm | GND via added at (152.025, 108.15): **0.47 mm**. Its hole is 0.145 mm from the pad and tented; other vias here are closer |
| J401 pad 2 (cell −) | | Also joined to the new via, on the top side |
| Routing | 288 segments, 33 vias | 282 segments, 34 vias |

**Analyzer deltas against `2026-12-22_0957`:** the same finding counts from the schematic,
PCB, cross-analysis and thermal analyzers. EMC has 53 findings, one suppressed warning
fewer. The deep review now has 20 findings, all passed by the gate (one partial); the L431 and
C6 findings are new.

## Previous Review Delta

This section describes r1.

| Change since 2026-12-02 | Status |
|---|---|
| Schematic, BOM, netlist | Identical |
| Outline: far end, top and bottom each moved in 0.25 mm | 19.5 × 9.5 → **19.25 × 9.0 mm**; 169.5 → **158.9 mm² (−6.3 %, −16.0 % against v1)** |
| J301–J304 | Moved with the edges. Holes keep 0.64–0.78 mm to the edge |
| J201, J401 | Not moved |
| C2, C3, R2, C4 moved inboard; Q501 turned to 0° (designer) | Pad nets, DRC and parity clean |
| Commit `5a8f952`: RST, lps_rdy and LPS_VDD rerouted | Reviewed here, clean |
| Routing | 281 → 288 segments, 33 vias |
| Drill/place origin | (139, 113) → **(139.25, 112.75)**, the new lower-left corner |
| Design rules and net classes | Not relaxed |

**Analyzer deltas against `2026-12-02_1329`:**
- **Schematic, cross-analysis, thermal:** the same findings (19, 7 and 0).
- **EMC:** 54 findings, 47 suppressed and 7 info, as before.
- **PCB:** 35 → 39. Three are PM-002, the parts in W1. The fourth is one more CC-002
  (SWDIO is now 0.1016 mm wide), a house convention.

**Deep review:** 18 findings, all passed by the gate (one partial). Three were
superseded, five are new and 13 are unchanged firmware contracts or house conventions.

## Component Summary

27 footprints, 19 on top and 8 on the bottom: 12 capacitors, 2 resistors, 1 diode,
1 transistor, 5 ICs, the J201 pogo pads, the J301–J304 harness holes and the J401 cell
tabs. All 21 assembled parts carry an MPN and an LCSC number.

## Power Tree

Unchanged from v1:

```
MS621 cell (J401) -> VBAT -> D401 Schottky -> VIN (about 3.1 V fresh, 1.9 V at end of life)
  VIN -> U302 MCU, U1 flash, U2 accelerometer, U501 RTC; 91 uF bulk (C4, C404, C6)
  VIN -> U302 PB1 -> R2 10 ohm -> LPS_VDD -> U3 barometer (switched)
```

## Analyzer Verification

- **Component count:** 27 schematic parts and 27 footprints.
- **Pin to net:** `padnet_crosscheck.py` reports 0 mismatches; KiCad parity reports 0.
- **Pin map:** `stm32_pinmap.py` gives v1's map, checked against ST's pin data for the L431.
- **Planes:** In1 VIN (91.7 mm²) and In2 GND (100.5 mm²) are each one fill region.

## PCB Layout

| | v1 | v2, 2026-12-02 | v2, 2026-12-22 |
|---|---|---|---|
| Overall | 19.0 × 10.0 | 19.5 × 9.5 | **19.25 × 9.0 mm** |
| Body and tab | rectangle | 16.75 × 9.5 + 2.75 × 3.975 | 16.5 × 9.0 + 2.75 × 3.975 |
| Area | 189.1 | 169.5 | **158.9 mm²** |
| Far edge, tab end (KiCad x) | 139.0, 158.0 | 139.0, 158.5 | 139.25, 158.5 |
| Top, bottom edge (KiCad y) | 103.0, 113.0 | 103.5, 113.0 | 103.75, 112.75 |

- **Connectors:** J201 and J401 are vertically centred on the board, as the designer
  required.
- **Copper to edge:** the closest are two vias on the bottom edge, GND at
  (152.12, 112.195) and AT25_MISO at (149.18, 112.194), at 0.303 mm. The rule is 0.3 mm.
- **Track and via sizes:** 0.1016 mm minimum track, 0.5048/0.2 mm vias, as before.

### Layout pass of 2026-12-22

This is the pass that made r1. C2 and C3 have changed again since
([Changes since r1](#changes-since-r1)).

| Part | Change | Checked |
|---|---|---|
| C2 (MCU VDD, U302.17) | Now 0.92 mm from the pin (was 0.79) | Ground return is 3.3 mm of trace to J201.6's via (was about 1.6). Accepted: low current, and the MCU's other supply pins have C501 and C504 |
| C3 (barometer VDD, U3.4) | Now 1.24 mm from the pin (was 1.10); C5 serves U3.8 at 0.65 mm | The GND via at (153.0, 105.2) was added, cutting its ground path from 4.8 to 1.7 mm |
| R2 | With C3; LPS_PWR trace 1.8 mm (was 1.5) | Clean |
| C4 (bulk, near U1) | 0.30 mm inboard; about 1.2 mm from U1's supply balls, unchanged | Its GND trace now reaches the pad centre, 0.254 mm wide to its via |
| Q501 | Turned to 0° | Pad nets unchanged. Its placement preview must be re-checked (W2) |
| SWCLK, SWDIO | Rerouted around C4, the same lengths | Clean |

The ADXL362's decoupling is unchanged: neither U2 nor its capacitors moved.

### Case

`Mechanical/UIUCTagv2` was resized for this layout. `make check` finds no interference,
and `make assembly` is all clear with both cells and all three printed parts.

| | 2026-12-02 | 2026-12-22 |
|---|---|---|
| Side ledges (−y / +y) | 0.85 / 1.00 mm | **0.84 / 1.10 mm**, the first set by U302 |
| Far-end ledge | 0.82 mm | 0.82 mm |
| Lid far block | 1.43 mm | 1.18 mm |
| U2 body to far edge | 1.93 mm | 1.68 mm |

This is a CAD fit. No print has been checked against a built board, and cases printed for
the 19.5 × 9.5 mm layout do not fit this one.

## Findings

### W1 — breakaway tabs near U1

Moving the bottom edge in brought three top-side parts closer to it (courtyard to edge,
raw-file verified):

| Part | Now | v1 | Closest on a fabricated tag |
|---|---|---|---|
| D401 | 0.79 mm | 1.03 | 0.78 (PresTag) |
| U1, flash, WLCSP | **0.80 mm** | 1.04 | 0.97 (PresTag) |
| U501, RTC | 0.81 mm | 1.06 | — (a different part on those tags) |

D401 has precedent; U1 at this distance does not. Snapping a tab beside a chip-scale
package bends a 0.4 mm board under its solder balls. *Inference-only: an engineering
judgement, not a datasheet limit.*

**Recommendation:** ask the fab to keep breakaway tabs and mouse-bites off the bottom edge
between KiCad x 145.5 and 152.5, which is 6.25 to 13.25 mm from the lower-left corner, or
to separate the boards by routing. No layout change is needed.

### W2 — before ordering

Follow the `board-release` skill. Specific to this board:

- **Rotations.** v1's hand corrections for U1, U2 and Q501 are now in
  `BoardDesigns/jlcpcb-rotations.toml`. Confirm all three in the placement preview: the
  table still questions U2's, and Q501 has been turned on this layout.
- **Stock.** The designer has preordered U1 (C1858339) and U501 (C46471039) for JLCPCB
  assembly. On 2026-12-22 a third-party mirror of JLCPCB's library (jlcsearch) showed U302
  (C1341298) 257, U2 (C192252) 1022 and U3 (C18184976) 8630. It gave no figure for C6
  (C140782), Q501 or most of the small passives. Check all of them on JLCPCB before ordering.
- **C6.** RS lists GRM188R60J476ME15D as being discontinued by Murata. This affects later
  orders, not this one.
- **First boards.** Run `tag-test` and the firmware release check on them before relying on
  the L431.
- **Labels: done 2026-12-22.** The silkscreen carries the release code (`UV2` on r2,
  `UV?` outside a release), and the title blocks take the release's revision and date.
  The title is now "UIUCTagv2: pressure and activity tag".

## Designer Responses

- **2026-12-02:** the pogo-end tab is a battery support and an end stop.
- **2026-12-22:** side ledges of 0.60 and 0.75 mm were accepted. Later moves widened them
  to 0.84 and 1.10 mm.
- **2026-12-22, after r1:** the part numbers were changed to meet JLCPCB's stock. The L431
  was chosen because the tag does not use USB. The flash and RTC are preordered.

## STM32L431KC Pin Map

From `stm32_pinmap.py`, with alternate functions checked against ST's pin data. Unchanged
from v1.

| Pin | Port | Net | Connects to | Function |
|---|---|---|---|---|
| 1 | VDD | VIN | rail, 16 nodes | supply |
| 2 | PC14 | clkout | U501.1 | RCC_OSC32_IN (additional function) |
| 3 | PC15 | — | — (unused) | unused: set analog, no pull |
| 4 | ~{NRST} | U302.~{NRST} | C502.1, Q501.3 | reset |
| 5 | VDDA/VREF+ | VIN | rail, 16 nodes | supply |
| 6 | PA0 | WKUP1 | U2.9 | WKUP1 input |
| 7 | PA1 | ACCEL_nCS | U2.8 | GPIO output |
| 8 | PA2 | ACCEL_MOSI | U2.6 | USART2_TX AF7 |
| 9 | PA3 | ACCEL_MISO | U2.7 | USART2_RX AF7 |
| 10 | PA4 | ACCEL_SCK | U2.4 | USART2_CK AF7 |
| 11 | PA5 | LPS_SCK | U3.1 | SPI1_SCK AF5 |
| 12 | PA6 | lps_rdy | U3.5 | GPIO input |
| 13 | PA7 | — | — (unused) | unused: set analog, no pull |
| 14 | PB0 | LPS_CS | U3.7 | GPIO output |
| 15 | PB1 | LPS_PWR | R2.2 | GPIO output (sensor power) |
| 16 | VSS | GND | rail, 23 nodes | supply |
| 17 | VDD | VIN | rail, 16 nodes | supply |
| 18 | PA8 | — | — (unused) | unused: set analog, no pull |
| 19 | PA9 | — | — (unused) | unused: set analog, no pull |
| 20 | PA10 | — | — (unused) | unused: set analog, no pull |
| 21 | PA11 | LPS_MISO | U3.3 | SPI1_MISO AF5 |
| 22 | PA12 | LPS_MOSI | U3.2 | SPI1_MOSI AF5 |
| 23 | PA13 | SWDIO | J201.3 | JTMS/SWDIO AF0 |
| 24 | PA14 | SWCLK | J201.4 | JTCK/SWCLK AF0 |
| 25 | PA15 | AT25_nCS | U1.B4 | GPIO output |
| 26 | PB3 | AT25_SCK | U1.F2 | SPI3_SCK AF6 |
| 27 | PB4 | AT25_MISO | U1.D4 | SPI3_MISO AF6 |
| 28 | PB5 | AT25_MOSI | U1.E3 | SPI3_MOSI AF6 |
| 29 | PB6 | SCL | U501.3 | GPIO, software I²C |
| 30 | PB7 | SDA | U501.4 | GPIO, software I²C |
| 31 | BOOT0 | GND | rail, 23 nodes | boot strap, tied low |
| 32 | VSS | GND | rail, 23 nodes | supply |
| 33 | GND | GND | rail, 23 nodes | supply |

- **SPI1 is wanted twice**, by LPS and AT25. It is resolved in firmware by putting the
  flash on SPI3 (AF6).
- **Chip selects** rely on the MCU's pull-ups until firmware drives them high.

## EMC / Cross-Domain

- **EMC:** 46 of 53 findings are suppressed in the config with reasons; the other 7 are
  info.
- **Cross-analysis:** 7 warnings, "GND split into 6 islands" and six nets crossing it.
  Both planes are single regions and DRC reports 0 unconnected, so this is the known
  false positive.

## Thermal

0 findings at 38 °C. No part dissipates meaningful power.

## Manufacturing / DFM

- **Process:** advanced (0.1016 mm track, 0.2 mm drills, 0.4 mm board), as on v1.
- **Outline:** routed. The tab and corner radii rule out V-scoring. See W1 for tabs.
- **Fiducials and test points:** none, by house convention.

## False Positives / Reviewer Overrides

| Finding | Disposition |
|---|---|
| CC-002, 0.1016 mm nets | House convention at about 10 µA typical |
| PS-002, RP-002, plane "splits" | Single-region planes, DRC clean |
| PP-001, U3 "no DC path" | Power-gated through R2 from PB1, by design |
| PR-002, PU-001, RS-001 | House conventions recorded in the config |
| FD-001, TE-001, TV-001, DFM-001 | Suppressed in the config with reasons |

## Not Performed / Review Limits

- **SPICE:** no simulator is installed. The one analog subcircuit is unchanged from v1.
- **Gerbers:** no package exists. Only the outline and placement exports were checked, to
  confirm the origin: the outline runs from (0, 0) to (19.25, 9.0).
- **Lifecycle:** no audit was run. Stock is from a third-party mirror (W2).
- **Datasheets:** only the two processors' were read again. The connections are identical to
  v1, whose pin-level checks apply to the other parts.
- **C6's maximum height:** Murata's drawing was not checked, only distributor listings.
- **STM32L431:** compared on paper. No firmware has run on one in this design.
- **Physical fit:** not checked with a print or a built board.

## Positive Findings

1. The board is 16 % smaller than v1, with the same connections and no relaxed rule.
2. Both planes survived the smaller outline as single regions.
3. The case ledges are about as wide as before, on a board 0.5 mm narrower.
