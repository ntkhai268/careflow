#!/usr/bin/env bash
# ==============================================================================
# CareFlow — Script Khởi Chạy Backend Đánh Giá RAG (careflow-rag-eval-service)
# Port: 8095 (FastAPI / Uvicorn)
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
SERVICE_DIR="$ROOT_DIR/careflow-rag-eval-service"
VENV_PYTHON="$ROOT_DIR/.venv/bin/python"
PORT="${RAG_EVAL_PORT:-8095}"

echo "======================================================================"
echo "Khởi chạy CareFlow RAG Evaluation Service (Port: $PORT)"
echo "======================================================================"

if [ ! -f "$VENV_PYTHON" ]; then
    echo "Lỗi: Không tìm thấy môi trường Python tại $VENV_PYTHON"
    exit 1
fi

export PYTHONPATH="$SERVICE_DIR"
cd "$SERVICE_DIR"

exec "$VENV_PYTHON" -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT" --reload
