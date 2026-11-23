# Implementation Plan: Chữ OCR đã nhớ không đi theo bản sao lưu khi tài liệu gốc không được chép

**Branch**: thư mục spec `001-ocr-nho-sao-luu`. Nhánh mã dự kiến `de-xuat/ocr-nho-sao-luu`, dựng trên `origin/main` = `792ab5e`, chưa tạo.

**Date**: 2026-11-23

**Spec**: [spec.md](./spec.md)

**Input**: `specs/001-ocr-nho-sao-luu/spec.md`, đã có Clarifications Session 2026-11-23 (5 câu). Báo cáo clarify: `C:\Users\CUONG\Orca-BaoLong\bang-chung\2026-11-23-ocr-sao-luu\02-clarify-fable.md`. Mã việc B7.

Người lập: worker "spec" (Claude Opus 5.5), gọi skill `/speckit-plan`. Phần nghiên cứu nằm ở [research.md](./research.md); thiết kế ở [data-model.md](./data-model.md) và [contracts/](./contracts/); cách kiểm ở [quickstart.md](./quickstart.md).

## Đổi nền 23/11/2026: `792ab5e` sang `da37f48`

`origin/main` đã sang **`da37f48`** (gộp PR #214, nhánh tích hợp toàn vẹn `de-xuat/toan-ven-tich-hop`). Đề bài mục 3 đòi dựng trên `origin/main` mới nhất, nên **nền của B7 đổi sang `da37f48`**.

**Quy tắc đọc**:
- Mọi chỗ trong spec, plan, research, contracts, quickstart, tasks ghi `792ab5e` với nghĩa **nền** đều hiểu là `da37f48`. Gồm: nhánh dựng từ đâu, "bản gốc", cổng "HỎNG trên", `git diff 792ab5e`, "đặt trên `792ab5e`", "nhập được trên `792ab5e`", "chỉ dùng những gì đã có ở `792ab5e`".
- Các căn cứ tệp:dòng đã đọc trên `792ab5e` vẫn đúng với các tệp PR #214 không chạm.
- Với `thu_kho.py`, tra theo **tên hàm**, có bảng đối chiếu dưới đây.
- **Mốc cấm trong `thu_kho.py` tính theo tên hàm**: chỉ được sửa `ThuKho._chay_luot`; không sửa `thu_khoi_phuc` và mọi hàm sau nó.

**PR #214 không chạm** (đo bằng `git diff --stat 792ab5e da37f48`): `ocr.py`, `tai_lieu.py`, `may_chu/*`, `nen.py`, `tests/test_sao_luu_that.py`, `tests/test_tai_lieu.py`, `docs/PHUC-HOI-HOST.md`.

**PR #214 có chạm**: `thu_kho.py`, `tests/test_sao_luu.py` (+199 dòng), `docs/KIEN-TRUC.md`, `PROGRESS.md` (nay 58 dòng), `TASKS.md`, `docs/HUONG-DAN-SAO-LUU.md`, `docs/SO-TAY-SU-CO.md`, `docs/tien-do/2026-11.md`, `van-phong/index.html`, `van-phong/src/js/truc-tiep.js`.

**`van-phong/thienkhu/phong/thu_kho.py`, đối chiếu số dòng `792ab5e` → `da37f48`:**
- Thân `_chay_luot` giống hệt, chỉ dời dòng: 936-995 → **999-1058**.
  - Bên trong: `if self.truoc:` 941 → 1004; `giu = …` 948 → 1011; `tep_loc = …` 955 → 1018; lệnh `copy` 956 → 1019; báo `giu` 978 → 1041; báo rào 980 → 1043; `self.nhan('Sao lưu: '…)` 994 → 1057.
- Phần thử khôi phục nay bắt đầu ở `thu_khoi_phuc` dòng **1060**; `_kiem_toan_bo` 1079 → **1144**, bộ lọc của nó 1083 → 1148; `_thu_lam` → **1168**; "kiểm toàn bộ không đạt" 1117 → 1183; `dat = …` 1142 → 1212.
- Khác:
  - `luat` 92 → 95; `thoat` 97 → 100; `quet_bi_mat` 138 → 141; `_luat_bi_mat` 858 → 921;
  - `self.loc` 323 → 365; `noi_thu` 341 → 383;
  - `thu_dat` 392 → 434; lịch tự động `if auto:` 925 → 988;
  - `buoc_chuan_bi` bật tự động 668 → 731; lệnh tự chuẩn bị 719 → 782.

**Đã kiểm lại ngữ nghĩa trên `da37f48`**:
- `_kiem_toan_bo` vẫn tự dựng bộ lọc riêng (tệp sửa sau lượt, luật bí mật, `loc`) và dùng `--one-way`. Nó không biết luật bỏ thêm của lượt chép. Vì vậy các hệ quả đã ghi ở research R3, R6 (analyze F1, checklist CHK027) vẫn đúng.
- `thu_dat` nay **chặt hơn**: chỉ đạt khi `ket_qua_thu(t) == 'dat'`, và tệp chỉ so được cỡ tính là chưa xác minh. Hệ quả "nơi nhận ra khỏi lịch tự động" vẫn đúng, nay còn dễ xảy ra hơn. Lựa chọn dời tệp lạ sang `Cho-xoa` vì thế càng cần.

**Ảnh hưởng tới các phần khác (ghi rõ, chưa sửa nội dung task)**:
- **`PROGRESS.md` nay 58 dòng**, không còn 77. Các câu "77 dòng" ở research R15, bảng analyze F2 của plan, T030, T037 hiểu là 58 dòng. Tệp vẫn vượt mức chừng 30 dòng. T030 vẫn chỉ thêm một dòng.
- **`docs/KIEN-TRUC.md`** (PR #214 thêm 22 dòng):
  - đoạn "Đọc ảnh chụp và bản scan" vẫn ở dòng 233;
  - mục 11 "Trạng thái nằm ở đâu" nay ở dòng 440 (trước 439);
  - bất biến 7 ở dòng 321.

  T029 làm theo tên đoạn và tên mục. Lời dặn "nhánh `de-xuat/toan-ven-tich-hop` cũng sửa tệp này, giữ gọn" (FR-020, T029) nay không còn rủi ro đụng nhau, vì nhánh đó đã gộp. Vẫn giữ gọn theo đề bài.
- **`TASKS.md`**: PR #214 sửa 2 dòng. Nhóm F dựng trên `da37f48`.
- **`tests/test_sao_luu.py`**: lớp `SaoLuu` nay ở dòng 148 (trước 143), các hàm `chay_chep` 163, `tao` 199, `cho` 210. Chỗ ghi `tests/test_sao_luu.py:143-215` (research R8, T006, T017) hiểu là lớp `SaoLuu`, dòng 148-220. Plan không sửa tệp này.
- **Bằng chứng đã có trên `792ab5e`**:
  - Nhóm A (T005, `BC\02-test-loc-rclone-792ab5e.txt`; commit `4f1b8b2` chỉ thêm hai tệp mới) vẫn có giá trị, vì bài chỉ đọc `BK_*` của `nen.py` và các hằng của `test_sao_luu_that.py`, đều không đổi. Bài được chạy lại trên nền mới ở T011 và T026.
  - Nhóm H (T023) đã chạy trên `792ab5e` làm bước so. Bước so ghi đúng mốc `792ab5e`; T024 chạy trên commit cuối.
- Câu "HỎNG trên `origin/main` 792ab5e" của FR-004, SC-001 và đề bài mục 6.2 hiểu là trên `origin/main` = `da37f48`, cộng commit chỉ có kiểm thử.
- Research R3 (dòng nói khúc sửa của nhánh toan-ven không chồng `_chay_luot`) là câu lịch sử; nay nhánh đã gộp, thân `_chay_luot` không đổi.

## Summary

Đọc mã thì thấy (SUY LUẬN, chưa chạy):
- Máy chủ nhớ chữ OCR của **mọi** tệp vào `Luu-tru\_Drive-ban\ocr-nho`.
- Sao lưu chép thư mục đó lên cloud và ra ổ ngoài.

Vậy chữ của bản scan trong kho mật, hay của ảnh có tên giống bí mật, có thể rời máy chủ dù chính tài liệu không được chép. Cách làm có bốn bước.

1. **Chứng minh trước.** Một lớp kiểm riêng, `ChungMinhChoHo`, dùng đúng phần lắp ráp thật của máy chủ thử: sổ mục lục, bước trước lượt chép, bộ lọc của `ThuKho`. Lớp này chỉ dùng những gì đã có ở `792ab5e`. OCR là thợ giả. Bộ lọc do một bộ so luật rclone viết bằng Python đánh giá, nên không cần rclone. Bài tìm chữ đánh dấu trong nội dung mọi tệp mà từng nơi nhận sẽ chép.
   - **Cổng chỉ xét lớp này**: chỗ hở có thật khi bài đối chứng đạt và có bài "không mang chữ" hỏng theo khẳng định.
   - Mọi bài "không mang chữ" đạt thì dừng theo FR-015.
   - Bài nghiệm thu khác nằm ở lớp `NghiemThuOcrSaoLuu`, không vào cổng (CHK019).
2. **Hai ngăn chữ nhớ.**
   - Ngăn chung giữ nguyên chỗ và cách ghi, chỉ chứa chữ của tài liệu được chép.
   - Ngăn kín mới là một tệp SQLite `_DAU-NAO\Nhat-ky\muc-luc.db-ocr`. Nó nằm cạnh sổ mục lục và chịu đúng hàng rào của sổ: luật `muc-luc.db*` có sẵn trong `BK_LOC`, luật cấm `Nhat-ky/muc-luc*` có sẵn trong `HT_CAM`. **Không đổi hằng nào.**
   - Phân loại ngay lúc ghi, bằng `khong_vao_anh` có sẵn.
3. **Xếp lại trước mỗi lượt chép.** Bước trước lượt chép xếp lại ngăn chung, gồm cả tệp nhớ cũ. Chữ chỉ ở lại khi máy chủ biết ít nhất một tài liệu cùng nội dung và mọi tài liệu như vậy đều được chép.
   - Tệp lạ trong thư mục nhớ không bị đọc hay xoá: máy chủ dời chúng sang `_DAU-NAO\Cho-xoa\ocr-nho-la-<lúc>` kèm `LY-DO.txt`. Như vậy chúng không đi theo sao lưu và không làm thử khôi phục báo thiếu (analyze F1).
   - Thư mục nhớ trống hay chưa có thì bỏ qua cả bước.
   - Chưa có sổ mục lục thì không chuyển gì và bỏ thư mục nhớ ở lượt đó.
   - Ngăn kín chỉ được tạo khi có chữ kín cần ghi.
4. **Thất bại thì đóng.** Bước xếp hỏng thì lượt đó bỏ cả ngăn chung ở hai nơi nhận, các hồ sơ khác vẫn được chép, và người điều hành được báo kèm việc cần làm. Bất biến: `truoc_chep` không bao giờ ném lỗi. Tệp ngăn kín hỏng thì tự đổi tên để riêng và tạo tệp mới.

## Technical Context

**Language/Version**: Python. Host chạy 3.12.10 (`docs/PHUC-HOI-HOST.md:83`); máy phát triển này chạy 3.13.14.

**Primary Dependencies**: chỉ thư viện chuẩn (`sqlite3`, `hashlib`, `json`, `os`, `re`, `threading`). Theo CLAUDE.md, máy chủ không thêm thư viện ngoài. Riêng việc phụ (nhóm H) dùng `pypdf==7.1.0` trong một venv ngoài repo.

**Storage**: tệp trên đĩa.
- Ngăn chung: JSON từng mục, đã có.
- Ngăn kín: SQLite mới, `_DAU-NAO\Nhat-ky\muc-luc.db-ocr`.
- Sổ mục lục `muc-luc.db` (SQLite): chỉ đọc.
- Sổ phiên bản `Luu-tru\_Drive-ban\so.json`: chỉ đọc.

**Testing**: `unittest` qua `python van-phong/test_server.py [tên tệp hay tên lớp]`. Khung chung là `tests/khung.py` (kho tạm, máy chủ tạm).

**Target Platform**: máy chủ Windows (máy Host). Máy chủ Python thuần nghe ở `127.0.0.1`.

**Project Type**: máy chủ điều hành nội bộ. Gồm lõi `van-phong/thienkhu`, phần lắp ráp `may_chu/`, các phòng `phong/`.

**Performance Goals**: không có chỉ tiêu cứng (Clarifications ghi ảnh hưởng thấp).
- Bước xếp băm các PDF và ảnh trong sổ một lần sau mỗi lần khởi động máy chủ, các lượt sau chỉ băm tệp đổi.
- Ghi số giây đo được trên dữ liệu mẫu. Trên Host là **CHƯA ĐO**.

**Constraints**:
- FR-016 đến FR-021: không đổi bốn hằng phạm vi chép; không chạy rclone hay đụng hệ thống thật; không đổi cách OCR đọc; không sửa `cong-cu/drive-chuan-bi/*` và phần thử khôi phục; không PR, không push.
- Thất bại thì đóng (FR-011).

**Scale/Scope**: Host ngày 21/11/2026 có sổ 2 tài liệu, `Luu-tru\Mat` đang trống (`docs/PHUC-HOI-HOST.md:34`, `:38`).

Không còn mục NEEDS CLARIFICATION. Câu 5 (bỏ cả thư mục nhớ khỏi sao lưu) **CHỜ ANH CƯỜNG QUYẾT**: plan giữ FR-007.

## Constitution Check

*GATE: phải qua trước Phase 0 và xét lại sau Phase 1.* Hiến pháp: `.specify/memory/constitution.md` v1.0.0.

| Nguyên tắc | Trước Phase 0 | Sau Phase 1 | Căn cứ |
|---|---|---|---|
| I. Không tự biên tự diễn | ĐẠT | ĐẠT | Chỉ vá chỗ hở B7: không thêm tính năng, không đổi giao diện, không chế quy trình. Chỗ cải tiến thấy được chỉ ghi nhận (research R14; spec mục Ngoài phạm vi). Câu 5 không tự quyết |
| II. Kết luận có bằng chứng | ĐẠT | ĐẠT | Mọi lựa chọn có tệp:dòng. Chỗ hở ghi SUY LUẬN cho tới khi bài kiểm HỎNG trên `792ab5e` (R1). Host ghi CHƯA XÁC MINH |
| III. Không làm lại cái đã có | ĐẠT | ĐẠT | Dùng lại `khong_vao_anh`, `sensitive_path`, luật `muc-luc.db*`, `HT_CAM`, `danh_muc_he_thong`, kiểu luật bỏ theo lượt của `ThuKho`, `phien_ban.doc`, `tai_lieu.quet`. Mới chỉ có ngăn kín, `xep`, cửa `KIN`, và bộ so rclone **cho kiểm thử** (sản phẩm không có, bản ở `test_khoi_phuc` thiếu thứ tự và hoa thường) |
| IV. Quyền hạn rõ ràng | ĐẠT | ĐẠT | Nhánh riêng, kiểm thử cô lập. Không PR, push, Host, Drive, Apps Script. Không đổi `BK_*`, `SENS`. Không rclone với `saoluu`, `saoluu-ma`. Venv ngoài repo. Chuyển chữ nhớ giữa hai ngăn trên máy chủ là hoàn tác được: không xoá tài liệu nào, chữ nhớ đọc lại được bằng OCR |
| V. Giữ mục tiêu và kiến trúc | ĐẠT | ĐẠT | Drive vẫn chỉ đọc. Không đường đưa tài liệu mới. Bản sao lưu chỉ **bớt** chữ của tài liệu vốn không được chép, đúng quy tắc đã có của bản chụp sổ mục lục và bất biến 4 của `KIEN-TRUC.md` |
| VI. Điểm dừng và báo cáo | ĐẠT | ĐẠT | Dừng ở commit cục bộ sau review Fable ĐẠT và converge. Báo theo Quy tắc 8 |
| Ràng buộc bổ sung | ĐẠT | ĐẠT | Không bí mật trong spec, plan, mã. Commit dùng email noreply |

Không có vi phạm. Complexity Tracking để trống.

## Các lựa chọn bắt buộc (a) đến (g)

- **(a) FR-011, bước trước lượt chép hỏng.**
  - Lượt chép vẫn chạy cho mọi hồ sơ khác, nhưng bỏ cả `Luu-tru/_Drive-ban/ocr-nho` ở **cả hai** nơi nhận, và báo tiếng Việt qua `nhan('Sao lưu: …')`.
  - Cách làm: `truoc()` được trả `(chữ, [đường dẫn])`. `_chay_luot` thêm hai luật `- /<p>` và `- /<p>/**` vào cùng chỗ với luật bí mật, trước `loc`. `truoc_chep` của máy chủ chỉ đưa ra đúng một đường dẫn cố định, `Luu-tru/_Drive-ban/ocr-nho`. Nó làm vậy khi bước xếp hỏng, và khi chưa có sổ mục lục (có lời "chưa nên bấm Thử khôi phục…", tự hết khi sổ có). Tệp lạ không còn ở danh sách này mà được dời sang `Cho-xoa` (analyze F1, research R6). `truoc_chep` tự bắt lỗi từng phần.
  - **Bất biến (CHK031)**: `truoc_chep` không bao giờ ném lỗi, và mọi lỗi trong phần xếp, kể cả khi `logerr()` hỏng, đều cho ra danh sách bỏ có thư mục nhớ. Có bài kiểm riêng. Dòng "`truoc()` ném lỗi thì như cũ" của hợp đồng chỉ dành cho bên gọi khác.
  - **Lời báo nói rõ việc cần làm (CHK027)**: lượt này không chép thư mục chữ nhớ OCR, hồ sơ khác vẫn chép, máy chủ tự thử lại ở lượt sau, chưa nên bấm Thử khôi phục cho tới khi có một lượt không còn lời báo này. Lời đúng từng chữ ở `contracts/truoc-chep.md` mục 2.
  - Căn cứ: hôm nay lỗi bị nuốt rồi chạy tiếp (`phong/thu_kho.py:941-946`); kiểu bỏ riêng rồi báo đã có (`thu_kho.py:948-955`, `:978-983`, `:993-994`).
  - Thử khôi phục không đổi: kiểm `--one-way` ở `thu_kho.py:1083-1086`.
  - **Hệ quả (CHK027)**: nếu có người bấm Thử khôi phục sau một lượt đã bỏ thư mục nhớ, thử khôi phục có thể không đạt. Khi đó cho tới khi có một lượt sạch rồi thử lại đạt:
    - nơi nhận đó ra khỏi lịch tự động (`thu_dat`, `thu_kho.py:392-399`, `:926`);
    - tự chuẩn bị Drive không tới bước bật tự động (`thu_kho.py:668-669`, `:719-721`).
  - **Cách gỡ khi hỏng lâu dài (CHK027)**:
    - Tệp ngăn kín hỏng thì máy chủ tự đổi tên nó thành `muc-luc.db-ocr-hong-<lúc>` (vẫn không chép, không xoá) rồi tạo tệp mới.
    - Đĩa đầy, mất quyền, sổ mục lục không đọc được thì không tự gỡ, mỗi lượt báo lại cho tới khi hết.

    Chi tiết ở research R3.
  - Chi tiết: `contracts/truoc-chep.md`.
- **(b) Chỗ đặt ngăn kín.** `<kho>\_DAU-NAO\Nhat-ky\muc-luc.db-ocr`, một tệp SQLite. Không đổi hằng nào, vì:
  - cả hai nơi nhận đều bỏ nhờ luật có sẵn `/_DAU-NAO/Nhat-ky/muc-luc.db*` (`may_chu/nen.py:147`), đứng trước `+ /_DAU-NAO/Nhat-ky/**` (`nen.py:148`);
  - Hỏi hệ thống không đọc được, nhờ `HT_CAM` có `Nhat-ky/muc-luc*` (`nen.py:175`, đưa thành luật cấm ở `nen.py:251`) và `danh_muc_he_thong` bỏ `muc-luc*` (`nen.py:272`);
  - sổ mục lục không quét (`tai_lieu.py:447-470`);
  - không đồng bộ (`KIEN-TRUC.md` bất biến 7).

  Đây là một **tệp** nằm ngay dưới `Nhat-ky`, không phải thư mục, vì thư mục con sẽ khớp `+ /_DAU-NAO/Nhat-ky/**` và bị chép. Tám phương án đã loại nằm ở research R2. Kết luận: **không** phải đổi hằng, nên không có mục CHỜ ANH DUYỆT nào.
- **(c) Bộ so luật lọc rclone cho bài kiểm chứng minh.**
  - Tệp `tests/loc_rclone.py`, ngữ nghĩa đúng thứ tự luật, neo, `**`, `*`, `?`, `[]`, `{}`, ký tự đã thoát, không phân biệt hoa thường. Luật thư mục thì ném lỗi.
  - Tự kiểm bằng bảng phân loại của `tests/test_sao_luu_that.py:43-62`, nên chạy được không cần rclone.
  - Căn cứ: lệnh thật `rclone copy … --ignore-case --filter-from` ở `thu_kho.py:956-957`; bản tối giản không đủ ở `tests/test_khoi_phuc.py:146-149`.
  - Chi tiết: `contracts/loc-rclone.md`, research R7.
- **(d) Ba ý Fable thêm.** **Giữ cả ba** (research R9):
  - Key Entities "Sổ mục lục": thiết kế không ghi mối nối nào ra đĩa, chỉ có bảng trong bộ nhớ (R5).
  - FR-009: chính là luật `giu_chung` (R6).
  - FR-007 với hai ngoại lệ FR-008, FR-012: cần để không mâu thuẫn với R6. Theo CHK016, spec đã thêm ngoại lệ thứ ba là FR-011 (lượt chép mà bước xếp không bảo đảm được thì bỏ cả thư mục nhớ ở lượt đó).
- **(e) Việc phụ venv.** Nhóm H riêng, không sửa tệp nào của repo:
  - venv trong thư mục tạm của worker, chỉ cài `pypdf==7.1.0`;
  - chạy `test_doc_mot_phan`, `test_tai_lieu`, `test_khoi_phuc` bằng Python của venv trên commit cuối (bắt buộc) và trên `792ab5e` (nên làm);
  - chỉ ghi nhận; cài bị chặn thì ghi CHƯA XÁC MINH.

  Chi tiết: research R10, quickstart mục 5.
- **(f) Chia song song.** Xem mục "Chia việc song song" dưới đây. Bảy nhóm có tệp sửa (A, B, C, D, E, F, G), mỗi nhóm một bộ tệp rời nhau; nhóm H không sửa tệp nào. Các nhóm gặp nhau qua `contracts/`. (Sửa chữ theo analyze F4.)
- **(g) Kiểm thử.**
  - Commit đầu chỉ có kiểm thử, đặt trên `792ab5e`. Chạy **cổng** `python van-phong/test_server.py ChungMinhChoHo` (chỉ lớp chứng minh US1) và đọc theo bảng ở research R8 hay quickstart mục 1 (CHK019).
    - "Hỏng" ở đây nghĩa là bài đối chứng đạt và có bài "không mang chữ" hỏng **theo khẳng định**: thấy chữ đánh dấu trong một tệp được chép của nơi nhận đó.
    - Có ERROR hay bài đối chứng hỏng thì chưa kết luận được.
    - Lớp `NghiemThuOcrSaoLuu` hỏng vì chưa có hàm mới thì không tính vào cổng.
  - Commit cuối: cả `test_ocr_sao_luu` (hai lớp) ĐẠT.
  - `python van-phong/src/build.py`, rồi `--check` khớp.
  - `python van-phong/test_server.py` mã thoát 0, kèm số bài chạy, đạt, bỏ qua và lý do bỏ qua.
  - Rà an ninh theo `docs/ky-nang-dev/security-review/SKILL.md` (bảng ở quickstart mục 6).
  - FR-028 ghi CHƯA XÁC MINH vì không có rclone.

  Chi tiết: research R12, quickstart.

## Project Structure

### Documentation (this feature)

```text
specs/001-ocr-nho-sao-luu/
├── spec.md                 # /speckit-specify + /speckit-clarify
├── plan.md                 # tệp này
├── research.md             # Phase 0: R1–R14
├── data-model.md           # Phase 1: chữ nhớ, hai ngăn, loại chép, bảng nối, chuyển trạng thái
├── quickstart.md           # Phase 1: lệnh kiểm và kết quả phải thấy
├── contracts/
│   ├── ocr-nho.md          # ocr.py: NHO, NHO_KIN, KIN, doc_kem, xep
│   ├── truoc-chep.md       # truoc() → (chữ, [đường dẫn]); truoc_chep, kin_ocr, ocr_lop, giu_chung
│   └── loc-rclone.md       # bộ so luật lọc rclone cho kiểm thử
├── checklists/
│   ├── requirements.md     # /speckit-specify
│   └── bao-mat-sao-luu.md  # /speckit-checklist (Fable 5.2): 40 mục; plan đã cập nhật theo nó
└── tasks.md                # /speckit-tasks
```

### Source Code (repository root)

```text
van-phong/thienkhu/
├── ocr.py                  # [C] hai ngăn, cửa KIN, NHO_KIN, co_muc(), xep(giu_chung, noi_la) (dời tệp lạ), khoá luồng cho đĩa
├── may_chu/
│   ├── sao_luu.py          # [D] kin_ocr, ocr_lop, giu_chung; truoc_chep → (chữ, bo), dời tệp lạ sang Cho-xoa + LY-DO.txt, tự bắt lỗi từng phần
│   └── tai_lieu.py         # [D] _ocr.NHO_KIN = TL_DB + '-ocr'; _ocr.KIN = lambda p: mc.sao_luu.kin_ocr(p)
└── phong/
    └── thu_kho.py          # [E] chỉ _chay_luot: nhận (chữ, [đường dẫn]) từ truoc(), luật bỏ theo lượt, lời báo
tests/
├── loc_rclone.py           # [A] mới: bộ so luật lọc rclone (không phải tệp test_*)
├── test_loc_rclone.py      # [A] mới: tự kiểm bộ so, đối chiếu bảng phân loại của test_sao_luu_that
├── test_ocr_sao_luu.py     # [B] mới, viết trước mã, phải nhập được trên 792ab5e (C3), hai lớp: ChungMinhChoHo (chỉ chứng minh US1,
│                           #     chỉ dùng hàm đã có ở 792ab5e, là CỔNG) và NghiemThuOcrSaoLuu (US2, US3, FR-010, FR-011,
│                           #     CHK006/027/028/031/034, bản chép của sổ phiên bản E1; không vào cổng)
├── test_sao_luu_ocr.py     # [D] mới (analyze E2): kin_ocr (so gốc kho, bản chép), ocr_lop, giu_chung, truoc_chep với ocr giả
├── test_ocr_nho.py         # [C] mới: kiểm đơn vị hai ngăn của ocr.py
├── test_sao_luu_truoc.py   # [E] mới: kiểm hợp đồng truoc() của ThuKho
└── test_sao_luu_that.py    # [G] thêm mẫu chữ nhớ OCR vào bảng phân loại (FR-028a)
docs/
├── PHUC-HOI-HOST.md        # [F] bảng phân loại: ngăn chung (loại A, mặc định FR-007; tệp lạ không chép), ngăn kín và tệp -hong- (không chép);
│                           #     một câu như dòng 38 (CHK030): dựng lại máy chủ thì ngăn kín không còn, máy tự OCR lại tài liệu kho mật
│                           #     hay tên giống bí mật khi sổ đọc tới (chừng 15 giây một trang); "Đã chứng minh": CHƯA XÁC MINH
└── KIEN-TRUC.md            # [F] gọn: đoạn OCR (dòng 233-234) và bảng "Trạng thái nằm ở đâu" thêm ngăn kín
PROGRESS.md, TASKS.md       # [F] gọn, mỗi tệp một hai dòng (nhánh toan-ven cũng sửa hai tệp này)
```

**Structure Decision**: giữ cấu trúc ba vòng có sẵn (KIEN-TRUC mục 10; research R13).
- Bộ chuyển đĩa là `ocr.py`.
- Luật "không chép" và bước trước lượt chép nằm ở `may_chu/sao_luu.py`, cạnh `khong_vao_anh`.
- Phòng Sao Lưu (`phong/thu_kho.py`) chỉ nhận thêm luật bỏ theo lượt.
- Không sửa `mien.py`, không sửa `tai_lieu.py`.

### So với phạm vi tệp của FR-022

| Tệp | Trong FR-022 | Ghi chú |
|---|---|---|
| `van-phong/thienkhu/ocr.py`, `may_chu/tai_lieu.py`, `may_chu/sao_luu.py` | Có | |
| `van-phong/thienkhu/tai_lieu.py` | Có | **Không cần sửa** (R4, R5) |
| `van-phong/thienkhu/phong/thu_kho.py` | **Không** | **Lý do**: FR-011 không làm được nếu chỉ sửa `may_chu`, vì lỗi của `truoc()` bị nuốt ở `thu_kho.py:941-946` (research R3). Chỉ sửa hàm `ThuKho._chay_luot` (trên nền `da37f48`: dòng 999-1058; trên `792ab5e` là 936-995), **không** sửa phần thử khôi phục: `thu_khoi_phuc` và mọi hàm sau nó, từ dòng 1060 trên `da37f48` (FR-019). Nhánh `de-xuat/toan-ven-tich-hop` không có khúc nào trong `_chay_luot`; nhánh này nay đã gộp ở `da37f48`, thân `_chay_luot` không đổi |
| `tests/` (6 tệp mới, 1 tệp sửa) | Có | Tách tệp để làm song song và tránh đụng `tests/test_sao_luu.py`, nơi nhánh toan-ven thêm gần 200 dòng |
| `docs/tien-do/2026-11.md` | Không | **Không sửa**. Theo quyết định của điều phối cho analyze F2, T030 chỉ thêm một dòng vào `PROGRESS.md`, không chuyển dòng cũ |
| `docs/KIEN-TRUC.md`, `docs/PHUC-HOI-HOST.md`, `PROGRESS.md`, `TASKS.md` | Có | Giữ gọn (FR-020) |

## Chia việc song song (cho `/speckit-tasks`)

| Nhóm | Câu chuyện | Tệp (chỉ nhóm này sửa) | Chờ nhóm nào | Song song |
|---|---|---|---|---|
| **A** Bộ so rclone | Nền (trước US1) | `tests/loc_rclone.py`, `tests/test_loc_rclone.py` | — | [P] với G, H |
| **B** Bài chứng minh và nghiệm thu | US1 (lớp `ChungMinhChoHo`), và kiểm viết trước của US2, US3, FR-010, FR-011 (lớp `NghiemThuOcrSaoLuu`) | `tests/test_ocr_sao_luu.py` | A (API ở `contracts/loc-rclone.md`) | Viết được song song với A theo hợp đồng; chạy khi A xong |
| **Cổng** | | | Chỉ lớp `ChungMinhChoHo`, chạy trên commit chỉ có kiểm thử (CHK019) | Đối chứng đạt và có bài "không mang chữ" hỏng theo khẳng định: làm tiếp. Mọi bài đạt: dừng theo FR-015 (bỏ C, D, E; bỏ lớp `NghiemThuOcrSaoLuu`; F chỉ ghi sổ). ERROR hay đối chứng hỏng: sửa bài kiểm, chưa kết luận |
| **C** Hai ngăn trong `ocr.py` | US2 (lúc ghi) rồi US3 (`xep`) | `van-phong/thienkhu/ocr.py`, `tests/test_ocr_nho.py` | Cổng | [P] với D, E, G |
| **D** Lắp ráp máy chủ | US2 (`kin_ocr`, hai cửa) rồi US3 (`ocr_lop`, `giu_chung`, `truoc_chep`, dời tệp lạ) | `van-phong/thienkhu/may_chu/sao_luu.py`, `van-phong/thienkhu/may_chu/tai_lieu.py`, `tests/test_sao_luu_ocr.py` (mới, analyze E2; nhóm D tự kiểm được trong worktree của mình nhờ thay `ocr.co_muc`, `ocr.xep` bằng bản giả) | Cổng; viết theo `contracts/ocr-nho.md` và `contracts/truoc-chep.md` | [P] với C, E, G. B chỉ ĐẠT khi C, D, E đã gộp |
| **E** Luật bỏ theo lượt | FR-011 (phần phòng Sao Lưu) | `van-phong/thienkhu/phong/thu_kho.py` (chỉ `_chay_luot`), `tests/test_sao_luu_truoc.py` | Cổng; viết theo `contracts/truoc-chep.md` mục 1 | [P] với C, D, G |
| **G** Mẫu rclone thật | FR-028a | `tests/test_sao_luu_that.py` | — (chỉ thêm đường dẫn mẫu vào bảng) | [P]. Bài của A đối chiếu luôn mẫu mới |
| **F** Tài liệu và sổ | FR-023, FR-020, CHK030 | `docs/PHUC-HOI-HOST.md` (gồm câu về việc mất chữ nhớ kín khi dựng lại), `docs/KIEN-TRUC.md`, `PROGRESS.md`, `TASKS.md` | C, D, E xong (ghi đúng hành vi đã làm) | [P] với H |
| **H** Việc phụ venv | US4 | không tệp nào của repo; kết quả vào thư mục bằng chứng | Commit cuối (bắt buộc); `792ab5e` (nên) | [P] với mọi nhóm |
| **I** Kiểm chung và bằng chứng | FR-024, FR-025, FR-028b | không sửa mã; ghi bằng chứng | Mọi nhóm đã gộp vào `de-xuat/ocr-nho-sao-luu` | Cuối cùng |

Thứ tự:
1. A ∥ G ∥ H (H trên `792ab5e`).
2. B.
3. Commit "chỉ kiểm thử", chạy cổng.
4. C ∥ D ∥ E.
5. Gộp vào một nhánh.
6. B ĐẠT.
7. F ∥ H (trên commit cuối).
8. I.
9. Review Fable 5.2.
10. `/speckit-converge`.

Không có hai nhóm nào sửa cùng một tệp. Tối đa đồng thời: 4 worker code (C, D, E, G) cộng H, dưới mức 8. Nhóm D và E phải gộp cùng một lượt (T025).

Mỗi worker code trong worktree riêng (`--worktree new-child`), dựng `.specify` theo CLAUDE.local.md, chạy `/speckit-implement` cho đúng task của nhóm mình.

## Kiểm thử và bằng chứng phải có

Đủ các mục ở `quickstart.md`. Tóm tắt:
1. Cổng: lớp `ChungMinhChoHo` trên commit chỉ có kiểm thử (trên `792ab5e`) cho kết quả đọc được theo bảng ở quickstart mục 1. Trên commit cuối cả `test_ocr_sao_luu` ĐẠT. Có đầu ra.
2. `test_loc_rclone`, `test_ocr_nho`, `test_sao_luu_truoc` ĐẠT.
3. `python van-phong/src/build.py` và `--check` khớp. `python van-phong/test_server.py` mã thoát 0, kèm số bài chạy, đạt, bỏ qua và lý do bỏ qua.
4. Bốn hằng phạm vi chép không đổi dòng nào: `git diff 792ab5e -- van-phong/thienkhu/may_chu/nen.py`.
5. Rà an ninh theo `docs/ky-nang-dev/security-review/SKILL.md`, ghi từng mục.
6. FR-028: mẫu trong `test_sao_luu_that` (bỏ qua ở đây) và diễn tập phục hồi ghi **CHƯA XÁC MINH**, nêu là điều kiện còn thiếu trước khi gộp.
7. Việc phụ (nhóm H): số liệu, hoặc CHƯA XÁC MINH kèm lý do.
8. Trạng thái máy Host: **CHƯA XÁC MINH**. Báo cáo cuối có danh sách "kiểm trên Host trước khi triển khai" ở quickstart mục 7 (CHK040).

## Cập nhật theo checklist `checklists/bao-mat-sao-luu.md` (lượt `/speckit-plan` thứ hai, 23/11/2026)

| Mục | Mức | Đã xử lý ở |
|---|---|---|
| CHK019 | CRITICAL | Hai lớp kiểm; cổng chỉ xét `ChungMinhChoHo`; bảng đọc cổng. Sửa ở: plan Summary bước 1, (g), bảng chia việc dòng B và Cổng, "Kiểm thử" mục 1; research R8, R12; quickstart mục 1 |
| CHK006 | NÊN SỬA | Định nghĩa tệp nhớ và tệp lạ. Tệp lạ không bị đụng nhưng bị bỏ riêng khỏi lượt chép, lời ghi số. (Cách xử lý tệp lạ này đã được thay ở lượt sau theo analyze F1: dời sang `Cho-xoa`, xem bảng dưới.) Sửa ở: research R6, R3; data-model 2a, 5; contracts/ocr-nho.md (`xep` trả `la`); contracts/truoc-chep.md mục 1, 2; quickstart mục 2. Spec: Edge Cases, FR-012 |
| CHK016 | NÊN SỬA | Spec FR-007 thêm ngoại lệ FR-011; plan (d) |
| CHK027 | NÊN SỬA | Hệ quả lên thử khôi phục, lịch tự động, tự chuẩn bị Drive; lời báo kèm việc cần làm; cách gỡ (đổi tên tệp kín hỏng). Sửa ở: plan (a); research R3; data-model 2, 6; contracts/ocr-nho.md, truoc-chep.md; quickstart mục 2. Spec: Edge Cases |
| CHK028 | NÊN SỬA | Thứ tự: trống hay chưa có thì bỏ qua; chưa có sổ thì không chuyển, bỏ thư mục nhớ lượt đó. Sửa ở: research R6; data-model 5; contracts/truoc-chep.md mục 2, ocr-nho.md (`co_muc`); quickstart mục 2. Spec: Edge Cases |
| CHK030 | NÊN SỬA | Nhóm F ghi câu về việc mất chữ nhớ kín khi dựng lại vào `docs/PHUC-HOI-HOST.md`. Sửa ở: bảng chia việc dòng F, cây tệp |
| CHK031 | NÊN SỬA | Bất biến `truoc_chep` không ném lỗi, mọi lỗi phần xếp cho ra danh sách bỏ có thư mục nhớ, kèm bài kiểm. Sửa ở: plan (a); research R3; contracts/truoc-chep.md mục 1, 2; quickstart mục 2 |
| CHK034 | NÊN SỬA | Chọn **chỉ tạo `muc-luc.db-ocr` khi có chữ kín cần ghi**. Không đưa `cong-cu/dien-tap-phuc-hoi.py` vào phạm vi, vì mẫu của nó không có ảnh hay PDF nên không sinh ngăn kín. Diễn tập: CHƯA XÁC MINH. Sửa ở: research R6; data-model 2; contracts/ocr-nho.md; quickstart mục 2, 4 |
| CHK012 | GHI NHẬN | Sửa câu ở research R2: gọi đúng các phiên đọc cả kho và hai chế độ của `/api/ask` |
| CHK014 | GHI NHẬN | Spec FR-013 thêm câu "chỉ được xoá khi…"; data-model 6 |
| CHK015 | GHI NHẬN | Cách so gốc kho và hướng an toàn: research R4, data-model 3 |
| CHK023 | GHI NHẬN | Quickstart mục 2 dòng FR-010 thêm khẳng định sổ không quét `_DAU-NAO`; không đồng bộ trên Host là CHƯA XÁC MINH |
| CHK040 | GHI NHẬN | Danh sách "kiểm trên Host trước khi triển khai": quickstart mục 7 |

## Cập nhật theo `/speckit-analyze` (`06-analyze-fable.md`, lượt `/speckit-plan` thứ ba, 23/11/2026)

| Mục | Mức | Quyết định | Sửa ở |
|---|---|---|---|
| F1 | HIGH | Tệp lạ: máy chủ dời sang `_DAU-NAO\Cho-xoa\ocr-nho-la-<lúc>` kèm `LY-DO.txt`, không xoá, không còn đưa vào danh sách bỏ. Vì vậy thử khôi phục không báo thiếu mãi (`thu_kho.py:1083-1086`, `:392-399`, `:926` không sửa). Chưa có sổ: giữ cách bỏ cả thư mục nhớ ở lượt đó, nêu hệ quả, lời có việc cần làm, tự hết khi sổ có | research R6, R3, R15; data-model 2a, 5, 6; contracts/ocr-nho.md (`xep(giu_chung, noi_la)`); contracts/truoc-chep.md mục 2; quickstart mục 2; plan Summary và (a). Spec: FR-012, FR-013, Edge Cases (sửa tay) |
| E1 | HIGH | Bài kiểm đường bản chép của sổ phiên bản Drive, trong `NghiemThuOcrSaoLuu` | research R15; quickstart mục 2; task mới T039 |
| E2 | MEDIUM | Nhóm D có tệp kiểm riêng `tests/test_sao_luu_ocr.py` | research R15; plan cây tệp, bảng chia việc dòng D; task mới T040, T041 |
| C1 | MEDIUM | "`..`" là một đoạn đường dẫn, không phải chuỗi con; `bo` của máy chủ chỉ có đường dẫn cố định | contracts/truoc-chep.md mục 1; quickstart mục 2; T017 |
| C3 | MEDIUM | Tên mới chỉ dùng trong thân bài kiểm; tệp kiểm phải nhập được trên `792ab5e` | research R15; quickstart mục 1; T008, T009, T013, T017, T019, T039, T040, T041 |
| C2 | MEDIUM | T006 dọn hết những gì nó tạo trong kho tạm chung | research R15; T006 |
| F2 | MEDIUM | T030 chỉ thêm một dòng vào `PROGRESS.md`, không chuyển dòng cũ (điều phối quyết). Ghi nhận: `PROGRESS.md` 77 dòng là việc có từ trước | research R15; bảng phạm vi tệp; T030 |
| F3 | MEDIUM | Nhánh FR-015: liệt kê task không áp dụng; T030, T031 vẫn làm và chờ T012; T032 chỉ gộp G và F; T012 không tự ghi `PROGRESS.md`/`TASKS.md` | research R15; T012, T030, T031, T032 |
| F4 | LOW | Sửa chữ: R9 "ba ngoại lệ"; (f) "bảy nhóm có tệp"; cây tệp "[đường dẫn]" | research R9; plan (f), cây tệp |
| C4 | LOW | T002 đòi `git status --short` rỗng sau `specify init`; có tệp theo dõi bị đổi thì báo, không commit | research R15; T002 |
| E3 | LOW | Ghi nhận: SC-007 không có task đo riêng, nêu trong báo cáo T037; chữ rỗng và ghi kín lỗi lúc đọc thêm ca nếu tiện | research R15 |

Constitution Check xét lại sau các sửa này: vẫn ĐẠT cả sáu nguyên tắc. Dời tệp lạ sang `Cho-xoa` là cách dọn mà CLAUDE.md quy định ("Cần dọn thì chuyển vào … `Cho-xoa` và ghi lý do"). Nó không xoá gì, hoàn tác được, và chỉ đụng thư mục nhớ của chính máy chủ.

### Cập nhật theo analyze lần 2 (`06b-analyze-lan-2-fable.md`, 23/11/2026)

| Mục | Mức | Quyết định | Sửa ở |
|---|---|---|---|
| C5 | MEDIUM | Thư mục `ocr-nho-la-<lúc>` đã được tạo thì luôn ghi tệp lý do, kể cả khi `xep` dời dở dang rồi ném lỗi (câu thêm "gặp lỗi giữa chừng"). Tệp đã dời ở lại, không dời ngược | contracts/truoc-chep.md mục 2 ("Khi thư mục `noi_la` đã được tạo", bước 4); contracts/ocr-nho.md mục `xep` ("Dời dở dang"); data-model 2a; research R15b; quickstart mục 2; T022, T041 |
| C6 | LOW | Tệp lý do không ghi đè: `LY-DO.txt`, nếu đã có thì `LY-DO-2.txt`…, mở chế độ chỉ tạo. `xep` không ghi đè ở đích (`FileExistsError`). Không tách thư mục con, để không đổi bố cục mà T009 của nhóm B khẳng định | Như trên |
| E4 | LOW | Một dòng nhật ký sự kiện `emit('backup', …)` khi thư mục `noi_la` được tạo: có số tệp và tên thư mục, không có tên tệp. Không phải cảnh báo (không `notify`, không vào `bo`) | Như trên |
| F8 | LOW | "999-1059" thành "999-1058" (thân hàm 999-1057, dòng 1058 trống) | plan.md:28, :241; tasks.md (T018, điều cấm, mục Đổi nền); contracts/truoc-chep.md:28 |
| F6, D1, C7, F5 | | Không thuộc lượt này: F6 do điều phối ghi nền vào đề bài giao; D1, F5 chờ anh Cường ở SO-BUOC; C7 ghi nhận | research R15b |

Constitution Check xét lại: vẫn ĐẠT. Thêm tệp lý do và một dòng nhật ký không đổi dữ liệu đưa lên mạng, không xoá hay ghi đè gì.

Constitution Check xét lại sau các sửa theo checklist (lượt trước): vẫn ĐẠT cả sáu nguyên tắc.
- Bỏ tệp lạ khỏi lượt chép chỉ **bớt** dữ liệu ra khỏi máy chủ, ở trong thư mục nhớ, không đổi bốn hằng.
- Đổi tên tệp kín hỏng không xoá gì và hoàn tác được.
- Không thêm tính năng, không đổi giao diện.

## Ghi chú về skill

- Lượt `/speckit-plan` đầu chỉ ghi trong `specs/001-ocr-nho-sao-luu/`: `plan.md` (script `setup-plan.ps1` chép mẫu vào), `research.md`, `data-model.md`, `quickstart.md`, `contracts/`.
- Lượt thứ hai cập nhật theo checklist. Script báo plan đã có và **không** chép đè mẫu. Chỉ sửa các tệp trong `specs/001-ocr-nho-sao-luu/`.
- Skill không đòi cập nhật tệp ngữ cảnh agent. **Không sửa `CLAUDE.md` hay tệp nào git đang theo dõi.**
- Không có `.specify/extensions.yml` nên không có hook trước hay sau.

## Complexity Tracking

Không có vi phạm hiến pháp cần biện minh.
