KẾT LUẬN: ĐẠT

Review chỉ đọc, vòng 3 (vòng cuối), nhánh `de-xuat/sao-luu-toan-ven`, HEAD `5a63547` (cha `1798025`, `a51e185`, gốc `0580f5e`), task_0ac87dd3d75d.
Không có mục CHẶN. Có 3 mục NÊN SỬA và 10 mục GHI NHẬN. Soát lại cả ba commit, không chỉ phần vòng 3.

## Đã kiểm gì, kết quả thật

| Lệnh | Mã thoát | Dòng tóm tắt |
|---|---|---|
| `python van-phong/test_server.py test_sao_luu` | 0 | `Ran 32 tests in 1.229s`, `OK` |
| `python van-phong/src/build.py --check` | 0 | `KHỚP`, `KHỚP` |
| `python van-phong/test_server.py` (cả bộ) | 0 | `Ran 530 tests in 69.733s`, `OK (skipped=17)`: 9 bài `SaoLuuThat` và `TriThuc.test_dien_tap_chay_tron` (máy này không có rclone), 6 bài `DocMotPhan` (không có pypdf), 1 bài markitdown |
| Bài mới trên `1798025`: `git worktree add --detach %TEMP%\rv3-sao-luu-179 1798025`, chép `tests/test_sao_luu.py` của HEAD vào, `python van-phong/test_server.py test_sao_luu` | 1 | `Ran 32 tests`, `FAILED (failures=1, errors=1)` |
| Cùng worktree, bỏ riêng dòng 623 của tệp kiểm thử (khẳng định khoá `thu_chu`), chạy `SaoLuu.test_bao_cao_sang_qua_phong_bao_cao_khong_mat_trang_thai_thu_khoi_phuc` | 1 | `Ran 1 test`, `FAILED (failures=1)`, hỏng đúng ở khẳng định về dòng sau khi cắt |
| Bài mới trên `0580f5e` (cùng cách, `%TEMP%\rv3-sao-luu-058`) | 1 | `Ran 32 tests`, `FAILED (failures=5, errors=3)` |
| `git diff --check san-sang-van-hanh...HEAD` | 0 | sạch |

Bài mới trên `1798025` (mã vòng 2), đúng hai bài hỏng:
- `test_bao_cao_sang_qua_phong_bao_cao_khong_mat_trang_thai_thu_khoi_phuc`: ERROR `KeyError: 'thu_chu'` ở `tests/test_sao_luu.py:623`. Dừng ở đây nên chưa tới phần cắt dòng. Tôi bỏ riêng dòng 623 trong worktree tạm rồi chạy lại: FAIL ở khẳng định `assertRegex` (dòng 635 của tệp gốc), dòng mã cũ sau khi cắt là
  `- Sao lưu: Google Drive chép xong 15:51 23/11, thử khôi phục chưa xác minh, chưa tính là có bản sao lưu, hỏng 15:51 23/11: Google Drive không còn cho phép (đăng nhập hết hạn hoặc bị gỡ quyền): ngắt rồi đăng nhập lại ở toà Cloud Mất quyền quanh ngày thứ 7 sau khi nối thường là vì ứng dụng Google còn ở `
  (mất hẳn ổ ngoài). Vậy bài có chứng minh phần cắt dòng; lời khai của worker (KeyError) thì chưa. Xem NÊN SỬA 3.
- `test_tep_sua_sau_luot_sao_luu_duoc_neu_ro_khong_doi_dieu_kien_dat`: FAIL, mã cũ in `1 tệp sửa sau lúc lượt sao lưu bắt đầu nên chưa so mã băm (lượt sau chép bản mới)`.

Trên `0580f5e` (mã gốc): `test_thu_khoi_phuc_chi_so_duoc_co_la_chua_xac_minh` FAIL `AssertionError: True is not false : Thử khôi phục từ Google Drive (...) đạt (2/2 tệp khớp mã băm SHA-256; kiểm toàn bộ: 4 tệp khớp)`, đúng lỗi chủ dự án nêu (nhật ký có "3 hashes could not be checked", mã 0, mã gốc vẫn ghi đạt). Trên HEAD cả 32 bài đạt.

Hai worktree tạm đã gỡ (`git worktree remove --force`, mã 0); `git worktree list` còn 4 mục như lúc đầu.
Workspace: `git status --short`, `git diff`, `git diff --cached` trống lúc bắt đầu và lúc kết thúc; HEAD vẫn `5a63547`. Không có thay đổi chưa commit.

