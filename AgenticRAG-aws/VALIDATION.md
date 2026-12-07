# Validation — Architecture 2

Executed in the authoring environment:
- Extracted the exact Architecture 1 source archive and adapted its modular implementation.
- Python compilation of all backend source/test files: passed.
- TypeScript/TSX transpilation syntax diagnostics: passed (not full type checking or Next.js build).
- `PYTHONPATH=backend python -m pytest -q backend/tests/test_aws_adapters.py`: 4 passed (mocked Guardrail, retrieval result adapter and ingestion state tests).
- Both deployment shell scripts: `bash -n` passed.
- Hosting CloudFormation YAML and Docker Compose YAML parsed locally (not AWS service-side validation).

Not executed: full dependency installation, original LangGraph tests (LangGraph not installed here), Docker image builds, real Bedrock calls, RDS connection, CloudFormation provisioning, or full browser/end-to-end validation. Docker and AWS CLI are not available in this environment. Deployment may require adjustments for account permissions, resource availability, quotas, dependency versions or service configuration. The AWS resources have not been created. Follow the README and verify in your own learning account.

Learning limitations: demo account/shared knowledge base; co-located frontend/backend task shares one IAM task role; no Cognito/Amplify, production autoscaling, full tracing, automated AI resource provisioning or production-grade data migration; explicitly triggered KB sync; no distributed transaction for S3/database/job-state mutations; no automated grounding guardrail; workflow event SSE rather than token streaming. CloudFormation hosting is configured for direct regional Nova Lite, an existing domain and an ACM certificate. RDS snapshots may remain after stack deletion. Do not use real sensitive data.
