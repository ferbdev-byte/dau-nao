# Dùng hằng ngày: gửi giấy tờ, lấy giấy tờ, và nhận việc từ người điều hành

Một trang cho nhân viên. Cài đặt lần đầu: bấm đúp tệp `Cai-Ban-Viec.exe` người điều hành gửi, làm theo lời gửi kèm (HUONG-DAN.txt).

## Đăng nhập

Bàn Việc hỏi mật khẩu khi mở; máy nhớ đăng nhập 30 ngày, tới khi bạn bấm Đăng xuất. Lần đầu, người điều hành đưa bạn một mật khẩu tạm; gõ vào thì Bàn Việc bắt bạn viết tên của mình và đặt một mật khẩu mới, từ đó chỉ mật khẩu mới dùng được. Cửa sổ hỏi mật khẩu của Bàn Việc ghi tên bàn và tên máy: báo đúng hai thứ đó khi xin mật khẩu. Quên mật khẩu thì nhờ người điều hành cấp lại mật khẩu tạm. Gõ sai năm lần thì phải chờ một lúc mới gõ tiếp được. Rời máy thì bấm tên bạn ở góc trên bên phải, chọn **Đăng xuất**. Trợ lý vẫn nhận và làm việc được giao khi bạn chưa đăng nhập.

## Màn hình của Bàn Việc

Vào xong là màn **Hôm nay**: bản đồ bàn làm việc của bạn, mỗi ô một việc (Hồ sơ, Drive của tôi, Gửi file lên máy chủ, Đã lấy về, Việc được giao, Đã duyệt). Bấm một ô để mở việc đó.

- Bấm tên bạn ở góc trên bên phải: hiện trình đơn các màn (Hôm nay, Hồ sơ, Việc được giao, Trợ lý, Máy này, Để file ở đâu, File đã xoá, Gặp chuyện thì làm gì, Sơ đồ văn phòng), mục **Công cụ khác** (Tìm trong kho công ty, Gửi file lên máy chủ), cùng hai nút **Đăng xuất** và **Thoát Bàn Việc**.
- Ô tìm ở đầu màn hình (phím Ctrl K) tìm trong tài liệu và hồ sơ của chính bạn.
- Cái chuông cạnh tên bạn: những gì cần bạn xem (việc chờ, file gửi không được...).

## Gửi giấy tờ lên máy chủ

Bấm đúp lối tắt "Bàn Việc" trên Desktop (máy cài từ trước không có lối tắt: bấm đúp BanViec.exe như cũ) để mở cửa sổ Bàn Việc. Trên màn Hôm nay, bấm ô **Gửi file lên máy chủ** của bản đồ bàn (hay bấm tên bạn, chọn **Gửi file lên máy chủ** ở mục Công cụ khác). Kéo file thả vào ô "Thả file hoặc thư mục vào đây", hoặc bấm vào ô đó để chọn file, hoặc cứ lưu file vào thư mục làm việc. Tên file để sao cũng được. Màn Hôm nay ghi đỏ "Máy chủ mất kết nối" thì chưa gửi được: xem mục Khi có trục trặc.

Thả cả một thư mục cũng được: Bàn Việc gửi mọi file bên trong, kể cả trong thư mục con, giữ nguyên cây thư mục. Một lần thả được tới 20.000 file; Bàn Việc gửi lần lượt, mỗi lúc bốn file. File nào không gửi được thì hiện ở mục "Không gửi được" kèm lý do ngay cạnh tên file: file rỗng (0 byte) không gửi; file lớn hơn 300 MB thì lưu thẳng vào thư mục làm việc.

Máy chủ đọc nội dung, đặt tên rõ ràng và chép một bản vào đúng mục trong kho (Hợp đồng, Báo giá, Hoá đơn, Phiếu cân...). File của bạn giữ nguyên tên và nội dung.

## Lấy giấy tờ từ máy chủ

Bấm tên bạn ở góc trên bên phải, chọn **Tìm trong kho công ty** (mục Công cụ khác). Gõ vào ô tìm, ví dụ `hop dong nguyen van a`, rồi bấm Tìm. Gõ không dấu cũng được.

- Chỉ một tài liệu khớp: file tự về sau 10 đến 30 giây.
- Nhiều tài liệu khớp: bấm Lấy ở tài liệu bạn cần.
- Tài liệu của người khác hoặc giấy tờ lương: chờ duyệt, duyệt xong file tự về.

