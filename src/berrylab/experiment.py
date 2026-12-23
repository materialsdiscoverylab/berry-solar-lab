"""The closed loop: choose a recipe, mix it, read its color, learn, repeat."""

from __future__ import annotations

import csv
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from berrylab import DYES
from berrylab.color import Color, color_distance
from berrylab.deck import Deck
from berrylab.pipette import Pipette, plan_volumes


@dataclass(frozen=True)
class Result:
    run: int
    well: str
    volumes: dict[str, float]
    color: Color
    score: float


def match_color(
    *,
    deck: Deck,
    pipette: Pipette,
    reader,
    optimizer,
    target: Color,
    runs: int,
    first_well: str = "A1",
    total_ul: float = 150,
    on_result: Callable[[Result], None] = lambda result: None,
) -> list[Result]:
    if first_well not in deck.wells:
        raise ValueError(f"There is no well {first_well!r} on this plate.")
    wells = deck.wells[deck.wells.index(first_well) :]
    if not 1 <= runs <= len(wells):
        raise ValueError(f"Choose 1 to {len(wells)} runs when starting at well {first_well}.")
    results = []
    for number, well in enumerate(wells[:runs], start=1):
        volumes = plan_volumes(optimizer.suggest(), total_ul, deck.min_ul)
        pipette.mix_into(well, volumes)
        color = reader.read(well)
        result = Result(number, well, volumes, color, color_distance(color, target))
        # Report what was really mixed, not the unrounded suggestion.
        optimizer.tell({name: volumes[name] / total_ul for name in DYES}, result.score)
        results.append(result)
        on_result(result)
    return results


class ResultsFile:
    """Save each result as soon as it exists, so a stopped run keeps its data."""

    def __init__(self, path: str | Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = path.open("x", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        dyes = [f"{name}_ul" for name in DYES]
        self._writer.writerow(["run", "well", *dyes, "r", "g", "b", "score"])
        self._file.flush()

    def add(self, result: Result) -> None:
        self._writer.writerow(
            [result.run, result.well]
            + [f"{result.volumes[name]:g}" for name in DYES]
            + [f"{value:.4f}" for value in (*result.color, result.score)]
        )
        self._file.flush()

    def close(self) -> None:
        self._file.close()
