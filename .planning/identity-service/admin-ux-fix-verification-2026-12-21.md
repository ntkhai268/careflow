# Kiểm chứng sửa UX quản trị — 21/12/2026

## Phạm vi

Nhánh `vi/fix/admin`, HEAD `f6b5501`. Chỉ sửa UI Doctor Web và hướng dẫn; không đổi backend, schema, dữ liệu, quyền hoặc policy passkey. Báo cáo audit trước sửa và evidence của nó được giữ nguyên. Không stage, commit, push hay deploy.

Đã bổ sung nhóm điều hướng và lối tắt tổng quan; lọc vai trò/trạng thái tài khoản; trạng thái readiness cùng bước tiếp theo theo hồ sơ; dialog Facility có nhãn và focus/Escape; thu hồi quyền bàn giao với lý do riêng; luồng nguồn lâm sàng có xác nhận, thông báo và trạng thái Việt hóa; bảo vệ nháp lịch/bảng giá và preview trước khi ghi.

## Kết quả

- `npm run build` trong `frontend/doctor-web`: đạt với Next.js 16.4.6.
- `node --test --test-concurrency=1 tests/admin-accounts.e2e.test.mjs tests/handover-ux.e2e.test.mjs tests/admin-accounts-ux.e2e.test.mjs tests/admin-configuration-ux.e2e.test.mjs tests/admin-actions-ux.e2e.test.mjs tests/admin-navigation-ux.e2e.test.mjs`: **36/36 đạt**, production UI, API giả lập trong trình duyệt.
- `git diff --check`: đạt.
- ESLint nhóm tệp: còn 6 lỗi `react-hooks/set-state-in-effect` ở các trang tài khoản, handover, schedule, services và ClinicalSources. Implementer đã so sánh với HEAD và xác nhận các lỗi đó đã tồn tại trước diff; chưa sửa ngoài phạm vi.
- GitNexus `detect-changes --scope all --repo .`: lần cuối sau index refresh có 64 file workspace, 322 symbols, 14 execution flows, risk `high`; kết quả đầy đủ, không có `partial`/`truncated` flag. Phạm vi đếm gồm cả một số tệp local chưa stage/untracked ngoài commit. Các flow AdminAccounts/API xác thực và lịch được nêu; cần review trước PR/merge. `analyze --index-only` cảnh báo graph chỉ lập được 837 flow và bỏ 2.283/2.483 entry-point candidates do budget/branching, nên graph không bao phủ mọi luồng.

## Giới hạn

E2E chặn API bằng fixture, không xác nhận ghi DB thật, gửi email/passkey hoặc chạy trên server triển khai. Chưa nghiệm thu đầy đủ 11 trang admin với backend live. Hook cảnh báo rời trang chưa bao phủ Back/Forward SPA trong mọi trình duyệt. Lỗi lint baseline vẫn còn. Chưa chạy lại backend do diff không có runtime/backend thay đổi.

## Hướng dẫn

Đã cập nhật `huong-dan-su-dung/07-ban-giao-ca-kham.md`, `14-tep-thiet-bi-va-bang-gia.md`, `17-tai-khoan-va-quan-tri-r1.md`, `19-tiep-nhan-lich-va-hang-doi-r2.md`, `24-tro-ly-lam-sang-r6.md` và `CHANGELOG.md`.
