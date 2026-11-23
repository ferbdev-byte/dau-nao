# Hợp đồng: `van-phong/thienkhu/ocr.py`, hai ngăn chữ nhớ

Nhóm C viết phía `ocr.py`. Nhóm D (máy chủ) và nhóm B (kiểm thử tích hợp) chỉ dựa vào những gì ghi ở đây. Thiết kế: `research.md` R2, R4, R6; `data-model.md` mục 2, 2a và 6. Cập nhật 23/11/2026 theo CHK006, CHK027, CHK034.

## Biến do máy chủ đặt

| Tên | Kiểu | Mặc định | Ý nghĩa |
|---|---|---|---|
| `NHO` | đường dẫn hay `None` | `None` | Ngăn chung, đã có. `None`: không dùng ngăn nào trên đĩa (cả ngăn kín), chỉ nhớ trong bộ nhớ |
| `NHO_KIN` | đường dẫn hay `None` | `None` | **Mới.** Tệp SQLite của ngăn kín. Máy chủ đặt `TL_DB + '-ocr'` |
| `KIN` | hàm `(duong) -> bool` hay `None` | `None` | **Mới.** `True`: chữ đọc từ tệp này thuộc loại không được chép. `None`: mọi tệp là thường (hành vi như hôm nay). Hàm ném lỗi thì coi là `True` |

## Ngăn kín: tạo, đọc, hỏng

- **Chỉ tạo khi cần (CHK034)**: tệp `NHO_KIN` chỉ được tạo lần đầu có chữ kín cần ghi. Đó là lúc đọc một tài liệu kín mà chữ chưa có trong ngăn kín, hay lúc `xep` chuyển một mục. Đọc lúc tệp chưa có thì coi như rỗng: **không** gọi `sqlite3.connect` lên tệp chưa có.
- **Tệp hỏng (CHK027)**: `sqlite3.DatabaseError` mà không phải "database is locked".
  - Đổi tên tệp (và tệp `-journal` đi kèm nếu có) thành `<NHO_KIN>-hong-<NămThángNgày-GiờPhútGiây>`.
  - Ngăn kín coi như rỗng; lần ghi kín kế tiếp tạo tệp mới.
  - Không xoá. Tên mới vẫn khớp luật bỏ `muc-luc.db*`.
  - Đổi tên mà hỏng thì ném lỗi (lúc `xep`), hay chỉ giữ trong bộ nhớ (lúc đọc).
- **Đang khoá** (`database is locked`): lúc đọc coi như chưa nhớ; lúc ghi ném lỗi. Không đổi tên.

## Hàm giữ nguyên chữ ký và kết quả

- `doc(duong, trang=3) -> str` và `doc_kem(duong, trang=3) -> (str, int)`: cùng giá trị trả về như bản `792ab5e`, cùng số lần gọi thợ. Chỉ đổi **chỗ nhớ** (FR-018).
- Tìm chữ đã nhớ theo thứ tự: bộ nhớ, ngăn kín (khi `NHO` và `NHO_KIN` đều có, và tệp kín có tồn tại), ngăn chung.
- `KIN(duong)` đúng:
  - Chữ (tìm thấy hay mới đọc) được bảo đảm nằm trong ngăn kín.
  - Nếu ngăn chung có tệp của khoá đó thì xoá sau khi ghi kín xong.
  - Không bao giờ ghi vào ngăn chung.
  - `NHO_KIN` là `None`, hay ghi kín hỏng: chỉ giữ trong bộ nhớ, và tệp chung (nếu có) để nguyên cho bước xếp trước lượt chép làm lại.
- `KIN(duong)` sai:
  - Như hôm nay, ghi ngăn chung khi chưa có ở đâu.
  - Khoá đang ở ngăn kín thì dùng, không ghi gì thêm.

## Hàm mới

### `co_muc() -> bool`

`True` khi `NHO` có và thư mục nhớ có ít nhất một mục, kể cả tệp lạ. Bước trước lượt chép dùng hàm này để bỏ qua phần xếp khi không có gì (CHK028). Không đọc nội dung tệp nào.

### `xep(giu_chung, noi_la=None) -> dict`

Xếp lại ngăn chung trước một lượt chép. Cập nhật theo analyze F1: tham số `noi_la` mới, và `xep` dời tệp lạ.

