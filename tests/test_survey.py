import pytest
from openpyxl import Workbook

from firstbloom import survey


def test_numbers_and_codes():
    assert [survey.number(x) for x in ("24.7%", 24.7, "0%", "S", ".", None, "-")] == [24.7, 24.7, 0, None, None, None, None]


def test_only_the_wide_ai_question_is_kept():
    q = survey.QUESTIONS["use"]
    assert q.match("In the last two weeks, did this business use Super Intelligence or SI (formerly referred to as Artificial Intelligence or AI) in any of its business functions? (Examples")
    assert not q.match("In the last two weeks, did this business use Artificial Intelligence (AI) in producing goods or services?")


def book(folder, shift, swap=False):
    head = (["Sector"] if shift else []) + ["Question ID", "Question", "Answer ID", "Answer", "202602", "202601"]
    ask = "In the last two weeks, did this business use Artificial Intelligence in any of its business functions?"
    wb = Workbook()
    wb.remove(wb.active)
    for name, vals in (("Response Estimates", ["20.5%", "S"]), ("Response Standard Errors", ["0.5%", "S"])):
        ws = wb.create_sheet(name)
        ws.append(head)
        ws.append((["31"] if shift else []) + ["7", ask, "1", "No" if swap and "Errors" in name else "Yes", *vals])
        ws.append((["31"] if shift else []) + ["4", "Another question", "1", "Yes", "1%", "1%"])
    ws = wb.create_sheet("Collection and Reference Dates")
    ws.append(["Sample Year", "Cycle", "Panel", "Smpdt", "Collection Start", "Col End"])
    ws.append([3, 1, 1, "202601", "2025-12-29", "2026-01-11"])
    ws.append([3, 1, 2, "202602", "2026-01-12", "2026-01-25"])
    wb.save(folder / survey.FILES["sector" if shift else "national"][0])
    if shift:
        wb.save(folder / survey.FILES["subsector"][0])


def test_prepare_keeps_withheld_answers_as_blanks(tmp_path):
    book(tmp_path, 0)
    book(tmp_path, 1)
    assert survey.prepare(tmp_path, tmp_path / "data") == 6
    rows = survey.load(tmp_path / "data" / "ai_answers.csv")
    r = [x for x in rows if x["level"] == "sector"]
    assert [(x["round"], x["percent"], x["error"]) for x in r] == [("202601", None, None), ("202602", 20.5, 0.5)]


def test_prepare_stops_if_the_sheets_differ(tmp_path):
    book(tmp_path, 0, swap=True)
    with pytest.raises(ValueError, match="line up"):
        survey.prepare(tmp_path, tmp_path / "data")


def test_load_rejects_bad_files(tmp_path):
    f = tmp_path / "x.csv"
    for row in ("sector,31,202601,a,b,use,yes,140,1", "sector,31,202601,a,b,use,yes,14,1\nsector,31,202601,a,b,use,yes,14,1"):
        f.write_text(",".join(survey.FIELDS) + "\n" + row + "\n")
        with pytest.raises(ValueError):
            survey.load(f)


def test_the_saved_data_is_complete(rows):
    nat = [r for r in rows if r["level"] == "national"]
    assert len(nat) == 28 * 4 and all(r["percent"] is not None for r in nat)
    assert next(r["percent"] for r in nat if (r["round"], r["question"], r["answer"]) == ("202625", "use", "yes")) == 24.7