"""
RAG Document Analyzer — Streamlit Frontend
"""

import streamlit as st
import requests
import time
from pathlib import Path

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="RAG Document Analyzer",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Constants ─────────────────────────────────────────────────────────────────
API_BASE = "http://localhost:8000"
ALLOWED_TYPES = ["pdf", "docx", "txt", "csv"]

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');

/* Root variables */
:root {
    --bg: #0d0f14;
    --surface: #151820;
    --surface2: #1c2030;
    --border: #252a3a;
    --accent: #4f8ef7;
    --accent2: #7c3aed;
    --success: #10b981;
    --warning: #f59e0b;
    --text: #e2e8f0;
    --muted: #64748b;
    --radius: 12px;
}

/* Global */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    background-color: var(--bg);
    color: var(--text);
}

/* Hide Streamlit branding */
#MainMenu, footer, header { visibility: hidden; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: var(--surface);
    border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] .stMarkdown h1,
section[data-testid="stSidebar"] .stMarkdown h2,
section[data-testid="stSidebar"] .stMarkdown h3 {
    font-family: 'Space Mono', monospace;
    color: var(--accent);
}

/* Header */
.app-header {
    background: linear-gradient(135deg, #0d0f14 0%, #151820 50%, #1a1f35 100%);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 2rem 2.5rem;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
}
.app-header::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -10%;
    width: 400px;
    height: 400px;
    background: radial-gradient(circle, rgba(79,142,247,0.08) 0%, transparent 70%);
    border-radius: 50%;
}
.app-title {
    font-family: 'Space Mono', monospace;
    font-size: 2rem;
    font-weight: 700;
    background: linear-gradient(135deg, #4f8ef7, #7c3aed);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
}
.app-subtitle {
    color: var(--muted);
    font-size: 0.95rem;
    margin-top: 0.5rem;
}

/* Cards */
.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.5rem;
    margin-bottom: 1rem;
}
.card-accent {
    border-left: 3px solid var(--accent);
}

