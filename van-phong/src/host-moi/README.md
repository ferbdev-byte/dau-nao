# App Host mới (B38-3)

Ứng dụng mới của trang máy chủ, viết từ đầu, không dùng DOM, id, lớp hay CSS của `than.html` cũ. `build.py` ghép thư mục này thành `van-phong/host-moi.html`, máy chủ phục vụ ở `/host-moi`. Khi app đủ bảng kê B38-0 thì `index.html` sẽ là app này, và mã cũ bị xoá hẳn.

## Thứ tự ghép (`build.py`, hàm `build_host_moi`)

- **CSS:**
  1. `../css/dna.css`
  2. `vo.css`
  3. `ban-do/*.css`
  4. `man/*.css`, xếp theo tên
- **Thân trang:** `vo.html`
- **JS:**
  1. `ui.js`
  2. `chuyen-dong.js` (`HM.cd`: đám hạt, nút tròn có tia, nhịp thở, chấm chạy, gợn, hạt bắn giữa tâm và nút, số đếm. Bản đồ ở đây và trang chính của Bàn Việc, `../ban-viec/man/chinh.js`, cùng dùng; sửa ở đây là đổi cả hai trang)
  3. `api.js`
  4. `vo.js`
  5. `ban-do/*.js`
  6. `man/*.js`, xếp theo tên
  7. Cuối cùng `HM.chay()`

Mỗi tệp JS được bọc trong một khối `{ }` riêng, nên hằng của tệp này không đụng tệp khác. Chỉ những gì gắn vào `HM` mới dùng chung được.

## Hợp đồng một màn (`man/<ten>.js`)

```js
HM.dangKy({
  ten: 'giao-viec',            // mã màn: a-z, 0-9, gạch ngang; địa chỉ #/man/giao-viec
  nhan: 'Giao việc',           // tên hiện trên khung và trong bảng lệnh
  nhom: 'Điều hành',           // lớp bản đồ: Đầu vào, Đầu não, Phòng ban, Kho tri thức, Điều hành
  tu: 'giao viec moi',         // từ khoá thêm cho bảng lệnh (không bắt buộc)
  mount(goc, api, dh, tham) {  // goc: phần tử khung; tham: chuỗi sau #/man/<ten>/ (rỗng nếu không có)
    this.bo = api.nghe(s => HM.dat(goc, ve(s)));   // vẽ lại mỗi lần máy chủ trả lời; HM.dat chỉ ghi khi chuỗi đổi
  },
  unmount() { this.bo && this.bo(); },             // bỏ nghe, gỡ sự kiện gắn ngoài goc
  lenh(s, api, dh) { return [{ nhan: 'Giao việc mới', phu: 'Điều hành', chay: () => dh.mo('giao-viec', 'moi') }]; }   // không bắt buộc
});
```

- **`api`** (`api.js`) là chỗ duy nhất được gọi máy chủ. Màn không tự gọi `fetch`.
  - `api.trang()`: trạng thái `/api/state` mới nhất.
  - `api.suKien()`: các sự kiện đã gom từ lúc mở trang.
  - `api.nghe(f)`: đăng ký hàm vẽ lại, trả về hàm bỏ nghe.
  - `api.lam({do: ...})`: gửi lệnh tới `/api/act`, trả `{msg}` hay `{error}` và không ném lỗi.
  - `api.mat()`: cho biết đang mất kết nối hay không.
  - `api.taiKyNang({ten, files})`: tải kỹ năng chung lên `/api/skill` (chỉ file chữ), trả `{msg}` hay `{error}` như `lam`. Thân `{phong, lenh, files}` thì gửi thư mục người điều hành chọn tới một lệnh phòng khai kiểu `thu-muc` (màn Phòng ban dùng, ví dụ nạp cả bộ kỹ năng vào hàng chờ duyệt).
  - `api.ngheTram(f)`: nghe sự kiện trạm tương tác `{loai: 'tram-gui'|'host-gui', ban, viec, nhan, luc}` từ dòng `GET /api/su-kien-tram` (SSE); trả hàm bỏ nghe. Bản đồ dùng nó để nút của nhóm có bàn đó lóe sáng, hạt chạy về đầu não (trạm gửi) hay ra nút (máy chủ gửi) và một dòng chữ ngắn nổi lên rồi mờ. Sự kiện là dữ liệu từ ngoài: sai khuôn thì bỏ, chữ ghi bằng `textContent`. Máy chủ chưa có cổng này thì không có gì xảy ra. `api.baoTram(e)` đưa một sự kiện vào cùng đường đó (bản mô phỏng dùng).
  - `api.sucKhoe()`: GET `/api/suc-khoe` (B85, màn Sức khoẻ máy chủ), trả JSON hay `{error}`, không ném lỗi; bản mô phỏng không gửi.
  - `api.goi(url, body)`: POST tới `/api/ask` (hỏi đáp) hay `/api/tai-lieu` (AI tài liệu), trả JSON hay `{error}`, không ném lỗi. Cổng khác bị từ chối ngay ở trang.
