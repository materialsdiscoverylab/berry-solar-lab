"""One batch of berry solar cells, from mixing dye to measuring power.

The order is: mix every recipe, stain the electrodes, wash and dry them, add electrolyte,
then swap the pipette tip for the carbon contact once and measure each cell. A person
does the swap, reads the meter and loads fresh parts.
"""

from __future__ import annotations

import csv
import math
import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

from berrylab.deck import INGREDIENTS, BerryDeck
from berrylab.meter import Meter, Sweep, best_power, score_sweep
from berrylab.optimizer import KnobSearch
from berrylab.pipette import Pipette
from berrylab.printer import Printer
from berrylab.tools import Person, Tools

KNOBS = ("acid", "beet", "soak")


@dataclass(frozen=True)
class BerryRecipe:
    acid: float  # 0 is no acid, 1 is the most the deck file allows
    beet: float  # share of the dye that is beet; the rest is raspberry
    soak_min: float


@dataclass(frozen=True)
class Cell:
    """One planned cell."""

    electrode: str
    mix_well: str
    recipe: BerryRecipe
    role: str  # "reference", "repeat" or "new"


@dataclass(frozen=True)
class Reading:
    """One measured cell. millivolts is None if the reading was skipped."""

    cell: Cell
    soaked_min: float
    electrolyte_min: float  # how long the electrolyte sat before the reading
    millivolts: tuple[float, ...] | None
    best_ohm: float | None
    microwatts: float | None
    reverse_millivolts: tuple[float, ...] | None = None
    reverse_best_ohm: float | None = None
    forward_microwatts: float | None = None
    reverse_microwatts: float | None = None
    sweep_gap: float | None = None


# Recipes


def deliverable(deck: BerryDeck, acid: float, beet: float, soak_min: float) -> BerryRecipe:
    """Move a recipe to the nearest one the pipette can really make."""
    process = deck.process
    other = process.mix_ul - process.dye_ul
    return BerryRecipe(
        acid=_snap(acid * other, other, deck.min_ul) / other,
        beet=_snap(beet * process.dye_ul, process.dye_ul, deck.min_ul) / process.dye_ul,
        soak_min=round(min(max(soak_min, process.soak_min[0]), process.soak_min[1]), 1),
    )


def _snap(part: float, total: float, least: float) -> float:
    """Round one of two parts so that each is either zero or at least the minimum."""
    if part < least / 2:
        return 0
    if total - part < least / 2:
        return total
    return min(max(round(part), least), total - least)


def recipe_volumes(deck: BerryDeck, recipe: BerryRecipe) -> dict[str, float]:
    process = deck.process
    beet = round(recipe.beet * process.dye_ul, 3)
    acid = round(recipe.acid * (process.mix_ul - process.dye_ul), 3)
    return {
        "raspberry": process.dye_ul - beet,
        "beet": beet,
        "acid": acid,
        "water": process.mix_ul - process.dye_ul - acid,
    }


def _to_knobs(deck: BerryDeck, recipe: BerryRecipe) -> dict[str, float]:
    low, high = deck.process.soak_min
    return {
        "acid": recipe.acid,
        "beet": recipe.beet,
        "soak": (recipe.soak_min - low) / (high - low),
    }


def _from_knobs(deck: BerryDeck, knobs: dict[str, float]) -> BerryRecipe:
    low, high = deck.process.soak_min
    return deliverable(deck, knobs["acid"], knobs["beet"], low + knobs["soak"] * (high - low))


def reference_recipe(deck: BerryDeck) -> BerryRecipe:
    reference = deck.process.reference
    return deliverable(deck, reference["acid"], reference["beet"], reference["soak"])


