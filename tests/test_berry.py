import csv
import random
import re
from dataclasses import replace
from pathlib import Path

import pytest

from berrylab import cli
from berrylab.berry import (
    KNOBS,
    BerryBatch,
    BerryRecipe,
    best_power,
    deliverable,
    learn_from_file,
    plan_batch,
    recipe_volumes,
)
from berrylab.berry_simulator import SimulatedBerryLink, SimulatedMeter, SimulatedPerson
from berrylab.deck import INGREDIENTS, DeckError, load_deck
from berrylab.optimizer import KnobSearch
from berrylab.pipette import Pipette
from berrylab.printer import Printer, UnsafeMove
from berrylab.simulator import SimulatedLink, SimulationError

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "config" / "berry-deck.example.toml"
CHECKS = sorted((ROOT / "checks").glob("*.gcode"))


@pytest.fixture
def deck():
    return load_deck(EXAMPLE)


@pytest.fixture
def link(deck):
    return SimulatedBerryLink(deck)


@pytest.fixture
def person(link):
    return SimulatedPerson(link)


@pytest.fixture
def printer(link, deck, person):
    """Homed and parked, with fresh electrodes and a tip."""
    person.ask("clear for homing", "")
    printer = Printer(link, deck)
    printer.prepare()
    printer.home()
    printer.zero_plunger()
    printer.move_z(deck.process.park[2])
    person.ask("load", "")
    return printer


def run_batch(deck, link, printer, person, count=8, seed=1, meter=None):
    cells = plan_batch(deck, KnobSearch(KNOBS, seed=seed), count, "A1", random.Random(seed))
    meter = meter or SimulatedMeter(link, deck, seed)
    batch = BerryBatch(deck, printer, person, meter, clock=lambda: link.seconds)
    return batch.run(cells, lambda reading: None)


# Recipes


def test_every_recipe_can_be_delivered(deck):
    chooser = random.Random(3)
    for _ in range(500):
        recipe = deliverable(deck, chooser.random(), chooser.random(), chooser.uniform(0, 40))
        volumes = recipe_volumes(deck, recipe)
        assert sum(volumes.values()) == pytest.approx(deck.process.mix_ul)
        assert all(ul == 0 or ul >= deck.min_ul for ul in volumes.values())
        assert deck.process.soak_min[0] <= recipe.soak_min <= deck.process.soak_min[1]
        assert deliverable(deck, recipe.acid, recipe.beet, recipe.soak_min) == recipe


def test_plan_starts_and_ends_with_the_reference(deck):
    search = KnobSearch(KNOBS, seed=1)
    first = plan_batch(deck, search, 8, "A1", random.Random(1))
    assert [cell.role for cell in first] == ["reference", *["new"] * 6, "reference"]
    assert len({cell.electrode for cell in first}) == 8
    search.tell({"acid": 1.0, "beet": 1.0, "soak": 1.0}, -2)
    assert "repeat" in {cell.role for cell in plan_batch(deck, search, 8, "A9", random.Random(1))}


@pytest.mark.parametrize("count, first", [(3, "A1"), (9, "A1"), (8, "H6"), (8, "Z1")])
def test_impossible_plans_are_refused(deck, count, first):
    with pytest.raises(ValueError):
        plan_batch(deck, KnobSearch(KNOBS), count, first, random.Random(1))


def test_soaks_too_short_to_keep_up_are_refused(deck):
    hurried = replace(deck, process=replace(deck.process, soak_min=(5, 20)))
    with pytest.raises(ValueError, match="at least 12"):
        plan_batch(hurried, KnobSearch(KNOBS), 8, "A1", random.Random(1))
    plan_batch(replace(deck, process=replace(deck.process, soak_min=(6, 20))), KnobSearch(KNOBS),
               4, "A1", random.Random(1))


# A whole batch, checked by the simulator


@pytest.mark.parametrize("seed", range(12))
@pytest.mark.parametrize("count", [4, 8])
def test_each_electrode_gets_its_own_recipe_and_soak(deck, link, printer, person, count, seed):
    readings = run_batch(deck, link, printer, person, count, seed)
    assert len(readings) == count
    for reading in readings:
        cell, stain = reading.cell, link.stains[reading.cell.electrode]
        for name, volume in recipe_volumes(deck, cell.recipe).items():
            assert stain[name] == pytest.approx(volume / deck.process.mix_ul, abs=0.01)
        assert reading.soaked_min == pytest.approx(cell.recipe.soak_min, abs=0.25)
        assert stain["minutes"] == pytest.approx(cell.recipe.soak_min, abs=1)
        left = link.vessels[cell.electrode].contents
        assert left["electrolyte"] == pytest.approx(deck.process.electrolyte_ul)
        assert sum(left.get(name, 0) for name in INGREDIENTS) < 1
        assert reading.microwatts > 0


