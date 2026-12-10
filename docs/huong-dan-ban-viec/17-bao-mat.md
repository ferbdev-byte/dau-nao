# Công ty thấy gì ở máy tôi? Dữ liệu của tôi đi đâu?
nhom: Mới dùng và tìm hiểu thêm
mo-ta: Công ty chỉ nhận file bạn tự bỏ vào Drive. Không ai xem được màn hình của bạn.

Năm điều cần nhớ:

- Công ty chỉ nhận file bạn tự bỏ vào Drive. File khác trên máy bạn thì không ai lấy.
- Công ty không xem được màn hình hay máy của bạn.
- File bạn gửi thì bạn, người duyệt và người được giao xem loại giấy tờ đó thấy.
- Không ai trong công ty cần mật khẩu của bạn. Ai hỏi thì đừng đưa.
- Mất máy hay nghi bị lộ thì báo người điều hành ngay.

![Sơ đồ: Bàn Việc trên máy bạn ở bên trái, máy chủ công ty ở bên phải. Đường file: bạn tự bỏ file vào Google Drive, máy chủ công ty lấy về và chỉ đọc. Đường tin nhắn: việc và duyệt đi hai chiều qua mạng công ty có khoá, không chở file của bạn. Không ai tự lấy file trên máy bạn.](anh/he-thong.svg)

Phần dưới nói kỹ hơn. **Máy chủ công ty** là máy tính trung tâm của công ty, do người điều hành trông. Dưới mỗi ý có dòng **Kỹ thuật**, bấm vào mới mở. Dòng đó dành cho ai muốn biết sâu.

## Máy chủ công ty làm gì

- **Lấy file bạn đã bỏ vào Drive về công ty.** Nó chỉ đọc. Nó không sửa, không xoá file nào trên Drive.
Kỹ thuật: rclone (chương trình chép file với Drive) đăng nhập với quyền drive.readonly (chỉ đọc, không ghi, không xoá). Mặc định lấy 15 phút một lần từ 07:00 tới 19:00 và một lượt lúc 21:30. Bạn bỏ file qua Bàn Việc thì máy chủ lấy ngay.
- **Giữ bản sao và các bản cũ.** Bạn sửa file thì bản trước vẫn còn ở công ty.
Kỹ thuật: sổ phiên bản theo File ID (mã Drive gán riêng cho mỗi file) và SHA-256 (dấu vân tay của nội dung). Mỗi lượt lấy thấy file đổi nội dung thì giữ thêm một bản; sửa nhiều lần giữa hai lượt thì chỉ có bản cuối. Bản đã chép không bao giờ bị xoá hay ghi đè.
- **Lập mục lục để tìm.** Nó đọc tên file và chữ bên trong để xếp loại.
Kỹ thuật: đọc chữ trong Word, Excel, PDF; ảnh và bản scan qua OCR (máy đọc chữ trong ảnh) khi máy chủ có bộ đọc. Rút loại giấy tờ, số hiệu, tên đối tác bằng luật, không gọi AI.
- **Ghi lại ai duyệt hay trả lại file nào, lúc nào.** Nó không ghi gì lên Drive.
Kỹ thuật: quyết định nằm trong sổ phiên bản, gắn với mã SHA-256 của đúng bản được xét.
- **Trả lời người điều hành** khi họ hỏi về giấy tờ, có chỉ rõ file nào.
Kỹ thuật: chỉ đưa cho AI những đoạn của tài liệu người hỏi được đọc, đánh số làm bằng chứng. AI không có công cụ nào. Câu có số, ngày mà không dẫn bằng chứng thì máy chủ bỏ.
- **Gửi xuống Bàn Việc** việc mới, kỹ năng, giấy tờ giao cho bạn và bản Bàn Việc mới.
Kỹ thuật: bản Bàn Việc mới chỉ được nhận khi số bản lớn hơn bản đang chạy, cỡ tệp và mã SHA-256 khớp phiếu.
- **Sao lưu mỗi tối.** Bản sao lưu gửi lên mạng luôn được khoá, người ngoài không đọc được.
Kỹ thuật: 22:00 hằng ngày. Lên Google Drive chỉ qua rclone crypt (mã hoá nội dung, tên tệp, tên thư mục trước khi gửi), khoá do người điều hành tạo và giữ. Máy chủ định kỳ thử khôi phục và so mã băm.

## Bàn Việc trên máy tôi làm gì

