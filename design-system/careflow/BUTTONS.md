# Quy chuẩn nút bấm

Áp dụng cho các màn hình, hộp thoại, bảng và biểu mẫu của CareFlow Web và Patient Mobile. Cùng một hành động trong cùng ngữ cảnh sử dụng cùng nhãn, mức ưu tiên và phản hồi. Mỗi nền tảng dùng token màu, kiểu chữ và kích thước của mình.

## Phân cấp

| Biến thể | Khi dùng | Ví dụ |
|---|---|---|
| Chính | Hành động ưu tiên của biểu mẫu, hộp thoại hoặc thẻ tác nghiệp | Bắt đầu khám, Tiếp nhận bàn giao |
| Phụ | Thao tác bổ trợ hoặc quay về mà người dùng cần thấy ngay | Tải lại, Gọi lại, Quay lại |
| Nhẹ | Điều hướng hoặc thao tác phụ trong nội dung | Mở ca khám, Xem chi tiết |
| Rủi ro | Thao tác từ chối, hủy hoặc thay đổi có hậu quả | Từ chối, Hủy yêu cầu, Đánh dấu lỡ lượt |

- Mỗi nhóm thao tác có tối đa một nút chính. Dùng biến thể rủi ro ở cả nút khởi tạo và nút xác nhận của cùng hành động.
- Nhãn dùng động từ cụ thể, ưu tiên 1–4 từ. Cùng hành động dùng cùng nhãn, kể cả khi xuất hiện trong nhiều màn hình. Đặt nội dung giải thích trong hộp thoại hoặc cạnh nút.

## Kiểu và bố cục

- Trên Web, dùng [`actionButtonStyles`](../../frontend/doctor-web/src/components/ui/action-button-styles.ts) cho nút tác nghiệp. Dùng `primary`, `secondary`, `quiet` và `danger` theo phân cấp. Dùng `compact` hoặc `dangerCompact` ở vùng mật độ cao. Lấy màu, cỡ chữ, khoảng đệm, bo góc và viền focus từ kiểu dùng chung.
- Trên Patient Mobile, dùng component và theme chung. Áp dụng kích thước chạm và bo góc theo [quy chuẩn Mobile](MASTER.md#button).
- Các nút cùng hàng thao tác dùng cùng cỡ và chiều cao. Khi xếp dọc cho cùng một đối tượng, căn cùng mép và dùng cùng chiều rộng. Ở màn hẹp, cho nhóm nút xuống hàng theo thứ tự đọc.

## Tương tác

- Trên Web, dùng `button` cho thao tác và liên kết cho điều hướng. Chỉ dùng `type="submit"` cho nút gửi biểu mẫu. Bảo đảm điều hướng bằng bàn phím, focus dễ thấy và nhãn truy cập cho nút chỉ có biểu tượng.
- Khi đang xử lý, giữ kích thước nút, hiển thị trạng thái và chặn gửi lặp. Nút vô hiệu hóa cần có biểu hiện trực quan và chặn kích hoạt. Dùng nhãn hoặc biểu tượng kèm màu để truyền đạt trạng thái quan trọng.
- Dùng nhãn chờ theo thao tác đang chạy như **Đang lưu…**, **Đang tạo…**, **Đang xóa…** hoặc **Đang tải lại…**. Khôi phục nhãn khi có kết quả. Chặn bấm lặp ở giao diện và bảo đảm idempotency ở API là hai lớp kiểm soát riêng.
- Khi rà soát màn hình, đối chiếu các nút cùng chức năng với màn hình hiện có. Kiểm tra mức ưu tiên, kích thước, nhãn, trạng thái tải và focus trên màn rộng và màn hẹp.
