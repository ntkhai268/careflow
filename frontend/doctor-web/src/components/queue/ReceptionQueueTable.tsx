"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { actionButtonStyles } from "@/components/ui/action-button-styles";
import { PatientOperationalResponse } from "@/lib/patient-api";
import { QueueEntry } from "@/lib/queue-api";
import { PRIORITY_LABELS, ReceptionStatusText } from "./QueueBadges";
import { QueueNumber, QueuePanel, QueueTable, QueueTableMessage, queueRowClass } from "./QueueList";

function suggestedAgeReason(birth: string | undefined, day: string): string | null {
  if (!birth || !/^\d{4}-\d{2}-\d{2}$/.test(birth) || !/^\d{4}-\d{2}-\d{2}$/.test(day)) return null;
  const b = new Date(`${birth}T00:00:00Z`), d = new Date(`${day}T00:00:00Z`);
  if (Number.isNaN(b.getTime()) || Number.isNaN(d.getTime()) || b.toISOString().slice(0, 10) !== birth || d.toISOString().slice(0, 10) !== day || b > d) return null;
  const age = d.getUTCFullYear() - b.getUTCFullYear() - (day.slice(5) < birth.slice(5) ? 1 : 0);
  return age < 6 ? "AGE_UNDER_6" : age >= 75 ? "AGE_75_PLUS" : null;
}

interface ReceptionQueueTableProps {
  roomId: string;
  roomError: string | null;
  queueError: string | null;
  isLoadingQueue: boolean;
  roomEntries: QueueEntry[] | null;
  patientDetails: Record<string, PatientOperationalResponse | null>;
  processingEntryId: string | null;
  onRefreshQueue: () => void;
  onCheckInEntry: (entry: QueueEntry) => void;
  onRecallEntry: (entry: QueueEntry) => void;
  onMissEntry: (entry: QueueEntry) => void;
}

