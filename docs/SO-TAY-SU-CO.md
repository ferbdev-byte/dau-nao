# Sổ tay sự cố Bảo Long Scrap

Mở file này khi có chuyện. Mỗi mục: dấu hiệu, cách kiểm tra, cách xử lý.

## Trang không mở được (http://127.0.0.1:8765)

1. Chờ một phút: lính canh tự dựng lại máy chủ sau khoảng 60 giây.
2. Vẫn không lên thì lính canh không chạy. Mở cmd, gõ:
   `pythonw C:\Kho\_DAU-NAO\van-phong\canh-gac.pyw`
3. Xem lỗi ở `C:\Kho\_DAU-NAO\van-phong\server.log` và `canh-gac.log`.

## Máy host vừa khởi động lại

Máy chủ chỉ tự lên nếu đã có lối tắt trong thư mục Startup (Win+R, gõ `shell:startup`, tạo lối tắt tới `pythonw "C:\Kho\_DAU-NAO\van-phong\canh-gac.pyw"`). Kiểm tra thêm:

- Syncthing có chạy không (biểu tượng ở khay hệ thống, hoặc thẻ Đồng Bộ trên trang).
- Agent Orchestrator có mở không, nếu cần giao việc cho model.

Để máy tự hồi phục sau mất điện, anh Cường cần tự bật trong máy: tự đăng nhập Windows, và trong BIOS chọn bật lại máy khi có điện. Nên có UPS.

## Host sập (mất điện, màn hình xanh, máy chủ bị tắt ngang)

Không cần làm gì trong phần lớn trường hợp. Máy chủ ghi mọi tệp qua tệp tạm rồi mới thay, nên sập giữa chừng không để lại tệp dở mang tên thật. Lần khởi động sau, máy chủ thấy lần trước tắt không sạch và tự:

- dọn tệp tạm cũ của chính nó (trong `_DAU-NAO\.dang-ghi` và tên tạm cũ trong `Nhat-ky`);
- kiểm các sổ quan trọng trong `Nhat-ky`; sổ nào hỏng (không đọc được, rỗng) thì giữ một bản chép `<sổ>.hong-<giờ>` để xem và lấy lại bản dự phòng `<sổ>.bak`;
- báo một lần: một dòng trong nhật ký sự kiện, một tin Telegram (nếu đã nối), mục Cần để ý và dòng "Lần khởi động gần nhất: tắt không sạch lúc …, đã tự phục hồi" trên thẻ Máy chủ. Chi tiết nằm trong `_DAU-NAO\Nhat-ky\phuc-hoi.json`.
- sổ hỏng lúc máy chủ đang chạy (không phải lúc khởi động) cũng lên mục Cần để ý trong 24 giờ kể từ lần báo đó, kể cả khi máy chủ đã chạy nhiều ngày; thẻ Máy chủ ghi "Lúc đang chạy: …".

Cần xem khi mục Cần để ý ở mức cao:

- "Chưa lấy lại được: <sổ>": sổ đó hỏng mà không có bản dự phòng (thường là sổ chưa ghi lại lần nào kể từ khi có bản dự phòng). Máy chủ chạy với dữ liệu mặc định cho phần đó; bản hỏng còn nguyên ở `<sổ>.hong-<giờ>` cạnh sổ đó (`Nhat-ky` cho sổ của máy chủ, gốc kho cho `SO-TAY.md`). Gửi tên sổ cho người sửa mã nếu cần lấy lại nội dung; không xoá bản `.hong`.
- "Không nạp được <bước> lúc khởi động": một bước nạp lỗi, máy chủ vẫn lên với dữ liệu mặc định cho phần đó. Xem `van-phong\server.log`.
- "Không tạo được thư mục tạm _DAU-NAO\.dang-ghi": một tệp chiếm tên `.dang-ghi` hay thư mục `_DAU-NAO` không ghi được. Máy chủ vẫn chạy, tệp tạm nằm cạnh tệp đích, lượt sao lưu không chụp lại sổ mục lục (bản chụp cũ giữ nguyên). Bỏ tệp chiếm tên hay mở quyền ghi rồi khởi động lại máy chủ.
- "Bản dự phòng có thể chưa có quyết định tắt sao lưu tự động / thu hồi chia sẻ Drive gần nhất": sổ sao lưu hay sổ chia sẻ vừa được lấy từ bản dự phòng (thế hệ trước). Mở trang, kiểm lại sao lưu tự động đang bật hay tắt và các mục chia sẻ đã thu hồi, đặt lại nếu cần.
- "có bản dự phòng nhưng chưa thay được bản chính": tệp sổ đang chỉ đọc hay bị chương trình khác giữ. Máy chủ dùng dữ liệu dự phòng trong bộ nhớ và không đụng bản dự phòng; bỏ cờ chỉ đọc hay đóng chương trình đang giữ tệp rồi khởi động lại máy chủ.

Hai tệp chữ người điều hành tự sửa:

- `SO-TAY.md` (sổ tay công ty): để trống hay lưu sai bảng mã (không phải UTF-8) thì máy chủ coi là hỏng và lấy lại bản trước (`SO-TAY.md.bak`). Bản trước chỉ có sau lần máy chủ tự ghi sổ tay đầu tiên; chưa có thì máy chủ giữ nguyên bản hỏng ở `SO-TAY.md.hong-<giờ>` (cạnh `SO-TAY.md`, ở gốc kho), báo "chưa lấy lại được" và dùng sổ tay mẫu; lần ghi nhớ kế tiếp viết sổ tay mới từ mẫu. Lấy lại nội dung cũ: mở bản `.hong-*`, lưu lại bằng UTF-8 vào `SO-TAY.md`. Muốn xoá hết nội dung thì để lại ít nhất một dòng.
- Tệp đội hình `_DAU-NAO\doi-hinh.md`: nhập vào mà lưu sai bảng mã hay để trống thì máy chủ báo "File đội hình không đọc được; lưu lại bằng UTF-8.", không đoán chữ, không lấy bản cũ, không tạo vai nào. Lưu lại bằng UTF-8 (Notepad: Lưu thành, chọn mã hoá UTF-8) rồi bấm nhập lại.

Máy chủ không lên lại sau khi máy host bật: xem mục "Máy host vừa khởi động lại" và "Trang không mở được".

## Một nhân viên báo mất file hoặc ghi đè nhầm

