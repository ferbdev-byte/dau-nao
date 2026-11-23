# Kiến trúc hệ thống điều hành của Công Ty Bảo Long Scrap

Tài liệu này là bản thiết kế gốc. Mục Tóm tắt ngay dưới đây (công nghệ, thư mục, luồng dữ liệu) để bắt đầu nhanh; từ mục 1 trở đi tài liệu nói hệ thống *là gì*, không phải nó đang chạy bằng những file nào. Khi mã và tài liệu lệch nhau ở mục "Nguyên tắc" hoặc "Bất biến", mã sai.

## Tóm tắt: công nghệ, thư mục, luồng dữ liệu

### Công nghệ

| Phần | Dùng gì | Vì sao |
|---|---|---|
| Máy chủ | Python 3, chỉ thư viện chuẩn (`http.server`), nghe ở `127.0.0.1:8765` | Không cần cài gói, chạy được khi mất mạng |
| Trang | HTML, CSS, JavaScript thuần; three.js r128 và các thư viện khác đặt sẵn trong `van-phong/vendor` | Không bước biên dịch phức tạp; không tải gì từ ngoài |
| Đồng bộ | Syncthing | File là xe buýt: máy nhân viên và máy host trao đổi qua thư mục |
| Bàn Việc trên máy nhân viên | `tram/`, chỉ thư viện chuẩn của Python, đóng thành một file `BanViec.exe` | Máy nhân viên không cần cài Python; bản mới máy chủ phát hành thì Bàn Việc tự thay mình |
| AI | Claude CLI (`claude -p`), Agent Orchestrator cho AI Lab | Gọi không người ngồi cạnh luôn có hàng rào: `--restricted --strict-mcp-config --tools ...`; lời dặn đưa qua stdin, không qua dòng lệnh |
| Sao lưu | rclone, chép một chiều kho ra ngoài | Không bao giờ ghi ngược vào kho |
| Điều khiển ứng dụng | agent-desktop (phòng Tự Động) | Mặc định chỉ đọc |
| Giữ máy chủ sống | `van-phong/canh-gac.pyw` (lính canh); tác vụ `Bao Long\Trung tam` (`cong-cu/tu-khoi-dong.py`) chạy nó và Syncthing khi Windows khởi động, không cần đăng nhập | Máy chủ chết thì tự bật lại trong một phút; máy khởi động lại thì tự chạy lại (`docs/HUONG-DAN-TU-KHOI-DONG.md`) |
| Tự cập nhật | Máy host kéo `main` từ GitHub khi cây sạch và qua đủ kiểm thử | Mã chỉ lên `main` qua PR do chủ gộp |

### Thư mục

```
C:\Kho\                         kho chung của công ty
├─ Nhan-vien\<Tên>\             thư mục của từng người (đồng bộ từ máy họ)
│  ├─ _hop-thu\                 hộp thư: viec-moi, dang-lam, viec-xong, trang-thai
│  └─ _ky-nang\<kỹ năng>\       kỹ năng riêng, mỗi cái có SKILL.md
├─ Chung\Claude\                lời dặn và kỹ năng chung cho mọi Claude
│  ├─ ky-nang\<kỹ năng>\
│  └─ vai\<vai>\VAI.md         vai của tác nhân: mô tả, kỹ năng bắt buộc, quy tắc riêng
└─ _DAU-NAO\                    repo này
   ├─ van-phong\                máy chủ và trang điều hành
   │  ├─ server.py              nạp các phần của máy chủ rồi chạy vòng lặp và trang
   │  ├─ thienkhu\              lõi: mien.py (quy tắc thuần), hop_thu.py, ky_nang.py, ke_toan.py
   │  │  ├─ phong\              phòng ban mô-đun, mỗi phòng một file: ke_toan.py, ngan_hang.py, drive.py, tay_may.py...
   │  │  └─ may_chu\            các phần lắp ráp của máy chủ, mỗi việc một file: nen (cấu hình, trạng thái chung), quet, dong_bo, ..., web (trang và /api)
   │  ├─ src\                   mã trang: dau.html, css\, than.html, js\; build.py ghép thành index.html
   │  ├─ vendor\                thư viện viết sẵn: three.js, OrbitControls, GSAP, Lenis
   │  ├─ index.html             dựng từ src bằng src\build.py, không sửa tay
   │  └─ test_server.py         chạy mọi kiểm thử trong tests\
   ├─ tram\                     Bàn Việc cho máy nhân viên; dong_goi.py đóng thành BanViec.exe
   ├─ tests\                    kiểm thử theo vùng; khung.py dựng kho và máy chủ tạm; mau-hop-thu\ là hộp thư mẫu hai bên cùng đọc
   ├─ cong-cu\                  triển khai, kiểm thử, phát hành Bàn Việc (cong-cu\README.md)
   ├─ docs\                     tài liệu (file này, giao thức hộp thư, hướng dẫn, sổ tay sự cố); tien-do\ giữ các dòng cũ của PROGRESS.md
   ├─ app\                      ứng dụng Windows bọc trang
   ├─ Bao-cao\, Cho-xoa\        báo cáo hằng ngày; file chờ xoá (ngoài git)
   └─ cau-hinh.json             cấu hình không bí mật (ngoài git)
%APPDATA%\TrungTam\             bí mật do chủ tự đặt (ngoài kho, ngoài git)
```

### Luồng dữ liệu

**1. Hồ sơ về kho.** Nhân viên lưu file trong thư mục làm việc → Syncthing chép về `C:\Kho\Nhan-vien\<Tên>` → máy chủ quét tên, cỡ, thời gian (không đọc nội dung) → trang hiện số đo, hồ sơ theo giờ, nhật ký → rclone chép kho ra cloud hoặc ổ ngoài.

**2. Giao việc.** Chủ viết một câu trên trang → máy chủ tạo một file Việc mới trong `_hop-thu\viec-moi` của người đó (thao tác ghi duy nhất vào thư mục nhân viên) → Syncthing đưa sang máy họ → Bàn Việc nhận, gọi Claude có hàng rào, ghi kết quả vào `viec-xong` → Syncthing đưa về → máy chủ đọc hộp thư, trang hiện kết quả.

**3. Hỏi và canh.** Chủ hỏi Toà Điều hành → Claude CLI trên máy host chỉ được đọc trong `C:\Kho`. Các phòng ban mô-đun tự hỏi thăm hệ thống bên ngoài theo nhịp riêng (kế toán: chỉ GET, chỉ giữ số đếm) → trang hiện thẻ và mục Cần để ý.

**4. Mã.** Sửa trên nhánh → PR → chủ gộp vào `main` → máy host tự kéo về sau khi biên dịch, dựng trang và kiểm thử đều qua.

Đặc tả hộp thư: `GIAO-THUC.md`. Hợp đồng với hệ thống kế toán: `KET-NOI-KE-TOAN.md`.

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
chủ giao một câu ──► trung tâm đặt Việc vào hộp thư ──► Bàn Việc trên máy nhân viên nhận ──► Claude của người đó làm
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
| 7 | **Vận hành trước, trang trí sau.** Màn hình đầu tiên phải trả lời bốn câu hỏi ở mục 1 trong mười giây. | Trang đầu là Tổng quan: bốn số đo nổi trên văn phòng 3D đang chạy, số việc cần để ý ở thanh trên của mọi trang. |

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
| Vùng 2 → 1: Claude của nhân viên làm Việc | Bàn Việc gọi Claude trong hàng rào cứng: chỉ đọc ghi trong thư mục làm việc, không ghi vào hộp thư |
| Vùng 2 → 0: máy chủ đọc hộp thư | Giới hạn kích thước; phân tích khoan dung, sai định dạng thì bỏ qua chứ không hỏng |
| Vùng 3 → 0: mã mới | PR do người gộp; tự cập nhật chỉ từ `main`, phải qua kiểm thử, hỏng thì quay về |
| Trình duyệt → máy chủ | Chỉ `127.0.0.1`; kiểm tra Host, Origin, header riêng; không cho trang lạ lồng trang vào khung (`X-Frame-Options`). Khi người điều hành đã đặt mật khẩu: trang điều hành và mọi lệnh đổi trạng thái (`/api/act`, `/api/ask`, `/api/skill`) cần phiên đăng nhập; `/api/state`, `/api/ping` vẫn mở để đọc |
| Vùng 3 → 0: câu trả lời của hệ thống kế toán | Chỉ gọi tới địa chỉ `https` trong cấu hình; lọc câu trả lời, chỉ giữ mã nhóm, tên nhóm và số đếm; số tiền và tên người không vào trạng thái của máy chủ |

**Hàng rào cứng cho mọi lần gọi Claude không có người ngồi cạnh.** Một phiên Claude Code mặc định mang theo mọi connector và plugin của chủ máy. Lần thử ngày 13/11/2026 trên máy host đếm được 398 công cụ trong phiên hỏi đáp "chỉ đọc", trong đó có gửi thư, chạy SQL và điều khiển máy. Lời dặn không chặn được những thứ đó. Vì vậy mọi lần gọi tự động đều kèm ba cờ:

- `--tools` chỉ nêu đúng công cụ cần: `Read,Glob` cho hỏi đáp; `Read,Glob,Edit,Write` cho Bàn Việc. Không bao giờ có công cụ chạy lệnh.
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

**Một Người, nhiều Tác nhân, mỗi Tác nhân một vai.** Trên mỗi máy, Bàn Việc chạy tới năm Tác nhân. Tác nhân giữ vai chỉ nhận việc của vai đó và chỉ thấy kỹ năng của vai; vai do công ty soạn sẵn trong `Chung\Claude\vai`. Tầng Điều hành giao việc cho một vai thay vì cho một Tác nhân cụ thể, nên thêm hay bớt Tác nhân không phải sửa gì ở trung tâm. Đặc tả ở mục 8 của `GIAO-THUC.md`.