export default function ReceptionQueueTable({
  roomId,
  roomError,
  queueError,
  isLoadingQueue,
  roomEntries,
  patientDetails,
  processingEntryId,
  onRefreshQueue,
  onCheckInEntry,
  onRecallEntry,
  onMissEntry,
}: ReceptionQueueTableProps) {
  const [priorityEntry, setPriorityEntry] = useState<QueueEntry | null>(null);
  const [priorityReason, setPriorityReason] = useState("");
  const [priorityError, setPriorityError] = useState<string | null>(null);
  const [priorityBusy, setPriorityBusy] = useState(false);
  async function savePriority(reason: string | null) {
    if (!priorityEntry || priorityBusy) return;
    setPriorityBusy(true); setPriorityError(null);
    try {
      await api.put(`/api/queues/entries/${encodeURIComponent(priorityEntry.entryId)}/priority`, { priorityReasonCode: reason });
      setPriorityEntry(null); onRefreshQueue();
    } catch (error) { setPriorityError(error instanceof Error ? error.message : "Không cập nhật được ưu tiên."); }
    finally { setPriorityBusy(false); }
  }
  return (
    <>

    <QueuePanel
      title="Danh sách tiếp nhận trong ngày"
      titleId="reception-queue-heading"
      context="Tự cập nhật mỗi 10 giây."
      count={roomEntries?.length}
      actions={<button type="button" onClick={onRefreshQueue} className={actionButtonStyles.secondary}>Tải lại</button>}
    >
      <QueueTable columns={[
        { label: "Số thứ tự" },
        { label: "Bệnh nhân" },
        { label: "Loại lượt" },
        { label: "Trạng thái" },
        { label: "Khung giờ hẹn" },
        { label: "Thời gian tiếp nhận" },
        { label: "Thao tác", className: "text-left" },
      ]}>
        {roomError || queueError ? (
          <QueueTableMessage columns={7} tone="error">{roomError || queueError}</QueueTableMessage>
        ) : isLoadingQueue || !roomId ? (
          <QueueTableMessage columns={7} tone="loading">Đang tải hàng đợi…</QueueTableMessage>
        ) : (roomEntries ?? []).length === 0 ? (
          <QueueTableMessage columns={7}>Chưa có lượt tiếp nhận tại phòng hôm nay.</QueueTableMessage>
        ) : (roomEntries ?? []).map((entry) => {
          const patient = patientDetails[entry.patientId];
          const isProcessing = processingEntryId === entry.entryId;
          const canCheckIn =
            entry.queueStatus === "WAITING" || entry.queueStatus === "TICKET_ISSUED";
          const canRecall =
            entry.queueStatus === "CHECKED_IN" ||
            entry.queueStatus === "QUEUED" ||
            (entry.queueStatus === "CALLED" && entry.callAttempts < 3);
          const canMiss = entry.queueStatus === "CALLED";

          return (
            <tr
              key={entry.entryId}
              className={queueRowClass}
            >
              <td className="whitespace-nowrap px-5 py-3">
                <QueueNumber>{entry.queueNumber}</QueueNumber>
              </td>
              <td className="whitespace-nowrap px-4 py-3">
                {patient ? (
                  <div className="flex items-baseline gap-2">
                    <span className="whitespace-nowrap text-xs font-bold text-[#17242D]">
                      {patient.fullName}
                    </span>
                    <span className="whitespace-nowrap font-mono text-[11px] text-[#667985]">
                      ({patient.id.slice(0, 8).toUpperCase()} ·{" "}
                      {patient.gender === "MALE"
                        ? "Nam"
                        : patient.gender === "FEMALE"
                          ? "Nữ"
                          : patient.gender || "Chưa rõ"}
                      {patient.dateOfBirth
                        ? ` · ${new Date(patient.dateOfBirth).getFullYear()}`
                        : ""}
                      )
                    </span>
                  </div>
                ) : (
                  <div className="flex items-baseline gap-2">
                    <span className="whitespace-nowrap text-xs font-medium text-[#667985]">
                      Đang tải thông tin
                    </span>
                    <span className="whitespace-nowrap font-mono text-[11px] text-[#667985]">
                      ({entry.patientId.slice(0, 8).toUpperCase()})
                    </span>
                  </div>
                )}
              </td>
              <td className="whitespace-nowrap px-4 py-3 text-xs font-medium text-[#4D626E]">
                {PRIORITY_LABELS[entry.priorityLevel] || entry.priorityLevel}
              </td>
              <td className="whitespace-nowrap px-4 py-3">
                <ReceptionStatusText status={entry.queueStatus} />
              </td>
              <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-[#4D626E]">
                {entry.timeSlot || (entry.scheduledStartAt
                  ? new Date(entry.scheduledStartAt).toLocaleTimeString("vi-VN", {
                      hour: "2-digit",
                      minute: "2-digit",
                    })
                  : "—")}
              </td>
              <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-[#4D626E]">
                {entry.checkedInAt
                  ? new Date(entry.checkedInAt).toLocaleTimeString("vi-VN", {
                      hour: "2-digit",
                      minute: "2-digit",
                    })
                  : "Chưa tiếp nhận"}
              </td>
              <td className="whitespace-nowrap px-5 py-3">
                <div className="flex flex-nowrap items-center justify-start gap-1.5">
                  {entry.priorityLevel !== "EMERGENCY" && (!entry.type || entry.type === "CONSULTATION") && entry.consultationPhase !== "RESULT_REVIEW" && (["WAITING", "CHECKED_IN", "QUEUED"].includes(entry.queueStatus)) && (
                    <button type="button" className={actionButtonStyles.compact} disabled={isProcessing} onClick={() => { setPriorityEntry(entry); setPriorityReason(suggestedAgeReason(patient?.dateOfBirth, entry.queueDate) ?? ""); setPriorityError(null); }}>
                      {entry.queueClass === "PRIORITY" ? "Sửa ưu tiên" : "Xác nhận ưu tiên"}
                    </button>
                  )}
                  {canCheckIn && (
                    <button
                      type="button"
                      onClick={() => onCheckInEntry(entry)}
                      disabled={isProcessing}
                      className={actionButtonStyles.primary}
                    >
                      {isProcessing ? "Đang xử lý" : "Duyệt vào"}
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => onRecallEntry(entry)}
                    disabled={isProcessing || !canRecall}
                    title={
                      entry.queueStatus === "CALLED" && entry.callAttempts >= 3
                        ? "Đã gọi đủ 3 lần; hãy đánh dấu vắng mặt nếu bệnh nhân không đến."
                        : !canRecall
                          ? "Chỉ gọi lượt đã tiếp nhận hoặc đang được gọi."
                          : "Gọi bệnh nhân"
                    }
                    className={actionButtonStyles.compact}
                  >
                    Gọi lại
                  </button>
                  <button
                    type="button"
                    onClick={() => onMissEntry(entry)}
                    disabled={isProcessing || !canMiss}
                    className={actionButtonStyles.dangerCompact}
                  >
                    Vắng mặt
                  </button>
                </div>
              </td>
            </tr>
          );
        })}
      </QueueTable>
    </QueuePanel>
    {priorityEntry && <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" role="presentation">
      <div role="dialog" aria-modal="true" aria-labelledby="priority-title" className="w-full max-w-lg rounded-xl bg-white p-5 shadow-xl">
        <h2 id="priority-title" className="text-lg font-bold">Xác nhận ưu tiên</h2>
        <p className="mt-2 text-sm">Đối chiếu hồ sơ hoặc giấy tờ trước khi chọn lý do cho lượt {priorityEntry.queueNumber}.</p>
        {suggestedAgeReason(patientDetails[priorityEntry.patientId]?.dateOfBirth, priorityEntry.queueDate) && <p className="mt-2 text-sm text-[#00577E]">Hệ thống gợi ý theo ngày sinh trong hồ sơ. Hãy đối chiếu trước khi xác nhận.</p>}
        <div className="mt-4 space-y-2">
          {([
            ["AGE_UNDER_6", "Trẻ dưới 6 tuổi"], ["AGE_75_PLUS", "Từ đủ 75 tuổi"],
            ["PREGNANT", "Phụ nữ có thai"], ["DISABILITY_SEVERE", "Khuyết tật nặng"],
            ["DISABILITY_VERY_SEVERE", "Khuyết tật đặc biệt nặng"], ["MERITORIOUS", "Người có công với cách mạng"],
          ] as const).map(([value, label]) => <label key={value} className="flex items-center gap-2 rounded-lg border p-2 text-sm"><input type="radio" name="priority-reason" value={value} checked={priorityReason === value} onChange={() => setPriorityReason(value)} />{label}</label>)}
        </div>
        {priorityError && <p role="alert" className="mt-3 text-sm text-red-700">{priorityError}</p>}
        <div className="mt-4 flex flex-wrap justify-end gap-2">
          {priorityEntry.queueClass === "PRIORITY" && <button type="button" className={actionButtonStyles.danger} disabled={priorityBusy} onClick={() => void savePriority(null)}>Bỏ ưu tiên</button>}
          <button type="button" className={actionButtonStyles.secondary} disabled={priorityBusy} onClick={() => setPriorityEntry(null)}>Hủy</button>
          <button type="button" className={actionButtonStyles.primary} disabled={priorityBusy || !priorityReason} onClick={() => void savePriority(priorityReason)}>{priorityBusy ? "Đang lưu" : "Xác nhận"}</button>
        </div>
      </div>
    </div>}
    </>
  );
}
