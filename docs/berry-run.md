# Berry solar cell run

> **Tested only on a pretend printer.** Nothing here has been built. Every position, height, force and time in the example deck file is a placeholder. Demo scores are invented.

The printer mixes berry-dye recipes and stains small white electrodes in open wells. It washes them, adds the home guide's water electrolyte, lowers a carbon contact into each well, and holds it there while the meter is read in both directions. On a real printer that reading is still typed by a person. Automatic meter software can do the same sweep on a pretend load board. The results help choose the next batch.

Don't buy a printer or a slide to try this page. The pretend run works on a laptop. An open well must first rank dyes in the same order as a clipped cell. That check is in [open-well ranking](open-well-ranking.md), and it has not been done.

A first real demo still needs a person to reload the tray, swap the contact, and read the meter. Automatic meter software exists for the pretend printer only. No real meter, Pico, or resistor switch has been built or measured. Automatic tool swap is later, and is not built.

## Try it now (no printer)

[Install the project](ender-3-code.md#try-the-demo-no-printer-needed), then run:

```
python -m berrylab berry-demo
python -m berrylab berry-preview
python -m berrylab berry-demo --meter auto --batches 1
```

- **`berry-demo`** runs four batches. The solar cell results are **invented**, so they say nothing about real dyes. The deck numbers are placeholders. By default a pretend meter fills both sweep directions at once.
- **`berry-demo --meter auto`** uses the automatic meter software. It switches the same six resistors on a pretend load board, forward and reverse. Those readings are also **invented**. See [automatic meter software](automatic-meter.md).
- **`berry-preview`** shows every step of one batch with its time, and saves the printer commands as a `.gcode` file in `results`. You can open that file in a text editor or a G-code viewer. **Don't print it.** It can't wait for the steps a person does, so its first command shuts the printer down. Add `--meter auto` to preview the automatic sweep on the pretend board.

To let the optimizer choose recipes while you mix and measure by hand, use [`berry-hand`](berry-hand.md).

## What one batch looks like

Eight cells take **at least 95 minutes** in the old one-direction simulator estimate. Six take about 80 and four about 65. That includes a guessed 10–14 minutes of your time. A reverse sweep adds person time. That extra time has not been measured. Treat every time on this page as an estimate from the pretend printer, not a measured result.

| Minutes | Printer | You |
|---|---|---|
| 0–3 | Homes and parks | Load electrodes, cups and a tip |
| 3–20 | Mixes 8 recipes in a 96-well plate | |
| 20–52 | Fills each electrode well, soaks it for its own time, empties it and covers it with alcohol | |
| 52–71 | Washes twice, dries, adds electrolyte | |
| 71–73 | Parks | Swap the tip for the carbon contact; turn on the light |
| 73–94 | Rinses the contact, lowers it and holds, cell by cell | Read the meter forward and reverse for each cell. On a real printer this is still typed. |
| 94–95 | Parks | Take off the contact |

The minute marks above are the earlier one-direction estimate. They will change once reverse-sweep time is measured.

**What changes between recipes:** the acid level, the share of beet in the raspberry dye, and the soak time.

**How cells are compared:** the same reference recipe is measured first and last in every batch. Each cell is read on six resistors, 1k, 3.3k, 10k, 47k, 100k and 470k, from low resistance to high, then from high to low. The cell's score is the average of the best power from each direction, divided by the reference average. After the first batch, the best recipe so far is repeated once per batch.

If the two directions differ by more than 5%, the program warns. That 5% is a planned warning, not a measured pass mark.

**Two limits to know about**

- Filling a well takes about 90 seconds, so with 8 wells the shortest possible soak is 12 minutes. With 4 wells it is 6. Those times come from a placeholder slot time.
- Electrolyte goes into every well before the swap. The first cell waits about 7 minutes for its reading and the last about 22. The results file records the wait, and the two reference cells show whether it matters.

## Liquids

These are starting points based on the [home guide](home-practice-build.md). None has been tested in this machine. The first electrolyte is the home guide's water recipe. Glycol is a later comparison.

| Cup | Contents |
|---|---|
| raspberry, beet | Strained juice. Filter it well, because bits clog the tip |
| acid | 25 g food-grade citric acid, with water added to make 100 mL |
| water, rinse | Distilled water |
| alcohol | 91% isopropyl alcohol |
| electrolyte, contact_rinse | The home guide's water iodine electrolyte, made that day |
| waste | Empty, and big enough for about 6 mL per batch |

A batch uses about 0.6 mL of each dye, 3 mL of rinse water, 1.5 mL of alcohol and 0.4 mL of electrolyte. Cups need more than that, so the tip stays covered.

## Safety

- Follow the home guide's safety section. Wear goggles and gloves.
- **Alcohol burns.** Pour out only what the batch needs. Keep flames, sparks and heaters away, and air the room.
- Keep liquids in a spill tray, away from the power supply and electronics.
- Stay with the machine, and keep hands clear unless the program is asking you to do something.
- **Ctrl+C** stops new commands, but the printer finishes its current move. In an emergency, use the power switch.

## What protects the glass

The contact must sit on a soft spring. The printer itself can push hard enough to break glass, and it can't feel that it is touching anything.

- **Depth:** each well has its own measured touch height. The contact goes only `press` millimeters below it, and the last part is slow.
- **Force:** the program multiplies `press` by the spring's stiffness and refuses to run if the result is over your limit. The example is 2 mm × 0.2 N/mm = 0.4 N, with a limit of 0.6 N. Limits above 2 N are always refused. These are cautious guesses, not tested values.
- **While the contact is on:** the plunger can't move, and the contact can only go down over a cell or its rinse cup.

These checks are only as good as your measurements. The machine has no force sensor.

## What to build and measure later

This is later hardware work. It is not the next purchase. First finish the ranking check, and don't buy a printer or slide until a later plan says the first checks or the mount notes are ready.

The slide must press the pipette plunger. Only one tool is fitted at a time: the tip, or the contact.

**Build**, after the ranking check and after a printer is actually in hand:

- A mount that holds the pipette, its slide and, in place of the tip, the contact
- A raised tray with the light underneath, electrodes with the white side up, and a sealed well around each one
- Spring contacts that touch the glass outside the wells
- A carbon contact on a soft spring, with a thin spacer so it never touches the film
- A block for nine small cups, and guides that hold the plate and tray in the same place every time
- A meter with six resistors: 1k, 3.3k, 10k, 47k, 100k and 470k

Design files for the mount, tray, cup block and contact are in the [print note](../designs/print-note.md). They have not been printed. Measure the carriage, pipette, cups and spring before printing the matching part.

**Measure**, and enter in a copy of `config/berry-deck.example.toml` named `config/my-berry-deck.toml`:

| Setting | How |
|---|---|
| Every position and tip height | `berrylab jog` |
| Where the contact is compared with the tip | `berrylab jog --contact` |
| `touch` for each of the 8 wells | `berrylab jog --contact` over a scrap electrode, lowering 0.1 mm at a time until a slip of paper just drags |
| `spring_n_per_mm` | Press the spring on a kitchen scale. Every 100 g is about 1 N. Divide by how far it squeezed |
| `spring_travel` | How far the spring squeezes before it is fully closed |
| Slide and pipette settings | [Slide setup](ender-3-code.md#set-up-the-plunger-slide) |

Then set `calibrated = true`. The program refuses to run on a real printer until you do. It also refuses a copy of the example file that still has the placeholder positions, even if that flag is true.

## Work up to it

1. **Dry:** empty cups, scrap glass, and nothing fitted when it asks for the contact. Watch a whole batch.
2. **Water:** water in every cup. Check that nothing drips and no well overflows.
3. **Dye without electrolyte:** check that the wells stain evenly and wash clean.
4. **Eight identical cells:** if these differ as much as different recipes do, fix that before optimizing.

```
python -m berrylab berry-run --port COM3 --wells 4
```

For later batches, name the first unused well of the mixing plate and your earlier results:

```
python -m berrylab berry-run --port COM3 --wells 4 --first-mix-well A5 --previous results/berry-2027-01-10-101500-000000.csv
```

Type the six millivolt readings from 1k to 470k, then the same six from 470k to 1k. If a reading looks wrong, type `skip`. That cell is saved without a score.

## What it doesn't do yet

- Read a real meter or switch real resistors. The automatic software has only been tried on a pretend load board
- Swap the tip and contact by itself
- Notice a missing tip, an empty cup, a leaking well or broken glass
