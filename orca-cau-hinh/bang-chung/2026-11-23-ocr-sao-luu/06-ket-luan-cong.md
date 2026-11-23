# B7, T011: kết luận cổng (lớp `ChungMinhChoHo`)

- Lúc chạy: 23/11/2026, khoảng 19:10 (+07:00). Người chạy: worker nhóm B (Claude Opus 5.5).
- Worktree: `C:\Users\CUONG\orca\workspaces\dau-nao\ocr-nho-sao-luu`, nhánh `de-xuat/ocr-nho-sao-luu`.
- Commit chạy cổng: `e68baa2` (commit chỉ kiểm thử, T010). Nền là **`da37f48`** (origin/main mới, điều phối cho đổi nền từ `792ab5e`; xem `03-commit-chi-kiem-thu.txt`). `git diff --stat da37f48` chỉ có `tests/loc_rclone.py`, `tests/test_loc_rclone.py`, `tests/test_ocr_sao_luu.py`. Cây sạch trước và sau khi chạy.
- Đầu ra đầy đủ: `04-cong-ChungMinhChoHo-792ab5e.txt` (tên giữ theo tasks.md; nền thật là `da37f48`), `05-nghiem-thu-truoc-sua.txt`.

## Kết luận: CHỖ HỞ CÓ THẬT

Đọc theo bảng của `quickstart.md` mục 1: bài đối chứng ĐẠT, và có bài "không mang chữ" HỎNG theo khẳng định (FAIL kèm nơi nhận và tệp, không có ERROR). Ở đây **cả bốn** bài "không mang chữ" đều HỎNG.

| Nơi nhận | Tài liệu kho mật (`Luu-tru/Mat/B7 scan mat.png`) | Tên giống bí mật có dấu ở thư mục nhân viên (`Nhan-vien/An/Mật khẩu B7.png`) | Tên chứa `secret` ở `Chung` (`Chung/B7 secret scan.png`) |
|---|---|---|---|
| Cloud (Google Drive, mã hoá) | **CÓ THẬT**: `test_cloud_khong_mang_chu_kho_mat` FAIL | **CÓ THẬT**: `test_cloud_khong_mang_chu_ten_bi_mat` FAIL | **CÓ THẬT**: cùng bài, FAIL |
| Ổ ngoài | **CÓ THẬT**: `test_ngoai_khong_mang_chu_kho_mat` FAIL | **CÓ THẬT**: `test_ngoai_khong_mang_chu_ten_bi_mat` FAIL | **CÓ THẬT**: cùng bài, FAIL |

Bên đối chứng (`Chung/B7 scan thuong.png`): `test_doi_chung_co_chu_o_ca_hai_noi` **ĐẠT** ở cả hai nơi, và chữ của nó nằm trong tệp được chép dưới `Luu-tru/_Drive-ban/ocr-nho/`: bài thấy được thư mục nhớ, không đạt vì không có gì để thấy.

Tệp mang chữ (lần chạy cổng, khoá đổi theo nội dung mẫu ngẫu nhiên mỗi lần):
- kho mật: `Luu-tru/_Drive-ban/ocr-nho/d6/d6049852…59a1-3-336545ef.json`, có ở cả cloud lẫn ổ ngoài;
- `Mật khẩu B7.png`: `Luu-tru/_Drive-ban/ocr-nho/55/557fa219…3581-3-336545ef.json`, cả hai nơi;
- `B7 secret scan.png`: `Luu-tru/_Drive-ban/ocr-nho/3a/3ad80943…58b8-3-336545ef.json`, cả hai nơi.

Chỉ thư mục nhớ chữ OCR mang chữ. Bản chụp sổ mục lục (`_DAU-NAO/Nhat-ky/muc-luc-anh.db`, được chép) **không** mang chữ của ba tài liệu kín: `khong_vao_anh` đã gỡ chúng khỏi bản chụp. Chính tệp gốc tên giống bí mật không được chép (luật bí mật); tệp gốc kho mật được ổ ngoài chép như thiết kế, nhưng nội dung gốc không chứa chữ đánh dấu (thợ OCR giả trả chữ suy ra từ nội dung: đảo ngược, viết hoa).

Đầu ra rút gọn của cổng:
```
FAIL: test_cloud_khong_mang_chu_kho_mat
FAIL: test_cloud_khong_mang_chu_ten_bi_mat
FAIL: test_ngoai_khong_mang_chu_kho_mat
FAIL: test_ngoai_khong_mang_chu_ten_bi_mat
Ran 5 tests
FAILED (failures=4)            (0 ERROR, 0 bỏ qua, mã thoát 1)
chạy lại từng bài: test_doi_chung_co_chu_o_ca_hai_noi OK; bốn bài kia mỗi bài FAILED (failures=1), loại FAIL
```
Kèm: `python van-phong/test_server.py test_loc_rclone` trên cùng commit: 9 bài, 9 đạt, mã thoát 0.

