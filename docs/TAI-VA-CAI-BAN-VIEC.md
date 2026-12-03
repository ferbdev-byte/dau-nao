# Cài Bàn Việc bằng link: một trang cho nhân viên

Làm một lần trên **máy làm việc (Windows)** của bạn. Không cần quyền quản trị. Chừng 10 phút.

## 1. Tải tệp cài

1. Ở máy đang nối mạng của công ty, bấm link tải người điều hành gửi bạn (dạng `https://<tên máy chủ>:8770/tai-ban-viec`). Chỉ dùng đúng link đó. Ở ngoài công ty link không mở được.
   Trình duyệt báo *"Kết nối không riêng tư"* (chứng chỉ do máy chủ công ty tự ký) thì bấm **Nâng cao** (**Advanced**) → **Tiếp tục** (**Proceed**).
2. Tệp **`Cai-Ban-Viec.exe`** (hay `Cai-Ban-Viec-thu.exe` nếu bàn bạn được chọn thử bản mới) về thư mục **Tải về / Downloads**.
   Trình duyệt báo *"tệp này không thường được tải xuống"* thì bấm vào dòng tải xuống → **Giữ lại** (**Keep**).

## 2. Cài: bấm đúp một lần

1. Bấm đúp tệp vừa tải.
2. Windows hiện bảng xanh **"Windows đã bảo vệ máy tính"** (**"Windows protected your PC"**): bấm **Thông tin thêm** (**More info**) → **Vẫn chạy** (**Run anyway**). Bảng này hiện vì tệp cài nội bộ của công ty chưa gắn chữ ký số.
3. Máy tự cài Bàn Việc, đặt lối tắt **Bàn Việc** trên Desktop rồi mở Bàn Việc. Bàn Việc không cài phần đồng bộ nào và **không tự lấy file của bạn**.

Máy đã có Bàn Việc từ trước thì chạy tệp cài vẫn được: máy thay bản mới, giữ nguyên mật khẩu và thư mục làm việc.

## 3. Vào bàn

Bấm **Vào**. Lần đầu: viết tên của bạn và đặt mật khẩu Bàn Việc (chỉ bạn biết).

## 4. Màn "Chuẩn bị máy"

Bàn Việc chỉ mở trang chính khi hai bước dưới đây xanh. Mỗi bước có nút do Bàn Việc bày sẵn; bấm theo thứ tự, xong thì bấm **Kiểm tra lại**.

- **Bước 1 · Google Drive:** đăng nhập bằng Gmail công ty dạng **`bls.<họ và tên>@gmail.com`** (viết liền, không dấu, chữ thường; ví dụ `bls.vongoccuong@gmail.com`). Đăng nhập bằng Gmail khác thì màn báo đó không phải tài khoản công ty: đăng xuất, đăng nhập lại đúng Gmail. Chưa có Gmail này thì nhờ người điều hành.
- **Bước 2 · Trợ lý:** bấm **Đăng nhập trợ lý**, đăng nhập tài khoản Claude công ty cấp. Báo cài hỏng thì bấm **Thử cài lại**; vẫn hỏng thì bấm **Nhờ người điều hành giúp**.

Hai bước xanh là xong. Từ đây, file muốn gửi công ty thì bạn tự đưa lên thư mục Drive của mình (nút **Mở Drive** trong Bàn Việc).

## 5. Khi gặp sự cố

Chụp màn hình chỗ báo lỗi, gửi người điều hành kèm bạn đang ở bước nào. **Không bao giờ** đưa mật khẩu (Gmail, Claude, Bàn Việc) cho ai.

---

*Dành cho người điều hành.* Link nằm ở app Host, màn **Máy chủ**, thẻ **Link tải Bàn Việc** (bấm chuột phải vào link để chép):

- Link tải thẳng từ máy chủ qua kênh bàn (cổng 8770, chỉ máy trong mạng nội bộ), không qua Google Drive: máy chủ không đặt tệp nào lên Drive (B51). Kênh bàn phải đang bật (`"kenh_ban": "1"` trong `cau-hinh.json`, mở tường lửa bằng `cong-cu\mo-cong-ban.ps1`); tắt thì thẻ báo "kênh bàn đang tắt".
- **Link bản cho mọi bàn** (`https://<tên máy chủ>:8770/tai-ban-viec`): gửi mọi người. Máy chủ chỉ trả tệp cài khi tệp khớp sổ và mang bản đang phát cho mọi bàn; link không đổi khi có bản mới. Thẻ hiện mã SHA-256 tệp cài để đối chiếu nếu cần.
- **Link bản đang thử** (`https://<tên máy chủ>:8770/tai-ban-viec-thu`): chỉ hiện khi có lượt thử, ghi rõ bàn thử. **Chỉ gửi cho bàn thử đó.** Hết lượt thử (đã mở cho mọi bàn, hay thôi bản đó) thì link trả 404.
- Mở bản đang thử cho mọi bàn: phòng **Phát hành thử**, lệnh **Mở cho mọi bàn ngay**. Máy chủ chỉ tự mở sau 24 giờ ổn khi bàn thử báo được tình trạng về máy chủ (qua kênh mạng nội bộ); chưa có kênh thì người điều hành thử trên bàn thử rồi tự bấm. Việc mở không cần đồng bộ: máy chủ đặt bản vào chỗ phát hành và làm lại tệp cài cho link bản mọi bàn.
- Link chỉ dùng cài **lần đầu**. Về sau Bàn Việc lên bản mới qua kênh của máy chủ trong mạng nội bộ; Bàn Việc báo **"Có bản Bàn Việc mới"** thì người dùng bấm **Cập nhật**.
