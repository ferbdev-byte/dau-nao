# Báo cáo nhóm E (B7): T017, T018

- Worktree: `C:\Users\CUONG\orca\workspaces\dau-nao\ocr-nho-sao-luu-e`
- Nhánh: `de-xuat/ocr-nho-sao-luu-e` (Orca tạo tên `ferbdev-byte/ocr-nho-sao-luu-e`, đã đổi). Nền: `da37f48`.
- Model: Claude Opus 5.5 (`claude-opus-5-5`). ORCA_AGENT_SESSION_ID = `5a5ef3e0-7707-40a9-9f77-b6caa2c68274`
- Cách làm: skill `/speckit-implement` (gọi bằng công cụ Skill), args "Chỉ làm các task T017, T018 trong tasks.md; không làm task của nhóm khác." Hai checklist 40/40 và 16/16. Không có `.specify/extensions.yml` nên không có hook trước hay sau.

## Chuẩn bị (T002)
- Chép `.specify` và `.claude\skills\speckit-*` từ `C:\Users\CUONG\Code\dau-nao`. Không chạy `specify.exe`.
- Hiến pháp giống hệt bản clone chính: SHA-256 `ce00c866…f96470` ở cả hai.
- `check-prerequisites.ps1 -Json -RequireTasks -IncludeTasks` (cùng lệnh với `SPECIFY_FEATURE_DIRECTORY`) trả `FEATURE_DIR` đúng thư mục spec chung.
- `git status --short` rỗng: `.specify` và `speckit-*` bị `.git/info/exclude` bỏ qua. Không tệp đã theo dõi nào bị đổi.

## Đã đánh [X] trong tasks.md
T017, T018.

## Commit
`git log --oneline da37f48..HEAD`:
```
78b11da Phòng Sao Lưu: bước trước lượt chép báo được những gì lượt này không chép (B7, T017, T018)
```
`git diff --stat da37f48`:
```
 tests/test_sao_luu_truoc.py         | 188 ++++++++++++++++++++++++++++++++++++
 van-phong/thienkhu/phong/thu_kho.py |  22 ++++-
 2 files changed, 207 insertions(+), 3 deletions(-)
```
`git diff --stat 792ab5e` có 11 tệp, vì gồm cả PR #214 (nền đã đổi sang `da37f48`). Phần của nhóm E chỉ là hai tệp trên.
Tác giả và người commit: `Võ Ngọc Cường <130651676+ferbdev-byte@users.noreply.github.com>`. Không push, không PR.

## Giới hạn sửa trong thu_kho.py (FR-019)
`git diff -U0 da37f48 -- van-phong/thienkhu/phong/thu_kho.py`, các khúc:
```
@@ -1003 +1003 @@ class ThuKho(Phong):
@@ -1006 +1006,12 @@ class ThuKho(Phong):
@@ -1009,0 +1021,5 @@ class ThuKho(Phong):
@@ -1018 +1034 @@ class ThuKho(Phong):
```
Cả bốn khúc nằm trong `ThuKho._chay_luot` (trên `da37f48`: dòng 999-1057). So từng hàm bằng `ast` giữa bản `da37f48` và bản sửa: 75 mục (hàm, phần thân lớp, mức mô-đun) cùng tên; chỉ `ThuKho._chay_luot` khác. `thu_khoi_phuc` dời từ dòng 1060 sang 1076, nội dung không đổi.

## Kiểm thử
`tests/test_sao_luu_truoc.py`, lớp `TruocLuotChep`, 10 bài. `truoc()` là bản giả trả đúng kiểu của `contracts/truoc-chep.md`; lệnh chép giả đọc tệp lọc đúng lúc `copy` chạy; rclone giả lập, không gọi mạng.

