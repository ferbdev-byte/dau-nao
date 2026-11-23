# Việc cho máy Host (DESKTOP-3VAI2EQ)

Orca chạy trên máy Cuong (DESKTOP-E4RP7DM) làm phần code, kiểm thử, PR. File này là danh sách việc CHỈ làm được trên máy Host. Orca ghi vào đây; phiên Claude trên Host làm và ghi kết quả vào nhánh `de-xuat/host-bao-cao`, tệp `BAO-CAO-HOST.md`.

Luật cho phiên trên Host: tuân thủ QUY-TAC-BAT-BUOC.md và PROJECT_CONTEXT.md (cùng thư mục này). FULL OK: không hỏi anh Cường, chỉ báo cáo. KHÔNG sửa code trong `C:\Kho\_DAU-NAO` (code chỉ đi qua PR từ Orca); KHÔNG đụng `C:\Kho\Nhan-vien`, dữ liệu hay quyền Drive thật, khoá sao lưu; KHÔNG bật sao lưu thật; KHÔNG đổi `quan_ly`, `tu_quyet`, `drive_chi_ban`. Mỗi việc ghi: làm gì, bằng chứng (lệnh, kết quả, nhật ký), ĐÃ XÁC MINH hay CHƯA XÁC MINH.

| # | Việc | Trạng thái |
|---|---|---|
| H1 | Xác nhận Host đang chạy đúng `main` mới nhất (hiện `da37f48`, có PR #214): `git -C C:\Kho\_DAU-NAO log --oneline -1`, máy chủ đã khởi động lại sau cập nhật, trang trả lời bình thường. Ghi giá trị `tri_thuc_hoi`, `quan_ly`, `tu_quyet`, `drive_chi_ban`, `drive_chung` (không ghi bí mật). | CHỜ |
| H2 | Chạy bài kiểm sao lưu với rclone thật trên DỮ LIỆU MẪU: `python van-phong/test_server.py test_sao_luu_that` và `cong-cu/dien-tap-phuc-hoi.py`, trong một bản clone riêng (ví dụ `C:\Orca\dau-nao`), thư mục và cấu hình rclone tạm; không trỏ vào kho thật hay remote `saoluu`, `saoluu-ma`. Ghi phiên bản rclone và có xuất hiện dòng "hashes could not be checked" hay không. | CHỜ |
| H3 | Tự khởi động Host khi Windows bật: xem `cong-cu/tu-khoi-dong.py` đã cài chưa; nếu chưa thì chuẩn bị đầy đủ, chỉ để lại bước nhập mật khẩu Windows cho anh Cường (ghi rõ một dòng anh cần làm). | CHỜ |
| H4 | Cảnh báo khi Host lỗi hoặc ngừng: kiểm cơ chế báo Telegram có trong mã chưa, cấu hình đã có chưa; nếu thiếu bot thì ghi đúng một việc anh Cường cần làm (tạo bot, đưa token vào đâu). | CHỜ |
| H5 | Sao lưu: liệt kê đích sao lưu đang có (ổ ngoài, remote rclone), tình trạng khoá; KHÔNG bật, KHÔNG tạo khoá. Ghi đúng những gì anh Cường cần chọn hoặc làm. | CHỜ |

Sau mỗi PR Orca gộp vào `main`, Orca thêm một dòng "Hn: xác nhận Host chạy <commit>".

## H6 — Tín hiệu sống qua healthchecks.io (thay cho token Telegram)

Đã dựng sẵn (23/11 20:35): check "Host Bao Long Scrap" trên healthchecks.io, chu kỳ 5 phút, ân hạn 15 phút, nối Telegram (HealthchecksBot → user Thmasdev) và email. Host KHÔNG cần token bot nào; không cần `telegram.khoa`.

- Link ping: ĐÃ ĐỔI 24/11 06:25, link cũ đã xoá trên healthchecks.io. Link mới KHÔNG ghi vào git: anh Cường giữ (máy Cuong: `C:\Users\CUONG\Orca-BaoLong\link-ping.txt`) và tự dán vào cấu hình Host theo hướng dẫn của B8.
- Việc trên Host: ghi link này vào khóa cấu hình tín hiệu sống (khóa rỗng = tắt) khi PR tín hiệu sống của Orca đã vào `main`; kiểm tay một lần `curl.exe -fsS -m 10 <link>` và ghi kết quả. Check sẽ chuyển "up" ở lần ping đầu; trước đó không cảnh báo.
- Việc của Orca (ưu tiên 5): `canh-gac.pyw` ping link mỗi 5 phút chỉ khi `/api/ping` OK; ping `/fail` khi `/api/ping` hỏng; khóa cấu hình rỗng = tắt; có kiểm thử.

| H6 | Ghi link ping vào cấu hình sau khi PR tín hiệu sống vào `main`, kiểm curl một lần, xác nhận check "up" | CHỜ |

## H7 — Sau PR #215 (B7: chữ OCR đã nhớ không đi theo bản sao lưu), `main` = `85684f7`

Giao 23/11 21:45, người lập kế hoạch (Fable 5.2) của Orca trên máy Cuong. PR #215 gộp 21:30, CI đạt (Ubuntu, Python 3.12). Trên máy Cuong và CI các bài cần rclone bị bỏ qua, nên phần sao lưu của B7 chưa chạy với rclone thật: CHƯA XÁC MINH cho tới khi có kết quả H7.

Giới hạn như H1–H5: chỉ đọc và chạy trên dữ liệu mẫu trong bản clone riêng; không bật sao lưu, không tạo khoá, không sửa `C:\Kho\_DAU-NAO`, không mở nội dung tệp nào trong kho.

| # | Việc | Trạng thái |
|---|---|---|
| H7a | Xác nhận Host chạy `85684f7`: `git -C C:\Kho\_DAU-NAO log --oneline -1`, giờ máy chủ khởi động lại sau cập nhật, `/api/ping` trả lời. | CHỜ |
| H7b | Chạy lại H2 trên đúng `85684f7` (bản clone riêng, cấu hình rclone tạm, dữ liệu mẫu, không có `saoluu`, `saoluu-ma`): `python -X utf8 van-phong\test_server.py test_sao_luu_that` và `cong-cu\dien-tap-phuc-hoi.py`. Ghi số bài, mã thoát, phiên bản rclone, có dòng "hashes could not be checked" hay không. B7 thêm mẫu vào `tests/test_sao_luu_that.py` và sửa `ThuKho._chay_luot`. | CHỜ |
| H7c | Chỉ đếm, không mở nội dung: `C:\Kho\Luu-tru\_Drive-ban\ocr-nho` có chưa, bao nhiêu tệp, tổng cỡ. Thư mục `C:\Kho\_DAU-NAO` có nằm trong thư mục nào Syncthing đang chia sẻ không (ngăn kín chữ OCR `_DAU-NAO\Nhat-ky\muc-luc.db-ocr` dựa vào việc `_DAU-NAO` không bị chia sẻ). | CHỜ |

Chưa kiểm được cho tới khi anh Cường bật sao lưu (không làm ở H7): lượt xếp chữ nhớ đầu tiên chuyển bao nhiêu tệp sang ngăn kín, lượt sao lưu và lần thử khôi phục đầu tiên sau cập nhật.
