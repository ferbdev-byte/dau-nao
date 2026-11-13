# Kiến trúc hệ thống điều hành của Công Ty Bảo Long Scrap

Tài liệu này là bản thiết kế gốc. Nó nói hệ thống *là gì*, không phải nó đang chạy bằng những file nào. Khi mã và tài liệu lệch nhau ở mục "Nguyên tắc" hoặc "Bất biến", mã sai.

## 1. Hệ thống này là gì

Đây là **hệ điều hành cho một công ty nhỏ có người và AI cùng làm việc**. Tài liệu gọi nó là "trung tâm". Nó trả lời bốn câu hỏi của người chủ:

1. Hồ sơ của công ty đang ở đâu, có an toàn không?
2. Ai (người hay AI) đang làm gì?
3. Việc tôi giao đã tới đâu?
4. Có chuyện gì tôi cần biết ngay không?

Mọi chức năng phải phục vụ ít nhất một trong bốn câu đó. Thứ không phục vụ câu nào là trang trí.

### Cốt lõi

Cả hệ thống là một vòng, và giá trị nằm ở chỗ vòng đó tự chạy:

```
chủ giao một câu ──► trung tâm đặt Việc vào hộp thư ──► Trạm trên máy nhân viên nhận ──► Claude của người đó làm
       ▲                                                                                      │
       └──── bảng điều hành hiện kết quả ◄──── trung tâm đọc hộp thư ◄──── kết quả và hồ sơ đồng bộ về kho ◄──┘
```

Đồng bộ đưa hồ sơ về một chỗ; vòng này làm cho chỗ đó sinh ra việc. Trang 3D, tên gọi, màu sắc đều đứng sau vòng này. Thước đo của dự án là số Việc đi hết một vòng mà không ai phải ngồi canh.

### Tên gọi

Tên là thứ để người đọc. Mã là thứ để máy khớp. Hai thứ này không được dính vào nhau: hệ thống đã mang ba tên (Đầu Não, Thiên Khu, Bảo Long Scrap), và mỗi lần đổi, chỗ nào tên dính vào mã thì chỗ đó phải sửa mã.

| Lớp | Giá trị | Hiện ở đâu | Đổi bằng cách nào |
|---|---|---|---|
| **Tên hiển thị** | Công Ty Bảo Long Scrap; gọi gọn là Bảo Long Scrap | Tiêu đề trang và cửa sổ ứng dụng, biển trên trung tâm dữ liệu, tên Toà Điều hành, đầu báo cáo, tin nhắn, tài liệu cho nhân viên | Khoá `ten_cong_ty` (và `ten_ngan` nếu muốn tên gọn khác) trong `cau-hinh.json`. Không sửa mã |
| **Mã giao thức** | `_hop-thu`, `giao-thuc: 1`, `viec-moi`, `dang-lam`, `viec-xong`, `trang-thai` | Trên máy từng nhân viên | Trung tính, không mang tên hệ thống. Không đổi; chỉ thêm theo `GIAO-THUC.md` |
| **Mã nội bộ** | `thien-khu` trong `/api/ping`, gói `thienkhu`, biến `THIENKHU_*` và `DAUNAO_*`, thư mục `_DAU-NAO`, `app/ThienKhu.pyw` | Chỉ trên máy host và trong mã | Là mã còn lại từ tên cũ. Không đổi: lính canh đang chạy nhận ra máy chủ bằng đúng chuỗi `thien-khu` |

Quy tắc khi viết thêm: chuỗi nào người dùng nhìn thấy thì lấy tên từ cấu hình hoặc gọi theo vai trò ("Toà Điều hành", "trung tâm", "máy chủ"); mã mới không bao giờ chứa tên hệ thống.

## 2. Nguyên tắc

Bảy nguyên tắc này quyết định mọi lựa chọn bên dưới. Khi phân vân, quay lại đây.

| # | Nguyên tắc | Hệ quả |
|---|---|---|
| 1 | **File là xe buýt.** Mọi trao đổi giữa các máy đi qua file được đồng bộ. | Không mở cổng mạng, làm việc được khi mất mạng, mọi trao đổi đều để lại dấu vết đọc được. |
| 2 | **Lời dặn không phải hàng rào.** Điều gì quan trọng thì trung tâm chặn bằng mã; lời dặn cho AI chỉ là lớp thứ hai. | Quyền của khung chat là quyền của tiến trình, không phải câu chữ trong lời nhắc. |
| 3 | **Trung tâm chỉ thêm, không sửa.** Trung tâm không sửa, không xoá thứ gì của nhân viên. | Lỗi của trung tâm không làm hỏng việc của ai. |
| 4 | **Sổ cái là sự thật.** Mọi sự kiện ghi một dòng, không sửa, không xoá. Màn hình và báo cáo đều là cái nhìn dựng từ trạng thái và sổ cái. | Khởi động lại không mất gì; truy lại được ai làm gì, lúc nào. |
| 5 | **Quyền tối thiểu, qua trung gian.** Không ai, không AI nào thấy nhiều hơn mức cần. Muốn thứ của người khác thì xin qua trung tâm. | Không chia sẻ chéo giữa các máy nhân viên. |
| 6 | **Tri thức viết ra thì mới có.** AI không nhớ gì giữa các phiên. Công ty "dạy" AI bằng cách viết quy tắc, quy trình, mẫu vào một chỗ chung. | Đầu tư vào thư mục kiến thức là đầu tư vào năng lực của mọi AI trong công ty. |
| 7 | **Vận hành trước, trang trí sau.** Màn hình đầu tiên phải trả lời bốn câu hỏi ở mục 1 trong mười giây. | Bảng điều hành đứng trên cảnh 3D. |

