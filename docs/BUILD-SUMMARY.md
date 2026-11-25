# Build Summary: AWS services used and why

| Service | Used for | Why this one | Free Tier |
|---|---|---|---|
| **Amazon S3** | Static PWA hosting (private bucket behind CloudFront); audio uploads via presigned PUT (2-day lifecycle); transcripts; Polly mp3 | Direct browser→S3 upload keeps audio off Lambda; lifecycle rules delete voice data automatically | Yes |
| **Amazon CloudFront** | HTTPS delivery of the PWA with Origin Access Control; SPA fallback | HTTPS is required for `getUserMedia` (microphone) and service workers; edge caching for slow networks | Yes (1 TB/mo) |
| **Amazon API Gateway (HTTP API)** | `/upload-url`, `/transcribe`, `/transcribe/{job}`, `/draft`, `/speak`, `/case/{id}`, `/stats` with CORS | Cheapest, simplest API front for Lambda | Yes (1M calls/mo) |
| **AWS Lambda (Python 3.12, arm64)** | Six single-purpose functions, each with least-privilege IAM | No servers to keep alive through Demo Day; Graviton is cheaper | Yes (1M req/mo) |
| **Amazon Transcribe** | Speech → text with automatic language identification across hi/en/mr/ta/te/bn/gu/kn/ml/pa (IN variants) | Only managed STT with this Indian-language coverage; async jobs fit a presigned-upload flow | 60 min/mo |
| **Amazon Bedrock (Amazon Nova Lite via Converse API)** | Category routing, fact extraction, follow-up questions, complaint drafting, user-language summary, all in one structured JSON call | Handles Hindi and Hinglish, very low cost, no API keys in the app (IAM), swappable model id | Pay-per-token (~₹0.05–0.10/complaint) |
| **Amazon Translate** | English complaint → user's language | Covers all ten UI languages | 2M chars/mo |
| **Amazon Polly (Kajal, neural)** | Reads the summary and first steps aloud in Hindi/English | Accessibility for low-literacy users | 1M chars/mo |
| **Amazon DynamoDB (on-demand)** | Cases (no audio, 30-day TTL) and the anonymous impact counters | Zero-ops, free tier, TTL for privacy | 25 GB |
| **AWS SAM / CloudFormation** | Whole stack in `template.yaml`; `scripts/deploy.sh` = one command | Reproducible deploys; judges can rebuild from the repo | n/a |
| **Amazon CloudWatch** | Logs and per-function metrics | Default with Lambda | Yes |
| **AWS IAM** | Per-function policies: S3 read/write only on the audio bucket, DynamoDB CRUD only on the cases table, Bedrock/Transcribe/Translate/Polly invoke only | Least privilege; nothing has `*` on data | n/a |

## Development process

1. **Problem research.** Collected the actual channels for 19 categories from official portals (CPGRAMS,
   cybercrime.gov.in, consumerhelpline.gov.in, e-Jagriti, Swachhata, Rail Madad, RBI CMS, UGC e-Samadhaan, NSP, NFSA,
   PM-Kisan, RTI Online, e-Challan, Bima Bharosa, TRAI and others) into `backend/app/knowledge/authorities.json`, with
   required details, timelines and the official source for each fact (`docs/KB-VERIFICATION.md`).
2. **Backend first, testable offline.** Routing, prompt, strict JSON validation, keyword fallback and handlers were
   written as plain functions with `pytest` (18 tests, no AWS needed) and a local mock server that mirrors the API.
3. **Frontend as a PWA.** Voice-first Hindi/English UI, Devanagari-capable type, a large mic target, installable,
   with a printable complaint and the share sheet. No build step and no framework, to keep it light on low-end Android.
4. **Infrastructure as code.** SAM template with least-privilege IAM, CloudFront OAC, bucket lifecycle, DynamoDB TTL.
5. **Measure.** A 60-case labelled set (Hindi, Marathi, Tamil, English; all 19 categories) runs through the real
   `/draft` handler with `scripts/run_eval.py`. Offline, with Bedrock and Translate off, keyword routing picks the right
   authority in 33/60 cases (17/19 English). With Bedrock: [result after deploy]. See `docs/EVAL.md`.
6. **Deploy and iterate** with `./scripts/deploy.sh`; test with real voice samples in Hindi, Marathi, Tamil and Indian
   English; tune the prompt on the eval set; record the demo.

## Key design decisions

- **Knowledge base as the source of truth, model as the router and writer.** The prompt forbids the model from
  introducing any authority, portal or helpline, and the UI renders channels from the KB entry, never from the model's
  text.
- **Structured output with validation.** The model must return one JSON object with fixed keys; the parser repairs
  minor deviations and falls back to keyword routing if the category is unknown.
- **Graceful degradation.** If Bedrock is down, the app routes by keywords and drafts from a template, and says so. If
  Polly is down, the "Listen" button disables. If the mic is denied, typing is one tap away.
- **Privacy by default.** Audio expires in 2 days, cases in 30; no login, no PII fields, no analytics beyond counters.

## Cost at hackathon scale

1,000 voice complaints a month at about 30 s each is roughly 500 Transcribe minutes: the first 60 are in the free tier
and the rest cost about $10 at $0.024/min. Bedrock adds about $1; everything else stays in the free tier. At hackathon
volumes (a few hundred complaints before Demo Day) the whole stack costs a few dollars.
