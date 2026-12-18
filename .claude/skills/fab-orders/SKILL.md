---
name: fab-orders
description: Record a fabrication order (JLCPCB, PCBWay or CircuitHub) in the order database BoardDesigns/orders.toml (which board, how many, from whom, when, thickness, board text, part substitutions), fetching the details and files from the fab, and check it. Use when a board is ordered or received, or to add past orders from a fab's history.
---

# Record a fabrication order

The model is decision 0014 on the project site
(`tag-designs.github.io/decisions/0014-hardware-releases.md`): an order is
one run of a release at one fab. The database is `BoardDesigns/orders.toml`;
its header lists the fields. `kicad-helpers/check_orders.py` checks it, in CI
as well.

## Rules

- **Nothing private in `orders.toml`.** Prices, invoices, addresses and
  tracking numbers stay out; the check refuses fields named for them. A fab's
  downloads go, as fetched, to the private data repository under
  `data/orders/<fab>/<fab_order>/`.
- **Use read access only.** Never place, change or raise an issue on an order,
  approve a part, or edit a fab's board settings. CircuitHub's MCP server
  offers tools that do; do not call them.
- **Two counts: boards made and boards assembled.** `quantity` is the bare
  boards (PCBs) the fab made; `assembled_quantity`, on every assembled order,
  is how many it assembled. JLCPCB and PCBWay often make more than they
  assemble; CircuitHub assembles what it makes, so the two are equal.
- **Record what was ordered, not what the design says.** The thickness is the
  one the fab was given; when it differs from the layout's, say why in
  `thickness_note`. Ask the user when the fab no longer shows it.
- **The board text is read from the board**: the silkscreen gerber, or the
  layout's silkscreen text when the fab built from the KiCad files. It is how
  a board in hand is matched to its order, so copy it exactly.
- **Substitutions name their evidence.** `certain = true` only when the order
  could have used no other part, such as when the fab approved one part for the
  line.
- **Map each fab project to its design with the user** the first time. Names
  drift (`prestagv5` is `Tags/PresTag`, whose files say v3 and silkscreen v4).
- **Every order names its release** (`release`, `source`, `evidence`), and
  orders of one release share the source commit. See "Release before you
  order" below.
- Run the check, then regenerate the published data that the site's Orders
  page and CSV export read, before committing:

  ```sh
  python3 BoardDesigns/kicad-helpers/check_orders.py
  python3 BoardDesigns/kicad-helpers/order_data.py
  ```

## Release before you order

A release is the design exactly as a fab is sent it. From December 2026 every
order is of a tagged release, and its files are made from the tag by
`kicad-helpers/hw_release.py` with `kicad-cli` (decision 0016 on the project
site); the fab plugins are no longer used and packages are no longer
committed.

1. **Get the rotations right on a draft** (JLCPCB assembly). Make a draft from
   the committed design and upload it to JLCPCB's quote page, without ordering,
   to check the placement preview:

   ```sh
   python3 BoardDesigns/kicad-helpers/hw_release.py package <Group>/<design> --draft --fab jlcpcb
   ```

   A wrong rotation is fixed in `BoardDesigns/jlcpcb-rotations.toml` (a
   footprint pattern, or a part entry), never in the schematic or the CPL; a
   draft reads the table as it is in the working tree, so build it again until
   the preview is right, then commit the table.
2. **Release it.** With the design committed and pushed, check it (a dry run),
   then, with the user's agreement, make the release, giving the reason for it
   (e.g. "U2 → XC6808ANC28R-G, LCSC stock"):

   ```sh
   python3 BoardDesigns/kicad-helpers/hw_release.py release <Group>/<design> --fab jlcpcb -m "<what changed and why>"
   python3 BoardDesigns/kicad-helpers/hw_release.py release <Group>/<design> --fab jlcpcb -m "<what changed and why>" --apply
   ```

   It refuses a design that is uncommitted, not on `origin/main`, without a
   board code, or whose title blocks do not take `${RELEASE}` and
   `${RELEASE_DATE}` (`hw_release.py titles`), and uncommitted fab data. If
   nothing has changed since the last release it says so: the order is a
   reorder of that release, made with `package --release r<N>`. `--apply`
   tags, **pushes the tag (which publishes it)**, makes the packages into
   `/Volumes/Code Development/Build/fab-packages/` and creates the GitHub
   release with them; it is for the user to ask for.
