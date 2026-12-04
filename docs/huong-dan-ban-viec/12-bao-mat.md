# Hệ thống làm việc thế nào, bảo mật và dữ liệu

Hệ thống có hai phần. **Host** là máy trung tâm của công ty, do người điều hành trông. **Bàn Việc** là cửa sổ làm việc trên máy bạn. Mỗi ý dưới đây có câu thường trước, rồi dòng **Kỹ thuật** nói đúng cơ chế cho ai muốn biết sâu; từ lạ có ở Bảng thuật ngữ cuối mục.

![Sơ đồ: Bàn Việc trên máy bạn ở bên trái, Host của công ty ở bên phải. Đường file: bạn tự bỏ file vào thư mục bàn trên Google Drive (Google Drive for desktop), Host kéo về và chỉ đọc (rclone, quyền drive.readonly). Đường tin nhắn: việc và duyệt đi hai chiều qua mạng công ty có mã hoá (HTTPS cổng 8770, dự phòng Syncthing chỉ chở tin nhắn), không chở file của bạn lên công ty. Hệ thống không tự lấy file nào trên máy bạn.](anh/he-thong.svg)

## Host của công ty làm gì

- **Kéo file từ thư mục bàn trên Drive về, chỉ đọc.** Host không sửa, không xoá, không chuyển file nào trên Drive. **Kỹ thuật:** rclone (chương trình chép file với Drive) đăng nhập với quyền drive.readonly (chỉ đọc, không ghi, không xoá); mặc định kéo 15 phút một lần từ 07:00 tới 19:00 và một lượt lúc 21:30; bạn bỏ file qua Bàn Việc thì Host kéo ngay.
- **Giữ bản sao và các bản cũ.** Mỗi lượt kéo thấy file đổi nội dung thì Host giữ thêm một bản; sửa nhiều lần giữa hai lượt kéo thì chỉ có bản cuối. **Kỹ thuật:** sổ phiên bản theo File ID (mã Drive gán riêng cho mỗi file) và SHA-256 (dấu vân tay của nội dung); bản đã chép không bao giờ bị xoá hay ghi đè.
- **Lập mục lục để tìm.** Host đọc tên file và chữ bên trong để xếp loại và tìm. **Kỹ thuật:** đọc chữ trong Word, Excel, PDF; ảnh và bản scan qua OCR (máy đọc chữ trong ảnh) khi Host có bộ đọc; rút loại giấy tờ, số hiệu, tên đối tác bằng luật, không gọi AI.
- **Ghi quyết định duyệt.** Ai duyệt hay trả lại bản nào, lúc nào; Host không ghi gì lên Drive. **Kỹ thuật:** quyết định nằm trong sổ phiên bản, gắn với mã SHA-256 của đúng bản được xét.
- **Trả lời câu hỏi của người điều hành** về giấy tờ trên Drive, có dẫn đúng file và đúng bản. **Kỹ thuật:** chỉ đưa cho AI những đoạn của tài liệu người hỏi được đọc, đánh số làm bằng chứng; AI không có công cụ nào; câu có số, ngày mà không dẫn bằng chứng thì Host bỏ.
- **Gửi xuống Bàn Việc:** việc mới, kỹ năng và luật cho trợ lý, giấy tờ giao cho bạn, bản Bàn Việc mới. **Kỹ thuật:** bản Bàn Việc mới chỉ được nhận khi số bản lớn hơn bản đang chạy, cỡ tệp và mã SHA-256 khớp phiếu.
- **Sao lưu mỗi tối.** Bản sao lưu gửi lên mạng luôn được mã hoá. **Kỹ thuật:** 22:00 hằng ngày; lên Google Drive chỉ qua rclone crypt (mã hoá nội dung, tên tệp, tên thư mục trước khi gửi), khoá do người điều hành tạo và giữ; Host định kỳ thử khôi phục và so mã băm.

## Bàn Việc làm gì

