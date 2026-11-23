# Data Model: Chữ OCR đã nhớ không đi theo bản sao lưu (B7)

Phase 1 của `/speckit-plan`. Căn cứ thiết kế: `research.md` R2, R3, R4, R5, R6. Cập nhật ngày 23/11/2026 theo checklist `checklists/bao-mat-sao-luu.md` (các mục CHK006, CHK015, CHK027, CHK028, CHK034).

## 1. Chữ nhớ OCR

Kết quả một lần OCR, dùng lại cho mọi tài liệu cùng nội dung. Đây là cái đã có, không đổi.

| Trường | Kiểu | Ý nghĩa | Luật |
|---|---|---|---|
| `khoa` | chuỗi | `<SHA-256 nội dung tệp>-<số trang xin đọc>-<8 ký tự mã bộ đọc>` (`ocr.py:124-130`) | Đúng mẫu `^[0-9a-f]{64}-\d+-[0-9a-f]{8}$` |
| `chu` | chuỗi | Chữ đọc được, có thể rỗng | Không đổi cách đọc (FR-018) |
| `da` | số nguyên | Số trang thật sự đã đọc | Không đổi (FR-018) |

Phần `SHA-256` của khoá dùng để nối chữ nhớ với tài liệu (mục 4).

## 2. Ngăn chứa chữ nhớ

| Ngăn | Ở đâu | Định dạng | Nơi nhận nào chép |
|---|---|---|---|
| Bộ nhớ | Trong tiến trình máy chủ (`ocr._nho`, tối đa `NHO_RAM` mục) | Từ điển | Không nơi nào. Mất khi khởi động lại |
| **Ngăn chung** | `<kho>\Luu-tru\_Drive-ban\ocr-nho\<2 ký tự đầu>\<khoa>.json` (đã có, `may_chu/tai_lieu.py:13`) | Mỗi mục một tệp JSON `{"chu": ..., "da": ...}`, ghi qua `<tệp>.tam` rồi đổi tên | Cloud và ổ ngoài, như hôm nay (FR-007). Riêng tệp lạ thì không chép (mục 2a) |
| **Ngăn kín** (mới) | `<kho>\_DAU-NAO\Nhat-ky\muc-luc.db-ocr` (`TL_DB + '-ocr'`) | SQLite, một bảng: `nho(khoa TEXT PRIMARY KEY, chu TEXT NOT NULL, da INTEGER NOT NULL)`. Chỉ gọi bằng tham số `?`. Không dùng WAL; tệp nhật ký tạm `muc-luc.db-ocr-journal` cũng khớp luật bỏ | **Không nơi nào** (`nen.py:147`: `/_DAU-NAO/Nhat-ky/muc-luc.db*`) |

Thứ tự đọc: bộ nhớ, rồi ngăn kín, rồi ngăn chung.

Ngăn kín không chứa đường dẫn hay tên tài liệu nào, chỉ có khoá (mã băm) và chữ.

**Ngăn kín chỉ được tạo khi cần (CHK034).** Tệp `muc-luc.db-ocr` chỉ được tạo lần đầu có chữ kín cần ghi. Đọc lúc tệp chưa có thì coi như rỗng, không tạo tệp.

**Ngăn kín hỏng (CHK027).** SQLite báo `DatabaseError` mà không phải "đang khoá":
- máy chủ đổi tên tệp thành `muc-luc.db-ocr-hong-<NămThángNgày-GiờPhútGiây>`, rồi tạo ngăn kín mới khi cần ghi;
- tên mới vẫn khớp `muc-luc.db*` và `muc-luc*`: không chép, Hỏi hệ thống không đọc;
- không xoá.

### 2a. Tệp nhớ và tệp lạ trong ngăn chung (CHK006)

