# Nối trung tâm với hệ thống kế toán

Sổ sách, thu chi và công nợ của công ty nằm trên một hệ thống riêng (kho mã `tracking`, có trang quản trị và máy chủ đặt ở nơi khác). Trung tâm không làm lại kế toán và không giữ bản sao sổ sách. Trung tâm chỉ nối vào theo ba cách dưới đây, cách nào cũng chỉ đọc. Ngoại lệ duy nhất là cổng ghi bài blog của website (mục 4, B97), không đụng sổ sách.

| # | Nối gì | Trạng thái | Cần gì để chạy |
|---|---|---|---|
| 1 | **Canh sống chết**: trang web và máy chủ kế toán còn trả lời không | Chạy ngay khi có địa chỉ trong cấu hình | Hai địa chỉ trong `cau-hinh.json` |
| 2 | **Đếm việc đang chờ**: bao nhiêu phiếu chờ duyệt, công nợ tới hạn, giao dịch chưa khớp | Chạy khi bên kế toán có cổng đếm và máy host có khoá đọc | Cổng ở bên kế toán, một khoá đặt ở hai nơi |
| 3 | **Giao việc sửa mã**: giao cho model trong AI Lab làm việc trong kho mã kế toán | Chạy khi kho mã đã đăng ký trong Agent Orchestrator | Chọn dự án trên thẻ model |

## 1. Canh sống chết

Máy chủ của trung tâm gọi hai địa chỉ, 5 phút một lần (khoá `ke_toan_nhip`, tính bằng giây):

- `<ke_toan_web>/login`: trang quản trị còn mở được không.
- `<ke_toan_api>/health`: máy chủ kế toán và cơ sở dữ liệu của nó còn sống không.

Một lượt hỏng lẻ thì chưa báo. Hỏng hai lượt liên tiếp thì "Hệ thống kế toán không trả lời" lên đầu mục Cần để ý, vào nhật ký, và toà Kế Toán trên trang tắt đèn. Khi đang hỏng, trung tâm hỏi lại mỗi phút. Sống lại thì nhật ký ghi đã ngừng bao lâu.

Hai lời gọi này không mang khoá và không đọc dữ liệu nào.

**Hệ quả cần biết:** nếu máy chủ kế toán thuộc loại tự ngủ khi vắng người, việc hỏi thăm 5 phút một lần giữ cho nó luôn thức. Người dùng không còn phải chờ nó thức dậy, đổi lại nó chạy suốt tháng. Muốn nó được ngủ thì đặt `ke_toan_nhip` lên 3600.

## 2. Đếm việc đang chờ

### Hợp đồng giữa hai bên

Bên kế toán mở một cổng chỉ đọc cho trung tâm:

```
GET <ke_toan_api>/api/v1/hub/accounting
Authorization: Bearer <khoá đọc>
```

Trả lời khi khoá đúng:

```json
{ "v": 1, "at": "2026-11-13T02:00:00.000Z",
  "groups": [ { "id": "REVIEW", "title": "Phiếu chờ duyệt", "total": 4 },
              { "id": "DEBT_DUE", "title": "Công nợ tới hạn", "total": 2 } ] }
```

Quy tắc của cổng (bên kế toán phải giữ):

1. **Chỉ có số đếm.** Không số tiền, không tên người, không tên khách, không nội dung phiếu, không mã phiếu.
2. **Đóng khi chưa cấu hình.** Bên kế toán chưa đặt khoá thì cổng trả 404, coi như không tồn tại.
3. **Khoá sai thì 401**, so khoá bằng phép so không lộ thời gian, và giới hạn số lần gọi.
4. **Chỉ đọc.** Cổng không ghi gì vào sổ sách, không tạo phiên đăng nhập, không trả được gì ngoài mẫu trên.
5. Số đếm là của cả công ty, không theo một người đang đăng nhập.

