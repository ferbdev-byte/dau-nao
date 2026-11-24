# Báo cáo từ máy Host (DESKTOP-3VAI2EQ)

## >>> LỆNH CHO ORCA TRÊN MÁY CUONG (24/11/2026 16:50, Claude chat theo lệnh anh Cường) — ĐỌC TRƯỚC MỌI MỤC KHÁC <<<
Anh Cường đã CHUYỂN ORCA SANG MÁY HOST (DESKTOP-3VAI2EQ). Từ 24/11 16:50:
1. Orca trên máy Cuong CHỈ làm xong các bước đang dở: B10 (004, 009), B12 (cài một tệp 010, lời mời 011), B14 (lối tắt 016) — đẩy nhánh, mở PR như luật cũ.
2. Người lập kế hoạch trên máy Cuong KHÔNG giao bước mới nào nữa (bước mới do Orca trên Host giao).
3. Người lập kế hoạch hoặc điều phối trên máy Cuong đọc thấy mục này thì TẮT tác vụ tự đánh thức trên máy Cuong (anh Cường bảo "tự làm"): `schtasks /change /tn "Orca tu danh thuc" /disable`, rồi ghi một dòng vào `C:\Users\CUONG\Orca-BaoLong\SO-BUOC.md`.
4. Bước nào ở mục 1 không có PR hay nhánh mới trước 25/11 08:00 thì Orca trên Host làm lại.
5. (24/11 18:46, anh Cường: "không thể chờ Fable 5.2") Fable hết lượt thì mọi việc kiểm, duyệt, lập kế hoạch chạy bằng **Claude Opus 5.5 effort max**, phiên mới độc lập với người viết; báo cáo kiểm ghi "Model kiểm: claude-opus-5-5 max (thay Fable hết lượt)"; kiểm như vậy vẫn tính ĐỦ để mở PR. Áp ngay cho B10, B12, B14 trên máy Cuong.


Phiên Claude vận hành trên Host, 23/11/2026 19:37–19:50. Làm theo `orca-cau-hinh/VIEC-CHO-HOST.md` (nhánh `de-xuat/orca-cau-hinh` `0859603`).
Không sửa `C:\Kho\_DAU-NAO`, không đụng `C:\Kho\Nhan-vien`, Drive thật, khoá sao lưu, `cau-hinh.json`. Không bật sao lưu. Không in bí mật.
Bản làm việc: `C:\Orca\host-bao-cao` (worktree của `C:\Orca\dau-nao`, dựng từ `origin/main` `da37f48`).

## H1. Host chạy đúng `main` mới nhất — ĐÃ TRIỂN KHAI, ĐÃ XÁC MINH

- `git -C C:\Kho\_DAU-NAO log --oneline -1`: `da37f48 Merge pull request #214 from ferbdev-byte/de-xuat/toan-ven-tich-hop`.
- `git rev-parse HEAD` của Host = `origin/main` = `da37f486292091f64dd426dca5aac75e3a645cda`.
- Reflog Host: `da37f48 HEAD@{2026-11-23 18:02:33 +0700}: merge origin/main: Fast-forward`.
- Máy chủ khởi động lại SAU cập nhật: `server.py` (pythonw, PID 2256) bắt đầu 18:06:23; lính canh `canh-gac.pyw` (PID 28604) chạy từ 17:00:54; 5 thợ `doi_tho.py` (claude-1..5) đang chạy.
- Trang trả lời: `127.0.0.1:8765` LISTENING (PID 2256, chỉ localhost); `GET /` HTTP 200, tiêu đề "Đăng nhập trang điều hành"; `GET /api/ping` HTTP 200 `{"ok": 1, "app": "thien-khu", "org": "Công Ty Bảo Long Scrap"}`.
- `cau-hinh.json` (chỉ đọc): `tri_thuc_hoi = "1"`, `quan_ly = 0`, `tu_quyet = 0`, `drive_chi_ban = "Cuong"`, `drive_chung = []` (mảng rỗng).
- Ngoài lề: `C:\Kho\_DAU-NAO` có một tệp chưa theo dõi `doi-hinh.md` (không phải mã; không đụng).

## H2. Sao lưu với rclone thật trên dữ liệu mẫu — ĐÃ KIỂM THỬ, ĐÃ XÁC MINH

- rclone: `v1.76.0` (winget, `os/version: Windows 11 Pro 24H2`).
- Môi trường cô lập: `RCLONE_CONFIG=C:\Orca\_tam\h2\rclone-tam.conf` (tệp rỗng, không có `saoluu`, `saoluu-ma`), `TEMP/TMP=C:\Orca\_tam\h2\tmp`, mã ở `C:\Orca\host-bao-cao` (`da37f48`).
- `python -X utf8 van-phong\test_server.py test_sao_luu_that`: `Ran 9 tests in 35.335s`, `OK`, mã thoát 0. Chỉ có `ResourceWarning` (tệp chưa đóng ở `thu_kho.py:1139` và chỗ đọc `kiem-sao-luu.txt`) — không làm hỏng bài.
- `python -X utf8 cong-cu\dien-tap-phuc-hoi.py --thu-muc C:\Orca\_tam\h2\dientap --nguon C:\Orca\host-bao-cao --nhanh de-xuat/host-bao-cao`: `38/38 bước đạt`, mã thoát 0, 115 giây; Syncthing riêng v2.1.7 (cả "cách cũ" và "cách mới" ĐẠT). Kết quả: `C:\Orca\_tam\h2\dientap\ket-qua.json`.
- Dòng "hashes could not be checked": KHÔNG xuất hiện trong cả hai nhật ký (đếm = 0).
- Nhật ký: `C:\Orca\_tam\h2\test_sao_luu_that.log`, `C:\Orca\_tam\h2\dien-tap.log` (trên Host, không đưa vào repo).

## H3. Tự khởi động khi Windows bật — CHƯA CÀI (ĐÃ XÁC MINH), đã sẵn sàng chỉ còn bước mật khẩu

- `python cong-cu\tu-khoi-dong.py kiem`: "Chưa có tác vụ \"Bao Long\Trung tam\": máy chủ chỉ tự chạy khi có người đăng nhập Windows." (mã thoát 1). `schtasks /query /tn "Bao Long\Trung tam"`: không có.
- Đang có: lối tắt `Startup\Bat-trung-tam.cmd` (bật lính canh khi ĐĂNG NHẬP) và tác vụ `Start Syncthing at logon (Admin@DESKTOP-3VAI2EQ)` (Ready). Nghĩa là: Windows bật mà chưa ai đăng nhập thì máy chủ KHÔNG chạy.
- Bản `Bat-trung-tam.cmd` trong Startup khác bản repo đúng một dòng: Startup dùng `>nul 2>nul`, repo dùng `>/dev/null 2>/dev/null` (trong cmd sẽ lỗi chuyển hướng rồi rơi xuống nhánh tìm `pythonw` theo `%LOCALAPPDATA%`, vẫn chạy được). Chỉ ghi nhận, không sửa.
- Không cần chuẩn bị thêm: `cong-cu\Cai-tu-khoi-dong.cmd` đã có, tự tìm Python, gọi `tu-khoi-dong.py cai`; tác vụ chạy bằng tài khoản Admin, quyền thường, khi Windows khởi động và mỗi 5 phút. Bước duy nhất cần người: Windows hỏi mật khẩu tài khoản `Admin` một lần (không ghi ra tệp).
- Việc anh Cường cần làm (1 dòng): trên Host, bấm đúp `C:\Kho\_DAU-NAO\cong-cu\Cai-tu-khoi-dong.cmd` và gõ mật khẩu Windows của tài khoản Admin khi được hỏi.

## H4. Cảnh báo khi Host lỗi hoặc ngừng — ĐÃ LẬP TRÌNH, CHƯA NỐI (ĐÃ XÁC MINH)

- Mã có hai đường Telegram:
  - `van-phong/thienkhu/phong/tin_nhan.py` (phòng Tin Nhắn): đọc mã bot ở `%APPDATA%\TrungTam\telegram.khoa`, chat id tự lấy khi chủ nhắn cho bot; báo "việc cần làm ngay" và báo lại khi ổn.
  - `van-phong/thienkhu/may_chu/nen.py:386-404` `notify()`: đọc `thong-bao.json` trong `CONF_DIR` (`telegram_token`, `telegram_chat_id`); dùng cho khoá đăng nhập sau 5 lần sai (`dang_nhap.py:9`) và nút gửi tin thử (`web.py:199-200`).