def test_a_skipped_reading_still_lifts_the_contact(deck, link, printer, person):
    class Skips:
        def read(self, electrode, loads_ohm):
            assert link.pressed_well() == electrode
            return None

    readings = run_batch(deck, link, printer, person, 4, meter=Skips())
    assert all(reading.microwatts is None for reading in readings)
    assert printer.z >= deck.travel_z and not printer.contact_fitted


def test_stopping_during_a_reading_lifts_the_contact(deck, link, printer, person):
    class Stops:
        def read(self, electrode, loads_ohm):
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        run_batch(deck, link, printer, person, 4, meter=Stops())
    assert link.pressed_well() is None
    assert printer.z >= deck.contact.travel


def test_best_power():
    assert best_power([10, 100, 200], [100, 1000, 10000]) == (10, 1000)


# The contact


@pytest.fixture
def contact(printer, person):
    person.ask("fit contact", "")
    printer.fit_contact()
    return printer


def test_contact_presses_with_the_planned_force(contact, link, deck):
    contact.move_xy(*deck.contact_head_xy(deck.electrode_xy("E3")))
    contact.press_contact("E3")
    assert link.pressed_well() == "E3"
    assert deck.touch_z("E3") - contact.z == pytest.approx(deck.contact.press)
    assert deck.contact.force_n <= deck.contact.max_force_n
    assert link.sent[-2].endswith("F60")  # the last part goes at 1 mm per second


def test_contact_moves_that_could_break_glass_are_refused(contact, link, deck):
    contact.move_xy(*deck.contact_head_xy(deck.electrode_xy("E3")))
    before = list(link.sent)
    for move in (
        lambda: contact.press_contact("E4"),  # the head is over E3
        lambda: contact.move_z(deck.contact.travel - 1),
        lambda: contact.nudge("z", -1),
        lambda: contact.move_plunger(1),
        lambda: contact.nudge_plunger(0.5),
    ):
        with pytest.raises(UnsafeMove):
            move()
    assert link.sent == before


def test_contact_must_be_fitted_before_pressing(printer, deck):
    printer.move_xy(*deck.contact_head_xy(deck.electrode_xy("E1")))
    with pytest.raises(UnsafeMove, match="Fit the contact"):
        printer.press_contact("E1")


@pytest.mark.parametrize(
    "change",
    [
        {"press": 3.5},  # 0.7 N, over this deck's limit
        {"press": 4.5, "spring_n_per_mm": 0.1},  # further than the spring can close
        {"max_force_n": 50},
        {"spring_n_per_mm": float("nan")},
        {"touch": (20,) * 7},
        {"touch": (1,) * 8},
        {"travel": 21},
    ],
)
def test_risky_contact_settings_are_rejected(deck, change):
    with pytest.raises(DeckError):
        replace(deck, contact=replace(deck.contact, **change)).validate()


def test_nan_in_a_deck_file_is_rejected(tmp_path):
    path = tmp_path / "deck.toml"
    path.write_text(EXAMPLE.read_text().replace("max_ul = 100", "max_ul = nan"))
    with pytest.raises(DeckError, match="isn't a number"):
        load_deck(path)


# The plunger slide


@pytest.mark.parametrize("reverse", [False, True])
def test_slide_direction_setting(deck, reverse):
    deck = replace(deck, slide_reverse=reverse)
    link = SimulatedBerryLink(deck)
    person = SimulatedPerson(link)
    person.ask("clear for homing", "")
    printer = Printer(link, deck)
    printer.prepare()
    printer.home()
    printer.zero_plunger()
    printer.move_z(80)
    person.ask("load", "")
    Pipette(printer, deck).transfer("beet", "C4", 50)
    assert link.vessels["C4"].contents == pytest.approx({"beet": 50})
    assert any(line.startswith("G1 E-") for line in link.sent) == reverse


def test_slide_settings_are_sent_but_never_saved(printer, link, deck):
    assert f"M92 E{deck.slide_steps_per_mm:g}" in link.sent
    assert not any(line.startswith("M500") for line in link.sent)


def test_forgetting_the_slide_steps_gives_the_wrong_volume(deck):
    link = SimulatedLink(deck)
    for line in ("M302 P1", "G90", "G1 X180 Y30 Z15 F600", "G1 E5 F60", "G1 E0 F60"):
        link.write_line(line)
    assert sum(link._tip.values()) == pytest.approx(50 * 93 / 800)


@pytest.mark.parametrize(
    "change", [{"slide_travel_mm": 5}, {"slide_steps_per_mm": 0}, {"slide_steps_per_mm": 1e6}]
)
def test_bad_slide_settings_are_rejected(deck, change):
    with pytest.raises(DeckError):
        replace(deck, **change).validate()


def test_plunger_needs_a_zero_and_small_nudges(printer, link):
    printer.nudge_plunger(0.5)
    before = list(link.sent)
    for move in (lambda: printer.move_plunger(1), lambda: printer.nudge_plunger(1.5)):
        with pytest.raises(UnsafeMove):
            move()
    assert link.sent == before
    printer.zero_plunger()
    printer.move_plunger(1)


# The simulator catches crashes even if the safety checks are skipped


