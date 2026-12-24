# Sao lưu kho Bảo Long Scrap

Máy chủ (`van-phong/server.py`, toà **Sao Lưu** và toà **Cloud**) chép `C:\Kho` ra nơi nhận bằng rclone: Google Drive của một tài khoản sao lưu riêng (chính, luôn mã hoá), ổ cứng ngoài nhãn `SAOLUU` (thêm sau, bản thứ hai). rclone đã cài sẵn trên máy host. Dựng lại cả máy host từ bản sao lưu: `docs/PHUC-HOI-HOST.md`.

Bốn điều không đổi:

- Chỉ chép một chiều từ kho ra (`rclone copy`). Không bao giờ ghi vào `C:\Kho`, không bao giờ xoá gì ở đích, kể cả khi lỗi. Tệp bị sửa thì bản cũ chuyển vào `Kho-cu/<ngày-giờ>` ở đích.
- **Google Drive chỉ nhận dữ liệu đã mã hoá.** Mọi lệnh chép, thử khôi phục và kiểm với Drive đi qua remote mã hoá `saoluu-ma` (rclone crypt). Chưa có remote đó, hay có mà không phải loại crypt, thì máy chủ không chép gì lên Drive. Không có cấu hình nào tắt được điều này.
- Mỗi nơi nhận có sổ riêng. Lượt chỉ tính là đạt khi rclone trả mã 0. Google Drive đạt không làm ổ ngoài đạt, và ngược lại.
- Sao lưu tự động hằng đêm chỉ chạy cho nơi nhận đã **thử khôi phục** đạt. Bản sao lưu chưa thử khôi phục thì chưa tính là có. Với Google Drive, khi người điều hành đã chọn nơi nhận (đăng nhập tài khoản sao lưu) và tạo khoá, phòng tự chép lượt đầu, tự thử khôi phục, và chỉ khi thử đạt mới tự bật sao lưu tự động (mục Lượt đầu). Ổ ngoài (không mã hoá) thì người điều hành tự thử và tự bật.

## Chép những gì

Luật lọc ở `BK_LOC`, `BK_TAI_TAO` và `BK_LOC_CLOUD` (`van-phong/thienkhu/may_chu/nen.py`), không phân biệt hoa thường. Thêm vào đó, ngay trước mỗi lượt máy chủ tự đi khắp phạm vi chép và bỏ theo đúng đường dẫn mọi tệp hay **thư mục** có tên giống bí mật, so sau khi bỏ dấu tiếng Việt: "Mật Khẩu\gmail.txt", "MẬT-KHẨU ngân hàng.txt", "sepay.KHOA" đều bị giữ lại. Danh sách tên là một, dùng chung với cảnh báo trên trang (`SENS`, `SENS_DUOI` trong `nen.py`).

Đo trên kho thật ngày 21/11/2026 (liệt kê bằng rclone với đúng bộ lọc này): kho có 38.825 tệp (1,65 GB); Google Drive nhận **307 tệp, 7,0 MB**; ổ ngoài nhận 315 tệp (thêm 8 tệp mã băm mật khẩu Bàn Việc); trong phạm vi không có tên nào giống bí mật. Phân loại đầy đủ và lý do: `docs/PHUC-HOI-HOST.md`.

| Chép | Không chép |
|---|---|
| Thư mục các bàn trong `Nhan-vien`: tệp làm việc, `_ky-nang`, hộp thư `_hop-thu` (việc, trạng thái, kỹ năng gửi lên, quy trình) | Dựng lại được: mã trong `_DAU-NAO` (nằm trên GitHub), `_DAU-NAO\app` (OCR, bản dựng), bản Bàn Việc và rclone phát cho các bàn (`Chung\Claude\tram`, `Chung\Claude\cong-cu`, `_hop-thu\cap-nhat`): `cong-cu\phat-hanh.py` dựng lại |
| `Chung` (hướng dẫn, kiến thức, kỹ năng và vai chung), `Luu-tru` (kể cả `Luu-tru\_Khoi-phuc`: bản đã lấy ra từ Lịch sử phiên bản, thư mục chỉ tài khoản chạy máy chủ và quản trị máy mở được; lên Drive thì mã hoá như mọi thứ khác), `DIEU-LE.md`, `SO-TAY.md`, `_MausBot` | Cấu hình công cụ có thể giữ khoá hay phiên làm việc: mọi thư mục `.claude` |
| Trong `_DAU-NAO`: `Nhat-ky` (sự kiện, quyết định, kế hoạch, sổ sao lưu...), `Bao-cao`, các tệp ở gốc (`cau-hinh.json`, `doi-hinh.md`...) | Sổ mục lục đang mở `Nhat-ky\muc-luc.db`: chép bản chụp nhất quán `muc-luc-anh.db` thay vào (máy chủ chụp ngay trước mỗi lượt, và tự dựng lại sổ từ bản chụp khi khôi phục) |
| | Tạm: `Cho-xoa`, thư mục riêng của Syncthing (`.stversions`, `.stfolder`), tệp tạm (`~$*`, `*.partial`) |
| | Tệp hay thư mục tên giống bí mật (cookie, mật khẩu, token, khoá riêng, `*.khoa`, `rclone.conf`...) |
| | **Riêng Google Drive:** `Luu-tru\Mat` (kho mật) và mã băm mật khẩu Bàn Việc (`_hop-thu\tai-khoan` do máy chủ cấp, `_hop-thu\mat-khau` do người dùng tự đặt). Ổ ngoài vẫn giữ những thứ này. |

