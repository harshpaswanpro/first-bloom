import json
import re
import shutil

import pytest
from conftest import ROOT
from openpyxl import load_workbook

from firstbloom.__main__ import main


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("n")
    shutil.copytree(ROOT / "data", d / "data")
    shutil.copy(ROOT / "config.yml", d)
    assert main(["--root", str(d), "report"]) == 0
    return d


def test_excel_model_has_live_formulas(built, full):
    wb = load_workbook(built / "outputs" / "industry_outlook.xlsx")
    ws = wb["Outlook"]
    for i, r in enumerate(full["outlook"], 2):
        assert (ws[f"A{i}"].value, ws[f"B{i}"].value, ws[f"C{i}"].value) == (r["name"], r["use"], r["plan"])
        assert ws[f"E{i}"].value == f"=C{i}+Inputs!$B$2" and ws[f"J{i}"].value == f"=I{i}*H{i}/100"
    assert [wb["Inputs"][f"B{i}"].value for i in (3, 4)] == full["band"]


def test_pages_hold_the_data_and_are_current(built):
    for f in ("index.html", "evidence.html"):
        new = (built / "docs" / f).read_text(encoding="utf-8")
        assert new == (ROOT / "docs" / f).read_text(encoding="utf-8")
        assert "<!--" not in new and "/*DATA*/" not in new
    d = json.loads(re.search(r"const D=(\{.*?\});\n", (built / "docs" / "index.html").read_text(encoding="utf-8")).group(1))
    assert len(d["game"]["trees"]) == 8


def test_prose_matches_the_results(full):
    m, p, t = full["miss"], full["picked"], full["tests"][-1]
    fac = next(r for r in full["outlook"] if r["code"] == "31")
    for f in ("README.md", "memo.md"):
        x = (ROOT / f).read_text(encoding="utf-8")
        for bit in (f"{m['plan']:.1f} points", f"{m['same']:.1f} points", f"{p['plan']:.1f} points", f"{p['average']:.1f} points", f"{p['unsure']:.1f} points", f"{t['above_plan']} of 17", f"{fac['first']:.0f}% to {fac['use']:.0f}%", f"{full['beats']['plan']:.0%}"):
            assert bit in x, (f, bit)
        for r in full["outlook"][:5]:
            assert re.search(rf"\| {re.escape(r['name'])} \| {r['use']:.0f}% \| \**{r['plan']:.0f}%\** \| {r['low']:.0f}% to {r['high']:.0f}% \|", x), (f, r["name"])


def test_command_line(capsys):
    r = ["--root", str(ROOT)]
    assert main([*r, "outlook"]) == 0
    assert "Software and media" in capsys.readouterr().out.splitlines()[0]
    assert main([*r, "test", "31", "51", "61"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 10
    assert main([*r, "test", "99"]) == 1