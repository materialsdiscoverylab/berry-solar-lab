# Ender 3 code

> **Tested only on a pretend printer.** Nobody has run this on a real Ender 3 yet. Try the demo now, and treat the hardware steps as a draft.

This first version mixes food coloring to match a target color. It chooses a recipe, mixes it in a well, reads the color, and uses the result to choose the next recipe. Solar cells come later.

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

- An Ender 3, Pro or V2 with its usual Marlin firmware and a USB cable
- A 10–100 µL hand pipette on a mount where the hot end was, with the extruder motor pressing its plunger. This [published conversion](https://pubs.acs.org/jceda8/article/101/2/640/156452/Automated-Liquid-Handler-from-a-3D-Printer) shares its design files, but it delivers one fixed volume. Varying the volume, as this code does, is untested.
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
3. **Calibrate the pipette.** Weigh the water it delivers and adjust `ul_per_mm`. One microliter of water weighs about 1 mg, so weigh 10 or more shots together.
4. **Set `calibrated = true`** in your file. The program won't run until you do.
5. **Practice with plain water** in every cup: `python -m berrylab run --port COM3 --target 200 80 60 --runs 1`
6. **Then use food coloring.** Add `--first-well B1` to start at the first empty well.

Expect at least 4 minutes per recipe. Most of that is the slow up-and-down motion and rinsing.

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

## What it doesn't do yet

- Read a color sensor
- Check that a tip is fitted, a cup is full or a well is empty
- Use [Ax](https://ax.dev), the optimizer we plan to switch to
- Anything with solar cells
