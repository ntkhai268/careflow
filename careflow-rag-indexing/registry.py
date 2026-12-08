"""Configuration, domain models, and 12-protocol registry for CareFlow RAG v2."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parent

MARKDOWN_V2_DIR = REPO_ROOT / "docs" / "rag-docs" / "treatment-protocol" / "markdown_v2"
DDI_CSV_PATH = REPO_ROOT / "docs" / "rag-docs" / "ddi" / "ddi_contraindicated.csv"
ALLERGY_JSON_PATH = REPO_ROOT / "docs" / "rag-docs" / "drug-formulary" / "allergy_cross_reactivity.json"
ICD10_CSV_PATH = REPO_ROOT / "docs" / "rag-docs" / "icd10" / "icd10_dictionary.csv"

SCHEMA_SQL_PATH = (
    REPO_ROOT
    / "careflow-ai-service"
    / "src"
    / "main"
    / "resources"
    / "db"
    / "rag-migration"
    / "V1__clinical_rag_v2_schema.sql"
)
AUDIT_REPORT_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "rag_v2_ingest_audit_report.json"
)

CACHE_DIR = PACKAGE_DIR / ".cache"
EMBED_CACHE_PATH = CACHE_DIR / "bge_m3_embeddings.npz"
AI_PREFIX_CACHE_PATH = CACHE_DIR / "ai_prefix_cache.json"

CAREFLOW_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")

PARENT_MIN_TOKENS = 650
PARENT_MAX_TOKENS = 900
CHILD_TARGET_MIN = 220
CHILD_TARGET_MAX = 350
CHILD_OVERLAP_TOKENS = 60
CHILD_MIN_MERGE_TOKENS = 150

EMBED_MODEL_NAME = "BAAI/bge-m3"
EMBED_DIMENSION = 1024


@dataclass(frozen=True)
class ProtocolSpec:
    #Protocol = phác đồ điều trị
    filename: str
    code: str
    title: str
    issuer: str
    published_year: int
    specialty: str
    source_url: str
    default_icd10: List[str]


@dataclass
class ContentBlock:
    kind: str  # "text" | "table"
    text: str
    heading_path: Dict[int, str]
    group_key: str
    has_flowchart: bool = False


@dataclass
class ChildChunkRecord:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    parent_chunk_id: uuid.UUID
    section_title: str
    content: str
    parent_content: str
    embedding_content: str
    content_unaccent: str
    metadata: Dict[str, Any] = field(default_factory=dict)


PROTOCOL_REGISTRY: List[ProtocolSpec] = [
    ProtocolSpec(
        filename="4815_QD_BYT_viem_phoi_cong_dong.md",
        code="4815/QĐ-BYT",
        title="Hướng dẫn chẩn đoán và điều trị viêm phổi mắc phải cộng đồng ở người lớn",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2020,
        specialty="HO_HAP",
        source_url="https://kcb.vn/phac-do/4815-qd-byt-viem-phoi-cong-dong",
        default_icd10=["J18", "J18.0", "J18.1", "J18.9", "J15"],
    ),
    ProtocolSpec(
        filename="1851_QD_BYT_hen_phe_quan.md",
        code="1851/QĐ-BYT",
        title="Hướng dẫn chẩn đoán và điều trị hen phế quản người lớn và trẻ em >= 12 tuổi",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2020,
        specialty="HO_HAP",
        source_url="https://kcb.vn/phac-do/1851-qd-byt-hen-phe-quan",
        default_icd10=["J45", "J45.0", "J45.9", "J46"],
    ),
    ProtocolSpec(
        filename="2767_QD_BYT_copd.md",
        code="2767/QĐ-BYT",
        title="Hướng dẫn chẩn đoán và điều trị bệnh phổi tắc nghẽn mạn tính (COPD)",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2023,
        specialty="HO_HAP",
        source_url="https://kcb.vn/phac-do/2767-qd-byt-copd",
        default_icd10=["J44", "J44.0", "J44.1", "J44.9"],
    ),
    ProtocolSpec(
        filename="3192_QD_BYT_tang_huyet_ap.md",
        code="3192/QĐ-BYT",
        title="Hướng dẫn chẩn đoán và điều trị tăng huyết áp ở người lớn",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2010,
        specialty="TIM_MACH",
        source_url="https://kcb.vn/phac-do/3192-qd-byt-tang-huyet-ap",
        default_icd10=["I10", "I11", "I12", "I13", "I15"],
    ),
    ProtocolSpec(
        filename="2248_QD_BYT_mach_vanh_man.md",
        code="2248/QĐ-BYT",
        title="Hướng dẫn chẩn đoán và điều trị hội chứng động mạch vành mạn",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2023,
        specialty="TIM_MACH",
        source_url="https://kcb.vn/phac-do/2248-qd-byt-mach-vanh-man",
        default_icd10=["I20", "I20.8", "I20.9", "I25", "I25.1", "I25.9"],
    ),
    ProtocolSpec(
        filename="5481_QD_BYT_dai_thao_duong_tip2.md",
        code="5481/QĐ-BYT",
        title="Hướng dẫn chẩn đoán và điều trị đái tháo đường típ 2",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2020,
        specialty="NOI_TIET",
        source_url="https://kcb.vn/phac-do/5481-qd-byt-dai-thao-duong-tip-2",
        default_icd10=["E11", "E11.2", "E11.6", "E11.9"],
    ),
    ProtocolSpec(
        filename="2388_QD_BYT_benh_than_man.md",
        code="2388/QĐ-BYT",
        title="Hướng dẫn chẩn đoán và điều trị bệnh thận mạn và một số bệnh lý thận",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2024,
        specialty="NOI_TONG_QUAT",
        source_url="https://kcb.vn/phac-do/2388-qd-byt-benh-than-man",
        default_icd10=["N18", "N18.1", "N18.2", "N18.3", "N18.4", "N18.5", "N18.9"],
    ),
    ProtocolSpec(
        filename="HDĐT-Cơ-Xương-Khớp.md",
        code="361/QĐ-BYT",
        title="Hướng dẫn chẩn đoán và điều trị các bệnh cơ xương khớp",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2014,
        specialty="CO_XUONG_KHOP",
        source_url="https://kcb.vn/phac-do/361-qd-byt-co-xuong-khop",
        default_icd10=["M05", "M06", "M10", "M15", "M17", "M17.9", "M45", "M54", "M81"],
    ),
    ProtocolSpec(
        filename="5643_QD_BYT_tai_mui_hong.md",
        code="5643/QĐ-BYT",
        title="Hướng dẫn chẩn đoán và điều trị một số bệnh về Tai Mũi Họng",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2015,
        specialty="TAI_MUI_HONG",
        source_url="https://kcb.vn/phac-do/5643-qd-byt-tai-mui-hong",
        default_icd10=["J00", "J01", "J02", "J03", "J04", "J06", "J30", "J31", "J32", "H65", "H66"],
    ),
    ProtocolSpec(
        filename="51_2017_TT_BYT_xu_tri_phan_ve.md",
        code="51/2017/TT-BYT",
        title="Hướng dẫn phòng, chẩn đoán và xử trí phản vệ",
        issuer="Bộ Y Tế Việt Nam",
        published_year=2017,
        specialty="CAP_CUU",
        source_url="https://kcb.vn/phac-do/51-2017-tt-byt-xu-tri-phan-ve",
        default_icd10=["T78.2", "T78.4", "T88.6"],
    ),
    ProtocolSpec(
        filename="VNAGE_2025_dong_thuan_hp_da_day.md",
        code="VNAGE-2025-HP",
        title="Đồng thuận chẩn đoán và điều trị nhiễm Helicobacter pylori tại Việt Nam",
        issuer="Hội Khoa học Tiêu hóa Việt Nam (VNAGE)",
        published_year=2025,
        specialty="NOI_TONG_QUAT",
        source_url="https://vnage.vn/dong-thuan-hp-2025",
        default_icd10=["K25", "K26", "K27", "K29", "K29.7", "B96.8"],
    ),
    ProtocolSpec(
        filename="VNAGE_2025_huong_dan_gerd.md",
        code="VNAGE-2025-GERD",
        title="Hướng dẫn chẩn đoán và điều trị bệnh trào ngược dạ dày - thực quản (GERD)",
        issuer="Hội Khoa học Tiêu hóa Việt Nam (VNAGE)",
        published_year=2025,
        specialty="NOI_TONG_QUAT",
        source_url="https://vnage.vn/huong-dan-gerd-2025",
        default_icd10=["K21", "K21.0", "K21.9"],
    ),
]
