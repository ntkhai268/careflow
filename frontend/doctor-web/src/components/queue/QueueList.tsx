import type { ReactNode } from "react";
import { actionButtonStyles } from "@/components/ui/action-button-styles";

type QueuePanelProps = {
  title: string;
  heading?: "h1" | "h2";
  titleId?: string;
  count?: number;
  context?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
};

export function QueuePanel({
  title, heading: Heading = "h2", titleId, count, context, actions, children, className = "",
}: QueuePanelProps) {
  return (
    <section aria-labelledby={titleId} className={`flex min-w-0 flex-col rounded-xl border border-card-border bg-white shadow-xs ${className}`}>
      <header className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-card-border px-4 py-3.5 sm:px-5">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Heading id={titleId} className="text-sm font-bold text-foreground">{title}</Heading>
            {count !== undefined && (
              <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-primary-100 px-1.5 text-[10px] font-bold tabular-nums text-primary-700">
                {count}
              </span>
            )}
          </div>
          {context && <div className="mt-1 text-xs text-[#4D626E]">{context}</div>}
        </div>
        {actions}
      </header>
      {children}
    </section>
  );
}

export const queueColumnClass = "whitespace-nowrap px-4 py-3";
export const queueRowClass = "hover:bg-primary-50";

export function QueueTable({ columns, children }: {
  columns: { label: string; className?: string }[];
  children: ReactNode;
}) {
  return (
    <div className="custom-scrollbar min-h-0 flex-1 overflow-auto">
      <table className="w-full min-w-[480px] text-left text-xs">
        <thead className="sticky top-0 z-10 bg-[#EDF2F5] text-[10px] uppercase tracking-wider text-[#4D626E]">
          <tr className="border-b border-card-border">
            {columns.map(({ label, className = "" }) => (
              <th key={label} scope="col" className={`${queueColumnClass} ${className}`}>{label}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#EDF2F5]">{children}</tbody>
      </table>
    </div>
  );
}

export function QueueTableMessage({ columns, children, tone = "empty" }: {
  columns: number;
  children: ReactNode;
  tone?: "loading" | "error" | "empty";
}) {
  return (
    <tr>
      <td colSpan={columns} className={`px-5 py-10 text-center ${tone === "error" ? "text-danger" : "text-[#4D626E]"}`}>
        <span role={tone === "error" ? "alert" : tone === "loading" ? "status" : undefined}>{children}</span>
      </td>
    </tr>
  );
}

export function QueueNumber({ children }: { children: ReactNode }) {
  return <span className="inline-flex whitespace-nowrap rounded-lg bg-primary-100 px-2.5 py-1 font-mono text-xs font-bold text-primary-700">{children}</span>;
}

export function QueueCallButton({ onClick, pending, disabled }: {
  onClick: () => void;
  pending: boolean;
  disabled: boolean;
}) {
  return (
    <button type="button" onClick={onClick} disabled={disabled || pending} aria-busy={pending}
      className={`${actionButtonStyles.primary} min-w-36`}>
      {pending ? "Đang gọi…" : "Gọi lượt tiếp theo"}
    </button>
  );
}