def plan_batch(
    deck: BerryDeck,
    search: KnobSearch,
    count: int,
    first_mix_well: str,
    shuffle: random.Random,
) -> list[Cell]:
    """Choose recipes and assign wells. The list is in measuring order.

    The reference recipe is measured first and last, so any drift during the batch shows.
    After the first batch, the best recipe so far is repeated once. Recipes are put in
    random wells, so uneven light doesn't always favor the same kind of recipe.
    """
    if not 4 <= count <= len(deck.electrode_wells):
        raise ValueError(f"Choose 4 to {len(deck.electrode_wells)} cells per batch.")
    check_soak_fits(deck, count)
    if first_mix_well not in deck.wells:
        raise ValueError(f"There is no mixing well {first_mix_well!r}.")
    start = deck.wells.index(first_mix_well)
    mix_wells = deck.wells[start : start + count]
    if len(mix_wells) < count:
        raise ValueError("Not enough unused mixing wells. Fit a new 96-well plate.")

    reference = reference_recipe(deck)
    middle: list[tuple[BerryRecipe, str]] = []
    best = search.best()
    if best is not None and _from_knobs(deck, best) != reference:
        middle.append((_from_knobs(deck, best), "repeat"))
    while len(middle) < count - 2:
        middle.append((_from_knobs(deck, search.suggest()), "new"))
    shuffle.shuffle(middle)
    chosen = [(reference, "reference"), *middle, (reference, "reference")]
    electrodes = deck.electrode_wells[:count]
    shuffle.shuffle(electrodes)
    return [
        Cell(electrode, mix_well, recipe, role)
        for electrode, mix_well, (recipe, role) in zip(electrodes, mix_wells, chosen, strict=True)
    ]


def check_soak_fits(deck: BerryDeck, count: int) -> None:
    """Every well must be filled before the first one needs emptying."""
    needed = count * deck.process.slot_s / 60
    if deck.process.soak_min[0] < needed:
        raise ValueError(
            f"{count} wells need at least {needed:.1f} minutes of soaking, because filling them "
            f"takes that long. The deck allows {deck.process.soak_min[0]:g}. Use fewer wells or "
            "raise the shortest soak."
        )


# The run


