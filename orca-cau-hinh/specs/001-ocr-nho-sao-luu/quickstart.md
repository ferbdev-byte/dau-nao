# Quickstart: kiểm chứng B7 (chữ OCR nhớ không đi theo sao lưu)

Hướng dẫn chạy để thấy kết quả. Không chứa mã cài đặt. Mọi lệnh chạy ở gốc worktree của nhánh `de-xuat/ocr-nho-sao-luu`.

Mọi thứ chỉ chạy trên **dữ liệu mẫu** trong thư mục tạm (`tests/khung.py`): không đụng kho thật, máy Host, Drive thật, không chạy rclone. Cập nhật 23/11/2026 theo checklist `checklists/bao-mat-sao-luu.md` (CHK019, CHK006, CHK023, CHK028, CHK031, CHK040).

## 0. Điều kiện

- Python của máy (máy này: 3.13.14; Host: 3.12.10). Không cài gì thêm vào Python của máy.
- Không cần rclone. Không cần pypdf, trừ việc phụ ở mục 5.

## 1. Cổng: chỗ hở có thật không (chỉ lớp `ChungMinhChoHo`)

Commit đầu của nhánh chỉ có tệp kiểm thử (`tests/loc_rclone.py`, `tests/test_loc_rclone.py`, `tests/test_ocr_sao_luu.py`), đặt trên `792ab5e`.

```text
git log --oneline -2                                    # commit kiểm thử ngay trên 792ab5e
python van-phong/test_server.py test_loc_rclone          # phải ĐẠT
python van-phong/test_server.py ChungMinhChoHo           # CỔNG: chỉ lớp này quyết định
python van-phong/test_server.py NghiemThuOcrSaoLuu       # chỉ lưu đầu ra, KHÔNG tính vào cổng
```

Lớp `ChungMinhChoHo` chỉ dùng những gì đã có ở `792ab5e` (research R8), nên trên bản gốc nó không thể lỗi vì thiếu hàm.

Cả tệp `tests/test_ocr_sao_luu.py` phải **nhập được** trên `792ab5e`, vì bộ chạy nhập mọi tệp `test_*.py` trước khi chọn lớp (`van-phong/test_server.py:24-25`). Tên chỉ có sau bản sửa chỉ được dùng bên trong thân bài kiểm (analyze C3, research R15).

Có năm bài:
- `test_doi_chung_co_chu_o_ca_hai_noi`: bên đối chứng.
- `test_cloud_khong_mang_chu_kho_mat`, `test_ngoai_khong_mang_chu_kho_mat`.
- `test_cloud_khong_mang_chu_ten_bi_mat`, `test_ngoai_khong_mang_chu_ten_bi_mat`.

Đọc cổng:

| Kết quả của `ChungMinhChoHo` | Nghĩa | Làm gì |
|---|---|---|
| Bài đối chứng ĐẠT. Có ít nhất một bài "không mang chữ" **HỎNG theo khẳng định** (FAIL, thông điệp nêu nơi nhận và tệp được chép có chữ đánh dấu, dự kiến dưới `Luu-tru/_Drive-ban/ocr-nho/`) | **Chỗ hở có thật** ở đúng nơi nhận và loại tài liệu đó | Làm tiếp nhóm C, D, E |
| Bài đối chứng ĐẠT. Mọi bài "không mang chữ" ĐẠT | **Chỗ hở không có thật** | Dừng theo FR-015: không sửa mã sản phẩm. Giữ `ChungMinhChoHo`, bỏ `NghiemThuOcrSaoLuu` khỏi nhánh, ghi lý do, cập nhật sổ |
| Bài đối chứng HỎNG, hay có bài nào ERROR | Bài kiểm hay môi trường sai: **chưa kết luận được** | Sửa bài kiểm, chạy lại cổng |

Dự kiến theo đọc mã (SUY LUẬN): cả bốn bài "không mang chữ" hỏng, bài đối chứng đạt.

`NghiemThuOcrSaoLuu` hỏng hay lỗi trên bản gốc là chuyện đương nhiên (chưa có hàm mới), không nói gì về chỗ hở.

