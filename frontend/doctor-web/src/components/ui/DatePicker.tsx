"use client";

import { useId, useRef, useState, type KeyboardEvent } from "react";
import { actionButtonStyles } from "./action-button-styles";

const calendarLabel = new Intl.DateTimeFormat("vi-VN", { dateStyle: "full", timeZone: "UTC" });
const todayLabel = new Intl.DateTimeFormat("en-CA", {
  year: "numeric", month: "2-digit", day: "2-digit", timeZone: "Asia/Ho_Chi_Minh",
});
const weekdays = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
const inputStyle = "block min-w-0 w-full rounded-lg border border-card-border bg-white px-3 py-2 text-sm text-foreground outline-none focus-visible:outline-2 focus-visible:outline-primary-600 aria-invalid:border-danger";

function calendarDate(year: number, month: number, day: number) {
  const date = new Date(0);
  date.setUTCFullYear(year, month, day);
  return date;
}

function dateKey(date: Date) {
  return date.toISOString().slice(0, 10);
}

function displayDate(value: string) {
  const [year, month, day] = value.split("-");
  return day ? `${day}/${month}/${year}` : "";
}

function parseDate(text: string) {
  const match = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(text.trim());
  if (!match || Number(match[3]) < 1) return null;
  const [, day, month, year] = match;
  const date = calendarDate(Number(year), Number(month) - 1, Number(day));
  return date.getUTCDate() === Number(day) && date.getUTCMonth() + 1 === Number(month)
    && date.getUTCFullYear() === Number(year) ? date : null;
}

function shiftMonth(date: Date, delta: number) {
  const month = date.getUTCMonth() + delta;
  const year = date.getUTCFullYear();
  const days = calendarDate(year, month + 1, 0).getUTCDate();
  return calendarDate(year, month, Math.min(date.getUTCDate(), days));
}

interface DatePickerProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  min?: string;
  required?: boolean;
  disabled?: boolean;
  withTime?: boolean;
}

