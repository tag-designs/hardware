---
description: >-
  The Multicharger bench charger for tags on Seiko MS coin cells: how it
  charges a cell, what its Go and No Go indicator means, its revisions and
  fabrication.
---

# Multicharger

A USB-powered bench charger for tags that run from Seiko MS-series
rechargeable coin cells. A finished tag sits on the same six-pin pogo array as
on the [tag bases](../bases/index.md), but nothing here programs or measures
it: the board only charges the cell through a selectable resistor and shows
whether the cell has reached its charge voltage. That is not the same as fully
charged: [see below](#the-go-no-go-indicator).

The current design is `BoardDesigns/Chargers/Multicharger-jlcpcb-v6`
(silkscreen "BitTag Charger V6.0"). The boards in use are its predecessor,
`Multicharger-jlcpcb` (V5.1), which is kept unchanged as their record.

<figure markdown>
  ![Multicharger v6, top side](../images/boards/Multicharger-jlcpcb-v6-top.png){ width="420" }
  <figcaption>Top</figcaption>
</figure>

The [schematic](../schematics/Multicharger-jlcpcb-v6.pdf) is exported from
the drawing the board was laid out from.

## Block diagram

```mermaid
flowchart TB
  USB["USB Mini-B (J104)"] --> D104["1N5819WS<br/>Schottky"]
  USB --> BLUE["Blue LED<br/>USB present"]
  JST["J101 / J102<br/>JST-PH VIN, optional"] --- VIN
  D104 --> VIN(("VIN"))
  VIN --> LDO["AP2210N-3.3<br/>±1%, reverse blocking"]
  VIN --> CMP["TPS3700<br/>window comparator"]
  LDO --> V33(("+3V3"))
  V33 --> SW["SW101: 680 Ω / 1.5 kΩ / 2.2 kΩ / spare"]
  V33 --> TVIN["Tag VIN (J103 pin 5)"]
  SW --> VBAT(("TAG_VBAT<br/>J103 pin 6"))
  VBAT --> DIV["91 kΩ / 13 kΩ<br/>÷ 8"]
  DIV --> CMP
  CMP --> GO["Green: Go"]
  CMP --> NOGO["Red: No Go"]
```

## Major components

| Role | Part | Notes |
| --- | --- | --- |
| Input | USB Mini-B (J104), 1N5819WS (D104) | Power only; D+ and D− are not connected |
| Optional input | 2 × JST-PH 2-pin (J101, J102) | On `VIN` after the diode; not assembled by JLCPCB |
| Charge source | AP2210N-3.3TRG1 (U106) | ±1% at 25 °C; must block reverse current, see below |
| Charge selection | 680 Ω, 1.5 kΩ, 2.2 kΩ + 4-way DIP switch (SW101) | The fourth position (R2, "spare") is unpopulated |
| Charge indicator | TPS3700DDCR (U101) | Compares `TAG_VBAT ÷ 8` against its 0.4 V reference |
| Indicators | Blue (D102), green "Go" (D103), red "No Go" (D101) | Everlight /6T blue and green |
| Target | `6pin_tagpoints_double_screws` (J103) | The same footprint as [tagbase-v8](../bases/tagbase-v8.md) |

## Charging an MS cell

Seiko's charge specification for the MS series is 2.8–3.3 V, with 3.1 V
recommended, through a series resistor that limits the current. The source
must never exceed 3.3 V. Here the source is the 3.3 V regulator itself, which is
why its accuracy matters, and the series resistor is whichever SW101 positions
are closed. The silkscreen gives the setting for each cell:

| Cell | Resistor | SW101 position |
| --- | --- | --- |
| MS920 | 680 Ω | 1 |
| MS621 | 680 Ω | 1 |
| MS518 | 1.5 kΩ | 2 |
| MS414 | 2.2 kΩ | 3 |

The current tapers as the cell voltage approaches 3.3 V. Into a completely
flat cell it is at most 4.9 mA on 680 Ω, and 8.6 mA with every position closed.

The tag's own `VIN` (J103 pin 5) is fed from the same 3.3 V rail, so the tag is
powered from the charger for as long as it sits on the pins.

## The Go / No Go indicator

R103 and R104 divide `TAG_VBAT` by 8 for U101, whose two outputs share the
one sense node. Green ("Go", `OUTB` low) lights above about 3.20 V, and red
("No Go", `OUTA` low) below about 3.16 V; both are nominal thresholds. The LEDs
run from `VIN`, so they work even with a flat cell.

!!! warning "Go does not mean fully charged"

    The green LED only shows that the cell has reached the charge voltage. The
    cell is not yet fully charged at that point: MS cells must be held at the
    full charge voltage for **48 hours** to reach full charge. Leave the tag on
    the charger for 48 hours after green lights.

!!! note "Green may not light on the 2.2 kΩ position"

    The divider draws about 31 µA from the cell, and on the charge path that
    current flows through the charge resistor. On 2.2 kΩ a full cell settles
    near 3.23 V, inside the comparator's 3.11–3.29 V tolerance band for the
    green threshold, so an MS414 at its charge voltage may still show red. This was
    accepted for v6; raising the divider tenfold would remove it.

## Reverse current

With USB unplugged, a tag still on the pins and a switch position closed, the
cell drives `+3V3` back through the charge resistor. The regulator must block
that current, or it would drain the cell into the dead supply. The AP2210N does,
as did V5.1's AP7370. An XC6206-class regulator, used elsewhere in the tag
family, does not, and must not be substituted here.

## Target interface

J103 uses the house six-pin pogo array in the same numbering as the tag bases.
Only three pins are used:

| J103 pin | Net | Tag side |
| --- | --- | --- |
| 2 | GND | GND |
| 5 | `+3V3` | Tag `VIN` |
| 6 | `TAG_VBAT` | The cell |
| 1, 3, 4 | not connected | Reset, SWDIO, SWCLK |

The footprint is hole for hole the one on
[tagbase-v8](../bases/tagbase-v8.md) and `tagbase-lipo-v1`, so a tag holder
made for those bases fits here. The four M2 mounting holes (MK101–MK104) are
where they were on V5.1.

## Revisions

| Version | Date | Change |
| --- | --- | --- |
| V5.1 | | `Multicharger-jlcpcb`: the boards in use, AP7370 regulator |
| V6.0 | 2026-12-09 | Parts refresh for JLCPCB: AP2210N-3.3 regulator, 4.7 µF output capacitor (was 2.2 µF, for AP2210 stability), TPS3700DDCR, Everlight blue and green LEDs. Layout unchanged |
| V6.0 | 2026-12-14 | J103 moved to the tagbase-v8 pogo footprint (two more 1.59 mm holes, the large holes 2.44 → 2.16 mm); footprints refreshed to the KiCad 10 library |

The 2026-12-14 revision was checked with DRC and ERC clean apart from three
LED library warnings, every schematic pin matched to its PCB pad, and the
Gerbers compared against the board. It is tagged
`review/Multicharger-jlcpcb-v6-2026-12-14`.

## Fabrication

Two layers, 1.6 mm, assembled by JLCPCB from
`jlcpcb/production_files` (BOM, CPL and Gerber zip from kicad-jlcpcb-tools).
Placement rotations come from a board-local corrections table in
`jlcpcb/project.db`, which has been checked in JLCPCB's preview; keep the
plugin on that table, not the global one. The pogo pins in J103 and the
optional J101/J102 are fitted by hand.
