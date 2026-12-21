# Admin UX Implementation Plan

> **For agentic workers:** Use subagent-driven-development for independent tasks; dispatching-parallel-agents for disjoint files. TDD for each behavior. User authorized current workspace `vi/fix/admin`; no worktree, stage, commit, push or deploy.

**Goal:** Sửa8phát hiện và các đề xuất UI/UX trong auditadmin21/12 theo yêu cầu “okay fix all”.
**Architecture:** UI giữ contract/backend/quyền. Ba nhóm sửa file riêng, dùng chung dialogadmin và hook cảnh báo chưa lưu; navigation/tổng quan do root xử lý.
**Tech Stack:** Next16.4.6/React19, TypeScript, Playwright/Chrome, Node test runner.
**Spec:** `.planning/identity-service/admin-ux-audit-2026-12-21.md` và yêu cầu user.

## Global Constraints

- Tiếng Việt; nhãn1–4từ; không dùng native select, dropdown chọn danh mục thật; không lưu nội dung nhạy cảm vào storage.
- GitNexus upstream impact trước sửa hàm; UNKNOWN cần đối chiếu JSX/import. Warn HIGH/CRITICAL trước sửa.
- Không đổi backend/schema/seed hoặc policy passkey/quyền. Giữ diff cũ.
- Kết quả readiness chỉ dựa trạng thái tài khoản/passkey/phân công đã xác minh; danh mục lỗi không coi là sẵn sàng. Tổng tiến độ chỉ trang hiện tại, không giả tổng toàn hệ thống.
- Bảo vệ reload và link nội bộ bằng beforeunload/capture click; không hứa chặn Back/Forward SPA.

## Interfaces

Root tạo `components/ui/AdminDialog.tsx`: props `{open:boolean,title:string,onClose:()=>void,busy?:boolean,children:ReactNode}`; native dialog showModal đóng qua prop; Escape và focus native, busy chặn Escape. Caller tự render form/nút/error.
Root tạo `hooks/useUnsavedChanges.ts`: `useUnsavedChanges(dirty:boolean)` trả `confirmDiscard():boolean`; cảnh báo đồng bộ native window.confirm cho đổi ngữ cảnh, beforeunload/reload và link; không persist. Caller bỏ thay đổi chỉ khi true.
Test helper mới `tests/helpers/admin-fixture.mjs`: export setup(browser,route,options) -> `{page,state,writes,requests,flags,errors,close}`; caller cleanup và assert không pageerror. API fixture chặn tất cả; không gọi DB thật.

## Tasks

- [x] A: Accounts + staff-api + tests/admin-accounts-ux.e2e.test.mjs. Lọc role/status phía server, phân trang, readiness/bước tiếp tục, nhãn khôi phục và mobile.
- [x] B: Schedule + Services + tests/admin-configuration-ux.e2e.test.mjs. Bảo vệ nháp, preview trước ghi, confirm mới gửi, giữ nháp khi 409.
- [x] C: AdminHandovers + ClinicalSources + Facility + tests/admin-actions-ux.e2e.test.mjs. Dialog thu hồi riêng, nguồn có xác nhận/lỗi trong dialog, Facility có nhãn/focus/Escape.
- [x] D: Shared helpers + Sidebar + AdminDashboard + tests/admin-navigation-ux.e2e.test.mjs. Điều hướng nhóm, lối tắt tổng quan, không thêm tổng readiness giả.
- [x] E: Review, build, bộ regression admin/handover, guide và biên bản đã cập nhật. GitNexus all đã chạy; báo cáo risk và lint baseline ghi trong verification report. Audit gốc giữ nguyên.

## Review Focus

- Danh mục thất bại hoặc hồ sơ inactive/phòng sai loại không được báo ready.
- Giữ lọc server/pagination sau thao tác; không dùng filter local cho tổng Identity.
- Hủy dialog hoặc lỗi API không mất nháp và không gửi write.
- Có thể nhập/xác nhận bằng bàn phím, Escape dropdown không vô tình đóng dialog cha.
- Xung đột409 giữ nháp; không tự ghi đè phiên bản; busy không đổi ngữ cảnh khi đang gửi.
