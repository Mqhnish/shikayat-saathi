# Demo video script: target 2 minutes 50 seconds

## Recorded version (1 Dec 2026)

`Demo` (2 min 46 s) was recorded from the live Sydney deployment with playwright-cli, with on-screen captions in
place of narration. How it differs from the plan below:

- The Hindi fraud complaint is a synthetic sentence spoken by Amazon Polly (Kajal) and fed to Chrome as its
  microphone, so the recording shows the real upload → S3 → Transcribe path. It routed to the National Cyber Crime
  Reporting Portal / 1930 with the urgent banner.
- Bedrock calls are refused for the account pending AWS verification, so every draft shown is the labelled
  rule-based draft. The captions say so. Re-record once Bedrock works.
- The site is served from API Gateway + Lambda, not CloudFront (CloudFront also awaits account verification); the
  architecture slide says this.
- Follow-up answers are synthetic ("SBI, account ending 0000 (example)", "29 November, about 9 pm").
- Listen was not demonstrated. No console screens, credentials or account details appear.

## Original plan

Record only after the live stack and phone checks pass. Use synthetic complaints, amounts and locations. Keep account
numbers, credentials, tokens, real messages and AWS account details out of the recording. This is a recording plan;
none of the cloud results below have been observed yet. If using the local mock for a rehearsal, say so explicitly.

| Time | On screen | Narration |
|---|---|---|
| 0:00-0:20 | Title and two example problems: failed scholarship payment; street light out | "A scholarship payment and a broken street light need different offices and different details. Shikayat Saathi helps prepare a complaint and shows the filing channels for the selected category." |
| 0:20-0:35 | Live URL, Hindi UI, microphone | "This is our AWS prototype. I'll describe a fictional online-fraud complaint in Hindi." Speak: "किसी ने बैंक से बोलकर OTP पूछा और मेरे खाते से बीस हज़ार रुपये कट गए।" |
| 0:35-1:10 | Transcription, result, first official channel; leave actual timings visible | "The recording goes to Transcribe. Bedrock selects a category and drafts a letter. The authority and filing guidance shown here come from our knowledge base." Describe the route actually shown; if wrong or fallback, fix and record again. Do not claim a refund or guaranteed recovery. |
| 1:10-1:35 | Answer one missing question; then another; show earlier answer retained; show English/Hindi letter | "I can add missing details without losing earlier answers. I review and edit the letter before copying it into the official portal. The app does not file it for me." Use synthetic answers. Demonstrate Listen only if it works in the recording. |
| 1:35-1:55 | Typed scholarship example; copy and print controls | "Typing works too. This example selects a different category, with its own required details. Copy, print and share use the letter I am viewing." Avoid entering a real application ID or identity document. |
| 1:55-2:15 | One architecture diagram | "The app uses S3 and CloudFront, API Gateway and Lambda, Transcribe, Bedrock, Translate, Polly and DynamoDB. Channels come from 19 KB categories. Model failures produce a labelled rule-based draft." |
| 2:15-2:40 | Measured results table, clearly labelled mode and dataset | "With Bedrock and Translate disabled, the fallback routed 58 of 60 development cases correctly and flagged all eight urgent cases. We tuned on those cases; on 24 new sentences it got 17 right. [Insert measured live Bedrock results only after running the eval.] Real-world impact has not yet been measured." |
| 2:40-2:50 | Live URL and repository link | "Case access uses a private token. Deletion is scheduled after two days for audio and 30 days for saved cases. This is Shikayat Saathi, by Team Tokenisers." |

Before recording: complete `docs/DEPLOY-STEPS.md`, check Hindi transcription/translation/playback and successive
refinements on a phone, and fill live-result placeholders in the idea brief and build summary. The eval measures
local handler plus model-service time, not microphone-to-letter time. Measure the latter separately if mentioning it.
Do not show unmeasured timings, Free Tier guarantees, guaranteed resolution, or console screens containing private data.
Keep the finished video below three minutes; add its file or link to the submission folder.
