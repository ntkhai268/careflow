"use client";

import { useEffect, useRef, useState } from "react";
import { actionButtonStyles } from "@/components/ui/action-button-styles";

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const refreshOptions = [
  { value: "15", label: "15 giây" },
  { value: "30", label: "30 giây" },
  { value: "60", label: "1 phút" },
];

const switchStyle = "relative h-5 w-9 shrink-0 rounded-full bg-card-border transition-colors after:absolute after:top-0.5 after:left-0.5 after:size-4 after:rounded-full after:bg-white after:shadow-xs after:transition-transform peer-checked:bg-primary-600 peer-checked:after:translate-x-4 peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-primary-600";

export default function SettingsModal({ isOpen, onClose }: SettingsModalProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [reducedMotion, setReducedMotion] = useState(() =>
    typeof window !== "undefined" && localStorage.getItem("careflow_reduced_motion") === "true"
  );
  const [soundNotify, setSoundNotify] = useState(() =>
    typeof window === "undefined" || localStorage.getItem("careflow_sound_notify") !== "false"
  );
  const [autoRefreshSecs, setAutoRefreshSecs] = useState(() =>
    typeof window !== "undefined" ? localStorage.getItem("careflow_auto_refresh") || "30" : "30"
  );

  useEffect(() => {
    const modal = dialog.current;
    if (!modal) return;
    if (isOpen && !modal.open) modal.showModal();
    if (!isOpen && modal.open) modal.close();
  }, [isOpen]);

  const handleCancel = () => {
    setReducedMotion(localStorage.getItem("careflow_reduced_motion") === "true");
    setSoundNotify(localStorage.getItem("careflow_sound_notify") !== "false");
    setAutoRefreshSecs(localStorage.getItem("careflow_auto_refresh") || "30");
    onClose();
  };

  const handleSave = () => {
    localStorage.setItem("careflow_reduced_motion", String(reducedMotion));
    localStorage.setItem("careflow_sound_notify", String(soundNotify));
    localStorage.setItem("careflow_auto_refresh", autoRefreshSecs);
    document.documentElement.toggleAttribute("data-reduce-motion", reducedMotion);
    onClose();
  };

  return (
    <dialog
      ref={dialog}
      aria-labelledby="careflow-settings-title"
      onCancel={(event) => { event.preventDefault(); handleCancel(); }}
      className="careflow-settings fixed inset-0 m-auto max-h-[calc(100dvh_-_2rem)] w-[calc(100%_-_2rem)] max-w-lg overflow-auto rounded-xl border border-card-border bg-white p-0 text-foreground shadow-xl backdrop:bg-black/40 backdrop:backdrop-blur-sm"
    >
      <header className="flex items-center justify-between gap-3 bg-sidebar-bg px-5 py-4 text-white">
        <h2 id="careflow-settings-title" className="text-sm font-bold">Cài đặt hệ thống</h2>
        <button type="button" onClick={handleCancel} aria-label="Đóng cài đặt"
          className="grid size-8 place-items-center rounded-lg text-lg text-sidebar-text transition-colors hover:bg-sidebar-hover hover:text-white">
          <span aria-hidden="true">×</span>
        </button>
      </header>

      <div className="space-y-3 p-5">
        <label className="flex cursor-pointer items-center justify-between gap-3 rounded-lg border border-card-border p-3">
          <span>
            <span className="block text-sm font-semibold">Giảm chuyển động</span>
            <span className="mt-0.5 block text-xs text-[#4D626E]">Hiển thị sidebar và hộp thoại tức thì.</span>
          </span>
          <span className="relative inline-flex">
            <input type="checkbox" role="switch" aria-label="Giảm chuyển động"
              checked={reducedMotion} onChange={(event) => setReducedMotion(event.target.checked)} className="peer sr-only" />
            <span aria-hidden="true" className={switchStyle} />
          </span>
        </label>

        <label className="flex cursor-pointer items-center justify-between gap-3 rounded-lg border border-card-border p-3">
          <span className="text-sm font-semibold">Âm báo hàng đợi</span>
          <span className="relative inline-flex">
            <input type="checkbox" role="switch" checked={soundNotify}
              onChange={(event) => setSoundNotify(event.target.checked)} className="peer sr-only" />
            <span aria-hidden="true" className={switchStyle} />
          </span>
        </label>

        <fieldset className="flex flex-wrap gap-2 rounded-lg border border-card-border p-3">
          <legend className="px-1 text-sm font-semibold">Tần suất làm mới hàng đợi</legend>
          {refreshOptions.map(({ value, label }) => (
            <label key={value} className="cursor-pointer">
              <input name="refresh-interval" type="radio" className="peer sr-only" value={value}
                checked={value === autoRefreshSecs} onChange={() => setAutoRefreshSecs(value)} />
              <span className={`${actionButtonStyles.compact} peer-checked:border-primary-300 peer-checked:bg-primary-50 peer-checked:text-primary-700 peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-primary-600`}>
                {label}
              </span>
            </label>
          ))}
        </fieldset>
      </div>

      <footer className="flex justify-end gap-2 border-t border-card-border bg-background px-5 py-3">
        <button type="button" onClick={handleCancel} className={actionButtonStyles.secondary}>Hủy</button>
        <button type="button" onClick={handleSave} className={actionButtonStyles.primary}>Lưu thay đổi</button>
      </footer>
    </dialog>
  );
}