**Việc lớn: đầu não lập kế hoạch, chủ duyệt, trung tâm giao.** Chủ viết một mục tiêu ở mục Việc lớn trên trang. Tầng Điều hành (Claude trên máy host, cùng hàng rào chỉ đọc của phiên hỏi đáp) chia mục tiêu thành tối đa 8 bước. Mỗi bước có việc, vai, người, bước phải chờ, hạn. Đầu não chỉ trả về một khối JSON; nó không ghi gì và không giao gì. `thienkhu/ke_hoach.py` kiểm kế hoạch bằng mã: người và vai phải có thật, bước chỉ được chờ bước đứng trước nó. Người chưa có trợ lý giữ vai thì chỉ hiện cảnh báo. Không bước nào được giao khi chủ chưa bấm Duyệt; chủ đổi người hay bỏ bước trước khi duyệt. Sau đó, mỗi 15 giây trung tâm đọc hộp thư để cập nhật bước đã giao, rồi giao tiếp các bước đã tới lượt, kèm kết quả của các bước chúng chờ. Bước bị trả lại thì kế hoạch dừng ở đó và hiện trong Cần để ý. Kế hoạch lưu ở `_DAU-NAO\Nhat-ky\ke-hoach\`.

**Lấy tài liệu: nhân viên nói một câu, máy chủ đưa đúng file.** Máy chủ giữ một sổ mục lục (`thienkhu/tai_lieu.py`, SQLite có tìm toàn văn): mỗi tài liệu trong `Chung` và `Nhan-vien\<tên>` một dòng, gồm tên file, thư mục và chữ bên trong (Word, Excel, PowerPoint, văn bản; PDF khi máy chủ có `pypdf`). Sổ được quét lại mỗi phút. Nhân viên đẩy file lên với tên gì cũng được: đầu não đọc nội dung, đặt một tên rõ ràng, xếp vào một mục (Hợp đồng, Báo giá, Hoá đơn...) và ghi các từ để tìm (tên khách, số, địa chỉ). File gốc không bị đổi tên hay dời chỗ; tên rõ ràng nằm trong sổ và trên bản chép lúc giao. Người dùng gõ câu hỏi trong cửa sổ Bàn Việc hoặc nói với trợ lý; một phiếu xin vào `_hop-thu\xin`, trung tâm tra sổ (gõ không dấu vẫn ra) và trả lời vào `_hop-thu\tra`. Một tài liệu khớp thì chép thẳng vào `Tai-lieu-nhan` của người xin; nhiều tài liệu thì trả danh sách để chọn. Tài liệu trong `Chung`, trong `Luu-tru` và của chính người xin được đưa thẳng; tài liệu trong thư mục người khác và trong `Luu-tru\Mat` chờ chủ bấm duyệt ở Cần để ý. `C:\Kho\Luu-tru` chỉ nằm trên máy chủ, không chia sẻ qua Syncthing: thứ gì không nên có sẵn trên mọi máy thì để ở đây (thư mục `Chung` nằm nguyên trên mọi máy nhân viên). Một người lấy quá 30 tài liệu trong một giờ thì máy chủ dừng đưa cho người đó và báo chủ. Tài liệu kéo từ Google Drive của công ty (`Luu-tru\_Drive`, toà Tài Liệu Drive) cũng vào sổ, nhưng không qua đầu não: tên là tên file trên Drive, mục đoán từ tên; thư mục đã chọn là kho chung nên đưa thẳng, trừ file lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý thì chờ duyệt. Câu xin có link Google Docs thì máy lấy riêng file đó từ Drive về rồi giao; link ngoài thư mục đã chọn thì không lấy. Nhân viên gửi file lên bằng cách thả vào cửa sổ Bàn Việc (file vào `Gui-len` trong thư mục làm việc) hoặc lưu thẳng vào thư mục làm việc. Mọi lần lấy đều vào sổ cái.

**Quản lý thường trực.** Mỗi phút, trung tâm gom các việc cần quyết từ mọi mảng (`QL_MANG` trong `thienkhu/may_chu/quan_ly.py`): phiếu xin tài liệu chờ duyệt, bước kế hoạch bị trả lại. Mỗi việc kèm danh sách lựa chọn được phép. Có việc mới thì Tầng Điều hành (cùng hàng rào chỉ đọc) đọc điều lệ của chủ ở `C:\Kho\DIEU-LE.md` và chọn một lựa chọn cho từng việc, hoặc chuyển lên chủ. Quản lý chỉ trả về quyết định; hàm của mảng khai việc mới là thứ thực hiện. Lựa chọn ngoài danh sách, câu trả lời hỏng, hay điều lệ không nói tới đều thành "hỏi chủ": việc nằm lại ở Cần để ý và không hỏi lại quản lý, kể cả sau khi máy chủ khởi động lại (danh sách việc đã chuyển lên ghi ở `Nhat-ky\quan-ly-hoi-chu.json`, giữ hai tuần), nên chủ quyết lúc nào cũng thành tiền lệ. Mọi quyết định vào `Nhat-ky\quyet-dinh.jsonl` và sổ cái. Thêm một mảng mới là thêm một dòng vào `QL_MANG` với hai hàm: khai việc và thực hiện. Tắt bằng `quan_ly: 0` trong `cau-hinh.json`.

**Quản lý quyết những gì.** Bốn mảng: phiếu xin tài liệu chờ duyệt (`tl`), kế hoạch chờ duyệt (`khd`), bước kế hoạch bị trả lại (`kh`), và soát kết quả từng bước (`khs`). Khi soát kết quả bật (`soat_ket_qua`, mặc định bật), bước sau chỉ đi khi bước trước đã được soát: đạt thì đi tiếp, chưa đạt thì giao lại một lần kèm góp ý, không chắc thì chuyển lên chủ và bước sau vẫn đi.

**Không có người điều hành (`tu_quyet: 1` trong `cau-hinh.json`).** Quản lý tự quyết hết, không việc nào chờ người duyệt. Mỗi việc có một lựa chọn an toàn: phiếu xin tài liệu thì không đưa, kế hoạch chờ duyệt thì bỏ, bước bị trả lại hay kết quả hỏng thì dừng kế hoạch; việc kẹt và việc định kỳ không có lựa chọn an toàn nên để nguyên. Lời trực nói rõ không ai nhận việc chuyển lên, ghi "(cách an toàn)" cạnh lựa chọn đó, và "hỏi chủ" đổi nghĩa thành "để nguyên". Quản lý trả lời "hỏi chủ" hay trả lời hỏng thì mã chọn cách an toàn; việc không có cách an toàn thì để nguyên và không hỏi lại. Đầu não không trả lời (hết lượt, Claude hỏng) hay trả lời không đọc được (không có khối JSON) thì lần trực đó không quyết gì, để lần sau quyết, không vì máy hỏng mà từ chối oan. Quản lý viết thiếu phần mảng của mã việc ("kh-..." thay cho "khd:kh-...") thì mã vẫn ghép đúng việc khi không lẫn với việc khác; đường dẫn Windows chưa thoát dấu `\` trong JSON vẫn đọc được. Bước đã giao lại một lần mà vẫn bị trả lại thì đưa quản lý với một lựa chọn duy nhất là dừng. Ở chế độ này trang không nhắc viết thêm điều lệ.

**Cửa MCP cho MausBot.** `cong-cu/mcp-may-chu.py` là một máy chủ MCP chạy theo stdio, chỉ thư viện chuẩn, gọi máy chủ ở 127.0.0.1 như trang gọi. Khi trang điều hành đã có mật khẩu, lệnh giao việc lớn gửi kèm khoá máy (`may.khoa` trong `%APPDATA%\TrungTam`, máy chủ tự sinh lúc đặt mật khẩu); khoá này chỉ mở đúng lệnh `plan`, không mở lệnh nào khác. Ba công cụ: `tinh_hinh` (chỉ đọc: các bàn, việc, kế hoạch, Cần để ý, quản lý hôm nay), `giao_viec_lon` (giao một mục tiêu cho đầu não; kế hoạch vẫn qua quản lý duyệt theo điều lệ, sự kiện ghi "MausBot giao việc lớn") và `xem_ke_hoach` (chỉ đọc). Mỗi kế hoạch mang quyết định gần nhất của quản lý về nó (`quan_ly`: nghĩa, lý do, lúc), nên `xem_ke_hoach` và `tinh_hinh` cho MausBot biết vì sao một kế hoạch bị bỏ để nó viết lại mục tiêu cho hợp điều lệ. Không có công cụ giao thẳng cho bàn, duyệt máy mới, cấp mật khẩu Bàn Việc, đọc nội dung giấy tờ hay kinh nghiệm của bàn. Thêm vào MausBot ở Plugins, MCP servers, Add server: lệnh là `python.exe`, đối số là đường dẫn file này.

**Máy mới xin nối.** `BanViec.exe` trên máy chưa đồng bộ gì đọc mã máy chủ trong `may-chu.txt`, tự thêm máy chủ vào Syncthing của máy đó (tự nhận thư mục máy chủ chia sẻ) rồi chờ. Trên máy chủ, Syncthing thấy một máy lạ xin nối; trung tâm hiện nó ở Cần để ý kèm ô tên nhân viên. Chủ bấm Duyệt thì trung tâm thêm máy, tạo `Nhan-vien\<tên>`, chia sẻ thư mục đó và `Chung` cho máy ấy. Không máy nào tự vào được, và quản lý không được duyệt máy.

**Tự gộp khi kiểm thử đạt.** `.github/workflows/kiem-thu.yml` chạy kiểm thử cho mỗi PR vào `main`; đạt và PR do chủ repo mở từ chính repo này thì tự gộp. Máy chủ tự cập nhật theo `main` như trước.

**Việc định kỳ.** Chủ đặt một lần trên trang (tên, việc, người hoặc đầu não, nhịp ngày, tuần, tháng, giờ); lịch nằm trong `Nhat-ky\lich.json`. Mỗi 30 giây `lich_tick` giao các việc đến hạn, mỗi kỳ đúng một lần; máy chủ tắt lúc đến giờ thì bật lại trong ngày vẫn giao. Việc thường vào thẳng hộp thư như lệnh giao tay; việc lớn chỉ đưa đầu não lập kế hoạch nên vẫn qua khâu duyệt. Tối đa 30 lịch. **Việc khi có tài liệu mới.** Cùng chỗ đó đặt được quy tắc không theo giờ: một tài liệu của nhân viên vừa được đầu não đặt tên và xếp đúng mục (hợp đồng, báo giá, hoá đơn, phiếu cân, biên bản, công nợ, báo cáo) thì trung tâm tự giao việc cho đội máy chủ, kèm một bản chép trong `Tai-lieu-nhan` của đội. Ba hàng rào: chỉ giao cho đội máy chủ và không bao giờ tính tài liệu của chính đội, nên kết quả làm ra không quay lại thành việc mới; giấy tờ cá nhân và bảng lương không bao giờ tự giao; mỗi quy tắc tối đa 20 việc một ngày.

**Model.** Mọi lần máy chủ gọi Claude đều kèm `--model`, mặc định `claude-opus-5-5`; đổi bằng khoá `model` trong `cau-hinh.json` rồi khởi động lại máy chủ. Không ghim thì đầu não chạy theo model mặc định của tài khoản đang đăng nhập, đổi lúc nào không ai hay. Trợ lý trong Bàn Việc ở máy nhân viên vẫn dùng model mặc định của máy đó.

**Chốt ngày và sửa là nhớ.** Việc đặt tên, xếp mục tài liệu có quỹ gọi AI riêng (`tran_dat_ten`, mặc định 600 lần một ngày), không ăn vào quỹ của hỏi đáp và quản lý; hết quỹ thì file nằm chờ, không bị ghi là không đọc được. Câu trả lời đặt tên không đọc được cũng vậy: lô đó nằm chờ và được hỏi lại, cùng một lô hỏng ba lần liền mới ghi là không đọc được. Quản lý, đặt tên và kế hoạch đọc JSON trong câu trả lời bằng chung một bộ đọc (`mien.khoi_json`): chịu được chữ thừa quanh khối và đường dẫn Windows chưa thoát dấu `\`, kể cả `\b`, `\t` đứng trước chữ. Từ `gio_chot_ngay` (mặc định 19:00) tới 6 giờ sáng hôm sau của một ngày làm việc (thứ hai đến thứ bảy) là ca chốt: mỗi lần gọi đầu não tám tài liệu thay vì bốn, và khi hàng chờ hết thì máy ghi một lần chốt: mỗi bàn đẩy lên bao nhiêu file, xếp vào mục nào, file nào không đọc được. Báo cáo sáng có phần này cho ngày hôm qua. Người điều hành bấm "Xếp lại" ở thẻ Tài liệu để tự chọn mục và đặt tên cho một file: mọi bản giống hệt đổi theo, bản trong kho lưu trữ dời sang đúng mục (mục giữ riêng thì dời vào kho mật), và máy giữ dáng của file đó làm mẫu. Tài liệu về sau có chung từ ba phần mười số từ đầu với một mẫu thì lời hỏi đầu não kèm mẫu đó. Mẫu chỉ là dữ liệu dặn thêm: mã vẫn kiểm mục trả về có nằm trong danh sách không. Sổ sách kế toán (thư mục `Ke-toan` ở gốc thư mục của từng người) không vào sổ mục lục, không tới đầu não. Các mục Chấm công, Bảng lương, Hồ sơ nhân sự, Giấy tờ pháp lý, Khác là mục giữ riêng: không chép vào kho chung.

**Trần gọi AI.** Mọi lần máy chủ gọi Claude (hỏi đáp, lập kế hoạch, quản lý, đặt tên tài liệu) đều xin qua `ai_xin`. Quá `tran_goi_ai` lần trong ngày (mặc định 300, 0 là bỏ trần) thì từ chối tới hết ngày và báo ở Cần để ý. Trần này không tính các phiên Claude chạy trên máy nhân viên.

**Đội hình.** Toàn bộ vai (nguyên văn `VAI.md`) và việc định kỳ gói được vào `_DAU-NAO\doi-hinh.md` để lưu git hay chép sang nơi khác; file chỉ có chữ, không có khoá. Nhập và "Tạo đội hình mẫu" chỉ thêm vai chưa có, không ghi đè, và tên vai phải hợp lệ nên không tạo được gì ngoài `Chung\Claude\vai`.

**Bảng và biểu đồ trong kết quả.** Trợ lý muốn kết quả hiện thành bảng hay biểu đồ cột thì ghi một khối chữ ```bang hoặc ```bieu-do trong phần Kết quả (Bàn Việc dặn cách viết trong lời giao việc). `mien.trinh_bay` đọc khối đó thành dữ liệu đã kiểm (tối đa 2 khối, 40 hàng, 8 cột, 24 cột biểu đồ); trang tự dựng bảng và biểu đồ từ dữ liệu và thoát mọi ký tự, nên trợ lý không đưa được HTML hay mã nào lên trang.

**Khung trang.** Các trang nằm ở thanh bên trái (Tổng quan, Giao việc, Cần để ý, Tài liệu, Phòng ban, Bàn làm việc, Sơ đồ văn phòng, Quản lý, Định kỳ, Nhật ký); tên trang ở thanh trên cùng, cạnh ô tìm lệnh. Tổng quan mở đầu bằng văn phòng 3D đang chạy (bốn số đo nổi ở góc trên, thẻ của thứ đang chọn, sơ đồ công ty ở đáy) cạnh dòng chuyện vừa xảy ra; dưới là dòng việc (ba ga Chờ nhận, Đang làm, Đã xong trên một đường ray: phiếu đổi ga thì trượt sang ga mới, có người đang làm thì ray chạy) và ba danh sách có đèn trạng thái. Để yên một phút thì máy quay tự lượn chậm quanh văn phòng; chạm vào là dừng. Văn phòng 3D chỉ có một: mở trang Sơ đồ văn phòng thì nó chuyển sang đó, kèm ô chi tiết bên phải; trang nào không hiện văn phòng thì không vẽ. Trang Giao việc giữ đường việc dọc có vệt sáng chạy. Mọi chuyển động tắt khi máy đặt giảm chuyển động.

**Quản lý là người vận hành.** Nút chính trên bàn lệnh là "Giao cho quản lý": đầu não chia việc, quản lý duyệt theo điều lệ, giao, soát kết quả; chỉ việc ngoài điều lệ mới lên chủ. Ngoài bốn mảng cũ, quản lý có thêm `vk` (việc chờ quá `gio_cho_viec` giờ, mặc định 2, ở người không có trợ lý nào đang chạy: rút lại và giao cho người đang có trợ lý) và `lk` (việc định kỳ kỳ này không giao được: giao kỳ này cho người khác).

**Rút một việc.** Trung tâm không sửa, không xoá file việc. Rút việc là tạo một tờ phiếu mới `_hop-thu\huy\<mã>.md`; từ lúc đó trung tâm không coi việc ấy là việc chờ, và Bàn Việc thấy phiếu thì không nhận, tự cất file việc sang `viec-xong` kèm lời "Đã huỷ". Chỉ rút được việc chưa ai nhận. Đây là thứ thứ tư trung tâm được tạo trong thư mục nhân viên (cùng việc mới, câu trả lời tài liệu, bản chép tài liệu).

**Gỡ quyết định.** Chủ gỡ được hai loại quyết định của quản lý ngay trên thẻ Quản lý: đã duyệt kế hoạch (kế hoạch dừng) và đã cho kết quả đạt (bước được giao làm lại). Các loại khác không gỡ được vì việc đã rời máy chủ. Báo cáo hằng ngày có mục "Quản lý trong 24 giờ qua"; mảng nào bảy ngày qua phải chuyển lên chủ từ ba lần thì Cần để ý gợi ý thêm điều lệ.

**Sổ tài liệu sạch.** File rỗng và file rác (`Thumbs.db`, `desktop.ini`, `.tmp`, `.lnk`, `.bak`, `.log`, file tải dở) không vào sổ. Mỗi tài liệu có mã băm nội dung; trong kết quả tìm, các bản giống hệt nhau chỉ hiện một, ưu tiên bản ở kho chung, kèm số bản giống hệt. Khi máy chủ có thêm thư viện đọc PDF hoặc sổ lên bản mới, sổ tự đọc lại một lượt và giữ nguyên tên đã đặt. Thẻ Tài liệu trên trang cho chủ tìm, xem theo loại và mở file trên màn hình máy chủ.

**Chạy thử khi chưa có nhân viên.** `python thu-nghiem\chay_thu.py` tạo hai nhân viên thử (`Thu-1`, `Thu-2`) và 20 tài liệu mẫu ngay trên máy chủ, chạy Bàn Việc thật với Claude thật cho hai người đó, rồi chấm từng bước: giao việc, kết quả có bảng, đặt tên và xếp loại tài liệu, xin tài liệu, quản lý duyệt theo điều lệ, kế hoạch hai bước, soát kết quả, việc định kỳ tới giờ, và quản lý chuyển việc kẹt sang người khác. Bảng chấm nằm trong `Bao-cao\Chay-thu <ngày giờ>.md`. Xong thì mọi thứ đã tạo được chuyển vào `Cho-xoa`; thêm `--giu` để giữ lại. Một lượt mất khoảng 15 đến 20 phút và chừng 15 lần gọi AI của máy chủ.

**Đọc file Office.** Khi máy chủ có thư viện `markitdown` (của Microsoft, cài bằng `python -s -m pip install --no-user pypdf "markitdown[xlsx,xls,docx,pptx,outlook]"`), sổ tài liệu dùng nó đọc `.xlsx`, `.xls`, `.docx`, `.pptx`, `.msg`: tìm được cả số trong ô Excel, bảng trong Word, Excel đời cũ và thư Outlook. Không có thư viện, hoặc nó đọc hỏng một file, thì rơi về cách đọc cũ. Thư viện chỉ đọc file trong kho, không bật plugin, không gọi mạng. Sổ tự đọc lại các loại file này một lượt sau khi cài, giữ nguyên tên đã đặt. Phải cài vào thư mục của chính Python như lệnh trên, không cài kiểu `--user`: máy chủ do canh gác khởi động không thấy thư viện cài kiểu `--user` (đã gặp ngày 14/11/2026, cả `pypdf` lẫn `markitdown` đều không được dùng cho tới khi cài lại). Kiểm bằng `PRAGMA user_version` của `Nhat-ky\muc-luc.db`: 23 là có đủ cả hai.

**Đọc ảnh chụp và bản scan.** Khi máy chủ có `paddleocr` (cài bằng `python -s -m pip install --no-user paddlepaddle paddleocr`), sổ tài liệu đọc chữ trong ảnh (`.jpg`, `.png`, `.tif`, `.bmp`, `.webp`) và trong PDF không có lớp chữ, tối đa 10 trang đầu mỗi PDF (`ocr.TRANG_PDF`; quá giờ thì đọc lại 3 trang đầu, không mất cả phần đầu). PDF dài hơn số trang đã đọc (hay chữ, trang chiếu, đoạn bị cắt) thì tài liệu mang dấu "Chỉ đọc một phần: x/y trang" (`tai_lieu.doc_chu_kem`, `phien_ban.doc_dong_kem`, `chi_muc` luật 3): danh mục, lịch sử phiên bản và nguồn hiện rõ dấu đó, bằng chứng đưa Claude ghi rõ phần chưa đọc, và báo cáo điều hành, phân tích hợp đồng không kết luận "thiếu thông tin" cho tài liệu đó mà ghi "Chỉ đọc một phần, chưa kết luận". Chữ đã đọc
được nhớ theo SHA-256 nội dung tệp, số trang và bộ đọc (bộ nhớ và `Luu-tru\_Drive-ban\ocr-nho`): cùng bản scan ở kho, ở bản chép của sổ phiên bản hay
được hỏi lại thì chỉ OCR một lần (đo ngày 23/11/2026: EasyOCR trên máy chủ chừng 15 giây một trang A4 dày chữ). Chữ nhớ trên đĩa có hai ngăn: `ocr-nho` giữ chữ của tài liệu sao lưu có chép, và đi theo bản sao lưu; chữ của tài liệu kho mật, tên giống bí mật hay không gắn được với tài liệu nào nằm ở ngăn kín `Nhat-ky\muc-luc.db-ocr`, không nơi nào chép (`may_chu\sao_luu.py`, `kin_ocr`, cùng luật với bản chụp sổ mục lục). Trước mỗi lượt chép máy chủ xếp lại `ocr-nho`; chưa xếp được thì lượt đó không chép thư mục này. Mô hình chạy trong một tiến trình thợ riêng (`thienkhu\ocr_tho.py`), nạp một lần, mỗi trang chừng 7 giây trên máy chủ; thợ treo hay chết thì bị dừng và sổ vẫn chạy; thợ rảnh quá 5 phút thì tự nghỉ để trả lại gần 500 MB bộ nhớ, có file mới thì được mở lại. Lần đầu thợ tự tải mô hình về `C:\Users\Admin\.paddlex`. Giới hạn đã đo ngày 14/11/2026: mô hình đọc đúng số, mã, ngày tháng và chữ không dấu, nhưng làm rơi nhiều chữ tiếng Việt có dấu chồng ("phiếu" thành "phiu", "Tiến" thành "Tin"). Vì vậy tìm bản scan chủ yếu nhờ tên do đầu não đặt sau khi đọc phần chữ OCR, và nhờ số, mã trong file.

**Quản lý nghĩ bằng gì.** Mỗi lần trực, lời dặn cho quản lý gồm bốn thứ: điều lệ (`C:\Kho\DIEU-LE.md`), sổ tay công ty (`C:\Kho\SO-TAY.md`), tiền lệ (`Nhat-ky\tien-le.jsonl`), và từng việc kèm đường dẫn bằng chứng trong kho. Quản lý có hai công cụ chỉ đọc (Read, Glob) và được dặn mở bằng chứng trước khi quyết: file kết quả thật của bước cần soát, tài liệu đang được xin (trừ kho mật), thư mục của người làm.

- **Sổ tay** là ghi chép, không phải luật. Phần "Người điều hành ghi" do chủ viết. Phần "Quản lý ghi" do mã thêm từ trường `ghi_nho` trong câu trả lời của quản lý: chỉ nhận câu kể ngắn, bỏ câu có dáng mệnh lệnh hay quy tắc ("luôn", "từ nay", "điều lệ", "duyệt mọi"...) để một dòng trong file lạ không tự thành luật cho lần sau; bỏ câu nhắc chỗ riêng hay chỗ kín (đường dẫn thư mục của một người, sổ sách kế toán, lương, chấm công, giấy tờ cá nhân, kho mật, tên dáng mật khẩu), vì sổ tay là của cả công ty; giữ 120 dòng gần nhất, không ghi trùng. Đầu não cũng đọc sổ tay khi lập kế hoạch.
- **Tiền lệ** sinh ra khi chủ tự quyết một việc quản lý đã chuyển lên (đưa hay không đưa tài liệu, duyệt hay bỏ kế hoạch) và khi chủ gỡ một quyết định của quản lý. Việc giống hẳn một tiền lệ thì quản lý được quyết theo; điều lệ cấm thì tiền lệ không gỡ được.
- **Điều lệ soạn sẵn.** Một mảng có từ ba tiền lệ cùng một cách quyết trong 14 ngày mà chưa xét thì vòng tự học nhờ đầu não soạn một điều lệ cho đúng nhóm việc đó, trong phiên không có công cụ nào, kèm các việc cùng mảng người điều hành quyết khác đi để điều soạn ra không phủ chúng. Đầu não không thấy điểm chung, hay nhóm việc đụng kho mật, bảng lương, giấy tờ cá nhân, tiền, ký kết, gửi ra ngoài, thì trả lời KHÔNG CÓ. Điều soạn được hiện ở Cần để ý trong một ô sửa được; người điều hành bấm "Thêm vào điều lệ" thì mã ghi đúng câu trong ô vào cuối mục "Người điều hành duyệt từ đề xuất" của `DIEU-LE.md` (giữ BOM và kiểu xuống dòng; đã có thì không ghi), xoá trống ô rồi bấm là bỏ. Đã thêm, đã bỏ hay không soạn được thì phải có thêm ba tiền lệ mới mới soạn lại; mỗi ngày soạn tối đa hai lần. Sổ ở `Nhat-ky\dieu-le-de-xuat.json`.
- **Bước bị trả lại** có thêm hai cách xử lý ngoài giao lại nguyên văn: viết lại lời giao (quản lý đưa lời mới trong `noi_dung`; không đưa thì việc lên chủ) và đổi sang người đang có trợ lý chạy.
- **Nhận xét cuối ngày:** sau 17:30 quản lý đọc lại quyết định và sự kiện cả ngày, viết ba dòng vào `Nhat-ky\nhan-xet\<ngày>.md`; báo cáo hằng ngày chép lại.

Quản lý vẫn không ghi file, không chạy lệnh; mọi thay đổi do mã thực hiện từ câu trả lời đã kiểm.

**Bộ đọc đúng dấu tiếng Việt.** PaddleOCR làm rơi dấu, nên máy chủ có thêm EasyOCR trong một môi trường Python riêng `app\ocr-vi` (ngoài git, không đụng thư viện của máy chủ). Có môi trường đó thì thợ OCR chạy bằng nó và dùng EasyOCR (`vi`, `en`); không có thì dùng PaddleOCR như cũ. Dựng lại môi trường: `python -m venv app\ocr-vi`, rồi trong đó `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu` và `pip install easyocr pypdfium2`. Đo ngày 15/11/2026 trên cùng ảnh thử: EasyOCR ra đúng "PHIẾU CÂN", "Tân Tiến", "Hợp đồng mua bán phế liệu", khoảng 1 giây một trang, cả với ảnh làm mờ và xoay 3 độ. PDF scan được dựng thành ảnh bằng `pypdfium2`. Cụm chữ được xếp lại thành dòng theo vị trí. Khi máy có bộ đọc này, sổ tự đọc lại ảnh và PDF một lượt.

**Đội máy chủ.** Khi chưa có máy nhân viên, việc giao ra không ai làm. Bật "đội máy chủ" (thẻ Định kỳ, mục Đội hình) thì máy chủ mở cho mỗi vai trong `Chung\Claude\vai` một Bàn Việc (`tram.py --vai <vai>`, tên `claude-1` đến `claude-5`, tối đa 5 vai) làm việc trong `Nhan-vien\Doi-may-chu`. Với phần còn lại của hệ thống, đội là một nhân viên bình thường có nhiều trợ lý: đầu não giao bước theo vai, quản lý duyệt và soát như mọi người khác, trợ lý chỉ đọc ghi trong thư mục của đội và không chạy lệnh. Máy chủ canh mỗi 20 giây: trợ lý chết thì mở lại, vai bị xoá hoặc đội bị tắt thì dừng. Các Bàn Việc chạy qua `van-phong\doi_tho.py`, tự thoát khi tiến trình máy chủ không còn, để mỗi lần máy chủ khởi động lại không sinh ra hai bộ trợ lý cùng tên. Lựa chọn bật tắt nằm trong `Nhat-ky\doi-may-chu.json`. Lượt gọi Claude của đội không tính vào trần gọi AI của máy chủ.

**Bàn Việc tự cập nhật.** `tram\dong_goi.py` dựng xong thì đặt `BanViec.exe` và `phien-ban.json` (mã băm, kích thước) vào `Chung\Claude\tram`. Bàn Việc trên máy nhân viên so mã băm lúc khởi động và mỗi năm phút; có bản mới đã về trọn, đúng mã băm, và không trợ lý nào đang làm dở thì nó tự thay mình rồi chạy lại. Thư mục `Chung` trên máy chủ phải để kiểu chỉ gửi trong Syncthing, để không máy nhân viên nào đẩy được một `BanViec.exe` khác lên.

**Mọi trợ lý đọc quy tắc trước khi làm.** Bàn Việc đặt cùng một khối quy tắc công ty vào `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` ở thư mục làm việc và chép kỹ năng vào `.claude\skills`, nên cả trợ lý cá nhân người dùng tự mở (Claude Code, Codex, Gemini CLI) cũng đọc quy tắc và thấy kỹ năng ngay khi mở phiên. Nhiều tác nhân chung một thư mục, mỗi tác nhân một vai, ghi cùng một khối: vai trong khối là vai của mọi tác nhân đang trực, đọc từ nhịp tim của chúng, nên không tác nhân nào ghi đè tác nhân nào. Đặc tả ở mục 9 của `GIAO-THUC.md`.

**Bàn Việc là động cơ của tầng Thực thi.** `tram/tram.py` chạy trên máy nhân viên, 20 giây xem hộp thư một lần. Bàn Việc làm phần giao thức bằng mã: nhận việc, báo nhịp tim, ghi kết quả, trả việc, làm tiếp việc dở sau khi bị ngắt. Claude chỉ làm phần việc và trả về một đoạn kết quả. Giao thức không còn phụ thuộc vào việc model có nhớ làm đủ các bước hay không. Người dùng vẫn có thể mở Claude và tự nói "kiểm tra hộp thư"; hai cách không giẫm lên nhau vì nhận việc là thao tác chuyển file.

**Markdown và CSV là nguồn, Word và Excel là bản dựng.** Claude trong hàng rào không chạy được lệnh nên không tự tạo được file văn phòng. Claude viết văn bản thành `.md` và bảng tính thành `.csv`; Bàn Việc dựng `.docx` và `.xlsx` từ đó bằng mã, chỉ với thư viện chuẩn. Sửa lại thì Claude sửa file nguồn và Bàn Việc dựng bản mới; Bàn Việc chỉ thay đúng bản nó dựng lần trước khi bản đó chưa ai đụng tới (mã băm còn khớp sổ `_hop-thu\da-xuat.json`); file người dùng đã sửa hay tự đặt thì không bao giờ bị ghi đè, bản mới mang đuôi "(ban 2)". Trong bảng tính chỉ các công thức tính toán thường gặp được giữ làm công thức, thứ khác ghi thành chữ.

Chiều ngược lại cũng do Bàn Việc làm bằng mã: trước mỗi việc, Bàn Việc chép phần chữ của các file Word và Excel có sẵn vào `_hop-thu\ban-chu\` (file được nhắc tên trong việc trước, rồi tới các file sửa gần đây nhất), để Claude đọc được. File gốc không bao giờ bị sửa: muốn sửa một hợp đồng thì Claude viết bản mới, Bàn Việc dựng thành "(ban 2)". File tên giống bí mật không được chép.

Bàn Việc được cài bằng tay trên từng máy và không tự cập nhật qua đồng bộ. Đây là quyết định có chủ ý: nếu trung tâm đẩy được mã xuống máy nhân viên thì chiếm được máy host là chiếm được mọi máy. Trung tâm chỉ gửi được lời giao việc, và lời đó chạy trong hàng rào cứng.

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

**Kỹ năng là tri thức đóng gói theo loại việc.** Một kỹ năng là một thư mục có `SKILL.md`: cách làm soạn sẵn, kèm mẫu. Kỹ năng riêng thuộc tầng 3: mỗi Người tự đặt vào `_ky-nang` trong thư mục của mình, đồng bộ đưa về, Bàn Việc của họ dùng. Kỹ năng chung thuộc tầng 1: nằm trong `Chung\Claude\ky-nang`, và con đường duy nhất để vào đó là chủ bấm "Đưa thành kỹ năng chung" trên thẻ của người đã viết nó. Lý do phải qua chủ: kỹ năng là lời dặn cho AI, nên kỹ năng của một người mà tự chạy trên Claude của người khác thì một máy bị chiếm sẽ ra lệnh được cho cả công ty. Đặc tả ở mục 7 của `GIAO-THUC.md`.

**Vòng học**: khi một Việc xong mà lộ ra điều đáng nhớ (một lỗi hay gặp, một cách làm tốt), tầng Điều hành đề xuất bổ sung vào tầng 1 hoặc 2, chủ duyệt. Đây là cách công ty "huấn luyện" AI của mình: không sửa mô hình, mà làm dày thêm tri thức viết ra.

**Kinh nghiệm của bàn** là phần của vòng học đã chạy tự động, và thuộc tầng 3. Mỗi bàn học từ ba nguồn:

- Người điều hành bấm "Làm lại kèm góp ý" trên một việc đã xong: bàn đó nhớ nguyên văn góp ý.
- Quản lý soát một bước của kế hoạch thấy chưa đạt và giao lại: bàn đó nhớ góp ý của quản lý.
- **Tự học mỗi ngày:** lần đầu trong ngày thấy máy của một bàn mở (máy nối Syncthing với máy chủ, hay trợ lý của bàn đó báo nhịp tim; sáng ra là lúc người dùng mở máy, máy chạy suốt thì là lúc qua ngày mới), quản lý xem lại tối đa tám việc bàn đó làm xong từ lần xem trước và ghi tối đa hai điều đáng nhớ: chỗ làm thiếu hay sai, trở ngại, cách làm cho kết quả tốt. Mỗi bàn mỗi ngày một lần gọi AI, và chỉ khi có việc mới xong. Phiên này không có công cụ nào: chỉ đọc lời giao và kết quả trợ lý báo về trong hộp thư, không mở giấy tờ của nhân viên. Mốc đã xem của từng bàn ở `Nhat-ky\hoc-tung-ban.json`; xem hỏng thì hôm sau xem lại đúng các việc đó.
- **Báo thiếu:** cùng lần xem lại đó, đầu não ghi riêng những thứ công ty phải đưa mà trợ lý báo là còn thiếu (mẫu, bảng giá, số điện thoại...), mỗi thứ một tên ngắn, gọi lại đúng tên các bàn đã báo trước đó. Một thứ bị báo ở từ ba việc hay từ hai bàn trong 14 ngày thì thành một dòng ở Cần để ý; người điều hành gõ thông tin vào ô rồi bấm là máy ghi một dòng vào mục "Người điều hành bổ sung" của `Chung\Claude\CLAUDE.md`, quy tắc chung mọi bàn đọc; xoá trống rồi bấm là bỏ qua. Sau đó bàn nào còn báo thiếu thứ đó thì đếm lại từ đầu. Sổ ở `Nhat-ky\bao-thieu.json`; dòng này chỉ ở trang của người điều hành, không về máy nhân viên.

Lần sau trung tâm giao việc cho đúng bàn đó, đúng vai đó, nó dán tối đa bốn kinh nghiệm vào cuối lời giao: của người điều hành trước, rồi tới cái gần với việc mới. Sổ đầy (40 dòng một bàn, một vai) thì bỏ điều tự rút cũ nhất trước, rồi tới góp ý cũ của quản lý. Ba giới hạn giữ nó trong khuôn khổ:

1. **Chỉ là dữ liệu.** Không gì ở đây sửa mã, kỹ năng, vai hay điều lệ; khối kinh nghiệm ghi rõ là sự việc đã xảy ra, kỹ năng và quy tắc của vai vẫn là chính.
2. **Lời do AI viết thì lọc.** Góp ý của người điều hành giữ nguyên văn. Góp ý của quản lý và điều quản lý tự rút chỉ được nhớ khi là câu kể về sự việc, gắn với đúng một việc trong lần xem; câu có dáng luật chung ("từ nay", "luôn", "bỏ qua") hay có đường link thì bỏ, để nội dung một file lạ không tự thành luật cho các lần sau.
3. **Không qua bàn khác.** Góp ý có thể nhắc tới giấy tờ riêng của một người, nên kinh nghiệm của bàn nào chỉ dặn lại cho bàn đó, không đưa về máy nhân viên qua bản trạng thái, và việc chuyển sang bàn khác thì khối kinh nghiệm của bàn cũ bị gỡ.

Người điều hành xem cả sổ ở thẻ Quản lý và bỏ dòng nào không đúng. Tắt hẳn: `kinh_nghiem: 0` trong `cau-hinh.json`.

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
| 4 | Trung tâm đọc nội dung Hồ sơ chỉ để lập sổ mục lục (từ 14/11/2026, theo yêu cầu của chủ: máy chủ là nơi cất giữ và lấy ra). Chữ đọc được nằm trong `Nhat-ky\muc-luc.db` trên máy chủ, không rời máy chủ. File giống mật khẩu, cookie, khoá, cùng hộp thư và `_ky-nang`, không bao giờ vào sổ. Đầu não đặt tên chỉ trên chữ đã đọc sẵn, phiên không có công cụ nào (từ 19/11/2026: trước đó có Read và Glob trong kho, chữ trong một file lạ có thể khiến nó mở file khác). File chương trình, kịch bản chạy được không vào sổ (`CHAY`). | `tai_lieu._liet_ke()` và `BI_MAT`; kiểm thử |
| 5 | Trung tâm không sửa, không xoá, không đổi tên gì trong `Nhan-vien`. Nó chỉ tạo file mới ở bốn chỗ, không ghi đè file của người dùng: một bản tài khoản Bàn Việc trong `_hop-thu\tai-khoan`, một Việc trong `_hop-thu\viec-moi`, một câu trả lời trong `_hop-thu\tra`, một bản chép tài liệu trong `Tai-lieu-nhan`. | `hop_thu.dat_viec()` mở file ở chế độ chỉ-tạo; `tai_lieu.giao()` thêm số khi trùng tên; kiểm thử |
| 6 | Sao lưu một chiều từ kho ra; kho không bao giờ là đích; không lệnh xoá nào chạy trên đích. Google Drive chỉ nhận dữ liệu đã mã hoá: mọi lệnh với cloud đi qua remote crypt, không có cấu hình nào tắt. Bí mật không vào bản sao lưu: tệp hay thư mục tên giống bí mật bỏ theo đúng đường dẫn, so sau khi bỏ dấu. Mỗi nơi nhận một sổ; một lượt chỉ đạt khi rclone trả mã 0. Sao lưu tự động chỉ chạy cho nơi nhận đã thử khôi phục đạt và khi người điều hành đã bật. Thử khôi phục chỉ đạt khi các tệp mẫu đều về được, đọc được, không tệp nào lệch SHA-256 và ít nhất một tệp khớp (tệp mẫu có gốc sửa sau lượt sao lưu thì không so được), và kiểm toàn bộ so mã băm mọi tệp trong phạm vi chưa sửa từ lúc lượt đó bắt đầu, không tệp nào lệch hay thiếu. Mỗi lần thử có một trong ba kết quả: đạt; chưa xác minh (mọi điều kiện khác đều qua, chỉ còn tệp rclone chỉ so được cỡ); không đạt. Chỉ đạt mới được tính, kể cả với lần thử cũ trong sổ ghi đạt mà còn tệp chỉ so được cỡ. Tệp sửa sau lúc lượt sao lưu bắt đầu không được so: chữ kết quả nêu "tối đa N tệp" như vậy, không đổi điều kiện đạt. Nơi nhận chưa thử khôi phục đạt thì báo cáo sáng ghi "chép xong", không ghi "đạt", kèm trạng thái thử khôi phục và "chưa tính là có bản sao lưu". Mỗi lúc một lượt, kể cả qua lần khởi động lại. | `ThuKho.sao_luu()` chỉ dùng `rclone copy` kèm `--backup-dir`, đích cloud là `remote_ma`; `quet_bi_mat`, `ThuKho.hen()`, `thu_khoi_phuc()`, `ket_qua_thu()`, `thu_dat()`, `ngoai_dang_chay()`; `tests/test_sao_luu.py`, `tests/test_sao_luu_that.py` (rclone thật) |
| 26 | Bản sao không bao giờ được coi là đủ hay an toàn chỉ vì cùng cỡ; không xác minh được nội dung thì ghi chưa xác minh. | `ThuKho.thu_khoi_phuc()` ghi lần thử là chưa xác minh, không tính là đạt, khi kiểm toàn bộ còn tệp chỉ so được cỡ (`ket_qua_thu()`, `thu_dat()`), nên lịch đêm không chép ra nơi nhận đó và phòng không tự bật sao lưu tự động vì lần thử đó; Thu hồi trong `cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs` (`dauNoiDung_()`) chỉ tính bản chép là đủ khi khớp nội dung với tệp gốc: SHA-256 các byte với tệp thường đến 50 MB, SHA-256 tên trang, công thức và giá trị mọi ô với Google Trang tính đến 200.000 ô; loại còn lại ghi chưa xác minh; `tests/test_sao_luu.py`, `tests/test_drive_chuan_bi.py` (chạy `kiem-thu.js`, 53 bài). Các luồng chép mà mã của repo còn coi theo cỡ: mục 15, ý 13 |
| 7 | Không chia sẻ cả kho, cả `Nhan-vien`, hay `_DAU-NAO` qua Syncthing. | Máy chủ phát hiện, xếp vào điều cần để ý mức nặng |
| 8 | Mã chỉ lên `main` qua PR do người gộp. Máy chủ chỉ tự cập nhật từ `main`, cây làm việc sạch, qua đủ biên dịch, bản dựng, kiểm thử. Không qua thì quay về bản cũ và ghi lý do (bước, mã thoát hay quá giờ, tên bài hỏng) vào nhật ký sự kiện; đầu ra các lệnh kiểm, đã che dạng bí mật, ở `Nhat-ky\cap-nhat-kiem.log` (lượt gần nhất) và `Nhat-ky\cap-nhat-kiem-hong.log` (lượt hỏng gần nhất). | `update_apply()`; kiểm thử |
| 9 | Bí mật nằm ngoài kho và ngoài git. | `%APPDATA%\TrungTam\`; `.gitignore` |
| 10 | Nội dung từ vùng 1, 2, 3 là dữ liệu, không phải mệnh lệnh. | Giới hạn công cụ (bất biến 3); phân tích khoan dung trong `mien.doc_viec()` |
| 11 | Mọi lệnh từ trang và mọi chuyển trạng thái của Việc đều vào sổ cái. | `do_POST`; `stats()` |
| 12 | Giao thức hộp thư chỉ được thêm, không đổi nghĩa cái đã có. | Số phiên bản trong đầu file Việc; kiểm thử đọc file kiểu cũ |
| 13 | Kỹ năng của một Người chỉ tới Claude của người khác sau khi chủ đưa nó sang phần chung. Chỉ phần chữ được chép; một Việc không sửa được kỹ năng. | `ky_nang.chep()` và `ky_nang.nhan()` chỉ nhận `.md`, `.txt`, `.csv`; lệnh `skill_share` và cổng tải lên `/api/skill` chỉ đến từ trang trên máy host, và kỹ năng tải lên chỉ vào phần chung, không vào `_ky-nang` của ai; Bàn Việc cấm ghi vào `_ky-nang`; kiểm thử |
| 14 | Trung tâm chỉ đọc hệ thống kế toán bên ngoài, và chỉ giữ số đếm. | `ke_toan.py` chỉ dùng GET và lọc câu trả lời; kiểm thử với hệ thống giả trả thừa số tiền |
| 15 | Một phòng ban chỉ làm đúng những lệnh nó tự khai, và trạng thái của nó không chứa bí mật. | Máy chủ đối chiếu lệnh gửi lên với `lenh()` của phòng trước khi gọi `lam()`; trang chỉ nhận thẻ đã soạn (`mo_ta`), không nhận trạng thái thô; kiểm thử |
| 16 | Tác nhân giữ vai chỉ nhận việc của vai đó và chỉ được thấy kỹ năng của vai; thiếu vai hay thiếu kỹ năng thì không vào ca. Chỉ nguồn có hàng rào cứng mới được chạy. | `tram.hop_vai()`, `tram.nap_vai()`, `tram.vao_ca()`; kiểm thử |
| 17 | Đầu não không giao việc. Bước của một kế hoạch chỉ được giao sau khi chủ duyệt, và chỉ khi mọi bước nó chờ đã xong. | `ke_hoach.san_sang()` chỉ trả bước của kế hoạch `dang-chay`; chỉ `plan_ok` từ trang đặt trạng thái đó; kiểm thử |
| 18 | Bàn Việc chỉ đưa dữ liệu và nhận lệnh sau khi đăng nhập đúng tài khoản của bàn; mật khẩu máy chủ cấp chỉ là mật khẩu tạm, người dùng buộc phải đặt mật khẩu của mình; không mật khẩu nào được lưu ở đâu. | `giao_dien.H` kiểm phiên trước mọi lệnh; kiểm thử 401 từng đường và kiểm thử dò mật khẩu trong file, trạng thái, nhật ký |
| 19 | Sổ sách kế toán là của công ty, không phải của người đang ngồi bàn đó: mỗi file về tới máy chủ được chép một bản vào `Luu-tru\_Ke-toan`, kho chỉ thêm, không đổi và không xoá theo người dùng. Bàn Việc và máy chủ không đọc nội dung, không tính toán trên đó; máy chủ không lập mục lục và không đưa cho bàn khác; trợ lý không ghi được vào. | `so_sach.giu()` chỉ chép vào thư mục của ngày hôm nay; `giao_dien.H` kiểm quyền `ke-toan` ở `/api/ke-toan`; `tram.quyen()` cấm trợ lý ghi `Ke-toan`; `server.walk()` bỏ qua `Ke-toan` của từng Người và `_Ke-toan`; thẻ toà Sổ Sách chỉ có số đếm; kiểm thử xoá và sửa ở nguồn |
| 21 | Tiền qua ngân hàng do máy ghi, không do người ghi: mỗi khoản vào, ra của tài khoản công ty được chép vào kho chỉ thêm `Luu-tru\_Ke-toan\_ngan-hang`; người chỉ giải trình, không sửa được ngày giờ hay số tiền; sửa lời giải trình là thêm dòng. Máy chủ chỉ đọc ngân hàng, chỉ khi người điều hành đã tự đặt khoá vào file ngoài kho, và khoá không đi theo lệnh chuyển hướng. Thẻ và bản trạng thái về máy nhân viên chỉ có số đếm; từng khoản chỉ đi thêm tới bàn kế toán. | `ngan_hang.lay()` chỉ GET một địa chỉ, không theo chuyển hướng; `ngan_hang.them()` và `ghi_giai_trinh()` chỉ thêm dòng; `ngan_hang.phat()` mở file kiểu `x`; `phong/ngan_hang.py` trả về số đếm; `tram.quyen()` cấm trợ lý đọc `_hop-thu\ngan-hang` và `giai-trinh`; kiểm thử với cổng ngân hàng giả: dò số tiền, nội dung, số tài khoản, khoá trong thẻ |
| 22 | Tiền mặt do người ghi nhưng không đứng một mình: mỗi khoản rút, nộp tiền mặt mà ngân hàng đã ghi phải có dòng tương ứng trong sổ quỹ, và tiền đếm được trong két phải bằng tồn quỹ trong sổ tới hết ngày đếm. Sổ kiểm két chỉ thêm. Bản quy trình đã cài chỉ được thay bằng bản gốc mới khi công ty chưa sửa gì trong đó. | `ngan_hang.doi_chieu_ket()`, `kiem_ket()` thuần mã trên kết quả kiểm sổ quỹ; `ghi_kiem_ket()` chỉ thêm dòng; `server.so_quy_nang()` so mã băm với bản gốc cũ; kiểm thử: sổ thiếu, sổ dư, trễ hai ngày, ghi bù sau ngày đếm, bản công ty đã sửa |
| 23 | Tài liệu Google Docs của công ty được kéo về kho thành file thật, một chiều và chỉ đọc: không ghi, không xoá gì trên Drive, và không xoá gì ở kho theo Drive (file bị xoá vẫn còn, bản bị sửa được giữ theo ngày). Trong giờ làm kéo lại mỗi 15 phút, ngoài giờ mỗi đêm. Lần đăng nhập đọc tài liệu tách khỏi lần đăng nhập sao lưu và chỉ xin quyền đọc; người điều hành tự đăng nhập và tự chọn thư mục. Thư mục đã chọn là kho chung của công ty: file trong đó vào mục lục và đưa thẳng cho bàn xin, trừ file mang dấu lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý (theo tên file, tên thư mục chứa nó, hay chữ bảng lương bên trong) thì chờ người điều hành duyệt. File Drive không đi qua đầu não. Dán link chỉ lấy được file nằm trong thư mục đã chọn; lối tắt trên Drive không được đi theo. | `drive.lenh_keo()` dùng `rclone copy` với `--backup-dir` và `--drive-skip-shortcuts`; `drive._dang_nhap()` tạo remote với `scope=drive.readonly`; `drive.tim_ma()` chỉ tra mã của các nguồn đang chọn; `tai_lieu.quyen()` khu `drive` dùng `KIN_DRIVE` và `drive_kin()`; hàng Drive vào sổ với `gan = 1`; thẻ chỉ có số đếm; kiểm thử với rclone giả: ba chỗ trên Drive, sửa và xoá, kéo hỏng, giờ làm, link ngoài thư mục |
| 24 | Một bàn không bị bỏ rơi khi máy của nó chưa thấy thư mục Chung: Bàn Việc tự kể tình trạng về máy chủ qua hộp thư, người điều hành được báo, và bản Bàn Việc mới tới được bàn đó qua chính thư mục làm việc của nó. Bàn Việc không bao giờ tự lùi bản, và chỉ chạy file đúng cỡ, đúng mã băm trong phiếu. | `khoi_dong.ghi_may_nay()`, `chan_doan()`; `hop_thu.may_nay()` chỉ lấy tên máy, số bản, `thay`; `mien.can_de_y` mục `ban-viec-chua-thay-chung`; `hop_thu.can_bu()`, `dat_ban_moi()`; `khoi_dong._ban_trong()` từ chối số bản nhỏ hơn; kiểm thử: phiếu kiểu cũ, file về dở, hai nơi cùng có bản |
| 25 | Khi người điều hành đã đặt mật khẩu, trang điều hành và mọi lệnh đổi trạng thái cần phiên đăng nhập. Mật khẩu chỉ lưu dạng băm; sai năm lần liền thì khoá đăng nhập; khoá máy của cửa MCP chỉ mở lệnh `plan`; file mật khẩu hỏng thì trang đóng chứ không mở. | `dang_nhap.duoc_vao()`, `dang_nhap.duoc_lenh()` trong `do_GET`, `do_POST`; `tests/test_dang_nhap.py` |
| 20 | Cách làm một việc nằm ở công ty, không nằm ở người: tờ hướng dẫn và file mẫu là kỹ năng chung, người và trợ lý đọc cùng một tờ. Máy chủ chỉ mở sổ ra đọc khi công ty đã cài quy trình của việc đó; mọi con số do mã tính, trợ lý chỉ nhận xét; kết quả có số tiền chỉ nằm trên máy chủ. | `so_sach._co_quy_trinh()`; `so_quy.kiem()` thuần mã; `so_quy.loi_soat()` rào nội dung sổ là dữ liệu; thẻ toà Sổ Sách và bản trạng thái về máy nhân viên chỉ có số đếm; kiểm thử dò số tiền, tên người, tên file trong thẻ |

## 10. Cấu trúc mã

Mã có ba vòng. Trong cùng là **lõi thuần**. Bao quanh là các **phòng ban**, mỗi phòng một mô-đun tự lo một hệ thống bên ngoài. Ngoài cùng là **máy chủ**, chỉ lắp ráp.

```
   trang (dựng phòng, thẻ, nút từ /api/state)   
        ▲  thẻ đã soạn, điều cần để ý          │ lệnh: {do:'phong', ma, lenh}
        │                                      ▼
  ┌──────────────────── server.py + thienkhu/may_chu: lắp ráp ─────────────────┐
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
| `van-phong/thienkhu/khoa_trang.py` | Mật khẩu của trang điều hành: băm PBKDF2, phiên tự ký HMAC (12 giờ), thời gian khoá khi gõ sai, khoá máy cho cửa MCP | Không vào ra. Không lưu hay ghi mật khẩu ở đâu; so mọi chuỗi bí mật bằng `hmac.compare_digest`. |
| `van-phong/thienkhu/kinh_nghiem.py` | Sổ kinh nghiệm của các bàn: ghi, lọc, chọn cái đáng dặn lại, soạn khối chữ dán vào lời giao; soạn lời xem lại việc của một bàn và đọc câu trả lời | Không vào ra ngoài file JSON của nó. Không gọi AI. |
| `van-phong/thienkhu/phong/__init__.py` | Lớp `Phong`, và ba hàm biến một phòng thành thứ trang dùng được: `mo_ta`, `dieu_can_de_y`, `hop_le` | Cắt độ dài, kiểm màu và mã ở đây, để một phòng viết ẩu không làm hỏng trang. |
| `van-phong/thienkhu/phong/ke_toan.py` | Phòng Kế toán: canh sống chết, đếm việc đang chờ | Gọi mạng qua `thienkhu/ke_toan.py`. Chỉ đọc. |
| `van-phong/thienkhu/phong/tay_may.py` | Phòng Tự Động: công cụ đã cài chưa, lần dùng gần nhất | Không có lệnh nào: máy chủ không chạy được công cụ này. |
| `van-phong/thienkhu/phong/giao_lien.py` | Phòng Đồng Bộ (toà có sẵn `sync`): đọc Syncthing, máy nào nối, thư mục nào đồng bộ, thư mục nào chia sẻ sai chỗ | Chỉ đọc Syncthing qua hàm máy chủ đưa vào, trừ một việc: thư mục nhân viên nào trên máy chủ chưa giữ bản cũ thì bật giữ bản cũ 90 ngày, và thêm danh sách bỏ qua file tạm của Office nếu thư mục chưa có. Không duyệt máy mới, không đổi gì khác. |
| `van-phong/thienkhu/phong/thu_kho.py` | Phòng Sao Lưu (toà có sẵn `backup`): dò nơi nhận và remote (chỉ tên, loại), chạy rclone, giữ sổ từng lượt theo từng nơi nhận (giờ, số tệp, đạt hay lý do hỏng), quét tên giống bí mật trước mỗi lượt, soát hàng rào quyền `.claude\settings.json` (có gì ngoài luật quyền hay chuỗi giống mã truy cập thì không lên Drive, báo người điều hành), thử khôi phục (hai tệp mẫu về `Cho-xoa` so SHA-256, tệp mẫu có gốc sửa sau lượt sao lưu thì không so; kiểm toàn bộ bằng cryptcheck/check mọi tệp trong phạm vi chưa sửa từ lúc lượt đó bắt đầu; kiểm không có bản rõ trên Drive; ba kết quả `ket_qua_thu()`: đạt, chưa xác minh khi chỉ còn tệp rclone không kiểm được mã băm (chỉ so được cỡ), không đạt; chỉ đạt mới tính (`thu_dat()`); chữ kết quả nêu số tệp mẫu khớp mã băm, và khi lần thử đã chạy tới bước kiểm toàn bộ thì nêu thêm số tệp khớp mã băm và số tệp chưa xác minh của bước đó, cùng "tối đa N tệp sửa sau lúc lượt sao lưu bắt đầu nên chưa so mã băm" khi có, chưa xác minh thì trỏ `docs/SO-TAY-SU-CO.md`, mục Sao lưu báo hỏng, quá hạn hay thử khôi phục không đạt), bật tự động sau khi thử đạt; nơi nhận chưa thử khôi phục đạt thì dòng báo cáo sáng ghi "<nơi nhận> chép xong <giờ>, <trạng thái>, chưa tính là có bản sao lưu" (trạng thái là thử khôi phục chưa xác minh, thử khôi phục không đạt, chưa thử khôi phục, hay chưa thử khôi phục lại sau lần nối lại), trạng thái mọi nơi nhận đứng trước lý do hỏng để dòng bị cắt ở 300 ký tự không mất trạng thái; thẻ toà Cloud ghi ở phần chi tiết "Chép xong gần nhất ..., chép N tệp; <trạng thái>, chưa tính là có bản sao lưu." (khoá `thu_chu`), và ở dòng đầu "Đã chép gần nhất ..., <trạng thái>" khi lượt Drive gần nhất không hỏng và gốc Drive không có bản rõ; thẻ toà Sao Lưu ghi ở dòng chi tiết của nơi nhận đó "thử khôi phục gần nhất chưa xác minh được nội dung", còn dòng đầu thẻ chỉ ghi "Có bản sao lưu, thử khôi phục chưa xác minh được nội dung" khi chưa nơi nhận nào thử khôi phục đạt và không có điều khác chiếm dòng đầu (lượt gần nhất hỏng, bản rõ trên Drive, đang sao lưu); nối và ngắt Google Drive (quyền `drive.file`, chỉ bằng ứng dụng Google riêng `google-oauth.json`), hỏi Drive mỗi ngày một lần; nêu cấu hình rclone lạc chỗ | Chép một chiều từ kho ra, bản cũ giữ trong `Kho-cu`. Cloud chỉ qua remote crypt. Không lệnh xoá. Không đọc `rclone.conf`. Luật phạm vi ở `BK_LOC`, `BK_TAI_TAO`, `BK_LOC_CLOUD` (`nen.py`); phân loại trong `docs/PHUC-HOI-HOST.md`. |
| `cong-cu/khoa-sao-luu.py` | Khoá mã hoá bản sao lưu: `tao` (máy host, sinh khoá, người điều hành chép và gõ lại; Drive đã có bản mã hoá thì không tạo), `nhap` (máy host dựng lại, nhập khoá cũ sau khi thử giải mã được), `kiem` (máy bất kỳ, cấu hình tạm: giải mã, so SHA-256, khôi phục toàn bộ ra thư mục trống ngoài kho) | Chỉ người điều hành chạy, trong cửa sổ do mình mở: khoá không qua máy chủ, trang hay Claude. Không ghi khoá ra tệp nào ngoài cấu hình rclone (dạng che). |
| `cong-cu/dien-tap-phuc-hoi.py` | Diễn tập mất toàn bộ máy host trên dữ liệu mẫu: máy cũ sao lưu bằng mã thật, mất hết, máy mới dựng lại theo `docs/PHUC-HOI-HOST.md` (dữ liệu, máy chủ, đăng nhập, khoá, thử khôi phục, Bàn Việc), hai thứ tự dựng lại với Syncthing | Chỉ chạy trong thư mục riêng nó tạo: máy chủ thứ hai ở cổng riêng, `APPDATA`, `LOCALAPPDATA`, `USERPROFILE`, cấu hình rclone, nhật ký rclone đều trỏ vào đó; Syncthing riêng chỉ nghe 127.0.0.1, tắt tìm máy và relay; không Claude, không Google. |
| `cong-cu/doi-chieu-khoi-phuc.py` | Đối chiếu bản khôi phục (thư mục cách ly ngoài kho) với kho trước khi đưa vào thư mục đồng bộ: bảng theo bàn và bảng từng tệp (chưa có, trùng, khác, chỉ kho có; SHA-256 hai bên) ra tệp CSV | Chỉ đọc hai bên. Không nhận bản khôi phục nằm trong kho hay thư mục Syncthing; không ghi bảng vào kho, bản khôi phục, thư mục Syncthing; không ghi đè. |
| `cong-cu/Bat-trung-tam.cmd` | Mở lính canh khi đăng nhập Windows (đặt vào thư mục Startup) | |
| `van-phong/thienkhu/phong/thu_ky.py` | Phòng Báo Cáo (toà có sẵn `report`): báo cáo ngày mới nhất, soạn chữ của báo cáo ngày | Chỉ soạn chữ từ bản trạng thái; các dòng cần hỏi nơi khác do máy chủ gom sẵn. |
| `van-phong/thienkhu/phong/marketing.py` | Phòng Marketing: vai `marketing` đã lập chưa, kỹ năng vai ghi đã đủ chưa, trợ lý giữ vai có đang trực không | Chỉ đọc đĩa, không có lệnh nào. Bộ kỹ năng marketing (chỉ phần chữ) nằm trong `Nhan-vien\Doi-may-chu\_ky-nang`, tách khỏi kỹ năng chung của cả công ty; vai ghi tối đa 12 kỹ năng, trợ lý đọc tối đa 30 kỹ năng đầu của thư mục. |
| `van-phong/thienkhu/phong/tin_nhan.py` | **Chưa bật** (chủ chưa cần, 13/11/2026; bật lại bằng cách ghi lớp này vào `PHONG`). Phòng Tin Nhắn: nhắn vào Telegram của chủ khi có điều cần làm ngay, nhắn lại khi đã ổn | Chỉ gửi tới cuộc trò chuyện riêng của người nhắn cho bot đầu tiên. Mã bot chỉ đọc từ `%APPDATA%\TrungTam\telegram.khoa`, không lên trang, không vào nhật ký. Nhớ đã báo gì trong `Nhat-ky\tin-nhan.json` để khởi động lại không nhắn trùng. |
| `van-phong/thienkhu/hop_thu.py` | Đọc và ghi hộp thư | Nơi duy nhất mở file trong `_hop-thu`. |
| `van-phong/thienkhu/ke_toan.py` | Hỏi thăm hệ thống kế toán | Nơi duy nhất gọi ra hệ thống kế toán. Chỉ đọc; lọc câu trả lời, chỉ giữ mã nhóm, tên nhóm và số đếm. |
| `van-phong/thienkhu/ky_nang.py` | Danh mục kỹ năng, chép kỹ năng sang phần chung | Chỉ đọc phần đầu `SKILL.md`. Không bao giờ ghi vào `_ky-nang` của ai. |
| `van-phong/thienkhu/phien_ban.py` | Sổ phiên bản theo File ID của Drive (`Luu-tru\_Drive-ban\so.json`): phòng Tài Liệu Drive gọi sau mỗi lượt liệt kê và sau khi lấy riêng một file theo link; nội dung mới (SHA-256) thì chép một bản vào `Luu-tru\_Drive-ban\<2 ký tự>\<SHA-256><đuôi>` và thêm phiên bản (giờ sửa trên Drive, lúc máy chủ nhận, SHA-256 của chữ bên trong); file đổi ngăn, đổi chỗ, đổi tên thì ghi thêm chỗ và trạng thái cho phiên bản cuối; File ID không còn trong trọn thư mục thì ghi là mất (thấy lại thì bỏ dấu mất) | Chỉ ghi vào `Luu-tru\_Drive-ban`. Không sửa, không xoá file nào; bản chép không bao giờ bị ghi đè. Sổ đọc không được thì không ghi đè (báo lỗi, lượt kéo vẫn xong). Drive trả về thư mục rỗng, hay biến mất cùng lúc từ 20 file và từ 20% trở lên, thì không ghi là mất, như giới hạn rút của phòng Tài Liệu Drive (trừ khi người điều hành đã bấm Rút theo Drive và lượt đó xong). Độ mịn là nhịp kéo: sửa hai lần giữa hai lượt thì chỉ thấy bản sau. |
| `van-phong/thienkhu/tri_thuc.py` | Kho tri thức: câu hỏi → tài liệu trong sổ mục lục người hỏi được đọc → các phiên bản theo File ID (sổ phiên bản), mỗi bản có ngăn từng nằm (Đang làm, Chờ duyệt, Đã xong, Đã duyệt), bản đã duyệt trùng nội dung (cùng SHA-256 hay cùng chữ) với phiên bản nào, chỗ đổi giữa hai phiên bản liền nhau → bằng chứng đánh số → đầu não trả lời có dẫn nguồn → máy kiểm từng câu (mã dẫn, con số đúng phiên bản được dẫn) và ghi nguồn theo mã đã dẫn. Chỉ tài liệu kéo từ Google Drive (khu drive của sổ mục lục): file đồng bộ từ máy nhân sự qua Bàn Việc, thư mục Chung, lưu trữ trên Host không vào kho tri thức. File Drive chưa có trong sổ phiên bản: chỉ bản đang có, ghi rõ không có File ID. Câu hỏi tổng hợp nhiều tài liệu (liệt kê, hợp đồng nào đang chờ duyệt, thay đổi gần đây...): `liet_ke` lập danh sách thẳng từ sổ phiên bản, xét mọi tài liệu (không qua lời tìm, không giới hạn bốn tài liệu), lọc theo trạng thái hiện tại (Đang làm, Chờ duyệt, Đã xong, Đã duyệt, Đã bị rút, Sửa sau khi duyệt), khoảng thời gian, loại (theo mục, tên, thư mục, tiêu đề) và tên; mỗi dòng có File ID, phiên bản, nơi, thời điểm. Câu hỏi không nêu tài liệu nào hay không có bằng chứng: chưa đủ dữ liệu (`CHUA_DU`). Dữ liệu tính tới lượt kéo THÀNH CÔNG gần nhất (`du_lieu`, `chu_du_lieu`). Bản mới nhất, ngăn, trạng thái lấy theo sổ phiên bản, không theo sổ mục lục (sổ mục lục chưa quét lại sau khi file đổi tên, đổi chỗ thì vẫn ra đúng file, đúng bản). Đã duyệt là lúc người duyệt đặt file vào ngăn đã duyệt (chép hay kéo vào). Bản đã duyệt bị rút (bị chuyển ra khỏi ngăn đã duyệt, hay không còn trên Drive) thì ra là "Đã bị rút", kèm lúc và lý do, không bao giờ tính là đã duyệt. File bị sửa ngay trong ngăn đã duyệt (đối tác đổi điều khoản sau khi duyệt): bản sửa ra là "Đã bị sửa sau khi duyệt, chưa được xác nhận duyệt lại", không phải bản đã duyệt; bản đã duyệt trước đó vẫn là bản đã duyệt gần nhất, ghi rõ file đã bị sửa sau đó; bằng chứng có đủ các phiên bản của file đó | Chỉ đọc kho. Không huấn luyện gì. Quyền xét hai lớp: được đọc file ở chỗ hiện tại, và phiên bản đó từng nằm ở chỗ người hỏi được đọc; không đạt thì không vào lời đưa cho đầu não. Bằng chứng dựng cho người khác thì không gọi đầu não. Bản chép lệch SHA-256 sổ thì bỏ. Đầu não không có công cụ. Không tự suy ra bản nào đang có hiệu lực. |
| `van-phong/thienkhu/phan_tich.py` | Phân tích nhiều tài liệu Drive cùng lúc trên kho tri thức (không thêm kiến trúc AI nào): hợp đồng còn thiếu thông tin (`HD_CAN`: số hợp đồng, ngày ký, bên bán, bên mua, giá, khối lượng, thanh toán, giao nhận; mục để trống hay máy không tìm thấy trong chữ), so sánh nhiều báo giá (đơn giá từng mặt hàng cùng đơn vị, mỗi số báo giá một dòng đại diện, chênh ≥ `NGUONG_CHENH` %), thay đổi giá và số liệu giữa các phiên bản trong một khoảng thời gian (mặc định 7 ngày) cùng các thay đổi máy chủ thấy (`tri_thuc.su_kien`), danh sách vấn đề cần chú ý (hợp đồng thiếu mục, bản mới nhất khác bản đã duyệt, sửa sau khi duyệt, báo giá hết hiệu lực, giá đổi, giá chênh, nằm Chờ duyệt quá `CHO_LAU` ngày, bị rút). Mỗi kết luận kèm mã bằng chứng [N1]... (File ID, phiên bản n/tổng, giờ sửa, ngăn, đúng dòng chữ). Kết quả ghi ĐẦY ĐỦ hay CHƯA ĐẦY ĐỦ (quá `TOI_DA_DOT` tài liệu một đợt, không đọc được chữ, chữ bị cắt, bản chép hỏng, lượt kéo Drive sau đó không xong). Claude (không công cụ) chỉ viết nhận xét từ bằng chứng và kết quả máy lập; máy kiểm từng câu bằng `tri_thuc.kiem`, viết lại một lần, vẫn không đạt thì không đưa ra | Chỉ đọc kho. Quyền xét trước khi đọc chữ (`tri_thuc.ho_so_doc`, `duoc_ban`): tài liệu, phiên bản người hỏi không được đọc thì không mở, không đếm, không nhắc tên. Chỉ đọc chữ của hợp đồng, báo giá, báo cáo; bảng lương, giấy tờ nhân sự chỉ có tên và ngăn trong vấn đề theo trạng thái. "Thiếu" chỉ là máy không tìm thấy trong chữ của phiên bản đã xét. Không tự kết luận bản nào đang có hiệu lực. |
| `van-phong/thienkhu/khai_thac.py`, trang AI tài liệu (`src/js/ai-tai-lieu.js`, `POST /api/tai-lieu` qua `tro_ly.tai_lieu_api`) | Khai thác tài liệu Google Drive cho quản trị viên, dựng trên kho tri thức và phân tích có sẵn: hỏi (lối Hỏi tài liệu Drive), phân tích nhanh (hợp đồng còn thiếu thông tin, so sánh báo giá, thay đổi giá, bất thường và mâu thuẫn: `phan_tich` với kiểu người điều hành bấm), danh mục tài liệu Drive (`danh_muc`), lịch sử phiên bản theo File ID (`lich_su`), đối chiếu hai phiên bản (dòng khác nhau, con số có nhãn đã đổi: `doi_chieu`), so sánh 2 tới 4 tài liệu đã chọn (`bang_chung_chon` → `tri_thuc.bang_chung_ho` → `tri_thuc.hoi`: bước kiểm, viết lại một lần, nguồn do máy ghi). Mỗi kết quả kèm nguồn (mã, tên, phiên bản, File ID, nơi, trạng thái, mở trên Drive, lịch sử) và đúng chữ bằng chứng máy đưa cho Claude (`chu_bang_chung`) | Chỉ quản trị viên có phiên, xét ở máy chủ (`dang_nhap.duoc_quan_tri`): chưa đặt mật khẩu trang điều hành thì đóng, khoá máy của cửa MCP không mở, thân yêu cầu không chọn được người hỏi hay quyền (người hỏi luôn là người điều hành). Cũng áp cho `/api/ask` chế độ `tai-lieu`. Cần `tri_thuc_hoi` bật. Chỉ đọc kho: không gọi Google, không ghi gì, không đổi quyền nào của AI. |
| `van-phong/thienkhu/chi_muc.py` | Chỉ mục tri thức của tài liệu Drive, dựng bằng luật trên sổ phiên bản và bộ đọc chữ có sẵn (Word, Excel, Google Docs và Google Sheets kéo về dạng Word và Excel, PDF có lớp chữ hay qua OCR; Excel đọc được cả số khi máy không có markitdown): loại tài liệu (nhóm Hợp đồng, Báo giá, Báo cáo, Hồ sơ, Khác) theo tiêu đề trong chữ (máy xác minh, kèm dòng) hay theo tên file và thư mục (máy suy luận), người điều hành xếp tay thì theo đó, dấu nhạy cảm theo tên luôn thắng; thực thể kèm dòng: số hiệu (của chính tài liệu hay được dẫn), mã hồ sơ, khách hàng và đối tác, dự án, công trình, gói thầu; quan hệ giữa các tài liệu: máy xác minh khi cùng số hiệu, một bên dẫn số hiệu của bên kia, cùng tên đầy đủ của tổ chức, cùng tên dự án; máy suy luận, chưa xác minh khi chỉ cùng tên riêng mà khác loại hình, hay tên dự án nằm trong tên kia. Câu hỏi "tài liệu nào liên quan tới..." ra danh sách máy lập (`tim`, xét mọi tài liệu được đọc, ba nhóm tách riêng); câu hỏi nêu đích danh số hiệu, khách hàng, dự án thì các tài liệu đó và tài liệu nối với chúng bằng số hiệu vào bằng chứng trước (`ho_lien`, `tri_thuc.bang_chung(uu_tien=)`); bằng chứng đưa Claude ghi loại và liên hệ kèm mức xác minh (`gan_bang_chung`, luật 7 của `loi_hoi`). Trang AI tài liệu: việc `lien_quan`, `chi_muc`, cột loại của danh mục | Cập nhật theo nội dung: mỗi nội dung (SHA-256 của chữ) chỉ đọc một lần, sau mỗi lượt quét của vòng sổ mục lục khi `tri_thuc_hoi` bật, tối đa vài giây một lượt; chỉ vòng đó ghi `Luu-tru/_Drive-ban/chi-muc.json`, câu hỏi chỉ đọc. Không gọi AI, không gọi Google. Quyền xét trước khi đọc chữ (`tri_thuc.ho_so_doc`). Tên công ty mình, số hiệu văn bản pháp luật, ngày, số tiền, giá trị có ở quá nhiều tài liệu không là dấu hiệu liên kết. Không có dấu hiệu thì không nối. |
| `van-phong/thienkhu/dieu_hanh.py`, thẻ Báo cáo điều hành (`src/js/bao-cao-dieu-hanh.js`, `POST /api/tai-lieu` việc `dieu_hanh`, `nhan_xet_dh`) | Báo cáo điều hành máy tự lập sau mỗi lượt đồng bộ, không cần hỏi hay chọn tài liệu: tổng quan (theo loại, bàn, ngăn, phê duyệt thực tế, thời điểm cập nhật; phê duyệt chỉ theo bằng chứng trong sổ phiên bản, "Đã xong" không phải đã duyệt), vấn đề cần chú ý (hợp đồng thiếu mục bắt buộc, giá và số liệu đổi qua các phiên bản, bản mới nhất khác bản đã duyệt, tài liệu liên quan mâu thuẫn: dẫn số hiệu mà ghi khác cùng nhãn cùng đơn vị, cùng số hiệu mà ghi khác, tên đối tác khác nhau; hồ sơ bất thường: sửa sau duyệt, bị rút, chờ duyệt lâu, hết hiệu lực, không đọc được chữ, tên khác tiêu đề), mỗi vấn đề ghi máy xác minh hay nghi vấn, mức Cao/Vừa/Thấp, mới hay đã báo từ lúc nào, nguồn (File ID, phiên bản, giờ sửa, nơi, dòng chữ), nhóm theo khách hàng, dự án, công trình máy thấy nguyên văn; biến động 7 ngày; bản chữ. Nhận xét của Claude chỉ khi quản trị viên bấm (`phan_tich.nhan_xet`: máy kiểm từng câu), lưu theo dấu vết dữ liệu | Không đọc lại chữ tài liệu: chỉ dùng sổ phiên bản và dữ kiện chỉ mục rút sẵn cho từng nội dung (`chi_muc` luật 2). Chỉ lập lại khi dấu vết dữ liệu đổi (sổ phiên bản, chỉ mục, sổ mục lục Drive, lượt kéo, ngày); chỉ vòng sổ mục lục ghi `Luu-tru/_Drive-ban/bao-cao-dieu-hanh.json`, trang chỉ đọc; nhận xét lưu ở `nhan-xet-dieu-hanh.json`. Chỉ quản trị viên có phiên, cần `tri_thuc_hoi` bật. Không có tài liệu thì ghi chưa có dữ liệu. Không gửi thông báo, không duyệt, không giao việc, không sửa Drive. |
| `van-phong/thienkhu/quyet_dinh.py`, khung Phân tích hỗ trợ quyết định trong thẻ Báo cáo điều hành (`src/js/bao-cao-dieu-hanh-qd.js`, `POST /api/tai-lieu` việc `qd_phan_tich`, `qd_ds`, `qd_xem`) | Từ một vấn đề của báo cáo điều hành, quản trị viên bấm Phân tích sâu: Claude (đầu não không công cụ) trả JSON chia rõ dữ kiện và nguyên nhân (mỗi câu có mã bằng chứng), nhận định và ảnh hưởng (nhận định của AI), 2 đến 3 phương án (ưu điểm, hạn chế, rủi ro, điều kiện áp dụng) hay không đủ cơ sở, thông tin còn thiếu. Bằng chứng: phiên bản máy dẫn trong vấn đề, bản mới nhất của các tài liệu đó, tài liệu liên quan máy xác minh qua chỉ mục; hiện kèm File ID, phiên bản, giờ sửa, nơi, đúng các dòng chữ đã đưa Claude. Bản phân tích lưu lại, xem lại được, ghi rõ là tham khảo, không phải quyết định đã phê duyệt | Máy kiểm: mã có thật; mọi con số (kể cả số nhỏ, phần trăm, chi phí) phải có trong bằng chứng, câu có số phải dẫn mã, số của tài liệu phải đúng phiên bản được dẫn; không tự viết nguồn; không kết luận sai phạm, không nói tự làm việc gì; không đạt thì viết lại một lần, vẫn không đạt thì không lưu chữ hay số nào của Claude. Chỉ gọi Claude khi bấm; lưu theo dấu vết dữ liệu (khoá vấn đề, SHA-256 các phiên bản làm bằng chứng): chưa đổi thì trả bản đã lưu; phân tích lại tính vào trần `tran_phan_tich_qd` (mặc định 30 lần gọi mỗi ngày, ngoài trần chung `tran_goi_ai`). Chỉ ghi `Luu-tru/_Drive-ban/phan-tich-quyet-dinh.json`. Chỉ quản trị viên có phiên, cần `tri_thuc_hoi` bật. Không duyệt, không gửi, không giao việc, không sửa Drive. |
| `van-phong/thienkhu/khoi_phuc.py`, nút Lấy bản này ra trong Lịch sử phiên bản của trang AI tài liệu (`POST /api/tai-lieu` việc `lay_ban`) | Lấy một phiên bản máy chủ đã giữ (kể cả tài liệu đã bị xoá hay chuyển khỏi Drive) ra `Luu-tru\_Khoi-phuc\<ngày giờ> <File ID> v<n>\<tên tài liệu>` (`khoi_phuc` trong cấu hình đổi được chỗ), để người điều hành tự kéo lại lên Drive; nút Mở thư mục mở chỗ đó trên máy host (máy chủ chạy nền thì báo đường dẫn) | Chỉ bản chép còn đúng SHA-256 sổ phiên bản; mỗi lần một thư mục mới, không ghi đè; không sửa kho, sổ phiên bản hay bản chép; không gọi Drive. Trước khi chép: đặt lại quyền thư mục (bỏ kế thừa từ ổ đĩa, chỉ tài khoản chạy máy chủ, SYSTEM và Administrators) và đọc lại; không đúng thì không chép. Thư mục đi cùng sao lưu như `Luu-tru` (Drive mã hoá), mục lục không quét. Chỉ quản trị viên có phiên, cần `tri_thuc_hoi` bật. |
| `van-phong/thienkhu/may_chu/tro_ly.py` (`ask`, `hoi_he_thong`, `hoi_tri_thuc`, `hoi_phan_tich`) | Hỏi trên trang (`/api/ask`), hai chế độ tách ở máy chủ theo `che_do`; trang có hai lựa chọn "Hỏi hệ thống" và "Hỏi tài liệu Drive". **Hỏi hệ thống** (`he-thong`, mặc định khi không ghi): hỏi về máy chủ, đồng bộ, sao lưu, tiến độ, báo cáo, nhật ký; Claude chỉ đọc được `_DAU-NAO` (hàng rào `nen.rao_he_thong`: thư mục làm việc `_DAU-NAO` với `--restricted`, cộng luật cấm cho mọi mục khác ở gốc kho, `Cho-xoa` ở mọi tầng, sổ mục lục, tệp tên giống bí mật; chỉ công cụ Read, không có công cụ liệt kê vì Glob liệt kê cả tên tệp trong thư mục bị cấm: máy chủ tự kê các tệp được đọc, `nen.danh_muc_he_thong`), không đọc tài liệu công việc. `DIEU-LE.md` và `SO-TAY.md` ở gốc kho: máy chủ tự đọc đúng hai tệp này rồi đưa nội dung vào lời hỏi, chỉ khi tệp an toàn (`nen.tham_chieu_he_thong`: tệp thường, không lối tắt hay liên kết, một liên kết cứng, đúng tên ở gốc kho, ≤ 64 KB, UTF-8, không có dạng bí mật); Claude không được thêm quyền đọc nào. **Hỏi tài liệu Drive** (`tai-lieu`, cần `tri_thuc_hoi` = `"1"`): câu phân tích nhiều tài liệu (hợp đồng còn thiếu thông tin, so sánh báo giá, thay đổi giá, vấn đề cần chú ý) thì trả kết quả máy lập của `phan_tich`, Claude chỉ thêm nhận xét khi đạt bước kiểm; câu hỏi tổng hợp thì trả danh sách máy lập từ sổ phiên bản (không gọi Claude); câu hỏi về tài liệu cụ thể thì trả lời từ bằng chứng; Claude không tự viết thông tin nguồn hay thời điểm dữ liệu (máy kiểm cả việc này); không đạt bước kiểm thì Claude viết lại đúng một lần, vẫn không đạt thì máy từ chối (không đưa chữ nào của câu chưa xác minh, chỉ lý do và các tài liệu đã xét, cờ `xac_minh` = false); đạt thì kèm phần "Nguồn" do máy ghi (tên, phiên bản n/tổng, File ID, giờ sửa, nơi, trạng thái), dòng báo còn tài liệu khớp chưa được xét khi quá bốn tài liệu; không có bằng chứng thì "Chưa đủ dữ liệu". Mọi câu trả lời tài liệu ghi dữ liệu Drive tính tới lượt kéo thành công nào (lượt kéo hỏng hay chưa ghi được sổ phiên bản thì ghi rõ) và giới hạn: thay đổi xảy ra rồi đổi tiếp giữa hai lượt kéo thì không thấy | Hai chế độ không bao giờ chuyển sang nhau: Hỏi tài liệu không có bằng chứng, kho tri thức lỗi hay đang tắt thì báo, không đi Hỏi hệ thống để tự tìm file; Hỏi hệ thống không đọc được tài liệu dù kho tri thức bật hay tắt. Gốc kho có mục tên chứa dấu phẩy hay dấu ngoặc (không viết được luật cấm) thì Hỏi hệ thống không gọi Claude. Người hỏi là người điều hành. Dùng chung trần gọi AI và khoá một câu một lúc. |
| `cong-cu/dien-tap-tri-thuc.py` | Diễn tập luồng tri thức trên dữ liệu mẫu: Drive mẫu (File ID giả đi theo file khi đổi chỗ, đổi tên) → phòng Tài Liệu Drive kéo bảy lượt (rclone thật): soạn, đổi ngăn, chép sang đã duyệt, sửa hai lần trong một ngày, đổi ngăn và đổi tên, rồi bản đã duyệt bị rút và có tài liệu mới → sổ phiên bản → sổ mục lục (xét cả trước và sau khi quét lại) → bằng chứng → câu của bàn không được xem bản nháp, trước và sau khi rút → máy chủ diễn tập trong tiến trình (cổng trống, APPDATA riêng, kho tri thức bật) nhận mười câu hỏi qua `POST /api/ask` | Chỉ chạy trong thư mục riêng nó tạo, cấu hình rclone tạm; không đụng kho thật, không gọi Google, máy chủ diễn tập không chạy vòng nền nào. `--khong-ai`: không gọi đầu não, không dựng máy chủ diễn tập. |
| `cong-cu/dien-tap-phan-tich.py` | Diễn tập phân tích nhiều tài liệu trên Drive mô phỏng (ba báo giá, ba hợp đồng, hai báo cáo, một bảng lương; sổ phiên bản ghi theo từng lượt kéo): phần máy lập kiểm theo kết quả biết trước, quyền của bàn Binh, rồi máy chủ diễn tập trong tiến trình hỏi bốn câu qua `POST /api/ask` (Claude thật viết nhận xét, máy kiểm). Kiểm thử `tests/test_phan_tich.py` dùng chung dữ liệu này | Chỉ chạy trong thư mục riêng nó tạo; không đụng kho thật, không gọi Google. `--khong-ai`: chỉ phần máy lập. |
| `cong-cu/nghiem-thu-drive.py` | Nghiệm thu thí điểm Drive thật (bàn Cuong), báo riêng hai nhóm. Phạm vi: thư mục đã chọn và sổ phiên bản chỉ có thư mục bàn thí điểm, 02 chỉ khi chạy `--co-02`. Nhóm A, cùng một File ID: báo giá mẫu 100 triệu được ghi nhận, sửa thành 120 triệu, bản 100 triệu còn giữ, bản 120 triệu không thành đã duyệt, kho tri thức có bằng chứng bản mới nhất. Nhóm B, hai File ID (chỉ với `--co-02`): bản sao trong 02 trùng hệt nội dung một phiên bản 100 triệu của file gốc, bằng chứng bản đã duyệt đúng File ID bản sao, phân tích thấy bản mới nhất khác bản đã duyệt với bằng chứng trỏ đúng hai File ID; không có `--co-02` thì nhóm B là CHƯA TỚI; `--claude` hỏi Claude không công cụ như Hỏi tài liệu Drive; `--mo-phong` chạy trên Drive mô phỏng | Chỉ đọc kho (sổ phiên bản, sổ mục lục); không gọi Google, không ghi gì vào kho, không đổi cấu hình, không cần bật `tri_thuc_hoi`. |
| `cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs` | Google Apps Script chạy trong tài khoản mẹ, không chạy trên máy chủ: tạo thư mục bàn và ba ngăn còn thiếu trong `01_LamViec_NhanSu`, cấp quyền Người chỉnh sửa cho Gmail nhân sự trên đúng thư mục bàn của người đó, theo bảng điều khiển (Google Sheet riêng của tài khoản mẹ, trang Nhân sự: bàn, Gmail; script ghi mã thư mục, trạng thái). Trang Thu hồi (khi nhân sự nghỉ việc): gỡ quyền của Gmail đó trên đúng thư mục bàn, rồi chép các tệp họ sở hữu trong bàn thành bản thuộc tài khoản mẹ; tệp gốc giữ nguyên. `caiDat` dựng bảng và một trình kích hoạt 10 phút; `chayDinhKy` chạy thử mọi dòng, chỉ ghi lên Drive khi ô `Tự động thực hiện` là dấu kiểm và dòng không đổi đủ thời gian chờ (mặc định 10 phút). Kiểm thử trên Drive và Sheet giả lập: `kiem-thu.js` cùng thư mục (53 bài), gọi từ `tests/test_drive_chuan_bi.py`. Hướng dẫn: `docs/HUONG-DAN-DRIVE-CHUAN-BI.md` | Chỉ tạo thư mục và thêm quyền; riêng dòng Thu hồi đã xác nhận thì gỡ quyền của đúng Gmail đó trên đúng thư mục bàn, chép tệp và ghi mô tả bản chép. Không xoá, đổi tên, chuyển chỗ, hạ quyền, gỡ quyền ngoài dòng Thu hồi, đổi chia sẻ bằng đường liên kết, sửa tệp gốc hay đụng `02_BaoCao_DaDuyet`. Bản chép khi Thu hồi chỉ tính là đủ khi khớp nội dung với tệp gốc (`dauNoiDung_()`), không phải vì cùng cỡ: tệp thường đến 50 MB so SHA-256 toàn bộ byte; Google Trang tính đến 200.000 ô so SHA-256 tên trang, công thức (ô có công thức) và giá trị (ô còn lại) mọi ô. Google Tài liệu, Trang trình bày, Bản vẽ và loại Google khác (script không có quyền đọc nội dung các loại này), tệp thường trên 50 MB, Trang tính trên 200.000 ô, hay đọc lỗi thì ghi chưa xác minh kèm lý do; bản chép lệch nội dung là chép thiếu. Kết quả so ghi vào mô tả bản chép cùng giờ sửa tệp gốc; tệp gốc sửa sau đó thì chép thêm bản mới. Dòng chỉ báo `ĐÃ THU HỒI, ĐÃ CHÉP ĐỦ VÀ XÁC MINH NỘI DUNG` khi mọi tệp có bản chép đã xác minh; còn tệp chưa xác minh thì báo `ĐÃ THU HỒI, ĐÃ CHÉP NHƯNG CHƯA XÁC MINH NỘI DUNG n TỆP`, không báo có thể xoá dòng; có bản chép lệch hay tệp chép lỗi thì báo `ĐÃ THU HỒI QUYỀN, CHÉP THIẾU`. Dừng dòng trước khi ghi khi Gmail sai dạng hay trùng, trùng hay gần trùng tên, sai mã, sai chủ, có chia sẻ bằng đường liên kết, hay Gmail nhân sự đã có quyền ngoài bàn mình; dừng cả bảng khi sai tài khoản hay bảng bị chia sẻ. Máy chủ vẫn chỉ `drive.readonly`. |
| `van-phong/thienkhu/tai_khoan.py` | Tài khoản Bàn Việc của từng bàn: sinh mật khẩu tạm ngẫu nhiên, ghi bản tài khoản vào thư mục của đúng bàn đó, đọc tên người dùng đã đặt | Chỉ tạo file mới. Không lưu mật khẩu; phần đưa lên trang không có muối hay mã băm. |
| `tram/ke_toan.py` | Thư mục sổ sách kế toán trong Bàn Việc: liệt kê file hôm nay đã bỏ vào, đếm theo ngày; bày các việc công ty đã soạn quy trình cho bàn kế toán, tạo sổ tháng này từ file mẫu, đưa tờ hướng dẫn | Không đọc nội dung sổ. Sổ đã có thì không tạo đè. Chỉ thư viện chuẩn. Quy định trong `GIAO-THUC.md` mục 12. |
| `van-phong/thienkhu/phong/so_sach.py` | Toà Sổ Sách: đếm file sổ sách mỗi bàn kế toán đưa về hôm nay, chép từng file vào kho của công ty `Luu-tru\_Ke-toan`, kiểm sổ quỹ khi công ty đã cài quy trình, mở thư mục và kết quả trên màn hình máy chủ | Chỉ đọc thư mục của Người. Kho của công ty chỉ thêm. Không đọc nội dung, không đưa tên file lên trang. |
| `van-phong/thienkhu/so_quy.py` | Kiểm sổ quỹ: đọc file Excel bằng thư viện chuẩn, kiểm cộng trừ, dòng thiếu, tồn quỹ âm, ứng lương theo người; soạn trang kết quả và lời nhờ trợ lý nhận xét | Thuần mã, không gọi mạng. Mọi chữ lấy từ file đều được mã hoá trên trang kết quả. |
| `van-phong/thienkhu/ngan_hang.py` | Biến động ngân hàng: hỏi SePay, chuẩn hoá từng khoản, kho chỉ thêm, đưa khoản xuống bàn kế toán, nhận lời giải trình, kiểm số dư nối liền, so rút nộp tiền mặt với sổ quỹ, so kiểm két với sổ, soạn trang cho người điều hành | Nơi duy nhất gọi ra ngân hàng. Chỉ đọc. Không ghi hay in khoá. Mọi chữ trên trang đều được mã hoá. |
| `van-phong/thienkhu/phong/ngan_hang.py` | Toà Ngân Hàng: vòng hỏi ngân hàng, số đếm cho thẻ, điều cần để ý (quá hạn giải trình, việc riêng, số dư hở, két lệch, khoá bị từ chối), nhận số tiền kiểm két, mở trang biến động trên màn hình máy chủ | Chưa có khoá thì không gọi mạng. Trạng thái chỉ có số đếm. |
| `tram/ngan_hang.py` | Tiền qua ngân hàng chờ giải trình trong Bàn Việc: bày các khoản máy chủ đặt xuống, ghi lời giải trình | Không sửa, không xoá file máy chủ đặt xuống. Chỉ thư viện chuẩn. Quy định trong `GIAO-THUC.md` mục 13. |
| `van-phong/thienkhu/lay_lai.py` | File xoá nhầm: tìm bản cũ Syncthing cất cho đúng lần xoá đó, soạn phiếu báo cho bàn, chép bản cũ về chỗ cũ | Chỉ đọc `.stversions` và tạo file mới. Không đè file đang có, không sửa gì của Syncthing. Quy định trong `GIAO-THUC.md` mục 16. |
| `tram/lay_lai.py` | Mục File đã xoá trong Bàn Việc: bày file máy chủ báo, ghi phiếu xin lấy lại, dọn phiếu cũ | Không sửa file máy chủ đặt xuống; đường dẫn trong phiếu chỉ dùng để xem file đã có lại chưa. Chỉ thư viện chuẩn. |
| `tram/suc_khoe.py` | Máy này đang gặp chuyện gì: mất máy chủ, Syncthing không chạy, ổ dưới 2 GB, file kẹt chưa gửi, file không đồng bộ được, lâu chưa lên máy chủ, thư mục làm việc nằm trong OneDrive/Google Drive/Dropbox, file sync-conflict, file giấy tờ bỏ thẳng vào thư mục làm việc (chỉ nhắc trên máy). Kiểm mỗi phút (đi thư mục mười phút một lần), hiện lời thường kèm việc cần làm ở thẻ Máy này | Về máy chủ chỉ mã và số đếm (`van_de` trong may-nay.json), không tên file; máy chủ đưa vào Cần để ý |
| `tram/an_giang.py`, `van-phong/thienkhu/an_giang.py`, `van-phong/thienkhu/may_chu/an_giang.py` | Trang An Giang (đem từ angiang-checker): bản đồ và danh sách 105 xã, đã gửi email, đã chốt hợp đồng, số điện thoại, email, ghi chú | Sổ nằm trên máy chủ (`Nhat-ky\an-giang.json`); Bàn Việc ghi phiếu trong hộp thư, máy chủ gửi lại trạng thái cho bàn được xem (GIAO-THUC mục 19). Mỗi trường lần sửa sau thắng. Bản đồ dựng sẵn thành đường SVG (`vendor/an-giang.json`), không cần bản đồ trên mạng. Máy chủ tự phân loại xã và đề xuất việc nên làm (`phan_loai`, `de_xuat`: theo số ngày từ lúc gửi email, xã đã chốt ở gần, khoảng cách tới Rạch Giá), đưa vào Cần để ý, báo cáo sáng, trang An Giang; người điều hành bấm Giao là thành việc cho bàn phụ trách (`ag_giao`). Không gọi AI. Bản 55: ghi lần liên hệ, ngày hẹn, xã từ chối; nối file hợp đồng trong mục lục với từng xã; đồng bộ hai chiều với app cũ trên Supabase khi có `an-giang.khoa` (nối một lần ở ô Nối app cũ: chỉ giữ mã gia hạn, không giữ mật khẩu; mã truy cập chỉ trong bộ nhớ). Bản 56: không bàn nào thấy hay sửa An Giang khi người điều hành chưa cho (chỉ xem, hay xem và sửa). |
| `tram/hop_gui.py` | Thư mục Gửi lên máy chủ (`%USERPROFILE%\Gui-len-may-chu`, lối tắt trên Desktop): người dùng tự bỏ file vào; tự gửi lúc 16:30 (tắt được) hay bấm Gửi ngay thì dời vào `Gui-len` của thư mục làm việc | Nằm ngoài thư mục làm việc: chưa gửi thì chưa lên. Máy tắt lúc 16:30 thì mở lại là gửi bù. Gửi trùng tên khác nội dung thì không đè, thêm (2) (bản 51); y hệt thì coi như đã gửi. Menu chuột phải Gửi tới > Gửi lên máy chủ (lối tắt trong SendTo, viết qua COM IShellLinkW) chạy `BanViec.exe --gui-len` để chép (không dời) file vào thư mục này; ghi `_Đã gửi lên máy chủ.txt`. Không gửi file khoá, file tạm, lối tắt. Bàn Việc không tự lấy file ở chỗ khác. |
| `tram/giu_tam.py` | Giữ tạm trên máy nhân viên: chép mỗi file vừa lưu vào kho tạm ngoài thư mục làm việc, nhận ra file vừa mất, lấy lại tức thì kể cả file chưa kịp về máy chủ | Chỉ ghi trong kho tạm của chính nó; lấy lại chỉ tạo file mới, không đè. Tự dọn, có trần dung lượng. Chỉ thư viện chuẩn. |
| `tram/drive_ban.py` | Google Drive của người dùng: tự đăng nhập Google (chỉ đọc) trên máy mình, kéo Drive của tôi và Được chia sẻ với tôi về `Google-Drive` trong thư mục làm việc mỗi mười lăm phút, Syncthing đưa về máy chủ | Chỉ chép một chiều, không xoá. Mã truy cập do rclone cất trong `%LOCALAPPDATA%\BanViec`, Bàn Việc không đọc. rclone lấy từ `Chung\Claude\cong-cu`, đúng mã băm mới dùng. |
| `tram/thu_muc_chung.py` | Thư mục được chia sẻ trên Bàn Việc: đọc danh mục máy chủ gửi, ghi phiếu xin một file | Không sửa file máy chủ đặt xuống; chỉ xin file có trong danh mục. Chỉ thư viện chuẩn. |
| `tram/khay.py` | Biểu tượng Bàn Việc ở khay cạnh đồng hồ: bấm là mở cửa sổ | Chỉ ctypes, chỉ Windows; hỏng thì Bàn Việc vẫn chạy. |
| `van-phong/thienkhu/phong/drive.py` | Toà Tài Liệu Drive: đăng nhập Google chỉ đọc bằng ứng dụng Google riêng cho phần đọc tài liệu (`%APPDATA%\TrungTam\google-oauth-tai-lieu.json`, khác ứng dụng sao lưu; chưa có thì không có nút đăng nhập; tài khoản có thư mục bản sao lưu mã hoá ở gốc Drive thì bỏ lần đăng nhập đó), chọn một hay vài thư mục (tự tìm ở Drive của tôi, Được chia sẻ với tôi, Drive dùng chung), kéo về `Luu-tru\_Drive` thành file Word, Excel thật (giờ làm mỗi 15 phút, ngoài giờ mỗi đêm), giữ bản cũ theo ngày, ghi mã Drive của từng file để dán link là lấy được; sau mỗi lượt kéo hay mỗi lần lấy riêng một file thì báo sổ mục lục quét lại ngay (`sau_keo`). Có `drive_bang_nhan_su` thì thư mục bàn lấy theo bảng điều khiển nhân sự: đọc bảng (xuất CSV, chỉ đọc) 10 phút một lần, nhận dòng `ĐỦ`/`ĐÃ LÀM` có mã khớp thư mục thật trong `01_LamViec_NhanSu`, trong trần `drive_chi_ban` | Chỉ gọi rclone qua hàm máy chủ đưa vào. Không lưu Gmail của bảng; đọc bảng hỏng thì giữ nguyên danh sách đang kéo. Không đọc file cấu hình của rclone. Không xoá gì. Không lấy file ngoài các thư mục đã chọn. Trạng thái chỉ có số đếm. |
| `van-phong/quy-trinh/so-quy/` | Bản gốc của quy trình sổ quỹ: tờ hướng dẫn `SKILL.md` và file mẫu `mau-so-quy.csv` | Chỉ có chữ. Cài vào kỹ năng chung bằng một lần bấm của người điều hành, không ghi đè bản công ty đã sửa. |
| `tram/khoa.py` | Khoá của Bàn Việc: đọc bản tài khoản, kiểm mật khẩu, bắt đặt tên và mật khẩu mới sau mật khẩu tạm, giữ phiên, bắt chờ khi gõ sai nhiều | Chỉ thư viện chuẩn. Định dạng file khớp với `tai_khoan.py` qua `GIAO-THUC.md` mục 11. |
| `tram/tram.py` | Bàn Việc trên máy nhân viên | Một file, chỉ thư viện chuẩn, không dùng chung mã với máy chủ: hai bên chỉ gặp nhau qua giao thức. |
| `van-phong/server.py` | Nạp các phần của máy chủ theo thứ tự rồi chạy vòng lặp và trang | Chỉ nạp và chạy, không có mã việc. |
| `van-phong/thienkhu/may_chu/` | Lắp ráp, mỗi việc một file: `nen` (cấu hình, đường dẫn, khoá, trạng thái chung, emit, logerr), `quet` (quét kho), `dong_bo`, `cap_nhat`, `sao_luu`, `tro_ly` (gọi AI, kinh nghiệm, giao việc), `ke_hoach`, `tai_lieu`, `lay_lai` (báo bàn file đã xoá, chép lại khi bàn xin, báo động xoá hàng loạt), `chia_se` (mục Google Drive nhiều bàn cùng được chia sẻ: mỗi mục một bàn kéo, mọi bàn được chia sẻ nhìn và lấy từ bản trên máy chủ), `ban` (tài khoản, góp ý, máy, bản trạng thái cho Bàn Việc), `quan_ly`, `lich`, `doi_may`, `so_sach`, `phong`, `ao`, `bao_cao`, `dang_nhap` (mật khẩu trang điều hành: đọc ghi `trang.khoa` và `may.khoa`, đếm lần sai, `/dang-nhap`), `web` (lệnh từ trang, `/api/state`, HTTP) | Không thêm quy tắc mới vào đây, không thêm hiểu biết riêng về một phòng ban. Mỗi phần dùng thẳng tên của `nen`, gọi phần khác qua `mc.<phần>`; không phần nào gán lại tên của `nen` lúc chạy. |
| `van-phong/canh-gac.pyw` | Giữ máy chủ sống | Không phụ thuộc gì vào máy chủ ngoài `/api/ping`. |
| `van-phong/src/` | Trang | `css/` kiểu trang, `than.html` khung, `js/` mã: `du-lieu` dữ liệu và thẻ, `canh-3d` cảnh 3D, `mo-phong` mô phỏng và lệnh, `camera` máy quay và khung hỏi, `truc-tiep` đọc trạng thái, `bang-dieu-hanh` bảng điều hành, `ke-hoach`, `vong-lap` vòng lặp và bảng lệnh, `ban-viec` bàn của nhân viên, `trang` các trang và đổi trang; `build.py` ghép theo thứ tự. Trang dựng phòng ban từ `s.phong`, không viết cứng phòng nào. |

