// Shared dimensions for the berry-lab printed parts.
// Units: millimetres.
//
// Status tags used in comments:
//   [D] from a published drawing or product page
//   [E] estimate; measure the real part before relying on this number
//   [P] placeholder copied from config/berry-deck.example.toml; not a measurement
//
// Nothing here has been printed, fitted, or checked on a printer or pipette.

$fn = 48;

// --- Bambu Lab P1S ---
p1s_bed = 256;                 // [D] P1S build volume 256 x 256 x 256 mm

// --- Creality E plate, Ender 3 repo drawing "E plate" ---
// Source: Creality3DPrinting/Ender-3, Ender-3 Mechanical/PDF/E plate.pdf
// and E plate.step. Plate is 64 x 64 mm, 2.5 mm thick.
// Hole XY below uses the STEP origin: plate centre, +X right, +Y up
// when looking at the front of the carriage.
// A real Ender 3 / Pro / V2 plate still has to be checked with the coupon.
e_plate_size = 64;             // [D]
e_plate_thick = 2.5;           // [D]
e_m3_holes = [                 // [D] four M3 holes on the E plate
    [-19.0, -1.25],
    [-1.5,  17.65],
    [ 9.5,   7.55],
    [23.5,   7.55]
];
e_d5_holes = [                 // [D] two Ø5 holes, 40 mm apart
    [-20.0, 20.1],
    [ 20.0, 20.1]
];
m3_clear = 3.4;                // [E] printed M3 clearance; printers vary
m3_head = 6.2;                 // [E] pan-head clearance

// --- Pipette, not chosen and not measured ---
// A 10-100 uL hand pipette is the planned tool. Barrel, plunger button,
// length and stroke are unpublished for the cheap models named in the
// concept brief. Do not print the clamp or plunger arm until a pipette
// is in hand and these numbers are replaced.
pipette_barrel_d = 22.0;       // [E] typical handle is nearer 14-25 mm
pipette_clamp_h = 16.0;        // [E]
pipette_lower_d = 10.0;        // [E] shaft the contact collar grips
pipette_tip_cone_d = 7.0;      // [E]
plunger_button_d = 12.0;       // [E]
pipette_proud = 28.0;          // [E] pipette axis in front of the carriage plate

// --- Slide, not chosen ---
// The published liquid-handler files have not been read. No slide is bought.
// The tower only leaves a slotted face. A dedicated slide plate waits.
slide_face_w = 50.0;           // [E] room for a ~45-50 mm wide slide
slide_face_h = 160.0;          // [E] room for ~50 mm travel plus a motor
slide_slot_pitch = 20.0;       // [E] M3 slot grid
slide_slot_len = 12.0;         // [E]

// --- Solaronix 74101 titania electrodes ---
electrode_xy = 20.0;           // [D] 20 x 20 mm glass
electrode_h = 2.0;             // [D] listed as H: 2 mm; measure a real tile
film_xy = 6.0;                 // [D] 6 x 6 mm active area
electrode_clear = 0.4;         // [E] pocket clearance for FDM
electrode_pitch = 28.0;        // [P] berry-deck.example.toml
well_id = 12.0;                // [P] gasket well inside diameter
tip_offset = 4.5;              // [P] tip beside the film

// --- Tray stack ---
tray_wall = 8.0;               // [E]
tray_base_h = 8.0;             // [E]
tray_floor_h = 3.0;            // [E] solid floor under each tile, with a light window
led_pocket_x = 112.0;          // [E] LED panel size is not chosen
led_pocket_y = 52.0;           // [E]
led_pocket_h = 3.2;            // [E]
glass_pocket_h = 2.3;          // [E] electrode_h + clearance
gasket_h = 1.6;                // [E] TPU or silicone; seal untested
mask_h = 0.8;                  // [E] opaque mask
clamp_h = 3.0;                 // [E]
pin_hole_d = 2.2;              // [E] spring-pin hole; pin size not chosen
pin_from_center = 8.8;         // [E] on the glass, outside the well opening

// --- Cups, not chosen ---
cup_od = 22.0;                 // [E] measure the cups you actually have
cup_clear = 0.6;               // [E]
cup_pitch = 34.0;              // [E]
cup_pocket_h = 26.0;           // [E]
cup_block_wall = 4.0;          // [E]

// --- Contact spring and pad, not chosen ---
spring_od = 8.0;               // [E]
spring_id = 5.2;               // [E]
spring_free = 16.0;            // [E]
spring_travel = 4.0;           // [P] deck guess, not a measured spring
pad_d = 8.0;                   // [E] covers 6 mm film, fits in 12 mm well
pad_h = 2.0;                   // [E]
collar_h = 12.0;               // [E]
wire_slot_w = 2.0;             // [E]

function tray_cols() = 4;
function tray_rows() = 2;
function tray_span_x() = (tray_cols() - 1) * electrode_pitch + electrode_xy + electrode_clear + 2 * tray_wall;
function tray_span_y() = (tray_rows() - 1) * electrode_pitch + electrode_xy + electrode_clear + 2 * tray_wall;
