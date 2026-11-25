import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import routing  # noqa: E402


def test_kb_loads_and_has_core_categories():
    ids = {c["id"] for c in routing.knowledge()["categories"]}
    assert {"cybercrime", "consumer", "municipal_garbage", "scholarship", "general_cpgrams"} <= ids
    for c in routing.knowledge()["categories"]:
        assert c["channels"] and c["required_details"] and c["timeline"]


def test_keyword_route_hindi_and_english():
    assert routing.keyword_route("मेरे मोहल्ले में तीन दिन से कचरा नहीं उठा")["id"] == "municipal_garbage"
    assert routing.keyword_route("Someone called pretending to be from the bank and I lost 20000 via UPI OTP")["id"] == "cybercrime"
    assert routing.keyword_route("my NSP scholarship is not credited since last year")["id"] == "scholarship"
    assert routing.keyword_route("completely unrelated text about weather")["id"] == "general_cpgrams"


def test_parse_model_json_tolerates_fences_and_fixes_bad_category():
    raw = "Here you go:\n```json\n" + json.dumps({
        "category_id": "not_a_real_id", "language": "xx", "title": "t", "facts": {"a": 1},
        "missing_questions": ["q1"], "complaint_en": "Subject: garbage not collected ... kachra", "summary_user_lang": "कचरा",
        "next_steps": ["s"], "urgent": "yes", "confidence": "0.9",
    }) + "\n```"
    obj = routing.parse_model_json(raw)
    assert obj["category_id"] == "municipal_garbage"
    assert obj["language"] == "hi"
    assert obj["facts"] == {"a": "1"}
    assert obj["urgent"] is True
    assert obj["confidence"] == 0.9


def test_parse_model_json_requires_keys():
    try:
        routing.parse_model_json('{"category_id": "consumer"}')
        assert False, "should raise"
    except ValueError as e:
        assert "missing keys" in str(e)


def test_fallback_result_is_complete_and_marked():
    r = routing.enrich(routing.fallback_result("ATM ne paise kaat liye par cash nahi aaya, bank 10 din se reverse nahi kar raha", "hi"))
    assert r["fallback"] is True
    assert r["category"]["id"] == "banking"
    assert "Subject:" in r["complaint_en"] and r["complaint_en"].startswith("To\n")
    assert r["category"]["channels"][0]["label"]


def test_prompt_contains_entire_kb_and_transcript():
    system, msgs = routing.build_messages("street light near bus stop broken", "en", {"since when?": "2 weeks"})
    text = msgs[0]["content"][0]["text"]
    assert "id=municipal_streetlight" in text and "street light near bus stop" in text and "2 weeks" in text
    assert "Output ONLY a JSON" in system


def test_model_letter_is_cleaned_and_composed_in_order():
    raw = json.dumps({
        "category_id": "municipal_garbage", "language": "hi", "title": "Garbage", "facts": {"location": "Sector 12"},
        "missing_questions": [], "summary_user_lang": "x", "next_steps": [], "urgent": False, "confidence": 0.8,
        "letter": {
            "subject": "Subject: Garbage not collected for three days, Sector 12, Noida",
            "paragraphs": ["Respected Sir/Madam,", "Household waste has not been collected since 14 November."],
            "requests": ["Clear the garbage", "Restore daily collection."],
            "details": [["location with landmark", "Sector 12, near the school"], ["how long uncollected", None], {"label": "Ward", "value": "null"}],
            "enclosures": ["Photo of the heap"],
        },
    })
    obj = routing.enrich(routing.parse_model_json(raw))
    L = obj["letter"]
    assert L["subject"].startswith("Garbage") and len(L["paragraphs"]) == 1  # greeting dropped
    assert L["details"][1] == ["How long uncollected", None] and L["details"][2] == ["Ward", None]
    text = obj["complaint_en"]
    order = ["To\nThe Sanitary Inspector", "Date: ", "Subject: Garbage not collected", "Respected Sir/Madam,",
             "Household waste", "I request you to:\n1. Clear the garbage.\n2. Restore daily collection.",
             "Location with landmark: Sector 12, near the school", "How long uncollected: [how long uncollected]",
             "Enclosures:\n1. Photo of the heap", "Yours faithfully,", "[Your name]"]
    pos = [text.index(x) for x in order]
    assert pos == sorted(pos)


def test_fallback_uses_answers_and_translation_and_invents_nothing():
    r = routing.enrich(routing.fallback_result("हमारे मोहल्ले में कचरा नहीं उठा", "hi",
                                               {"location with landmark?": "Sector 12, near DPS"},
                                               "Garbage has not been collected in our neighbourhood"))
    t = r["complaint_en"]
    assert "Location with landmark: Sector 12, near DPS" in t
    assert "Garbage has not been collected in our neighbourhood." in t
    assert "कचरा" not in t  # translation used instead of pasting Hindi
    assert "location with landmark?" not in r["missing_questions"]
    assert "Photo" in t.split("Enclosures:")[1]
    no_tr = routing.enrich(routing.fallback_result("हमारे मोहल्ले में कचरा नहीं उठा", "hi"))["complaint_en"]
    assert "In my own words (Hindi)" in no_tr and "Garbage not collected" in no_tr


def test_legacy_complaint_en_still_accepted():
    raw = json.dumps({"category_id": "consumer", "language": "en", "title": "t", "facts": {}, "missing_questions": [],
                      "complaint_en": "Subject: refund", "summary_user_lang": "s", "next_steps": [], "urgent": False, "confidence": 0.5})
    assert routing.enrich(routing.parse_model_json(raw))["complaint_en"] == "Subject: refund"


def test_new_categories_route_and_are_sourced():
    assert routing.keyword_route("got an e-challan for overspeeding but my car was parked at home that day")["id"] == "traffic_challan"
    assert routing.keyword_route("मेरी बाइक का चालान गलत कट गया, मैं उस दिन शहर में था ही नहीं")["id"] == "traffic_challan"
    assert routing.keyword_route("health insurance claim rejected by the insurer after hospital discharge")["id"] == "insurance"
    assert routing.keyword_route("Jio network has had no signal in our area for a week, call drop all the time")["id"] == "telecom"
    assert routing.keyword_route("getting spam call from telemarketing numbers every day despite DND")["id"] == "telecom"
    # a fraud caller "claiming to be from the bank" must still go to cyber crime, not insurance
    assert routing.keyword_route("a man claiming to be from the bank asked my OTP and money deducted via UPI")["id"] == "cybercrime"
    for cid in ("traffic_challan", "insurance", "telecom"):
        c = routing.category_by_id(cid)
        assert c["sources"] and all(s.startswith("https://") for s in c["sources"])
        assert all(ch["url"] == "" or ch["url"].startswith("https://") for ch in c["channels"])


def test_channels_always_come_from_kb_not_model():
    raw = json.dumps({"category_id": "insurance", "language": "en", "title": "t", "facts": {}, "missing_questions": [],
                      "complaint_en": "Subject: claim", "summary_user_lang": "Call 1800-000-0000 or visit fake-insurance-help.com",
                      "next_steps": ["visit fake-insurance-help.com"], "urgent": False, "confidence": 0.9,
                      "category": {"channels": [{"label": "fake", "url": "https://fake-insurance-help.com"}]}})
    obj = routing.enrich(routing.parse_model_json(raw))
    assert obj["category"]["channels"] == routing.category_by_id("insurance")["channels"]
