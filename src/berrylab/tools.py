"""Load the tray and swap the pipette tip for the carbon contact.

The current backends ask a person, or pretend to. A later automatic tool handler
can answer the same three steps. Nothing here moves a tool by itself.
"""

from __future__ import annotations

from typing import Protocol

LOAD = (
    "Load fresh electrodes, white side up, and fill the cups. Empty the waste cup. "
    "Fit a new pipette tip."
)
FIT_CONTACT = (
    "Take off the pipette tip. Fit the carbon contact and connect its wire to the "
    "meter. Turn the light on."
)
REMOVE_CONTACT = "Take off the carbon contact and rinse it with water."
CLEAR_FOR_HOMING = "clear for homing"


class Person(Protocol):
    def ask(self, step: str, message: str) -> None:
        """Tell the person what to do and wait until it's done."""


class Tools(Protocol):
    def load(self) -> None:
        """Put fresh electrodes, cups and a tip on the deck."""

    def fit_contact(self) -> None:
        """Replace the pipette tip with the carbon contact."""

    def remove_contact(self) -> None:
        """Take the carbon contact off."""


class PersonTools:
    """Ask a person to load and swap. A later automatic handler can replace this."""

    def __init__(self, person: Person):
        self._person = person

    def load(self) -> None:
        self._person.ask("load", LOAD)

    def fit_contact(self) -> None:
        self._person.ask("fit contact", FIT_CONTACT)

    def remove_contact(self) -> None:
        self._person.ask("remove contact", REMOVE_CONTACT)


class PersonAtKeyboard:
    def ask(self, step: str, message: str) -> None:
        print(f"\n>> {message}")
        while input("Type yes when done, or press Ctrl+C to stop: ").strip().lower() != "yes":
            pass