Phía trung tâm (`van-phong/thienkhu/ke_toan.py`) không tin câu trả lời: chỉ giữ lại `id` (chữ, số, gạch), `title` (cắt 80 ký tự) và `total` (số nguyên dương); mọi trường khác bị bỏ trước khi vào trạng thái của máy chủ. Vì vậy dù bên kia lỡ trả thừa, số tiền cũng không lọt sang trang điều hành, báo cáo hay nhật ký.

### Khoá đọc

Khoá là một chuỗi ngẫu nhiên từ 32 ký tự trở lên, chỉ gồm chữ, số, gạch nối, gạch dưới và dấu chấm. Chủ máy đặt nó ở đúng hai nơi:

- Bên kế toán: biến môi trường `HUB_READ_TOKEN` của máy chủ kế toán.
- Máy host: file `%APPDATA%\TrungTam\hub-tracking-key.txt` (B92; trước là `ke-toan.khoa`), một dòng duy nhất là khoá. Tạo thư mục và file này bằng File Explorer và Notepad, không nhờ Claude: Claude không được chạm vào khoá, và file do ứng dụng Claude ghi vào `%APPDATA%` rơi vào vùng riêng của ứng dụng đó, máy chủ không thấy.

B98 (chủ 13/12/2026: không muốn tạo thêm khoá): khi `HUB_READ_TOKEN` chưa đặt, cổng đếm việc nhận khoá ghi bài blog `HUB_WRITE_TOKEN` (mục 4). Đã đặt `HUB_READ_TOKEN` thì chỉ khoá đọc mở được cổng, khoá ghi bị từ chối. Phía máy host đọc `hub-tracking-key.txt`, chưa có thì `hub-write-key.txt` (tệp do `Tao-khoa-ghi-blog.cmd` tạo), ở cả `%APPDATA%\TrungTam` và vùng riêng của ứng dụng Claude. Bảng Cách nối trên thẻ chỉ còn: chạy tệp đó, dán khoá vào `HUB_WRITE_TOKEN` trên Render, bấm Hỏi lại ngay.

Trung tâm không bao giờ tạo, ghi, in hay gửi khoá này đi đâu ngoài đầu thư `Authorization` tới đúng `ke_toan_api`. Khoá không nằm trong kho giấy tờ, không nằm trong git, không xuất hiện trong `/api/state`. Claude và các model không được đọc file này. Lộ khoá thì kẻ có khoá cũng chỉ đọc được vài con số đếm; đổi khoá bằng cách đặt chuỗi mới ở cả hai nơi.

Khi đã có số đếm: mục Cần để ý có dòng "Kế toán có N việc đang chờ" kèm nút Mở Kế toán, thẻ Web quản lý liệt kê từng nhóm, báo cáo sáng có một dòng về kế toán.

### Trang Web quản lý trên Host (B92)

Phòng mã `ketoan` hiện tên "Web quản lý". Lối vào: ô Web quản lý ở dải Đầu vào của bản đồ Host, mở `#/man/phong-ban/ketoan`. Chỉ trang điều hành Host có trang này; Bàn Việc không thấy.

- Đo mỗi 15 phút (`ke_toan_nhip`, mặc định 900 giây): trang web (`ke_toan_web` + `/login`) và máy chủ API (`ke_toan_api` + `/health`), mã HTTP và thời gian trả lời. Hỏng thì hỏi lại sau một phút.
- Sổ đo 7 ngày: `Nhat-ky\web-quan-ly.jsonl`, mỗi lần đo một dòng `[lúc, mã web, ms web, mã API, ms API]`. Không có khoá hay số liệu kế toán trong sổ. Trang bày bảng theo ngày và 12 lần đo gần nhất.
- Máy chủ API ở Render ngủ khi vắng người: lần đầu không nối được, hết giờ chờ hay 502, 503, 504 trong khi trang web vẫn trả lời thì thẻ ghi "Đang thức dậy", không báo sập. Trả lời chậm hơn 20 giây thì ghi là vừa thức dậy. Hai lần đo liền hỏng mới là sập: mục đỏ ở Cần để ý, dòng Dịch vụ ngoài của thẻ Hệ thống ở màn Sức khoẻ máy chủ đỏ theo.
- Chưa có tệp khoá: thẻ "Chưa nối" và bảng Cách nối ba bước. 401, 403 (khoá không khớp), 404 (Render chưa chạy bản mới, chưa đặt `HUB_WRITE_TOKEN` hay `HUB_READ_TOKEN`, hay chưa đặt `HUB_ORG_ID`), 429 (sai khoá nhiều lần) được nói bằng lời thường.
- Nút Mở trang quản lý mở `ke_toan_web` trên trình duyệt của máy host; địa chỉ lấy từ cấu hình, trang không gửi địa chỉ lên.

