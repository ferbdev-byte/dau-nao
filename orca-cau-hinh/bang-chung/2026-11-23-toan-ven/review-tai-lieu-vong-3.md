KẾT LUẬN: ĐẠT

Tôi đã đọc toàn bộ diff của nhánh de-xuat/tai-lieu-toan-ven (HEAD 730bee3, 3 commit, chỉ 2 tệp tài liệu), mở từng tệp và hàm mà bất biến 6, 26, mục 10 và mục 13 kể ở mã 0580f5e, đối chiếu với commit mới nhất của hai nhánh mã (de-xuat/sao-luu-toan-ven 1798025, de-xuat/drive-toan-ven b2b1516), dựng thử mục 15 bằng một trình hiển thị markdown và chạy các lệnh kiểm; không sửa, không commit gì. Không có mục CHẶN: mọi mục CHẶN và NÊN SỬA của vòng 1 và vòng 2 đã sửa đúng với mã, định dạng không gãy; còn 1 NÊN SỬA (câu trùm của mục 13 xếp cả hai luồng rclone vào "luồng chưa so mã băm") và các GHI NHẬN. Việc còn lại thuộc lúc tích hợp: chỉ gộp nhánh này cùng hoặc sau hai nhánh mã, và sửa một cụm từ ở mục 13 nếu điều phối đồng ý.

== THUỘC VIỆC NÀY ==

1. NÊN SỬA. Câu trùm của mục 13 ngầm xếp hai luồng rclone vào "chưa so mã băm".
- Hai câu riêng đạt yêu cầu đã dặn. Câu về drive.py (docs/KIEN-TRUC.md:524) chỉ ghi "dùng rclone copy, không có lệnh check riêng sau lượt; một lượt là trọn khi rclone trả mã 0, liệt kê được và ghi được sổ phiên bản". Câu về bàn giao Drive (:523) chỉ ghi điều bàn và máy chủ làm. Không câu nào nói rclone có hay không so mã băm khi tải.
- Nhưng tên mục (:512 "Còn luồng chép chưa so mã băm nội dung"), câu "Dưới đây là các luồng chưa so" (:512) và đầu nhóm 2 (:519 "... mà không kiểm bản chép") trùm lên cả hai luồng đó. Người đọc sẽ hiểu kéo Drive không có phép so mã băm nào.
- Tài liệu chính thức của rclone (rclone.org/docs, cờ --ignore-checksum): "Normally rclone will check that the checksums of transferred files match, and give an error "corrupted on transfer" if they don't." Lệnh của repo không dùng cờ đó: drive.py:600-601 và :614-615, tram/drive_ban.py:306, :361, :365; tìm `ignore-checksum|--checksum|size-only|ignore-size` trong hai tệp: 0 dòng. Trang rclone.org/bisync ghi Google Docs trên Drive có cỡ -1 và không có mã băm.
- Vì sao không CHẶN: không câu nào nói thẳng về rclone; so với mã của repo thì câu đúng (mã của repo không so); đây là danh sách điểm yếu nên lệch theo hướng nói nặng hơn, không hứa bảo đảm nào.
- Sửa gọn: thêm "mã của repo" vào câu trùm ("Dưới đây là các luồng mà mã của repo chưa so"), hoặc ghi ở hai luồng rclone rằng việc rclone tự so mã băm lúc chép chưa xác minh trên máy host.

2. GHI NHẬN. Điều kiện tích hợp: các câu sau chỉ đúng khi có hai nhánh mã. Không gộp nhánh này trước chúng.
- Cần de-xuat/sao-luu-toan-ven (1798025):
  - bất biến 6, vế "còn tệp nào chỉ so được cỡ thì lần thử là chưa xác minh, không tính là đạt" (KIEN-TRUC.md:319);
  - cột "Được giữ bởi" của bất biến 26, phần ThuKho (:320);
  - dòng thu_kho.py ở mục 10 (:389);
  - docs/SO-TAY-SU-CO.md:127;
  - "thử khôi phục sao lưu" trong danh sách đã so của mục 13 (:512).
  - Ở 0580f5e: `doc_kiem()` đọc `khong_kiem` (thu_kho.py:249) nhưng `_thu_lam()` không dùng (thu_kho.py:1117-1121, :1141-1142), nên tệp chỉ so được cỡ vẫn tính đạt.
  - Ở 1798025: `_thu_lam()` thêm lý do khi `tb['khong_kiem']` khác 0; `ket_qua_thu()` trả 'dat', 'chua-xac-minh' hay 'khong-dat'; `thu_dat()` chỉ đúng khi kết quả là 'dat', kể cả bản ghi cũ trong sổ. Lần thử có thêm lý do khác thì ra "không đạt" chứ không phải "chưa xác minh"; cả hai đều không tính là đạt, nên câu bất biến 6 không sai.