- `giu_chung(khoa) -> bool` do máy chủ đưa vào.
- **Tệp nhớ** (`data-model.md` mục 2a; tên thư mục 2 ký tự so không phân biệt hoa thường) có khoá mà `giu_chung` sai:
  - đọc được thì chuyển sang ngăn kín: ghi kín xong rồi xoá tệp chung;
  - không đọc được (JSON hỏng, `.tam` ghi dở) thì xoá.
- **Tệp lạ**: không đọc nội dung, không chuyển sang ngăn kín, không xoá. Không theo lối tắt; thư mục lạ là một mục, không đi vào trong.
  - Có `noi_la` (đường dẫn một thư mục, máy chủ đưa vào): dời từng tệp lạ sang `noi_la/<đường dẫn tương đối trong NHO>` bằng `os.replace`, tạo thư mục cha khi cần. `noi_la` chỉ được tạo khi có ít nhất một tệp lạ.
  - **Không ghi đè ở đích** (analyze lần 2, C6): trước mỗi lần dời, đích đã có tệp hay thư mục cùng tên thì ném `FileExistsError`, không dời mục đó.
  - `xep` không ghi tệp nào khác vào `noi_la`. Tệp lý do do máy chủ ghi (`contracts/truoc-chep.md` mục 2).
  - `noi_la` là `None`: để nguyên, chỉ liệt kê.
- Trả về `{'giu': n, 'chuyen': n, 'xoa_hong': n, 'la': [đường dẫn tính từ NHO, viết bằng '/'], 'da_doi': n}`:
  - `giu`: số tệp được giữ ở ngăn chung;
  - `chuyen`: số tệp đã chuyển sang ngăn kín;
  - `xoa_hong`: số tệp hỏng đã xoá;
  - `la`: danh sách tệp lạ thấy được;
  - `da_doi`: số tệp lạ đã dời.
- `NHO` là `None` hay chưa có thư mục: trả về các số 0 và `la` rỗng, không lỗi.
- **Ném lỗi** (`OSError`, `sqlite3.Error`) khi:
  - không ghi được vào ngăn kín (sau khi đã thử đổi tên tệp hỏng);
  - không xoá được một tệp phải bỏ;
  - `NHO_KIN` là `None` mà có tệp phải chuyển;
  - có `noi_la` mà dời một tệp lạ không được.

  Khi đó tệp chung **không bị xoá** nếu chưa ghi kín được.

  **Dời dở dang** (analyze lần 2, C5):
  - các tệp lạ đã dời trước lúc lỗi vẫn nằm ở `noi_la`, không dời ngược;
  - thư mục `noi_la` còn đó;
  - các tệp lạ chưa dời vẫn ở `NHO` cho lượt sau.

  Bên gọi biết có dở dang hay không bằng `os.path.isdir(noi_la)`, và ghi tệp lý do theo `contracts/truoc-chep.md` mục 2.
- Không ghi nhật ký có đường dẫn tài liệu: hàm không biết tài liệu nào, chỉ biết khoá.

## Đồng thời

Mọi thao tác trên hai ngăn đĩa (đọc, ghi, chuyển, `xep`) đi qua **một khoá luồng riêng** của `ocr.py`. Đây là khoá mới, khác `_khoa` của thợ, để không chặn việc đọc OCR lâu.

## Bất biến kiểm được

1. Sau `doc_kem(p)` với `KIN(p)` đúng, không tệp nào trong `NHO` chứa chữ vừa đọc.
2. Sau `xep(g)` không lỗi, mọi tệp nhớ còn trong `NHO` đều có `g(khoa)` đúng. Mọi tệp lạ có trong `la`. Với `xep(g, noi_la)` không lỗi, `NHO` không còn tệp lạ nào, và mỗi tệp lạ nằm ở `noi_la` với đúng nội dung cũ.
3. `NHO` là `None` thì `doc_kem` không tạo tệp nào trên đĩa.
4. Chưa có chữ kín nào cần ghi thì tệp `NHO_KIN` không tồn tại.
5. Tệp kín hỏng thì sau lần ghi kín kế tiếp có một tệp `…-hong-…` và một tệp kín mới đọc được; không tệp nào bị xoá.
