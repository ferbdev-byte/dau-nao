# Tín hiệu sống: để biết khi cả máy host im lặng

Viết cho người điều hành, làm trên máy host. Làm một lần, theo thứ tự. Không thấy đúng như bước ghi thì dừng lại, không làm bước sau.

## Tín hiệu sống là gì, vì sao cần

Mọi cảnh báo hiện có (mục "Cần để ý", báo cáo sáng, tin Telegram của máy chủ) đều chạy trên chính máy host. Máy host mất điện, treo hay mất mạng thì không còn ai báo.

Tín hiệu sống lấp chỗ đó. Lính canh (`van-phong\canh-gac.pyw`, thứ giữ cho máy chủ luôn chạy) cứ khoảng 5 phút gửi một lời gọi "còn sống" tới dịch vụ canh ngoài (healthchecks.io), chỉ khi máy chủ đang trả lời đúng. Lời gọi đó không mang theo dữ liệu nào. Khi lời gọi ngừng tới, dịch vụ ngoài tự nhắn Telegram cho anh, không cần gì trên máy host còn chạy.

- Lời gọi "còn sống" đầu tiên đi ngay khi lính canh thấy máy chủ trả lời đúng, không chờ hết 5 phút.
- Máy chủ không trả lời liên tục từ 5 phút trở lên mà máy host vẫn sống: lính canh gửi lời gọi "báo hỏng" để dịch vụ ngoài báo ngay, không chờ hết ân hạn. Máy chủ tắt ngắn (như khoảng 1 phút lúc tự cập nhật) thì không báo hỏng.
- Lỗi mạng hay dịch vụ ngoài không trả lời không làm lính canh dừng hay chậm: mỗi lần gửi tự bỏ sau 10 giây, lần sau gửi lại đúng hạn.

**Trên dịch vụ ngoài anh đã đặt chu kỳ 5 phút, ân hạn 15 phút và nối Telegram. Không cần đặt lại.** Máy host im lặng thì Telegram báo sau khoảng 5 + 15 phút.

Địa chỉ ping là thứ nhạy cảm vừa: ai biết nó có thể gửi "còn sống" giả để che máy chết, hay gửi "báo hỏng" giả. Vì vậy nó chỉ nằm trong tệp cấu hình riêng của anh, ngoài kho, ngoài git, ngoài bản sao lưu. Không dán nó vào cuộc trò chuyện với Claude, vào tệp nào trong kho, hay gửi cho ai. Trang điều hành, nhật ký và báo cáo không bao giờ hiện địa chỉ này.

Trong tài liệu này, `<địa-chỉ-ping-của-anh>` là chỗ giữ chỗ: thay bằng địa chỉ ping thật lấy trên dịch vụ ngoài.

## Bước 1. Kiểm bản mới đã về máy host

1. Mở trang điều hành `http://127.0.0.1:8765` trên máy host.
2. Tìm thẻ có tên "Máy chủ" và đọc dòng chữ nhỏ trong thẻ.

**Làm xong sẽ thấy**: trong thẻ có câu bắt đầu bằng "Tín hiệu sống:", thường là "Tín hiệu sống: tắt (chưa đặt địa chỉ)."

Không có câu nào bắt đầu bằng "Tín hiệu sống:": máy chủ chưa tự cập nhật lên bản này. Dừng lại, chờ bản mới về rồi làm lại bước này.

## Bước 2. Chép địa chỉ ping

1. Đăng nhập trang của dịch vụ canh ngoài, mở mục canh anh đã tạo cho máy host.
2. Chép địa chỉ ping của mục đó (địa chỉ bắt đầu bằng `https://`).

Địa chỉ phải bắt đầu bằng `https://` và không có dấu `?` hay `#`. Địa chỉ khác bị coi là không hợp lệ và lính canh không gửi gì. Có dấu `/` ở cuối cũng được.

## Bước 3. Đặt địa chỉ vào tệp cấu hình riêng, bằng Notepad

Tự làm bằng Notepad. **Không nhờ ứng dụng Claude ghi tệp này**: ứng dụng Claude ghi vào `%APPDATA%` thì tệp rơi vào vùng riêng của ứng dụng đó, lính canh và máy chủ không thấy.

