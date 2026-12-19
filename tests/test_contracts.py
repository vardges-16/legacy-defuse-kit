import pandas as pd

from ldk import contracts
from ldk.replay import CONTRACTS


def _contract(rule):
    return [
        {
            "id": "t",
            "schema": [
                {
                    "name": "t",
                    "properties": [{"name": "k", "required": True}],
                    "quality": [{"name": "r", "engine": "ldk", "implementation": rule, "mustBe": 0}],
                }
            ],
        }
    ]


def test_rule_passes_and_fails():
    df = {"t": pd.DataFrame({"k": [1, 2, 2]})}
    assert all(c.status == "PASS" for c in contracts.check(df, _contract("k > 0")))
    failed = [c for c in contracts.check(df, _contract("~duplicated(['k'])")) if c.status == "FAIL"]
    assert failed and failed[0].left == 2


def test_broken_rule_fails_loudly():
    out = contracts.check({"t": pd.DataFrame({"k": [1]})}, _contract("no_such_column > 0"))
    assert any(c.status == "FAIL" and "rule error" in c.note for c in out)


def test_missing_required_column_fails():
    out = contracts.check({"t": pd.DataFrame({"x": [1]})}, _contract("x > 0"))
    assert out[0].status == "FAIL"


def test_repo_contracts_are_odcs_v3():
    docs = contracts.load(CONTRACTS)
    assert len(docs) == 7
    assert all(d["apiVersion"].startswith("v3") and d["kind"] == "DataContract" for d in docs)
