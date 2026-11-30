# Test log: first AWS deploy (30 Nov 2026)

Deployed by Anay from Windows 11 (Git Bash, AWS CLI 2.42.5, SAM CLI 1.174.1, Python 3.12.10) to the team's
HACKATHON account, signed in with `aws login` (no access keys). Stack `shikayat-saathi`, region **ap-southeast-2
(Sydney)**, `UseCloudFront=false`, `BedrockRegion=ap-southeast-2`, `BedrockModelId=apac.amazon.nova-lite-v1:0`.

Live: https://jrghjxwhxh.execute-api.ap-southeast-2.amazonaws.com/ (site and API on the same HTTPS origin).

## What the real account rejected, and what changed

| # | What happened | Cause | Change |
|---|---|---|---|
| 1 | `aws login` refused ap-south-1 | The HACKATHON project only allows sign-in in ap-southeast-2 | Profile region ap-southeast-2 |
| 2 | ap-south-1 and us-east-1 calls: `explicit deny in a service control policy` | The account's organization allows only Sydney | Deployed to ap-southeast-2, Bedrock via the `apac.` Nova Lite profile |
| 3 | Transcribe and Translate: `explicit deny in a service control policy`, every region | Same organization policy blocks both services | Not fixable in code. Voice input is unavailable on this account; the local-language letter copy is empty (English letter still produced, by design) |
| 4 | `sam build`: YAML parse error at `/transcribe/{job}` and `/case/{id}` | Unquoted `{` inside a YAML flow mapping | Quoted both paths in `template.yaml` |
| 5 | `SiteDistribution` CREATE_FAILED: "Your account must be verified before you can add new CloudFront resources" | New-account CloudFront verification (AWS Support) | New `UseCloudFront` parameter. With `false`, `SiteFunction` (`backend/app/static_site.py`, stdlib + boto3) serves the PWA from the private site bucket through the HTTP API, over HTTPS. `deploy.sh` passes `USE_CLOUDFRONT` and skips invalidation when it is off |
| 6 | `deploy.sh` on Windows: `sam` not found | SAM installs only `sam.cmd`; Git Bash does not resolve `.cmd` | Local shim on PATH, outside the repo (no repo change) |
| 7 | Smoke test returned `fallback: true` | Bedrock Converse, both `amazon.nova-lite-v1:0` and `apac.amazon.nova-lite-v1:0`: `ValidationException: Operation not allowed`. Model is listed ACTIVE; invocation is blocked for the account | **Open.** Needs the account owner to enable Bedrock use (account verification / plan upgrade). No code change |

Also seen on the deploying machine: global `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`/`AWS_SESSION_TOKEN` and
`AWS_DEFAULT_REGION=us-west-2` from another project override the profile. Unset them in the deploy shell.

## Smoke test (deployed path)

One synthetic request: "Garbage has not been collected near the school on our street for five days" (en).

| Check | Result |
|---|---|
| `GET /` | 200, text/html |
| `GET /app.js` | 200, application/javascript |
| `config.js` | points at the same API URL |
| `POST /draft` | HTTP 200, `municipal_garbage`, **fallback true**, saved true, 477 ms |

So the stack, IAM, DynamoDB and the KB-only fallback route work on AWS. The Bedrock path has not run on AWS yet
(item 7). The live Bedrock eval was not run, since every call would fall back.
