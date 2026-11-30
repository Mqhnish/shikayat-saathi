"""Serve the PWA from the private site bucket through the HTTP API.

Used when the stack is deployed with UseCloudFront=false (accounts that AWS has not yet verified for CloudFront).
API Gateway gives HTTPS, which the microphone, service worker, clipboard and share APIs all need.
"""
import base64
import logging
import os

import boto3
from botocore.exceptions import ClientError

log = logging.getLogger()
SITE_BUCKET = os.environ.get("SITE_BUCKET", "")
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/manifest+json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".txt": "text/plain; charset=utf-8",
}
NO_CACHE = {"index.html", "sw.js", "config.js"}
_s3 = None


def _client():
    global _s3
    if _s3 is None:
        _s3 = boto3.client("s3")
    return _s3


def _key(raw_path: str) -> str:
    key = (raw_path or "/").lstrip("/")
    if not key or key.endswith("/") or ".." in key.split("/"):
        return "index.html"
    return key


def _get(key: str):
    return _client().get_object(Bucket=SITE_BUCKET, Key=key)["Body"].read()


def handler(event, _ctx=None):
    key = _key(event.get("rawPath", "/"))
    try:
        body = _get(key)
    except ClientError as e:
        if e.response.get("Error", {}).get("Code") not in ("NoSuchKey", "AccessDenied", "404"):
            log.warning("site object read failed: %s", e)
        key = "index.html"   # single-page app: unknown paths get the shell
        body = _get(key)
    ext = os.path.splitext(key)[1].lower()
    ctype = TYPES.get(ext, "application/octet-stream")
    headers = {
        "content-type": ctype,
        "cache-control": "no-cache" if key in NO_CACHE else "max-age=300",
        "x-content-type-options": "nosniff",
    }
    if ctype.startswith(("text/", "application/javascript", "application/manifest", "image/svg")):
        return {"statusCode": 200, "headers": headers, "body": body.decode("utf-8"), "isBase64Encoded": False}
    return {"statusCode": 200, "headers": headers, "body": base64.b64encode(body).decode(), "isBase64Encoded": True}
