# Chuẩn bị thư mục Drive cho nhân sự

Người điều hành chỉ ghi tên bàn và Gmail của nhân sự vào bảng điều khiển. Phần còn lại hệ thống tự làm.

| Ai | Làm gì | Khi nào |
|---|---|---|
| Người điều hành | Ghi một dòng: tên bàn, Gmail | Khi có nhân sự mới |
| Script trong tài khoản mẹ (`cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs`) | Tạo thư mục bàn và ba ngăn còn thiếu, cấp quyền Người chỉnh sửa cho đúng Gmail trên đúng thư mục bàn, ghi kết quả vào bảng | Tự chạy 10 phút một lần |
| Nhân sự | Thêm lối tắt từ email Google gửi, đăng nhập Drive for desktop | Một lần, lúc bắt đầu |
| Máy chủ | Đọc bảng, tự kéo các bàn đã sẵn sàng, chỉ đọc | Theo lịch kéo Drive |

## Bảng điều khiển

Google Sheet `Bảo Long - Thư mục nhân sự (quản trị)` trong Drive của `baolongscrap@gmail.com`
(mã `11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug`). Bảng chỉ để riêng tài khoản mẹ: bảng bị chia sẻ cho người khác hay bằng
đường liên kết thì script không làm gì.

Trang **Nhân sự**:

| Cột | Ai ghi | Ý nghĩa |
|---|---|---|
| Bàn | Người điều hành | Tên thư mục bàn trong `01_LamViec_NhanSu` |
| Gmail nhân sự | Người điều hành | Gmail được cấp quyền Người chỉnh sửa trên thư mục bàn. Để trống thì chỉ tạo thư mục |
| Mã thư mục bàn | Script | Tự điền khi tạo bàn mới. Bàn có sẵn thì script đối chiếu mã |
| Trạng thái, Lúc kiểm | Script | Kết quả lượt chạy gần nhất |
| Dấu (máy dùng) | Script | Cột ẩn, không sửa |

Trang **Cài đặt**: `Tự động thực hiện` (dấu kiểm, mặc định tắt) và `Chờ trước khi làm (phút)` (mặc định 10).

| Trạng thái | Nghĩa |
|---|---|
| `CHỜ (tự động đang tắt). Khi bật sẽ: …` | Chỉ chạy thử, chưa ghi gì lên Drive |
| `ĐÃ NHẬN. Khoảng N phút nữa, nếu dòng này không đổi, sẽ: …` | Dòng mới hay vừa sửa. Sửa lại dòng trong lúc chờ thì đếm lại từ đầu; đây là lúc sửa Gmail gõ nhầm |
| `ĐÃ LÀM: …` | Vừa ghi lên Drive |
| `ĐỦ: …` | Đủ thư mục và quyền, không còn việc |
| `LỖI: …` | Dòng này dừng, không ghi gì; các dòng khác vẫn chạy |
| `CHỜ: …`, `LỖI CHUNG: …` | Cả bảng dừng (bảng bị chia sẻ, chạy sai tài khoản, mất thư mục `01_LamViec_NhanSu`...) |

## Script làm gì

- **Có làm:** tạo `01_LamViec_NhanSu/<bàn>`, `1_DangLam`, `2_ChoDuyet`, `3_DaXong` khi còn thiếu. Cấp quyền Người chỉnh sửa cho Gmail của bàn trên
  thư mục bàn; người đang là Người xem hay Người nhận xét được nâng lên. Google gửi thư mời cho nhân sự (kèm hướng dẫn thêm lối tắt khi dịch vụ
  Drive API nâng cao đã bật trong dự án).
- **Không làm:** xoá, đổi tên, chuyển chỗ; gỡ hay hạ quyền của ai (bỏ Gmail khỏi bảng không thu hồi quyền); đổi chia sẻ bằng đường liên kết;
  đụng tới tệp; đụng tới `02_BaoCao_DaDuyet`.
- **Dừng dòng trước khi ghi** khi:
  - Gmail sai dạng, trùng tài khoản mẹ, hay trùng với dòng khác;
  - tên bàn trùng dòng khác, có ký tự cấm, hay gần giống một thư mục có sẵn (ví dụ `Cường` cạnh `Cuong`); có tệp hay lối tắt trùng tên bàn;
  - mã thư mục bàn trong bảng không khớp, hay thư mục bàn đã đổi tên hoặc vào Thùng rác (script không tạo thư mục thay);
  - thư mục không thuộc tài khoản mẹ, hay đang chia sẻ bằng đường liên kết;
  - Gmail đã có quyền trên `01_LamViec_NhanSu`, thư mục cha, hay thư mục bàn khác;
  - ngăn trùng tên hay tên gần giống.

Bộ kiểm `node cong-cu/drive-chuan-bi/kiem-thu.js` (41 bài) chạy script trên Drive và Google Sheet giả lập, không gọi Google;
`tests/test_drive_chuan_bi.py` gọi bộ kiểm này. Drive giả từ chối mọi hàm nằm ngoài danh sách được dùng.

