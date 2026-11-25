# Shikayat Saathi — guide for AI coding agents in this repo

Voice-first civic grievance assistant for India, built on AWS for the Campus to Cloud Hackathon (Techfest 2026-27).
Team Tokenisers (Mohnish Singh Rawat — leader, Arnav Jain, Anay Sharma). **Round 1 due 30 Nov 2026 23:59 IST.**
Read `README.md`, then `docs/IDEA-BRIEF.md`, `docs/BUILD-SUMMARY.md`, `docs/SUBMISSION-CHECKLIST.md`.

## Non-negotiables
- Everything deployed must be on AWS (Free Tier where possible) and stay live through Demo Day (17 Dec). The stack is
  `template.yaml`; deploy only via `scripts/deploy.sh`. Never commit credentials or `samconfig.toml`.
- The knowledge base (`backend/app/knowledge/authorities.json`) is the only source of authorities/links/helplines/
  timelines. The model routes and writes; it must never introduce a channel. Keep that invariant in `routing.py`.
- Every KB entry needs a real, verified official URL or helpline. If you change one, note the source in the commit.
- Privacy: no separate identity fields; complaint text and answers may contain PII. Audio lifecycle 2 days, cases TTL
  30 days, no third-party analytics. Require case tokens for reads/refinements; never persist raw tokens.
- Graceful degradation must keep working: Bedrock down → fallback draft (labelled); Polly down → button disables.

## Dev loop
```bash
python3 -m venv .venv && .venv/bin/pip install boto3 pytest
.venv/bin/python -m pytest backend/tests -q          # must stay green
.venv/bin/python scripts/local_dev.py                 # UI at :8080 with mock API
.venv/bin/python scripts/local_dev.py --real          # real Bedrock/Translate (needs AWS creds + Nova Lite access)
./scripts/deploy.sh                                   # deploy / redeploy
```

## Current state (25 Nov 2026)
Backend handlers, routing, KB (19 categories; traffic_challan, insurance, telecom added 25 Nov), prompt, fallback, SAM
template, PWA frontend, local mock server, docs: written and unit-tested (55 tests). 60-case eval set
(`backend/tests/eval_cases.json`, `scripts/run_eval.py`, `docs/EVAL.md`) tuned offline: 58/60 right authority
with Bedrock and Translate off (original baseline 33/60); all eight urgent cases flagged. This is not held-out accuracy;
`backend/tests/holdout_cases.json` (24 sentences, never tuned on) gives 17/24. Fallback signals are scored, never
short-circuited on one word. `/draft` keeps to a 26 s budget for the HTTP API's 30 s limit. **Not yet deployed to AWS and not yet run against real Bedrock/Transcribe.** Frontend
checked in a desktop browser against the mock only, including successive refinements retaining earlier answers.
Case reads/refinements now require tokens; model guidance and urgency use the KB; fabricated letter channels fall back.
AWS CLI and SAM CLI were absent on this machine during the check. `scripts/export_pdfs.py` builds the Drive-folder PDFs into
`drive-folder/` (git-ignored).

## Open work, in priority order
1. Follow `docs/DEPLOY-STEPS.md` only after the team confirms its AWS account and spending approval;
   deploy (`scripts/deploy.sh`) with the team account; fix anything the real services reject (Bedrock model id /
   region, Transcribe language options, Polly voice availability in the chosen region). Record issues in `docs/TESTLOG.md`.
2. Real-voice tests in Hindi, Marathi, Tamil, Indian English on a phone; tune `SYSTEM_PROMPT` in `routing.py` so the
   JSON is reliable and the complaint reads naturally. Add KB categories if testers hit gaps (traffic
   challans, insurance and telecom were added on 25 Nov).
3. Run `scripts/run_eval.py --mode bedrock` after deploy and fill the Bedrock table in `docs/EVAL.md`, the idea brief
   and the build summary (search for "after deploy"), then re-run `scripts/export_pdfs.py`.
4. Demo video per `docs/DEMO-VIDEO-SCRIPT.md`; finish the Drive folder (`PrototypeURL.txt`, `Demo.mp4`).
5. Nice-to-have: WhatsApp entry point (API Gateway + Twilio/Meta webhook), case lookup page requiring ID and token, Marathi/Tamil UI strings.

## Conventions
Plain Python 3.12 (stdlib + boto3 only in Lambdas), plain HTML/JS/CSS frontend (no build step), small commits,
tests before commits, design tokens in `style.css` (teal/clay/paper; Mukta + Noto Sans) — don't introduce a framework.

## Local submission preparation boundary
Do not contact AWS, install dependencies, push, change visibility, submit, delete files or edit verified KB entries
without user approval. Use `run_eval.py --mode fallback` offline (also the default). PDFs and submission files in
`drive-folder/` are local artifacts; only selected synthetic/public files should be committed.
