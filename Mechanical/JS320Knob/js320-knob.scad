// JS320 front-panel knob for the Nidec SS-10-23NP-LE rotary switch (SW1 on
// BoardDesigns/Development/js320-faceplate).
//
// Shaft (datasheet outline "SS-10-23NP-LE", confirmed against
// js320-faceplate/SS-10-23NP-LE.stp):
//   - phi 3.9 straight knurl, module 0.2 (STEP: tips phi 3.88)
//   - 6.5 mm exposed (0.4 mm collar above the housing, tip 6.9 mm above it)
//   - 0.7 W x 1.0 D slot across the shaft end
//
// The knob is keyed to the slot by a rib across the bottom of the bore, and
// the pointer on the top face is in line with that rib, so the pointer always
// reads the slot direction. The slot is symmetric: the pointer can sit at
// either end of it, so check the indicated position once on assembly.
//
// Retention: crush ribs in the bore bite on the knurl. Torque goes through the
// slot key, so the ribs only need to hold the knob on.
//
// Print top face down on the bed (the default orientation of this file is
// upright; set print_orientation = true for the STL). No supports needed:
// the slot key sits on solid material when printed that way.

print_orientation = true;

/* [Outline] */
od          = 10.0;   // outer diameter (hard limit)
top_t       = 2.0;    // material above the shaft tip
edge_chamfer = 0.5;   // top and bottom outer edge

/* [Shaft interface] */
shaft_len   = 6.5;    // exposed shaft length
bottom_gap  = 0.5;    // knob skirt clearance above the housing collar
bore_d      = 4.10;   // clear bore; crush ribs provide the grip
rib_n       = 6;      // crush ribs
rib_w       = 0.6;
rib_inner_d = 3.65;   // across-rib diameter; interference with phi 3.88 knurl
bore_chamfer = 0.4;   // lead-in at the bore mouth

/* [Slot key] */
key_w       = 0.55;   // slot is 0.7 wide
key_h       = 0.8;    // slot is 1.0 deep
key_len     = 4.2;    // spans the bore

/* [Pointer] */
ptr_w       = 0.8;    // engraved line on the top face
ptr_depth   = 0.5;
ptr_notch   = 1.0;    // V-notch down the skirt at the pointer end

/* [Grip] */
flute_n     = 16;     // shallow flutes around the skirt
flute_d     = 0.9;    // flute cutter diameter
flute_depth = 0.25;

$fn = 96;

bore_depth = shaft_len - bottom_gap;    // shaft tip seats on the bore floor
h          = bore_depth + top_t;

module knob() {
    difference() {
        // body with chamfered edges
        rotate_extrude()
            polygon([
                [0, 0],
                [od/2 - edge_chamfer, 0],
                [od/2, edge_chamfer],
                [od/2, h - edge_chamfer],
                [od/2 - edge_chamfer, h],
                [0, h]
            ]);

        // bore, with lead-in chamfer
        translate([0, 0, -0.01]) cylinder(d = bore_d, h = bore_depth + 0.01);
        translate([0, 0, -0.01])
            cylinder(d1 = bore_d + 2*bore_chamfer, d2 = bore_d, h = bore_chamfer);

        // pointer: engraved line on the top face along +X (slot axis),
        // from just short of centre to the rim
        translate([0.8, -ptr_w/2, h - ptr_depth])
            cube([od, ptr_w, ptr_depth + 0.01]);

        // pointer: V-notch down the skirt at +X
        translate([od/2, 0, -0.01])
            linear_extrude(h + 0.02)
                polygon([[-ptr_notch, 0], [0.2, ptr_notch], [0.2, -ptr_notch]]);

        // grip flutes, skipping the pointer position
        for (i = [1 : flute_n - 1])
            if (abs(i * 360 / flute_n) > 30 && abs(i * 360 / flute_n - 360) > 30)
                rotate([0, 0, i * 360 / flute_n])
                    translate([od/2 + flute_d/2 - flute_depth, 0, edge_chamfer])
                        cylinder(d = flute_d, h = h - 2*edge_chamfer, $fn = 24);
    }

    // crush ribs
    intersection() {
        cylinder(d = bore_d + 0.02, h = bore_depth);
        for (i = [0 : rib_n - 1])
            rotate([0, 0, i * 360 / rib_n + 360 / rib_n / 2])
                translate([rib_inner_d/2, -rib_w/2, bore_chamfer])
                    cube([bore_d, rib_w, bore_depth - bore_chamfer]);
    }

    // slot key at the bore floor, along X (same axis as the pointer)
    intersection() {
        cylinder(d = bore_d + 0.02, h = bore_depth + 0.01);
        translate([-key_len/2, -key_w/2, bore_depth - key_h])
            cube([key_len, key_w, key_h + 0.01]);
    }
}

if (print_orientation)
    translate([0, 0, h]) rotate([180, 0, 0]) knob();
else
    knob();
