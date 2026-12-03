# Mẫu giao diện Bàn Việc (B24)

Bản máy đọc được của bảng kê chức năng Bàn Việc và các danh sách mà bài kiểm B24 (`tests/test_b24_*.py`) đọc. Thiết kế: `specs/028-b24-lam-lai-ui-tram/research.md` mục R-04 (thư mục `specs/` không nằm trong git).

## Dặn người làm bước khác

Bước nào đổi chữ, nút, hộp hay định danh của giao diện cũ của Bàn Việc (`van-phong/src/ban-moi/`, `van-phong/src/js/*.js`, `van-phong/src/than.html`) hay chữ người đọc trong `tram/*.py` thì chạy công cụ này trước khi mở PR, hay báo người làm B24:

```
python cong-cu/mau-giao-dien.py --spec <thư mục specs/028-b24-lam-lai-ui-tram>   # dựng lại các mẫu ở gốc PR
python cong-cu/mau-giao-dien.py --kiem-bang-ke                                   # phải ra "Chuỗi lọt: 0"
python cong-cu/mau-giao-dien.py --kiem-diff                                      # phải ra 0
python cong-cu/mau-giao-dien.py --kiem-id                                        # mục bổ sung của bảng kê mang đúng ID Phụ lục A: lệch phải 0
                                                                                # (khớp đúng cả mảnh trước chuỗi con; cùng chữ ở hai giao diện thì
                                                                                # theo tệp: src/js/ban-viec.js, src/than.html, index.html là CŨ,
                                                                                # src/ban-moi/ là MỚI; mảnh chỉ khớp chuỗi con hay ngoài phụ lục được
                                                                                # in số đếm riêng, gắn tay theo mã)
```

Không có `--spec` thì công cụ lấy biến `SPECIFY_FEATURE_DIRECTORY`; không thấy `ban-do-man-moi.md` ở đó thì dừng với mã thoát khác 0. Công cụ chạy trên máy làm (cần lịch sử git có `d70c741` và `origin/main`), không chạy trên CI. Chuỗi lọt thì thêm dòng bảng kê (bảng kê và bản đồ ở thư mục spec), hay thêm tay một dòng vào `loai-tru.txt` có lý do.

## Các tệp

Mỗi tệp dựng ra ghi commit gốc ở dòng đầu (`# goc <sha>`; `dang-api.json` ở khoá `goc`).

| Tệp | Nội dung | Dựng |
|---|---|---|
| `bang-ke.tsv` | một dòng một ID: `id, loai, man, pr, fr, ca, can_cu` (data-model "Dòng bảng kê") | từ `ban-do-man-moi.md`; cột `ca` giữ giá trị các PR màn đã ghi |
| `chu-bang-ke.txt` | chữ nguyên văn của bảng kê (cột "Người dùng thấy" và mọi chữ trong ngoặc kép, cả mục bổ sung; mục "Bổ sung review B24-1a v1" gắn chữ chưa chép vào dòng có sẵn), chữ trong ngoặc kép ở các dòng FR của spec, plan P11, P14 đến P17, P19, research R-02, R-13, R-16, R-17 | công cụ |
| `chu-cam.txt` | chữ cấm FR-022: `mẫu<TAB>lý do` | công cụ |
| `loai-tru.txt` | chỗ được phép: `mẫu<TAB>lý do<TAB>PR thêm` | **viết tay**; công cụ chỉ kiểm dạng |
| `dau-cu.txt` | dấu nhận thành phần cũ: `loai<TAB>gia_tri<TAB>nguon`, `loai` là `id`, `tep`, `duong`, `chu` | công cụ, đọc ở commit gốc |
| `chu-python-goc.txt` | mọi chuỗi người đọc của `tram/*.py` ở commit gốc: `tệp<TAB>chuỗi` | công cụ |
| `dang-api.json` | đường `/api` và dạng trả lời (tên trường, kiểu, mã; không giá trị) | `tests/test_b24_api.py` hàm `chup()` |
| `diem-tot.txt` | mọi ID FR-004 kể, cùng mã `KD-640` | công cụ, từ spec FR-004 |
| `the-dieu-hanh.txt` | thẻ của trang điều hành ở `main`: dòng đầu `# goc <commit>`, rồi `tên thẻ<TAB>định danh` theo thứ tự, đã bỏ phần Bàn Việc cũ theo `dau-cu.txt` | `python tests/test_b24_dieu_hanh.py --dung <commit>` |

## Mẫu của loai-tru.txt

- `=chuỗi`: đúng một chuỗi (đã chuẩn hoá). Chuỗi khác, kể cả chuỗi chứa nó, không lọt theo. Dùng cho chuỗi không hiện cho nhân viên (lời dặn Claude, biểu thức so tên tệp...) và đúng câu `THAY_DOI` của bản mới.
- `re:<biểu thức>`: khớp chuỗi (đã chuẩn hoá); chỉ cho dạng kỹ thuật (bộ chọn CSS, nét SVG, thuộc tính HTML).
- chữ thường: khớp khi chữ đó nằm trong chuỗi, hay mảnh nằm trong chữ đó.
- Không có dạng loại cả một hàm (`tệp:hàm`): công cụ từ chối dòng như vậy, vì nó che mọi chuỗi bước khác thêm sau vào hàm đó (review B24-1a v1). Chữ người đọc thì thêm vào bảng kê (mục bổ sung cuối `bang-ke-chuc-nang.md`), không loại trừ.