- **Bỏ file vào Drive.** Bàn Việc chép file vào thư mục của bạn. Google Drive trên máy tự đưa file lên.
Kỹ thuật: Bàn Việc chép file vào thư mục bàn trên ổ Google Drive for desktop. Bàn Việc không xin quyền Google nào, không giữ mã truy cập nào.
- **Tìm file của chính bạn** theo tên.
Kỹ thuật: tìm ngay trên máy, trong danh sách file của bàn do máy chủ gửi về, so cả không dấu.
- **Trả lời ở ô Hỏi trợ lý.** Câu hỏi không gửi đi đâu.
Kỹ thuật: chạy bằng mã trong trang Bàn Việc, không gọi AI, không gửi gì qua mạng.
- **Làm việc công ty giao.** Trợ lý nhận việc, làm xong tự gửi kết quả về công ty.
Kỹ thuật: Claude Code (chương trình trợ lý của hãng Anthropic) chạy ngầm với hàng rào cứng: chỉ bốn công cụ đọc, tìm, sửa, ghi file trong thư mục làm việc. Không chạy lệnh, không lên mạng, không nạp tiện ích cắm thêm.
- **Gửi duyệt**, và **duyệt** nếu công ty giao bạn làm người duyệt.
Kỹ thuật: gửi duyệt là chuyển file sang ngăn 2_ChoDuyet trên Drive (giữ nguyên File ID). Duyệt là một phiếu kèm mã băm; máy chủ xét lại quyền người duyệt và mã băm trước khi ghi.
- **Tự cập nhật** khi có bản mới.

## File và tin nhắn đi đường nào

- **File của bạn chỉ tới công ty qua Drive.** Và chỉ file bạn tự bỏ vào.
Kỹ thuật: từ Bàn Việc, kênh tin nhắn chỉ nhận tệp .json và .md trong hộp thư của bàn, mỗi tệp tối đa 512 KB. Máy chủ kiểm lại đường dẫn từng tệp.
- **Tin nhắn đi qua mạng trong công ty, có khoá.** Tin nhắn gồm việc, kết quả, gửi duyệt và tình trạng Bàn Việc.
Kỹ thuật: HTTPS (kết nối web mã hoá) cổng 8770, TLS 1.2 trở lên, chỉ nhận máy trong mạng nội bộ. Chứng chỉ tự ký được Bàn Việc ghim (chỉ tin đúng máy chủ này). Vào bằng mật khẩu Bàn Việc một lần, sau đó bằng thẻ máy, mỗi phiên 15 phút.
- **Đường dự phòng cũng chỉ chở tin nhắn** và bản Bàn Việc mới. Nó không chở file của bạn.
Kỹ thuật: Syncthing với danh sách trắng (chỉ tệp .json, .md trong hộp thư và gói cập nhật đi qua). Máy chủ đặt lại danh sách này mỗi phút nếu bị sửa.
- **Giấy tờ công ty giao cho bạn** đi qua mạng công ty về máy bạn.
Kỹ thuật: về thư mục Tai-lieu-nhan trên máy bạn. Tài liệu bạn xin được xét theo phân quyền; mỗi lần máy chủ đưa một tài liệu cho một bàn thì ghi một dòng nhật ký.

## Ai thấy file của tôi

- **Bạn**, trên Drive và trên Bàn Việc.
- **Người duyệt** thấy file bạn gửi duyệt.
- **Người được giao xem loại giấy tờ đó.** Ví dụ kế toán xem chứng từ. Sếp được xem mọi loại.
- **Mọi người** thấy file đã đưa vào kho công ty. Giấy tờ lương và nhân sự thì không.
- **Người điều hành** có bản sao mọi file công ty đã lấy về.

Kỹ thuật: phân quyền theo loại giấy tờ trong cấu hình của máy chủ, xét lại ở mỗi lần tìm hay xin. Lương, chấm công, nhân sự, giấy tờ pháp lý không mở cho bàn khác qua kho công ty; kho mật chỉ người điều hành. Thư mục bàn nằm trong Drive của công ty nên tài khoản Drive công ty cũng thấy.

Vì vậy đừng để file riêng tư, không phải việc công ty, vào Drive công ty.

## Tôi xoá file trên Drive thì sao

- File nằm trong Thùng rác của Drive 30 ngày. Bạn lấy lại được.
- Công ty vẫn giữ bản đã lấy về, để không mất giấy tờ. Nhưng không ai tìm ra bản đó nữa.
- Muốn gỡ hẳn khỏi công ty thì báo người điều hành.

Kỹ thuật: lượt lấy sau chuyển bản đã lấy vào khu "đã rút", ra khỏi mục lục. Một lượt định rút từ 20 file và từ 20% số file của thư mục trở lên thì máy chủ không rút gì và báo người điều hành (có thể Drive trả sai). Sao lưu không có lệnh xoá nào; bản đã vào sao lưu thì vẫn còn trong sao lưu.

## Trợ lý và dữ liệu của tôi

