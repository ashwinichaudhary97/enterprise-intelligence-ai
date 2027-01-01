<h1 align="center">Enterprise Intelligence AI</h1>

<p align="center">
  <strong>Secure enterprise knowledge retrieval and evidence-grounded question answering</strong>
</p>

<p align="center">
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white">
  <img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-Frontend-FF4B4B?logo=streamlit&logoColor=white">
  <img alt="Qdrant" src="https://img.shields.io/badge/Qdrant-Vector_Search-DC244C">
  <img alt="GPT OSS" src="https://img.shields.io/badge/GPT--OSS-120B-334155">
</p>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#evaluation-results">Results</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#security">Security</a> ·
  <a href="#getting-started">Getting Started</a> ·
  <a href="#documentation">Documentation</a>
</p>

---

## Overview

Enterprise Intelligence AI is an authenticated retrieval-augmented
generation (RAG) application designed to retrieve, synthesize and
present information from heterogeneous enterprise knowledge sources.

The project combines systematic retrieval experimentation,
document-level authorization, grounded answer generation and an
interactive application backed by reusable Python modules.

Rather than relying exclusively on vector similarity, the system
combines lexical and semantic retrieval, conditional query rewriting
and token-budgeted evidence selection.

### Performance highlights

| Metric | Verified result |
|---|---:|
| Indexed enterprise documents | **20,000** |
| Knowledge source types | **9** |
| Indexed chunks | **85,160** |
| Development retrieval questions | **329** |
| Optimized Recall@5 | **88.00%** |
| Recall@100 | **97.25%** |
| Development generation structural validation | **95.32%** |
| Automated regression tests | **51 passed** |

> Retrieval results are development-set measurements on a curated
> benchmark corpus. Structural validation is not semantic answer
> accuracy. See the [evaluation methodology](docs/EVALUATION_METHODOLOGY.md)
> for experimental scope and qualifications.

## Key capabilities

| Capability | Implementation |
|---|---|
| 🔍 Hybrid retrieval | BM25 and BGE dense embeddings with weighted rank fusion |
| 🧠 Adaptive search | Conditional LLM-based query rewriting |
| 📑 Evidence selection | Ranked, deduplicated and token-budgeted contexts |
| 💬 Grounded answers | GPT-OSS-120B with evidence references |
| 🔐 Access control | Authenticated document-level authorization before retrieval |
| 🛡️ Secure API | Server-side roles, session validation and request quotas |
| ⚡ Efficient inference | Lightweight ONNX-based embedding runtime |
| 🖥️ Interactive application | Streamlit frontend and FastAPI backend |

## Evaluation results

### Retrieval performance

All three configurations below were evaluated on the same
329 explicit-evidence development questions.

| Metric | Dense baseline | Weighted hybrid | Hybrid + rewrite |
|---|---:|---:|---:|
| Recall@5 | 65.73% | 87.39% | **88.00%** |
| Recall@10 | 71.55% | 89.75% | **90.01%** |
| Recall@20 | 75.91% | **93.14%** | 92.95% |
| Recall@100 | 82.24% | 97.01% | **97.25%** |
| Precision@5 | 18.97% | 25.11% | **25.23%** |
| Precision@10 | 10.64% | 13.34% | 13.34% |
| nDCG@5 | 0.6173 | 0.8251 | **0.8274** |
| nDCG@10 | 0.6336 | 0.8290 | **0.8300** |
| MRR@5 | 0.6305 | 0.8212 | **0.8222** |
| MRR@10 | 0.6365 | 0.8236 | **0.8240** |
| Hit rate@5 | 70.82% | 90.27% | **90.88%** |
| Complete evidence coverage@5 | 60.18% | 82.98% | **83.59%** |

**Recall@5 improved by 22.27 percentage points, representing
approximately 33.87% relative improvement over the dense baseline.**

### Retrieval optimization progression

