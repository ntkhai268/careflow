"""Vietnamese text utilities, 6-level clinical Markdown parser, and 2D table Key-Value serializer."""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Optional

from registry import CHILD_TARGET_MAX, EMBED_MODEL_NAME, ContentBlock

ICD10_INLINE_RE = re.compile(r"\b([A-TV-Z][0-9]{2}(?:\.[0-9A-Z]{1,2})?)\b")
ICD10_FALSE_POSITIVES = {"B12", "D10", "Q10", "V01", "C19", "H10"}

ADMIN_HEADING_RE = re.compile(
    r"^(nơi nhận\b|kt\.\s*bộ trưởng|thứ trưởng|mục lục\b|tài liệu tham khảo\b|"
    r"danh mục chữ viết tắt|ban biên soạn|"
    r"điều\s+[789]\.\s*(hiệu lực thi hành|điều khoản tham chiếu|trách nhiệm thi hành))",
    re.IGNORECASE,
)
ADMIN_LINE_NOISE_RE = re.compile(
    r"(syt_hochiminh_vt|syt_binhdinh_vt|lưu:\s*vt,\s*pc,\s*kcb)",
    re.IGNORECASE,
)
TABLE_BLOCK_RE = re.compile(r"(?:^\|.*\|$\n?){3,}", re.MULTILINE)

STANDARD_SECTION_KEYWORDS = (
    "ĐẠI CƯƠNG", "ĐỊNH NGHĨA", "NGUYÊN NHÂN", "CƠ CHẾ", "DỊCH TỄ", "GIẢI PHẪU",
    "TRIỆU CHỨNG", "LÂM SÀNG", "CẬN LÂM SÀNG", "CHẨN ĐOÁN", "PHÂN ĐỘ", "PHÂN LOẠI",
    "ĐÁNH GIÁ", "ĐIỀU TRỊ", "XỬ TRÍ", "QUẢN LÝ", "THEO DÕI", "TIÊN LƯỢNG",
    "PHÒNG BỆNH", "DỰ PHÒNG", "BIẾN CHỨNG", "SƠ ĐỒ", "LƯU ĐỒ", "BIỂU ĐỒ",
    "NHỮNG ĐIỂM CẦN NHỚ", "TÓM TẮT", "KẾT LUẬN", "NGUYÊN TẮC", "NỘI DUNG ĐỒNG THUẬN",
    "CHỈ ĐỊNH", "CHỐNG CHỈ ĐỊNH", "THẬN TRỌNG", "KHUYẾN CÁO",
)


def strip_accents(text: str) -> str:
    if not text:
        return ""
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    plain = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", plain).strip()


def unaccent_lower(text: str) -> str:
    return strip_accents(text).lower()


class TokenCounter:
    def __init__(self) -> None:
        self._tokenizer = None
        try:
            from transformers import AutoTokenizer

            self._tokenizer = AutoTokenizer.from_pretrained(EMBED_MODEL_NAME, local_files_only=True)
        except Exception:
            self._tokenizer = None

    def count(self, text: str) -> int:
        if not text:
            return 0
        if self._tokenizer is not None:
            return len(self._tokenizer.encode(text, add_special_tokens=False, truncation=False))
        words = re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)
        return max(1, int(round(len(words) * 1.25)))


TOKEN_COUNTER = TokenCounter()


def extract_icd10_codes(text: str, defaults: List[str]) -> List[str]:
    found = list(defaults)
    for match in ICD10_INLINE_RE.finditer(text):
        code = match.group(1)
        if code not in ICD10_FALSE_POSITIVES and code not in found:
            found.append(code)
    return found[:20]


def classify_heading_level(raw_heading_text: str, hashes: int) -> int:
    clean = re.sub(r"\s+", " ", raw_heading_text).strip()
    if hashes == 1:
        return 1
    if re.match(r"^(PHẦN|CHƯƠNG|PHỤ LỤC)\s+([IVXLC0-9]+)\b", clean, flags=re.IGNORECASE):
        return 2
    if re.match(r"^(BÀI|Điều)\s+\d+\b", clean, flags=re.IGNORECASE):
        return 3
    if re.match(r"^\d+\.\d+\.\d+\.?\s*", clean):
        return 6
    if re.match(r"^\d+\.\d+\.?\s*", clean):
        return 5
    if re.match(r"^([-*+•]|[a-eđ]\))\s*", clean, flags=re.IGNORECASE):
        return 6
    if re.match(r"^(Bảng|Hình|Biểu đồ|Sơ đồ)\s*\d*", clean, flags=re.IGNORECASE):
        return 6
    if re.match(r"^([IVXLC]+|\d+)\.\s+", clean):
        return 4
    if any(clean.upper().startswith(kw) for kw in STANDARD_SECTION_KEYWORDS):
        return 4
    letters = [ch for ch in clean if ch.isalpha()]
    if len(letters) >= 5 and (sum(1 for ch in letters if ch.isupper()) / len(letters)) >= 0.85 and len(clean) <= 140:
        return 3
    return 5 if hashes >= 3 else 4


