// Pipette mount for an Ender 3 / Pro / V2 X carriage.
// The carriage plate is vertical. The pipette hangs in front of it.
// Print on a Bambu Lab P1S. Nothing here has been printed or fitted.
// No printer, pipette or slide has been bought.
//
//   openscad -D 'part="body"' -o body.stl pipette-mount.scad

include <params.scad>;

part = "body";

plate_t = 5.0;                 // [E]
body_w = 70.0;                 // [E]
body_h = 70.0;                 // [E] matches the 64 mm E plate, with a margin
spine_t = 6.0;                 // [E]
spine_h = slide_face_h;        // [E]
pipette_y = pipette_proud;     // [E] pipette axis in front of the plate

module m3_along_y(h = 20) {
    rotate([90, 0, 0])
        cylinder(d = m3_clear, h = h, center = true);
}

module carriage_holes() {
    // Map E-plate XY onto the vertical plate: X stays X, plate Y becomes Z.
    for (p = e_m3_holes)
        translate([p[0], 0, p[1]])
            m3_along_y(plate_t + 4);
    for (p = e_d5_holes)
        translate([p[0], 0, p[1]])
            rotate([90, 0, 0])
                cylinder(d = 5.2, h = plate_t + 4, center = true);  // [E]
}

module back_plate() {
    difference() {
        translate([0, 0, 0])
            cube([body_w, plate_t, body_h], center = true);
        carriage_holes();
    }
}

module slide_spine() {
    // Slotted vertical face. A real slide hole pattern is unknown.
    x0 = body_w / 2 - spine_t / 2;
    difference() {
        translate([x0, plate_t / 2 + 8, spine_h / 2 - body_h / 2])
            cube([spine_t, 16, spine_h], center = true);
        for (iz = [0 : 6]) {
            z = -body_h / 2 + 18 + iz * slide_slot_pitch;
            if (z < spine_h - body_h / 2 - 12)
                translate([x0, plate_t / 2 + 8, z])
                    rotate([0, 90, 0])
                        hull() {
                            cylinder(d = m3_clear, h = spine_t + 2, center = true);
                            translate([0, 0, slide_slot_len])
                                cylinder(d = m3_clear, h = spine_t + 2, center = true);
                        }
        }
    }
}

module cradle(zc, h, extra) {
    id = pipette_barrel_d + extra;
    od = id + 8;
    difference() {
        union() {
            translate([0, pipette_y, zc])
                cylinder(d = od, h = h, center = true);
            translate([0, pipette_y / 2, zc])
                cube([od, pipette_y, h], center = true);
        }
        translate([0, pipette_y, zc])
            cylinder(d = id, h = h + 2, center = true);
        translate([0, pipette_y + od / 2, zc])
            cube([id - 1, od, h + 2], center = true);
        for (x = [-od / 2 + 2.2, od / 2 - 2.2])
            translate([x, pipette_y + 1, zc])
                rotate([90, 0, 0])
                    cylinder(d = m3_clear, h = 16, center = true);
    }
}

module body() {
    back_plate();
    slide_spine();
    cradle(8, pipette_clamp_h, 0.6);     // [E] upper clamp
    cradle(-22, 10, 1.2);                // [E] lower guide
}

module clamp_cap() {
    id = pipette_barrel_d + 0.6;
    od = id + 8;
    difference() {
        cylinder(d = od, h = pipette_clamp_h, center = true);
        cylinder(d = id, h = pipette_clamp_h + 2, center = true);
        translate([0, -od / 2, 0])
            cube([od + 2, od, pipette_clamp_h + 2], center = true);
        for (x = [-od / 2 + 2.2, od / 2 - 2.2])
            translate([x, 1, 0])
                rotate([90, 0, 0])
                    cylinder(d = m3_clear, h = 16, center = true);
    }
}

module plunger_arm() {
    arm_l = pipette_proud + 10;
    difference() {
        union() {
            cube([36, 12, 6]);
            translate([12, 12, 0])
                cube([12, arm_l, 6]);
            translate([18, 12 + arm_l, 0])
                cylinder(d = plunger_button_d + 6, h = 6);
        }
        translate([8, 6, -1])
            cylinder(d = m3_clear, h = 8);
        translate([28, 6, -1])
            cylinder(d = m3_clear, h = 8);
        translate([18, 12 + arm_l, 3.2])
            cylinder(d = plunger_button_d, h = 4);
    }
}

module slide_blank() {
    difference() {
        cube([slide_face_w, 40, 4], center = true);
        for (x = [-15, 15], y = [-12, 12])
            translate([x, y, 0])
                cylinder(d = m3_clear, h = 6, center = true);
    }
}

if (part == "body") body();
else if (part == "clamp_cap") clamp_cap();
else if (part == "plunger_arm") plunger_arm();
else if (part == "slide_blank") slide_blank();
else body();