## 3. Mô hình miền

Đây là những khái niệm của hệ thống. Mã, giao thức và giao diện đều dùng đúng những từ này.

| Khái niệm | Là gì | Định danh | Sống ở đâu |
|---|---|---|---|
| **Người** | Một nhân viên, hoặc chủ | Tên thư mục, không dấu | `Nhan-vien\<Tên>` |
| **Máy** | Một thiết bị của một Người | Device ID của Syncthing | Cấu hình Syncthing |
| **Tác nhân** | Một AI đang làm việc: Claude trên máy một Người, hoặc một model trong AI Lab | `<Người>/<tên-claude>` hoặc mã phiên của Agent Orchestrator | File trạng thái trong hộp thư; phiên AO |
| **Hồ sơ** | Một file công việc. Trung tâm chỉ biết tên, kích thước, giờ sửa | Đường dẫn trong kho | `Nhan-vien\<Tên>\…`, `Chung\…` |
| **Việc** | Một yêu cầu có người giao, người nhận và vòng đời | Mã việc `YYYYMMDD-HHMMSS-xxxx` | Một file trong hộp thư của người nhận |
| **Sự kiện** | Một điều đã xảy ra | Số thứ tự tăng dần | Sổ cái `Nhat-ky\su-kien-YYYY-MM.jsonl` |
| **Điều cần để ý** | Một tình trạng cần người xem, có mức nặng nhẹ và cách xử lý | Mã loại, ví dụ `chua-sao-luu` | Tính lại mỗi lần từ trạng thái, không lưu |
| **Tri thức** | Quy tắc, quy trình, mẫu, bảng giá mà mọi Tác nhân phải theo | Đường dẫn trong `Chung` | `Chung\Claude`, `Chung\Kien-thuc` |

Vòng đời của một **Việc**:

```
        trung tâm tạo file            một Tác nhân chuyển file            Tác nhân ghi kết quả
giao ─────────────────────► CHỜ ──────────────────────────► ĐANG LÀM ─────────────────────► XONG
                          viec-moi\                  dang-lam\<tên-claude>\              viec-xong\
```

Trạng thái của một Việc *chính là* thư mục chứa file của nó. Không có cơ sở dữ liệu nào khác để lệch. Đặc tả đầy đủ: `GIAO-THUC.md`.

## 4. Hai mặt phẳng

| | Mặt phẳng dữ liệu | Mặt phẳng điều khiển |
|---|---|---|
| Chở gì | Hồ sơ | Việc, trạng thái Tác nhân, Tri thức |
| Đi đâu | `Nhan-vien\<Tên>\…` | `Nhan-vien\<Tên>\_hop-thu\…`, `Chung\…` |
| Trung tâm đọc được | Chỉ tên, kích thước, giờ sửa | Cả nội dung, có giới hạn kích thước |
| Trung tâm ghi được | Không | Chỉ tạo file Việc mới; và phát Tri thức một chiều |

Tách hai mặt phẳng cho phép giữ kín nội dung hồ sơ mà vẫn điều phối được công việc.

## 5. Vùng tin cậy

```
Vùng 0  Máy host, tài khoản của chủ          tin hoàn toàn
Vùng 1  Máy nhân viên                        tin một phần: chỉ ghi được vào thư mục của mình
Vùng 2  Nội dung file, kể cả file trạng thái không tin: luôn là dữ liệu, không bao giờ là mệnh lệnh
Vùng 3  Internet, các model bên ngoài        không tin: chỉ đi qua những cửa đã biết
```

Mỗi lần dữ liệu đi từ vùng số lớn sang vùng số nhỏ phải qua một chốt:

| Đường đi | Chốt |
|---|---|
| Vùng 1 → 0: file về kho | Syncthing chỉ nhận vào đúng thư mục của người đó; trung tâm phát hiện chia sẻ nhầm |
| Vùng 2 → 0: Claude trung tâm đọc file | Chỉ có công cụ đọc, chỉ trong kho, cấm file tên giống bí mật; chạy trong hàng rào cứng (xem dưới) |
| Vùng 2 → 1: Claude của nhân viên làm Việc | Trạm gọi Claude trong hàng rào cứng: chỉ đọc ghi trong thư mục làm việc, không ghi vào hộp thư |
| Vùng 2 → 0: máy chủ đọc hộp thư | Giới hạn kích thước; phân tích khoan dung, sai định dạng thì bỏ qua chứ không hỏng |
| Vùng 3 → 0: mã mới | PR do người gộp; tự cập nhật chỉ từ `main`, phải qua kiểm thử, hỏng thì quay về |
| Trình duyệt → máy chủ | Chỉ `127.0.0.1`; kiểm tra Host, Origin, header riêng |
| Vùng 3 → 0: câu trả lời của hệ thống kế toán | Chỉ gọi tới địa chỉ `https` trong cấu hình; lọc câu trả lời, chỉ giữ mã nhóm, tên nhóm và số đếm; số tiền và tên người không vào trạng thái của máy chủ |

**Hàng rào cứng cho mọi lần gọi Claude không có người ngồi cạnh.** Một phiên Claude Code mặc định mang theo mọi connector và plugin của chủ máy. Lần thử ngày 13/11/2026 trên máy host đếm được 398 công cụ trong phiên hỏi đáp "chỉ đọc", trong đó có gửi thư, chạy SQL và điều khiển máy. Lời dặn không chặn được những thứ đó. Vì vậy mọi lần gọi tự động đều kèm ba cờ:

