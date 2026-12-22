"use client";

import { useEffect, useState } from "react";
import { followUpApi, FollowUpAppointment } from "@/lib/follow-up-api";
import NamedMedicineReview from "@/components/NamedMedicineReview";
import VoicePrescriptionPanel, { VoiceDraftHandle } from "@/components/VoicePrescriptionPanel";
import VoicePrescriptionPreview from "@/components/VoicePrescriptionPreview";
import { getErrorMessage } from "@/lib/error-utils";
import {
  prescriptionApi,
  PrescriptionItemRequest,
  PrescriptionResponse,
} from "@/lib/prescription-api";

interface PrescriptionRightPanelProps {
  consultationId: string;
  patientId: string;
  followUpRefreshKey: string;
  onOpenFollowUp: () => void;
  userId?: string;
  voiceDraftRef: React.RefObject<VoiceDraftHandle | null>;
  prescriptionId: string | null;
  prescriptionStatus: "DRAFT" | "CONFIRMED" | "DISPENSED" | "CANCELLED" | "CANCELLED_BY_AMENDMENT" | null;
  prescriptionItems: PrescriptionItemRequest[];
  setPrescriptionItems: React.Dispatch<React.SetStateAction<PrescriptionItemRequest[]>>;
  editPrescriptionItems: (items: PrescriptionItemRequest[]) => void;
  prescriptionNotes: string;
  setPrescriptionNotes: (val: string) => void;
  externalPurchase: boolean;
  setExternalPurchase: (val: boolean) => void;
  showPrescriptionNotes: boolean;
  setShowPrescriptionNotes: (val: boolean) => void;
  followUpDate: string;
  setFollowUpDate: (val: string) => void;
  followUpDepartment: string;
  setFollowUpDepartment: (val: string) => void;
  followUpTimeSlot: string;
  setFollowUpTimeSlot: (val: string) => void;
  followUpDelivery: PrescriptionResponse | null;
  setFollowUpDelivery: (val: PrescriptionResponse | null) => void;
  isConsultationLocked: boolean;
  isPrescriptionLocked: boolean;
  isSaving: boolean;
  setIsSaving: (val: boolean) => void;
  saveDraft: () => Promise<boolean>;
  openAddMedicineDrawer: () => void;
  openEditMedicineDrawer: (item: PrescriptionItemRequest) => void;
  removeMedicine: (index: number, name: string) => void;
  clearAllMedicines: () => void;
  cancelDraft: () => void;
  showToast: (message: string, type?: "success" | "danger" | "warning") => void;
}

