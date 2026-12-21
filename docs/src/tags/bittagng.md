---
render_macros: true
description: >-
  The BitTagNG board, a BitTag with 4 MB of external flash that has been
  built and tested but may be a dead end: block diagram, components, what it
  records and power.
---

# BitTagNG

BitTagNG is a BitTag with external memory. The schematic's own title block calls
it exactly that. It keeps the BitTag idea — an accelerometer with a hardware
activity state machine, a processor that sleeps between transitions — and adds a
flash chip so the record is no longer bounded by the processor's internal flash.

!!! note "Fabricated and tested, but possibly a dead end"

    This board has been built and exercised. Whether it becomes the line BitTag
    development continues along is not settled; it is documented here because it
    exists and was measured, not because it supersedes
    [BitTagv7](bittag.md).

## The board

<div class="grid" markdown>

<figure markdown>
  ![BitTagNG, top side](../images/boards/BitTagNG-top.png)
  <figcaption>Top</figcaption>
</figure>

<figure markdown>
  ![BitTagNG, bottom side](../images/boards/BitTagNG-bottom.png)
  <figcaption>Bottom</figcaption>
</figure>

</div>

The external flash is what distinguishes this board from BitTagv7, alongside the processor, RTC and accelerometer. These are rendered from the KiCad layout by `kicad-cli`; see
[Board Designs](../boards/index.md) for how they are regenerated.

## Block diagram

```mermaid
flowchart LR
  subgraph TAG[BitTagNG]
    direction LR
    subgraph ON[Always on]
      direction TB
      RTC["RV-3028-C7<br/>RTC"]
      MCU["STM32L432KCU6<br/>processor"]
      ACC["ADXL367<br/>accelerometer"]
      FLASH["AT25FF321A<br/>4 MB serial flash"]
      RTC --- MCU
      MCU --- ACC
      MCU --- FLASH
    end
    subgraph PWR[Power]
      BAT["MS621FE-FL11E or<br/>MS920SE-FL27E<br/>D401 Schottky"]
    end
    IF["Interface<br/>SWD + pogo pads"]
  end
  ON --- PWR
  ON --- IF
```

No switched section. Both the accelerometer and the flash were chosen for
quiescent currents low enough to stay powered, so there is nothing a load switch
would earn back.

## Major components

| Role | Part | Notes |
| --- | --- | --- |
| Processor | STM32L432KCU6 | |
| RTC | RV-3028-C7 | 32.768 kHz, 1 ppm |
| Sensor | ADXL367BCCZ | 3-axis accelerometer; successor to the ADXL362 in BitTagv7 |
| Memory | AT25FF321A-UUN | 4 MB serial flash, low quiescent current |
| Power | D401 CDBQC0130L-HF | Schottky reverse-polarity protection; no regulator |
| Battery | MS621FE-FL11E or MS920SE-FL27E | 5.5 mAh / 230 mg, or 11 mAh / 450 mg |

**The power tree is one diode deep.** An MS621 3 V rechargeable coin cell feeds
`VBAT`, D401 drops it to a `VIN` of roughly 2.8 V, and every device on the board
runs from that directly — processor, accelerometer, flash and RTC alike. The
binding constraint is the 3.6 V shared operating limit of the STM32 and the
ADXL367, against a 4.0 V absolute maximum on both.

!!! warning "The cell chemistry is not a free choice"

    This board takes one of two Seiko rechargeable coin cells: the
    **MS621FE-FL11E** (5.5 mAh, 230 mg) or the **MS920SE-FL27E** (11 mAh,
    450 mg). Which one is a mass-versus-endurance decision for the deployment.

    Neither may be swapped for a 3.7 V LiPo. Without a regulator the rail
    follows the cell, and a LiPo charged to 4.2 V would put roughly 4.0 V on it
    — the absolute maximum rating of both the processor and the accelerometer,
    not merely outside their operating range.

## What it records

The same activity record as a BitTag — one bit per second, aggregated — but
written to 4 MB of external flash rather than to the processor's internal flash.
That is the whole point of the board: it removes the memory ceiling, so the
limit on a deployment becomes the battery and the recovery date rather than the
space available for records.

## Power

**Not measured.** The five targets qualified against [`fw-v0.6`](https://github.com/tag-designs/software/releases/tag/fw-v0.6) are
BitTag, PresTag, CompassTag, UIUCTag and IMUTag; BitTagNG is not among them.

[BitTag's figures](bittag.md#power) are the nearest guide — same processor,
same accelerometer, same unregulated coin cell — but BitTagNG adds 4 MB of
serial flash on the always-on rail, so expect its resting current to be higher.

## The ADXL362 version

The ADXL367 on this board has problems, so BitTagNG-ADXL362 (board code BA)
goes back to the ADXL362 that BitTagv7 uses and keeps everything else: the
{{ board("BitTagNG-ADXL362").size }} outline, the J201 tag points, the mounting
holes, the processor, the flash and the power tree. Not yet fabricated.

<div class="grid" markdown>

<figure markdown>
  ![BitTagNG-ADXL362, top side](../images/boards/BitTagNG-ADXL362-top.png)
  <figcaption>Top</figcaption>
</figure>

<figure markdown>
  ![BitTagNG-ADXL362, bottom side](../images/boards/BitTagNG-ADXL362-bottom.png)
  <figcaption>Bottom</figcaption>
</figure>

</div>

What changes:

- **Accelerometer.** ADXL362BCCZ in place of the ADXL367. Its INT2 drives
  `WKUP4` (PA0 and PA2), as BitTag firmware maps the awake state to INT2.
  VS and VDDIO each have their own 0.1 µF capacitor; the ADXL367's regulator
  capacitor is gone. The SPI pins are unchanged (PA4 to PA7).
- **RTC.** RV-3028-C8, the smaller package of the same part, with the same pins
  and firmware.
- **Layout.** Four layers instead of two, still 0.4 mm thick: a GND plane
  and a VIN plane in the middle, signals outside, as on imutag-smps. The
  whole board is placed and routed again, with the parts drawn in from the
  edges toward the core of the tag. Q501 moved to the back's upper-right
  corner beside the tag points, C502 to the back beside the processor, C404
  to the front.
- **Supply limit.** The ADXL362's absolute maximum is 3.6 V, so the warning
  about LiPo cells above applies with no margin at all.

[Design directory on GitHub](https://github.com/tag-designs/hardware/tree/main/BoardDesigns/Tags/BitTagNG-ADXL362){ .md-button }
[Schematic (PDF)](../schematics/BitTagNG-ADXL362.pdf){ .md-button }

## Design files

[Design directory on GitHub](https://github.com/tag-designs/hardware/tree/main/BoardDesigns/Tags/BitTagNG){ .md-button }
[Schematic (PDF)](../schematics/BitTagNG.pdf){ .md-button }
[Design review](https://github.com/tag-designs/hardware/blob/main/BoardDesigns/Tags/BitTagNG/BitTagNG-design-review.md){ .md-button }

The review covers the power tree and rail headroom, pinout verification across
all five active devices, and the resolution of three original blocking findings.