- Cần de-xuat/drive-toan-ven (b2b1516):
  - cột "Được giữ bởi" của bất biến 26, phần Thu hồi (:320);
  - câu "Bản chép khi Thu hồi chỉ tính là đủ khi khớp mã băm nội dung..." ở dòng .gs mục 10 (:412);
  - "Thu hồi" trong danh sách đã so của mục 13 (:512).
  - Ở 0580f5e: cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs:196, :223, :639 ghi "đúng cỡ", không có MD5.
  - Ở b2b1516: "ĐÃ CHÉP ĐỦ" chỉ khi mọi tệp khớp MD5, còn lại là "CÒN TỆP CHƯA XÁC MINH NỘI DUNG" (.gs:280-288, :754); `setDescription` chỉ gọi trên bản chép (.gs:817, :821); không có `setTrashed`, `moveTo`, `setOwner`, `setSharing`.
- Ba nhánh không sửa chung tệp nào (`git diff --stat 0580f5e <nhánh>`): nhánh sao lưu sửa HUONG-DAN-SAO-LUU.md, tests/test_sao_luu.py, thu_kho.py; nhánh Drive sửa chuan-bi-thu-muc.gs, kiem-thu.js, HUONG-DAN-DRIVE-CHUAN-BI.md.
- Chữ khớp giữa hai bên: đầu dòng SO-TAY:127 ("Thử khôi phục chưa xác minh được nội dung: có tệp chỉ so được cỡ") giống chữ thẻ và lý do của 1798025 ("thử khôi phục chưa xác minh được nội dung", "%d tệp chỉ so được cỡ, chưa xác minh nội dung bằng mã băm"). Chữ báo của họ trỏ "mục Sao lưu báo hỏng, quá hạn hay thử khôi phục không đạt", đúng tên mục ở SO-TAY:108.

3. GHI NHẬN. Các mục của vòng 1 và vòng 2 đã sửa đúng, không sinh lỗi mới.
- Vòng 1 CHẶN (bất biến 26 hứa rộng hơn mã): theo hướng (b) của điều phối, câu bất biến giữ nguyên, mục 13 thêm vào mục 15.
- Vòng 1 NÊN SỬA (tệp mẫu ở bất biến 6): chữ khớp `mau_dat` (thu_kho.py:1141), `_thu_tep()` (:1049-1053), `_kiem_toan_bo()` với `tep_sua_tu` (:1083), điều kiện lệch và thiếu (:1117).
- Vòng 1 NÊN SỬA (dòng sổ tay): SO-TAY:127 đã nêu hậu quả với lịch đêm; khớp `sao_luu(auto)` lọc theo `thu_dat` (thu_kho.py:926), Sao lưu ngay không lọc (:717, :922).
- Vòng 2 CHẶN: mục 13 nay ghi "đã biết tới ngày 23/11/2026 ... danh sách có thể chưa đủ" và có đủ năm luồng 1a đến 1e.
- Vòng 2 NÊN SỬA 2: câu "chỉ được giữ ở..." đã thay bằng danh sách có `tai_lieu.xep()`, `phien_ban._chep()`, `khoi_phuc.lay_ban()`; không còn trái đoạn "Xếp tài liệu vào kho" (KIEN-TRUC.md:530).
- Vòng 2 NÊN SỬA 3: có nhánh thứ hai của `tim_ban()` và `ban_truoc()`.
- Vòng 2 NÊN SỬA 4: chỗ trỏ sổ tay ghi rõ "phần bàn giao bằng cách chia sẻ cho B, C, bước 4" (SO-TAY:55, :59).
- 730bee3 chỉ đổi mục 13 (`git diff --stat 5380c43 730bee3`: docs/KIEN-TRUC.md, +15 −1). Bất biến 6, 26, dòng thu_kho.py, SO-TAY:127 và cụm "và khi người điều hành đã bật" không đổi.

4. GHI NHẬN. Đối chiếu từng ý của mục 13 với mã ở 0580f5e: đều đúng.
- Ba hàm đã so mã băm:
  - `tai_lieu.xep()`: băm nguồn (tai_lieu.py:1287), băm bản tạm rồi mới đặt vào chỗ (:1302-1306);
  - `phien_ban._chep()`: phien_ban.py:119, :123-127;
  - `khoi_phuc.lay_ban()`: khoi_phuc.py:78, :91-95.
