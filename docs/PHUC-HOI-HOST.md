# Phục hồi máy host

Máy host hỏng, mất hay bị mã độc: dựng lại trên một máy Windows khác từ bốn nguồn, không nguồn nào nằm trên máy host cũ.

| Nguồn | Chứa gì | Ở đâu |
|---|---|---|
| Mã | Máy chủ, trang, Bàn Việc, công cụ, tài liệu | GitHub, repo `dau-nao` |
| Bản sao lưu | Dữ liệu nghiệp vụ và trạng thái của hệ thống (mục A) | Google Drive của tài khoản sao lưu (mã hoá), ổ ngoài `SAOLUU` |
| Bí mật giữ riêng | Khoá sao lưu, đăng nhập, khoá dịch vụ (mục C) | Trình quản lý mật khẩu của người điều hành, giấy cất két |
| Bộ cài | Python, Git, rclone, Syncthing, Claude Code | Tải lại (winget) |

Phần dưới chia mọi thứ trên máy host làm bốn loại, chứng minh bốn nguồn trên là đủ, rồi kê từng bước dựng lại.

## Phân loại dữ liệu trên máy host

Số liệu đo trên kho thật ngày 21/11/2026, bằng rclone liệt kê `C:\Kho` với đúng bộ lọc sao lưu (chỉ đọc tên và cỡ tệp): kho có 38.825 tệp, 1,65 GB. Google Drive nhận 307 tệp, 7,0 MB; ổ ngoài nhận 315 tệp. Trong phạm vi không có tệp hay thư mục nào tên giống bí mật.

### A. Dữ liệu nghiệp vụ và trạng thái: có trong bản sao lưu

Mất là mất thật, không dựng lại được, nên phải nằm trong bản sao lưu.

