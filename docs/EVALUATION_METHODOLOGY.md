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
