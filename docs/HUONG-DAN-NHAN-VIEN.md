# Hướng dẫn cho nhân viên: nối máy của bạn với kho Bảo Long Scrap

Làm một lần, mất khoảng 10 phút.

> Bàn Việc từ bản sau 86 không còn Syncthing và không tự lấy file nào trên máy bạn: giấy tờ muốn công ty giữ thì bạn tự đưa lên thư mục Drive của mình (nút **Mở Drive**). Bản đó chỉ phát hành khi có đường nối mới giữa máy bạn và máy chủ; tới lúc đó các bước nối máy dưới đây được viết lại.

## Dùng Bàn Việc hằng ngày: xem mục Hướng dẫn

Cách làm từng việc (mỗi bước một câu, kèm hình chỉ chỗ bấm) nằm ngay trong Bàn Việc: bấm nút **Hướng dẫn** (có dấu ?) ở góc trên bên phải. Chữ và hình của mục đó lấy từ các trang dưới đây; chỉ viết ở một chỗ này, sửa ở đây rồi dựng lại là Bàn Việc bản sau có theo:

Dành cho người duyệt và giao việc (hai mục đầu chỉ máy của người duyệt thấy, mục thứ ba và thứ tư chỉ máy của người quản lý được giao việc thấy):

1. [Tôi muốn duyệt hoặc trả lại file nhân viên gửi](huong-dan-ban-viec/01-duyet.md)
2. [Tôi muốn gửi file cho nhân viên, hoặc đưa file vào kho công ty](huong-dan-ban-viec/02-sep-gui.md)
3. [Tôi muốn giao việc cho nhân viên](huong-dan-ban-viec/03-giao-viec.md)
4. [Tôi muốn quản lý công việc của mọi người](huong-dan-ban-viec/03-quan-ly.md)

Việc hằng ngày:

5. [Tôi muốn gửi file cho công ty](huong-dan-ban-viec/04-bo-file.md)
6. [Tôi muốn biết công ty đã nhận file của tôi chưa](huong-dan-ban-viec/04-tai-lieu-cua-toi.md)
7. [Tôi muốn tìm lại một file](huong-dan-ban-viec/05-tim.md)
8. [Tôi cần xem tài liệu đang ở người khác](huong-dan-ban-viec/05-xin-tai-lieu.md)
9. [Tôi muốn gửi file cho sếp duyệt](huong-dan-ban-viec/06-gui-duyet.md)
10. [Tôi muốn xem việc trợ lý đang làm và kết quả](huong-dan-ban-viec/07-viec.md)
11. [Tôi muốn nhận và làm việc sếp giao](huong-dan-ban-viec/08-nhan-viec.md)
12. [Tôi muốn hỏi trợ lý](huong-dan-ban-viec/09-hoi-tro-ly.md)
13. [Tôi muốn nhắn tin cho đồng nghiệp](huong-dan-ban-viec/09-nhan-tin.md)
14. [Tôi muốn thêm kỹ năng cho trợ lý](huong-dan-ban-viec/10-ky-nang.md)
15. [Tôi muốn đặt tên file cho đúng](huong-dan-ban-viec/11-ten-chuan.md)

Khi gặp trục trặc:

16. [Máy báo lỗi, tôi phải làm gì?](huong-dan-ban-viec/12-bao-loi.md)
17. [Mất mạng, làm ở nhà, máy chậm thì sao?](huong-dan-ban-viec/13-mat-mang.md)
18. [Câu hỏi hay gặp](huong-dan-ban-viec/14-hoi-dap.md)

Mới dùng và tìm hiểu thêm:

19. [Bàn Việc là gì?](huong-dan-ban-viec/15-la-gi.md)
20. [Tôi muốn chuẩn bị máy lần đầu](huong-dan-ban-viec/16-lan-dau.md)
21. [Công ty thấy gì ở máy tôi? Dữ liệu của tôi đi đâu?](huong-dan-ban-viec/17-bao-mat.md)
22. [Các từ hay gặp nghĩa là gì?](huong-dan-ban-viec/18-tu-ngu.md)

Phần còn lại của trang này chỉ nói việc cài và nối máy lần đầu.

## 1. Cài Bàn Việc bằng một tệp

Người điều hành gửi bạn một tệp `Cai-Ban-Viec.exe`. Chỉ cần tệp đó, làm trên máy làm việc (Windows 10 64-bit trở lên):