## 3. Giao việc sửa mã kế toán

Thẻ của mỗi model trong AI Lab có ô chọn dự án khi Agent Orchestrator trên máy host có từ hai dự án trở lên. Chọn dự án kế toán rồi giao việc như thường: Agent Orchestrator mở một phiên trong một bản làm việc riêng của kho mã đó, làm trên nhánh riêng, mở PR và dừng. Trung tâm chỉ nhận dự án đã đăng ký sẵn trong Agent Orchestrator; trang không tự thêm được dự án.

Hệ thống kế toán đang chạy thật và giữ tiền của công ty. Vì vậy:

- Việc giao từ trung tâm luôn kết thúc ở PR. Người duyệt và gộp là chủ.
- Phiên trong AI Lab chạy ngoài hàng rào cứng (xem KIEN-TRUC.md, điểm yếu 10). Đọc PR trước khi gộp, nhất là phần đụng tới tiền, quyền và cơ sở dữ liệu.

## 4. Tự đăng bài blog (B97)

Bài blog của website nằm trong hệ thống này. Chủ đồng ý ngày 13/12/2026 cho máy chủ tự đăng bài blog phòng Website & SEO viết. Đây là lời gọi ghi duy nhất sang hệ thống kế toán, đi qua `ke_toan.bai_blog`, và chỉ vào cổng `/api/v1/hub/website` (hợp đồng ở `docs/HUB_WEBSITE_GATE.md` trong kho mã `tracking`).

- Cổng có khoá ghi riêng: biến `HUB_WRITE_TOKEN` trên Render, cùng chuỗi đó trong `%APPDATA%\TrungTam\hub-write-key.txt` trên máy host (đọc cả bản trong vùng riêng của ứng dụng Claude). Thiếu một bên thì cổng trả 404 và máy chủ chỉ soạn nháp như cũ.
- Cổng chỉ cho xem danh sách bài, tạo bài, sửa bài do máy chủ tạo, ẩn hay hiện lại bài. Không xoá bài, không đụng sổ sách, tiền hay người.
- B100: cổng có thêm `GET /leads?since=<giờ ISO>`, chỉ đọc. Nó trả tối đa 100 yêu cầu form mới nhất của website, không trả thư rác. Máy chủ chỉ chép yêu cầu của form Nhận báo giá (form này ghi tên cơ sở, không ghi tên người) vào sổ `Nhat-ky\khach-y-te.json` cho màn Khách y tế. Tên, số điện thoại không vào trạng thái, báo cáo hay nhật ký; trạng thái chỉ có số đếm.
- Máy chủ đăng tối đa 2 bài một tuần, sau khi bài nằm trên màn 24 giờ và qua cổng kiểm. Chủ có nút Tạm dừng tự đăng blog và Ẩn bài trên màn Website & SEO.

## 5. Giám sát hệ thống và lỗi app (B249)

Vòng `giam_sat` của máy chủ (`thienkhu/may_chu/giam_sat.py`) tắt sẵn. Khi bật, nó làm ba việc, chỉ bằng GET:

