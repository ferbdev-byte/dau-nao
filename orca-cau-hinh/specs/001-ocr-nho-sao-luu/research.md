# Research: Chữ OCR đã nhớ không đi theo bản sao lưu (B7)

Phase 0 của `/speckit-plan`. Mọi căn cứ đọc trên `origin/main` = `792ab5e`, trong bản clone chính, ngày 23/11/2026.

Cách ghi mức chứng cứ theo Quy tắc 2:
- **ĐÃ XÁC MINH (đọc mã)**: có tệp:dòng.
- **SUY LUẬN**: chưa chạy thử.

Technical Context không còn mục nào NEEDS CLARIFICATION. Câu 5 của Clarifications (có bỏ cả thư mục nhớ khỏi sao lưu không) đang **CHỜ ANH CƯỜNG QUYẾT**. Plan giữ mặc định FR-007 và không làm theo phương án đó.

---

## R1. Chỗ hở có thật không

- **Decision**: viết bài kiểm chứng minh trước, chạy nó trên `792ab5e` cộng đúng các tệp kiểm thử mới (chưa có mã sản phẩm nào), rồi mới sửa. Đây là cổng: bài chứng minh ĐẠT trên bản gốc thì đi đường FR-015 (không sửa mã sản phẩm).
- **Rationale**: theo đọc mã (SUY LUẬN, chưa chạy), chỗ hở rất có thể có thật. Chuỗi căn cứ:
  - `van-phong/thienkhu/may_chu/tai_lieu.py:13`: thư mục nhớ là `Luu-tru\_Drive-ban\ocr-nho`.
  - `van-phong/thienkhu/ocr.py:150-163`: ghi chữ của mọi lần đọc, không xét chỗ hay tên tệp gốc.
  - `van-phong/thienkhu/tai_lieu.py:447-467`: sổ mục lục đi cả `Luu-tru\Mat` (khu `mat`).
  - `tai_lieu.py:95` và `:361-364`: sổ chỉ bỏ tên giống bí mật viết **không dấu**. Tên có dấu như "Mật khẩu …png" vẫn được đọc, khớp `docs/PHUC-HOI-HOST.md:38`.
  - `van-phong/thienkhu/may_chu/nen.py:146-151`: không luật nào bỏ `Luu-tru/_Drive-ban`.
  - `van-phong/thienkhu/phong/thu_kho.py:138-149` và `:858-862`: luật bỏ tên bí mật chỉ xét tên. Tệp nhớ mang tên mã băm.
  - `thu_kho.py:955`: bộ lọc của mỗi lượt là `giu + rao (cloud) + loc`.
- **Alternatives considered**:
  - Sửa luôn, không chứng minh: trái Quy tắc 2 và FR-004.
  - Chứng minh bằng rclone thật: máy này không có rclone (đo 23/11/2026), bài sẽ bị bỏ qua chứ không hỏng (FR-003).

## R2. (b) Chỗ đặt phần chữ nhớ "không được chép" (ngăn kín)

- **Decision**: một tệp SQLite `<kho>\_DAU-NAO\Nhat-ky\muc-luc.db-ocr`, nằm cạnh sổ mục lục (máy chủ đặt bằng `TL_DB + '-ocr'`). Gọi nó là **ngăn kín**. Thư mục nhớ cũ `Luu-tru\_Drive-ban\ocr-nho` giữ nguyên chỗ và cách ghi, gọi là **ngăn chung**. Chỉ chữ của tài liệu được chép tới mọi nơi nhận mới nằm ở ngăn chung.
- **Rationale** (không đổi `BK_LOC`, `BK_TAI_TAO`, `BK_LOC_CLOUD`, `SENS`):
  - Cả hai nơi nhận đều bỏ: `nen.py:147` có luật `'/_DAU-NAO/Nhat-ky/muc-luc.db*'`, đứng **trước** `'+ /_DAU-NAO/Nhat-ky/**'` ở `nen.py:148`. Luật này nằm trong `BK_LOC`, mà ổ ngoài dùng `luat(BK_LOC)` và cloud dùng `luat(BK_LOC_CLOUD) + luat(BK_LOC)` (`thu_kho.py:323`). Tệp phụ của SQLite (`muc-luc.db-ocr-journal`) cũng khớp mẫu.
  - Hỏi hệ thống không đọc được:
    - `nen.py:175`: `HT_CAM` có `'Nhat-ky/muc-luc*'`, được đưa thành luật cấm Read ở `nen.py:251`.
    - `nen.py:272`: `danh_muc_he_thong` không liệt kê tên bắt đầu bằng `muc-luc`.
  - Không vào sổ mục lục: sổ chỉ đi `Chung`, `Luu-tru`, `Luu-tru\_Drive-chung`, `Nhan-vien\<bàn>` và thư mục Drive (`tai_lieu.py:447-470`), không đi `_DAU-NAO`.
  - Không đồng bộ: `docs/KIEN-TRUC.md` mục 9, bất biến 7 ("Không chia sẻ … `_DAU-NAO` qua Syncthing").
  - Không rộng hơn chỗ hôm nay (FR-010):
    - Phiên Claude mở trong kho, và các phiên máy chủ có hàng rào đọc cả kho trừ tên giống bí mật (phiên quản lý, kế hoạch, sổ sách: `may_chu/quan_ly.py:466`, `:532`; `may_chu/ke_hoach.py:67`; `may_chu/so_sach.py:102`; `may_chu/tro_ly.py:532-537`), đọc được cả `Luu-tru\_Drive-ban` lẫn `Nhat-ky`. Hôm nay chúng đã đọc được thư mục nhớ và sổ mục lục, nên ngang hôm nay. (Sửa theo CHK012: bản trước gọi nhầm là "`/api/ask` chung".)
    - `/api/ask` chỉ có hai chế độ (`may_chu/tro_ly.py:243-251`):
      - Hỏi hệ thống bị cấm như với `muc-luc.db`, nên còn hẹp hơn.
      - Hỏi tài liệu đi qua kho tri thức; phiên Claude của nó không có công cụ đọc tệp (`tro_ly.py:183`, `doc_kho=False`).
  - Đúng tinh thần bất biến 4 (`KIEN-TRUC.md` mục 9): "Chữ đọc được nằm trong `Nhat-ky\muc-luc.db` trên máy chủ, không rời máy chủ". Ngăn kín giữ cùng loại chữ mà sổ mục lục đang giữ, chịu đúng hàng rào của sổ.
  - Chọn SQLite một tệp vì:
    - thư viện chuẩn;
    - nhiều luồng ghi cùng lúc được (vòng sổ mục lục, kho tri thức, bước trước lượt chép);
    - luật `muc-luc.db*` chỉ khớp tệp nằm **ngay** dưới `Nhat-ky`, xem phương án 8.
  - Một bài kiểm ghim cả ba hàng rào: luật chép của hai nơi, luật cấm Hỏi hệ thống, danh mục Hỏi hệ thống. Nếu sau này ai đổi `BK_LOC` hay `HT_CAM` làm hở ngăn kín thì kiểm thử hỏng.
- **Alternatives considered**:

