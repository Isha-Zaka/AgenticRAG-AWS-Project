# Enterprise Agentic RAG — Architecture 2 (Traditional AWS)

This is a cumulative AWS adaptation of the supplied Architecture 1 ZIP. The same Next.js UI, FastAPI APIs, LangGraph workflow, prompts, PostgreSQL persistence and sample company policies are retained. There is no AgentCore Runtime or Harness in this version.

## Architecture

Browser → HTTPS Application Load Balancer → ECS/Fargate task (Next.js → FastAPI → LangGraph). The task calls Bedrock Nova Lite (Converse), Bedrock Guardrails (ApplyGuardrail), S3 (upload/delete), and Bedrock Knowledge Bases (Retrieve and ingestion job APIs). The Knowledge Base uses S3, Titan Text Embeddings V2 (1024 dimensions) and OpenSearch Serverless. RDS PostgreSQL holds documents' application records and LangGraph checkpoints. ECR stores the two Docker images, CloudWatch receives logs, and Secrets Manager injects application/database secrets.

For this package, **both frontend and backend run as two containers in one Fargate task**, communicating over localhost; the ALB exposes only the frontend. This is a deliberate alternative to the earlier Amplify frontend plan to retain the existing SSE proxy and simplify deployment. Amplify, Cognito, autoscaling, and separate per-container IAM roles are not implemented. Auth.js demo authentication is retained. A task role is shared by both containers. All signed-in demo users share the documents. Use only fictional data. This is a learning system, not a hardened enterprise deployment.

## 1. Prepare AWS AI resources (Console, once)

Use a dedicated learning account/environment in `us-east-1` and an AWS CLI profile with temporary credentials and provisioning permissions. Check the pricing of OpenSearch Serverless, RDS, Fargate, public IPv4 addresses, ALB, Secrets Manager, S3 and model usage before proceeding. No resources are provisioned by downloading this package.

1. Bedrock Model Catalog: choose Nova Lite (`amazon.nova-lite-v1:0`) and test it in the playground. This template assumes direct regional model invocation, not a cross-region inference profile. If direct invocation is not available, select a supported model and update the task-role resource policy appropriately.
2. S3: create a dedicated general-purpose bucket, block public access, default SSE-S3 encryption. Do not upload real internal documents. Keep this bucket dedicated to this app. The app writes under `documents/`.
3. Bedrock Knowledge Bases: create a **vector-store-based Knowledge Base**, with S3 as data source, your bucket and inclusion prefix `documents/`, Titan Text Embeddings V2 (`amazon.titan-embed-text-v2:0`, 1024 dimensions), default chunking, and OpenSearch Serverless. Use the console's quick-create vector store option or reuse a collection with a new compatible index and required text/vector/metadata field mappings. Do not reuse the manually indexed Qdrant/OpenSearch index from the earlier lessons. Have the console create the Knowledge Base service role; ensure it has bucket read/list permissions, Titan invocation permission, `aoss:APIAccessAll` and the collection data-access permissions. Record the Knowledge Base ID and data source ID. See the official guide: https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-create.html
4. Bedrock Guardrails: create a guardrail, enable prompt attack/content filters, configure blocked sensitive information types (e.g. SSN and credit card numbers), publish version 1 (or record your chosen published version). The app blocks on any intervention, including masking actions. It does not implement contextual grounding or automated reasoning checks. Record ID and version.

S3, Knowledge Base, data source, OpenSearch and Guardrail are deliberately provisioned in the console, not duplicated in the hosting CloudFormation stack. If you already created these during the previous lessons, reuse them after checking the configuration. You can start with an empty bucket; upload the sample policies through the application later. Do not start ingestion or modify S3 externally while the application is using the dedicated source, because the app tracks ingestion state in PostgreSQL.

## 2. Optional: test the AWS application on your computer before deploying

Docker Desktop, AWS CLI v2, and a working authenticated profile are required. The local test uses PostgreSQL in Docker, not RDS. It uses **real AWS AI services**, not mocks. No OpenAI API key is needed.

```bash
cp .env.example .env
# Fill in the actual AWS resource IDs and generate three different secrets/passwords.
openssl rand -hex 32
aws sso login --profile rag-dev
# If you are using a different profile, substitute its name.
eval "$(aws configure export-credentials --profile rag-dev --format env)"
docker compose up --build
```

The local development identity needs `bedrock:InvokeModel`, `bedrock:ApplyGuardrail`, `bedrock:Retrieve`, `bedrock:StartIngestionJob`, `bedrock:GetIngestionJob`, and `s3:PutObject` / `s3:DeleteObject` scoped to the selected resources. Provisioning permissions are separate. The hosting template defines the same runtime permissions for the ECS task role. Do not put AWS credentials in `.env` or commit secrets. Refresh expired credentials and recreate the backend container.

Visit http://localhost:3000 and sign in as `employee@example.com` with `DEMO_PASSWORD`. Upload the sample documents, click **Sync Knowledge Base**, wait for READY, then ask a question. If you test locally and later deploy to ECS, use a fresh dedicated bucket/KB or remove the local test documents and sync before deploying; local document records are not automatically migrated to RDS. Do not use local and cloud copies concurrently on one data source.

## 3. Deploy to ECS/Fargate

The CloudFormation template provisions the VPC (two public and two isolated DB subnets), HTTPS ALB, security groups, ECS cluster/service/task, Fargate compute, RDS PostgreSQL, IAM roles, CloudWatch and Secrets Manager. It references the existing AI resources from step 1.

