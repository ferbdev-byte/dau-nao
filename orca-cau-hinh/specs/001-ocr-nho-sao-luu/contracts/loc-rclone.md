# Hợp đồng: `tests/loc_rclone.py`, bộ so luật lọc rclone cho kiểm thử

Nhóm A viết. Nhóm B dùng. Thiết kế: `research.md` R7. Đây là mã kiểm thử, không phải mã sản phẩm: máy chủ vẫn để rclone tự lọc.

## API

| Hàm | Vào | Ra |
|---|---|---|
| `doc_tep_loc(p)` | Đường dẫn tệp `--filter-from` mà `ThuKho._viet_loc` ghi | Danh sách luật theo thứ tự, mỗi luật `('+' hay '-', mẫu)`. Dòng rỗng bỏ qua |
| `luat_tu_ds(ds)` | Danh sách chuỗi kiểu `luat()` trả (`'+ mẫu'`, `'- mẫu'`) | Như trên |
| `duoc_chep(luat, duong)` | Luật; đường dẫn tệp tính từ gốc kho, viết bằng `/` | `True` nếu rclone sẽ chép tệp đó |
| `tep_duoc_chep(kho, luat)` | Gốc kho; luật | Tập đường dẫn (viết bằng `/`) của mọi tệp thường trong kho mà rclone sẽ chép. Không theo lối tắt |

## Ngữ nghĩa (theo `rclone --filter-from ... --ignore-case`)

1. Luật xét theo thứ tự. Luật đầu tiên khớp thì quyết: `+` chép, `-` bỏ. Không luật nào khớp thì chép.
2. Mẫu bắt đầu bằng `/` thì khớp từ gốc kho tới hết đường dẫn. Không có `/` đầu thì khớp một đuôi của đường dẫn, bắt đầu ngay sau một `/` hay từ đầu.
3. `**` khớp mọi chuỗi, kể cả `/`. `*` khớp chuỗi không có `/`. `?` khớp một ký tự không phải `/`. `[...]` là lớp ký tự. `{a,b}` là một trong các lựa chọn. `\x` là đúng ký tự `x` (khớp cách `thoat()` thoát `\ * ? [ ] { }`).
4. Không phân biệt hoa thường, kể cả chữ có dấu.
5. Mẫu kết thúc bằng `/` (luật thư mục): **ném lỗi** `ValueError('không hỗ trợ luật thư mục')`.

## Kiểm chứng của chính bộ so (`tests/test_loc_rclone.py`)

- Mỗi điểm 1 đến 5 có ít nhất một ca.
- Đối chiếu bảng phân loại:
  - Dựng kho tạm bằng các hằng `NGHIEP_VU`, `CHI_O_NGOAI`, `TAI_TAO`, `BI_MAT`, `TAM`, `HE_THONG` của `tests/test_sao_luu_that.py`. Chỉ nhập tên hằng, không nhập lớp.
  - Bộ luật cho ổ ngoài là luật bí mật quét từ kho tạm (`thu_kho.quet_bi_mat` với `srv.sensitive`, `srv.SENS_HE_THONG`, dựng như `ThuKho._luat_bi_mat`) cộng `luat(srv.BK_LOC)`. Cloud là luật bí mật cộng `luat(srv.BK_LOC_CLOUD) + luat(srv.BK_LOC)`.
  - Khẳng định:
    - `NGHIEP_VU ∪ HE_THONG` có ở cả hai nơi;
    - `CHI_O_NGOAI` chỉ ở ổ ngoài;
    - `TAI_TAO ∪ BI_MAT ∪ TAM` không ở nơi nào.
- Bài này không cần rclone nên không được bỏ qua.
