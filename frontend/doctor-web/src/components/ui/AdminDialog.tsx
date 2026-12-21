"use client";

import { useEffect, useId, useRef, type ReactNode } from "react";

export default function AdminDialog({ open, title, onClose, busy = false, children }: {
  open: boolean;
  title: string;
  onClose: () => void;
  busy?: boolean;
  children: ReactNode;
}) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog || !open) return;
    dialog.showModal();
    return () => dialog.close();
  }, [open]);

  return <dialog ref={dialogRef} aria-labelledby={titleId} aria-modal="true"
    onCancel={event => { event.preventDefault(); if (!busy) onClose(); }}
    className="fixed inset-0 m-auto max-h-[90dvh] w-[92vw] max-w-lg space-y-4 overflow-y-auto rounded-xl border border-[#D5E0E6] bg-white p-6 text-[#17242D] shadow-2xl backdrop:bg-black/40">
    <h2 id={titleId} className="text-lg font-semibold">{title}</h2>
    {children}
  </dialog>;
}