**Không đặt vào `C:\Kho\_DAU-NAO\cau-hinh.json`.** Tệp đó nằm trong kho và đi theo bản sao lưu. Đặt ở đó thì tín hiệu sống không bật và trang báo "khoá đặt sai chỗ".

1. Bấm phím Windows + R. Ô "Run" hiện ra.
2. Gõ đúng dòng này rồi bấm Enter:

   ```
   notepad "%APPDATA%\TrungTam\cau-hinh.json"
   ```

   **Làm xong sẽ thấy**: Notepad mở tệp. Tệp chưa có thì Notepad hỏi có tạo tệp mới không: chọn Có (Yes), Notepad mở một trang trắng.
3. Thêm khoá `tin_hieu_song_url`, giữ đúng dấu ngoặc, dấu nháy và dấu phẩy:

   - Trang trắng (tệp mới): gõ đúng như sau.

     ```json
     {
       "tin_hieu_song_url": "<địa-chỉ-ping-của-anh>"
     }
     ```

   - Tệp đã có khoá khác: thêm dấu phẩy sau khoá cuối cùng đang có, rồi thêm dòng mới trước dấu `}` cuối tệp. Ví dụ tệp đang có một khoá `gio_bao_cao`:

     ```json
     {
       "gio_bao_cao": "07:35",
       "tin_hieu_song_url": "<địa-chỉ-ping-của-anh>"
     }
     ```

     Các khoá đang có giữ nguyên, không xoá, không sửa.
4. Thay `<địa-chỉ-ping-của-anh>` bằng địa chỉ đã chép ở bước 2. Giữ hai dấu nháy kép bao quanh địa chỉ.
5. Bấm Ctrl + S để lưu, rồi đóng Notepad.

Tệp viết sai (thiếu dấu phẩy, thiếu dấu nháy) thì cả tệp bị bỏ qua, như chưa đặt gì. Lúc đó thẻ "Máy chủ" vẫn hiện "tắt (chưa đặt địa chỉ)": mở lại tệp, sửa cho đúng mẫu trên.

**Làm xong sẽ thấy** (trong khoảng một phút, tải lại trang điều hành): thẻ "Máy chủ" hiện một trong hai câu:

- "Tín hiệu sống: chưa chạy, cần chạy lại lính canh." Lính canh đang chạy là bản cũ, chưa biết gửi tín hiệu sống. Mục "Cần để ý" cũng có một dòng nhắc việc này. Làm tiếp bước 4.
- "Tín hiệu sống: bật." Lính canh đã là bản mới (máy host đã khởi động lại sau khi bản mới về). Bỏ qua bước 4, sang bước 5.

## Bước 4. Chạy lại lính canh một lần

Tự cập nhật chỉ khởi động lại máy chủ, không nạp lại lính canh. Bản lính canh mới chỉ chạy sau khi lính canh được chạy lại, nên làm bước này một lần sau khi bản này về máy host. Từ đó về sau, thêm, sửa hay xoá địa chỉ không cần chạy lại: lính canh đọc lại tệp cấu hình mỗi 30 giây.

**Không chạy lính canh từ cửa sổ lệnh của ứng dụng Claude.** Chạy từ đó thì máy chủ do lính canh dựng lại sẽ rơi vào vùng ảo hoá của ứng dụng Claude. Chỉ làm bằng Explorer như dưới đây.

Cách gọn nhất là đăng xuất rồi đăng nhập lại Windows: lối tắt trong thư mục Startup chạy lại lính canh và máy chủ. Đăng xuất thì đóng mọi chương trình đang mở. Không muốn đăng xuất thì làm như sau.

Tắt lính canh cũ:

1. Bấm Ctrl + Shift + Esc. Trình quản lý tác vụ (Task Manager) mở ra.
2. Bấm mục "Chi tiết" (Details).
   **Làm xong sẽ thấy**: bảng các tiến trình, cột đầu là "Tên" (Name).
3. Bấm chuột phải vào tiêu đề cột "Tên", chọn "Chọn cột" (Select columns), đánh dấu "Dòng lệnh" (Command line), bấm OK.
   **Làm xong sẽ thấy**: bảng có thêm cột "Dòng lệnh".
4. Tìm các dòng tên `pythonw.exe`. Chỉ chọn dòng có cột "Dòng lệnh" chứa chữ `canh-gac.pyw`.
   **Mọi dòng khác không đụng, nhất là dòng có `server.py` (đó là máy chủ).**
