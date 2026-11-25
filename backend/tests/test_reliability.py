"""Regressions for interrupted follow-ups, misleading guidance and unowned case access."""
import json
import sys
import time
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import handlers, routing


def event(body, token=None):
    return {"body": json.dumps(body), "headers": {"X-Case-Token": token} if token else {}}


@pytest.fixture
def store(monkeypatch):
    items = {}
    table = Mock()
    table.put_item.side_effect = lambda **kw: items.update({kw["Item"]["case_id"]: kw["Item"]})
    table.get_item.side_effect = lambda **kw: {"Item": items[kw["Key"]["case_id"]]} if kw["Key"]["case_id"] in items else {}
    monkeypatch.setattr(handlers, "CASES_TABLE", "test-cases")
    monkeypatch.setattr(handlers.boto3, "resource", lambda name: Mock(Table=lambda name: table))
    monkeypatch.setattr(handlers, "_route_with_bedrock", lambda *a: None)
    monkeypatch.setattr(handlers, "_translate", lambda text, lang: text if lang == "en" else "")
    monkeypatch.setattr(handlers, "_translate_to_en", lambda *a: None)
    return items


def submit(body, token=None):
    response = handlers.draft(event(body, token))
    assert response["statusCode"] == 200, response
    return json.loads(response["body"])


def test_refinement_preserves_answers_and_requires_ownership(store):
    text = "Garbage has not been collected near a school."
    first = submit({"transcript": text, "language": "en"})
    cid, token = first["case_id"], first["case_token"]
    assert first["case_saved"] is True
    saved = store[cid]
    assert "case_token" not in json.loads(saved["payload"])
    assert saved["case_token_hash"] != token
    assert handlers.draft(event({"transcript": text, "case_id": cid}))["statusCode"] == 404
    assert handlers.draft(event({"transcript": text, "case_id": cid}, "wrong"))["statusCode"] == 404
    second = submit({"transcript": text, "language": "en", "case_id": cid,
                     "answers": {"location with landmark?": "Near the school, Ward 8"}}, token)
    third = submit({"transcript": text, "language": "en", "case_id": cid,
                    "answers": {"how long uncollected?": "Five days"}}, token)
    assert "Near the school, Ward 8" in third["complaint_en"]
    assert "Five days" in third["complaint_en"]
    assert len(third["answers"]) == 2
    assert len(store) == 1


def test_get_case_needs_token_and_excludes_expired_and_legacy_cases(store):
    first = submit({"transcript": "The street light is broken", "language": "en"})
    e = {"pathParameters": {"id": first["case_id"]}, "headers": {}}
    assert handlers.get_case(e)["statusCode"] == 404
    e["headers"] = {"x-case-token": first["case_token"]}
    r = handlers.get_case(e)
    assert r["statusCode"] == 200
    assert "case_token" not in json.loads(r["body"])
    store[first["case_id"]]["expires_at"] = int(time.time()) - 1
    assert handlers.get_case(e)["statusCode"] == 404
    store[first["case_id"]]["expires_at"] = int(time.time()) + 60
    store[first["case_id"]].pop("case_token_hash")
    assert handlers.get_case(e)["statusCode"] == 404


def model_result():
    return {"category_id": "cybercrime", "language": "en", "title": "Fraud", "facts": {},
            "missing_questions": [], "summary_user_lang": "Call 99999 at fake-help.com",
            "next_steps": ["Pay the fake helpdesk"], "urgent": False, "confidence": 0.9,
            "letter": {"subject": "Fraud report", "paragraphs": ["I lost money after a fake bank call."],
                       "requests": ["Investigate the transaction"], "details": [], "enclosures": []}}


def test_guidance_and_urgent_are_kb_owned():
    result = routing.enrich(model_result())
    assert result["urgent"] is True
    assert result["next_steps"] == [ch["label"] for ch in routing.category_by_id("cybercrime")["channels"]]
    assert "99999" not in result["summary_user_lang"]
    assert "fake-help" not in json.dumps(result)


@pytest.mark.parametrize("text", ["Call 99999 to register this complaint.", "Please contact the helpline.",
                                  "Go to https://fake-help.com to recover funds.", "Use fake-help.com."])
def test_model_invented_letter_channels_are_rejected(text):
    result = model_result()
    result["letter"]["paragraphs"] = [text]
    with pytest.raises(ValueError):
        routing.validate_letter_channels(result)


