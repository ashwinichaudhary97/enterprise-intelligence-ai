# Engineering Failure Log

[Back to project overview](../README.md)

This document records material engineering regressions,
their resolutions and the evidence supporting each decision.

## Navigation

- [Retrieval engineering](#retrieval-engineering)
- [Generation reliability](#generation-reliability)
- [Runtime and infrastructure](#runtime-and-infrastructure)

## Retrieval engineering

### Dense-only chunking selection

**Observed failure:** The source-aware strategy selected
during dense retrieval evaluation did not retain its
advantage under sparse and hybrid retrieval.

**Resolution:** Fixed, recursive and source-aware chunking
were compared using the same development questions and
weighted hybrid configuration.

**Verified outcome:** Fixed chunking achieved 87.3930%
Recall@5 compared with 84.4651% for source-aware chunking,
while requiring fewer indexed chunks.

### Cross-encoder reranking regression

**Observed failure:** Full MiniLM reranking reduced
weighted hybrid Recall@5 from 87.3930% to 81.9891%.

**Resolution:** Conservative rank fusion was evaluated,
but also slightly reduced the primary metric.

**Verified outcome:** The original weighted hybrid ranking
was retained without default reranking. The precise cause
of the reranking regression was not isolated.

### Automatic metadata filtering

**Observation:** The conservative automatic source-constraint
rule activated for none of the 329 development questions.

**Decision:** Automatic relevance-based filtering was not
enabled. Explicit source filters and mandatory document
authorization were retained as separate mechanisms.

## Generation reliability

### LLM provider access and rate limits

**Observed failure:** Gemini generation requests returned
HTTP 404 despite successful model metadata access.
The underlying cause was not established.

Qubrid subsequently returned HTTP 429 after nine successful
rewrite requests.

**Resolution:** Generation switched to GPT-OSS-120B through
Qubrid. Completed requests were recovered from checkpoints,
and remaining requests were paced at 15-second intervals.

**Verified outcome:** All 44 planned rewrites completed,
and all 329 development questions were evaluated without
repeating successful rewrite requests.

Recall@5 reached 88.0009%. Production quota and concurrent
request capacity were not established.

### Missing citations in generated response

**Observed failure:** One of eight grounded generation
responses failed validation because required citations
were absent.

**Observed impact:** The response could not be returned
as a validated answer.

**Containment:** The citation validator rejected the
response and withheld the generated answer.

**Current status:** The failure was contained, but its
underlying generation cause and recovery behavior
remained unverified.

**Subsequent resolution:** Deterministic citation normalization
recovered 13 responses in the explicit-evidence development
sample. The consolidated 235-response sample retained
11 structural validation failures.

Normalization does not fabricate missing evidence references
or establish semantic citation support.

### Special-category retrieval configuration mismatch

The special-category generation experiment used dense and
sparse fusion weights of 0.9 and 0.1 respectively, reversing
the selected sparse-dominant configuration.

The discrepancy affected 21 development responses.
Its impact on semantic answer quality was not measured.

The responses were retained with an explicit methodological
limitation. They were excluded from claims of controlled
evaluation of the selected retrieval configuration.

## Runtime and infrastructure

### Notebook artifact availability

**Observed failure:** Previously generated corpus artifacts
could not be reliably located through notebook-output
dependencies.

**Resolution:** Reusable artifacts were downloaded and
uploaded as a private Kaggle dataset, then attached directly
to subsequent notebooks.

**Verified outcome:** All 20,000 documents and development
evidence identifiers were loaded successfully.

### Heavyweight embedding runtime initialization

Sentence Transformers initialization exceeded the
90-second local import verification timeout.

FastEmbed with ONNX Runtime was selected as a lighter
application inference implementation. The selected
BGE-base-en-v1.5 model family and existing Qdrant index
were retained.

A ten-chunk compatibility screen produced mean cosine
similarity of 0.999994 and minimum similarity of
0.999992 against stored document embeddings.

The observed warm query encoding latency was 87.16 ms.
These measurements were limited compatibility observations,
not evidence of equivalent retrieval rankings.

PyTorch and Sentence Transformers were removed from the
application runtime dependencies. The original benchmark
implementation remained unchanged.

### Redundant authorized payload retrieval

**Observation:** Authorized candidate hydration introduced
substantial retrieval overhead in local application probes.

**Resolution:** Payload retrieval was optimized while retaining
document authorization checks.

**Verification:** Rankings, selected context and retrieved
payloads remained identical in the tested role-specific probes.

### Redundant rewrite retrieval

**Observation:** The original rewrite workflow repeated the
initial hybrid search.

**Resolution:** The original authorized result was reused,
reducing hybrid searches from three to two.

**Verification:** Context, evidence and prompt equivalence
were established for the tested workflow. Cross-user reuse
was rejected.

### Cloud runtime initialization

**Observation:** The initial feasibility entrypoint introduced
unnecessary application initialization complexity.

**Resolution:** A temporary cloud verification page was
simplified to exercise embedding initialization directly.

**Current status:** Cloud embedding feasibility was verified.
Full hosted application readiness remains a separate milestone.

[Back to project overview](../README.md)
