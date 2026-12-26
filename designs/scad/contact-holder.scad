// Sprung carbon contact holder.
// Fits in place of the disposable tip. One tool at a time.
// Print on a Bambu Lab P1S. Nothing here has been printed or fitted.
// The spring, carbon pad and pipette shaft have not been measured.
//
//   openscad -D 'part="collar"' -o contact-collar.stl contact-holder.scad

include <params.scad>;

part = "collar";

module collar() {
    id = pipette_lower_d + 0.4;    // [E]
    od = id + 6;
    difference() {
        union() {
            cylinder(d = od, h = collar_h);
            translate([0, 0, collar_h - 0.1])
                cylinder(d = spring_od + 5, h = 5);
        }
        translate([0, 0, -1])
            cylinder(d = id, h = collar_h + 1.2);
        // split only the lower collar, not the spring boss
        translate([0, od / 2, collar_h / 2])
            cube([1.2, od, collar_h + 0.2], center = true);
        translate([0, 0, collar_h / 2])
            rotate([0, 90, 0])
                cylinder(d = m3_clear, h = od + 4, center = true);
        // spring seat
        translate([0, 0, collar_h + 1.2])
            cylinder(d = spring_od + 0.4, h = 4);
        translate([(spring_od + 5) / 2, 0, collar_h + 2.5])
            cube([6, wire_slot_w, 5], center = true);
    }
}

module plunger_cup() {
    od = spring_od + 3.2;
    difference() {
        cylinder(d = od, h = 10);
        translate([0, 0, -0.1])
            cylinder(d = spring_od + 0.3, h = 7);
        translate([0, 0, 7.2])
            cylinder(d = pad_d + 0.3, h = 3.2);
        translate([od / 2, 0, 5])
            cube([od, wire_slot_w, 4], center = true);
    }
}

module travel_sleeve() {
    id = spring_od + 3.6;
    od = id + 3;
    h = spring_free + 6;
    difference() {
        cylinder(d = od, h = h);
        translate([0, 0, -1])
            cylinder(d = id, h = h + 2);
        translate([id / 2 + 0.4, 0, h - spring_travel - 1])
            cube([4, 2.2, spring_travel + 2], center = true);
    }
}

if (part == "collar") collar();
else if (part == "cup") plunger_cup();
else if (part == "sleeve") travel_sleeve();
else collar();
