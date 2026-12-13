#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
================================================================================
CareFlow Clinical RAG Evaluation CLI Runner
================================================================================
Chạy kiểm định và đo lường định lượng chất lượng RAG Lâm Sàng theo chuẩn RAGAs.
Xuất kết quả chi tiết ra màn hình terminal và file CSV/JSON báo cáo.
================================================================================
"""

import sys
import json
import argparse
from pathlib import Path

# Đảm bảo import được module từ careflow-rag-eval-service
root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir / "careflow-rag-eval-service"))

from app.api.eval_routes import run_benchmark
from app.config import settings

def main():
    parser = argparse.ArgumentParser(description="CareFlow Clinical RAG Benchmark CLI")
    parser.add_argument("--export-csv", type=str, default=None, help="Đường dẫn file CSV xuất ra")
    parser.add_argument("--export-json", type=str, default=None, help="Đường dẫn file JSON xuất ra")
    args = parser.parse_args()

    print("======================================================================")
    print(" CareFlow Clinical RAG — Đang chạy kiểm thử Benchmark tự động...")
    print("======================================================================")

    summary = run_benchmark()

    print(f"\nTổng số ca kiểm thử : {summary.total_cases}")
    print(f"Số ca đạt chuẩn (SLA): {summary.passed_cases}/{summary.total_cases} ({summary.pass_rate_percent}%)")
    print(f"Thời gian trung bình: {summary.avg_latency_ms} ms/ca\n")

    print("-" * 75)
    print(f"{'Mã Ca':<12} | {'Khoa':<12} | {'Faithfulness':<12} | {'Relevance':<10} | {'Precision':<10} | {'Status'}")
    print("-" * 75)

    for c in summary.cases:
        rec_str = f"{c.scores.context_recall:.2f}" if c.scores.context_recall is not None else "N/A"
        print(f"{c.case_id:<12} | {c.specialty:<12} | {c.scores.faithfulness:<12.3f} | {c.scores.answer_relevance:<10.3f} | {c.scores.context_precision:<10.3f} | {c.status}")

    print("-" * 75)
    print(f"{'TRUNG BÌNH':<12} | {'TẤT CẢ':<12} | {summary.avg_faithfulness:<12.3f} | {summary.avg_answer_relevance:<10.3f} | {summary.avg_context_precision:<10.3f} | {'SLA ĐẠT' if summary.pass_rate_percent >= 80 else 'WARN'}")
    print("=" * 75)

    if args.export_json:
        out_file = Path(args.export_json)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(summary.model_dump(), f, ensure_ascii=False, indent=2)
        print(f"\n[✓] Đã xuất báo cáo JSON thành công: {out_file}")

    if args.export_csv:
        import pandas as pd
        rows = []
        for c in summary.cases:
            rows.append({
                "case_id": c.case_id,
                "specialty": c.specialty,
                "question": c.question,
                "faithfulness": c.scores.faithfulness,
                "answer_relevance": c.scores.answer_relevance,
                "context_precision": c.scores.context_precision,
                "context_recall": c.scores.context_recall,
                "status": c.status,
                "latency_ms": c.execution_time_ms
            })
        df = pd.DataFrame(rows)
        out_csv = Path(args.export_csv)
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(out_csv, index=False, encoding="utf-8")
        print(f"\n[✓] Đã xuất báo cáo CSV thành công: {out_csv}")

if __name__ == "__main__":
    main()
