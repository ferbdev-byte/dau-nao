SO SÁNH XONG

So sánh chỉ đọc hai cài đặt kiểm toàn vẹn bản chép khi Thu hồi trong Apps Script.
- **U** = commit 9933352, đã vào main qua PR #212. Ba tệp ở origin/main (792ab5e) giống hệt 9933352 (`git diff --stat 9933352 origin/main` trên ba tệp: rỗng). Số dòng dẫn dưới đây là của origin/main.
- **O** = e264f3a (nhánh `de-xuat/drive-toan-ven`, không gộp). Nhánh nay trỏ 3579dd7, cây tệp giống hệt e264f3a (cùng mã cây 5876157).
- Hai bản cùng xuất phát từ 0580f5e, cùng sửa ba tệp. Thử gộp trong bộ nhớ (`git merge-tree origin/main e264f3a`): xung đột ở cả ba tệp.

Không sửa tệp nào trong repo, không commit, không push, không đổi nhánh, không gọi Google, không đụng Drive thật. Hai worktree tạm trong %TEMP% đã gỡ; danh sách worktree trở lại 5 dòng, workspace chính sạch, HEAD vẫn 0580f5e.

## 1. Bảng so sánh

| Mặt | U (origin/main) | O (e264f3a) |
|---|---|---|
| Tệp thường (nhị phân) | SHA-256 toàn bộ byte. Đọc tệp gốc TRƯỚC khi chép, đọc bản chép sau khi chép (`.gs:729-730`, `:764-768`) | MD5 toàn bộ byte. Đọc cả tệp gốc và bản chép SAU khi chép và đã ghi mô tả đầu (`.gs:770-786`, `:822-825`) |
| Ngưỡng cỡ | 50 MB (`toiDaBam`, `.gs:59`). Không ghi là chưa đo | 10 MB (`coBamToiDa`, `.gs:61`). Ghi rõ CHƯA ĐO |
| Google Trang tính | **So được**: mở bằng `SpreadsheetApp.openById`, băm SHA-256 tên trang, công thức (ô có công thức) và giá trị (ô còn lại); tối đa 200.000 ô (`.gs:715-725`) | Chưa xác minh (chỉ biết bản chép có mặt, cùng loại tệp) |
| Google Tài liệu, Trang trình bày, Bản vẽ, loại Google khác | Chưa xác minh, kèm lý do (`.gs:726-728`) | Chưa xác minh; bản chép khác loại tệp thì tính là hỏng (`.gs:751-756`) |
| Google Biểu mẫu | Chép lỗi thì CHÉP THIẾU; chép được thì chưa xác minh | Như U |
| Lối tắt | Bỏ qua từ lúc liệt kê (`.gs:686`) | Như U (mã nền) |
| Tệp lớn hơn ngưỡng | Vẫn chép, chưa xác minh | Vẫn chép, chưa xác minh |
| Bản chép lệch | `lệch tệp gốc`, CHÉP THIẾU, không tự chép lại | Lệch cỡ, lệch mã băm, khác loại: CHÉP THIẾU, không tự chép lại; bảng chỉ cách có bản mới |
| Mô tả bản chép | `Bản lưu của tệp <mã> (cỡ gốc N byte; sửa lúc <mili giây>; nội dung: <đang kiểm / đã xác minh sha256:… hay bang:… / chưa xác minh (lý do) / lệch tệp gốc>; chủ cũ …; chép ngày …).` Ghi hai lần: ngay sau khi chép, rồi sau khi so (`.gs:745-747`, `:766`, `:769`). Giờ sửa ghi vào là giờ đọc lúc kiểm, TRƯỚC khi chép (`.gs:687`) | `Bản lưu của tệp <mã> (cỡ gốc N byte, giờ sửa gốc <ISO / không rõ>, md5 gốc …, md5 bản chép … / chưa xác minh: lý do, chủ cũ …, chép ngày …).` Ghi hai lần. Giờ sửa ghi vào là giờ đọc SAU khi băm, lấy lại tệp theo mã (`.gs:820`, `:826`) |
| Đọc lại mô tả ở lượt sau | Chỉ neo đầu chuỗi `^Bản lưu của tệp <mã> `; ba phần còn lại tìm ở bất cứ đâu (`.gs:703`). Bản chép là của tệp hiện tại khi trùng giờ sửa; mô tả không có giờ sửa thì trùng cỡ (`.gs:637`). Đã xác minh khi phần nội dung bắt đầu bằng `đã xác minh ` (`.gs:642`). Không băm lại, không xem cỡ bản chép | Một mẫu neo từ đầu, đúng vị trí; mã băm chỉ tính ở đúng chỗ (`.gs:82-83`). Trùng cỡ và giờ sửa (`.gs:749`). Đã xác minh khi hai mã băm trùng và cỡ bản chép bằng cỡ gốc (`.gs:757`). Không băm lại |
| Trạng thái khi xong | `ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG`; `ĐÃ THU HỒI, ĐÃ CHÉP NHƯNG CHƯA XÁC MINH NỘI DUNG n TỆP` (`.gs:271-280`). Không có chữ "lúc chép" | `ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ` (kèm "khớp mã băm MD5 với tệp gốc lúc chép"); `ĐÃ THU HỒI, ĐÃ CHÉP, CÒN TỆP CHƯA XÁC MINH NỘI DUNG` (`.gs:286-294`) |
| Cổng duyệt B3 | Giữ nguyên: ghi Drive chỉ sau khi B3 đúng số phiên bản | Giữ nguyên |
| Số phiên bản | **Vẫn là 4** (`.gs:39`), trùng số của bản chỉ so cỡ 0580f5e | Tăng lên 5 (`.gs:40`) |
| Dòng đã có dấu xong từ bản cũ | Không kiểm lại (`.gs:213`) | Kiểm lại một lần (`.gs:93`, `:225`) |
| Hàm và dịch vụ thêm so với nền | `File.getBlob`, `Blob.getBytes`, `File.getLastUpdated`, `Utilities.computeDigest` (SHA-256); `SpreadsheetApp.openById` trên tệp của nhân sự và bản chép, kèm `getSheets`, `getName`, `getDataRange`, `getNumRows`, `getNumColumns`, `getValues`, `getFormulas`. Không có UrlFetchApp, DocumentApp, không thêm dịch vụ Drive nâng cao (vẫn chỉ `Drive.Permissions.create` có từ trước) | `File.getBlob`, `Blob.getBytes`, `File.getLastUpdated`, `Utilities.computeDigest` (MD5); gọi thêm `DriveApp.getFileById` (hàm đã có trong nền) hai lần mỗi tệp. Không mở tệp Google nào |
| Scope OAuth | Không thêm. `SpreadsheetApp.openById` cần `auth/spreadsheets` (trang tham chiếu của Google, tra qua context7); script nền đã gọi `SpreadsheetApp.openById(cfg.bang)` (`.gs:92`, `:144`) nên đã cần scope đó. `getLastUpdated` cần `drive.readonly` hay `drive` | Không thêm (cùng lý do; ba vòng review đã kết luận) |
| Phạm vi ĐỌC nội dung tệp nhân sự | Byte tệp tới 50 MB, và mọi ô của Google Trang tính tới 200.000 ô | Byte tệp tới 10 MB; không đọc nội dung tệp Google |
| Số bài kiểm | 53 (nền 52: thêm 1 bài nhiều ca, sửa vài bài) | 65 (thêm 13 bài a đến m) |
| Chạy `node cong-cu/drive-chuan-bi/kiem-thu.js` | mã thoát 0, `ĐẠT: 53/53 bài` | mã thoát 0, `ĐẠT: 65/65 bài` |
| Cỡ thay đổi so với 0580f5e | 3 tệp, +251/−53 | 3 tệp, +578/−72 |

