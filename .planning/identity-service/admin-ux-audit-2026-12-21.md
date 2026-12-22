# Rà soát quản trị — 21/12/2026

Nhánh `vi/fix/admin`, HEAD `f6b5501` kèm các thay đổi chưa commit từ lượt admin/bàn giao trước. Lượt này chỉ kiểm thử, viết harness, báo cáo và cập nhật hướng dẫn; **không sửa source runtime, stage, commit, push hoặc triển khai**.

## Kết quả

- Đã mở đủ **11 trang admin** trên UI Next.js local; **33 lượt chặn route** cho DOCTOR, STAFF, LAB_TECHNICIAN hiện trang403.
- **32 nhóm audit UI hoàn thành**, thêm **4/4 kiểm thử hồi quy admin đạt**. Có **8 phát hiện UX**, không có JS exception trong các lượt nghiệm thu. “Hoàn thành audit” không có nghĩa là UX không còn lỗi: harness có các assertion để tái hiện bất tiện và lưu bằng chứng.
- Backend: **641 ca đạt, 0 thất bại, 16 bỏ qua**, trên112suite có trong hai lượt Maven được đối chiếu theo từng testcase. PostgreSQL16 riêng `careflow-admin-audit-db`, loopback15432; không truy cập DB remote hoặc reset các container/DB trước đó.
- UI chặn toàn bộ API bằng fixture tổng hợp. PostgreSQL được gọi thật trong các integration test backend, nhưng **không phải E2E trình duyệt→Gateway→dịch vụ→DB cho toàn bộ chức năng**. Các quyền/lưu trữ/xung đột được xác nhận bằng các test backend, không suy từ phản hồi fixture.

## Phạm vi chức năng

| Trang | Đã kiểm tra | Giới hạn |
|---|---|---|
| `/admin` | Tải khoa/phòng/bác sĩ; lỗi một nguồn không sinh số0 giả; nút thử lại | Chưa thử tải lớn |
| `/admin/accounts` | Tạo bác sĩ/phân công từ bộ hồi quy; tìm; khóa có xác nhận; tự bảo vệ tài khoản đang dùng; nhãn tài khoản vô hiệu hóa; lỗi passkey giữ form | Chưa nghiệm thu mọi tổ hợp vai trò/phòng bằng browser với DB thật |
| `/admin/security` | Cấp/khôi phục passkey, căn cứ danh tính, checkbox, mã mô phỏng hiện một lần, lỗi403 trong dialog | Không gửi email thật hoặc dùng thiết bị passkey vật lý |
| `/admin/identity` | Mở dữ liệu tổng hợp, yêu cầu đủ ba kiểm tra và mã đối chiếu, xác nhận/xóa chi tiết; backend kiểm từ chối, hết hạn, đồng thời | Không dùng giấy tờ/người thật |
| `/admin/facility` | Tạo khoa, phòng; sửa hồ sơ/lọc phòng theo khoa từ bộ hồi quy; giữ form khi lỗi; kiểm nhãn nhập và dialog | Không suy thành đã thử mọi thao tác danh mục có trong API |
| `/admin/services` | Công bố giá mới kèm expectedVersion; lỗi409 giữ dữ liệu; form bị reset khi bấm Thêm lần nữa; backend kiểm phiên bản tương lai và xung đột | Không kiểm thanh toán thật |
| `/admin/schedule` | Lưu lịch, hàng đợi, khu vực check-in; đổi khoa/phòng; tái hiện mất lịch chưa lưu | Chưa thử GPS thật hoặc kiểm các thay đổi lịch qua ứng dụng bệnh nhân |
| `/admin/handovers` | Cấp/thu hồi quyền, chặn thiếu lý do, tái hiện dùng nhầm lý do giữa hai thao tác | ADMIN không nhận ca hoặc ký thay bác sĩ |
| `/admin/analytics` | Lọc khoa/phòng, cảnh báo DEMO, đối soát, dựng lại; backend tính báo cáo/quyền/DB | Không kiểm lưu lượng sự kiện thật hoặc dữ liệu báo cáo bệnh viện |
| `/admin/ai-sources` | Import nguồn, giữ form khi lỗi, ngừng dùng; ADMIN không thấy nút rà soát chuyên môn; backend kiểm lưu nguồn/duyệt/ngừng dùng và duyệt đồng thời | Không đánh giá nội dung chuyên môn hoặc gọi embedding/LLM thật |
| `/admin/rag-eval` | Tải báo cáo rỗng,4tab, lỗi503 và nút tải lại; xuất JSON; runner gửi đúng case/profile/generate_answer và phục hồi sau503 bằng API fixture | Không chạy judge/benchmark hoặc xác nhận chất lượng câu trả lời thực tế |

