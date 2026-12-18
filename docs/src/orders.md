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
{{ n.orders }} orders of {{ n.designs }} designs, {{ n.boards }} boards in all.
Each row is one run at one fab; a reorder is a new row. The **board text** is
what is printed on the board's silkscreen, which is how a board in hand is
matched to its order.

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

## Thickness changes and substitutions

‡ marks an order made at a thickness other than its layout's, and § one with a
part fitted, or approved to be fitted, in place of the one the design names.

{{ orders_notes() }}
