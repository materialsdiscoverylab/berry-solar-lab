"""Talk to an Ender 3 (Marlin firmware) over USB, with safety limits.

Every move is checked before it is sent. The printer must be homed first, targets
must be inside the limits, and sideways moves are refused while the tip is low.

The carbon contact has stricter rules. While it is fitted, the plunger can't move, and
the head can only go low through press_contact() and dip_contact(). Those check that the
contact is over the right place and go down slowly.
"""

from __future__ import annotations

import math
import re
import time
from typing import Protocol

from berrylab.deck import BerryDeck

HEATER_COMMANDS = {"M104", "M109", "M140", "M190", "M303", "M141", "M191"}


class PrinterError(RuntimeError):
    """The printer reported a problem or stopped answering."""


class UnsafeMove(ValueError):
    """The move was refused before anything was sent."""


class Link(Protocol):
    def write_line(self, line: str) -> None: ...

    def read_line(self) -> str:
        """Return one line, or "" if nothing arrived within about a second."""


class SerialLink:
    def __init__(self, port: str, baud: int = 115200):
        import serial

        try:
            self._serial = serial.Serial(port, baud, timeout=1, write_timeout=5)
        except serial.SerialException as error:
            raise PrinterError(f"Could not open {port}: {error}") from None
        # Opening the port restarts some boards, which then print a banner.
        time.sleep(3)
        self._serial.reset_input_buffer()

    def write_line(self, line: str) -> None:
        self._serial.write((line + "\n").encode("ascii"))

    def read_line(self) -> str:
        return self._serial.readline().decode("ascii", errors="replace").strip()

    def close(self) -> None:
        self._serial.close()


