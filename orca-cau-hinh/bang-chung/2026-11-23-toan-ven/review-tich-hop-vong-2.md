KẾT LUẬN: ĐẠT

Review vòng 2, chỉ đọc, nhánh `de-xuat/toan-ven-tich-hop`, HEAD 96d723e (cha là 1c94022), so với `origin/main` 792ab5e (task_04f55c94cc4a).
Không có mục CHẶN. Có 1 mục NÊN SỬA (một mệnh đề trong `docs/KIEN-TRUC.md` thiếu điều kiện), 3 mục GHI NHẬN.
Ba mục NÊN SỬA của vòng 1 đã sửa đúng với mã trên HEAD, trong phạm vi vòng 1 nêu.

Tôi không sửa tệp, không commit, không stash, không đổi nhánh, không push. `git status --porcelain` của worktree này rỗng trước và sau khi chạy kiểm thử; `git worktree list` có 5 dòng (tôi chỉ đếm lúc cuối; không tạo worktree nào). Ba tệp tôi tạo đều nằm ngoài repo, trong thư mục nháp của phiên:
- C:\Users\CUONG\AppData\Local\Temp\claude\5d67bf920eb1d8ed\8f2a5391-c710-4737-a087-ebd64131a6d6\scratchpad\thu_the.py (gọi `ThuKho.the()` với trạng thái dựng tay, chỉ đọc)
- C:\Users\CUONG\AppData\Local\Temp\claude\5d67bf920eb1d8ed\8f2a5391-c710-4737-a087-ebd64131a6d6\scratchpad\test_server.out (đầu ra của lượt kiểm thử)
- ba tệp diff-ma.txt, diff-tai-lieu.txt, diff-kiem-thu.txt cùng thư mục đó (bản chép của `git diff` để đọc), và chính báo cáo này

## Đã kiểm, kết quả

