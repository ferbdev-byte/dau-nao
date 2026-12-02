# Hướng dẫn tải và cài Bàn Việc bằng link

Làm một lần trên **máy làm việc (Windows)** của bạn. Không cần quyền quản trị.

## 1. Tải tệp cài đặt

1. Bấm vào link tải do người điều hành gửi. Link có dạng `https://drive.google.com/uc?export=download&id=...` (Google Drive của công ty). Link này **không đổi**: lúc nào bấm cũng tải đúng bản Bàn Việc mới nhất.
2. Chờ tải xong tệp tên **`Cai-Ban-Viec.exe`** về máy (thường nằm trong thư mục **Tải về / Downloads**).
   - Nếu trình duyệt báo *"tệp này không thường được tải xuống"*, bấm vào dòng tải xuống → **Giữ lại** (**Keep**).
3. Chỉ dùng đúng link và tệp do người điều hành gửi cho bạn.

*Dành cho người điều hành:* link nằm trên trang điều hành, thẻ **Sức khỏe hệ thống**, dòng **Máy mới cài Bàn Việc** (bấm chuột phải vào chữ "link tải bản …" → Sao chép địa chỉ liên kết). Trên chính máy host còn có đường ngắn `http://localhost:8765/tai-ban-viec` chuyển thẳng tới link đó. Mỗi lần máy chủ phát hành bản Bàn Việc mới cho mọi bàn, nó tự chép tệp cài mới đè lên cùng tệp trên Drive, kiểm mã băm SHA-256 khớp rồi mới coi là xong; không cần gửi lại link. Chỉ khi ai đó xoá tệp `Tai-Ban-Viec/Cai-Ban-Viec.exe` trên Drive thì link mới đổi: máy chủ nhắn "Link tải Bàn Việc ĐÃ ĐỔI", gửi link mới cho người cần cài.

## 2. Chạy tệp và vượt cảnh báo xanh của Windows

1. Bấm đúp vào tệp **`Cai-Ban-Viec.exe`** vừa tải.
2. Windows có thể hiện bảng cảnh báo xanh **"Windows đã bảo vệ máy tính"** (tiếng Anh: **"Windows protected your PC"**):
   - Bấm **Thông tin thêm** (hoặc **More info**).
   - Bấm tiếp **Vẫn chạy** (hoặc **Run anyway**).
   - *Vì sao hiện bảng này:* đây là tệp cài nội bộ của công ty, hiện chưa gắn chữ ký số nên Windows hỏi xác nhận trước khi chạy.
3. Chờ máy tự cài Bàn Việc (vào `%LOCALAPPDATA%\BanViec`, kèm phần đồng bộ chạy ẩn và lối tắt **Bàn Việc** trên Desktop).
4. Nếu Windows hiện bảng hỏi tường lửa cho Syncthing, bấm **Hủy** (**Cancel**); Bàn Việc vẫn hoạt động bình thường.

## 3. Mở Bàn Việc và đăng nhập Gmail công ty

1. Cài xong, Bàn Việc sẽ tự mở (nếu chưa thấy, bấm đúp lối tắt **Bàn Việc** trên Desktop).
2. Làm theo hướng dẫn trên màn hình:
   - Nếu là máy mới nối lần đầu và màn hình hiện mã máy 7 ký tự (hoặc hỏi mật khẩu tạm), nhắn cho người điều hành để được duyệt và làm theo hướng dẫn đặt mật khẩu riêng `(CHƯA RÕ: quy trình mới có bỏ bước mã 7 ký tự / mật khẩu tạm này không)`.
   - Khi Bàn Việc yêu cầu đăng nhập Google Drive / Gmail công ty, dùng đúng Gmail dạng **`bls.<họ và tên>@gmail.com`** (viết liền, không dấu, chữ thường; ví dụ `bls.vongoccuong@gmail.com`).
   - Nếu chưa có Gmail này, tạo đúng tên trên theo hướng dẫn ở thẻ **Tài khoản Google của bàn** trong Bàn Việc rồi đăng nhập lại.

## 4. Cài Claude Code và đăng nhập tài khoản Claude

1. Bàn Việc sẽ tự cài **Claude Code** và hiện yêu cầu đăng nhập **Claude** bằng tài khoản do công ty cấp `(CHƯA RÕ: màn hình tự cài cụ thể, vì bản mã hiện tại của Bàn Việc chỉ tìm Claude Code có sẵn trên máy chứ chưa tự cài)`.
2. Làm theo từng bước hiện trên màn hình để hoàn tất đăng nhập.
3. **Tuyệt đối không đưa mật khẩu** (mật khẩu Gmail, mật khẩu Claude hay mật khẩu Bàn Việc) cho bất kỳ ai.

## 5. Khi gặp sự cố

1. Chụp lại **ảnh màn hình** chỗ đang báo lỗi hoặc bị đứng yên.
2. Nhắn gửi ảnh đó cho **người điều hành** `(CHƯA RÕ: kênh nhắn cụ thể — Zalo hay nhóm chat nào)` và nói rõ bạn đang làm tới bước nào để được hỗ trợ.

---

**Lưu ý nhỏ:**
- Nếu máy đã cài Bàn Việc từ trước, chạy `Cai-Ban-Viec.exe` vẫn được: máy tự thay bản mới, giữ nguyên mật khẩu và thư mục làm việc.
- Về sau khi có bản mới, Bàn Việc báo **"Có bản Bàn Việc mới"** thì chỉ cần bấm **Cập nhật**, không cần tải lại từ link này.
- Xem cách dùng hằng ngày tại `docs/DUNG-HANG-NGAY.md`.
