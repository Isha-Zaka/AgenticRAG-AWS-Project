#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
region="${AWS_REGION:-us-east-1}"
account=$(aws sts get-caller-identity --query Account --output text)
registry="$account.dkr.ecr.$region.amazonaws.com"
tag="${IMAGE_TAG:-$(date -u +%Y%m%d%H%M%S)}"
aws ecr get-login-password --region "$region" | docker login --username AWS --password-stdin "$registry"
for part in backend frontend; do
  repo="enterprise-rag-aws-$part"
  if ! aws ecr describe-repositories --region "$region" --repository-names "$repo" >/dev/null 2>&1; then
    aws ecr create-repository --region "$region" --repository-name "$repo" --image-tag-mutability IMMUTABLE --image-scanning-configuration scanOnPush=true >/dev/null
  fi
  docker buildx build --platform linux/amd64 --provenance=false --sbom=false --push -t "$registry/$repo:$tag" "./$part"
done
printf 'BACKEND_IMAGE=%s\nFRONTEND_IMAGE=%s\n' "$registry/enterprise-rag-aws-backend:$tag" "$registry/enterprise-rag-aws-frontend:$tag" > infrastructure/images.env
cat infrastructure/images.env
