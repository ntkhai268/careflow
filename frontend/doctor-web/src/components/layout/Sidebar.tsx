"use client";

import DefaultAvatar from "@/components/ui/DefaultAvatar";
import Link from "next/link";
import Image from "next/image";
import { Fragment } from "react";
import { usePathname } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";

const COLLAPSED_ICONS: Record<string, string> = {
  "/dashboard/general": "/icons/sidebar/overall.webp",
  "/dashboard/queue": "/icons/sidebar/queue.webp",
  "/dashboard/handovers": "/icons/sidebar/handover.webp",
  "/dashboard/prescriptions": "/icons/sidebar/pills.webp",
  "/lab/queue": "/icons/sidebar/lab-queue.webp",
  "/staff/checkin": "/icons/sidebar/hospital-checkin.webp",
  "/staff/identity": "/icons/sidebar/identity-review.webp",
  "/staff/pharmacy": "/icons/sidebar/pharmacy-queue.webp",
  "/admin": "/icons/sidebar/overall.webp",
  "/admin/ai-sources": "/icons/sidebar/ai-sources.webp",
  "/admin/rag-eval": "/icons/sidebar/rag-eval.webp",
  "/admin/accounts": "/icons/sidebar/accounts.webp",
  "/admin/security": "/icons/sidebar/security.webp",
  "/admin/identity": "/icons/sidebar/identity-review.webp",
  "/admin/facility": "/icons/sidebar/facility.webp",
  "/admin/schedule": "/icons/sidebar/schedule.webp",
  "/admin/handovers": "/icons/sidebar/handover-coordinators.webp",
};

type NavItem = { label: string; href: string; compactLabel?: string; group?: string };

const getNavItems = (role?: string): NavItem[] => {
  const normalizedRole = role?.toUpperCase() || "";

  if (normalizedRole.includes("ADMIN")) {
    return [
      { label: "Tổng quan", href: "/admin", group: "" },
      { label: "Tài khoản", href: "/admin/accounts", group: "Nhân sự" },
      { label: "Bảo mật", href: "/admin/security", group: "Nhân sự" },
      { label: "Đối chiếu danh tính", href: "/admin/identity", group: "Nhân sự" },
      { label: "Khoa và phòng", href: "/admin/facility", group: "Cơ sở" },
      { label: "Bảng giá", href: "/admin/services", group: "Cơ sở", compactLabel: "BG" },
      { label: "Lịch phòng", href: "/admin/schedule", group: "Vận hành" },
      { label: "Quyền bàn giao", href: "/admin/handovers", group: "Vận hành" },
      { label: "Thống kê", href: "/admin/analytics", group: "Vận hành", compactLabel: "BC" },
      { label: "Nguồn hướng dẫn", href: "/admin/ai-sources", group: "AI" },
      { label: "Đánh giá RAG", href: "/admin/rag-eval", group: "AI" },
    ];
  }

  if (normalizedRole.includes("LAB")) {
    return [
      { label: "Tổng quan", href: "/dashboard/general" },
      { label: "Hàng đợi Cận lâm sàng", href: "/lab/queue" },
    ];
  }

  if (normalizedRole.includes("STAFF")) {
    return [
      { label: "Tổng quan", href: "/dashboard/general" },
      { label: "QR Check-in bệnh viện", href: "/staff/checkin" },
      { label: "Đối chiếu danh tính", href: "/staff/identity" },
      { label: "Hàng đợi phát thuốc", href: "/staff/pharmacy" },
    ];
  }

  // Default: Doctor
  return [
    { label: "Tổng quan", href: "/dashboard/general" },
    { label: "Hàng đợi khám", href: "/dashboard/queue" },
    { label: "Bàn giao ca khám", href: "/dashboard/handovers" },
    { label: "Đơn thuốc", href: "/dashboard/prescriptions" },
  ];
};

