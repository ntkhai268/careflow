"use client";

import { useCallback, useEffect, useState } from "react";
import { queueApi, QueueEntry } from "@/lib/queue-api";
import { prescriptionApi, PrescriptionResponse } from "@/lib/prescription-api";
import { actionButtonStyles } from "@/components/ui/action-button-styles";
import { getErrorMessage } from "@/lib/error-utils";
import { pharmacyStatusLabel, QueueStatusDot } from "@/components/queue/QueueBadges";
import { QueueCallButton, QueueNumber, QueuePanel, QueueTable, QueueTableMessage, queueColumnClass, queueRowClass } from "@/components/queue/QueueList";
import PharmacyVerificationPanel from "@/components/queue/PharmacyVerificationPanel";
import { notifyAi, useVisibilityPolling } from "@/components/queue/useQueueOperations";

const PHARMACY_SERVICE_POINT = "PHARMACY-MAIN-01";

export default function StaffPharmacyPage() {
  const [entries, setEntries] = useState<QueueEntry[] | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isCallingNext, setIsCallingNext] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [activeEntry, setActiveEntry] = useState<QueueEntry | null>(null);
  const [activePrescription, setActivePrescription] = useState<PrescriptionResponse | null>(null);
  const [isLoadingPrescription, setIsLoadingPrescription] = useState(false);
  const [prescriptionError, setPrescriptionError] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [isDispensing, setIsDispensing] = useState(false);
  const [toast, setToast] = useState<{
    message: string;
    type: "success" | "danger" | "warning";
  } | null>(null);

  const showToast = useCallback(
    (message: string, type: "success" | "danger" | "warning" = "success") => {
      setToast({ message, type });
      window.setTimeout(() => setToast(null), 3000);
    },
    []
  );

  const replaceEntry = useCallback((updated: QueueEntry) => {
    setEntries(
      (current) =>
        current?.map((entry) => (entry.entryId === updated.entryId ? updated : entry)) ?? null
    );
    setActiveEntry((current) => (current?.entryId === updated.entryId ? updated : current));
  }, []);

  const fetchPharmacyQueue = useCallback(async (showLoading = true) => {
    if (showLoading) setIsLoading(true);
    setError(null);
    try {
      const response = await queueApi.getServicePointActive(PHARMACY_SERVICE_POINT);
      const nextEntries = response.data?.entries ?? [];
      setEntries(nextEntries);
      setActiveEntry((current) => {
        if (current) {
          return nextEntries.find((entry) => entry.entryId === current.entryId) ?? current;
        }
        return (
          nextEntries.find(
            (entry) => entry.queueStatus === "IN_PROGRESS" || entry.queueStatus === "CALLED"
          ) ?? null
        );
      });
    } catch (err: unknown) {
      setError(getErrorMessage(err, "Không thể tải danh sách hàng đợi phát thuốc."));
      setEntries([]);
    } finally {
      if (showLoading) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => void fetchPharmacyQueue(), 0);
    return () => {
      window.clearTimeout(timer);
    };
  }, [fetchPharmacyQueue]);

  useVisibilityPolling(
    true,
    useCallback(() => void fetchPharmacyQueue(false), [fetchPharmacyQueue]),
    10_000
  );

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      if (!activeEntry?.prescriptionId) {
        setActivePrescription(null);
        setPrescriptionError(activeEntry ? "Lượt này chưa liên kết với toa thuốc." : null);
        setIsLoadingPrescription(false);
        return;
      }

      setActivePrescription(null);
      setPrescriptionError(null);
      setIsLoadingPrescription(true);

      void prescriptionApi
        .getPrescription(activeEntry.prescriptionId)
        .then((response) => {
          if (cancelled) return;
          if (!response.data) {
            setPrescriptionError("Không tìm thấy chi tiết toa thuốc.");
            return;
          }
          if (response.data.patientId !== activeEntry.patientId) {
            setPrescriptionError("Mã bệnh nhân trong queue không khớp với mã bệnh nhân trên toa.");
            return;
          }
          setActivePrescription(response.data);
        })
        .catch((err: unknown) => {
          if (!cancelled) {
            setPrescriptionError(getErrorMessage(err, "Không thể tải chi tiết toa thuốc."));
          }
        })
        .finally(() => {
          if (!cancelled) setIsLoadingPrescription(false);
        });
    }, 0);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [activeEntry]);

  const handleCallNext = async () => {
    if (isCallingNext) return;
    setIsCallingNext(true);
    try {
      const response = await queueApi.callNextAtServicePoint(PHARMACY_SERVICE_POINT);
      if (!response.data?.queueNumber) {
        notifyAi("Hiện tại chưa có bệnh nhân nào đâu ạ!");
        showToast("Hiện chưa có bệnh nhân nào trong hàng đợi.", "warning");
        return;
      }
      replaceEntry(response.data);
      notifyAi(`Mời số thứ tự ${response.data.queueNumber} tới quầy phát thuốc ạ!`);
      showToast(`Mời số thứ tự ${response.data.queueNumber} tới quầy phát thuốc!`);
      await fetchPharmacyQueue();
    } catch (err: unknown) {
      const message = getErrorMessage(err, "Không thể gọi lượt phát thuốc tiếp theo.");
      notifyAi(message);
      showToast(message, "danger");
    } finally {
      setIsCallingNext(false);
    }
  };

  const handleStartVerification = async () => {
    if (!activeEntry || activeEntry.queueStatus !== "CALLED") return;
    setIsStarting(true);
    try {
      const response = await queueApi.startEntry(activeEntry.entryId);
      replaceEntry(response.data);
      showToast("Đã bắt đầu đối chiếu bệnh nhân và toa thuốc.");
    } catch (err: unknown) {
      showToast(getErrorMessage(err, "Không thể bắt đầu lượt phát thuốc."), "danger");
    } finally {
      setIsStarting(false);
    }
  };

  const handleDispenseMedicine = async () => {
    if (!activeEntry || !activePrescription) return;
    if (activeEntry.queueStatus !== "IN_PROGRESS") {
      showToast("Cần bắt đầu đối chiếu trước khi xác nhận phát thuốc.", "warning");
      return;
    }
    if (activePrescription.status !== "CONFIRMED") {
      showToast("Chỉ được phát toa đang ở trạng thái CONFIRMED.", "warning");
      return;
    }
    if (activePrescription.patientId !== activeEntry.patientId) {
      showToast("Mã bệnh nhân trên queue và toa không khớp.", "danger");
      return;
    }

    setIsDispensing(true);
    try {
      await prescriptionApi.dispensePrescription(activePrescription.id);
      notifyAi(`Đã hoàn tất cấp phát thuốc cho số thứ tự ${activeEntry.queueNumber} rồi ạ!`);
      showToast(`Đã hoàn tất phát thuốc cho số thứ tự ${activeEntry.queueNumber}!`);
      setActiveEntry(null);
      setActivePrescription(null);
      await fetchPharmacyQueue();
    } catch (err: unknown) {
      const message = getErrorMessage(err, "Đã xảy ra lỗi khi xác nhận phát thuốc.");
      notifyAi(message);
      showToast(message, "danger");
    } finally {
      setIsDispensing(false);
    }
  };

  const activePatientMatches = Boolean(
    activeEntry && activePrescription && activeEntry.patientId === activePrescription.patientId
  );
  const canDispense = Boolean(
    activeEntry?.queueStatus === "IN_PROGRESS" &&
      activePrescription?.status === "CONFIRMED" &&
      activePatientMatches &&
      !isLoadingPrescription &&
      !prescriptionError
  );
  const hasServingEntry =
    activeEntry?.queueStatus === "CALLED" || activeEntry?.queueStatus === "IN_PROGRESS";

  return (
    <div className="space-y-6 pb-12">
      {toast && (
        <div
          className={`fixed top-5 right-5 z-50 max-w-md rounded-xl border p-4 text-white shadow-lg ${
            toast.type === "success"
              ? "border-[#0277A8] bg-[#0B2534]"
              : toast.type === "warning"
                ? "border-[#A86100] bg-[#A86100]"
                : "border-[#BA1A1A] bg-[#BA1A1A]"
          }`}
        >
          <div className="flex items-center justify-between gap-4">
            <span className="text-xs font-semibold">{toast.message}</span>
            <button
              onClick={() => setToast(null)}
              className="text-xs font-bold text-white/70 hover:text-white"
              aria-label="Đóng thông báo"
            >
              X
            </button>
          </div>
        </div>
      )}

      <div className="flex flex-col justify-between gap-4 rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs md:flex-row md:items-center">
        <div>
          <h1 className="text-2xl font-extrabold text-[#17242D]">Hàng đợi phát thuốc</h1>
          <p className="mt-0.5 text-xs text-[#667985]">
            Quầy {PHARMACY_SERVICE_POINT}
          </p>
        </div>
        <QueueCallButton onClick={handleCallNext} pending={isCallingNext} disabled={isLoading || Boolean(hasServingEntry)} />
      </div>

      <div className="grid grid-cols-1 items-start gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <QueuePanel title="Chờ nhận thuốc" titleId="pharmacy-queue-heading" count={entries?.length}>
          <QueueTable columns={[
            { label: "Số thứ tự" },
            { label: "Bệnh nhân" },
            { label: "Trạng thái" },
            { label: "Thao tác", className: "text-right" },
          ]}>
            {isLoading ? (
              <QueueTableMessage columns={4} tone="loading">Đang tải hàng đợi…</QueueTableMessage>
            ) : error ? (
              <QueueTableMessage columns={4} tone="error">{error}</QueueTableMessage>
            ) : (entries ?? []).length === 0 ? (
              <QueueTableMessage columns={4}>Chưa có lượt chờ nhận thuốc.</QueueTableMessage>
            ) : (entries ?? []).map((entry) => {
              const selected = activeEntry?.entryId === entry.entryId;
              return (
                <tr key={entry.entryId} className={`${queueRowClass} ${selected ? "bg-primary-50" : ""}`}>
                  <td className={queueColumnClass}><QueueNumber>{entry.queueNumber}</QueueNumber></td>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-foreground">
                      {entry.patientName || `Hồ sơ BN: ${entry.patientId.slice(0, 8).toUpperCase()}`}
                    </p>
                    <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 font-mono text-[11px] text-[#4D626E]">
                      <span title={entry.patientId}>Mã BN: {entry.patientId.slice(0, 8).toUpperCase()}</span>
                      <span title={entry.prescriptionId ?? undefined}>
                        Mã toa: {entry.prescriptionId ? entry.prescriptionId.slice(0, 8).toUpperCase() : "Chưa liên kết"}
                      </span>
                    </div>
                  </td>
                  <td className={queueColumnClass}>
                    <QueueStatusDot status={entry.queueStatus} label={pharmacyStatusLabel(entry.queueStatus)} />
                  </td>
                  <td className={`${queueColumnClass} text-right`}>
                    <button
                      type="button"
                      onClick={() => setActiveEntry(entry)}
                      aria-pressed={selected}
                      className={actionButtonStyles.secondary}
                    >
                      {selected ? "Đang chọn" : "Đối chiếu toa"}
                    </button>
                  </td>
                </tr>
              );
            })}
          </QueueTable>
        </QueuePanel>

        <PharmacyVerificationPanel
          activeEntry={activeEntry}
          activePrescription={activePrescription}
          isLoadingPrescription={isLoadingPrescription}
          prescriptionError={prescriptionError}
          isStarting={isStarting}
          isDispensing={isDispensing}
          activePatientMatches={activePatientMatches}
          canDispense={canDispense}
          onStartVerification={handleStartVerification}
          onDispenseMedicine={handleDispenseMedicine}
        />
      </div>
    </div>
  );
}
