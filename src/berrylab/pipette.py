"""Move measured volumes with a hand pipette whose plunger is pressed by a motor slide."""

from __future__ import annotations

import math

from berrylab import DYES
from berrylab.deck import Deck
from berrylab.printer import Printer

Point = tuple[float, float, float]


def plan_volumes(fractions: dict[str, float], total_ul: float, min_ul: float) -> dict[str, float]:
    """Turn fractions into whole microliters the pipette can really deliver.

    Amounts under half the pipette's minimum become 0, other small amounts are raised
    to the minimum, and the largest ingredient absorbs the difference.
    """
    if set(fractions) != set(DYES):
        raise ValueError(f"A recipe needs exactly these ingredients: {', '.join(DYES)}")
    if total_ul < len(DYES) * min_ul:
        raise ValueError(f"The total must be at least {len(DYES) * min_ul} microliters.")
    amount = sum(fractions.values())
    if min(fractions.values()) < 0 or amount <= 0:
        raise ValueError("Fractions can't be negative, and at least one must be above zero.")
    volumes: dict[str, float] = {}
    for name in DYES:
        volume = fractions[name] / amount * total_ul
        volumes[name] = 0 if volume < min_ul / 2 else max(min_ul, round(volume))
    largest = max(volumes, key=volumes.__getitem__)
    volumes[largest] += total_ul - sum(volumes.values())
    return volumes


class Pipette:
    def __init__(self, printer: Printer, deck: Deck):
        self._printer = printer
        self._deck = deck

    def mix_into(self, well: str, volumes: dict[str, float]) -> None:
        """Make one recipe in a well, rinsing the tip after each ingredient."""
        for name, volume in volumes.items():
            if volume:
                self.transfer(name, well, volume)
                self.rinse()

    def transfer(self, cup: str, well: str, volume_ul: float) -> None:
        if volume_ul < self._deck.min_ul:
            raise ValueError(f"{volume_ul} microliters is below the pipette's minimum.")
        strokes = math.ceil(volume_ul / self._deck.max_ul)
        source = (*self._deck.cups[cup], self._deck.aspirate_z)
        target = (*self._deck.well_xy(well), self._deck.dispense_z)
        for _ in range(strokes):
            self.move(source, target, volume_ul / strokes)

    def rinse(self, times: int = 2) -> None:
        for _ in range(times):
            self.move(
                (*self._deck.cups["rinse"], self._deck.aspirate_z),
                (*self._deck.cups["waste"], self._deck.waste_z),
                self._deck.max_ul,
            )

    def move(self, source: Point, target: Point, volume_ul: float, stirs: int = 0) -> None:
        """One stroke from one (x, y, z) to another. Stirs mix the source first."""
        self._aspirate(source, volume_ul, stirs)
        self._dispense(target, volume_ul)

    def _aspirate(self, source: Point, volume_ul: float, stirs: int) -> None:
        self._printer.lift()
        self._printer.move_xy(*source[:2])
        # Press while still in air, so no bubbles are blown into the cup.
        self._printer.move_plunger(volume_ul / self._deck.ul_per_mm)
        self._printer.move_z(source[2])
        for _ in range(stirs):
            self._printer.move_plunger(0)
            self._printer.move_plunger(volume_ul / self._deck.ul_per_mm)
        self._printer.move_plunger(0)
        self._printer.wait(self._deck.settle_s)
        self._printer.lift()

    def _dispense(self, target: Point, volume_ul: float) -> None:
        self._printer.move_xy(*target[:2])
        self._printer.move_z(target[2])
        self._printer.move_plunger(volume_ul / self._deck.ul_per_mm + self._deck.blowout_mm)
        self._printer.wait(self._deck.settle_s)
        self._printer.lift()
        self._printer.move_plunger(0)
