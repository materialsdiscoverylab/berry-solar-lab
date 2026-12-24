"""A pretend Ender 3 that accepts the same commands as the real one.

It works out what is in each well only from the G-code it receives, so a wrong
position, height or plunger move gives a wrong result here too.
"""

from __future__ import annotations

import math
from collections import defaultdict

from berrylab.deck import Deck

REACH_MM = 2.0  # how close the tip must be to the center of a cup or well


class SimulatedLink:
    def __init__(self, deck: Deck):
        self._deck = deck
        self._replies: list[str] = []
        self._position = {"X": 100.0, "Y": 100.0, "Z": 10.0, "E": 0.0}
        self._tip: dict[str, float] = {}
        self._wells: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self.sent: list[str] = []
        self.seconds = 0.0

    def contents_of(self, well: str) -> dict[str, float]:
        return dict(self._wells.get(well, {}))

    def write_line(self, line: str) -> None:
        self.sent.append(line)
        code, *words = line.split()
        values = {word[0]: float(word[1:]) for word in words}
        if code == "G28":
            self._position |= {"X": 0.0, "Y": 0.0, "Z": 0.0}
        elif code == "G92":
            self._position |= values
        elif code == "G4":
            self.seconds += values["P"] / 1000
        elif code == "G1":
            self._move(values)
        elif code == "M114":
            self._replies.append(
                " ".join(f"{axis}:{value:.2f}" for axis, value in self._position.items())
            )
        elif code == "M115":
            self._replies.append("FIRMWARE_NAME:Simulated Marlin MACHINE_TYPE:Pretend Ender-3")
        self._replies.append("ok")

    def read_line(self) -> str:
        return self._replies.pop(0) if self._replies else ""

    def _move(self, values: dict[str, float]) -> None:
        speed = values.pop("F") / 60
        change = {axis: value - self._position[axis] for axis, value in values.items()}
        self.seconds += math.sqrt(sum(delta**2 for delta in change.values())) / speed
        self._position |= values
        if change.get("E", 0) < 0:
            self._draw_in(-change["E"] * self._deck.ul_per_mm)
        elif change.get("E", 0) > 0:
            self._push_out(change["E"] * self._deck.ul_per_mm)

    def _draw_in(self, volume: float) -> None:
        if self._position["Z"] > self._deck.aspirate_z:
            return
        for name, xy in self._deck.cups.items():
            if self._near(xy):
                self._tip[name] = self._tip.get(name, 0) + volume

    def _push_out(self, volume: float) -> None:
        held = sum(self._tip.values())
        if held <= 0:
            return
        share = min(1.0, volume / held)
        if self._position["Z"] <= self._deck.dispense_z:
            for well in self._deck.wells:
                if self._near(self._deck.well_xy(well)):
                    for name, amount in self._tip.items():
                        self._wells[well][name] += amount * share
        self._tip = {name: amount * (1 - share) for name, amount in self._tip.items()}
        if share == 1:
            self._tip = {}

    def _near(self, xy: tuple[float, float]) -> bool:
        return math.dist(xy, (self._position["X"], self._position["Y"])) <= REACH_MM