File lấy về nằm trong thư mục `Tai-lieu-nhan`. Nó hiện ở danh sách "Tài liệu đã lấy" cuối màn Tìm trong kho công ty (bấm Mở để mở file), và ở ô **Đã lấy về** trên bản đồ bàn của màn Hôm nay.

## Sổ sách kế toán (tài khoản kế toán)

Người điều hành cấp cho bạn tài khoản loại Kế toán thì trình đơn hiện ra khi bấm tên bạn có thêm **Sổ sách** và **Việc của bàn**, cạnh **Hôm nay**, **Hồ sơ**, **Trợ lý**, **Máy này** và **Sơ đồ văn phòng**. Bạn vẫn làm số liệu bằng Excel hay phần mềm bạn quen dùng; Bàn Việc không tính toán gì thay bạn.

- Mục **Việc của bàn** bày những việc công ty đã soạn sẵn cách làm. Với sổ quỹ: bấm "Tạo sổ tháng này từ mẫu" (những lần sau là "Mở sổ tháng này"), ghi mỗi khoản thu chi một dòng, lưu file là xong. Bấm "Xem hướng dẫn" để đọc cách ghi và những điều máy chủ sẽ kiểm.
- Cũng ở mục **Việc của bàn**, phần "Tiền qua ngân hàng chờ giải trình": máy chủ tự ghi từng khoản vào, ra của tài khoản công ty, bạn không phải chép lại. Mỗi khoản bạn chọn nó là gì (lương, ứng lương, chi hoạt động, rút tiền mặt...), ghi chú nếu cần, rồi bấm Ghi. Máy đoán sẵn loại khi đoán được; đúng thì chỉ việc bấm Ghi. Ghi nhầm thì mở "Đã giải trình trong bảy ngày qua" và bấm Sửa. Khoản quá hai ngày chưa giải trình thì người điều hành được báo.
- Sổ quỹ là sổ **tiền mặt trong két**. Rút tiền từ ngân hàng về két: ghi một dòng loại "Rút ngân hàng" ở cột Thu. Nộp tiền trong két vào ngân hàng: một dòng loại "Nộp ngân hàng" ở cột Chi. Số tiền phải đúng số ngân hàng đã ghi, vì máy so hai bên. Tiền chuyển khoản thì không ghi vào sổ quỹ; chỉ giải trình ở mục trên.
- Màn **Sổ sách**, cuối ngày: kéo các file sổ sách khác (hay cả thư mục) thả vào ô "Bỏ sổ sách vào đây", hoặc bấm vào ô đó để chọn file. File nằm trong thư mục `Ke-toan`, xếp theo ngày.
- Hoặc bấm "Mở thư mục Ke-toan" rồi lưu thẳng file vào đó. Mọi thứ trong thư mục này tự đồng bộ về máy chủ, không phải bấm gửi.
- Bên dưới là dải "Bảy ngày qua" (ngày nào đã bỏ file vào thì tô xanh) và danh sách "Hôm nay đã bỏ vào". Thả hai file trùng tên thì file sau được thêm số vào tên, không file nào bị ghi đè.
- Máy chưa nối được máy chủ thì file vẫn nằm yên trong thư mục và tự về khi nối lại.

## Tài liệu đang nằm trên Google Drive

Làm trên Drive bằng đúng Gmail của bàn bạn, dạng `bls.<họ và tên>@gmail.com` (họ và tên viết liền, không dấu, chữ thường; ví dụ `bls.vongoccuong@gmail.com`). Thư mục của bạn trên Drive công ty chỉ chia sẻ cho đúng Gmail này; dùng Gmail khác sẽ không thấy thư mục. Bàn Việc ghi sẵn Gmail đó ở mục **Tài khoản Google của bàn** (thẻ "Chuẩn bị máy làm việc" trên màn Hôm nay). Chưa có thì bấm **Tạo Gmail này**, gõ đúng tên người dùng `bls.<họ và tên>` (có dấu chấm sau bls), tự đặt mật khẩu, rồi quay lại bấm **Tôi đã tạo xong** và báo người điều hành.

