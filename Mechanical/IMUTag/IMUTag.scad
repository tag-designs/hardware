$fn = 120; // steps in generating circles

makelid = true;
makebase = true;
// Second lid, for testing a board before its LiPo is fitted: it sits lower,
// and its far end bears on the J401 pads instead of the pouch
// (TAGCASE-PROCESS.md step 6).
lid_no_battery = false;
makeassembly = false;  // base + lid in place, with the tag as simple solids
makechecks = false;    // interference volumes only; should render empty

// Fits BoardDesigns/Tags/imutag-smps (21.5 x 11.5 x 0.4) on the lipo tag base
// (6pin_tagpoints_double_screws). Replaces legacy/IMUTag.scad; what changed
// and why is in README.md. In short:
//   - the old lid's pogo block came down across the BMM350 magnetometer (U2),
//     C4, C505 and C506; these lids press only bare board, on two feet that
//     straddle the pogo pins;
//   - the old far block (underside z 2.8) came down on the edge of the LiPo,
//     which lies flat on the board top over x -15..-6; the battery lid bears
//     on the pouch's top with its flat underside instead, and the no-battery
//     lid's far block on the bare J401 pads;
//   - seat height from the 855 drawing with 1.0 compression, as BitTag.scad.
//
// All dimensions are millimetres. Coordinates are centred on J201 (the pogo
// array), +x toward the pogo end: case x = kicad_x - 159, case y = 107.25 -
// kicad_y. z = 0 is the board underside.
eps = 0.1;

// ---------------------------------------------------------------------------
// Pogo pins and the seat height
// ---------------------------------------------------------------------------

// 855-22-0XX-10-001101 (BoardDesigns/libraries/datasheets/855_10_001101_0.svg).
// Heights above the tag-base PCB top.
pogo_free_height = 4.72 + 1.55;    // plunger tip, uncompressed
pogo_max_stroke = 1.40;
pogo_mid_stroke = 0.70;            // the rated working point
pogo_insulator_top = 0.51 + 3.78;  // insulator floats 0.51 on the pin collars
pogo_insulator_size = [3.0, 6.73];

// 0.3 past mid stroke, 0.4 short of the stop (as the BitTag main base).
pogo_compression = 1.0;
seat_height = pogo_free_height - pogo_compression; // board underside above base PCB

pogo_cutout_len = 3.2;             // proven window
pogo_cutout_width = 7;

// ---------------------------------------------------------------------------
// Board (Mechanical/tools/board_geometry.py, shifted to J201)
// ---------------------------------------------------------------------------

board_x = [-19.0, 2.5];
board_half_width = 5.75;
board_corner_radius = 1.0;
board_thickness = 0.4;
board_top_z = board_thickness;
board_sweep_height = 5.0;          // vertical clearance swept by the board
board_edge_clearance = 0.0015 * 25.4; // routing tolerance per edge

// J301-J304, 1.1 mm harness holes.
near_hole_x = 1.0;
far_hole_x = -17.5;
corner_hole_y = 4.25;
corner_hole_radius = 0.55;

// F.Cu courtyards [min, max, body height above the board top from the KiCad
// models, rounded up].
top_parts = [
    [[-5.67, -0.95], [-4.97, 0.45], 0.31],   // C1
    [[-11.95, 3.36], [-10.56, 4.06], 0.31],  // C11
    [[-5.67, 0.52], [-4.97, 1.92], 0.31],    // C3
    [[-0.50, -2.16], [1.32, -1.24], 0.50],   // C4 0402
    [[-5.63, -3.17], [-4.93, -1.77], 0.31],  // C503
    [[-11.94, 2.60], [-10.55, 3.30], 0.31],  // C504
    [[-0.74, 2.00], [0.66, 2.70], 0.31],     // C505
    [[-0.50, -1.15], [0.90, -0.45], 0.31],   // C506
    [[-4.20, -0.43], [-2.80, 0.27], 0.31],   // C6
    [[-11.21, -3.83], [-10.29, -2.01], 0.50], // C7 0402
    [[-13.51, -1.89], [-12.59, -0.07], 0.50], // C8 0402
    [[-12.46, -1.29], [-10.14, 2.14], 1.19], // L1 DFE2016, the tallest
    [[-6.33, -1.72], [-4.93, -1.03], 0.22],  // R1
    [[-1.97, -1.95], [-0.57, -1.25], 0.22],  // R2
    [[-1.96, -1.11], [-0.56, -0.41], 0.22],  // R3
    [[-1.04, -0.29], [0.74, 1.49], 0.53],    // U2 BMM350
    [[-4.84, 0.43], [-2.24, 3.03], 0.81],    // U3 BMP581
    [[-13.35, -3.55], [-11.35, -2.05], 0.51], // U4 TPS62840
    [[-8.85, -0.98], [-5.75, 2.67], 0.86],   // U5 LSM6
    [[-4.88, -3.17], [-2.68, -0.67], 0.61]   // U501 RV-3028
];
// B.Cu courtyards [min, max, depth below the board underside].
bottom_parts = [
    [[-2.16, -4.63], [-1.24, -2.81], 0.58],  // C12 0402, over the insulator corner
    [[-8.79, 3.12], [-7.40, 3.82], 0.39],    // C2
    [[-3.65, -4.00], [-2.25, -3.30], 0.39],  // C501
    [[-6.37, -4.78], [-4.98, -4.08], 0.39],  // C502
    [[-9.48, -4.41], [-8.08, -3.41], 0.49],  // Q501
    [[-9.03, -3.25], [-2.77, 3.01], 0.85],   // U302 STM32
    [[-16.50, -4.23], [-10.00, 4.43], 0.86]  // U6 WSON-8 flash
];
bottom_parts_min = [-16.50, -4.78];
bottom_parts_max = [-1.24, 4.43];

