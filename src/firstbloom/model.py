"""The outlook as an Excel file with live formulas, so a sales or strategy team can add its own accounts."""
from __future__ import annotations

from pathlib import Path


def write(path: Path, s: dict) -> None:
    from openpyxl import Workbook
    from openpyxl.formatting.rule import DataBarRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = "Outlook"
    head = ["Industry", "Use AI now %", "Plan to use in six months %", "Unsure %", "Forecast %", "Low %", "High %", "New users per 100 firms", "Your accounts", "Accounts likely to start", "Rank"]
    ws.append(head)
    n = len(s["outlook"]) + 1
    for i, r in enumerate(s["outlook"], 2):
        ws.append([r["name"], r["use"], r["plan"], r["unsure"], f"=C{i}+Inputs!$B$2", f"=E{i}+Inputs!$B$3", f"=E{i}+Inputs!$B$4", f"=MAX(0,E{i}-B{i})", 100, f"=I{i}*H{i}/100", f"=RANK(J{i},$J$2:$J${n})"])
        ws[f"I{i}"].fill = PatternFill("solid", fgColor="FFF2B3")
    for c in ws[1]:
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="3B1430"), Alignment(wrap_text=True, vertical="center")
    for k in range(1, 12):
        ws.column_dimensions[get_column_letter(k)].width = 30 if k == 1 else 13
        for row in range(2, n + 1):
            ws.cell(row, k).number_format = "0.0" if k in range(2, 9) or k == 10 else "0"
    ws.row_dimensions[1].height = 48
    ws.freeze_panes = "B2"
    ws.conditional_formatting.add(f"J2:J{n}", DataBarRule("num", 0, "max", color="E0246A"))
    q = wb.create_sheet("Inputs")
    for row in (["Setting", "Value", "What it does"],
                ["Adjust the forecast by (points)", 0, "0 means: believe the industry's own plan. Raise it if you think firms will again do more than they say."],
                ["Low end (points)", s["band"][0], "In past tests, 1 result in 10 fell further below the plan than this."],
                ["High end (points)", s["band"][1], "In past tests, 1 result in 10 rose further above the plan than this."],
                ["Your accounts", "see Outlook", "Type the number of client firms you have in each industry in the yellow column. 100 each is only a placeholder."]):
        q.append(row)
    for c in q[1]:
        c.font = Font(bold=True)
    q["B2"].fill = PatternFill("solid", fgColor="FFF2B3")
    for k, w in zip("ABC", (32, 13, 100), strict=True):
        q.column_dimensions[k].width = w
    t = wb.create_sheet("Past tests")
    t.append(["Plans made from", "to", "Checked from", "to", "Average miss of the plan", "Average miss of 'no change'", "Industries above their plan", "Rise: most planning", "Rise: average industry", "Rise: most unsure"])
    for x in s["tests"]:
        t.append([*x["from"], *x["to"], x["miss"]["plan"], x["miss"]["same"], x["above_plan"], x["picked"]["plan"], x["average"], x["picked"]["unsure"]])
    for c in t[1]:
        c.font, c.alignment = Font(bold=True), Alignment(wrap_text=True)
    for k in range(1, 11):
        t.column_dimensions[get_column_letter(k)].width = 16
    wb.save(path)