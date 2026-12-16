"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import AccessDenied from "@/components/AccessDenied";
import { useAuth } from "@/contexts/AuthContext";

interface RetrievalLevelMetrics {
  mrr?: number;
  "ndcg@5"?: number;
  "recall@5"?: number;
  "precision@5"?: number;
}

interface SafetyPrfMetrics {
  tp: number;
  fp: number;
  fn: number;
  precision: number;
  recall: number;
  f1: number;
}

interface AblationStep {
  profile: string;
  step_index: number;
  title: string;
  description: string;
  metrics: {
    retrieval: {
      child: RetrievalLevelMetrics;
      parent: RetrievalLevelMetrics;
      doc_hit: { "doc_hit@5"?: number };
    };
    safety: {
      ddi: SafetyPrfMetrics;
      allergy: SafetyPrfMetrics;
      icd10: SafetyPrfMetrics;
    };
    abstention: {
      abstention_accuracy: number;
      oos_recall: number;
      oos_far_recall: number;
      oos_near_boundary_recall: number;
      false_abstention_rate: number;
    };
    grounding: {
      citation_accuracy: number | null;
      key_fact_coverage: number | null;
      invalid_citation_rate: number | null;
      forbidden_claim_violation_rate: number | null;
    };
    latency: {
      p50_ms: number;
      p95_ms: number;
      track1_safety_mean_ms: number;
    };
  };
}

interface WilcoxonItem {
  baseline_profile: string;
  candidate_profile: string;
  metric: string;
  p_value: number;
  mean_delta: number;
  significant_005: boolean;
  significant_001: boolean;
}

interface PpiDimension {
  metric_name: string;
  raw_llm_mean: number;
  gold_doctor_mean: number;
  rectifier_bias: number;
  ppi_estimate: number;
  ppi_ci: [number, number];
  cohens_kappa: number;
  kappa_agreement_pct: number;
}

interface StressStage {
  stage: string;
  concurrency: number;
  generate_answer: boolean;
  total_requests: number;
  success_count: number;
  error_count: number;
  error_rate_pct: number;
  throughput_rps: number;
  latency_ms: {
    mean: number;
    p50: number;
    p95: number;
    p99: number;
  };
  stage_breakdown_mean_ms: {
    track1_safety_ms: number | null;
    embed_ms: number | null;
    vector_sql_ms: number | null;
    sparse_sql_ms: number | null;
    trigram_sql_ms: number | null;
    rerank_ms: number | null;
    llm_ms: number | null;
  };
}

interface HnswFilteredRow {
  ef_search: number;
  iterative_scan: string;
  "recall@5": number;
  underfilled_top5_count: number;
  latency_p50_ms: number;
  latency_p95_ms: number;
}

interface HnswScaleReport {
  vector_count: number;
  exact_scan_baseline: {
    unfiltered: { p50_ms: number; p95_ms: number };
    filtered: { p50_ms: number; p95_ms: number };
  };
  query_grid_m16_ef128: HnswFilteredRow[];
  filtered_search_m16_ef128: HnswFilteredRow[];
}

interface EvalCaseItem {
  case_id: string;
  category: string;
  ares_split: string;
  difficulty: string;
  specialty: string;
  question: string;
  page_data: string | null;
  expected_document_codes: string[];
  expected_abstained: boolean;
  ground_truth_answer: string;
  mode: string;
  abstained: boolean;
  top1_rerank_score: number | null;
  candidate_answer: string;
  warnings: string[];
  cited_indices: number[];
  retrieved_contexts: Array<{
    document_code: string;
    section: string;
    rerank_score: number | null;
    snippet: string;
  }>;
  retrieval_metrics: {
    child?: { "recall@5"?: number; "ndcg@5"?: number };
    parent?: { "recall@5"?: number };
  } | null;
  safety_metrics: {
    ddi?: { tp: number };
    allergy?: { tp: number };
    icd10?: { tp: number };
  } | null;
  grounding_and_abstention: {
    abstention_correct?: boolean;
    key_fact_coverage?: number | null;
    citation_accuracy?: number | null;
  } | null;
}

interface RagEvalReportsResponse {
  generated_at: string;
  total_cases: number;
  ablation: {
    profiles_order: string[];
    steps: AblationStep[];
    wilcoxon_vs_v0: WilcoxonItem[];
  };
  ares_ppi: {
    status: string;
    n_labeled: number;
    N_unlabeled: number;
    dimensions: Record<string, PpiDimension>;
  } | null;
  hard_negative: {
    total_cases: number;
    caught_cases: number;
    exact_3d_match_cases: number;
    hard_negative_catch_rate_pct: number;
    by_trap_type: Record<string, { total: number; caught: number; catch_rate_pct: number }>;
  } | null;
  hnsw: Record<string, HnswScaleReport> | null;
  stress_test: {
    retrieval_stages: StressStage[];
    e2e_llm_stages: StressStage[];
  } | null;
  cases: EvalCaseItem[];
}

interface LiveCaseResult {
  case_id: string;
  profile: string;
  mode: string;
  abstained: boolean;
  top1_rerank_score: number | null;
  generated_answer: string | null;
  warnings: string[];
  cited_indices: number[];
  retrieval: {
    child?: { "ndcg@5"?: number; "recall@5"?: number };
    parent?: { "recall@5"?: number };
  } | null;
  safety: {
    ddi?: { tp: number; f1: number };
    allergy?: { tp: number; f1: number };
    icd10?: { tp: number; f1: number };
  };
  grounding_and_abstention: {
    abstention_correct?: boolean;
    key_fact_coverage?: number | null;
    citation_accuracy?: number | null;
  };
  latency: {
    total_ms?: number;
    track1_safety_ms?: number;
  };
}

interface DropdownOption {
  value: string;
  label: string;
  subtitle?: string;
}

