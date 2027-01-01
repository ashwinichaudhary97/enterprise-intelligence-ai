# Enterprise Intelligence AI

Enterprise knowledge retrieval and grounded question answering.

## Overview

Enterprise Intelligence AI was developed to investigate
retrieval relevance, evidence coverage and reliable question
answering across heterogeneous enterprise knowledge sources.

Retrieval experiments and reusable ranking utilities were
completed. Grounded answer generation was evaluated through
an initial functional smoke test. Application integration,
access control and deployment remained under development.

## Experimental retrieval architecture

```mermaid
flowchart TD
    A[Enterprise benchmark corpus] --> B[Fixed-token chunking]
    B --> C[BGE dense embeddings]
    B --> D[BM25 sparse embeddings]
    C --> E[Qdrant dense index]
    D --> F[Qdrant sparse index]
    Q[User question] --> R[Dense and sparse retrieval]
    E --> R
    F --> R
    R --> G[Weighted reciprocal rank fusion]
    G --> H{Rewrite activated?}
    H -->|Yes| W[Rewrite and retrieve again]
    W --> M[Merge original and rewritten rankings]
    M --> I[Ranked context selection]
    H -->|No| I
    I --> J[GPT-OSS-120B generation]
    J --> K[Citation reference validation]
```

The diagram represented the evaluated experimental pipeline,
not a deployed end-to-end application.

## Technology stack

| Component | Technology |
|---|---|
| Programming language | Python 3.11 |
| Dependency management | uv |
| Dataset processing | Hugging Face Datasets |
| Dense embeddings | BAAI/bge-base-en-v1.5 |
| Sparse retrieval | BM25 through FastEmbed |
| Vector database | Qdrant Cloud |
| Ranking | Weighted reciprocal rank fusion |
| Generation | GPT-OSS-120B through Qubrid |
| Experiment environment | Kaggle |
| Software quality | Pytest, Ruff, GitHub Actions |

## Dataset