- **Bỏ file vào thư mục bàn của bạn trên Google Drive.** Google Drive trên máy tự đưa file lên. **Kỹ thuật:** Bàn Việc chép file vào thư mục bàn trên ổ Google Drive for desktop; Bàn Việc không xin quyền Google nào, không giữ mã truy cập nào.
- **Tìm** file của chính bạn theo tên. **Kỹ thuật:** tìm ngay trên máy, trong danh sách file của bàn do Host gửi về, so cả không dấu.
- **Hỏi trợ lý:** ô Hỏi trợ lý tìm theo tên file và trả lời các câu gợi ý. **Kỹ thuật:** chạy bằng mã trong trang Bàn Việc, không gọi AI, không gửi gì qua mạng.
- **Việc của tôi:** trợ lý trên máy bạn nhận việc công ty giao, làm xong tự gửi kết quả về. **Kỹ thuật:** Claude Code (chương trình trợ lý của hãng Anthropic) chạy ngầm với hàng rào cứng: chỉ bốn công cụ đọc, tìm, sửa, ghi file trong thư mục làm việc; không chạy lệnh, không lên mạng, không nạp tiện ích cắm thêm.
- **Gửi duyệt**, và **duyệt** nếu công ty giao quyền duyệt cho bạn. **Kỹ thuật:** gửi duyệt là chuyển file sang ngăn 2_ChoDuyet trên Drive (giữ nguyên File ID); duyệt là một phiếu kèm mã băm, Host xét lại quyền người duyệt và mã băm trước khi ghi.
- **Kỹ năng của trợ lý**, và **tự cập nhật** khi có bản mới.

## Hai bên trao đổi thế nào

- **File của bạn chỉ lên công ty qua Google Drive**, và chỉ file bạn tự bỏ vào thư mục bàn. Hệ thống không tự lấy file nào khác trên máy bạn. **Kỹ thuật:** từ Bàn Việc, kênh tin nhắn chỉ nhận tệp .json và .md trong hộp thư của bàn, mỗi tệp tối đa 512 KB; Host kiểm lại đường dẫn từng tệp.
- **Tin nhắn đi qua mạng nội bộ công ty, có mã hoá.** Việc, kết quả, gửi duyệt và tình trạng Bàn Việc đi đường này. **Kỹ thuật:** HTTPS (kết nối web mã hoá) cổng 8770, TLS 1.2 trở lên, chỉ nhận máy trong mạng nội bộ; chứng chỉ tự ký được Bàn Việc ghim (chỉ tin đúng Host này); vào bằng mật khẩu Bàn Việc một lần, sau đó bằng thẻ máy, mỗi phiên 15 phút.
- **Đường dự phòng cũng chỉ chở tin nhắn** và bản Bàn Việc mới. **Kỹ thuật:** Syncthing với danh sách trắng (chỉ tệp .json, .md trong hộp thư và gói cập nhật đi qua); Host đặt lại danh sách này mỗi phút nếu bị sửa.
- **Chiều ngược lại:** giấy tờ công ty giao cho bạn (tài liệu bạn xin, giấy tờ kèm việc) đi qua mạng công ty về thư mục Tai-lieu-nhan trên máy bạn. **Kỹ thuật:** tài liệu bạn xin được xét theo phân quyền; mỗi lần Host đưa một tài liệu cho một bàn thì ghi một dòng nhật ký.

## Ai thấy file của tôi

- **Bạn**, trên Drive và trên Bàn Việc.
- **Người duyệt** thấy file bạn gửi duyệt.
- **Bàn được giao xem loại giấy tờ đó**, ví dụ bàn kế toán xem chứng từ. Bàn được giao xem mọi loại (hiện có bàn của sếp) thấy mọi file.
- **Mọi bàn** thấy file đã đưa vào kho công ty, trừ giấy tờ nhạy cảm như lương, nhân sự.
- **Người điều hành** có bản sao mọi file Host đã kéo về. Thư mục bàn nằm trong Drive của công ty nên tài khoản Drive công ty cũng thấy.

**Kỹ thuật:** phân quyền theo loại giấy tờ trong cấu hình của Host, xét lại ở mỗi lần tìm hay xin; lương, chấm công, nhân sự, giấy tờ pháp lý không mở cho bàn khác qua kho công ty; kho mật chỉ người điều hành.