def _is_same_disease_header(existing_l3: str, candidate_l3: str) -> bool:
    if not existing_l3 or not candidate_l3:
        return False
    a = re.sub(r"^bệnh\s+", "", unaccent_lower(existing_l3)).strip()
    b = re.sub(r"^bệnh\s+", "", unaccent_lower(candidate_l3)).strip()
    return a == b or (len(a) >= 8 and (a in b or b in a))


def build_breadcrumb(hmap: Dict[int, str]) -> str:
    parts = [hmap[lvl] for lvl in sorted(hmap.keys()) if lvl >= 2 and hmap.get(lvl)]
    if not parts:
        return "Tổng quan"
    dedup: List[str] = []
    for part in parts:
        if not dedup or unaccent_lower(dedup[-1]) != unaccent_lower(part):
            dedup.append(part)
    return " > ".join(dedup)[:495]


def _build_group_key(hmap: Dict[int, str]) -> str:
    return f"{hmap.get(2, '')}||{hmap.get(3, '')}"


def _compact_table_lines(table_lines: List[str]) -> List[str]:
    compacted: List[str] = []
    for idx, rline in enumerate(table_lines):
        cells = [re.sub(r"\s+", " ", c).strip() for c in rline.strip().strip("|").split("|")]
        if idx == 1 and all(re.match(r"^:?-{2,}:?$", c or "---") for c in cells):
            compacted.append("| " + " | ".join(["---"] * len(cells)) + " |")
        else:
            compacted.append("| " + " | ".join(cells) + " |")
    return compacted


def split_oversized_table(table_lines: List[str], max_tokens: int) -> List[str]:
    table_lines = _compact_table_lines(table_lines)
    full_table = "\n".join(table_lines).strip()
    if TOKEN_COUNTER.count(full_table) <= max_tokens or len(table_lines) <= 3:
        return [full_table]

    header_prefix = f"{table_lines[0]}\n{table_lines[1]}"
    header_tokens = TOKEN_COUNTER.count(header_prefix)
    pieces: List[str] = []
    cur_rows: List[str] = []
    cur_tokens = header_tokens

    for row in table_lines[2:]:
        row_tokens = TOKEN_COUNTER.count(row)
        if cur_rows and (cur_tokens + row_tokens > max_tokens):
            pieces.append(header_prefix + "\n" + "\n".join(cur_rows))
            cur_rows = [row]
            cur_tokens = header_tokens + row_tokens
        else:
            cur_rows.append(row)
            cur_tokens += row_tokens
    if cur_rows:
        pieces.append(header_prefix + "\n" + "\n".join(cur_rows))
    return pieces


