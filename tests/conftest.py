from pathlib import Path

import pytest

from firstbloom import outlook, report

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def cfg():
    return report.config(ROOT)


@pytest.fixture(scope="session")
def rows():
    return report.data(ROOT)


@pytest.fixture(scope="session")
def full(rows, cfg):
    return outlook.study(rows, cfg)
