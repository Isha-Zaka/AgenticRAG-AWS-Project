#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source images.env
source deployment.env
aws cloudformation deploy --region "${AWS_REGION:-us-east-1}" --stack-name "${STACK_NAME:-enterprise-rag-aws}" --template-file hosting.yaml --capabilities CAPABILITY_IAM --parameter-overrides \
  BackendImage="$BACKEND_IMAGE" FrontendImage="$FRONTEND_IMAGE" BucketName="$S3_BUCKET" KnowledgeBaseId="$KNOWLEDGE_BASE_ID" DataSourceId="$DATA_SOURCE_ID" GuardrailId="$GUARDRAIL_ID" GuardrailVersion="${GUARDRAIL_VERSION:-1}" ModelId="${BEDROCK_MODEL_ID:-amazon.nova-lite-v1:0}" DomainName="$DOMAIN_NAME" CertificateArn="$CERTIFICATE_ARN" AllowedCidr="$ALLOWED_CIDR"
aws cloudformation describe-stacks --region "${AWS_REGION:-us-east-1}" --stack-name "${STACK_NAME:-enterprise-rag-aws}" --query 'Stacks[0].Outputs' --output table
