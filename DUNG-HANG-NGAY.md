# Dùng hằng ngày: gửi giấy tờ, lấy giấy tờ, và nhận việc từ người điều hành

Một trang cho nhân viên. Cài đặt lần đầu xem HUONG-DAN.txt hoặc file PDF.

## Đăng nhập

Bàn Việc hỏi mật khẩu mỗi lần mở. Lần đầu, người điều hành đưa bạn một mật khẩu tạm; gõ vào thì Bàn Việc bắt bạn viết tên của mình và đặt một mật khẩu mới, từ đó chỉ mật khẩu mới dùng được. Màn hình khoá ghi tên bàn và tên máy: báo đúng hai thứ đó khi xin mật khẩu. Quên mật khẩu thì nhờ người điều hành cấp lại mật khẩu tạm. Gõ sai năm lần thì phải chờ một lúc mới gõ tiếp được. Rời máy thì bấm Đăng xuất ở thẻ Máy này. Trợ lý vẫn nhận và làm việc được giao khi bạn chưa đăng nhập.

## Gửi giấy tờ lên máy chủ

Bấm đúp BanViec.exe để mở cửa sổ Bàn Việc. Kéo file thả vào ô có cục nam châm, hoặc cứ lưu file vào thư mục làm việc. Tên file để sao cũng được.

Máy chủ đọc nội dung, đặt tên rõ ràng và chép một bản vào đúng mục trong kho (Hợp đồng, Báo giá, Hoá đơn, Phiếu cân...). File của bạn giữ nguyên tên và nội dung.

## Lấy giấy tờ từ máy chủ

Gõ vào ô "Cần lấy giấy gì?", ví dụ `hop dong nguyen van a`, rồi Enter. Gõ không dấu cũng được.

- Chỉ một tài liệu khớp: file tự về sau 10 đến 30 giây.
- Nhiều tài liệu khớp: bấm Lấy ở tài liệu bạn cần.
- Tài liệu của người khác hoặc giấy tờ lương: chờ duyệt, duyệt xong file tự về.

File lấy về nằm trong thư mục `Tai-lieu-nhan`, và hiện ở mục "Giấy tờ đã lấy về" để bấm mở.

## Sổ thu chi (tài khoản kế toán)

Người điều hành cấp cho bạn tài khoản loại Kế toán thì Bàn Việc của bạn mở ra màn hình Sổ thu chi, không phải bàn làm việc văn phòng. Sổ là cuốn sổ ghi tiền của công ty: nó không chuyển tiền, không làm thuế, không xuất hoá đơn.

- Lần đầu: mở mục Số dư đầu kỳ ở cột bên trái, khai tiền mặt và tiền ngân hàng đang có.
- Mỗi lần tiền vào hoặc ra: chọn Khoản thu hay Khoản chi, gõ số tiền, nội dung, người liên quan, số chứng từ, rồi bấm Ghi vào sổ.
- Tiền chưa trả thì bỏ dấu tick "Tiền đã trả xong": khoản đó thành công nợ. Khi trả rồi, mở mục Công nợ bấm Đã trả hôm nay.
- Ghi nhầm thì bấm "Báo sai dòng này" và viết lý do. Dòng bị gạch, không tính vào quỹ nữa, nhưng không mất; rồi ghi lại dòng đúng.
- Xuất Excel đưa ra file của tháng đang xem, nằm trong thư mục `_so-quy` của thư mục làm việc.

## Việc được giao

Người điều hành giao việc trên trang điều hành. Việc đó tự tới máy bạn qua thư mục làm việc đang đồng bộ.

- **Có Bàn Việc đang chạy** (Bàn Việc chạy ngầm, kể cả khi đã đóng cửa sổ): trợ lý tự nhận việc, làm, rồi lưu kết quả. Bạn không phải làm gì; mục "Việc được giao" cho thấy việc nào đang chờ, đang làm, xong rồi.
- **Không chạy Bàn Việc**: mở Claude trong thư mục làm việc và nói "kiểm tra hộp thư". Claude đọc việc mới và làm.

## Kết quả nằm ở đâu

Kết quả là file mới trong thư mục làm việc của bạn, tên theo việc được giao.

| Việc cần | Bạn nhận được |
|---|---|
| Văn bản (thư, báo giá, hợp đồng) | File Word .docx, kèm bản chữ .md cạnh đó |
| Bảng tính | File Excel .xlsx, kèm bản .csv cạnh đó |
| Sửa một file có sẵn | Bản mới nằm cạnh file gốc, tên có thêm "ban 2". File gốc giữ nguyên |

Kết quả tự đồng bộ về trung tâm; người điều hành thấy ngay trên trang. Bạn không phải gửi hay báo xong.

## Trước khi gửi ra ngoài

Claude làm nhanh nhưng có thể sai. Trước khi gửi cho khách hay đối tác:

1. Mở file và đọc lại hết một lượt.
2. Soát số liệu: giá, khối lượng, ngày, tên công ty, số điện thoại.
3. Thêm logo và kiểu chữ riêng nếu cần: bản Bàn Việc dựng theo kiểu trình bày chung.

## Đừng làm

- Đừng xoá, đổi tên hay sửa thư mục _hop-thu và _ky-nang. Đó là đường giao việc và kỹ năng của Claude.
- Đừng để mật khẩu, mã đăng nhập, ảnh chụp giấy tờ tuỳ thân trong thư mục làm việc. Mọi thứ trong đó đều về trung tâm.
- Đừng chép BanViec.exe vào thư mục làm việc.
- Đừng nhờ Claude trong Bàn Việc làm việc ngoài thư mục làm việc: nó không được phép, và sẽ báo không làm được.

## Khi có trục trặc

| Thấy gì | Làm gì |
|---|---|
| Không thấy cửa sổ Bàn Việc | Bấm đúp BanViec.exe: cửa sổ mở lại, Bàn Việc vẫn đang trực ngầm |
| Bàn Việc báo "Không tìm thấy Claude Code" | Mở Claude Code, đăng nhập lại, rồi bấm đúp BanViec.exe |
| Cửa sổ Bàn Việc ghi "Chưa thấy máy chủ" | Kiểm tra máy có mạng và Syncthing đang chạy; vẫn vậy thì nhắn người điều hành |
| Việc giao lâu không thấy kết quả | Xem cửa sổ Bàn Việc có báo lỗi không; chụp màn hình gửi người điều hành |
| Kết quả sai hẳn ý | Nhắn người điều hành giao lại, nói rõ chỗ sai. Đừng sửa file trong _hop-thu |