Phạm vi: `git diff --stat san-sang-van-hanh...HEAD` = 5 tệp, 313 thêm, 26 bớt: `docs/HUONG-DAN-SAO-LUU.md`, `tests/test_sao_luu.py`, `van-phong/index.html`, `van-phong/src/js/truc-tiep.js`, `van-phong/thienkhu/phong/thu_kho.py`. Đều trong danh sách được sửa; `thu_ky.py` không đổi. `git diff --stat 1798025..HEAD` = cùng 5 tệp, 74 thêm, 18 bớt. `5a63547` là commit mới trên `1798025` (không amend), thông điệp tiếng Việt, kết thúc bằng `Co-Authored-By: Claude Opus 5.5`.

Căn cứ rclone: tôi tự tải `fs/operations/check.go` (nhánh master của kho công khai rclone, không gửi gì của dự án ra ngoài). Dòng 172-175: `c.matches.Add(1)` rồi `c.noHashes.Add(1)`; dòng 260-264 in `%d hashes could not be checked` và `%d matching files`. Khớp chuỗi `_KHONG_KIEM` dò (`thu_kho.py:91`) và phép trừ ở `thu_kho.py:598`.

Phép thử riêng (dữ liệu mẫu, thư mục tạm, dùng khung kiểm thử của repo), nằm cạnh báo cáo này:
- `probe_rv3.py`, kết quả `probe-out.txt`: 7 nhóm ca phía Python (P1 đến P7).
- `probe_js.js`, kết quả `js-src.txt`: chạy đúng hàm `calcLS` của `van-phong/src/js/truc-tiep.js` bằng node với 11 trạng thái; chạy lại trên `van-phong/index.html` cho kết quả giống hệt.

## THUỘC VIỆC NÀY

### Phần đúng, đã kiểm

Cả nhánh:
- `khong_kiem > 0` thì `dat = False`, `ket_qua = 'chua-xac-minh'`, có lý do và tin báo (`thu_kho.py:1188-1189`, `1212-1221`). Mọi chỗ quyết định (lịch đêm `:989`, bật tự động `:1226-1231`, tự chuẩn bị `:731-733`, nút `:773`, Cần để ý `mien.py:248`) đi qua `thu_dat` (`:434-441`), tức qua `ket_qua_thu` (`:282-291`).
- Sổ cũ ghi đạt mà còn tệp chỉ so cỡ: không tính là đạt (P5). Lệnh kiểm quá giờ, ném lỗi, mã 0 mà không có số liệu, vừa lệch vừa chỉ so cỡ: đều không đạt (P6).
- Bảo mật: `LENH_DUOC` (`:92`) không đổi; phần thêm không có lệnh hay cờ rclone mới, không lệnh xoá lên đích, không đổi quyền `drive.file`, không hàm ghi Drive, không đụng `BK_LOC`, `BK_LOC_CLOUD`, `SENS`. Dòng thêm không có tên công ty, tên hệ thống, khoá, số tiền, tên người, tên tệp. Giao thức hộp thư không đụng.
- Tương thích: sổ chỉ thêm `ket_qua`, `chua_xac_minh`, `sua_sau`; `toan_bo` giữ sáu khoá cũ; trạng thái chỉ thêm `thu.ket_qua`, `dich[k].thu_kq`, `dich[k].thu_chu`.

Vòng 3:

(1) `bao_cao()` (`thu_kho.py:1246-1268`):
- Trạng thái của mọi nơi nhận đứng trước, rồi "sao lưu tự động đang tắt", rồi lý do hỏng. Phần trạng thái dài nhất có thể có là 257 ký tự (Drive "chưa thử khôi phục lại sau lần nối lại", ổ ngoài "thử khôi phục chưa xác minh", cả hai kèm "lịch đêm không chép ra đây"); tên nơi nhận và dạng giờ là cố định nên không thể dài hơn. Vậy trạng thái thử khôi phục không bao giờ bị cắt ở 300 ký tự (`thu_ky.py:120`).
- Ca của bài mới, nguyên văn sau khi cắt (P1), khớp lời worker:
  `- Sao lưu: Google Drive chép xong 15:52 23/11, thử khôi phục chưa xác minh, chưa tính là có bản sao lưu, lịch đêm không chép ra đây; ổ ngoài chép xong 15:52 23/11, thử khôi phục chưa xác minh, chưa tính là có bản sao lưu, lịch đêm không chép ra đây; Google Drive hỏng 15:52 23/11: Google Drive không cò`
