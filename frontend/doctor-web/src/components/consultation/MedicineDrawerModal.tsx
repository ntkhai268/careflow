"use client";

import { useEffect, useRef, useState } from "react";
import PrescriptionDetailsEditor, { prescriptionDetailLabels } from "@/components/PrescriptionDetailsEditor";
import { MedicineCatalogItem } from "@/lib/prescription-api";

interface MedicineDrawerModalProps {
  isOpen: boolean;
  onClose: () => void;
  editingMedicineIndex: number | null;
  medicines: MedicineCatalogItem[];
  medSearchQuery: string;
  setMedSearchQuery: (val: string) => void;
  showMedDropdown: boolean;
  setShowMedDropdown: (val: boolean) => void;
  selectedMedicine: MedicineCatalogItem | null;
  setSelectedMedicine: (med: MedicineCatalogItem | null) => void;
  medDosage: string;
  setMedDosage: (val: string) => void;
  medFrequency: string;
  setMedFrequency: (val: string) => void;
  medTiming: string;
  setMedTiming: (val: string) => void;
  medDuration: string;
  setMedDuration: (val: string) => void;
  medQuantity: string;
  setMedQuantity: (val: string) => void;
  medDetails: Record<string, string>;
  setMedDetails: (val: Record<string, string>) => void;
  showMedNotesInput: boolean;
  setShowMedNotesInput: (val: boolean) => void;
  medNotes: string;
  setMedNotes: (val: string) => void;
  saveMedicineToPrescription: () => void;
}

