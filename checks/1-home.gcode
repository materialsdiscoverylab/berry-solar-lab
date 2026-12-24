; CHECK 1: HOMING
; For an Ender 3, Ender 3 Pro or Ender 3 V2 that still has its original parts.
; Read docs/first-checks.md first. This file never heats anything.
; Not yet run on a real printer.
M104 S0 ; nozzle heater off
M140 S0 ; bed heater off
G21 ; millimeters
G90 ; positions measured from home

G28 X ; head goes left until it clicks its switch
M400
G4 S3
G28 Y ; bed goes to the back until it clicks its switch
M400
G4 S3
G28 Z ; head goes down until it clicks its switch
M400
G4 S3

G1 Z10 F300 ; raise the head 10 mm
M400
M84 ; motors off
