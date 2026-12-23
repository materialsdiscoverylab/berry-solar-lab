"""Move measured volumes with a hand pipette pressed by the extruder motor."""

from __future__ import annotations

import math

from berrylab import DYES
from berrylab.deck import Deck
from berrylab.printer import Printer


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
        for _ in range(strokes):
            self._aspirate(cup, volume_ul / strokes)
            self._dispense(self._deck.well_xy(well), self._deck.dispense_z, volume_ul / strokes)

    def rinse(self, times: int = 2) -> None:
        for _ in range(times):
            self._aspirate("rinse", self._deck.max_ul)
            self._dispense(self._deck.cups["waste"], self._deck.waste_z, self._deck.max_ul)

    def _aspirate(self, cup: str, volume_ul: float) -> None:
        self._printer.lift()
        self._printer.move_xy(*self._deck.cups[cup])
        # Press while still in air, so no bubbles are blown into the cup.
        self._printer.move_plunger(volume_ul / self._deck.ul_per_mm)
        self._printer.move_z(self._deck.aspirate_z)
        self._printer.move_plunger(0)
        self._printer.wait(self._deck.settle_s)
        self._printer.lift()

    def _dispense(self, xy: tuple[float, float], z: float, volume_ul: float) -> None:
        self._printer.move_xy(*xy)
        self._printer.move_z(z)
        self._printer.move_plunger(volume_ul / self._deck.ul_per_mm + self._deck.blowout_mm)
        self._printer.wait(self._deck.settle_s)
        self._printer.lift()
        self._printer.move_plunger(0)
