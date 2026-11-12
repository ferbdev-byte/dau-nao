# Hướng dẫn cho nhân viên: nối máy của bạn với kho Thiên Khu

Làm một lần, mất khoảng 10 phút. Sau đó mọi file bạn để trong thư mục làm việc sẽ tự về kho trung tâm.

## 1. Cài Syncthing

- Windows: tải "Syncthing Windows Setup" ở https://github.com/Bill-Stewart/SyncthingWindowsSetup/releases, cài với lựa chọn mặc định.
- Mac: tải ở https://syncthing.net/downloads/.

Cài xong, mở trình duyệt vào http://127.0.0.1:8384.

## 2. Gửi Device ID cho anh Cường

Trong trang Syncthing: **Actions → Show ID**. Chép cả dãy chữ số dài đó gửi anh Cường, kèm tên bạn muốn dùng làm tên thư mục (không dấu, không khoảng trắng, ví dụ `Loan` hoặc `Mai-Anh`).

## 3. Nhận lời mời

Sau khi anh Cường ghép máy, trang Syncthing của bạn hiện hai thông báo. Bấm:

1. **Add Device** cho máy tên HOST.
2. **Add** cho thư mục mang tên bạn, và chọn nơi đặt thư mục trên máy, ví dụ `D:\ThienKhu`.

## 4. Dùng hằng ngày

- Làm việc bình thường trong thư mục đó. Lưu file là file tự về kho, không cần bấm gì.
- Máy tắt hay mất mạng không sao; có mạng lại là đồng bộ tiếp.
- Lỡ xoá hay ghi đè nhầm: báo anh Cường, kho giữ bản cũ ít nhất 30 ngày.

## Không để vào thư mục này

Cookie, mật khẩu, mã đăng nhập, file `.env`, khoá riêng. Những thứ đó có kho mật khẩu riêng. File có tên như vậy sẽ bị cảnh báo trên trang của kho.