1. Xoá nhầm trong ba mươi ngày qua: người đó tự lấy lại trong Bàn Việc, trang Giấy tờ, mục File đã xoá, bấm Lấy lại. File về đúng chỗ cũ.
2. Ghi đè nhầm, hay file không có trong mục đó: kho giữ bản cũ 90 ngày trong `C:\Kho\Nhan-vien\<Tên>\.stversions`: phòng Đồng Bộ tự bật cho mọi thư mục nhân viên. Tìm file ở đó, tên có kèm ngày giờ.
3. Chép bản cũ ra chỗ khác cho nhân viên xem trước. Không ghi đè thẳng vào thư mục của họ.
4. Quá 90 ngày thì lấy từ bản sao lưu: `HUONG-DAN-SAO-LUU.md`, mục Bản cũ và khôi phục theo ngày. Người điều hành tự làm, khôi phục ra `Cho-xoa` trước.

## Một nhân viên sắp nghỉ, tài liệu nằm trên Google Drive riêng

1. Trước khi đóng tài khoản Google của người đó: người điều hành thêm tên bàn của người đó vào `"drive_ban_giao": ["Tên-bàn"]` (bật khối Google Drive trên Bàn Việc bàn đó, từ bản 58) và `"drive_cua_toi": ["Tên-bàn"]` trong `C:\Kho\_DAU-NAO\cau-hinh.json` (Drive riêng không tự lấy), rồi người đó mở Bàn Việc, thẻ Máy này, bấm Nối Google Drive, đăng nhập. Đóng tài khoản là file người đó sở hữu mất luôn, cả với người được chia sẻ. Người đó đã nghỉ, không nối được: làm theo mục bàn giao bằng chia sẻ ở dưới.
2. Chờ dòng "Đã nối. Lần lấy gần nhất…" có số file, và thư mục `C:\Kho\Nhan-vien\<Tên>\Google-Drive` trên máy chủ có đủ file. File trên 1 GB không được kéo (Bàn Việc kể tên): chuyển tay.
3. Người nhận việc lấy file qua ô Cần lấy giấy gì trên Bàn Việc của họ. Xong mới đóng tài khoản.

## Trang điều hành báo một bàn xoá hàng loạt

1. Hỏi người đó có cố ý xoá không.
2. Xoá nhầm: người đó mở Bàn Việc, trang Giấy tờ, mục File đã xoá, bấm Lấy lại cả loạt. Báo động tự tắt khi các file đó đã có lại.
3. Nghi máy bị phá hay mã độc: làm như mục dưới. Không xoá gì trong kho; bản cũ vẫn nằm trong `.stversions`.

## Nghi có mã độc mã hoá file trên máy một nhân viên

1. Ngắt ngay máy đó: trong Syncthing trên máy host, bấm vào thiết bị, chọn Pause.
2. Không xoá gì trong kho. File bị mã hoá đã về kho thì bản sạch vẫn nằm trong `.stversions`.
3. Bấm **Tắt sao lưu tự động** ở toà Sao Lưu cho tới khi xử lý xong. Sao lưu không ghi đè mất bản sạch (bản bị thay chuyển vào `Kho-cu/<ngày-giờ>`), nhưng tắt thì bản sao lưu không lẫn thêm tệp hỏng.
4. Chỉ ghép lại máy đó sau khi đã cài lại sạch.

## Nhân viên nghỉ việc hoặc đổi máy

1. Trong Syncthing trên máy host: xoá thiết bị của người đó (Remove). Thư mục của họ trong kho vẫn giữ nguyên.
2. Xoá dòng của họ trong bảng danh sách nhân viên ở `HUONG-DAN-DAU-NAO.md`.
3. Không xoá thư mục `Nhan-vien\<Tên>`. Cần dọn thì chuyển vào `Cho-xoa` kèm lý do.
4. Thu hồi tài khoản Claude Pro và các tài khoản trong kho mật khẩu của người đó.
5. Đổi máy hay cài lại Windows: chỉ làm bước 1 với máy cũ. Nút "Duyệt máy này" không nhận tên đã có ("Đã có nhân viên tên ... Chọn tên khác"), nên đừng duyệt máy mới bằng nút đó hay bằng tên khác. Nối máy mới vào thư mục cũ theo skill `ghep-may-nhan-vien` (bước "Xem cấu hình hiện có"): thêm thiết bị mới, rồi thêm nó vào thư mục `nv-<ten>` đang có và thư mục `Chung`. Bàn Việc trên máy mới đang chờ duyệt sẽ tự chạy tiếp; mật khẩu người đó đã đặt đi theo thư mục làm việc.

## Máy nhân viên cài Bàn Việc bị kẹt

- **Bấm đúp nhiều lần, không thấy gì hay chỉ thấy cửa sổ "Đang cài/Đang mở Bàn Việc".** Mỗi người dùng Windows chỉ chạy một tệp cài hay một Bàn Việc một lúc; lần bấm sau chỉ đưa cửa sổ của lần trước lên. Chờ một phút. Vẫn không thấy gì: Trình quản lý tác vụ, xem còn `BanViec.exe` hay `Cai-Ban-Viec.exe` không; có thì đó là lần đang chạy, chờ nó xong. Quá năm phút mà vẫn không có cửa sổ nào, Bàn Việc không trả lời (người dùng gặp mãi câu "Bàn Việc đang mở ở chế độ nền mà chưa xong"): trong Trình quản lý tác vụ chọn `BanViec.exe` (hay `Cai-Ban-Viec.exe`), bấm Kết thúc tác vụ, rồi bấm đúp lại. Kết thúc tiến trình thì khoá tự nhả, không có gì phải xoá.
- **"Đường đồng bộ của máy này chưa lên".** Phần đồng bộ đi kèm chưa nối được máy chủ. Bàn Việc tự thử lại vài giây một lần, người dùng bấm Thử lại được; không có hộp chọn thư mục. Xem máy có mạng không và mục Cần để ý trên trang điều hành đã có dòng "Máy ... xin nối vào kho" chưa.
- **"Máy này còn cài đặt đồng bộ của một lần cài trước, mà phần đó đang không chạy".** Máy có Syncthing cài riêng từ trước (không phải bản đi kèm) đang tắt. Bật lại bản đó trên máy nhân viên; nó chạy là Bàn Việc tự đi tiếp.
- **"Tệp cài thiếu thông tin máy chủ".** Gửi lại tệp cài mới nhất.
- **Bản cài dở.** Lần thay bản trước hỏng giữa chừng, Bàn Việc đang chạy từ `%LOCALAPPDATA%\BanViec\cai-tam`. Bấm đúp tệp cài lại: nó thay bản ở đó và mở lại, giữ thư mục làm việc và mật khẩu.
- **Bàn Việc báo "chưa lưu được cài đặt".** Ổ đầy hay không ghi được vào `%LOCALAPPDATA%\BanViec`. Giải phóng chỗ rồi mở lại Bàn Việc; nó hỏi lại từ đầu (Bàn Việc không báo "Đã cài xong" khi chưa lưu được).

