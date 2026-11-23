KẾT LUẬN: ĐẠT

Review chỉ đọc nhánh `de-xuat/toan-ven-tich-hop`, HEAD 1c94022, so với `origin/main` 792ab5e (task_0048fdf57ab8).
Không có mục CHẶN. Có 3 mục NÊN SỬA (đều là chữ trong tài liệu), 3 mục GHI NHẬN. Trước khi gộp còn một việc chưa ai làm được trên máy này: chạy kiểm thử và diễn tập với rclone thật (xem CHƯA XÁC MINH).

Tôi không sửa tệp, không commit, không stash, không đổi nhánh, không push. Có tạo một worktree tạm ở `%TEMP%\rv-toan-ven-task0048` và đã gỡ; `git worktree list` còn đúng 5 dòng như lúc đầu, `git status --porcelain` của cả bốn worktree rỗng.

## Đã kiểm, kết quả

| Việc | Kết quả |
|---|---|
| Lịch sử `origin/main..HEAD` | 7 commit (cd0a9fd, ce12601, 2b2f1d1, a352005, cbbc53c, f5bac7d, 1c94022), tác giả và người commit đều là danh tính noreply của repo |
| Thay đổi chưa commit | `git status` sạch; `git diff` và `git diff --cached` 0 byte |
| `git diff 5a63547 bce29b4` | 0 byte; cùng cây ace9948c |
| `git diff 730bee3 7025fa5` | 0 byte; cùng cây 997b5413 |
| `git diff e264f3a 3579dd7` | 0 byte; cùng cây 58761573 |
| Sáu commit cherry-pick | thông điệp trùng nguyên văn, `git patch-id --stable` trùng từng cặp với commit gốc |
| 5 tệp của nhánh sao lưu trên HEAD | `git diff 5a63547 HEAD -- <tệp>` 0 byte cho cả 5 |
| `docs/KIEN-TRUC.md`, `docs/SO-TAY-SU-CO.md` | tại f5bac7d: 0 byte so với 730bee3. Trên HEAD: phần khác với 730bee3 trùng hệt `git diff f5bac7d HEAD` (6+/6− và 1+/1−), tức chỉ đến từ 1c94022 |
| Không có gì của nhánh drive | `git diff origin/main HEAD -- cong-cu/drive-chuan-bi docs/HUONG-DAN-DRIVE-CHUAN-BI.md tests/test_drive_chuan_bi.py` 0 byte |
| Phạm vi của 1c94022 | đúng 5 tệp được phép: PROGRESS.md, TASKS.md, docs/KIEN-TRUC.md, docs/SO-TAY-SU-CO.md, docs/tien-do/2026-11.md |
| Gmail cá nhân | 0 địa chỉ ở tác giả, người commit và thông điệp của mọi commit sau 0580f5e trên cả bốn nhánh; 0 địa chỉ trong các dòng thêm của diff. Sáu commit cũ không còn ref nào chứa |
| Ba worktree sao-luu, tai-lieu, drive | `git status --porcelain` rỗng; HEAD bce29b4, 7025fa5, 3579dd7 |
| `python van-phong/src/build.py --check` | mã thoát 0: KHỚP, KHỚP |
| `python van-phong/test_server.py` | mã thoát 0: `Ran 530 tests in 67.220s`, `OK (skipped=17)`: 10 không có rclone, 6 không có pypdf, 1 chưa cài markitdown |
| `node cong-cu/drive-chuan-bi/kiem-thu.js` | mã thoát 0: `ĐẠT: 53/53 bài` |
| Kiểm thử mới trên mã cũ | worktree tạm tại origin/main, chép `tests/test_sao_luu.py` của HEAD vào, chạy `test_server.py test_sao_luu`: mã thoát 1, `Ran 32 tests`, `FAILED (failures=5, errors=3)`. Bài `test_thu_khoi_phuc_chi_so_duoc_co_la_chua_xac_minh` hỏng đúng lỗi cần sửa: mã cũ báo "đạt (2/2 tệp khớp mã băm SHA-256; kiểm toàn bộ: 4 tệp khớp)" khi 3 tệp chỉ so được cỡ. Trên HEAD cả bộ đạt |

