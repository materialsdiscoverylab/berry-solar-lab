; CHECK 3: EXTRUDER MOTOR
; For an Ender 3, Ender 3 Pro or Ender 3 V2 that still has its original parts.
; Read docs/first-checks.md first. This file never heats anything.
; Not yet run on a real printer.
M104 S0 ; nozzle heater off
M140 S0 ; bed heater off
G21 ; millimeters
G90 ; positions measured from home
; Take the filament out first. Turn the printer off and on afterward.
M302 P1 ; let the extruder motor turn while cold (not saved)
M92 E100 ; with this setting, 32 mm should be exactly one turn (not saved)
M83 ; extruder distances are relative
G4 S10 ; put a pen mark on the extruder gear or knob

G1 E32 F240 ; one turn
M400
G4 S5
G1 E-32 F240 ; one turn back
M400
G4 S5
G1 E32 F240 ; the same again
M400
G4 S5
G1 E-32 F240
M400
M84 ; motors off
