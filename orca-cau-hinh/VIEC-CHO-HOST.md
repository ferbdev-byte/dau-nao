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
