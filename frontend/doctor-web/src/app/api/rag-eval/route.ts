import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { NextRequest, NextResponse } from "next/server";

export const runtime = "nodejs";

const EVAL_BASE_URL = (process.env.RAG_EVAL_SERVICE_URL || "http://127.0.0.1:8095").replace(/\/$/, "");

function resolveRepoRoot(): string {
  const candidates = [
    path.resolve(/*turbopackIgnore: true*/ process.cwd(), "..", ".."),
    path.resolve(/*turbopackIgnore: true*/ process.cwd()),
  ];
  for (const dir of candidates) {
    if (existsSync(path.join(dir, "docs", "ai-service", "03-benchmarks-and-data"))) {
      return dir;
    }
  }
  return candidates[0];
}

function readJsonOptional<T = Record<string, unknown>>(filePath: string): T | null {
  if (!existsSync(filePath)) return null;
  return JSON.parse(readFileSync(filePath, "utf-8")) as T;
}

function loadLocalReportsPayload() {
  const root = resolveRepoRoot();
  const benchDir = path.join(root, "docs", "ai-service", "03-benchmarks-and-data");
  const datasetPath = path.join(root, "careflow-rag-eval-service", "app", "data", "clinical_golden_dataset_v2.json");

  const ablationRaw = readJsonOptional<{
    generated_at?: string;
    profiles_order?: string[];
    steps?: Array<Record<string, unknown>>;
    wilcoxon_sequential?: unknown[];
    wilcoxon_vs_v0?: unknown[];
  }>(path.join(benchDir, "rag_v2_ablation_report.json"));

  if (!ablationRaw) {
    return null;
  }

  const ppiRaw = readJsonOptional<Record<string, unknown>>(path.join(benchDir, "ares_v2_ppi_report.json"));
  const hnRaw = readJsonOptional<Record<string, unknown>>(path.join(benchDir, "ares_v2_hard_negative_audit.json"));
  const hnswRaw = readJsonOptional<{ scales?: Record<string, unknown> }>(
    path.join(benchDir, "hnsw_pgvector_benchmark_report.json")
  );
  const stressRaw = readJsonOptional<Record<string, unknown>>(path.join(benchDir, "stress_test_v2_report.json"));
  const predsRaw = readJsonOptional<{ predictions?: Array<Record<string, unknown>> }>(
    path.join(benchDir, "predictions_v6_all_100.json")
  );
  const dsRaw = readJsonOptional<{ cases?: Array<Record<string, unknown>> }>(datasetPath);

  const stepsSummary: Array<Record<string, unknown>> = [];
  const v6CaseResults = new Map<string, Record<string, unknown>>();
  for (const step of ablationRaw.steps || []) {
    stepsSummary.push({
      profile: step.profile,
      step_index: step.step_index,
      title: step.title,
      description: step.description,
      metrics: step.metrics,
    });
    if (step.profile === "V6" && Array.isArray(step.case_results)) {
      for (const cr of step.case_results as Array<Record<string, unknown>>) {
        if (typeof cr.case_id === "string") v6CaseResults.set(cr.case_id, cr);
      }
    }
  }

  const predsById = new Map<string, Record<string, unknown>>();
  for (const p of predsRaw?.predictions || []) {
    if (typeof p.case_id === "string") predsById.set(p.case_id, p);
  }

  const cases = (dsRaw?.cases || []).map((c) => {
    const cid = String(c.case_id || "");
    const inp = (c.input || {}) as Record<string, unknown>;
    const retGt = (c.retrieval_ground_truth || {}) as Record<string, unknown>;
    const genGt = (c.generation_ground_truth || {}) as Record<string, unknown>;
    const pred = predsById.get(cid) || {};
    const cr = v6CaseResults.get(cid) || {};
    const rawCtxs = Array.isArray(pred.retrieved_contexts)
      ? (pred.retrieved_contexts as Array<Record<string, unknown>>)
      : [];
    return {
      case_id: cid,
      category: c.category,
      ares_split: c.ares_split,
      difficulty: c.difficulty,
      specialty: inp.specialty,
      question: inp.question,
      page_data: inp.page_data || null,
      expected_document_codes: retGt.expected_document_codes || [],
      expected_abstained: Boolean(genGt.expected_abstained),
      ground_truth_answer: genGt.ground_truth_answer || "",
      mode: pred.mode || cr.mode || "",
      abstained: Boolean(pred.abstained ?? cr.abstained ?? false),
      top1_rerank_score: cr.top1_rerank_score ?? null,
      candidate_answer: pred.candidate_answer || cr.generated_answer || "",
      warnings: Array.isArray(pred.warnings) ? pred.warnings : cr.warnings || [],
      cited_indices: Array.isArray(pred.cited_indices) ? pred.cited_indices : cr.cited_indices || [],
      retrieved_contexts: rawCtxs.slice(0, 5).map((ctx) => ({
        document_code: ctx.document_code || "",
        section: ctx.section || "",
        rerank_score: ctx.rerank_score ?? null,
        snippet: String(ctx.content || "").slice(0, 550),
      })),
      retrieval_metrics: cr.retrieval || null,
      safety_metrics: cr.safety || null,
      grounding_and_abstention: cr.grounding_and_abstention || null,
    };
  });

  return {
    generated_at: ablationRaw.generated_at,
    total_cases: cases.length,
    ablation: {
      profiles_order: ablationRaw.profiles_order || [],
      steps: stepsSummary,
      wilcoxon_sequential: ablationRaw.wilcoxon_sequential || [],
      wilcoxon_vs_v0: ablationRaw.wilcoxon_vs_v0 || [],
    },
    ares_ppi: ppiRaw
      ? {
          generated_at: ppiRaw.generated_at,
          status: ppiRaw.status,
          n_labeled: ppiRaw.n_labeled,
          N_unlabeled: ppiRaw.N_unlabeled,
          overlap_count: ppiRaw.overlap_count,
          dimensions: ppiRaw.dimensions,
        }
      : null,
    hard_negative: hnRaw
      ? {
          generated_at: hnRaw.generated_at,
          total_cases: hnRaw.total_cases,
          caught_cases: hnRaw.caught_cases,
          exact_3d_match_cases: hnRaw.exact_3d_match_cases,
          hard_negative_catch_rate_pct: hnRaw.hard_negative_catch_rate_pct,
          exact_3d_match_rate_pct: hnRaw.exact_3d_match_rate_pct,
          by_trap_type: hnRaw.by_trap_type,
        }
      : null,
    hnsw: hnswRaw?.scales || null,
    stress_test: stressRaw,
    cases,
  };
}

