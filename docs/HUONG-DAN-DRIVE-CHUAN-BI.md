# Chuẩn bị thư mục Drive cho nhân sự

Người điều hành chỉ ghi tên bàn và Gmail của nhân sự vào bảng điều khiển. Phần còn lại hệ thống tự làm.

| Ai | Làm gì | Khi nào |
|---|---|---|
| Người điều hành | Ghi một dòng: tên bàn, Gmail, họ và tên | Khi có nhân sự mới |
| Người điều hành | Xoá Gmail ở trang Nhân sự (hay xoá cả dòng), ghi một dòng ở trang Thu hồi: tên bàn, Gmail đã cấp, gõ lại Gmail; giữ dòng Thu hồi, không xoá. Script bản 6 tự chặn, cho mọi dòng, Gmail chuẩn theo họ và tên đang ở dòng lúc script thấy Gmail người nghỉ ở cột B, nếu mọi lần script thấy Gmail đó ở cột B, dòng đều có họ và tên ra được Gmail chuẩn; từng thấy Gmail đó ở dòng chưa có họ và tên như vậy, hay chưa từng thấy, thì bảng thôi tự điền mọi dòng (chiều đóng, mục "Thu hồi ở bản 6") | Khi nhân sự nghỉ việc |
| Script trong tài khoản mẹ (`cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs`) | Tạo thư mục bàn và ba ngăn còn thiếu, tắt chia sẻ lại, cấp quyền Người chỉnh sửa cho đúng Gmail trên đúng thư mục bàn; từ bản 6 tự điền Gmail theo họ và tên và ghi mã thư mục bàn có sẵn; thu hồi theo trang Thu hồi; ghi kết quả vào bảng | Tự chạy 10 phút một lần |
| Nhân sự | Thêm lối tắt từ email Google gửi, đăng nhập Drive for desktop | Một lần, lúc bắt đầu |
| Máy chủ | Đọc bảng, tự kéo các bàn đã sẵn sàng, chỉ đọc | Theo lịch kéo Drive |

## Bảng điều khiển

Google Sheet `Bảo Long - Thư mục nhân sự (quản trị)` trong Drive của `baolongscrap@gmail.com`
(mã `11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug`). Bảng chỉ để riêng tài khoản mẹ: bảng bị chia sẻ cho người khác hay bằng
đường liên kết thì script không làm gì.

Trang **Nhân sự**:

| Cột | Ai ghi | Ý nghĩa |
|---|---|---|
| Bàn | Người điều hành | Tên thư mục bàn trong `01_LamViec_NhanSu` |
| Gmail nhân sự | Người điều hành | Gmail được cấp quyền Người chỉnh sửa trên thư mục bàn. Để trống thì chỉ tạo thư mục |
| Mã thư mục bàn | Script | Tự điền khi tạo bàn mới. Bàn có sẵn thì script đối chiếu mã; từ bản 6, ô trống mà thư mục bàn đã có thì script ghi mã |
| Trạng thái, Lúc kiểm | Script | Kết quả lượt chạy gần nhất |
| Dấu (máy dùng) | Script | Cột ẩn, không sửa |
| Họ và tên (cột G) | Người điều hành | Họ và tên thật của nhân sự. Máy chủ tính ra Gmail chuẩn của bàn và gửi cho Bàn Việc của đúng bàn đó; script bản 6 dùng để tự điền cột B (mục "Script bản 6" dưới đây) |

**Họ và tên và Gmail chuẩn (từ Bàn Việc 65).** Mỗi bàn dùng một Gmail dạng `bls.<họ và tên>@gmail.com`: họ và tên viết liền,
không dấu, chữ thường, `đ` thành `d`. Ví dụ Võ Ngọc Cường dùng `bls.vongoccuong@gmail.com`. Cách làm với bảng đang chạy script bản 5:

1. Ở trang Nhân sự, gõ tiêu đề `Họ và tên` vào ô **G1** (một lần). Script bản 5 chỉ đọc sáu cột đầu nên vẫn chạy như cũ.
2. Mỗi dòng bàn, gõ họ và tên của nhân sự vào cột G.
3. Chỉ gõ Gmail chuẩn đó vào cột B (Gmail nhân sự) **sau khi nhân sự báo đã tạo xong Gmail** (Bàn Việc chỉ cho họ cách tạo). Thư mục bàn
   chỉ chia sẻ cho đúng Gmail ghi ở cột này.

Làm xong bước 1 và 2 cho mọi dòng trước khi dán bản 6. Lượt bản 6 nào thấy một Gmail ở cột B của dòng chưa có họ và tên ra được Gmail chuẩn
(kể cả khi G1 chưa đúng tiêu đề `Họ và tên`, hay các lượt đầu bản 6 khi chưa nhập họ và tên) thì script ghi nhớ điều đó mãi: khi người dùng
Gmail đó nghỉ việc, dòng Thu hồi của Gmail đó là "chưa rõ người giữ" và bảng thôi tự điền mọi dòng (chiều đóng, mục "Thu hồi ở bản 6"). Như
vậy an toàn, nhưng bảng phải chuyển sang gõ Gmail tay.

Bảng chạy script bản 6 thì bước 1 script tự làm (khi cả cột G trống) và bước 3 script tự điền Gmail chuẩn sau thời gian chờ (mục
"Script bản 6" dưới đây). Hai đoạn ngay dưới nói về bảng bản 5.

Sau khi gõ Gmail vào cột B, script bản 5 có việc cấp quyền cho dòng đó nên trạng thái rời `ĐỦ`: thành `ĐÃ NHẬN` (chờ khoảng 10 phút
rồi cấp, tổng cộng khoảng 10-20 phút khi tự động đang bật), `CHỜ (tự động đang tắt)` hay `CHỜ DUYỆT PHIÊN BẢN` (tới khi bật tự động và
duyệt). Máy chủ chỉ kéo dòng `ĐỦ` hay `ĐÃ LÀM`, nên trong lúc đó bàn tạm vắng khỏi máy chủ: thẻ Tài khoản Google của bàn và thẻ Chuẩn bị máy
làm việc trên Bàn Việc tạm ẩn, cấp quyền xong (`ĐÃ LÀM`) thì hiện lại. Gõ một Gmail chưa có thật thì Google từ chối cấp quyền, dòng thành
`LỖI` và máy chủ thôi kéo bàn đó cho tới khi sửa ô Gmail.

Bàn nào thấy thẻ Gmail ngay: chỉ bàn có dòng `ĐỦ` hay `ĐÃ LÀM` có mã thư mục bàn và nằm trong trần `drive_chi_ban` của máy chủ. Trần hiện
hành: CHƯA XÁC MINH (bằng chứng gần nhất: chỉ Cuong). Dòng chưa có mã thư mục bàn (ví dụ bàn chính của sếp) chưa thấy thẻ: phải chờ Apps Script bản 6
ghi mã (PR-2) và chờ người điều hành mở trần cho bàn đó (đổi `drive_chi_ban` là việc của người điều hành, máy không tự làm).

Máy chủ đọc cột theo tiêu đề `Họ và tên`, mỗi lần đọc bảng. Chưa có cột hay ô trống thì Bàn Việc báo "Quản trị chưa nhập họ và tên cho bàn
này", trang điều hành báo ở mục Tài khoản Bàn Việc. Họ và tên quá ngắn để ra Gmail (dưới ba chữ cái sau khi bỏ dấu) hay quá dài thì cả hai
báo chưa tạo được Gmail chuẩn. Họ và tên chỉ đi tới đúng bàn đó; không nằm trong sổ, nhật ký hay trạng thái chung của máy chủ.
Máy chủ đọc bảng ngay ở lượt kiểm đầu sau khi khởi động (không chờ giờ kéo Drive; hỏng thì thử lại mỗi phút), nên sau khi máy chủ khởi động
lại, hai trang không báo nhầm "chưa có họ và tên" trong lúc chờ lượt kéo.

Cột B có Gmail khác dạng `bls.<họ và tên>@gmail.com` (người điều hành gõ tay) thì Bàn Việc **vẫn hiện Gmail chuẩn theo họ và tên**, vì máy
chủ không chuyển Gmail gõ tay. Người điều hành tự báo nhân sự Gmail thật của bàn.