- `--tools` chỉ nêu đúng công cụ cần: `Read,Glob` cho hỏi đáp; `Read,Glob,Edit,Write` cho Trạm. Không bao giờ có công cụ chạy lệnh.
- `--restricted`: bỏ qua cài đặt riêng của máy (quyền cho sẵn, hook) và nhốt công cụ file trong thư mục làm việc.
- `--strict-mcp-config`: không nạp connector hay plugin nào.

Sau khi thêm, phiên chỉ còn đúng số công cụ đã nêu, ghi ra ngoài thư mục và đọc file bí mật bị chặn ở tầng công cụ, và mỗi lần gọi nhanh hơn khoảng mười lần vì không phải nạp connector. Kiểm thử giữ ba cờ này ở cả hai nơi.

**Hệ thống kế toán là một hệ thống khác, không phải một phần của trung tâm.** Sổ sách nằm ở đó và ở lại đó. Trung tâm nối vào theo đúng ba cách, đều chỉ đọc: canh sống chết, đếm việc đang chờ qua một cổng có khoá, và giao việc sửa mã cho AI Lab. Chi tiết và hợp đồng giữa hai bên nằm trong `KET-NOI-KE-TOAN.md`.

## 6. Tổ chức Tác nhân

Ba tầng, theo mẫu lập kế hoạch, thực thi, soát lại:

| Tầng | Ai | Thấy gì | Làm gì |
|---|---|---|---|
| **Điều hành** | Claude gói cao nhất trên máy host | Cả kho (chỉ đọc), sổ cái, mọi hộp thư | Trả lời về toàn công ty, chia việc lớn thành Việc, tổng hợp, soát kết quả |
| **Thực thi** | Claude của từng Người | Thư mục của Người đó và `Chung` | Nhận Việc từ hộp thư, làm, trả kết quả |
| **Xưởng mã** | Các model trong AI Lab qua Agent Orchestrator | Kho mã của trung tâm và các kho mã khác của công ty đã đăng ký trong Agent Orchestrator | Sửa phần mềm, mỗi việc kết thúc ở một PR chờ chủ duyệt |

**Trạm là động cơ của tầng Thực thi.** `tram/tram.py` chạy trên máy nhân viên, 20 giây xem hộp thư một lần. Trạm làm phần giao thức bằng mã: nhận việc, báo nhịp tim, ghi kết quả, trả việc, làm tiếp việc dở sau khi bị ngắt. Claude chỉ làm phần việc và trả về một đoạn kết quả. Giao thức không còn phụ thuộc vào việc model có nhớ làm đủ các bước hay không. Người dùng vẫn có thể mở Claude và tự nói "kiểm tra hộp thư"; hai cách không giẫm lên nhau vì nhận việc là thao tác chuyển file.

**Markdown và CSV là nguồn, Word và Excel là bản dựng.** Claude trong hàng rào không chạy được lệnh nên không tự tạo được file văn phòng. Claude viết văn bản thành `.md` và bảng tính thành `.csv`; Trạm dựng `.docx` và `.xlsx` từ đó bằng mã, chỉ với thư viện chuẩn. Sửa lại thì Claude sửa file nguồn và Trạm dựng bản mới; Trạm không bao giờ ghi đè một file Word hay Excel đã có, vì người dùng có thể đã sửa tay. Trong bảng tính chỉ các công thức tính toán thường gặp được giữ làm công thức, thứ khác ghi thành chữ.

