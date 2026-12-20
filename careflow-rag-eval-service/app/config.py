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


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    SERVICE_NAME: str = "careflow-rag-eval-service"
    PORT: int = int(os.getenv("RAG_EVAL_PORT", "8095"))

    # LLM Provider Keys & Default Models
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_API_KEY_FALLBACK: str = os.getenv("DEEPSEEK_API_KEY_FALLBACK", "")
    DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    # General Provider-Agnostic LLM Judge Configuration
    # Supported providers: deepseek | openai | gemini | openai_compatible | auto
    LLM_JUDGE_PROVIDER: str = (
        os.getenv("LLM_JUDGE_PROVIDER")
        or os.getenv("RAG_JUDGE_PROVIDER")
        or "deepseek"
    ).strip().lower()
    LLM_JUDGE_MODEL: str = os.getenv("LLM_JUDGE_MODEL", "deepseek-reasoner").strip()
    LLM_JUDGE_BASE_URL: str = os.getenv("LLM_JUDGE_BASE_URL", "").strip()
    LLM_JUDGE_API_KEY: str = os.getenv("LLM_JUDGE_API_KEY", "").strip()
    LLM_JUDGE_TIMEOUT_SECONDS: int = int(os.getenv("LLM_JUDGE_TIMEOUT_SECONDS", "90"))
    LLM_JUDGE_SUPPORTS_TEMPERATURE: str = os.getenv("LLM_JUDGE_SUPPORTS_TEMPERATURE", "auto").strip().lower()
    GEMINI_JUDGE_MAX_OUTPUT_TOKENS: int = int(os.getenv("GEMINI_JUDGE_MAX_OUTPUT_TOKENS", "8192"))
    RAGAS_EMBEDDING_MODEL: str = os.getenv("RAGAS_EMBEDDING_MODEL", "gemini-embedding-001")

    # Backward-compatible alias for legacy callers
    RAG_JUDGE_PROVIDER: str = LLM_JUDGE_PROVIDER

    # Kết nối DB Vector PostgreSQL careflow_ai (port 5433 mặc định của Docker AI DB)
    DB_HOST: str = os.getenv("CAREFLOW_AI_DB_HOST", "127.0.0.1")
    DB_PORT: int = int(os.getenv("CAREFLOW_AI_DB_PORT", "5433"))
    DB_NAME: str = os.getenv("CAREFLOW_AI_DB_NAME", "careflow_ai")
    DB_USER: str = os.getenv("CAREFLOW_AI_DB_USER", "careflow")
    DB_PASSWORD: str = os.getenv("CAREFLOW_AI_DB_PASSWORD", "careflow")

    # URL & Auth cho careflow-ai-service (cổng mặc định 8092) và identity-service (tùy chọn DPoP)
    AI_SERVICE_URL: str = os.getenv("AI_SERVICE_URL", "http://127.0.0.1:8092")
    AI_SERVICE_BEARER_TOKEN: str = (
        os.getenv("AI_SERVICE_BEARER_TOKEN")
        or os.getenv("RAG_EVAL_AUTH_TOKEN")
        or ""
    ).strip()
    AI_SERVICE_TIMEOUT_SECONDS: int = int(os.getenv("AI_SERVICE_TIMEOUT_SECONDS", "90"))
    IDENTITY_SERVICE_URL: str = os.getenv("IDENTITY_SERVICE_URL", "http://127.0.0.1:8081")
    IDENTITY_DPOP_ORIGIN: str = os.getenv("IDENTITY_DPOP_ORIGIN", "http://localhost:8091")
    IDENTITY_USERNAME: str = os.getenv("IDENTITY_USERNAME", "")
    IDENTITY_PASSWORD: str = os.getenv("IDENTITY_PASSWORD", "")

    # Strict Mode: No fallback data or synthetic verdicts in benchmark mode
    STRICT_NO_FALLBACK: bool = _env_bool("STRICT_NO_FALLBACK", True)

    # Ngưỡng nội bộ của bộ đánh giá
    SLA_FAITHFULNESS: float = 0.95
    SLA_ANSWER_RELEVANCE: float = 0.85
    SLA_CONTEXT_PRECISION: float = 0.80
    SLA_CONTEXT_RECALL: float = 0.90


settings = Settings()
