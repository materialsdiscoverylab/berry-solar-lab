import csv
import random
import statistics
from dataclasses import replace
from pathlib import Path

import pytest

from berrylab import DYES, cli
from berrylab.color import color_distance, mixed_color, parse_rgb
from berrylab.deck import DeckError, load_deck
from berrylab.optimizer import NarrowingSearch, RandomSearch
from berrylab.pipette import Pipette, plan_volumes
from berrylab.printer import Printer, PrinterError, UnsafeMove
from berrylab.simulator import SimulatedLink

EXAMPLE = Path(__file__).parent.parent / "config" / "deck.example.toml"


@pytest.fixture
def deck():
    return load_deck(EXAMPLE)


@pytest.fixture
def link(deck):
    return SimulatedLink(deck)


@pytest.fixture
def printer(link, deck):
    printer = Printer(link, deck)
    printer.prepare()
    printer.home()
    printer.zero_plunger()
    return printer


class ScriptedLink:
    """Replies with fixed lines, to imitate a printer with a problem."""

    def __init__(self, *lines):
        self.lines = list(lines)
        self.sent = []

    def write_line(self, line):
        self.sent.append(line)

    def read_line(self):
        return self.lines.pop(0) if self.lines else ""


# Mixing


def test_wells_receive_the_planned_recipe(printer, link, deck):
    recipe = {"red": 120, "yellow": 0, "blue": 12, "water": 18}
    Pipette(printer, deck).mix_into("H12", recipe)
    contents = link.contents_of("H12")
    assert contents == pytest.approx({name: ul for name, ul in recipe.items() if ul})
    assert all(not link.contents_of(well) for well in deck.wells if well != "H12")


def test_mixing_never_moves_sideways_while_low_or_leaves_the_deck(printer, link, deck):
    Pipette(printer, deck).mix_into("A1", {"red": 50, "yellow": 40, "blue": 30, "water": 30})
    z = 0.0
    for line in link.sent[link.sent.index("G28") :]:
        if not line.startswith("G1"):
            continue
        values = {word[0]: float(word[1:]) for word in line.split()[1:]}
        if "X" in values:
            assert z >= deck.travel_z
        z = values.get("Z", z)
        for axis in "XYZ":
            low, high = deck.limits[axis.lower()]
            assert low <= values.get(axis, low) <= high


def test_planned_volumes_are_deliverable():
    for seed in range(300):
        volumes = plan_volumes(RandomSearch(seed).suggest(), 150, 10)
        assert sum(volumes.values()) == 150
        assert all(ul == 0 or ul >= 10 for ul in volumes.values())


@pytest.mark.parametrize("recipe", [{"red": 1}, dict.fromkeys(DYES, 0), dict.fromkeys(DYES, -1)])
def test_bad_recipes_are_rejected(recipe):
    with pytest.raises(ValueError):
        plan_volumes(recipe, 150, 10)


# Safety


def test_moves_are_refused_before_homing(link, deck):
    printer = Printer(link, deck)
    for move in (lambda: printer.move_z(50), lambda: printer.move_plunger(1)):
        with pytest.raises(UnsafeMove, match="Home"):
            move()
    assert link.sent == []


def test_unsafe_moves_are_refused_without_sending(printer, link):
    printer.move_z(4)
    sent = len(link.sent)
    for move in (
        lambda: printer.move_xy(50, 50),
        lambda: printer.move_z(-1),
        lambda: printer.move_z(float("nan")),
        lambda: printer.move_plunger(50),
        lambda: printer.nudge("x", 11),
        lambda: printer.nudge("z", -5),
    ):
        with pytest.raises(UnsafeMove):
            move()
    assert len(link.sent) == sent


@pytest.mark.parametrize("command", ["M104 S200", "M109 S0200", "M140 S60", "M190 R50", "m104 s200"])
def test_heating_is_refused(printer, link, command):
    with pytest.raises(UnsafeMove, match="never heat"):
        printer.send(command)
    assert command not in link.sent


# Printer replies


def test_busy_messages_are_not_mistaken_for_done(deck):
    link = ScriptedLink("echo:busy: processing", "", "echo:busy: processing", "ok")
    assert len(Printer(link, deck).send("M400")) == 3


