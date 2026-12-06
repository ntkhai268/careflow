# Kế hoạch E2E mobile, web và RAG

**Mục tiêu:** Chạy một lượt khám thật xuyên suốt trên Android và web, chụp từng bước và kiểm tra các tình huống biên; sửa lỗi tái hiện được và chạy lại.

**Nguồn yêu cầu:** `C:/Users/KHAI/Downloads/fullflow_e2e_mobile_web_plan.md`; yêu cầu trực tiếp dùng nhánh `feature/khai/enhance-rag` ưu tiên hơn đề xuất tách nhánh trong tài liệu.

**Môi trường:** Android Emulator, Flutter, Doctor Web/Next.js, gateway và các Java service, PostgreSQL và RabbitMQ Docker, RAG worker. Chỉ ghi dữ liệu thử vào các CSDL sao chép `cfe2e_1203_*`; ghi rõ mọi fixture. Không stage, commit hoặc push.

## Điều kiện chung

- [ ] Kiểm tra nhánh, các thay đổi có sẵn, dung lượng RAM và trạng thái tiến trình; giữ nguyên dữ liệu và thay đổi của người dùng.
- [ ] Khởi động PostgreSQL, PostgreSQL AI, RabbitMQ riêng; xác nhận tên CSDL, cổng và service đích trước khi ghi.
- [ ] Khởi động gateway và service theo thứ tự phụ thuộc; kiểm tra health và gọi thực tế qua gateway, kiểm tra xác minh chủ hồ sơ qua mTLS với chứng chỉ và khóa đúng/sai. Health 200 không đủ chứng minh kết nối.
- [ ] Khởi động Android, web và RAG theo từng pha phù hợp tài nguyên. Tạo dữ liệu giả cho ngày chạy, dùng ca khám hợp lệ; ghi lại ID bệnh nhân, lịch hẹn, lượt, ca khám, CLS và đơn thuốc trong báo cáo.
- [ ] Không dùng các ảnh ngày trước hay các bệnh nhân khác để chứng minh một luồng liên tục; che hoặc không chụp mật khẩu và token.

## Kịch bản chính và ảnh

Mỗi bước: thao tác qua giao diện, đối chiếu trạng thái thực tế và ID, chụp ảnh ngay sau thao tác, ghi PASS/FAIL và đường dẫn ảnh. Mỗi bước con của đặt lịch cần ảnh riêng; chụp thêm trạng thái lỗi nếu có.

| Bước | Thực hiện và kiểm chứng | Ảnh tối thiểu |
|---|---|---|
| 1 | Bệnh nhân đăng nhập; tên và tài khoản chính xác | Đăng nhập, trang chủ |
| 2 | Mở hồ sơ, BHYT và hồ sơ sức khỏe; so khớp hồ sơ mẫu | Hồ sơ, sức khỏe |
| 3 | Chọn hồ sơ, khoa, ngày giờ hợp lệ, xác nhận; đối chiếu lịch CONFIRMED | Mỗi bước đặt lịch, kết quả, phiếu và QR |
| 4 | Staff tiếp nhận đúng lịch; đối chiếu lượt và trạng thái mobile | Staff tiếp nhận, mobile chờ |
| 5 | Bác sĩ gọi đúng lượt và mở ca; kiểm tra mobile | Hàng đợi, ca khám, mobile được gọi |
| 6 | Nhập sinh hiệu/lâm sàng; hỏi RAG trong phạm vi và ngoài phạm vi; kiểm tra nguồn/cảnh báo hoặc từ chối | Ca khám, hai câu trả lời |
| 7 | Chỉ định CLS; lab nhập và phát hành kết quả; kiểm tra RESULT_REVIEW và mobile | Chỉ định, kết quả lab, mobile |
| 8 | Bác sĩ đọc kết quả, kê đơn hợp lệ, hoàn tất; kiểm tra EMR và đơn | Đơn, hoàn tất khám |
| 9 | Dược phát đúng đơn; mobile hiển thị kết quả, thuốc, thông báo | Phát thuốc, kết quả, đơn thuốc, thông báo |

## Ma trận tình huống biên

