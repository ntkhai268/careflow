"""Unit tests for flat `careflow-rag-indexing` CLI package."""

from __future__ import annotations

import sys
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
if str(PKG_DIR) not in sys.path:
    sys.path.insert(0, str(PKG_DIR))

from chunker import chunk_protocol_document
from database import load_layer2_data
from parser import classify_heading_level, parse_markdown_into_blocks, serialize_single_table_to_kv
from registry import PROTOCOL_REGISTRY


def test_heading_hierarchy_classification() -> None:
    assert classify_heading_level("PHẦN 1 TAI", 2) == 2
    assert classify_heading_level("PHỤ LỤC III", 2) == 2
    assert classify_heading_level("LIỆT DÂY THẦN KINH VII NGOẠI BIÊN", 2) == 3
    assert classify_heading_level("4. ĐIỀU TRỊ", 2) == 4
    assert classify_heading_level("4.2. Điều trị cụ thể", 2) == 5
    assert classify_heading_level("3.1.1. Lâm sàng", 2) == 6
    assert classify_heading_level("Bảng 1. Liều dùng", 2) == 6


def test_admin_section_stripped_and_disease_breadcrumb_kept() -> None:
    sample_md = """# HƯỚNG DẪN MẪU (51/2017/TT-BYT)

## Phần 1 TAI

## VIÊM TAI GIỮA CẤP

## 4. ĐIỀU TRỊ

## 4.2. Điều trị cụ thể

Kháng sinh đầu tay là Amoxicillin liều 80-90 mg/kg/ngày chia 2 lần.

## Điều 9. Trách nhiệm thi hành

Chánh Văn phòng Bộ chịu trách nhiệm thi hành.

## Nơi nhận: KT. BỘ TRƯỞNG THỨ TRƯỞNG

Lưu: VT, PC, KCB.
"""
    blocks = parse_markdown_into_blocks(sample_md)
    assert len(blocks) == 1
    assert "Chánh Văn phòng" not in blocks[0].text
    assert blocks[0].heading_path[2] == "Phần 1 TAI"
    assert blocks[0].heading_path[3] == "VIÊM TAI GIỮA CẤP"
    assert blocks[0].heading_path[5] == "4.2. Điều trị cụ thể"


def test_row_wise_kv_table_serialization_with_subgroup() -> None:
    md_table = """| Thông số | Điểm số |
| --- | --- |
| Bệnh đồng mắc | |
| Bệnh gan | +20 |
| Suy tim ứ huyết | +10 |"""
    lines = serialize_single_table_to_kv(md_table).splitlines()
    assert len(lines) == 2
    assert lines[0] == "Nhóm: Bệnh đồng mắc | Thông số: Bệnh gan | Điểm số: +20"
    assert lines[1] == "Nhóm: Bệnh đồng mắc | Thông số: Suy tim ứ huyết | Điểm số: +10"


def test_deterministic_uuid_and_kv_vs_markdown_separation() -> None:
    spec = PROTOCOL_REGISTRY[0]
    sample_md = """# PHÁC ĐỒ TEST

## CHƯƠNG 1 CHẨN ĐOÁN

### 1.1. Lâm sàng

Bệnh nhân sốt cao, ho khạc đờm mủ, đau ngực kiểu màng phổi và nghe phổi có hội chứng đông đặc.

| Mức độ | Xử trí |
| --- | --- |
| CURB-65 0-1 | Điều trị ngoại trú bằng Amoxicillin |
"""
    c1 = chunk_protocol_document(spec, sample_md, prefix_mode="rule")
    c2 = chunk_protocol_document(spec, sample_md, prefix_mode="rule")
    assert c1[0].chunk_id == c2[0].chunk_id
    assert "| Mức độ | Xử trí |" in c1[0].content
    assert "Mức độ: CURB-65 0-1 | Xử trí: Điều trị ngoại trú bằng Amoxicillin" in c1[0].embedding_content


def test_layer2_exact_counts() -> None:
    ddi_rows, allergy_rows, icd10_rows = load_layer2_data()
    assert len(ddi_rows) == 701
    assert len(allergy_rows) == 6
    assert len(icd10_rows) == 15844


def test_layer2_only_cli_arg_and_preserves_layer1_chunks(monkeypatch) -> None:
    import cli
    import database
    import psycopg2.extras

    executed_sql: list[str] = []

    class _FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def execute(self, sql: str, *args, **kwargs):
            executed_sql.append(sql)

    class _FakeConn:
        autocommit = True

        def cursor(self):
            return _FakeCursor()

        def commit(self):
            pass

    args = cli.parse_args(["--layer2-only"])
    assert args.layer2_only is True

    monkeypatch.setattr(psycopg2.extras, "execute_values", lambda *a, **kw: None)
    ddi_rows, allergy_rows, icd10_rows = load_layer2_data()
    database.sync_layer2_tables(_FakeConn(), ddi_rows[:1], allergy_rows[:1], icd10_rows[:1])
    joined_sql = "\n".join(executed_sql)
    assert "clinical_guideline_documents" not in joined_sql
    assert "clinical_guideline_chunks" not in joined_sql
    assert "TRUNCATE TABLE public.clinical_ddi_rules, public.clinical_allergy_groups, public.clinical_icd10_dictionary" in joined_sql
