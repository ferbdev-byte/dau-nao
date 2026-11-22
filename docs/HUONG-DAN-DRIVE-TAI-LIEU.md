# Nối Google Drive tài liệu (chỉ đọc)

Toà **Tài Liệu Drive** (`van-phong/thienkhu/phong/drive.py`) kéo tài liệu nhân sự làm trên Google Drive về máy chủ, một chiều, chỉ đọc. Kho tri thức đọc từ đó. Phần này tách hẳn khỏi sao lưu:

| | Sao lưu | Đọc tài liệu |
|---|---|---|
| Tài khoản Google | Tài khoản sao lưu riêng | Tài khoản đọc tài liệu riêng (không phải tài khoản sao lưu, không phải tài khoản của một nhân sự) |
| Project Google Cloud | `bao-long-sao-luu` | Project khác, ví dụ `bao-long-tai-lieu` |
| Tệp ứng dụng trên host | `%APPDATA%\TrungTam\google-oauth.json` | `%APPDATA%\TrungTam\google-oauth-tai-lieu.json` |
| Quyền | `drive.file` (chỉ tệp nó tạo) | `drive.readonly` (đọc mọi thứ tài khoản đó thấy) |

Máy chủ không đăng nhập phần đọc tài liệu khi chưa có tệp ứng dụng riêng, khi tệp đó trùng ứng dụng sao lưu, hay khi tài khoản vừa đăng nhập có thư mục `BaoLong-MaHoa` ở gốc Drive (là tài khoản sao lưu): lần đăng nhập đó bị bỏ ngay. Không dùng ứng dụng chung của rclone.

## Xác minh của Google

`drive.readonly` là quyền hạn chế. Ứng dụng chưa được Google xác minh vẫn dùng được khi ít hơn 100 người dùng: lúc đăng nhập Google hiện màn hình "ứng dụng chưa được xác minh", người đăng nhập bấm Nâng cao rồi đi tiếp. Ở đây chỉ một tài khoản đăng nhập trên máy host, nên không cần nộp xác minh. Nếu tài khoản đọc tài liệu thuộc Google Workspace của công ty thì chọn đối tượng **Internal**: không có màn hình cảnh báo, không giới hạn số người. Không để ở chế độ Testing: quyền tự hết sau 7 ngày.

## Các bước (người điều hành làm)