1. Bấm đúp `Cai-Ban-Viec.exe` (chỉ chạy tệp do chính người điều hành gửi trực tiếp cho bạn). Windows hiện bảng xanh thì bấm **More info**, rồi **Run anyway**.
2. Tệp cài tự đặt Bàn Việc vào `%LOCALAPPDATA%\BanViec`, kèm Syncthing chạy ẩn để đồng bộ, và thêm lối tắt "Bàn Việc" trên Desktop. Không cần quyền quản trị, không phải mở hay chỉnh gì trong Syncthing.
3. Bấm đúp một lần là đủ: cửa sổ nhỏ "Đang cài Bàn Việc" hiện trong lúc chép, chừng một phút. Lỡ bấm lại thì chỉ cửa sổ đang có hiện lên, không cài hai lần, không có hộp báo lỗi.
4. Windows hỏi về tường lửa cho Syncthing thì bấm **Hủy** (Cancel); Bàn Việc vẫn nối được.
5. Bàn Việc hiện cửa sổ "Đã gửi yêu cầu nối máy này tới máy chủ" kèm mã máy 7 ký tự. Để nguyên cửa sổ đó.

Máy đã cài Bàn Việc từ trước: bấm đúp `Cai-Ban-Viec.exe` cũng được; nó tự thay bản đang cài, giữ nguyên mật khẩu và thư mục làm việc.

Máy Mac: chưa có Bàn Việc cho Mac; cài Syncthing như cách cũ và nhờ người điều hành nối giúp.

## 2. Báo người điều hành

Nhắn người điều hành mã máy 7 ký tự, kèm tên bạn muốn dùng làm tên thư mục (không dấu, không khoảng trắng, ví dụ `Lan` hoặc `Minh-Anh`). Người điều hành duyệt máy của bạn trên trang điều hành (mục Cần để ý, nút "Duyệt máy này").

Chờ quá mười phút chưa được duyệt thì cửa sổ đổi lời: cứ để máy bật và cửa sổ mở, được duyệt là Bàn Việc tự chạy tiếp. Bấm "Thôi, để sau" thì Bàn Việc chưa chạy; lần sau bấm đúp lối tắt "Bàn Việc" trên Desktop để làm tiếp.

## 3. Bàn Việc tự chạy tiếp

Một hai phút sau khi được duyệt, Bàn Việc tự nối thư mục làm việc rồi báo "Đã cài xong Bàn Việc" kèm chỗ của thư mục làm việc; bấm OK là cửa sổ chính mở ra. Bàn Việc chỉ báo câu đó khi đã lưu được cài đặt; chưa lưu được thì nó nói rõ và lần mở sau làm tiếp.

Cửa sổ "Đường đồng bộ của máy này chưa lên" hiện ra thì cứ để nó mở: Bàn Việc tự thử lại, hay bấm **Thử lại**. Quá mười phút vẫn vậy thì nhắn người điều hành. Bàn Việc không bắt bạn chọn thư mục nào.

- Bàn Việc tự chạy mỗi khi bật máy (đã bật sẵn). Muốn tắt: Cài đặt > Ứng dụng khởi động, hay Trình quản lý tác vụ > Khởi động, tắt dòng có chữ Tram (đó là Bàn Việc). Tắt rồi thì bật máy xong chưa có đồng bộ, tới khi bạn mở Bàn Việc.
- Đóng cửa sổ thì Bàn Việc vẫn trực ngầm. Mở lại bằng lối tắt "Bàn Việc" trên Desktop.
- Đồng bộ đi qua Internet, kể cả khi máy ngồi cùng văn phòng với máy chủ: mất Internet thì tạm ngừng, có lại là tự đồng bộ tiếp.

## 4. Lấy mật khẩu

Cửa sổ Bàn Việc hỏi mật khẩu (của Bàn Việc, không phải màn hình khoá của Windows) ghi tên bàn và tên máy của bạn, dạng "Bàn ..., máy ...". Báo hai thứ đó cho người điều hành để nhận một mật khẩu tạm. Gõ mật khẩu tạm, rồi viết tên của bạn (ví dụ Nguyễn Thị Lan) và đặt một mật khẩu mới; từ lần sau chỉ mật khẩu mới dùng được.

Vào xong là một trang duy nhất: tên bạn ở giữa, quanh đó ba vòng tròn, mỗi vòng một việc và một nút (**Bỏ file vào Drive**, **Tìm tài liệu**, **Việc của tôi**); ô **Hỏi trợ lý** ở trên cùng. Mọi thứ khác nằm trong nút **Thêm** ở góc trên bên phải, cùng hai nút **Đăng xuất** và **Thoát Bàn Việc**.

