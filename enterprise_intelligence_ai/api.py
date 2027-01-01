import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
from typing import Annotated, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from qdrant_client import QdrantClient

from enterprise_intelligence_ai.authentication import AuthStore
from enterprise_intelligence_ai.embeddings import QueryEmbedder
from enterprise_intelligence_ai.llm import LLMClient
from enterprise_intelligence_ai.pipeline import RAGPipeline
from enterprise_intelligence_ai.secure_retrieval import SecureRetriever
from enterprise_intelligence_ai.service import RAGService

logger = logging.getLogger(__name__)

bearer = HTTPBearer(auto_error=False)

SourceType = Literal[
    "slack",
    "gmail",
    "linear",
    "google_drive",
    "hubspot",
    "confluence",
    "fireflies",
    "github",
    "jira",
]


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=4000)
    source_type: SourceType | None = None
    enable_rewrite: bool = True


@asynccontextmanager
async def lifespan(app: FastAPI):

    load_dotenv(dotenv_path=Path.cwd() / ".env")

    permissions_path = Path(
        os.environ.get(
            "EIAI_PERMISSIONS_PATH",
            "artifacts/security/document_permissions.json",
        )
    )

    permissions = json.loads(permissions_path.read_text(encoding="utf-8"))

    if not isinstance(permissions, dict) or not permissions:
        raise RuntimeError("Document permissions are unavailable.")

    if any(value not in {"shared", "analyst", "restricted"} for value in permissions.values()):
        raise RuntimeError("Invalid document permission records.")

    database_path = Path(
        os.environ.get(
            "EIAI_AUTH_DB",
            "data/auth.db",
        )
    )

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    auth = AuthStore(database_path)

    client = QdrantClient(
        url=os.environ["QDRANT_URL"],
        api_key=os.environ["QDRANT_API_KEY"],
        timeout=60,
    )

    llm = LLMClient()

    service = RAGService(
        auth,
        SecureRetriever(client),
        permissions,
    )

    app.state.auth = auth

    app.state.pipeline = RAGPipeline(
        service,
        QueryEmbedder(),
        llm,
    )

    app.state.inference_lock = Lock()

    try:
        yield

    finally:
        client.close()
        llm.client.close()


app = FastAPI(
    title="Enterprise Intelligence AI",
    description=("Authenticated enterprise knowledge retrieval and grounded question answering."),
    version="0.1.0",
    lifespan=lifespan,
)


def require_token(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer),
    ],
) -> str:

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return credentials.credentials


SessionToken = Annotated[str, Depends(require_token)]


@app.get("/health")
def health():

    return {"status": "ok"}


@app.post("/auth/login")
def login(body: LoginRequest, request: Request):

    try:
        token = request.app.state.auth.authenticate(
            body.username,
            body.password,
        )

    except (PermissionError, ValueError):
        token = None

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials.",
        )

    return {
        "access_token": token,
        "token_type": "bearer",
    }


@app.get("/auth/me")
def current_user(
    request: Request,
    token: SessionToken,
):

    try:
        identity = request.app.state.auth.resolve_identity(token)

        if identity is None:
            raise PermissionError("Invalid session.")

    except PermissionError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session.",
        ) from None

    return {
        "username": identity.username,
        "role": identity.role.value,
        "accessible_documents": len(
            request.app.state.pipeline.service._resolve_permissions(token)[1]
        ),
        "total_documents": len(request.app.state.pipeline.service.document_permissions),
    }


@app.post("/auth/logout")
def logout(
    request: Request,
    token: SessionToken,
):

    request.app.state.auth.revoke_session(token)

    return {"status": "logged_out"}


@app.post("/ask")
def ask(
    body: AskRequest,
    request: Request,
    token: SessionToken,
):

    if not body.question.strip():
        raise HTTPException(
            status_code=422,
            detail="Question must not be empty.",
        )

    try:
        identity = request.app.state.auth.resolve_identity(token)

        if identity is None:
            raise PermissionError("Invalid session.")

    except PermissionError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session.",
        ) from None

    lock = request.app.state.inference_lock

    if not lock.acquire(blocking=False):
        raise HTTPException(
            status_code=503,
            detail="Service is busy. Please retry shortly.",
            headers={"Retry-After": "5"},
        )

    try:
        result = request.app.state.pipeline.ask(
            session_token=token,
            question=body.question,
            source_type=body.source_type,
            enable_rewrite=body.enable_rewrite,
        )

        if result["status"] == "validation_failed":
            raise HTTPException(
                status_code=502,
                detail="The generated answer failed validation.",
            )

        return result

    except HTTPException:
        raise

    except PermissionError:
        raise HTTPException(
            status_code=403,
            detail="Access denied.",
        ) from None

    except Exception as exc:
        logger.error(
            "RAG request failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to complete the request.",
        ) from None

    finally:
        lock.release()
