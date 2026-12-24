# Phục hồi máy host

Máy host hỏng, mất hay bị mã độc: dựng lại trên một máy Windows khác từ bốn nguồn, không nguồn nào nằm trên máy host cũ.

| Nguồn | Chứa gì | Ở đâu |
|---|---|---|
| Mã | Máy chủ, trang, Bàn Việc, công cụ, tài liệu | GitHub, repo `dau-nao` |
| Bản sao lưu | Dữ liệu nghiệp vụ và trạng thái của hệ thống (mục A) | Google Drive của tài khoản sao lưu (mã hoá), ổ ngoài `SAOLUU` |
| Bí mật giữ riêng | Khoá sao lưu, đăng nhập, khoá dịch vụ (mục C) | Trình quản lý mật khẩu của người điều hành, giấy cất két |
| Bộ cài | Python và các thư viện, Git, rclone, Syncthing, Claude Code | Tải lại (winget, pip): danh sách và bản ở bước 1 |

Phần dưới chia mọi thứ trên máy host làm bốn loại, chứng minh bốn nguồn trên là đủ, rồi kê từng bước dựng lại.

## Phân loại dữ liệu trên máy host

Số liệu đo trên kho thật ngày 21/11/2026, bằng rclone liệt kê `C:\Kho` với đúng bộ lọc sao lưu (chỉ đọc tên và cỡ tệp): kho có 38.874 tệp, 1,65 GB. Google Drive nhận 309 tệp, 7,0 MB; ổ ngoài nhận 317 tệp. Trong phạm vi không có tệp hay thư mục nào tên giống bí mật. Soát nội dung 299 tệp chữ trong phạm vi tìm khoá riêng, mã truy cập, mật khẩu gán sẵn: không có (một chỗ khớp mẫu là câu "Quên mật khẩu: docs/SO-TAY-SU-CO.md" trong README).

### A. Dữ liệu nghiệp vụ và trạng thái: có trong bản sao lưu

Mất là mất thật, không dựng lại được, nên phải nằm trong bản sao lưu.

