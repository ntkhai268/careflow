# CareFlow RAG Inference Worker (GPU / CPU)

Dedicated FastAPI microservice providing `POST /embed` (`BAAI/bge-m3`) and `POST /rerank` (`BAAI/bge-reranker-v2-m3`) for CareFlow Clinical RAG v2.

## Quick Start on Cloud GPU (RunPod / Vast.ai)

```bash
cd careflow-rag-inference
docker compose -f docker-compose.rag-gpu.yml up -d --build
```

## Quick Local CPU Test

```bash
cd careflow-rag-inference
pip install -r requirements.txt
RAG_LAZY_LOAD=true uvicorn app.main:app --host 0.0.0.0 --port 8096
```

## Health Check

```bash
curl http://localhost:8096/health
```
