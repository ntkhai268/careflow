# CareFlow RAG Indexing (`careflow-rag-indexing`)

CLI tool chạy offline để lập chỉ mục kho tri thức y khoa 3 lớp và kiểm toán chất lượng cho **CareFlow Clinical RAG v2**.

## Cấu trúc phẳng (6 module)

```text
careflow-rag-indexing/
├── cli.py            # Điểm chạy lệnh chính
├── registry.py       # Cấu hình + Danh mục 12 phác đồ chuẩn
├── parser.py         # Đọc Markdown, cây Heading 6 tầng & Bảng Key-Value
├── chunker.py        # Cắt Parent-Child & Contextual Prefix (rule | ai)
├── embedder.py       # Nhúng BAAI/bge-m3 1024d + cache .npz
├── database.py       # Đọc Lớp 2 + Ghi PostgreSQL + Kiểm toán sau nạp
└── test_indexing.py  # Unit tests
```

## Lệnh chạy

```powershell
# Chạy toàn bộ pipeline nạp CSDL
.\.venv\Scripts\python.exe careflow-rag-indexing/cli.py --prefix-mode rule
# (hoặc qua wrapper tương thích: .\.venv\Scripts\python.exe scripts/ingest_clinical_rag_v2.py --prefix-mode rule)

# Chạy Unit Tests
.\.venv\Scripts\python.exe -m pytest careflow-rag-indexing/test_indexing.py -q
```
