# Lịch sử hướng dẫn sử dụng

## 20/12/2026 — PPI từng bước

- Viết lại diễn giải PPI trong HTML bằng bảng 5 ca giả định, phép đếm/hiệu chỉnh trên 10 ca khác và số đếm thật 30/70 của CareFlow; bổ sung cách đọc CI bằng biên sai số. [Giải thích](24-tro-ly-lam-sang-r6.md#hiểu-phép-tính-ppi). Không đổi kết quả hoặc thuật toán.

## 20/12/2026 — Phụ lục đánh giá

- Thêm slide58–61 vào PowerPoint: kết quả và hướng cải thiện RAGAS/ARES theo HTML ngày20/12. Bảng kết quả chụp thành ảnh; diễn giải rút gọn, giữ nguồn nhãn AI và phạm vi đầu ra lưu sẵn. [Vị trí và phạm vi](24-tro-ly-lam-sang-r6.md#slide-phụ-lục).

## 20/12/2026 — Ý nghĩa RAGAS

- Bảng cải thiện RAGAS đổi cột thành “Ý nghĩa và hành động cụ thể”, bổ sung cách hiểu cả bốn chỉ số và điểm hiện tại; giữ nguyên kết quả, ngưỡng và hành động. [Bảng](../docs/presentation/CareFlow-danh-gia-RAG.html#ragas-actions).

## 20/12/2026 — Diễn giải ARES

- Bổ sung bảng ý nghĩa, hành động và cách kiểm tra cho ba chỉ số ARES, accuracy/Kappa và CI trong HTML; phân biệt PPI theo AI với kiểm định judge, không áp ngưỡng RAGAS.
- [Cách đọc kết quả](24-tro-ly-lam-sang-r6.md#đọc-kết-quả-ares). Ưu tiên rà rubric/nhãn Relevance trên bộ riêng; chưa sửa runtime hoặc chấm lại API.

## 20/12/2026 — ARES sau sửa

- Verdict thiếu/sai không còn mặc định Yes; kiểm schema/retry, không cắt bằng chứng âm thầm, heading SQL trung lập, lưu snapshot/hash và từ chối nhãn lệch snapshot.
- Sửa classical CI nhị thức khớp Clopper–Pearson; kiểm đầu vào thống kê và giữ raw PPI/CI, ghi rõ nguồn tham chiếu AI. 100 test mã qua.
- Tạo 30 nhãn AI chấm mù cho snapshot hiện tại (bộ trước lệch 26 câu trả lời/11 bộ nguồn), chấm lại 100 V6 +20 hard-negative. PPI theo nhãn AI: 0,8429/0,8238/0,9333; bắt lỗi F20/20 nhưng exact3D5/20, chưa tốt toàn diện. [Cách lặp lại và giới hạn](24-tro-ly-lam-sang-r6.md#ares-sau-sửa). Chưa restart/deploy service.


## 20/12/2026 — Ưu tiên DeepSeek

- Sau khi người dùng nạp tiền, chuyển khóa mới từ dự phòng thành primary trong .env riêng tư; giữ khóa cũ làm fallback. Judge DeepSeek/deepseek-reasoner; kiểm tra khóa mới trả HTTP 200. Chưa restart service hoặc chấm lại bảng RAGAS bằng DeepSeek.

## 20/12/2026 — RAGAS chính thức

- Chuyển endpoint eval sang RAGAS 0.3.9: Precision/Recall dùng LLM judge; Faithfulness kiểm nguồn và Relevance dùng 3 câu hỏi/cosine, không dùng lexical fallback. PASS xét đủ bốn ngưỡng hiện tại; tóm tắt lưu riêng, không ghi đè lịch sử.
- Chấm thật 5 Q/A/context lưu sẵn bằng Gemini: F 0,7000; P 0,8000; R 0,5333; A 0,8794, 0/5 vượt cả bốn ngưỡng. Đã phát lại prompt/response/vector để kiểm chứng. Tất cả 72 test eval service qua; chưa restart/deploy server.
- Cập nhật bảng và nhãn từng ca ở HTML presentation. Cấu hình/lặp lại/giới hạn ở [RAGAS chính thức](24-tro-ly-lam-sang-r6.md#ragas-chính-thức). Bộ 5 ca chưa phải nghiệm thu lâm sàng hoặc phép đo lại retrieval đang chạy.

## 20/12/2026 — Prompt tách mệnh đề

- Eval service bổ sung yêu cầu giữ nguyên phủ định, điều kiện, mức độ chắc chắn, liều và đơn vị; mỗi mệnh đề một ý, không thêm thông tin. Có ví dụ giữ điều kiện khi tách.
- Chấm lại 5 Q/A/context lưu sẵn bằng Gemini Flash và embedding-001: F=1, Precision=1, Recall=0,7, Relevance=0,8169, 1/5 đạt cả bốn ngưỡng. Không quy thành tái lập pilot DeepSeek tháng 11. [Cách kiểm tra và giới hạn](24-tro-ly-lam-sang-r6.md#đánh-giá-faithfulness).
- Eval service thêm khóa DeepSeek dự phòng từ .env riêng tư; chỉ dùng tại endpoint mặc định và ghi rõ nguồn dự phòng. Kiểm tra khóa mới trả 402 thiếu số dư; chưa phát hành runtime.


- Màn kết quả lượt khám tại viện sắp xếp riêng kết luận, sinh hiệu, toa thuốc và xét nghiệm; luồng mở kết quả giữ nguyên.

- Trang 27 bổ sung cấu hình kho hồ sơ R2 và lưu ý chuyển tệp trước khi đổi kho.

- Màn hồ sơ sức khỏe dùng giao diện đồng bộ và giữ nút tải lên ở cuối danh sách.

## 19/12/2026 · Hồ sơ bệnh nhân

- Cập nhật tên nút và lối vào thông tin sức khỏe tại trang 28.

## 19/12/2026 · Thông báo Android

- Trang 28 bổ sung kiểm tra thông báo hàng đợi và cấp phiếu khi lượt cũ không còn tồn tại.
- Trang 27 và 28 mô tả hàng đăng ký tự ẩn khi thành công và cách thử lại trên bản debug mới. Kiểm tra nhận push nền riêng ở B02.

## 18/12/2026 · Docker demo

- Dùng project careflow-demo, PostgreSQL pgvector và RabbitMQ riêng. Xem trang 27 để chạy và dừng. Giữ volume cũ.
- Xác nhận 13 API, đăng nhập ba vai qua web có DPoP và RAG CUDA. Khởi động lại giữ 9 mã phiếu. Chưa thử push thật, khám E2E hay Mac trên cụm này.

## 17/12/2026 — Kịch bản E2E Queue

- Tạo phiếu HTML 29 có lưu tiến độ cục bộ, chép bước lỗi/bị chặn và tải biên bản; bao gồm đặt lịch, QR check-in, gọi/hoàn tất, check-in trễ và tiếp nhận không hẹn.
- Bổ sung trình tự đầy đủ vào trang 03 và mục lục. Tệp HTML 28 giữ nguyên làm bộ kiểm thử rộng ngày 15/12.

## 17/12/2026 — Đồng bộ phiên khám sau kết quả CLS

- Sửa lỗi Consultation bị kẹt `AWAITING_CLS` sau khi Lab đã phát `AllRequiredResultsAvailable`. Consumer trước đó gọi ngược Lab qua Feign mà không có thông tin xác thực, nhận 401 và không chuyển phiên khám sang `AWAITING_REVIEW`.
- Consumer hiện kiểm tra envelope, producer, mã phiếu xét nghiệm và lô kết quả trước khi áp dụng sự kiện. Kiểm thử xác nhận phiên chờ CLS chuyển sang chờ bác sĩ đọc kết quả mà không gọi Feign; sự kiện sai producer bị từ chối.
- Playwright trên Docker test stack cô lập đã hoàn tất hai đợt CLS trong cùng phiên, tạo phiếu đọc kết quả đợt hai `NOI-001-R2`, và tiếp tục phiên sau khi bác sĩ gọi phiếu. Kết quả xét nghiệm là dữ liệu tổng hợp, không dùng lâm sàng.
- Queue Maven trên PostgreSQL 16 cô lập đạt 123/123 và Common đạt 53/53, không lỗi hoặc bỏ qua. Appointment đạt 99/99, Consultation 116/116, Lab 82/82 và Notification 41/41 trên PostgreSQL, không lỗi hoặc bỏ qua. Doctor Web production build đạt. Flutter đạt 285 test, 15 test được đánh dấu bỏ qua, `flutter analyze` sạch.
- Không xác nhận trực quan cảnh báo ETA trên Motorola vì không có cửa sổ thiết bị trong phiên điều khiển. Quét QR bằng camera vẫn được để kiểm thử sau. DB demo không bị thay đổi.

## 17/12/2026 — Tiếp nhận trực tiếp qua web

- Giữ nội dung tìm hồ sơ khi phòng được tải lần đầu; đổi phòng có chủ đích vẫn xóa hồ sơ đang chọn.
- Playwright trên stack cô lập xác nhận STAFF cấp `TST-001` vào `ROOM-TST`, khung `00:30–01:00`; Queue và Appointment cùng tham chiếu một phiếu giữ suất `COMMITTED`. Đây là dữ liệu tổng hợp trong DB thử.
- Doctor Web production Docker build và ESLint component tiếp nhận đạt. Test này không bao gồm quét QR camera hoặc UI Motorola.

## 16/12/2026 — Đóng lời mời sớm khi gọi lượt khác

- Khi bác sĩ gọi một lượt tư vấn, lời mời sớm chưa được phản hồi trong cùng phòng/ngày chuyển sang hết hiệu lực. Áp dụng cho cả **Gọi tiếp theo** và **Gọi đích danh**.
- Bổ sung kịch bản kiểm tra riêng hai cách gọi và trạng thái lời mời sau khi tải lại hàng đợi.

## 16/12/2026 — Đồng bộ ETA trên phiếu bệnh nhân

- ETA trên phiếu dùng cùng mốc phòng rảnh với dashboard và thông báo gần lượt; tính phần còn lại của ca đang khám và các lượt đã gọi nhưng chưa bắt đầu.
- Nếu ca hiện tại vượt thời lượng cấu hình, API trả cờ `estimateDelayed`; app báo chậm và ước lượng có thể thay đổi, không hiện “0 phút” như lời gọi.
- JDK 21 Queue/Common trên PostgreSQL tạm biệt lập: 121/121 test đạt, không skip; Flyway xác nhận schema Queue đến V21. Ba Flutter test file hàng đợi đạt 8/8, `flutter analyze` sạch. ETA vẫn theo cấu hình, chưa hiệu chỉnh bằng dữ liệu bệnh viện.
- Đã thay riêng image `cfui-queue`; sau khi được cho phép, reset các lượt Queue/idempotency của DB demo cục bộ và seed lại 9 lượt ngày 16/12/2026. Do Appointment/Consultation giữ trạng thái runtime, phát hiện và sửa lệch `NOI-001`/`NOI-002` chỉ trong Queue để khớp nguồn hiện có.
- Trên Motorola, `NOI-004` sau đồng bộ hiển thị 2 người phía trước, dự kiến khoảng 30 phút và không báo chậm. Cảnh báo `estimateDelayed` đã hiện trước khi phát hiện fixture không đồng bộ nên không tính là E2E hợp lệ. QR camera chưa kiểm thử; ETA chưa hiệu chỉnh bằng dữ liệu bệnh viện.
- Cập nhật [kết quả mong đợi](03-dat-lich-check-in.md#kết-quả-mong-đợi) và kế hoạch `.planning/queue-service/queue-system-implementation-plan.md`.

## 16/12/2026 — Đồng bộ làn ưu tiên của dữ liệu mẫu

- Hai lịch hẹn mẫu `NOI-001/002` không có lý do ưu tiên đã xác minh nhưng seed `priorityLevel=PRIORITY`, trong khi scheduler xếp theo `queueClass=NORMAL`. Seed nay ghi `APPOINTMENT`; regression test kiểm tra lane `NORMAL` và lý do rỗng.
- Metadata hai phiếu trong DB demo cục bộ được cập nhật mà không đổi trạng thái lượt hoặc hồ sơ lâm sàng. `QueueDataInitializerTest` đạt 1/1 với JDK 21. Image mới đã chạy; initializer giữ nguyên 9 lượt và health trả `UP`.

## 16/12/2026 — Phân bổ sức chứa đặt online và quầy

- Bổ sung cách ADMIN cấu hình tổng sức chứa, giới hạn đặt online và phần dự phòng quầy theo từng khung. Quầy dùng suất dự phòng trước giờ bắt đầu; suất online chưa dùng mở cho quầy khi khung bắt đầu.
- Hạn mức được kiểm tra dưới cùng khóa với đặt lịch và lượt trực tiếp. Giảm hạn mức online xuống dưới số lịch hiện có bị từ chối. Cấu hình JSONB cũ được đọc với sức chứa online hiện tại, cần chỉnh tại trang Admin để dành suất quầy.
- Appointment JDK 21 đạt 99/99 test, gồm 12 test PostgreSQL tạm. Chưa chạy lại Docker E2E hoặc UI trên Motorola cho phần cấu hình mới.

## 16/12/2026 — Tạm vắng và đối soát

- Thêm [tạm vắng và quay lại](03-dat-lich-check-in.md#tạm-vắng), giờ cập nhật khi mất mạng, đối soát suất chưa xác nhận và kịch bản đọc kết quả lần hai.

## 16/12/2026 — Gọi và đọc kết quả

- Cập nhật [kiểm tra đồng thời](03-dat-lich-check-in.md#kiểm-tra-đồng-thời) cho giờ mở check-in, QR và quầy, hai bác sĩ gọi cùng phiếu và nhiều chỉ định trước khi quay lại phòng khám. Giới hạn nghiệm thu ghi ở cuối hướng dẫn.

## 16/12/2026 — Tiếp nhận trễ

- Cập nhật [thử lại trên máy](03-dat-lich-check-in.md#thử-lại-trên-máy) cho phiếu trễ, mời sớm, push nền. Quầy và QR kiểm tra giờ đóng, giữ suất trễ theo phòng. Appointment nhận sự kiện check-in. Đã thử qua quầy, chưa nghiệm thu camera QR trễ.

## 16/12/2026 — Gọi liên tiếp

- Đồng bộ mã tài khoản của hồ sơ Nguyễn Thị Mai với lịch và phiếu NOI-004 khi tạo dữ liệu mẫu mới. Bản ghi có sẵn cần đối chiếu riêng.
- Khi chỉ còn một làn có người, gọi tiếp sẽ bỏ qua phần trống cuối vòng. Đề xuất gọi ngay chỉ xét người đến hạn. Lượt chờ đọc kết quả cũng chặn lời mời sớm.
- Queue 92 test đạt, 16 test PostgreSQL bỏ qua. Bốn test khởi tạo dữ liệu đạt.

## 16/12/2026 — Kiểm chứng Queue theo HTML 1.2

- Sau khi đối soát ca cũ, bác sĩ gọi được NOI-003. Queue nhận phản hồi chốt vắng lặp từ Appointment mà không chuyển thêm tin vào hàng lỗi.

- P:N:R mặc định 1:1:1; Admin bật/tắt điều chỉnh động theo phòng. Luồng trễ hẹn, mời sớm, chốt `NO_SHOW`, phân phòng/khung cho lượt trực tiếp và ước tính ETA đã nối trong source.
- Sửa retry tiếp nhận trực tiếp để cùng `Idempotency-Key` lấy lại reservation đã giữ dù danh sách slot hiện đã rỗng. Sửa thứ tự khóa khi consumer hủy lịch để tránh deadlock với job chốt vắng.
- PostgreSQL tạm: Queue 94/94 test, Appointment 92/92, Notification 41/41; gồm migration V20/V9/V6 và kiểm tra race check-in/hủy/NO_SHOW, race sức chứa. Queue reactor mới nhất: 90/106 test đạt, 16 test PostgreSQL bị bỏ qua; Scheduler 7/7, bảo vệ endpoint giờ đóng 5/5.
- Đồng bộ fixture seed: `NOI-001` cùng Appointment/Consultation `IN_PROGRESS`; `NOI-002` cùng Appointment `WAITING`/`CONFIRMED`; hồ sơ lịch sử không gắn nhầm appointment hôm nay. Seed `NOI-001` có `startedAt`; test hồi quy bao gồm bản ghi cũ thiếu mốc bắt đầu.
- Sửa lỗi hoàn tất lượt `IN_PROGRESS` thiếu `startedAt`: Queue vẫn chuyển `COMPLETED` nhưng bỏ metadata thời lượng không có căn cứ, tránh HTTP 500.
- Docker E2E tách biệt xác nhận Admin lưu/bật/tắt trọng số động, Queue đề xuất `NOI-003`, scheduler `NOI-002` → Queue `NO_SHOW` → Appointment `NO_SHOW` → Notification `DELIVERED`, và `NOI-001` chuyển `COMPLETED` sau khi bác sĩ đối soát. Web không còn hiển thị `NOI-001` trong hàng chờ cần xử lý. Queue reactor JDK 21 có 90/106 test đạt, 16 test PostgreSQL bị bỏ qua. Chưa nghiệm thu Motorola, mời sớm, tiếp nhận trực tiếp qua UI.
- Cụm `cfui_20261216_*` còn chạy với DB test đã dùng thử, không phải baseline sạch. AI capabilities trả 503 vì AI service chưa chạy trong cụm; nguyên nhân tách khỏi queue. Reservation `HELD` sau lỗi không xác định giữ sức chứa tới hết ngày; retry cùng khóa thử xác nhận lại. ETA chưa hiệu chỉnh theo dữ liệu thực.
- Cập nhật [hướng dẫn đặt lịch/check-in](03-dat-lich-check-in.md) và kế hoạch kỹ thuật tại `.planning/queue-service/queue-system-implementation-plan.md`.

## 16/12/2026 — Khôi phục retry lượt tiếp nhận trực tiếp

- Nếu request trước đã giữ suất nhưng phản hồi lỗi đến trước khi quầy nhận được kết quả, lần gửi lại cùng `Idempotency-Key` vẫn đi tới Appointment để lấy reservation cũ; danh sách sức chứa rỗng không chặn retry.
- Lượt mới vẫn cần Appointment xác nhận còn sức chứa khi tạo reservation. Cập nhật [hướng dẫn đặt lịch/check-in](03-dat-lich-check-in.md); kiểm thử hồi quy ở Queue Service.

## 16/12/2026 — Mời khám sớm trong hàng đợi

- Bác sĩ chỉ thấy đề xuất mời khi phòng rảnh và không còn lượt đến hạn ở P/N/R; hệ thống ưu tiên người trực tiếp chờ đủ 45 phút, lịch trong 10 phút tới, rồi người trực tiếp theo giờ đến.
- Lời mời có hạn 2 phút, gửi qua Notification và mở màn hàng đợi mobile. Chấp nhận chỉ mở điều kiện gọi sớm; bác sĩ vẫn gọi chính thức. Từ chối/hết hạn giữ phiếu, vị trí và số lần gọi; không mời lại phiếu đó. Lời mời chờ tự đóng khi lịch bị hủy hoặc lượt được gọi chính thức.
- Thêm Queue V20 và Notification V6, endpoint phản hồi có kiểm tra chủ sở hữu, audit actor gửi lời mời, nút mời trên web và chấp nhận/từ chối trên mobile. Các migration được áp dụng trong PostgreSQL tạm; Queue/Notification test đạt. Chưa nghiệm thu E2E qua app và RabbitMQ.

## 16/12/2026 — Chốt vắng cuối giờ tiếp nhận

- Queue đọc giờ đóng phòng từ lịch Appointment. Sau giờ này, phiếu hẹn còn `WAITING` chuyển sang `NO_SHOW`; check-in, gọi, đang khám, lỡ lượt và hủy không bị đánh dấu vắng.
- Queue phát sự kiện qua outbox; Appointment đổi `CONFIRMED` thành `NO_SHOW`, Notification gửi tin mở đúng phiếu. Lỗi lấy lịch hoặc broker được thử lại; trạng thái Queue là nguồn xác nhận đã check-in.
- Check-in trễ vẫn dùng phiếu và phòng cũ, được xếp theo giờ check-in như lượt trực tiếp; quyền P đã xác minh vẫn giữ. Cập nhật thiết kế HTML, DBML, SDD và [hướng dẫn đặt lịch/check-in](03-dat-lich-check-in.md). Chưa nghiệm thu runtime/E2E.

## 16/12/2026 — Phân bổ suất cho lượt đến trực tiếp (đang triển khai)

- Quầy chọn khoa/dịch vụ; Queue mô phỏng giờ bắt đầu theo tải hàng đợi từng phòng, Appointment chọn phương án sớm nhất rồi giữ sức chứa bằng cùng khóa slot với đặt lịch. Queue cấp phiếu `WALK_IN` sau khi giữ thành công, lưu mã reservation để retry idempotent. Không tạo lịch giả.
- ETA tách thời lượng khám ban đầu và đọc kết quả theo phòng. Mặc định đọc kết quả 5 phút theo ví dụ HTML, Admin có thể hiệu chỉnh; đây chưa phải số đo thực tế. Schema và DBML cập nhật.
- Màn quầy hiện phòng và khung do hệ thống chọn. Cập nhật migration Appointment V9, Queue V17/V18, hai DBML, SDD và [hướng dẫn đặt lịch/check-in](03-dat-lich-check-in.md).
- Migration được áp dụng và kiểm thử PostgreSQL cô lập xác nhận retry idempotent, sức chứa chung và cạnh tranh đặt lịch/tiếp nhận. Chưa chạy E2E xuyên các service trong Docker demo.

## 16/12/2026 — Queue P:N:R và check-in trễ (đang triển khai)

- Trên nhánh `feature/khai/followup-journey` dựa trên `origin/develop` tại `8275719`, đặt P:N:R mặc định 1:1:1; Admin có thể bật/tắt điều chỉnh trọng số theo phòng. Scheduler không gọi lịch trước `scheduledStartAt`, ưu tiên lượt đã vượt ngưỡng chờ trong làn, giữ thứ tự khung cho các lượt N chưa vượt ngưỡng và ghi nhận check-in trễ bằng `late_check_in`.
- Bác sĩ gọi khác đề xuất phải chọn lý do; Queue ghi lượt được gọi, đề xuất, policy version và snapshot trọng số. ETA lấy phần thời gian còn lại ước tính của ca đang khám.
- Tài khoản bệnh nhân không thể tự gửi yêu cầu chuyển sang làn ưu tiên; quyền P được xác minh tại quầy.
- Đồng bộ migration V15/V16, DBML, SDD và [hướng dẫn đặt lịch/check-in](03-dat-lich-check-in.md). Queue backend compile với JDK 21, Doctor Web typecheck và Patient Mobile analyze đạt. Chưa nghiệm thu mobile trên Motorola hoặc toàn bộ E2E.
- Tại thời điểm ghi mục này, mời sớm, NO_SHOW cuối ngày và thời lượng đọc kết quả riêng chưa có trong source; các mục sau trong lịch sử ghi tiến độ triển khai và kiểm chứng tiếp theo.

## 16/12/2026 — Tích hợp thiết kế Doctor Web lên nhánh từ develop

- Tích hợp các thay đổi giao diện từ `32aed21` và `a6fea8b` lên nhánh `feature/vi/doctor-web-integration` (tách từ `origin/develop` `b810c24`), giữ nguyên API client, xác thực và các bản sửa nghiệp vụ trên `develop`.
- Kiểm định tĩnh trên `feature/vi/doctor-web-integration`: `npx tsc --noEmit` đạt, `npm run build` (Next.js 16.4.6) đạt, `node tests/ai-api-routing.test.cjs` đạt 2/2; `npm run lint` còn 39 lỗi và 6 cảnh báo sẵn có trên `develop`.
- Kiểm thử E2E trên môi trường Postgres cô lập (cổng `5434`, hồ sơ `local,demo`) qua Gateway (`http://localhost:8080`) và Doctor Web (`http://localhost:3000`):
  - `tests/login-failure.e2e.test.cjs` đạt 2/2; `tests/session-concurrent-live.e2e.test.cjs` đạt 4/5 (ca tải lại đồng thời hai tab chuyển hướng tab thứ hai về `/login`).
  - Ma trận 4 vai trò (`an@careflow.vn` màn rộng 1440×900 và hẹp 390×844, `staff`, `lab`, `admin`) tải được toàn bộ route chính, chặn đúng 403 ở `/admin`; hàng đợi `NOI-00x` và ca khám `c0000001-0000-0000-0000-000000000099` mở và tải lại ổn định.
  - Phần chưa nghiệm thu: `ai-service` (chưa bật Voice worker), `analytics-service` (503 khi gọi `/api/analytics/report`), `tests/clinical-warnings-live.e2e.test.cjs` (tham chiếu mã ca khám và nhãn tab AI cũ), cùng thao tác ghi/ký/phát thuốc/bàn giao hai bác sĩ đầy đủ trên trình duyệt.

## 15/12/2026 — Tổng quan và hàng đợi bác sĩ

- Tổng quan bác sĩ hiển thị số liệu trong ngày, lượt chờ theo làn và thông tin phân công. Thao tác gọi, gọi lại và xử lý lỡ lượt tập trung ở Hàng đợi khám.
- Màn khám có thanh thao tác riêng bên dưới vùng cuộn. Form bàn giao hiển thị lỗi tiếng Việt tại ô cần điền. Danh sách đơn thuốc hỗ trợ thao tác bàn phím.
- Đã kiểm tra các luồng giao diện với dữ liệu mô phỏng. Chưa nghiệm thu toàn bộ luồng trên backend tích hợp.

## 15/12/2026 — Lịch tái khám

- Bản Android thử nghiệm trên nền `b810c24` chỉ tải toa và xét nghiệm theo phiên của lượt đang xem. Bổ sung kiểm tra E03 trong [phiếu 28](28-kiem-thu-thu-cong.html) cho lịch tái khám chưa có phiên khám và lượt gốc đã hoàn tất.

## 15/12/2026 — Phiếu kiểm thử

- Thêm [phiếu 28](28-kiem-thu-thu-cong.html) gồm 81 bước trong 14 nhóm và tập hợp vai trò tương ứng tại [trang 01](01-tai-khoan-va-du-lieu.md). Phiếu hỗ trợ ghi kết quả từng bước, sao chép lỗi và xuất biên bản cục bộ. Phạm vi đối chiếu là mã nguồn `b810c24`. Các tiêu chí mong đợi chưa phải kết quả nghiệm thu web và Motorola.

## 15/12/2026 — Hồ sơ bác sĩ

- Bản thử nghiệm Hospital Directory bổ sung kiểm tra trùng số chứng chỉ trên PostgreSQL mới. Khi tạo hoặc sửa hồ sơ, hệ thống bỏ khoảng trắng ở hai đầu trước khi đối chiếu. Đã kiểm tra bằng PostgreSQL tách biệt, chưa nghiệm thu trên giao diện quản trị.

## 15/12/2026 — Push Android

- Liên kết từ hộp thư và push mở lịch hẹn, phiếu khám, hàng đợi hoặc màn hình đọc kết quả theo mã tài nguyên. Toa thuốc hiển thị từng trường hướng dẫn sử dụng.

- Mục 27 bổ sung cờ `-Firebase`, build APK, cấp quyền và thử thông báo. Android tiếp nhận hành động chạm từ FCM. Phạm vi demo USB, chưa nghiệm thu đầy đủ.

## 14/12/2026 — UI phiên khám

- Giữ câu hỏi AI, xác nhận trước khi đưa gợi ý vào chẩn đoán, giữ lỗi hoàn tất trên màn hình và hiển thị lịch tái khám đã tạo từ ca ở cạnh toa. Kiểm tra tĩnh và build đạt; đã thấy lịch demo trên giao diện Docker, các thao tác còn lại chưa nghiệm thu E2E.

## 14/12/2026 — Danh mục ICD-10

- Thay 7 mã mẫu bằng 15.844 mã tiếng Việt theo bảng đính kèm Thông tư 06/2026/TT-BYT do CDC Đồng Nai công bố; hiển thị sáu chỉ báo sử dụng và giới hạn kết quả. Đã đối chiếu mã, tên, chỉ báo với bảng nguồn; chưa nghiệm thu chuyên môn và các quy tắc mã hóa đầy đủ.

## 14/12/2026 — Mở hàng đợi từ thông báo

- Thông báo hàng đợi có mã lịch hợp lệ mở màn hình hàng đợi đang có sau khi kiểm tra tài nguyên; trường hợp thiếu mã giữ trang chi tiết. Đã build và cài APK, chưa nghiệm thu thao tác trên thiết bị.

## 14/12/2026 — Chi tiết thông báo mobile

- Sắp xếp lại chi tiết thông báo hàng đợi, làm nổi bật số thứ tự và phòng. Flutter analyze đạt, APK debug đã cài Motorola; chưa nghiệm thu trực quan sau cài.

## 14/12/2026 — Phân công tiếp nhận demo

- Phân công tài khoản `staff` của DB demo cục bộ vào 11 phòng khám đang hoạt động; đã kiểm tra menu phòng bằng trình duyệt, chưa kiểm thử cấp số ở tất cả phòng.

## 13/12/2026 — Web demo chạy production build

- Chuyển web Docker demo từ Next.js dev sang production build; thêm proxy HTTPS nội bộ cho đăng nhập DPoP và giữ cookie bảo mật trên localhost. Hướng dẫn dùng `http://localhost:3000` để Origin khớp và đăng nhập lại một lần sau khi đổi cookie. Đã đo trang đăng nhập, dashboard và trang khám 45–146 ms; đăng nhập và đăng xuất đều 200. RAG đang tạm dừng sau khi container bị OOM lặp lại, nên chức năng AI/RAG chưa sẵn sàng đến khi khởi động lại worker.

## 13/12/2026 — Demo Docker cục bộ và Android

- Thêm hướng dẫn khởi động bằng Compose với bản sao DB demo, liên kết ADB và phạm vi kiểm tra. Cập nhật tài khoản demo của bản sao tại trang 01. Đã kiểm tra một câu AI giả qua gateway; chưa nghiệm thu đầy đủ E2E, QR hoặc chất lượng lâm sàng.
- Cấu hình xác minh quyền sở hữu hồ sơ qua mTLS cho các service liên quan; kiểm tra request chủ hồ sơ 200, hồ sơ khác 403 và thẻ hành trình trên Motorola hết lỗi 503.

## 24/10/2026 — Bàn giao và xuất bản source lên develop

- Tổng hợp các thay đổi R6/R7, voice local, mobile/runtime và bằng chứng đã kiểm; xuất bản theo yêu cầu chủ dự án lên develop, giữ main nguyên trạng.
- Thêm [file handover](../.planning/deployment/handover-2026-10-24.md) với phạm vi source/runtime, migration, nguồn hướng dẫn, kiểm thử và phần chưa nghiệm thu. Bằng chứng21/10 giữ nguyên candidate lịch sử, không đổi gate OPEN thành PASS do push Git.
- Khóa/config riêng/model/dataset/audio không thuộc bản Git; tài khoản demo vẫn chỉ quản lý tại trang01. Biên bản kiểm tra xuất bản được ghi riêng theo source hiện hành.

## 24/10/2026 — Nhận thuốc không phụ thuộc từ dẫn hoặc số thứ tự

- Nhận tên/hàm lượng/tần suất khi đọc thẳng, cả tên ngoài catalog, và tách nhiều thuốc trong cùng câu. Không yêu cầu từ “thuốc/kê/thêm” hoặc “thứ nhất/hai”; cụm “thứ tư là” vẫn nhận khi từ trước bị ASR nghe sai thành hốt/hột.
- Giữ tên và trường rõ, không tự chữa “mỗi lần cố một viên” thành liều chắc chắn; duy trì phủ định/tiền sử/giả định, không nhận số liều đơn lẻ thành thuốc. Hướng dẫn23/contract cập nhật. Worker59/59 đạt; browser/API thật kiểm transcript có hốt, bản bỏ mọi thứ tự, reload cùng toa và hai tên ngoài catalog trong một câu có tần suất riêng. Fixture đã hủy/hoàn tất, không sửa ca người dùng. Phạm vi runtime ghi ở [biên bản](../.planning/ai-service/voice-name-cues-2026-10-24.json), chưa phải nghiệm thu ASR/y khoa hoặc full R7; không đổi Web/API/DB/model/keys, chưa commit/push.

## 24/10/2026 — Giữ đủ thuốc trong cách đọc đánh số và cho ghi lại toa đã xóa hết

- Tái hiện đúng transcript có4tên nhưng chỉ ra2dòng. Sửa tách “thuốc thứ…”, giữ tên ngoài catalog, không cắt mất trường ở câu nối, chuẩn hóa số ngày bằng chữ và giữ lịch sáng/tối. Giữ trống liều/tần suất ASR chưa rõ, không tự chữa thành thông tin kê đơn.
- Xóa hết dòng trong DRAFT rồi đọc mới dùng chế độ thay thuốc nguyên tử trên cùng toa; không còn yêu cầu phải giữ thuốc cũ và không làm sống lại dòng đã xóa. Mặc định vẫn thêm nếu còn dòng. Kiểm phiên/phân công/trạng thái/nguồn và chống thêm trùng giữ nguyên, không đổi schema.
- Hướng dẫn23 và contract đồng bộ. Worker40/40 và Common53 + Prescription131 kiểm thử đạt, không skip; TypeScript/lint/build đạt. Browser/API thật giữ đủ4tên, lượng5–3–6–3 và ngày5–3–3–3, chỉ2ô mơ hồ đỏ; lưu/reload không chạy lại AI, append giữ chỉnh sửa và ghi âm sau xóa hết thay đúng cùng toa. Fixture đã hủy/hoàn tất. Kết quả runtime ghi trong [biên bản](../.planning/ai-service/voice-four-drugs-2026-10-24.json); chưa coi là nghiệm thu chuyên môn/ASR tổng quát hoặc full R7, chưa commit/push.

## 24/10/2026 — Bỏ cửa sổ voice, sửa thời lượng0:00

- Ghi âm/nghe lại/transcript/sửa toa trực tiếp trên trang khám, bỏ nút và dialog mở rộng; giữ một danh sách và một xác nhận toàn đơn.
- Chính sách trang cho phép `media-src 'self' blob:` để audio tạm phát được; giữ giới hạn script/connect/object hiện có. Bộ đếm dựa thời gian thực, sửa duration metadata WebM bằng thư viện MIT chạy local trong browser, giữ MP4. Hiện thời lượng khi dừng và sau xử lý, tách thời gian audio với thời gian nhận dạng; có chỉ báo mức âm thanh và báo chưa phát hiện tiếng rõ. Trạng thái mới phân biệt ghi tạm với thêm thuốc vào DRAFT, bỏ hai đoạn hướng dẫn lặp.
- Metadata tab thêm số giây của đoạn đã xử lý gần nhất; không lưu audio/transcript vào storage hoặc gửi dịch vụ ngoài. Chưa phải lịch sử/đồng bộ thời lượng nhiều thiết bị. TypeScript/lint/build đạt. Browser thực kiểm bản ghi62.35giây có tiếng, native player nghe/tua/thời lượng; FFmpeg xác minh âm thanh giải mã không đổi sau sửa metadata; ASR thật lưu hai đoạn vào cùng DRAFT, reload giữ số giây, im lặng/quyền từ chối/logout đúng trạng thái. Fixture đã hủy toa/hoàn tất hàng chờ, ca người dùng chỉ đối chiếu đọc. Phạm vi nghiệm thu runtime ghi trong [biên bản](../.planning/ai-service/voice-inline-duration-2026-10-24.json); micro vật lý/chuyên môn/full R7 vẫn mở, chưa commit/push.

## 24/10/2026 — Đánh dấu trực tiếp ô thuốc còn thiếu

- Thêm dấu bắt buộc, viền/nền đỏ và hướng dẫn dưới ô tên/đơn vị/liều/tần suất/thời điểm/số ngày/số lượng còn thiếu hoặc số không hợp lệ; tự hết lỗi khi sửa đúng, không đánh đỏ các ô tùy chọn.
- Ký khi chưa đủ mở phần chỉnh sửa và tập trung ô đầu tiên cần bổ sung, không gửi yêu cầu ký; lưu nháp vẫn được. Dùng cùng trạng thái trong danh sách/cửa sổ mở rộng, giữ một xác nhận toàn đơn. Không đổi backend/schema/model.
- TypeScript/lint/build và5 kiểm tra browser qua API thật đạt: đúng ô đỏ ở hai layout, focus phần đang gập, lưu/reload toa thiếu, số/chuỗi không hợp lệ, sửa/lưu/ký/hoàn tất. Fixture đã cấp phát/rời hàng chờ, đối chiếu ca người dùng chỉ đọc. Phạm vi và kết quả runtime được ghi trong [biên bản](../.planning/ai-service/voice-required-fields-2026-10-24.json); không coi là nghiệm thu chuyên môn hoặc full R7. Hướng dẫn23 cập nhật cùng bản web, chưa commit/push.

## 24/10/2026 — Ghi âm nhiều lần, gộp đơn và xác nhận toàn đơn

- Gộp Đơn thuốc/Danh sách Đơn thuốc thành một editor, dùng cùng khu vực khi mở rộng. Chỉ một khung xác nhận cuối danh sách, đại diện toàn đơn; thêm/xóa/sửa thuốc hoặc ghi thêm yêu cầu xác nhận lại.
- Cho ghi/dừng/ghi lại và thêm nhiều audio/transcript vào cùng DRAFT, giữ các chỉnh sửa; bỏ đoạn mới không xóa toa. Chặn ký khi còn bản ghi chưa lưu và khóa input sau ký. Latch chống nhấp mic/lưu liên tiếp; đóng khi xin quyền không để micro tự bật muộn.
- Prescription hỗ trợ target DRAFT tùy chọn, khóa append và liên kết source chống trùng; V4/DBML cho nhiều nguồn trên cùng toa, giữ PK/FK. Sao lưu DB trước cập nhật. Common53 + Prescription129 kiểm thử đạt, không skip; TypeScript/lint đạt. Production build và12 kiểm tra browser/API đạt: ghi nhiều lần bằng MediaRecorder/MediaStream tổng hợp, ASR thật, một editor/checkbox, lưu/reload/giữ chỉnh sửa, master-data drawer, ký/khóa/hoàn tất; retry ba nguồn không thêm trùng và STAFF403. Ca thử đã cấp phát/rời hàng chờ, ca người dùng được đối chiếu chỉ đọc. Kết quả runtime ghi ở [biên bản](../.planning/ai-service/voice-repeat-2026-10-24.json); micro vật lý/chuyên môn/full R7 vẫn mở, chưa commit/push.

## 24/10/2026 — Hiển thị rõ xác nhận thuốc kê bằng tên

- Đưa khung Xác nhận trước khi ký ngay dưới từng thuốc ở danh sách toa chính, có ô tên/đơn vị và checkbox; bỏ giới hạn chiều cao cuộn riêng làm khuất phần này. Trong cửa sổ voice, xác nhận nằm ngoài phần chỉnh sửa có thể gập.
- Ký khi thiếu xác nhận/đơn vị đưa con trỏ tới đúng ô còn thiếu trước khi mở hộp ký. Các vị trí dùng chung trạng thái và lưu vào cùng toa; không đổi API, schema hoặc điều kiện kiểm tra phía server.
- Hướng dẫn23 cập nhật vị trí mới. TypeScript/lint/production build và7 bước browser/API thật đạt: thấy ô trên danh sách chính, đưa focus đúng chỗ, đồng bộ hai vị trí, giữ sau reload, ký/hoàn tất. Ca mẫu đã cấp phát và kết thúc hàng chờ; đối chiếu chỉ đọc trên ca người dùng, không xác nhận/ký thay.

## 24/10/2026 — Toa giọng nói sửa trực tiếp và hoàn tất ca

- Bỏ khối “Kiểm tra thuốc nhận được” chặn lưu theo catalog; endpoint editable lưu mọi dòng có tên vào DRAFT, giữ nguồn/idempotency, không tự tạo mã hoặc master data. Số lượng JSON nguyên dạng3.0 được nhận chính xác, không làm tròn phân số.
- Thêm ô sửa tên/hàm lượng/số lượng/đơn vị/liều/tần suất/thời điểm/số ngày/chi tiết ngay trên đơn giấy. Lưu lại cùng toa, reload giữ chỉnh sửa; sửa tên bỏ mã cũ. Thuốc kê bằng tên cần bác sĩ xác nhận đã kiểm tra và đủ cách dùng trước khi ký; server kiểm lại. Thao tác sửa/xóa phân biệt đúng dòng kể cả nhiều dòng không có mã.
- Chưa lưu bản ghi thì Hoàn tất mở ô nhập toa; ký bị từ chối mở ngay ô sửa và thông báo server. Đã kiểm hai luồng trên ca tổng hợp qua AI/API/web thật: thuốc chưa có mã và thông tin đúng đủ → ký → hoàn tất; ca thử đã phát thuốc và rời hàng chờ qua sự kiện đúng quy trình. Không sửa các ca người dùng đang dùng.
- Common53 và Prescription123 kiểm thử đạt, không skip; TypeScript/lint/production build đạt,12 bước browser qua API lâm sàng thật (có giả lập riêng lỗi capability để kiểm sửa toa khi AI không sẵn sàng) và kiểm tra quyền mới. Cập nhật trang23/24, contract và mô tả JSONB; không đổi schema/khóa/model, không commit/push. Chuyên môn/micro vật lý/full R7 vẫn mở.
## 24/10/2026 — Sửa gói CA khiến iPhone không đăng nhập được

- Xác định bản22 thiếu asset CA dù cấu hình yêu cầu nạp CA; kiểm đăng nhập từ Mac trước đó không phát hiện lỗi bundle này. Bổ sung khai báo file CA trong pubspec của staging riêng, giữ CA và cấu hình ký ngoài Git, không bỏ xác minh HTTPS.
- Chạy bản chẩn đoán24 trực tiếp trên iPhone: HTTPS200, Secure Enclave/ký yêu cầu, API đăng nhập200, AuthService đăng nhập/đọc danh tính đều đạt. Cài đè và mở bản thường1.0.0(25), kiểm CA trùng file nguồn/chữ ký và loại entrypoint/tham số tài khoản chẩn đoán khỏi bản bàn giao. Không đổi mật khẩu, không gỡ app hoặc sửa backend.
- Bổ sung bước kiểm asset/hash/chữ ký trước cài tại trang11 để tránh lặp lại; Face ID/camera/GPS/push và nghiệm thu R7 đầy đủ vẫn mở.

## 24/10/2026 — Cài lại mobile R7 trên iPhone

- Đối chiếu nguồn mobile R7 với staging, build Release1.0.0(22), kiểm chữ ký, cài đè cùng bundle ID và mở thành công trên iPhone 11 Pro Max; không gỡ app hay sửa logic mobile/backend.
- Kiểm backend đang hoạt động và cầu nối HTTPS bằng CA của app từ Mac. Chưa nghiệm thu lại Face ID/camera/GPS/đăng nhập bằng thao tác trên điện thoại; provisioning bản22 vẫn hết hạn25/10 lúc15:04 giờ Việt Nam. Cập nhật trang11 với phiên bản và lệnh cài hiện tại.

## 24/10/2026 — Không gian nhập toa và Docker AI API

- Xác nhận adapter trùng checksum prototype; bật context catalog bệnh viện, đồng bộ cấu hình decode, thêm timing thực đo. Giữ15 thuốc active, không nhập catalog tham khảo thành thuốc được phép kê.
- Thêm cửa sổ nhập/audio/transcript và đơn giấy; tải/nghe lại, xem bằng chứng, mở editor thuốc hiện có. Sửa/reload giữ cùng toa; lấy lại transcript còn hạn qua API bằng metadata mã job/toa theo bác sĩ/ca, không lưu raw transcript/audio/token hoặc áp lại AI lên thay đổi đã sửa.
- Docker runtime image giới hạn context, non-root/read-only/cap-drop/health mTLS/tài nguyên. API trên18093, GPU worker giữ Mac18370; launcher kiểm owner/image/cổng, snapshot thêm descriptor. Không đổi schema/secret.
- Worker32/32,4 kiểm tra config/ownership Docker, TypeScript/lint/build đạt; audio thật qua container→DRAFT→sửa/reload, mic lifetime bằng MediaStream tổng hợp. Phép đo nhỏ chưa chứng minh chất lượng lâm sàng/tải production. Cập nhật trang01/23/25/26 và biên bản; chưa commit/push, full R7 OPEN.

## 23/10/2026 — Sửa lỗi đối chiếu toa giọng nói

- Sửa nhận nhầm mâu thuẫn PRN khi “khi cần” được nhắc lại bằng cùng điều kiện có triệu chứng; giữ nguyên điều kiện khác nhau là xung đột. Giữ câu sửa số lượng trên đúng thuốc đang đọc và nhận giới hạn liều tối đa ở câu tiếp theo.
- Giữ dòng thuốc được kê rõ nhưng chưa có trong catalog để báo cần đối chiếu, tránh bỏ sót khi còn thuốc khác đã khớp. Web hiển thị thuốc/hàm lượng gợi ý từ catalog và trường mâu thuẫn; sửa transcript xong xử lý lại, chưa tự ký hoặc tự chọn thuốc.
- Worker29/29 đạt; TypeScript/lint/build web đạt. Browser/API thật kiểm thiếu hàm lượng, thuốc ngoài catalog, xung đột thật, sửa revision→DRAFT→reload và server422 khi bỏ qua kiểm tra giao diện. Ca xác minh riêng đã hoàn tất; ca bác sĩ An vẫn đang khám, chưa có toa.
- Cập nhật trang01/23/25 và mốc nguồn. Runtime web/worker đã cập nhật, giữ khóa/model/DB schema; chưa commit/push. R7 đầy đủ vẫn OPEN; không chuyển chứng cứ candidate21/10 sang source mới.

## 23/10/2026 — Chuẩn bị dữ liệu voice và khung khám tối

- Qua API thật, thêm ngoại lệ22:00–23:00 ngày23/10 cho ROOM-01, hai slot30 phút/mỗi slot5 chỗ; giữ nguyên cửa sổ sáng/chiều và các ngày khác. Availability xác nhận cả hai slot còn chỗ lúc chuẩn bị.
- Tạo hai hồ sơ tổng hợp thuộc bệnh nhân demo; một lượt không hẹn đang khám bởi bác sĩ An, chưa có toa; hồ sơ còn lại để đặt lịch dự phòng. Hai lượt tiếp nhận sơ bộ ROOM-11 giữ chờ, không sửa ca cũ của bác sĩ A/B. Tài khoản và mã ca chỉ quản lý tại trang01.
- Cập nhật trang23 với cách mở ca, cho phép micro và đoạn đọc tổng hợp. Kiểm phiên web thật/nút ghi âm, worker readiness và job transcript nhận thuốc trong catalog; chưa nghiệm thu micro vật lý hoặc độ chính xác giọng nói. Không sửa code/schema, không lưu sẵn toa và không thay secret.

## 21/10/2026 — R7: bàn giao kỹ thuật và cổng nghiệm thu

- Thêm trang25, ma trận E01–E18 và bằng chứng gắn candidate; giữ OPEN với phần cứng/push/chuyên môn hoặc nhánh chưa kiểm đủ. Workflow deploy dừng khi thiếu nghiệm thu.
- Cập nhật runtime R7, iOS1.0.0(21), iOS15/Pods, Android release ký riêng; launcher không bắt buộc build giả lập để dùng iPhone.
- Bổ sung hướng dẫn503 upstream, kiểm backend/restore scratch, snapshot sau rollout và phục hồi sau reboot; không restore đè DB hoặc đổi key hiện có.
- Backend cuối đạt1.000/1.000 không skip; Flutter có15 skip ghi riêng; chưa commit/push R7.
- Kiểm chứng bổ sung E08/E09/E10/E15 bằng service thật và DB scratch: tiếp nhận/hoàn tất, bốn nhánh requeue cạnh tranh, lịch/slot/ngày nghỉ, toàn bộ KPI Analytics và broker replay/rebuild/JVM restart. Xung đột optimistic locking trả409 an toàn thay vì500; cập nhật trang09/25.
- Sửa sự kiện hủy đến trước xác nhận làm xuất hiện lại phiếu chờ: Queue V14 lưu dấu hủy bền vững, khóa xử lý theo mã lịch; DBML đồng bộ. Kiểm nâng V13→V14 với22 lịch hủy cũ, restart/concurrency và phát lại sự kiện thật. Kiểm E13/E14 gồm mất phản hồi, bàn giao/thu hồi điều phối, PDF, liên kết có consent và thu hồi quyền trên lịch đã có. Cập nhật trang03/09/25 và bằng chứng R7.
- Chuẩn hóa extension chứng chỉ leaf nội bộ AI/Analytics, giữ CA và khóa; kiểm Python3.14 strict đạt, lưu lại runtime/backup. Ghi đúng hạn provisioning bản21 tại trang11; không thay key Resend.

## 21/10/2026 — R6: trợ lý có nguồn và toa giọng nói local

- Thêm kho nguồn theo phiên bản, ADMIN nhập/thu hồi, DOCTOR rà soát; chatbot chỉ trích nguồn đã duyệt thuộc khoa, không còn fallback phác đồ mẫu.
- Server kiểm ngữ cảnh/phân công và lịch sử theo bác sĩ/ca; nội dung mã hóa và hết hạn.
- Web ghi âm → Lưu toa nháp → chỉnh cùng toa → ký riêng; Prescription chống trùng job/revision, giữ trường chi tiết và chặn ký khi còn thiếu.
- Cập nhật trang23/24, DBML và biên bản kỹ thuật. Chưa có tài liệu/giọng bác sĩ được chuyên gia nghiệm thu; chưa đóng toàn bộ R6. Chưa commit/push các thay đổi R6.

## 21/10/2026 — Gộp source để phát hành lên develop

- Hợp nhất backend/web R0–R5 và source app native từ các worktree; giữ nguyên các giới hạn nghiệm thu đã ghi.
- Giữ phần backend/worker toa giọng nói đã có ở checkout gốc, mặc định tắt; hướng dẫn chuyển sang trang23 để không trùng trang17 quản trị R1. Chưa triển khai luồng web ghi âm/lưu toa nháp hoặc đóng R6.
- Tài liệu và code được xuất bản cùng nhau; cấu hình private, khóa ký, model/dataset riêng và runtime vẫn ở ngoài Git.

## 21/10/2026 — R5: Analytics Service và dashboard quản trị

- Thêm trang22: KPI theo ngày/khoa/phòng, phân biệt phiếu tương lai với lượt đến, missed/requeue/review và chất lượng thời gian.
- Dashboard lấy dữ liệu vận hành qua Analytics, có bộ lọc Directory thật, biểu đồ, rỗng/lỗi/403; ADMIN đối soát và dựng lại có audit.
- Consumer chống trùng, đọc snapshot nguồn tối thiểu qua mTLS, backfill có cursor; giữ dữ liệu khi lỗi và hiển thị độ mới/coverage. Seed riêng có nhãn tổng hợp, không trộn REAL.
- Đồng bộ mục lục/chuẩn bị và launcher Mac có Analytics,15 đầu kiểm tra; không thay key Resend hay app iPhone. R0–R4 giữ chưa commit, R4 push Firebase/APNs còn chờ nghiệm thu.
- PostgreSQL/API/RabbitMQ/browser và production build web đã kiểm tra; tải lớn, triển khai production và reboot/restore toàn máy chưa nghiệm thu.

## 20/10/2026 — R3: hồ sơ và hành trình lâm sàng

- Thêm trang20, đồng bộ trang04–08/14: bác sĩ tải hồ sơ có quyền, native upload ngày chuẩn/tiến trình/hủy và lịch sử khám không hẹn.
- Đọc kết quả là thao tác xác nhận chủ động; không tự duyệt khi hoàn tất. Lượt đọc gắn phiếu gốc, hỗ trợ bàn giao ca không hẹn.
- Chọn tái khám bằng khoa/phân công và slot thật; báo riêng toa đã ký với lịch chưa tạo, retry không nhân đôi lịch/sự kiện.
- Hoàn tất giữ trạng thái lâm sàng đã lưu, đối soát Queue/Appointment khi lỗi thay vì báo thành công toàn bộ.
- iOS1.0.0(18) build/ký đạt; chưa xác nhận cài do iPhone chưa sẵn sàng. Kiểm thử picker/xem/chia sẻ vật lý, Android và push R4 còn ghi rõ chưa nghiệm thu.

## 20/10/2026 — R2: lịch phòng, tiếp nhận và hàng đợi

- Đối chiếu tên giữ dấu, chuẩn hóa chữ hoa/thường và khoảng trắng sau xác minh; số giấy tờ/ngày sinh và chấp thuận chính chủ vẫn bắt buộc.
- Thêm trang19: lịch phục vụ có phiên bản/ngày hiệu lực/ngoại lệ, capacity nhiều phòng và chính sách hàng đợi áp dụng thật.
- STAFF tìm/tạo hồ sơ tối thiểu và cấp lượt không hẹn; bác sĩ bắt đầu/hoàn tất theo phiếu, không cần lịch hẹn giả.
- Bổ sung luồng liên kết sau đối chiếu giấy tờ và chấp thuận của chính tài khoản bệnh nhân, xử lý trùng bằng trạng thái kiểm tra và thu hồi quyền.
- Thêm danh sách lỡ lượt, FRONT/BACK theo policy; tạm ngừng tiếp nhận vẫn cho xem/hoàn tất ca đang phục vụ.
- Mobile 1.0.0 (17): mục liên kết hồ sơ, hàng đợi theo đúng lịch đang mở, tải lại khi quay từ nền và nhãn hủy/chưa check-in. Đã cài/mở trên iPhone 11 Pro Max; không coi API/unit là nghiệm thu camera/GPS hoặc thao tác người dùng.
- R1 được người dùng chấp nhận chuyển đợt sau bằng chứng passkey ADMIN và phiên sinh trắc học thật; các kiểm tra chưa xác nhận riêng giữ ở trang18/R7.

## 20/10/2026 — Kết nối iPhone để nghiệm thu R1

- Nhận thiết bị vật lý và xác nhận app1.0.0(16); bridge HTTPS và danh mục khoa/phòng truy cập được.
- Thêm trang18 và mẫu chữ OCR tổng hợp để thử camera, sửa tay và consent mà không cần dùng giấy tờ thật.
- Ghi rõ runtime chưa có passkey ADMIN hoạt động: bước bootstrap/cấp khóa thật còn cần chủ thiết bị xác nhận; không thay bằng credential ảo hoặc session SQL.
- Operator cấu hình contact ADMIN demo theo hộp thư đã cung cấp, giữ backup private và audit; chuẩn bị grant bootstrap và một email được Resend chấp nhận. Cửa sổ enrollment thật chờ người nhận nhập mã và xác nhận hệ điều hành, không gắn passkey hoặc session giả.
- Các kết quả Face ID/camera/UI email/passkey thật vẫn chờ người thao tác xác nhận, chưa chuyển trạng thái R1 thành hoàn tất.

## 20/10/2026 — R1 tài khoản và quản trị

- Thêm hướng dẫn17: Identity quản lý danh sách/tạo/khóa/mở tài khoản nội bộ; phân công thực từ Directory, tiếp tục phần thiết lập còn dở, cấp passkey theo hai kênh.
- ADMIN cần passkey xác thực gần đây trước tạo/khóa/đổi quyền; không tự khóa/đổi quyền mình. Tài khoản mới không đăng nhập bằng mật khẩu demo.
- Sửa lỗi lưu mới hồ sơ bác sĩ; phân biệt Identity user ID và profile ID.
- Bệnh sử/hồ sơ lỗi có cảnh báo và thử lại; bỏ tuổi/giờ/mã EMR giả, chỉ báo DB luôn xanh. Cập nhật trang04 và16.
- Backend/web được kiểm thử với DB riêng; native giữ bản16. Cảm biến Face ID, camera/giấy tờ thật và passkey vật lý còn chờ nghiệm thu, chi tiết ở biên bản R1.

## 20/10/2026 — Hoàn tất chuẩn hóa R0, giữ app (16)

- Thống nhất nguồn yêu cầu/use case/kiến trúc và CURRENT/TARGET tại `.planning/architecture/`; cập nhật tham chiếu ở báo cáo/contract cũ.
- Chụp baseline backend/web/native và artifact private, ghi hash nguồn/migration/toolchain; build lại ở thư mục riêng, không đổi runtime hoặc cài app mới.
- Hướng dẫn13 bổ sung cách đối chiếu/khôi phục baseline và giới hạn chưa diễn tập DB restore; ghi điều kiện APNs/Firebase còn thiếu, không báo push đã nghiệm thu.
- R1–R7 còn theo kế hoạch; AI giữ đợt sau, định danh local + đối chiếu trực tiếp, không dùng lại VNPT.

## 19/10/2026 — Sửa Face ID/Keychain cũ và cải thiện đọc giấy tờ, bản (16)

- Sửa thao tác xóa từng khóa trên iOS không bị giới hạn bởi accessibility của bản mới; tái hiện lỗi cũ và kiểm tra bản sửa trực tiếp trên iPhone bằng dữ liệu thử riêng.
- Màn thiết lập Face ID đồng bộ danh sách thiết bị còn hiệu lực, bỏ metadata đã thu hồi nhưng giữ phiên mật khẩu; đang hoạt động hoặc lỗi mạng không bị xóa. Đăng ký đã thu hồi phải bật lại qua xác thực, không tự phục hồi.
- Đọc giấy tờ hỗ trợ nhãn thẻ mới/Fullname, số có khoảng trắng, ngày sinh dấu chấm/gạch ngang; thông báo rõ đã đọc trên máy và các trường cần bổ sung. Cập nhật mô tả quyền camera phù hợp luồng không selfie.
- Bản16 đã build/ký/cài/mở; Face ID khả dụng, khóa thử Secure Enclave ổn định qua hai lần mở và native OCR điền đủ ba trường từ ảnh tổng hợp. Chưa thay cho nghiệm thu quét mặt/camera/CCCD thật của người dùng.
- 233 Flutter full-suite và14 HTTP fixture chạy riêng đạt (247 lượt thực thi đạt); Android debug build đạt. Không gửi ảnh thật, không gọi VNPT và không đổi backend/DB/Resend trong lượt này.

## 19/10/2026 — Ngừng VNPT, đọc giấy tờ trên máy và đối chiếu trực tiếp, bản (15)

- Bỏ adapter outbound và thông tin kết nối VNPT khỏi runtime; API cũ trả410, bộ đếm VNPT không tăng trong kiểm thử mới.
- Đọc ảnh trên iPhone bằng Vision và Android bằng model OCR đóng gói; chỉ gửi số căn cước/họ tên/ngày sinh sau người dùng kiểm tra, không ảnh/selfie/địa chỉ/QR gốc. Có nhập/sửa tay.
- V17/DBML lưu thông tin chờ bằng mã hóa khóa riêng; STAFF/ADMIN đối chiếu ba điều kiện tại quầy, ghi nhật ký và xóa payload sau quyết định. Bệnh nhân hủy được yêu cầu; hết hạn7 ngày; không tự gộp hồ sơ.
- Thêm trang web staff/admin identity và menu. API/web thật với dữ liệu kiểm thử đạt; bản iPhone15 đã ký/cài/mở. Camera/OCR và giấy tờ gốc trên iPhone vẫn chờ người dùng xác nhận; không coi bài kiểm tra giả là xác minh danh tính thật.
- Hướng dẫn15 chuyển sang `15-doc-giay-to-va-doi-chieu.md`; đường dẫn VNPT cũ chỉ trỏ về trang hiện hành. Lượt gửi VNPT trước đây không tự bị xóa khi ngừng kết nối.

## 19/10/2026 — Kết nối VNPT thật, iPhone bản (14)

- Xác nhận token khớp dự án Free đang hoạt động, có đủ quyền kiểm tra giấy tờ/OCR/liveness/so khớp; bật hai Identity. Không mua/nâng gói hoặc thay key Resend.
- Chuẩn hóa tiền tố Bearer và kiểm tra cấu hình; sửa gửi lại multipart sau refresh, giữ khóa chống trùng; hiển thị lý do từ chối rõ hơn.
- Kiểm tra âm tính qua VNPT thật dùng hai request; ảnh không phải căn cước bị từ chối, gửi lại không tốn thêm. Chưa nghiệm thu ảnh căn cước/selfie thật.
- 247 test backend và 240 Flutter đạt; Android debug build đạt; iOS (14) build/ký/cài/mở trên iPhone thật. Một test demo cũ bỏ qua; các fixture HTTP có điều kiện đã chạy riêng.
- Ba email thật đăng ký/reset/thông báo: Resend báo Delivered; không ảnh/tệp đính kèm, OTP và grant một lần, thu hồi phiên cũ. Dùng DB/tài khoản thử tách riêng; hiển thị Gmail và UI iPhone vẫn chờ xác nhận.

## 19/10/2026 — Đợt 2, bản iPhone (13)

- Đăng ký hai bước bằng email; chỉ tạo tài khoản sau xác minh. V16 tách mã đăng ký/reset/cấp passkey; cập nhật DBML.
- Trang cấp và khôi phục passkey nhân viên qua ADMIN vừa xác thực bằng passkey + kiểm tra danh tính + hai mã riêng; có bootstrap operator, khóa dự phòng và chặn gỡ khóa cuối.
- Secure Enclave iOS/Android Keystore, chuyển liên kết khóa cũ giữ đăng ký Face ID và xử lý mất phản hồi; xác minh chữ ký ES256 trên iPhone thật bằng namespace test riêng.
- Khóa app sau 60 giây nền, idle bệnh nhân 30 phút/nhân viên 15 phút; thao tác người dùng mới gia hạn, refresh giữ tuổi xác thực gốc. Reset/thay quyền hủy cả quyền cấp passkey đang chờ.
- Theo dõi provider ID, webhook ký và trạng thái giao mail; không dùng logo ảnh đính kèm. Webhook công khai và inbox thật vẫn chờ cấu hình/nghiệm thu.
- Đã build/ký/cài/mở bản (13); kiểm thử WebAuthn dùng thiết bị ảo Chrome với Identity/DB thật tách riêng. Face ID và luồng reset hoàn chỉnh trên UI iPhone chưa được người dùng xác nhận; xem trang 16 và báo cáo kỹ thuật.

## 19/10/2026 — Tích hợp VNPT eKYC, iPhone bản (12), chờ tài khoản VNPT

- Thêm trang 15: đăng ký web VNPT, gói Free, ba thông tin kết nối giữ ngoài Git, cách xác minh trên mobile và xử lý hạn mức.
- Phân biệt 100 requests với 100 lượt xác minh; trần cục bộ không đại diện số dư VNPT. Một luồng đầy đủ dùng tối đa tám request outbound.
- Source có giao diện ba bước, đồng ý chuyển ảnh, backend kiểm tra thật theo contract VNPT, quota bền vững và chống gửi trùng. Endpoint một ảnh cũ ngừng trả mock (410).
- Release iOS (12) đã build/ký/cài/mở trên iPhone; Identity đã triển khai V15 trên DB loopback. 185 test backend, 211 Flutter đạt (13 bỏ qua), 4 nhóm API thật đạt; chưa phát sinh request VNPT thật. Chưa nghiệm thu tenant VNPT thật, SDK native/NFC và camera eKYC trên iPhone.

## 19/10/2026 — Đợt 1, bản iPhone (11)

- Tải/mở/chia sẻ tệp hồ sơ bằng phiên có quyền, tiến trình/hủy và dọn tệp tạm khi đổi phiên/khởi động mới.
- Thêm Thiết bị sinh trắc học và thu hồi đăng ký; giữ đúng phạm vi khác với danh sách mọi phiên.
- Bảng giá từ Directory API; ADMIN quản trị tại `/admin/services`; Appointment lưu báo giá/phiên bản khi đặt, từ chối giá cũ/dịch vụ ngừng hoạt động.
- Ngừng danh bạ bác sĩ hardcode cũ; chặn cờ mock/demo trong Release. Giữ dữ liệu test trong môi trường riêng.
- Đã cài/mở 1.0.0 (11), kiểm tra API thật và web; thao tác trình xem/chia sẻ iOS và UI native mới còn chờ người dùng xác nhận. Xem hướng dẫn 14. AI để sau.

## 19/10/2026 — Tinh gọn màn đăng nhập iPhone, bản (10)

- Bỏ nút “Đăng nhập bằng cách khác”; dùng biểu tượng Face ID/vân tay cạnh ô mật khẩu. Giữ đăng nhập bằng mật khẩu, quên mật khẩu và đổi tài khoản.
- Đã build/cài đè/mở CareFlow 1.0.0 (10) trên iPhone 11 Pro Max; 9 kiểm tra giao diện đăng nhập hiện có đạt. Thao tác Face ID trên cảm biến thật vẫn cần người dùng xác nhận.

## 19/10/2026 — Cài bản bảo mật (9) và cập nhật backend test

- Đã cài đè/mở CareFlow 1.0.0 (9) trên iPhone 11 Pro Max; giữ bundle và dữ liệu app, không gỡ ứng dụng.
- Cập nhật 12 tiến trình backend test trên Mac; V13/V14 áp dụng trên DB loopback đã sao lưu, không truy cập DB remote. Outbox dùng khóa private riêng; giữ nguyên Resend key theo yêu cầu.
- Sửa namespace Gateway Spring Cloud `server.webflux`, xác minh lại TLS/mTLS và endpoint iPhone; 14 nhóm API bảo mật thật đạt.
- Chưa nghiệm thu Face ID trên cảm biến/nhận OTP email/reset hoàn chỉnh/backup-restore; web và hạ tầng production chưa được phát hành đồng bộ. AI để sau.

[Quay về mục lục](README.md)

## 19/10/2026 — Bản vá bảo mật sau đánh giá sản phẩm

- Ngừng câu hỏi bí mật; reset email thu hồi cả passkey/thiết bị/phiên. Chặn STAFF/ADMIN dùng API hồ sơ đầy đủ ngoài quyền và giảm quyền quản trị trên toa.
- Web chuyển refresh token sang cookie HttpOnly và access token trong memory, thêm CSP nonce và CSRF; cập nhật dependency và workflow secure.
- Thêm outbox email mã hóa, quota/rate limit, thời hạn phiên tuyệt đối, key rotation, kiểm tra/scanner/quota file và chặn AI/eKYC giả lập/đăng ký chưa xác minh trên production.
- Bổ sung hướng dẫn 13 về điều kiện chuyển đổi; source chưa commit/push/deploy và chưa cài lại iPhone. Phần cứng, key Resend mới, onboarding nhân viên và vận hành hạ tầng thật còn cần nghiệm thu; không coi là toàn bộ bảo mật production đã hoàn tất.


## 18/10/2026 — Thu gọn đăng nhập Face ID trên điện thoại

- Release 1.0.0 (8) tự điền tài khoản đã nhớ, thu hẹp ô mật khẩu và đặt icon khuôn mặt/vân tay bên cạnh; vẫn nhập mật khẩu được.
- Thêm **Dùng tài khoản khác**; sửa tài khoản sẽ xóa mật khẩu đang nhập, mở rộng ô mật khẩu và ẩn icon của tài khoản cũ. Tải chậm/hủy Face ID không ghi đè tên vừa nhập.
- 52 kiểm thử hồi quy mobile đạt, gồm 9 trường hợp màn đăng nhập; chữ lớn/bàn phím trên màn hình nhỏ không tràn ngang. Đã ký/cài đè/mở trên iPhone, giữ đăng ký Face ID từ Release 7; chờ người dùng nghiệm thu giao diện và Face ID thật. Source chưa commit/push.

## 18/10/2026 — Giữ đăng ký Face ID sau đăng xuất

- Tách đăng ký thiết bị V12 khỏi phiên: đăng xuất thu hồi phiên; Face ID/vân tay mở khóa thông tin riêng để server cấp phiên mới. Không lưu mật khẩu hoặc giữ refresh token đã đăng xuất. Đăng ký 90 ngày, thu hồi khi tắt, reset mật khẩu hoặc đăng xuất toàn bộ.
- Cùng tài khoản đăng nhập mật khẩu/câu hỏi vẫn giữ đăng ký; đổi tài khoản xóa thông tin cục bộ cũ. Thêm nút Face ID trực tiếp trên màn đăng nhập và giữ các form xác thực khi quay lại từ nền.
- Bản Release 1.0.0 (7) đã ký/cài/mở trên iPhone. Cần bật lại Face ID một lần sau nâng cấp. Ba vòng logout→login và hai Identity đã kiểm tra bằng API thật; cảm biến/UI iPhone vẫn cần người dùng nghiệm thu. Source chưa commit/push.

## 18/10/2026 — Xác thực mã trước khi tạo mật khẩu, bỏ ảnh đính kèm

- Tách màn nhập/xác thực mã và màn tạo mật khẩu mới. API verify cấp quyền ngẫu nhiên tồn tại 5 phút; V11 chỉ lưu hash. Xác thực mã không đổi mật khẩu/phiên; API reset từ chối khi chưa verify, sai thiết bị, hết hạn hoặc dùng lại quyền.
- Thay logo CID bằng thương hiệu HTML trong cả thư mã và thư thông báo, không gửi ảnh hoặc tệp đính kèm. Email cũ không tự thay đổi; cần kiểm tra thư mới.
- Cập nhật backend, ký/cài/mở iPhone Release 1.0.0 (6). Kiểm thử tự động và API thật qua hai Identity/Resend test sink đạt; nhận thư cũ đã có bằng chứng Gmail, thư mới và UI chia bước cần người dùng nghiệm thu lại. Không commit/push.

## 18/10/2026 — Quên mật khẩu bằng mã email trên app native

- Bổ sung luồng email → mã 6 số/mật khẩu mới → đăng nhập lại; chỉ dùng Resend với sender CareFlow <careflow@supersignal-resend.id.vn>. Câu hỏi/passkey không còn đặt lại mật khẩu; các API cũ trả 410.
- Thêm bảng mã băm V10, hiệu lực 5 phút/một lần dùng, 5 lần sai, gửi lại sau 60 giây và tối đa 5 yêu cầu mỗi email/giờ; thu hồi toàn bộ phiên sau reset. Không seed OTP, không đưa API key vào source/app.
- Cập nhật Identity/Gateway runtime, ký/cài/mở iPhone Release 1.0.0 (5); giữ màn nhập mã khi chuyển sang Mail và vẫn khóa phiên sinh trắc học cũ. Source/runtime chưa commit/push.
- Đã kiểm tra backend tự động, giao dịch/race trên PostgreSQL riêng và luồng thật qua hai Identity với Resend test sink; nhận thư cá nhân và reset qua UI iPhone còn chờ nghiệm thu. Web/Mobile Emulator chưa chuyển UI khôi phục sang email; đã nêu phạm vi ở trang 02 và 12.

## 18/10/2026 — Đưa phương thức đăng nhập lên app native

- Chuyển giao diện chọn phương thức/câu hỏi/bảo mật từ giả lập vào Flutter mobile; thay browser passkey bằng mở khóa phiên qua sinh trắc học native, tự nhận Face ID/Touch ID/sinh trắc học khả dụng.
- Giữ refresh trong kho yêu cầu sinh trắc học; phiên hoạt động ở bộ nhớ, khóa khi trở lại từ nền, xóa thiết lập khi đăng xuất; không lưu mật khẩu hoặc câu trả lời.
- Nối API thật cho lưu câu hỏi, đăng nhập và khôi phục mật khẩu. Backend runtime security-integration vẫn cần thiết; không sửa giả lập/schema.
- Đã cài/mở Release 1.0.0 (4) lên iPhone, build APK Android kiểm tra thành công, 36 kiểm tra tự động đạt và API câu hỏi/khôi phục thật từ Mac đạt. Bổ sung trang 12, nêu rõ Face ID/câu hỏi trên UI điện thoại và cảm biến Android còn cần nghiệm thu trực tiếp. Source mobile chưa commit/push.

## 18/10/2026 — Khôi phục kết nối iPhone khi IP Mac đổi

- Phát hiện IP Wi-Fi chuyển từ `192.168.1.9` sang `192.168.1.10` trong khi bản app cũ vẫn gọi địa chỉ cũ.
- Cập nhật cấu hình bản Release 1.0.0 (3) sang `MacBook-Pro-cua-DangKhoii.local`, cầu nối nghe IPv4/IPv6; giữ CA và xác minh TLS.
- Đã ký/cài/mở bản (3) trên iPhone; kiểm tra sáu bước API qua tên máy từ Mac đều HTTP 200. Đăng nhập trên iPhone vẫn cần xác nhận trực tiếp. Cập nhật điều kiện cùng Wi-Fi/mDNS và cách build lại ở trang 11.

## 18/10/2026 — Sửa xác thực và HTTPS của bản iPhone

- Bổ sung DPoP ES256 cho API/refresh, giữ khóa riêng trong secure storage theo Gateway; đóng gói CA công khai trong bản app test và giữ xác minh TLS.
- Kiểm tra 8 ca về chữ ký/contract/thông báo lỗi; đăng nhập, đọc hồ sơ, làm mới phiên và đăng xuất qua Gateway thật từ Mac đều HTTP 200 với tài khoản demo hiện hành.
- Đã ký/cài/mở Release 1.0.0 (2) trên iPhone 11 Pro Max iOS 18.1.1. Native runner còn gặp lỗi kết nối tới Mac; quyền Mạng cục bộ/cùng Wi-Fi và đăng nhập thành công trên iPhone chưa được xác nhận.
- Cập nhật trang 11: CA nằm trong app, quyền Mạng cục bộ và cách cài bundle đúng đường dẫn Xcode 27. Source ở nhánh mobile riêng, chưa commit/push; không đổi mật khẩu, reset DB hoặc chỉnh backend.

## 18/10/2026 — Cài bản iPhone độc lập

- Bổ sung trang 11 cho bản Flutter iOS gốc tại `develop@e5fc9c1`: kết nối iPhone, Personal Team, cài Release và mở từ biểu tượng.
- Ghi rõ bản build nằm ngoài Git, cấu hình API thật qua cầu nối HTTPS trên Mac và cách cài/gỡ CA thử nghiệm. Không đưa khóa TLS, Apple Account hoặc token vào repo.
- Đã ký và cài CareFlow 1.0.0 (1), bản Release ARM64, lên iPhone 11 Pro Max iOS 18.1.1. Chữ ký/entitlement khớp provisioning profile, hạn 25/10/2026; iOS đang yêu cầu người dùng tin cậy nhà phát triển trước khi mở app.
- Kiểm tra HTTPS health `200 UP`, API chưa đăng nhập `401` và WebSocket upgrade `101` trên Mac. Chưa nghiệm thu mở app hoặc kết nối backend trên iPhone thật; CA HTTPS còn cần cài/tin cậy, và các thay đổi riêng của giả lập trình duyệt chưa được đồng bộ vào bản native.

## 17/10/2026 — Hiện đầy đủ nút thêm thuốc, lưu/ký và hoàn tất

- Sửa lớp hiển thị của khung thêm thuốc, thanh thao tác và các hộp thoại khám để không bị vùng cuộn, thanh đầu trang hoặc trợ lý nổi che khuất.
- Giữ tiêu đề và nút Hủy bỏ/Xác nhận thêm ở hai đầu khung; chỉ phần nhập liệu cuộn. Thanh lưu/ký/hoàn tất tự xuống dòng ở cửa sổ hẹp.
- Kiểm tra vị trí và vùng bấm trên năm kích thước từ 800×500 đến 1440×800, gồm kích thước tương đương phóng to trình duyệt. Đã thêm thuốc và lưu toa nháp qua UI/API thật; hộp xác nhận ký hiện đủ nút.
- Bổ sung bước Xác nhận thêm trước Lưu nháp ở trang 06; làm rõ ca hoàn tất/toa đã ký sẽ khóa hoặc ẩn nút theo nghiệp vụ. Cập nhật lượt NOI-006; không mở lại ca NOI-003 đã hoàn tất.

## 17/10/2026 — Khôi phục luồng demo chính An / STAFF / Mobile

- Đối chiếu Web với `origin/develop` (`e5fc9c1`), giữ chức năng tiếp nhận, gọi/khám, kê toa và phát thuốc hiện có.
- Sửa STAFF/KTV bị 403 khi mở trang Tổng quan vốn có phần riêng theo vai trò; các trang bác sĩ/ADMIN vẫn được bảo vệ.
- Hiện thông báo cố định và nút Vào ca khám khi bác sĩ còn ca IN_PROGRESS, giữ quy tắc một ca đang khám.
- Hủy Consultation thử rỗng từ 16/10 bằng API của bác sĩ phụ trách; hủy lịch Ngoại cũ qua Mobile. Không reset DB/hàng đợi.
- Kiểm tra NOI-001 đến khám/ký toa/hoàn tất/phát thuốc trên API/DB thật. Chuẩn bị NOI-003 qua mobile và STAFF duyệt; lượt đã được gọi/bắt đầu trong lúc tiếp tục demo nên giữ IN_PROGRESS và hướng dẫn Vào khám, không reset trạng thái.
- Bộ demo chính đặt ở trang 01; bộ ROOM-11 giữ để đối chiếu các ca E2E trước đó. Mỗi vai trò dùng hồ sơ trình duyệt riêng.

## 17/10/2026 — Sửa phiếu hồ sơ người thân và danh sách tiếp nhận

- Sửa mobile báo không có quyền sau khi đặt cho hồ sơ thứ hai cùng tài khoản, chuyển đúng hồ sơ đã chọn và liệt kê lịch của các hồ sơ thuộc tài khoản.
- Khôi phục phiên khi tải lại trực tiếp màn chính/tab Lịch khám và trang chi tiết, tránh báo sai quyền hoặc danh sách rỗng trước khi xác thực xong.
- Tách API danh sách tiếp nhận, gồm phiếu chờ check-in, khỏi hàng đợi gọi khám chỉ gồm lượt đủ điều kiện.
- STAFF tự chọn phòng được phân công, hiện lỗi tải rõ ràng và tự cập nhật danh sách. Trang bác sĩ tự cập nhật sau tiếp nhận.

## 17/10/2026 — Làm rõ phạm vi tái khám khi cập nhật slide

- Đối chiếu script kiểm thử: lịch tái khám được tạo qua API xác thực và xem trên giao diện mobile. Chưa kiểm chứng thao tác tạo lịch qua Web.
- Trang 08 chỉ hướng dẫn xem mẫu lịch tương lai đã có; không mô tả thao tác tạo qua UI chưa được nghiệm thu.

## 17/10/2026 — Đồng bộ khung đăng nhập web

- Dùng chung banner bệnh viện tím và logo gốc giữa đăng nhập, đổi hình thức đăng nhập, quên mật khẩu và thiết lập bảo mật.
- Đồng bộ nền, độ rộng form, ô nhập và nút; banner trái giữ vị trí khi cuộn các form dài trên desktop.
- Giữ các bước chọn phương thức, quay lại và xác thực qua API thật.

## 17/10/2026 — Giữ giao diện đăng nhập web ban đầu

- Theo điều chỉnh của người dùng, khôi phục banner, logo, bố cục hai cột, form và nút đăng nhập Hospital Web ban đầu.
- Hai liên kết đổi hình thức đăng nhập/quên mật khẩu được bổ sung nhẹ dưới nút đăng nhập: chữ nhỏ, biểu tượng nét mảnh, hover tím nhạt và hỗ trợ focus bàn phím.
- Giao diện Mobile Emulator và các màn phương thức/khôi phục vẫn theo bản cập nhật trước.

## 17/10/2026 — Thiết kế lại UI/UX đăng nhập

- Tham khảo Google Passkey UX và FIDO: thẻ phương thức có biểu tượng/mô tả ngắn, quản lý khóa có ngày thêm, thao tác hủy và đổi phương thức rõ ràng.
- Đồng bộ các màn đăng nhập, chọn phương thức, khôi phục và thiết lập bảo mật; mobile theo tông xanh CareFlow, Hospital Web theo tông tím.
- Tách bước lựa chọn khỏi form, làm gọn bộ chọn câu hỏi, bổ sung thông báo lỗi/thành công và màn hoàn tất khôi phục. Hai hàng liên kết nằm dưới nút đăng nhập.
- Cập nhật thao tác tại trang 02; kiểm tra API thật và layout màn hình hẹp/phóng chữ. Không thay đổi API, schema hoặc quy tắc xác thực backend.

## 17/10/2026 — Bỏ MFA, đăng nhập thay thế và kiểm thử E2E thật

- Gỡ MFA/TOTP; thêm hai dòng đổi hình thức đăng nhập/quên mật khẩu trên Web và Mobile Emulator, câu hỏi bí mật và WebAuthn passkey thật. Ghi rõ sinh trắc học vật lý chưa nghiệm thu.
- Tạo bộ 12 tài khoản, hồ sơ/phân công riêng trong DB thật; chạy ba ca khám đến phát thuốc, hủy lịch, các nhánh bàn giao, hồ sơ gia đình/upload/download, thông báo và 403.
- Sửa danh mục CLS dùng API/DB, resume cùng ca từ lượt đọc kết quả, chặng queue ban đầu/đọc kết quả và điều kiện kết quả đã đọc trước hoàn tất.
- Sửa hoàn tất không ghi lại toa đã ký và dừng khi lưu thất bại; thử bằng cách dừng/khởi động lại service thật trên ca riêng.
- Sửa tên bệnh nhân trên form upload và tải tệp thực tế; cập nhật kết quả kiểm thử, phạm vi thanh toán/GPS/native push.
- Đối chiếu tái khám sau bàn giao: quyền đọc liên dịch vụ và bác sĩ phụ trách phải còn hoạt động đúng khoa/phòng.
- Source/runtime ở worktree tích hợp, thay đổi chưa commit/push; hướng dẫn ở gốc repo cũng được đồng bộ.

## 16/10/2026 — Gom hướng dẫn về một chỗ

- Tạo thư mục gốc `huong-dan-su-dung/` và mục lục theo thứ tự thao tác.
- Chuyển hướng dẫn E2E cũ của Mobile Emulator và hướng dẫn bàn giao về đây; đường dẫn cũ giữ liên kết chuyển tiếp.
- Bổ sung chuẩn bị Mac, tài khoản, MFA hai bước, đặt lịch/check-in, khám, CLS, toa/quầy thuốc, bàn giao, sau khám, xử lý lỗi và cách nghiệm thu.
- Đối chiếu bàn giao với 28 kiểm tra UI, cập nhật màn lỗi 403/404, toa nháp riêng của C và trạng thái cuối B phụ trách.
- Ghi rõ runtime/nhánh áp dụng và các nhánh nghiệp vụ chưa được nghiệm thu đầy đủ.
- Bổ sung quy tắc bắt buộc cập nhật hướng dẫn cùng commit/PR khi sửa hành vi người dùng; không duy trì hướng dẫn song song.

## 20/10/2026 — R4: thông báo và đồng bộ native

Thêm hướng dẫn 21: inbox toàn tài khoản, lịch sử phân trang, kiểm tra quyền khi mở tài nguyên, tải bù reconnect/resume, vòng đời token/session và các ca nghiệm thu push. Push APNs/FCM thật vẫn cần cấu hình/provisioning; xem biên bản R4 trước khi đánh dấu đạt. Cập nhật mốc cài bản19 trong trang11/18/20 và dữ liệu fixture tại trang01; không thay đổi credential demo.

## 21/10/2026 — R4: khóa phiên và thao tác thông báo chờ

Cài/mở iOS1.0.0(20); giữ thao tác mở thông báo qua chuyển nền/khóa để kiểm tra lại sau xác thực, bỏ binding khác tài khoản. Khóa UI ngay trước cleanup credential. Cập nhật trang01/11/18/20/21; thêm biên bản21/10. Mobile272 test đạt,15 bỏ qua; push thật vẫn chưa nghiệm thu do thiếu cấu hình Firebase/APNs.
