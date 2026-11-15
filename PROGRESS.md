# PROGRESS: đã xong, còn lỗi, bước tiếp theo

Cập nhật lần cuối: 13/11/2026. Ghi mới lên trên.

## Đã xong

| Ngày | PR | Việc |
|---|---|---|
| 14/11/2026 | #30 (chờ gộp) | Đầu não lập kế hoạch cho việc lớn: chia tối đa 8 bước cho từng người, từng vai; mã kiểm kế hoạch; chủ duyệt rồi trung tâm mới giao, lần lượt, kèm kết quả bước trước |
| 14/11/2026 | #29 | Quy tắc công ty cấp máy: trợ lý cá nhân mở ở bất kỳ đâu trên máy cũng đọc trước |
| 13/11/2026 | #28 | Vai: nhiều tác nhân trên một máy, mỗi tác nhân một vai; vào ca tự nạp vai và đúng kỹ năng của vai, thiếu thì không chạy; chỉ nhận việc của vai; làm trong khuôn |
| 13/11/2026 | #27 | Bàn Việc tự cài: tự tìm thư mục làm việc, tự chạy khi bật máy, từ chối chạy trên máy chủ |
| 13/11/2026 | #26 | Trang dùng hằng ngày cho nhân viên; người trong văn phòng 3D không đi xuyên vách |
| 13/11/2026 | #25 | Bàn Việc thành `BanViec.exe` bấm đúp là chạy, không cần Python. Đã thử với Claude thật trên máy host: nhận việc, làm xong sau 6 giây, dựng file Word |
| 13/11/2026 | #24 | Bộ tài liệu PRD, ARCHITECTURE, DESIGN, RULES, TASKS, PROGRESS |
| 13/11/2026 | #23 | Tải kỹ năng lên ngay trên trang |
| 13/11/2026 | #22 | Văn phòng sống động hơn: người gõ phím có bóng ba chấm, người đi lại cầm hồ sơ; phần dưới trang viết bằng lời thường |
| 13/11/2026 | #21 | Phần giữa trang gọn lại: dải số đo mỏng, ba thẻ việc cạnh nhau |
| 13/11/2026 | #20 | Giao diện v3: văn phòng sáng nhìn từ trên xuống, người và đồ đạc có chi tiết, bóng đổ |
| 13/11/2026 | #19 | Giao diện v2 (bảng lệnh Ctrl K, dòng kết quả); phòng ban là mô-đun (Kế Toán, Tay Máy) |
| 13/11/2026 | #18 | Tay Máy dùng agent-desktop, chỉ đọc mặc định |
| 13/11/2026 | #17 | Kỹ năng: riêng từng người, chủ đưa sang phần chung |
| 13/11/2026 | #16 | Nối hệ thống kế toán (canh sống chết); AI Lab giao việc theo dự án |
| 11–12/11/2026 | #1 – #15 | Trang 3D, hộp thư, Bàn Việc có hàng rào cứng, Word và Excel từ kết quả của Claude, tự cập nhật từ `main`, đổi tên thành Bảo Long Scrap, kiến trúc đích |

Đã kiểm với Claude thật: trung tâm giao Việc, Bàn Việc nhận, Claude làm, kết quả về, trên cùng một máy.

## Còn lỗi hoặc còn thiếu

- **Chưa có bản sao lưu nào.** Đã cài rclone, chưa có nơi nhận. Đây là rủi ro lớn nhất.
- **Chưa tự bật khi khởi động máy.** Mất điện ngày 13/11/2026 lúc 03:16, không gì tự chạy lại.
- **Vòng giao việc chưa thử trên hai máy.**
- **Kế toán mới canh sống chết**; đếm việc chờ cần khoá đọc.
- **Chưa đo tốc độ khung hình** của trang trên máy host sau khi thêm bóng đổ.
- Danh sách đầy đủ: mục 15 "Điểm yếu đã biết" của `KIEN-TRUC.md`.

## Bước tiếp theo

1. Chủ gộp PR #30 và làm các việc trong mục "Đang chờ chủ" của `TASKS.md`, trước hết là sao lưu.
2. Chép `BanViec.exe` sang máy làm việc của chủ, bấm đúp, rồi thử vòng giao việc giữa hai máy.
3. Chuyển dần Thủ Kho, Giao Liên, Thư Ký sang khuôn phòng ban mô-đun.
