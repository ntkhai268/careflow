"""Custom exceptions for strict fail-fast Clinical RAG v2 evaluation."""


class RagServiceUnavailableError(RuntimeError):
    """Raised when PostgreSQL, careflow-ai-service, or the configured LLM Judge is unavailable."""


class EvalConfigurationError(ValueError):
    """Raised when evaluation dataset, annotations, or auth configuration is invalid."""
