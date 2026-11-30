# Build Summary: Shikayat Saathi

## Implementation and AWS service roles

The following resources and integrations are implemented in `template.yaml` and the application. The stack was
deployed on 30 Nov 2026 to the team's account in Sydney (`ap-southeast-2`), the only region that account's organization
policy allows. Voice upload, Amazon Transcribe (a synthetic Hindi clip transcribed in about 9 s) and Amazon Translate
work in the deployed app. Bedrock invocation is still refused for the account ("Operation not allowed") pending AWS
account verification, so live drafts currently use the labelled knowledge-base fallback.
`docs/TESTLOG.md` records what the real account rejected and what changed.

| Service | Role in this build | Reason for this design |
|---|---|---|
| S3 + CloudFront | Private static site bucket behind HTTPS; separate audio bucket for recordings, transcripts and speech output | HTTPS for microphone access; direct uploads through short-lived presigned URLs. CloudFront awaits AWS account verification, so the live site is served from the private bucket through the HTTP API by a small Lambda (`UseCloudFront=false`) |
| API Gateway HTTP API | Upload, transcription, drafting, speech, case read and statistics endpoints | Connects the plain browser frontend to Lambda |
| Lambda | Six Python 3.12 arm64 API functions, plus a site function when CloudFront is off; stdlib + boto3 | Separate permissions for upload, transcription, draft, speech, case reads and statistics |
| Amazon Transcribe | Asynchronous speech recognition; ten Indian-language codes configured | Upload then poll without holding an audio request open; live language support pending validation |
| Amazon Bedrock Nova Lite | Converse call for category, extracted facts, questions and English letter | IAM-based invocation; model ID and region configurable |
| Amazon Translate | English letter and trusted summary to the transcript language | Local-language copy; failures leave the English letter available |
| Amazon Polly | Hindi/English summary and next-step playback using Kajal | Speech playback; unsupported languages are disabled |
| DynamoDB | Case payload, token hash, 30-day TTL; aggregate statistics from a scan | Retains follow-up answers without an account/login flow |
| SAM / CloudFormation | Infrastructure definition and deployment script | Repeatable resource configuration |
| IAM + CloudWatch | Function permissions, logs and metrics | Bucket/table policies are scoped; model and language APIs use wildcard resource permissions |

The frontend is plain HTML, JavaScript and CSS, with a service worker for the app shell. API responses are not
cached. No framework or frontend build step is required. The design targets Mumbai (`ap-south-1`) with
Bedrock in `us-east-1`; the live deployment runs in Sydney (`ap-southeast-2`) with `apac.amazon.nova-lite-v1:0`, because
of the account's region policy.

## Routing and complaint behaviour

`backend/app/knowledge/authorities.json` contains 19 categories. It supplies authorities, addressees, channels,
required details and timelines. Existing source records are in `docs/KB-VERIFICATION.md`; no KB entries were changed
in this reliability pass. This work does not constitute a fresh verification of every listed channel.

The model selects a category and drafts the letter content. The server assigns summary, next steps and urgency from
the KB and composes the addressee block. Checks reject malformed output, invented letter URLs and contact directives,
then use the labelled fallback. These checks reduce errors; they do not prove generated facts are correct.

The fallback scores KB keywords, multilingual intent cues and signals for impersonation fraud, failed payments and
records requests; no single ambiguous word decides a route on its own, except naming the RTI Act. It does not extract facts from the original transcript. Follow-up answers
accumulate across turns. If saving fails, the response reports it and the browser retains answers for a new draft. HTTP APIs stop waiting
after 30 s, so AWS calls have short timeouts and `/draft` skips optional translations when its 26 s budget runs low,
which keeps the labelled fallback reachable when Bedrock is slow.

## Verification completed locally

- **55 tests passed** on 25 November 2026: routing, parsing, handler behaviour, three-turn refinements, case-token
  access and expiry, channel rejection, translation byte limits, storage failures, the 30 s request budget, routing
  regressions and the development and held-out floors.
- **Mode `fallback`, 60 cases:** strict and lenient routing both 58/60 (96.7%); all eight urgent cases flagged;
  filled Details lines after follow-ups in 58/60 letters. First-turn completeness was 0/60. The original routing
  baseline was 33/60. The same set was used for tuning, so these are development results, not held-out accuracy.
- English 19/19, Hindi 19/19, Marathi 10/10, Tamil 10/12. Tamil street-light and road cases remain misrouted.
- **Held-out check, keyword routing only:** 17/24 on new synthetic sentences written after tuning (pre-tuning router
  10/24). Misses were not tuned on; offline Tamil remains the weakest. See `docs/EVAL.md`.
- A desktop browser mock retained the first answer after a later answer and kept the same case. This was a typed
  mock test, not a cloud or phone voice test. `docs/EVAL.md` describes the method and its limits.

**Live Bedrock evaluation:** not yet measured; the deployed account refuses Bedrock calls ("Operation not allowed")
pending AWS verification, so live drafts use the labelled fallback. The deployed stack passed a typed smoke test and
a synthetic Hindi voice test (`docs/TESTLOG.md`). Translation quality, Polly playback, mobile permissions and
end-to-end completion time on a real phone remain unverified. The eval runner invokes the local handler and
live model services in Bedrock mode; it does not test API Gateway or a deployed Lambda.

## Access, retention and costs

Case reads and refinements require a random bearer token. Only its hash is persisted; legacy tokenless and expired
cases cannot be read through the case endpoint. There are no separate identity fields or third-party analytics.
Complaint text, answers and audio may nevertheless contain personal information. Use synthetic examples for demos
and redact recordings. Audio deletion is scheduled after two days and DynamoDB cases after 30; deletion is asynchronous.

The local mock labels rule-based drafting and disables voice. `--real` enables real drafting/translation calls only.
The current public API design has no account login or general abuse/cost protection; this needs assessment before
wider use. Statistics scan stored cases and are not a validated measure of distinct users or resolved complaints.

No cloud costs have been measured. Free Tier eligibility and credits depend on the account; do not assume the stack
is free. A $5 monthly budget notification (`shikayat-saathi-monthly`) exists on the deployed account, as described in
`docs/DEPLOY-STEPS.md`. A budget notification is not a spending cap.
