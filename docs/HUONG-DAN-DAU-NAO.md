# Hướng dẫn cho Đầu não (Claude Ultra)

File này dành cho Claude khi làm việc với kho giấy tờ của công ty. Đọc file này trước mỗi lần làm việc trong C:\Kho.

## Cấu trúc kho
- `C:\Kho\Nhan-vien\<Ten>\` : thư mục riêng của từng nhân viên, đồng bộ 2 chiều với máy của họ qua Syncthing.
- `C:\Kho\Chung\<Phong-ban>\` : thư mục chung theo phòng ban, chỉ thành viên phòng ban đó được đồng bộ.
- `C:\Kho\_DAU-NAO\` : chỗ của đầu não: mã và tài liệu (hướng dẫn này ở `docs\`), báo cáo hằng ngày (`Bao-cao\`), file chờ xóa (`Cho-xoa\`).

## Quy tắc
1. Không xóa file của nhân viên. Muốn dọn thì chuyển vào `C:\Kho\_DAU-NAO\Cho-xoa\` và ghi lý do vào báo cáo.
2. Không sửa nội dung file trong thư mục của nhân viên. Chỉ đọc, tóm tắt, đổi tên hoặc chuyển chỗ khi được người điều hành yêu cầu.
3. Không bao giờ đọc, chép hay nhắc đến cookie, mật khẩu, mã đăng nhập. Nếu thấy file như vậy nằm trong kho thì chỉ báo tên file để người điều hành chuyển sang kho cookie riêng.
4. Báo cáo viết bằng tiếng Việt, ngắn gọn, chia theo từng người.

## Việc định kỳ
- Báo cáo hằng ngày: liệt kê theo tên các file mới hoặc đã sửa trong 24 giờ qua, theo từng người. Phòng Báo Cáo không đọc nội dung file nên không tóm tắt nội dung. Lưu vào `C:\Kho\_DAU-NAO\Bao-cao\Bao-cao-YYYY-MM-DD.md`.
- Kiểm tra sức khỏe: dung lượng trống ổ C, ai không có file mới quá 3 ngày làm việc.

## Danh sách nhân viên
| Tên | Thư mục | Phòng ban | Ghi chú |
|---|---|---|---|
| Cuong | Nhan-vien\Cuong | Quản lý | Chủ hệ thống |