@pytest.mark.parametrize(
    "line", ["Error:Printer halted. kill() called!", "start", "echo: cold extrusion prevented"]
)
def test_printer_problems_stop_the_run(printer, line):
    printer._link = ScriptedLink(line, "ok")
    with pytest.raises(PrinterError):
        printer.move_z(50)
    assert not printer.homed


def test_silence_stops_the_run(deck):
    with pytest.raises(PrinterError, match="No answer"):
        Printer(ScriptedLink(), deck, silence_timeout=0).send("M400")


# Deck


@pytest.mark.parametrize(
    "change",
    [
        {"cups": {"red": (10, 10)}},
        {"a1": (200, 190)},
        {"travel_z": 10},
        {"ul_per_mm": 0},
    ],
)
def test_unsafe_decks_are_rejected(deck, change):
    with pytest.raises(DeckError):
        replace(deck, **change).validate()


def test_well_positions(deck):
    assert deck.well_xy("A1") == (70, 190)
    assert deck.well_xy("H12") == (169, 127)
    with pytest.raises(DeckError):
        deck.well_xy("Z99")


# Learning


def test_narrowing_beats_random_on_average():
    def best_of_15(search, seed):
        noise = random.Random(seed)
        target = mixed_color(RandomSearch(seed + 9999).suggest())
        best = 1.0
        for _ in range(15):
            volumes = plan_volumes(search.suggest(), 150, 10)
            true_score = color_distance(mixed_color(volumes), target)
            search.tell(volumes_to_fractions(volumes), true_score + abs(noise.gauss(0, 0.01)))
            best = min(best, true_score)
        return best

    def volumes_to_fractions(volumes):
        return {name: ul / 150 for name, ul in volumes.items()}

    narrowing = statistics.median(best_of_15(NarrowingSearch(s), s) for s in range(200))
    baseline = statistics.median(best_of_15(RandomSearch(s), s) for s in range(200))
    assert narrowing < 0.85 * baseline


def test_rgb_input():
    assert parse_rgb(["255", "0", "51"]) == (1, 0, 0.2)
    for bad in (["1", "2"], ["a", "b", "c"], ["256", "0", "0"], ["nan", "0", "0"]):
        with pytest.raises(ValueError):
            parse_rgb(bad)


# Command line


def test_demo_saves_every_run(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert cli.main(["demo", "--runs", "3", "--deck", str(EXAMPLE)]) == 0
    assert "Best: run" in capsys.readouterr().out
    (saved,) = (tmp_path / "results").glob("*.csv")
    rows = list(csv.DictReader(saved.open()))
    assert [row["well"] for row in rows] == ["A1", "A2", "A3"]


def test_real_run_refuses_an_unmeasured_deck(capsys):
    arguments = ["run", "--port", "none", "--target", "1", "2", "3", "--deck", str(EXAMPLE)]
    assert cli.main(arguments) == 1
    assert "isn't measured" in capsys.readouterr().err


def test_real_run_with_a_person_reading_colors(tmp_path, monkeypatch, deck):
    link = SimulatedLink(deck)
    link.close = lambda: None
    measured = tmp_path / "deck.toml"
    measured.write_text(EXAMPLE.read_text().replace("calibrated = false", "calibrated = true"))
    answers = iter(["yes", "yes", "0.5", "ok", "oops", "200 80 60", "190 90 70"])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "SerialLink", lambda port: link)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    arguments = ["run", "--port", "x", "--target", "200", "80", "60", "--deck", str(measured)]
    assert cli.main([*arguments, "--runs", "2", "--first-well", "B3"]) == 0
    assert sum(link.contents_of("B3").values()) == pytest.approx(150)
    assert sum(link.contents_of("B4").values()) == pytest.approx(150)


def test_saying_no_means_nothing_moves(monkeypatch, deck):
    link = SimulatedLink(deck)
    link.close = lambda: None
    monkeypatch.setattr(cli, "SerialLink", lambda port: link)
    monkeypatch.setattr("builtins.input", lambda prompt="": "no")
    assert cli.main(["jog", "--port", "x", "--deck", str(EXAMPLE)]) == 1
    assert link.sent == []
