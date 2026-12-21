"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/contexts/AuthContext";
import { handoverApi, type ClinicalHandover, type HandoverWorkspace } from "@/lib/handover-api";
import HandoverPicker from "@/components/ui/HandoverPicker";
import { CONSULTATION_STATUS_LABELS } from "@/components/consultation/consultation-constants";
import { actionButtonStyles } from "@/components/ui/action-button-styles";
const labels = { PENDING: "Chờ tiếp nhận", ACCEPTED: "Đã tiếp nhận", REJECTED: "Đã từ chối", CANCELLED: "Đã hủy" };
const empty = { reason: "", situation: "", background: "", assessment: "", recommendation: "" };
const handoverFields = [
  { key: "reason", label: "Lý do bàn giao", error: "Nhập lý do bàn giao.", maxLength: 2000 },
  { key: "situation", label: "S — Tình trạng hiện tại", error: "Nhập tình trạng hiện tại.", maxLength: 4000 },
  { key: "background", label: "B — Tiền sử, dị ứng, xử trí đã làm", error: "Nhập bối cảnh của ca khám.", maxLength: 4000 },
  { key: "assessment", label: "A — Đánh giá và kết quả còn chờ", error: "Nhập đánh giá và kết quả còn chờ.", maxLength: 4000 },
  { key: "recommendation", label: "R — Việc cần tiếp tục, nguy cơ và kế hoạch", error: "Nhập việc cần tiếp tục và kế hoạch.", maxLength: 4000 },
] as const;
const textareaClass = "mt-1 block w-full rounded-lg border bg-white p-2.5 text-sm text-[#17242D] outline-none focus:ring-2 focus:ring-[#DDF3FC] aria-[invalid=true]:border-[#BA1A1A] aria-[invalid=true]:focus:ring-[#FFDAD6] border-[#D5E0E6] focus:border-[#0277A8]";

