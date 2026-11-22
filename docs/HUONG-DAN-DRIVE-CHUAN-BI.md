# Chuẩn bị thư mục Drive cho nhân sự

Nhân sự chỉ đăng nhập Google Drive for desktop, rồi làm việc trong thư mục bàn của mình như thường ngày. Mọi việc còn lại do hệ thống đảm nhận:

| Ai | Làm gì | Khi nào |
|---|---|---|
| Script trong tài khoản mẹ (`cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs`) | Tạo thư mục bàn và ba ngăn còn thiếu, cấp quyền Người chỉnh sửa cho Gmail của nhân sự trên đúng thư mục bàn đó | Khi có nhân sự mới, người điều hành bấm chạy |
| Người cài máy | Cài Drive for desktop, đăng nhập, thêm lối tắt thư mục bàn | Một lần, lúc cài máy |
| Nhân sự | Tạo, sửa, lưu, kéo tệp giữa ba ngăn | Hằng ngày, không thêm bước nào |
| Máy chủ | Tự kéo bản mới về và giữ các phiên bản, chỉ đọc | 15 phút một lần trong giờ làm, và lúc 21:30 |

## Hai phần quyền tách nhau

- **Máy chủ** đọc Drive bằng ứng dụng `Bao Long doc tai lieu` với quyền `drive.readonly` (`docs/HUONG-DAN-DRIVE-TAI-LIEU.md`). Phần này không đổi và không thêm quyền ghi.
- **Script** tạo thư mục và cấp quyền bằng quyền Drive của Google Apps Script ngay trong tài khoản mẹ, và chỉ chạy khi người điều hành bấm. Trên máy chủ không có mã hay token nào của script. Muốn thu hồi: đăng nhập tài khoản mẹ → myaccount.google.com → Bảo mật → Ứng dụng và dịch vụ của bên thứ ba → tên dự án script → Xoá quyền truy cập.

## Script làm gì

- **Có làm:** tạo `01_LamViec_NhanSu/<bàn>/1_DangLam`, `2_ChoDuyet`, `3_DaXong` khi còn thiếu. Cấp quyền Người chỉnh sửa cho Gmail của bàn trên thư mục bàn; người đang là Người xem hay Người nhận xét thì được nâng lên. Sau khi cấp quyền, Google tự gửi email báo cho nhân sự.
- **Không làm:** xoá, đổi tên, chuyển chỗ; gỡ hay hạ quyền của ai; đổi chia sẻ bằng đường liên kết; đụng tới tệp; đụng tới `02_BaoCao_DaDuyet`.
- **Dừng trước khi ghi bất cứ gì** khi gặp một trong các trường hợp sau:
  - chạy bằng tài khoản không phải tài khoản mẹ;
  - mã thư mục `01_LamViec_NhanSu` hay mã thư mục bàn không khớp với cấu hình;
  - có hai thư mục cùng tên, hay tên gần giống (ví dụ `Cường` nằm cạnh `Cuong`);
  - thư mục không thuộc tài khoản mẹ;
  - thư mục đang chia sẻ bằng đường liên kết;
  - Gmail của nhân sự đã có quyền trên `01_LamViec_NhanSu` hay trên thư mục của bàn khác.

  Gặp lỗi thì sửa tay trên Drive, rồi chạy thử lại.

Bộ kiểm `node cong-cu/drive-chuan-bi/kiem-thu.js` chạy script trên một Drive giả lập, không gọi Google; `tests/test_drive_chuan_bi.py` gọi bộ kiểm này. Drive giả từ chối mọi hàm nằm ngoài danh sách được dùng.

## Cài script (một lần)

1. Mở trình duyệt đã đăng nhập `baolongscrap@gmail.com` → script.google.com → **Dự án mới**. Đặt tên `Bao Long chuan bi thu muc`.
2. Xoá đoạn mẫu trong `Code.gs`, dán toàn bộ nội dung `cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs`, rồi Lưu.
3. Điền Gmail của nhân sự vào trường `email` của bàn. Giữ nguyên `duocChayThat: false`.

## Chạy thử

1. Chọn hàm `chayThu` ở thanh trên cùng → **Chạy**.
2. Lần chạy đầu, Google hỏi quyền: chọn baolongscrap → màn hình "Google chưa xác minh ứng dụng này" → **Nâng cao** → đi tiếp tới tên dự án → **Cho phép**. Màn hình này hiện vì đây là script riêng của tài khoản mẹ, chưa nộp cho Google xác minh.
3. Đọc **Nhật ký thực thi**. Với thí điểm Cuong theo hiện trạng hôm nay, kết quả phải là:

