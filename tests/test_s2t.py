from pathlib import Path

import yaml

from ldk.s2t import check_against_code

ROOT = Path(__file__).resolve().parents[1]
MAPPING = ROOT / "mapping" / "source_to_target.yaml"


def test_mapping_matches_code():
    assert check_against_code(MAPPING, ROOT) == []


def test_drift_is_detected(tmp_path):
    m = yaml.safe_load(MAPPING.read_text())
    m["entities"][0]["columns"].append({"target": "column_nobody_writes", "source": "x", "rule": "x"})
    bad = tmp_path / "m.yaml"
    bad.write_text(yaml.safe_dump(m))
    assert any("column_nobody_writes" in p for p in check_against_code(bad, ROOT))


def test_every_trust_ledger_entity_is_mapped():
    from ldk.reconcile import ENTITIES

    assert {e["entity"] for e in yaml.safe_load(MAPPING.read_text())["entities"]} == set(ENTITIES)