- [ ] Đăng nhập sai, hết phiên/refresh, chuyển tài khoản: thông báo phù hợp, không lộ dữ liệu tài khoản cũ.
- [ ] Lịch giờ quá khứ, thiếu trường, ca đã kín/đặt trùng, gửi hai lần: không tạo bản ghi trùng và hiển thị lỗi dễ hiểu.
- [ ] Phiếu không tồn tại, tài khoản khác truy cập, backend 503: phân biệt 404/403/lỗi dịch vụ; không hiển thị sai là không tìm thấy.
- [ ] Check-in lặp, sai lịch hoặc sai ngày; gọi lượt rỗng và thao tác đồng thời: trạng thái nhất quán, không cấp lượt trùng.
- [ ] CLS thiếu dữ liệu, chưa phát hành, phát hành lặp; đơn thiếu thuốc/liều hoặc phát thuốc lặp: chặn trạng thái không hợp lệ, không lộ kết quả chưa phát hành.
- [ ] RAG hỏi trong/ngoài phạm vi, thiếu nguồn hoặc dịch vụ không sẵn sàng: ghi chính xác phản hồi, không đánh dấu đạt nếu thiếu nguồn/cảnh báo yêu cầu.
- [ ] Mobile màn hình nhỏ, chữ dài, loading/empty/error, quay lại/refresh, mạng và WebSocket gián đoạn: không tràn, không mất quyền riêng tư, khôi phục hoặc báo lỗi rõ ràng.
- [ ] Kiểm tra phân quyền các vai trò đối với trang và API không được phép; xác minh trang 403 và không lộ dữ liệu.

## Sửa lỗi và nghiệm thu

- [ ] Với mỗi lỗi: lưu ảnh/log và bước tái hiện; dùng GitNexus truy vấn và impact trước khi sửa, cảnh báo HIGH/CRITICAL; UNKNOWN phải đối chiếu tìm kiếm văn bản. Viết test hồi quy phù hợp, sửa tối thiểu và chạy lại ca trên giao diện.
- [ ] Nếu sửa chức năng, đồng bộ hướng dẫn trong `huong-dan-su-dung/` và changelog theo quy tắc dự án; ghi rõ nếu thư mục chưa khả dụng.
- [ ] Chạy `flutter analyze`, `flutter test`, `npm run build` và test của các backend đã sửa; ghi số pass/skip/fail, không coi skipped là pass.
- [ ] Chạy GitNexus `detect-changes --scope all`; không coi kết quả partial/truncated hay thiếu process là xác nhận đầy đủ.
- [ ] Lập báo cáo trong `docs/e2e-evidence/` gồm bảng từng bước và từng edge case, trạng thái, ảnh, ID liên kết, fixture, lỗi/sửa và giới hạn; cập nhật `docs/SESSION_HANDOVER.md`. Chỉ đánh dấu hoàn tất khi mọi bước yêu cầu thực sự được xác nhận.

## Kết quả tiếp tục 04/12/2026

Các ca API dưới đây chạy trực tiếp qua gateway `localhost:8080` với token DPoP từ tài khoản demo trên bản sao CSDL E2E. Không ghi token vào log. Đây là kiểm tra API, không thay cho ảnh thao tác UI.

| Ca | Kết quả | Ghi chú |
|---|---|---|
| Bệnh nhân xem lịch NOI-007 của mình | PASS, HTTP 200 | Lịch `fcf0dab5-e2c8-4f75-ab30-70c52a3ef795`. |
| Bệnh nhân vào API ngữ cảnh bác sĩ / dashboard tiếp nhận | PASS, HTTP 403 | Không đổi dữ liệu. |
| STAFF tạo lịch; STAFF gọi lượt khám | PASS, HTTP 403 | Chặn đúng vai trò tại API. |
| Đặt lịch quá khứ; thiếu ngày | PASS, HTTP 400 | Bị từ chối trước khi lưu. |
| Đặt lịch thiếu `Idempotency-Key` | PASS, HTTP 400 | Bị từ chối trước khi lưu. |
| Gửi lặp cùng khóa và cùng payload | PASS, HTTP 201 cả hai lần, cùng ID | Lịch thử `24d29a96-b9f9-448d-bdd4-5a986ac96da9`. |
| Dùng lại khóa với payload khác | PASS, HTTP 409 | Không tạo lịch thứ hai. |
| Hủy lịch thử và đọc lại | PASS, HTTP 200; trạng thái `CANCELLED` | Không để lại lịch thử đang hoạt động trong bản sao. |
| Check-in mã không tồn tại | PASS, HTTP 404 | Không tạo queue entry. |
| Gọi API không có xác thực | PASS, HTTP 401 | Bị chặn tại gateway. |
| Web E2E đăng nhập và định tuyến AI | PASS, 4/4 | Gồm đăng nhập sai, token giả cũ, URL gateway mặc định và URL AI cấu hình riêng. |

