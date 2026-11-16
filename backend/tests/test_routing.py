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
    assert "Subject:" in r["complaint_en"]
    assert r["category"]["channels"][0]["label"]


def test_prompt_contains_entire_kb_and_transcript():
    system, msgs = routing.build_messages("street light near bus stop broken", "en", {"since when?": "2 weeks"})
    text = msgs[0]["content"][0]["text"]
    assert "id=municipal_streetlight" in text and "street light near bus stop" in text and "2 weeks" in text
    assert "Output ONLY a JSON" in system
