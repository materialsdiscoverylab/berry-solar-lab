"""Read the color of a well. Colors are (red, green, blue), each from 0 to 1."""

from __future__ import annotations

import math
import random

Color = tuple[float, float, float]

# Invented absorbances for undiluted dyes. They give plausible colors, not real ones.
ABSORBANCE = {
    "red": (0.05, 1.10, 0.80),
    "yellow": (0.02, 0.15, 1.20),
    "blue": (1.20, 0.45, 0.05),
    "water": (0.0, 0.0, 0.0),
}


def mixed_color(volumes: dict[str, float]) -> Color:
    """Color of a mixture if each dye absorbs light independently (Beer-Lambert law)."""
    total = sum(volumes.values())
    if total <= 0:
        raise ValueError("The well is empty.")
    red, green, blue = (
        10 ** -sum(volume / total * ABSORBANCE[name][channel] for name, volume in volumes.items())
        for channel in range(3)
    )
    return red, green, blue


def color_distance(a: Color, b: Color) -> float:
    """0 is a perfect match. 1 is black against white."""
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b, strict=True)) / 3)


class SimulatedColorReader:
    def __init__(self, contents_of, noise: float = 0.01, seed: int | None = None):
        self._contents_of = contents_of
        self._noise = noise
        self._random = random.Random(seed)

    def read(self, well: str) -> Color:
        red, green, blue = (
            min(1.0, max(0.0, value + self._random.gauss(0, self._noise)))
            for value in mixed_color(self._contents_of(well))
        )
        return red, green, blue


class ManualColorReader:
    """Ask a person for the color, until a sensor is fitted to the printer."""

    def read(self, well: str) -> Color:
        while True:
            answer = input(f"Color of well {well} as red green blue, 0-255 (e.g. 200 80 60): ")
            try:
                return parse_rgb(answer.replace(",", " ").split())
            except ValueError as error:
                print(error)


def parse_rgb(values) -> Color:
    try:
        red, green, blue = (float(value) for value in values)
    except ValueError:
        raise ValueError("Enter three numbers, such as 200 80 60.") from None
    if not all(0 <= value <= 255 for value in (red, green, blue)):
        raise ValueError("Each number must be from 0 to 255.")
    return red / 255, green / 255, blue / 255