- **Tệp nhớ** là tệp trong `NHO\<2 ký tự thập lục phân>\` (tên thư mục so không phân biệt hoa thường), có tên `<khoa>.json` hay `<khoa>.json.tam` đúng mẫu, và 2 ký tự của thư mục trùng 2 ký tự đầu của khoá.
- **Tệp lạ** là mọi thứ khác trong `NHO`: tệp ở gốc `NHO`, thư mục con khác tên, tệp trong thư mục con mà tên khác mẫu.
  - Máy chủ không đọc nội dung, không chuyển sang ngăn kín, không xoá tệp lạ.
  - **Máy chủ dời tệp lạ** (sửa theo analyze F1) sang `<kho>\_DAU-NAO\Cho-xoa\ocr-nho-la-<NămThángNgày-GiờPhútGiây>\<đường dẫn tương đối trong NHO>`. Dời ở bước trước lượt chép, bằng `os.replace`, kèm tệp `LY-DO.txt`.
    - Ở đó tệp lạ không nơi nhận nào chép (`- /_DAU-NAO/**`), kiểm toàn bộ của thử khôi phục không xét, Hỏi hệ thống không đọc (`HT_CAM`).
    - Lời của lượt chép ghi số tệp đã dời, không ghi tên.
    - Dời không được thì lượt đó bỏ cả thư mục nhớ (mục 5).
    - Bổ sung theo analyze lần 2:
      - **C5**: thư mục `ocr-nho-la-<lúc>` đã được tạo thì luôn có tệp lý do, kể cả khi dời dở dang rồi lỗi. Các tệp đã dời ở lại đó, tệp chưa dời ở lại `NHO` cho lượt sau.
      - **C6**: tệp lý do không bao giờ ghi đè. Tên là `LY-DO.txt`, hoặc `LY-DO-2.txt`, `LY-DO-3.txt`… nếu đã có tệp tên đó, mở ở chế độ chỉ tạo. `xep` cũng không ghi đè ở đích.
      - **E4**: mỗi lần có thư mục `ocr-nho-la-*` được tạo, nhật ký sự kiện có một dòng (`emit('backup', …)`, không phải cảnh báo). Dòng đó ghi số tệp và tên thư mục, không ghi tên tệp.
  - Thư mục lạ được tính là một mục và được dời cả thư mục.

## 3. Loại chép của tài liệu

Với bản này hai nơi nhận dùng **cùng một** luật cho chữ OCR (Clarifications câu 1), nên loại chép quy về một giá trị đúng/sai:

- **được chép**: `not khong_vao_anh(đường dẫn, khu)` (`may_chu/sao_luu.py:103-107`).
- **không được chép**: kho mật (`khu == 'mat'` hay đường dẫn dưới `Luu-tru/Mat`), hoặc có một phần đường dẫn giống bí mật (`sensitive_path`, `nen.py:292-298`, so sau khi bỏ dấu).

Phân loại một **lần đọc OCR** (`kin_ocr(đường dẫn tuyệt đối)`, research R4):

| Tệp được đọc | Loại |
|---|---|
| Trong kho, không phải bản chép của sổ phiên bản | `khong_vao_anh(đường dẫn tương đối)` |
| Bản chép của sổ phiên bản `Luu-tru/_Drive-ban/<2>/<SHA-256><đuôi>` | Thường khi sổ phiên bản có ít nhất một phiên bản mang SHA-256 đó **và** mọi chỗ `o[].kho` của các phiên bản ấy đều được chép. Mọi trường hợp khác: kín |
| Ngoài kho | `khong_vao_anh(đường dẫn tuyệt đối)`, tức chỉ xét tên |
| Nằm trong kho mà không tính được đường dẫn tương đối, hay phân loại ném lỗi | Kín |

"Trong kho" được xác định thế này (CHK015):
- so `normcase(abspath(p))` với `normcase(abspath(KHO))` bằng `commonpath`;
- khác ổ đĩa thì là ngoài kho.

## 4. Bảng nối nội dung với tài liệu (chỉ trong bộ nhớ)

Lập ở bước trước lượt chép (research R5), **chỉ khi** ngăn chung có ít nhất một mục và sổ mục lục có tồn tại (thứ tự ở mục 5). Không ghi ra đĩa.

- `{SHA-256: [được chép? của từng tài liệu đã biết có nội dung đó]}`. Nguồn:
  - **Sổ mục lục** (`<kho>\_DAU-NAO\Nhat-ky\muc-luc.db`, mở chỉ đọc):
    - Lấy các dòng `tl(duong, khu)` có đuôi `.pdf` hay trong `ocr.DUOI_ANH`, cỡ tệp không quá `ocr.TOI_DA_ANH`, và tệp còn trên đĩa.
    - SHA-256 tính từ tệp, nhớ trong bộ nhớ theo `(duong, giờ sửa, cỡ)`.
    - Giá trị: `not khong_vao_anh(duong, khu)`.
  - **Sổ phiên bản Drive** (`<kho>\Luu-tru\_Drive-ban\so.json`, `phien_ban.doc`):
    - Với mỗi `tep[*].ban[*]`, lấy `sha` và các `o[*].kho`.
    - Mỗi chỗ cho một giá trị `not khong_vao_anh(o.kho)`.
- Luật giữ (`giu_chung(khoa)`): đúng khi và chỉ khi `SHA-256(khoa)` có trong bảng và mọi giá trị đều đúng. Đây là FR-009.

## 5. Kết quả bước trước lượt chép

`truoc_chep()` trả về `(chu, bo)` và **không bao giờ ném lỗi** (bất biến CHK031).

Thứ tự của phần xếp chữ nhớ (CHK028):

| Tình trạng | Lập bảng | `bo` | Lời |
|---|---|---|---|
| `ocr.NHO` là `None`, thư mục nhớ chưa có, hay có mà không có mục nào | Không | Rỗng | Không có lời về chữ nhớ |
| Có mục, nhưng tệp `muc-luc.db` chưa có | Không | `['Luu-tru/_Drive-ban/ocr-nho']` | "Chưa có sổ mục lục nên chưa xếp được chữ nhớ OCR; lượt này không chép thư mục chữ nhớ OCR. Máy chủ tự xếp ở lượt sau khi sổ đã có. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này." |
| Có mục, có sổ, xếp xong (kể cả dời tệp lạ xong) | Có | Rỗng | "đã xếp chữ nhớ OCR (giữ x, chuyển y sang chỗ không chép)"; thêm "; đã dời z tệp lạ sang Cho-xoa (không xoá)" khi có; thêm "; xoá t tệp nhớ hỏng" khi có |
| Bất kỳ lỗi nào trong phần xếp, kể cả dời tệp lạ không được | Có thể dở | `['Luu-tru/_Drive-ban/ocr-nho']` | Lời thất bại thì đóng (`contracts/truoc-chep.md` mục 2) |

`bo` của máy chủ chỉ có thể là rỗng hay đúng `['Luu-tru/_Drive-ban/ocr-nho']` (sửa theo analyze F1, C1).

- `chu`: lời tiếng Việt cho sổ lượt chép (trường `truoc`, cắt 200 ký tự ở `thu_kho.py:942-943`). Gồm kết quả xếp chữ nhớ và kết quả chụp sổ mục lục. Không có tên hay đường dẫn tài liệu nào.
- `bo`: đường dẫn tính từ gốc kho, viết bằng `/`, phải bỏ ở cả hai nơi nhận **trong lượt này**.

Hợp đồng đầy đủ: `contracts/truoc-chep.md`.

## 6. Chuyển trạng thái của một chữ nhớ

```text
(chưa có) ──đọc tài liệu thường──▶ NGĂN CHUNG
(chưa có) ──đọc tài liệu kín─────▶ NGĂN KÍN
NGĂN CHUNG ──đọc tài liệu kín cùng nội dung (lúc đọc)──────────────▶ NGĂN KÍN
NGĂN CHUNG ──bước trước lượt chép: giu_chung(khoa) sai────────────▶ NGĂN KÍN
NGĂN KÍN ──(không có đường quay lại chung; FR-012 không bắt buộc)──▶ NGĂN KÍN
NGĂN KÍN (tệp hỏng) ──đổi tên tệp hỏng, tạo tệp mới──▶ (chữ cũ không dùng; OCR lại khi cần)
```

Quy tắc khi chuyển:
- Ghi vào ngăn kín xong mới xoá tệp ở ngăn chung.
- Ghi kín hỏng thì không xoá. Lúc đọc: tệp chung còn đó, và bước trước lượt chép sẽ làm lại. Lúc xếp: ném lỗi, và lượt đó bỏ cả thư mục nhớ (FR-011).
- **Chỉ được xoá** một tệp nhớ ở ngăn chung khi nó không đọc ra được (JSON hỏng, `.tam` ghi dở) **và** khoá của nó không được giữ ở chung (research R6). Không còn cách nào khác để chữ trong đó khỏi đi theo sao lưu, và máy chủ cũng không bao giờ đọc những tệp này.
- Tệp lạ không bao giờ bị xoá, chỉ được dời sang `Cho-xoa` kèm `LY-DO.txt` (mục 2a).
- Chữ đọc từ tài liệu kín không bao giờ được ghi vào ngăn chung, kể cả tạm. Ghi kín hỏng thì chỉ giữ trong bộ nhớ.
- `ocr.NHO` là `None` (chỉ nhớ trong bộ nhớ) thì không dùng ngăn nào trên đĩa, kể cả ngăn kín. Đây là nghĩa của `NHO` ghi ở `ocr.py:24`.