| Thư mục | Tệp | Cỡ | Là gì |
|---|---|---|---|
| `Nhan-vien\<bàn>` (4 bàn): tệp làm việc ở gốc bàn | 15 | 163 KB | Hồ sơ nhân sự đang làm |
| `Nhan-vien\<bàn>\_ky-nang` | 112 | 830 KB | Kỹ năng riêng của từng bàn |
| `Nhan-vien\<bàn>\_hop-thu` (trừ `cap-nhat`, `tai-khoan`, `mat-khau`) | 89 | 460 KB | Hộp thư giữa trung tâm và bàn: việc, trạng thái, kỹ năng gửi lên, quy trình, máy này |
| `Chung` (hướng dẫn, `Kien-thuc`, `Claude\ky-nang`, `Claude\vai`, `Claude\CLAUDE.md`, `Claude\trang-thai.json`, `Claude\tram.py`) | 26 | 395 KB | Tài liệu và kỹ năng chung của công ty |
| `Luu-tru` (`_Drive`, `_Ke-toan`...) | 3 | 1 KB | Bản công ty giữ của tài liệu Drive và sổ sách |
| `DIEU-LE.md`, `SO-TAY.md`, `_MausBot` | 3 | 6 KB | Điều lệ, sổ tay, lời dặn đội bot |
| `_DAU-NAO\Nhat-ky` | 24 | 4,9 MB | Nhật ký sự kiện, quyết định, kế hoạch, lịch, sổ sao lưu, bản chụp sổ mục lục `muc-luc-anh.db` |
| `_DAU-NAO\Bao-cao` | 26 | 123 KB | Báo cáo hằng ngày |
| `_DAU-NAO\` tệp ở gốc (`cau-hinh.json`, `doi-hinh.md`, cùng vài tệp của git) | 9 | 74 KB | Cấu hình không bí mật, đội hình |
| **Chỉ trên ổ ngoài:** `Luu-tru\Mat` (đang trống), `_hop-thu\tai-khoan` và `_hop-thu\mat-khau` của các bàn | 8 | 2 KB | Kho mật; mã băm mật khẩu Bàn Việc |

Sổ mục lục (`muc-luc.db`) giữ cả những thứ không dựng lại được: mục người điều hành tự xếp, mẫu xếp mục, nguồn của từng bản trong `Luu-tru`. Tệp đang mở thì chép dở có thể hỏng, nên trước mỗi lượt máy chủ chụp nó thành `muc-luc-anh.db` (SQLite backup API, kiểm `integrity_check`), sao lưu chép bản chụp; khôi phục xong, lần đầu máy chủ mở sổ thì tự dựng lại `muc-luc.db` từ bản chụp.

### B. Dựng lại được: không chép

| Thư mục | Tệp | Cỡ | Dựng lại bằng |
|---|---|---|---|
| Mã trong `_DAU-NAO` (`van-phong`, `tram`, `tests`, `docs`, `cong-cu`, `.git`, `.claude`, `.github`...) | 4.663 | 64 MB | `git clone` từ GitHub |
| `_DAU-NAO\app\ocr-vi` (bộ đọc chữ tiếng Việt) | 27.403 | 1,06 GB | Dựng lại môi trường theo `docs/KIEN-TRUC.md` (mục bộ đọc đúng dấu tiếng Việt); không có thì máy dùng bộ đọc cũ |
| `_DAU-NAO\app\build`, gói `BanViec-Bao-Long-Scrap.zip`, `may-chu.txt` | 51 | 106 MB | `python cong-cu\phat-hanh.py`. `may-chu.txt` là mã Syncthing của máy chủ: lấy từ Syncthing của máy mới |
| `Chung\Claude\tram` (Bàn Việc phát cho các bàn) | 2 | 12 MB | `python cong-cu\phat-hanh.py` |
| `Chung\Claude\cong-cu` (rclone phát cho các bàn) | 2 | 86 MB | `python cong-cu\phat-hanh.py` (chép rclone của máy host) |
| `Nhan-vien\<bàn>\_hop-thu\cap-nhat` | 6 | 36 MB | Máy chủ tự đặt lại cho bàn nào còn chạy bản cũ |
| Thư mục `.claude` ở gốc kho và trong các bàn | 178 | 1,2 MB | Bàn Việc chép lại kỹ năng vào `.claude\skills` từ `_ky-nang` và `Chung`; phần còn lại là cấu hình Claude Code của từng máy (có thể giữ khoá hay phiên), cài lại khi cài máy |
| `muc-luc.db` đang mở | 1 | 80 KB | Tự dựng từ bản chụp `muc-luc-anh.db` |

### D. Tạm: không chép

`_DAU-NAO\Cho-xoa` (6.130 tệp, 281 MB: chờ xoá), `.stversions` (66 tệp: bản cũ Syncthing giữ trên máy host; từ lượt sao lưu đầu, `Kho-cu` trên đích giữ bản cũ thay), `.stfolder`, tệp tạm `~$*`, `*.partial`. Nhật ký máy chủ `van-phong\server.log`, `C:\rclone\*.log`.

### C. Bí mật và cấu hình giữ riêng: không bao giờ vào bản sao lưu

Nằm ngoài kho, không đồng bộ, không sao lưu. Người điều hành giữ bản của mình trong trình quản lý mật khẩu (và giấy cất két với khoá sao lưu). Claude không đọc, không chép, không in những thứ này.

| Thứ | Trên máy host | Dùng để | Mất thì |
|---|---|---|---|
| **Khoá sao lưu** (32 ký tự) | Chỉ ở dạng che trong `rclone.conf` | Giải mã mọi bản trên Drive | **Mất hẳn mọi bản sao lưu trên Drive.** Giữ hai chỗ: giấy cất két và trình quản lý mật khẩu. Kiểm từ máy khác sau lượt đầu và mỗi quý |
| **Tài khoản Google sao lưu**: mật khẩu, mã dự phòng hai bước | | Vào Drive chứa bản sao lưu | Không vào được bản sao lưu. Giữ trong trình quản lý mật khẩu, mã dự phòng in giấy cất cùng khoá |
| **Ứng dụng Google của công ty** `google-oauth.json` | `%APPDATA%\TrungTam` | Nhìn thấy các tệp sao lưu (quyền `drive.file` gắn với ứng dụng) | Lấy lại được: đăng nhập Google Cloud bằng tài khoản sao lưu, Google Auth Platform → Clients → client cũ → Add secret → tải JSON. Chỉ mất hẳn nếu project hay client bị xoá (Google tự xoá client bỏ không 6 tháng; sao lưu hằng đêm giữ nó sống) |
| `rclone.conf` | `%APPDATA%\rclone` | Mã truy cập Drive, khoá ở dạng che | Không cần giữ: dựng lại bằng Đăng nhập Google Drive và `khoa-sao-luu.py nhap` |
| Danh tính Syncthing `cert.pem`, `key.pem`, `config.xml` | `%LOCALAPPDATA%\Syncthing` | Mã thiết bị của máy chủ, danh sách máy và thư mục | Mã thiết bị đổi: ghép lại từng máy nhân viên, phát hành lại Bàn Việc với `may-chu.txt` mới. Nên chép ba tệp vào trình quản lý mật khẩu khi hệ thống đã ổn định |
| `thong-bao.json` (Telegram) | `%APPDATA%\TrungTam` | Tin báo khi không ngồi trước máy | Nối lại theo `SO-TAY-SU-CO.md`, mục Thông báo qua Telegram |
| `ke-toan.khoa`, `sepay.khoa`, `an-giang.khoa` | `%APPDATA%\TrungTam` | Đọc hệ thống kế toán, biến động ngân hàng, app An Giang | Lấy khoá mới từ hệ thống tương ứng, hay đăng nhập lại |
| `trang.khoa` | `%APPDATA%\TrungTam` | Mật khẩu trang điều hành | Đặt mật khẩu mới ở `/dang-nhap` |
| `may.khoa` | `%APPDATA%\TrungTam` | Khoá máy cho cửa MCP | Máy chủ tự tạo lại |
| `cau-hinh.json` (nếu có) | `%APPDATA%\TrungTam` | Cấu hình ghi đè (không bí mật) | Dùng mặc định và `_DAU-NAO\cau-hinh.json` (có trong bản sao lưu). Nên để mọi cấu hình không bí mật ở `_DAU-NAO\cau-hinh.json` |
| Mật khẩu Bàn Việc của từng bàn | Mã băm trong `_hop-thu\tai-khoan`, `_hop-thu\mat-khau` | Đăng nhập Bàn Việc | Lấy từ ổ ngoài nếu có; không thì cấp lại mật khẩu tạm cho từng bàn trên trang |
| Đăng nhập GitHub, Windows, Claude, Agent Orchestrator | | Lấy mã, chạy máy, bộ não | Đăng nhập lại |

## Dựng lại máy host

Làm theo thứ tự. Chưa mở máy chủ và Syncthing cho tới bước 6.

1. **Máy và bộ cài.** Windows, một tài khoản chạy máy chủ. Cài Python 3.12, Git, rclone (`winget install Rclone.Rclone`), Syncthing; Claude Code nếu dùng bộ não.
2. **Mã.** `git clone https://github.com/ferbdev-byte/dau-nao C:\Kho\_DAU-NAO` (tài khoản GitHub của công ty).
3. **Bí mật.** Từ trình quản lý mật khẩu, đặt lại các tệp trong `%APPDATA%\TrungTam` (trước hết `google-oauth.json`). Có danh tính Syncthing thì chép `cert.pem`, `key.pem`, `config.xml` vào `%LOCALAPPDATA%\Syncthing` trước khi mở Syncthing lần đầu.
4. **Dữ liệu.** Trong cửa sổ cmd thường:
   ```
   python C:\Kho\_DAU-NAO\cong-cu\khoa-sao-luu.py kiem --ung-dung %APPDATA%\TrungTam\google-oauth.json --khoi-phuc D:\KhoiPhuc
   ```
   Chọn tài khoản Google sao lưu, gõ khoá từ tờ giấy. Ra "ĐẠT: đã khôi phục" thì chép toàn bộ `D:\KhoiPhuc` vào `C:\Kho`. Có ổ ngoài `SAOLUU` còn tốt thì chép thêm từ `<ổ>:\SaoLuu\Kho` (có cả kho mật và mật khẩu Bàn Việc), bản nào mới hơn thì giữ bản đó.
