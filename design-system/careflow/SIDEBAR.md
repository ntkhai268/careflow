# Thanh điều hướng Web

Thanh bên rộng 256 px khi mở và 64 px khi thu gọn trên màn hình lớn. Nhãn chỉ xuất hiện sau khi thanh mở đủ rộng và ẩn ngay khi bắt đầu thu gọn. Khi thu gọn, bấm logo hoặc vùng trống để mở lại. Các icon vẫn mở đúng trang và có tên khi rê chuột hoặc dùng trình đọc màn hình. Trên màn hẹp, thanh bên mở qua nút menu và hiển thị nhãn đầy đủ.

Icon ở trạng thái thu gọn hiển thị 30 × 30 px. Sidebar dùng 15 ảnh WebP. Các vai trò dùng chung ảnh Tổng quan, còn Nhân viên và Quản trị dùng chung ảnh Đối chiếu danh tính. Mục Thống kê lượt khám tạm hiển thị ký hiệu `BC` trong lúc chờ ảnh biểu đồ `analytics.webp`.

## Thông số tạo ảnh

- Xuất WebP 64 × 64 px với kênh alpha. Căn biểu tượng giữa khung, vừa trong vùng khoảng 48 × 48 px, chừa khoảng 8 px mỗi cạnh. Cân bằng độ nặng thị giác giữa các biểu tượng.
- Dùng nét viền xanh sáng `#8BD2EE`, đều khoảng 3 px ở kích thước gốc, đầu nét và góc bo nhẹ. Dùng mảng đặc nhỏ khi cần nhận diện, ví dụ ô định vị QR hoặc dấu cộng bệnh viện. Kiểm cả bộ ở 30 px trên nền `#0B2534` và `#0F3144`.
- Giữ một hình chính và tối đa một chi tiết phụ. Bỏ chữ, số, nền, khung bao trang trí, bóng đổ, gradient và chi tiết quá nhỏ để đọc ở 30 px. Nền chọn tab do giao diện tô.

## Mô tả từng ảnh

| Mục | Tệp WebP | Mô tả hình |
|---|---|---|
| Hàng đợi cận lâm sàng | `lab-queue.webp` | Đặt một ống nghiệm nghiêng nhẹ ở nửa trái, có miệng mở, đáy tròn và một nét ngắn biểu thị mức chất lỏng. Bên phải là hai dòng chờ gồm một chấm và một vạch ngang. Chừa khoảng trống rõ giữa ống nghiệm và hàng chờ. |
| QR Check-in bệnh viện | `hospital-checkin.webp` | Vẽ bốn góc chữ L của khung quét. Bên trong đặt ba ô định vị vuông ở trên trái, trên phải và dưới trái. Góc dưới phải có hai hoặc ba ô nhỏ cách nhau. Mật độ thấp để dễ nhận ra biểu tượng QR khi thu nhỏ. |
| Đối chiếu danh tính | `identity-review.webp` | Vẽ một thẻ ngang bo góc, bên trái có hình đầu và vai, bên phải có hai vạch thông tin. Dấu kiểm nổi ở góc dưới phải, có khoảng hở quanh dấu để dễ đọc. Dùng cùng ảnh ở Nhân viên và Quản trị. |
| Hàng đợi phát thuốc | `pharmacy-queue.webp` | Vẽ túi giấy phát thuốc có nếp gấp ở miệng và dấu cộng ở giữa. Đặt hai vạch hàng chờ ngắn bên phải túi. Hình chính là túi để phân biệt với icon viên thuốc của trang Đơn thuốc. |
| Thống kê lượt khám | `analytics.webp` | Dùng trục chữ L và ba cột rộng, cách đều, cao thấp khác nhau. Cột cao nhất ở cuối. Mỗi cột có đáy cùng hàng để nhìn rõ hình biểu đồ. Bỏ lưới, nhãn trục và số liệu. |
| Nguồn hướng dẫn AI | `ai-sources.webp` | Vẽ sách tham khảo mở, có gáy giữa rõ. Mỗi trang có một vạch ngang. Một thẻ đánh dấu nhỏ nhô lên ở cạnh trên của trang phải. Hình đọc thành sách nguồn khi thu nhỏ. |
| Đánh giá RAG lâm sàng | `rag-eval.webp` | Vẽ bảng kẹp giấy dọc có kẹp rộng ở trên. Bên trong là hai dòng chấm kiểm. Dòng dưới có dấu kiểm nổi bật. Chừa khoảng trống giữa các dòng và bỏ mọi chữ để dễ phân biệt với sách nguồn. |
| Quản lý tài khoản | `accounts.webp` | Vẽ hai đầu–vai lệch nhau. Người phía trước ở dưới trái, lớn và có đường vai đầy đủ. Người phía sau lệch lên phải, nhỏ hơn và chỉ hiện phần đường viền cần thiết. |
| Bảo mật nhân viên | `security.webp` | Vẽ khiên cân đối, cạnh trên rộng và đáy nhọn nhẹ. Bên trong đặt ổ khóa có một cung khóa rõ và thân bo góc. Chừa khoảng trống quanh ổ khóa để hình khóa và khiên không dính nét. |
| Cấu hình cơ sở y tế | `facility.webp` | Vẽ mặt tiền bệnh viện nhìn thẳng, có khối giữa cao và hai cánh thấp. Dấu cộng đặt ở phần cao giữa, cửa chính ở dưới. Mỗi cánh có tối đa một ô cửa sổ để giữ hình gọn. |
| Cấu hình khung giờ | `schedule.webp` | Vẽ tờ lịch có hai gáy nhỏ nhô trên và một nét ngang chia phần đầu. Đồng hồ tròn có hai kim phủ một phần góc dưới phải của lịch. Bỏ lưới ngày và số để ưu tiên hình lịch và đồng hồ. |
| Quyền điều phối bàn giao | `handover-coordinators.webp` | Hai mũi tên ngang ở giữa, xếp trên dưới và chỉ ngược chiều. Đặt chìa khóa nhỏ lệch dưới phải, có vòng tròn và một răng khóa. Giữ đầu mũi tên và chìa khóa tách nét khi thu nhỏ. |

Chuyển động phục vụ định hướng trong giao diện. Thanh bên và nội dung chính chuyển động cùng nhịp. Hộp Cài đặt có hiệu ứng vào ngắn. Khi bật **Giảm chuyển động** hoặc hệ điều hành yêu cầu giảm chuyển động, các hiệu ứng hiển thị tức thì.
