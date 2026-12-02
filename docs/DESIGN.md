# DESIGN: giao diện trang điều hành

Màu, chữ, thành phần và phong cách của trang điều hành (`van-phong/`). Muốn đổi giao diện thì sửa file này trước, rồi mới sửa mã.

## Bảng màu và chữ

Mọi giá trị là biến CSS trong `van-phong/src/css/nen.css`. Thành phần mới dùng biến, không gõ số. Cảnh 3D lấy màu từ `PAL` trong `van-phong/src/js/canh-3d.js`.

| Biến | Nền sáng | Nền tối | Dùng cho |
|---|---|---|---|
| `--bg` | `#eef1f6` | `#0d131b` | Nền trang |
| `--panel` | `#ffffff` | `#161e29` | Thẻ |
| `--panel2` | `#f3f5f9` | `#1e2835` | Ô bên trong thẻ, dòng được rê chuột |
| `--fg` | `#0f1b2d` | `#e6ebf2` | Chữ chính, nút đang chọn |
| `--muted` | `#586981` | `#96a4b7` | Chữ phụ |
| `--accent` | `#1f4fd8` | `#7aa5ff` | Nút chính, số lớn, liên kết |
| `--mark` | `#e3a008` | `#f2b90f` | Dấu nhận diện công ty, mức "nên xem" |
| `--danger` | `#c5362c` | `#ff8f82` | Mức "cần làm ngay", lỗi |
| `--ready` / `--wait` / `--off` | xanh lá / vàng nâu / xám | | Ba trạng thái: chạy, chờ, tắt |
| `--t-pink` / `--t-yellow` / `--t-blue` / `--t-green` | | | Nền nhạt của bốn mức: cần làm ngay, nên xem, đang làm, ổn |

| Chữ | Phông | Dùng cho |
|---|---|---|
| Tiêu đề, số lớn | Lexend 600 | Tên công ty, tiêu đề thẻ, số đo |
| Thân bài | Be Vietnam Pro 400–600 | Mọi chữ còn lại |

Cỡ chữ: 12 px cho nhãn phụ, 13 px cho chữ phụ, 14–15 px cho thân bài, 16–20 px cho tiêu đề, 21–28 px cho số lớn. Bo góc: 8, 12, 16 px; nút và nhãn trạng thái bo tròn hẳn.

## Thành phần

| Thành phần | Trông thế nào | Ở đâu trong mã |
|---|---|---|
| Thanh tên | Dính trên cùng khi cuộn | `.top` |
| Văn phòng 3D | Canvas chiếm hai phần ba chiều cao màn hình | `.view`, cảnh trong `js/canh-3d.js` |
| Sơ đồ phẳng | Thay văn phòng 3D khi máy không vẽ được 3D hay card màn hình mất cảnh: mỗi khu một mảng sàn, mỗi phòng, bàn, tủ AI một khối bấm được, mép trước tô màu phòng, chấm đèn là trạng thái | `.phang`, `.khu2`, `.o2`; `ve2d()` ở `js/trang.js` |
| Thẻ đang chọn | Nổi ở góc phải văn phòng; màn hình hẹp thì xuống dưới | `#card`, dựng trong `renderCard()` ở `js/du-lieu.js` |
| Hàng nút khu | Viên thuốc, nút đang chọn màu mực | `.dock`, `#zones` |
| Dải số đo | Một dải mỏng chia bốn ô, chấm màu trước nhãn | `.rail`, dựng trong `updStats()` ở `js/bang-dieu-hanh.js` |
| Cần để ý | Mỗi mục một dòng, vạch màu bên trái là mức độ; ghi chú nhẹ gập lại | `.watch`, `renderOps()` ở `js/bang-dieu-hanh.js` |
| Ra lệnh | Một thẻ, hai nút đổi giữa Giao việc và Hỏi Toà Điều hành | `.cmd`, `setCmd()` ở `js/du-lieu.js` |
| Nhật ký | Trục thời gian, chuyện lặp liền nhau gộp có số lần | `.log`, `log()` ở `js/du-lieu.js` |
| Ai đang ở văn phòng | Hình đại diện có vòng màu, tên, trạng thái bằng chữ | `.roster` |
| Kỹ năng | Gập thành một dòng đếm; mỗi kỹ năng một dòng bấm để mở | `.sk`, `skItem()` ở `js/du-lieu.js` |
| Bảng lệnh | Hộp thoại Ctrl K, gõ là tìm, Enter là làm | `dialog.pal`, `palAll()` ở `js/vong-lap.js` |
| Dòng kết quả | Hiện vài giây ở mép dưới sau mỗi lệnh | `.toast`, `toast()` ở `js/vong-lap.js` |