Kiểm tra khung giờ ngày 05/12 trả HTTP 200 với 16 khung giờ và số chỗ còn lại; chỉ dùng để chọn ca thử idempotency. Các request API trên chưa có ảnh UI riêng. Ca đặt lịch dùng để thử khóa đã được hủy như ghi ở trên.

### Còn thiếu để nghiệm thu

- Chưa xác nhận quét QR bệnh viện qua camera hoặc luồng QR qua UI.
- RAG trong phạm vi vẫn dùng fallback vì môi trường không có khóa LLM; chưa đạt tiêu chí câu trả lời lâm sàng có nội dung và nguồn.
- Retry check-in đồng thời tại CHECKED_IN và retry finalize của LAB đã REVIEWED đều trả 200, không đổi dữ liệu. Chưa test race chuyển WAITING → CHECKED_IN hoặc phát hành CLS lần đầu đồng thời; CLS chưa công bố, mất mạng/WebSocket, refresh token, màn hình nhỏ và nội dung dài vẫn chưa nghiệm thu. Phát thuốc lặp trên đơn DISPENSED bằng cùng nhân viên trả 200, không đổi timestamp/trạng thái queue.
- Một số ảnh web NOI-007 trùng byte với NOI-006; chúng không được dùng làm bằng chứng riêng. Cần chụp lại các bước này để hoàn tất dải ảnh duy nhất cho toàn flow.
- `huong-dan-su-dung/` vẫn bị skip-worktree và không có trong checkout; chưa đồng bộ được hướng dẫn chuẩn.

### Bằng chứng web live bổ sung 04/12/2026

- Playwright dùng Chrome headless, context riêng; login bác sĩ qua gateway trả HTTP 200. Trang ca `90d55670-c4b0-468f-bc61-44417f1afc4a` hiển thị trạng thái hoàn tất/chỉ xem. Logout qua proxy trả 200, quay về `/login`, cookie refresh đã bị xóa.
- Đã chụp ảnh mới 125–131 và thêm vào [gallery](../../docs/e2e-evidence/2026-12-04/GALLERY.md): dashboard bác sĩ, sinh hiệu/toa, lâm sàng, chẩn đoán, CBC đã đọc, EMR, tab RAG. 126–131 là các tab của cùng ca hoàn tất; xác nhận trạng thái cuối chứ không chứng minh thao tác chuyển trạng thái. Các ảnh web NOI-007 cũ 102, 104–108, 112 vẫn trùng NOI-006 và không được dùng làm ảnh bước thao tác.
- Không có page error/API 5xx trong phiên chụp. Capability AI trả HTTP 200, `voicePrescription=false`, `clinicalEvidence=true`. Thông báo 503 trong ảnh 21 không tái hiện được; chưa xác định nguyên nhân cũ. Voice đang tắt nên luồng đó chưa nghiệm thu.
- Còn thiếu ảnh thao tác CLS/đơn/phát thuốc theo từng bước, xác nhận phát thuốc trực tiếp trên UI, quét QR, câu RAG có LLM, concurrency/retry, lỗi mạng/WebSocket, refresh token, màn hình nhỏ và văn bản dài. Vì vậy fullflow chưa nghiệm thu.

- Edge case mới: gọi lại API phát thuốc bằng chính STAFF đã phát đơn NOI-007 trả HTTP 200 idempotent; `DISPENSED`, `dispensedAt` và queue `COMPLETED` không đổi. Bác sĩ mở `/staff/checkin` nhận trang 403, không gọi API queue và không lộ hồ sơ; ảnh `132-web-live-doctor-403-staff.png`. Kết quả edge-case chi tiết ở báo cáo E2E.

- Check-in concurrency: hai POST đồng thời cho `NOI-002` đã `CHECKED_IN` trả HTTP 200 cùng `entryId`; trạng thái, `checkedInAt` và số entry không đổi. Ảnh danh sách tiếp nhận sau kiểm tra: `133-web-live-staff-checkin-repeat.png`. Chưa thử race ở trạng thái `WAITING` để không chiếm/sửa lượt seed đang chờ.

- LAB finalize retry: với order `7b158752-090e-4f18-8def-112ac5dcef33` ở `REVIEWED`, cùng technician gọi lại `/finalize` nhận 200; status, `updatedAt` và danh sách kết quả không đổi. Ảnh tab CLS trạng thái cuối: `129-web-live-noi007-lab.png`. Chưa kiểm tra cạnh tranh lần phát hành đầu từ `IN_PROGRESS`.

