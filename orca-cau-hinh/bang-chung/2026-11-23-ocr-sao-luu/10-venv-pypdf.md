# 10. Bộ kiểm PDF scan chạy thật với pypdf==7.1.0 trong venv riêng (nhóm H)

Ghi lúc 2026-11-23 18:41 (+07:00). Người làm: worker nhóm H, Claude Opus 5.5 (`claude-opus-5-5`), ORCA_AGENT_SESSION_ID `5561a036-8d8e-40e6-b236-b1d55ac913ac`.

Phần này ghi T023 (bước so, chạy trên `792ab5e`). Mục T024 (chạy lại trên commit cuối) để trống ở cuối, chờ điều phối gửi.

Không sửa tệp nào của repo. Không cài gì vào Python của máy.

## 1. Chỗ chạy

| Mục | Giá trị |
|---|---|
| Worktree | `C:\Users\CUONG\orca\workspaces\dau-nao\ocr-nho-sao-luu-h` |
| Nhánh | `de-xuat/ocr-nho-sao-luu-h` (Orca đặt tên `ferbdev-byte/ocr-nho-sao-luu-h`, đã đổi theo lời điều phối) |
| HEAD lúc chạy | `792ab5ef1707d8721609683e7f5b9e89efef0818` (`792ab5e`), chưa có commit nào thêm |
| venv (đường dẫn tuyệt đối, **ngoài repo**, giữ lại cho T024) | `C:\Users\CUONG\AppData\Local\Temp\claude\a5c1b9268a01785c\550ab1c0-e3e7-484c-bb28-aabba66759dc\scratchpad\venv-b7` |
| Python của venv | **3.13.14** (`3.13.14 (tags/v3.13.14:fd17997, Jun 10 2026, 13:03:48) [MSC v.1944 64 bit (AMD64)]`), dựng từ `C:\Users\CUONG\AppData\Local\Programs\Python\Python313\python.exe` |
| Python của Host | **3.12.10** (`docs/PHUC-HOI-HOST.md:83`, đo 21/11/2026). **Khác** bản dùng ở đây. |
| pypdf của Host | 7.1.0 (`docs/PHUC-HOI-HOST.md:85`). Bản cài vào venv trùng: 7.1.0. |

Kết quả dưới đây là của Python 3.13.14 trên máy phát triển này, **không phải** Python 3.12.10 của Host.

## 2. Chuẩn bị T002 (spec-kit của worktree)

- Lệnh `C:\Users\CUONG\.local\bin\specify.exe init --here --force --non-interactive --integration claude --script ps` hỏng ngay. Kể cả `specify.exe --help` cũng hỏng với lỗi `error: uv trampoline failed to canonicalize script path`, mã thoát 1.
- Điều phối đã kiểm: `specify.exe` hỏng trên cả máy (uv không còn `specify-cli`). Theo lời điều phối, không cài lại, không tắt sandbox.
- Đã chép nguyên `C:\Users\CUONG\Code\dau-nao\.specify` (21 tệp) và 9 thư mục `.claude\skills\speckit-*` từ bản clone chính sang worktree. Hiến pháp chép sang trùng mã băm với bản gốc.
- Đã chạy `check-prerequisites.ps1 -Json -RequireTasks -IncludeTasks` với `SPECIFY_FEATURE_DIRECTORY` trỏ tới `C:\Users\CUONG\Code\dau-nao\specs\001-ocr-nho-sao-luu`, kết quả `FEATURE_DIR` đúng thư mục đó.
- `.specify/`, `.claude/skills/speckit-*/`, `specs/` bị git bỏ qua (`.git/info/exclude` dòng 13 đến 15). `git status --short` rỗng.
- Ô T002 trong `tasks.md` đã được worker nhóm A đánh `[X]` trước, cùng ghi chú. Nhóm H không sửa lại dòng đó.

## 3. Dựng venv và cài pypdf