/* Chat messages */
.msg-user {
    background: linear-gradient(135deg, #1e2440, #1a1f35);
    border: 1px solid #2d3561;
    border-radius: 12px 12px 4px 12px;
    padding: 1rem 1.25rem;
    margin: 0.75rem 0;
}
.msg-assistant {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 12px 12px 12px 4px;
    padding: 1rem 1.25rem;
    margin: 0.75rem 0;
}
.msg-label {
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 0.5rem;
}
.label-user { color: var(--accent); }
.label-assistant { color: var(--success); }

/* Source chips */
.source-chip {
    display: inline-block;
    background: #1c2030;
    border: 1px solid #252a3a;
    border-radius: 6px;
    padding: 0.2rem 0.6rem;
    font-size: 0.75rem;
    font-family: 'Space Mono', monospace;
    color: var(--muted);
    margin: 0.2rem;
}

/* Status badges */
.badge {
    display: inline-block;
    padding: 0.2rem 0.7rem;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    font-family: 'Space Mono', monospace;
}
.badge-success { background: rgba(16,185,129,0.15); color: var(--success); border: 1px solid rgba(16,185,129,0.3); }
.badge-info { background: rgba(79,142,247,0.15); color: var(--accent); border: 1px solid rgba(79,142,247,0.3); }
.badge-warning { background: rgba(245,158,11,0.15); color: var(--warning); border: 1px solid rgba(245,158,11,0.3); }

/* Metrics row */
.metric-box {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1rem;
    text-align: center;
}
.metric-value {
    font-family: 'Space Mono', monospace;
    font-size: 1.8rem;
    font-weight: 700;
    color: var(--accent);
}
.metric-label {
    font-size: 0.75rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

/* Inputs */
.stTextInput input, .stTextArea textarea {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    border-radius: 8px !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(79,142,247,0.2) !important;
}

/* Buttons */
.stButton button {
    background: linear-gradient(135deg, var(--accent), var(--accent2)) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-family: 'DM Sans', sans-serif !important;
    transition: opacity 0.2s !important;
}
.stButton button:hover { opacity: 0.85 !important; }

/* Divider */
hr { border-color: var(--border) !important; }

/* Expander */
.streamlit-expanderHeader {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--muted) !important;
    font-family: 'Space Mono', monospace !important;
    font-size: 0.8rem !important;
}
</style>
""", unsafe_allow_html=True)

# ── Session State ─────────────────────────────────────────────────────────────
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "doc_name" not in st.session_state:
    st.session_state.doc_name = None
if "chunk_count" not in st.session_state:
    st.session_state.chunk_count = 0
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "groq_key" not in st.session_state:
    st.session_state.groq_key = ""
if "total_queries" not in st.session_state:
    st.session_state.total_queries = 0


# ── Helper functions ──────────────────────────────────────────────────────────
def check_api():
    try:
        r = requests.get(f"{API_BASE}/health", timeout=3)
        return r.status_code == 200
    except Exception:
        return False


def upload_document(file, api_key: str):
    files = {"file": (file.name, file.getvalue(), file.type or "application/octet-stream")}
    data = {"groq_api_key": api_key}
    r = requests.post(f"{API_BASE}/upload", files=files, data=data, timeout=120)
    r.raise_for_status()
    return r.json()


def query_document(session_id: str, question: str, top_k: int = 5):
    payload = {"session_id": session_id, "question": question, "top_k": top_k}
    r = requests.post(f"{API_BASE}/query", json=payload, timeout=60)
    r.raise_for_status()
    return r.json()


def delete_session(session_id: str):
    r = requests.delete(f"{API_BASE}/sessions/{session_id}", timeout=10)
    return r.status_code == 200


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Configuration")

    # API status
    api_ok = check_api()
    if api_ok:
        st.markdown('<span class="badge badge-success">● API Connected</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="badge badge-warning">● API Offline</span>', unsafe_allow_html=True)
        st.warning("Start the FastAPI backend:\n```\nuvicorn main:app --reload\n```")

    st.markdown("---")

    # Groq API Key
    st.markdown("### 🔑 Groq API Key")
    groq_key = st.text_input(
        "Enter your Groq API Key",
        type="password",
        placeholder="gsk_...",
        value=st.session_state.groq_key,
        key="groq_input"
    )
    if groq_key:
        st.session_state.groq_key = groq_key
        st.markdown('<span class="badge badge-success">Key set ✓</span>', unsafe_allow_html=True)

    st.markdown("---")

    # Model selection
    st.markdown("### 🤖 Model")
    model = st.selectbox(
        "Groq Model",
        ["llama-3.1-8b-instant", "llama-3.1-70b-versatile", "mixtral-8x7b-32768", "gemma2-9b-it"],
        index=0
    )

    # Retrieval settings
    st.markdown("### 🎛️ Retrieval")
    top_k = st.slider("Top-K Chunks", min_value=1, max_value=10, value=5)

    st.markdown("---")

    # Document info
    if st.session_state.session_id:
        st.markdown("### 📄 Active Document")
        st.markdown(f"""
        <div class="card card-accent">
            <div style="font-weight:600; margin-bottom:0.3rem;">{st.session_state.doc_name}</div>
            <div class="metric-label">Chunks indexed: <strong style="color:var(--accent)">{st.session_state.chunk_count}</strong></div>
            <div class="metric-label">Queries: <strong style="color:var(--accent)">{st.session_state.total_queries}</strong></div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("🗑️ Clear Document"):
            if delete_session(st.session_state.session_id):
                st.session_state.session_id = None
                st.session_state.doc_name = None
                st.session_state.chunk_count = 0
                st.session_state.chat_history = []
                st.session_state.total_queries = 0
                st.success("Document cleared.")
                st.rerun()

    if st.session_state.chat_history:
        if st.button("🧹 Clear Chat"):
            st.session_state.chat_history = []
            st.rerun()


# ── Main Area ─────────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
    <p class="app-title">🔍 RAG Document Analyzer</p>
    <p class="app-subtitle">Upload any document · Ask questions · Get AI-powered answers with source citations</p>
</div>
""", unsafe_allow_html=True)

# ── Upload Section ────────────────────────────────────────────────────────────
if not st.session_state.session_id:
    st.markdown("### 📂 Upload Document")
    col1, col2 = st.columns([2, 1])

    with col1:
        uploaded_file = st.file_uploader(
            "Choose a file to analyze",
            type=ALLOWED_TYPES,
            help="Supported: PDF, DOCX, TXT, CSV"
        )

    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        if uploaded_file and st.session_state.groq_key:
            if st.button("⚡ Analyze Document", use_container_width=True):
                if not api_ok:
                    st.error("FastAPI backend is not running. Please start it first.")
                else:
                    with st.spinner("Processing document... this may take a moment."):
                        try:
                            result = upload_document(uploaded_file, st.session_state.groq_key)
                            st.session_state.session_id = result["session_id"]
                            st.session_state.doc_name = result["document_name"]
                            st.session_state.chunk_count = result["chunk_count"]
                            st.success(f"✅ Document indexed! {result['chunk_count']} chunks created.")
                            time.sleep(0.5)
                            st.rerun()
                        except requests.HTTPError as e:
                            st.error(f"Upload failed: {e.response.text}")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
        elif not st.session_state.groq_key:
            st.warning("⬅️ Enter your Groq API key in the sidebar")
        else:
            st.info("Upload a file to continue")

    # Feature highlights
    st.markdown("---")
    c1, c2, c3, c4 = st.columns(4)
    features = [
        ("📑", "PDF", "Full text extraction from PDFs"),
        ("📝", "DOCX", "Word document support"),
        ("📊", "CSV", "Spreadsheet data analysis"),
        ("📃", "TXT", "Plain text files"),
    ]
    for col, (icon, fmt, desc) in zip([c1, c2, c3, c4], features):
        col.markdown(f"""
        <div class="metric-box">
            <div style="font-size:1.5rem">{icon}</div>
            <div class="metric-value" style="font-size:1rem">{fmt}</div>
            <div class="metric-label">{desc}</div>
        </div>
        """, unsafe_allow_html=True)

# ── Chat Interface ────────────────────────────────────────────────────────────
else:
    # Stats row
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f'<div class="metric-box"><div class="metric-value">{st.session_state.chunk_count}</div><div class="metric-label">Chunks Indexed</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="metric-box"><div class="metric-value">{st.session_state.total_queries}</div><div class="metric-label">Queries Made</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="metric-box"><div class="metric-value">{top_k}</div><div class="metric-label">Top-K Retrieval</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Suggested questions
    if not st.session_state.chat_history:
        st.markdown("#### 💡 Try asking...")
        sq_cols = st.columns(3)
        suggestions = [
            "Summarize this document",
            "What are the key findings?",
            "What are the main topics?",
            "List important dates or numbers",
            "What conclusions are drawn?",
            "Who are the key people mentioned?",
        ]
        for i, suggestion in enumerate(suggestions):
            with sq_cols[i % 3]:
                if st.button(suggestion, key=f"sug_{i}", use_container_width=True):
                    st.session_state._pending_question = suggestion
                    st.rerun()

    # Chat history display
    st.markdown("### 💬 Conversation")
    for msg in st.session_state.chat_history:
        if msg["role"] == "user":
            st.markdown(f"""
            <div class="msg-user">
                <div class="msg-label label-user">YOU</div>
                {msg['content']}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="msg-assistant">
                <div class="msg-label label-assistant">ANALYST</div>
                {msg['content']}
            </div>
            """, unsafe_allow_html=True)
            # Show sources
            if msg.get("sources"):
                with st.expander(f"📎 {len(msg['sources'])} source(s) retrieved", expanded=False):
                    for i, src in enumerate(msg["sources"]):
                        page_info = f"Page {src['page']}" if src['page'] != 'N/A' else "Chunk"
                        st.markdown(f"""
                        <div class="card" style="margin-bottom:0.5rem">
                            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem">
                                <span class="badge badge-info">Source {i+1}</span>
                                <span class="source-chip">{page_info}</span>
                            </div>
                            <div style="font-size:0.85rem; color:#94a3b8; font-style:italic">"{src['snippet']}..."</div>
                        </div>
                        """, unsafe_allow_html=True)

    # Query input
    st.markdown("---")

    # Handle pre-filled question from suggestion buttons
    default_q = st.session_state.pop("_pending_question", "")

    col_input, col_btn = st.columns([5, 1])
    with col_input:
        question = st.text_input(
            "Ask a question about the document",
            value=default_q,
            placeholder="e.g. What is the main conclusion of this document?",
            label_visibility="collapsed",
            key="question_input"
        )
    with col_btn:
        ask_clicked = st.button("Ask →", use_container_width=True)

    if (ask_clicked or default_q) and question.strip():
        if not api_ok:
            st.error("Backend is not connected.")
        else:
            st.session_state.chat_history.append({"role": "user", "content": question})

            with st.spinner("Searching document and generating answer..."):
                try:
                    result = query_document(st.session_state.session_id, question, top_k)
                    answer = result["answer"]
                    sources = result.get("sources", [])
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                    })
                    st.session_state.total_queries += 1
                    st.rerun()
                except requests.HTTPError as e:
                    st.error(f"Query failed: {e.response.text}")
                except Exception as e:
                    st.error(f"Error: {str(e)}")