class BerryBatch:
    """Carries out planned batches. The printer must be homed, with a tip fitted."""

    def __init__(
        self,
        deck: BerryDeck,
        printer: Printer,
        person: Person,
        meter: Meter,
        clock: Callable[[], float],
        note: Callable[[str], None] = lambda text: None,
        tools: Tools | None = None,
    ):
        self._deck = deck
        self._printer = printer
        self._pipette = Pipette(printer, deck)
        self._person = person
        self._meter = meter
        self._clock = clock
        self._note = note
        self._tools = tools

    def run(self, cells: list[Cell], on_reading: Callable[[Reading], None]) -> list[Reading]:
        check_soak_fits(self._deck, len(cells))
        self._mix(cells)
        soaked = self._stain(cells)
        self._wash(cells)
        dosed = self._add_electrolyte(cells)
        self._swap_tip_for_contact()
        readings = []
        for cell in cells:
            reading = self._measure(cell, soaked[cell.electrode], dosed[cell.electrode])
            readings.append(reading)
            on_reading(reading)
        self._take_contact_off()
        return readings

    def park(self) -> None:
        x, y, z = self._deck.process.park
        self._printer.lift()
        self._printer.move_xy(x, y)
        self._printer.move_z(z)

    def _mix(self, cells: list[Cell]) -> None:
        # One ingredient at a time, dropped from above, so the tip needs few rinses.
        for name in INGREDIENTS:
            self._note(f"Mix: add {name} to the mixing plate")
            for cell in cells:
                volume = recipe_volumes(self._deck, cell.recipe)[name]
                if volume:
                    self._pipette.transfer(name, cell.mix_well, volume)
            self._pipette.rinse()

    def _stain(self, cells: list[Cell]) -> dict[str, float]:
        """Fill and empty the wells so that each one gets its own soak time.

        The longest soak goes first and the starts are spaced out. The wells can then be
        emptied one at a time, in the same order, without any of them having to wait.
        """
        process, electrodes = self._deck.process, self._deck.electrodes
        order = sorted(cells, key=lambda cell: -cell.recipe.soak_min)
        longest = order[0].recipe.soak_min
        begin = self._clock()
        filled: dict[str, float] = {}
        for index, cell in enumerate(order):
            head_start = (longest - cell.recipe.soak_min) * 60
            self._wait_until(begin + index * process.slot_s + head_start)
            self._note(f"Stain: fill {cell.electrode}, soak {cell.recipe.soak_min:g} min")
            self._pipette.move(
                (*self._deck.well_xy(cell.mix_well), electrodes.mix_low),
                (*self._deck.electrode_tip_xy(cell.electrode), electrodes.tip_high),
                process.stain_ul,
                stirs=3,
            )
            filled[cell.electrode] = self._clock()
            self._pipette.rinse(times=1)

        soaked: dict[str, float] = {}
        for cell in order:
            self._wait_until(filled[cell.electrode] + cell.recipe.soak_min * 60)
            self._note(f"Stain: empty {cell.electrode} and cover it with alcohol")
            soaked[cell.electrode] = (self._clock() - filled[cell.electrode]) / 60
            self._empty(cell.electrode)
            self._pipette.rinse(times=1)
            self._add_alcohol(cell.electrode)
        return soaked

    def _wash(self, cells: list[Cell]) -> None:
        # The first wash went in as each soak ended.
        for number in range(1, self._deck.process.washes + 1):
            self._note(f"Wash {number}: empty the wells")
            for cell in cells:
                self._empty(cell.electrode)
            self._pipette.rinse()
            if number < self._deck.process.washes:
                self._note(f"Wash {number + 1}: add alcohol")
                for cell in cells:
                    self._add_alcohol(cell.electrode)
        self._note("Dry the electrodes")
        self._wait_until(self._clock() + self._deck.process.dry_s)

    def _add_electrolyte(self, cells: list[Cell]) -> dict[str, float]:
        self._note("Add electrolyte to every well")
        dosed = {}
        for cell in cells:
            self._pipette.move(
                (*self._deck.cups["electrolyte"], self._deck.aspirate_z),
                (*self._deck.electrode_tip_xy(cell.electrode), self._deck.electrodes.tip_high),
                self._deck.process.electrolyte_ul,
            )
            dosed[cell.electrode] = self._clock()
        self._pipette.rinse()
        return dosed

    def _swap_tip_for_contact(self) -> None:
        self.park()
        if self._tools is not None:
            self._note("PERSON: fit the carbon contact")
            self._tools.fit_contact()
        else:
            self._ask(
                "fit contact",
                "Take off the pipette tip. Fit the carbon contact and connect its wire to the "
                "meter. Turn the light on.",
            )
        self._printer.fit_contact()

    def _take_contact_off(self) -> None:
        self.park()
        if self._tools is not None:
            self._note("PERSON: take off the carbon contact")
            self._tools.remove_contact()
        else:
            self._ask("remove contact", "Take off the carbon contact and rinse it with water.")
        self._printer.remove_contact()

    def _measure(self, cell: Cell, soaked_min: float, dosed_at: float) -> Reading:
        deck = self._deck
        self._note(f"Measure {cell.electrode}: rinse the contact, then lower it")
        self._printer.lift()
        self._printer.move_xy(*deck.contact_head_xy(deck.cups["contact_rinse"]))
        for _ in range(2):
            self._printer.dip_contact()
            self._printer.lift()
        self._printer.move_xy(*deck.contact_head_xy(deck.electrode_xy(cell.electrode)))
        self._printer.press_contact(cell.electrode)
        self._wait_until(self._clock() + deck.contact.hold_s)
        electrolyte_min = (self._clock() - dosed_at) / 60
        self._note(f"METER: read {cell.electrode} forward and reverse")
        try:
            sweep = self._meter.read(cell.electrode, deck.process.loads_ohm)
        finally:
            self._printer.lift()
        return reading_from_sweep(cell, soaked_min, electrolyte_min, sweep, deck.process.loads_ohm)

    def _empty(self, electrode: str) -> None:
        # Draw more than was added. The extra is air, which leaves less liquid behind.
        self._pipette.move(
            (*self._deck.electrode_tip_xy(electrode), self._deck.electrodes.tip_low),
            (*self._deck.cups["waste"], self._deck.waste_z),
            self._deck.max_ul,
        )

    def _add_alcohol(self, electrode: str) -> None:
        self._pipette.move(
            (*self._deck.cups["alcohol"], self._deck.aspirate_z),
            (*self._deck.electrode_tip_xy(electrode), self._deck.electrodes.tip_high),
            self._deck.process.wash_ul,
        )

    def _ask(self, step: str, message: str) -> None:
        self._note(f"PERSON: {message}")
        self._person.ask(step, message)

    def _wait_until(self, moment: float) -> None:
        # Short waits, so Ctrl+C works within a few seconds.
        while (left := moment - self._clock()) > 0.05:
            self._printer.wait(min(left, 5))