| Thư mục | Tệp | Cỡ | Là gì |
|---|---|---|---|
| `Nhan-vien\<bàn>` (4 bàn): tệp làm việc ở gốc bàn | 15 | 163 KB | Hồ sơ nhân sự đang làm |
| `Nhan-vien\<bàn>\_ky-nang` | 112 | 830 KB | Kỹ năng riêng của từng bàn |
| `Nhan-vien\<bàn>\_hop-thu` (trừ `cap-nhat`, `tai-khoan`, `mat-khau`) | 89 | 460 KB | Hộp thư giữa trung tâm và bàn: việc, trạng thái, kỹ năng gửi lên, quy trình, máy này |
| `Chung` (hướng dẫn, `Kien-thuc`, `Claude\ky-nang`, `Claude\vai`, `Claude\CLAUDE.md`, `Claude\trang-thai.json`, `Claude\tram.py`) | 26 | 395 KB | Tài liệu và kỹ năng chung của công ty |
| `Luu-tru` (`_Drive`, `_Ke-toan`...) | 3 | 1 KB | Bản công ty giữ của tài liệu Drive và sổ sách |
| `Luu-tru\_Drive-ban\ocr-nho` | chưa đo | chưa đo | Chữ OCR đã nhớ của tài liệu thường (ảnh, PDF scan), để mỗi bản scan chỉ OCR một lần, kể cả sau khi máy chủ khởi động lại. Chép ra cả Drive lẫn ổ ngoài như trước. Trước mỗi lượt, máy chủ xếp lại thư mục: chữ của tài liệu kho mật, tên giống bí mật, hay không gắn được với tài liệu nào mà sổ mục lục và sổ phiên bản Drive biết thì chuyển sang ngăn kín (mục B); tệp lạ (không do máy chủ ghi) dời sang `_DAU-NAO\Cho-xoa\ocr-nho-la-<lúc>` kèm tệp lý do `LY-DO.txt`, không chép, không xoá. Lượt nào chưa xếp được (kể cả khi chưa có sổ mục lục) thì lượt đó không chép thư mục này và người điều hành được báo. Để cả thư mục sang mục B (không chép, OCR lại khi dựng lại) là **CHỜ ANH CƯỜNG QUYẾT**; trong lúc chờ giữ như trên. Số tệp và cỡ trên máy host: CHƯA XÁC MINH |
| `DIEU-LE.md`, `SO-TAY.md`, `_MausBot` | 3 | 6 KB | Điều lệ, sổ tay, lời dặn đội bot |
| `_DAU-NAO\Nhat-ky` | 24 | 4,9 MB | Nhật ký sự kiện, quyết định, kế hoạch, lịch, sổ sao lưu, bản chụp sổ mục lục `muc-luc-anh.db`. Từ B22 thêm: `<sổ>.bak` (bản dự phòng của sổ quan trọng), `<sổ>.hong-<giờ>` (bản chép của sổ hỏng, để xem), `may-chu.dau` (dấu chạy), `phuc-hoi.json` (kết quả lần khởi động có phục hồi); đi theo `Nhat-ky`, không đổi luật chép. Từ B73 thêm kho tin nhắn giữa các bàn: `nhan-tin.db` (cùng `-wal`, `-shm`; đang mở nên bản chép có thể lệch), bản chụp nguyên vẹn mỗi giờ `nhan-tin.sao.db`, sổ phiếu `nhan-tin-hop.json`; cũng đi theo `Nhat-ky`, không đổi luật chép, nên chữ của tin nhắn có trong bản sao lưu đã mã hoá. Dựng lại mà `nhan-tin.db` không mở được thì máy chủ tự giữ bản hỏng (`nhan-tin.db.hong-<lúc>`) và dùng bản chụp; mất nhiều nhất một giờ tin. Sau khi dựng lại, `may-chu.dau` trong bản sao lưu là `dang-chay` nên lần khởi động đầu kiểm và lấy lại sổ như sau một lần sập |
| `_DAU-NAO\Bao-cao` | 26 | 123 KB | Báo cáo hằng ngày |
| `_DAU-NAO\` tệp ở gốc (`cau-hinh.json`, `doi-hinh.md`, cùng vài tệp của git) | 9 | 74 KB | Cấu hình không bí mật (9 khoá: Drive, địa chỉ kế toán, phân quyền, tự quyết, xếp tài liệu; không khoá nào là bí mật), đội hình |
| `.claude\settings.json` ở gốc kho và trong bàn (2 tệp) | 2 | 1 KB | Hàng rào quyền của Claude khi mở trong kho (cấm Bash, PowerShell, mạng, đọc `Luu-tru\Mat`, sửa `_DAU-NAO`, `Chung`, `Luu-tru`...). Không ở đâu khác: không có trong git, không bàn nào tự dựng lại. Thư mục bàn đồng bộ hai chiều nên máy nhân viên ghi được vào tệp này: trước mỗi lượt, tệp nào có gì ngoài luật quyền (`env`, `hooks`, `apiKeyHelper`...) hay chuỗi giống mã truy cập, mật khẩu thì không lên Drive, và người điều hành được báo. Soát ngày 21/11/2026 trên máy host, chỉ đọc: tệp ở gốc kho chỉ có `permissions` (`defaultMode`, 3 luật cho phép, 12 luật cấm), tệp của bàn Cuong chỉ có 20 luật cấm; không chuỗi nào giống mã truy cập hay mật khẩu |
| **Chỉ trên ổ ngoài:** `Luu-tru\Mat` (đang trống), `_hop-thu\tai-khoan` và `_hop-thu\mat-khau` của các bàn | 8 | 2 KB | Kho mật; mã băm mật khẩu Bàn Việc |

Sổ mục lục (`muc-luc.db`) giữ cả những thứ không dựng lại được: mục người điều hành tự xếp, mẫu xếp mục, nguồn của từng bản trong `Luu-tru`. Tệp đang mở thì chép dở có thể hỏng, nên trước mỗi lượt máy chủ chụp nó thành `muc-luc-anh.db` (SQLite backup API, kiểm `integrity_check`), sao lưu chép bản chụp; khôi phục xong, lần đầu máy chủ mở sổ thì tự dựng lại `muc-luc.db` từ bản chụp.

Sổ giữ cả chữ đọc được trong từng tài liệu (để tìm), kể cả tài liệu trong `Luu-tru\Mat` và tệp tên kiểu "Mật khẩu ngân hàng.txt" (bộ đọc của sổ chỉ bỏ tên không dấu). Vì vậy bản chụp bị gỡ mọi dấu vết của hai loại đó (dòng, chữ trong chỉ mục tìm kiếm, mẫu xếp giữ vài chữ đầu, nguồn), chỉ mục được dựng lại và tệp được VACUUM: không chữ nào của chúng đi theo bản chụp lên Drive. Dựng lại từ ổ ngoài thì máy chủ đọc lại kho mật vào sổ; mục người điều hành tự xếp cho tài liệu kho mật thì không còn. Trên kho thật hôm nay sổ có 2 tài liệu, không dòng nào thuộc hai loại trên. Chữ OCR đã nhớ của hai loại đó cũng không đi theo bản sao lưu (ngăn kín, mục B), nên dựng lại máy chủ từ bản sao lưu thì chữ nhớ ấy không còn: khi sổ đọc tới các tài liệu đó, máy tự OCR lại, chừng 15 giây một trang.

### B. Dựng lại được: không chép

| Thư mục | Tệp | Cỡ | Dựng lại bằng |
|---|---|---|---|
| Mã trong `_DAU-NAO` (`van-phong`, `tram`, `tests`, `docs`, `cong-cu`, `.git`, `.claude`, `.github`...) | 4.663 | 64 MB | `git clone` từ GitHub. Đã soát (`git status --ignored`): không tệp nào ngoài git ngoài các loại kê ở đây, không sửa đổi chưa lưu, không commit nào chưa đẩy lên GitHub, không stash |
| `_DAU-NAO\app\ocr-vi` (bộ đọc chữ tiếng Việt) | 27.403 | 1,06 GB | Dựng lại môi trường (bước 1); không có thì máy dùng bộ đọc cũ (PaddleOCR) |
| `_DAU-NAO\app\build`, tệp cài `Cai-Ban-Viec.exe` (kèm sổ `Cai-Ban-Viec.json`), Syncthing đi kèm `app\syncthing`, gói zip cũ nếu còn, `may-chu.txt` | 51 | 106 MB | `python cong-cu\phat-hanh.py` (bước 10). `may-chu.txt` là mã thiết bị Syncthing của máy chủ, ghi tay trước khi phát hành |
| `Chung\Claude\tram` (Bàn Việc phát cho các bàn) | 2 | 12 MB | `python cong-cu\phat-hanh.py`. Đã so: `Tram.exe` trùng mã băm với `app\build\BanViec.exe` (bản 62) |
| `Chung\Claude\cong-cu` (rclone phát cho các bàn) | 2 | 86 MB | `python cong-cu\phat-hanh.py` chép rclone của máy host. Đã so: trùng mã băm với rclone winget cài |
| `Nhan-vien\<bàn>\_hop-thu\cap-nhat` | 6 | 36 MB | Gói cập nhật đang chờ (bàn Cuong: bản 62; hai bàn của sếp: bản cũ hơn). Máy chủ tự đặt lại cho bàn nào còn chạy bản cũ |
| Thư mục `.claude` (trừ `settings.json`) ở gốc kho và trong các bàn | 690 | 3,6 MB | Đã so từng tệp: 458 tệp trùng mã băm với kỹ năng trong `_ky-nang`, `Chung` (có trong bản sao lưu), Bàn Việc tự chép lại; 206 tệp trùng tệp trong git; 26 tệp là sổ `.tram-da-chep.json` Bàn Việc tự ghi lại. Không còn tệp nào không có nguồn |
| `muc-luc.db` đang mở | 1 | 80 KB | Tự dựng từ bản chụp `muc-luc-anh.db` |
| Ngăn kín chữ nhớ OCR `_DAU-NAO\Nhat-ky\muc-luc.db-ocr` (và `muc-luc.db-ocr-hong-<lúc>`: tệp ngăn kín hỏng được đổi tên, không xoá): chữ OCR của tài liệu kho mật, tên giống bí mật, hay không gắn được với tài liệu nào | chưa đo | chưa đo | OCR lại: máy tự đọc lại khi sổ đọc tới tài liệu, chừng 15 giây một trang. Không nơi nào chép (cùng luật bỏ `muc-luc.db*`). Tệp chỉ có khi đã có chữ như vậy cần nhớ |
| Sổ học của ô tìm `_DAU-NAO\Nhat-ky\muc-luc.db-hoc` (kèm `-wal`, `-shm`): nhật ký câu tìm và các cặp từ cùng nghĩa (B72) | chưa đo | chưa đo | Không dựng lại được: máy học lại từ đầu, việc tìm vẫn chạy; cặp tự thêm tay thì thêm lại theo `docs/HUONG-DAN-TIM-TU-HOC.md`. Không nơi nào chép vì tên khớp luật `muc-luc.db*` đang có; câu người dùng gõ không rời máy chủ |

### D. Tạm: không chép

`_DAU-NAO\Cho-xoa` (5.696 tệp, 280 MB: thư mục làm việc và gói phát hành cũ của các đợt sửa, bản thử chạy, tệp chờ xoá; không có hồ sơ nghiệp vụ nào chỉ nằm ở đây), `.stversions` (64 tệp: bản cũ Syncthing giữ trên máy host; từ lượt sao lưu đầu, `Kho-cu` trên đích giữ bản cũ thay), `.stfolder` (Syncthing tự tạo lại), tệp tạm `~$*`, `*.partial`. Nhật ký máy chủ `van-phong\server.log`, `C:\rclone\*.log`. Thư mục `_DAU-NAO\.dang-ghi` (B22): tệp tạm của mọi lần máy chủ đang ghi, có thể mang chữ chưa lọc (bản chụp sổ mục lục trước khi gỡ kho mật, phiếu, tài khoản Bàn Việc); luật chép của `_DAU-NAO` chỉ nhận `Nhat-ky`, `Bao-cao` và tệp ở gốc nên thư mục này không bao giờ được chép, không cần đổi `BK_LOC`; nằm trong `.gitignore`; máy chủ tự dọn tệp sót ở lần khởi động sau. Sổ quan trọng ngoài `Nhat-ky` (kho phiên bản, sổ Drive và kế toán trong `Luu-tru`, `SO-TAY.md`) có `.bak`, `.hong-*` cạnh sổ và đi theo luật chép của thư mục đó.

### C. Bí mật và cấu hình giữ riêng: không bao giờ vào bản sao lưu

Nằm ngoài kho, không đồng bộ, không sao lưu. Người điều hành giữ bản của mình trong trình quản lý mật khẩu (và giấy cất két với khoá sao lưu). Claude không đọc, không chép, không in những thứ này.

| Thứ | Trên máy host | Dùng để | Mất thì |
|---|---|---|---|
| **Khoá sao lưu** (32 ký tự) | Chỉ ở dạng che trong `rclone.conf` | Giải mã mọi bản trên Drive | **Mất hẳn mọi bản sao lưu trên Drive.** Giữ hai chỗ: giấy cất két và trình quản lý mật khẩu. Kiểm từ máy khác sau lượt đầu và mỗi quý |
| **Tài khoản Google sao lưu**: mật khẩu, mã dự phòng hai bước | | Vào Drive chứa bản sao lưu | Không vào được bản sao lưu. Giữ trong trình quản lý mật khẩu, mã dự phòng in giấy cất cùng khoá |
| **Ứng dụng Google của công ty** `google-oauth.json` | `%APPDATA%\TrungTam` | Nhìn thấy các tệp sao lưu (quyền `drive.file` gắn với ứng dụng) | Lấy lại được: đăng nhập Google Cloud bằng tài khoản sao lưu, Google Auth Platform → Clients → client cũ → Add secret → tải JSON. Chỉ mất hẳn nếu project hay client bị xoá (Google tự xoá client bỏ không 6 tháng; sao lưu hằng đêm giữ nó sống) |
| **Ứng dụng Google đọc tài liệu** `google-oauth-tai-lieu.json` | `%APPDATA%\TrungTam` | Phòng Tài Liệu Drive đăng nhập chỉ đọc (`drive.readonly`) bằng tài khoản đọc tài liệu; project riêng, không phải ứng dụng sao lưu | Lấy lại được như ứng dụng sao lưu, trong project tài liệu (Add secret → tải JSON), rồi đăng nhập lại phần đọc tài liệu. Xem `docs/HUONG-DAN-DRIVE-TAI-LIEU.md` |
| `rclone.conf` | `%APPDATA%\rclone` | Mã truy cập Drive, khoá ở dạng che | Không cần giữ: dựng lại bằng Đăng nhập Google Drive và `khoa-sao-luu.py nhap` |
| Danh tính Syncthing `cert.pem`, `key.pem`, `config.xml` | `%LOCALAPPDATA%\Syncthing` | Mã thiết bị của máy chủ, danh sách máy và thư mục | Mã thiết bị đổi: ghép lại từng máy nhân viên, phát hành lại Bàn Việc với `may-chu.txt` mới. Nên chép ba tệp vào trình quản lý mật khẩu khi hệ thống đã ổn định |
| `thong-bao.json` (Telegram) | `%APPDATA%\TrungTam` | Tin báo khi không ngồi trước máy | Nối lại theo `SO-TAY-SU-CO.md`, mục Thông báo qua Telegram |
| `hub-tracking-key.txt`, `sepay.khoa`, `an-giang.khoa` | `%APPDATA%\TrungTam` | Đọc hệ thống kế toán, biến động ngân hàng, app An Giang | Lấy khoá mới từ hệ thống tương ứng, hay đăng nhập lại |
| `trang.khoa` | `%APPDATA%\TrungTam` | Mật khẩu trang điều hành | Đặt mật khẩu mới ở `/dang-nhap` |
| `may.khoa` | `%APPDATA%\TrungTam` | Khoá máy cho cửa MCP | Máy chủ tự tạo lại |
| `cau-hinh.json` (nếu có) | `%APPDATA%\TrungTam` | Cấu hình ghi đè (không bí mật); nay giữ cả khoá `tin_hieu_song_url`, địa chỉ ping của tín hiệu sống (nhạy cảm vừa: ai biết có thể gửi tín hiệu giả; không vào bản sao lưu) | Cấu hình ghi đè: dùng mặc định và `_DAU-NAO\cau-hinh.json` (có trong bản sao lưu). Nên để mọi cấu hình không bí mật ở `_DAU-NAO\cau-hinh.json`, riêng `tin_hieu_song_url` thì không (đặt ở đó là sai chỗ, tín hiệu sống tắt). Mất khoá thì tín hiệu sống tắt và dịch vụ canh ngoài báo như máy host im lặng: dựng lại máy host thì người điều hành tự đặt lại khoá bằng Notepad theo `docs/HUONG-DAN-TIN-HIEU-SONG.md` (bước 2, 3), lấy địa chỉ từ trang của dịch vụ ngoài |
| `telegram.khoa` (nếu dùng bot tin nhắn) | `%APPDATA%\TrungTam` | Phòng Tin Nhắn | Tạo lại mã bot ở @BotFather |
| Mật khẩu Bàn Việc của từng bàn | Mã băm trong `_hop-thu\tai-khoan`, `_hop-thu\mat-khau` | Đăng nhập Bàn Việc | Máy của bàn còn thì Syncthing đưa lại về máy chủ (bước 6, đã diễn tập); máy bàn cũng mất thì lấy từ ổ ngoài, không có ổ ngoài thì cấp lại mật khẩu tạm cho bàn đó |
| Cấu hình Claude Code của máy (`%USERPROFILE%\.claude`), đăng nhập GitHub, Windows, Claude, Agent Orchestrator | | Lấy mã, chạy máy, bộ não | Đăng nhập lại. Máy chủ gọi Claude với hàng rào riêng trên dòng lệnh (`--restricted --strict-mcp-config --tools`), không dựa vào cấu hình máy |

## Dựng lại máy host

Làm theo thứ tự. Thứ tự này đã diễn tập (mục cuối): đảo bước 5 và 6 là đụng tới máy nhân viên.

1. **Máy và bộ cài.** Windows, một tài khoản chạy máy chủ. Bản đang chạy trên máy host (đo 21/11/2026):
   - Python 3.12 (3.12.10) từ python.org. Thư viện của máy chủ cài vào thư mục của chính Python, **không** kiểu `--user` (máy chủ do lính canh mở không thấy thư viện `--user`):
     `python -s -m pip install --no-user pypdf "markitdown[xlsx,xls,docx,pptx,outlook]" paddlepaddle paddleocr`
     (đang chạy: pypdf 7.1.0, markitdown 0.1.9, paddlepaddle 3.3.1, paddleocr 3.7.0).
   - PyInstaller để dựng Bàn Việc: `python -m pip install --user pyinstaller` (đang chạy 6.22.3).
   - Git (2.56), rclone `winget install Rclone.Rclone` (1.76.0), Syncthing (2.1.7, chạy lúc đăng nhập bằng tác vụ "Start Syncthing at logon"), Claude Code nếu dùng bộ não (2.1.322), Node nếu dùng Tay Máy.
   - Bộ đọc chữ tiếng Việt (không bắt buộc): `python -m venv C:\Kho\_DAU-NAO\app\ocr-vi`, rồi trong đó `pip install torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu` và `pip install easyocr==1.7.2 pypdfium2==5.15.2` (bản đang chạy).
2. **Mã.** `git clone https://github.com/ferbdev-byte/dau-nao C:\Kho\_DAU-NAO` (tài khoản GitHub của công ty).
3. **Bí mật.** Từ trình quản lý mật khẩu, đặt lại các tệp trong `%APPDATA%\TrungTam` (trước hết `google-oauth.json`, `trang.khoa`). Có danh tính Syncthing thì chép `cert.pem`, `key.pem`, `config.xml` vào `%LOCALAPPDATA%\Syncthing`. **Chưa mở Syncthing.**
4. **Dữ liệu ra một chỗ riêng.** Trong cửa sổ cmd thường:
   ```
   python C:\Kho\_DAU-NAO\cong-cu\khoa-sao-luu.py kiem --ung-dung %APPDATA%\TrungTam\google-oauth.json --khoi-phuc D:\KhoiPhuc
   ```
   Chọn tài khoản Google sao lưu, gõ khoá từ tờ giấy, chờ "ĐẠT: đã khôi phục". Thư mục phải trống và nằm ngoài kho: lệnh từ chối thư mục trong kho hay trong thư mục Syncthing. Có ổ ngoài `SAOLUU` còn tốt thì dùng thêm `<ổ>:\SaoLuu\Kho` (có cả kho mật và mật khẩu Bàn Việc), bản nào mới hơn thì giữ.
