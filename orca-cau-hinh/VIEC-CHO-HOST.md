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
