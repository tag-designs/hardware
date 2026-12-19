---
name: design-review
description: Review a KiCad tag, base or prototype board in this repository with the kicad-happy analyzers and the house helpers, honouring the board's recorded design intent, and write the review in the house format. Use for any hardware design review, pre-fab check or "is this ready to order".
---

# Review a board design

The house rules are in `AGENTS.md`. Read these sections before starting:

- "Before reviewing any board — read its `.kicad-happy.json` first";
- "House conventions that look like defects but are not";
- "Analyzer false positives seen repeatedly";
- "Reviewing well — what went wrong last time".

The analyzers are the user-installed `kicad-happy` skills (`kicad`, `emc`,
`spice`, `datasheets`, `bom`). Use those skills, not the older copy in
`.agents/skills/kicad/`. The helper scripts are described in
`BoardDesigns/kicad-helpers/README.md`.

## 1. Start from what is settled

- Read the board's `.kicad-happy.json`: intent, power profile, mating base,
  and suppressions with their reasons. Honour the suppressions by hand. For
  schematic and PCB rules they are documentation, not a filter.
- Read the board's previous `<board>-design-review.md`, if any, and its
  designer responses.
- Check `BoardDesigns/Bases/README.md` and sibling boards for whether a
  pattern has already been fabricated. A shipped pattern is a house
  convention, not a finding. Only the boards listed in `AGENTS.md` are known to
  have been built.

If the board has no config, read `Tags/CompassTag/.kicad-happy.json` and
`Tags/BitTagNG/.kicad-happy.json` as examples, and offer to write one.

## 2. Run the analyzers and the checks every review needs

From the board's directory:

```sh
PYTHONPATH=../../kicad-helpers python3 ../../kicad-helpers/padnet_crosscheck.py   # every review
PYTHONPATH=../../kicad-helpers python3 ../../kicad-helpers/stm32_pinmap.py       # any board with an STM32
```

- Run DRC with KiCad's own rules: `kicad-cli pcb drc --format json -o drc.json
  <board>.kicad_pcb`. Run it in the board's own directory, add
  `--refill-zones` when testing a via or track change, and never edit the
  project while KiCad has it open (check for `~*.lck`). See "Running DRC".
- Put the full pin-map table, with alternate-function numbers, in the report,
  and mirror it into `.kicad-happy.json` as `mating_design.host_pin_map`. Its
  three silent checks (signal collisions, pin numbering, what each pin gives
  up) are in "Review output conventions".
- AF tables come from ST's pin data (`af_tables/generate.py`), never from the
  datasheet PDF.
- Verify pinouts against the manufacturer's datasheet
  (`BoardDesigns/libraries/datasheets/index.toml`), never the symbol.

## 3. Write it up

- The report is `<board>-design-review.md` in the board directory, with the
  front matter `docs.py` expects (`type: review`).
- Mark each finding as a defect, a risk or a question. Ask the designer
  before calling intent a defect: a net name does not reveal intent.
- Record the designer's responses in the report, and fold the durable ones
  into `.kicad-happy.json`.
- Keep `analysis/` tracked: set `analysis.track_in_git` in the board's own
  config, and leave a comment-only `analysis/.gitignore` in place.
- Regenerate `docs-index.md` (`../software/docs/tools/docs.py --root . index`).

## 4. Close out, only when the user says the review is complete

"Closing out a review" in `AGENTS.md`:
- an annotated tag `review/<board>-<YYYY-MM-DD>`, which the `board-release`
  skill requires before a release;
- DRC and ERC re-run on the committed state.

No fab package is plotted or committed: the release makes it from its tag.

Tags and commits are made only when the user asks.

## Afterwards

A schematic change also needs the `board-contract` skill. A layout change
needs `board-figures`. An outline change may need a new case (`tag-case`).
