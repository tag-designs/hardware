---
type: readme
status: current
summary: Guide to the tag bases and tag breakouts in this directory, recording how look-alike boards differ (for example tag-breakout-u375-v2 swaps the RTC I2C pins of l432-u375-lipo-v1) and which boards are not yet compared.
---

# Base boards

This directory holds the tag bases (`tagbase-*`) and the tag breakouts (`tag-breakout-*`).
Several of them look alike, and some were started by copying another board's directory.
This file records how they differ, so you don't have to diff the KiCad files to find out.

Comparisons were made from the KiCad sources: netlists exported with `kicad-cli`, a
footprint-by-footprint and track-by-track diff of the `.kicad_pcb`, the `.kicad_pro`
rule sets, and the JLCPCB production files in each `jlcpcb/` directory.

| Board | Status in this README |
|---|---|
| `tag-breakout-l432-u375-lipo-v1` | Compared, see below |
| `tag-breakout-u375-v2` | Compared, see below |
| `tag-breakout-u375-smps` | Compared, see below. A copy of `u375-v2`, never developed; moved to `../Archive/`. |
| `tag-breakout-u375-smps-v1` | Compared, see below |
| `tag-breakout-l432v1` | Compared, see below |
| `tag-breakout-l432v2` | Compared, see below |
| `tag-breakout-l432-1v8-v1` | Not yet compared |
| `tag-breakout-v2`, `tag-breakout-v3`, `tag-breakout-template` | Not yet compared |
| `tagbase-v7`, `tagbase-v8`, `tagbase-lipo-v1` | Not yet compared |
| `nucleoshield-c071-base-test` | Not yet compared |

---

## `tag-breakout-l432-u375-lipo-v1` vs `tag-breakout-u375-v2`

**In short, `u375-v2` is `l432-u375-lipo-v1` with the RTC's SCL and SDA swapped at
the STM32U375 so that the hardware I²C1 peripheral can drive them, and with three
10 kΩ resistors changed to 12 kΩ.** Nothing else changed: the board outline, stackup,
placement, design rules and the rest of the routing are identical.

**Both boards have been fabricated** (confirmed by the designer, 2026-11-05), so the
two versions are both in use. Check which one you have before relying on hardware I²C:
the silkscreen title says "L432/U375 1.8V V1" or "U375 1v8 V2".

The names suggest a bigger difference than there is. Both boards carry an STM32L432
and an STM32U375.

### What both boards are

They are a 53.34 × 73.66 mm, 4-layer, 1.6 mm board: a U375 tag core with an on-board
programmer.

- **Programmer side (+3V3).** USB Mini-B (J104), USBLC6 ESD protection (U4) and an
  XC6206 3.3 V LDO (U1) feed **U5, an STM32L432**. U5 runs USB on PA11/PA12, uses a
  DFU button on BOOT0 (U105, with pull-down R105) and a green LED on PA3, and sends
  UART TX on PA9 to J2. U5 has its own SWD header, J102.
- **Level-shifted debug link to the tag MCU.** U5 PA1 enables an AP2112 1.8 V LDO (U10)
  that powers the B side of two SN74LVC1T45s:
  - U7 has a fixed direction and carries U5 PB3 to `TAG_SCK`.
  - U8 is bidirectional for SWDIO, with its direction set by U5 PA15.
  - Tag reset goes from U5 PA10 through R104 (2.2 kΩ) to Q1, a BCX70H, which pulls
    the U375 NRST low.
- **Tag side (1.8 V).** U2, a SiP32432 load switch, takes +3V3 to `TAG_3V3`. Its ON
  input comes from `PWR_IN_MIRROR` on J1, with pull-down R7. An external supply on
  `J1.PWR_IN` can also feed `TAG_3V3` through Schottky diode D4. U11 (TPS7A0218)
  regulates `TAG_3V3` down to `TAG_1V8`, which supplies:
  - **U3, the STM32U375**, the part tag firmware actually runs on
  - **U6, an RV-3028 RTC**, whose CLKOUT drives U3 PC14 (`RCC_OSC32_IN`, LSE bypass).
    R3 ties U6 VBACK to GND.
- **Breakout headers.** J3 and J4 are 1×17 headers that bring out the U375 GPIO, the
  RTC I²C lines and the tag rails.

### Differences

