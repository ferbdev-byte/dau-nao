---

description: "Danh sách việc cho B7: chữ OCR đã nhớ không đi theo bản sao lưu khi tài liệu gốc không được chép"
---

# Tasks: Chữ OCR đã nhớ không đi theo bản sao lưu khi tài liệu gốc không được chép (B7)

**Input**: tài liệu thiết kế ở `specs/001-ocr-nho-sao-luu/`:
- `plan.md`, `spec.md` (đã có Clarifications 2026-11-23);
- `research.md` (R1–R15; R15 là cách xử lý các mục của `/speckit-analyze`), `data-model.md`, `quickstart.md`;
- `contracts/ocr-nho.md`, `contracts/truoc-chep.md`, `contracts/loc-rclone.md`;
- `checklists/bao-mat-sao-luu.md`.

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md (đủ cả).

**Tests**: **bắt buộc**. Spec FR-001 đến FR-004 đòi viết bài kiểm trước, và bài chứng minh phải hỏng trên `792ab5e`. Bài kiểm của mỗi nhóm viết trước mã của nhóm đó và phải hỏng trước khi sửa.

**Organization**: theo câu chuyện của spec (US1 đến US4), cộng các giai đoạn chung. Nhóm A đến I là nhóm worker của `plan.md` (mục "Chia việc song song"). Mỗi nhóm sửa một bộ tệp riêng; không có hai nhóm nào sửa cùng một tệp.

## Đổi nền 23/11/2026: `792ab5e` sang `da37f48`