**Ba toà có sẵn** (Đồng Bộ `sync`, Sao Lưu `backup`, Báo Cáo `report`, `co_san = True`) theo đúng khuôn trên. Chúng chạy trong vòng lặp chung của phòng ban (`may_chu/phong.co_san()`, `phong_luot`): mỗi lượt hỏi thăm, ghi sự kiện (toà có sẵn được ghi đúng loại sự kiện trang vẫn dùng, như máy vừa nối, vừa ngắt), cất trạng thái dưới khoá mã của toà, rồi làm việc đến giờ. Việc đến giờ là lịch của chính phòng (`Phong.hen`): Sao Lưu tự sao lưu mỗi đêm (`gio_sao_luu`), Báo Cáo tự lập báo cáo sáng (`gio_bao_cao`) và nhắc việc chiều thứ hai tới thứ sáu (`gio_nhac_viec`). Thẻ của ba toà do máy chủ soạn (`the`), lên trang dưới khoá `toa` của `/api/state`; trang chỉ bày ra, toà vẫn đứng ở lô cố định của nó. **Cách tách dần** (không viết lại từ đầu): phòng còn phần lắp ráp riêng trong `thienkhu/may_chu` và trang là Bảo Mật. Khi chạm tới nó, chuyển thành một lớp trong `phong/` theo đúng khuôn trên, kèm kiểm thử. AI Lab và hộp thư là hai thứ khác loại (nhiều thực thể, không phải một phòng) và giữ khuôn riêng. Bộ kiểm thử là lưới an toàn.