## Hai phần quyền tách nhau

- **Máy chủ** đọc Drive bằng rclone với quyền `drive.readonly` (`docs/HUONG-DAN-DRIVE-TAI-LIEU.md`). Không đổi, không thêm quyền ghi.
- **Script** dùng quyền Drive và Sheets của Google Apps Script trong tài khoản mẹ, chạy bằng trình kích hoạt thời gian của Google. Trên máy chủ
  không có mã hay token nào của script. Thu hồi: tài khoản mẹ → myaccount.google.com → Bảo mật → kết nối với ứng dụng bên thứ ba →
  `Bảo Long - Thư mục nhân sự` → xoá quyền truy cập.

## Cài đặt (một lần)

Dự án Apps Script `Bảo Long - Thư mục nhân sự` (mã `1BjGBfMXr5bMPGVaEt8ZHLT0rXAWUWdY45eK_K_zoftE5Sstde_X_Utow`) trong tài khoản mẹ đã chứa
script. Google bắt buộc chủ tài khoản xác nhận hai việc:

1. Cho phép quyền script một lần: màn hình "Google chưa xác minh ứng dụng này" → Nâng cao → Đi tới dự án → Cho phép. Màn hình này hiện vì
   script là của riêng tài khoản mẹ, không nộp cho Google xác minh.
2. Tuỳ chọn: thêm dịch vụ Drive API nâng cao (đồng ý điều khoản API của Google) để thư mời kèm hướng dẫn thêm lối tắt. Không thêm thì Google
   vẫn gửi thư mời mặc định.

Sau đó chạy hàm `caiDat` một lần: tạo trang Nhân sự (dòng Cuong có sẵn mã thư mục), trang Cài đặt (tự động tắt), một trình kích hoạt 10 phút,
rồi chạy thử. Chạy lại `caiDat` không tạo trùng và giữ cài đặt đã đổi.

Đánh dấu `Tự động thực hiện` là quyết định của người điều hành: từ lúc đó script ghi lên Drive theo bảng. Ô không phải dấu kiểm (chữ "TRUE",
số 1...) vẫn tính là tắt.

## Nhân sự (một lần)

1. Mở email Google "đã chia sẻ thư mục" → Mở → chuột phải vào thư mục bàn → Sắp xếp → Thêm lối tắt → Drive của tôi → Thêm. Với Gmail
   thường, Drive for desktop không hiện mục "Được chia sẻ với tôi", nên bước này bắt buộc và chỉ chủ Gmail làm được.
2. Cài Google Drive for desktop, đăng nhập Gmail đó (nhân sự tự gõ mật khẩu). Giữ chế độ Truyền trực tuyến tệp. Thư mục bàn nằm ở ổ Google
   Drive (thường là `G:`) → Drive của tôi → tên bàn.
3. Không đổi tên, không xoá lối tắt. Xoá lối tắt thì thư mục biến khỏi máy nhân sự nhưng vẫn còn nguyên trên Drive.

Hằng ngày nhân sự làm việc như thường trong ba ngăn. Luồng này không cần Bàn Việc, Syncthing hay Trạm.

## Máy chủ đọc theo bảng

Khi cấu hình máy chủ có:

```json
"drive_bang_nhan_su": {
  "bang": "11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug",
  "ten": "Bảo Long - Thư mục nhân sự (quản trị)",
  "thu_muc": "1k9vmBLHkM8eysq-iXjdNdu6DFB35DyNA"
}
```

máy chủ đọc bảng bằng quyền chỉ đọc (10 phút một lần, hay khi bấm kéo), lấy các dòng có trạng thái `ĐỦ` hay `ĐÃ LÀM`, đối chiếu mã thư mục
bàn với thư mục thật trong `01_LamViec_NhanSu`, rồi kéo đúng các thư mục đó theo mã. Máy chủ không lưu Gmail. `drive_chi_ban` vẫn là trần:
có danh sách thì chỉ kéo bàn nằm trong danh sách (thí điểm `["Cuong"]`); bỏ trần thì bàn mới tự được kéo khi script báo đủ. Đọc bảng hỏng thì
giữ nguyên danh sách đang kéo và báo trên thẻ Drive.

## Lưu ý khi dùng Gmail thường

- Tệp nhân sự tạo trong thư mục bàn thuộc sở hữu Gmail của nhân sự và tính vào dung lượng của họ. Nhân sự xoá tệp thì tệp vào Thùng rác của họ;
  máy chủ vẫn giữ bản đã kéo về.
- Thôi cấp quyền cho một nhân sự thì làm tay trên Drive (Chia sẻ → bỏ người đó). Bỏ Gmail khỏi bảng không gỡ quyền; dòng sẽ báo
  "còn chia sẻ cho …".
- Muốn bỏ bước thêm lối tắt và để công ty sở hữu mọi tệp thì cần Google Workspace (Drive dùng chung). Hiện chưa làm.
