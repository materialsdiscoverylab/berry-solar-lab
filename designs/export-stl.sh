#!/bin/sh
# Rebuild the STL files from the OpenSCAD sources.
# Needs OpenSCAD. The STLs in this folder were generated this way.
set -eu
cd "$(dirname "$0")"
mkdir -p stl coupons
export_one() {
    src="$1"
    part="$2"
    out="$3"
    echo "export $out"
    openscad -o "$out" --export-format binstl -D "part=\"$part\"" "$src"
}

export_one scad/pipette-mount.scad body stl/pipette-mount-body.stl
export_one scad/pipette-mount.scad clamp_cap stl/pipette-clamp-cap.stl
export_one scad/pipette-mount.scad plunger_arm stl/plunger-arm.stl
export_one scad/pipette-mount.scad slide_blank stl/slide-adapter-blank.stl
export_one scad/eight-well-tray.scad base stl/eight-well-tray.stl
export_one scad/eight-well-tray.scad gasket stl/well-gasket.stl
export_one scad/eight-well-tray.scad mask stl/light-mask.stl
export_one scad/eight-well-tray.scad clamp stl/well-clamp.stl
openscad -o stl/nine-cup-block.stl --export-format binstl scad/nine-cup-block.scad
export_one scad/contact-holder.scad collar stl/contact-collar.stl
export_one scad/contact-holder.scad cup stl/contact-pad-cup.stl
export_one scad/contact-holder.scad sleeve stl/contact-sleeve.stl
export_one scad/fit-coupons.scad carriage coupons/carriage-holes.stl
export_one scad/fit-coupons.scad pipette coupons/pipette-barrel.stl
export_one scad/fit-coupons.scad cup coupons/cup-pockets.stl
export_one scad/fit-coupons.scad electrode coupons/electrode-pocket.stl
export_one scad/fit-coupons.scad shaft coupons/pipette-shaft.stl
echo "done"