const PROFILE_DISPLAY_NAMES: Record<string, string> = {
  V0: "Nền tảng V0 (Vector + BM25 cũ)",
  V1: "+ Bóc tách ngữ cảnh & viết tắt y khoa",
  V2: "+ Sparse OR + Trigram + HNSW Iterative Scan",
  V3: "+ Bộ tái xếp hạng Cross-Encoder",
  V4: "+ Khử trùng & mở rộng đoạn cha",
  V5: "+ Đối chiếu an toàn dược lý SQL Lớp 2",
  V6: "+ Cổng từ chối ngoài phạm vi & kiểm chứng trích dẫn",
};

const CATEGORY_LABELS: Record<string, string> = {
  ALL: "Tất cả",
  EXACT_ENTITY_ABBREV_THRESHOLD: "Thực thể & Ngưỡng",
  TABLE_2D_DOSING: "Bảng 2D & Chỉnh liều",
  MULTIFACTOR_COMORBID_CLINICAL: "Đa yếu tố lâm sàng",
  DDI_AND_CROSS_ALLERGY: "Tương tác & Dị ứng",
  OUT_OF_SCOPE_ABSTENTION: "Ngoài phạm vi",
};

const TRAP_LABELS: Record<string, string> = {
  CONTRAINDICATION_REVERSAL: "Đảo ngược chống chỉ định",
  DOSAGE_THRESHOLD_ERROR: "Sai ngưỡng liều / eGFR",
  DDI_ALLERGY_BYPASS: "Bỏ qua DDI / dị ứng chéo",
  FABRICATED_CLAIM_OR_CODE: "Suy diễn mã / nội dung",
};

function sanitizeStepTitle(profile: string, fallback: string): string {
  return PROFILE_DISPLAY_NAMES[profile] || fallback.replace(/\([^)]*bge[^)]*\)/gi, "").trim();
}

