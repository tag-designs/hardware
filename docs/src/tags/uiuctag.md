---
render_macros: true
description: >-
  The UIUC Tag (BitPresTag) board, which combines an ADXL362 activity
  accelerometer with a BMP585 pressure sensor: block diagram, components,
  what it records and power.
---

# UIUC Tag (BitPresTag)

The UIUC tag combines the two simplest sensing strategies in the family on one
board: a BitTag's activity accelerometer and a PresTag's pressure sensor. The
board documented here is **UIUCTag**: a Bosch BMP585 for pressure and an ADXL362
for activity, on a {{ board("UIUCTag").size }}, {{ board("UIUCTag").thickness }} {{ board("UIUCTag").layers }} board.

## The board

<div class="grid" markdown>

<figure markdown>
  ![UIUCTag, top side](../images/boards/UIUCTag-top.png)
  <figcaption>Top</figcaption>
</figure>

<figure markdown>
  ![UIUCTag, bottom side](../images/boards/UIUCTag-bottom.png)
  <figcaption>Bottom</figcaption>
</figure>

</div>

The 10 ohm inrush resistor sits in series between the processor pin and the pressure sensor's supply. These are rendered from the KiCad layout by `kicad-cli`; see
[Board Designs](../boards/index.md) for how they are regenerated.

## Block diagram

```mermaid
flowchart LR
  subgraph TAG[UIUCTag]
    direction LR
    subgraph SW[Switched]
      PRS["BMP585<br/>pressure + temperature"]
      RES["R2 10 Ω<br/>inrush limit"]
      RES --- PRS
    end
    subgraph ON[Always on]
      direction TB
      RTC["RV-3028-C8<br/>RTC"]
      MCU["STM32L432KCU6<br/>processor"]
      ACC["ADXL362<br/>accelerometer"]
      FLASH["AT25FF321A<br/>4 MB serial flash"]
      RTC --- MCU
      MCU --- ACC
      MCU --- FLASH
    end
    subgraph PWR[Power]
      BAT["MS621FE-FL11E or<br/>MS920SE-FL27E<br/>D401 Schottky"]
    end
    IF["Interface<br/>SWD + pogo pads"]
    SW --- ON
  end
  ON --- PWR
  ON --- IF
```

## Major components

| Role | Part | Domain | Notes |
| --- | --- | --- | --- |
| Processor | STM32L432KCU6 | Always on | |
| RTC | RV-3028-C8 | Always on | 32.768 kHz, 1 ppm |
| Sensor | ADXL362BCCZ | Always on | 3-axis accelerometer, activity detection only |
| Sensor | BMP585 | **Switched** | Barometric pressure and temperature |
| Memory | AT25FF321A-UUN | Always on | 4 MB serial flash |
| Power | D401 CDBQC0130L-HF | — | Schottky reverse-polarity protection; no regulator |
| Battery | MS621FE-FL11E or MS920SE-FL27E | — | 5.5 mAh / 230 mg, or 11 mAh / 450 mg |

**The pressure sensor is powered from a processor pin, through a resistor.**
Pin `PB1` drives the net `LPS_PWR`, which passes through a 10 Ω series resistor
`R2` to `LPS_VDD` — the node that actually feeds the sensor's `VDD` and `VDDIO`
along with their decoupling capacitors.

That resistor is not incidental. The BMP585 datasheet specifies a minimum supply
ramp time of 10 µs and states normatively that supplies ramping faster than that
**must** have a 10 Ω series resistor, to avoid damage from repeated power
cycling. Repeated power cycling is precisely this tag's duty cycle. Before R2
was added, the only thing limiting inrush was the processor pin's own output
impedance, which cleared the requirement by somewhere between 1.1× and 2.2× —
and only on an inferred impedance and a firmware speed setting that could change.
With R2 the requirement is met by construction.

!!! note "Back-powering is a firmware contract"

    While `PB1` is low, the sensor's bus lines are still driven from the main
    domain. Firmware must not leave them high, or the sensor can be back-powered
    through its protection diodes.

Two further points worth carrying into firmware. The ADXL362 is driven from
USART2 in synchronous mode, not from an SPI peripheral. And it is used only for
activity detection, in its motion-activated wake-up mode, never in measurement
mode: its `INT2` drives `PA0`/`WKUP1` to wake the processor, and `INT1` is left
unconnected.

!!! warning "The wake line is INT2, not INT1"

    Accelerometer pin 9 goes to `WKUP1`. On the ADXL362 that pin is `INT2`, so
    firmware must map `AWAKE` to `INTMAP2`, as BitTag does. The first ADXL362
    firmware (UIUCTag 3.0.0) carried the ADXL367 build's `INT1` mapping over;
    the wake line then read high continuously and every activity bucket logged
    100%. UIUCTag 3.1.0 (software `fb9d1e0f`, 2026-12-02) maps `INT2` and uses
    BitTag's ADXL362 wake configuration: ±4 g, activity and inactivity both
    referenced to the resting attitude (`ACT_INACT_CTL` 0x3F), inactivity at the
    activity threshold. On the first board a still tag then logged 0% and a
    20-30 s shake logged 95%, 95%, 0% across the minute's three buckets.