Tài liệu công ty nằm trên Google Drive của người nghỉ (A), bàn giao bằng cách chia sẻ cho B, C:
1. Trước khi A đóng tài khoản: A chia sẻ thư mục công ty (cả thư mục gốc, không chia sẻ lẻ từng file) cho B và C.
2. Người điều hành bật cho bàn nhận: `"drive_ban_giao": ["B", "C"]` trong `C:\Kho\_DAU-NAO\cau-hinh.json` (mặc định không bàn nào thấy khối Google Drive; bàn giao xong thì bỏ tên ra). Không cần biết trước gmail của A: B (hay C) bấm Nối Google Drive, Bàn Việc kể ra mọi tài khoản đã chia sẻ cho họ kèm tên vài mục; bấm Lấy cạnh tài khoản của A. Muốn chọn sẵn cho cả công ty thì thêm `"drive_chu": "email-cua-A@gmail.com"` vào `C:\Kho\_DAU-NAO\cau-hinh.json` (nhiều tài khoản: ngăn bằng dấu phẩy; cả tên miền công ty: `"@ten-mien.vn"`, không dùng `"@gmail.com"`: máy chủ bỏ qua vì khớp mọi người), sửa là có hiệu lực. Đừng ghi Gmail công ty vào đây: thư mục Drive công ty máy chủ tự kéo, lối này không lấy lại.
3. Chỉ mục do tài khoản được chọn sở hữu được lấy; Drive riêng của B, C và file người khác chia sẻ cho họ không lấy (Bàn Việc kể tên mục bỏ qua). Mục A chia sẻ cho cả B và C chỉ một máy kéo, máy kia xem bản trên máy chủ.
4. Chờ máy kéo xong (mục Google Drive của tôi ghi giờ lấy gần nhất), kiểm `C:\Kho\Luu-tru\_Drive-chung` có đủ, rồi mới đóng tài khoản A.
5. Muốn lấy cả Drive riêng của một bàn (ví dụ chính A còn làm và tự nối): thêm `"drive_cua_toi": ["Tên-bàn"]` (hay `true` cho mọi bàn).

## Trang báo "NGUY HIỂM: đang chia sẻ nhầm"

Có thư mục Syncthing chia sẻ cả `C:\Kho`, cả `Nhan-vien`, hoặc `_DAU-NAO`. Máy nhân viên khi đó sửa được mã máy chủ. Vào Syncthing, bỏ chia sẻ thư mục đó ngay. Chỉ chia sẻ từng thư mục `Nhan-vien\<Tên>` và `Chung\<Phòng-ban>`.

## Trang báo có file tên nghi chứa cookie, mật khẩu, token

Xem tên file trong nhật ký trên trang. Báo người gửi chuyển nó sang kho mật khẩu riêng rồi tự xoá khỏi thư mục của họ. Trung tâm không mở các file này.

## Ổ sắp đầy

Báo cáo ghi cảnh báo khi ổ còn dưới 10%. Khi có ổ mới: chép kho sang, đặt biến môi trường `DAUNAO_KHO` trỏ tới đường dẫn mới, sửa đường dẫn thư mục trong Syncthing, rồi khởi động lại máy chủ.

## Thông báo qua Telegram

Để máy chủ tự nhắn khi máy chủ khởi động lại, khi có việc mới cần để ý, khi sao lưu lỗi và khi có báo cáo sáng:

1. Trên Telegram, nhắn `@BotFather`, gõ `/newbot`, đặt tên, nhận về token.
2. Nhắn cho bot vừa tạo một câu bất kỳ, rồi nhắn `@userinfobot` để lấy chat id của anh.
3. Tạo file `%APPDATA%\TrungTam\thong-bao.json` (Win+R, gõ `%APPDATA%`, tạo thư mục `TrungTam`) với nội dung:

   ```json
   {"telegram_token": "<token của bot>", "telegram_chat_id": "<chat id của anh>"}
   ```

4. Trên trang, mở thẻ Báo Cáo, bấm "Gửi thử thông báo".

File này nằm ngoài kho nên không bị đồng bộ, không bị sao lưu, và khung chat hỏi kho không đọc được.

## Mật khẩu trang điều hành

