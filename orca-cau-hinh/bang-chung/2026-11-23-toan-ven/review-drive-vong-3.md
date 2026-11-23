KẾT LUẬN: CHƯA ĐẠT

Review vòng 3 nhánh `de-xuat/drive-toan-ven`, HEAD e264f3a (soát cả b77c06d, b2b1516, e264f3a). Có 1 mục CHẶN (C1), 1 mục NÊN SỬA (N8), 8 mục GHI NHẬN, 5 mục NGOÀI PHẠM VI.

Ba mục vòng 3 đều sửa đúng như khai: N5 (câu lỗi không còn thành mã băm), N6 (không còn vòng chép lại dưới H1, H2, H3 với cả hai kiểu đối tượng File), N7 (chữ không hứa quá mã). Không có hồi quy so với vòng 2, không ghi Drive khi B3 chưa duyệt, không thêm hàm ghi hay scope, không sửa ngoài ba tệp được phép, bài mới hỏng đúng lý do trên b2b1516.

C1 là đường tôi tìm thêm khi làm đúng điều điều phối giao ("phần nào khác của mô tả mà người ngoài điều khiển được"): cả mô tả có thể do người nghỉ đặt, nếu `makeCopy` mang mô tả của tệp gốc sang bản chép. Tôi xếp CHẶN theo đúng chữ tiêu chí vòng này ("còn đường nào tệp chưa xác minh hay bản chép hỏng được báo đủ"). Đường này chỉ tái hiện được khi thêm vào Drive giả một hành vi của Drive thật chưa ai kiểm. Nếu điều phối chỉ tính đường tái hiện được trên Drive giả nguyên bản của bộ kiểm thì C1 là NÊN SỬA và kết luận là ĐẠT. Cách sửa đã thử: 7 dòng.

Review chỉ đọc. Lúc kết thúc: `git status` sạch, `git diff` và `git diff --cached` rỗng, HEAD vẫn e264f3a, 4 worktree như lúc đầu, không stash. Không dùng `git worktree add`: lấy tệp cũ bằng `git show <commit>:<tệp>` vào thư mục tạm của phiên, để không ghi gì vào kho git dùng chung.

## Đã kiểm gì

- Nhánh: `main..HEAD` có 6 commit (45cb906, 7b40dda, 0580f5e, b77c06d, b2b1516, e264f3a). Phần của nhánh là 3 commit, đúng 3 tệp được phép: `git diff --shortstat san-sang-van-hanh...HEAD` = 3 tệp, +578/−72; vòng 3 (`b2b1516..HEAD`) = 3 tệp, +119/−28. Không có thay đổi chưa commit. Dòng thêm của nhánh không có tên công ty (grep: 0). Ba thông điệp commit tiếng Việt, kết thúc đúng dòng Co-Authored-By. Tác giả commit chưa đồng nhất (hai commit đầu ghi `unknown`), điều phối đã nói sẽ chuẩn hoá.
- `node cong-cu/drive-chuan-bi/kiem-thu.js` (node v24.16.0): mã thoát 0, `ĐẠT: 65/65 bài`.
- `python van-phong/test_server.py test_drive_chuan_bi` (Python 3.13.14): mã thoát 0, `Ran 1 test in 0.231s`, `OK`.
- Bài mới trên mã cũ: `kiem-thu.js` của HEAD chạy với `.gs` của b2b1516 (bản lấy ra của HEAD đã `cmp` giống hệt workspace): mã thoát 1, `KHÔNG ĐẠT: 6/65 bài hỏng`.
  - (j): mã cũ ghi `ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ … (0 khớp mã băm MD5, 2 chưa xác minh nội dung) … 2/2 tệp … có bản chép khớp mã băm MD5`. Đúng lý do.
  - (k): ở nhánh câu lỗi nhắc lại tên tệp, mã cũ tính tệp có tên chứa mẫu là `1/2 … khớp mã băm`. Đúng lý do.
  - (l): `chepDoiGoc, File giữ giờ cũ`, `5 !== 1`, trạng thái `ĐÃ LÀM, CHƯA KIỂM LẠI ĐƯỢC`. Đúng lý do.
  - (m): mã cũ ghi `1 tệp chép lỗi: lượt sau thử chép lại`. Đúng lý do.
  - Bài tĩnh hỏng vì thứ tự và chữ mới. (g) hỏng chỉ vì đổi chữ lý do: tôi đổi riêng chuỗi lý do trong bản chép tạm của bộ kiểm về chữ vòng 2 rồi chạy lại trên `.gs` b2b1516: (g) đạt, còn 5/65 hỏng (j, k, l, m, bài tĩnh). Vậy lời worker đúng, và chấp nhận được: (g) là bài của vòng 2, đã chứng minh hỏng trên b77c06d (`2 !== 1`) ở vòng trước; bản 5 chưa triển khai nên chưa có bản chép nào mang chữ lý do cũ, và mã đọc lý do bằng mẫu, không so chuỗi.