## Ai dùng, để làm gì

| Người dùng | Việc cần làm | Giao diện của họ |
|---|---|---|
| Chủ | Biết tình hình trong mười giây; giao việc bằng một câu; được báo khi có chuyện | Bảng điều hành; về sau là tin nhắn |
| Nhân viên | Làm việc như cũ, không học thêm gì | Một thư mục và Claude của họ. Không có màn hình nào của trung tâm. |
| Tác nhân | Biết chính xác phải làm gì | Giao thức hộp thư và tầng tri thức |

Giao diện tốt nhất cho nhân viên là không có giao diện. Mọi thứ họ cần nằm trong thư mục.

## Thứ tự trên màn hình

Cả công ty vẽ thành **một tầng văn phòng sáng nhìn chéo từ trên xuống**: mỗi phòng ban một phòng vách kính, mỗi người một bàn, mỗi model một tủ máy. Văn phòng là phần chính của trang; mọi thứ khác là thẻ trắng xếp bên dưới.

1. **Thanh tên** (ở lại khi cuộn): tên công ty, nút "Tìm và ra lệnh", nút đếm việc cần để ý (đỏ khi có việc cần làm ngay, bấm là cuộn tới danh sách), bản trực tiếp hay mô phỏng, ngày giờ, nút đổi nền sáng tối.
2. **Văn phòng 3D**: chiếm khoảng hai phần ba chiều cao màn hình. Mỗi phòng có một nhãn tròn treo trên vách sau; chấm màu trên nhãn và đèn ở góc phòng là trạng thái (xanh chạy, vàng chờ, xám tắt). Thẻ của thứ đang chọn nổi ở góc phải. Hàng nút dưới đáy: Tự xoay, thu phóng, và năm khung nhìn có tên (Toàn cảnh, Điều hành, Kho và hạ tầng, Khu làm việc, AI Lab), Tham quan. Máy không vẽ được 3D (không có WebGL, hay card màn hình mất cảnh giữa chừng) thì khung này là **sơ đồ phẳng**: cùng bốn khu xếp như cảnh 3D, mỗi phòng, mỗi bàn một khối có tên, trạng thái và việc đang làm; bấm khối mở đúng thẻ như bấm trong 3D. Khung không bao giờ để đen trơn.
3. **Bốn số đo** trong một dải mỏng liền nhau: Hồ sơ, Sao lưu, Người và AI, Máy chủ. Chấm trước nhãn là mức độ; số đứng đầu câu viết to. Ô Hồ sơ có mười hai cột nhỏ là hồ sơ về kho theo giờ, từ 7h tới 18h.
4. **Ba thẻ việc đặt cạnh nhau**, mỗi thẻ tự cuộn bên trong chứ không đẩy trang dài ra:
   - *Cần để ý*: nặng trước nhẹ sau, mỗi mục một dòng gọn có nút xử lý.
   - *Ra lệnh*: một thẻ, hai việc, đổi bằng hai nút ở đầu thẻ. "Giao việc" là chọn người, viết một câu, kèm ba ngăn Chờ nhận, Đang làm, Đã xong. "Hỏi Toà Điều hành" là ô hỏi đáp.
   - *Nhật ký*: một trục thời gian, chuyện mới nhất viết đậm.
5. **Ai đang ở văn phòng**: một dải gọn thay cho bảng. Mỗi phòng ban, mỗi người, mỗi model là một hình đại diện có vòng màu trạng thái, tên, và dưới tên là trạng thái bằng chữ (Đang chạy, Đang chờ, Chưa cài); việc đang làm hiện khi rê chuột hoặc bấm vào.

Phần dưới văn phòng viết cho người dùng cuối, không cho người lập trình: không mã phiên bản, không tên nhánh, không tên công cụ khi không cần. Ghi chú nhẹ trong Cần để ý gập lại thành một dòng. Nhật ký viết lại dòng kỹ thuật thành lời thường và gộp chuyện lặp liền nhau thành một dòng có số lần. Cuối cùng là lời giải thích gập lại.