The experiments used an evidence-aware subset of
[EnterpriseRAG-Bench](https://huggingface.co/datasets/onyx-dot-app/EnterpriseRAG-Bench).

| Dataset characteristic | Value |
|---|---:|
| Original benchmark documents | 511,962 |
| Selected documents | 20,000 |
| Enterprise source types | 9 |
| Indexed chunks in selected configuration | 85,160 |
| Development questions | 350 |
| Explicit-evidence development questions | 329 |
| Held-out questions | 150 |
| Preserved gold evidence documents | 722 |

All 722 identified gold-supporting documents were retained.
The corpus selection used evidence identifiers from both
question splits. Results therefore represented an evidence-aware
subset rather than unrestricted full-corpus retrieval.

## Retrieval evaluation

The same 329 explicit-evidence development questions were
used across the retrieval configurations.

| Metric | Dense baseline | Weighted hybrid | Hybrid + rewrite |
|---|---:|---:|---:|
| Recall@5 | 65.73% | 87.39% | 88.00% |
| Recall@10 | 71.55% | 89.75% | 90.01% |
| Recall@20 | 75.91% | 93.14% | 92.95% |
| Recall@100 | 82.24% | 97.01% | 97.25% |
| Precision@5 | 18.97% | 25.11% | 25.23% |
| Precision@10 | 10.64% | 13.34% | 13.34% |
| nDCG@5 | 0.6173 | 0.8251 | 0.8274 |
| nDCG@10 | 0.6336 | 0.8290 | 0.8300 |
| MRR@5 | 0.6305 | 0.8212 | 0.8222 |
| MRR@10 | 0.6365 | 0.8236 | 0.8240 |
| Hit Rate@5 | 70.82% | 90.27% | 90.88% |
| Complete Evidence Coverage@5 | 60.18% | 82.98% | 83.59% |

Recall@5 improved by 22.27 percentage points, equivalent
to approximately 33.87% relative improvement over the
dense baseline.

These results were measured on development questions.
Final held-out evaluation remained pending.

## Chunking comparison

| Strategy | Chunks | Dense Recall@5 | Weighted hybrid Recall@5 |
|---|---:|---:|---:|
| Fixed 384 | 85,160 | 65.73% | 87.39% |
| Fixed 510 | 63,867 | 64.72% | Not evaluated |
| Recursive | 100,168 | 61.72% | 84.13% |
| Source-aware | 95,300 | 68.08% | 84.47% |

## Context selection evaluation

| Metric | Dense ranked | Optimized ranked |
|---|---:|---:|
| Document recall | 71.12% | 89.93% |
| Document precision | 13.49% | 19.27% |
| Complete evidence coverage | 65.96% | 86.93% |
| Multi-document complete coverage | 43.08% | 72.31% |

These metrics measured document-level evidence coverage
rather than answer-level context quality.

## Engineering decisions

- Fixed 384-token chunking with 64-token overlap was selected
  after dense, sparse and hybrid comparisons.
- Weighted fusion retained 90% BM25 and 10% dense ranking
  weight, with a maximum candidate pool of 100 chunks.
- With full sparse candidate lists, the selected fusion
  weights primarily reordered BM25 candidates.
- Full cross-encoder reranking reduced Recall@5 and was not
  enabled by default.
- Automatic relevance-based metadata filtering produced no
  activations under the evaluated rule.
- Conditional query rewriting activated for 44 of 329
  development questions and was retained as a configurable
  quality enhancement.
- Rank-ordered context selection used exact-content
  deduplication and an estimated 4,096-token budget.

## Grounded generation smoke test

Eight development questions were evaluated using GPT-OSS-120B
with prepared retrieval contexts.

| Metric | Result |
|---|---:|
| Completed API requests | 8/8 |
| Answered responses | 5 |
| Insufficient-evidence responses | 2 |
| Response validation failures | 1 |
| Response validation pass rate | 87.50% |
| Generation latency p50 | 1,308.38 ms |
| Generation latency p95 | 2,173.83 ms |
| Mean reported input tokens | 4,961.38 |
| Mean reported completion tokens | 173.25 |

Reference validation did not establish factual correctness
or citation support. The smoke test did not establish
abstention accuracy or overall answer quality.

## Repository structure

```text
enterprise_intelligence_ai/  Reusable retrieval utilities
configs/                     Selected retrieval configuration
evaluation/                  Aggregate experimental results
notebooks/                   Corpus and retrieval experiments
tests/                       Automated retrieval tests
docs/                        Methodology and engineering failures
.github/workflows/           Continuous integration
```

## Local setup

Python 3.11 and uv were used for dependency management.

```powershell
git clone https://github.com/ashwinichaudhary97/enterprise-intelligence-ai.git
Set-Location enterprise-intelligence-ai
uv sync --locked
```

For Qdrant access, copy the environment template and configure
the required credentials locally.

```powershell
Copy-Item .env.example .env
```

Credentials, datasets and large computational artifacts were
excluded from version control.

The local environment supported reusable retrieval utilities
and automated tests. Computational experiments used Kaggle
with attached datasets and notebook-specific dependencies.

## Software quality

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python -m pytest -q
```

Twelve retrieval unit tests passed at the documented checkpoint.

## Documentation

- [Evaluation methodology](docs/EVALUATION_METHODOLOGY.md)
- [Engineering failure log](docs/FAILURE_LOG.md)
- [Retrieval results](evaluation/retrieval_development.json)
- [Generation smoke-test results](evaluation/generation_smoke.json)
- [Retrieval configuration](configs/retrieval.json)

## Current limitations

- Development retrieval results were not held-out results.
- Corpus selection incorporated benchmark evidence.
- Document-level relevance did not establish chunk-level
  evidence sufficiency.
- Answer correctness, faithfulness and citation support
  remained unevaluated.
- Production access control, ingestion, application integration,
  end-to-end latency and deployment remained unverified.
- Complete retrieval experiment replay from the public
  repository remained outstanding.


## Security and access control

The backend implements three authenticated roles with document-level
authorization enforced before dense and sparse retrieval.

| Role | Accessible documents | Inaccessible documents |
|---|---:|---:|
| Admin | 20,000 | 0 |
| Analyst | 18,047 | 1,953 |
| Viewer | 14,053 | 5,947 |

Document permissions were assigned reproducibly using a deterministic
SHA-256-based simulation. They do not represent real enterprise
access-control policies.

SQLite-backed authentication uses salted PBKDF2-HMAC-SHA256 password
hashes and expiring, hashed session tokens. Roles are resolved from
authenticated server-side identities.

Both retrieval branches and subsequent chunk fetching enforce the
document allowlist. Context construction and citation validation
perform additional authorization checks.

### Security verification

| Verification | Observed result |
|---|---:|
| Filtered ACL probes | 18/18 passed |
| Authorized filter probes | 12/12 passed |
| Unauthorized filter exposures | 0/6 |
| Live hybrid retrieval role probes | 3/3 passed |
| Unauthorized retrieval exposures | 0 |
| Unauthorized context exposures | 0 |
| Unauthorized prompt exposures | 0 |
| Unauthorized citation exposures | 0 |

Unauthorized direct chunk access, invalid sessions, cross-user
context access, unknown citations and revoked sessions were rejected.

These results were obtained using stored-vector probes and controlled
response fixtures. They do not establish production security or
LLM-level resistance to information leakage. Public API integration,
deployment hardening and natural-language secure generation remain
pending.

Detailed results: [Security verification](evaluation/security_verification.json).

## Development generation results

The development generation stage produced 235 responses
across ten question categories using GPT-OSS-120B.

| Measurement | Result |
|---|---:|
| Completed responses | 235 |
| Structural validation | 95.32% (224/235) |
| Answered | 194 |
| Partial | 13 |
| Insufficient evidence | 17 |
| Validation failures | 11 |
| Generation latency p50 | 2.96 s |
| Generation latency p95 | 6.59 s |
| Mean input tokens | 4,997.84 |
| Mean completion tokens | 519.16 |

One additional request was blocked by the provider.
The remaining 114 development questions were intentionally
not generated.

Structural validation measured output format and citation
reference validity, not semantic correctness. The development
sample was category-imbalanced and included eight reused
prompt-development cases and 21 exploratory special-category
responses. No held-out questions were used.