def parse_markdown_into_blocks(md_text: str) -> List[ContentBlock]:
    hmap: Dict[int, str] = {}
    skip_admin = False
    skip_until_lvl = 99
    blocks: List[ContentBlock] = []
    para_buf: List[str] = []
    table_buf: List[str] = []

    def flush_para() -> None:
        nonlocal para_buf
        if not para_buf:
            return
        txt = "\n".join(para_buf).strip()
        para_buf = []
        if not txt:
            return
        bc = build_breadcrumb(hmap)
        has_fc = bool(re.search(r"\b(sơ đồ|lưu đồ|flowchart|──>|→)\b", f"{bc} {txt}", flags=re.IGNORECASE))
        blocks.append(ContentBlock("text", txt, dict(hmap), _build_group_key(hmap), has_fc))

    def flush_table() -> None:
        nonlocal table_buf
        if not table_buf:
            return
        tlines = [ln.strip() for ln in table_buf if ln.strip()]
        table_buf = []
        if len(tlines) < 2:
            para_buf.extend(tlines)
            return
        if not re.match(r"^\|[\s:\-|]+\|$", tlines[1]):
            col_count = max(1, tlines[0].strip("|").count("|") + 1)
            tlines = [tlines[0], "|" + "|".join(["---"] * col_count) + "|"] + tlines[1:]
        for piece in split_oversized_table(tlines, CHILD_TARGET_MAX - 20):
            blocks.append(ContentBlock("table", piece, dict(hmap), _build_group_key(hmap), False))

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if re.match(r"^\d{1,3}$", line) or ADMIN_LINE_NOISE_RE.search(line):
            continue

        m_hash = re.match(r"^(#{1,4})\s+(.+)$", line)
        m_inline = None
        if not m_hash and not table_buf and len(line) <= 120:
            if re.match(r"^((PHẦN|CHƯƠNG|PHỤ LỤC)\s+[IVXLC0-9]+|[IVXLC]+\.\s+[A-ZÀ-ỸĐ]|\d+\.\s+[A-ZÀ-ỸĐ]{2,})", line):
                m_inline = line

        if m_hash or m_inline:
            flush_table()
            flush_para()
            hashes = len(m_hash.group(1)) if m_hash else 2
            htext = re.sub(r"\s+", " ", (m_hash.group(2) if m_hash else m_inline or "")).strip()
            if htext.lower() in ("tế)", "y tế)"):
                continue

            lvl = classify_heading_level(htext, hashes)
            if ADMIN_HEADING_RE.match(htext):
                skip_admin = True
                skip_until_lvl = lvl
                continue
            if skip_admin:
                if lvl <= skip_until_lvl:
                    skip_admin = False
                else:
                    continue
            if lvl == 1:
                hmap[1] = htext
                continue
            if lvl == 3 and 3 in hmap and _is_same_disease_header(hmap[3], htext):
                continue
            if lvl == 3 and 3 not in hmap and 4 in hmap and htext.upper().startswith("BỆNH "):
                hmap[3] = htext
                for blk in reversed(blocks):
                    if 3 not in blk.heading_path:
                        blk.heading_path[3] = htext
                        blk.group_key = _build_group_key(blk.heading_path)
                    else:
                        break
                continue

            hmap[lvl] = htext
            for deeper in [k for k in hmap.keys() if k > lvl]:
                del hmap[deeper]
            continue

        if skip_admin:
            continue
        if line.startswith("|") and line.endswith("|"):
            flush_para()
            table_buf.append(line)
            continue
        if table_buf:
            flush_table()
        if not line:
            flush_para()
        elif not (re.match(r"^\([A-Za-z\s\-/,]+\)$", line) and not para_buf):
            para_buf.append(line)

    flush_table()
    flush_para()
    return blocks


def serialize_single_table_to_kv(table_md: str) -> str:
    lines = [ln.strip() for ln in table_md.strip().splitlines() if ln.strip()]
    if len(lines) < 3:
        return table_md

    def split_cells(rline: str) -> List[str]:
        inner = rline.strip()
        if inner.startswith("|"):
            inner = inner[1:]
        if inner.endswith("|"):
            inner = inner[:-1]
        return [re.sub(r"\s+", " ", c).strip() for c in inner.split("|")]

    headers = [h if h else f"Cột {i + 1}" for i, h in enumerate(split_cells(lines[0]))]
    serialized_rows: List[str] = []
    current_group: Optional[str] = None

    for rline in lines[2:]:
        if re.match(r"^\|[\s:\-|]+\|$", rline):
            continue
        cells = split_cells(rline)
        if not any(cells):
            continue
        if len(cells) >= 2 and cells[0] and all(not c for c in cells[1:]):
            current_group = cells[0]
            continue

        kv_pairs: List[str] = [f"Nhóm: {current_group}"] if current_group else []
        for idx, val in enumerate(cells):
            if val:
                col_name = headers[idx] if idx < len(headers) else f"Cột {idx + 1}"
                kv_pairs.append(f"{col_name}: {val}")
        if kv_pairs:
            serialized_rows.append(" | ".join(kv_pairs))

    return "\n".join(serialized_rows) if serialized_rows else table_md


def convert_tables_in_text_to_kv(markdown_text: str) -> str:
    return TABLE_BLOCK_RE.sub(lambda m: serialize_single_table_to_kv(m.group(0)) + "\n", markdown_text).strip()
