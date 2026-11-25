# Idea Brief: Shikayat Saathi

*(Submit as PDF in the Google Drive folder. Keep to ~1 page; export with the Markdown PDF extension or Chrome print.)*

## The problem

India's grievance system is large and real. CPGRAMS alone disposes of about 2 million complaints a year, but finding
your way through it is hard. A student whose scholarship has not arrived, a shopkeeper whose UPI money was stolen, a
family whose street has had no water for a week: each problem has its own authority, its own portal or helpline, a set
of details the complaint must include, and often a statutory timeline. Almost nobody knows these. Complaints get filed
with the wrong department, closed as "not under our purview", or rejected for a missing application ID or consumer
number. Many are never filed, because writing a formal complaint in English is itself the barrier. With cyber fraud,
time matters most: reporting on 1930 within the first hours gives the best chance of the money being held, and many
victims only learn about 1930 days later.

## Who it is for

Anyone with a phone and a problem with a public or regulated service: students (scholarships, hostels, ragging,
results), households (water, garbage, electricity, roads), consumers (refunds, banking, insurance, mobile, online
fraud), commuters (railways, traffic challans), beneficiaries (ration, pensions, PM-Kisan). We built it first for
first-generation smartphone users and people who don't write English. The UI is voice-first and the app understands
Hindi, English and eight other Indian languages.

## How it works

1. **Speak** (or type) the problem in your language. Audio goes to S3 through a presigned URL, and **Amazon
   Transcribe** identifies the language and transcribes it.
2. **Route and draft.** A Lambda sends the transcript plus a curated knowledge base of 19 grievance categories to
   **Amazon Bedrock (Nova Lite)**. The model picks the category, extracts the facts the person actually said, turns
   the missing required details into questions in the person's language, and writes a formal English complaint ready
   to paste into a portal. **Amazon Translate** renders it in the person's language, and **Amazon Polly** can read the
   summary aloud. The case is stored in **DynamoDB** (no audio, 30-day TTL).
3. **Act.** The app shows who handles the problem, the exact portal or helpline in order (first channel, then
   escalation), the timeline, the complaint with copy, print and share, and the follow-up questions. Answering them
   regenerates a complete draft. Urgent categories put the emergency step first.

Every authority, link, helpline and timeline comes from the knowledge base, and the model can only choose among them,
so the app cannot invent a department. If Bedrock is unavailable, keyword routing and a template draft take over.

## Impact and how we measure it

- **Right the first time:** the authority shown is the one that owns the problem. We measure this on a 60-case test set
  in Hindi, Marathi, Tamil and English across all 19 categories (`docs/EVAL.md`); target ≥ 90%. With Bedrock: [result
  after deploy]. With the AI services switched off, keyword routing alone gets 33/60: 17/19 in English but 4/22 in
  Marathi and Tamil, which is why the model and Translate carry the non-English cases.
- **Complete:** the share of complaints that contain every required detail after the follow-up questions (target
  ≥ 85%).
- **Fast:** median time from pressing the mic to a complete complaint (target < 60 s; the app shows its own timing).
- **Reach:** the live app shows anonymous counters (complaints routed, languages used) on the page itself.

A complaint that reaches the right desk with the right details can be resolved within the statutory window instead of
bouncing between offices. For cyber fraud, reporting early improves the chance of getting the money back.

## Why AWS

Transcribe and Polly support Indian languages out of the box. Bedrock gives us a capable, inexpensive model behind an
IAM boundary, with no keys in the app. Lambda, HTTP API, DynamoDB and S3 with CloudFront make the whole thing serverless
and cheap to run, so it can stay live for anyone to use after Demo Day. The Build Summary lists every service.

**Live prototype:** [live URL after deploy] · **Code:** https://github.com/Mqhnish/shikayat-saathi