5. **Trả các tệp của git về đúng bản trên GitHub** (bản sao lưu có vài tệp của git ở gốc `_DAU-NAO`): `git -C C:\Kho\_DAU-NAO checkout -- .` Tệp chạy (`cau-hinh.json`, `Nhat-ky`, `Bao-cao`) không bị đụng.
6. **Mở máy chủ** bằng lính canh: `pythonw C:\Kho\_DAU-NAO\van-phong\canh-gac.pyw`, và tạo lối tắt trong Startup. Mở `http://127.0.0.1:8765`, đặt mật khẩu trang. Sổ mục lục tự dựng từ bản chụp.
7. **Sao lưu lại.** Toà Cloud → **Đăng nhập Google Drive** bằng tài khoản sao lưu → trong cmd thường `python C:\Kho\_DAU-NAO\cong-cu\khoa-sao-luu.py nhap`, gõ khoá cũ (KHÔNG chạy `tao`) → **Thử khôi phục** → đạt thì **Bật sao lưu tự động**.
8. **Syncthing.** Giữ được danh tính thì các máy nhân viên tự nối lại; không thì ghép lại từng máy (skill `ghep-may-nhan-vien`), ghi mã thiết bị mới vào `app\may-chu.txt`.
9. **Dựng lại thứ tái tạo được.** `python C:\Kho\_DAU-NAO\cong-cu\phat-hanh.py` (Bàn Việc và rclone cho các bàn); bộ đọc chữ tiếng Việt nếu cần.
10. **Bàn Việc.** Không có ổ ngoài thì cấp lại mật khẩu tạm cho từng bàn trên trang.
11. **Kiểm.** Trang lên đủ các toà, các bàn nối, Cần để ý không còn mục nặng, Thử khôi phục đạt.