## 11. Trạng thái nằm ở đâu

| Thứ | Nơi lưu | Mất thì sao |
|---|---|---|
| Hồ sơ | `C:\Kho` và bản trên máy từng Người | Mất thật nếu chưa sao lưu |
| Việc | File trong hộp thư, đồng bộ hai đầu | Còn ở máy bên kia |
| Bản cũ của file | `.stversions` | Mất khả năng lấy lại |
| Sổ file đã xoá của các bàn | `C:\Kho\_DAU-NAO\Nhat-ky\lay-lai.json` | Nút Lấy lại của những file đã báo trước đó thôi chạy; bản cũ vẫn trong `.stversions`, lấy tay theo `SO-TAY-SU-CO.md` |
| Sổ cái | `C:\Kho\_DAU-NAO\Nhat-ky\` | Mất lịch sử |
| Chữ OCR đã nhớ của tài liệu sao lưu không chép (ngăn kín) | `C:\Kho\_DAU-NAO\Nhat-ky\muc-luc.db-ocr`, không nơi nào chép | Máy OCR lại khi sổ đọc tới tài liệu, chừng 15 giây một trang |
| Kế hoạch của đầu não | `C:\Kho\_DAU-NAO\Nhat-ky\ke-hoach\` | Kế hoạch đang chạy dừng; việc đã giao vẫn nằm trong hộp thư |
| Kinh nghiệm của các bàn | `C:\Kho\_DAU-NAO\Nhat-ky\kinh-nghiem.json` | Trợ lý làm như lúc chưa rút kinh nghiệm; góp ý cũ vẫn còn trong sổ sự kiện |
| Mốc tự học của từng bàn | `C:\Kho\_DAU-NAO\Nhat-ky\hoc-tung-ban.json` | Lần xem kế tiếp chỉ xem các việc xong trong một ngày qua |
| Các lần trợ lý báo thiếu | `C:\Kho\_DAU-NAO\Nhat-ky\bao-thieu.json` | Đếm lại từ đầu; thứ đã bổ sung vẫn nằm trong quy tắc chung |
| Điều lệ đầu não soạn sẵn | `C:\Kho\_DAU-NAO\Nhat-ky\dieu-le-de-xuat.json` | Điều đang chờ duyệt mất; nhóm tiền lệ đã xét có thể được soạn lại một lần |
| Việc quản lý đã chuyển lên chủ | `C:\Kho\_DAU-NAO\Nhat-ky\quan-ly-hoi-chu.json` | Quản lý hỏi lại các việc đang chờ chủ một lần; chủ quyết các việc đó thì không thành tiền lệ |
| Tri thức | `C:\Kho\Chung\` | Mất thật nếu chưa sao lưu |
| Cấu hình không bí mật (giờ, tên, địa chỉ) | `_DAU-NAO\cau-hinh.json` trong kho, ngoài git; `%APPDATA%\TrungTam\cau-hinh.json` thắng nếu có | Về mặc định |
| Khoá đọc hệ thống kế toán | `%APPDATA%\TrungTam\ke-toan.khoa`, do chủ đặt | Không đếm được việc kế toán đang chờ; canh sống chết vẫn chạy |
| Mã | Git, bản gốc trên GitHub | Kéo lại được |
| Trạng thái đang chạy | Bộ nhớ của máy chủ | Tự dựng lại sau vài giây |

`cau-hinh.json` nhận: `ten_cong_ty`, `ten_ngan`, `kho`, `cong`, `gio_bao_cao`, `gio_sao_luu`, `gio_nhac_viec`, `remote_sao_luu`, `du_an_ao`, `tu_cap_nhat`, `kinh_nghiem`, và bốn khoá `ke_toan_*` (xem `KET-NOI-KE-TOAN.md`). Biến môi trường thắng file, file thắng mặc định. Riêng khoá `kho` chỉ đọc từ biến môi trường và file trong `%APPDATA%`.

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

Đã tách sang `DESIGN.md`: ai dùng trang để làm gì, thứ tự trên màn hình, quy tắc, màu, chữ, thành phần và chuyển động.

## 14. Lộ trình

| Chặng | Nội dung | Điều kiện để bắt đầu |
|---|---|---|
| **1. Lõi vững** (xong) | Mô hình miền, giao thức có đặc tả, sổ cái, bảng điều hành, tự cập nhật, kiểm thử, Bàn Việc, hàng rào cứng | Còn thiếu sao lưu và tự khởi động, đều chờ chủ |
| **2. Chạy thật một người** (đang ở đây) | Bàn Việc chạy trên máy của chủ, Việc đi qua Syncthing thật; dựng tri thức tầng 0 và 1 | Chủ cài Bàn Việc trên máy mình; có mẫu văn bản thật |
| **3. Mở cho nhóm** | Ghép từng người; chia sẻ `Chung` một chiều; kênh báo ra ngoài | Có sao lưu |
| **4. Bộ não làm việc** (đã bắt đầu) | Tầng Điều hành chia việc lớn (xong: lập kế hoạch, chủ duyệt, giao lần lượt, chuyển kết quả sang bước sau); còn soát kết quả, giao lại, báo cáo cuối | Chặng 2 chạy ổn hai tuần |
| **5. Xin và cấp** | Truy cập qua trung gian theo mục 8; tìm kiếm trong kho | Chủ quyết bảng quyền và thư mục nào được đọc nội dung |
| **6. Chịu lỗi** | Thêm ổ chạy gương; tách mã khỏi kho; tài khoản riêng cho máy chủ | Có phần cứng |

Mỗi chặng thêm vào, không phá chặng trước. Nguyên tắc 1 và bất biến 12 bảo đảm điều đó: giao thức là file và chỉ được thêm.

## 15. Điểm yếu đã biết

1. **Một máy, một ổ, chưa sao lưu.**
2. **Vòng giao việc mới thử một bàn, một bước.** Ngày 17/11/2026 vòng tự chạy chạy trọn trên hai máy thật nối bằng Syncthing, không ai duyệt: cửa MCP giao mục tiêu, đầu não lập kế hoạch, quản lý duyệt, Bàn Việc trên máy bàn Cuong làm, quản lý soát đạt, cả vòng 3 phút. Nhiều bàn, nhiều bước cùng lúc chưa thử.
3. **Bản Word và Excel do Bàn Việc dựng theo một kiểu trình bày chung.** Sửa một hợp đồng có sẵn thì nội dung giữ, nhưng kiểu chữ, logo, đầu trang của file gốc không sang bản mới. Bảng tính dựng ra có một trang. Bàn Việc chưa đọc file `.doc`, `.xls` đời cũ và file có mật khẩu.
4. **Máy nhân viên phải có sẵn Claude Code và Syncthing.** Bàn Việc đã là một file chạy (`BanViec.exe`), không cần Python, nhưng không tự cài hai thứ đó.
5. **Mã nằm trong kho.** Đang được che bằng bất biến 7.
6. **Phòng Bảo Mật chưa theo khuôn phòng ban.** Mọi phòng khác đã là mô-đun, kể cả ba toà có sẵn Đồng Bộ, Sao Lưu, Báo Cáo (vòng lặp chung, thẻ do máy chủ soạn, lịch hẹn giờ của chính phòng). Bảo Mật còn nằm trong máy chủ và trang; các nút trên ba toà có sẵn vẫn do trang tự khai.
7. **Quét cả kho theo chu kỳ.** Đủ tới vài trăm nghìn file; hơn thế thì chuyển sang nghe sự kiện của Syncthing.
8. **Quản lý chỉ tự quyết trong điều lệ.** Đầu não lập kế hoạch, quản lý duyệt, giao và soát kết quả theo `C:\Kho\DIEU-LE.md`; điều gì không ghi trong đó vẫn chờ người điều hành. Điều đầu não soạn sẵn chỉ vào điều lệ khi người điều hành bấm thêm. Bật `tu_quyet` thì không chờ ai: việc quản lý không chắc thì chọn cách an toàn hoặc để nguyên.
9. **Mọi thứ chạy dưới một tài khoản Windows.**
10. **Phòng Tự Động (agent-desktop) điều khiển được mọi ứng dụng của tài khoản đang đăng nhập trên máy host.** Nó đọc được màn hình, bộ nhớ tạm và bấm được nút. Hàng rào hiện là quy tắc trong `CLAUDE.md` và skill `tay-may`, cộng với việc công cụ mặc định không chiếm chuột phím; đó là lời dặn, chưa phải hàng rào cứng. Máy chủ ghi mỗi lần phòng Tự Động đọc màn hình vào nhật ký.
11. **Các phiên trong AI Lab (Agent Orchestrator) chạy ngoài hàng rào cứng.** Chúng cần chạy lệnh để sửa mã, và mang theo mọi connector của chủ máy. Chỉ giao cho chúng việc sửa mã trong các kho đã đăng ký, và đọc PR trước khi gộp. Với kho mã kế toán điều này quan trọng gấp đôi: đó là hệ thống giữ tiền và đang chạy thật.
12. **Trung tâm mới biết hệ thống kế toán sống hay chết.** Số việc kế toán đang chờ cần một cổng đếm ở bên kế toán và một khoá do chủ đặt (xem `KET-NOI-KE-TOAN.md`).
13. **Còn luồng chép mà mã của repo chưa so mã băm nội dung.** Các luồng mà mã của repo đã so mã băm trước khi coi bản chép là đủ hay giữ lại: thử khôi phục sao lưu (còn tệp rclone chỉ so được cỡ thì lần thử là chưa xác minh), Thu hồi (tệp thường đến 50 MB và Google Trang tính đến 200.000 ô; loại còn lại ghi chưa xác minh), `tai_lieu.xep()`, `phien_ban._chep()`, `khoi_phuc.lay_ban()`. Dưới đây là các luồng mà mã của repo không tự so mã băm, đã biết tới ngày 23/11/2026, tìm theo `shutil.copy*`, `os.link`, `rclone copy` và phép so cỡ hay giờ sửa; danh sách có thể chưa đủ.
    - Coi một tệp là đã có, đã giữ hay cùng nội dung chỉ theo cỡ (hay cỡ và giờ sửa):
      - `van-phong/thienkhu/phong/so_sach.py`, `giu()`: chép sổ sách vào `Luu-tru\_Ke-toan`, so cỡ bản chép với cỡ gốc rồi ghi sổ là đã giữ.
      - `van-phong/thienkhu/may_chu/chia_se.py`, `cs_giu_ban()`: tệp trong `Luu-tru\_Drive-chung` cùng cỡ, cùng giờ sửa với tệp nguồn thì coi là đã có, không chép lại.
      - `van-phong/thienkhu/lay_lai.py`, `tim_ban()`: lấy bản cũ Syncthing cất cùng cỡ và cùng giờ sửa (lệch không quá 2 giây) với lần quét trước làm bản đúng nội dung tệp vừa mất; không có thì lấy bản cất trong mười phút qua, không so cỡ hay giờ sửa. `ban_truoc()` cùng tệp chọn bản theo giờ cất.
      - `van-phong/thienkhu/may_chu/lay_lai.py`, `ll_xoa()` với `_con_lai()`: còn tệp cùng tên cùng cỡ, hay cùng cỡ cùng giờ sửa (lệch không quá 2 giây), thì coi tệp vừa mất là chỉ dời chỗ, không báo xoá cho bàn.
      - `tram/giu_tam.py`, `luot()` (Bàn Việc): còn tệp cùng cỡ cùng giờ sửa (lệch không quá 2 giây) thì coi tệp vừa mất là chỉ dời chỗ hay đổi tên, không ghi vào danh sách tệp vừa mất.
    - Chép rồi báo đã giao, đã lấy lại hay đã kéo trọn mà mã của repo không kiểm bản chép:
      - `van-phong/thienkhu/tai_lieu.py`, `giao()`: chép vào `Tai-lieu-nhan` của người xin; nơi gọi trả phiếu `da-giao`.
      - `van-phong/thienkhu/may_chu/chia_se.py`, `_giao()`: liên kết cứng, không được thì `shutil.copy2`, vào `Tai-lieu-nhan`; `cs_lay()` trả phiếu `da-giao`.
      - `van-phong/thienkhu/lay_lai.py`, `chep_lai()`: chép bản cũ về chỗ cũ; `ll_lam()` trong `van-phong/thienkhu/may_chu/lay_lai.py` trả `da-lay`.
      - Bàn giao Drive của người nghỉ, `van-phong/thienkhu/may_chu/chia_se.py`, `cs_chia()` và `_cs_chot()`: khi mọi mục Drive được giao lại đã có bàn báo kéo trọn, máy chủ báo "Đã kéo trọn ... Từ nay máy chủ giữ tài liệu, không lấy từ Drive nữa". Bàn báo kéo trọn khi lệnh rclone kéo mục đó trên máy bàn thoát mã 0 và lượt kéo không có lỗi nào (`tram/drive_ban.py`). Máy chủ không so cỡ, mã băm, hay xem tệp đã về máy chủ chưa.
      - Kéo Drive công ty về `Luu-tru\_Drive`, `van-phong/thienkhu/phong/drive.py`, `lenh_keo()`, `lenh_lay_mot()`, `_keo_het()`: dùng `rclone copy`, không có lệnh `check` riêng sau lượt; một lượt là trọn khi rclone trả mã 0, liệt kê được và ghi được sổ phiên bản.
      - `docs/SO-TAY-SU-CO.md`: hai bước trước khi đóng tài khoản Google của người nghỉ chỉ dặn xem thư mục nhận về có đủ file, không nói so nội dung. Đó là mục "Một nhân viên sắp nghỉ, tài liệu nằm trên Google Drive riêng", bước 2; và mục "Nhân viên nghỉ việc hoặc đổi máy", phần bàn giao bằng cách chia sẻ cho B, C, bước 4.
    - Cả hai nhóm: chưa sửa; chờ chủ dự án quyết có áp bất biến 26 cho các luồng này không.

**Giấy tờ nhạy cảm không đưa cho đầu não** (`tai_lieu.nhay_cam`): kho mật; tên file hay thư mục mang dấu lương, chấm công, nhân sự, giấy tờ cá nhân, pháp lý, kế toán; thư mục mật, riêng, cá nhân; tiêu đề đầu file thuộc các mục đó; chữ trong file mang dấu bảng lương. Những file này không rời máy chủ: xếp mục theo tên hay tiêu đề, giữ tên file, vẫn tìm được theo tên và chữ bên trong.

**Xếp tài liệu vào kho.** Tài liệu công việc trong thư mục nhân viên, sau khi đầu não đặt tên và xếp mục, được máy chủ chép một bản vào `Luu-tru\<mục>\<tên rõ ràng>` (`tai_lieu.xep`). File gốc chỉ được đọc: không sửa, không đổi tên, không dời; bản chép phải trùng mã băm với bản gốc mới được giữ. Không chép: mục Khác và Giấy tờ pháp lý, giấy tờ có chữ lương hay giấy tờ cá nhân trong tên, bản nháp (tên có chữ nháp hoặc kết thúc bằng NHAP), thư mục của đội máy chủ, file vừa sửa trong hai phút. Nhân viên sửa file thì kho có thêm bản mới đánh số, bản cũ vẫn còn. Tắt bằng `xep_tai_lieu = 0`.
