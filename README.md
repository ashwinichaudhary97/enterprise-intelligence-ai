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
  <a href="#project-summary">Overview</a> ·
  <a href="#final-retrieval-ablation">Results</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#security">Security</a> ·
  <a href="#getting-started">Getting Started</a> ·
  <a href="#technical-deep-dive">Technical Deep Dive</a> ·
  <a href="#documentation">Documentation</a>
</p>

---

## Project summary

### Overview

Enterprise Intelligence AI is an authenticated retrieval-augmented
generation (RAG) application designed to retrieve, synthesize and
present information from heterogeneous enterprise knowledge sources.

The project combines systematic retrieval experimentation,
document-level authorization, grounded answer generation and an
interactive application backed by reusable Python modules.

Rather than relying exclusively on vector similarity, the system
combines lexical and semantic retrieval, conditional query rewriting
and token-budgeted evidence selection.

### Key achievements

| Measurement | Result |
|---|---:|
| Indexed enterprise documents | **20,000** |
| Knowledge source types | **9** |
| Indexed chunks | **85,160** |
| Recall@5 | **65.73% to 88.00%** |
| Relative Recall@5 improvement | **33.87%** |
| Complete evidence coverage@5 | **60.18% to 83.59%** |
| Development structural validation | **95.32%** |
| Automated regression tests | **51 passed** |

![Retrieval engineering progression](docs/assets/retrieval_progression.svg)

### Main retrieval ablation

| Configuration | R@5 | P@5 | MRR@10 | nDCG@10 | P50 | P95 |
|---|---:|---:|---:|---:|---:|---:|
| Dense (Fixed 384, baseline) | 65.73 | 18.97 | 63.65 | 63.36 | 145.53 ms | 239.11 ms |
| Dense (Fixed 510) | 64.72 | 18.66 | 62.29 | 62.27 | 236.73 ms | 255.26 ms |
| Dense (Recursive 384) | 61.72 | 17.99 | 60.36 | 60.02 | 228.76 ms | 245.51 ms |
| Dense (Source-aware 384) | 68.08 | 19.51 | 63.98 | 63.78 | 227.62 ms | 429.38 ms |
| BM25 (Fixed 384) | 87.01 | 24.56 | 82.40 | 82.95 | 133.43 ms | 142.20 ms |
| Hybrid | 87.39 | 25.11 | 82.36 | 82.90 | 272.19 ms | 380.06 ms |
| Hybrid + Reranking | 81.99 | 22.74 | 77.81 | 78.28 | 617.68 ms | 708.78 ms |
| **Hybrid + Rewrite** | **88.00** | **25.23** | **82.40** | **83.00** | 282.74 ms | 1851.72 ms |

Retrieval quality scores are from the original development experiments. Latency was measured separately across the same 329 development questions per configuration, using a revised prompt for the rewriting latency benchmark. Timing excludes authentication, ACL processing, context construction and answer generation.

Scores are expressed on a 0-100 scale. Fixed 510 reserves two special-token positions within the embedding model's 512-token input capacity. Hybrid uses weighted reciprocal rank fusion; Hybrid + Rewrite adds conditional query rewriting. See the [expanded retrieval ablation](#final-retrieval-ablation) for detailed configurations and available latency measurements.

Retrieval measurements are based on 329 explicit-evidence
development questions. Structural validation measures response
format and citation-reference validity, not semantic correctness.

### Key capabilities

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

### Architecture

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

### Technology stack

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

### Application status

The authenticated application has been verified locally.
Cloud embedding feasibility has also been verified.