- Mobile list defect: ảnh `138-mobile-live-appointments.png` tái hiện nút “Đặt lịch” che giờ lịch cuối khi cuộn đến đáy. GitNexus impact `AppointmentScreen`: 5 upstream, risk LOW; GitNexus không lập execution process do FTS thiếu thư viện. Test widget được chứng minh RED trước sửa. Thêm khoảng đệm cuối 96 px; test chuyển GREEN; APK debug build/cài và tái hiện lại trên Android 28. Ảnh sau sửa: `140-mobile-live-appointments-fixed.png`; mở chi tiết NOI-007 13:30–14:00: `141-mobile-live-appointment-detail.png`.
- Kết quả mobile sau sửa: `flutter test` 280 PASS / 15 SKIP có điều kiện / 0 FAIL; `flutter analyze` sạch sau 63,7 giây; APK debug dùng API/WS gateway local `127.0.0.1:8080` cài thành công. Guide tài khoản demo chuẩn vẫn không có trong checkout. Không thay đổi kết luận nghiệm thu fullflow; các thiếu sót ở mục trước vẫn còn.

- NOI-008 đã đi hết luồng đặt lịch → check-in thủ công → khám → CBC → đọc kết quả → toa → phát thuốc → kết quả mobile, QR SKIP; xem bảng và ảnh mới trong báo cáo/gallery. Còn RAG có LLM, voice, race từ trạng thái đầu, mạng/WebSocket, refresh token và rà soát nút nổi che lịch khi cuộn giữa danh sách.

- Đã sửa nút nổi che danh sách ở vị trí cuộn trung gian; ảnh 207–209, flutter test 280 PASS / 15 SKIP, analyze sạch. Các nhánh E2E còn thiếu vẫn chưa nghiệm thu.

- Mobile ngắt ADB reverse và thử lại sau nối lại: hiển thị lỗi rồi tải lịch thành công, ảnh 210–211. Web reload khôi phục phiên qua refresh 200 và auth/me 200, ảnh 212–213. Chưa kiểm tra WebSocket, mất mạng khi ghi hoặc token hết hạn/thu hồi/concurrent refresh.

- Danh sách lịch ở 320 dp hiển thị giờ/nút, tên xuống dòng, ảnh 215; chưa bao phủ mọi màn/chữ lớn/nội dung dài. Web xóa cookie rồi reload: refresh 401, chuyển login, không lộ dashboard, ảnh 217; chưa chứng minh token hết hạn hoặc thu hồi.

- Logout 200 xóa cookie; thử lại cookie cũ refresh 401 và về login (ảnh 218–219). Hai tab reload đồng thời còn dashboard nhưng nhiều request 401, appointment 500, queue 403; chưa đạt, cần tìm nguyên nhân và chạy lại (ảnh 220–225 chỉ ghi UI).

- Hai tab: trace ẩn token xác nhận refresh luân phiên tạo session mới, các request dùng session bị thay thế nhận 401; lock tuần tự không chia sẻ token. GitNexus impact refreshAccessToken CRITICAL, rotate UNKNOWN; cần test an ninh/hồi quy trước sửa. Lỗi 500/403 cần chẩn đoán độc lập.

- Logout hai tab: RED trước sửa, GREEN sau tín hiệu signed-out không chứa token, ảnh 226–227; còn kiểm thử race/logout và môi trường không hỗ trợ BroadcastChannel. Refresh đồng thời vẫn RED. npm build exit 1 do cảnh báo bảo mật Next sau compile/TS.

- Theo ưu tiên người dùng, tập trung luồng chính và ổn định; các ca phụ để sau. Refresh hai tab đã sửa bằng đồng bộ token trong bộ nhớ; test phiên/login 5/5, trace cuối không có >=400, ảnh 224–225. Web build lần hai exit 0 sau cảnh báo advisory. Còn giới hạn BroadcastChannel/Web Locks, chờ 30ms, logout/race/mạng và các ca RAG/voice; không coi là nghiệm thu toàn diện.

- Logout khi refresh bị giữ PASS (ảnh 228); nhưng trì hoãn BroadcastChannel 250ms làm test reload hai tab RED. Khoảng 30ms không đảm bảo ổn định; tiếp tục sửa phối hợp thay vì đánh dấu đạt.