```text
python -m venv C:\Users\CUONG\AppData\Local\Temp\claude\a5c1b9268a01785c\550ab1c0-e3e7-484c-bb28-aabba66759dc\scratchpad\venv-b7
  -> mã thoát 0
<venv>\Scripts\python.exe -m pip list      (trước khi cài)
  pip     26.1.2
<venv>\Scripts\python.exe -m pip install pypdf==7.1.0
  Collecting pypdf==7.1.0
    Downloading pypdf-7.1.0-py3-none-any.whl.metadata (7.6 kB)
  Downloading pypdf-7.1.0-py3-none-any.whl (418 kB)
  Installing collected packages: pypdf
  Successfully installed pypdf-7.1.0
  [notice] A new release of pip is available: 26.1.2 -> 26.3     (không nâng pip)
  -> mã thoát 0
```

Lệnh cài chạy trong sandbox như bình thường và ra mạng được. Không bị chặn.

```text
<venv>\Scripts\python.exe --version
  Python 3.13.14

<venv>\Scripts\python.exe -m pip show pypdf
  Name: pypdf
  Version: 7.1.0
  Summary: A pure-python PDF library capable of splitting, merging, cropping, and transforming PDF files
  Author-email: Mathieu Fenniak <biziqe@mathieu.fenniak.net>
  License-Expression: BSD-3-Clause
  Location: C:\Users\CUONG\AppData\Local\Temp\claude\a5c1b9268a01785c\550ab1c0-e3e7-484c-bb28-aabba66759dc\scratchpad\venv-b7\Lib\site-packages
  Requires:
  Required-by:

<venv>\Scripts\python.exe -m pip list      (sau khi cài)
  pip     26.1.2
  pypdf   7.1.0
```

Python của máy không có pypdf, cả trước lẫn sau khi cài vào venv. Đã kiểm bằng `python -c "import importlib.util as u; ..."` và cả hai lần đều in `KHONG CO pypdf`.

## 4. T023: chạy ba bộ trên `792ab5e` bằng Python của venv

Lệnh chạy từ gốc worktree. Đầu ra gồm cả stdout và stderr, ghi qua `cmd /c "... > log 2>&1"`, không đặt thêm biến môi trường nào:

```text
<venv>\Scripts\python.exe van-phong/test_server.py test_doc_mot_phan test_tai_lieu test_khoi_phuc
```

### 4.1. Bảng số

Bộ chạy `test_server.py` chỉ in một dòng tổng. Vì vậy đã chạy thêm từng bộ riêng bằng đúng Python đó, và tổng ba lần chạy riêng khớp với lần chạy chung.

| Bộ | Chạy | Đạt | Hỏng | Lỗi | Bỏ qua | Mã thoát | Lý do bỏ qua |
|---|---|---|---|---|---|---|---|
| `test_doc_mot_phan` | 6 | 6 | 0 | 0 | 0 | 0 | không có |
| `test_tai_lieu` | 38 | 37 | 0 | 0 | 1 | 0 | `KhoTaiLieuSach.test_co_markitdown_thi_tim_duoc_so_trong_o_excel`: máy này chưa cài markitdown |
| `test_khoi_phuc` | 7 | 7 | 0 | 0 | 0 | 0 | không có |
| **Ba bộ chạy chung** (đúng lệnh trên) | **51** | **50** | **0** | **0** | **1** | **0** | như dòng `test_tai_lieu` |

Thời gian: lần chạy chung 6,572 giây. Chạy riêng: 0,575 giây, 5,090 giây và 1,252 giây.

Không có bài nào hỏng, nên không có gì để ghi nhận thêm. Bài bỏ qua (markitdown) nằm ngoài phạm vi: đề bài chỉ cho cài `pypdf==7.1.0` nên không cài markitdown.

### 4.2. Đối chứng: cùng bộ `test_doc_mot_phan` bằng Python của máy (không có pypdf)

Phần này chạy thêm để so, chỉ đọc, không cài gì:

