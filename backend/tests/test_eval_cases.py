"""The eval set stays well-formed and the offline keyword fallback does not get worse on it."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import routing  # noqa: E402

CASES = json.loads((Path(__file__).parent / "eval_cases.json").read_text(encoding="utf-8"))["cases"]


def test_eval_cases_are_well_formed():
    assert len(CASES) >= 60
    assert len({c["id"] for c in CASES}) == len(CASES)
    langs = Counter(c["language"] for c in CASES)
    assert {"hi", "mr", "ta", "en"} <= set(langs)
    kb_ids = {c["id"] for c in routing.knowledge()["categories"]}
    assert {c["expected_category"] for c in CASES} == kb_ids  # every category is covered
    for c in CASES:
        cat = routing.category_by_id(c["expected_category"])
        assert all(a in kb_ids for a in c.get("also_ok", []))
        assert c["urgent"] == bool(cat.get("urgent"))
        assert set(c["said"]) <= set(cat["required_details"])
        assert len(c["transcript"]) >= 20


def test_keyword_fallback_does_not_regress():
    # Baseline measured 25 Nov 2026 (docs/EVAL.md): 33/60 strict with no translation. Raise this when it improves.
    hits = sum(routing.keyword_route(c["transcript"])["id"] == c["expected_category"] for c in CASES)
    assert hits >= 33
