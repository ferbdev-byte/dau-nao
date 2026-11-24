# Thử với nhân sự thật — HÔM NAY 24/11 (anh Cường)

Điều kiện bắt đầu: Claude báo "B9 đã gộp" và "giả lập đạt". Từng bước, làm theo thứ tự. Chi tiết gốc: `docs/HUONG-DAN-DRIVE-CHUAN-BI.md`.

## A. Apps Script trên tài khoản mẹ (anh, ~10 phút)
1. Đăng nhập `baolongscrap@gmail.com`, mở dự án Apps Script **"Bảo Long - Thư mục nhân sự"**.
2. Mở `chuan-bi-thu-muc.gs` bản mới trên GitHub (`main`, `cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs`) → chép toàn bộ → dán đè vào script → Lưu.
3. Chạy hàm `caiDat` một lần. Nếu Google hỏi quyền: "Nâng cao" → "Đi tới dự án" → "Cho phép".
4. Trang **Cài đặt**: ô B3 ghi đúng số phiên bản script mới (Claude sẽ báo số, dự kiến `5`), và đánh dấu **Tự động thực hiện**. Thiếu một trong hai thì script không ghi lên Drive.

## B. Thêm 1–2 nhân sự thử (anh, ~5 phút + chờ 10 phút)
1. Trang **Nhân sự**: thêm dòng tên bàn (không dấu, ví dụ `NhanvienA`) + Gmail người đó.
2. Chờ ≤ 10 phút → trạng thái thành `ĐỦ` / `ĐÃ LÀM`; trên Drive có `01_LamViec_NhanSu/<tên>/1_DangLam, 2_ChoDuyet, 3_DaXong`; người đó nhận email "đã chia sẻ thư mục".

## C. Máy nhân sự (nhân sự tự làm, ~10 phút)
1. Mở email chia sẻ → Mở → chuột phải thư mục bàn → Sắp xếp → **Thêm lối tắt** → Drive của tôi.
2. Cài **Google Drive for desktop**, đăng nhập Gmail của họ (họ tự gõ mật khẩu), giữ chế độ "Truyền trực tuyến".
3. Vào `G:\Drive của tôi\<tên>\1_DangLam`, bỏ 2–3 tệp công việc.

## D. Cho Host đọc thư mục của họ (Claude trên Host làm theo H10, anh chỉ cần bảo nó)
- Thêm tên bàn vào `drive_chi_ban` (ví dụ `["Cuong", "NhanvienA"]`) trong cấu hình Host — đây là quyết định của anh, Claude trên Host chỉ làm khi anh bảo.
- Bấm kéo Drive trên trang điều hành.

## E. Kiểm (Claude trên Host, H10)
- Tệp của nhân sự vào kho, có phiên bản; AI đọc được; báo cáo có nhắc.
- Nhân sự A **không thấy** thư mục của nhân sự B (kiểm bằng Drive của nhân sự).
- Thử Thu hồi: bỏ một người khỏi bảng (hoặc theo trang Thu hồi) → quyền bị gỡ, tệp vẫn còn trên Drive công ty.

Đạt hết → mở cho các nhân sự còn lại (lặp B, C, D).
Lưu ý: chưa có sao lưu thật — dữ liệu chỉ ở Drive công ty và Host.
