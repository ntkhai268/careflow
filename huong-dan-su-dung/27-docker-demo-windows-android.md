# Demo Docker trên Windows và Android

**Phạm vi:** máy phát triển hiện tại, source `feature/khai/defense-hardening` gồm thay đổi chưa commit, dữ liệu tổng hợp. Đã kiểm tra health các backend, trang đăng nhập web, đăng nhập API và người dùng xác nhận đăng nhập từ Motorola. Worker RAG đã thử embedding/rerank trên GPU và một yêu cầu AI giả qua gateway; chưa nghiệm thu E2E đầy đủ, QR hoặc chất lượng lâm sàng.

## Thông báo Android

Đã thử trên Motorola bằng cách gửi lại thông báo toa thuốc có sẵn. Máy nhận khi app ở nền. Sau 60 giây ở nền, ứng dụng khóa phiên. Chạm thông báo rồi đăng nhập lại bằng cùng tài khoản để xem đúng chứng từ. Bản cập nhật dùng tiêu đề **Toa thuốc**.

Trong hộp thư hoặc từ thông báo Android, lịch khám và lịch tái khám mở chi tiết lịch tương ứng. Phiếu khám, hàng đợi và lượt đọc kết quả mở màn hình hành trình khi có mã lịch khám. Với lượt không có mã lịch, ứng dụng hiển thị dữ liệu của tài nguyên gắn với thông báo. Chỉ định, kết quả xét nghiệm và toa thuốc hiển thị đúng chứng từ được gửi. Trong phần thông báo của từng hành trình, liên kết mở mục tương ứng của lượt khám. Chưa nghiệm thu từng loại trên máy thật.

Trên nhánh `feature/khai/defense-hardening`, hộp thư hoạt động độc lập với Firebase. Để thử thông báo hệ thống trên Android qua USB, dùng dữ liệu demo và điện thoại có Google Play Services, kết nối Internet.

1. Đặt cấu hình Android tại `frontend/patient-mobile/android/app/google-services.json` và thông tin xác thực máy chủ tại `secrets/firebase-service-account.json` của cùng dự án Firebase. Chỉ máy chủ dùng khóa dịch vụ. Không đưa hai tệp vào Git.
2. Khi khởi động demo, thêm `-Firebase` vào lệnh bên dưới. Chạy lại không có cờ này sẽ tắt gửi push. Nếu chỉ thay đổi cấu hình máy chủ thì không cần build lại APK.
3. Từ thư mục gốc, build và cài bản debug cho máy Android duy nhất đang kết nối.

   ```powershell
   Push-Location frontend/patient-mobile
   flutter build apk --debug --dart-define=FIREBASE_ENABLED=true --dart-define=API_BASE_URL=http://127.0.0.1:8080/api --dart-define=WS_BASE_URL=ws://127.0.0.1:8080/ws
   Pop-Location
   adb reverse tcp:8080 tcp:8080
   adb install -r frontend/patient-mobile/build/app/outputs/flutter-apk/app-debug.apk
   ```

4. Đăng nhập, mở **Thông báo → Bật push**, chọn **Cho phép**. Nếu đã từ chối, vào cài đặt thông báo của ứng dụng trên Android. Kiểm tra dòng **Đã đăng ký nhận thông báo**.
5. Đưa app về nền bằng Home, giữ kết nối USB. Tạo sự kiện mới cho đúng bệnh nhân, chẳng hạn gọi số sau check-in. Mong đợi một thông báo CareFlow với nội dung chung. Chạm thông báo, mở khóa nếu cần và kiểm tra đúng lượt khám. Lặp lại khi đang mở app và khi khóa màn hình. Trạng thái SENT chỉ xác nhận Firebase đã nhận yêu cầu. Kiểm tra riêng trên thiết bị. Chưa nghiệm thu mọi loại sự kiện và iOS.

## Khởi động

1. Mở Docker Desktop và chờ Docker sẵn sàng.
2. Trong PowerShell tại thư mục gốc repository, chạy:

   ```powershell
   pwsh -NoProfile -File scripts/start-demo-docker.ps1
   ```

3. Mở `http://localhost:3000` (dùng đúng `localhost` để khớp Origin và cookie phiên). Tài khoản và mật khẩu demo được quản lý tại [trang tài khoản](01-tai-khoan-va-du-lieu.md).
4. Nếu đổi mã nguồn, chạy lại với `-Build`. Lần build đầu có thể mất vài phút. Lệnh mặc định bật RAG GPU, cần image `careflow-demo-rag-inference:local`, cache hai mô hình trong thư mục Hugging Face và khóa AI cục bộ. Dùng `-CoreOnly` để chạy luồng chính khi không dùng RAG.

