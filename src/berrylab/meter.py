"""Read a cell through six load resistors, both ways.

The current backends are a person typing millivolts, a pretend meter, or automatic
meter software driving a pretend load board. The automatic path fills the same
Sweep record. Nothing here talks to a real meter, Pico, or resistor switch.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Protocol

# Planned warning, not a measured pass mark on real berry cells.
SWEEP_GAP_WARN = 0.05
# Estimate: values this small look like volts typed as millivolts.
VOLT_LIKE_MAX = 2.0


@dataclass(frozen=True)
class Sweep:
    """Millivolts in the same load order both ways, low resistance to high."""

    forward_mv: tuple[float, ...]
    reverse_mv: tuple[float, ...]


@dataclass(frozen=True)
class SweepScore:
    microwatts: float
    best_ohm: float
    reverse_best_ohm: float
    forward_microwatts: float
    reverse_microwatts: float
    sweep_gap: float


class Meter(Protocol):
    def read(self, electrode: str, loads_ohm: tuple[float, ...]) -> Sweep | None:
        """Forward and reverse millivolts, or None to skip this cell."""


class LoadReader(Protocol):
    """A board that can put one load across a cell and read millivolts.

    The only backend in this repo is a pretend board. A later real board could
    fill the same methods. None has been built.
    """

    def begin(self, electrode: str) -> None:
        """Get ready to read this cell."""

    def select(self, ohm: float) -> None:
        """Put this load resistor across the cell."""

    def millivolts(self) -> float | None:
        """Voltage across the selected load, in millivolts. None means skip."""

    def release(self) -> None:
        """Disconnect the loads after a sweep."""


def best_power(millivolts: Iterable[float], loads_ohm: Iterable[float]) -> tuple[float, float]:
    """Highest power in microwatts, and the resistor that gave it."""
    return max((mv * mv / ohm, ohm) for mv, ohm in zip(millivolts, loads_ohm, strict=True))


def score_sweep(sweep: Sweep, loads_ohm: tuple[float, ...]) -> SweepScore:
    """Score a cell from the average of the two best-power values."""
    forward, best_ohm = best_power(sweep.forward_mv, loads_ohm)
    reverse, reverse_best_ohm = best_power(sweep.reverse_mv, loads_ohm)
    average = (forward + reverse) / 2
    if average <= 0:
        gap = 0.0 if forward == reverse else 1.0
    else:
        gap = abs(forward - reverse) / average
    return SweepScore(
        microwatts=average,
        best_ohm=best_ohm,
        reverse_best_ohm=reverse_best_ohm,
        forward_microwatts=forward,
        reverse_microwatts=reverse,
        sweep_gap=gap,
    )


def parse_millivolts(text: str, count: int) -> list[float] | None:
    """Read one typed line. None means skip. Raises ValueError if the line is unusable."""
    words = text.replace(",", " ").split()
    if words == ["skip"]:
        return None
    try:
        values = [float(word) for word in words]
    except ValueError as error:
        raise ValueError(f"Enter {count} numbers from 0 to 1000, or skip.") from error
    if len(values) != count or any(value < 0 or value > 1000 for value in values):
        hint = " If one is negative, swap the meter leads." if any(v < 0 for v in values) else ""
        raise ValueError(f"Enter {count} numbers from 0 to 1000, or skip.{hint}")
    return values


def looks_like_volts(values: Iterable[float]) -> bool:
    values = list(values)
    return bool(values) and all(value <= VOLT_LIKE_MAX for value in values) and any(values)


def all_zero(values: Iterable[float]) -> bool:
    values = list(values)
    return bool(values) and all(value == 0 for value in values)


def generally_rises(values: Iterable[float]) -> bool:
    values = list(values)
    return all(later + 1e-9 >= earlier for earlier, later in zip(values, values[1:]))


def ohms_label(ohm: float) -> str:
    return f"{ohm / 1000:g}k" if ohm >= 1000 else f"{ohm:g}"


# Guessed hold after each load is selected. Not a measured settle time.
SETTLE_S = 1.5


class AutomaticMeter:
    """Sweep the six loads both ways through a LoadReader.

    There is no person to confirm a warning, so a bad line, zeros, volt-like
    numbers, or a planned 5% direction gap skips the cell. A line that does not
    generally rise is kept, because noise can break that pattern. This class
    does not talk to hardware.
    """

    def __init__(
        self,
        board: LoadReader,
        wait: Callable[[float], None] | None = None,
        say: Callable[[str], None] | None = None,
        settle_s: float = SETTLE_S,
    ):
        self._board = board
        self._wait = wait or (lambda seconds: None)
        self._say = say or (lambda text: None)
        self._settle_s = settle_s

    def read(self, electrode: str, loads_ohm: tuple[float, ...]) -> Sweep | None:
        self._say(
            f"\n>> Cell {electrode}. Automatic meter software is switching the loads. "
            "This path is for simulation. No real meter has been built."
        )
        try:
            self._board.begin(electrode)
            forward = self._sweep_line(loads_ohm)
            if forward is None:
                return None
            reverse_high_to_low = self._sweep_line(tuple(reversed(loads_ohm)))
            if reverse_high_to_low is None:
                return None
        finally:
            self._board.release()
        sweep = Sweep(tuple(forward), tuple(reversed(reverse_high_to_low)))
        score = score_sweep(sweep, loads_ohm)
        self._say(
            f"   Forward {score.forward_microwatts:.2f} uW, "
            f"reverse {score.reverse_microwatts:.2f} uW, "
            f"difference {score.sweep_gap:.1%}."
        )
        if score.sweep_gap > SWEEP_GAP_WARN:
            self._say(
                "   The two directions differ by more than the planned 5% warning. "
                "That 5% is not a measured pass mark. Skipping this cell."
            )
            return None
        return sweep

    def _sweep_line(self, loads_ohm: tuple[float, ...]) -> list[float] | None:
        values: list[float] = []
        for ohm in loads_ohm:
            self._board.select(ohm)
            self._wait(self._settle_s)
            reading = self._board.millivolts()
            if reading is None:
                self._say("   The load board asked to skip this cell.")
                return None
            if reading < 0 or reading > 1000:
                hint = " If one is negative, swap the meter leads." if reading < 0 else ""
                self._say(f"   A reading was outside 0 to 1000 mV.{hint} Skipping this cell.")
                return None
            values.append(reading)
        if looks_like_volts(values):
            self._say(
                "   Those numbers look like volts, not millivolts. Skipping this cell."
            )
            return None
        if all_zero(values):
            self._say("   Every reading is zero. Skipping this cell.")
            return None
        ordered = values if loads_ohm[0] <= loads_ohm[-1] else list(reversed(values))
        if not generally_rises(ordered):
            self._say(
                "   Voltage usually rises as the load rises. Noise can break that pattern."
            )
        return values


class MeterAtKeyboard:
    """Ask a person for both sweep directions. Automatic meter software can replace this."""

    def __init__(
        self,
        ask: Callable[[str], str] | None = None,
        say: Callable[[str], None] | None = None,
    ):
        self._ask = ask or input
        self._say = say or print

    def read(self, electrode: str, loads_ohm: tuple[float, ...]) -> Sweep | None:
        self._say(f"\n>> Cell {electrode}. Connect each resistor and let the reading settle.")
        forward = self._read_line(
            "Forward, low resistance to high",
            loads_ohm,
            rising=True,
        )
        if forward is None:
            return None
        reverse_high_to_low = self._read_line(
            "Reverse, high resistance to low",
            tuple(reversed(loads_ohm)),
            rising=False,
        )
        if reverse_high_to_low is None:
            return None
        sweep = Sweep(tuple(forward), tuple(reversed(reverse_high_to_low)))
        score = score_sweep(sweep, loads_ohm)
        self._say(
            f"   Forward {score.forward_microwatts:.2f} uW, "
            f"reverse {score.reverse_microwatts:.2f} uW, "
            f"difference {score.sweep_gap:.1%}."
        )
        if score.sweep_gap > SWEEP_GAP_WARN:
            self._say(
                "   The two directions differ by more than the planned 5% warning. "
                "That 5% is not a measured pass mark."
            )
            if not self._confirm("Keep this reading?"):
                return None
        return sweep

    def _read_line(
        self, title: str, loads_ohm: tuple[float, ...], *, rising: bool
    ) -> list[float] | None:
        labels = "  ".join(ohms_label(ohm) for ohm in loads_ohm)
        self._say(f"   {title}. Type the millivolts, or skip if something is wrong:")
        while True:
            try:
                values = parse_millivolts(self._ask("   " + labels + ": "), len(loads_ohm))
            except ValueError as error:
                self._say(f"   {error}")
                continue
            if values is None:
                return None
            if looks_like_volts(values):
                self._say(
                    "   Those numbers look like volts. Type millivolts, such as 200 instead of 0.20."
                )
                if not self._confirm("Keep these numbers anyway?"):
                    continue
            if all_zero(values):
                self._say("   Every reading is zero.")
                if not self._confirm("Keep the zeros?"):
                    continue
            ordered = values if rising else list(reversed(values))
            if not generally_rises(ordered):
                self._say(
                    "   Voltage usually rises as the load rises. Noise can break that pattern."
                )
                if not self._confirm("Keep this line?"):
                    continue
            return values

    def _confirm(self, question: str) -> bool:
        answer = self._ask(f"   {question} Type yes or no: ").strip().lower()
        return answer == "yes"