Điều cần để ý không nằm trên cùng như bản trước mà hiện ở ba chỗ cùng lúc: nút đếm trên thanh tên, chấm màu trên chính phòng có chuyện, và thẻ đầu tiên dưới văn phòng. Màn hình hẹp hơn 900 px thì thẻ đang chọn rời khỏi văn phòng, xuống nằm ngay bên dưới.

Máy quay luôn nhìn từ một hướng, góc nhìn hẹp (24 độ) và đứng xa, nên hình gần như chiếu trục đo: phòng nào cũng thấy bên trong, không phòng nào che phòng nào. Mỗi khung nhìn tự tính lùi ra bao xa cho vừa vùng sàn của nó, trừ phần bị thẻ đang chọn che; đổi cỡ cửa sổ thì tính lại.

**Bảng lệnh** (Ctrl K hoặc phím /): gõ là tìm, Enter là làm. Nó gom mọi thứ bấm được trên trang: xem một phòng ban hay một người, mọi nút trong thẻ của họ, chuyển ngăn việc, điều khiển camera. Gõ "tên người: việc" là giao việc ngay không rời bàn phím. Sau mỗi lệnh gửi lên máy host, một dòng kết quả hiện vài giây ở mép dưới.

## Quy tắc

- Không có gì giả ở bản trực tiếp. Thứ không đo được thì không vẽ.
- Mỗi cảnh báo kèm một hành động. Không có hành động thì kèm một câu chỉ cách xử lý.
- Trạng thái dùng ba mức nhất quán ở mọi nơi: chạy, chờ, tắt; điều cần để ý dùng ba mức: cần làm ngay, nên xem, ghi nhận. Màu không bao giờ là tín hiệu duy nhất, luôn có chữ.
- Một khái niệm một tên. "Việc" ở bảng điều hành, trong hộp thư và trong mã là cùng một thứ.
- Mô phỏng và trực tiếp dùng chung giao diện và chung hình dạng dữ liệu, để thứ thử trong mô phỏng là thứ sẽ chạy thật.
- Thẻ chỉ dùng cho thứ người ta xem riêng: một điều cần để ý, một Việc, thứ đang chọn, một số đo. Danh sách dùng hàng.
- Nhãn viết thường như câu, không viết hoa cả chữ.
- Lời giải thích không nằm trên đường đi của mắt: gập vào cuối trang. Ô trống thì nói bước tiếp theo.
- Nhật ký chỉ ghi chuyện của công ty: hồ sơ, việc, máy, sao lưu. Mã của trung tâm thay đổi không phải tin của công ty.

## Hình thức

Ý tưởng là **văn phòng nhìn từ trên xuống**, theo mẫu chủ chọn ngày 13/11/2026: nền sáng, sàn trắng, vách kính xanh, người và đồ đạc là khối màu đơn giản, cây là quả cầu xanh trên thân mảnh. Mỗi phòng ban có màu riêng, nhuộm nhẹ lên sàn phòng, áo của người trong phòng và màn hình trên bàn. Thẻ trắng bo góc, nút hình viên thuốc, nút đang chọn màu mực đậm. Màu mang nghĩa giữ nguyên ở mọi nơi: hồng là cần làm ngay, vàng là nên xem, xanh dương là đang làm, xanh lá là đã xong hoặc ổn.

Hình trong cảnh là mô hình có chi tiết chứ không phải khối trơn: người có chân, thân, hai tay có khuỷu, đầu, tóc; bàn có ngăn kéo, ghế có chân sao, màn hình có chữ chạy, cây nhiều tán, bóng đổ mềm xuống sàn. Cử động đi theo trạng thái thật, không trang trí suông: phòng đang chạy hay đang chờ thì người gõ phím, trên đầu có bóng ba chấm nhảy (thấy được cả khi nhìn toàn cảnh), thỉnh thoảng ngừng tay nhìn quanh; chưa có thì ghế trống; năm nhân viên cầm hồ sơ đi lại giữa các phòng qua cửa trước; phòng được gọi thì người vẫy tay; mỗi Claude đang chạy là một chú máy lơ lửng chớp mắt cạnh bàn; hồ sơ là tờ giấy vừa bay vừa xoay. Mọi hình dựng bằng mã trong `src/js/canh-3d.js`, không tải file mô hình từ ngoài, để trang chạy được khi máy host không có mạng.