Câu "thường dưới một giờ; lâu hơn thì báo người điều hành" trên Bàn Việc chỉ đúng khi bảng chạy script bản 6 tự điền Gmail. Với bản 5, thời
gian tuỳ lúc người điều hành gõ Gmail vào cột B.

Trang **Thu hồi** (khi nhân sự nghỉ việc):

| Cột | Ai ghi | Ý nghĩa |
|---|---|---|
| Bàn | Người điều hành | Đúng tên thư mục bàn người đó làm |
| Gmail thu hồi | Người điều hành | Gmail cần gỡ quyền |
| Gõ lại Gmail để xác nhận | Người điều hành | Gõ lại đúng Gmail đó. Sai hay để trống thì script không làm gì |
| Trạng thái, Lúc kiểm, Dấu (máy dùng) | Script | Như trang Nhân sự |

Trang **Cài đặt**: `Tự động thực hiện` (dấu kiểm, mặc định tắt), `Chờ trước khi làm (phút)` (mặc định 10), và `Duyệt phiên bản script`
(ô B3). Các ô này dùng chung cho trang Nhân sự và trang Thu hồi.

**Duyệt phiên bản (B3).** Mỗi bản script mang một số phiên bản (bản trong repo là 7; tài khoản mẹ chạy bản cũ cho tới khi bản 7 được dán lên, xem mục "Script bản 7"). Ô B3 chưa ghi đúng số đó thì script **không ghi gì lên Drive**,
kể cả khi `Tự động thực hiện` đang bật: mọi dòng chỉ chạy thử, ô C3 ghi đúng từng việc bản này sẽ làm trên Drive. Người điều hành đọc C3, đồng ý
thì gõ số phiên bản vào B3. Triển khai bản mới (số mới) thì B3 cũ không còn khớp: script lại dừng ghi cho tới khi được duyệt. Nhờ vậy vừa
triển khai xong, khi tự động đang bật, bản mới không tự đổi quyền Drive.

| Trạng thái | Nghĩa |
|---|---|
| `CHỜ DUYỆT PHIÊN BẢN 6 (chưa ghi gì lên Drive; duyệt ở trang Cài đặt, ô B3). Khi duyệt sẽ: …` | Bản script này chưa được duyệt, chỉ chạy thử |
| `CHỜ (tự động đang tắt). Khi bật sẽ: …` | Chỉ chạy thử, chưa ghi gì lên Drive |
| `ĐÃ NHẬN. Khoảng N phút nữa, nếu dòng này không đổi, sẽ: …` | Dòng mới hay vừa sửa. Sửa lại dòng trong lúc chờ thì đếm lại từ đầu; đây là lúc sửa Gmail gõ nhầm |
| `ĐÃ LÀM: …` | Vừa ghi lên Drive |
| `ĐỦ: …` | Đủ thư mục và quyền, không còn việc |
| `ĐANG CHÉP, CHƯA ĐỦ: …` | (Thu hồi) Đã gỡ quyền, chép chưa hết tệp trong một lượt; còn n tệp, lượt sau chép tiếp |
| `ĐÃ THU HỒI QUYỀN, CHÉP THIẾU: …` | (Thu hồi) Đã gỡ quyền, nhưng có tệp chép lỗi (ví dụ Google Biểu mẫu không chép được) hay bản chép khác nội dung tệp gốc; dòng nêu tên từng tệp. Tệp chép lỗi thì lượt sau chép lại; bản chép lệch nội dung cần người xem |
| `ĐÃ THU HỒI QUYỀN, CHƯA CHÉP ĐỦ (x/y tệp có bản chép đã xác minh nội dung). …` | (Thu hồi) Đứng trước một trạng thái chờ khác: quyền đã gỡ ở lượt trước, phần chép chưa đủ |
| `ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG: …` | (Thu hồi) Gmail không còn quyền trên bàn, mọi tệp họ còn sở hữu trong bàn lúc kiểm có bản chép đã so khớp nội dung với tệp gốc. Từ bản 6: giữ dòng, không xoá (trạng thái ghi "Giữ dòng này", xem mục Script bản 6) |
| `ĐÃ THU HỒI, ĐÃ CHÉP NHƯNG CHƯA XÁC MINH NỘI DUNG n TỆP: …` | (Thu hồi) Mọi tệp đã có bản chép, nhưng n tệp script không so được nội dung, hay mô tả của bản chép không do script ghi cho chính nó (dòng nêu tên và lý do). Không phải "đã chép đủ": mở so các tệp đó với tệp gốc trước khi coi là đã chép đủ. Lý do là mô tả không do script ghi thì chưa chắc có bản chép đúng của tệp đó: mở thư mục lưu xem có bản chép đúng không. Từ bản 6 vẫn giữ dòng, không xoá |
| `ĐÃ THU HỒI, KHÔNG CÓ TỆP CẦN CHÉP: …` | (Thu hồi) Gmail không còn quyền, và không sở hữu tệp nào còn trong bàn lúc kiểm. Từ bản 6: giữ dòng, không xoá (trạng thái ghi "Giữ dòng này", xem mục Script bản 6) |
| `ĐÃ LÀM, CHƯA KIỂM LẠI ĐƯỢC: …` | (Thu hồi) Đã làm nhưng lần đọc lại ngay sau đó hỏng; lượt sau kiểm lại |
| `LỖI: …` | Dòng này dừng, không ghi gì; các dòng khác vẫn chạy. Từ bản 6, lỗi Drive ở một dòng chỉ làm dòng đó lỗi; các dòng khác và trang Thu hồi vẫn chạy. Lỗi đọc quyền: `LỖI: không đọc được quyền của <x> trên Drive. Lời Google: …`; lỗi Drive khác và dòng Thu hồi: `LỖI: Không đọc được Drive cho dòng này: …. Lượt sau thử lại.` |
| `CHỜ: …`, `LỖI CHUNG: …` | Cả bảng dừng (bảng bị chia sẻ, chạy sai tài khoản, mất thư mục `01_LamViec_NhanSu`...) |

"Đã chép đủ" chỉ nói về tệp còn trong bàn lúc script kiểm. Mọi dòng Thu hồi luôn kèm hai câu: tệp gốc vẫn thuộc Gmail đó (họ vẫn mở, sửa hay xoá
được tệp gốc; công ty chỉ có bản chép), và tệp đã bị xoá hay chuyển khỏi bàn trước đó thì script không thấy (xem mục Lưu ý).

## Script làm gì

- **Có làm:** tạo `01_LamViec_NhanSu/<bàn>`, `1_DangLam`, `2_ChoDuyet`, `3_DaXong` khi còn thiếu. Tắt "người chỉnh sửa được chia sẻ lại" trên
  thư mục bàn và ba ngăn (thư mục mới tạo thì tắt ngay, trước khi cấp quyền), để nhân sự không tự thêm người ngoài vào bàn. Cấp quyền Người
  chỉnh sửa cho Gmail của bàn trên thư mục bàn; người đang là Người xem hay Người nhận xét được nâng lên. Google gửi thư mời cho nhân sự (kèm
  hướng dẫn thêm lối tắt khi dịch vụ Drive API nâng cao đã bật trong dự án).
