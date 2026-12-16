"use client";

import DefaultAvatar from "@/components/ui/DefaultAvatar";
import DoctorOverview from "@/components/DoctorOverview";
import { useState, useEffect } from "react";
import { useAuth } from "@/contexts/AuthContext";
import { useRouter } from "next/navigation";
import { queueApi } from "@/lib/queue-api";
import { getErrorMessage } from "@/lib/error-utils";
import Link from "next/link";
import { visitTime } from "@/lib/patient-display";
import { labStatusLabel, pharmacyStatusLabel, QueueStatusDot } from "@/components/queue/QueueBadges";
import { QueueNumber, QueuePanel, QueueTable, QueueTableMessage, queueRowClass } from "@/components/queue/QueueList";
import { actionButtonStyles } from "@/components/ui/action-button-styles";

interface DisplayQueuePatient {
  entryId: string;
  queueNo: string;
  appointmentId: string | null;
  patientId: string;
  name: string;
  age: number | null;
  department: string;
  status: string;
  time: string;
}

export default function DashboardGeneralPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [errorMessage, setErrorMessage] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [queuePatients, setQueuePatients] = useState<DisplayQueuePatient[] | null>(null);
  const [waitingCount, setWaitingCount] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const isAdmin = user?.role?.toUpperCase().includes("ADMIN");
  const isLabTech = user?.role?.toUpperCase().includes("LAB");
  const isStaff = user?.role?.toUpperCase().includes("STAFF");

  useEffect(() => {
    if (isAdmin) {
      router.replace("/admin");
    }
  }, [isAdmin, router]);

  useEffect(() => {
    if (!isLabTech && !isStaff) return;
    let active = true;
    async function loadDashboardData() {
      setIsLoading(true);
      setErrorMessage("");
      try {
        const point = isLabTech ? "LAB-HEMATOLOGY-01" : "PHARMACY-MAIN-01";
        const { data } = await queueApi.getServicePointActive(point);
        if (!active) return;
        const entries = data?.entries ?? [];
        setWaitingCount(entries.length);
        setQueuePatients(entries.map((entry) => ({
          entryId: entry.entryId,
          queueNo: entry.queueNumber,
          appointmentId: entry.appointmentId,
          patientId: entry.patientId,
          name: entry.patientName || `Bệnh nhân (${entry.patientId.slice(0, 6)})`,
          age: null,
          department: isLabTech ? "Khu Xét nghiệm Cận lâm sàng" : "Quầy Phát thuốc",
          status: entry.queueStatus,
          time: visitTime(entry.scheduledStartAt),
        })));
      } catch (error) {
        if (!active) return;
        setWaitingCount(null);
        setQueuePatients(null);
        setErrorMessage(getErrorMessage(error, "Không thể tải dữ liệu khám bệnh. Vui lòng thử lại."));
      } finally {
        if (active) setIsLoading(false);
      }
    }
    void loadDashboardData();
    return () => { active = false; };
  }, [isLabTech, isStaff, user?.id]);

  if (!user || isAdmin) return null;
  if (!isLabTech && !isStaff) {
    return (
      <DoctorOverview
        key={user.id}
        userId={user.id}
        name={user.fullName || user.username || "Bác sĩ"}
        department={user.department || user.title?.split(" - ")[1]}
      />
    );
  }

  const queueHref = isLabTech ? "/lab/queue" : "/staff/pharmacy";
  const handleCallPatient = () => router.push(queueHref);

  const safeQueuePatients = queuePatients ?? [];
  const filteredQueuePatients = safeQueuePatients.filter(
    (p) => !searchQuery.trim() || p.name.toLowerCase().includes(searchQuery.toLowerCase().trim())
  );
  const displayDoctorTitle =
    user?.title?.split(" - ")[0] ||
    user?.fullName ||
    user?.username ||
    (isLabTech ? "Kỹ thuật viên" : isStaff ? "Nhân viên Tiếp nhận & Dược" : "Bác sĩ");
  const displayDept = user?.department || user?.title?.split(" - ")[1] || "";

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-xl font-bold text-[#17242D] tracking-tight">
              Xin chào, {displayDoctorTitle}
            </h1>
            {displayDept && (
              <span className="text-xs font-medium text-[#4D626E]">
                {displayDept}
              </span>
            )}
          </div>
          <p className="mt-1 text-xs text-[#4D626E]">
            {isLabTech ? "Tổng quan cận lâm sàng" : "Tổng quan quầy dược"}
          </p>
        </div>
      </div>

      {/* Error */}
      {errorMessage && (
        <div className="flex items-center gap-2 px-4 py-3 bg-[#FFDAD6] border border-[#BA1A1A]/25 rounded-xl text-xs font-semibold text-[#BA1A1A]">
          <svg
            className="w-4 h-4 flex-shrink-0"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
          {errorMessage}
        </div>
      )}

      {/* Stat Cards (No decorative icons inside stat cards per design.md, unified clean clinical surface) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Waiting */}
        <div className="bg-white rounded-xl border border-[#D5E0E6] px-5 py-4 shadow-[0_2px_8px_rgba(23,36,45,0.03)] flex items-center justify-between">
          <div>
            <p className="text-[11px] text-[#4D626E] font-semibold uppercase tracking-wider">
              Bệnh nhân đang chờ
            </p>
            <p className="text-2xl font-extrabold text-[#17242D] font-mono mt-1">
              {waitingCount ?? "—"}
            </p>
          </div>
        </div>

        {/* Queue shortcut card depending on Role */}
        <Link
          href={queueHref}
          className="rounded-xl px-5 py-4 shadow-[0_4px_12px_rgba(2,119,168,0.16)] hover:shadow-[0_6px_16px_rgba(2,119,168,0.24)] transition-all flex items-center justify-between group"
          style={{ background: "linear-gradient(135deg, #0277A8 0%, #00577E 100%)" }}
        >
          <span className="text-sm font-bold text-white">
            {isLabTech ? "Mở hàng đợi CLS" : "Mở hàng đợi phát thuốc"}
          </span>
          <div aria-hidden="true" className="h-8 w-8 rounded-lg bg-white/15 flex items-center justify-center text-white font-bold">
            →
          </div>
        </Link>
      </div>

      <QueuePanel
        title={isLabTech ? "Hàng đợi cận lâm sàng" : "Hàng đợi phát thuốc"}
        titleId="overview-queue-heading"
        count={waitingCount ?? undefined}
        className="max-h-[480px]"
        actions={<div className="flex items-center gap-3">
              <div className="relative">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Tìm bệnh nhân theo tên..."
                  className="w-48 border border-[#D5E0E6] bg-[#F5F8FA] px-3 py-1.5 text-xs text-[#17242D] rounded-lg focus:bg-white focus:border-[#0277A8] focus:outline-none transition-all placeholder:text-[#667985]"
                />
                {searchQuery && (
                  <button
                    onClick={() => setSearchQuery("")}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#667985] hover:text-[#17242D] text-xs font-bold"
                  >
                    ✕
                  </button>
                )}
              </div>

              <Link
                href={queueHref}
                className="text-[11px] font-bold text-[#0277A8] hover:text-[#00577E] transition-colors flex items-center gap-0.5 whitespace-nowrap"
              >
                Xem tất cả
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 5l7 7-7 7"
                  />
                </svg>
              </Link>
            </div>}
      >
        <QueueTable columns={[
          { label: "Số thứ tự", className: "w-20" },
          { label: "Bệnh nhân" },
          { label: "Tuổi", className: "w-20" },
          { label: "Giờ vào", className: "w-24" },
          { label: "Trạng thái", className: "w-32" },
          { label: "Thao tác", className: "w-32 text-right" },
        ]}>
          {isLoading ? (
            <QueueTableMessage columns={6} tone="loading">Đang tải hàng đợi…</QueueTableMessage>
          ) : filteredQueuePatients.length === 0 ? (
            <QueueTableMessage columns={6}>
              {searchQuery ? `Không tìm thấy bệnh nhân nào khớp với "${searchQuery}"` : "Chưa có lượt trong hàng đợi."}
            </QueueTableMessage>
          ) : (
            filteredQueuePatients.map((patient) => (
              <tr
                key={patient.queueNo}
                className={`${queueRowClass} cursor-pointer`}
                onClick={() => handleCallPatient()}
              >
                <td className="px-5 py-3 font-mono font-bold text-[#00577E]">
                  <QueueNumber>{patient.queueNo}</QueueNumber>
                </td>
                <td className="px-5 py-3">
                  <div className="flex items-center gap-2.5">
                    <DefaultAvatar size={28} />
                    <span className="font-semibold text-[#17242D]">{patient.name}</span>
                  </div>
                </td>
                <td className="px-5 py-3 text-[#4D626E] font-mono">{patient.age ?? "—"}</td>
                <td className="px-5 py-3 text-[#4D626E] font-mono">{patient.time}</td>
                <td className="px-5 py-3">
                  <QueueStatusDot status={patient.status}
                    label={isStaff ? pharmacyStatusLabel(patient.status) : labStatusLabel(patient.status)} />
                </td>
                <td className="px-5 py-3 text-right">
                  <button
                    type="button"
                    onClick={(event) => {
                      event.stopPropagation();
                      handleCallPatient();
                    }}
                    className={actionButtonStyles.secondary}
                  >
                    Mở hàng đợi
                  </button>
                </td>
              </tr>
            ))
          )}
        </QueueTable>
      </QueuePanel>
    </div>
  );
}
