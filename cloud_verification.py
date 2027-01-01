"""Temporary cloud hosting feasibility verification."""

import resource
import time

import streamlit as st
from fastapi import FastAPI
from fastapi.testclient import TestClient

from enterprise_intelligence_ai.embeddings import QueryEmbedder

st.set_page_config(
    page_title="Enterprise Intelligence AI",
    page_icon=":material/neurology:",
    layout="wide",
)


@st.cache_resource
def verify_runtime():

    from enterprise_intelligence_ai.api import app as production_api

    started = time.perf_counter()

    embedder = QueryEmbedder()

    dense, sparse = embedder.encode("Enterprise knowledge retrieval verification")

    cold_ms = (time.perf_counter() - started) * 1000

    started = time.perf_counter()

    embedder.encode("Enterprise knowledge retrieval verification")

    warm_ms = (time.perf_counter() - started) * 1000

    verification_api = FastAPI()

    @verification_api.get("/health")
    def health():
        return {"status": "ok"}

    with TestClient(verification_api) as client:
        response = client.get("/health")

        api_ok = response.status_code == 200 and response.json() == {"status": "ok"}

    if not api_ok or len(dense) != 768:
        raise RuntimeError("Runtime verification failed.")

    return {
        "dense_dimensions": len(dense),
        "sparse_nonzero": len(sparse.indices),
        "cold_embedding_ms": round(cold_ms, 2),
        "warm_embedding_ms": round(warm_ms, 2),
        "peak_memory_mib": round(
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            2,
        ),
        "fastapi_verified": api_ok,
        "production_api_imported": bool(production_api.routes),
    }


st.title("Enterprise Intelligence AI")

st.caption("Secure enterprise knowledge discovery and intelligent question answering")

st.info("Deployment verification mode. Live inference is temporarily disabled.")

with st.spinner("Verifying cloud runtime and embedding models..."):
    result = verify_runtime()

st.success("Cloud runtime verification successful.")

first, second, third = st.columns(3)

first.metric(
    "Peak process memory",
    f"{result['peak_memory_mib']:.2f} MiB",
)

second.metric(
    "Warm embedding",
    f"{result['warm_embedding_ms']:.2f} ms",
)

third.metric(
    "Dense dimensions",
    result["dense_dimensions"],
)

st.subheader("Deployment verification")

st.json(result)

st.caption(
    "No paid LLM requests. No external database access. Production inference remains disabled."
)