- **Thu hồi (trang Thu hồi):** chỉ khi Gmail đã gõ lại đúng, không còn ở trang Nhân sự, và dòng không đổi trong thời gian chờ. Script gỡ quyền
  của Gmail đó trên đúng thư mục bàn của dòng, rồi chép các tệp trong bàn do Gmail đó sở hữu (không tính lối tắt, tệp trong Thùng rác) vào
  `01_LamViec_NhanSu/_LuuTru_NghiViec/<bàn> - <Gmail>`, giữ đường dẫn ngăn. Bản chép thuộc tài khoản mẹ; mô tả của bản chép ghi mã tệp gốc, mã của
  chính bản chép, giờ sửa tệp gốc và kết quả so nội dung (xem đoạn "Mô tả bản chép" dưới đây), nên chạy lại không chép trùng, và tệp gốc sửa sau khi chép thì được chép thêm bản mới. Tệp gốc giữ nguyên
  chỗ và chủ. Cùng cỡ không đủ để tính là đã chép; mỗi bản chép được so nội dung với tệp gốc theo loại tệp:

  | Loại tệp | Cách so | Kết quả |
  |---|---|---|
  | Tệp thường (Word, Excel, PDF, ảnh...) đến 50 MB | SHA-256 toàn bộ byte của tệp gốc và bản chép | khớp: đã xác minh; lệch: chép thiếu |
  | Google Trang tính đến 200.000 ô | SHA-256 tên trang, công thức (ô có công thức) và giá trị (ô còn lại) mọi ô | khớp: đã xác minh; lệch: chép thiếu |
  | Google Tài liệu, Trang trình bày, Bản vẽ và loại Google khác | Không so được: script chỉ có quyền Drive và Bảng tính, không có quyền đọc nội dung các loại này | chưa xác minh |
  | Tệp thường trên 50 MB, Trang tính trên 200.000 ô, đọc lỗi | Không so | chưa xác minh |

  Tệp "chưa xác minh" không bao giờ được tính vào "đã chép đủ". Muốn so được Google Tài liệu và Trang trình bày thì script cần thêm quyền đọc
  các loại đó (người điều hành duyệt lại quyền khi triển khai); hiện chưa thêm. Gmail còn quyền ở bàn khác thì chỉ báo; Gmail có quyền trên `01_LamViec_NhanSu`
  thì dừng (gỡ tay). Không đặt tên bàn là `_LuuTru_NghiViec`.

  **Mô tả bản chép.** Script ghi mô tả hai lần, cả hai lên bản vừa chép: ngay sau khi chép (`nội dung: đang kiểm`), rồi sau khi so. Dạng mô tả
  của bản 5:

  `Bản lưu của tệp <mã tệp gốc> (bản chép <mã bản chép>; cỡ gốc <N> byte; sửa lúc <giờ sửa tệp gốc>; nội dung: <kết quả so>; chủ cũ <Gmail>; chép ngày <ngày>).`

  Mã bản chép chỉ có sau khi chép, nên không ai ghi sẵn được lên tệp gốc. Script chỉ tin kết quả so khi mã nằm ở đúng chỗ `bản chép …`, ngay
  sau mã tệp gốc, và trùng hoàn toàn mã của chính tệp mang mô tả đó (gọi là mô tả mang dấu). Mô tả không mang đúng mã đó (dạng cũ của bản 4,
  không có đoạn `bản chép …`; mô tả sửa tay; mô tả do việc chép mang sang từ tệp gốc; mã đặt ở chỗ khác hay chỉ trùng một phần) không bao giờ
  được tính là đã xác minh. Với mô tả không mang dấu đó:

  - Khớp phiên bản tệp gốc đang có (cùng giờ sửa; mô tả không ghi giờ sửa thì cùng cỡ): script vẫn nhận tệp đó là bản chép, ghi tệp gốc là
    chưa xác minh với một lý do cố định, không chép lại, không đọc lại nội dung để so, không ghi lại mô tả. Lý do ghi trên ô Trạng thái luôn là
    `mô tả của tệp trong thư mục lưu không do script ghi cho chính tệp đó, script không khẳng định tệp đó là bản chép của tệp gốc này`; chữ
    khác trong mô tả đó (kể cả lý do trong ngoặc của `chưa xác minh (…)`) không lên ô Trạng thái. Mô tả ghi `lệch tệp gốc` thì vẫn là chép thiếu.
  - Không khớp phiên bản: như tệp gốc đã sửa sau lần chép trước, script chép thêm một bản mới mang dấu rồi so.
  - Tệp gốc đã có ít nhất một bản chép mang dấu thì mọi mô tả không mang dấu nói về tệp gốc đó bị bỏ qua: kết quả chỉ tính từ bản mang dấu.
  - Câu "còn N bản chép của tệp nay không còn trong bàn" chỉ đếm tệp gốc có bản chép mang dấu. Bản chép mang mô tả dạng cũ của bản 4 của một
    tệp đã xoá hay chuyển khỏi bàn không còn được nhắc trong câu đó.

  Nâng từ bản 4 lên bản 5: bản chép do bản 4 ghi mang mô tả dạng cũ (trên Drive thật có bản như vậy hay không: CHƯA XÁC MINH) theo cùng luật
  trên, nên dòng chưa xong sẽ ra chưa xác minh cho các tệp đó, không chép lại. Dòng đã có dấu xong từ bản 4 thì script không đọc lại Drive
  cho dòng đó (bản này chưa sửa chỗ đó). Quay lại bản 4 thì bản 4 vẫn tin `đã xác minh` trong mô tả như trước, chỗ hở này mở lại.

  Giới hạn còn lại: một tệp trong thư mục lưu mang mô tả không mang dấu nhận là bản lưu của một tệp gốc khác còn trong bàn thì tệp gốc đó ra
  chưa xác minh và không được chép, dù chưa có bản chép đúng nào của nó; script không xem tên, cỡ, loại hay nội dung của tệp đó ở lượt sau.
  Vì vậy dòng chưa xác minh với lý do trên nghĩa là chưa chắc có bản chép đúng: mở thư mục lưu xem trước khi coi là đã chép đủ. Mô tả mang dấu đúng
  mà tài khoản mẹ sửa tay thì script vẫn tin.

  CHƯA XÁC MINH trên Drive thật (mọi kết quả trên là của bộ kiểm trên Drive giả): việc chép có mang mô tả của tệp gốc sang bản chép hay không;
  sau khi chép chỉ tài khoản mẹ ghi được mô tả của bản chép (người nghỉ không sửa được bản chép); mô tả và mã bản chép đọc lại đúng nguyên văn
  đã ghi. Cách chặn ở trên chỉ đúng khi hai điều sau đúng.
- **Không làm:** xoá, đổi tên, chuyển chỗ; gỡ hay hạ quyền ngoài dòng Thu hồi đã xác nhận (bỏ Gmail khỏi trang Nhân sự không thu hồi quyền);
  đổi chia sẻ bằng đường liên kết; sửa tệp; đụng tới `02_BaoCao_DaDuyet`.
- **Dừng dòng trước khi ghi** khi:
  - Gmail sai dạng, trùng tài khoản mẹ, hay trùng với dòng khác;
  - tên bàn trùng dòng khác, có ký tự cấm, hay gần giống một thư mục có sẵn (ví dụ `Cường` cạnh `Cuong`); có tệp hay lối tắt trùng tên bàn;
  - mã thư mục bàn trong bảng không khớp, hay thư mục bàn đã đổi tên hoặc vào Thùng rác (script không tạo thư mục thay);
  - thư mục không thuộc tài khoản mẹ, hay đang chia sẻ bằng đường liên kết;
  - Gmail đã có quyền trên `01_LamViec_NhanSu`, thư mục cha, hay thư mục bàn khác;
  - ngăn trùng tên hay tên gần giống.

Bộ kiểm `node cong-cu/drive-chuan-bi/kiem-thu.js` (91 bài) chạy script trên Drive và Google Sheet giả lập, không gọi Google;
`tests/test_drive_chuan_bi.py` gọi bộ kiểm này. Drive giả từ chối mọi hàm nằm ngoài danh sách được dùng.

## Script bản 6: Gmail theo họ và tên

