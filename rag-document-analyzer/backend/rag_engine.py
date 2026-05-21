"""
RAG Engine
----------
Handles document loading, chunking, embedding (sentence-transformers),
FAISS indexing, and Groq LLM querying.
"""

import os
import re
from pathlib import Path
from typing import Optional

# Document loaders
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader, CSVLoader

# Text splitter
from langchain.text_splitter import RecursiveCharacterTextSplitter

# Embeddings — using HuggingFace sentence-transformers (free, local)
from langchain_community.embeddings import HuggingFaceEmbeddings

# Vector store
from langchain_community.vectorstores import FAISS

# LLM
from langchain_groq import ChatGroq

# Chain
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate


SYSTEM_PROMPT_TEMPLATE = """You are an expert document analyst. Use the following retrieved context from the document to answer the question accurately and concisely.

If the answer is not found in the context, say: "I couldn't find relevant information in the document to answer this question."

Always be factual, cite specific details from the context when possible, and keep your answer clear and structured.

Context:
{context}

Question: {question}

Answer:"""


class RAGEngine:
    def __init__(self, groq_api_key: str, model_name: str = "llama-3.1-8b-instant"):
        self.groq_api_key = groq_api_key
        self.model_name = model_name
        self.document_name: str = ""
        self.chunk_count: int = 0
        self.vectorstore: Optional[FAISS] = None
        self.qa_chain = None

        # Embedding model (runs locally, no API key needed)
        self.embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )

        # Groq LLM
        self.llm = ChatGroq(
            groq_api_key=groq_api_key,
            model_name=model_name,
            temperature=0.2,
            max_tokens=1024,
        )

    # ------------------------------------------------------------------
    # Document Loading
    # ------------------------------------------------------------------

    def _load_document(self, file_path: str) -> list:
        ext = Path(file_path).suffix.lower()
        loaders = {
            ".pdf": PyPDFLoader,
            ".docx": Docx2txtLoader,
            ".txt": TextLoader,
            ".csv": CSVLoader,
        }
        loader_cls = loaders.get(ext)
        if not loader_cls:
            raise ValueError(f"Unsupported file type: {ext}")

        if ext == ".txt":
            loader = loader_cls(file_path, encoding="utf-8")
        else:
            loader = loader_cls(file_path)

        return loader.load()

    # ------------------------------------------------------------------
    # Ingestion Pipeline
    # ------------------------------------------------------------------

    def ingest_document(self, file_path: str, original_name: str) -> int:
        """Load, chunk, embed and index a document. Returns chunk count."""
        self.document_name = original_name

        # 1. Load
        docs = self._load_document(file_path)

        # 2. Split
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=150,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        chunks = splitter.split_documents(docs)
        self.chunk_count = len(chunks)

        if not chunks:
            raise ValueError("Document appears to be empty or could not be parsed.")

        # 3. Embed + Index
        self.vectorstore = FAISS.from_documents(chunks, self.embeddings)

        # 4. Build QA chain
        prompt = PromptTemplate(
            template=SYSTEM_PROMPT_TEMPLATE,
            input_variables=["context", "question"],
        )

        self.qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=self.vectorstore.as_retriever(
                search_type="similarity",
                search_kwargs={"k": 5},
            ),
            return_source_documents=True,
            chain_type_kwargs={"prompt": prompt},
        )

        return self.chunk_count

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def query(self, question: str, top_k: int = 5) -> tuple[str, list[dict]]:
        """Run a question against the indexed document."""
        if not self.qa_chain:
            raise RuntimeError("No document indexed. Call ingest_document() first.")

        # Update retriever k dynamically
        self.qa_chain.retriever.search_kwargs["k"] = top_k

        result = self.qa_chain.invoke({"query": question})

        answer = result.get("result", "No answer generated.")

        # Format sources
        sources = []
        seen = set()
        for doc in result.get("source_documents", []):
            meta = doc.metadata
            page = meta.get("page", meta.get("row", "N/A"))
            snippet = doc.page_content[:300].strip()
            key = (page, snippet[:80])
            if key not in seen:
                seen.add(key)
                sources.append({
                    "page": page,
                    "snippet": snippet,
                    "source": meta.get("source", self.document_name),
                })

        return answer, sources

    # ------------------------------------------------------------------
    # Similarity Search (direct, no LLM)
    # ------------------------------------------------------------------

    def similarity_search(self, query: str, k: int = 5) -> list[dict]:
        """Return top-k relevant chunks without LLM generation."""
        if not self.vectorstore:
            raise RuntimeError("No document indexed.")

        docs_and_scores = self.vectorstore.similarity_search_with_score(query, k=k)
        results = []
        for doc, score in docs_and_scores:
            results.append({
                "content": doc.page_content,
                "score": round(float(score), 4),
                "page": doc.metadata.get("page", "N/A"),
                "source": doc.metadata.get("source", self.document_name),
            })
        return results
