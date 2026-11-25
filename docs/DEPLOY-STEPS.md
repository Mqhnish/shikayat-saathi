# Deployment steps for the team leader

Prepared 25 November 2026. These are instructions for later: none of the AWS commands below were run during local
submission preparation. Start only after the team confirms that its AWS account, permissions and spending approval
are ready. Do not paste credentials, tokens, personal complaints or console screenshots into the repository or chat.
Use synthetic complaints throughout evaluation and recording.

## 1. Install the tools on this Apple Silicon Mac

The current machine is arm64. These commands install software system-wide and may ask for the Mac administrator
password. They do not create an AWS account. Use a fresh temporary directory so installers stay outside the repo.
AWS documents the [CLI installer](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
and [SAM macOS packages](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html).
The SAM page also describes an optional [installer signature check](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/reference-sam-cli-install-verify.html)
(`pkgutil --check-signature aws-sam-cli.pkg`); run it before `sudo installer` if the team wants that assurance.

```bash
INSTALL_DIR=$(mktemp -d /tmp/shikayat-install.XXXXXX)
cd "$INSTALL_DIR"
curl --fail --location https://awscli.amazonaws.com/AWSCLIV2.pkg --output AWSCLIV2.pkg
sudo installer -pkg AWSCLIV2.pkg -target /
curl --fail --location https://github.com/aws/aws-sam-cli/releases/latest/download/aws-sam-cli-macos-arm64.pkg --output aws-sam-cli.pkg
sudo installer -pkg aws-sam-cli.pkg -target /
aws --version
sam --version
```

`sam build` needs Python 3.12 available on PATH; the existing local test environment uses Python 3.14. If Homebrew is
already installed, install [Python 3.12](https://formulae.brew.sh/formula/python@3.12) with:

```bash
brew install python@3.12
export PATH="$(brew --prefix python@3.12)/bin:$PATH"
python3.12 --version
cd '/Users/mohnishrawat/Desktop/Techfest 2026/aws-campus-to-cloud'
.venv/bin/python -m pytest backend/tests -q
```

If Homebrew is absent, use the official Python installer or have the team set up Python 3.12 before proceeding.
Do not install packages into the Lambda code folder. Lambdas use stdlib + the runtime's boto3 only.

## 2. Configure the team's profile privately

The account administrator supplies an authorised non-root identity. Enter its own credentials at the local prompts;
do not put keys in commands, scripts, `.env`, Git or the Drive folder. The profile below avoids using another
project's default profile. See [AWS CLI configuration](https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-configure.html).

```bash
aws configure --profile tokenisers
# At the local prompts: team's access key, team's secret key, region ap-south-1, output json.
export AWS_PROFILE=tokenisers
export AWS_REGION=ap-south-1
export AWS_DEFAULT_REGION=ap-south-1
export AWS_PAGER=''
aws sts get-caller-identity
```

Verify the returned account is the team's hackathon account. If the team uses Identity Center or temporary session
credentials, follow its administrator's login method instead; do not create keys just to match this example.
Environment credentials take precedence over profiles, so use a terminal without another project's AWS credentials.
The account needs permission to create the SAM stack's IAM roles, buckets, table, functions, API and distribution,
and to invoke its language/model services. Resolve permission errors with the administrator rather than sharing keys.

## 3. Create a $5 monthly budget notification before deployment

In the team's Billing and Cost Management console, open **Budgets → Create budget → Customize (advanced)**. Choose a
monthly fixed **Cost budget**, name `shikayat-saathi-monthly`, amount **5 USD**, covering the account across regions.
Add actual-cost email alerts at **50%** and **100%** of the budget; use the team leader's own address and complete any
email verification. Review and create. If a matching budget already exists, inspect it instead of creating a duplicate.

Check the created budget with:

```bash
TEAM_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
aws budgets describe-budget --account-id "$TEAM_ACCOUNT_ID" --budget-name shikayat-saathi-monthly --region us-east-1
aws budgets describe-notifications-for-budget --account-id "$TEAM_ACCOUNT_ID" --budget-name shikayat-saathi-monthly --region us-east-1
```

This is an alert, not a $5 spending cap; notifications can lag usage. See
[AWS budget setup](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-create.html) and
[budget notification limits](https://docs.aws.amazon.com/cost-management/latest/userguide/bcm-lite-use-budget.html).

## 4. Check Amazon Nova Lite access in us-east-1

Open the Bedrock console with **US East (N. Virginia)** selected. Find **Amazon Nova Lite** in the model catalog and
check account access and IAM permission. Since October 2025, AWS enables serverless models in commercial regions by
default and has retired the Model access page; access is controlled by IAM and SCPs
([announcement](https://aws.amazon.com/about-aws/whats-new/2025/10/amazon-bedrock-automatic-enablement-serverless-foundation-models/)). Complete any requirements actually shown for this
account. See [Bedrock model access](https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html).

This repository uses the US inference profile `us.amazon.nova-lite-v1:0`, with calls sent to `us-east-1`. Inference
profiles may route to another US region; account policies must permit the profile's required destinations. Do not
change to a different model or remove policy restrictions just to hide an access failure. After budget/spending
approval, the smoke test at the start of step 6 is the first paid invocation.

## 5. Build and deploy

These commands create billable resources and a public HTTPS application/API. Review that exposure with the team;
the API currently has no general abuse protection. Run only when the team approves deployment. The script uses
`--no-confirm-changeset` and uploads with `s3 sync --delete`, which removes remote site files absent from `frontend/`.
Use only the dedicated stack/site bucket and obtain approval before running it.

```bash
cd '/Users/mohnishrawat/Desktop/Techfest 2026/aws-campus-to-cloud'
export AWS_PROFILE=tokenisers
export AWS_REGION=ap-south-1
export AWS_DEFAULT_REGION=ap-south-1
export BEDROCK_REGION=us-east-1
export BEDROCK_MODEL_ID=us.amazon.nova-lite-v1:0
export STACK=shikayat-saathi
./scripts/deploy.sh
```

If it fails, stop and record the error without keys or identifiers; do not claim the app is deployed. On success,
copy the printed **Live at** URL (`SiteUrl`, CloudFront) and **API** URL (`ApiUrl`). Recover them if needed:

```bash
aws cloudformation describe-stacks --stack-name "$STACK" --region "$AWS_REGION" --query 'Stacks[0].Outputs' --output table
```

Replace `drive-folder/PrototypeURL.txt` with these two lines, using the actual outputs:

```text
Prototype: <SiteUrl, the https://...cloudfront.net URL>
API: <ApiUrl, the https://...execute-api.ap-south-1.amazonaws.com URL>
```

Paste the same SiteUrl into the idea brief's live-URL placeholder. It is the prototype link for judges. Open it over
mobile data, verify the frontend points to the printed API URL, and keep the stack available through 17 December.
Do not commit credentials or `samconfig.toml`. Deployment rewrites `frontend/config.js` with a public API URL;
review that change before committing it.

## 6. Smoke-test the deployed API, then run the paid model evaluation and phone checks

Three different things get tested here, and each says something different:

| Check | What actually runs | What it proves |
|---|---|---|
| `curl` to the deployed `ApiUrl` (below) | API Gateway → deployed Lambda → Bedrock, Translate, DynamoDB | the stack, IAM, CORS headers and the 30 s limit work |
| `run_eval.py --mode bedrock` | the handler code on this Mac → live Bedrock and Translate | routing and letter quality with the real model |
| phone on the `SiteUrl` | CloudFront → PWA → the whole API, including Transcribe and Polly | the product as judges will use it |

First, one synthetic request to the deployed API. It makes one paid model call:

```bash
API_URL=$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$AWS_REGION" --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text)
curl -sS -w '\n%{http_code}' -X POST "$API_URL/draft" -H 'content-type: application/json' \
  -d '{"transcript":"Garbage has not been collected near the school on our street for five days","language":"en"}' \
  | python3 -c 'import sys,json; body,_,code=sys.stdin.read().rpartition("\n"); d=json.loads(body); print("HTTP", code, "| category:", d.get("category_id"), "| fallback:", d.get("fallback", False), "| saved:", d.get("case_saved"), "| elapsed_ms:", d.get("elapsed_ms"))'
```

Expect HTTP 200, category `municipal_garbage`, `fallback: False` and `saved: True`. `fallback: True` means the
deployed Lambda could not use Bedrock (check its CloudWatch log for the warning). An HTTP 503 or 504 after about 30 s
means the request ran past the HTTP API's fixed 30-second integration limit
([quota](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-quotas.html)); `/draft` is built to
answer within 26 s, so record it as a bug. The command prints only those fields; the full response also holds a
`case_token`, which you shouldn't paste anywhere.


With the same profile/region environment from step 5, first run one known case:

```bash
.venv/bin/python scripts/run_eval.py --mode bedrock --only cyber-en-1
```

If the script reports no cases, use a valid ID from `backend/tests/eval_cases.json`. If model calls fail, the handler
can return a fallback: **check the reported fallback count**, not just the exit status. After access works, run:

```bash
.venv/bin/python scripts/run_eval.py --mode bedrock
```

The full evaluation performs two draft turns per case, up to 120 model calls plus translations. It costs money.
It invokes the handler code on this Mac with live Bedrock/Translate; it does **not** test API Gateway, the deployed
Lambda, its IAM role, Transcribe or Polly. The smoke test above covers the deployed path. Dummy cases use an in-memory store and are not saved to DynamoDB. Reports go to ignored
`eval-results/`. Record mode, timestamp, model/profile ID, regions, strict/lenient routing, urgency, completeness,
latency and fallback count in `docs/EVAL.md`. Update the idea brief/build summary only with the measured numbers.
Keep the tuning and synthetic-data caveats. Do not label this a held-out evaluation.

On the deployed URL, use synthetic Hindi, Marathi, Tamil and English complaints on a real phone: microphone
permission, transcription, correct route, translation, two successive follow-ups, copy, PDF, share, and Hindi/English
Listen. Check graceful failures using offline mocks; do not disable production services to simulate them. Measure
mic-to-finished-letter time separately, record observed problems, and fix/retest before recording the demo.

## 7. Finish the local handoff

```bash
.venv/bin/python -m pytest backend/tests -q
.venv/bin/python scripts/export_pdfs.py
```

Inspect both PDFs and confirm live placeholders are filled before submission. Record the video using
`docs/DEMO-VIDEO-SCRIPT.md`, keep it under three minutes, and add `Demo.mp4` or its link to the Drive folder.
The team must separately approve repository visibility, any push, Drive sharing and the portal submission.
No cloud deployment, credentials, budget changes, publishing or submission are performed by this guide itself.