| | `l432-u375-lipo-v1` | `u375-v2` |
|---|---|---|
| U3 pin 29 (PB6) | `rtc_sda` | `rtc_scl` |
| U3 pin 30 (BOOT0-PB7) | `rtc_scl` | `rtc_sda` |
| Hardware I²C1 on the RTC | **Not possible.** PB6 is `I2C1_SCL` and PB7 is `I2C1_SDA` (AF4), so the lines are crossed. This error was inherited from `l432v2`; see the end of this file. Bit-banged I²C only. | **Possible.** I2C1 on AF4, and I3C1 on AF5 for SCL. |
| R3 (U6 VBACK to GND) | 10 kΩ, C25744 | 12 kΩ, C25752 |
| R7 (`PWR_IN_MIRROR` pull-down) | 10 kΩ | 12 kΩ |
| R105 (L432 BOOT0 pull-down) | 10 kΩ | 12 kΩ |
| Copper | n/a | Only the `rtc_scl`/`rtc_sda` tracks between U3 and U6 changed. The SCL via moved from (123.7, 89.4) to (126.81, 92.58), and track and via counts are the same (489 / 87). |
| Silkscreen title | "BitTag Breakout L432/U375 1.8V V1", 6/7/26 | "BitTag Breakout U375 1v8 V2", 7/28/26 |
| Schematic title block | "Tag Breakout Board with stm32l432k and stm32u375" | "Tag stm32u375 v2" |
| `.kicad_pro` | n/a | Identical design rules. The only differences are the file names and two hidden BOM fields (`Sim.Device`, `Sim.Pins`). |

The J3/J4 pinout and the silkscreen pin labels are the same on both boards. J3 pin 3 is
`rtc_scl` and pin 4 is `rtc_sda` on both, so a tag or cable that mates to the headers
works with either board. Only the U3 pin carrying each signal changed.

The shipped `GERBER-tag-breakout-u375-v2.zip` matches the v2 board file: the moved via
and the new SCL route appear in `CuTop`, and the old route does not.

KiCad DRC passes on both boards as of 2026-11-05: 0 violations and 0 unconnected items.

### What this means for firmware

- **On `lipo-v1`, the RTC must be driven by the software I²C driver.** Because SCL and
  SDA are crossed relative to I2C1, the hardware peripheral cannot be used. This is the
  house-standard slow bit-banged driver on internal pull-ups, so it works as is.
- **On `u375-v2`, I2C1 (PB6/PB7, AF4) is available.** If firmware moves to it, the
  internal-pull-up rise time is only adequate at slow bit-bang rates (see the top-level
  `AGENTS.md`). Standard mode at 100 kHz or above needs external pull-ups, and the board
  has none.
- **The pin assignment differs between the boards.** If the software driver's SCL/SDA
  pins are hard-coded, one build will not talk to the RTC on the other board.
- **On both boards, PB7 is the U375 BOOT0 pin and carries an I²C line** (SCL on
  `lipo-v1`, SDA on `v2`). Firmware has to program the option bytes so that BOOT0 comes
  from the option bit rather than the pin, then read them back to check. Otherwise an
  I²C line held high at reset boots the system bootloader.

### Housekeeping found while comparing

These are not design changes, but they make the two directories harder to tell apart:

- `tag-breakout-u375-v2/` holds copies of lipo-v1's files:
  - `tag-breakout-l432-u375-lipo-v1-design-review.md`, a review of the *other* board
    dated 2026-06-09. v2 has no review of its own.
  - In `jlcpcb/production_files/`, lipo-v1's BOM, CPL and Gerber zip (byte-identical to
    the originals) alongside its own.
- `tag-breakout-u375-smps/` also held both boards' production files and the lipo-v1
  review. It turned out to be a copy of `u375-v2` and has been moved to
  `BoardDesigns/Archive/`; see below.
- The `stm32` sub-sheet is still titled "Tag Breakout with stm32l432 for 1.8V core" on
  both boards, although it holds the U375.
- `lipo` in the v1 name: neither board has a LiPo charger. The only external-power input
  is `PWR_IN` on J1, through D4. *To confirm with the designer: whether the name means
  "for LiPo-powered tags".*
- The 10 kΩ → 12 kΩ change was made to use JLCPCB house parts (designer, 2026-11-05).
  For the record, as of 2026-11 both C25744 (10 kΩ) and C25752 (12 kΩ) are listed as
  JLCPCB *basic* parts. Either stock or basic-part status at order time (2026-07) was
  different, or "house parts" means a parts inventory held at JLCPCB. Electrically,
  12 kΩ works for all three roles: RTC VBACK tie-down, load-switch ON pull-down and
  BOOT0 pull-down.