export default function HandoversPage() {
  const { user } = useAuth();
  const [data, setData] = useState<HandoverWorkspace | null>(null), [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null), [notice, setNotice] = useState<string | null>(null);
  const [caseId, setCaseId] = useState(""), [receiver, setReceiver] = useState("");
  const [form, setForm] = useState(empty), [busy, setBusy] = useState(false);
  const [showRequestErrors, setShowRequestErrors] = useState(false);
  const [showDecisionError, setShowDecisionError] = useState(false);
  const [decision, setDecision] = useState<{ handover: ClinicalHandover; action: "accept" | "reject" | "cancel" } | null>(null), [note, setNote] = useState("");
  const [decisionError, setDecisionError] = useState<string | null>(null);
  const [nextCaseId, setNextCaseId] = useState<string | null>(null);
  const [historyStatus, setHistoryStatus] = useState("ALL");
  const [showForm, setShowForm] = useState(false);
  const hasRequestDraft = Object.values(form).some(value => value.trim());
  const hasUnsavedChanges = hasRequestDraft || !!(decision && note.trim());
  useEffect(() => {
    if (!hasUnsavedChanges) return;
    const beforeUnload = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = "";
    };
    const beforeNavigate = (event: MouseEvent) => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
      if (!(link instanceof HTMLAnchorElement) || link.target === "_blank" || link.hasAttribute("download")) return;
      const target = new URL(link.href);
      if (target.origin !== location.origin || (target.pathname === location.pathname && target.search === location.search)) return;
      if (!window.confirm("Bạn có nội dung chưa gửi. Rời trang và bỏ nội dung này?")) {
        event.preventDefault();
        event.stopPropagation();
      }
    };
    window.addEventListener("beforeunload", beforeUnload);
    document.addEventListener("click", beforeNavigate, true);
    return () => {
      window.removeEventListener("beforeunload", beforeUnload);
      document.removeEventListener("click", beforeNavigate, true);
    };
  }, [hasUnsavedChanges]);
  const load = useCallback(async () => {
    setLoading(true); setError(null);
    try { const result = await handoverApi.workspace(); setData(result.data); }
    catch (e) { setError(e instanceof Error ? e.message : "Không thể tải danh sách bàn giao."); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  const selected = data?.consultations.find(c => c.id === caseId);
  const decisionInvalid = showDecisionError && !note.trim();
  const pending = data?.handovers.filter(h => h.status === "PENDING") ?? [];
  const history = data?.handovers.filter(h => h.status !== "PENDING" && (historyStatus === "ALL" || h.status === historyStatus)) ?? [];
  function changeCase(value: string) {
    setCaseId(value);
    setReceiver("");
    setForm(empty);
    setShowRequestErrors(false);
    setError(null);
    setNotice(null);
    setNextCaseId(null);
  }
  function openDecision(handover: ClinicalHandover, action: "accept" | "reject" | "cancel") {
    setDecision({ handover, action });
    setNote("");
    setShowDecisionError(false);
    setDecisionError(null);
  }
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setShowRequestErrors(true);
    const firstMissing = handoverFields.find(({ key }) => !form[key].trim());
    if (!caseId || !receiver) {
      setError("Cần chọn ca khám và bác sĩ nhận từ danh sách.");
      event.currentTarget.querySelector<HTMLElement>(!caseId ? '[aria-label="Ca khám cần bàn giao"]' : '[aria-label="Bác sĩ nhận bàn giao"]')?.focus();
      return;
    }
    if (firstMissing) {
      const field = event.currentTarget.elements.namedItem(firstMissing.key);
      if (field instanceof HTMLTextAreaElement) requestAnimationFrame(() => field.focus());
      return;
    }
    setBusy(true);
    try { await handoverApi.request({ consultationId: caseId, toDoctorId: receiver, ...form }); setShowRequestErrors(false); setForm(empty); setReceiver(""); await load(); setNotice("Đã gửi bàn giao. Trách nhiệm vẫn thuộc bác sĩ hiện tại cho tới khi bên nhận xác nhận."); }
    catch (e) { setError(e instanceof Error ? e.message : "Không thể gửi bàn giao."); }
    finally { setBusy(false); }
  }
  async function confirmDecision(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!decision) return;
    if (!note.trim()) {
      setShowDecisionError(true);
      const field = event.currentTarget.elements.namedItem("decisionNote");
      if (field instanceof HTMLTextAreaElement) requestAnimationFrame(() => field.focus());
      return;
    }
    setBusy(true); setDecisionError(null);
    try { await handoverApi.decide(decision.handover.id, decision.action, note); setDecision(null); setNote(""); setShowDecisionError(false); await load(); setNotice("Đã lưu quyết định bàn giao."); }
    catch (e) { setDecisionError(e instanceof Error ? e.message : "Không thể xử lý bàn giao."); }
    finally { setBusy(false); }
  }
  function renderHandover(h: ClinicalHandover) {
    const content = <>
      <dl className="text-sm space-y-2">{([['reason','Lý do'],['situation','S — Tình trạng'],['background','B — Bối cảnh'],['assessment','A — Đánh giá'],['recommendation','R — Kế hoạch']] as const).map(([key,label]) => <div key={key}><dt className="font-semibold">{label}</dt><dd className="whitespace-pre-wrap">{h[key]}</dd></div>)}</dl>
          <p className="text-xs text-gray-500">Gửi lúc {new Date(h.createdAt).toLocaleString('vi-VN')}{h.decidedAt && ` · Xử lý lúc ${new Date(h.decidedAt).toLocaleString('vi-VN')}`}</p>
          {h.decisionNote && <p className="text-sm whitespace-pre-wrap">Ghi nhận: {h.decisionNote}</p>}
    </>;
    return <article key={h.id} className="bg-white border rounded-xl p-5 space-y-3">
          <div className="flex flex-wrap justify-between gap-2"><h3 className="font-semibold">{h.fromDoctorName} → {h.toDoctorName}</h3><span className="text-sm bg-purple-50 px-3 py-1 rounded-lg">{labels[h.status]}</span></div>
          <p className="font-medium">{h.patientName || "Đối chiếu mã người bệnh bên dưới"}</p>
          <p className="text-sm break-all">Ca {h.consultationId} · Bệnh nhân {h.patientId} · {h.roomId}</p>
          {h.exceptional && <p className="text-sm text-amber-800">Tiếp quản ngoại lệ do điều phối chuyên môn khởi tạo.</p>}
          {h.status === 'PENDING' && <div className="flex gap-2 flex-wrap">
            {h.toDoctorId === user?.id && <><button type="button" disabled={busy} onClick={() => openDecision(h, 'accept')} className={actionButtonStyles.primary}>Tiếp nhận bàn giao</button><button type="button" disabled={busy} onClick={() => openDecision(h, 'reject')} className={actionButtonStyles.danger}>Từ chối</button></>}
            {(h.fromDoctorId === user?.id || h.initiatedBy === user?.id || data?.coordinator) && <button type="button" disabled={busy} onClick={() => openDecision(h, 'cancel')} className={actionButtonStyles.danger}>Hủy yêu cầu</button>}
          </div>}
          {h.status === "PENDING" ? <div className="space-y-3">{content}</div> : <details className="space-y-3"><summary className="cursor-pointer text-sm font-medium">Chi tiết bàn giao</summary>{content}</details>}
          {h.status === 'ACCEPTED' && data?.consultations.some(c => c.id === h.consultationId && c.doctorId === user?.id) && <Link className={actionButtonStyles.quiet} href={`/consultation/${h.consultationId}`}>Tiếp tục ca đã nhận</Link>}
    </article>;
  }
  return <div className="space-y-6 max-w-6xl mx-auto pb-10">
    <div className="flex flex-wrap justify-between items-start gap-4"><div><h1 className="text-2xl font-bold">Bàn giao ca khám</h1><p className="text-sm text-gray-600 mt-2">Bác sĩ nhận xác nhận trách nhiệm trên cùng ca khám. Giữ nguyên phiếu, số thứ tự và tác giả hồ sơ trước đó.</p></div><button type="button" onClick={() => void load()} disabled={busy || loading} className={actionButtonStyles.secondary}>Tải lại</button></div>
    {error && <p role="alert" className="border border-red-200 bg-red-50 p-3 rounded-lg text-red-800">{error}</p>}
    {notice && <p role="status" className="bg-green-50 border border-green-200 p-3 rounded-lg">{notice}</p>}
    {loading ? <div aria-label="Đang tải bàn giao" className="h-44 bg-primary-50 rounded-xl animate-pulse" /> : !data ? <p>Không thể tải dữ liệu. Vui lòng thử lại.</p> : <>
      <section aria-label="Yêu cầu cần xử lý" className="space-y-3">
        <h2 className="text-lg font-semibold">Cần xử lý ({pending.length})</h2>
        <p className="text-sm text-gray-600">Yêu cầu đến để tiếp nhận hoặc từ chối; yêu cầu đã gửi có thể hủy khi còn chờ.</p>
        {pending.length === 0 ? <p className="text-sm text-gray-600">Không có yêu cầu chờ xử lý.</p> : pending.map(renderHandover)}
      </section>
      <details open={showForm} onToggle={event => setShowForm(event.currentTarget.open)} className="rounded-xl border bg-white p-5">
        <summary className="cursor-pointer text-lg font-semibold">Gửi bàn giao</summary>
        {data.consultations.length === 0 ? <p className="mt-4 text-sm text-gray-600">Bạn chưa có ca khám để bàn giao.</p> : <form noValidate onSubmit={submit} className="bg-white border rounded-xl p-5 space-y-4">
        {data.coordinator && <p className="text-sm text-purple-800 bg-purple-50 p-3 rounded-lg">Bạn có quyền điều phối chuyên môn cùng phòng. Khi gửi thay bác sĩ phụ trách, hệ thống ghi rõ đây là yêu cầu tiếp quản ngoại lệ.</p>}
        <HandoverPicker label="Ca khám cần bàn giao" value={caseId} onChange={value => { if (value === caseId) return; if (hasRequestDraft) setNextCaseId(value); else changeCase(value); }} options={data.consultations.map(c => ({ value: c.id, label: `${c.doctorName || c.doctorId} · ${c.patientName || c.patientId} · ${CONSULTATION_STATUS_LABELS[c.status] || c.status}` }))} />
        {selected && <p className="text-sm break-all">Mã ca: {selected.id} · Mã bệnh nhân: {selected.patientId}{selected.doctorId === user?.id && <Link className={actionButtonStyles.quiet} href={`/consultation/${selected.id}`}>Mở ca khám</Link>}</p>}
        <HandoverPicker label="Bác sĩ nhận bàn giao" value={receiver} onChange={setReceiver} options={data.doctors.filter(d => d.userId !== selected?.doctorId).map(d => ({ value: d.userId, label: `${d.fullName} · ${d.assignedRoomId}` }))} />
        {handoverFields.map(({ key, label, error: fieldError, maxLength }) => {
          const invalid = showRequestErrors && !form[key].trim();
          const id = `handover-${key}`;
          return (
            <div key={key}>
              <label htmlFor={id} className="block text-sm font-medium">{label}</label>
              <textarea id={id} name={key} required maxLength={maxLength} value={form[key]} onChange={e => setForm({ ...form, [key]: e.target.value })} rows={2} className={textareaClass} aria-invalid={invalid || undefined} aria-describedby={invalid ? `${id}-error` : undefined} />
              {invalid && <p id={`${id}-error`} className="mt-1 text-xs font-semibold text-[#BA1A1A]">{fieldError}</p>}
            </div>
          );
        })}
        <button type="submit" disabled={busy || data.consultations.length === 0} className={actionButtonStyles.primary}>Gửi yêu cầu bàn giao</button>
      </form>}
      </details>
      <section aria-label="Lịch sử bàn giao" className="space-y-3">
        <h2 className="text-lg font-semibold">Lịch sử</h2>
        <HandoverPicker label="Trạng thái lịch sử" value={historyStatus} onChange={setHistoryStatus} options={[{ value: "ALL", label: "Tất cả" }, ...(["ACCEPTED", "REJECTED", "CANCELLED"] as const).map(value => ({ value, label: labels[value] }))]} />
        {history.length === 0 ? <p className="bg-white border rounded-xl p-5 text-gray-600">Không có lịch sử phù hợp.</p> : history.map(renderHandover)}
      </section>
    </>}
    {nextCaseId && <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4"><div role="dialog" aria-modal="true" aria-label="Đổi ca khám" className="bg-white rounded-xl p-6 max-w-lg w-full space-y-4">
      <h2 className="font-semibold text-lg">Đổi ca khám</h2>
      <p className="text-sm">Nội dung chưa gửi của {selected?.patientName || selected?.patientId || "ca hiện tại"} sẽ bị xóa khi chuyển sang {data?.consultations.find(c => c.id === nextCaseId)?.patientName || "ca khác"}. Người nhận cũng cần được chọn lại.</p>
      <div className="flex flex-wrap gap-2 justify-end"><button type="button" autoFocus onClick={() => setNextCaseId(null)} className={actionButtonStyles.secondary}>Giữ ca hiện tại</button><button type="button" onClick={() => changeCase(nextCaseId)} className={actionButtonStyles.danger}>Đổi ca</button></div>
    </div></div>}
    {decision && <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4"><form noValidate role="dialog" aria-modal="true" aria-label="Xác nhận bàn giao" onSubmit={confirmDecision} className="bg-white rounded-xl p-6 max-w-lg w-full max-h-[90dvh] overflow-y-auto space-y-4">
      <h2 className="font-semibold text-lg">{decision.action === 'accept' ? 'Xác nhận tiếp nhận trách nhiệm' : decision.action === 'reject' ? 'Từ chối bàn giao' : 'Hủy yêu cầu bàn giao'}</h2>
      <p className="font-medium">{decision.handover.patientName || decision.handover.patientId}</p>
      <p className="text-sm">{decision.handover.fromDoctorName} → {decision.handover.toDoctorName}</p>
      <p className="text-xs break-all">Ca {decision.handover.consultationId} · {decision.handover.roomId}</p>
      {decisionError && <p role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">{decisionError}</p>}
      <p className="text-sm">{decision.action === 'accept' ? 'Xác nhận bạn đã đọc nội dung, trao đổi các vấn đề chưa rõ và đồng ý tiếp tục chăm sóc ca này. Bác sĩ trước sẽ không còn quyền sửa ca sau khi tiếp nhận thành công.' : 'Nhập lý do. Bác sĩ hiện tại tiếp tục phụ trách ca khám.'}</p>
      <div>
        <label htmlFor="handover-decision-note" className="block text-sm">Ghi nhận quyết định</label>
        <textarea id="handover-decision-note" name="decisionNote" required maxLength={2000} value={note} onChange={e => setNote(e.target.value)} className={textareaClass} aria-invalid={decisionInvalid || undefined} aria-describedby={decisionInvalid ? "handover-decision-note-error" : undefined} />
        {decisionInvalid && <p id="handover-decision-note-error" className="mt-1 text-xs font-semibold text-[#BA1A1A]">Nhập ghi nhận quyết định bàn giao.</p>}
      </div>
      <div className="flex flex-wrap gap-2 justify-end"><button type="button" disabled={busy} onClick={() => { setDecision(null); setNote(""); setShowDecisionError(false); setDecisionError(null); }} className={actionButtonStyles.secondary}>Quay lại</button><button type="submit" disabled={busy} className={decision.action === "accept" ? actionButtonStyles.primary : actionButtonStyles.danger}>Xác nhận</button></div>
    </form></div>}
  </div>;
}
