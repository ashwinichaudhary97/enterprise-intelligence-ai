from functools import cached_property

import numpy as np
from fastembed import SparseTextEmbedding, TextEmbedding
from qdrant_client.models import SparseVector

DENSE_MODEL = "BAAI/bge-base-en-v1.5"
SPARSE_MODEL = "Qdrant/bm25"

QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "


class QueryEmbedder:
    """Generate dense and sparse query vectors using ONNX inference."""

    @cached_property
    def dense_model(self):
        return TextEmbedding(
            model_name=DENSE_MODEL,
            threads=2,
        )

    @cached_property
    def sparse_model(self):
        return SparseTextEmbedding(
            model_name=SPARSE_MODEL,
            threads=2,
        )

    def encode(
        self,
        question: str,
    ) -> tuple[list[float], SparseVector]:

        question = question.strip()

        if not question:
            raise ValueError("Question must not be empty.")

        dense = np.asarray(
            next(iter(self.dense_model.embed([QUERY_INSTRUCTION + question]))),
            dtype=np.float32,
        )

        if dense.shape != (768,):
            raise ValueError("Unexpected embedding dimension.")

        norm = float(np.linalg.norm(dense))

        if not np.isfinite(norm) or norm <= 0:
            raise ValueError("Invalid dense embedding.")

        dense = dense / norm

        sparse = next(iter(self.sparse_model.query_embed(question)))

        return dense.tolist(), SparseVector(
            indices=sparse.indices.tolist(),
            values=sparse.values.tolist(),
        )