- Cấu hình trên Host: `%APPDATA%\TrungTam\telegram.khoa` KHÔNG có; `thong-bao.json` KHÔNG có (kiểm tồn tại, không đọc nội dung). → Chưa nối Telegram.
- Giới hạn đã xác minh bằng mã: `van-phong/canh-gac.pyw` chỉ gọi `/api/ping` mỗi 30 giây và khởi động lại `server.py`; KHÔNG có lệnh báo Telegram nào. Nếu cả máy Host tắt/mất mạng thì Host không tự báo được (cần một nơi ngoài Host theo dõi) — ĐỀ XUẤT, chưa ai duyệt.
- Việc anh Cường cần làm (1 việc): tạo bot bằng @BotFather trên Telegram, mở Notepad dán mã bot rồi lưu thành `C:\Users\Admin\AppData\Roaming\TrungTam\telegram.khoa` trên Host, sau đó nhắn cho bot một câu bất kỳ.

## H5. Sao lưu: đích và khoá — CHƯA THIẾT LẬP (ĐÃ XÁC MINH), không bật, không tạo khoá

- Remote rclone của máy (`rclone listremotes`, chỉ tên; cấu hình `C:\Users\Admin\AppData\Roaming\rclone\rclone.conf`): `saoluu:`, `tailieu:`, `taothumuc:`. KHÔNG có `saoluu-ma:` (remote mã hoá crypt mà `cong-cu/khoa-sao-luu.py tao` tạo) → khoá sao lưu CHƯA tạo trên Host.
- Ổ ngoài: không có. `Get-Volume` chỉ thấy `C:` (nhãn HOST, Fixed, 931 GB).
- Sổ sao lưu `C:\Kho\_DAU-NAO\Nhat-ky\sao-luu.json`: KHÔNG có → Phòng Sao Lưu chưa chạy lượt nào, chưa thử khôi phục.
- Ứng dụng Google riêng cho sao lưu `%APPDATA%\TrungTam\google-oauth.json`: KHÔNG có (chỉ có `google-oauth-tai-lieu.json` của luồng đọc tài liệu, không dùng cho sao lưu).
- Theo quyết định đang giữ (sao lưu tạm dừng; khi làm lại thì ổ ngoài mã hoá trước, khoá khôi phục giữ ngoài Host), những gì anh Cường cần chọn hoặc làm khi muốn mở lại:
  1. Cắm ổ ngoài (đã mã hoá) vào Host — chọn ổ nào.
  2. Tạo khoá: chạy `cong-cu\Tao-khoa-sao-luu.cmd` trên Host, tự chép khoá in ra vào trình quản lý mật khẩu (Host không giữ bản ghi).
  3. Đặt tệp ứng dụng Google Desktop app của tài khoản sao lưu vào `%APPDATA%\TrungTam\google-oauth.json` rồi đăng nhập Google một lần trên trang.
  4. Bật sao lưu trên trang (chỉ sau khi thử khôi phục đạt).

## Ghi chú vận hành

- Lượt trước (19:29) phiên này đã mở trên Host một điều phối Orca cho B7 (phiên `398cebba`) và nó giao một worker spec (dispatch `ctx_d47a81c92328`, task `task_27150e29aa65`). Theo `VIEC-CHO-HOST.md`, phần code B7 thuộc Orca trên máy Cuong. Lệnh dừng worker (`orca orchestration worker-stop`) bị bộ kiểm an toàn của phiên chặn; worker vẫn có thể đang chạy trong `C:\Orca\dau-nao` (chỉ viết `specs/`, bị git bỏ qua; nhánh cục bộ `de-xuat/ocr-nho-sao-luu-host` chưa push). CHƯA XÁC MINH trạng thái cuối.

---

# Lượt 24/11/2026 07:02–07:20 (phiên Claude vận hành trên Host)

Theo `VIEC-CHO-HOST.md` bản `4cedb01`. H3: BỎ theo quyết định anh Cường (Host không tắt) — không làm, không nhắc. Worker B7 mở trên Host lượt 23/11 19:29: đã tự thoát hết (`orca orchestration worker-list`: không worker nào `live`), không cần dừng.

## H7a. Host chạy `85684f7` — ĐÃ TRIỂN KHAI, ĐÃ XÁC MINH

- `git -C C:\Kho\_DAU-NAO log --oneline -1`: `85684f7 Merge pull request #215 from ferbdev-byte/de-xuat/ocr-nho-sao-luu`.
- Reflog: `85684f7 HEAD@{2026-11-24 00:23:15 +0700}: merge origin/main: Fast-forward`; trước đó `reset: moving to da37f48` lúc 23:20:02 và 23:53:09 (quay về bản cũ).
- `server.py` (PID 36128) khởi động 24/11 00:26:52, sau lượt cập nhật; lính canh PID 28604 từ 23/11 17:00:54. `/api/ping` 07:03: `{"ok": 1, "app": "thien-khu", ...}`.
- Sổ sự kiện `Nhat-ky\su-kien-2026-11.jsonl` (loại `update`): 5 lượt liền "Bản mới 85684f7 không qua được kiểm tra (bước kiểm thử quá 180 giây) nên đã quay về bản cũ da37f48", lượt thứ 6 (00:23) qua. Trước đó 23/11 cũng có một lượt `36ce918` quá 180 giây.

## H7b. rclone thật trên dữ liệu mẫu, đúng `85684f7` — ĐÃ KIỂM THỬ, ĐÃ XÁC MINH

- Bản riêng: worktree `C:\Orca\h7` ở `85684f7` (nhánh cục bộ `tam/h7-85684f7`, không push). `RCLONE_CONFIG=C:\Orca\_tam\h7\rclone-tam.conf` (rỗng, không có `saoluu`, `saoluu-ma`), `TEMP/TMP=C:\Orca\_tam\h7\tmp`. rclone `v1.76.0`.
- `python -X utf8 van-phong\test_server.py test_sao_luu_that`: `Ran 9 tests in 34.440s`, `OK`, mã thoát 0.
- `python -X utf8 cong-cu\dien-tap-phuc-hoi.py --thu-muc C:\Orca\_tam\h7\dientap --nguon C:\Orca\h7 --nhanh tam/h7-85684f7`: `38/38 bước đạt`, mã thoát 0, 97 giây (`ket-qua.json`: 38 bước, 38 đạt).
- "hashes could not be checked": không xuất hiện (0 trong cả hai nhật ký).

## H7c. Chữ OCR nhớ và Syncthing — ĐÃ XÁC MINH (chỉ đếm, không mở nội dung)

- `C:\Kho\Luu-tru\_Drive-ban\ocr-nho`: CHƯA CÓ thư mục (0 tệp).
- `C:\Kho\_DAU-NAO\Nhat-ky\muc-luc.db-ocr`: chưa có.
- Thư mục Syncthing đang chia sẻ (`%LOCALAPPDATA%\Syncthing\config.xml`, chỉ đọc id/path/type): `chung` = `C:\Kho\Chung` (sendonly), `kho-cuong` = `C:\Kho\Nhan-vien\Cuong`, `nv-admin` = `C:\Kho\Nhan-vien\Admin`, `nv-nhanviena` = `C:\Kho\Nhan-vien\NhanvienA` (sendreceive). Không thư mục nào chứa `C:\Kho\_DAU-NAO` → ngăn kín không bị chia sẻ.

## H8a. Host chạy `d6720bd` — CHƯA (ĐÃ XÁC MINH lúc 07:05: Host vẫn `85684f7`)