Bản 6 chỉ chạy sau khi được dán lên dự án Apps Script của tài khoản mẹ và người điều hành gõ `6` vào ô **Cài đặt!B3**. Việc này do Claude
chat làm sau khi PR gộp, không phải máy chủ hay Orca. Trước khi gõ 6, ô C3 ghi đúng từng việc bản 6 sẽ làm (kể cả việc tự điền lẫn việc cấp
quyền sau đó). Muốn bàn nào dùng Gmail khác dạng chuẩn thì gõ tay Gmail đó vào cột B **trước** khi gõ 6. Gmail nào đã có quyền Người
chỉnh sửa trên thư mục bàn (do bản 5 cấp hay chia sẻ tay) thì ngay lượt đầu bản 6 chạy, kể cả khi chưa gõ 6 hay tự động đang tắt, script ghi
"đã cấp cho <Gmail>" vào cột Dấu (đúng dạng như ô Gmail) mà không đổi gì trên Drive. Dòng có lỗi Gmail khác (Gmail trùng dòng khác, Gmail
có quyền ở bàn khác) hay lỗi tên, mã thư mục bàn thì lượt đó Dấu chưa ghi "đã cấp". Lỗi chủ thư mục, chia sẻ bằng đường liên kết hay ngăn
trùng tên thì Dấu vẫn có thể ghi (chỉ làm script chặn nhiều hơn). Khi người đó nghỉ việc, script
chặn được Gmail chuẩn theo họ và tên ở dòng nếu mọi lần script thấy Gmail đó ở cột B, dòng đều có họ và tên ra được Gmail chuẩn. Từng thấy
Gmail đó ở cột B của dòng chưa có họ và tên như vậy, hay chưa từng thấy, thì dòng Thu hồi của Gmail đó là "chưa rõ người giữ" và bảng thôi
tự điền mọi dòng (chiều đóng, mục "Thu hồi ở bản 6").

Trước khi gõ 6, xem thêm hai điều ở trang tính:

- C3 báo trang Thu hồi có dòng chưa rõ họ và tên người giữ Gmail (hay sổ người giữ không dùng được): khi đó bản 6 **không tự điền Gmail cho
  dòng nào** (chiều đóng, mục "Thu hồi ở bản 6"). Dòng cần cấp thì gõ Gmail tay.
- Cột Lúc kiểm của mọi dòng đã đổi sau lượt chạy. Lỗi đọc quyền Drive ở một dòng chỉ làm dòng đó lỗi (trạng thái nói lỗi, dòng đó không
  được điền, không được cấp); các dòng khác và trang Thu hồi vẫn chạy.

**Cột G.** Bản 6 tự ghi tiêu đề `Họ và tên` vào ô G1 khi sáu tiêu đề đầu đúng mẫu và **cả cột G đang trống** (lúc chạy `caiDat`, hay ở lượt
có tự động bật và B3 = 6). Không chuyển hay xoá dữ liệu. G1 có chữ khác (ví dụ "Ghi chú"), hay G1 trống mà cột G bên dưới có chữ: script
**không tự điền Gmail cho dòng nào**, coi mọi dòng như thiếu họ và tên, và ghi Lưu ý cùng dòng C3: `cột G không phải Họ và tên; …`. Sửa bằng
cách đổi G1 thành đúng `Họ và tên` hay để trống cả cột G.

**Quy tắc Gmail.** Gmail chuẩn = `bls.` + họ và tên viết liền, không dấu, chữ thường, `đ` thành `d`, chỉ giữ a-z và 0-9, + `@gmail.com`
(chỉ khi phần tên dài 3-26 chữ). Khi so Gmail, script bỏ mọi dấu chấm trước `@gmail.com` và không phân biệt hoa thường: `BLS.VoNgocCuong@gmail.com`
và `blsvongoccuong@gmail.com` là cùng Gmail chuẩn của Võ Ngọc Cường. Ô Gmail đã có chữ thì không bao giờ bị đổi.

**Tự điền và hai thời gian chờ.** Dòng có họ và tên ra được Gmail chuẩn, ô Gmail trống:

1. Dòng phải đứng yên đủ `Chờ trước khi làm` (mặc định 10 phút) thì script mới điền Gmail chuẩn vào cột B. Trạng thái ghi "Gmail tự điền theo
   họ và tên". Lượt điền không cấp quyền.
2. Điền xong thì dòng đã đổi, nên script chờ thêm một thời gian chờ nữa rồi mới cấp quyền Người chỉnh sửa. Xoá ô Gmail chỉ hoãn: script điền lại sau thời gian chờ. Muốn huỷ hẳn thì xoá ô Họ và tên của dòng đó hoặc gõ Gmail khác vào cột B.

Tổng cộng thường 20-40 phút khi tự động đang bật. Họ và tên đổi sau khi đã tự điền mà ô vẫn là Gmail cũ: script không cấp, Lưu ý "họ và tên
đã đổi sau khi tự điền; xoá ô Gmail để điền lại".

**Ghi mã.** Dòng có thư mục bàn đúng tên đã có sẵn mà ô mã trống (ví dụ bàn chính của sếp) được script ghi mã thư mục, qua cùng cổng (tự động bật, B3 = 6,
dòng đứng yên), kể cả khi thiếu họ và tên.

**Thiếu họ và tên.** Ô Họ và tên và ô Gmail đều trống: không tạo thư mục, không tạo ngăn, không chia sẻ (ghi mã và tắt chia sẻ lại vẫn làm).
Cấu trúc bàn đã đủ thì trạng thái vẫn `ĐỦ`/`ĐÃ LÀM` kèm đoạn Gmail "Thiếu họ và tên"; chưa đủ thì trạng thái `CHỜ HỌ VÀ TÊN: …`. Ô Gmail đã
gõ tay mà thiếu họ và tên thì làm như bản 5, kèm Lưu ý. Họ và tên không ra được Gmail chuẩn (quá ngắn, quá dài): Lưu ý "họ và tên không tạo
được Gmail chuẩn; gõ Gmail tay".

**Trùng họ và tên.** Hai dòng ra cùng Gmail chuẩn: chỉ dòng trên được tự điền; dòng dưới Lưu ý "trùng họ tên với dòng N, nhập Gmail tay".
Gmail chuẩn trùng một Gmail đã gõ ở dòng khác: cũng không tự điền.

Máy chủ cũng so trùng, nhưng chỉ so họ và tên (máy chủ không dùng Gmail ở cột B). Từ hai dòng trở lên, thuộc hai bàn khác nhau, có họ và tên
ra cùng một Gmail chuẩn thì máy chủ **không gửi Gmail chuẩn cho bàn nào** trong nhóm đó, kể cả bàn ở dòng trên. Máy chủ so mọi dòng của
trang Nhân sự, mọi trạng thái, kể cả ô Họ và tên có ký tự ẩn và dòng chưa có ô Bàn. Bàn Việc của các bàn đó không hiện Gmail chuẩn nào. Thẻ
Tài khoản Google (chỉ hiện khi dòng `ĐỦ` hay `ĐÃ LÀM`) báo "Họ và tên trên bảng nhân sự chưa tạo được Gmail chuẩn. Báo người điều hành.";
riêng bàn có ô Họ và tên lỗi (ký tự ẩn, xuống dòng) thì thẻ báo "Quản trị chưa nhập họ và tên cho bàn này." như trước. Mục Cần để ý của
phòng Tài Liệu Drive nêu các bàn trùng theo tên bàn, hay "dòng N" khi ô Bàn trống hoặc không phải tên bàn hợp lệ; mục này không ghi họ và
tên hay Gmail. Cách làm: gõ tay vào cột B (Gmail nhân sự) một Gmail riêng cho từng dòng trùng, kể cả dòng trên đã được script tự điền Gmail
chuẩn mà nhân sự chưa dùng, rồi báo từng nhân sự Gmail đó. Dòng trên mà trạng thái đã ghi Gmail chuẩn đó có quyền, trong khi nhân sự của
dòng không dùng Gmail này: gõ Gmail khác vào cột B chưa gỡ quyền đó (script chỉ gỡ quyền theo trang Thu hồi), nên ghi thêm Gmail chuẩn đó
vào trang Thu hồi (tên bàn, Gmail đó, gõ lại Gmail đó) để gỡ quyền, và giữ dòng Thu hồi, như đoạn Rủi ro chiếm tên. Bàn đang dùng Gmail từ
trước vẫn làm việc bình thường: báo nhân sự cứ dùng Gmail đang có. Lời báo trên Bàn Việc và mục Cần để ý còn hiện tới khi họ và tên trên
bảng hết trùng.