!!! note "Why an ADXL362 and not the ADXL367"

    UIUCTag is BitPresTagBMP585 with its ADXL367 replaced by an ADXL362. The
    ADXL367's inactivity detector has too many problems for this tag, so
    BitPresTagBMP585 will not be fabricated. The ADXL362 land pattern is the one
    already proven on BitTagv7, and the processor pin map is unchanged.

## What it records

Activity and altitude together, in one 8-byte record a minute: the active
seconds in each of the minute's three 20 s buckets, from the accelerometer's
wake line, and one pressure and temperature reading. Having both on one tag
means an active period can be read alongside the altitude profile that
accompanied it, rather than inferring one from the other. The 4 MB flash holds
524,288 records, **364 days** of continuous collection.

## Power

Measured on UIUCTag itself (ADXL362), firmware 3.1.0, software `fb9d1e0f`, at
2.4961 V from a Joulescope standing in for the unregulated 2.5 V cell, on
2026-12-02. One board; the running figure is a single 300 s window, an
indication rather than a qualification.

| State | Current |
| --- | ---: |
| `IDLE` | 0.14 µA |
| `RUNNING`, one record a minute, still | **0.81 µA** |
| `FINISHED` | 0.14 µA |

That is 0.024 µA above the same firmware design on the ADXL367 board (0.79 µA),
in line with the ADXL362's higher wake-up current (270 nA against 180 nA). The
release check's running bound is 0.9 µA.

**Where the running current goes.** Each minute record — waking, a BMP585
conversion and an 8-byte flash write — costs about **17 µC**, measured as the
0.23 µA rise when records went from every 5 minutes to every minute. That is
0.29 µA of the 0.81. The rest, about **0.53 µA**, is the floor while running:
RTC, the accelerometer in wake-up mode, and the processor's sleep. Activity is
charged per wake, and BitTag measured it on the
[activity test stand](https://github.com/tag-designs/software/blob/main/docs/bench/activity-stand-results.md)
with the same ADXL362 configuration: about **1.3 µC per bout** at an 8-sample
inactivity count (UIUCTag's default since 2026-12-06), and about 3.2 µC at 1 sample, when a bout
breaks into several wakes. One minute record costs as much as about 13 bouts.

**What a deployment gets.** For the firmware as built, one record a minute.
The still row divides the cell's nominal capacity by the 0.82 µA of the
release qualification (2026-12-06); the activity rows are the endurance
model's, as Tag Monitor's **Run Time** estimate and the
[project site](https://tag-designs.github.io/learn/tags/uiuctag/) give them,
with activity charged at the test stand's bout rate scaled to each level.

<!-- Activity rows from embedded/tags/UIUCTag/endurance.toml in the software
     repository (its generated data/endurance-tables.json). Update them when
     that file changes. -->

| Bird active | Current while logging | 5.5 mAh cell | 11 mAh cell | Memory |
| ---: | ---: | ---: | ---: | ---: |
| Still | 0.82 µA | 280 days | 560 days | **364 days** |
| 10% | 0.87–0.88 µA | 260 days | 520–530 days | 364 days |
| 15% | 0.89–0.91 µA | 250–260 days | 500–510 days | 364 days |
| 20% | 0.92–0.94 µA | 240–250 days | 490–500 days | 364 days |

Battery figures use the cell's nominal capacity, so they are an upper bound.
On the 11 mAh cell the flash, not the battery, ends a deployment: a record is
written every minute for the activity buckets, so storage fills in a year.

Reading pressure less often is a design option the firmware does not offer.
From the figures above, pressure every 2 minutes would cut the still current
to about 0.67 µA and every 5 minutes to about 0.59 µA. That extends a
deployment only on the 5.5 mAh cell, or if records are also written less
often, since the flash still fills in a year.

Full log: [UIUCTag power results](https://github.com/tag-designs/software/blob/main/embedded/tags/UIUCTag/design/power-results.md).

## Design files

[Design directory on GitHub](https://github.com/tag-designs/hardware/tree/main/BoardDesigns/Tags/UIUCTag){ .md-button }
[Schematic (PDF)](../schematics/UIUCTag.pdf){ .md-button }
[Design review](https://github.com/tag-designs/hardware/blob/main/BoardDesigns/Tags/UIUCTag/UIUCTag-design-review.md){ .md-button }

The review carries the full STM32L432 pin map, the ADXL362 pinout checked against
the datasheet, the verified fabrication package, and the case-room change that
lengthened the board by 1 mm. The case is in `Mechanical/UIUCTag`.

Two earlier revisions are in the repository: `BoardDesigns/Tags/BitPresTagBMP585`,
the ADXL367 board UIUCTag is derived from, and `BoardDesigns/Tags/BitPresTag`, the
original pairing of an ADXL362 with an ST LPS27HHTW pressure sensor.
