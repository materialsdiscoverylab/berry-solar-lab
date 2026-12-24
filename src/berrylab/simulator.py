"""A pretend Ender 3 that accepts the same commands as the real one.

It works out what is in each well only from the G-code it receives, so a wrong
position, height or plunger move gives a wrong result here too.
"""

from __future__ import annotations

import math
from collections import defaultdict

from berrylab.deck import Deck

REACH_MM = 2.0  # how close the tip must be to the center of a cup or well

STOCK_E_STEPS = 93  # steps per mm that an Ender 3 starts up with

SETTINGS = {"G21", "M84", "M104", "M119", "M140", "M204", "M205", "M400"}


class SimulationError(AssertionError):
    """The commands would have done something a real machine must not do."""


class SimulatedLink:
    def __init__(self, deck: Deck):
        self._deck = deck
        self._replies: list[str] = []
        self._position = {"X": 100.0, "Y": 100.0, "Z": 10.0, "E": 0.0}
        self._relative = self._relative_e = False
        self._cold_moves_allowed = False
        self._e_steps = STOCK_E_STEPS
        self._tip: dict[str, float] = {}
        self._wells: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self.sent: list[str] = []
        self.seconds = 0.0

    def contents_of(self, well: str) -> dict[str, float]:
        return dict(self._wells.get(well, {}))

    def write_line(self, line: str) -> None:
        self.sent.append(line)
        code, *words = line.split(";")[0].split() or [""]
        if not code:
            return
        values = {word[0]: float(word[1:] or 0) for word in words}
        if code == "G28":
            self._home(values or "XYZ")
        elif code == "G92":
            self._position |= values
        elif code == "G4":
            self.seconds += values.get("S", 0) + values.get("P", 0) / 1000
        elif code == "G1":
            for axis in values.keys() - {"F"}:
                if self._relative_e if axis == "E" else self._relative:
                    values[axis] += self._position[axis]
            if "E" in values and not self._cold_moves_allowed:
                values.pop("E")
                self._replies.append("echo: cold extrusion prevented")
            self._move(values)
        elif code in ("G90", "G91"):
            self._relative = self._relative_e = code == "G91"
        elif code in ("M82", "M83"):
            self._relative_e = code == "M83"
        elif code == "M92":
            self._e_steps = values["E"]
        elif code == "M302":
            self._cold_moves_allowed = bool(values.get("P"))
        elif code == "M114":
            self._replies.append(
                " ".join(f"{axis}:{value:.2f}" for axis, value in self._position.items())
            )
        elif code == "M115":
            self._replies.append("FIRMWARE_NAME:Simulated Marlin MACHINE_TYPE:Pretend Ender-3")
        elif code == "M105":
            self._replies.append("ok T:21.50 /0.00 B:21.20 /0.00 @:0 B@:0")
            return
        elif code not in SETTINGS:
            raise SimulationError(f"The pretend printer doesn't know {line!r}.")
        self._replies.append("ok")

    def read_line(self) -> str:
        return self._replies.pop(0) if self._replies else ""

    def _home(self, axes) -> None:
        self._position |= dict.fromkeys(axes, 0.0)

    def _move(self, values: dict[str, float]) -> None:
        speed = values.pop("F") / 60
        change = {axis: value - self._position[axis] for axis, value in values.items()}
        self.seconds += math.sqrt(sum(delta**2 for delta in change.values())) / speed
        self._position |= values
        # The real slide moves by motor steps, so wrong steps or direction show up here.
        pressed = change.get("E", 0) * self._e_steps / self._deck.slide_steps_per_mm
        if self._deck.slide_reverse:
            pressed = -pressed
        if pressed < 0:
            self._draw_in(-pressed * self._deck.ul_per_mm)
        elif pressed > 0:
            self._push_out(pressed * self._deck.ul_per_mm)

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