**CHỜ GMAIL và hạn 72 giờ.** Google không cho cấp quyền cho một Gmail đúng dạng chuẩn (thường vì nhân sự chưa tạo Gmail đó): đoạn Gmail ghi
`CHỜ GMAIL: …` kèm lời Google, lượt sau thử lại. Quá 72 giờ tính từ lần CHỜ GMAIL đầu thì thành `LỖI GMAIL: …` và script thôi tự thử tới khi
dòng đổi.

**Trạng thái của dòng đã đủ cấu trúc.** Dòng có thư mục bàn đủ ba ngăn, đúng mã, không còn việc tắt chia sẻ thì trạng thái **luôn bắt đầu bằng
`ĐỦ` hay `ĐÃ LÀM`**. Mọi việc về Gmail (thiếu họ và tên, tự điền, chờ cấp, CHỜ GMAIL, `LỖI GMAIL`, Lưu ý vàng) chỉ nằm trong đoạn `Gmail: …`
phía sau. Vì vậy `LỖI GMAIL`, kể cả khi Google từ chối một Gmail khác dạng chuẩn, **không làm máy chủ thôi kéo** bàn đã đủ. Lỗi về thư mục
(cấu trúc) vẫn đưa `LỖI` lên đầu như bản 5.

**Lưu ý vàng.** Ô Gmail khác dạng chuẩn: Lưu ý "Gmail không theo dạng bls.<họ và tên>@gmail.com"; script vẫn cấp quyền như bản 5.

**Thu hồi ở bản 6.** Quy trình nghỉ việc giữ như cũ, không thêm bước tay: xoá ô Gmail ở trang Nhân sự (hay xoá cả dòng), ghi một dòng ở
trang Thu hồi cho Gmail đã cấp, gõ lại Gmail đó, và giữ dòng Thu hồi. Script tự chặn phần còn lại. Với dòng có họ và tên và ô Gmail trống,
script **không tự điền** Gmail chuẩn X của dòng, và **không tự cấp** X khi X là Gmail tự điền chưa cấp, nếu gặp một trong các điều sau (xét
theo thứ tự):

1. Trang Thu hồi không đọc được (tiêu đề khác mẫu).
2. X có ở bất kỳ dòng nào của trang Thu hồi, mọi trạng thái.
3. X là Gmail chuẩn của **người giữ** một Gmail đang ở trang Thu hồi. Đoạn Gmail ghi
   `không tự điền: <X> là Gmail chuẩn của người giữ <Gmail thu hồi> đang ở trang Thu hồi; gõ Gmail tay nếu muốn cấp`.
4. Cột Dấu ghi dòng này đã từng cấp quyền mà nay ô Gmail trống (xoá sau khi cấp được coi là thu hồi). Đoạn Gmail in Gmail đã cấp đúng dạng như
   ô Gmail cũ, ví dụ `dòng này đã từng cấp quyền cho an.canhan@gmail.com`: chép nguyên dạng đó sang trang Thu hồi.
5. Trang Thu hồi có dòng chưa rõ họ và tên người giữ (chiều đóng, dưới đây). Đoạn Gmail ghi
   `không tự điền: trang Thu hồi dòng <n> có <Gmail> chưa rõ họ và tên người giữ; gõ Gmail tay`.
6. Trùng họ và tên với dòng khác (mục "Trùng họ và tên").

Gmail đã tự điền đang chờ cấp mà gặp điều 1, 3 hay 5 thì script không cấp, đoạn Gmail ghi `không cấp quyền: <X> là Gmail tự điền mà …; gõ
Gmail khác vào cột B nếu muốn cấp`.

Script chỉ coi là **rõ người giữ** một Gmail khi đã thấy Gmail đó ở ô Gmail (cột B) của một dòng có họ và tên ra được Gmail chuẩn, VÀ mọi
lần script thấy Gmail đó ở cột B (ở lượt này hay ghi trong sổ người giữ), dòng đều có họ và tên như vậy. Chỉ một lần thấy Gmail đó ở cột B
của dòng chưa có họ và tên ra được Gmail chuẩn (ô trống, họ và tên không ra được Gmail chuẩn, hay G1 không phải `Họ và tên`) là Gmail đó
không bao giờ rõ nữa, dù sau đó dòng có họ và tên nào: họ và tên nhập sau có thể là của người kế nhiệm. Gmail chỉ còn trong cột Dấu (đã cấp,
đã điền) ghép với họ và tên hiện tại của dòng thì chỉ làm script chặn thêm Gmail chuẩn đó, không bao giờ làm Gmail thành "rõ", vì dòng có thể
đã dùng lại cho người khác. Ví dụ Nguyễn Văn An dùng `an.canhan@gmail.com` ở bàn Cuong, và dòng đã có họ và tên Nguyễn Văn An từ lượt đầu bản
6 thấy Gmail đó ở cột B. Khi An nghỉ, người điều hành xoá ô Gmail (hay xoá cả dòng) và ghi dòng Thu hồi cho `an.canhan@gmail.com`. Từ đó
script không tự điền, không tự cấp `bls.nguyenvanan@gmail.com`, cả ở bàn cũ lẫn cho người mới cùng tên ở bàn khác. Nếu dòng chưa có họ và tên
khi script thấy `an.canhan@gmail.com` ở cột B thì dòng Thu hồi đó là chưa rõ người giữ: bảng đi chiều đóng thay vì chặn đúng Gmail chuẩn.

**Giới hạn.** Script coi họ và tên đang ở dòng lúc nó thấy Gmail ở cột B là họ và tên người giữ Gmail đó. Nếu mọi lần script thấy Gmail ở cột
B, dòng đều mang họ và tên của người khác, script không biết và cũng không đi chiều đóng. Ca điển hình: dòng Cuong đã có họ và tên Lê Văn Bình
(người kế nhiệm) từ trước lượt đầu bản 6, trong khi ô Gmail vẫn là `an.canhan@gmail.com` của An. Script ghi người giữ `an.canhan@gmail.com`
là Lê Văn Bình, nên khi An nghỉ, `bls.nguyenvanan@gmail.com` không bị chặn: người mới tên Nguyễn Văn An ở bàn khác vẫn được tự điền và cấp
Gmail đó. Hai ca hiếm cùng gốc (script chỉ nhớ những gì đã ghi được vào sổ người giữ): mọi lượt thấy Gmail ở dòng chưa có họ và tên đều không
ghi được sổ (lượt dừng vì lỗi chung, hay ghi sổ lỗi: C3 báo "Không ghi được sổ người giữ…"), rồi họ và tên người kế nhiệm được nhập khi Gmail còn ở cột B; hay sổ bị sửa hay xoá tay
khi Gmail còn ở cột B với họ và tên người kế nhiệm. Đây là lời nói thật về giới hạn, không phải bước làm thêm.

**Sổ người giữ (trang Cài đặt, ô A5:B5).** Để vẫn biết người giữ sau khi dòng Nhân sự bị xoá, mỗi lượt script ghi các cặp "Gmail → Gmail chuẩn
của người giữ" vào ô B5 trang Cài đặt; ô A5 ghi `Sổ người giữ Gmail (máy dùng, đừng sửa)`. Cạnh một Gmail, sổ có thể có dấu `"?"`: script
đã từng thấy Gmail đó ở cột B của dòng chưa có họ và tên ra được Gmail chuẩn, nên Gmail đó không bao giờ rõ người giữ. Sổ chỉ thêm, không tự
xoá cặp hay dấu `"?"` nào, và được ghi mỗi lượt kể cả khi tự động tắt hay chưa gõ 6, vì sổ chỉ làm script chặn nhiều hơn, không đổi Drive hay
ô Gmail. **Không sửa, không xoá hai ô này.**

- A5:B5 có chữ khác mẫu: script không ghi đè, coi sổ không dùng được và đi chiều đóng. Sổ đầy cũng vậy.
- Xoá ô B5 hay xoá trắng cả hai ô: script không phân biệt được với sổ mới, nên ghi lại từ cột B của trang Nhân sự hiện tại. Gmail không còn ở
  cột B của dòng nào thì mất cặp, nên dòng Thu hồi của Gmail đó thành chưa rõ người giữ và bảng đi chiều đóng (kể cả khi dòng cũ đã dùng lại
  cho người khác). Gmail còn ở cột B lúc xoá thì mất cả dấu `"?"` cũ: script ghi lại theo họ và tên đang ở dòng lúc đó (nếu đó là họ và tên
  người kế nhiệm thì là ca giới hạn ở đoạn **Giới hạn** trên).

