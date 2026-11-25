"""Offline router generalisation checks.

The regression sentences below each reproduced a real misroute in the tuned keyword fallback (25 Nov 2026): a single
ambiguous word ("claim", "fraud", "recharge", "transfer", முதியோர்) short-circuited the route despite clear evidence
for another category. They are synthetic and were written after the 60-case development set was tuned.

holdout_cases.json is a separate held-out set: it is measured here but must not be used to choose routing cues.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import routing  # noqa: E402

REGRESSIONS = [
    ("I raised a claim with my bank for the failed ATM withdrawal of 5000 but it is still not reversed", "banking"),
    ("I claimed a correction of my wrong electricity bill at the office two months ago and nothing happened", "electricity"),
    ("My health insurance claim was rejected because the company says it suspects fraud in the hospital bill", "insurance"),
    ("Online shopping fraud: the seller sent a brick instead of the phone I ordered and refuses a refund", "consumer"),
    ("My FASTag recharge failed but the money was debited from my bank account and not credited back", "banking"),
    ("My college has not issued my transfer certificate, it has been pending for two months", "college_campus"),
    ("முதியோர் இல்லத்தில் ஒரு வாரமாக குடிநீர் வரவில்லை", "municipal_water"),
    ("I tried to pay my electricity bill through the official link, the payment failed and now the power is cut", "electricity"),
    ("I want information under RTI about the tender for our village road", "rti"),
    ("Someone pretending to be from customer care sent a link and 8000 rupees went from my account", "cybercrime"),
    ("My bike was stolen from outside the railway station parking last night", "police"),
]


@pytest.mark.parametrize("text,category", REGRESSIONS)
def test_single_ambiguous_word_does_not_override_evidence(text, category):
    assert routing.keyword_route(text)["id"] == category


def test_holdout_routing_floor():
    cases = json.loads((Path(__file__).parent / "holdout_cases.json").read_text(encoding="utf-8"))["cases"]
    assert len(cases) == 24
    hits = sum(routing.keyword_route(c["transcript"])["id"] in [c["expected_category"], *c.get("also_ok", [])]
               for c in cases)
    # Measured 25 Nov 2026 after the scoring fix: 17/24 (original router 10/24, tuned router 16/24).
    assert hits >= 17
