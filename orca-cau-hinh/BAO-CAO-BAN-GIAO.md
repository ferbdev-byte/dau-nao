# Báo cáo bàn giao Orca — 23/11/2026

Bản clone trên máy Cuong (`C:\Users\CUONG\Code\dau-nao`). Không đụng máy Host, Google Drive, Apps Script hay `cau-hinh.json` thật.
Bốn mức tách riêng: **lập trình** (có mã) / **kiểm thử giả lập** (đạt trên dữ liệu mẫu) / **production** (đã gộp `main`, Host chạy) /
**dữ liệu thật** (đã chạy và được xác nhận trên Drive, tài liệu thật).

## Bước 1–2: đối chiếu thực tế với bản bàn giao

| Điểm | Thực tế kiểm được | Nguồn |
|---|---|---|
| Bản Host chính thức | `main` = `09a6300` (PR #211, gộp 11:55 ngày 23/11). Host đang chạy bản này: **suy ra**, không đọc trực tiếp được | `git`, `gh pr list` |
| Dấu hiệu Host | `Chung\Claude\trang-thai.json` (Host ghi, Syncthing đưa về máy này): `luc` 14:38 (Host sống), `ver` 12:15:23 = lúc `index.html` trên Host đổi, khớp lần tự cập nhật lên #211 | tệp đồng bộ, chỉ đọc |
| PR đang mở | Không có | `gh pr list --state open` |
| Nhánh `san-sang-van-hanh` | 3 commit trên `main` (`45cb906`, `7b40dda`, `0580f5e`), chưa có PR, **chưa gộp, chưa lên Host** | `git log origin/main..` |
| Apps Script | `main`: bản chưa đánh số (PR #207). Nhánh: phiên bản 4 (Thu hồi, cổng duyệt B3). Bản đang chạy trong tài khoản mẹ: **không kiểm được** từ bản clone | `cong-cu/drive-chuan-bi/` |
| Sao lưu, khôi phục | Mã sao lưu mã hoá đã lên `main` (#198). Host chưa có bản sao lưu nào được nghiệm thu; tự động đang tắt (theo bàn giao). Nhánh thêm "tự chuẩn bị": khi Drive sao lưu đã nối **và** đã có khoá thì tự chép lượt đầu, tự thử khôi phục, đạt mới tự bật | `phong/thu_kho.py` |
| Bảo mật, quyền | Host đọc Drive `drive.readonly`; có mật khẩu trang (#197) trong mã. `drive_chi_ban`, `tri_thuc_hoi`, `quan_ly`, `tu_quyet` và việc đã đặt mật khẩu trang trên Host: **chỉ theo báo cáo**, không đọc được cấu hình Host | `docs/`, mã |

## Bước 3: dự án đang ở đâu

**Đã lên production và đang chạy** (gộp `main`, Host tự cập nhật): đồng bộ Syncthing, trang điều hành có mật khẩu, kéo Drive chỉ đọc theo
File ID và sổ phiên bản, kho tri thức, AI tài liệu (chỉ quản trị viên), báo cáo điều hành, hỗ trợ quyết định, mã sao lưu mã hoá (chưa có đích).
Trên dữ liệu thật mới có: Host đọc đúng thư mục Cuong theo File ID; ba ngăn của Cuong tạo trên Drive thật (theo báo cáo, không tự kiểm lại);
thư mục Cuong chưa có tài liệu doanh nghiệp.

**Đã viết, chưa triển khai** (nhánh `san-sang-van-hanh`, kiểm thử giả lập đạt theo commit): Thu hồi quyền khi nghỉ việc có xác nhận và chép tệp
sang `_LuuTru_NghiViec`; tắt chia sẻ lại trên bàn; cổng duyệt phiên bản Apps Script; tự chuẩn bị sao lưu; tự khởi động khi Windows bật (cần chủ
gõ mật khẩu Windows một lần); PDF scan đánh dấu "chỉ đọc một phần"; lấy lại phiên bản cũ từ sổ phiên bản.

**Chưa làm:** danh sách Gmail nhân sự; tài liệu thật; triển khai Apps Script v4 lên tài khoản mẹ; đích và khoá sao lưu; Telegram; mở rộng
ngoài bàn Cuong; nghiệm thu cả quy trình trên dữ liệu thật.

**Bắt buộc còn thiếu trước khi đưa dữ liệu thật vào:**
1. Bản chép khi thu hồi chỉ được xác nhận bằng **cùng cỡ tệp** (`lamThuHoi_`, `kiemThuHoi_`); với Google Docs/Sheets cỡ luôn là 0 nên kiểm này
   không có nghĩa. Đang sửa ở việc 2 dưới đây.
2. Thử khôi phục sao lưu tính tệp rclone "không kiểm được mã băm" (chỉ so cỡ) vào số "khớp" và vẫn cho "đạt" (`_thu_lam`). Đang sửa ở việc 2.
3. Một bản sao lưu thật được thử khôi phục đạt (cần chủ chọn đích, tạo khoá).
4. Triển khai Apps Script (sau khi bản sửa ở việc 2 được duyệt) và duyệt phiên bản ở ô B3; thử Thu hồi trên một Gmail thử.
5. Tự khởi động không cần đăng nhập (cần chủ chạy `Cai-tu-khoi-dong.cmd` một lần) và BIOS "Restore AC Power Loss".

**Việc tiếp theo có giá trị nhất:** gộp nhánh `san-sang-van-hanh` sau khi sửa phần kiểm toàn vẹn (việc 2–4), rồi chủ làm các bước một lần
còn lại để có bản sao lưu đầu tiên được nghiệm thu.
