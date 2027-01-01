"""ACL-enforced retrieval from the selected Qdrant indexes."""

from qdrant_client import QdrantClient, models

from enterprise_intelligence_ai.authorization import (
    build_acl_filter,
    require_authorized_document,
)
from enterprise_intelligence_ai.retrieval import weighted_hybrid

DENSE_COLLECTION = "eiai_dense_fixed_v1"
SPARSE_COLLECTION = "eiai_sparse_fixed_384_v1"
CANDIDATE_LIMIT = 100


class SecureRetriever:
    """Retrieve candidates using trusted document permissions."""

    def __init__(self, client: QdrantClient):
        self.client = client

    @staticmethod
    def _verify_points(points, allowed_document_ids):
        for point in points:
            payload = point.payload or {}

            require_authorized_document(
                payload.get("doc_id"),
                allowed_document_ids,
            )

        return points

    def search_dense(
        self,
        query_vector: list[float],
        allowed_document_ids: frozenset[str],
        source_type: str | None = None,
    ):
        acl = build_acl_filter(
            allowed_document_ids,
            source_type,
        )

        points = self.client.query_points(
            collection_name=DENSE_COLLECTION,
            query=query_vector,
            query_filter=acl,
            limit=CANDIDATE_LIMIT,
            with_payload=True,
            with_vectors=False,
        ).points

        return self._verify_points(
            points,
            allowed_document_ids,
        )

    def search_sparse(
        self,
        query_vector: models.SparseVector,
        allowed_document_ids: frozenset[str],
        source_type: str | None = None,
    ):
        acl = build_acl_filter(
            allowed_document_ids,
            source_type,
        )

        points = self.client.query_points(
            collection_name=SPARSE_COLLECTION,
            query=query_vector,
            using="bm25",
            query_filter=acl,
            limit=CANDIDATE_LIMIT,
            with_payload=True,
            with_vectors=False,
        ).points

        return self._verify_points(
            points,
            allowed_document_ids,
        )

    def fetch_authorized_chunks(
        self,
        chunk_ids: list[str],
        allowed_document_ids: frozenset[str],
        source_type: str | None = None,
    ) -> dict:
        acl = build_acl_filter(
            allowed_document_ids,
            source_type,
        )

        if not chunk_ids:
            return {}

        requested_ids = list(dict.fromkeys(chunk_ids))

        fetch_filter = models.Filter(
            must=[
                *acl.must,
                models.HasIdCondition(
                    has_id=requested_ids,
                ),
            ]
        )

        points, offset = self.client.scroll(
            collection_name=DENSE_COLLECTION,
            scroll_filter=fetch_filter,
            limit=len(requested_ids),
            with_payload=True,
            with_vectors=False,
        )

        if offset is not None:
            raise RuntimeError("Unexpected chunk fetch pagination.")

        self._verify_points(
            points,
            allowed_document_ids,
        )

        lookup = {str(point.id): point.payload for point in points}

        if set(lookup) != set(requested_ids):
            raise PermissionError("Requested chunks unavailable or unauthorized.")

        return lookup

    def search_hybrid(
        self,
        dense_vector: list[float],
        sparse_vector: models.SparseVector,
        allowed_document_ids: frozenset[str],
        source_type: str | None = None,
    ) -> dict:
        dense_points = self.search_dense(
            dense_vector,
            allowed_document_ids,
            source_type,
        )

        sparse_points = self.search_sparse(
            sparse_vector,
            allowed_document_ids,
            source_type,
        )

        dense_ids = [str(point.id) for point in dense_points]

        sparse_ids = [str(point.id) for point in sparse_points]

        ranked_ids = weighted_hybrid(
            dense_ids,
            sparse_ids,
        )

        dense_lookup = {str(point.id): point.payload for point in dense_points}

        branch_doc_ids = {
            str(point.id): point.payload["doc_id"] for point in dense_points + sparse_points
        }

        chunk_lookup = {
            chunk_id: dense_lookup[chunk_id] for chunk_id in ranked_ids if chunk_id in dense_lookup
        }

        missing_ids = [chunk_id for chunk_id in ranked_ids if chunk_id not in chunk_lookup]

        if missing_ids:
            chunk_lookup.update(
                self.fetch_authorized_chunks(
                    missing_ids,
                    allowed_document_ids,
                    source_type,
                )
            )

        for chunk_id, payload in chunk_lookup.items():
            require_authorized_document(
                payload["doc_id"],
                allowed_document_ids,
            )

            if payload["doc_id"] != branch_doc_ids[chunk_id]:
                raise PermissionError("Inconsistent candidate document identity.")

            if source_type is not None and payload.get("source_type") != source_type:
                raise PermissionError("Inconsistent candidate source.")

        return {
            "dense_ids": dense_ids,
            "sparse_ids": sparse_ids,
            "ranked_chunk_ids": ranked_ids,
            "chunk_lookup": chunk_lookup,
            "branch_doc_ids": branch_doc_ids,
        }
