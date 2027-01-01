import time

from enterprise_intelligence_ai.embeddings import QueryEmbedder
from enterprise_intelligence_ai.llm import LLMClient
from enterprise_intelligence_ai.service import RAGService


class RAGPipeline:
    """Authenticated retrieval and grounded answer generation."""

    def __init__(
        self,
        service: RAGService,
        embedder: QueryEmbedder,
        llm: LLMClient,
    ):
        self.service = service
        self.embedder = embedder
        self.llm = llm

    def ask(
        self,
        session_token: str,
        question: str,
        source_type: str | None = None,
        enable_rewrite: bool = True,
    ) -> dict:

        started = time.perf_counter()

        question = question.strip()

        if not question:
            raise ValueError("Question must not be empty.")

        if len(question) > 4000:
            raise ValueError("Question exceeds the allowed length.")

        # Reject invalid sessions before embedding or LLM calls.
        self.service._resolve_permissions(session_token)

        embedding_started = time.perf_counter()

        dense, sparse = self.embedder.encode(question)

        embedding_ms = (time.perf_counter() - embedding_started) * 1000

        retrieval_started = time.perf_counter()

        prepared = self.service.prepare_context(
            session_token=session_token,
            question=question,
            dense_vector=dense,
            sparse_vector=sparse,
            source_type=source_type,
        )

        retrieval_ms = (time.perf_counter() - retrieval_started) * 1000

        rewrite_ms = 0.0
        rewrite_input_tokens = 0
        rewrite_completion_tokens = 0
        rewrite_reasoning_tokens = 0

        if enable_rewrite and prepared["rewrite_needed"]:
            rewrite_started = time.perf_counter()

            rewritten, rewrite_result = self.llm.rewrite(question)

            rewrite_input_tokens = rewrite_result.input_tokens
            rewrite_completion_tokens = rewrite_result.completion_tokens
            rewrite_reasoning_tokens = rewrite_result.reasoning_tokens

            if rewritten is not None:
                rewritten_vectors = self.embedder.encode(rewritten)

                prepared = self.service.prepare_context(
                    session_token=session_token,
                    question=question,
                    dense_vector=dense,
                    sparse_vector=sparse,
                    source_type=source_type,
                    rewritten_vectors=rewritten_vectors,
                    original_retrieval=prepared["original_retrieval"],
                )

            rewrite_ms = (time.perf_counter() - rewrite_started) * 1000

        generation_ms = 0.0
        input_tokens = 0
        completion_tokens = 0
        reasoning_tokens = 0

        if not prepared["evidence"]:
            answer = {
                "status": "insufficient_evidence",
                "answer": (
                    "Insufficient authorized evidence was retrieved to answer this question."
                ),
                "citations": [],
                "citation_reference_valid": True,
            }

        else:
            generation_started = time.perf_counter()

            generated = self.llm.generate(prepared["messages"])

            generation_ms = (time.perf_counter() - generation_started) * 1000

            input_tokens = generated.input_tokens
            completion_tokens = generated.completion_tokens
            reasoning_tokens = generated.reasoning_tokens

            if generated.finish_reason != "stop":
                answer = {
                    "status": "validation_failed",
                    "answer": None,
                    "citations": [],
                    "citation_reference_valid": False,
                }

            else:
                try:
                    answer = self.service.validate_response(
                        session_token,
                        prepared,
                        generated.text,
                    )

                except ValueError:
                    answer = {
                        "status": "validation_failed",
                        "answer": None,
                        "citations": [],
                        "citation_reference_valid": False,
                    }

        # Recheck the session and permissions before delivery.
        self.service._resolve_permissions(session_token)

        return {
            **answer,
            "rewrite_needed": prepared["rewrite_needed"],
            "rewrite_applied": prepared["rewrite_applied"],
            "context_chunks": len(prepared["evidence"]),
            "metrics": {
                "embedding_latency_ms": embedding_ms,
                "initial_retrieval_latency_ms": retrieval_ms,
                "rewrite_workflow_latency_ms": rewrite_ms,
                "generation_latency_ms": generation_ms,
                "end_to_end_latency_ms": (time.perf_counter() - started) * 1000,
                "input_tokens": input_tokens,
                "completion_tokens": completion_tokens,
                "reasoning_tokens": reasoning_tokens,
                "rewrite_input_tokens": rewrite_input_tokens,
                "rewrite_completion_tokens": rewrite_completion_tokens,
                "rewrite_reasoning_tokens": rewrite_reasoning_tokens,
            },
        }
