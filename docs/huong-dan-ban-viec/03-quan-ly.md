# Tôi muốn quản lý công việc của mọi người
nhom: Dành cho người duyệt và giao việc
vai: quan-ly
moi: 2026-12-10

Màn Quản lý cho bạn thấy cả công ty trên một trang: ai đang làm gì, việc nào trễ, việc nào chờ bạn.

1. Ở trang chính, tìm thẻ Quản lý ở cột bên phải.
2. Thẻ ghi số mục cần bạn quyết, số việc đang chạy và số việc trễ.
3. Bấm **Mở màn Quản lý**.
![Thẻ Quản lý trên trang chính: số mục cần quyết, số việc đang chạy, nút Mở màn Quản lý](anh/ql-the.webp)
4. Muốn quay lại, bấm **Về trang chính** hay phím Esc.

Thẻ nháy sáng khi có mục cần bạn quyết hay có việc trễ hạn.

## Ai thấy màn này

- Người quyền cao nhất của công ty thấy màn và làm được mọi thao tác trên màn.
- Người duyệt cũng thấy màn nhưng không đổi được việc. Ngăn việc của họ ghi chỉ người quyền cao nhất đổi được.
- Tóm tắt cuối ngày chỉ người quyền cao nhất thấy.
- Nhân viên khác không thấy thẻ Quản lý, cũng không mở được màn này.

Kỹ thuật: quyền lấy từ sơ đồ người trên máy chủ công ty. Người quyền cao nhất và người duyệt do người điều hành đặt ở phòng Giao Việc. Bàn Việc chỉ hỏi bảng số liệu khi máy chủ báo bàn có quyền.

## Đọc bốn ô số

Bốn ô trên cùng cho biết ngay tình hình hôm nay. Ô nào số 0 thì mờ đi.

| Ô | Nghĩa là | Bấm vào thì |
|---|---|---|
| Cần bạn quyết | Số thẻ đang chờ bạn trả lời | Tới phần Cần bạn quyết |
| Đang chạy | Việc đã giao mà chưa xong | Tới bảng việc, bỏ hết bộ lọc |
| Sắp hạn | Hạn là hôm nay hay ngày làm việc kế tiếp | Tới bảng việc |
| Trễ hạn | Quá hạn mà chưa nộp | Bảng việc chỉ còn việc trễ |

![Bốn ô số: Cần bạn quyết, Đang chạy, Sắp hạn, Trễ hạn](anh/ql-so.webp)

Số tự cập nhật khi có việc mới, việc xong hay việc vừa trễ. Không cần tải lại trang.

## Đọc bản đồ người

Bản đồ đặt công ty ở giữa, mỗi người một vòng tròn quanh đó.

![Bản đồ người: CÔNG TY ở giữa, mỗi người một vòng, dưới vòng là tên và số việc](anh/ql-ban-do.webp)

- Vòng to là người đó đang giữ nhiều việc. Vòng nhỏ là ít việc hay không có việc.
- Viền đỏ là người đó có việc trễ hạn.
- Vòng sáng lên là máy của người đó đang mở Bàn Việc.
- Vòng xám nét đứt, ghi "chưa có bàn", là người chưa cài Bàn Việc.
- Dưới mỗi vòng là tên và số việc người đó đang giữ.
- Hạt sáng chạy từ một vòng về giữa là người đó vừa làm gì đó.
- Bấm một vòng tròn để mở ngăn của người đó ở bên phải.

## Xử lý thẻ Cần bạn quyết

Mỗi thẻ là một chuyện đang chờ bạn, kèm một nút chính để làm ngay.

![Phần Cần bạn quyết: thẻ máy cần giúp, thẻ việc bị trả về, thẻ file chờ duyệt quá lâu](anh/ql-can.webp)

| Thẻ | Chuyện gì | Bạn làm gì |
|---|---|---|
| Máy cần giúp | Máy của một người kẹt ở màn Chuẩn bị máy | Bấm nút "Giúp máy của…", xem kẹt ở bước nào, rồi gọi người đó |
| Bị trả về | Người làm bấm "Trả lại (không phải việc của tôi)" | Đọc lý do, bấm **Giao lại** cho người khác |
| File chờ duyệt | Một file đang chờ người duyệt | Bấm **Duyệt file này**, rồi bấm **Duyệt** hay **Trả lại** ở màn Duyệt tài liệu |
| File chờ duyệt quá lâu | File đã chờ quá số giờ công ty đặt | Duyệt ngay như thẻ trên |
| Chuyển nhiều lần | Việc bị chuyển qua lại từ hai lần | Bấm **Chốt người làm**, chọn một người |
| Chưa ai nhận | Việc đã giao mà chưa ai bấm Nhận | Bấm **Nhắc người nhận** |