**Chiều đóng.** Một dòng Thu hồi là "chưa rõ người giữ" khi Gmail của nó không rõ người giữ: script chưa từng thấy Gmail đó ở cột B của một
dòng có họ và tên ra được Gmail chuẩn (không có trong sổ, không có ở lượt này), hay đã từng thấy Gmail đó ở cột B của dòng chưa có họ và tên
như vậy (sổ có `"?"` cho Gmail đó). Ví dụ:

- dòng Nhân sự của Gmail đó bị xoá trước lượt đầu bản 6 thấy dòng đó có họ và tên;
- có lượt script thấy Gmail đó ở cột B khi dòng chưa có họ và tên ra được Gmail chuẩn (ô trống, họ và tên quá ngắn hay quá dài, G1 chưa đúng
  tiêu đề `Họ và tên`), kể cả khi sau đó nhập họ và tên (người kế nhiệm khi Gmail còn ở cột B, người mới khi dòng được dùng lại, hay đúng người
  dùng Gmail đó): chiều đóng **không tự hết**;
- người điều hành nhập lại họ và tên người cũ vào dòng cũ sau khi đã xoá ô Gmail: cũng là chiều đóng;
- Gmail chia sẻ tay cho người chưa từng có dòng Nhân sự.

Sổ không dùng được hay sổ đầy thì mọi dòng Thu hồi đều là chưa rõ.

Khi có ít nhất một dòng chưa rõ, hay trang Thu hồi không đọc được:

- script không tự điền Gmail cho dòng nào và không tự cấp Gmail tự điền chưa cấp;
- Gmail gõ tay vẫn được cấp như thường;
- dòng Thu hồi đó có Lưu ý `chưa rõ họ và tên người giữ Gmail này: script không tự điền Gmail cho dòng nào` (khi dòng còn được xét), và C3
  báo ở mọi lượt, nên thấy được trước khi gõ 6.

Chiều đóng không tự hết theo thời gian, cũng không hết khi nhập họ và tên (người mới hay người cũ) vào dòng cũ: đó không phải lối ra. **Lối ra
duy nhất:** gõ tay vào cột B của dòng cần cấp một Gmail **khác Gmail đã thu hồi**. Chỉ gõ
chính Gmail chuẩn `bls.<họ và tên>` của dòng khi nhân sự mới xác nhận chính họ đã tạo được Gmail đó; không thì gõ Gmail khác. Đừng gõ lại
Gmail đã thu hồi vào cột B (dù để dòng Thu hồi hết "chưa rõ"): đó là cấp lại quyền cho người đã nghỉ, và dòng Thu hồi đã xong không gỡ lại.

**Giữ mọi dòng Thu hồi, không xoá.** Từ bản 6 không trạng thái Thu hồi nào mời xoá dòng; trạng thái Thu hồi xong ghi "Giữ dòng này: từ bản 6
script dựa vào dòng Thu hồi để không tự điền lại Gmail này cho người mới trùng họ và tên." Xoá dòng Thu hồi thì mất chặn của dòng đó.

Kiểm Gmail thu hồi còn ở trang Nhân sự và kiểm trùng so theo dạng bỏ dấu chấm, nhưng Google có coi hai dạng là một khi gỡ quyền không thì
CHƯA XÁC MINH: ở trang Thu hồi, **gõ Gmail thu hồi đúng y như ô ở trang Nhân sự**.

**Lỗi đọc quyền ở một dòng.** Lỗi Drive khi script đọc quyền của một dòng chỉ làm dòng đó lỗi; các dòng khác và trang Thu hồi vẫn chạy, Lúc
kiểm của mọi dòng vẫn đổi.

- Dòng Nhân sự đủ cấu trúc: tiền tố vẫn `ĐỦ`/`ĐÃ LÀM`, đoạn Gmail ghi `LỖI GMAIL: không đọc được quyền của <x> trên Drive. Lời Google: …`;
  dòng đó không được điền, không được cấp.
- Dòng Nhân sự chưa đủ cấu trúc: `LỖI: không đọc được quyền của <x> trên Drive. Lời Google: …`; dòng đó không làm gì ở lượt này.
- Lỗi Drive khác ở một dòng, và dòng Thu hồi: `LỖI: Không đọc được Drive cho dòng này: …. Lượt sau thử lại.`; dòng Thu hồi đó không gỡ,
  không chép.

Google thật có báo lỗi khi đọc quyền của một Gmail chưa ai tạo không: CHƯA XÁC MINH. Nếu có, dòng đủ cấu trúc ra `LỖI GMAIL` như trên và chỉ
được tự điền sau khi nhân sự tạo Gmail, nên câu "thường dưới một giờ" của Bàn Việc khi đó không đúng; còn dòng bàn mới chưa có thư mục thì
thành `LỖI` và **chưa tạo thư mục** cho tới khi nhân sự tạo Gmail.

**Rủi ro chiếm tên.** Gmail chuẩn đoán trước được. Nếu người ngoài đăng ký trước `bls.<họ và tên>@gmail.com`, bản 6 tự điền rồi tự cấp quyền
Người chỉnh sửa trên thư mục bàn đó cho họ. Rủi ro này tăng ở bản 6 so với bản 5 (bản 5 chỉ cấp cho Gmail người điều hành gõ). Cách giảm:
quyền chỉ trên đúng thư mục bàn; hai thời gian chờ; trạng thái ghi rõ "Gmail tự điền theo họ và tên"; CHỜ GMAIL có hạn 72 giờ. Người điều
hành chỉ nhập họ và tên cho dòng mới khi nhân sự sẵn sàng tạo Gmail ngay. Google báo tên đã có người dùng (Gmail chuẩn bị người ngoài giữ)
thì gõ Gmail khác vào cột B và tự báo nhân sự; nếu trạng thái đã ghi Gmail chuẩn đó có quyền, sau khi gõ Gmail khác vào cột B thì ghi Gmail
chuẩn đó vào trang Thu hồi để gỡ quyền, và giữ dòng Thu hồi.

## Script bản 7: bàn tự đăng ký bằng Gmail bls.<tên>

Bản 7 giữ nguyên mọi việc của bản 6 và thêm hai việc cho máy nhân viên tự vào bàn, không ai phải gõ dòng mới. Cách dán, quyền Google sẽ hỏi
và cách triển khai trang ghi nằm trong `specs/036-b36-tu-vao-ban/dan-apps-script.md` (bước làm một lần, sau khi PR B36 được duyệt).

**Luồng.**
1. Nhân viên cài Bàn Việc và gõ Gmail công ty `bls.<tên>@gmail.com` ở màn hình nối máy.
2. Máy chủ kiểm lại Gmail và tự nối máy vào thư mục bàn `<tên>`, chỉ phần hộp thư. Máy chủ không nối khi bàn hay Gmail đã có, `01_LamViec_NhanSu` đã có thư mục `<tên>`, máy đã có bàn khác, hay quá 5 máy mỗi giờ hoặc 20 máy mỗi ngày.
3. Máy chủ mở **trang ghi** (ứng dụng web của script, `doGet`) trên trình duyệt của chính máy chủ, kèm tên bàn, Gmail và một mã xác minh. Sau 15 phút mà bảng nhân sự đọc lại vẫn chưa có dòng của bàn, máy chủ mở lại với đúng mã đó, tối đa 3 lần; hết lượt thì báo ở mục Cần để ý.
4. Trang ghi thêm dòng `[tên, , , , , , tên]` vào trang Nhân sự và cất mã. Trang không ghi gì lên Drive.
5. Các lượt định kỳ làm như mọi dòng của bản 6:
   - tự điền Gmail chuẩn `bls.<tên>@gmail.com`;
   - tạo thư mục bàn và ba ngăn;
   - chờ số phút ở B2, rồi cấp quyền Người chỉnh sửa cho Gmail đó.