class Printer:
    def __init__(self, link: Link, deck, silence_timeout: float = 60):
        self._link = link
        self._deck = deck
        self._silence_timeout = silence_timeout
        self.homed = False
        self.contact_fitted = False
        self.x = self.y = self.z = 0.0
        self.plunger = 0.0  # mm pressed, once zeroed
        self._plunger_zeroed = False

    @property
    def travel_z(self) -> float:
        """Lowest height at which sideways moves are allowed."""
        return self._deck.contact.travel if self.contact_fitted else self._deck.travel_z

    def send(self, command: str) -> list[str]:
        """Send one command, wait for "ok", and return the lines before it."""
        code = command.split()[0].upper()
        if code in HEATER_COMMANDS and not re.fullmatch(r"M1[04]\d S0", command):
            raise UnsafeMove(f"Refusing {command!r}: this machine must never heat.")
        self._link.write_line(command)
        lines: list[str] = []
        last_heard = time.monotonic()
        while True:
            line = self._link.read_line()
            if not line:
                if time.monotonic() - last_heard > self._silence_timeout:
                    self.homed = False
                    raise PrinterError(f"No answer from the printer after {command!r}.")
                continue
            last_heard = time.monotonic()
            if line.startswith("ok"):
                return [*lines, line]
            if line.startswith(("Resend", "!!")) or any(
                problem in line.lower() for problem in ("error:", "extrusion prevented")
            ):
                self.homed = False
                raise PrinterError(f"The printer reported: {line}")
            if line == "start":
                self.homed = False
                raise PrinterError("The printer restarted. Check its power and USB cable.")
            lines.append(line)

    def firmware(self) -> str:
        return "\n".join(self.send("M115"))

    def endstops(self) -> str:
        return "\n".join(self.send("M119"))

    def temperatures(self) -> dict[str, float]:
        """Nozzle ("T") and bed ("B") sensor readings in Celsius."""
        reply = " ".join(self.send("M105"))
        found = {name: re.search(rf"\b{name}:\s*(-?\d+(?:\.\d+)?)", reply) for name in "TB"}
        if not all(found.values()):
            raise PrinterError(f"Could not read the temperatures from: {reply}")
        return {name: float(match.group(1)) for name, match in found.items()}

    def prepare(self) -> None:
        """Set units, turn heaters off and set up the plunger slide.

        None of this is saved in the printer. Turning it off and on brings back its own
        settings, so it can still print normally.
        """
        for command in (
            "G21",  # millimeters
            "G90",  # absolute positions
            "M82",  # absolute extruder positions
            "M104 S0",
            "M140 S0",
            "M302 P1",  # the extruder output drives the plunger slide, not plastic
            f"M92 E{self._deck.slide_steps_per_mm:g}",  # steps per mm of slide travel
            "M204 R50",  # a screw needs gentler starts than a filament motor
            "M205 E1",
            "M84 S0",  # keep motors on while idle, or the position is lost
        ):
            self.send(command)

    def home(self) -> None:
        self.homed = False
        self.send("G28")
        self.send("M400")
        self.x, self.y, self.z = self._ask_position()
        self.homed = True
        self.lift()

    def _ask_position(self) -> tuple[float, float, float]:
        reply = " ".join(self.send("M114"))
        found = [re.search(rf"\b{axis}:\s*(-?\d+(?:\.\d+)?)", reply) for axis in "XYZ"]
        if not all(found):
            raise PrinterError(f"Could not read the position from: {reply}")
        x, y, z = (float(match.group(1)) for match in found)
        return x, y, z

    def lift(self) -> None:
        """Raise the tip to travel height. Never lowers it."""
        if self.z < self.travel_z:
            self._go_to_z(self.travel_z, self._deck.z_speed)

    def move_z(self, z: float) -> None:
        if self.contact_fitted and z < self.travel_z:
            raise UnsafeMove("The contact is fitted. Only press or dip it to go this low.")
        self._go_to_z(z, self._deck.z_speed)

    def _go_to_z(self, z: float, speed: float) -> None:
        self._check_target("z", z)
        self._run(f"G1 Z{z:.2f} F{speed * 60:.0f}")
        self.z = z

    def move_xy(self, x: float, y: float) -> None:
        self._check_target("x", x)
        self._check_target("y", y)
        if self.z < self.travel_z:
            raise UnsafeMove(
                f"Tip is at {self.z} mm. Lift to {self.travel_z} mm before moving sideways."
            )
        self._run(f"G1 X{x:.2f} Y{y:.2f} F{self._deck.xy_speed * 60:.0f}")
        self.x, self.y = x, y

    def nudge(self, axis: str, distance: float) -> None:
        """Small manual move for measuring positions. Works at any height."""
        if axis not in ("x", "y", "z") or not math.isfinite(distance) or abs(distance) > 10:
            raise UnsafeMove("Nudge x, y or z by at most 10 mm at a time.")
        if self.contact_fitted and axis == "z" and distance < -0.5:
            raise UnsafeMove("With the contact fitted, go down at most 0.5 mm at a time.")
        target = getattr(self, axis) + distance
        self._check_target(axis, target)
        speed = self._deck.z_speed if axis == "z" else min(self._deck.xy_speed, 10)
        self._run(f"G1 {axis.upper()}{target:.2f} F{speed * 60:.0f}")
        setattr(self, axis, target)

    def fit_contact(self) -> None:
        """Call after a person has swapped the tip for the carbon contact."""
        self._require_homed()
        if not isinstance(self._deck, BerryDeck):
            raise UnsafeMove("This deck has no carbon contact.")
        if self.z < self._deck.contact.travel:
            raise UnsafeMove("Raise the head before fitting the contact.")
        self.contact_fitted = True

    def remove_contact(self) -> None:
        """Call after a person has taken the contact off."""
        self.contact_fitted = False

    def press_contact(self, well: str) -> None:
        """Lower the contact onto an electrode and squeeze its spring by the set amount."""
        touch = self._deck.touch_z(well)
        self._lower_contact(self._deck.electrode_xy(well), touch - self._deck.contact.press, touch)

    def dip_contact(self) -> None:
        """Lower the contact into its rinse cup."""
        dip = self._deck.contact.dip
        self._lower_contact(self._deck.cups["contact_rinse"], dip, dip)

    def _lower_contact(self, xy: tuple[float, float], z: float, touch: float) -> None:
        if not self.contact_fitted:
            raise UnsafeMove("Fit the contact first.")
        # The deck was checked when it loaded. Check again here, because this move can break glass.
        self._deck.validate()
        if math.dist(self._deck.contact_head_xy(xy), (self.x, self.y)) > 0.05:
            raise UnsafeMove("The contact isn't over the right place.")
        self._go_to_z(touch + 2, self._deck.z_speed)
        self._go_to_z(z, 1)

    def zero_plunger(self) -> None:
        """Call the slide's current position 0. It should just touch the released plunger."""
        self.send("G92 E0")
        self.plunger = 0.0
        self._plunger_zeroed = True

    def nudge_plunger(self, distance: float) -> None:
        """Small manual slide move, for finding zero. Positive presses the plunger.

        The slide has no end switch, so nothing but this limit stops it at its ends.
        """
        self._require_homed()
        if self.contact_fitted:
            raise UnsafeMove("The plunger can't move while the contact is fitted.")
        if not math.isfinite(distance) or abs(distance) > 1:
            raise UnsafeMove("Nudge the plunger by at most 1 mm at a time.")
        self._plunger_zeroed = False
        self._go_to_plunger(self.plunger + distance)

    def move_plunger(self, mm: float) -> None:
        """Press the plunger to this depth. 0 is fully released."""
        self._require_homed()
        if self.contact_fitted:
            raise UnsafeMove("The plunger can't move while the contact is fitted.")
        if not self._plunger_zeroed:
            raise UnsafeMove("Set the plunger's zero first.")
        deepest = self._deck.deepest_press_mm
        if not 0 <= mm <= deepest + 1e-6:
            raise UnsafeMove(f"Plunger depth {mm:.2f} mm is outside 0 to {deepest:.2f} mm.")
        self._go_to_plunger(mm)

    def _go_to_plunger(self, mm: float) -> None:
        position = -mm if self._deck.slide_reverse else mm
        self._run(f"G1 E{position:.3f} F{self._deck.plunger_speed * 60:.0f}")
        self.plunger = mm

    def wait(self, seconds: float) -> None:
        self.send(f"G4 P{seconds * 1000:.0f}")

    def _run(self, command: str) -> None:
        self.send(command)
        self.send("M400")  # wait until the move has really finished

    def _require_homed(self) -> None:
        if not self.homed:
            raise UnsafeMove("Home the printer before moving it.")

    def _check_target(self, axis: str, value: float) -> None:
        self._require_homed()
        low, high = self._deck.limits[axis]
        if not low <= value <= high:
            raise UnsafeMove(f"{axis.upper()}={value} is outside {low} to {high} mm.")