// ---------------------------------------------------------------------------
// LiPo (lipo.step on J401, as the KiCad model places it)
// ---------------------------------------------------------------------------

// The pouch lies flat on the board top, over the parts, with its tab on the
// J401 pads at the far end. Its bottom rests on the tallest part under it
// (L1); the model floats it 0.3 lower, through L1.
lipo_min = [-15.0, -5.15];
lipo_max = [-6.0, 5.35];
lipo_thickness = 2.5;
lipo_bottom_z = board_top_z + 1.19;      // on L1
lipo_top_z = lipo_bottom_z + lipo_thickness; // 4.09
lipo_tab_min = [-18.0, -2.7];
lipo_tab_max = [-14.0, 2.9];
lipo_tab_top_z = board_top_z + 1.0;
// It is placed by hand: the checks also move it this far in x and y.
lipo_placement_tolerance = 1.0;
lipo_gap_min = 0.3;                      // lid to pouch, for swell and tilt

// ---------------------------------------------------------------------------
// Posts, inserts and alignment pins (6pin_tagpoints_double_screws)
// ---------------------------------------------------------------------------

post_center = [-5.0, 0];
post_spacing = 20.0;
post_radius = 3.0;
insert_hole_radius = 1.65;         // press fit for 2-56 insert (proven)
screw_hole_radius = 1.3;           // clearance for 2-56 screw (proven)

// The lipo base's (-8.5, +-10) pair, as the old IMUTag case. The (-5, +-6.5)
// pair would fall inside this 11.5-wide board's groove.
alignment_pin_offset = [-8.5, 10];
alignment_pin_radius = 0.75;       // press fit for 1/16" dowel (proven)
dowel_length = 9.525;              // 3/8"; Components/dowel_pin.step
base_pcb_thickness = 1.6;

// ---------------------------------------------------------------------------
// Base
// ---------------------------------------------------------------------------

base_x = [-23.0, 6.5];             // 4 beyond each board end, as the old case
base_half_width = 9.27;
base_extra_height = 1.0;           // base top and post tops above the board underside
base_top_z = base_extra_height;
base_height = seat_height + base_extra_height;
dowel_top_z = dowel_length - base_pcb_thickness - seat_height;

bottom_parts_clearance = 0.2;
under_board_cut_depth = 1.5;       // deepest bottom part 0.86 (U6)

// Harness slots run the full base width and cover the corner holes. The near
// slot stops at x 2.2, leaving a ledge under the pogo end of the board.
harness_slot_width = 2.5;
far_slot_x = [far_hole_x - corner_hole_radius - 0.1,
              far_hole_x - corner_hole_radius - 0.1 + harness_slot_width];
near_slot_x = [near_hole_x - corner_hole_radius - 0.1, 2.2];
near_slot_center = (near_slot_x[0] + near_slot_x[1]) / 2;

// The pocket runs on into both slots, so no free-standing bars are left.
under_pocket_min = bottom_parts_min - [1, 1] * bottom_parts_clearance;
under_pocket_max = [near_slot_center, bottom_parts_max[1] + bottom_parts_clearance];

// ---------------------------------------------------------------------------
// Lids (lid coordinates: z = 0 is the lid underside)
// ---------------------------------------------------------------------------

lid_preview_z = 10;
lid_body_height = 3;
lid_end_height = 4;

