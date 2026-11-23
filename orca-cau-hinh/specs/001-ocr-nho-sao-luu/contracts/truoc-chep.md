# Hợp đồng: bước trước lượt chép và luật bỏ thêm của một lượt

Hai phía:
- `van-phong/thienkhu/phong/thu_kho.py` (`ThuKho._chay_luot`): nhóm E.
- `van-phong/thienkhu/may_chu/sao_luu.py` (`truoc_chep`, `kin_ocr`, `ocr_lop`, `giu_chung`) và `van-phong/thienkhu/may_chu/tai_lieu.py`: nhóm D.

Thiết kế: `research.md` R3, R4, R5, R6. Cập nhật 23/11/2026 theo CHK006, CHK027, CHK028, CHK031.

## 1. `ThuKho(truoc=...)`: giá trị `truoc()` trả về

| `truoc()` trả | `ThuKho._chay_luot` làm |
|---|---|
| Chuỗi (kiểu cũ) | Như bản `792ab5e`: chữ vào trường `truoc` của mỗi lượt, cắt 200 ký tự |
| `(chuỗi, danh sách)` | Chuỗi như trên. Mỗi phần tử của danh sách là một đường dẫn (thư mục hay tệp) tính từ gốc kho, viết bằng `/`, không có `/` đầu, không có `..`. Thêm **hai** luật `- /<thoat(p)>` và `- /<thoat(p)>/**` vào bộ lọc của **mọi** nơi nhận trong lượt đó, đặt cùng chỗ với luật bí mật, **trước** `loc` |
| Ném lỗi | Như bản `792ab5e`: gọi `bao_loi()`, chữ là "chưa chụp được sổ mục lục, xem server.log", không có luật bỏ thêm. **Dòng này chỉ dành cho bên gọi khác**: `truoc_chep` của máy chủ không bao giờ ném lỗi (mục 2, bất biến) |