Vì vậy **đừng để file riêng tư** (không phải việc công ty) vào thư mục bàn.

## Xoá file trên Drive thì sao

File xoá trên Drive nằm trong Thùng rác của Drive 30 ngày. Host vẫn giữ bản đã kéo về để công ty không mất giấy tờ, nhưng cất riêng: không bàn nào tìm ra nữa. Muốn gỡ khỏi Host thì báo người điều hành; bản đã vào sao lưu thì vẫn còn trong sao lưu.

**Kỹ thuật:** lượt kéo sau chuyển bản đã kéo vào khu "đã rút", ra khỏi mục lục. Một lượt định rút từ 20 file và từ 20% số file của thư mục trở lên thì Host không rút gì và báo người điều hành (có thể Drive trả sai). Sao lưu không có lệnh xoá nào.

## Trợ lý và dữ liệu của bạn

- **Ô Hỏi trợ lý không gửi câu hỏi đi đâu.** Bấm **Chưa đúng** thì câu hỏi và câu trả lời được gửi cho công ty.
- **Khi trợ lý làm việc được giao**, lời giao việc và phần giấy tờ trợ lý đọc được gửi tới dịch vụ AI của hãng Anthropic, qua tài khoản trợ lý đăng nhập trên máy bạn. **Kỹ thuật:** Claude Code chỉ đọc, ghi trong thư mục làm việc của Bàn Việc; bị cấm đọc file có tên giống bí mật (mật khẩu, token, cookie...) và tệp tài khoản trong hộp thư.
- **Khi người điều hành hỏi Host về giấy tờ**, đoạn chữ liên quan trong giấy tờ cũng được gửi tới dịch vụ AI đó, qua tài khoản của Host.
- Đừng đưa thông tin cá nhân không cần cho việc vào giấy tờ hay lời nhắn.

## Mật khẩu

- **Bàn Việc không biết và không lưu mật khẩu Google Drive hay tài khoản trợ lý:** bạn tự đăng nhập trong trình duyệt. Bàn Việc chỉ xem tên tài khoản đang đăng nhập để kiểm đúng tài khoản công ty cấp. **Kỹ thuật:** đăng nhập diễn ra trên trang của Google và Anthropic; Bàn Việc chỉ đọc địa chỉ email từ nhật ký của Drive trên máy và lệnh kiểm trạng thái của trợ lý.
- **Mật khẩu Bàn Việc chỉ được lưu dạng băm**, không ai đọc ngược ra được, kể cả người điều hành. **Kỹ thuật:** PBKDF2-SHA256, 600.000 vòng, muối ngẫu nhiên 16 byte (không lưu mật khẩu gốc, làm chậm việc dò); "nhớ đăng nhập" giữ một phiên 30 ngày, bọc bằng DPAPI nên chép sang máy khác là vô dụng.
- Không ai trong công ty cần mật khẩu của bạn. Ai nhờ bạn đọc mật khẩu hay mã xác thực thì đừng đưa, báo người điều hành.

## Nhật ký

Host ghi ai lấy giấy tờ nào, ai duyệt hay trả lại file nào, ai gửi hay thu hồi file cho người khác, kèm lúc nào. Nhật ký không chép nội dung file.

**Kỹ thuật:** sổ lấy tài liệu theo tháng, chỉ nối thêm dòng mới; mỗi dòng có bàn, tên file, lúc, cách lấy; tên file giống bí mật thì hiện dạng che. Quyết định duyệt nằm trong sổ phiên bản.

## Tài khoản Google Drive

Drive trên máy phải đăng nhập bằng tài khoản công ty cấp, tên bắt đầu bằng **bls.** rồi tới tên bạn. Đăng nhập tài khoản khác thì màn Chuẩn bị máy chưa cho xong. Chỉ người điều hành đăng ký được một tài khoản ngoại lệ cho bàn.

**Kỹ thuật:** Bàn Việc so email đang đăng nhập Drive với tiền tố bls. và với Gmail Host đã đăng ký cho bàn; Gmail ngoại lệ chỉ có trong cấu hình của Host.

## Mất máy, nghỉ việc, nghi bị lộ