5. Bấm chuột phải vào dòng `canh-gac.pyw` đó, chọn "Kết thúc tác vụ" (End task), xác nhận nếu được hỏi.
   **Làm xong sẽ thấy**: dòng đó biến mất; dòng có `server.py` vẫn còn.

Không thấy dòng nào có `canh-gac.pyw`: lính canh đang không chạy, làm tiếp phần dưới. Thấy dòng `python.exe` hay `pythonw.exe` với `tu-khoi-dong.py chay`: đó là lính canh chạy từ tác vụ tự khởi động (khi đã cài theo `HUONG-DAN-TU-KHOI-DONG.md`); kết thúc dòng đó thay cho dòng `canh-gac.pyw`.

Mở lại lính canh:

1. Bấm phím Windows + R, gõ `shell:startup`, bấm Enter.
   **Làm xong sẽ thấy**: Explorer mở thư mục Startup, trong đó có `Bat-trung-tam` (tệp hay lối tắt).
2. Bấm đúp `Bat-trung-tam`.
   **Làm xong sẽ thấy**: một cửa sổ đen hiện ra rồi tự đóng.

Thư mục Startup không có `Bat-trung-tam`: mở Explorer tới `C:\Kho\_DAU-NAO\van-phong` và bấm đúp `canh-gac.pyw`.

**Làm xong sẽ thấy**: trong Trình quản lý tác vụ, mục "Chi tiết" có lại một dòng `pythonw.exe` với `canh-gac.pyw`. Trong khoảng một phút, tải lại trang điều hành: thẻ "Máy chủ" hiện "Tín hiệu sống: bật." và mục "Cần để ý" không còn dòng nhắc chạy lại lính canh. Lúc lính canh vừa tắt, mục "Cần để ý" có thể hiện "Lính canh không chạy"; dòng đó tự hết khi lính canh mới chạy.

## Bước 5. Kiểm tín hiệu đã tới

1. Tải lại trang điều hành, đọc thẻ "Máy chủ".
   **Làm xong sẽ thấy**: "Tín hiệu sống: bật. Lần gửi gần nhất vừa xong: được." (hay "… 2 phút trước: được.").
2. Mở trang của dịch vụ canh ngoài, xem mục canh của máy host.
   **Làm xong sẽ thấy**: mục canh ghi vừa nhận một lần ping.

Thấy cả hai là xong. Thẻ ghi "lỗi" hay dịch vụ ngoài không thấy lần ping nào: xem bảng dưới.

## Thẻ "Máy chủ" và mục "Cần để ý" nói gì

Câu trên thẻ "Máy chủ":

| Thẻ ghi | Nghĩa | Cần làm |
|---|---|---|
| Tín hiệu sống: bật. Lần gửi gần nhất …: được. | Đang chạy đúng | Không |
| Tín hiệu sống: bật. Chưa gửi lần nào. | Vừa bật; lính canh gửi ngay khi thấy máy chủ trả lời đúng | Chờ một phút, tải lại trang |
| Lần gửi gần nhất …: lỗi, … | Lần gửi đó lỗi; lính canh tự gửi lại sau khoảng 5 phút | Lỗi lặp lại thì xem bảng lý do lỗi dưới |
| Lần gửi gần nhất (báo hỏng) … | Máy chủ đã không trả lời liên tục từ 5 phút, lính canh báo hỏng để dịch vụ ngoài nhắn Telegram ngay | Xem máy chủ (`SO-TAY-SU-CO.md`) |
| Tín hiệu sống: tắt (chưa đặt địa chỉ). | Chưa có khoá, khoá rỗng, hay tệp cấu hình riêng viết sai | Bước 3 |
| Tín hiệu sống: tắt (khoá đặt sai chỗ …). | Khoá nằm trong `C:\Kho\_DAU-NAO\cau-hinh.json` của kho, không trong tệp riêng | Theo dòng "Cần để ý" |
| Tín hiệu sống: tắt (địa chỉ không hợp lệ). | Địa chỉ không bắt đầu bằng `https://`, hay có dấu `?`, `#` | Theo dòng "Cần để ý" |
| Tín hiệu sống: tắt (lính canh không chạy). | Lính canh không chạy nên không gửi gì; mục "Lính canh không chạy" có sẵn đã báo | Mở lại lính canh (phần "Mở lại lính canh" ở bước 4) |
| Tín hiệu sống: chưa chạy, cần chạy lại lính canh. | Đã đặt khoá nhưng lính canh đang chạy là bản cũ | Bước 4 |
| Tín hiệu sống: bật, chưa gửi được lần nào. | Đã bật hơn 10 phút mà chưa lần gửi nào được | Theo dòng "Cần để ý" |
| Tín hiệu sống: chưa biết. | Máy chủ chưa đọc được tình trạng lính canh ghi (tệp đang ghi dở hay hỏng) | Thường tự hết ở lần tải trang sau; không có dòng "Cần để ý" |

