# Công cụ

Chạy trên máy chủ, trong `C:\Kho\_DAU-NAO`.

| Lệnh | Làm gì |
|---|---|
| `python cong-cu/kiem-thu.py` | Chạy toàn bộ kiểm thử trong `tests/` (công cụ triển khai cũng gọi lệnh này; CI gọi thẳng `van-phong/test_server.py`, cho cùng một kết quả). Thêm tên file, tên lớp hay `Lớp.kiểm_thử` để chạy một phần: `python cong-cu/kiem-thu.py test_hop_thu`. Kiểm thử giao diện mở Chrome hay Edge không cửa sổ; máy không có thì bỏ qua. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File cong-cu\trien-khai.ps1 -Goi <gói> -Nhanh <nhánh> -TieuDe "<tiêu đề>" -KhoiDongLai` | Đưa một gói thay đổi lên: nhánh mới, chép file, gỡ file trong `XOA.txt`, dựng trang, kiểm thử, commit, PR, chờ CI tự gộp, kéo về, khởi động lại máy chủ. Gói là thư mục trong `Cho-xoa` (hay đường dẫn đầy đủ) theo đúng đường dẫn trong repo, kèm `MSG_TK.txt` (lời commit) và `PR.md`. |
| `python cong-cu/phat-hanh.py --dat-ngay Cuong` | Phát hành Bàn Việc: dựng `BanViec.exe`, thử một lần cập nhật từ bản đang phát hành, đặt bản mới vào thư mục Chung (và hộp thư các bàn ghi ở `--dat-ngay`), làm lại gói tải về. Trước đó tăng `PHIEN_BAN` và ghi `THAY_DOI` trong `tram/tram.py`. |
| `python cong-cu/thu_cap_nhat.py` | Chỉ thử cập nhật, không phát hành. |

Gói tải về `app/BanViec-Bao-Long-Scrap.zip` và `app/may-chu.txt` (mã máy chủ trong gói) nằm ngoài git. Tờ hướng dẫn và PDF trong gói nằm ở `tram/goi/`.