5. **Chép vào `C:\Kho` phần chỉ máy chủ giữ**: mọi thứ trong `D:\KhoiPhuc` **trừ** `Chung` và thư mục của những bàn còn máy (`Nhan-vien\<bàn>`). Tức là `_DAU-NAO\Nhat-ky`, `_DAU-NAO\Bao-cao`, các tệp ở gốc `_DAU-NAO`, `Luu-tru`, `DIEU-LE.md`, `SO-TAY.md`, `_MausBot`, `.claude\settings.json`, `Nhan-vien\Doi-may-chu`. Rồi trả các tệp của git về đúng bản trên GitHub: `git -C C:\Kho\_DAU-NAO checkout -- .` (tệp chạy như `cau-hinh.json`, `Nhat-ky`, `Bao-cao` không bị đụng).
6. **Syncthing đưa thư mục chung và thư mục bàn về từ máy nhân viên.** Tạo thư mục trống `C:\Kho\Chung` và `C:\Kho\Nhan-vien\<bàn>` cho từng bàn còn máy, rồi mở Syncthing. Giữ được danh tính thì các máy tự nối lại; không thì ghép lại từng máy (skill `ghep-may-nhan-vien`). Chờ mọi thư mục "Up to Date". Tài khoản và mật khẩu Bàn Việc (`_hop-thu\tai-khoan`, `_hop-thu\mat-khau`) về cùng.
   **Không chép bản sao lưu đè lên thư mục đang đồng bộ với một máy nhân viên còn chạy.** Diễn tập với Syncthing 2.1.7: chép trước rồi mới mở Syncthing thì máy nhân viên nhận lại tệp người đó đã xoá (thành tệp `.sync-conflict`), và tệp máy chủ ghi sau lượt sao lưu (việc giao trong hộp thư) bị trả về bản cũ ngay trên máy nhân viên. Để thư mục trống thì máy nhân viên không đổi gì.
