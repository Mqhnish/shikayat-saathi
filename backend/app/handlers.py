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
import hashlib
import hmac
import logging
import os
import time
import uuid
import secrets
from decimal import Decimal
from typing import Any

import boto3
from botocore.config import Config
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

# API Gateway HTTP APIs stop waiting for an integration after 30 s, and that limit cannot be raised
# (https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-quotas.html). botocore's defaults
# (60 s read timeout, retries) could spend all of it on one slow Bedrock call, so the caller would get a gateway
# error instead of the labelled fallback. Bound every call so /draft always answers within the window.
REQUEST_BUDGET_S = 26
_CLIENT_CONFIG = {
    "bedrock-runtime": Config(connect_timeout=3, read_timeout=15, retries={"total_max_attempts": 1, "mode": "standard"}),
    # Presigned URLs must name the bucket's regional endpoint: outside us-east-1 a new bucket answers the global
    # endpoint with a 307 redirect, and the browser's audio PUT never lands.
    "s3": Config(connect_timeout=3, read_timeout=6, retries={"total_max_attempts": 2, "mode": "standard"},
                 signature_version="s3v4", s3={"addressing_style": "virtual"}),
}
_DEFAULT_CONFIG = Config(connect_timeout=3, read_timeout=6, retries={"total_max_attempts": 2, "mode": "standard"})


def client(name: str, region: str | None = None):
    key = f"{name}:{region or ''}"
    if key not in _clients:
        config = _CLIENT_CONFIG.get(name, _DEFAULT_CONFIG)
        home = os.environ.get("AWS_REGION")
        if name == "s3" and home and not region:
            _clients[key] = boto3.client("s3", region_name=home, endpoint_url=f"https://s3.{home}.amazonaws.com", config=config)
            return _clients[key]
        _clients[key] =boto3.client(name, region_name=region, config=config) if region else boto3.client(name, config=config)
    return _clients[key]


def _time_left(t0: float) -> float:
    return REQUEST_BUDGET_S - (time.time() - t0)


# ---------- helpers ----------