@pytest.mark.parametrize(
    "tool, commands",
    [
        ("tip", ["G1 Z20 F300", "G1 X120 F600"]),
        ("tip", ["G1 X54.5 Y180 F600", "G1 Z10 F300"]),
        ("contact", ["G1 X20 Y180 F600", "G1 Z16 F300"]),
        ("contact", ["G1 X100 Y100 F600", "G1 Z20 F300"]),
        ("contact", ["G1 E3 F60"]),
        ("tip", ["G28"]),
        ("tip", ["M999"]),
    ],
)
def test_simulator_reports_crashes(printer, link, tool, commands):
    link.tool = tool
    with pytest.raises(SimulationError):
        for command in commands:
            link.write_line(command)


# Commands


def test_demo_learns_and_its_results_can_be_reused(tmp_path, monkeypatch, capsys, deck):
    monkeypatch.chdir(tmp_path)
    assert cli.main(["berry-demo", "--deck", str(EXAMPLE), "--batches", "2"]) == 0
    assert "INVENTED" in capsys.readouterr().out
    (path,) = (tmp_path / "results").glob("*.csv")
    assert len(list(csv.DictReader(path.open()))) == 16
    search = KnobSearch(KNOBS)
    assert learn_from_file(deck, search, path) == 2
    assert search.best() is not None
    path.write_text("not,a,results,file\n1,2,3,4\n")
    with pytest.raises(ValueError, match="isn't a berry results file"):
        learn_from_file(deck, search, path)


def test_preview_file_stops_itself_and_has_every_command(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert cli.main(["berry-preview", "--deck", str(EXAMPLE), "--wells", "4"]) == 0
    assert "Dry the electrodes" in capsys.readouterr().out
    (path,) = (tmp_path / "results").glob("*.gcode")
    text = path.read_text()
    commands = [line for line in text.splitlines() if line and not line.startswith(";")]
    assert commands[0].startswith("M112")
    assert "PLACEHOLDERS" in text and len(commands) > 500


def test_real_run_with_a_person(tmp_path, monkeypatch, deck):
    link = SimulatedBerryLink(deck)
    link.close = lambda: None
    link.tool = "none"
    measured = tmp_path / "deck.toml"
    measured.write_text(EXAMPLE.read_text().replace("calibrated = false", "calibrated = true"))

    def answer(prompt=""):
        if prompt.startswith("plunger"):
            return "ok"
        if "10k" in prompt:
            return "50 100 150 200 220 240"
        step = "contact" if link.tool == "tip" else "none" if link.tool == "contact" else "tip"
        if "when done" in prompt:
            if step == "tip":
                link.load_electrodes()
            link.tool = step
        return "yes"

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "SerialLink", lambda port: link)
    monkeypatch.setattr(cli.time, "monotonic", lambda: link.seconds)
    monkeypatch.setattr("builtins.input", answer)
    arguments = ["berry-run", "--port", "x", "--deck", str(measured), "--wells", "4"]
    assert cli.main(arguments) == 0
    (path,) = (tmp_path / "results").glob("*.csv")
    assert len(list(csv.DictReader(path.open()))) == 4


def test_real_run_refuses_an_unmeasured_deck(capsys):
    assert cli.main(["berry-run", "--port", "none", "--deck", str(EXAMPLE)]) == 1
    assert "isn't measured" in capsys.readouterr().err


def test_check_warns_about_a_missing_sensor(monkeypatch, capsys, deck):
    class Unplugged(SimulatedLink):
        def write_line(self, line):
            super().write_line(line)
            if line == "M105":
                self._replies[-1] = "ok T:-14.90 /0.00 B:21.20 /0.00 @:0 B@:0"

        def close(self):
            pass

    monkeypatch.setattr(cli, "SerialLink", lambda port: Unplugged(deck))
    assert cli.main(["check", "--port", "x", "--deck", str(EXAMPLE)]) == 0
    assert capsys.readouterr().out.count("isn't room temperature") == 1


# Files for checking a used printer


def test_there_are_three_check_files():
    assert len(CHECKS) == 3


@pytest.mark.parametrize("path", CHECKS, ids=lambda path: path.stem)
def test_check_files_are_cold_and_stay_on_the_machine(path, deck):
    link = SimulatedLink(deck)
    highest = dict.fromkeys("XYZ", 0.0)
    homed = set()
    for line in path.read_text().splitlines():
        command = line.split(";")[0].strip()
        code = command.split()[0] if command else ""
        assert not re.fullmatch(r"M(109|190|303|141|191|500|0|1|117)", code)
        assert code not in ("M104", "M140") or command.endswith(" S0")
        if code == "G28":
            homed |= set(command.split()[1:] or "XYZ")
        if code == "G1":
            assert set(re.findall("[XYZ]", command)) <= homed
        link.write_line(command)
        for axis in highest:
            highest[axis] = max(highest[axis], link._position[axis] if axis in homed else 0)
    assert highest["X"] <= 210 and highest["Y"] <= 210 and highest["Z"] <= 120
    assert set(link._replies) == {"ok"}