7. **Bàn nào máy cũng mất** (hay không máy nào còn `Chung`): tài liệu của bàn đó chỉ còn trong bản sao lưu. Nó vào thư mục đồng bộ sau khi người điều hành đối chiếu, không trước:
   1. Đối chiếu, chỉ đọc: `python C:\Kho\_DAU-NAO\cong-cu\doi-chieu-khoi-phuc.py D:\KhoiPhuc`. Lệnh in bảng theo bàn (số tệp, cỡ, ngày sửa gần nhất; chưa có trong kho, trùng, khác, chỉ kho có) và ghi bảng từng tệp kèm SHA-256 hai bên ra `D:\KhoiPhuc-doi-chieu-<lúc>.csv` (mở bằng Excel). Nó không chép, không sửa gì, và không ghi bảng vào kho, vào `D:\KhoiPhuc` hay vào thư mục Syncthing nào.
   2. Xem bảng, quyết bàn nào đưa vào. Bản sao lưu chỉ có tài liệu tới lượt cuối: thứ bàn đó tạo hay sửa sau lượt cuối mất cùng máy.
   3. Thư mục `C:\Kho\Nhan-vien\<bàn>` đang chia sẻ trong Syncthing thì bấm **Pause** thư mục đó trước khi chép.
   4. Chép thư mục bàn đó (hay `Chung`) từ `D:\KhoiPhuc` vào đúng chỗ trong `C:\Kho`, rồi chạy lại lệnh đối chiếu: mọi tệp của bàn đó phải "trùng".
   5. Rồi mới **Resume**, hay ghép máy mới cho bàn đó (skill `ghep-may-nhan-vien`): Syncthing đưa bản đã đối chiếu ra máy mới.

   Giữ `D:\KhoiPhuc` và tệp bảng tới khi mọi bàn đã nhận và kiểm xong.
