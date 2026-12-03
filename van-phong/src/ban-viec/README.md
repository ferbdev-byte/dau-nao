# Trang Bàn Việc (B45)

Trang của Bàn Việc trên máy nhân viên, viết cho người ít dùng máy tính. Viết trên nền app Host mới: dùng chung `css/dna.css`, `host-moi/vo.css` (vỏ, thẻ, nút), `host-moi/ban-do/ban-do.css` (nền lưới, nút tròn, tia, thẻ bên), `host-moi/ui.js` (`HM.ui`, `HM.dat`, `HM.icon`, `HM.esc`) và `host-moi/chuyen-dong.js` (`HM.cd`: bộ vẽ và chuyển động của bản đồ, một bản cho cả hai trang). `build.py` (hàm `build_b24`) ghép thành `van-phong/ban-viec.html`; `tram/giao_dien.py` phục vụ trang này.

## Thứ tự ghép

- **CSS:** `../css/dna.css`, `../host-moi/vo.css`, `../host-moi/ban-do/ban-do.css`, `vo.css`, `man/*.css` (xếp theo tên).
- **Thân trang:** `vo.html`.
- **JS:** `../host-moi/ui.js`, `../host-moi/chuyen-dong.js`, `api.js`, `vo.js`, `man/*.js` (xếp theo tên), cuối cùng `HM.chay()`. Mỗi tệp nằm trong một khối `{ }` riêng; chỉ thứ gắn vào `HM` mới dùng chung.

## Luật giao diện

- Trang chính (`man/chinh.js`) là bản đồ của bàn, vẽ bằng đúng bộ vẽ bản đồ của app Host (`HM.cd.svgNut`, `gan`, `tho`, `veHat`, `ban`): lõi mang tên người dùng ở giữa, ba nút tròn lớn (Bỏ file vào Drive, Tìm tài liệu, Việc của tôi), nút nhỏ Công ty ở trên, mỗi nút lớn có thẻ bên viền trái màu nhóm. Bấm nút tròn, nhãn hay thẻ đều làm cùng một việc. Không thêm nút tròn thứ tư, không thêm chip hay số thống kê; ngoại lệ duy nhất (B52, chủ giao): trong thẻ Tìm tài liệu có hàng nút chọn loại giấy tờ lấy từ bảng tên chuẩn, ô đối tác và hai ô tháng, chỉ hiện khi bảng đã về máy.
- Một trang chính, không thanh bên, không bảng lệnh, không phím tắt phải nhớ. Mọi màn khác mở phủ lên, có nút "Về trang chính" (Esc cũng về).
- Câu chữ, nút, ô nhập từ 16 px; chỗ bấm cao từ 44 px; mỗi khối nhiều nhất một nút chính (`hm-nut-chinh`). Nhãn IN HOA giãn chữ (`dna-nhan`, nhãn dưới nút tròn) là trang trí, được 13-14 px.
- Nút viền mảnh, sáng theo màu nhóm (`--mau`); không có nút trắng đặc.
- Lời thường: không "máy chủ", "hồ sơ", "bàn", "đồng bộ", không đường dẫn ổ đĩa, không tên model. Gọi người dùng là "bạn", xưng "em" khi nhờ.
- Máy chủ chỉ lấy file người dùng tự bỏ vào thư mục Drive của họ. B50 (chủ chốt 04/12/2026): thẻ Bỏ file vào Drive ở trang chính có nút "Chọn file" và nhận kéo thả; file người dùng tự chọn đi thẳng vào thư mục Drive của chính họ trên máy này qua `HM.api.up` (cổng `/api/up-drive`), Google Drive tự đẩy lên. Trang không tự chọn file thay ai và không có đường nào khác đưa giấy tờ đi. Thẻ bày đúng chặng thật: "Đang đưa lên Drive" (thanh tiến trình, chốt sáng chạy từ lõi ra vòng Drive), "✓ Đã lên Drive" (vòng sáng xanh) khi Bàn Việc trên máy kể ở `tram.up_drive`, hay câu lỗi; máy chưa có cổng thì báo lỗi và chỉ nút "Mở Drive của tôi", không giả lập thành công. Chỗ nhận tệp thứ hai của trang: màn Kỹ năng nhận một thư mục kỹ năng (chỉ tệp chữ `.md`, `.txt`, `.csv`, phải có `SKILL.md`) để Bàn Việc trên máy rà.
- Chuyển động theo đúng nhịp app Host (hạt bay, nút thở, chấm chạy trên tia, hạt chạy giữa lõi và nút khi gửi hay nhận), mặc định bật kể cả khi Windows bật "bớt chuyển động" (người điều hành chọn, như app Host). Người dùng tắt bằng mục "Tắt hiệu ứng chuyển động" trong nút Thêm (khoá `hm-hieu-ung` trong localStorage, lớp `.tinh` trên `#bv`). Vòng vẽ chỉ có một `requestAnimationFrame`, dừng khi cửa sổ ẩn, khi một màn phủ đang mở và khi đã tắt hiệu ứng.
- Chỉ bày số thật từ `/api/state`; thiếu thì ghi "chưa có".
- Chỉ dùng token `--dna-*`. Chữ phụ dùng `--dna-chu2` (không dùng `--dna-mo` cho chữ: thiếu tương phản).

