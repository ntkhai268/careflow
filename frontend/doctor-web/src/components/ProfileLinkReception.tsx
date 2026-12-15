"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { actionButtonStyles } from "@/components/ui/action-button-styles";
import ConfirmModal from "@/components/ConfirmModal";

interface LinkRequest {
  id: string;
  patientId: string;
  patientName: string;
  dateOfBirth: string | null;
  roomId: string;
  status: string;
}

export default function ProfileLinkReception({
  patientId,
  roomId,
}: {
  patientId?: string;
  roomId: string;
}) {
  const [token, setToken] = useState("");
  const [reference, setReference] = useState("");
  const [checked, setChecked] = useState(false);
  const [items, setItems] = useState<LinkRequest[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [submittedPatientId, setSubmittedPatientId] = useState<string>();
  const [decision, setDecision] = useState<{ id: string; action: "reject" | "revoke" } | null>(null);
  const command = useRef<{ fingerprint: string; id: string } | null>(null);
  const generation = useRef(0);

  const load = useCallback(async () => {
    const gen = ++generation.current;
    if (!roomId) return;
    try {
      const r = await api.get<LinkRequest[]>(
        `/api/patients/profile-links/reception?roomId=${encodeURIComponent(roomId)}`
      );
      if (gen === generation.current) setItems(r.data);
    } catch (e) {
      if (gen === generation.current) {
        setError(e instanceof Error ? e.message : "Không thể tải yêu cầu.");
      }
    }
  }, [roomId]);

  useEffect(() => {
    setItems([]);
    setToken("");
    setReference("");
    setChecked(false);
    setMessage("");
    setError("");
    void load();
    return () => {
      ++generation.current;
    };
  }, [load]);

  const act = async (id: string, action: "reject" | "revoke") => {
    setDecision(null);
    setBusy(true);
    setError("");
    try {
      await api.post(`/api/patients/profile-links/${id}/${action}`, {});
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Không thể cập nhật.");
    } finally {
      setBusy(false);
    }
  };

  const labels: Record<string, string> = {
    PENDING_OWNER: "Chờ bệnh nhân xác nhận trên điện thoại",
    LINKED: "Đã liên kết",
    DUPLICATE_REVIEW: "Hồ sơ trùng — chưa cấp quyền",
    REJECTED: "Đã từ chối",
    EXPIRED: "Đã hết hạn",
    REVOKED: "Đã thu hồi",
  };
  const tokenError = !token ? "Nhập mã từ điện thoại người bệnh."
    : !/^[A-Za-z0-9_-]{43}$/.test(token) ? "Mã phải có 43 ký tự hợp lệ." : "";
  const referenceError = reference.trim().length < 3 ? "Nhập mã quầy hoặc biên bản có ít nhất 3 ký tự." : "";
  const checkedError = !checked ? "Xác nhận đã đối chiếu hồ sơ và người yêu cầu tại quầy." : "";
  const submitted = !!patientId && submittedPatientId === patientId;

  return (
    <div className="space-y-3 rounded-xl border border-[#D5E0E6] bg-[#F5F8FA] p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-xs font-extrabold text-[#17242D]">
          Liên kết tài khoản
        </h3>
        <button
          type="button"
          disabled={busy}
          onClick={() => void load()}
          className={actionButtonStyles.secondary}
        >
          Tải lại
        </button>
      </div>

      {error && (
        <p role="alert" className="text-xs font-semibold text-[#BA1A1A]">
          {error}
        </p>
      )}
      {message && (
        <p role="status" className="text-xs font-semibold text-[#1B7F4B]">
          {message}
        </p>
      )}

      {patientId && (
        <form
          noValidate
          className="space-y-3 rounded-xl border border-[#D5E0E6] bg-white p-3.5"
          onSubmit={async (e) => {
            e.preventDefault();
            setSubmittedPatientId(patientId);
            const firstInvalid = tokenError ? "token" : referenceError ? "reference" : checkedError ? "originalSeen" : null;
            if (firstInvalid) {
              const field = e.currentTarget.elements.namedItem(firstInvalid);
              if (field instanceof HTMLElement) field.focus();
              return;
            }
            setBusy(true);
            setError("");
            setMessage("");
            const body = {
              patientId,
              roomId,
              token: token.trim(),
              reference: reference.trim(),
              originalSeen: checked,
            };
            const fingerprint = JSON.stringify(body);
            if (command.current?.fingerprint !== fingerprint) {
              command.current = { fingerprint, id: crypto.randomUUID() };
            }
            try {
              await api.post("/api/patients/profile-links", {
                requestId: command.current!.id,
                ...body,
              });
              setToken("");
              setChecked(false);
              setSubmittedPatientId(undefined);
              setMessage(
                "Đã gửi yêu cầu. Bệnh nhân cần xác nhận trên điện thoại trước khi nhận quyền hồ sơ."
              );
              await load();
            } catch (e) {
              setError(e instanceof Error ? e.message : "Không thể lập yêu cầu.");
            } finally {
              setBusy(false);
            }
          }}
        >
          <label className="block space-y-1 text-xs font-semibold text-[#4D626E]">
            Mã từ điện thoại bệnh nhân
            <input
              name="token"
              required
              autoComplete="off"
              spellCheck={false}
              pattern="[A-Za-z0-9_-]{43}"
              value={token}
              aria-invalid={submitted && !!tokenError || undefined}
              aria-describedby={submitted && tokenError ? "profile-link-token-error" : undefined}
              onChange={(e) => setToken(e.target.value)}
              className="block h-10 w-full rounded-xl border border-[#D5E0E6] bg-white px-3 font-mono text-xs text-[#17242D] outline-none focus:border-[#0277A8] aria-invalid:border-[#BA1A1A]"
            />
            {submitted && tokenError && <span id="profile-link-token-error" role="alert" className="block text-[#BA1A1A]">{tokenError}</span>}
          </label>
          <label className="block space-y-1 text-xs font-semibold text-[#4D626E]">
            Mã quầy / biên bản (không nhập thông tin cá nhân)
            <input
              name="reference"
              required
              minLength={3}
              maxLength={80}
              value={reference}
              aria-invalid={submitted && !!referenceError || undefined}
              aria-describedby={submitted && referenceError ? "profile-link-reference-error" : undefined}
              onChange={(e) => setReference(e.target.value)}
              className="block h-10 w-full rounded-xl border border-[#D5E0E6] bg-white px-3 text-xs text-[#17242D] outline-none focus:border-[#0277A8] aria-invalid:border-[#BA1A1A]"
            />
            {submitted && referenceError && <span id="profile-link-reference-error" role="alert" className="block text-[#BA1A1A]">{referenceError}</span>}
          </label>
          <label className="flex items-center gap-2 text-xs text-[#17242D]">
            <input
              name="originalSeen"
              required
              type="checkbox"
              checked={checked}
              aria-invalid={submitted && !!checkedError || undefined}
              aria-describedby={submitted && checkedError ? "profile-link-check-error" : undefined}
              onChange={(e) => setChecked(e.target.checked)}
              className="h-4 w-4 accent-[#0277A8]"
            />
            Đã kiểm tra hồ sơ tiếp nhận gốc và người yêu cầu tại quầy.
          </label>
          {submitted && checkedError && <p id="profile-link-check-error" role="alert" className="text-xs text-[#BA1A1A]">{checkedError}</p>}
          <button
            type="submit"
            disabled={busy || !roomId}
            className={actionButtonStyles.primary}
          >
            Gửi yêu cầu liên kết
          </button>
        </form>
      )}

      <details className="text-xs text-[#4D626E]">
        <summary className="cursor-pointer font-bold text-[#17242D]">
          Yêu cầu liên kết tại phòng ({items.length})
        </summary>
        <div className="mt-2 space-y-2">
          <p className="text-[11px] leading-relaxed">
            Bệnh nhân mở Tài khoản → Liên kết hồ sơ tại viện, đưa mã dùng một lần và xác nhận trên điện thoại.
            Chỉ liên kết chính chủ khi thông tin khớp với giấy tờ đã đối chiếu tại quầy.
          </p>
          {items.map((item) => (
            <div
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#D5E0E6] bg-white p-3 text-xs"
            >
              <div>
                <p className="font-bold text-[#17242D]">
                  {item.patientName} · {item.dateOfBirth || "Chưa có ngày sinh"}
                </p>
                <p className="mt-0.5 text-[#4D626E]">{labels[item.status] || item.status}</p>
                {item.status === "DUPLICATE_REVIEW" && (
                  <p className="mt-1 text-[#A86100]">
                    Không gộp tự động. Kiểm tra hồ sơ hiện có; từ chối yêu cầu trùng nếu không đủ
                    điều kiện.
                  </p>
                )}
              </div>
              {["PENDING_OWNER", "DUPLICATE_REVIEW"].includes(item.status) && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => setDecision({ id: item.id, action: "reject" })}
                  className={actionButtonStyles.danger}
                >
                  Từ chối yêu cầu
                </button>
              )}
              {item.status === "LINKED" && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => setDecision({ id: item.id, action: "revoke" })}
                  className={actionButtonStyles.danger}
                >
                  Thu hồi liên kết
                </button>
              )}
            </div>
          ))}
        </div>
      </details>
      {decision && (
        <ConfirmModal
          isOpen
          variant="danger"
          title={decision.action === "revoke" ? "Thu hồi liên kết" : "Từ chối yêu cầu"}
          message={decision.action === "revoke"
            ? "Tài khoản sẽ mất quyền truy cập hồ sơ. Dữ liệu khám vẫn được lưu."
            : "Hồ sơ sẽ tiếp tục chưa được liên kết với tài khoản."}
          confirmText={decision.action === "revoke" ? "Thu hồi" : "Từ chối"}
          cancelText="Quay lại"
          onCancel={() => setDecision(null)}
          onConfirm={() => void act(decision.id, decision.action)}
        />
      )}
    </div>
  );
}