def _resp(status: int, body: Any) -> dict[str, Any]:
    return {"statusCode": status, "headers": {"content-type": "application/json", "access-control-allow-origin": "*", "cache-control": "no-store"}, "body": json.dumps(body, ensure_ascii=False, default=_json_default)}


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
        parsed = json.loads(raw) if raw else {}
        return parsed if isinstance(parsed, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _path_param(event: dict[str, Any], name: str) -> str:
    return (event.get("pathParameters") or {}).get(name, "")


def _request_token(event: dict[str, Any], body: dict | None = None) -> str:
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    value = headers.get("x-case-token") or (body or {}).get("case_token") or ""
    return value if isinstance(value, str) else ""


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _owned_case(case_id: str, token: str) -> dict | None:
    # A case ID is an identifier, not authorization. Legacy tokenless cases stay private.
    if not CASES_TABLE or not token or not isinstance(case_id, str) or len(case_id) > 64:
        return None
    item = boto3.resource("dynamodb").Table(CASES_TABLE).get_item(Key={"case_id": case_id}, ConsistentRead=True).get("Item")
    if not item or int(item.get("expires_at", 0)) <= time.time():
        return None
    if not hmac.compare_digest(str(item.get("case_token_hash", "")), _token_hash(token)):
        return None
    return json.loads(item["payload"])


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
    if job == "health":
        # Lets the frontend switch to on-device browser speech when the account cannot use Transcribe.
        try:
            client("transcribe").list_transcription_jobs(MaxResults=1)
            return _resp(200, {"available": True})
        except Exception as e:  # noqa: BLE001 - any failure means voice via Transcribe will not work
            log.warning("transcribe unavailable: %s", e)
            return _resp(200, {"available": False})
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
    transcript = body.get("transcript") or ""
    if not isinstance(transcript, str) or not 5 <= len(transcript.strip()) <= 12000:
        return _resp(400, {"error": "transcript must contain 5–12000 characters"})
    transcript = transcript.strip()
    lang_hint = body.get("language")
    if lang_hint is not None and (not isinstance(lang_hint, str) or lang_hint not in routing.SUPPORTED_LANGS):
        return _resp(400, {"error": "unsupported language"})
    prior = body.get("answers") or {}
    if not isinstance(prior, dict) or len(prior) > 24 or any(
        not isinstance(k, str) or not isinstance(v, str) or len(k) > 500 or len(v) > 2000
        for k, v in prior.items()
    ):
        return _resp(400, {"error": "invalid follow-up answers"})
    case_id = body.get("case_id")
    token = _request_token(event, body)
    if case_id:
        try:
            existing = _owned_case(case_id, token)
        except (ClientError, BotoCoreError):
            return _resp(503, {"error": "case storage unavailable"})
        if existing is None:
            return _resp(404, {"error": "case unavailable"})
        prior = {**existing.get("answers", {}), **prior}
        if len(prior) > 24:
            return _resp(400, {"error": "too many follow-up answers"})
    else:
        case_id, token = uuid.uuid4().hex, secrets.token_urlsafe(32)
    t0 = time.time()
    result = _route_with_bedrock(transcript, lang_hint, prior)
    if result is not None:
        try:
            routing.validate_letter_channels(result, transcript + "\n" + "\n".join(prior.values()))
        except ValueError:
            log.warning("model letter failed channel validation; using fallback")
            result = None
    if result is None:
        lang = lang_hint if lang_hint in routing.SUPPORTED_LANGS else None
        # Translating first improves keyword routing, but only if there is time for it.
        transcript_en = _translate_to_en(transcript, lang) if lang and lang != "en" and _time_left(t0) > 8 else None
        result = routing.fallback_result(transcript, lang_hint, prior, transcript_en)
    result = routing.enrich(result)
    if result["language"] not in {"hi", "en"}:
        # Only translate the trusted summary, never accept model-written routing advice.
        translated = _translate(result["summary_user_lang"], result["language"]) if _time_left(t0) > 8 else ""
        if translated:
            result["summary_user_lang"] = translated
    # The English letter is always returned; the translated copy is skipped rather than risking the gateway timeout.
    result["complaint_user_lang"] = _translate(result["complaint_en"], result["language"]) if _time_left(t0) > 8 else ""
    result["case_id"] = case_id
    result["case_token"] = token
    result["answers"] = prior
    result["elapsed_ms"] = int((time.time() - t0) * 1000)
    result["transcript"] = transcript
    result["case_saved"] = _save_case(case_id, result)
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
    except (ClientError, BotoCoreError, ValueError, KeyError, TypeError, AttributeError) as e:  # pragma: no cover - network
        log.warning("bedrock failed, using fallback: %s", e)
        return None


def _translation_chunks(text: str) -> list[str]:
    """TranslateText accepts at most 10,000 UTF-8 bytes, not 10,000 characters.

    Preserve the entire input and prefer whitespace boundaries over splitting words.
    https://docs.aws.amazon.com/translate/latest/APIReference/API_TranslateText.html
    """
    chunks = []
    while text:
        chunk = text.encode("utf-8")[:10000].decode("utf-8", errors="ignore")
        if len(chunk) < len(text):
            boundary = max(chunk.rfind("\n"), chunk.rfind(" ")) + 1
            if boundary > len(chunk) // 2:
                chunk = chunk[:boundary]
        chunks.append(chunk)
        text = text[len(chunk):]
    return chunks


def _translate(text: str, lang: str) -> str:
    if lang == "en" or not text:
        return text
    try:
        return "\n".join(client("translate").translate_text(
            Text=chunk, SourceLanguageCode="en", TargetLanguageCode=lang
        )["TranslatedText"] for chunk in _translation_chunks(text))
    except (ClientError, BotoCoreError) as e:  # pragma: no cover - network
        log.warning("translate failed: %s", e)
        return ""


def _translate_to_en(text: str, lang: str) -> str | None:
    try:
        return "\n".join(client("translate").translate_text(
            Text=chunk, SourceLanguageCode=lang, TargetLanguageCode="en"
        )["TranslatedText"] for chunk in _translation_chunks(text))
    except (ClientError, BotoCoreError) as e:  # pragma: no cover - network
        log.warning("translate to en failed: %s", e)
        return None


def _save_case(case_id: str, result: dict[str, Any]) -> bool:
    if not CASES_TABLE:
        return False
    item = {
        "case_id": case_id, "created_at": int(time.time()), "expires_at": int(time.time()) + 30 * 86400,
        "case_token_hash": _token_hash(result["case_token"]),
        "category_id": result["category_id"], "language": result["language"], "title": result["title"],
        "urgent": result["urgent"], "confidence": Decimal(str(result["confidence"])), "fallback": bool(result.get("fallback")),
        "payload": json.dumps({k: v for k, v in result.items() if k not in {"transcript", "case_token"}}, ensure_ascii=False),
        "elapsed_ms": result.get("elapsed_ms", 0),
    }
    try:
        boto3.resource("dynamodb").Table(CASES_TABLE).put_item(Item=item)
        return True
    except (ClientError, BotoCoreError) as e:  # pragma: no cover - network
        log.warning("dynamodb put failed: %s", e)
        return False


def speak(event, _ctx=None):
    body = _body(event)
    text = (body.get("text") or "").strip()[:2500]
    lang = body.get("language", "hi")
    if lang not in {"hi", "en"}:
        return _resp(400, {"error": "speech playback is available in Hindi and English only"})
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
    try:
        payload = _owned_case(case_id, _request_token(event))
    except (ClientError, BotoCoreError):
        return _resp(503, {"error": "case storage unavailable"})
    if payload is None:
        return _resp(404, {"error": "not found"})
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
