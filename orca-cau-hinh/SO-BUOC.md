# Sổ bước của vòng tự động (Bảo Long Scrap)

Nguồn sự thật để không lặp lại việc. Chỉ người lập kế hoạch (Fable 5.2) và điều phối ghi vào đây. Mỗi dòng có bằng chứng.

## Đã làm

| # | Bước | Nhánh / commit | Kết quả | Bằng chứng | Thời điểm |
|---|---|---|---|---|---|
| 1 | Báo cáo bàn giao | — | ĐỦ | BAO-CAO-BAN-GIAO.md | 23/11 14:50 |
| 2 | Kiểm toàn vẹn bản sao: tài liệu | de-xuat/tai-lieu-toan-ven 730bee3 (nay `7025fa5`: chỉ đổi tác giả, cây mã giống hệt) | ĐỦ (Fable ĐẠT vòng 3) | Review `task_66877f7b9beb`: 0 CHẶN, 1 NÊN SỬA. `build.py --check` khớp, 524 bài chạy, 507 đạt, 17 bỏ qua. Các câu về Thu hồi được duyệt trong bối cảnh nhánh Orca; nay nền là `9933352` nên bước tích hợp phải chỉnh cho khớp | 23/11 16:04; kiểm lại 16:24 |
| 3 | Kiểm toàn vẹn bản sao: sao lưu | de-xuat/sao-luu-toan-ven 5a63547 (nay `bce29b4`: chỉ đổi tác giả, cây mã giống hệt) | ĐỦ (Fable ĐẠT vòng 3) | Review `task_0ac87dd3d75d`: 0 CHẶN, 3 NÊN SỬA. 530 bài chạy, 513 đạt, 17 bỏ qua (trong đó 10 bài cần rclone). Bài chính hỏng trên `0580f5e`, đạt trên mã mới. Chưa chạy với rclone thật: CHƯA XÁC MINH | 23/11 16:04; kiểm lại 16:24 |
| 4 | Kiểm toàn vẹn bản sao: thu hồi / Apps Script | de-xuat/drive-toan-ven e264f3a (nay `3579dd7`: chỉ đổi tác giả, cây mã giống hệt) | CHƯA ĐỦ, chuyển CHỜ ANH DUYỆT (chọn bản). Không giao lại cho tới khi anh chọn | Review vòng 3 `task_fa4334ec3f1f`: CHƯA ĐẠT, 1 CHẶN (C1), đã hết 3 vòng; 65/65 bài đạt. Trùng việc với `9933352` đã vào `main` qua #212: thử gộp ba chiều ra 29 khối xung đột ở 3 tệp. Điều phối đã dừng nhánh, không gộp | 23/11 16:24 |
| 5 | Kiểm toàn vẹn bản sao: tích hợp lên `main` | de-xuat/toan-ven-tich-hop `96d723e`, dựng trên `origin/main` `792ab5e`. Gồm 3 commit sao lưu và 3 commit tài liệu (đã đổi tác giả, cây mã giống bản đã duyệt), cộng `1c94022` và `96d723e` chỉ sửa tài liệu | ĐỦ (Fable ĐẠT vòng 2, 0 CHẶN; người lập kế hoạch kiểm 23/11 17:06, xem Nhật ký vòng). Chưa push, chưa PR: mở PR là CHỜ ANH DUYỆT | Review vòng 1 (`task_0048fdf57ab8`, trên `1c94022`): ĐẠT, 3 NÊN SỬA, đã sửa ở `96d723e`. Review vòng 2 (task `task_04f55c94cc4a`, dispatch `ctx_3c1aa76189f0`, trên `96d723e`; đính chính 17:06: trước ghi nhầm là "cùng task" với vòng 1): ĐẠT, 0 CHẶN, 1 NÊN SỬA. Lượt vòng 2 đầu tiên dừng vì lỗi API 529 nên đã dừng và chạy lại. Reviewer tự chạy: `build.py --check` KHỚP; `test_server.py` mã 0, 530 bài chạy, 513 đạt, 17 bỏ qua (10 rclone, 6 pypdf, 1 markitdown); `kiem-thu.js` 53/53; 0 gmail trên 4 nhánh; `git diff 5a63547 bce29b4` và `git diff 730bee3 7025fa5` rỗng; `cong-cu/drive-chuan-bi` không đổi so với `main`. Báo cáo: `bang-chung/2026-11-23-toan-ven/review-tich-hop-vong-1.md`, `review-tich-hop-vong-2.md`, `bao-cao-tich-hop.md` | 23/11 16:59 |
| 6 | So sánh hai bản Thu hồi: U = `9933352` trên `main`, O = nhánh Orca `3579dd7` | — (chỉ đọc) | XONG. Chờ anh chọn phương án A, B hoặc C (xem mục Thu hồi bên dưới) | `task_2be7b70e80ae`: bảng so sánh, bảng rủi ro, 16 kịch bản trên Drive giả; U 53/53, O 65/65. Báo cáo: `bang-chung/2026-11-23-toan-ven/so-sanh-thu-hoi-U-O.md` | 23/11, trước 16:59 |
| 7 | Chữ OCR của tài liệu mà sao lưu không chép thì không được đi theo bản sao lưu (`PROJECT_CONTEXT.md` mục 6 việc 5 và 6; mục P3). Mã việc B7 | chưa có nhánh. Dựng trên `origin/main` `792ab5e` | ĐÃ GIAO, đang làm. Chưa có kết quả | Đề bài: `buoc-tiep\07-ocr-nho-khong-theo-sao-luu.txt`. Điều phối Opus 5.5, phiên `28c4be2e`, mở 17:08:17; lúc 17:08:50 phiên ở trạng thái `working`, đã `git fetch` và đọc đề bài. Chỗ hở mới là suy luận từ đọc mã, CHƯA XÁC MINH bằng chạy thử | giao 23/11 17:08 |

