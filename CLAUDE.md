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
- Privacy: no PII fields, audio lifecycle 2 days, cases TTL 30 days, no third-party analytics.
- Graceful degradation must keep working: Bedrock down → fallback draft (labelled); Polly down → button disables.

## Dev loop
```bash
python3 -m venv .venv && .venv/bin/pip install boto3 pytest
.venv/bin/python -m pytest backend/tests -q          # must stay green
.venv/bin/python scripts/local_dev.py                 # UI at :8080 with mock API
.venv/bin/python scripts/local_dev.py --real          # real Bedrock/Translate (needs AWS creds + model access)
./scripts/deploy.sh                                   # deploy / redeploy
```

## Current state (16 Nov 2026)
Backend handlers, routing, KB (19 categories), prompt, fallback, SAM template, PWA frontend, local mock server, docs —
written and unit-tested; **not yet deployed to AWS and not yet run against real Bedrock/Transcribe**. Frontend checked
in a desktop browser against the mock only.

## Open work, in priority order
1. Deploy (`scripts/deploy.sh`) with the team AWS account; fix anything the real services reject (Bedrock model id /
   region, Transcribe language options, Polly voice availability in the chosen region). Record issues in `docs/TESTLOG.md`.
2. Real-voice tests in Hindi, Marathi, Tamil, Indian English on a phone; tune `SYSTEM_PROMPT` in `routing.py` so the
   JSON is reliable and the complaint reads naturally. Add 3–4 more KB categories if testers hit gaps (e.g. traffic
   challan disputes, insurance claims via IRDAI Bima Bharosa, telecom via DoT CPGRAMS/TRAI).
3. `docs/EVAL.md` + `backend/tests/eval_cases.json`: 60 labelled transcripts across categories/languages; a script that
   runs them through `/draft` and reports right-authority accuracy, completeness, latency.
4. Demo video per `docs/DEMO-VIDEO-SCRIPT.md`; export the idea brief and build summary to PDF; assemble the Drive folder.
5. Nice-to-have: WhatsApp entry point (API Gateway + Twilio/Meta webhook), case lookup page by ID, Marathi/Tamil UI strings.

## Conventions
Plain Python 3.12 (stdlib + boto3 only in Lambdas), plain HTML/JS/CSS frontend (no build step), small commits,
tests before commits, design tokens in `style.css` (teal/clay/paper; Mukta + Noto Sans) — don't introduce a framework.
