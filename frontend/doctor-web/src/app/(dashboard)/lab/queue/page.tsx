"use client";

import { useCallback, useEffect, useState } from "react";
import { queueApi, QueueEntry } from "@/lib/queue-api";
import { directoryApi } from "@/lib/directory-api";
import { labApi, LabOrderResponse } from "@/lib/lab-api";
import { labStatusLabel, QueueStatusDot } from "@/components/queue/QueueBadges";
import { QueueCallButton, QueueNumber, QueuePanel, QueueTable, QueueTableMessage, queueColumnClass, queueRowClass } from "@/components/queue/QueueList";
import { actionButtonStyles } from "@/components/ui/action-button-styles";
import ConfirmModal from "@/components/ConfirmModal";
import { getErrorMessage } from "@/lib/error-utils";
import LabResultFormPanel from "@/components/queue/LabResultFormPanel";
import { notifyAi } from "@/components/queue/useQueueOperations";

export default function LabQueuePage() {
  const [selectedServicePoint, setSelectedServicePoint] = useState("");
  const [entries, setEntries] = useState<QueueEntry[] | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isCallingNext, setIsCallingNext] = useState(false);

  // Active executing item
  const [activeEntry, setActiveEntry] = useState<QueueEntry | null>(null);
  const [activeLabOrder, setActiveLabOrder] = useState<LabOrderResponse | null>(null);

  const [toast, setToast] = useState<{
    message: string;
    type: "success" | "danger" | "warning";
  } | null>(null);

  const [modalConfig, setModalConfig] = useState<{
    isOpen: boolean;
    title: string;
    message: string;
    onConfirm: () => void;
  }>({
    isOpen: false,
    title: "",
    message: "",
    onConfirm: () => {},
  });

  const showToast = (message: string, type: "success" | "danger" | "warning" = "success") => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3000);
  };

  const fetchQueue = useCallback(async () => {
    if (!selectedServicePoint) {
      setEntries([]);
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setError(null);
    try {
      const res = await queueApi.getServicePointActive(selectedServicePoint);
      setEntries(res.data?.entries ?? []);
    } catch {
      setError("Không thể tải danh sách hàng đợi Cận lâm sàng. Vui lòng thử lại.");
      setEntries([]);
    } finally {
      setIsLoading(false);
    }
  }, [selectedServicePoint]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchQueue();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [fetchQueue]);

  const handleCallNext = async () => {
    setIsCallingNext(true);
    try {
      const res = await queueApi.callNextAtServicePoint(selectedServicePoint);
      if (res.data && res.data.queueNumber) {
        notifyAi(`Mời số thứ tự ${res.data.queueNumber} vào phòng thực hiện Cận lâm sàng ạ!`);
        showToast(`Đã gọi số thứ tự ${res.data.queueNumber}!`);
        await fetchQueue();
      } else {
        notifyAi("Hiện tại chưa có bệnh nhân nào đâu ạ!");
        showToast("Hiện chưa có bệnh nhân nào trong hàng đợi.", "warning");
      }
    } catch {
      notifyAi("Hiện tại chưa có bệnh nhân nào đâu ạ!");
      showToast("Hiện chưa có bệnh nhân nào trong hàng đợi.", "warning");
    } finally {
      setIsCallingNext(false);
    }
  };

  const handleCallEntry = async (entryId: string, num: string) => {
    try {
      await queueApi.callEntry(entryId);
      notifyAi(`Mời số thứ tự ${num} vào phòng thực hiện ạ!`);
      showToast(`Đã gọi số ${num}`);
      await fetchQueue();
    } catch (err: unknown) {
      const message = getErrorMessage(err, "Lỗi khi gọi lượt ạ!");
      notifyAi(message);
      showToast(message, "danger");
    }
  };

  const handleStartEntry = async (entry: QueueEntry) => {
    try {
      if (!entry.labOrderId) {
        throw new Error("Lượt xét nghiệm chưa liên kết với chỉ định xét nghiệm.");
      }
      const order = await labApi.getById(entry.labOrderId);
      await queueApi.startEntry(entry.entryId);
      const started = await labApi.startOrder(entry.labOrderId);
      setActiveEntry(entry);
      setActiveLabOrder(started.data ?? order.data);
      notifyAi(`Đã bắt đầu thực hiện ca Cận lâm sàng cho số thứ tự ${entry.queueNumber}!`);
      showToast(`Đã bắt đầu thực hiện cho lượt ${entry.queueNumber}`);
      await fetchQueue();
    } catch (err: unknown) {
      const message = getErrorMessage(err, "Lỗi khi bắt đầu thực hiện ca Cận lâm sàng!");
      notifyAi(message);
      showToast(message, "danger");
    }
  };

  const handleMissEntry = async (entryId: string, num: string) => {
    try {
      await queueApi.missEntry(entryId);
      notifyAi(`Đã đánh dấu VẮNG MẶT cho bệnh nhân số thứ tự ${num}!`);
      showToast(`Đã đánh dấu vắng mặt cho số ${num}`, "warning");
      if (activeEntry?.entryId === entryId) {
        setActiveEntry(null);
        setActiveLabOrder(null);
      }
      await fetchQueue();
    } catch (err: unknown) {
      const message = getErrorMessage(err, "Lỗi khi đánh dấu vắng mặt ạ!");
      notifyAi(message);
      showToast(message, "danger");
    }
  };

  const handleRecallEntry = async (entryId: string, num: string) => {
    try {
      await queueApi.recallEntry(entryId);
      notifyAi(`Đã gọi lại số thứ tự ${num}!`);
      showToast(`Đã gọi lại số ${num}`);
      await fetchQueue();
    } catch (err: unknown) {
      const message = getErrorMessage(err, "Lỗi khi gọi lại ạ!");
      notifyAi(message);
      showToast(message, "danger");
    }
  };

  const [servicePoints, setServicePoints] = useState<{ id: string; name: string }[]>([]);
  useEffect(() => {
    let active = true;
    directoryApi
      .getRooms(undefined, "LAB")
      .then((rooms) => {
        if (!active) return;
        const labRooms = rooms.filter(
          (room) =>
            room.isActive !== false &&
            (room.roomType === "LAB" || room.roomType === "IMAGING" || room.id.startsWith("LAB"))
        );
        const points = (labRooms.length > 0 ? labRooms : rooms.filter((r) => r.isActive)).map(
          (room) => ({
            id: room.id,
            name: `${room.id} · ${room.displayName}`,
          })
        );
        setServicePoints(points);
        setSelectedServicePoint((current) =>
          points.some((point) => point.id === current) ? current : points[0]?.id || ""
        );
      })
      .catch((err) => {
        if (active) setError(getErrorMessage(err, "Không tải được danh mục phòng LAB."));
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6 pb-12">
      {/* Toast Notification Container */}
      {toast && (
        <div
          className={`fixed top-5 right-5 z-50 max-w-md rounded-xl border p-4 text-white shadow-lg transition-all ${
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
            >
              X
            </button>
          </div>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-[#D5E0E6] bg-white p-5 shadow-xs md:flex-row md:items-center">
        <h1 className="text-2xl font-extrabold text-[#17242D]">
          Hàng đợi xét nghiệm
        </h1>

        <QueueCallButton onClick={handleCallNext} pending={isCallingNext} disabled={isLoading || (entries ?? []).length === 0} />
      </div>

      {/* Service Point Filter Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-[#D5E0E6] pb-3">
        {servicePoints.map((sp) => {
          const isActive = selectedServicePoint === sp.id;
          return (
            <button
              key={sp.id}
              onClick={() => {
                setSelectedServicePoint(sp.id);
                setActiveEntry(null);
                setActiveLabOrder(null);
              }}
              className={`cursor-pointer rounded-xl px-4 py-2 text-xs font-bold transition-all ${
                isActive
                  ? "bg-[#0277A8] text-white shadow-xs"
                  : "border border-[#D5E0E6] bg-white text-[#4D626E] hover:border-[#0277A8] hover:bg-[#DDF3FC] hover:text-[#00577E]"
              }`}
            >
              {sp.name}
            </button>
          );
        })}
      </div>

      {/* Queue Items Section */}
      <div className="grid grid-cols-1 items-start gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <QueuePanel title="Chờ thực hiện" titleId="lab-queue-heading" count={entries?.length}>
          <QueueTable columns={[
            { label: "Số thứ tự" },
            { label: "Giờ vào" },
            { label: "Trạng thái" },
            { label: "Thao tác", className: "text-right" },
          ]}>
            {isLoading ? (
              <QueueTableMessage columns={4} tone="loading">Đang tải hàng đợi…</QueueTableMessage>
            ) : error ? (
              <QueueTableMessage columns={4} tone="error">{error}</QueueTableMessage>
            ) : (entries ?? []).length === 0 ? (
              <QueueTableMessage columns={4}>Chưa có lượt tại điểm thực hiện này.</QueueTableMessage>
            ) : (entries ?? []).map((entry) => {
              const isCalled = entry.queueStatus === "CALLED";
              const isInProgress = entry.queueStatus === "IN_PROGRESS";
              const isMissed = entry.queueStatus === "MISSED";

              return (
                <tr key={entry.entryId} className={queueRowClass}>
                  <td className={queueColumnClass}><QueueNumber>{entry.queueNumber}</QueueNumber></td>
                  <td className={`${queueColumnClass} font-mono text-[#4D626E]`}>
                    {entry.scheduledStartAt ? new Date(entry.scheduledStartAt).toLocaleTimeString("vi-VN") : "—"}
                  </td>
                  <td className={queueColumnClass}>
                    <QueueStatusDot status={entry.queueStatus} label={labStatusLabel(entry.queueStatus)} />
                  </td>
                  <td className={queueColumnClass}>
                    <div className="flex flex-wrap justify-end gap-2">
                      {(entry.queueStatus === "CHECKED_IN" ||
                        entry.queueStatus === "WAITING" ||
                        entry.queueStatus === "QUEUED") && (
                        <button
                          type="button"
                          onClick={() => handleCallEntry(entry.entryId, entry.queueNumber)}
                          className={actionButtonStyles.primary}
                        >
                          Gọi số
                        </button>
                      )}

                      {isCalled && (
                        <>
                          <button
                            type="button"
                            onClick={() => handleStartEntry(entry)}
                            className={actionButtonStyles.primary}
                          >
                            Bắt đầu
                          </button>
                          <button
                            type="button"
                            onClick={() => handleMissEntry(entry.entryId, entry.queueNumber)}
                            className={actionButtonStyles.danger}
                          >
                            Vắng mặt
                          </button>
                        </>
                      )}

                      {isInProgress && (
                        <button
                          type="button"
                          onClick={async () => {
                            try {
                              if (!entry.labOrderId) {
                                throw new Error("Lượt xét nghiệm chưa liên kết với chỉ định xét nghiệm.");
                              }
                              const order = await labApi.getById(entry.labOrderId);
                              setActiveEntry(entry);
                              setActiveLabOrder(order.data);
                            } catch (err: unknown) {
                              showToast(getErrorMessage(err, "Không thể mở chỉ định xét nghiệm."), "danger");
                            }
                          }}
                          className={actionButtonStyles.primary}
                        >
                          Tiếp tục
                        </button>
                      )}

                      {isMissed && (
                        <button
                          type="button"
                          onClick={() => handleRecallEntry(entry.entryId, entry.queueNumber)}
                          className={actionButtonStyles.secondary}
                        >
                          Gọi lại
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              );
            })}
          </QueueTable>
        </QueuePanel>

        {/* Right Pane — Result Form Panel */}
        <LabResultFormPanel
          activeEntry={activeEntry}
          activeLabOrder={activeLabOrder}
          showToast={showToast}
          onCompleted={async (queueNumber) => {
            showToast(`Hoàn tất xét nghiệm cho lượt ${queueNumber}.`);
            setActiveEntry(null);
            setActiveLabOrder(null);
            await fetchQueue();
          }}
        />
      </div>

      <ConfirmModal
        isOpen={modalConfig.isOpen}
        title={modalConfig.title}
        message={modalConfig.message}
        onConfirm={modalConfig.onConfirm}
        onCancel={() => setModalConfig((prev) => ({ ...prev, isOpen: false }))}
      />
    </div>
  );
}
