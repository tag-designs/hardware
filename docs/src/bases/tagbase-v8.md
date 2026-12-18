---
description: >-
  The tagbase-v8 base for coin-cell tags, not yet built, which adds USB-C,
  an STM32L432 and reverse-blocking load switches to v7's design: block
  diagram, components, firmware notes.
---

# tagbase-v8

The successor to [tagbase-v7](tagbase-v7.md) for coin-cell tags. It keeps
v7's job and its target interface, a finished tag in a 3D-printed holder
with six pogo pins on its test pads. It replaces almost everything behind
that interface: a USB-C connector, an STM32L432 in place of the STM32F042,
SWD driven by a hardware SPI peripheral, and load switches with reverse
blocking in place of v7's four analog switches.

<figure markdown>
  ![tagbase-v8, top side](../images/boards/tagbase-v8-top.png){ width="420" }
  <figcaption>Top</figcaption>
</figure>

!!! note "Not yet built"

    The fabrication package is complete and every part's placement has been
    checked in JLCPCB's preview, but as of 2026-12-12 the board has not been
    ordered.

## Block diagram

```mermaid
flowchart TB
  subgraph IF["External interface"]
    direction LR
    MCU["STM32L432KB<br/>ST-LINK emulation"]
    REG["XC6206<br/>3.3 V from VBUS"]
    USB["USB-C (J3)"]
    ESD["USBLC6-2P6<br/>ESD protection"]
    SWD["SWD header (J102)"]
  end
  subgraph PWR["Power and measurement"]
    direction LR
    SEL["SiP32432 + SiP32431<br/>supply select"]
    CHG["620 Ω / 1.5 kΩ / 2 kΩ charge array<br/>+ 6-way DIP switch"]
    MODEL["0 / 33 Ω / 100 Ω<br/>battery models"]
    ADC["SiP32431<br/>VBAT to ADC"]
    EXT["J1: Joulescope<br/>TAG_3V3_IN, EXT_PWR, TAG_MIRROR"]
  end
  subgraph TGT["Target interface"]
    direction LR
    POGO["6-pin pogo connector (J101)<br/>6pin_tagpoints_double_screws"]
    JST["6-pin JST-ZH (J2)<br/>cabled tags"]
  end
  IF --- PWR
  PWR --- TGT
```

## Major components

| Role | Part | Notes |
| --- | --- | --- |
| Programming processor | STM32L432KBU6 | Emulates ST-LINK; host link is a USB virtual COM port, no UART |
| Regulator | XC6206P332MR | Fed directly from VBUS; the base runs from USB only |
| USB | USB-C receptacle, USBLC6-2P6 | 5.1 kΩ CC pull-downs; ESD array on D+/D− |
| Supply select | SiP32432 + SiP32431 | One enable, opposite polarity; see below |
| Battery voltage | SiP32431 | Connects `TAG_VBAT` to the ADC only while measuring |
| Charger | 620 Ω, 1.5 kΩ, 2 kΩ + 6-way DIP switch | Matched to MS621/920, MS518 and MS412/414 cells |
| Battery models | 0, 33 Ω, 100 Ω | Selected on the same DIP switch |
| Target connectors | `6pin_tagpoints_double_screws`, JST-ZH 6-pin | Pogo pins onto a tag, or a cable to one |
| Indicators | Red and green status LEDs, green USB LED, DFU button | |

## What is distinctive

**The supply switch can never short its two sources.** The tag's supply comes
from one of two sources: the base's own 3.3 V, or a
[Joulescope](https://www.joulescope.com/) on `J1`. Each source has its own load
switch, a SiP32431 (on when its enable is high) on 3.3 V and a SiP32432 (on
when its enable is low) on the Joulescope input. Both enables share one wire,
`TAG_3V3_EN`, so exactly one switch is on at a time, with no inverter and
nothing for firmware to get wrong.

The pull-down on that wire decides what happens before firmware runs. With the
base unpowered or the processor in reset, the Joulescope side is on and the
base side is off. That order matters, because these switches block reverse
current only while they are off. The switch on the base's own rail is the one
that is off when the base is dead, so connecting the Joulescope before the USB
cable, or seating a tag that is running on its own cell, cannot feed current
back into an unpowered base.

v7's analog switches could not promise that. Their signal pins clamp to their
own supply, so with the base unpowered they conducted a tag's or a Joulescope's
voltage into the base's rail. The load switches also measure better. They draw
about 0.01 nA from the source they switch and leak about 0.2 nA when off,
against the tens of nanoamps a coin-cell tag can sleep at.

**One switched node feeds both the supply and the charger.** The selected
source drives both the 3.3 V supply options and the coin-cell charge resistors,
and the DIP switch picks which reaches the tag. v7 needed a separate switch for
the charger. Here it inherits whichever source is selected, so the Joulescope
measures a charging tag as well as a running one.

**SWD is hardware SPI, with no switch in the path.** `SPI1` drives the tag's
`SWCLK` from its clock pin, and its data-in and data-out pins are tied together
through 100 Ω to drive the bidirectional `SWDIO`. This is the scheme used on
[tag-breakout-u375-smps-v1](tag-breakout-u375-smps-v1.md). A second 100 Ω
between that node and the tag replaces v7's `SWDIO` switch, and firmware
isolates the line by leaving the pins as inputs.

## Firmware notes

| Signal | Pin | Behaviour |
| --- | --- | --- |
| `TAG_3V3_EN` | PB0 | High: base supplies the tag. Low or floating: Joulescope. **Opposite to v7.** |
| `ADC_EN` | PA2 | High connects `TAG_VBAT` to `VBAT_ADC` (PA1); wait about 200 µs before sampling |
| `TAG_RESET` | PA0 through 2.2 kΩ | Drive low to reset the tag; release as an input |
| `EXT_PWR_SENSE` | PA7 through 10 kΩ | Joulescope present; use the internal pull-down |
| SWD to tag | PB3, PB4, PB5 | `SPI1` on AF5; keep PB5 an input except while driving `SWDIO` |
| LEDs | PA15 red, PB1 green | Active low |

The full pin map, with alternate-function numbers, is in the board's
`.kicad-happy.json` under `mating_design.host_pin_map`.

## Design files

[Design directory on GitHub](https://github.com/tag-designs/hardware/tree/main/BoardDesigns/Bases/tagbase-v8){ .md-button }
[Schematic (PDF)](../schematics/tagbase-v8.pdf){ .md-button }

The board's `.kicad-happy.json` records the design decisions, the firmware
contract and the JLCPCB rotation corrections. The review state is in git tag
`review/tagbase-v8-2026-12-12b`.
