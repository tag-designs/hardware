---
type: readme
status: current
summary: A 3D-printed knob for the SS-10-23NP-LE rotary switch on js320-faceplate, giving its dimensions, the OpenSCAD build command and how to tune it after a test print.
---

# JS320 knob

3D-printed knob for SW1, the Nidec **SS-10-23NP-LE** rotary switch on
`BoardDesigns/Development/js320-faceplate`.

| | |
|---|---|
| Outer diameter | 10.0 mm |
| Height | 8.0 mm (top face 8.9 mm above the switch housing) |
| Bore | Ø4.10 clear, 6 crush ribs to Ø3.65, 6.0 mm deep |
| Slot key | 0.55 W × 0.8 H rib across the bore floor (slot is 0.7 W × 1.0 D) |
| Pointer | engraved line on the top face + V-notch down the skirt, in line with the key |

Shaft geometry is from the datasheet outline (Ø3.9 straight knurl, module 0.2,
6.6 mm from the housing, 0.7 W × 1 D slot). It was checked against
`js320-faceplate/SS-10-23NP-LE.stp`: knurl tips Ø3.88, 6.5 mm exposed above a
0.4 mm collar, 1.0 mm slot. The knob seats on the shaft tip and leaves a
0.5 mm gap to the housing.

**The pointer reads the slot direction.** The slot is symmetric, so the
knob can go on at either of two positions 180° apart. Check one switch position
against the pointer when you assemble it.

## Build

```bash
/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD -o js320-knob.stl js320-knob.scad
```

The STL is oriented for printing, top face down, and needs no supports. Use
`-D print_orientation=false` for an upright view.

## Tuning after a test print

- **Too loose / too tight on the shaft:** change `rib_inner_d` (default 3.65;
  the knurl is 3.88). Change it in 0.05 mm steps.
- **Key will not enter the slot:** reduce `key_w` (0.55) or `key_h` (0.8).
- To make the pointer stand out, fill the engraved line with paint or a
  contrasting filament.
