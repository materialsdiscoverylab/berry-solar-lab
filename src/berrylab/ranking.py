"""Score a hand ranking of clipped cells against open wells.

This only reads tables a person supplies. It does not invent missing cells, and
it does not claim the ranking check has been done.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from statistics import median


class RankingError(ValueError):
    """The ranking tables are missing cells or cannot be scored."""


def load_ranking_table(path: str | Path) -> dict[str, list[float]]:
    """Read dye, repeat, microwatts. Every dye needs at least one finite power."""
    dyes: dict[str, list[float]] = defaultdict(list)
    try:
        with open(path, newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
    except OSError as error:
        raise RankingError(f"Could not read {path}: {error}") from None
    if not rows:
        raise RankingError(f"{path} has no ranking rows.")
    for row in rows:
        try:
            dye = row["dye"].strip()
            power = float(row["microwatts"])
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise RankingError(f"{path} isn't a ranking table: {error}") from None
        if not dye:
            raise RankingError(f"{path} has a row with no dye name.")
        if power != power or power in (float("inf"), float("-inf")):
            raise RankingError(f"{path} has a power that isn't a number.")
        dyes[dye].append(power)
    return dict(dyes)


def rank_dyes(powers: dict[str, list[float]]) -> list[str]:
    """Highest median power first. Ties keep the dye name order."""
    if not powers:
        raise RankingError("There are no dyes to rank.")
    return sorted(powers, key=lambda dye: (-median(powers[dye]), dye))


def compare_rankings(
    clipped: dict[str, list[float]], open_well: dict[str, list[float]]
) -> tuple[list[str], list[str], bool]:
    """Return both rankings and whether the dye order is the same."""
    if set(clipped) != set(open_well):
        missing = sorted(set(clipped) ^ set(open_well))
        raise RankingError(
            "The two tables don't name the same dyes: " + ", ".join(missing)
        )
    clipped_rank = rank_dyes(clipped)
    open_rank = rank_dyes(open_well)
    return clipped_rank, open_rank, clipped_rank == open_rank
