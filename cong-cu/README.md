# Công cụ

Chạy trên máy chủ, trong `C:\Kho\_DAU-NAO`.

| Lệnh | Làm gì |
|---|---|
| `python cong-cu/kiem-thu.py` | Chạy toàn bộ kiểm thử trong `tests/` (công cụ triển khai cũng gọi lệnh này; CI gọi thẳng `van-phong/test_server.py`, cho cùng một kết quả). Thêm tên file, tên lớp hay `Lớp.kiểm_thử` để chạy một phần: `python cong-cu/kiem-thu.py test_hop_thu`. Kiểm thử giao diện mở Chrome hay Edge không cửa sổ; máy không có thì bỏ qua. |
| `powershell -NoProfile -ExecutionPolicy Bypass -File cong-cu\trien-khai.ps1 -Goi <gói> -Nhanh <nhánh> -TieuDe "<tiêu đề>" -KhoiDongLai` | Đưa một gói thay đổi lên: nhánh mới, chép file, gỡ file trong `XOA.txt`, dựng trang, kiểm thử, commit, PR, chờ CI tự gộp, kéo về, khởi động lại máy chủ. Gói là thư mục trong `Cho-xoa` (hay đường dẫn đầy đủ) theo đúng đường dẫn trong repo, kèm `MSG_TK.txt` (lời commit) và `PR.md`. |
| `python cong-cu/phat-hanh.py --dat-ngay Cuong` | Phát hành Bàn Việc: dựng `BanViec.exe`, thử một lần cập nhật từ bản đang phát hành, đặt bản mới vào thư mục Chung (và hộp thư các bàn ghi ở `--dat-ngay`), làm lại tệp cài cho máy mới. Trước đó tăng `PHIEN_BAN` và ghi `THAY_DOI` trong `tram/tram.py`. Thường không phải chạy tay: sau mỗi lượt tự cập nhật, máy chủ tự chạy lệnh này khi bản trong mã lớn hơn bản đang phát hành (tắt bằng khoá `"tu_phat_hanh_ban_viec": "0"` trong `cau-hinh.json`; xem `docs/SO-TAY-SU-CO.md`, mục Tự phát hành Bàn Việc). Chỉ chạy tay cho bản đầu tiên của một kho, hay khi sổ tay bảo. Cờ `--tu-dong` chỉ dành cho máy chủ: không đi cùng `--dat-ngay`, `--khong-thu`, không bao giờ bỏ bước thử, mỗi chỗ dừng một mã thoát riêng. Cả hai đường chép bản mới tới chỗ tạm và so mã băm trước khi gỡ phiếu cũ, rồi so mã băm bản đã đặt trước khi ghi phiếu mới. |
| `python cong-cu/thu_cap_nhat.py` | Chỉ thử cập nhật, không phát hành. |
| Bấm đúp `cong-cu\Cai-tu-khoi-dong.cmd` (hay `python cong-cu/tu-khoi-dong.py cai`, `kiem`, `go`) | Cho trung tâm (Syncthing, lính canh, máy chủ) tự chạy khi Windows khởi động, không cần đăng nhập. Windows hỏi mật khẩu Windows một lần trong cửa sổ đó. Xem `docs/HUONG-DAN-TU-KHOI-DONG.md` (kèm bước BIOS để máy tự bật khi có điện lại). |
| Bấm đúp `cong-cu\Tao-khoa-sao-luu.cmd` (hay `python cong-cu/khoa-sao-luu.py tao`) | Tạo khoá mã hoá cho bản sao lưu trên Google Drive, sau khi đã nối Drive ở toà Cloud. Khoá chỉ hiện trong cửa sổ đó. Xem `docs/HUONG-DAN-SAO-LUU.md`. |
| `node cong-cu/drive-chuan-bi/kiem-thu.js` | Kiểm thử script chuẩn bị thư mục Drive cho nhân sự trên Drive và Google Sheet giả lập. Script (`cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs`) không chạy trên máy chủ: nó nằm trong dự án Google Apps Script của tài khoản mẹ, tự chạy theo bảng điều khiển nhân sự, xem `docs/HUONG-DAN-DRIVE-CHUAN-BI.md`. |

Tệp cài cho máy mới `app/Cai-Ban-Viec.exe` (kèm sổ `app/Cai-Ban-Viec.json`), Syncthing đi kèm tải về `app/syncthing/` và `app/may-chu.txt` (mã máy chủ trong tệp cài) nằm ngoài git. Lời gửi kèm tệp cài nằm ở `tram/goi/HUONG-DAN.txt`.