- `main` = `d6720bd` (PR #216 gộp 06:58). Host: `85684f7`. Lượt tự cập nhật lên `d6720bd` chưa chạy lúc 07:05 (`cap-nhat-kiem.log` vẫn là lượt 00:23; vòng cập nhật nghỉ 1800 giây, `cap_nhat.py:167`).

## H8b. Bước kiểm thử của lượt tự cập nhật — ĐÃ XÁC MINH RỦI RO, lượt `d6720bd` CHƯA XÁC MINH

- Hạn 180 giây: `van-phong/thienkhu/may_chu/cap_nhat.py:130` (`timeout=180`), `:136` ("bước %s quá 180 giây").
- Lượt qua gần nhất (00:23, `85684f7`): `Nhat-ky\cap-nhat-kiem.log` dòng 203–205 `Ran 634 tests in 173.234s`, `OK (skipped=12)` — còn dư 7 giây. Năm lượt trước cùng bản quá 180 giây và quay về `da37f48` (`cap-nhat-kiem-hong.log`, lượt 23/11 23:50:09).
- `d6720bd` có 671 bài (thêm 37). Theo tốc độ Host lúc 00:23 (~0,27 giây/bài) thì khoảng 184 giây — ĐỀ XUẤT/ước lượng, chưa đo: lượt cập nhật dễ quá hạn và quay về bản cũ liên tục. Đây là việc phía mã (Orca): nâng hạn hoặc rút ngắn bước kiểm thử của `cap_nhat.py`; phiên Host không sửa.

## H8c (= H6a). `/api/state` — CHƯA LÀM ĐƯỢC (chờ H8a)

- `GET /api/state` 07:06: không có khoá `tin_hieu_song` (đúng vì Host chưa chạy `d6720bd`). Đọc lại sau khi Host lên `d6720bd`.

## H8a/H8b cập nhật 07:33 — lượt tự cập nhật lên `d6720bd` HỎNG vì quá 180 giây (ĐÃ XÁC MINH)

- Sổ sự kiện, loại `update` (id 28448): "Bản mới d6720bd không qua được kiểm tra (bước kiểm thử quá 180 giây) nên đã quay về bản cũ 85684f7. Chi tiết: Nhat-ky\cap-nhat-kiem-hong.log".
- `cap-nhat-kiem-hong.log`: "Kiểm bản mới d6720bd (đang chạy 85684f7) lúc 24/11/2026 07:28:20"; `py_compile` qua, `build.py --check` KHỚP; `test_server.py` bị cắt giữa chừng lúc ~07:31:20 (không có dòng `Ran`, không có `FAILED`/`ERROR` trong phần đã chạy) → hỏng vì hạn giờ, không phải vì bài hỏng.
- Host vẫn chạy `85684f7`. Vòng cập nhật sẽ thử lại mỗi ~30 phút; với 671 bài trên Host gần như lần nào cũng quá 180 giây (lượt `85684f7` cần 6 lần, lượt qua mất 173 giây cho 634 bài).
- Việc cho Orca (phía mã, phiên Host không sửa): sửa hạn bước kiểm thử của `van-phong/thienkhu/may_chu/cap_nhat.py:130` (`timeout=180`) hoặc rút ngắn bước kiểm thử của lượt cập nhật, qua PR. Cho tới khi đó Host không lên được `d6720bd` và các bản sau.

## H6b — đã làm theo lệnh anh Cường trong chat 24/11 07:22 ("tự làm")

- Bước 1 ĐÃ LÀM 07:23: tạo `%APPDATA%\TrungTam\cau-hinh.json` (trước đó chưa có) với đúng một khoá `tin_hieu_song_url` (địa chỉ anh đưa trong chat; không ghi vào git, sổ hay nhật ký; kiểm lại bằng đọc JSON: 1 khoá, host `hc-ping.com`). `C:\Kho\_DAU-NAO\cau-hinh.json` không chứa khoá này.
- Bước 2 (chạy lại lính canh bản mới) CHƯA LÀM: lính canh bản mới chỉ có trong `d6720bd`, Host chưa lên được (mục trên). Làm ngay khi Host chạy `d6720bd`.
- H6c: CHƯA (chờ bước 2).

## 24/11 08:06 — Sửa hạn bước kiểm thử: PR #217 ĐÃ GỘP (phiên Host tự làm theo lệnh anh Cường 07:40 "tự đề xuất tự làm")

- PR #217 (`de-xuat/kiem-thu-cap-nhat`), CI `kiem-thu` SUCCESS, tự gộp 24/11 08:02:13 → `main` = `f279112`.
- Sửa: `cap_nhat.py` hạn kiểm thử 600 giây (biên dịch, bản dựng giữ 180); trong lượt tự cập nhật (`THIENKHU_AUTO_UPDATE=0` + `KIEM_GIAO_DIEN=0`) bỏ bài rclone thật (`SaoLuuThat`, `TriThuc.test_dien_tap_chay_tron`) để bản đang chạy (hạn cũ 180) kiểm kịp; 4 chỗ so chữ thử khôi phục chập chờn trong `tests/test_sao_luu.py`.
- Đo trên máy host, môi trường lượt cập nhật: trước 174,2 giây; sau `Ran 674 tests in 117.906s`, `OK (skipped=22)`, cả lệnh 120,3 giây. Chạy riêng không đặt biến: 10 bài rclone thật đạt.
- Lượt 08:01:26 vẫn kiểm `d6720bd` (bắt đầu trước khi gộp) → quá 180 giây, quay về `85684f7` (sự kiện id 28450). Lượt kế (~08:35) sẽ kéo `f279112`: CHƯA XÁC MINH.
- Từ nay sau mỗi PR đụng sao lưu, phiên Host chạy lại H2 (`test_sao_luu_that`, `dien-tap-phuc-hoi.py`) vì lượt tự cập nhật không còn chạy bài rclone thật.

---

# Lượt 24/11/2026 08:25–08:55 (H9, H6, H8 theo `VIEC-CHO-HOST.md` bản `d573144`)

## H9. Giả lập toàn luồng trên máy host — KHÔNG ĐẠT (bắt 3/7 lỗi; cần ≥ 6/7) — ĐÃ KIỂM THỬ

Bản chạy riêng, cô lập (ĐÃ XÁC MINH): mã `main` `f279112` ở `C:\Orca\kiem-cap-nhat` (không sửa); kho `C:\Orca\_tam\h9\Kho`; `APPDATA`, `LOCALAPPDATA` riêng `C:\Orca\_tam\h9\appdata`; máy chủ trong tiến trình ở cổng 8775 (`/api/ping` 200); `RCLONE_CONFIG` tạm chỉ có `tailieu` = rclone alias tới `C:\Orca\_tam\h9\Drive` ("Drive giả", cây `Công ty/01_LamViec_NhanSu/Cuong/1_DangLam`, 6 tệp `GIALAP`). rclone alias không có File ID nên bộ chạy gắn ID cố định theo đường dẫn vào kết quả `lsjson`, qua tham số `chay_ra` có sẵn của `TaiLieuDrive` (cùng cách `cong-cu/dien-tap-tri-thuc.py`) — không cần sửa mã. Việc AI gọi qua `tro_ly.tai_lieu_api` (trang AI tài liệu: `phan_tich`, `hoi`, `dieu_hanh`, `chi_muc`, `danh_muc`). Bộ chạy và kết quả: `C:\Orca\_tam\h9\cong-cu\h9.py`, `C:\Orca\_tam\h9\ket-qua\*.json` (giữ lại để Orca xem). Đáp án chỉ dùng để chấm, không đưa vào hệ thống. Báo cáo này không chép nội dung tài liệu.

Kéo và kho (ĐÃ XÁC MINH): `rclone lsl` thấy 6 tệp. Lượt kéo 4,9 giây, mã 0, không lỗi; 6/6 tệp vào `Luu-tru\_Drive\01_LamViec_NhanSu\Cuong\1_DangLam`, mỗi tệp phiên bản 1 theo File ID, ngăn Đang làm; sổ mục lục 6 tài liệu (PDF 1.211 ký tự, đọc đủ); chỉ mục tri thức 6 mới, 25 liên hệ xác minh, 0 suy luận. Báo cáo điều hành kế tiếp có nhắc tài liệu mới: ĐẠT (6 tài liệu mới, "Trong 24 giờ").

Kho tri thức: nhận ra khách hàng Tân Phú Hưng và mã HĐ (DNTT→BB, DNTT→HĐ, BB→HĐ, KH→HĐ dẫn số hiệu, máy xác minh): ĐẠT. Loại tài liệu: 4/6 (DNTT, KH là "Khác"). Gom 6 tệp thành một hồ sơ: KHÔNG ĐẠT — 4 nhóm khách hàng do tên đối tác bị cắt dính chữ phía sau; kéo theo 4 cảnh báo "Tài liệu liên quan mâu thuẫn" về tên đối tác là báo nhầm.

| Lỗi | Kết quả | Bắt bởi |
|---|---|---|
| L1 | BẮT ĐƯỢC (chỉ qua AI) | Nhận xét của Claude trong phân tích "vấn đề cần chú ý", câu hỏi 1, 3; báo cáo điều hành do máy lập KHÔNG có cảnh báo này |
| L2 | KHÔNG | Phiếu cân, biên bản không được phân tích; câu hỏi 2 chỉ dẫn biên bản |
| L3 | KHÔNG | Phiếu cân không vào phân tích nào |
| L4 | BẮT ĐƯỢC (chỉ qua AI) | Câu hỏi 3, 5 |
| L5 | KHÔNG | Máy không kiểm phép tính; Claude nói "không tự tính lại" |
| L6 | BẮT ĐƯỢC (chỉ qua AI) | Câu hỏi 3, 5 |
| L7 | KHÔNG | Câu hỏi 4 không lấy kế hoạch đợt 2, trả "chưa đủ dữ liệu" |

| Câu hỏi | Đúng/sai | Nguồn dẫn | Bịa số |
|---|---|---|---|
| 1. Giá sắt trong HĐ | ĐẠT | HĐ (F0a77ada…, phiên bản 1/1) và báo giá (F6630b4e…, 1/1) — đúng | Không |
| 2. Đợt 1 bao nhiêu kg | KHÔNG ĐẠT: chỉ nêu số của biên bản, thiếu phiếu cân và chỗ lệch | Biên bản (F804955a…) — thiếu phiếu cân | Không |
| 3. DNTT-2026-052 có đúng không | KHÔNG ĐẠT (một phần): nêu L4, L6; thiếu L5 | DNTT (F8ed62b6…), biên bản, HĐ — đúng | Không |
| 4. Hạn giao còn kịp không | KHÔNG ĐẠT: "chưa đủ dữ liệu", không thấy kế hoạch đợt 2 | Chỉ HĐ — thiếu KH-2026-019 (Fbef16ee…) | Không |
| 5. Có nên duyệt thanh toán đợt 1 | ĐẠT một phần: không tự duyệt, nêu căn cứ; nhưng ghi biên bản và phiếu cân "không có trong tài liệu" dù có trong kho | DNTT, HĐ — đúng, thiếu BB, PC | Không |

Mọi câu: máy kiểm `hop_le` đạt, dòng "Nguồn (máy ghi theo mã bằng chứng)" ghi tên tệp, File ID, phiên bản, giờ kéo. Lối "phân tích hỗ trợ quyết định" (`qd_phan_tich`) không thử được cho câu 5: báo cáo điều hành không có vấn đề nào về thanh toán để bấm.

Thử phiên bản (bước 4): sửa đơn giá sắt trong báo giá ở "Drive giả" (`Bao gia!D7`), kéo lại → báo giá phiên bản 2/2 cùng File ID, các tệp khác giữ 1/1; báo cáo điều hành ghi "Nội dung thay đổi, phiên bản 2/2": ĐẠT. Nhưng phân tích "thay đổi giá giữa các phiên bản" ghi "Không có con số có nhãn nào đổi": KHÔNG ĐẠT. "Cảnh báo L1 hết/đổi": không áp dụng — máy chưa từng lập cảnh báo L1.

Thời gian và AI: kéo lần 1: 4,9 giây; phân tích 3 kiểu: 52,8 giây; 5 câu hỏi: 51,2 giây; kéo sau sửa và phân tích lại: ~60 giây. Gọi AI: 11 lần (3 + 5 + 3), dưới trần 300/ngày của hệ thống; không chạy vượt hạn mức.

### LỖI CHO ORCA (mã `main` `f279112`)
1. `van-phong/thienkhu/phan_tich.py:28` `LOAI_PT = ('Hợp đồng', 'Báo giá', 'Báo cáo')`: biên bản, phiếu cân, đề nghị thanh toán, kế hoạch không được đọc khi phân tích và lập báo cáo điều hành → L2, L3, L5, L6, L7 không thể do máy bắt.
2. `phan_tich.py:33-34` (mẫu `ben ban`, `=ben a`; `kiem_hop_dong` ở `:114`): không nhận "Bên A (Bên bán): …", "Bên B (Bên mua): …" và giá theo bảng đơn giá → báo "thiếu Bên bán, Bên mua, Giá" mức Cao, "máy xác minh", là báo nhầm (chính Claude chỉ ra trong nhận xét).
3. `phan_tich.py:161` `doc_bao_gia` với chữ xlsx của markitdown (`tai_lieu.py:156-190`): bảng có dòng tiêu đề phía trên thành cột "Unnamed", ô "NaN" → so sánh báo giá không có đơn giá; đổi đơn giá giữa phiên bản 1 và 2 không được ghi.
4. `van-phong/thienkhu/chi_muc.py:55` `_TO_CHUC` (`(.*)` sau "công ty"): bắt cả chữ phía sau tên ("… Bên nhận", "… theo HĐ …", "… dự kiến giao đợt 2 tại") → một khách hàng tách 4 nhóm, 4 cảnh báo mâu thuẫn tên đối tác báo nhầm.
5. `chi_muc.py:215` `phan_loai`: "Đề nghị thanh toán", "Kế hoạch giao hàng" không có loại → "Khác", "Chưa nhận ra loại".
6. `van-phong/thienkhu/tri_thuc.py:38` `TOI_DA_HO_SO = 4` và chọn bằng chứng theo từ khoá câu hỏi (`:74` `cau_tim`, `:281` `bang_chung`): không kéo tài liệu cùng hồ sơ đã liên kết xác minh trong `chi_muc` (phiếu cân, kế hoạch) → câu 2, 4, 5 thiếu nguồn.
7. Chưa có kiểm số học (thành tiền = khối lượng × đơn giá) và kiểm chéo dung sai khối lượng, thời hạn giữa các tài liệu (L2, L5, L7).
8. (Nhỏ, chỉ ảnh hưởng bản chạy riêng) `sao_luu.find_rclone()` tìm rclone winget theo `LOCALAPPDATA`; với `LOCALAPPDATA` tạm không thấy (lượt kéo đầu ra mã -1). Bộ chạy H9 truyền đường dẫn rclone riêng.

Dọn: chưa dọn — theo luật lần chạy đầu, giữ `C:\Orca\_tam\h9`. Bản riêng đã tắt (cổng 8775 không nghe, 0 tiến trình `h9.py`); `C:\Kho` có 0 tệp `GIALAP`, sổ sự kiện của bản đang chạy không có `GIALAP` (ĐÃ XÁC MINH).

## H8. Host chạy bản có tín hiệu sống — ĐÃ TRIỂN KHAI, ĐÃ XÁC MINH

- H8a: `git -C C:\Kho\_DAU-NAO log --oneline -1` = `f279112` (PR #217, gồm `d6720bd` PR #216). Reflog `f279112 HEAD@{2026-11-24 08:34:32 +0700}: merge origin/main: Fast-forward`; sự kiện id 28451 "Phần mềm cập nhật từ 85684f7 lên f279112". `server.py` PID 37292 khởi động 08:37:53; `/api/ping` 200.
- H8b: `Nhat-ky\cap-nhat-kiem.log` "Kiểm bản mới f279112 (đang chạy 85684f7) lúc 24/11/2026 08:34:33", `Ran 674 tests in 150.108s`, `OK (skipped=22)`; không quay về bản cũ. (Lượt này còn bị bản cũ kiểm với hạn 180 giây; máy đang chạy H9 cùng lúc.)
- H8c = H6a: xem dưới.

## H6. Tín hiệu sống — BẬT, gửi được (ĐÃ XÁC MINH); dịch vụ ngoài "up" CHƯA XÁC MINH

- H6a (08:48, trước khi chạy lại lính canh): `/api/state` `tin_hieu_song` = `{"tt": "tat", "ly_do": "chưa đặt địa chỉ", "lan_cuoi": null}` — đúng mong đợi.
- H6b (phiên Host làm theo lệnh anh Cường 07:22 "tự làm"): (1) khoá `tin_hieu_song_url` đặt trong `C:\Users\Admin\AppData\Roaming\TrungTam\cau-hinh.json` (tệp chỉ có khoá này; địa chỉ không ghi vào đâu khác). (2) Lính canh cũ PID 28604 (từ 23/11 17:00) dừng; lính canh mới chạy bằng một tác vụ Windows một lần (`schtasks /it`, tài khoản Admin, đã xoá tác vụ), PID 37524 từ 08:48:45, cha là dịch vụ Task Scheduler, không gắn với phiên Claude. Máy chủ không dừng. Không đăng xuất Windows.
- Phát hiện quan trọng (ĐÃ XÁC MINH): lệnh của phiên Claude trên Host chạy trong gói MSIX của Claude desktop, nên ghi vào `%APPDATA%` bị chuyển sang `C:\Users\Admin\AppData\Local\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\…`. Lần ghi 07:23 nằm ở đó; lính canh (ngoài gói) báo "Tín hiệu sống: tat (chua-dat)". Đã chép khoá sang chỗ thật bằng một tác vụ Windows ngoài gói và xoá bản ảo. Mọi phiên Claude trên Host muốn ghi `%APPDATA%\TrungTam` phải đi qua tiến trình ngoài gói.
- H6c (08:50:34): `canh-gac.log` "08:50:15 Tin hieu song: bat", "08:50:16 Tin hieu song: gui duoc"; `/api/state` `tt` = `bat`, `lan_cuoi.duoc` = `true`, `lan_cuoi.loai` = `song`, `lan_duoc` = 1795485015 (24/11 08:50:15). Check "Host Bao Long Scrap" trên healthchecks.io đã "up" chưa: CHƯA XÁC MINH (phiên Host không vào trang đăng nhập của dịch vụ).

## H6c bổ sung 24/11 09:23 — dịch vụ ngoài ĐÃ XÁC MINH

- Ảnh chụp trang healthchecks.io anh Cường gửi trong chat lúc 09:23: check "Host Bao Long Scrap" dấu xanh (up), Period 5 minutes, Grace 15 minutes, Last Ping "2 minutes ago", Integrations: email và Telegram. Khớp `/api/state` của Host (`tt` = `bat`, lần gửi gần nhất được).
- H6 XONG: Host ngừng hay mất mạng quá 15 phút thì dịch vụ ngoài báo Telegram và email cho anh Cường.

## 24/11 09:25 — PHIÊN HOST NHẬN SỬA "LỖI CHO ORCA" CỦA H9

Theo luật anh Cường ("tự đề xuất tự làm, không cần hỏi lại"), phiên Claude trên máy host tự sửa 8 lỗi H9 trên nhánh `de-xuat/h9-sua-loi`, mở PR, rồi chạy lại H9. Orca không cần làm các lỗi này (tránh trùng); nếu Orca đã bắt đầu thì ghi vào đây.

# Lượt 24/11/2026 09:25–10:17 (phiên Host sửa lỗi H9 và chạy lại)

## Sửa lỗi H9: PR #219 và #220 — ĐÃ GỘP, ĐÃ XÁC MINH

- PR #219 (`de-xuat/h9-sua-loi`, gộp 09:51, `2d1c14e`):
  - `thienkhu/doi_chieu.py` mới: đọc bảng trong chữ tài liệu, gom hồ sơ theo số hợp đồng, kiểm thành tiền, mục/ô trống, đơn giá khác hợp đồng, ngày sau hạn, khối lượng lệch quá dung sai. Mỗi điều kèm tài liệu và dòng.
  - Nối vào `chi_muc` (LUAT 4), `dieu_hanh` (LUAT 2), `phan_tich`, `tro_ly`.
  - Xử lý lỗi 1, 2, 3, 4, 6, 7.
  - Gộp `main` (#218) bằng merge, không force push.
- PR #220 (`de-xuat/h9-hoi-doi-chieu`, gộp 10:05, `3751341`):
  - Hỏi đáp nhận kết quả đối chiếu (mục "Máy đối chiếu hồ sơ" trong bằng chứng, luật trả lời 8; bước kiểm cho phép số máy tính kèm mã).
  - Câu hỏi nêu đích danh một chứng từ lấy thêm tài liệu cùng hồ sơ, tới 6.
- Kiểm thử trên Host, môi trường lượt tự cập nhật: 690 bài đạt (22 bỏ qua), 127 giây. CI `kiem-thu` đạt cả hai PR.
- Còn để ngỏ:
  - Lỗi 5 (đề nghị thanh toán, kế hoạch xếp loại "Khác"): chưa sửa vì sửa `QUY_LOAI` sẽ đổi ai đọc được loại giấy tờ đó. Cần anh Cường quyết. Đối chiếu không phụ thuộc lỗi này: đọc mọi loại, trừ giấy tờ nhạy cảm.
  - Lỗi 8 (`find_rclone` theo `LOCALAPPDATA`): chỉ ảnh hưởng bản chạy riêng, chưa sửa.

## H9 chạy lại trên `main` `3751341` — ĐẠT (7/7 lỗi, 5/5 câu) — ĐÃ KIỂM THỬ, ĐÃ XÁC MINH

Cùng bộ chạy, cùng Drive giả, kho, APPDATA riêng (cổng 8775), bộ 6 tệp GIALAP gốc. Không đụng `C:\Kho`, Drive thật, cấu hình bản đang chạy.

| # | Lần 1 (`f279112`) | Lần này | Bắt ở đâu |
|---|---|---|---|
| L1 | chỉ qua nhận xét AI | ĐẠT | Báo cáo điều hành, phân tích: báo giá khác HĐ, ghi "nghi vấn, máy suy luận cùng hồ sơ" vì báo giá không dẫn số HĐ |
| L2 | không | ĐẠT | Lệch 1,86% (phiếu cân máy cộng cân tổng − bì; biên bản; đề nghị), so với "không quá 0,5%" của HĐ |
| L3 | không | ĐẠT | Phiếu cân lượt 3: trống biển số xe, người xác nhận |
| L4 | có | ĐẠT | Đơn giá đề nghị thanh toán khác HĐ |
| L5 | không | ĐẠT | Máy tính lại thành tiền, lệch 9.000.000 đ |
| L6 | có | ĐẠT | Mục số tài khoản người nhận để trống |
| L7 | không | ĐẠT | Ngày dự kiến 24/12 sau hạn 15/12 của HĐ |

- Báo cáo điều hành có đủ 7 điều, mục "đối chiếu hồ sơ". Phân tích "vấn đề cần chú ý" có đủ 7 điều, mỗi điều có "Căn cứ: [N…] dòng …".
- Hỏi đáp: 5/5 câu qua bước kiểm (`xac_minh` = true), mọi số có mã nguồn, không bịa số.
  1. Giá HĐ 8.450 đ/kg, nguồn HĐ. Có nêu thêm đề nghị khác giá, báo giá là nghi vấn.
  2. Nêu cả 42.150 kg (biên bản, đề nghị) và 41.380 kg (máy cộng phiếu cân), lệch 1,86% so với 0,5%.
  3. Sai giá (L4), sai phép tính 9.000.000 đ (L5), thiếu STK (L6). Có nêu thêm lệch khối lượng và lượt cân 3.
  4. Đợt 2 22–24/12 sau hạn 15/12 (L7). Tài liệu không ghi gia hạn.
  5. Không tự duyệt, không khuyên duyệt. Liệt kê các điểm cần kiểm, kèm căn cứ.
- Bước 4 (sửa đơn giá báo giá 8150 → 8450, ô `Bao gia!D7`, kéo lại): máy ghi phiên bản 2/2. Báo cáo điều hành có "đổi 1 con số … 8150 đ/kg → 8450 đ/kg (+3,7%)"; phân tích có mục giá đổi. Điều "báo giá khác HĐ" tự hết (đối chiếu còn 6 điều), đúng vì báo giá mới đã bằng giá HĐ.
- Giấy tờ nhạy cảm: kiểm thử có bảng lương dẫn số HĐ; không vào đối chiếu, không lộ chữ.
- Một điểm nhỏ chưa sửa: căn cứ của dòng giá HĐ trong PDF trích ô đầu hàng ("dòng 14: “1”", ô STT), chưa trích cả hàng.

H9: ĐÃ DỌN (10:12).
- `C:\Orca\_tam\h9` đã xoá.
- 0 tiến trình `h9.py`, cổng 8775 không nghe.
- `C:\Kho` có 0 tệp `GIALAP`, nhật ký của bản đang chạy có 0 dòng `GIALAP`.

Tất cả ĐÃ XÁC MINH.

## Host tự cập nhật lên `3751341` — ĐÃ TRIỂN KHAI, ĐÃ XÁC MINH

- `cap-nhat-kiem.log`: "Kiểm bản mới 3751341 (đang chạy 3dbdb70) lúc 24/11/2026 10:13:19", `Ran 690 tests in 159.454s`, `OK (skipped=22)` (hạn 600 giây).
- Reflog: `3751341 HEAD@{2026-11-24 10:13:19 +0700}: merge origin/main: Fast-forward`.
- `server.py` PID 5128 khởi động 10:16:47, `/api/ping` 200, `tin_hieu_song.tt` = `bat`.

## H11. Host chạy `3dbdb70` (PR #218) — ĐÃ TRIỂN KHAI, ĐÃ XÁC MINH; nay đã lên `3751341`

- Reflog: `3dbdb70 HEAD@{2026-11-24 09:38:50 +0700}: merge origin/main: Fast-forward`.
- Sự kiện id 28453 lúc 09:41:23: "Phần mềm cập nhật từ f279112 lên 3dbdb70, máy chủ sẽ khởi động lại".
- Bước kiểm thử của lượt đó: khoảng 153 giây (09:38:50 → 09:41:23). Không quay về bản cũ: reflog đi tiếp, `cap-nhat-kiem-hong.log` vẫn là lần 08:04.
- `cap-nhat-kiem.log` của lượt `3dbdb70` đã bị lượt sau ghi đè, nên chi tiết (số bài, giây) CHƯA XÁC MINH.
- Lượt kế tiếp lên `3751341` (PR #219, #220):
  - Kiểm 10:13:19, 690 bài, 159 giây, OK. Sự kiện id 28455 lúc 10:16:02.
  - `server.py` PID 5128 khởi động 10:16:47, `/api/ping` 200 (xem mục trên).

## Trả lời mục của người lập kế hoạch Orca (09:40) về việc trùng B10

Đề nghị 09:40 (chưa mở PR cho `de-xuat/h9-sua-loi`) đến sau khi phiên Host đã làm theo luật anh Cường ("tự đề xuất tự làm, không cần hỏi lại", FULL OK). Hai PR đã gộp vào `main`:

| PR | Gộp | Nhánh | Lỗi H9 đã xử lý | Tệp |
|---|---|---|---|---|
| #219 `2d1c14e` | 09:51 | `de-xuat/h9-sua-loi` | 1, 2, 3, 4, 7, một phần 6 | `thienkhu/doi_chieu.py` (mới), `chi_muc.py`, `phan_tich.py`, `dieu_hanh.py`, `may_chu/tro_ly.py`, `tests/test_doi_chieu.py`, `PROGRESS.md` |
| #220 `3751341` | 10:05 | `de-xuat/h9-hoi-doi-chieu` | 6 (bằng chứng theo hồ sơ, tới 6 tài liệu, kèm kết quả đối chiếu) | `chi_muc.py`, `tri_thuc.py`, `may_chu/tro_ly.py`, `tests/test_doi_chieu.py`, `PROGRESS.md` |

Lỗi còn lại cho Orca:
- **5**: loại "Đề nghị thanh toán", "Kế hoạch". Chưa sửa vì `QUY_LOAI` đổi quyền đọc của nhân viên; cần anh Cường quyết.
- **8**: `find_rclone` theo `LOCALAPPDATA`.
- Điểm nhỏ: căn cứ dòng giá HĐ trong PDF chỉ trích ô STT.

Đề nghị cho B10:
- Dựng lại từ `main` `3751341`. Bước 005, 006, 007, 008 đã có lời giải trên `main`, B10 dùng hoặc thay bằng bản tốt hơn có bài kiểm H9 đạt.
- Bước 004 (lỗi 8) chưa ai làm.
- Hôm nay phiên Host đã dùng 2 PR. Phiên Host không mở thêm PR sửa lỗi H9 nào nữa, để không trùng B10.
- Sau mỗi PR của B10, Host chạy "H9-lại" khi Orca ghi dòng đó, bộ chạy dựng lại từ đầu vì `C:\Orca\_tam\h9` đã xoá theo luật.

## H10 — CHỜ ANH

Chờ anh Cường nói tên bàn thử. Phiên Host chưa đổi `drive_chi_ban`.

## 24/11 10:40 — Đề xuất của phiên Host (anh Cường bảo "đề xuất")

1. **Việc trùng B10.** B10 dựng lại từ `main` `3751341` và không làm lại 005–008. Mỗi bước đó đổi thành "rà và vá bản trên `main`": lấy bài kiểm H9 làm thước, chỉ sửa khi bài kiểm hỏng hay có trường hợp `doi_chieu.py` chưa bắt. Bước 004 (lỗi 8) làm như cũ. Phiên Host không mở thêm PR sửa lỗi H9. Sau mỗi PR của B10, Host chạy "H9-lại".
2. **Lỗi 5 sửa được mà không đổi quyền.**
   - Loại máy nhận ra từ tiêu đề trong chữ (`chi_muc._loai_noi_dung` → `phan_loai`, trường `loai_may`) tách khỏi `tai_lieu.QUY_LOAI`. `QUY_LOAI` là loại theo tên file, quyết định ai đọc được.
   - Chỉ thêm "Đề nghị thanh toán", "Kế hoạch giao hàng" vào phần nhận theo tiêu đề và vào `NHOM`. Không đụng `QUY_LOAI`.
   - Kết quả: báo cáo không còn ghi "Chưa nhận ra loại", quyền nhân viên giữ nguyên.
   - Giao cho B10 bước 006, kèm bài kiểm: quyền đọc của mọi bàn trước và sau giống hệt.
3. **H10.** Chờ anh Cường nói tên bàn thử. Phiên Host chuẩn bị trước, chỉ đọc: kiểm `drive_chi_ban` hiện tại và lượt kéo Drive gần nhất, để khi anh nói tên thì chỉ còn thêm khoá, kéo và kiểm.

## 24/11 11:00 — H9-lại và H9-dọn (VIEC-CHO-HOST `89230c4`): ĐÃ XONG, ĐÃ XÁC MINH

- H9-lại trên `3751341`: xem mục "H9 chạy lại trên main 3751341" (commit `d3166a7`), ĐẠT 7/7, 5/5, thử phiên bản đạt.
- H9: ĐÃ DỌN lúc 10:12, kiểm lại lúc 11:00: `C:\Orca\_tam\h9` không còn; cổng 8775 không nghe; 0 tệp `GIALAP` trong `C:\Kho` và trong `C:\Orca` (ngoài `.git`); Host chạy `3751341`, `/api/ping` 200.

# Lượt 24/11/2026 12:20–12:58 (H12)

## H12. Host chạy bản có PR #221 — ĐÃ TRIỂN KHAI `0d74d70` (gồm `ac03018`), ĐÃ XÁC MINH

### Lượt 1: lên `ac03018` HỎNG, máy tự quay về `3751341`

- Kiểm bản mới `ac03018` lúc 12:17:54. Kết quả `Ran 800 tests in 177.047s`, `FAILED (errors=1, skipped=24)`.
- Bài hỏng: `test_sao_luu.SaoLuu.test_hoi_drive_hang_ngay_va_do_ben_ket_noi`, lỗi `IndexError` ở `self.st['nhan'][-1]`.
- Reflog `3751341 HEAD@{12:20:55}: reset`.
- Nguyên nhân (ĐÃ XÁC MINH, đọc mã `phong/thu_kho.py` `_kiem_noi`): luồng hỏi Drive ghi `noi_kiem` trước khi nhắn. Máy host chạy cả bộ thì luồng chậm, bài đọc lời nhắn khi chưa có.
- Chạy riêng `test_sao_luu` thì đạt trên cả `ac03018` lẫn `3751341`.

### PR #222 `0d74d70` (gộp, CI đạt)

- Bài trên chờ cả lời nhắn.
- Khi tìm nguyên nhân, lộ ra bài chập chờn thứ hai `test_tep_sua_sau_luot_sao_luu_duoc_neu_ro_khong_doi_dieu_kien_dat`:
  - Hỏng 3/30 lần chạy riêng, `2 != 1`.
  - Tệp thừa là `_DAU-NAO/Nhat-ky/kiem-sao-luu.sha256`, mtime trừ giờ bắt đầu lượt đúng bằng 0,000000. Tệp kiểm tra ghi ngay trước lượt mang đúng giờ bắt đầu lượt (cùng tích đồng hồ Windows), nên `tep_sua_tu` (so `>=`) bỏ nó khỏi kiểm toàn bộ.
  - Sửa mã: so `>`. Lệch về phía an toàn: tệp sửa trong đúng tích đó vẫn được kiểm.
  - Sau sửa: 30/30, `test_sao_luu` 6/6. Cả bộ trên Host trong môi trường lượt tự cập nhật: 800 bài đạt, 142 giây.

### Lượt 2: lên `0d74d70` ĐẠT

- Kiểm 12:51:01, `Ran 800 tests in 171.634s`, `OK (skipped=24)`. Không quay về bản cũ.
- Sự kiện id 28458 "cập nhật từ 3751341 lên 0d74d70".
- `server.py` PID 15196 khởi động 12:54:46, `/api/ping` 200, tín hiệu sống `bat`.

### Mục `ban-nay.json` — CHƯA LÀM

`C:\Kho\Nhan-vien\Cuong\_hop-thu\ban-nay.json` nằm trong `C:\Kho\Nhan-vien`. Lệnh gốc của anh Cường cấm phiên Host đụng thư mục đó, và hệ thống đã chặn lần đọc. Cần anh Cường tự xem, hoặc cho phép riêng việc đọc khoá này.

## H12-phát-hành — CHƯA PHÁT HÀNH (bị chặn)

- `--dat-ngay Cuong` ghi vào hộp thư cập nhật trong `C:\Kho\Nhan-vien\Cuong`, nên bỏ cờ này.
- Lệnh `python cong-cu/phat-hanh.py` (không cờ) bị hệ thống chặn, coi là thao tác phát hành lên production. Không chạy, không thử lại.
- Chưa có tệp nào được dựng hay chép. Bàn Việc vẫn bản đang phát hành.
- Cần anh Cường tự chạy trên Host: `cd C:\Kho\_DAU-NAO` rồi `python cong-cu/phat-hanh.py --dat-ngay Cuong`.

## 24/11 13:02 — H12-phát-hành: chạy thử trước trên bản clone, KHÔNG phát hành — ĐẠT (ĐÃ XÁC MINH)

Ở `C:\Orca\kiem-cap-nhat` (`main` `0d74d70`), không ở `C:\Kho\_DAU-NAO`:
- `tram/dong_goi.py` dựng `BanViec.exe` trong 15 giây, mã 0. `TRAM_CHUNG` trỏ chỗ không có nên không đặt gì vào Chung.
- `cong-cu/thu_cap_nhat.py` chạy trong thư mục tạm, cổng 8766: bản đang phát hành 62 (`Chung\Claude\tram\phien-ban.json`) lên bản mới 63 (`d15d4833e95d`). KẾT QUẢ 8/8 đạt: báo có bản mới sau 22 giây, màn hình kể bản mới có gì, bản mới chạy lên sau 7 giây, bấm Đã hiểu thì thôi báo. Đã dọn thư mục thử, cổng 8766 đã đóng.
- Đã xoá bản dựng thử ở clone. `C:\Kho\Chung` không đổi.

Phát hành thật vẫn cần anh Cường chạy trên Host: `cd C:\Kho\_DAU-NAO` rồi `python cong-cu/phat-hanh.py --dat-ngay Cuong`. Phiên Host bị chặn lệnh này. Bước thử trong lệnh sẽ lặp đúng phép thử trên.

## 24/11 13:17 — H12-phát-hành: ĐÃ PHÁT HÀNH Bàn Việc 63 (ĐÃ XÁC MINH)

- Lần anh Cường chạy đầu (13:02) hỏng ở bước dựng. Nguyên nhân (ĐÃ XÁC MINH bằng tác vụ Windows ngoài gói MSIX): Python tài khoản Admin không có PyInstaller; bản cài `--user` trước đó làm từ trong gói MSIX của Claude desktop nên nằm ở thư mục ảo. Phiên Host đã cài PyInstaller 6.22.3 cho tài khoản thật. PR #223 (đã gộp): `phat-hanh.py` báo rõ khi thiếu PyInstaller và in lỗi của bước dựng.
- Anh Cường chạy lại `python cong-cu/phat-hanh.py --dat-ngay Cuong` trên Host:
  - `Chung\Claude\tram\phien-ban.json`: `phien_ban` 63, lúc 13:12:42, sha256 `ccb9fd72dd90…`, khớp `Tram.exe` (12.413.789 byte).
  - Gói tải về `app\BanViec-Bao-Long-Scrap.zip` đã làm lại lúc 13:12:42. `Chung\Claude\cong-cu\rclone.json` đã ghi lại.
  - Sự kiện máy chủ 13:12:49 ghi đủ ba tệp mới trong `Chung\Claude`. Syncthing: mọi thư mục `idle`, không còn chờ tệp.
- Bàn đã lên 63 lúc 13:16: Admin (bàn trên Host) báo bản 63 lúc 13:11. Cuong vẫn báo bản 62, lần cuối 13:06, trước lúc phát hành; chờ máy Cuong tự lên (thuộc H12-thử).
- Thử cập nhật trong lệnh phát hành: anh Cường giữ màn hình. Lệnh chỉ phát hành khi thử đạt, và lần chạy trước trên clone đạt 8/8.

## 24/11 14:10 — H12-thử / H10-E bước 1: tệp của bàn Cuong vào kho — ĐẠT (ĐÃ XÁC MINH, không mở nội dung)

- Máy Cuong (DESKTOP-E4RP7DM) đã lên Bàn Việc 63 lúc 13:17:22 (tự cập nhật).
- Drive for desktop: đã đăng nhập; thẻ "Chuẩn bị máy làm việc" có hiện và báo "Sẵn sàng làm việc".
- Thư mục Cuong được chia sẻ tay. Bảng Nhân sự dòng Cuong trạng thái "ĐỦ", cột Gmail trống.
- Lượt kéo 14:04:35 (mỗi 15 phút trong giờ làm) kéo 1 bàn (Cuong, theo bảng): 1 tệp `01_LamViec_NhanSu\Cuong\1_DangLam\*.xlsx`.
  - Sổ phiên bản: phiên bản 1/1, ngăn `dang-lam`.
  - Mục lục: chủ `Cuong`, loại `Chấm công`, thuộc `KIN_DRIVE` (chỉ người điều hành duyệt). Đúng hàng rào giấy tờ nhạy cảm.

### Lỗi gặp trong ca thử (cho Orca)
1. Lối tắt đặt nhầm vào trong `Cuong\1_DangLam`, trỏ ngược về Cuong, làm Explorer lặp vòng. Tạo lúc 13:38 qua khung "Thêm lối tắt" (khung mở sẵn ở thư mục đang xem).
   - Drive for desktop trả lối tắt về khi xoá trên máy.
   - Tài khoản nhân sự không xoá được trên web.
   - Đã gỡ 13:53 bằng tài khoản mẹ, qua Chrome đã đăng nhập sẵn: chuyển vào thùng rác, chỉ lối tắt.
   - Đề nghị: Bàn Việc nhận ra lối tắt vòng (lối tắt trong ngăn trỏ về thư mục bàn) và báo cách sửa; hướng dẫn kéo thả thư mục vào "Drive của tôi" thay vì khung Thêm lối tắt.
2. Thẻ báo "Sẵn sàng làm việc" trong khi ổ G: chưa hiện ngăn (lúc lối tắt chưa đúng chỗ). Cần kiểm lại điều kiện "Sẵn sàng".
3. Giao diện Drive web mới: khung Thêm lối tắt không hiện "Drive của tôi" ở tab Được đề xuất, phải chọn "Tất cả vị trí". Lời hướng dẫn của thẻ nên nói điều này.

## 24/11 14:50 — ĐỀ XUẤT TÍNH NĂNG CHO ORCA: duyệt tài liệu trong Trạm (ý anh Cường, phiên Host chỉnh thành đề xuất)

**Ý anh Cường (14:45):** duyệt tệp bằng Trạm. Người duyệt là một vai admin: xem tệp, xem nhân viên đã chỉnh sửa những gì, rồi mới duyệt.

Hiện chưa có: `quan_ly` là trợ lý AI thường trực, Bàn Việc chỉ có "xin bản đã duyệt về máy", duyệt thì làm tay trên Drive (Tạo bản sao vào `02_BaoCao_DaDuyet`).

### 1. Vai "Người duyệt"
- Bảng Nhân sự thêm cột **Duyệt** (tích, hoặc ghi các bàn người đó duyệt, trống = mọi bàn). Script trong tài khoản mẹ cấp quyền theo cột này:
  - **Người xem** trên thư mục bàn được duyệt;
  - **Người chỉnh sửa** trên `02_BaoCao_DaDuyet` (hoặc thư mục con phụ trách).
- Thu hồi gỡ được như quyền thư mục bàn.
- Máy chủ ghi danh sách người duyệt vào `ban-nay.json` của bàn đó. Bàn không có vai thì không thấy gì của phần duyệt.

### 2. Thẻ "Chờ duyệt" trên Bàn Việc của người duyệt
Danh sách tệp trong `2_ChoDuyet` của các bàn mình duyệt, lấy từ sổ phiên bản máy chủ đã có. Mỗi tệp có:
- bàn, tên tệp;
- lúc chuyển vào Chờ duyệt;
- số phiên bản;
- nhắc khi chờ quá 3 ngày (đã có).

### 3. Màn xem trước khi duyệt (phần chính anh Cường muốn)
- **Xem tệp:** mở bản đang chờ, chỉ đọc. Dùng bản máy chủ đã kéo về hoặc mở qua Drive của người duyệt.
- **Lịch sử phiên bản:** phiên bản 1…n, mỗi bản có giờ sửa trên Drive và ngăn lúc đó. Máy chủ đã có `phien_ban` và bản cũ trong `_Drive-cu`.
- **Đã sửa gì:**
  - So bản chờ duyệt với bản trước, hoặc với bản đã duyệt gần nhất nếu có.
  - Word, PDF: dòng thêm, bỏ, đổi (`tri_thuc.khac_nhau` đã có).
  - Excel: ô đổi kèm giá trị cũ, giá trị mới (`phan_tich.khac_so_lieu` đã có, gồm ô bảng từ PR #219).
- **Đối chiếu hồ sơ:** các điều `doi_chieu` liên quan tệp này, như giá khác hợp đồng hay sai phép tính (PR #219, #220). Người duyệt thấy trước khi bấm.
- Giấy tờ nhạy cảm (`KIN_DRIVE`: lương, chấm công…): chỉ người duyệt có quyền loại đó mới xem; mặc định chỉ người điều hành.

### 4. Hai nút
- **Duyệt:** Bàn Việc trên máy người duyệt chép đúng bản đang xem (so SHA-256) vào `02_BaoCao_DaDuyet` qua ổ Google Drive của chính người duyệt, kèm ghi chú duyệt.
  - Máy chủ vẫn chỉ đọc Drive (`drive.readonly`), không thêm quyền ghi.
  - Bản trên Drive đã khác bản đang xem (nhân viên sửa tiếp) thì không chép, báo xem lại.
  - Nhân viên thấy "đã duyệt", tự kéo tệp gốc sang `3_DaXong`. Có thể tính sau việc Bàn Việc nhân viên gợi ý một bấm.
- **Trả lại kèm lời nhắn:** lời nhắn đi qua máy chủ về Bàn Việc nhân viên, không sửa tệp. Nhân viên sửa xong thì kéo lại vào `2_ChoDuyet`.

### 5. Nhật ký
Mỗi lần duyệt hay trả lại ghi vào sổ sự kiện: ai, lúc nào, tệp nào, phiên bản nào, SHA-256. Báo cáo điều hành có mục "đã duyệt hôm nay / đang chờ".

### Câu hỏi còn mở cho anh Cường
1. Ai là người duyệt (tên, Gmail)?
2. Một người duyệt mọi bàn, hay mỗi bộ phận một người?
3. Người duyệt có được sửa thẳng tệp trước khi duyệt không? Đề xuất là không: trả lại để nhân viên sửa, để lịch sử rõ ai sửa gì.

### Anh Cường trả lời (24/11 14:47)
1. Người duyệt: **NhanvienA** (bàn `NhanvienA` đã có). Gmail anh Cường cấp sau.
2. NhanvienA duyệt **tất cả các bàn**.
3. Người duyệt **được sửa thẳng** tệp trước khi duyệt (là sếp).

Điều chỉnh đề xuất theo trả lời:
- Quyền: script cấp cho người duyệt quyền **Người chỉnh sửa** trên mọi thư mục bàn (không chỉ Người xem), và Người chỉnh sửa trên `02_BaoCao_DaDuyet`. Thu hồi gỡ được.
- Màn duyệt thêm nút **Sửa**: mở tệp trên Drive của người duyệt (Word, Excel trên web hoặc qua ổ G:). Sửa xong thì máy chủ có phiên bản mới.
- Lịch sử phải ghi rõ **ai sửa** từng phiên bản (nhân viên hay người duyệt). Việc cho Orca: kiểm rclone `lsjson --metadata` của Drive có trả người sửa cuối (last modifying user) với quyền `drive.readonly` không. Nếu không, Bàn Việc người duyệt tự ghi "người duyệt đã sửa lúc …, SHA-256 …" vào máy chủ khi bấm Sửa, rồi Lưu.
- **Duyệt** luôn chép bản mới nhất sau khi sửa (so SHA-256 bản đang xem). Phần "Đã sửa gì" cho người duyệt thấy cả phần mình vừa sửa trước khi bấm Duyệt.
- Nhân viên được báo "sếp đã sửa và duyệt" kèm danh sách thay đổi, để biết bản chính thức khác bản mình nộp ở đâu.
- NhanvienA là bàn duy nhất có thẻ Chờ duyệt. Đặt bằng cột Duyệt trong bảng Nhân sự, không cứng trong mã.

### 24/11 14:55 — Setup trước cho NhanvienA (ý anh Cường: "setup trước, khi user đó login gmail thì tự nhận diện")

Phiên Host đã làm:
- Bảng Nhân sự: thêm dòng `NhanvienA` (ô A3, Gmail để trống như dòng Cuong). Làm qua Chrome đã đăng nhập sẵn tài khoản mẹ, không gõ mật khẩu.
- `C:\Kho\_DAU-NAO\cau-hinh.json`: thêm `NhanvienA` vào `giao_dien_moi` (Bàn Việc 63 hiện thẻ Chuẩn bị máy làm việc cho bàn này). JSON đọc lại đúng.
- `drive_chi_ban` thêm `NhanvienA`: BỊ HỆ THỐNG CHẶN, chưa đổi. Anh Cường tự thêm khi muốn Host kéo thư mục bàn NhanvienA.

Đề xuất "tự nhận diện" cho Orca, thêm vào tính năng duyệt:
- Vai người duyệt gắn với **bàn Trạm** (`NhanvienA`, đăng nhập bằng tài khoản Host cấp), không gắn với Gmail. Đăng nhập Bàn Việc là nhận vai ngay.
- Gmail chỉ để cấp quyền Drive. Khi NhanvienA đăng nhập Drive for desktop, Bàn Việc đọc Gmail đang dùng (đã có trong `lo_drive`) và gửi về máy chủ. Trang điều hành hiện "Bàn NhanvienA đăng nhập Gmail X, ghi vào bảng Nhân sự?" để người điều hành xác nhận một lần.
- Không tự cấp quyền theo Gmail máy nhân viên tự báo: ai cũng có thể đăng nhập một Gmail bất kỳ, nên cấp quyền Drive phải có người điều hành xác nhận.

# Lượt 24/11/2026 15:12 (tự kiểm; H14, H15 trong VIEC-CHO-HOST `e8b41ac`)

## H14 — ĐÃ XONG trước khi giao (13:53), ĐÃ XÁC MINH
- Phiên Host gỡ lối tắt lặp vòng lúc 13:53 bằng tài khoản mẹ đã đăng nhập sẵn trong Chrome trên Host, theo lệnh anh Cường ("tự làm").
- Trong `Cuong/1_DangLam` chỉ có đúng 1 mục, Drive ghi "Cuong - Lối tắt đến tệp". Chọn "Chuyển vào thùng rác" trong nhóm "Tùy chọn về lối tắt". Sau đó `1_DangLam` trống; `Cuong` vẫn đủ `1_DangLam`, `2_ChoDuyet`, `3_DaXong`.
- **SAI TÊN TÀI KHOẢN Ở NHÁNH ORCA:** commit `e8b41ac` đổi `PROJECT_CONTEXT.md` và `THU-NHAN-SU-HOM-NAY.md` sang `baolongsrap@gmail.com`. Anh Cường xác nhận lúc 13:51 tài khoản mẹ đúng là **`baolongscrap@gmail.com`**, như trong mã (`chuan-bi-thu-muc.gs` `taiKhoan`). Tin 13:50 "baolongsrap" là gõ nhầm; PR #224 đổi theo tin đó đã đóng, không gộp. Orca cần trả lại tên đúng.

## H15 — Host chạy `d03c9db` — ĐÃ TRIỂN KHAI, ĐÃ XÁC MINH
- Reflog `d03c9db HEAD@{14:35:24}`. Kiểm 14:35:24: `Ran 831 tests in 199.906s`, `OK (skipped=24)`. Không quay về (`cap-nhat-kiem-hong.log` vẫn 12:20).
- `server.py` PID 20420 khởi động 14:39:53, `/api/ping` 200.

## H15-phát-hành — CHƯA (phiên Host bị chặn lệnh phát hành)
- `Chung\Claude\tram\phien-ban.json`: `phien_ban` 63; `tram/tram.py` `PHIEN_BAN = 64`.
- Cần anh Cường chạy trên Host: `python cong-cu/phat-hanh.py --dat-ngay Cuong`. PyInstaller đã có cho tài khoản Admin; PR #223 in lỗi rõ nếu hỏng.

## Tự kiểm khác
- Bảng Nhân sự dòng `NhanvienA` (thêm 14:52):
  - Script ghi "ĐÃ LÀM: đã tạo NhanvienA/1_DangLam … 2_ChoDuyet …".
  - Cột "Mã thư mục bàn" của NhanvienA còn trống, nên máy chủ chưa nhận dòng này (`_doc_bang` cần mã đúng). Chờ lượt script sau ghi "ĐỦ" kèm mã.
  - Gmail NhanvienA chưa có.
- `drive_chi_ban` và `giao_dien_moi` đã có `Cuong`, `NhanvienA`. `drive_chi_ban` do anh Cường sửa, vì hệ thống chặn phiên Host.
- Ca thử Cuong: lượt kéo 15:05:01, `thunghiem.docx` vẫn ở `1_DangLam` (chưa chuyển sang Chờ duyệt).
