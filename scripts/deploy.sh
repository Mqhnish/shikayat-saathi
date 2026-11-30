#!/usr/bin/env bash
# One-command deploy: SAM stack (API, Lambdas, DynamoDB, S3, CloudFront) + frontend upload + config.js wiring.
# Prereqs: AWS CLI v2 + SAM CLI, credentials for the hackathon account (AWS Free Tier), Bedrock model access
# checked in the console (us-east-1 → Bedrock → model catalog → Amazon Nova Lite; see docs/DEPLOY-STEPS.md).
set -euo pipefail
cd "$(dirname "$0")/.."
STACK="${STACK:-shikayat-saathi}"
REGION="${AWS_REGION:-ap-south-1}"      # Mumbai for everything except Bedrock (see BedrockRegion parameter)

for required_command in aws sam; do
  if ! command -v "$required_command" >/dev/null 2>&1; then
    echo "Missing prerequisite: $required_command. Install the official AWS CLI and SAM CLI before deploying." >&2
    exit 1
  fi
done

echo "▶ building"
sam build
echo "▶ deploying stack $STACK in $REGION"
sam deploy --stack-name "$STACK" --region "$REGION" --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset --no-fail-on-empty-changeset \
  --parameter-overrides "BedrockRegion=${BEDROCK_REGION:-us-east-1}" "BedrockModelId=${BEDROCK_MODEL_ID:-us.amazon.nova-lite-v1:0}" "UseCloudFront=${USE_CLOUDFRONT:-true}"

API_URL=$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text)
SITE_BUCKET=$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" --query "Stacks[0].Outputs[?OutputKey=='SiteBucketName'].OutputValue" --output text)
SITE_URL=$(aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" --query "Stacks[0].Outputs[?OutputKey=='SiteUrl'].OutputValue" --output text)
DIST_ID=""
if [ "${USE_CLOUDFRONT:-true}" = "true" ]; then
  DIST_ID=$(aws cloudfront list-distributions --query "DistributionList.Items[?DomainName=='${SITE_URL#https://}'].Id" --output text)
  if [ "$DIST_ID" = "None" ]; then DIST_ID=""; fi
fi

echo "▶ writing frontend/config.js → $API_URL"
printf "window.SHIKAYAT_CONFIG = { apiUrl: '%s' };\n" "$API_URL" > frontend/config.js
echo "▶ uploading frontend to s3://$SITE_BUCKET"
aws s3 sync frontend/ "s3://$SITE_BUCKET/" --region "$REGION" --delete --cache-control "max-age=300"
aws s3 cp frontend/sw.js "s3://$SITE_BUCKET/sw.js" --region "$REGION" --cache-control "no-cache" --content-type "application/javascript"
if [ -n "$DIST_ID" ]; then
  aws cloudfront create-invalidation --distribution-id "$DIST_ID" --paths "/*" >/dev/null && echo "▶ CloudFront invalidated"
fi
echo
echo "✅ Live at: $SITE_URL"
echo "   API:     $API_URL"
echo "   (put the SiteUrl in the Techfest submission; keep the stack up through Demo Day, 17 Dec)"
