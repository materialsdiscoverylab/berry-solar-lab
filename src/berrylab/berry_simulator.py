"""A pretend printer, deck, person and meter for the berry solar cell run.

It tracks every liquid from the G-code alone, and stops with an error if the commands
would crash the tip or contact, overfill a well or squeeze the spring too far. The solar
cell physics is INVENTED. It is only there to give the optimizer something to learn.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from berrylab.deck import INGREDIENTS, BerryDeck
from berrylab.meter import Sweep
from berrylab.simulator import SimulatedLink, SimulationError

LEFT_BEHIND_UL = 3.0  # liquid the tip can't reach
CLOSE_MM = 1.0

# Guesses for how long a person takes.
SECONDS_PER_TASK = 90
SECONDS_PER_READING = 60


@dataclass
class Vessel:
    xy: tuple[float, float]
    lowest: float  # the tip hits the bottom below this height
    draw_below: float  # the tip reaches the liquid at or below this height
    catch_below: float  # liquid pushed out at or below this height lands here
    capacity: float = math.inf
    endless: bool = False
    contents: dict[str, float] = field(default_factory=dict)
    drawn: float = 0.0

    @property
    def volume(self) -> float:
        return sum(self.contents.values())


class SimulatedBerryLink(SimulatedLink):
    def __init__(self, deck: BerryDeck):
        super().__init__(deck)
        self._deck: BerryDeck = deck
        self.person_seconds = 0.0
        self.tool = "tip"
        self._homed = False
        self._electrolyte_seen: dict[str, float] = {}
        self._stain_start: dict[str, float] = {}
        self.stains: dict[str, dict[str, float]] = {}  # recipe share and soak of each cell
        e = deck.electrodes
        self.vessels = {
            name: Vessel(xy, deck.aspirate_z, deck.aspirate_z, deck.waste_z, endless=name != "waste")
            for name, xy in deck.cups.items()
        }
        for name in deck.wells:
            self.vessels[name] = Vessel(
                deck.well_xy(name), e.mix_low, e.mix_low, deck.dispense_z, capacity=300
            )
        self.load_electrodes()

    def load_electrodes(self) -> None:
        e = self._deck.electrodes
        for name in self._deck.electrode_wells:
            self.vessels[name] = Vessel(
                self._deck.electrode_tip_xy(name), e.tip_low, e.tip_low, e.tip_high, capacity=130
            )
        self._electrolyte_seen.clear()
        self._stain_start.clear()
        self.stains.clear()

    def spend_person_time(self, seconds: float) -> None:
        self.seconds += seconds
        self.person_seconds += seconds

    @property
    def tip_is_empty(self) -> bool:
        return sum(self._tip.values()) < 1e-6

    def pressed_well(self) -> str | None:
        """The electrode the contact is touching, if any."""
        if self.tool != "contact":
            return None
        for name in self._deck.electrode_wells:
            head = self._deck.contact_head_xy(self._deck.electrode_xy(name))
            if math.dist(head, self._here()) <= CLOSE_MM:
                return name if self._position["Z"] <= self._deck.touch_z(name) else None
        return None

    def _here(self) -> tuple[float, float]:
        return self._position["X"], self._position["Y"]

    def _home(self, axes) -> None:
        if self.tool != "none":
            raise SimulationError("Homing with a tip or contact fitted would crash it.")
        super()._home(axes)
        self._homed = True

    def _move(self, values: dict[str, float]) -> None:
        clear = self._deck.contact.travel if self.tool == "contact" else self._deck.travel_z
        sideways = any(
            axis in values and abs(values[axis] - self._position[axis]) > 1e-6 for axis in "XY"
        )
        # While homing or just after it, the deck is empty and no tool is fitted.
        if self._homed and self.tool != "none" and sideways and self._position["Z"] < clear:
            raise SimulationError(f"Sideways move at Z={self._position['Z']}, below {clear}.")
        for axis in "XYZ":
            low, high = self._deck.limits[axis.lower()]
            if not low <= values.get(axis, low) <= high:
                raise SimulationError(f"{axis}={values[axis]} is off the machine.")
        if self.tool == "contact" and "E" in values:
            raise SimulationError("The plunger moved while the contact was fitted.")
        super()._move(values)
        if self.tool == "tip" and self._position["Z"] < clear:
            vessel = self._vessel_here()
            if vessel is None:
                raise SimulationError(f"The tip went down over nothing at {self._here()}.")
            if self._position["Z"] < self.vessels[vessel].lowest - 1e-6:
                raise SimulationError(f"The tip hit the bottom of {vessel}.")
        if self.tool == "contact" and self._position["Z"] < clear:
            self._check_contact()

    def _check_contact(self) -> None:
        z = self._position["Z"]
        rinse = self._deck.contact_head_xy(self._deck.cups["contact_rinse"])
        if math.dist(rinse, self._here()) <= CLOSE_MM:
            if z < self._deck.contact.dip - 1e-6:
                raise SimulationError("The contact hit the bottom of its rinse cup.")
            return
        for name in self._deck.electrode_wells:
            head = self._deck.contact_head_xy(self._deck.electrode_xy(name))
            if math.dist(head, self._here()) <= CLOSE_MM:
                squeeze = self._deck.touch_z(name) - z
                force = squeeze * self._deck.contact.spring_n_per_mm
                if force > self._deck.contact.max_force_n + 1e-6:
                    raise SimulationError(f"The contact pressed {name} with {force:.2f} N.")
                return
        raise SimulationError(f"The contact went down over nothing at {self._here()}.")

    def _vessel_here(self) -> str | None:
        for name, vessel in self.vessels.items():
            if math.dist(vessel.xy, self._here()) <= CLOSE_MM:
                return name
        return None

    def _draw_in(self, volume: float) -> None:
        name = self._vessel_here()
        if name is None or self._position["Z"] > self.vessels[name].draw_below + 1e-6:
            return  # drawing air
        vessel = self.vessels[name]
        if vessel.endless:
            vessel.drawn += volume
            self._tip[name] = self._tip.get(name, 0) + volume
            return
        taken = min(volume, max(0.0, vessel.volume - LEFT_BEHIND_UL))
        if taken <= 0:
            return
        share = taken / vessel.volume
        for liquid, amount in vessel.contents.items():
            self._tip[liquid] = self._tip.get(liquid, 0) + amount * share
        vessel.contents = {liquid: amount * (1 - share) for liquid, amount in vessel.contents.items()}
        self._watch_stain(name)

    def _push_out(self, volume: float) -> None:
        held = sum(self._tip.values())
        if held <= 1e-9:
            return
        name = self._vessel_here()
        if name is None or self._position["Z"] > self.vessels[name].catch_below + 1e-6:
            raise SimulationError(f"Liquid was dropped outside a well at {self._here()}.")
        vessel, share = self.vessels[name], min(1.0, volume / held)
        if name in self._deck.cups and name != "waste":
            raise SimulationError(f"Liquid was pushed into the {name} cup.")
        for liquid, amount in self._tip.items():
            vessel.contents[liquid] = vessel.contents.get(liquid, 0) + amount * share
        self._tip = {} if share == 1 else {k: v * (1 - share) for k, v in self._tip.items()}
        if vessel.volume > vessel.capacity:
            raise SimulationError(f"{name} overflowed with {vessel.volume:.0f} microliters.")
        self._watch_stain(name)

    def _watch_stain(self, name: str) -> None:
        """Time how long each electrode sits under dye."""
        if name not in self._deck.electrode_wells:
            return
        contents = self.vessels[name].contents
        dye = contents.get("raspberry", 0) + contents.get("beet", 0)
        if dye > 10 and name not in self._stain_start:
            self._stain_start[name] = self.seconds
            total = sum(contents.get(liquid, 0) for liquid in INGREDIENTS)
            self.stains[name] = {
                liquid: contents.get(liquid, 0) / total for liquid in INGREDIENTS
            }
        elif dye <= 10 and name in self._stain_start and "minutes" not in self.stains[name]:
            self.stains[name]["minutes"] = (self.seconds - self._stain_start[name]) / 60


class SimulatedPerson:
    """Does each job at once, and takes a guessed amount of time over it."""

    def __init__(self, link: SimulatedBerryLink):
        self._link = link

    def ask(self, step: str, message: str) -> None:
        self._link.spend_person_time(SECONDS_PER_TASK)
        if step == "clear for homing":
            self._link.tool = "none"
        elif step == "load":
            self._link.load_electrodes()
            self._link.tool = "tip"
        elif step == "fit contact":
            if not self._link.tip_is_empty:
                raise SimulationError("The tip was taken off with liquid still in it.")
            self._link.tool = "contact"
        elif step == "remove contact":
            self._link.tool = "none"
        else:
            raise SimulationError(f"The pretend person doesn't know how to {step!r}.")


def invented_line(
    power: float, loads_ohm: tuple[float, ...], noise: random.Random, spread: float
) -> list[float]:
    """Made-up millivolts for one sweep direction. This is not a measured cell."""
    noisy = power * max(0.1, noise.gauss(1, spread))
    # Treat the cell as a 300 mV battery with a series resistor that sets its best power.
    volts = 0.3
    inside = volts**2 / 4 / (noisy * 1e-6)
    return [round(1000 * volts * ohm / (ohm + inside), 1) for ohm in loads_ohm]


def invented_millivolts(power: float, ohm: float) -> float:
    """Made-up millivolts for one load at a fixed invented power."""
    volts = 0.3
    inside = volts**2 / 4 / (power * 1e-6)
    return round(1000 * volts * ohm / (ohm + inside), 1)


def _invented_cell_power(link: SimulatedBerryLink, deck: BerryDeck, electrode: str) -> float | None:
    well = link.vessels[electrode].contents
    stain = link.stains.get(electrode, {})
    if well.get("electrolyte", 0) < 20 or "minutes" not in stain:
        return None
    other = deck.process.mix_ul - deck.process.dye_ul
    acid = stain["acid"] * deck.process.mix_ul / other
    beet = stain["beet"] / (stain["beet"] + stain["raspberry"])
    return invented_power(acid, beet, stain["minutes"])


class SimulatedMeter:
    def __init__(self, link: SimulatedBerryLink, deck: BerryDeck, seed=None, noise: float = 0.12):
        self._link = link
        self._deck = deck
        self._random = random.Random(seed)
        self._noise = noise

    def read(self, electrode: str, loads_ohm: tuple[float, ...]) -> Sweep:
        # Guessed person time for one direction. Reverse-sweep time is unmeasured;
        # the second wait uses the same guess and is not a measured result.
        self._link.spend_person_time(SECONDS_PER_READING)
        self._link.spend_person_time(SECONDS_PER_READING)
        if self._link.pressed_well() != electrode:
            raise SimulationError(f"The meter was read without the contact on {electrode}.")
        power = _invented_cell_power(self._link, self._deck, electrode)
        if power is None:
            zeros = tuple(0.0 for _ in loads_ohm)
            return Sweep(zeros, zeros)
        forward = invented_line(power, loads_ohm, self._random, self._noise)
        reverse = invented_line(power, loads_ohm, self._random, self._noise)
        return Sweep(tuple(forward), tuple(reverse))


class SimulatedLoadBoard:
    """Pretend resistor switch and voltage reader. Every reading is INVENTED.

    No Pico, resistor switch, or real meter has been built or measured.
    """

    def __init__(
        self,
        link: SimulatedBerryLink,
        deck: BerryDeck,
        seed=None,
        noise: float = 0.12,
        skip_electrodes: set[str] | None = None,
    ):
        self._link = link
        self._deck = deck
        self._random = random.Random(seed)
        self._noise = noise
        self._skip = skip_electrodes or set()
        self._electrode: str | None = None
        self._ohm: float | None = None
        self._power: float | None = None

    def begin(self, electrode: str) -> None:
        if self._link.pressed_well() != electrode:
            raise SimulationError(f"The meter was read without the contact on {electrode}.")
        self._electrode = electrode
        self._ohm = None
        power = _invented_cell_power(self._link, self._deck, electrode)
        # One invented power per cell, so both directions agree. This is not a
        # model of real meter noise or real hysteresis.
        self._power = None if power is None else power * max(0.1, self._random.gauss(1, self._noise))

    def select(self, ohm: float) -> None:
        if self._electrode is None:
            raise SimulationError("The pretend load board was asked to switch before a cell began.")
        if self._link.pressed_well() != self._electrode:
            raise SimulationError(
                f"The meter was read without the contact on {self._electrode}."
            )
        self._ohm = ohm

    def millivolts(self) -> float | None:
        if self._electrode is None or self._ohm is None:
            raise SimulationError("The pretend load board was read before a load was selected.")
        if self._electrode in self._skip:
            return None
        if self._power is None:
            return 0.0
        return invented_millivolts(self._power, self._ohm)

    def release(self) -> None:
        self._electrode = None
        self._ohm = None
        self._power = None


def invented_power(acid: float, beet: float, minutes: float) -> float:
    """Made-up best power in microwatts. It peaks at acid 0.8, beet 0.3 and long soaks."""
    return (
        6
        * math.exp(-(((acid - 0.8) / 0.45) ** 2))
        * math.exp(-(((beet - 0.3) / 0.35) ** 2))
        * (1 - math.exp(-minutes / 8))
    )
