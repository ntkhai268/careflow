from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.eval_routes import router as eval_router

app = FastAPI(
    title="CareFlow Clinical RAG Evaluation Service",
    description="Automated evaluation backend for Clinical RAG using RAGAs methodology (Faithfulness, Relevance, Precision, Recall).",
    version="1.0.0"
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

@app.get("/health")
def health_check():
    return {
        "status": "UP",
        "service": settings.SERVICE_NAME,
        "version": "1.0.0"
    }
