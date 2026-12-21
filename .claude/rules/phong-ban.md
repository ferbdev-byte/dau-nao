---
paths:
  - "van-phong/**"
---

# Phòng ban là mô-đun

- Mỗi hệ thống bên ngoài mà trung tâm canh (kế toán, Tự Động, sau này là ngân hàng, website, bàn cân) là một lớp con của `Phong` trong `van-phong/thienkhu/phong/`. Khuôn và quy ước ghi ở đầu `phong/__init__.py` và mục 10 của `docs/KIEN-TRUC.md`.
- Nối thêm một hệ thống: viết một file trong `phong/`, ghi tên lớp vào `PHONG` trong `thienkhu/may_chu/phong.py`, viết kiểm thử. Không sửa vòng lặp của máy chủ, không sửa `/api/state`, không sửa trang: phòng kính trên sàn văn phòng, thẻ, nút, mục “Cần để ý”, bảng lệnh và dòng báo cáo sáng tự có từ những gì lớp đó trả về.
- Chỉ `kiem` và `lam` được đụng đĩa hay mạng. Trạng thái `kiem` trả về sẽ lên trang: không bao giờ để khoá, token, số tiền hay tên người trong đó.
- Trang chỉ gửi được lệnh mà phòng tự khai trong `lenh()`; đừng nhận địa chỉ, đường dẫn hay tham số tự do từ trang.
- Không viết cứng tên một phòng ban vào phần lắp ráp (`server.py`, `thienkhu/may_chu`) hay `van-phong/src`. Ba toà có sẵn (Đồng Bộ, Sao Lưu, Báo Cáo) đã theo khuôn: chạy trong vòng lặp chung (`phong.co_san()`), thẻ lên trang dưới khoá `toa`, việc đến giờ ở `hen`. Bảo Mật còn phần riêng trong `thienkhu/may_chu` và trang; khi sửa nó thì chuyển sang khuôn này.
