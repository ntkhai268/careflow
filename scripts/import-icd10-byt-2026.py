"""Convert the Ministry of Health 2026 ICD-10 workbook into a web catalog."""
import hashlib
import json
import sys
from pathlib import Path

import openpyxl

SOURCE_SHA256 = "f0da92ad6665e937b8819f4045af924267dc5c1fc863b8f2df90fd4220d20e56"
source = Path(sys.argv[1])
if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
    raise SystemExit("Unexpected source workbook; verify its provenance before importing.")
sheet = openpyxl.load_workbook(source, read_only=True, data_only=True).active
records = []
for row in sheet.iter_rows(min_row=5, values_only=True):
    code, name = str(row[17] or "").strip(), str(row[21] or "").strip()
    if not code or not name:
        raise ValueError("Missing ICD code or Vietnamese name")
    flags = [bool(str(value).strip()) if value is not None else False for value in row[23:29]]
    records.append({"code": code, "name": name, "flags": flags})
if len(records) != 15844 or len({record["code"] for record in records}) != len(records):
    raise ValueError("Unexpected row count or duplicate ICD code")
target = Path(__file__).resolve().parents[1] / "frontend/doctor-web/src/components/consultation/icd10-byt-2026.json"
target.write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"Imported {len(records)} ICD-10 codes.")