// Lid underside when seated. The battery lid's flat underside bears on the
// pouch top. The screws (x -5) lie between the pouch and the pogo-end feet,
// so tightening them loads both. A pouch sitting high or low only tilts the
// lid, by about 1 degree per 0.15, and the feet still reach the board. The
// no-battery lid sits as low as the inserts allow.
lid_battery_z = lipo_top_z;                  // 4.09
lid_nb_z = 2.8;                              // 1.8 above the post tops
insert_proud_allowance = 1.0;
lid_post_clearance_min = 0.5;
function lid_z(nb) = nb ? lid_nb_z : lid_battery_z;

// Pogo-end press. The board top over the pins is full (U2, C4, C505, C506,
// R2, R3), so two narrow feet press bare board on either side of them, 0.25
// clear of every courtyard, the harness holes and the board end. Straddling
// the pins, they hold the board flat with no moment. Above the parts (U3 is
// the tallest here, top z 1.21) the feet join a slab.
lid_foot_minus_x = [-1.99, -1.29];           // U3 / R2,R3 ... U2
lid_foot_minus_y = [[-5.5, -2.2], [-0.16, 5.5]]; // either side of R2/R3
lid_foot_plus_x = [1.57, 2.25];              // C4 ... board end
lid_foot_plus_y = [-3.45, 3.45];             // inside J301/J302
lid_slab_bottom_z = 1.6;
lid_slab_x = [-4.0, 2.25];                   // 2.0 clear of the pouch end
lid_slab_halfwidth = 5.5;

// No-battery lid's far block: with no pouch fitted it bears on the bare J401
// pads, where the pouch tab would be soldered (courtyard x -18.25..-15.75,
// y -2.7..2.9), 0.25 in from the board end. It is 0.2 short, so the pogo end
// seats first and screw tension closes the gap.
lid_far_block_gap = 0.2;
lid_far_block_min = [board_x[0] + 0.25, -2.7];
lid_far_block_max = [-15.75, 2.9];

// Each lid ends at its far bearing area: the battery lid at the pouch's far
// edge, the no-battery lid at its J401 block.
function lid_body_x(nb) = [nb ? lid_far_block_min[0] : lipo_min[0], lid_foot_plus_x[1]];
lid_body_halfwidth = board_half_width;
dowel_relief_radius = 1.1;

// ---------------------------------------------------------------------------
// Engraving
// ---------------------------------------------------------------------------

text_font = "Liberation Sans:style=Bold";
text_grow = 0.05;
text_size_base = 3;
text_size_lid = 2.4;              // IMUTAG is 13.35 wide at 2.6; the crossbar flat is ~13
text_depth_base = 0.8;
text_depth_lid = 0.8;

version_string = "IMUTAG";
base_text_pos = [-15.0, 0, -seat_height];
lid_text_pos = [post_center[0], 0, lid_body_height];
lid_nb_text = "TEST";
lid_nb_text_pos = [(lid_body_x(true)[0] + post_center[0] - post_radius) / 2, 0, lid_body_height];

marker_size_base = 3.5;            // glyph 1.99 x 1.92
marker_size_lid = 5;               // glyph 2.81 x 2.70
base_marker_pos = [(board_x[1] + base_x[1]) / 2, 0, base_top_z];
lid_marker_pos = [-0.6, 0, lid_body_height];

// Extra base support around the post bosses; the secondary boss carries the
// alignment pin.
base_post_secondary_x = -3.5;
base_post_fill_x = -1.75;
base_post_fill_len = 3.5;
base_post_fill_width = 6;

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

module xy_centered_cube(size) {
    translate([0, 0, size[2] / 2]) cube(size, center=true);
}

module box_from(minxy, maxxy, z0, z1) {
    translate([minxy[0], minxy[1], z0])
        cube([maxxy[0] - minxy[0], maxxy[1] - minxy[1], z1 - z0]);
}

module mirrored_y(y) {
    for (side = [-1, 1]) translate([0, side * y, 0]) children();
}

module at_post_center() {
    translate([post_center[0], post_center[1], 0]) children();
}

module rounded_box_2d(minxy, maxxy, r) {
    hull()
        for (x = [minxy[0] + r, maxxy[0] - r], y = [minxy[1] + r, maxxy[1] - r])
            translate([x, y]) circle(r=r);
}

module marker(size, depth) {
    linear_extrude(depth + eps)
        translate([0, -0.229 * size])
            text(text="*", size=size, font=text_font, halign="center", valign="center");
}

module engraved_text(s, size, depth) {
    rotate([0, 0, -90])
        linear_extrude(depth + eps)
            offset(delta=text_grow)
                text(text=s, size=size, font=text_font, halign="center", valign="center");
}