`--kiem-diff` cũng đọc `loai-tru.txt` (ví dụ đúng câu `THAY_DOI` của bản mới mà PR phải thêm) và in riêng số chuỗi loại trừ. Ở PR cuối B24-7 (không còn `tram/kieu_moi.py`, T085) không còn `kieu_moi.chu()`: chuỗi đổi qua được khi mọi mảnh đã có trong `chu-bang-ke.txt` hay khớp `loai-tru.txt`.

## Luật tách và so chuỗi người đọc (research R-04, analyze-3 C12)

Một hàm làm việc này cho mọi chỗ: `tach_chu()` ở `cong-cu/mau-giao-dien.py`. Bài `test_b24_chu_python.py`, `test_b24_chu_bang_ke.py` nạp đúng hàm đó theo đường tệp, không tự viết luật riêng.

Python (`tram/*.py`, đọc bằng `ast`): chuỗi người đọc là hằng chuỗi (kể cả phần hằng của f-string, chuỗi ghép bằng `+`) có từ hai từ trở lên, hay có chữ có dấu. Không tính docstring và chuỗi đứng riêng. Mỗi chuỗi được gắn nhóm:
- `hien`: đối số của hàm hiện chữ: `bao`, `hoi_co`, `chon_mot` (`tram/khoi_dong.py:59`, `:66`, `:84`), mọi hằng trong `xin_noi` (`tram/khoi_dong.py:500`), đối số thứ hai của `ghi` (`tram/giao_dien.py:242`), `print`, `MessageBoxW` và `AppendMenuW` của khay (`tram/khay.py:113`, `:91`), gán `szTip`, `szInfo`, `szInfoTitle` (`tram/khay.py:130`, `:134`). Không tính `bao` của `tram/tram.py:272` (ghi hộp thư).
- `khoa`: giá trị của khoá chữ `loi` (ví dụ `tram/giao_dien.py:42`), `text`, `lam` (`tram/suc_khoe.py:89`), `nhan` (`tram/lo_drive.py:688`), `cau` (`tram/lo_drive.py:1250`), `ghi_chu` (`tram/ngan_hang.py:114`), `error`, `answer` (`tram/giao_dien.py:512`).
- `chu-cu`, `chu-moi`: đối số `cu`, `moi` của `kieu_moi.chu` (nhìn qua `%` và `.format`); từ PR cuối B24-7 không còn chỗ gọi nào.
- `chua-phan-loai`: mọi chuỗi khác. Mặc định vẫn bị so: nhãn nhóm thiếu thì chuỗi vẫn không lọt.

Trang (`van-phong/src/`): nút văn bản HTML; giá trị `title`, `aria-label`, `placeholder`, `alt`; hằng chuỗi JS (kể cả phần hằng của chuỗi mẫu `` `…${…}…` ``, chuỗi ghép `'a' + x + 'b'`) có khoảng trắng hay có chữ có dấu. Mã HTML trong chuỗi JS: thẻ là chỗ tách, bốn thuộc tính trên thành chuỗi riêng, đuôi thẻ đầu đoạn (`">`) và đầu thẻ cuối đoạn (`<b class="`) bỏ đi. Chú thích và biểu thức chính quy không tính. Giới hạn đã biết: chữ nút chỉ là một từ ASCII đứng riêng thì không bắt được.

So một chuỗi với chữ bảng kê:
- Tách thành mảnh hằng ở mọi chỗ ghép: `+`, `${…}`, `{…}`, `%s` (và `%d`…), `<…>`, `…`. Ở `chu-bang-ke.txt`, `<…>` (ví dụ `<n>`) và `…` cũng là chỗ tách.
- Chuẩn hoá: Unicode NFC, gộp khoảng trắng, bỏ khoảng trắng hai đầu; phân biệt hoa thường và dấu.
- Mảnh có từ hai từ trở lên phải là chuỗi con của một mảnh của `chu-bang-ke.txt`, hay khớp `loai-tru.txt`. Mảnh một từ không so.
- Ví dụ: `'Còn '+n+' file nữa…'` ra mảnh "Còn" (một từ, không so) và "file nữa", khớp dòng bảng kê "Còn <n> file nữa…".

## Phạm vi của --kiem-bang-ke (analyze-3 E30)

1. Toàn bộ chuỗi ở HEAD của `van-phong/src/ban-moi/`, `van-phong/src/js/ban-viec.js`, các khối `#tram*`, `#khoa*`, `#cn-*` của `van-phong/src/than.html`, và `tram/*.py`.
2. Chuỗi mới so với `d70c741` ở mọi `van-phong/src/js/*.js` khác và phần còn lại của `van-phong/src/than.html`.

Giới hạn đã biết: chuỗi có sẵn ở `d70c741` mà bảng kê sót không bị phần (2) bắt; chỗ bắt chúng là đọc mã ở task đầu mỗi PR và khung bấm qua mọi dòng (`test_b24_khong_lui.py`).
