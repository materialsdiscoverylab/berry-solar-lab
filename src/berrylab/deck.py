"""The deck: where the cups and wells are, and how high the tip must be."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from berrylab import DYES


class DeckError(ValueError):
    """The deck file has a missing or unsafe value."""


@dataclass(frozen=True)
class Deck:
    calibrated: bool
    limits: dict[str, tuple[float, float]]
    xy_speed: float
    z_speed: float
    plunger_speed: float
    travel_z: float
    aspirate_z: float
    waste_z: float
    ul_per_mm: float
    min_ul: float
    max_ul: float
    blowout_mm: float
    settle_s: float
    a1: tuple[float, float]
    pitch: float
    rows: int
    columns: int
    dispense_z: float
    cups: dict[str, tuple[float, float]]

    @property
    def wells(self) -> list[str]:
        """Well names in filling order: A1, A2, ... A12, B1, ..."""
        return [
            f"{chr(ord('A') + row)}{column + 1}"
            for row in range(self.rows)
            for column in range(self.columns)
        ]

    def well_xy(self, name: str) -> tuple[float, float]:
        if name not in self.wells:
            raise DeckError(f"There is no well {name!r} on this plate.")
        row, column = ord(name[0]) - ord("A"), int(name[1:]) - 1
        return self.a1[0] + column * self.pitch, self.a1[1] - row * self.pitch

    def validate(self) -> None:
        missing = {*DYES, "rinse", "waste"} - set(self.cups)
        if missing:
            raise DeckError(f"The deck is missing these cups: {', '.join(sorted(missing))}")
        if not 1 <= self.rows <= 26 or self.columns < 1:
            raise DeckError("The plate needs 1 to 26 rows and at least 1 column.")
        for name in ("xy_speed", "z_speed", "plunger_speed", "ul_per_mm", "min_ul", "pitch"):
            if getattr(self, name) <= 0:
                raise DeckError(f"{name} must be more than zero.")
        if self.max_ul < 2 * self.min_ul:
            raise DeckError("max_ul must be at least twice min_ul.")
        if self.blowout_mm < 0 or self.settle_s < 0:
            raise DeckError("blowout_mm and settle_s can't be negative.")
        for name in ("aspirate_z", "waste_z", "dispense_z"):
            if getattr(self, name) >= self.travel_z:
                raise DeckError(f"{name} must be below the travel height ({self.travel_z} mm).")

        points = {f"cup {name}": xy for name, xy in self.cups.items()}
        points |= {f"well {name}": self.well_xy(name) for name in self.wells}
        for name, (x, y) in points.items():
            self._check(name, "x", x)
            self._check(name, "y", y)
        for name in ("travel_z", "aspirate_z", "waste_z", "dispense_z"):
            self._check(name, "z", getattr(self, name))

    def _check(self, name: str, axis: str, value: float) -> None:
        low, high = self.limits[axis]
        if not low <= value <= high:
            raise DeckError(f"{name}: {axis.upper()}={value} is outside {low} to {high} mm.")


def load_deck(path: str | Path) -> Deck:
    try:
        data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
        speeds, heights, pipette, plate = (
            data[name] for name in ("speeds", "heights", "pipette", "plate")
        )
        deck = Deck(
            calibrated=data.get("calibrated") is True,
            limits={axis: _pair(data["limits"][axis]) for axis in "xyz"},
            xy_speed=float(speeds["xy"]),
            z_speed=float(speeds["z"]),
            plunger_speed=float(speeds["plunger"]),
            travel_z=float(heights["travel"]),
            aspirate_z=float(heights["aspirate"]),
            waste_z=float(heights["waste"]),
            ul_per_mm=float(pipette["ul_per_mm"]),
            min_ul=float(pipette["min_ul"]),
            max_ul=float(pipette["max_ul"]),
            blowout_mm=float(pipette["blowout_mm"]),
            settle_s=float(pipette["settle_s"]),
            a1=_pair(plate["a1"]),
            pitch=float(plate["pitch"]),
            rows=int(plate["rows"]),
            columns=int(plate["columns"]),
            dispense_z=float(plate["dispense"]),
            cups={name: _pair(xy) for name, xy in data["cups"].items()},
        )
    except FileNotFoundError:
        raise DeckError(f"Deck file not found: {path}") from None
    except KeyError as error:
        raise DeckError(f"{path} is missing the setting {error}.") from None
    except (TypeError, ValueError) as error:
        raise DeckError(f"{path} has a bad value: {error}") from None
    deck.validate()
    return deck


def _pair(value) -> tuple[float, float]:
    first, second = value
    return float(first), float(second)
