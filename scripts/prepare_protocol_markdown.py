#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unified CareFlow Protocol PDF -> Clean Markdown Pipeline.

Stages:
  1. Parse PDF -> raw Markdown using Docling (Layout + TableFormer) + crop large images (250 DPI).
  2. Clean Markdown:
     - Fix legacy Vietnamese PDF font artifacts (U+01A2/U+01A3 -> Ư/ư, NFD combining spaces, NFC).
     - Unescape HTML entities (&lt;, &amp;).
     - Strip administrative front-matter (Quoc hieu, Quyet dinh, Ban bien soan, Muc luc, Viet tat).
     - Strip all 'TAI LIEU THAM KHAO' blocks while preserving all 'PHU LUC' sections.
     - Remove repeating digital-signature watermarks (e.g. syt_hochiminh_vt, syt_binhdinh_vt).
     - Remove known cover/back-cover images and generate parse_audit_report.json.

Usage:
  python scripts/prepare_protocol_markdown.py --all
  python scripts/prepare_protocol_markdown.py --file 3192_QD_BYT_tang_huyet_ap.pdf
  python scripts/prepare_protocol_markdown.py --clean-only
"""

import argparse
import html
import json
import re
import time
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pymupdf
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

ROOT_DIR = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT_DIR / "docs" / "rag-docs" / "treatment-protocol" / "pdf"
OUT_DIR = ROOT_DIR / "docs" / "rag-docs" / "treatment-protocol" / "markdown_v2"
IMG_DIR = ROOT_DIR / "docs" / "rag-docs" / "treatment-protocol" / "extracted_images"
AUDIT_PATH = OUT_DIR / "parse_audit_report.json"

# Per-document clean H1 title + start-of-clinical-content regex
FILE_CONFIGS: Dict[str, Tuple[str, str]] = {
    "1851_QD_BYT_hen_phe_quan.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ HEN PHẾ QUẢN NGƯỜI LỚN VÀ TRẺ EM ≥ 12 TUỔI (1851/QĐ-BYT)",
        r"^##\s*1\.\s*ĐỊNH NGHĨA",
    ),
    "2248_QD_BYT_mach_vanh_man.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ HỘI CHỨNG ĐỘNG MẠCH VÀNH MẠN (2248/QĐ-BYT)",
        r"^1\.\s*ĐẠI CƯƠNG",
    ),
    "2388_QD_BYT_benh_than_man.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ BỆNH THẬN MẠN VÀ MỘT SỐ BỆNH LÝ THẬN (2388/QĐ-BYT)",
        r"^Bảng 1\.\s*Bảng quy đổi đơn vị",
    ),
    "2767_QD_BYT_copd.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ BỆNH PHỔI TẮC NGHẼN MẠN TÍNH - COPD (2767/QĐ-BYT)",
        r"^##\s*CHƯƠNG I\b",
    ),
    "3192_QD_BYT_tang_huyet_ap.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ TĂNG HUYẾT ÁP (3192/QĐ-BYT)",
        r"^##\s*1\.\s*ĐỊNH NGHĨA",
    ),
    "4815_QD_BYT_viem_phoi_cong_dong.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ VIÊM PHỔI MẮC PHẢI CỘNG ĐỒNG Ở NGƯỜI LỚN (4815/QĐ-BYT)",
        r"^##\s*CHƯƠNG 1\b",
    ),
    "51_2017_TT_BYT_xu_tri_phan_ve.md": (
        "# HƯỚNG DẪN PHÒNG, CHẨN ĐOÁN VÀ XỬ TRÍ PHẢN VỆ (51/2017/TT-BYT)",
        r"^##\s*Điều 1\.",
    ),
    "5481_QD_BYT_dai_thao_duong_tip2.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ ĐÁI THÁO ĐƯỜNG TÍP 2 (5481/QĐ-BYT)",
        r"^##\s*PHẦN 1:",
    ),
    "5643_QD_BYT_tai_mui_hong.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ MỘT SỐ BỆNH VỀ TAI MŨI HỌNG (5643/QĐ-BYT)",
        r"^##\s*Phần 1 TAI",
    ),
    "HDĐT-Cơ-Xương-Khớp.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ CÁC BỆNH CƠ XƯƠNG KHỚP (361/QĐ-BYT)",
        r"^##\s*1\.\s*ĐẠI CƯƠNG",
    ),
    "VNAGE_2025_dong_thuan_hp_da_day.md": (
        "# ĐỒNG THUẬN CHẨN ĐOÁN VÀ ĐIỀU TRỊ NHIỄM HELICOBACTER PYLORI (VNAGE 2025)",
        r"^##\s*NỘI DUNG ĐỒNG THUẬN",
    ),
    "VNAGE_2025_huong_dan_gerd.md": (
        "# HƯỚNG DẪN CHẨN ĐOÁN VÀ ĐIỀU TRỊ BỆNH TRÀO NGƯỢC DẠ DÀY - THỰC QUẢN GERD (VNAGE 2025)",
        r"^##\s*NGUYÊN TẮC XÂY DỰNG HƯỚNG DẪN",
    ),
}

DEFAULT_START_REGEX = (
    r"^#{1,3}\s*(1\.\s*(ĐỊNH NGHĨA|ĐẠI CƯƠNG)|CHƯƠNG\s+(I|1)\b|PHẦN\s+(I|1)\b|Điều\s+1\.)"
)

TRASH_IMAGES = [
    "VNAGE_2025_dong_thuan_hp_da_day/page_001_img_1.png",
    "VNAGE_2025_huong_dan_gerd/page_001_img_1.png",
    "VNAGE_2025_huong_dan_gerd/page_076_img_1.png",
]


def build_converter(do_ocr: bool = False) -> DocumentConverter:
    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = do_ocr
    pipeline_options.do_table_structure = True
    pipeline_options.table_structure_options.do_cell_matching = True
    return DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)}
    )


def extract_large_images(pdf_path: Path, dpi: int = 250) -> Tuple[List[int], List[str]]:
    doc = pymupdf.open(pdf_path)
    flagged_pages: List[int] = []
    saved_paths: List[str] = []
    doc_img_dir = IMG_DIR / pdf_path.stem
    pad = 24.0

    for page_idx, page in enumerate(doc, start=1):
        page_rect = page.rect
        page_area = max(page_rect.width * page_rect.height, 1.0)
        img_counter = 0
        for img_info in page.get_image_info(xrefs=True):
            bbox = img_info.get("bbox")
            if not bbox:
                continue
            w = max(0.0, bbox[2] - bbox[0])
            h = max(0.0, bbox[3] - bbox[1])
            if (w * h) / page_area >= 0.12:
                if page_idx not in flagged_pages:
                    flagged_pages.append(page_idx)
                img_counter += 1
                doc_img_dir.mkdir(parents=True, exist_ok=True)
                clip = pymupdf.Rect(
                    max(page_rect.x0, bbox[0] - pad),
                    max(page_rect.y0, bbox[1] - pad),
                    min(page_rect.x1, bbox[2] + pad),
                    min(page_rect.y1, bbox[3] + pad),
                )
                pix = page.get_pixmap(dpi=dpi, clip=clip)
                out_png = doc_img_dir / f"page_{page_idx:03d}_img_{img_counter}.png"
                pix.save(str(out_png))
                saved_paths.append(str(out_png.relative_to(ROOT_DIR)).replace("\\", "/"))
    doc.close()
    return flagged_pages, saved_paths


def fix_vietnamese_encoding(text: str) -> str:
    text = html.unescape(text)
    text = text.replace("\u01a2", "Ư").replace("\u01a3", "ư")
    text = re.sub(r"([\u0300-\u036f])\s+(?=[a-zA-ZÀ-ỹ])", r"\1", text)
    text = unicodedata.normalize("NFC", text)
    text = text.replace("HEN PH QUẢN", "HEN PHẾ QUẢN")
    return text


def remove_signature_watermarks(lines: List[str]) -> List[str]:
    sig_line_re = re.compile(r"^(?:syt|ngoctlv)\\_.*|^(?:syt|ngoctlv)_.*Van thu.*", re.IGNORECASE)
    inline_wm_re = re.compile(
        r"\s*[a-z0-9_.\\]*(?:Van thu SYT|Truong Le Van Ngoc)[^\n]*?\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}\s*",
        re.IGNORECASE,
    )
    cleaned: List[str] = []
    for line in lines:
        if sig_line_re.match(line.strip()):
            continue
        line = inline_wm_re.sub(" ", line)
        cleaned.append(line)
    return cleaned


def strip_references_sections(lines: List[str]) -> List[str]:
    out: List[str] = []
    skipping = False
    ref_header_re = re.compile(r"^#{1,3}\s*TÀI LIỆU THAM KHẢO\b", re.IGNORECASE)
    next_section_re = re.compile(
        r"^#{1,3}\s*(PHỤ LỤC|1\.\s*(ĐỊNH NGHĨA|ĐẠI CƯƠNG)|CHƯƠNG\s+[IVX0-9]+|PHẦN\s+[IVX0-9]+|BÀI\s+\d+)",
        re.IGNORECASE,
    )
    for line in lines:
        s = line.strip()
        if ref_header_re.match(s):
            skipping = True
            continue
        if skipping:
            if next_section_re.match(s):
                skipping = False
                out.append(line)
            continue
        out.append(line)
    return out


def clean_markdown_content(raw_md: str, md_filename: str) -> str:
    text = fix_vietnamese_encoding(raw_md)
    text = re.sub(r"<!--\s*image\s*-->", "\n> [HÌNH / SƠ ĐỒ TRONG TÀI LIỆU GỐC]\n", text)

    lines = remove_signature_watermarks(text.splitlines())

    if md_filename in FILE_CONFIGS:
        title, start_regex = FILE_CONFIGS[md_filename]
    else:
        title = f"# {Path(md_filename).stem}"
        start_regex = DEFAULT_START_REGEX

    # If file already starts with our H1 title, skip duplicate H1 before slicing
    if lines and lines[0].strip() == title:
        lines = lines[1:]

    start_re = re.compile(start_regex, re.IGNORECASE)
    start_idx = 0
    for idx, line in enumerate(lines):
        if start_re.search(line.strip()):
            start_idx = idx
            break

    lines = strip_references_sections(lines[start_idx:])
    body = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return f"{title}\n\n{body}\n"


def audit_markdown_tables(md: str) -> Dict[str, int]:
    table_count = 0
    in_table = False
    col_counts: List[int] = []
    mismatched_tables = 0

    for line in md.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            if not in_table:
                in_table = True
                table_count += 1
                col_counts = []
            col_counts.append(stripped.count("|") - 1)
        elif in_table:
            if len(set(col_counts)) > 1:
                mismatched_tables += 1
            in_table = False
            col_counts = []
    if in_table and len(set(col_counts)) > 1:
        mismatched_tables += 1

    return {"table_count": table_count, "mismatched_tables": mismatched_tables}


def cleanup_trash_images() -> int:
    removed = 0
    for rel in TRASH_IMAGES:
        img_p = IMG_DIR / rel
        if img_p.exists():
            img_p.unlink()
            removed += 1
    return removed


def process_pdf(converter: DocumentConverter, pdf_path: Path, dpi: int) -> Dict:
    t0 = time.perf_counter()
    result = converter.convert(str(pdf_path))
    raw_md = result.document.export_to_markdown()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_md_path = OUT_DIR / f"{pdf_path.stem}.md"
    cleaned_md = clean_markdown_content(raw_md, out_md_path.name)
    out_md_path.write_text(cleaned_md, encoding="utf-8")

    table_stats = audit_markdown_tables(cleaned_md)
    image_pages, extracted_images = extract_large_images(pdf_path, dpi=dpi)
    elapsed = round(time.perf_counter() - t0, 2)

    return {
        "pdf_file": pdf_path.name,
        "md_file": str(out_md_path.relative_to(ROOT_DIR)).replace("\\", "/"),
        "chars": len(cleaned_md),
        "lines": len(cleaned_md.splitlines()),
        "table_count": table_stats["table_count"],
        "mismatched_tables": table_stats["mismatched_tables"],
        "large_image_pages": image_pages,
        "extracted_images": extracted_images,
        "elapsed_sec": elapsed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Unified CareFlow Protocol PDF -> Clean Markdown Pipeline")
    parser.add_argument("--file", type=str, default=None, help="Single PDF filename inside pdf/ dir")
    parser.add_argument("--all", action="store_true", help="Parse and clean all PDFs in pdf/ dir")
    parser.add_argument("--clean-only", action="store_true", help="Re-clean existing markdown_v2/*.md without Docling")
    parser.add_argument("--skip-existing", action="store_true", help="Skip PDFs that already have .md output")
    parser.add_argument("--ocr", action="store_true", help="Enable Docling OCR (default False for text PDFs)")
    parser.add_argument("--dpi", type=int, default=250, help="DPI for cropped figure/flowchart PNGs")
    args = parser.parse_args()

    if not args.clean_only and not args.file and not args.all:
        parser.error("Specify --file <name.pdf>, --all, or --clean-only")

    if args.clean_only:
        reports = []
        for md_path in sorted(OUT_DIR.glob("*.md")):
            raw = md_path.read_text(encoding="utf-8")
            cleaned = clean_markdown_content(raw, md_path.name)
            md_path.write_text(cleaned, encoding="utf-8")
            table_stats = audit_markdown_tables(cleaned)
            reports.append({
                "md_file": str(md_path.relative_to(ROOT_DIR)).replace("\\", "/"),
                "lines": len(cleaned.splitlines()),
                "table_count": table_stats["table_count"],
                "mismatched_tables": table_stats["mismatched_tables"],
            })
            print(f"[CLEANED] {md_path.name:40s} | lines={len(cleaned.splitlines()):5d} | tables={table_stats['table_count']:2d}")
        cleanup_trash_images()
        AUDIT_PATH.write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0

    targets = [PDF_DIR / args.file] if args.file else sorted(PDF_DIR.glob("*.pdf"))
    for t in targets:
        if not t.exists():
            print(f"[ERROR] File not found: {t}")
            return 1

    converter: Optional[DocumentConverter] = None
    reports = []
    for pdf_path in targets:
        out_md_path = OUT_DIR / f"{pdf_path.stem}.md"
        if args.skip_existing and out_md_path.exists():
            print(f"[SKIP] {pdf_path.name} (already parsed)")
            continue
        if converter is None:
            converter = build_converter(do_ocr=args.ocr)
        print(f"[...] Parsing + cleaning {pdf_path.name} ...")
        rep = process_pdf(converter, pdf_path, dpi=args.dpi)
        reports.append(rep)
        print(
            f"[OK] {rep['pdf_file']} -> {rep['md_file']} "
            f"({rep['lines']} lines, {rep['table_count']} tables, "
            f"mismatched={rep['mismatched_tables']}, img_pages={rep['large_image_pages']}, {rep['elapsed_sec']}s)"
        )

    cleanup_trash_images()
    AUDIT_PATH.write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[DONE] Audit report saved to {AUDIT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
