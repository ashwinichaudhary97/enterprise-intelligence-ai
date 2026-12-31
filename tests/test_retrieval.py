import pytest

from enterprise_intelligence_ai.retrieval import (
    merge_rewritten_ranking,
    ranked_document_ids,
    reciprocal_rank_fusion,
    select_context,
    should_rewrite,
    weighted_hybrid,
)


def test_sparse_weight_dominates():
    result = weighted_hybrid(["dense"], ["sparse"])
    assert result == ["sparse", "dense"]


def test_shared_candidate_receives_both_scores():
    result = reciprocal_rank_fusion(
        [["a", "shared"], ["b", "shared"]],
        [0.5, 0.5],
    )
    assert result[0] == "shared"


def test_duplicate_rank_entries_do_not_inflate_scores():
    result = reciprocal_rank_fusion(
        [["a", "a", "b"]],
        [1.0],
    )
    assert result == ["a", "b"]


def test_candidate_limit():
    result = weighted_hybrid(
        [],
        [str(i) for i in range(150)],
    )
    assert len(result) == 100


def test_invalid_weights_rejected():
    with pytest.raises(ValueError):
        reciprocal_rank_fusion([["a"]], [-1.0])


def test_document_deduplication():
    assert ranked_document_ids(
        ["a", "b", "c"],
        {"a": "doc1", "b": "doc1", "c": "doc2"},
    ) == ["doc1", "doc2"]


def test_rewrite_activation():
    mapping = {"a": "doc1", "b": "doc2"}
    assert should_rewrite(["a"], ["b"], mapping)


def test_rewrite_not_activated_for_shared_document():
    mapping = {"a": "doc1", "b": "doc1"}
    assert not should_rewrite(["a"], ["b"], mapping)


def test_empty_branch_does_not_trigger_rewrite():
    assert not should_rewrite([], ["a"], {"a": "doc1"})


def test_rewrite_fallback():
    assert merge_rewritten_ranking(["a", "b"], []) == ["a", "b"]


def test_context_budget_and_deduplication():
    chunks = {
        "a": {
            "doc_id": "doc1",
            "text": "Relevant evidence",
            "token_count": 100,
        },
        "b": {
            "doc_id": "doc2",
            "text": "Relevant  evidence",
            "token_count": 100,
        },
        "c": {
            "doc_id": "doc3",
            "text": "Additional evidence",
            "token_count": 100,
        },
    }

    result = select_context(
        ["a", "b", "c"],
        chunks,
        token_budget=200,
    )

    assert result["selected_chunk_ids"] == ["a"]
    assert result["context_token_estimate"] == 116


def test_context_chunk_limit():
    chunks = {
        str(i): {
            "doc_id": str(i),
            "text": f"Evidence {i}",
            "token_count": 10,
        }
        for i in range(20)
    }

    result = select_context(
        list(chunks),
        chunks,
        max_chunks=3,
    )

    assert result["context_chunk_count"] == 3
