; CHECK 2: MOVEMENT RANGE AND DIRECTION
; For an Ender 3, Ender 3 Pro or Ender 3 V2 that still has its original parts.
; Read docs/first-checks.md first. This file never heats anything.
; Not yet run on a real printer.
M104 S0 ; nozzle heater off
M140 S0 ; bed heater off
G21 ; millimeters
G90 ; positions measured from home

G28 ; home everything
G1 Z20 F300 ; raise the head to 20 mm
G1 X10 Y10 F1800
M400
G4 S10 ; mark the head's position

G1 X110 F1200 ; head moves 100 mm to the right
M400
G4 S15 ; measure it
G1 X210 F1200 ; head moves 100 mm more, near the right end
M400
G4 S3
G1 X10 F2400 ; all the way back in one move
M400
G4 S10 ; mark the bed's position

G1 Y110 F1200 ; bed moves 100 mm toward the front
M400
G4 S15 ; measure it
G1 Y210 F1200 ; bed moves 100 mm more
M400
G4 S3
G1 Y10 F2400 ; all the way back in one move
M400
G4 S10 ; mark the head's height

G1 Z120 F300 ; head rises 100 mm
M400
G4 S15 ; measure it
G1 Z20 F300 ; back down
M400

G28 X Y ; home again: it should click in the same places as before
M400
M84 ; motors off