export default function DatePicker({
  label, value, onChange, min = "0001-01-01", required = false, disabled = false, withTime = false,
}: DatePickerProps) {
  const id = useId();
  const dialog = useRef<HTMLDialogElement>(null);
  const dateInput = useRef<HTMLInputElement>(null);
  const clockInput = useRef<HTMLInputElement>(null);
  const [open, setOpen] = useState(false);
  const [dateText, setDateText] = useState("");
  const [time, setTime] = useState("00:00");
  const [error, setError] = useState("");
  const [cursor, setCursor] = useState(() => new Date(Date.UTC(2000, 0, 1)));
  const [currentDate, currentTime] = value.split("T");
  const year = cursor.getUTCFullYear();
  const month = cursor.getUTCMonth();
  const firstDay = calendarDate(year, month, 1);
  const offset = (firstDay.getUTCDay() + 6) % 7;
  const lastDay = calendarDate(year, month + 1, 0).getUTCDate();
  const selectedDate = parseDate(dateText);
  const selectedKey = selectedDate && dateKey(selectedDate);
  const max = "9999-12-31";

  function openCalendar() {
    const today = todayLabel.format(new Date());
    const start = currentDate || (min > today ? min : today);
    setCursor(parseDate(displayDate(start)) ?? new Date());
    setDateText(displayDate(currentDate));
    setTime(currentTime || "00:00");
    setError("");
    dialog.current?.showModal();
    setOpen(true);
    dateInput.current?.focus();
  }

  function moveCursor(date: Date, focus = false) {
    if (date.getUTCFullYear() < 1 || date.getUTCFullYear() > 9999 || dateKey(date) < min) return;
    setCursor(date);
    if (focus) requestAnimationFrame(() => dialog.current?.querySelector<HTMLButtonElement>(`[data-calendar-date="${dateKey(date)}"]`)?.focus());
  }

  function onDayKey(event: KeyboardEvent<HTMLButtonElement>, date: Date) {
    const weekday = (date.getUTCDay() + 6) % 7;
    const daysByKey: Record<string, number> = {
      ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7, Home: -weekday, End: 6 - weekday,
    };
    if (event.key === "PageUp" || event.key === "PageDown") {
      event.preventDefault();
      const delta = event.key === "PageUp" ? -1 : 1;
      moveCursor(shiftMonth(date, delta * (event.shiftKey ? 12 : 1)), true);
    } else if (Object.hasOwn(daysByKey, event.key)) {
      event.preventDefault();
      moveCursor(calendarDate(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate() + daysByKey[event.key]), true);
    }
  }

  function apply(date: Date | null) {
    if (!date || dateKey(date) < min) {
      setError(date ? `Chọn ngày từ ${displayDate(min)}.` : "Nhập ngày hợp lệ theo định dạng ngày/tháng/năm.");
      dateInput.current?.focus();
      return;
    }
    if (withTime && !/^([01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:\.\d{1,3})?)?$/.test(time)) {
      setError("Nhập giờ hợp lệ từ 00:00 đến 23:59.");
      clockInput.current?.focus();
      return;
    }
    onChange(withTime ? `${dateKey(date)}T${time}` : dateKey(date));
    dialog.current?.close();
  }

  return (
    <div className="min-w-0">
      <span id={`${id}-label`} className="block text-xs font-semibold text-foreground">{label}</span>
      <button
        type="button" disabled={disabled} onClick={openCalendar} aria-haspopup="dialog" aria-expanded={open}
        aria-controls={`${id}-calendar`} aria-labelledby={`${id}-label ${id}-value`}
        className={`${actionButtonStyles.secondary} mt-1 flex w-full justify-between px-3 text-left`}
      >
        <span id={`${id}-value`} className={value ? undefined : "font-normal"}>
          {value ? `${displayDate(currentDate)}${currentTime ? ` · ${currentTime}` : ""}` : "Chọn ngày"}
        </span>
        <span aria-hidden="true" className="text-primary-700">▾</span>
      </button>
      <dialog
        ref={dialog} id={`${id}-calendar`} aria-labelledby={`${id}-title`} onClose={() => setOpen(false)}
        className="fixed inset-0 m-auto max-h-[calc(100dvh_-_2rem)] w-[calc(100%_-_2rem)] max-w-sm overflow-y-auto rounded-xl border border-card-border bg-white p-4 text-sm text-foreground shadow-xl backdrop:bg-black/40 sm:p-5"
      >
        <h2 id={`${id}-title`} className="mb-3 font-semibold">{label}</h2>
        <div className="flex items-center justify-between gap-2">
          <button type="button" aria-label="Tháng trước" className={actionButtonStyles.compact}
            disabled={year === 1 && month === 0 || dateKey(calendarDate(year, month, 0)) < min}
            onClick={() => setCursor(shiftMonth(cursor, -1))}>‹</button>
          <p aria-live="polite" className="font-semibold">Tháng {month + 1}, {year}</p>
          <button type="button" aria-label="Tháng sau" className={actionButtonStyles.compact}
            disabled={year === 9999 && month === 11} onClick={() => setCursor(shiftMonth(cursor, 1))}>›</button>
        </div>
        <table className="my-3 w-full table-fixed text-center" aria-label="Lịch chọn ngày">
          <thead><tr>{weekdays.map(day => <th scope="col" key={day} className="pb-1 text-xs font-semibold">{day}</th>)}</tr></thead>
          <tbody>
            {Array.from({ length: Math.ceil((offset + lastDay) / 7) }, (_, row) => (
              <tr key={row}>{weekdays.map((weekday, col) => {
                const day = row * 7 + col - offset + 1;
                if (day < 1 || day > lastDay) return <td key={weekday} />;
                const date = calendarDate(year, month, day);
                const key = dateKey(date);
                const selected = key === selectedKey;
                return <td key={weekday} className="p-0.5">
                  <button
                    type="button" aria-label={calendarLabel.format(date)} aria-pressed={selected}
                    data-calendar-date={key} tabIndex={day === cursor.getUTCDate() || (key === min && dateKey(cursor) < min) ? 0 : -1}
                    disabled={key < min || key > max}
                    onKeyDown={(event) => onDayKey(event, date)}
                    onClick={() => {
                      if (withTime) {
                        setCursor(date);
                        setDateText(displayDate(key));
                        setError("");
                        clockInput.current?.focus();
                      } else apply(date);
                    }}
                    className={`aspect-square w-full max-w-10 rounded-lg text-xs font-semibold focus-visible:outline-2 focus-visible:outline-primary-600 disabled:opacity-40 ${selected ? "bg-primary-600 text-white" : "hover:bg-primary-50"}`}
                  >{day}</button>
                </td>;
              })}</tr>
            ))}
          </tbody>
        </table>
        <div className={withTime ? "grid grid-cols-[1fr_6rem] gap-3" : undefined}>
          <label className="block space-y-1 text-xs font-semibold">
            Ngày (dd/mm/yyyy)
            <input ref={dateInput} value={dateText} autoComplete="off" maxLength={10} placeholder="dd/mm/yyyy"
              className={inputStyle} aria-describedby={error ? `${id}-error` : undefined}
              onChange={(event) => {
                const text = event.target.value;
                setDateText(text);
                setError("");
                const date = parseDate(text);
                if (date) moveCursor(date);
              }}
              onKeyDown={(event) => { if (event.key === "Enter") { event.preventDefault(); apply(parseDate(dateText)); } }}
            />
          </label>
          {withTime && <label className="block space-y-1 text-xs font-semibold">
            Giờ (24 giờ)
            <input ref={clockInput} value={time} maxLength={12} placeholder="HH:mm" className={inputStyle}
              aria-describedby={error ? `${id}-error` : undefined}
              onChange={(event) => { setTime(event.target.value); setError(""); }}
              onKeyDown={(event) => { if (event.key === "Enter") { event.preventDefault(); apply(parseDate(dateText)); } }}
            />
          </label>}
        </div>
        {error && <p id={`${id}-error`} role="alert" className="mt-2 text-xs font-semibold text-danger">{error}</p>}
        <div className="mt-4 flex flex-wrap justify-end gap-2">
          {!required && value && <button type="button" className={actionButtonStyles.quiet}
            onClick={() => { onChange(""); dialog.current?.close(); }}>Xóa ngày</button>}
          <button type="button" className={actionButtonStyles.secondary} onClick={() => dialog.current?.close()}>Quay lại</button>
          <button type="button" className={actionButtonStyles.primary} onClick={() => apply(parseDate(dateText))}>Áp dụng</button>
        </div>
      </dialog>
    </div>
  );
}