1. **Tài khoản đọc tài liệu.** Tạo một tài khoản Google riêng (mật khẩu mạnh, bật xác minh hai bước, email và số điện thoại khôi phục của công ty). Chủ thư mục chia sẻ cho tài khoản này quyền **Người xem** đúng các thư mục được phép dùng, không chia sẻ gì khác. Thí điểm: chỉ `01_LamViec_NhanSu/Cuong` (chia sẻ riêng thư mục bàn, không chia sẻ `01_LamViec_NhanSu`) và `02_BaoCao_DaDuyet`. Không bật "người xem không được tải xuống" trên các thư mục đó: máy chủ cần xuất Docs, Sheets thành tệp.
2. **Project.** Vào [console.cloud.google.com](https://console.cloud.google.com) bằng tài khoản đọc tài liệu, tạo project `bao-long-tai-lieu`, bật **Google Drive API**.
3. **Google Auth Platform → Get started**: tên `Bao Long doc tai lieu`, email hỗ trợ, đối tượng **External** (hay **Internal** nếu là Workspace), email liên hệ, Create.
4. **Data Access → Add or remove scopes**: thêm `https://www.googleapis.com/auth/drive.readonly`, Save.
5. **Audience → Publish app** (In production). Không nộp xác minh.
6. **Clients → Create client → Desktop app** → Create → **tải JSON ngay** (mã bí mật chỉ hiện một lần). Lưu thành `%APPDATA%\TrungTam\google-oauth-tai-lieu.json` trên máy host; cất thêm một bản trong trình quản lý mật khẩu.
7. Toà **Tài Liệu Drive** phải ghi "Đã thấy ứng dụng Google riêng cho phần đọc tài liệu" và có nút **Đăng nhập Google để đọc tài liệu**. Bấm, chọn **tài khoản đọc tài liệu**, qua màn hình cảnh báo (Nâng cao → đi tiếp), cho phép quyền xem tệp Google Drive.
8. **Chọn thư mục Drive**: gõ tên các thư mục được phép, cách nhau bằng dấu chấm phẩy (máy tự tìm trong Được chia sẻ với tôi). Thí điểm: `01_LamViec_NhanSu/Cuong; 02_BaoCao_DaDuyet`.

Không đăng nhập từ cửa sổ dòng lệnh mở trong ứng dụng Claude: rclone ở đó ghi vào một `rclone.conf` khác máy chủ không thấy. Tệp JSON ở bước 6 cũng lưu
bằng File Explorer hay trình duyệt trên máy host, không lưu từ cửa sổ dòng lệnh đó.

## Thí điểm một bàn

Đặt trong `C:\Kho\_DAU-NAO\cau-hinh.json` **trước khi đăng nhập** (lượt kéo đầu chạy ngay khi chọn thư mục):

```json
"drive_chi_ban": ["Cuong"]
```

Lớp chặn thứ nhất là quyền Google: tài khoản đọc chỉ được chia sẻ riêng thư mục `01_LamViec_NhanSu/Cuong`. Chọn `01_LamViec_NhanSu/Cuong` thì máy tìm
**mã** của đúng thư mục đó (trong thư mục cha nếu xem được, không thì trong Được chia sẻ với tôi), kéo theo mã và đặt file ở
`Luu-tru\_Drive\01_LamViec_NhanSu\Cuong` như khuôn, nên ngăn Đang làm, Chờ duyệt, Đã xong và bàn chủ vẫn đúng. Không thấy thư mục, thấy hai thư mục
cùng tên, hay bàn không thuộc `drive_chi_ban` thì máy báo lỗi và không chọn gì; mất quyền về sau thì lượt kéo hỏng, thẻ báo, máy không tìm chỗ khác.
Đăng nhập bằng tài khoản chủ thư mục thì gõ đủ đường dẫn từ Drive của tôi (ví dụ `Công ty/01_LamViec_NhanSu/Cuong`): thấy thư mục cha ở đó thì máy
chỉ tìm thư mục bàn trong đó, không thấy thì báo lỗi, không tìm thư mục cùng tên ở Được chia sẻ với tôi.

Lớp thứ hai là `drive_chi_ban` trên máy host: trong `01_LamViec_NhanSu` máy chỉ kéo và chỉ liệt kê thư mục bàn `Cuong` (luật lọc của rclone). File của bàn khác không về máy chủ, không vào sổ mã,
sổ phiên bản hay mục lục, dán link cũng không lấy được. `02_BaoCao_DaDuyet` vẫn kéo trọn. Tên bàn có ký tự đặc biệt của luật lọc (`* ? [ ] { } / \`)
thì máy không kéo gì từ `01_LamViec_NhanSu` và thẻ báo cấu hình hỏng. Bỏ khoá này (hay để `[]`) là kéo mọi bàn như cũ.

Có thêm `drive_bang_nhan_su` thì danh sách thư mục bàn lấy theo bảng điều khiển nhân sự (`docs/HUONG-DAN-DRIVE-CHUAN-BI.md`): máy đọc bảng
bằng quyền chỉ đọc, chỉ nhận bàn script đã báo đủ và có mã khớp thư mục thật trong `01_LamViec_NhanSu`; `drive_chi_ban` vẫn là trần.

Nghiệm thu: `python cong-cu\nghiem-thu-drive.py` (chỉ đọc kho, không gọi Google; kịch bản báo giá mẫu 100 → 120 triệu ở đầu tệp), báo riêng hai nhóm.
Nhóm A là lịch sử phiên bản của cùng một file (một File ID). Nhóm B là quan hệ giữa bản gốc và bản sao đã duyệt trong `02_BaoCao_DaDuyet`: hai File ID
khác nhau, máy không biết bản sao được sao từ đâu, chỉ nối khi nội dung trùng hệt. Giai đoạn 1 chỉ thư mục bàn: nhóm B là CHƯA TỚI, và 02 đã chọn hay
đã kéo là ngoài phạm vi. Giai đoạn 2, sau khi người điều hành duyệt phạm vi 02 và chọn thêm 02: chạy với `--co-02`.
`--mo-phong` chạy cùng các bước trên dữ liệu mô phỏng; `--claude` hỏi thêm Claude không công cụ, không cần bật `tri_thuc_hoi`.

## Dừng ngay

Không cách nào dưới đây đụng tới tài liệu trên Drive; file đã kéo về vẫn nằm trên máy host.

1. Toà **Tài Liệu Drive** → **Ngắt phần đọc tài liệu**: xoá lần đăng nhập đọc tài liệu khỏi máy host, máy thôi kéo ngay.
2. Thu hồi hẳn: đăng nhập tài khoản đọc tài liệu → myaccount.google.com → Bảo mật → Ứng dụng và dịch vụ của bên thứ ba → `Bao Long doc tai lieu` → Xoá quyền truy cập.
   Hay chủ thư mục bỏ chia sẻ hai thư mục cho tài khoản đọc tài liệu.

Máy host chỉ chạy các lệnh rclone đọc (`copy` từ Drive về máy, `lsjson`, `lsf`, `lsd`, `backend drives`) với quyền `drive.readonly`: Google không cho
lần đăng nhập này sửa, chuyển hay xoá gì trên Drive.

## Kết nối cũ

Ngày 21/11/2026 cấu hình rclone thật của máy chủ chưa có mục `saoluu` hay `tailieu`. Cấu hình lạc trong vùng ảo hoá của ứng dụng Claude (`...\Packages\Claude_...\LocalCache\Roaming\rclone\rclone.conf`) có ba mục `saoluu`, `tailieu`, `taothumuc` (loại drive, chỉ xem tên và loại); máy chủ không dùng chúng. Bàn Việc trên máy nhân sự (`tram/drive_ban.py`) vẫn đăng nhập Drive của từng người bằng ứng dụng chung của rclone. Vì vậy chưa thu hồi ứng dụng "rclone" ở trang quyền của tài khoản Google nào: làm vậy cắt luôn Bàn Việc của người đó. Chỉ dọn cấu hình lạc sau khi sao lưu và phần đọc tài liệu đã chạy bằng ứng dụng riêng, theo `docs/SO-TAY-SU-CO.md` mục Cấu hình rclone lạc chỗ.