8. **Mở máy chủ.** Chép `C:\Kho\_DAU-NAO\cong-cu\Bat-trung-tam.cmd` vào thư mục Startup (Win+R, `shell:startup`) rồi chạy nó. Mở `http://127.0.0.1:8765`, đăng nhập bằng mật khẩu trang cũ (từ `trang.khoa`); không có `trang.khoa` thì đặt mật khẩu mới ngay. Sổ mục lục tự dựng từ bản chụp.
9. **Sao lưu lại.** Toà Cloud → **Đăng nhập Google Drive** bằng tài khoản sao lưu → trong cmd thường `python C:\Kho\_DAU-NAO\cong-cu\khoa-sao-luu.py nhap`, gõ khoá cũ (lỡ chạy `tao` thì lệnh từ chối: Drive đã có bản mã hoá) → **Thử khôi phục** (sổ khôi phục chậm một lượt so với Drive; thử khôi phục nhận tệp kiểm tra của lượt sau khi nó khớp mã băm đi cùng) → đạt thì sao lưu tự động chạy lại (nối lại Drive thì lần thử đạt cũ không còn tính). Chỉ báo "chưa có lượt sao lưu đạt nào" thì bấm **Sao lưu ngay** trước.
10. **Dựng lại thứ tái tạo được.** Ghi mã thiết bị Syncthing của máy chủ (Syncthing → Actions → Show ID) vào `C:\Kho\_DAU-NAO\app\may-chu.txt`, rồi `python C:\Kho\_DAU-NAO\cong-cu\phat-hanh.py`: dựng Bàn Việc, đặt vào `Chung\Claude\tram`, đặt rclone cho các bàn, làm gói cài. Kho chưa có bản nào phát hành thì lệnh tự bỏ bước thử cập nhật; thiếu `may-chu.txt` thì dừng trước khi dựng.
11. **Bàn Việc.** Bàn nào máy cũng mất và không có ổ ngoài: cấp lại mật khẩu tạm cho bàn đó trên trang. Đừng cấp lại cho bàn còn máy: mật khẩu riêng của họ về qua Syncthing, cấp lại thì họ phải đặt lại.
12. **Kiểm.** Trang lên đủ các toà, các bàn nối, Cần để ý không còn mục nặng, Thử khôi phục đạt.

## Đã chứng minh thế nào

**Diễn tập mất toàn bộ máy host**, `python cong-cu\dien-tap-phuc-hoi.py` (dữ liệu mẫu, một thư mục riêng, máy chủ thứ hai ở cổng riêng, Syncthing riêng; không đụng kho thật, máy chủ, Syncthing hay cấu hình rclone đang chạy, không gọi Google). Chạy ngày 21/11/2026 trên chính máy host (Windows, rclone 1.76.0, Syncthing 2.1.7, PyInstaller 6.22.3), mã lấy từ GitHub: **38/38 bước đạt**, 115 giây. Chạy lại sau đợt sửa thứ ba (đối chiếu bản khôi phục, chốt hàng rào quyền) trên một máy Windows khác máy host (rclone 1.76.0, Syncthing 2.1.7; máy không có PyInstaller nên bỏ bước dựng Bàn Việc bằng `--bo-phat-hanh`): **37/37 bước đạt**, 72 giây.

**B43 (bỏ Syncthing), ngày 04/12/2026** trên máy host, nhánh `de-xuat/b43-bo-syncthing` commit `d63a7cf`, `--bo-phat-hanh`: **35/35 bước đạt**. Diễn tập không còn phần Syncthing. Sổ mục lục không vào `Nhan-vien` nữa nên hai tài liệu người điều hành tự xếp nằm trong `Luu-tru`; tài liệu thường được xếp thì dời về `Luu-tru\<loại>\<tên chuẩn>`, và sổ dựng lại từ bản chụp vẫn giữ việc xếp đó. Phạm vi sao lưu không đổi: tệp cũ trong `Nhan-vien` vẫn được chép và khôi phục đúng SHA-256.

- Máy cũ: máy chủ thật đặt mật khẩu trang, cấp tài khoản Bàn Việc; một bàn đặt mật khẩu riêng; người điều hành tự xếp hai tài liệu (một trong kho mật); khoá tạo bằng `tao`; sao lưu lên "Drive" (một thư mục, mã hoá) và "ổ ngoài", thử khôi phục cả hai đạt, sửa một tệp rồi chép lượt hai. Trên Drive không tên và không nội dung nào đọc được.
- Mất máy cũ: chỉ còn Drive, ổ ngoài, trình quản lý mật khẩu (khoá, `google-oauth.json`, `trang.khoa`) và GitHub.
- Máy mới, chỉ có Drive: khôi phục bằng khoá, 59 tệp đúng SHA-256 của máy cũ; mọi tệp còn lại thuộc đúng các loại B, C, D, chỉ ổ ngoài kê ở trên. Máy chủ chạy trên kho khôi phục: trang đòi đăng nhập, mật khẩu cũ vào được (sai thì không), đủ các bàn, toà Cloud thấy ứng dụng Google riêng, sổ tài liệu còn việc người điều hành tự xếp và không có dòng nào của kho mật hay tệp tên bí mật. `tao` bị chặn, `nhap` khoá sai không tạo gì, khoá đúng thì đạt; nối lại thì phải thử khôi phục lại mới tự động chép; thử khôi phục đạt; chép tiếp vào đúng thư mục mã hoá cũ; bản cũ trong `Kho-cu` từ trước sự cố giải mã ra đúng SHA-256 của bản trước khi sửa. `phat-hanh.py` dựng và phát hành Bàn Việc bản 62, rclone cho các bàn (đúng mã băm), gói cài.
- Máy mới, còn ổ ngoài: Bàn Việc đăng nhập bằng mật khẩu riêng cũ, mật khẩu tạm cũ vẫn dùng được, kho mật còn đủ.
- Syncthing (máy chủ và một máy nhân viên, Bàn Việc bật `ignoreDelete`): thứ tự cũ (chép bản sao lưu rồi mới mở Syncthing) làm máy nhân viên có thêm tệp `.sync-conflict` của tệp người đó đã xoá và trả việc giao trong hộp thư về bản cũ; thứ tự ở bước 5-6 không đổi gì trên máy nhân viên, máy chủ nhận đủ bản mới nhất, tài khoản Bàn Việc về lại máy chủ và đăng nhập được.

