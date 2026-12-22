"use client";
import { useEffect, useState } from "react";
import AdminDialog from "@/components/ui/AdminDialog";
import { useUnsavedChanges } from "@/hooks/useUnsavedChanges";
import HandoverPicker from "@/components/ui/HandoverPicker";
import DatePicker from "@/components/ui/DatePicker";
import HospitalGeofenceSettings from "@/components/HospitalGeofenceSettings";
import { DepartmentItem, directoryApi, RoomItem } from "@/lib/directory-api";
import { RoomPolicy, RoomSchedule, ScheduleWindow, scheduleApi } from "@/lib/schedule-api";
const input = "mt-1.5 block w-full rounded-xl border border-[#D5E0E6] bg-white px-3.5 py-2.5 text-sm font-normal normal-case tracking-normal text-[#17242D] outline-none focus:border-[#0277A8] focus:ring-2 focus:ring-[#0277A8]/15";
const button = "cursor-pointer rounded-xl bg-[#0277A8] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#00577E] disabled:opacity-50";
const outlineButton = "cursor-pointer rounded-xl border border-[#D5E0E6] bg-white px-4 py-2 text-xs font-semibold text-[#17242D] transition-colors hover:bg-[#F5F8FA] disabled:opacity-50";
function WindowEditor({ windows, onChange }: { windows: ScheduleWindow[]; onChange: (windows: ScheduleWindow[]) => void }) {
  return <div className="space-y-3">{windows.map((window, i) => <div key={i} className="grid grid-cols-2 gap-3 rounded-xl border border-[#D5E0E6] bg-[#F5F8FA]/60 p-3 md:grid-cols-7">
    {([['start', 'Từ'], ['end', 'Đến'], ['slotMinutes', 'Phút mỗi ca'], ['capacity', 'Tổng sức chứa'], ['onlineCapacity', 'Giới hạn đặt online']] as const).map(([key, label]) => <label key={key} className="text-xs font-bold uppercase tracking-wider text-[#4D626E]">{label}<input required type={key === 'start' || key === 'end' ? 'time' : 'number'} min={key === 'onlineCapacity' ? 0 : key === 'capacity' ? 1 : 5} max={key === 'capacity' ? 200 : key === 'onlineCapacity' ? window.capacity : 120} value={window[key]} onChange={e => onChange(windows.map((w, j) => j === i ? { ...w, [key]: key === 'start' || key === 'end' ? e.target.value : Number(e.target.value) } : w))} className={input} /></label>)}
    <label className="text-xs font-bold uppercase tracking-wider text-[#4D626E]">Dự phòng quầy<input disabled type="number" value={Math.max(0, window.capacity - window.onlineCapacity)} className={`${input} bg-[#EEF3F6]`} /></label>
    <button type="button" onClick={() => onChange(windows.filter((_, j) => j !== i))} className="cursor-pointer self-end pb-2.5 text-xs font-semibold text-[#BA1A1A] hover:underline">Xóa khung giờ</button>
  </div>)}<button type="button" disabled={windows.length >= 8} onClick={() => onChange([...windows, { start: "07:30", end: "11:30", slotMinutes: 30, capacity: 5, onlineCapacity: 5 }])} className={outlineButton}>Thêm khung giờ</button></div>;
}
export default function AdminSchedulePage() {
  const [departments, setDepartments] = useState<DepartmentItem[]>([]), [rooms, setRooms] = useState<RoomItem[]>([]);
  const [department, setDepartment] = useState(""), [room, setRoom] = useState("");
  const [schedule, setSchedule] = useState<RoomSchedule | null>(null), [policy, setPolicy] = useState<RoomPolicy | null>(null);
  const [error, setError] = useState(""), [message, setMessage] = useState(""), [busy, setBusy] = useState(false), [loading, setLoading] = useState(false);
  const [savedSchedule, setSavedSchedule] = useState<RoomSchedule | null>(null), [savedPolicy, setSavedPolicy] = useState<RoomPolicy | null>(null);
  const [preview, setPreview] = useState<'schedule' | 'policy' | null>(null);
  const [reload, setReload] = useState(0);
  const { confirmDiscard } = useUnsavedChanges(JSON.stringify(schedule) !== JSON.stringify(savedSchedule) || JSON.stringify(policy) !== JSON.stringify(savedPolicy));
  const publish = async () => {
    if (!preview || !schedule || !policy) return;
    setBusy(true); setError(""); setMessage("");
    try {
      if (preview === 'schedule') { const r = await scheduleApi.save(room, schedule.version, schedule.definition); setSchedule(r.data); setSavedSchedule(r.data); setMessage(`Đã lưu lịch phiên bản ${r.data.version}.`); }
      else { const r = await scheduleApi.savePolicy(room, policy); setPolicy(r.data); setSavedPolicy(r.data); setMessage("Đã lưu chính sách hàng đợi."); }
      setPreview(null);
    } catch (e) { setError(e instanceof Error ? e.message : "Không thể lưu cấu hình."); } finally { setBusy(false); }
  };
  useEffect(() => { let active = true; void Promise.all([directoryApi.getDepartments(), directoryApi.getRooms(undefined, "CONSULTATION")]).then(([ds, rs]) => { if (active) { setDepartments(ds.filter(d => d.isActive !== false)); setRooms(rs.filter(r => r.isActive !== false)); } }).catch(e => { if (active) setError(e.message); }); return () => { active = false; }; }, []);
  useEffect(() => { let active = true; setSchedule(null); setPolicy(null); setSavedSchedule(null); setSavedPolicy(null); setError(""); setMessage(""); if (!room) return; setLoading(true); void Promise.all([scheduleApi.get(room), scheduleApi.policy(room)]).then(([s, p]) => { if (active) { setSchedule(s.data); setPolicy(p.data); setSavedSchedule(s.data); setSavedPolicy(p.data); } }).catch(e => { if (active) setError(e.message); }).finally(() => { if (active) setLoading(false); }); return () => { active = false; }; }, [room, reload]);
  const update = (definition: RoomSchedule['definition']) => { if (schedule) setSchedule({ ...schedule, definition }); };
  const policyFields: { key: keyof RoomPolicy["config"]; label: string; unit?: string }[] = [
    { key: "avgConsultationMinutes", label: "Thời gian khám", unit: "phút" },
    { key: "avgResultReviewMinutes", label: "Thời gian đọc kết quả", unit: "phút" },
    { key: "nearTurnThreshold", label: "Báo gần lượt", unit: "người" },
    { key: "missedPolicy", label: "Xếp lại lượt lỡ" },
    { key: "active", label: "Tiếp nhận lượt mới" },
    { key: "dynamicWeightsEnabled", label: "Điều chỉnh trọng số động" },
    { key: "priorityWaitThresholdMinutes", label: "Ngưỡng chờ ưu tiên", unit: "phút" },
    { key: "normalWaitThresholdMinutes", label: "Ngưỡng chờ thông thường", unit: "phút" },
    { key: "resultWaitThresholdMinutes", label: "Ngưỡng chờ đọc kết quả", unit: "phút" },
  ];
  const formatPolicy = (value: unknown, unit?: string) => {
    if (value === true) return "Bật";
    if (value === false) return "Tắt";
    if (value === "REQUEUE_FRONT") return "Xếp đầu";
    if (value === "REQUEUE_BACK") return "Xếp cuối";
    if (value === "REQUIRE_MANUAL") return "Nhân viên chọn đầu hoặc cuối";
    if (value == null) return "Chưa có";
    return `${value}${unit ? ` ${unit}` : ""}`;
  };
  return <div className="space-y-5 pb-12"><header className="rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs"><h1 className="text-xl font-bold text-[#17242D]">Lịch phòng và hàng đợi</h1><p className="mt-1 text-sm text-[#4D626E]">Lịch lưu tại máy chủ, theo giờ Việt Nam. Máy chủ bảo vệ các lịch khám đã đặt khi đổi khung giờ hoặc sức chứa.</p></header>
    <fieldset disabled={busy || !!preview} className="grid gap-4 rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs md:grid-cols-2"><HandoverPicker label="Khoa" options={departments.map(d => ({ value: d.code, label: d.name }))} value={department} onChange={v => { if (v !== department && confirmDiscard()) { setDepartment(v); setRoom(""); } }} /><HandoverPicker label="Phòng khám" options={rooms.filter(r => r.departmentCode === department).map(r => ({ value: r.id, label: `${r.id} · ${r.displayName}` }))} value={room} onChange={v => { if (v !== room && confirmDiscard()) setRoom(v); }} /></fieldset>
    {error && <p role="alert" className="rounded-xl border border-[#BA1A1A]/25 bg-[#FFDAD6] p-3.5 text-sm font-semibold text-[#BA1A1A]">{error}</p>}{message && <p role="status" className="rounded-xl border border-[#1B7F4B]/25 bg-[#DDF4E7] p-3.5 text-sm font-semibold text-[#1B7F4B]">{message}</p>}{loading && <p className="text-sm text-[#4D626E]">Đang tải cấu hình phòng…</p>}
    {schedule && <form className="space-y-5 rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs" onSubmit={async e => { e.preventDefault(); if (!schedule.definition.effectiveFrom || schedule.definition.exceptions.some(exception => !exception.date)) { setError("Chọn ngày hiệu lực và các ngày ngoại lệ."); return; } setError(""); setPreview("schedule"); }}>
      <fieldset disabled={busy || !!preview} className="space-y-4"><h2 className="text-base font-bold text-[#17242D]">Lịch phục vụ · phiên bản {schedule.version}</h2>
      <DatePicker label="Ngày hiệu lực" required value={schedule.definition.effectiveFrom}
        onChange={effectiveFrom => update({ ...schedule.definition, effectiveFrom })} />
      <p className="text-sm text-[#4D626E]">Chọn ngày từ hôm nay khi lưu thay đổi. Cấu hình tương lai chỉ áp dụng từ ngày hiệu lực.</p>
      <div className="flex flex-wrap gap-4 text-sm text-[#17242D]">{[1,2,3,4,5,6,7].map(day => <label key={day}><input type="checkbox" checked={schedule.definition.weekdays.includes(day)} onChange={e => update({ ...schedule.definition, weekdays: e.target.checked ? [...schedule.definition.weekdays, day].sort() : schedule.definition.weekdays.filter(d => d !== day) })} /> {day === 7 ? "Chủ nhật" : `Thứ ${day + 1}`}</label>)}</div>
      <WindowEditor windows={schedule.definition.windows} onChange={windows => update({ ...schedule.definition, windows })} />
      <p className="text-xs text-[#4D626E]">Trước giờ khung, quầy dùng phần dự phòng đã cấu hình. Khi khung bắt đầu, suất đặt trước còn trống có thể được cấp tại quầy.</p>
      <h3 className="font-semibold text-[#17242D]">Ngày nghỉ / lịch ngoại lệ</h3>{schedule.definition.exceptions.map((exception, i) => <div className="space-y-3 rounded-xl border border-[#D5E0E6] bg-[#F5F8FA]/60 p-3" key={i}><div className="flex flex-wrap items-center gap-3 text-sm text-[#17242D]"><DatePicker label="Ngày ngoại lệ" required value={exception.date} onChange={date => update({ ...schedule.definition, exceptions: schedule.definition.exceptions.map((x, j) => j === i ? { ...x, date } : x) })} /><label><input type="checkbox" checked={exception.closed} onChange={e => update({ ...schedule.definition, exceptions: schedule.definition.exceptions.map((x, j) => j === i ? { ...x, closed: e.target.checked, windows: [] } : x) })} /> Nghỉ cả ngày</label><button type="button" onClick={() => update({ ...schedule.definition, exceptions: schedule.definition.exceptions.filter((_, j) => j !== i) })} className="cursor-pointer text-xs font-semibold text-[#BA1A1A] hover:underline">Xóa ngoại lệ</button></div>{!exception.closed && <WindowEditor windows={exception.windows} onChange={windows => update({ ...schedule.definition, exceptions: schedule.definition.exceptions.map((x, j) => j === i ? { ...x, windows } : x) })} />}</div>)}
      <button type="button" className={outlineButton} onClick={() => update({ ...schedule.definition, exceptions: [...schedule.definition.exceptions, { date: "", closed: true, windows: [] }] })}>Thêm ngày ngoại lệ</button>
      <div><button className={button} disabled={busy}>Lưu lịch phục vụ</button></div>
      <details className="text-sm text-[#4D626E]"><summary className="cursor-pointer font-semibold text-[#17242D]">Lịch sử phiên bản</summary><ul className="mt-2 space-y-1">{schedule.history.map(h => <li key={h.version}>Phiên bản {h.version} · hiệu lực {h.effectiveFrom} · {new Date(h.createdAt).toLocaleString('vi-VN')}</li>)}</ul></details>
    </fieldset></form>}
    {policy && <form className="space-y-4 rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs" onSubmit={async e => { e.preventDefault(); setError(""); setPreview("policy"); }}>
      <fieldset disabled={busy || !!preview} className="space-y-4"><h2 className="text-base font-bold text-[#17242D]">Hàng đợi phòng · phiên bản {policy.version}</h2><p className="text-sm text-[#4D626E]">Mặc định luân phiên P:N:R theo tỷ lệ 1:1:1, bỏ qua làn trống. Khi bật điều chỉnh động, làn chờ quá ngưỡng cao nhất được thêm một lượt ở chu kỳ kế tiếp. Gọi tối đa {policy.maxCallAttempts} lần trước khi đánh dấu lỡ lượt. Thời gian dự kiến được điều chỉnh theo các ca hoàn tất.</p>
      <div className="grid gap-4 md:grid-cols-2"><label className="text-xs font-bold uppercase tracking-wider text-[#4D626E]">Phút khám ban đầu dự kiến<input required type="number" min={1} max={240} value={policy.config.avgConsultationMinutes} onChange={e => setPolicy({ ...policy, config: { ...policy.config, avgConsultationMinutes: Number(e.target.value) } })} className={input} /></label><label className="text-xs font-bold uppercase tracking-wider text-[#4D626E]">Phút đọc kết quả dự kiến<input required type="number" min={1} max={240} value={policy.config.avgResultReviewMinutes} onChange={e => setPolicy({ ...policy, config: { ...policy.config, avgResultReviewMinutes: Number(e.target.value) } })} className={input} /></label><label className="text-xs font-bold uppercase tracking-wider text-[#4D626E]">Ngưỡng báo gần lượt (người)<input required type="number" min={1} max={20} value={policy.config.nearTurnThreshold} onChange={e => setPolicy({ ...policy, config: { ...policy.config, nearTurnThreshold: Number(e.target.value) } })} className={input} /></label></div>
      <div className="space-y-3 rounded-lg border p-4">
        <label className="flex items-start gap-2"><input type="checkbox" checked={policy.config.dynamicWeightsEnabled} onChange={e => setPolicy({ ...policy, config: { ...policy.config, dynamicWeightsEnabled: e.target.checked } })} /><span><strong>Điều chỉnh trọng số động</strong><span className="block text-sm text-slate-600">Mặc định tắt, chu kỳ 1:1:1. Khi bật, đầu chu kỳ làn có tỷ lệ chờ/ngưỡng cao nhất từ 1 được thêm một lượt; thay đổi áp dụng từ chu kỳ kế tiếp. Ngưỡng cũng dùng để nhận diện lượt chờ lâu trong từng làn.</span></span></label>
        {policy.config.dynamicWeightsEnabled && <div className="grid gap-3 md:grid-cols-3">
          <label className="text-sm">Ngưỡng P · Ưu tiên<input required type="number" min={1} max={240} value={policy.config.priorityWaitThresholdMinutes} onChange={e => setPolicy({ ...policy, config: { ...policy.config, priorityWaitThresholdMinutes: Number(e.target.value) } })} className={input} /></label>
          <label className="text-sm">Ngưỡng N · Thường<input required type="number" min={1} max={240} value={policy.config.normalWaitThresholdMinutes} onChange={e => setPolicy({ ...policy, config: { ...policy.config, normalWaitThresholdMinutes: Number(e.target.value) } })} className={input} /></label>
          <label className="text-sm">Ngưỡng R · Đọc kết quả<input required type="number" min={1} max={240} value={policy.config.resultWaitThresholdMinutes} onChange={e => setPolicy({ ...policy, config: { ...policy.config, resultWaitThresholdMinutes: Number(e.target.value) } })} className={input} /></label>
        </div>}
      </div>
      <HandoverPicker label="Chính sách xếp lại lượt lỡ" value={policy.config.missedPolicy} options={[{ value: "REQUEUE_FRONT", label: "Xếp đầu" }, { value: "REQUEUE_BACK", label: "Xếp cuối" }, { value: "REQUIRE_MANUAL", label: "Nhân viên chọn đầu/cuối" }]} onChange={value => setPolicy({ ...policy, config: { ...policy.config, missedPolicy: value as RoomPolicy['config']['missedPolicy'] } })} />
      <label className="block text-sm text-[#17242D]"><input type="checkbox" checked={policy.config.active} onChange={e => setPolicy({ ...policy, config: { ...policy.config, active: e.target.checked } })} /> Cho phép tiếp nhận và gọi lượt mới</label><button className={button} disabled={busy}>Lưu chính sách hàng đợi</button>
    </fieldset></form>}
    {room && <button className={outlineButton} disabled={busy || !!preview} onClick={() => { if (confirmDiscard()) setReload(v => v + 1); }}>Tải bản mới</button>}
    <AdminDialog open={!!preview} title="Xem lại cấu hình" busy={busy} onClose={() => setPreview(null)}>
      <div className="rounded-xl border border-[#D5E0E6] bg-[#F5F8FA] px-4 py-3 text-sm">
        <p className="font-semibold text-[#17242D]">{rooms.find(item => item.id === room)?.displayName || "Phòng khám"}</p>
        <p className="mt-1 text-[#4D626E]">{preview === "schedule" ? `Hiệu lực từ ${schedule?.definition.effectiveFrom || "chưa chọn"}` : "Áp dụng sau khi lưu; trọng số từ chu kỳ kế tiếp"}</p>
      </div>
      <p className="text-sm text-[#4D626E]">Kiểm tra thông tin hiện tại và nội dung thay đổi trước khi xác nhận.</p>
      <div className="space-y-2">
        {(preview === "schedule" ? [
          ["Ngày hiệu lực", savedSchedule?.definition.effectiveFrom, schedule?.definition.effectiveFrom],
          ["Ngày phục vụ", savedSchedule?.definition.weekdays.map(d => d === 7 ? "Chủ nhật" : `Thứ ${d + 1}`).join(", "), schedule?.definition.weekdays.map(d => d === 7 ? "Chủ nhật" : `Thứ ${d + 1}`).join(", ")],
          ["Khung giờ", savedSchedule?.definition.windows.map(w => `${w.start}–${w.end}, ${w.slotMinutes} phút/ca, ${w.capacity} chỗ, online ${w.onlineCapacity}`).join("; "), schedule?.definition.windows.map(w => `${w.start}–${w.end}, ${w.slotMinutes} phút/ca, ${w.capacity} chỗ, online ${w.onlineCapacity}`).join("; ")],
          ["Ngày ngoại lệ", savedSchedule?.definition.exceptions.map(x => `${x.date}: ${x.closed ? "Nghỉ" : x.windows.map(w => `${w.start}–${w.end}, ${w.slotMinutes} phút/ca, ${w.capacity} chỗ, online ${w.onlineCapacity}`).join("; ")}`).join("; "), schedule?.definition.exceptions.map(x => `${x.date}: ${x.closed ? "Nghỉ" : x.windows.map(w => `${w.start}–${w.end}, ${w.slotMinutes} phút/ca, ${w.capacity} chỗ, online ${w.onlineCapacity}`).join("; ")}`).join("; ")],
        ] : policyFields.map(({ key, label, unit }) => [label, formatPolicy(savedPolicy?.config[key], unit), formatPolicy(policy?.config[key], unit)])).map(([label, before, after]) => (
          <div key={label} className={`rounded-xl border p-3 ${before !== after ? "border-[#82BED5] bg-[#F0F9FD]" : "border-[#E4EAED] bg-white"}`}>
            <p className="text-sm font-semibold text-[#17242D]">{label}{before !== after && <span className="ml-2 text-xs text-[#0277A8]">Đã thay đổi</span>}</p>
            <div className="mt-2 grid grid-cols-2 gap-3 text-sm">
              <div className="min-w-0"><span className="block text-xs text-[#667985]">Hiện tại</span><span className="block break-words text-[#4D626E]">{before || "Không có"}</span></div>
              <div className="min-w-0"><span className="block text-xs text-[#667985]">Sau khi lưu</span><span className="block break-words font-medium text-[#17242D]">{after || "Không có"}</span></div>
            </div>
          </div>
        ))}
      </div>
      {error && <p role="alert">{error}</p>}
      <div className="mt-4 flex justify-end gap-3"><button type="button" className={outlineButton} disabled={busy} onClick={() => setPreview(null)}>Quay lại</button><button type="button" className={button} disabled={busy} onClick={() => void publish()}>{busy ? "Đang lưu…" : "Xác nhận lưu"}</button></div>
    </AdminDialog>
    <HospitalGeofenceSettings />
  </div>;
}