| Configuration | Recall@5 |
|---|---:|
| Fixed-token dense baseline | 65.73% |
| Source-aware dense retrieval | 68.08% |
| Source-aware equal-weight hybrid | 78.69% |
| Fixed-token BM25 | 87.01% |
| Fixed-token weighted hybrid | 87.39% |
| Conditional query rewriting | **88.00%** |

### Context quality

| Document-level metric | Dense context | Optimized context |
|---|---:|---:|
| Document recall | 71.12% | **89.93%** |
| Document precision | 13.49% | **19.27%** |
| Complete evidence coverage | 65.96% | **86.93%** |
| Multi-document complete coverage | 43.08% | **72.31%** |

These are document-level evidence coverage measurements, not
semantic answer-level context evaluation scores.

### Grounded generation

| Measurement | Development result |
|---|---:|
| Completed responses | 235 |
| Question categories represented | 10 |
| Structurally valid responses | 224 |
| Structural validation rate | **95.32%** |
| Answered | 194 |
| Partial | 13 |
| Insufficient evidence | 17 |
| Validation failures | 11 |
| Generation latency p50 | 2.96 s |
| Generation latency p95 | 6.59 s |

The generation sample includes exploratory and prompt-development
cases. Independent semantic evaluation and held-out evaluation
remain pending.

Detailed results: [Retrieval scorecard](evaluation/retrieval_development.json)
· [Generation scorecard](evaluation/generation_development.json)

## Architecture

```mermaid
flowchart TD
    U[Authenticated user] --> UI[Streamlit interface]
    UI --> API[FastAPI backend]
    API --> AUTH[Session authentication]
    AUTH --> ACL[Document permissions]

    ACL --> EMB[Query embeddings]
    EMB --> D[Dense search]
    EMB --> S[BM25 search]

    ACL -. Mandatory filter .-> D
    ACL -. Mandatory filter .-> S

    D --> R[Weighted rank fusion]
    S --> R

    R --> RW{Conditional rewrite enabled and needed?}
    RW -->|Yes| W[Rewrite and authorized retrieval]
    W --> M[Merge rankings]
    RW -->|No| C[Authorized context selection]
    M --> C

    C --> L[GPT-OSS-120B]
    L --> V[Response and citation validation]
    V --> UI
```

Every retrieval branch applies the authenticated document allowlist
before candidate selection. Authorization is checked again during
evidence hydration, context construction and citation validation.

## Knowledge corpus

The indexed corpus contains 20,000 unique enterprise knowledge
documents representing nine source types.

| Source | Documents |
|---|---:|
| Slack | 12,913 |
| Gmail | 3,522 |
| Linear | 1,066 |
| Google Drive | 778 |
| HubSpot | 462 |
| Confluence | 356 |
| Fireflies | 321 |
| GitHub | 293 |
| Jira | 289 |
| **Total** | **20,000** |