- **Ô Hỏi trợ lý không gửi câu hỏi đi đâu.** Chỉ khi bạn bấm **Chưa đúng** thì câu hỏi và câu trả lời mới gửi cho công ty.
- **Khi trợ lý làm việc được giao,** nó cần một dịch vụ AI bên ngoài, của hãng Anthropic. Lời giao việc và giấy tờ nó đọc được gửi tới đó.
Kỹ thuật: qua tài khoản trợ lý đăng nhập trên máy bạn. Claude Code chỉ đọc, ghi trong thư mục làm việc của Bàn Việc; bị cấm đọc file có tên giống bí mật (mật khẩu, token, cookie...) và tệp tài khoản trong hộp thư.
- **Khi người điều hành hỏi về giấy tờ,** đoạn chữ liên quan cũng được gửi tới dịch vụ AI đó.
- Đừng ghi thông tin cá nhân không cần cho việc vào giấy tờ hay lời nhắn.

## Mật khẩu

- **Bàn Việc không biết mật khẩu Google hay mật khẩu trợ lý của bạn.** Bạn tự đăng nhập trong trình duyệt.
Kỹ thuật: đăng nhập diễn ra trên trang của Google và Anthropic. Bàn Việc chỉ đọc địa chỉ email từ nhật ký của Drive trên máy và lệnh kiểm trạng thái của trợ lý, để kiểm đúng tài khoản công ty cấp.
- **Không ai đọc được mật khẩu Bàn Việc của bạn,** kể cả người điều hành.
Kỹ thuật: chỉ lưu dạng băm PBKDF2-SHA256, 600.000 vòng, muối ngẫu nhiên 16 byte (không lưu mật khẩu gốc, làm chậm việc dò). "Nhớ đăng nhập" giữ một phiên 30 ngày, bọc bằng DPAPI nên chép sang máy khác là vô dụng.
- Ai nhờ bạn đọc mật khẩu hay mã xác thực thì đừng đưa. Báo người điều hành.

## Công ty ghi lại những gì

Công ty ghi ai lấy giấy tờ nào, ai duyệt hay trả lại file nào. Công ty cũng ghi ai gửi hay thu hồi file. Mỗi dòng có kèm giờ. Công ty không chép nội dung file vào sổ này.

Kỹ thuật: sổ lấy tài liệu theo tháng, chỉ nối thêm dòng mới; mỗi dòng có bàn, tên file, lúc, cách lấy. Tên file giống bí mật thì hiện dạng che. Quyết định duyệt nằm trong sổ phiên bản.

## Tài khoản Google Drive

Drive trên máy phải đăng nhập bằng tài khoản công ty cấp, tên bắt đầu bằng **bls.** Đăng nhập tài khoản khác thì màn Chuẩn bị máy chưa cho xong.

Kỹ thuật: Bàn Việc so email đang đăng nhập Drive với tiền tố bls. và với Gmail máy chủ đã đăng ký cho bàn. Gmail ngoại lệ chỉ có trong cấu hình của máy chủ, chỉ người điều hành đăng ký được.

## Mất máy, nghỉ việc, nghi bị lộ

1. Báo người điều hành ngay.
2. Người điều hành khoá tài khoản Bàn Việc của bạn. Máy đó không nối vào công ty được nữa.
3. Người điều hành thu lại tài khoản **bls.** và quyền trên Drive.

Kỹ thuật: tài khoản bị khoá thì mọi phiên và thẻ máy hết hiệu lực; kênh tin nhắn từ chối cả mật khẩu lẫn thẻ máy của bàn đó. Khoá bàn không tự đổi quyền trên Drive, người điều hành thu lại trên Google.

## Công ty có xem được máy tôi không?

Không. Công ty chỉ nhận hai thứ: file bạn bỏ vào Drive, và tin nhắn của Bàn Việc. Tin nhắn gồm việc, kết quả việc, góp ý, gửi duyệt và tình trạng của Bàn Việc. Không có file nào khác trên máy, không có màn hình.

Kỹ thuật: tình trạng gồm tên máy, phiên bản, tài khoản Drive và tài khoản trợ lý đang đăng nhập, lỗi nó tự kiểm thấy. Tệp tình trạng dưới 8 KB, chỉ các trường ghi trong đặc tả giao thức; lỗi tự kiểm chỉ có mã và số đếm, không tên file, không đường dẫn.

## Trợ lý có đọc file của người khác không?

Không. Trợ lý trên máy bạn chỉ đọc giấy tờ công ty gửi về cho bạn, và việc nó tự làm. Nó không mở được Drive hay máy của người khác.

Kỹ thuật: quyền đọc, ghi của Claude Code bị nhốt trong thư mục làm việc (chế độ restricted), không có công cụ mạng. Ô Hỏi trợ lý chỉ tìm trong tên file của chính bạn.

## File đã duyệt có sửa được không?

Sửa được. Nhưng bản sửa chưa phải bản đã duyệt, bạn phải gửi duyệt lại. Bản đã duyệt thì công ty vẫn giữ nguyên, không ai sửa lén được.

Kỹ thuật: bản đã duyệt được khoá theo mã SHA-256. Đổi một chữ là ra mã khác, máy chủ ghi là "đã sửa sau khi duyệt".

Từ nào lạ thì xem mục [Các từ hay gặp nghĩa là gì](#/man/huong-dan/tu-ngu).
