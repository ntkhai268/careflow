"use client";

import { useCallback, useRef, useState, useEffect } from "react";
import { useAuth } from "@/contexts/AuthContext";
import { useRouter } from "next/navigation";
import { queueApi, QueueEntry, QueueDashboardResponse } from "@/lib/queue-api";
import { consultationApi, type ConsultationResponse } from "@/lib/consultation-api";
import { patientApi } from "@/lib/patient-api";
import { appointmentApi } from "@/lib/appointment-api";
import { getErrorMessage } from "@/lib/error-utils";
import Link from "next/link";
import { QueueStatusDot, RECEPTION_STATUS_LABELS } from "@/components/queue/QueueBadges";
import DefaultAvatar from "@/components/ui/DefaultAvatar";
import { actionButtonStyles } from "@/components/ui/action-button-styles";
import { patientAge, visitTime } from "@/lib/patient-display";
import { notifyAi, useVisibilityPolling } from "@/components/queue/useQueueOperations";

export default function DashboardQueuePage() {
  const { user } = useAuth();
  const router = useRouter();

  const [dashboardData, setDashboardData] = useState<QueueDashboardResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [fetchError, setFetchError] = useState<string | null>(null);

  const [patientDetails, setPatientDetails] = useState<Record<string, { name: string; age: number | null }>>({});
  const patientDetailsRef = useRef<typeof patientDetails>({});
  const [recentCompleted, setRecentCompleted] = useState<ConsultationResponse[] | null>(null);
  const [completedLoadError, setCompletedLoadError] = useState(false);
  const [isCallingNext, setIsCallingNext] = useState(false);
  const [callingEntryId, setCallingEntryId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState("");
  const [activeConsultationId, setActiveConsultationId] = useState<string | null>(null);

  const [roomId, setRoomId] = useState<string | null>(null);
  const [laneFilter, setLaneFilter] = useState<"ALL" | NonNullable<QueueEntry["schedulingLane"]>>("ALL");
  const [searchQuery, setSearchQuery] = useState("");

  const loadQueue = useCallback(async (targetRoomId?: string, background = false) => {
    if (!targetRoomId) return;
    if (!background) setIsLoading(true);
    setFetchError(null);
    try {
      const res = await queueApi.getRoomActive(targetRoomId);
      setDashboardData(res.data ?? null);
    } catch {
      setFetchError("Không thể tải dữ liệu hàng đợi khám. Vui lòng thử lại.");
      setDashboardData(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!dashboardData?.entries.length) return;
    let active = true;
    const entries = dashboardData.entries;
    async function loadPatientDetails() {
      const pMap = { ...patientDetailsRef.current };
      const patients = new Map(entries.map(({ patientId, patientName }) => [patientId, patientName]));
      for (const [patientId, patientName] of patients) {
        if (!active) return;
        if (!patientId || pMap[patientId]) continue;
        const fallbackName = patientName || `Bệnh nhân (${patientId.slice(0, 8)})`;
        try {
          const { data: profile } = await patientApi.getPatientById(patientId);
          pMap[patientId] = { name: profile?.fullName || fallbackName, age: patientAge(profile?.dateOfBirth) };
        } catch {
          pMap[patientId] = { name: fallbackName, age: null };
        }
      }
      if (!active) return;
      patientDetailsRef.current = pMap;
      setPatientDetails(pMap);
    }
    void loadPatientDetails();
    return () => { active = false; };
  }, [dashboardData?.entries]);

  useEffect(() => {
    if (!user) return;
    let active = true;
    const loadClinicalContextAndQueue = async () => {
      setIsLoading(true);
      setFetchError(null);
      try {
        const contextRes = await appointmentApi.getClinicalContext();
        const assignedRoom = contextRes.data?.rooms?.[0];
        if (!assignedRoom) {
          throw new Error("Bác sĩ chưa được phân công phòng khám.");
        }
        if (!active) return;
        setRoomId(assignedRoom.roomId);
        await loadQueue(assignedRoom.roomId);
      } catch (err: unknown) {
        if (!active) return;
        setFetchError(getErrorMessage(err, "Không thể tải thông tin phân công phòng khám."));
        setDashboardData(null);
        setIsLoading(false);
      }
    };
    void loadClinicalContextAndQueue();
    return () => {
      active = false;
    };
  }, [user, loadQueue]);

  useEffect(() => {
    if (!user?.id) return;
    let active = true;
    void consultationApi.getTodayByDoctor(user.id).then(
      ({ data }) => {
        if (!active) return;
        setCompletedLoadError(false);
        setRecentCompleted((data ?? [])
          .filter(({ status }) => status === "COMPLETED")
          .sort((a, b) => Date.parse(b.completedAt || b.updatedAt) - Date.parse(a.completedAt || a.updatedAt)));
      },
      () => { if (active) setCompletedLoadError(true); },
    );
    return () => { active = false; };
  }, [user?.id]);

  useVisibilityPolling(Boolean(roomId), () => {
    if (roomId) void loadQueue(roomId, true);
  });

  const handleCallNext = async () => {
    if (!user || !roomId) return;
    setIsCallingNext(true);
    setErrorMessage("");
    setActiveConsultationId(null);
    try {
      const consRes = await consultationApi.getByDoctor(user.id);
      const activeCons = (consRes.data ?? []).find((c) => c.status === "IN_PROGRESS");
      if (activeCons) {
        setActiveConsultationId(activeCons.id);
        setErrorMessage(
          "Bạn đang có một ca khám chưa hoàn tất. Vào ca khám để xử lý trước khi gọi bệnh nhân tiếp theo."
        );
        notifyAi(
          "Bác sĩ hiện tại đang có một ca khám chưa hoàn tất. Vui lòng hoàn thành lượt khám hiện tại trước khi gọi bệnh nhân tiếp theo.",
          activeCons.id
        );
        setIsCallingNext(false);
        return;
      }

      const callRes = await queueApi.callNextInRoom(roomId);
      const nextEntry = callRes.data;

      if (nextEntry && nextEntry.queueNumber) {
        await loadQueue(roomId);
      } else {
        notifyAi("Bác sĩ ơi, hiện tại chưa có bệnh nhân nào đâu ạ!");
        await loadQueue(roomId);
      }
    } catch (err: unknown) {
      setErrorMessage(getErrorMessage(err, "Không thể gọi bệnh nhân tiếp theo."));
    } finally {
      setIsCallingNext(false);
    }
  };

  const handleCallEntry = async (entry: QueueEntry) => {
    if (!user || !roomId) return;
    setCallingEntryId(entry.entryId);
    setErrorMessage("");
    setActiveConsultationId(null);
    try {
      const consRes = await consultationApi.getByDoctor(user.id);
      const activeCons = (consRes.data ?? []).find((c) => c.status === "IN_PROGRESS");
      const isSameConsultation =
        activeCons &&
        (activeCons.queueEntryId === entry.entryId ||
          (!!entry.appointmentId && activeCons.appointmentId === entry.appointmentId));

      if (activeCons && !isSameConsultation) {
        setActiveConsultationId(activeCons.id);
        setErrorMessage(
          "Bạn đang có một ca khám chưa hoàn tất. Vào ca khám để xử lý trước khi gọi bệnh nhân khác."
        );
        notifyAi(
          "Bác sĩ hiện tại đang có một ca khám chưa hoàn tất. Vui lòng hoàn thành lượt khám hiện tại trước khi gọi bệnh nhân khác.",
          activeCons.id
        );
        setCallingEntryId(null);
        return;
      }

      if (entry.queueStatus === "CHECKED_IN" || entry.queueStatus === "QUEUED") {
        await queueApi.callEntry(entry.entryId);
        await loadQueue(roomId);
        return;
      }

      if (entry.consultationPhase === "RESULT_REVIEW") {
        if (!entry.consultationId) throw new Error("Lượt đọc kết quả chưa liên kết ca khám.");
        const resumed = await consultationApi.resume(entry.consultationId);
        const appointmentId = resumed.data.appointmentId;
        if (appointmentId) {
          const initial = await queueApi.getTicket(appointmentId);
          if (initial.data.status === "IN_PROGRESS" && initial.data.ticketId !== entry.entryId) {
            await queueApi.completeEntry(initial.data.ticketId);
          }
        }
        if (entry.queueStatus === "CALLED") await queueApi.startEntry(entry.entryId);
        router.push(`/consultation/${resumed.data.id}?entryId=${entry.entryId}`);
        return;
      }

      if (entry.queueStatus === "IN_PROGRESS" && isSameConsultation) {
        router.push(`/consultation/${activeCons.id}?entryId=${entry.entryId}`);
        return;
      }

      const res = await consultationApi.createConsultation({
        appointmentId: entry.appointmentId,
        queueEntryId: entry.entryId,
        patientId: entry.patientId,
        doctorId: user.id,
      });
      const consultation = res.data;

      if (entry.queueStatus === "CALLED") {
        await queueApi.startEntry(entry.entryId);
      }
      router.push(`/consultation/${consultation.id}?entryId=${entry.entryId}`);
    } catch (err: unknown) {
      setErrorMessage(getErrorMessage(err, "Không thể khởi tạo ca khám cho bệnh nhân."));
    } finally {
      setCallingEntryId(null);
    }
  };

  const handleMissedAction = async (
    entry: QueueEntry,
    action: "recall" | "miss" | "requeue",
    position?: "FRONT" | "BACK"
  ) => {
    if (!roomId || callingEntryId) return;
    setCallingEntryId(entry.entryId);
    setErrorMessage("");
    try {
      if (action === "recall") await queueApi.recallEntry(entry.entryId);
      else if (action === "miss") await queueApi.missEntry(entry.entryId);
      else await queueApi.requeueEntry(entry.entryId, position);
    } catch (e) {
      setErrorMessage(getErrorMessage(e, "Không thể cập nhật lượt khám."));
    } finally {
      await loadQueue(roomId, true);
      setCallingEntryId(null);
    }
  };

  const safeEntries = dashboardData?.entries ?? [];
  const recommended = dashboardData?.recommendedNext;
  const hasCallableEntry =
    dashboardData?.receptionActive !== false &&
    safeEntries.some(
      (entry) => entry.queueStatus === "CHECKED_IN" || entry.queueStatus === "QUEUED"
    );
  const actionLabel = (status: QueueEntry["queueStatus"]) => {
    if (status === "CALLED") return "Bắt đầu khám";
    if (status === "IN_PROGRESS") return "Vào khám";
    return "Gọi số";
  };
  const laneOf = (entry: QueueEntry) =>
    entry.schedulingLane ??
    (entry.consultationPhase === "RESULT_REVIEW" || entry.priorityLevel === "RESULT_REVIEW"
      ? "RESULT_REVIEW"
      : entry.queueClass === "PRIORITY" ||
          entry.priorityLevel === "PRIORITY" ||
          entry.priorityLevel === "EMERGENCY"
        ? "PRIORITY"
        : "NORMAL");

  const lanes = [
    { key: "PRIORITY", label: "Ưu tiên", entries: dashboardData?.priorityQueue },
    { key: "NORMAL", label: "Thông thường", entries: dashboardData?.normalQueue },
    { key: "RESULT_REVIEW", label: "Đọc KQ CLS", entries: dashboardData?.resultReviewQueue },
  ] as const;
  const queueRows = [
    ...safeEntries.filter(({ queueStatus }) => queueStatus === "CALLED").map((entry) => ({ entry, lane: laneOf(entry) })),
    ...lanes.flatMap(({ key, entries }) =>
      (entries ?? safeEntries.filter((entry) => laneOf(entry) === key))
        .filter(({ queueStatus }) => queueStatus !== "CALLED" && queueStatus !== "MISSED")
        .map((entry) => ({ entry, lane: key })),
    ),
  ];
  const nameOf = (entry: QueueEntry) => entry.patientName || patientDetails[entry.patientId]?.name || "Bệnh nhân";
  const query = searchQuery.trim().toLocaleLowerCase("vi-VN");
  const visibleRows = queueRows.filter(({ entry, lane }) =>
    (laneFilter === "ALL" || lane === laneFilter) &&
    (!query || `${entry.queueNumber} ${nameOf(entry)}`.toLocaleLowerCase("vi-VN").includes(query)),
  );
  const missedEntries = safeEntries.filter(({ queueStatus }) => queueStatus === "MISSED");

  return (
    <div className="space-y-5 text-[#17242D]">
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <section aria-labelledby="queue-heading" className="flex h-[480px] min-w-0 flex-col rounded-xl border border-[#D5E0E6] bg-white shadow-[0_2px_8px_rgba(23,36,45,0.03)]">
          <header className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[#D5E0E6] px-4 py-3.5 sm:px-5">
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 id="queue-heading" className="text-sm font-bold">Hàng đợi khám cần xử lý</h1>
              {dashboardData && (
                <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-[#DDF3FC] px-1.5 text-[10px] font-bold text-[#00577E]">
                  {queueRows.length}
                </span>
              )}
              {(dashboardData?.roomCode || roomId) && <span className="text-xs text-[#667985]">{dashboardData?.roomCode || roomId}</span>}
            </div>
            <input
              type="search"
              aria-label="Tìm theo tên hoặc số lượt"
              placeholder="Tìm theo tên hoặc số lượt"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              className="w-52 max-w-full rounded-lg border border-[#D5E0E6] bg-[#F5F8FA] px-3 py-1.5 text-xs placeholder:text-[#667985] focus:border-[#0277A8] focus:bg-white focus:outline-none"
            />
          </header>

          {dashboardData?.receptionActive === false && (
            <p role="status" className="border-b border-[#D5E0E6] px-5 py-2 text-xs text-[#4D626E]">Phòng đang tạm ngừng tiếp nhận và gọi lượt mới.</p>
          )}
          {errorMessage && (
            <div role="alert" className="flex shrink-0 flex-wrap items-center gap-x-3 border-b border-[#D5E0E6] px-5 py-2 text-xs">
              <p>{errorMessage}</p>
              {activeConsultationId && (
                <Link href={`/consultation/${activeConsultationId}`} className={actionButtonStyles.quiet}>Tiếp tục khám</Link>
              )}
            </div>
          )}

          <div role="group" aria-label="Lọc làn khám" className="flex shrink-0 flex-wrap gap-x-3 border-b border-[#D5E0E6] px-4 text-[11px] sm:px-5">
            {[{ key: "ALL" as const, label: "Tất cả" }, ...lanes].map(({ key, label }) => (
              <button
                key={key}
                type="button"
                aria-pressed={laneFilter === key}
                onClick={() => setLaneFilter(key)}
                className={`inline-flex items-center gap-1 whitespace-nowrap border-b-2 py-2 focus-visible:outline-2 focus-visible:outline-[#0277A8] ${laneFilter === key ? "border-[#0277A8] font-semibold text-[#00577E]" : "border-transparent text-[#4D626E]"}`}
              >
                {label}
                <span className="tabular-nums">{key === "ALL" ? queueRows.length : queueRows.filter(({ lane }) => lane === key).length}</span>
              </button>
            ))}
          </div>

          <div className="custom-scrollbar min-h-0 flex-1 overflow-auto">
            <table className="w-full min-w-[560px] text-left text-xs">
              <thead className="sticky top-0 z-10 bg-[#EDF2F5] text-[10px] uppercase tracking-wider text-[#4D626E]">
                <tr className="border-b border-[#D5E0E6]">
                  <th scope="col" className="w-20 px-4 py-3">STT</th>
                  <th scope="col" className="px-4 py-3">Bệnh nhân</th>
                  <th scope="col" className="w-16 px-3 py-3">Tuổi</th>
                  <th scope="col" className="w-20 whitespace-nowrap px-3 py-3">Giờ vào</th>
                  <th scope="col" className="w-32 px-3 py-3">Trạng thái</th>
                  <th scope="col" className="w-32 px-4 py-3 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EDF2F5]">
                {isLoading || fetchError || visibleRows.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-5 py-10 text-center text-[#667985]">
                      {isLoading ? <span role="status">Đang tải hàng đợi…</span>
                        : fetchError ? <span role="alert">{fetchError}</span>
                        : query ? "Không tìm thấy lượt phù hợp." : "Chưa có bệnh nhân trong làn này."}
                    </td>
                  </tr>
                ) : visibleRows.map(({ entry, lane }) => {
                  const canCall = entry.queueStatus === "CHECKED_IN" || entry.queueStatus === "QUEUED";
                  const isCalled = entry.queueStatus === "CALLED";
                  const canRecall = entry.callAttempts < 3;
                  return (
                    <tr key={entry.entryId} className="hover:bg-[#DDF3FC]/35">
                      <td className={`whitespace-nowrap px-4 py-3 font-mono font-bold text-[#00577E] ${lane === "PRIORITY" ? "border-l-2 border-[#DC2626]" : "border-l-2 border-transparent"}`}>
                        {entry.queueNumber}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2.5">
                          <DefaultAvatar size={28} />
                          <span className="font-semibold">{nameOf(entry)}</span>
                        </div>
                      </td>
                      <td className="px-3 py-3 font-mono text-[#4D626E]">{patientDetails[entry.patientId]?.age ?? "—"}</td>
                      <td className="whitespace-nowrap px-3 py-3 font-mono text-[#4D626E]">{visitTime(entry.checkedInAt || entry.scheduledStartAt)}</td>
                      <td className="px-3 py-3">
                        <QueueStatusDot status={entry.queueStatus} />
                        {isCalled && <p className="mt-1 whitespace-nowrap text-[11px] text-[#4D626E]">Đã gọi {entry.callAttempts}/3 lần</p>}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          onClick={() => void handleCallEntry(entry)}
                          disabled={isCallingNext || !!callingEntryId || (canCall && dashboardData?.receptionActive === false)}
                          className={`${actionButtonStyles.compact} min-w-24 whitespace-nowrap`}
                        >
                          {callingEntryId === entry.entryId ? "Đang xử lý…" : actionLabel(entry.queueStatus)}
                        </button>
                        {isCalled && (
                          <button
                            type="button"
                            onClick={() => void handleMissedAction(entry, canRecall ? "recall" : "miss")}
                            disabled={isCallingNext || !!callingEntryId}
                            className={`${canRecall ? actionButtonStyles.quiet : actionButtonStyles.dangerCompact} mt-1 whitespace-nowrap`}
                          >
                            {canRecall ? "Gọi lại" : "Đánh dấu lỡ lượt"}
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <footer className="flex shrink-0 flex-wrap items-center justify-end gap-x-3 gap-y-2 rounded-b-xl border-t border-[#D5E0E6] bg-[#F5F8FA] px-4 py-3 sm:px-5">
            {recommended && (
              <p className="mr-auto text-xs text-[#4D626E]"><span className="font-semibold">Tiếp theo</span> · {recommended.queueNumber} · {nameOf(recommended)}</p>
            )}
            <button
              type="button"
              onClick={handleCallNext}
              disabled={isCallingNext || !!callingEntryId || isLoading || !hasCallableEntry}
              className={actionButtonStyles.primary}
            >
              <svg aria-hidden="true" className="size-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5.882V19.24a1.76 1.76 0 01-3.417.592l-2.147-6.15M18 13a3 3 0 100-6M5.436 13.683A4.001 4.001 0 017 6h1.832c4.1 0 7.625-1.234 9.168-3v14c-1.543-1.766-5.067-3-9.168-3H7a3.988 3.988 0 01-1.564-.317z" />
              </svg>
              {isCallingNext ? "Đang gọi…" : "Gọi bệnh nhân tiếp theo"}
            </button>
          </footer>
        </section>

        <section aria-labelledby="completed-heading" className="flex min-w-0 flex-col rounded-xl border border-[#D5E0E6] bg-white shadow-[0_2px_8px_rgba(23,36,45,0.03)] lg:h-[480px]">
          <header className="shrink-0 border-b border-[#D5E0E6] px-5 py-3.5">
            <h2 id="completed-heading" className="text-sm font-bold">Vừa hoàn tất</h2>
            <p className="mt-0.5 text-[11px] text-[#667985]">Ca khám hoàn thành trong ngày hôm nay</p>
          </header>
          <div className="custom-scrollbar min-h-0 flex-1 overflow-y-auto p-4">
            {completedLoadError ? (
              <p role="alert" className="py-12 text-center text-xs text-[#667985]">Không thể tải danh sách ca hoàn tất.</p>
            ) : recentCompleted === null ? (
              <p role="status" className="py-12 text-center text-xs text-[#667985]">Đang tải ca hoàn tất…</p>
            ) : recentCompleted.length === 0 ? (
              <div className="py-12 text-center">
                <div className="mx-auto mb-2.5 flex size-10 items-center justify-center rounded-xl bg-[#EDF2F5]">
                  <svg aria-hidden="true" className="size-5 text-[#667985]" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.6} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <p className="text-xs text-[#667985]">Chưa có ca khám nào hoàn tất hôm nay</p>
              </div>
            ) : (
              <ul className="space-y-2.5">
                {recentCompleted.map((visit) => (
                  <li key={visit.id} className="flex items-start justify-between gap-2 rounded-xl border border-[#D5E0E6] bg-[#F5F8FA] p-3.5">
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold">{visit.patientName || patientDetails[visit.patientId]?.name || "Bệnh nhân"}</p>
                      <p className="mt-0.5 truncate text-[11px] text-[#4D626E]">{visit.diagnosis || "Chẩn đoán chưa cập nhật"}</p>
                    </div>
                    <span className="shrink-0 rounded-full bg-[#DDF4E7] px-2.5 py-0.5 text-[10px] font-bold text-[#1B7F4B]">Hoàn tất</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </div>

      {!isLoading && !fetchError && missedEntries.length > 0 && (
        <details className="rounded-xl border border-[#D5E0E6] bg-white px-5 py-3 text-xs">
          <summary className="w-fit cursor-pointer font-semibold focus-visible:outline-2 focus-visible:outline-[#0369A1]">
            Lỡ lượt ({missedEntries.length})
          </summary>
          <p className="py-2 text-[#6B7280]">Lượt đọc kết quả xếp về cuối.</p>
          <ul className="divide-y divide-[#E5E7EB]">
            {missedEntries.map((entry) => (
              <li key={entry.entryId} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                  <span className="font-mono font-semibold">#{entry.queueNumber}</span>
                  <span className="font-medium">{nameOf(entry)}</span>
                  <span className="text-[#6B7280]">{RECEPTION_STATUS_LABELS[entry.queueStatus]} · Đã gọi {entry.callAttempts}/3 lần</span>
                </p>
                <div className="flex flex-wrap gap-2">
                  {dashboardData?.missedPolicy === "REQUIRE_MANUAL" &&
                  entry.consultationPhase !== "RESULT_REVIEW" ? (
                    <>
                      <button
                        disabled={!!callingEntryId}
                        onClick={() => void handleMissedAction(entry, "requeue", "FRONT")}
                        className={actionButtonStyles.quiet}
                      >
                        Xếp đầu
                      </button>
                      <button
                        disabled={!!callingEntryId}
                        onClick={() => void handleMissedAction(entry, "requeue", "BACK")}
                        className={actionButtonStyles.quiet}
                      >
                        Xếp cuối
                      </button>
                    </>
                  ) : (
                    <button
                      disabled={!!callingEntryId}
                      onClick={() => void handleMissedAction(entry, "requeue")}
                      className={actionButtonStyles.quiet}
                    >
                      {entry.consultationPhase === "RESULT_REVIEW" ||
                      dashboardData?.missedPolicy === "REQUEUE_BACK"
                        ? "Xếp cuối"
                        : "Xếp đầu"}
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
