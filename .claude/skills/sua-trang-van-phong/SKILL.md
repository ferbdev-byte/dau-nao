---
name: sua-trang-van-phong
description: Sửa trang điều hành trong van-phong/. Kích hoạt khi sửa giao diện, cảnh 3D, chữ trên trang, số liệu hiển thị, hoặc sửa máy chủ (server.py và thienkhu/may_chu).
---

# Sửa trang văn phòng

Người làm: agent `tho-trang`. Người duyệt: agent `kiem-duyet`. Không có thay đổi nào bỏ qua bước duyệt.

## Bước 1: Tìm đúng chỗ sửa

| File | Chứa gì |
|---|---|
| `van-phong/src/dau.html` | Tiêu đề, phông chữ, chọn nền sáng tối |
| `van-phong/src/css/*.css` | Kiểu trang, mỗi phần một file; biến màu ở `nen.css` |
| `van-phong/src/than.html` | Khung trang: thanh bên, các trang, màn khoá |
| `van-phong/src/js/du-lieu.js` | Dữ liệu và thẻ hồ sơ |
| `van-phong/src/js/canh-3d.js` | Cảnh 3D |
| `van-phong/src/js/mo-phong.js` | Mô phỏng và mệnh lệnh |
| `van-phong/src/js/camera.js` | Camera và khung chat |
| `van-phong/src/js/truc-tiep.js` | Đọc trạng thái trực tiếp |
| `van-phong/src/js/bang-dieu-hanh.js`, `ke-hoach.js`, `vong-lap.js`, `ban-viec.js`, `trang.js` | Giao diện, kế hoạch, vòng lặp và bảng lệnh, Bàn Việc, các trang |
| `van-phong/src/build.py` | Thứ tự ghép các file trên thành `index.html` |
| `van-phong/server.py`, `van-phong/thienkhu/may_chu/` | Máy chủ, chỉ nghe ở `127.0.0.1:8765`. `server.py` chỉ nạp các phần; vòng lặp, lệnh từ trang và `/api` nằm trong `may_chu`, mỗi việc một file |

Không sửa `van-phong/index.html`: file đó dựng từ `src`.

## Bước 2: Sửa
- Sửa ít nhất có thể để xong việc.
- Chữ trên giao diện và nhật ký viết bằng tiếng Việt có dấu.
- Đổi giao diện (bố cục, màu, chữ, nút, ô nhập, chuyển động) thì đọc thêm `.claude/skills/frontend-design/SKILL.md`, `.claude/skills/better-ui/SKILL.md` và `.claude/skills/better-accessibility/SKILL.md`. Chỉ lấy công thức CSS thuần hay GSAP đặt sẵn: trang không dùng React, Tailwind hay Motion. Lời của ba skill đó khác skill này, hay khác kiểu Astryx trang đang dùng, thì giữ cái của trang.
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

## Bước 6: Nếu đụng máy chủ (`server.py`, `thienkhu/may_chu`)
- Kiểm tra lại ba điều: vẫn nghe ở `127.0.0.1`; `/api/ask` vẫn chỉ có quyền đọc (`ASK_ALLOW`, `ASK_DENY` không bị nới); không thêm mã đọc nội dung file trong kho.
- Nhắc anh Cường: thay đổi chỉ có hiệu lực sau khi khởi động lại tiến trình `pythonw` đang chạy `server.py`. Không tự khởi động lại khi anh chưa đồng ý.

## Bước 7: Giao cho Kiểm Duyệt
Làm trên nhánh riêng, mở PR. Phần mô tả ghi: sửa gì, file nào, đã kiểm tra gì, chưa kiểm tra gì, có cần khởi động lại máy chủ không. Rồi gọi `kiem-duyet`. Kiểm Duyệt chưa cho qua thì sửa theo danh sách lỗi và lặp lại từ bước 3.

## Không được
- Không sửa tay `index.html`.
- Không cho máy chủ nghe ngoài `127.0.0.1`.
- Không nới quyền `/api/ask`.
- Không tự gộp PR.