## 2. Bảng rủi ro

KB = kịch bản tôi chạy trên Drive giả của chính `kiem-thu.js` từng bản (xem mục 6). Chữ CÓ/KHÔNG ở cột U là kết quả tôi tự chạy, trừ chỗ ghi khác.

| Rủi ro (theo ba báo cáo review của O) | U có bị không | Bằng chứng ở U | O xử lý tới đâu |
|---|---|---|---|
| N1. Tệp gốc sửa giữ nguyên cỡ giữa hai lượt | KHÔNG | So giờ sửa (`.gs:637`, `:687`). KB1: lượt 2 chép thêm bản mới, có bản đúng nội dung hiện tại | Đã sửa (vòng 2, bài f). KB1 cho kết quả như U |
| N2. Dừng cứng lúc đang băm sinh chép trùng | KHÔNG | Ghi mô tả `đang kiểm` ngay sau khi chép (`.gs:765-766`). KB2a: 2 bản, 1 tệp chưa xác minh, không chép trùng | Đã sửa (vòng 2, bài g). KB2a như U |
| G11. Dừng đúng giữa lúc chép và lần ghi mô tả đầu | CÓ | KB2b: 3 bản chép cho 2 tệp, 1 bản không mô tả, bảng không nhắc | CÓ, y hệt (KB2b). Tài liệu O có nói; tài liệu U không nói |
| G18. Lần ghi mô tả đầu hỏng kéo dài | CÓ | KB8: tổng bản chép 2, 4, 6, 8, 10 sau 5 lượt | CÓ, y hệt (KB8) |
| N3. Chữ "lượt sau thử lại" hứa sai cho bản chép lệch | CÓ MỘT PHẦN | U đã đổi thành "Lượt sau chép lại tệp chép lỗi; bản chép lệch nội dung cần người xem" (`.gs:255`), không còn hứa chép lại bản lệch. Nhưng bảng và tài liệu không nói cách có bản chép mới. KB3a: đưa bản hỏng vào Thùng rác thì U cũng chép lại, chỉ là không ai được bảo | Đã sửa (vòng 2, bài h): bảng chỉ rõ đưa bản hỏng vào Thùng rác |
| N7c. Lỗi sau khi bản chép đã có mô tả vẫn bị gọi "chép lỗi, lượt sau chép lại" | CÓ | `.gs:773-774`, `:644-648`. KB3b: lượt 1 hứa chép lại; lượt 2 không chép, tệp vào chưa xác minh | Đã sửa (vòng 3, bài m). KB3b: không hứa |
| N4. Dòng cũ khi nâng bản | CÓ | `.gs:213`. KB9: dòng bản cũ ghi `ĐÃ CHÉP ĐỦ` (chỉ so cỡ) còn nguyên chữ, script không đọc lại Drive lần nào. Chỉ có tác động nếu bản chỉ so cỡ từng chạy với dòng Thu hồi thật: CHƯA XÁC MINH | Đã sửa: kiểm lại một lần, tài liệu có mục "Nâng lên bản 5" (bài d). KB9: chuyển sang CÒN TỆP CHƯA XÁC MINH |
| Số phiên bản không tăng | CÓ | `.gs:39` vẫn 4; bài kiểm của U ghim `phienBan: 4` (`kiem-thu.js:1091`). Bản chỉ so cỡ 0580f5e cũng mang số 4. Nếu B3 thật đang ghi 4 thì dán U vào là ghi Drive ngay, không qua duyệt lại. B3 thật đang ghi gì: CHƯA XÁC MINH | Tăng lên 5 |
| N5. Câu lỗi hay tên tệp bị đọc thành "đã xác minh" | KHÔNG | Lý do luôn nằm trong `chưa xác minh (…)`; dấu `;` của câu lỗi đổi thành `,` (`.gs:732`); chỉ tính khi phần nội dung BẮT ĐẦU bằng `đã xác minh ` (`.gs:642`); tên tệp không vào mô tả. KB4: 3 dạng câu lỗi đều ra CHƯA XÁC MINH. U không có bài kiểm giữ đường này | Đã sửa (vòng 3, bài j, k). KB4: chưa xác minh |
| N6. Vòng chép lại vô hạn khi chính script làm đổi giờ sửa tệp gốc | CÓ, nếu giả thuyết H1 hay H2 đúng trên Drive thật | U ghi giờ sửa đọc TRƯỚC khi chép (`.gs:687`, `:746`) rồi lượt sau so với giờ hiện tại (`.gs:637`). KB5: H1 (chép làm đổi giờ) và H2 (đọc nội dung làm đổi giờ): 2, 4, 6, 8, 10, 12, trạng thái `ĐÃ LÀM, CHƯA KIỂM LẠI ĐƯỢC` mãi; H3 (gỡ quyền làm đổi giờ): 2, 4, 4, 4. Không ô nào báo đủ sai. H1, H2 có đúng trên Drive thật không: CHƯA XÁC MINH (các reviewer cho là ít khả năng) | Đã sửa (vòng 3, bài l). KB5: 2, 2, 2, 2, 2, 2 ở mọi giả thuyết; đổi lại dưới H1, H2 tệp nằm ở chưa xác minh |
| N8. Không có trần số bản chép | CÓ | Không có trần nào trong mã | CÓ (còn hai giả định chưa kiểm; NÊN SỬA vòng 3) |
| C1. Mô tả của tệp gốc bị makeCopy mang sang bản chép | CÓ, cùng ba điều kiện như O | `.gs:703`, `:637`, `:642`. Ở U người ghi chỉ cần bỏ phần `sửa lúc` là script quay về so cỡ (ở O là ghi `không rõ`). KB6 (Drive giả thêm công tắc "chép cả mô tả", lần ghi mô tả đầu lỗi một lần, bản chép cố ý khác nội dung): lượt 2 ghi `ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG … Có thể xoá dòng này`, dấu xong, 0 lần đọc nội dung. Không có sự cố ở khe đó thì U ghi đè mô tả và báo đúng CHÉP THIẾU. Drive thật có mang mô tả sang không: CHƯA XÁC MINH | CÒN (mục CHẶN vòng 3). KB6 cho kết quả y hệt. Reviewer đã thử cách sửa 7 dòng (ghi mã của chính bản chép vào mô tả) nhưng cách đó CHƯA vào mã, chưa review |
| G2. Hạn mức trình kích hoạt 90 phút mỗi ngày | CÓ, có thể nặng hơn (chưa đo) | Băm tới 50 MB và mở Trang tính, cùng `giayChep: 240`. Tài liệu U không nhắc hạn mức (grep: không có) | Không sửa mã; tài liệu có mục "Hạn mức chạy của Google" |
| G3. Ngưỡng chưa đo | CÓ | 50 MB, mã và tài liệu không ghi là chưa đo (`.gs:57-59`) | 10 MB, ghi CHƯA ĐO |
| G4. Lỗi tạm thời khi đọc nội dung thì chưa xác minh mãi | CÓ | `.gs:731-733`, `:644-648`. KB7: sau 3 lượt vẫn chưa xác minh, dấu xong, không đọc lại | CÓ, y hệt (KB7). Ghi nhận, chưa sửa |
| G5. Tên tệp chưa xác minh hiện ở ô Trạng thái | CÓ | `.gs:275-276`, `:647` | CÓ |
| G6, G21. Lượt sau tin mô tả, không băm lại | CÓ, rộng hơn | U không xem cả cỡ bản chép. KB13: bản chép trong vùng lưu bị đổi nội dung và cỡ, U vẫn ghi ĐỦ | CÓ khi cỡ giữ nguyên; cỡ đổi thì báo CHÉP THIẾU (KB13) |
| G7. Script đọc nội dung tệp của nhân sự | CÓ, rộng hơn | Tới 50 MB và mọi ô Trang tính. Chỉ dấu băm được ghi ra mô tả bản chép; chỉ chạy sau cổng B3 | Tới 10 MB, không mở tệp Google |
| G8. Tệp gốc bị sửa thật ngay trong lúc chép | KHÔNG (U tốt hơn) | KB11: lượt sau U chép thêm bản mới (2 rồi 3 bản), giữ được bản đúng nội dung hiện tại | CÓ: tệp vào chưa xác minh, không chép lại, không có bản mới nhất (KB11) |
| G9. Dòng kẹt mà tệp cứ đổi giờ sửa: thêm bản không trần | CÓ | KB12: 1, 2, 3, 4, 5, 6 | CÓ, y hệt (KB12) |
| G10, G20. Không đọc được giờ sửa | KHÔNG báo đủ sai, nhưng cả lượt chết | `.gs:687` ném lỗi; trang Thu hồi không ghi được gì (KB16). Tài liệu Google ghi hàm này luôn trả Date | Quay về so cỡ, có thể ra ĐỦ khi tệp sửa cùng cỡ (KB16) |
| G13. Chủ tệp tự đặt lại giờ sửa | CÓ | KB1 ca hai: báo ĐỦ, không có bản đúng nội dung hiện tại | CÓ, y hệt |
| G14. Thêm lời gọi đọc mỗi lượt | CÓ | `getLastUpdated` mỗi tệp mỗi lượt (`.gs:687`) | CÓ, thêm hai lần `getFileById` mỗi tệp khi chép |
| G12, G19. Thiếu bài kiểm | CÓ, nhiều hơn | U không có bài cho dừng cứng, câu lỗi, giờ sửa đổi do script, lỗi sau khi có mô tả, dòng cũ, C1 | Có bài cho các mục trên, trừ C1; còn 4 đột biến không bị bắt |
| N7a, N7b, G1, G16, G17, G22 | KHÔNG ÁP DỤNG | Là nhận xét về câu chữ tài liệu, bài kiểm hay cách chứng minh riêng của O | Đã xử lý ở vòng 3 hoặc chỉ ghi nhận |
| P1 đến P5 | KHÔNG ÁP DỤNG cho phép so này | Thuộc các commit nền của `san-sang-van-hanh`, nay đã vào main cùng PR #212; tôi không soát lại | Reviewer xếp ngoài phạm vi |

