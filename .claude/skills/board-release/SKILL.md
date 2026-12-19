---
name: board-release
description: Release a board design for fabrication: check that its design review is complete and the design unchanged since, fix its title blocks and silkscreen code, get JLCPCB's part rotations right on drafts, then tag, push and make the fab packages and GitHub release with hw_release.py, and hand over for ordering. Use when a board is to be ordered (JLCPCB, PCBWay or CircuitHub), or a past release reordered.
---

# Release a board

A release is a design exactly as a fab is sent it: a tag
`hw/<tag|support>/<design>/r<N>` on a pushed commit, and fab packages made
from that tag by `kicad-cli`, kept as the assets of its GitHub release. The
model is decision 0016 on the project site
(`tag-designs.github.io/decisions/0016-board-codes-and-packages.md`); the
tools are `BoardDesigns/kicad-helpers/hw_release.py` and `fab_package.py`
(their README rows). Commands run from the repository root; `<design>` is
the directory under `BoardDesigns/`, e.g. `Tags/UIUCTag`.

**The user decides** which design is released and why, and is asked before
each step that leaves the machine: pushing commits, `release --apply` (which
pushes the tag, published at once and never movable), uploading to a fab, and
ordering. Never edit a design while KiCad has it open (a `*.lck` file in its
directory).

## 0. Is it a new release, or a reorder?

```sh
python3 BoardDesigns/kicad-helpers/hw_release.py status <design>
```

If the design has not changed since its last release, the order is a reorder:
skip to step 6 with `package <design> --release r<N> --fab <fab>`, which
needs that release's tag on GitHub. A retroactive release not yet tagged is
tagged with `hw_release.py tag --apply <design>` and its tag pushed, with the
user's agreement.

## 1. The design review is complete

A release requires the board's latest `review/<board>-<YYYY-MM-DD>` tag (the
`design-review` skill closes a review with it), and no change to the
schematic or layout since, other than the labels of step 2.