- Đột biến trên bản chép tạm của `.gs` HEAD: 12/16 bị bắt. Bị bắt: mô tả cuối ghi giờ đọc trước khi chép; giờ sau khi băm đọc trên đối tượng cũ; giờ trước khi chép lấy từ lúc kiểm (chỉ bài tĩnh bắt); bỏ so giờ trước/sau; lỗi sau khi có mô tả vẫn tính chép lỗi; đọc mã băm ở bất cứ đâu như vòng 2; mô tả dạng cũ tính là đã xác minh; bỏ lần ghi mô tả đầu; bỏ cổng duyệt ở trang Thu hồi; chưa xác minh vẫn ghi ĐỦ; lệch mã băm tính là chưa xác minh; bản hỏng hứa thử lại. Không bị bắt: bỏ neo `^`; cho dấu phẩy trong lý do; bỏ bước lọc dấu phẩy và ngoặc của câu lỗi; bỏ điều kiện cỡ ở `.gs:757` (xem G19).
- Kịch bản trên Drive giả (khung dựng từ `kiem-thu.js` HEAD trong thư mục tạm, thêm công tắc): dẫn ở từng mục.
- Tra cứu công khai, không gửi dữ liệu nào của dự án: trang tham chiếu `files.copy` của Drive API (không nói bản chép có giữ mô tả không) và mã nguồn rclone `backend/drive/drive.go` (xem C1).

## THUỘC VIỆC NÀY

### CHẶN

**C1. Mô tả không do script ghi vẫn được đọc thành mã băm. Nếu `makeCopy` mang mô tả của tệp gốc sang bản chép, tệp chưa hề băm, kể cả bản chép khác nội dung, ra `ĐÃ CHÉP ĐỦ`.**
- Mã: `.gs:82–83` (`MO_TA_` neo đầu chuỗi và đúng vị trí, nhưng không biết ai ghi mô tả); `.gs:734–737` (`daChep_` tin mọi mô tả đúng dạng của tệp trong thư mục lưu); `.gs:757` (hai mã trùng và cùng cỡ là đã xác minh); `.gs:822–823` (từ `makeCopy` tới lần ghi mô tả đầu, bản chép mang mô tả nó có sẵn).
- Tái hiện (`kb-n5.js`, mục D): Drive giả của HEAD thêm một công tắc "makeCopy chép cả mô tả". Người nghỉ tự ghi lên tệp gốc của mình mô tả `Bản lưu của tệp <mã của chính tệp đó> (cỡ gốc <cỡ> byte, giờ sửa gốc không rõ, md5 gốc H, md5 bản chép H, chủ cũ …` (ghi "không rõ" thì khỏi cần khớp giờ sửa). Lần ghi mô tả đầu ném lỗi một lần.
  - Lượt 1: `ĐÃ THU HỒI QUYỀN, CHÉP THIẾU … 2 tệp chép lỗi: lượt sau thử chép lại`.
  - Lượt 2: `ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ … 2/2 tệp … có bản chép khớp mã băm MD5 … Có thể xoá dòng này`, dấu xong. Script không đọc nội dung tệp nào (0 lần `getBlob`), không chép lại. Trong mô phỏng tôi cố ý cho bản chép khác nội dung tệp gốc: vẫn ĐỦ.
  - Lượt bị dừng cứng đúng giữa `makeCopy` và lần ghi mô tả đầu: tệp đang chép dở được tính `khớp mã băm` (1/2) dù chưa băm.
  - Không có sự cố ở khe đó thì script ghi đè mô tả, băm thật, kết quả đúng.
  - Trên Drive giả nguyên bản (bản chép sinh ra với mô tả rỗng) đường này không có.
