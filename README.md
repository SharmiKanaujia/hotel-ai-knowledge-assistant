# Hotel AI Knowledge Assistant

A FastAPI-based AI engineering project combining retrieval-augmented
generation (RAG), Amazon Bedrock, MCP tool calling, tenant-scoped
hotel knowledge, and multilingual evaluation.

The application demonstrates how hotel information can be retrieved,
used to ground LLM responses, and exposed through authenticated APIs.

## Key Engineering Results

| Area | Verified result |
|---|---|
| Automated tests | 256 passed, 2 expected failures (local) |
| English retrieval | Hybrid MRR@3: 1.000 across 18 test questions |
| Live multilingual evaluation | 8/8 expected behaviors observed |
| Tenant isolation | Automated authorization and retrieval tests |
| Bedrock reliability | Retry and optional fallback implemented |
| AWS deployment | Lambda, API Gateway, IAM and Terraform |
| CI | Pytest, Docker and security workflows |

These results represent development and evaluation evidence,
not production-scale performance guarantees.

## Architecture

The repository implements multiple API workflows. The following
diagram shows the live RAG request path:

```text
Authenticated Client
        |
        v
Amazon API Gateway
        |
        v
AWS Lambda / FastAPI
        |
        v
Request Validation
and Server-Side Tenant Authorization
        |
        v
RAG Pipeline
        |
        +---------------------------+
        |                           |
        v                           v
Semantic Retrieval             BM25 Retrieval
        |                           |
        +-------------+-------------+
                      |
                      v
           Hybrid Fusion (Opt-in)
             + Reranking
                      |
                      v
          Retrieved Hotel Context
                      |
                      v
        Amazon Bedrock / Nova Lite
                      |
                      v
              Grounded Answer
           + Retrieved Sources
```

Semantic retrieval remains the default. Hybrid retrieval is
configurable and was evaluated locally.

MCP tool calling and constrained Code Mode experiments are
additional workflows, not steps in every RAG request.

## Deployment Status

- **AWS deployment:** Docker-based Lambda, API Gateway and IAM
  authentication were tested.
- **Implemented in code:** Hybrid RAG, tenant-scoped retrieval,
  Bedrock observability, retries, fallback and multilingual support.
- **Evaluated locally or through development AWS calls:** E5 Large,
  hybrid retrieval quality and multilingual Bedrock responses.
- **Not yet established as production deployment:** The complete
  latest multilingual and hybrid configuration at operational scale.

The AWS development region is `ap-southeast-2`.

## Technology Highlights

Python, FastAPI, Docker, Terraform, AWS Lambda, API Gateway,
Amazon Bedrock, Boto3, FastEmbed, BM25, reciprocal rank fusion,
MCP, Code Mode, Pytest and GitHub Actions.
```

## How RAG Works

1. A customer submits a hotel-related question.
2. FastAPI receives and validates the request.
3. The retrieval component searches the hotel's document knowledge base.
4. Relevant information is incorporated into the model prompt.
5. Amazon Bedrock invokes Amazon Nova Lite to generate a response.
6. The API returns the answer with references to the retrieved source documents.

### Example

**Request**

```json
{
  "question": "Where can I leave my car?"
}
```

**Response observed during live AWS testing**

```json
{
  "question": "Where can I leave my car?",
  "answer": "You can leave your car in the parking area provided by the hotel.",
  "sources": ["parking.md"]
}
```

This response was successfully tested through the deployed, IAM-authenticated API Gateway endpoint.

Source references currently identify documents. More precise passage-level citations are planned for a later phase.

## API Endpoints

| Endpoint | Description |
|---|---|
| `POST /ask` | FAQ-based question answering |
| `POST /ask/rag` | Live RAG-powered question answering |
| `GET /chat` | Browser-based chat interface |
| `GET /chat/config` | Chat feature configuration |
| `GET /openapi.json` | OpenAPI specification |

Live RAG is controlled through the `ENABLE_LIVE_RAG` feature flag. Experimental demo RAG can be controlled separately.

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python |
| Backend | FastAPI, Uvicorn |
| AI / LLM | Amazon Bedrock, Amazon Nova Lite |
| Retrieval | RAG, FastEmbed, semantic search |
| AWS SDK | Boto3 |
| Containers | Docker |
| Compute | AWS Lambda, Lambda Web Adapter |
| API | Amazon API Gateway |
| Storage and registry | Amazon S3, Amazon ECR |
| Security | AWS IAM, AWS Signature Version 4 |
| Monitoring | Amazon CloudWatch |
| Infrastructure | Terraform |
| Testing | Pytest |
| Development workflow | Git, GitHub, GitHub Actions |

## Local Development

Clone the repository:

```bash
git clone https://github.com/SharmiKanaujia/hotel-ai-knowledge-assistant.git
cd hotel-ai-knowledge-assistant
```

Create and activate a Python virtual environment.

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
python -m uvicorn main:app --reload
```