- **`dh`:**
  - `dh.mo(ten, tham)`: mở một màn khác.
  - `dh.ve()`: về bản đồ.
  - `dh.hien()`: tên màn đang mở.
- **`HM.ui`** (`ui.js`): các hàm dựng HTML đã thoát ký tự.
  - `the`, `so`, `chip`, `nut`, `bang`, `nhatKy`, `o`, `rong`, `nhan`.
  - Thêm `HM.icon(ten)`, `HM.esc`, `HM.ngan`, `HM.gio`, `HM.truoc`, `HM.dai`, `HM.mau(i)` (màu phòng thứ i).
- **Lỗi:** lỗi khi mount hay khi vẽ thì vỏ bắt, hiện trong dải đỏ `#hm-loi`, các màn khác vẫn chạy. Muốn tự báo thì gọi `HM.baoLoi(e, 'tên màn')`. Không bao giờ quay về giao diện cũ.
- **Esc:** về bản đồ. Ctrl K hoặc `/` mở bảng lệnh; màn nào đăng ký cũng tự có mặt trong đó.
- **Kiểu riêng của màn:** đặt trong `man/<ten>.css`, mọi luật nằm dưới lớp gốc của màn (ví dụ `.m-giao-viec`). Chỉ dùng token `--dna-*`.
- **Dữ liệu:** chỉ bày số thật lấy từ `/api/state`, thiếu thì ghi "chưa có". Chữ cho người đọc viết tiếng Việt, lời thường. Không viết cứng tên công ty hay tên phòng ban; tên công ty lấy từ `org`.

## Mã màn đã chia