Rủi ro riêng của U, không có ở O:

| Rủi ro | Bằng chứng | Ở O |
|---|---|---|
| R1. Một tệp làm lượt chết cứng khi đọc TỆP GỐC (ví dụ hết bộ nhớ ở tệp gần 50 MB) thì dòng kẹt mãi | U đọc tệp gốc trước khi chép (`.gs:764`) nên lượt chết không để lại dấu gì; lượt sau đọc lại và chết lại. KB2c: 4 lượt, 0 bản chép, tệp đứng sau không bao giờ được chép, ô trạng thái không được ghi. Có xảy ra thật không: CHƯA XÁC MINH | KB2c: lượt 2 đi tiếp, tệp đó vào chưa xác minh, tệp kia được chép |
| R2. Trang tính: báo lệch giả | Ô không có công thức nhưng giá trị do công thức ở ô khác sinh ra (ô tràn của ARRAYFORMULA, IMPORTRANGE, QUERY…) được so theo giá trị (`.gs:721-722`). Giá trị đó khác ở bản chép thì ra `lệch tệp gốc`, CHÉP THIẾU mãi dù bản chép đúng (KB10b). Hướng an toàn, không báo đủ sai. Trên Sheets thật: CHƯA XÁC MINH | Không áp dụng: Trang tính luôn chưa xác minh |
| R3. "Đã xác minh nội dung" của Trang tính hẹp hơn chữ | Chỉ gồm tên trang, công thức, giá trị ô; không gồm định dạng, ghi chú, nhận xét, biểu đồ, ảnh, script gắn kèm (`.gs:716-724`). Tài liệu U có ghi cách so | Không áp dụng |

