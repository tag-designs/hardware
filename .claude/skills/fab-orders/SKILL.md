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
- Leave `release` empty until the design has releases (plan item 4 of the
  decision).
- Run the check before committing:

  ```sh
  python3 BoardDesigns/kicad-helpers/check_orders.py
  ```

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

Not yet harvested. Through Claude in Chrome, signed in to the account. Write
this section from what works when its history is harvested (plan item 3).

## PCBWay

Not yet harvested. Through Claude in Chrome, as for JLCPCB.
