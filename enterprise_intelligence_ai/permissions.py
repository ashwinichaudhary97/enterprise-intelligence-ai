"""Reproducible simulated permissions for the benchmark corpus."""

import hashlib
from collections.abc import Iterable

from enterprise_intelligence_ai.authorization import DocumentAccess


def assign_document_permissions(
    document_ids: Iterable[str],
) -> dict[str, str]:
    """Assign synthetic access levels independently of relevance."""

    permissions = {}

    for doc_id in sorted(set(document_ids)):
        if not isinstance(doc_id, str) or not doc_id.strip():
            raise ValueError("Invalid document identifier.")

        digest = hashlib.sha256(f"eiai-acl-v1:{doc_id}".encode("utf-8")).digest()

        bucket = (
            int.from_bytes(
                digest[:8],
                byteorder="big",
            )
            % 100
        )

        if bucket < 70:
            access = DocumentAccess.SHARED
        elif bucket < 90:
            access = DocumentAccess.ANALYST
        else:
            access = DocumentAccess.RESTRICTED

        permissions[doc_id] = access.value

    return permissions
