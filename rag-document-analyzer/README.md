# 🔍 RAG Document Analyzer

A production-ready **Retrieval-Augmented Generation (RAG)** system for analyzing documents using **FastAPI**, **Streamlit**, **FAISS**, and **Groq LLM**.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     STREAMLIT UI                        │
│         (Upload · Chat · Source Citations)              │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP REST
┌──────────────────────▼──────────────────────────────────┐
│                   FASTAPI BACKEND                       │
│    /upload  /query  /sessions  /health                  │
└──────┬───────────────────────────────────┬──────────────┘
       │                                   │
┌──────▼──────────┐               ┌────────▼───────────┐
│  RAG ENGINE     │               │   GROQ LLM API     │
│                 │               │  llama-3.1-8b etc  │
│ • Doc Loading   │               └────────────────────┘
│ • Chunking      │
│ • Embeddings    │  ← sentence-transformers (local)
│ • FAISS Index   │
└─────────────────┘
```

---

## 📁 Project Structure

```
rag-document-analyzer/
├── backend/
│   ├── main.py          # FastAPI app, routes
│   └── rag_engine.py    # RAG pipeline (load → chunk → embed → query)
├── frontend/
│   └── app.py           # Streamlit UI
├── uploads/             # Temp uploaded files
├── requirements.txt
├── .env.example
├── start.sh             # One-command startup
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone / Navigate to project
```bash
cd rag-document-analyzer
```

### 2. Create virtual environment
```bash
python3 -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set your Groq API Key
```bash
cp .env.example .env
# Edit .env and add your key:
# GROQ_API_KEY=gsk_your_key_here
```
Get your free API key at: https://console.groq.com

### 5. Start services

**Option A — One command:**
```bash
chmod +x start.sh && ./start.sh
```

**Option B — Manual (two terminals):**
```bash
# Terminal 1: Backend
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Frontend
cd frontend
streamlit run app.py --server.port 8501
```

### 6. Open in browser
- **UI**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs

---

## 🔧 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/upload` | Upload & index a document |
| `POST` | `/query` | Ask a question |
| `GET` | `/sessions/{id}` | Get session info |
| `DELETE` | `/sessions/{id}` | Delete session |
| `GET` | `/sessions` | List all sessions |

### Upload a document (curl)
```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@document.pdf" \
  -F "groq_api_key=gsk_your_key"
```

### Query a document (curl)
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"session_id": "your-session-id", "question": "What is the main topic?"}'
```

---

## 🧠 Tech Stack

| Component | Technology |
|-----------|-----------|
| **LLM** | Groq API (Llama 3.1, Mixtral, Gemma) |
| **Embeddings** | `all-MiniLM-L6-v2` (local, free) |
| **Vector Store** | FAISS (in-memory) |
| **Backend** | FastAPI + Uvicorn |
| **Frontend** | Streamlit |
| **Doc Processing** | LangChain (PyPDF, Docx2txt, CSV) |

---

## 📄 Supported File Types

| Format | Library |
|--------|---------|
| PDF | `pypdf` via LangChain |
| DOCX | `python-docx` via LangChain |
| TXT | Built-in TextLoader |
| CSV | LangChain CSVLoader |

---

## ⚙️ Configuration

You can tune these in `rag_engine.py`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `chunk_size` | 1000 | Characters per chunk |
| `chunk_overlap` | 150 | Overlap between chunks |
| `top_k` | 5 | Chunks retrieved per query |
| `temperature` | 0.2 | LLM creativity (0=factual) |
| `model_name` | `llama-3.1-8b-instant` | Groq model |

---

## 🔒 Notes

- API keys are passed per-request (not stored permanently)
- Sessions are in-memory; they reset on backend restart
- FAISS index is rebuilt per session (not persisted to disk)
- For persistent storage, swap FAISS for ChromaDB or Pinecone
