# Berry Solar Lab

An open, low-cost "self-driving lab" for classrooms and makers. The goal is a converted 3D printer that mixes berry dyes, makes small dye-sensitized solar cells, measures their power, and uses an optimizer to choose what to try next.

**Status: early and untested.** We're starting by making cells by hand. The Ender 3 code runs on a pretend printer and hasn't been tried on a real one. Demo solar-cell scores are invented. No printer or slide has been bought for this project.

The Ender 3, if one is bought later, is only a motion platform. Lab parts would be printed on a Bambu Lab P1S. Don't buy a printer or a slide yet.

Printable designs for the pipette mount, 8-well tray, 9-cup block and sprung carbon contact are in [designs](designs/print-note.md). They have not been printed or fitted. Several sizes are still estimates.

## Plan

1. Make one working berry solar cell by hand.
2. Compare a few dye recipes and check that the results repeat.
3. Let an optimizer choose recipes while a person does the mixing and types the meter readings.
4. Teach a used 3D printer to mix and measure, starting with food coloring.
5. Combine the two. A first printer demo still needs a person to reload the tray, swap the carbon contact, and read the meter.

Automatic meter software can fill the same reading record as the keyboard meter. It has been tried only on a pretend load board. No real meter, Pico, or resistor switch has been built. Automatic tool handling is still later, and is not built.

Before a printer loop can be trusted, an open well must rank dyes in the same order as a clipped cell. That check needs hardware. The protocol is written; the check has not been done.

Steps 1 and 2 are in the [home practice build guide](docs/home-practice-build.md). The ranking protocol is in [open-well ranking](docs/open-well-ranking.md). Step 3 has a hand command. Steps 4 and 5 have draft printer code:

- [Hand optimizer](docs/berry-hand.md): recipes chosen by the optimizer, mixed and measured by a person
- [First checks for a used Ender 3](docs/first-checks.md): find out whether a printer is worth converting, once there is a candidate printer
- [Ender 3 code](docs/ender-3-code.md): mix food coloring, and set up the pipette. The color loop uses six cups. The berry loop uses nine
- [Berry solar cell run](docs/berry-run.md): see a whole batch on the pretend printer
- [Print note](designs/print-note.md): P1S designs for the mount, tray, cup block and contact. Not printed yet
- [Automatic meter software](docs/automatic-meter.md): simulation only; no hardware has been built

## Safety

The guide uses iodine, potassium iodide, isopropyl alcohol and sharp-edged glass. Read its safety section first. It hasn't been reviewed for use with students.

## License

- Code: [MIT](LICENSE)
- Guides, lessons and designs: [CC BY 4.0](LICENSE-docs.txt)

You can use, change and share this work, including commercially, if you credit Materials Discovery Lab.
