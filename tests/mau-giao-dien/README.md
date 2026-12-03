# Mẫu giao diện Bàn Việc (B24)

Các danh sách mà bài kiểm B24 (`tests/test_b24_*.py`) đọc. Thiết kế: `specs/028-b24-lam-lai-ui-tram/research.md` mục R-04 (thư mục `specs/` không nằm trong git).

Từ B45 trang Bàn Việc được viết lại (`van-phong/src/ban-viec/`, bài ở `tests/test_ban_viec_moi.py`). Bảng kê chức năng của trang cũ không còn là cổng chặn: khung bấm qua mọi dòng, bài "mỗi dòng có ca", bài "chữ mới phải có trong bảng kê" và các lệnh `--spec`, `--kiem-bang-ke`, `--kiem-id`, `--kiem-diff` của công cụ đã bỏ cùng trang cũ; `chu-bang-ke.txt` và `chu-python-goc.txt` đã xoá. Phần còn lại dưới đây vẫn được bài kiểm đọc.

## Các tệp

| Tệp | Nội dung | Ai đọc | Dựng |
|---|---|---|---|
| `bang-ke.tsv` | bảng kê B24, một dòng một ID: `id, loai, man, pr, fr, ca, can_cu`. Đứng yên từ B45; cột `ca` ghi tên bài cũ, nhiều bài đã xoá | `test_b38_bang_ke_host.py` (dấu `b24:<ID>` của bảng kê Host phải trỏ tới một ID có thật) | không dựng lại; sửa tay khi cần |
| `chu-cam.txt` | chữ cấm FR-022: `mẫu<TAB>lý do` | `test_b24_chu_python.py`, `test_b24_tuong_phan.py`, `test_b24_tai_lieu.py`, `test_syncthing_kem.py` | viết tay |
| `loai-tru.txt` | chỗ được phép: `mẫu<TAB>lý do<TAB>PR thêm` | các bài chữ cấm ở trên | **viết tay**; công cụ chỉ kiểm dạng |
| `dau-cu.txt` | dấu nhận thành phần cũ: `loai<TAB>gia_tri<TAB>nguon`, `loai` là `id`, `tep`, `duong`, `chu` | `test_b24_dieu_hanh.py` | viết tay (trang cũ đã gỡ, không còn nguồn để dựng lại) |
| `dang-api.json` | đường `/api` của Bàn Việc và dạng trả lời (tên trường, kiểu, mã; không giá trị); commit gốc ở khoá `goc` | `test_b24_api.py` | `python cong-cu/mau-giao-dien.py` (gọi hàm `chup()` của `tests/test_b24_api.py`) |
| `diem-tot.txt` | điểm tốt FR-004 còn giữ sau B45: các ID ngoài trang, `H-051` (màn Cập nhật) và mã `KD-640` | `test_b24_diem_tot.py` (mỗi ID phải có ca trong sổ `khung.CA`) | viết tay |
| `the-dieu-hanh.txt` | thẻ của trang điều hành ở `main`: dòng đầu `# goc <commit>`, rồi `tên thẻ<TAB>định danh` theo thứ tự, đã bỏ phần Bàn Việc cũ theo `dau-cu.txt` | `test_b24_dieu_hanh.py` | `python tests/test_b24_dieu_hanh.py --dung <commit>` |

## Mẫu của loai-tru.txt

- `=chuỗi`: đúng một chuỗi (đã chuẩn hoá). Chuỗi khác, kể cả chuỗi chứa nó, không lọt theo. Dùng cho chuỗi không hiện cho nhân viên (lời dặn Claude, biểu thức so tên tệp...).
- `re:<biểu thức>`: khớp chuỗi (đã chuẩn hoá); chỉ cho dạng kỹ thuật (bộ chọn CSS, nét SVG, thuộc tính HTML).
- chữ thường: khớp khi chữ đó nằm trong chuỗi, hay mảnh nằm trong chữ đó.
- Không có dạng loại cả một hàm (`tệp:hàm`): công cụ từ chối dòng như vậy, vì nó che mọi chuỗi bước khác thêm sau vào hàm đó (review B24-1a v1).

## Luật tách và so chuỗi người đọc (research R-04, analyze-3 C12)

Một hàm làm việc này cho mọi chỗ: `tach_chu()` ở `cong-cu/mau-giao-dien.py`. Bài `test_b24_chu_python.py`, `test_b24_tai_lieu.py`, `test_b24_tuong_phan.py` nạp đúng tệp đó theo đường tệp, không tự viết luật riêng.

Python (`tram/*.py`, đọc bằng `ast`): chuỗi người đọc là hằng chuỗi (kể cả phần hằng của f-string, chuỗi ghép bằng `+`) có từ hai từ trở lên, hay có chữ có dấu. Không tính docstring và chuỗi đứng riêng. Mỗi chuỗi được gắn nhóm:
- `hien`: đối số của hàm hiện chữ: `bao`, `hoi_co`, `chon_mot`, mọi hằng trong `xin_noi`, đối số thứ hai của `ghi`, `print`, `MessageBoxW` và `AppendMenuW` của khay, gán `szTip`, `szInfo`, `szInfoTitle`. Không tính `bao` của `tram/tram.py` (ghi hộp thư).
- `khoa`: giá trị của khoá chữ `loi`, `text`, `lam`, `nhan`, `cau`, `ghi_chu`, `error`, `answer`.
- `chu-cu`, `chu-moi`: đối số `cu`, `moi` của `kieu_moi.chu`; từ PR cuối B24-7 không còn chỗ gọi nào.
- `chua-phan-loai`: mọi chuỗi khác. Mặc định vẫn bị so: nhãn nhóm thiếu thì chuỗi vẫn không lọt.

Trang (`van-phong/src/`): nút văn bản HTML; giá trị `title`, `aria-label`, `placeholder`, `alt`; hằng chuỗi JS (kể cả phần hằng của chuỗi mẫu `` `…${…}…` ``, chuỗi ghép `'a' + x + 'b'`) có khoảng trắng hay có chữ có dấu. Mã HTML trong chuỗi JS: thẻ là chỗ tách, bốn thuộc tính trên thành chuỗi riêng, đuôi thẻ đầu đoạn (`">`) và đầu thẻ cuối đoạn (`<b class="`) bỏ đi. Chú thích và biểu thức chính quy không tính. Giới hạn đã biết: chữ nút chỉ là một từ ASCII đứng riêng thì không bắt được.

So một chuỗi với một kho chữ (`Kho`):
- Tách thành mảnh hằng ở mọi chỗ ghép: `+`, `${…}`, `{…}`, `%s` (và `%d`…), `<…>`, `…`.
- Chuẩn hoá: Unicode NFC, gộp khoảng trắng, bỏ khoảng trắng hai đầu; phân biệt hoa thường và dấu.
- Mảnh có từ hai từ trở lên phải là chuỗi con của một mảnh trong kho, hay khớp `loai-tru.txt`. Mảnh một từ không so.