### Commit tích hợp 1c94022 đối với mã trên HEAD

Thu hồi (bản 9933352, `cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs`):
- 50 MB: `toiDaBam: 50 * 1024 * 1024` (dòng 59); lớn hơn thì trả lý do "tệp lớn hơn 50 MB" (dòng 729); còn lại băm SHA-256 `getBlob().getBytes()` (dòng 730, 737-738).
- 200.000 ô: `toiDaO: 200000` (dòng 60); cộng số ô vùng dữ liệu mọi trang, quá thì chưa xác minh (dòng 719-720); băm JSON gồm tên trang, công thức ở ô có công thức, giá trị ở ô còn lại (dòng 721-724).
- Loại Google khác: mọi `application/vnd.google-apps.*` không phải Trang tính trả lý do "script không đọc được nội dung để so" (dòng 726-727). Đọc lỗi: dòng 731-733.
- Chữ trạng thái trùng nguyên văn: `ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG` (dòng 279), `ĐÃ THU HỒI, ĐÃ CHÉP NHƯNG CHƯA XÁC MINH NỘI DUNG n TỆP` (dòng 275, không có câu "Có thể xoá dòng này"), `ĐÃ THU HỒI QUYỀN, CHÉP THIẾU` (dòng 226, 254).
- Mô tả bản chép ghi giờ sửa tệp gốc và kết quả so (dòng 745-747, 766-769); tệp gốc sửa sau thì chép thêm bản mới (dòng 637-640).
- 53 bài: đúng với kết quả chạy.
- Bất biến 26 (dòng 320), dòng `chuan-bi-thu-muc.gs` ở mục 10 (dòng 412), ý 13 của mục 15 (dòng 512) đều mô tả cách này, không còn câu nào về MD5. Chữ ở dòng 412 khớp bảng trong `docs/HUONG-DAN-DRIVE-CHUAN-BI.md` dòng 80-83.

Sao lưu (`van-phong/thienkhu/phong/thu_kho.py`):
- Ba kết quả và điều kiện "chưa xác minh" chỉ khi mọi điều kiện khác qua: dòng 1211-1214; `ket_qua_thu()`, `thu_dat()` (dòng 434-441).
- "tối đa N tệp sửa sau lúc lượt sao lưu bắt đầu nên chưa so mã băm": chuỗi trong `_chu_thu`, trùng.
- Báo cáo sáng "chép xong ..., <trạng thái>, chưa tính là có bản sao lưu", bốn trạng thái của `THU_CHU`, lý do hỏng đứng cuối: dòng 1246-1268.
- Lịch đêm chỉ chép ra nơi nhận có `thu_dat`: dòng 989; phòng không tự bật: dòng 1230.
- Thẻ Cloud "Đã chép gần nhất ..." kèm `thu_chu`: `van-phong/src/js/truc-tiep.js` dòng 30, 35.

Mục 13: cụm "mã của repo" có 4 lần. Ba câu nhắc tới rclone chỉ nói về kết quả kiểm, mã thoát và việc repo không gọi lệnh `check` riêng; không câu nào nói rclone có hay không so mã băm khi chép. `tai_lieu.xep()`, `phien_ban._chep()`, `khoi_phuc.lay_ban()` còn trên HEAD; `lay_ban()` vẫn so SHA-256 sau khi main đổi `khoi_phuc.py` (dòng 124).

`docs/SO-TAY-SU-CO.md`: dòng "Thử khôi phục chưa xác minh được nội dung" ở dòng 127, nằm trong mục `## Sao lưu báo hỏng, quá hạn hay thử khôi phục không đạt` (dòng 108). Tên mục trùng nguyên văn với chuỗi `XU_LY_CHUA_XAC_MINH` (thu_kho.py dòng 270).