- No review tag, or real changes since (a part substitution, a moved track):
  run the `design-review` skill and have the user close it out. A change
  small enough to need no review (an LCSC number, a value's footnote) may be
  accepted instead with `--after-review "<what changed and why it needs no
  review>"`, with the user's agreement; it goes into the release note.
- Read the review's open findings and the designer's responses; a defect still
  open is the user's call, not this skill's.

## 2. Labels: title blocks and the silkscreen code

```sh
python3 BoardDesigns/kicad-helpers/hw_release.py titles <design>
python3 BoardDesigns/kicad-helpers/hw_release.py titles --fix <design>
```

`--fix` makes the schematic's and the layout's title blocks take the revision
`${RELEASE}` and the date `${RELEASE_DATE}` (the layout's revision is what
every Gerber's X2 header carries), gives a layout without a title block the
schematic's title, and writes the project's own values of the release
variables into the `.kicad_pro` (`RELEASE = "dev"`, `BOARD_CODE` from
`boards.toml`), so a plot made outside a release says so. It keeps each title:
if a title is wrong (copied from another board, as UIUCTag's was), ask the
user for the right one and edit it.

The **silkscreen code** (`${BOARD_CODE}${RELEASE_NUM}`, e.g. `UT2`) is placed
by the designer in KiCad, once per design: a text on F or B silkscreen, at
least 0.8 mm high with a 0.15 mm stroke (JLCPCB's minimum; see the `jlcpcb`
skill), clear of pads and the case's contact points, usually replacing a
hand-written version text such as `UIUCv1`. Check that it reads right on a
draft (step 3), where it shows as `<code>?`. Without one the release still
names itself in every file's header; ask the user whether to add it now.

Then DRC (`AGENTS.md`, "Running DRC"), commit the label changes, and, with
the user's agreement, push: `release` requires the design on `origin/main`.
A schematic change also needs `board-contract`; a layout change,
`board-figures`.

## 3. JLCPCB: get the rotations right on drafts

For JLCPCB assembly, before releasing, iterate on drafts until JLCPCB's
placement preview shows every part the right way round:

```sh
python3 BoardDesigns/kicad-helpers/hw_release.py package <design> --draft --fab jlcpcb
```

The draft goes to `/Volumes/Code Development/Build/fab-packages/<board>-draft/jlcpcb-1/`.

1. The user uploads its `gerbers.zip`, `bom.csv` and `cpl.csv` on JLCPCB's
   quote page (PCB assembly), without ordering, and opens the placement
   preview. Claude in Chrome may read the preview with the user's go-ahead;
   uploading and the order are the user's.
2. For each part shown wrongly, note the reference, its footprint (the
   draft's BOM) and the rotation JLCPCB's preview needs.
3. Fix it in `BoardDesigns/jlcpcb-rotations.toml`, never in the schematic or
   the CPL: a `[[pattern]]` for the footprint when every board using it is
   affected, with `from` saying which preview showed it; a
   `[parts."<design>"]` entry when only this part is. The header lists the
   rotations still in question (SOT-23 among them): a preview that settles one
   is recorded there, and in `TODO.md`.
4. Build the draft again (a draft reads the table from the working tree) and
   re-check, until the preview is right. Then commit the table.

PCBWay takes placement as drawn, and CircuitHub reads the design itself:
neither needs this step. A PCBWay order needs `MPN` and `Manufacturer` on every
fitted part, JLCPCB `LCSC`; the draft refuses a part without, naming it.

## 4. Release

A dry run first: it checks everything and names the release, changing nothing.

```sh
python3 BoardDesigns/kicad-helpers/hw_release.py release <design> --fab jlcpcb -m "<what changed and why>"
```

It refuses, saying why: uncommitted changes in the design; the design not on
`origin/main`; no board code in `boards.toml`; title blocks not fixed; no
completed review or a change since; the rotation table, fab profiles or
`boards.toml` uncommitted; KiCad open. The message is the release note: what
changed since the last release and why (e.g. "U2 → XC6808ANC28R-G, LCSC
stock"). Name every fab the release will go to (`--fab jlcpcb --fab pcbway`,
`--fab circuithub`).

When it says "Ready" and the user agrees:

```sh
python3 BoardDesigns/kicad-helpers/hw_release.py release <design> --fab jlcpcb -m "<why>" --apply
```

It tags the commit, pushes the tag, makes the packages from the tag (ERC and
DRC reports with them), and creates the GitHub release with the packages and
the manifest as assets. If it stops part way, run the same command again: it
resumes from the tag. Report the ERC and DRC counts to the user; errors, as
opposed to warnings, need an answer before ordering.

## 5. Check the release

- The GitHub release `hw/.../r<N>` lists, per fab, the package files, the
  manifest and the ERC and DRC reports.
- Render the silkscreen and read the code
  (`kicad-helpers/gerber_silk.py <gerbers.zip> <out-prefix> 40`); open one
  Gerber and check `%TF.ProjectId,<board>,...,r<N>*%`.
- `manifest.json` names the tag, the commit, the KiCad version and, for
  JLCPCB, the rotation table's commit; `fab_data_uncommitted` is empty.

## 6. Hand over for ordering

The user uploads the release's package unchanged: never a fresh plot or an
edited file. For CircuitHub it is the `sources.zip` (the stamped project,
schematic and layout); uploading through CircuitHub's MCP server needs the
user's agreement each time, and the CircuitHub revision is named for the
release (`UIUCTag r2`).

If the fab's engineers correct a rotation after the order, the board has not
changed: fix the table, commit it, and make package 2 of the same release:

```sh
python3 BoardDesigns/kicad-helpers/hw_release.py package <design> --fab jlcpcb --package 2 --upload
```

## 7. Record the order

The `fab-orders` skill: `release = "r<N>"`, `source` the tag's commit,
`evidence = "released"`, and `package` when not 1. When the fab's files are
in the data repository's `orders/`, compare them with the release:

```sh
python3 BoardDesigns/kicad-helpers/fab_package.py selftest --only <order id>
```

Gerbers, BOM and CPL should all be the same; a rotation that differs is a fix
made at the fab, to put in the rotation table.

## The release's documentation

`release` also makes, from the same stamped copy, and attaches to the GitHub
release: the schematic PDF, top and bottom renders, the STEP and GLB of the
assembled board, and the case inputs (`-outline.dxf`, `-board_outline.scad`,
`-geometry.json`), about a minute a board. A tag case is made from these, not
from `main`. In step 5, look at the renders: a part missing from them is a 3D
model that did not resolve (`check_models.py`).

For a release tagged before the packager, the documentation is made and
published with `package <design> --release r<N> --fab <fab> --docs --upload`,
which creates its GitHub release from the tag; with the user's agreement,
since it publishes.

The sites still show the committed figures (`board-figures`); showing the
latest release instead is plan item 3 of decision 0016.