module board_2d() {
    rounded_box_2d([board_x[0], -board_half_width], [board_x[1], board_half_width],
                   board_corner_radius);
}

// ---------------------------------------------------------------------------
// Shared post geometry
// ---------------------------------------------------------------------------

module post_holes(radius, height) {
    at_post_center() mirrored_y(post_spacing / 2) cylinder(r=radius, h=height);
}

module crossbar_with_holes(height, end_height, hole_radius) {
    difference() {
        at_post_center() {
            xy_centered_cube([2 * post_radius, post_spacing, height]);
            mirrored_y(post_spacing / 2) cylinder(r=post_radius, h=end_height);
        }
        translate([0, 0, -eps]) post_holes(hole_radius, end_height + 2 * eps);
    }
}

module reinforced_base_crossbar(height) {
    at_post_center() mirrored_y(post_spacing / 2) {
        cylinder(r=post_radius, h=height);
        translate([base_post_secondary_x, 0, 0]) cylinder(r=post_radius, h=height);
        translate([base_post_fill_x, 0, 0])
            xy_centered_cube([base_post_fill_len, base_post_fill_width, height]);
    }
}

// ---------------------------------------------------------------------------
// Base
// ---------------------------------------------------------------------------

module base_solid() {
    translate([0, 0, -seat_height]) {
        box_from([base_x[0], -base_half_width], [base_x[1], base_half_width], 0, base_height);
        reinforced_base_crossbar(base_height);
    }
}

module board_groove() {
    linear_extrude(board_sweep_height, convexity=10)
        offset(delta=board_edge_clearance) board_2d();
}

module under_board_pocket() {
    box_from(under_pocket_min, under_pocket_max, -under_board_cut_depth, board_sweep_height);
}

module harness_slots() {
    for (sx = [far_slot_x, near_slot_x])
        box_from([sx[0], -base_half_width - eps], [sx[1], base_half_width + eps],
                 -under_board_cut_depth, board_sweep_height);
}

module pogo_pin_cutout() {
    translate([0, 0, -seat_height - eps])
        xy_centered_cube([pogo_cutout_len, pogo_cutout_width, seat_height + 4.0]);
}

module alignment_pin_holes() {
    translate([alignment_pin_offset[0], 0, -seat_height - eps])
        mirrored_y(alignment_pin_offset[1])
            cylinder(r=alignment_pin_radius, h=base_height + 2 * eps);
}

module base_insert_holes() {
    translate([0, 0, -seat_height - eps])
        post_holes(insert_hole_radius, base_height + 2 * eps);
}

module base_engraving() {
    translate(base_text_pos - [0, 0, eps])
        mirror([1, 0, 0]) engraved_text(version_string, text_size_base, text_depth_base);
    translate(base_marker_pos - [0, 0, text_depth_base])
        marker(marker_size_base, text_depth_base);
}

module makeBase() {
    difference() {
        base_solid();
        board_groove();
        under_board_pocket();
        harness_slots();
        pogo_pin_cutout();
        alignment_pin_holes();
        base_insert_holes();
        base_engraving();
    }
}

// ---------------------------------------------------------------------------
// Lid
// ---------------------------------------------------------------------------

module lid_solid(nb) {
    z = lid_z(nb);
    crossbar_with_holes(lid_body_height, lid_end_height, screw_hole_radius);
    bx = lid_body_x(nb);
    box_from([bx[0], -lid_body_halfwidth], [bx[1], lid_body_halfwidth],
             0, lid_body_height);
    // Slab over the pogo end, and the two feet below it.
    box_from([lid_slab_x[0], -lid_slab_halfwidth], [lid_slab_x[1], lid_slab_halfwidth],
             lid_slab_bottom_z - z, lid_body_height);
    for (fy = lid_foot_minus_y)
        box_from([lid_foot_minus_x[0], fy[0]], [lid_foot_minus_x[1], fy[1]],
                 board_top_z - z, lid_body_height);
    box_from([lid_foot_plus_x[0], lid_foot_plus_y[0]], [lid_foot_plus_x[1], lid_foot_plus_y[1]],
             board_top_z - z, lid_body_height);
    // No-battery lid: far block, on the J401 pads.
    if (nb)
        box_from(lid_far_block_min, lid_far_block_max,
                 board_top_z + lid_far_block_gap - z, lid_body_height);
}

