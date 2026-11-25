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

Cloud costs and Free Tier eligibility depend on usage and the team's account. No cloud costs have been measured.
If Bedrock is unreachable the app uses keyword routing and a template draft, clearly labelled.

## Run locally (no AWS account needed)

```bash
python3 -m venv .venv && .venv/bin/pip install boto3 pytest
.venv/bin/python -m pytest backend/tests -q      # 55 tests: routing, prompt, parsing, fallbacks, handlers, eval and held-out sets
.venv/bin/python scripts/run_eval.py --mode fallback  # 60-case accuracy set offline (see docs/EVAL.md)
.venv/bin/python scripts/local_dev.py             # http://localhost:8080 — mock API (typed text, rule routing; voice disabled)
.venv/bin/python scripts/local_dev.py --real      # real drafting via AWS credentials; voice still disabled
```

Case reads and refinements require the random `case_token` returned by the initial draft, sent in the
`x-case-token` header. The browser retains it only for the active complaint. Losing it means starting a new complaint;
a case ID alone cannot retrieve one. Storage failures are reported as `case_saved: false` and the browser keeps answers locally.
Complaint letters and answers may contain personal information. Audio deletion is scheduled after two days, cases after
30 days; expired cases are denied immediately even while DynamoDB deletion is pending.

Current offline development result: 58/60 routes and all eight urgent cases flagged, with 55 tests passing.
The router was tuned on these cases; on a 24-sentence held-out set it routes 17/24. Live AWS testing remains pending. See `docs/EVAL.md`.

## Deploy to AWS

Follow [the deployment guide](docs/DEPLOY-STEPS.md) after the team account is ready.


```bash
# once: AWS CLI + SAM CLI installed, `aws configure` with the hackathon account,
# Check Amazon Nova Lite access in us-east-1 as described in docs/DEPLOY-STEPS.md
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
