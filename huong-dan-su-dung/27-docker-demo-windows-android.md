# Demo Docker trên Windows và Android

## Kho hồ sơ R2

Patient Service sử dụng R2 khi có tệp `local-dev/docker/r2.env` với `FILE_STORAGE_PROVIDER=s3`, `FILE_S3_ENDPOINT`, `FILE_S3_BUCKET`, `FILE_S3_ACCESS_KEY` và `FILE_S3_SECRET_KEY`. Tệp này chứa khóa riêng, không đưa lên Git. Nếu thiếu tệp, cấu hình demo dùng lưu trữ cục bộ trong container. Khi chuyển kho, sao chép và kiểm tra tất cả tệp hiện hữu với nguyên tên trước khi đổi cấu hình. Sao lưu PostgreSQL và kho tệp theo cùng chính sách. Demo R2 cần kết nối Internet. Cấu hình này chưa nghiệm thu trên Mac.

Ngày 18/12/2026 · Demo Windows dùng dự án Compose `careflow-demo`. App Android cài riêng. Cấu hình chỉ dành cho demo cục bộ.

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

4. Đăng nhập và mở **Thông báo**. Nếu hộp thư đã tải và không hiện hàng đăng ký push, chuyển sang bước 5. Nếu chưa đăng ký, chọn **Bật push** và cấp quyền khi Android hỏi. Trong lúc đăng ký, chờ vòng xoay biến mất. Nếu đăng ký lỗi, kiểm tra kết nối rồi chọn **Thử lại**. Nếu đã từ chối, vào cài đặt thông báo của ứng dụng trên Android. Khi đăng ký thành công, hàng đăng ký tự ẩn.
5. Đưa app về nền bằng Home, giữ kết nối USB. Tạo sự kiện mới cho đúng bệnh nhân, chẳng hạn gọi số sau check-in. Mong đợi một thông báo CareFlow với nội dung chung. Chạm thông báo, mở khóa nếu cần và kiểm tra đúng lượt khám. Lặp lại khi khóa màn hình. Khi app đang mở, sự kiện cập nhật hộp thư và không tạo banner Android từ callback foreground. Kiểm tra riêng từng trạng thái trên thiết bị. Trạng thái SENT chỉ xác nhận Firebase đã nhận yêu cầu. Kiểm tra riêng trên thiết bị. Chưa nghiệm thu mọi loại sự kiện và iOS.

## Khởi động

Mở Docker Desktop, chờ engine sẵn sàng. Từ thư mục gốc chạy PowerShell 7.2 trở lên.

```powershell
pwsh -NoProfile -File scripts/start-demo-docker.ps1 -Firebase
```

- Thêm `-Build` khi dựng image lần đầu hoặc sau khi sửa mã. Thêm `-CoreOnly` khi cần tắt RAG GPU. Bỏ `-Firebase` để tắt push.
- Chờ script xác nhận web, 13 API và worker nếu bật. Mở [đăng nhập](http://localhost:3000/login) với [tài khoản demo](01-tai-khoan-va-du-lieu.md). Dùng đúng localhost. Nếu cổng bận, kiểm tra `docker ps` và dừng stack cũ trước.
- Volume `careflow-demo_data` và `careflow-demo_broker` giữ dữ liệu. PostgreSQL có pgvector chỉ khôi phục 13 tệp dump khi volume trống. Hàng đợi mẫu có thể đổi theo ngày. Không chạy down -v.
- Máy khác cần bộ riêng `local-dev/docker/demo-snapshot/*.dump`, `local-dev/docker/local.env`, `local-dev/secrets`, `local-dev/docker/owner-mtls.env` và Python có cryptography. Giữ `local-dev/docker/demo.env` cùng volume. Script tạo mật khẩu khi thiếu tệp trên máy mới. Snapshot không tự cập nhật.
- RAG dùng NVIDIA CUDA, cache Hugging Face bge-m3 và bge-reranker-v2-m3, khóa AI cục bộ và khóa nhà cung cấp trong `.env`. Mac chưa kiểm thử. Firebase cần các tệp nêu trên.
- Bản sao lấy từ cfui ngày 16/12, riêng EMR, Analytics, AI và AI Voice từ cfdemo ngày 13/12. Cần đối chiếu lịch sử liên dịch vụ trước khi dùng làm số liệu.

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

Dừng project và giữ volume bằng lệnh sau.

```powershell
pwsh -NoProfile -File scripts/stop-demo-docker.ps1
```

Mở lại bằng lệnh khởi động. So mã phiếu trước và sau trong cùng ngày.

## Hai APK demo

Hai bản debug có thể cài đồng thời: **CareFlow Local** dùng USB/ADB reverse, **CareFlow Online** dùng địa chỉ server. Hai app có phiên và dữ liệu riêng. Logo Local có dấu L. Bật `FIREBASE_ENABLED=true` khi build; file `google-services.json` riêng phải chứa cả hai package. Chưa nghiệm thu push E2E cho Online.

Trong `frontend/patient-mobile`, lần lượt đặt `$env:CAREFLOW_APK_VARIANT` là `local` hoặc `production`, rồi build với `--dart-define=DEMO_MODE=false --dart-define=FIREBASE_ENABLED=true`. Bản Local dùng `API_BASE_URL=http://127.0.0.1:8080/api` và `WS_BASE_URL=ws://127.0.0.1:8080/ws`; bản Online dùng `API_BASE_URL=https://api.careflow-demo.online/api` và `WS_BASE_URL=wss://api.careflow-demo.online/ws`. Chép APK ra tên riêng ngay sau từng build; sau đó xóa biến môi trường.