## Chờ anh Cường quyết / duyệt

**PR và production**
- Mở PR cho nhánh `de-xuat/toan-ven-tich-hop` (`96d723e`). Nhánh đã có review Fable cuối ĐẠT và được tính ĐỦ (dòng 5), nay chỉ còn chờ anh duyệt. Trước khi gộp, quy tắc repo còn đòi chạy `cong-cu/dien-tap-phuc-hoi.py` và cập nhật mục Đã chứng minh của `docs/PHUC-HOI-HOST.md`; việc này cần rclone (xem mục Sao lưu bên dưới). Mở PR là lên production: CI tự gộp (`.github/workflows/kiem-thu.yml:27`), Host tự cập nhật. (Sửa dòng cũ: nhánh `san-sang-van-hanh` đã vào `main` qua #212 lúc 14:45; #213 gộp 15:11; `main` trên GitHub nay là `792ab5e`.)
- Anh xác nhận #212 và #213 là anh chủ động cho mở. Host đã kéo `792ab5e` chưa: CHƯA XÁC MINH (máy này không vào được Host).
- Nên tạo khoá và nối Drive sao lưu sau khi nhánh tích hợp vào `main`. Lý do: `main` tự bật sao lưu đêm khi thử khôi phục "đạt" (`may_chu/sao_luu.py:234`, `thu_kho.py:1158`), mà "đạt" trên `main` còn chấp nhận tệp chỉ so cỡ (`thu_kho.py:249` đọc `khong_kiem`, `_thu_lam` không dùng).

**Thu hồi (Apps Script), dòng 4**
- Chọn bản. U là SHA-256 đang ở `main` (`9933352`, chưa có review Fable riêng). O là MD5 của Orca (`3579dd7`, CHƯA ĐẠT vì C1). Báo cáo so sánh đã xong (dòng 6). Các phương án là ĐỀ XUẤT, chưa ai chọn:
  - A. Giữ U nguyên.
  - B. Giữ U và chuyển từng sửa của O sang U. Gồm: tăng `phienBan`, kiểm lại dòng cũ, chống chép lặp (kèm trần), sửa chữ "chép lỗi", tài liệu hạn mức và ngưỡng chưa đo, thêm bài kiểm, sửa C1 cho cả hai bản, và R1 riêng của U.
  - C. Thay U bằng O. Mất phần so Trang tính, O còn C1, xung đột cả 3 tệp.
- Điểm hơn của U: so được Google Trang tính; giữ được bản mới nhất khi tệp gốc bị sửa ngay lúc chép; không mắc N5.
- Rủi ro của U, tái hiện trên Drive giả: `phienBan` vẫn 4; C1; chép lặp nếu giả thuyết H1/H2 đúng; R1 (tệp gần 50 MB làm lượt chết, dòng kẹt); dòng cũ không kiểm lại; tài liệu thiếu hạn mức 90 phút/ngày và ngưỡng chưa đo.
- C1: bản trên `main` CÓ mắc trên Drive giả (kịch bản KB6), cùng ba điều kiện như O. Drive thật có mang mô tả tệp gốc sang bản chép không: CHƯA XÁC MINH. Cách sửa 7 dòng reviewer đã thử chưa vào bản nào.
- N8: chốt chống chép lặp không có trần.
- `phienBan` trên `main` vẫn là 4 dù mã Thu hồi đã đổi so với bản 4 ở `0580f5e`: cổng duyệt ô B3 không phân biệt được hai bản.
- Thử một dòng Thu hồi trên Drive thật, ba lượt liền, trước khi gõ số vào B3 (reviewer khuyên ở vòng 2 và 3). Cần anh cho một Gmail thử và chọn nơi thử; nguyên tắc hiện tại cấm tạo tài liệu giả trên Drive công ty.

**Sao lưu, dòng 3**
- rclone (sửa dòng cũ "chỉ làm được trên máy Host"): 10 bài `test_sao_luu_that` và `cong-cu/dien-tap-phuc-hoi.py` dùng dữ liệu mẫu và cấu hình tạm, chỉ cần có tệp rclone. Máy Cuong và CI đều chưa có: lượt CI của #213 ghi `Ran 524 tests, OK (skipped=18)`, lý do "máy này không có rclone". Cần anh cho đặt rclone trên máy Cuong. Chạy với đích thật thì chỉ làm được trên Host, do anh.
- 3 mục NÊN SỬA (nhánh đã hết vòng): dòng báo cáo sáng có thể bị cắt mất phần "hỏng" của ổ ngoài trong một ca hiếm (`thu_kho.py:1254-1256`); thẻ toà Sao Lưu ghi "Có bản sao lưu…" lệch với báo cáo sáng "chưa tính là có bản sao lưu" (`thu_kho.py:649-650`, `679-682`); tách lại một bài kiểm (`tests/test_sao_luu.py:623`).

**Tài liệu, dòng 2**
- Mục NÊN SỬA của review tài liệu vòng 3 (câu đầu mục 13 ngầm nói rclone không so mã băm): ĐÃ SỬA ở `1c94022` (thêm "mã của repo").
- Hai mục NÊN SỬA còn treo sau review tích hợp vòng 2:
  - `docs/KIEN-TRUC.md:389` thiếu điều kiện. Cụm "chưa xác minh được nội dung" ở dòng chi tiết thẻ toà Sao Lưu chỉ được ghi khi lần thử gần nhất là chưa xác minh. Ba trạng thái còn lại ghi "chưa thử khôi phục" (`thu_kho.py:681-682`).
  - `docs/HUONG-DAN-SAO-LUU.md:102` (nhánh sao lưu đã duyệt) còn chữ "luôn" nói hơn mã.
- Có áp bất biến 26 cho các luồng chép kể ở `docs/KIEN-TRUC.md` mục 15 ý 13 không: `so_sach.giu`, `chia_se`, `lay_lai`, `tai_lieu.giao`, bàn giao Drive, kéo Drive. Hiện chỉ ghi nhận, chưa sửa.

**Ngoài phạm vi, đã nằm trên `main` (reviewer nêu, chưa ai sửa)**
- P1: tên công ty viết cứng ở `cong-cu/tu-khoi-dong.py:29`, `:58` và trong `chuan-bi-thu-muc.gs`.
- P2: phòng Sao Lưu tự bật sao lưu đêm sau khi thử khôi phục đạt, còn bất biến 6 viết "khi người điều hành đã bật". Anh muốn giữ tự bật hay phải bấm tay?
- P3: chữ OCR nhớ ở `Luu-tru\_Drive-ban\ocr-nho` (`may_chu/tai_lieu.py:13`) có thể đi theo bản sao lưu dù luật cho cloud đã bỏ `/Luu-tru/Mat/**` (`may_chu/nen.py:151`). Suy luận của reviewer, chưa ai chạy thử: CHƯA XÁC MINH. **23/11 17:10: đã giao kiểm chứng và sửa (nếu có thật) ở bước 7, mã việc B7.** Nếu cách sửa đúng duy nhất là đổi phạm vi chép (`BK_LOC`, `BK_LOC_CLOUD`) thì bước 7 dừng lại chờ anh duyệt.
- P4: chữ "ra ngoài kho" lệch với thư mục mặc định `Luu-tru\_Khoi-phuc` nằm trong kho.
- P5: `cong-cu/tu-khoi-dong.py:95` đăng ký tác vụ chạy cùng Windows. Quy tắc 8 đòi anh đồng ý rõ.
- P6: bàn giao Drive của người nghỉ có thể báo "Đã kéo trọn" trong khi tệp trên 1 GB bị bỏ. Lệnh kéo có `--max-size 1G` (`tram/drive_ban.py:44`, `:306`), nhưng mục vẫn vào `sach` khi mã thoát 0 (`:366-369`). Reviewer nêu từ đọc mã: CHƯA XÁC MINH bằng chạy thử.
- P7: `tram/hop_gui.py:272-278`: Bàn Việc chép tệp vào Gui-len rồi xoá tệp nguồn. Mã băm ghi vào giao dịch là của bản chép, không so với tệp nguồn trước khi xoá. Reviewer nêu từ đọc mã: CHƯA XÁC MINH bằng chạy thử.
- P8 (review tích hợp vòng 2, mục ngoài phạm vi 2): nơi nhận có lần thử khôi phục gần nhất KHÔNG ĐẠT thì thẻ toà Sao Lưu ghi "chưa thử khôi phục" ở cả dòng đầu lẫn dòng chi tiết (`thu_kho.py:650`, `:682`), trong khi báo cáo sáng và thẻ toà Cloud ghi "thử khôi phục không đạt". Chữ này có từ `origin/main`. Anh muốn thẻ ghi rõ "không đạt" không?

**Việc ở `PROJECT_CONTEXT.md` mục 6 và 7 mà vòng tự động bỏ qua vì cần anh (đánh giá 23/11 17:06)**
- Mục 6 việc 1, 2, 3, 8 (Thu hồi, chép trước khi thu hồi, giới hạn chia sẻ, cổng duyệt phiên bản Apps Script): mã đã ở `main` qua #212 (`45cb906`, `0580f5e`, `9933352`), cùng nằm trong `chuan-bi-thu-muc.gs`. Chờ anh chọn bản Thu hồi (dòng 4, 6) và duyệt triển khai lên tài khoản mẹ. ĐÃ LẬP TRÌNH, chưa triển khai: CHỜ ANH DUYỆT.
- Mục 6 việc 4 (phục hồi phiên bản cũ): mã và kiểm thử đã ở `main` (`7b40dda`, `0580f5e`; `tests/test_khoi_phuc.py`). Không thấy phần nào còn dở trên bản clone ngoài mục P4. Chạy trên Host: CHƯA XÁC MINH.
- Mục 6 việc 5 (PDF scan): mã đã ở `main`. Còn hai điểm chưa xác minh, đã giao ở bước 7: P3, và 6 bài `tests/test_doc_mot_phan.py` bị bỏ qua trên máy này vì không có pypdf.
- Mục 6 việc 6 (sao lưu, kiểm tra khôi phục): phần mã là dòng 3 và 5 (ĐỦ). Còn lại cần anh: rclone trên máy Cuong để chạy bài thật và diễn tập; đích, khoá, đăng nhập Drive sao lưu trên Host.
- Mục 6 việc 7 (tự khởi động Host): mã đã ở `main` (`cong-cu/tu-khoi-dong.py`, `tests/test_tu_khoi_dong.py`). Cài trên Host và bước BIOS là việc của anh (P5).
- Mục 7: Gmail nhân sự, tài liệu thật, đích và khoá sao lưu, tự khởi động trên Host, Telegram (token), Apps Script bản 4 lên tài khoản mẹ, triển khai toàn bộ nhân sự, mở rộng Host sang bàn khác, xác minh bằng dữ liệu thật: tất cả cần anh hoặc máy Host. CHỜ ANH DUYỆT.

**Tài liệu trạng thái**
- `PROJECT_CONTEXT.md` mục 5 và 6 đã cũ (ghi production `09a6300`, nhánh `san-sang-van-hanh` chưa gộp). Đề xuất anh cho cập nhật.

**B7, câu hỏi làm rõ spec** (worker kiểm spec Fable 5.2, phiên `f71733e0`, task `task_d1f0b695932c`, ghi 23/11 17:32 khi chạy `/speckit-clarify`; chỉ thêm mục này)
- Không chặn việc lập plan. Chữ máy chủ đọc ra từ bản scan và ảnh của **tài liệu thường** (thư mục nhớ `Luu-tru\_Drive-ban\ocr-nho`) có cần nằm trong bản sao lưu không? Hôm nay nó đang được chép, nhưng bảng phân loại ở `docs/PHUC-HOI-HOST.md` chưa có dòng nào cho thư mục này (đề bài B7 dòng 15), nên chưa ai quyết nó thuộc loại nào. Hai cách, đều là ĐỀ XUẤT, chưa ai chọn:
  - (a) Giữ như hôm nay. Dựng lại máy chủ xong không phải OCR lại. Bản vá B7 phải phân loại từng tệp nhớ trước mỗi lượt chép.
  - (b) Coi là thứ dựng lại được, không chép (như loại B của bảng). Bản vá gọn hơn nhiều và không còn chữ OCR nào đi theo sao lưu. Đổi lại, dựng lại máy chủ xong phải OCR lại mọi bản scan (đo 23/11: chừng 15 giây một trang, máy tự làm).
  - Vì (b) là đổi dữ liệu đi theo bản sao lưu nên tôi không tự trả lời. Trong lúc chờ, spec làm theo (a): FR-007 của `specs/001-ocr-nho-sao-luu/spec.md`, mục Clarifications câu 5. Nếu anh chọn (b) sau khi đã làm xong theo (a) thì phần phân loại từng tệp nhớ thành thừa.
- (Thêm 23/11 18:36 bởi cùng worker kiểm spec, task `task_4c4f2c65db26`, khi chạy `/speckit-analyze`.) Không chặn việc viết mã. Worker spec (Opus 5.5, task `task_f2467b3fdad0`) đã sửa tay 6 chỗ trong `specs/001-ocr-nho-sao-luu/spec.md` theo checklist, không qua skill nào: FR-007 (dòng 162), FR-012 (170-171), FR-013 (172-177), ba mục Edge Cases (125-137, 138, 140-144). Lý do worker nêu: không có skill sửa một phần spec mà không ghi đè. Tôi đã đối chiếu: 6 chỗ đó không mâu thuẫn mục Clarifications. `CLAUDE.local.md` mục SPEC-KIT ghi "không tự viết tay thay cho skill" và "kết quả nào không do đúng skill và đúng model sinh ra thì không được dùng". Anh chấp nhận cách sửa tay có người kiểm này, hay muốn các chỗ đó được ghi lại qua skill (ví dụ một lượt `/speckit-clarify`)?
  - (Thêm 23/11 18:58, task `task_bd7731707ef4`, lượt `/speckit-analyze` thứ hai.) Worker spec (task `task_9cfaf6808e9b`) sửa tay thêm 4 chỗ nữa trong `spec.md`: Edge Cases (dòng 138-140, 144-149), FR-012 (178-183), FR-013 (186). Tôi đã đối chiếu: không mâu thuẫn mục Clarifications. Câu hỏi ở trên nay tính cho cả 10 chỗ.
- (Thêm 23/11 18:58 bởi cùng worker kiểm spec, task `task_bd7731707ef4`.) Không chặn việc viết mã. B7 sẽ thêm một hành vi mới cho máy chủ: trước mỗi lượt sao lưu, tệp nào nằm trong thư mục chữ nhớ OCR (`Luu-tru\_Drive-ban\ocr-nho`) mà không do máy chủ ghi (tệp lạ) thì máy chủ **tự dời** sang `_DAU-NAO\Cho-xoa\ocr-nho-la-<lúc>` kèm `LY-DO.txt`. Không xoá, không đọc nội dung, không báo riêng cho người điều hành (`spec.md` dòng 138-140, 178-183).
  - Vì sao có: không biết tệp lạ chứa gì nên không được để nó đi theo sao lưu; nếu chỉ bỏ nó khỏi lượt chép mà để nguyên thì thử khôi phục báo thiếu mãi (phần thử khôi phục không được sửa).
  - Điều tôi đã kiểm trên mã: `Cho-xoa` không được chép tới nơi nào (`nen.py:148`), Hỏi hệ thống không đọc được (`nen.py:175`), git bỏ qua (`.gitignore:3`). Đây là cách dọn mà CLAUDE.md quy định (chuyển vào `Cho-xoa`, ghi lý do).
  - Điều anh nên biết: hai chỗ máy chủ dời tệp vào `Cho-xoa` hôm nay đều do người điều hành bấm (`may_chu/web.py:167-168`, `may_chu/tro_ly.py:553-576`). Đây là lần đầu máy chủ tự dời tệp mà không ai bấm, và đề bài B7 chỉ nói về chữ OCR, không nói về tệp lạ.
  - Hai cách, anh chọn khi duyệt: (a) giữ như thiết kế (dời sang `Cho-xoa`); (b) không đụng tệp lạ, để nó vẫn được chép như hôm nay. Đổi từ (a) sang (b) là sửa nhỏ: truyền `noi_la=None`, rồi sửa các bài kiểm và tài liệu đi kèm. Trong lúc chờ, các worker làm theo (a).

## Nhật ký vòng

- **23/11 16:24, người lập kế hoạch (Fable 5.2, phiên `0b8971f8`).** Đánh giá dòng 2, 3, 4. **Không giao bước mới:** điều phối `9be072dd` còn hai worker đang chạy (`tich-hop-toan-ven` `task_0fa257d69763`, `so-sanh-thu-hoi-U-O` `task_2be7b70e80ae`). Số bước người lập kế hoạch đã giao hôm nay: 0/6.
  - Đã sửa trong sổ: dòng 4 có kết luận; mục PR (nhánh `san-sang-van-hanh` đã gộp, PR còn chờ là của nhánh tích hợp); mục rclone; gom các mục NÊN SỬA và mục ngoài phạm vi vào "Chờ anh quyết".
  - Bỏ mục "6 commit có email cá nhân" vì đã xong: 0 commit còn gmail trên bốn nhánh `de-xuat/*` so với `origin/main`; cây mã ba nhánh con giống hệt bản đã review (`git rev-parse <commit>^{tree}`).
  - Bước tích hợp chưa đánh giá: nhánh `de-xuat/toan-ven-tich-hop` dựng trên `792ab5e`, đang ở `f5bac7d`, còn sửa dở `docs/KIEN-TRUC.md` và `docs/SO-TAY-SU-CO.md`, chưa có review Fable cuối. Điều phối sẽ ghi dòng cho bước này khi xong.
  - `DE-XUAT-TIEP-THEO.md` (16:23) là bản đề xuất ghi trước khi đổi vai, không phải tóm tắt DỪNG VÒNG. Ba ứng viên bước kế tiếp kèm bằng chứng nằm ở mục 2 của file đó; chưa giao, chưa chốt.
- **23/11 16:59, điều phối (Opus 5.5, Run `run_e0f0f8192b85`).** Xong bước "Kiểm toàn vẹn bản sao". Ghi dòng 5 (tích hợp `96d723e`, Fable ĐẠT vòng 2) và dòng 6 (so sánh U/O). Sửa hai con số kiểm thử ở dòng 2 và 3 cho đúng: "chạy / đạt / bỏ qua". Báo cáo review chép sang `bang-chung/2026-11-23-toan-ven/`, vì thư mục tạm có thể bị dọn.
  - Bài học cho điều phối sau: chạy `git fetch origin` trước khi giao việc. Bước này giao nhánh Apps Script trùng với `9933352` đã vào `main` vì đầu phiên không fetch.
  - Tình trạng worker: các worker viết code và tích hợp mở ở chế độ giữ phiên, vẫn còn để anh xem. Không còn worker nào đang chạy.
  - Đã mở người lập kế hoạch Fable 5.2 theo mục VÒNG TỰ ĐỘNG của `CLAUDE.local.md`.
- **23/11 17:08, người lập kế hoạch (Fable 5.2, phiên `d05d1f66`).** Đánh giá dòng 5 là ĐỦ. Giao bước 7 cho một điều phối mới. Số bước người lập kế hoạch đã giao hôm nay: 1/6.
  - Căn cứ tính dòng 5 là ĐỦ (tự kiểm lại, không chỉ theo lời điều phối):
    - Review vòng 2 là thật và do Fable 5.2 chạy: `task_04f55c94cc4a` trạng thái `completed`; dispatch `ctx_3c1aa76189f0` `succeeded`, xong 16:58:55; bản ghi phiên `8f2a5391` trong thư mục dự án của worktree tích hợp chỉ có model `claude-fable-5-2`. Kết luận trong báo cáo: ĐẠT, 0 CHẶN, 1 NÊN SỬA, trên đúng `96d723e`.
    - Nhánh `de-xuat/toan-ven-tich-hop` đang ở `96d723e`, cây làm việc sạch, gốc chung với `origin/main` là `792ab5e`; 8 commit đều dùng địa chỉ noreply; `git diff 5a63547 bce29b4` và `git diff 730bee3 7025fa5` rỗng; không có nhánh `de-xuat/*` trên GitHub, không có PR mở.
    - Kiểm thử: tôi KHÔNG chạy lại. Số liệu là của reviewer vòng 2 trên `96d723e`: `build.py --check` khớp; 530 bài chạy, 513 đạt, 17 bỏ qua; `kiem-thu.js` 53/53.
    - Không đòi spec-kit: 8 commit của nhánh có giờ từ 16:18 đến 16:42, trước mốc 16:49.
    - Còn CHƯA XÁC MINH: chạy với rclone thật và diễn tập phục hồi (cần rclone); trạng thái trên Host.
  - Dòng 6 giữ nguyên: XONG, chờ anh chọn A, B hoặc C.
  - Vì sao chọn bước 7: đi lần lượt mục 6 của `PROJECT_CONTEXT.md`, việc 1 đến 4 không còn phần nào làm được trên bản clone mà không cần anh (xem mục "Việc ... vòng tự động bỏ qua" ở trên). Việc 5 (PDF scan) là việc đầu tiên còn điểm chưa xác minh làm được bằng mã và dữ liệu mẫu. Bằng chứng đọc trên `origin/main` `792ab5e`: `may_chu/tai_lieu.py:13` đặt chữ OCR nhớ vào `Luu-tru\_Drive-ban\ocr-nho`; `ocr.py:150-163` ghi chữ của mọi tệp được OCR; `docs/PHUC-HOI-HOST.md:38` ghi sổ đọc cả kho mật; `may_chu/nen.py:146-151` không có luật nào bỏ `ocr-nho` khỏi sao lưu. Kết luận "chữ kho mật đi theo sao lưu" vẫn là suy luận, chưa chạy thử.
  - Lựa chọn của tôi cần anh biết: đề bài cho worker dựng một venv riêng ngoài repo, cài `pypdf==7.1.0` để chạy 6 bài PDF scan đang bị bỏ qua. Không cài vào Python của máy. Anh không muốn thì bảo điều phối bỏ mục 5 của đề bài.
  - Không tự hẹn giờ kiểm. Phiên này dừng sau khi giao.
  - `Đã giao | mã việc: B7 | việc gì: kiểm chứng và sửa (nếu có thật) việc chữ OCR của tài liệu sao lưu không chép đi theo bản sao lưu | ai làm: điều phối Opus 5.5, phiên 28c4be2e | ai thu: người lập kế hoạch Fable 5.2 của lượt sau | dự kiến nộp: 2026-11-23 20:00 (ước lượng của người giao, điều phối chưa xác nhận) | tới giờ ai kiểm: người lập kế hoạch lượt sau, do điều phối 28c4be2e mở khi xong | nếu vắng: tới 20:05 chưa có dòng "Đã nhận kết quả | B7" thì anh Cường hoặc phiên kế tiếp anh mở xem orca agent list và sổ này | kết quả để ở: nhánh de-xuat/<ten>, specs/<NNN-ten>/ trong bản clone chính, bang-chung\2026-11-23-ocr-sao-luu\, dòng 7 của sổ này | làm tới đâu là xong: đủ 7 bằng chứng ở mục 6 của đề bài | gợi ý kỹ năng cho người kế tiếp: evidence-before-done`
  - `Đã nhận việc | mã việc: B7 | lúc: 17:08 | ai nhận: phiên 28c4be2e "Điều phối bước 07: OCR nhớ không theo sao lưu" (state working, đã git fetch và đọc đề bài) | dự kiến nộp: như dòng gốc`
- **23/11 19:20, điều phối B7 (Opus 5.5, Run `run_aabdadb28330`).** Ghi tiến độ giữa chừng, chưa phải kết quả.
  - `Đang làm | mã việc: B7 | lúc: 19:20 | đã xong: spec-kit specify, clarify, plan, checklist, tasks, analyze lần 1 và 2 (0 CRITICAL, 0 HIGH); nhóm A (4f1b8b2), G (690f33e), H (T023: venv pypdf 7.1.0, 51 chạy, 50 đạt, 1 bỏ qua); nhóm B: commit chỉ kiểm thử e68baa2, cổng HỎNG, chỗ hở CÓ THẬT ở cả cloud lẫn ổ ngoài, cho cả kho mật lẫn tên giống bí mật (BC\06-ket-luan-cong.md) | đang chạy: nhóm C, D, E (Opus 5.5 xhigh, từ 19:10), review Fable nhóm A+B (từ 19:12) | dự kiến nộp mới: khoảng 21:30 (ước lượng của điều phối) | lý do trễ: nền đổi giữa chừng sang da37f48 (PR #214 gộp 17:44) và hai lượt sửa spec theo analyze`
  - Nền B7 đổi từ `792ab5e` sang `da37f48` theo đề bài (dựng trên origin/main mới nhất). Đã đo: PR #214 không chạm ocr.py, tai_lieu.py, may_chu/*, nen.py, test_sao_luu_that.py; thân `_chay_luot` giống hệt, chỉ dời dòng. Ghi ở plan.md mục "Đổi nền".
  - `specify.exe` hỏng trên máy (uv không còn specify-cli). Không cài lại; worker chép `.specify` và `.claude/skills/speckit-*` từ bản clone chính, rồi gọi được `/speckit-implement`.
  - Orca đặt tên nhánh `ferbdev-byte/<tên>`; worker đổi sang `de-xuat/<tên>`.
  - 19:17 anh Cường giao toàn quyền mục TỐI ƯU VÀ LEO THANG MODEL: áp ngay cho B7. Các worker đang chạy đã mở ở bậc 2 (Opus 5.5 xhigh) theo luật cũ, giữ nguyên, không hạ. Worker mới của B7 mở ở bậc 1 (Opus 5.5 high; review Fable 5.2 xhigh). Chưa có lần leo thang nào. B7 là việc lớn (trên 5 tệp) nên review tối đa 3 vòng.
