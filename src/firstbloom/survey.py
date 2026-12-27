"""Reads the Census Bureau's Business Trends and Outlook Survey and keeps the two AI questions."""
from __future__ import annotations

import csv
import re
from pathlib import Path

FIELDS = ["level", "code", "round", "start", "end", "question", "answer", "percent", "error"]
# The survey numbers its questions afresh now and then, so match on the wording instead.
QUESTIONS = {"use": re.compile(r"^In the last two weeks, did this business use .*Artificial Intelligence.* in any of its business functions"),
             "plan": re.compile(r"^During the next six months, do you think this business will be using .*Artificial Intelligence.* in any of its business functions")}
ANSWERS = {"Yes": "yes", "Do not know": "unsure"}
NAMES = {
    "US": "All businesses", "11": "Farming and forestry", "21": "Mining and oil", "22": "Power and water", "23": "Construction", "31": "Factories", "42": "Wholesale",
    "44": "Shops", "48": "Transport and storage", "51": "Software and media", "52": "Banks and insurance", "53": "Property and rentals", "54": "Professional services",
    "55": "Head offices", "56": "Office support and cleaning", "61": "Schools and training", "62": "Health care", "71": "Arts and sport", "72": "Hotels and restaurants",
    "81": "Repairs and personal services", "XX": "Firms in several industries"}
FILES = {"national": ("National.xlsx", 0), "sector": ("Sector.xlsx", 1), "subsector": ("Subsector.xlsx", 1)}


def number(x) -> float | None:
    """'24.7%' -> 24.7. The survey writes S for withheld and . for not asked."""
    m = re.fullmatch(r"(\d+(?:\.\d+)?)%?", str(x).strip())
    return float(m.group(1)) if m else None


def save(path: Path, fields: list[str], rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields)
        w.writerows(rows)


def _dates(ws) -> dict[str, tuple[str, str]]:
    return {str(r[3]): (str(r[4])[:10], str(r[5])[:10]) for r in ws.iter_rows(min_row=2, values_only=True) if re.fullmatch(r"20\d{4}", str(r[3]))}


def prepare(folder: Path, out: Path) -> int:
    from openpyxl import load_workbook
    rows = []
    for level, (name, shift) in FILES.items():
        wb = load_workbook(folder / name, read_only=True)
        dates = _dates(wb["Collection and Reference Dates"])
        sheets = [wb[s].iter_rows(values_only=True) for s in ("Response Estimates", "Response Standard Errors")]
        head = [str(x) for x in next(sheets[0])]
        if head != [str(x) for x in next(sheets[1])]:
            raise ValueError(f"{name}: the two sheets do not line up")
        rounds = [(i, h) for i, h in enumerate(head) if re.fullmatch(r"20\d{4}", h)]
        for a, b in zip(*sheets, strict=False):
            if a[0] is None or a[1] is None:
                continue
            if a[:shift + 4] != b[:shift + 4]:
                raise ValueError(f"{name}: the two sheets do not line up")
            q = next((k for k, rx in QUESTIONS.items() if rx.match(str(a[shift + 1]))), None)
            ans = ANSWERS.get(str(a[shift + 3]))
            if q and ans:
                for i, r in rounds:
                    if str(a[i]) not in (".", "None"):
                        v, e = number(a[i]), number(b[i])
                        rows.append([level, str(a[0]) if shift else "US", r, *dates[r], q, ans, "" if v is None else v, "" if e is None else e])
    if not rows:
        raise ValueError("no AI questions found: has the survey changed its wording?")
    out.mkdir(parents=True, exist_ok=True)
    rows.sort(key=lambda r: (list(FILES).index(r[0]), r[1], r[5], r[6], r[2]))
    save(out / "ai_answers.csv", FIELDS, rows)
    return len(rows)


def load(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or list(rows[0]) != FIELDS:
        raise ValueError(f"{path.name}: expected the columns {', '.join(FIELDS)}")
    for r in rows:
        r["percent"] = float(r["percent"]) if r["percent"] else None
        r["error"] = float(r["error"]) if r["error"] else None
        if r["percent"] is not None and not 0 <= r["percent"] <= 100:
            raise ValueError(f"{path.name}: {r['percent']} is not a percentage")
    seen = {(r["level"], r["code"], r["round"], r["question"], r["answer"]) for r in rows}
    if len(seen) != len(rows):
        raise ValueError(f"{path.name}: the same answer appears twice")
    return rows