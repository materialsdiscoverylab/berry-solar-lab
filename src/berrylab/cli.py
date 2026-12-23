"""Command line: berrylab demo | check | jog | run"""

from __future__ import annotations

import argparse
import random
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

from berrylab import DYES
from berrylab.color import ManualColorReader, SimulatedColorReader, mixed_color, parse_rgb
from berrylab.deck import Deck, load_deck
from berrylab.experiment import Result, ResultsFile, match_color
from berrylab.optimizer import NarrowingSearch, RandomSearch
from berrylab.pipette import Pipette
from berrylab.printer import Printer, PrinterError, SerialLink, UnsafeMove
from berrylab.simulator import SimulatedLink

OPTIMIZERS = {"narrowing": NarrowingSearch, "random": RandomSearch}


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        args.command(args)
    except KeyboardInterrupt:
        print(
            "\nStopped. The printer finishes the move it already has, then waits. "
            "In an emergency, use its power switch."
        )
        return 130
    except (PrinterError, UnsafeMove, ValueError, OSError) as error:
        print(f"Problem: {error}", file=sys.stderr)
        return 1
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="berrylab", description=__doc__)
    commands = parser.add_subparsers(required=True)

    demo = commands.add_parser("demo", help="match a color on a pretend printer")
    demo.add_argument("--seed", type=int, default=1, help="change this for a different target")
    demo.set_defaults(command=_demo, deck="config/deck.example.toml")

    check = commands.add_parser("check", help="connect to a real printer without moving it")
    jog = commands.add_parser("jog", help="move a real printer by hand to measure positions")
    run = commands.add_parser("run", help="match a color on a real printer")
    check.set_defaults(command=_check)
    jog.set_defaults(command=_jog)
    run.set_defaults(command=_run)
    for command in (check, jog, run):
        command.add_argument("--port", required=True, help="COM3, /dev/ttyUSB0, /dev/cu.usbserial-10")
    for command in (demo, check, jog):
        command.add_argument("--deck", default="config/deck.example.toml")
    run.add_argument("--deck", default="config/my-deck.toml")
    run.add_argument("--target", nargs=3, required=True, metavar=("R", "G", "B"), help="0-255 each")
    run.add_argument("--first-well", default="A1", help="first empty well")
    for command in (demo, run):
        command.add_argument("--runs", type=int, default=15)
        command.add_argument("--optimizer", choices=OPTIMIZERS, default="narrowing")
    return parser


def _demo(args) -> None:
    deck = load_deck(args.deck)
    link = SimulatedLink(deck)
    printer = Printer(link, deck)
    printer.prepare()
    printer.home()
    printer.zero_plunger()
    secret = RandomSearch(seed=random.Random(args.seed).random()).suggest()
    print("Pretend printer. The dye colors are invented.\n")
    _match(
        args,
        deck,
        printer,
        reader=SimulatedColorReader(link.contents_of, seed=args.seed),
        optimizer=OPTIMIZERS[args.optimizer](seed=args.seed),
        target=mixed_color(secret),
    )
    print("Secret recipe:  " + ", ".join(f"{secret[name]:.0%} {name}" for name in DYES))
    print(f"Estimated time on a real printer: at least {link.seconds / 60:.0f} minutes")


def _check(args) -> None:
    with closing(SerialLink(args.port)) as link:
        print(Printer(link, load_deck(args.deck)).firmware())
    print("Connected. Nothing was moved.")


def _jog(args) -> None:
    deck = load_deck(args.deck)
    with closing(SerialLink(args.port)) as link:
        printer = Printer(link, deck)
        _home_with_person(printer)
        _confirm("Fit a tip and place the plate and cups.")
        print("Type an axis and distance, such as 'x 5' or 'z -0.5'. Type 'q' to finish.")
        while True:
            print(f"X {printer.x:.2f}  Y {printer.y:.2f}  Z {printer.z:.2f}")
            words = input("> ").lower().split()
            if words == ["q"]:
                break
            try:
                axis, distance = words
                printer.nudge(axis, float(distance))
            except ValueError as error:
                print(f"Not moved: {error}")
        printer.lift()


def _run(args) -> None:
    deck = load_deck(args.deck)
    if not deck.calibrated:
        raise ValueError(
            f"{args.deck} isn't measured yet. Measure your deck with 'berrylab jog', "
            "then set calibrated = true."
        )
    target = parse_rgb(args.target)
    with closing(SerialLink(args.port)) as link:
        printer = Printer(link, deck)
        _home_with_person(printer)
        _confirm("Place the plate and cups, fit a tip, and release the plunger fully.")
        printer.zero_plunger()
        _match(
            args,
            deck,
            printer,
            reader=ManualColorReader(),
            optimizer=OPTIMIZERS[args.optimizer](),
            target=target,
            first_well=args.first_well,
        )


def _home_with_person(printer: Printer) -> None:
    _confirm(
        "The printer is about to home, which moves the head all the way down.\n"
        "Unplug the nozzle heater, clear the bed, take off the tip, and keep a hand near "
        "the power switch."
    )
    printer.prepare()
    printer.home()


def _confirm(message: str) -> None:
    print(message)
    if input("Type yes when ready: ").strip().lower() != "yes":
        raise ValueError("Cancelled. Nothing further was sent to the printer.")


def _match(args, deck: Deck, printer: Printer, *, reader, optimizer, target, first_well="A1"):
    path = Path("results") / f"{datetime.now():%Y-%m-%d-%H%M%S-%f}.csv"
    print("run  well  " + "  ".join(f"{name:>6}" for name in DYES) + "   score (0 = perfect)")
    with closing(ResultsFile(path)) as file:

        def show(result: Result) -> None:
            file.add(result)
            volumes = "  ".join(f"{result.volumes[name]:>6g}" for name in DYES)
            print(f"{result.run:>3}  {result.well:<4}  {volumes}   {result.score:.3f}")

        results = match_color(
            deck=deck,
            pipette=Pipette(printer, deck),
            reader=reader,
            optimizer=optimizer,
            target=target,
            runs=args.runs,
            first_well=first_well,
            on_result=show,
        )
    best = min(results, key=lambda result: result.score)
    total = sum(best.volumes.values())
    print(f"\nBest: run {best.run}, score {best.score:.3f}")
    print("Best recipe:    " + ", ".join(f"{best.volumes[n] / total:.0%} {n}" for n in DYES))
    print(f"Saved to {path}")