export default function PrescriptionRightPanel({
  consultationId,
  patientId,
  followUpRefreshKey,
  onOpenFollowUp,
  userId,
  voiceDraftRef,
  prescriptionId,
  prescriptionStatus,
  prescriptionItems,
  setPrescriptionItems,
  editPrescriptionItems,
  prescriptionNotes,
  setPrescriptionNotes,
  externalPurchase,
  setExternalPurchase,
  showPrescriptionNotes,
  setShowPrescriptionNotes,
  followUpDelivery,
  setFollowUpDelivery,
  isConsultationLocked,
  isPrescriptionLocked,
  isSaving,
  setIsSaving,
  saveDraft,
  openAddMedicineDrawer,
  openEditMedicineDrawer,
  removeMedicine,
  clearAllMedicines,
  cancelDraft,
  showToast,
}: PrescriptionRightPanelProps) {
  const [bookingState, setBookingState] = useState<{ key: string; data: FollowUpAppointment[] | null; error: boolean } | null>(null);
  const bookingKey = `${consultationId}:${patientId}:${followUpRefreshKey}`;
  const bookings = bookingState?.key === bookingKey ? bookingState.data : null;
  const bookingError = bookingState?.key === bookingKey && bookingState.error;
  useEffect(() => {
    const controller = new AbortController();
    followUpApi.list(consultationId, controller.signal).then((result) => {
      if (!Array.isArray(result.data) || result.data.some((item) => item.patientId !== patientId || item.sourceConsultationId !== consultationId)) throw new Error("Lịch tái khám không khớp ca khám.");
      if (!controller.signal.aborted) setBookingState({ key: bookingKey, data: result.data, error: false });
    }).catch(() => { if (!controller.signal.aborted) setBookingState({ key: bookingKey, data: null, error: true }); });
    return () => controller.abort();
  }, [consultationId, patientId, bookingKey]);
  return (
    <div className="min-w-0 space-y-4">
      <VoicePrescriptionPanel
        key={`${userId}:${consultationId}`}
        ref={voiceDraftRef}
        consultationId={consultationId}
        actorId={userId || ""}
        prescriptionId={prescriptionId}
        disabled={isConsultationLocked || isSaving}
        hasPrescription={!!prescriptionId}
        canEdit={prescriptionStatus === "DRAFT"}
        onSaveDraft={saveDraft}
      >
        <div className="rounded-xl border border-[#D5E0E6] bg-white p-4 sm:p-5">
          <div>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-[#EDF2F5] pb-3">
              <div>
                <h2 className="text-xs font-bold text-[#17242D] uppercase tracking-wide">
                  Đơn thuốc
                </h2>
                <p className="text-[11px] text-[#667985]">
                  Tổng số thuốc: <strong className="font-mono text-[#00577E]">{prescriptionItems.length}</strong>
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {prescriptionItems.length > 0 && !isPrescriptionLocked && (
                  <button
                    type="button"
                    onClick={clearAllMedicines}
                    disabled={isSaving}
                    className="text-[11px] font-semibold text-[#667985] hover:text-[#BA1A1A] transition-colors hover:underline flex items-center gap-1 cursor-pointer"
                  >
                    <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={1.6}
                        d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                      />
                    </svg>
                    <span>Xóa toàn bộ đơn</span>
                  </button>
                )}
                {!isPrescriptionLocked && prescriptionId && prescriptionStatus === "DRAFT" && (
                  <button type="button" onClick={cancelDraft} disabled={isSaving} className="rounded-lg border border-[#BA1A1A] px-3 py-1.5 text-xs font-bold text-[#BA1A1A] disabled:opacity-50">
                    Hủy toa nháp
                  </button>
                )}
                {!isPrescriptionLocked && (
                  <button
                    type="button"
                    onClick={openAddMedicineDrawer}
                    disabled={isSaving}
                    className="bg-[#0277A8] hover:bg-[#00577E] text-white font-bold px-3.5 py-1.5 text-xs transition-all flex items-center gap-1.5 rounded-lg shadow-xs cursor-pointer"
                  >
                    + THÊM THUỐC
                  </button>
                )}
              </div>
            </div>

            <VoicePrescriptionPreview
              result={null}
              saved
              items={prescriptionItems}
              disabled={isSaving || isPrescriptionLocked}
              canEdit={!isPrescriptionLocked}
              onChange={(index, item) =>
                editPrescriptionItems(prescriptionItems.map((row, i) => (i === index ? item : row)))
              }
              onRemove={(index) => removeMedicine(index, prescriptionItems[index].medicineName)}
              onEditCatalog={openEditMedicineDrawer}
            />
            {!isPrescriptionLocked && (
              <NamedMedicineReview
                items={prescriptionItems}
                disabled={isSaving}
                onChange={setPrescriptionItems}
              />
            )}
            {prescriptionItems.length > 0 && !isPrescriptionLocked && (
              <fieldset className="mt-4 space-y-2 text-xs text-[#17242D]" disabled={isSaving}>
                <legend className="mb-2 font-bold">Nơi nhận thuốc</legend>
                <label className="flex items-center gap-2"><input type="radio" name="dispensing" checked={!externalPurchase} onChange={() => setExternalPurchase(false)} /> Quầy thuốc bệnh viện</label>
                <label className="flex items-center gap-2"><input type="radio" name="dispensing" checked={externalPurchase} onChange={() => setExternalPurchase(true)} /> Mua thuốc bên ngoài</label>
              </fieldset>
            )}
            {isPrescriptionLocked && followUpDelivery && (
              <p className="mt-4 text-xs text-[#4D626E]">{followUpDelivery.externalPurchase ? "Mua thuốc bên ngoài" : "Nhận tại quầy thuốc bệnh viện"}</p>
            )}
          </div>

          <div className="pt-4 border-t border-[#EDF2F5] mt-4">
            {!showPrescriptionNotes ? (
              <button
                type="button"
                onClick={() => setShowPrescriptionNotes(true)}
                className="text-xs font-bold text-[#0277A8] hover:underline flex items-center gap-1 cursor-pointer"
              >
                + Thêm ghi chú đơn thuốc chung
              </button>
            ) : (
              <div>
                <div className="flex justify-between items-center mb-1.5">
                  <label className="block text-xs font-semibold text-[#4D626E]">
                    Ghi chú đơn thuốc chung
                  </label>
                  {!isPrescriptionLocked && (
                    <button
                      type="button"
                      onClick={() => {
                        setShowPrescriptionNotes(false);
                      }}
                      className="text-[11px] font-medium text-[#667985] hover:text-[#BA1A1A] cursor-pointer"
                    >
                      Thu gọn
                    </button>
                  )}
                </div>
                <textarea
                  disabled={isPrescriptionLocked || isSaving}
                  value={prescriptionNotes}
                  onChange={(e) => setPrescriptionNotes(e.target.value)}
                  rows={2}
                  placeholder="Ghi chú về chế độ ăn kiêng, dị ứng hoặc lời dặn của bác sĩ..."
                  className="w-full border border-[#D5E0E6] bg-white px-3 py-2 text-xs text-[#17242D] focus:border-[#0277A8] focus:ring-2 focus:ring-[#DDF3FC] focus:outline-none rounded-xl"
                />
              </div>
            )}
          </div>
        </div>
      </VoicePrescriptionPanel>

      <div className="border border-[#D5E0E6] bg-white p-5 shadow-[0_2px_8px_rgba(23,36,45,0.04)] space-y-3 rounded-xl">
        <h2 className="text-xs font-bold text-[#17242D] border-b border-[#EDF2F5] pb-2.5 uppercase tracking-wide">
          Lịch Hẹn Tái Khám
        </h2>
        {bookingError ? <p role="alert" className="text-xs text-red-700">Không tải được lịch tái khám. Mở Bệnh sử EMR để kiểm tra lại.</p> : bookings === null ? <p className="text-xs">Đang tải lịch tái khám…</p> : bookings.length === 0 ? <p className="text-xs">Chưa có lịch tái khám từ ca này.</p> : bookings.map((item) => <p key={item.id} className="text-xs">{item.appointmentDate} · {item.timeSlot} · {item.roomDisplayName || item.department} · {item.status === "CONFIRMED" ? "Đã xác nhận" : item.status}</p>)}
        <button type="button" onClick={onOpenFollowUp} className="text-xs font-semibold text-[#0277A8] underline">Xem và hẹn tái khám</button>
        {followUpDelivery?.followUpDate &&
          (followUpDelivery.status === "CONFIRMED" || followUpDelivery.status === "DISPENSED") && (
            <div className="rounded-xl border border-[#D5E0E6] bg-[#F5F8FA] p-3 text-xs space-y-2">
              <p className="font-medium text-[#17242D]">
                {followUpDelivery.followUpStatus === "SCHEDULED"
                  ? "Lịch tái khám đã được xác nhận."
                  : "Toa đã ký. Lịch tái khám chưa được xác nhận; không cần ký lại toa."}
              </p>
              {followUpDelivery.followUpStatus !== "SCHEDULED" &&
                followUpDelivery.followUpStatus !== "NEEDS_SELECTION" && (
                  <button
                    disabled={isSaving}
                    className="rounded-lg border border-[#D5E0E6] bg-white px-3 py-1.5 font-semibold text-[#0277A8] hover:bg-[#DDF3FC]/60"
                    onClick={async () => {
                      if (!prescriptionId) return;
                      setIsSaving(true);
                      try {
                        setFollowUpDelivery(
                          (await prescriptionApi.retryFollowUp(prescriptionId)).data
                        );
                      } catch (failure) {
                        showToast(
                          getErrorMessage(failure, "Chưa xác nhận được lịch tái khám."),
                          "warning"
                        );
                      } finally {
                        setIsSaving(false);
                      }
                    }}
                  >
                    Thử lại tạo lịch đã chọn
                  </button>
                )}
              {(followUpDelivery.followUpStatus === "FAILED" ||
                followUpDelivery.followUpStatus === "NEEDS_SELECTION") && (
                <p className="text-[#4D626E]">
                  Nếu ca đã đầy/ngày đã qua, mở Tổng quan &amp; Tiền sử, đối chiếu lịch đã tạo rồi chọn lịch phù hợp trong Hẹn tái khám từ ca khám.
                </p>
              )}
            </div>
          )}
      </div>
    </div>
  );
}