| # | Phương án | Vì sao không chọn |
|---|---|---|
| 1 | Thêm luật bỏ cả `ocr-nho` vào `BK_LOC` | Đổi hằng phạm vi chép (FR-016), đúng câu 5 đang **CHỜ ANH CƯỜNG QUYẾT**, và trái FR-007 |
| 2 | Đặt trong `_DAU-NAO\Cho-xoa` | Không bị chép, Hỏi không đọc được, nhưng sai nghĩa: đó là chỗ chờ xoá (CLAUDE.md), anh Cường dọn là mất. Thử khôi phục cũng ghi vào đó (`thu_kho.py:341`) |
| 3 | Thư mục con khác của `_DAU-NAO` (`app`, ...) | Không bị chép (`- /_DAU-NAO/**`), nhưng Hỏi hệ thống đọc được (`nen.py:173-178`). Phải đổi thêm `HT_CAM` |
| 4 | Trong `Luu-tru\Mat` | Ổ ngoài vẫn chép, trái câu 1 của Clarifications. Chữ của tệp tên giống bí mật sẽ ra ổ ngoài, trái FR-006 |
| 5 | Thư mục mang tên giống bí mật để `quet_bi_mat` tự bỏ | Trang sẽ báo "file nhạy cảm" giả. Cách này dựa vào danh sách `SENS` nên dễ gãy, và `SENS_HE_THONG` không dùng được vì nó làm `quet_bi_mat` bỏ qua (`thu_kho.py:138-149`) |
| 6 | Ngoài kho (`%LOCALAPPDATA%`) | Thêm một nơi giữ dữ liệu ngoài kho, chưa có trong `PHUC-HOI-HOST.md` và `KIEN-TRUC.md` mục 11. Vướng vùng ảo hoá MSIX (`KIEN-TRUC.md` mục 11) |
| 7 | Bảng mới trong `muc-luc.db` | `chup()` chép nguyên sổ rồi chỉ gỡ các bảng đã biết (`tai_lieu.py:232-285`). Bảng mới sẽ đi theo bản chụp lên cloud trừ khi sửa `_go_khoi_anh`. Thêm nữa, `ocr.py` sẽ phụ thuộc sổ |
| 8 | **Thư mục** `Nhat-ky\muc-luc.db-ocr\` | Mẫu rclone `*` không khớp `/`, nên tệp trong thư mục con không khớp `/_DAU-NAO/Nhat-ky/muc-luc.db*`. Chúng rơi vào `+ /_DAU-NAO/Nhat-ky/**` và **bị chép** |

## R3. (a) FR-011: bước trước lượt chép hỏng thì lượt chép làm gì

- **Decision**: lượt chép **vẫn chạy cho mọi dữ liệu khác**, nhưng bỏ **cả ngăn chung** `Luu-tru/_Drive-ban/ocr-nho` khỏi lượt đó ở **cả hai** nơi nhận. Người điều hành được báo bằng tiếng Việt qua kênh cảnh báo sao lưu đang có (`self.nhan('Sao lưu: ' + ...)`, `thu_kho.py:993-994`). Lời báo không có tên tài liệu nào.
  - Cách làm: `truoc()` được trả thêm danh sách đường dẫn (thư mục hay tệp) phải bỏ ở lượt này, dạng `(chữ, [đường dẫn])`, xem `contracts/truoc-chep.md`.
    - Hợp đồng của `ThuKho` để chung cho mọi đường dẫn.
    - `truoc_chep` của máy chủ chỉ đưa ra **một** đường dẫn cố định, `Luu-tru/_Drive-ban/ocr-nho` (cả thư mục nhớ), khi bước xếp không bảo đảm được quy tắc hay khi chưa có sổ mục lục.
    - Bản trước còn đưa từng tệp lạ vào danh sách. Theo analyze F1, nay tệp lạ được dời sang `Cho-xoa` (R6), không còn ở danh sách bỏ nữa.
  - `ThuKho._chay_luot` thêm hai luật `- /<p>` và `- /<p>/**` cho mỗi đường dẫn (khỏi phải biết đó là tệp hay thư mục). Các luật này đặt cùng chỗ với luật bí mật, trước `loc` (`thu_kho.py:948-955`), và được báo như kiểu đang có ở `thu_kho.py:978-983`.
  - `truoc()` trả kiểu cũ (chỉ chữ) thì hành vi như hôm nay.
  - `truoc_chep` (`may_chu/sao_luu.py:110-114`) bọc phần xếp chữ nhớ và phần chụp sổ, mỗi phần một khối bắt lỗi. Nó không còn ném lỗi ra ngoài, nhưng vẫn ghi `logerr()` và giữ đúng câu "chưa chụp được sổ mục lục, xem server.log". Nhờ vậy lỗi ở phần này không thể làm mất luật bỏ của phần kia.
  - **Bất biến (CHK031)**: mọi lỗi trong phần xếp đều cho ra danh sách bỏ có thư mục nhớ. Lỗi ở đây gồm lỗi lúc lập bảng nối, lúc `xep`, và cả lỗi khi chính `logerr()` hỏng. `truoc_chep` không bao giờ ném lỗi. Có bài kiểm riêng (quickstart mục 2).
    - Dòng "`truoc()` ném lỗi thì như bản gốc" của hợp đồng chỉ dành cho bên gọi khác `ThuKho` (kiểm thử, công cụ). Với máy chủ, trường hợp đó không xảy ra nhờ bất biến này.
  - **Lời báo nói rõ việc cần làm (CHK027)**:
    - Lượt này không chép thư mục chữ nhớ OCR; các hồ sơ khác vẫn chép.
    - Máy chủ tự thử lại ở lượt sau.
    - Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.

    Lời đúng từng chữ ở `contracts/truoc-chep.md`.
- **Rationale**:
  - Mã hôm nay nuốt lỗi của `truoc()` rồi chạy tiếp (`thu_kho.py:941-946`), không có đường nào để bước trước lượt chép bảo lượt chép bỏ thêm gì. Muốn có thì phải sửa `_chay_luot`.
  - Kiểu "bỏ riêng thứ không được chép rồi báo" đã có sẵn cho tên bí mật và hàng rào quyền (`thu_kho.py:948-955`, `:978-983`). Cách này giữ được sao lưu của mọi hồ sơ khác, đúng ưu tiên "sao lưu, ổn định" của PROJECT_CONTEXT mục 8 ý 10.
  - Chỉ đụng phần sao lưu của `thu_kho.py`, không đụng phần thử khôi phục (FR-019).
  - Nhánh `de-xuat/toan-ven-tich-hop` sửa `thu_kho.py` ở các khúc khác. `git diff origin/main...origin/de-xuat/toan-ven-tich-hop -- van-phong/thienkhu/phong/thu_kho.py` có các khúc ở dòng 21, 85, 249, 396, 519-616, 1050-1249 (tính theo bản gốc), không khúc nào ở 936-995. Ít khả năng đụng nhau khi gộp.
- **Hệ quả cần biết** (không sửa phần thử khôi phục, FR-019; bổ sung theo CHK027):
  - Kiểm toàn bộ của thử khôi phục tự dựng bộ lọc riêng (`thu_kho.py:1083-1086`, có `--one-way`) và không biết luật bỏ thêm. Nếu lượt chép gần nhất đã bỏ ngăn chung vì hỏng, tệp nhớ ghi sau lượt đạt trước đó mà chưa từng lên đích sẽ được báo là thiếu, và thử khôi phục không đạt (`thu_kho.py:1117-1119`, `:1142`). Báo như vậy là đúng: lượt đó thật sự thiếu.
  - Kéo theo, cho tới khi có một lượt chép sạch rồi thử khôi phục lại đạt:
    - nơi nhận đó bị coi là chưa thử đạt (`thu_dat`, `thu_kho.py:392-399`);
    - lịch sao lưu tự động hằng đêm bỏ nơi nhận đó (`thu_kho.py:926`);
    - luồng tự chuẩn bị Google Drive không tới được bước bật tự động (`thu_kho.py:668-669`: bước kế tiếp là bật tự động chỉ khi `thu_dat`; lệnh của luồng ở `:719-721`).
  - Điều này chỉ xảy ra khi có người bấm Thử khôi phục (hay luồng tự chuẩn bị chạy) **sau** một lượt đã bỏ ngăn chung. Không có lần thử khôi phục nào tự chạy theo lịch. Vì vậy lời báo dặn chưa thử khôi phục cho tới khi có một lượt sạch. Phương án này vẫn giữ được sao lưu của mọi hồ sơ khác trong chính lượt hỏng, đúng lý do chọn ở trên.
  - Ngược lại, `--one-way` nên chuyển tệp nhớ ra khỏi ngăn chung (tệp không còn ở kho) không làm thử khôi phục hỏng.
- **Cách gỡ khi chỗ không chép hỏng lâu dài** (CHK027):
  - **Tệp ngăn kín hỏng**, tức SQLite báo `sqlite3.DatabaseError` mà không phải "đang khoá": máy chủ tự đổi tên tệp hỏng thành `muc-luc.db-ocr-hong-<NămThángNgày-GiờPhútGiây>` rồi tạo ngăn kín mới, và lượt xếp đó chạy tiếp.
    - Tên mới vẫn khớp `muc-luc.db*` (không nơi nào chép) và `muc-luc*` (Hỏi hệ thống không đọc). Không xoá gì (FR-013).
    - Chữ trong tệp hỏng không dùng nữa; tài liệu sẽ được OCR lại khi sổ đọc tới.
    - Người điều hành không phải làm gì (Quy tắc 5).
  - **Không đọc được sổ mục lục, đĩa đầy, mất quyền ghi**: không tự gỡ được. Mỗi lượt đi đường thất bại thì đóng và báo như trên, cho tới khi nguyên nhân hết. Máy chủ không tự xoá hay chuyển gì để "cho qua".
  - **Ngăn kín đang bị khoá** (`database is locked`): coi như hỏng ở lượt đó; lượt sau thử lại.
- **Alternatives considered**:
  - (i) Giữ như hiện tại, chạy tiếp, không bỏ gì: trái FR-011.
  - (ii) Dừng cả lượt: mất sao lưu của mọi hồ sơ chỉ vì bộ nhớ đệm OCR hỏng.
  - (iii) Chỉ sửa `may_chu/sao_luu.py`: lỗi bị nuốt ở `thu_kho.py:941-946`, không có đường bỏ thêm.
  - (iv) Xoá ngăn chung khi hỏng: trái FR-013, và mất chữ nhớ của tài liệu thường.

## R4. Phân loại ngay lúc ghi (FR-008: "kể cả tạm thời")

- **Decision**: `ocr.py` có thêm cửa `KIN(duong) -> bool`, máy chủ đặt bằng một hàm mới `kin_ocr` trong `may_chu/sao_luu.py`, cạnh `khong_vao_anh`. Luật:
  1. Tệp trong kho, trừ bản chép của sổ phiên bản: `khong_vao_anh(đường dẫn tương đối, '')`. Đây đúng là luật của FR-002, gồm kho mật theo đường dẫn và tên giống bí mật ở mọi phần đường dẫn.
  2. Bản chép của sổ phiên bản `Luu-tru/_Drive-ban/<2 ký tự>/<SHA-256><đuôi>`: tra `phien_ban.doc(KHO)` theo SHA-256. Thấy ít nhất một phiên bản, và mọi chỗ `o[].kho` của các phiên bản đó qua `khong_vao_anh` đều được chép, thì là thường. Ngược lại là kín. Định dạng sổ ở `van-phong/thienkhu/phien_ban.py:13-17`.
  3. Tệp ngoài kho: `khong_vao_anh(đường dẫn tuyệt đối)`, tức chỉ xét tên. Trên máy chủ không có đường đọc OCR nào ra ngoài kho. Luật này giữ nguyên hành vi của các bài kiểm có sẵn dùng thư mục tạm (`tests/test_tai_lieu.py:296-345`). Ở bước trước lượt chép, chữ nhớ không gắn được với tài liệu nào thì vẫn bị chuyển sang ngăn kín (R6).
  4. `KIN` ném lỗi thì coi là kín.

  **Cách so với gốc kho (CHK015)**:
  - So `os.path.normcase(os.path.abspath(p))` với `os.path.normcase(os.path.abspath(KHO))` bằng `os.path.commonpath`. Không phân biệt hoa thường, không theo lối tắt (cùng cách máy chủ dựng đường dẫn từ `KHO`).
  - Khác ổ đĩa (`ValueError` của `commonpath`) thì là ngoài kho.
  - Đã nằm trong kho mà không tính được đường dẫn tương đối, hay gặp bất kỳ lỗi nào khác, thì **coi là kín**.
  - Bước xếp trước lượt chép (R6) là lưới thứ hai cho mọi trường hợp lọt.

  Đọc một tài liệu kín mà chữ đang nằm ở ngăn chung thì chuyển ngay sang ngăn kín: ghi kín xong mới xoá ở chung. Đây là luật "mức chặt hơn thắng" của FR-008. Đọc một tài liệu thường mà chữ đang ở ngăn kín thì dùng, không chuyển ngược (FR-012).
- **Rationale**:
  - Nếu chỉ xếp ở bước trước lượt chép, chữ mới đọc của tài liệu kín sẽ nằm ở ngăn chung từ lúc ghi tới lượt sau, và có thể bị chép nếu ghi trong lúc lượt đang chép.
  - Dùng lại `khong_vao_anh` thì chỉ có một luật (FR-002).
  - Sổ mục lục đọc lại tài liệu đổi chỗ hay đổi tên vì đường dẫn mới là một dòng mới (`tai_lieu.py:610-660`, `_doc_vao`). Nhờ vậy chữ đã nhớ của nó qua đúng đường này và được chuyển ngay lúc sổ quét lại (Clarifications câu 3).
- **Alternatives considered**:
  - Để `ocr.py` tự gọi `khong_vao_anh`: `ocr.py` là bộ chuyển không phụ thuộc máy chủ. Cửa đặt từ ngoài là kiểu đang dùng (`_ocr.NHO` ở `may_chu/tai_lieu.py:13`; `tai_lieu.PHAN_QUYEN = ...` ở `:22`).
  - Đặt luật vào `mien.py`: lõi thuần không được phụ thuộc `sensitive_path`, vốn nằm ở `nen.py`. Hai luật "không chép" đang có (`khong_vao_anh`, `sensitive_path`) đều nằm ở tầng máy chủ, nên luật mới đứng cạnh chúng (xem R13).
  - Tệp ngoài kho thì kín: đổi kết quả các bài có sẵn mà không có đường nào trên máy chủ cần tới.

## R5. Biết một tệp nhớ thuộc tài liệu nào (Clarifications câu 2)

- **Decision**: ở bước trước lượt chép, máy chủ lập bảng **SHA-256 → [tài liệu có được chép không]**:
  - Từ sổ mục lục: mở `muc-luc.db` chỉ đọc (`mode=ro`), lấy `duong` và `khu`. Chỉ lấy tài liệu có đuôi OCR đọc (`.pdf` và `ocr.DUOI_ANH`) và cỡ không quá `ocr.TOI_DA_ANH`, vì tệp khác không bao giờ sinh chữ nhớ (`ocr.py:101-107`). SHA-256 tính lúc chạy, nhớ **trong bộ nhớ** theo (đường dẫn, giờ sửa, cỡ). Giá trị "được chép" là `not khong_vao_anh(duong, khu)`.
  - Từ sổ phiên bản Drive: SHA-256 có sẵn trong `ban[].sha`. Mỗi chỗ `o[].kho` cho một giá trị theo `khong_vao_anh`.

  Không ghi mối nối nào ra đĩa.
- **Rationale**:
  - Sổ mục lục chỉ giữ SHA-1 (`tai_lieu.py:321-330`), tên tệp nhớ là SHA-256 (`ocr.py:124-130`).
  - Tính lúc chạy thì không đổi lược đồ sổ, không đụng `chup()`.
  - Bảng chỉ nằm trong bộ nhớ, nên ý của Fable ở Key Entities "Sổ mục lục" (mối nối ghi ra đĩa mà có đường dẫn tài liệu kín thì phải ở chỗ không chép) được thoả một cách đơn giản nhất: không có mối nối nào trên đĩa.
  - Chi phí: băm các PDF và ảnh trong sổ một lần sau mỗi lần khởi động máy chủ, các lượt sau chỉ băm tệp đổi. Trên máy Host ngày 21/11/2026 sổ có 2 tài liệu (`docs/PHUC-HOI-HOST.md:38`). Tốc độ trên Host là **CHƯA ĐO**.
- **Alternatives considered**:
  - Thêm cột SHA-256 vào sổ: đổi lược đồ, buộc đọc lại cả sổ (`tai_lieu.py:615-628`), và bản chụp mang thêm cột.
  - Ghi mối nối lúc đọc: phải có hai nơi ghi theo loại, và tệp nhớ cũ (US3) vẫn phải băm.

## R6. Luật xếp ngăn chung trước mỗi lượt chép, và tệp nhớ cũ (FR-009, FR-012, US3)

- **Decision**: `ocr.xep(giu_chung)` duyệt ngăn chung.
  - **Tệp nhớ** là tệp nằm trong `NHO\<2 ký tự thập lục phân>\` (so tên thư mục không phân biệt hoa thường, như Windows), có tên đúng mẫu `^[0-9a-f]{64}-\d+-[0-9a-f]{8}\.json(\.tam)?$`, và 2 ký tự của thư mục trùng 2 ký tự đầu của khoá. Mọi thứ khác trong `NHO` là **tệp lạ** (CHK006): tệp nằm ngay ở gốc `NHO`, thư mục con khác tên, tệp trong thư mục con mà tên khác mẫu.
    - Tệp lạ không phải tệp nhớ: `xep` không đọc nội dung, không chuyển sang ngăn kín, không xoá chúng.
    - Căn cứ: máy chủ chỉ ghi `<khoá>.json` và `<khoá>.json.tam` trong `<2 ký tự>\` (`ocr.py:150-163`). Tên tệp không đổi kiểu từ khi có thư mục nhớ trên đĩa: lịch sử `git log -- van-phong/thienkhu/ocr.py`, cách ghi ra đĩa có từ `0580f5e` (23/11/2026). Vì vậy tệp lạ chỉ có thể đến từ ngoài máy chủ.
  - **Tệp lạ được dời sang `Cho-xoa` (sửa theo analyze F1, thay cách "bỏ riêng khỏi lượt chép" của lượt trước)**:
    - **Quyết định**: `xep(giu_chung, noi_la)` dời từng tệp lạ (thư mục lạ thì dời cả thư mục, một mục) sang `noi_la/<đường dẫn tương đối trong NHO>` bằng `os.replace`, giữ nguyên tên. Không đọc, không xoá.
    - Máy chủ đặt `noi_la = <kho>\_DAU-NAO\Cho-xoa\ocr-nho-la-<NămThángNgày-GiờPhútGiây>`. Khi có tệp được dời, máy chủ ghi kèm `LY-DO.txt` trong đó: "Tệp lạ trong thư mục chữ nhớ OCR (Luu-tru\_Drive-ban\ocr-nho), không do máy chủ ghi. Dời ra để không đi theo bản sao lưu; không xoá."
    - Lời của lượt chép ghi số tệp đã dời, không ghi tên. Đây là chuyện đã xử lý xong, nên không có cảnh báo gửi người điều hành.
    - Dời không được (lỗi đĩa, tệp đang mở) thì ném lỗi, và lượt đó đi đường thất bại thì đóng (R3): bỏ cả thư mục nhớ, báo kèm việc cần làm.
    - **Vì sao**: theo cách cũ, tệp lạ vẫn nằm trong kho mà không lượt chép nào chép nó.
      - Kiểm toàn bộ của thử khôi phục dùng bộ lọc riêng, không biết luật bỏ thêm (`thu_kho.py:1083-1086`; phần này không được sửa, FR-019). Nó sẽ báo thiếu chừng nào tệp lạ còn đó.
      - Thử khôi phục không đạt thì nơi nhận ra khỏi lịch tự động (`thu_dat`, `thu_kho.py:392-399`, `:926`) **mãi mãi**, cho tới khi có người tự dời tệp. Như vậy là bắt người điều hành làm việc kỹ thuật, trái Quy tắc 5.
      - Dời sang `Cho-xoa` thì tệp ra khỏi phạm vi sao lưu (`- /_DAU-NAO/**` trong `BK_LOC`, `nen.py:148`) và ra khỏi phạm vi kiểm toàn bộ, vì kiểm toàn bộ chỉ đi theo tệp có ở kho, `--one-way`.
      - Hỏi hệ thống không đọc được `Cho-xoa` (`HT_CAM`, `nen.py:175`); `Cho-xoa` không đồng bộ, không vào sổ mục lục.
      - Đây đúng quy tắc dọn của CLAUDE.md ("Cần dọn thì chuyển vào … `Cho-xoa` và ghi lý do"), và có tiền lệ máy chủ dời bản cũ vào `Cho-xoa` không xoá (`may_chu/tro_ly.py:553-567`, `may_chu/web.py:167-168`).
      - Không đổi `BK_*` hay `SENS`, không sửa phần thử khôi phục. Đã soát: không mã nào tự xoá `Cho-xoa`.
    - Phương án bị loại:
      - (i) Giữ cách cũ và chỉ dặn người điều hành tự dời tệp: trái Quy tắc 5, và thử khôi phục hỏng tới khi có người làm.
      - (ii) Đổi tên tệp lạ sang tên khớp `muc-luc.db*` trong `Nhat-ky`: thư mục lạ không dời kiểu đó được (thư mục con của `Nhat-ky` bị chép, R2 phương án 8), và trộn rác vào chỗ của sổ.
      - (iii) Xoá: trái FR-013.
  - **Thứ tự kiểm trong `truoc_chep` (CHK028)**:
    1. `ocr.NHO` là `None`, thư mục nhớ chưa có, hay có mà không có mục nào: bỏ qua phần xếp. Không lập bảng, không băm gì, không lời, không có danh sách bỏ. Máy chưa từng OCR, hay không có bộ OCR, thì đi đường này.
    2. Thư mục nhớ có mục nhưng **chưa có sổ mục lục** (tệp `muc-luc.db` không tồn tại): không chuyển gì, vì thiếu thông tin. Danh sách bỏ là cả thư mục nhớ cho lượt đó.
       - Lời: "Chưa có sổ mục lục nên chưa xếp được chữ nhớ OCR; lượt này không chép thư mục chữ nhớ OCR. Máy chủ tự xếp ở lượt sau khi sổ đã có. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này." (sửa theo analyze F1: lời có việc cần làm).
       - Lý do không coi mọi tệp là "không rõ nguồn" rồi chuyển hết: ngăn kín chỉ đi một chiều, nên chuyển vì thiếu sổ sẽ mất vĩnh viễn bản sao lưu chữ nhớ của tài liệu thường.
       - Trường hợp này bất thường, vì sổ mục lục là nơi chính gọi OCR. Sau khi khôi phục, sổ tự dựng lại từ bản chụp ở lần mở đầu (`tai_lieu.py:288-292`).
       - **Hệ quả (analyze F1)**: giống đường thất bại thì đóng ở R3. Nếu có người thử khôi phục ngay sau lượt đó, thử khôi phục có thể không đạt, nơi nhận tạm ra khỏi lịch tự động. Khác tệp lạ ở chỗ nó **tự hết** khi sổ có: lượt kế tiếp xếp bình thường, rồi thử khôi phục lại đạt.
    3. Có sổ: lập bảng R5, rồi `xep`.
  - **Ngăn kín chỉ được tạo khi cần (CHK034)**: chỉ tạo tệp `muc-luc.db-ocr` lần đầu có chữ kín cần ghi (đọc một tài liệu kín, hay `xep` chuyển một mục). Đọc khi tệp chưa có thì coi như rỗng, **không gọi `sqlite3.connect` lên tệp chưa có** (gọi là tạo tệp).
    - Nhờ vậy công cụ diễn tập `cong-cu/dien-tap-phuc-hoi.py` không gặp tệp mới: mẫu của nó không có ảnh hay PDF nào (`lam_kho_mau`, `:295-318`; quét sổ ở `:225`), nên không có lần OCR nào. Hàm `loai_bo` (`:321-339`), vốn chỉ nhận đúng tên `muc-luc.db`, không phải sửa.
    - Công cụ diễn tập **không** vào phạm vi. Diễn tập không chạy được ở máy này: **CHƯA XÁC MINH** (FR-028).
    - Ghi nhận: nếu sau này mẫu diễn tập có ảnh kín được OCR, `loai_bo` cần thêm một dòng.
  - Tệp có khoá mà `giu_chung(khoa)` sai thì chuyển sang ngăn kín: ghi kín xong rồi mới xoá tệp ở chung. Không ghi được vào ngăn kín thì **không xoá**, ném lỗi, và bước trước lượt chép đi đường R3.
  - Tệp hỏng (không đọc ra JSON đúng dạng), hay tệp ghi dở `.tam` còn sót, mà khoá của nó không được giữ thì xoá. Lý do xoá: máy chủ không bao giờ đọc những tệp này (`ocr.py:133-147`: chỉ đọc `<khoá>.json`, hỏng thì coi như chưa nhớ), nên chúng không giữ được chữ nhớ nào, mà để lại thì chữ trong đó đi theo sao lưu.
  - Luật giữ: `giu_chung(khoa)` đúng khi và chỉ khi SHA-256 của khoá có trong bảng R5, và mọi tài liệu ứng với nó đều được chép. Đây đúng là FR-009 như Fable viết.
  - Chỉ chuyển một chiều, từ chung sang kín. Tệp nhớ cũ (US3) được xếp ở lần chạy đầu tiên.
- **Rationale**:
  - Đúng nghĩa từng chữ của FR-009 và FR-012: chữ của tài liệu thường vẫn được giữ (US3, kịch bản 2); tệp không rõ nguồn và tài liệu bị sổ bỏ vì tên giống bí mật viết không dấu đều sang ngăn kín.
  - Bước này chạy trong `truoc()`, nên mỗi lượt chép của cả hai nơi đều đi qua (`thu_kho.py:941-946`).
  - Thử khôi phục không hỏng vì kiểm `--one-way` (R3).
- **Alternatives considered**:
  - Chuyển cả hai chiều: FR-012 nói không bắt buộc, và nó thêm rủi ro đưa nhầm chữ trở lại phần được chép.
  - Xoá thay vì chuyển: trái FR-013.
  - Bỏ qua tệp hỏng: chữ trong đó đi theo sao lưu.

## R7. (c) Bộ so luật lọc rclone cho kiểm thử, không cần rclone

- **Decision**: tệp phụ trợ mới `tests/loc_rclone.py`. Tên không bắt đầu bằng `test_` nên bộ chạy không gom nó (`van-phong/test_server.py:21-31`). API ở `contracts/loc-rclone.md`. Bộ so theo đúng cách rclone dùng `--filter-from` với `--ignore-case`, như máy chủ gọi ở `thu_kho.py:956-957`:
  - đọc luật theo thứ tự, luật đầu tiên khớp thì quyết, không khớp luật nào thì chép;
  - `+ ` là chép, `- ` là bỏ (tệp do `_viet_loc` ghi luôn có tiền tố, `thu_kho.py:92-94`);
  - `/` ở đầu thì neo ở gốc kho, không có thì khớp phần cuối đường dẫn tại ranh giới `/`;
  - `**` khớp mọi thứ, kể cả `/`; `*` và `?` không khớp `/`; có `[...]`, `{a,b}`; `\x` là ký tự x (khớp cách `thoat()` thoát ký tự, `thu_kho.py:97-99`);
  - không phân biệt hoa thường;
  - luật kết thúc bằng `/` (luật thư mục) thì ném lỗi "không hỗ trợ". Dự án không dùng loại luật này; ném lỗi để kiểm thử không âm thầm kết luận sai.

  Tự kiểm (`tests/test_loc_rclone.py`):
  1. Từng ca nhỏ: neo, `*`, `**`, thứ tự `+` trước `-`, hoa thường có dấu, ký tự đã thoát.
  2. **Đối chiếu bảng phân loại**: dựng kho tạm bằng đúng các danh sách `NGHIEP_VU`, `CHI_O_NGOAI`, `TAI_TAO`, `BI_MAT`, `TAM`, `HE_THONG` của `tests/test_sao_luu_that.py:43-62`. Chỉ nhập **tên các hằng**, không nhập lớp, vì `test_server.py:26-29` cấm hai tệp có lớp trùng tên. Lấy luật đúng như `ThuKho` dựng (`luat(BK_LOC)`, `luat(BK_LOC_CLOUD) + luat(BK_LOC)`, cộng luật bí mật quét từ kho tạm), rồi khẳng định đúng phân loại mà `test_sao_luu_that` đòi rclone thật cho ra.
- **Rationale**:
  - `tests/test_khoi_phuc.py:146-149` chỉ là bản tối giản: không xét thứ tự luật, không xét hoa thường.
  - Đối chiếu bằng bảng phân loại của bài rclone thật cho bộ so cùng chuẩn đúng mà rclone phải đạt, ngay trên máy không có rclone.
  - Mô hình theo từng tệp đủ cho bộ luật của dự án. Phần khác biệt có thể có của rclone (tỉa thư mục) chỉ liên quan luật thư mục, mà bộ so đã chặn.
- **Alternatives considered**:
  - Sửa bộ so ở `test_khoi_phuc.py`: ngoài phạm vi; ghi nhận ở R14.
  - Dùng `fnmatch`: không có `**`, không neo được, không có thứ tự luật.
  - Cài rclone: anh Cường chưa duyệt (Clarifications câu 4).

## R8. Thiết kế bài kiểm chứng minh (FR-001, FR-003, FR-004)

- **Decision**: tệp mới `tests/test_ocr_sao_luu.py`. Bài dùng **đúng phần lắp ráp thật** của máy chủ thử (`tests/khung.py`), chỉ giả những gì đi ra ngoài.
  - **Kho**: kho tạm chung `KHO` của `khung.py`. `_ocr.NHO` của máy chủ thử đã trỏ vào `KHO\Luu-tru\_Drive-ban\ocr-nho` (`may_chu/tai_lieu.py:13`). Mọi tệp mẫu có tiền tố `B7` và được dọn khi xong.
  - **OCR giả**: theo mẫu `tests/test_tai_lieu.py:319-342`. Thợ giả đọc tệp ở `p` rồi trả về một **chữ đánh dấu suy ra từ nội dung** (ví dụ đảo ngược và viết hoa). Như vậy chữ đánh dấu **không có trong chính tệp gốc**, nên tệp gốc được phép chép ra ổ ngoài không làm sai kết quả.
  - **Bốn tài liệu mẫu**, đều là ảnh `.png` để không phụ thuộc pypdf. Trên máy có pypdf, một PDF giả sẽ làm pypdf ném lỗi và không qua OCR (`tai_lieu.py:206-220`).
    - (1) kho mật: `Luu-tru/Mat/B7 scan mat.png`;
    - (2) tên có dấu giống bí mật: `Nhan-vien/An/Mật khẩu B7.png`. Sổ có đọc tệp này vì `BI_MAT` chỉ bắt dạng không dấu;
    - (3) tên chứa `secret`: `Chung/B7 secret scan.png`. `SENS` có `secret`, `BI_MAT` thì không;
    - (4) bên đối chứng thường: `Chung/B7 scan thuong.png`.
  - **Sổ mục lục thật**: `tai_lieu.quet(KHO, srv.TL_DB)`.
  - **Lượt chép**: dựng một `ThuKho` với `kho=KHO`, cùng tham số luật như `srv.THU_KHO` (`may_chu/sao_luu.py:226-235`). Bài khẳng định `tk.loc == srv.THU_KHO.loc` và `tk.loc_cloud == srv.THU_KHO.loc_cloud`. Tham số `truoc=lambda: mc.sao_luu.truoc_chep()` gọi đúng bước trước lượt chép thật, cả trên bản gốc lẫn bản sửa. `nhat_ky` để trong thư mục tạm. Không dùng thẳng `srv.THU_KHO`, vì `RCLONE_LOG` mặc định là `C:\rclone\backup.log` (`nen.py:74`), nằm ngoài thư mục tạm.
  - **Chạy lệnh giả**: kiểu `tests/test_sao_luu.py:143-215`. `chay_chep` giả gặp lệnh `copy` thì đọc tệp `--filter-from` ngay lúc đó. `dich` giả trả cả cloud lẫn ổ ngoài.
  - **Kết luận**: bộ so R7 lấy tập tệp được chép của từng nơi, đọc nội dung từng tệp và tìm chữ đánh dấu.
    - Trên bản gốc, dự kiến **HỎNG**: chữ của (1), (2), (3) có trong `Luu-tru/_Drive-ban/ocr-nho/..` ở cả hai nơi nhận.
    - Bên đối chứng: chữ của (4) phải có trong phần được chép.

  **Hai lớp kiểm trong cùng tệp (sửa theo CHK019, CRITICAL)**:

  | Lớp | Chứa gì | Dùng hàm gì | Vào cổng không |
  |---|---|---|---|
  | `ChungMinhChoHo` | **Chỉ** bài chứng minh US1 | Chỉ những gì đã có ở `792ab5e` (`tai_lieu.quet`, `ThuKho`, `mc.sao_luu.truoc_chep`, `srv.*`, `ocr.co`/`THO`/`NHO`, `tests/loc_rclone.py`), để trên bản gốc nó không thể lỗi vì thiếu hàm | **Có, duy nhất** |
  | `NghiemThuOcrSaoLuu` | Nghiệm thu US2, US3, FR-010, FR-011, bất biến CHK031 | Được dùng hàm mới (`ocr.NHO_KIN`, `ocr.xep`, `kin_ocr`...) | **Không**. Trên bản gốc nó hỏng hay lỗi vì chưa có hàm; điều đó không nói gì về chỗ hở |

  Dựng dữ liệu một lần cho cả lớp `ChungMinhChoHo`: sổ quét một lần, một lượt chép giả cho cả hai nơi nhận, ghi lại tập tệp và nội dung. Mỗi khẳng định là một bài riêng:
  - `test_doi_chung_co_chu_o_ca_hai_noi`: bên đối chứng. Chữ của (4) **có** trong phần được chép của cả cloud lẫn ổ ngoài. Bài này phải ĐẠT cả trên bản gốc; nó chứng minh bài thấy được thư mục nhớ.
  - `test_cloud_khong_mang_chu_kho_mat`, `test_ngoai_khong_mang_chu_kho_mat`: tài liệu (1).
  - `test_cloud_khong_mang_chu_ten_bi_mat`, `test_ngoai_khong_mang_chu_ten_bi_mat`: tài liệu (2) và (3).

  Khi một bài "không mang chữ" hỏng, thông điệp `AssertionError` nêu nơi nhận và đường dẫn tệp được chép có chứa chữ đánh dấu.

  **Đọc cổng** (chỉ chạy `python van-phong/test_server.py ChungMinhChoHo` trên commit chỉ có kiểm thử):

  | Kết quả | Nghĩa | Làm gì |
  |---|---|---|
  | Bài đối chứng ĐẠT. Có ít nhất một bài "không mang chữ" **HỎNG theo khẳng định** (FAIL kèm tên nơi nhận và tệp, không phải ERROR) | Chỗ hở có thật ở đúng nơi nhận và loại tài liệu đó | Làm tiếp nhóm C, D, E |
  | Bài đối chứng ĐẠT. Mọi bài "không mang chữ" ĐẠT | Chỗ hở không có thật | FR-015: dừng, không sửa mã sản phẩm. Giữ lớp `ChungMinhChoHo`, bỏ lớp `NghiemThuOcrSaoLuu` khỏi nhánh vì không có hàm mới nào để nghiệm thu. Ghi lý do, cập nhật sổ |
  | Bài đối chứng HỎNG, hay có bài nào ERROR | Bài kiểm sai hay môi trường sai: **chưa kết luận được** | Nhóm B sửa bài kiểm rồi chạy lại cổng. Không tính là bằng chứng nào |
- **Rationale**:
  - Dùng đúng `truoc_chep`, đúng `BK_LOC`, đúng `quet_bi_mat`, đúng `_viet_loc` thì bài kiểm đúng điều FR-001 đòi ("đúng luật chép hiện hành cho từng nơi nhận").
  - Tìm chữ trong nội dung thì bắt được mọi chỗ chữ có thể nằm, không chỉ tên tệp.
- **Alternatives considered**:
  - Gọi thẳng `ocr.doc` thay cho sổ mục lục: không chứng minh được đường thật.
  - Mỗi bài một kho tạm riêng: nhiều biến của máy chủ đã tính từ `KHO` lúc nạp (`TL_DB`, `LOG_DIR`, `KHO_RULE`), thay lại dễ sót.

## R9. (d) Ba ý Fable thêm vào spec

| Ý | Giữ không | Vì sao |
|---|---|---|
| Key Entities "Sổ mục lục": mối nối ghi ra đĩa mà nhắc tới tài liệu kín thì cũng phải ở chỗ không chép | **Giữ** | Đúng mức `khong_vao_anh`: bản chụp gỡ cả dòng (`tai_lieu.py:232-253`). Thiết kế R5 không ghi mối nối nào ra đĩa, nên thoả. Bài kiểm của R8 tìm chữ trong mọi tệp được chép |
| FR-009: chữ nhớ chỉ ở lại phần được chép khi biết ít nhất một tài liệu cùng nội dung và mọi tài liệu như vậy đều được chép | **Giữ** | Đây là luật `giu_chung` của R6. Nó cũng chính là "mức chặt hơn thắng" của FR-008, áp ở bước trước lượt chép |
| FR-007 nêu các ngoại lệ (lúc Fable thêm có hai: FR-008, FR-012; theo CHK016 nay có ba, thêm FR-011) | **Giữ** | Không có các ngoại lệ này thì FR-007 ("không bớt gì của tài liệu thường") mâu thuẫn với R6 (cùng nội dung, tệp nhớ không rõ nguồn) và R3 (lượt bỏ cả thư mục nhớ). Sửa chữ theo analyze F4 |

## R10. (e) Việc phụ: môi trường Python riêng có pypdf==7.1.0

- **Decision**: một nhóm việc riêng (nhóm H trong plan), không sửa tệp nào của repo. Worker làm việc này:
  - Dựng `python -m venv <thư mục tạm của worker>\venv-b7`, nằm ngoài repo.
  - Chạy `<venv>\Scripts\python.exe -m pip install pypdf==7.1.0`. Chỉ cài vào venv, không cài vào Python của máy.
  - Từ gốc worktree chạy `<venv>\Scripts\python.exe van-phong/test_server.py test_doc_mot_phan test_tai_lieu test_khoi_phuc`.
  - Chạy trên commit cuối (bắt buộc), và trên `792ab5e` để so (nên làm).
  - Ghi số bài chạy, đạt, hỏng, bỏ qua kèm đầu ra vào `C:\Users\CUONG\Orca-BaoLong\bang-chung\2026-11-23-ocr-sao-luu\`.
  - Bài hỏng chỉ ghi nhận.
  - Lệnh cài bị chặn, hay không ra mạng được, thì ghi **CHƯA XÁC MINH** kèm lý do. Không tìm đường khác.
- **Rationale**: đúng mục 5 của đề bài. Bản 7.1.0 lấy theo `docs/PHUC-HOI-HOST.md:85`. Python của máy này là 3.13.14, còn Host chạy 3.12.10; ghi rõ khác biệt này trong kết quả.
- **Alternatives considered**: cài vào Python của máy thì bị cấm (FR-017).

## R11. (f) Chia việc cho các worker song song

Xem mục "Chia việc song song" trong `plan.md`. Nguyên tắc chia:
- mỗi nhóm sửa một bộ tệp riêng, không nhóm nào sửa cùng tệp;
- các nhóm chỉ gặp nhau qua hợp đồng ở `contracts/`;
- bài kiểm tích hợp (nhóm B) viết trước và là thước đo chung.

## R12. (g) Kiểm thử và bằng chứng

- **Decision**:
  1. Nhánh `de-xuat/ocr-nho-sao-luu` dựng từ `792ab5e`. Commit đầu chỉ có tệp kiểm thử (nhóm A và B).
     - Trên commit đó (tức `792ab5e` cộng bài mới) chạy **cổng**: `python van-phong/test_server.py ChungMinhChoHo`. Đọc theo bảng ở R8. Lưu đầu ra.
     - Cũng chạy `test_loc_rclone`, phải ĐẠT, và `NghiemThuOcrSaoLuu`, chỉ để lưu lại, không tính vào cổng.
  2. Sau các commit sửa, chạy `python van-phong/test_server.py test_ocr_sao_luu`. Cả hai lớp phải ĐẠT. Lưu đầu ra.
  3. Chạy `python van-phong/src/build.py`, rồi `python van-phong/src/build.py --check` (phải khớp), rồi `python van-phong/test_server.py` (mã thoát 0; ghi số bài chạy, đạt, bỏ qua và lý do bỏ qua).
  4. Rà theo `docs/ky-nang-dev/security-review/SKILL.md`, các mục áp được:
     - dữ liệu nhạy cảm khi lưu và khi truyền;
     - bí mật;
     - kiểm đầu vào là đường dẫn;
     - SQL tham số `?`;
     - lời báo lỗi và nhật ký không lộ dữ liệu;
     - đua tranh giữa các luồng;
     - thất bại thì đóng.

     Kết quả rà ghi vào báo cáo.
  5. FR-028: viết mẫu vào `tests/test_sao_luu_that.py`. Bài tự bỏ qua trên máy này. Ghi **CHƯA XÁC MINH** cho bài đó và cho `python cong-cu/dien-tap-phuc-hoi.py`, vì máy không có rclone (`cong-cu/dien-tap-phuc-hoi.py:525-527`).
  6. Trạng thái trên Host ghi **CHƯA XÁC MINH**. Báo cáo cuối gom thành một danh sách "kiểm trên Host trước khi triển khai" (CHK040, xem quickstart mục 7).
- **Rationale**: đúng FR-004, FR-024, FR-025, FR-028 và đề bài mục 6. Commit "chỉ kiểm thử" cho bằng chứng hỏng nằm ngay trong lịch sử nhánh, không cần dựng thêm worktree.

## R13. Đặt mã theo ba vòng (CLAUDE.md, KIEN-TRUC.md mục 10)

- **Decision**:
  - `ocr.py` (bộ chuyển đụng đĩa) giữ ngăn chung, ngăn kín và hàm `xep`.
  - `may_chu/sao_luu.py` (lắp ráp) giữ luật "không chép" (`khong_vao_anh` có sẵn, `kin_ocr`, `ocr_lop` và `giu_chung` mới) và bước trước lượt chép.
  - `may_chu/tai_lieu.py` đặt hai cửa (`NHO_KIN`, `KIN`).
  - `phong/thu_kho.py` (phòng Sao Lưu) nhận luật bỏ thêm.
  - Không sửa `mien.py`, không sửa `tai_lieu.py`.
- **Rationale**: luật "không chép" đang ở tầng máy chủ (`khong_vao_anh` ở `may_chu/sao_luu.py:103-107`, `sensitive_path` ở `nen.py:292-298`). Lõi thuần không được nhập chúng. Phần thuần của `giu_chung` chỉ một dòng, đặt cạnh `khong_vao_anh` để luật "không chép" có một chỗ. Theo cách này thì `tai_lieu.py` (FR-022) không cần sửa.

## R14. Kiểm giả định "các loại không chép khác không có chữ OCR" (Assumptions của spec)

- **Kết luận: ĐÃ XÁC MINH bằng đọc mã.** Sổ mục lục, nơi duy nhất ngoài kho tri thức đưa tệp đi OCR, không đi tới các loại "không chép" khác:
  - Thư mục bắt đầu bằng `_` hay `.` bị bỏ (`tai_lieu.py:94`, `:456`). Vì vậy không vào `_hop-thu\cap-nhat`, `.claude`, `.stversions`.
  - Bỏ `Chung\Claude`, gồm `tram` và `cong-cu` (`tai_lieu.py:458`).
  - Bỏ `~$*` và `*.partial` (`_bo_tep`, `tai_lieu.py:361-364` và mẫu `RAC` ở `tai_lieu.py:311`).
  - Không đi `_DAU-NAO` (`tai_lieu.py:447-470`).

  Kho tri thức đọc bản chép của sổ phiên bản (`chi_muc.py:202`, `:259`), đã tính ở R4 và R5.
- **Ghi nhận ngoài phạm vi** (Quy tắc 1, không làm):
  - `chi-muc.json`, `bao-cao-dieu-hanh.json`, `phan-tich-quyet-dinh.json` nằm trong `Luu-tru\_Drive-ban` và được chép. Chúng có thể giữ dòng chữ rút từ tài liệu Drive có tên giống bí mật. **CHƯA XÁC MINH**.
  - Bộ so tối giản ở `tests/test_khoi_phuc.py:146-149` không xét thứ tự và hoa thường.

  Cả hai để điều phối gom vào "Chờ anh quyết", cùng ba mục "Ngoài phạm vi" đã có trong spec.

## R15. Xử lý các mục của `/speckit-analyze` (báo cáo `06-analyze-fable.md`, 23/11/2026)

- **F1 (HIGH), tệp lạ và hệ quả với thử khôi phục**:
  - **Quyết định**: máy chủ dời tệp lạ sang `_DAU-NAO\Cho-xoa\ocr-nho-la-<lúc>` kèm `LY-DO.txt`, không xoá (R6).
  - Trường hợp chưa có sổ mục lục giữ cách "bỏ cả thư mục nhớ ở lượt đó". Hệ quả được nêu và lời có việc cần làm (R6 bước 2); trường hợp này tự hết khi sổ có.
  - Spec sửa tay ở FR-012, FR-013 và Edge Cases.
- **E1 (HIGH), bài kiểm cho bản chép mang tên mã băm của sổ phiên bản Drive**: thêm bài vào lớp `NghiemThuOcrSaoLuu` (nhóm B, task mới T039).
  - Lưu `so.json` của kho tạm chung nếu đang có, viết `Luu-tru/_Drive-ban/so.json` mẫu (định dạng `phien_ban.py:13-17`), rồi trả lại khi xong.
  - Chép ảnh mẫu thành `Luu-tru/_Drive-ban/<2 ký tự>/<SHA-256>.png`, đọc OCR qua đường dẫn đó (như kho tri thức đọc, `chi_muc.py:202`).
  - Khẳng định:
    - (a) có một chỗ `o.kho` mang tên giống bí mật thì chữ ở ngăn kín, không ở ngăn chung;
    - (b) mọi chỗ được chép thì chữ ở ngăn chung và đi theo sao lưu;
    - (c) SHA-256 không có trong sổ phiên bản thì chữ ở ngăn kín;
    - (d) sau bước trước lượt chép, chữ vẫn ở đúng ngăn và bộ so cho kết quả đúng ở cả hai nơi nhận.
- **E2 (MEDIUM), nhóm D không có tệp kiểm riêng**:
  - **Quyết định**: cho nhóm D một tệp kiểm riêng, `tests/test_sao_luu_ocr.py` (task mới T040 cho `kin_ocr`, T041 cho `ocr_lop`, `giu_chung`, `truoc_chep`).
  - Lý do:
    - đúng luật "bài kiểm của mỗi nhóm viết trước mã của nhóm đó";
    - nhóm D tự kiểm được trong worktree của mình (analyze mục 4b): các bài của `truoc_chep` thay `ocr.co_muc`, `ocr.xep`, `ocr.NHO` bằng bản giả trong thân bài, nên không cần mã của nhóm C.
  - Các ca của `kin_ocr` theo `data-model.md` mục 3:
    - khác hoa thường giữa đường dẫn và `KHO` vẫn tính là trong kho;
    - khác ổ đĩa là ngoài kho, chỉ xét tên;
    - không tính được đường dẫn tương đối thì kín (giả lỗi bằng cách thay `os.path.relpath`);
    - `phien_ban.doc` ném lỗi thì kín.
  - Phương án bị loại: dồn các ca vào `NghiemThuOcrSaoLuu`, vì như vậy nhóm D phải chờ gộp mới biết mã mình đúng sai.
- **C1 (MEDIUM), "có `..`"**:
  - Hợp đồng nói rõ: là **một đoạn** đường dẫn đúng bằng `..`, không phải chuỗi con. Tên như `a..b` vẫn hợp lệ.
  - `truoc_chep` chỉ đưa ra một đường dẫn cố định, nên không bao giờ gặp phần tử bị từ chối.
  - Thêm ca kiểm vào T017 (nhóm E): `x/../y` bị bỏ qua, `a..b/c` được nhận.
- **C3 (MEDIUM), tệp kiểm phải nhập được trên `792ab5e`**:
  - Bộ chạy nhập mọi tệp `test_*.py` trước khi chọn lớp (`van-phong/test_server.py:24-25`). Tên chỉ có sau bản sửa (`ocr.NHO_KIN`, `ocr.KIN`, `ocr.xep`, `ocr.co_muc`, `mc.sao_luu.kin_ocr`, `ocr_lop`, `giu_chung`) chỉ được dùng **bên trong thân bài kiểm**, không ở mức mô-đun, không ở thân lớp, không ở `setUpClass` của `ChungMinhChoHo`.
  - Áp cho T008, T009, T039 (nhóm B), T040, T041 (nhóm D), T013, T019 (nhóm C) và T017 (nhóm E).
- **C2 (MEDIUM), dọn kho tạm dùng chung**: phần dựng của nhóm B (T006) dọn hết những gì nó tạo trong `KHO` ở `tearDownClass`/`addCleanup`:
  - bốn ảnh B7;
  - dòng sổ của chúng (quét sổ lại sau khi xoá ảnh);
  - tệp trong `ocr-nho` có khoá của các ảnh mẫu;
  - `muc-luc.db-ocr` nếu chính bài tạo ra;
  - `so.json` mẫu (trả lại bản cũ);
  - thư mục `Cho-xoa\ocr-nho-la-*` do bài tạo.
- **F2 (MEDIUM), PROGRESS.md**: theo quyết định của điều phối, T030 **chỉ thêm một dòng B7**, không chuyển dòng cũ sang `docs/tien-do/`. Ghi nhận cho anh Cường: `PROGRESS.md` đang 77 dòng, vượt mức chừng 30 dòng của CLAUDE.md; việc này có từ trước B7, ngoài phạm vi.
- **F3 (MEDIUM), nhánh FR-015**:
  - T012 ghi rõ các task đánh "không áp dụng": T013 đến T022, T025, T026, T028, T029, T040, T041.
  - T030 và T031 vẫn làm, chờ T012 thay vì T026, và ghi nội dung theo nhánh FR-015. T012 **không** tự ghi `PROGRESS.md` hay `TASKS.md`.
  - T032 chỉ gộp nhóm G (T027) và F (T030, T031).
  - T039 nằm trong lớp `NghiemThuOcrSaoLuu` nên bị bỏ cùng lớp đó.
- **F4 (LOW), lệch chữ**:
  - R9 đã sửa ("ba ngoại lệ").
  - Plan sửa "sáu nhóm" thành "bảy nhóm có tệp sửa (A, B, C, D, E, F, G) và nhóm H không sửa tệp".
  - Chú thích hợp đồng trong cây tệp của plan sửa "[thư mục]" thành "[đường dẫn]".
- **C4 (LOW)**: T002 đòi `git status --short` **rỗng** sau `specify init`. Nếu có tệp git đang theo dõi bị đổi (ví dụ `CLAUDE.md`), không commit, báo điều phối.
- **E3 (LOW), ghi nhận**:
  - SC-007 (0 lệnh với hệ thống thật, 0 gói cài vào Python của máy) không có task đo riêng. Báo cáo T037 nêu như một cam kết, kèm `git status` và việc venv nằm ngoài repo.
  - Hai trường hợp biên "chữ rỗng" và "ghi chỗ không chép lỗi lúc đọc" có trong `contracts/ocr-nho.md` nhưng chưa có ca riêng. Nhóm C thêm nếu tiện (T013), không bắt buộc.

### R15b. Analyze lần 2 (`06b-analyze-lan-2-fable.md`, 23/11/2026)

- **C5 (MEDIUM), lý do khi dời dở dang**:
  - **Quyết định**: bên gọi (`truoc_chep`) xét `os.path.isdir(noi_la)` sau khi `xep` trả về hay ném lỗi. Thư mục đã được tạo thì luôn ghi tệp lý do; khi dở dang thì câu lý do thêm phần "gặp lỗi giữa chừng".
  - Lý do: đúng quy tắc "chuyển vào `Cho-xoa` và ghi lý do", kể cả khi lượt đi đường thất bại thì đóng.
  - `xep` giữ các tệp đã dời ở `noi_la`, không dời ngược. Dời ngược có thể lại hỏng giữa chừng, và để tệp lạ ở lại `NHO` thì chúng lại đi vào bộ lọc kiểm toàn bộ.
  - Sửa ở `contracts/truoc-chep.md` mục 2 (mục "Khi thư mục `noi_la` đã được tạo", bước 4), `contracts/ocr-nho.md` mục `xep`, `data-model.md` mục 2a, T022, T041.
- **C6 (LOW), trùng tên tệp lý do**:
  - **Quyết định**: tên `LY-DO.txt`, nếu đã có thì `LY-DO-2.txt`, `LY-DO-3.txt`…; mở ở chế độ chỉ tạo (`'x'`). `xep` cũng không ghi đè ở đích (`FileExistsError`).
  - Chọn cách kiểm tồn tại thay cho tách thư mục con (`noi_la/tep/...`), vì cách tách sẽ đổi bố cục mà bài nghiệm thu của nhóm B (T009, đang viết) đang khẳng định (`ocr-nho-la-*\…` kèm `LY-DO.txt`).
- **E4 (LOW), nhật ký sự kiện**:
  - **Quyết định**: thư mục `noi_la` đã được tạo thì ghi một dòng bằng `emit('backup', …)` (`may_chu/nen.py:343`). Đây là kênh nhật ký sự kiện mà phòng Sao Lưu dùng qua `bao` (`may_chu/sao_luu.py:228`).
  - Không phải cảnh báo: không `notify`, không vào `bo`. Không ghi tên tệp lạ; tên thư mục `noi_la` chỉ có mốc giờ.
- **F8 (LOW)**: thân `_chay_luot` trên `da37f48` là dòng 999-1057, dòng 1058 trống, dòng 1059 là chú thích mở phần thử khôi phục, `thu_khoi_phuc` ở 1060 (đo lại 23/11). Ghi "999-1058" ở `plan.md`, `tasks.md`, `contracts/truoc-chep.md`. Mốc cấm vẫn tính theo tên hàm.
- **F6, D1, C7, F5 (không thuộc lượt này)**:
  - F6: ghi nền vào từng đề bài giao, việc của điều phối; thay chữ ở T010, T011, T034 sau khi B, G xong.
  - D1: máy chủ tự dời tệp, đã ghi SO-BUOC cho anh Cường chọn (a) giữ hay (b) `noi_la=None`.
  - C7: bộ quét kho đi cả `Cho-xoa`, chỉ ghi nhận.
  - F5: số chỗ spec sửa tay, chờ anh Cường.
