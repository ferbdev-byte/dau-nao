# Sao lưu kho Bảo Long Scrap

Máy chủ (`van-phong/server.py`) tự sao lưu `C:\Kho` lúc 22h mỗi ngày, và khi bấm **Sao lưu ngay** ở thẻ Sao Lưu trên trang. rclone đã cài sẵn trên máy host. Việc còn lại là cho nó biết nơi nhận; có nơi nào thì sao lưu ra nơi đó.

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

## Kéo tài liệu Google Docs của công ty về kho

Google Docs, Sheets, Slides chỉ là đường link, không phải file trên máy: không bỏ vào thư mục để đồng bộ được, và ai có quyền trên Drive cũng xoá hay sửa được. Toà **Tài Liệu Drive** kéo các thư mục Drive của công ty về máy chủ thành file thật: Docs thành `.docx`, Sheets thành `.xlsx`, Slides thành `.pptx`. Trong giờ làm (7:00 đến 19:00) máy kéo lại mỗi 15 phút, chỉ tải file mới hoặc vừa sửa; ngoài giờ thì kéo lúc 21:30. Đổi được trong `cau-hinh.json`: `drive_lap_phut` (0 là chỉ kéo mỗi đêm), `drive_gio_lam_tu`, `drive_gio_lam_den`, `gio_keo_drive`.

Người điều hành làm hai việc, một lần, ngay trên toà đó:

1. Bấm **Đăng nhập Google để đọc tài liệu**. Trình duyệt trên máy host mở trang của Google; tự đăng nhập bằng tài khoản Google thấy được tài liệu của công ty. Đây là lần đăng nhập riêng, chỉ xin quyền đọc. Lần đăng nhập ở toà Cloud (để sao lưu) không dùng được cho việc này: nó được cấp quyền hẹp nhất, chỉ thấy file do chính phần sao lưu tạo ra.
2. Bấm **Chọn thư mục Drive** rồi gõ tên thư mục chứa tài liệu của công ty, đúng như trên Drive, có dấu. Nhiều thư mục thì cách nhau bằng dấu chấm phẩy, ví dụ `Tai lieu cong ty; Hop dong khach`. Thư mục con thì gõ kiểu `Cong ty/Tai lieu`. Máy tự tìm mỗi tên ở **Drive của tôi**, rồi **Được chia sẻ với tôi**, rồi **Drive dùng chung** (thì gõ tên Drive dùng chung trước, ví dụ `Cong ty/Ke toan`, hoặc chỉ tên Drive dùng chung để lấy cả Drive đó). Gõ đúng `Được chia sẻ với tôi` thì kéo mọi thứ đã được chia sẻ cho tài khoản này. Chọn xong máy kéo về ngay.

Nhân viên để tài liệu ở Drive riêng của mình thì có hai cách: chuyển file vào thư mục chung của công ty, hoặc chia sẻ thư mục làm việc của mình cho tài khoản đã đăng nhập ở bước 1 rồi người điều hành thêm tên thư mục đó vào danh sách. Của ai đứng tên thì người đó mang đi được, nên lâu dài nên để ở thư mục của công ty.

| Chuyện xảy ra trên Drive | Ở kho của công ty |
|---|---|
| Thêm file | Lượt kéo kế (giờ làm thì trong 15 phút) có trong `Luu-tru\_Drive\<tên thư mục>` |
| Sửa file | Bản mới thay vào; bản cũ chuyển sang `Luu-tru\_Drive-cu\<ngày>\<tên thư mục>` |
| Xoá file | Không đổi gì: file vẫn còn trong kho |

- Máy chỉ đọc Drive, không ghi, không xoá gì trên đó. Lối tắt trên Drive không được đi theo: chỉ file nằm thật trong thư mục đã chọn mới được kéo.
- File kéo về vào mục lục tài liệu. Các bàn gõ tên (hay chữ bên trong) vào ô **Lấy tài liệu** của Bàn Việc, hoặc dán thẳng link Google Docs, Sheets, Slides: máy chủ lấy riêng file đó từ Drive về ngay để giao bản mới nhất. Link của file nằm ngoài các thư mục đã chọn thì máy chủ không lấy, kể cả khi tài khoản đăng nhập đọc được.
- Thư mục đã chọn là kho chung: file trong đó được đưa thẳng cho bàn xin. File mang dấu lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý (theo tên file, tên thư mục chứa nó như `Ke toan`, `Nhan su`, `Mat`, `Rieng`, hay chữ bảng lương bên trong) thì chờ người điều hành duyệt ở Cần để ý. Máy đoán sai thì bấm **Xếp lại** ở thẻ Tài liệu: máy theo mục người điều hành chọn.
- File Drive không đưa cho đầu não: tên là tên file trên Drive, mục đoán từ tên. Thẻ của toà chỉ có số đếm. Thư mục kéo về nằm trong kho nên được sao lưu cùng kho.
- Máy chủ không thấy mật khẩu Google: rclone tự cất mã truy cập trong file cấu hình của nó, ngoài kho. Nút **Ngắt phần đọc tài liệu** gỡ lần đăng nhập khỏi máy host; file đã kéo về vẫn nguyên.
- Kéo hỏng (sai tên thư mục, mất mạng) thì có dòng trong Cần để ý, kèm nút kéo lại.