## 3. U tốt hơn hay O thiếu

- So được Google Trang tính (KB10a: U ra `đã xác minh bang:…`; O ra chưa xác minh). Theo cách tôi hiểu, đây là phần sát nhất với chữ "phù hợp với từng loại tệp" của yêu cầu.
- Tệp sửa thật trong lúc chép: U chép thêm bản mới và giữ được bản mới nhất; O để ở chưa xác minh và thôi (KB11).
- Không bị N5 ngay từ đầu.
- SHA-256 thay cho MD5; ngưỡng 50 MB xác minh được nhiều tệp hơn, nếu chạy được trên Apps Script thật (CHƯA XÁC MINH).
- Thay đổi nhỏ hơn (+251/−53 so với +578/−72), đã nằm ở main.

## 4. Phương án (ĐỀ XUẤT, chủ dự án quyết)

**A. Giữ U nguyên.**
- Lợi: không tốn thêm việc; giữ phần so Trang tính.
- Hại: còn C1; còn vòng chép lại nếu H1 hay H2 đúng; số phiên bản vẫn 4; dòng cũ không được kiểm lại; chữ "chép lỗi" hứa sai một ca; R1; tài liệu thiếu hạn mức và điều chưa đo.
- Việc cần: không có việc mã. Trước khi gõ số vào B3 nên thử một dòng trên Drive thật và xem ba lượt.