## Đã chứng minh thế nào

Kiểm thử chạy rclone thật trên dữ liệu mẫu không nhạy cảm (`tests/test_sao_luu_that.py`), trên Linux và trên chính máy host với rclone 1.76.0:

- Phạm vi: dựng một kho mẫu có đủ bốn loại ở đúng chỗ như trên máy host, rclone liệt kê với bộ lọc thật: Drive nhận đúng mục A, ổ ngoài nhận A cộng phần chỉ trên ổ ngoài; không một tệp B, C, D nào lọt, kể cả tên có dấu, chữ hoa, và tệp nằm trong thư mục tên giống bí mật.
- Mã hoá: trên "Drive" (một thư mục đứng thay) chỉ có `BaoLong-MaHoa`, không tên và không nội dung nào đọc được. Thử khôi phục đạt: hai tệp mẫu khớp SHA-256, cryptcheck khớp mọi tệp, số tệp mã hoá bằng số tệp giải mã được.
- Bản cũ: sửa một hồ sơ, chép lượt nữa; bản cũ trong `Kho-cu` giải mã ra đúng mã băm SHA-256 của bản trước khi sửa.
- Máy khác chỉ có khoá: `khoa-sao-luu.py kiem` giải mã và so SHA-256 đạt; khoá sai thì không đạt và không in khoá ra.
- Diễn tập phục hồi: khôi phục toàn bộ về một thư mục mới chỉ bằng khoá; từng tệp đúng SHA-256 của bản gốc; hộp thư của một bàn đọc ra giống hệt kho gốc; sổ mục lục dựng từ bản chụp còn nguyên mục người điều hành tự xếp; máy mới nhập lại khoá bằng `nhap` (khoá sai thì không tạo gì) và thử khôi phục đạt.
- Không lệnh nào xoá gì hay chạm bản rõ trên Drive; kho nguồn không đổi ngoài các tệp phòng Sao Lưu tự ghi.

Kiểm trên dữ liệu thật làm sau khi người điều hành nối Drive: lượt đầu, Thử khôi phục (kiểm toàn bộ bằng cryptcheck), và `khoa-sao-luu.py kiem` từ một máy khác.

## Khoảng trống còn lại

- Cho tới khi có ổ ngoài, `Luu-tru\Mat` (hiện trống) và mã băm mật khẩu Bàn Việc chỉ nằm trên máy host. Mất máy host thì cấp lại mật khẩu Bàn Việc; kho mật thì mất.
- Kỹ năng người dùng tự đặt thẳng vào `.claude\skills` (ngoài `_ky-nang`) không được chép. Chỗ đúng của kỹ năng là `_ky-nang`.
- Lịch sử bản cũ của Syncthing (`.stversions`) không được chép.
- Cấu hình ghi đè trong `%APPDATA%\TrungTam\cau-hinh.json` (nếu có) không được chép.

## Diễn tập

- Mỗi tháng: bấm **Thử khôi phục** trên trang.
- Mỗi quý, và ngay sau lượt sao lưu đầu: `khoa-sao-luu.py kiem` từ một máy khác với khoá gõ từ giấy.
- Mỗi năm: dựng thử một máy host phụ theo các bước trên, tới bước 6, trên một máy không nối Syncthing với các bàn.