3. **Upload the release's package** unchanged. For CircuitHub, the package is
   the stamped sources zip (`--fab circuithub`); uploading through its MCP
   server needs the user's agreement each time.
4. If the fab's engineers correct a rotation after the order, fix the table,
   commit it, and make package 2 of the same release
   (`package <Group>/<design> --fab jlcpcb --package 2 --upload`); the board
   has not changed, so it is not a new release.
5. Record the order with `release = "r<N>"`, `source` the tag's commit,
   `evidence = "released"`, and `package = 2` if not the first. Once the
   fab's files are in `data/orders/`, compare them with the release:

   ```sh
   python3 BoardDesigns/kicad-helpers/fab_package.py selftest --only <order id>
   ```

   It should report Gerbers, BOM and CPL the same; a rotation that differs
   is a fix made at the fab, to put in the rotation table.

`hw_release.py status` lists each design's releases, their tags, and whether
the design has changed since its last release. A KiCad format upgrade or a
3D-model path fix shows as a change too; it is not a new release until it is
sent to a fab.

**Past orders** (before December 2026) were matched afterwards by
`kicad-helpers/match_orders.py` (drill holes and plot dates) and by finding the
files sent among the committed fab packages. Their `evidence` says how;
`uncertain` says why one may be wrong. `hw_release.py tag` makes their tags
from `orders.toml`, a dry run without `--apply`.

## CircuitHub

Through its MCP server (`claude mcp add --transport http --scope user
circuithub https://mcp.circuithub.com/mcp`, then `/mcp` and Authenticate). A
server added mid-session is seen only by a new or reopened session.

1. `list_orders` (limit 100) gives every order: its number (`name`), the
   project and its CircuitHub revision, quantity, status, created and shipped
   dates. Its value and tracking are private: leave them out.
2. `get_project` for each project lists its revisions; `get_board` on the
   ordered revision gives `settings`: `boardThicknessMm`, the stackup's copper
   layer count, `surfaceFinish`, `soldermaskColor`, `silkscreenColor`.
3. `get_bom` gives each line's `specPartNumbers` (what the design files said)
   and `approvedParts` (what CircuitHub may fit, and who added each). A line
   whose approved parts differ from the design's MPN is a substitution:
   `addedBy: automatic` means the fab chose it, `customer` that we did.
4. Read the board text from the design's `.kicad_pcb` silkscreen text
   (`gr_text` on `F.SilkS` or `B.SilkS`).

What CircuitHub does not give:
- **Board settings and BOM approvals are as they stand now**, not as each
  order had them; compare `updatedAt` with the order date, and ask the user
  about any order before a change.
- **The quotes behind past orders are gone**, so which approved part was
  fitted is unknown when a line has more than one: `certain = false`.
- **No files.** CircuitHub builds from the KiCad sources, so there is nothing
  to download into `data/`; the release's sources are what it received.
- **No received date or count**; add them from the user if known.

`list_quotes` returns every price check, with every offer, and is very long.
It is not needed for an order.

## JLCPCB

Through Claude in Chrome, signed in to the account, with Chrome allowing
automatic downloads for jlcpcb.com. Harvested to 2026-12-18; what is known
to be missing is in `data/orders/jlcpcb/README.md`.

1. **The order list** is <https://jlcpcb.com/user-center/orders/>, 15 orders
   a page. Each row is a batch, JLCPCB's order number `W…`, with its date and
   kind. Skip 3D and CNC orders, and those cancelled before production.
2. **A batch's details page** is
   `https://jlcpcb.com/user-center/orderDetails/?batchNum=<W…>`. It holds the
   timeline (submitted, shipped) and one block per item, each under
   "Order Number:": a PCB (`Y<n>-2695677A`, or `P<n>-` for small-batch
   production), its assembly (`SMT…`), a stencil (`SO…`). A batch may hold
   several boards. An assembly block follows the gerber name of its PCB.