```
  có sẵn: Cuong (1EZ9E02pLtedUCTijMMcPHqbVEjQexSlH)
  sẽ tạo: Cuong/1_DangLam
  sẽ tạo: Cuong/2_ChoDuyet
  sẽ tạo: Cuong/3_DaXong
  sẽ cấp: Người chỉnh sửa cho <Gmail của Cuong> trên Cuong (Google gửi email báo cho người này)
KẾT QUẢ: ĐẠT. Chạy thật sẽ làm 4 việc ở trên. Chưa thay đổi gì trên Drive.
```

Nếu có dòng `LỖI` thì dừng lại, sửa trên Drive, rồi chạy thử lại.

## Chạy thật (chỉ sau khi người điều hành đã duyệt kết quả chạy thử)

1. Đổi `duocChayThat: false` thành `true`, rồi Lưu.
2. Chọn hàm `chayThat` → **Chạy**. Nhật ký ghi từng việc đã làm và dòng "Kiểm lại: đủ thư mục và quyền".
3. Đổi lại `duocChayThat: false`, rồi Lưu.
4. Chạy `chayThu` thêm một lần: kết quả phải là "Đã đủ, không có việc gì phải làm".

Chạy lại bao nhiêu lần cũng không tạo trùng. Nếu hỏng giữa chừng, phần đã làm vẫn giữ nguyên; sửa nguyên nhân rồi chạy lại.

## Cài máy nhân sự (một lần, người cài máy làm cùng nhân sự)

1. Tải Google Drive for desktop tại google.com/drive/download và cài đặt.
2. Đăng nhập bằng Gmail của nhân sự. Nhân sự tự gõ mật khẩu.
3. **Thêm lối tắt.** Với Gmail thường, bước này là bắt buộc, vì Drive for desktop không hiện mục "Được chia sẻ với tôi". Trên trình duyệt đăng nhập cùng Gmail đó, mở email "đã chia sẻ thư mục" (hoặc vào drive.google.com → **Được chia sẻ với tôi**) → chuột phải vào thư mục bàn → **Sắp xếp** → **Thêm lối tắt** → **Drive của tôi** → **Thêm**.
4. Giữ chế độ mặc định **Truyền trực tuyến tệp** (Stream files). Mở File Explorer → ổ Google Drive (thường là `G:`) → **Drive của tôi** → thư mục bàn: phải thấy ba ngăn. Nên ghim thư mục bàn vào Truy cập nhanh (Quick access) cho tiện.
5. Không đổi tên, không xoá lối tắt. Lối tắt chỉ là đường dẫn: đổi tên lối tắt không đổi thư mục thật; xoá lối tắt thì thư mục biến khỏi máy nhân sự nhưng vẫn còn nguyên trên Drive.

Luồng này không cần cài Bàn Việc, Syncthing hay Trạm.

## Hằng ngày

Nhân sự làm việc như mọi ngày trong thư mục bàn: tạo, sửa, lưu, kéo tệp sang `2_ChoDuyet` hay `3_DaXong`. Không phải tải gì lên máy chủ, không phải làm thêm thao tác nào cho AI. Máy chủ tự kéo dữ liệu theo lịch.

## Thêm bàn sau này

1. Thêm một dòng vào `ban`. Để trống `thuMuc` nếu bàn chưa có thư mục; script sẽ tạo.
2. Chạy thử, chờ duyệt, rồi chạy thật.
3. Cài máy cho nhân sự như phần trên.

Máy chủ chỉ đọc bàn mới sau khi tên bàn được thêm vào `drive_chi_ban`. Đây là việc riêng, cần được duyệt.

## Lưu ý khi dùng Gmail thường

- Tệp nhân sự tạo trong thư mục bàn thuộc sở hữu Gmail của nhân sự và tính vào dung lượng của họ, không phải của tài khoản mẹ. Nếu nhân sự xoá tệp, tệp vào Thùng rác của họ; máy chủ vẫn giữ bản đã kéo về.
- Muốn thôi cấp quyền cho một nhân sự thì làm tay trên Drive (Chia sẻ → bỏ người đó). Script không gỡ quyền.
- Muốn bỏ bước thêm lối tắt và để công ty sở hữu mọi tệp thì cần Google Workspace (Shared drive). Hiện chưa làm.