---

## `tag-breakout-l432v1` vs `tag-breakout-l432v2`

**In short, `l432v2` is `l432v1` with the RTC's SCL and SDA swapped at the tag
MCU, and with BOM fields cleaned up for JLCPCB assembly.** This is the same kind of
change as between the U375 pair above, but here it goes the *wrong* way: v1 is wired
for the hardware I²C1 peripheral and v2 is not. Placement of all 43 footprints, the
outline, the 2-layer stackup, the GND zones, the design rules and the rest of the
routing are identical.

### What both boards are

They are a 53.34 × 73.66 mm, 2-layer, 1.6 mm board: an STM32L432 tag core at 3.3 V
with an on-board programmer. They are an older and simpler design than the U375 pair.
There is no 1.8 V domain and no level shifters.

- **Programmer: U101, an STM32F042 (LQFP-32).** It runs USB directly on PA11/PA12 from
  a USB Mini-B (J104), with no ESD part. It also has a DFU button on BOOT0 (U105, with
  pull-down R105), a green LED on PB3, UART TX on PB6 to J2, and its own SWD header,
  J102. U101 drives the tag directly at 3.3 V:
  - `TAG_SCK` from PA5
  - `TAG_SWDIO` from PA6 through R106 (200 Ω)
  - tag reset from PA0 through R104 to Q1
  - `PWR_IN_MIRROR` on J1 from PB1
- **Power.** VUSB and `EXT_PWR` (on J1) are diode-ORed through D2/D3 into an XC6206
  3.3 V LDO (U1). U4, a TS5A3159 SPDT analog switch controlled by `EXT_PWR`, selects
  whether the tag supply comes from the board's +3V3 or from `J1.PWR_IN`. The selected
  supply reaches `TAG_3V3` through a series resistor of 0, 35.7, 82 or 100 Ω, chosen
  with SW1, a 4-position DIP switch. These are the "0/35/80/100" silkscreen labels,
  presumably a current-sense shunt for measuring tag current.
- **Tag side (`TAG_3V3`).** It supplies:
  - **U3, an STM32L432 (UFQFPN-32)**
  - **U6, an RV-3028 RTC**, whose CLKOUT drives U3 PC14. R3 ties U6 VBACK to GND.
- **Breakout headers.** J3 and J4 are 1×17 headers. The J3/J4 signal order is the same
  as on the U375 pair, with `TAG_3V3` where those boards have `TAG_1V8`.

### Differences

| | `l432v1` | `l432v2` |
|---|---|---|
| U3 pin 29 (PB6) | `rtc_scl` | `rtc_sda` |
| U3 pin 30 (PB7) | `rtc_sda` | `rtc_scl` |
| Hardware I²C1 on the RTC | **Possible.** PB6 is `I2C1_SCL` and PB7 is `I2C1_SDA` (AF4). | **Not possible.** The lines are crossed, so bit-banged I²C only. |
| Copper | n/a | Only the `rtc_scl`/`rtc_sda` tracks between J3, U6 and U3 were rerouted (15 segments replaced by 20, plus one new SCL via at (124.74, 91.89)). Track count 417 → 421, vias 52 → 53. |
| BOM fields | Several MPNs blank, and several LCSC numbers with a leading or trailing space (`" C15849"`, `"C8218 "`, …) | MPNs filled in and the spaces removed. One space remains: SW1 MPN `" DSHP04TSGET"`. |
| Q1 | `Q_NPN_BEC`, LCSC C20527, no MPN | 2SC1623 (hFE 300–400), LCSC C2133 |
| Silkscreen title | "BitTag Breakout L432 V1", 6/6/25 | "BitTag Breakout L432 V2", 5/23/26 |
| File format | KiCad 8 (`20240108`) | KiCad 10 (`20260206`). All the other "differences" in a raw diff are format churn. |
| Fab package | None in the directory | `jlcpcb/production_files/`, dated 2026-05-23. Its Gerbers match the v2 board file. |

Resistor values, every other net, and the `.kicad_pro` design rules and net classes are
the same. Both boards pass DRC as of 2026-11-05 except for 34 `lib_footprint_mismatch`
warnings, the same on each: footprints that differ from their current library copy, not
connectivity or clearance errors.

### What this means for firmware

