---
name: quet-file-nhay-cam
description: Dò trong kho C:\Kho các file có tên nghi chứa cookie, mật khẩu, token, .env, session. Kích hoạt khi có file mới tên đáng ngờ, khi trang báo có file nhạy cảm, hoặc khi rà định kỳ hằng tuần.
---

# Quét file nhạy cảm

Người làm: agent `ket-sat`. Chỉ dò theo tên file. Không mở file nào trong kho.

## Bước 1: Lấy danh sách từ khoá
Đọc `SENS` và `SENS_GLOBS` trong `van-phong/thienkhu/may_chu/nen.py`. Đó là danh sách gốc, máy chủ cũng dùng nó. Hiện gồm: cookie, password, passwd, mật khẩu (các cách viết có dấu, không dấu, có gạch), token, secret, credential, session, `.env`, `id_rsa`, `.pem`, `.pfx`, `.kdbx`, 2fa, private key.

## Bước 2: Dò theo tên bằng Glob
Chạy Glob trong `C:\Kho\Nhan-vien` và `C:\Kho\Chung`, mỗi từ khoá một mẫu, ví dụ:

```
**/*cookie*
**/*password*
**/*passwd*
**/*mat-khau*
**/*matkhau*
**/*mat_khau*
**/*mat khau*
**/*mật khẩu*
**/*token*
**/*secret*
**/*credential*
**/*session*
**/*.env
**/*id_rsa*
**/*.pem
**/*.pfx
**/*.kdbx
**/*2fa*
```

Glob phân biệt chữ hoa chữ thường ở một số máy: dò thêm dạng viết hoa chữ đầu (`*Cookie*`, `*Password*`, `*Token*`, `*Secret*`, `*Mật khẩu*`).

Không dùng Grep và Read trên hai thư mục này.

## Bước 3: Lọc kết quả
Với mỗi file tìm được, chỉ dựa vào tên và đường dẫn để xếp loại:

- **Gần như chắc chắn:** `cookies.txt`, `.env`, `id_rsa`, file `.kdbx`, `.pem`, `.pfx`, tên có "mật khẩu" hay "password".
- **Cần hỏi lại:** tên chỉ chứa từ chung như "session", "token" trong ngữ cảnh khác (ví dụ "Bien-ban-session-hop.docx").

Không mở file để phân loại. Không chắc thì xếp vào "cần hỏi lại".

## Bước 4: Báo cáo
Trả về bảng bằng tiếng Việt:

| Đường dẫn | Tên file | Của ai | Vì sao nghi | Đề nghị |
|---|---|---|---|---|

Cột "Đề nghị" chỉ có hai lựa chọn: anh Cường chuyển sang kho mật khẩu riêng, hoặc hỏi lại chủ file. Kèm tổng số file theo từng người.

Không tìm thấy gì thì nói rõ đã dò những mẫu nào và trong thư mục nào.

## Bước 5: Việc tiếp theo
- Két Sắt dừng ở báo cáo. Việc chuyển file là của anh Cường.
- Nếu file đã đồng bộ sang máy khác hoặc đã lên bản sao lưu cloud, ghi chú điều đó để anh Cường biết cần đổi mật khẩu, không chỉ chuyển file.
- Đề nghị người điều phối nhờ `giao-lien` kiểm tra `.stignore` của thư mục đó đã có mẫu tương ứng chưa.

## Không được
- Không đọc nội dung file nghi nhạy cảm, kể cả một dòng.
- Không chép giá trị, tên tài khoản hay đoạn trích vào báo cáo. Chỉ tên file và đường dẫn.
- Không tự chuyển, đổi tên, xoá file.
