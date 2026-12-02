$fn = 120; // steps in generating circles

makelid = true;
makebase = true;
// Second lid, for testing a board before its coin cell is fitted: the
// pogo-end block reaches down to the board top instead of the cell. A standard
// part of every case (Mechanical/TAGCASE-PROCESS.md, step 6).
lid_no_battery = false;
makeassembly = false;  // base + lid in place, with the tag as simple solids
makechecks = false;    // interference volumes only; should render empty

// Imprinted in base and lid. Bold text at a printable size leaves room for six
// characters between the lid screw bosses, so this names the type only.
version_string = "UIUCv2";        // 12.33 wide at text_size_lid; ~13 fits

// Fits BoardDesigns/Tags/UIUCTagv2: a 16.75 x 9.5 body with a 2.75 x 3.975
// tab at the pogo end, 19.5 x 9.5 overall. Started from Mechanical/UIUCTag;
// the changes and derivations are in README.md. Electrically the board is
// UIUCTag; the layout is re-placed, J201 moved 1.75 toward the far end and now
// lies under J401, and the cell sits over the tab, which is the battery
// support and the battery-end stop (designer, 2026-12-02).
//
// All dimensions are millimeters. XY coordinates are board-centered with +x
// toward the pogo/battery end and +y up the screen; KiCad's y runs down, so
// case y = 108.25 - kicad_y and case x = kicad_x - 148.75. Z=0 is the board
// underside.
eps = 0.1;

// ---------------------------------------------------------------------------
// Board and manufacturing tolerances
// ---------------------------------------------------------------------------

// Outline (Edge.Cuts): body x -9.75..7.0, y +-4.75, corner radius 1; tab
// x 7.0..9.75, y -2.0..1.975, tip corners radius 0.5, radius-1 fillets where
// it meets the body. The tab is drawn +-2.0 (0.0125 is lost in the clearance).
board_nominal_len = 19.5;
board_nominal_width = 9.5;
board_body_end_x = 7.0;
board_tab_halfwidth = 2.0;
board_tab_tip_radius = 0.5;
board_tab_fillet_radius = 1.0;
board_thickness = 0.4;             // (general (thickness 0.4)) in the .kicad_pcb
board_corner_radius = 1.0;
board_sweep_height = 4.0;          // vertical clearance swept by the PCB

board_edge_clearance = 0.0015 * 25.4; // routing/board-fab tolerance per edge
board_len = board_nominal_len + board_edge_clearance * 2;
board_width = board_nominal_width + board_edge_clearance * 2;
board_end_x = board_nominal_len / 2;  // tab tip
board_far_x = -board_nominal_len / 2;
board_top_z = board_thickness;

// Envelope of the B.Cu courtyards (U2, U302, C1-C4, R2), from
// Mechanical/tools/board_geometry.py. The
// under-board pocket is this plus a clearance, so the ledges are as wide as
// the bottom-side parts allow rather than a fixed inset from the board edge.
bottom_parts_min = [-8.47, -3.70];
bottom_parts_max = [3.54, 3.55];
bottom_parts_height = 1.06;        // ADXL362 CC-16-4 (U2) is the tallest
bottom_parts_clearance = 0.2;
under_board_cut_depth = 1.5;


// J301-J304: 1.1 mm harness holes in the board corners.
// They sit 0.06 off the board centreline: J301 -3.44, J302 3.56, J303 -3.42,
// J304 3.56. corner_hole_y is their mean |y|; clearances use the nearest.
corner_hole_x = [-8.32, 5.53];   // J303/J304 avg -8.32, J301/J302 5.53
corner_hole_y = 3.5;
corner_hole_y_min = 3.42;
corner_hole_radius = 0.55;

// ---------------------------------------------------------------------------
// Coin cell (J401)
// ---------------------------------------------------------------------------