Chưa đặt thì ai ngồi trước máy host cũng duyệt, giao việc và đổi cài đặt được (Cần để ý báo mức nặng). Đặt một lần trên máy host:
bấm hình người ở góc trên bên phải trang điều hành, chọn "Mật khẩu và đăng xuất" (hay mở thẳng http://127.0.0.1:8765/dang-nhap), gõ mật khẩu ít nhất 8 ký tự.

- Từ đó mở trang và mọi nút làm thay đổi (duyệt, giao việc, cài đặt, hỏi kho) cần đăng nhập. Phiên dùng tối đa 12 giờ. Rời máy host thì đăng xuất ở cùng chỗ đó.
- Vẫn mở không cần đăng nhập: `/api/state` (chỉ đọc, cho lính canh, ứng dụng mở trang và kỹ năng kiểm tra sức khoẻ trên máy host) và `/api/ping`. Ai ngồi trước máy host mà biết địa chỉ thì vẫn đọc được bản trạng thái này; lớp bảo vệ ngoài cùng vẫn là mật khẩu Windows và khoá màn hình của máy host.
- MausBot giao việc lớn bằng khoá máy `may.khoa` máy chủ tự sinh lúc đặt mật khẩu; khoá đó chỉ mở lệnh giao việc lớn. Mất file thì đăng nhập trang một lần, máy chủ sinh lại.
- Gõ sai 5 lần liền: khoá đăng nhập 1 phút, sai tiếp thì gấp đôi tới 15 phút, và Telegram báo một lần. Chờ hết giờ; nếu chắc chỉ là mình gõ nhầm thì khởi động lại máy chủ cũng xoá giờ khoá.
- Đổi mật khẩu ở cùng chỗ đó (cần mật khẩu hiện tại); đổi xong mọi phiên đang mở ở nơi khác hết hiệu lực.

## Quên mật khẩu trang điều hành

1. Trên máy host, Win+R, gõ `%APPDATA%\TrungTam`, xoá đúng file `trang.khoa`. Không đụng file khác trong thư mục đó.
2. Mở lại http://127.0.0.1:8765/dang-nhap và đặt mật khẩu mới. Không cần khởi động lại máy chủ.

Trang báo "Không đọc được file mật khẩu" (file hỏng) thì cũng làm hai bước này. Ai làm được bước 1 là người đã vào được tài khoản Windows của máy host, nên giữ mật khẩu Windows riêng cho người điều hành.

## Sao lưu báo hỏng, quá hạn hay thử khôi phục không đạt

Toà Sao Lưu và mục Cần để ý ghi lý do riêng cho từng nơi nhận. Nhật ký chi tiết: `C:\rclone\backup.log`.

| Báo | Làm gì |
|---|---|
| Mất mạng hoặc không tới được Google | Kiểm tra mạng của máy host, rồi bấm **Sao lưu lại**. |
| Google Drive của tài khoản sao lưu đã đầy | Xem dung lượng ở drive.google.com của tài khoản sao lưu. Mua thêm dung lượng; không xoá tay thư mục `Kho` hay `Kho-cu`. |
| Google Drive không còn cho phép | Đăng nhập hết hạn hay ứng dụng bị gỡ quyền: toà Cloud → **Ngắt Google Drive** (bấm hai lần) → **Đăng nhập Google Drive** lại bằng đúng tài khoản sao lưu. Ứng dụng Google riêng còn ở Testing thì đưa lên In production. |
| Google tạm giới hạn số lần gọi | Thường tự hết; lượt sau chạy lại. |
| Không thấy ổ ngoài / ổ ngoài đã đầy | Cắm lại ổ nhãn `SAOLUU`, hay thay ổ lớn hơn. |
| Bị ngắt khi máy chủ khởi động lại | Không biết lượt đó xong chưa: bấm **Sao lưu ngay**. |
| Quá 6 giờ chưa chép xong | Xem `backup.log` tệp nào chậm; thường là mạng yếu hay tệp rất lớn. |
| Đã hơn một ngày chưa sao lưu | Máy host tắt lúc 22h hay lượt gần nhất hỏng: bấm **Sao lưu ngay**. |
| Sao lưu đêm qua hỏng cả mấy lần | Lượt 22h hỏng thì máy tự thử lại mỗi 2 giờ, tới 06:00. Mục này nói số lần và lỗi của lần cuối. Sửa theo dòng lỗi tương ứng ở bảng này, rồi bấm **Sao lưu lại**. |
| Thử khôi phục không đạt | Mở thư mục `Cho-xoa\thu-khoi-phuc\<ngày-giờ>` xem tệp nào lệch hay không về được. Chưa tìm ra lý do thì giữ sao lưu tự động tắt, bấm **Sao lưu ngay** rồi thử lại. |
| Đã nối Google Drive nhưng chưa có khoá mã hoá | Drive chỉ nhận dữ liệu đã mã hoá. Trong cửa sổ cmd thường trên máy host: `cd /d C:\Kho\_DAU-NAO` rồi `python cong-cu\khoa-sao-luu.py tao` (`HUONG-DAN-SAO-LUU.md`, mục Mã hoá). Máy host vừa dựng lại thì dùng `nhap` với khoá cũ, không dùng `tao`. |
| Remote mã hoá không phải loại crypt | Ai đó tạo nhầm `saoluu-ma`. Xem `rclone listremotes --long` trong cmd thường; báo người phụ trách kỹ thuật. Máy chủ không chép gì lên Drive cho tới khi sửa xong. |
| Mất quyền quanh ngày thứ 7 sau khi nối | Ứng dụng Google còn ở chế độ Testing: Google Auth Platform → Audience → **Publish app**, rồi **Ngắt Google Drive** và đăng nhập lại. |
| Thử khôi phục không đạt: kiểm toàn bộ có tệp lệch hay thiếu | Đừng bật sao lưu tự động. Bấm **Sao lưu ngay** rồi thử lại; vẫn lệch thì xem `backup.log` (dòng ERROR của lệnh cryptcheck hay check) và báo người phụ trách kỹ thuật. |
| Thử khôi phục chưa xác minh được nội dung: có tệp chỉ so được cỡ. Kết quả thử khôi phục ghi "chưa xác minh (...): N tệp chỉ so được cỡ, chưa xác minh nội dung bằng mã băm"; thẻ toà Sao Lưu ghi ở dòng của nơi nhận đó "thử khôi phục chưa xác minh" (dòng đầu thẻ chỉ ghi "Đã chép xong, thử khôi phục chưa xác minh, chưa tính là có bản sao lưu" khi chưa nơi nhận nào thử khôi phục đạt, không nơi nào có lượt gần nhất hỏng và không nơi nhận nào thử khôi phục không đạt; nơi nhận khác thử khôi phục không đạt thì dòng đầu ghi "Đã chép xong, thử khôi phục không đạt, chưa tính là có bản sao lưu"); thẻ toà Cloud ghi "Chép xong gần nhất ..., chép N tệp; thử khôi phục chưa xác minh, chưa tính là có bản sao lưu." (dòng đầu thẻ ghi "Đã chép gần nhất ..., thử khôi phục chưa xác minh" khi lượt gần nhất lên Drive không hỏng và gốc Drive không có bản rõ); báo cáo sáng ghi "<nơi nhận> chép xong <giờ>, thử khôi phục chưa xác minh, chưa tính là có bản sao lưu" | Cùng cỡ chưa chứng minh được bản sao đúng nội dung, nên lần thử là chưa xác minh, không tính là đạt. Đừng bật sao lưu tự động. Bấm **Sao lưu ngay** rồi thử lại; vẫn còn thì xem `backup.log` (dòng rclone báo không kiểm được mã băm, `hashes could not be checked`) và báo người phụ trách kỹ thuật. Trong lúc chờ, lịch sao lưu đêm không chép ra nơi nhận này (sao lưu tự động chỉ chép ra nơi nhận có lần thử khôi phục đạt; khi sao lưu tự động đang bật, báo cáo sáng ghi thêm "lịch đêm không chép ra đây"), nên mỗi ngày bấm **Sao lưu ngay** cho tới khi thử lại đạt. Không xoá gì. |
| Thử khôi phục không đạt: số tệp mã hoá và số tệp giải mã được không khớp | Trong `BaoLong-MaHoa` trên Drive có tệp không giải mã được bằng khoá hiện tại, hoặc remote `saoluu-ma` không bọc đúng `saoluu:BaoLong-MaHoa`. Không xoá gì; báo người phụ trách kỹ thuật. |
| Nối lại Drive xong, sao lưu tự động không chép lên Drive | Đúng như thiết kế: nối lại thì phải thử lại. Bấm **Thử khôi phục**; đạt thì đêm đó chép tiếp. |
| `khoa-sao-luu.py tao` báo Drive đã có bản sao lưu mã hoá | Đang dựng lại máy host: chạy `nhap` và gõ khoá đã cất. Mất khoá thì xem `HUONG-DAN-SAO-LUU.md`, mục Mất khoá và Đổi khoá; không xoá thư mục cũ trên Drive. |
| `khoa-sao-luu.py kiem --khoi-phuc` báo thư mục nằm trong kho hay thư mục Syncthing | Khôi phục ra một thư mục trống ngoài kho (ví dụ `D:\KhoiPhuc`), rồi chép từ đó theo `PHUC-HOI-HOST.md`. |

Không xoá bản sao lưu để "chép lại cho sạch", không chạy `rclone dedupe`, `delete`, `purge`, `sync` lên thư mục sao lưu: bản cũ là thứ để khôi phục.

## Bản rõ (không mã hoá) trên Google Drive

Máy chủ bản này chỉ chép lên Drive qua remote mã hoá, nên thư mục `Kho` hay `Kho-cu` ở gốc Drive sao lưu là do một bản cũ hay do người chạy rclone bằng tay. Đó là hồ sơ công ty để đọc được trên mạng:

1. Không chép thêm gì bằng tay. Báo người phụ trách kỹ thuật.
2. Kiểm bản mã hoá vẫn đủ: **Thử khôi phục** phải đạt.
3. Người điều hành tự xoá thư mục bản rõ trên trang drive.google.com của tài khoản sao lưu (Claude và máy chủ không xoá), rồi dọn cả Thùng rác của Drive.

## Cấu hình rclone lạc chỗ

Mục Cần để ý "Có chỗ giữ cấu hình rclone không phải của máy chủ" kê đường dẫn tệp `rclone.conf` nằm sai chỗ (vùng ảo hoá của ứng dụng Claude, cạnh `rclone.exe`, thư mục nhà) hay tên remote lạ trong cấu hình của máy chủ. Những chỗ đó có thể còn giữ mã truy cập Google mà không ai trông. Máy chủ chỉ biết chúng có, không đọc, không xoá.

1. Vào [myaccount.google.com/permissions](https://myaccount.google.com/permissions) của tài khoản Google đã từng dùng với rclone, gỡ mục **rclone** (không gỡ ứng dụng Google riêng của công ty). Gỡ ở Google trước thì mã trong tệp hết dùng được, kể cả khi đã bị chép đi.
2. Người điều hành tự xoá tệp đó (remote lạ: `rclone config delete <tên>` trong cửa sổ cmd thường).
3. Mục "Máy chủ đang chạy trong vùng ảo hoá" (mức nặng): máy chủ bị mở từ trong ứng dụng Claude. Tắt máy chủ, mở lại bằng lính canh từ Explorer (hoặc khởi động lại máy host). Không đăng nhập Google Drive khi mục này còn.

## Tự phát hành Bàn Việc

Sau mỗi lượt tự cập nhật, khi bản Bàn Việc trong mã (`PHIEN_BAN` trong `tram/tram.py`) lớn hơn bản đang phát hành, máy chủ tự dựng, thử một lần cập nhật, đặt bản mới vào `Chung\Claude\tram` và làm lại tệp cài cho máy mới (`app\Cai-Ban-Viec.exe`, cài vào `%LOCALAPPDATA%\BanViec` trên máy nhân sự). Tệp cài thiếu hay lệch bản đang phát hành thì các lượt sau tự làm lại, không cần bản mới. Nó chỉ làm cho commit đã qua đủ ba bước kiểm trên chính máy host (chưa có dấu kiểm thì tự kiểm lại) và trùng `origin/main` (commit tạo tại chỗ trên máy host không bao giờ được phát hành). Mã trên đĩa đổi (commit khác, sửa tay) trong lúc kiểm hay ngay trước khi dựng thì máy chủ bỏ lượt đó, không ghi dấu kiểm, không phát hành, và ghi một dòng nhật ký. Nó chỉ báo "đã tự phát hành" khi tự băm lại `Tram.exe` đã đặt và thấy trùng phiếu `phien-ban.json`. Một commit và một bản chỉ được thử tối đa 3 lượt; quá thì máy chủ thôi thử tới khi có commit mới.

Đầu ra của lượt gần nhất (đã che dạng bí mật) nằm ở `C:\Kho\_DAU-NAO\Nhat-ky\tu-phat-hanh.log`; lượt hỏng gần nhất giữ thêm ở `tu-phat-hanh-hong.log`. Trạng thái ở `Nhat-ky\tu-phat-hanh.json` (lượt gần nhất và lần phát hành gần nhất). Đọc sổ trước khi làm gì.

Các lời trên trang, mục Cần để ý:

- **"Bàn Việc bản N chưa tự phát hành được: ..."** (mức vừa). Bản đang phát hành còn nguyên, máy nhân sự vẫn chạy bản đó. Lý do nằm ngay trong câu:
  - *kho chưa có bản Bàn Việc nào đang phát hành*: máy chủ không tự phát hành bản đầu tiên. Chạy tay một lần trên máy chủ, trong thư mục mã: `python cong-cu/phat-hanh.py`.
  - *mã trên máy chủ không qua các bước kiểm*: câu nêu bước và bài hỏng; xem `Nhat-ky\cap-nhat-kiem-hong.log`. Sửa lỗi trong mã qua PR.
  - *chưa có mã thiết bị Syncthing của máy chủ*: mở Syncthing của máy chủ, Actions > Show ID, chép mã đó vào `app\may-chu.txt` trong thư mục mã.
  - *dựng BanViec.exe hỏng*: thường do Python chạy máy chủ chưa có PyInstaller. Cài cho đúng Python đó: `<python> -m pip install --user pyinstaller`.
  - *bước thử cập nhật chưa đạt*: nếu có một Bàn Việc đang chạy trên chính máy chủ (cổng 8766-8768) thì bước thử không chạy được; tắt Bàn Việc đó.
  - *chưa đặt được bản mới*, *chạy quá giờ*, *lỗi khác*: xem sổ; máy chủ tự thử lại ở lượt sau.
- **"Bàn Việc bản N chưa làm lại được tệp cài cho máy mới: ..."** (mức vừa). Lượt máy chủ chỉ làm lại tệp cài cho máy mới (bản đang phát hành còn nguyên, máy nhân sự vẫn chạy bản đó) nhưng mã trên máy chủ không qua các bước kiểm, nên lượt dừng trước khi dựng. Câu nêu bước và bài hỏng; xem `Nhat-ky\cap-nhat-kiem-hong.log`, sửa lỗi trong mã qua PR. Máy chủ tự làm lại tệp cài ở lượt sau.
- **"Bàn Việc bản N phát hành dở"** (mức nặng). Phiếu cũ đã gỡ mà bản mới chưa đặt xong: máy nhân sự chưa nhận bản nào, máy chủ không tự làm lại. Xem sổ, sửa nguyên nhân, rồi chạy tay `python cong-cu/phat-hanh.py` trên máy chủ (lúc này chưa có bản đang phát hành nên lệnh bỏ bước thử).
- **"Bàn Việc bản N: lệch mã băm, chưa xác minh"** (mức nặng). `Tram.exe` ở `Chung\Claude\tram` không trùng mã băm trong phiếu. Máy nhân sự tự so mã băm nên sẽ không chạy tệp đó. Chạy tay ngay sẽ dừng ở "bản trong mã chưa lớn hơn bản đang phát hành", nên làm theo thứ tự: gỡ (xoá) tệp `phien-ban.json` trong `C:\Kho\Chung\Claude\tram`, rồi chạy tay `python cong-cu/phat-hanh.py` trên máy chủ (khi đó chưa có bản đang phát hành nên lệnh phát hành lại mà không qua bước thử). Hoặc để nguyên và chờ bản kế. Khi phiếu và tệp khớp mã băm trở lại, mục này tự mất.
- **"Bàn Việc bản N đã đặt ... nhưng chưa xác minh nguồn"** (mức nặng). Mã trên máy chủ đổi (commit khác hay sửa tay) trong lúc bước phát hành đang dựng, nên không chắc bản đã đặt dựng từ đúng commit đã kiểm. Máy nhân sự sẽ nhận bản này vì mã băm khớp phiếu. Xem ai vừa sửa mã trên máy chủ. Nếu không chắc bản đó đúng: đưa mã về đúng `main` sạch, gỡ tệp `phien-ban.json` trong `C:\Kho\Chung\Claude\tram`, rồi chạy tay `python cong-cu/phat-hanh.py` (lệnh phát hành lại mà không qua bước thử); hoặc chờ bản kế. Mục này còn tới lần phát hành sau.
- **"Bàn Việc bản N: phiếu phát hành hay Tram.exe ở Chung\Claude\tram đã đổi trong lượt máy chủ làm lại tệp cài cho máy mới"** (mức nặng). Lượt làm lại tệp cài chỉ được đọc hai tệp đó, mà chúng đổi giữa chừng (có người hay việc khác vừa đụng vào), nên máy chủ không tự sửa, cần người xem. Xem `Nhat-ky\tu-phat-hanh.log` trên máy chủ và kiểm `Tram.exe` còn trùng mã băm ghi trong `phien-ban.json`. Nếu không chắc: gỡ tệp `phien-ban.json` trong `C:\Kho\Chung\Claude\tram`, rồi chạy tay `python cong-cu/phat-hanh.py` trên máy chủ (khi đó chưa có bản đang phát hành nên lệnh phát hành lại mà không qua bước thử); hoặc chờ bản kế. Mục này còn tới lần phát hành sau.
- **"... tệp cài cho máy mới chưa làm lại được"** (mức nhẹ; bản trước ghi "gói tải về chưa làm lại được"). Hiện sau một lượt phát hành mà bước dựng tệp cài `app\Cai-Ban-Viec.exe` hỏng, hay sau một lượt máy chủ chỉ làm lại tệp cài mà hỏng. Các máy đang dùng vẫn nhận bản mới. Câu gợi ý nói đúng tình trạng: còn tệp cài cũ mà máy chủ xác minh được bằng mã băm ghi trong sổ thì tệp đó còn dùng được, máy mới cài bằng nó rồi tự lên bản mới; có tệp cài mà máy chủ báo chưa xác minh được (khác mã băm ghi trong sổ, sổ vắng hay không đọc được) thì đừng gửi tệp đó cho máy mới, chờ máy chủ làm lại; chưa có tệp cài nào mà còn gói zip cũ trong `app\` thì máy mới tạm cài theo cách cũ (cài Syncthing tay, giải nén) rồi tự lên bản mới; chưa có tệp cài nào và không còn gói cũ thì chưa cài được máy mới. Máy chủ tự làm lại tệp cài ở các lượt tự phát hành sau, kể cả khi không có bản mới, từ đúng `Tram.exe` đang phát hành (không đụng bản đã phát hành, không cần phát hành tay); làm lại được thì mục này tự hết. Hỏng ba lượt cho cùng một commit và cùng một bản thì máy chủ thôi thử tới khi mã đổi hay có bản mới: xem `Nhat-ky\tu-phat-hanh.log` để biết vì sao (thường là không tải được Syncthing, hay tệp tải về lệch mã ghim).

**Tắt tự phát hành.** Thêm `"tu_phat_hanh_ban_viec": "0"` vào `C:\Kho\_DAU-NAO\cau-hinh.json`. Máy chủ đọc lại khoá này mỗi lượt, không cần khởi động lại. Tệp `cau-hinh.json` (trong kho hay trong `%APPDATA%\TrungTam`) viết sai dạng JSON, ví dụ thừa một dấu phẩy, thì máy chủ cũng coi là tắt và ghi "đang tắt: cau-hinh.json ... viết sai": sửa tệp cho đúng thì lượt sau tự bật lại. Bỏ khoá (hay đặt `"1"`) là bật lại; tắt rồi bật trên cùng commit thì lượt sau vẫn phát hành. Tắt tự cập nhật (`tu_cap_nhat`, đọc lúc máy chủ khởi động) cũng tắt luôn việc này.

**Khi nào chạy tay `python cong-cu/phat-hanh.py`.** Bản đầu tiên của một kho, sau "phát hành dở", sau "lệch mã băm" (đã gỡ phiếu như trên), hay khi đã tắt tự phát hành. Đường tay vẫn thử cập nhật như trước, trừ khi kho chưa có bản đang phát hành.

**Bàn Việc thử mồ côi.** Lượt bị dừng vì quá giờ (900 giây) có thể để lại một `BanViec.exe` thử chạy từ `Cho-xoa\thu-cap-nhat`, giữ cổng 8766. Khi đó bước thử của lượt sau không chạy được. Lượt sau tự dọn nó trước khi thử (chỉ tắt `BanViec.exe` chạy từ thư mục thử, hai lần cách 3 giây); dọn hỏng thì vẫn thử. Còn báo "bước thử cập nhật chưa đạt" thì mở Task Manager trên máy chủ, tắt `BanViec.exe` đang chạy.

## Phát hành thử theo bàn

Từ B67 mặc định không thử trước: khoá `thu_truoc_khi_phat` trong `cau-hinh.json` tắt (hay không đặt) thì bản mới qua bộ thử tự động là vào thẳng Chung cho mọi bàn, thẻ phòng ghi "Đang phát thẳng tới mọi bàn (không thử trước)". Đặt khoá là `"1"` thì quay lại cách dưới đây. Khi có bàn thử, bản Bàn Việc mới không vào thẳng `Chung\Claude\tram`. Máy chủ dựng, thử như mục trên, giữ bản đó ở `C:\Kho\_DAU-NAO\app\build\ban-thu` (ngoài git, ngoài sao lưu, ngoài đồng bộ) và chỉ đặt nó vào hộp thư `cap-nhat` của bàn thử. Bàn thử chạy đủ 24 giờ ổn (máy mở, Bàn Việc báo về, không lỗi) thì phòng Phát hành thử tự mở bản đó cho mọi bàn. Bàn thử là khoá `ban_thu_phat_hanh` trong `cau-hinh.json` (tên một bàn có thật, không phải bàn đội máy); không đặt thì là bàn đầu tiên của `drive_chi_ban`; không có bàn nào thì bản mới tới mọi bàn cùng lúc như trước, và trang có một dòng "Chưa có bàn thử". Sổ: `Nhat-ky\luot-thu.json` (lượt thử), `Nhat-ky\ban-dang-phat.json` (sổ riêng của máy chủ: bản nào máy chủ đã đặt vào Chung, mã băm gì).

- **Mở sớm.** Thẻ phòng Phát hành thử (hay mục Cần để ý "đã thử quá 3 ngày") có nút **Mở cho mọi bàn ngay**: máy chủ băm lại bản đang giữ, đặt vào Chung, ghi sổ riêng, làm lại tệp cài. Nút chỉ có khi đang có lượt thử, và chỉ mở đúng lượt đang hiện: sổ đã sang lượt khác thì lệnh trả "Lượt thử bản N không còn".
- **Thôi một bản.** Nút **Thôi bản này**: máy chủ không đưa bản đó tới bàn nào khác; bản sau máy chủ dựng và thử lại từ đầu. Bản đã đặt trong hộp thư bàn thử thì máy chủ không gỡ (không xoá gì trong thư mục nhân viên): bàn thử chưa lên bản đó vẫn có thể tự lên khi mở máy. Không muốn thế thì nhờ người ở bàn đó đừng bấm cập nhật, rồi chờ bản sau; Bàn Việc không bao giờ lùi bản.
- **"Bàn Việc bản N dừng thử: ..."** (mức nặng). Bàn thử báo lỗi, bản ở chỗ giữ lệch mã băm, chỗ giữ mất tệp, hay mở cho mọi bàn chưa được. Chưa bàn nào khác nhận bản này. Xem máy bàn thử; bấm **Thôi bản này**. Máy chủ không tự mở bản chưa xác minh được.
- **"dừng thử tạm: bàn X còn chạy bản cũ"** (mức vừa). Tự hết khi bàn đó lên bản mới; đồng hồ 24 giờ đếm lại từ đầu.
- **Sổ riêng lệch: "Bản Bàn Việc trong thư mục Chung không phải bản máy chủ đã đặt"** (mức nặng). Phiếu hay `Tram.exe` trong `Chung\Claude\tram` khác sổ riêng. Máy chủ không chạy, không chép bản đó tới bàn nào, không tự thoát. Sửa: trên máy chủ gỡ (xoá) `phien-ban.json` trong `C:\Kho\Chung\Claude\tram` rồi chạy tay `python cong-cu/phat-hanh.py` trong thư mục mã; khi chưa có bản đang phát hành, lệnh đặt lại bản trong mã mà không qua bước thử, và ghi sổ riêng. Lưu ý: lệnh tay này đưa thẳng bản trong mã vào Chung cho mọi bàn, không qua bàn thử, nếu bản trong mã lớn hơn bản đang phát hành. "Chờ lượt mở kế" chỉ dùng được khi đang có một lượt thử giữ sẵn bản (thẻ phòng ghi "bản N đang thử"); sổ riêng lệch thì bước thử của lượt dựng mới trượt, không có lượt mới nào.
- **Sổ riêng hỏng** (mức nặng). Chuyển `Nhat-ky\ban-dang-phat.json` và `ban-dang-phat.json.bak` sang `Cho-xoa`. Sổ thành vắng; máy chủ nhận lại bản đang có trong Chung (một dòng nhật ký "nhận ... lần đầu") nếu phiếu và tệp khớp nhau, không thì hiện như sổ lệch.
- **Dựng lại máy chủ từ bản sao lưu.** Thư mục Chung không đi theo sao lưu mà về lại từ các bàn, nên sổ riêng có thể cũ hơn bản trong Chung: trang hiện sổ riêng lệch. Làm như mục sổ riêng lệch.
- **Sổ lượt thử hỏng** (mức nặng). Máy chủ không tự đưa bản mới tới bàn nào. Chuyển `Nhat-ky\luot-thu.json` (và `.bak` nếu có) sang `Cho-xoa`; lượt tự phát hành sau bắt đầu lại từ đầu. Mục "vừa lấy từ bản dự phòng" (mức vừa) thì xem lại thẻ phòng, bấm lại lệnh nếu cần.
- **Chỗ giữ mất tệp.** Có người hay việc khác xoá `app\build\ban-thu`: lượt dừng thử (mức nặng). Bấm **Thôi bản này**; lượt tự phát hành sau dựng lại.
- **"Thư mục Chung trên máy chủ chưa ở kiểu "chỉ gửi""** (mức vừa, phòng Đồng Bộ). Bàn nào cũng ghi được vào Chung, kể cả bản Bàn Việc mọi bàn tải về. Mở Syncthing trên máy chủ, sửa thư mục Chung, thẻ Nâng cao, Kiểu thư mục: **Chỉ gửi (Send Only)**, Lưu. Máy chủ không tự đổi cấu hình Syncthing.
- **`thu_cap_nhat.py` báo "lệch mã băm với sổ của máy chủ: không chạy"** hay "chưa có sổ riêng". Công cụ chép `Tram.exe` của Chung ra thư mục thử rồi băm bản chép so sổ riêng; không khớp thì không chạy gì. Sổ vắng: để máy chủ chạy vài phút cho phòng Phát hành thử nhận bản đang có, rồi thử lại. Lệch: làm như mục sổ riêng lệch.

## Bàn quay về bản cũ

Trang báo **"Bàn X đã quay về bản N-1 (bản N chưa chạy được trên máy đó)."** (mức vừa). Bàn Việc ở bàn đó đã thử lên bản N, bản N không lên được trên máy đó, nên nó tự chạy lại bản trước đã có sẵn trên máy. Người ngồi bàn vẫn làm việc bình thường bằng bản cũ; không mất việc, cấu hình hay thư mục làm việc. Bàn Việc nhớ bản N là hỏng trên máy đó và không tự thử lại bản N.

Người điều hành:

1. **Xem bản nào hỏng.** Số trong câu: bản N là bản chưa chạy được, bản N-1 là bản bàn đó đang chạy. Bàn khác đã lên bản N mà chạy tốt thì lỗi nằm ở máy đó (trình diệt virus, ổ đầy, quyền thư mục); nhiều bàn cùng quay về từ bản N thì lỗi nằm ở bản N, sửa trong mã qua PR.
2. **Lượt thử bản mới dừng chờ lệnh.** Nếu bàn đó là bàn thử của lượt thử bản N, lượt thử dừng ngay với lý do "bàn thử quay về bản cũ": không bàn nào khác nhận bản N, trang có thêm mục của lượt thử với hai lệnh của người điều hành. Chọn lệnh khi đã biết lỗi ở máy hay ở bản.
3. **Lối ra.** Bản sau (N+1) được phát hành thì bàn đó tự lên như thường. Muốn bàn đó lên ngay mà không chờ bản sau: tải tệp cài mới (`app\Cai-Ban-Viec.exe` trên máy chủ) sang máy đó và bấm đúp.

Dòng này mất khi Bàn Việc ở bàn đó lên được một bản khác, hay sau 7 ngày không kể gì thêm. Thông báo ra ngoài (Telegram, nếu đã bật) báo nó một lần khi mới hiện, không báo lại mỗi sáng khi máy bàn tắt qua đêm.

### Bàn quay về bản cũ: phía Bàn Việc

- **Sổ bản.** `so-ban.json` cạnh `BanViec.exe` trên máy bàn đó nhớ mã băm bản không lên (`hong`), bản không thay được tệp chính sau 40 lần (`het_luot`), lượt mồ côi (`mo_coi`: hai lần cùng mã băm thì thôi bản đó) và lần quay về gần nhất (`quay_ve`). Bàn Việc không tự thử lại bản nằm trong sổ; bản sau (số khác, mã băm khác) thì thử như thường. Đừng xoá sổ để ép thử lại bản đã hỏng.
- **Lối ra bằng tệp cài.** Tải tệp cài mới (`app\Cai-Ban-Viec.exe` trên máy chủ) sang máy đó và bấm đúp. Tệp cài không đè bản đã cài tự lên số lớn hơn (dấu `da-len.json` cạnh nó khớp mã băm); khi đó nó chỉ mở bản đã cài. Thư mục làm việc và mật khẩu giữ nguyên.
- **Nhân viên thấy hộp báo lỗi.** Bản mới hỏng lúc mở có thể hiện hộp báo lỗi chừng 2 phút; người canh dừng bản đó, hộp tự mất, bản cũ chạy lại. Không cần bấm gì.
- **Trợ lý không vào ca được ở bản mới** (ví dụ `tram.json` không hợp với bản mới) không làm bản mới quay về: bản mới của một lượt thay chỉ tự lo Claude và cho trợ lý vào ca sau dấu "đã lên", nên vào ca hỏng thì như một lần mở thường, trang có thanh nhắc, gửi, lấy giấy tờ và Drive vẫn chạy.
- **Trình diệt virus chặn `BanViec.truoc.exe`.** Người canh không báo sống trong 60 giây thì bản cũ bỏ lượt, chạy tiếp, ghi số giây đã chờ vào `tram.log` (dòng `cap-nhat: người canh không báo sống sau … giây`); trang của bàn nói "Chưa cập nhật được…" và nửa giờ sau mời lại. Hai lần cùng bản thì thôi bản đó trên máy đó. Người điều hành xem cảnh báo của trình diệt virus trên máy đó.
- **Ngoại lệ: đặt lại bản trước không được.** Người canh thử đặt lại bản trước tới 10 phút (tệp bị giữ, ổ đầy); vẫn không được thì `tram.log` ghi "đặt lại bản trước không được", tệp lượt `luot-thay.json` giữ nguyên để lần mở sau (hay lối tự chạy lúc bật máy) xử tiếp. Bàn Việc không lên thì bấm đúp tệp cài như trên.

## Bàn Việc mất sau cập nhật trên máy cài tay

Máy không có lối tự chạy lúc bật máy (Bàn Việc cài tay, hay người dùng đã tắt tự chạy) mà tắt máy giữa lượt thay bản: lúc mở lại không có gì gọi người canh, nên có thể không Bàn Việc nào chạy. Người dùng hay người điều hành bấm đúp lại tệp cài `Cai-Ban-Viec.exe`: Bàn Việc thấy tệp lượt còn đó và xử tiếp lượt dở. Tệp cài không đè bản đã cài có số lớn hơn; thư mục làm việc và mật khẩu giữ nguyên.

## Syncthing ngừng chạy hay mất kết nối

Máy chủ hỏi Syncthing trên máy host năm phút một lần. Nó chỉ hỏi, không đổi cài đặt nào.

Syncthing tắt quá 15 phút thì mục Cần để ý ghi "Syncthing trên máy chủ không chạy từ ...". Tin nhắn với các bàn dừng trong lúc đó. Mở lại Syncthing trên máy host. Không mở được thì khởi động lại máy.

Syncthing chạy mà không nối được máy nào quá 15 phút thì mục ghi "không nối được máy nào". Kiểm mạng của máy host trước. Mạng vẫn tốt thì mở lại Syncthing. Mục này chỉ hiện trong giờ làm (thứ Hai tới thứ Bảy, 7 giờ tới 18 giờ), vì ngoài giờ các bàn tắt máy.

Syncthing nối lại được thì mục tự hết sau lượt hỏi kế tiếp.

## Hai điều B231 giữ nguyên

Bài page "không rõ đã lên chưa" có mục Cần để ý mức thấp, hiện trong 2 ngày. Thấy mục này thì mở page xem bài đã lên chưa.

Hai rủi ro chưa sửa:

- Kho tin nhắn lỗi tạm kéo dài (thường do đĩa hỏng thật) thì nhắn tin ngừng tới khi có người xem. Máy chủ không tự dựng lại kho để khỏi mất tin.
- Bản dựng Vercel bị huỷ (CANCELED) thì máy chủ không báo. Thường do có bản mới hơn thay chỗ.

## Máy host hỏng hay mất

Làm theo `docs/PHUC-HOI-HOST.md`: mã từ GitHub, dữ liệu từ bản sao lưu (cần tài khoản Google sao lưu, `google-oauth.json` và khoá sao lưu đã cất), bí mật từ trình quản lý mật khẩu. Đừng chép bản sao lưu đè lên `Chung` hay thư mục của bàn còn máy rồi mới mở Syncthing: để trống, máy nhân viên tự đưa về (bước 5-6).

## Kiểm thử sau khi sửa mã

```
python van-phong\src\build.py --check
python van-phong\test_server.py
```

Bộ kiểm thử dựng kho tạm và máy chủ tạm, không đụng tới kho thật.
