# Giao việc

Người quản lý gõ việc như nhắn tin. Công ty đọc, đề xuất người làm kèm lý do. Người nhận bấm Nhận, làm, rồi nộp.

**Kỹ thuật:** Host đọc chữ bằng luật từ khoá, không bịa thêm chữ nào. Host quyết ai nhận trước và ai được thấy việc.

## Tôi muốn giao một việc

1. Bấm nút **Thêm** ở góc phải, chọn **Giao việc**.
2. Gõ việc như nhắn tin: việc gì, khách nào, số điện thoại, hạn.
3. Muốn kèm file thì chọn file trong Drive của bạn.
4. Bấm **Xem đề xuất**. Thẻ xác nhận hiện ra; ô nào sai thì sửa.
5. Chọn người làm trong danh sách, rồi bấm **Giao**.

Chỉ người quản lý mới thấy mục Giao việc. Chữ không đọc được vào ô Ghi chú, không mất chữ nào.

**Kỹ thuật:** Host tìm khách theo số điện thoại trước, rồi theo tên không dấu. Mỗi lần giao mang một mã riêng, nên bấm hai lần cũng chỉ giao một việc.

## Tôi muốn hiểu đề xuất người làm

- Mỗi người có một dòng lý do: đang giữ khách này, làm loại việc này gần nhất, đang có mấy việc.
- Hai người ngang nhau, khách mới hay chưa rõ loại việc: Bàn Việc hỏi bạn chọn, không tự chọn.
- Chưa rõ loại việc thì có hai, ba nút loại việc để bạn bấm.
- Người vắng mấy ngày hay chưa có Bàn Việc thì nằm riêng bên dưới.
- Người đó đang có việc của người quản lý khác thì có dòng báo, kèm hạn gấp nhất.
- Bạn chọn ai cho khách nào, công ty ghi nhớ cho lần sau.

**Kỹ thuật:** bảng năng lực (loại việc nào, ai làm được) nằm trong sơ đồ người trên Host; người điều hành sửa ở phòng Giao Việc. Thứ tự xếp: giữ khách, đã làm cùng loại cho khách, làm gần nhất, ít việc hơn.

## Tôi muốn giao cho nhiều người

- **Một người làm**: chọn một người.
- **Cùng làm**: chọn người chính, đánh dấu ô bên phải cho người phụ. Người chính chịu trách nhiệm và bấm Xong.
- **Ai nhận trước làm**: đánh dấu từ hai người. Ai bấm Nhận trước thì làm; người kia thấy người đó đã nhận.

**Kỹ thuật:** Host xét theo thứ tự lệnh tới. Hai người bấm cùng lúc thì chỉ một người được việc.

## Tôi muốn nhận và làm việc được giao

1. Bấm **Việc của tôi**. Việc mới nằm ở khối **Việc được giao cho bạn**.
2. Bấm **Xem trước file** để đọc phần đầu file. Bấm **Mở file trên Drive** để mở cả file.
3. Làm được thì bấm **Nhận**. Không phải việc của bạn thì bấm **Không phải việc của tôi**, ghi lý do.
4. Làm xong, bỏ file kết quả vào Drive của bạn.
5. Bấm **Xong**, chọn file đó hay ghi chú, rồi bấm **Nộp**.

Mở file mà Drive báo không có quyền thì nhờ người giao chia sẻ thư mục.

**Kỹ thuật:** bản xem trước lấy từ bản Host đã kéo về từ Drive. File không đi qua mạng nội bộ, quyền Drive không đổi.

## Tôi muốn chuyển việc cho người khác

1. Bấm **Chuyển** trên thẻ việc.
2. Chọn người làm được loại việc này, ghi lý do, bấm **Chuyển**.
3. Việc vẫn ở chỗ bạn tới khi người kia bấm **Nhận**.

Người kia bấm **Không nhận** thì việc ở lại chỗ bạn.

## Tôi là người giao: xem, duyệt, trả lại

