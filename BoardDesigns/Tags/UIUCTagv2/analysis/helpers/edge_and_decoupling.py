#!/usr/bin/env python3
"""UIUCTagv2: part-to-edge distances and MCU/flash/barometer decoupling.

Run from the board directory with the run's PCB analysis:

    python3 analysis/helpers/edge_and_decoupling.py analysis/<run>/pcb.json

Reads the analyzer's PM-002 findings (part courtyard to board edge, warned
below 1 mm) and its decoupling_placement table (centre-to-centre distances).
"""
import json
import sys

d = json.load(open(sys.argv[1]))
near = [f["summary"] for f in d["findings"] if f["rule_id"] == "PM-002"]
print("near edge: " + ("; ".join(sorted(near)) or "none"))
for ic in d.get("decoupling_placement", []):
    caps = ic.get("nearby_caps", [])
    print(ic.get("ic") or ic.get("reference"), ", ".join(
        f"{c.get('cap') or c.get('reference')} {c.get('distance_mm')} mm" for c in caps[:5]))
