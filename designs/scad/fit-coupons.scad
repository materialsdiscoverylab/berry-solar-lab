// Small fit coupons. Print these before the full parts.
// Nothing here has been printed or fitted.
//
//   openscad -D 'part="carriage"' -o coupon-carriage.stl fit-coupons.scad

include <params.scad>;

part = "carriage";

module carriage_coupon() {
    difference() {
        cube([e_plate_size, e_plate_size, 2.4], center = true);
        for (p = e_m3_holes)
            translate([p[0], p[1], 0])
                cylinder(d = m3_clear, h = 4, center = true);
        for (p = e_d5_holes)
            translate([p[0], p[1], 0])
                cylinder(d = 5.2, h = 4, center = true);
    }
}

module pipette_coupon() {
    // Rings at several estimated barrel sizes. Pick the ring that fits.
    ds = [18, 20, 22, 24, 26];
    for (i = [0 : 4])
        translate([i * 32, 0, 0])
            difference() {
                cylinder(d = ds[i] + 8, h = 6);
                translate([0, 0, -1])
                    cylinder(d = ds[i] + 0.6, h = 8);
            }
}

module cup_coupon() {
    ds = [18, 20, 22, 24, 26];
    for (i = [0 : 4])
        translate([i * 32, 0, 0])
            difference() {
                cylinder(d = ds[i] + 8, h = 8);
                translate([0, 0, -1])
                    cylinder(d = ds[i] + cup_clear, h = 10);
            }
}

module electrode_coupon() {
    pocket = electrode_xy + electrode_clear;
    difference() {
        cube([32, 32, 4], center = true);
        translate([0, 0, 4 / 2 - glass_pocket_h / 2 + 0.05])
            cube([pocket, pocket, glass_pocket_h + 0.1], center = true);
        cylinder(d = 10, h = 6, center = true);
    }
}

module shaft_coupon() {
    ds = [8, 9, 10, 11, 12];
    for (i = [0 : 4])
        translate([i * 22, 0, 0])
            difference() {
                cylinder(d = ds[i] + 6, h = 8);
                translate([0, 0, -1])
                    cylinder(d = ds[i] + 0.4, h = 10);
                translate([0, 0, 4])
                    cube([1.2, ds[i] + 8, 10], center = true);
            }
}

if (part == "carriage") carriage_coupon();
else if (part == "pipette") pipette_coupon();
else if (part == "cup") cup_coupon();
else if (part == "electrode") electrode_coupon();
else if (part == "shaft") shaft_coupon();
else carriage_coupon();
