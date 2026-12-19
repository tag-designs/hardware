---
name: board-design
description: Design or revise a tag, base or prototype board in KiCad in this repository, following the house conventions, from choosing a starting design to a reviewed board with figures, facts, contract, case and documentation. Use when starting a new board, revising one, or changing parts on one.
---

# Design or revise a board

There is no single procedure document for this. The steps below name the
document that owns each part: `AGENTS.md` (house conventions), the
`design-review` skill, and `BoardDesigns/REGENERATING.md`. Use the
user-installed `kicad-happy` skills for analysis and part sourcing (`kicad`,
`datasheets`, `bom`, the distributor and fab skills).

## 1. Start from the nearest design

- Find the closest fabricated sibling in `BoardDesigns/Tags/` or `Bases/`, and
  read `BoardDesigns/README.md` and `Bases/README.md` for how look-alike
  boards differ. Templates are in `BoardDesigns/Templates/` (`TagProto`,
  `TagProtoLiPo`).
- Copying a directory copies its sibling's names. Rename the
  `CMakeLists.txt`, review files and any `.kibot.yaml` (see `TODO.md`).
- Libraries and 3D models must be reached through the shared
  `BoardDesigns/` folders by relative path, never an absolute path or a
  machine-only variable. Run `check_models.py` after picking a model in KiCad.

## 2. Follow the house conventions

The section "House conventions that look like defects but are not" in
`AGENTS.md` lists the deliberate choices. Examples: no external I²C or
chip-select pull-ups, the reset transistor's base resistor on the base, and
4 mil traces on dense tags. A change to one of them is a design decision.
Ask the user, and record it.

- **STM32 pins:** use KiCad pin alternates to declare each pin's function
  (`af_tables/add_pin_alternates.py` for a symbol that lacks them). Check the
  map with `stm32_pinmap.py`. Firmware reads it through the board contract.
- **Parts:** put the MPN in the `MPN` field. Add each new part's datasheet to
  `libraries/datasheets/` and its prefix to `index.toml`.
- **Intent:** write the board's `.kicad-happy.json`: power profile, mating
  base, settled decisions. Follow `Tags/CompassTag/.kicad-happy.json`.

## 3. Check and review

ERC and DRC with the project's own rules ("Running DRC" in `AGENTS.md`), then
the `design-review` skill.

## 4. Everything that reads the board

| What | How |
| --- | --- |
| Renders and schematic PDF | `board-figures` skill |
| Size, layers, cells, mass | `BoardDesigns/boards.toml`, then `board_facts.py` |
| What the firmware needs | an entry in `contracts.toml`, then the `board-contract` skill |
| A case | `tag-case` skill |
| Documentation | the board's page under `docs/src/`, and its `hardware.md` in the firmware's board directory |

## 5. Fabrication

The review tag is in "Closing out a review" in `AGENTS.md`. A release, and
the fab packages made from it, are the `board-release` skill's; ordering is the
user's decision, and an order is recorded in `BoardDesigns/orders.toml` by the
`fab-orders` skill.
