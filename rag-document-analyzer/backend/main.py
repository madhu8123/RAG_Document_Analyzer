import os
import uuid
import shutil
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from rag_engine import RAGEngine

load_dotenv()

app = FastAPI(
    title="RAG Document Analyzer API",
    description="Upload documents and query them using Groq LLM + FAISS vector store",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# In-memory session store: session_id -> RAGEngine
sessions: dict[str, RAGEngine] = {}


# ---------- Schemas ----------

class QueryRequest(BaseModel):
    session_id: str
    question: str
    top_k: Optional[int] = 5


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]
    session_id: str


class SessionInfo(BaseModel):
    session_id: str
    document_name: str
    chunk_count: int
    message: str


class DeleteResponse(BaseModel):
    message: str


# ---------- Routes ----------

@app.get("/")
def root():
    return {"status": "running", "message": "RAG Document Analyzer API is live"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload", response_model=SessionInfo)
async def upload_document(
    file: UploadFile = File(...),
    groq_api_key: str = Form(...)
):
    """
    Upload a document (PDF, DOCX, TXT, CSV) and index it into a FAISS vector store.
    Returns a session_id to use for subsequent queries.
    """
    allowed_types = {
        "application/pdf": ".pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
        "text/plain": ".txt",
        "text/csv": ".csv",
    }

    # Accept by extension if content_type is generic
    ext = Path(file.filename).suffix.lower()
    allowed_extensions = {".pdf", ".docx", ".txt", ".csv"}
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: PDF, DOCX, TXT, CSV"
        )

    session_id = str(uuid.uuid4())
    save_path = UPLOAD_DIR / f"{session_id}{ext}"

    # Save file
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Build RAG engine
    try:
        engine = RAGEngine(groq_api_key=groq_api_key)
        chunk_count = engine.ingest_document(str(save_path), file.filename)
        sessions[session_id] = engine
    except Exception as e:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")

    return SessionInfo(
        session_id=session_id,
        document_name=file.filename,
        chunk_count=chunk_count,
        message="Document indexed successfully. You can now query it."
    )


@app.post("/query", response_model=QueryResponse)
async def query_document(request: QueryRequest):
    """
    Query the indexed document using natural language.
    """
    engine = sessions.get(request.session_id)
    if not engine:
        raise HTTPException(
            status_code=404,
            detail="Session not found. Please upload a document first."
        )

    try:
        answer, sources = engine.query(request.question, top_k=request.top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")

    return QueryResponse(
        answer=answer,
        sources=sources,
        session_id=request.session_id
    )


@app.get("/sessions/{session_id}")
def get_session_info(session_id: str):
    engine = sessions.get(session_id)
    if not engine:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "session_id": session_id,
        "document_name": engine.document_name,
        "chunk_count": engine.chunk_count,
        "model": engine.model_name,
    }


@app.delete("/sessions/{session_id}", response_model=DeleteResponse)
def delete_session(session_id: str):
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    del sessions[session_id]

    # Remove uploaded file
    for ext in [".pdf", ".docx", ".txt", ".csv"]:
        p = UPLOAD_DIR / f"{session_id}{ext}"
        p.unlink(missing_ok=True)

    return DeleteResponse(message=f"Session {session_id} deleted successfully")


@app.get("/sessions")
def list_sessions():
    result = []
    for sid, engine in sessions.items():
        result.append({
            "session_id": sid,
            "document_name": engine.document_name,
            "chunk_count": engine.chunk_count,
        })
    return {"sessions": result, "total": len(result)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
