# ARCHITECTURE: công nghệ, thư mục, luồng dữ liệu

Bản tóm tắt để bắt đầu nhanh. Bản gốc, gồm nguyên tắc, mô hình miền, vùng tin cậy và **bất biến**, là `KIEN-TRUC.md`; khi hai file lệch nhau thì `KIEN-TRUC.md` đúng.

## Công nghệ

| Phần | Dùng gì | Vì sao |
|---|---|---|
| Máy chủ | Python 3, chỉ thư viện chuẩn (`http.server`), nghe ở `127.0.0.1:8765` | Không cần cài gói, chạy được khi mất mạng |
| Trang | HTML, CSS, JavaScript thuần; Three.js r128 đặt sẵn trong repo | Không bước biên dịch phức tạp; không tải gì từ ngoài |
| Đồng bộ | Syncthing | File là xe buýt: máy nhân viên và máy host trao đổi qua thư mục |
| Bàn Việc trên máy nhân viên | `tram/tram.py`, một file Python chuẩn | Cài tay, không tự cập nhật |
| AI | Claude CLI (`claude -p`), Agent Orchestrator cho AI Lab | Gọi không người ngồi cạnh luôn có hàng rào: `--restricted --strict-mcp-config --tools ...` |
| Sao lưu | rclone, chép một chiều kho ra ngoài | Không bao giờ ghi ngược vào kho |
| Điều khiển ứng dụng | agent-desktop (Tay Máy) | Mặc định chỉ đọc |
| Giữ máy chủ sống | `van-phong/canh-gac.pyw` (lính canh) | Máy chủ chết thì tự bật lại trong một phút |
| Tự cập nhật | Máy host kéo `main` từ GitHub khi cây sạch và qua đủ kiểm thử | Mã chỉ lên `main` qua PR do chủ gộp |

## Thư mục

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
   │  │  ├─ phong\              phòng ban mô-đun: ke_toan.py, tay_may.py
   │  │  └─ may_chu\            các phần lắp ráp của máy chủ, mỗi việc một file: nen (cấu hình, trạng thái chung), quet, dong_bo, ..., web (trang và /api)
   │  ├─ src\                   mã trang: dau.html, css\, than.html, js\; build.py ghép thành index.html
   │  ├─ vendor\                thư viện viết sẵn: three.js, OrbitControls, GSAP, Lenis
   │  ├─ index.html             dựng từ src bằng src\build.py, không sửa tay
   │  └─ test_server.py         chạy mọi kiểm thử trong tests\
   ├─ tram\tram.py              Bàn Việc cho máy nhân viên
   ├─ tests\                    kiểm thử theo vùng; khung.py dựng kho và máy chủ tạm; mau-hop-thu\ là hộp thư mẫu hai bên cùng đọc
   ├─ cong-cu\                  triển khai, kiểm thử, phát hành Bàn Việc (cong-cu\README.md)
   ├─ app\                      ứng dụng Windows bọc trang
   ├─ Bao-cao\, Cho-xoa\        báo cáo hằng ngày; file chờ xoá (ngoài git)
   └─ cau-hinh.json             cấu hình không bí mật (ngoài git)
%APPDATA%\TrungTam\             bí mật do chủ tự đặt (ngoài kho, ngoài git)
```

## Luồng dữ liệu

**1. Hồ sơ về kho.** Nhân viên lưu file trong thư mục làm việc → Syncthing chép về `C:\Kho\Nhan-vien\<Tên>` → máy chủ quét tên, cỡ, thời gian (không đọc nội dung) → trang hiện số đo, hồ sơ theo giờ, nhật ký → rclone chép kho ra cloud hoặc ổ ngoài.

**2. Giao việc.** Chủ viết một câu trên trang → máy chủ tạo một file Việc mới trong `_hop-thu\viec-moi` của người đó (thao tác ghi duy nhất vào thư mục nhân viên) → Syncthing đưa sang máy họ → Bàn Việc nhận, gọi Claude có hàng rào, ghi kết quả vào `viec-xong` → Syncthing đưa về → máy chủ đọc hộp thư, trang hiện kết quả.

**3. Hỏi và canh.** Chủ hỏi Toà Điều hành → Claude CLI trên máy host chỉ được đọc trong `C:\Kho`. Các phòng ban mô-đun tự hỏi thăm hệ thống bên ngoài theo nhịp riêng (kế toán: chỉ GET, chỉ giữ số đếm) → trang hiện thẻ và mục Cần để ý.

**4. Mã.** Sửa trên nhánh → PR → chủ gộp vào `main` → máy host tự kéo về sau khi biên dịch, dựng trang và kiểm thử đều qua.

Đặc tả hộp thư: `GIAO-THUC.md`. Hợp đồng với hệ thống kế toán: `KET-NOI-KE-TOAN.md`.
