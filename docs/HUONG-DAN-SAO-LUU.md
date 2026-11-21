# Sao lưu kho Bảo Long Scrap

Máy chủ (`van-phong/server.py`, toà **Sao Lưu**) chép `C:\Kho` ra nơi nhận bằng rclone: Google Drive của một tài khoản sao lưu riêng (chính), ổ cứng ngoài nhãn `SAOLUU` (thêm sau, bản thứ hai). rclone đã cài sẵn trên máy host.

Ba điều không đổi:

- Chỉ chép một chiều từ kho ra (`rclone copy`). Không bao giờ ghi vào `C:\Kho`, không bao giờ xoá gì ở đích, kể cả khi lỗi. Tệp bị sửa thì bản cũ chuyển vào `Kho-cu/<ngày-giờ>` ở đích.
- Mỗi nơi nhận có sổ riêng. Lượt chỉ tính là đạt khi rclone trả mã 0. Google Drive đạt không làm ổ ngoài đạt, và ngược lại.
- Sao lưu tự động hằng đêm chỉ chạy sau khi người điều hành đã **thử khôi phục** đạt và bấm **Bật sao lưu tự động**. Bản sao lưu chưa thử khôi phục thì chưa tính là có.

## Chép những gì

Bộ lọc nằm ở `BK_LOC` và `BK_LOC_CLOUD` (`van-phong/thienkhu/may_chu/nen.py`), không phân biệt hoa thường. Ngày 21/11/2026: khoảng 500 tệp, 136 MB (trước đó bộ lọc cũ sẽ chép 34.041 tệp, 1,48 GB).

| Chép | Không chép |
|---|---|
| `Nhan-vien`, `Chung`, `Luu-tru`, `DIEU-LE.md`, `SO-TAY.md`, `_MausBot` | Thư mục riêng của Syncthing (`.stversions`, `.stfolder`), tệp tạm (`~$*`, `*.partial`) |
| Trong `_DAU-NAO`: `Nhat-ky`, `Bao-cao`, các tệp ở gốc (`cau-hinh.json`...) | Tệp tên giống bí mật (cookie, mật khẩu, token, khoá riêng...: cùng danh sách trang đang cảnh báo) |
| | Phần còn lại của `_DAU-NAO`: mã (đã nằm trên GitHub), `app` (OCR, bản dựng), `Cho-xoa` |
| | **Riêng Google Drive:** `Luu-tru\Mat` (kho mật) và `_hop-thu\tai-khoan` (mã băm mật khẩu Bàn Việc). Ổ ngoài vẫn giữ hai thứ này. |

Bí mật của máy (`%APPDATA%\TrungTam`, `rclone.conf`) nằm ngoài kho nên không bao giờ được chép.

## Chuẩn bị (người điều hành làm một lần, trước khi nối)

