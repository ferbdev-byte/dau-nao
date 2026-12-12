# Tôi muốn giao việc cho nhân viên
nhom: Dành cho người duyệt và giao việc
vai: quan-ly

Bạn gõ việc như nhắn tin. Công ty đề xuất người làm, kèm lý do. Bạn chọn người rồi bấm Giao.

1. Bấm nút **Thêm** ở góc phải, chọn **Việc**, rồi bấm thẻ **Giao việc**.
2. Nhìn khối **Ai nhận được việc**: ai đang mở máy, ai đang tắt, ai chưa có Bàn Việc.
![Khối Ai nhận được việc: mỗi người một dòng, có vai trò, mảng phụ trách và trạng thái máy](anh/giao-viec-ai.webp)
3. Gõ việc vào ô **Việc cần giao**: việc gì, khách nào, số điện thoại, hạn.
![Khối Giao việc mới: bốn bước của một lần giao, ô Việc cần giao đã gõ một việc, bên dưới là nút Xem đề xuất](anh/giao-viec-go.webp)
4. Muốn kèm file thì chọn file trong Drive của bạn, ở ô ngay dưới.
5. Bấm **Xem đề xuất**. Thẻ **Xác nhận trước khi giao** hiện ra, ô nào sai thì sửa.
6. Chọn người làm ở phần Giao cho, rồi bấm **Giao**.
![Phần Giao cho của thẻ Xác nhận trước khi giao: mỗi người một dòng lý do, ba cách giao, nút Giao](anh/giao-viec-xac-nhan.webp)

Người nhận thấy việc ở màn Việc của tôi trên Bàn Việc của họ, rồi bấm Nhận. Chữ nào Bàn Việc chưa hiểu thì nằm ở ô Ghi chú, không mất.

Kỹ thuật: máy chủ công ty đọc chữ bằng luật từ khoá, không tự thêm chữ nào. Nó tìm khách theo số điện thoại trước, rồi theo tên không dấu. Mỗi lần giao mang một mã riêng, nên bấm hai lần cũng chỉ giao một việc.

## Giao thẳng cho một người

Bạn đã biết ai làm thì không cần chờ đề xuất.

1. Gõ việc vào ô **Việc cần giao**.
2. Bấm tên người đó ở khối **Ai nhận được việc**.
3. Bấm nút Giao cho kèm tên người đó, nằm ngay dưới ô gõ việc.

Bấm nhầm người thì bấm **Bỏ chọn**. Việc trùng một việc đang mở, hay chưa rõ khách, thì thẻ Xác nhận vẫn hiện để bạn xem lại.

Ở thẻ Xác nhận bạn vẫn đổi người được: chọn dòng khác, hay chọn ở ô **Hay người khác**.

## Người chưa có Bàn Việc

Họ nằm cuối khối **Ai nhận được việc**, viền nét đứt, ghi Chưa có Bàn Việc. Họ chưa nhận được việc trên máy.

- Bạn chọn họ thì Bàn Việc báo rõ trước khi giao.
- Bấm **Vẫn giao** thì việc chờ tới khi họ có Bàn Việc.
- Bấm **Chọn người khác** để giao cho người đang có Bàn Việc.

## Vì sao công ty đề xuất người này

- Mỗi người có một dòng lý do: đang giữ khách này, vừa làm loại việc này, đang có mấy việc.
- Hai người ngang nhau, hay khách mới: Bàn Việc hỏi bạn chọn, không tự chọn.
- Chưa rõ loại việc thì có vài nút loại việc để bạn bấm.
- Người vắng mấy ngày, hay chưa có Bàn Việc, nằm riêng bên dưới.
- Người đang làm việc của người quản lý khác thì có dòng báo, kèm hạn gấp nhất.
- Bạn chọn ai cho khách nào, công ty ghi nhớ cho lần sau.

Kỹ thuật: bảng năng lực ghi loại việc nào thì ai làm được. Bảng nằm trong sơ đồ người trên máy chủ công ty, người điều hành sửa ở phòng Giao Việc. Thứ tự xếp: đang giữ khách, đã làm cùng loại cho khách, làm gần nhất, ít việc hơn.

