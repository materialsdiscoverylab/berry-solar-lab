# Hand optimizer

> **No printer needed.** A person mixes each recipe and types the meter readings. The optimizer chooses what to try next. This is step 3 of the [plan](../README.md). It is not an automatic meter, and it is not a printer run.

[Install the project](ender-3-code.md#try-the-demo-no-printer-needed), then run:

```
python -m berrylab berry-hand --wells 4
```

The program prints the microliters for each cell. Mix that recipe, stain a tile, add the [home guide](home-practice-build.md) water electrolyte, then type the six millivolt readings forward and reverse. The six resistors are 1k, 3.3k, 10k, 47k, 100k and 470k.

The same reference recipe is measured first and last. Each score is the average of the two sweep directions, divided by the reference average. If a reading looks wrong, type `skip`.

Results go in the `results` folder, in the same kind of file the printer loop uses. Automatic meter software can fill those same fields on a pretend load board. No real meter has been built. This hand command still asks a person to type the readings.

This loop does not replace the [open-well ranking check](open-well-ranking.md). Do that check before trusting an open-well printer batch.