# Results


def reading_from_sweep(
    cell: Cell,
    soaked_min: float,
    electrolyte_min: float,
    sweep: Sweep | None,
    loads_ohm: tuple[float, ...],
) -> Reading:
    """Turn a meter sweep into a saved reading. A skipped sweep has no score."""
    if sweep is None:
        return Reading(cell, soaked_min, electrolyte_min, None, None, None)
    score = score_sweep(sweep, loads_ohm)
    return Reading(
        cell=cell,
        soaked_min=soaked_min,
        electrolyte_min=electrolyte_min,
        millivolts=sweep.forward_mv,
        best_ohm=score.best_ohm,
        microwatts=score.microwatts,
        reverse_millivolts=sweep.reverse_mv,
        reverse_best_ohm=score.reverse_best_ohm,
        forward_microwatts=score.forward_microwatts,
        reverse_microwatts=score.reverse_microwatts,
        sweep_gap=score.sweep_gap,
    )


def reference_power(readings: Iterable[Reading]) -> float:
    """Average power of the reference cells, which every other cell is compared with."""
    powers = [
        reading.microwatts
        for reading in readings
        if reading.cell.role == "reference" and reading.microwatts is not None
    ]
    if not powers or mean(powers) <= 0:
        raise ValueError(
            "The reference cells gave no power, so this batch can't be scored. Check the light, "
            "the wiring and the contact. The readings are saved."
        )
    return mean(powers)


def learn(deck: BerryDeck, search: KnobSearch, readings: list[Reading]) -> None:
    """Tell the optimizer how each cell did compared with the reference. Lower is better."""
    reference = reference_power(readings)
    for reading in readings:
        if reading.microwatts is not None:
            search.tell(_to_knobs(deck, reading.cell.recipe), -reading.microwatts / reference)