- Ba điều kiện cùng lúc:
  1. Drive thật mang mô tả sang bản chép. CHƯA XÁC MINH trên Drive thật. Trang `files.copy` không nói. Mã nguồn rclone (`backend/drive/drive.go`, hàm Copy, dòng 2878–2889 lúc tôi tải) có ghi chú: với tệp thường, không gửi mô tả để "không ghi đè mô tả khi chép"; với Google Docs thì phải đọc rồi đặt lại vì cách đó "không chạy". Đây là bằng chứng gián tiếp rằng bản chép của tệp thường giữ mô tả tệp gốc, tức đúng nhóm tệp script băm được.
  2. Người nghỉ biết dạng mô tả và cố ý ghi (họ là chủ tệp gốc nên ghi được).
  3. Một lỗi hay một lần dừng đúng khe G11 (lỗi tạm khi ghi mô tả; dừng cứng; hay `makeCopy` báo lỗi sau khi Google đã chép xong, điều này CHƯA XÁC MINH).
- Vì sao CHẶN: đúng chữ tiêu chí. Cùng lớp với N5 vòng 2 (lỗi + một hành vi Google chưa kiểm + chữ do người nghỉ đặt), và yêu cầu N5 "chỉ phần mã băm do chính script ghi mới được tính" chưa đạt dưới điều kiện 1. Không phải hồi quy: mã từ 0580f5e đã tin mô tả theo cách này.
- Thực hại, nói thật: thấp. Bản chép do Google chép phía máy chủ nhiều khả năng đúng nội dung; người muốn phá có cách dễ hơn (xoá tệp trước khi thu hồi). Cái sai là dòng "khớp mã băm MD5" và "Có thể xoá dòng này" cho tệp chưa ai băm.
- Cách sửa đã thử trên bản chép tạm (`va.js`): mô tả ghi thêm mã của chính bản chép (`…, giờ sửa gốc X, bản chép <mã bản chép>, md5 gốc …`); `daChep_` chỉ nhận mã băm khi mã đó đúng là mã của tệp đang đọc. Mã bản chép chỉ có sau `makeCopy` nên không ai ghi trước được. Kết quả: 7 dòng `.gs`; bộ kiểm 64/65 (chỉ bài (c) ghim nguyên văn mô tả, sửa một dòng); mục D ra `ĐÃ THU HỒI, ĐÃ CHÉP, CÒN TỆP CHƯA XÁC MINH NỘI DUNG`, 0/2 khớp mã băm. Cần thêm một bài: Drive giả cho `makeCopy` mang mô tả. Mô tả đổi dạng nhưng bản 5 chưa triển khai nên không cần tăng phiên bản.

### NÊN SỬA

**N8. Chốt chống vòng chép lại không có trần; còn hai giả định về Drive thật chưa kiểm. Nên thử một dòng trên Drive thật, xem ba lượt, trước khi gõ 5 vào B3.**
- Không cần sửa mã để tích hợp. Tài liệu dòng 122–123 đã nói thật giả định thứ nhất.
- Giả định 1: lấy lại tệp theo mã trong cùng lượt thì đọc được giờ hiện tại. Nếu `getFileById` trả lại cùng một đối tượng đã nhớ (và đối tượng giữ giờ cũ) thì dưới H1 hay H2 vòng lặp trở lại: tổng bản chép 2, 4, 6, 8, 10 sau 5 lượt, trạng thái `ĐÃ LÀM, CHƯA KIỂM LẠI ĐƯỢC` (`kb-n6.js`).
- Giả định 2: giờ sửa đổi do việc chép phải hiện ra trước lần đọc sau khi băm. Nếu nó hiện ra trễ (sau khi lượt kết thúc) và dòng đang kẹt ở `CHÉP THIẾU`, mỗi lượt thêm một bản cho mỗi tệp: 1, 2, 3, 4, 5 (`kb-n6-ket.js`, "H1-tre"). Dòng xong trong một lượt thì không sao vì script thôi kiểm.
- Cả hai đều không báo đủ sai. H1, H2 nhiều khả năng không đúng trên Drive thật (theo hiểu biết của tôi, chưa kiểm).