| Nhóm | Mã màn |
|---|---|
| Vỏ và bản đồ (c4e12571) | `ban-do` (màn gốc), `ban-tin` (bản tin 7 giờ) |
| A (8c6114f0) | `giao-viec`, `can-de-y` (chuông trên thanh trên mở màn này), `tai-lieu` (kèm sổ lấy), `ai-tai-lieu` |
| B (b171982b) | `tong-quan`, `bao-cao`, `an-giang`, `ke-toan` |
| C (da68a377) | `phong-ban` (tham số: mã phòng), `ban-lam-viec` (tham số: tên bàn), `quan-ly`, `dinh-ky`, `nhat-ky` |
| D (B38-3D) | `may-chu` (ô Máy chủ của dải Đầu vào: Claude, sao lưu và Drive, tín hiệu sống, mã máy chủ, đồng bộ, kho, thông báo), `mo-phong` |
| B94 | `website-seo` (Website & SEO: Search Console chưa nối kèm ba bước, bài blog nháp với Duyệt đăng, Chép bài, Nhờ viết lại, Bỏ; bộ từ khoá khu vực; việc ngoài website. Dữ liệu qua lệnh `seo_xem` của phòng website; mở từ bảng lệnh) |
| B95 | `truyen-thong` (Truyền thông Facebook, trong khu Website & SEO: bài page máy chủ tự soạn và tự đăng đúng giờ sau cổng kiểm, xem trước như trên Facebook, Nhờ viết lại, Tạo ảnh khác, Bỏ, Gỡ bài; nút Tạm dừng tự đăng; bình luận soạn sẵn chờ người bấm Gửi; Khách hỏi; số liệu tuần và giờ vàng; nguồn ảnh; chép bài, mở nhóm, tải ảnh. Dữ liệu qua lệnh `fb_xem`, ảnh qua `fb_anh` của phòng website; lối vào ở hàng màn khác của bản đồ và nút trên đầu màn Website & SEO) |
| B96 | `nhom-facebook` (Nhóm Facebook, trong khu Website & SEO: duyệt bài chờ của nhóm qua Chrome riêng trên máy host; bài chờ kèm ảnh chụp, đề xuất Duyệt / Từ chối / Để người xem, lý do, độ chắc; Làm theo đề xuất hay bấm từng bài; chế độ đề xuất và tự động; Tạm dừng; nhật ký bài đã xử lý. Dữ liệu qua lệnh `nh_xem`, ảnh qua `nh_anh` của phòng website; lối vào ở hàng màn khác của bản đồ và nút trên đầu màn Truyền thông Facebook) |
| B98 | không thêm màn: `website-seo` có thẻ Search Console nối thật (nút Nối Search Console qua lệnh `gsc_noi`, Lấy số liệu ngay `gsc_keo`, bảng vị trí 7/28 ngày theo bộ từ khoá và theo trang, lý do và lối mở đúng trang Cloud Console khi chưa nối được) và thẻ Hồ sơ Google (thông tin soạn sẵn từ JSON-LD của trang chủ, mỗi mục một nút Chép, nút Đã có hồ sơ Google qua `gbp_co`) |
| B99 | không thêm màn: `website-seo` có thẻ SEO hằng ngày (lệnh `seo_ngay` của phòng website: báo cáo tuần từ `seo-tuan.json`, việc máy chủ đã làm kèm số đo trước và sau 7 ngày, việc chủ cần làm, bản đồ từ khoá mỗi cụm một trang đích, gợi ý chữ cho video Reel có nút Chép) |
| B100 | `khach-y-te` (Khách y tế, trong khu Website & SEO: danh sách cơ sở y tế trong tỉnh để chào hợp đồng thu gom chất thải y tế; khách gửi form Nhận báo giá trên website tự vào đầu danh sách với trạng thái Mới, khách tự liên hệ; lọc theo trạng thái, tìm, đổi trạng thái; Tìm thêm cơ sở một đợt tối đa 50 mỗi ngày; thêm tay kèm đường dẫn nguồn; Mẫu tin chỉ để chép, không gửi. Dữ liệu qua lệnh `ky_xem` của phòng website; lối vào ở hàng màn khác của bản đồ và nút trên đầu màn Website & SEO) |
| B102 | `khach-y-te` đổi theo hướng khách tự tìm đến (chủ 14/12/2026: công ty không có người đi chào khách): bỏ Tìm thêm cơ sở và Mẫu tin; máy chủ lấy khách mỗi 5 phút, Claude soạn sẵn câu trả lời và báo giá khung cho từng khách (số tiền chỉ khi khớp khoá `bang_gia_y_te` chủ ghi trong `cau-hinh.json`); nút Gửi qua Zalo chép câu trả lời, mở Zalo của khách và ghi Đã liên hệ. Chủ chốt 14/12/2026: bỏ cả ô thêm cơ sở (không nạp danh sách cơ sở), màn chỉ có khách tự liên hệ, không có nút liên hệ cơ sở nào |
| B105 | không thêm màn: `website-seo` có thẻ Khách hỏi hôm nay (bình luận hỏi giá và form Nhận báo giá từ 0 giờ, kết quả lượt kiểm câu trả lời đã gửi, lời dặn chỉnh mẫu bỏ được qua `hd_bo_dan`, Kiểm câu trả lời ngay qua `hd_kiem`) và thẻ Hồ sơ Facebook (rà từng mục của hồ sơ page, chữ đề xuất có nút Chép, nhật ký sửa trước và sau, việc chủ cần bấm, Sửa hồ sơ page ngay qua `fb_hs_sua`, Hoàn lại qua `fb_hs_hoan`). Dữ liệu đi trong `seo_xem` (khoá `hd`, `fb_hs`) |
| B85 | `suc-khoe` (Sức khoẻ máy chủ: Claude của máy chủ, máy host, mạng, hệ thống; lối vào ở hàng màn khác của bản đồ, ô Claude đỏ khi Claude máy chủ hỏng liền) |
| B87 | `nhat-ky-nhan` (ai đẩy gì lên trong ngày: tài liệu kéo từ Drive, kỹ năng các bàn gửi; máy chủ chia trang qua lệnh `nkn_xem`, xuất CSV `nkn_csv`; lối vào: ô Nhật ký nhận ở dải đầu vào của bản đồ) |
| B89 | không thêm màn: `man/nhan.js` hỏi `nkn_xem` 30 giây một lần (90 giây khi trang ẩn, bản mô phỏng không hỏi), giữ số hôm nay ở `HM.nhanHomNay`, điền nút Nhật ký nhận ở thanh trên (cạnh chuông: số tệp, kỹ năng, chờ duyệt, lỗi; chấm vàng khi có mục chờ duyệt, đỏ khi có lỗi). Bản đồ đọc `HM.nhanHomNay` để vẽ thẻ Hôm nay nhận đầu cột trái (`bdNhan`). Kiểu của nút và thẻ nằm trong `man/nhan.css`, không ở `vo.css` hay `ban-do.css` vì trang Bàn Việc ghép lại hai tệp đó |

