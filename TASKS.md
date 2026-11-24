# TASKS: các bước nhỏ, làm từng bước một

Mỗi dòng là một việc làm xong trong một lần ngồi. Làm xong thì đánh dấu `[x]` và ghi vào `PROGRESS.md`. Cột "Ai" cho biết việc đó máy làm được hay phải chủ tự làm.

## Đang chờ chủ (máy không làm thay được)

- [ ] Sao lưu lên Google Drive, trước khi gộp bản sửa (`docs/HUONG-DAN-SAO-LUU.md`, mục Chuẩn bị): tạo tài khoản Google riêng cho sao lưu (xác minh hai bước, in mã dự phòng); tạo ứng dụng Google riêng (Desktop app, Publish app), tải JSON ngay lúc tạo, lưu thành `%APPDATA%\TrungTam\google-oauth.json` và cất một bản trong trình quản lý mật khẩu; chuẩn bị chỗ cất khoá (trình quản lý mật khẩu và giấy cất két). — Ai: chủ
- [ ] Sau khi bản sửa lên máy: toà Cloud thấy ứng dụng riêng → **Đăng nhập Google Drive** → cmd thường: `python cong-cu\khoa-sao-luu.py tao`, chép khoá hai chỗ → **Sao lưu ngay** → **Thử khôi phục** (phải ra "đạt"; ra "chưa xác minh" hay "không đạt" thì làm theo `docs/SO-TAY-SU-CO.md`, mục Sao lưu báo hỏng, quá hạn hay thử khôi phục không đạt) → `khoa-sao-luu.py kiem` từ một máy khác với khoá gõ từ giấy → **Bật sao lưu tự động**. — Ai: chủ
- [ ] Giữ riêng bí mật để dựng lại máy host (`docs/PHUC-HOI-HOST.md`, mục C): khoá sao lưu, tài khoản Google sao lưu, `google-oauth.json`, `trang.khoa`, danh tính Syncthing (`cert.pem`, `key.pem`, `config.xml`), các khoá trong `%APPDATA%\TrungTam`. — Ai: chủ
- [ ] (Nên) Ổ ngoài `SAOLUU` cắm cho lượt 22h rồi rút ra cất: bản duy nhất máy host bị chiếm không xoá được (token Drive trên máy host xoá được bản trên Drive). — Ai: chủ
- [ ] Thu hồi lần đăng nhập rclone lạc trong ứng dụng Claude trên máy host: gỡ mục "rclone" ở myaccount.google.com/permissions của tài khoản đã dùng (không gỡ ứng dụng Google riêng của công ty); rồi tự xoá `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\rclone\rclone.conf`. Sau bản sửa, mục Cần để ý "cấu hình rclone lạc chỗ" tắt khi xong. — Ai: chủ
- [ ] Xem và áp bản vá lời dặn trợ lý sao lưu (agent `thu-kho`, skill `sao-luu-kho`: bỏ lịch Task Scheduler riêng, không chạy rclone hay công cụ khoá từ phiên Claude, thứ tự dựng lại máy host): `git apply C:\Users\Admin\dien-tap-sao-luu\sua-claude-sao-luu.patch` trên nhánh mới (bản trong `Cho-xoa` đã cũ). Máy không được ghi vào `.claude`. — Ai: chủ
- [ ] (Sau) Cắm ổ ngoài nhãn `SAOLUU` làm bản thứ hai, thử khôi phục từ ổ đó, cất ổ khác chỗ máy host. — Ai: chủ
- [ ] Đặt mật khẩu trang điều hành: trên máy host bấm hình người ở góc trên bên phải, chọn **Mật khẩu và đăng xuất** (hay mở http://127.0.0.1:8765/dang-nhap). Giữ mật khẩu Windows và khoá màn hình riêng cho máy host. — Ai: chủ
- [ ] Nối Telegram để cảnh báo tới được khi không ngồi trước máy host: `docs/SO-TAY-SU-CO.md` mục Thông báo qua Telegram, xong bấm **Gửi thử thông báo** ở thẻ Báo Cáo. — Ai: chủ
- [x] Kéo `app\build\Bat-trung-tam.cmd` vào thư mục Startup (`Win + R`, gõ `shell:startup`). Bản gốc nay ở `cong-cu\Bat-trung-tam.cmd` (dùng khi dựng lại máy). — Ai: chủ
- [ ] Đặt `HUB_READ_TOKEN` (32 ký tự trở lên) trên Render cho hệ thống kế toán, rồi chép đúng khoá đó vào `%APPDATA%\TrungTam\ke-toan.khoa` bằng Notepad (`docs/KET-NOI-KE-TOAN.md`). — Ai: chủ
- [ ] Chọn bàn làm kế toán: ở mục Tài khoản Bàn Việc chọn loại Kế toán cho bàn đó rồi cấp mật khẩu tạm; người đó làm số liệu như thường, cuối ngày bỏ file vào màn hình Bàn Việc hoặc lưu thẳng vào thư mục `Ke-toan`. — Ai: chủ
- [ ] Cấp mật khẩu tạm Bàn Việc cho từng bàn: trên trang máy chủ, thẻ Quản lý, mục Tài khoản Bàn Việc, rồi đưa cho người dùng. Bàn chưa được cấp thì Bàn Việc không vào được. — Ai: chủ
- [ ] Cài Bàn Việc trên máy làm việc: chép thư mục `BanViec-Bao-Long-Scrap` trên màn hình máy host sang, bấm đúp, chọn thư mục làm việc (`docs/HUONG-DAN-NHAN-VIEN.md`). — Ai: chủ
- [ ] Chia sẻ thư mục `Chung\Claude` qua Syncthing tới máy nhân viên, một chiều. — Ai: chủ
- [x] Sửa lời dặn trợ lý trong `.claude/` cho khớp cấu trúc mới (máy không được ghi vào `.claude`; bản vá soạn sẵn: `Cho-xoa\sua-claude.patch`, xem rồi chạy `git apply Cho-xoa\sua-claude.patch` trên một nhánh). — Ai: chủ
  - `SENS`, `SENS_GLOBS` nay ở `van-phong/thienkhu/may_chu/nen.py`: `skills/quet-file-nhay-cam`, `skills/ghep-may-nhan-vien`, `agents/ket-sat.md`.
  - `workdays_since` nay ở `van-phong/thienkhu/may_chu/bao_cao.py`: `skills/kiem-tra-suc-khoe`.
  - Thợ Trang (`agents/tho-trang.md`, `skills/sua-trang-van-phong`): sửa máy chủ thì sửa cả `van-phong/thienkhu/may_chu/`. Nguồn trang đã đổi tên: `head.html` thành `src/dau.html`, `src/css/*.css` (biến màu ở `nen.css`) và `src/than.html`; `s1.js` đến `s4.js` thành `src/js/du-lieu.js`, `canh-3d.js`, `mo-phong.js`, `camera.js`; `s5.js` và đầu `s6.js` thành `truc-tiep.js`; phần còn lại của `s6.js` là `bang-dieu-hanh.js`, `ke-hoach.js`, `vong-lap.js`, `ban-viec.js`, `trang.js` (thứ tự ghép ở `van-phong/src/build.py`).
  - Tài liệu đã vào `docs/`: `HUONG-DAN-DAU-NAO.md` (`agents/giao-lien.md`, `agents/ket-sat.md`, `skills/ghep-may-nhan-vien`, `skills/go-may-nhan-vien`, `skills/thien-khu-dieu-phoi`), `SO-TAY-SU-CO.md` (`skills/go-may-nhan-vien`, `skills/xu-ly-su-co`), `HUONG-DAN-SAO-LUU.md` (`skills/xu-ly-su-co`).
  - `agents/kiem-duyet.md` nói "sáu quy tắc bắt buộc trong `CLAUDE.md`"; `RULES.md` đã gộp vào nên nay là mười ba.
- [ ] (Không bắt buộc) Cho CI lưu ảnh từng thẻ giao diện mỗi PR: trong `.github/workflows/kiem-thu.yml`, bước `Kiem thu` thêm `ANH_GIAO_DIEN: anh` vào `env`; ngay sau bước đó thêm bước `- uses: actions/upload-artifact@v4` với `if: always()` và `with:` gồm `name: anh-giao-dien`, `path: anh`. Máy không tự sửa được file workflow. — Ai: chủ
- [ ] B7: xong phần mã trên nhánh `de-xuat/ocr-nho-sao-luu` (chữ OCR đã nhớ của tài liệu sao lưu không chép thì không đi theo bản sao lưu); triển khai lên Host và chạy với rclone thật CHƯA XÁC MINH: trên máy có rclone chạy `python van-phong\test_server.py test_sao_luu_that` và `python cong-cu\dien-tap-phuc-hoi.py`, rồi ghi vào mục Đã chứng minh của `docs/PHUC-HOI-HOST.md`. — Ai: chủ (đặt rclone, triển khai), Claude (chạy kiểm)
- [ ] Tín hiệu sống (B8, nhánh `de-xuat/tin-hieu-song`, chưa gộp; CHƯA XÁC MINH trên máy host): sau khi bản này lên máy host, tự đặt khoá `tin_hieu_song_url` (địa chỉ ping lấy trên dịch vụ canh ngoài) bằng Notepad trong `%APPDATA%\TrungTam\cau-hinh.json`, không đặt trong `C:\Kho\_DAU-NAO\cau-hinh.json`; rồi chạy lại lính canh một lần (từ Explorer hoặc đăng xuất rồi đăng nhập lại Windows, không từ cửa sổ của ứng dụng Claude). Làm theo `docs/HUONG-DAN-TIN-HIEU-SONG.md`; xong thì thẻ "Máy chủ" hiện "Tín hiệu sống: bật." và trang dịch vụ ngoài thấy lần gửi. — Ai: chủ
- [ ] Thu hồi C1 và `phienBan` 5 (B9, nhánh `de-xuat/thu-hoi-c1`, chưa gộp; Apps Script đang chạy trên tài khoản mẹ và ô B3 thật đang ghi gì: CHƯA XÁC MINH): sau khi PR gộp, (1) dán bản mới của `cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs` lên dự án Apps Script trong tài khoản mẹ; (2) trong lúc ô B3 chưa ghi 5, script chỉ chạy thử (không chép, không ghi mô tả, không đổi quyền): đọc ô C3 để biết bản 5 sẽ làm đúng những việc gì; (3) đồng ý thì gõ 5 vào ô B3 của trang Cài đặt; (4) lần Thu hồi thật đầu tiên làm với một bàn thử chỉ có tệp không quan trọng và xem ô Trạng thái qua ba lượt chạy, vì mọi hành vi trên Drive thật nêu ở đoạn "Mô tả bản chép" của `docs/HUONG-DAN-DRIVE-CHUAN-BI.md` còn CHƯA XÁC MINH (việc chép có mang mô tả sang không; sau khi chép chỉ tài khoản mẹ ghi được mô tả bản chép; mô tả và mã bản chép đọc lại đúng nguyên văn) và chỉ quan sát được sau khi B3 = 5. — Ai: chủ
- [ ] Trạm tự lo Drive (B11, Bàn Việc 63, chưa gộp; CHƯA XÁC MINH trên máy thật): (1) trước khi nhân sự mở Trạm, trên máy host thêm bàn thử vào `drive_chi_ban` của `cau-hinh.json` rồi khởi động lại máy chủ (từ B13 một khoá này là đủ: bàn có trong `drive_chi_ban` tự có giao diện mới, trừ bàn kế toán và bàn ghi rõ tắt trong `giao_dien_moi`); (2) quyết có tạo OAuth client (ứng dụng Google riêng của công ty) để Trạm tự thêm lối tắt thư mục bàn hay giữ bước nhân sự tự bấm: CHỜ ANH; (3) phát hành Bàn Việc 63: chủ đã phát hành tay lúc 13:12 ngày 24/11 (báo cáo Host `aaca469`); bản 64 xem dòng B12 dưới đây; (4) ca thử thật trên máy Cuong theo kịch bản quickstart của B11: đếm số cú bấm thật và ghi vào mục Nhân sự (một lần) của `docs/HUONG-DAN-DRIVE-CHUAN-BI.md`. — Ai: chủ
- [ ] Trang mới dễ hiểu (B12 bước A, specs 014, Bàn Việc 64, đã gộp PR #225; CHƯA XÁC MINH trên máy thật): phát hành Bàn Việc 64 trên máy host. Hai đường, bên nào xảy ra trước: CHƯA XÁC MINH. (a) Chủ phát hành tay (`python cong-cu/phat-hanh.py`, việc H15-phát-hành). (b) Sau khi B13 (tự phát hành, nhánh `de-xuat/tu-phat-hanh`) gộp và máy host lên bản đó mà phiếu còn 63: lượt đầu tiên, khoảng 45 giây sau khi máy chủ khởi động, tự chạy lại ba bước kiểm rồi tự phát hành 64 thật; nếu đã phát hành tay 64 thì lượt đó ra `khong-can` và lần tự phát hành đầu là 65. Muốn xem trước rồi mới cho máy tự chạy thì đặt `"tu_phat_hanh_ban_viec": "0"` trong `cau-hinh.json` trước khi máy host lên bản B13. — Ai: chủ
- [ ] Gmail chuẩn của bàn (B16 PR-1, specs 018, Bàn Việc 65; CHƯA XÁC MINH trên máy thật): trên bảng `Bảo Long - Thư mục nhân sự (quản trị)`, trang Nhân sự, gõ tiêu đề `Họ và tên` vào ô G1 rồi nhập họ và tên cho từng bàn (dùng được với script bản 5, `docs/HUONG-DAN-DRIVE-CHUAN-BI.md` mục Bảng điều khiển). Chỉ gõ Gmail chuẩn vào cột B sau khi nhân sự báo đã tạo xong Gmail; sau khi gõ, bàn tạm vắng khỏi máy chủ tới khi script cấp quyền xong (Gmail chưa có thật thì dòng thành `LỖI`). Chỉ bàn có dòng `ĐỦ`/`ĐÃ LÀM` có mã và nằm trong trần thấy thẻ ngay (trần hiện hành: CHƯA XÁC MINH, bằng chứng gần nhất chỉ Cuong); NhanvienA chờ PR-2 ghi mã và chờ mở trần. Bàn Việc 65 do máy host tự phát hành sau khi gộp. Apps Script bản 6 (tự điền Gmail chuẩn) là PR-2, dán lên tài khoản mẹ và gõ 6 vào B3 là việc riêng sau đó. — Ai: chủ

## Tiếp theo (máy làm được)

### Nâng cấu trúc dự án (17/11/2026, năm đợt, mỗi đợt một PR, không đổi hành vi)

- [x] Đợt 1: công cụ triển khai và phát hành vào `cong-cu/`; phát hành Bàn Việc một lệnh; vòng lặp nền chạy qua `thienkhu/vong.py` (lỗi trùng ghi một lần mỗi giờ, log xoay vòng, vòng lỗi liên tục lên Cần để ý); vòng AI Lab thôi ghi lỗi mỗi 6 giây khi ứng dụng điều phối tắt. — Ai: Claude
- [x] Đợt 2: kiểm thử chuyển vào `tests/` theo vùng, `van-phong/test_server.py` chỉ còn là lệnh chạy; hộp thư mẫu `tests/mau-hop-thu` hai bên cùng đọc; kiểm giao diện bằng Chrome hay Edge không cửa sổ, chạy cả trong CI. Tìm ra và sửa: máy không có WebGL thì cả trang chết. — Ai: Claude
- [x] Đợt 3: `server.py` chỉ còn nạp các phần rồi chạy; mã việc dời nguyên văn vào `thienkhu/may_chu/`, mỗi việc một file (vòng lặp về phần của nó, lệnh từ trang và `/api` ở `web.py`); kiểm thử không đổi. — Ai: Claude
- [x] Đợt 4: nguồn trang tách thành `src/dau.html`, `src/css/` (13 file), `src/than.html`, `src/js/` (10 file), ghép lại ra đúng `index.html` cũ; thư viện vào `vendor/` kèm phiên bản và giấy phép; bỏ 236 khai báo CSS chắc chắn bị đè (5,3 KB, không phải 30–40% như ước lượng). Không làm `@layer`: thử bọc lớp thì cả 18 màn chụp đều lệch (luật ở lớp sau thắng bất kể độ đặc hiệu). Bàn Việc bản 26 mang bản sửa lỗi không có WebGL của đợt 2. — Ai: Claude
- [x] Đợt 5: gốc repo chỉ còn `README.md`, `CLAUDE.md`, `TASKS.md`, `PROGRESS.md`, tài liệu khác vào `docs/`; `ARCHITECTURE.md` gộp vào `docs/KIEN-TRUC.md`, `RULES.md` gộp vào `CLAUDE.md`; `PROGRESS.md` giữ 30 dòng gần nhất, dòng cũ theo tháng ở `docs/tien-do/`. Không làm `tram/phien-ban.json`: trùng tên phiếu phát hành, còn số bản là thứ giữ Bàn Việc không tự lùi bản. — Ai: Claude

- [x] Từng bàn tự học mỗi ngày: lúc máy bàn đó mở, quản lý xem lại việc bàn đó làm xong và ghi điều đáng nhớ cho chính bàn đó. Quản lý nhớ việc đã chuyển lên chủ qua lần khởi động lại. — Ai: Claude
- [x] Nhiều tác nhân trên một máy, mỗi tác nhân một vai; vai do công ty soạn trong `Chung\Claude\vai`. — Ai: Claude
- [x] Soạn vai thật: `bao-gia`, `cong-no`, `hop-dong`, `thu-ky`, `marketing`; đội máy chủ chạy mỗi vai một trợ lý. — Ai: Claude
- [x] Đầu não lập kế hoạch, chủ duyệt, trung tâm giao việc cho từng vai. — Ai: Claude
- [x] Quản lý soát kết quả từng bước theo điều lệ, chưa đạt thì giao lại một lần kèm góp ý. — Ai: Claude
- [x] Báo cáo cuối cho một kế hoạch đã xong: `Bao-cao\Ke-hoach-<mã>.md`, do mã dựng, không gọi AI. — Ai: Claude
- [x] Nhiều trợ lý chung một thư mục ghi cùng một khối quy tắc; nhật ký bỏ file hệ thống tự ghi; dựng lại Word, Excel thì thay bản chưa ai sửa. — Ai: Claude

- [x] Thử vòng giao việc trên hai máy thật nối bằng Syncthing, ghi kết quả vào `PROGRESS.md`. — Ai: Claude. Xong 17/11/2026 (#123): chạy trọn, không ai duyệt.
- [x] Chuyển phòng Thủ Kho (sao lưu) sang khuôn phòng ban mô-đun, kèm kiểm thử. — Ai: Claude
- [x] Chuyển phòng Giao Liên (Syncthing) sang khuôn phòng ban mô-đun. — Ai: Claude
- [x] Chuyển phòng Thư Ký (báo cáo ngày) sang khuôn phòng ban mô-đun. — Ai: Claude
- [x] Trang vẽ Đồng Bộ, Sao Lưu, Báo Cáo từ dữ liệu phòng ban như các phòng khác; đưa vòng lặp và lịch chạy của chúng (kể cả nhắc việc) về vòng lặp chung. — Ai: Claude. Xong 17/11/2026 (#128).
- [x] Chỗ đăng nhập Google Drive ngay trên trang, ở toà Cloud. — Ai: Claude
- [x] Tài khoản kế toán: bỏ sổ thu chi trong Bàn Việc; kế toán làm số liệu như thường, cuối ngày bỏ file vào thư mục `Ke-toan`, máy tự đồng bộ về máy chủ; toà Sổ Sách đếm file đã nhận. — Ai: Claude
- [x] Công ty giữ bản riêng của từng file sổ sách trong `Luu-tru\_Ke-toan`, không mất theo người dùng. — Ai: Claude
- [ ] Bàn là vị trí, không phải người: đặt tên bàn theo vị trí, có thao tác đổi người ngồi bàn (khoá người cũ, gỡ máy cũ, cấp mật khẩu tạm cho người mới, hồ sơ ở lại). — Ai: Claude, chờ chủ quyết
- [x] Quy trình sổ quỹ chạy thử: tờ hướng dẫn và file mẫu của công ty, Bàn Việc kế toán tạo sổ từ mẫu, máy chủ tự kiểm, trợ lý nhận xét. — Ai: Claude
- [x] Tiền qua ngân hàng do máy ghi, kế toán chỉ giải trình trong Bàn Việc; máy canh quá hạn giải trình, việc riêng, số dư không nối liền. — Ai: Claude
- [ ] Người điều hành tự đặt khoá SePay vào file `sepay.khoa` trên máy host để toà Ngân Hàng bắt đầu ghi (xem `docs/KET-NOI-NGAN-HANG.md`). — Ai: chủ
- [x] Máy thử không tự thấy thư mục Chung: Syncthing ở máy đó ghi đường dẫn thư mục Chung là `Chung` (tương đối); Bàn Việc bản 15 tính từ chỗ Syncthing chạy. Máy thử đã lên bản 15 và kể về `thay: true`. — Ai: Claude
- [x] Chốt ngày, quỹ gọi AI riêng cho đặt tên tài liệu, thêm mục, sửa là nhớ. — Ai: Claude
- [ ] Đo một đợt 100 file thật qua đêm: mất bao lâu, tốn bao nhiêu lượt gọi. — Ai: Claude
- [ ] File giống mẫu thì xếp luôn không gọi AI: chưa làm, vì tên rõ ràng cần đọc bên liên quan và ngày trong từng file. — Ai: Claude, chờ quyết
- [x] Két tiền mặt: nối sổ quỹ với các khoản rút, nộp đã ghi từ ngân hàng; kiểm két. — Ai: Claude
- [ ] Phân công một người không phải kế toán kiểm két định kỳ và bất chợt (nút "Ghi kiểm két" ở toà Ngân Hàng). — Ai: chủ
- [x] Kéo tài liệu Google Docs của công ty về kho mỗi đêm thành file Word, Excel thật. — Ai: Claude
- [x] Tài liệu Drive vào mục lục: bàn gõ tên hay dán link Google Docs là lấy được; giờ làm kéo lại mỗi 15 phút; nhiều thư mục, tự tìm ở ba chỗ trên Drive. — Ai: Claude
- [x] Bàn Việc 60, đợt 1: ba ngăn và kệ đã duyệt theo từng bàn, hồ sơ có mã riêng, trang mới cho bàn được bật (`giao_dien_moi`). — Ai: Claude
- [x] Bàn Việc 61, 62: Tìm trong kho công ty, Gửi lên máy chủ, File đã xoá, Máy này nằm trên trang mới. — Ai: Claude
- [ ] Trang mới: Thư mục được chia sẻ, Sơ đồ văn phòng, An Giang (hiện ở `/cu`); hỏi trợ lý tự do. — Ai: Claude, chờ quyết
- [ ] Bàn Việc 60: máy chủ tạo sẵn thư mục ba ngăn trên Drive khi cấp bàn; đầu não ưu tiên bản trong kệ đã duyệt. — Ai: Claude, chờ quyết
- [ ] Người điều hành đăng nhập Google (chỉ đọc) và chọn các thư mục Drive của công ty ở toà Tài Liệu Drive; tài liệu đang nằm ở Drive riêng của nhân viên thì chuyển vào thư mục chung, hoặc chia sẻ thư mục đó cho tài khoản đã đăng nhập. — Ai: chủ
- [x] Bàn Việc: chữ gợi ý ô Lấy tài liệu nói rõ dán link được; lời nhắc khi thả file `.gdoc` đổi thành "dán link". Đi cùng bản Bàn Việc kế. — Ai: Claude (bản 24, #108)
- [ ] Người điều hành và kế toán sửa tờ hướng dẫn `Chung\Claude\ky-nang\so-quy\SKILL.md` cho đúng cách làm thật; có file Excel sổ quỹ đang dùng thì đặt vào đó với tên `mau-so-quy.xlsx`. — Ai: chủ
- [ ] Các việc kế toán nội bộ còn lại theo cùng kiểu (một tờ hướng dẫn, một file mẫu, máy tự kiểm): công nợ, bảng lương, khoá sổ tháng. — Ai: Claude, chờ chủ quyết
- [ ] Báo kết quả kiểm về cho chính người ghi sổ; nhắc khi tới cuối ngày mà bàn kế toán chưa nộp. — Ai: Claude, chờ chủ quyết
- [x] Bàn Việc phải đăng nhập mới vào được: máy chủ cấp mật khẩu tạm ngẫu nhiên cho từng bàn, lần đầu người dùng buộc phải đặt tên và mật khẩu mới. — Ai: Claude
- [x] Các bàn tự rút kinh nghiệm từ những lần kết quả bị trả lại; người điều hành trả lại một việc đã xong kèm góp ý ngay trên trang. — Ai: Claude
- [x] Quản lý chuyển lên cùng một loại việc nhiều lần mà người điều hành lần nào cũng quyết một kiểu: đầu não soạn sẵn câu điều lệ, người điều hành bấm một lần là thêm vào `DIEU-LE.md`. — Ai: Claude
- [x] Không còn người điều hành duyệt: quản lý tự quyết hết theo điều lệ, việc không chắc thì chọn cách an toàn; MausBot nói chuyện với máy chủ qua cửa MCP. — Ai: Claude (#119)
- [x] Trợ lý hay báo thiếu cùng một thứ (mẫu, bảng giá, số điện thoại): gom lại thành một dòng cần để ý, người điều hành bổ sung một lần. — Ai: Claude
- [x] Việc tự giao khi có tài liệu mới: quy tắc theo mục tài liệu, giao đội máy chủ kèm bản chép. — Ai: Claude
- [x] Người đi lại trong văn phòng 3D không đi xuyên vách kính. — Ai: Claude
- [x] Đo tốc độ khung hình của trang trên máy host (15/11/2026, RTX 5060 Ti, khung 975×522, chuyển động bật): mỗi khung 7 ms ở giữa, 11,7 ms ở mức 95%. Đủ 60 khung một giây, không cần hạ bóng đổ. — Ai: Claude
- [x] Đóng Bàn Việc thành một file chạy, để máy nhân viên không cần cài Python. — Ai: Claude
- [x] Trang hướng dẫn dùng hằng ngày cho nhân viên: `DUNG-HANG-NGAY.md`. — Ai: Claude
- [x] Tự phát hành Bàn Việc (B13): máy host tự dựng và đặt bản Bàn Việc mới sau lượt tự cập nhật đã kiểm đạt, khoá tắt `tu_phat_hanh_ban_viec`; nhánh `de-xuat/tu-phat-hanh`, chưa gộp, CHƯA XÁC MINH trên máy host. — Ai: Claude
- [x] Một khoá thay hai (B13): bàn có trong `drive_chi_ban` tự có giao diện mới, không phải sửa thêm `giao_dien_moi`; nhánh `de-xuat/tu-phat-hanh`, chưa gộp, CHƯA XÁC MINH trên máy host. — Ai: Claude
- [x] Đưa spec-kit vào repo (B15): `.specify/` (kèm hiến pháp), 9 skill `speckit-*`, 10 `LICENSE.txt`, bài `tests/test_spec_kit.py`; nhánh `de-xuat/spec-kit-vao-repo`, chưa gộp. Sau khi gộp và bản clone làm việc kéo `main` về: so mã băm tệp spec-kit ở đó với `main` rồi mới bỏ hai dòng `.specify/`, `.claude/skills/speckit-*/` trong `.git/info/exclude`. — Ai: Claude