Tài liệu nằm trong thư mục Drive của công ty thì **không cần gửi**: máy chủ tự lấy về, trong giờ làm cứ 15 phút một lần. Cần lấy một file thì bấm tên bạn, chọn **Tìm trong kho công ty**, rồi gõ tên file vào ô tìm; hoặc mở file trên Drive, bấm **Chia sẻ** rồi **Sao chép đường liên kết**, và dán link vào ô đó. Máy chủ lấy bản mới nhất từ Drive về, thường trong vài giây đến một phút. File lương, chấm công, nhân sự, kế toán thì chờ người điều hành duyệt như mọi khi.

Dán link mà máy báo file không nằm trong thư mục Drive của công ty: file đó đang ở Drive riêng của ai đó. Nhờ người tạo file chuyển nó vào thư mục chung của công ty; hoặc mở file, chọn **Tệp**, **Tải xuống**, rồi thả file vừa tải vào màn **Gửi file lên máy chủ**. Link của cả một thư mục thì không lấy được: mở thư mục rồi lấy link của đúng file cần.

Máy có ổ Google Drive (ổ G:): file Word, Excel, PDF trong đó kéo thả bình thường. Riêng file đuôi `.gdoc`, `.gsheet`, `.gslides` chỉ là lối tắt, không có nội dung; Bàn Việc không nhận. Muốn lấy thì dán link của nó vào màn Tìm trong kho công ty nói trên.

## Góp ý cho người điều hành

Bàn Việc chỗ nào chưa ổn, máy xếp sai giấy tờ nào, bạn muốn có thêm gì: bấm tên bạn, chọn **Máy này**, tới mục "Góp ý cho người điều hành", chọn loại, viết vài dòng rồi bấm Gửi góp ý. Người điều hành đọc trên trang điều hành; lời đáp hiện ngay dưới góp ý của bạn. Mỗi ngày gửi được tối đa mười góp ý; việc gấp thì nhắn thẳng.

## Việc được giao

Người điều hành giao việc trên trang điều hành. Việc đó tự tới máy bạn qua thư mục làm việc đang đồng bộ.

- **Có Bàn Việc đang chạy** (Bàn Việc chạy ngầm, kể cả khi đã đóng cửa sổ): trợ lý tự nhận việc, làm, rồi lưu kết quả. Bạn không phải làm gì; màn **Việc được giao** (trong trình đơn khi bấm tên bạn, hay ô Việc được giao trên bản đồ bàn) cho thấy việc nào đang chờ, đang làm, xong rồi.
- **Không chạy Bàn Việc**: mở Claude trong thư mục làm việc và nói "kiểm tra hộp thư". Claude đọc việc mới và làm.

## Kết quả nằm ở đâu

Kết quả là file mới trong thư mục làm việc của bạn, tên theo việc được giao.

| Việc cần | Bạn nhận được |
|---|---|
| Văn bản (thư, báo giá, hợp đồng) | File Word .docx, kèm bản chữ .md cạnh đó |
| Bảng tính | File Excel .xlsx, kèm bản .csv cạnh đó |
| Sửa một file có sẵn | Bản mới nằm cạnh file gốc, tên có thêm "(ban 2)" (viết không dấu). File gốc giữ nguyên |

Kết quả tự đồng bộ về trung tâm; người điều hành thấy ngay trên trang. Bạn không phải gửi hay báo xong.

## Trước khi gửi ra ngoài

Claude làm nhanh nhưng có thể sai. Trước khi gửi cho khách hay đối tác:

1. Mở file và đọc lại hết một lượt.
2. Soát số liệu: giá, khối lượng, ngày, tên công ty, số điện thoại.
3. Thêm logo và kiểu chữ riêng nếu cần: bản Bàn Việc dựng theo kiểu trình bày chung.

## Quên mật khẩu

Nhắn người điều hành; họ bấm "Cấp lại mật khẩu tạm" cho bàn của bạn trên trang điều hành rồi đưa bạn mật khẩu tạm. Gõ mật khẩu tạm, viết tên của bạn và đặt một mật khẩu mới. Mật khẩu cũ hết dùng từ lúc đó. Giấy tờ trong thư mục làm việc không mất gì.

## Đổi máy / cài lại Windows

