# 17 — Tài khoản và quản trị R1

[Quay về mục lục](README.md) · [Passkey và tài khoản mobile](16-bao-mat-dot-2.md) · [Định danh local](15-doc-giay-to-va-doi-chieu.md)

Mốc 20/10/2026: backend/web từ worktree `security-integration`, nền `5a8c6e5` kèm thay đổi chưa commit. Native vẫn là bản16 từ `patient-mobile-ios-login`; đợt này không thay mã native. Phạm vi và bằng chứng xem [biên bản R1](../.planning/identity-service/r1-verification-2026-10-20.md). Môi trường này là máy chủ test trên Mac, không phải production hoặc DB remote. Chưa đóng nghiệm thu Face ID/camera/giấy tờ thật trên iPhone.

## Các chức năng

Mốc rà soát21/12/2026 trên `vi/fix/admin`: đã mở11trang quản trị và thử các thao tác chính bằng Chrome với API fixture; backend được kiểm thử riêng trên PostgreSQL local. Không phải nghiệm thu E2E đầy đủ của11trang trên hệ thống triển khai. [Báo cáo và giới hạn](../.planning/identity-service/admin-ux-audit-2026-12-21.md).

| Khu vực | Đường dẫn | Công việc |
|---|---|---|
| Tổng quan | `/admin` | Xem số lượng và danh mục khoa/phòng/bác sĩ |
| Tài khoản | `/admin/accounts` | Tạo nhân viên, phân công, khóa/mở khóa/vô hiệu hóa |
| Bảo mật | `/admin/security` | Cấp hoặc khôi phục passkey sau kiểm tra danh tính nhân viên; xem tình trạng email |
| Đối chiếu | `/admin/identity` | Kiểm tra giấy tờ gốc của bệnh nhân tại quầy; xác nhận hoặc từ chối yêu cầu |
| Cơ sở | `/admin/facility` | Quản lý khoa, phòng và hồ sơ/phân công bác sĩ |
| Bảng giá | `/admin/services` | Tạo dịch vụ, công bố phiên bản giá và thời điểm hiệu lực; mở qua liên kết trong Cơ sở |
| Lịch phòng | `/admin/schedule` | Khung giờ, sức chứa, ngoại lệ, chính sách hàng đợi và khu vực check-in |
| Quyền bàn giao | `/admin/handovers` | Cấp/thu hồi điều phối chuyên môn; ADMIN không nhận ca thay bác sĩ |
| Thống kê | `/admin/analytics` | Lọc lượt khám theo thời gian/khoa/phòng, đối soát và dựng lại báo cáo |
| Nguồn AI | `/admin/ai-sources` | Nhập phiên bản hướng dẫn, ngừng dùng nguồn; bác sĩ thực hiện rà soát chuyên môn |
| Đánh giá RAG | `/admin/rag-eval` | Xem/xuất báo cáo và chạy ca kiểm định khi dịch vụ sẵn sàng |

## Luồng quản trị đã cải thiện

Trên nhánh `vi/fix/admin` (mã nguồn chưa phát hành), trang quản trị có nhóm điều hướng **Nhân sự / Cơ sở / Vận hành / AI** và các lối tắt ở tổng quan. Trang tài khoản hỗ trợ lọc vai trò/trạng thái, xem phân công và bước tiếp theo cho từng tài khoản. **Sẵn sàng** chỉ có nghĩa là hồ sơ có thể dùng theo điều kiện cấu hình hiện tại; chưa thay thế việc thử đăng nhập.

Khi tạo hoặc sửa cấu hình lịch phòng/bảng giá, thao tác lưu mở bảng xem lại trước khi ghi. Chọn **Xác nhận** để công bố; **Quay lại** tiếp tục sửa. Lỗi xung đột 409 giữ bản nháp để xem lại. Điều hướng khỏi biểu mẫu chưa lưu sẽ hỏi trước khi bỏ; hộp thoại trình duyệt áp dụng cho liên kết cùng ứng dụng và tải lại, chưa chặn nút Back/Forward của SPA trong mọi trình duyệt.

Thu hồi quyền bàn giao có lý do riêng trong dialog. Ngừng dùng nguồn có bước xác nhận và giữ lỗi ngay trong dialog; nhập nguồn thành công sẽ xóa form và dẫn tới phiên bản vừa tạo. Trạng thái nguồn từ API được hiển thị bằng tiếng Việt. Bác sĩ vẫn là người rà soát chuyên môn.

