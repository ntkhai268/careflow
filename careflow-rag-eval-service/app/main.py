from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.ares_routes import router as ares_router
from app.api.eval_routes import router as eval_router
from app.api.eval_v2_routes import router as eval_v2_router
from app.config import settings

app = FastAPI(
    title="CareFlow Clinical RAG Evaluation Service",
    description="Automated evaluation backend for Clinical RAG v2 (Live Java Ablation V0-V6, Medical Safety Metrics, Stanford ARES PPI + Hard Negative Audit).",
    version="2.0.0",
)

# Cấu hình CORS mở rộng cho Dashboard Web và file HTML standalone
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(eval_router)
app.include_router(eval_v2_router)
app.include_router(ares_router)


@app.get("/health")
def health_check():
    return {
        "status": "UP",
        "service": settings.SERVICE_NAME,
        "version": "2.0.0",
        "strict_no_fallback": settings.STRICT_NO_FALLBACK,
        "judge_provider": settings.LLM_JUDGE_PROVIDER,
        "judge_model": settings.LLM_JUDGE_MODEL,
    }