Có hơn năm thẻ thì bấm **Xem thêm** để thấy hết. Bấm **Thu gọn** để gọn lại. Không có gì thì màn ghi "Không có gì cần bạn quyết."

Bạn không có quyền duyệt thì thẻ file ghi người duyệt mở ở màn Duyệt.

## Xem việc của một người

1. Kéo xuống phần Từng người. Người có việc trễ hay máy cần giúp đứng đầu.
2. Đọc thanh ô màu: mỗi ô là một việc, ô đỏ là trễ, ô vàng là sắp hạn.
![Thẻ người: chấm xanh là máy đang mở, thanh việc, chip Drive đang kẹt; bên dưới là hàng người chưa cài Bàn Việc](anh/ql-nguoi.webp)
3. Đọc chip Drive. Xanh là sẵn sàng. Vàng là kẹt, rê chuột lên để xem bước kẹt. Chip ghi "Drive chưa được chia sẻ" là công ty chưa cấp thư mục cho Gmail của người đó: mở bảng nhân sự, điền Gmail vào dòng của bàn.
4. Bấm thẻ người. Ngăn bên phải mở ra.
![Ngăn người: Bàn Việc đang mở hay tắt, lần cuối thấy, phiên bản, Google Drive, các nút và việc xếp theo nhóm](anh/ql-ngan-nguoi.webp)
5. Đọc các dòng đầu ngăn theo bảng dưới đây.
6. Bấm **Đóng** hay phím Esc để đóng ngăn. Bấm ra ngoài ngăn cũng đóng.

Chấm nhỏ trên chữ cái đầu: xanh là máy đang mở, xám là máy đang tắt.

| Dòng | Cho biết |
|---|---|
| Bàn Việc | Máy của họ đang mở hay đang tắt Bàn Việc |
| Thấy lần cuối | Lần gần nhất máy của họ báo về công ty |
| Phiên bản | Bản Bàn Việc máy đó đang chạy |
| Google Drive | Sẵn sàng, hay đang kẹt ở chỗ nào |
| Làm được | Những loại việc người này nhận |
| Khách phụ trách | Những khách người này đang giữ |

Dưới các dòng đó là ba số: đang giữ, chờ nhận, trễ hạn. Việc xếp thành nhóm Trễ hạn, Chờ nhận, Đang làm, Vừa xong. Google Drive đang kẹt thì cuối ngăn có sáu bước, bước kẹt tô vàng.

| Nút | Bấm thì |
|---|---|
| **Nhắn tin** | Mở màn Tin nhắn, đúng cuộc trò chuyện với người này |
| **Giao việc cho người này** | Mở màn Giao việc, người này được chọn sẵn. Chỉ người quyền cao nhất thấy nút này |
| **Xem việc của người này** | Ngăn đóng lại, bảng việc chỉ còn việc của họ |

Người chưa cài Bàn Việc nằm ở một hàng riêng, cuối phần Từng người. Bấm tên họ, ngăn bên phải ghi họ chưa nhận tin nhắn và chưa nhận việc trên máy được.

![Ngăn của người chưa cài Bàn Việc: lý do và bước tiếp](anh/ql-ngan-chua.webp)

Nhờ người điều hành cài Bàn Việc cho máy của họ. Cài xong, họ có thẻ như mọi người.

## Đọc bảng việc

Bảng Việc chia việc đang chạy thành bốn cột. Mỗi thẻ ghi tên việc, khách, người giữ và hạn.

![Bảng việc bốn cột: Trễ hạn, Chờ nhận, Đang làm, Chờ duyệt](anh/ql-bang.webp)

| Cột | Việc nằm ở đây khi |
|---|---|
| Trễ hạn | Quá hạn mà chưa xong, dù đang ở bước nào |
| Chờ nhận | Đã giao nhưng chưa ai bấm Nhận |
| Đang làm | Người làm đã nhận và đang làm |
| Chờ duyệt | Người làm đã nộp, chờ người giao xem |

- Hạn ghi ngày và tháng. Hạn đỏ là đã trễ, hạn vàng là sắp tới.
- Dấu Gấp đỏ trước tên là việc đã được đặt gấp.
- Bấm một thẻ việc để mở ngăn bên phải và đổi việc đó.