// Cell centres as each cell sits when its tabs are soldered to the J401 pads.
// The feet end 5.9 mm (MS621F) and 8.05 mm (MS920SE-FL27E) from the cell
// centre, so the MS920 sits 2 mm further out. Both overhang the tab tip and
// the body's shoulders beside the tab. Radii are the models' outer rims.
// Checked in FreeCAD with the real models by `make assembly`.
ms621_center = [9.05, 0];         // J401 at x 4.05, + 5.0
ms621_radius = 3.68;
ms920_center = [11.08, 0];        // J401 + 7.03
ms920_radius = 5.14;
battery_radius_clearance = 0.4;
battery_cell_bottom_gap = 0.15;    // under-cell tab lifts the cell off the board
// Board top to the top of the MS920SE positive contact, which sets the lid
// height on this board: the MS920 body is 2.70 like the MS621, and its contact
// adds 0.15 (MS920SE-FL27E.STEP). The MS621 stack is 2.7.
battery_stack_height = 2.85;

// Beyond the body end the base keeps a shelf up to battery_stop_height: it
// walls the board tab on three sides, so the tab tip is the positive stop and
// the tab sides locate it in y. The under-cell tab leaves the tab tip flat at
// board-top height, so the shelf is notched lower where the tabs cross it.
battery_stop_height = board_top_z - 0.05;
battery_tab_notch_halfwidth = 1.5; // tabs span y -0.75..1.25 (MS920), +-1 (MS621)
battery_tab_notch_height = board_top_z - 0.15;
battery_top_z = board_top_z + battery_stack_height;

// ---------------------------------------------------------------------------
// Pogo pins, posts, and alignment features
// ---------------------------------------------------------------------------

// 855 series: 6.27 free height, compressed by its 0.0275" (0.70) mid stroke.
pogo_pin_height_at_board = 6.27 - 0.7;
pogo_cutout_len = 3.2;
pogo_cutout_width = 7;
pogo_center = [5.15, 0.0];         // J201

post_center = [pogo_center[0] - 5.0, pogo_center[1]];
post_spacing = 20.0;
post_radius = 3.0;
insert_hole_radius = 1.65;         // press fit for 2-56 insert
screw_hole_radius = 1.3;           // clearance for 2-56 screw

// The (-5, +-6.5) pair is in both 6pin_tagpoints_new_offset and
// 6pin_tagpoints_double_screws, so it fits every base. The (-8.5, +-10) pair
// exists only on the double-screw (lipo) base.
alignment_pin_offset = [-5.0, 6.5];
lipo_alignment_pin_offset = [-8.5, 10];
enable_lipo_alignment_pins = false;
alignment_pin_radius = 0.75;       // press fit for 1/16" dowel

// ---------------------------------------------------------------------------
// Case dimensions
// ---------------------------------------------------------------------------

case_margin_len = 8.0;
// 7.5 rather than 7: the board is 0.5 narrower, and this keeps the base at
// UIUCTag's 17.08 width, so the base marker keeps its clearances.
case_margin_width = 7.5;
base_len = board_len + case_margin_len;
base_width = board_width + case_margin_width;
base_extra_height = 1;             // base top above the board underside
base_height = pogo_pin_height_at_board + base_extra_height;

// Each slot covers its corner holes, set so its -x edge sits just past the
// holes' -x edge: at the far end that keeps the end ledge wide, at the pogo
// end it keeps a support bar between the pocket and the slot.
harness_slot_width = 2.5;
harness_slot_margin = 0.1;
function harness_slot_x(hole_x) =
    hole_x - corner_hole_radius - harness_slot_margin + harness_slot_width / 2;

// The pocket runs on into the pogo-end harness slot, so there is no
// free-standing bar between the pocket and the slot/pogo window (UIUCTag,
// designer 2026-10-14). The pogo-end slot (x 4.88..7.38) also takes out the
// base beside the body's shoulders; the tab beyond it rests on the base.
under_pocket_min = bottom_parts_min - [1, 1] * bottom_parts_clearance;
under_pocket_max = [harness_slot_x(corner_hole_x[1]),
                    bottom_parts_max[1] + bottom_parts_clearance];

// ---------------------------------------------------------------------------
// Lid dimensions
// ---------------------------------------------------------------------------