Phần tử không hợp lệ thì bỏ qua và gọi `bao_loi()`, mỗi phần tử sai một lần. Không hợp lệ là:
- **không phải chuỗi** (ví dụ `None`, số);
- rỗng;
- có **ký tự điều khiển**, tức ký tự có mã dưới U+0020, gồm `\n`, `\r`, `\t`. Lý do: một `\n` trong phần tử cho phép chèn cả một dòng luật (ví dụ `+ /**`) vào tệp lọc, làm bộ lọc chép **thêm** thứ không được chép;
- có một **đoạn** đường dẫn (giữa hai dấu `/` hay `\`) đúng bằng `..`;
- có `:`;
- bắt đầu bằng `/` hay `\`.

Hai mục "không phải chuỗi" và "ký tự điều khiển" do điều phối duyệt ngày 23/11/2026 cho nhóm E (T017, T018).
- Chuỗi con `..` trong tên (ví dụ `a..b`) vẫn hợp lệ (sửa theo analyze C1).
- Không phần tử nào được làm bộ lọc chép **thêm** thứ gì.
- `truoc_chep` của máy chủ chỉ đưa ra đúng đường dẫn cố định `Luu-tru/_Drive-ban/ocr-nho`, nên không bao giờ đưa ra phần tử bị từ chối.

Danh sách có **ít nhất một phần tử hợp lệ** thì:
- thêm một mục vào `canh` (và `res`): "Lượt này không chép <n> mục theo bước trước lượt chép: <chuỗi>".
  - `<n>` là **số phần tử hợp lệ**; phần tử bị bỏ qua không tính.
  - Ở đây dùng chuỗi đầy đủ; chỉ trường `truoc` của sổ lượt chép mới bị cắt 200 ký tự.
  - Mục này được thêm **ngay sau khi gọi `truoc()`** (cùng lúc kiểm các phần tử), **trước vòng chép** các nơi nhận. Nhờ vậy lời vẫn có kể cả khi vòng chép sau đó gặp lỗi.
- Danh sách rỗng, hay **mọi phần tử đều sai**: không có lời cảnh báo này, không có luật bỏ thêm. `bao_loi()` vẫn được gọi cho từng phần tử sai.
- người điều hành nhận qua `self.nhan('Sao lưu: ' + ...)` (`thu_kho.py:993-994`), cùng kiểu với cảnh báo hàng rào quyền (`thu_kho.py:980-983`).

Lời báo bằng tiếng Việt, lời thường. `ThuKho` không thêm tên tệp nào vào lời: chỉ có số mục và chuỗi do `truoc()` soạn. Lượt vẫn tính đạt hay hỏng theo mã thoát của rclone như cũ.

Không đổi phần thử khôi phục, theo FR-019: hàm `thu_khoi_phuc` và mọi hàm sau nó (`_thu_tep`, `_kiem_toan_bo`, `_thu_lam`). Trên nền `da37f48` phần này bắt đầu ở `thu_kho.py:1060` (trên `792ab5e` là `:996`). Chỉ sửa hàm `ThuKho._chay_luot` (`da37f48`: dòng 999-1058). Mốc tính theo tên hàm, không theo số dòng.

## 2. `may_chu/sao_luu.truoc_chep() -> (chu, bo)`

Hai phần, mỗi phần một khối bắt lỗi riêng.

**Phần 1, xếp chữ nhớ OCR.** Theo thứ tự (CHK028):

1. `ocr.NHO` là `None`, hay `ocr.co_muc()` sai (thư mục chưa có hay không có mục nào): bỏ qua. Không lập bảng, không lời, không có gì trong `bo`.
2. Tệp `os.path.join(LOG_DIR, 'muc-luc.db')` chưa có:
   - `bo = ['Luu-tru/_Drive-ban/ocr-nho']`;
   - lời (có việc cần làm, sửa theo analyze F1): "Chưa có sổ mục lục nên chưa xếp được chữ nhớ OCR; lượt này không chép thư mục chữ nhớ OCR. Máy chủ tự xếp ở lượt sau khi sổ đã có. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này."
3. Còn lại:
   - `lop = ocr_lop()`;
   - `noi_la = os.path.join(KHO, '_DAU-NAO', 'Cho-xoa', 'ocr-nho-la-' + time.strftime('%Y%m%d-%H%M%S'))`;
   - `kq = ocr.xep(lambda k: giu_chung(lop, k), noi_la)`;
   - `bo` rỗng;
   - lời: "đã xếp chữ nhớ OCR (giữ <giu>, chuyển <chuyen> sang chỗ không chép)". Thêm "; đã dời <da_doi> tệp lạ sang Cho-xoa (không xoá)" khi có. Thêm "; xoá <xoa_hong> tệp nhớ hỏng" khi có.
   - Không có lời cảnh báo gửi người điều hành, vì `bo` rỗng.
   - **Tệp lý do và dòng nhật ký** (sửa theo analyze lần 2: C5, C6, E4): làm theo mục "Khi thư mục `noi_la` đã được tạo" dưới đây.
4. **Mọi lỗi** ở các bước 1 đến 3, kể cả dời tệp lạ không được và ghi tệp lý do không được:
   - nếu thư mục `noi_la` đã được tạo (dời dở dang rồi lỗi), vẫn làm mục "Khi thư mục `noi_la` đã được tạo" trước, trong một khối bắt lỗi riêng; hỏng thì bỏ qua;
   - `bo = ['Luu-tru/_Drive-ban/ocr-nho']`;
   - lời **thất bại thì đóng**, đúng từng chữ: "Chưa xếp được chữ nhớ OCR (xem server.log) nên lượt này không chép thư mục chữ nhớ OCR; các hồ sơ khác vẫn chép. Máy chủ tự thử lại ở lượt sau. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.";
   - gọi `logerr()` trong một khối bắt lỗi riêng: `logerr()` hỏng thì bỏ qua.

**Khi thư mục `noi_la` đã được tạo** (sửa theo analyze lần 2). Xét bằng `os.path.isdir(noi_la)` sau khi `xep` trả về **hay ném lỗi**; `xep` chỉ tạo thư mục này khi bắt đầu dời tệp lạ đầu tiên.

- **C5, ghi lý do cả khi dở dang**: luôn ghi một tệp lý do trong `noi_la`, dù `xep` trả về bình thường hay đã dời một phần rồi ném lỗi.
  - Câu khi xong: "Tệp lạ trong thư mục chữ nhớ OCR (Luu-tru\_Drive-ban\ocr-nho), không do máy chủ ghi. Dời ra để không đi theo bản sao lưu; không xoá."
  - Câu khi dở dang thêm: " Lượt dời này gặp lỗi giữa chừng (xem server.log): các tệp còn lại vẫn ở thư mục chữ nhớ OCR, lượt sau máy chủ dời tiếp."
- **C6, không ghi đè**: tên tệp lý do là `LY-DO.txt`. Nếu đã có tệp tên đó (ví dụ một tệp lạ tên `LY-DO.txt` vừa được dời vào), dùng `LY-DO-2.txt`, `LY-DO-3.txt`, … tên đầu tiên còn trống.
  - Mở tệp ở chế độ chỉ tạo (`'x'`), không bao giờ ghi đè.
  - Không đổi tên hay sửa tệp lạ nào.
- **E4, một dòng nhật ký sự kiện**: ghi bằng `emit('backup', …)` (`may_chu/nen.py:343`, đúng kênh nhật ký sự kiện mà phòng Sao Lưu đang dùng qua `bao`). Đây **không** phải cảnh báo: không gọi `notify`, không thêm vào `bo`.
  - Câu khi xong: "Phòng Sao Lưu: đã dời <da_doi> tệp lạ khỏi thư mục chữ nhớ OCR sang _DAU-NAO\Cho-xoa\<tên thư mục noi_la> (không xoá, xem tệp lý do trong đó)".
  - Câu khi dở dang: "Phòng Sao Lưu: dời dở dang tệp lạ khỏi thư mục chữ nhớ OCR sang _DAU-NAO\Cho-xoa\<tên thư mục noi_la> rồi gặp lỗi (không xoá, xem tệp lý do trong đó và server.log)".
  - Không ghi tên tệp lạ nào; tên thư mục `noi_la` chỉ có mốc giờ.
- Ghi tệp lý do hay nhật ký hỏng thì gọi `logerr()` trong khối bắt lỗi riêng. Ở bước 3 điều này đưa lượt sang bước 4 (thất bại thì đóng); ở bước 4 thì bỏ qua.

**Phần 2, chụp sổ mục lục.** Như bản `792ab5e` (`tai_lieu.chup(..., bo=khong_vao_anh)`).
- Có sổ: "đã chụp sổ mục lục (<n> tài liệu)".
- Chưa có: "chưa có sổ mục lục".
- Lỗi: gọi `logerr()`, lời đúng câu "chưa chụp được sổ mục lục, xem server.log".

`chu` là lời của phần 1 (nếu có) và lời của phần 2, nối bằng "; ".

**Bất biến (CHK031):**
- `truoc_chep` không bao giờ ném lỗi.
- Mọi lỗi trong phần 1, kể cả lỗi lúc lập bảng nối, lúc `xep`, lúc ghép lời và lúc gọi `logerr()`, đều cho ra `bo` có `'Luu-tru/_Drive-ban/ocr-nho'`.
- Lời không bao giờ có tên hay đường dẫn tài liệu, kể cả tên tệp lạ.
- `bo` chỉ có thể là rỗng hay đúng `['Luu-tru/_Drive-ban/ocr-nho']`.
- Thư mục `noi_la` đã được tạo thì luôn có ít nhất một tệp lý do do máy chủ ghi, và không tệp nào trong đó bị ghi đè (analyze lần 2, C5, C6).

Kiểm bằng bài riêng (quickstart mục 2).

## 3. `may_chu/sao_luu.kin_ocr(duong) -> bool`

Luật ở `data-model.md` mục 3, gồm cả cách so gốc kho. Máy chủ đặt `ocr.KIN = lambda p: mc.sao_luu.kin_ocr(p)` (gọi theo tên phần lúc chạy, như cách các phần khác của `may_chu` gọi nhau). Đặt ở `may_chu/tai_lieu.py` ngay cạnh `_ocr.NHO`, cùng với `_ocr.NHO_KIN = TL_DB + '-ocr'`.

## 4. `may_chu/sao_luu.ocr_lop() -> dict` và `giu_chung(lop, khoa) -> bool`

- `ocr_lop()` đọc sổ mục lục (chỉ đọc, `mode=ro`) và sổ phiên bản Drive như `data-model.md` mục 4.
  - Chỉ được gọi khi sổ mục lục có tồn tại (mục 2, bước 2).
  - Không đọc được sổ thì **ném lỗi**; `truoc_chep` đi đường thất bại thì đóng.
  - Sổ phiên bản đọc không được thì `phien_ban.doc` trả sổ rỗng; tài liệu Drive coi như chưa biết.
- `giu_chung(lop, khoa)` là phần thuần: đúng khi và chỉ khi `lop.get(khoa[:64])` không rỗng và mọi giá trị đều đúng.
- Mã băm SHA-256 nhớ trong bộ nhớ theo `(duong, mtime, size)`. Không ghi ra đĩa.