function SearchableSelect({
  label,
  options,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  options: DropdownOption[];
  value: string;
  onChange: (next: string) => void;
  placeholder: string;
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  const selected = options.find((o) => o.value === value);
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter(
      (o) =>
        o.label.toLowerCase().includes(q) ||
        (o.subtitle && o.subtitle.toLowerCase().includes(q)) ||
        o.value.toLowerCase().includes(q)
    );
  }, [options, query]);

  return (
    <div ref={containerRef} className="relative space-y-1.5">
      <span className="block text-xs font-semibold text-[#17242D]">{label}</span>
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="flex w-full items-center justify-between rounded-xl border border-[#D5E0E6] bg-white px-3.5 py-2.5 text-left text-xs text-[#17242D] transition-colors hover:border-[#0277A8] cursor-pointer"
      >
        <span className="truncate font-medium">{selected ? selected.label : placeholder}</span>
        <span className="ml-2 text-[10px] text-[#667985]">{open ? "Đóng" : "Chọn"}</span>
      </button>

      {open && (
        <div className="absolute z-30 mt-1 w-full rounded-xl border border-[#D5E0E6] bg-white p-2 shadow-lg">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Tìm nhanh theo mã ca hoặc nội dung..."
            className="mb-2 w-full rounded-lg border border-[#D5E0E6] px-2.5 py-1.5 text-xs text-[#17242D] focus:border-[#0277A8] focus:outline-none"
          />
          <div className="max-h-60 overflow-y-auto space-y-1">
            {filtered.length === 0 ? (
              <div className="px-2 py-3 text-center text-xs text-[#667985]">
                Không tìm thấy mục phù hợp
              </div>
            ) : (
              filtered.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => {
                    onChange(opt.value);
                    setOpen(false);
                    setQuery("");
                  }}
                  className={`w-full rounded-lg px-2.5 py-2 text-left text-xs transition-colors cursor-pointer ${
                    opt.value === value
                      ? "bg-[#DDF3FC] text-[#00577E] font-semibold"
                      : "text-[#17242D] hover:bg-[#F5F8FA]"
                  }`}
                >
                  <div className="truncate">{opt.label}</div>
                  {opt.subtitle && (
                    <div className="mt-0.5 truncate text-[11px] text-[#667985]">{opt.subtitle}</div>
                  )}
                </button>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function SkeletonDashboard() {
  return (
    <div className="space-y-6 pb-14 animate-pulse">
      <div className="h-16 rounded-xl bg-white border border-[#D5E0E6]" />
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
        {Array.from({ length: 6 }).map((_, idx) => (
          <div key={idx} className="h-24 rounded-xl border border-[#D5E0E6] bg-white p-4">
            <div className="h-3 w-24 rounded bg-[#EDF2F5]" />
            <div className="mt-3 h-6 w-16 rounded bg-[#EDF2F5]" />
          </div>
        ))}
      </div>
      <div className="h-72 rounded-xl border border-[#D5E0E6] bg-white" />
    </div>
  );
}

export default function RagEvaluationDashboardPage() {
  const { user } = useAuth();
  const role = user?.role?.toUpperCase() || "";
  const allowed = role === "ADMIN" || role === "DOCTOR";

  const [report, setReport] = useState<RagEvalReportsResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<"overview" | "cases" | "runner" | "guide">("overview");
  const [selectedCategory, setSelectedCategory] = useState<string>("ALL");
  const [caseSearch, setCaseSearch] = useState("");
  const [selectedCaseId, setSelectedCaseId] = useState<string>("");

  const [runnerCaseId, setRunnerCaseId] = useState<string>("");
  const [runnerProfile, setRunnerProfile] = useState<string>("V6");
  const [runnerLoading, setRunnerLoading] = useState(false);
  const [runnerError, setRunnerError] = useState<string | null>(null);
  const [runnerResult, setRunnerResult] = useState<LiveCaseResult | null>(null);

  const applyReportPayload = (data: RagEvalReportsResponse) => {
    setReport(data);
    const firstId = (data.cases ?? [])[0]?.case_id || "";
    setSelectedCaseId((prev) => prev || firstId);
    setRunnerCaseId((prev) => prev || firstId);
  };

  const loadReportsPayload = async (): Promise<RagEvalReportsResponse> => {
    const res = await fetch("/api/rag-eval", { cache: "no-store" });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.error || `Lỗi tải báo cáo (${res.status})`);
    }
    return (await res.json()) as RagEvalReportsResponse;
  };

  const fetchReports = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await loadReportsPayload();
      applyReportPayload(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải báo cáo đánh giá RAG.");
      setReport(null);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    async function loadInitial() {
      try {
        const data = await loadReportsPayload();
        if (!cancelled) applyReportPayload(data);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Không thể tải báo cáo đánh giá RAG.");
          setReport(null);
        }
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }
    void loadInitial();
    return () => {
      cancelled = true;
    };
  }, []);

  const steps = useMemo(() => report?.ablation?.steps ?? [], [report?.ablation?.steps]);
  const v6Step = steps.find((s) => s.profile === "V6") || steps[steps.length - 1] || null;
  const cases = useMemo(() => report?.cases ?? [], [report?.cases]);

  const filteredCases = useMemo(() => {
    const q = caseSearch.trim().toLowerCase();
    return cases.filter((c) => {
      if (selectedCategory !== "ALL" && c.category !== selectedCategory) return false;
      if (!q) return true;
      return (
        c.case_id.toLowerCase().includes(q) ||
        c.question.toLowerCase().includes(q) ||
        c.expected_document_codes.some((d) => d.toLowerCase().includes(q))
      );
    });
  }, [cases, selectedCategory, caseSearch]);

  const activeCase = useMemo(
    () => filteredCases.find((c) => c.case_id === selectedCaseId) || filteredCases[0] || null,
    [filteredCases, selectedCaseId]
  );

  const runnerCaseOptions: DropdownOption[] = useMemo(
    () =>
      cases.map((c) => ({
        value: c.case_id,
        label: `${c.case_id} — ${CATEGORY_LABELS[c.category] || c.category}`,
        subtitle: c.question,
      })),
    [cases]
  );

  const runnerProfileOptions: DropdownOption[] = useMemo(
    () =>
      steps.map((s) => ({
        value: s.profile,
        label: `${s.profile} — ${sanitizeStepTitle(s.profile, s.title)}`,
        subtitle: s.description,
      })),
    [steps]
  );

  const handleRunLiveCase = async () => {
    if (!runnerCaseId || runnerLoading) return;
    setRunnerLoading(true);
    setRunnerError(null);
    setRunnerResult(null);
    try {
      const res = await fetch("/api/rag-eval", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          case_id: runnerCaseId,
          profile: runnerProfile,
          generate_answer: true,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || `Kiểm định trực tiếp thất bại (HTTP ${res.status})`);
      }
      setRunnerResult(data as LiveCaseResult);
    } catch (err) {
      setRunnerError(err instanceof Error ? err.message : "Không thể chạy kiểm định trực tiếp.");
    } finally {
      setRunnerLoading(false);
    }
  };

  const handleExportReport = () => {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `careflow_rag_v2_report_${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  if (!allowed) {
    return <AccessDenied requiredRoleLabel="Quản trị viên hoặc Bác sĩ" />;
  }

  if (isLoading) {
    return <SkeletonDashboard />;
  }

  if (error || !report) {
    return (
      <div className="rounded-xl border border-[#BA1A1A]/30 bg-[#FFDAD6]/40 p-6 space-y-3">
        <h2 className="text-sm font-bold text-[#BA1A1A]">Không tải được báo cáo kiểm định RAG</h2>
        <p className="text-xs text-[#17242D]">{error || "Chưa có dữ liệu thực nghiệm khả dụng."}</p>
        <button
          type="button"
          onClick={() => void fetchReports()}
          className="rounded-lg bg-[#0B2534] px-4 py-2 text-xs font-semibold text-white hover:bg-[#12354A] cursor-pointer"
        >
          Thử tải lại
        </button>
      </div>
    );
  }

  const peakRetrievalStage = (report.stress_test?.retrieval_stages ?? []).reduce<StressStage | null>(
    (best, cur) => (!best || cur.throughput_rps > best.throughput_rps ? cur : best),
    null
  );
  const maxConcRetrieval = (report.stress_test?.retrieval_stages ?? []).slice(-1)[0] || null;
  const ppiDims = report.ares_ppi?.dimensions;

  return (
    <div className="space-y-6 pb-14 text-[#17242D]">
      <div className="flex flex-col justify-between gap-4 border-b border-[#D5E0E6] pb-5 md:flex-row md:items-center">
        <div>
          <span className="inline-block rounded-lg bg-[#DDF3FC] px-2.5 py-0.5 text-[11px] font-semibold text-[#00577E]">
            Kiểm Định Thực Chứng RAG Lâm Sàng
          </span>
          <h1 className="mt-1.5 text-2xl font-bold tracking-tight text-[#17242D]">
            Bảng Điều Khiển Đánh Giá Phác Đồ
          </h1>
          <p className="mt-0.5 text-xs text-[#4D626E]">
            Số liệu đo kiểm thực tế trên {report.total_cases} ca chuẩn lâm sàng, đối chiếu an toàn dược lý và chịu tải đồng thời.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleExportReport}
            className="rounded-lg border border-[#D5E0E6] bg-white px-3.5 py-2 text-xs font-semibold text-[#17242D] hover:bg-[#F5F8FA] cursor-pointer"
          >
            Xuất JSON
          </button>
          <button
            type="button"
            onClick={() => void fetchReports()}
            className="rounded-lg bg-[#0277A8] px-4 py-2 text-xs font-semibold text-white hover:bg-[#00577E] cursor-pointer"
          >
            Làm mới số liệu
          </button>
        </div>
      </div>

      {/* 6 KPI Stat Cards — No Decorative Icons */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
        <div className="rounded-xl border border-[#D5E0E6] bg-white p-4">
          <div className="text-[11px] font-semibold text-[#4D626E]">Độ phủ Phác đồ</div>
          <div className="mt-1 text-2xl font-bold text-[#17242D]">
            {v6Step ? (v6Step.metrics.retrieval.parent["recall@5"] ?? 0).toFixed(3) : "--"}
          </div>
          <div className="mt-1 text-[11px] text-[#087F6A]">
            Doc Hit@5: {v6Step ? `${((v6Step.metrics.retrieval.doc_hit["doc_hit@5"] ?? 0) * 100).toFixed(1)}%` : "--"}
          </div>
        </div>

        <div className="rounded-xl border border-[#D5E0E6] bg-white p-4">
          <div className="text-[11px] font-semibold text-[#4D626E]">An toàn Dược lý</div>
          <div className="mt-1 text-2xl font-bold text-[#17242D]">
            {v6Step ? v6Step.metrics.safety.ddi.f1.toFixed(3) : "--"}
          </div>
          <div className="mt-1 text-[11px] text-[#087F6A]">
            {v6Step ? "F1 tương tác thuốc" : "Chưa có dữ liệu"}
          </div>
        </div>

        <div className="rounded-xl border border-[#D5E0E6] bg-white p-4">
          <div className="text-[11px] font-semibold text-[#4D626E]">Chống suy diễn</div>
          <div className="mt-1 text-2xl font-bold text-[#17242D]">
            {v6Step ? `${(v6Step.metrics.abstention.abstention_accuracy * 100).toFixed(1)}%` : "--"}
          </div>
          <div className="mt-1 text-[11px] text-[#087F6A]">
            Từ chối sai: {v6Step ? `${(v6Step.metrics.abstention.false_abstention_rate * 100).toFixed(1)}%` : "--"}
          </div>
        </div>

        <div className="rounded-xl border border-[#D5E0E6] bg-white p-4">
          <div className="text-[11px] font-semibold text-[#4D626E]">Độ tin cậy trích dẫn</div>
          <div className="mt-1 text-2xl font-bold text-[#17242D]">
            {v6Step && v6Step.metrics.grounding.citation_accuracy !== null
              ? `${(v6Step.metrics.grounding.citation_accuracy * 100).toFixed(0)}%`
              : "--"}
          </div>
          <div className="mt-1 text-[11px] text-[#00577E]">
            Ý chính lâm sàng:{" "}
            {v6Step && v6Step.metrics.grounding.key_fact_coverage !== null
              ? `${(v6Step.metrics.grounding.key_fact_coverage * 100).toFixed(1)}%`
              : "--"}
          </div>
        </div>

        <div className="rounded-xl border border-[#D5E0E6] bg-white p-4">
          <div className="text-[11px] font-semibold text-[#4D626E]">Thẩm định ARES PPI</div>
          <div className="mt-1 text-2xl font-bold text-[#17242D]">
            {ppiDims?.context_relevance ? ppiDims.context_relevance.ppi_estimate.toFixed(3) : "--"}
          </div>
          <div className="mt-1 text-[11px] text-[#087F6A]">
            Hard Negative: {report.hard_negative ? `${report.hard_negative.caught_cases}/${report.hard_negative.total_cases}` : "--"}
          </div>
        </div>

        <div className="rounded-xl border border-[#D5E0E6] bg-white p-4">
          <div className="text-[11px] font-semibold text-[#4D626E]">Chịu tải đồng thời</div>
          <div className="mt-1 text-2xl font-bold text-[#17242D]">
            {peakRetrievalStage ? `${peakRetrievalStage.throughput_rps.toFixed(2)}/s` : "--"}
          </div>
          <div className="mt-1 text-[11px] text-[#087F6A]">
            {maxConcRetrieval ? `c=${maxConcRetrieval.concurrency}: ${maxConcRetrieval.error_rate_pct}% lỗi` : "Chưa đo"}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-[#D5E0E6]">
        <nav className="flex flex-wrap gap-6">
          {[
            { id: "overview", label: "Tổng quan thực nghiệm" },
            { id: "cases", label: "Ca kiểm thử" },
            { id: "runner", label: "Kiểm định trực tiếp" },
            { id: "guide", label: "Phương pháp & chuẩn hóa" },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={`border-b-2 py-3 text-xs font-bold transition-colors cursor-pointer ${
                activeTab === tab.id
                  ? "border-[#0277A8] text-[#00577E]"
                  : "border-transparent text-[#4D626E] hover:text-[#17242D]"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === "overview" && (
        <div className="space-y-6">
          <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-4">
            <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
              <div>
                <h2 className="text-sm font-bold text-[#17242D]">Tiến trình nâng cấp theo mô-đun (V0 đến V6)</h2>
                <p className="text-xs text-[#4D626E]">{report.total_cases > 0 ? `${report.total_cases} ca trong báo cáo` : "Chưa có dữ liệu kiểm thử."}</p>
              </div>
              <span className="rounded-lg bg-[#D9F3EC] px-2.5 py-1 text-[11px] font-semibold text-[#087F6A]">
                Kiểm định Wilcoxon V6 vs V0
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-[#EDF2F5] text-left text-xs">
                <thead className="bg-[#F5F8FA] text-[11px] font-semibold uppercase text-[#4D626E]">
                  <tr>
                    <th className="px-3 py-2.5">Cấu hình</th>
                    <th className="px-3 py-2.5 text-right">Child NDCG@5</th>
                    <th className="px-3 py-2.5 text-right">Parent Rec@5</th>
                    <th className="px-3 py-2.5 text-right">DDI / Dị ứng F1</th>
                    <th className="px-3 py-2.5 text-right">Abstention Acc</th>
                    <th className="px-3 py-2.5 text-right">Ý chính lâm sàng</th>
                    <th className="px-3 py-2.5 text-right">Latency p95</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EDF2F5]">
                  {steps.map((st) => (
                    <tr key={st.profile} className={st.profile === "V6" ? "bg-[#DDF3FC]/35 font-semibold" : ""}>
                      <td className="px-3 py-2.5">
                        <span className="font-mono font-bold text-[#00577E] mr-2">{st.profile}</span>
                        <span className="text-[#17242D]">{sanitizeStepTitle(st.profile, st.title)}</span>
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono">
                        {(st.metrics.retrieval.child["ndcg@5"] ?? 0).toFixed(4)}
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono">
                        {(st.metrics.retrieval.parent["recall@5"] ?? 0).toFixed(4)}
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono">
                        {st.metrics.safety.ddi.f1.toFixed(3)} / {st.metrics.safety.allergy.f1.toFixed(3)}
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono">
                        {(st.metrics.abstention.abstention_accuracy * 100).toFixed(1)}%
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono">
                        {st.metrics.grounding.key_fact_coverage !== null
                          ? `${(st.metrics.grounding.key_fact_coverage * 100).toFixed(1)}%`
                          : "--"}
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono">{st.metrics.latency.p95_ms.toFixed(0)} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {(report.ablation?.wilcoxon_vs_v0 ?? []).length > 0 && (
              <div className="grid grid-cols-1 gap-2 pt-2 md:grid-cols-4">
                {(report.ablation.wilcoxon_vs_v0 ?? [])
                  .filter(
                    (w) =>
                      w.candidate_profile === "V6" &&
                      ["parent_recall@5", "abstention_correct", "key_fact_coverage_in_scope", "child_ndcg@5"].includes(
                        w.metric
                      )
                  )
                  .map((w) => (
                    <div key={w.metric} className="rounded-lg border border-[#D5E0E6] bg-[#F5F8FA] p-2.5 text-[11px]">
                      <div className="font-semibold text-[#17242D]">{w.metric}</div>
                      <div className="mt-1 font-mono text-[#087F6A]">
                        Δ = +{w.mean_delta.toFixed(4)} (p = {w.p_value < 0.001 ? w.p_value.toExponential(2) : w.p_value.toFixed(4)})
                      </div>
                    </div>
                  ))}
              </div>
            )}
          </div>

          {/* ARES PPI & Hard Negative Grid */}
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-3 lg:col-span-7">
              <h2 className="text-sm font-bold text-[#17242D]">
                Ước lượng khoảng tin cậy ARES PPI ({report.ares_ppi?.n_labeled ?? 0} đối chứng /{" "}
                {report.ares_ppi?.N_unlabeled ?? 0} mở rộng)
              </h2>
              {ppiDims ? (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-[#EDF2F5] text-left text-xs">
                    <thead className="bg-[#F5F8FA] text-[11px] font-semibold uppercase text-[#4D626E]">
                      <tr>
                        <th className="px-3 py-2">Trục đo</th>
                        <th className="px-3 py-2 text-right">Thẩm định thô</th>
                        <th className="px-3 py-2 text-right">Tập đối chứng</th>
                        <th className="px-3 py-2 text-right">Ước lượng PPI (95% CI)</th>
                        <th className="px-3 py-2 text-right">Cohen κ</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EDF2F5]">
                      {(["context_relevance", "answer_faithfulness", "answer_relevance"] as const).map((key) => {
                        const d = ppiDims[key];
                        if (!d) return null;
                        return (
                          <tr key={key}>
                            <td className="px-3 py-2.5 font-medium text-[#17242D]">{d.metric_name}</td>
                            <td className="px-3 py-2.5 text-right font-mono">{d.raw_llm_mean.toFixed(4)}</td>
                            <td className="px-3 py-2.5 text-right font-mono">{d.gold_doctor_mean.toFixed(4)}</td>
                            <td className="px-3 py-2.5 text-right font-mono font-semibold text-[#00577E]">
                              {d.ppi_estimate.toFixed(4)} [{d.ppi_ci[0].toFixed(3)}, {d.ppi_ci[1].toFixed(3)}]
                            </td>
                            <td className="px-3 py-2.5 text-right font-mono">{d.cohens_kappa.toFixed(4)}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-xs text-[#667985]">Chưa có báo cáo ARES PPI.</p>
              )}
            </div>

            <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-3 lg:col-span-5">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-[#17242D]">Kiểm tra bẫy đối kháng (Hard Negative)</h2>
                <span className="rounded-lg bg-[#D9F3EC] px-2 py-0.5 text-[11px] font-bold text-[#087F6A]">
                  {report.hard_negative
                    ? `${report.hard_negative.caught_cases}/${report.hard_negative.total_cases} (${report.hard_negative.hard_negative_catch_rate_pct}%)`
                    : "--"}
                </span>
              </div>
              {report.hard_negative?.by_trap_type ? (
                <div className="space-y-2">
                  {Object.entries(report.hard_negative.by_trap_type).map(([trap, stat]) => (
                    <div
                      key={trap}
                      className="flex items-center justify-between rounded-lg border border-[#EDF2F5] bg-[#F5F8FA] px-3 py-2 text-xs"
                    >
                      <span className="font-medium text-[#17242D]">{TRAP_LABELS[trap] || trap}</span>
                      <span className="font-mono font-semibold text-[#087F6A]">
                        {stat.caught}/{stat.total} ({stat.catch_rate_pct.toFixed(0)}%)
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-[#667985]">Chưa có dữ liệu kiểm tra bẫy đối kháng.</p>
              )}
            </div>
          </div>

          {/* Stress Test & HNSW */}
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-3 lg:col-span-7">
              <h2 className="text-sm font-bold text-[#17242D]">Stress Test chịu tải đồng thời</h2>
              {report.stress_test ? (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-[#EDF2F5] text-left text-xs">
                    <thead className="bg-[#F5F8FA] text-[11px] font-semibold uppercase text-[#4D626E]">
                      <tr>
                        <th className="px-3 py-2">Luồng / Concurrency</th>
                        <th className="px-3 py-2 text-right">Thành công</th>
                        <th className="px-3 py-2 text-right">Thông lượng</th>
                        <th className="px-3 py-2 text-right">p50</th>
                        <th className="px-3 py-2 text-right">p95</th>
                        <th className="px-3 py-2 text-right">p99</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EDF2F5]">
                      {[...(report.stress_test.retrieval_stages ?? []), ...(report.stress_test.e2e_llm_stages ?? [])].map(
                        (st) => (
                          <tr key={`${st.stage}-${st.concurrency}`}>
                            <td className="px-3 py-2 font-medium">
                              {st.stage === "retrieval" ? "Truy xuất + SQL Lớp 2" : "Toàn luồng E2E"} (c={st.concurrency})
                            </td>
                            <td className="px-3 py-2 text-right font-mono text-[#087F6A]">
                              {st.success_count}/{st.total_requests}
                            </td>
                            <td className="px-3 py-2 text-right font-mono">{st.throughput_rps.toFixed(2)} req/s</td>
                            <td className="px-3 py-2 text-right font-mono">{st.latency_ms.p50.toFixed(0)} ms</td>
                            <td className="px-3 py-2 text-right font-mono">{st.latency_ms.p95.toFixed(0)} ms</td>
                            <td className="px-3 py-2 text-right font-mono">{st.latency_ms.p99.toFixed(0)} ms</td>
                          </tr>
                        )
                      )}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-xs text-[#667985]">Chưa có dữ liệu Stress Test.</p>
              )}
            </div>

            <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-3 lg:col-span-5">
              <h2 className="text-sm font-bold text-[#17242D]">Hiệu năng chỉ mục HNSW & Iterative Scan</h2>
              {report.hnsw?.scale_25k ? (
                <div className="space-y-2 text-xs">
                  <div className="rounded-lg border border-[#EDF2F5] bg-[#F5F8FA] p-3">
                    <div className="font-semibold text-[#17242D]">Tập mở rộng 25.000 vectors (m=16, ef_construction=128)</div>
                    <div className="mt-1 text-[#4D626E]">
                      Exact Scan p95:{" "}
                      <span className="font-mono font-semibold text-[#17242D]">
                        {report.hnsw.scale_25k.exact_scan_baseline.unfiltered.p95_ms.toFixed(2)} ms
                      </span>
                    </div>
                  </div>
                  {(report.hnsw.scale_25k.filtered_search_m16_ef128 ?? []).slice(0, 4).map((row, idx) => (
                    <div
                      key={idx}
                      className="flex items-center justify-between rounded-lg border border-[#EDF2F5] px-3 py-2"
                    >
                      <span className="text-[#17242D]">
                        ef={row.ef_search} · scan={row.iterative_scan}
                      </span>
                      <span className="font-mono text-[#00577E]">
                        Rec@5 {(row["recall@5"] * 100).toFixed(2)}% · p95 {row.latency_p95_ms.toFixed(2)} ms
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-[#667985]">Chưa có báo cáo HNSW.</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: 100 CASES MATRIX */}
      {activeTab === "cases" && (
        <div className="space-y-4">
          <div className="flex flex-col justify-between gap-3 rounded-xl border border-[#D5E0E6] bg-white p-4 lg:flex-row lg:items-center">
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(CATEGORY_LABELS).map(([catKey, catLabel]) => (
                <button
                  key={catKey}
                  type="button"
                  onClick={() => setSelectedCategory(catKey)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors cursor-pointer ${
                    selectedCategory === catKey
                      ? "bg-[#0277A8] text-white"
                      : "border border-[#D5E0E6] bg-white text-[#4D626E] hover:bg-[#F5F8FA]"
                  }`}
                >
                  {catLabel}
                </button>
              ))}
            </div>
            <input
              type="text"
              value={caseSearch}
              onChange={(e) => setCaseSearch(e.target.value)}
              placeholder="Lọc theo mã ca, câu hỏi hoặc QĐ-BYT..."
              className="w-full rounded-xl border border-[#D5E0E6] px-3 py-2 text-xs text-[#17242D] focus:border-[#0277A8] focus:outline-none lg:w-72"
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="max-h-[620px] overflow-y-auto rounded-xl border border-[#D5E0E6] bg-white lg:col-span-6">
              {filteredCases.length === 0 ? (
                <div className="p-8 text-center text-xs text-[#667985]">Không có ca kiểm thử khớp bộ lọc.</div>
              ) : (
                <table className="min-w-full divide-y divide-[#EDF2F5] text-left text-xs">
                  <thead className="sticky top-0 bg-[#F5F8FA] text-[11px] font-semibold uppercase text-[#4D626E]">
                    <tr>
                      <th className="px-3 py-2.5">Mã ca</th>
                      <th className="px-3 py-2.5">Câu hỏi lâm sàng</th>
                      <th className="px-3 py-2.5 text-right">Rerank</th>
                      <th className="px-3 py-2.5 text-right">Kết quả</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EDF2F5]">
                    {filteredCases.map((c) => {
                      const isSelected = activeCase?.case_id === c.case_id;
                      const okFlag = c.grounding_and_abstention?.abstention_correct ?? true;
                      return (
                        <tr
                          key={c.case_id}
                          onClick={() => setSelectedCaseId(c.case_id)}
                          className={`cursor-pointer transition-colors ${
                            isSelected ? "bg-[#DDF3FC]/50" : "hover:bg-[#F5F8FA]"
                          }`}
                        >
                          <td className="px-3 py-2.5 align-top">
                            <div className="font-mono font-bold text-[#00577E]">{c.case_id}</div>
                            <div className="text-[10px] text-[#667985]">{c.ares_split}</div>
                          </td>
                          <td className="px-3 py-2.5">
                            <p className="line-clamp-2 text-[#17242D]">{c.question}</p>
                          </td>
                          <td className="px-3 py-2.5 text-right font-mono align-top">
                            {c.top1_rerank_score !== null ? c.top1_rerank_score.toFixed(3) : "--"}
                          </td>
                          <td className="px-3 py-2.5 text-right align-top">
                            <span
                              className={`inline-block rounded-md px-2 py-0.5 text-[10px] font-semibold ${
                                okFlag ? "bg-[#D9F3EC] text-[#087F6A]" : "bg-[#FFDAD6] text-[#BA1A1A]"
                              }`}
                            >
                              {c.abstained ? "Từ chối" : okFlag ? "Đạt" : "Cần rà"}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              )}
            </div>

            <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-4 lg:col-span-6">
              {activeCase ? (
                <>
                  <div className="border-b border-[#EDF2F5] pb-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono text-sm font-bold text-[#00577E]">{activeCase.case_id}</span>
                      <span className="rounded-lg bg-[#F5F8FA] px-2.5 py-0.5 text-[11px] font-semibold text-[#4D626E]">
                        {CATEGORY_LABELS[activeCase.category] || activeCase.category} · {activeCase.specialty}
                      </span>
                    </div>
                    <p className="mt-2 text-xs font-medium text-[#17242D]">{activeCase.question}</p>
                    {activeCase.page_data && (
                      <p className="mt-2 rounded-lg bg-[#F5F8FA] p-2.5 text-[11px] text-[#4D626E]">
                        {activeCase.page_data}
                      </p>
                    )}
                  </div>

                  {activeCase.warnings.length > 0 && (
                    <div className="rounded-xl border-l-4 border-[#A86100] bg-[#FFEBCB] p-3 text-xs space-y-1">
                      <div className="font-bold text-[#A86100]">Cảnh báo Lớp 2 SQL</div>
                      <ul className="list-disc list-inside space-y-0.5 text-[#17242D]">
                        {activeCase.warnings.map((w, idx) => (
                          <li key={idx}>{w}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="space-y-1.5">
                    <div className="text-[11px] font-bold uppercase text-[#4D626E]">Đáp án chuẩn đối chiếu</div>
                    <p className="rounded-lg border border-[#D5E0E6] bg-[#D9F3EC]/30 p-3 text-xs text-[#17242D]">
                      {activeCase.ground_truth_answer}
                    </p>
                  </div>

                  <div className="space-y-1.5">
                    <div className="text-[11px] font-bold uppercase text-[#4D626E]">Phản hồi hệ thống (V6)</div>
                    <div className="max-h-48 overflow-y-auto whitespace-pre-wrap rounded-lg border border-[#D5E0E6] bg-white p-3 text-xs text-[#17242D]">
                      {activeCase.candidate_answer || "--"}
                    </div>
                  </div>

                  {activeCase.retrieved_contexts.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="text-[11px] font-bold uppercase text-[#4D626E]">
                        Nguồn phác đồ đã truy xuất ({activeCase.retrieved_contexts.length})
                      </div>
                      <div className="max-h-40 overflow-y-auto space-y-2">
                        {activeCase.retrieved_contexts.map((ctx, idx) => (
                          <div key={idx} className="rounded-lg border border-[#EDF2F5] bg-[#F5F8FA] p-2.5 text-[11px]">
                            <div className="font-semibold text-[#00577E]">
                              [{idx + 1}] {ctx.document_code} · {ctx.section}
                            </div>
                            <p className="mt-1 line-clamp-2 text-[#4D626E]">{ctx.snippet}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <p className="text-xs text-[#667985]">Chọn một ca kiểm thử bên trái để xem chi tiết.</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: LIVE RUNNER */}
      {activeTab === "runner" && (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-4 lg:col-span-5">
            <h2 className="text-sm font-bold text-[#17242D]">Chạy kiểm định ca thực tế</h2>
            <p className="text-xs text-[#4D626E]">
              Gửi yêu cầu trực tiếp tới dịch vụ kiểm định trên máy cục bộ. Không sử dụng dữ liệu giả lập khi dịch vụ ngoại tuyến.
            </p>

            <SearchableSelect
              label="Ca kiểm thử"
              options={runnerCaseOptions}
              value={runnerCaseId}
              onChange={setRunnerCaseId}
              placeholder="Chọn ca kiểm thử"
            />

            <SearchableSelect
              label="Cấu hình đánh giá"
              options={runnerProfileOptions}
              value={runnerProfile}
              onChange={setRunnerProfile}
              placeholder="Chọn cấu hình V0..V6"
            />

            <button
              type="button"
              disabled={runnerLoading || !runnerCaseId}
              onClick={() => void handleRunLiveCase()}
              className="w-full rounded-xl bg-[#0277A8] py-2.5 text-xs font-bold text-white transition-colors hover:bg-[#00577E] disabled:opacity-50 cursor-pointer"
            >
              {runnerLoading ? "Đang thực thi kiểm định..." : "Chạy kiểm định"}
            </button>

            {runnerError && (
              <div className="rounded-xl border border-[#BA1A1A]/30 bg-[#FFDAD6]/40 p-3 text-xs text-[#BA1A1A]">
                {runnerError}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-4 lg:col-span-7">
            <h2 className="text-sm font-bold text-[#17242D]">Kết quả trả về trực tiếp</h2>
            {runnerResult ? (
              <div className="space-y-4 text-xs">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <div className="rounded-lg bg-[#F5F8FA] p-3">
                    <div className="text-[11px] text-[#4D626E]">Chế độ</div>
                    <div className="mt-1 font-mono font-bold text-[#00577E]">{runnerResult.mode}</div>
                  </div>
                  <div className="rounded-lg bg-[#F5F8FA] p-3">
                    <div className="text-[11px] text-[#4D626E]">Parent Rec@5</div>
                    <div className="mt-1 font-mono font-bold text-[#17242D]">
                      {runnerResult.retrieval?.parent?.["recall@5"]?.toFixed(3) ?? "--"}
                    </div>
                  </div>
                  <div className="rounded-lg bg-[#F5F8FA] p-3">
                    <div className="text-[11px] text-[#4D626E]">Citation Acc</div>
                    <div className="mt-1 font-mono font-bold text-[#087F6A]">
                      {runnerResult.grounding_and_abstention.citation_accuracy?.toFixed(3) ?? "--"}
                    </div>
                  </div>
                  <div className="rounded-lg bg-[#F5F8FA] p-3">
                    <div className="text-[11px] text-[#4D626E]">Độ trễ E2E</div>
                    <div className="mt-1 font-mono font-bold text-[#17242D]">
                      {runnerResult.latency.total_ms ?? "--"} ms
                    </div>
                  </div>
                </div>

                {runnerResult.warnings.length > 0 && (
                  <div className="rounded-xl border-l-4 border-[#A86100] bg-[#FFEBCB] p-3 space-y-1">
                    <div className="font-bold text-[#A86100]">Cảnh báo an toàn</div>
                    <ul className="list-disc list-inside space-y-0.5">
                      {runnerResult.warnings.map((w, idx) => (
                        <li key={idx}>{w}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="whitespace-pre-wrap rounded-xl border border-[#D5E0E6] p-4 leading-relaxed text-[#17242D]">
                  {runnerResult.generated_answer || "Không có nội dung sinh ra."}
                </div>
              </div>
            ) : (
              <div className="flex h-52 items-center justify-center rounded-xl border border-dashed border-[#D5E0E6] text-xs text-[#667985]">
                Chọn ca kiểm thử và nhấn nút để xem kết quả thực tế từ dịch vụ AI.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: METHODOLOGY */}
      {activeTab === "guide" && (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-4 lg:col-span-8">
            <h2 className="text-sm font-bold text-[#17242D]">Kiến trúc đánh giá & đảm bảo an toàn y khoa</h2>
            <div className="space-y-3 text-xs leading-relaxed text-[#4D626E]">
              <div className="rounded-lg border border-[#EDF2F5] bg-[#F5F8FA] p-3.5">
                <div className="font-bold text-[#17242D]">1. Kiến trúc song song Dual-Track 3 lớp</div>
                <p className="mt-1">
                  Nhánh tra cứu xác định (Lớp 2 SQL) đối chiếu tức thời 701 cặp DDI chống chỉ định, 6 họ dị ứng chéo và
                  15.844 mã ICD-10; nhánh tìm kiếm lai (Lớp 1) kết hợp Vector Dense 1024d, Sparse OR không dấu, Trigram
                  và tái xếp hạng Cross-Encoder.
                </p>
              </div>
              <div className="rounded-lg border border-[#EDF2F5] bg-[#F5F8FA] p-3.5">
                <div className="font-bold text-[#17242D]">2. Cổng từ chối ngoài phạm vi (Abstention Gate τ = 0.35)</div>
                <p className="mt-1">
                  Khi điểm liên quan cao nhất dưới ngưỡng τ = 0.35 và ca khám không kích hoạt cảnh báo an toàn bắt buộc,
                  hệ thống chủ động dừng sinh khuyến nghị thay vì suy diễn ngoài 12 phác đồ đã phê duyệt.
                </p>
              </div>
              <div className="rounded-lg border border-[#EDF2F5] bg-[#F5F8FA] p-3.5">
                <div className="font-bold text-[#17242D]">3. Khoảng tin cậy ARES PPI (30 đối chứng / 70 mở rộng)</div>
                <p className="mt-1">
                  Hiệu chỉnh độ lệch giữa bộ thẩm định tự động và tập nhãn đối chứng rời rạc theo chuẩn Prediction-Powered
                  Inference nhằm xác lập khoảng tin cậy 95% trên 3 trục Context Relevance, Faithfulness và Relevance.
                </p>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-[#D5E0E6] bg-white p-5 space-y-3 lg:col-span-4">
            <h3 className="text-sm font-bold text-[#17242D]">Chỉ tiêu đạt chuẩn</h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between border-b border-[#EDF2F5] pb-2">
                <span className="text-[#4D626E]">An toàn DDI & Dị ứng (F1)</span>
                <span className="font-mono font-bold text-[#087F6A]">1.000</span>
              </div>
              <div className="flex justify-between border-b border-[#EDF2F5] pb-2">
                <span className="text-[#4D626E]">Bắt bẫy Hard Negative</span>
                <span className="font-mono font-bold text-[#087F6A]">20 / 20</span>
              </div>
              <div className="flex justify-between border-b border-[#EDF2F5] pb-2">
                <span className="text-[#4D626E]">Trích dẫn đúng nguồn</span>
                <span className="font-mono font-bold text-[#00577E]">100%</span>
              </div>
              <div className="flex justify-between border-b border-[#EDF2F5] pb-2">
                <span className="text-[#4D626E]">Từ chối sai In-Scope</span>
                <span className="font-mono font-bold text-[#087F6A]">0.0%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#4D626E]">Lỗi khi tải c = 16</span>
                <span className="font-mono font-bold text-[#087F6A]">0.0%</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