Để lặp lại các kiểm tra giao diện bằng API fixture, chạy Doctor Web production trên cổng3100 rồi từ `frontend/doctor-web` dùng `node --test --test-concurrency=1 tests/admin-accounts.e2e.test.mjs tests/handover-ux.e2e.test.mjs tests/admin-accounts-ux.e2e.test.mjs tests/admin-configuration-ux.e2e.test.mjs tests/admin-actions-ux.e2e.test.mjs tests/admin-navigation-ux.e2e.test.mjs`. Fixture không ghi DB thật, không gửi email/passkey và không nghiệm thu môi trường triển khai.

## Tạo tài khoản nội bộ và tiếp tục phần còn dở

Điều kiện: ADMIN đã có passkey hợp lệ; khoa/phòng đang hoạt động có sẵn trong danh mục. Tài khoản demo chỉ xem tại [trang01](01-tai-khoan-va-du-lieu.md). Phiên mật khẩu demo không đủ quyền tạo/khóa/đổi vai trò/cấp passkey.

1. Đăng nhập bằng passkey tại `/login/methods`. Trước thao tác quản trị nhạy cảm, lần xác thực passkey phải còn trong5 phút; quá hạn thì đăng nhập lại.
2. Vào **Quản lý Tài khoản**, `/admin/accounts` ([web test trên Mac](http://localhost:5173/admin/accounts)). Danh sách lấy từ Identity, gồm email, trạng thái, số passkey và phân công. Tìm theo tên tài khoản, họ tên hoặc email; dùng phân trang khi có hơn25 kết quả.
3. Chọn **Thêm tài khoản**, nhập họ tên, tên tài khoản, email và chọn vai trò có sẵn. Tên tài khoản gồm3–50 ký tự chữ Latin/số/`._-`. Không có mật khẩu tạm. Không dùng form này để đăng ký bệnh nhân.
4. Chọn **Tạo tài khoản**. Chỉ khi Identity xác nhận lưu mới hiện thành công. Nếu chưa nhận được phản hồi, giữ form và thử lại cùng thông tin; hệ thống chống tạo trùng. Nếu sửa thông tin sau một yêu cầu đã được lưu, tìm tài khoản trước hoặc đóng rồi bắt đầu yêu cầu mới.
5. Bác sĩ/nhân viên được mở tiếp hộp phân công. Chọn khoa và phòng từ danh sách tìm kiếm API; không nhập UUID hay phòng ngoài danh mục. Bác sĩ chọn phòng khám; STAFF chọn phòng tiếp nhận/pharmacy; LAB_TECHNICIAN chọn LAB/IMAGING. Chứng chỉ bác sĩ nhập khi có thông tin phù hợp.
6. Chọn **Lưu phân công**. Nếu Directory lỗi, tài khoản Identity vẫn tồn tại. Chọn **Để sau**, tải lại danh mục và bấm **Phân công** trên đúng tài khoản để tiếp tục. Hồ sơ bác sĩ đã có được cập nhật theo profile ID; liên kết người dùng luôn dùng Identity user ID.
7. Tải lại trang: tài khoản, trạng thái và phân công vẫn còn. **Chưa có passkey** và **Cần phân công** là hai điều kiện riêng; hoàn tất một bước không tự hoàn tất bước kia. Khi tải Directory lỗi, màn hình báo chưa xác định phân công, không kết luận nhân viên chưa được phân công.
8. Mở **Cấp / khôi phục passkey** tại `/admin/security`; tiếp tục quy trình hai kênh ở [trang16](16-bao-mat-dot-2.md#cấp-passkey-nhân-viên-lần-đầu). Nhân viên hoàn tất tại `/staff-enrollment`, sau đó đăng nhập bằng passkey và kiểm tra đúng vai trò/phòng. Không gửi mã kích hoạt cùng kênh email chứa mã cấp quyền.

Nếu hiện403 cần passkey mới: giữ thông tin đã nhập riêng trên máy hoặc tìm lại tài khoản sau khi đăng nhập lại. Không đổi cấu hình để cho phép mật khẩu quản trị vượt bước xác thực. Tài khoản tạo từ form mới luôn yêu cầu passkey, kể cả môi trường demo còn cho tài khoản nội bộ cũ đăng nhập mật khẩu.

## Tài khoản và hồ sơ

Bản sửa tại nhánh `vi/fix/admin` ngày 20/12/2026, chưa triển khai server: `/admin/accounts` hiển thị ba bước **Tạo tài khoản → Phân công → Cấp passkey** và điều kiện passkey quản trị. Tạo xong tài khoản chưa đồng nghĩa nhân viên đăng nhập được. Đăng nhập mật khẩu demo có thể xem tài khoản nhưng không tạo/khóa/mở khóa theo policy hiện tại. Nếu ADMIN chưa có passkey, cần quy trình cấp lần đầu bởi quản trị viên đã có passkey; xem [trang16](16-bao-mat-dot-2.md#cấp-passkey-nhân-viên-lần-đầu). Không tự cấp bằng form tạo tài khoản.

1. Để thêm bác sĩ từ `/admin/facility`, chọn **Thêm bác sĩ**. Hệ thống đưa về `/admin/accounts`; chọn **Thêm tài khoản**, vai trò **Bác sĩ** và tiếp tục các bước tạo/phân công/cấp passkey ở trên. Không nhập UUID thủ công hoặc dùng số chứng chỉ tự sinh.
2. Để sửa khoa/phòng của bác sĩ đã có, vào `/admin/facility`, tìm đúng hồ sơ rồi chọn **Sửa hồ sơ**. Danh sách quản trị lấy cả hồ sơ đang ngừng hoạt động; sửa hồ sơ không tự kích hoạt tài khoản Identity hoặc hồ sơ bác sĩ.
3. Chọn **Khoa làm việc** đang hoạt động. Khi đổi khoa, lựa chọn phòng cũ được xóa. Mở **Phòng khám gán** và chọn phòng khám đang hoạt động thuộc khoa mới. Phòng xét nghiệm, phòng đã ngừng và phòng khác khoa không nằm trong danh sách này. Nếu khoa chưa có phòng khám hoạt động, thêm phòng trong danh mục trước khi phân công.
4. Chọn **Lưu hồ sơ**. Nếu backend trả lỗi xác minh tài khoản Identity, trùng chứng chỉ hoặc trùng bác sĩ nhận lịch mặc định, đọc thông báo và xử lý đúng điều kiện; việc lọc khoa/phòng không bỏ qua các kiểm tra này. Mỗi phòng chỉ có một bác sĩ nhận lịch mặc định đang hoạt động.
5. Tải lại trang và kiểm tra khoa/phòng đã lưu. Có thể sửa lại về khoa/phòng ban đầu để lặp lại kịch bản. Nếu cập nhật thông tin chuyên môn không cần đổi khoa, giữ nguyên khoa và phòng hiện tại.

Kiểm thử hồi quy UI dùng API giả lập: chạy web tại `http://127.0.0.1:3100`, sau đó trong `frontend/doctor-web` chạy `node --test tests/admin-accounts.e2e.test.mjs`; nếu dùng địa chỉ khác đặt `E2E_WEB_URL` tương ứng.

Ngày 20/12/2026 đã kiểm thêm trên API và PostgreSQL local riêng: tạo bác sĩ qua UI, phân công, cấp passkey, đăng nhập, đổi khoa/phòng rồi tải lại, bàn giao và lưu ghi chú sau khi nhận. Không dùng API giả lập trong lượt này. Bác sĩ mới có một passkey; các thao tác passkey dùng CTAP2 ảo, email đọc từ outbox thử. Chưa nghiệm thu hộp thư thật, khóa vật lý hoặc server. Xem [biên bản và ảnh](../.planning/identity-service/admin-handover-local-verification-2026-12-20.md).

Để chạy lại luồng thật, dùng bộ local tách biệt đã khởi động đủ Identity, Directory, Consultation, Queue và các phụ thuộc; chuẩn bị ADMIN passkey theo [trang16](16-bao-mat-dot-2.md#khởi-tạo-admin-đầu-tiên--thao-tác-vận-hành), rồi tạo tài khoản thử mới theo các bước ở trên. Không lấy các mã cấp khóa/passkey từ bằng chứng hoặc bỏ qua policy. Có quan sát 401 khi tự động điều hướng/tải lại liên tiếp; phạm vi ổn định phiên này chưa nghiệm thu.

## Khóa, mở khóa và vô hiệu hóa

1. Tìm tài khoản theo email/tên, đối chiếu đúng người và vai trò.
2. Chọn **Khóa** hoặc **Vô hiệu hóa**, đọc hộp xác nhận rồi chọn **Xác nhận**. Không được tự khóa hoặc đổi quyền chính tài khoản đang quản trị; máy chủ giữ điều kiện có ADMIN hoạt động với passkey.
3. Tải lại trang và kiểm tra trạng thái lấy từ server. Phiên đã cấp cho tài khoản bị thay đổi trạng thái bị thu hồi; API đang có quyền phải từ chối yêu cầu tiếp theo. Giao diện trên tab cũ có thể còn nội dung đã tải, không đồng nghĩa còn quyền API.
4. Chọn **Mở khóa** khi muốn cho tài khoản hoạt động lại. Phiên/token cũ vẫn không dùng lại được; nhân viên đăng nhập passkey mới. Mở khóa không tự tạo phân công hoặc passkey bị thu hồi.
5. Thử người sai vai trò mở `/admin/accounts`: phải thấy403; API cũng phải từ chối. Không chỉ kiểm tra việc ẩn menu.

Chạy lại bằng một tài khoản tổng hợp khác hoặc tài khoản nội bộ thử riêng. Không khóa tài khoản đang sử dụng để trình diễn, không sửa DB hay cấp quyền giả để làm test đạt. Sau test, khóa/vô hiệu hóa tài khoản thử theo chính sách của môi trường.

## Bệnh sử, dữ liệu thiếu và mất kết nối

- Mở ca khám có quyền. Khi hồ sơ/dị ứng không tải được, có cảnh báo và **Thử lại thông tin hồ sơ**; chưa được coi bệnh nhân không có tiền sử.
- Ở **Tóm tắt lâm sàng**, một trong các nguồn khám/toa/EMR lỗi thì hiện cảnh báo và **Thử lại bệnh sử**. Kết nối lại và bấm thử; chỉ hiển thị kết quả mới sau phản hồi API hợp lệ.
- Tuổi thiếu/sai ngày sinh, giới tính chưa ghi nhận, thời điểm khám thiếu và mã EMR thiếu được thể hiện chưa biết; không thay bằng tuổi35, giờ mẫu hoặc mã EMR tự tạo. Giờ hợp lệ hiển thị theo múi giờ Việt Nam.
- Dashboard quản trị hiển thị trạng thái truy vấn Directory; không dùng nhãn này để khẳng định PostgreSQL hoặc mọi service đều khỏe. Truy vấn lỗi không tự biến thành danh sách rỗng/số0.

Bài kiểm tra lỗi UI dùng phản hồi503 chủ động trong trình duyệt; bước thử lại đã truy vấn service thật. Đây không phải diễn tập service toàn hệ thống mất điện. Lỗi LAB hoặc các nhánh ngoài thay đổi R1 phải đối chiếu riêng theo đợt nghiệp vụ tương ứng.

## Phần cần thao tác trên iPhone

Giữ bản16, kết nối máy chủ test cùng mạng như [trang11](11-cai-app-iphone.md). Thực hiện lần lượt quy trình đăng ký/reset/Face ID/khóa app ở [trang16](16-bao-mat-dot-2.md) và OCR/QR/đối chiếu/hủy ở [trang15](15-doc-giay-to-va-doi-chieu.md). Ghi bản app, thời gian, bước và kết quả; không chụp mã email, token, mật khẩu hoặc thông tin căn cước vào báo cáo.

Các test tự động đạt không thay cho cảm biến Face ID, hộp thoại iOS, camera chụp giấy tờ thật hoặc nhân viên trực tiếp đối chiếu. Không bật lại VNPT và không gửi ảnh ra provider. Passkey Chrome dùng authenticator ảo trong test R1, chưa thay cho nghiệm thu khóa vật lý của nhân viên.

## Khôi phục môi trường test cho operator

Trên Mac này bản sao state/artifact/DB trước V18 ở `~/Library/Developer/CareFlow/r1-20261020/`; baseline nguồn và app16 trước R1 ở thư mục private R0. Chỉ operator đang quản lý stack loopback mới khôi phục: dừng đúng tiến trình thuộc stack, dùng state/artifact và source snapshot tương ứng, giữ khóa outbox/document/caller hiện có, rồi kiểm tra health và đăng nhập theo vai trò. Không dùng `git reset --hard` vì worktree còn các thay đổi trước R1.

V18 là thay đổi cộng thêm; rollback application ưu tiên giữ hai bảng mới để bảo toàn audit. Chỉ restore DB khi đã dừng ghi, có quyết định chấp nhận mất dữ liệu phát sinh sau backup và đã thử restore vào DB tách riêng. Bản backup R1 đã tạo nhưng chưa diễn tập restore; không tự xóa bảng mới hoặc ghi đè DB đang dùng. Rollback web và backend phải cùng phiên bản; không giữ UI gọi endpoint R1 khi chạy backend cũ. Không lấy cấu hình demo/passkey localhost áp dụng thẳng vào production.