## Đổi một việc

1. Bấm thẻ việc trong bảng. Ngăn bên phải mở ra.
2. Đọc chi tiết: ai giữ, ai giao, khách, hạn, lời nhắc gần nhất.
![Ngăn việc: chi tiết việc và các nút Nhắc người làm, Đổi hạn, Giao lại, Bỏ gấp, Huỷ việc](anh/ql-ngan-viec.webp)
3. Bấm một nút trong bảng dưới đây.
4. Bấm **Đóng** hay phím Esc khi xong.

| Nút | Bạn làm gì | Người làm thấy gì |
|---|---|---|
| **Nhắc người làm** | Gõ lời nhắc nếu muốn, bấm **Gửi lời nhắc** | Lời nhắc hiện ngay trên thẻ việc của họ, kèm một dòng báo |
| **Đổi hạn** | Chọn hạn mới, bấm **Lưu hạn**. Để trống là bỏ hạn | Hạn mới trên thẻ việc, kèm lời báo đọc lại |
| **Giao lại** | Chọn người ở ô Giao cho, bấm **Giao lại** | Người cũ thôi giữ việc. Người mới thấy việc ở Chờ nhận |
| **Đặt gấp** | Bấm một lần. Bấm **Bỏ gấp** để bỏ | Việc có dấu Gấp và lên đầu danh sách của họ |
| **Huỷ việc** | Ghi lý do, bấm **Huỷ việc** | Việc đóng lại, họ không phải làm nữa. File đã nộp vẫn giữ |

- Mỗi việc nhắc tay được một lần mỗi giờ. Nhắc sớm hơn thì Bàn Việc báo vừa nhắc lúc mấy giờ.
- Giao lại cũng là thu hồi: người đang giữ thôi giữ, việc về tay người bạn chọn.
- Việc bị trả về chỉ còn hai nút: **Giao lại** và **Huỷ việc**.
- Cần hỏi người làm thì bấm **Nhắn về việc này** ở cuối ngăn. Màn Tin nhắn mở đúng việc đó.

## Lọc và tìm việc

Thanh lọc nằm trên một hàng, ngay trên bảng việc.

1. Gõ tên việc, tên khách hay tên người vào ô tìm. Gõ không dấu cũng được.
2. Chọn một người ở ô **Mọi người** để chỉ xem việc của họ.
3. Bấm **Hôm nay**, **Tuần này**, **Trễ hạn** hay **Đã xong**. Nút đang bật có nền đậm.
![Thanh lọc một hàng: ô tìm, ô chọn người, bốn nút Hôm nay, Tuần này, Trễ hạn, Đã xong, ô chọn loại việc](anh/ql-loc.webp)
4. Chọn một loại việc ở ô **Mọi loại việc**.
5. Muốn bỏ lọc, chọn lại **Mọi người** hay **Mọi loại việc**. Nút đang bật thì bấm thêm lần nữa.

| Lọc | Giữ lại việc |
|---|---|
| Tên một người | Người đó giao, đang giữ hay làm cùng |
| **Hôm nay** | Giao hôm nay hay có hạn hôm nay |
| **Tuần này** | Giao hay có hạn từ thứ hai tới chủ nhật tuần này |
| **Trễ hạn** | Quá hạn mà chưa nộp |
| **Đã xong** | Thêm một cột cho việc đã xong |
| Một loại việc | Đúng loại đó, như Báo giá hay Hợp đồng |

Dòng ở góc phải thẻ Việc cho biết còn bao nhiêu việc khớp bộ lọc. Công ty chưa có việc nào thì thanh lọc ẩn đi.

## Công ty tự nhắc

Công ty tự nhắc trong giờ làm, thứ hai tới thứ bảy. Chủ nhật và ngoài giờ không nhắc.

| Chuyện | Ai thấy | Khi nào | Bao nhiêu lần |
|---|---|---|---|
| Việc sắp tới hạn | Bạn, ở ô Sắp hạn và vòng của người giữ | Hạn là hôm nay hay ngày làm việc kế tiếp | Một lần cho mỗi việc |
| Việc đã trễ hạn | Người giao thấy "Quá hạn mà chưa nộp" trên thẻ việc. Bạn thấy ở ô Trễ hạn | Từ ngày sau hạn | Nhiều nhất một lần mỗi ngày |
| Việc chưa ai nhận | Người giao thấy dòng nhắc trên thẻ việc. Bạn thấy thẻ Chưa ai nhận | Sau 30 phút giờ làm | Một lần cho mỗi việc |
| Người giữ việc không mở Bàn Việc | Người giao thấy dòng báo trên thẻ việc | Sau 4 giờ làm | Một lần mỗi đợt vắng |
| File chờ duyệt lâu | Người duyệt thấy thẻ File chờ duyệt quá lâu | Sau 4 giờ làm | Nhiều nhất một lần mỗi ngày |