Lệnh dựa trên cấu hình và khóa cục bộ `local-dev/` của máy này, các container hạ tầng đã có và các bản sao `cfdemo_1213_*`; nó kiểm tra DB tồn tại, không tạo lại hay xóa dữ liệu. Chứng chỉ mTLS riêng được lưu trong `local-dev/secrets/owner-mtls/` và dùng để xác minh quyền sở hữu hồ sơ giữa các service; khi chưa có, lệnh khởi động tạo chúng bằng Python có thư viện `cryptography` và `keytool`. Không chia sẻ các tệp khóa. Các thư mục cấu hình riêng không thuộc bản Git và phải được chuẩn bị lại trên máy khác. Profile demo có thể đặt lại hàng đợi trong **bản sao demo**, do đó không trỏ cấu hình này vào DB chứa dữ liệu cần giữ.

Web chạy Next.js production build để tránh biên dịch từng trang như chế độ dev. Phiên đăng nhập được chuyển tiếp tới gateway qua HTTPS nội bộ; chứng chỉ vòng lặp riêng nằm trong `local-dev/secrets/web-tls/` và được tạo tự động khi khởi động. Sau lần chuyển từ bản dev sang production trên máy này, hãy đăng nhập lại một lần. Bản build đầu tiên với `-Build` có thể mất vài phút; điều hướng sau đó không phải biên dịch lại.

Tab Chẩn đoán tra cứu danh mục ICD-10 tiếng Việt theo Thông tư 06/2026/TT-BYT: nhập mã hoặc tên để tìm, kết quả tối đa 50 mục mỗi lần; mã không dùng làm bệnh chính, chỉ dùng cho tử vong hoặc yêu cầu mã chi tiết hơn bị vô hiệu. Các chỉ báo khác được hiển thị để bác sĩ đối chiếu. Đây là dữ liệu phục vụ demo, chưa nghiệm thu chuyên môn hoặc tự kiểm tra giới tính và quy tắc mã hóa đầy đủ.

Bản web ngày 14/12: câu hỏi AI được giữ sau tra cứu; nút đưa khuyến nghị vào chẩn đoán mở xác nhận và cho xem nội dung trước khi thay thế. Nếu hoàn tất ca thất bại, thông báo lỗi được giữ trên màn hình đến khi đóng hoặc thử lại. Lịch tái khám cạnh toa hiển thị lịch đã tạo từ ca và dẫn đến tab Bệnh sử EMR để hẹn; lịch đã gắn với toa trước đây vẫn giữ trạng thái và nút thử lại khi cần. Đã thấy lịch của ca demo trên giao diện Docker; các thao tác còn lại chưa nghiệm thu E2E.

## Motorola qua USB

1. Bật gỡ lỗi USB trên điện thoại và kết nối vào máy. Nếu Android hỏi, cho phép máy tính gỡ lỗi.
2. Kiểm tra `adb devices -l` thấy thiết bị ở trạng thái `device`. Khi chỉ có một thiết bị, lệnh khởi động trên tự cấu hình `adb reverse tcp:8080 tcp:8080`. Sau khi rút cáp hoặc khởi động lại điện thoại, chạy lại lệnh khởi động hoặc lệnh reverse.
3. APK debug được build với API `http://127.0.0.1:8080/api` và WebSocket `ws://127.0.0.1:8080/ws`; cài cập nhật bằng `adb install -r frontend/patient-mobile/build/app/outputs/flutter-apk/app-debug.apk`.
4. Đăng nhập bằng tài khoản ở [trang 01](01-tai-khoan-va-du-lieu.md). Nếu chữ ký ứng dụng cũ khác, không gỡ ứng dụng hay xóa dữ liệu; cần xử lý chữ ký riêng.

Kết nối `127.0.0.1` trên APK này phụ thuộc ADB reverse và cáp USB; không coi đây là cấu hình phát hành. Health thành công không thay thế kiểm tra đăng nhập và luồng khám trên chính điện thoại.

Thông báo hàng đợi có mã lịch hợp lệ mở màn hình Hàng đợi phòng khám sau khi tải và kiểm tra tài nguyên; các loại khác hoặc thông báo không có mã lịch vẫn mở trang chi tiết. Bản Android cập nhật 14/12 đã build và cài, chưa nghiệm thu thao tác mở thông báo sau cài.

Nếu trang chủ báo “Không thể tải hành trình khám”, kiểm tra `adb reverse` và các container, sau đó thử lại. Bản sửa ngày 13/12 cấu hình xác minh quyền qua mTLS; đã xác nhận tài khoản mẫu tải lịch của mình thành công và không được xem lịch của hồ sơ khác. Thông báo “Chưa có hành trình đang hoạt động” là trạng thái rỗng khi chưa có lịch hợp lệ trong ngày hoặc tương lai, không phải lỗi tải.

## Dừng hệ thống

Để dừng các service trong cấu hình demo, bao gồm PostgreSQL dành riêng cho AI, mà vẫn giữ dữ liệu:

```powershell
pwsh -NoProfile -File scripts/stop-demo-docker.ps1
```

Không dùng `down -v` khi cần giữ volume. Lệnh này không dừng container PostgreSQL/RabbitMQ hạ tầng vốn được quản lý riêng. Khi đã tắt, chạy lại lệnh khởi động để nạp worker và kết nối USB.
