"""Handler tests with boto3 stubbed (no AWS needed)."""
import json
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import handlers  # noqa: E402


def _event(body=None, method="POST", path_params=None):
    return {"body": json.dumps(body or {}), "requestContext": {"http": {"method": method}}, "pathParameters": path_params or {}}


def test_draft_rejects_short_transcript():
    r = handlers.draft(_event({"transcript": "hi"}))
    assert r["statusCode"] == 400


def test_draft_uses_fallback_when_bedrock_unavailable(monkeypatch):
    monkeypatch.setattr(handlers, "_route_with_bedrock", lambda *a, **k: None)
    monkeypatch.setattr(handlers, "_translate", lambda text, lang: "अनुवाद")
    monkeypatch.setattr(handlers, "_save_case", lambda cid, res: None)
    r = handlers.draft(_event({"transcript": "garbage not collected for a week near the school", "language": "en"}))
    assert r["statusCode"] == 200
    body = json.loads(r["body"])
    assert body["fallback"] is True
    assert body["category"]["id"] == "municipal_garbage"
    assert body["complaint_user_lang"] == "garbage not collected for a week near the school" or body["complaint_user_lang"]
    assert body["case_id"]


def test_draft_with_model_output(monkeypatch):
    fake = {
        "category_id": "cybercrime", "language": "hi", "title": "UPI fraud", "facts": {"amount": "20000"},
        "missing_questions": [], "complaint_en": "Subject: UPI fraud of Rs 20000", "summary_user_lang": "1930 पर कॉल करें",
        "next_steps": ["1930 पर कॉल करें"], "urgent": True, "confidence": 0.93,
    }
    monkeypatch.setattr(handlers, "_route_with_bedrock", lambda *a, **k: dict(fake))
    monkeypatch.setattr(handlers, "_translate", lambda text, lang: "विषय: यूपीआई धोखाधड़ी")
    saved = {}
    monkeypatch.setattr(handlers, "_save_case", lambda cid, res: saved.update({cid: res}))
    r = handlers.draft(_event({"transcript": "mere account se 20000 kat gaye OTP bata diya tha", "language": "hi"}))
    body = json.loads(r["body"])
    assert body["urgent"] is True
    assert body["category"]["channels"][0]["label"].startswith("Call 1930")
    assert body["complaint_user_lang"].startswith("विषय")
    assert body["case_id"] in saved
    assert len(body["case_token"]) >= 32


def test_transcribe_router_dispatches_on_method(monkeypatch):
    calls = []
    monkeypatch.setattr(handlers, "transcribe", lambda e, c=None: calls.append("post") or {"statusCode": 202})
    monkeypatch.setattr(handlers, "transcribe_status", lambda e, c=None: calls.append("get") or {"statusCode": 200})
    handlers.transcribe_entry(_event(method="POST"))
    handlers.transcribe_entry(_event(method="GET", path_params={"job": "x"}))
    assert calls == ["post", "get"]


def test_upload_url_presigns(monkeypatch):
    fake_s3 = mock.Mock()
    fake_s3.generate_presigned_url.return_value = "https://s3/presigned"
    monkeypatch.setattr(handlers, "client", lambda name, region=None: fake_s3)
    r = handlers.upload_url(_event({"content_type": "audio/mp4"}))
    body = json.loads(r["body"])
    assert body["upload_url"] == "https://s3/presigned" and body["key"].endswith(".mp4")


def _health(monkeypatch, fake):
    monkeypatch.setattr(handlers, "client", lambda name, region=None: fake)
    r = handlers.transcribe_status(_event(method="GET", path_params={"job": "health"}))
    return r["statusCode"], json.loads(r["body"])


def test_transcribe_health_reports_available(monkeypatch):
    fake = mock.Mock()
    fake.list_transcription_jobs.return_value = {"TranscriptionJobSummaries": []}
    assert _health(monkeypatch, fake) == (200, {"available": True})


def test_transcribe_health_reports_blocked_account(monkeypatch):
    fake = mock.Mock()
    fake.list_transcription_jobs.side_effect = Exception("explicit deny in a service control policy")
    assert _health(monkeypatch, fake) == (200, {"available": False})