### GHI NHẬN

- G16. Bài (l) yếu hơn tên của nó: sau lượt 1 dòng đã xong nên lượt 2 tới 5 không đọc lại Drive. Bài vẫn hỏng đúng trên b2b1516 và bắt được 3 đột biến. Tôi chạy bản mạnh hơn (dòng kẹt `CHÉP THIẾU` vì một biểu mẫu không chép được, nên lượt nào cũng xét lại mọi tệp): H1, H2, H3 với cả hai kiểu File đều giữ 1 bản chép mỗi tệp qua 5 lượt. Điều bài khai là đúng.
- G17. Bộ kiểm không có bài cho H3 (gỡ quyền làm đổi giờ sửa). Mô phỏng của tôi: 2 bản chép, `ĐÃ CHÉP ĐỦ`, cả hai kiểu File. Vòng 2 ở ô này là kẹt chưa xác minh hoặc 4 bản chép: vòng 3 tốt hơn nhờ đọc giờ sau khi gỡ quyền. Nếu giờ sửa đổi trễ sau khi gỡ quyền và dòng đang kẹt: thêm đúng một bộ bản chép rồi dừng (1+1, 2+2, 2+2…).
- G18. Khe G11 đã được nói thật ở tài liệu dòng 76–77. Chưa nói: nếu lần ghi mô tả đầu hỏng kéo dài thì mỗi lượt thêm một bản không mô tả cho mỗi tệp (2, 4, 6, 8, 10 sau 5 lượt; `kb-them.js`), và các bản này không được đếm ở đâu trên bảng. Trạng thái khi đó là `CHÉP THIẾU … lượt sau thử chép lại`, đúng với mã. Có từ 0580f5e.
- G19. Bốn đột biến không bị bắt (bỏ neo `^`, cho dấu phẩy trong lý do, bỏ lọc câu lỗi, bỏ điều kiện cỡ ở `.gs:757`). Ba cái đầu là ba lớp chắn chồng nhau: bỏ riêng một lớp thì kết quả vẫn đúng, nên không phải lỗ hổng; nhưng bộ kiểm không giữ từng lớp.
- G20. G10 vòng 2 còn nguyên: `getLastUpdated` trả rỗng thì mô tả ghi "giờ sửa gốc không rõ" và lượt sau chỉ so cỡ; tệp gốc sửa cùng cỡ giữa hai lượt vẫn ra `ĐÃ CHÉP ĐỦ` (`kb-them.js`, mục 2). Chữ "lúc chép" trên bảng vẫn đúng. Tài liệu Google ghi hàm này luôn trả Date. Chú thích `.gs:746` ghi "chưa xác minh được" nhưng mã xếp đã xác minh.
- G21. Mô tả bị sửa tay trong vùng lưu trữ (`kb-n5.js`, mục C; chỉ tài khoản mẹ vào được): mô tả đúng dạng với hai mã băm giả trùng nhau thì ra `ĐÃ CHÉP ĐỦ` không băm. Mẫu mã băm đặt sai chỗ, mã băm chữ hoa, thiếu ký tự, dạng cũ: chưa xác minh. Mô tả trống, có ký tự trước chữ đầu, hay mang mã tệp khác: script chép lại và băm thật. Đây là giới hạn đã biết (G6 vòng 1); cách sửa C1 không đổi điều này.
- G22. Tệp gốc đổi cỡ giữa lúc kiểm và lúc chép: lượt đó ghi "bản chép hỏng: script không tự chép lại", nhưng lượt sau script tự chép lại (vì cỡ tệp gốc đã khác cỡ ghi trong mô tả) rồi ra `ĐÃ CHÉP ĐỦ`. Chữ dè dặt hơn mã, không hứa quá.
- G23. Các mục G8, G9, G13, G14, G15 của vòng 2 không đổi (tệp sửa thật trong lúc chép không được chép lại; dòng kẹt mà tệp cứ đổi giờ sửa thì thêm bản không trần; chủ tệp tự đặt lại giờ sửa; thêm lời gọi đọc mỗi lượt; lỗi băm tạm thời thì chưa xác minh mãi).

