"""End to end on the generated data: the same numbers the Fabric run produced, and the answer keys."""

import json

import pytest

from ldk.reconcile import ENTITIES
from ldk.replay import certificate, write_evidence
from ldk.selftest import selftest

pytestmark = pytest.mark.data


def test_certificate_issued(replay_run):
    failed = [f"{c.entity}: {c.name} ({c.left} vs {c.right})" for c in replay_run.checks if c.status != "PASS"]
    assert not failed, failed
    assert replay_run.verdict == "ISSUED"


def test_trust_ledger_checks_cover_every_entity(replay_run):
    core = [c for c in replay_run.checks if c.group in {"1", "2", "3"}]
    assert len(core) == 35
    assert {c.entity for c in core} == set(ENTITIES)


def test_every_ledger_step_balances(replay_run):
    assert replay_run.ledger.frame("load")["balanced"].all()


@pytest.mark.parametrize(
    "entity, rows", [("cost", 275649), ("budget", 577), ("vm_backup_jobs", 11098), ("license_installations", 177)]
)
def test_source_row_counts(replay_run, entity, rows):
    assert replay_run.bronze.source_rows[entity] == rows


def test_known_defects_are_handled(replay_run):
    L = replay_run.ledger
    assert len(L.hashes("cost", "merge")) == 277  # one re-run export file
    assert len(L.hashes("license_installations", "merge")) == 3
    gaps = L.frame("gaps")
    missing_files = set(gaps.loc[gaps["gap_type"] == "MISSING_DAILY_FILE", "expected_key"])
    assert missing_files == {"2026-07-27", "2026-09-21", "2026-10-12"}


def test_pii_never_reaches_silver(replay_run):
    apps = replay_run.silver["silver_cmdb_applications"]
    assert not apps["owner_email_hash"].astype(str).str.contains("@").any()


def test_every_planted_defect_is_caught(replay_run):
    missed = [t["defect"] for t in selftest(replay_run) if not t["caught"]]
    assert not missed, missed


def test_certificate_file_verifies(replay_run, tmp_path):
    from ldk.certificate import verify

    path = write_evidence(replay_run, tmp_path)
    assert verify(path)[0]
    assert json.loads(path.read_text())["verdict"] == certificate(replay_run)["verdict"]


def test_contracts_hold_on_silver(replay_run):
    group5 = [c for c in replay_run.checks if c.group == "5"]
    assert len(group5) >= 30 and all(c.status == "PASS" for c in group5)
