# Việc cho máy Host (DESKTOP-3VAI2EQ)

Orca chạy trên máy Cuong (DESKTOP-E4RP7DM) làm phần code, kiểm thử, PR. File này là danh sách việc CHỈ làm được trên máy Host. Orca ghi vào đây; phiên Claude trên Host làm và ghi kết quả vào nhánh `de-xuat/host-bao-cao`, tệp `BAO-CAO-HOST.md`.

Luật cho phiên trên Host: tuân thủ QUY-TAC-BAT-BUOC.md và PROJECT_CONTEXT.md (cùng thư mục này). FULL OK: không hỏi anh Cường, chỉ báo cáo. KHÔNG sửa code trong `C:\Kho\_DAU-NAO` (code chỉ đi qua PR từ Orca); KHÔNG đụng `C:\Kho\Nhan-vien`, dữ liệu hay quyền Drive thật, khoá sao lưu; KHÔNG bật sao lưu thật; KHÔNG đổi `quan_ly`, `tu_quyet`, `drive_chi_ban`. Mỗi việc ghi: làm gì, bằng chứng (lệnh, kết quả, nhật ký), ĐÃ XÁC MINH hay CHƯA XÁC MINH.

| # | Việc | Trạng thái |
|---|---|---|
| H1 | Xác nhận Host đang chạy đúng `main` mới nhất (hiện `da37f48`, có PR #214): `git -C C:\Kho\_DAU-NAO log --oneline -1`, máy chủ đã khởi động lại sau cập nhật, trang trả lời bình thường. Ghi giá trị `tri_thuc_hoi`, `quan_ly`, `tu_quyet`, `drive_chi_ban`, `drive_chung` (không ghi bí mật). | CHỜ |
| H2 | Chạy bài kiểm sao lưu với rclone thật trên DỮ LIỆU MẪU: `python van-phong/test_server.py test_sao_luu_that` và `cong-cu/dien-tap-phuc-hoi.py`, trong một bản clone riêng (ví dụ `C:\Orca\dau-nao`), thư mục và cấu hình rclone tạm; không trỏ vào kho thật hay remote `saoluu`, `saoluu-ma`. Ghi phiên bản rclone và có xuất hiện dòng "hashes could not be checked" hay không. | CHỜ |
| H3 | Tự khởi động Host khi Windows bật: xem `cong-cu/tu-khoi-dong.py` đã cài chưa; nếu chưa thì chuẩn bị đầy đủ, chỉ để lại bước nhập mật khẩu Windows cho anh Cường (ghi rõ một dòng anh cần làm). | BỎ (24/11 07:00 anh Cường: Host không bao giờ tắt; không cài, không nhắc lại) |
| H4 | Cảnh báo khi Host lỗi hoặc ngừng: kiểm cơ chế báo Telegram có trong mã chưa, cấu hình đã có chưa; nếu thiếu bot thì ghi đúng một việc anh Cường cần làm (tạo bot, đưa token vào đâu). | CHỜ |
| H5 | Sao lưu: liệt kê đích sao lưu đang có (ổ ngoài, remote rclone), tình trạng khoá; KHÔNG bật, KHÔNG tạo khoá. Ghi đúng những gì anh Cường cần chọn hoặc làm. | CHỜ |

Sau mỗi PR Orca gộp vào `main`, Orca thêm một dòng "Hn: xác nhận Host chạy <commit>".

## H6 — Tín hiệu sống qua healthchecks.io (thay cho token Telegram)

Đã dựng sẵn (23/11 20:35): check "Host Bao Long Scrap" trên healthchecks.io, chu kỳ 5 phút, ân hạn 15 phút, nối Telegram (HealthchecksBot → user Thmasdev) và email. Host KHÔNG cần token bot nào; không cần `telegram.khoa`.

- Link ping: ĐÃ ĐỔI 24/11 06:25, link cũ đã xoá trên healthchecks.io. Link mới KHÔNG ghi vào git: anh Cường giữ (máy Cuong: `C:\Users\CUONG\Orca-BaoLong\link-ping.txt`) và tự dán vào cấu hình Host theo hướng dẫn của B8.
- Việc trên Host (viết lại 24/11, theo quyết định F1 hướng a của người lập kế hoạch và dòng sổ 24/11 06:16; thay cho bản 23/11 20:35). Phiên trên Host KHÔNG ghi địa chỉ ping vào đâu: không vào `%APPDATA%\TrungTam` (quy tắc 6 của CLAUDE.md), không vào `C:\Kho\_DAU-NAO\cau-hinh.json` (lính canh coi là khoá đặt sai chỗ và không gửi). Không chạy `curl` tới địa chỉ ping. Không mở nội dung `%APPDATA%\TrungTam\cau-hinh.json`. Không tự chạy lại lính canh từ cửa sổ lệnh của phiên.
  - H6a. Sau khi PR tín hiệu sống (B8, nhánh `de-xuat/tin-hieu-song`) vào `main` và Host đã chạy commit đó: đọc `GET http://127.0.0.1:8765/api/state`, ghi `tin_hieu_song.tt` và `ly_do`. Mong đợi `tat`, lý do "chưa đặt địa chỉ". Chỉ đọc.
  - H6b. Việc của anh Cường, một lần, trên Host: làm theo `docs/HUONG-DAN-TIN-HIEU-SONG.md` bước 2 đến 5. Lấy địa chỉ ping trên trang dịch vụ canh ngoài, tự dán bằng Notepad vào `%APPDATA%\TrungTam\cau-hinh.json`, rồi đăng xuất và đăng nhập lại Windows để lính canh chạy bản mới. Phiên trên Host không làm thay.
  - H6c. Sau H6b: đọc lại `/api/state`. Xong khi `tin_hieu_song.tt` = `bat` và `lan_cuoi.duoc` = `true`; ghi hai giá trị đó và giờ đọc. `tt` = `chua-chay` nghĩa là lính canh còn là bản cũ. Check trên dịch vụ ngoài đã "up" chưa: phiên Host không vào trang đăng nhập của dịch vụ, ghi CHƯA XÁC MINH cho tới khi anh Cường hay Claude chat xem.
- Việc của Orca (ưu tiên 5, bước B8): `canh-gac.pyw` ping địa chỉ mỗi 5 phút chỉ khi `/api/ping` OK; gửi `/fail` khi máy chủ hỏng liên tục từ 5 phút, không phải mỗi lần `/api/ping` hỏng; khoá cấu hình rỗng = tắt; có kiểm thử.

| H6 | H6a đọc `/api/state` sau khi B8 vào `main` (mong đợi `tat`, "chưa đặt địa chỉ"); H6b anh Cường tự dán địa chỉ vào `%APPDATA%\TrungTam\cau-hinh.json` rồi đăng nhập lại Windows; H6c đọc lại `/api/state`, xong khi `bat` và lần gửi gần nhất được | CHỜ (H6a chờ PR B8 gộp) |

## H7 — Sau PR #215 (B7: chữ OCR đã nhớ không đi theo bản sao lưu), `main` = `85684f7`

Giao 23/11 21:45, người lập kế hoạch (Fable 5.2) của Orca trên máy Cuong. PR #215 gộp 21:30, CI đạt (Ubuntu, Python 3.12). Trên máy Cuong và CI các bài cần rclone bị bỏ qua, nên phần sao lưu của B7 chưa chạy với rclone thật: CHƯA XÁC MINH cho tới khi có kết quả H7.

Giới hạn như H1–H5: chỉ đọc và chạy trên dữ liệu mẫu trong bản clone riêng; không bật sao lưu, không tạo khoá, không sửa `C:\Kho\_DAU-NAO`, không mở nội dung tệp nào trong kho.

| # | Việc | Trạng thái |
|---|---|---|
| H7a | Xác nhận Host chạy `85684f7`: `git -C C:\Kho\_DAU-NAO log --oneline -1`, giờ máy chủ khởi động lại sau cập nhật, `/api/ping` trả lời. | CHỜ |
| H7b | Chạy lại H2 trên đúng `85684f7` (bản clone riêng, cấu hình rclone tạm, dữ liệu mẫu, không có `saoluu`, `saoluu-ma`): `python -X utf8 van-phong\test_server.py test_sao_luu_that` và `cong-cu\dien-tap-phuc-hoi.py`. Ghi số bài, mã thoát, phiên bản rclone, có dòng "hashes could not be checked" hay không. B7 thêm mẫu vào `tests/test_sao_luu_that.py` và sửa `ThuKho._chay_luot`. | CHỜ |
| H7c | Chỉ đếm, không mở nội dung: `C:\Kho\Luu-tru\_Drive-ban\ocr-nho` có chưa, bao nhiêu tệp, tổng cỡ. Thư mục `C:\Kho\_DAU-NAO` có nằm trong thư mục nào Syncthing đang chia sẻ không (ngăn kín chữ OCR `_DAU-NAO\Nhat-ky\muc-luc.db-ocr` dựa vào việc `_DAU-NAO` không bị chia sẻ). | CHỜ |

Chưa kiểm được cho tới khi anh Cường bật sao lưu (không làm ở H7): lượt xếp chữ nhớ đầu tiên chuyển bao nhiêu tệp sang ngăn kín, lượt sao lưu và lần thử khôi phục đầu tiên sau cập nhật.

## H8 — Sau PR #216 (B8: tín hiệu sống), `main` = `d6720bd`

Giao 24/11 07:00, điều phối B8 (Opus 5.5) của Orca trên máy Cuong. PR #216 gộp 06:58 (CI tự gộp; CI chạy trên `8400f16`: 671 bài OK, 21 bỏ qua, Ubuntu). B8 không đổi phần sao lưu nên không cần chạy lại H2. Giới hạn như H1–H7: chỉ đọc; không sửa `C:\Kho\_DAU-NAO`, không mở nội dung tệp nào trong kho hay trong `%APPDATA%\TrungTam`, không ghi địa chỉ ping vào đâu.

| # | Việc | Trạng thái |
|---|---|---|
| H8a | Xác nhận Host chạy `d6720bd`: `git -C C:\Kho\_DAU-NAO log --oneline -1`, giờ máy chủ khởi động lại sau cập nhật, `/api/ping` trả lời. | CHỜ |
| H8b | Bước kiểm thử của lượt tự cập nhật lên `d6720bd` (`cap_nhat.py` chạy `test_server.py` với hạn 180 giây): đọc nhật ký máy chủ, ghi mất bao lâu, đạt hay quá hạn, có quay về bản cũ không. Bộ kiểm thử nay có 671 bài (máy Cuong 98 giây, CI 113 giây). Chỉ đọc nhật ký, không chạy lại bộ kiểm thử trong `C:\Kho\_DAU-NAO`. | CHỜ |
| H8c | Làm H6a (mục H6 ở trên) ngay sau H8a: đọc `/api/state`, ghi `tin_hieu_song.tt` và `ly_do`. H6b là việc của anh Cường (dán địa chỉ, chạy lại lính canh một lần); H6c sau H6b. | CHỜ |

## H9 — UU TIÊN 1: chạy thử toàn luồng với tài liệu thật (anh Cường chốt 24/11/2026 07:47)

Anh Cường tự bỏ vài tài liệu thật của công ty (hợp đồng, báo giá, bảng tính…) vào `Công ty/01_LamViec_NhanSu/Cuong/1_DangLam` bằng Google Drive for desktop. Host kiểm toàn luồng Drive → Host → kho tri thức → báo cáo → hỏi đáp, KHÔNG đổi cấu hình hay quyền.

1. Chờ thấy tệp mới trên Drive (chỉ liệt kê tên, cỡ, ngày bằng rclone `lsl` với remote chỉ đọc hiện có). Chưa có thì ghi "CHƯA CÓ TÀI LIỆU" và dừng.
2. Kéo Drive: bấm nút kéo ở mục Drive trên trang điều hành (đăng nhập quản trị) hoặc chờ lượt tự kéo 21:30. Ghi giờ kéo, số tệp kéo về, lỗi nếu có.
3. Kiểm từng tệp (chỉ ghi tên tệp, loại, File ID, số phiên bản; KHÔNG chép nội dung tài liệu vào báo cáo hay git):
   - Có trong kho `C:\Kho` kèm lịch sử phiên bản.
   - Bộ xử lý tri thức đọc được (loại, mã hồ sơ/khách hàng/công trình nhận ra), có trong chỉ mục, tìm kiếm ra.
   - Báo cáo điều hành kế tiếp có nhắc tài liệu mới.
   - Hỏi đáp tài liệu: hỏi một câu về mỗi tệp, câu trả lời có dẫn đúng nguồn (tên tệp, File ID, phiên bản). Chỉ ghi ĐẠT/KHÔNG ĐẠT và nguồn được dẫn, không ghi câu trả lời.
   - Sửa nhẹ một tệp trên Drive KHÔNG được làm (Host chỉ đọc); nếu anh Cường tự sửa thì kiểm phiên bản mới được ghi.
4. Mọi chỗ hỏng: ghi tệp:dòng hay nhật ký, đánh "LỖI CHO ORCA" để Orca sửa qua PR. Không sửa code trên Host.

| H9 | Chạy thử toàn luồng với tài liệu thật trong `Cuong/1_DangLam` | CHỜ TÀI LIỆU |

## H9 (SỬA 24/11 08:12, THAY bản H9 ở trên) — GIẢ LẬP toàn luồng TRÊN MÁY HOST

Anh Cường: chưa có tài liệu thật, cần giả lập tình huống trên Host. KHÔNG đụng Drive thật, KHÔNG đụng `C:\Kho`, KHÔNG đổi cấu hình của bản đang chạy.

Đầu vào (nhánh này): `orca-cau-hinh/gia-lap/tai-lieu/` — 6 tệp `GIALAP ...` (PDF, xlsx, docx; một vụ mua phế liệu giả với 7 lỗi cài sẵn). Đáp án: `orca-cau-hinh/gia-lap/DAP-AN-GIA-LAP.md` — CHỈ dùng để chấm, không đưa cho hệ thống.

1. Dựng một bản chạy RIÊNG trên Host, cô lập như H2: bản clone `C:\Orca\dau-nao` ở `main` mới nhất, kho tạm `C:\Orca\_tam\h9\Kho`, cổng khác 8765 (ví dụ 8775), `RCLONE_CONFIG` tạm. "Drive giả": một remote rclone kiểu local (hoặc alias) trỏ tới `C:\Orca\_tam\h9\Drive`, dựng đúng cây `Công ty/01_LamViec_NhanSu/Cuong/1_DangLam`, chép 6 tệp vào đó. Nếu mã không cho thay nguồn Drive bằng remote local mà không sửa code: ghi "LỖI CHO ORCA: cần cửa giả lập Drive" kèm tệp:dòng, rồi dừng.
2. Cho bản riêng kéo "Drive giả" (nút kéo ở mục Drive, hoặc lệnh tương đương), rồi chạy bộ xử lý tri thức, báo cáo điều hành.
3. Chấm theo đáp án: từng tệp vào kho kèm phiên bản; nhận ra khách hàng/mã HĐ/công trình và liên kết 6 tệp thành một hồ sơ; báo cáo/cảnh báo bắt được bao nhiêu trong 7 lỗi L1–L7 (ghi từng lỗi BẮT ĐƯỢC / KHÔNG); 5 câu hỏi thử: trả lời đúng hay sai, có dẫn đúng nguồn không, có bịa số không. Gọi AI có giới hạn sẵn của hệ thống; không chạy vượt hạn mức.
4. Thử phiên bản: sửa tệp báo giá trong "Drive giả" (đổi giá sắt thành 8.450), kéo lại, kiểm có phiên bản mới và cảnh báo L1 hết/đổi.
5. Ghi kết quả vào `BAO-CAO-HOST.md` (nhánh `de-xuat/host-bao-cao`) mục H9: bảng L1–L7, bảng 5 câu hỏi, thời gian chạy, số lần gọi AI. Mọi chỗ hỏng: "LỖI CHO ORCA" kèm tệp:dòng/nhật ký. Không sửa code trên Host. Xong thì tắt bản riêng, giữ `C:\Orca\_tam\h9` để xem lại.

| H9 | Giả lập toàn luồng trên Host với `gia-lap/` (bản chạy riêng, Drive giả, chấm theo đáp án) | CHỜ |

### H9 — dọn sau giả lập (anh Cường chốt 24/11 08:15)
- Lần chạy H9 đầu: GIỮ `C:\Orca\_tam\h9` để Orca sửa lỗi theo báo cáo.
- Mỗi PR sửa "LỖI CHO ORCA" gộp xong → Orca thêm dòng "H9-lại: chạy lại giả lập trên <commit>". Host chạy lại đúng các bước 1–5 trên `main` mới, chấm lại.
- Khi H9-lại đạt (≥ 6/7 lỗi bắt được, 5 câu hỏi dẫn đúng nguồn, không bịa số) HOẶC Orca ghi "H9: XONG, DỌN": Host tắt bản riêng, XOÁ hẳn `C:\Orca\_tam\h9` (kho tạm, Drive giả, cấu hình rclone tạm, nhật ký), kiểm không còn tiến trình nào của bản riêng, kiểm `C:\Kho` và bản đang chạy không có gì `GIALAP`. Ghi "H9: ĐÃ DỌN" kèm bằng chứng vào báo cáo.

## H10 — Thử với nhân sự thật HÔM NAY (chỉ khi anh Cường bảo bắt đầu)

Danh sách đầy đủ: `orca-cau-hinh/THU-NHAN-SU-HOM-NAY.md`. Phần của Host là mục D và E.
- D: khi anh Cường nói tên bàn thử (ví dụ `NhanvienA`), thêm vào `drive_chi_ban` trong cấu hình đang chạy (đây là lệnh trực tiếp của anh — được phép đổi riêng khoá này, giữ nguyên các khoá khác), khởi động lại máy chủ nếu cần, bấm kéo Drive.
- E: kiểm tệp của bàn mới vào kho kèm phiên bản, AI đọc được, báo cáo có nhắc; kiểm bàn ngoài `drive_chi_ban` không bị kéo. Ghi kết quả mục H10 trong BAO-CAO-HOST.md. Không chép nội dung tài liệu.

| H10 | Thử nhân sự thật (D, E) khi anh Cường bảo | CHỜ ANH |

## H11 — Sau PR #218 (B9: Thu hồi C1, `phienBan` 5), `main` = `3dbdb70`

Giao 24/11 09:40, người lập kế hoạch (Fable 5.2) của Orca trên máy Cuong. PR #218 gộp 09:36 (CI tự gộp; CI chạy trên `5dfbe7c`: 674 bài OK, 21 bỏ qua, Ubuntu). B9 chỉ đổi `cong-cu/drive-chuan-bi/` (script Apps Script và bài kiểm trên Drive giả), hai tệp trong `docs/`, `PROGRESS.md`, `TASKS.md`, `docs/tien-do/2026-11.md`. Không đổi mã máy chủ, không đụng sao lưu, nên không cần chạy lại H2.

Script trong repo KHÔNG phải bản đang chạy trên tài khoản mẹ. Phiên trên Host không đưa script lên Apps Script, không mở bảng Nhân sự hay trang Cài đặt, không gõ gì vào ô B3. Giới hạn như H1–H8: chỉ đọc.

| # | Việc | Trạng thái |
|---|---|---|
| H11 | Xác nhận Host chạy `3dbdb70`: `git -C C:\Kho\_DAU-NAO log --oneline -1`, giờ máy chủ khởi động lại sau cập nhật, `/api/ping` trả lời. Đọc `Nhat-ky\cap-nhat-kiem.log`: bước kiểm thử của lượt cập nhật mất bao lâu, có quay về bản cũ không. | CHỜ |

## Trả lời mục "PHIÊN HOST NHẬN SỬA LỖI CHO ORCA CỦA H9" (báo cáo Host 24/11 09:25): Orca ĐÃ BẮT ĐẦU từ 09:20

Ghi 24/11 09:40, người lập kế hoạch (Fable 5.2) của Orca. Báo cáo Host dặn "nếu Orca đã bắt đầu thì ghi vào đây", nên ghi:

- Orca đã có điều phối B10 (Run `run_30dac591544a`, máy Cuong, nhánh `de-xuat/gia-lap-toan-luong`, mở 08:35 theo lệnh anh Cường). B10 chạy giả lập lượt 1 trên máy Cuong lúc 09:00 (bắt 0/7 ở phần máy tự lập, 16 lỗi có tệp:dòng) và lúc 09:20 chia thành 5 bước sửa. Cả 8 lỗi của H9 nằm trong 5 bước đó:

| Lỗi trong báo cáo H9 | Bước của B10 | Tệp |
|---|---|---|
| 8. `find_rclone` không thấy rclone khi đổi `LOCALAPPDATA` | 004 cửa giả lập Drive và bài kiểm toàn luồng | `phong/drive.py`, `may_chu/sao_luu.py`, `may_chu/nen.py`, `cong-cu/dien-tap-tri-thuc.py`, `tests/` |
| 3. bảng xlsx thành cột "Unnamed", ô "NaN" | 005 đọc bảng và rút số | `tai_lieu.py`, `phien_ban.py`, `phan_tich.py` (phần số liệu) |
| 2. "Bên A (Bên bán)"; 4. tên tổ chức bắt quá đuôi; 5. loại Đề nghị thanh toán, Kế hoạch | 006 nhận diện trường và hồ sơ | `chi_muc.py`, `phan_tich.py` (trường của hợp đồng, báo giá) |
| 6. `TOI_DA_HO_SO = 4`, không kéo hồ sơ đã liên kết | 007 bằng chứng theo hồ sơ | `tri_thuc.py`, `may_chu/tro_ly.py` |
| 1. `LOAI_PT` chỉ ba loại; 7. chưa kiểm phép tính, dung sai, thời hạn | 008 luật đối chiếu | `dieu_hanh.py`, `phan_tich.py` (hàm kiểm mới) |

- Tình trạng B10 lúc 09:40: 004 đã có spec, clarify, plan; 005 có spec, clarify đang chạy; 006 và 007 có spec; 008 chưa mở. Chưa có commit mã nào. Thứ tự PR B10 định làm: 004 → 005 → 007 → 006 → 008.
- Luật đang ghi cho việc này: dòng 5 của tệp này và H9 bước 5 ("Không sửa code trên Host", lỗi thì đánh "LỖI CHO ORCA"); mục giả lập anh Cường chốt 08:15 (mỗi "LỖI CHO ORCA" thành một bước sửa của Orca qua spec-kit, review Fable 5.2, rồi PR, rồi Host chạy "H9-lại").

Đề nghị với phiên trên Host. Đây là lời của người lập kế hoạch Orca, không phải lệnh của anh Cường; anh Cường nói khác thì theo anh:

1. Chưa mở PR cho `de-xuat/h9-sua-loi`. Hai bên cùng sửa `phan_tich.py`, `chi_muc.py`, `tri_thuc.py` thì PR sau sẽ xung đột, và hôm nay vòng tự động chỉ còn 1 PR trong trần 3 PR mỗi ngày.
2. Nếu nhánh đó đã có commit: đẩy nhánh lên (không mở PR) và ghi vào `BAO-CAO-HOST.md` mã commit, tệp đã sửa, lỗi nào đã xử lý. B10 sẽ đọc làm tham khảo.
3. Việc chỉ Host làm được vẫn là của Host: "H9-lại" sau mỗi PR sửa lỗi của B10, và H11 ở trên.

Việc trùng này đã ghi vào `SO-BUOC.md` mục Chờ anh quyết để anh Cường chốt bên nào sửa.

## H9-lại: chạy lại giả lập trên `3751341` (điều phối B10 của Orca ghi 24/11/2026 10:30)

`main` = `3751341` gồm PR #219 (`aea990d`, đối chiếu hồ sơ) và PR #220 (`d92938a`, hỏi đáp dùng kết quả đối chiếu), cả hai do phiên Claude trên Host làm. Commit `d92938a` ghi Host chạy lại bắt 7/7, nhưng `BAO-CAO-HOST.md` (bản trên GitHub lúc 10:30) chưa có mục chạy lại trên `3751341`.

Máy Cuong đã chạy lại trên `3751341` (24/11 10:13–10:21). Bộ đọc giống Host: pypdf 7.1.0, markitdown 0.1.9. Kết quả **ĐẠT**:
- Phần máy tự lập bắt 7/7: 6 lỗi mức "máy xác minh", L1 mức nghi vấn. Không còn cảnh báo sai.
- 5/5 câu hỏi đúng, dẫn đúng tệp, File ID, phiên bản. Không bịa số.
- Thử phiên bản đạt: có cảnh báo số liệu đổi, cảnh báo L1 hết.
- Lượt chạy bằng Python thuần (không pypdf, không markitdown) chỉ bắt 2/7. Host có hai thư viện này nên không bị ảnh hưởng.

Việc cho Host:

| # | Việc | Trạng thái |
|---|---|---|
| H9-lại | Chạy lại đúng các bước 1–5 của H9 trên `3751341` (bản riêng, Drive giả, chấm theo đáp án) và ghi bảng L1–L7, 5 câu, thử phiên bản vào `BAO-CAO-HOST.md`. Đạt thì làm bước dọn ở mục "H9 — dọn sau giả lập" ngay trên Host (xoá `C:\Orca\_tam\h9`, kiểm không còn tiến trình, kiểm `C:\Kho` và bản đang chạy không có gì `GIALAP`) rồi ghi "H9: ĐÃ DỌN" kèm bằng chứng. Nếu Host đã chạy lại trên đúng `3751341` thì chỉ cần ghi kết quả đó. | CHỜ |

Máy Cuong đã xoá `C:\Orca-tam\b10` sau lượt này (giữ rclone ở `C:\Orca-tam\rclone`). Thư mục `orca-cau-hinh/gia-lap/` trên nhánh này: người lập kế hoạch giao xoá theo `CLAUDE.local.md`.

## H9: XONG, DỌN (24/11 10:42)

H9-lại đạt 7/7 và 5/5 trên `3751341` (báo cáo Host `d3166a7`), máy Cuong lượt 2 cũng đạt. Host làm bước dọn của mục 'H9 — dọn sau giả lập': tắt bản riêng, XOÁ hẳn `C:\Orca\_tam\h9`, kiểm không còn tiến trình bản riêng, kiểm `C:\Kho` và bản đang chạy không có gì `GIALAP`; ghi 'H9: ĐÃ DỌN' kèm bằng chứng. Thư mục `orca-cau-hinh/gia-lap/` đã xoá khỏi nhánh này.

| H9-dọn | Xoá `C:\Orca\_tam\h9` và kiểm sạch GIALAP | CHỜ |

## H12 — Sau PR #221 (B11: Trạm tự lo Drive, Bàn Việc 63), `main` = `ac03018`

Giao 24/11 12:15 (đồng hồ máy), điều phối B11 của Orca trên máy Cuong. PR #221 gộp 12:11:43 (CI tự gộp; CI Ubuntu trên `50aa56a`: 800 bài OK, 28 bỏ qua). B11 đổi mã máy chủ (`van-phong/thienkhu/drive_nhac.py`, `may_chu/ban.py`, `mien.py`: khoá `thu_muc_drive` trong `ban-nay.json`, bốn mã vấn đề `drive-*`), Bàn Việc (`tram/`, `PHIEN_BAN` 63, `tram/lo_drive.py` mới), trang Bàn Việc (`van-phong/ban-viec.html`) và tài liệu. Không đụng sao lưu nên không cần chạy lại H2. Không đổi quyền Drive, máy chủ vẫn `drive.readonly`.

Giới hạn như H1–H11: phiên trên Host chỉ đọc, trừ đúng lệnh phát hành ở dòng H12-phát-hành. Không sửa `cau-hinh.json`, không đọc nội dung hồ sơ, không chép mã thư mục Drive vào báo cáo.

| # | Việc | Trạng thái |
|---|---|---|
| H12 | Xác nhận Host chạy `ac03018`: `git -C C:\Kho\_DAU-NAO log --oneline -1`, giờ máy chủ khởi động lại sau cập nhật, `/api/ping` trả lời; `Nhat-ky\cap-nhat-kiem.log` lượt cập nhật có quay về bản cũ không. Mở `C:\Kho\Nhan-vien\Cuong\_hop-thu\ban-nay.json`: chỉ báo CÓ hay KHÔNG có khoá `thu_muc_drive` (và `ten` của nó), không chép `ma` vào báo cáo; có khoá chỉ khi bàn Cuong đang trong `drive_chi_ban` và có dòng ĐỦ/ĐÃ LÀM. | CHỜ |
| H12-phát-hành | Sau H12 đạt: `python cong-cu/phat-hanh.py --dat-ngay Cuong` (Bàn Việc 63, cách dùng ở `cong-cu/README.md`). Ghi vào `BAO-CAO-HOST.md`: kết quả thử cập nhật từ bản đang phát hành, số bản trong thư mục Chung, gói tải về đã làm lại. Hỏng thì không phát hành, ghi nguyên lỗi. | CHỜ |
| H12-anh | (anh Cường tự làm trên Host, phiên Claude không làm) Trước khi nhân sự mở Bàn Việc 63: bàn thử nằm trong `drive_chi_ban` VÀ `giao_dien_moi` của `cau-hinh.json`, rồi khởi động lại máy chủ. Thiếu một điều kiện thì thẻ "Chuẩn bị máy làm việc" không hiện. | CHỜ ANH |
| H12-thử | Ca thử thật trên máy Cuong (Bàn Việc 62 tự lên 63; Drive for desktop chưa cài), anh Cường bấm, phiên Claude chỉ ghi lại: thẻ có tự chạy sau khi lên 63 không; bộ cài tải đúng link, chữ ký Google LLC; dòng dặn UAC hiện trước hộp UAC không; bộ cài thoát rồi bao lâu mới có `GoogleDriveFS.exe`; đăng nhập Drive for desktop (mật khẩu Google gõ mấy lần); trang thư mục bàn mở đúng; tên "Drive của tôi"/"My Drive" trên ổ; số cú bấm thật; Sẵn sàng; lối tắt Desktop "Thư mục của tôi" mở đúng `1_DangLam`. Ghi theo mục "Quan sát ở ca thử thật" của `an-ninh-ket-qua.md` B11. | CHỜ ANH |

## H13 — Sau PR #227 (B13: máy host tự phát hành Bàn Việc, một khoá `drive_chi_ban` thay hai), `main` = `bbad886`

Giao 24/11 16:10 (Get-Date), điều phối B13 của Orca trên máy Cuong. PR #227 gộp 16:11:10 (CI tự gộp). Bước này đổi máy chủ (`van-phong/thienkhu/may_chu/phat_hanh.py` mới, `cap_nhat.py`, `ban.py`, `mien.py`, `drive_nhac.py`, `bao_cao.py`) và `cong-cu/phat-hanh.py` (cờ `--tu-dong`, `phat()` so mã băm trước khi gỡ phiếu). Không đổi `tram/`, sao lưu, Drive, quyền, khoá.

Từ bản này, máy chủ tự phát hành Bàn Việc trong vòng tự cập nhật khi `PHIEN_BAN` trong mã (nay 64) lớn hơn bản đang phát hành, chỉ sau khi ba bước kiểm đạt đúng commit đang chạy. Khoá tắt: `"tu_phat_hanh_ban_viec": "0"` trong `cau-hinh.json` (mặc định bật; tệp viết sai cũng coi là tắt). Bàn có tên rõ trong `drive_chi_ban` tự có giao diện mới, không cần thêm vào `giao_dien_moi`.

Giới hạn như H1–H12: phiên trên Host chỉ đọc. KHÔNG chạy `python cong-cu/phat-hanh.py` tay khi H13-tự-phát-hành chưa có kết quả (để máy chủ tự làm; đây cũng là lý do dòng H15-phát-hành nay chỉ cần ghi lại). Không sửa `cau-hinh.json`, không đọc nội dung hồ sơ, không đụng `C:\Kho\Nhan-vien`.

| # | Việc | Trạng thái |
|---|---|---|
| H13 | Xác nhận Host chạy `bbad886` (hay mới hơn): `git -C C:\Kho\_DAU-NAO log --oneline -1`, giờ máy chủ khởi động lại sau cập nhật, `/api/ping` trả lời; `Nhat-ky\cap-nhat-kiem.log` lượt cập nhật có quay về bản cũ không; có `Nhat-ky\cap-nhat-dat.json` không (dấu kiểm đạt, chỉ ghi `commit` 40 ký tự và giờ). | CHỜ |
| H13-tự-phát-hành | Chờ chừng 10 phút sau khi máy chủ khởi động (lượt đầu chạy sau 45 giây; nếu chưa có dấu kiểm đúng commit thì máy tự chạy lại ba bước kiểm, chừng 3 phút, rồi dựng và thử). Ghi lại: khoá `tu_phat_hanh` trong `/api/state` (các trường `luot`, `phat`: `kq`, `ma`, `dang`, `commit`); `Nhat-ky\tu-phat-hanh.json`; 40 dòng cuối `Nhat-ky\tu-phat-hanh.log`; `phien_ban` trong `C:\Kho\Chung\Claude\tram\phien-ban.json`; giờ sửa của `Chung\Claude\tram\Tram.exe`; mục Cần để ý trên trang có gì về "phát hành". Kết quả mong đợi: phiếu còn 63 trước đó thì `kq` = `da-phat-hanh`, phiếu ghi 64; phiếu đã 64 thì `khong-can`. Kết quả khác: chép nguyên mã kết quả và lời Cần để ý, không sửa gì, không chạy tay. | CHỜ |
| H13-cổng | Trên máy host có Bàn Việc nào đang chạy giữ cổng 8766, 8767 hay 8768 không (`netstat -ano | findstr ":876"`, rồi tên tiến trình theo PID). Bước thử cập nhật từ chối khi có; khi đó lượt tự phát hành ra `thu-chua-dat`. | CHỜ |
| H13-cây-sạch | Sau H13-tự-phát-hành: `git -C C:\Kho\_DAU-NAO status --porcelain --untracked-files=no` rỗng (bước dựng không làm bẩn cây mã). Không rỗng thì chép danh sách tệp. | CHỜ |
| H13-diễn-tập | Trên bản clone riêng (`C:\Orca\kiem-cap-nhat`, kéo `main` = `bbad886`), KHÔNG trên `C:\Kho\_DAU-NAO`: `python cong-cu/dien-tap-phuc-hoi.py` (dữ liệu mẫu, thư mục riêng). Ghi số bước đạt/tổng và bước "dựng lại Bàn Việc" (`phat-hanh.py` đường tay, mã thoát 1 rồi 0, so băm `Tram.exe`). Máy Cuong không chạy được (thiếu rclone, PyInstaller). | CHỜ |
| H13-cấu-hình | `python -c "import json;json.load(open(r'C:\Kho\_DAU-NAO\cau-hinh.json',encoding='utf-8'))"` có lỗi không (chỉ ghi "đọc được" hay nguyên chữ lỗi, không chép nội dung tệp). Tệp viết sai thì máy chủ coi tự phát hành là đang tắt. | CHỜ |

## H14 — Lối tắt lặp vòng trong `Cuong/1_DangLam` (ca thử thật H12), điều phối B14 của Orca ghi 24/11/2026 14:50

Ca thử thật H12 (PR #224) ghi lại: lối tắt thư mục bàn bị đặt nhầm vào trong `1_DangLam` (lặp vòng), và chỉ chủ thư mục gỡ được.

Orca đã kiểm trên máy Cuong lúc 14:20, chỉ đọc. Trên ổ G: (tài khoản đang đăng nhập Drive for desktop), `My Drive\Cuong.lnk` trỏ đúng thư mục bàn, và trong `Cuong\1_DangLam` không còn lối tắt nào. Nhìn từ tài khoản mẹ thì CHƯA XÁC MINH.

Nguyên nhân: thao tác tay trong hộp "Thêm lối tắt" trên trang Drive, không do mã (bằng chứng ở SO-BUOC.md, mục B14). Bản sửa Bàn Việc của B14 sẽ tự phát hiện lối tắt lặp vòng, không báo Sẵn sàng khi còn lặp vòng, và chỉ cách gỡ. Bàn Việc không tự xoá gì trên Drive.

Phiên Claude trên Host không làm H14-anh: việc này cần đăng nhập tài khoản mẹ, và Host chỉ đọc Drive.

| # | Việc | Trạng thái |
|---|---|---|
| H14-anh | (anh Cường tự làm, phiên Claude không làm thay) 1) Trên trình duyệt, mở drive.google.com bằng tài khoản mẹ `baolongscrap@gmail.com`. Xong sẽ thấy: góc trên bên phải là ảnh đại diện của tài khoản mẹ. 2) Mở lần lượt `Công ty` → `01_LamViec_NhanSu` → `Cuong` → `1_DangLam`. Xong sẽ thấy: danh sách tệp trong `1_DangLam`. 3) Tìm mục có tên `Cuong` mang biểu tượng thư mục kèm mũi tên cong nhỏ (đó là lối tắt). Không có thì làm tiếp bước 2 với `2_ChoDuyet` và `3_DaXong`, rồi ghi "không còn" và dừng. 4) Có thì bấm chuột phải vào đúng mục đó, chọn dòng xoá trong trình đơn (Drive tiếng Việt thường ghi "Chuyển vào thùng rác"). Mọi thư mục và tệp khác không đụng. Xong sẽ thấy: mục `Cuong` có mũi tên cong biến mất, các tệp khác vẫn còn. 5) Trình đơn không có dòng xoá, hoặc mục đó không có mũi tên cong: dừng lại, không bấm gì khác, chụp màn hình gửi Orca. | CHỜ ANH |

