---
type: review
status: current
summary: Design review (2026-12-21) of BitTagNG-ADXL362, BitTagNG with the ADXL362 in place of the ADXL367 and the RV-3028-C8 RTC, re-laid-out on four layers with GND and VIN planes; no blockers, with the ADXL362 power-up and the four-layer 0.4 mm order left to confirm.
---

# BitTagNG-ADXL362: design review

**Board:** BitTagNG-ADXL362, board code BA (`Tags/BitTagNG-ADXL362/`)
**Reviewed:** 2026-12-21, analysis run `2026-12-21_1945` (four layers, the designer's second optimization pass); the first pass is run `2026-12-21_1515` and the first, two-layer layout run `2026-12-21_1236`
**Files:** `BitTagNG-ADXL362.kicad_sch`, `BitTagNG-ADXL362.kicad_pcb` (KiCad 10)
**Parent design:** BitTagNG, reviewed 2026-08-31 (`../BitTagNG/BitTagNG-design-review.md`) and
fabricated twice by PCBWay.

---

## Overview

BitTagNG with its accelerometer changed back to the ADXL362 that BitTagv7 uses, because the
ADXL367 has problems. The RTC is the smaller RV-3028-C8 (same die, pinout and firmware as the
C7). The 17.25 × 9.0 mm outline, the J201 tag points, the J301 to J304 holes, the processor, the
flash and the power tree are unchanged.

The board is now **four layers**, 0.4 mm thick: signals on F.Cu and B.Cu, a solid GND plane on
In1.Cu and a VIN plane on In2.Cu. The first layout kept BitTagNG's two layers and had no zones;
the designer asked for the planes to simplify routing, and for parts to be brought in from the
edges. The whole board was re-placed and re-routed, then the designer tightened the placement
toward the core of the tag and improved the routes in KiCad, in two passes. 22 footprints, 41
nets, 29 vias, 2 planes, 114 mm of track.

**Verdict: no blockers.** What remains are confirmations to make with the fab order and on the
bench, and the items BitTagNG's review already settled.

Because this is a derivative, the review concentrates on what changed. Every finding the analyzers
raise on both boards was compared against BitTagNG's run; the ones that recur are settled there
and listed under [Inherited from BitTagNG](#inherited-from-bittagng).

---

## Checks run

| Check | Result |
| --- | --- |
| KiCad ERC | 3 warnings (`lib_symbol_issues`, `multiple_net_names`, `pin_to_pin`), the same three as BitTagNG |
| KiCad DRC with `--schematic-parity --refill-zones --severity-all`, in the board directory | No items at all. The 16 library-metadata items BitTagNG still has cleared when the designer updated the footprints from the library: pads unchanged, graphics and the J201/J401 type updated. No DRC exclusions |
| Plane fill, from KiCad's own zone filler | GND (In1) and VIN (In2) are each one piece: 92.4 mm² and 88.2 mm² |
| Copper to edge, every track, via and pad | 0.448 mm minimum (a VIN via at the bottom edge); the rule is 0.30 mm |
| Courtyard to edge | 0.53 mm minimum (C501), U501 0.55 mm, C2 0.56 mm, the rest 0.94 mm or more; the RV-3028 was 0.10 mm in the first layout |
| Vias against pads and part bodies | No via overlaps an SMD pad or touches another net's pad. Three vias sit under the ADXL362 body (two GND, one WKUP4), which the designer accepts; the closest comes 0.111 mm from a pad of another net |
| `padnet_crosscheck.py` | 22 footprints, 0 mismatches (U302 pad 9, PA3, to GND is deliberate) |
| `stm32_pinmap.py` with ST's pin data | Pin numbering matches the package; SPI1 collisions as on BitTagNG (below) |
| Analyzer rule source | `project_settings.source` and `rules_source` both name `BitTagNG-ADXL362.kicad_pro` |
| `check_board_contract.py` (software) | 0 unaccepted errors or warnings against the generated contract |
| `check_renders.py`, `board_facts.py --check`, `board_contract.py --check` | Pass; the facts now give 4 copper layers, 0.4 mm |

---

## Four-layer stack

Copied from imutag-smps, which PCBWay has made as four layers at 0.4 mm:

| Layer | Thickness | Use |
| --- | --- | --- |
| F.Cu | 0.035 mm | Signals and parts |
| Prepreg | 0.08 mm | |
| In1.Cu | 0.035 mm | GND plane |
| Core | 0.08 mm | |
| In2.Cu | 0.035 mm | VIN plane |
| Prepreg | 0.08 mm | |
| B.Cu | 0.035 mm | Signals, U302, J201 |

Rules, also imutag-smps's: vias 0.5048/0.2 mm, so the annular ring is 0.152 mm (the two-layer
layout's 0.102 mm is gone); copper to edge 0.30 mm; tracks and clearance 0.1016 mm; hole clearance
0.254 mm. Plane clearance is 0.3 mm with solid pad connections, and the planes keep 0.9 mm from the
centre of each tag hole.

UIUCTag had to be ordered at 0.6 mm because JLCPCB did not offer four layers at 0.4 mm, so this
board's order should go to PCBWay, or the thickness must change, which the tag case would then have
to follow.

---

## Changes from BitTagNG, verified

### ADXL362 (U2)

Verified against the ADXL362 datasheet (`libraries/datasheets/adxl362.pdf`, Table 6), not the
symbol:

| Pin | Datasheet | Net |
| --- | --- | --- |
| 1 | VDD I/O | VIN, C1 |
| 2, 15 | NC | open |
| 3, 5, 10 | Reserved: "can be left unconnected or connected to GND" | open |
| 4 | SCLK | ACCEL_SCK (PA5) |
| 6 | MOSI | ACCEL_MOSI (PA7) |
| 7 | MISO | ACCEL_MISO (PA6) |
| 8 | CS | ACCEL_CS (PA4) |
| 9 | INT2 | WKUP4 (PA0, PA2) |
| 11 | INT1 | open |
| 12, 13, 16 | GND | GND |
| 14 | VS | VIN, C5 |

INT2 drives the wake-up pin because BitTag firmware maps the awake state to INT2.

The footprint is `AccelTag:ADXL362`. Its pads were compared with BitTagv7's `bittag:ADXL362`, which
has shipped: BitTagv7 mounts the part on the back, so KiCad's flip mirrors its pad coordinates, and
once that is undone the 16 pads are identical in position and size.

### RV-3028-C8 (U501)

Verified against `RV-3028-C8.pdf` ("Pin connections") and the C7 application manual: 1 CLKOUT, 2
INT, 3 SCL, 4 SDA, 5 VSS, 6 VBACKUP, 7 VDD, 8 EVI. The board matches. EVI is tied to GND; the
manual says it "should not be left floating", so this is correct, as on BitTagNG. The footprint
`libraries:RV-3028-C8` is one of the house's shipped vendor footprints.

### Supply limit

The ADXL362's absolute maximum supply is 3.6 V, the same binding limit as the STM32L432. VIN is the
MS621 cell less one Schottky drop, about 2.8 V. A 3.7 V LiPo would exceed it; the docs page and the
config both say so.

### Placement

Every part's courtyard is at least 0.53 mm from the edge. Against the first layout: U501 moved in
from 0.10 to 0.55 mm and C6 from 0.22 mm to 0.94 mm. The layout went through four rounds. In the
first four-layer layout the parts were spread to the edges. After the designer's first look, U302
and U2 moved 0.5 mm right, and Q501 went to the back's upper-right corner with its base facing
J201.5, so RST is a 1.9 mm back-side track. The designer then pulled the parts into the core of
the tag: C2 and C501 sit along the bottom edge, U1 is turned 90°, D401 stands vertical beside the
J401 tab, and C503 sits beside the MCU's right column. In the designer's second pass Q501 and
C502 moved to the front: Q501 stays in the upper-right corner, and C502 sits beside C503. The back
now carries only U302 and J201, as BitTagNG's does. The pin assignments are BitTagNG's: no pin
swaps were needed.

### Routing

Power pads reach their planes through vias beside the pads. The designer's passes cut the vias
from 41 to 29 and the track length from 144 mm to 114 mm. NRST runs from Q501's collector to C502
(3.1 mm) and on to pin 4 (6.2 mm, all but 0.8 mm of it on the front): 9.4 mm in all, down from
13.5 mm. C502 is now 4.6 mm from the pin rather than beside it, the arrangement BitTagNG shipped
with (C502 on the front, 5.4 mm from the pin). RST crosses to the back through one via beside
Q501 and reaches J201.5 in 1.8 mm; SWDIO and SWCLK are short back-side tracks to J201.

The ADXL362's GND pads 12, 13 and 16 join under the package to a GND via inside its pad ring, at
(144.23, 107.09). The via is tented and clear of every pad; so is the WKUP4 via at (142.48, 105.44),
inside the pad outline, which joins its own pad 9. U302's exposed-pad GND via at (145.04, 108.36),
on the other side, also falls under the ADXL362's body, 0.111 mm from pad 1 (VIN). The designer
accepts vias under the ADXL362, and the datasheet does not forbid copper there.

---

## Remaining findings

| # | Kind | Finding |
| --- | --- | --- |
| R1 | Question | **Four layers at 0.4 mm.** Order from PCBWay, as imutag-smps was; JLCPCB did not offer it for UIUCTag. If the order goes elsewhere at 0.6 mm, the tag case must change too. |
| R2 | Risk | **ADXL362 power-up.** The datasheet asks for the supplies to start below 100 mV for 200 ms and reach 1.6 V within 250 µs. VS is on VIN with no switch, as on BitTagv7, so the rise is set by inserting the cell or by the base. BitTag has worked this way; confirm on the bench with this board. |

### Settled during the review

- **Vias overlapping SMD pads.** The NRST via overlapped Q501 pin 3 by 0.14 mm and the ACCEL_CS via
  overlapped U2 pad 8, an LGA land, by 0.11 mm. The designer moved both: ACCEL_CS is clear, and the
  NRST via, which still touched the pin's edge by 0.02 mm, went when Q501 moved to the front. The
  GND vias that touched C4.2 and C6.2 were moved clear too.
- **Back-side parts.** The first passes put Q501 and C502 on the back, which a tag case would have
  had to clear. The designer moved both to the front, so the back carries only U302 and J201, as on
  BitTagNG.
- **J201 and J401 in the placement file.** The library update made them SMD-type footprints, which
  put the tag points and the battery pads in the CPL. The designer excluded both from the position
  files; they were already excluded from the BOM.
- **Vias under the ADXL362.** Accepted by the designer.

### Analyzer findings that are not defects here

- **"Plane split into N islands", "crosses plane gap", "significant reference plane gap"**
  (PS-002, RP-002, GP-001). KiCad's own fill has each plane in one piece; the analyzer's
  union-find does not merge copper the way KiCad does (a known false positive, `hardware/AGENTS.md`).
- **"Missing stitching via at layer transition"** (RP-001). The signals that change layers do so
  between the two outer layers, which are referenced to GND and VIN planes that are tied together
  by decoupling capacitors at every supply pin. At 32.768 kHz and a few-MHz SPI on a 17 mm board
  this is not a concern.
- **"Clock on outer layer"** (CK-001): clkout is 32.768 kHz, and the SPI clocks run at a few MHz.
- **No fiducials** (FD-001): the fab panelizes these tags and puts fiducials on the panel rails, as the board config records. Settled with the designer.

## Inherited from BitTagNG

These are unchanged from the parent design and settled in its review or in the house conventions
(`hardware/AGENTS.md`); they are not re-raised:

- No I²C pull-ups (software I²C on the internal pull-ups), and SDA/SCL on PB6/PB7 wired opposite to
  I2C1. The firmware contract accepts both.
- No chip-select pull-ups; firmware drives both CS lines high first.
- Q501's base resistor is on the tag base.
- SPI1 is shared: the ADXL362 on PA5/PA6/PA7 and the flash on PB3/PA11/PA12 need the same
  SPI1_SCK/MISO/MOSI, so firmware selects one mapping at a time.
- PA3 is tied to GND; it must never be an output.
- 0.1016 mm tracks (advanced process class). The annular ring is now 0.152 mm.
- No fiducials on the tag (panel rails), no ICT test points (J201 carries the signals).
- VBAT exposed on J201.2 with no charge control; the MS621 is rechargeable.

Analyzer findings that are false positives on this board are listed under
`reviewer_notes.known_false_positives` in `.kicad-happy.json`: the plane-island and plane-gap
findings, "untented" vias (tenting is on for both sides), and the exposed-pad GND vias.

---

## Processor pin map

From `stm32_pinmap.py` with ST's `STM32L432KCUx` pin data. Mirrored into `.kicad-happy.json` as
`mating_design.host_pin_map`, and checked in the firmware against the contract by
`check_board_contract.py` (`software/embedded/boards/BitTagNG-ADXL362/`).

| Pin | Port | Net | Connects to | Function |
| --- | --- | --- | --- | --- |
| 1 | VDD | VIN | rail | |
| 2 | PC14 | clkout | U501.1 CLKOUT | RCC_OSC32_IN (additional function): LSE bypass |
| 3 | PC15 | — | — | unused: analog, no pull |
| 4 | NRST | Net-(Q501-C) | C502, Q501 collector | reset |
| 5 | VDDA | VIN | rail | |
| 6 | PA0 | WKUP4 | U2.9 INT2 | parked; never an output |
| 7 | PA1 | — | — | unused |
| 8 | PA2 | WKUP4 | U2.9 INT2 | SYS_WKUP4, EXTI2 (ACCEL_INT) |
| 9 | PA3 | GND | rail | tied to GND; never an output |
| 10 | PA4 | ACCEL_CS | U2.8 | GPIO (AF5 SPI1_NSS unused) |
| 11 | PA5 | ACCEL_SCK | U2.4 | AF5 SPI1_SCK |
| 12 | PA6 | ACCEL_MISO | U2.7 | AF5 SPI1_MISO |
| 13 | PA7 | ACCEL_MOSI | U2.6 | AF5 SPI1_MOSI |
| 14 | PB0 | — | — | unused |
| 15 | PB1 | — | — | unused |
| 16 | VSS | GND | rail | |
| 17 | VDD | VIN | rail | |
| 18 | PA8 | — | — | unused |
| 19 | PA9 | — | — | unused |
| 20 | PA10 | AT25_nCS | U1.B4 | GPIO |
| 21 | PA11 | AT25_MISO | U1.D4 | AF5 SPI1_MISO |
| 22 | PA12 | AT25_MOSI | U1.E3 | AF5 SPI1_MOSI |
| 23 | PA13 | SWDIO | J201.3 | AF0 SWDIO |
| 24 | PA14 | SWCLK | J201.4 | AF0 SWCLK |
| 25 | PA15 | — | — | unused; has a pull-up after reset, set it explicitly |
| 26 | PB3 | AT25_SCK | U1.F2 | AF5 SPI1_SCK (gives up JTDO/TRACESWO) |
| 27 | PB4 | — | — | unused |
| 28 | PB5 | — | — | unused |
| 29 | PB6 | SDA | U501.4 | software I²C (AF4 would be I2C1_SCL) |
| 30 | PB7 | SCL | U501.3 | software I²C (AF4 would be I2C1_SDA) |
| 31 | BOOT0 | GND | rail | boots from flash |
| 32 | VSS | GND | rail | |
| 33 | EP | GND | rail | |

The pin assignments are BitTagNG's. No pin swaps were needed for either layout.

---

## Not performed

- **Gerber analysis:** there is no fab package; the release makes one from its tag.
- **EMC beyond the analyzer:** no field solver; the planes remove the two-layer return-path concern.
- **SPICE:** no simulator installed, and the analyzer found no analog stages to simulate.
- **Lifecycle audit:** no distributor credentials.
- **Bench verification:** the board has not been fabricated.

---

## Designer responses

None yet. Record them here, and fold the durable ones into `.kicad-happy.json`.