[Cloud runtime verification](https://enterprise-intelligence-ai.streamlit.app/)
is a feasibility page, not the full hosted application.
Independent semantic evaluation, held-out evaluation and full
deployment remain pending.

## Technical deep dive

### Knowledge corpus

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

### Retrieval engineering

#### Establishing the dense baseline

The initial experiments isolated chunking as a retrieval variable.
Fixed-token, recursive and source-aware segmentation were compared
using the same dense embedding model and candidate depth.

#### Chunking strategy selection

| Strategy | Chunks | Dense Recall@5 | Weighted hybrid Recall@5 |
|---|---:|---:|---:|
| Fixed 384 | 85,160 | 65.73% | **87.39%** |
| Fixed 510 | 63,867 | 64.72% | Not evaluated |
| Recursive 384 | 100,168 | 61.72% | 84.13% |
| Source-aware 384 | 95,300 | **68.08%** | 84.47% |

Fixed-token chunking was selected after evaluating retrieval
strategies jointly rather than optimizing dense retrieval alone.

Source-aware segmentation initially produced the strongest dense
Recall@5. However, selecting chunking solely on dense retrieval
would have overlooked its interaction with lexical search.

#### Introducing lexical and hybrid retrieval

Enterprise evidence often contains exact identifiers, technical
terminology and project-specific vocabulary. BM25 was introduced
to complement semantic similarity.

Fixed-token BM25 substantially improved Recall@5. Equal-weight
fusion did not outperform BM25 alone, motivating sparse-dominant
weighted reciprocal rank fusion.

Joint evaluation of chunking and hybrid retrieval established
fixed 384-token segmentation as the selected configuration.
It required fewer chunks than the recursive and source-aware
alternatives while achieving higher weighted-hybrid Recall@5.

#### Final retrieval ablation

| Configuration | R@5 | P@5 | MRR@10 | nDCG@10 | P50 | P95 |
|---|---:|---:|---:|---:|---:|---:|
| Dense (Fixed 384, baseline) | 65.73 | 18.97 | 63.65 | 63.36 | 145.53 ms | 239.11 ms |
| Dense (Fixed 510) | 64.72 | 18.66 | 62.29 | 62.27 | 236.73 ms | 255.26 ms |
| Dense (Recursive 384) | 61.72 | 17.99 | 60.36 | 60.02 | 228.76 ms | 245.51 ms |
| Dense (Source-aware 384) | 68.08 | 19.51 | 63.98 | 63.78 | 227.62 ms | 429.38 ms |
| BM25 (Fixed 384) | 87.01 | 24.56 | 82.40 | 82.95 | 133.43 ms | 142.20 ms |
| Hybrid 50:50 (Fixed 384) | 79.19 | 22.80 | 74.75 | 76.49 | 356.94 ms | 393.47 ms |
| Hybrid 90:10 (Fixed 384, Fast) | 87.39 | 25.11 | 82.36 | 82.90 | 272.19 ms | 380.06 ms |
| Hybrid + reranking (Fixed 384) | 81.99 | 22.74 | 77.81 | 78.28 | 617.68 ms | 708.78 ms |
| **Hybrid + rewrite (Fixed 384, Enhanced)** | **88.00** | **25.23** | **82.40** | **83.00** | 282.74 ms | 1851.72 ms |

Retrieval quality scores are from the original development experiments. Latency was measured separately across the same 329 development questions per configuration, using a revised prompt for the rewriting latency benchmark. Timing excludes authentication, ACL processing, context construction and answer generation.

Scores are expressed on a 0-100 scale. Chunk sizes are in tokens.
Hybrid weights use BM25:dense ordering. All configurations use
a 100-chunk candidate limit before document-level evaluation.

P50 and P95 represent measured live retrieval latency where
available. Offline-only configurations reuse saved rankings or
offline candidate scores. Their processing times are not
substitutes for complete live retrieval latency.

#### Why reranking was rejected

Full cross-encoder reranking reduced Recall@5 from 87.39% to
81.99%. Conservative rank fusion was also evaluated but did
not outperform the selected weighted hybrid configuration.

The default pipeline therefore excludes cross-encoder reranking.
This avoids extra model computation without sacrificing the
observed retrieval quality.

#### Why rewriting is conditional

Query rewriting is activated when the dense and sparse top-ten
document sets have no overlap.

Only 44 of 329 development questions activated rewriting.
Recall@5 on this subset improved from 64.02% to 68.56%,
while overall Recall@5 increased from 87.39% to 88.00%.

Fast mode retains weighted hybrid retrieval without rewriting.
Enhanced mode permits conditional rewriting when additional
retrieval refinement is needed.

#### Selected configuration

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

[Detailed evaluation methodology](docs/EVALUATION_METHODOLOGY.md)
and [engineering failure log](docs/FAILURE_LOG.md) retain
additional configurations, experimental metrics and limitations.

### Context selection and grounded generation

Retrieving relevant documents is not sufficient if their
evidence never reaches the language model. Context selection
therefore uses ranked, deduplicated chunks within a fixed
token budget.

#### Evidence coverage

| Document-level metric | Dense context | Optimized context |
|---|---:|---:|
| Document recall | 71.12% | **89.93%** |
| Document precision | 13.49% | **19.27%** |
| Complete evidence coverage | 65.96% | **86.93%** |
| Multi-document complete coverage | 43.08% | **72.31%** |

These are document-level evidence coverage measurements, not
semantic answer-level context evaluation scores.

Complete multi-document context coverage improved from 43.08%
to 72.31%, demonstrating stronger evidence availability for
questions requiring information across documents.

#### Grounded generation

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

### Security

#### Role-based document access

| Permission | Admin | Analyst | Viewer |
|---|:---:|:---:|:---:|
| Shared documents | Yes | Yes | Yes |
| Analyst-level documents | Yes | Yes | No |
| Restricted documents | Yes | No | No |
| Accessible documents | 20,000 | 18,047 | 14,053 |

Document permissions are simulated reproducibly for demonstration
and security verification.

#### Security controls

- Salted password hashing and expiring authenticated sessions.
- Server-side role and document permission resolution.
- Mandatory ACL filters before dense and sparse search.
- Authorization checks on hydrated chunks and citations.
- Cross-user context reuse rejection.
- Public-demo restriction to viewer accounts.
- Persistent local request quotas and login rate limits.
- Environment-based credential management.

#### Verified security results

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

### Performance optimization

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

#### Measured processing overhead

| Measurement | P50 | P95 |
|---|---:|---:|
| Shared offline cross-encoder scoring | 220.35 ms | 251.20 ms |
| Additional rewrite latency, activated questions | 1.393 s | 1.741 s |
| Development answer generation | 2.96 s | 6.59 s |
| Offline ranked context selection | 0.089 ms | 0.117 ms |

These measurements cover different processing stages and
experimental environments. They must not be added together
or interpreted as representative end-to-end application latency.

The final paired evaluation will report representative
end-to-end latency and inference cost separately.

### Repository structure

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

### Getting started

#### Local setup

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

#### Start the backend

```powershell
uv run --locked uvicorn enterprise_intelligence_ai.api:app --host 127.0.0.1 --port 8000
```

#### Start the frontend

In a separate terminal:

```powershell
uv run --locked streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

| Local service | Address |
|---|---|
| Application | http://127.0.0.1:8501 |
| Backend | http://127.0.0.1:8000 |
| Interactive API documentation | http://127.0.0.1:8000/docs |

#### API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Service health |
| POST | /auth/login | Authenticate |
| GET | /auth/me | Current authenticated identity |
| POST | /auth/logout | Revoke session |
| POST | /ask | Authorized knowledge retrieval and answer generation |

#### Quality checks

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python -m pytest -q
```

The latest local application-security milestone passed
51 automated tests.

[GitHub Actions](https://github.com/ashwinichaudhary97/enterprise-intelligence-ai/actions)

### Documentation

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

#### Experimental notebooks

- [Corpus preparation](notebooks/corpus_preparation.ipynb)
- [Dense retrieval baseline](notebooks/dense_retrieval_baseline.ipynb)
- [Chunking comparison](notebooks/chunking_comparison.ipynb)

Notebooks retain the research workflow. Application functionality
is implemented in reusable Python modules.

### Project status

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