Thử bằng cách tạo một file bất kỳ trong thư mục làm việc; vài giây sau nó đã ở kho trung tâm.

## 5. Dùng hằng ngày

- Làm việc bình thường trong thư mục đó. Lưu file là file tự về kho, không cần bấm gì.
- Máy tắt hay mất mạng không sao; có mạng lại là đồng bộ tiếp.
- Lỡ xoá nhầm file trên Drive: mở **Thùng rác** của Google Drive để khôi phục (Google giữ 30 ngày). Không còn ở đó, hay muốn bản cũ hơn, thì báo người điều hành: máy chủ giữ bản đã lấy về.
- Tài liệu người khác chia sẻ cho bạn trên Drive: bấm **Mở Drive của tôi** ở trang chính, rồi xem mục **Được chia sẻ với tôi** của Google Drive.
- Bàn Việc chạy ngầm: bấm biểu tượng Bàn Việc cạnh đồng hồ (không thấy thì bấm mũi tên ^) để mở. Từ bản 92 biểu tượng là một lõi sáng với ba chấm màu, và đổi theo tình hình: màu xám là đang mất kết nối, lõi nhấp nhẹ là trợ lý đang làm việc, thêm một chấm trắng ở góc là có việc mới. Rê chuột vào biểu tượng để đọc cùng điều đó bằng chữ.
- Gmail của bàn (từ bản 65): mỗi bàn dùng đúng một Gmail dạng `bls.<họ và tên>@gmail.com`, họ và tên viết liền, không dấu, chữ thường, ví dụ Võ Ngọc Cường dùng `bls.vongoccuong@gmail.com`. Phải dùng đúng y hệt Gmail này, vì thư mục của bạn trên Drive công ty chỉ chia sẻ cho đúng Gmail đó. Máy đang đăng nhập Drive bằng Gmail khác thì Bàn Việc hiện màn Chuẩn bị máy và nói rõ phải đăng nhập bằng tài khoản nào. Chưa có Gmail đó thì tạo trên trang Google: gõ đúng tên người dùng `bls.<họ và tên>` (có dấu chấm sau bls), tự đặt mật khẩu (Bàn Việc không hỏi, không giữ mật khẩu này), rồi báo người điều hành.
- Làm việc trên Google Drive: đăng nhập Gmail của bàn (`bls.<họ và tên>@gmail.com`), làm trong thư mục mang tên bạn trong thư mục công ty (tạo Docs, Sheets hay tải file lên). Máy chủ tự lấy về, trong giờ làm cứ 15 phút một lần, giữ cả bản cũ; đừng để giấy tờ công việc ngoài thư mục đó, máy chủ không thấy. Xoá file trên Drive thì máy chủ vẫn giữ bản đã lấy về và báo người điều hành khi xoá nhiều.
- Màn An Giang (bấm **Thêm**, chọn **Việc**, rồi thẻ **An Giang**; chỉ có khi người điều hành cho bàn bạn dùng; bàn chỉ được xem thì không sửa được gì): bản đồ và danh sách 105 xã, phường, đặc khu. Bấm một xã để đánh dấu đã gửi email, đã chốt hợp đồng, ghi số điện thoại, email, ghi chú rồi bấm Lưu; máy chủ ghi lại và mọi bàn được xem đều thấy. Mục Máy chủ đề xuất ở đầu màn gợi ý xã nào nên gọi lại, gửi lại, gửi ngay, tìm email; bấm vào một đề xuất để chỉ xem các xã đó, theo thứ tự nên làm (từ bản 54). Việc người điều hành giao từ đề xuất nằm trong Việc được giao, kèm danh sách xã. Gọi hay nhắn xã xong thì bấm Hôm nay ở ô Liên hệ lần cuối; xã hẹn ngày thì ghi ô Hẹn liên hệ lại, tới ngày máy chủ nhắc; xã không muốn làm thì đánh dấu Xã từ chối (từ bản 55). Đánh dấu trên app An Giang cũ cũng được: hai bên tự khớp.
- Bàn Việc chỉ lấy file bạn tự để vào thư mục làm việc. File lưu ra Desktop, Tài liệu hay Tải về thì không lấy (từ bản 40); cần cho công việc thì bỏ vào thư mục Gửi lên máy chủ (lối tắt trên Desktop). Chưa gửi thì chưa lên: bỏ nhầm thì lấy ra. Bàn Việc tự gửi mỗi ngày lúc 16:30 (máy tắt lúc đó thì gửi khi mở lại); Gửi rồi thì file chuyển đi, danh sách nằm trong `_Đã gửi lên máy chủ.txt`; gửi file trùng tên với file đã gửi thì không đè, file mới thêm (2) vào tên (từ bản 51). File đang nằm trong Zalo hay Tải về: bấm chuột phải vào file, chọn Gửi tới (Send to), Gửi lên máy chủ; file được chép vào đó, bản gốc để nguyên. Đừng bỏ file thẳng vào thư mục làm việc: ở đó file lên máy chủ ngay. Từ bản 59, mục Đã gửi gần đây ở màn Gửi file lên máy chủ ghi từng file: đang chờ máy chủ nhận, hay máy chủ đã nhận (máy chủ ký biên nhận khi nhận đủ, đúng nội dung). Gửi nhầm thì bấm Rút lại: máy chủ thu hồi bản của đúng lần gửi đó vào khu cách ly (không còn trong tìm kiếm), file của bạn chỉ cất về `_Đã rút lại` khi máy chủ xác nhận. File đang đồng bộ dở cũng rút được: máy chủ ghi lệnh trước, file tới là thu hồi ngay.
- Mỗi bàn chỉ tìm và lấy được giấy tờ của mình, thư mục Chung và các mảng được giao (kế toán: chứng từ; bàn làm hợp đồng: hợp đồng). Giấy tờ mảng khác không hiện ra, kể cả tên.
- Tài liệu công ty trên Google Drive (thư mục của bạn trong thư mục công ty): cứ làm trên Drive bằng Gmail của bàn (`bls.<họ và tên>@gmail.com`), máy chủ tự lấy về, không cần nối hay bấm gì trên Bàn Việc (từ bản 58).
- Tài liệu người nghỉ việc giao lại cho bạn qua Google Drive: người điều hành bật cho bàn bạn trước (không thì không có mục này). Bấm tên bạn, chọn **Máy này**, tới mục Google Drive của tôi, bấm Nối Google Drive và đăng nhập (chỉ đọc), rồi bấm Lấy cạnh tài khoản của người giao lại tài liệu cho bạn (Bàn Việc liệt kê những người đã chia sẻ cho bạn). Chỉ thư mục của tài khoản đó được chép về máy chủ; Drive riêng của bạn, file người khác chia sẻ cho bạn và thư mục Drive công ty thì không lấy. Tài khoản kia đóng rồi tài liệu vẫn còn. Người giao lại gửi bạn link một thư mục trên Drive thì, sau khi nối, dán link đó vào ô dán link thư mục trong cùng mục rồi bấm Lấy thư mục này: chỉ thư mục đó được lấy, không lấy gì khác trong Drive của bạn.
- Ghi đè nhầm, hay file xoá đã quá ba mươi ngày: máy chủ giữ bản cũ 90 ngày; báo người điều hành để lấy lại.