`origin/main` đã sang **`da37f48`** (gộp PR #214, nhánh tích hợp toàn vẹn). Đề bài mục 3 đòi dựng trên `origin/main` mới nhất, nên nền của B7 đổi sang `da37f48`. Chi tiết và bảng đối chiếu số dòng ở `plan.md` mục "Đổi nền 23/11/2026".

- **Mọi chỗ ghi `792ab5e` làm NỀN hiểu là `da37f48`**. Gồm: T001 (nhánh dựng từ), "đặt trên `792ab5e`", "nhập được trên `792ab5e`", "chỉ dùng những gì đã có ở `792ab5e`", cổng "HỎNG trên", `git diff 792ab5e` ở T010, T034.
  - Ngoại lệ: bằng chứng đã ghi đúng mốc `792ab5e` giữ nguyên tên:
    - nhóm A, T005 `BC\02-test-loc-rclone-792ab5e.txt`, commit `4f1b8b2` chỉ thêm 2 tệp mới, gộp bình thường;
    - nhóm H, bước so ở T023.
  - Tên tệp bằng chứng cổng `BC\04-cong-ChungMinhChoHo-792ab5e.txt` ở T011 hiểu là chạy trên `da37f48`.
- **Mốc cấm trong `thu_kho.py` tính theo tên hàm**:
  - chỉ được sửa hàm `ThuKho._chay_luot` (`da37f48`: dòng 999-1058; `792ab5e`: 936-995; thân giống hệt);
  - không sửa `thu_khoi_phuc` và mọi hàm sau nó (`_thu_tep`, `_kiem_toan_bo` dòng 1144, `_thu_lam` dòng 1168), bắt đầu ở dòng 1060 trên `da37f48`.
- **PR #214 không chạm**: `ocr.py`, `tai_lieu.py`, `may_chu/*`, `nen.py`, `tests/test_sao_luu_that.py`, `tests/test_tai_lieu.py`, `docs/PHUC-HOI-HOST.md`. Mọi căn cứ tệp:dòng trên các tệp này vẫn đúng.
- **Ghi rõ những gì đổi theo nền** (chưa sửa nội dung task):
  - `PROGRESS.md` nay 58 dòng: câu "77 dòng" ở T030, T037 hiểu là 58. T030 vẫn chỉ thêm một dòng.
  - `docs/KIEN-TRUC.md`: đoạn "Đọc ảnh chụp và bản scan" vẫn ở dòng 233; mục 11 nay ở dòng 440. T029 theo tên đoạn và tên mục.
  - Lời "nhánh toan-ven cũng sửa tệp này" ở T029 và FR-020 nay chỉ còn là lý do giữ gọn, vì nhánh đó đã gộp.
  - `tests/test_sao_luu.py:143-215` ở T006, T017 hiểu là lớp `SaoLuu`, nay ở dòng 148-220.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: làm song song được, vì sửa tệp khác và không chờ task chưa xong. Mỗi worker một worktree riêng (`--worktree new-child`).
- **[Story]**: US1 đến US4 theo spec.md.
- Mỗi task ghi đường dẫn tệp và nhóm. Mọi lệnh chạy ở gốc worktree.

## Điều cấm cho mọi task (FR-016, FR-017, FR-019, FR-021)

- **Không** đổi `BK_LOC`, `BK_TAI_TAO`, `BK_LOC_CLOUD`, `SENS` (`van-phong/thienkhu/may_chu/nen.py:124-151`). Thực ra **không sửa dòng nào** của `nen.py`.
- **Không** sửa phần thử khôi phục của `van-phong/thienkhu/phong/thu_kho.py`: hàm `thu_khoi_phuc` và mọi hàm sau nó (`_thu_tep`, `_kiem_toan_bo`, `_thu_lam`), từ dòng 1060 trên nền `da37f48` (trên `792ab5e` là 996). Trong tệp này chỉ được sửa hàm `ThuKho._chay_luot` (`da37f48`: dòng 999-1058; `792ab5e`: 936-995). Mốc tính theo tên hàm.
- **Không** sửa `cong-cu/drive-chuan-bi/*`, `cong-cu/dien-tap-phuc-hoi.py`, `van-phong/thienkhu/tai_lieu.py`, `van-phong/thienkhu/mien.py`, `van-phong/src/*`, `van-phong/index.html`.
- **Không** chạy rclone với `saoluu` hay `saoluu-ma`. Không đụng kho thật, máy Host, Drive thật, Apps Script. Không cài gì vào Python của máy, không cài rclone.
- **Không** đổi cách OCR đọc, số trang đọc, nhãn "Chỉ đọc một phần" (FR-018).
- **Không** push, không mở PR, không gộp vào `main`. Commit cục bộ dùng email noreply của GitHub.
- Thư mục bằng chứng: `C:\Users\CUONG\Orca-BaoLong\bang-chung\2026-11-23-ocr-sao-luu\` (gọi tắt là **BC**).

---

## Phase 1: Setup (chuẩn bị chung)

**Purpose**: nhánh và môi trường spec-kit cho các worktree. Không sửa tệp nào của repo.

- [X] T001 Nhóm điều phối. (nhánh do điều phối tạo qua Orca worker-start, origin/main = 792ab5e lúc 23/11; sau đó origin/main lên da37f48 (PR #214), điều phối cho nhóm B đổi nền nhánh de-xuat/ocr-nho-sao-luu sang da37f48, xem BC\03-commit-chi-kiem-thu.txt)
  - Chạy `git fetch origin`. Xác nhận `origin/main` vẫn là `792ab5e` (`git rev-parse --short origin/main`). Nếu `origin/main` đã mới hơn thì dừng, báo điều phối, không tự dựng lại.
  - Tạo nhánh `de-xuat/ocr-nho-sao-luu` từ `792ab5e`.
  - Tạo nhánh con cho từng nhóm từ đúng đầu đó: `de-xuat/ocr-nho-sao-luu-a`, `-b`, `-c`, `-d`, `-e`, `-f`, `-g`.
  - Không sửa tệp nào.
- [X] T002 [P] Mỗi worktree của worker code: (nhóm A: chép từ bản clone chính vì specify.exe hỏng (uv không còn specify-cli); không cài lại) (nhóm B: cùng cách, hiến pháp cùng mã băm, check-prerequisites trỏ đúng thư mục spec, git status rỗng)
  - Chạy `C:\Users\CUONG\.local\bin\specify.exe init --here --force --non-interactive --integration claude --script ps`.
  - Chép `.specify\memory\constitution.md` từ `C:\Users\CUONG\Code\dau-nao`.
  - Đặt `$env:SPECIFY_FEATURE_DIRECTORY = 'C:\Users\CUONG\Code\dau-nao\specs\001-ocr-nho-sao-luu'`.
  - Xác nhận `git status --short` không có `.specify` hay `specs` (bị git bỏ qua). Không commit chúng.
  - (Bổ sung theo analyze C4.) `git status --short` phải **rỗng** sau bước này. Nếu `specify init` đã đổi một tệp git đang theo dõi (ví dụ `CLAUDE.md`), không commit, báo điều phối.

---

## Phase 2: Foundational, nhóm A: bộ so luật lọc rclone (chặn US1)

**Purpose**: công cụ kiểm thử để biết "tệp nào được chép" mà không cần rclone (`research.md` R7, `contracts/loc-rclone.md`). Chỉ sửa `tests/loc_rclone.py` và `tests/test_loc_rclone.py`.

**⚠️ CRITICAL**: bài chứng minh US1 (Phase 3) dùng bộ so này.

- [X] T003 [P] Nhóm A: viết `tests/loc_rclone.py` (tệp mới; tên không bắt đầu bằng `test_` nên bộ chạy không gom).
  - Hàm: `doc_tep_loc(p)`, `luat_tu_ds(ds)`, `duoc_chep(luat, duong)`, `tep_duoc_chep(kho, luat)`, đúng API ở `contracts/loc-rclone.md`.
  - Ngữ nghĩa đúng năm điểm của hợp đồng:
    1. luật đầu tiên khớp thì quyết, không khớp thì chép;
    2. `/` đầu là neo ở gốc kho, không có thì khớp đuôi tại ranh giới `/`;
    3. `**` khớp mọi chuỗi kể cả `/`; `*` và `?` không khớp `/`; có `[...]`, `{a,b}`; `\x` là đúng ký tự `x`;
    4. không phân biệt hoa thường, kể cả chữ có dấu;
    5. mẫu kết thúc bằng `/` thì ném `ValueError('không hỗ trợ luật thư mục')`.
  - `tep_duoc_chep` không theo lối tắt. Chỉ thư viện chuẩn.
- [X] T004 Nhóm A: viết `tests/test_loc_rclone.py` (tệp mới, `from khung import *`; tên lớp không trùng lớp nào ở tệp khác, ví dụ `LocRclone`). Phụ thuộc T003.
  - (1) Mỗi điểm 1 đến 5 của hợp đồng có ít nhất một ca. Có ca dùng `thu_kho.thoat()` với tên có `[ ] { } *`.
  - (2) Đối chiếu bảng phân loại:
    - Dựng kho tạm bằng các hằng `NGHIEP_VU`, `CHI_O_NGOAI`, `TAI_TAO`, `BI_MAT`, `TAM`, `HE_THONG` nhập từ `tests/test_sao_luu_that.py`. Chỉ nhập **tên hằng** (`from test_sao_luu_that import NGHIEP_VU, ...`), **không** nhập lớp.
    - Luật ổ ngoài là luật bí mật cộng `thu_kho.luat(srv.BK_LOC)`. Luật bí mật dựng như `ThuKho._luat_bi_mat`: `'- /' + thoat(p) + ('/**' if la_tm else '')` trên `thu_kho.quet_bi_mat(kho, srv.sensitive, srv.SENS_HE_THONG)`.
    - Luật cloud là luật bí mật cộng `thu_kho.luat(srv.BK_LOC_CLOUD) + thu_kho.luat(srv.BK_LOC)`.
    - Khẳng định: `NGHIEP_VU ∪ HE_THONG` có ở cả hai nơi; `CHI_O_NGOAI` chỉ ở ổ ngoài; `TAI_TAO ∪ BI_MAT ∪ TAM` không ở nơi nào.
  - Bài không được bị bỏ qua khi máy không có rclone.
- [X] T005 Nhóm A: chạy `python van-phong/test_server.py test_loc_rclone` trên nhánh nhóm A (đặt trên `792ab5e`).
  - Phải ĐẠT. Lưu đầu ra vào `BC\02-test-loc-rclone-792ab5e.txt`.
  - Commit cục bộ (noreply) chỉ hai tệp `tests/loc_rclone.py`, `tests/test_loc_rclone.py`.

**Checkpoint**: có bộ so đáng tin, đã đối chiếu với bảng phân loại của bài rclone thật.

---

## Phase 3: User Story 1 (P1), nhóm B: bài kiểm viết trước và cổng 🎯 MVP

**Goal**: biết chắc chỗ hở có hay không, bằng lớp `ChungMinhChoHo`. Viết luôn các bài nghiệm thu US2, US3 (lớp `NghiemThuOcrSaoLuu`) trước khi có mã sản phẩm.

**Independent Test**: `python van-phong/test_server.py ChungMinhChoHo` trên commit chỉ có kiểm thử cho một trong ba kết quả của bảng cổng (`quickstart.md` mục 1).

Chỉ sửa `tests/test_ocr_sao_luu.py`. Các task T006 đến T009 và T039 cùng sửa tệp này nên làm lần lượt, không [P]; thứ tự là T006, T007, T008, T009, T039, T010. Nhóm B có thể bắt đầu song song với nhóm A theo `contracts/loc-rclone.md`, nhưng chỉ chạy được khi T003 xong.

- [X] T006 [US1] Nhóm B: trong `tests/test_ocr_sao_luu.py` (tệp mới), viết phần dựng dùng chung dưới dạng lớp trộn **không** kế thừa `unittest.TestCase` (`research.md` R8).
  - **Thợ OCR giả**, theo mẫu `tests/test_tai_lieu.py:319-342`: tiến trình Python nhỏ đọc tệp ở `p` rồi trả `{"chu": <chữ đánh dấu>}`. Chữ đánh dấu suy ra từ nội dung, ví dụ đảo ngược và viết hoa, nên **không có trong chính tệp gốc**.
    - Đặt `ocr.co = lambda: True` và `ocr.THO = <thợ giả>`.
    - Dọn bằng `addCleanup`/`tearDownClass`: trả `ocr.co`, `ocr.THO`, gọi `ocr._nho.clear()`, `ocr.dung()`.
  - **Bốn ảnh mẫu** trong kho tạm chung `KHO` của `tests/khung.py`, nội dung khác nhau:
    - (1) `Luu-tru/Mat/B7 scan mat.png`;
    - (2) `Nhan-vien/An/Mật khẩu B7.png`;
    - (3) `Chung/B7 secret scan.png`;
    - (4) `Chung/B7 scan thuong.png`.
  - **Quét sổ thật** bằng `tai_lieu.quet(KHO, srv.TL_DB)`.
  - **Lượt chép giả**: dựng `ThuKho` (`from thienkhu.phong.thu_kho import ThuKho`):
    - `kho=KHO`, `bo_qua=srv.BK_LOC`, `bo_qua_cloud=srv.BK_LOC_CLOUD`, `nhay_cam=srv.sensitive`, `he_thong=srv.SENS_HE_THONG`;
    - `truoc=lambda: mc.sao_luu.truoc_chep()`;
    - `nhat_ky` và `so` trong thư mục tạm riêng, **không** dùng `srv.RCLONE_LOG`;
    - `dich` giả trả `('rclone.exe', True, ('E:\\', 'SAOLUU'))`, `ds_remote` giả trả `{'saoluu': 'drive', 'saoluu-ma': 'crypt'}`, `remote_ma='saoluu-ma'`;
    - `chay_chep` giả theo kiểu `tests/test_sao_luu.py:143-215`: gặp lệnh `copy` thì đọc tệp `--filter-from` ngay lúc đó, dùng `loc_rclone.tep_duoc_chep(KHO, ...)` lấy tập tệp được chép, đọc nội dung từng tệp, ghi lại theo nơi nhận (`cloud` khi đích không bắt đầu bằng `E:`), trả 0 và ghi một dòng nhật ký đạt.
  - Khẳng định `tk.loc == srv.THU_KHO.loc` và `tk.loc_cloud == srv.THU_KHO.loc_cloud`.
  - Chạy `tk.sao_luu()` rồi chờ xong như hàm `cho` của `tests/test_sao_luu.py`.
  - Chỉ dùng những gì **đã có ở `792ab5e`**.
  - **Dọn kho tạm dùng chung** (analyze C2) ở `tearDownClass`/`addCleanup` của mọi lớp dùng phần dựng này. Dọn đúng những gì bài tạo ra:
    - bốn ảnh B7 (và mọi tệp mẫu khác);
    - quét sổ lại (`tai_lieu.quet(KHO, srv.TL_DB)`) để gạch dòng của chúng;
    - tệp trong `ocr-nho` có khoá của các ảnh mẫu;
    - `KHO\_DAU-NAO\Nhat-ky\muc-luc.db-ocr` (và tệp `-hong-*`) nếu chính bài tạo ra;
    - `so.json` mẫu (trả lại bản cũ);
    - thư mục `KHO\_DAU-NAO\Cho-xoa\ocr-nho-la-*` do bài tạo.
- [X] T007 [US1] Nhóm B: trong `tests/test_ocr_sao_luu.py`, viết lớp `ChungMinhChoHo(unittest.TestCase)` dùng phần dựng T006, dựng **một lần** cho cả lớp (`setUpClass`). Có đúng năm bài:
  - `test_doi_chung_co_chu_o_ca_hai_noi`: chữ của (4) **có** trong nội dung ít nhất một tệp được chép ở cả cloud lẫn ổ ngoài;
  - `test_cloud_khong_mang_chu_kho_mat`, `test_ngoai_khong_mang_chu_kho_mat`: chữ của (1);
  - `test_cloud_khong_mang_chu_ten_bi_mat`, `test_ngoai_khong_mang_chu_ten_bi_mat`: chữ của (2) và (3).

  Khi một bài "không mang chữ" hỏng, thông điệp `AssertionError` nêu nơi nhận và đường dẫn tệp có chữ. **Không** dùng tên nào chỉ có sau bản sửa: `NHO_KIN`, `KIN`, `xep`, `co_muc`, `kin_ocr`, `ocr_lop`, `giu_chung` (CHK019).
- [X] T008 [US2] Nhóm B: trong `tests/test_ocr_sao_luu.py`, viết lớp `NghiemThuOcrSaoLuu(unittest.TestCase)`, phần US2 và FR-010, FR-011, theo `quickstart.md` mục 2. Mỗi dòng một bài:
  - US2 kịch bản 1 và 2: kho mật; tên giống bí mật ở `Nhan-vien`, `Chung`, `Luu-tru`, trong kho mật, và ở tên thư mục.
  - US2 kịch bản 3 và 4: xoá `ocr._nho`, đọc lại, thợ giả không bị gọi thêm (đếm lần gọi như `tests/test_tai_lieu.py:329-341`).
  - US2 kịch bản 5: cùng nội dung ở hai loại chỗ, đọc theo cả hai thứ tự.
  - US2 kịch bản 6: đổi chỗ, đổi tên có dấu và không dấu, quét sổ lại.
  - FR-010: không có trong `srv.danh_muc_he_thong()`; luật cấm Hỏi hệ thống khớp `Nhat-ky/muc-luc.db-ocr`; không dòng `tl` nào có đường dẫn dưới `_DAU-NAO`; bộ so cho thấy ngăn kín không được chép.
  - FR-011: cho `ocr.xep` ném lỗi. Bộ lọc cả hai nơi có `- /Luu-tru/_Drive-ban/ocr-nho` và `- /Luu-tru/_Drive-ban/ocr-nho/**`; hồ sơ khác vẫn được chép; lời gửi người điều hành đúng lời thất bại thì đóng của `contracts/truoc-chep.md` mục 2, không có tên tài liệu.
  - Bất biến CHK031: lần lượt cho `mc.sao_luu.ocr_lop`, `ocr.xep`, rồi cả `srv.logerr` ném lỗi. `truoc_chep()` không ném, lần nào cũng trả `bo` có `Luu-tru/_Drive-ban/ocr-nho`.
  - CHK034: chỉ đọc tài liệu thường thì không có tệp `muc-luc.db-ocr`; đọc tài liệu kín thì có.
  - CHK027: ghi rác vào `muc-luc.db-ocr`, đọc tài liệu kín. Có tệp `muc-luc.db-ocr-hong-*`, ngăn kín mới đọc được, không tệp nào bị xoá, bộ so cho thấy tệp `-hong-` không được chép.
  - (analyze C3) Tên chỉ có sau bản sửa (`ocr.NHO_KIN`, `ocr.KIN`, `ocr.xep`, `ocr.co_muc`, `mc.sao_luu.kin_ocr`, `ocr_lop`, `giu_chung`) chỉ được dùng **bên trong thân bài kiểm**. Không dùng ở mức mô-đun, không ở thân lớp. Tệp phải nhập được trên `792ab5e`, để lệnh cổng chạy được.
- [X] T009 [US3] Nhóm B: trong `tests/test_ocr_sao_luu.py`, thêm vào `NghiemThuOcrSaoLuu` phần US3 và CHK006, CHK028 (`quickstart.md` mục 2):
  - US3 kịch bản 1 đến 3: đặt sẵn tệp nhớ kiểu bản gốc. Tên tính bằng `ocr._khoa_nho(đường dẫn, trang)`; ghi `NHO\<khoá[:2]>\<khoá>.json` với `{"chu": ..., "da": ...}` cho tài liệu kho mật, tên bí mật, tài liệu thường, và một khoá ngẫu nhiên không rõ nguồn.
  - US3 kịch bản 4: lệnh chép giả chỉ thấy lệnh `copy` lên nơi nhận.
  - Tệp lạ (sửa theo analyze F1): một tệp tên khác mẫu và một thư mục lạ trong `NHO`. Sau lượt chép:
    - chúng không còn trong `NHO`;
    - chúng nằm ở `KHO\_DAU-NAO\Cho-xoa\ocr-nho-la-*\…` với đúng nội dung cũ, kèm `LY-DO.txt` đúng câu ở `contracts/truoc-chep.md` mục 2;
    - bộ so cho thấy không nơi nào chép chúng, kể cả bộ lọc kiểm toàn bộ dựng như `thu_kho.py:1083-1084`;
    - `bo` rỗng, không có cảnh báo gửi người điều hành;
    - lời ghi "đã dời 2 tệp lạ sang Cho-xoa (không xoá)", không có tên.

    Cho `os.replace` ném lỗi thì lượt đi đường thất bại thì đóng.
  - `NHO` trống: `bo` rỗng, không lời về chữ nhớ, không băm tệp nào.
  - Chưa có sổ: `bo` là cả thư mục nhớ, không tệp nào bị chuyển, lời đúng câu ở `contracts/truoc-chep.md` mục 2 bước 2 (có "Chưa nên bấm Thử khôi phục…"). Tạo sổ rồi chạy lượt nữa thì `bo` rỗng.
  - (analyze C3) Như T008: tên mới chỉ trong thân bài kiểm; tệp phải nhập được trên `792ab5e`.
- [X] T039 [US2] Nhóm B (task mới theo analyze E1): trong `tests/test_ocr_sao_luu.py`, thêm vào `NghiemThuOcrSaoLuu` các bài cho đường **bản chép mang tên mã băm của sổ phiên bản Drive** (`research.md` R15). Phụ thuộc T009, cùng tệp nên làm sau T009 và trước T010.
  - Lưu `KHO\Luu-tru\_Drive-ban\so.json` cũ nếu có. Viết `so.json` mẫu đúng định dạng ở `van-phong/thienkhu/phien_ban.py:13-17`. Trả lại bản cũ khi xong.
  - Chép ảnh mẫu thành `KHO\Luu-tru\_Drive-ban\<2 ký tự>\<SHA-256>.png` và đọc OCR qua đường dẫn đó (như kho tri thức, `chi_muc.py:202`).
  - Khẳng định:
    - (a) phiên bản có một chỗ `o.kho` mang tên giống bí mật (ví dụ `Luu-tru/_Drive/x/Mật khẩu B7.png`) thì chữ ở ngăn kín, không ở ngăn chung;
    - (b) mọi chỗ `o.kho` đều được chép thì chữ ở ngăn chung và đi theo sao lưu;
    - (c) SHA-256 không có trong `so.json` thì chữ ở ngăn kín;
    - (d) sau lượt chép giả, bộ so cho kết quả đúng ở cả cloud lẫn ổ ngoài.
  - Tên mới chỉ trong thân bài kiểm (analyze C3).
- [X] T010 [US1] Nhóm B và điều phối: (nền da37f48 theo điều phối; gộp A = 1d189df, commit kiểm thử = e68baa2; diff --stat da37f48 đúng ba tệp; BC\03-commit-chi-kiem-thu.txt) **commit đầu chỉ chứa kiểm thử**. Chờ T005, T009 và T039.
  - Gộp nhánh nhóm A vào nhánh nhóm B, rồi commit `tests/test_ocr_sao_luu.py` (noreply). Thông điệp nêu "chỉ kiểm thử, chưa sửa mã sản phẩm".
  - Xác nhận `git diff --stat 792ab5e` chỉ có ba tệp: `tests/loc_rclone.py`, `tests/test_loc_rclone.py`, `tests/test_ocr_sao_luu.py`.
  - Ghi mã commit vào `BC\03-commit-chi-kiem-thu.txt`.
- [X] T011 [US1] Nhóm B: **chạy cổng** trên commit T010. (e68baa2, nền da37f48: chỗ hở CÓ THẬT ở cả cloud lẫn ổ ngoài, cho kho mật và tên giống bí mật; đối chứng ĐẠT; xem BC\06-ket-luan-cong.md)
  - `python van-phong/test_server.py ChungMinhChoHo` → `BC\04-cong-ChungMinhChoHo-792ab5e.txt`.
  - `python van-phong/test_server.py test_loc_rclone` → phải ĐẠT, lưu kèm.
  - `python van-phong/test_server.py NghiemThuOcrSaoLuu` → `BC\05-nghiem-thu-truoc-sua.txt`. Chỉ lưu, **không tính vào cổng**.
  - Đọc kết quả theo bảng ở `quickstart.md` mục 1 và ghi kết luận vào `BC\06-ket-luan-cong.md`: chỗ hở có thật, hay không có thật, hay chưa kết luận được. Ghi rõ nơi nhận nào, loại tài liệu nào.
  - Chưa kết luận được (bài đối chứng hỏng, hay có ERROR) thì quay lại T006 hay T007, không sang Phase 4.
- [X] T012 [US1] Nhóm điều phối: (không áp dụng: cổng hỏng, xem BC\06-ket-luan-cong.md) **nhánh FR-015**, chỉ làm khi T011 kết luận chỗ hở **không** có thật.
  - Bỏ lớp `NghiemThuOcrSaoLuu` khỏi `tests/test_ocr_sao_luu.py` (gồm cả bài của T008, T009, T039), giữ lớp `ChungMinhChoHo`. Commit cục bộ (noreply).
  - Ghi lý do vào `BC\06-ket-luan-cong.md`.
  - **Không** tự ghi `PROGRESS.md` hay `TASKS.md`: việc đó để T030, T031 (analyze F3).
  - Đánh dấu "không áp dụng: nhánh FR-015, xem BC\06-ket-luan-cong.md" cho: T013 đến T022, T025, T026, T028, T029, T040, T041.
  - Vẫn làm: T027 (nhóm G); T030, T031 (ghi theo nhánh FR-015, chờ task này thay vì T026); T032 (chỉ gộp nhóm G và F); rồi Phase 9 (T033 đến T038). T024 vẫn chạy trên commit cuối.
  - Nếu T011 kết luận chỗ hở **có** thật: đánh dấu task này xong, ghi "không áp dụng: cổng hỏng, xem BC\06-ket-luan-cong.md".

**Checkpoint**: cổng có kết luận. Chỗ hở có thật thì Phase 4 và 5 chạy song song theo nhóm.

---

## Phase 4: User Story 2 (P2): chữ đọc từ nay về sau của tài liệu không được chép không đi theo sao lưu

**Goal**: phân loại lúc ghi, hai ngăn chữ nhớ, luật bỏ theo lượt của phòng Sao Lưu (FR-005 đến FR-011).

**Independent Test**:
- `python van-phong/test_server.py test_ocr_nho test_sao_luu_truoc test_sao_luu_ocr` ĐẠT.
- Sau khi gộp C, D, E thì các bài US2, FR-010, FR-011 của `NghiemThuOcrSaoLuu` ĐẠT.

Ba nhóm song song, mỗi nhóm một worktree, tệp rời nhau:
- **C**: `van-phong/thienkhu/ocr.py`, `tests/test_ocr_nho.py`.
- **D**: `van-phong/thienkhu/may_chu/sao_luu.py`, `van-phong/thienkhu/may_chu/tai_lieu.py`, `tests/test_sao_luu_ocr.py` (tệp kiểm riêng của nhóm D, mới theo analyze E2).
- **E**: `van-phong/thienkhu/phong/thu_kho.py` (chỉ `_chay_luot`), `tests/test_sao_luu_truoc.py`.

Tất cả chờ T011 kết luận chỗ hở có thật.

### Nhóm C: hai ngăn trong `ocr.py`

- [X] T013 [P] [US2] Nhóm C: viết `tests/test_ocr_nho.py` (tệp mới, tên lớp riêng ví dụ `OcrHaiNgan`). Dùng thợ OCR giả, `NHO` và `NHO_KIN` trong thư mục tạm, `KIN` giả theo đường dẫn. Kiểm theo `contracts/ocr-nho.md`:
  - **Bất biến 1**: sau `doc_kem(p)` với `KIN(p)` đúng, không tệp nào trong `NHO` chứa chữ vừa đọc.
  - **Bất biến 3**: `NHO is None` thì không tạo tệp nào.
  - **Bất biến 4**: chưa có chữ kín thì tệp `NHO_KIN` không tồn tại.
  - **Bất biến 5**: tệp kín hỏng thì có tệp `…-hong-…` và một tệp kín mới đọc được, không tệp nào bị xoá.
  - `KIN is None` thì như bản gốc; `KIN` ném lỗi thì coi là kín.
  - Thứ tự tìm: bộ nhớ, rồi kín, rồi chung.
  - Đọc tài liệu kín khi chữ đang ở chung: chuyển sang kín, rồi xoá ở chung.
  - Đọc tài liệu thường khi chữ đang ở kín: dùng, không ghi gì.
  - `NHO_KIN is None` thì chữ kín chỉ ở bộ nhớ, không ghi chung.
  - `database is locked` lúc đọc thì coi như chưa nhớ.
  - Cùng giá trị trả về và cùng số lần gọi thợ như bản gốc (FR-018).
  - Nếu tiện (analyze E3): ca chữ rỗng; ca ghi ngăn kín lỗi lúc đọc thì chữ chỉ ở bộ nhớ, không ghi chung.
  - (analyze C3) Tên mới chỉ trong thân bài kiểm, để `test_server.py` vẫn nhập được tệp trên bản chưa sửa.

  Các bài phải hỏng trước T014.
- [X] T014 [US2] Nhóm C: sửa `van-phong/thienkhu/ocr.py` theo `contracts/ocr-nho.md` và `data-model.md` mục 2 và 6. Phụ thuộc T013.
  - Thêm `NHO_KIN = None`, `KIN = None` và một khoá luồng riêng cho đĩa (khác `_khoa`).
  - Ngăn kín: SQLite, bảng `nho(khoa TEXT PRIMARY KEY, chu TEXT NOT NULL, da INTEGER NOT NULL)`, chỉ gọi bằng tham số `?`, không dùng WAL.
  - Chỉ tạo tệp khi có chữ kín cần ghi; đọc lúc tệp chưa có thì coi như rỗng, **không** gọi `sqlite3.connect` lên tệp chưa có.
  - Tệp hỏng (`sqlite3.DatabaseError` mà không phải "database is locked"): đổi tên tệp và `-journal` đi kèm thành `<NHO_KIN>-hong-<NămThángNgày-GiờPhútGiây>`, không xoá.
  - Sửa `_nho_doc`, `_nho_ghi`, `doc_kem` theo luật "Hàm giữ nguyên chữ ký và kết quả" của hợp đồng. Không đổi `_doc`, `_khoa_nho`, `TRANG_PDF`, `GIO_*`, cách gọi thợ (FR-018).
  - Chạy `python van-phong/test_server.py test_ocr_nho test_tai_lieu` → ĐẠT. Commit cục bộ (noreply).

### Nhóm D: lắp ráp máy chủ

- [X] T040 [P] [US2] Nhóm D (task mới theo analyze E2): viết `tests/test_sao_luu_ocr.py` (tệp mới, `from khung import *`, tên lớp riêng ví dụ `SaoLuuOcrMayChu`), phần `kin_ocr` theo `data-model.md` mục 3. Làm **trước** T015; các bài phải hỏng trước T015.
  - Tệp trong kho:
    - tài liệu thường thì `False`;
    - `Luu-tru/Mat/...` thì `True`;
    - tên giống bí mật có dấu, không dấu, và ở tên thư mục thì `True`.
  - Khác hoa thường giữa đường dẫn và `KHO` vẫn tính là trong kho.
  - Khác ổ đĩa (ví dụ đổi chữ ổ đĩa của `KHO`) là ngoài kho: tên thường `False`, tên bí mật `True`.
  - Thay `os.path.relpath` bằng hàm ném lỗi thì `True`.
  - Bản chép `Luu-tru/_Drive-ban/<2>/<SHA-256>.png`, với `so.json` mẫu (lưu và trả lại bản cũ):
    - có phiên bản và mọi `o.kho` được chép thì `False`;
    - một `o.kho` tên bí mật thì `True`;
    - không có trong sổ thì `True`;
    - `phien_ban.doc` ném lỗi thì `True`.
  - (analyze C3) `mc.sao_luu.kin_ocr` chỉ gọi trong thân bài kiểm, để tệp nhập được trên bản chưa sửa.
- [X] T015 [US2] Nhóm D: trong `van-phong/thienkhu/may_chu/sao_luu.py`, thêm `kin_ocr(duong)` ngay sau `khong_vao_anh` (dòng 103-107), đúng `data-model.md` mục 3. Phụ thuộc T040.
  - so `os.path.normcase(os.path.abspath(p))` với `os.path.normcase(os.path.abspath(KHO))` bằng `os.path.commonpath`; khác ổ đĩa là ngoài kho;
  - trong kho, không phải bản chép: `khong_vao_anh(rel, '')`;
  - bản chép `Luu-tru/_Drive-ban/<2>/<SHA-256><đuôi>`: tra `phien_ban.doc(KHO)`. Thường khi có ít nhất một phiên bản mang SHA-256 đó **và** mọi `o[].kho` của các phiên bản ấy qua `khong_vao_anh` đều sai. Còn lại kín;
  - ngoài kho: `khong_vao_anh(đường dẫn tuyệt đối)`;
  - trong kho mà không tính được đường dẫn tương đối, hay có lỗi: `True`.

  Không đụng dòng nào ngoài phần thêm.
- [X] T016 [US2] Nhóm D: trong `van-phong/thienkhu/may_chu/tai_lieu.py`, ngay sau dòng 13 (`_ocr.NHO = ...`), thêm `_ocr.NHO_KIN = TL_DB + '-ocr'` và `_ocr.KIN = lambda p: mc.sao_luu.kin_ocr(p)`. Phụ thuộc T015. Không sửa dòng nào khác.

### Nhóm E: luật bỏ theo lượt của phòng Sao Lưu

- [X] T017 [P] [US2] Nhóm E: viết `tests/test_sao_luu_truoc.py` (tệp mới, tên lớp riêng ví dụ `TruocLuotChep`; dùng lệnh chép giả kiểu `tests/test_sao_luu.py:143-215`). Kiểm `contracts/truoc-chep.md` mục 1:
  - `truoc()` trả chuỗi thì như bản gốc.
  - Trả `(chuỗi, ['a/b', 'c/d.json'])`:
    - bộ lọc **mọi** nơi nhận có `- /a/b`, `- /a/b/**`, `- /c/d.json`, `- /c/d.json/**`, đứng trước dòng đầu của `loc`;
    - người điều hành nhận "Lượt này không chép 2 mục theo bước trước lượt chép: <chuỗi>", chuỗi đầy đủ;
    - trường `truoc` của sổ lượt bị cắt 200 ký tự.
  - Phần tử rỗng, có `:`, bắt đầu bằng `/` hay `\`, hay có **một đoạn** đường dẫn đúng bằng `..` (ví dụ `x/../y`, `..\y`) bị bỏ qua và `bao_loi` được gọi. Phần tử chỉ có chuỗi con `..` trong tên (ví dụ `a..b/c`) vẫn được nhận và có hai luật bỏ (analyze C1).
  - Tên mới chỉ trong thân bài kiểm (analyze C3).
  - `truoc()` ném lỗi thì như bản gốc.
  - Lượt vẫn đạt theo mã thoát.

  Các bài phải hỏng trước T018.
- [X] T018 [US2] Nhóm E: sửa **chỉ** hàm `ThuKho._chay_luot` trong `van-phong/thienkhu/phong/thu_kho.py` (trên nền `da37f48`: dòng 999-1058) theo `contracts/truoc-chep.md` mục 1. Phụ thuộc T017.
  - Nhận `truoc()` trả chuỗi hay `(chuỗi, danh sách)`.
  - Kiểm từng đường dẫn; thêm hai luật `'- /' + thoat(p)` và `'- /' + thoat(p) + '/**'` vào trước `loc` cho mọi nơi nhận.
  - Thêm mục vào `canh` và `res`.
  - **Không** sửa `thu_khoi_phuc` và mọi hàm sau nó (từ dòng 1060 trên `da37f48`), không sửa hàm nào khác ngoài `_chay_luot`.
  - Chạy `python van-phong/test_server.py test_sao_luu_truoc test_sao_luu` → ĐẠT. Commit cục bộ (noreply).

**Checkpoint**: C, D, E xong phần US2. Gộp và kiểm tích hợp ở Phase 7.

---

## Phase 5: User Story 3 (P3): chữ đã nhớ từ trước bản sửa không còn đi theo sao lưu

**Goal**: bước xếp trước mỗi lượt chép (FR-009, FR-012, CHK006, CHK028, CHK031).

**Independent Test**: các bài US3, tệp lạ, chưa có gì để xếp, chưa có sổ và bất biến CHK031 của `NghiemThuOcrSaoLuu` ĐẠT sau khi gộp.

Nhóm C và D làm tiếp trong worktree của mình, song song với nhau.

- [X] T019 [P] [US3] Nhóm C: thêm vào `tests/test_ocr_nho.py` các bài cho `co_muc()` và `xep(giu_chung, noi_la=None)` theo `contracts/ocr-nho.md` mục "Hàm mới" và bất biến 2. Phụ thuộc T014.
  - **Tệp nhớ** là `<2 ký tự>\<khoá>.json` hay `.json.tam` đúng mẫu `^[0-9a-f]{64}-\d+-[0-9a-f]{8}\.json(\.tam)?$`, và 2 ký tự thư mục trùng 2 ký tự đầu khoá (tên thư mục so không phân biệt hoa thường).
  - Khoá không được giữ: tệp đọc được thì chuyển sang kín rồi xoá ở chung; tệp hỏng hay `.tam` thì xoá.
  - **Tệp lạ** (ở gốc `NHO`, thư mục con khác tên, tên khác mẫu) nằm trong `la`, không bị đọc nội dung, chuyển sang kín hay xoá; thư mục lạ là một mục.
    - `noi_la=None`: tệp lạ để nguyên.
    - Có `noi_la` (analyze F1): mỗi tệp lạ, và thư mục lạ cả thư mục, được dời sang `noi_la/<đường dẫn tương đối trong NHO>` với đúng nội dung. `NHO` không còn tệp lạ. `noi_la` chỉ được tạo khi có tệp lạ.
    - Không ghi đè ở đích (analyze lần 2, C6): đích đã có tệp cùng tên thì `FileExistsError`, tệp ở đích giữ nguyên, tệp lạ chưa dời vẫn ở `NHO`.
    - Dời dở dang (C5): tệp đã dời ở lại `noi_la`, không dời ngược.
  - Kết quả trả về `{'giu', 'chuyen', 'xoa_hong', 'la', 'da_doi'}`.
  - `xep` ném lỗi khi:
    - không ghi được ngăn kín;
    - không xoá được tệp phải bỏ;
    - `NHO_KIN is None` mà có tệp phải chuyển;
    - có `noi_la` mà dời một tệp lạ không được.

    Khi đó tệp chung chưa ghi kín được thì **không bị xoá**.
  - Tên mới chỉ trong thân bài kiểm (analyze C3).
  - `NHO` trống hay chưa có thì trả số 0, `la` rỗng.
  - `co_muc()` đúng khi `NHO` có ít nhất một mục, kể cả tệp lạ.
- [ ] T020 [US3] Nhóm C: thêm `co_muc()` và `xep(giu_chung, noi_la=None)` vào `van-phong/thienkhu/ocr.py`. Phụ thuộc T019.
  - Dùng chung khoá luồng đĩa của T014. Không theo lối tắt. Không ghi nhật ký có đường dẫn tài liệu.
  - Dời tệp lạ bằng `os.replace`, tạo thư mục cha khi cần. `ocr.py` không biết gì về `Cho-xoa`: chỗ đến do máy chủ đưa vào.
  - Kiểm đích trước mỗi lần dời: đã có thì ném `FileExistsError`, vì `os.replace` trên Windows ghi đè tệp không báo. Lỗi giữa chừng thì không dời ngược (analyze lần 2: C5, C6). `xep` không ghi tệp nào khác vào `noi_la`.
  - Chạy `python van-phong/test_server.py test_ocr_nho` → ĐẠT. Commit cục bộ (noreply).
- [X] T041 [P] [US3] Nhóm D (task mới theo analyze E2): thêm vào `tests/test_sao_luu_ocr.py` các bài cho `ocr_lop`, `giu_chung`, `truoc_chep`. Làm **trước** T021, T022; các bài phải hỏng trước khi sửa. Phụ thuộc T040 (cùng tệp).
  - Dùng sổ mục lục tạm (`tai_lieu.mo` trên một tệp tạm, đặt qua `dat('LOG_DIR', …)` hay tham số nếu hàm nhận) và `so.json` mẫu.
  - Thay `ocr.NHO`, `ocr.co_muc`, `ocr.xep` bằng bản giả **trong thân bài**, để nhóm D tự kiểm được mà không cần mã của nhóm C.
  - `ocr_lop`:
    - chỉ lấy `.pdf` và `ocr.DUOI_ANH`, cỡ không quá `ocr.TOI_DA_ANH`;
    - giá trị theo `khong_vao_anh`;
    - mở sổ chỉ đọc (không tạo sổ khi chưa có);
    - băm lại chỉ khi `(duong, mtime, size)` đổi;
    - sổ đọc không được thì ném lỗi.
  - `giu_chung`: rỗng là sai; có một giá trị sai là sai; mọi giá trị đúng là đúng.
  - `truoc_chep`, theo đủ bảng ở `data-model.md` mục 5:
    - không có gì để xếp;
    - chưa có sổ (lời đúng câu, có "Chưa nên bấm Thử khôi phục…");
    - xếp xong có tệp lạ: `ocr.xep` được gọi với `noi_la` dưới `KHO\_DAU-NAO\Cho-xoa\ocr-nho-la-`, có `LY-DO.txt` đúng câu, `bo` rỗng, lời "đã dời … tệp lạ sang Cho-xoa (không xoá)";
    - mọi lỗi: `bo == ['Luu-tru/_Drive-ban/ocr-nho']`, lời thất bại thì đóng đúng từng chữ;
    - bất biến CHK031: cho `ocr_lop`, `ocr.xep`, rồi `logerr` ném lỗi, hàm không ném lần nào;
    - lời không có tên tài liệu hay tên tệp lạ;
    - `bo` chỉ là rỗng hay đúng đường dẫn cố định.
  - Bổ sung theo analyze lần 2 (`contracts/truoc-chep.md` mục 2, phần "Khi thư mục `noi_la` đã được tạo"):
    - **C5, dời dở dang**: `ocr.xep` giả tạo `noi_la`, đặt một tệp vào đó rồi ném lỗi.
      - `truoc_chep` không ném;
      - `bo == ['Luu-tru/_Drive-ban/ocr-nho']`;
      - lời là lời thất bại thì đóng;
      - `noi_la` có tệp lý do với câu khi xong cộng câu "gặp lỗi giữa chừng";
      - tệp đã đặt vẫn còn nguyên.
    - **C6, trùng tên**: `ocr.xep` giả tạo `noi_la` và đặt sẵn một tệp `LY-DO.txt` (giả làm tệp lạ đã dời) với nội dung riêng, trả `da_doi = 1`.
      - Tệp `LY-DO.txt` đó giữ nguyên nội dung;
      - tệp lý do của máy chủ là `LY-DO-2.txt`;
      - có thêm `LY-DO-2.txt` thì dùng `LY-DO-3.txt`.
    - **E4, nhật ký**: thay `emit` (và `notify`) bằng bản ghi lại lời gọi.
      - Có tệp được dời: `emit` được gọi đúng một lần với loại `'backup'`, có số tệp và tên thư mục `ocr-nho-la-*`, không có tên tệp lạ, `notify` không được gọi;
      - dời dở dang: có đúng một dòng `emit` với câu "dời dở dang";
      - không có tệp lạ: không có dòng `emit` nào về chữ nhớ.
- [X] T021 [US3] Nhóm D: thêm `ocr_lop()` và `giu_chung(lop, khoa)` vào `van-phong/thienkhu/may_chu/sao_luu.py`, theo `data-model.md` mục 4 và `contracts/truoc-chep.md` mục 4. Phụ thuộc T015 và T041.
  - Sổ mục lục: mở `os.path.join(LOG_DIR, 'muc-luc.db')` **chỉ đọc** (`file:...?mode=ro`, `uri=True`). Lấy `duong, khu` của các dòng có đuôi `.pdf` hay trong `ocr.DUOI_ANH`, cỡ không quá `ocr.TOI_DA_ANH`, tệp còn trên đĩa. SHA-256 nhớ trong bộ nhớ theo `(duong, mtime, size)`. Giá trị là `not khong_vao_anh(duong, khu)`.
  - Sổ phiên bản: `phien_ban.doc(KHO)`, mỗi `ban.sha` với mỗi `o.kho` cho `not khong_vao_anh(o['kho'])`.
  - Không đọc được sổ mục lục thì ném lỗi.
  - `giu_chung` đúng khi và chỉ khi `lop.get(khoa[:64])` không rỗng và mọi giá trị đều đúng.
  - Không ghi gì ra đĩa.
- [X] T022 [US3] Nhóm D: viết lại `truoc_chep()` trong `van-phong/thienkhu/may_chu/sao_luu.py` để trả `(chu, bo)` đúng `contracts/truoc-chep.md` mục 2 và `data-model.md` mục 5. Phụ thuộc T021 và T041, theo API `ocr.co_muc`/`ocr.xep(giu_chung, noi_la)` của hợp đồng.
  - Thứ tự (sửa theo analyze F1):
    1. `ocr.NHO is None` hay `not ocr.co_muc()`: bỏ qua.
    2. Chưa có `muc-luc.db`: `bo = ['Luu-tru/_Drive-ban/ocr-nho']`, lời đúng từng chữ: "Chưa có sổ mục lục nên chưa xếp được chữ nhớ OCR; lượt này không chép thư mục chữ nhớ OCR. Máy chủ tự xếp ở lượt sau khi sổ đã có. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này."
    3. Còn lại:
       - `ocr_lop()`;
       - `noi_la = os.path.join(KHO, '_DAU-NAO', 'Cho-xoa', 'ocr-nho-la-' + time.strftime('%Y%m%d-%H%M%S'))`;
       - `kq = ocr.xep(lambda k: giu_chung(lop, k), noi_la)`;
       - khi `os.path.isdir(noi_la)`: làm phần "Khi thư mục `noi_la` đã được tạo" ở dưới;
       - `bo` rỗng;
       - lời "đã xếp chữ nhớ OCR (giữ x, chuyển y sang chỗ không chép)", thêm "; đã dời z tệp lạ sang Cho-xoa (không xoá)" và "; xoá t tệp nhớ hỏng" khi có.
       - `bo` không bao giờ có đường dẫn tệp lạ.
  - **Khi thư mục `noi_la` đã được tạo** (analyze lần 2: C5, C6, E4; `contracts/truoc-chep.md` mục 2). Xét bằng `os.path.isdir(noi_la)` sau khi `ocr.xep` trả về **hay ném lỗi**:
    - **Tệp lý do** (C5, C6): luôn ghi, dù xong hay dở dang.
      - Tên `LY-DO.txt`; đã có thì `LY-DO-2.txt`, `LY-DO-3.txt`…, tên đầu tiên còn trống.
      - Mở chế độ chỉ tạo `'x'`, không bao giờ ghi đè hay sửa tệp lạ nào.
      - Câu khi xong: "Tệp lạ trong thư mục chữ nhớ OCR (Luu-tru\_Drive-ban\ocr-nho), không do máy chủ ghi. Dời ra để không đi theo bản sao lưu; không xoá."
      - Khi dở dang thêm: " Lượt dời này gặp lỗi giữa chừng (xem server.log): các tệp còn lại vẫn ở thư mục chữ nhớ OCR, lượt sau máy chủ dời tiếp."
    - **Một dòng nhật ký sự kiện** (E4), bằng `emit('backup', …)` (`may_chu/nen.py:343`). **Không** gọi `notify`, không thêm vào `bo`.
      - Khi xong: "Phòng Sao Lưu: đã dời <da_doi> tệp lạ khỏi thư mục chữ nhớ OCR sang _DAU-NAO\Cho-xoa\<tên thư mục noi_la> (không xoá, xem tệp lý do trong đó)".
      - Khi dở dang: "Phòng Sao Lưu: dời dở dang tệp lạ khỏi thư mục chữ nhớ OCR sang _DAU-NAO\Cho-xoa\<tên thư mục noi_la> rồi gặp lỗi (không xoá, xem tệp lý do trong đó và server.log)".
      - Không ghi tên tệp lạ.
    - Ghi tệp lý do hay nhật ký hỏng: ở đường xong thì đi đường lỗi dưới đây; ở đường lỗi thì bỏ qua (khối bắt lỗi riêng, `logerr()`).
  - Mọi lỗi trong phần xếp, kể cả dời tệp lạ không được hay ghi tệp lý do không được: nếu `noi_la` đã được tạo thì làm phần trên trước (trong khối bắt lỗi riêng); rồi `bo = ['Luu-tru/_Drive-ban/ocr-nho']` và lời đúng từng chữ: "Chưa xếp được chữ nhớ OCR (xem server.log) nên lượt này không chép thư mục chữ nhớ OCR; các hồ sơ khác vẫn chép. Máy chủ tự thử lại ở lượt sau. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.". `logerr()` gọi trong khối bắt lỗi riêng.
  - Phần chụp sổ giữ như bản gốc, lỗi thì "chưa chụp được sổ mục lục, xem server.log".
  - Hàm **không bao giờ ném lỗi** (bất biến CHK031). Lời không có tên tài liệu hay tên tệp lạ.
  - Không sửa `khong_vao_anh`, `THU_KHO = ThuKho(...)` hay dòng nào khác.
  - Commit cục bộ (noreply).

**Checkpoint**: C và D xong cả US2 lẫn US3.

---

## Phase 6: User Story 4 (P4), nhóm H: chạy thật bộ kiểm PDF scan trong venv riêng (chỉ ghi nhận)

**Goal**: số liệu thật cho `test_doc_mot_phan`, `test_tai_lieu`, `test_khoi_phuc` với `pypdf==7.1.0` (FR-027, `research.md` R10).

**Independent Test**: có số bài chạy, đạt, hỏng, bỏ qua của ba bộ kèm đầu ra, hoặc dòng CHƯA XÁC MINH kèm lý do.

Không sửa tệp nào của repo.

- [X] T023 [P] [US4] Nhóm H: dựng `python -m venv <thư mục tạm của worker>\venv-b7` (ngoài repo). Chạy `<venv>\Scripts\python.exe -m pip install pypdf==7.1.0`, chỉ cài vào venv.
  - Cài bị chặn hay không ra mạng được: ghi `CHƯA XÁC MINH` kèm thông báo lỗi vào `BC\10-venv-pypdf.md`, không tìm đường khác, bỏ T024.
  - Cài được: ghi `<venv>\Scripts\python.exe --version` và `pip show pypdf`. Từ gốc worktree đặt trên `792ab5e` chạy `<venv>\Scripts\python.exe van-phong/test_server.py test_doc_mot_phan test_tai_lieu test_khoi_phuc` (bước so, nên làm). Ghi số bài chạy, đạt, hỏng, bỏ qua của từng bộ kèm đầu ra.
  - Bài hỏng chỉ ghi nhận.
  - Có thể bắt đầu ngay sau T001.
- [ ] T024 [US4] Nhóm H: trên **commit cuối** (sau T036) chạy lại đúng lệnh của T023 bằng Python của venv.
  - Ghi số liệu vào `BC\10-venv-pypdf.md`, ghi rõ Python 3.13 của máy này khác Python 3.12.10 của Host.
  - Bài hỏng chỉ ghi nhận, không sửa, trừ khi đúng là chỗ hở của FR-005 đến FR-009.
  - Xác nhận `git status --short` không có tệp nào của venv.

---

## Phase 7: Gộp và nghiệm thu tích hợp

**Purpose**: gộp C, D, E lên nhánh có commit kiểm thử, để `NghiemThuOcrSaoLuu` và `ChungMinhChoHo` ĐẠT.

- [ ] T025 Nhóm điều phối: gộp các commit của nhóm C (T014, T020), D (T016, T022, kèm `tests/test_sao_luu_ocr.py` của T040, T041) và E (T018) vào `de-xuat/ocr-nho-sao-luu`, nơi đã có commit T010. D và E gộp cùng lượt. Có xung đột thì dừng, báo, không tự sửa mã của nhóm khác. Phụ thuộc T010, T018, T020, T022.
- [ ] T026 Nhóm điều phối hay nhóm B: chạy `python van-phong/test_server.py test_loc_rclone test_ocr_sao_luu test_ocr_nho test_sao_luu_truoc test_sao_luu_ocr`.
  - Mọi bài phải ĐẠT, cả hai lớp `ChungMinhChoHo` và `NghiemThuOcrSaoLuu`. Lưu đầu ra vào `BC\07-sau-sua.txt`.
  - Bài hỏng thì gửi lại đúng nhóm sở hữu tệp đó sửa, rồi chạy lại.

---

## Phase 8: Bằng chứng cần rclone thật (FR-028) và tài liệu (FR-023, FR-020)

**Purpose**: mẫu cho bài rclone thật (nhóm G) và tài liệu, sổ (nhóm F). Mỗi task một tệp, song song được.

- [X] T027 [P] Nhóm G: trong `tests/test_sao_luu_that.py` **chỉ thêm đường dẫn mẫu** vào hai bảng (FR-028a), không đổi logic kiểm. Có thể làm ngay sau T001.
  - Thêm vào `NGHIEP_VU` một tệp nhớ của tài liệu thường: `'Luu-tru/_Drive-ban/ocr-nho/ab/' + 'ab' + '0' * 62 + '-3-0a1b2c3d.json'`.
  - Thêm vào `TAI_TAO` (nhóm "không chép", cạnh `'_DAU-NAO/Nhat-ky/muc-luc.db'`) hai mục `'_DAU-NAO/Nhat-ky/muc-luc.db-ocr'` và `'_DAU-NAO/Nhat-ky/muc-luc.db-ocr-hong-20261123-000000'`.
  - Chạy `python van-phong/test_server.py test_loc_rclone`: bài đối chiếu bảng phân loại tự gồm mẫu mới, phải ĐẠT.
  - Chạy `python van-phong/test_server.py test_sao_luu_that`: bị bỏ qua vì không có rclone. Ghi `CHƯA XÁC MINH: máy không có rclone` vào `BC\08-fr028.md`.
  - Commit cục bộ (noreply).
- [ ] T028 [P] Nhóm F: sửa `docs/PHUC-HOI-HOST.md` (FR-023, CHK030). Phụ thuộc T026.
  - Bảng phân loại loại A: thêm dòng `Luu-tru\_Drive-ban\ocr-nho`, chữ nhớ OCR của tài liệu thường. Ghi mặc định FR-007; câu 5 của Clarifications CHỜ ANH CƯỜNG QUYẾT; tệp lạ (không do máy chủ ghi) được máy chủ dời sang `_DAU-NAO\Cho-xoa\ocr-nho-la-<lúc>` kèm `LY-DO.txt`, không chép, không xoá (analyze F1); số tệp và cỡ trên Host CHƯA XÁC MINH.
  - Loại B: thêm dòng `_DAU-NAO\Nhat-ky\muc-luc.db-ocr` (và tệp `-hong-`): chữ OCR của tài liệu kho mật, tên giống bí mật, không rõ nguồn. Không nơi nào chép; dựng lại bằng OCR lại.
  - Thêm một câu cạnh dòng 38: dựng lại máy chủ từ bản sao lưu thì ngăn kín không còn; máy tự OCR lại tài liệu kho mật hay tên giống bí mật khi sổ đọc tới, chừng 15 giây một trang.
  - Mục "Đã chứng minh": ghi diễn tập với ngăn kín CHƯA XÁC MINH vì không có rclone.
  - Commit cục bộ (noreply).
- [ ] T029 [P] Nhóm F: sửa gọn `docs/KIEN-TRUC.md`. Phụ thuộc T026.
  - Đoạn "Đọc ảnh chụp và bản scan" (dòng 233-234): thêm một câu về hai ngăn (`ocr-nho` cho tài liệu được chép; `Nhat-ky\muc-luc.db-ocr` cho tài liệu không được chép, không nơi nào chép).
  - Bảng mục 11 "Trạng thái nằm ở đâu": thêm một dòng cho ngăn kín.
  - Không sửa chỗ nào khác (nhánh `de-xuat/toan-ven-tich-hop` cũng sửa tệp này).
  - Commit cục bộ (noreply).
- [ ] T030 [P] Nhóm F: thêm **đúng một** dòng B7 vào `PROGRESS.md`: đã làm gì, bằng chứng ở BC, Host CHƯA XÁC MINH. Đi nhánh FR-015 thì dòng ghi "chỗ hở không có thật, không sửa mã sản phẩm".
  - **Không** chuyển dòng cũ sang `docs/tien-do/`, không sửa `docs/tien-do/2026-11.md` (analyze F2, điều phối quyết; đề bài mục 3 đòi giữ gọn).
  - Ghi nhận cho anh Cường trong BC: `PROGRESS.md` đang 77 dòng, vượt mức chừng 30 dòng của CLAUDE.md; việc này có từ trước B7.
  - Phụ thuộc T026 (hay T012 khi đi nhánh FR-015). Commit cục bộ (noreply).
- [ ] T031 [P] Nhóm F: sửa gọn `TASKS.md`, chỉ một dòng: B7 xong phần mã trên nhánh, chờ anh Cường duyệt và triển khai. Nhánh FR-015 thì ghi "B7: chỗ hở không có thật, chỉ có bài chứng minh". Phụ thuộc T026 (hay T012 khi đi nhánh FR-015). Commit cục bộ (noreply).
- [ ] T032 Nhóm điều phối: gộp commit của nhóm G (T027) và F (T028 đến T031) vào `de-xuat/ocr-nho-sao-luu`. Chạy lại `python van-phong/test_server.py test_loc_rclone test_ocr_sao_luu` → ĐẠT. Phụ thuộc T027 đến T031.
  - Đi nhánh FR-015 (analyze F3): chỉ gộp G (T027) và F (T030, T031), vì T028, T029 không áp dụng. Phụ thuộc T027, T030, T031.

---

## Phase 9: Kiểm chung, an ninh, bằng chứng và commit cuối (nhóm I)

**Purpose**: đủ bằng chứng của đề bài mục 6 và FR-024 đến FR-028.

- [ ] T033 Nhóm I: chạy `python van-phong/src/build.py`, rồi `python van-phong/src/build.py --check` (phải khớp), rồi `python van-phong/test_server.py` (mã thoát 0).
  - Lưu đầu ra vào `BC\09-kiem-chung.txt`, ghi số bài chạy, đạt, bỏ qua và lý do bỏ qua. Dự kiến bỏ qua: `test_sao_luu_that` (không có rclone), 6 bài của `test_doc_mot_phan` (không có pypdf).
  - `index.html` không được đổi. Phụ thuộc T032.
- [ ] T034 Nhóm I: kiểm giới hạn bằng git, lưu vào `BC\09-kiem-chung.txt`:
  - `git diff 792ab5e -- van-phong/thienkhu/may_chu/nen.py` rỗng (FR-016);
  - `git diff -U0 792ab5e -- van-phong/thienkhu/phong/thu_kho.py` chỉ có khúc trong `_chay_luot` (FR-019);
  - `git diff --stat 792ab5e -- cong-cu van-phong/thienkhu/tai_lieu.py van-phong/thienkhu/mien.py van-phong/src van-phong/index.html` rỗng;
  - `git diff --stat 792ab5e` chỉ có các tệp của `plan.md` mục "Source Code".
- [ ] T035 Nhóm I: FR-028b.
  - Chạy `python cong-cu/dien-tap-phuc-hoi.py` trên dữ liệu mẫu, thư mục riêng, **không** trỏ vào kho thật. Nó dừng vì không có rclone (`cong-cu/dien-tap-phuc-hoi.py:525-527`).
  - Ghi đầu ra và `CHƯA XÁC MINH: không có rclone; không cài rclone` vào `BC\08-fr028.md`, nêu là điều kiện còn thiếu trước khi gộp.
- [ ] T036 Nhóm I: rà an ninh theo `docs/ky-nang-dev/security-review/SKILL.md`. Ghi đạt hay không từng mục ở `quickstart.md` mục 6 kèm tệp:dòng vào `BC\11-ra-an-ninh.md`. Các mục: dữ liệu nhạy cảm, bí mật, đầu vào là đường dẫn, SQL tham số `?`, nhật ký và lời báo, đồng thời, thất bại thì đóng.
  - Có mục không đạt thì gửi lại nhóm sở hữu tệp, rồi chạy lại T033.
  - Đạt hết thì tạo **commit cuối** trên `de-xuat/ocr-nho-sao-luu` nếu còn thay đổi chưa commit (noreply). Không push, không PR. Ghi mã commit cuối vào `BC\12-commit-cuoi.txt`.
- [ ] T037 Nhóm I: soạn `BC\13-bao-cao.md` theo Quy tắc 8.
  - Mức chứng cứ theo Quy tắc 2: ĐÃ KIỂM THỬ trên dữ liệu mẫu; không gì là ĐÃ TRIỂN KHAI.
  - Danh sách "kiểm trên Host trước khi triển khai" ở `quickstart.md` mục 7, đủ 7 mục, đều CHƯA XÁC MINH.
  - Các mục CHỜ ANH QUYẾT: câu 5 của Clarifications; dọn bản tệp nhớ cũ trên nơi nhận (FR-014); các ghi nhận ngoài phạm vi của spec và `research.md` R14.
  - Kết quả T024.
  - Ghi nhận (analyze E3): SC-007 không có phép đo riêng. Báo cáo nêu như cam kết, kèm căn cứ: lệnh chép trong mọi bài kiểm đều giả; `git status --short` sạch; venv của T023 nằm ngoài repo; không có lệnh `pip install` nào vào Python của máy.
  - Ghi nhận (analyze F2): `PROGRESS.md` 77 dòng, chưa dọn theo mức chừng 30 dòng; việc có từ trước B7, chờ anh Cường.
  - Phụ thuộc T024, T033 đến T036.
- [ ] T038 Nhóm điều phối: xác nhận `git status --short` sạch trên nhánh `de-xuat/ocr-nho-sao-luu`. Mọi ô của `tasks.md` đã đánh dấu (ô không áp dụng có ghi lý do). Chuyển sang review Fable 5.2 và `/speckit-converge`. Không push, không PR.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: không chờ gì.
- **Phase 2 (nhóm A)**: chờ T001. Chặn việc **chạy** Phase 3; bài của Phase 3 viết song song được theo `contracts/loc-rclone.md`.
- **Phase 3 (US1, nhóm B, cổng)**: chờ T003 để chạy. Trong nhóm B làm theo thứ tự T006, T007, T008, T009, T039. T010 chờ T005, T009 và T039; T011 chờ T010. **Cổng ở T011 chặn Phase 4 và 5.**
- **Phase 4 (US2) và Phase 5 (US3)**: chờ T011 kết luận chỗ hở có thật. Nhóm C, D, E song song; trong mỗi nhóm làm lần lượt.
  - C: T013 → T014 → T019 → T020.
  - D: T040 → T015 → T016 → T041 → T021 → T022.
  - E: T017 → T018.
  - Đi nhánh FR-015 thì các task này không áp dụng (xem T012).
- **Phase 6 (US4, nhóm H)**: T023 bắt đầu được ngay sau T001; T024 chờ commit cuối (T036).
- **Phase 7**: chờ T010, T018, T020, T022.
- **Phase 8**: T027 (G) bắt đầu được ngay sau T001; T028 đến T031 (F) chờ T026; T032 chờ T027 đến T031. Đi nhánh FR-015: T030, T031 chờ T012; T032 chỉ chờ T027, T030, T031.
- **Phase 9**: chờ T032; T037 chờ thêm T024.

### User Story Dependencies

- **US1 (P1)**: chỉ cần nhóm A. Tự đứng được: cổng cho kết luận mà không cần mã sản phẩm.
- **US2 (P2)**: cần cổng HỎNG (T011). Kiểm độc lập bằng `test_ocr_nho`, `test_sao_luu_truoc` và phần US2 của `NghiemThuOcrSaoLuu`.
- **US3 (P3)**: dùng lại phân loại của US2 (`kin_ocr`, hai ngăn), cùng nhóm C và D làm tiếp. Kiểm độc lập bằng phần US3 của `NghiemThuOcrSaoLuu`.
- **US4 (P4)**: độc lập hoàn toàn, không sửa repo.

### Tệp của từng nhóm (không nhóm nào chung tệp)

| Nhóm | Task | Tệp sửa |
|---|---|---|
| A | T003–T005 | `tests/loc_rclone.py`, `tests/test_loc_rclone.py` |
| B | T006–T011, T039 | `tests/test_ocr_sao_luu.py` |
| C | T013, T014, T019, T020 | `tests/test_ocr_nho.py`, `van-phong/thienkhu/ocr.py` |
| D | T040, T015, T016, T041, T021, T022 | `tests/test_sao_luu_ocr.py` (mới, analyze E2), `van-phong/thienkhu/may_chu/sao_luu.py`, `van-phong/thienkhu/may_chu/tai_lieu.py` |
| E | T017, T018 | `tests/test_sao_luu_truoc.py`, `van-phong/thienkhu/phong/thu_kho.py` (chỉ `_chay_luot`) |
| G | T027 | `tests/test_sao_luu_that.py` (chỉ hai bảng mẫu) |
| F | T028–T031 | `docs/PHUC-HOI-HOST.md`, `docs/KIEN-TRUC.md`, `PROGRESS.md`, `TASKS.md` (mỗi task một tệp) |
| H | T023, T024 | không tệp nào của repo |
| I và điều phối | T001, T002, T012, T025, T026, T032–T038 | chỉ gộp, chạy, ghi bằng chứng. T012 chỉ khi đi nhánh FR-015 |

### Parallel Opportunities

- Sau T001: A (T003), G (T027), H (T023) chạy song song; B viết bài song song theo hợp đồng.
- Sau cổng: C (T013→T014→T019→T020), D (T040→T015→T016→T041→T021→T022), E (T017→T018) chạy song song, ba worktree riêng. Nhóm D tự kiểm được trong worktree của mình nhờ `tests/test_sao_luu_ocr.py` thay `ocr.co_muc`/`ocr.xep` bằng bản giả. Tối đa đồng thời: C, D, E, G, H là 5 worker, dưới mức 8.
- Sau T026: F chạy song song bốn task trên bốn tệp.

---

## Parallel Example: sau cổng (Phase 4 và 5)

```text
# Ba worker code, mỗi worker một worktree (--worktree new-child), nhánh riêng:
Worker C: T013 tests/test_ocr_nho.py → T014 van-phong/thienkhu/ocr.py → T019 tests/test_ocr_nho.py → T020 van-phong/thienkhu/ocr.py
Worker D: T040 tests/test_sao_luu_ocr.py → T015 van-phong/thienkhu/may_chu/sao_luu.py → T016 van-phong/thienkhu/may_chu/tai_lieu.py → T041 tests/test_sao_luu_ocr.py → T021, T022 van-phong/thienkhu/may_chu/sao_luu.py
Worker E: T017 tests/test_sao_luu_truoc.py → T018 van-phong/thienkhu/phong/thu_kho.py (_chay_luot)
# Cùng lúc (bắt đầu từ sau T001):
Worker G: T027 tests/test_sao_luu_that.py
Worker H: T023 venv pypdf==7.1.0 trên 792ab5e
```

---

## Implementation Strategy

### MVP trước (chỉ US1)

1. Phase 1, rồi Phase 2 (nhóm A).
2. Phase 3: viết hai lớp kiểm, commit chỉ kiểm thử (T010), chạy cổng (T011).
3. **Dừng và đọc cổng**:
   - chỗ hở không có thật: đi T012 (FR-015), rồi Phase 9;
   - có thật: sang Phase 4 và 5.

### Giao từng phần

1. US1 cho kết luận có bằng chứng (MVP).
2. US2: phân loại lúc ghi, hai ngăn, luật bỏ theo lượt. Kiểm bằng `test_ocr_nho`, `test_sao_luu_truoc`.
3. US3: bước xếp trước lượt chép. Kiểm bằng `NghiemThuOcrSaoLuu`.
4. US4 bất cứ lúc nào, chỉ ghi nhận.
5. Gộp, tài liệu, kiểm chung, rà an ninh, commit cuối. Dừng ở commit cục bộ; review Fable 5.2 và `/speckit-converge` do điều phối giao.

---

## Notes

- [P] là khác tệp và không chờ task chưa xong. [USx] để truy về spec.
- Bài kiểm của mỗi nhóm phải **hỏng trước** khi nhóm đó sửa mã. Ghi lại đầu ra hỏng trong ghi chú commit hay trong BC.
- Lớp `NghiemThuOcrSaoLuu` không bao giờ là bằng chứng cho cổng (CHK019).
- Nhóm D (T022: `truoc_chep` trả `(chu, bo)`) và nhóm E (T018: `_chay_luot` hiểu kiểu đó) **phải gộp cùng một lượt** (T025). Gộp riêng D mà thiếu E thì lượt chép ghi bộ đôi thành chữ và không có luật bỏ thêm. Đã soát: không bài kiểm nào trong `tests/` và không công cụ nào trong `cong-cu/` gọi `truoc_chep` trực tiếp. `tests/test_sao_luu_that.py:136` dùng `truoc` riêng, trả chuỗi.
- Mỗi nhóm commit cục bộ sau khi xong phần của mình (noreply). Không push, không PR.
- Đánh dấu `[X]` cho task xong. Task không áp dụng thì đánh dấu kèm lý do:
  - T012 khi cổng hỏng;
  - T024 khi T023 bị chặn;
  - khi đi nhánh FR-015: T013–T022, T025, T026, T028, T029, T040, T041 (xem T012).
- Task thêm theo `/speckit-analyze` (23/11/2026): T039 (E1, nhóm B), T040 và T041 (E2, nhóm D). Mã T001–T038 giữ nguyên.
- Không task nào đổi `BK_LOC`, `BK_TAI_TAO`, `BK_LOC_CLOUD`, `SENS`, hay sửa phần thử khôi phục của `thu_kho.py` (hàm `thu_khoi_phuc` và mọi hàm sau nó, từ dòng 1060 trên `da37f48`), hay sửa `cong-cu/drive-chuan-bi/*`.