```text
python van-phong/test_server.py test_doc_mot_phan        (Python 3.13.14 của máy)
ssssss
----------------------------------------------------------------------
Ran 6 tests in 0.003s

OK (skipped=6)
bỏ qua test_doc_mot_phan.DocMotPhan.test_bo_doc_bao_dung_phan_da_doc: máy không có pypdf
bỏ qua test_doc_mot_phan.DocMotPhan.test_doc_du_thi_van_ket_luan_thieu_nhu_cu: máy không có pypdf
bỏ qua test_doc_mot_phan.DocMotPhan.test_hop_dong_doc_mot_phan_khong_bi_ket_luan_thieu: máy không có pypdf
bỏ qua test_doc_mot_phan.DocMotPhan.test_loc_tai_lieu_khong_con_tren_drive: máy không có pypdf
bỏ qua test_doc_mot_phan.DocMotPhan.test_nhan_tren_trang_va_trong_bang_chung_dua_claude: máy không có pypdf
bỏ qua test_doc_mot_phan.DocMotPhan.test_ocr_qua_gio_doc_lai_3_trang_cung_la_doc_mot_phan: máy không có pypdf
mã thoát 0
```

Không có pypdf thì 6 bài này đều bị bỏ qua, đúng như spec ghi. Với pypdf 7.1.0 trong venv thì cả 6 bài **chạy thật và đạt** (mục 4.1).

Ở `test_tai_lieu`, bài `test_pdf_khong_co_lop_chu_duoc_ocr_nhieu_trang_va_so_cu_doc_lai` (`tests/test_tai_lieu.py:344-369`) có pypdf thì dựng một PDF thật, không có thì chỉ ghi `%PDF-1.4`. Trong venv bài này đi nhánh PDF thật và đạt.

### 4.3. Đầu ra nguyên văn: ba bộ chạy chung

```text
.............C:\Users\CUONG\AppData\Local\Programs\Python\Python313\Lib\subprocess.py:1140: ResourceWarning: subprocess 28504 is still running
  _warn("subprocess %s is still running" % self.pid,
ResourceWarning: Enable tracemalloc to get the object allocation traceback
...s...C:\Users\CUONG\AppData\Local\Programs\Python\Python313\Lib\subprocess.py:1140: ResourceWarning: subprocess 17388 is still running
  _warn("subprocess %s is still running" % self.pid,
ResourceWarning: Enable tracemalloc to get the object allocation traceback
C:\Users\CUONG\AppData\Local\Programs\Python\Python313\Lib\subprocess.py:1140: ResourceWarning: subprocess 9328 is still running
  _warn("subprocess %s is still running" % self.pid,
ResourceWarning: Enable tracemalloc to get the object allocation traceback
.....C:\Users\CUONG\AppData\Local\Programs\Python\Python313\Lib\subprocess.py:1140: ResourceWarning: subprocess 26684 is still running
  _warn("subprocess %s is still running" % self.pid,
ResourceWarning: Enable tracemalloc to get the object allocation traceback
........................invalid pdf header: b'x'
EOF marker not found
EOF marker not found
invalid pdf header: b'x'
EOF marker not found
EOF marker not found
..
----------------------------------------------------------------------
Ran 51 tests in 6.572s

OK (skipped=1)
bỏ qua test_tai_lieu.KhoTaiLieuSach.test_co_markitdown_thi_tim_duoc_so_trong_o_excel: máy này chưa cài markitdown
mã thoát 0
```

### 4.4. Đầu ra nguyên văn: từng bộ riêng

`test_doc_mot_phan` (mã thoát 0):

```text
......
----------------------------------------------------------------------
Ran 6 tests in 0.575s

OK
```

`test_tai_lieu` (mã thoát 0):

