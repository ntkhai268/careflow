"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import DefaultAvatar from "@/components/ui/DefaultAvatar";
import { actionButtonStyles } from "@/components/ui/action-button-styles";
import { appointmentApi, type ClinicalContextResponse } from "@/lib/appointment-api";
import { consultationApi, type ConsultationResponse } from "@/lib/consultation-api";
import { queueApi, type QueueDashboardResponse } from "@/lib/queue-api";

interface DoctorOverviewProps {
  userId: string;
  name: string;
  department?: string | null;
}

const panelClass = "rounded-xl border border-[#D5E0E6] bg-white";

export default function DoctorOverview({ userId, name, department }: DoctorOverviewProps) {
  const [consultations, setConsultations] = useState<ConsultationResponse[] | null>(null);
  const [assignment, setAssignment] = useState<ClinicalContextResponse | null>(null);
  const [queue, setQueue] = useState<QueueDashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function loadOverview() {
      const today = await consultationApi.getTodayByDoctor(userId).catch(() => null);
      if (!active) return;
      setConsultations(today?.data ?? null);

      const context = await appointmentApi.getClinicalContext().catch(() => null);
      if (!active) return;
      setAssignment(context?.data ?? null);

      const room = context?.data?.rooms[0];
      const roomQueue = room ? await queueApi.getRoomActive(room.roomId).catch(() => null) : null;
      if (!active) return;
      setQueue(roomQueue?.data ?? null);
      setLoading(false);
    }
    void loadOverview();
    return () => { active = false; };
  }, [userId]);

  const room = assignment?.rooms[0];
  const waiting = queue?.entries.filter(({ queueStatus }) => queueStatus === "QUEUED" || queueStatus === "CHECKED_IN");
  const todayPatients = queue && consultations ? new Set([
    ...queue.entries.filter(({ queueStatus }) => queueStatus !== "CANCELLED").map(({ patientId }) => patientId),
    ...consultations.filter(({ status }) => status !== "CANCELLED").map(({ patientId }) => patientId),
  ].filter(Boolean)).size : null;
  const completed = consultations?.filter(({ status }) => status === "COMPLETED").length;
  const inProgress = consultations?.filter(({ status }) => status === "IN_PROGRESS").length;
  const metrics = [
    { label: "Bệnh nhân hôm nay", value: todayPatients, detail: "Hàng đợi của phòng và ca của bác sĩ", color: "text-[#00577E]" },
    { label: "Đang chờ gọi", value: waiting?.length, detail: "Lượt chờ tại phòng", color: "text-[#00577E]" },
    { label: "Đang khám", value: inProgress, detail: "Ca đang khám của bác sĩ", color: "text-[#A86100]" },
    { label: "Đã hoàn tất", value: completed, detail: "Ca hoàn tất của bác sĩ", color: "text-[#1B7F4B]" },
  ];

  const lanes = [
    { label: "Ưu tiên", entries: queue?.priorityQueue, color: "bg-[#DC6868]" },
    { label: "Thông thường", entries: queue?.normalQueue, color: "bg-[#0277A8]" },
    { label: "Đọc kết quả CLS", entries: queue?.resultReviewQueue, color: "bg-[#087F6A]" },
  ];
  const waitingIds = new Set(waiting?.map(({ entryId }) => entryId));
  const today = new Intl.DateTimeFormat("vi-VN", {
    timeZone: "Asia/Ho_Chi_Minh", weekday: "long", day: "numeric", month: "numeric", year: "numeric",
  }).format(new Date());

  return (
    <div className="space-y-5 text-[#17242D]">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Tổng quan hôm nay</h1>
          <p className="mt-1 text-sm text-[#4D626E]">{today}</p>
        </div>
        <Link href="/dashboard/queue" className={actionButtonStyles.primary}>
          Mở hàng đợi
        </Link>
      </header>

      {!loading && (!consultations || !assignment || (room && !queue)) && (
        <p role="status" className="rounded-lg border border-[#EAD5AE] bg-[#FFF8EB] px-4 py-2.5 text-xs text-[#694A13]">
          Một số số liệu chưa tải được. Tải lại trang để thử lại.
        </p>
      )}

      <dl aria-label="Số liệu khám hôm nay" aria-busy={loading} className="grid grid-cols-2 gap-3 lg:grid-cols-4 lg:gap-4">
        {metrics.map(({ label, value, detail, color }) => (
          <div key={label} className={`${panelClass} p-4 sm:p-5`}>
            <dt className="text-xs font-semibold text-[#4D626E]">{label}</dt>
            <dd className={`my-1.5 text-3xl font-bold tabular-nums ${color}`}>{value ?? (loading ? "…" : "—")}</dd>
            <dd className="text-xs text-[#4D626E]">{detail}</dd>
          </div>
        ))}
      </dl>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <section aria-labelledby="overview-lanes" className={`${panelClass} p-5`}>
          <h2 id="overview-lanes" className="text-sm font-bold">Lượt chờ theo làn</h2>
          {waiting ? (
            <ul className="mt-5 space-y-4">
              {lanes.map(({ label, entries, color }) => {
                const count = entries?.filter(({ entryId }) => waitingIds.has(entryId)).length ?? 0;
                return (
                  <li key={label}>
                    <div className="flex items-center justify-between gap-2 text-xs">
                      <span className="font-medium">{label}</span>
                      <span className="font-semibold tabular-nums">{count} lượt</span>
                    </div>
                    <div aria-hidden="true" className="mt-1.5 h-2 overflow-hidden rounded-full bg-[#EDF2F5]">
                      <div className={`h-full rounded-full ${color}`} style={{ width: `${waiting.length ? 100 * count / waiting.length : 0}%` }} />
                    </div>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="mt-4 text-xs text-[#4D626E]">{loading ? "Đang tải hàng đợi…" : room ? "Chưa tải được hàng đợi." : "Chưa có dữ liệu phòng khám."}</p>
          )}
        </section>

        <section aria-labelledby="overview-doctor" className={`${panelClass} p-5`}>
          <h2 id="overview-doctor" className="text-sm font-bold">Thông tin bác sĩ</h2>
          <div className="mt-4 flex items-center gap-3">
            <DefaultAvatar size={40} />
            <p className="min-w-0 break-words text-sm font-semibold">{assignment?.doctorName || name}</p>
          </div>
          <dl className="mt-4 divide-y divide-[#EDF2F5] border-t border-[#EDF2F5] text-xs">
            <div className="grid grid-cols-[auto_minmax(0,1fr)] gap-4 py-3">
              <dt className="text-[#4D626E]">Khoa</dt>
              <dd className="text-right font-medium">{assignment?.departmentDisplayName || department || assignment?.department || "—"}</dd>
            </div>
            <div className="grid grid-cols-[auto_minmax(0,1fr)] gap-4 py-3">
              <dt className="text-[#4D626E]">Phòng đang theo dõi</dt>
              <dd className="text-right font-medium">{room?.roomDisplayName || room?.roomId || (assignment ? "Chưa được phân công" : "—")}</dd>
            </div>
          </dl>
        </section>
      </div>
    </div>
  );
}