### Trả lời từng điểm điều phối giao

1. **N5, câu lỗi và tên tệp.** ĐẠT. 8 dạng câu lỗi (mẫu trơn; có dấu phẩy đúng dạng; xuống dòng rồi nguyên một mô tả giả; CRLF và U+2028; bắt đầu bằng "chủ cũ"; rỗng; chỉ dấu phẩy và ngoặc; 5.000 ký tự): tất cả `CÒN TỆP CHƯA XÁC MINH NỘI DUNG`, 0/2 khớp mã băm, 2 bản chép sau 3 lượt, không có chữ đủ. Lý do: mẫu không có cờ nhiều dòng nên `^` chỉ khớp đầu chuỗi; nhánh mã băm chỉ khớp ngay sau giờ sửa, mà script đặt "chưa xác minh: " ở đúng chỗ đó khi không có mã băm.
2. **N5, Gmail.** ĐẠT. Gmail nằm sau đoạn mẫu đọc nên không ảnh hưởng: 7 Gmail lạ, kể cả có dấu phẩy, ngoặc, mẫu mã băm; bản có mã băm đọc ra đúng mã thật, bản chưa xác minh đọc ra mã băm rỗng. Gmail có khoảng trắng (kể cả U+00A0) hay xuống dòng không qua được kiểm dạng.
3. **N5, mô tả sửa tay và phần khác của mô tả.** Xem G21 và C1.
4. **N6.** ĐẠT với H1, H2, H3. `kb-n6.js`, 5 lượt, tổng bản chép của 2 tệp:

| Giả thuyết | Đọc lại thấy mới | File giữ giờ cũ |
|---|---|---|
| H0 | 2,2,2,2,2 `ĐÃ CHÉP ĐỦ` | như bên |
| H1 chép đổi giờ sửa | 2,2,2,2,2 `CÒN TỆP CHƯA XÁC MINH`, lý do "tệp gốc đổi giờ sửa trong lúc chép" | như bên |
| H2 đọc nội dung đổi giờ sửa | như H1 | như H1 |
| H3 gỡ quyền đổi giờ sửa | 2,2,2,2,2 `ĐÃ CHÉP ĐỦ` | như bên |

   Cùng kịch bản trên `.gs` b2b1516: H1 và H2 với File giữ giờ cũ ra 2,4,6,8,10; H3 ra 2,4,4,4,4. Không ô nào báo đủ sai (tôi so nội dung bản chép với tệp gốc hiện tại). Tệp gốc đổi thật trong lúc chép, cỡ giữ nguyên: 1 bản chép, `CÒN TỆP CHƯA XÁC MINH`, lý do "tệp gốc đổi giờ sửa trong lúc chép", cả hai kiểu File; nếu chủ tệp trả giờ sửa về cũ thì ra `CHÉP THIẾU` vì lệch mã băm. `getFileById` có trong `HAM_DRIVE` từ `main`, vòng 3 không đổi danh sách hàm nào; bài tĩnh ghim `DriveApp` chỉ dùng `getFileById`, `getFolderById`. Hai lần đọc giờ nằm trong `lamThuHoi_`, sau cổng duyệt.