Lưu đầu ra cả ba lệnh vào `C:\Users\CUONG\Orca-BaoLong\bang-chung\2026-11-23-ocr-sao-luu\`.

## 2. Bằng chứng ĐẠT sau bản sửa

```text
python van-phong/test_server.py test_loc_rclone test_ocr_sao_luu test_ocr_nho test_sao_luu_truoc test_sao_luu_ocr
```

`test_sao_luu_ocr` là tệp kiểm riêng của nhóm D (analyze E2, research R15).

Mọi bài **ĐẠT** (cả hai lớp của `test_ocr_sao_luu`). Các kịch bản phải có bài tương ứng:

| Kịch bản | Thấy gì |
|---|---|
| US1 1–4 (FR-001, FR-003), lớp `ChungMinhChoHo` | 0 tệp được chép chứa chữ của tài liệu kho mật hay tên giống bí mật, ở cả hai nơi. Bên đối chứng có chữ ở phần được chép. Bài không bị bỏ qua |
| US2 1–2 (FR-005, FR-006) | Như trên, với tài liệu đọc sau bản sửa: `Nhan-vien`, `Chung`, `Luu-tru`, trong kho mật, và tên thư mục giống bí mật |
| US2 3–4 (FR-007, FR-008, SC-003) | Xoá bộ nhớ của OCR (như khởi động lại), đọc lại: thợ giả không bị gọi thêm lần nào, cho cả tài liệu thường lẫn tài liệu kín. Ngăn kín có chữ của tài liệu kín |
| US2 5 (FR-008) | Cùng nội dung ở thư mục thường và trong kho mật, đọc theo cả hai thứ tự: chữ không ở phần được chép |
| US2 6 | Đổi chỗ vào kho mật, hay đổi tên sang tên giống bí mật (có dấu, và không dấu: sổ bỏ hẳn), rồi quét sổ lại: lượt kế tiếp không chép chữ |
| US3 1–3 (FR-012, SC-004) | Đặt sẵn tệp nhớ theo cách ghi của bản gốc (tên tính bằng `ocr._khoa_nho`) cho tài liệu kho mật, tên bí mật, tài liệu thường và một khoá không rõ nguồn. Sau lượt chép đầu: chỉ tệp của tài liệu thường còn ở phần được chép, và vẫn đọc được không cần OCR |
| US3 4 (FR-014) | Không có lệnh nào ngoài `copy` lên nơi nhận; lệnh chép giả ghi lại đủ mọi lệnh |
| Tệp lạ (CHK006, analyze F1) | Đặt một tệp tên khác mẫu và một thư mục lạ trong thư mục nhớ. Sau lượt chép:<br>• chúng không còn trong `NHO`;<br>• chúng nằm ở `_DAU-NAO/Cho-xoa/ocr-nho-la-*/…` với đúng nội dung cũ, kèm `LY-DO.txt`;<br>• bộ so cho thấy không nơi nào chép chúng, và bộ lọc kiểm toàn bộ dựng như `thu_kho.py:1083-1084` (luật bí mật cộng `loc` của nơi nhận) cũng không xét chúng;<br>• `bo` rỗng, không có cảnh báo gửi người điều hành, lời ghi "đã dời 2 tệp lạ sang Cho-xoa (không xoá)", không có tên.<br>Làm dời hỏng (thay `os.replace` ném lỗi): lượt đi đường thất bại thì đóng |
| Bản chép của sổ phiên bản Drive (analyze E1) | Viết `Luu-tru/_Drive-ban/so.json` mẫu, đọc OCR qua `Luu-tru/_Drive-ban/<2>/<SHA-256>.png`:<br>(a) có một chỗ `o.kho` tên giống bí mật thì chữ ở ngăn kín, không ở ngăn chung;<br>(b) mọi chỗ được chép thì chữ ở ngăn chung và đi theo sao lưu;<br>(c) SHA-256 không có trong sổ phiên bản thì chữ ở ngăn kín;<br>(d) sau lượt chép, bộ so đúng ở cả hai nơi nhận.<br>`so.json` cũ của kho tạm được trả lại |
| Tệp lý do và nhật ký khi dời (analyze lần 2: C5, C6, E4; nhóm D, `test_sao_luu_ocr`) | Với `ocr.xep` giả:<br>• (C5) `xep` tạo `noi_la`, dời một tệp rồi ném lỗi: `bo` là cả thư mục nhớ, nhưng `noi_la` vẫn có tệp lý do với câu "gặp lỗi giữa chừng";<br>• (C6) trong `noi_la` đã có `LY-DO.txt` (tệp lạ trùng tên): tệp đó giữ nguyên nội dung, tệp lý do của máy chủ là `LY-DO-2.txt`;<br>• (E4) có tệp được dời thì `emit` được gọi đúng một lần với loại `backup`, không có tên tệp lạ; không có `notify` nào.<br>Với `xep` thật (nhóm C, `test_ocr_nho`): đích đã có tệp cùng tên thì `FileExistsError`, không ghi đè |
| `kin_ocr` so gốc kho (analyze E2, nhóm D) | Trong `test_sao_luu_ocr`:<br>• khác hoa thường giữa đường dẫn và `KHO` vẫn là trong kho;<br>• khác ổ đĩa là ngoài kho, chỉ xét tên;<br>• `os.path.relpath` ném lỗi thì kín;<br>• `phien_ban.doc` ném lỗi thì kín;<br>• kho mật, tên bí mật có dấu và không dấu, tên thư mục bí mật thì kín |
| Chưa có gì để xếp (CHK028) | `NHO` trống hay chưa có: `truoc_chep` trả `bo` rỗng, không có lời về chữ nhớ, không băm tệp nào (đếm lần gọi băm bằng 0), không có cảnh báo gửi người điều hành |
| Chưa có sổ (CHK028, analyze F1) | Thư mục nhớ có mục mà `muc-luc.db` chưa có: `bo` là cả thư mục nhớ, không tệp nào bị chuyển, lời đúng câu ở `contracts/truoc-chep.md` mục 2 bước 2 (có "Chưa nên bấm Thử khôi phục…"). Có sổ rồi thì lượt kế tiếp xếp bình thường, `bo` rỗng |
| Chỉ tạo ngăn kín khi cần (CHK034) | Chỉ đọc tài liệu thường: tệp `muc-luc.db-ocr` không xuất hiện. Đọc một tài liệu kín: tệp xuất hiện |
| Ngăn kín hỏng (CHK027) | Ghi rác vào `muc-luc.db-ocr`, rồi đọc một tài liệu kín: có tệp `muc-luc.db-ocr-hong-…`, ngăn kín mới đọc được, không tệp nào bị xoá. Bộ so cho thấy tệp `…-hong-…` không được chép |
| FR-010 (CHK023) | Ngăn kín không có trong `srv.danh_muc_he_thong()`. Bộ luật cấm của Hỏi hệ thống có luật khớp `Nhat-ky/muc-luc.db-ocr`. Bộ so cho thấy ngăn kín không được chép ở nơi nào. Sau khi quét sổ, không dòng `tl` nào có đường dẫn dưới `_DAU-NAO`. Việc `_DAU-NAO` không bị đồng bộ trên Host: **CHƯA XÁC MINH** (mục 7) |
| FR-011 | Làm bước xếp hỏng (ví dụ cho `ocr.xep` ném lỗi): lượt chép vẫn chạy; bộ lọc của cả hai nơi có `- /Luu-tru/_Drive-ban/ocr-nho` và `- /Luu-tru/_Drive-ban/ocr-nho/**`; hồ sơ khác vẫn được chép; người điều hành nhận đúng lời thất bại thì đóng ở `contracts/truoc-chep.md` mục 2, không có tên tài liệu |
| Bất biến CHK031 | Lần lượt cho `ocr_lop`, `ocr.xep`, rồi cả `logerr` ném lỗi: `truoc_chep` không ném lỗi, lần nào cũng trả `bo` có `Luu-tru/_Drive-ban/ocr-nho` |
| Hợp đồng `truoc()` (nhóm E) | • `truoc()` trả chuỗi thì như cũ;<br>• trả `(chuỗi, [đường dẫn])` thì có hai luật bỏ cho mỗi đường dẫn ở mọi nơi nhận, đặt trước `loc`;<br>• ném lỗi thì như cũ;<br>• phần tử có **một đoạn** `..` (ví dụ `x/../y`), có `:`, có `/` đầu bị bỏ qua; `a..b/c` được nhận (analyze C1);<br>• (điều phối duyệt 23/11) phần tử có ký tự điều khiển (ví dụ `'a\n+ /**'`, `'a\rb'`) bị bỏ qua và `bao_loi` được gọi; trong tệp lọc không có dòng `+ /**` nào;<br>• phần tử không phải chuỗi (`None`, `5`) bị bỏ qua và `bao_loi` được gọi;<br>• `<n>` trong lời "Lượt này không chép <n> mục…" bằng số phần tử hợp lệ; mọi phần tử đều sai thì không có lời đó, và `bao_loi` được gọi cho từng phần tử;<br>• lời đó vào `canh`/`res` ngay sau khi gọi `truoc()`, trước vòng chép: cho lệnh chép giả ném lỗi thì lời vẫn có |
| FR-016 | Bốn hằng `BK_LOC`, `BK_TAI_TAO`, `BK_LOC_CLOUD`, `SENS` giống hệt bản gốc. So bằng `git diff 792ab5e -- van-phong/thienkhu/may_chu/nen.py`: không có dòng đổi |

## 3. Kiểm chung trước khi báo xong

```text
python van-phong/src/build.py
python van-phong/src/build.py --check
python van-phong/test_server.py
```

- `--check`: khớp. Bản này không đổi giao diện, nên `index.html` không đổi.
- `test_server.py`: mã thoát 0. Ghi số bài chạy, đạt, bỏ qua và lý do bỏ qua. Dự kiến bị bỏ qua vì máy không có rclone: `test_sao_luu_that`. Vì máy không có pypdf: 6 bài của `test_doc_mot_phan`.

## 4. Phần cần rclone thật (FR-028)

- `tests/test_sao_luu_that.py` có thêm mẫu, theo bảng phân loại mới:
  - `Luu-tru/_Drive-ban/ocr-nho/<2>/<khoá>.json` trong nhóm được chép;
  - `_DAU-NAO/Nhat-ky/muc-luc.db-ocr` trong nhóm không chép.
- Trên máy này bài đó **bị bỏ qua**. Ghi **CHƯA XÁC MINH** (lý do: không có rclone).
- `python cong-cu/dien-tap-phuc-hoi.py` không chạy được ở đây (`cong-cu/dien-tap-phuc-hoi.py:525-527`). Ghi **CHƯA XÁC MINH**, đây là điều kiện còn thiếu trước khi gộp. Công cụ không phải sửa vì mẫu của nó không sinh ngăn kín (research R6).
- Bộ so ở mục 1 đã đối chiếu các mẫu mới này mà không cần rclone. Đó là bằng chứng bổ sung, không thay cho rclone thật.

## 5. Việc phụ: bộ kiểm PDF scan với pypdf==7.1.0 (ngoài repo)

```text
python -m venv <thư mục tạm của worker>\venv-b7
<thư mục tạm của worker>\venv-b7\Scripts\python.exe -m pip install pypdf==7.1.0
<thư mục tạm của worker>\venv-b7\Scripts\python.exe van-phong/test_server.py test_doc_mot_phan test_tai_lieu test_khoi_phuc
```

- Ghi số bài chạy, đạt, hỏng, bỏ qua của từng bộ, kèm đầu ra.
- Bài hỏng chỉ ghi nhận, không sửa.
- Cài bị chặn thì ghi **CHƯA XÁC MINH** kèm lý do, không tìm đường khác.
- Ghi rõ đây là Python 3.13 của máy này, không phải 3.12 của Host.
- Không để tệp nào của venv trong repo: `git status --short` không có gì mới.

## 6. Rà an ninh (FR-024)

Đi qua `docs/ky-nang-dev/security-review/SKILL.md`, ghi đạt hay không từng mục áp được:

| Mục | Hỏi gì |
|---|---|
| Dữ liệu nhạy cảm | Chữ của tài liệu kín có rời máy chủ qua bản sao lưu không. Bằng chứng: mục 2 |
| Bí mật | Không thêm khoá, token, mật khẩu |
| Đầu vào là đường dẫn | `xep` chỉ đụng tệp nhớ đúng mẫu; tệp lạ không bị đụng. Luật bỏ thêm từ chối `..`, `:`, `/` đầu |
| SQL | Ngăn kín chỉ dùng tham số `?` |
| Nhật ký và lời báo | Không có tên hay đường dẫn tài liệu kín, kể cả tên tệp lạ. Chỉ có số đếm và đường dẫn ngăn |
| Đồng thời | Khoá luồng cho hai ngăn |
| Thất bại thì đóng | FR-011 và bất biến CHK031 |

## 7. Ghi trạng thái và việc phải kiểm trên Host trước khi triển khai (CHK040)

Tất cả mục trên là **ĐÃ KIỂM THỬ trên dữ liệu mẫu**.

Danh sách dưới đây đều **CHƯA XÁC MINH** và phải nằm trong báo cáo cuối (FR-026):
1. Bản đang chạy trên Host. PROJECT_CONTEXT ghi `09a6300`; thư mục nhớ chữ OCR trên đĩa mới có từ `0580f5e`. Host có thư mục `Luu-tru\_Drive-ban\ocr-nho` chưa, có bao nhiêu tệp.
2. Lượt xếp đầu tiên trên Host chuyển bao nhiêu tệp sang ngăn kín, và có tệp lạ không.
3. `_DAU-NAO` có bị chia sẻ qua Syncthing không (bất biến 7; ngăn kín dựa vào điều này).
4. Sao lưu trên Host đã từng chép `ocr-nho` lên nơi nhận chưa. Việc dọn bản cũ trên nơi nhận là **CHỜ ANH QUYẾT** (FR-014).
5. Lượt sao lưu đầu và lần thử khôi phục đầu sau khi triển khai đều đạt, không có lời báo "chưa xếp được chữ nhớ OCR".
6. `test_sao_luu_that` và `cong-cu/dien-tap-phuc-hoi.py` chạy trên máy có rclone.
7. Thời gian bước xếp và chi phí OCR lại trên Host.
