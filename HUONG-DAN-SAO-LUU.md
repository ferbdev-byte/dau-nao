# Sao lưu kho Bảo Long Scrap

Máy chủ (`van-phong/server.py`) tự sao lưu `C:\Kho` lúc 22h mỗi ngày, và khi bấm **Sao lưu ngay** ở thẻ Thủ Kho trên trang. rclone đã cài sẵn trên máy host. Việc còn lại là cho nó biết nơi nhận; có nơi nào thì sao lưu ra nơi đó.

## Nơi nhận 1: Google Drive (đăng nhập một lần ngay trên trang)

1. Trên trang điều hành, bấm toà **Cloud**, rồi bấm **Đăng nhập Google Drive**. Khi kho chưa có nơi sao lưu, mục "Cần để ý" cũng có nút này.
2. Trình duyệt trên máy host mở trang đăng nhập của Google. Người điều hành tự đăng nhập rồi bấm cho phép. Có 5 phút; quá giờ thì bấm đăng nhập lại.
3. Thẻ Cloud ghi "Đã nối Google Drive". Bản sao lưu nằm trong thư mục `Kho` trên Drive.

Điều cần biết:

- Máy chủ không thấy mật khẩu. rclone tự cất mã truy cập trong `%APPDATA%\rclone\rclone.conf` trên máy host: ngoài kho, không đồng bộ đi đâu, và máy chủ không đọc file đó.
- Quyền xin là "chỉ những file do chính ứng dụng này tạo": máy chủ không thấy phần còn lại của Drive.
- Đổi tài khoản: ở thẻ Cloud bấm **Ngắt Google Drive** hai lần, rồi đăng nhập lại. Ngắt không xoá gì trên Drive. Muốn thu hồi hẳn quyền thì gỡ ứng dụng rclone trong phần bảo mật của tài khoản Google.
- Trình duyệt không tự mở: thẻ Cloud có nút **Mở lại trang đăng nhập**. Link đó chỉ mở được trên chính máy host.

Hãng cloud khác (OneDrive, Dropbox, pCloud, S3…): mở cmd trên máy host, gõ `rclone config`, tạo remote tên đúng là `saoluu`, rồi gõ `rclone lsd saoluu:` để thử.

## Nơi nhận 2: ổ cứng ngoài

1. Cắm ổ vào máy host.
2. Đổi nhãn ổ thành `SAOLUU` (chuột phải vào ổ trong This PC, chọn Rename).

Máy chủ tự nhận ra ổ có nhãn chứa `SAOLUU` hoặc `BACKUP`. Bản sao lưu nằm ở `<ổ>:\SaoLuu\Kho`.

## Cách sao lưu chạy

- Chỉ chép một chiều, từ kho ra ngoài. Không bao giờ ghi ngược vào `C:\Kho`, không xoá gì ở đích.
- File bị sửa thì bản cũ được giữ lại trong `Kho-cu\<ngày-giờ>` ở đích.
- Bỏ qua file có tên giống cookie, mật khẩu, `.env`, khoá riêng; những thứ đó thuộc về kho mật khẩu riêng.
- Nhật ký ở `C:\rclone\backup.log`. Trang cảnh báo khi bản sao lưu cũ hơn 26 giờ.

## Thử khôi phục

Bản sao lưu chưa thử khôi phục thì chưa tính là có. Mỗi tháng một lần:

```
rclone copy saoluu:Kho\Nhan-vien\<Tên> C:\rclone\thu-khoi-phuc\<ngày>
rclone check C:\Kho\Nhan-vien\<Tên> C:\rclone\thu-khoi-phuc\<ngày>
```

Không bao giờ khôi phục thẳng vào `C:\Kho`.

## Về dung lượng

Máy host hiện chỉ có một ổ C 1TB. Kho 5 đến 20TB sẽ cần thêm ổ; khi có ổ mới, đặt biến môi trường `DAUNAO_KHO` trỏ tới đường dẫn kho mới rồi khởi động lại máy chủ.