5. **N7.** ĐẠT. "lượt sau thử chép lại" chỉ còn ở `.gs:302`, chỉ đếm tệp chưa có bản chép mang mô tả (`.gs:835–841`); lỗi sau khi có mô tả vào chưa xác minh (bài m). Tài liệu dòng 54, 71, 75–78, 118–123 khớp mã. Khe G11 nói thật (thiếu ý ở G18).
6. **Trạng thái `ĐÃ LÀM, CHƯA KIỂM LẠI ĐƯỢC`.** Chỉ ở trang Thu hồi (`.gs:275`), có từ 0580f5e, nhánh này không đổi. Máy chủ không hiểu nhầm được: `drive.py:505` đọc bảng bằng xuất CSV (trang đầu), `:524` đòi bốn tiêu đề cột của trang Nhân sự (trang Thu hồi khác ở cột 2 và 3), `:540` mới so tiền tố. Nhánh không đổi chuỗi trạng thái nào của trang Nhân sự: vẫn chỉ `ĐỦ: ` (`.gs:175`) và `ĐÃ LÀM: ` (`.gs:199`). Không tệp nào khác trong repo đọc chuỗi trạng thái Thu hồi.
7. **Phiên bản.** Giữ 5 là đúng quy ước ở `.gs:39`: bản 5 chưa triển khai.

## Chỗ docs/KIEN-TRUC.md cần khớp lúc tích hợp (không tính kết luận)

So với `de-xuat/tai-lieu-toan-ven` tại 730bee3:

- **Bất biến 26 (dòng 320).** Câu "Thu hồi … chỉ tính bản chép là đủ khi khớp mã băm nội dung" nên là: "chỉ tính bản chép là đủ khi mã băm MD5 của bản chép trùng tệp gốc lúc chép; lượt sau đọc lại mã băm từ mô tả bản chép, không băm lại, và nhận ra tệp gốc đổi bằng cỡ và giờ sửa".
- **Dòng `chuan-bi-thu-muc.gs`, mục 10 (dòng 412).**
  - "`chayDinhKy` … chỉ ghi lên Drive khi ô `Tự động thực hiện` là dấu kiểm và dòng không đổi đủ thời gian chờ": thêm "và phiên bản script (hiện là 5) đã được duyệt ở Cài đặt!B3".
  - "Bản chép khi Thu hồi chỉ tính là đủ khi khớp mã băm nội dung với tệp gốc": thêm "lúc chép".
  - "tệp không so được mã băm (ví dụ tệp Google gốc như Docs, Sheets, Slides) ghi là chưa xác minh": nên liệt kê đủ: tệp Google gốc; tệp lớn hơn 10 MB; bản chép của bản script trước bản 5; lỗi khi băm; lượt bị dừng hay lỗi sau khi bản chép đã có mô tả; giờ sửa tệp gốc đổi trong lúc chép.
  - Thêm: để băm, script đọc nội dung tệp gốc và bản chép (tới 10 MB mỗi tệp) bằng quyền Drive sẵn có; mô tả bản chép ghi mã tệp gốc, cỡ, giờ sửa, hai mã băm hay lý do chưa xác minh; bản chép hỏng không tự chép lại cho tới khi bản hỏng vào Thùng rác hay tệp gốc đổi.
  - "Sửa tệp gốc" trong danh sách không làm vẫn đúng: script chỉ ghi mô tả lên bản chép.
- **Mục 13 của mục 15 (dòng 512).** Thu hồi được kể vào nhóm "đã so mã băm trước khi coi bản chép là đủ". Nên thêm: "Thu hồi so mã băm một lần, lúc chép, cho tệp thường không quá 10 MB". Và thêm vào danh sách luồng còn so cỡ hay giờ sửa: "`chuan-bi-thu-muc.gs`, `xetBan_()`: ở các lượt sau, bản chép được coi là của tệp gốc hiện tại khi cỡ và giờ sửa ghi trong mô tả trùng tệp gốc; bản chép của bản script trước bản 5 chỉ so cỡ (luôn ở nhóm chưa xác minh)".
- Trên nhánh này `docs/KIEN-TRUC.md:411` vẫn là chữ cũ, chưa có Thu hồi và chưa có bất biến 26: lấy chữ của nhánh tài liệu rồi sửa như trên.
- Nếu C1 được sửa theo cách đã thử thì mô tả bản chép có thêm mã bản chép: ghi vào cùng dòng 412.

## NGOÀI PHẠM VI (commit cũ của san-sang-van-hanh, không tính vào kết luận)

Phần mã ngoài vùng Drive của ba commit cũ (khoảng 1.600 dòng diff) tôi KHÔNG đọc từng dòng; chỉ quét các dòng thêm theo mẫu (xoá, chuyển, lệnh hệ thống, bí mật, tên công ty, mở mạng) và xem lại năm mục hai vòng trước nêu. Cả năm còn nguyên:

