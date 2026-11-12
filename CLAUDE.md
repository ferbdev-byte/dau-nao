# Thiên Khu

Kho mã của "Thiên Khu": bộ não điều phối kho giấy tờ `C:\Kho` của nhóm anh Cường. Repo này nằm tại `C:\Kho\_DAU-NAO`.

## Có gì trong repo
- `HUONG-DAN-DAU-NAO.md`: quy tắc vận hành kho. Đọc trước khi làm bất cứ việc gì đụng tới `C:\Kho`.
- `van-phong/`: trang "Thành Thiên Khu" chạy trực tiếp trên máy host.
  - `server.py`: máy chủ Python thuần, chỉ nghe ở `127.0.0.1:8765`. Nó đọc tên file, kích thước và thời gian sửa trong `C:\Kho`, trạng thái Syncthing và Claude CLI; không đọc nội dung file.
  - `src/head.html`, `src/s1.js` … `src/s6.js`: mã nguồn của trang.
  - `index.html`: file máy chủ phục vụ, dựng từ `src`. Không sửa tay.
  - `three.min.js`, `OrbitControls.js`: thư viện Three.js r128 đặt sẵn để trang chạy không cần mạng.
- `Bao-cao/`, `Cho-xoa/`: báo cáo hằng ngày và file chờ xóa. Không nằm trong git.
- `.claude/agents/`, `.claude/skills/`: đội agent (Giao Liên, Thủ Kho, Thư Ký, Két Sắt, Thợ Trang, Kiểm Duyệt) và các skill hướng dẫn từng việc; bắt đầu từ skill `thien-khu-dieu-phoi`.

## Quy tắc bắt buộc
1. Không đọc, sao chép hay nhắc tới nội dung cookie, mật khẩu, mã đăng nhập. Thấy file như vậy thì chỉ báo tên file.
2. Không xóa và không sửa nội dung file của nhân viên trong `C:\Kho\Nhan-vien`. Cần dọn thì chuyển vào `C:\Kho\_DAU-NAO\Cho-xoa` và ghi lý do.
3. `server.py` chỉ được nghe ở `127.0.0.1`. Không mở ra mạng ngoài khi anh Cường chưa đồng ý.
4. `/api/ask` chỉ được gọi Claude với quyền đọc (Read, Glob, Grep).
5. Ở chế độ trực tiếp, trang chỉ hiện số liệu đo được thật. Số liệu ví dụ chỉ dùng ở chế độ mô phỏng và phải ghi rõ là mô phỏng.
6. Giao diện, nhật ký và báo cáo viết bằng tiếng Việt.

## Cách làm việc
- Sửa trang: sửa trong `van-phong/src`, rồi chạy `python van-phong/src/build.py` để dựng lại `index.html`.
- Kiểm tra `index.html` có khớp với `src` không: `python van-phong/src/build.py --check`.
- Xem bản mô phỏng: `http://localhost:8765/#mo-phong`. Bản trực tiếp: `http://localhost:8765`.
- Máy chủ đọc lại `index.html` mỗi lần tải trang nên sửa giao diện không cần khởi động lại. Sửa `server.py` thì phải khởi động lại tiến trình `pythonw` đang chạy nó.