**B. Giữ U, chuyển sang U từng sửa cụ thể của O.** Các sửa có thể chọn riêng:
1. Tăng số phiên bản lên 5, sửa tài liệu và bài kiểm theo.
2. Kiểm lại một lần các dòng đã có dấu xong của bản cũ (dấu `kiem`).
3. Chống vòng chép lại: đọc giờ sửa bằng cách lấy lại tệp theo mã, ngay trước khi chép và sau khi so. Cần chọn kèm: giữ cách của U (giờ đổi thì chép thêm bản mới, tốt cho G8) và thêm trần số bản chép, hay theo O (giờ đổi thì chưa xác minh, không chép lại).
4. Chữ trên bảng: chỉ gọi "chép lỗi, lượt sau chép lại" khi chưa có bản chép mang mô tả; chỉ cách có bản chép mới cho bản lệch (đưa vào Thùng rác).
5. Lượt sau xem cả cỡ và loại của bản chép.
6. Tài liệu: hạn mức 90 phút, ngưỡng chưa đo, khe G11, danh sách điều chưa kiểm trên Google thật.
7. Bài kiểm: dừng cứng, câu lỗi, giờ sửa đổi do script, lỗi sau khi có mô tả, dòng cũ.
8. C1: ghi mã của chính bản chép vào mô tả và chỉ tin mô tả mang đúng mã đó. Sửa này CHƯA có trong O; cả hai bản đều cần.
9. Riêng U: chép và ghi mô tả trước rồi mới đọc tệp gốc, hoặc hạ ngưỡng 50 MB, để một tệp không chặn cả dòng (R1).
- Lợi: giữ điểm mạnh riêng của U, không phải lùi mã ở main, đóng các khe đã biết.
- Hại: phải viết lại bằng tay, không lấy thẳng commit của O được (hai bản khác dạng mô tả, gộp thử xung đột cả ba tệp); cần review mới và PR mới do chủ gộp.