The evaluation uses 350 development and 150 held-out benchmark
questions. Corpus construction and benchmark attribution are
documented in the [methodology](docs/EVALUATION_METHODOLOGY.md#corpus-and-benchmark-design).

## Retrieval engineering

### Chunking strategy selection

| Strategy | Chunks | Dense Recall@5 | Weighted hybrid Recall@5 |
|---|---:|---:|---:|
| Fixed 384 | 85,160 | 65.73% | **87.39%** |
| Fixed 510 | 63,867 | 64.72% | Not evaluated |
| Recursive 384 | 100,168 | 61.72% | 84.13% |
| Source-aware 384 | 95,300 | **68.08%** | 84.47% |

Fixed-token chunking was selected after evaluating retrieval
strategies jointly rather than optimizing dense retrieval alone.

### Selected configuration

| Parameter | Value |
|---|---|
| Chunk size / overlap | 384 / 64 tokens |
| Dense encoder | BAAI/bge-base-en-v1.5 |
| Dense vector dimensions | 768 |
| Sparse encoder | Qdrant BM25 |
| Similarity | Cosine |
| Fusion | Weighted reciprocal rank fusion |
| BM25 / dense weight | 90% / 10% |
| RRF constant | 60 |
| Candidate limit | 100 |
| Conditional rewrite | Zero top-ten document overlap |
| Context budget | Approximately 4,096 tokens |
| Maximum context chunks | 12 |
| Default cross-encoder reranking | Disabled |

Query rewriting is available as an enhanced search mode.
Fast mode avoids the additional rewrite request.

[Retrieval configuration](configs/retrieval.json)

## Security

### Role-based document access

| Permission | Admin | Analyst | Viewer |
|---|:---:|:---:|:---:|
| Shared documents | Yes | Yes | Yes |
| Analyst-level documents | Yes | Yes | No |
| Restricted documents | Yes | No | No |
| Accessible documents | 20,000 | 18,047 | 14,053 |

Document permissions are simulated reproducibly for demonstration
and security verification.

### Security controls

- Salted password hashing and expiring authenticated sessions.
- Server-side role and document permission resolution.
- Mandatory ACL filters before dense and sparse search.
- Authorization checks on hydrated chunks and citations.
- Cross-user context reuse rejection.
- Public-demo restriction to viewer accounts.
- Persistent local request quotas and login rate limits.
- Environment-based credential management.

### Verified security results

| Verification | Result |
|---|---:|
| Document ACL filter probes | 18/18 passed |
| Live hybrid retrieval role probes | 3/3 passed |
| Observed unauthorized retrieval exposures | 0 |
| Observed unauthorized context exposures | 0 |
| Observed unauthorized prompt exposures | 0 |
| Observed unauthorized citation exposures | 0 |
| Public API security integration checks | 19 passed |

Security results describe the tested scenarios, including simulated
permissions and controlled response fixtures. They are not a
production security certification.

[Security verification](evaluation/security_verification.json)
· [Deployment safeguards](evaluation/deployment_security_verification.json)

## Performance optimization

The application uses FastEmbed and ONNX Runtime rather than
loading a heavyweight PyTorch embedding runtime.

| Optimization | Verified observation |
|---|---|
| Embedding compatibility | Mean cosine similarity: 0.999994 across ten sampled chunks |
| Local warm query encoding | Approximately 75 ms in resource assessment |
| Authorized payload retrieval | Ranking and context equivalence preserved in tested probes |
| Rewrite workflow | Reduced from three hybrid searches to two |
| CPU-only runtime | No locally hosted generative model |

In two local role-specific retrieval probes, authorized payload
optimization reduced observed retrieval time by 69.33% and 40.69%
respectively. These are individual probe measurements rather than
representative production latency benchmarks.

[Embedding compatibility](evaluation/embedding_runtime.json)
· [Runtime verification](evaluation/pipeline_verification.json)
· [Application verification](evaluation/application_verification.json)

## Technology stack

| Layer | Technologies |
|---|---|
| Language | Python 3.11 |
| Frontend | Streamlit |
| Backend | FastAPI, Uvicorn |
| Vector database | Qdrant |
| Dense embeddings | BGE-base-en-v1.5, FastEmbed, ONNX Runtime |
| Sparse retrieval | BM25 |
| LLM inference | GPT-OSS-120B through Qubrid |
| Authentication and quotas | SQLite |
| Experimentation | Kaggle, Hugging Face Datasets |
| Dependency management | uv |
| Testing and quality | Pytest, Ruff, GitHub Actions |

## Repository structure

```text
enterprise-intelligence-ai/
├── enterprise_intelligence_ai/
│   ├── api.py                 REST API
│   ├── authentication.py      User authentication and sessions
│   ├── authorization.py       Document access control
│   ├── permissions.py         Simulated corpus permissions
│   ├── embeddings.py          Dense and sparse query encoding
│   ├── retrieval.py           Ranking and retrieval utilities
│   ├── secure_retrieval.py    ACL-aware Qdrant retrieval
│   ├── generation.py          Evidence and citation validation
│   ├── llm.py                 Language model client
│   ├── service.py             Authenticated RAG service
│   ├── pipeline.py            End-to-end orchestration
│   └── request_limits.py      Persistent request quotas
├── configs/                   Frozen experiment configurations
├── evaluation/                Aggregate evaluation scorecards
├── notebooks/                 Corpus and retrieval experiments
├── docs/                      Technical documentation
├── tests/                     Automated regression tests
├── .github/workflows/          Continuous integration
├── streamlit_app.py            Application interface
├── cloud_verification.py       Cloud runtime feasibility check
├── pyproject.toml              Dependency configuration
└── uv.lock                     Locked dependencies
```

## Getting started

### Local setup

Requirements: Python 3.11, uv and access to the required
Qdrant collections and Qubrid API.

```powershell
git clone https://github.com/ashwinichaudhary97/enterprise-intelligence-ai.git
Set-Location enterprise-intelligence-ai
uv sync --locked

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Configure the credentials described in
[.env.example](.env.example).

The application requires the selected indexed dense and sparse
collections, the corresponding document permission registry and
provisioned local user accounts. Private data, credentials and
authentication databases are intentionally excluded from Git.

Clean-environment provisioning and deployment instructions will
be expanded once the hosted application is finalized.

### Start the backend

```powershell
uv run --locked uvicorn enterprise_intelligence_ai.api:app --host 127.0.0.1 --port 8000
```

### Start the frontend

In a separate terminal:

```powershell
uv run --locked streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

| Local service | Address |
|---|---|
| Application | http://127.0.0.1:8501 |
| Backend | http://127.0.0.1:8000 |
| Interactive API documentation | http://127.0.0.1:8000/docs |

### API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Service health |
| POST | /auth/login | Authenticate |
| GET | /auth/me | Current authenticated identity |
| POST | /auth/logout | Revoke session |
| POST | /ask | Authorized knowledge retrieval and answer generation |

### Quality checks

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python -m pytest -q
```

The latest local application-security milestone passed
51 automated tests.

[GitHub Actions](https://github.com/ashwinichaudhary97/enterprise-intelligence-ai/actions)

## Documentation

| Resource | Description |
|---|---|
| [Evaluation methodology](docs/EVALUATION_METHODOLOGY.md) | Experimental design, measurements and limitations |
| [Engineering failure log](docs/FAILURE_LOG.md) | Observed regressions, engineering decisions and resolutions |
| [Retrieval configuration](configs/retrieval.json) | Selected search parameters |
| [Generation configuration](configs/generation.json) | Grounded generation parameters |
| [Retrieval results](evaluation/retrieval_development.json) | Development retrieval scorecard |
| [Generation results](evaluation/generation_development.json) | Development generation scorecard |
| [Security results](evaluation/security_verification.json) | Authentication and ACL verification |
| [Application results](evaluation/application_verification.json) | Application and optimization verification |
| [Deployment security](evaluation/deployment_security_verification.json) | Public-demo safeguards |

### Experimental notebooks

- [Corpus preparation](notebooks/corpus_preparation.ipynb)
- [Dense retrieval baseline](notebooks/dense_retrieval_baseline.ipynb)
- [Chunking comparison](notebooks/chunking_comparison.ipynb)

Notebooks retain the research workflow. Application functionality
is implemented in reusable Python modules.

## Project status

| Milestone | Status |
|---|---|
| Corpus preparation and indexing | Complete |
| Retrieval experimentation and optimization | Complete |
| Grounded development generation | Complete for selected sample |
| Authentication and ACL integration | Implemented and verified |
| FastAPI and Streamlit application | Locally verified |
| Cloud embedding feasibility | Verified |
| Independent semantic answer evaluation | Pending |
| Final held-out evaluation | Pending |
| Full hosted application | Pending |

Cloud feasibility page:
[View runtime verification](https://enterprise-intelligence-ai.streamlit.app/).

The feasibility page is not yet the full hosted RAG application.

---

<p align="center">
  <strong>Enterprise Intelligence AI</strong><br>
  Retrieval engineering · Grounded generation · Secure enterprise AI
</p>
