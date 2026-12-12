# Tôi muốn nhắn tin cho đồng nghiệp
nhom: Việc hằng ngày
moi: 2026-12-10

Bạn nhắn cho từng người ngay trong Bàn Việc. Tin đi qua công ty, nên dùng mạng nào cũng nhắn được.

1. Bấm nút **Thêm** ở góc phải, chọn **Việc**, rồi bấm thẻ **Tin nhắn**.
![Bảng Thêm: mục Tin nhắn đứng đầu, bên phải là số tin chưa đọc](anh/tn-them.webp)
2. Bấm tên người bạn muốn nhắn ở danh sách bên trái.
![Danh sách người: dưới mỗi tên ghi Đang mở, Đang tắt hay Chưa có Bàn Việc](anh/tn-ds.webp)
3. Gõ tin vào ô bên dưới rồi nhấn Enter, hay bấm **Gửi**.
4. Đọc dòng nhỏ dưới tin vừa gửi để biết tin đã tới đâu.
![Cuộc trò chuyện với một đồng nghiệp: tin cuối ghi Đã xem, bên dưới là ô gõ và nút Gửi](anh/tn-hoi.webp)

Muốn xuống dòng thì giữ Shift rồi nhấn Enter. Tin nhắn chỉ có chữ, mỗi tin dài nhất 1.000 ký tự.

Kỹ thuật: Bàn Việc gửi tin lên máy chủ công ty, máy chủ đánh số rồi chuyển cho người nhận. Hai Bàn Việc không nối thẳng với nhau. Ở công ty tin đi qua mạng nội bộ; ở ngoài thì đi qua thư mục hộp thư, chậm hơn một chút.

## Dòng nhỏ dưới tin nói gì

| Dòng chữ | Nghĩa là |
|---|---|
| Đang gửi… | Tin đang trên đường tới công ty. Mất mạng thì máy giữ tin, có mạng là tự gửi. |
| Đã gửi | Công ty đã nhận tin. Người kia mở Bàn Việc là thấy. |
| Đã xem | Người kia đã mở cuộc trò chuyện và thấy tin. |
| Chưa gửi được | Công ty không nhận tin này và ghi lý do. Bấm **Sửa rồi gửi lại** hay **Bỏ tin này**. |

Kỹ thuật: mỗi tin mang một mã riêng, nên máy gửi lại cũng không thành hai tin. Tin đang chờ gửi nằm trên máy bạn, tắt mở Bàn Việc vẫn còn. Tin bị từ chối thì chỉ giữ tới khi bạn tắt Bàn Việc.

## Chữ dưới tên mỗi người

| Chữ | Nghĩa là |
|---|---|
| Đang mở | Người đó đang mở Bàn Việc. Tin tới ngay. |
| Đang tắt | Bàn Việc của họ đang tắt. Tin tới khi họ mở lại. |
| Chưa có Bàn Việc | Máy của họ chưa cài Bàn Việc nên chưa nhận tin được. |

Người chưa có Bàn Việc thì bạn chưa nhắn được. Nhờ người điều hành cài Bàn Việc cho máy của họ.

![Mở tên một người chưa có Bàn Việc: không có ô gõ, chỉ có dòng nói vì sao](anh/tn-chua.webp)

## Khi có tin mới

- Bàn Việc hiện một dòng báo ở đáy trang, chỉ ghi tên người gửi.
- Nút **Thêm** có số tin chưa đọc.
- Bàn Việc không nằm trên cùng thì Windows hiện thông báo ở góc màn hình.
- Bạn mở cuộc trò chuyện là tin được tính đã đọc.

## Nhắn theo việc và thông báo chung

- Việc còn mở có đường **Nhắn về việc này** ngay trên thẻ việc. Thẻ nằm ở màn Việc của tôi và màn Giao việc.
- Người quản lý cũng bấm được **Nhắn về việc này** khi mở một việc ở màn Quản lý.
- Tin theo việc nằm ở phần Theo việc của danh sách, cùng tên việc đó.
- Thông báo chung thì cả công ty đọc được. Chỉ người quyền cao nhất gửi được.

## Ai đọc được tin của tôi

| Loại tin | Ai đọc được |
|---|---|
| Nhắn riêng một người | Chỉ bạn và người đó |
| Nhắn theo việc | Người giao, người làm và người quyền cao nhất |
| Thông báo chung | Cả công ty. Chỉ người gửi biết ai đã xem |

Trợ lý không đọc tin nhắn của bạn. Công ty giữ tin 180 ngày rồi xoá.

Kỹ thuật: tin lưu trên máy chủ công ty và đi theo bản sao lưu đã mã hoá. Máy chủ chỉ trả cho mỗi bàn những cuộc trò chuyện người ngồi bàn đó có mặt. Trợ lý trên máy bạn và trợ lý của máy chủ đều bị chặn đọc tệp tin nhắn. Số ngày giữ tin do người điều hành đặt trong cấu hình.