- Ca xấu hơn bài chưa dựng (P2: Drive vừa nối lại nên chữ dài nhất, lượt hỏng vì mất quyền, ổ ngoài chưa xác minh): cả hai trạng thái còn nguyên, dòng kết thúc ở `; Google Drive hỏng 15:52 30/11: Google Dri`.
- Bài mới đi qua `ThuKy.soan` thật, không sửa `thu_ky.py`.
- Còn một ca xấu hơn nữa mà cách xếp mới làm lộ ra: NÊN SỬA 1.

(2) Khoá `thu_chu` (`thu_kho.py:273-279`, `:582`):
- Chỉ thêm khoá; khoá cũ của từng nơi nhận không đổi (P4h liệt kê đủ 13 khoá).
- Giá trị là một trong năm chuỗi cố định: rỗng (đã đạt), "chưa thử khôi phục", "thử khôi phục chưa xác minh", "thử khôi phục không đạt", "chưa thử khôi phục lại sau lần nối lại" (P4a đến P4g). Không tên tệp, khoá, số tiền, tên người.
- Thẻ Cloud (`van-phong/src/js/truc-tiep.js:30`, `:35`) dùng đúng khoá đó. Nơi đã đạt giữ chữ cũ "Bản sao lưu đạt gần nhất ...", "Đạt gần nhất ..., chép N tệp." Nơi chưa đạt: "Đã chép gần nhất ..., thử khôi phục chưa xác minh" và "Chép xong gần nhất ..., chép N tệp; thử khôi phục chưa xác minh, chưa tính là có bản sao lưu."
- Dữ liệu thiếu khoá (máy chủ cũ không có `thu_chu`, `thu_kq`, hay cả `thu_dat`; `thu_chu` là null; không có `dich.cloud`): không ném lỗi, chữ lùi về "chưa thử khôi phục".
- Chế độ mô phỏng: `calcLS` chỉ được gọi ở `truc-tiep.js:116` với dữ liệu trực tiếp, nên `#mo-phong` không đi qua đoạn sửa.
- `index.html` khớp `src` (`build.py --check` và phép thử node).

(3) Chữ `sua_sau` (`thu_kho.py:600-602`): "tối đa N tệp sửa sau lúc lượt sao lưu bắt đầu nên chưa so mã băm (đếm cả tệp bộ lọc vốn không chép)". Cách đếm không đổi (`len(sau)`, `:1148`, `:1159`); điều kiện đạt không xét số này. P7: kho có sổ nằm trong `Nhat-ky`, một tệp trong `.claude`, một tệp tên giống mật khẩu cho `sua_sau=3`, vẫn đạt; chỉ một trong ba tệp thuộc phạm vi chép, nên "tối đa" là đúng. Tệp không đọc được giờ sửa không vào danh sách, tức vẫn bị so: số này không thể báo thiếu.

### NÊN SỬA

1. **Cách xếp mới của dòng báo cáo sáng có thể cắt mất "ổ ngoài hỏng" trong khi "ổ ngoài đạt ..." còn đó.** Ca P3: cả hai nơi nhận đã thử khôi phục đạt, tự động đang bật, lượt gần nhất của cả hai cùng hỏng, Drive hỏng vì mất quyền quanh ngày thứ 7 (lý do kèm gợi ý Testing, 278 ký tự). Dòng đủ dài 443 ký tự; sau khi cắt:
   `- Sao lưu: Google Drive đạt 15:52 23/11; ổ ngoài đạt 15:52 23/11; Google Drive hỏng 15:52 23/11: Google Drive không còn cho phép (...) Mất quyền quanh ngày thứ 7 sau khi nối thường là vì ứng dụng Google còn ở chế độ Testing: vào Google`
   Phần `; ổ ngoài hỏng 15:52 23/11: Không thấy ổ ngoài` bị cắt. Ở mã vòng 2 và mã gốc, ca này mất hẳn ổ ngoài khỏi dòng; nay dòng còn "ổ ngoài đạt <giờ lượt đạt cũ>" mà không còn chữ hỏng. Không xếp CHẶN vì: nơi đó đã thử khôi phục đạt và giờ ghi là giờ lượt đạt thật; tin lượt hỏng thì mã cũ cũng mất; cùng tệp báo cáo có mục Cần để ý `sao-luu-hong-ngoai` mức cao (P3), lúc hỏng có tin "Sao lưu có lỗi"; và chỉ xảy ra khi có gợi ý Testing (lý do ngắn hơn thì còn đủ, P3b 212 ký tự). Điều phối đọc tiêu chí "hồi quy" chặt hơn thì đây là mục cần cân nhắc. Cách sửa gọn: thêm dấu ngắn ", hỏng <giờ>" vào phần trạng thái của nơi có lượt gần nhất hỏng (hai nơi thêm 36 ký tự, phần trạng thái dài nhất thành 293, vẫn dưới 300), lý do vẫn để cuối.