lid_preview_z = 10;
lid_body_height = 3;
lid_end_height = 4;

// Kept at UIUCTag's 10.08 rather than this board's 9.58, so the no-battery
// lid's TEST label (9.08 long) keeps its margin.
lid_body_width = 10 + 2 * board_edge_clearance;

// The lid floats on its screws: the pogo-end block bears on the cell and sets
// the lid height; the far block bears on the board. The drop is UIUCTag's, so
// the lid and screws sit where they did there (cell top + 1.95).
// On UIUCTag the cell centre was 2.4 beyond the pogo pins and a block centred
// on J201 lay wholly on the cell. Here J201 is under J401's pads and the
// MS621 rim starts at x 5.37, so a block centred on J201 (x 4.15..6.15) would
// land on the cell's edge. It is moved out to x 6.0..8.0, wholly on the top
// of both cells, 0.85..2.85 beyond the pogo centre. The cell carries the load
// through its tabs to J401 (1.1 from J201) and through the board tab to the
// base under it.
lid_pogo_block_drop = 1.95;
lid_pogo_block_len = 2;
lid_pogo_block_center_x = 7.0;
lid_pogo_block_width = lid_body_width - 1;


// Stops short of the board by lid_far_block_gap so the pogo end always seats
// first; screw tension closes the gap. Kept inside the corner holes in y, 0.25
// in from the board end (-9.75), and 0.25 clear of C7 (x -7.82) in x.
lid_far_block_gap = 0.2;
lid_far_block_drop = lid_pogo_block_drop + battery_stack_height - lid_far_block_gap;
lid_far_block_x = [-9.5, -8.07];
lid_far_block_width = 5.2;

// No-battery lid: with no cell to clear it sits lower, so both end blocks are
// short. The pogo-end block lands on the board top directly above J201; the
// far block is shorter by lid_far_block_gap so the pogo end still seats
// first. The drop is 2.6, not the standard lid's 2.1: at 2.1 the lid underside
// cleared U3 (BMP585, 1.96 tall) by 0.055 and the dowel tops by 0.095; 2.6
// gives ~0.55 to both (make assembly). The screws run 2.3 further into the
// (through) inserts. The pogo-end block is narrowed to stay
// 0.25 clear of the J301/J302 harness holes, which it would otherwise cover.
// (UIUCTag's numbers; this board's tallest top part is still U3.)
lid_nb_pogo_block_drop = 2.6;
lid_nb_far_block_drop = lid_nb_pogo_block_drop - lid_far_block_gap;
lid_nb_assembled_z = board_top_z + lid_nb_pogo_block_drop;
lid_nb_pogo_block_width = 2 * (corner_hole_y_min - corner_hole_radius - 0.25);

lid_pogo_end_x = lid_pogo_block_center_x + lid_pogo_block_len / 2;
lid_body_x = [lid_far_block_x[0], lid_pogo_end_x];
lid_assembled_z = battery_top_z + lid_pogo_block_drop;

// ---------------------------------------------------------------------------
// Engraving
// ---------------------------------------------------------------------------

// Bold, larger and deeper than the earlier cases, whose text printed too thin.
text_font = "Liberation Sans:style=Bold";
text_grow = 0.05;                  // per-side stroke growth
text_size_base = 3;
text_size_lid = 2.6;
text_depth_base = 0.8;
text_depth_lid = 0.8;

base_text_pos = [-4.5, 0, -pogo_pin_height_at_board];
// The "*" pogo-end markers. The asterisk sits high in its em box (at size s
// it spans y -0.04s..+0.50s with valign="center"), so marker() recentres it on
// its real extent. Beyond the board end the battery relief reaches y 5.54, so
// the base marker is centred in the strip between that arc and the base edge
// (y 8.54), 0.54 clear of each and 1.1 from the end; the earlier size-3 marker
// ran to within 0.02 of the edge. The lid marker sits 0.9 in from the lid's
// pogo end and ~1 clear of the lid text. Positions are formulas so the
// rule carries to other boards.
marker_size_base = 3.5;            // glyph 1.99 x 1.92
marker_size_lid = 5;               // glyph 2.81 x 2.70
base_marker_pos = [base_len / 2 - 2.04,
                   (ms920_radius + battery_radius_clearance + base_width / 2) / 2,
                   base_extra_height];