| Việc | Kết quả |
|---|---|
| Commit mới | 96d723e, cha duy nhất là 1c94022 (1c94022 còn nguyên mã, không amend). Tác giả và người commit là danh tính noreply của repo |
| Phạm vi commit mới | `git diff --stat 1c94022..HEAD`: 3 tệp, 3 dòng thêm, 3 dòng bớt: `PROGRESS.md`, `docs/KIEN-TRUC.md`, `docs/SO-TAY-SU-CO.md`. Đều trong 5 tệp được phép. Không đụng mã, kiểm thử, `TASKS.md`, `docs/tien-do/2026-11.md` |
| Thay đổi chưa commit | không có: `git diff` và `git diff --cached` 0 byte, không tệp lạ |
| `git diff --stat origin/main...HEAD` | 10 tệp, đúng như vòng 1 |
| Gmail cá nhân | `git log --format='%ae %ce' origin/main..HEAD`: 8 commit, cả 16 địa chỉ là noreply. Ba nhánh sau 0580f5e (sao-luu bce29b4, tai-lieu 7025fa5, drive 3579dd7): mỗi nhánh 3 commit, không có chữ gmail ở tác giả, người commit hay thông điệp. Dòng thêm của `git diff origin/main...HEAD` không có địa chỉ thư nào; chữ "gmail" có ở 2 dòng, đều là danh từ (dòng `chuan-bi-thu-muc.gs` của KIEN-TRUC và dòng #145 chuyển sang `docs/tien-do`) |
| `git diff 5a63547 bce29b4` | 0 byte, cùng cây ace9948c |
| `git diff 730bee3 7025fa5` | 0 byte, cùng cây 997b5413 |
| 5 tệp của nhánh sao lưu trên HEAD | `git diff --quiet bce29b4 HEAD -- <5 tệp>` mã thoát 0 |
| `git diff origin/main HEAD -- cong-cu/drive-chuan-bi` | 0 byte |
| `python van-phong/src/build.py --check` | mã thoát 0: `KHỚP`, `KHỚP` |
| `python van-phong/test_server.py` | mã thoát 0: `Ran 530 tests in 68.352s`, `OK (skipped=17)` |
| `node cong-cu/drive-chuan-bi/kiem-thu.js` | mã thoát 0: `ĐẠT: 53/53 bài` |
| `git diff --check origin/main...HEAD` | mã thoát 0, không in gì |

Lần đầu tôi gõ thêm `-v` vào `test_server.py` nên nó thoát mã 1 với "Không có kiểm thử: -v". Đó là lỗi gõ của tôi, không phải kiểm thử hỏng; kết quả ở bảng là của lệnh đúng như đề bài.

## Ba mục NÊN SỬA của vòng 1

### 1. Con số kiểm thử trong `PROGRESS.md` dòng 9: đã đúng

Câu mới: "Kiểm thử chạy 530 bài: 513 đạt, 17 bỏ qua (10 vì máy không có rclone, 6 vì không có pypdf, 1 vì chưa cài markitdown), không bài nào hỏng; `kiem-thu.js` 53/53 bài đạt."
Tôi tự chạy: 530 bài chạy, `OK (skipped=17)`, không có dòng FAILED hay ERROR, nên 513 đạt. 17 dòng "bỏ qua" đếm theo lý do: 10 "máy này không có rclone", 6 "máy không có pypdf", 1 "máy này chưa cài markitdown". `kiem-thu.js` in `ĐẠT: 53/53 bài`. Khớp từng số.

Câu đầu dòng thu hẹp thành "Thử khôi phục sao lưu không còn coi bản sao là đủ chỉ vì cùng cỡ (bất biến 26)": đúng với mã (`ket_qua_thu()`, thu_kho.py 282-291; `thu_dat()`, 434-441) và không còn trái mục 15 ý 13, nơi kể các luồng còn coi theo cỡ. Bất biến 26 (KIEN-TRUC dòng 320) nêu đúng `ThuKho.thu_khoi_phuc()`.
Các số khác trong dòng tôi soát lại nhanh: bảng PROGRESS còn 30 dòng; `main` tách sau PR #213 (792ab5e là commit gộp #213); 50 MB và 200.000 ô (`chuan-bi-thu-muc.gs` dòng 59-60).

### 2. Câu về thẻ toà Sao Lưu: đúng cho ca chưa xác minh, ở mọi ca con

Tôi gọi `ThuKho.the()` trên HEAD với 9 trạng thái dựng tay. Kết quả:

| Ca | Dòng đầu thẻ | Dòng chi tiết của nơi nhận có cụm "thử khôi phục gần nhất chưa xác minh được nội dung" |
|---|---|---|
| 1. Drive chưa xác minh, không gì khác | Có bản sao lưu, thử khôi phục chưa xác minh được nội dung | có |
| 2. Drive chưa xác minh, ổ ngoài đã thử đạt | Thử khôi phục đạt, sao lưu tự động chưa bật | có |
| 3. Drive chưa xác minh, lượt gần nhất hỏng | Lần sao lưu gần nhất lên Google Drive hỏng: ... | có |
| 4. Drive chưa xác minh, gốc Drive có bản rõ | Có thư mục bản rõ (không mã hoá) trên Google Drive | có |
| 5. Drive chưa xác minh, đang sao lưu | Đang sao lưu | có |
| 6. Ổ ngoài chưa xác minh, remote mã hoá sai loại | Remote saoluu-ma không phải loại mã hoá, chưa chép gì lên Drive | có |
| 7. Drive thử khôi phục không đạt | Có bản sao lưu, chưa thử khôi phục | không, ghi "chưa thử khôi phục" |
| 8. Drive chưa thử lần nào | Có bản sao lưu, chưa thử khôi phục | không, ghi "chưa thử khôi phục" |
| 9. Drive đạt trước lần nối lại | Có bản sao lưu, chưa thử khôi phục | không, ghi "chưa thử khôi phục" |

Đối chiếu:
- `docs/SO-TAY-SU-CO.md` dòng 127 (hàng của ca chưa xác minh): "thẻ toà Sao Lưu ghi ở dòng của nơi nhận đó ..." đúng ở cả 6 ca 1 đến 6 (thu_kho.py 681). "dòng đầu thẻ chỉ ghi ... khi chưa nơi nhận nào thử khôi phục đạt và không nơi nào có lượt gần nhất hỏng": đúng theo nghĩa "chỉ khi" (thu_kho.py 643-650; ca 2 và 3 cho chữ khác).
- Chữ thẻ toà Cloud trong cả hai tệp trùng `van-phong/src/js/truc-tiep.js`: phần chi tiết "Chép xong gần nhất ..., chép N tệp; <trạng thái>, chưa tính là có bản sao lưu." (dòng 35); dòng đầu "Đã chép gần nhất ..., <trạng thái>" chỉ sau khi đã loại ca bản rõ và ca lượt gần nhất hỏng (dòng 30). Bốn trạng thái trùng `THU_CHU` và `chu_thu_noi()` (thu_kho.py 273-279).
- `docs/KIEN-TRUC.md` dòng 389: phần dòng đầu thẻ đúng. Phần dòng chi tiết: xem NÊN SỬA 1 bên dưới.

### 3. Chữ "luôn" ở dòng `thu_kho.py` của KIEN-TRUC: đã bỏ, câu thay thế đúng

Dòng 389 không còn chữ "luôn". Câu mới: "chữ kết quả nêu số tệp mẫu khớp mã băm, và khi lần thử đã chạy tới bước kiểm toàn bộ thì nêu thêm số tệp khớp mã băm và số tệp chưa xác minh của bước đó, cùng 'tối đa N tệp ...' khi có".
Mã: số tệp mẫu luôn có (thu_kho.py 591); hai số của kiểm toàn bộ chỉ có khi `toan_bo` có giá trị (595-599); "tối đa N tệp" chỉ khi `sua_sau` lớn hơn 0 (600-602). Khớp.

Thông điệp commit trỏ đúng dòng: thu_kho.py 643-650, 681, 595-599, 1169, 1206-1208; truc-tiep.js 30, 35.

## THUỘC VIỆC NÀY

Không có mục CHẶN.

NÊN SỬA 1. `docs/KIEN-TRUC.md` dòng 389, mệnh đề: `thẻ toà Sao Lưu ghi ở dòng chi tiết của nơi nhận đó "thử khôi phục gần nhất chưa xác minh được nội dung"`.
Chủ ngữ của cả câu là "nơi nhận chưa thử khôi phục đạt", ngay trước đó câu kể bốn trạng thái. Mã chỉ ghi cụm này khi lần thử gần nhất của nơi nhận đó là chưa xác minh; ba trạng thái còn lại (không đạt, chưa thử, chưa thử lại sau lần nối lại) dòng chi tiết ghi "chưa thử khôi phục" (thu_kho.py 681-682; ca 7, 8, 9 ở bảng trên). Mệnh đề không nêu điều kiện đó.
Vì sao tôi xếp NÊN SỬA, không xếp CHẶN: chữ trích tự nói nó thuộc ca chưa xác minh, và trong ca đó mệnh đề đúng ở cả 6 ca con đã thử; vòng 1 và yêu cầu sửa vòng 2 cũng đọc câu này theo ca chưa xác minh; mệnh đề mới chính xác hơn mệnh đề cũ, không phải câu sai mới sinh. Nhưng ai đọc đúng theo chủ ngữ thì sẽ hiểu sai ở ba trạng thái kia. Nếu điều phối tính "thiếu điều kiện" là "câu sai so với mã" thì đây là mục duy nhất cần sửa trước khi gộp.
Gợi ý chữ: `thẻ toà Sao Lưu: nơi nhận có lần thử khôi phục gần nhất là chưa xác minh thì dòng chi tiết của nơi nhận đó ghi "thử khôi phục gần nhất chưa xác minh được nội dung" (ba trạng thái còn lại ghi "chưa thử khôi phục"), còn dòng đầu thẻ ...`.
`docs/SO-TAY-SU-CO.md` dòng 127 không mắc điểm này: cả hàng là ca chưa xác minh.

GHI NHẬN 1. Hai tệp kể điều chiếm dòng đầu thẻ toà Sao Lưu không giống nhau, và không tệp nào kể đủ. Sổ tay chỉ kể "lượt gần nhất hỏng"; KIEN-TRUC kể "lượt gần nhất hỏng, bản rõ trên Drive, đang sao lưu"; mã còn ca remote mã hoá sai loại (thu_kho.py 635-658; ca 4, 5, 6). Cả hai câu dùng "chỉ ... khi" nên vẫn đúng (điều kiện cần), và cụm ở dòng chi tiết thì ca nào cũng có, nên người điều hành vẫn nhận ra.

GHI NHẬN 2. "khi lần thử đã chạy tới bước kiểm toàn bộ": chính xác hơn là khi bước đó đã trả kết quả. Nếu bước đó tự gặp lỗi giữa chừng trước khi gọi rclone xong (ví dụ `_viet_loc` không ghi được tệp lọc, thu_kho.py 932-939; lỗi bị bắt ở 1206-1208) thì `toan_bo` vẫn rỗng và chữ kết quả không có hai số. Lần thử đó ra "không đạt", nên không gây báo đạt sai.

GHI NHẬN 3. Các câu về thẻ toà Cloud ngầm hiểu nơi nhận là Google Drive và đã có ít nhất một lượt chép đạt (`dc&&dc.ok`, truc-tiep.js 30, 35). Ổ ngoài chưa xác minh thì thẻ toà Cloud không nói gì về nó. Chữ này có từ trước commit mới.

## NGOÀI PHẠM VI (không tính vào kết luận)

1. `docs/HUONG-DAN-SAO-LUU.md` dòng 102 còn nguyên câu gốc của chữ "luôn": "Kết quả vào sổ và nhật ký, luôn kèm số tệp đã so mã băm và số tệp chưa xác minh". Tệp này thuộc nhánh sao lưu đã duyệt (trên HEAD giống hệt bce29b4) và không nằm trong 5 tệp vòng sửa được đụng. Sau commit mới, KIEN-TRUC và hướng dẫn sao lưu nói khác nhau ở điểm này. Sổ thì luôn có khoá `chua_xac_minh`; dòng nhật ký thì chỉ có số đó khi kiểm toàn bộ đã trả kết quả.
2. Mã đã duyệt, không đổi: nơi nhận có lần thử khôi phục gần nhất KHÔNG ĐẠT thì thẻ toà Sao Lưu ghi "chưa thử khôi phục" ở cả dòng đầu lẫn dòng chi tiết (thu_kho.py 650, 682; ca 7), trong khi báo cáo sáng và thẻ toà Cloud ghi "thử khôi phục không đạt". Chữ "chưa thử khôi phục" ở hai chỗ này có từ `origin/main` (dòng 588, 619). Nêu để chủ dự án quyết.
3. Bốn mục ngoài phạm vi của báo cáo vòng 1 (chú thích cũ trong `chuan-bi-thu-muc.gs`, câu "Chỉ tạo thư mục và thêm quyền", bản chép ngắt giữa chừng, tên viết cứng trong `.gs`): commit mới không đụng, tôi không soát lại.

## CHƯA XÁC MINH

1. rclone thật: máy này không có rclone (`shutil.which('rclone')` trả None). 10 bài bị bỏ qua. Tôi không chạy `cong-cu/dien-tap-phuc-hoi.py`; câu "diễn tập phục hồi dừng ở 'Chưa có rclone.'" trong PROGRESS tôi chỉ đối chiếu bằng cách đọc mã (dòng 527). Quy tắc repo đòi chạy diễn tập và cập nhật `docs/PHUC-HOI-HOST.md` khi sửa phần sao lưu: việc này vẫn phải làm trên máy có rclone trước khi gộp, như vòng 1 đã ghi.
2. Apps Script thật trên Google: chỉ có Drive và Sheet giả lập của `kiem-thu.js`.
3. Chữ trên thẻ toà Cloud: tôi chỉ đọc `truc-tiep.js` và dựa vào `build.py --check` (`index.html` khớp `src`). Không mở trang; không có kiểm thử nào khẳng định các chuỗi đó.
4. Bảng 9 ca dùng trạng thái dựng tay theo đúng dạng `_tom_tat()` trả về, không qua sổ thật. Ca 1 thì kiểm thử có sẵn đi qua luồng thật (`tests/test_sao_luu.py` dòng 488-489).
5. Phần của vòng 1 trên 1c94022: tôi đọc hết diff của `thu_kho.py` và `truc-tiep.js`, lướt các dòng thêm của tài liệu, và chỉ soát lại vài điểm (ngưỡng 50 MB và 200.000 ô, 53 bài, 30 dòng PROGRESS). Tôi không dựng lại từng đối chiếu của vòng 1 (Thu hồi theo từng dòng `.gs`, từng luồng ở mục 15 ý 13, việc chuyển 20 dòng sang `docs/tien-do`).
6. Sáu commit cũ có gmail: tôi chỉ kiểm các ref hiện có (nhánh tích hợp và ba nhánh `de-xuat`). Không kiểm reflog, đối tượng không còn ref, hay phía GitHub; không gọi mạng.