**Chịu Host sập (B22, nhánh `de-xuat/chiu-sap-host`, đo trên máy host ngày 26/11/2026: Windows, Python 3.12, rclone 1.76.0 cài bằng winget, Syncthing 2.1.7; dữ liệu mẫu, thư mục tạm mới, bản chép mã ở cổng riêng, không trỏ vào kho thật, Drive thật hay khoá thật; các lượt nặng giữ khoá bộ kiểm, một lượt một lúc).** Bài giết `server.py` thật (`tests/test_giet_may_chu.py`) có hai phần đếm riêng: 100 vòng giết đúng lúc đang ghi (mỗi vòng làm hỏng 6 sổ quan trọng mẫu khoảng 3 MB, giết, rồi đối chiếu đĩa với từng sổ), và 10 lần mở lại đầy đủ đo thời gian tới khi `/api/ping` trả lời. Bài sẵn sàng (`tests/test_san_sang.py`): máy chủ sau một lần tắt không sạch, có sổ 1,3 MB ghi dở và tệp tạm sót, trả lời `/api/ping` sau 1,6 giây và sổ đã lấy lại từ `.bak` trước khi trả lời. Mỗi số dưới đây gắn với commit đã chạy:

- **`5036bbc`**, sửa CI Ubuntu của PR #236 (15:05-15:12, chỉ đổi bài kiểm): cả bộ **1357 bài đạt** (4 bỏ qua do máy), 381 giây. Từ commit này bài rút điện đơn vị tính "trúng lúc ghi" theo cả hai loại bằng chứng của FR-030: thấy hay còn tạm của tiến trình con, hoặc con đã báo xong tạo tệp mới mà chưa xong nối dòng nhật ký (bước ghi thẳng, không qua tạm). Số "95/100" của `7fc98f4` dưới đây chỉ tính loại đầu. Lần này: 95/100 trúng lúc ghi (1 vòng lúc nối nhật ký), 91 vòng còn tạm sót. Sáu bài dựa vào cách Windows đối xử với tệp chỉ đọc nay giả lập cách đó khi chạy ngoài Windows (`tests/khung.py`, `kieu_windows`); trên Windows chúng vẫn chạy với hệ thật.
- **`7fc98f4`**, cổng cuối sau duyệt chéo Codex lượt 2 và review gộp (08:17-08:27; cây gồm nhánh bài kiểm `c597c8d` và main `d70c741`): cả bộ `python van-phong\test_server.py` **1357 bài đạt** (4 bỏ qua do máy: symlink, chỉ ngoài Windows, đường dẫn phân biệt hoa thường), 376 giây; trong đó rút điện đơn vị 95/100 trúng lúc ghi, đối chiếu thẳng 160 lần ghi sổ, 80 tệp mới, 77 dòng nhật ký đã xong; sẵn sàng 1,59 giây. Bài giết thật: **100/100 vòng do bài giết tiến trình còn sống**, 100 vòng thấy tệp tạm của chính tiến trình đó ngay trước lệnh giết, 100 vòng còn tạm sót sau giết, **110/110 lần giết nguyên vẹn**; 10 lần mở lại đầy đủ 1,1-1,3 giây; cả bài 89 giây. `python cong-cu\dien-tap-phuc-hoi.py`: **38/38 bước đạt**, 108 giây. `van-phong\server.log` của bản mã giữ nguyên cỡ, giờ sửa và mã băm trước và sau.
- **`49278ba`** (lần chạy cổng cuối thứ nhất, 08:05-08:15): cả bộ 1357 bài, **1 hỏng** (`test_thu_muc_drive`: sửa ở `7fc98f4`, ghi chữ rõ vào `server.log` khi sổ Drive hỏng); bài giết thật và diễn tập đạt như trên (110/110, 38/38, 119 giây).
- **`8753bc9`**, lượt 4 (sau duyệt chéo Codex lượt 1, trước lượt 2): cả bộ trong môi trường lượt tự cập nhật (`THIENKHU_AUTO_UPDATE=0`, `KIEM_GIAO_DIEN=0`) 1264 bài đạt (25 bỏ qua theo thiết kế), 190 giây; `test_sao_luu_that` 9/9; diễn tập **hỏng ở bước máy mới nối lại** (hồi quy của `83d94ac`: sổ sao lưu chỉ được đọc ở bước nạp mà diễn tập không chạy), sửa ở `6c6d21b` (sổ đọc lười), chạy lại **38/38**, 124 giây.
- **`0add45d`**, sau các sửa theo duyệt chéo Codex lượt 1 (06:28-06:35): bài giết thật 100/100 vòng thấy tệp tạm của chính tiến trình còn sống ngay trước lệnh giết, 100 vòng còn tạm sót, 110/110 lần giết nguyên vẹn, 10 lần mở lại đầy đủ 1,3-1,4 giây, 83-88 giây; cả bộ 1263 bài đạt (4 bỏ qua do máy), 341 giây. Bài lúc đó chưa đòi mọi vòng phải do bài giết tiến trình còn sống (đòi từ `c597c8d`).
- **`7b3bb26`**, cổng ổn định lượt 2 (04:03-04:17): diễn tập 38/38, 113 giây (máy mới chỉ có Drive khôi phục bằng khoá, 62 tệp khớp, 0 lệch; thử khôi phục từ Drive đạt bằng khoá cũ; bản cũ trước sự cố mở được, đúng SHA-256; bước 9 phát hành Bàn Việc bản 67 và dựng tệp cài cho máy mới, 38.179.968 byte; dựng từ ổ ngoài thì Bàn Việc đăng nhập bằng mật khẩu cũ); `test_sao_luu_that` 9 bài đạt, không bài nào bỏ qua, 33 giây; bài giết thật 100/100 vòng trúng lúc ghi, 100/100 nguyên vẹn, 10 lần mở lại đầy đủ 1,4-1,5 giây, 90 giây; cả bộ 1235 bài đạt (4 bỏ qua do máy), 336 giây, `TriThuc.test_dien_tap_chay_tron` chạy thật; môi trường lượt tự cập nhật 1235 bài đạt (25 bỏ qua theo thiết kế), 201 giây.