6. Khi Gmail đã có quyền, lượt định kỳ ghi mã vào tệp **`ma-xac-minh.txt`** ngay trong thư mục bàn (`datMa_`), rồi đánh dấu đã đặt; mã giữ tới hết hạn 7 ngày.
7. Bàn Việc đọc tệp này qua Google Drive for desktop và báo mã cho máy chủ. Đúng mã thì máy chủ coi máy đó là của người giữ Gmail: bàn thành bàn thường, có thư mục Chung, vào phạm vi kéo Drive.

**Trang ghi chỉ ghi khi:**
- chạy bằng tài khoản mẹ, và người mở trang cũng là tài khoản mẹ;
- tên bàn đúng 3–26 ký tự `a-z0-9`;
- Gmail đúng `bls.<tên>@gmail.com`;
- mã đúng 32 chữ hex thường;
- Tự động thực hiện đang bật và B3 là 7;
- bảng là của riêng tài khoản mẹ, và G1 là "Họ và tên".

Trang không ghi khi bàn trùng (so tên bỏ dấu, không phân biệt hoa thường), hay Gmail trùng ô Gmail hoặc trùng Gmail chuẩn của họ tên ở một dòng có sẵn. Trang cũng không ghi khi thư mục nhân sự đã có thư mục hay tệp cùng tên: script chỉ tạo bàn mới, không chia sẻ thư mục có sẵn (lượt định kỳ ghi LỖI cho dòng tự đăng ký mà thư mục đã có từ trước). Ngoại lệ: chính dòng do trang ghi thêm trước đó (bàn và họ tên đều là `<tên>`, ô Gmail trống hay đúng Gmail đó). Với dòng này, mở lại cùng mã thì không đổi gì; mã còn hạn thì không bị thay; mã đã hết hạn thì trang cất mã mới (đăng ký lại sau khi mở khoá).

**Tệp mã xác minh.** Script chỉ tạo hay ghi đúng một tệp, `ma-xac-minh.txt`, trong thư mục bàn của tài khoản mẹ ngay dưới `01_LamViec_NhanSu`.
- Script chỉ ghi khi Gmail của dòng đã có quyền trên đúng thư mục đó.
- Tệp cùng tên do người khác giữ, hay nhiều tệp cùng tên: script không ghi đè, giữ mã và báo ở C3.
- Người khác ngoài tài khoản mẹ thấy được `01_LamViec_NhanSu`, người khác ngoài tài khoản mẹ và Gmail đó thấy được thư mục bàn hay tệp mã, hay có thư mục, tệp chia sẻ bằng đường liên kết: script không đặt mã, báo ở C3, không đổi chia sẻ. Ai đọc được mã thì chiếm được bàn.
- Dòng bàn bị xoá khỏi trang Nhân sự, hay mã quá 7 ngày, thì script bỏ mã đã cất.
- Tệp ở lại thư mục bàn sau khi máy chủ đã xác minh. Mã dùng một lần nên tệp không còn giá trị.

**Máy chủ.** Địa chỉ `/exec` của trang ghi đặt ở khoá `trang_ghi` của `drive_bang_nhan_su` trong `cau-hinh.json`; chủ tự đặt. Chưa có khoá này thì:
- máy mới vẫn được nối vào vùng hạn chế;
- mục Cần để ý nói rõ việc còn thiếu;
- máy bị gỡ sau 7 ngày nếu chưa xác minh.

Trình duyệt mặc định của máy chủ phải đang đăng nhập tài khoản mẹ, và trang ghi phải triển khai "Thực thi với tư cách: Tôi", "Ai có quyền truy cập: Chỉ mình tôi". Chọn quyền rộng hơn thì ai có địa chỉ cũng thêm được dòng.

**Chưa xác minh trên Google thật.** Bản 7 mới chạy trên Drive giả (`cong-cu/drive-chuan-bi/kiem-thu.js`, 96 bài).

## Hai phần quyền tách nhau

- **Máy chủ** đọc Drive bằng rclone với quyền `drive.readonly` (`docs/HUONG-DAN-DRIVE-TAI-LIEU.md`). Không đổi, không thêm quyền ghi.
- **Script** dùng quyền Drive và Sheets của Google Apps Script trong tài khoản mẹ, chạy bằng trình kích hoạt thời gian của Google. Trên máy chủ
  không có mã hay token nào của script. Thu hồi: tài khoản mẹ → myaccount.google.com → Bảo mật → kết nối với ứng dụng bên thứ ba →
  `Bảo Long - Thư mục nhân sự` → xoá quyền truy cập.

## Cài đặt (một lần)

Dự án Apps Script `Bảo Long - Thư mục nhân sự` (mã `1BjGBfMXr5bMPGVaEt8ZHLT0rXAWUWdY45eK_K_zoftE5Sstde_X_Utow`) trong tài khoản mẹ đã chứa
script. Google bắt buộc chủ tài khoản xác nhận hai việc:

1. Cho phép quyền script một lần: màn hình "Google chưa xác minh ứng dụng này" → Nâng cao → Đi tới dự án → Cho phép. Màn hình này hiện vì
   script là của riêng tài khoản mẹ, không nộp cho Google xác minh.
2. Tuỳ chọn: thêm dịch vụ Drive API nâng cao (đồng ý điều khoản API của Google) để thư mời kèm hướng dẫn thêm lối tắt. Không thêm thì Google
   vẫn gửi thư mời mặc định.

Sau đó chạy hàm `caiDat` một lần: tạo trang Nhân sự (dòng Cuong có sẵn mã thư mục), trang Cài đặt (tự động tắt), trang Thu hồi, một trình
kích hoạt 10 phút, rồi chạy thử. Bản script cũ đã cài thì trang Thu hồi tự có ở lượt chạy kế tiếp. Chạy lại `caiDat` không tạo trùng và giữ cài đặt đã đổi.

Đánh dấu `Tự động thực hiện` là quyết định của người điều hành: từ lúc đó script ghi lên Drive theo bảng. Ô không phải dấu kiểm (chữ "TRUE",
số 1...) vẫn tính là tắt. Ghi số phiên bản vào B3 cũng là quyết định của người điều hành, cho từng bản script: chỉ khi cả hai đều có, script
mới ghi lên Drive. Bản cũ đã cài thì dòng `Duyệt phiên bản script` tự thêm vào trang Cài đặt ở lượt chạy đầu của bản mới, ô B3 để trống.

## Nhân sự (một lần)

Từ Bàn Việc bản 63, Trạm (Bàn Việc, tệp `BanViec.exe`) tự chuẩn bị máy: tự tải và cài Google Drive for desktop, mở đăng nhập Google, mở
trang thư mục bàn, rồi báo "Sẵn sàng làm việc". Nhân sự chỉ làm ba việc:

1. **Tải Trạm** về máy: bấm đúp tệp cài `Cai-Ban-Viec.exe` người điều hành gửi (như `docs/HUONG-DAN-NHAN-VIEN.md`).
2. **Đăng nhập Trạm** bằng mật khẩu tạm người điều hành cấp, rồi đặt mật khẩu mới. Thẻ "Chuẩn bị máy làm việc" hiện ở màn Hôm nay và tự chạy.
3. **Đăng nhập Google một lần** bằng Gmail của bàn (`bls.<họ và tên>@gmail.com`, thẻ "Tài khoản Google của bàn" ghi sẵn), khi thẻ nhắc. Nhân sự tự gõ mật khẩu Gmail; Trạm không thấy, không giữ mật khẩu hay mã nào.

Những cú bấm Google và Windows không cho làm thay, thẻ nhắc từng cú một dòng:

- Hộp xin quyền của Windows khi cài Google Drive: xem dòng Nhà phát hành đã xác minh là **Google LLC** rồi bấm **Có**. Máy cần mật khẩu quản
  trị thì người có quyền quản trị máy bấm; Trạm không hỏi mật khẩu đó.
