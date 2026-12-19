---
type: review
status: current
summary: Design review (2026-12-19) of PresTag-v6, the production PresTag (v5, built by PCBWay in 2023, plus a 47 uF bulk capacitor and the LPS27's reserved pin grounded), finding the circuit sound but the BOM not ready for a fab and the new capacitor's leakage and edge placement open.
---

# PresTag-v6 Design Review

**Project:** PresTag-v6 (KiCad 10, single sheet, 2-layer 0.4 mm PCB, 17.0 × 9.0 mm)
**Date:** 2026-12-19
**Analyzers:** `analyze_schematic.py`, `analyze_pcb.py --full`, `cross_analysis.py
--stage pre_fab`, `analyze_emc.py`, `analyze_thermal.py`, KiCad DRC and ERC
(`kicad-cli`, in the board directory), `padnet_crosscheck.py`, `stm32_pinmap.py`.
All on run `2026-12-19_1122`, whose `rules_source` is `PresTag-v6.kicad_pro`.
PresTagv5 (`BoardDesigns/Obsolete/PresTagv5`) was analyzed the same way for the
delta.

## Overview

PresTag is the archival pressure logger: an STM32L431KC running straight from an
MS621 rechargeable cell through a Schottky diode (D401), an LPS27HHTW pressure
sensor powered from a GPIO (PB5), an AT25FF321A flash and an RV-3028 RTC whose
CLKOUT is the MCU's LSE. It mates to a connecting board through the six pogo
pads of J201 (VIN, VBAT, SWDIO, SWCLK, RST, GND). Its measured resting current
is 0.11–0.13 µA (`software/embedded/tags/PresTag/endurance.toml`).

PresTag-v6 is the board the PresTag family builds now (`production = true` in
`boards.toml`). It has no previous review and no release.

## Verdict

**The circuit is sound, but the board is not ready to release.** Everything
carried over from v5, which PCBWay built in 2023 (order G1046275, copper
confirmed against its commit), checks out, and v6's fix to the LPS27's reserved
pin is correct. Two things stand in the way of an order:

- the BOM cannot be sent to a fab as it is (D1, D2);
- the new 47 µF capacitor C4 needs an answer on its leakage and its place at the
  board edge (R1, R2).

## Critical Findings

| Severity | Issue | Section |
|---|---|---|
| DEFECT | U1's MPN field reads `AT25FF321A-UUN-T (Mouser)`, and its value `at25ff321D-UUN` | [D1](#d1--u1s-part-number) |
| DEFECT | No part has a Manufacturer; none has an LCSC number | [D2](#d2--the-bom-for-a-fab) |
| RISK | C4's leakage could exceed the tag's whole resting current | [R1](#r1--c4s-leakage) |
| RISK | C4, a 47 µF 0603 on a 0.4 mm board, is 0.37 mm (courtyard) from the edge | [R2](#r2--c4-at-the-board-edge) |

## Previous Review Delta

There is no earlier review of any PresTag. The comparison is with PresTagv5,
the last PresTag built:

| Change since v5 | Status |
|---|---|
| C4 added: 47 µF 0603 (06036D476MAT2A) on VIN, bottom side | New. R1, R2, Q1, Q3 |
| U2 pin 3 (Reserved) unconnected → GND | Correct: both the LPS27HHTW and LPS27HHW datasheets say "Reserved: connect to GND". A v5 defect, fixed |
| 10 more track segments | The routes for C4 and U2 pin 3. DRC and pad-net check clean |
| Outline, thickness (0.4 mm), every other part's placement | Unchanged |

Everything else (parts, values, nets) is identical to v5.

## Findings

### D1 — U1's part number

The MPN field is `AT25FF321A-UUN-T (Mouser)`: a distributor's note inside the
part number. A fab or a BOM tool looking it up will not find it. The value says
`at25ff321D-UUN`, a different family letter. The footprint (12-ball WLCSP) and
the ball map match the AT25FF321A datasheet (Rev. R, Figure 2) ball for ball.

**Fix:** MPN `AT25FF321A-UUN-T`, value `AT25FF321A`, and the distributor in its
own field if wanted.

### D2 — The BOM for a fab

No fitted part has a Manufacturer, and none has an LCSC number. Three parts
(J201, J301–J304, J401) have no MPN, correctly: they are pads, holes and the
cell, not placed. What is missing depends on the fab, which is not chosen yet:

- PCBWay needs MPN and Manufacturer on every fitted part;
- JLCPCB needs LCSC numbers, and the placement drafts of the `board-release`
  skill;
- CircuitHub reads the design and matches MPNs, as it did for PresTag r4.

`hw_release.py package --draft` refuses a part without what its fab needs, and
names it.

### R1 — C4's leakage

The tag rests at 0.11–0.13 µA. A 47 µF X5R capacitor across the cell leaks
continuously. No guaranteed figure was found for 06036D476MAT2A. Kyocera AVX's
X5R family states its load-test limit as 50 MΩ·µF, about 1 MΩ at 47 µF, or 3 µA
at 3 V; a real part is usually far better than that limit. Even a few tens of nA
would be a noticeable share of the budget.

**Recommendation:** measure one assembled v6 at rest against a v5 (the
`power-measure` skill) before a production run, or fit C4 to a v5 and measure
the difference.

### R2 — C4 at the board edge

C4's courtyard is 0.37 mm from the board's edge and its pads about 0.6 mm; every
other part is at least 0.64 mm away (and those placements have been built).
Large-value 0603 capacitors are the parts most prone to flex cracking, the board
is 0.4 mm thick, and PresTags are delivered in panels (v5: five panels of six).
A cracked capacitor here can short VIN, which drains the cell. Its long axis is
parallel to the edge, the better orientation.

**Recommendation:** move C4 at least 1 mm from the edge, or, failing room, ask
the fab for routed tabs away from that edge, not V-scores.

### Q1 — Why C4?

The schematic does not say. Presumably it holds VIN up through the cell's
internal resistance and D401 during flash program and erase. The answer decides
whether a smaller or lower-leakage part would do (R1).

### Q2 — U2's part

The value and footprint say `LPS27HHWTR`; the MPN says `LPS27HHTWTR`, as does
the firmware's board file. Both datasheets are in the store and agree on the
pinout used here. Which part is ordered? Make the value match.

### Q3 — C4's height near the pogo pads

C4 is on the bottom side, about 1.3 mm from J201's nearest pad. A 0603
capacitor is nominally 0.8 mm thick (this part's own height was not checked),
taller than the QFN (U302) beside it. Does
the connecting board's pogo fixture clear it? The fixture in
`Mechanical/PresTag/PresTagOpt.scad` is for an earlier PresTag and cannot settle
this.

### Q4 — PA3 tied to GND

PA3 (pin 9) is on the GND net, as it was on v5. The firmware never assigns it,
and must not drive it high. Intended, as a routing ground?

## Other notes

- **+2V5 on VIN.** A `+2V5` power symbol is attached to VIN (ERC
  `multiple_net_names`); VIN is the cell, about 3 V. Rename it to avoid
  misleading readers and the analyzer's rail voltages.
- **Library links.** ERC: Q501's symbol is not in KiCad 10's `Device` library,
  and the `lib_fp` library (U2's footprint) is not in the footprint table. The
  board carries its own copies, so nothing breaks.
- **Old files.** `PresTag-v6.kibot.yaml`, the KiCad 5 `PresTag-v6.pro`,
  `gerbers/PresTag-v3-Edge_Cuts.dxf` and the `-rescue`/`-cache` libraries are
  leftovers; the release makes its own outputs.
- **Silkscreen code.** The bottom text `PrTag v6` is where the release code
  `${BOARD_CODE}${RELEASE_NUM}` (PU1) would go (`board-release`, step 2).
- **Title blocks** take no release variables yet: `hw_release.py titles --fix`
  at release.

## STM32 pin map

U302 STM32L431KCU6, from `stm32_pinmap.py`; the pin numbering matches ST's
package data (25 GPIO pins). Mirrored into `.kicad-happy.json` as
`mating_design.host_pin_map`.

| Pin | Port | Net | Connects to | Function |
|---|---|---|---|---|
| 2 | PC14 | clkout | U501 CLKOUT | LSE in bypass mode (RCC_OSC32_IN) |
| 3 | PC15 | — | — | unused |
| 4 | NRST | — | C502, Q501 C | reset from the connecting board |
| 6–8 | PA0–PA2 | — | — | unused |
| 9 | PA3 | GND | GND | tied to ground (Q4) |
| 10 | PA4 | AT25_nCS | U1 nCS | GPIO |
| 11 | PA5 | AT25_SCK | U1 SCK | AF5 SPI1_SCK |
| 12 | PA6 | AT25_MISO | U1 SO | AF5 SPI1_MISO |
| 13 | PA7 | AT25_MOSI | U1 SI | AF5 SPI1_MOSI |
| 14, 15 | PB0, PB1 | — | — | unused |
| 18, 19 | PA8, PA9 | — | — | unused |
| 20 | PA10 | LPS_CS | U2 CS | GPIO |
| 21 | PA11 | LPS_MISO | U2 SDO/SA0 | AF5 SPI1_MISO |
| 22 | PA12 | LPS_MOSI | U2 SDA/SDI | AF5 SPI1_MOSI |
| 23 | PA13 | SWDIO | J201.3 | SWD |
| 24 | PA14 | SWCLK | J201.4 | SWD |
| 25 | PA15 | — | — | unused (default pull-up: set it) |
| 26 | PB3 | LPS_SCK | U2 SCL/SPC | AF5 SPI1_SCK (gives up TRACESWO) |
| 27 | PB4 | — | — | unused |
| 28 | PB5 | LPS_PWR | U2 VDD, VDD_IO; C1 | GPIO, powers the sensor |
| 29 | PB6 | SDA | U501 SDA | software I²C |
| 30 | PB7 | SCL | U501 SCL | software I²C |
| 31 | BOOT0 | GND | — | tied to ground |

What falls out of it:

- **SPI1 is shared by pin group.** The flash (PA5–PA7) and the sensor (PA11,
  PA12, PB3) need the same SPI1 signals; the firmware switches the pins between
  them. Built and working since v5.
- **The RTC's I²C is reversed** against I2C1 (SDA on PB6), so it is bit-banged on
  the internal pull-ups, accepted in the firmware's `hardware.json`.
- **BOOT0** is tied directly to GND. (`stm32_pinmap.py` reports it "pulled via
  R1": a misreading, since R1 only shares the GND net.)

## Verification basis

| Check | Result |
|---|---|
| KiCad DRC, project rules | No clearance, unconnected or parity items. 18 `malformed_courtyard`, all U2's footprint (shipped on v5); 16 `lib_footprint_mismatch`, 1 `lib_footprint_issues` (library cosmetics) |
| KiCad ERC | 3 warnings, no errors (see Other notes) |
| `padnet_crosscheck.py` | 22 footprints, 0 mismatches |
| U2 pin 3 | LPS27HHTW datasheet: "Reserved — Connect to GND" |
| U1 ball map, WP | AT25FF321A datasheet Rev. R, Figure 2: matches; WP "internally pulled-high and can be left floating" |
| U501 VBACKUP | RV-3028-C7 application manual §7.1: no-backup circuit, VBACKUP to VSS through 10 kΩ (R1). EVI goes straight to GND where the manual shows 10 kΩ: equivalent for an unused input |
| Firmware | `software/embedded/boards/PresTagv3` names the PresTag-v6 contract and passes CI |

## False positives and accepted conventions

Recorded with reasons in `.kicad-happy.json` (`suppressions`, `reviewer_notes`):
no fiducials (FD-001: v3–v5 were built without), 0.127 mm traces (CC-002), no
ground plane and the stitching and plane-gap findings that follow from it
(GP-002, RP-001, RP-002), clocks near "connectors" that are pads and holes
(CK-003), thermal vias (TV-001), test points (TE-001), no flash CS pull-up
(PR-002), the unused LPS27 interrupt (PU-001), VBAT's source (RS-001).
The edge-distance warnings for C1, C3, D401, J303, J304 and U1 (0.64–0.97 mm)
describe placements built on v5; only C4's is new (R2).

## Analyses not run

- **SPICE:** no simulator (ngspice, LTspice, Xyce) is installed.
- **Lifecycle audit:** no distributor API credentials; the MPNs need D1 first.
- **Gerbers:** none current; the release makes them from its tag.
- **Datasheet sync:** not needed: the shared store
  (`BoardDesigns/libraries/datasheets/`) holds every active part's datasheet.
  The board has no `datasheets` link to it, so the analyzer reports DS-002.

## Designer responses

None yet.
