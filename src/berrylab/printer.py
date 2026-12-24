"""Talk to an Ender 3 (Marlin firmware) over USB, with safety limits.

Every move is checked before it is sent. The printer must be homed first, targets
must be inside the limits, and sideways moves are refused while the tip is low.
"""

from __future__ import annotations

import math
import re
import time
from typing import Protocol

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
        self.x = self.y = self.z = 0.0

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

    def prepare(self) -> None:
        """Set units, turn heaters off and allow the extruder motor to move cold."""
        for command in (
            "G21",  # millimeters
            "G90",  # absolute positions
            "M82",  # absolute extruder positions
            "M104 S0",
            "M140 S0",
            "M302 P1",  # the extruder motor drives the pipette, not plastic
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
        if self.z < self._deck.travel_z:
            self.move_z(self._deck.travel_z)

    def move_z(self, z: float) -> None:
        self._check_target("z", z)
        self._run(f"G1 Z{z:.2f} F{self._deck.z_speed * 60:.0f}")
        self.z = z

    def move_xy(self, x: float, y: float) -> None:
        self._check_target("x", x)
        self._check_target("y", y)
        if self.z < self._deck.travel_z:
            raise UnsafeMove(
                f"Tip is at {self.z} mm. Lift to {self._deck.travel_z} mm before moving sideways."
            )
        self._run(f"G1 X{x:.2f} Y{y:.2f} F{self._deck.xy_speed * 60:.0f}")
        self.x, self.y = x, y

    def nudge(self, axis: str, distance: float) -> None:
        """Small manual move for measuring positions. Works at any height."""
        if axis not in ("x", "y", "z") or not math.isfinite(distance) or abs(distance) > 10:
            raise UnsafeMove("Nudge x, y or z by at most 10 mm at a time.")
        target = getattr(self, axis) + distance
        self._check_target(axis, target)
        speed = self._deck.z_speed if axis == "z" else min(self._deck.xy_speed, 10)
        self._run(f"G1 {axis.upper()}{target:.2f} F{speed * 60:.0f}")
        setattr(self, axis, target)

    def zero_plunger(self) -> None:
        """Call the plunger's current position 0. It should be fully released."""
        self.send("G92 E0")

    def move_plunger(self, mm: float) -> None:
        """Press the plunger to this depth. 0 is fully released."""
        self._require_homed()
        deepest = self._deck.max_ul / self._deck.ul_per_mm + self._deck.blowout_mm
        if not 0 <= mm <= deepest + 1e-6:
            raise UnsafeMove(f"Plunger depth {mm:.2f} mm is outside 0 to {deepest:.2f} mm.")
        self._run(f"G1 E{mm:.3f} F{self._deck.plunger_speed * 60:.0f}")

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