interface SidebarProps {
  isCollapsed: boolean;
  onToggleCollapse: () => void;
  isMobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export default function Sidebar({
  isCollapsed,
  onToggleCollapse,
  isMobileOpen = false,
  onCloseMobile,
}: SidebarProps) {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const navItems = getNavItems(user?.role);

  return (
    <>
      {/* Mobile Backdrop */}
      {isMobileOpen && (
        <div
          className="careflow-mobile-backdrop fixed inset-0 z-40 bg-black/50 backdrop-blur-xs md:hidden"
          onClick={onCloseMobile}
        />
      )}

      <aside
        id="careflow-sidebar"
        data-collapsed={isCollapsed}
        data-mobile-open={isMobileOpen}
        onClick={(event) => {
          if (isCollapsed && window.matchMedia("(min-width: 48rem)").matches
            && event.target instanceof Element && !event.target.closest("a, button")) {
            onToggleCollapse();
          }
        }}
        className={`careflow-sidebar fixed left-0 top-0 z-50 flex h-dvh flex-col overflow-hidden md:z-40 ${
          isMobileOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0"
        } ${isCollapsed ? "w-64 md:w-16" : "w-64"}`}
        style={{
          background: "linear-gradient(180deg, #0B2534 0%, #0F3144 100%)",
          borderRight: "1px solid #163A50",
          backgroundImage: `
            linear-gradient(180deg, #0B2534 0%, #0F3144 100%),
            linear-gradient(to right, rgba(139,210,238,0.04) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(139,210,238,0.04) 1px, transparent 1px)
          `,
          backgroundSize: "100% 100%, 24px 24px, 24px 24px",
        }}
      >
        <div className="relative flex h-16 shrink-0 items-center gap-2.5 border-b border-sidebar-border px-4">
          <Image src="/logo.svg" alt="CareFlow" width={32} height={32} className="size-8 shrink-0 object-contain" />
          <span className="sidebar-label whitespace-nowrap text-sm font-bold text-white">CareFlow</span>
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label={isCollapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên"}
            aria-controls="careflow-sidebar"
            aria-expanded={!isCollapsed}
            className={`absolute hidden rounded-lg text-sidebar-text hover:bg-sidebar-hover hover:text-white md:flex md:items-center md:justify-center ${isCollapsed ? "inset-0" : "sidebar-label right-3 size-8"}`}
          >
            {!isCollapsed && (
              <svg aria-hidden="true" className="size-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
              </svg>
            )}
          </button>
        </div>

        <nav aria-label="Danh mục nghiệp vụ" className="flex-1 space-y-1 overflow-x-hidden overflow-y-auto px-2.5 py-2">
          {navItems.map((item, index) => {
            const isExactRoot =
              item.href === "/admin" ||
              item.href === "/dashboard/general" ||
              item.href === "/dashboard";
            const isActive = isExactRoot
              ? pathname === item.href
              : pathname === item.href || pathname.startsWith(item.href + "/");
            const group = item.group;
            const previous = navItems[index - 1]?.group;
            return (
              <Fragment key={item.href}>
              {group && group !== previous && <p className="sidebar-label px-3 pt-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-sidebar-text">{group}</p>}
              <Link
                href={item.href}
                onClick={onCloseMobile}
                aria-label={item.label}
                aria-current={isActive ? "page" : undefined}
                title={isCollapsed ? item.label : undefined}
                className={`relative flex h-11 items-center gap-3 rounded-xl px-3 text-sm font-medium transition-colors ${isActive
                  ? "bg-sidebar-active font-semibold text-sidebar-text-active ring-1 ring-inset ring-[#8BD2EE]/30"
                  : "text-sidebar-text hover:bg-sidebar-hover hover:text-white"}`}
              >
                <span className="sidebar-label truncate">{item.label}</span>
                <span aria-hidden="true" className="sidebar-compact-icon absolute left-[22px] top-1/2 flex size-[30px] -translate-1/2 items-center justify-center">
                  {COLLAPSED_ICONS[item.href] ? (
                    <Image src={COLLAPSED_ICONS[item.href]} alt="" width={30} height={30} unoptimized
                      className="size-full object-contain brightness-150" />
                  ) : (
                    <span className="text-xs font-bold tracking-tight text-sidebar-text-active">{item.compactLabel}</span>
                  )}
                </span>
                {isActive && <span aria-hidden="true" className="sidebar-label ml-auto size-2 shrink-0 rounded-full bg-sidebar-text-active" />}
              </Link>
              </Fragment>
            );
          })}
        </nav>

        {/* Bottom section */}
        <div style={{ borderTop: "1px solid #163A50" }}>
          {/* Help */}
          <div className="px-2.5 pt-2 pb-0.5">
            <button
              onClick={() => window.dispatchEvent(new CustomEvent("careflow:open-help"))}
              type="button"
              className="sidebar-footer-link flex h-10 w-full items-center gap-3 rounded-xl px-3 transition-colors text-sidebar-text hover:bg-sidebar-hover hover:text-white"
              title="Trợ giúp & Phím tắt"
            >
              <svg
                className="w-[18px] h-[18px] flex-shrink-0"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.8}
                  d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
              <span className="sidebar-label truncate text-xs font-medium">Trợ giúp</span>
            </button>
          </div>

          {/* Settings */}
          <div className="px-2.5 pb-2">
            <button
              onClick={() => window.dispatchEvent(new CustomEvent("careflow:open-settings"))}
              type="button"
              className="sidebar-footer-link flex h-10 w-full items-center gap-3 rounded-xl px-3 transition-colors text-sidebar-text hover:bg-sidebar-hover hover:text-white"
              title="Cài đặt"
            >
              <svg
                className="w-[18px] h-[18px] flex-shrink-0"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.8}
                  d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
                />
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.8}
                  d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                />
              </svg>
              <span className="sidebar-label truncate text-xs font-medium">Cài đặt</span>
            </button>
          </div>

          {/* User info */}
          <div className="px-2.5 pb-3 pt-2" style={{ borderTop: "1px solid #163A50" }}>
            <div
              className="flex items-center gap-3 rounded-xl px-1.5 py-2"
            >
              {/* Avatar with online dot */}
              <div className="relative flex-shrink-0">
                <DefaultAvatar size={32} />
                <span
                  className="absolute bottom-0 right-0 block h-2.5 w-2.5 rounded-full border-2"
                  style={{ background: "#1B7F4B", borderColor: "#0B2534" }}
                />
              </div>

              <div className="sidebar-label min-w-0 flex-1">
                <p className="truncate text-xs font-semibold text-white">
                  {user?.fullName || user?.username || user?.email || "Tài khoản"}
                </p>
                <p className="truncate text-[10px] text-sidebar-text-active/75">
                  {user?.department || user?.role || ""}
                </p>
              </div>

              <button
                type="button"
                onClick={logout}
                title="Đăng xuất"
                aria-label="Đăng xuất"
                className="sidebar-label shrink-0 rounded-lg p-1.5 text-sidebar-text transition-colors hover:bg-danger/20 hover:text-danger-light"
              >
                <svg aria-hidden="true" className="size-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                </svg>
              </button>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