`PROGRESS.md`: bảng 49 dòng thành 30 (thêm 1, chuyển 20). 20 dòng #165 đến #145 (17 đến 19/11/2026) sang `docs/tien-do/2026-11.md` (100 thành 120 dòng). Dựng lại tệp tiến độ từ bản trước cộng dòng 38-57 của PROGRESS cũ ra đúng từng byte bản trên HEAD: không mất, không sửa dòng nào, đúng tháng, đúng thứ tự mới ở trên. Dòng mới đúng ba cột, nói rõ nhánh MD5 không gộp và vì sao, chưa chạy rclone thật, chưa chạy Apps Script thật, chưa gộp.

`TASKS.md`: sửa đúng một dòng đang có (dòng 8), không thêm việc.

Không tên công ty viết cứng, không địa chỉ thư, không bí mật trong các dòng 1c94022 thêm. Phạm vi chép (`BK_LOC`...) và `LENH_DUOC` không đổi; không lệnh xoá nào thêm.

## THUỘC VIỆC NÀY

Không có mục CHẶN.

NÊN SỬA 1. `PROGRESS.md` dòng 9: "Kiểm thử 530 bài đạt, bỏ qua 17". Bằng chứng: `Ran 530 tests ... OK (skipped=17)`: 530 là số bài đã chạy, gồm cả 17 bài bỏ qua, tức 513 đạt. Nên viết "chạy 530 bài: 513 đạt, 17 bỏ qua". Phần kể 17 bài bỏ qua vì gì thì đúng.

NÊN SỬA 2. `docs/SO-TAY-SU-CO.md` dòng 127 và `docs/KIEN-TRUC.md` dòng 389: "toà Sao Lưu ghi 'thử khôi phục chưa xác minh được nội dung'". Chỉ đúng khi chưa nơi nhận nào thử khôi phục đạt (thu_kho.py dòng 648-650). Khi nơi nhận kia đã thử đạt, hay lượt gần nhất hỏng, dòng đầu thẻ là chữ khác; ca này chỉ còn ở dòng chi tiết với chữ "thử khôi phục gần nhất chưa xác minh được nội dung" (dòng 681). Nên ghi thêm chữ ở dòng chi tiết để người điều hành nhận ra.

NÊN SỬA 3. `docs/KIEN-TRUC.md` dòng 389: "chữ kết quả luôn nêu số tệp khớp mã băm và số tệp chưa xác minh". `_chu_thu` chỉ nêu hai số của kiểm toàn bộ khi lần thử có `toan_bo` (thu_kho.py dòng 597). Lần thử gặp lỗi trước bước đó (dòng 1206-1208) thì không có hai số này; lần đó ra "không đạt", nên không gây báo đạt sai. Chữ "luôn" lấy theo `docs/HUONG-DAN-SAO-LUU.md` dòng 102 của nhánh đã duyệt. Nên bỏ "luôn".

GHI NHẬN 1. Quy tắc Sao lưu trong `CLAUDE.md`: sửa phần sao lưu thì chạy `cong-cu/dien-tap-phuc-hoi.py` và cập nhật mục "Đã chứng minh thế nào" (`docs/PHUC-HOI-HOST.md` dòng 113). Nhánh sửa `thu_kho.py` nhưng máy này không có rclone nên chưa làm được. PROGRESS nói thật điều này. Việc phải làm trên máy có rclone trước khi gộp.

GHI NHẬN 2. Tồn từ review vòng 3 của nhánh sao lưu, mã đã duyệt, không đổi: thẻ toà Sao Lưu vẫn mở đầu "Có bản sao lưu, ..." (thu_kho.py dòng 649-650) và dòng chi tiết vẫn "đạt gần nhất ..., chép N tệp" (dòng 679) cho nơi nhận chưa thử khôi phục đạt, trong khi báo cáo sáng ghi "chưa tính là có bản sao lưu". Tài liệu tích hợp không hứa hơn mã ở điểm này.

