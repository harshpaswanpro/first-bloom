"""firstbloom outlook | test | report | prepare"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import outlook, report, survey


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(prog="firstbloom", description="Which industry will take up AI next?")
    p.add_argument("--root", type=Path, default=Path.cwd())
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("outlook", help="where each industry should be six months from the latest round")
    c = sub.add_parser("test", help="check your own choice of industries on past rounds")
    c.add_argument("codes", nargs="+", help="industry codes, for example 31 51 61")
    sub.add_parser("report", help="write the results, chart, Excel model and pages")
    c = sub.add_parser("prepare", help="rebuild data/ from the official Excel files")
    c.add_argument("folder", type=Path)
    x = p.parse_args(argv)
    try:
        if x.cmd == "prepare":
            logging.info("saved %s answers", survey.prepare(x.folder, x.root / "data"))
            return 0
        if x.cmd == "report":
            s = report.write(x.root)
            logging.info("plans missed by %s points on average, 'no change' by %s", s["miss"]["plan"], s["miss"]["same"])
            return 0
        s = outlook.study(report.data(x.root), report.config(x.root))
        if x.cmd == "outlook":
            for r in s["outlook"]:
                print(f"{r['code']}  {r['name']:<30} now {r['use']:>4.1f}%   next {r['plan']:>4.1f}%   likely {r['low']:.0f} to {r['high']:.0f}%")
            return 0
        names = {r["code"]: r["name"] for r in s["outlook"]}
        bad = [c for c in x.codes if c not in names]
        if bad:
            raise ValueError(f"unknown industry {bad[0]}. Choose from: {', '.join(f'{k} {v}' for k, v in sorted(names.items()))}")
        for t in s["tests"]:
            rise = [r["rise"] for r in t["industries"] if r["code"] in x.codes]
            print(f"{t['from'][0]} to {t['to'][1]}: your choice rose {sum(rise) / len(rise):.1f} points, the average industry {t['average']:.1f}")
    except (ValueError, FileNotFoundError, KeyError) as err:
        logging.error("%s", err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())