3. **Save the order** by running `jlcpcb-harvest.js` (beside this file) in
   that page with the javascript tool, one batch per call. It saves the page
   text and the uploaded gerber, BOM and CPL into the download folder, named
   by batch and item, and reports each file's size. Then run
   `fab-file.sh jlcpcb <batch> <files + 1>` to move them into
   `data/orders/jlcpcb/<batch>/`. Wait for that before opening the next
   batch: leaving the page cancels downloads still being written. Write the
   dataset's manifest afterwards (`data/tools/manifest.py write
   orders/jlcpcb`).
4. **The entries**: `python3 BoardDesigns/kicad-helpers/jlcpcb_order.py
   <data>/orders/jlcpcb/<batch>` drafts one per PCB item: `fab_order` is the
   PCB item's number, with the batch and assembly item in `note`; `ordered`
   and `shipped` the batch's dates; `quantity` in single boards, also when
   panelised; `assembled_quantity` the boards JLCPCB assembled, often fewer
   than it made (an assembly of panels counts each panel's boards);
   the design from the gerbers' `ProjectId`. It leaves `board_text` empty:
   render the silkscreen with `kicad-helpers/gerber_silk.py <zip> <prefix>`,
   look at both sides and copy the board's name exactly. An item whose design
   has no layout left gets no entry, nor does bench equipment such as
   Development/ adapters; list both in the JLCPCB section's header.

A board thinner than JLCPCB offers is ordered at the nearest thickness it
does offer: UIUCTag's and PresTag's 0.4 mm layouts were ordered at 0.6 mm,
the thinnest JLCPCB offered them (Y57, Y14). Say so in `thickness_note`.

What JLCPCB does not give:
- **Files from 2020 are gone**: they download as empty files (the filing
  script drops them). The details page remains.
- **Substitutions are not shown on the details page**: the BOM sent names
  the LCSC parts, and JLCPCB places those or asks first. "Production file"
  is JLCPCB's processed gerber; it is not kept.
- The page sometimes loads with "No Data"; the script then returns
  `NOT LOADED`: reload and run it again.

## PCBWay

Through Claude in Chrome, signed in to the account, with Chrome allowing
automatic downloads for member.pcbway.com. Harvested to 2026-12-18; see
`data/orders/pcbway/README.md`.

1. **The order list** is
   <https://member.pcbway.com/Order/OrderList?type=3> (completed; `&page=N`,
   3 orders a page). The other states are `type=1` (production) and `type=2`
   (delivery). Each order shows its products: a board (`W342455AS…`) with
   size, layers, thickness and finish, and its assembly (`T-…`) with the
   number assembled. Skip 3D-printing orders.
2. **An order's detail page** is
   `https://member.pcbway.com/Order/GroupDetail?GroupId=<n>`, where `<n>` is
   the order number without its letters (G1685312 is 1685312, YK1817995 is
   1817995). It holds the order date, the shipping time, and the files. The
   solder mask and silkscreen colours are only in each board's "View" link,
   which opens a popup.
3. **Save the order** by running `pcbway-harvest.js` in that page with the
   javascript tool, one order per call. It saves the page text, with each
   board's View details appended, and fetches every file from PCBWay's S3
   storage (signed links, which the page may fetch). Then run
   `fab-file.sh pcbway <order> <files + 1>`, and write the manifest
   (`data/tools/manifest.py write orders/pcbway`).
4. **The entries**: `python3 BoardDesigns/kicad-helpers/pcbway_order.py
   <data>/orders/pcbway/<order>` drafts one per board, as `jlcpcb_order.py`
   does: `fab_order` is the order number, with the product numbers in
   `note`; the design from the gerbers' `ProjectId`; `assembled_quantity`
   from the assembly's quantity. Read `board_text` from `gerber_silk.py`'s
   pictures: the zips PCBWay received are gerbers, also when named
   `*.kicad_pcb.zip`.

What PCBWay does not give:
- **Substitutions**: the "Quoted BOM" is PCBWay's quote, not what it fitted.
- An assembly's BOM and centroid may be labelled `.xls` while being CSV.