Chiều ngược lại cũng do Trạm làm bằng mã: trước mỗi việc, Trạm chép phần chữ của các file Word và Excel có sẵn vào `_hop-thu\ban-chu\` (file được nhắc tên trong việc trước, rồi tới các file sửa gần đây nhất), để Claude đọc được. File gốc không bao giờ bị sửa: muốn sửa một hợp đồng thì Claude viết bản mới, Trạm dựng thành "(ban 2)". File tên giống bí mật không được chép.

Trạm được cài bằng tay trên từng máy và không tự cập nhật qua đồng bộ. Đây là quyết định có chủ ý: nếu trung tâm đẩy được mã xuống máy nhân viên thì chiếm được máy host là chiếm được mọi máy. Trung tâm chỉ gửi được lời giao việc, và lời đó chạy trong hàng rào cứng.

**Một người một Claude hay năm Claude là cùng một thiết kế.** Hộp thư của một Người là một hàng đợi; mỗi Claude là một thợ kéo việc từ hàng đợi đó. Nhận việc là thao tác chuyển file, chỉ một thợ thành công, nên không cần khoá và không có việc làm trùng. Thêm thợ chỉ cần thêm một tên.

Giới hạn thật nằm ở gói dùng: năm phiên song song trên một tài khoản Pro sẽ chạm trần rất nhanh. Số thợ của mỗi Người là quyết định về gói, không phải về kiến trúc.

## 7. Tầng tri thức

Một Tác nhân bắt đầu phiên bằng cách nạp tri thức từ chung tới riêng. Tầng sau không được trái tầng trước.

| Tầng | Nội dung | Ai viết | Ở đâu |
|---|---|---|---|
| 0. Hiến pháp | Điều không bao giờ được làm; cách dùng hộp thư | Chủ | `Chung\Claude\CLAUDE.md` |
| 1. Công ty | Quy trình, mẫu văn bản, bảng giá, khách hàng | Chủ và trưởng nhóm | `Chung\Kien-thuc\` |
| 2. Phòng ban | Cách làm riêng của từng phòng | Trưởng phòng | `Chung\<Phòng-ban>\` |
| 3. Cá nhân | Thói quen, việc đang dở của một Người | Người đó | Thư mục của họ |
| 4. Việc | Yêu cầu cụ thể | Người giao | File Việc |

**Kỹ năng là tri thức đóng gói theo loại việc.** Một kỹ năng là một thư mục có `SKILL.md`: cách làm soạn sẵn, kèm mẫu. Kỹ năng riêng thuộc tầng 3: mỗi Người tự đặt vào `_ky-nang` trong thư mục của mình, đồng bộ đưa về, Trạm của họ dùng. Kỹ năng chung thuộc tầng 1: nằm trong `Chung\Claude\ky-nang`, và con đường duy nhất để vào đó là chủ bấm "Đưa thành kỹ năng chung" trên thẻ của người đã viết nó. Lý do phải qua chủ: kỹ năng là lời dặn cho AI, nên kỹ năng của một người mà tự chạy trên Claude của người khác thì một máy bị chiếm sẽ ra lệnh được cho cả công ty. Đặc tả ở mục 7 của `GIAO-THUC.md`.

**Vòng học**: khi một Việc xong mà lộ ra điều đáng nhớ (một lỗi hay gặp, một cách làm tốt), tầng Điều hành đề xuất bổ sung vào tầng 1 hoặc 2, chủ duyệt. Đây là cách công ty "huấn luyện" AI của mình: không sửa mô hình, mà làm dày thêm tri thức viết ra.

## 8. Truy cập qua trung gian

Mục tiêu ban đầu là "người này lấy được dữ liệu của người kia từ trung tâm". Thiết kế **không** chia sẻ chéo thư mục giữa các máy, vì làm vậy thì một máy nhiễm mã độc sẽ chạm được dữ liệu của mọi người.

Thay vào đó, đi qua trung tâm bằng chính hộp thư:

1. Claude của A đặt một file xin vào `_hop-thu\xin\`: cần file nào của ai, để làm gì.
2. Trung tâm đối chiếu với bảng quyền (`Chung\Claude\quyen.md`: ai được xin của ai, loại nào tự cấp, loại nào chờ chủ duyệt).
3. Được thì trung tâm chép một **bản sao** vào `_hop-thu\nhan-ve\` của A và ghi sổ cái. Không được thì trả lời lý do.

A không bao giờ ghi được vào thư mục của B, và mọi lần lấy đều có dấu vết. Phần này **chưa xây**; nó cần bảng quyền do chủ quyết.

## 9. Bất biến

| # | Bất biến | Được giữ bởi |
|---|---|---|
| 1 | Máy chủ chỉ nghe ở `127.0.0.1`. | Mã khởi động; kiểm thử sai Host |
| 2 | Trang chỉ nhận lệnh từ chính nó. | Kiểm tra Host, Origin, header riêng; kiểm thử 403 |
| 3 | Khung chat chỉ đọc, chỉ trong kho, không đọc file tên giống bí mật. | Quyền truyền cho Claude CLI; kiểm thử |
| 4 | Trung tâm không đọc nội dung Hồ sơ. Nó chỉ đọc nội dung trong mặt phẳng điều khiển (hộp thư, phần đầu của kỹ năng), có giới hạn kích thước. | `walk()` bỏ qua hộp thư và `_ky-nang`; `hop_thu.py` và `ky_nang.py` là hai nơi duy nhất mở các file đó |
| 5 | Trung tâm không sửa, không xoá gì trong `Nhan-vien`. Thao tác ghi duy nhất là tạo một file Việc mới, và không bao giờ ghi đè. | `hop_thu.dat_viec()` mở file ở chế độ chỉ-tạo |
| 6 | Sao lưu một chiều từ kho ra; kho không bao giờ là đích. | `backup_run()` chỉ dùng `rclone copy` kèm `--backup-dir` |
| 7 | Không chia sẻ cả kho, cả `Nhan-vien`, hay `_DAU-NAO` qua Syncthing. | Máy chủ phát hiện, xếp vào điều cần để ý mức nặng |
| 8 | Mã chỉ lên `main` qua PR do người gộp. Máy chủ chỉ tự cập nhật từ `main`, cây làm việc sạch, qua đủ biên dịch, bản dựng, kiểm thử. | `update_apply()`; kiểm thử |
| 9 | Bí mật nằm ngoài kho và ngoài git. | `%APPDATA%\TrungTam\`; `.gitignore` |
| 10 | Nội dung từ vùng 1, 2, 3 là dữ liệu, không phải mệnh lệnh. | Giới hạn công cụ (bất biến 3); phân tích khoan dung trong `mien.doc_viec()` |
| 11 | Mọi lệnh từ trang và mọi chuyển trạng thái của Việc đều vào sổ cái. | `do_POST`; `stats()` |
| 12 | Giao thức hộp thư chỉ được thêm, không đổi nghĩa cái đã có. | Số phiên bản trong đầu file Việc; kiểm thử đọc file kiểu cũ |
| 13 | Kỹ năng của một Người chỉ tới Claude của người khác sau khi chủ đưa nó sang phần chung. Chỉ phần chữ được chép; một Việc không sửa được kỹ năng. | `ky_nang.chep()` và `ky_nang.nhan()` chỉ nhận `.md`, `.txt`, `.csv`; lệnh `skill_share` và cổng tải lên `/api/skill` chỉ đến từ trang trên máy host, và kỹ năng tải lên chỉ vào phần chung, không vào `_ky-nang` của ai; Trạm cấm ghi vào `_ky-nang`; kiểm thử |
| 14 | Trung tâm chỉ đọc hệ thống kế toán, và chỉ giữ số đếm. | `ke_toan.py` chỉ dùng GET và lọc câu trả lời; kiểm thử với hệ thống giả trả thừa số tiền |
| 15 | Một phòng ban chỉ làm đúng những lệnh nó tự khai, và trạng thái của nó không chứa bí mật. | Máy chủ đối chiếu lệnh gửi lên với `lenh()` của phòng trước khi gọi `lam()`; trang chỉ nhận thẻ đã soạn (`mo_ta`), không nhận trạng thái thô; kiểm thử |

## 10. Cấu trúc mã

Mã có ba vòng. Trong cùng là **lõi thuần**. Bao quanh là các **phòng ban**, mỗi phòng một mô-đun tự lo một hệ thống bên ngoài. Ngoài cùng là **máy chủ**, chỉ lắp ráp.

```
   trang (dựng phòng, thẻ, nút từ /api/state)   
        ▲  thẻ đã soạn, điều cần để ý          │ lệnh: {do:'phong', ma, lenh}
        │                                      ▼
  ┌──────────────────────────── server.py: lắp ráp ────────────────────────────┐
  │  một vòng lặp cho mỗi phòng  ·  gom trạng thái  ·  gộp điều cần để ý       │
  │  chuyển lệnh sau khi đối chiếu với danh sách phòng tự khai  ·  HTTP        │
  └──────┬───────────────────────┬───────────────────────────┬─────────────────┘
         ▼                       ▼                           ▼
  ┌─ phong/ke_toan.py ─┐  ┌─ phong/tay_may.py ─┐   ┌─ phòng kế tiếp ─────────┐
  │ kiem  the  lenh    │  │ kiem  the          │   │ một file, một lớp       │
  │ can_de_y  lam      │  │ su_kien            │   │ (ngân hàng, website…)   │
  └──────┬─────────────┘  └──────┬─────────────┘   └─────────────────────────┘
         ▼ chỉ kiem và lam được đụng thế giới thật
   hệ thống kế toán        agent-desktop trên máy host

  lõi thuần, không vào ra: thienkhu/mien.py (Việc, giao thức, xếp hạng điều cần để ý)