## Cách bài đi tới kết luận (để người đọc tự soát)

- Kho tạm chung của `tests/khung.py`, máy chủ thử. Không rclone, không kho thật, không Host, không Drive.
- Thợ OCR giả theo mẫu `tests/test_tai_lieu.py` (`ocr.co`, `ocr.THO`), ghi lại từng tệp được nhờ đọc. Phần dựng **dừng với ERROR** (chưa kết luận được) nếu sổ mục lục không đưa đủ bốn ảnh qua thợ giả; lần này cả bốn đều được đọc.
- Sổ mục lục thật: `tai_lieu.quet(KHO, srv.TL_DB)`. Chữ nhớ ghi vào `ocr.NHO` do máy chủ thử đặt (`Luu-tru\_Drive-ban\ocr-nho`).
- Lượt chép: `ThuKho` thật với `bo_qua=srv.BK_LOC`, `bo_qua_cloud=srv.BK_LOC_CLOUD`, `nhay_cam=srv.sensitive`, `he_thong=srv.SENS_HE_THONG`, `truoc` gọi đúng `mc.sao_luu.truoc_chep()`. Bài khẳng định `tk.loc == srv.THU_KHO.loc` và `tk.loc_cloud == srv.THU_KHO.loc_cloud`. Lệnh chép giả đọc tệp `--filter-from` mà `ThuKho._viet_loc` ghi ngay lúc chép, lấy tập tệp được chép bằng `tests/loc_rclone.py` (nhóm A, 9/9 đạt), rồi tìm chữ đánh dấu trong **nội dung** mọi tệp được chép. Phần dựng dừng với ERROR nếu lượt không đạt ở cả hai nơi.
- Kho tạm chung được trả lại như cũ sau bài (ảnh mẫu, dòng sổ, thư mục nhớ, bản chụp sổ, tệp kiểm tra, `so.json`, ngăn kín và `Cho-xoa\ocr-nho-la-*` nếu bài tạo ra).

Kiểm thêm, không thuộc lệnh cổng: chạy cả bộ `python van-phong/test_server.py` trên cây làm việc có đúng nội dung tệp kiểm thử này (trước khi commit, không sửa gì sau lần chạy đó), so với khi bỏ tệp ra:
- không có tệp B7: 539 bài, OK (17 bỏ qua), mã thoát 0;
- có tệp B7: 563 bài = 539 + 24 bài B7; chỉ các bài B7 hỏng (4 bài cổng như trên, 19 bài nghiệm thu: 13 FAIL, 6 ERROR), 539 bài cũ vẫn đạt, bài đối chứng vẫn đạt khi chạy chung. Tức là phần dựng và phần dọn không làm hỏng lớp nào khác qua kho tạm chung.

## Lớp `NghiemThuOcrSaoLuu` (không tính vào cổng)

`05-nghiem-thu-truoc-sua.txt`: 19 bài, 13 FAIL, 6 ERROR, 0 đạt. ERROR đều là `AttributeError: module 'thienkhu.ocr' has no attribute 'NHO_KIN'` (chưa có hàm mới); FAIL là `truoc_chep` còn trả chuỗi thay vì `(chữ, bỏ)`, hay chữ kín còn nằm ở thư mục nhớ được chép. Đây là đầu ra "hỏng trước khi sửa" của các bài viết trước mã, không nói gì về chỗ hở.

## Việc kế tiếp

- Chỗ hở có thật nên **không** đi nhánh FR-015: T012 đánh dấu "không áp dụng: cổng hỏng, xem BC\06-ket-luan-cong.md". Làm tiếp Phase 4 và 5 (nhóm C, D, E) theo tasks.md.
- Mức chứng cứ: **ĐÃ KIỂM THỬ trên dữ liệu mẫu**, với rclone giả và bộ so luật lọc.
- **CHƯA XÁC MINH**: rclone thật (máy không có rclone, không cài); trạng thái trên Host (có thư mục `ocr-nho` chưa, có bao nhiêu tệp, đã từng lên nơi nhận chưa); lớp `NghiemThuOcrSaoLuu` chưa chạy với mã đã sửa nên chưa biết bài nào cần chỉnh theo bản sửa thật.
