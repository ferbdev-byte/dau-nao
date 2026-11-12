---
name: sao-luu-kho
description: Cài và kiểm tra sao lưu kho C:\Kho bằng rclone. Kích hoạt khi cài sao lưu lần đầu, khi kiểm tra bản sao lưu còn chạy không, khi trang báo bản sao lưu cũ, hoặc khi đến kỳ thử khôi phục hằng tháng.
---

# Sao lưu kho

Người làm: agent `thu-kho`. Hai đích: cloud mỗi đêm, ổ cứng ngoài mỗi tuần. Nhật ký chung: `C:\rclone\backup.log`. Trang "Thành Thiên Khu" đọc thời gian sửa của file nhật ký này để biết lần sao lưu gần nhất.

## Cần anh Cường cung cấp
1. **Hãng cloud** sẽ dùng (ví dụ Google Drive, OneDrive, Backblaze B2) và dung lượng còn trống.
2. **Tự đăng nhập một lần:** anh Cường chạy `C:\rclone\rclone.exe config`, tạo một remote (đề nghị đặt tên `khocloud`) và đăng nhập trên trình duyệt. Agent không đăng nhập thay và không xem `rclone.conf`.
3. **Ký tự ổ ngoài** (ví dụ `E:`), và ổ đó cắm vào ngày nào trong tuần.
4. **Đồng ý tạo lịch chạy** trên máy host (Task Scheduler). Đây là thay đổi lâu dài trên máy nên phải hỏi trước.

Thiếu mục nào thì dừng ở đó và hỏi, không đoán.

## Cài lần đầu

1. **Kiểm tra rclone.** `C:\rclone\rclone.exe version`. Chưa có thì báo anh Cường tải rclone về `C:\rclone\`.

2. **Kiểm tra remote.** `C:\rclone\rclone.exe listremotes` phải thấy tên remote anh Cường đã tạo. Lệnh này chỉ hiện tên.

3. **Chạy thử, chưa chép gì:**

   ```
   C:\rclone\rclone.exe copy C:\Kho khocloud:kho --dry-run
   ```

   Đọc kết quả: số file, dung lượng, lỗi.

4. **Chạy thật lần đầu:**

   ```
   C:\rclone\rclone.exe copy C:\Kho khocloud:kho --backup-dir khocloud:kho-ban-cu/<YYYY-MM-DD> --log-file C:\rclone\backup.log --log-level INFO
   ```

   `copy` không xoá gì ở đích. `--backup-dir` giữ lại bản cũ của file bị ghi đè.

5. **Sao lưu ra ổ ngoài** (thay `E:` bằng ký tự anh Cường cho):

   ```
   C:\rclone\rclone.exe copy C:\Kho E:\Kho-sao-luu --backup-dir E:\Kho-ban-cu\<YYYY-MM-DD> --log-file C:\rclone\backup.log --log-level INFO
   ```

   Ổ chưa cắm thì lệnh báo lỗi; ghi lại và báo, không chép sang ổ khác.

6. **Đặt lịch.** Sau khi anh Cường đồng ý, người điều phối tạo hai file lệnh trong `C:\rclone\` (`sao-luu-dem.cmd`, `sao-luu-tuan.cmd`) chứa hai lệnh trên với ngày lấy từ `%date%`, rồi đưa anh Cường hai lệnh để chạy:

   ```
   schtasks /Create /TN "ThienKhu-SaoLuu-Dem" /TR "C:\rclone\sao-luu-dem.cmd" /SC DAILY /ST 23:30
   schtasks /Create /TN "ThienKhu-SaoLuu-Tuan" /TR "C:\rclone\sao-luu-tuan.cmd" /SC WEEKLY /D SUN /ST 12:00
   ```

   Giờ và ngày đổi theo ý anh Cường. Thủ Kho không tự chạy `schtasks`.

## Kiểm tra định kỳ

1. Xem thời gian sửa và các dòng cuối của `C:\rclone\backup.log`. Quá 26 giờ chưa có lượt mới thì báo.
2. Tìm dòng `ERROR` trong nhật ký. Chỉ báo số lỗi và tên file lỗi.
3. `C:\rclone\rclone.exe size khocloud:kho` để biết số file và dung lượng trên cloud, so với kho.
4. Lưu ý: cả hai lượt ghi chung một nhật ký, nên nhật ký mới chưa chắc là lượt cloud mới. Xem dòng trong nhật ký để biết lượt nào vừa chạy.

## Thử khôi phục mỗi tháng

1. Chọn một thư mục, mỗi tháng một thư mục khác nhau (ví dụ `Nhan-vien\<Tên>`).
2. Chép từ bản sao lưu về chỗ thử, không phải về kho:

   ```
   C:\rclone\rclone.exe copy khocloud:kho/Nhan-vien/<Tên> C:\rclone\thu-khoi-phuc\<YYYY-MM-DD>
   ```

3. So với bản gốc:

   ```
   C:\rclone\rclone.exe check C:\Kho\Nhan-vien\<Tên> C:\rclone\thu-khoi-phuc\<YYYY-MM-DD> --one-way
   ```

4. Báo kết quả: số file khớp, số file lệch, số file thiếu. File vừa sửa sau lượt sao lưu gần nhất lệch là bình thường; nêu rõ.
5. Thư mục thử để nguyên. Báo anh Cường đường dẫn để anh tự xoá khi xem xong.

Khôi phục thật vào kho chỉ làm khi anh Cường yêu cầu rõ, và anh là người quyết định chép file nào về.

## Không được
- `C:\Kho` không bao giờ là đích của lệnh chép.
- Không chạy `rclone delete`, `rclone purge`, `rclone move`, `rclone sync` không có `--backup-dir`, `robocopy /MIR`, `/PURGE`, `/MOVE`.
- Không mở `rclone.conf`, không chạy `rclone config show`, `rclone config dump`.
