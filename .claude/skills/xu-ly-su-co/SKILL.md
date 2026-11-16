---
name: xu-ly-su-co
description: Xử lý sự cố Bảo Long Scrap theo sổ tay. Kích hoạt khi trang điều hành không mở, khi máy host vừa khởi động lại, khi nghi có mã độc mã hoá file, khi trang báo "NGUY HIỂM: đang chia sẻ nhầm", hoặc khi ổ sắp đầy.
---

# Xử lý sự cố

Nguồn gốc là `docs/SO-TAY-SU-CO.md`. Đọc mục tương ứng trong đó trước khi làm; skill này chỉ tóm tắt và xếp thứ tự. Hai chỗ lệch nhau thì theo sổ tay và báo lại chỗ lệch.

## Nguyên tắc
1. **Kiểm tra chỉ đọc trước.** Xác nhận sự cố có thật và đo được gì thì ghi lại, chưa đổi gì.
2. **Hành động sau.** Việc khó hoàn tác phải hỏi anh Cường trước, theo Bước 4 của skill `thien-khu-dieu-phoi`: gỡ thiết bị hoặc thư mục đồng bộ, dừng hay khởi động lại máy chủ, khôi phục từ bản sao lưu, chuyển kho sang ổ khác. Câu hỏi nêu rõ sẽ làm gì, đụng tới đâu, hoàn tác thế nào.
3. Không xoá gì trong `C:\Kho` khi đang có sự cố. Không đọc nội dung file của nhân viên, không mở file cookie, mật khẩu, token.
4. Cái gì chưa đo được thì ghi "chưa đo được".

## Trang không mở

Kiểm tra:
1. `curl -s http://127.0.0.1:8765/api/ping`. Có trả lời thì máy chủ sống, lỗi nằm ở trình duyệt hoặc ở `index.html` (chạy `python van-phong/src/build.py --check`).
2. Không trả lời: chờ một phút rồi thử lại, lính canh tự dựng lại máy chủ sau khoảng 60 giây.
3. Vẫn không lên: đọc cuối `van-phong/server.log` và `van-phong/canh-gac.log` ở `C:\Kho\_DAU-NAO` để tìm lỗi.

Hành động: lính canh không chạy thì hỏi anh Cường, rồi chạy `pythonw C:\Kho\_DAU-NAO\van-phong\canh-gac.pyw`. Lỗi trong mã thì giao `tho-trang`, rồi `kiem-duyet`.

## Máy host vừa khởi động lại

Kiểm tra:
1. `curl -s http://127.0.0.1:8765/api/state`: máy chủ có lên không, `guard` có là `true` không, `sync.running` có là `true` không.
2. Không lên: xem như mục "Trang không mở". Nhiều khả năng chưa có lối tắt tới `canh-gac.pyw` trong thư mục Startup.
3. Chạy tiếp skill `kiem-tra-suc-khoe` để biết máy nào chưa kết nối lại và sao lưu có lỡ lượt nào không.

Hành động: báo anh Cường thứ chưa tự lên (máy chủ, Syncthing, Agent Orchestrator). Tạo lối tắt Startup, bật tự đăng nhập Windows và đặt BIOS bật lại khi có điện là việc anh Cường tự làm; agent chỉ nhắc.

## Nghi có mã độc mã hoá file

Kiểm tra (không mở nội dung file):
1. Người điều phối xem tên file và thời gian sửa trong `C:\Kho\Nhan-vien\<Tên>`: nhiều file đổi cùng lúc, đuôi lạ, tên bị đổi hàng loạt.
2. `giao-lien` xem máy đó có đang kết nối không (`GET /rest/system/connections`).
3. `thu-kho` xem lượt sao lưu gần nhất chạy lúc nào, trước hay sau thời điểm file bắt đầu đổi.

Hành động, theo thứ tự:
1. Tạm dừng máy đó trong Syncthing (Pause thiết bị, `PATCH /rest/config/devices/<Device ID>` với `{"paused": true}`). Việc này hoàn tác được bằng cách bỏ tạm dừng, nên `giao-lien` làm ngay rồi báo anh Cường liền sau đó.
2. Không xoá gì trong kho. Bản sạch nằm trong `.stversions` của thư mục đó.
3. Chưa chắc bản sao lưu còn sạch mà sắp tới lượt 22h: hỏi anh Cường để tạm dừng máy chủ cho nó không sao lưu đè. Phải dừng cả lính canh, không thì 60 giây sau máy chủ tự lên lại.
4. Khôi phục file (từ `.stversions` hoặc từ bản sao lưu theo `docs/HUONG-DAN-SAO-LUU.md`): hỏi anh Cường, chép bản cũ ra chỗ khác, không ghi đè vào thư mục của nhân viên.
5. Chỉ ghép lại máy đó sau khi anh Cường xác nhận máy đã cài lại sạch.

## Trang báo "NGUY HIỂM: đang chia sẻ nhầm"

Kiểm tra: `giao-lien` gọi `GET /rest/config/folders`, liệt kê thư mục nào có `path` là `C:\Kho`, `C:\Kho\Nhan-vien` hoặc nằm trong `C:\Kho\_DAU-NAO`, và từng thư mục đó đang chia cho thiết bị nào. `ket-sat` rà lại quyền chia sẻ còn lại.

Hành động: đây là việc gấp, vì máy nhân viên khi đó sửa được mã máy chủ. Báo anh Cường ngay kèm tên thư mục và danh sách thiết bị, xin đồng ý rồi `giao-lien` bỏ chia sẻ thư mục đó. Sau đó chỉ còn chia sẻ từng thư mục `Nhan-vien\<Tên>` và `Chung\<Phòng-ban>`. Nhờ `kiem-duyet` xem `git status` và `git diff` trong `C:\Kho\_DAU-NAO` để biết mã có bị sửa trong lúc chia sẻ nhầm không.

## Ổ sắp đầy

Kiểm tra: `kho.free` trong `/api/state`, so với ngưỡng 10% dung lượng ổ. Xem theo tên và kích thước (không mở file) thư mục nào lớn nhất, kể cả `.stversions` và `Cho-xoa`.

Hành động: báo anh Cường con số đo được và thư mục nào chiếm chỗ. Không tự xoá gì để lấy chỗ. Khi có ổ mới, cả chuỗi sau đều phải hỏi trước và làm lần lượt: chép kho sang, đặt biến môi trường `DAUNAO_KHO` trỏ tới đường dẫn mới, sửa đường dẫn thư mục trong Syncthing, khởi động lại máy chủ. Giữ nguyên kho cũ cho tới khi anh Cường xác nhận kho mới chạy đúng.

## Sự cố khác
Mất file hoặc ghi đè nhầm, file tên nghi chứa cookie hay mật khẩu, thông báo Telegram: xem mục tương ứng trong `docs/SO-TAY-SU-CO.md`. Nhân viên nghỉ việc hoặc đổi máy: dùng skill `go-may-nhan-vien`.

## Báo lại
Bằng tiếng Việt: sự cố gì, đã kiểm tra gì và thấy gì, đã làm gì, việc nào đang chờ anh Cường quyết.
