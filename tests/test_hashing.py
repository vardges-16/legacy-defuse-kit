import hashlib

import pandas as pd

from ldk.hashing import LEDGER_COLS, data_columns, hash_columns, hash_pii, with_row_hash


def test_hash_matches_spark_rule():
    df = pd.DataFrame({"a": ["x"], "b": [None]})
    assert hash_columns(df, ["a", "b"]).iloc[0] == hashlib.sha256(b"x||<null>").hexdigest()


def test_ledger_columns_do_not_change_the_hash():
    df = pd.DataFrame({"a": ["1"], "b": ["2"]})
    tagged = df.assign(_source_file="f.csv", _ingested_at="now", _run_id="r")
    assert with_row_hash(df)["_row_hash"].iloc[0] == with_row_hash(tagged)["_row_hash"].iloc[0]
    assert not set(data_columns(tagged)) & set(LEDGER_COLS)


def test_any_value_change_changes_the_hash():
    a = with_row_hash(pd.DataFrame({"a": ["1"], "b": ["2"]}))["_row_hash"].iloc[0]
    b = with_row_hash(pd.DataFrame({"a": ["1"], "b": ["3"]}))["_row_hash"].iloc[0]
    assert a != b


def test_pii_is_hashed_case_and_space_insensitive():
    out = hash_pii(pd.DataFrame({"e": [" Ann@Zontique.com", "ann@zontique.com"]}), ["e"])
    assert out["e"].nunique() == 1 and "@" not in out["e"].iloc[0]
