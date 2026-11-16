---
name: ghep-may-nhan-vien
description: Ghép máy của một nhân viên vào Syncthing trên máy host. Kích hoạt khi thêm người mới vào nhóm, khi có Device ID mới, hoặc khi một nhân viên đổi máy.
---

# Ghép máy nhân viên

Người làm: agent `giao-lien`. Mọi lệnh gọi API Syncthing ở `127.0.0.1`, lấy API key vào biến như hướng dẫn trong `.claude/agents/giao-lien.md`, không in key ra.

## Cần có trước khi bắt đầu
- Tên nhân viên viết không dấu, không khoảng trắng (ví dụ `Lan`, `Minh-Anh`), dùng làm tên thư mục.
- Device ID của máy nhân viên (xem trong Syncthing trên máy họ: Hành động → Hiện ID).
- Phòng ban, nếu người đó cần thư mục `Chung\<Phòng-ban>`.
- Anh Cường đồng ý thêm người này.

## Các bước

1. **Ghi vào danh sách.** Người điều phối thêm một dòng vào bảng "Danh sách nhân viên" trong `docs/HUONG-DAN-DAU-NAO.md` sau khi anh Cường đồng ý. Chưa có dòng này thì Giao Liên không ghép.

2. **Xem cấu hình hiện có.** `GET /rest/config/devices` và `GET /rest/config/folders`. Nếu Device ID hoặc thư mục `nv-<ten>` đã có thì báo lại, không tạo trùng.

3. **Thêm thiết bị.** `POST /rest/config/devices` với `deviceID`, `name` là tên nhân viên. Để `autoAcceptFolders` là `false` và `introducer` là `false`.

4. **Tạo thư mục đồng bộ riêng.** `POST /rest/config/folders`:
   - `id`: `nv-<ten>` viết thường;
   - `label`: tên nhân viên;
   - `path`: `C:\Kho\Nhan-vien\<Tên>` (Syncthing tự tạo thư mục nếu chưa có);
   - `type`: `sendreceive`;
   - `devices`: chỉ gồm máy host và máy của người đó;
   - `versioning`: `{"type": "staggered", "params": {"maxAge": "2592000"}}` để máy host giữ bản cũ 30 ngày khi file bị sửa hoặc xoá từ máy nhân viên.

5. **Đặt `.stignore`.** `POST /rest/db/ignores?folder=nv-<ten>` với các dòng:

   ```
   (?i)*cookie*
   (?i)*password*
   (?i)*passwd*
   (?i)*mat-khau*
   (?i)*matkhau*
   (?i)*mat_khau*
   (?i)*mat khau*
   (?i)*mật khẩu*
   (?i)*token*
   (?i)*secret*
   (?i)*credential*
   (?i)*session*
   (?i)*.env
   (?i)*id_rsa*
   (?i)*.pem
   (?i)*.pfx
   (?i)*.kdbx
   (?i)*2fa*
   ~$*
   *.tmp
   Thumbs.db
   desktop.ini
   ```

   Danh sách này đi theo `SENS_GLOBS` trong `van-phong/thienkhu/may_chu/nen.py`. `.stignore` không tự đồng bộ sang máy nhân viên: nó chỉ ngăn máy host nhận các file đó.

6. **Thư mục chung, nếu cần.** Thêm máy của người đó vào `devices` của thư mục `Chung\<Phòng-ban>` tương ứng. Chỉ phòng ban của họ.

7. **Nhờ nhân viên nhận thư mục.** Trên máy họ: chấp nhận máy host, chấp nhận thư mục `nv-<ten>`, chọn chỗ lưu.

8. **Kiểm tra bằng một file thử.** Nhờ nhân viên tạo file `thu-dong-bo.txt` trong thư mục của họ. Sau đó:
   - `GET /rest/system/connections`: máy của họ `connected: true`;
   - `GET /rest/db/completion?folder=nv-<ten>&device=<Device ID>`: `completion` là 100;
   - Glob `C:\Kho\Nhan-vien\<Tên>\thu-dong-bo.txt` thấy file.

   Xong thì nhờ nhân viên tự xoá file thử trên máy họ. Giao Liên không xoá.

9. **Báo lại.** Tên người, tên thư mục, tình trạng kết nối, kết quả file thử, việc còn dang dở.

## Không được
- Không chia sẻ gốc `C:\Kho` hay `C:\Kho\_DAU-NAO`.
- Không ghép máy của người chưa có trong danh sách.
- Không cho một máy thấy thư mục `Nhan-vien\<Tên>` của người khác.
- Không in API key.
