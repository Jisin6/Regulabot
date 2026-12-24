"""Streamlit front end. Talks to the FastAPI service over HTTP and never touches the DB."""
import os

import requests
import streamlit as st

# Read from the environment (not app.config) so the UI deploys without DB settings.
def _api_url() -> str:
    url = os.getenv("API_URL")
    if not url:
        try:
            url = st.secrets["API_URL"]  # set in Streamlit Cloud > Settings > Secrets
        except Exception:
            url = "http://localhost:8000"
    return url.rstrip("/")


API_URL = _api_url()

EXAMPLES = [
    "What is the re-KYC periodicity for low-risk customers?",
    "Who can use the Account Aggregator framework?",
    "What are the rules for issuing a credit card to a customer?",
    "Who won the 2011 cricket World Cup?",  # out of scope: shows the refusal behaviour
]
MODES = {
    "hybrid": "Vector + keyword, merged (recommended)",
    "vector": "Semantic search only",
    "keyword": "Keyword search only",
}

st.set_page_config(page_title="RegulaBot", layout="centered", initial_sidebar_state="collapsed")

st.markdown(
    """
    <style>
    #MainMenu, footer {visibility: hidden;}
    .block-container {padding-top: 3rem; max-width: 760px;}
    h1 {font-weight: 600; letter-spacing: -0.02em;}
    div.stButton > button {
        border-radius: 8px; border: 1px solid #E5E5E3; background: #FFFFFF;
        color: #1F1F1F; box-shadow: none; font-weight: 400;
    }
    div.stButton > button:hover {border-color: #111111; color: #111111;}
    [data-testid="stExpander"] {border: 1px solid #EDEDEB; border-radius: 8px; box-shadow: none;}
    textarea {border-radius: 8px !important;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=300, show_spinner=False)
def fetch_documents() -> list[dict]:
    r = requests.get(f"{API_URL}/documents", timeout=60)
    r.raise_for_status()
    return r.json()


def ask(question: str, mode: str, top_k: int) -> tuple[dict | None, str | None]:
    """Return (response, None) on success or (None, friendly error message)."""
    try:
        r = requests.post(
            f"{API_URL}/ask",
            json={"question": question, "mode": mode, "top_k": top_k},
            timeout=90,  # a sleeping free-tier API can take a while to wake up
        )
    except requests.ConnectionError:
        return None, f"Can't reach the API at {API_URL}. Is it running?"
    except requests.Timeout:
        return None, "The request timed out. The API may be waking up, so try again."

    if r.status_code == 200:
        return r.json(), None
    if r.status_code == 422:
        return None, "Please enter a question between 3 and 500 characters."
    try:
        detail = r.json().get("detail", "")
    except ValueError:
        detail = ""
    if r.status_code in (429, 502, 503):
        return None, detail or "The service is temporarily unavailable. Try again shortly."
    return None, f"Unexpected error ({r.status_code})."


def render(data: dict) -> None:
    with st.container(border=True):
        if data["answered"]:
            st.markdown(data["answer"].replace("$", "\\$"))  # "$" would start LaTeX in markdown
        else:
            st.markdown(f"*{data['answer']}*")

    if data["sources"]:
        st.caption("SOURCES")
        for s in data["sources"]:
            with st.expander(f"[{s['id']}]  {s['document']}  ·  page {s['page']}"):
                st.text(s["snippet"] + " ...")

    t = data["timings_ms"]
    st.caption(f"retrieval {t['retrieval']} ms  ·  llm {t['llm']} ms  ·  total {t['total']} ms")


def set_question(text: str) -> None:
    st.session_state["question"] = text


# ---------------- sidebar ----------------
with st.sidebar:
    st.subheader("Settings")
    mode = st.radio("Retrieval", list(MODES), format_func=lambda m: f"{m} · {MODES[m]}")
    top_k = st.slider("Passages sent to the model", 1, 10, 5)

    st.subheader("Documents")
    try:
        docs = fetch_documents()
        st.caption(f"{len(docs)} indexed")
        for d in docs:
            st.caption(f"{d['title']} · {d['chunks']} chunks")
    except requests.RequestException:
        st.caption("Could not load the document list.")

# ---------------- main page ----------------
st.title("RegulaBot")
st.caption("Ask about RBI Master Directions. Answers are grounded in the documents and cite their pages.")

with st.expander("Example questions"):
    for ex in EXAMPLES:
        st.button(ex, on_click=set_question, args=(ex,), key=f"ex_{ex}")

question = st.text_area(
    "Your question", key="question", height=90, label_visibility="collapsed",
    placeholder="e.g. How often must a bank refresh KYC for high-risk customers?",
)

if st.button("Ask", type="primary"):
    if not question.strip():
        st.caption("Type a question first.")
    else:
        with st.spinner("Searching the documents..."):
            data, error = ask(question.strip(), mode, top_k)
        if error:
            st.error(error)
        else:
            render(data)

st.divider()
st.caption("Educational project. Answers can be wrong or out of date. Verify against the source document. Not legal advice.")
