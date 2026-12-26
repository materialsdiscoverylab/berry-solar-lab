# Berry solar cells at home: practice build

> **Untested draft.** Nobody has built this from these instructions yet. Amounts and expected readings come from published studies and our own estimates. Adults only for now; don't use it with students until it has been tested and reviewed for safety.

This guide covers steps 1 and 2: make one working cell, then compare recipes. No printer, furnace or loose powder. Prices were checked December 23, 2026. Steps without a link are our own suggestions.

## Shopping list

| Item | What it's for | Price |
|---|---|---|
| [Solaronix Education Kit, Basic](https://shop.solaronix.com/education-cell-kit.html), ref. 72991, **without** electrolyte | Step 1. Four coated plates and four plain ones, 5 × 5 cm | CHF 50 |
| [Solaronix opaque titania electrodes, 16 pcs](https://shop.solaronix.com/test-cell-spare-parts.html), ref. 74101 | Step 2. Small matching tiles | CHF 70 |
| [Lugol's iodine, 2%, 2 oz](https://www.loudwolf.com/storefront/index.php?product_id=665&route=product%2Fproduct) | Electrolyte | $13.99 |
| [Potassium iodide, four 10 g bottles](https://www.amazon.com/Potassium-Iodide-Ounces-Bottles-Reagent/dp/B0895DYBHH) | Electrolyte; one bottle per batch, so no scale is needed | $15.99 |
| [Resistor kit, 10 Ω to 1 MΩ](https://www.amazon.com/4W-Metal-Film-Resistors-Assortment/dp/B0G58QFFP1) | Measuring power | $7.99 |
| Multimeter that shows 0.1 mV DC | Measuring; skip if you own one | about $30 |
| Food-grade citric acid | Acid for the dye and electrolyte | about $7 |
| Goggles, nitrile gloves, 10 mL syringe, dropper, small binder clips, alligator leads, soft pencil (4B–6B), clear tape, coffee filters, 91% isopropyl alcohol, vitamin C tablets, frozen raspberries, plain hibiscus tea | | about $40 if you have none of it |

Put both Solaronix items in one order to pay shipping once. They [ship worldwide with no minimum](https://shop.solaronix.com/terms.html). Shipping shows at checkout, and US duty may be extra. If you want to spend less first, buy only the CHF 50 kit and do step 1.

You also need a bright LED desk lamp that can stay in one position.

## Before you start

- **Work away from food.** Cover the table, and never use these cups, droppers or berries for eating again. Keep children and pets out.
- **Wear goggles and gloves.** Iodine irritates and stains skin, cloth and counters. Don't do this if you're allergic to iodine. The glass edges are sharp.
- **Never mix the iodine with ammonia or bleach** or any other household cleaner.
- **Keep alcohol away from flames.**

## Make the electrolyte (fresh each day)

This makes 25 mL, far more than you need. It is a water-based recipe we adapted from several studies and haven't tested: about 2.5 M iodide and 0.02 M iodine.

1. Put one full 10 g bottle of potassium iodide in a small glass jar.
2. Add 6 mL of 2% Lugol's and about 10 mL of distilled water. Swirl until clear. It should be deep brown.
3. Add a level ⅛ teaspoon of citric acid.
4. Top up with distilled water to 25 mL. Label it "Iodine, do not drink" and close the lid.

## Step 1: one working cell

1. **Optional, before any chemicals: dry the coated plate.** Put it in a cold oven on clean foil, heat to about 450 °F, hold for 30 minutes, then let it cool in the closed oven. See "The one shortcut" below.
2. **Make the dye.** Thaw a handful of raspberries, mash with a tablespoon of water and strain through a coffee filter.
3. **Stain.** Lay the coated plate in the juice, white side up and fully covered, for at least an hour. Solaronix suggests [an hour or more](https://www.solaronix.com/documents/dye_solar_cells_for_real.pdf). It's ready when you see no white through the back of the glass.
4. **Rinse** gently with water, then alcohol. Let it air-dry. Don't rub the film.
5. **Prepare the second plate.** Find the conductive side of a plain plate with the multimeter on resistance: it gives a reading, and plain glass doesn't. Shade that whole side with the soft pencil and blow off loose dust.
6. **Clip them together.** Stained side faces pencil side. Slide the plates so a strip of each sticks out at opposite ends. Put a binder clip on each of the other two edges.
7. **Add electrolyte.** Touch 2–4 drops to the seam and let it draw in. Wipe the outside dry, especially the two exposed strips.
8. **Measure right away.** Black lead to the berry plate, red lead to the pencil plate. Shine the lamp on the **berry** side, because the pencil side blocks light. Read the voltage, cover the cell, and read it again.

**It works if** you see roughly 0.2–0.5 V in the light and the voltage falls when you cover it.

Then connect a 100 Ω resistor across the cell and read the voltage across it. Each millivolt equals 10 µA. The plates are large, so expect anything from tens of microamps to a few milliamps.

| Problem | Try |
|---|---|
| Almost no voltage | Check the conductive sides face each other; the plates may be touching, so re-clip |
| Voltage but hardly any current | More light, more pencil, another drop of electrolyte |
| Fades within minutes | It's drying out; add a drop |
| Color washes off the plate | Write it down: that is the main risk of a water-based electrolyte |

## Step 2: compare recipes

Use the small tiles. Make each dye as **one batch**, so every cell of a recipe gets the same liquid.

| Recipe | Dye | Cells |
|---|---|---|
| A | Raspberry juice, strained | 3 |
| B | The same juice plus 1 level teaspoon citric acid per 100 mL | 3 |
| C | Hibiscus: 2 tea bags in 100 mL hot water for 10 minutes, cooled | 3 |
| Blank | Plain water, no dye | 1 |

That uses 10 of the 16 tiles and leaves 6 for practice and repeats.

1. Soak every tile for the same time, one hour. Rinse and dry as before.
2. Put a strip of clear tape on two sides of each white square, not on it. This holds the plates about 0.05 mm apart and stops them touching.
3. Use **one** pencil-coated plate from the kit for every tile. Let one edge of the tile hang over the plate's edge, so you can clip a lead to it. Use the same clip in the same place each time. Wipe the plate with water, dry it and touch up the pencil between cells.
4. Tape down the lamp and mark where the cell goes. Measure in mixed order, not all of A first.
5. Wait one minute after adding electrolyte. Connect each resistor in turn: 1k, 3.3k, 10k, 47k, 100k and 470k. Wait a few seconds and write down the voltage in millivolts. Then repeat the same six resistors from 470k back to 1k.
6. Power is V² ÷ R. For each direction, the highest value is that direction's power. The cell's score is the average of the two. For example, 0.20 V across 10,000 Ω is 4 µW.

**What to expect.** We estimate about 1–10 µW per tile, or well under 1 µW if things go badly. In one study, [more acidic raspberry dye](https://www.opsi.ir/article-1-994-en.html) worked about four times better, so B may well beat A.

**Move on to step 3 (letting the optimizer choose recipes) if** the three cells of one recipe agree with each other more closely than the recipes differ, and all of them beat the blank. If they don't, fix the clipping and lamp before trying more dyes.

Step 3 is the [hand optimizer](berry-hand.md). Before an open-well printer loop can be trusted, do the [open-well ranking check](open-well-ranking.md). That check is not part of these clipped-cell practice steps, and it has not been done.

## Clean up

1. Crush a 500 mg vitamin C tablet into the leftover electrolyte and stir until the brown is gone. This turns iodine into iodide. It also removes stains.
2. If your local rules allow it, rinse it down the drain with plenty of water. If you're unsure, take it to household hazardous waste.
3. Rinse the glass and keep it. The plain plates are reusable.

## The one shortcut

Solaronix [strongly recommends](https://www.solaronix.com/documents/dye_solar_cells_for_real.pdf) reheating bought electrodes to 450 °C just before use, to burn off moisture and dirt picked up in storage. A kitchen oven can't get there. Drying at 450 °F (about 230 °C) should remove moisture but probably not everything else.

For practice, we'd accept a weaker cell. To limit the effect, keep the pack sealed until the day you use it, and treat every tile the same way.