## Bản mô phỏng

Mở `/host-moi?mo-phong=1` (hay `/#mo-phong` khi app này thành trang chính). `man/mo-phong.js` đặt `HM.moPhong`; khi bật, `api.js` lấy trạng thái từ `HM.moPhong.trang()` theo khuôn `/api/state`, còn `api.lam` trả lời bằng `HM.moPhong.lam()`; sự kiện trạm tương tác thì bản mô phỏng tự sinh (ghi rõ "(mô phỏng)") qua `api.baoTram`, không mở dòng sự kiện tới máy chủ. Không lệnh nào tới máy chủ, dải "Bản mô phỏng" luôn hiện dưới thanh trên. Cổng gọi máy chủ nào thêm vào `api.js` sau này cũng phải chặn khi `HM.moPhong.bat`.

Bản đồ mở các màn này theo đúng mã trên. Ví dụ: bấm một bàn thì mở `#/man/ban-lam-viec/<tên bàn>`, bấm một phòng thì mở `#/man/phong-ban/<mã>`.
| B106 | `hom-nay` (Hôm nay, nhóm Điều hành): mở app không có địa chỉ màn là vào thẳng màn này, bản đồ vẫn ở nút về. Các việc chủ cần bấm thuộc năm nhóm (Khách mới hỏi, Chờ duyệt, Sắp đăng, Lỗi cần xử lý, Việc văn phòng tới hạn), xếp thành một danh sách: khách đang chờ lên đầu, chờ lâu hơn xếp trước (phòng khai `luc` lúc bắt đầu chờ), rồi lỗi, chờ duyệt, tới hạn, sắp đăng; việc đầu có nhãn Làm trước. Mỗi việc đúng một nút, không nút nào tự gửi gì cho khách: chạy lệnh phòng tự khai hay mở màn xử lý. Nguồn: `hom_nay` trong `/api/state` (mỗi phòng khai qua `Phong.hom_nay`, máy chủ lọc qua `phong.dieu_hom_nay`, chỉ số đếm và giờ), mục Cần để ý (bỏ ghi nhận và mục trùng) và lịch định kỳ chạy trong hôm nay. Việc xong thì máy chủ không trả nữa, màn tự bỏ ở lượt trạng thái kế |
| B107 | `hop-thu-khach` (Hộp thư khách, trong khu Website & SEO): một chỗ cho bình luận page, form báo giá trên web và bài đã duyệt trong nhóm Facebook của công ty. Danh sách xếp hạng: khách hỏi chưa được trả lời lên đầu, chờ lâu nhất trước, kèm số phút đã chờ; câu trả lời soạn sẵn (bình luận, form báo giá) mở ra ngay trong dòng với nút Chép, máy không tự gửi. Mỗi khách một trạng thái (Mới, Đã trả lời, Đã báo giá, Đã chốt, Không chốt) đổi bằng ô chọn qua `ht_tt`; khách form báo giá đổi thì ghi luôn sang Khách y tế. Cột Trả lời sau đo từ lúc khách hỏi tới lần trả lời đầu; thẻ Tổng quan có thời gian trả lời trung bình 30 ngày và số khách hỏi chờ quá 1 giờ. Nút Trả lời mở màn Truyền thông hay Khách y tế, Mở nhóm mở nhóm Facebook. Tin nhắn Messenger chưa vào được (thiếu quyền đọc tin nhắn page), màn ghi rõ. Dữ liệu qua `ht_xem`; lối vào ở hàng màn khác của bản đồ và nút trên đầu màn Website & SEO |