## Hợp đồng một màn (`man/<ten>.js`)

```js
HM.dangKy({
  ten: 'may-nay',              // mã màn: a-z, 0-9, gạch ngang; địa chỉ #/man/may-nay[/<tham>]
  nhan: 'Máy này',            // tên trên đầu màn và trong nút Thêm
  them: true,                  // có mục trong nút Thêm
  thu: 20,                     // thứ tự trong nút Thêm (nhỏ đứng trước; không khai là 60)
  duoc: t => true,             // không bắt buộc: bàn này có được thấy mục đó không (t là /api/state .tram)
  mount(goc, api, dh, tham) {  // goc: khung mới của riêng lần mở này
    this.bo = api.nghe(s => HM.dat(goc, ve(s)));   // vẽ lại mỗi lần có trạng thái; HM.dat chỉ ghi khi chuỗi đổi
    HM.bam(goc, { 'cap-nhat': b => HM.lam(b, 'cap-nhat', {}, 'Đang cập nhật.') });   // nút mang data-lam
  },
  unmount() { this.bo && this.bo(); }
});
```

- Màn chặn (cập nhật `uu` 1, khoá 2, chuẩn bị máy 3): khai `chan(t)` và `uu`; khi `chan(t)` đúng thì màn đó thay trang chính, mọi màn khác đóng, ô Hỏi trợ lý và nút Thêm ẩn. Màn Chuẩn bị máy (`man/cai-dat.js`) chỉ chặn khi Bàn Việc trên máy có báo tình trạng Drive hay trợ lý và tình trạng đó chưa đủ; nó chỉ vẽ lại câu chữ Bàn Việc trên máy soạn, không có nút bỏ qua. Màn này vẽ cùng kiểu bản đồ với trang chính: lõi là bàn của bạn, mỗi bước một vòng tròn (vàng nháy khi chưa xong, xanh có dấu ✓ khi xong, kèm một loạt hạt chạy về lõi), mỗi dòng kiểm của bước là một tia.
- Trang chính khai thêm `goc: true`, `dung()` và `tiep()` (vỏ gọi khi một màn phủ mở hay đóng để dừng, chạy lại vòng vẽ).
- **`api`** (`api.js`) là chỗ duy nhất gọi Bàn Việc trên máy. Màn không tự gọi `fetch`.
  - `api.trang()`, `api.ban()` (phần `.tram`), `api.nghe(f)`, `api.mat()`.
  - `api.lam(cong, than)`: POST tới một cổng kể trong `CONG`; trả `{ok...}` hay `{loi}`, không ném lỗi.
  - `api.doc(cong, ma)`: GET một cổng kể trong `DOC`; trả JSON hay `null`.
  - `api.up(tep, tien)`: POST `/api/up-drive`, thân là chính file người dùng chọn (trang không biết đường dẫn trên máy), tên ở header `X-Ten` (đã `encodeURIComponent`); `tien(p)` nhận phần đã gửi 0..1. Máy trả, luôn mã 200, `{ok, ma, ten, tt: 'dang'|'xong'}` hay `{loi}` (`ma`: mã riêng của lượt này do máy cấp, luôn là chuỗi, cùng một chuỗi ở cả hai nơi; `ten`: tên đã lưu, có thể thêm "(2)"); mã khác 200 hay thân không đọc được thì trang coi là chưa đưa được. Phía máy (B49-2, `tram/giao_dien.py` `_up_drive`): chỉ chép vào ngăn làm việc của thư mục bàn trên Drive mà màn Chuẩn bị máy đã nhận ra (`lo_drive.thu_muc_lam`, đúng tài khoản `bls.`), không tạo thư mục, ghi tệp tạm cạnh đích rồi đổi tên, trùng tên thì thêm "(2)", tên bị làm sạch (bỏ đường dẫn, ký tự Windows cấm, tên thiết bị như CON thì từ chối), tối đa 300 MB. Drive for desktop không báo đã đẩy xong nên máy trả `tt: 'xong'` ngay khi file đã nằm đủ trong thư mục Drive trên máy; `dang` để dành cho khi có tín hiệu thật. Sau đó máy kể ở `/api/state` `tram.up_drive: [{ma, ten, tt: 'dang'|'xong'|'loi', cau}]`; trang khớp theo `ma` (không theo tên; máy nhận mà không cấp `ma` thì trang nói chưa rõ), còn file chờ thì chưa báo xong, đang gửi một loạt file thì không nhận loạt khác, chờ quá 5 phút thì nói chưa rõ và chỉ nút "Mở Drive của tôi".
