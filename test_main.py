import random

import pytest

from main import (
    Design,
    dominates,
    label,
    main,
    mark_pareto,
    meets,
    ordinal,
    rank,
    read_name,
    read_constraints,
    read_number,
    score_range,
    shifted,
    stable_range,
)

EQUAL = {"speed": 1 / 3, "torque": 1 / 3, "cost": 1 / 3}
WEIGHTS = {"speed": 0.4, "torque": 0.4, "cost": 0.2}


def test_range_is_ten():
    for weights in [EQUAL, WEIGHTS, {"speed": 1, "torque": 0, "cost": 0}]:
        best, worst = score_range(weights)
        assert best - worst == pytest.approx(10)


def test_best_and_worst():
    assert Design("best", 10, 10, 1, WEIGHTS).score == pytest.approx(100)
    assert Design("worst", 1, 1, 10, WEIGHTS).score == pytest.approx(0)


def test_example_designs():
    a = Design("A", 8, 6, 3, WEIGHTS)
    b = Design("B", 5, 9, 7, WEIGHTS)
    assert a.score == pytest.approx(72)
    assert b.score == pytest.approx(64)
    assert a.evaluation == "Acceptable trade-off, but with limitations."


def test_low_torque():
    # penalty case
    weak = Design("weak", 8, 4, 3, WEIGHTS)
    strong = Design("strong", 8, 5, 3, WEIGHTS)
    assert weak.evaluation == "Fails minimum torque constraint."
    assert strong.score - weak.score == pytest.approx(14)


def test_cutoffs():
    assert Design("great", 10, 9, 2, WEIGHTS).evaluation == "Well-balanced trade-off."
    assert Design("poor", 5, 5, 9, WEIGHTS).evaluation == "Not optimal trade-off."


def test_focus():
    assert Design("x", 10, 9, 5, EQUAL).focus == "Performance-focused (speed-driven)"
    assert Design("x", 5, 9, 6, EQUAL).focus == "Power-focused (torque-driven)"
    assert Design("x", 6, 6, 2, EQUAL).focus == "Cost-efficient"
    assert Design("x", 5, 5, 6, EQUAL).focus == "Balanced properties"


def test_focus_expensive_not_cheap():
    # old rule bug
    assert Design("x", 10, 10, 8, EQUAL).focus == "Balanced properties"


def test_focus_uses_weights():
    torque_heavy = {"speed": 0.2, "torque": 0.6, "cost": 0.2}
    assert Design("x", 8, 6, 5, torque_heavy).focus == "Power-focused (torque-driven)"
    assert Design("x", 8, 6, 5, EQUAL).focus == "Performance-focused (speed-driven)"


def test_ordinal():
    assert [ordinal(n) for n in [1, 2, 3, 4, 11, 12, 13, 21, 22, 23, 111, 112]] == [
        "1st", "2nd", "3rd", "4th", "11th", "12th", "13th",
        "21st", "22nd", "23rd", "111th", "112th",
    ]


def test_failing_ranks_last():
    # higher score
    fails = Design("fails", 10, 4, 1, WEIGHTS)
    passes = Design("B", 5, 9, 7, WEIGHTS)
    assert fails.score == pytest.approx(66)
    assert [d.name for d in rank([fails, passes])] == ["B", "fails"]


def test_rejects_nan_and_inf(monkeypatch):
    answers = iter(["nan", "inf", "-inf", "abc", "2"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert read_number("Weight: ") == 2


def test_meets():
    assert meets(6, "<=", 6)
    assert not meets(7, "<=", 6)
    assert meets(7, ">=", 7)
    assert not meets(6, ">=", 7)
    # typed as 6.0
    assert label(("cost", "<=", 6.0)) == "cost <= 6"
    assert label(("speed", ">=", 7.5)) == "speed >= 7.5"


def test_constraint_keeps_score():
    plain = Design("A", 8, 6, 7, WEIGHTS)
    limited = Design("A", 8, 6, 7, WEIGHTS, (("cost", "<=", 6), ("speed", ">=", 7)))
    assert limited.score == pytest.approx(plain.score)
    assert limited.broken == ["cost <= 6"]
    assert limited.evaluation == "Fails your constraints."
    assert not limited.passes
    assert plain.passes


def test_constraint_ranks_last():
    rules = (("cost", "<=", 6),)
    # higher score
    pricey = Design("pricey", 10, 10, 8, WEIGHTS, rules)
    cheap = Design("cheap", 6, 6, 4, WEIGHTS, rules)
    assert pricey.score > cheap.score
    assert [d.name for d in rank([pricey, cheap])] == ["cheap", "pricey"]


def fake_input(monkeypatch, answers):
    answers = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))


