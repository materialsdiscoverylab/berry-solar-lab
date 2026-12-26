# Automatic meter software

> **Simulation only.** No real meter, Pico, or resistor switch has been built or measured. Every reading from this path is invented.

The keyboard meter and the pretend meter still work. This page is the extra backend that plugs into the same `Meter` interface. It fills the same reading record: six resistors, forward sweep, reverse sweep, or skip.

Don't buy parts to try this page. Don't treat a laptop run as a measured cell.

## What it does

For each cell it:

1. Selects 1k, then 3.3k, 10k, 47k, 100k and 470k.
2. Waits a guessed 1.5 seconds after each switch. That hold is a plan, not a measured settle time.
3. Reads millivolts.
4. Repeats the same six loads from 470k back to 1k.
5. Saves both lines in the same order as the keyboard meter, low resistance to high.

The cell score is still the average of the best power from each direction.

There is no person to answer a warning, so the software skips the cell if:

- a reading is missing, negative, or outside 0 to 1000 mV
- every reading is zero
- the numbers look like volts
- the two directions differ by more than the planned 5% warning

That 5% is not a measured pass mark. If voltage does not generally rise as the load rises, the software prints a warning and keeps the line, because noise can break that pattern.

## Try it on a laptop

[Install the project](ender-3-code.md#try-the-demo-no-printer-needed), then run:

```
python -m berrylab berry-demo --meter auto --batches 1 --wells 4
```

The printer is pretend. The load board is pretend. The millivolts are **invented**. They say nothing about real dyes. The pretend board uses one made-up power for both directions of a cell. That is not a measurement of real meter noise or real hysteresis.

`berry-run` on a real printer still uses the keyboard meter. A person still types the readings.

## What is not here

- No Pico firmware
- No wiring, pin list, or resistor-switch circuit
- No claim that a board has been built, calibrated, or used on a berry cell
- No CAD or printable meter parts

A later real board could fill the same load-board methods. That work waits until hardware exists.
