# Shikayat Saathi (शिकायत साथी) — say it, and it reaches the right desk

**Campus to Cloud Hackathon sponsored by AWS · Techfest 2026-27, IIT Bombay · Team Tokenisers**

India has excellent grievance channels — CPGRAMS, 1930 for cyber fraud, 1915 for consumers, Swachhata app, Rail Madad,
RBI Ombudsman, UGC e-Samadhan, NSP helpdesk — and most people have no idea which one owns their problem, what it needs
to be told, or how to write it. Complaints bounce between departments, get rejected for missing details, or never get
filed. Shikayat Saathi fixes the first mile: **speak your problem in your own language**, and in a few seconds you get
the authority that actually handles it, a complete formal complaint (English + your language), the exact portal or
helpline, the details to keep ready, and the expected timeline. Urgent cases (UPI fraud, crime) get the emergency step
first.

We never file on anyone's behalf and never invent an authority: every portal, helpline and timeline comes from a curated,
sourced knowledge base; the model only extracts facts, routes, and drafts.

## How it works (all AWS)

```
phone / PWA (S3 + CloudFront)
   │ record voice (MediaRecorder)            ┌─ Amazon Transcribe (10 Indian languages, auto-identify)
   ├─ POST /upload-url → presigned S3 PUT ───┤
   ├─ POST /transcribe → job, poll status ───┘
   ├─ POST /draft ──► Lambda ──► Amazon Bedrock (Nova Lite, Converse API) + knowledge base → category, facts,
   │                           missing questions, complaint (EN), summary + next steps (user language)
   │                  └──► Amazon Translate (complaint → user language) · DynamoDB (case, 30-day TTL)
   ├─ POST /speak ──► Amazon Polly (Kajal, hi-IN/en-IN) → presigned mp3
   └─ GET /stats ──► anonymous impact counters
API Gateway (HTTP API) · Lambda (Python 3.12, arm64) · IAM least-privilege per function · CloudWatch logs
```

Free Tier: S3, CloudFront, API Gateway, Lambda, DynamoDB (on-demand), Transcribe (60 min/mo), Translate (2M chars),
Polly (1M neural chars) are all within the free tier for hackathon volumes. Bedrock Nova Lite bills per token —
roughly ₹0.05–0.10 per complaint. If Bedrock is unreachable the app degrades to deterministic keyword routing and a
template draft, clearly labelled.

## Run locally (no AWS account needed)

```bash
python3 -m venv .venv && .venv/bin/pip install boto3 pytest
.venv/bin/python -m pytest backend/tests -q      # 18 tests: routing, prompt, parsing, fallbacks, handlers, eval set
.venv/bin/python scripts/run_eval.py --mode fallback  # 60-case accuracy set offline (see docs/EVAL.md)
.venv/bin/python scripts/local_dev.py             # http://localhost:8080 — mock API (fake transcript, rule routing)
.venv/bin/python scripts/local_dev.py --real      # same UI, real Bedrock/Translate via your AWS credentials
```

## Deploy to AWS

```bash
# once: AWS CLI + SAM CLI installed, `aws configure` with the hackathon account,
# Bedrock → Model access → enable "Amazon Nova Lite" in us-east-1 (or set BEDROCK_REGION/BEDROCK_MODEL_ID)
./scripts/deploy.sh          # builds, deploys the stack (default region ap-south-1), uploads the PWA, prints the live URL
```

Outputs `SiteUrl` (the prototype URL for the submission) and `ApiUrl`. Re-run the script to redeploy; `sam delete --stack-name shikayat-saathi` tears everything down after Demo Day.

## Repository

```
template.yaml                 SAM: HTTP API, 6 Lambdas, DynamoDB, 2 S3 buckets, CloudFront (OAC), IAM policies
backend/app/handlers.py       upload_url · transcribe/status · draft · speak · get_case · stats
backend/app/routing.py        knowledge-base access, Bedrock prompt, strict JSON parsing, keyword fallback, enrichment
backend/app/knowledge/authorities.json   19 grievance categories → authority, channels (portal/helpline/escalation), required details, timeline
backend/tests/                pytest (no AWS needed) and eval_cases.json, the 60-case labelled set
frontend/                     PWA: index.html, app.js, style.css, sw.js, manifest.json (Hindi/English UI; 10 transcript languages)
scripts/local_dev.py          frontend + mock API; --real to call the real handlers
scripts/deploy.sh             one-command deploy
scripts/run_eval.py           accuracy / completeness / latency on the eval set (fallback or Bedrock)
docs/                         idea brief, build summary, eval results, KB verification, demo-video script, submission checklist
```

## Team

Mohnish Singh Rawat (leader) · Arnav Jain · Anay Sharma — Tokenisers. MIT License.