lid_marker_pos = [lid_pogo_end_x - 2.3, 0, lid_body_height];
lid_text_pos = [post_center[0], 0, lid_body_height];

// The no-battery lid keeps the version text and adds this label on the lid
// body, centred between the far block and the crossbar. A suffix on the
// version text does not fit: six bold characters already fill the crossbar.
lid_nb_text = "TEST";              // 9.08 x 2.66 at text_size_lid; lid body is 10.08 wide
lid_nb_text_pos = [(lid_far_block_x[0] + post_center[0] - post_radius) / 2, 0, lid_body_height];

// Extra base support added around the post bosses.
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
    for (side = [-1, 1]) {
        translate([0, side * y, 0]) children();
    }
}

module at_post_center() {
    translate([post_center[0], post_center[1], 0]) children();
}

module rounded_rect_2d(size, radius) {
    hull() {
        for (x = [-1, 1], y = [-1, 1]) {
            translate([
                x * (size[0] / 2 - radius),
                y * (size[1] / 2 - radius)
            ])
                circle(r=radius);
        }
    }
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
                text(text=s, size=size, font=text_font,
                     halign="center", valign="center");
}

// ---------------------------------------------------------------------------
// Board volume
// ---------------------------------------------------------------------------

// The board outline, grown by `grow` per edge. The tab-root fillets are
// filled square: the groove keeps a sharp inside corner there, which clears
// the board's radius-1 fillet.
module board_outline_2d(grow=0, sharp_fillets=false) {
    offset(delta=grow) {
        translate([(board_far_x + board_body_end_x) / 2, 0])
            rounded_rect_2d([board_body_end_x - board_far_x, board_nominal_width],
                            board_corner_radius);
        // Tab, overlapping the body so the union is closed.
        translate([(board_body_end_x - 1 + board_end_x) / 2, 0])
            rounded_rect_2d([board_end_x - board_body_end_x + 1, 2 * board_tab_halfwidth],
                            board_tab_tip_radius);
        // Fillets where the tab meets the body.
        r = board_tab_fillet_radius;
        for (side = [-1, 1])
            difference() {
                translate([board_body_end_x - eps, side > 0 ? board_tab_halfwidth - eps
                                                            : -board_tab_halfwidth - r])
                    square([r + eps, r + eps]);
                if (!sharp_fillets)
                    translate([board_body_end_x + r, side * (board_tab_halfwidth + r)])
                        circle(r=r);
            }
    }
}

module board_clearance_volume() {
    linear_extrude(height=board_sweep_height, convexity=10)
        board_outline_2d(board_edge_clearance, sharp_fillets=true);
}

// ---------------------------------------------------------------------------
// Shared post geometry
// ---------------------------------------------------------------------------

module crossbar_solid(height, end_height) {
    at_post_center() {
        xy_centered_cube([2 * post_radius, post_spacing, height]);
        mirrored_y(post_spacing / 2)
            cylinder(r=post_radius, h=end_height);
    }
}

module crossbar_with_holes(height, end_height, hole_radius) {
    difference() {
        crossbar_solid(height, end_height);
        post_holes(hole_radius, end_height);
    }
}

module reinforced_base_crossbar(height) {
    at_post_center() {
        mirrored_y(post_spacing / 2) {
            cylinder(r=post_radius, h=height);
            translate([base_post_secondary_x, 0, 0])
                cylinder(r=post_radius, h=height);
            translate([base_post_fill_x, 0, 0])
                xy_centered_cube([base_post_fill_len, base_post_fill_width, height]);
        }
    }
}

module post_holes(radius, height) {
    at_post_center()
        mirrored_y(post_spacing / 2)
            cylinder(r=radius, h=height);
}