## Không để vào thư mục này

Mật khẩu, mã đăng nhập, cookie, file `.env`, khoá riêng: những thứ đó có kho mật khẩu riêng; file có tên như vậy sẽ bị cảnh báo trên trang của kho. Cũng đừng để ảnh chụp giấy tờ tuỳ thân hay chép `BanViec.exe` vào đây: mọi thứ trong thư mục làm việc đều về trung tâm.

## Thêm kỹ năng cho Claude của bạn

Kỹ năng là một thư mục có file `SKILL.md` ghi cách làm một loại việc (ví dụ cách soạn báo giá), có thể kèm mẫu. Bạn đã có kỹ năng dùng với Claude thì dùng lại được nguyên thư mục đó.

1. Trong thư mục làm việc, tạo thư mục `_ky-nang` (có gạch dưới ở đầu).
2. Chép thư mục kỹ năng vào đó. Tên thư mục kỹ năng viết thường, không dấu, nối bằng gạch ngang, ví dụ `_ky-nang\bao-gia\SKILL.md`.
3. Xong. Không phải bấm tải lên: thư mục tự đồng bộ về trung tâm, và Bàn Việc trên máy bạn dùng kỹ năng đó từ việc kế tiếp.

Kỹ năng của bạn chỉ chạy trên Claude của bạn. Người điều hành thấy danh sách kỹ năng của từng người trên trang điều hành; kỹ năng nào hay, anh ấy đưa thành kỹ năng chung cho cả công ty. Kỹ năng chỉ nên gồm file chữ (`.md`, `.txt`, `.csv`); file chạy được không được chép sang phần chung và Claude trong Bàn Việc cũng không chạy chúng.

## Để Claude tự nhận việc