Diễn tập tìm ra và đã sửa: thử khôi phục trên máy dựng lại luôn không đạt (sổ khôi phục chậm một lượt); `phat-hanh.py` trên máy mới hỏng giữa chừng; bản chụp sổ tài liệu mang chữ của kho mật và tệp tên bí mật lên Drive; `tao` có thể tạo khoá thứ hai trên thư mục đã có bản cũ; thứ tự dựng lại cũ đụng máy nhân viên; lượt 4 của B22 (`8753bc9`): máy chủ trên máy mới chỉ đọc sổ sao lưu ở bước nạp nên bước nối lại không xong (sửa ở `6c6d21b`: sổ đọc ở lần dùng đầu).

**Diễn tập mất cùng lúc máy host và máy nhân sự**, `tests/test_sao_luu_that.py` (`test_dien_tap_mat_ca_host_va_may_nhan_su`; rclone thật, dữ liệu mẫu, thư mục tạm, không Google). Chạy ngày 21/11/2026 trên một máy Windows khác máy host và trên máy host (rclone 1.76.0):

- Máy cũ sao lưu bằng mã thật lên "Drive" (một thư mục, mã hoá). Máy nhân sự của bàn giữ bản đồng bộ của thư mục bàn. Sau lượt cuối, máy nhân sự tạo thêm một tài liệu.
- Mất cả hai: xoá kho và bản đồng bộ trên máy nhân sự. Chỉ còn Drive và khoá.
- Máy mới, chưa ghép máy nhân sự nào: khôi phục thẳng vào thư mục đồng bộ của bàn, vào một thư mục con của nó hay vào kho đều bị từ chối, không ghi gì. Khôi phục ra thư mục cách ly: **15/15 tài liệu** của bàn và của `Chung` đúng SHA-256 của bản trước khi mất, không cần máy nhân sự nào. Tài liệu tạo sau lượt cuối không có.
- Thư mục đồng bộ của bàn không nhận gì cho tới khi người điều hành chép. Đối chiếu không đổi tệp nào ở hai bên, không ghi bảng vào kho, bản khôi phục hay thư mục đồng bộ, không ghi đè bảng cũ; bảng nêu đủ 9 tệp của bàn với SHA-256, và báo thư mục bàn là thư mục Syncthing. Chép xong đối chiếu lại: 9/9 tệp trùng; sửa một tệp thì bảng báo khác, kho sửa sau; tệp chỉ kho có thì bảng báo chỉ kho có.

Kiểm thử tự động (`tests/test_sao_luu_that.py`, rclone thật, trên Linux và máy host) giữ các điều trên: phạm vi chép, mã hoá, bản cũ, máy khác chỉ có khoá, dựng lại từ sổ khôi phục, `tao` không đè, khôi phục không vào kho, mất cả máy host lẫn máy nhân sự (trên), hàng rào quyền (của bàn hay ở gốc kho) có cấu hình không được phép thì không lên Drive. Máy chạy CI không có rclone nên bỏ qua tệp này: các kiểm thử rclone thật chỉ chạy trên máy Windows.

**Chữ OCR đã nhớ không đi theo bản sao lưu khi tài liệu không được chép** (23/11/2026, dữ liệu mẫu, lệnh chép giả, không rclone): bộ so luật lọc (`tests/loc_rclone.py`) cho thấy chữ của tài liệu kho mật và tên giống bí mật không nằm trong tệp nào Drive hay ổ ngoài nhận, chữ của tài liệu thường vẫn có ở cả hai nơi (`tests/test_ocr_sao_luu.py`). Trước bản sửa, chữ của cả hai loại đều nằm trong thư mục chữ nhớ được chép. Mẫu cho bảng trên đã vào `tests/test_sao_luu_that.py` (tệp nhớ của tài liệu thường được chép; `muc-luc.db-ocr` và tệp `-hong-` không chép). Chạy `test_sao_luu_that` và diễn tập `dien-tap-phuc-hoi.py` có ngăn kín: **CHƯA XÁC MINH**, máy phát triển không có rclone; phải chạy trên máy có rclone trước khi gộp.

**Diễn tập lại sau bản sửa thẻ Sao Lưu và diễn tập ở HEAD rời** (spec 019), ngày 25/11/2026 từ 09:10 tới 09:14 trên máy host (Windows, rclone 1.76.0 cài bằng winget, Syncthing 2.1.7), mã nhánh `de-xuat/nen-sua-dot-1` commit `b4ca9eb`, dữ liệu mẫu, thư mục tạm mới, không trỏ vào kho thật, Drive thật hay khoá thật:

- `python cong-cu\dien-tap-phuc-hoi.py --nhanh de-xuat/nen-sua-dot-1`: **38/38 bước đạt**. Máy mới chỉ có Drive khôi phục bằng khoá, 60 tệp khớp, 0 lệch; thử khôi phục từ Drive đạt bằng khoá cũ; bản cũ trước sự cố mở được, đúng SHA-256; dựng từ ổ ngoài thì Bàn Việc đăng nhập bằng mật khẩu cũ.
- `python van-phong\test_server.py test_sao_luu_that`: 9 bài đạt, không bài nào bỏ qua. `python van-phong\test_server.py TriThuc.test_dien_tap_chay_tron`: đạt, không bị bỏ qua.
- Cả bộ `python van-phong\test_server.py` trên cùng commit: 1003 bài, đạt (4 bỏ qua: bài chỉ chạy ngoài Windows hay cần symlink); `van-phong\server.log` của bản mã không bị bộ kiểm ghi vào.

**Diễn tập lại sau khi đổi gói cài cho máy mới thành một tệp cài** (spec 020: bước 9 kiểm `app\Cai-Ban-Viec.exe` thay gói zip, chép sẵn `app\syncthing`), ngày 25/11/2026 từ 20:28 tới 20:30 trên máy host (Windows, rclone 1.76.0 cài bằng winget, Syncthing 2.1.7, PyInstaller 6.22.3), mã nhánh `de-xuat/b12-mot-tep-cai-host` commit `549a7dd`, dữ liệu mẫu, thư mục tạm mới, không trỏ vào kho thật, Drive thật hay khoá thật:

