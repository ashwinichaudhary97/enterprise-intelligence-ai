"""Regression tests for authentication and RAG access boundaries."""

import json
from unittest.mock import Mock

import pytest

from enterprise_intelligence_ai.authentication import AuthStore
from enterprise_intelligence_ai.authorization import (
    build_acl_filter,
    require_authorized_document,
    resolve_allowed_document_ids,
)
from enterprise_intelligence_ai.service import RAGService

PERMISSIONS = {
    "shared_doc": "shared",
    "analyst_doc": "analyst",
    "restricted_doc": "restricted",
}


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("admin", set(PERMISSIONS)),
        ("analyst", {"shared_doc", "analyst_doc"}),
        ("viewer", {"shared_doc"}),
    ],
)
def test_role_permissions(role, expected):
    assert resolve_allowed_document_ids(role, PERMISSIONS) == expected


def test_unknown_role_rejected():
    with pytest.raises(PermissionError):
        resolve_allowed_document_ids("unknown", PERMISSIONS)


def test_empty_acl_rejected():
    with pytest.raises(PermissionError):
        build_acl_filter(frozenset())


def test_unregistered_document_rejected():
    with pytest.raises(PermissionError):
        require_authorized_document(
            "unregistered_doc",
            frozenset(PERMISSIONS),
        )


def test_acl_and_source_filter():
    acl = build_acl_filter(
        frozenset({"shared_doc"}),
        source_type="slack",
    )

    conditions = {condition.key: condition for condition in acl.must}

    assert set(conditions) == {"doc_id", "source_type"}

    assert conditions["doc_id"].match.any == ["shared_doc"]

    assert conditions["source_type"].match.value == ("slack")


@pytest.fixture
def auth_store(tmp_path):
    store = AuthStore(tmp_path / "auth.db")

    store.create_user(
        "test_viewer",
        "fixture-password-123",
        "viewer",
    )

    return store


def test_authenticated_identity(auth_store):
    token = auth_store.authenticate(
        "test_viewer",
        "fixture-password-123",
    )

    identity = auth_store.resolve_identity(token)

    assert identity.username == "test_viewer"
    assert identity.role.value == "viewer"


def test_invalid_password_rejected(auth_store):
    with pytest.raises(PermissionError):
        auth_store.authenticate(
            "test_viewer",
            "incorrect-password",
        )


def test_revoked_session_rejected(auth_store):
    token = auth_store.authenticate(
        "test_viewer",
        "fixture-password-123",
    )

    auth_store.revoke_session(token)

    with pytest.raises(PermissionError):
        auth_store.resolve_identity(token)


def test_invalid_session_blocks_retrieval(auth_store):
    retriever = Mock()

    service = RAGService(
        auth_store,
        retriever,
        PERMISSIONS,
    )

    with pytest.raises(PermissionError):
        service.prepare_context(
            "invalid-token",
            "Question",
            [],
            None,
        )

    retriever.search_hybrid.assert_not_called()


def make_chunk(doc_id):
    return {
        "doc_id": doc_id,
        "source_type": "slack",
        "title": "Security fixture",
        "text": f"Controlled evidence for {doc_id}.",
        "token_count": 20,
    }


def test_unauthorized_context_rejected(auth_store):
    token = auth_store.authenticate(
        "test_viewer",
        "fixture-password-123",
    )

    retriever = Mock()

    retriever.search_hybrid.return_value = {
        "dense_ids": ["chunk1"],
        "sparse_ids": ["chunk1"],
        "ranked_chunk_ids": ["chunk1"],
        "chunk_lookup": {"chunk1": make_chunk("restricted_doc")},
    }

    service = RAGService(
        auth_store,
        retriever,
        PERMISSIONS,
    )

    with pytest.raises(PermissionError):
        service.prepare_context(token, "Question", [], None)


def test_rewrite_preserves_acl(auth_store, monkeypatch):
    token = auth_store.authenticate(
        "test_viewer",
        "fixture-password-123",
    )

    retriever = Mock()

    chunk_lookup = {"chunk1": make_chunk("shared_doc")}

    retriever.search_hybrid.return_value = {
        "dense_ids": ["chunk1"],
        "sparse_ids": ["chunk1"],
        "ranked_chunk_ids": ["chunk1"],
        "chunk_lookup": chunk_lookup,
    }

    retriever.fetch_authorized_chunks.return_value = chunk_lookup

    monkeypatch.setattr(
        "enterprise_intelligence_ai.service.should_rewrite",
        lambda *args: True,
    )

    service = RAGService(
        auth_store,
        retriever,
        PERMISSIONS,
    )

    prepared = service.prepare_context(
        token,
        "Question",
        [0.1],
        None,
        source_type="slack",
        rewritten_vectors=([0.2], None),
    )

    assert prepared["rewrite_applied"]
    assert retriever.search_hybrid.call_count == 2

    for call in retriever.search_hybrid.call_args_list:
        assert call.args[2] == frozenset({"shared_doc"})
        assert call.args[3] == "slack"

    assert all(item["doc_id"] == "shared_doc" for item in prepared["evidence"])


def test_cross_user_context_rejected(auth_store):
    token = auth_store.authenticate(
        "test_viewer",
        "fixture-password-123",
    )

    service = RAGService(
        auth_store,
        Mock(),
        PERMISSIONS,
    )

    with pytest.raises(PermissionError):
        service.validate_response(
            token,
            {
                "username": "another_user",
                "evidence": [],
            },
            json.dumps(
                {
                    "status": "answered",
                    "answer": "Fixture [S1].",
                }
            ),
        )


def test_unauthorized_evidence_rejected(auth_store):
    token = auth_store.authenticate(
        "test_viewer",
        "fixture-password-123",
    )

    service = RAGService(
        auth_store,
        Mock(),
        PERMISSIONS,
    )

    with pytest.raises(PermissionError):
        service.validate_response(
            token,
            {
                "username": "test_viewer",
                "evidence": [
                    {
                        "reference": "S1",
                        "doc_id": "restricted_doc",
                    }
                ],
            },
            json.dumps(
                {
                    "status": "answered",
                    "answer": "Fixture [S1].",
                }
            ),
        )