Thứ gì dài thì gập lại để không chiếm chỗ: danh sách kỹ năng trong thẻ chỉ hiện một dòng đếm, bấm mới mở; mỗi kỹ năng một dòng lấy câu đầu của mô tả làm tên, bấm mới hiện tên thư mục và phần "dùng khi nào".

Nền sáng là mặc định, kể cả khi máy đặt nền tối; nút trên thanh tên đổi sang nền tối và trình duyệt nhớ lựa chọn. Cảnh 3D đổi bảng màu theo nền (`PAL` trong `src/js/canh-3d.js`).

Màu, cỡ chữ, bo góc, khoảng cách là biến trong `src/css/nen.css`; thành phần mới dùng biến, không gõ số. Chuyển động có nghĩa: vòng màu loang trên sàn khi một phòng có việc, chấm màu chạy dọc cáp khi có dữ liệu, hồ sơ là chấm bay về kho. Lúc mở trang các khối trượt vào một lần; tắt khi máy đặt giảm chuyển động.

## Nền tối kiểu trụ sở (từ 20/11/2026)

- Trang máy chủ mặc định mở ở nền tối; Bàn Việc (cổng 8766) vẫn mặc định nền sáng. Người dùng bấm nút đổi nền thì trang nhớ lựa chọn đó.
- Nền tối là đen ấm với viền mảnh và màu nhấn vàng đồng (`--brass`, `--accent` trong `src/css/nen.css`); cảnh 3D đổi theo ở `PAL` của `src/js/canh-3d.js`: sàn nâu tối, vách kính viền vàng, đèn ấm.
- Sân khấu văn phòng là ảnh trụ sở của bản thiết kế (`src/anh/tru-so.b64`: ảnh JPEG ghi dạng base64, `build.py` nhúng thẳng vào trang), không còn dựng cảnh WebGL: `ANH` trong `src/js/canh-3d.js` đưa trang đi lối "không có 3D" sẵn có. Nhãn của từng phòng ban và từng bàn là nút thật đặt lên ảnh theo toạ độ phần trăm (`HQ_CHO` trong `src/js/trang.js`), màu chấm theo trạng thái thật; bấm nhãn là mở trang chi tiết. Phòng hay bàn mới chưa có chỗ riêng trên ảnh thì vào chỗ dự phòng, hết chỗ thì gom vào nhãn "+n". Đổi ảnh thì đo lại toạ độ.
- Trang Tổng quan (`src/css/hq.css`): tên công ty nổi ở góc trên văn phòng, cột phải có Đang diễn ra và Trạng thái hệ thống, dưới văn phòng là bốn thẻ số liệu. Bốn thẻ và thẻ trạng thái dùng đúng số liệu của dải số đo và tình trạng từng toà; không có con số tự đặt ra.
- Bố cục theo bản thiết kế "Agent Company HQ" chỉ áp cho trang máy chủ, màn từ 1100 px: `trang.js` gắn lớp `hq` lên `<html>` khi trang không phải Bàn Việc (thêm `hq-mp` ở bản mô phỏng), mọi luật nằm sau `.hq` trong `src/css/hq.css`. Kích thước gốc đo trên bản thiết kế 1672x941: thanh bên 241, đầu trang 86, cột phải 306, hàng bốn thẻ cao 128, văn phòng cao `100vh - 265px`. Màn 1100 đến 1500 dùng cùng bố cục với ô tìm, thanh chọn khu và thẻ thu gọn.
- Ở Tổng quan của máy chủ ảnh trụ sở nằm gọn trong khung (không cắt), mép ảnh mờ dần vào nền; nhãn trên ảnh to nhỏ theo ảnh (`--k`) và theo chỗ đứng (`--s`, số thứ ba trong `HQ_CHO`). Trang Sơ đồ văn phòng vẫn phủ kín khung như trước.
- Nút tuỳ chọn hình người ở đầu trang (`#tk`) giữ nút đổi nền và đường sang bản mô phỏng; nút ở chân thanh bên (`#btn-tk`) mở mục Cần để ý.
- Phông chữ trang máy chủ là Nunito (nạp cùng đường với Be Vietnam Pro; không có mạng thì dùng Segoe UI).
- Không bịa số: thẻ Trạng thái hệ thống ghi "Chạy liên tục" kèm thời gian máy chủ đã chạy thay cho phần trăm uptime của bản thiết kế; ba dòng thành phần lấy đúng tình trạng sao lưu, đồng bộ và toà Điều hành.

