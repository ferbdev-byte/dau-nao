# Ô tìm tự học: câu tìm không ra và từ cùng nghĩa

Viết cho người điều hành. Mọi việc dưới đây làm trên trang điều hành, màn Tài liệu.

## Máy học gì

Mỗi lần có người tìm tài liệu, máy chủ ghi lại một dòng. Dòng đó có giờ tìm, tên bàn, câu đã gõ, số kết quả và tài liệu đã lấy. Máy dùng sổ này cho ba việc.

1. Báo câu tìm không ra. Bạn biết mọi người đang cần gì mà kho chưa có, hoặc có mà gọi tên khác.
2. Học từ cùng nghĩa. Một người gõ "hdmb" không ra, gõ lại "hợp đồng mua bán" rồi lấy được tài liệu. Việc đó lặp đủ 3 lần, từ 2 bàn hoặc trong 2 ngày khác nhau. Khi ấy máy ghép hai cách gọi thành một cặp. Từ đó gõ "hdmb" cũng ra hợp đồng mua bán.
3. Đưa tài liệu hay được lấy lên đầu. Một câu ra nhiều dòng, mọi người hay lấy cùng một tài liệu. Lần sau tài liệu đó đứng trước. Lâu không ai lấy thì nó về chỗ cũ.

Ba việc này chạy ngay trên máy chủ. Máy không gọi AI và không gửi gì ra ngoài.

Sổ ghi những lần tìm đi qua máy chủ: ô tìm ở màn Tài liệu, trợ lý của một bàn xin tài liệu, và câu hỏi kho tri thức.

## Xem câu tìm không ra

1. Mở màn Tài liệu, kéo xuống thẻ "Tìm không ra và từ cùng nghĩa". Bấm vào tên thẻ để mở.
2. Bảng đầu liệt kê câu tìm không ra nhiều nhất. Bấm **7 ngày qua** hay **30 ngày qua** để đổi khoảng xem.
3. Mỗi dòng có câu đã gõ, số lần và số bàn đã gõ. Máy ghi chữ không dấu.

Câu nào sau đó đã tìm ra thì tự rời khỏi bảng.

Gặp một câu trong bảng, bạn xử lý theo một trong hai cách.

- Kho chưa có tài liệu đó: nhắc người giữ tài liệu bỏ file vào Drive.
- Kho có nhưng tên gọi khác: bấm **Ghép với cách gọi khác** ở dòng đó. Câu đó nhảy xuống ô thêm cặp ở cuối thẻ. Gõ cách gọi có trong giấy tờ vào ô thứ hai rồi bấm **Thêm cặp**.

## Bảng từ cùng nghĩa

Bảng thứ hai liệt kê các cặp. Cột Tình trạng có ba kiểu.

- "Chờ bạn duyệt. Máy đã thấy 2 lần.": máy mới gặp, chưa đủ 3 lần nên chưa dùng. Thấy đúng thì bấm **Duyệt** để dùng ngay. Thấy sai thì bấm **Xoá**.
- "Đang dùng. Máy tự học.": cặp đã đủ số lần, máy đang dùng.
- "Đang dùng. Bạn tự thêm.": cặp bạn thêm tay.

Bấm **Xoá** ở một cặp thì máy thôi dùng và không tự học lại cặp đó. Muốn dùng lại thì thêm tay.

Tự thêm một cặp: gõ hai cách gọi vào hai ô ở cuối thẻ rồi bấm **Thêm cặp**. Máy không phân biệt dấu và chữ hoa. Mỗi cách gọi dài từ 2 đến 40 chữ cái.

## Những gì giữ nguyên

- Câu gõ đúng tên file hay đúng số hợp đồng vẫn ra ngay như trước. Từ cùng nghĩa chỉ được dùng khi tìm đủ từ không ra gì.
- Quyền xem không đổi. Tài liệu của mảng khác vẫn ẩn, kể cả khi khớp nhờ từ cùng nghĩa.
- Máy chỉ học chữ người tìm tự gõ. Máy không lấy chữ trong tên hay trong nội dung tài liệu để ghép cặp.
- Sổ ghi câu tìm chỉ nằm trên máy chủ. Sổ không về máy các bàn và không theo bản sao lưu lên Google Drive.

## Báo cáo sáng

Hôm nào có lần tìm không ra, báo cáo sáng có thêm một dòng ghi số lần trong 24 giờ qua.

## Kỹ thuật

- Sổ học là tệp SQLite `C:\Kho\_DAU-NAO\Nhat-ky\muc-luc.db-hoc`, giữ 20.000 dòng gần nhất. Mất tệp này thì máy học lại từ đầu, việc tìm vẫn chạy.
- Tắt cả phần học: đặt `"hoc_tim": "0"` trong `cau-hinh.json` rồi khởi động lại máy chủ. Khi tắt, ô tìm chạy như trước khi có phần học.
- Đổi ngưỡng số lần: đặt `"hoc_tim_lan": 5` trong `cau-hinh.json`. Mặc định là 3. Máy đọc lại số này mỗi lần, không cần khởi động lại.
- Một lần lấy càng cũ càng nhẹ: sau 30 ngày còn tính một nửa. Tài liệu cần chừng hai lần lấy gần đây cho cùng một câu mới được đưa lên đầu.
- Đo chất lượng tìm trước và sau khi học, trên bộ câu mẫu: `python cong-cu/do-tim.py`.
- Đo trên nhật ký thật (chỉ đọc hai tệp): `python cong-cu/do-tim.py --nhat-ky C:\Kho\_DAU-NAO\Nhat-ky\muc-luc.db-hoc --db C:\Kho\_DAU-NAO\Nhat-ky\muc-luc.db --ra C:\Kho\_DAU-NAO\Bao-cao\do-tim.jsonl`. Mỗi lần chạy nối một dòng vào tệp `--ra` để so theo thời gian.
- Ô Tìm tài liệu trên trang chính của Bàn Việc dò tên file của chính bàn đó ngay trên máy bàn. Từ Bàn Việc 123, Bàn Việc báo về máy chủ câu đã gõ và tên file đã mở (`docs/GIAO-THUC.md` mục 25). Máy chủ ghi các lần tìm ấy vào sổ học sau chừng một phút. Tin tới trong lúc máy chủ tắt thì không tính.