## Giao cho nhiều người

Cuối phần Giao cho có ba cách giao. Bạn chọn một.

| Bạn chọn | Kết quả |
|---|---|
| **Một người làm** | Bạn chọn một người. Người đó làm rồi nộp. |
| **Cùng làm** | Bạn chọn người chính, rồi đánh dấu ô bên phải cho người phụ. Người chính chịu trách nhiệm và bấm Đã làm xong. |
| **Ai nhận trước làm** | Bạn đánh dấu từ hai người. Ai bấm Nhận trước thì làm. Người kia thấy việc đã có người nhận. |

Kỹ thuật: máy chủ công ty xét theo thứ tự lệnh tới. Hai người bấm cùng lúc thì chỉ một người được việc.

## Xem việc đã giao, duyệt hay trả lại

1. Mở [màn Giao việc](#/man/giao), kéo xuống khối **Việc bạn đã giao**.
2. Đọc ba bước dưới tên việc: đã gửi tới ai, người đó đã xem chưa, đã nhận chưa.
![Khối Việc bạn đã giao: mỗi việc ghi đã gửi tới ai, ai đã xem, ai đã nhận; việc đã nộp có nút Duyệt và Trả lại](anh/giao-viec-da-giao.webp)
3. Việc ghi **Chờ người giao xem** là người làm đã nộp.
4. Bấm **Duyệt** để đóng việc. Chưa đạt thì bấm **Trả lại** và ghi cần sửa gì.

Bước đã xem đổi khi người nhận mở màn Việc của tôi trên máy họ.

Kỹ thuật: Bàn Việc của người nhận báo đã xem một lần cho mỗi việc. Dấu này không ghi vào lịch sử việc.

File kết quả cũng vào hàng chờ duyệt. Bạn duyệt hay trả lại ở màn Duyệt tài liệu cũng được.

Việc còn mở có thêm ba nút.

| Nút | Dùng khi |
|---|---|
| **Sửa** | Bạn muốn đổi hạn hay ghi chú. Người làm được báo đọc lại. |
| **Thu hồi & giao lại** | Bạn muốn đổi người làm. Người đang giữ thôi giữ việc này. |
| **Huỷ** | Việc không cần nữa. File đã nộp vẫn giữ. |

Cần hỏi người làm thì bấm **Nhắn về việc này** trên thẻ việc. Người làm cũng hỏi lại bạn bằng chính đường đó.

## Khi có chuyện phát sinh

| Tình huống | Công ty xử lý thế nào | Bạn cần làm gì |
|---|---|---|
| Việc bị chuyển qua lại nhiều lần | Từ lần thứ hai, công ty báo bạn nên chốt một người | Chốt người làm |
| Người làm đã nhận rồi im, sắp hay quá hạn | Nhắc người làm, báo bạn | Chờ, hay bấm Thu hồi & giao lại |
| Người giữ việc nhiều giờ không mở Bàn Việc | Báo bạn, gợi ý người thay | Giao lại, hay chờ |
| Bạn huỷ việc | Thẻ việc đóng. File đã nộp vẫn giữ | Không phải làm gì |
| Giao trùng khách và loại việc đang mở | Báo đang có việc giống vậy | Bấm Gộp vào việc này, hay vẫn giao |
| Khách trùng tên khác số, hay cùng số khác tên | Không tự gộp, hỏi bạn | Chọn đúng khách |
| Người làm không còn trong danh sách người của công ty | Việc của họ quay về bạn | Giao lại cho người khác |
| Tự giao cho mình, hay người không có quyền giao | Chặn và báo rõ lý do | Giao cho người khác, hay nhờ người quản lý giao |

Kỹ thuật: mỗi việc luôn có đúng một người chịu trách nhiệm. Người giao luôn thấy việc đang ở đâu. Máy chủ công ty ghi nhật ký ai giao gì cho ai, lúc nào, đổi người mấy lần.
