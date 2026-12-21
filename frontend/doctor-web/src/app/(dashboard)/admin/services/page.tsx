"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import AdminDialog from "@/components/ui/AdminDialog";
import { useUnsavedChanges } from "@/hooks/useUnsavedChanges";
import DatePicker from "@/components/ui/DatePicker";

type Price = { code: string; name: string; description: string | null; amount: number;
  currency: string; version: number; active: boolean; effectiveAt: string; estimatedMinutes: number };
const empty = { code: "", name: "", description: "", amount: "", estimatedMinutes: "15", active: true, effectiveAt: "", expectedVersion: 0 };

export default function ServicePricingPage() {
  const [prices, setPrices] = useState<Price[]>([]);
  const [form, setForm] = useState(empty);
  const [baseline, setBaseline] = useState(empty);
  const [preview, setPreview] = useState(false);

  const [editing, setEditing] = useState(false), [busy, setBusy] = useState(false), [loading, setLoading] = useState(true);
  const { confirmDiscard } = useUnsavedChanges(editing && JSON.stringify(form) !== JSON.stringify(baseline));
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    setLoading(true);
    try { setPrices((await api.get<Price[]>("/api/directory/services/admin")).data); setError(null); }
    catch (e) { setError(e instanceof Error ? e.message : "Không thể tải bảng giá."); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);

  const save = async (event: React.FormEvent) => {
    event.preventDefault(); setError(null); setPreview(true);
  };
  const publish = async () => {
    setBusy(true); setError(null);
    try {
      await api.post("/api/directory/services", { ...form,
        amount: Number(form.amount), estimatedMinutes: Number(form.estimatedMinutes),
        effectiveAt: form.effectiveAt ? new Date(form.effectiveAt).toISOString() : null });
      setPreview(false); setEditing(false); setForm(empty); setBaseline(empty); await load();
    } catch (e) { setError(e instanceof Error ? e.message : "Không thể công bố bảng giá."); }
    finally { setBusy(false); }
  };
  const edit = (price: Price) => {
    if (busy || !confirmDiscard()) return;
    const next = { code: price.code, name: price.name, description: price.description || "", amount: String(price.amount),
      estimatedMinutes: String(price.estimatedMinutes), active: price.active, effectiveAt: "", expectedVersion: price.version };
    setForm(next); setBaseline(next);
    setEditing(true); setError(null);
  };
  const input = "mt-1.5 w-full rounded-xl border border-[#D5E0E6] bg-white px-3.5 py-2.5 text-sm font-normal normal-case tracking-normal text-[#17242D] outline-none focus:border-[#0277A8] focus:ring-2 focus:ring-[#0277A8]/15";

  return <div className="space-y-5 pb-12">
    <Link href="/admin/facility" className="inline-block text-sm font-semibold text-[#0277A8] hover:text-[#00577E] hover:underline">← Cấu hình bệnh viện</Link>
    <header className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs">
      <div><h1 className="text-xl font-bold text-[#17242D]">Dịch vụ và bảng giá</h1><p className="mt-1 text-sm text-[#4D626E]">Mỗi lần công bố tạo phiên bản mới. Báo giá của lịch đã đặt được giữ nguyên.</p></div>
      <button disabled={busy || loading} className="cursor-pointer rounded-xl bg-[#0277A8] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#00577E] disabled:opacity-50" onClick={() => { if (!confirmDiscard()) return; setForm(empty); setBaseline(empty); setEditing(true); setError(null); }}>Thêm dịch vụ</button>
    </header>
    {error && <div role="alert" className="rounded-xl border border-[#BA1A1A]/25 bg-[#FFDAD6] p-3.5 text-sm font-semibold text-[#BA1A1A]">{error}<button disabled={busy} onClick={() => { if (!confirmDiscard()) return; setEditing(false); setForm(empty); setBaseline(empty); void load(); }} className="ml-3 underline">Tải lại</button></div>}
    {loading ? <p className="text-sm text-[#4D626E]">Đang tải bảng giá…</p> : <div className="overflow-x-auto rounded-xl border border-[#D5E0E6] bg-white shadow-xs"><table className="w-full text-left text-sm">
      <thead><tr className="border-b border-[#D5E0E6] bg-[#F5F8FA] text-[#4D626E]"><th className="p-3.5">Dịch vụ</th><th className="p-3.5">Giá</th><th className="p-3.5">Phiên bản / Hiệu lực</th><th className="p-3.5">Trạng thái</th><th /></tr></thead>
      <tbody>{prices.map(price => <tr key={price.code} className="border-t border-[#D5E0E6]/60"><td className="p-3.5"><strong className="text-[#17242D]">{price.name}</strong><div className="font-mono text-xs text-[#667985]">{price.code}</div></td>
        <td className="p-3.5 font-semibold text-[#17242D]">{price.amount.toLocaleString("vi-VN")} {price.currency}</td>
        <td className="p-3.5 text-[#4D626E]">v{price.version}<div>{new Date(price.effectiveAt).toLocaleString("vi-VN")}</div>{new Date(price.effectiveAt).getTime() > Date.now() && <span className="text-xs font-semibold text-[#A86100]">Chưa tới thời điểm hiệu lực</span>}</td>
        <td className="p-3.5 text-[#17242D]">{price.active ? "Hoạt động" : "Ngừng nhận lịch"}</td><td className="p-3.5"><button disabled={busy} onClick={() => edit(price)} className="cursor-pointer rounded-xl bg-[#DDF3FC] px-3 py-2 text-xs font-semibold text-[#00577E] transition-colors hover:bg-[#B6E4F7]">Cập nhật</button></td></tr>)}</tbody>
    </table>{prices.length === 0 && <p className="p-4 text-sm text-[#667985]">Chưa có dịch vụ. Tạo dịch vụ trước khi cho phép đặt lịch.</p>}</div>}
    {editing && <form onSubmit={save} className="space-y-4 rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs">
      <fieldset disabled={busy || preview} className="space-y-4"><h2 className="text-base font-bold text-[#17242D]">{form.expectedVersion ? `Công bố phiên bản mới cho ${form.code}` : "Tạo dịch vụ"}</h2>
      <div className="grid gap-4 md:grid-cols-2">
        <label className="text-xs font-bold uppercase tracking-wider text-[#4D626E]">Mã dịch vụ<input className={input} required pattern="[A-Z][A-Z0-9_]{2,49}" maxLength={50} disabled={form.expectedVersion > 0 || busy} value={form.code} onChange={e => setForm({ ...form, code: e.target.value.toUpperCase() })} /></label>
        <label className="text-xs font-bold uppercase tracking-wider text-[#4D626E]">Tên dịch vụ<input className={input} required maxLength={150} disabled={busy} value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></label>
        <label className="text-xs font-bold uppercase tracking-wider text-[#4D626E]">Giá (VND)<input className={input} required type="number" min={0} max={1000000000000} step={1} disabled={busy} value={form.amount} onChange={e => setForm({ ...form, amount: e.target.value })} /></label>
        <label className="text-xs font-bold uppercase tracking-wider text-[#4D626E]">Thời lượng dự kiến (phút)<input className={input} required type="number" min={1} max={1440} step={1} disabled={busy} value={form.estimatedMinutes} onChange={e => setForm({ ...form, estimatedMinutes: e.target.value })} /></label>
        <DatePicker label="Hiệu lực từ (để trống để áp dụng ngay)" withTime disabled={busy}
          value={form.effectiveAt} onChange={effectiveAt => setForm({ ...form, effectiveAt })} />
        <label className="flex items-center gap-3 text-sm font-medium text-[#17242D]"><input type="checkbox" disabled={busy} checked={form.active} onChange={e => setForm({ ...form, active: e.target.checked })} />Hoạt động / nhận lịch mới</label>
      </div>
      <label className="block text-xs font-bold uppercase tracking-wider text-[#4D626E]">Mô tả<textarea className={input} maxLength={500} disabled={busy} value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></label>
      <div className="flex gap-3"><button disabled={busy} type="submit" className="cursor-pointer rounded-xl bg-[#0277A8] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#00577E] disabled:opacity-50">{busy ? "Đang lưu…" : "Công bố bảng giá"}</button>
        <button disabled={busy} type="button" className="cursor-pointer rounded-xl border border-[#D5E0E6] bg-white px-4 py-2.5 text-sm font-semibold text-[#17242D] hover:bg-[#F5F8FA]" onClick={() => { if (confirmDiscard()) setEditing(false); }}>Hủy</button></div>
    </fieldset></form>}
    <AdminDialog open={preview} title="Xem lại bảng giá" busy={busy} onClose={() => setPreview(false)}>
      <p>{form.code} · {form.name}</p>
      <div className="my-4 overflow-x-auto"><table className="w-full border-collapse text-left text-sm"><thead><tr className="border-b border-[#D5E0E6] text-[#4D626E]"><th className="py-2 pr-3">Trường</th><th className="px-3 py-2">Bản lưu</th><th className="px-3 py-2">Bản sửa</th></tr></thead><tbody>{([['Tên', baseline.name, form.name], ['Mô tả', baseline.description, form.description], ['Giá (VND)', baseline.amount, form.amount], ['Thời lượng', baseline.estimatedMinutes, form.estimatedMinutes], ['Trạng thái', baseline.active ? 'Hoạt động' : 'Ngừng nhận', form.active ? 'Hoạt động' : 'Ngừng nhận']] as const).map(([label, before, after]) => <tr key={label} className="border-b border-[#D5E0E6]/70 align-top"><th className="py-2 pr-3 font-semibold text-[#17242D]">{label}</th><td className="px-3 py-2 text-[#4D626E]">{before || 'Chưa có'}</td><td className="px-3 py-2 text-[#17242D]">{after}</td></tr>)}</tbody></table></div>
      <p>Hiệu lực đang lưu: {prices.find(p => p.code === form.code)?.effectiveAt ? new Date(prices.find(p => p.code === form.code)!.effectiveAt).toLocaleString('vi-VN') : 'Chưa có'}</p><p>Hiệu lực mới: {form.effectiveAt || 'Ngay khi công bố'}</p>
      {error && <p role="alert">{error}</p>}
      <div className="mt-4 flex flex-wrap justify-end gap-3"><button disabled={busy} onClick={() => setPreview(false)} className="cursor-pointer rounded-xl border border-[#D5E0E6] bg-white px-4 py-2.5 text-sm font-semibold text-[#17242D] hover:bg-[#F5F8FA] disabled:opacity-50">Quay lại</button><button disabled={busy} onClick={() => void publish()} className="cursor-pointer rounded-xl bg-[#0277A8] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#00577E] disabled:opacity-50">Xác nhận</button></div>
    </AdminDialog>
  </div>;
}
