#!/usr/bin/env python3
"""Local dev server: serves the frontend and a mock of the API so the whole UI can be used without an AWS account.

  python scripts/local_dev.py            # http://localhost:8080  (mock API: keyword routing, fake transcript)
  python scripts/local_dev.py --real     # same frontend, but /draft calls the real handler (needs AWS creds + Bedrock access)

The mock mirrors the real handlers' JSON shapes exactly, so the frontend is identical in both modes.
"""
from __future__ import annotations

import json
import os
import sys
import time
import uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app import routing  # noqa: E402

REAL = "--real" in sys.argv
FRONTEND = ROOT / "frontend"
CASES: dict[str, dict] = {}
JOBS: dict[str, float] = {}
FAKE_TRANSCRIPT = "हमारे मोहल्ले में तीन दिन से कचरा नहीं उठा है, सेक्टर 12 नोएडा, स्कूल के पास"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(FRONTEND), **k)

    def log_message(self, fmt, *args):  # quieter
        if args and "/api/" in str(args[0]):
            sys.stderr.write("%s\n" % (fmt % args))

    def end_headers(self):  # dev: never let the browser cache the shell
        self.send_header("cache-control", "no-store")
        super().end_headers()

    def _json(self, status: int, body) -> None:
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self) -> dict:
        n = int(self.headers.get("content-length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def do_PUT(self):  # mock S3 presigned upload
        n = int(self.headers.get("content-length") or 0)
        self.rfile.read(n)
        self.send_response(200); self.end_headers()

    def do_GET(self):
        p = urlparse(self.path).path
        if p.startswith("/api/transcribe/"):
            job = p.rsplit("/", 1)[-1]
            done = time.time() - JOBS.get(job, time.time()) > 2.5
            return self._json(200, {"job": job, "status": "completed", "transcript": FAKE_TRANSCRIPT, "language": "hi"} if done else {"job": job, "status": "in_progress"})
        if p.startswith("/api/case/"):
            c = CASES.get(p.rsplit("/", 1)[-1])
            return self._json(200, c) if c else self._json(404, {"error": "not found"})
        if p == "/api/stats":
            by_cat, by_lang = {}, {}
            for c in CASES.values():
                by_cat[c["category_id"]] = by_cat.get(c["category_id"], 0) + 1
                by_lang[c["language"]] = by_lang.get(c["language"], 0) + 1
            return self._json(200, {"total": len(CASES), "by_category": by_cat, "by_language": by_lang, "median_ms": 1800 if CASES else None})
        if p == "/mock-upload":
            self.send_response(200); self.end_headers(); return
        return super().do_GET()

    def do_POST(self):
        p = urlparse(self.path).path
        body = self._body()
        if p == "/api/upload-url":
            return self._json(200, {"upload_url": f"http://{self.headers['host']}/mock-upload", "key": f"audio/{uuid.uuid4()}.webm"})
        if p == "/api/transcribe":
            job = "mock-" + uuid.uuid4().hex[:6]; JOBS[job] = time.time()
            return self._json(202, {"job": job})
        if p == "/api/draft":
            transcript = (body.get("transcript") or "").strip()
            if len(transcript) < 5:
                return self._json(400, {"error": "transcript too short"})
            t0 = time.time()
            if REAL:
                from app import handlers
                r = handlers.draft({"body": json.dumps(body)})
                res = json.loads(r["body"])
            else:
                time.sleep(1.2)  # feel the "thinking"
                res = routing.enrich(routing.fallback_result(transcript, body.get("language")))
                res["fallback"] = False  # the mock's rule draft is the demo; UI shouldn't warn
                res["complaint_user_lang"] = "" if res["language"] == "en" else "(अनुवाद AWS Translate से तैयार होगा — लोकल मोड में उपलब्ध नहीं)"
                if body.get("answers"):
                    res["facts"].update(body["answers"]); res["missing_questions"] = []
                    res["complaint_en"] = res["complaint_en"].replace("Details: [", "Details: " + "; ".join(f"{k} {v}" for k, v in body["answers"].items()) + " [")
                res["case_id"] = body.get("case_id") or uuid.uuid4().hex[:10]
                res["elapsed_ms"] = int((time.time() - t0) * 1000)
                res["transcript"] = transcript
            CASES[res["case_id"]] = res
            return self._json(200, res)
        if p == "/api/speak":
            return self._json(503, {"error": "speech is only available on AWS (Polly)"})
        return self._json(404, {"error": "unknown"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    # the frontend calls API + path; with apiUrl '' it hits same-origin /upload-url etc. — map those to /api/* here
    orig_do_POST, orig_do_GET = Handler.do_POST, Handler.do_GET

    def rewrite(self):
        if not self.path.startswith("/api/") and any(self.path.startswith(x) for x in ("/upload-url", "/transcribe", "/draft", "/speak", "/case/", "/stats")):
            self.path = "/api" + self.path
    Handler.do_POST = lambda self: (rewrite(self), orig_do_POST(self))[1]
    Handler.do_GET = lambda self: (rewrite(self), orig_do_GET(self))[1]
    print(f"Shikayat Saathi local dev → http://localhost:{port}  ({'REAL AWS handlers' if REAL else 'mock API'})")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