- **Vỏ** (`vo.js`): `HM.lam(nut, cong, than, loiXong)` (khoá nút, báo lỗi bằng lời thường), `HM.bam(goc, viec)`, `HM.bao(chu, loi)`, `HM.hoi(cau, dongY, thoi)` (hộp hỏi lại, trả Promise; `thoi` là chữ của nút từ chối, mặc định "Thôi"), `HM.loiDoc`, `HM.tenGoi`, `HM.nho`, `HM.dh.mo(ten, tham)`.
- **Đọc trạng thái** (`man/_chung.js`): `HM.bv.viec(t)`, `HM.bv.tep(t)`, `HM.bv.canLam(t, n)`, `HM.bv.tenViec(x)`, `HM.bv.kd(s)` (bỏ dấu), `HM.bv.khop(q, ten)` (tìm không dấu). **Tên chuẩn `Loai_DoiTac_Ngay` (B52)**: bảng mã loại do máy chủ phát, Bàn Việc trên máy kể ở `/api/state` `tram.ten_chuan: {loai: [{ma, ten, vi_du}], doi_tac, ngay}` (chưa về thì `null`: trang ẩn phần chọn nhanh, màn Trợ giúp nói bảng chưa về, không bày bảng bịa). `HM.bv.tc(t)` đọc bảng; `HM.bv.tach(ten)` tách một tên file thành `{loai, doi, ngay, duoi}` hay `null`; `HM.bv.tenMau(p)` trả HTML tô ba phần (hàm duy nhất ở đây dựng HTML, mọi phần đã qua `HM.esc`); `HM.bv.tim(ds, {q, loai, doi, tu, den}, dm)` lọc và xếp (tên chuẩn trước, mới trước); `HM.bv.goiYTen(ten, dm, ngay)` đoán tên chuẩn cho một file sắp bỏ vào Drive, không đoán được thì trả chuỗi rỗng. Trang chỉ đổi tên khi người dùng bấm "Dùng tên này": bọc file trong `new File` với tên mới rồi gửi qua `HM.api.up` như thường, máy không có cổng đổi tên. **Cảnh bản đồ** cũng ở đó: `HM.bv.canh(goc, D, {W,H,CX,CY}, nghi)` trả `{chay(), huy()}`, là vòng vẽ duy nhất của trang (thở và đám hạt 30 lần mỗi giây; đứng yên khi trang ẩn, khi đã tắt hiệu ứng hay khi `nghi()` đúng); `HM.bv.datNhan(goc, {W,H}, vt)` đặt các nhãn chữ theo toạ độ của hình. Trang chính và màn Chuẩn bị máy cùng dùng; màn khác muốn có bản đồ thì gọi hai hàm này, không mở vòng vẽ riêng. `HM.bv.cai` (`man/cai-dat.js`): hai khối Drive và trợ lý, dùng lại ở màn Máy này.
- **Dựng HTML:** chuỗi đã thoát bằng `HM.esc` (tên file, tên người là dữ liệu, không bao giờ thành mã), ghi bằng `HM.dat`. Ô nhập đang gõ không nằm trong vùng ghi lại: dựng khung một lần lúc mount, chỉ `HM.dat` các vùng đổi.
- **Lớp có sẵn** (`vo.css`): `dna-the` (thẻ), `dna-the bd-pb` kèm `style="--mau:…"` (thẻ bên viền trái màu nhóm, đầu thẻ `bd-pb-dau` có chấm và nhãn `dna-nhan`), `bv-t` (tiêu đề thẻ), `bv-phu` (chữ phụ), `bv-ds` (danh sách "một câu, một nút": `<li><span>câu<small>phụ</small></span><button class="dna-nut">`), `bv-o` (ô nhập), `bv-nhan` (nhãn ô nhập), `bv-hang` (hàng nút), `bv-cot` (cột các thẻ), `bv-lien` (liên kết chữ), `dna-nut`, `hm-nut-chinh`, `dna-chip`, `bv-tot` / `bv-canh` / `bv-loi` (màu chữ trạng thái).
- **Kiểu riêng của màn:** `man/<ten>.css`, mọi luật dưới lớp gốc `.m-<ten>`.
