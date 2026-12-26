// Block for nine cups. Cup diameter is an estimate.
// Print on a Bambu Lab P1S. Nothing here has been printed or fitted.
//
//   openscad -o nine-cup-block.stl nine-cup-block.scad

include <params.scad>;

names = [
    ["raspberry", "beet", "acid"],
    ["water", "rinse", "waste"],
    ["alcohol", "electrolyte", "contact_rinse"]
];

pocket_d = cup_od + cup_clear;
block_x = 3 * cup_pitch + 2 * cup_block_wall;
block_y = 3 * cup_pitch + 2 * cup_block_wall;
block_z = cup_pocket_h + 4;

module cup_centers() {
    for (r = [0 : 2], c = [0 : 2])
        translate([
            (c - 1) * cup_pitch,
            (1 - r) * cup_pitch,
            0
        ])
            children();
}

difference() {
    union() {
        translate([0, 0, block_z / 2])
            cube([block_x, block_y, block_z], center = true);
        for (x = [-block_x / 2 + 6, block_x / 2 - 6],
             y = [-block_y / 2 + 6, block_y / 2 - 6])
            translate([x, y, -2])
                cylinder(d = 8, h = 4);
    }
    cup_centers()
        translate([0, 0, block_z - cup_pocket_h / 2 + 0.1])
            cylinder(d = pocket_d, h = cup_pocket_h + 0.2, center = true);
    // finger scoops so a cup can be lifted out
    cup_centers()
        translate([0, pocket_d / 2, block_z - 4])
            cube([10, 8, 10], center = true);
}

// Raised name marks. These are labels, not measured positions.
for (r = [0 : 2], c = [0 : 2])
    translate([
        (c - 1) * cup_pitch,
        (1 - r) * cup_pitch - cup_pitch / 2 + 3,
        block_z
    ])
        linear_extrude(0.6)
            text(names[r][c], size = 3.2, halign = "center", valign = "center");
