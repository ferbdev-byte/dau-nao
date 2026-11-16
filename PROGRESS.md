# PROGRESS: đã xong, còn lỗi, bước tiếp theo

Cập nhật lần cuối: 16/11/2026. Ghi mới lên trên.

## Đã xong

| Ngày | PR | Việc |
|---|---|---|
| 16/11/2026 | #108 | Trang điều hành làm lại theo kiểu Astryx (bộ thiết kế mã nguồn mở của Meta, chỉ lấy màu, cỡ chữ, bo góc; không dùng logo): các trang nằm ở thanh bên trái, tên trang ở thanh trên. Tổng quan mở đầu bằng văn phòng 3D đang chạy (người gõ phím, hồ sơ bay về kho, trợ lý AI quanh bàn; bốn số đo nổi ở góc, số đổi thì đếm lên) cạnh dòng chuyện vừa xảy ra, chuyện mới trượt vào; dưới là dòng việc: ba ga trên một đường ray, phiếu đổi ga thì trượt sang ga mới, có người đang làm thì ray chạy; bàn có trợ lý đang làm thì có vòng quay và ba chấm đang gõ. Để yên một phút thì máy quay tự lượn chậm. Trang Giao việc giữ đường việc dọc có vệt sáng chạy; giao việc thì tấm phiếu bay vào ga đầu. Phòng ban, Bàn làm việc, Sơ đồ văn phòng có ô chi tiết bên phải. Mọi chuyển động tắt khi máy đặt giảm chuyển động. Bàn Việc bản 24: cùng giao diện; ô Cần lấy giấy gì nói rõ dán link Google Docs, Sheets được; thả file .gdoc thì nhắc dán link. |
| 16/11/2026 | #107 | Công ty làm hết giấy tờ trên Google Drive: toà Tài Liệu Drive chọn được nhiều thư mục, tự tìm ở Drive của tôi, Được chia sẻ với tôi, Drive dùng chung; trong giờ làm kéo lại mỗi 15 phút. File kéo về vào mục lục (không qua đầu não): bàn gõ tên hay dán link Google Docs là lấy được, link thì máy lấy riêng bản mới nhất từ Drive về; link ngoài thư mục công ty không lấy. File lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý chờ duyệt. Sổ mục lục đọc file mới tối đa 20 giây mỗi lượt để phiếu xin không phải chờ. 196 kiểm thử |
| 16/11/2026 | #106 | Xin tài liệu chờ hơn nửa phút: phần lớn là chờ Syncthing tự thấy file mới ở hai đầu. Giờ Bàn Việc ghi phiếu xin (hay file gửi, góp ý) xong là bảo Syncthing quét ngay thư mục con đó; máy chủ trả lời xong cũng vậy; máy chủ xem hộp thư mỗi giây rưỡi thay vì bốn giây. Bàn Việc bản 23. 187 kiểm thử. |
| 16/11/2026 | #105 | Tìm tài liệu: trước khi trả lời một phiếu xin, máy chủ quét lại sổ để file vừa thả vào cũng tìm ra; khi phải nới thành "có từ nào hay từ đó" thì chỉ giữ tài liệu trúng từ một nửa số từ (trước đây vơ cả tài liệu dính một chữ); tên file gõ bừa thì gõ một khúc giữa tên cũng ra. 186 kiểm thử. |
| 16/11/2026 | #104 | Tài liệu trên Google Drive của nhân viên: Bàn Việc nhận ra lối tắt Google Docs (.gdoc, .gsheet, .gslides…) và lối tắt Windows, từ chối kèm cách tải bản thật về; máy chủ không cho các file đó vào sổ. Tờ dùng hằng ngày có mục hướng dẫn. Bàn Việc bản 22. |
| 16/11/2026 | #103 | Thẻ Máy này có mục "Bàn Việc bản N, có gì mới" xem lại được bất cứ lúc nào. Bảng báo sau khi cập nhật không lấy tiêu điểm vào nút Đã hiểu và chỉ nhận bấm chuột: trước đó người đang gõ mật khẩu nhấn Enter là bảng tắt trước khi kịp đọc. Bàn Việc bản 21. |
| 16/11/2026 | #102 | Sửa: sau khi cập nhật không hiện bảng "bản mới có gì" (bản 19 nhớ bản đã xem trong trình duyệt, lần đầu chưa có gì để so nên im). Giờ Bàn Việc nhớ bản đã báo trong file `ban-da-xem.json` cạnh BanViec.exe; bấm Đã hiểu mới ghi. Bàn Việc bản 20. 185 kiểm thử. |
| 16/11/2026 | #101 | Cập nhật thì nói rõ cập nhật cái gì: màn hình "Có bản Bàn Việc mới" liệt kê bản mới có gì trước khi bấm; lên bản mới xong, Bàn Việc nhắc một lần những gì mới kể từ bản người đó thấy lần trước, bấm Đã hiểu là thôi. Lời cho từng bản nằm trong `THAY_DOI` ở `tram/tram.py` và đi theo phiếu phát hành. Bàn Việc bản 19. 184 kiểm thử. |
| 16/11/2026 | #100 | Ô Góp ý trong Bàn Việc (thẻ Máy này): người dùng chọn loại, viết vài dòng, gửi; người điều hành thấy ở mục Cần để ý trên trang điều hành, gõ lời đáp và bấm Đã xem; lời đáp hiện lại trong Bàn Việc của người gửi. Báo cáo sáng đếm góp ý mới và chưa xem. Nội dung góp ý không tới đầu não. Bàn Việc bản 18. 183 kiểm thử. |
| 16/11/2026 | #99 | Máy mới xin nối: Bàn Việc đặt đường dẫn mặc định của Syncthing về thư mục riêng của người dùng khi ô đó đang trống (Syncthing trên Windows để trống, nên thư mục máy chủ chia sẻ rơi vào chỗ cài Syncthing với đường dẫn tương đối, và Bàn Việc bản 14 trở về trước đứng mãi ở cửa sổ chờ duyệt). Bàn Việc bản 17. 182 kiểm thử. |
| 16/11/2026 | #98 | Bàn Việc không còn bắt buộc có Claude Code: máy chưa có thì vẫn gửi, lấy giấy tờ, làm sổ sách, cập nhật; chỉ mục việc được giao ghi là chưa có trợ lý. Tìm Claude Code ở thêm các chỗ cài bằng winget, npm và bản cài cũ. Bàn không có trợ lý vẫn được máy chủ đưa bản mới qua hộp thư (theo số bản Bàn Việc tự kể). Bàn Việc bản 16. 181 kiểm thử. |
| 16/11/2026 | #97 | Chốt ngày: việc đặt tên tài liệu có quỹ gọi AI riêng (600 lần một ngày), sau 19 giờ thứ hai đến thứ bảy máy làm tám file một lượt tới khi hết hàng chờ rồi ghi một lần chốt; báo cáo sáng nói mỗi bàn hôm qua đẩy bao nhiêu file, xếp vào đâu, file nào không đọc được. Thêm sáu mục (Phiếu thu chi, Công văn, Danh sách, Chấm công, Bảng lương, Hồ sơ nhân sự); ba mục sau cùng giữ riêng. Sửa là nhớ: người điều hành bấm Xếp lại ở thẻ Tài liệu, máy giữ làm mẫu và dặn đầu não theo mẫu cho tài liệu cùng kiểu. Sửa một chỗ hở: file trong thư mục Ke-toan của kế toán trước đây vẫn vào sổ mục lục và tới đầu não; giờ thì không. Hết quỹ gọi AI không còn làm file bị ghi nhầm là không đọc được. 180 kiểm thử. |
| 16/11/2026 | #96 | Đầu não trên máy chủ ghim model `claude-opus-5-5` cho mọi lần gọi Claude (trước đó chạy theo mặc định của tài khoản, đang là Fable 5.2). Đổi bằng khoá `model` trong `cau-hinh.json`. |
| 16/11/2026 | #95 | Tìm ra vì sao máy thử không thấy thư mục Chung: Syncthing ở đó ghi đường dẫn thư mục Chung chỉ là "Chung", Bàn Việc tìm dưới chỗ của mình thay vì dưới chỗ Syncthing chạy. Bàn Việc giờ tính đường dẫn kiểu đó từ chỗ Syncthing đang chạy. Ô thả giấy tờ: thả cả thư mục thì gửi mọi file bên trong; file bị từ chối thì ghi đúng lý do cạnh tên (rỗng, quá 300 MB, không đọc được); quá 100 file một lần thì nói rõ còn bao nhiêu file chưa gửi thay vì lặng lẽ bỏ. Bàn Việc bản 15. 176 kiểm thử. |
| 16/11/2026 | #94 | Thử thật trên Windows bằng file BanViec.exe đã đóng gói, trong một thư mục tạm: bản cũ đang chạy, bấm file bản mới ở chỗ khác thì nó tự thay bản đã cài và chạy lên; đặt một bản mới hơn vào hộp thư thì Bàn Việc báo có bản mới, một lần gọi cập nhật là tự thay rồi chạy lại. 13 trên 13 bước đạt. Tờ dùng hằng ngày nói thêm về màn hình cập nhật. |
| 16/11/2026 | #93 | Cập nhật Bàn Việc là một lần bấm và bắt buộc: có bản mới thì trang che màn hình bằng nút Cập nhật, mọi thao tác khác bị từ chối cho tới khi cập nhật; bấm xong Bàn Việc tự thay, chạy lại, trang tự tải lại, không phải đăng nhập lại. Không ai mở cửa sổ thì tự thay ngầm. File BanViec.exe tải về bấm chạy ở đâu cũng tự thay bản đã cài. Bàn chưa thấy thư mục Chung thì nhận bản mới qua hộp thư ngay. Bàn Việc bản 14. 174 kiểm thử. |
| 16/11/2026 | #92 | Bàn kế toán không còn trắng trơn khi máy chưa thấy thư mục Chung: toà Sổ Sách đặt mẫu sổ và tờ hướng dẫn vào hộp thư của chính bàn kế toán, Bàn Việc lấy ở đó. Tài khoản kế toán mở ra là vào thẳng bảng Việc của bàn; mục tiền qua ngân hàng luôn hiện, chưa có khoản thì nói rõ vì sao. Bàn Việc bản 13. 171 kiểm thử. |
| 16/11/2026 | #91 | Bàn Việc tự cập nhật được cả khi máy chưa thấy thư mục Chung: bàn nào trực mà chạy bản cũ quá mười lăm phút thì máy chủ đặt bản mới vào hộp thư của chính bàn đó, Bàn Việc tự thay (không lùi bản, kiểm cỡ và mã băm). Bàn Việc tìm thư mục Chung ở nhiều chỗ hơn (thư mục riêng của người dùng, nhiều kiểu cài Syncthing), có ô dán đường dẫn ở thẻ Máy này khi vẫn không thấy, và tự kể tình trạng về máy chủ (`may-nay.json`) để người điều hành được báo. Bàn Việc bản 12. 170 kiểm thử. Nguyên nhân máy thử DESKTOP-E4RP7DM không thấy thư mục Chung chưa rõ: Syncthing của máy chủ báo máy đó đã nhận đủ thư mục; chờ lời kể của bản 12 từ máy đó. |
| 16/11/2026 | #90 | Toà Tài Liệu Drive: mỗi đêm 21:30 kéo một thư mục Google Drive của công ty về `Luu-tru\_Drive` thành file Word, Excel thật (Docs, Sheets chỉ là đường link). Một chiều, chỉ đọc: file bị xoá trên Drive vẫn còn ở kho, bản bị sửa được giữ trong `Luu-tru\_Drive-cu\<ngày>`. Lần đăng nhập riêng chỉ xin quyền đọc, vì lần đăng nhập sao lưu chỉ thấy file do chính nó tạo. Người điều hành đăng nhập và chọn thư mục ngay trên toà. Thư mục kéo về không vào mục lục. 167 kiểm thử với rclone giả; chưa chạy với Google thật: chờ người điều hành đăng nhập. |
| 16/11/2026 | #89 | Két tiền mặt nối với ngân hàng: file mẫu và tờ hướng dẫn sổ quỹ có thêm hai loại khoản "Rút ngân hàng", "Nộp ngân hàng"; toà Ngân Hàng so tổng rút, nộp tiền mặt theo ngân hàng với sổ quỹ từng tháng (sổ thiếu quá hai ngày hoặc ghi dư thì báo). Kiểm két: người điều hành gõ số tiền đếm được ở nút "Ghi kiểm két", máy so với tồn quỹ trong sổ tới hết ngày đếm; sổ kiểm két chỉ thêm. Khuôn phòng ban nhận lệnh có câu hỏi (một giá trị người điều hành gõ). Bản quy trình sổ quỹ đã cài mà công ty chưa sửa thì tự được thay bằng bản gốc mới. 165 kiểm thử. |
| 16/11/2026 | #88 | Tiền qua ngân hàng do máy ghi: toà Ngân Hàng hỏi SePay (chỉ đọc, chỉ khi người điều hành đã tự đặt khoá vào `sepay.khoa` ngoài kho) và chép từng khoản vào kho chỉ thêm `Luu-tru\_Ke-toan\_ngan-hang`. Mỗi khoản xuống bàn kế toán thành một file; kế toán chọn loại và ghi chú trong thẻ Việc của bàn, lời giải trình tự về máy chủ, sửa là thêm dòng. Máy canh ba điều: quá hai ngày chưa giải trình, khoản ghi là việc riêng, số dư không nối liền. Thẻ chỉ có số đếm; người điều hành xem từng khoản ở trang `bien-dong.html` trên máy chủ. Kiểm thử với cổng ngân hàng giả: 161 kiểm thử. Chưa nối ngân hàng thật: chờ người điều hành đặt khoá. |
| 16/11/2026 | #87 | Tài khoản kế toán dùng lại đúng giao diện Bàn Việc (văn phòng 3D, cục nam châm, đường bay của file) thay cho màn hình trắng: cột việc có bảng Sổ sách với dải bảy ngày và bảng Việc của bàn; Bàn Việc tự tìm thư mục Chung nằm cạnh thư mục làm việc khi không đọc được cấu hình Syncthing, và bỏ chỗ ghi cũ không còn đồng bộ |
| 16/11/2026 | #86 | Bộ đọc sổ quỹ đứng vững trước file lạ: ô có giá trị không phải số tiền, file hỏng hay file cài bẫy chỉ thành một dòng báo, không làm phòng Sổ Sách dừng; đã mở sổ mẫu bằng LibreOffice, tính lại và lưu, kết quả kiểm khớp từng dòng |
| 16/11/2026 | #85 | Quy trình sổ quỹ chạy thử cho kế toán nội bộ: tờ hướng dẫn và file mẫu là kỹ năng chung của công ty (lương, ứng lương, chi hoạt động, thu); Bàn Việc kế toán tạo sổ tháng từ mẫu và bày tờ hướng dẫn; máy chủ tự kiểm sổ bằng mã mỗi khi file về, trợ lý nhận xét thêm theo đúng tờ hướng dẫn, kết quả chỉ người điều hành xem |
| 16/11/2026 | #84 | Sổ sách kế toán là của công ty: mỗi file về tới máy chủ được chép ngay một bản vào `Luu-tru\_Ke-toan`, xếp theo ngày, chỉ thêm; người dùng xoá hay sửa trên máy mình thì bản đã giữ vẫn còn |
| 16/11/2026 | #83 | Bỏ sổ thu chi trong Bàn Việc. Tài khoản kế toán mở ra màn hình bỏ sổ sách: kế toán làm số liệu bằng công cụ quen dùng, cuối ngày thả file vào hoặc lưu thẳng vào thư mục `Ke-toan`, máy tự đồng bộ về máy chủ; toà Sổ Sách đếm file đã nhận hôm nay và mở thư mục đó |
| 16/11/2026 | #82 | Hai loại tài khoản Bàn Việc, chọn lúc cấp trên máy chủ: văn phòng mở ra bàn làm việc, kế toán mở ra màn hình Sổ thu chi riêng, rộng cả cửa sổ |
| 15/11/2026 | #81 | Mật khẩu Bàn Việc do máy chủ sinh ngẫu nhiên và chỉ là mật khẩu tạm: lần đầu mở, người dùng buộc phải đặt tên của mình và mật khẩu mới; danh sách tài khoản ghi bàn nào ghép với máy nào và người dùng là ai |
| 15/11/2026 | #80 | Sổ thu chi đơn giản trong Bàn Việc: khoản thu, khoản chi, hai quỹ có số dư luỹ kế, công nợ, báo sai, xuất Excel; trên máy chủ có toà Sổ Quỹ chỉ đọc các con số tổng |
| 15/11/2026 | #79 | Bàn Việc phải đăng nhập mới vào được: người điều hành đặt mật khẩu cho từng bàn ở thẻ Quản lý, máy nhân viên chỉ nhận muối và mã băm; chưa đăng nhập thì trang không nhận được việc, file hay nhật ký nào |
| 15/11/2026 | #78 | Các bàn tự rút kinh nghiệm: kết quả bị trả lại kèm góp ý (người điều hành bấm Làm lại kèm góp ý, hoặc quản lý soát bước thấy chưa đạt) thì bàn đó nhớ lại, lần sau giao việc cho đúng bàn đó, đúng vai đó, trung tâm dặn trước |
| 15/11/2026 | #76 – #77 | Thẻ Cloud ghi đúng bước đăng nhập; không nhắc đội máy chủ "chưa gửi file nào về kho" |
| 15/11/2026 | #75 | Chỗ đăng nhập Google Drive ngay trên trang: bấm toà Cloud, trình duyệt trên máy host mở trang đăng nhập của Google, xong thì sao lưu lên Drive |
| 15/11/2026 | #73 – #74 | Sơ đồ công ty ở đáy văn phòng sống hơn: rê chuột tới thì hình nhô lên, toả sáng, người ngẩng mặt chào, kệ hồ sơ và đám mây cử động, linh vật AI nhún nhảy, và chỗ của người đó trong văn phòng 3D gợn sóng |
| 15/11/2026 | #72 | Việc tự giao khi có tài liệu mới: nhân viên đưa file vào, đầu não đặt tên và xếp mục, quy tắc đúng mục thì đội máy chủ tự nhận việc kèm bản chép |
| 15/11/2026 | #71 | Đo tốc độ khung hình của trang trên máy host: mỗi khung 7 ms ở giữa, 11,7 ms ở mức 95% (khung 975×522, chuyển động bật). Đo bằng cách tự đẩy từng khung trong khung trình duyệt đang ẩn, chưa đo trên màn hình thật |
| 15/11/2026 | #70 | Giao Liên, Thủ Kho, Thư Ký thành phòng ban mô-đun trong `thienkhu/phong/`; `server.py` gọn đi hơn một trăm dòng |
| 15/11/2026 | #69 | Kế hoạch xong thì có báo cáo cuối trong `Bao-cao\Ke-hoach-<mã>.md`: mục tiêu, ai làm bước nào, kết quả từng bước |
| 15/11/2026 | #67 – #68 | Nhiều trợ lý chung một thư mục ghi cùng một khối quy tắc, hết ghi đè lẫn nhau (trước đó hơn hai vạn lần ghi một ngày); nhật ký bỏ file hệ thống tự ghi; dựng lại Word, Excel thì thay bản chưa ai sửa |
| 15/11/2026 | #66 | Kỹ năng GSAP và gỡ lỗi cho phiên làm mã trong repo |
| 15/11/2026 | #65 | Phòng Marketing: vai `marketing` trong đội máy chủ, 21 kỹ năng riêng của đội |
| 15/11/2026 | #58 – #64 | Dựng lại toàn bộ giao diện và chuyển động của trang máy chủ và phần mềm máy nhân viên; đổi tên phần mềm máy nhân viên thành Bàn Việc |
| 15/11/2026 | #57 | Xếp bản sao tài liệu của nhân viên vào `Luu-tru` theo mục |
| 15/11/2026 | #54 – #56 | Đội máy chủ: mỗi vai một trợ lý chạy ngay trên máy chủ |
| 14–15/11/2026 | #42 – #45, #52 – #53 | Sổ tài liệu đọc file Office, PDF, ảnh chụp và bản scan |
| 14/11/2026 | #46 – #51 | Quản lý xem bằng chứng, sổ tay công ty, tiền lệ; tự sửa việc giao nhầm người |
| 14/11/2026 | #38 – #41 | Quản lý nhận việc mặc định, chuyển việc kẹt; kịch bản chạy thử toàn hệ thống bằng Claude thật |
| 14/11/2026 | #36 – #37 | Việc định kỳ, trần gọi AI theo ngày, đội hình trong một file Markdown |
| 14/11/2026 | #33 – #35 | Quản lý thường trực theo điều lệ, soát kết quả; tự gộp khi kiểm thử đạt; Bàn Việc tự cập nhật |
| 14/11/2026 | #31 – #32 | Lấy tài liệu bằng một câu; văn phòng 3D và bàn làm việc trên máy nhân viên |
| 14/11/2026 | #30 | Đầu não lập kế hoạch cho việc lớn: chia tối đa 8 bước cho từng người, từng vai; mã kiểm kế hoạch; chủ duyệt rồi trung tâm mới giao, lần lượt, kèm kết quả bước trước |
| 14/11/2026 | #29 | Quy tắc công ty cấp máy: trợ lý cá nhân mở ở bất kỳ đâu trên máy cũng đọc trước |
| 13/11/2026 | #28 | Vai: nhiều tác nhân trên một máy, mỗi tác nhân một vai; vào ca tự nạp vai và đúng kỹ năng của vai, thiếu thì không chạy; chỉ nhận việc của vai; làm trong khuôn |
| 13/11/2026 | #27 | Bàn Việc tự cài: tự tìm thư mục làm việc, tự chạy khi bật máy, từ chối chạy trên máy chủ |
| 13/11/2026 | #26 | Trang dùng hằng ngày cho nhân viên; người trong văn phòng 3D không đi xuyên vách |
| 13/11/2026 | #25 | Bàn Việc thành `BanViec.exe` bấm đúp là chạy, không cần Python. Đã thử với Claude thật trên máy host: nhận việc, làm xong sau 6 giây, dựng file Word |
| 13/11/2026 | #24 | Bộ tài liệu PRD, ARCHITECTURE, DESIGN, RULES, TASKS, PROGRESS |
| 13/11/2026 | #23 | Tải kỹ năng lên ngay trên trang |
| 13/11/2026 | #22 | Văn phòng sống động hơn: người gõ phím có bóng ba chấm, người đi lại cầm hồ sơ; phần dưới trang viết bằng lời thường |
| 13/11/2026 | #21 | Phần giữa trang gọn lại: dải số đo mỏng, ba thẻ việc cạnh nhau |
| 13/11/2026 | #20 | Giao diện v3: văn phòng sáng nhìn từ trên xuống, người và đồ đạc có chi tiết, bóng đổ |
| 13/11/2026 | #19 | Giao diện v2 (bảng lệnh Ctrl K, dòng kết quả); phòng ban là mô-đun (Kế Toán, Tay Máy) |
| 13/11/2026 | #18 | Tay Máy dùng agent-desktop, chỉ đọc mặc định |
| 13/11/2026 | #17 | Kỹ năng: riêng từng người, chủ đưa sang phần chung |
| 13/11/2026 | #16 | Nối hệ thống kế toán (canh sống chết); AI Lab giao việc theo dự án |
| 11–12/11/2026 | #1 – #15 | Trang 3D, hộp thư, Bàn Việc có hàng rào cứng, Word và Excel từ kết quả của Claude, tự cập nhật từ `main`, đổi tên thành Bảo Long Scrap, kiến trúc đích |

Đã kiểm với Claude thật: trung tâm giao Việc, Bàn Việc nhận, Claude làm, kết quả về, trên cùng một máy.

## Còn lỗi hoặc còn thiếu

- **Chưa có bản sao lưu nào.** Đã cài rclone, chưa có nơi nhận. Đây là rủi ro lớn nhất.
- **Vòng giao việc chưa thử trên hai máy.**
- **Kế toán mới canh sống chết**; đếm việc chờ cần khoá đọc.
- Danh sách đầy đủ: mục 15 "Điểm yếu đã biết" của `KIEN-TRUC.md`.

## Bước tiếp theo

1. Chủ làm các việc trong mục "Đang chờ chủ" của `TASKS.md`, trước hết là sao lưu.
2. Chép `BanViec.exe` sang máy làm việc của chủ, bấm đúp, rồi thử vòng giao việc giữa hai máy.
3. Cho trang vẽ Giao Liên, Thủ Kho, Thư Ký từ dữ liệu phòng ban, và đưa vòng lặp của chúng về vòng lặp chung.