- **On `l432v1`, I2C1 on PB6/PB7 (AF4) can drive the RTC; on `l432v2`, only the
  software I²C driver can**, with SCL on PB7 and SDA on PB6.
- On the L432, unlike the U375, PB7 is not the BOOT0 pin. BOOT0 is the dedicated pin
  31, so an I²C line on PB7 needs no option-byte handling here.

### Housekeeping found while comparing

- R4 and R104 have the value 2.2 kΩ and LCSC C4190 (2.2 kΩ), but their MPN is
  `0603WAF1002T5E`, which is a 10 kΩ part. Assembly uses the LCSC number, so the build
  is right, but the MPN misleads anyone reading the BOM. Both boards have this.
- **`l432v1` was fabricated and `l432v2` was not** (designer, 2026-11-05). This is the
  reverse of what the directories suggest: v1 has no fab package, and v2 has a complete
  JLCPCB package that was never ordered. The crossed RTC wiring in v2 therefore never
  reached an L432 board. v2's BOM cleanup is worth carrying forward if the L432 design
  is built again; its RTC swap is not.

---

## `tag-breakout-u375-smps` vs `tag-breakout-u375-smps-v1`

**`smps-v1` is the real design and the one that was fabricated (ordered 2026-08-21).
`tag-breakout-u375-smps` is an unmodified copy of `u375-v2` that was never developed.**
Its schematic has the same parts and nets as `u375-v2`, and its PCB has the same
placement, all 576 tracks and vias, and the same silkscreen, down to the title "BitTag
Breakout U375 1v8 V2". Its `jlcpcb/production_files/` holds only copies of the
`u375-v2` and `lipo-v1` packages. **It was moved to
[`BoardDesigns/Archive/tag-breakout-u375-smps`](../Archive/tag-breakout-u375-smps/) on
2026-11-05**, with a README of its own explaining all this.

So the comparison that matters is **`u375-v2` → `smps-v1`**. It replaces the tag's
linear supply with a buck converter, and replaces the switchable tag power with a manual
selector switch. Everything else is unchanged.

### What changed from `u375-v2`

| | `u375-v2` | `smps-v1` |
|---|---|---|
| `TAG_1V8` regulator | U11, a TPS7A0218 LDO (SOT-23-5), fed from `TAG_3V3` | **U2, a TPS62840YBGR buck converter** (6-ball WCSP, 0.97 × 1.47 mm) with L1, a 2.2 µH Murata DFE201612E. VSET is tied to GND, which selects 1.8 V on the YBG part (datasheet Table 1), and EN is tied to VIN, so it is always on. |
| Regulator capacitors | C106, C108 (1 µF), C113 (0.1 µF), C114 (1 µF) | C10 (4.7 µF, input) and C4 (10 µF, output), both Murata 0402 |
| Tag power source | U2, a SiP32432 load switch from +3V3, with ON driven by `J1.PWR_IN_MIRROR` (R7 pull-down). `J1.PWR_IN` can also feed `TAG_3V3` through Schottky diode D4. | **SW2, a slide switch (CJS-1200B, SPDT)**, selects whether `TAG_3V3` comes from the board's +3V3 or from `J1.PWR_IN`. D4 and R7 are removed. |
| `J1.PWR_IN_MIRROR` (pin 1) | Controls tag power | **Not connected to anything** beyond J1 |
| Footprints | 55 | 51: U11, D4, R7 and five capacitors removed; L1, SW2, C4 and C10 added |
| U105 (L432 DFU button) and R105 | Near the tag-power circuit | Moved to the board's top-left corner, (110.1, 56.9), to make room |
| C8 (U3 VCAP, 4.7 µF) | Samsung CL05A475MP5NRNC, C23733 | Murata GRM155R61A475MEAAD, C335105 |
| U5 LCSC | C2928224 (STM32L432KBU6TR) | C94784 (STM32L432KBU6). The same part in different packaging. |
| Silkscreen | "BitTag Breakout U375 1v8 V2", 7/28/26 | "BitTag Breakout U375 SMPS 1v8", 8/19/26, plus `PWR`, `MIR.`, `3V3` and `PWR_IN` labels at SW2 |

Unchanged: the outline, the 4-layer stackup, the programmer (U5, an STM32L432), the 1.8 V
level shifters, the U375 tag MCU, the RTC wiring (SCL on PB6 and SDA on PB7, the correct
assignment) and the J3/J4 pinout.

