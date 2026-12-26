# Print note for the lab parts

> **Designs only.** Nothing here has been printed or fitted. No Ender 3, pipette, slide, cups or electrodes have been measured for this project. Do not buy a printer or a slide to try these files.

Print on the Bambu Lab P1S. The Ender 3, if one is bought later, only moves the tools.

The shapes are in [`stl/`](stl). The editable sources are in [`scad/`](scad). Change a number in [`scad/params.scad`](scad/params.scad) and run [`export-stl.sh`](export-stl.sh) if you have OpenSCAD.

## What to print later

| Part | Files | Material |
|---|---|---|
| Pipette mount, with room for a plunger slide | `pipette-mount-body.stl`, `pipette-clamp-cap.stl`, `plunger-arm.stl`, `slide-adapter-blank.stl` | PETG |
| 8-well tray | `eight-well-tray.stl`, `well-clamp.stl`, `light-mask.stl` | PETG; mask in black |
| Well gasket | `well-gasket.stl` | TPU, or cut silicone instead |
| 9-cup block | `nine-cup-block.stl` | PETG |
| Sprung carbon contact | `contact-collar.stl`, `contact-pad-cup.stl`, `contact-sleeve.stl` | PETG |
| Fit coupons | [`coupons/`](coupons) | same as the matching part |

Use a 0.4 mm nozzle and 0.2 mm layers. Every part fits the P1S bed. The gasket seal, the spring force and the well ranking are untested.

The 0.05–0.1 mm gap spacer is a thin film on the glass, as in the home guide. It is not a printed part.

## Measure these before printing the matching part

Print the coupon first. If the coupon does not fit, change `params.scad` and export again.

| Needs a real… | Measure | Why |
|---|---|---|
| Ender 3 carriage | Hole positions on the X plate, with `coupons/carriage-holes.stl` | The mount uses Creality's published E-plate drawing. A used Pro or V2 plate may differ. There is no printer here to check. |
| Pipette | Barrel diameter, lower shaft diameter, plunger button, length and stroke | The clamp, plunger arm and contact collar use estimates. |
| Slide | Width, length, carriage holes and travel | No slide is chosen. The tower only has slots. Drill `slide-adapter-blank.stl` after a slide is measured. |
| Cups | Outside diameter | The 9-cup block assumes 22 mm cups. |
| Electrodes | Glass size and thickness | The tray uses Solaronix's published 20 × 20 × 2 mm tiles. Measure a real tile if you have one. |
| Spring and carbon pad | Outer diameter, free length, travel and stiffness | The contact holder uses estimates and the deck's guessed spring travel. |
| LED panel and spring pins | Size | The tray pocket and pin holes are estimates. |

Do not print the pipette clamp, plunger arm or contact collar until a pipette is in hand. Do not treat the slide blank as a finished slide mount.

## Dimensions that are still estimates

These numbers are marked `[E]` or `[P]` in `params.scad`:

- Pipette barrel 22 mm, lower shaft 10 mm, plunger button 12 mm
- Slide face 50 × 160 mm, slot pitch 20 mm
- Cup diameter 22 mm, cup pitch 34 mm
- Well pitch 28 mm and well opening 12 mm, copied from the placeholder deck file
- LED pocket 112 × 52 mm, spring-pin holes 2.2 mm
- Contact spring 8 mm outer diameter, 16 mm free length, pad 8 mm
- Printed clearances, wall thicknesses and the 28 mm pipette stand-off

Published numbers used as starting points, still worth checking on the real part:

- Solaronix 74101 electrodes: 20 × 20 × 2 mm glass, 6 × 6 mm film
- Creality E plate: 64 × 64 mm, four M3 holes and two 5 mm holes
- P1S bed: 256 × 256 × 256 mm

The example deck positions stay placeholders. After a tray and cup block exist, measure the real machine with `berrylab jog`. Do not copy these design sizes into a deck file as if they had been measured.
