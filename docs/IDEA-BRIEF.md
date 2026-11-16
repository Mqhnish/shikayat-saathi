# Idea Brief — Shikayat Saathi

*(Submit as PDF in the Google Drive folder. Keep to ~1 page; export with the Markdown PDF extension or Chrome print.)*

## The problem

India's grievance system is large and real — CPGRAMS alone disposes of ~2 million complaints a year — but it is a maze.
A student whose scholarship has not arrived, a shopkeeper whose UPI money was stolen, a family whose street has had no
water for a week: each of them has a specific authority, a specific portal or helpline, a specific set of details that
must be included, and a statutory timeline. Almost nobody knows these. The result is complaints filed with the wrong
department, closed as "not under our purview", rejected for missing an application ID or consumer number, or never
filed at all because writing a formal complaint in English is itself the barrier. For cyber fraud the cost of not
knowing is brutal: calling 1930 within the first hours is what freezes the money; most victims find that out days later.

## Who it is for

Anyone with a phone and a problem with a public or regulated service: students (scholarships, hostels, ragging,
results), households (water, garbage, electricity, roads), consumers (refunds, banking, online fraud), commuters
(railways), beneficiaries (ration, pensions, PM-Kisan). First-generation smartphone users and non-English speakers
first — the UI is voice-first and works in Hindi, English and eight other Indian languages.

## How it works

1. **Speak** (or type) the problem in your language. Audio goes to S3 via a presigned URL and **Amazon Transcribe**
   identifies the language and transcribes it.
2. **Route and draft.** A Lambda sends the transcript plus a curated knowledge base of 16 grievance categories to
   **Amazon Bedrock (Nova Lite)**. The model picks the category, extracts the facts the person actually said, lists the
   required details that are missing as questions in the person's language, and writes a formal English complaint
   ready to paste into a portal. **Amazon Translate** renders it in the person's language; **Amazon Polly** can read the
   summary aloud. The case is stored in **DynamoDB** (no audio, 30-day TTL).
3. **Act.** The app shows who handles it, the exact portal/helpline in order (first channel, then escalation), the
   timeline, the complete complaint with copy/print/share, and the follow-up questions; answering them regenerates a
   complete draft. Urgent categories put the emergency step first.

The knowledge base — not the model — is the source of every authority, link, helpline and timeline, so the app cannot
invent a department. If Bedrock is unavailable, deterministic keyword routing and a template draft take over.

## Impact and how we measure it

- **Right the first time:** the authority shown is the one that owns the problem (we measure accuracy on a 60-case test
  set across categories and languages; target ≥ 90%).
- **Complete:** the share of generated complaints that contain every required detail after the follow-up questions
  (target ≥ 85%, versus near zero for a typical first attempt).
- **Fast:** median time from pressing the mic to a complete complaint (target < 60 s; the app displays its own timing).
- **Reach:** the live app reports anonymous counters — complaints routed, languages used — on the page itself.

A complaint that reaches the right desk with the right details is resolved in the statutory window instead of
bouncing; for cyber fraud it is the difference between recovering the money and not.

## Why AWS

Transcribe and Polly cover Indian languages out of the box; Bedrock gives us a capable, inexpensive model behind an
IAM boundary with no keys in the app; Lambda + HTTP API + DynamoDB + S3/CloudFront make the whole thing serverless and
free-tier-friendly, so it can stay live for anyone to use after Demo Day. See the Build Summary for the service list.