- Đính chính: bản chia sẻ access token giữa tab đã gỡ do tab thiếu cookie có thể mượn token. Refresh hai tab vẫn FAIL; logout/đổi tài khoản/thiếu cookie 3/3 PASS sau gỡ. Cần thiết kế lại dựa cookie/DPoP, không tính PASS bản cũ.

- Sửa refresh bằng Identity theo chuỗi session kế nhiệm (không chia token giữa tab), test JWT/refresh 29/29, web live 7/7, trace không >=400, ảnh 224–225. Identity E2E đã restart trỏ DB clone; thay đổi chính sách access token cần review an ninh/hiệu năng chuỗi dài. Identity 59 test skip; chưa tính đạt.

- RAG live sau nạp provider cấu hình có sẵn: LLM_PROVIDER có 3 citations (ảnh 229–230), ngoài phạm vi abstention 200 (231–232). Câu giả định thuốc xung đột khi toa có Paracetamol warnings rỗng (233–234); chưa chứng minh cảnh báo cấu trúc cho toa xung đột thật, chưa kiểm tính đúng nguồn. Nhãn UI Gemini không khớp model DeepSeek. Ca hỏi trên hồ sơ đã hoàn tất, không chứng minh bước trước kê đơn.

## Cập nhật trạng thái 04/12/2026 — sau lần xác nhận 18:56

Mục “Còn thiếu để nghiệm thu” ở trên mô tả trạng thái trước khi hoàn tất fullflow NOI-008 và các kiểm tra mới hơn; trạng thái hiện tại như sau:

- **Luồng chính: đạt trong phạm vi QR skip.** Cùng bệnh nhân/lịch NOI-008 đã đi hết mobile đặt lịch → staff check-in thủ công → doctor → CBC và đọc kết quả → kê toa → pharmacy dispense → mobile xem kết quả. Ảnh theo bước nằm ở dải 142–206; bảng ID và kết quả từng bước ở `docs/e2e-evidence/2026-12-04/E2E_TEST_REPORT.md`. Bản ghi lâm sàng/CLS/thuốc là dữ liệu thử trong DB clone.
- **RAG: đạt đường request/response thật với ngữ cảnh synthetic, chưa nghiệm thu trên toa lưu.** Live provider trả 200/3 citations cho câu trong phạm vi; câu ngoài phạm vi trả `OUT_OF_SCOPE_ABSTENTION` 200. Test backend `ClinicalRagV2EndToEndIntegrationTest` chạy với DB pgvector và worker thật đạt 4/4, kiểm tra `Allergy=1` và `DDI=1`. Test web 3/3: hai fixture UI và một test forward request đã thay `pageData` tới gateway/AI backend thật, nhận cảnh báo từ response backend và render ảnh 237. Toa đang lưu vẫn là Paracetamol; chưa tạo/lưu toa Amoxicillin thật cùng hồ sơ Penicillin qua UI, và chưa đánh giá chất lượng y khoa/citation.
- **Edge case đã kiểm tra một phần:** login sai/403/thiếu cookie/revoked cookie/refresh hai tab; check-in retry khi đã CHECKED_IN; LAB finalize retry khi đã REVIEWED; dispense retry khi đã DISPENSED; đặt lịch idempotency/validation; mobile mất kết nối rồi retry tải; danh sách mobile ở 320 dp. Chi tiết và số test trong báo cáo. Chưa chạy race lần đầu `WAITING → CHECKED_IN`, race phát hành LAB từ `IN_PROGRESS`, mất mạng lúc ghi và WebSocket reconnect.
- **Chưa nghiệm thu:** voice (AI capability báo `voicePrescription=false`), các trường hợp bảo mật/phiên chưa liệt kê, mọi màn nhỏ/long-text ngoài danh sách lịch và user guide chuẩn (`huong-dan-su-dung/` vắng/skip-worktree).
- **Môi trường:** web dev `/login` 3000, Android emulator và service cốt lõi/Eureka/AI/worker trả 200. Analytics `8091` chưa chạy; lần bật riêng qua môi trường bị policy tự động chặn, launcher hiện có trỏ DB `careflow_analytics` thay vì clone nên không dùng. Đây là backend không thuộc luồng nghiệp vụ chính nhưng toàn bộ stack chưa bật đủ 14 thành phần như checklist ban đầu.
- **Xác nhận hồi quy:** `flutter analyze` sạch; Flutter 280 PASS/15 SKIP/0 FAIL; Node E2E 7/7; backend RAG 4/4; lint toàn doctor-web còn 40 errors/12 warnings; Next build exit 0 ở lần retry nhưng advisory bảo mật vẫn hiện.
