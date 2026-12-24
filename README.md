# Berry Solar Lab

An open, low-cost "self-driving lab" for classrooms and makers. The goal is a converted 3D printer that mixes berry dyes, makes small dye-sensitized solar cells, measures their power, and uses an optimizer to choose what to try next.

**Status: early and untested.** We're starting by making cells by hand. The Ender 3 code runs on a pretend printer and hasn't been tried on a real one.

## Plan

1. Make one working berry solar cell by hand.
2. Compare a few dye recipes and check that the results repeat.
3. Let an optimizer choose recipes while a person does the mixing.
4. Teach a used 3D printer to mix and measure, starting with food coloring.
5. Combine the two.

Steps 1 and 2 are in the [home practice build guide](docs/home-practice-build.md). Steps 4 and 5 have draft code:

- [First checks for a used Ender 3](docs/first-checks.md): find out whether a printer is worth converting
- [Ender 3 code](docs/ender-3-code.md): mix food coloring, and set up the pipette
- [Berry solar cell run](docs/berry-run.md): see a whole batch on the pretend printer

## Safety

The guide uses iodine, potassium iodide, isopropyl alcohol and sharp-edged glass. Read its safety section first. It hasn't been reviewed for use with students.

## License

- Code: [MIT](LICENSE)
- Guides, lessons and designs: [CC BY 4.0](LICENSE-docs.txt)

You can use, change and share this work, including commercially, if you credit Materials Discovery Lab.
