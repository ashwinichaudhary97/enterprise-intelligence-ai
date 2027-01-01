"""Authenticated retrieval and grounded response boundaries."""

from collections.abc import Mapping

from qdrant_client import models

from enterprise_intelligence_ai.authentication import AuthStore
from enterprise_intelligence_ai.authorization import (
    require_authorized_document,
    resolve_allowed_document_ids,
)
from enterprise_intelligence_ai.generation import (
    build_evidence,
    build_messages,
    parse_response,
)
from enterprise_intelligence_ai.retrieval import (
    merge_rewritten_ranking,
    select_context,
    should_rewrite,
)
from enterprise_intelligence_ai.secure_retrieval import (
    SecureRetriever,
)


class RAGService:
    """Coordinate authenticated and authorized RAG operations."""

    def __init__(
        self,
        auth_store: AuthStore,
        retriever: SecureRetriever,
        document_permissions: Mapping[str, str],
    ):
        self.auth_store = auth_store
        self.retriever = retriever
        self.document_permissions = dict(document_permissions)

    def _resolve_permissions(self, session_token):

        identity = self.auth_store.resolve_identity(session_token)

        allowed_ids = resolve_allowed_document_ids(
            identity.role.value,
            self.document_permissions,
        )

        if not allowed_ids:
            raise PermissionError("No authorized documents available.")

        return identity, allowed_ids

    def prepare_context(
        self,
        session_token: str,
        question: str,
        dense_vector: list[float],
        sparse_vector: models.SparseVector,
        source_type: str | None = None,
        rewritten_vectors: tuple | None = None,
        original_retrieval: dict | None = None,
    ) -> dict:

        identity, allowed_ids = self._resolve_permissions(session_token)

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty.")

        if original_retrieval is None:
            original = self.retriever.search_hybrid(
                dense_vector,
                sparse_vector,
                allowed_ids,
                source_type,
            )
        else:
            original = original_retrieval

            if (
                original["username"] != identity.username
                or original["role"] != identity.role.value
                or original["source_type"] != source_type
                or original["question"] != question
                or original["allowed_ids"] != allowed_ids
            ):
                raise PermissionError("Original retrieval authorization changed.")

            original = original["result"]

            for payload in original["chunk_lookup"].values():
                require_authorized_document(
                    payload["doc_id"],
                    allowed_ids,
                )

            for doc_id in original.get("branch_doc_ids", {}).values():
                require_authorized_document(
                    doc_id,
                    allowed_ids,
                )

        ranked_ids = original["ranked_chunk_ids"]

        chunk_lookup = original["chunk_lookup"]

        chunk_to_doc = original.get("branch_doc_ids")

        if chunk_to_doc is None:
            # Branch candidates may include IDs outside the fused
            # ranking. Resolve their metadata through the same ACL.
            branch_ids = list(dict.fromkeys(original["dense_ids"] + original["sparse_ids"]))

            missing_ids = [chunk_id for chunk_id in branch_ids if chunk_id not in chunk_lookup]

            branch_lookup = dict(chunk_lookup)

            if missing_ids:
                branch_lookup.update(
                    self.retriever.fetch_authorized_chunks(
                        missing_ids,
                        allowed_ids,
                        source_type,
                    )
                )

            chunk_to_doc = {
                chunk_id: payload["doc_id"] for chunk_id, payload in branch_lookup.items()
            }

        rewrite_needed = should_rewrite(
            original["dense_ids"],
            original["sparse_ids"],
            chunk_to_doc,
        )

        rewrite_applied = False

        if rewrite_needed and rewritten_vectors is not None:
            rewritten_dense, rewritten_sparse = rewritten_vectors

            rewritten = self.retriever.search_hybrid(
                rewritten_dense,
                rewritten_sparse,
                allowed_ids,
                source_type,
            )

            ranked_ids = merge_rewritten_ranking(
                ranked_ids,
                rewritten["ranked_chunk_ids"],
            )

            combined_lookup = {
                **chunk_lookup,
                **rewritten["chunk_lookup"],
            }

            chunk_lookup = {chunk_id: combined_lookup[chunk_id] for chunk_id in ranked_ids}

            rewrite_applied = True

        for payload in chunk_lookup.values():
            require_authorized_document(
                payload["doc_id"],
                allowed_ids,
            )

        context = select_context(
            ranked_ids,
            chunk_lookup,
            token_budget=4096,
            max_chunks=12,
        )

        evidence = build_evidence(
            context["selected_chunk_ids"],
            chunk_lookup,
        )

        for item in evidence:
            require_authorized_document(
                item["doc_id"],
                allowed_ids,
            )

        return {
            "username": identity.username,
            "role": identity.role.value,
            "question": question,
            "original_retrieval": {
                "username": identity.username,
                "role": identity.role.value,
                "source_type": source_type,
                "question": question,
                "allowed_ids": allowed_ids,
                "result": original,
            },
            "rewrite_needed": rewrite_needed,
            "rewrite_applied": rewrite_applied,
            "context": context,
            "evidence": evidence,
            "messages": build_messages(
                question,
                evidence,
            ),
        }

    def validate_response(
        self,
        session_token: str,
        prepared: dict,
        raw_response: str,
    ) -> dict:

        identity, allowed_ids = self._resolve_permissions(session_token)

        if prepared["username"] != identity.username:
            raise PermissionError("Prepared context belongs to another user.")

        evidence = prepared["evidence"]

        for item in evidence:
            require_authorized_document(
                item["doc_id"],
                allowed_ids,
            )

        result = parse_response(
            raw_response,
            evidence,
        )

        for citation in result["citations"]:
            require_authorized_document(
                citation["doc_id"],
                allowed_ids,
            )

        evidence_by_reference = {item["reference"]: item for item in evidence}

        for citation in result["citations"]:
            item = evidence_by_reference[citation["reference"]]

            require_authorized_document(
                item["doc_id"],
                allowed_ids,
            )

            if citation["doc_id"] != item["doc_id"] or citation["chunk_id"] != item["chunk_id"]:
                raise PermissionError("Citation evidence identity mismatch.")

            citation["excerpt"] = item["text"][:1200]

        return result
