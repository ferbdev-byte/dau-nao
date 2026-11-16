# PRD: Bảo Long Scrap, trung tâm điều hành nội bộ

## Đang xây gì

Một **trung tâm điều hành cho công ty có người và AI cùng làm việc**, chạy 24/24 trên một máy Windows ở văn phòng (máy host). Phần mềm nội bộ, không mở ra Internet.

Nó làm ba việc:
1. **Gom hồ sơ.** File trên máy từng nhân viên tự đồng bộ về một kho chung `C:\Kho` trên máy host, rồi được sao lưu ra ngoài.
2. **Giao việc cho AI.** Chủ viết một câu trên trang điều hành; việc đó tới Claude trên máy của đúng người, Claude làm, kết quả tự chạy về.
3. **Cho chủ thấy tình hình trong mười giây.** Một trang vẽ công ty thành văn phòng 3D: ai đang làm gì, hồ sơ có an toàn không, có gì cần xử lý ngay.

## Dành cho ai

| Người dùng | Số lượng | Cần gì | Dùng gì |
|---|---|---|---|
| Chủ (anh Cường) | 1 | Biết tình hình nhanh; giao việc bằng một câu; được báo khi có chuyện | Trang điều hành trên máy host |
| Nhân viên | 6 đến 15 | Làm việc như cũ, không học thêm phần mềm | Một thư mục làm việc và Claude trên máy của mình |
| Trợ lý AI | Mỗi người một hoặc vài phiên | Biết chính xác phải làm gì | Hộp thư `_hop-thu` và kỹ năng `_ky-nang` |

Người dùng trang là người dùng cuối, không phải lập trình viên: chữ trên trang là lời thường, không mã phiên bản hay tên công cụ khi không cần.

## Chức năng

| Chức năng | Trạng thái |
|---|---|
| Đồng bộ hồ sơ từ máy nhân viên về kho (Syncthing) | Chạy |
| Trang điều hành 3D, bản trực tiếp và bản mô phỏng | Chạy |
| Giao việc cho Claude của một người qua hộp thư; Bàn Việc trên máy nhân viên nhận và làm | Chạy trên một máy; chưa thử hai máy |
| Hỏi Toà Điều hành (Claude trên máy host, chỉ đọc kho) | Chạy |
| Cần để ý: cảnh báo kèm cách xử lý | Chạy |
| Báo cáo sáng | Chạy |
| Kỹ năng: riêng từng người, chung cả công ty, tải lên từ trang | Chạy |
| Phòng ban là mô-đun (Kế Toán, Tay Máy) | Chạy |
| Canh hệ thống kế toán (sống chết, đếm việc chờ) | Canh sống chết chạy; đếm việc chờ chờ khoá đọc |
| AI Lab: giao việc sửa mã cho các model qua Agent Orchestrator | Chạy |
| Sao lưu ra cloud hoặc ổ ngoài | Đã cài công cụ, chưa có nơi nhận |
| Tự khởi động khi bật máy | Chờ chủ đặt lối tắt vào Startup |

## Không làm

- Không báo ra điện thoại (Telegram): chủ chưa cần, 13/11/2026. Mã đã có sẵn, chưa bật.
- Không mở trang ra mạng ngoài, không truy cập từ xa khi chủ chưa đồng ý.
- Không đọc nội dung hồ sơ của nhân viên; chỉ đọc tên, cỡ, thời gian sửa.
- Không ghi sổ sách kế toán; chỉ đọc số đếm.
- Không thay nhân viên quyết định; AI làm việc được giao, người duyệt.

## Đo thành công

Số Việc đi hết một vòng (chủ giao, Claude của nhân viên làm, kết quả về trang) mà không ai phải ngồi canh. Và: chủ mở trang, trong mười giây trả lời được bốn câu: hồ sơ có an toàn không, ai đang làm gì, việc giao tới đâu, có gì cần biết ngay.

Chi tiết thiết kế: `KIEN-TRUC.md` (mục Tóm tắt: công nghệ, thư mục, luồng dữ liệu), `DESIGN.md`.