**Trên `da37f48`, chưa sửa** (worktree tạm tách riêng ở `da37f48`, chỉ chép thêm tệp kiểm; đã gỡ worktree tạm sau khi chạy): 10 bài, **8 HỎNG** theo khẳng định, 0 ERROR:
```
FAIL: test_bo_doi_danh_sach_rong_thi_khong_them_gi
FAIL: test_ca_danh_sach_sai_thi_khong_bo_them_va_khong_bao
FAIL: test_duong_dan_co_ky_tu_xuong_dong_khong_lam_bo_loc_chep_them
FAIL: test_duong_dan_duoc_thoat_ky_tu_dac_biet_cua_mau
FAIL: test_duong_dan_khong_hop_le_bi_bo_qua_va_ghi_loi
FAIL: test_loi_ve_sau_trong_luot_khong_lam_mat_loi_bao
FAIL: test_luot_van_dat_hay_hong_theo_ma_thoat
FAIL: test_truoc_tra_bo_doi_thi_bo_them_o_moi_noi_nhan_va_bao_nguoi_dieu_hanh
Ran 10 tests
FAILED (failures=8)
```
Hai bài đạt trên bản gốc là bài giữ hành vi cũ mà T017 đòi: `test_truoc_tra_chuoi_thi_nhu_ban_goc`, `test_truoc_nem_loi_thi_nhu_ban_goc`. Hai bài này kiểm "như bản gốc", nên đạt trước và sau khi sửa.

**Sau khi sửa** (commit `78b11da`):
- `python van-phong/test_server.py test_sao_luu_truoc`: 10 bài, OK.
- `python van-phong/test_server.py test_sao_luu_truoc test_sao_luu`: 42 bài, OK.
- `python van-phong/test_server.py test_sao_luu`: 32 bài, OK. Trên `da37f48` cũng 32 bài, OK.
- 0 bỏ qua. Python 3.13.14. Có một `ResourceWarning` (tệp chưa đóng ở dòng `re.search(r'Ghi lúc …', open(ve…).read())` của phần thử khôi phục). Nó có sẵn trên `da37f48` (dòng 1128), không do nhóm E; phần đó không được sửa (FR-019).

## Chỗ hợp đồng chưa nói (điều phối duyệt "A: giữ cả bốn", 23/11)
1. Phần tử có ký tự điều khiển (dưới U+0020, gồm `\n`, `\r`) là không hợp lệ: bỏ qua, gọi `bao_loi()`. Lý do: ký tự xuống dòng sẽ thành một dòng luật mới (ví dụ `+ /**`) trong tệp lọc, trái "không phần tử nào được làm bộ lọc chép thêm thứ gì". Bài kiểm: `test_duong_dan_co_ky_tu_xuong_dong_khong_lam_bo_loc_chep_them`.
2. `<n>` trong lời báo chỉ đếm phần tử hợp lệ. Không còn phần tử hợp lệ nào thì không thêm luật bỏ nào và không có lời cảnh báo; `bao_loi()` vẫn được gọi cho từng phần tử sai. Bài kiểm: `test_duong_dan_khong_hop_le_bi_bo_qua_va_ghi_loi`, `test_ca_danh_sach_sai_thi_khong_bo_them_va_khong_bao`.
3. Phần tử không phải chuỗi (`None`, số) là không hợp lệ. Bài kiểm: `test_duong_dan_khong_hop_le_bi_bo_qua_va_ghi_loi`.
4. Lời cảnh báo được đưa vào `canh` và `res` ngay sau khi gọi `truoc()`, trước vòng chép, để lỗi về sau trong lượt không làm mất lời "chưa nên bấm Thử khôi phục". Bài kiểm: `test_loi_ve_sau_trong_luot_khong_lam_mat_loi_bao`.

Điều phối sẽ nhờ worker spec bổ sung bốn điểm này vào `contracts/truoc-chep.md`. Nhóm E không sửa hợp đồng.

## Đối chiếu với bài của nhóm B (chưa chạy chung)
Đã đọc `tests/test_ocr_sao_luu.py` ở `e68baa2`. Bài FR-011 của nhóm B kiểm `assertIn(LOI_DONG, '\n'.join(nhan))`; lời của nhóm E là `'Sao lưu: Lượt này không chép 1 mục theo bước trước lượt chép: ' + <chuỗi đầy đủ>`, nên có chứa `LOI_DONG`. Bài US3 của nhóm B đòi không có cảnh báo khi `bo` rỗng; nhóm E không thêm lời nào khi danh sách rỗng. **CHƯA XÁC MINH** bằng cách chạy: phải chờ gộp C, D, E (T025, T026).

## CHƯA XÁC MINH
- Chạy chung với `truoc_chep()` thật của nhóm D và với `NghiemThuOcrSaoLuu`, `ChungMinhChoHo` của nhóm B: chờ T025, T026.
- rclone thật đọc tệp lọc có luật bỏ theo lượt: máy không có rclone, mọi lệnh chép trong bài là giả (FR-028).
- Không chạy toàn bộ `python van-phong/test_server.py`, `build.py`: việc của nhóm I (T033).
- Host: không đụng.
