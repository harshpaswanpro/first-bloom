from statistics import mean

import pytest

from firstbloom import outlook


def fake(use, plan, unsure=10.0, n=28):
    return {("use", "yes"): [use(i) for i in range(n)], ("plan", "yes"): [plan(i) for i in range(n)], ("plan", "unsure"): [unsure] * n}


def test_a_perfect_plan_has_no_miss_and_wins(cfg):
    s = {str(k): fake(lambda i, k=k: 10 + k * i / 10, lambda i, k=k: 10 + k * (i + 13) / 10) for k in range(1, 7)}
    t = outlook.backtest(s, sorted(s), cfg, s["3"], 28)
    assert len(t) == 28 - 13 - 6 + 1
    assert all(x["miss"]["plan"] == pytest.approx(0) and x["picked"]["plan"] == pytest.approx(x["best"]) and x["miss"]["same"] > 0 for x in t)


def test_choices_never_see_the_future(cfg, rows):
    _, sec = outlook.series(rows, "sector")
    us = outlook.series(rows, "national")[1]["US"]
    codes = outlook.usable(sec, 28, 3)
    a = outlook.snapshot(sec, codes, 9, cfg, us)
    cut = {c: {k: v[:15] for k, v in q.items()} for c, q in sec.items()}
    b = outlook.snapshot(cut, codes, 9, cfg, us)
    for rule in outlook.RULES:
        assert outlook.top(a, rule, 3) == outlook.top(b, rule, 3)
    assert "then" not in b[0]


def test_blank_rounds_are_skipped():
    assert outlook.avg([1.0, None, 3.0, 50.0], 0, 3) == 2


def test_industries_kept(full):
    names = {r["code"] for r in full["outlook"]}
    assert full["industries"] == 17 and not names & {"XX", "11", "55"}


def test_headline_numbers(full):
    m = full["miss"]
    assert m["plan"] < m["tide"] < m["same"] and m["same"] / m["plan"] > 2.5
    assert full["fine_miss"]["plan"] < full["fine_miss"]["same"]
    p = full["picked"]
    assert p["best"] > p["plan"] > p["average"] > p["unsure"]
    assert all(t["picked"]["plan"] > t["average"] > t["picked"]["unsure"] or t["start"] == 7 for t in full["tests"])


def test_latest_check_by_hand(full, rows):
    v = lambda lo, hi: mean(r["percent"] for r in rows if (r["level"], r["code"], r["question"], r["answer"]) == ("sector", "31", "use", "yes") and lo <= r["round"] <= hi)  # noqa: E731
    f = next(r for r in full["tests"][-1]["industries"] if r["code"] == "31")
    assert f["use"] == pytest.approx(v("202607", "202612"), abs=.01) and f["then"] == pytest.approx(v("202620", "202625"), abs=.01)


def test_game_adds_up(full):
    g = full["game"]
    rise = {c: t["then"] - t["now"] for c, t in g["trees"].items()}
    assert len(rise) == 8 and g["pick"] == ["51", "54", "52"] and sum(rise[c] for c in g["pick"]) == 17 and sum(sorted(rise.values())[-3:]) == 20