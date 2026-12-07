# Enterprise Agentic RAG — Architecture 1 (no AWS)

A modular learning baseline for comparing traditional hosting, AWS AI services, AgentCore Runtime and Harness. No AWS account is required for this version.

## Run locally

Requirements: Docker Desktop with Docker Compose v2, an OpenAI API key with billing/model access, and internet access for dependency installation and model requests. From this directory:

```bash
cp .env.example .env
```

Edit `.env`: set `OPENAI_API_KEY`, choose a strong `DEMO_PASSWORD`, and generate two different secrets using `openssl rand -hex 32` (run twice). Assign them to `AUTH_SECRET` and `API_TOKEN_SECRET`. Do not commit `.env`. The defaults use GPT-4o-mini and text-embedding-3-small; check your account's access. Leave LangSmith tracing off unless you want to send traces to that service.

```bash
docker compose up --build
```

Visit http://localhost:3000 and sign in as `employee@example.com` using your configured password. Upload the three files from `documents/` with the document panel. Ask: “What approvals are required to deploy an application processing customer data?” Expected evidence: peer review, tests, change ticket, release owner, security approval and privacy impact assessment. Then ask: “What about emergency changes?” Try an unrelated question to test insufficient evidence. The UI shows completed agent nodes and supporting passages. Reload to see conversation persistence. New conversation starts another thread.

Backend health: http://localhost:8000/health. API documentation: http://localhost:8000/docs (protected endpoints need the short-lived backend JWT; the UI handles it). If startup fails, run `docker compose logs backend frontend`.

```bash
docker compose exec backend pytest -q
docker compose down
```

`docker compose down -v` also deletes the local database, documents and vector index; use only for a deliberate reset.

## Architecture

Next.js/React/TypeScript → Auth.js session → Next.js server-side API proxy (short-lived signed JWT) → FastAPI → LangGraph (LangChain model calls) → OpenAI + Qdrant + PostgreSQL. The ingestion service stores originals on a local Docker volume, parses via LangChain loaders, splits text, generates OpenAI embeddings and indexes Qdrant. Both ingestion and retrieval use the same embedding model/dimension. PostgreSQL stores document metadata and LangGraph checkpoints, including messages. The frontend streams workflow events via SSE; final answer arrives as one event, not token-by-token. LangSmith tracing is optional through environment variables.

## Important modules and future AWS replacements

| Module                                    | Current                               | Future                                 |
| ----------------------------------------- | ------------------------------------- | -------------------------------------- |
| backend/app/services/llm_service.py       | ChatOpenAI                            | ChatBedrockConverse                    |
| backend/app/services/embedding_service.py | OpenAIEmbeddings                      | Bedrock Titan                          |
| backend/app/services/storage_service.py   | LocalStorage                          | S3 adapter                             |
| backend/app/services/vector_service.py    | Qdrant                                | OpenSearch Serverless                  |
| backend/app/rag/ingestion.py              | Custom ingestion                      | Bedrock Knowledge Bases sync           |
| backend/app/rag/retrieval.py              | Custom retrieval                      | Knowledge Bases Retrieve API           |
| backend/app/services/database.py          | PostgreSQL pool                       | RDS PostgreSQL                         |
| backend/app/agent/graph.py                | LangGraph graph                       | Same graph on ECS or AgentCore Runtime |
| backend/app/agent/nodes.py                | Analyze/retrieve/grade/rewrite/answer | Mostly unchanged until Harness         |
| backend/app/api/auth.py, frontend/auth.ts | Auth.js + signed backend token        | Cognito integration                    |
| compose.yaml                              | Local hosting                         | ECR/ECS, Amplify                       |

Model changes need compatibility tests. Embedding changes require new collection/dimension and full re-indexing. Knowledge Bases replaces the custom ingestion/retrieval path, not the entire agent. AgentCore Harness is a later equivalent implementation, not a drop-in replacement for the graph.

## Scope and limitations

Single shared demo user and shared document corpus, not enterprise multi-tenant authorization. Local credentials only; do not expose this configuration to the public internet. No OCR, hybrid search, token-level answer streaming, guaranteed grounding, distributed concurrency, or full production security. The bounded retrieval loop uses a model-based grader and validates citation IDs, not factual entailment. Checkpoints retain retrieved content and old messages; deleting a source does not purge historical checkpoints. Only use non-sensitive documents. Ingestion and deletion span multiple stores without a distributed transaction; production needs durable jobs and reconciliation. Auth.js uses a beta v5 package; dependency versions are partly ranged, not a resolved lockfile. This is a newly baseline; live OpenAI, Docker startup, frontend build and full integration must be verified in your environment if not reported in VALIDATION.md.
