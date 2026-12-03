import psycopg2
import pytest

from app.core.exceptions import RagServiceUnavailableError
from app.core.hybrid_retriever import ClinicalRetriever


def test_retriever_fails_fast_when_db_unavailable(monkeypatch):
    def _fail_connect(**kwargs):
        raise psycopg2.OperationalError("connection refused")

    monkeypatch.setattr(psycopg2, "connect", _fail_connect)
    retriever = ClinicalRetriever()

    with pytest.raises(RagServiceUnavailableError):
        retriever.retrieve_top_k(
            query="Viêm phổi mắc phải cộng đồng CURB-65",
            specialty="HO_HAP",
            k=3,
        )
    assert retriever.last_retrieval_source == "UNAVAILABLE"


def test_retriever_returns_empty_without_fallback_when_no_rows(monkeypatch):
    class _EmptyCursor:
        def execute(self, sql, params):
            return None

        def fetchall(self):
            return []

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class _DummyConn:
        def cursor(self, cursor_factory=None):
            return _EmptyCursor()

        def close(self):
            return None

    monkeypatch.setattr(psycopg2, "connect", lambda **kwargs: _DummyConn())
    retriever = ClinicalRetriever()
    chunks = retriever.retrieve_top_k(query="Không khớp từ khóa nào", specialty="HO_HAP", k=3)

    assert chunks == []
    assert retriever.last_retrieval_source == "PGVECTOR_DB_5433"


def test_retriever_maps_pgvector_rows_cleanly(monkeypatch):
    class _RowCursor:
        def execute(self, sql, params):
            return None

        def fetchall(self):
            return [
                {
                    "id": "6ee62447-2b2f-5aca-8d16-47e74599385d",
                    "section": "3.2.1. Thang điểm CURB-65",
                    "content": "CURB-65 gồm 5 tiêu chí đánh giá mức độ nặng VPMPCĐ.",
                    "doc_code": "4815/QĐ-BYT",
                    "rank_score": 0.91234,
                }
            ]

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class _DummyConn:
        def cursor(self, cursor_factory=None):
            return _RowCursor()

        def close(self):
            return None

    monkeypatch.setattr(psycopg2, "connect", lambda **kwargs: _DummyConn())
    retriever = ClinicalRetriever()
    chunks = retriever.retrieve_top_k(query="CURB-65", specialty="HO_HAP", k=3)

    assert len(chunks) == 1
    assert chunks[0].rank == 1
    assert chunks[0].section == "[4815/QĐ-BYT] 3.2.1. Thang điểm CURB-65"
    assert chunks[0].score == 0.9123
    assert retriever.last_retrieval_source == "PGVECTOR_DB_5433"
