---
name: kiem-tra-suc-khoe
description: Kiểm tra sức khoẻ hệ thống Bảo Long Scrap. Kích hoạt mỗi sáng, hoặc khi anh Cường hỏi tình hình, hỏi "kho có ổn không", "ai đang kết nối", "sao lưu chạy chưa", "ai vắng".
---

# Kiểm tra sức khoẻ

Người làm: agent `thu-ky` viết phần đánh giá. Người điều phối lấy số liệu rồi đưa cho Thư Ký.

## Bước 1: Lấy số liệu
Người điều phối đọc trạng thái máy chủ:

```
curl -s http://127.0.0.1:8765/api/state
```

Máy chủ không trả lời thì đó là phát hiện đầu tiên: ghi "máy chủ trang không chạy" và báo ngay. Các số còn lại ghi "chưa đo được", không lấy số cũ hay số ví dụ để thay.

## Bước 2: Đọc năm phép đo

| Phép đo | Trường trong `/api/state` | Cảnh báo khi |
|---|---|---|
| Ổ trống | `kho.free` (byte) | dưới 10% dung lượng ổ, cùng ngưỡng với máy chủ; mục "Cần để ý" trong báo cáo sáng đã tính sẵn |
| Máy đang kết nối | `sync.running`, `sync.devices`, `staff[].devices` | Syncthing không chạy; máy của người đang trong giờ làm mà không kết nối |
| Tuổi bản sao lưu | `backup.installed`, `backup.last`, so với `now` | chưa cài rclone; chưa có lượt nào; lượt gần nhất quá 26 giờ |
| Lính canh | `guard` | `false`: máy chủ chết sẽ không tự lên lại |
| Người vắng | `staff[].last` (lần sửa file gần nhất) | quá 3 ngày làm việc không có file mới |

Thêm hai dòng phụ: `cookie.count` lớn hơn 0 thì báo số lượng và chuyển cho `ket-sat`; `report.today` là `false` sau 7h35 thì báo cáo sáng nay chưa được lập.

Ngày làm việc tính từ thứ Hai đến thứ Sáu, cùng cách đếm với hàm `workdays_since` trong `van-phong/thienkhu/may_chu/bao_cao.py`. Người chưa từng có file nào thì ghi riêng là "chưa có file", không tính là vắng.

## Bước 3: Viết kết quả
Trả lời bằng tiếng Việt, theo thứ tự:

1. Một dòng kết luận: ổn, hoặc có mấy việc cần để ý.
2. Mục "Cần để ý": mỗi việc một dòng, việc nặng nhất trước, kèm con số đo được.
3. Bảng năm phép đo với giá trị thật.

Nếu anh Cường muốn lưu lại, Thư Ký ghi vào `Bao-cao\Bao-cao-YYYY-MM-DD.md`. Máy chủ đã tự lập báo cáo mỗi sáng sau 7h35; đã có file hôm nay thì thêm vào cuối, không ghi đè.

## Không được
- Không mở nội dung file của nhân viên để đoán họ đang làm gì. Chỉ dùng tên, kích thước, thời gian sửa.
- Không mở file cookie, mật khẩu, token.
- Không đưa số ước lượng vào báo cáo mà không ghi rõ là ước lượng.