- `python cong-cu\dien-tap-phuc-hoi.py --nhanh de-xuat/b12-mot-tep-cai-host`: **38/38 bước đạt**. Bước 9 dựng lại Bàn Việc và tệp cài cho máy mới (`Cai-Ban-Viec.exe`, Syncthing 2.1.7 đúng mã ghim).
- `python van-phong\test_server.py test_sao_luu_that`: 9 bài đạt, không bài nào bỏ qua. `python van-phong\test_server.py TriThuc.test_dien_tap_chay_tron`: đạt, không bị bỏ qua.
- Cả bộ `python van-phong\test_server.py` trên cùng commit: 1145 bài, đạt (4 bỏ qua: bài chỉ chạy ngoài Windows, cần symlink hay đường dẫn phân biệt hoa thường); `van-phong\server.log` của bản mã không bị bộ kiểm ghi vào.

**Diễn tập lại sau khi sửa cách tìm rclone** (spec 022: `find_rclone` trong `van-phong/thienkhu/may_chu/sao_luu.py` tìm thêm trên PATH sau ba chỗ cũ; phòng Sao Lưu dùng hàm này), chạy lại sau khi gộp `main` mới nhất (`979ba82`) vào nhánh, ngày 02/12/2026 từ 18:34 tới 18:37 trên máy host (Windows, rclone 1.76.0 cài bằng winget, Syncthing 2.1.7, PyInstaller 6.22.3), mã nhánh `de-xuat/b10-cua-gia-lap-drive` commit gộp `9ad67fb`, dữ liệu mẫu, thư mục tạm mới, không trỏ vào kho thật, Drive thật hay khoá thật:

- `python cong-cu\dien-tap-phuc-hoi.py --thu-muc <thư mục mới dưới %TEMP%> --nguon <worktree nhánh> --nhanh de-xuat/b10-cua-gia-lap-drive`: **38/38 bước đạt**, 158 giây. Máy mới chỉ có Drive khôi phục bằng khoá, 62 tệp khớp, 0 lệch; chép tiếp vào đúng thư mục mã hoá cũ; bản cũ trước sự cố mở được, đúng SHA-256; bước 9 dựng lại Bàn Việc bản 68 và tệp cài cho máy mới; dựng từ ổ ngoài thì Bàn Việc đăng nhập bằng mật khẩu cũ; Syncthing 2.1.7 đạt cả hai thứ tự.
- `python van-phong\test_server.py test_sao_luu_that` trên cùng commit: 9 bài đạt, không bài nào bỏ qua.
- Đường dẫn rclone máy chủ tìm thấy trên máy host không đổi so với trước bản sửa (cùng bản winget trong `%LOCALAPPDATA%\Microsoft\WinGet\Packages`): đo bằng cách chạy riêng hàm `find_rclone` của hai bản, không nạp máy chủ.
- Cả bộ `python van-phong\test_server.py` trên cùng commit, chạy như lượt tự cập nhật (`THIENKHU_AUTO_UPDATE=0`, `KIEM_GIAO_DIEN=0`, đầu ra vào tệp): 1445 bài, đạt, 266 giây; 25 bài bỏ qua: đúng 24 bài bỏ qua khi chạy cùng cách trên bản trước khi sửa (kiểm giao diện, bài rclone thật, bài chỉ chạy ngoài Windows hay cần symlink), thêm bài giết máy chủ thật của `main` (`test_giet_may_chu`, lượt tự cập nhật chạy nó riêng).

**B236 (thử lại lượt đêm hỏng mỗi 2 giờ tới 06:00, mục Cần để ý nêu thư mục chưa có bản sao), ngày 24/12/2026** trên máy host (rclone 1.76.0), bản chép tạm của nhánh `de-xuat/b236-host-ben-vung` kèm các sửa chưa commit của `mien.py` và `phong/thu_kho.py`, `--bo-phat-hanh`, dữ liệu mẫu, thư mục tạm mới: **35/35 bước đạt**. Phạm vi chép, lệnh rclone và mã hoá không đổi.

Kiểm trên dữ liệu thật làm sau khi người điều hành nối Drive: lượt đầu, Thử khôi phục (kiểm toàn bộ bằng cryptcheck), và `khoa-sao-luu.py kiem` từ một máy khác.

## Khoảng trống còn lại

- Cho tới khi có ổ ngoài, `Luu-tru\Mat` (hiện trống) chỉ nằm trên máy host; mất máy host là mất kho mật. Mật khẩu Bàn Việc thì về lại từ máy nhân viên.
- Máy host và máy một bàn cùng mất: tài liệu bàn đó tạo hay sửa sau lượt sao lưu cuối (tối đa khoảng một ngày) mất theo. Mật khẩu Bàn Việc của bàn đó cấp lại (bước 11) nếu không có ổ ngoài.
- Kỹ năng người dùng tự đặt thẳng vào `.claude\skills` (ngoài `_ky-nang`) không được chép; hiện không có tệp nào như vậy. Chỗ đúng của kỹ năng là `_ky-nang`.
- Lịch sử bản cũ của Syncthing (`.stversions`) không được chép.
- Tệp chữ nhớ OCR đã lên Drive hay ổ ngoài trước bản sửa (nếu có) vẫn nằm ở đó: sao lưu chỉ chép một chiều, không xoá ở đích. Dọn hay không là **CHỜ ANH CƯỜNG QUYẾT**.
- Cấu hình ghi đè trong `%APPDATA%\TrungTam\cau-hinh.json` (nếu có) không được chép.
- Bộ đọc chữ tiếng Việt dựng lại cần mạng (PyPI, download.pytorch.org) và các bản ở bước 1 còn được phát hành.
- Diễn tập dùng Drive giả (một thư mục) và chưa mở Syncthing thật của các bàn; phần đăng nhập Google và Syncthing trên máy nhân viên thật chỉ kiểm được khi làm thật.

## Diễn tập

- Sau mỗi lần sửa phần sao lưu hay phục hồi, và mỗi quý: `python cong-cu\dien-tap-phuc-hoi.py` (khoảng 2 phút, dữ liệu mẫu, thư mục tạm riêng; xem kết quả trong `ket-qua.json`) và `python van-phong\test_server.py test_sao_luu_that` (khoảng 30 giây, có diễn tập mất cả máy host lẫn máy nhân sự).
- Mỗi tháng: bấm **Thử khôi phục** trên trang.
- Mỗi quý, và ngay sau lượt sao lưu đầu: `khoa-sao-luu.py kiem` từ một máy khác với khoá gõ từ giấy.
- Mỗi năm: dựng thử một máy host phụ theo các bước trên, tới bước 8, trên một máy không nối Syncthing với các bàn.