module makeLid(nb=lid_no_battery) {
    difference() {
        lid_solid(nb);
        translate([alignment_pin_offset[0], 0, -eps])
            mirrored_y(alignment_pin_offset[1])
                cylinder(r=dowel_relief_radius, h=lid_end_height + 2 * eps);
        translate(lid_text_pos - [0, 0, text_depth_lid])
            engraved_text(version_string, text_size_lid, text_depth_lid);
        if (nb)
            translate(lid_nb_text_pos - [0, 0, text_depth_lid])
                engraved_text(lid_nb_text, text_size_lid, text_depth_lid);
        translate(lid_marker_pos - [0, 0, text_depth_lid])
            marker(marker_size_lid, text_depth_lid);
    }
}

// ---------------------------------------------------------------------------
// Tag, base-side parts and check volumes
// ---------------------------------------------------------------------------

// In the checks the tag is lifted 0.5 um off its ledge and the lid 1 um off
// the tag: seated parts touch face to face, which CGAL reports as a
// zero-volume leftover rather than an empty result.
check_lift = makechecks ? 0.001 : 0;
tag_check_lift = makechecks ? 0.0005 : 0;

module tag_board_bare() {
    linear_extrude(board_thickness)
        difference() {
            board_2d();
            for (hx = [near_hole_x, far_hole_x]) mirrored_y(corner_hole_y)
                translate([hx, 0]) circle(r=corner_hole_radius);
        }
}

// Parts, grown by g in x and y: the feet must clear every courtyard.
module tag_parts(g=0) {
    for (p = top_parts)
        box_from(p[0] - [g, g], p[1] + [g, g], board_top_z, board_top_z + p[2]);
    for (p = bottom_parts)
        box_from(p[0], p[1], -p[2], 0);
}

module tag_board() {
    translate([0, 0, tag_check_lift]) { tag_board_bare(); tag_parts(); }
}

// g grows it in x and y; gz on top, where the battery lid bears.
module lipo(d=[0, 0], g=0, gz=0) {
    translate([d[0], d[1], 0]) {
        box_from(lipo_min - [g, g], lipo_max + [g, g], lipo_bottom_z - g, lipo_top_z + gz);
        box_from(lipo_tab_min - [g, g], lipo_tab_max + [g, g], board_top_z + 0.001, lipo_tab_top_z + g);
    }
}

lipo_shifts = [for (dx = [-1, 0, 1], dy = [-1, 0, 1])
                  [dx * lipo_placement_tolerance, dy * lipo_placement_tolerance]];

module pogo_insulator() {
    translate([0, 0, -seat_height + 0.51])
        xy_centered_cube([pogo_insulator_size[0], pogo_insulator_size[1],
                          pogo_insulator_top - 0.51 + 0.1]);
}

module dowel_tops() {
    translate([alignment_pin_offset[0], 0, base_top_z])
        mirrored_y(alignment_pin_offset[1])
            cylinder(r=0.794, h=dowel_top_z - base_top_z);
}

module insert_allowance() {
    translate([0, 0, base_top_z])
        post_holes(post_radius, insert_proud_allowance + lid_post_clearance_min);
}

module lid_in_place(nb) {
    translate([0, 0, lid_z(nb) + check_lift]) makeLid(nb);
}

// ---------------------------------------------------------------------------
// Output
// ---------------------------------------------------------------------------

if (makechecks) {
    // Each of these must be empty.
    intersection() { makeBase(); tag_board(); }
    for (d = lipo_shifts) intersection() { makeBase(); lipo(d); }
    intersection() { pogo_insulator(); tag_board(); }
    for (nb = [true, false]) {
        intersection() { lid_in_place(nb); translate([0, 0, tag_check_lift]) tag_board_bare(); }
        intersection() { lid_in_place(nb); tag_parts(0.2); }
        intersection() { lid_in_place(nb); makeBase(); }
        intersection() { lid_in_place(nb); insert_allowance(); }
        intersection() { lid_in_place(nb); dowel_tops(); }
    }
    // The battery lid's underside rests on the pouch top; nothing else of the
    // lid comes within lipo_gap_min of the pouch, wherever it is placed.
    for (d = lipo_shifts) intersection() { lid_in_place(false); lipo(d, lipo_gap_min, 0); }
    // Design rules as geometry: anything here is a violation.
    if (pogo_compression < pogo_mid_stroke || pogo_compression > pogo_max_stroke - 0.3)
        cube(1);
    if (lid_nb_z - base_top_z < insert_proud_allowance + lid_post_clearance_min)
        cube(1);
} else if (makeassembly) {
    makeBase();
    lid_in_place(lid_no_battery);
    %tag_board();
    if (!lid_no_battery) %lipo();
} else {
    if (makebase) makeBase();
    if (makelid) translate([0, 0, lid_preview_z]) makeLid();
}
