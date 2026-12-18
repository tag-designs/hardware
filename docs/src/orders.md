---
render_macros: true
description: >-
  Every fabrication order of the boards, from JLCPCB, PCBWay and CircuitHub:
  which design, the text printed on the board, when, how many, and how each
  was made, with thickness changes and part substitutions, and a CSV export.
---

# Fabrication Orders

{% set n = orders_count() %}
Every board order placed with a fab, {{ n.first }}–{{ n.last }}:
{{ n.orders }} orders of {{ n.designs }} designs: {{ n.assembled }} boards
assembled, from {{ n.boards }} bare boards made. JLCPCB and PCBWay usually
make more boards than they assemble, so the two counts differ; CircuitHub
assembles what it makes. **Assembled** is what was received ready to use;
**bare boards** is what the fab made, including the spares left
unassembled.
Each row is one run at one fab; a reorder is a new row. The **board text** is
what is printed on the board's silkscreen, which is how a board in hand is
matched to its order. The **release** is the version of the design the fab
was sent, `r1`, `r2` and so on per design; it links to the commit the files
came from. Releases before December 2026 were worked out afterwards from the
files each fab kept, and those marked **?** may be wrong: the notes at the
end say why.

The orders are kept in
[`BoardDesigns/orders.toml`](https://github.com/tag-designs/hardware/blob/main/BoardDesigns/orders.toml),
which this page is generated from, and checked against each design's layout
and schematic on every change. Prices and addresses are not recorded here.

**Download:** [orders.csv](data/orders.csv) (one row per order, for a
spreadsheet) or [orders.json](data/orders.json).

## By design

{{ orders_summary() }}

## Tag boards

{{ orders_table("Tags") }}

## Base boards

{{ orders_table("Bases") }}

## Prototype boards

{{ orders_table("Prototypes") }}

## Chargers

{{ orders_table("Chargers") }}

## Obsolete designs

{{ orders_table("Obsolete") }}

## Uncertain releases, thickness changes and substitutions

? marks a release that may be wrong, ‡ an order made at a thickness other than
its layout's, and § one with a part fitted, or approved to be fitted, in place
of the one the design names.

{{ orders_notes() }}
