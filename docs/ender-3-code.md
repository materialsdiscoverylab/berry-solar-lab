# Ender 3 code

> **Tested only on a pretend printer.** Nobody has run this on a real Ender 3 yet. Try the demo now, and treat the hardware steps as a draft.

This first version mixes food coloring to match a target color. It chooses a recipe, mixes it in a well, reads the color, and uses the result to choose the next recipe. The [berry solar cell run](berry-run.md) builds on it.

Don't buy a printer or a slide yet. If a used printer is already in hand later, start with the [first checks](first-checks.md). The slide is not chosen yet. The published liquid-handler files still need to be read before any slide is bought. A draft pipette mount is in the [print note](../designs/print-note.md). It has not been printed, and the clamp size is still an estimate. The color loop uses six cups. The [berry run](berry-run.md) uses nine.

## Try the demo (no printer needed)

You need [Python](https://www.python.org/downloads/) 3.11 or newer. [Download this project](https://github.com/materialsdiscoverylab/berry-solar-lab/archive/refs/heads/main.zip), unzip it, open a terminal in its folder and run:

```
python -m pip install -e .
python -m berrylab demo
```

On a Mac or Linux, you may need to type `python3` instead of `python`.

Each row is one recipe in microliters. The score shows how far its color is from the target, so 0 is perfect. Add `--seed 2` for a different target, or `--optimizer random` to see how guessing does. Results are saved in the `results` folder.

The dye colors in the demo are invented. In 500 simulated 15-run games, the "narrowing" method got closer than random guessing about two times in three.

## What the real version needs

- An Ender 3, Pro or V2 with its usual Marlin firmware and a USB cable. We're aiming at the Pro with a 4.2.2 or 4.2.7 board.
- A 10–100 µL hand pipette on a mount where the hot end was
- A **motorized slide that presses the plunger**. Its motor plugs into the board's extruder output, in place of the Ender's own extruder motor. This [published conversion](https://pubs.acs.org/jceda8/article/101/2/640/156452/Automated-Liquid-Handler-from-a-3D-Printer) shares its design files, but it delivers one fixed volume. Varying the volume, as this code does, is untested.
- A 96-well plate, six small cups (red, yellow, blue, water, rinse, waste) and food coloring

There is no color sensor code yet. For now, the program asks you to type in each color, such as from a phone color-picker app. Keep the lighting the same for every reading.

## Before the first real move

1. Unplug the printer and **disconnect the nozzle heater**. Leave the temperature sensor connected, or the printer will report a fault. The code also refuses every heating command.
2. **Raise the Z endstop** so that, with a tip fitted, the tip sits just above the bed when Z is 0. Otherwise the printer can drive the tip into the bed.
3. Keep liquids away from the power supply and electronics, and stay with the printer while it runs.
4. Know where the power switch is. Ctrl+C stops new commands, but the printer finishes the move it is making.

## First real steps

Find the port name in Device Manager on Windows (such as `COM3`), or with `ls /dev/cu.*` on a Mac.

1. **Check the connection.** Nothing moves: `python -m berrylab check --port COM3`
2. **Measure your deck.** Copy `config/deck.example.toml` to `config/my-deck.toml`. Run `python -m berrylab jog --port COM3`, move the tip to each cup and to well A1, and write the numbers in your file. Jog doesn't know where the cups are, so raise the tip before moving sideways.
3. **Set up the slide**, as described below.
4. **Set `calibrated = true`** in your file. The program won't run until you do.
5. **Calibrate the pipette.** Run `python -m berrylab weigh --port COM3 --deck config/my-deck.toml`. It delivers 10 shots of water into a cup that you weigh before and after, then tells you how to correct `ul_per_mm`. Repeat at 20 and 100 µL (`--ul 20`), because small volumes are usually less accurate. You need a scale that reads 0.01 g.
6. **Practice with plain water** in every cup: `python -m berrylab run --port COM3 --target 200 80 60 --runs 1`
7. **Then use food coloring.** Add `--first-well B1` to start at the first empty well.

Expect at least 4 minutes per recipe. Most of that is the slow up-and-down motion and rinsing.

## Set up the plunger slide

A slide turns the motor's rotation into a straight push. The Ender's extruder motor can't press a plunger by itself: it needs a screw and slide attached.

**No firmware change is needed on a 4.2.2 or 4.2.7 board.** The program sends the slide's settings each time it starts and never saves them, so turning the printer off and on brings back its own settings.

| What | Where you set it | How to find it |
|---|---|---|
| Distance per step | `steps_per_mm` in your deck file | Start with 3200 ÷ the screw's lead, which is how far one turn moves it. A 4 mm lead gives 800. Then measure, as below |
| Direction | `reverse` in your deck file | Change it if a positive move lifts the pusher |
| Travel limit | `travel_mm` in your deck file | How far the pusher can go down from touching the plunger before anything runs out of room |
| Starting point | The program asks at each run | Move the pusher until it just touches the released plunger |
| Motor current | A tiny screw on the board, **not** the program | See below |

**The slide has no end switch.** The program only knows its position from the starting point you set. If you set it wrong, the slide can push past the end of its travel.

**Measure it**

1. With the pipette out, move the slide to the middle of its travel by turning its screw. Do this with the printer off.
2. Run `python -m berrylab jog --port COM3 --deck config/my-deck.toml` and type `p 0.2`. The pusher should go **down**. If it goes up, change `reverse` and start again.
3. Measure the pusher's height, type `p 1` ten times, and measure again. It should have moved 10 mm.
4. If it didn't, new `steps_per_mm` = old value × 10 ÷ the millimeters it really moved. Check it again.
5. Fit the pipette, set its dial to 100 µL, and find `travel_mm`.

**Motor and wiring**

- **Turn the printer off before plugging or unplugging a motor.** Doing it with the power on can destroy the board's driver.
- **Choose a motor rated for 1 A or more.** The board's extruder output is set for the Ender's own motor, which is [rated for 1 A](https://youmaketech.com/wp-content/uploads/2022/01/Creality-42-40-Motor-Specifications.pdf). With a stronger motor, leave the setting alone.
- **Smaller motors can overheat.** Some light slides have a 0.6 A motor. The current has to be turned down first, using the extruder's adjustment screw while the board is on, and [a slip can ruin the board](https://th3dstudio.com/support/help-guides/article/creality-v4-2-x-tmc-boards-%E2%80%93-recommended-vref/). The right setting depends on the board's driver chips. Get help, or choose another slide.
- **Check the wire order.** A motor has two pairs of wires, and plugs differ between brands. With the motor unplugged, a multimeter shows a few ohms between the two wires of a pair. If the motor only buzzes, the pairs are mixed up.
- **Plan for a longer cable.** The Ender's extruder motor sits at the end of the crossbar, not on the moving head.
- **Choose a light slide.** Its weight hangs on the moving head, and [one common 100 mm model](https://www.amazon.com/Befenybay-Travel-Linear-Actuator-Stepper/dp/B08G87N6VB) weighs 1.3 kg. We haven't tested how much an Ender 3 can carry. About 50 mm of travel should be plenty.
- After a few minutes of use, the motor may be warm but shouldn't be too hot to touch.

## How the code is organized

| File in `src/berrylab` | What it does |
|---|---|
| `printer.py` | Sends commands over USB and refuses unsafe ones |
| `deck.py` | Reads and checks your deck file |
| `pipette.py` | Turns a recipe into pipette moves |
| `color.py` | Reads colors, or pretends to |
| `optimizer.py` | Chooses the next recipe |
| `experiment.py` | Runs the loop and saves results |
| `simulator.py` | The pretend printer |
| `berry.py`, `berry_simulator.py` | The [berry solar cell run](berry-run.md) and its pretend version |
| `meter.py` | Reverse sweep, typed-meter checks, and the keyboard meter |
| `tools.py` | Asks a person to load the tray and swap the contact |
| `ranking.py` | Scores clipped-cell and open-well ranking tables |

## What it doesn't do yet

- Read a color sensor
- Check that a tip is fitted, a cup is full or a well is empty
- Use [Ax](https://ax.dev), the optimizer we plan to switch to
- Know whether the slide has slipped or reached the end of its travel
- Read the berry-cell meter or swap tools by itself. The keyboard backends are the current ones
