import math

import pandas as pd
import pytest

from ldk.parsing import norm_key, num, parse_date, parse_ts, pyn


@pytest.mark.parametrize("raw, expected", [("12.5", 12.5), ("-3", -3.0), (".5", 0.5), ("1e3", 1000.0)])
def test_num_reads_numbers(raw, expected):
    assert num(pd.Series([raw])).iloc[0] == expected


@pytest.mark.parametrize("raw", ["n/a", "1,234.00", "", None, "12 USD"])
def test_num_rejects_text(raw):
    assert math.isnan(num(pd.Series([raw])).iloc[0])


def test_parse_date_formats_and_ambiguity():
    d, amb = parse_date(pd.Series(["2026-04-01", "25/04/2026", "04/25/2026", "04/05/2026"]), ambiguous="%m/%d/%Y")
    assert list(d.dt.strftime("%Y-%m-%d")) == ["2026-04-01", "2026-04-25", "2026-04-25", "2026-04-05"]
    assert list(amb) == [False, False, False, True]


def test_parse_ts_formats():
    t = parse_ts(pd.Series(["2026-08-15T00:00:00Z", "15.08.2026 00:00", "08/15/2026 00:00", "2026-08-15", "garbage"]))
    assert t.iloc[:4].dt.strftime("%Y-%m-%d").tolist() == ["2026-08-15"] * 4
    assert pd.isna(t.iloc[4])


def test_keys():
    assert norm_key(pd.Series(["Sales-CRM ", "sales crm"])).nunique() == 1
    assert pyn("Data & Analytics") == "DATAANALYTICS" and pyn(None) == ""
