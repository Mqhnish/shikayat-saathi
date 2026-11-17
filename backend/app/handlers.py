"""Lambda handlers behind the HTTP API.

POST /upload-url        → presigned S3 PUT for the recorded audio
POST /transcribe        → start an Amazon Transcribe job (automatic Indian-language identification)
GET  /transcribe/{job}  → job status + transcript
POST /draft             → Bedrock routing + complaint draft, Translate for the local-language copy, save case
POST /speak             → Polly audio of the local-language summary (presigned URL)
GET  /case/{id}         → stored case
GET  /stats             → anonymous counters for the impact panel

Every handler is a plain function so it can be unit-tested and served by scripts/local_dev.py without AWS.
"""
from __future__ import annotations

import json
import logging
import os
import time
import uuid
from decimal import Decimal
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from . import routing

log = logging.getLogger()
log.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

AUDIO_BUCKET = os.environ.get("AUDIO_BUCKET", "")
CASES_TABLE = os.environ.get("CASES_TABLE", "")
BEDROCK_REGION = os.environ.get("BEDROCK_REGION", "us-east-1")
POLLY_VOICE_ID = os.environ.get("POLLY_VOICE_ID", "Kajal")
TRANSCRIBE_LANGS = ["hi-IN", "en-IN", "mr-IN", "ta-IN", "te-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "pa-IN"]

_clients: dict[str, Any] = {}


def client(name: str, region: str | None = None):
    key = f"{name}:{region or ''}"
    if key not in _clients:
        _clients[key] = boto3.client(name, region_name=region) if region else boto3.client(name)
    return _clients[key]


# ---------- helpers ----------

def _resp(status: int, body: Any) -> dict[str, Any]:
    return {"statusCode": status, "headers": {"content-type": "application/json", "access-control-allow-origin": "*"}, "body": json.dumps(body, ensure_ascii=False, default=_json_default)}


def _json_default(o: Any):
    if isinstance(o, Decimal):
        return float(o)
    raise TypeError(str(type(o)))


def _body(event: dict[str, Any]) -> dict[str, Any]:
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        import base64
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        return json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        return {}


def _path_param(event: dict[str, Any], name: str) -> str:
    return (event.get("pathParameters") or {}).get(name, "")


# ---------- handlers ----------

def upload_url(event, _ctx=None):
    body = _body(event)
    ext = {"audio/webm": "webm", "audio/mp4": "mp4", "audio/mpeg": "mp3", "audio/wav": "wav", "audio/ogg": "ogg"}.get(body.get("content_type", "audio/webm"), "webm")
    key = f"audio/{time.strftime('%Y%m%d')}/{uuid.uuid4()}.{ext}"
    url = client("s3").generate_presigned_url(
        "put_object", Params={"Bucket": AUDIO_BUCKET, "Key": key, "ContentType": body.get("content_type", "audio/webm")}, ExpiresIn=300
    )
    return _resp(200, {"upload_url": url, "key": key})


def transcribe(event, _ctx=None):
    body = _body(event)
    key = body.get("key", "")
    if not key.startswith("audio/"):
        return _resp(400, {"error": "key required"})
    job = f"ss-{uuid.uuid4().hex[:12]}"
    fmt = key.rsplit(".", 1)[-1]
    params: dict[str, Any] = {
        "TranscriptionJobName": job,
        "Media": {"MediaFileUri": f"s3://{AUDIO_BUCKET}/{key}"},
        "MediaFormat": {"mp3": "mp3", "mp4": "mp4", "wav": "wav", "webm": "webm", "ogg": "ogg"}.get(fmt, "webm"),
        "OutputBucketName": AUDIO_BUCKET,
        "OutputKey": f"transcripts/{job}.json",
    }
    hinted = body.get("language")
    if hinted and f"{hinted}-IN" in TRANSCRIBE_LANGS:
        params["LanguageCode"] = f"{hinted}-IN"
    else:
        params["IdentifyLanguage"] = True
        params["LanguageOptions"] = TRANSCRIBE_LANGS
    client("transcribe").start_transcription_job(**params)
    return _resp(202, {"job": job})


def transcribe_status(event, _ctx=None):
    job = _path_param(event, "job")
    r = client("transcribe").get_transcription_job(TranscriptionJobName=job)["TranscriptionJob"]
    status = r["TranscriptionJobStatus"]
    out: dict[str, Any] = {"job": job, "status": status.lower()}
    if status == "COMPLETED":
        obj = client("s3").get_object(Bucket=AUDIO_BUCKET, Key=f"transcripts/{job}.json")
        data = json.loads(obj["Body"].read())
        out["transcript"] = data["results"]["transcripts"][0]["transcript"]
        out["language"] = (r.get("LanguageCode") or "hi-IN").split("-")[0]
    elif status == "FAILED":
        out["error"] = r.get("FailureReason", "transcription failed")
    return _resp(200, out)


# Route GET /transcribe/{job} and POST /transcribe to the same Lambda.
def _transcribe_router(event, ctx=None):
    method = (event.get("requestContext", {}).get("http", {}).get("method") or event.get("httpMethod") or "POST").upper()
    return transcribe_status(event, ctx) if method == "GET" else transcribe(event, ctx)


def draft(event, _ctx=None):
    body = _body(event)
    transcript = (body.get("transcript") or "").strip()
    if len(transcript) < 5:
        return _resp(400, {"error": "transcript too short"})
    lang_hint = body.get("language")
    prior = body.get("answers") or None
    case_id = body.get("case_id") or uuid.uuid4().hex[:10]
    t0 = time.time()
    result = _route_with_bedrock(transcript, lang_hint, prior)
    if result is None:
        lang = lang_hint if lang_hint in routing.SUPPORTED_LANGS else None
        transcript_en = _translate_to_en(transcript, lang) if lang and lang != "en" else None
        result = routing.fallback_result(transcript, lang_hint, prior, transcript_en)
    result = routing.enrich(result)
    result["complaint_user_lang"] = _translate(result["complaint_en"], result["language"])
    result["case_id"] = case_id
    result["elapsed_ms"] = int((time.time() - t0) * 1000)
    result["transcript"] = transcript
    _save_case(case_id, result)
    return _resp(200, result)


def _route_with_bedrock(transcript: str, lang_hint: str | None, prior: dict[str, str] | None) -> dict[str, Any] | None:
    system, messages = routing.build_messages(transcript, lang_hint, prior)
    try:
        r = client("bedrock-runtime", BEDROCK_REGION).converse(
            modelId=routing.model_id(), system=[{"text": system}], messages=messages,
            inferenceConfig={"maxTokens": 1200, "temperature": 0.2},
        )
        text = "".join(p.get("text", "") for p in r["output"]["message"]["content"])
        return routing.parse_model_json(text)
    except (ClientError, BotoCoreError, ValueError, KeyError) as e:  # pragma: no cover - network
        log.warning("bedrock failed, using fallback: %s", e)
        return None


def _translate(text: str, lang: str) -> str:
    if lang == "en" or not text:
        return text
    try:
        r = client("translate").translate_text(Text=text[:4800], SourceLanguageCode="en", TargetLanguageCode=lang)
        return r["TranslatedText"]
    except (ClientError, BotoCoreError) as e:  # pragma: no cover - network
        log.warning("translate failed: %s", e)
        return ""


def _translate_to_en(text: str, lang: str) -> str | None:
    try:
        r = client("translate").translate_text(Text=text[:4800], SourceLanguageCode=lang, TargetLanguageCode="en")
        return r["TranslatedText"]
    except (ClientError, BotoCoreError) as e:  # pragma: no cover - network
        log.warning("translate to en failed: %s", e)
        return None


def _save_case(case_id: str, result: dict[str, Any]) -> None:
    if not CASES_TABLE:
        return
    item = {
        "case_id": case_id, "created_at": int(time.time()), "expires_at": int(time.time()) + 30 * 86400,
        "category_id": result["category_id"], "language": result["language"], "title": result["title"],
        "urgent": result["urgent"], "confidence": Decimal(str(result["confidence"])), "fallback": bool(result.get("fallback")),
        "payload": json.dumps({k: v for k, v in result.items() if k not in {"transcript"}}, ensure_ascii=False),
        "elapsed_ms": result.get("elapsed_ms", 0),
    }
    try:
        boto3.resource("dynamodb").Table(CASES_TABLE).put_item(Item=item)
    except (ClientError, BotoCoreError) as e:  # pragma: no cover - network
        log.warning("dynamodb put failed: %s", e)


def speak(event, _ctx=None):
    body = _body(event)
    text = (body.get("text") or "").strip()[:2500]
    lang = body.get("language", "hi")
    if not text:
        return _resp(400, {"error": "text required"})
    voice, engine, lang_code = _voice_for(lang)
    try:
        r = client("polly").synthesize_speech(Text=text, OutputFormat="mp3", VoiceId=voice, Engine=engine, LanguageCode=lang_code)
        key = f"tts/{uuid.uuid4().hex}.mp3"
        client("s3").put_object(Bucket=AUDIO_BUCKET, Key=key, Body=r["AudioStream"].read(), ContentType="audio/mpeg")
        url = client("s3").generate_presigned_url("get_object", Params={"Bucket": AUDIO_BUCKET, "Key": key}, ExpiresIn=3600)
        return _resp(200, {"audio_url": url, "voice": voice})
    except (ClientError, BotoCoreError) as e:  # pragma: no cover - network
        log.warning("polly failed: %s", e)
        return _resp(503, {"error": "speech unavailable"})


def _voice_for(lang: str) -> tuple[str, str, str]:
    # Polly voices with Indian-language support (Nov 2026 catalogue): Kajal (hi-IN/en-IN neural), Aditi (hi-IN standard), Raveena (en-IN standard).
    if lang in {"hi", "en"}:
        return POLLY_VOICE_ID, "neural", "hi-IN" if lang == "hi" else "en-IN"
    return "Kajal", "neural", "en-IN"  # other languages: read the English summary; local TTS voices vary by region


def get_case(event, _ctx=None):
    case_id = _path_param(event, "id")
    r = boto3.resource("dynamodb").Table(CASES_TABLE).get_item(Key={"case_id": case_id})
    item = r.get("Item")
    if not item:
        return _resp(404, {"error": "not found"})
    payload = json.loads(item["payload"])
    payload["case_id"] = case_id
    return _resp(200, payload)


def stats(_event=None, _ctx=None):
    """Anonymous aggregate for the impact panel: how many complaints were routed, by category and language."""
    table = boto3.resource("dynamodb").Table(CASES_TABLE)
    items = table.scan(ProjectionExpression="category_id, #l, urgent, fallback, elapsed_ms", ExpressionAttributeNames={"#l": "language"}).get("Items", [])
    by_cat: dict[str, int] = {}
    by_lang: dict[str, int] = {}
    elapsed = []
    for it in items:
        by_cat[it["category_id"]] = by_cat.get(it["category_id"], 0) + 1
        by_lang[it["language"]] = by_lang.get(it["language"], 0) + 1
        if it.get("elapsed_ms"):
            elapsed.append(int(it["elapsed_ms"]))
    return _resp(200, {"total": len(items), "by_category": by_cat, "by_language": by_lang, "median_ms": sorted(elapsed)[len(elapsed) // 2] if elapsed else None})


# SAM wires /transcribe (POST) and /transcribe/{job} (GET) to the same function name; dispatch on method.
transcribe_entry = _transcribe_router