Open the API documentation:

```text
http://127.0.0.1:8000/docs
```

For local development, use the FAQ endpoint without enabling live Bedrock inference unless AWS credentials and model permissions are configured.

## Continuous Integration and Security Checks

GitHub Actions provides the following automated checks:

| Workflow | Trigger | Purpose |
|---|---|---|
| [Python Tests](.github/workflows/tests.yml) | Pull requests and pushes to `main` | Run automated pytest checks |
| [Docker Build and Smoke Test](.github/workflows/docker-build.yml) | Pull requests and manual runs | Build and smoke-test the application container |
| [Terraform Checks](.github/workflows/terraform-ci.yml) | Infrastructure-related pull requests and manual runs | Validate Terraform configuration |
| [ZAP Security Scan](.github/workflows/zap-baseline.yml) | Pull requests and manual runs | Run baseline web security checks |

The Python test workflow runs automatically on `main`.
Docker, Terraform, and ZAP workflows do not automatically run
on every push to `main`.

Workflow execution history is available in
[GitHub Actions](https://github.com/SharmiKanaujia/hotel-ai-knowledge-assistant/actions).

## Running Tests

Run the Python test suite:

```bash
python -m pytest
```

The repository includes tests for backend functionality and RAG behavior. Some feature-gated or experimental scenarios may be intentionally marked as expected failures.

## AWS Deployment

The Phase 1 application was deployed as a Docker-based AWS Lambda
function using Amazon ECR and Lambda Web Adapter. This deployment
validated the AWS infrastructure and IAM-authenticated API access.
The latest Phase 2 features, including hybrid retrieval, tenant-scoped
RAG, and multilingual embeddings, have not yet been verified in the
deployed AWS environment.

Terraform configuration is located in:

```text
infra/terraform/
```

The infrastructure includes:

- Private ECR repository for the application container
- Lambda execution role and Bedrock invocation policy
- Container-based Lambda function
- API Gateway HTTP API
- API Gateway–Lambda integration and permissions
- CloudWatch log group
- S3 infrastructure resources

Terraform is used to manage changes through its standard formatting, validation, planning and apply workflow.

The repository does not provide public anonymous access to its deployed AI endpoint. AWS authentication is required.

## Security and Operational Safeguards

The development deployment implements several security and operational controls.

**API authentication**

API Gateway uses AWS IAM authorization. An unsigned request to the live RAG endpoint was tested and rejected with HTTP 403.

**Least-privilege Bedrock permissions**

The dedicated Lambda Bedrock policy allows `bedrock:InvokeModel` for the specific Amazon Nova Lite foundation model in `ap-southeast-2`.

**API throttling**

The deployed API Gateway stage uses a throttling rate of 2 requests per second and a burst limit of 5.

**CloudWatch logging**

The Lambda log group uses a seven-day retention policy.

**Lambda configuration**

The deployed function uses 1,024 MB of memory and a 30-second timeout.

**Cost monitoring**

A monthly AWS cost budget is managed by Terraform in `infra/terraform/budget.tf`. It sends an email alert when actual spend passes 50%, 80% and 100% of the monthly limit. The limit and the alert email are Terraform variables (`monthly_budget_limit_usd` and `budget_alert_email`). The email is not stored in the repository: set it in an untracked `terraform.tfvars` file or with the `TF_VAR_budget_alert_email` environment variable.

A separate zero-spend budget, created in the AWS console, sends an alert as soon as any charge appears.

AWS Budgets provides spending notifications rather than a hard spending limit.

These controls are appropriate for an educational proof of concept and do not constitute a complete production security assessment.

## Deployment Verification

The following scenarios have been tested successfully:

| Test | Result |
|---|---|
| Local FastAPI backend functionality | Passed |
| Docker-based application execution | Passed |
| AWS Lambda FAQ invocation | Passed |
| Authenticated API Gateway FAQ request | Passed |
| Anonymous API access rejection | HTTP 403 |
| Bedrock IAM policy inspection | Passed |
| Live Bedrock RAG through direct Lambda invocation | Passed |
| Live Bedrock RAG through authenticated API Gateway | Passed |
| CloudWatch log group and retention | Verified |
| API Gateway throttling configuration | Verified |

## Engineering Challenges

### 1. Lambda Container Image Compatibility

The original Docker image format was incompatible with the Lambda container-image requirements.

The image was rebuilt for Linux AMD64 using a compatible OCI image manifest, resolving the deployment problem.

### 2. Containerized Embedding Model

The semantic retrieval pipeline required embedding-model resources to be available inside the container.

The deployment image was configured to include the model assets needed by the application.

### 3. AWS Authentication and API Authorization

API Gateway uses IAM authentication rather than permitting anonymous calls.

Authenticated API testing required generating AWS Signature Version 4 requests.

### 4. Terraform and AWS Credential Management

Infrastructure changes involved resolving temporary AWS credential expiration and intermittent Terraform AWS provider startup issues.

### 5. Bedrock Model Permissions

Lambda initially needed a dedicated permission to invoke the selected foundation model.

A model-specific IAM policy was added and verified before enabling live RAG.


## Retrieval Architecture and Evaluation

The application supports two retrieval strategies:

- **Semantic (default):** FastEmbed vector similarity search.
- **Hybrid (opt-in):** Semantic search, BM25 keyword retrieval, reciprocal rank fusion (RRF), and intent-based reranking.

Set the retrieval strategy using:

```powershell
$env:RAG_RETRIEVAL_MODE="hybrid"
```

The default remains `semantic`. Hybrid retrieval has not yet been enabled in the deployed AWS environment.

### Retrieval Quality

We evaluated both strategies using two versioned datasets containing 18 English-language hotel questions.

| Dataset | Cases | Semantic MRR@3 | Hybrid MRR@3 |
|---|---:|---:|---:|
| Golden | 10 | 0.850 | 1.000 |
| Challenge | 8 | 0.938 | 1.000 |
| Combined | 18 | 0.889 | 1.000 |

Both approaches achieved 100% Hit Rate@3 across these cases.

Hybrid retrieval ranked the expected chunk first in all 18 cases, compared with 14 of 18 for semantic retrieval.

The combined MRR@3 improvement was approximately 12.5% relative.

### Local Retrieval Latency

Measured on a local development machine with a warmed embedding model, using 30 requests per approach and alternating execution order.

| Metric | Semantic | Hybrid |
|---|---:|---:|
| Average | 50.48 ms | 49.84 ms |
| Median | 47.91 ms | 46.56 ms |
| Minimum | 39.74 ms | 40.10 ms |
| Maximum | 137.12 ms | 113.41 ms |

Observed retrieval latency was comparable between the two strategies.

These are local retrieval measurements, not end-to-end API latency. They exclude Bedrock inference and network latency.

### Reproducing Evaluations

```bash
python -m evaluations.compare_retrieval evaluations/chunk_golden_dataset.json
python -m evaluations.compare_retrieval evaluations/challenge_dataset.json
python -m evaluations.benchmark_retrieval_latency
```

### Limitations

- Both datasets are small and English-only.
- Each evaluation question has one expected chunk.
- The Hit Rate@3 metric does not demonstrate perfect answer correctness.
- The current hybrid implementation requires semantic relevance before admitting keyword matches.
- The reranker is rule-based rather than a cross-encoder model.
- Initial multilingual Bedrock answer evaluation and tenant-scoped RAG
  isolation tests are complete, but larger evaluation datasets,
  deployed-environment verification, and production-scale latency
  testing remain outstanding.
- No general performance advantage is claimed from these limited experiments.


## Phase 2 — AI Engineering Enhancements


Phase 2 expands the project beyond basic RAG into secure AI workflows and measurable evaluation.

### Implemented

- Tenant-aware MCP hotel tools and authorization
- Bedrock tool calling
- Constrained Code Mode execution and AI-generated plans
- Traditional MCP versus Code Mode benchmarking
- Live Amazon Bedrock benchmark scripts
- Hybrid retrieval and intent-based reranking (opt-in)
- Retrieval quality and local latency evaluations
- Automated security and regression tests


### Completed Phase 2 Enhancements

- Tenant-aware MCP hotel tools and authorization.
- Bedrock tool calling and constrained Code Mode workflows.
- Hybrid semantic + BM25 retrieval with RRF and reranking.
- Structured Bedrock token, latency, and cost-estimate metrics.
- Retry handling and optional model fallback.
- Tenant-scoped RAG document retrieval and API enforcement.
- Configurable multilingual embeddings and Japanese BM25.
- Automated regression, security, and grounding tests.
- Live English/Japanese Bedrock answer evaluation.

### Remaining Production Hardening

The planned Phase 2 implementation is complete.
The following improvements are tracked for Phase 3:

- Verify deployment of the latest hybrid, tenant-scoped,
  and multilingual features in the AWS environment.
- Expand answer-quality and multilingual evaluation datasets.
- Improve source attribution beyond retrieved-document lists.
- Add CloudWatch alarms, dashboards, and failure metrics.
- Benchmark model memory, latency, concurrency, and costs.
- Develop a scalable hotel knowledge ingestion/update process.
- Extend production security and operational validation.


## Bedrock Inference Observability

The live RAG path emits structured JSON metrics after
successful Amazon Bedrock inference.

### Recorded Metrics

| Field | Description |
|---|---|
| event | Event type: bedrock_inference |
| model_id | Model used for inference |
| input_tokens | Input tokens reported by Bedrock |
| output_tokens | Output tokens reported by Bedrock |
| total_tokens | Total tokens reported by Bedrock |
| latency_ms | Bedrock inference call duration |
| estimated_cost_usd | Estimated inference cost in USD |

Logs do not intentionally include guest questions,
prompts, retrieved documents, credentials, or model answers.

### Cost Configuration

Configure the applicable input and output prices
in USD per million tokens:

- BEDROCK_INPUT_USD_PER_MILLION_TOKENS
- BEDROCK_OUTPUT_USD_PER_MILLION_TOKENS

Rates must be verified against current AWS Bedrock
pricing for the selected model and region.

If pricing is not configured or token usage is
unavailable, estimated_cost_usd is null.

Estimated costs are not official AWS billing amounts.

### Logging

The application writes structured JSON records to stdout.

When deployed on AWS Lambda with logging configured,
these records are captured by CloudWatch Logs.

Observability failures are handled separately so that
metric calculation errors do not interrupt successful
guest responses.

### Current Limitations

- Latency measures the Bedrock inference call, not the
  entire HTTP request.
- Cost estimates require manually configured rates.
- Failed Bedrock inference attempts are not yet
  instrumented with structured failure metrics.
- CloudWatch metric filters, alarms and dashboards
  are not yet configured.
- Detailed production validation remains outstanding.


### Bedrock Retry and Model Fallback

The live RAG inference path supports retries for transient
Amazon Bedrock failures and optional model fallback.

#### Retry behavior

- The primary model receives up to 3 attempts.
- Retries use exponential backoff: 1 second, then 2 seconds.
- Transient errors, such as throttling, service unavailability,
  and selected network failures, are retryable.
- Permanent errors, including access denial and request
  validation errors, are not retried.
- After retry exhaustion, the original error is propagated
  unless an eligible fallback model is configured.

#### Optional fallback

Set the environment variable:

    BEDROCK_FALLBACK_MODEL_ID=<compatible-model-id>

Fallback is disabled when this variable is unset or empty.

When the primary model exhausts retries due to an eligible
transient failure:

1. The application attempts the configured backup model once.
2. Both models receive the same grounded RAG prompt.
3. Successful responses retain the existing answer and source
   structure.
4. Observability records the model that actually responded.

Fallback is not attempted for permanent errors or when the
backup model ID matches the primary model ID.

The backup model must support the Bedrock Converse API and
be available and authorized in the selected AWS region.

#### Failure behavior

If the primary and backup models both fail, the application
raises the final Bedrock error. It does not fabricate an answer.

#### Observability

Inference latency includes primary retries, backoff delays,
and fallback execution when applicable.

Current limitations:

- Fallback is attempted only once.
- Failed inference attempts do not yet emit dedicated
  structured failure metrics.
- Model-specific cost rates are not automatically updated
  when fallback changes the selected model.
- Production validation and alerting are separate work.


## RAG Tenant Isolation

The live RAG endpoint supports tenant-scoped hotel knowledge
retrieval.

### Security Model

- Each hotel's knowledge is stored separately under
  `knowledge/tenants/<tenant_id>/`.
- The live `/ask/rag` endpoint obtains its tenant ID from
  the server-side `HOTEL_TENANT_ID` configuration.
- Tenant authorization uses the existing TenantContext
  and authorize_tenant security functions.
- Guest requests cannot specify or override the tenant ID.
- Invalid and unknown tenant identifiers are rejected
  or return no documents.
- Semantic and BM25 keyword retrieval operate only on
  documents belonging to the selected tenant.
- Hybrid retrieval preserves tenant isolation across
  both retrieval branches.
- Unknown tenants never fall back to shared knowledge.

### Configuration

For a hotel-specific deployment, configure:

    HOTEL_TENANT_ID=hotel_tokyo
    ENABLE_LIVE_RAG=true

The configured tenant must be authorized by the application's
tenant-security policy and have a corresponding knowledge
directory.

### Backward Compatibility

Internal retrieval functions retain an optional unscoped mode
for legacy single-hotel usage.

The live RAG API requires a configured tenant and does not
expose this unscoped mode to guests.

### Security Testing

Tests verify:

- Tenant ID validation and directory traversal protection.
- Unknown-tenant behavior.
- Tenant propagation through semantic, keyword, and hybrid search.
- Separate RAG contexts for hotels with identical filenames.
- Server-side tenant authorization.
- Rejection of guest-supplied tenant overrides.

### Current Limitations

- The server-configured tenant approach is designed for
  hotel-specific deployments.
- A shared multi-hotel deployment requires trusted per-request
  authentication and tenant resolution.
- Production deployment and access-control validation remain
  necessary.


## Multilingual RAG Evaluation

The assistant supports configurable embedding models,
hybrid retrieval, and English/Japanese hotel questions.

### Embedding Models

| Model | English Hybrid MRR@3 (18 cases) | Notes |
|---|---:|---|
| BAAI/bge-small-en-v1.5 | 1.000 | Current default |
| paraphrase-multilingual-MiniLM-L12-v2 | 0.778 | Lightweight multilingual candidate |
| intfloat/multilingual-e5-large | 1.000 | Promising multilingual candidate |

These results come from two small English retrieval
datasets (10 golden cases and 8 challenge cases).
They are not production-scale accuracy estimates.

E5 Large requires significantly more local model
storage and memory than the smaller candidates.
Its suitability for production deployment remains
under evaluation.

### Live AWS Bedrock Evaluation

Configuration:
- Embedding: multilingual-e5-large
- Retrieval: Hybrid
- LLM: Amazon Nova Lite
- Region: ap-southeast-2

Observed results:
- 2/2 supported Japanese questions answered correctly.
- 6/6 unsupported English/Japanese questions refused.
- 6/6 refusals returned empty source lists.
- Bedrock inference latency ranged from
  approximately 0.82 to 6.73 seconds.

These results describe eight observed inference
calls, not a guarantee against hallucinations.

### Grounding and Source Attribution

The system instructs the LLM to answer using only
retrieved hotel knowledge and to refuse unsupported
questions.

The API's `sources` field represents retrieved
context documents, not independently verified
claim-level citations.

When the model returns the configured refusal,
the application clears the source list.

### Limitations

- Embedding similarity alone cannot establish
  whether sufficient evidence exists to answer.
- E5 Large may assign high similarity scores to
  documents unrelated to unsupported questions.
- The live evaluation dataset is small.
- Source attribution is not claim-level verification.
- Model resource usage, prefix handling, and
  broader multilingual evaluations need further
  validation before production deployment.



**Project status:** Phase 1 and Phase 2 implementation completed.
Phase 3 focuses on deployment verification, production hardening,
expanded evaluation, and operational readiness.


**Repository:** https://github.com/SharmiKanaujia/hotel-ai-knowledge-assistant
