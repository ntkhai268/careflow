"use client";

import { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import Sidebar from "@/components/layout/Sidebar";
import Topbar from "@/components/layout/Topbar";
import LoadingSpinner from "@/components/ui/LoadingSpinner";
import AiAssistantWidget from "@/components/AiAssistantWidget";
import AccessDenied from "@/components/AccessDenied";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, isAuthenticated, isLoading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [isMobileOpen, setIsMobileOpen] = useState(false);

  useEffect(() => {
    const restoreMotion = () => {
      document.documentElement.toggleAttribute(
        "data-reduce-motion",
        localStorage.getItem("careflow_reduced_motion") === "true"
      );
    };
    restoreMotion();
    window.addEventListener("storage", restoreMotion);
    return () => window.removeEventListener("storage", restoreMotion);
  }, []);

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isAuthenticated, isLoading, router]);

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.altKey || e.ctrlKey) {
        if (e.key === "1") {
          e.preventDefault();
          router.push("/dashboard/general");
        } else if (e.key === "2") {
          e.preventDefault();
          router.push("/dashboard/queue");
        } else if (e.key === "3") {
          e.preventDefault();
          router.push("/dashboard/prescriptions");
        }
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [router]);

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center bg-[#F5F8FA]">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (!isAuthenticated) return null;

  const userRole = user?.role?.toUpperCase() || "";
  const isAdmin = userRole.includes("ADMIN");
  const isLabTech = userRole.includes("LAB");
  const isStaff = userRole.includes("STAFF");
  const isDoctor = userRole.includes("DOCTOR");

  let isAuthorized = true;
  let requiredRoleLabel = "";

  if (pathname.startsWith("/admin") && !isAdmin) {
    isAuthorized = false;
    requiredRoleLabel = "Quản trị viên (ADMIN)";
  } else if (pathname.startsWith("/lab") && !isLabTech) {
    isAuthorized = false;
    requiredRoleLabel = "Kỹ thuật viên Cận lâm sàng (LAB_TECHNICIAN)";
  } else if (pathname.startsWith("/staff") && !isStaff) {
    isAuthorized = false;
    requiredRoleLabel = "Nhân viên Tiếp nhận & Dược (STAFF)";
  } else if (
    (pathname.startsWith("/dashboard") || pathname.startsWith("/consultation")) &&
    !isDoctor &&
    !(pathname === "/dashboard/general" && (isStaff || isLabTech || isAdmin))
  ) {
    isAuthorized = false;
    requiredRoleLabel = "Bác sĩ khám bệnh (DOCTOR)";
  }

  const isConsultation = pathname.startsWith("/consultation/");

  return (
    <div className="flex h-dvh overflow-hidden bg-[#F5F8FA]">
      <Sidebar
        isCollapsed={isCollapsed}
        onToggleCollapse={() => setIsCollapsed((collapsed) => !collapsed)}
        isMobileOpen={isMobileOpen}
        onCloseMobile={() => setIsMobileOpen(false)}
      />
      <div
        className={`careflow-workspace relative flex min-w-0 flex-1 flex-col overflow-hidden ml-0 ${
          isCollapsed ? "md:ml-16" : "md:ml-64"
        }`}
      >
        {/* Subtle decorative grid — Ocean Medical Blue tinted lines (24px x 24px) */}
        {!isConsultation && <div className="absolute inset-0 bg-[linear-gradient(to_right,#0277A809_1px,transparent_1px),linear-gradient(to_bottom,#0277A809_1px,transparent_1px)] bg-[size:24px_24px] pointer-events-none" />}

        <Topbar onToggleMobile={() => setIsMobileOpen((prev) => !prev)} />
        <main className={`relative z-10 min-h-0 flex-1 overflow-y-auto overscroll-y-contain p-3 sm:p-6 ${isConsultation ? "[scrollbar-gutter:stable]" : "pb-24 sm:pb-24"}`}>
          {isAuthorized ? (
            children
          ) : (
            <AccessDenied requiredRoleLabel={requiredRoleLabel} />
          )}
        </main>

        {/* Floating AI Assistant Widget */}
        {isConsultation ? <div id="consultation-actions" className="relative z-20 shrink-0" /> : <AiAssistantWidget />}
      </div>
    </div>
  );
}
