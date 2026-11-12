---
name: sua-trang-van-phong
description: Sửa trang Thành Thiên Khu trong van-phong/. Kích hoạt khi sửa giao diện, cảnh 3D, chữ trên trang, số liệu hiển thị, hoặc sửa máy chủ server.py.
---

# Sửa trang văn phòng

Người làm: agent `tho-trang`. Người duyệt: agent `kiem-duyet`. Không có thay đổi nào bỏ qua bước duyệt.

## Bước 1: Tìm đúng chỗ sửa

| File | Chứa gì |
|---|---|
| `van-phong/src/head.html` | Tiêu đề, CSS, khung trang |
| `van-phong/src/s1.js` | Dữ liệu và thẻ hồ sơ |
| `van-phong/src/s2.js` | Cảnh 3D |
| `van-phong/src/s3.js` | Mô phỏng và mệnh lệnh |
| `van-phong/src/s4.js` | Camera và khung chat |
| `van-phong/src/s5.js` | Đọc trạng thái trực tiếp |
| `van-phong/src/s6.js` | Giao diện và vòng lặp |
| `van-phong/server.py` | Máy chủ, chỉ nghe ở `127.0.0.1:8765` |

Không sửa `van-phong/index.html`: file đó dựng từ `src`.

## Bước 2: Sửa
- Sửa ít nhất có thể để xong việc.
- Chữ trên giao diện và nhật ký viết bằng tiếng Việt có dấu.
- Số liệu ở bản trực tiếp phải lấy từ `/api/state`. Số ví dụ chỉ nằm trong nhánh mô phỏng và phải ghi rõ là mô phỏng.

## Bước 3: Dựng lại

```
python van-phong/src/build.py
```

## Bước 4: Kiểm tra khớp

```
python van-phong/src/build.py --check
```

Lệnh báo lệch thì dựng lại rồi kiểm tra lại. Không giao khi còn lệch.

## Bước 5: Xem cả hai bản
- Bản mô phỏng: `http://localhost:8765/#mo-phong`
- Bản trực tiếp: `http://localhost:8765`

Máy chủ đọc lại `index.html` mỗi lần tải trang, nên sửa giao diện chỉ cần tải lại. Xem cả hai bản vì hai bản đi hai nhánh mã khác nhau; mở bảng điều khiển của trình duyệt xem có lỗi không.

Không xem được (máy chủ không chạy, không có trình duyệt) thì ghi rõ trong phần bàn giao là chưa xem, không viết "đã kiểm tra".

## Bước 6: Nếu đụng `server.py`
- Kiểm tra lại ba điều: vẫn nghe ở `127.0.0.1`; `/api/ask` vẫn chỉ có quyền đọc (`ASK_ALLOW`, `ASK_DENY` không bị nới); không thêm mã đọc nội dung file trong kho.
- Nhắc anh Cường: thay đổi chỉ có hiệu lực sau khi khởi động lại tiến trình `pythonw` đang chạy `server.py`. Không tự khởi động lại khi anh chưa đồng ý.

## Bước 7: Giao cho Kiểm Duyệt
Làm trên nhánh riêng, mở PR. Phần mô tả ghi: sửa gì, file nào, đã kiểm tra gì, chưa kiểm tra gì, có cần khởi động lại máy chủ không. Rồi gọi `kiem-duyet`. Kiểm Duyệt chưa cho qua thì sửa theo danh sách lỗi và lặp lại từ bước 3.

## Không được
- Không sửa tay `index.html`.
- Không cho máy chủ nghe ngoài `127.0.0.1`.
- Không nới quyền `/api/ask`.
- Không tự gộp PR.
