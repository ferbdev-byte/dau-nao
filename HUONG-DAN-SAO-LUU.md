# Sao lưu kho Thiên Khu

Máy chủ Thiên Khu (`van-phong/server.py`) tự sao lưu `C:\Kho` lúc 22h mỗi ngày, và khi bấm **Sao lưu ngay** ở thẻ Thủ Kho trên trang. rclone đã cài sẵn trên máy host. Việc còn lại là cho nó biết nơi nhận; có nơi nào thì sao lưu ra nơi đó.

## Nơi nhận 1: cloud (anh Cường làm một lần)

1. Mở cmd, gõ `rclone config`.
2. Chọn `n` (new remote), đặt tên đúng là `thienkhu`.
3. Chọn hãng cloud của anh trong danh sách (Google Drive, OneDrive, Dropbox, pCloud, S3…), rồi làm theo các bước đăng nhập trên trình duyệt.
4. Xong thì gõ `rclone lsd thienkhu:` để thử. Thấy danh sách thư mục là được.

Trong vòng một phút, thẻ Thủ Kho trên trang sẽ ghi "cloud đã nối". Bản sao lưu nằm ở `thienkhu:Kho`.

## Nơi nhận 2: ổ cứng ngoài

1. Cắm ổ vào máy host.
2. Đổi nhãn ổ thành `SAOLUU` (chuột phải vào ổ trong This PC, chọn Rename).

Máy chủ tự nhận ra ổ có nhãn chứa `SAOLUU`, `BACKUP` hoặc `THIENKHU`. Bản sao lưu nằm ở `<ổ>:\ThienKhu\Kho`.

## Cách sao lưu chạy

- Chỉ chép một chiều, từ kho ra ngoài. Không bao giờ ghi ngược vào `C:\Kho`, không xoá gì ở đích.
- File bị sửa thì bản cũ được giữ lại trong `Kho-cu\<ngày-giờ>` ở đích.
- Bỏ qua file có tên giống cookie, mật khẩu, `.env`, khoá riêng; những thứ đó thuộc về kho mật khẩu riêng.
- Nhật ký ở `C:\rclone\backup.log`. Trang cảnh báo khi bản sao lưu cũ hơn 26 giờ.

## Thử khôi phục

Bản sao lưu chưa thử khôi phục thì chưa tính là có. Mỗi tháng một lần:

```
rclone copy thienkhu:Kho\Nhan-vien\<Tên> C:\rclone\thu-khoi-phuc\<ngày>
rclone check C:\Kho\Nhan-vien\<Tên> C:\rclone\thu-khoi-phuc\<ngày>
```

Không bao giờ khôi phục thẳng vào `C:\Kho`.

## Về dung lượng

Máy host hiện chỉ có một ổ C 1TB. Kho 5 đến 20TB sẽ cần thêm ổ; khi có ổ mới, đặt biến môi trường `DAUNAO_KHO` trỏ tới đường dẫn kho mới rồi khởi động lại máy chủ.
