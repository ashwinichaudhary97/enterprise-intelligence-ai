import os

import httpx
import streamlit as st

API_URL = os.environ.get(
    "EIAI_API_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

SOURCES = {
    "All sources": None,
    "Slack": "slack",
    "Gmail": "gmail",
    "Linear": "linear",
    "Google Drive": "google_drive",
    "HubSpot": "hubspot",
    "Confluence": "confluence",
    "Fireflies": "fireflies",
    "GitHub": "github",
    "Jira": "jira",
}


st.set_page_config(
    page_title="Enterprise Intelligence AI",
    page_icon=":material/neurology:",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown(
    """
    <style>
    .block-container {
        max-width: 1150px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }
    [data-testid="stMarkdownContainer"] p {
        line-height: 1.65;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def api_request(method, endpoint, payload=None):

    headers = {}

    token = st.session_state.get("token")

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = httpx.request(
            method,
            API_URL + endpoint,
            headers=headers,
            json=payload,
            timeout=300.0,
        )

    except httpx.RequestError:
        st.error("The backend is unavailable. Please try again shortly.")

        return None

    if response.status_code == 401:
        if endpoint == "/auth/login":
            st.error("Invalid username or password.")
        else:
            clear_session()
            st.rerun()

        return None

    if response.status_code == 403:
        st.error("Access denied.")
        return None

    if response.status_code == 429:
        retry_after = response.headers.get("Retry-After", "")

        if retry_after.isdigit():
            seconds = int(retry_after)

            if seconds < 60:
                wait = f"{seconds} seconds"
            elif seconds < 3600:
                wait = f"{(seconds + 59) // 60} minutes"
            else:
                wait = f"{(seconds + 3599) // 3600} hours"

            st.warning(f"Demo request limit reached. Retry in {wait}.")

        else:
            st.warning("Demo request limit reached. Please retry later.")

        return None

    if response.status_code == 503:
        st.warning("The service is busy. Please retry shortly.")
        return None

    if response.status_code == 422:
        st.warning("Please check your request and try again.")
        return None

    if response.status_code >= 400:
        st.error("Unable to complete the request.")
        return None

    return response.json()


def clear_session():

    for key in list(st.session_state):
        del st.session_state[key]


def login_page():

    st.title("Enterprise Intelligence AI")

    st.caption("Secure enterprise knowledge discovery and intelligent question answering")

    st.divider()

    left, right = st.columns([1, 1], gap="large")

    with left:
        st.subheader("Your enterprise knowledge, connected")

        st.markdown(
            "Search across organizational knowledge sources "
            "and receive answers grounded in authorized evidence."
        )

        st.markdown(
            "- Hybrid semantic and keyword retrieval\n"
            "- Evidence-grounded answers and citations\n"
            "- Role-based document access\n"
            "- Transparent response performance"
        )

        first, second = st.columns(2)

        first.metric("Knowledge documents", "20,000")
        second.metric("Knowledge sources", "9")

    with right:
        with st.container(border=True):
            st.subheader("Sign in")

            st.caption("Use your assigned enterprise account.")

            with st.form("login_form"):
                username = st.text_input("Username")

                password = st.text_input(
                    "Password",
                    type="password",
                )

                submitted = st.form_submit_button(
                    "Sign in",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:
                if not username.strip() or not password:
                    st.warning("Enter your username and password.")

                    return

                result = api_request(
                    "POST",
                    "/auth/login",
                    {
                        "username": username,
                        "password": password,
                    },
                )

                if result:
                    st.session_state["token"] = result["access_token"]

                    st.rerun()

    st.caption("Portfolio demonstration using a synthetic enterprise benchmark corpus.")


def render_answer(result):

    status = result["status"]

    if status == "partial":
        st.warning("The available evidence supports only part of the requested answer.")

    elif status == "insufficient_evidence":
        st.info("Insufficient authorized evidence was found.")

    st.subheader("Answer")

    st.text(result.get("answer") or "No validated answer available.")

    if result.get("citation_reference_valid"):
        st.caption("Citation references validated. Semantic correctness is not guaranteed.")

    citations = result.get("citations", [])

    st.subheader("Supporting sources")

    if not citations:
        st.caption("No supporting citations were returned.")

    for citation in citations:
        reference = citation.get("reference", "Source")
        title = citation.get("title", "Untitled document")
        source = citation.get("source_type", "Unknown")

        with st.expander(f"[{reference}] | {source.title()} | {title}"):
            excerpt = citation.get("excerpt")

            if excerpt:
                st.caption("Authorized evidence excerpt")

                st.text(excerpt)

            st.caption("Document identifier")
            st.code(
                str(citation.get("doc_id", "")),
                language=None,
            )

            st.caption("Chunk identifier")
            st.code(
                str(citation.get("chunk_id", "")),
                language=None,
            )

    metrics = result.get("metrics", {})

    st.divider()

    st.subheader("Response performance")

    first, second, third, fourth = st.columns(4)

    first.metric(
        "Response time",
        f"{metrics.get('end_to_end_latency_ms', 0) / 1000:.2f} s",
    )

    second.metric(
        "Context chunks",
        result.get("context_chunks", 0),
    )

    third.metric(
        "Citations",
        len(citations),
    )

    fourth.metric(
        "Query rewriting",
        "Applied" if result.get("rewrite_applied") else "Not applied",
    )

    with st.expander("Detailed latency and token usage"):
        st.markdown("**Latency breakdown**")

        stages = {
            "Embedding": metrics.get("embedding_latency_ms", 0) / 1000,
            "Retrieval": metrics.get("initial_retrieval_latency_ms", 0) / 1000,
            "Rewrite workflow": metrics.get("rewrite_workflow_latency_ms", 0) / 1000,
            "Generation": metrics.get("generation_latency_ms", 0) / 1000,
        }

        maximum = max(stages.values()) or 1

        for stage, seconds in stages.items():
            st.caption(f"{stage}: {seconds:.2f} s")

            st.progress(min(1.0, max(0.0, seconds / maximum)))

        st.divider()

        first, second, third = st.columns(3)

        first.metric(
            "Input tokens",
            metrics.get("input_tokens", 0) + metrics.get("rewrite_input_tokens", 0),
        )

        second.metric(
            "Completion tokens",
            metrics.get("completion_tokens", 0) + metrics.get("rewrite_completion_tokens", 0),
        )

        third.metric(
            "Reasoning tokens",
            metrics.get("reasoning_tokens", 0) + metrics.get("rewrite_reasoning_tokens", 0),
        )

        st.caption(
            "Reasoning tokens are included in completion tokens when reported by the provider."
        )


def workspace():

    identity = api_request("GET", "/auth/me")

    if identity is None:
        st.stop()

    with st.sidebar:
        st.title("Enterprise AI")

        st.caption("Authenticated workspace")

        st.text(identity["username"])

        st.markdown("**Access role:** " + identity["role"].title())

        st.divider()

        st.subheader("Retrieval settings")

        source = st.selectbox(
            "Knowledge source",
            list(SOURCES),
        )

        retrieval_mode = st.radio(
            "Retrieval mode",
            ["Fast", "Enhanced"],
            help=(
                "Fast uses weighted hybrid retrieval. "
                "Enhanced additionally enables conditional "
                "query rewriting when needed."
            ),
        )

        enable_rewrite = retrieval_mode == "Enhanced"

        st.caption("Enhanced mode may increase response time.")

        st.divider()

        st.subheader("Knowledge base")

        st.metric(
            "Accessible documents",
            f"{identity['accessible_documents']:,}",
        )

        st.caption(f"Of {identity['total_documents']:,} total documents")
        st.metric("Sources", "9")

        st.caption("Document permissions are enforced by the backend before retrieval.")

        st.divider()

        if st.button(
            "Sign out",
            use_container_width=True,
        ):
            result = api_request(
                "POST",
                "/auth/logout",
            )

            if result is not None:
                clear_session()
                st.rerun()

    st.title("Explore enterprise knowledge")

    st.caption("Evidence-grounded answers across your authorized knowledge sources.")

    with st.form("question_form"):
        question = st.text_area(
            "Ask a question",
            placeholder=("What caused the exporter deduplication bug?"),
            height=110,
            max_chars=4000,
        )

        submitted = st.form_submit_button(
            "Search knowledge base",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        st.session_state.pop("last_result", None)
        st.session_state.pop("last_question", None)

        if not question.strip():
            st.warning("Please enter a question.")

        else:
            with st.spinner("Retrieving authorized evidence and generating an answer..."):
                result = api_request(
                    "POST",
                    "/ask",
                    {
                        "question": question,
                        "source_type": SOURCES[source],
                        "enable_rewrite": enable_rewrite,
                    },
                )

            if result:
                st.session_state["last_result"] = result

                st.session_state["last_question"] = question

    if "last_result" in st.session_state:
        st.divider()

        st.caption("Question")
        st.text(st.session_state["last_question"])

        render_answer(st.session_state["last_result"])

    else:
        st.info(
            "Ask a question about an incident, "
            "project, technical decision or "
            "organizational knowledge."
        )


if st.session_state.get("token"):
    workspace()
else:
    login_page()
