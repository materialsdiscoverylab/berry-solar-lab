"""The deck: where the cups and wells are, and how high the tip must be."""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path
from typing import ClassVar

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
    slide_steps_per_mm: float
    slide_reverse: bool
    slide_travel_mm: float
    a1: tuple[float, float]
    pitch: float
    rows: int
    columns: int
    dispense_z: float
    cups: dict[str, tuple[float, float]]

    required_cups: ClassVar[tuple[str, ...]] = (*DYES, "rinse", "waste")

    @property
    def deepest_press_mm(self) -> float:
        """How far the slide goes for a full stroke, including the blowout."""
        return self.max_ul / self.ul_per_mm + self.blowout_mm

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
        missing = set(self.required_cups) - set(self.cups)
        if missing:
            raise DeckError(f"The deck is missing these cups: {', '.join(sorted(missing))}")
        if not 1 <= self.rows <= 26 or self.columns < 1:
            raise DeckError("The plate needs 1 to 26 rows and at least 1 column.")
        for name in ("xy_speed", "z_speed", "plunger_speed", "ul_per_mm", "min_ul", "pitch"):
            if getattr(self, name) <= 0:
                raise DeckError(f"{name} must be more than zero.")
        if self.max_ul < 2 * self.min_ul:
            raise DeckError("max_ul must be at least twice min_ul.")
        if not 20 <= self.slide_steps_per_mm <= 6400:
            raise DeckError("slide steps_per_mm should be 3200 divided by the screw's lead in mm.")
        if self.deepest_press_mm > self.slide_travel_mm + 1e-9:
            raise DeckError(
                f"A full stroke needs {self.deepest_press_mm:.1f} mm of slide travel, but "
                f"travel_mm is {self.slide_travel_mm:g}."
            )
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


INGREDIENTS = ("raspberry", "beet", "acid", "water")

# Above this, assume a wrong number in the deck file. It is a cautious guess, not a tested
# limit. The Z motor could push far harder, so the spring is what keeps the force low.
MOST_FORCE_N = 2.0


@dataclass(frozen=True)
class Electrodes:
    first: tuple[float, float]
    pitch: float
    rows: int
    columns: int
    film: float
    well: float
    tip_offset: float
    tip_low: float
    tip_high: float
    mix_low: float


@dataclass(frozen=True)
class Contact:
    offset: tuple[float, float]
    travel: float
    touch: tuple[float, ...]
    press: float
    spring_travel: float
    spring_n_per_mm: float
    max_force_n: float
    dip: float
    hold_s: float

    @property
    def force_n(self) -> float:
        return self.press * self.spring_n_per_mm


@dataclass(frozen=True)
class Process:
    mix_ul: float
    dye_ul: float
    stain_ul: float
    wash_ul: float
    washes: int
    electrolyte_ul: float
    dry_s: float
    slot_s: float
    soak_min: tuple[float, float]
    reference: dict[str, float]
    loads_ohm: tuple[float, ...]
    park: tuple[float, float, float]


