# Báo cáo nhóm A (B7): T003, T004, T005

- Worktree: `C:\Users\CUONG\orca\workspaces\dau-nao\ocr-nho-sao-luu-a`
- Nhánh cuối: `de-xuat/ocr-nho-sao-luu-a` (Orca tạo tên `ferbdev-byte/ocr-nho-sao-luu-a`, đã đổi theo tin của điều phối)
- Model: Claude Opus 5.5 (`claude-opus-5-5`). ORCA_AGENT_SESSION_ID = `c0fc838e-0b2b-4ed6-b9df-a09e9c6ff607`

## Đã đánh [X] trong tasks.md
- T002 (kèm ghi chú: chép từ bản clone chính vì specify.exe hỏng, uv không còn specify-cli; không cài lại)
- T003, T004, T005

## Chuẩn bị (T002)
- `specify.exe init` hỏng: "uv trampoline failed to canonicalize script path"; `uv tool list` trả "No tools installed". Không cài lại.
- Theo trả lời (A) của điều phối: chép `.specify` và `.claude\skills\speckit-*` từ `C:\Users\CUONG\Code\dau-nao`; chạy `check-prerequisites.ps1 -Json -RequireTasks -IncludeTasks` với `SPECIFY_FEATURE_DIRECTORY` trong cùng lệnh, trả `FEATURE_DIR` đúng thư mục spec chung. `git status --short` rỗng (cả hai bị `.git/info/exclude` bỏ qua).
- Skill `speckit-implement` gọi được bằng công cụ Skill và đã dùng. Hai checklist: 40/40 và 16/16 đạt. Không có `.specify/extensions.yml` nên không có hook trước hay sau.

## Commit
`git log --oneline 792ab5e..HEAD`:
```
4f1b8b2 Kiểm thử: bộ so luật lọc rclone, biết tệp nào được chép mà không cần rclone
```
`git diff --stat 792ab5e`:
```
 tests/loc_rclone.py      | 153 +++++++++++++++++++++++++++++++++++++++++++
 tests/test_loc_rclone.py | 166 +++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 319 insertions(+)
```
Tác giả và người commit: `Võ Ngọc Cường <130651676+ferbdev-byte@users.noreply.github.com>`. Không push, không PR.

## Kiểm thử
- Lệnh: `python van-phong/test_server.py test_loc_rclone` chạy trên commit `4f1b8b2`, cây sạch, Python 3.13.14, không có rclone.
- Kết quả: 9 bài chạy, 9 đạt, 0 hỏng, 0 bỏ qua, mã thoát 0.
- Đầu ra: `C:\Users\CUONG\Orca-BaoLong\bang-chung\2026-11-23-ocr-sao-luu\02-test-loc-rclone-792ab5e.txt`.
- Không có mã sản phẩm nào bị sửa, nên không có cặp "hỏng trước khi sửa, đạt sau khi sửa".

## Thử đột biến (thêm, không nằm trong tasks.md, không sửa tệp repo)
Thay bộ so bằng bản hỏng trong lúc chạy để xem bài có bắt được không. Đầu ra ở
`C:\Users\CUONG\AppData\Local\Temp\claude\929831685ab3a5d9\621b2f17-cba6-4b37-9ecd-0e1f774663c3\scratchpad\dot_bien.txt`.
- Luật cuối quyết (sai thứ tự): bài đối chiếu bảng phân loại HỎNG, `test_1` HỎNG.
- `*` qua `/`: bài đối chiếu, `test_1`, `test_3`, `test_4` HỎNG.
- Phân biệt hoa thường: bài đối chiếu VẪN ĐẠT, chỉ `test_4` HỎNG. Lý do: luật bí mật dựng từ đúng tên tệp trên đĩa, nên bảng phân loại không bao giờ cần không phân biệt hoa thường. Nhóm B cần biết: điểm 4 được giữ bởi `test_4`, không bởi bài đối chiếu.

## Ghi chú cho nhóm B
- API đúng `contracts/loc-rclone.md`: `doc_tep_loc(p)`, `luat_tu_ds(ds)`, `duoc_chep(luat, duong)`, `tep_duoc_chep(kho, luat)`. Thêm hằng `LOI_THU_MUC`.
- Chặt hơn hợp đồng ở ba chỗ, đều ném `ValueError` thay vì kết luận sai: dòng không có `+ `/`- `, dòng `!`, mẫu glob sai (`]`, `}` thừa, `{` lồng, `\` cuối, `***`); `duong` rỗng, bắt đầu bằng `/` hay có `\`. Dòng `#`, `;` bỏ qua như rclone.
- `tep_duoc_chep` bỏ qua liên kết tượng trưng và junction (có bài `test_khong_theo_loi_tat` dùng junction thật).

## CHƯA XÁC MINH
- Bộ so chưa được so với rclone thật trên máy này (không có rclone, không cài). Bằng chứng duy nhất là bảng phân loại mà `test_sao_luu_that` đòi rclone thật cho ra, cộng các ca từng điểm theo tài liệu rclone tôi nhớ (cách rclone dịch glob sang regex), không đọc lại mã nguồn rclone trong phiên này.
- Lớp ký tự `[...]` chỉ hỗ trợ dạng đơn giản (có `^` phủ định); không hỗ trợ lớp POSIX `[[:alpha:]]`, gặp thì ném lỗi. Bộ luật của dự án không dùng `[...]` chưa thoát.
- Bộ so theo từng tệp, không tỉa thư mục như rclone (research R7 đã chấp nhận vì luật thư mục bị chặn).
- Chưa chạy cả bộ `python van-phong/test_server.py`; chỉ chạy `test_loc_rclone` (lệnh đó vẫn nạp mọi tệp `test_*.py` nên không có tên lớp trùng).