## Phát hiện tái hiện được

| Ưu tiên | Mã | Hiện tại / bằng chứng | Can thiệp đề xuất |
|---|---|---|---|
| P1 | DRAFT-SCHEDULE | Sửa sức chứa8→9, đổi sang phòng khác, trở lại dữ liệu8;0 cảnh báo. Effect theo room thay toàn bộ schedule/policy. | Báo “Chưa lưu”; hỏi giữ/bỏ trước đổi khoa, phòng hoặc rời trang. Không tự lưu cấu hình nhạy cảm. |
| P1 | DRAFT-SERVICE | Đang nhập tên dịch vụ, bấm **Thêm dịch vụ** lần nữa: tên bị xóa,0 cảnh báo. | Giữ form hiện tại hoặc xác nhận bỏ thay đổi; cảnh báo trước rời trang. |
| P1 | REVOKE-CONTEXT | Thu hồi yêu cầu nhập lý do vào form cấp quyền phía trên. Nhập lý do cấp cho người khác rồi bấm thu hồi: POST ngay với chính lý do đó, không xác nhận mục tiêu. Thông báo còn nói ô “bên dưới” dù nằm phía trên danh sách. | Dialog thu hồi riêng có tên bác sĩ, khoa/phòng, lý do bắt buộc và nút xác nhận. |
| P1 | RETIRE-CONFIRM | Bấm **Ngừng dùng nguồn** gửi POST ngay; trạng thái chuyển RETIRED, không có bước xác nhận. | Xác nhận đúng tên/phiên bản nguồn và ảnh hưởng trước ngừng dùng. |
| P2 | SOURCE-DRAFT | Import thành công nhưng giữ tên/nội dung và không có thông báo thành công; dễ tưởng chưa lưu và gửi tiếp. Cấp quyền bàn giao cũng không có thông báo thành công trong lượt quan sát. | Thông báo kết quả, liên kết tới bản vừa tạo; xóa form sau thành công hoặc có nút tạo bản tiếp theo rõ ràng. |
| P2 | FACILITY-LABELS | Form khoa có3control không liên kết nhãn;0role dialog. `getByLabel` không thể định danh theo nhãn hiển thị. | `htmlFor/id`, tên dialog, focus khi mở/đóng, Escape và bàn phím. |
| P2 | DISABLED-LABEL | Hàng **Vô hiệu hóa** vẫn có nút **Mở khóa**. | Phân biệt Khóa/Mở khóa với Vô hiệu hóa/Khôi phục; mô tả hệ quả thu hồi phiên. |
| P2 | MOBILE-HEADER | Mobile390×900: bảng bắt đầuY869, thao tác phân công đầu tiênY966. Trang không tràn ngang toàn tài liệu nhưng bảng rộng khoảng515px phải cuộn ngang. | Thu gọn hướng dẫn3bước trên mobile; đưa tìm kiếm/danh sách lên sớm, cân nhắc thẻ tài khoản hoặc cố định cột thao tác. |

Các vị trí liên quan: `admin/schedule/page.tsx` effect theo room; `admin/services/page.tsx` nút Thêm; `admin/handovers/page.tsx` revoke và reason; `ClinicalSources.tsx` run/form/retire; `admin/facility/page.tsx` các modal; `admin/accounts/page.tsx` header và nút theo trạng thái. Không chỉnh các vị trí này trong lượt audit.

## Đề xuất chưa phải lỗi đã tái hiện

- Tài khoản: bộ lọc vai trò/trạng thái và tóm tắt “chưa phân công/chưa có passkey/sẵn sàng”; hành động tiếp tục bước còn thiếu ngay theo từng tài khoản. Hướng dẫn3bước đang có ích nhưng chưa thay thế trạng thái tiến độ theo người.
- Điều hướng: nhóm mục theo Nhân sự, Cơ sở, Vận hành và AI; bảng giá hiện đi qua Cơ sở. Tổng quan nên có liên kết tới các việc còn dở, không chỉ số danh mục.
- Lịch/giá: hiển thị thay đổi trước→sau và thời điểm hiệu lực trước lưu; có thông báo409 hướng dẫn tải lại/đối chiếu, tránh người dùng gửi lại cùng phiên bản.
- Thuật ngữ: Việt hóa trạng thái nguồn DRAFT/RETIRED; giữ thuật ngữ chuyên sâu RAG ở khu vực riêng để admin cơ bản không phải đi qua chúng.