def test_bad_model_letter_triggers_labelled_fallback(store, monkeypatch):
    fake = model_result()
    fake["letter"]["paragraphs"] = ["Call 99999 to recover the money."]
    monkeypatch.setattr(handlers, "_route_with_bedrock", lambda *a: fake)
    result = submit({"transcript": "Fraud caller stole my money after asking for OTP", "language": "en"})
    assert result["fallback"] is True
    assert result["urgent"] is True
    assert "99999" not in result["complaint_en"]


@pytest.mark.parametrize("text,category", [
    ("The power supply to our home has been off since morning.", "electricity"),
    ("Someone stole money from my bank account after a fake support call.", "cybercrime"),
    ("My UPI transfer is pending and the recipient has not received it.", "banking"),
    ("First I asked my company for help, now I need a refund for a defective product.", "consumer"),
    ("Please help with an RTI request about pothole repair records.", "rti"),
])
def test_ambiguous_fallback_intents(text, category):
    assert routing.keyword_route(text)["id"] == category


@pytest.mark.parametrize("body", [{"transcript": ["bad"]}, {"transcript": "a" * 12001},
                                  {"transcript": "A complaint", "answers": ["bad"]},
                                  {"transcript": "A complaint", "language": ["hi"]}])
def test_invalid_draft_inputs_are_client_errors(body):
    assert handlers.draft(event(body))["statusCode"] == 400


def test_unsupported_speech_never_calls_polly(monkeypatch):
    client = Mock(side_effect=AssertionError("must not call AWS"))
    monkeypatch.setattr(handlers, "client", client)
    assert handlers.speak(event({"text": "தமிழ்", "language": "ta"}))["statusCode"] == 400
    client.assert_not_called()


def test_multibyte_translation_chunks_preserve_input(monkeypatch):
    text = "ही माहिती मराठीत आहे. " * 700
    chunks = handlers._translation_chunks(text)
    assert "".join(chunks) == text
    assert len(chunks) > 1
    assert all(0 < len(c.encode("utf-8")) <= 10000 for c in chunks)
    translate = Mock()
    translate.translate_text.side_effect = lambda **kw: {"TranslatedText": kw["Text"]}
    monkeypatch.setattr(handlers, "client", lambda name: translate)
    assert handlers._translate_to_en(text, "mr") == "\n".join(chunks)
    assert translate.translate_text.call_count == len(chunks)


def test_storage_failure_does_not_pretend_case_was_saved(store, monkeypatch):
    monkeypatch.setattr(handlers, "_save_case", lambda *args: False)
    result = submit({"transcript": "Street light broken near a bus stop", "language": "en"})
    assert result["case_saved"] is False


def test_non_object_json_is_a_client_error():
    assert handlers.draft({"body": "[]"})["statusCode"] == 400


def test_fallback_does_not_treat_service_payments_or_landmarks_as_bank_disputes():
    assert routing.keyword_route("A pothole near the ATM has not been repaired")["id"] == "roads_potholes"
    assert routing.keyword_route("My recharge was paid through UPI but mobile data is not working")["id"] == "telecom"


def test_copy_of_invoice_is_not_an_information_request():
    assert routing.keyword_route("The shop refused my refund despite a copy of the invoice")["id"] == "consumer"


def test_aws_calls_fit_inside_the_http_api_30_second_window():
    handlers._clients.clear()
    try:
        bedrock = handlers.client("bedrock-runtime", "us-east-1").meta.config
        translate = handlers.client("translate", "ap-south-1").meta.config
    finally:
        handlers._clients.clear()
    assert bedrock.retries["total_max_attempts"] == 1
    assert bedrock.connect_timeout + bedrock.read_timeout <= 20
    assert translate.read_timeout <= 6 and translate.retries["total_max_attempts"] <= 2
    assert handlers.REQUEST_BUDGET_S < 30


def test_slow_model_still_returns_labelled_fallback_and_skips_optional_translation(store, monkeypatch):
    clock = {"now": 1_000_000.0}
    monkeypatch.setattr(handlers.time, "time", lambda: clock["now"])

    def slow_bedrock(*_a, **_k):
        clock["now"] += 20  # e.g. a read timeout after 18 s
        return None

    calls = []
    monkeypatch.setattr(handlers, "_route_with_bedrock", slow_bedrock)
    monkeypatch.setattr(handlers, "_translate", lambda text, lang: calls.append("to-" + lang) or "x")
    monkeypatch.setattr(handlers, "_translate_to_en", lambda text, lang: calls.append("to-en") or None)
    result = submit({"transcript": "कचरा पाँच दिन से नहीं उठा, गली नंबर 4", "language": "hi"})
    assert result["fallback"] is True and result["complaint_en"]
    assert calls == [] and result["complaint_user_lang"] == ""
