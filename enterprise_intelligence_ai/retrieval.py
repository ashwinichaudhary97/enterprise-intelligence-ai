"""Ranking and context-selection utilities."""

import hashlib
import re
from collections.abc import Mapping, Sequence


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[str]],
    weights: Sequence[float],
    *,
    rrf_k: int = 60,
    limit: int = 100,
) -> list[str]:
    """Fuse ranked chunk IDs using weighted reciprocal ranks."""
    if len(rankings) != len(weights) or not rankings:
        raise ValueError("Each ranking requires a weight.")

    if rrf_k <= 0 or limit <= 0:
        raise ValueError("Ranking parameters must be positive.")

    if any(weight < 0 for weight in weights):
        raise ValueError("Weights must be nonnegative.")

    if sum(weights) <= 0:
        raise ValueError("At least one weight must be positive.")

    scores: dict[str, float] = {}

    for ranking, weight in zip(rankings, weights):
        if weight == 0:
            continue

        unique_ids = list(dict.fromkeys(ranking))

        for rank, chunk_id in enumerate(unique_ids, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + weight / (rrf_k + rank)

    return sorted(
        scores,
        key=lambda chunk_id: (-scores[chunk_id], chunk_id),
    )[:limit]


def weighted_hybrid(
    dense_ids: Sequence[str],
    sparse_ids: Sequence[str],
) -> list[str]:
    """Apply the selected BM25-dominant fusion configuration."""
    return reciprocal_rank_fusion(
        [dense_ids, sparse_ids],
        [0.10, 0.90],
    )


def ranked_document_ids(
    chunk_ids: Sequence[str],
    chunk_to_doc: Mapping[str, str],
) -> list[str]:
    """Deduplicate documents while preserving first occurrence."""
    return list(dict.fromkeys(chunk_to_doc[chunk_id] for chunk_id in chunk_ids))


def should_rewrite(
    dense_ids: Sequence[str],
    sparse_ids: Sequence[str],
    chunk_to_doc: Mapping[str, str],
) -> bool:
    """Activate rewriting when top-ten document rankings disagree."""
    if not dense_ids or not sparse_ids:
        return False

    dense_docs = ranked_document_ids(dense_ids, chunk_to_doc)[:10]

    sparse_docs = ranked_document_ids(sparse_ids, chunk_to_doc)[:10]

    return not bool(set(dense_docs).intersection(sparse_docs))


def merge_rewritten_ranking(
    original_ids: Sequence[str],
    rewritten_ids: Sequence[str],
) -> list[str]:
    """Combine original and rewritten candidate rankings."""
    if not rewritten_ids:
        return list(original_ids)[:100]

    return reciprocal_rank_fusion(
        [original_ids, rewritten_ids],
        [0.5, 0.5],
    )


def content_fingerprint(text: str) -> str:
    """Identify duplicate content after whitespace normalization."""
    normalized = re.sub(r"\s+", " ", text).strip()

    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def select_context(
    ranked_chunk_ids: Sequence[str],
    chunk_lookup: Mapping[str, dict],
    *,
    token_budget: int = 4096,
    max_chunks: int = 12,
) -> dict:
    """Select authorized candidate chunks within an estimated budget.

    Authorization must be enforced upstream before retrieval.
    This function does not implement access control.
    """
    if token_budget <= 0 or max_chunks <= 0:
        raise ValueError("Context limits must be positive.")

    selected = []
    selected_docs = []
    seen_content = set()
    used_tokens = 0

    for chunk_id in dict.fromkeys(ranked_chunk_ids):
        chunk = chunk_lookup[chunk_id]

        fingerprint = content_fingerprint(chunk["text"])

        if fingerprint in seen_content:
            continue

        tokens = int(chunk["token_count"]) + 16

        if tokens <= 16:
            raise ValueError("Invalid chunk token count.")

        if used_tokens + tokens > token_budget:
            continue

        selected.append(chunk_id)
        selected_docs.append(chunk["doc_id"])
        seen_content.add(fingerprint)
        used_tokens += tokens

        if len(selected) >= max_chunks:
            break

    documents = list(dict.fromkeys(selected_docs))

    return {
        "selected_chunk_ids": selected,
        "selected_doc_ids": documents,
        "context_token_estimate": used_tokens,
        "context_chunk_count": len(selected),
        "context_document_count": len(documents),
    }
