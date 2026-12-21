# Chuyển demo sang Mac M4

Bộ chuyển máy được tạo trên Windows ngày 21/12/2026. Chứa mã làm việc (gồm thay đổi chưa commit), bản sao 13 DB, PDF/Markdown phác đồ, ảnh, APK debug và cấu hình riêng. Có dữ liệu và khóa riêng: chỉ chuyển qua kênh cá nhân tin cậy, không tải lên Git hoặc chia sẻ công khai.

## Giới hạn bản sao

- DB được `pg_dump` lần lượt lúc hệ thống còn chạy. Mỗi dump khôi phục được nhưng đây không phải một snapshot đồng thời của toàn bộ service. Thay đổi sau thời điểm sao lưu không có trong bộ này. Cần đối chiếu các luồng liên dịch vụ trước demo.
- Đã khôi phục thử 13 dump vào PostgreSQL 16 + pgvector tách biệt trên Windows; DB AI có 12 tài liệu và 1.882 đoạn. Chưa chạy khôi phục E2E hay ứng dụng trên Mac.
- RabbitMQ không có bản sao hàng đợi trong bộ này. Trước khi sao lưu có 1 thông điệp chờ trong `consultation.completed.queue`, 19 thông điệp lỗi trong `analytics.queue.events.dlq`, 1 trong `analytics.consultation.events.dlq`, 7 trong `analytics.appointment.events.dlq`. Cần đối soát trước khi cho hệ thống Mac ghi dữ liệu; không tự phát lại hay xóa những thông điệp này.
- Kho hồ sơ R2 vẫn ở bên ngoài: giữ kết nối Internet, cấu hình và kiểm tra khả năng đọc tệp trên Mac. PDF/Markdown trong thư mục phác đồ được sao chép riêng; không đồng nghĩa sao lưu toàn bộ tệp R2.
- Tùy chọn Hugging Face mới chỉ kiểm thử mô phỏng, chưa có endpoint hoặc token thật. Không dùng được RAG cloud cho đến khi chuẩn bị và kiểm thử theo [trang 32](32-rag-hugging-face.md). Các thành phần nghiệp vụ vẫn có thể khởi động không có RAG.

## Chuẩn bị Mac

Cài Docker Desktop dành cho Apple silicon, mở Docker Desktop, đợi Docker Engine sẵn sàng; cài Python 3 và công cụ Android Platform Tools nếu dùng điện thoại. Cần Internet để tải image và build lần đầu. Các image nền đã xác nhận có `linux/arm64`; bản build và chạy thực tế trên M4 chưa được nghiệm thu. Cần đủ RAM và dung lượng trống cho nhiều service và cache build.

Chuyển tệp ZIP riêng qua kênh cá nhân, giải nén vào thư mục riêng trên Mac. Không giải nén đè lên dự án hoặc Docker volume CareFlow đang có. Trong Terminal, chuyển vào thư mục `CareFlow` vừa giải nén. Đóng quyền truy cập của người dùng khác với `local-dev`, `.env`, `secrets`, `frontend/patient-mobile/android/app/google-services.json` và các bản dump; xóa bản chuyển tạm khi không còn cần sau khi xác minh sao lưu.

## Chạy demo

1. Chỉ dùng lệnh dưới khi đã xác nhận máy Mac không có project Docker `careflow-demo` hoặc volume `careflow-demo_data` cũ. Script dùng tên này và không tự ghi đè volume: nếu volume đã tồn tại, PostgreSQL sẽ dùng dữ liệu trong volume đó, **không tự khôi phục dump mới**. Không chạy `docker compose down -v`.
2. Kiểm tra cấu hình bằng `python3 scripts/start-demo-mac.py --check --firebase`. Nếu không cần thông báo Firebase thì bỏ `--firebase`. Script cần các khóa và env đã nằm trong bộ chuyển máy.
3. Khởi động bằng `python3 scripts/start-demo-mac.py --firebase` (hoặc bỏ `--firebase`). Lần đầu build có thể lâu. File `demo-clean-override.yml` bật profile `qa` cho Queue, Appointment và Consultation để tránh seed/reset dữ liệu demo khi khởi động. Không chạy đồng thời Windows và Mac như hai hệ thống ghi độc lập cùng kho dữ liệu ngoài.
4. Mở `http://localhost:3000`, kiểm tra đăng nhập, lịch khám, hàng đợi và hồ sơ bằng tài khoản demo ở [trang 01](01-tai-khoan-va-du-lieu.md). Kiểm tra các service và đối chiếu lịch/toa trước khi demo. Chạy từ máy này chưa chứng minh E2E trên Mac.
5. Với Motorola: kết nối USB, xác nhận gỡ lỗi, chạy `adb devices -l`, sau đó `adb reverse tcp:8080 tcp:8080`. APK debug hiện có nằm ở `artifacts/app-debug.apk`; chỉ cài cập nhật nếu chữ ký phù hợp: `adb install -r artifacts/app-debug.apk`. Không gỡ app cũ hoặc xóa dữ liệu khi gặp lỗi chữ ký.

Sau khi đã có hai endpoint Hugging Face và đã cấu hình theo trang 32, có thể kiểm tra bằng `python3 scripts/start-demo-mac.py --check --firebase --huggingface`, sau đó khởi động với cùng tùy chọn bỏ `--check`. Biến bí mật có thể đặt trong môi trường hoặc `local-dev/docker/huggingface.env`; không chia sẻ tệp này. Tính năng này chưa được kiểm thử với dịch vụ thật.