- Nhóm 1:
  - `so_sach.giu()`: so cỡ bản tạm (so_sach.py:72-76), ghi sổ (:88), kho `Luu-tru\_Ke-toan` (:27);
  - `cs_giu_ban()`: cùng cỡ và giờ sửa thì bỏ qua (may_chu/chia_se.py:407), kho `_Drive-chung` (:318);
  - `tim_ban()`: cùng cỡ, giờ sửa lệch tới 2 giây (lay_lai.py:112); nhánh hai theo giờ cất trong 600 giây (:114-116, `MOI` ở :25); `ban_truoc()` theo giờ cất (:120-125);
  - `ll_xoa()` với `_con_lai()`: may_chu/lay_lai.py:74-82, :104;
  - `giu_tam.luot()`: tram/giu_tam.py:146, chỉ `xoa` vào sổ (:152-153).
- Nhóm 2:
  - `tai_lieu.giao()`: `shutil.copyfile`, không kiểm (tai_lieu.py:935); trả `da-giao` ở tai_lieu.py:1061 và may_chu/tai_lieu.py:311-315;
  - `_giao()`: `os.link`, không được thì `shutil.copy2` (may_chu/chia_se.py:505-508); `cs_lay()` trả `da-giao` (:574, :592);
  - `chep_lai()`: lay_lai.py:200-208; `ll_lam()` trả `da-lay` (may_chu/lay_lai.py:197, :207);
  - bàn giao Drive: bàn ghi `sach` khi mã thoát 0 (tram/drive_ban.py:361-369) và chỉ báo khi lượt không có lỗi (:379-380); máy chủ ghi `CS['sach']` (may_chu/chia_se.py:233-235), `_cs_chot()` (:144-152), câu báo (:238); trên đường này không có phép so cỡ, mã băm hay xem tệp;
  - drive.py: `lenh_keo()` (:597-601) và `lenh_lay_mot()` (:611-615) là `rclone copy`; `_keo_het()` tính `tron` ở :761, :769, :780; không có lệnh check trong tệp; đích `Luu-tru\_Drive` (:231);
  - sổ tay: SO-TAY:28 và :31 (bước 2, "có đủ file"); SO-TAY:47, :55 và :59 (bước 4, "có đủ").
- Mục 13 không có đề xuất cách sửa, không suy đoán lý do; câu kết vẫn là chưa sửa, chờ chủ dự án quyết.

5. GHI NHẬN. Mấy chỗ nói chưa trọn, không làm câu nào thành sai.
- `tai_lieu.giao()` có ba nơi gọi; mục 13 ghi "nơi gọi trả phiếu da-giao". Nơi thứ ba, may_chu/lich.py:75, giao việc kèm tài liệu chứ không trả phiếu.
- Danh sách "đã so mã băm" cũng chưa đủ mà không có chữ "có thể chưa đủ": còn bản Bàn Việc mới (bất biến 24, KIEN-TRUC.md:337), biên nhận gửi lên `gd_nhan()` (may_chu/lay_lai.py:321-336), kho tạm `giu_tam._cat()` (tram/giu_tam.py:94-108). Câu không có chữ "chỉ" nên không sai.
- Lượt sao lưu hằng đêm (`ThuKho.sao_luu()`, `rclone copy`) không có trong mục 13 dù tiêu chí tìm có `rclone copy`. Mỗi lượt "đạt" theo mã thoát (bất biến 6 có ghi). Phép so mã băm nằm ở lần thử khôi phục, và `thu_dat()` (thu_kho.py:392-399) không có hạn, nên các lượt sau lần thử đạt không được so lại cho tới lần thử kế.
- Bàn giao Drive: rclone ở bàn chạy với `--max-size` (tram/drive_ban.py:306), tệp lớn hơn bị bỏ mà mục vẫn vào `sach`. Mục 13 không nhắc. Sổ tay bước 2 (SO-TAY:31) có dặn chuyển tay tệp trên 1 GB; bước 4 của phần chia sẻ cho B, C (:59) không dặn.
- Bất biến 26 viết "không bao giờ" trong khi năm luồng nhóm 1 còn coi theo cỡ. Đây là hướng (b) điều phối đã chọn; dòng bất biến không dẫn sang mục 15.13.

