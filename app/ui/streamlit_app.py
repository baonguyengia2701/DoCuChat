import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
import httpx
import time

API_BASE = "http://localhost:8000/api/v1"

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
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 12px;
        color: white;
        text-align: center;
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


def get_status():
    try:
        resp = httpx.get(f"{API_BASE}/status", timeout=10)
        return resp.json()
    except Exception:
        return None


def upload_file(file):
    try:
        resp = httpx.post(
            f"{API_BASE}/upload",
            files={"file": (file.name, file.getvalue(), file.type)},
            timeout=120,
        )
        data = resp.json()
        if resp.status_code != 200:
            return {"error": data.get("detail", f"Upload failed (status {resp.status_code})")}
        return data
    except Exception as e:
        return {"error": str(e)}


def ask_question(question: str, session_id: str):
    try:
        resp = httpx.post(
            f"{API_BASE}/ask",
            json={"question": question, "session_id": session_id},
            timeout=120,
        )
        data = resp.json()
        if resp.status_code != 200:
            return {"error": data.get("detail", f"API error (status {resp.status_code})")}
        if "answer" not in data:
            return {"error": f"Unexpected response format: {data}"}
        return data
    except Exception as e:
        return {"error": str(e)}


# --- Sidebar ---
with st.sidebar:
    st.markdown("### 📄 DocuChat AI")
    st.markdown("---")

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
                    result = upload_file(file)
                    if "error" in result:
                        st.error(f"Failed: {file.name} — {result['error']}")
                    else:
                        st.success(f"✅ {file.name} — {result['chunks_created']} chunks")

    st.markdown("---")
    st.markdown("#### System Status")
    status = get_status()
    if status:
        col1, col2 = st.columns(2)
        col1.metric("Documents", status.get("total_documents", 0))
        col2.metric("Chunks", status.get("total_chunks", 0))

        status_label = status.get("status", "unknown")
        if status_label == "ready":
            st.success("System Ready")
        elif status_label == "no_documents":
            st.warning("No documents uploaded")
        else:
            st.error("System Error")
    else:
        st.error("Cannot connect to API server")
        st.info("Start the server: `uvicorn app.api.main:app`")

    st.markdown("---")
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        try:
            httpx.post(f"{API_BASE}/session/{st.session_state.session_id}/clear", timeout=10)
        except Exception:
            pass
        st.rerun()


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
                        f'<strong>{src["source"]}</strong> (Page: {src["page"]})<br>'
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
                            f'<strong>{src["source"]}</strong> (Page: {src["page"]})<br>'
                            f'{src["content"]}...'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources,
            })