```text
.......C:\Users\CUONG\AppData\Local\Programs\Python\Python313\Lib\subprocess.py:1140: ResourceWarning: subprocess 23428 is still running
  _warn("subprocess %s is still running" % self.pid,
ResourceWarning: Enable tracemalloc to get the object allocation traceback
...s...C:\Users\CUONG\AppData\Local\Programs\Python\Python313\Lib\subprocess.py:1140: ResourceWarning: subprocess 24940 is still running
  _warn("subprocess %s is still running" % self.pid,
ResourceWarning: Enable tracemalloc to get the object allocation traceback
C:\Users\CUONG\AppData\Local\Programs\Python\Python313\Lib\subprocess.py:1140: ResourceWarning: subprocess 31088 is still running
  _warn("subprocess %s is still running" % self.pid,
ResourceWarning: Enable tracemalloc to get the object allocation traceback
.....C:\Users\CUONG\AppData\Local\Programs\Python\Python313\Lib\subprocess.py:1140: ResourceWarning: subprocess 29200 is still running
  _warn("subprocess %s is still running" % self.pid,
ResourceWarning: Enable tracemalloc to get the object allocation traceback
.................invalid pdf header: b'x'
EOF marker not found
EOF marker not found
invalid pdf header: b'x'
EOF marker not found
EOF marker not found
..
----------------------------------------------------------------------
Ran 38 tests in 5.090s

OK (skipped=1)
bỏ qua test_tai_lieu.KhoTaiLieuSach.test_co_markitdown_thi_tim_duoc_so_trong_o_excel: máy này chưa cài markitdown
```

`test_khoi_phuc` (mã thoát 0):

```text
.......
----------------------------------------------------------------------
Ran 7 tests in 1.252s

OK
```

### 4.5. Ghi nhận (không phải bài hỏng)

- Có `ResourceWarning: subprocess ... is still running` (4 lần, trong `test_tai_lieu`). Đây là cảnh báo, không làm bài nào hỏng. Chưa tìm nguyên nhân vì ngoài phạm vi nhóm H.
- Các dòng `invalid pdf header: b'x'` và `EOF marker not found` là pypdf báo khi đọc tệp `.pdf` giả trong `test_tai_lieu`. Điều này khớp với `research.md` R10 ("một PDF giả sẽ làm pypdf ném lỗi"). Bài vẫn đạt.
- Đường dẫn `...\Python313\Lib\subprocess.py` trong cảnh báo là thư viện chuẩn của Python gốc mà venv dùng chung. Điều này đúng với cách venv hoạt động, không có nghĩa là đã chạy bằng Python của máy.

## 5. Repo sau khi chạy

```text
git status --short            -> rỗng
git log --oneline 792ab5e..HEAD  -> rỗng (không commit)
git diff --stat 792ab5e       -> rỗng
```

venv, nhật ký pip và nhật ký chạy đều nằm trong scratchpad của phiên, ngoài repo:
`C:\Users\CUONG\AppData\Local\Temp\claude\a5c1b9268a01785c\550ab1c0-e3e7-484c-bb28-aabba66759dc\scratchpad\`
(`venv-b7\`, `pip-install.log`, `chay-3-bo.log`, `chay-test_doc_mot_phan.log`, `chay-test_tai_lieu.log`, `chay-test_khoi_phuc.log`, `doi-chung-python-may.log`).

## 6. Mức xác minh

- **ĐÃ KIỂM THỬ** (máy phát triển, Python 3.13.14, pypdf 7.1.0, commit `792ab5e`):
  - ba bộ chạy 51 bài, đạt 50, hỏng 0, bỏ qua 1;
  - 6 bài PDF scan của `test_doc_mot_phan` chạy thật và đạt.
- **CHƯA XÁC MINH**:
  - Kết quả trên Python 3.12.10 của Host. Bản Python khác nhau, chưa chạy trên Host.
  - Bài markitdown của `test_tai_lieu` trên máy có markitdown. Host có markitdown 0.1.9 (`docs/PHUC-HOI-HOST.md:85`), máy này không có, và đề bài không cho cài.
  - Gói pypdf tải từ chỉ mục pip mặc định. Chưa đối chiếu mã băm của gói với bản trên Host.
  - Kết quả trên commit cuối của B7 (T024), chờ điều phối gửi sau T036.

## 7. T024: chạy lại trên commit cuối

Chưa làm. Ô T024 để nguyên `[ ]`. Chạy lại đúng lệnh ở mục 4 bằng venv ở mục 1.