class BerryResultsFile:
    """Save each reading as soon as it exists, so a stopped batch keeps its data."""

    COLUMNS = (
        "batch",
        "electrode",
        "mix_well",
        "role",
        *(f"{name}_ul" for name in INGREDIENTS),
        "acid",
        "beet",
        "planned_soak_min",
        "actual_soak_min",
        "electrolyte_min",
        "millivolts",
        "reverse_millivolts",
        "best_ohm",
        "reverse_best_ohm",
        "forward_microwatts",
        "reverse_microwatts",
        "sweep_gap",
        "microwatts",
    )

    def __init__(self, path: str | Path, deck: BerryDeck):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._deck = deck
        self._file = path.open("x", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        self._writer.writerow(self.COLUMNS)
        self._file.flush()

    def add(self, batch: int, reading: Reading) -> None:
        cell, skipped = reading.cell, reading.millivolts is None
        volumes = recipe_volumes(self._deck, cell.recipe)
        self._writer.writerow(
            [
                batch,
                cell.electrode,
                cell.mix_well,
                cell.role,
                *(f"{volumes[name]:g}" for name in INGREDIENTS),
                f"{cell.recipe.acid:.4f}",
                f"{cell.recipe.beet:.4f}",
                f"{cell.recipe.soak_min:g}",
                f"{reading.soaked_min:.2f}",
                f"{reading.electrolyte_min:.2f}",
                "" if skipped else " ".join(f"{value:g}" for value in reading.millivolts),
                ""
                if skipped or reading.reverse_millivolts is None
                else " ".join(f"{value:g}" for value in reading.reverse_millivolts),
                "" if skipped else f"{reading.best_ohm:g}",
                ""
                if skipped or reading.reverse_best_ohm is None
                else f"{reading.reverse_best_ohm:g}",
                ""
                if skipped or reading.forward_microwatts is None
                else f"{reading.forward_microwatts:.4f}",
                ""
                if skipped or reading.reverse_microwatts is None
                else f"{reading.reverse_microwatts:.4f}",
                "" if skipped or reading.sweep_gap is None else f"{reading.sweep_gap:.4f}",
                "" if skipped else f"{reading.microwatts:.4f}",
            ]
        )
        self._file.flush()

    def close(self) -> None:
        self._file.close()


def learn_from_file(deck: BerryDeck, search: KnobSearch, path: str | Path) -> int:
    """Learn from an earlier results file. Returns how many batches could be used.

    Files from before the reverse sweep are still readable: they have one millivolts
    line and a microwatts score.
    """
    batches: dict[str, list[Reading]] = {}
    try:
        with open(path, newline="", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                recipe = deliverable(
                    deck, float(row["acid"]), float(row["beet"]), float(row["planned_soak_min"])
                )
                power = float(row["microwatts"]) if row["microwatts"] else None
                if power is not None and not math.isfinite(power):
                    raise ValueError("a power isn't a number")
                cell = Cell(row["electrode"], row["mix_well"], recipe, row["role"])
                batches.setdefault(row["batch"], []).append(
                    Reading(cell, 0, 0, None, None, power)
                )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"{path} isn't a berry results file: {error}") from None
    used = 0
    for readings in batches.values():
        try:
            learn(deck, search, readings)
            used += 1
        except ValueError:
            continue  # a stopped batch with no reference reading
    return used


def reference_scatter(readings: Iterable[Reading]) -> float | None:
    """How far apart the two reference scores are, as a fraction of their average.

    Returns None if either reference was skipped. This prints scatter. It is not a pass mark.
    """
    powers = [
        reading.microwatts
        for reading in readings
        if reading.cell.role == "reference" and reading.microwatts is not None
    ]
    if len(powers) < 2:
        return None
    average = mean(powers)
    if average <= 0:
        return None
    return (max(powers) - min(powers)) / average


HAND_MIX = (
    "Mix this recipe by hand in a clean well or cup, using the microliters above. "
    "Then stain, wash and add the home-guide water electrolyte as in the practice guide."
)
HAND_MEASURE = "Measure this cell with the six resistors, forward and then reverse."


def run_hand_batch(
    deck: BerryDeck,
    cells: list[Cell],
    person: Person,
    meter: Meter,
    on_reading: Callable[[Reading], None],
) -> list[Reading]:
    """Ask a person to mix and measure. The optimizer still chooses the recipes."""
    readings = []
    for cell in cells:
        volumes = recipe_volumes(deck, cell.recipe)
        amounts = ", ".join(f"{volumes[name]:g} uL {name}" for name in INGREDIENTS)
        person.ask(
            "mix",
            f"Cell {cell.electrode} ({cell.role}): {amounts}. Soak {cell.recipe.soak_min:g} min. "
            + HAND_MIX,
        )
        person.ask("measure", f"Cell {cell.electrode}. {HAND_MEASURE}")
        sweep = meter.read(cell.electrode, deck.process.loads_ohm)
        reading = reading_from_sweep(cell, cell.recipe.soak_min, 0, sweep, deck.process.loads_ohm)
        readings.append(reading)
        on_reading(reading)
    return readings