The TPS62840 ball map in the schematic matches TI's datasheet (SLVSEC6D, Pin Functions):

| Ball | Function | Net |
|---|---|---|
| A1 | GND | GND |
| A2 | VOS | `TAG_1V8` |
| B1 | VIN | `TAG_3V3` |
| B2 | SW | to L1 |
| C1 | EN | `TAG_3V3` |
| C2 | VSET | GND |

### What this means for users and firmware

- **Firmware can no longer switch tag power.** On `u375-v2`, an external signal on
  `J1.PWR_IN_MIRROR` turned the load switch on and off. On `smps-v1`, that pin goes
  nowhere and tag power is set by hand with SW2.
- **The TPS62840 runs in PFM power-save mode only.** The YBG package has no MODE pin, so
  `TAG_1V8` has switching ripple that the LDO did not have. This matters for current
  measurements and ADC work on the tag.

### Fabrication status

- **`smps-v1` was fabricated; the order was placed on 2026-08-21** (designer, 2026-11-05).
  The plain `smps` folder has no fab output of its own, so this is the board that was
  ordered.
- There are two fab packages, both generated on 2026-08-20:
  - `jlcpcb/production_files/` from the JLCPCB plugin, at 14:10
  - `production/` from the Fabrication Toolkit plugin, at 14:59
- **The ordered package is `production/`.** The fab house's returned archive,
  `tag-breakout-u375-smps-v1_Y51.zip` (job `2695677a_y51`, CAM output dated
  2026-08-22), holds the uploaded files in `yg/`. All 15 are byte-identical to the
  contents of `production/tag-breakout-u375-smps-v1.zip`. `jlcpcb/production_files/`
  was generated but not sent.
- **Both packages match the current board.** All 55 sampled `F.Cu` track starts are
  present in each package's top-copper Gerber.
- **The board's design has not changed since.** Commit `842c724` (2026-08-20) is the
  last change to either schematic or PCB. Later commits changed only the schematic title
  block (to "Tag stm32u375 smps", 2026-08-30) and 3D-model paths.
- KiCad DRC passes as of 2026-11-05: 0 violations and 0 unconnected items, apart from
  one `lib_footprint_mismatch` warning.

### Housekeeping found while comparing

- **`tag-breakout-l432v2/DesignNotes.md` describes this board's buck converter, not
  `l432v2`.** `l432v2` has no TPS62840, so the notes are in the wrong directory and
  belong with `smps-v1`. They are also wrong on two points against the board as built:
  - They specify R<sub>SET</sub> = 32.4 kΩ for 1.8 V. That value lies between the 2.8 V
    and 2.9 V windows of the datasheet table (27.55–29.85 kΩ and 36.77–39.83 kΩ), so it
    would select no valid setting. The board correctly ties VSET to GND, which is the
    1.8 V setting.
  - They specify a TDK MLZ1005 inductor and a 22 µF output capacitor. The board uses a
    Murata DFE201612E inductor and a 10 µF output capacitor.
- `smps-v1` still carries `tag-breakout-l432-u375-lipo-v1-design-review.md`, copied in
  with the rest of the `lipo-v1` files. It has no review of its own.

---

## The RTC SCL/SDA swap across the four boards

The I²C wiring on these four boards, oldest first. The RTC and J3 pins are the same on
all four; only the MCU pin carrying each signal changes.

| Board | Date on silkscreen | SCL / SDA at the tag MCU | Hardware I²C1 | Fabricated |
|---|---|---|---|---|
| `tag-breakout-l432v1` | 6/6/25 | PB6 / PB7 | Yes | Yes |
| `tag-breakout-l432v2` | 5/23/26 | PB7 / PB6 | No | **No** |
| `tag-breakout-l432-u375-lipo-v1` | 6/7/26 | PB7 / PB6 | No | Yes |
| `tag-breakout-u375-v2` | 7/28/26 | PB6 / PB7 | Yes | Yes |

The crossing was a mistake introduced in `l432v2`. `lipo-v1`, the first U375 board, was
designed from it two weeks later and inherited the error (designer, 2026-11-05).
`u375-v2` corrected it, putting the lines back to match `l432v1`.

**Among the boards that exist in hardware, `lipo-v1` is the only one with crossed
lines.** Firmware that hard-codes the software-I²C pins needs one setting for `lipo-v1`
and the other for `l432v1` and `u375-v2`. `l432v2` was never built, so it does not
matter in practice.
