from pathlib import Path

from ldk.catalog import count_measures, load, parse_table, run

ROOT = Path(__file__).resolve().parents[1]


def test_model_has_48_described_measures():
    tables = load(ROOT)
    measures = [m for t in tables for m in t.measures]
    assert count_measures(ROOT) == len(measures) == 48
    assert all(m["description"] for m in measures)


def test_generated_docs_are_current():
    assert run(ROOT, ROOT / "docs" / "data", check=True) == []


def test_multiline_measure_is_parsed():
    t = parse_table(
        "table x\n\t/// Says hi.\n\tmeasure 'A b' =\n\t\t\tSWITCH(1,\n\t\t\t 1, \"hi\")\n\t\tdisplayFolder: F\n"
    )
    m = t.measures[0]
    assert (m["name"], m["description"], m["displayFolder"]) == ("A b", "Says hi.", "F")
    assert m["expression"].startswith("SWITCH(1,")
