"use client";
import { useCallback, useEffect, useState } from "react";
import { handoverApi, type CoordinatorGrant } from "@/lib/handover-api";
import { directoryApi, type DoctorProfileItem } from "@/lib/directory-api";
import HandoverPicker from "@/components/ui/HandoverPicker";
import AdminDialog from "@/components/ui/AdminDialog";
export default function HandoverPermissionsPage() {
  const [grants, setGrants] = useState<CoordinatorGrant[] | null>(null), [doctors, setDoctors] = useState<DoctorProfileItem[]>([]);
  const [loading, setLoading] = useState(true), [busy, setBusy] = useState(false), [error, setError] = useState<string | null>(null);
  const [doctorId, setDoctorId] = useState(""), [reason, setReason] = useState("");
  const [target, setTarget] = useState<string | null>(null), [revokeReason, setRevokeReason] = useState(""), [revokeError, setRevokeError] = useState(""), [notice, setNotice] = useState("");
  const load = useCallback(async () => {
    setLoading(true); setError(null);
    try { const [g,d] = await Promise.all([handoverApi.grants(), directoryApi.getDoctors()]); setGrants(g.data); setDoctors(d); }
    catch(e) { setError(e instanceof Error ? e.message : "Không thể tải quyền điều phối."); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  async function submit(event: React.FormEvent) {
    event.preventDefault(); if (busy) return; if (!doctorId) { setError("Cần chọn bác sĩ từ danh mục."); return; } setBusy(true); setError(null); setNotice("");
    try { await handoverApi.grant(doctorId, reason); setDoctorId(""); setReason(""); await load(); setNotice("Đã cấp quyền điều phối."); }
    catch(e) { setError(e instanceof Error ? e.message : "Không thể cấp quyền."); }
    finally { setBusy(false); }
  }
  async function revoke() {
    if (busy || !target) return;
    if (!revokeReason.trim()) { setRevokeError("Cần nhập lý do thu hồi."); return; }
    setBusy(true); setRevokeError(""); setNotice("");
    try { await handoverApi.revoke(target, revokeReason); setTarget(null); setRevokeReason(""); await load(); setNotice("Đã thu hồi quyền điều phối."); }
    catch(e) { setRevokeError(e instanceof Error ? e.message : "Không thể thu hồi quyền."); }
    finally { setBusy(false); }
  }
  return <div className="space-y-5 pb-12">
    <header className="rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs">
      <h1 className="text-xl font-bold text-[#17242D]">Quyền điều phối bàn giao</h1>
      <p className="mt-1 text-sm text-[#4D626E]">Cấp cho bác sĩ được bệnh viện ủy quyền chuyên môn. Người này có thể khởi tạo yêu cầu tiếp quản ngoại lệ trong cùng khoa/phòng; bác sĩ nhận vẫn phải xác nhận. ADMIN không được ký nhận thay bác sĩ.</p>
    </header>
    {notice && <p role="status">{notice}</p>}
    {error && <p role="alert" className="rounded-xl border border-[#BA1A1A]/25 bg-[#FFDAD6] p-3.5 text-sm font-semibold text-[#BA1A1A]">{error}</p>}
    {loading ? <div className="h-40 rounded-xl animate-pulse bg-[#EDF2F5]" /> : <>
      <form onSubmit={submit} className="space-y-4 rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs"><fieldset disabled={busy} className="space-y-4">
        <HandoverPicker label="Bác sĩ được ủy quyền" value={doctorId} onChange={setDoctorId} options={doctors.filter(d => d.isActive && d.assignedRoomId && d.departmentCode).map(d => ({ value: d.userId, label: `${d.fullName} · ${d.assignedRoomId}` }))} />
        <label className="block text-xs font-bold uppercase tracking-wider text-[#4D626E]">Lý do cấp quyền<textarea required maxLength={2000} value={reason} onChange={e => setReason(e.target.value)} className="mt-1.5 block w-full rounded-xl border border-[#D5E0E6] bg-white px-3.5 py-2.5 text-sm font-normal normal-case tracking-normal text-[#17242D] outline-none focus:border-[#0277A8] focus:ring-2 focus:ring-[#0277A8]/15" /></label>
        <button disabled={busy} className="cursor-pointer rounded-xl bg-[#0277A8] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#00577E] disabled:opacity-50">Cấp quyền điều phối</button>
      </fieldset></form>
      <section className="space-y-3"><h2 className="text-base font-bold text-[#17242D]">Phân quyền đã ghi nhận</h2>{grants === null ? <p className="text-sm text-[#4D626E]">Không tải được danh sách.</p> : grants.length === 0 ? <p className="text-sm text-[#667985]">Chưa cấp quyền điều phối cho bác sĩ nào.</p> : grants.map(g => <article key={g.doctorId} className="space-y-2 rounded-xl border border-[#D5E0E6] bg-white p-4 shadow-xs">
        <p className="font-semibold text-[#17242D]">{doctors.find(d => d.userId === g.doctorId)?.fullName || g.doctorId} — {g.active ? 'Đang có quyền' : 'Đã thu hồi'}</p>
        <p className="break-all text-sm text-[#4D626E]">Mã bác sĩ: {g.doctorId} · {doctors.find(d => d.userId === g.doctorId)?.assignedRoomId}</p>
        <p className="text-sm text-[#4D626E]">Cấp lúc {new Date(g.grantedAt).toLocaleString('vi-VN')} · {g.grantReason}</p>
        {g.revokedAt && <p className="text-sm text-[#4D626E]">Thu hồi lúc {new Date(g.revokedAt).toLocaleString('vi-VN')} · {g.revokeReason}</p>}
        {g.active && <button disabled={busy} onClick={() => { setTarget(g.doctorId); setRevokeReason(""); setRevokeError(""); }} className="cursor-pointer rounded-xl border border-[#BA1A1A]/30 bg-white px-3.5 py-2 text-xs font-semibold text-[#BA1A1A] transition-colors hover:bg-[#FFDAD6]/40 disabled:opacity-50">Thu hồi quyền</button>}
      </article>)}</section>
    </>}
    <AdminDialog open={target !== null} title="Thu hồi quyền" busy={busy} onClose={() => setTarget(null)}>
      <p>{doctors.find(d => d.userId === target)?.fullName || target} · {doctors.find(d => d.userId === target)?.departmentCode} · {doctors.find(d => d.userId === target)?.assignedRoomId}</p>
      <p>Bác sĩ sẽ không còn quyền khởi tạo bàn giao ngoại lệ.</p>
      <form onSubmit={e => { e.preventDefault(); void revoke(); }} className="space-y-3">
        <label className="block">Lý do thu hồi<textarea required maxLength={2000} disabled={busy} value={revokeReason} onChange={e => setRevokeReason(e.target.value)} className="block w-full rounded-lg border p-3" /></label>
        {revokeError && <p role="alert" className="text-red-700">{revokeError}</p>}
        <button type="button" disabled={busy} onClick={() => setTarget(null)}>Hủy</button>
        <button disabled={busy} className="ml-3 rounded-lg bg-red-700 p-2 text-white">Xác nhận</button>
      </form>
    </AdminDialog>
  </div>;
}
