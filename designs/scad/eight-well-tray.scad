// Eight-well electrode tray. Two rows of four.
// Print on a Bambu Lab P1S. Nothing here has been printed or fitted.
//
//   openscad -D 'part="base"' -o tray-base.stl eight-well-tray.scad

include <params.scad>;

part = "base";

base_x = tray_span_x();
base_y = tray_span_y();
hole_inset = 6.0;

module well_centers() {
    x0 = -1.5 * electrode_pitch;
    y0 = 0.5 * electrode_pitch;
    for (r = [0 : tray_rows() - 1], c = [0 : tray_cols() - 1])
        translate([x0 + c * electrode_pitch, y0 - r * electrode_pitch, 0])
            children();
}

module corner_holes(h) {
    for (x = [-base_x / 2 + hole_inset, base_x / 2 - hole_inset],
         y = [-base_y / 2 + hole_inset, base_y / 2 - hole_inset])
        translate([x, y, 0])
            cylinder(d = m3_clear, h = h, center = true);
}

module tray_base() {
    pocket = electrode_xy + electrode_clear;
    difference() {
        union() {
            cube([base_x, base_y, tray_base_h], center = true);
            for (x = [-base_x / 2 + 8, base_x / 2 - 8],
                 y = [-base_y / 2 + 8, base_y / 2 - 8])
                translate([x, y, -tray_base_h / 2 - 3])
                    cylinder(d = 10, h = 6);
        }
        // LED pocket opens downward and stops above the tile floor.
        translate([0, 0, -tray_base_h / 2 + led_pocket_h / 2 - 0.05])
            cube([led_pocket_x, led_pocket_y, led_pocket_h + 0.1], center = true);
        well_centers() {
            // light window through the remaining floor only
            translate([0, 0, tray_base_h / 2 - glass_pocket_h - tray_floor_h / 2])
                cylinder(d = 8, h = tray_floor_h + 0.4, center = true);  // [E]
            translate([0, 0, tray_base_h / 2 - glass_pocket_h / 2 + 0.05])
                cube([pocket, pocket, glass_pocket_h + 0.1], center = true);
        }
        corner_holes(tray_base_h + 8);
    }
}

module gasket() {
    gx = base_x - 4;
    gy = base_y - 4;
    difference() {
        cube([gx, gy, gasket_h], center = true);
        well_centers()
            cylinder(d = well_id, h = gasket_h + 2, center = true);
        corner_holes(gasket_h + 2);
    }
}

module mask() {
    difference() {
        cube([base_x - 4, base_y - 4, mask_h], center = true);
        well_centers()
            cube([film_xy, film_xy, mask_h + 2], center = true);
        corner_holes(mask_h + 2);
    }
}

module clamp_plate() {
    difference() {
        cube([base_x, base_y, clamp_h], center = true);
        well_centers() {
            cylinder(d = well_id + 0.6, h = clamp_h + 2, center = true);
            translate([pin_from_center, 0, 0])
                cylinder(d = pin_hole_d, h = clamp_h + 2, center = true);
        }
        corner_holes(clamp_h + 2);
        for (x = [-base_x / 2 + hole_inset, base_x / 2 - hole_inset],
             y = [-base_y / 2 + hole_inset, base_y / 2 - hole_inset])
            translate([x, y, clamp_h / 2 - 1.1])
                cylinder(d = m3_head, h = 2.2, center = true);
    }
}

if (part == "base") tray_base();
else if (part == "gasket") gasket();
else if (part == "mask") mask();
else if (part == "clamp") clamp_plate();
else tray_base();
