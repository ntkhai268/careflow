import re
import psycopg2
import psycopg2.extras
from typing import List
from app.config import settings
from app.core.exceptions import RagServiceUnavailableError
from app.models.dataset import RetrievedChunk

STOPWORDS_VI = {
    "bệnh", "nhân", "nam", "nữ", "tuổi", "theo", "phác", "đồ", "bộ", "tế", "byt",
    "cần", "nào", "và", "có", "với", "cho", "khi", "để", "hoặc", "các", "nhóm",
    "thuốc", "điều", "trị", "chẩn", "đoán", "đánh", "giá", "đề", "xuất", "hướng", "dẫn",
    "mức", "độ", "lần", "ngày", "phút", "năm", "sau", "hiện", "đang", "dùng", "kê",
    "viêm", "phổi", "mắc", "phải", "cộng", "đồng", "người", "lớn", "đái", "tháo", "đường",
    "típ", "tăng", "huyết", "tương", "tác", "chống", "chỉ", "định", "phối", "hợp", "đầu", "tay",
    "kháng", "sinh", "phân", "tích", "chế", "kiến", "thời", "bác", "xử", "trí", "quyết", "bảng", "mục"
}


class ClinicalRetriever:
    """
    Truy xuất trực tiếp từ PostgreSQL pgvector (careflow_ai).
    Fail-fast nghiêm ngặt: tuyệt đối không fallback sang dữ liệu Golden Dataset mẫu.
    """

    def __init__(self):
        self.db_config = {
            "host": settings.DB_HOST,
            "port": settings.DB_PORT,
            "dbname": settings.DB_NAME,
            "user": settings.DB_USER,
            "password": settings.DB_PASSWORD,
            "connect_timeout": 3,
        }
        self.last_retrieval_source: str = "NONE"

    def _connect_db(self):
        try:
            return psycopg2.connect(**self.db_config)
        except Exception as exc:
            self.last_retrieval_source = "UNAVAILABLE"
            raise RagServiceUnavailableError(
                f"PostgreSQL {self.db_config['host']}:{self.db_config['port']}/{self.db_config['dbname']} "
                f"không khả dụng: {exc}"
            ) from exc

    def _build_or_tsquery(self, query: str) -> str:
        tokens = [w for w in re.split(r"[^\w\-]+", query.lower()) if len(w) >= 3 and w not in STOPWORDS_VI]
        if not tokens:
            tokens = [w for w in re.split(r"\W+", query.lower()) if len(w) >= 2]
        unique_tokens = list(dict.fromkeys(tokens))[:15]
        return " | ".join(unique_tokens) if unique_tokens else "viem | phoi"

    def retrieve_top_k(self, query: str, specialty: str, k: int = 5) -> List[RetrievedChunk]:
        """
        Truy xuất Top-K chunks trực tiếp từ PostgreSQL careflow_ai (cổng 5433).
        Raise RagServiceUnavailableError nếu không kết nối hoặc truy vấn thất bại.
        Trả về [] nếu CSDL online nhưng không có dòng khớp (không bịa chunk mẫu).
        """
        conn = self._connect_db()
        try:
            ts_expr = self._build_or_tsquery(query)
            with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
                sql = """
                    SELECT c.id,
                           c.section_title AS section,
                           c.content,
                           d.code AS doc_code,
                           ((ts_rank_cd(c.tsv_content, to_tsquery('simple', %s)) +
                             ts_rank_cd(to_tsvector('simple', coalesce(c.section_title, '')), to_tsquery('simple', %s)) * 10.0) *
                            CASE
                              WHEN c.section_title ILIKE 'HƯỚNG DẪN CHẨN ĐOÁN%%'
                                OR c.content ILIKE '%%DANH MỤC TỪ VIẾT TẮT%%'
                                OR c.content ILIKE '%%BẢNG CHỮ VIẾT TẮT%%' THEN 0.05
                              ELSE 1.0
                            END) AS rank_score
                    FROM clinical_guideline_chunks c
                    JOIN clinical_guideline_documents d ON d.id = c.document_id
                    WHERE (%s = '' OR d.specialty = %s)
                      AND c.tsv_content @@ to_tsquery('simple', %s)
                    ORDER BY rank_score DESC
                    LIMIT %s;
                """
                cur.execute(sql, (ts_expr, ts_expr, specialty, specialty, ts_expr, k))
                rows = cur.fetchall()
                self.last_retrieval_source = "PGVECTOR_DB_5433"
                results: List[RetrievedChunk] = []
                for rank, row in enumerate(rows, start=1):
                    sec_label = row["section"] or "Phác đồ Bộ Y Tế"
                    if row.get("doc_code"):
                        sec_label = f"[{row['doc_code']}] {sec_label}"
                    results.append(
                        RetrievedChunk(
                            id=str(row["id"]),
                            section=sec_label,
                            content=row["content"],
                            rank=rank,
                            score=float(round(row["rank_score"] or 0.5, 4)),
                            is_relevant=True,
                        )
                    )
                return results
        except RagServiceUnavailableError:
            raise
        except Exception as exc:
            self.last_retrieval_source = "UNAVAILABLE"
            raise RagServiceUnavailableError(f"Truy vấn PostgreSQL pgvector thất bại: {exc}") from exc
        finally:
            conn.close()
