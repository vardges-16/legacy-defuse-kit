import json

from ldk.certificate import seal, verify


def test_seal_and_verify(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps(seal({"verdict": "ISSUED", "checks": [1, 2]})))
    assert verify(p)[0]


def test_any_edit_breaks_the_seal(tmp_path):
    doc = seal({"verdict": "WITHHELD", "checks": [1, 2]})
    doc["verdict"] = "ISSUED"
    p = tmp_path / "c.json"
    p.write_text(json.dumps(doc))
    ok, stated, actual = verify(p)
    assert not ok and stated != actual