Báo người điều hành ngay. Người điều hành khoá tài khoản Bàn Việc của bạn: phiên đang mở trên máy đó hết hiệu lực, máy đó không nối vào công ty bằng tài khoản đó được nữa. Tài khoản bls. và quyền thư mục trên Drive thì người điều hành thu lại trên Google.

**Kỹ thuật:** tài khoản bị khoá thì mọi phiên và thẻ máy hết hiệu lực; kênh tin nhắn từ chối cả mật khẩu lẫn thẻ máy của bàn đó. Khoá bàn không tự đổi quyền trên Drive.

## Công ty có xem được máy tôi không?

Không. Công ty chỉ nhận thư mục bàn trên Drive và tin nhắn của Bàn Việc. Tin nhắn gồm việc, kết quả việc, góp ý, gửi duyệt, và tình trạng của Bàn Việc: tên máy, phiên bản, tài khoản Drive và tài khoản trợ lý đang đăng nhập, lỗi nó tự kiểm thấy. Không có file nào khác trên máy, không có màn hình.

**Kỹ thuật:** tệp tình trạng dưới 8 KB, chỉ các trường ghi trong đặc tả giao thức; lỗi tự kiểm chỉ có mã và số đếm, không tên file, không đường dẫn.

## Trợ lý có đọc file của người khác không?

Trợ lý trên máy bạn chỉ đọc được giấy tờ trong thư mục làm việc của Bàn Việc trên máy bạn: giấy tờ công ty gửi về cho bạn và việc nó tự làm. Nó không mở được Drive hay máy của người khác. Ô Hỏi trợ lý chỉ tìm trong tên file của chính bạn.

**Kỹ thuật:** quyền đọc, ghi của Claude Code bị nhốt trong thư mục làm việc (chế độ restricted), không có công cụ mạng.

## File đã duyệt có sửa được không?

Sửa được trên Drive, nhưng bản sửa chưa phải bản đã duyệt: phải gửi duyệt lại. Bản đã duyệt không sửa lén được, Host vẫn giữ nguyên bản đó.

**Kỹ thuật:** bản đã duyệt được khoá theo mã SHA-256; đổi một chữ là ra mã khác, Host ghi là "đã sửa sau khi duyệt".

## Bảng thuật ngữ

| Từ | Nghĩa |
|---|---|
| Host (máy chủ) | Máy tính trung tâm của công ty, kéo file từ Drive về, giữ bản sao, gửi việc cho Bàn Việc. |
| Bàn (trạm) | Chỗ làm việc của một người trong hệ thống: thư mục bàn trên Drive cộng Bàn Việc trên máy người đó. |
| Google Drive for desktop | Ứng dụng chính thức của Google, hiện Drive thành một ổ đĩa trên máy và tự đưa file lên. |
| rclone | Chương trình chép file giữa máy và kho trên mạng như Google Drive; Host dùng nó để kéo file và sao lưu. |
| Syncthing | Phần mềm chép thư mục giữa các máy, có mã hoá; ở đây chỉ còn làm đường dự phòng cho tin nhắn. |
| HTTPS | Kết nối web có mã hoá, người ngồi giữa đường không đọc được. |
| Chứng chỉ | Giấy tờ số chứng minh đúng là Host; Bàn Việc nhớ dấu của nó nên máy giả mạo không lọt qua. |
| Mã băm, SHA-256 | Dấu vân tay của nội dung: cùng nội dung thì cùng mã, đổi một chữ là ra mã khác hẳn. |
| Phiên đăng nhập | Khoảng thời gian bạn đã đăng nhập mà không phải gõ lại mật khẩu. |
| Phân quyền | Bảng ghi bàn nào được xem loại giấy tờ nào. |
| Người duyệt | Người được công ty giao xem và duyệt hay trả lại giấy tờ. |
| Phiên bản | Số bản của Bàn Việc, hay một lần lưu khác nội dung của một file. |
| DPAPI | Cách Windows khoá dữ liệu theo tài khoản người dùng; sang máy khác là không mở được. |
| PBKDF2 | Cách băm mật khẩu cố ý làm chậm để kẻ xấu khó dò. |
