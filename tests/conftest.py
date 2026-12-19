"""Shared fixtures. Tests marked ``data`` need the generated legacy data (``make data``); they skip without it."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("LDK_DATA", ROOT / "data" / "generated"))
KEYS = ROOT / "answer-keys"


def pytest_collection_modifyitems(config, items):
    if (DATA / "snowflake").is_dir():
        return
    skip = pytest.mark.skip(reason=f"no generated data in {DATA}: run `make data`")
    for item in items:
        if "data" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def replay_run():
    from ldk.replay import run

    return run(DATA, KEYS, run_id="pytest")