GHI NHẬN 3. Bản ghi cũ trong sổ ghi đạt mà không có `toan_bo` vẫn tính là đạt: `tests/test_sao_luu.py` dòng 517 khẳng định điều đó. Bất biến 6 ("chỉ đạt khi ... kiểm toàn bộ") đúng với mọi lần thử do mã hiện tại chạy. Tôi không biết sổ trên máy host có bản ghi kiểu cũ đó không.

## NGOÀI PHẠM VI (đã có trên origin/main, không tính vào kết luận)

1. `cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs` dòng 205-206: chú thích của `chayThuHoi_` còn ghi trạng thái "ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ (... đều có bản chép đúng cỡ)", trái với mã sau 9933352 (`chuXongTh_`, dòng 271-280). `git blame`: dòng có từ 0580f5e, 9933352 không cập nhật.
2. `docs/KIEN-TRUC.md`, dòng `chuan-bi-thu-muc.gs`: "Chỉ tạo thư mục và thêm quyền" không kể việc tắt quyền chia sẻ lại của người chỉnh sửa (`setShareableByEditors(false)`, .gs dòng 499, 505, 509). `kiem-thu.js` tự kể lệnh này trong danh sách ghi Drive. Chữ có từ origin/main, hai nhánh không đụng. Cũng trên origin/main, dòng này còn ghi "không gỡ hay hạ quyền, không đụng tệp" dù mã đã có Thu hồi; nhánh tích hợp sửa đúng phần đó.
3. Thu hồi: bản chép bị ngắt giữa chừng (mô tả còn "đang kiểm") được xếp vào chưa xác minh với lý do "chưa kiểm xong bản chép" (.gs dòng 644-648), rồi dòng được đánh dấu xong (`dau.xong = true`, dòng 229-230, 257-258), nên lượt sau không tự so lại. Trạng thái vẫn nói thật là chưa xác minh; người điều hành phải mở so tay.
4. .gs dòng 2, 4, 41, 43, 47, 62: tên công ty, tài khoản mẹ, mã thư mục và mã bảng viết cứng trong chú thích và `CAU_HINH` (từ 9a9b534, 22/11/2026), so với quy tắc "mã mới không chứa tên công ty". Script chạy ngoài máy chủ nên không đọc được `cau-hinh.json`; nêu để chủ dự án quyết.

## CHƯA XÁC MINH

1. rclone thật. Máy này không có rclone (`shutil.which('rclone')` trả None): 10 bài bị bỏ qua (`test_sao_luu_that`, `test_tri_thuc.test_dien_tap_chay_tron`), tôi không chạy `dien-tap-phuc-hoi.py`. Chưa ai chứng minh trên HEAD này bằng rclone thật hai điều mã dựa vào: rclone in dòng "N hashes could not be checked" và vẫn tính các tệp đó vào "matching files" (thu_kho.py dòng 89-91, viết theo mã nguồn rclone); và `cryptcheck` với Drive mã hoá thật có báo dòng đó cho tệp nào không. Nếu có, mọi lần thử sẽ ra "chưa xác minh" và lịch đêm ngừng chép: đúng yêu cầu, nhưng chủ dự án cần biết trước khi gộp.
2. Apps Script thật trên Google: chỉ có Drive và Sheet giả lập của `kiem-thu.js`.
3. Chữ trên thẻ Cloud: chỉ đọc mã `truc-tiep.js`; không có kiểm thử nào khẳng định chữ đó, tôi không mở trang.
4. Hai kết luận "Fable ĐẠT vòng 3" trên 5a63547 và 730bee3: tôi không đọc lại hai báo cáo đó, chỉ kiểm cây và từng tệp giống hệt.
5. Phía GitHub: tôi không gọi mạng. `git branch -r` không có nhánh `toan-ven` nào, nên sáu commit cũ có gmail chưa thấy dấu hiệu đã đẩy lên; chúng còn trong kho đối tượng và reflog cục bộ cho tới khi git dọn.
