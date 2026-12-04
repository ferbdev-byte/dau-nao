# Hệ thống làm việc thế nào, bảo mật và dữ liệu

Hệ thống có hai phần. **Host** là máy trung tâm của công ty, do người điều hành trông. **Bàn Việc** là cửa sổ làm việc trên máy bạn.

![Sơ đồ: Bàn Việc trên máy bạn ở bên trái, Host của công ty ở bên phải. Đường file: bạn tự bỏ file vào thư mục bàn trên Google Drive, Host kéo về và chỉ đọc. Đường tin nhắn: việc và duyệt đi hai chiều qua mạng công ty có mã hoá, không chở file của bạn lên công ty. Hệ thống không tự lấy file nào trên máy bạn.](anh/he-thong.svg)

## Host của công ty làm gì

- **Kéo file từ thư mục bàn trên Drive về.** Host chỉ đọc: không sửa, không xoá, không chuyển file nào trên Drive. Trong giờ làm nó kéo vài phút một lần, ngoài giờ mỗi đêm một lần; bạn vừa bỏ file qua Bàn Việc thì kéo ngay.
- **Giữ bản sao và các bản cũ.** Mỗi lượt kéo thấy file đổi nội dung thì Host giữ thêm một bản. File sửa nhiều lần giữa hai lượt kéo thì chỉ có bản cuối.
- **Lập mục lục để tìm.** Host đọc tên file và chữ bên trong (Word, Excel, PDF, ảnh chụp giấy tờ khi đọc được) để xếp loại và tìm.
- **Ghi quyết định duyệt:** ai duyệt hay trả lại bản nào, lúc nào. Host không ghi gì lên Drive.
- **Trả lời câu hỏi của người điều hành** về giấy tờ trên Drive, có dẫn đúng file và đúng bản.
- **Gửi xuống Bàn Việc:** việc mới, kỹ năng và luật cho trợ lý, giấy tờ giao cho bạn, bản Bàn Việc mới.
- **Sao lưu mỗi tối.** Bản sao lưu gửi lên mạng luôn được mã hoá.

## Bàn Việc làm gì

- **Bỏ file vào thư mục bàn của bạn trên Google Drive.** Google Drive trên máy tự đưa file lên.
- **Tìm** file của chính bạn theo tên.
- **Hỏi trợ lý:** ô Hỏi trợ lý chạy ngay trong Bàn Việc, tìm theo tên file và trả lời các câu gợi ý.
- **Việc của tôi:** trợ lý trên máy bạn nhận việc công ty giao, làm xong tự gửi kết quả về.
- **Gửi duyệt**, và **duyệt** nếu công ty giao quyền duyệt cho bạn.
- **Kỹ năng của trợ lý**, và **tự cập nhật** khi có bản mới.

## Hai bên trao đổi thế nào

- **File của bạn chỉ lên công ty qua Google Drive**, và chỉ file bạn tự bỏ vào thư mục bàn. Hệ thống không tự lấy file nào khác trên máy bạn.
- **Tin nhắn không chở file của bạn.** Việc, kết quả, gửi duyệt và tình trạng Bàn Việc đi qua mạng nội bộ công ty, có mã hoá. Đường dự phòng cũng chỉ chở tin nhắn và bản Bàn Việc mới.
- **Chiều ngược lại:** giấy tờ công ty giao cho bạn (tài liệu bạn xin, giấy tờ kèm việc) đi qua mạng công ty về thư mục Tai-lieu-nhan trên máy bạn.

## Ai thấy file của tôi

- **Bạn**, trên Drive và trên Bàn Việc.
- **Người duyệt** thấy file bạn gửi duyệt.
- **Bàn được giao xem loại giấy tờ đó**, ví dụ bàn kế toán xem chứng từ. Bàn được giao xem mọi loại (hiện có bàn của sếp) thấy mọi file.
- **Mọi bàn** thấy file đã đưa vào kho công ty, trừ giấy tờ nhạy cảm như lương, nhân sự.
- **Người điều hành** có bản sao mọi file Host đã kéo về. Thư mục bàn nằm trong Drive của công ty nên tài khoản Drive công ty cũng thấy.