1. Báo người điều hành trước. Giấy tờ trong thư mục làm việc đã nằm ở máy chủ nên không mất.
2. Trên máy mới (hay sau khi cài lại Windows): xin người điều hành tệp `Cai-Ban-Viec.exe`, bấm đúp, rồi nhắn mã máy 7 ký tự như lần đầu, nói rõ đây là máy mới của bạn.
3. Nút "Duyệt máy này" không nhận tên đã có, nên người điều hành nối máy mới vào đúng thư mục cũ của bạn theo sổ tay sự cố. Xong thì Bàn Việc trên máy mới tự chạy tiếp và thư mục làm việc về lại.
4. Đăng nhập bằng mật khẩu bạn đã đặt (nó đi theo thư mục làm việc). Không vào được thì xin cấp lại mật khẩu tạm như mục trên.

## Đừng làm

- Đừng xoá, đổi tên hay sửa thư mục _hop-thu và _ky-nang. Đó là đường giao việc và kỹ năng của Claude.
- Đừng để mật khẩu, mã đăng nhập, ảnh chụp giấy tờ tuỳ thân trong thư mục làm việc. Mọi thứ trong đó đều về trung tâm.
- Đừng chép BanViec.exe vào thư mục làm việc.
- Đừng nhờ Claude trong Bàn Việc làm việc ngoài thư mục làm việc: nó không được phép, và sẽ báo không làm được.

## Khi có trục trặc

| Thấy gì | Làm gì |
|---|---|
| Không thấy cửa sổ Bàn Việc | Bấm đúp lối tắt "Bàn Việc" trên Desktop (máy cài từ trước: bấm đúp BanViec.exe): cửa sổ mở lại, Bàn Việc vẫn đang trực ngầm |
| Bấm đúp thấy cửa sổ nhỏ "Đang mở Bàn Việc" | Chờ vài giây, không cần bấm lại; bấm lại chỉ đưa cửa sổ đang có lên. Hiện "Bàn Việc đang mở ở chế độ nền mà chưa xong" thì chờ một phút rồi bấm đúp lại |
| Màn hình hiện "Có bản Bàn Việc mới" | Bấm Cập nhật rồi chờ chừng nửa phút. Bàn Việc tự thay bản mới và mở lại; không phải tải hay cài gì, không phải đăng nhập lại. Chưa cập nhật thì chưa dùng tiếp được. Bản mới chưa chạy được trên máy này thì Bàn Việc tự quay về bản đang dùng sau chừng hai phút và báo người điều hành; bạn làm việc tiếp như thường |
| Màn hình hiện "Đang cài Claude Code", hay ghi "Máy chưa có Claude Code" | Bàn Việc đang tự cài Claude Code, chờ vài phút. Thanh nhắc báo máy không vào được mạng thì kiểm mạng rồi bấm Thử lại |
| Màn hình hiện "Đăng nhập Claude" | Công ty đã cấp tài khoản Claude cho bạn nên đăng nhập là bắt buộc. Bấm nút Đăng nhập Claude. Một cửa sổ đen của Claude sẽ mở cùng trình duyệt. Bạn đăng nhập trong trình duyệt. Nếu trình duyệt hiện một mã, chép mã đó dán vào cửa sổ đen rồi bấm Enter. Chưa có tài khoản thì bấm "Chưa có tài khoản Claude? Nhắn người điều hành" |
| Thanh nhắc đỏ ở đầu màn hình ghi Claude chưa đăng nhập hoặc đã hết hạn | Bấm Đăng nhập Claude trên thanh rồi làm như dòng trên. Trong lúc đó gửi, lấy giấy tờ và sổ sách vẫn dùng bình thường, chỉ trợ lý tạm nghỉ |
| Màn Hôm nay ghi đỏ "Máy chủ mất kết nối", hay màn Máy này ghi "Chưa thấy máy chủ" | Bấm "xem cách sửa" để mở màn Gặp chuyện thì làm gì. Kiểm tra máy có mạng, rồi Thoát Bàn Việc và mở lại (máy cài bằng tệp cài: Bàn Việc tự bật lại phần đồng bộ; máy cài từ trước: xem Syncthing trên máy còn chạy không); vẫn vậy thì nhắn người điều hành |
| Việc giao lâu không thấy kết quả | Xem cái chuông (mục "Cần bạn xem") và màn Việc được giao có báo lỗi không; chụp màn hình gửi người điều hành |
| Kết quả sai hẳn ý | Nhắn người điều hành giao lại, nói rõ chỗ sai. Đừng sửa file trong _hop-thu |
