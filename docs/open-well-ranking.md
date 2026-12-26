# Open-well ranking check

> **Untested protocol.** Nobody has run this comparison yet. It needs electrodes, electrolyte, a meter, a lamp and a first open-well fixture. This page does not report a result.

An open well must rank dyes in the same order as a clipped cell before a printer loop can be trusted. If the orders differ, keep clipped cells. A printer, if one is built later, could still mix dyes or match colors.

## Electrolyte

Use the [home guide](home-practice-build.md) water recipe first: about 2.5 M iodide and 0.02 M iodine, made fresh that day. Glycol is a later comparison, after this water ranking has been tried. Don't switch the first check to glycol.

## What to compare

Use the same dyes, soak, rinse, lamp position, six resistors and power score as the home guide.

1. Make clipped cells as in the home guide.
2. Make matching open wells with the same stained tiles, the same water electrolyte, and a carbon contact that does not crush the film. The exact well and spacer can wait until parts exist. The well must hold a thin electrolyte layer, keep the contact off the film, and light the stained side.
3. Use 3 or 4 dyes, 3 repeats each, in mixed measuring order. That sample size is a plan, not a result.
4. For every cell, read 1k, 3.3k, 10k, 47k, 100k and 470k from low resistance to high, then the same six from high to low. Write down every millivolt line.
5. Power is V² ÷ R. The cell's score is the average of the best power from each direction.

## How to rank

Put the clipped-cell readings in one CSV file and the open-well readings in another. Each file needs columns `dye`, `repeat` and `microwatts`.

```
python -m berrylab berry-rank --clipped clipped.csv --open-well wells.csv
```

The command ranks each dye by median power. It refuses to invent a missing cell. The open-well loop is worth pursuing only if the two methods rank the dyes in the same order.

A failed ranking is not a reason to buy a printer.
