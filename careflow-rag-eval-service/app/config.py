import os
from pathlib import Path
from dotenv import load_dotenv

# Tìm và nạp .env từ project root và careflow-ai-service
root_dir = Path(__file__).resolve().parent.parent.parent
root_env = root_dir / ".env"
ai_service_env = root_dir / "careflow-ai-service" / ".env"

if root_env.exists():
    load_dotenv(root_env)
if ai_service_env.exists():
    load_dotenv(ai_service_env)

class Settings:
    SERVICE_NAME: str = "careflow-rag-eval-service"
    PORT: int = int(os.getenv("RAG_EVAL_PORT", "8095"))
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    RAG_JUDGE_PROVIDER: str = os.getenv("RAG_JUDGE_PROVIDER", "deepseek") # deepseek | openai | gemini | auto
    
    # Kết nối DB Vector PostgreSQL careflow_ai (port 5433 mặc định của Docker AI DB)
    DB_HOST: str = os.getenv("CAREFLOW_AI_DB_HOST", "127.0.0.1")
    DB_PORT: int = int(os.getenv("CAREFLOW_AI_DB_PORT", "5433"))
    DB_NAME: str = os.getenv("CAREFLOW_AI_DB_NAME", "careflow_ai")
    DB_USER: str = os.getenv("CAREFLOW_AI_DB_USER", "postgres")
    DB_PASSWORD: str = os.getenv("CAREFLOW_AI_DB_PASSWORD", "postgres")
    
    # URL careflow-ai-service REST API
    AI_SERVICE_URL: str = os.getenv("AI_SERVICE_URL", "http://127.0.0.1:8091")
    
    # Ngưỡng SLA lâm sàng
    SLA_FAITHFULNESS: float = 0.95
    SLA_ANSWER_RELEVANCE: float = 0.85
    SLA_CONTEXT_PRECISION: float = 0.80
    SLA_CONTEXT_RECALL: float = 0.90

settings = Settings()