// ---------------------------------------------------------------------------
// Base
// ---------------------------------------------------------------------------

module base_solid() {
    translate([0, 0, -pogo_pin_height_at_board]) {
        xy_centered_cube([base_len, base_width, base_height]);
        reinforced_base_crossbar(base_height);
    }
}

module under_board_pocket() {
    box_from(under_pocket_min, under_pocket_max,
             -under_board_cut_depth, board_sweep_height);
}

module harness_slots() {
    for (hx = corner_hole_x)
        translate([harness_slot_x(hx), 0, -under_board_cut_depth])
            xy_centered_cube([harness_slot_width, base_width + eps,
                              board_sweep_height + under_board_cut_depth]);
}

module pogo_pin_cutout() {
    translate([pogo_center[0], pogo_center[1], -pogo_pin_height_at_board - eps])
        xy_centered_cube([pogo_cutout_len, pogo_cutout_width, pogo_pin_height_at_board + 4.0]);
}

module alignment_pin_pair(offset) {
    translate([
        pogo_center[0] + offset[0],
        pogo_center[1],
        -pogo_pin_height_at_board - eps
    ])
        mirrored_y(offset[1])
            cylinder(r=alignment_pin_radius, h=base_height + 2 * eps);
}

module alignment_pin_holes() {
    alignment_pin_pair(alignment_pin_offset);
    if (enable_lipo_alignment_pins)
        alignment_pin_pair(lipo_alignment_pin_offset);
}

module base_insert_holes() {
    translate([0, 0, -pogo_pin_height_at_board - eps])
        post_holes(insert_hole_radius, base_height + 2 * eps);
}

// Hull over both cells, beyond the body end only: over the body the
// clearance volume already opens the space, and both cells are narrower than
// the body there. Beside the tab the cells overhang base that would otherwise
// stand at base_extra_height, so the relief starts at the body end, not the
// tab tip.
module battery_relief() {
    intersection() {
        translate([0, 0, battery_stop_height])
            linear_extrude(board_sweep_height)
                hull() {
                    translate(ms621_center) circle(r=ms621_radius + battery_radius_clearance);
                    translate(ms920_center) circle(r=ms920_radius + battery_radius_clearance);
                }
        translate([board_body_end_x, -base_width, -board_sweep_height])
            cube([base_len, 2 * base_width, 3 * board_sweep_height]);
    }
    translate([board_end_x - eps, -battery_tab_notch_halfwidth, battery_tab_notch_height])
        cube([base_len, 2 * battery_tab_notch_halfwidth, board_sweep_height]);
}

module base_engraving() {
    // Underside, mirrored so it reads from below.
    translate(base_text_pos - [0, 0, eps])
        mirror([1, 0, 0])
            engraved_text(version_string, text_size_base, text_depth_base);

    // Top face at the pogo/battery end.
    translate(base_marker_pos - [0, 0, text_depth_base])
        marker(marker_size_base, text_depth_base);
}

module base_cutouts() {
    under_board_pocket();
    harness_slots();
    pogo_pin_cutout();
    alignment_pin_holes();
    base_insert_holes();
    battery_relief();
    base_engraving();
    board_clearance_volume();
}

module makeBase() {
    difference() {
        base_solid();
        base_cutouts();
    }
}

// ---------------------------------------------------------------------------
// Lid (lid coordinates: z=0 is the lid underside)
// ---------------------------------------------------------------------------

module lid_solid(nb) {
    crossbar_with_holes(lid_body_height, lid_end_height, screw_hole_radius);

    // Bears on the board at the end away from the battery.
    box_from([lid_far_block_x[0], -lid_far_block_width / 2],
             [lid_far_block_x[1],  lid_far_block_width / 2],
             -(nb ? lid_nb_far_block_drop : lid_far_block_drop), lid_body_height);