Dùng hằng ngày (nhận việc, kết quả nằm đâu, khi có trục trặc): xem `DUNG-HANG-NGAY.md`.

Bàn Việc tự cài Claude Code cho bạn: bạn không phải tải hay cài gì. Máy đã có Claude Code bản cũ thì Bàn Việc có thể thay bằng bản mới.

Công ty đã cấp cho bạn một tài khoản Claude thì đăng nhập Claude là bắt buộc, ngay sau khi bạn vào Bàn Việc:

1. Gõ mật khẩu Bàn Việc của bạn (đã đặt ở mục 4). Quên thì nhờ người điều hành cấp lại.
2. Bàn Việc chưa cài xong Claude Code thì hiện màn "Đang cài Claude Code". Chờ vài phút, máy cần có mạng. Trong lúc chờ, bấm "Chuẩn bị máy làm việc" để làm phần Google Drive (nếu có nút này).
3. Màn "Đăng nhập Claude" hiện ra: bấm nút **Đăng nhập Claude**. Một cửa sổ đen của Claude sẽ mở cùng trình duyệt. Bạn đăng nhập trong trình duyệt. Nếu trình duyệt hiện một mã, chép mã đó dán vào cửa sổ đen rồi bấm Enter. Đăng nhập xong thì màn này tự tắt.
4. Chưa có tài khoản Claude thì bấm "Chưa có tài khoản Claude? Nhắn người điều hành".

Công ty chưa cấp tài khoản Claude cho bạn thì Bàn Việc không chặn màn hình: bạn vẫn gửi, lấy giấy tờ và làm sổ sách như thường, chỉ có thanh nhắc đỏ ở đầu màn hình kèm nút nhắn người điều hành.

Claude đăng xuất hay hết hạn: thanh nhắc đỏ hiện ở đầu màn hình. Bấm **Đăng nhập Claude** trên thanh để đăng nhập lại; trợ lý nghỉ tới lúc đó, việc khác vẫn chạy.

Claude đã đăng nhập thì có việc mới là Bàn Việc nhận, nhờ Claude làm, rồi lưu kết quả vào thư mục làm việc. Không phải mở lại Bàn Việc. Đóng cửa sổ thì Bàn Việc vẫn trực ngầm; muốn Bàn Việc nghỉ thì bấm **Thêm** ở góc trên bên phải, chọn Thoát Bàn Việc.

Chạy nhiều tác nhân, mỗi tác nhân một vai (người điều hành soạn vai trong `Chung\Claude\vai`): Thoát Bàn Việc, mở `%LOCALAPPDATA%\BanViec\tram.json` (máy cài kiểu cũ: `tram.json` nằm cạnh `BanViec.exe`) bằng Notepad, sửa dòng `tac_nhan`, ví dụ `"tac_nhan": [{"ten": "claude-1", "vai": "bao-gia"}, {"ten": "claude-2"}]`, rồi mở lại Bàn Việc (lối tắt trên Desktop; máy cài kiểu cũ: bấm đúp `BanViec.exe`). Tác nhân thiếu vai hay thiếu kỹ năng thì không chạy, và cửa sổ Bàn Việc ghi rõ thiếu gì.

Muốn cài lại thì Thoát Bàn Việc, xoá file `%LOCALAPPDATA%\BanViec\tram.json` (máy cài kiểu cũ: `tram.json` nằm cạnh `BanViec.exe`), rồi mở lại Bàn Việc. Máy đã có Python thì vẫn chạy được bản cũ: `python tram.py C:\BaoLongScrap`.

Bàn Việc chỉ cho Claude đọc và ghi trong thư mục làm việc của bạn. Claude trong Bàn Việc không chạy được lệnh, không lên mạng, không dùng thư hay ứng dụng nào khác của bạn. Việc cần văn bản hay bảng tính thì Bàn Việc tự dựng file Word (.docx) và Excel (.xlsx), nằm cạnh file nguồn .md và .csv mà Claude viết. Muốn sửa thì sửa thẳng file Word, hoặc giao việc sửa và Bàn Việc dựng bản mới (tên có thêm "(ban 2)", viết không dấu); Bàn Việc không ghi đè file bạn đã có. File Word và Excel có sẵn thì Bàn Việc đọc được: giao việc "sửa điều khoản trong hợp đồng X" là có bản mới nằm cạnh file gốc, file gốc giữ nguyên. Bản mới theo kiểu trình bày chung của Bàn Việc, nên logo và kiểu chữ riêng của file gốc phải tự thêm lại.
