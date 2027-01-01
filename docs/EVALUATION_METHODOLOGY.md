# Evaluation Methodology

[Back to project overview](../README.md)

This document describes the benchmark construction, controlled
retrieval experiments, generation evaluation, security checks
and application runtime verification.

## Navigation

- [Corpus and benchmark design](#corpus-and-benchmark-design)
- [Retrieval experiments](#retrieval-experiments)
- [Grounded generation](#grounded-generation)
- [Security verification](#security-verification)
- [Runtime and deployment](#runtime-and-deployment)
- [Final evaluation protocol](#final-evaluation-protocol)
- [Reproducibility](#reproducibility)

## Corpus and benchmark design

### Dataset

Onyx EnterpriseRAG-Bench was used as the enterprise knowledge
retrieval benchmark.

- Dataset: [EnterpriseRAG-Bench](https://huggingface.co/datasets/onyx-dot-app/EnterpriseRAG-Bench)
- Benchmark questions: 500 across ten question categories.
- Questions with explicit evidence IDs: 470.
- Unique gold document IDs: 722.

### Corpus Selection

An evidence-aware subset of 20,000 documents was constructed
using random seed 42.

| Selection category | Documents |
|---|---:|
| Gold-supporting documents | 722 |
| Related-title documents | 4,819 |
| Representative random documents | 14,459 |
| Total | 20,000 |

All identified gold documents were retained. Related documents
were sampled using normalized title and source matches.
Remaining documents were sampled proportionally across source
types from the remaining candidate pool.

Duplicate document IDs were excluded. Original document content
and naturally similar documents were preserved.

### Corpus Characteristics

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

| Metric | Result |
|---|---:|
| Unique document IDs | 20,000 |
| Gold document coverage | 722/722 |
| Explicit-evidence question coverage | 470/470 |
| Empty documents | 0 |
| Minimum content length | 126 characters |
| Median content length | 3,951 characters |
| Mean content length | 4,560 characters (rounded) |
| Maximum content length | 39,312 characters |

### Question Split

A question-type-stratified split was constructed using seed 42.

| Metric | Development | Held-out |
|---|---:|---:|
| Total questions | 350 | 150 |
| Explicit-evidence questions | 329 | 141 |
| Fully covered evidence questions | 329 | 141 |
| Questions without evidence IDs | 21 | 9 |
| Unique supporting documents | 504 | 229 |

No question IDs overlapped between the splits. Eleven supporting
documents were shared across the two splits.

| Question category | Development | Held-out |
|---|---:|---:|
| Basic | 122 | 53 |
| Semantic | 88 | 37 |
| Intra-document reasoning | 28 | 12 |
| Project related | 28 | 12 |
| Constrained | 21 | 9 |
| Completeness | 14 | 6 |
| Conflicting information | 14 | 6 |
| Information not found | 14 | 6 |
| Miscellaneous | 14 | 6 |
| High level | 7 | 3 |

### Limitations

The selected corpus was an evidence-aware subset rather than
a random sample of the complete benchmark. Gold evidence IDs
from both question splits were used during corpus construction.

Related-title matches represented potential hard negatives,
not independently verified semantic hard negatives.

The selected source distribution differed from the original
corpus due to evidence retention and related-title sampling.

The evaluation split was question-disjoint rather than
document-disjoint.

Explicit-evidence coverage did not establish answerability
for high-level questions or validate abstention expectations
within the reduced corpus.

## Retrieval experiments

The primary retrieval selection metric was document-level Recall@5.
Experiment comparisons use the same eligible development questions
unless explicitly stated otherwise.

### Dense retrieval baseline

#### Experimental configuration

Fixed-token chunk sizes of 384 and 510 were evaluated with a shared overlap of 64 tokens.
Both configurations used the same 20,000-document corpus and BAAI/bge-base-en-v1.5 embedding model.

| Parameter | Configuration |
| --- | --- |
| Embedding dimensions | 768 |
| Embedding normalization | L2 |
| Model inference precision | Float16 |
| Stored vector datatype | Float32 |
| Embedding batch size | 64 |
| Similarity | Cosine |
| Vector database | Qdrant Cloud |
| Index | HNSW, server-default graph parameters |
| Vectors, payload and HNSW | On disk |
| Quantization | Disabled |
| Candidate pool | 100 chunks |
| Evaluation split | Development |
| Eligible questions | 329 |
| Primary metric | Recall@5 |

Document titles were prepended once before tokenization. Original text slices were retained using tokenizer offsets.
The 510-token configuration reserved two positions for model special tokens. Individual boundaries were shortened when retokenization would have exceeded 512 input tokens.
Boundary adjustments were required for 581 chunks.

Query embeddings used the BGE retrieval instruction `Represent this sentence for searching relevant passages: `.
Document embeddings did not use this instruction.

#### Retrieval evaluation

The same 329 development questions with explicit evidence document IDs were evaluated in both configurations.
The remaining 21 development questions were excluded from document-level retrieval metrics.
No held-out questions were used.

Up to 100 ranked chunks were retrieved per query. Document IDs were deduplicated in first-occurrence order without fetching additional chunks.
Binary relevance was determined by the expected document IDs.
Metrics were calculated per question and macro-averaged.

- Recall@K measured the fraction of expected documents retrieved within the first K unique documents.
- Precision@K used K as its denominator.
- nDCG@K used binary relevance and ideal ranking normalization.
- MRR@K used the reciprocal rank of the first relevant document, or zero when none was retrieved.
- Hit Rate@5 measured whether at least one expected document was retrieved.
- Complete Evidence Coverage@5 measured whether all expected documents were retrieved.
- Recall@100 measured candidate evidence coverage before any reranking.

Retrieval latency included query embedding, remote vector search and document-ID deduplication. One warm-up query was excluded from latency statistics.

#### Development retrieval results

| Metric | 384 tokens | 510 tokens |
| --- | ---: | ---: |
| Recall@5 | 0.6573 | 0.6472 |
| Recall@10 | 0.7155 | 0.7135 |
| Recall@20 | 0.7591 | 0.7444 |
| Recall@100 | 0.8224 | 0.8093 |
| Precision@5 | 0.1897 | 0.1866 |
| Precision@10 | 0.1064 | 0.1061 |
| nDCG@5 | 0.6173 | 0.6033 |
| nDCG@10 | 0.6336 | 0.6227 |
| MRR@5 | 0.6305 | 0.6162 |
| MRR@10 | 0.6365 | 0.6229 |
| Hit Rate@5 | 0.7082 | 0.6991 |
| Complete Evidence Coverage@5 | 0.6018 | 0.5957 |

#### Category-wise Recall@5

| Question type | Questions | 384 tokens | 510 tokens |
| --- | ---: | ---: | ---: |
| basic | 122 | 0.7705 | 0.7541 |
| completeness | 14 | 0.3596 | 0.3953 |
| conflicting_info | 14 | 0.8571 | 0.7857 |
| constrained | 21 | 0.9286 | 0.9048 |
| intra_document_reasoning | 28 | 0.7500 | 0.7857 |
| miscellaneous | 14 | 0.7857 | 0.7857 |
| project_related | 28 | 0.6690 | 0.6571 |
| semantic | 88 | 0.3977 | 0.3864 |

#### Resource and latency comparison

| Metric | 384 tokens | 510 tokens |
| --- | ---: | ---: |
| Total chunks | 85160 | 63867 |
| Raw vector storage (MiB) | 249.49 | 187.11 |
| Embedding time (s) | 456.97 | 449.01 |
| Retrieval p50 (ms) | 196.99 | 199.19 |
| Retrieval p95 (ms) | 263.90 | 259.87 |
| Mean unique candidate documents | 79.39 | 82.75 |

#### Configuration selection

The 384-token configuration with 64-token overlap was selected as the fixed-size dense baseline.
It achieved higher Recall@5 and outperformed the 510-token configuration across all twelve aggregate retrieval metrics.
The larger configuration reduced raw vector storage by approximately 25%, but retrieval quality was prioritized.

Semantic and completeness questions had the lowest Recall@5 in the selected baseline.
The difference between Recall@5 and Recall@100 indicated potential ranking improvement, while missing candidate evidence indicated a separate retrieval coverage limitation.

#### Limitations

- Observed differences were modest; statistical significance was not established.
- Latency measurements were collected in separate shared-cloud runs.
- Raw vector storage excluded payloads, HNSW indexes and database overhead.
- Document-level retrieval did not establish that individual retrieved chunks contained sufficient evidence.
- Non-gold retrieved documents were not necessarily irrelevant.
- The evidence-aware corpus subset was not representative of unrestricted full-corpus retrieval.
- The selected configuration was a fixed-size baseline, not the final production chunking strategy.

The experimental notebook was retained at `notebooks/dense_retrieval_baseline.ipynb`.

### Chunking strategy comparison

Fixed-token, generic recursive and source-aware chunking were evaluated on the same 20,000-document corpus and 329 development questions with explicit evidence IDs.

The embedding model, query prefix, cosine similarity, candidate pool of 100 chunks and document-level ranking metrics were held constant.

Recursive chunking used token-aware recursive separators. Source-aware chunking used speaker turns, email boundaries, timestamps and document sections, with recursive fallback for oversized structural units.

Gmail normalization decoded 3,314 of 3,522 serialized email documents. The remaining 208 used fallback handling. The source-aware experiment therefore combined structural segmentation and text normalization.

The target size was 384 tokens with a target overlap of 64 tokens. Effective overlap varied at structural boundaries.

#### Development retrieval results

| Metric | Fixed 384 | Fixed 510 | Recursive 384 | Source-aware 384 |
|---|---:|---:|---:|---:|
| Recall@5 | 0.657349 | 0.647217 | 0.617211 | 0.680846 |
| Recall@10 | 0.715467 | 0.713542 | 0.680897 | 0.722859 |
| Recall@20 | 0.759134 | 0.744393 | 0.734033 | 0.769862 |
| Recall@100 | 0.822407 | 0.809312 | 0.810460 | 0.862228 |
| Precision@5 | 0.189666 | 0.186626 | 0.179939 | 0.195137 |
| Precision@10 | 0.106383 | 0.106079 | 0.103040 | 0.106687 |
| nDCG@5 | 0.617347 | 0.603258 | 0.580927 | 0.626907 |
| nDCG@10 | 0.633582 | 0.622663 | 0.600197 | 0.637750 |
| MRR@5 | 0.630496 | 0.616160 | 0.597112 | 0.635866 |
| MRR@10 | 0.636487 | 0.622934 | 0.603556 | 0.639795 |
| Hit Rate@5 | 0.708207 | 0.699088 | 0.671733 | 0.729483 |
| Complete Evidence Coverage@5 | 0.601824 | 0.595745 | 0.559271 | 0.632219 |

#### Resource comparison

| Metric | Fixed 384 | Recursive 384 | Source-aware 384 |
|---|---:|---:|---:|
| Chunks | 85,160 | 100,168 | 95,300 |
| Average chunk tokens | 346.45 | 269.71 | 286.99 |
| Chunking time (s) | 67.99 | 422.92 | 535.39 |
| Embedding time (s) | 456.97 | 484.91 | 508.59 |
| Raw vector storage (MiB) | 249.49 | 293.46 | 279.20 |
| Retrieval p50 (ms) | 196.98 | 199.03 | 200.64 |
| Retrieval p95 (ms) | 263.90 | 289.69 | 253.32 |

#### Strategy selection

Source-aware chunking was selected after improving Recall@5 from 65.73% to 68.08% (+2.35 percentage points). All twelve aggregate retrieval metrics improved.

Generic recursive chunking was rejected because all twelve aggregate retrieval metrics declined relative to the fixed baseline.

The fixed 384-token configuration was retained as the original baseline. The source-aware collection was selected for subsequent retrieval optimization.

The additional offline processing and vector storage were accepted in exchange for improved development retrieval quality.

#### Limitations

Semantic and conflicting-information retrieval declined despite the aggregate improvement. Structural segmentation and Gmail normalization effects were not isolated. Latency measurements were collected in separate runs. Document coverage checks did not establish character-level preservation. Held-out questions were not evaluated.

### Hybrid retrieval and final retrieval selection

The source-aware chunking strategy initially selected during
dense retrieval evaluation was superseded by fixed 384-token
chunking after sparse and hybrid retrieval comparisons.

BM25 sparse vectors were generated using Qdrant/bm25 through
FastEmbed. Separate dense and sparse collections retained
matching chunk identifiers. Native IDF weighting was enabled.

Dense and sparse branches each returned up to 100 chunks.
Reciprocal rank fusion used k=60 and retained at most 100
unique candidate chunks. Document-level metrics were calculated
after deduplicating ranked document identifiers.

#### Retrieval development results

All results used the same 329 development questions with
explicit evidence identifiers.

| Configuration | Recall@5 | Recall@100 |
|---|---:|---:|
| Fixed dense baseline | 65.7349% | 82.2407% |
| Source-aware dense | 68.0846% | 86.2228% |
| Fixed BM25 | 87.0114% | 97.0109% |
| Fixed equal-weight hybrid | 79.1881% | 97.1781% |
| Source-aware weighted hybrid | 84.4651% | 96.5972% |
| Recursive weighted hybrid | 84.1311% | 96.5398% |
| Fixed weighted hybrid | 87.3930% | 97.0109% |
| Full reranking of weighted hybrid | 81.9891% | 97.0109% |
| Conservative reranking | 87.2410% | 97.0109% |
| Conditional query rewriting | 88.0009% | 97.2541% |

Weighted fusion used 90% BM25 and 10% dense ranking weight.
A 95:5 alternative was also evaluated on source-aware chunks.

The selected fixed-token configuration contained 85,160 chunks.
The 90:10 weighting strongly favored lexical retrieval;
with full sparse candidate pools, dense contributions primarily
reordered sparse candidates rather than introducing dense-only
candidates.

Automatic metadata filtering produced no activations under
the evaluated rule and was not adopted. Explicit source
filtering remained an application capability requiring
production verification.

Full MiniLM cross-encoder reranking reduced Recall@5.
Conservative fusion of original and reranked rankings also
slightly reduced the primary metric. Reranking was therefore
not enabled by default.

#### Conditional query rewriting

Rewriting activated when the dense and sparse top-ten unique
document rankings had no overlap. The rule activated for
44 of 329 questions without consulting evidence labels.

Qubrid GPT-OSS-120B generated rewritten search queries.
Original and rewritten candidate rankings were combined
using equal-weight reciprocal rank fusion.

Recall@5 increased from 87.3930% to 88.0009%.
Three questions improved, one degraded, and 325 were unchanged.
The activated subset improved from 64.0152% to 68.5606%.

The completed evaluation recorded 8,859 input tokens and
2,280 completion tokens, including reported reasoning tokens.
Activated additional latency was approximately 1.393 seconds
at p50 and 1.741 seconds at p95.

Provider rate limits required checkpoint recovery and paced
requests. Resumed wall-clock duration was not interpreted as
production latency. Historical failed-call token usage was
not established.

Rewriting was retained as a configurable quality enhancement.
Its production default remained dependent on hosted performance
and provider availability.

#### Retrieval failures and context selection

Complete top-five evidence was retrieved for 275 questions.
The remaining questions included 21 ranking failures,
19 partial-evidence cases and 14 candidate retrieval failures.

Multi-document Recall@5 reached 82.3431%, while complete
top-five evidence coverage reached 60%.

Context selection used ranked chunks, whitespace-normalized
exact content deduplication, a maximum of 12 chunks and an
estimated 4,096-token budget. Token counts were based on
the BGE tokenizer with a 16-token allowance per chunk.

| Context configuration | Document recall | Document precision | Complete evidence |
|---|---:|---:|---:|
| Dense ranked | 71.1245% | 13.4949% | 65.9574% |
| Hybrid ranked | 89.6659% | 19.2597% | 86.6261% |
| Rewrite ranked | 89.9319% | 19.2672% | 86.9301% |
| Rewrite diverse | 90.0078% | 17.5734% | 87.2340% |

Rank-ordered context selection was retained because diversity
provided marginal document recall gains while reducing
document precision.

Multi-document complete context evidence increased from
43.0769% for dense retrieval to 72.3077% for rewrite-ranked
retrieval.

These document-level context metrics were evidence-coverage
proxies, not answer-level RAGAS context metrics. Non-gold
documents were potential distractors rather than confirmed
irrelevant or hard-negative documents.

#### Evaluation limitations

The results represented development-set experiments, not
held-out or production performance. The corpus subset included
benchmark evidence, and the question split was not document
disjoint.

Production ACL enforcement, live end-to-end latency and
answer reliability were not established by these experiments.

Aggregate results were preserved in
`evaluation/retrieval_development.json`, with the selected
configuration in `configs/retrieval.json`.

### Consolidated retrieval scorecard

| Metric | Dense baseline | Weighted hybrid | Conditional rewrite |
|---|---:|---:|---:|
| Recall@5 | 65.7349% | 87.3930% | 88.0009% |
| Recall@10 | 71.5467% | 89.7486% | 90.0146% |
| Recall@20 | 75.9134% | 93.1360% | 92.9536% |
| Recall@100 | 82.2407% | 97.0109% | 97.2541% |
| Precision@5 | 18.9666% | 25.1064% | 25.2280% |
| Precision@10 | 10.6383% | 13.3435% | 13.3435% |
| nDCG@5 | 0.617347 | 0.825108 | 0.827446 |
| nDCG@10 | 0.633582 | 0.829020 | 0.830041 |
| MRR@5 | 0.630496 | 0.821175 | 0.822188 |
| MRR@10 | 0.636487 | 0.823636 | 0.824046 |
| Hit rate@5 | 70.8207% | 90.2736% | 90.8815% |
| Complete evidence coverage@5 | 60.1824% | 82.9787% | 83.5866% |

See the [machine-readable scorecard](../evaluation/retrieval_development.json).

## Grounded generation

### Grounded answer generation smoke test

Eight development questions were selected using the first
sorted question identifier from each of eight question
categories. Prepared rewrite-ranked contexts were used.

GPT-OSS-120B was accessed through Qubrid with temperature
zero, low reasoning effort and a maximum completion budget
of 2,048 tokens.

The generation prompt required evidence-grounded answers,
source references, explicit conflict handling and
acknowledgment of insufficient evidence.

Responses were parsed as structured JSON. Citation references
were checked against the supplied evidence identifiers.
Answered and partial responses required citations.

| Metric | Result |
|---|---:|
| Completed API requests | 8 |
| Answered | 5 |
| Insufficient evidence | 2 |
| Validation failed | 1 |
| Response validation pass rate | 87.50% |
| Generation p50 (ms) | 1308.38 |
| Generation p95 (ms) | 2173.83 |
| Reported input tokens | 39691 |
| Reported completion tokens | 1386 |

One response failed validation because citations were absent.
The invalid answer was withheld.

One insufficient-evidence response contained a partial
answer, indicating a limitation in response-status
classification.

Generation latency excluded retrieval and inter-request
pacing. The small smoke test did not establish representative
latency, faithfulness, answer correctness, citation support
or abstention accuracy.

No held-out questions were used during this experiment.

Aggregate results were preserved in
`evaluation/generation_smoke.json`.

### Consolidated development generation

Generation used GPT-OSS-120B with medium reasoning effort,
temperature zero and a maximum completion budget of 2,048
tokens. Context selection used a 4,096-token estimated budget
and a maximum of 12 chunks.

The development evaluation retained 235 completed responses:
214 explicit-evidence questions and 21 special-category
questions. Sequential sampling was supplemented with targeted
category sampling. Eight responses originated from prompt
development and were separately identified.

Citation normalization standardized supported reference
formats without inventing citation identifiers or attaching
citations to unsupported claims. Invalid responses were
retained as failures.

Generation latency excluded retrieval and request pacing.
Structural validation did not establish factual correctness,
faithfulness or citation support.

The special-category retrieval experiment used reversed
fusion weights relative to the selected configuration.
Its results were retained as exploratory observations rather
than a controlled measurement of the selected pipeline.

Semantic evaluation remained pending. The held-out split
was not used during this development stage.

### Final development generation summary

| Measurement | Result |
|---|---:|
| Completed responses | 235 |
| Structurally valid | 224 |
| Structural validation rate | 95.32% |
| Answered | 194 |
| Partial | 13 |
| Insufficient evidence | 17 |
| Validation failures | 11 |
| Provider-blocked questions | 1 |
| Intentionally ungenerated development questions | 114 |
| Generation p50 | 2.96 s |
| Generation p95 | 6.59 s |

The 235 responses are not a representative complete development-set
sample. Eight prompt-development cases and 21 exploratory
special-category cases require separate identification.

Semantic correctness, faithfulness, citation support and
abstention accuracy remain independent evaluation objectives.

[Development generation scorecard](../evaluation/generation_development.json)

## Security verification

### Security verification methodology

Document permissions were assigned deterministically from document
identifiers using SHA-256. The resulting distribution contained
14,053 shared, 3,994 analyst-level and 1,953 restricted documents.

The selected dense and sparse collections each contained 85,160
chunks covering the same 20,000 unique document identifiers.

Eighteen filtered scroll probes covered three roles, two collections
and three document access levels. Twelve authorized probes returned
matching records, while six unauthorized probes returned no records.

Actual vector retrieval was evaluated using stored dense and sparse
vectors from a restricted document. Each role executed hybrid
retrieval with mandatory document allowlists and authorized chunk
fetching. No unauthorized candidates or hydrated chunks were returned
in the tested cases.

Integrated verification used temporary authenticated accounts and
the same restricted-document probe. Selected context, serialized
prompt evidence and validated citation metadata were checked against
the authenticated role's allowed documents.

Controlled response fixtures verified citation reference handling
without additional LLM requests. Invalid sessions, unauthorized
direct chunk fetching, cross-user prepared context, unknown citation
references and revoked sessions were rejected.

Regression tests exercised permission resolution, authentication,
authorization failures and ACL propagation through the conditional
rewrite path using mocked retrieval.

Stored-vector probes were security checks rather than natural-language
relevance benchmarks. Citation fixtures established reference
authorization, not semantic citation correctness. Permission
assignments were simulated, and the measured results apply only to
the tested scenarios.

### Application and deployment safeguards

The authenticated application integrates authorization with query
encoding, both retrieval branches, evidence hydration, prompt
construction and citation validation.

Public-demo mode restricts authentication and inference to viewer
accounts. Login and inference limits are persisted locally using
SQLite. Nineteen public API security integration checks passed,
including request validation, privileged-role rejection, session
revocation and quota persistence after restart.

These checks used controlled inference fixtures. Hosted persistence
and production adversarial resistance remain separate concerns.

[Security scorecard](../evaluation/security_verification.json)

[Deployment safeguards scorecard](../evaluation/deployment_security_verification.json)

## Runtime and deployment

### Lightweight embedding compatibility

FastEmbed with ONNX Runtime replaced the heavyweight local
embedding runtime. Ten sampled document embeddings achieved mean
cosine similarity of 0.999994 and minimum similarity of 0.999992
relative to stored embeddings.

This compatibility screen does not establish identical retrieval
quality over the complete benchmark.

### Authorized retrieval optimization

| Local probe | Before | After | Observed reduction |
|---|---:|---:|---:|
| Admin | 16.17 s | 4.96 s | 69.33% |
| Viewer | 4.76 s | 2.83 s | 40.69% |

Ranking, payload, context and rewrite-decision equivalence were
verified for the tested probes. These observations are not
representative percentile latency benchmarks.

The rewrite workflow was reduced from three hybrid searches to
two by reusing the original authorized retrieval result.

### Cloud feasibility

CPU embedding initialization and inference were verified using
a dedicated Streamlit Cloud feasibility application.

The complete hosted backend, persistent authentication and quota
storage remain to be verified.

- [Embedding runtime results](../evaluation/embedding_runtime.json)
- [Pipeline verification](../evaluation/pipeline_verification.json)
- [Application verification](../evaluation/application_verification.json)

## Final evaluation protocol

The following protocol is planned for evaluation after model,
retrieval and prompt configurations are frozen.

- Evaluate the 150 previously unused held-out question IDs.
- Calculate document-retrieval metrics on the 141 questions
  possessing explicit evidence identifiers.
- Evaluate answer correctness, faithfulness and citation support
  using a documented independent judging procedure.
- Assess the six information-not-found questions separately
  for appropriate abstention.
- Assess the three high-level questions for grounded synthesis.
- Retain generation validation failures and provider blocks in
  the operational scorecard.
- Report conditional semantic scores with their eligible
  denominators, alongside end-to-end success and coverage.
- Use paired question sets when comparing answer quality.
- Document corpus answerability and evidence-selection
  limitations without retrospectively excluding difficult cases.

Held-out question identities must not influence subsequent
configuration tuning. No held-out result is claimed at this stage.

## Reproducibility

Corpus preparation was performed using the notebook at
`notebooks/corpus_preparation.ipynb`.

The preparation process produced:

- `corpus_20k.parquet`
- `questions_dev.jsonl`
- `questions_heldout.jsonl`
- `selection_manifest.json`

The selection manifest recorded selected document IDs,
question split membership, source distributions and
evidence coverage statistics.

### Experiment artifacts

- [Corpus preparation notebook](../notebooks/corpus_preparation.ipynb)
- [Dense retrieval notebook](../notebooks/dense_retrieval_baseline.ipynb)
- [Chunking comparison notebook](../notebooks/chunking_comparison.ipynb)
- [Selected retrieval configuration](../configs/retrieval.json)
- [Selected generation configuration](../configs/generation.json)

Large datasets, embedding arrays, raw generated answers,
credentials and authentication databases are not committed.
Complete replay requires access to the benchmark data,
private artifacts and configured external services.

[Back to project overview](../README.md)