1. **Tài khoản Google riêng cho sao lưu**, công ty giữ: mật khẩu mạnh, bật xác minh hai bước, email và số điện thoại khôi phục là của công ty. Không dùng tài khoản đang chứa tài liệu làm việc.
2. **Ứng dụng Google riêng của công ty** (nên làm). Ứng dụng chung mà rclone dùng sẵn đang bị Google ngừng trong năm 2026, báo trước 90 ngày ([rclone.org/drive](https://rclone.org/drive/), [thông báo của rclone](https://forum.rclone.org/t/google-drive-and-google-photos-users-action-required/54005/)). Quyền của bản sao lưu gắn với ứng dụng đã tạo ra nó: đổi ứng dụng về sau thì máy không thấy các bản đã có nữa, phải chép lại từ đầu. Vì vậy chọn ứng dụng trước lần nối đầu tiên.
   1. Vào [console.cloud.google.com](https://console.cloud.google.com) bằng tài khoản sao lưu, tạo một project (ví dụ `bao-long-sao-luu`).
   2. Bật **Google Drive API** cho project đó.
   3. Mở **Google Auth Platform** (mục APIs & Services → OAuth consent screen cũng dẫn tới đó), bấm **Get started**: tên ứng dụng (ví dụ `Bao Long sao luu`), email hỗ trợ, đối tượng **External**, email liên hệ, rồi Create. Sang mục **Audience** bấm **Publish app** (trạng thái In production). Để ở Testing thì quyền tự hết sau 7 ngày và sao lưu sẽ hỏng mỗi tuần. `drive.file` là quyền không nhạy cảm nên không phải chờ Google duyệt.
   4. Mục **Clients** → **Create client** → loại **Desktop app** → Create. **Tải JSON ngay trong hộp thoại vừa hiện**: Google chỉ cho xem và tải mã bí mật của client một lần, lúc tạo. Lỡ đóng thì mở client đó, thêm mã bí mật mới (Add secret) rồi tải lại.
   5. Lưu tệp đó thành `%APPDATA%\TrungTam\google-oauth.json` trên máy host (Win+R, gõ `%APPDATA%\TrungTam`). Windows đang ẩn đuôi tệp thì chỉ gõ `google-oauth`, kẻo thành `google-oauth.json.json`. Máy chủ chỉ đưa nó cho rclone lúc nối; Claude không đọc tệp này.
   6. Mở toà **Cloud** trên trang điều hành: thẻ phải ghi "Đã thấy ứng dụng Google riêng của công ty (google-oauth.json)" (máy chủ dò lại mỗi phút). Còn ghi "Chưa thấy" thì xem lại tên và chỗ để tệp, chưa nối vội.

## Nối Google Drive

1. Trên trang điều hành của máy host, bấm toà **Cloud**, rồi **Đăng nhập Google Drive**.
2. Trình duyệt mở trang của Google. **Chọn đúng tài khoản sao lưu** (bấm "Dùng tài khoản khác" nếu trình duyệt đang đăng nhập tài khoản khác), rồi bấm cho phép. Có 5 phút.
3. Thẻ ghi "Đã nối Google Drive". Chưa có gì được chép: lượt đầu do người điều hành bấm (mục dưới).

Điều cần biết về quyền `drive.file`:

- rclone thấy và sửa được **mọi tệp do chính ứng dụng đó tạo** trong tài khoản này, không thấy tệp khác (tệp tải lên bằng tay, tài liệu của người khác).
- Quyền này **không gói trong một thư mục**: nếu cùng tài khoản đó từng dùng rclone (cùng ứng dụng) cho việc khác thì những tệp đó cũng trong tầm tay. Đó là lý do dùng tài khoản riêng chỉ để sao lưu.
- Ai giữ được máy host thì cũng xoá được bản sao lưu trên Drive bằng quyền này. Bản ổ ngoài rút ra cất riêng là chỗ dựa khi đó.
- Mã truy cập nằm trong `%APPDATA%\rclone\rclone.conf` của tài khoản Windows chạy máy chủ: ngoài kho, không đồng bộ, máy chủ không đọc. Tệp đó chỉ được che sơ, nên khoá màn hình và mật khẩu Windows của máy host là lớp bảo vệ của nó.
- Không nối từ cửa sổ dòng lệnh mở trong ứng dụng Claude trên máy host: ứng dụng đó đóng gói kiểu MSIX nên rclone ở đó ghi vào một `rclone.conf` khác mà máy chủ không thấy.
- Đổi tài khoản: **Ngắt Google Drive** (bấm hai lần) rồi nối lại. Ngắt không xoá gì trên Drive. Thu hồi hẳn quyền: gỡ ứng dụng ở [myaccount.google.com/permissions](https://myaccount.google.com/permissions) của tài khoản sao lưu.

## Mã hoá (tuỳ chọn, quyết định trước lượt đầu)

`rclone crypt` mã hoá nội dung, tên tệp và tên thư mục trước khi lên Drive (cỡ tệp và giờ sửa vẫn lộ). Ai vào được tài khoản Google cũng không đọc được gì.

Cái giá: **mất mật khẩu mã hoá là mất hết bản sao lưu**; không xem hay tải bản sao lưu bằng trang web Drive được, chỉ bằng rclone có đúng mật khẩu; kiểm tra toàn vẹn dùng `rclone cryptcheck` thay `rclone check`. Bật sau lượt đầu thì phải chép lại từ đầu sang chỗ mới; bản không mã hoá cũ vẫn nằm trên Drive cho tới khi người điều hành tự xoá.

Bật (người điều hành tự làm, trong cửa sổ `cmd` thường, không phải trong ứng dụng Claude):

1. Nối Google Drive như trên trước.
2. `rclone config` → `n` (remote mới) → tên `saoluu-ma` → loại `crypt` → remote `saoluu:BaoLong-MaHoa` → filename_encryption `standard` → directory_name_encryption `true` → password: chọn `g` (rclone sinh ngẫu nhiên) → password2 (muối): chọn `g` → lưu.
3. **Chép hai chuỗi rclone vừa in ra** vào hai chỗ ngoài máy host: trình quản lý mật khẩu của người điều hành, và một tờ giấy in cất két. Không gửi qua chat, không để trong kho.
4. Thêm `"remote_sao_luu_ma": "saoluu-ma"` vào `C:\Kho\_DAU-NAO\cau-hinh.json`, khởi động lại máy chủ. Từ đó máy chủ chỉ chép lên remote mã hoá; thiếu remote đó thì không chép gì lên cloud và Cần để ý báo.
5. Sau lượt đầu, **kiểm khoá từ bản đã cất** (không dùng cấu hình trên máy host): trên một máy khác, cài rclone, tạo remote `saoluu` bằng chính tài khoản sao lưu, tạo remote crypt với hai chuỗi lấy từ chỗ đã cất (gõ từ tờ giấy), rồi `rclone cat saoluu-ma:Kho/_DAU-NAO/Nhat-ky/kiem-sao-luu.txt`. Ra đúng dòng "Tệp kiểm tra sao lưu..." là khoá đã cất dùng được. Xong thì xoá cấu hình trên máy đó.

## Lượt đầu, thử khôi phục, bật tự động

1. Toà **Cloud** (hay toà **Sao Lưu**) → **Sao lưu ngay**. Thẻ ghi giờ bắt đầu, kết thúc, số tệp đã chép, hoặc lý do hỏng.
2. **Thử khôi phục**. Máy chủ chép hai tệp từ bản sao lưu về một thư mục mới `C:\Kho\_DAU-NAO\Cho-xoa\thu-khoi-phuc\<ngày-giờ>-cloud`:
   - `kiem-sao-luu.txt`: tệp kiểm tra phòng tự ghi trước mỗi lượt. So mã băm SHA-256 với mã băm lúc sao lưu.
   - `DIEU-LE.md`: so mã băm SHA-256 với tệp gốc (nếu tệp gốc đã sửa sau lượt sao lưu thì ghi là không so được).

   Cả hai phải đọc được. Không ghi đè gì, không đụng tệp gốc. Kết quả vào sổ và nhật ký; không đạt thì có tin báo.
3. Đạt thì bấm **Bật sao lưu tự động**. Từ đó máy chủ chép lúc 22h mỗi đêm (giờ đổi trong `cau-hinh.json`, khoá `gio_sao_luu`), chỉ ra những nơi nhận đã thử khôi phục đạt.

Thử khôi phục lại mỗi tháng một lần, và sau mỗi lần đổi tài khoản, đổi mã hoá hay thêm ổ ngoài.

## Cách sao lưu chạy

- Mỗi lúc chỉ một lượt (sao lưu hay thử khôi phục). Máy chủ khởi động lại giữa chừng thì rclone vẫn chạy nốt; máy chủ mới nhận ra lượt đó (dấu `C:\rclone\sao-luu.dang-chay`), không mở lượt thứ hai, và khi nó dừng thì ghi là bị ngắt, không biết kết quả. Tự cập nhật phần mềm chờ lượt sao lưu xong.
- Sổ: `C:\Kho\_DAU-NAO\Nhat-ky\sao-luu.json` (60 lượt, 20 lần thử khôi phục gần nhất). Nhật ký của rclone: `C:\rclone\backup.log`. Không có mã truy cập hay mật khẩu nào trong hai tệp này.
- Lý do hỏng được đọc từ dòng lỗi của chính lượt đó: mất mạng, Google Drive đầy, mất quyền (cần đăng nhập lại), giới hạn tần suất của Google, không thấy nơi nhận (ổ rút ra), quá 6 giờ, bị ngắt khi khởi động lại.
- Cảnh báo (mục Cần để ý, và Telegram nếu đã nối): lần gần nhất hỏng (mức nặng); chưa có bản nào; chưa thử khôi phục; quá 26 giờ chưa có lượt đạt; sao lưu tự động còn tắt. Mỗi nơi nhận báo riêng.
- Lỗi sao lưu không làm dừng máy chủ hay việc khác: lượt chạy ở luồng riêng.
- Lượt 22h trượt (máy tắt lúc đó) thì không chạy bù; quá 26 giờ thì có cảnh báo.

## Bản cũ và khôi phục theo ngày

- `Kho` ở đích là bản mới nhất mỗi tệp tính tới lượt đạt gần nhất. Tệp đã xoá ở `C:\Kho` vẫn còn trong `Kho` ở đích.
- `Kho-cu/<ngày-giờ>` chứa bản cũ của những tệp bị thay ở lượt đó. Muốn bản của một tệp như trước ngày X: tìm trong thư mục `Kho-cu` đầu tiên có ngày sau X; không có thì bản trong `Kho` là bản đó.
- Khôi phục thật do người điều hành quyết định và tự làm, luôn ra thư mục khác rồi tự chép lại, **không bao giờ khôi phục thẳng vào `C:\Kho`**. Trong cửa sổ `cmd` thường trên máy host (thay `saoluu` bằng `saoluu-ma` nếu đã mã hoá):

  ```
  rclone copy saoluu:Kho/Nhan-vien/<Tên> C:\Kho\_DAU-NAO\Cho-xoa\khoi-phuc\<ngày> --dry-run
  rclone copy saoluu:Kho/Nhan-vien/<Tên> C:\Kho\_DAU-NAO\Cho-xoa\khoi-phuc\<ngày>
  ```

  Đường dẫn trên Drive dùng dấu `/`.

## Giữ bao nhiêu bản

Hiện giữ tất cả, không tự xoá bản nào. Kho chỉ 136 MB; tệp đổi nhiều nhất là nhật ký sự kiện (chép lại cả tệp mỗi đêm), ước chừng `Kho-cu` tăng vài trăm MB mỗi tháng, nên 15 GB miễn phí của Google đủ dùng vài năm.

Khi dung lượng dùng quá nửa (lệnh `rclone about saoluu:` cho biết), mới tính tới giữ 7 bản hằng ngày, 4 bản hằng tuần, 3 bản hằng tháng. Lưu ý: mỗi `Kho-cu/<ngày-giờ>` chỉ chứa tệp bị thay ở lượt đó, nên xoá một thư mục là mất những bản trung gian đó, còn bản mới nhất trong `Kho` vẫn nguyên. Công cụ dọn (nếu làm) phải có chế độ xem trước danh sách sẽ xoá và chỉ chạy khi người điều hành duyệt.

## Ổ cứng ngoài (bản thứ hai)

1. Cắm ổ vào máy host.
2. Đổi nhãn ổ thành `SAOLUU` (chuột phải vào ổ trong This PC, chọn Rename).

Máy chủ tự nhận ổ có nhãn chứa `SAOLUU` hoặc `BACKUP`. Bản sao lưu nằm ở `<ổ>:\SaoLuu\Kho`, bản cũ ở `<ổ>:\SaoLuu\Kho-cu`. Ổ có sổ riêng, phải thử khôi phục riêng thì mới vào lịch tự động: nút **Thử khôi phục** ở toà Sao Lưu thử nơi nhận đã có bản sao lưu mà chưa thử đạt (Google Drive trước), hoặc bấm nút trong dòng Cần để ý của ổ ngoài. Cất ổ ở chỗ khác máy host khi không sao lưu là đủ mô hình 3-2-1: ba bản (máy host, Drive, ổ), hai loại nơi chứa, một bản ngoài văn phòng.

## Về dung lượng

Máy host hiện chỉ có một ổ C 1TB. Kho 5 đến 20TB sẽ cần thêm ổ; khi có ổ mới, đặt biến môi trường `DAUNAO_KHO` trỏ tới đường dẫn kho mới rồi khởi động lại máy chủ.

## Kéo tài liệu Google Docs của công ty về kho

Google Docs, Sheets, Slides chỉ là đường link, không phải file trên máy: không bỏ vào thư mục để đồng bộ được, và ai có quyền trên Drive cũng xoá hay sửa được. Toà **Tài Liệu Drive** kéo các thư mục Drive của công ty về máy chủ thành file thật: Docs thành `.docx`, Sheets thành `.xlsx`, Slides thành `.pptx`. Trong giờ làm (7:00 đến 19:00) máy kéo lại mỗi 15 phút, chỉ tải file mới hoặc vừa sửa; ngoài giờ thì kéo lúc 21:30. Đổi được trong `cau-hinh.json`: `drive_lap_phut` (0 là chỉ kéo mỗi đêm), `drive_gio_lam_tu`, `drive_gio_lam_den`, `gio_keo_drive`.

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