- Đăng nhập Google Drive for desktop: bấm **Đăng nhập bằng trình duyệt**, chọn Gmail của bàn, gõ mật khẩu, cho phép.
- Thêm lối tắt thư mục bàn: bấm **Mở trang thư mục bàn** trên thẻ, đăng nhập Gmail của bàn nếu được hỏi, rồi bấm tên thư mục ở đầu trang →
  Sắp xếp → **Thêm lối tắt** → Tất cả vị trí → Drive của tôi (đừng chọn thư mục bàn hay ngăn đang mở) → Thêm. Báo không có quyền
  thì đổi sang Gmail của bàn.

Bước thêm lối tắt còn do nhân sự bấm vì Trạm chưa có ứng dụng Google riêng để tự thêm (CHỜ ANH: cần một OAuth client của công ty; luồng này
không xin quyền Google nào). Số cú bấm thật trên máy nhân sự: CHƯA XÁC MINH, tới ca thử trên máy thật.

Trước khi nhân sự mở Trạm phải có đủ ba điều kiện (thiếu một điều kiện thì thẻ không hiện, Trạm không làm gì). Trạm nhận mã thư mục bàn qua
hộp thư `_hop-thu` trong thư mục làm việc đồng bộ với máy chủ, nên:

- Máy nhân sự đã ghép đồng bộ với máy chủ, thư mục làm việc đã về máy (theo `docs/HUONG-DAN-NHAN-VIEN.md`).
- Bàn nằm trong trần `drive_chi_ban` và có dòng `ĐỦ` hay `ĐÃ LÀM` trên trang Nhân sự, để máy chủ gửi mã thư mục bàn cho đúng bàn đó.
- Bàn được bật thẻ: bàn đã nằm trong `drive_chi_ban` là đủ; muốn tắt thẻ cho một bàn thì ghi `giao_dien_moi` dạng đối tượng với
  `false`, ví dụ `"giao_dien_moi": {"NhanvienD": false}`. Từ B24-7 mọi bàn dùng một giao diện (màn Hôm nay); khoá `giao_dien_moi` giữ tên cũ
  nhưng chỉ còn bật, tắt thẻ này, không đổi giao diện. Bàn kế toán không tự bật nhờ `drive_chi_ban`.
  Chỉ đủ khi tên trong `drive_chi_ban` trùng tên thư mục bàn trong `Nhan-vien`; thư mục trên Drive khác tên bàn (ghép qua `drive_ban`,
  hay khác dấu như `Cuong` với `Cường`) thì vẫn ghi tên bàn vào `giao_dien_moi` như cũ.

Không đổi tên, không xoá lối tắt. Xoá lối tắt thì thư mục biến khỏi máy nhân sự nhưng vẫn còn nguyên trên Drive.

Hằng ngày nhân sự làm việc như thường trong ba ngăn của thư mục bàn trên ổ Google Drive. Tài liệu hằng ngày không đi qua Trạm hay Syncthing:
Google Drive for desktop đưa thẳng lên Drive, máy chủ đọc từ Drive. Trạm chỉ chuẩn bị máy một lần và nhắc khi máy mất thư mục bàn.

### Gmail của bàn (từ Bàn Việc 65)

Thẻ **Tài khoản Google của bàn** ghi "Tên trên bảng nhân sự" và Gmail bàn phải dùng, ví dụ `bls.vongoccuong@gmail.com`. Phải dùng đúng y
hệt Gmail này, vì thư mục bàn trên Drive chỉ chia sẻ cho đúng Gmail đó; dùng Gmail khác sẽ không thấy thư mục.

- Đã có Gmail đó: bấm **Tôi đã có Gmail này**.
- Chưa có: bấm **Tạo Gmail này**. Bàn Việc mở trang tạo tài khoản của Google, rồi:
  1. Gõ đúng tên người dùng `bls.<họ và tên>` thẻ ghi (có dấu chấm sau `bls`).
  2. Tự đặt mật khẩu. Bàn Việc không hỏi và không giữ mật khẩu này.
  3. Tạo xong thì quay lại Bàn Việc bấm **Tôi đã tạo xong**, rồi báo người điều hành để ghi Gmail đó vào bảng.

Thẻ báo "Quản trị chưa nhập họ và tên cho bàn này" thì người điều hành nhập họ và tên ở cột G trang Nhân sự (mục Bảng điều khiển).

### Lối dự phòng (không dùng Trạm)

Máy không chạy Trạm, hay Trạm báo không làm được, thì làm tay như cách cũ:

1. Mở email Google "đã chia sẻ thư mục" → Mở → chuột phải vào thư mục bàn → Sắp xếp → Thêm lối tắt → Tất cả vị trí → Drive của tôi
   (đừng chọn thư mục bàn hay ngăn đang mở) → Thêm. Với Gmail thường, Drive for desktop không hiện mục "Được chia sẻ với tôi", nên bước
   này bắt buộc và chỉ chủ Gmail làm được.
2. Cài Google Drive for desktop, đăng nhập Gmail đó (nhân sự tự gõ mật khẩu). Giữ chế độ Truyền trực tuyến tệp. Thư mục bàn nằm ở ổ Google
   Drive (thường là `G:`) → Drive của tôi → tên bàn.

## Máy chủ đọc theo bảng

Khi cấu hình máy chủ có:

```json
"drive_bang_nhan_su": {
  "bang": "11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug",
  "ten": "Bảo Long - Thư mục nhân sự (quản trị)",
  "thu_muc": "1k9vmBLHkM8eysq-iXjdNdu6DFB35DyNA"
}
```

máy chủ đọc bảng bằng quyền chỉ đọc (10 phút một lần, hay khi bấm kéo), lấy các dòng có trạng thái `ĐỦ` hay `ĐÃ LÀM`, đối chiếu mã thư mục
bàn với thư mục thật trong `01_LamViec_NhanSu`, rồi kéo đúng các thư mục đó theo mã. Máy chủ không lưu Gmail; họ và tên ở cột `Họ và tên`
chỉ giữ trong bộ nhớ để gửi Gmail chuẩn tới Bàn Việc của đúng bàn (`docs/GIAO-THUC.md` mục 17d). `drive_chi_ban` vẫn là trần:
có danh sách thì chỉ kéo bàn nằm trong danh sách (thí điểm `["Cuong"]`); bỏ trần thì bàn mới tự được kéo khi script báo đủ. Đọc bảng hỏng thì
giữ nguyên danh sách đang kéo và báo trên thẻ Drive.

## Lưu ý khi dùng Gmail thường

- Tệp nhân sự tạo trong thư mục bàn thuộc sở hữu Gmail của nhân sự và tính vào dung lượng của họ. Nhân sự xoá tệp thì tệp vào Thùng rác của họ;
  máy chủ vẫn giữ bản đã kéo về (mọi phiên bản, lấy ra được ở trang AI tài liệu → Lịch sử → Lấy bản này ra).
- Với Gmail thường, công ty không tự chuyển chủ tệp được: sau khi thu hồi, người nghỉ vẫn mở, sửa hay xoá được tệp gốc của họ. Vì vậy trang
  Thu hồi chép tệp của họ thành bản thuộc công ty. Đây là cách giảm thiệt hại, không giải quyết hẳn chuyện sở hữu. Muốn tệp gốc cũng về công ty
  thì nhờ chính họ chuyển quyền sở hữu cho `baolongscrap@gmail.com` trước khi nghỉ.
- Tệp người nghỉ đã xoá hay chuyển khỏi bàn **trước** khi thu hồi thì script không còn thấy để chép. Xem trên máy chủ: trang AI tài liệu,
  đánh dấu "Chỉ tài liệu không còn trên Drive", gõ tên bàn. Danh sách ghi ngày máy chủ thấy tệp mất khỏi Drive; tệp nào máy chủ đã kịp kéo
  về thì lấy ra được (Lịch sử → Lấy bản này ra). Tệp tạo rồi xoá giữa hai lượt kéo thì máy chủ cũng không có.
- Thôi cấp quyền cho một nhân sự thì dùng trang Thu hồi. Bỏ Gmail khỏi trang Nhân sự không gỡ quyền; dòng sẽ báo "còn chia sẻ cho …".
- Muốn bỏ bước thêm lối tắt và để công ty sở hữu mọi tệp thì cần Google Workspace (Drive dùng chung). Hiện chưa làm.
