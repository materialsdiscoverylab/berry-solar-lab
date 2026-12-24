"""Choose the next recipe. Call suggest(), run it, then report the score with tell().

Lower scores are better. NarrowingSearch is deliberately simple, so that a class can
read it. The plan is to add Ax (https://ax.dev) behind the same two methods.
"""

from __future__ import annotations

import random

from statistics import mean

from berrylab import DYES

Recipe = dict[str, float]


class RandomSearch:
    """Try recipes at random. This is the baseline a smarter method has to beat."""

    def __init__(self, seed: int | None = None):
        self._random = random.Random(seed)

    def suggest(self) -> Recipe:
        # Normalized exponential draws are spread evenly over all possible mixtures.
        amounts = [self._random.expovariate(1) for _ in DYES]
        return {name: amount / sum(amounts) for name, amount in zip(DYES, amounts, strict=True)}

    def tell(self, recipe: Recipe, score: float) -> None:
        pass


class NarrowingSearch(RandomSearch):
    """Start at random, then try smaller and smaller changes to the best recipe."""

    def __init__(self, seed: int | None = None, explore: int = 5, step: float = 0.15):
        super().__init__(seed)
        self._explore = explore
        self._step = step
        self._runs = 0
        self._best: tuple[float, Recipe] | None = None

    def suggest(self) -> Recipe:
        if self._best is None or self._runs < self._explore:
            return super().suggest()
        step = self._step * 0.9 ** (self._runs - self._explore)
        amounts = {
            name: max(0.0, value + self._random.gauss(0, step))
            for name, value in self._best[1].items()
        }
        total = sum(amounts.values())
        if total == 0:
            return super().suggest()
        return {name: amount / total for name, amount in amounts.items()}

    def tell(self, recipe: Recipe, score: float) -> None:
        self._runs += 1
        if self._best is None or score < self._best[0]:
            self._best = (score, recipe)


class KnobSearch:
    """The same narrowing idea for separate knobs that each run from 0 to 1.

    It remembers every score for a recipe and compares averages, so one lucky reading
    counts for less once that recipe is repeated.
    """

    def __init__(self, names, seed: int | None = None, explore: int = 5, step: float = 0.25):
        self._names = tuple(names)
        self._random = random.Random(seed)
        self._explore = explore
        self._step = step
        self._scores: dict[tuple[float, ...], list[float]] = {}

    def suggest(self) -> Recipe:
        best = self.best()
        tried = len(self._scores)
        if best is None or tried < self._explore:
            return {name: self._random.random() for name in self._names}
        step = max(0.05, self._step * 0.9 ** (tried - self._explore))
        return {
            name: min(1.0, max(0.0, value + self._random.gauss(0, step)))
            for name, value in best.items()
        }

    def tell(self, recipe: Recipe, score: float) -> None:
        key = tuple(round(recipe[name], 4) for name in self._names)
        self._scores.setdefault(key, []).append(score)

    def best(self) -> Recipe | None:
        if not self._scores:
            return None
        key = min(self._scores, key=lambda key: mean(self._scores[key]))
        return dict(zip(self._names, key, strict=True))