- Khối **Việc bạn đã giao** ở màn Giao việc ghi từng việc đang ở đâu, ai giữ, nhận lúc nào.
- Người làm nộp xong thì việc ở **Chờ người giao xem**. Bấm **Duyệt** để đóng, hay **Trả lại** kèm lý do.
- File kết quả cũng vào hàng chờ duyệt. Duyệt hay trả lại ở màn Duyệt tài liệu cũng tính.
- Thẻ việc còn mở có nút **Sửa**, **Huỷ**, **Thu hồi & giao lại**.

## Khi có chuyện phát sinh

| Tình huống | Công ty xử lý thế nào | Bạn cần làm gì |
|---|---|---|
| Người làm muốn chuyển việc | Việc ở người cũ tới khi người mới bấm Nhận; người giao thấy lý do | Người mới bấm Nhận hay Không nhận |
| Người được chuyển không nhận hay im lặng | Việc ở lại người cũ; im quá 4 giờ làm thì báo | Người cũ làm tiếp hay chuyển người khác |
| Chuyển qua lại nhiều lần | Từ lần thứ hai, báo người giao nên chốt một người | Người giao chốt người làm |
| Chuyển khi đang làm dở | Ghi chú và file đã nộp đi theo việc | Người mới đọc thẻ việc |
| Nhận rồi im, sắp hay quá hạn | Nhắc người làm, báo người giao | Người giao có thể bấm Thu hồi & giao lại |
| Người giữ việc nhiều giờ không mở Bàn Việc | Báo người giao, gợi ý người thay | Người giao quyết giao lại hay chờ |
| Người giao sửa việc sau khi đã nhận | Người làm thấy dòng báo việc vừa sửa | Người làm đọc lại, bấm Đã xem |
| Người giao huỷ việc | Thẻ đóng; file đã nộp vẫn giữ | Không phải làm gì |
| Giao trùng khách và loại việc đang mở | Báo đang có việc giống vậy | Người giao bấm Gộp vào việc này hay vẫn giao |
| Trả lại sau khi việc đã chuyển | Việc về người đang giữ cuối cùng | Người đó sửa rồi nộp lại |
| Cùng làm: người chính và người phụ | Chỉ người chính bấm Xong được | Người phụ bấm Nộp phần của tôi |
| Nộp mà file chưa về công ty | Ghi đang chờ file, chưa báo người giao; quá một ngày thì trả lại người làm | Bỏ file vào Drive, rồi bấm Xong lại nếu cần |
| Nộp lại bản khác | Bản mới thay bản cũ; bản cũ giữ trong lịch sử | Không phải làm gì |
| Mất mạng lúc bấm | Bàn Việc giữ lệnh, tự gửi khi nối lại, không làm hai lần | Chờ dòng đang chờ gửi mất đi |
| Khách trùng tên khác số, hay cùng số khác tên | Không tự gộp, hỏi người giao | Người giao chọn đúng khách |
| Người làm bị bỏ khỏi sơ đồ người | Việc của họ quay về người giao | Người giao giao lại |
| Một người dùng hai máy | Hai máy thấy y hệt nhau | Bấm ở máy nào cũng được |
| Tự giao cho mình, hay người không có quyền giao | Chặn, báo rõ lý do | Nhờ người quản lý giao |

**Kỹ thuật:** mỗi việc luôn có đúng một người chịu trách nhiệm. Người giao luôn thấy việc đang ở đâu. Host ghi nhật ký ai giao gì cho ai, lúc nào, đổi người mấy lần.

## Từ dùng trong mục này

| Từ | Nghĩa |
|---|---|
| Sơ đồ người | Danh sách người trong công ty: Bàn Việc nào, ai là cấp trên, ai được giao việc. |
| Bảng năng lực | Bảng ghi mỗi loại việc thì ai làm được. |
| Người làm chính | Người chịu trách nhiệm việc và bấm Xong. |
| Người làm phụ | Người làm cùng, nộp phần của mình cho người chính. |
| Đề xuất | Danh sách người công ty gợi ý, kèm lý do; bạn vẫn là người chọn. |
