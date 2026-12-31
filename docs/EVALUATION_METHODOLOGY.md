# Evaluation Methodology

## Dataset

Onyx EnterpriseRAG-Bench was used as the enterprise knowledge
retrieval benchmark.

- Dataset: https://huggingface.co/datasets/onyx-dot-app/EnterpriseRAG-Bench
- Original corpus: 511,962 documents across nine enterprise sources.
- Benchmark questions: 500 across ten question categories.
- Questions with explicit evidence IDs: 470.
- Unique gold document IDs: 722.

## Corpus Selection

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

## Corpus Characteristics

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

## Question Split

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

## Limitations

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

## Dense retrieval baseline

### Experimental configuration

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

### Retrieval evaluation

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

### Development retrieval results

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

### Category-wise Recall@5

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

### Resource and latency comparison

| Metric | 384 tokens | 510 tokens |
| --- | ---: | ---: |
| Total chunks | 85160 | 63867 |
| Raw vector storage (MiB) | 249.49 | 187.11 |
| Embedding time (s) | 456.97 | 449.01 |
| Retrieval p50 (ms) | 196.99 | 199.19 |
| Retrieval p95 (ms) | 263.90 | 259.87 |
| Mean unique candidate documents | 79.39 | 82.75 |

### Configuration selection

The 384-token configuration with 64-token overlap was selected as the fixed-size dense baseline.
It achieved higher Recall@5 and outperformed the 510-token configuration across all twelve aggregate retrieval metrics.
The larger configuration reduced raw vector storage by approximately 25%, but retrieval quality was prioritized.

Semantic and completeness questions had the lowest Recall@5 in the selected baseline.
The difference between Recall@5 and Recall@100 indicated potential ranking improvement, while missing candidate evidence indicated a separate retrieval coverage limitation.

### Limitations

- Observed differences were modest; statistical significance was not established.
- Latency measurements were collected in separate shared-cloud runs.
- Raw vector storage excluded payloads, HNSW indexes and database overhead.
- Document-level retrieval did not establish that individual retrieved chunks contained sufficient evidence.
- Non-gold retrieved documents were not necessarily irrelevant.
- The evidence-aware corpus subset was not representative of unrestricted full-corpus retrieval.
- The selected configuration was a fixed-size baseline, not the final production chunking strategy.

The experimental notebook was retained at `notebooks/dense_retrieval_baseline.ipynb`.

## Chunking strategy comparison

Fixed-token, generic recursive and source-aware chunking were evaluated on the same 20,000-document corpus and 329 development questions with explicit evidence IDs.

The embedding model, query prefix, cosine similarity, candidate pool of 100 chunks and document-level ranking metrics were held constant.

Recursive chunking used token-aware recursive separators. Source-aware chunking used speaker turns, email boundaries, timestamps and document sections, with recursive fallback for oversized structural units.

Gmail normalization decoded 3,314 of 3,522 serialized email documents. The remaining 208 used fallback handling. The source-aware experiment therefore combined structural segmentation and text normalization.

The target size was 384 tokens with a target overlap of 64 tokens. Effective overlap varied at structural boundaries.

### Development retrieval results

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

### Resource comparison

| Metric | Fixed 384 | Recursive 384 | Source-aware 384 |
|---|---:|---:|---:|
| Chunks | 85,160 | 100,168 | 95,300 |
| Average chunk tokens | 346.45 | 269.71 | 286.99 |
| Chunking time (s) | 67.99 | 422.92 | 535.39 |
| Embedding time (s) | 456.97 | 484.91 | 508.59 |
| Raw vector storage (MiB) | 249.49 | 293.46 | 279.20 |
| Retrieval p50 (ms) | 196.98 | 199.03 | 200.64 |
| Retrieval p95 (ms) | 263.90 | 289.69 | 253.32 |

### Strategy selection

Source-aware chunking was selected after improving Recall@5 from 65.73% to 68.08% (+2.35 percentage points). All twelve aggregate retrieval metrics improved.

Generic recursive chunking was rejected because all twelve aggregate retrieval metrics declined relative to the fixed baseline.

The fixed 384-token configuration was retained as the original baseline. The source-aware collection was selected for subsequent retrieval optimization.

The additional offline processing and vector storage were accepted in exchange for improved development retrieval quality.

### Limitations

Semantic and conflicting-information retrieval declined despite the aggregate improvement. Structural segmentation and Gmail normalization effects were not isolated. Latency measurements were collected in separate runs. Document coverage checks did not establish character-level preservation. Held-out questions were not evaluated.
