OPENSCAD ?= $(HOME)/Software/OpenSCAD-2021.01.app/Contents/MacOS/OpenSCAD
SCAD := IMUTag.scad
# imutag-smps on the lipo tag base. One base, two lids: with the LiPo fitted,
# and without (for testing before it is fitted).
STLS := IMUTag-base.stl IMUTag-lid.stl IMUTag-lid-nobattery.stl

.PHONY: all check assembly clean

all: $(STLS)

IMUTag-base.stl: $(SCAD)
	$(OPENSCAD) -o $@ -D makebase=true -D makelid=false $(SCAD)

# Exported at lid_preview_z=0, so the lid's underside is at z=0.
IMUTag-lid.stl: $(SCAD)
	$(OPENSCAD) -o $@ -D makebase=false -D makelid=true -D lid_preview_z=0 $(SCAD)

IMUTag-lid-nobattery.stl: $(SCAD)
	$(OPENSCAD) -o $@ -D makebase=false -D makelid=true -D lid_no_battery=true -D lid_preview_z=0 $(SCAD)

# Base, both lids, the LiPo (moved by its placement tolerance), the pogo
# insulator, inserts standing 1.0 proud and the dowel tops. Passes when
# OpenSCAD reports an empty top-level object; also fails on any WARNING.
check: $(SCAD)
	@rm -f check.stl check.log
	@$(OPENSCAD) -o check.stl -D makechecks=true $(SCAD) > check.log 2>&1; \
	if grep -q WARNING check.log; then grep WARNING check.log; echo "check: OPENSCAD WARNINGS"; exit 1; fi; \
	grep -q 'top level object is empty' check.log \
		&& echo "check: no interference" \
		|| { echo "check: INTERFERENCE (see check.stl)"; exit 1; }

# The tag as fabricated, with its origin at J201 so the STEP lands in case
# coordinates. The LiPo model is hidden in the board, so assemble.py places
# lipo.step itself.
KICAD_CLI ?= /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
FREECADCMD ?= /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd
BOARD := ../../BoardDesigns/Tags/imutag-smps/imutag-smps.kicad_pcb

tag-board.step: $(BOARD)
	$(KICAD_CLI) pcb export step --subst-models --include-pads -f --user-origin=159x107.25mm -o $@ $(BOARD)

assembly: $(STLS) tag-board.step assemble.py ../tools/fitcheck.py
	$(FREECADCMD) assemble.py

clean:
	rm -f $(STLS) check.stl check.log
