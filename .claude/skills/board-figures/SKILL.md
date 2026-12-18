---
name: board-figures
description: Regenerate a board's 3D renders, schematic PDF and board facts (boards.json) after a KiCad change, and run the guards that catch missing 3D models and stale figures. Use after editing a .kicad_pcb, a schematic, boards.toml, or after picking a 3D model in KiCad.
---

# Regenerate board figures and facts

The procedure is `BoardDesigns/REGENERATING.md`. Its table "When something
complains" maps each message to its fix. Commands run from the repository
root.

## 1. Models first

After any KiCad session in which a 3D model was picked through the file
dialog (KiCad then writes an absolute path):

```sh
python3 BoardDesigns/kicad-helpers/check_models.py        # fails on unsafe references
python3 BoardDesigns/kicad-helpers/check_models.py --fix  # rewrites them relative to the board
```

`kicad-cli` draws a missing model as nothing and still reports success, so
this check comes before any render.

## 2. Renders and schematic PDFs

You need KiCad (for `kicad-cli`) and Pillow. Configure in a build directory
outside the source tree:

```sh
cmake -S BoardDesigns -B <build-dir>
cmake --build <build-dir> --target <board>-renders      # or <board>-schematic, or board-docs for all
python3 BoardDesigns/kicad-helpers/check_renders.py     # are the committed figures of the committed designs?
```

- Read the configure line that names `kicad-cli` and the render settings.
- A render takes about 45 seconds; only boards whose sources changed are
  redrawn.
- `check_renders.py --stale-targets` lists the targets that need rebuilding.
- Look at each new render before committing: a clean build does not prove
  every part was drawn.

## 3. Board facts

After changing a board outline, thickness, layers or `boards.toml` (no KiCad
needed):

```sh
python3 BoardDesigns/kicad-helpers/board_facts.py
```

This writes `docs/src/data/boards.json`. Both sites' `board()` macros read the
published copy.

## 4. Contracts, if the schematic changed

A schematic change also makes the design's board contract stale. Use the
`board-contract` skill.

## 5. Check and publish

```sh
python3 ../software/docs/tools/docs.py --root . check
```

Commit the figures, stamps (`BoardDesigns/.render-stamps/`) and data
together. Publish hardware before the sites (the `publish` skill).