**C. Thay U bằng O.**
- Lợi: O đã qua ba vòng review, 65 bài, đã có sửa 1 đến 7 ở trên.
- Hại: O còn C1 (CHẶN, chưa sửa); mất phần so Trang tính; mất cách xử lý G8 của U; phải thay mã đã gộp ở main, xung đột cả ba tệp. Hai dạng mô tả không khớp nhau (đã thử bằng chính các mẫu trong mã, `doc-cheo.js`): O không nhận ra mô tả dạng U nên sẽ chép thêm bản mới; U đọc mô tả dạng O như bản chép cũ, chưa xác minh. Điều này chỉ đáng kể nếu một trong hai bản đã từng ghi mô tả trên Drive thật.
- Việc cần: sửa C1 trên O, review lại, đưa O lên trên main và gỡ xung đột, PR do chủ gộp.

Nhận xét của người so sánh (ĐỀ XUẤT, không phải quyết định): các đường báo đủ sai còn lại ở U gồm C1, G13, G6, là những đường O cũng có, cộng thêm dòng cũ N4 mà O đã sửa (N4 chỉ có tác động nếu bản chỉ so cỡ từng chạy thật). Ngược lại O có một đường U không có: G20. Khác biệt thật giữa hai bản là các mục 1 đến 7 và 9 ở phương án B, đổi lấy Trang tính và G8.