    // Bears on the cell beyond the pogo pins -- or, on the no-battery lid, on
    // the board itself, directly over J201.
    drop = nb ? lid_nb_pogo_block_drop : lid_pogo_block_drop;
    width = nb ? lid_nb_pogo_block_width : lid_pogo_block_width;
    block_x = nb ? pogo_center[0] : lid_pogo_block_center_x;
    translate([block_x, 0, -drop])
        xy_centered_cube([lid_pogo_block_len, width, drop + lid_body_height]);

    box_from([lid_body_x[0], -lid_body_width / 2],
             [lid_body_x[1],  lid_body_width / 2],
             0, lid_body_height);
}

module lid_engraving(nb) {
    translate(lid_text_pos - [0, 0, text_depth_lid])
        engraved_text(version_string, text_size_lid, text_depth_lid);

    if (nb)
        translate(lid_nb_text_pos - [0, 0, text_depth_lid])
            engraved_text(lid_nb_text, text_size_lid, text_depth_lid);

    translate(lid_marker_pos - [0, 0, text_depth_lid])
        marker(marker_size_lid, text_depth_lid);
}

module makeLid(nb=lid_no_battery) {
    difference() {
        lid_solid(nb);
        lid_engraving(nb);
    }
}

// ---------------------------------------------------------------------------
// Tag, for assembly preview and interference checks
// ---------------------------------------------------------------------------

// F.Cu courtyards (case coordinates) and body heights above the board top.
top_parts = [
    // [min, max, height]
    [[-1.47, -0.42], [2.23, 3.38], 1.96],  // U3 BMP585
    [[-0.28, -3.71], [2.52, -0.51], 0.44], // U1 flash
    [[-3.04, -3.69], [-0.54, -1.49], 0.60], // U501 RV-3028
    [[-5.91, -1.26], [-4.45, 1.70], 0.80], // C6 0603
    [[-6.99, -1.23], [-6.06, 0.58], 0.50], // C404 0402
    [[2.61, -3.72], [3.55, -1.86], 0.50],  // D401
    [[-7.82, -1.26], [-7.12, 0.14], 0.30], // C7
    [[-3.78, 2.17], [-2.78, 3.58], 0.50],  // Q501 SOT-883
    [[-3.82, -3.46], [-0.49, 2.35], 0.30]  // R1, C5, C501, C502, C503, C504
];

module tag_board() {
    linear_extrude(board_thickness)
        difference() {
            board_outline_2d();
            for (hx = corner_hole_x) mirrored_y(corner_hole_y)
                translate([hx, 0]) circle(r=corner_hole_radius);
        }
    box_from(bottom_parts_min, bottom_parts_max, -bottom_parts_height, 0);
    for (p = top_parts)
        box_from(p[0], p[1], board_top_z, board_top_z + p[2]);
}

module tag_battery(center, radius) {
    translate([center[0], center[1], board_top_z + battery_cell_bottom_gap])
        cylinder(r=radius, h=battery_stack_height - battery_cell_bottom_gap);
    // Under-cell tab, flat at board-top height, out past the board edge.
    translate([0, -1.25, board_top_z])
        cube([center[0], 2.5, battery_cell_bottom_gap]);
}

module tag() {
    tag_board();
    tag_battery(ms621_center, ms621_radius);
    tag_battery(ms920_center, ms920_radius);
}

// The standard lid sits on the cell; the no-battery one, a cell stack lower,
// with its pogo-end block on the board top.
module lid_in_place(nb=lid_no_battery) {
    translate([0, 0, nb ? lid_nb_assembled_z : lid_assembled_z]) makeLid(nb);
}

// ---------------------------------------------------------------------------
// Output
// ---------------------------------------------------------------------------

if (makechecks) {
    // Each of these must be empty.
    intersection() { makeBase(); tag(); }
    intersection() { lid_in_place(false); tag_board(); }
    intersection() { lid_in_place(false); makeBase(); }
    intersection() { lid_in_place(true); tag_board(); }
    intersection() { lid_in_place(true); makeBase(); }
} else if (makeassembly) {
    makeBase();
    lid_in_place();
    %tag();
} else {
    if (makebase) makeBase();
    if (makelid) translate([0, 0, lid_preview_z]) makeLid();
}