## Bản thử sân khấu 3D (từ 20/11/2026)

Trang `van-phong/thu-3d.html`, máy chủ phục vụ ở `/thu-3d`. Mở thẳng thì là trang đứng riêng (có nút chạy thử mô phỏng). Từ đợt "sân khấu 3D", Tổng quan của trang máy chủ (màn từ 1100 px) nhúng trang này trong khung `#san-3d` với `?nhung=1`.

- Khung nằm trong `.tq-san`, trên sân khấu ảnh và dưới tên công ty, thanh chọn khu, nút phóng to thu nhỏ của trang chính. Khung vẽ xong khung hình đầu thì gọi `parent.__hq3d.sanSang()`, trang chính thêm lớp `co-3d` và ẩn sân khấu ảnh. Không tạo được WebGL thì khung gọi `hong()`; quá 12 giây không báo thì trang chính tự gỡ khung. Hai trường hợp đó sân khấu ảnh dùng như cũ.
- Dữ liệu đi một chiều từ trang chính sang khung: `veAnh` gom danh sách công ty, phòng ban, hạ tầng, bàn kèm trạng thái (đúng nguồn của các nhãn trên ảnh) và gọi `__thu3d.nhung({ds, snap, mp})`; `snap` là bản `/api/state` mới nhất. Khung nhúng không tự hỏi máy chủ.
- Thanh chọn khu của trang chính gọi `__thu3d.khu()`: Toàn cảnh, Điều hành (Điều phối và dãy phòng ban), Kho và hạ tầng, Khu làm việc. Nút phóng to, thu nhỏ gọi `__thu3d.phong()`. Toàn màn hình áp cho cả `.tq-san`.
- Mỗi phòng ban là một ô kính có bàn và màn hình, mỗi mục hạ tầng là một ô có tủ máy; dải đèn trên vách là trạng thái thật (sẵn sàng sáng ấm, đang chạy sáng hơn và thở nhẹ, chưa cài gần tắt, lỗi có chấm đỏ nhỏ). Có 12 chỗ ô và 6 chỗ bàn; thừa thì ghi "+n mục khác".
- Bấm một ô hay một bàn: máy quay tới gần, mở bảng thông tin trong khung; nút "Mở trang chi tiết" gọi `parent.__hq3d.mo(id)`, tức là bấm đúng nhãn cũ của mục đó.
- Trang Sơ đồ văn phòng, màn hẹp và Bàn Việc không nhúng khung.

- Một file viết tay, không qua `build.py`. Chỉ dùng `three.min.js` và `OrbitControls.js` trong `vendor`. Quầng sáng quanh đèn và tối bốn góc là vài lượt vẽ tự viết ngay trong trang.
- Ba khu dựng thật: Điều phối trung tâm (bàn tròn dưới vòng đèn), Agent Workspace (mỗi bàn một Agent: đèn bàn và màn hình là cách bàn báo trạng thái), Tài liệu Drive (kệ hồ sơ, bảng tình hình, cổng nhận). Không có nhân vật.
- Máy quay chỉ có các góc cố định (toàn cảnh, ba khu, từng bàn) và bay mượt giữa chúng; không tự xoay. Người dùng kéo để nhìn quanh trong giới hạn.
- Chuyển động nền chỉ gồm bụi trong nắng, vòng đèn thở nhẹ, cây lay rất nhẹ, nắng xê dịch chậm. Mọi chuyển động về công việc gắn với `/api/state`: việc mới thì Điều phối sáng và một vệt sáng chạy theo nẹp đồng tới bàn; việc đang làm thì đèn bàn và màn hình bật; việc xong thì vệt sáng quay về; phòng Tài liệu Drive bận thì tài liệu đi từ cổng vào kệ. Hệ thống rảnh thì văn phòng yên.
- Không nối được máy chủ (mở bằng file) thì trang là bản mô phỏng: bàn tên A, B, C, nhãn "Mô phỏng". Nút "Chạy thử (mô phỏng)" luôn ghi rõ là mô phỏng, kể cả khi trang đang đọc việc thật; chỉ lúc chạy thử máy quay mới tự dẫn đường.
- Giảm hiệu ứng: bỏ bụi, bóng đổ động, hậu kỳ, bay máy quay và vệt sáng; trạng thái vẫn đổi đúng. Tự bật khi `prefers-reduced-motion` hoặc khi máy chạy dưới 24 khung hình mỗi giây vài giây liền. Lúc yên trang vẽ 30 khung hình mỗi giây, tab ẩn thì dừng vẽ, mật độ điểm ảnh tối đa 1.5.
- Không tạo được WebGL hoặc mất ngữ cảnh WebGL thì hiện ảnh tĩnh của trụ sở kèm một dòng báo.