def test_read_name(monkeypatch, capsys):
    taken = {"fast"}
    fake_input(monkeypatch, ["", "   ", "Fast", " FAST ", "  budget "])
    assert read_name(taken) == "budget"
    out = capsys.readouterr().out
    assert out.count("Please enter a name.") == 2
    assert out.count("already used") == 2
    assert taken == {"fast", "budget"}


def test_read_constraints(monkeypatch):
    # bad answers retried
    fake_input(monkeypatch, ["y", "price", "Cost", "<", "<=", "12", "6", "maybe", "n"])
    assert read_constraints() == (("cost", "<=", 6),)


def test_no_constraints(monkeypatch):
    fake_input(monkeypatch, ["n"])
    assert read_constraints() == ()


def test_whole_program(monkeypatch, capsys):
    fake_input(monkeypatch, [
        "2", "2", "1",           # weights
        "y", "cost", "<=", "6",  # one rule
        "n",
        "2",                     # two designs
        "pricey", "10", "10", "8",
        "cheap", "6", "6", "4",
    ])
    main()
    out = capsys.readouterr().out
    assert out.index("Design: cheap") < out.index("Design: pricey")
    assert "Breaks: cost <= 6" in out
    assert "Added: cost <= 6" in out
    assert "Weight check" in out


def test_dominates():
    a = Design("a", 8, 8, 4, EQUAL)
    assert dominates(a, Design("b", 7, 8, 5, EQUAL))
    # cheaper only
    assert dominates(a, Design("b2", 8, 8, 5, EQUAL))
    # equal isn't beaten
    assert not dominates(a, Design("c", 8, 8, 4, EQUAL))
    # trade-off
    assert not dominates(a, Design("d", 9, 2, 9, EQUAL))


def test_pareto_front():
    a = Design("a", 9, 5, 7, EQUAL)
    b = Design("b", 5, 9, 7, EQUAL)
    c = Design("c", 5, 5, 7, EQUAL)
    front = mark_pareto([a, b, c])
    assert [d.name for d in front] == ["a", "b"]
    assert c.beaten_by == ["a", "b"]
    assert a.beaten_by == []


def test_front_ignores_failing_designs():
    rules = (("speed", "<=", 8.0),)
    too_fast = Design("too fast", 10, 10, 5, EQUAL, rules)
    ok = Design("ok", 6, 6, 5, EQUAL, rules)
    weak = Design("weak", 7, 3, 2, EQUAL, rules)
    # breaks a rule
    assert dominates(too_fast, ok) and not too_fast.passes
    front = mark_pareto([too_fast, ok, weak])
    assert [d.name for d in front] == ["ok"]
    assert ok.beaten_by == []
    assert too_fast.beaten_by == [] and weak.beaten_by == []


def test_front_when_nothing_passes():
    rules = (("cost", "<=", 2.0),)
    a = Design("a", 9, 9, 5, EQUAL, rules)
    b = Design("b", 5, 5, 5, EQUAL, rules)
    assert [d.name for d in mark_pareto([a, b])] == ["a"]
    assert b.beaten_by == ["a"]


def test_best_score_is_on_front():
    # any weights
    rng = random.Random(0)
    for _ in range(300):
        raw = [rng.randint(1, 10) for _ in range(3)]
        weights = {k: raw[i] / sum(raw) for i, k in enumerate(("speed", "torque", "cost"))}
        rules = ((rng.choice(("speed", "torque", "cost")), rng.choice(("<=", ">=")),
                  float(rng.randint(1, 10))),)
        designs = [Design(str(i), *(rng.randint(1, 10) for _ in range(3)), weights, rules)
                   for i in range(5)]
        front = mark_pareto(designs)
        # 1st place
        best = rank(designs)[0]
        assert any(d.score == best.score for d in front)


def test_shifted():
    new = shifted({"speed": 0.5, "torque": 0.3, "cost": 0.2}, "speed", 0.8)
    assert new["torque"] == pytest.approx(0.12)
    assert new["cost"] == pytest.approx(0.08)
    # others were zero
    even = shifted({"speed": 1.0, "torque": 0.0, "cost": 0.0}, "speed", 0.5)
    assert even["torque"] == pytest.approx(0.25)


def test_stable_range():
    weights = {"speed": 0.5, "torque": 0.3, "cost": 0.2}
    # A wins when speed outweighs torque
    designs = [Design("A", 10, 5, 5, weights), Design("B", 5, 10, 5, weights)]
    assert stable_range(designs, weights, "speed") == (0.38, 1.0)
    assert stable_range(designs, weights, "torque") == (0.0, 0.41)
    assert stable_range(designs, weights, "cost") == (0.0, 1.0)


def test_stable_range_keeps_constraints():
    weights = {"speed": 0.5, "torque": 0.3, "cost": 0.2}
    rules = (("cost", "<=", 6),)
    # A always fails
    designs = [Design("A", 10, 5, 7, weights, rules), Design("B", 5, 10, 5, weights, rules)]
    assert stable_range(designs, weights, "speed") == (0.0, 1.0)
