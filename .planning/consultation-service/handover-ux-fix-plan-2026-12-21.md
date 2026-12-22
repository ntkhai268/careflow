# Sửa UX bàn giao — 21/12/2026

Phạm vi được duyệt: sáu phát hiện trong `handover-ux-review-2026-12-21.md`, nhánh `vi/fix/admin`. Không thay API, schema, quyền hoặc lưu SBAR vào trình duyệt. Không stage/commit/push.

1. Viết kiểm thử Chrome tái hiện đổi ca giữ SBAR, lỗi quyết định ngoài dialog, vị trí yêu cầu chờ, cảnh báo rời trang, picker và lịch sử; chạy trên UI hiện tại để xác nhận thất bại.
2. Sửa trang bàn giao và picker dùng chung. Đổi ca có nội dung dùng hộp xác nhận; nội dung chỉ xóa sau đồng ý. Yêu cầu chờ lên đầu, form gửi thu gọn, lịch sử có lọc và chi tiết đóng. Lỗi quyết định ở dialog kèm đúng bệnh nhân. Cảnh báo reload/đóng tab và liên kết rời trang; không lưu nháp.
3. Chạy lại kiểm thử mới và admin, lint, build, kiểm tra diff/graph; cập nhật hướng dẫn07, CHANGELOG và SESSION_HANDOVER.

## Phân tích trước sửa

Repo/workspace: careflow `/projects/careflow`, index HEAD `f6b5501`. Pull main: Already up to date. CLI GitNexus1.6.12 dùng thay MCP storage42/40.

Impact HandoversPage, submit, confirmDecision, HandoverPicker: UNKNOWN, không phân giải được JSX. Đối chiếu source: trang được Sidebar và trang consultation liên kết; submit/confirmDecision gắn onSubmit tương ứng. Picker hiện dùng ở 11 file khác: admin, checkin, FollowUpFields và ClinicalSources. Vì vậy kiểm thử hồi quy admin sau thay đổi; không coi zero caller là không ảnh hưởng. Không đổi props picker.

## Tiến độ

- Đã đọc bàn giao, duyệt yêu cầu, phân tích impact và đối chiếu JSX.

- Hoàn thành sáu sửa trên HandoversPage và HandoverPicker. Không đổi contract API hoặc props picker.
- TDD: trước sửa, 7/7 ca UI mới thất bại đúng hành vi; sau sửa 7/7 đạt. Thêm kiểm tra lỗi gửi giữ nháp, gửi thành công không hỏi reload, reject/cancel và 4 kiểm tra admin: **14/14 đạt** ở lần chạy cuối (10 bàn giao +4admin).
- Review độc lập không còn Important/Critical. Minor form tự đóng khi Tải lại được sửa trong phạm vi form thu gọn: state giữ trạng thái mở. Assertion trạng thái mở và liên kết ARIA listbox được quan sát thất bại trước, sau bổ sung đạt cùng bộ14 ca.
- `npm run build` Next16.4.6 đạt, TypeScript đạt. ESLint picker + hai test + facility đạt, không warning. Trang handover còn lỗi có sẵn `react-hooks/set-state-in-effect` ở effect gọi load; chạy trên bản HEAD độc lập cũng cùng lỗi. Không sửa initialization ngoài phạm vi.
- GitNexus detect_changes scopeall với limit500 trả đủ20symbol/8trackedfile/7process, HIGH; khôngpartial/truncated. HIGH gồm diffadmin có sẵn, cácprocess được phân giải làAdminAccountsPage→Execute/Request/Base64/Bytes/LoadKeys/GetSessionEpoch/GetAccessToken. Không suy ra auth đã bị thay đổi. Các test/evidence/plan untracked không được gitdiff phân tích; chưastage.
- Giới hạn: APIfixture toàn bộ, không ghi DB hoặc gọi backend thật. Chưa phát hành. Guard kiểm reload và link thông thường; Back/Forward SPA chưa nghiệmthu/bảo vệ. Không lưu SBAR vào storage. Lỗi401 điều hướng nhanh của bộ local hôm trước giữ nguyên ngoài phạm vi.
- Hướng dẫn07 và CHANGELOG đã cập nhật luồng mới. Audit trước sửa giữ nguyên. Bằng chứng mới ở `evidence/handover-ux-fix-20261221/`.