## Khung mới của trang máy chủ (từ 20/11/2026)

Trang máy chủ ở nền tối khoác lớp `tc` trên `<html>` (bản mô phỏng thêm `tc-mp`). Mọi luật của khung nằm trong ba file `css/tc-khung.css`, `css/tc-cot.css`, `css/tc-so.css`, đều viết dưới `.tc`, nên Bàn Việc, nền sáng và lớp `hq` cũ không đổi gì.

- Bộ màu cố định: nền `#17191C`, mặt `#292C30`, mặt nổi `#34373C`, nhấn `#B99B70`, chữ `#E9E5DE` và `#A8A7A3`, tốt `#739A85`, cảnh báo `#C5A16C`, lỗi `#C96D72`. Chữ giao diện là Be Vietnam Pro; riêng tên công ty ở thanh bên dùng Cormorant Garamond. Ngoài phần khung (thanh bên, đầu trang, Tổng quan), chữ báo lỗi và báo tốt dùng sắc sáng hơn của chính hai màu đó (`#D9898D`, `#86AD98`) để đủ tương phản 4.5:1 trên mặt `#292C30`.
- Khi nào khoác: `TC = trang máy chủ và nền tối và localStorage bls-khung khác "cu"`. Mở trang với `?khung=cu` thì về lớp `hq` như trước (đường quay lui, trình duyệt nhớ), `?khung=moi` dùng lại khung mới. Lần đầu có khung mới, trang bỏ lựa chọn nền đã lưu để nền than chì là mặc định; sau đó nút Đổi nền vẫn dùng như trước, nền sáng là giao diện sáng cũ.
- Thanh bên: nút `#btn-gon` thu gọn còn 68 px (chuột, bàn phím, chạm), nhớ trong `bls-gon`. Thu gọn thì tên mục hiện cạnh biểu tượng khi rê chuột hoặc khi bàn phím đi tới. Màn từ 1100 đến 1180 px tự thu gọn; mở ra thì thanh bên nổi trên nội dung, bấm lớp che `#tc-che` hoặc Esc để đóng. Chân thanh bên có bảng `#may-dl`: đã chạy, đồng bộ, cần để ý (cùng số liệu với thẻ Trạng thái hệ thống).
- Tổng quan là một lưới vừa khít màn hình: sân khấu ở trên, dải bốn chỉ số ở dưới, cột phải chạy suốt chiều cao. Cột phải có ba khối: "Agent đang chạy tác vụ" (`#tq-ag`), "Hoạt động trực tiếp" (dòng thời gian, nút theo loại nguồn lấy từ `data-l` của từng dòng nhật ký), "Trạng thái hệ thống".
- Ba con số dễ lẫn được ghi riêng: "đang chạy tác vụ" là số trợ lý đang có việc ở trạng thái đang làm; "đang bật" là số trợ lý còn báo tín hiệu (`active`), có thể đang chờ việc; "AI-Assistant đang online" là số trợ lý ở các bàn có máy đang kết nối trên tổng số trợ lý. Cách tính từng số không đổi so với trước.
- Sân khấu 3D nhúng với `?nhung=1&vo=tc`: nền và lớp giao diện của sân khấu (nhãn, công tắc, bảng thông tin) theo bộ màu của khung; cảnh three.js giữ nguyên. Ở chế độ này nhãn có ba dạng: tên khu vực chính luôn hiện đủ; bàn và phòng ban là chấm biểu tượng, hiện đủ tên khi rê chuột, khi bàn phím đi tới, khi được chọn, khi bàn đang làm việc hoặc khi máy quay ở đúng khu. Nhãn tự tránh nhau và không bị mép khung cắt. Trang chính gọi thêm `__thu3d.roNhan(id, bật)` và `toiBan()` từ khối Agent đang chạy tác vụ.
- Không có WebGL thì sân khấu ảnh dùng như cũ bên trong lưới mới.
- Một sân khấu, hai ngữ cảnh: Tổng quan và Sơ đồ văn phòng dùng chung một khung `#san-3d`, tức một cảnh three.js, một bộ vẽ, một vòng lặp. Đổi trang thì khung được dời sang ô sân khấu của trang kia bằng `moveBefore` (không tải lại, không dựng cảnh mới), rồi trang gọi `nguCanh('tq' | 'sodo')`: Tổng quan nhìn toàn cảnh để theo dõi trợ lý, nhãn bàn và phòng ban ở dạng chấm gọn, bấm bàn thì mở bảng nhỏ của sân khấu; Sơ đồ văn phòng dùng góc toàn cảnh cao hơn, nhãn hiện đủ tên, bấm bàn hay phòng thì máy quay bay tới và thẻ chi tiết sẵn có của trang (cột phải, đủ nút theo quyền như trước) mở mục đó, chọn ở trang thì sân khấu cũng bay tới, và thao tác "Hướng camera tới bàn này" của thẻ đưa máy quay của sân khấu về lại bàn đó. Dải bốn chỉ số, thanh chọn khu, nút phóng to, thu nhỏ và toàn màn hình của trang Sơ đồ giữ nguyên, nằm trên sân khấu. Sang trang không có sân khấu thì trang gọi `ngung(true)`: vòng lặp nghỉ hẳn (không vẽ, không xin nhịp), dữ liệu vẫn được đẩy vào cảnh 3 giây một lần nên khi hiện lại là đúng trạng thái. Trình duyệt chưa có `moveBefore` (Chrome trước 133) hoặc không có WebGL thì Sơ đồ văn phòng dùng sân khấu ảnh như trước. Đổi qua lại giữa hai trang không chạy hiệu ứng vào trang (lớp `lien`), và hiệu ứng vào của hai trang này trong khung mới chỉ mờ dần, không trượt, để thanh cuộn không chớp lên làm sân khấu co giãn.


