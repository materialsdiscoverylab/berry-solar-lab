"""Color mixing: demo, run. Berry cells: berry-hand, berry-preview, berry-demo, berry-run, berry-rank.

Setup: check, jog, weigh.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path

from berrylab import DYES
from berrylab.berry import (
    KNOBS,
    BerryBatch,
    BerryResultsFile,
    learn,
    learn_from_file,
    plan_batch,
    recipe_volumes,
    reference_power,
    reference_scatter,
    run_hand_batch,
)
from berrylab.berry_simulator import (
    SimulatedBerryLink,
    SimulatedLoadBoard,
    SimulatedMeter,
    SimulatedPerson,
)
from berrylab.color import ManualColorReader, SimulatedColorReader, mixed_color, parse_rgb
from berrylab.deck import INGREDIENTS, BerryDeck, Deck, load_deck, still_placeholder_berry_deck
from berrylab.experiment import Result, ResultsFile, match_color
from berrylab.optimizer import KnobSearch, NarrowingSearch, RandomSearch
from berrylab.meter import AutomaticMeter, MeterAtKeyboard
from berrylab.pipette import Pipette
from berrylab.printer import Printer, PrinterError, SerialLink, UnsafeMove
from berrylab.ranking import RankingError, compare_rankings, load_ranking_table
from berrylab.simulator import SimulatedLink
from berrylab.tools import LOAD, PersonAtKeyboard, PersonTools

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
    weigh = commands.add_parser("weigh", help="deliver water to weigh, to calibrate the pipette")
    run = commands.add_parser("run", help="match a color on a real printer")
    weigh.set_defaults(command=_weigh)
    weigh.add_argument("--deck", required=True)
    weigh.add_argument("--ul", type=float, default=50)
    weigh.add_argument("--shots", type=int, default=10)
    check.set_defaults(command=_check)
    jog.set_defaults(command=_jog)
    run.set_defaults(command=_run)

    preview = commands.add_parser("berry-preview", help="show and save what one berry batch would do")
    berry_demo = commands.add_parser("berry-demo", help="run berry batches on a pretend printer")
    berry_run = commands.add_parser("berry-run", help="run berry batches on a real printer")
    berry_hand = commands.add_parser(
        "berry-hand", help="let the optimizer choose recipes while a person mixes and measures"
    )
    berry_rank = commands.add_parser(
        "berry-rank", help="compare clipped-cell and open-well ranking tables"
    )
    preview.set_defaults(command=_berry_preview, batches=1)
    berry_demo.set_defaults(command=_berry_demo)
    berry_run.set_defaults(command=_berry_run)
    berry_hand.set_defaults(command=_berry_hand)
    berry_rank.set_defaults(command=_berry_rank)
    berry_hand.add_argument("--deck", default="config/berry-deck.example.toml")
    berry_hand.add_argument("--seed", type=int, default=1, help="change this for other recipes")
    berry_hand.add_argument("--batches", type=int, default=1)
    berry_hand.add_argument(
        "--previous", action="append", default=[], help="earlier results file to learn from"
    )
    berry_rank.add_argument("--clipped", required=True, help="CSV with dye, repeat, microwatts")
    berry_rank.add_argument("--open-well", required=True, help="CSV with dye, repeat, microwatts")
    for command in (preview, berry_demo):
        command.add_argument("--deck", default="config/berry-deck.example.toml")
        command.add_argument("--seed", type=int, default=1, help="change this for other recipes")
        command.add_argument(
            "--meter",
            choices=("pretend", "auto"),
            default="pretend",
            help="pretend meter, or automatic meter software on a pretend load board",
        )
    berry_run.add_argument("--deck", default="config/my-berry-deck.toml")
    berry_demo.add_argument("--batches", type=int, default=4)
    berry_run.add_argument("--batches", type=int, default=1)
    berry_run.add_argument(
        "--previous", action="append", default=[], help="earlier results file to learn from"
    )
    for command in (preview, berry_demo, berry_run, berry_hand):
        command.add_argument("--wells", type=int, help="cells per batch (default: all)")
        command.add_argument("--first-mix-well", default="A1", help="first unused mixing well")
    jog.add_argument("--contact", action="store_true", help="measure with the carbon contact")

    for command in (check, jog, weigh, run, berry_run):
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
        printer = Printer(link, load_deck(args.deck))
        print(printer.firmware())
        print(printer.endstops())
        for name, degrees in zip(("Nozzle", "Bed"), printer.temperatures().values()):
            print(f"{name} sensor: {degrees:g} C")
            if not 5 <= degrees <= 45:
                print("  That isn't room temperature. If the printer is cold, check this "
                      "sensor and its wires.")
    print("Connected. Nothing was moved.")


def _jog(args) -> None:
    deck = load_deck(args.deck)
    with closing(SerialLink(args.port)) as link:
        printer = Printer(link, deck)
        _home_with_person(printer)
        if args.contact:
            if not isinstance(deck, BerryDeck):
                raise ValueError("Use --deck with a berry deck file to measure the contact.")
            printer.move_z(deck.process.park[2])
            _confirm("Fit the carbon contact, with no pipette tip. Place the tray and cups.")
            printer.fit_contact()
        else:
            _confirm("Fit a tip and place the plate and cups.")
        print("Type an axis and distance, such as 'x 5' or 'z -0.5'. Type 'q' to finish.")
        print("Use 'p' for the plunger slide: 'p 0.5' presses and 'p -0.5' releases.")
        while True:
            print(
                f"X {printer.x:.2f}  Y {printer.y:.2f}  Z {printer.z:.2f}  "
                f"Plunger {printer.plunger:.2f}"
            )
            words = input("> ").lower().split()
            if words == ["q"]:
                break
            try:
                if len(words) != 2:
                    raise ValueError("Type a letter and a distance, such as 'x 5'.")
                axis, distance = words[0], _distance(words[1])
                if axis == "p":
                    printer.nudge_plunger(distance)
                else:
                    printer.nudge(axis, distance)
            except ValueError as error:
                print(f"Not moved: {error}")
        printer.lift()


def _weigh(args) -> None:
    deck = _measured_deck(args.deck)
    if not deck.min_ul <= args.ul <= deck.max_ul or args.shots < 1:
        raise ValueError(
            f"Choose {deck.min_ul:g} to {deck.max_ul:g} microliters, and 1 or more shots."
        )
    with closing(SerialLink(args.port)) as link:
        printer = Printer(link, deck)
        _home_with_person(printer)
        _confirm(
            "Fill the rinse cup with water. Put an empty, weighed cup in the waste position. "
            "Fit a tip."
        )
        _set_plunger_zero(printer)
        pipette = Pipette(printer, deck)
        for _ in range(args.shots):
            pipette.move(
                (*deck.cups["rinse"], deck.aspirate_z),
                (*deck.cups["waste"], deck.waste_z),
                args.ul,
            )
    asked = args.ul * args.shots
    print(f"Weigh the cup again. {asked:g} microliters of water should add about {asked:g} mg.")
    print(f"New ul_per_mm = {deck.ul_per_mm:g} x (mg gained) / {asked:g}")


def _distance(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{text!r} isn't a distance in millimeters.") from None


def _set_plunger_zero(printer: Printer) -> None:
    """A person moves the slide until it just touches the released plunger."""
    print("Set the plunger's zero: the slide should just touch the button without pressing it.")
    print("Type a distance, such as 0.5 to press or -0.5 to release. Type 'ok' when it's right.")
    while (answer := input("plunger> ").strip().lower()) != "ok":
        try:
            printer.nudge_plunger(_distance(answer))
        except ValueError as error:
            print(f"Not moved: {error}")
    printer.zero_plunger()


def _run(args) -> None:
    deck = _measured_deck(args.deck)
    if isinstance(deck, BerryDeck):
        raise ValueError(f"{args.deck} is for berry cells. Use berry-run with it.")
    target = parse_rgb(args.target)
    with closing(SerialLink(args.port)) as link:
        printer = Printer(link, deck)
        _home_with_person(printer)
        _confirm("Place the plate and cups, and fit a tip.")
        _set_plunger_zero(printer)
        _match(
            args,
            deck,
            printer,
            reader=ManualColorReader(),
            optimizer=OPTIMIZERS[args.optimizer](),
            target=target,
            first_well=args.first_well,
        )


def _measured_deck(path: str) -> Deck:
    deck = load_deck(path)
    if not deck.calibrated:
        raise ValueError(
            f"{path} isn't measured yet. Measure your deck with 'berrylab jog', "
            "then set calibrated = true."
        )
    return deck


def _measured_berry_deck(path: str) -> BerryDeck:
    deck = _berry_deck(_measured_deck(path), path)
    if still_placeholder_berry_deck(deck):
        raise ValueError(
            f"{path} still has the example placeholder positions. Measure the real deck, "
            "then set calibrated = true. Flipping that flag on a copy of the example is not enough."
        )
    return deck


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


# Berry cells
# Keyboard backends stay the ones for a real printer. Automatic meter software
# can run on a pretend load board. No real meter, Pico, or resistor switch exists.


def _berry_deck(deck: Deck, path: str) -> BerryDeck:
    if not isinstance(deck, BerryDeck):
        raise ValueError(f"{path} has no electrode tray. Use a berry deck file.")
    return deck


def _pretend_berry_printer(deck: BerryDeck) -> tuple[SimulatedBerryLink, Printer, SimulatedPerson]:
    link = SimulatedBerryLink(deck)
    person = SimulatedPerson(link)
    person.ask("clear for homing", "")
    printer = Printer(link, deck)
    printer.prepare()
    printer.home()
    printer.zero_plunger()
    return link, printer, person


def _say_if_unmeasured(deck: BerryDeck) -> None:
    if not deck.calibrated or still_placeholder_berry_deck(deck):
        print("The deck positions, heights and forces are PLACEHOLDERS. Nothing has been measured.")
        print("Guessed force limits and times are not tested values.\n")


def _pretend_meter(args, link: SimulatedBerryLink, deck: BerryDeck, printer: Printer):
    if getattr(args, "meter", "pretend") == "auto":
        print(
            "Automatic meter software is switching a PRETEND load board. "
            "The readings are INVENTED. No real meter, Pico, or resistor switch has been built."
        )
        return AutomaticMeter(
            SimulatedLoadBoard(link, deck, args.seed),
            wait=printer.wait,
            say=print,
        )
    return SimulatedMeter(link, deck, args.seed)


def _berry_preview(args) -> None:
    deck = _berry_deck(load_deck(args.deck), args.deck)
    _say_if_unmeasured(deck)
    link, printer, person = _pretend_berry_printer(deck)
    notes: list[tuple[int, float, str]] = [(0, 0.0, "Set up and home, with no tip and an empty bed")]

    def note(text: str) -> None:
        notes.append((len(link.sent), link.seconds, text))

    _berry_batches(
        args,
        deck,
        printer,
        person,
        _pretend_meter(args, link, deck, printer),
        clock=lambda: link.seconds,
        note=note,
        save=False,
    )
    print("\nWhat happens, and when (minutes):")
    for _, seconds, text in notes:
        print(f"{seconds / 60:6.1f}  {text}")
    _print_time_and_supplies(link, args.batches)
    path = Path("results") / f"berry-preview-{datetime.now():%Y-%m-%d-%H%M%S-%f}.gcode"
    path.parent.mkdir(exist_ok=True)
    path.write_text(preview_gcode(link.sent, notes, deck.calibrated), encoding="utf-8")
    print(f"Saved every printer command to {path}. It's for viewing only.")


def preview_gcode(sent: list[str], notes: list[tuple[int, float, str]], measured: bool) -> str:
    """The commands with plain-language comments, made safe if someone tries to print them."""
    lines = [
        "; PREVIEW ONLY. Do not print this file.",
        "; It can't stop for the steps a person has to do.",
        "; Positions are " + ("from your measured deck." if measured else "PLACEHOLDERS."),
        "M112 ; shuts the printer down if someone starts this file by mistake",
    ]
    waiting = list(notes)
    for index, command in enumerate(sent):
        while waiting and waiting[0][0] <= index:
            _, seconds, text = waiting.pop(0)
            lines += ["", f"; [{seconds / 60:.1f} min] {text}"]
        lines.append(command)
    return "\n".join(lines) + "\n"


def _berry_demo(args) -> None:
    deck = _berry_deck(load_deck(args.deck), args.deck)
    _say_if_unmeasured(deck)
    link, printer, person = _pretend_berry_printer(deck)
    print("Pretend printer. The solar cell results are INVENTED and say nothing about real dyes.")
    _berry_batches(
        args,
        deck,
        printer,
        person,
        _pretend_meter(args, link, deck, printer),
        clock=lambda: link.seconds,
    )
    _print_time_and_supplies(link, args.batches)


def _berry_run(args) -> None:
    deck = _measured_berry_deck(args.deck)
    with closing(SerialLink(args.port)) as link:
        printer = Printer(link, deck)
        _home_with_person(printer)
        _set_plunger_zero(printer)
        person = PersonAtKeyboard()
        _berry_batches(
            args,
            deck,
            printer,
            person,
            MeterAtKeyboard(),
            clock=time.monotonic,
            note=lambda text: text.startswith("PERSON") or print(f"{datetime.now():%H:%M}  {text}"),
            previous=args.previous,
        )


def _berry_batches(
    args,
    deck: BerryDeck,
    printer: Printer,
    person,
    meter,
    *,
    clock,
    note=lambda text: None,
    previous=(),
    save=True,
) -> None:
    if args.batches < 1:
        raise ValueError("Choose at least one batch.")
    seed = getattr(args, "seed", None)
    search = KnobSearch(KNOBS, seed=seed)
    shuffle = random.Random(seed)
    for path in previous:
        print(f"Learned from {learn_from_file(deck, search, path)} batches in {path}")
    count = args.wells or len(deck.electrode_wells)
    tools = PersonTools(person)
    runner = BerryBatch(deck, printer, person, meter, clock, note, tools)
    path = Path("results") / f"berry-{datetime.now():%Y-%m-%d-%H%M%S-%f}.csv"
    first = args.first_mix_well
    # Plan the first batch before anything moves, so a bad setting stops here.
    cells = plan_batch(deck, search, count, first, shuffle)
    with closing(BerryResultsFile(path, deck)) if save else closing(_NoFile()) as file:
        for batch in range(1, args.batches + 1):
            _print_plan(deck, batch, cells)
            runner.park()
            note(f"PERSON: {LOAD}")
            tools.load()
            readings = runner.run(cells, lambda reading: file.add(batch, reading))
            if save:
                _print_readings(batch, readings)
            learn(deck, search, readings)
            if batch < args.batches:
                next_well = deck.wells.index(first) + batch * count
                if next_well + count > len(deck.wells):
                    raise ValueError("The mixing plate is full. Fit a new one and start again.")
                cells = plan_batch(deck, search, count, deck.wells[next_well], shuffle)
    if save:
        print(f"\nSaved to {path}")


class _NoFile:
    def add(self, batch, reading) -> None:
        pass

    def close(self) -> None:
        pass


def _print_plan(deck: BerryDeck, batch: int, cells) -> None:
    print(f"\nBatch {batch}, in measuring order (microliters):")
    print("cell  " + "  ".join(f"{name:>9}" for name in INGREDIENTS) + "   soak min  why")
    for cell in cells:
        volumes = recipe_volumes(deck, cell.recipe)
        amounts = "  ".join(f"{volumes[name]:>9g}" for name in INGREDIENTS)
        print(f"{cell.electrode:<4}  {amounts}   {cell.recipe.soak_min:>8g}  {cell.role}")


def _print_readings(batch: int, readings) -> None:
    reference = reference_power(readings)
    print(f"\nResults of batch {batch}. The reference averaged {reference:.2f} microwatts.")
    scatter = reference_scatter(readings)
    if scatter is not None:
        print(
            f"The two reference cells differ by {scatter:.1%} of their average. "
            "That is scatter, not a pass mark."
        )
    print("cell   microwatts   compared with reference")
    for reading in readings:
        if reading.microwatts is None:
            print(f"{reading.cell.electrode:<4}      skipped")
            continue
        extra = ""
        if reading.sweep_gap is not None:
            extra = f"  sweep gap {reading.sweep_gap:.1%}"
        print(
            f"{reading.cell.electrode:<4}   {reading.microwatts:>10.2f}   "
            f"{reading.microwatts / reference:.2f}x  {reading.cell.role}{extra}"
        )


def _berry_hand(args) -> None:
    deck = _berry_deck(load_deck(args.deck), args.deck)
    print("Hand loop. A person mixes and measures. The optimizer chooses the next recipes.")
    print("This is not a printer run, and it is not an automatic meter.\n")
    if args.batches < 1:
        raise ValueError("Choose at least one batch.")
    search = KnobSearch(KNOBS, seed=args.seed)
    shuffle = random.Random(args.seed)
    for path in args.previous:
        print(f"Learned from {learn_from_file(deck, search, path)} batches in {path}")
    count = args.wells or len(deck.electrode_wells)
    person = PersonAtKeyboard()
    meter = MeterAtKeyboard()
    path = Path("results") / f"berry-hand-{datetime.now():%Y-%m-%d-%H%M%S-%f}.csv"
    first = args.first_mix_well
    cells = plan_batch(deck, search, count, first, shuffle)
    with closing(BerryResultsFile(path, deck)) as file:
        for batch in range(1, args.batches + 1):
            _print_plan(deck, batch, cells)
            readings = run_hand_batch(
                deck, cells, person, meter, lambda reading: file.add(batch, reading)
            )
            _print_readings(batch, readings)
            learn(deck, search, readings)
            if batch < args.batches:
                next_well = deck.wells.index(first) + batch * count
                if next_well + count > len(deck.wells):
                    raise ValueError("The mixing plate is full. Start a new plate.")
                cells = plan_batch(deck, search, count, deck.wells[next_well], shuffle)
    print(f"\nSaved to {path}")


def _berry_rank(args) -> None:
    try:
        clipped = load_ranking_table(args.clipped)
        open_well = load_ranking_table(args.open_well)
        clipped_rank, open_rank, same = compare_rankings(clipped, open_well)
    except RankingError as error:
        raise ValueError(str(error)) from None
    print("Clipped-cell order, highest median power first: " + ", ".join(clipped_rank))
    print("Open-well order, highest median power first: " + ", ".join(open_rank))
    if same:
        print("The two methods rank the dyes in the same order.")
    else:
        print("The two methods do not rank the dyes in the same order.")
        print("Do not trust an open-well printer loop on this result.")
    print("This command only scores tables you supply. It does not invent missing cells.")


def _print_time_and_supplies(link: SimulatedBerryLink, batches: int) -> None:
    total, person = link.seconds / 60, link.person_seconds / 60
    print(
        f"\nEstimated time: at least {total:.0f} minutes for {batches} "
        f"batch{'es' if batches > 1 else ''}, including a guessed {person:.0f} minutes of a "
        "person's work."
    )
    used = {name: link.vessels[name].drawn / 1000 for name in link.vessels}
    print("Liquid used (mL): " + ", ".join(f"{n} {ml:.1f}" for n, ml in used.items() if ml))
    print(f"Waste collected (mL): {link.vessels['waste'].volume / 1000:.1f}")
