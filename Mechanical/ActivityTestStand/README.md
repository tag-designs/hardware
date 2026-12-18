---
type: readme
status: current
summary: Lists the activity test stand's mechanical files (geometry script, FreeCAD assembly, acrylic plates, renders) and says where its procedure, results, tools and raw runs moved in the software and data repositories.
---

# Activity test stand: mechanical design

This directory holds the stand as a physical object: its geometry and checks
(`teststand.py`), the FreeCAD assembly and STEP (`build_model.py`,
`teststand.FCStd`), the two acrylic plates (`make_plates.py`, `plates/`), the
renders, and the LX-16A servo's protocol PDF. `DESIGN-NOTES.md` describes the
build, and the Makefile's header lists its targets.

Everything about **using** the stand moved on 2026-12-06 (from commit
`feeb03e`, where its history is):

| What | Where now |
| --- | --- |
| Procedure for running a trial | software repository, `docs/bench/activity-stand.md` |
| Test report | software repository, `docs/bench/activity-stand-results.md` |
| Servo and test plan, lessons learned | software repository, `docs/investigations/2026-10-activity-stand.md` and `2026-10-activity-stand-lessons.md` |
| Tools (`lx16a.py`, `stand_profile.py`, `run_trial.py`, `edge_log.py`, `analyze_*.py`) | software repository, `embedded/tools/activity-stand/` |
| Raw run files (`runs/`) | private data repository, `bench/2026-10-28-bittag-activity-stand/` |

They moved because their results feed the software's run-time estimates, so a
new result and the estimate it changes belong in one commit.
