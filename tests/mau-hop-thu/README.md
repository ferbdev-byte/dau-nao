# Hộp thư mẫu

Mỗi file trong `_hop-thu` là một mẫu đóng băng của một loại file trong hộp thư (xem `docs/GIAO-THUC.md`), đặt đúng chỗ như trong thư mục của một bàn tên NhanvienD.

Máy chủ (`van-phong/thienkhu`) và Bàn Việc (`tram`) không dùng chung mã. Lớp `HaiBenCungHieu` trong `tests/test_hop_thu.py` chép thư mục này vào một kho tạm rồi cho hai bên cùng đọc: hai bên phải hiểu như nhau, và bên ghi phải ghi ra đúng dạng mẫu. Sửa một bên mà quên bên kia thì kiểm thử trượt.

Đổi dạng một loại file thì sửa `docs/GIAO-THUC.md` và cả hai bên trước, rồi mới sửa mẫu. Giao thức chỉ được thêm, không được đổi nghĩa cái đã có (mục 6), nên mẫu cũ phải vẫn đọc được: thêm mẫu mới thay vì sửa mẫu cũ.

| Mẫu | Bên ghi | Bên đọc |
|---|---|---|
| `viec-moi/*.md` | Trung tâm (`mien.soan_viec`); vài mẫu là file từ bản cũ hay viết hỏng | Bàn Việc nhận việc, máy chủ hiện việc |
| `dang-lam/<tác nhân>/*.md`, `viec-xong/<tác nhân>/*.md` | Bàn Việc (`tram.nhan`, `tram.tra`) | Máy chủ |
| `trang-thai/<tác nhân>.json` | Bàn Việc (`tram.bao`) | Máy chủ, và Bàn Việc khác chung thư mục |
| `xin/*.json`, `tra/*.json` | Bàn Việc xin, trung tâm trả lời | Bên kia |
| `may-nay.json` | Bàn Việc (`khoi_dong.ghi_may_nay`) | Máy chủ |
| `may-nay-quay-ve.json` | Bàn Việc vừa quay về bản cũ: `may-nay.json` có thêm khoá `quay_ve` (`docs/GIAO-THUC.md` mục 14). Trong hộp thư thật tên vẫn là `may-nay.json` | Máy chủ (`hop_thu.may_nay_quay_ve`) |
| `may-nay-xac-minh.json` | Bàn Việc của bàn tự đăng ký đọc được mã xác minh Gmail trong thư mục bàn trên ổ Drive: `may-nay.json` có thêm khoá `xac_minh` (`docs/GIAO-THUC.md` mục 17g). Trong hộp thư thật tên vẫn là `may-nay.json` | Máy chủ (`hop_thu.may_nay_xac_minh`) |
| `gop-y/*.json`, `gop-y-tra/*.json` | Bàn Việc gửi, trung tâm đáp | Bên kia |
| `tai-khoan/*.json`, `mat-khau/*.json` | Trung tâm cấp, Bàn Việc ghi mật khẩu riêng | Bên kia |
| `ngan-hang/<tháng>/*.json`, `giai-trinh/<tháng>/*.json` | Trung tâm đặt khoản, Bàn Việc ghi lời giải trình | Bên kia |
| `cap-nhat/phien-ban.json` | Trung tâm (`hop_thu.dat_ban_moi`) | Bàn Việc |
| `da-xoa/*.json`, `lay-lai/*.json`, `lay-lai-tra/*.json` | Trung tâm báo file đã xoá, Bàn Việc xin lấy lại, trung tâm trả lời | Bên kia |
| `ban-nay.json` | Trung tâm (`may_chu/ban.py` `tt_ghi`): phần riêng của bàn NhanvienD, có `drive` và `thu_muc_drive` (mã và tên thư mục bàn trên Drive, mục 17c) | Bàn Việc (bản 63 đọc `thu_muc_drive` để tự tìm thư mục bàn trên ổ Google Drive) |
| `duyet.json`, `duyet-gui/*.json`, `duyet-tra/*.json` | Trung tâm ghi danh sách chờ duyệt và sổ lấy tài liệu (chỉ bàn có quyền), Bàn Việc gửi phiếu duyệt, trung tâm trả lời (mục 17f) | Bên kia |
| `tro-ly-zalo-duoc-xem.json` | Trung tâm (`may_chu/tro_ly_zalo.py` `tlz_ghi`): số liệu màn Trợ lý Zalo cho bàn người điều hành được xem chi phí (`docs/GIAO-THUC.md` mục 32; bàn quyền cao nhất khác nhận tệp không có `han_muc`). Trong hộp thư thật tên là `tro-ly-zalo.json`; NhanvienD là bàn nhân viên nên không có tệp tên đó | Bàn Việc (`tram/tro_ly_zalo.py`) |

Mật khẩu trong `tai-khoan` và `mat-khau` là mật khẩu mẫu chỉ dùng trong kiểm thử. File `cap-nhat/Tram.exe` không nằm ở đây: kiểm thử tự viết nó từ một hằng số mà mã băm trong `phien-ban.json` khớp.