@dataclass(frozen=True)
class BerryDeck(Deck):
    """A deck that also has the electrode tray and the carbon contact."""

    electrodes: Electrodes
    contact: Contact
    process: Process

    required_cups: ClassVar[tuple[str, ...]] = (
        *INGREDIENTS,
        "rinse",
        "waste",
        "alcohol",
        "electrolyte",
        "contact_rinse",
    )

    @property
    def electrode_wells(self) -> list[str]:
        return [f"E{n + 1}" for n in range(self.electrodes.rows * self.electrodes.columns)]

    def electrode_xy(self, name: str) -> tuple[float, float]:
        """Center of an electrode well."""
        if name not in self.electrode_wells:
            raise DeckError(f"There is no electrode well {name!r}.")
        row, column = divmod(int(name[1:]) - 1, self.electrodes.columns)
        x, y = self.electrodes.first
        return x + column * self.electrodes.pitch, y - row * self.electrodes.pitch

    def electrode_tip_xy(self, name: str) -> tuple[float, float]:
        """Where the pipette tip goes: inside the well, beside the film."""
        x, y = self.electrode_xy(name)
        return x + self.electrodes.tip_offset, y

    def contact_head_xy(self, xy: tuple[float, float]) -> tuple[float, float]:
        """Where the printer must go to put the contact at xy."""
        return xy[0] - self.contact.offset[0], xy[1] - self.contact.offset[1]

    def touch_z(self, name: str) -> float:
        return self.contact.touch[self.electrode_wells.index(name)]

    def validate(self) -> None:
        super().validate()
        e, c, p = self.electrodes, self.contact, self.process
        if e.rows < 1 or e.columns < 1:
            raise DeckError("The electrode tray needs at least one well.")
        if not e.film / 2 + 0.5 <= e.tip_offset <= e.well / 2 - 0.5:
            raise DeckError("tip_offset must put the tip between the film and the well's wall.")
        if not e.tip_low < e.tip_high < self.travel_z or not e.mix_low < self.dispense_z:
            raise DeckError("Tip heights must go up in this order: low, high, travel.")

        if len(c.touch) != len(self.electrode_wells):
            raise DeckError(f"contact touch needs {len(self.electrode_wells)} heights, one per well.")
        if max(*c.touch, c.dip) + 2 > c.travel:
            raise DeckError("The contact's travel height must be at least 2 mm above its low ones.")
        if min(c.press, c.spring_n_per_mm, c.max_force_n) <= 0 or c.hold_s < 0:
            raise DeckError("Contact press, stiffness and force must be more than zero.")
        if c.press >= c.spring_travel:
            raise DeckError("press must be less than spring_travel, or the spring closes fully.")
        if c.max_force_n > MOST_FORCE_N:
            raise DeckError(f"max_force_n can't be more than {MOST_FORCE_N} newtons.")
        if not c.force_n <= c.max_force_n + 1e-9:
            raise DeckError(
                f"The contact would press with {c.force_n:.2f} N. The limit is {c.max_force_n} N."
            )

        if p.dye_ul >= p.mix_ul or p.mix_ul - p.dye_ul < 2 * self.min_ul:
            raise DeckError(f"Leave at least {2 * self.min_ul} microliters for acid and water.")
        if p.stain_ul >= p.mix_ul:
            raise DeckError("stain_ul must be less than mix_ul.")
        for name in ("stain_ul", "wash_ul", "electrolyte_ul"):
            if not self.min_ul <= getattr(p, name) <= self.max_ul:
                raise DeckError(f"{name} must fit in one pipette stroke.")
        if p.washes < 1 or p.slot_s <= 0 or p.dry_s < 0:
            raise DeckError("washes, slot_s and dry_s must be positive.")
        if not 0 < p.soak_min[0] < p.soak_min[1]:
            raise DeckError("soak_min must be a shorter time, then a longer one.")
        if set(p.reference) != {"acid", "beet", "soak"}:
            raise DeckError("The reference recipe needs acid, beet and soak.")
        if not all(0 <= p.reference[name] <= 1 for name in ("acid", "beet")):
            raise DeckError("Reference acid and beet must be from 0 to 1.")
        if not p.soak_min[0] <= p.reference["soak"] <= p.soak_min[1]:
            raise DeckError("The reference soak must be within soak_min.")
        if not p.loads_ohm or min(p.loads_ohm) <= 0:
            raise DeckError("loads_ohm needs at least one resistor.")
        if p.park[2] < max(self.travel_z, c.travel):
            raise DeckError("The park height must be at or above both travel heights.")

        points = {f"well {name}": self.electrode_tip_xy(name) for name in self.electrode_wells}
        for name in self.electrode_wells:
            points[f"contact at {name}"] = self.contact_head_xy(self.electrode_xy(name))
        points["contact rinse"] = self.contact_head_xy(self.cups["contact_rinse"])
        points["park"] = p.park[:2]
        for name, (x, y) in points.items():
            self._check(name, "x", x)
            self._check(name, "y", y)
        heights = [e.tip_low, e.tip_high, e.mix_low, c.travel, c.dip, p.park[2]]
        for z in (*heights, *(touch - c.press for touch in c.touch)):
            self._check("height", "z", z)