6. GHI NHẬN. Định dạng và quy trình.
- `git diff --check san-sang-van-hanh...HEAD`: mã thoát 0, không in gì.
- Bảng mục 9 và mục 10 (KIEN-TRUC.md:312-440): 94/94 dòng có 4 dấu |. Bảng sao lưu của sổ tay (SO-TAY:112-131): 20/20 dòng có 3 dấu |.
- Bảng bất biến: 26 số, không trùng (1-6, 26, 7-19, 21-25, 20). Chỗ dẫn theo số trong repo: bất biến 3, 12, 7, 26 (KIEN-TRUC.md:324, :496, :504, :526), đều còn đúng.
- Mục 15 đánh số liền 1 đến 13. Mục 13 ở dòng 512-526, không có dòng trống, không tab, không khoảng trắng cuối dòng; cấp 1 thụt 4, cấp 2 thụt 6.
- Dựng dòng 498-528 bằng markdown-it 14.1.0: 1 danh sách đánh số, 13 mục cấp đầu; mục 13 có 3 ý con với 5, 6 và 0 ý cháu; đoạn "Giấy tờ nhạy cảm" nằm ngoài danh sách.
- Dòng thêm không có tên công ty, tên người, khoá, số tiền (tìm trong các dòng `+` của diff: 0 dòng). Nhánh không có mã nên không thêm quyền OAuth, hàm ghi Drive, lệnh rclone hay lệnh xoá.
- Không kiểm thử hay mã nào đọc nội dung hai tệp: tests/test_may_chu.py:94 chỉ dùng tên giả; mã trong van-phong chỉ nhắc tên sổ tay kèm tên mục trong chữ báo.
- Cây làm việc sạch trước và sau khi chạy kiểm thử (`git status --short`: 0 dòng), không có stash, không có thay đổi chưa commit. Chỉ hai tệp được phép bị sửa.
- Ba commit nối tiếp, không amend (bd014c0 trên 0580f5e, 5380c43 trên bd014c0, 730bee3 trên 5380c43). Thông điệp tiếng Việt, đều có dòng Co-Authored-By: Claude Opus 5.5. Tác giả của bd014c0 và 5380c43 ghi "unknown", 730bee3 ghi tên chủ dự án. Chưa đẩy, chưa có upstream.

== KIỂM THỬ (chạy tại worktree này, HEAD 730bee3) ==
- `python van-phong/src/build.py --check`: mã thoát 0, "KHỚP".
- `python van-phong/test_server.py`: mã thoát 0, "Ran 524 tests in 69.541s", "OK (skipped=17)". 17 bài bỏ qua: 10 vì máy không có rclone, 6 vì không có pypdf, 1 vì chưa cài markitdown.
- `git diff --check san-sang-van-hanh...HEAD`: mã thoát 0.
- Nhánh chỉ sửa tài liệu nên không có bài kiểm hỏng trên mã cũ; tôi không tạo worktree tạm.

== NGOÀI PHẠM VI (báo chủ dự án, không tính vào kết luận) ==
- A. Bất biến 6 còn cụm "và khi người điều hành đã bật" (KIEN-TRUC.md:319), trong khi phòng Sao Lưu tự bật sau khi thử khôi phục từ Drive đạt: may_chu/sao_luu.py:234, thu_kho.py:659-670, :721, :1151-1170. Giữ nguyên theo quyết định của điều phối.
- B. Dòng .gs ở KIEN-TRUC.md:412 mở đầu "Chỉ tạo thư mục và thêm quyền", nhưng script còn tắt chia sẻ lại của người chỉnh sửa: chuan-bi-thu-muc.gs:482, :488, :492 ở 0580f5e (b2b1516: :526, :532, :536). Cụm này có từ main; nhánh có sửa ô đó nhưng không sửa cụm này.
- C. Vòng 2 đã báo thêm tram/hop_gui.py:272-278 và .github/workflows/kiem-thu.yml:25-27; vòng này tôi không kiểm lại hai điểm đó.

== CHƯA XÁC MINH ==
- Máy này không có rclone. Việc rclone tự so mã băm lúc chép và dòng "hashes could not be checked" tôi chỉ đối chiếu với tài liệu rclone.org và mã của repo, chưa thấy trên rclone thật của máy host.
- Tôi không chạy kiểm thử của hai nhánh mã trong worktree của họ. Phần đối chiếu là đọc `git diff 0580f5e de-xuat/sao-luu-toan-ven` của thu_kho.py và các dòng trạng thái, lệnh ghi Drive của chuan-bi-thu-muc.gs ở b2b1516; mã Apps Script tôi chưa đọc hết. Thay đổi chưa commit ở hai worktree đó tôi không xem.
- Diff so với main (35 tệp, +2115 −171): tôi đọc hết phần của nhánh này, phần tài liệu của ba commit cũ, và các tệp mã mà hai tệp tài liệu mô tả (thu_kho.py, may_chu/sao_luu.py, phien_ban.py, tai_lieu.py, khoi_phuc.py). Phần còn lại của ba commit cũ (tự khởi động, OCR, giao diện, khai thác, kiểm thử mới) tôi chỉ xem danh sách tệp, không soát.
- Hiển thị: dựng bằng markdown-it, không phải trình hiển thị của GitHub, và chỉ dựng mục 15; bảng kiểm bằng đếm dấu |.
