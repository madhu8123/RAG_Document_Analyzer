#!/bin/bash

# RAG Document Analyzer — Startup Script

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║     RAG Document Analyzer Startup        ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# Check Python
if ! command -v python3 &>/dev/null; then
  echo "❌ Python3 not found. Please install Python 3.9+"
  exit 1
fi

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r "$PROJECT_DIR/requirements.txt" -q
echo "✅ Dependencies installed."
echo ""

# Start FastAPI backend in background
echo "🚀 Starting FastAPI backend on http://localhost:8000 ..."
cd "$PROJECT_DIR/backend"
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo "   Backend PID: $BACKEND_PID"

# Wait for backend to start
sleep 3

# Start Streamlit frontend
echo ""
echo "🌐 Starting Streamlit UI on http://localhost:8501 ..."
cd "$PROJECT_DIR/frontend"
streamlit run app.py --server.port 8501 --server.headless true &
FRONTEND_PID=$!
echo "   Frontend PID: $FRONTEND_PID"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║  ✅ Both services are running!           ║"
echo "║                                          ║"
echo "║  🌐 UI:  http://localhost:8501           ║"
echo "║  🔧 API: http://localhost:8000           ║"
echo "║  📖 Docs: http://localhost:8000/docs     ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "Press Ctrl+C to stop both services."

# Wait and cleanup on exit
trap "echo ''; echo 'Stopping services...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo 'Done.'" SIGINT SIGTERM
wait