export default function MedicineDrawerModal({
  isOpen,
  onClose,
  editingMedicineIndex,
  medicines,
  medSearchQuery,
  setMedSearchQuery,
  showMedDropdown,
  setShowMedDropdown,
  selectedMedicine,
  setSelectedMedicine,
  medDosage,
  setMedDosage,
  medFrequency,
  setMedFrequency,
  medTiming,
  setMedTiming,
  medDuration,
  setMedDuration,
  medQuantity,
  setMedQuantity,
  medDetails,
  setMedDetails,
  showMedNotesInput,
  setShowMedNotesInput,
  medNotes,
  setMedNotes,
  saveMedicineToPrescription,
}: MedicineDrawerModalProps) {
  const dropdownRef = useRef<HTMLDivElement>(null);
  const timingDropdownRef = useRef<HTMLDivElement>(null);
  const [showTimingOptions, setShowTimingOptions] = useState(false);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setShowMedDropdown(false);
      }
      if (timingDropdownRef.current && !timingDropdownRef.current.contains(event.target as Node)) {
        setShowTimingOptions(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [setShowMedDropdown]);

  if (!isOpen) return null;

  const filteredMedicines = medicines.filter(
    (m) =>
      m.name.toLowerCase().includes(medSearchQuery.toLowerCase()) ||
      m.code.toLowerCase().includes(medSearchQuery.toLowerCase())
  );
  const filledDetailCount = Object.keys(prescriptionDetailLabels).filter((key) => medDetails[key]?.trim()).length;
  const dosageCount = medDosage.match(/^\s*(\d+(?:[.,]\d+)?)/)?.[1] ?? "";
  const frequencyCount = medFrequency.match(/^\s*(\d+)/)?.[1] ?? "";
  const timingHours = medTiming.match(/(?:^|\s)(\d+(?:[.,]\d+)?)\s*giờ$/i)?.[1] ?? "";
  const timingChoice = /^trước(?: khi)? ăn/i.test(medTiming)
    ? "Trước ăn"
    : /^sau(?: khi)? ăn/i.test(medTiming)
      ? "Sau ăn"
      : /^khi cần/i.test(medTiming)
        ? "Khi cần"
        : "";
  const timingDisplay = timingChoice
    ? `${timingChoice}${timingHours && timingChoice !== "Khi cần" ? ` ${timingHours} giờ` : ""}`
    : medTiming.trim();
  const directions = [
    medDosage.trim(),
    medFrequency.trim(),
    timingDisplay,
    medDuration.trim() ? `trong ${medDuration.trim()} ngày` : "",
  ].filter(Boolean).join(", ");
  const previewQuantity = medQuantity.trim();
  const previewNotes = medNotes.trim();

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="medicine-drawer-title"
      className="fixed inset-0 z-50 flex justify-end bg-black/50 backdrop-blur-xs"
    >
      <div className="w-full max-w-lg min-h-0 bg-card-bg border-l border-card-border shadow-2xl h-dvh flex flex-col p-6 animate-in slide-in-from-right duration-200 rounded-l-xl">
        <div className="shrink-0 flex justify-between items-center border-b border-card-border pb-3">
          <h3 id="medicine-drawer-title" className="text-base font-bold text-[#2B1D30] uppercase tracking-wide">
            {editingMedicineIndex !== null ? "Cập nhật thông tin thuốc" : "Thêm thuốc vào đơn kê"}
          </h3>
          <button
            type="button"
            onClick={onClose}
            className="text-gray-400 hover:text-black font-bold text-sm px-2"
          >
            X
          </button>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto py-4 pr-1 space-y-5">
          <div ref={dropdownRef} className="relative z-40">
            <label className="block text-xs font-bold text-[#2B1D30] mb-1">
              Tìm kiếm &amp; Chọn thuốc (*)
            </label>
            <input
              type="text"
              value={medSearchQuery}
              onChange={(e) => {
                setMedSearchQuery(e.target.value);
                setShowMedDropdown(true);
              }}
              onFocus={() => setShowMedDropdown(true)}
              placeholder="Nhập tên thuốc hoặc mã thuốc..."
              className="w-full border border-input-border bg-input-bg px-3 py-2 text-sm text-[#2B1D30] focus:border-input-focus focus:outline-none rounded-md"
            />

            {showMedDropdown && filteredMedicines.length > 0 && (
              <div className="absolute left-0 right-0 top-full z-50 mt-1 border border-card-border bg-white shadow-2xl max-h-60 overflow-y-auto rounded-md divide-y divide-gray-100">
                {filteredMedicines.map((m) => (
                  <div
                    key={m.code}
                    onClick={() => {
                      setSelectedMedicine(m);
                      setMedSearchQuery(m.name);
                      setShowMedDropdown(false);
                    }}
                    className="px-4 py-2.5 hover:bg-[#F3E8F5] cursor-pointer text-sm flex justify-between items-center transition-colors"
                  >
                    <div>
                      <p className="font-bold text-[#2B1D30]">{m.name}</p>
                      <p className="text-xs text-[#6A5C70]">
                        Mã: <span className="font-mono">{m.code}</span> | Đơn vị: {m.unit}
                      </p>
                    </div>
                    <span className="text-[10px] bg-primary-100 text-primary-700 px-2 py-0.5 font-semibold rounded-sm">
                      Khả dụng
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {selectedMedicine && (
            <div className="border border-primary-200 bg-[#F8F6F9] p-3 text-xs space-y-1 rounded-md">
              <p className="font-bold text-primary-700">{selectedMedicine.name}</p>
              <p className="text-[#6A5C70]">
                Mã thuốc chuẩn: <span className="font-mono font-bold">{selectedMedicine.code}</span> | Đơn vị tính:{" "}
                <strong>{selectedMedicine.unit}</strong>
              </p>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#6A5C70] mb-1">Liều dùng (*)</label>
              <div className="flex overflow-hidden rounded-md border border-input-border bg-input-bg focus-within:border-input-focus">
                <input
                  type="number"
                  min="0"
                  step="any"
                  value={dosageCount}
                  onChange={(e) => setMedDosage(e.target.value ? `${e.target.value} viên / lần` : "")}
                  placeholder="1"
                  aria-label="Liều dùng theo viên mỗi lần"
                  className="w-full min-w-0 px-3 py-2 text-sm text-[#2B1D30] focus:outline-none"
                />
                <span className="flex shrink-0 items-center border-l border-input-border px-3 text-xs text-[#6A5C70]">viên/lần</span>
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#6A5C70] mb-1">Tần suất (*)</label>
              <div className="flex overflow-hidden rounded-md border border-input-border bg-input-bg focus-within:border-input-focus">
                <input
                  type="number"
                  list="medicine-frequency-options"
                  min="1"
                  max="24"
                  step="1"
                  value={frequencyCount}
                  onChange={(e) => setMedFrequency(e.target.value ? `${e.target.value} lần / ngày` : "")}
                  placeholder="2"
                  aria-label="Số lần dùng mỗi ngày"
                  className="w-full min-w-0 px-3 py-2 text-sm text-[#2B1D30] focus:outline-none"
                />
                <datalist id="medicine-frequency-options">
                  {Array.from({ length: 24 }, (_, index) => index + 1).map((count) => <option key={count} value={count} />)}
                </datalist>
                <span className="flex shrink-0 items-center border-l border-input-border px-3 text-xs text-[#6A5C70]">lần/ngày</span>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div ref={timingDropdownRef} className="relative">
              <label className="mb-1 block text-xs font-semibold text-[#6A5C70]">Thời điểm</label>
              <button
                type="button"
                aria-haspopup="listbox"
                aria-expanded={showTimingOptions}
                aria-controls="medicine-timing-options"
                onClick={() => setShowTimingOptions((open) => !open)}
                className="flex w-full items-center justify-between rounded-md border border-input-border bg-input-bg px-3 py-2 text-left text-sm text-[#2B1D30] focus:border-input-focus focus:outline-none"
              >
                <span className={timingChoice ? "" : "text-gray-500"}>{timingChoice || "Chọn thời điểm"}</span>
                <svg aria-hidden="true" viewBox="0 0 20 20" fill="currentColor" className={`size-4 shrink-0 transition-transform ${showTimingOptions ? "rotate-180" : ""}`}>
                  <path fillRule="evenodd" d="M5.22 7.47a.75.75 0 0 1 1.06 0L10 11.19l3.72-3.72a.75.75 0 1 1 1.06 1.06l-4.25 4.25a.75.75 0 0 1-1.06 0L5.22 8.53a.75.75 0 0 1 0-1.06Z" clipRule="evenodd" />
                </svg>
              </button>
              {showTimingOptions && (
                <div id="medicine-timing-options" role="listbox" aria-label="Thời điểm dùng thuốc" className="absolute left-0 right-0 top-full z-50 mt-1 overflow-hidden rounded-md border border-card-border bg-white p-1 shadow-lg">
                  {["Trước ăn", "Sau ăn", "Khi cần"].map((option) => (
                    <button
                      key={option}
                      type="button"
                      role="option"
                      aria-selected={timingChoice === option}
                      onClick={() => {
                        const nextHours = option === "Khi cần" ? "" : timingHours;
                        setMedTiming(`${option}${nextHours ? ` ${nextHours} giờ` : ""}`);
                        setShowTimingOptions(false);
                      }}
                      className={`block w-full rounded px-3 py-2 text-left text-sm hover:bg-primary-50 ${timingChoice === option ? "bg-primary-50 font-semibold text-primary-700" : "text-[#2B1D30]"}`}
                    >
                      {option}
                    </button>
                  ))}
                </div>
              )}
            </div>
            <div>
              <label htmlFor="medicine-timing-hours" className="mb-1 block text-xs font-semibold text-[#6A5C70]">Thời gian</label>
              <div className="flex overflow-hidden rounded-md border border-input-border bg-input-bg focus-within:border-input-focus">
                <input
                  id="medicine-timing-hours"
                  type="number"
                  min="0"
                  step="any"
                  value={timingHours}
                  disabled={!timingChoice || timingChoice === "Khi cần"}
                  onChange={(e) => setMedTiming(`${timingChoice}${e.target.value ? ` ${e.target.value} giờ` : ""}`)}
                  placeholder="0"
                  aria-label="Khoảng thời gian tính bằng giờ"
                  className="w-full min-w-0 px-3 py-2 text-sm text-[#2B1D30] focus:outline-none disabled:cursor-not-allowed disabled:bg-gray-100 disabled:text-gray-400"
                />
                <span className="flex shrink-0 items-center border-l border-input-border px-3 text-xs text-[#6A5C70]">giờ</span>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#6A5C70] mb-1">Số ngày</label>
              <input
                type="number"
                value={medDuration}
                onChange={(e) => setMedDuration(e.target.value)}
                className="w-full border border-input-border bg-input-bg px-3 py-2 text-sm text-[#2B1D30] focus:outline-none rounded-md"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#6A5C70] mb-1">Số lượng (*)</label>
              <input
                type="number"
                value={medQuantity}
                onChange={(e) => setMedQuantity(e.target.value)}
                className="w-full border border-input-border bg-input-bg px-3 py-2 text-sm text-[#2B1D30] focus:outline-none rounded-md"
              />
            </div>
          </div>

          <details className="group rounded-lg border border-card-border bg-white">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-2 rounded-lg px-3 py-2.5 text-xs font-semibold text-foreground hover:bg-primary-50 focus-visible:outline-2 focus-visible:outline-primary-600 [&::-webkit-details-marker]:hidden">
              Chi tiết thuốc
              <span className="flex items-center gap-2 text-gray-600">
                <span className="font-medium">{filledDetailCount ? `Đã nhập ${filledDetailCount}/${Object.keys(prescriptionDetailLabels).length}` : "Tùy chọn"}</span>
                <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" className="size-4 shrink-0 transition-transform group-open:rotate-180">
                  <path d="m5 9 7 7 7-7" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </span>
            </summary>
            <div className="border-t border-card-border px-3 py-3">
              <PrescriptionDetailsEditor value={medDetails} onChange={setMedDetails} />
            </div>
          </details>

          <div>
            {!showMedNotesInput && !medNotes ? (
              <button
                type="button"
                onClick={() => setShowMedNotesInput(true)}
                className="text-xs font-semibold text-primary-600 hover:underline"
              >
                + Thêm ghi chú/lưu ý dùng thuốc này
              </button>
            ) : (
              <div>
                <label htmlFor="medicine-drawer-notes" className="mb-1 block text-xs font-semibold text-[#6A5C70]">Ghi chú dùng thuốc</label>
                <textarea
                  id="medicine-drawer-notes"
                  rows={3}
                  value={medNotes}
                  onChange={(e) => setMedNotes(e.target.value)}
                  placeholder="Nhập lưu ý riêng cho thuốc này"
                  className="w-full resize-y rounded-md border border-input-border bg-input-bg px-3 py-2 text-sm text-[#2B1D30] focus:border-input-focus focus:outline-none"
                />
              </div>
            )}
          </div>

          {selectedMedicine && (directions || previewQuantity || previewNotes) && (
            <section aria-labelledby="medicine-directions-preview" className="space-y-1.5 rounded-lg border border-card-border bg-gray-50 p-3 text-xs text-foreground">
              <h4 id="medicine-directions-preview" className="font-semibold">Xem trước câu dặn</h4>
              {directions && <p className="whitespace-pre-line break-words leading-relaxed">{directions}</p>}
              {previewQuantity && <p>Số lượng: {previewQuantity} {selectedMedicine.unit}</p>}
              {previewNotes && <p className="whitespace-pre-wrap break-words leading-relaxed"><span className="font-semibold">Lưu ý:</span> {previewNotes}</p>}
            </section>
          )}
        </div>

        <div className="shrink-0 pt-4 border-t border-card-border flex gap-3">
          <button
            type="button"
            onClick={onClose}
            className="flex-1 border border-card-border hover:bg-gray-100 text-[#2B1D30] font-bold py-2.5 text-xs transition-all rounded-md"
          >
            HỦY BỎ
          </button>
          <button
            type="button"
            onClick={saveMedicineToPrescription}
            className="flex-1 bg-primary-600 hover:bg-primary-700 text-white font-bold py-2.5 text-xs transition-all rounded-md shadow-sm"
          >
            {editingMedicineIndex !== null ? "LƯU CẬP NHẬT" : "XÁC NHẬN THÊM"}
          </button>
        </div>
      </div>
    </div>
  );
}