Vì vậy **đừng để file riêng tư** (không phải việc công ty) vào thư mục bàn.

## Xoá file trên Drive thì sao

File xoá trên Drive nằm trong Thùng rác của Drive 30 ngày. Host vẫn giữ bản đã kéo về để công ty không mất giấy tờ, nhưng cất riêng: không bàn nào tìm ra nữa. Muốn gỡ khỏi Host thì báo người điều hành; bản đã vào sao lưu thì vẫn còn trong sao lưu.

## Trợ lý và dữ liệu của bạn

- **Ô Hỏi trợ lý không gửi câu hỏi đi đâu.** Nó chỉ biết tên file. Bấm **Chưa đúng** thì câu hỏi và câu trả lời được gửi cho công ty.
- **Khi trợ lý làm việc được giao**, lời giao việc và phần giấy tờ trợ lý đọc được gửi tới dịch vụ AI của hãng Anthropic, qua tài khoản trợ lý đăng nhập trên máy bạn. Trợ lý chỉ đọc và ghi trong thư mục làm việc của Bàn Việc, không chạy lệnh, không tự lên mạng.
- **Khi người điều hành hỏi Host về giấy tờ**, đoạn chữ liên quan trong giấy tờ cũng được gửi tới dịch vụ AI đó, qua tài khoản của Host.
- Đừng đưa thông tin cá nhân không cần cho việc vào giấy tờ hay lời nhắn.

## Mật khẩu

- Bàn Việc không biết và không lưu mật khẩu Google Drive hay tài khoản trợ lý: bạn tự đăng nhập trong trình duyệt. Bàn Việc chỉ xem tên tài khoản đang đăng nhập để kiểm đúng tài khoản công ty cấp.
- Mật khẩu Bàn Việc chỉ được lưu dạng mã hoá một chiều, không ai đọc ngược ra được, kể cả người điều hành.
- Không ai trong công ty cần mật khẩu của bạn. Ai nhờ bạn đọc mật khẩu hay mã xác thực thì đừng đưa, báo người điều hành.

## Nhật ký

Host ghi ai lấy giấy tờ nào, ai duyệt hay trả lại file nào, ai gửi hay thu hồi file cho người khác, kèm lúc nào. Nhật ký không chép nội dung file.

## Tài khoản Google Drive

Drive trên máy phải đăng nhập bằng tài khoản công ty cấp, tên bắt đầu bằng **bls.** rồi tới tên bạn. Đăng nhập tài khoản khác thì màn Chuẩn bị máy chưa cho xong. Chỉ người điều hành đăng ký được một tài khoản ngoại lệ cho bàn.

## Mất máy, nghỉ việc, nghi bị lộ

Báo người điều hành ngay. Người điều hành khoá tài khoản Bàn Việc của bạn: phiên đang mở trên máy đó hết hiệu lực, máy đó không nối vào công ty bằng tài khoản đó được nữa. Tài khoản bls. và quyền thư mục trên Drive thì người điều hành thu lại trên Google.

## Công ty có xem được máy tôi không?

Không. Công ty chỉ nhận thư mục bàn trên Drive và tin nhắn của Bàn Việc. Tin nhắn gồm việc, kết quả việc, góp ý, gửi duyệt, và tình trạng của Bàn Việc: tên máy, phiên bản, tài khoản Drive và tài khoản trợ lý đang đăng nhập, lỗi nó tự kiểm thấy. Không có file nào khác trên máy, không có màn hình.

## Trợ lý có đọc file của người khác không?

Trợ lý trên máy bạn chỉ đọc được giấy tờ trong thư mục làm việc của Bàn Việc trên máy bạn: giấy tờ công ty gửi về cho bạn và việc nó tự làm. Nó không mở được Drive hay máy của người khác. Ô Hỏi trợ lý chỉ tìm trong tên file của chính bạn.

## File đã duyệt có sửa được không?

Sửa được trên Drive, nhưng bản sửa chưa phải bản đã duyệt: phải gửi duyệt lại. Bản đã duyệt trước đó Host vẫn giữ nguyên.