- P1. `cong-cu/tu-khoi-dong.py:29` (`TEN = 'Bao Long\\Trung tam'`) và `:58` (mô tả tác vụ "Bao Long Scrap: …") viết cứng tên công ty trong mã mới.
- P2. Phòng Sao Lưu có lệnh `chuan-bi-bat-tu-dong` gọi `dat_tu_dong(True, may=True)` (`thu_kho.py:681`, `:721`), trong khi bất biến 6 (`docs/KIEN-TRUC.md:319`) viết sao lưu tự động chỉ chạy "khi người điều hành đã bật". Tôi chỉ thấy hai dòng đó còn nguyên; chưa lần theo đường gọi, chưa chạy thử.
- P3. Chữ OCR nhớ ở `Luu-tru\_Drive-ban\ocr-nho` (`may_chu/tai_lieu.py:13`); luật riêng cho cloud chỉ bỏ `/Luu-tru/Mat/**` và hai thư mục hộp thư (`may_chu/nen.py:151`). Chữ của bản scan trong kho mật có thể đi theo bản sao lưu: suy luận của hai vòng trước, tôi chỉ xác nhận hai dòng còn nguyên, chưa chạy thử.
- P4. `khoi_phuc.py:2`, `tro_ly.py:12`, `:301`, `src/js/ai-tai-lieu.js:105` viết "ra ngoài kho" trong khi thư mục mặc định là `Luu-tru\_Khoi-phuc` trong kho (`tro_ly.py:125–127`). Chỉ lệch chữ.
- P5. `cong-cu/tu-khoi-dong.py:95` đăng ký tác vụ Task Scheduler chạy khi Windows khởi động và mỗi 5 phút (mục khởi động cùng Windows, quy tắc 8 của CLAUDE.md). Công cụ do chủ tự chạy; cần chủ dự án xác nhận đã đồng ý rõ.

## CHƯA XÁC MINH

- Mọi hành vi trên Apps Script và Drive thật (không chạy thật, đúng lệnh cấm của việc): `makeCopy` có mang mô tả tệp gốc sang bản chép không (C1; chỉ có bằng chứng gián tiếp từ mã rclone); `getFileById` trong cùng lượt có trả giờ sửa hiện tại không; chép, đọc nội dung, gỡ quyền, đổi tên, đổi chia sẻ có làm đổi giờ sửa tệp gốc không, và đổi ngay hay trễ; `makeCopy` có thể báo lỗi sau khi bản chép đã được tạo không; câu lỗi của DriveApp có nhắc lại tên tệp không; tốc độ và bộ nhớ khi băm tệp 10 MB.
- Manifest và danh sách quyền của dự án Apps Script thật: repo không có. Kết luận "không thêm scope" dựa trên danh sách hàm không đổi ở vòng 3 và kết quả hai vòng trước.
- Không chạy toàn bộ `python van-phong/test_server.py` và `build.py --check`: việc chỉ yêu cầu hai lệnh trên, nhánh không đổi Python hay trang.
- Phần mã ngoài vùng Drive của ba commit cũ: chỉ quét theo mẫu, không đọc từng dòng. P2, P3 chưa có bài chạy thử.

## Tệp phụ

Trong thư mục tạm của phiên review (có thể bị dọn): `C:\Users\CUONG\AppData\Local\Temp\claude\bec34b2c8546bc0a\925d976b-5d2c-45e9-80ce-877ec271d14b\scratchpad`
- `khung.js` (khung Drive giả), `kb-n5.js`, `kb-n6.js`, `kb-n6-ket.js`, `kb-them.js`, `dot-bien.js`, `va.js` (cách sửa C1 đã thử).
- Kết quả: `kq-head.txt`, `kq-b2b1516.txt`, `kq-n5-head.txt`, `kq-thu-sua.txt`.
- Nguồn tra cứu: https://developers.google.com/workspace/drive/api/reference/rest/v3/files/copy ; https://raw.githubusercontent.com/rclone/rclone/master/backend/drive/drive.go