Prerequisites: Docker with buildx, AWS CLI v2, provisioning permissions including CloudFormation, IAM role creation/pass role, ECS, ECR, RDS, EC2 networking, ELB, CloudWatch and Secrets Manager. Obtain a domain/subdomain you control and an issued ACM public certificate in `us-east-1` for that name (DNS validation). The template requires HTTPS; it does not create a domain or certificate. Select your own public IP CIDR for ALB ingress. The demo should not be exposed to the internet generally.

```bash
export AWS_PROFILE=rag-dev
export AWS_REGION=us-east-1
aws sso login --profile "$AWS_PROFILE"
aws sts get-caller-identity
bash infrastructure/push-images.sh
cp infrastructure/deployment.env.example infrastructure/deployment.env
# Edit deployment.env with your real IDs, hostname, certificate ARN and IP CIDR.
bash infrastructure/deploy.sh
```

`push-images.sh` creates two private ECR repositories if needed, builds Linux AMD64 images and pushes unique tagged versions. `deploy.sh` passes image URIs and resource IDs into CloudFormation. Stack creation can fail if quotas, account permissions, model availability, network or resource IDs are wrong. Inspect CloudFormation Events and ECS logs for details. Do not assume stack creation succeeds until the CLI reports it.

After stack creation, in DNS create a CNAME for the chosen subdomain pointing to the `LoadBalancerDNS` output, or a Route 53 alias using `LoadBalancerZone`. Retrieve the generated demo password in Secrets Manager using `DemoPasswordSecret` output (do not share it). Open the `AppUrl` output and log in as `employee@example.com`.

The backend uses an ECS task IAM role; no AWS API access keys or OpenAI API key are deployed. The task execution role pulls images, injects secrets and publishes logs. RDS is private and uses TLS certificate verification. Fargate tasks use public subnets and public IPs for outbound AWS access but inbound security-group rules allow only the ALB to reach frontend port 3000. Backend port 8000 is not exposed publicly. For a hardened production design, use isolated workloads, private subnets and VPC endpoints or NAT, separate task roles, multi-user identity and authorization, and appropriate scaling/monitoring.

## 4. Verify functionality

1. Log in, upload the three files from `documents/` (original baseline fictional policies).
2. Click **Sync Knowledge Base**. The status changes DIRTY → SYNCING → READY. On FAILED, inspect the Bedrock ingestion job and retry via the button after fixing errors. If a start call fails after AWS accepts it, wait for that job to finish before retrying. Do not mutate the source outside the app.
3. Ask: `What approvals are required to deploy an application that processes customer data?` Expect an answer with citations and the agent node trace. The retrieval chunks are now returned by AWS, so exact wording/citation count may differ from Architecture 1.
4. Ask: `What about emergency deployments?` to test conversation context. Refresh to test checkpoint persistence.
5. Ask: `What is the company's stock price?` Expect insufficient evidence. Test a synthetic prompt attack/PII input against your configured guardrail, not real sensitive data. A policy-dependent block is expected for configured detection categories.
6. Delete a sample document, sync again, and verify that a new conversation cannot retrieve the deleted document. Previously saved conversations/checkpoints can still contain historical information. This baseline does not implement a data-retention or deletion policy for conversation history.
7. Review CloudWatch logs and ECS task health.

The application deliberately disallows retrieval while the index is DIRTY, SYNCING or FAILED, preventing stale retrieval during normal upload/delete/sync operations. Document records, S3 changes and job-state writes are not one distributed transaction; reconciliation is needed after partial failures. For production, use an outbox/job queue, durable reconciliation, concurrency controls scoped by tenant, and automated ingestion. The sample app serializes turns and mutations via a PostgreSQL advisory lock and uses a single running task by default. Guardrails are not a replacement for authorization or a guarantee against unsafe outputs. The raw LLM response is checked before returning answer and citations, and retrieved excerpts are checked before passing to the model. This is workflow-event SSE, not token streaming.

## 5. Migration map

| Architecture 1 | Architecture 2 |
|---|---|
| ChatOpenAI | ChatBedrockConverse (Nova Lite) |
| OpenAIEmbeddings | Titan V2 configured inside Knowledge Base |
| LocalStorage | S3Storage |
| Qdrant + custom indexing/search | OpenSearch Serverless managed through Knowledge Base |
| LangChain document loaders and splitters | Knowledge Base ingestion |
| Custom Retriever | Knowledge Base Retrieve API, adapted to same document schema |
| No managed safety layer | Bedrock Guardrails input, retrieved excerpt, output checks |
| Local PostgreSQL | RDS PostgreSQL (same checkpoint and DB code) |
| Local Docker Compose | ECR images + ECS/Fargate + HTTPS ALB |
| Local env secrets | Secrets Manager + IAM roles |
| Optional LangSmith | CloudWatch logs; detailed agent tracing can be added |
| Next.js/Auth.js/FastAPI/LangGraph | Retained (small compatibility and UI changes) |

## 6. Clean up

When finished, delete the hosting CloudFormation stack, inspect for retained RDS snapshots (delete only if not needed), check Secrets Manager and CloudWatch. Separately delete the two ECR repositories/images if not needed. Delete the dedicated Bedrock data source/Knowledge Base, then the OpenSearch Serverless collection and associated access/network/encryption policies if not shared; delete the Guardrail and empty/delete the dedicated S3 bucket if no longer needed. Check billing and any retained resources. Deleting the hosting stack does NOT delete separately created AI services. Do not delete shared or production resources.

## Validation

See VALIDATION.md. No live AWS deployment or full Docker build was performed in the authoring environment. This is a source implementation and deployment configuration, not a claim of a running cloud application.
