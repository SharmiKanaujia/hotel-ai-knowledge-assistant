# Hotel AI Knowledge Assistant

**A cloud-deployed Retrieval-Augmented Generation (RAG) application built with FastAPI, Amazon Bedrock, Docker, AWS Lambda, and Terraform.**

This project demonstrates how to design, build, test, and deploy a generative AI application that answers hotel-related questions using a document-based knowledge base.

Instead of relying only on predefined answers, the application retrieves relevant hotel information and uses **Amazon Nova Lite** through Amazon Bedrock to generate grounded responses with source-document references.

## Project Highlights

- Python REST API developed with FastAPI
- Hotel FAQ knowledge base and semantic document retrieval
- Retrieval-Augmented Generation (RAG) with FastEmbed
- Generative AI integration using Amazon Bedrock Converse API
- Amazon Nova Lite foundation model
- Docker containerization with a bundled embedding model
- Serverless deployment using AWS Lambda and Lambda Web Adapter
- Amazon API Gateway with AWS IAM authentication
- Infrastructure as Code using Terraform
- Amazon ECR container image storage
- CloudWatch logging and retention
- API throttling and model-specific IAM permissions
- Automated testing with Pytest

## Architecture

```text
        Authenticated Client
                |
                | HTTPS + AWS SigV4
                v
        Amazon API Gateway
                |
                v
             AWS Lambda
          (Docker Container)
                |
                v
          FastAPI Backend
                |
                v
         RAG Orchestration
                |
                v
       Semantic Document Retrieval
          (FastEmbed Model)
                |
                v
       Retrieved Hotel Documents
                |
                v
        Amazon Bedrock
        (Amazon Nova Lite)
                |
                v
        Generated Answer
        + Source References
```

**Infrastructure:** Terraform manages the main application resources, including Lambda, API Gateway, ECR, S3, IAM and CloudWatch.

**Deployment region:** AWS Sydney (`ap-southeast-2`), used as the project's development environment.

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

## Running Tests

Run the Python test suite:

```bash
python -m pytest
```

The repository includes tests for backend functionality and RAG behavior. Some feature-gated or experimental scenarios may be intentionally marked as expected failures.

## AWS Deployment

The application is deployed as a Docker-based AWS Lambda function using Amazon ECR and Lambda Web Adapter.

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
- Final Bedrock answer quality, multilingual retrieval, tenant-scoped RAG document isolation, and production latency require additional validation.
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

### Remaining Improvements

- Failure-aware benchmark reporting
- Token usage, cost, and latency observability
- Model retry and fallback in the main RAG path
- Japanese multilingual retrieval
- Tenant isolation for RAG documents
- End-to-end answer-quality evaluation
- Production validation of the hybrid retrieval strategy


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



**Phase 2 hardening target:** January 15, 2027.


**Repository:** https://github.com/SharmiKanaujia/hotel-ai-knowledge-assistant
