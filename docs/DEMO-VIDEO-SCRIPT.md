# Demo video script (< 3 minutes) — "the problem, who it helps, how it works, the impact, why should people care"

Record on a phone screen (or Chrome mobile emulation) with the live CloudFront URL visible. Judges weight storytelling
at 20% and Bharat impact at 30%: open with a person, not a diagram.

| Time | On screen | Say |
|---|---|---|
| 0:00–0:25 | A real complaint scenario: text message "paise kat gaye", a scholarship status page stuck on "verified by institute" | "Every day millions of Indians have a problem with a public service and no idea where it goes. The scholarship that never arrived, the UPI money that vanished, the street with no light for a month. There *is* a desk for each of these — CPGRAMS, 1930, the ward office — but finding it, and writing a complaint that doesn't get rejected, is the hard part. For cyber fraud, not knowing to call 1930 in the first hours is the difference between getting the money back and not." |
| 0:25–0:35 | App home on the phone, Hindi UI | "Shikayat Saathi. You speak. It finds the right authority and writes the complaint for you." |
| 0:35–1:25 | Press mic, speak in Hindi: *"कल रात बैंक से बोलकर किसी ने OTP पूछा और मेरे SBI खाते से बीस हज़ार UPI से कट गए"* — progress steps (Transcribe → Bedrock), then the result: red "Do this first: call 1930", authority, channels, follow-up questions, complaint in English + Hindi | "In under a minute: Amazon Transcribe understood Hindi, Amazon Bedrock picked the cyber-crime route from our knowledge base, pulled out the facts I actually said, asked for the one thing missing — the transaction ID — and wrote a complaint I can paste straight into cybercrime.gov.in. And it told me the single most important thing: call 1930 now." Tap "Listen" so Polly reads the summary. |
| 1:25–1:55 | Second example, typed in English: scholarship not credited → NSP helpdesk, PFMS, required details (application ID, Aadhaar seeding) | "Different problem, different desk. It knows the scholarship complaint needs the NSP application ID and whether the bank account is Aadhaar-seeded — the two things that get these rejected." Show copy / print to PDF. |
| 1:55–2:20 | Architecture slide (one screen) + AWS console flash: Lambda, Transcribe job, DynamoDB item | "Everything runs on AWS, serverless, inside the Free Tier: S3 and CloudFront for the app, API Gateway and Lambda, Transcribe, Bedrock Nova Lite, Translate, Polly, DynamoDB. The authorities, helplines and timelines come from a curated knowledge base, so the model can't invent a department — it only routes and writes." |
| 2:20–2:45 | Impact counters on the page; a short table: right-authority accuracy on the 60-case set, completeness after follow-ups, median time | "We measure three things: is it the right authority, is the complaint complete, and how fast. [numbers]. Audio is deleted in 48 hours; nothing is filed without the person." |
| 2:45–2:58 | URL on screen | "It's live today at [URL]. Try it in your language. Team Tokenisers, Campus to Cloud." |

Tips: record audio narration separately for clarity; show the Hindi transcript on screen; keep the AWS console flash
under 5 seconds; put the live URL and repo link in the video description and the Drive folder.