export async function GET() {
  try {
    const upstream = await fetch(`${EVAL_BASE_URL}/api/eval/v2/reports`, {
      cache: "no-store",
      signal: AbortSignal.timeout(2000),
    });
    if (upstream.ok) {
      const data = await upstream.json();
      return NextResponse.json(data, { headers: { "Cache-Control": "no-store" } });
    }
  } catch {
    // Fallback to verified local JSON reports when FastAPI eval worker :8095 is offline
  }

  const localData = loadLocalReportsPayload();
  if (!localData) {
    return NextResponse.json(
      { error: "Chưa tìm thấy báo cáo đánh giá RAG v2 và dịch vụ kiểm định đang tắt." },
      { status: 503, headers: { "Cache-Control": "no-store" } }
    );
  }
  return NextResponse.json(localData, { headers: { "Cache-Control": "no-store" } });
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const upstream = await fetch(`${EVAL_BASE_URL}/api/eval/v2/run-case`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
      signal: AbortSignal.timeout(60_000),
    });
    const text = await upstream.text();
    let parsed: unknown = null;
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = { detail: text };
    }
    return NextResponse.json(parsed, {
      status: upstream.status,
      headers: { "Cache-Control": "no-store" },
    });
  } catch {
    return NextResponse.json(
      { detail: "Dịch vụ kiểm định trực tiếp (cổng 8095) hoặc AI Service chưa khởi chạy." },
      { status: 503, headers: { "Cache-Control": "no-store" } }
    );
  }
}