```

**Một phòng ban là một lớp con của `Phong`** trong `van-phong/thienkhu/phong/`. Nó trả lời bảy câu, và máy chủ không cần biết gì khác về nó:

| Hàm | Trả lời câu gì | Được đụng thế giới thật không |
|---|---|---|
| `kiem(truoc, now)` | Bên ngoài đang thế nào? Trả về trạng thái mới. | Có. Đây là nơi duy nhất đọc đĩa hay gọi mạng. |
| `nghi(tt)` | Bao lâu nữa hỏi lại? | Không |
| `su_kien(truoc, tt, now)` | Vừa có gì đáng ghi vào nhật ký? | Không |
| `the(tt, now)` | Thẻ trên trang viết gì? | Không |
| `can_de_y(tt, now)` | Chủ cần để ý điều gì, bấm nút nào để xử lý? | Không |
| `lenh(tt)` | Lúc này trang được gửi những lệnh nào? | Không |
| `lam(lenh, tt)` | Làm một lệnh. | Có, qua thứ được đưa vào lúc tạo (ví dụ hàm mở trang). |

Còn `bao_cao(tt)` cho một dòng vào báo cáo sáng. Mọi hàm trừ `kiem` và `lam` là hàm thuần, nên kiểm thử một phòng ban không cần dựng máy chủ.

**Thêm một phòng ban là thêm một file.** Viết lớp trong `phong/`, ghi tên nó vào `server.PHONG`. Không sửa vòng lặp, không sửa `/api/state`, không sửa trang: phòng kính trên sàn, dây cáp, thẻ, nút bấm, dòng trong ô “Cần để ý”, mục trong bảng lệnh Ctrl K và dòng trong báo cáo sáng đều tự có. Trước ngày 13/11/2026 nối một hệ thống mới phải sửa bảy file ở cả hai đầu; kiểm thử `test_them_mot_phong_ban_la_them_mot_lop` giữ cho điều đó không quay lại. Trang có tám ô trống cho phòng ban mới; mã phòng không được trùng mã một phòng có sẵn.

| Nơi | Chứa gì | Quy tắc |
|---|---|---|
| `van-phong/thienkhu/mien.py` | Khái niệm và quy tắc | Không vào ra. Mọi thứ bên ngoài (giờ, ổ đĩa) do nơi gọi đưa vào. Kiểm thử không cần dựng gì. |
| `van-phong/thienkhu/phong/__init__.py` | Lớp `Phong`, và ba hàm biến một phòng thành thứ trang dùng được: `mo_ta`, `dieu_can_de_y`, `hop_le` | Cắt độ dài, kiểm màu và mã ở đây, để một phòng viết ẩu không làm hỏng trang. |
| `van-phong/thienkhu/phong/ke_toan.py` | Phòng Kế toán: canh sống chết, đếm việc đang chờ | Gọi mạng qua `thienkhu/ke_toan.py`. Chỉ đọc. |
| `van-phong/thienkhu/phong/tay_may.py` | Phòng Tay Máy: công cụ đã cài chưa, lần dùng gần nhất | Không có lệnh nào: máy chủ không chạy được công cụ này. |
| `van-phong/thienkhu/hop_thu.py` | Đọc và ghi hộp thư | Nơi duy nhất mở file trong `_hop-thu`. |
| `van-phong/thienkhu/ke_toan.py` | Hỏi thăm hệ thống kế toán | Nơi duy nhất gọi ra hệ thống kế toán. Chỉ đọc; lọc câu trả lời, chỉ giữ mã nhóm, tên nhóm và số đếm. |
| `van-phong/thienkhu/ky_nang.py` | Danh mục kỹ năng, chép kỹ năng sang phần chung | Chỉ đọc phần đầu `SKILL.md`. Không bao giờ ghi vào `_ky-nang` của ai. |
| `tram/tram.py` | Trạm trên máy nhân viên | Một file, chỉ thư viện chuẩn, không dùng chung mã với máy chủ: hai bên chỉ gặp nhau qua giao thức. |
| `van-phong/server.py` | Lắp ráp, vòng lặp, HTTP, và các phần chưa tách | Không thêm quy tắc mới vào đây. Không thêm hiểu biết riêng về một phòng ban vào đây. |
| `van-phong/canh-gac.pyw` | Giữ máy chủ sống | Không phụ thuộc gì vào máy chủ ngoài `/api/ping`. |
| `van-phong/src/` | Trang | `s1` dữ liệu và thẻ, `s2` cảnh 3D, `s3` mô phỏng và lệnh, `s4` camera và chat, `s5` đọc trạng thái, `s6` bảng điều hành, bảng lệnh và vòng lặp. Trang dựng phòng ban từ `s.phong`, không viết cứng phòng nào. |

**Cách tách dần** (không viết lại từ đầu): bốn phòng còn nằm trong `server.py` là Giao Liên (Syncthing), Thủ Kho (sao lưu), Thư Ký (báo cáo, nhắc việc) và Két Sắt. Mỗi khi chạm vào một phòng, chuyển nó thành một lớp trong `phong/` theo đúng khuôn trên, kèm kiểm thử. Thứ tự dự kiến: Thủ Kho, Giao Liên, Thư Ký. AI Lab và hộp thư là hai thứ khác loại (nhiều thực thể, không phải một phòng) và giữ khuôn riêng. Bộ kiểm thử là lưới an toàn.

## 11. Trạng thái nằm ở đâu

| Thứ | Nơi lưu | Mất thì sao |
|---|---|---|
| Hồ sơ | `C:\Kho` và bản trên máy từng Người | Mất thật nếu chưa sao lưu |
| Việc | File trong hộp thư, đồng bộ hai đầu | Còn ở máy bên kia |
| Bản cũ của file | `.stversions` | Mất khả năng lấy lại |
| Sổ cái | `C:\Kho\_DAU-NAO\Nhat-ky\` | Mất lịch sử |
| Tri thức | `C:\Kho\Chung\` | Mất thật nếu chưa sao lưu |
| Cấu hình không bí mật (giờ, tên, địa chỉ) | `_DAU-NAO\cau-hinh.json` trong kho, ngoài git; `%APPDATA%\TrungTam\cau-hinh.json` thắng nếu có | Về mặc định |
| Khoá đọc hệ thống kế toán | `%APPDATA%\TrungTam\ke-toan.khoa`, do chủ đặt | Không đếm được việc kế toán đang chờ; canh sống chết vẫn chạy |
| Mã | Git, bản gốc trên GitHub | Kéo lại được |
| Trạng thái đang chạy | Bộ nhớ của máy chủ | Tự dựng lại sau vài giây |

`cau-hinh.json` nhận: `ten_cong_ty`, `ten_ngan`, `kho`, `cong`, `gio_bao_cao`, `gio_sao_luu`, `gio_nhac_viec`, `remote_sao_luu`, `du_an_ao`, `tu_cap_nhat`, và bốn khoá `ke_toan_*` (xem `KET-NOI-KE-TOAN.md`). Biến môi trường thắng file, file thắng mặc định. Riêng khoá `kho` chỉ đọc từ biến môi trường và file trong `%APPDATA%`.

Có hai nơi vì một lý do thực tế: chương trình đóng gói kiểu MSIX (ứng dụng Claude trên máy host là một) ghi vào `%APPDATA%` thì file rơi vào vùng riêng của chương trình đó, máy chủ chạy bình thường không thấy. Ngày 13/11/2026 máy host mất điện, khởi động lại, và máy chủ lên mà không có cấu hình vì lý do này. Vì vậy thứ không bí mật đặt trong kho, nơi mọi chương trình thấy như nhau; còn bí mật (khoá đọc kế toán, token thông báo) do chủ tự tạo trong `%APPDATA%\TrungTam` bằng Notepad.

## 12. Hỏng ở đâu thì sao

| Hỏng | Hệ quả | Tự xử lý | Cần người |
|---|---|---|---|
| Máy chủ chết hoặc treo | Trang không mở; đồng bộ vẫn chạy | Lính canh dựng lại trong khoảng một phút | Không |
| Lính canh chết | Máy chủ chết sẽ không tự lên | Xếp vào điều cần để ý | Chạy lại |
| Máy host khởi động lại | Mọi thứ dừng | Chỉ khi có lối tắt Startup | Tạo lối tắt một lần |
| Mất mạng | Đồng bộ dừng, Việc nằm chờ | Tự nối lại | Không |
| Hệ thống kế toán không trả lời | Kế toán và nhân viên hiện trường không dùng được; trung tâm vẫn chạy | Hỏi lại mỗi phút, hỏng hai lượt liên tiếp thì lên đầu điều cần để ý | Xem nơi đặt máy chủ kế toán |
| Bản cập nhật lỗi | Không lên bản mới | Quay về bản cũ | Sửa mã |
| Máy host bị để ở một nhánh thử | Không tự cập nhật | Nhánh đã gộp vào main thì tự về main rồi cập nhật; chưa gộp thì xếp vào điều cần để ý | Gộp hoặc bỏ nhánh |
| Claude của nhân viên không theo giao thức | Việc kẹt | Điều cần để ý: chờ quá một ngày, làm quá hai ngày | Nhắc người đó |
| File Việc bị viết hỏng | Việc hiện thiếu thông tin | Phân tích khoan dung, không hỏng cả danh sách | Không |
| Máy nhân viên nhiễm mã độc mã hoá | File hỏng về kho | Bản cũ trong `.stversions` | Theo `SO-TAY-SU-CO.md` |
| Ổ đĩa máy host hỏng | Mất kho | Không | **Chưa có sao lưu: rủi ro lớn nhất** |

## 13. Thiết kế giao diện

### Ai dùng, để làm gì

| Người dùng | Việc cần làm | Giao diện của họ |
|---|---|---|
| Chủ | Biết tình hình trong mười giây; giao việc bằng một câu; được báo khi có chuyện | Bảng điều hành; về sau là tin nhắn |
| Nhân viên | Làm việc như cũ, không học thêm gì | Một thư mục và Claude của họ. Không có màn hình nào của trung tâm. |
| Tác nhân | Biết chính xác phải làm gì | Giao thức hộp thư và tầng tri thức |

Giao diện tốt nhất cho nhân viên là không có giao diện. Mọi thứ họ cần nằm trong thư mục.

### Thứ tự trên màn hình

Cả công ty vẽ thành **một tầng văn phòng sáng nhìn chéo từ trên xuống**: mỗi phòng ban một phòng vách kính, mỗi người một bàn, mỗi model một tủ máy. Văn phòng là phần chính của trang; mọi thứ khác là thẻ trắng xếp bên dưới.

1. **Thanh tên** (ở lại khi cuộn): tên công ty, nút "Tìm và ra lệnh", nút đếm việc cần để ý (đỏ khi có việc cần làm ngay, bấm là cuộn tới danh sách), bản trực tiếp hay mô phỏng, ngày giờ, nút đổi nền sáng tối.
2. **Văn phòng 3D**: chiếm khoảng hai phần ba chiều cao màn hình. Mỗi phòng có một nhãn tròn treo trên vách sau; chấm màu trên nhãn và đèn ở góc phòng là trạng thái (xanh chạy, vàng chờ, xám tắt). Thẻ của thứ đang chọn nổi ở góc phải. Hàng nút dưới đáy: Tự xoay, thu phóng, và năm khung nhìn có tên (Toàn cảnh, Điều hành, Kho và hạ tầng, Khu làm việc, AI Lab), Tham quan.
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

### Quy tắc

- Không có gì giả ở bản trực tiếp. Thứ không đo được thì không vẽ.
- Mỗi cảnh báo kèm một hành động. Không có hành động thì kèm một câu chỉ cách xử lý.
- Trạng thái dùng ba mức nhất quán ở mọi nơi: chạy, chờ, tắt; điều cần để ý dùng ba mức: cần làm ngay, nên xem, ghi nhận. Màu không bao giờ là tín hiệu duy nhất, luôn có chữ.
- Một khái niệm một tên. "Việc" ở bảng điều hành, trong hộp thư và trong mã là cùng một thứ.
- Mô phỏng và trực tiếp dùng chung giao diện và chung hình dạng dữ liệu, để thứ thử trong mô phỏng là thứ sẽ chạy thật.
- Thẻ chỉ dùng cho thứ người ta xem riêng: một điều cần để ý, một Việc, thứ đang chọn, một số đo. Danh sách dùng hàng.
- Nhãn viết thường như câu, không viết hoa cả chữ.
- Lời giải thích không nằm trên đường đi của mắt: gập vào cuối trang. Ô trống thì nói bước tiếp theo.
- Nhật ký chỉ ghi chuyện của công ty: hồ sơ, việc, máy, sao lưu. Mã của trung tâm thay đổi không phải tin của công ty.

### Hình thức

Ý tưởng là **văn phòng nhìn từ trên xuống**, theo mẫu chủ chọn ngày 13/11/2026: nền sáng, sàn trắng, vách kính xanh, người và đồ đạc là khối màu đơn giản, cây là quả cầu xanh trên thân mảnh. Mỗi phòng ban có màu riêng, nhuộm nhẹ lên sàn phòng, áo của người trong phòng và màn hình trên bàn. Thẻ trắng bo góc, nút hình viên thuốc, nút đang chọn màu mực đậm. Màu mang nghĩa giữ nguyên ở mọi nơi: hồng là cần làm ngay, vàng là nên xem, xanh dương là đang làm, xanh lá là đã xong hoặc ổn.

Hình trong cảnh là mô hình có chi tiết chứ không phải khối trơn: người có chân, thân, hai tay có khuỷu, đầu, tóc; bàn có ngăn kéo, ghế có chân sao, màn hình có chữ chạy, cây nhiều tán, bóng đổ mềm xuống sàn. Cử động đi theo trạng thái thật, không trang trí suông: phòng đang chạy hay đang chờ thì người gõ phím, trên đầu có bóng ba chấm nhảy (thấy được cả khi nhìn toàn cảnh), thỉnh thoảng ngừng tay nhìn quanh; chưa có thì ghế trống; năm nhân viên cầm hồ sơ đi lại giữa các phòng qua cửa trước; phòng được gọi thì người vẫy tay; mỗi Claude đang chạy là một chú máy lơ lửng chớp mắt cạnh bàn; hồ sơ là tờ giấy vừa bay vừa xoay. Mọi hình dựng bằng mã trong `src/s2.js`, không tải file mô hình từ ngoài, để trang chạy được khi máy host không có mạng.

Thứ gì dài thì gập lại để không chiếm chỗ: danh sách kỹ năng trong thẻ chỉ hiện một dòng đếm, bấm mới mở; mỗi kỹ năng một dòng lấy câu đầu của mô tả làm tên, bấm mới hiện tên thư mục và phần "dùng khi nào".

Nền sáng là mặc định, kể cả khi máy đặt nền tối; nút trên thanh tên đổi sang nền tối và trình duyệt nhớ lựa chọn. Cảnh 3D đổi bảng màu theo nền (`PAL` trong `src/s2.js`).

Màu, cỡ chữ, bo góc, khoảng cách là biến ở đầu `src/head.html`; thành phần mới dùng biến, không gõ số. Chuyển động có nghĩa: vòng màu loang trên sàn khi một phòng có việc, chấm màu chạy dọc cáp khi có dữ liệu, hồ sơ là chấm bay về kho. Lúc mở trang các khối trượt vào một lần; tắt khi máy đặt giảm chuyển động.

## 14. Lộ trình

| Chặng | Nội dung | Điều kiện để bắt đầu |
|---|---|---|
| **1. Lõi vững** (xong) | Mô hình miền, giao thức có đặc tả, sổ cái, bảng điều hành, tự cập nhật, kiểm thử, Trạm, hàng rào cứng | Còn thiếu sao lưu và tự khởi động, đều chờ chủ |
| **2. Chạy thật một người** (đang ở đây) | Trạm chạy trên máy của chủ, Việc đi qua Syncthing thật; dựng tri thức tầng 0 và 1 | Chủ cài Trạm trên máy mình; có mẫu văn bản thật |
| **3. Mở cho nhóm** | Ghép từng người; chia sẻ `Chung` một chiều; kênh báo ra ngoài | Có sao lưu |
| **4. Bộ não làm việc** | Tầng Điều hành tự chia việc lớn, soát kết quả, đề xuất bổ sung tri thức | Chặng 2 chạy ổn hai tuần |
| **5. Xin và cấp** | Truy cập qua trung gian theo mục 8; tìm kiếm trong kho | Chủ quyết bảng quyền và thư mục nào được đọc nội dung |
| **6. Chịu lỗi** | Thêm ổ chạy gương; tách mã khỏi kho; tài khoản riêng cho máy chủ | Có phần cứng |

Mỗi chặng thêm vào, không phá chặng trước. Nguyên tắc 1 và bất biến 12 bảo đảm điều đó: giao thức là file và chỉ được thêm.

## 15. Điểm yếu đã biết

1. **Một máy, một ổ, chưa sao lưu.**
2. **Vòng giao việc đã chạy với Claude thật, nhưng mới trên một máy.** Ngày 13/11/2026 trung tâm giao hai Việc vào một kho tạm trên máy host, Trạm nhận, Claude thật làm trong 7 giây, trung tâm đọc lại kết quả. Khúc chưa thử là hai máy khác nhau nối bằng Syncthing.
3. **Bản Word và Excel do Trạm dựng theo một kiểu trình bày chung.** Sửa một hợp đồng có sẵn thì nội dung giữ, nhưng kiểu chữ, logo, đầu trang của file gốc không sang bản mới. Bảng tính dựng ra có một trang. Trạm chưa đọc file `.doc`, `.xls` đời cũ và file có mật khẩu.
4. **Trạm cần Python trên máy nhân viên.** Sẽ đóng thành một file chạy khi mở cho nhóm.
5. **Mã nằm trong kho.** Đang được che bằng bất biến 7.
6. **`server.py` còn lớn.** Kế Toán và Tay Máy đã thành mô-đun phòng ban; Giao Liên, Thủ Kho, Thư Ký và Két Sắt còn nằm trong máy chủ, tách dần theo mục 10.
7. **Quét cả kho theo chu kỳ.** Đủ tới vài trăm nghìn file; hơn thế thì chuyển sang nghe sự kiện của Syncthing.
8. **Tầng Điều hành chưa tự chia việc.** Hiện chủ giao từng việc bằng tay.
9. **Mọi thứ chạy dưới một tài khoản Windows.**
10. **Tay Máy (agent-desktop) điều khiển được mọi ứng dụng của tài khoản đang đăng nhập trên máy host.** Nó đọc được màn hình, bộ nhớ tạm và bấm được nút. Hàng rào hiện là quy tắc trong `CLAUDE.md` và skill `tay-may`, cộng với việc công cụ mặc định không chiếm chuột phím; đó là lời dặn, chưa phải hàng rào cứng. Máy chủ ghi mỗi lần Tay Máy đọc màn hình vào nhật ký.
11. **Các phiên trong AI Lab (Agent Orchestrator) chạy ngoài hàng rào cứng.** Chúng cần chạy lệnh để sửa mã, và mang theo mọi connector của chủ máy. Chỉ giao cho chúng việc sửa mã trong các kho đã đăng ký, và đọc PR trước khi gộp. Với kho mã kế toán điều này quan trọng gấp đôi: đó là hệ thống giữ tiền và đang chạy thật.
12. **Trung tâm mới biết hệ thống kế toán sống hay chết.** Số việc kế toán đang chờ cần một cổng đếm ở bên kế toán và một khoá do chủ đặt (xem `KET-NOI-KE-TOAN.md`).
