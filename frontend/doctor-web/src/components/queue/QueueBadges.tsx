"use client";

import { QueueEntry } from "@/lib/queue-api";

export const RECEPTION_STATUS_LABELS: Record<string, string> = {
  WAITING: "Đang chờ",
  TICKET_ISSUED: "Chờ tiếp nhận",
  CHECKED_IN: "Đã tiếp nhận",
  QUEUED: "Đang chờ gọi",
  CALLED: "Đã gọi số",
  IN_PROGRESS: "Đang khám",
  COMPLETED: "Hoàn tất",
  MISSED: "Lỡ lượt",
  CANCELLED: "Đã hủy",
  NO_SHOW: "Không đến",
};

const STATUS_COLORS: Record<string, string> = {
  WAITING: "text-warning",
  PENDING: "text-warning",
  TICKET_ISSUED: "text-warning",
  CHECKED_IN: "text-info",
  QUEUED: "text-info",
  CALLED: "text-warning",
  IN_PROGRESS: "text-accent-600",
  CONFIRMED: "text-info",
  COMPLETED: "text-success",
  MISSED: "text-danger",
  CANCELLED: "text-danger",
  NO_SHOW: "text-danger",
};

export const PRIORITY_LABELS: Record<string, string> = {
  APPOINTMENT: "Đặt lịch",
  NORMAL: "Khám thông thường",
  PRIORITY: "Ưu tiên",
  EMERGENCY: "Khẩn cấp",
  WALK_IN: "Vãng lai",
  RESULT_REVIEW: "Đọc kết quả CLS",
};

export function ReceptionStatusText({ status }: { status: string }) {
  return <QueueStatusDot status={status} label={RECEPTION_STATUS_LABELS[status]} />;
}

const DOCTOR_STATUS_LABELS: Record<string, string> = {
  WAITING: "Chờ khám",
  PENDING: "Chờ khám",
  CHECKED_IN: "Đã check-in",
  CONFIRMED: "Đã tiếp nhận",
};

export function QueueStatusDot({ status, label, callAttempts }: { status: string; label?: string; callAttempts?: number }) {
  const text = label || DOCTOR_STATUS_LABELS[status] || RECEPTION_STATUS_LABELS[status] || status;
  const showCallAttempts = status === "CALLED" && callAttempts !== undefined;
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap text-[11px] font-semibold ${STATUS_COLORS[status] || "text-[#4D626E]"}`}>
      <span aria-hidden="true" className="size-1.5 shrink-0 rounded-full bg-current" />
      {showCallAttempts ? `${text} (${callAttempts}/3)` : text}
    </span>
  );
}

export function labStatusLabel(status: string) {
  if (status === "IN_PROGRESS") return "Đang thực hiện";
  if (status === "PENDING") return "Đang chờ";
  return RECEPTION_STATUS_LABELS[status];
}

export function QueuePriorityBadge({ level }: { level: string }) {
  if (level === "PRIORITY" || level === "EMERGENCY") {
    return (
      <span className="inline-flex items-center gap-1.5 text-[10px] leading-none text-[#BA1A1A] font-semibold bg-[#FFDAD6]/60 px-2 py-0.5 rounded-full">
        <span className="w-1.5 h-1.5 rounded-full bg-[#BA1A1A] flex-shrink-0 inline-block align-middle" />
        <span className="leading-none">Ưu tiên</span>
      </span>
    );
  }
  if (level === "RESULT_REVIEW") {
    return (
      <span className="inline-flex items-center gap-1.5 text-[10px] leading-none text-[#087F6A] font-semibold bg-[#D9F3EC] px-2 py-0.5 rounded-full">
        <span className="w-1.5 h-1.5 rounded-full bg-[#087F6A] flex-shrink-0 inline-block align-middle" />
        <span className="leading-none">Đọc kết quả CLS</span>
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 text-[10px] leading-none text-[#00577E] font-semibold bg-[#DDF3FC] px-2 py-0.5 rounded-full">
      <span className="w-1.5 h-1.5 rounded-full bg-[#0277A8] flex-shrink-0 inline-block align-middle" />
      <span className="leading-none">Khám thông thường</span>
    </span>
  );
}

export function pharmacyStatusLabel(status: QueueEntry["queueStatus"] | string) {
  switch (status) {
    case "WAITING":
    case "TICKET_ISSUED":
      return "Chờ tiếp nhận đơn";
    case "CHECKED_IN":
      return "Chờ gọi nhận thuốc";
    case "QUEUED":
      return "Đang chờ gọi";
    case "CALLED":
      return "Đã gọi tới quầy";
    case "IN_PROGRESS":
      return "Đang đối chiếu & cấp phát";
    case "COMPLETED":
      return "Đã phát thuốc";
    case "MISSED":
      return "Lỡ lượt nhận thuốc";
    case "CANCELLED":
      return "Đã hủy";
    default:
      return status;
  }
}