## 5. Nhắc lại

Mã trong repo, kể cả U đã ở main, chưa phải là bản đang chạy. Apps Script chỉ lên tài khoản mẹ khi chủ dự án tự dán và duyệt ở ô B3. Không ai trong Orca được triển khai, và lượt này không ai triển khai.

## 6. Lệnh và kết quả

- `git worktree add --detach %TEMP%\ss-u-main origin/main` và `git worktree add --detach %TEMP%\ss-o-e264 e264f3a`.
- `node cong-cu/drive-chuan-bi/kiem-thu.js` (node v24.16.0): U mã thoát 0, `ĐẠT: 53/53 bài`; O mã thoát 0, `ĐẠT: 65/65 bài`.
- `node khung.js <worktree>\cong-cu\drive-chuan-bi kb.js`: mã thoát 0 ở cả hai. Khung nạp `kiem-thu.js` của worktree vào bộ nhớ, bỏ đoạn chạy bài, thêm công tắc cho Drive giả (dừng cứng, chép mang mô tả, giờ sửa đổi do chép, đọc hay gỡ quyền, lỗi khi ghi mô tả hay đọc nội dung); không ghi gì vào worktree (`git status` hai worktree rỗng trước khi gỡ).
- `git worktree remove --force` cả hai. `git merge-tree --write-tree origin/main e264f3a` chỉ tạo đối tượng không ai trỏ tới trong kho git, không đổi ref hay tệp nào.

Tệp trong thư mục tạm của phiên (có thể bị dọn), `C:\Users\CUONG\AppData\Local\Temp\claude\9b9c535f36221700\c54a7145-d566-4f87-b473-19db5f72824c\scratchpad`:
- `khung.js`, `kb.js`: khung và 16 kịch bản. Muốn chạy lại phải dựng lại hai worktree tạm.
- `doc-cheo.js`: thử mỗi bản đọc mô tả dạng của bản kia (mã thoát 0).
- `kq-U.txt`, `kq-O.txt`: kết quả kịch bản. `kq-kiem-thu-U.txt`, `kq-kiem-thu-O.txt`: kết quả hai bộ kiểm.

## 7. Điều chưa xác minh

- Mọi hành vi trên Apps Script, Drive và Sheets thật (không chạy thật, đúng lệnh cấm): `makeCopy` có mang mô tả tệp gốc sang bản chép không (C1); chép, đọc nội dung, mở bằng SpreadsheetApp, gỡ quyền có làm đổi giờ sửa tệp gốc không (N6); bộ nhớ và thời gian khi đọc 50 MB (U) hay 10 MB (O); lỗi hết bộ nhớ có bắt được không (R1); ô tràn trong bản chép Trang tính vừa tạo có cùng giá trị với tệp gốc không (R2).
- Kết quả kịch bản là hành vi của MÃ trên Drive giả dưới giả định ghi ở từng kịch bản, không phải bằng chứng về Drive thật.
- Manifest và danh sách scope của dự án Apps Script thật: repo không có `appsscript.json`. Kết luận "không thêm scope" dựa trên danh sách hàm và trang tham chiếu của Google.
- Bản script nào đang chạy trên tài khoản mẹ, ô B3 thật đang ghi gì, đã từng có dòng Thu hồi thật hay bản chép thật chưa: tôi không có quyền xem.
- Phần của O tôi không tự chạy lại (thử đột biến, 8 dạng câu lỗi, các giả thuyết giờ sửa hiện trễ) lấy từ ba báo cáo review. Phần tôi tự chạy lại trên O là KB1 đến KB16.
- Không chạy bộ kiểm Python (`tests/test_drive_chuan_bi.py`, `van-phong/test_server.py`): việc chỉ yêu cầu `node kiem-thu.js`.
- Không soát phần mã ngoài ba tệp Drive.
