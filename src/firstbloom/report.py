"""Writes the results, tables, chart, Excel model and pages."""
from __future__ import annotations

import html
import json
from datetime import date
from pathlib import Path

import yaml

from . import model, outlook, survey

HERE = Path(__file__).parent


def config(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    if not (1 <= cfg["window"] <= 8 and 6 <= cfg["ahead"] <= 20 and 1 <= cfg["picks"] <= 5 and cfg["max_gaps"] >= 0):
        raise ValueError("config.yml: window 1 to 8, ahead 6 to 20, picks 1 to 5, max_gaps 0 or more")
    return cfg


def data(root: Path) -> list[dict]:
    return survey.load(root / "data" / "ai_answers.csv")


def day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%b %Y}"


def _chart(s: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, hot, grey, bg = "#3b1430", "#e0246a", "#a99aa6", "#f3f6fa"
    rows = sorted(s["tests"][-1]["industries"], key=lambda r: r["then"])
    fig, ax = plt.subplots(figsize=(11, 7.4), facecolor=bg)
    ax.set_facecolor(bg)
    for y, r in enumerate(rows):
        ax.plot([r["use"], r["then"]], [y, y], color=hot, lw=5, alpha=.35, solid_capstyle="round", zorder=1)
        ax.scatter(r["use"], y, s=70, color=grey, zorder=3)
        ax.scatter(r["plan"], y, s=120, facecolor=bg, edgecolor=ink, lw=2, zorder=2)
        ax.scatter(r["then"], y, s=90, color=hot, zorder=4)
        ax.text(max(r["then"], r["plan"]) + 1.3, y, f"{r['then']:.0f}%", va="center", fontsize=10.5, color=ink)
    ax.set_yticks(range(len(rows)), [r["name"] for r in rows], fontsize=11, color=ink)
    ax.set_xlim(4, 54)
    ax.set_ylim(-.7, len(rows) - .3)
    ax.set_xticks([10, 20, 30, 40, 50], ["10%", "20%", "30%", "40%", "50%"])
    ax.grid(axis="x", color="#d7dee7", lw=1)
    ax.tick_params(length=0, colors=ink)
    for e in ax.spines.values():
        e.set_visible(False)
    f, t = s["game"]["from"], s["game"]["to"]
    fig.suptitle("Firms said how much AI they would use. Six months later they were close.", x=.03, ha="left", fontsize=17, weight="bold", color=ink)
    fig.text(.03, .905, "US firms using AI, by industry", fontsize=11.5, color=ink)
    for x, face, edge, label in ((.33, grey, grey, f"Used AI, {day(f[0])[:-5]} to {day(f[1])}"), (.61, bg, ink, "Planned at that time"), (.78, hot, hot, f"Used AI, {day(t[0])[:-5]} to {day(t[1])}")):
        fig.text(x - .012, .905, "●" if face == edge else "○", fontsize=13, color=edge, ha="center")
        fig.text(x, .905, label, fontsize=10, color=ink)
    fig.subplots_adjust(left=.24, right=.98, top=.88, bottom=.06)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def _evidence(s: dict) -> str:
    e = html.escape
    p = lambda x: f"{x:.1f}"  # noqa: E731
    parts = {
        "OUTLOOK": "".join(f"<tr><th scope=row>{e(r['name'])}</th><td>{p(r['first'])}<td>{p(r['use'])}<td>{p(r['plan'])}<td>{p(r['low'])} to {p(r['high'])}<td>{p(r['unsure'])}</tr>" for r in s["outlook"]),
        "LATEST": "".join(f"<tr><th scope=row>{e(r['name'])}</th><td>{p(r['use'])}<td>{p(r['plan'])}<td>{p(r['then'])}<td>{r['rise']:+.1f}<td>{r['then'] - r['plan']:+.1f}</tr>" for r in sorted(s["tests"][-1]["industries"], key=lambda r: -r["rise"])),
        "TESTS": "".join(f"<tr><th scope=row>{day(t['from'][0])} to {day(t['from'][1])}</th><td>{day(t['to'][0])} to {day(t['to'][1])}<td>{t['miss']['plan']:.2f}<td>{t['miss']['same']:.2f}<td>{t['miss']['tide']:.2f}<td>{t['above_plan']} of {s['industries']}</tr>" for t in s["tests"]),
        "RULES": "".join(f"<tr><th scope=row>{e(v)}</th><td>{p(s['picked'][k])}<td>{s['beats'][k]:.0%}<td class=l>{', '.join(p(t['picked'][k]) for t in s['tests'])}</tr>" for k, v in outlook.RULES.items()) + f"<tr><th scope=row>Average industry</th><td>{p(s['picked']['average'])}<td><td class=l>{', '.join(p(t['average']) for t in s['tests'])}</tr><tr><th scope=row>Best three, known only afterwards</th><td>{p(s['picked']['best'])}<td><td class=l>{', '.join(p(t['best']) for t in s['tests'])}</tr>",
        "NATIONAL": "".join(f"<tr><th scope=row>{day(r['start'])} to {day(r['end'])}</th><td>{p(r['use'])}<td>{p(r['plan'])}<td>{'' if r['planned_for_now'] is None else p(r['planned_for_now'])}</tr>" for r in s["national"]),
        "MISS": "".join(f"<tr><th scope=row>{e(v)}</th><td>{s['miss'][k]:.2f}<td>{s['fine_miss'][k]:.2f}</tr>" for k, v in outlook.GUESSES.items())}
    page = (HERE / "evidence.html").read_text(encoding="utf-8")
    for k, v in parts.items():
        page = page.replace(f"<!--{k}-->", v)
    return page


def write(root: Path) -> dict:
    s = outlook.study(data(root), config(root))
    for d in ("outputs", "assets", "docs"):
        (root / d).mkdir(exist_ok=True)
    (root / "outputs" / "summary.json").write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8", newline="\n")
    past = [{"plans_from": t["from"][0], "plans_to": t["from"][1], "checked_from": t["to"][0], "checked_to": t["to"][1], **{k: r[k] for k in ("code", "name", "use", "plan", "unsure", "then", "rise")}} for t in s["tests"] for r in t["industries"]]
    for name, rows in (("industry_outlook.csv", s["outlook"]), ("past_tests.csv", past), ("national.csv", s["national"])):
        survey.save(root / "outputs" / name, list(rows[0]), (r.values() for r in rows))
    model.write(root / "outputs" / "industry_outlook.xlsx", s)
    _chart(s, root / "assets" / "findings.png")
    page = (HERE / "site.html").read_text(encoding="utf-8")
    if page.count("/*DATA*/null") != 1:
        raise ValueError("site.html must hold /*DATA*/null once")
    light = {k: s[k] for k in ("rounds", "answers", "industries", "national_miss", "miss", "picked", "beats", "band", "outlook_from", "game")}
    light["national"] = [[r["start"], r["use"], r["planned_for_now"]] for r in s["national"]]
    light["latest"] = [[r["name"], r["use"], r["plan"], r["then"]] for r in sorted(s["tests"][-1]["industries"], key=lambda r: -r["then"])]
    light["above"] = [s["tests"][0]["above_plan"], s["tests"][-1]["above_plan"]]
    light["outlook"] = [[r["name"], r["first"], r["use"], r["plan"], r["low"], r["high"]] for r in s["outlook"]]
    (root / "docs" / "index.html").write_text(page.replace("/*DATA*/null", json.dumps(light, separators=(",", ":"))), encoding="utf-8", newline="\n")
    (root / "docs" / "evidence.html").write_text(_evidence(s), encoding="utf-8", newline="\n")
    return s