Đây là các đề xuất thiết kế, chưa được user duyệt triển khai; không coi là tính năng hiện có.

## Kiểm chứng backend

| Module | Đạt | Bỏ qua |
|---|---:|---:|
| Common | 53 | 0 |
| Identity | 169 | 14 |
| Appointment | 99 | 0 |
| Queue | 123 | 0 |
| Analytics | 30 | 0 |
| Consultation | 114 | 2 |
| Directory | 41 | 0 |
| AI,3suite chọn lọc | 12 | 0 |
| **Tổng** | **641** | **16** |

Lượt nền: `mvn -B -pl careflow-identity-service,careflow-hospital-directory-service,careflow-appointment-service,careflow-queue-service,careflow-consultation-service,careflow-analytics-service -am test` với các biến testDB riêng R1/R2/R5/PHASE1 được bật. Kết quả645test:601đạt,44skip. Sau đó chọn thêm AccountLifecyclePostgresTest và DocumentIdentityPostgresTest:28test trước đóskip nay đạt; chọn ClinicalPostgresTest, AiAccessTest, AiControllerSecurityTest:12testAI đạt. Không cộng trùng28bài đó vào tổng số ca.

Các suite quan trọng: StaffAdministrationPostgresTest14, RoomSchedulingPostgresTest12, AnalyticsPostgresTest14, ClinicalHandoverTest34; Directory kiểm phân công, ID hồ sơ và catalog version/authority. Bổ sung28test Identity kiểm khôi phục passkey nhân viên, step-up, thay đổi trạng thái/quyền, xác nhận giấy tờ và xóa chi tiết sau đối chiếu. Các test AI dùng nguồn tổng hợp và dependency mô phỏng, không gọi provider bên ngoài.

16skip còn lại: BiometricDevicePostgresTest5, PasswordRecoveryPostgresTest7, PushSessionPostgresTest2, ConsultationOutboxPostgresTest2. Chưa bật RECOVERY_TEST_JDBC/R4_DB_TESTS/R3_DB_TESTS; không tính chúng là đạt.

Các lượt khởi tạo đầu gặp thiếu DB riêng của testR2 Identity/Consultation; bổ sung đúng DB riêng và chạy lại reactor thành công. Các lỗi selector ban đầu của harness (nhãn403, dấu+ trong nút, nhiều rolealert, nút Thử tải lại) được sửa và kiểm lại; không ghi thành lỗi sản phẩm. File `backend-results.json` chỉ lưu kết quả/tên testcase, không copy XML chứa environment, log private, mật khẩu hoặc khóa.

## Bằng chứng và lặp lại

`evidence/admin-ux-audit-20261221/`: harness, ui-results.json, backend-results.json, admin-regression.tap, ảnh và manifestSHA256. Harness mặc định ghi `/tmp/careflow-admin-ux-audit`; dùng `E2E_WEB_URL`, `ADMIN_AUDIT_OUTPUT` và `ADMIN_AUDIT_FILTER` để đổi nơi chạy/lọc nhóm. Nó không dùng thông tin tài khoản thật, ghi DB hoặc chứng nhận quyền server từ fixture.

Chạy đầy đủ harness hiện tại có32nhóm;4testadmin cũ chạy bằng Node test runner. Cách thao tác người dùng tập trung ở `huong-dan-su-dung/17-tai-khoan-va-quan-tri-r1.md`, không sao chép thêm hướng dẫn trong báo cáo này.

GitNexus: bind careflow `/projects/careflow`, indexf6b5501. Query admin/schedule/security/identity/analytics/AI và contextAdminSecurityPage/AdminSchedulePage; index không thấy JSX như cạnh gọi hàm nên không suy zero là không dùng. Guide17 impactMEDIUM, handoverdocLOW trước cập nhật tài liệu. Không sửa hàm runtime nên không có impact gate cho thay đổi code sản phẩm trong lượt này.

Graph cuối scopeall:23symbols/8trackedfiles/7flows, HIGH, khôngpartial/truncated; gồm các thay đổi runtime admin/handover đã có từ trước. Các file harness/report/evidence untracked chưa nằm trong phân tích gitdiff. Đã dừng web3100 và đúng containerDBaudit, giữ dữ liệu riêng.
