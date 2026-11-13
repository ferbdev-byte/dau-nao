# TASKS: các bước nhỏ, làm từng bước một

Mỗi dòng là một việc làm xong trong một lần ngồi. Làm xong thì đánh dấu `[x]` và ghi vào `PROGRESS.md`. Cột "Ai" cho biết việc đó máy làm được hay phải chủ tự làm.

## Đang chờ chủ (máy không làm thay được)

- [ ] Gộp PR đang mở trên GitHub. — Ai: chủ
- [ ] Cắm một ổ cứng ngoài đặt tên `SAOLUU`, hoặc nối một tài khoản cloud cho rclone (`HUONG-DAN-SAO-LUU.md`). — Ai: chủ
- [ ] Kéo `app\build\Bat-trung-tam.cmd` vào thư mục Startup (`Win + R`, gõ `shell:startup`). — Ai: chủ
- [ ] Đặt `HUB_READ_TOKEN` (32 ký tự trở lên) trên Render cho hệ thống kế toán, rồi chép đúng khoá đó vào `%APPDATA%\TrungTam\ke-toan.khoa` bằng Notepad (`KET-NOI-KE-TOAN.md`). — Ai: chủ
- [ ] Cài Trạm trên máy làm việc: chép thư mục `Tram-cho-nhan-vien` trên màn hình máy host sang, bấm đúp, chọn thư mục làm việc (`HUONG-DAN-NHAN-VIEN.md`). — Ai: chủ
- [ ] Chia sẻ thư mục `Chung\Claude` qua Syncthing tới máy nhân viên, một chiều. — Ai: chủ

## Tiếp theo (máy làm được)

- [ ] Thử vòng giao việc trên hai máy thật nối bằng Syncthing, ghi kết quả vào `PROGRESS.md`. — Ai: Claude, sau khi Trạm đã cài
- [ ] Chuyển phòng Thủ Kho (sao lưu) sang khuôn phòng ban mô-đun, kèm kiểm thử. — Ai: Claude
- [ ] Chuyển phòng Giao Liên (Syncthing) sang khuôn phòng ban mô-đun. — Ai: Claude
- [ ] Chuyển phòng Thư Ký (báo cáo, nhắc việc) sang khuôn phòng ban mô-đun. — Ai: Claude
- [x] Người đi lại trong văn phòng 3D không đi xuyên vách kính. — Ai: Claude
- [ ] Đo tốc độ khung hình của trang trên máy host; chậm thì hạ độ nét bóng đổ. — Ai: Claude
- [x] Đóng Trạm thành một file chạy, để máy nhân viên không cần cài Python. — Ai: Claude
- [x] Kênh báo ra ngoài: phòng Tin Nhắn báo vào Telegram khi có việc cần làm ngay. — Ai: Claude
- [ ] Tạo bot Telegram bằng @BotFather, lưu mã bot vào `%APPDATA%\TrungTam\telegram.khoa` bằng Notepad, rồi nhắn cho bot một câu bất kỳ. — Ai: chủ
- [x] Trang hướng dẫn dùng hằng ngày cho nhân viên: `DUNG-HANG-NGAY.md`. — Ai: Claude
