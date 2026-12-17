"use client";

import { actionButtonStyles } from "@/components/ui/action-button-styles";
import { PatientOperationalResponse } from "@/lib/patient-api";
import { QueueEntry } from "@/lib/queue-api";
import { PRIORITY_LABELS, ReceptionStatusText } from "./QueueBadges";
import { QueueNumber, QueuePanel, QueueTable, QueueTableMessage, queueRowClass } from "./QueueList";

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
  return (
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
        { label: "Thao tác", className: "text-right" },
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
                <div className="flex flex-wrap items-center justify-end gap-2">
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
                    className={actionButtonStyles.secondary}
                  >
                    Gọi lại
                  </button>
                  <button
                    type="button"
                    onClick={() => onMissEntry(entry)}
                    disabled={isProcessing || !canMiss}
                    className={actionButtonStyles.danger}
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
  );
}