2. **Thẻ toà Sao Lưu (máy chủ soạn) chưa theo cùng cách với báo cáo sáng và thẻ Cloud.** `thu_kho.py:679-682`: phần chi tiết vẫn ghi "Google Drive (mã hoá): đạt gần nhất 15:52 23/11, chép 3 tệp; thử khôi phục gần nhất chưa xác minh được nội dung" (P4d). `:649-650`: dòng chính ghi "Có bản sao lưu, thử khôi phục chưa xác minh được nội dung", trong khi báo cáo sáng và mục Cần để ý ghi "chưa tính là có bản sao lưu". Khi lần thử gần nhất không đạt, thẻ ghi "Có bản sao lưu, chưa thử khôi phục" và "; chưa thử khôi phục" (P4c), sai với việc đã thử và không đạt. Trạng thái thử khôi phục đứng ngay trong cùng câu và thẻ ở trạng thái chờ, nên không phải báo sai thành đạt; nhưng đây là chỗ cuối còn chữ "đạt" cho nơi chưa thử khôi phục đạt. Khoá `thu_chu` đã có sẵn để dùng. Có từ trước vòng 3 (vòng 2 nêu ở mục 9); yêu cầu vòng 3 chỉ giao thẻ Cloud.

3. **Bài kiểm mới hỏng trên mã cũ vì thiếu khoá, không vì dòng bị cắt.** `tests/test_sao_luu.py:623` (khẳng định `thu_chu`) đứng trước các khẳng định về dòng sau khi cắt (`:630-638`), nên trên `1798025` bài dừng ở `KeyError`. Phần cắt dòng vẫn đúng (bằng chứng ở bảng trên). Nên chuyển dòng 623 xuống cuối bài hay tách thành bài riêng, và thêm khẳng định cho các giá trị còn lại của `thu_chu` (rỗng khi đã đạt, không đạt, chưa thử, nối lại): hiện chỉ có một giá trị được kiểm trực tiếp, `_bao_cao_noi` tự gọi `chu_thu_noi` chứ không đọc khoá này.

### GHI NHẬN