# Placeholder numbers from config/berry-deck.example.toml. A real machine will not
# match this whole set. Flipping calibrated = true on a copy is not a measurement.
_PLACEHOLDER_BERRY = {
    "a1": (50.0, 110.0),
    "travel_z": 35.0,
    "aspirate_z": 15.0,
    "cups": {
        "raspberry": (180.0, 30.0),
        "beet": (180.0, 65.0),
        "acid": (180.0, 100.0),
        "water": (180.0, 135.0),
        "rinse": (180.0, 170.0),
        "waste": (207.0, 30.0),
        "alcohol": (207.0, 65.0),
        "electrolyte": (207.0, 100.0),
        "contact_rinse": (207.0, 135.0),
    },
    "first": (50.0, 180.0),
    "touch": (20.0, 20.0, 20.0, 20.0, 20.0, 20.0, 20.0, 20.0),
    "offset": (30.0, 0.0),
    "press": 2.0,
    "spring_n_per_mm": 0.2,
    "park": (110.0, 215.0, 80.0),
}


def still_placeholder_berry_deck(deck: BerryDeck) -> bool:
    """True if the measured positions still match the example file."""
    expected = _PLACEHOLDER_BERRY
    return (
        deck.a1 == expected["a1"]
        and deck.travel_z == expected["travel_z"]
        and deck.aspirate_z == expected["aspirate_z"]
        and deck.cups == expected["cups"]
        and deck.electrodes.first == expected["first"]
        and deck.contact.touch == expected["touch"]
        and deck.contact.offset == expected["offset"]
        and deck.contact.press == expected["press"]
        and deck.contact.spring_n_per_mm == expected["spring_n_per_mm"]
        and deck.process.park == expected["park"]
    )


def load_deck(path: str | Path) -> Deck:
    """Load a color-mixing deck, or a BerryDeck if the file describes an electrode tray."""
    try:
        data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
        _require_real_numbers(data)
        speeds, heights, pipette, slide, plate = (
            data[name] for name in ("speeds", "heights", "pipette", "slide", "plate")
        )
        if not isinstance(slide["reverse"], bool):
            raise ValueError("slide reverse must be true or false")
        settings = dict(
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
            slide_steps_per_mm=float(slide["steps_per_mm"]),
            slide_reverse=slide["reverse"],
            slide_travel_mm=float(slide["travel_mm"]),
            a1=_pair(plate["a1"]),
            pitch=float(plate["pitch"]),
            rows=int(plate["rows"]),
            columns=int(plate["columns"]),
            dispense_z=float(plate["dispense"]),
            cups={name: _pair(xy) for name, xy in data["cups"].items()},
        )
        if "electrodes" in data:
            deck = BerryDeck(
                **settings,
                electrodes=_section(Electrodes, data["electrodes"]),
                contact=_section(Contact, data["contact"]),
                process=_section(Process, data["process"]),
            )
        else:
            deck = Deck(**settings)
    except FileNotFoundError:
        raise DeckError(f"Deck file not found: {path}") from None
    except KeyError as error:
        raise DeckError(f"{path} is missing the setting {error}.") from None
    except (TypeError, ValueError) as error:
        raise DeckError(f"{path} has a bad value: {error}") from None
    deck.validate()
    return deck


def _require_real_numbers(value) -> None:
    """TOML allows nan and inf, which would slip past the limits."""
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            _require_real_numbers(item)
    elif isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{value} isn't a number")


def _section(kind, data: dict):
    """Build one nested section, turning whole numbers into floats and lists into tuples."""
    unknown = set(data) - {field.name for field in fields(kind)}
    if unknown:
        raise ValueError(f"unknown setting {', '.join(sorted(unknown))}")
    values = {}
    for field in fields(kind):
        value = data[field.name]
        if field.type == "int":
            values[field.name] = int(value)
        elif field.type == "float":
            values[field.name] = float(value)
        elif field.type.startswith("tuple"):
            values[field.name] = tuple(float(item) for item in value)
            wanted = field.type.count("float")
            if "..." not in field.type and len(value) != wanted:
                raise ValueError(f"{field.name} needs {wanted} numbers")
        else:
            values[field.name] = {name: float(item) for name, item in value.items()}
    return kind(**values)


def _pair(value) -> tuple[float, float]:
    first, second = value
    return float(first), float(second)
