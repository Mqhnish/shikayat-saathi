# Idea Brief: Shikayat Saathi

**Team:** Tokenisers · **Live prototype:** https://jrghjxwhxh.execute-api.ap-southeast-2.amazonaws.com/

**Code:** https://github.com/Mqhnish/shikayat-saathi

## Problem and intended users

A complaint about water, a scholarship payment or an unauthorised bank transaction needs a different receiving
office and different supporting details. Shikayat Saathi helps people identify a filing channel and prepare a letter.
It is intended for people who prefer speaking to writing a formal complaint in English. It does not file complaints,
verify allegations or guarantee that an authority will accept or resolve them.

## Implemented flow

1. **Describe the problem.** The frontend accepts typed text and implements microphone recording. The AWS voice path
   uploads audio through a presigned S3 URL and polls Amazon Transcribe. Ten transcript language codes are configured;
   the interface has Hindi and English text. On the deployed app a synthetic Hindi clip was transcribed in about 9 s; real-phone speech has not been tested.
2. **Choose a category and draft.** Lambda sends the transcript and a knowledge base of 19 categories to Amazon
   Bedrock Nova Lite. The model is instructed to extract facts, ask for missing details and write an English letter.
   The app assigns the authority, addressee, filing channels, timeline, urgency and next steps from the chosen KB
   entry. Letter checks reject new URLs and contact directives; generated prose still needs user review.
3. **Review and prepare to file.** Users can answer follow-up questions, edit the letter, copy it, print to PDF or
   share it. Amazon Translate is called for a local-language version; Polly playback is implemented for Hindi and
   English. These service paths need live validation. Urgent categories show their first KB channel prominently.

If Bedrock fails, keyword routing and a template letter take over with a visible fallback notice. The offline
fallback asks for required details rather than extracting them from the transcript. The local demo uses typed text,
labels its mock mode and disables voice. Translated letters are unavailable when Translate fails.

## What has been measured

On 25 November 2026, all **55 offline tests passed**. Mode `fallback` ran the same 60 labelled transcripts through the
draft handler with Bedrock and Translate disabled: **58/60 correct routes (96.7%)**, **8/8 urgent cases flagged**, and
**58/60 letters with filled Details lines after simulated follow-ups**. The original fallback scored 33/60.

The router was tuned on this set, so this is a development result, not independent accuracy. On **24 new held-out
sentences** (six per language) the same fallback routed **17/24** correctly; the pre-tuning router got 10/24. Completeness checks
filled fields, not whether the facts or prose are correct. Two Tamil cases still route to CPGRAMS. Native-speaker
review and unseen cases are pending. **Live Bedrock results:** not yet measured; the deployed account refuses Bedrock calls pending AWS verification, so
live drafts use the labelled fallback. Voice accuracy, phone completion
time and user impact have not been measured. Targets for live testing are at least 90% routing accuracy, 85% filled
details after follow-ups, and median voice-to-finished-complaint time under 60 seconds.

## AWS design and retention

The template defines S3/CloudFront hosting, API Gateway, Lambda, Transcribe, Bedrock, Translate, Polly and DynamoDB.
IAM keeps service credentials out of the browser. There are no separate identity-entry fields or third-party
analytics, but complaint text and answers can contain personal information. A private case token protects reads and
refinements; only its hash is stored. Audio deletion is scheduled after two days and cases after 30 days. The app
denies expired case reads while scheduled deletion is pending. No real personal data was used in the offline eval.

**Submission state:** deployed on AWS (Sydney) with voice, Transcribe and Translate working; Bedrock calls await AWS account verification. Phone tests, live Bedrock evaluation and the demo video remain pending. Costs depend on usage and the team's account eligibility; no cloud cost has been measured.