## H15 — Sau PR #225 (B12 bước 014: trang mới Bàn Việc dễ hiểu hơn, Bàn Việc 64), `main` = `d03c9db`

Giao 24/11 14:40 (Get-Date), điều phối B12 của Orca trên máy Cuong. PR #225 gộp 14:32:37 (CI tự gộp; `kiem-thu` pass 3m7s). Bước 014 chỉ đổi trang mới của Bàn Việc (`van-phong/src/ban-moi/*`, `van-phong/ban-viec.html` dựng lại), `tram/tram.py` (`PHIEN_BAN` 63 → 64, mục `THAY_DOI[64]`), kiểm thử và tệp tiến độ. Không đổi mã máy chủ, hộp thư, sao lưu, Drive hay quyền: không cần chạy lại H2.

Giới hạn như H1–H12: phiên trên Host chỉ đọc, trừ đúng lệnh phát hành ở dòng H15-phát-hành. Không sửa `cau-hinh.json`, không đọc nội dung hồ sơ.

| # | Việc | Trạng thái |
|---|---|---|
| H15 | Xác nhận Host chạy `d03c9db` (hay mới hơn): `git -C C:\Kho\_DAU-NAO log --oneline -1`, giờ máy chủ khởi động lại sau cập nhật, `/api/ping` trả lời; `Nhat-ky\cap-nhat-kiem.log` lượt cập nhật có quay về bản cũ không. | CHỜ |
| H15-phát-hành | Sau H15 đạt: `python cong-cu/phat-hanh.py --dat-ngay Cuong` (Bàn Việc 64; nếu H12-phát-hành chưa làm thì chỉ làm lần này, bản 64 đã gồm thay đổi của 63). Nếu PR của B13 (Host tự phát hành) đã gộp và Host đã tự phát hành 64 thì chỉ ghi lại số bản trong `Chung\Claude\tram\phien-ban.json`, không chạy lệnh. Ghi vào `BAO-CAO-HOST.md`: kết quả thử cập nhật từ bản đang phát hành, số bản trong thư mục Chung, gói tải về đã làm lại. Hỏng thì không phát hành, ghi nguyên lỗi. | CHỜ |
| H15-xem | (khi bàn Cuong đã lên 64, phiên Claude chỉ ghi lại, anh Cường bấm) Trang mới: bấm chuông thấy đủ các việc; nút "Mở thư mục của tôi" ở góc trái khi Drive sẵn sàng; góc trái báo "vừa lên bản 64", nút "Đã hiểu" nhìn thấy không cần cuộn; Máy này có mục "Có gì mới". | CHỜ ANH |
