OPENSCAD ?= $(HOME)/Software/OpenSCAD-2021.01.app/Contents/MacOS/OpenSCAD
SCAD := UIUCTagv2.scad
STLS := UIUCTagv2-base.stl UIUCTagv2-lid.stl UIUCTagv2-lid-nobattery.stl

.PHONY: all base lid lid-nobattery check assembly clean

all: $(STLS)

base: UIUCTagv2-base.stl

lid: UIUCTagv2-lid.stl

lid-nobattery: UIUCTagv2-lid-nobattery.stl

UIUCTagv2-base.stl: $(SCAD) board_outline.scad
	$(OPENSCAD) -o $@ -D makebase=true -D makelid=false $(SCAD)

# Exported at lid_preview_z=0, so the lid's underside is at z=0.
UIUCTagv2-lid.stl: $(SCAD) board_outline.scad
	$(OPENSCAD) -o $@ -D makebase=false -D makelid=true -D lid_preview_z=0 $(SCAD)

# For testing a board before its coin cell is fitted; same screws.
UIUCTagv2-lid-nobattery.stl: $(SCAD) board_outline.scad
	$(OPENSCAD) -o $@ -D makebase=false -D makelid=true -D lid_no_battery=true -D lid_preview_z=0 $(SCAD)

# Base/tag, lid/board and lid/base interference. Passes when OpenSCAD reports
# an empty top-level object and writes nothing.
# Also fails on any OpenSCAD WARNING: an undefined variable once dropped the
# no-battery lid's far block entirely and the interference check still passed.
check: $(SCAD) board_outline.scad
	@rm -f check.stl check.log
	@$(OPENSCAD) -o check.stl -D makechecks=true $(SCAD) > check.log 2>&1; \
	if grep -q WARNING check.log; then grep WARNING check.log; echo "check: OPENSCAD WARNINGS"; exit 1; fi; \
	grep -q 'top level object is empty' check.log \
		&& echo "check: no interference" \
		|| { echo "check: INTERFERENCE (see check.stl)"; exit 1; }

# The tag as fabricated, centred on the board, from KiCad.
KICAD_CLI ?= /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
FREECADCMD ?= /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd
BOARD := ../../BoardDesigns/Tags/UIUCTagv2/UIUCTagv2.kicad_pcb

# The board groove is the board's Edge.Cuts outline, not a hand-drawn shape.
board_outline.scad: $(BOARD) ../tools/board_geometry.py
	python3 ../tools/board_geometry.py $(BOARD) --scad $@ > /dev/null

tag-board.step: $(BOARD)
	$(KICAD_CLI) pcb export step --include-pads --user-origin=148.875x108.25mm -f -o $@ $(BOARD)

# Base, lid, tag, both cells, base PCB, pogo connector and dowel pins in
# UIUCTagv2-assembly.FCStd. Writes assembly.log and fails on any unmet requirement
# (../tools/fitcheck.py).
assembly: $(STLS) tag-board.step assemble.py ../tools/fitcheck.py
	$(FREECADCMD) assemble.py

clean:
	rm -f $(STLS) check.stl check.log
