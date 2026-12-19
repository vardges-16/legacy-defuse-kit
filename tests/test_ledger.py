import pandas as pd

from ldk.hashing import with_row_hash
from ldk.ledger import Ledger


def frame():
    return with_row_hash(pd.DataFrame({"k": ["a", "a", "b", None, None], "v": [2, 1, 3, 4, 5]}))


def test_dedupe_keeps_first_by_order_and_logs_survivor():
    L = Ledger("t")
    kept, n = L.dedupe(frame(), "e", ["k"], order_by=["v"])
    assert n == 2 and sorted(kept["v"]) == [1, 3, 4]
    survivor = kept.loc[kept["k"] == "a", "_row_hash"].iloc[0]
    assert {
        m["survivor_hash"] for m in L.merges if m["_row_hash"] in set(frame()["_row_hash"][frame()["k"] == "a"])
    } == {survivor}


def test_nulls_sort_first_like_spark():
    L = Ledger("t")
    df = with_row_hash(pd.DataFrame({"k": ["x", "x"], "o": [None, "1"]}))
    kept, _ = L.dedupe(df, "e", ["k"], order_by=["o"])
    assert kept["o"].isna().all()


def test_every_row_ends_in_one_place():
    L = Ledger("t")
    df = frame()
    bad = df["v"] == 5
    q = L.quarantine(df[bad], "e", "BAD")
    kept, m = L.dedupe(df[~bad], "e", ["k"])
    assert L.log_step("silver", "e", "s", "t", rows_out=len(kept), rows_in=len(df), quarantined=q, merged=m)
    assert set(kept["_row_hash"]) | L.hashes("e", "quarantine") | L.hashes("e", "merge") == set(df["_row_hash"])


def test_unbalanced_step_is_reported():
    assert not Ledger("t").log_step("silver", "e", "s", "t", rows_out=9, rows_in=10)