Lý do lỗi của một lần gửi:

| Thẻ ghi | Thường do |
|---|---|
| không kết nối được | Máy host mất mạng, hay dịch vụ ngoài từ chối kết nối |
| quá 10 giây không trả lời | Mạng chậm hay dịch vụ ngoài đang chậm |
| không tìm được địa chỉ máy | Mất mạng, hay tên máy trong địa chỉ gõ sai |
| dịch vụ trả mã … (ví dụ 404) | Địa chỉ sai hay mục canh đã bị xoá trên dịch vụ ngoài: chép lại địa chỉ (bước 2, 3) |
| lần gửi trước chưa xong | Lần gửi trước còn treo; lần này không gửi thêm |
| lỗi khác | Lỗi chưa xếp loại; lặp lại nhiều lần thì kiểm địa chỉ và mạng |

Mục "Cần để ý" có một dòng (mức vừa) trong bốn trường hợp: lính canh là bản cũ (chạy lại lính canh, bước 4); đã bật hơn 10 phút mà chưa gửi được lần nào (kiểm địa chỉ đã dán và mạng của máy host); khoá đặt sai chỗ (chuyển khoá sang tệp riêng, xoá khỏi tệp của kho); địa chỉ không hợp lệ (chép lại đúng địa chỉ ping). Dòng này cũng đi vào báo cáo sáng và tin Telegram của máy chủ như các mục "Cần để ý" khác. Bật, tắt vì chưa đặt, tắt vì lính canh không chạy, hay chưa biết thì không có dòng nào.

## Tắt tín hiệu sống

1. Mở tệp riêng như bước 3 (Windows + R, `notepad "%APPDATA%\TrungTam\cau-hinh.json"`).
2. Xoá dòng `"tin_hieu_song_url": ...` và dấu phẩy thừa ở dòng trên nó (nếu có), giữ đúng dạng của tệp. Lưu, đóng Notepad.

**Làm xong sẽ thấy**: trong khoảng một phút, thẻ "Máy chủ" hiện "Tín hiệu sống: tắt (chưa đặt địa chỉ)." Không cần chạy lại lính canh.

Lời gọi ngừng thì dịch vụ ngoài coi như máy host im lặng và nhắn Telegram sau khoảng 5 + 15 phút. Muốn tắt hẳn thì tạm dừng mục canh trên trang của dịch vụ ngoài.

## Lỡ lộ địa chỉ ping

Ai đó đã thấy địa chỉ (dán nhầm vào chat, vào tệp trong kho, gửi nhầm):

1. Trên dịch vụ ngoài, tạo mục canh mới, đặt chu kỳ 5 phút, ân hạn 15 phút, nối Telegram như mục cũ.
2. Chép địa chỉ ping của mục mới, thay vào khoá `tin_hieu_song_url` trong tệp riêng như bước 3. Không cần chạy lại lính canh.
3. Chờ tối đa 5 phút (lính canh gửi tới địa chỉ mới ở lần gửi kế tiếp), rồi làm bước 5 để thấy mục mới nhận ping.
4. Xoá mục canh cũ trên dịch vụ ngoài.

Địa chỉ lỡ nằm trong một tệp của kho thì xoá nó khỏi tệp đó: kho được đồng bộ và sao lưu.

## Dựng lại máy host

Tệp `%APPDATA%\TrungTam\cau-hinh.json` không vào bản sao lưu. Dựng lại máy host thì đặt lại khoá theo bước 2 và 3, lấy địa chỉ từ trang của dịch vụ ngoài (hay từ trình quản lý mật khẩu nếu anh đã cất ở đó). Xem `PHUC-HOI-HOST.md`.
