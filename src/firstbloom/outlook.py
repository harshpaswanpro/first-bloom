"""Do firms do what they say about AI? And does that help you choose an industry?"""
from __future__ import annotations

from itertools import combinations
from statistics import mean, quantiles

from . import survey

# ways to choose industries: each gives a score, highest first
RULES = {"plan": "Most firms planning to use AI", "use": "Most firms using AI now", "gap": "Biggest gap between plan and use", "unsure": "Most firms unsure"}
# ways to guess the share of firms using AI six months on
GUESSES = {"plan": "The industry's own plan", "same": "No change", "tide": "Today plus the national gap"}


def series(rows: list[dict], level: str) -> tuple[list[str], dict]:
    rounds = sorted({r["round"] for r in rows if r["level"] == level})
    at = {r: i for i, r in enumerate(rounds)}
    out: dict = {}
    for r in rows:
        if r["level"] == level:
            out.setdefault(r["code"], {}).setdefault((r["question"], r["answer"]), [None] * len(rounds))[at[r["round"]]] = r["percent"]
    return rounds, out


def usable(s: dict, n: int, gaps: int) -> list[str]:
    """Industries with enough published rounds. Firms in several industries are not one industry, so they are left out."""
    return sorted(c for c, q in s.items() if not c.startswith("X") and all(k in q and len(q[k]) == n and q[k].count(None) <= gaps for k in (("use", "yes"), ("plan", "yes"), ("plan", "unsure"))))


def avg(x: list, start: int, window: int) -> float:
    return mean(v for v in x[start:start + window] if v is not None)


def snapshot(s: dict, codes: list[str], start: int, cfg: dict, us: dict) -> list[dict]:
    w = cfg["window"]
    tide = avg(us["plan", "yes"], start, w) - avg(us["use", "yes"], start, w)
    out = []
    for c in codes:
        now, plan, unsure = (avg(s[c][k], start, w) for k in (("use", "yes"), ("plan", "yes"), ("plan", "unsure")))
        r = {"code": c, "name": survey.NAMES.get(c, c), "use": now, "plan": plan, "unsure": unsure, "gap": plan - now, "tide": now + tide}
        if start + cfg["ahead"] + w <= len(s[c]["use", "yes"]):
            r["then"] = avg(s[c]["use", "yes"], start + cfg["ahead"], w)
            r["rise"] = r["then"] - now
        out.append(r)
    return out


def top(snap: list[dict], rule: str, k: int) -> list[str]:
    return [r["code"] for r in sorted(snap, key=lambda r: (-r[rule], r["code"]))[:k]]


def backtest(s: dict, codes: list[str], cfg: dict, us: dict, n: int) -> list[dict]:
    """Stand at every possible start date, use only what was known then, and look six months later."""
    out = []
    for start in range(n - cfg["ahead"] - cfg["window"] + 1):
        snap = snapshot(s, codes, start, cfg, us)
        rise = {r["code"]: r["rise"] for r in snap}
        trios = [mean(rise[c] for c in t) for t in combinations(codes, cfg["picks"])] if len(codes) < 25 else []
        picked = {k: mean(rise[c] for c in top(snap, k, cfg["picks"])) for k in RULES}
        out.append({"start": start, "average": mean(rise.values()), "best": mean(sorted(rise.values())[-cfg["picks"]:]), "picked": picked,
                    "beats": {k: mean(t < v for t in trios) for k, v in picked.items()} if trios else {},
                    "miss": {"plan": mean(abs(r["then"] - r["plan"]) for r in snap), "same": mean(abs(r["rise"]) for r in snap), "tide": mean(abs(r["then"] - r["tide"]) for r in snap)},
                    "above_plan": sum(r["then"] > r["plan"] for r in snap), "off": [r["then"] - r["plan"] for r in snap], "industries": snap})
    return out


def _round(x, d=2):
    if isinstance(x, float):
        return round(x, d)
    if isinstance(x, dict):
        return {k: _round(v, d) for k, v in x.items()}
    return [_round(v, d) for v in x] if isinstance(x, (list, tuple)) else x


def study(rows: list[dict], cfg: dict) -> dict:
    rounds, nat = series(rows, "national")
    us, n, w, ahead = nat["US"], len(rounds), cfg["window"], cfg["ahead"]
    when = {r["round"]: (r["start"], r["end"]) for r in rows}
    _, sec = series(rows, "sector")
    _, sub = series(rows, "subsector")
    codes, fine = usable(sec, n, cfg["max_gaps"]), usable(sub, n, cfg["max_gaps"])
    missing = [c for c in cfg["scene"] if c not in codes]
    if missing:
        raise ValueError(f"config.yml: no usable data for industry {missing[0]}")
    tests, finer = backtest(sec, codes, cfg, us, n), backtest(sub, fine, cfg, us, n)
    off = quantiles([x for t in tests for x in t["off"]], n=10)
    last = snapshot(sec, codes, n - w, cfg, us)
    first = {r["code"]: r["use"] for r in snapshot(sec, codes, 0, cfg, us)}
    for r in last:
        r.update(first=first[r["code"]], year_rise=r["use"] - first[r["code"]], low=r["plan"] + off[0], high=r["plan"] + off[-1])
    last.sort(key=lambda r: -r["plan"])
    use, plan = us["use", "yes"], us["plan", "yes"]
    span = lambda a: [when[rounds[a]][0], when[rounds[a + w - 1]][1]]  # noqa: E731
    game = tests[-1]
    flowers = {r["code"]: {"name": r["name"], "now": round(r["use"]), "plan": round(r["plan"]), "then": round(r["then"])} for r in game["industries"] if r["code"] in cfg["scene"]}
    in_scene = [r for r in game["industries"] if r["code"] in cfg["scene"]]
    return _round({
        "rounds": n, "first_day": when[rounds[0]][0], "last_day": when[rounds[-1]][1], "answers": sum(r["percent"] is not None for r in rows), "withheld": sum(r["percent"] is None for r in rows), "industries": len(codes), "fine_industries": len(fine),
        "national": [{"round": r, "start": when[r][0], "end": when[r][1], "use": use[i], "plan": plan[i], "planned_for_now": plan[i - ahead] if i >= ahead else None} for i, r in enumerate(rounds)],
        "national_miss": {"plan": mean(abs(use[i + ahead] - plan[i]) for i in range(n - ahead)), "same": mean(abs(use[i + ahead] - use[i]) for i in range(n - ahead)), "pairs": n - ahead},
        "tests": [{k: v for k, v in t.items() if k != "off"} | {"from": span(t["start"]), "to": span(t["start"] + ahead)} for t in tests],
        "miss": {k: mean(t["miss"][k] for t in tests) for k in GUESSES}, "fine_miss": {k: mean(t["miss"][k] for t in finer) for k in GUESSES},
        "picked": {k: mean(t["picked"][k] for t in tests) for k in RULES} | {"average": mean(t["average"] for t in tests), "best": mean(t["best"] for t in tests)},
        "beats": {k: mean(t["beats"][k] for t in tests) for k in RULES},
        "outlook": last, "outlook_from": span(n - w), "band": [off[0], off[-1]],
        "game": {"trees": flowers, "from": game_span(when, rounds, game["start"], w), "to": game_span(when, rounds, game["start"] + ahead, w), "pick": top(in_scene, "plan", cfg["picks"])}})


def game_span(when: dict, rounds: list[str], a: int, w: int) -> list[str]:
    return [when[rounds[a]][0], when[rounds[a + w - 1]][1]]