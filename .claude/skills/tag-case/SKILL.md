---
name: tag-case
description: Make or change the 3D-printed base and lid that mate a tag to a tag base's pogo array (OpenSCAD, checked in FreeCAD against the real board), from the board's KiCad layout. Use for a new tag board, a changed outline or cell, or a case that does not fit.
---

# Make a tag case

Read both documents before starting:

- `Mechanical/TAGCASES-general-principles.md`: what every case must do;
- `Mechanical/TAGCASE-PROCESS.md`: how, step by step, and the tools.

Start from `Mechanical/UIUCTag/`, the most complete case. `Mechanical/b123d-models/`
is an experimental build123d library that has not yet produced a printed case.

## Steps (from the process document)

1. **Identify the board and what exists.** Compare `board_geometry.py` output
   with sibling boards and with the existing cases. A case may already exist
   under another name. Note which tag base it mates with.
2. **Extract the geometry:**
   `python3 Mechanical/tools/board_geometry.py BoardDesigns/Tags/<board>/<board>.kicad_pcb`.
3. **Mate to the base, size around the tag, place the coin cell and its
   stop, the lid, and the text.** Record every derived number, with its source,
   in the case README.
4. **Verify, in this order:**

   ```sh
   make check      # OpenSCAD intersections: passes on "top level object is empty"
   make assembly   # FreeCAD against the real board, cells, base and pins; non-zero on any failed requirement
   ```

   - Run the negative control once, to prove `make check` can fail.
   - Each `assemble.py` holds only constants and requirements. The shared
     machinery is `Mechanical/tools/fitcheck.py`.
   - A margin is a design decision: change it in one place and say why.
5. **Look at it.** Render the base, the underside and the lid with OpenSCAD
   (commands in step 8 of the process). Renders catch text running off the
   base and walls shaved by reliefs, which neither check sees.
6. **Record it.** The case README holds the changes from the case it started
   from, the derived numbers, the last `make assembly` result, and a
   **Settled** section.

## Tools

OpenSCAD 2021.01, headless FreeCAD 1.1 and `kicad-cli`. None is on `PATH`; the
case folder's Makefile sets them. If they are installed elsewhere on this
machine, override the Makefile's variables rather than editing them.

## Afterwards

Update the hardware site's mechanical page (`docs/src/mechanical/`) if the
case is new, and `docs-index.md` (`../software/docs/tools/docs.py --root .
index`). A printed fit is the final check. Ask the user for its result and
record it.
