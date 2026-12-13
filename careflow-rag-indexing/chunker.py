"""Parent-Child chunking engine & Contextual Prefix builder (`rule` | `ai`)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import time
import urllib.error
import urllib.request
import uuid
from typing import Dict, List, Optional, Tuple

from parser import (
    TOKEN_COUNTER,
    build_breadcrumb,
    convert_tables_in_text_to_kv,
    extract_icd10_codes,
    parse_markdown_into_blocks,
    unaccent_lower,
)
from registry import (
    CAREFLOW_NAMESPACE,
    CHILD_MIN_MERGE_TOKENS,
    CHILD_OVERLAP_TOKENS,
    CHILD_TARGET_MAX,
    CHILD_TARGET_MIN,
    PARENT_MAX_TOKENS,
    PARENT_MIN_TOKENS,
    ChildChunkRecord,
    ContentBlock,
    ProtocolSpec,
)


def _request_ai_prefix(
    spec: ProtocolSpec,
    section_title: str,
    parent_content: str,
    child_content: str,
    api_key: str,
    base_url: str,
    model_name: str,
) -> str:
    prompt = (
        f"Tài liệu: {spec.title} ({spec.code})\nMục: {section_title}\n\n"
        f"<doan_cha>\n{parent_content[:3000]}\n</doan_cha>\n\n"
        f"<doan_con>\n{child_content[:1200]}\n</doan_con>\n\n"
        "Viết đúng 1-2 câu tiếng Việt thật ngắn gọn (tối đa 45 từ) nêu ngữ cảnh lâm sàng của <doan_con> "
        "(bệnh gì, thuốc/hoạt chất nào, đối tượng nào trong <doan_cha>) để hỗ trợ tìm kiếm. "
        "Chỉ trả về câu ngữ cảnh, không bịa thêm số liệu."
    )
    payload = json.dumps(
        {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
            "max_tokens": 110,
        }
    ).encode("utf-8")

    last_exc: Optional[Exception] = None
    for attempt in range(3):
        req = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return re.sub(r"\s+", " ", body["choices"][0]["message"]["content"].strip())
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(1.5 * (2**attempt))
                continue
            raise
        except Exception as exc:
            last_exc = exc
            if attempt < 2:
                time.sleep(1.5 * (2**attempt))
                continue
            raise
    raise RuntimeError(f"AI contextual prefix generation failed: {last_exc}")


def _populate_ai_prefixes(
    tasks: List[Tuple[str, ProtocolSpec, str, str, str]],
    ai_cache: Dict[str, str],
    max_workers: int = 8,
) -> None:
    pending = [t for t in tasks if t[0] not in ai_cache]
    if not pending:
        return

    api_key = (
        os.getenv("AI_PREFIX_API_KEY")
        or os.getenv("DEEPSEEK_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or ""
    ).strip()
    if not api_key:
        raise RuntimeError("Missing AI_PREFIX_API_KEY / DEEPSEEK_API_KEY / OPENAI_API_KEY for --prefix-mode ai.")

    base_url = os.getenv("AI_PREFIX_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
    model_name = os.getenv("AI_PREFIX_MODEL", "deepseek-chat")
    workers = max(1, int(os.getenv("AI_PREFIX_MAX_WORKERS", str(max_workers))))

    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {
            pool.submit(
                _request_ai_prefix,
                spec,
                section_title,
                parent_content,
                child_content,
                api_key,
                base_url,
                model_name,
            ): cid
            for cid, spec, section_title, parent_content, child_content in pending
        }
        for fut in as_completed(future_map):
            cid = future_map[fut]
            ai_cache[cid] = fut.result()


def _build_contextual_prefix(
    spec: ProtocolSpec,
    section_title: str,
    parent_content: str,
    child_content: str,
    chunk_id_str: str,
    prefix_mode: str,
    ai_cache: Dict[str, str],
) -> str:
    rule_header = f"[Phác đồ: {spec.title} ({spec.code}) | Chuyên khoa: {spec.specialty} | Mục: {section_title}]"
    if prefix_mode != "ai":
        return rule_header

    if chunk_id_str not in ai_cache:
        _populate_ai_prefixes([(chunk_id_str, spec, section_title, parent_content, child_content)], ai_cache, max_workers=1)

    return f"{rule_header}\nNgữ cảnh: {ai_cache[chunk_id_str]}"


def _split_long_paragraph(block: ContentBlock, max_tokens: int) -> List[ContentBlock]:
    if block.kind == "table" or TOKEN_COUNTER.count(block.text) <= max_tokens:
        return [block]

    units: List[str] = []
    for raw_ln in block.text.splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        if TOKEN_COUNTER.count(ln) > max_tokens:
            units.extend(s.strip() for s in re.split(r"(?<=[.!?;])\s+", ln) if s.strip())
        else:
            units.append(ln)

    out: List[ContentBlock] = []
    cur: List[str] = []
    cur_tok = 0
    for unit in units:
        utok = TOKEN_COUNTER.count(unit)
        if cur and cur_tok + utok > max_tokens:
            out.append(ContentBlock("text", "\n".join(cur).strip(), dict(block.heading_path), block.group_key, block.has_flowchart))
            cur = [unit]
            cur_tok = utok
        else:
            cur.append(unit)
            cur_tok += utok
    if cur:
        out.append(ContentBlock("text", "\n".join(cur).strip(), dict(block.heading_path), block.group_key, block.has_flowchart))
    return out


def _format_blocks(blocks: List[ContentBlock]) -> str:
    parts: List[str] = []
    last_bc: Optional[str] = None
    for idx, blk in enumerate(blocks):
        bc = build_breadcrumb(blk.heading_path)
        if idx > 0 and bc != last_bc:
            parts.append(f"### {bc.split(' > ')[-1]}")
        parts.append(blk.text)
        last_bc = bc
    return "\n\n".join(parts).strip()


def _extract_overlap_tail(prev_blocks: List[ContentBlock]) -> Optional[str]:
    prose = [b.text for b in prev_blocks if b.kind == "text"]
    if not prose:
        return None
    selected: List[str] = []
    tok = 0
    for sent in reversed(re.split(r"(?<=[.!?;])\s+", prose[-1])):
        st = TOKEN_COUNTER.count(sent)
        if selected and tok + st > CHILD_OVERLAP_TOKENS + 25:
            break
        selected.insert(0, sent)
        tok += st
        if tok >= CHILD_OVERLAP_TOKENS:
            break
    tail = " ".join(selected).strip()
    return tail if tail and TOKEN_COUNTER.count(tail) <= 110 else None


def chunk_protocol_document(
    spec: ProtocolSpec,
    md_text: str,
    prefix_mode: str = "rule",
    ai_cache: Optional[Dict[str, str]] = None,
) -> List[ChildChunkRecord]:
    doc_id = uuid.uuid5(CAREFLOW_NAMESPACE, f"doc:{spec.code}")
    atomic_blocks: List[ContentBlock] = []
    for blk in parse_markdown_into_blocks(md_text):
        atomic_blocks.extend(_split_long_paragraph(blk, CHILD_TARGET_MAX - 20))

    parent_groups: List[List[ContentBlock]] = []
    cur_parent: List[ContentBlock] = []
    cur_tokens = 0
    for blk in atomic_blocks:
        btok = TOKEN_COUNTER.count(blk.text)
        same_group = (not cur_parent) or (cur_parent[-1].group_key == blk.group_key)
        if cur_parent and (
            not same_group
            or (cur_tokens >= PARENT_MIN_TOKENS and cur_tokens + btok > PARENT_MAX_TOKENS)
            or (cur_tokens + btok > PARENT_MAX_TOKENS)
        ):
            parent_groups.append(cur_parent)
            cur_parent = [blk]
            cur_tokens = btok
        else:
            cur_parent.append(blk)
            cur_tokens += btok
    if cur_parent:
        parent_groups.append(cur_parent)

    merged_parents: List[List[ContentBlock]] = []
    for pg in parent_groups:
        pg_tok = sum(TOKEN_COUNTER.count(x.text) for x in pg)
        if (
            merged_parents
            and pg_tok < CHILD_MIN_MERGE_TOKENS
            and merged_parents[-1][-1].group_key == pg[0].group_key
            and sum(TOKEN_COUNTER.count(x.text) for x in merged_parents[-1]) + pg_tok <= PARENT_MAX_TOKENS + 150
        ):
            merged_parents[-1].extend(pg)
        else:
            merged_parents.append(pg)

    records: List[ChildChunkRecord] = []
    ai_cache = ai_cache if ai_cache is not None else {}
    pending_ai_tasks: List[Tuple[str, ProtocolSpec, str, str, str]] = []
    staged_items: List[Tuple[uuid.UUID, uuid.UUID, str, str, str, int, Optional[str], str, List[ContentBlock], int, int, int]] = []

    for p_idx, p_blocks in enumerate(merged_parents):
        parent_id = uuid.uuid5(CAREFLOW_NAMESPACE, f"parent:{spec.code}:{p_idx}")
        parent_content = _format_blocks(p_blocks)
        parent_tok = TOKEN_COUNTER.count(parent_content)

        child_groups: List[List[ContentBlock]] = []
        c_buf: List[ContentBlock] = []
        c_tok = 0
        for blk in p_blocks:
            btok = TOKEN_COUNTER.count(blk.text)
            if c_buf and ((c_tok >= CHILD_TARGET_MIN and c_tok + btok > CHILD_TARGET_MAX) or (c_tok + btok > CHILD_TARGET_MAX)):
                child_groups.append(c_buf)
                c_buf = [blk]
                c_tok = btok
            else:
                c_buf.append(blk)
                c_tok += btok
        if c_buf:
            child_groups.append(c_buf)

        if len(child_groups) >= 2:
            cleaned: List[List[ContentBlock]] = []
            for cg in child_groups:
                cg_tok = sum(TOKEN_COUNTER.count(x.text) for x in cg)
                prev_tok = sum(TOKEN_COUNTER.count(x.text) for x in cleaned[-1]) if cleaned else 0
                if cleaned and cg_tok < CHILD_MIN_MERGE_TOKENS and (prev_tok + cg_tok <= 420 or cg_tok < 80):
                    cleaned[-1].extend(cg)
                else:
                    cleaned.append(cg)
            if len(cleaned) >= 2:
                first_tok = sum(TOKEN_COUNTER.count(x.text) for x in cleaned[0])
                second_tok = sum(TOKEN_COUNTER.count(x.text) for x in cleaned[1])
                if first_tok < CHILD_MIN_MERGE_TOKENS and (first_tok + second_tok <= 420 or first_tok < 80):
                    cleaned[1] = cleaned[0] + cleaned[1]
                    cleaned.pop(0)
            child_groups = cleaned

        for c_idx, c_blocks in enumerate(child_groups):
            chunk_id = uuid.uuid5(CAREFLOW_NAMESPACE, f"child:{spec.code}:{p_idx}:{c_idx}")
            primary_section = build_breadcrumb(c_blocks[0].heading_path)
            display_content = _format_blocks(c_blocks)
            overlap_text = _extract_overlap_tail(child_groups[c_idx - 1]) if (c_idx > 0 and c_blocks[0].kind == "text") else None

            embed_src = f"{overlap_text}\n{display_content}".strip() if overlap_text else display_content
            embed_kv = convert_tables_in_text_to_kv(embed_src)
            if prefix_mode == "ai":
                pending_ai_tasks.append((str(chunk_id), spec, primary_section, parent_content, display_content))
            staged_items.append((
                chunk_id,
                parent_id,
                primary_section,
                display_content,
                parent_content,
                parent_tok,
                overlap_text,
                embed_kv,
                c_blocks,
                p_idx,
                c_idx,
                len(child_groups),
            ))

    if prefix_mode == "ai" and pending_ai_tasks:
        _populate_ai_prefixes(pending_ai_tasks, ai_cache, max_workers=8)

    for (
        chunk_id,
        parent_id,
        primary_section,
        display_content,
        parent_content,
        parent_tok,
        overlap_text,
        embed_kv,
        c_blocks,
        p_idx,
        c_idx,
        children_in_parent,
    ) in staged_items:
        prefix = _build_contextual_prefix(
            spec, primary_section, parent_content, display_content, str(chunk_id), prefix_mode, ai_cache
        )
        embedding_content = f"{prefix}\n{embed_kv}".strip()

        meta = {
            "source_file": spec.filename,
            "guideline_code": spec.code,
            "specialty": spec.specialty,
            "parent_index": p_idx,
            "child_index": c_idx,
            "children_in_parent": children_in_parent,
            "token_count": TOKEN_COUNTER.count(display_content),
            "embedding_token_count": TOKEN_COUNTER.count(embedding_content),
            "parent_token_count": parent_tok,
            "has_table": any(x.kind == "table" for x in c_blocks),
            "has_flowchart": any(x.has_flowchart for x in c_blocks),
            "has_overlap": overlap_text is not None,
            "prefix_mode": prefix_mode,
            "icd10_codes": extract_icd10_codes(f"{primary_section}\n{display_content}", spec.default_icd10),
        }
        records.append(
            ChildChunkRecord(
                chunk_id=chunk_id,
                document_id=doc_id,
                parent_chunk_id=parent_id,
                section_title=primary_section,
                content=display_content,
                parent_content=parent_content,
                embedding_content=embedding_content,
                content_unaccent=unaccent_lower(embedding_content),
                metadata=meta,
            )
        )

    return records