Người làm không nhận lời nhắc tự động. Muốn họ thấy ngay trên việc của mình, bấm **Nhắc người làm**.

Kỹ thuật: máy chủ công ty tính theo giờ làm, mặc định 7:30 tới 17:30. Người điều hành đổi giờ làm (gio_lam_tu, gio_lam_den), số phút chờ nhận (giao_nhac_phut), số giờ vắng (giao_vang_gio) và số giờ chờ duyệt (nhac_duyet_gio) trong cấu hình. Mỗi lời nhắc tự động cũng hiện ở dòng sự kiện của trang điều hành.

## Tóm tắt cuối ngày

1. Lúc 17:00 mỗi ngày làm việc, công ty lập một bản tóm tắt.
2. Tìm thẻ Tóm tắt cuối ngày ở cạnh bảng việc. Trên màn hẹp, thẻ nằm dưới bảng việc.
3. Đọc bốn ô số: xong, giao mới, còn mở, trễ hạn. Ô trễ hạn tô đỏ khi có việc trễ.
![Thẻ Tóm tắt cuối ngày: ô chọn ngày và bốn ô số xong, giao mới, còn mở, trễ hạn](anh/ql-cuoi.webp)
4. Có người cần giúp thì thẻ có hàng Cần giúp. Bấm tên một người để mở ngăn của họ.
5. Muốn xem ngày khác, chọn ngày ở ô phía trên thẻ. Công ty giữ 14 ngày gần nhất.

- Ngày chưa có việc nào thì thẻ ghi một dòng, không bày bốn số 0.
- Thẻ có đoạn viết gọn thì bấm "Xem từng dòng" để đọc việc xong, việc trễ và file chờ duyệt.
- Tóm tắt chỉ hiện ở đây, không gửi thư.

Kỹ thuật: tóm tắt lập bằng luật từ sổ giao việc. Đoạn in nghiêng, nếu có, do trợ lý Claude viết gọn lại từ chính các dòng đó, không thêm số liệu. Giờ lập đổi ở khoá tom_tat_cuoi_ngay trong cấu hình.

## Khi có chuyện phát sinh

| Tình huống | Bàn Việc làm gì | Bạn cần làm gì |
|---|---|---|
| Ô Trễ hạn lớn hơn 0 | Tô đỏ ô số, viền đỏ vòng của người giữ | Bấm ô Trễ hạn, mở từng việc, nhắc hay đổi hạn |
| Một người giữ quá nhiều việc | Vòng của họ to hơn, thanh việc dài | Giao lại vài việc cho người ít việc hơn |
| Người làm trả việc về | Hiện thẻ Bị trả về kèm lý do | Bấm **Giao lại**, hay **Huỷ việc** nếu không cần |
| Việc bị chuyển qua lại | Hiện thẻ Chuyển nhiều lần | Bấm **Chốt người làm** |
| Máy một người kẹt Google Drive | Hiện thẻ Máy cần giúp, chip Drive vàng | Mở ngăn người, xem bước kẹt, gọi người đó |
| Người giữ việc mấy giờ không mở Bàn Việc | Người giao thấy dòng báo trên thẻ việc | Gọi người đó, hay giao lại |
| Bạn nhắc lại trong vòng một giờ | Báo vừa nhắc lúc mấy giờ | Chờ một lát rồi nhắc lại |
| Không có việc nào đang chạy | Vẽ bốn cột mờ, kèm nút **Giao việc** | Bấm **Giao việc** để giao việc mới |
| Bàn Việc chưa lấy được số liệu | Ghi đang lấy dữ liệu từ công ty; quá 2 phút thì ghi lý do | Kiểm tra máy có Internet rồi chờ; lâu quá thì báo người điều hành |
| Bạn ở ngoài công ty, dùng mạng khác | Gửi qua hộp thư, chậm vài giây tới vài chục giây | Chờ dòng báo đã gửi, không cần bấm lại |
