# Máy chủ tự chạy lại sau khi mất điện hay khởi động lại

Mục tiêu: máy host bật lên là trung tâm (Syncthing, lính canh, máy chủ) tự chạy, **không cần ai đăng nhập Windows** và **không bật tự động
đăng nhập tài khoản quản trị**. Có hai phần: phần mềm (làm một lần trên Windows) và phần cứng (BIOS, nguồn điện).

## 1. Phần mềm: tác vụ chạy cùng Windows (một lần)

Trên máy host, đăng nhập tài khoản đang chạy máy chủ (hiện là `Admin`), bấm đúp `C:\Kho\_DAU-NAO\cong-cu\Cai-tu-khoi-dong.cmd`.

- Cửa sổ hỏi mật khẩu Windows của tài khoản đó: gõ rồi Enter (chữ không hiện ra). Mật khẩu do Windows cất cho Task Scheduler, không ghi ra
  tệp, không gửi đi đâu. Không gửi mật khẩu vào cuộc trò chuyện.
- Báo `Access is denied`: bấm chuột phải `Cai-tu-khoi-dong.cmd` → **Run as administrator**, làm lại.
- Đổi mật khẩu Windows sau này thì bấm lại tệp này (tác vụ cũ sẽ không chạy được với mật khẩu cũ).

Tác vụ `Bao Long\Trung tam` chạy khi Windows khởi động (chờ 1 phút) và mỗi 5 phút, quyền thường (không nâng quyền), mỗi lần: bật Syncthing nếu
chưa chạy, rồi chạy lính canh `van-phong\canh-gac.pyw`. Lính canh chỉ chạy một bản, nên lần lặp khi mọi thứ đang chạy sẽ thoát ngay. Đăng xuất
Windows làm tắt những gì chạy trong phiên đó; tối đa 5 phút sau tác vụ dựng lại. Windows Update tự khởi động lại máy cũng vậy.

Vì sao cần mật khẩu (không dùng kiểu "không lưu mật khẩu" của Task Scheduler): máy chủ tự cập nhật bằng git, và git lấy quyền GitHub từ Windows
Credential Manager, thứ chỉ mở được trong phiên có mật khẩu.

Lối tắt cũ trong thư mục Startup (`Bat-trung-tam.cmd`) và tác vụ `Start Syncthing at logon` của bộ cài Syncthing vẫn giữ: tác vụ mới hỏng thì
lúc đăng nhập mọi thứ vẫn bật như trước.

Kiểm và gỡ:

```
python C:\Kho\_DAU-NAO\cong-cu\tu-khoi-dong.py kiem    # có tác vụ chưa, lần chạy gần nhất, kết quả, lần kế tiếp
python C:\Kho\_DAU-NAO\cong-cu\tu-khoi-dong.py go      # gỡ tác vụ (không dừng máy chủ đang chạy)
```

Thử thật: khởi động lại máy, **không đăng nhập**, chờ 2 phút, rồi mới đăng nhập và mở trang trung tâm. Trang chạy ngay (không chờ lính canh
khởi động) và nút "mở thư mục trên máy host" báo "Máy chủ đang chạy nền ... Mở bằng File Explorer" là máy chủ đã chạy từ tác vụ: máy chủ chạy
nền không hiện cửa sổ lên màn hình người đăng nhập, nên trang báo đường dẫn để mở bằng File Explorer.

## 2. Phần cứng: máy tự bật khi có điện lại

Windows chỉ chạy được tác vụ khi máy đã bật. Sau khi cúp điện, máy cần tự bật: đặt trong BIOS. Bo mạch máy host là ASUS TUF GAMING Z890-PLUS WIFI
(BIOS AMI). Làm tại máy, cần bàn phím và màn hình:

1. Khởi động lại máy, khi logo ASUS hiện thì nhấn liên tục phím **Delete**.
2. Đang ở EZ Mode thì nhấn **F7** để sang **Advanced Mode**.
3. Chọn thẻ **Advanced** → **APM Configuration**.
4. **Restore AC Power Loss** → chọn **Power On** (mặc định là Power Off).
5. Nhấn **F10** → **OK** để lưu và khởi động lại.

Thử: tắt Windows bình thường, rút điện (hoặc gạt công tắc nguồn sau máy) **30 giây**, cắm lại. Máy phải tự bật mà không cần bấm nút nguồn.
Tính năng này chỉ chạy khi máy mất điện hẳn; tắt bằng Windows rồi không rút điện thì máy không tự bật.

Nên có **UPS** cho máy host: nhật ký Windows trên máy này ghi ba lần tắt đột ngột gần đây (17/11 12:59, 22/11 12:57, 23/11 00:29). Mất điện giữa lúc ghi có thể làm
hỏng tệp đang đồng bộ hay bản sao lưu. UPS giữ máy chạy qua lúc chập chờn; cúp lâu thì máy tắt, có điện lại thì bước trên tự bật máy, bước 1 tự
chạy trung tâm.

## 3. Orca tự mở lại sau khi máy khởi động lại

Orca là ứng dụng chạy các phiên Claude trên máy host. Máy sập rồi bật lại thì Orca không tự mở. Có hai lớp lo việc này.

### Lối tắt khởi động (chủ máy tự chạy một lần)

Mở cmd rồi chạy:

```
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Kho\_DAU-NAO\cong-cu\dang-ky-orca-tu-mo.ps1
```

Lệnh đặt một lối tắt Orca vào thư mục Startup của tài khoản đang dùng. Không cần quyền quản trị, không hỏi mật khẩu. Thêm `-Kiem` để xem đã có chưa, thêm `-Go` để gỡ. Lối tắt chỉ chạy khi có người đăng nhập Windows.

### Tự đánh thức mỗi 15 phút

Tác vụ "Orca tu danh thuc" chạy `C:\Orca\BaoLong\tu-danh-thuc.ps1`. Bản gốc của tệp nằm ở `cong-cu\tu-danh-thuc.ps1` trong kho mã. Sửa bản gốc xong thì chép sang `C:\Orca\BaoLong`. Mỗi lượt nó xét ba điều trước khi mở phiên:

- Tệp `.claude.json` hỏng thì cất bản hỏng vào `C:\Orca\_tam\claude-json-hong`, rồi chép bản sao gần nhất còn đọc được.
- Orca không trả lời thì mở Orca, chờ tối đa 90 giây rồi thử lại.
- Không đọc được số hạn mức Claude thì không mở phiên mới.

Điều nào máy không tự xử được thì hiện ở mục Cần để ý, mức nặng. Ổn lại thì mục tự hết. Riêng mục tệp `.claude.json` hỏng hiện trong 24 giờ.

## Những gì không tự làm

- Không tự đặt lối tắt Orca vào Startup: chủ máy chạy lệnh ở mục 3.

- Không đăng ký tác vụ khi chưa có người gõ mật khẩu Windows trên máy host.
- Không đổi BIOS, không đổi cài đặt nguồn điện của Windows.
- Không bật tự động đăng nhập Windows.
