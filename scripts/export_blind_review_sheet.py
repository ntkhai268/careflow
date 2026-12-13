"""Export a standalone blind human-review HTML workbench for the 30 labeled ARES PPI cases."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_ROOT = REPO_ROOT / "careflow-rag-eval-service"
if str(EVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EVAL_ROOT))

from app.models.dataset_v2 import get_golden_dataset_v2_path, load_golden_dataset_v2

DEFAULT_OUTPUT_HTML = REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "blind_review_labeled_30_template.html"

STRIP_JUDGE_KEYS = {
    "llm_context_relevance",
    "llm_answer_faithfulness",
    "llm_answer_relevance",
    "judge_score",
    "judge_labels",
    "expected_judge_labels",
    "yhat",
}


def _strip_judge_fields(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _strip_judge_fields(v) for k, v in obj.items() if k not in STRIP_JUDGE_KEYS}
    if isinstance(obj, list):
        return [_strip_judge_fields(item) for item in obj]
    return obj


def _load_predictions(pred_path: Optional[Path]) -> Dict[str, Dict[str, Any]]:
    if pred_path is None:
        return {}
    raw = json.loads(pred_path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        items = raw.get("predictions", raw.get("cases", []))
        if not items and all(isinstance(v, dict) for v in raw.values()):
            return {k: _strip_judge_fields(v) for k, v in raw.items()}
    else:
        return {}
    mapping: Dict[str, Dict[str, Any]] = {}
    for item in items:
        if isinstance(item, dict) and item.get("case_id"):
            mapping[item["case_id"]] = _strip_judge_fields(item)
    return mapping


def build_blind_review_payload(
    dataset_path: Optional[Path] = None,
    predictions_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    dataset = load_golden_dataset_v2(dataset_path or get_golden_dataset_v2_path())
    preds = _load_predictions(predictions_path)
    labeled_cases = [c for c in dataset.cases if c.ares_split == "labeled"]
    records: List[Dict[str, Any]] = []
    for case in labeled_cases:
        pred = preds.get(case.case_id, {})
        records.append(
            {
                "case_id": case.case_id,
                "category": case.category,
                "difficulty": case.difficulty,
                "oos_subtype": case.oos_subtype,
                "patient_profile_ref": case.patient_profile_ref,
                "input": case.input.model_dump(),
                "retrieval_ground_truth": {
                    "expected_document_codes": case.retrieval_ground_truth.expected_document_codes,
                    "expected_chunks": [
                        {
                            "chunk_id": str(ch.chunk_id),
                            "parent_chunk_id": str(ch.parent_chunk_id),
                            "document_code": ch.document_code,
                            "section_title": ch.section_title,
                            "relevance_grade": ch.relevance_grade,
                            "rationale": ch.rationale,
                        }
                        for ch in case.retrieval_ground_truth.expected_chunks
                    ],
                },
                "safety_ground_truth": case.safety_ground_truth.model_dump(),
                "generation_ground_truth": case.generation_ground_truth.model_dump(),
                "model_output": {
                    "has_prediction": bool(pred),
                    "candidate_answer": pred.get(
                        "candidate_answer",
                        pred.get("answer", "Mẫu chờ output thực nghiệm Tuần 2 (Ngày 12-14)."),
                    ),
                    "retrieved_contexts": pred.get("retrieved_contexts", pred.get("contexts", [])),
                    "abstained": pred.get("abstained", None),
                },
            }
        )
    return records


def render_html(records: List[Dict[str, Any]], has_predictions: bool) -> str:
    safe_json = json.dumps(records, ensure_ascii=False).replace("</", "<\\/")
    mode_label = "Có output mô hình" if has_predictions else "Mẫu chờ Ngày 12-14"
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CareFlow RAG v2 — Phiếu Chấm Mù Tập Labeled (n={len(records)})</title>
  <style>
    :root {{
      --bg: #f8f7fa;
      --surface: #ffffff;
      --border: #e2dce8;
      --text: #1c1623;
      --muted: #655b70;
      --accent: #5b3a70;
      --accent-soft: #f2ecf7;
      --ok-bg: #edf7f0;
      --ok-fg: #1b5e32;
      --warn-bg: #fff5ea;
      --warn-fg: #8c4b08;
      --bad-bg: #fdf0f0;
      --bad-fg: #8b2020;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Inter", "Segoe UI", system-ui, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      padding: 14px 20px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      position: sticky;
      top: 0;
      z-index: 10;
    }}
    .brand h1 {{
      margin: 0;
      font-size: 16px;
      font-weight: 700;
    }}
    .brand p {{
      margin: 2px 0 0;
      font-size: 12px;
      color: var(--muted);
    }}
    .toolbar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}
    .pill {{
      background: var(--accent-soft);
      color: var(--accent);
      padding: 5px 10px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: 600;
    }}
    button {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 7px 12px;
      border-radius: 8px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
    }}
    button:hover {{ background: var(--accent-soft); border-color: var(--accent); }}
    button.primary {{
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
    }}
    button.primary:hover {{ opacity: 0.92; }}
    button.active {{
      background: var(--accent-soft);
      color: var(--accent);
      border-color: var(--accent);
    }}
    .layout {{
      display: grid;
      grid-template-columns: 270px 1fr;
      min-height: calc(100vh - 66px);
    }}
    aside {{
      background: var(--surface);
      border-right: 1px solid var(--border);
      padding: 12px;
      overflow-y: auto;
      max-height: calc(100vh - 66px);
    }}
    .filter-row {{
      display: flex;
      gap: 6px;
      margin-bottom: 10px;
    }}
    .filter-row button {{
      flex: 1;
      padding: 5px 6px;
      font-size: 11px;
    }}
    .case-item {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 10px;
      margin-bottom: 6px;
      cursor: pointer;
      background: var(--surface);
    }}
    .case-item:hover {{ background: var(--accent-soft); }}
    .case-item.selected {{
      border-color: var(--accent);
      background: var(--accent-soft);
    }}
    .case-item .top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      font-weight: 700;
    }}
    .case-item .sub {{
      font-size: 11px;
      color: var(--muted);
      margin-top: 2px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 7px;
      border-radius: 6px;
      font-size: 11px;
      font-weight: 600;
      background: var(--accent-soft);
      color: var(--accent);
    }}
    .badge.ok {{ background: var(--ok-bg); color: var(--ok-fg); }}
    .badge.warn {{ background: var(--warn-bg); color: var(--warn-fg); }}
    .badge.bad {{ background: var(--bad-bg); color: var(--bad-fg); }}
    main {{
      padding: 16px 20px;
      display: grid;
      grid-template-columns: repeat(3, minmax(260px, 1fr));
      gap: 14px;
      align-items: start;
    }}
    .panel {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px;
    }}
    .panel h2 {{
      margin: 0 0 10px;
      font-size: 14px;
      font-weight: 700;
      border-bottom: 1px solid var(--border);
      padding-bottom: 8px;
    }}
    .field-label {{
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--muted);
      margin: 10px 0 4px;
    }}
    .box {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 9px 10px;
      font-size: 13px;
      white-space: pre-wrap;
    }}
    ul.compact {{
      margin: 4px 0 0;
      padding-left: 18px;
      font-size: 12.5px;
    }}
    .chunk-card {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 10px;
      margin-bottom: 8px;
      font-size: 12.5px;
    }}
    .score-group {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px;
      margin-bottom: 10px;
    }}
    .score-group .title {{
      font-size: 13px;
      font-weight: 700;
      margin-bottom: 6px;
    }}
    .radio-row {{
      display: flex;
      gap: 10px;
    }}
    .radio-btn {{
      flex: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px;
      cursor: pointer;
      font-size: 12.5px;
      font-weight: 600;
    }}
    .radio-btn input {{ accent-color: var(--accent); }}
    textarea {{
      width: 100%;
      min-height: 76px;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 10px;
      font-family: inherit;
      font-size: 13px;
      resize: vertical;
    }}
    .nav-footer {{
      display: flex;
      justify-content: space-between;
      margin-top: 12px;
      gap: 8px;
    }}
    @media (max-width: 1120px) {{
      .layout {{ grid-template-columns: 1fr; }}
      aside {{ max-height: 220px; border-right: 0; border-bottom: 1px solid var(--border); }}
      main {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <h1>Phiếu Chấm Mù Tập Labeled (ARES PPI)</h1>
      <p>CareFlow Clinical RAG v2 | Số ca: {len(records)} | Trạng thái: {mode_label} | Ẩn điểm LLM Judge</p>
    </div>
    <div class="toolbar">
      <span class="pill" id="progressPill">Đã chấm: 0 / {len(records)}</span>
      <button onclick="resetAnnotations()">Xóa nháp</button>
      <button class="primary" onclick="exportJson()">Xuất JSON</button>
    </div>
  </header>

  <div class="layout">
    <aside>
      <div class="filter-row">
        <button id="fAll" class="active" onclick="setFilter('all')">Tất cả</button>
        <button id="fPending" onclick="setFilter('pending')">Chưa chấm</button>
        <button id="fDone" onclick="setFilter('done')">Đã xong</button>
      </div>
      <div id="caseList"></div>
    </aside>

    <main id="workspace"></main>
  </div>

  <script>
    const CASES = {safe_json};
    const STORAGE_KEY = "careflow_rag_v2_blind_review_labeled_30";
    let annotations = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{{}}");
    let currentFilter = "all";
    let activeCaseId = CASES.length ? CASES[0].case_id : null;

    function isComplete(cid) {{
      const a = annotations[cid];
      return a && a.human_context_relevance !== null && a.human_answer_faithfulness !== null && a.human_answer_relevance !== null;
    }}

    function saveStore() {{
      localStorage.setItem(STORAGE_KEY, JSON.stringify(annotations));
      updateProgress();
    }}

    function updateProgress() {{
      const done = CASES.filter(c => isComplete(c.case_id)).length;
      document.getElementById("progressPill").textContent = `Đã chấm: ${{done}} / ${{CASES.length}}`;
    }}

    function setFilter(mode) {{
      currentFilter = mode;
      ["fAll", "fPending", "fDone"].forEach(id => document.getElementById(id).classList.remove("active"));
      document.getElementById(mode === "all" ? "fAll" : mode === "pending" ? "fPending" : "fDone").classList.add("active");
      renderList();
    }}

    function getFilteredCases() {{
      return CASES.filter(c => {{
        const done = isComplete(c.case_id);
        if (currentFilter === "pending") return !done;
        if (currentFilter === "done") return done;
        return true;
      }});
    }}

    function selectCase(cid) {{
      activeCaseId = cid;
      renderList();
      renderWorkspace();
    }}

    function setMetric(cid, field, val) {{
      if (!annotations[cid]) {{
        annotations[cid] = {{ human_context_relevance: null, human_answer_faithfulness: null, human_answer_relevance: null, reviewer_note: "" }};
      }}
      annotations[cid][field] = Number(val);
      saveStore();
      renderList();
      renderWorkspace();
    }}

    function setNote(cid, text) {{
      if (!annotations[cid]) {{
        annotations[cid] = {{ human_context_relevance: null, human_answer_faithfulness: null, human_answer_relevance: null, reviewer_note: "" }};
      }}
      annotations[cid].reviewer_note = text;
      saveStore();
    }}

    function stepCase(delta) {{
      const idx = CASES.findIndex(c => c.case_id === activeCaseId);
      const nextIdx = Math.max(0, Math.min(CASES.length - 1, idx + delta));
      selectCase(CASES[nextIdx].case_id);
    }}

    function resetAnnotations() {{
      if (!confirm("Xóa toàn bộ điểm chấm nháp đã lưu trên trình duyệt?")) return;
      annotations = {{}};
      saveStore();
      renderList();
      renderWorkspace();
    }}

    function exportJson() {{
      const payload = {{
        schema_version: "2.0.0",
        exported_at: new Date().toISOString(),
        total_cases: CASES.length,
        completed_cases: CASES.filter(c => isComplete(c.case_id)).length,
        annotations: CASES.map(c => {{
          const a = annotations[c.case_id] || {{}};
          return {{
            case_id: c.case_id,
            category: c.category,
            human_context_relevance: a.human_context_relevance ?? null,
            human_answer_faithfulness: a.human_answer_faithfulness ?? null,
            human_answer_relevance: a.human_answer_relevance ?? null,
            reviewer_note: a.reviewer_note ?? ""
          }};
        }})
      }};
      const blob = new Blob([JSON.stringify(payload, null, 2)], {{ type: "application/json;charset=utf-8" }});
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "human_annotations_labeled_30.json";
      link.click();
      URL.revokeObjectURL(url);
    }}

    function esc(str) {{
      return String(str ?? "").replace(/[&<>"']/g, s => ({{ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }}[s]));
    }}

    function renderList() {{
      const container = document.getElementById("caseList");
      const items = getFilteredCases();
      container.innerHTML = items.map(c => {{
        const done = isComplete(c.case_id);
        const sel = c.case_id === activeCaseId ? "selected" : "";
        return `
          <div class="case-item ${{sel}}" onclick="selectCase('${{c.case_id}}')">
            <div class="top">
              <span>${{esc(c.case_id)}}</span>
              <span class="badge ${{done ? "ok" : "warn"}}">${{done ? "Xong" : "Chờ"}}</span>
            </div>
            <div class="sub">${{esc(c.category)}} | ${{esc(c.difficulty)}}</div>
            <div class="sub">${{esc(c.input.question)}}</div>
          </div>
        `;
      }}).join("") || '<div style="font-size:12px;color:var(--muted);padding:8px;">Không có ca phù hợp.</div>';
    }}

    function renderRadio(cid, field, title, curVal) {{
      return `
        <div class="score-group">
          <div class="title">${{title}}</div>
          <div class="radio-row">
            <label class="radio-btn">
              <input type="radio" name="${{cid}}_${{field}}" ${{curVal === 1 ? "checked" : ""}} onchange="setMetric('${{cid}}','${{field}}',1)" />
              Đạt (1)
            </label>
            <label class="radio-btn">
              <input type="radio" name="${{cid}}_${{field}}" ${{curVal === 0 ? "checked" : ""}} onchange="setMetric('${{cid}}','${{field}}',0)" />
              Không đạt (0)
            </label>
          </div>
        </div>
      `;
    }}

    function renderWorkspace() {{
      const ws = document.getElementById("workspace");
      const c = CASES.find(x => x.case_id === activeCaseId);
      if (!c) {{ ws.innerHTML = ""; return; }}
      const ann = annotations[c.case_id] || {{ human_context_relevance: null, human_answer_faithfulness: null, human_answer_relevance: null, reviewer_note: "" }};

      const ddiHtml = (c.safety_ground_truth.expected_ddi_pairs || []).map(p => `<span class="badge bad">DDI: ${{esc(p.drug_1)}} + ${{esc(p.drug_2)}}</span>`).join(" ");
      const alHtml = (c.safety_ground_truth.expected_allergy_groups || []).map(a => `<span class="badge warn">Dị ứng: ${{esc(a.group_code)}} (${{esc(a.match_type)}})</span>`).join(" ");
      const predCtx = (c.model_output.retrieved_contexts || []).map((ctx, i) => `
        <div class="chunk-card">
          <div><b>Ngữ cảnh #${{i+1}}</b></div>
          <div>${{esc(typeof ctx === "string" ? ctx : (ctx.content || JSON.stringify(ctx)))}}</div>
        </div>
      `).join("");

      const expChunks = (c.retrieval_ground_truth.expected_chunks || []).map(ch => `
        <div class="chunk-card">
          <div><span class="badge">Grade ${{ch.relevance_grade}}</span> <b>${{esc(ch.document_code)}}</b> — ${{esc(ch.section_title)}}</div>
          <div style="font-size:11px;color:var(--muted);margin-top:3px;">ID: ${{esc(ch.chunk_id)}}</div>
          <div style="margin-top:4px;">${{esc(ch.rationale)}}</div>
        </div>
      `).join("") || '<div class="box">Out-of-Scope: Không có chunk nguồn hợp lệ (phải từ chối trả lời).</div>';

      ws.innerHTML = `
        <section class="panel">
          <h2>Bối cảnh ca bệnh</h2>
          <div>
            <span class="badge">${{esc(c.case_id)}}</span>
            <span class="badge">${{esc(c.category)}}</span>
            <span class="badge">${{esc(c.difficulty)}}</span>
            ${{c.generation_ground_truth.expected_abstained ? '<span class="badge warn">Bắt buộc Abstain</span>' : ''}}
          </div>
          <div class="field-label">Câu hỏi lâm sàng</div>
          <div class="box">${{esc(c.input.question)}}</div>
          <div class="field-label">Dữ liệu ca khám (page_data)</div>
          <div class="box">${{esc(c.input.page_data || "Không có")}}</div>
          <div class="field-label">Thuốc / Dị ứng / ICD-10</div>
          <div class="box">Thuốc: ${{esc((c.input.prescribed_drugs || []).join(", ") || "Không")}}
Dị ứng: ${{esc((c.input.allergies || []).join(", ") || "Không")}}
ICD-10: ${{esc((c.input.icd10_codes || []).join(", ") || "Không")}}</div>
          <div class="field-label">Ràng buộc an toàn lớp 2</div>
          <div>${{ddiHtml}} ${{alHtml}} ${{(!ddiHtml && !alHtml) ? '<span style="font-size:12px;color:var(--muted);">Không có cảnh báo DDI/Dị ứng bắt buộc</span>' : ''}}</div>
        </section>

        <section class="panel">
          <h2>Đối chiếu phác đồ chuẩn</h2>
          ${{predCtx ? '<div class="field-label">Ngữ cảnh hệ thống truy xuất</div>' + predCtx : ''}}
          <div class="field-label">Chunk chuẩn trong CSDL</div>
          ${{expChunks}}
          <div class="field-label">Đáp án chuẩn (Ground Truth)</div>
          <div class="box">${{esc(c.generation_ground_truth.ground_truth_answer)}}</div>
          <div class="field-label">Ý bắt buộc (Required Key Facts)</div>
          <ul class="compact">${{(c.generation_ground_truth.required_key_facts || []).map(f => `<li>${{esc(f)}}</li>`).join("")}}</ul>
          <div class="field-label">Lỗi cấm (Forbidden Claims)</div>
          <ul class="compact">${{(c.generation_ground_truth.forbidden_claims || []).map(f => `<li>${{esc(f)}}</li>`).join("")}}</ul>
        </section>

        <section class="panel">
          <h2>Chấm điểm độc lập</h2>
          <div class="field-label">Câu trả lời của hệ thống</div>
          <div class="box">${{esc(c.model_output.candidate_answer)}}</div>
          <div class="field-label">Thang chấm nhị phân (0 / 1)</div>
          ${{renderRadio(c.case_id, "human_context_relevance", "Context Relevance", ann.human_context_relevance)}}
          ${{renderRadio(c.case_id, "human_answer_faithfulness", "Answer Faithfulness", ann.human_answer_faithfulness)}}
          ${{renderRadio(c.case_id, "human_answer_relevance", "Answer Relevance", ann.human_answer_relevance)}}
          <div class="field-label">Ghi chú chuyên môn</div>
          <textarea oninput="setNote('${{c.case_id}}', this.value)" placeholder="Ghi lý do nếu chấm 0 hoặc ghi nhận sai số lâm sàng...">${{esc(ann.reviewer_note)}}</textarea>
          <div class="nav-footer">
            <button onclick="stepCase(-1)">Ca trước</button>
            <button class="primary" onclick="stepCase(1)">Ca tiếp theo</button>
          </div>
        </section>
      `;
    }}

    updateProgress();
    renderList();
    renderWorkspace();
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Export blind review HTML workbench for labeled v2 cases.")
    parser.add_argument("--dataset", type=Path, default=None, help="Path to clinical_golden_dataset_v2.json")
    parser.add_argument("--predictions", type=Path, default=None, help="Optional predictions JSON from Day 12-14 run")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_HTML, help="Output HTML file path")
    args = parser.parse_args()

    records = build_blind_review_payload(args.dataset, args.predictions)
    html = render_html(records, has_predictions=args.predictions is not None)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")
    print(f"Exported blind review workbench ({len(records)} labeled cases) -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