- Mỗi 5 phút đo máy chủ kế toán (`GET /health`), cơ sở dữ liệu của nó, trang quản trị (`/login`) và website (`website_url`). `/health` trả 503 kèm `Database unavailable` nghĩa là máy chủ chạy mà cơ sở dữ liệu không trả lời. Một mục hỏng 3 lần đo liền thì báo một tin qua kênh thông báo. Chạy lại thì báo thêm một tin. Máy chủ chưa tự sửa gì vì chưa có khoá Render.
- Mỗi 10 phút đọc `GET /api/v1/hub/accounting/app-errors?since=<nửa đêm, giờ UTC>` bằng khoá đọc ở mục 2. Bên kế toán gom báo lỗi app từ AuditLog `SUPPORT_REPORT`. Lỗi màn tự gửi được gom theo màn và dòng lỗi; link, số, chữ trong ngoặc đã bị che. Báo người dùng tự viết chỉ được đếm theo loại. Mỗi nhóm có `id`, `kind`, `screen`, `error`, `reports`, `users`, `first`, `last`, `versions`; máy chủ bỏ mọi trường khác.
- Máy chủ ghi sổ ngày `Nhat-ky\loi-app\<yyyy-mm-dd>.md`. Ba trường hợp thành một dòng `CAN SUA LOI APP <mô tả>` trong sổ bước (`so_buoc_tep`): lỗi màn chưa gặp trong 7 ngày, lỗi có từ 3 người gặp, báo lỗi người dùng đầu tiên trong ngày. Máy chủ không tự sửa, không tự phát hành.
- 07:30 (`gio_ban_tin`) gửi một dòng: hệ thống ổn hay đang hỏng, sự cố đã qua, số lỗi app cần sửa mới. Máy chủ bật sau 10:30 thì bỏ bản tin ngày đó.

Bật: thêm `"giam_sat_he_thong": "1"` vào `cau-hinh.json`, thêm `"so_buoc_tep": "<đường dẫn sổ bước>"` nếu muốn giao việc ra sổ bước, rồi khởi động lại máy chủ. Tắt: bỏ khoá hay đặt `"0"`, rồi khởi động lại. Trạng thái của vòng nằm ở `Nhat-ky\giam-sat.json`.

## Cấu hình

Trong `C:\Kho\_DAU-NAO\cau-hinh.json` trên máy host (file không bí mật, nằm ngoài git):

```json
{
  "ke_toan_web": "https://<trang quản trị>",
  "ke_toan_api": "https://<máy chủ kế toán>"
}
```

| Khoá | Ý nghĩa | Mặc định |
|---|---|---|
| `ke_toan_web` | Địa chỉ trang quản trị. Chỉ nhận `https://` | trống: chưa nối |
| `ke_toan_api` | Địa chỉ máy chủ kế toán. Chỉ nhận `https://` | trống |
| `ke_toan_trang` | Đường dẫn mở ra khi bấm Mở Kế toán | `/accounting` |
| `ke_toan_nhip` | Số giây giữa hai lần hỏi thăm, từ 120 tới 3600 | 300 |
| `giam_sat_he_thong` | Bật vòng giám sát B249 (`1`) | `0`: tắt |
| `so_buoc_tep` | Sổ bước nhận dòng `CAN SUA LOI APP` | trống: chỉ ghi sổ lỗi ngày |
| `gio_ban_tin` | Giờ gửi bản tin sáng | `07:30` |

Sửa cấu hình xong thì khởi động lại máy chủ (tắt tiến trình, lính canh dựng lại trong một phút).

## Trung tâm không làm gì

- Không đăng nhập vào hệ thống kế toán thay ai, không giữ mật khẩu hay phiên đăng nhập của ai.
- Không ghi, sửa, duyệt, chi hay xoá gì bên kế toán. Chỉ tạo, sửa, ẩn hay hiện bài blog qua cổng ở mục 4.
- Không kéo số tiền, sổ cái, công nợ chi tiết hay bảng lương về kho.
- Không đọc chữ người dùng viết trong báo lỗi, tên hay mã người gặp lỗi. Mục 5 chỉ có số đếm.
- Khung chat của Toà Điều hành không gọi được hệ thống kế toán: nó chỉ có quyền đọc file trong kho.

Muốn thêm thứ gì vào danh sách đọc được (ví dụ tổng thu chi trong ngày) thì thêm vào hợp đồng ở mục 2 trước, ở cả hai bên, rồi mới viết mã.
