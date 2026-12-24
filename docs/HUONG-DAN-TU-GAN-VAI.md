# Tự gán kỹ năng theo việc cho từng bàn

Viết cho người điều hành. Mọi việc dưới đây làm trên trang điều hành, ở thẻ phòng Kỹ Năng và thẻ phòng Giao Việc.

## Máy chủ tự làm gì

Thư viện kỹ năng có ba tầng: quy tắc công ty, kỹ năng cho mọi bàn, kỹ năng theo vai. Hai tầng đầu bàn nào cũng nhận. Tầng theo vai thì máy chủ tự chọn cho từng bàn, dựa vào sơ đồ người ở phòng Giao Việc.

1. Máy chủ xem bàn đó của người nào trong sơ đồ người.
2. Máy chủ xem người đó có tên ở những loại việc nào trong bảng năng lực.
3. Loại việc nào có mã trùng tên một vai trong thư viện thì bàn nhận vai đó. Ví dụ người làm loại việc `hop-dong` nhận các kỹ năng của vai `hop-dong`.

Người có quyền cao nhất nhận mọi vai đang có kỹ năng, để xem và dùng thử được hết.

Một người dùng hai máy (khoá `cung_nguoi`) thì bàn phụ nhận như bàn chính.

Loại việc chưa có kỹ năng nào trong thư viện thì máy chủ bỏ qua.

## Bàn mới, người mới

Bạn không phải bấm gì ở phòng Kỹ Năng. Máy chủ tính lại vai mỗi lần một bàn hỏi kỹ năng. Bàn Việc hỏi 15 phút một lần.

- Bàn mới ghép, đã có trong sơ đồ người: nhận kỹ năng theo việc ngay ở lần hỏi đầu.
- Bàn mới ghép, chưa có trong sơ đồ người: chỉ nhận quy tắc và kỹ năng cho mọi bàn. Mục Cần để ý có dòng "Bàn X chưa gán vào người nào trong sơ đồ người, nên chưa có kỹ năng theo việc".
- Bạn thêm bàn cho một người, hay đổi bảng năng lực: bàn nhận theo sơ đồ mới ở lần hỏi kế tiếp.

Thêm bàn cho một người: ở thẻ phòng Giao Việc bấm **Sửa người**, gõ tên người rồi `bàn=` kèm mọi bàn của người đó. Ví dụ `Nhân viên D: bàn=NhanvienD-VP, NhanvienD-Kho`. Ô bàn ghi đè danh sách cũ, nên gõ cả bàn đang có.

Đổi loại việc của một người: bấm **Sửa bảng năng lực** trên cùng thẻ đó.

## Xem bàn nào giữ vai nào

Mở phòng Kỹ Năng. Dưới thẻ có bảng "Bàn nào giữ vai nào", mỗi bàn một dòng.

| Cột | Nghĩa |
|---|---|
| Bàn | Tên bàn. |
| Người | Người ngồi bàn đó theo sơ đồ người. Để trống là bàn chưa thuộc ai. |
| Vai tự động | Vai máy chủ tự gán, kèm lý do: loại việc nào, hay quyền cao nhất. |
| Vai gán tay | Vai bạn gõ thêm bằng nút Gán vai cho bàn. |
| Kỹ năng | Số kỹ năng bàn được nhận, không tính quy tắc công ty. |
| Đã nhận | Bàn báo đang giữ mấy kỹ năng trong số đó, và báo lúc nào. |

Cột Đã nhận ghi "2/3, 5 phút trước" nghĩa là bàn hỏi lần gần nhất cách đây 5 phút, lúc đó bàn giữ 2 trong 3 kỹ năng. Bàn báo số đang giữ trước khi tải bản mới. Vì vậy sau khi vai đổi, số này đúng ở lần hỏi sau đó.

Bảng làm mới 5 phút một lần, và ngay sau khi bạn bấm một nút của phòng.

## Gán thêm hay bỏ bớt bằng tay

Phần bạn gõ tay luôn thắng phần tự động. Bấm **Gán vai cho bàn** trên thẻ phòng Kỹ Năng rồi gõ theo một trong các kiểu sau.

- Thêm một vai cho một bàn: `NhanvienD: ke-toan`. Bàn NhanvienD nhận vai ke-toan cùng các vai tự động.
- Bỏ một vai tự động khỏi một bàn: gõ dấu trừ trước vai, ví dụ `NhanvienD: -hop-dong`.
- Làm cả hai: `NhanvienD: ke-toan, -hop-dong`.
- Xoá phần gõ tay của một bàn: gõ `NhanvienD:` và để trống phía sau. Bàn về lại đúng các vai tự động.

Mỗi lần gõ là thay cả phần gõ tay của bàn đó. Muốn giữ vai đã gõ lần trước thì gõ lại vai ấy.

## Nhật ký

Khi vai tự động của một bàn đổi, nhật ký có một dòng. Ví dụ: "Vai tự động của bàn NhanvienD đổi: trước là giay-to, nay là giay-to, hop-dong". Vai không đổi thì không ghi.

## Bàn Việc bản cũ

Bàn Việc từ bản 86 đã nhận được kỹ năng theo vai, nên bàn chưa cập nhật vẫn nhận đủ. Từ bản 130, màn Kỹ năng ghi thêm dòng "Công ty tự chọn theo việc bạn làm" kèm tên các vai.

## Kỹ thuật

- Tắt tự gán: đặt `"ky_nang_tu_gan": "0"` trong `cau-hinh.json` rồi khởi động lại máy chủ. Khi tắt, bàn chỉ nhận vai gõ tay.
- Phần gõ tay nằm ở `C:\Kho\_DAU-NAO\Nhat-ky\quy-tac-ky-nang\vai-ban.json`, dạng `{"v": 1, "ban": {"NhanvienD": ["ke-toan", "-hop-dong"]}}`. Vai tự động không ghi vào tệp này. Máy chủ tính lại từ `so-do-nguoi.json` mỗi lần bàn hỏi.
- Tên vai trong thư viện là tên thư mục dưới `ky-nang/vai-tro/`. Muốn một loại việc có kỹ năng thì đặt mã loại việc trùng tên thư mục đó.
- Vai tự động của lần tính trước nằm ở khoá `moc.vai_tu` của `Nhat-ky\de-xuat.json`. Máy chủ so với nó để biết lúc nào ghi nhật ký, nên khởi động lại không ghi lặp.
- Máy chủ không đọc được `so-do-nguoi.json` ở một lượt thì lượt đó các bàn chỉ còn vai gõ tay. Lượt sau đọc được, bàn nhận lại.