## DNA chung và Bản đồ công ty (B38, từ 03/12/2026)

Giao diện máy chủ được làm lại theo kiểu "cả công ty trên một tấm bản đồ"; Bàn Việc theo sau với bản đồ của một bàn (B24-DNA). Hai bên đọc chung một tệp token: `van-phong/src/css/dna.css`.

- Màu: nền đen than (`--dna-nen`, `--dna-the`), chữ trắng ngà (`--dna-chu`), viền mờ (`--dna-vien`). Mỗi phòng hay nhóm trợ lý một màu nhấn `--dna-p1` tới `--dna-p8`, theo thứ tự nút. Trạng thái: `--dna-ok`, `--dna-cho`, `--dna-loi`, `--dna-tat`.
- Chữ: nhãn khu và tên phòng VIẾT HOA giãn chữ (`.dna-nhan`); số lớn (`.dna-so`); giờ trong nhật ký dùng chữ đơn cách.
- Thành phần: thẻ viền mờ (`.dna-the`), chip có chấm trạng thái (`.dna-chip`, chip nét đứt là chưa nối), bảng nhật ký (`.dna-bang`), nút viên thuốc (`.dna-nut`).
- Bản đồ máy chủ: Đầu vào trên cùng; đồ thị toả tia ở giữa (đầu não ở tâm, mỗi nút một nhóm trợ lý theo vai, nút KB là kho tri thức; chùm điểm là trợ lý thật, điểm nhỏ là kỹ năng thật; sáng là bàn đang trực, mờ là vắng, đỏ là lỗi); thẻ nhóm hai bên có mũi tên màu chỉ vào tâm; dưới là Số liệu, Cần anh duyệt, Nhật ký, Kho tri thức. Không số mẫu: thiếu dữ liệu thì ghi chưa có.
- Chuyển động: chỉ khi có việc thật (nút nhóm có việc đang làm, phòng vừa có sự kiện trong một phút); máy yếu (≤ 2 nhân hay `?giam=1`) và người dùng xin bớt chuyển động thì đứng yên.
- Không đường quay về: cờ `GIAO_DIEN_HOST_MOI` chỉ để phát hành từng bước; bật rồi thì gỡ màn cũ và xoá cờ.
