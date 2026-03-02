import os
import sys
import tempfile
import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

if "GOOGLE_API_KEY" not in os.environ:
    try:
        os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]
    except Exception:
        pass

from app.config import settings
from app.core.document_loader import load_and_split
from app.core.vector_store import add_documents, get_document_count, clear_store
from app.core.chain import ask, clear_session

st.set_page_config(
    page_title="DocuChat AI",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #6b7280;
        margin-top: 0;
    }
    .source-box {
        background-color: #f8f9fa;
        border-left: 4px solid #667eea;
        padding: 10px 15px;
        margin: 8px 0;
        border-radius: 0 8px 8px 0;
        font-size: 0.85rem;
    }
    .stChatMessage {
        border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)


if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_id" not in st.session_state:
    st.session_state.session_id = "default"
if "doc_count" not in st.session_state:
    st.session_state.doc_count = 0
if "chunk_count" not in st.session_state:
    st.session_state.chunk_count = 0


def process_uploaded_file(uploaded_file) -> dict:
    try:
        suffix = Path(uploaded_file.name).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name

        chunks = load_and_split(tmp_path)
        add_documents(chunks)

        os.unlink(tmp_path)

        st.session_state.doc_count += 1
        st.session_state.chunk_count += len(chunks)

        return {"chunks_created": len(chunks)}
    except Exception as e:
        return {"error": str(e)}


def ask_question(question: str, session_id: str) -> dict:
    try:
        return ask(question, session_id)
    except Exception as e:
        return {"error": str(e)}


# --- Sidebar ---
with st.sidebar:
    st.markdown("### 📄 DocuChat AI")
    st.markdown("---")

    if not settings.google_api_key:
        st.error("GOOGLE_API_KEY not configured")
        st.info("Add it to Streamlit Secrets or .env file")
    else:
        st.success("API Key configured")

    st.markdown("#### Upload Documents")
    uploaded_files = st.file_uploader(
        "Choose files (PDF, DOCX, TXT)",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        help="Upload documents to build the knowledge base",
    )

    if uploaded_files:
        if st.button("📤 Process Documents", use_container_width=True):
            for file in uploaded_files:
                with st.spinner(f"Processing {file.name}..."):
                    result = process_uploaded_file(file)
                    if "error" in result:
                        st.error(f"Failed: {file.name} — {result['error']}")
                    else:
                        st.success(f"✅ {file.name} — {result['chunks_created']} chunks")

    st.markdown("---")
    st.markdown("#### System Status")

    try:
        chunk_count = get_document_count()
        st.session_state.chunk_count = chunk_count
    except Exception:
        chunk_count = st.session_state.chunk_count

    col1, col2 = st.columns(2)
    col1.metric("Documents", st.session_state.doc_count)
    col2.metric("Chunks", chunk_count)

    if chunk_count > 0:
        st.success("System Ready")
    else:
        st.warning("No documents uploaded")

    st.markdown("---")
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        clear_session(st.session_state.session_id)
        st.rerun()

    if st.button("🗑️ Clear All Data", use_container_width=True):
        try:
            clear_store()
            st.session_state.doc_count = 0
            st.session_state.chunk_count = 0
            st.session_state.messages = []
            clear_session(st.session_state.session_id)
            st.success("All data cleared")
            st.rerun()
        except Exception as e:
            st.error(f"Failed to clear: {e}")


# --- Main content ---
st.markdown('<p class="main-header">DocuChat AI</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Intelligent Document Q&A — Upload your documents and ask anything</p>', unsafe_allow_html=True)
st.markdown("")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("📚 Sources"):
                for src in message["sources"]:
                    st.markdown(
                        f'<div class="source-box">'
                        f'<strong>{Path(src["source"]).name}</strong> (Page: {src["page"]})<br>'
                        f'{src["content"]}...'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

if prompt := st.chat_input("Ask a question about your documents..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            start = time.time()
            result = ask_question(prompt, st.session_state.session_id)
            elapsed = time.time() - start

        if "error" in result:
            response = f"Sorry, an error occurred: {result['error']}"
            st.error(response)
            st.session_state.messages.append({"role": "assistant", "content": response})
        else:
            answer = result["answer"]
            sources = result.get("sources", [])
            st.markdown(answer)
            st.caption(f"⏱️ {elapsed:.1f}s")

            if sources:
                with st.expander("📚 Sources"):
                    for src in sources:
                        st.markdown(
                            f'<div class="source-box">'
                            f'<strong>{Path(src["source"]).name}</strong> (Page: {src["page"]})<br>'
                            f'{src["content"]}...'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources,
            })