4. Chữ thẻ Cloud trong JS không có kiểm thử tự động (worker đã ghi rõ chỉ kiểm bằng đọc). Phép thử node của tôi cho kết quả đúng ở 11 trạng thái.
5. Drive nối lại sau lần thử đạt: dòng chính của thẻ Cloud ghi đúng "chưa thử khôi phục lại sau lần nối lại", nhưng phần chi tiết vẫn có "Thử khôi phục gần nhất <giờ>: đạt (...)" vì `thu.dat` trong trạng thái không xét lần nối (`thu_kho.py:564`). Có từ trước.
6. Một nơi đã đạt và trong lịch, nơi kia chưa xác minh: thẻ Sao Lưu vẫn sẵn sàng, "Sao lưu gần nhất vừa xong", giờ lấy cả lượt chép ra nơi chưa xác minh (P4f, `:552`, `:560`); dải số đo trên trang cũng lấy giờ đó (`bang-dieu-hanh.js:80`). Chi tiết và Cần để ý có nói. Có từ trước.
7. Tài liệu: `docs/HUONG-DAN-SAO-LUU.md:104-105` chưa nêu trạng thái thứ tư "chưa thử khôi phục lại sau lần nối lại"; các gạch đầu dòng mới nằm sau đoạn kết của bước 2. `docs/KIEN-TRUC.md:319` (bất biến 6) chưa nhắc trạng thái chưa xác minh; hành vi mới chặt hơn, không trái; tệp ngoài danh sách được sửa.
8. Điều kiện tích hợp: `docs/SO-TAY-SU-CO.md:108` trên nhánh này có đúng tiêu đề mục được trỏ tới, nhưng chưa có dòng cho ca "chỉ so được cỡ" (dòng đó ở nhánh tài liệu). Gộp nhánh này trước thì lời trỏ dẫn tới mục chưa có hướng dẫn.
9. Sổ bị sửa tay: `khong_kiem` là chuỗi không phải số hay số âm thì vẫn tính là đạt; `sua_sau` là `true` thì chữ ghi "tối đa 1 tệp" (P5). Sổ do máy chủ tự ghi bằng số nguyên. Như vòng 1 và 2, chưa đổi.
10. Chữ: "(đếm cả tệp bộ lọc vốn không chép)" dùng từ kỹ thuật với người điều hành; "0 tệp chưa xác minh" đứng liền "tối đa N tệp ... chưa so mã băm" đọc hơi chỏi. Trên máy host vế này gần như luôn có vì sổ và nhật ký nằm trong `Nhat-ky` (tài liệu đã nói).
11. Kiểm toàn bộ quá giờ: chữ ghi "0 tệp khớp mã băm, 0 tệp chưa xác minh" (P6); đầu câu là "không đạt" và có lý do. Chú thích `thu_kho.py:89-90` viết mã thoát chỉ khác 0 khi lệch hay thiếu; lỗi đọc mã băm cũng làm mã khác 0, mã xử lý đúng.
12. Biến môi trường `RCLONE_SIZE_ONLY` trên máy host sẽ biến kiểm toàn bộ thành so cỡ mà `khong_kiem` vẫn 0 (`check.go:138`; `may_chu/sao_luu.py:15-20` chuyển nguyên môi trường). Cần chủ máy tự đặt biến đó. Như vòng 1 và 2, chưa thử.
13. `PROGRESS.md`, `TASKS.md` chưa cập nhật (đề bài: điều phối lo; CLAUDE.md đòi trong cùng PR).

### Đã biết, điều phối xử lý (không tính vào kết luận)

- Tác giả của `a51e185` và `1798025` là `unknown` với địa chỉ gmail cá nhân của chủ; `5a63547` đã đúng tên và địa chỉ noreply.
- Máy này không có rclone (`shutil.which('rclone')` trả `None`, không có `C:\rclone\rclone.exe`): 10 bài rclone thật bị bỏ qua, diễn tập `cong-cu/dien-tap-phuc-hoi.py` chưa chạy, mục Đã chứng minh của `docs/PHUC-HOI-HOST.md` chưa cập nhật (đúng, vì chưa có kết quả thật). CLAUDE.md mục Sao lưu đòi chạy diễn tập khi sửa phần này.

## NGOÀI PHẠM VI (commit cũ của `san-sang-van-hanh`, không tính vào kết luận)

Tôi chỉ kiểm lại bằng tìm chuỗi các điểm hai vòng trước đã nêu, không soi từng dòng các commit đó:
- `cong-cu/tu-khoi-dong.py:29, 58`: viết cứng tên công ty trong mã mới (`TEN = 'Bao Long\\Trung tam'`, dòng mô tả tác vụ). Trái quy tắc "mã mới không chứa tên hệ thống hay tên công ty".
- Cùng tệp `:95`: đăng ký tác vụ Task Scheduler chạy cùng Windows (`schtasks /Create`), chỉ khi người điều hành tự chạy và tự gõ mật khẩu. Báo để chủ biết vì quy tắc 8.
- `cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs:2, 5, 515`: tên công ty viết cứng; `:711-712` gỡ quyền Drive khi nhân sự nghỉ việc. Thuộc nhánh Drive.
- `van-phong/thienkhu/khoi_phuc.py:35-40`: chạy `icacls` để khoá quyền thư mục của chính nó. Chỉ báo.

## CHƯA XÁC MINH

- Hành vi thật của `rclone check` và `cryptcheck` trên máy host (bản rclone ở đó in đúng chuỗi hay không, bộ mẫu có ra "hashes could not be checked" hay không): máy này không có rclone. Tôi chỉ đối chiếu mã nguồn nhánh master.
- Thẻ Cloud trên trình duyệt thật: tôi chạy hàm `calcLS` bằng node với trạng thái mẫu, không mở trang, không gọi `/api/state` của máy chủ đang chạy.
- Sổ thật trên máy host có lần thử cũ ghi đạt mà `khong_kiem > 0` hay không: tôi không đọc `C:\Kho`.
- Tin Telegram: chỉ đọc mã, chưa thử gửi.
- Các commit cũ ngoài vùng sao lưu: không soi từng dòng.
