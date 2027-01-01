"""Document-level authorization for enterprise retrieval."""

from collections.abc import Mapping
from enum import Enum

from qdrant_client import models


class Role(str, Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class DocumentAccess(str, Enum):
    SHARED = "shared"
    ANALYST = "analyst"
    RESTRICTED = "restricted"


ROLE_PERMISSIONS = {
    Role.ADMIN: frozenset(
        {
            DocumentAccess.SHARED,
            DocumentAccess.ANALYST,
            DocumentAccess.RESTRICTED,
        }
    ),
    Role.ANALYST: frozenset(
        {
            DocumentAccess.SHARED,
            DocumentAccess.ANALYST,
        }
    ),
    Role.VIEWER: frozenset(
        {
            DocumentAccess.SHARED,
        }
    ),
}


def resolve_allowed_document_ids(
    role: str,
    document_permissions: Mapping[str, str],
) -> frozenset[str]:
    """Resolve permissions from trusted server-side data."""

    try:
        resolved_role = Role(role)
    except (ValueError, TypeError):
        raise PermissionError("Unknown or unauthorized role.") from None

    permitted_levels = ROLE_PERMISSIONS[resolved_role]

    allowed_ids = set()

    for doc_id, access in document_permissions.items():
        if not isinstance(doc_id, str) or not doc_id.strip():
            raise ValueError("Invalid document identifier.")

        try:
            access_level = DocumentAccess(access)
        except (ValueError, TypeError):
            raise ValueError("Invalid document permission.") from None

        if access_level in permitted_levels:
            allowed_ids.add(doc_id)

    return frozenset(allowed_ids)


def build_acl_filter(
    allowed_document_ids: frozenset[str],
    source_type: str | None = None,
) -> models.Filter:
    """Build a mandatory document allowlist filter.

    Empty permissions must prevent retrieval rather than
    produce an unrestricted query.
    """

    if not allowed_document_ids:
        raise PermissionError("No authorized documents available.")

    conditions = [
        models.FieldCondition(
            key="doc_id",
            match=models.MatchAny(
                any=sorted(allowed_document_ids),
            ),
        )
    ]

    if source_type is not None:
        if not isinstance(source_type, str) or not source_type.strip():
            raise ValueError("Invalid source type.")

        conditions.append(
            models.FieldCondition(
                key="source_type",
                match=models.MatchValue(
                    value=source_type,
                ),
            )
        )

    return models.Filter(must=conditions)


def require_authorized_document(
    doc_id: str,
    allowed_document_ids: frozenset[str],
) -> None:
    """Reject unauthorized documents at downstream boundaries."""

    if doc_id not in allowed_document_ids:
        raise PermissionError("Document access denied.")