Bí mật của máy (`%APPDATA%\TrungTam`, `rclone.conf`, khoá của Syncthing) nằm ngoài kho nên không bao giờ được chép: chúng được giữ riêng theo `docs/PHUC-HOI-HOST.md`.

## Chuẩn bị (người điều hành làm một lần, trước khi nối)

1. **Tài khoản Google riêng cho sao lưu**, công ty giữ: mật khẩu mạnh, bật xác minh hai bước, email và số điện thoại khôi phục là của công ty, in mã dự phòng cất cùng khoá sao lưu. Không dùng tài khoản đang chứa tài liệu làm việc.
2. **Ứng dụng Google riêng của công ty** (bắt buộc: máy chủ không nối bằng ứng dụng chung của rclone). Ứng dụng chung mà rclone dùng sẵn đang bị Google ngừng trong năm 2026, báo trước 90 ngày ([rclone.org/drive](https://rclone.org/drive/), [thông báo của rclone](https://forum.rclone.org/t/google-drive-and-google-photos-users-action-required/54005/)). Quyền của bản sao lưu gắn với ứng dụng đã tạo ra nó: đổi ứng dụng về sau thì máy không thấy các bản đã có nữa.
   1. Vào [console.cloud.google.com](https://console.cloud.google.com) bằng tài khoản sao lưu, tạo một project (ví dụ `bao-long-sao-luu`).
   2. Bật **Google Drive API** cho project đó.
   3. Mở **Google Auth Platform** (mục APIs & Services → OAuth consent screen cũng dẫn tới đó), bấm **Get started**: tên ứng dụng (ví dụ `Bao Long sao luu`), email hỗ trợ, đối tượng **External**, email liên hệ, rồi Create. Sang mục **Audience** bấm **Publish app** (trạng thái In production). Để ở Testing thì quyền tự hết sau 7 ngày và sao lưu sẽ hỏng mỗi tuần. `drive.file` là quyền không nhạy cảm nên không phải chờ Google duyệt.
   4. Mục **Clients** → **Create client** → loại **Desktop app** → Create. **Tải JSON ngay trong hộp thoại vừa hiện**: Google chỉ cho xem và tải mã bí mật của client một lần, lúc tạo. Lỡ đóng thì mở client đó, thêm mã bí mật mới (Add secret) rồi tải lại.
   5. Lưu tệp đó thành `%APPDATA%\TrungTam\google-oauth.json` trên máy host (Win+R, gõ `%APPDATA%\TrungTam`). Windows đang ẩn đuôi tệp thì chỉ gõ `google-oauth`, kẻo thành `google-oauth.json.json`. Cất thêm một bản trong trình quản lý mật khẩu: khôi phục từ máy khác cần đúng ứng dụng này. Máy chủ chỉ đưa nó cho rclone lúc nối; Claude không đọc tệp này.
   6. Mở toà **Cloud** trên trang điều hành: thẻ phải ghi "Đã thấy ứng dụng Google riêng của công ty (google-oauth.json)" và có nút **Đăng nhập Google Drive** (máy chủ dò lại mỗi phút). Thẻ ghi chưa có tệp, tệp sai loại hay đọc không được thì sửa theo lời thẻ; khi đó nút đăng nhập không hiện.

## Nối Google Drive

1. Trên trang điều hành của máy host, bấm toà **Cloud**, rồi **Đăng nhập Google Drive**.
2. Trình duyệt mở trang của Google. **Chọn đúng tài khoản sao lưu** (bấm "Dùng tài khoản khác" nếu trình duyệt đang đăng nhập tài khoản khác), rồi bấm cho phép. Có 5 phút.
3. Thẻ ghi "Đã nối Google Drive, chưa tạo khoá mã hoá". Chưa có gì được chép: Drive chỉ nhận dữ liệu đã mã hoá.

Điều cần biết về quyền `drive.file`:

- rclone thấy và sửa được **mọi tệp do chính ứng dụng đó tạo** trong tài khoản này, không thấy tệp khác (tệp tải lên bằng tay, tài liệu của người khác).
- Quyền này **không gói trong một thư mục**: nếu cùng tài khoản đó từng dùng cùng ứng dụng cho việc khác thì những tệp đó cũng trong tầm tay. Đó là lý do dùng tài khoản riêng chỉ để sao lưu.
- Ai giữ được máy host thì cũng xoá được bản sao lưu trên Drive bằng quyền này. Bản ổ ngoài rút ra cất riêng là chỗ dựa khi đó.
- Mã truy cập nằm trong `%APPDATA%\rclone\rclone.conf` của tài khoản Windows chạy máy chủ: ngoài kho, không đồng bộ, máy chủ không đọc (chỉ hỏi rclone tên và loại các remote), và mọi lần chạy rclone của máy chủ đều ghim đúng tệp này. Tệp đó chỉ được che sơ, nên khoá màn hình và mật khẩu Windows của máy host là lớp bảo vệ của nó.
- Không nối từ cửa sổ dòng lệnh mở trong ứng dụng Claude trên máy host: ứng dụng đó đóng gói kiểu MSIX nên rclone ở đó ghi vào một `rclone.conf` khác mà máy chủ không thấy. Máy chủ dò ra các tệp như vậy (chỉ biết có, không đọc) và nêu ở mục Cần để ý; xem `docs/SO-TAY-SU-CO.md`, mục Cấu hình rclone lạc chỗ.
- Mỗi ngày máy chủ hỏi Drive một lần (liệt kê gốc Drive, chỉ thấy thư mục do chính nó tạo): kết nối còn sống không, và gốc có thư mục bản rõ nào không. Thẻ Cloud ghi nối từ bao giờ và lần gần nhất vào được Drive; vào được sau hơn 7 ngày kể từ lúc nối là bằng chứng ứng dụng không ở chế độ Testing.
- Đổi tài khoản: **Ngắt Google Drive** (bấm hai lần) rồi nối lại. Ngắt không xoá gì trên Drive và giữ nguyên remote mã hoá. Thu hồi hẳn quyền: gỡ ứng dụng ở [myaccount.google.com/permissions](https://myaccount.google.com/permissions) của tài khoản sao lưu.

## Mã hoá (bắt buộc với Google Drive)

`rclone crypt` mã hoá nội dung, tên tệp và tên thư mục trước khi lên Drive (cỡ tệp và giờ sửa vẫn lộ). Trên Drive chỉ có một thư mục `BaoLong-MaHoa` chứa những tên vô nghĩa; ai vào được tài khoản Google cũng không đọc được gì. Khoá do người điều hành tạo và giữ; máy chủ, trang và Claude không bao giờ thấy khoá.

**Tạo khoá** (một lần, sau khi nối Google Drive):

1. Trên máy host bấm đúp `C:\Kho\_DAU-NAO\cong-cu\Tao-khoa-sao-luu.cmd` (mở cửa sổ riêng; không chạy từ trong ứng dụng Claude). Cách tay: mở cửa sổ cmd thường (Win+R, gõ `cmd`), rồi:
   ```
   cd /d C:\Kho\_DAU-NAO
   python cong-cu\khoa-sao-luu.py tao
   ```
2. Máy in ra một khoá 32 ký tự dạng `XXXX-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX-XXXX` (bảng chữ không có I, L, O, U nên khó đọc nhầm). **Chép ra hai chỗ ngoài máy host**: một tờ giấy cất két (ghi kèm tài khoản Google sao lưu, ngày tạo), và trình quản lý mật khẩu. Không chụp ảnh, không gửi qua chat hay email, không lưu trong kho.
3. Gõ lại khoá từ tờ giấy (gõ không hiện; chữ thường, thiếu gạch đều được). Khớp thì máy tạo remote `saoluu-ma` (crypt, bọc `saoluu:BaoLong-MaHoa`) trong cấu hình rclone của máy chủ; ba lần không khớp thì không tạo gì. Bấm Enter để xoá màn hình.
4. Không cần bấm gì thêm: trong vòng một phút phòng tự chép lượt đầu, rồi tự thử khôi phục (mục dưới).

Lệnh `tao` chỉ chạy trong cửa sổ do người điều hành tự mở (không chạy qua trợ lý hay đường ống, để khoá chỉ hiện trên màn hình đó), không chạy trong vùng ảo hoá của ứng dụng đóng gói, không bao giờ tạo đè khi đã có `saoluu-ma`, và không tạo khi thư mục `BaoLong-MaHoa` trên Drive đã có bản sao lưu (khoá mới viết vào đó sẽ lẫn với bản của khoá cũ).

**Kiểm khoá đã cất, từ một máy khác** (ngay sau lượt sao lưu đầu, và mỗi quý): cài Python và rclone trên máy đó, chép `cong-cu\khoa-sao-luu.py` và tệp `google-oauth.json` đã cất sang, rồi:
```
python khoa-sao-luu.py kiem --ung-dung google-oauth.json
```
Trình duyệt mở trang Google: chọn tài khoản sao lưu. Gõ khoá **từ tờ giấy**. Máy dùng một cấu hình rclone tạm (không đụng cấu hình sẵn có của máy đó), giải mã tệp kiểm tra và so SHA-256 với mã băm đi cùng nó; ra "ĐẠT: khoá đúng" là khoá đã cất dùng được. Xong thì cấu hình tạm bị xoá. Thêm `--khoi-phuc D:\KhoiPhuc` (thư mục trống, ngoài kho) để chép toàn bộ bản mới nhất về và so từng tệp với bản trên Drive. Lệnh từ chối thư mục nằm trong kho hay trong thư mục Syncthing: khôi phục vào đó thì Syncthing đưa cả bản sao lưu về máy nhân viên.

**Máy host dựng lại** (máy cũ hỏng): sau khi nối lại Google Drive bằng đúng tài khoản sao lưu, chạy `python cong-cu\khoa-sao-luu.py nhap` và gõ khoá đã cất: máy thử giải mã bản đang có trên Drive, mở được thì mới tạo lại `saoluu-ma` với đúng khoá đó. **Không dùng `tao`** lúc này (lệnh cũng tự từ chối vì Drive đã có bản mã hoá). Sổ sao lưu khôi phục từ bản sao lưu luôn chậm một lượt so với Drive (sổ nằm trong chính bản sao lưu): **Thử khôi phục** nhận tệp kiểm tra của lượt sau khi nó ghi sau lượt sổ biết và khớp mã băm đi cùng nó. Toàn bộ các bước: `docs/PHUC-HOI-HOST.md`.

**Đổi khoá**: không có lệnh tự đổi. Muốn đổi (ví dụ nghi lộ khoá): dùng một thư mục mã hoá mới với khoá mới, chép lại từ đầu (vài MB), thử khôi phục đạt, rồi người điều hành tự xoá thư mục cũ trên Drive. Làm cùng người phụ trách kỹ thuật.

**Mất khoá** là mất mọi bản sao lưu trên Drive: không ai, kể cả Google, mở lại được. Vì vậy khoá phải nằm ở hai chỗ, và phải kiểm từ máy khác.

## Lượt đầu, thử khôi phục, bật tự động

Với Google Drive, phòng tự làm ba bước dưới khi Drive đã nối và đã có khoá mã hoá (`saoluu-ma` loại crypt), không cần ai bấm:

- chép lượt đầu (chỉ lên Drive, không ra ổ ngoài); xong mới
- thử khôi phục từ Drive; **chỉ khi đạt** mới
- bật sao lưu tự động hằng đêm, và gửi tin báo người điều hành.

Bước nào không đạt thì thử lại sau một giờ, tối đa ba lần; quá ba lần thì dừng, thẻ ghi bước nào dừng và nút cần bấm sau khi xem lỗi. Thử khôi phục không đạt thì không bao giờ tự bật. Người điều hành đã bấm **Tắt sao lưu tự động** thì phòng không tự bật lại. Có thư mục bản rõ trên Drive thì phòng không tự làm gì. Các nút dưới đây vẫn dùng được bất cứ lúc nào; ổ ngoài thì luôn làm bằng tay.

1. Toà **Cloud** (hay toà **Sao Lưu**) → **Sao lưu ngay**. Thẻ ghi giờ bắt đầu, kết thúc, số tệp đã chép, hoặc lý do hỏng.
2. **Thử khôi phục**. Máy chủ:
   - chép hai tệp từ bản sao lưu về một thư mục mới `C:\Kho\_DAU-NAO\Cho-xoa\thu-khoi-phuc\<ngày-giờ>-cloud`: `kiem-sao-luu.txt` (tệp kiểm tra phòng tự ghi trước mỗi lượt, so SHA-256 với mã băm lúc sao lưu) và `DIEU-LE.md` (so SHA-256 với tệp gốc). Cả hai phải đọc được, không tệp nào lệch mã băm, và ít nhất một tệp khớp. Tệp gốc đã sửa sau lượt sao lưu thì không có gì để so: tệp đó nằm ngoài phạm vi so (như kiểm toàn bộ bên dưới), và kết quả ghi rõ "1 tệp mẫu chưa so mã băm" kèm lý do.
   - kiểm toàn bộ: mọi tệp trong phạm vi chép, chưa sửa từ lúc lượt đó bắt đầu, phải có trên Drive và khớp mã băm (`rclone cryptcheck`: so mã băm của bản mã hoá, không tải về, không ghi tệp rõ nào ra đĩa). Với ổ ngoài là `rclone check`.
   - tệp nào rclone không so được mã băm (chỉ so được cỡ) thì chưa xác minh: rclone vẫn trả mã 0 và vẫn đếm tệp đó vào số "matching files" (in riêng dòng "N hashes could not be checked"). Máy chủ trừ chúng ra khỏi số khớp; còn một tệp như vậy thì lần thử là **chưa xác minh**, không tính là đạt: thẻ ghi "chưa xác minh (... kiểm toàn bộ: X tệp khớp mã băm, N tệp chưa xác minh): N tệp chỉ so được cỡ, chưa xác minh nội dung bằng mã băm", có tin báo, không tự bật sao lưu tự động, mục Cần để ý báo chưa thử khôi phục được. Sổ ghi thêm `ket_qua` (`dat`, `chua-xac-minh`, `khong-dat`) và `chua_xac_minh` (số tệp); `dat` vẫn là false. Lần thử cũ trong sổ ghi đạt mà còn tệp chỉ so được cỡ cũng không còn tính là đạt.
   - với Drive còn kiểm: gốc Drive không có thư mục bản rõ (`Kho`, `Kho-cu`), và số tệp trong `BaoLong-MaHoa` bằng số tệp giải mã được (không có tệp lạ, không có tệp nào không giải mã được).

   Không ghi đè gì, không đụng tệp gốc. Kết quả vào sổ (số đếm của từng bước) và nhật ký. Chữ kết quả luôn kèm số tệp mẫu khớp mã băm SHA-256 trên tổng số tệp mẫu, cùng số tệp mẫu chưa so mã băm và lý do khi có. Khi lần thử đã chạy tới bước kiểm toàn bộ, chữ kèm thêm số tệp khớp mã băm và số tệp chưa xác minh của bước đó, cùng số tệp lệch, tệp thiếu khi có. Lần thử gặp lỗi trước bước đó thì không có hai số này, lý do ghi "gặp lỗi, xem server.log". Không đạt hay chưa xác minh thì có tin báo kèm lý do. Còn tệp chỉ so được cỡ thì chữ trỏ tới `docs\SO-TAY-SU-CO.md`, mục Sao lưu báo hỏng, quá hạn hay thử khôi phục không đạt.
   - Tệp sửa sau lúc lượt sao lưu bắt đầu không được so (bản trên đích, nếu có, là bản trước). Số tệp đó vào sổ (khoá `sua_sau` của lần thử) và vào chữ: "tối đa N tệp sửa sau lúc lượt sao lưu bắt đầu nên chưa so mã băm (đếm cả tệp bộ lọc vốn không chép)". Số đếm theo giờ sửa trong kho nên là mức trên: gồm cả tệp bộ lọc vốn không chép, và trên máy host gần như luôn lớn hơn 0 vì sổ sao lưu và nhật ký nằm trong `Nhat-ky`. Điều kiện đạt không đổi vì lý do này.
   - Dòng Sao lưu trong báo cáo sáng: nơi nhận đã thử khôi phục đạt ghi "<nơi nhận> đạt <giờ>" như cũ. Nơi chưa thử khôi phục đạt thì ghi "<nơi nhận> chép xong <giờ>, thử khôi phục chưa xác minh / không đạt / chưa thử khôi phục, chưa tính là có bản sao lưu", và khi sao lưu tự động đang bật mà lịch đêm không chép ra đó thì thêm "lịch đêm không chép ra đây". Báo cáo ngày cắt mỗi dòng ở 300 ký tự, nên trạng thái của mọi nơi nhận đứng trước, lý do hỏng ("<nơi nhận> hỏng <giờ>: ...") đứng cuối dòng: lý do dài có thể bị cắt, trạng thái thử khôi phục thì không.
   - Thẻ toà Cloud trên trang theo cùng cách: Drive chưa thử khôi phục đạt thì thẻ ghi "Đã chép gần nhất ..., thử khôi phục chưa xác minh" (hay không đạt, chưa thử) thay cho "Bản sao lưu đạt gần nhất ...". Chữ trạng thái do máy chủ soạn (khoá `thu_chu` của từng nơi nhận trong trạng thái phòng Sao Lưu).
3. Đạt thì bấm **Bật sao lưu tự động** (Google Drive: phòng đã tự bật). Từ đó máy chủ chép lúc 22h mỗi đêm (giờ đổi trong `cau-hinh.json`, khoá `gio_sao_luu`), chỉ ra những nơi nhận đã thử khôi phục đạt.

Thử khôi phục lại mỗi tháng một lần, và sau mỗi lần đổi tài khoản, nhập lại khoá hay thêm ổ ngoài. Nối lại Google Drive (Ngắt rồi Đăng nhập lại, hay máy host dựng lại) thì lần thử đạt trước đó không còn tính: sao lưu tự động lên Drive chờ một lần **Thử khôi phục** đạt mới chạy tiếp.

## Cách sao lưu chạy

- Mỗi lúc chỉ một lượt (sao lưu hay thử khôi phục). Máy chủ khởi động lại giữa chừng thì rclone vẫn chạy nốt; máy chủ mới nhận ra lượt đó (dấu `C:\rclone\sao-luu.dang-chay`), không mở lượt thứ hai, và khi nó dừng thì ghi là bị ngắt, không biết kết quả. Tự cập nhật phần mềm chờ lượt sao lưu xong.
- Trước mỗi lượt: chụp sổ mục lục, ghi tệp kiểm tra và mã băm của nó, quét tên giống bí mật; luật lọc của lượt ghi ra `C:\rclone\sao-luu-<nơi nhận>.loc` (chỉ có đường dẫn và mẫu).
- Sổ: `C:\Kho\_DAU-NAO\Nhat-ky\sao-luu.json` (60 lượt, 20 lần thử khôi phục gần nhất). Nhật ký của rclone: `C:\rclone\backup.log`. Không có mã truy cập, mật khẩu hay khoá nào trong các tệp này.
- Lý do hỏng được đọc từ dòng lỗi của chính lượt đó: mất mạng, Google Drive đầy, mất quyền (cần đăng nhập lại; quanh ngày thứ 7 sau khi nối thì thẻ nói thêm về chế độ Testing), giới hạn tần suất của Google, không thấy nơi nhận (ổ rút ra), quá 6 giờ, bị ngắt khi khởi động lại.
- Cảnh báo (mục Cần để ý, và Telegram nếu đã nối): lần gần nhất hỏng (mức nặng); chưa có bản nào; đã nối Drive mà chưa có khoá; remote mã hoá sai loại; có thư mục bản rõ trên Drive; chưa thử khôi phục; quá 26 giờ chưa có lượt đạt; sao lưu tự động còn tắt; cấu hình rclone lạc chỗ hay máy chủ chạy trong vùng ảo hoá. Mỗi nơi nhận báo riêng.
- Lỗi sao lưu không làm dừng máy chủ hay việc khác: lượt chạy ở luồng riêng.
- Lượt 22h trượt (máy tắt lúc đó) thì không chạy bù; quá 26 giờ thì có cảnh báo.
- Lượt 22h chạy mà hỏng (ví dụ mất mạng) thì máy tự thử lại 2 giờ sau lượt hỏng, lặp tới 06:00 sáng. Một lần thử lại đạt là thôi. Lượt thử lại dùng chung khoá với lượt đêm, nên không bao giờ chạy chồng hai lượt.
- Tới 06:00 vẫn hỏng thì mục Cần để ý báo ở mức nặng: đã chạy mấy lần và lỗi gì. Sửa nguyên nhân rồi bấm **Sao lưu lại**.
- Lệnh rclone máy chủ dùng: `copy`, `copyto`, `check`, `cryptcheck`, `lsf`, `lsd`, `listremotes`, và `config create`/`config delete` cho đúng mục đăng nhập của nó. Không lệnh nào xoá dữ liệu.
- Không có ngoại lệ nào của "Drive chỉ nhận dữ liệu đã mã hoá". Ngoại lệ cũ (tệp cài `Cai-Ban-Viec.exe` cho link tải Bàn Việc, 26/11) đã bỏ ở B51 (04/12/2026): máy chủ không tự đặt tệp nào lên Drive, máy mới tải tệp cài thẳng từ máy chủ qua kênh bàn. Tệp máy chủ đã đặt trước đó (`Tai-Ban-Viec/Cai-Ban-Viec.exe`, `Cai-Ban-Viec-thu.exe`) dọn một lần bằng `python cong-cu\don-tep-cai-tren-drive.py` (in danh sách) rồi thêm `--that` (xoá đúng các tệp có mã trong sổ `Nhat-ky\tai-ban-viec*.json`).

## Bản cũ và khôi phục theo ngày

- `Kho` ở đích là bản mới nhất mỗi tệp tính tới lượt đạt gần nhất. Tệp đã xoá ở `C:\Kho` vẫn còn trong `Kho` ở đích.
- `Kho-cu/<ngày-giờ>` chứa bản cũ của những tệp bị thay ở lượt đó (cũng mã hoá). Muốn bản của một tệp như trước ngày X: tìm trong thư mục `Kho-cu` đầu tiên có ngày sau X; không có thì bản trong `Kho` là bản đó.
- Khôi phục thật do người điều hành quyết định và tự làm, luôn ra thư mục khác rồi tự chép lại, **không bao giờ khôi phục thẳng vào `C:\Kho`**. Trong cửa sổ `cmd` thường trên máy host (đường dẫn trên Drive dùng dấu `/`; `saoluu-ma:` tự giải mã):

  ```
  rclone lsf saoluu-ma:Kho-cu
  rclone copy saoluu-ma:Kho/Nhan-vien/<Tên> C:\Kho\_DAU-NAO\Cho-xoa\khoi-phuc\<ngày> --dry-run
  rclone copy saoluu-ma:Kho/Nhan-vien/<Tên> C:\Kho\_DAU-NAO\Cho-xoa\khoi-phuc\<ngày>
  ```

  Từ máy khác thì dùng `khoa-sao-luu.py kiem --khoi-phuc` (mục Mã hoá).

## Giữ bao nhiêu bản

Hiện giữ tất cả, không tự xoá bản nào; chính sách 7 bản hằng ngày, 4 hằng tuần, 3 hằng tháng **chưa bật**. Bản sao lưu chỉ khoảng 7 MB; tệp đổi nhiều nhất là nhật ký sự kiện (chép lại cả tệp mỗi đêm, vài MB), nên `Kho-cu` tăng khoảng vài trăm MB mỗi tháng: 15 GB miễn phí của Google đủ dùng nhiều năm.

Khi dung lượng dùng quá nửa (lệnh `rclone about saoluu:` cho biết), mới tính tới 7/4/3. Lưu ý: mỗi `Kho-cu/<ngày-giờ>` chỉ chứa tệp bị thay ở lượt đó, không phải ảnh chụp cả kho, nên áp 7/4/3 nghĩa là xoá bớt các thư mục `Kho-cu`: mất những bản trung gian đó, còn bản mới nhất trong `Kho` vẫn nguyên. Công cụ dọn (nếu làm) phải có chế độ xem trước danh sách sẽ xoá và chỉ chạy khi người điều hành duyệt.

## Ổ cứng ngoài (bản thứ hai)

1. Cắm ổ vào máy host.
2. Đổi nhãn ổ thành `SAOLUU` (chuột phải vào ổ trong This PC, chọn Rename).

Máy chủ tự nhận ổ có nhãn chứa `SAOLUU` hoặc `BACKUP`. Bản sao lưu nằm ở `<ổ>:\SaoLuu\Kho`, bản cũ ở `<ổ>:\SaoLuu\Kho-cu`, không mã hoá (ổ nằm trong tay công ty; cất ổ ở chỗ an toàn). Ổ có sổ riêng, phải thử khôi phục riêng thì mới vào lịch tự động: nút **Thử khôi phục** ở toà Sao Lưu thử nơi nhận đã có bản sao lưu mà chưa thử đạt (Google Drive trước), hoặc bấm nút trong dòng Cần để ý của ổ ngoài. Cất ổ ở chỗ khác máy host khi không sao lưu là đủ mô hình 3-2-1: ba bản (máy host, Drive, ổ), hai loại nơi chứa, một bản ngoài văn phòng.

## Về dung lượng

Máy host hiện chỉ có một ổ C 1TB. Kho 5 đến 20TB sẽ cần thêm ổ; khi có ổ mới, đặt biến môi trường `DAUNAO_KHO` trỏ tới đường dẫn kho mới rồi khởi động lại máy chủ.

## Kéo tài liệu Google Docs của công ty về kho

Google Docs, Sheets, Slides chỉ là đường link, không phải file trên máy: không bỏ vào thư mục để đồng bộ được, và ai có quyền trên Drive cũng xoá hay sửa được. Toà **Tài Liệu Drive** kéo các thư mục Drive của công ty về máy chủ thành file thật: Docs thành `.docx`, Sheets thành `.xlsx`, Slides thành `.pptx`. Trong giờ làm (7:00 đến 19:00, thứ Hai tới thứ Bảy) máy kéo lại mỗi 15 phút, chỉ tải file mới hoặc vừa sửa. Ngoài giờ và Chủ nhật thì kéo mỗi 60 phút, thêm một lượt lúc 21:30. Google báo quá tải thì lượt kế lùi lại, gấp đôi mỗi lần, tối đa 4 giờ. Đổi được trong `cau-hinh.json`: `drive_lap_phut`, `drive_lap_ngoai_phut` (0 là ngoài giờ chỉ kéo lúc 21:30), `drive_gio_lam_tu`, `drive_gio_lam_den`, `gio_keo_drive`.

Người điều hành làm hai việc, một lần, ngay trên toà đó:

1. Bấm **Đăng nhập Google để đọc tài liệu**. Trình duyệt trên máy host mở trang của Google; tự đăng nhập bằng tài khoản Google thấy được tài liệu của công ty. Đây là lần đăng nhập riêng, chỉ xin quyền đọc. Lần đăng nhập ở toà Cloud (để sao lưu) không dùng được cho việc này: nó được cấp quyền hẹp nhất, chỉ thấy file do chính phần sao lưu tạo ra.
2. Bấm **Chọn thư mục Drive** rồi gõ tên thư mục chứa tài liệu của công ty, đúng như trên Drive, có dấu. Nhiều thư mục thì cách nhau bằng dấu chấm phẩy, ví dụ `Tai lieu cong ty; Hop dong khach`. Thư mục con thì gõ kiểu `Cong ty/Tai lieu`. Máy tự tìm mỗi tên ở **Drive của tôi**, rồi **Được chia sẻ với tôi**, rồi **Drive dùng chung** (thì gõ tên Drive dùng chung trước, ví dụ `Cong ty/Ke toan`, hoặc chỉ tên Drive dùng chung để lấy cả Drive đó). Gõ đúng `Được chia sẻ với tôi` thì kéo mọi thứ đã được chia sẻ cho tài khoản này. Chọn xong máy kéo về ngay.

Nhân viên để tài liệu ở Drive riêng của mình thì có hai cách: chuyển file vào thư mục chung của công ty, hoặc chia sẻ thư mục làm việc của mình cho tài khoản đã đăng nhập ở bước 1 rồi người điều hành thêm tên thư mục đó vào danh sách. Của ai đứng tên thì người đó mang đi được, nên lâu dài nên để ở thư mục của công ty.

| Chuyện xảy ra trên Drive | Ở kho của công ty |
|---|---|
| Thêm file | Lượt kéo kế (giờ làm thì trong 15 phút) có trong `Luu-tru\_Drive\<tên thư mục>` |
| Sửa file | Bản mới thay vào; bản cũ chuyển sang `Luu-tru\_Drive-cu\<ngày>\<tên thư mục>` |
| Xoá file | Không đổi gì: file vẫn còn trong kho |

- Máy chỉ đọc Drive, không ghi, không xoá gì trên đó. Lối tắt trên Drive không được đi theo: chỉ file nằm thật trong thư mục đã chọn mới được kéo.
- File kéo về vào mục lục tài liệu. Các bàn gõ tên (hay chữ bên trong) vào ô **Lấy tài liệu** của Bàn Việc, hoặc dán thẳng link Google Docs, Sheets, Slides: máy chủ lấy riêng file đó từ Drive về ngay để giao bản mới nhất. Link của file nằm ngoài các thư mục đã chọn thì máy chủ không lấy, kể cả khi tài khoản đăng nhập đọc được.
- Thư mục đã chọn là kho chung: file trong đó được đưa thẳng cho bàn xin. File mang dấu lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý (theo tên file, tên thư mục chứa nó như `Ke toan`, `Nhan su`, `Mat`, `Rieng`, hay chữ bảng lương bên trong) thì chờ người điều hành duyệt ở Cần để ý. Máy đoán sai thì bấm **Xếp lại** ở thẻ Tài liệu: máy theo mục người điều hành chọn.
- File Drive không đưa cho đầu não: tên là tên file trên Drive, mục đoán từ tên. Thẻ của toà chỉ có số đếm. Thư mục kéo về nằm trong kho nên được sao lưu cùng kho.
- Máy chủ không thấy mật khẩu Google: rclone tự cất mã truy cập trong file cấu hình của nó, ngoài kho. Nút **Ngắt phần đọc tài liệu** gỡ lần đăng nhập khỏi máy host; file đã kéo về vẫn nguyên.
- Kéo hỏng (sai tên thư mục, mất mạng) thì có dòng trong Cần để ý, kèm nút kéo lại.

