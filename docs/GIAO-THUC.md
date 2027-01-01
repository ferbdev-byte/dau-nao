# Giao thức hộp thư, phiên bản 1

Đặc tả cách trung tâm và các Tác nhân (Claude trên máy từng người) trao đổi Việc và trạng thái. Hai bên không gọi nhau qua mạng; chúng đọc và ghi file trong một thư mục được Syncthing đồng bộ.

> **B43 (12/2026, chưa phát hành tới khi có kênh mới).** Bỏ Syncthing. Hộp thư `_hop-thu` giữ nguyên dạng file và nghĩa, nhưng chỉ còn chở tin nhắn JSON của hệ thống (mật khẩu, cập nhật, góp ý, việc, trạng thái). Các mục chở file người dùng ngừng dùng: `Gui-len` và biên nhận gửi (bản 59), lấy lại file đã xoá (mục 16), thư mục được chia sẻ (mục 17), sổ sách `Ke-toan` về máy chủ (mục 12). Bàn Việc trả lời các đường đó bằng "Hệ thống không tự lấy file của bạn" kèm nút Mở Drive; máy chủ chỉ lấy file người dùng từ bản kéo Drive. Đường đưa hộp thư giữa hai máy thay bằng kênh LAN (B44).
>
> **B49 (12/2026).** Syncthing trở lại làm đường dự phòng mọi mạng, chỉ chở tin nhắn: hai phía đặt cùng `.stignore` danh sách trắng ở gốc thư mục bàn (chỉ `.json`, `.md` trong `_hop-thu`). Dạng và nghĩa các tệp hộp thư không đổi; tệp khác trong `_hop-thu` không được chở, Bàn Việc báo "Bỏ file vào Drive". Ngoại lệ duy nhất (sửa gấp 04/12/2026): gói cập nhật máy chủ đặt `_hop-thu\cap-nhat\Tram.exe` (dòng `!/_hop-thu/cap-nhat/Tram.exe`; phiếu `phien-ban.json` đã khớp `.json`).

Bên phía nhân viên có hai cách làm đúng giao thức này. Cách chính là Bàn Việc (`tram/tram.py`): một chương trình nhỏ tự làm các bước nhận, báo, trả, và chỉ nhờ Claude làm phần việc. Cách thứ hai là người dùng mở Claude và bảo nó làm theo các bước trong `C:\Kho\Chung\Claude\CLAUDE.md`. Tài liệu này là bản gốc; có gì lệch thì bản này đúng.

## 1. Bố cục

Mỗi Người có một hộp thư trong thư mục đã đồng bộ của mình:

```
<thư mục của Người>\_hop-thu\
    viec-moi\                  Việc chờ nhận
    dang-lam\<tên-tác-nhân>\   Việc đang làm, mỗi Tác nhân một thư mục
    viec-xong\                 Việc đã xong (được phép nằm trong viec-xong\<tên-tác-nhân>\)
    trang-thai\<tên>.json      Nhịp tim của từng Tác nhân
    ban-chu\                   Bản chữ của file Word và Excel, do Bàn Việc chép ra để Claude đọc; trung tâm bỏ qua
    da-xuat.json               Sổ các bản Word và Excel Bàn Việc đã dựng, kèm mã băm, để dựng lại thì thay bản chưa ai sửa; trung tâm bỏ qua
    ky-nang\                   Bản chép kỹ năng chung của công ty, do Bàn Việc chép ra để Claude đọc; trung tâm bỏ qua
    tai-khoan\<số>.json        Tài khoản Bàn Việc của bàn này và mã băm mật khẩu tạm, do trung tâm ghi (mục 11)
    mat-khau\<số>.json         Tên và mã băm mật khẩu người dùng tự đặt lần đầu đăng nhập, do Bàn Việc ghi (mục 11)
    da-xoa\<mã>.json           File đã xoá mà máy chủ còn giữ bản cũ, do trung tâm ghi (mục 16)
    lay-lai\<mã>.json          Phiếu xin lấy lại file đã xoá, do Bàn Việc ghi (mục 16)
    lay-lai-tra\<mã>.json      Câu trả lời cho phiếu xin lấy lại, do trung tâm ghi (mục 16)
    gui-len\<mã>.json          Phiếu gửi một file vào Gui-len (mã giao dịch, mã băm), do Bàn Việc ghi (mục 16, bản 59)
    bien-nhan\<mã>.json        Biên nhận của máy chủ cho từng giao dịch gửi, do trung tâm ghi (mục 16, bản 59)
    rut-lai\<mã>.json          Phiếu rút lại file gửi nhầm, do Bàn Việc ghi (mục 16)
    rut-lai-tra\<mã>.json      Câu trả lời cho phiếu rút lại, do trung tâm ghi (mục 16)
    ban-nay.json               Phần riêng của bàn này trong bản trạng thái (thư mục, máy, trợ lý của chính bàn), do trung tâm ghi (mục 14, bản 59)
    drive-chung\<mã>.json      Các mục Google Drive được chia sẻ cho người này, do Bàn Việc ghi (mục 17)
    drive-chung-tra\<mã>.json  Mục nào bàn này kéo về, mục nào bàn khác đã giữ, do trung tâm ghi (mục 17)
    thu-muc-chung\<mã>.json    Danh mục file của các mục được chia sẻ mà bàn này được xem, do trung tâm ghi (mục 17)
    xin-chung\<mã>.json        Phiếu xin một file trong danh mục đó, do Bàn Việc ghi (mục 17)
    xin-chung-tra\<mã>.json    Câu trả lời, do trung tâm ghi (mục 17)
    an-giang\<mã>.json         Phiếu sửa trạng thái một xã của trang An Giang, do Bàn Việc ghi (mục 19)
    an-giang-tt.json           Trạng thái 105 xã An Giang cho bàn này, do trung tâm ghi (mục 19)
```

| Thư mục | Bên được ghi |
|---|---|
| `viec-moi` | Chỉ trung tâm, và chỉ tạo file mới |
| `tai-khoan` | Chỉ trung tâm, và chỉ tạo file mới |
| `dang-lam`, `viec-xong`, `trang-thai` | Chỉ Tác nhân của Người đó |
| `mat-khau` | Chỉ Bàn Việc của Người đó, và chỉ tạo file mới |
| `da-xoa`, `lay-lai-tra` | Chỉ trung tâm, và chỉ tạo file mới |
| `lay-lai` | Chỉ Bàn Việc của Người đó, và chỉ tạo file mới |
| `drive-chung` | Chỉ Bàn Việc của Người đó, và chỉ tạo file mới |
| `drive-chung-tra`, `thu-muc-chung`, `xin-chung-tra` | Chỉ trung tâm, và chỉ tạo file mới |
| `xin-chung` | Chỉ Bàn Việc của Người đó, và chỉ tạo file mới |
| `gui-len`, `rut-lai` | Chỉ Bàn Việc của Người đó, và chỉ tạo file mới |
| `bien-nhan`, `rut-lai-tra`, `ban-nay.json` | Chỉ trung tâm |

Trung tâm không bao giờ sửa, chuyển hay xoá file Bàn Việc hay Tác nhân ghi trong hộp thư. File của chính trung tâm thì trung tâm được ghi lại: câu trả lời rút lại đổi từ "chờ" sang "đã rút" khi file tới muộn, `ban-nay.json` ghi lại khi đổi.

## 2. Việc

Một Việc là một file `.md`. Tên file là mã việc cộng `.md`. Mã việc có dạng `YYYYMMDD-HHMMSS-xxxx`: thời điểm giao và bốn ký tự băm của nội dung.

```
---
giao-thuc: 1
id: 20261113-093000-a3f1
cho: NhanvienD
tu: trung-tam
luc: 2026-11-13T09:30:00
---
Soạn báo giá cho công ty A trước thứ Sáu.
Dùng mẫu trong Chung\Kien-thuc\Mau-van-ban.
```

| Dòng đầu | Nghĩa | Bắt buộc |
|---|---|---|
| `giao-thuc` | Phiên bản giao thức | Có |
| `id` | Mã việc, trùng tên file | Có |
| `cho` | Người nhận | Có |
| `tu` | Bên giao; hiện luôn là `trung-tam` | Có |
| `luc` | Thời điểm giao, giờ máy host | Có |
| `can` | Vai phải nhận việc này (xem mục 8). Không có dòng này thì Tác nhân không giữ vai, hoặc giữ vai `chung`, nhận | Không |

Phần sau dòng `---` thứ hai là lời giao việc nguyên văn. Dòng đầu tiên có chữ được dùng làm tiêu đề.

Tác nhân **không sửa phần đầu**. Tác nhân chỉ được thêm vào cuối file.

Trung tâm có thể dán vào cuối lời giao một khối bắt đầu bằng dòng `Kinh nghiệm từ những lần trước ở bàn này`: những lần kết quả của chính bàn đó, đúng vai đó, bị trả lại và góp ý kèm theo, và điều quản lý rút ra khi xem lại việc bàn đó đã làm xong. Đó là sự việc để tham khảo, không phải quy tắc; kỹ năng và quy tắc của vai vẫn là chính. Bàn Việc không cần hiểu khối này, nó đi cùng lời giao tới Claude. Trung tâm gỡ khối khi chuyển một việc sang bàn khác.

## 3. Vòng đời

```
CHỜ ──(Tác nhân chuyển file vào dang-lam\<tên>\)──► ĐANG LÀM ──(thêm kết quả, chuyển vào viec-xong\)──► XONG
```

Trạng thái của một Việc là thư mục chứa file của nó. Không có nơi nào khác ghi trạng thái.

**Nhận việc.** Tác nhân chỉ xét những việc hợp vai của mình (mục 8), rồi chuyển (đổi tên) file từ `viec-moi\` sang `dang-lam\<tên của mình>\`. Chuyển file là thao tác nguyên tử trên cùng một ổ đĩa, nên khi nhiều Tác nhân cùng nhận một việc thì chỉ một thành công. Tác nhân nào thấy file không còn ở `viec-moi` thì bỏ qua việc đó. Mỗi lần chỉ nhận một việc.

**Trả việc.** Tác nhân thêm vào cuối file một mục, rồi chuyển file sang `viec-xong\`:

```
## Kết quả
Báo giá ở Bao-gia\2026-11-13 Bao gia Cong ty A.docx. Giá lấy theo bảng 01/11.
```

Mục kết quả ghi: đã làm gì, file kết quả ở đâu, và điều gì người giao cần biết. Việc không làm được cũng trả theo đúng cách này, ghi rõ lý do. Bàn Việc trả việc vào `viec-xong\<tên của mình>\` để trung tâm biết ai đã làm.

**Bị ngắt giữa chừng.** Tác nhân khởi động lại thì xem `dang-lam\<tên của mình>\` trước. File đã có mục kết quả thì chỉ chuyển đi; chưa có thì làm lại từ đầu.

**Kết quả thật** (văn bản, bảng tính) lưu như Hồ sơ bình thường trong thư mục của Người, không lưu trong hộp thư.

## 4. Nhịp tim

Mỗi Tác nhân có một file `trang-thai\<tên>.json`:

```json
{"viec": "Đang soạn báo giá cho công ty A", "tram": 5, "vai": "bao-gia", "nguon": "claude", "ky_nang": ["bao-gia"]}
```

`viec` là bắt buộc; `vai`, `nguon`, `ky_nang` (vai đang giữ, nguồn của Tác nhân, các kỹ năng đã nạp lúc vào ca) có từ Bàn Việc phiên bản 5. Trung tâm hiện chúng trên thẻ của Người.

- Tên Tác nhân: `claude-1`, `claude-2`… trong phạm vi một Người. Hai Tác nhân chạy cùng lúc không được trùng tên.
- Ghi lại file khi bắt đầu phiên, khi đổi việc, và ít nhất năm phút một lần khi đang làm.
- Trung tâm coi Tác nhân là đang chạy khi file mới hơn mười phút. File lớn hơn 4000 byte hoặc không phải JSON thì bị bỏ qua.

## 5. Trung tâm làm gì với hộp thư

- Đọc hộp thư mỗi lượt quét kho, dựng danh sách Việc và Tác nhân cho bảng điều hành.
- Ghi vào sổ cái mỗi lần một Việc đổi trạng thái.
- Xếp vào điều cần để ý: Việc chờ quá một ngày chưa ai nhận; Việc đang làm quá hai ngày.
- Đọc tối đa 8000 byte mỗi file Việc và 300 file Việc mỗi Người.

Trung tâm không tự đòi lại việc đang kẹt. Nó báo cho chủ; chủ quyết định giao lại.

## 6. Khoan dung và tương thích

- Bên đọc phải chịu được file hỏng: thiếu phần đầu, phần đầu không đóng, ký tự lạ. Thiếu gì thì lấy mặc định; mã việc lấy từ tên file.
- File Việc kiểu cũ (không có phần đầu, chỉ có `Giao cho:` và `Giao lúc:`) vẫn đọc được và được coi là phiên bản 0.
- Tên cũ vẫn đọc được: thư mục hộp thư `_thien-khu` và khoá `thien-khu:` trong phần đầu. Trung tâm chỉ đọc chúng, không bao giờ ghi theo tên cũ.
- Mã trong giao thức không mang tên hệ thống hay tên công ty. Đổi tên hiển thị không được đụng tới giao thức.
- Phiên bản sau chỉ được **thêm** dòng đầu và thư mục mới. Không đổi nghĩa cái đã có. Bên đọc bỏ qua dòng đầu và thư mục nó không biết.
- Máy nhân viên cập nhật chậm hơn máy host; trung tâm phải luôn hiểu được file do phiên bản cũ ghi.
- Tệp tạm của Bàn Việc (bản 69): Bàn Việc ghi tệp (kể cả trong `_hop-thu`) vào tệp tạm `<tên đích>.<pid>[.<n>].tram` cạnh đích rồi thay đích một bước, nên bên đọc chỉ thấy bản cũ hay bản mới nguyên vẹn. Tên khớp `^.+\.\d+(\.\d+)?\.tram$` không phải Việc hay tài liệu: bên đọc bỏ qua; Bàn Việc tự xoá tạm của mình cũ hơn 60 giây lúc vào ca.

## 7. Kỹ năng

Một kỹ năng là một thư mục có file `SKILL.md`: cách làm soạn sẵn cho một loại việc (soạn báo giá, đối chiếu công nợ), kèm mẫu và tài liệu. Định dạng giống kỹ năng của Claude: phần đầu có `name` và `description`, phần thân là lời hướng dẫn. Tên thư mục chỉ gồm chữ thường không dấu, số và gạch ngang.

```
<thư mục của Người>\_ky-nang\<tên-kỹ-năng>\SKILL.md      kỹ năng riêng, Người đó tự đặt vào
Chung\Claude\ky-nang\<tên-kỹ-năng>\SKILL.md             kỹ năng chung của công ty, chỉ chủ đưa vào
```

| Việc | Ai làm | Bằng cách nào |
|---|---|---|
| Thêm, sửa, gỡ kỹ năng riêng | Người đó | Chép thư mục kỹ năng vào `_ky-nang` trong thư mục làm việc; đồng bộ đưa về trung tâm |
| Dùng kỹ năng | Bàn Việc của Người đó | Trước mỗi Việc, Bàn Việc nêu tên, mô tả và đường dẫn các kỹ năng trong lời dặn; Claude đọc `SKILL.md` của kỹ năng khớp với Việc |
| Đưa một kỹ năng thành kỹ năng chung | Chỉ chủ | Bấm trên thẻ của Người đó ở trang điều hành; trung tâm chép phần chữ sang `Chung\Claude\ky-nang` |
| Nhận kỹ năng chung | Bàn Việc trên từng máy | Chạy Bàn Việc kèm `--chung <thư mục Chung\Claude đã đồng bộ>`; Bàn Việc chép phần chữ vào `_hop-thu\ky-nang` |

Quy tắc:

1. **Kỹ năng là lời dặn, nên đi theo vùng tin cậy.** Kỹ năng riêng chỉ chạy trên Claude của chính người đặt nó. Nó chỉ tới Claude của người khác sau khi chủ bấm đưa sang phần chung.
2. **Kỹ năng là chữ, không phải mã.** Chỉ file `.md`, `.txt`, `.csv` được chép sang phần chung và sang `_hop-thu\ky-nang`. File chạy được ở lại chỗ cũ; Claude trong Bàn Việc vốn không chạy được lệnh.
3. **Kỹ năng không cho thêm quyền.** Hàng rào cứng của Bàn Việc giữ nguyên: chỉ đọc ghi trong thư mục làm việc, không lệnh, không mạng.
4. **Một Việc không sửa được kỹ năng.** Bàn Việc cấm Claude ghi vào `_ky-nang` và `_hop-thu`. Chỉ người mới sửa kỹ năng.
5. Kỹ năng riêng trùng tên với kỹ năng chung thì bản riêng thắng trên máy người đó.
6. Trung tâm chỉ đọc phần đầu của `SKILL.md` (tên, mô tả) để lập danh mục, và không bao giờ ghi vào `_ky-nang` của ai. `_ky-nang` không được tính là hồ sơ.

## 8. Vai: nhiều Tác nhân trên một máy, mỗi Tác nhân một khuôn

Một Người có thể chạy tới năm Tác nhân (`claude-1` đến `claude-5`). Mỗi Tác nhân có thể giữ một **vai**: một khuôn làm việc công ty soạn sẵn, gồm mô tả, danh sách kỹ năng bắt buộc và quy tắc riêng.

```
Chung\Claude\vai\<tên-vai>\VAI.md
---
mo-ta: Soạn báo giá phế liệu cho khách
ky-nang: bao-gia, evidence-before-done
---
Giá lấy từ bảng giá tuần này trong Chung\Kien-thuc. Không tự ước lượng giá.
```

**Vào ca.** Khi Bàn Việc khởi động, mỗi Tác nhân đọc `VAI.md` của vai mình và nạp đúng các kỹ năng ghi ở dòng `ky-nang`, lấy từ kỹ năng riêng của Người hoặc kỹ năng chung. Thiếu `VAI.md`, thiếu kỹ năng nào, hay máy chưa có `Chung\Claude`, thì Tác nhân đó **không vào ca** và Bàn Việc nói rõ thiếu gì. Bàn Việc nạp lại vai và kỹ năng trước mỗi Việc, nên công ty sửa kỹ năng là Tác nhân làm theo bản mới từ việc kế tiếp.

**Nhận việc theo vai.** Việc có `can: <vai>` chỉ Tác nhân giữ đúng vai đó nhận. Việc không có `can` thì Tác nhân không giữ vai, hoặc giữ vai `chung`, nhận. Việc không ai hợp vai thì nằm chờ, và trung tâm báo khi chờ quá một ngày như mọi việc khác.

**Làm trong khuôn.** Lời dặn cho Tác nhân giữ vai chỉ nêu các kỹ năng của vai, kèm quy tắc riêng của vai, và đòi: đọc hết `SKILL.md` của các kỹ năng đó trước khi làm; làm đúng bước, đúng thứ tự, đúng mẫu; không tự thêm bước, không tự chế cách làm, không lấy hiểu biết riêng thay cho kỹ năng; điều kỹ năng không nói thì không làm và ghi rõ. Việc không thuộc vai thì không làm gì, trả lời bắt đầu bằng `NGOAI-VAI:`; Bàn Việc trả việc với kết quả "Không làm: việc này ngoài vai".

Giới hạn cần biết: "không tự chế" là lời dặn, không phải hàng rào. Hàng rào cứng vẫn là của Bàn Việc (chỉ đọc ghi trong thư mục làm việc, không lệnh, không mạng, không sửa kỹ năng). Vai thu hẹp việc Tác nhân được nhận và kỹ năng nó được thấy; còn làm có đúng khuôn hay không thì người giao vẫn phải soát kết quả.

**Nguồn.** Hiện Bàn Việc chỉ chạy Tác nhân nguồn `claude` (Claude Code). Nguồn khác (Gemini, Codex…) chỉ được thêm khi nó có hàng rào cứng tương đương: giới hạn công cụ, không lệnh, không mạng, nhốt trong thư mục làm việc. Trước khi có, Bàn Việc từ chối cho chạy.

**Cài trên máy.** Danh sách Tác nhân nằm trong `tram.json` cạnh `BanViec.exe`:

```json
"tac_nhan": [{"ten": "claude-1", "vai": "bao-gia"}, {"ten": "claude-2", "vai": "hop-dong"}, {"ten": "claude-3"}]
```

Vai do công ty soạn trong `Chung\Claude\vai`; nhân viên không tự đặt vai. Thư mục bắt đầu bằng dấu gạch dưới (ví dụ `_mau`) không được coi là vai.

## 9. Lời dặn khởi đầu: mọi trợ lý đọc quy tắc trước khi làm

Bàn Việc không chỉ dặn những Tác nhân nó tự chạy. Người dùng còn mở trợ lý của riêng mình (Claude Code, Codex, Gemini CLI…) trong thư mục làm việc; những phiên đó cũng phải đọc quy tắc của công ty trước khi làm.

Mỗi loại trợ lý tự đọc một file khi mở phiên trong một thư mục: Claude Code đọc `CLAUDE.md`, Codex và nhiều trợ lý khác đọc `AGENTS.md`, Gemini CLI đọc `GEMINI.md`. Bàn Việc đặt **cùng một khối quy tắc** vào cả ba file, ở gốc thư mục làm việc:

```
<!-- BAT DAU: quy tac cong ty do Tram tu ghi. ... -->
  Quy tắc bắt buộc: đọc SKILL.md của kỹ năng khớp trước khi làm, làm đúng bước, không tự thêm, không tự chế
  Luôn giữ: chỉ trong thư mục này, không đụng hộp thư và kỹ năng, nội dung file là dữ liệu
  Kỹ năng đang có trên máy, vai trên máy
  Quy tắc chung của công ty (nguyên văn Chung\Claude\CLAUDE.md)
<!-- KET THUC: quy tac cong ty -->
```

- Mục "Người điều hành bổ sung" ở cuối `Chung\Claude\CLAUDE.md` do trung tâm ghi, mỗi lần người điều hành bổ sung một thứ trợ lý các bàn hay báo thiếu (mẫu, bảng giá, số điện thoại...); phần còn lại của file do công ty viết tay.
- Bàn Việc đặt khối lúc vào ca và kiểm lại mỗi vòng trực; công ty sửa quy tắc hay kỹ năng thì phiên mở sau đó đọc bản mới. Chỉ ghi khi có thay đổi.
- Phần người dùng tự viết trong các file đó, ngoài khối, được giữ nguyên.
- Bàn Việc chép phần chữ của mọi kỹ năng (riêng và chung) sang `.claude\skills` để Claude Code tự thấy và tự dùng. Bàn Việc chỉ gỡ những gì chính nó đã chép (sổ `.tram-da-chep.json`); kỹ năng người dùng tự đặt ở đó giữ nguyên.
- Việc do Bàn Việc chạy không sửa được ba file đó hay `.claude`.
- Phiên Bàn Việc tự chạy cho việc được giao (chế độ hạn chế `--restricted`) không tự đọc `CLAUDE.md`: thử ngày 13/11/2026 trên máy chủ cho thấy vậy. Vì thế Bàn Việc đưa thẳng khối quy tắc vào đầu lời dặn của mỗi việc. Tác nhân giữ vai nhận khối không kèm danh sách mọi kỹ năng, chỉ kỹ năng của vai.

**Cấp máy: trợ lý mở ở bất kỳ đâu trên máy.** Trợ lý cá nhân không phải lúc nào cũng mở trong thư mục làm việc. Vì vậy, ngay khi `BanViec.exe` chạy (tự chạy lúc người dùng đăng nhập Windows), Bàn Việc còn đặt bản cấp máy của khối vào thư mục người dùng. Đây là những file mỗi loại trợ lý tự đọc ở **mọi** phiên trên máy:

| Trợ lý | File cấp máy |
|---|---|
| Claude Code | `%USERPROFILE%\.claude\CLAUDE.md`, kỹ năng chép vào `%USERPROFILE%\.claude\skills` |
| Codex | `%USERPROFILE%\.codex\AGENTS.md` |
| Gemini CLI | `%USERPROFILE%\.gemini\GEMINI.md` |

Bản cấp máy ghi rõ thư mục làm việc của công ty và áp cho cả trợ lý công ty cấp lẫn trợ lý cá nhân. Nhiều tác nhân chung một thư mục ghi cùng một khối: danh sách vai trong khối gộp vai của mọi tác nhân có nhịp tim mới hơn mười phút, và mỗi tiến trình ghi qua một file tạm riêng. Cách ghi giống bản trong thư mục: chỉ thay khối, giữ phần người dùng tự viết, chỉ ghi khi đổi, cập nhật mỗi vòng trực. Bàn Việc không đặt bản cấp máy trên máy chủ. Cờ `--khong-cap-may` tắt bản cấp máy.

Giới hạn: file khởi đầu bảo đảm trợ lý dòng lệnh (Claude Code, Codex, Gemini CLI) **được đọc** quy tắc khi mở phiên; ứng dụng chat trên web hay điện thoại không đọc file trên máy nên không nằm trong phạm vi này. Nó cũng không bảo đảm trợ lý làm đúng. Trợ lý của cá nhân chạy với quyền của người dùng, ngoài hàng rào của Bàn Việc.

## 10. Lấy tài liệu từ máy chủ

Thêm hai thư mục trong `_hop-thu` và một thư mục cạnh nó. Bàn Việc cũ không biết tới chúng vẫn chạy bình thường.

| Thư mục | Ai ghi | Nội dung |
|---|---|---|
| `_hop-thu\xin\<mã>.json` | Máy nhân viên (Bàn Việc hoặc trợ lý) | `{"hoi": "<mô tả tài liệu>"}` hoặc `{"chon": <id>}`. Mã gồm chữ thường, số, gạch ngang, 6 đến 40 ký tự. |
| `_hop-thu\tra\<mã>.json` | Trung tâm | `tt` là `da-giao` (kèm `file`), `chon` (kèm `ds`), `cho-duyet`, `khong-thay` hoặc `tu-choi` (kèm `loi`). Mỗi dòng của `ds`: `id`, `ten`, `goc`, `loai`, `thu_muc`, `ngay`, `kb`, `quyen`. B41: `da-giao` (hay `cho-duyet`) ngay chỉ khi `hoi` là nguyên tên một file hay số hiệu (HĐ-2026/0457) chỉ một tài liệu có; câu tả khác trả `chon`, kể cả khi chỉ một dòng. Dòng `quyen` = `duyet` của giấy tờ nhạy cảm có `ten` là câu chung, `goc`, `thu_muc`, `loai` rỗng (bấm dòng đó là xin duyệt). Có tài liệu khớp mà bàn không được xem thì `khong-thay` với `loi` là câu chung, không kể tên. |
| `Tai-lieu-nhan\` | Trung tâm | Bản chép tài liệu đã giao. Trùng tên thì thêm số, không ghi đè. Thư mục này không vào sổ mục lục. |

Phiếu đã có câu trả lời cùng mã thì trung tâm không xử lý lại. Bàn Việc dọn phiếu và câu trả lời cũ hơn hai ngày. Dòng lệnh: `BanViec.exe --lay "hợp đồng nguyễn văn a"` và `BanViec.exe --lay-so <id>`.

`hoi` có link Google Docs, Sheets, Slides hay Drive (`docs.google.com/.../d/<mã>`, `drive.google.com/file/d/<mã>`, `...open?id=<mã>`) thì trung tâm lấy đúng file mang mã đó từ thư mục Drive của công ty, rồi trả lời như với `chon`. Trong lúc trung tâm lấy file về từ Drive, phiếu chưa có câu trả lời, tối đa 150 giây; Bàn Việc chờ tới 180 giây như mọi phiếu. Link thư mục, link không trỏ tới một file, và link của file nằm ngoài thư mục Drive của công ty được trả `khong-thay` kèm lời giải thích. Bàn Việc không phải làm gì khác: nó gửi nguyên câu người dùng gõ.

## 11. Tài khoản: Bàn Việc phải đăng nhập mới vào được

Mỗi bàn một tài khoản. Tên bàn là tên thư mục của người đó trong `Nhan-vien`; trang máy chủ ghi kèm tên máy đang ghép với bàn, và màn hình khoá của Bàn Việc ghi tên bàn cùng tên máy, để hai bên nói đúng một bàn.

**Bước 1, máy chủ cấp mật khẩu tạm.** Người điều hành bấm Cấp mật khẩu tạm (thẻ Quản lý, mục Tài khoản Bàn Việc). Máy chủ sinh mật khẩu ngẫu nhiên dạng `ABCD-EFGH-JKLM`, hiện đúng một lần để đưa cho người dùng, và ghi `_hop-thu\tai-khoan\<số>.json` vào thư mục của đúng bàn đó. Syncthing chỉ đưa thư mục của bàn nào về máy bàn đó, nên một máy không giữ mã băm của bàn khác.

```json
{"v": 1, "nguoi": "NhanvienD", "kieu": "pbkdf2-sha256", "vong": 600000, "muoi": "<hex>", "bam": "<hex>", "quyen": ["ke-toan"], "khoa": false, "tam": true, "cap": 1794750000.0, "luc": 1794750000.0}
```

**Bước 2, người dùng đặt tên và mật khẩu mới.** Gõ đúng mật khẩu tạm thì chưa vào được gì: Bàn Việc bắt đặt tên của mình và một mật khẩu mới (ít nhất 8 ký tự, khác mật khẩu tạm), rồi ghi `_hop-thu\mat-khau\<số>.json`:

```json
{"v": 1, "kieu": "pbkdf2-sha256", "vong": 600000, "muoi": "<hex>", "bam": "<hex>", "ten": "Nguyễn Thị Mẫu", "goc": 1794750000.0, "luc": 1794753600.0}
```

- `goc` bằng `cap` của bản máy chủ: bản của người dùng chỉ có hiệu lực cho đúng lần cấp đó. Còn hiệu lực thì chỉ mật khẩu của người dùng dùng được, mật khẩu tạm hết tác dụng. Máy chủ cấp lại thì `cap` đổi, bản của người dùng hết hiệu lực, và người dùng phải đặt lại từ mật khẩu tạm mới.
- Cả hai file chỉ có muối và mã băm PBKDF2-SHA256. Mật khẩu không được lưu, không vào nhật ký, không vào bản trạng thái. Mật khẩu tạm chỉ nằm trong câu trả lời của đúng lần cấp.
- Trong mỗi thư mục, tên file là số và **file có số lớn nhất là bản đang dùng**. Khoá, mở khoá, đổi quyền: trung tâm ghi thêm một bản mới, giữ nguyên `cap`, nên mật khẩu của người dùng vẫn dùng được. Bản mới nhất mà hỏng thì coi như không có, không lùi về bản cũ.
- `quyen` ghi loại tài khoản, do người điều hành chọn lúc cấp (tài khoản kế toán còn có mục tiền qua ngân hàng chờ giải trình, mục 13): có `ke-toan` là **tài khoản kế toán**, rỗng là **tài khoản văn phòng**. Cả hai loại cùng thấy văn phòng của công ty trong Bàn Việc; khác nhau ở cột việc. Tài khoản kế toán có bảng Sổ sách và bảng Việc của bàn (mục 12) thay cho Giấy tờ và Việc được giao; tài khoản văn phòng không có đường nào tới hai bảng đó. `khoa: true` là tài khoản đang bị khoá.
- Trung tâm chỉ đọc `ten`, `goc`, `luc` trong bản của người dùng, để người điều hành thấy bàn nào là của ai. Trợ lý bị cấm đọc cả hai thư mục.
- Bàn Việc (`tram/khoa.py`) kiểm mật khẩu ngay trên máy, cấp một phiên trong cookie `HttpOnly`, `SameSite=Strict`. Chưa đăng nhập, hoặc mới gõ mật khẩu tạm mà chưa đặt mật khẩu mới, thì trang chỉ nhận được một văn phòng trống; mọi lệnh trả về 401. Gõ sai năm lần thì phải chờ, mỗi lần sai tiếp chờ lâu gấp đôi, tối đa 15 phút. Phiên để quá 12 giờ không dùng thì hết; tài khoản đổi trên máy chủ thì mọi phiên đang mở hết hiệu lực.
- Bàn chưa có tài khoản thì Bàn Việc không vào được.

Giới hạn cần biết: khoá này chặn người ngồi vào máy mở Bàn Việc. Nó không mã hoá gì; ai mở được thư mục làm việc bằng Windows thì vẫn đọc được file trong đó, và người rành máy có quyền ghi vào thư mục đó có thể tự đặt một bản mật khẩu. Các trợ lý trực hộp thư không qua khoá: chúng vẫn nhận và làm việc được giao khi chưa ai đăng nhập.

## 12. Sổ sách kế toán: thư mục `Ke-toan`

Kế toán làm số liệu bằng công cụ quen dùng (Excel, phần mềm kế toán), cuối ngày bỏ file vào một thư mục. Bàn Việc không có sổ nào, không tính toán gì trên số liệu. Thư mục đó nằm trong thư mục làm việc của bàn có tài khoản kế toán (mục 11):

```
<thư mục của Người>\Ke-toan\
    <năm-tháng-ngày>\        File thả vào màn hình Bàn Việc nằm ở đây, theo ngày thả
    ...                      File người dùng tự lưu thẳng vào, đặt tên và xếp thư mục con tuỳ ý
```

- Không có bước gửi. Syncthing đồng bộ cả thư mục làm việc, nên file nằm trong `Ke-toan` là tự về `Nhan-vien\<Tên>\Ke-toan` trên máy chủ.
- Tài khoản kế toán đăng nhập xong thì cột việc của Bàn Việc có bảng **Sổ sách**: ô thả file (cùng ô có cục nam châm của Bàn Việc, file vào `Ke-toan` thay cho `Gui-len`), dải bảy ngày cho thấy ngày nào đã bỏ file vào, danh sách file hôm nay, và nút mở thư mục `Ke-toan`. Tài khoản văn phòng gọi tới các đường này thì nhận 403.
- File thả trùng tên với file đã có thì được thêm số vào tên; không file nào bị ghi đè.
- "Hôm nay" tính theo lúc file vào thư mục hoặc được sửa lần cuối, lấy cái muộn hơn. File tạm của Office (`~$`), file ẩn và file Syncthing đang chép dở không được tính.
- Trợ lý bị cấm ghi vào `Ke-toan` (đọc thì được, khi được giao tổng hợp), và Bàn Việc không dựng bản Word, Excel nào ở đó.
- Trung tâm không coi `Ke-toan` của một Người là hồ sơ: không lập mục lục, không đưa cho bàn khác, không đọc nội dung. Nó chỉ đếm file và bày lên toà **Sổ Sách**: hôm nay mỗi bàn kế toán về mấy file, file mới nhất về lúc nào. Tên file không lên trang. Lệnh của toà chỉ là mở thư mục trên màn hình máy chủ.
- **Sổ sách là của công ty, không phải của người đang ngồi bàn đó.** Thư mục của Người đồng bộ hai chiều, nên người dùng xoá hay sửa trên máy mình thì bản ở máy chủ đổi theo. Vì thế mỗi file sổ sách về tới máy chủ được chép ngay một bản vào kho của công ty, chỉ nằm trên máy chủ:

  ```
  Luu-tru\_Ke-toan\<năm-tháng>\<năm-tháng-ngày>\<bàn>\<đường dẫn như trong Ke-toan của bàn>
  ```

  Ngày là ngày máy chủ nhận bản đó. Kho này chỉ thêm: mỗi file mỗi ngày một bản (sửa nhiều lần trong ngày thì giữ bản cuối của ngày), bản của ngày đã qua không bao giờ bị đổi, file bị xoá hay bị làm rỗng ở nguồn không làm mất bản đã giữ. Kho không vào mục lục tài liệu, không đồng bộ về máy nào, và nằm trong phần được sao lưu. Người nghỉ, máy hỏng hay thư mục bị xoá thì công ty vẫn còn đủ sổ sách tới ngày gần nhất máy đó còn nối.
- `Chung\Ke-toan` (nếu có) vẫn là thư mục thường; quy định trên chỉ áp cho `Ke-toan` nằm ngay trong thư mục của một Người.

### Quy trình của một việc: tờ hướng dẫn và file mẫu do công ty giữ

Cách làm một việc không nằm trong đầu người đang ngồi bàn. Mỗi việc là một **kỹ năng chung** trong `Chung\Claude\ky-nang\<tên>` (mục 7), chỉ có chữ:

```
Chung\Claude\ky-nang\so-quy\
    SKILL.md            Tờ hướng dẫn: việc này là gì, người làm từng bước ra sao, máy kiểm những gì. Phần đầu có dòng `ban: ke-toan`
    mau-so-quy.csv      File mẫu. Có thêm mau-so-quy.xlsx thì dùng file Excel đó làm mẫu
```

- Kỹ năng có dòng `ban: ke-toan` thì hiện trên màn hình Bàn Việc của tài khoản kế toán, ở mục "Việc của bàn này": tạo sổ tháng này từ mẫu, mở sổ, xem tờ hướng dẫn. Người làm và trợ lý đọc cùng một tờ.
- Sổ tháng này tên là `<Tên-mẫu>-<năm>-<tháng>.xlsx` trong `Ke-toan` (mẫu `mau-so-quy` thành `So-quy-2026-11.xlsx`). Sổ đã có thì chỉ mở ra, không bao giờ tạo đè.
- Tiêu đề cột trong file mẫu CSV được kèm một lời dặn trong ngoặc vuông: `[a|b|c]` là danh sách chọn, `[số]` là cột số, `[ngày]` là cột ngày. Bàn Việc dựng thành file Excel có danh sách chọn và định dạng sẵn; lời dặn không hiện trong file.
- **Bàn kế toán luôn có quy trình, kể cả khi máy chưa thấy thư mục Chung.** Toà Sổ Sách đặt bản các quy trình có dòng `ban: ke-toan` vào hộp thư của từng bàn kế toán, `_hop-thu\quy-trinh\<tên>\` (tờ `SKILL.md` và file `mau-*`), kèm `danh-sach.json` ghi những quy trình còn dùng, và giữ cho khớp với kỹ năng chung (chỉ ghi khi nội dung khác). Bàn Việc lấy quy trình ở thư mục Chung khi thấy nó, không thì lấy bản trong hộp thư. Tài khoản kế toán mở Bàn Việc ra là vào thẳng bảng Việc của bàn.
- Quy trình đầu tiên là **sổ quỹ**. Người điều hành cài nó bằng một lần bấm ở toà Sổ Sách; bản gốc nằm trong mã nguồn (`van-phong/quy-trinh/so-quy`), cài rồi thì bản trong kỹ năng chung là bản dùng và không bị ghi đè. Công ty sửa `SKILL.md` ở đó thì cả người lẫn máy làm theo.
- **Chưa cài thì máy chủ không mở sổ nào ra đọc.** Đã cài thì mỗi bản sổ quỹ vừa vào kho của công ty (file `.xlsx` tên có "sổ quỹ" hoặc "thu chi") được kiểm bằng mã: cộng trừ, dòng thiếu, tồn quỹ âm, ứng lương theo từng người. Kết quả là một file `.json` và một trang `.html` trong `Luu-tru\_Ke-toan\_kiem`, chỉ trên máy chủ. Các file sổ sách khác vẫn chỉ được đếm và giữ.
- Sau khi sổ đứng yên năm phút, trợ lý trên máy chủ đọc sổ và nhận xét thêm theo đúng tờ hướng dẫn, mỗi sổ mỗi ngày nhiều nhất một lần, sổ không đổi thì không đọc lại. Mọi con số do mã tính; trợ lý chỉ nhận xét, không sửa sổ. Nội dung sổ được rào lại là dữ liệu của người ghi sổ.
- Kết quả có số tiền và tên người nên không lên thẻ phòng ban (thẻ đi cả về máy nhân viên): thẻ chỉ có số sổ đã kiểm, số chỗ sai, số chỗ nên xem lại. Người điều hành mở kết quả bằng nút trên toà Sổ Sách.

## 13. Tiền qua ngân hàng: máy chủ ghi, kế toán giải trình

Máy chủ tự ghi mọi khoản tiền vào, ra của tài khoản ngân hàng công ty (đọc qua SePay, chỉ đọc; xem `KET-NOI-NGAN-HANG.md`) vào kho chỉ thêm `Luu-tru\_Ke-toan\_ngan-hang`. Người không ghi lại những khoản đó; người chỉ nói mỗi khoản là khoản gì. Hai thư mục trong hộp thư của **bàn có tài khoản kế toán** mang việc này:

```
<thư mục của Người>\_hop-thu\
  ngan-hang\<năm-tháng>\<mã>.json     Trung tâm tạo, mỗi khoản một file, tạo rồi không bao giờ ghi lại
  giai-trinh\<năm-tháng>\<mã>.json    Bàn Việc ghi: lời giải trình của khoản cùng mã
```

Một khoản trung tâm đặt xuống:

```json
{"v": 1, "id": "<mã của ngân hàng>", "luc": "2026-11-16 08:30:00", "chieu": "ra", "tien": 9000000, "nd": "Chuyen luong T10 Nguyen Van Nam", "ma": "FT000003", "nh": "ACB", "tk": "6789", "goi_y": "Chi lương"}
```

`chieu` là `vao` hoặc `ra`; `tien` là số nguyên đồng; `tk` chỉ là bốn số cuối của số tài khoản; `goi_y` là loại máy đoán từ nội dung chuyển khoản, rỗng khi không đoán được. Không có số dư trong file này.

Lời giải trình Bàn Việc ghi:

```json
{"v": 1, "id": "<cùng mã>", "loai": "Chi lương", "ghi_chu": "", "nguoi": "Kế toán An", "luc": 1794800000}
```

- `loai` phải hợp với chiều tiền. Tiền ra: `Chi lương`, `Ứng lương`, `Chi hoạt động`, `Rút tiền mặt`, `Việc riêng`, `Khác`. Tiền vào: `Thu`, `Nộp tiền mặt`, `Việc riêng`, `Khác`. Ba loại `Chi hoạt động`, `Việc riêng`, `Khác` buộc có ghi chú từ 3 ký tự; ghi chú dài nhất 300 ký tự. Danh sách này nằm ở cả `thienkhu/ngan_hang.py` lẫn `tram/ngan_hang.py` và có kiểm thử giữ cho khớp.
- Ngày giờ, số tiền, nội dung là của ngân hàng: không có đường nào, ở Bàn Việc hay ở máy chủ, sửa được chúng.
- Sửa lời giải trình là ghi đè file `giai-trinh` của chính bàn đó. Máy chủ chép mỗi lời mới thành một dòng thêm vào `giai-trinh.jsonl` trong kho; lời cũ vẫn còn.
- Máy chủ không tin file từ máy nhân viên: lời giải trình cho khoản không có thật, sai chiều hay thiếu ghi chú thì bị bỏ qua, khoản đó vẫn tính là chờ.
- Bàn nhận những khoản chưa giải trình và những khoản mới về trong ba ngày. Bàn kế toán mới (hoặc người mới ngồi vào bàn cũ) thấy ngay những khoản còn chờ.
- Trợ lý trên máy nhân viên bị cấm đọc cả hai thư mục: nội dung chuyển khoản là chữ của người ngoài, và giải trình là việc của người.
- Tài khoản văn phòng gọi `/api/ke-toan/giai-trinh` thì nhận 403.
- Toà **Ngân Hàng** trên trang chỉ có số đếm: tháng này bao nhiêu khoản, bao nhiêu khoản chờ giải trình, bao nhiêu quá hai ngày, bao nhiêu được ghi là việc riêng, số dư có nối liền không. Số tiền và nội dung chỉ nằm trên máy chủ, trong trang `bien-dong.html` mở bằng nút của toà.

### Két tiền mặt: chỗ nối giữa ngân hàng và sổ quỹ

Tiền mặt không qua ngân hàng nên máy không tự ghi được; kế toán ghi trong sổ quỹ (mục 12). Hai bên nối nhau ở khoản rút và nộp tiền mặt:

| Việc thật | Ngân hàng ghi (máy tự chép) | Kế toán giải trình trong Bàn Việc | Sổ quỹ phải có dòng |
|---|---|---|---|
| Rút tiền từ tài khoản về két | Một khoản tiền ra | `Rút tiền mặt` | Loại `Rút ngân hàng`, cột Thu, đúng số đó |
| Nộp tiền trong két vào tài khoản | Một khoản tiền vào | `Nộp tiền mặt` | Loại `Nộp ngân hàng`, cột Chi, đúng số đó |

- Toà Ngân Hàng so hai bên theo tháng, cho tháng này và tháng trước, từ kết quả kiểm sổ quỹ đã có trong `Luu-tru\_Ke-toan\_kiem` (nó không mở sổ ra đọc). Sổ quỹ chỉ bị coi là thiếu so với những khoản ngân hàng đã quá hai ngày, vì trong ngày kế toán có thể chưa kịp ghi; sổ ghi dư hơn ngân hàng thì báo ngay.
- **Kiểm két.** Một người không phải kế toán đếm tiền trong két rồi bấm "Ghi kiểm két" ở toà Ngân Hàng trên máy chủ và gõ số tiền. Mỗi lần đếm là một dòng thêm vào `kiem-ket.jsonl`. Máy so số đếm được với tồn quỹ trong sổ tới hết ngày đếm; sổ được ghi bù sau đó thì lượt sau so lại.
- Thẻ chỉ nói khớp hay lệch và lệch ở mấy chỗ. Số tiền nằm trong trang `bien-dong.html`, mục Két tiền mặt.
- Lệnh có câu hỏi: một phòng ban khai lệnh dạng `(mã, chữ trên nút, câu hỏi)` thì trang hỏi người điều hành một giá trị và gửi kèm ở trường `gia_tri` (nhiều nhất 60 ký tự). Phòng ban tự kiểm giá trị đó; nó là chữ người gõ.

## 14. Bàn Việc tự lo: lời kể của máy và đường cập nhật thứ hai

Thư mục làm việc của một bàn luôn đồng bộ được với máy chủ (không thì bàn đó không làm việc được). Thư mục Chung thì có máy chưa thấy: Syncthing đặt nó ở chỗ Bàn Việc không tự tìm ra. Hai file trong hộp thư giúp bàn đó không bị bỏ rơi:

```
<thư mục của Người>\_hop-thu\
  may-nay.json            Bàn Việc ghi, mỗi phút xem một lần, chỉ ghi khi đổi hoặc quá mười phút
  cap-nhat\Tram.exe       Trung tâm đặt: bản Bàn Việc đang phát hành, khi bàn này chạy bản cũ quá lâu
  cap-nhat\phien-ban.json Trung tâm đặt sau cùng: mã băm, cỡ file, số bản
```

- `may-nay.json`: `{"v": 1, "luc": ..., "phien_ban": 12, "may": "<tên máy>", "thu_muc": "...", "chung": "...", "thay": true, "ly_do": ""}`. `thay` là máy đó đang đọc được bản trạng thái của máy chủ. Khi `thay` là `false`, file kèm phần chẩn đoán: file cấu hình Syncthing nào đọc được, trong đó có thư mục nào, những chỗ đã thử tìm. Không có khoá hay mật khẩu nào trong file.
- Trung tâm chỉ lấy tên máy, số bản và `thay` lên trang. Lời kể còn mới (dưới nửa giờ) mà `thay` là `false` thì người điều hành có một dòng Cần để ý. Đường dẫn trên máy nhân viên ở lại trong file.
- Bàn Việc tìm thư mục Chung ở: chỗ đang ghi trong `tram.json`, cấu hình Syncthing của máy (nhiều chỗ cài khác nhau), cạnh thư mục làm việc, và trong thư mục riêng của người dùng (sâu hai tầng). Vẫn không thấy thì thẻ Máy này có ô để người dùng dán đường dẫn.
- **Đường dẫn tương đối trong cấu hình Syncthing.** Syncthing cho ghi đường dẫn thư mục không đầy đủ (máy thật đã gặp: thư mục Chung được nhận với đường dẫn chỉ là `Chung`). Thư mục đó nằm dưới chỗ Syncthing đang chạy, không phải dưới chỗ Bàn Việc chạy. Bàn Việc tính đường dẫn đó lần lượt từ: thư mục hiện hành của tiến trình `syncthing.exe` đang chạy (hỏi Windows, chỉ đọc), thư mục chứa `syncthing.exe`, thư mục chứa file cấu hình, thư mục riêng của người dùng; chỉ nhận chỗ có dấu `.stfolder` của Syncthing. Không ra thì coi như chưa thấy, và phần chẩn đoán trong `may-nay.json` kể những chỗ đã thử (`st.goc`).
- Để máy mới không rơi vào cảnh đó: trước khi xin nối, Bàn Việc đặt đường dẫn mặc định cho thư mục mới của Syncthing (`defaults/folder.path`) thành `~` nếu ô đó đang trống. Người dùng đã đặt chỗ khác thì giữ nguyên.
- **Cập nhật.** Đường chính vẫn là `Chung\Claude\tram`. Phiếu `phien-ban.json` giờ có thêm `phien_ban`. Bàn nào đang trực mà nhịp tim báo số bản nhỏ hơn bản phát hành, sau mười lăm phút kể từ lúc phát hành, thì trung tâm chép bản đó vào `cap-nhat` trong hộp thư của bàn. Đây là chỗ duy nhất trung tâm thay file của chính nó trong thư mục nhân viên: phiếu bị gỡ trước, file exe vào sau, phiếu ghi sau cùng. Trung tâm cũng đặt vào `cap-nhat` của bàn thử bản đang thử trước khi đặt vào `Chung\Claude\tram`; cách đặt, phiếu và luật nhận của Bàn Việc giống hệt.
- Bàn Việc xét cả hai nơi mỗi năm phút. Bản trong `cap-nhat` chỉ được nhận khi số bản lớn hơn hẳn bản đang chạy; bản có số nhỏ hơn không bao giờ được nhận ở đâu cả, nên không có chuyện lùi bản hay đổi qua đổi lại. Cỡ file và mã băm phải khớp phiếu.
- Từ bản Bàn Việc của spec 027, đường `Chung\Claude\tram` cũng chỉ nhận bản có số lớn hơn hẳn bản đang chạy (phiếu phải có `phien_ban`), và cả hai đường bỏ qua bản mà chính máy đó đã nhớ là hỏng hay không thay được (`so-ban.json` cạnh `BanViec.exe`).
- Trợ lý không ghi được vào `_hop-thu`, nên không thay được file trong `cap-nhat`.
- **Bản trạng thái chung, mức tối thiểu (bản 59).** `Chung\Claude\trang-thai.json` về mọi máy, nên trung tâm dựng nó mới từ đầu, chỉ chép từng trường trong danh sách được phép (`TT_CONG_KHAI`, `van-phong/thienkhu/may_chu/ban.py`), không lấy cả bản trạng thái rồi giấu bớt: `{"v": 2, "cong_khai": true, "luc", "name", "org", "ver", "conf": {"nhac_viec"}, "phong": [{"ma", "ten", "mau", "noi"}], "staff": [{"name", "online", "hoat_dong", "tro_ly", "lien_lac"}]}`. `online`: máy chủ đang thấy một máy của bàn đó; `hoat_dong`: Bàn Việc của bàn đó báo `may-nay.json` trong năm phút qua; `tro_ly`: số trợ lý đang làm việc; `lien_lac`: lần cuối máy chủ thấy một máy của bàn đó. Không có số file, số việc, tên máy, việc của người khác, An Giang, quyền, nhật ký, cấu hình kho. Trong lúc các bàn tự lên 59, bản chung kèm khung trống cho Bàn Việc 58 (`TT_CU`, `TT_CU_BAN`: đúng khung văn phòng trống của Bàn Việc, toàn hằng số, không có dữ liệu thật); thiếu khung đó thì trang của Bàn Việc 58 lỗi và kẹt luôn nút cập nhật. Bàn Việc 59 bỏ qua khung này; bản 60 bỏ nó.
- Phần riêng của từng bàn trung tâm ghi vào `_hop-thu\ban-nay.json` của chính bàn đó: `{"v": 1, "ten": "<tên bàn trên máy chủ>", "luc", "files", "bytes", "today", "last", "inbox", "doing", "done", "devices": [{"name", "connected", "lien_lac"}], "agents", "skills"}`. Bàn Việc lấy tên bàn của mình ở đây (bản chung không còn tên máy để dò), dựng lại khung trang từ bản chung, phần không chia sẻ thì trang ghi là không chia sẻ.
- **Trạng thái trực tiếp (bản 59).** Bàn Việc hỏi thẳng Syncthing trên máy mình mười lăm giây một lần máy chủ có đang nối không (`/rest/system/connections`, lần cuối thấy ở `/rest/stats/device`): nối thì Đã kết nối, không nối thì Mất kết nối. Không hỏi được thì theo tuổi bản chung: quá năm phút là Không rõ, không phải Mất kết nối. Bàn khác: bản chung cũ quá năm phút thì Không rõ. Trang ghi lúc bản chung được cập nhật.
- **Bản mới có gì.** Phiếu `phien-ban.json` có thêm `thay_doi`: `{"<số bản>": ["dòng cho người dùng đọc", ...]}` của vài bản gần nhất, lấy từ `THAY_DOI` trong `tram/tram.py`. Trung tâm chép nguyên khoá này khi đặt bản mới vào hộp thư. Bàn Việc coi nó là dữ liệu: chỉ lấy chữ, mỗi dòng tối đa 200 ký tự, tối đa mười dòng. Màn hình cập nhật bày những dòng của các bản mới hơn bản đang chạy; sau khi lên bản mới, trang nhắc một lần những gì mới từ bản người đó thấy lần trước.
- **Bản tối thiểu (B78, chỉ thêm).** Phiếu có thêm `toi_thieu`: số nguyên, bản Bàn Việc thấp nhất còn được dùng (lấy từ `TOI_THIEU` trong `tram/tram.py`, lần đầu là 131). Thiếu hay sai kiểu thì coi như 0. Bàn Việc chạy dưới số đó thấy phiếu là tự cập nhật ngay, không chờ cửa sổ rảnh; bước dừng vẫn chờ việc đang chạy xong. Thay hỏng thì trang hiện dải chặn có nút **Cập nhật ngay**, năm phút sau thử lại (bản thường là ba mươi phút). Trung tâm chép khoá này khi đặt bản vào hộp thư, đặt ngay không chờ mười lăm phút, và nêu ở mục Cần để ý bàn nào còn dưới mức đó.
- **Bản mới bắt buộc (B83, chỉ thêm).** Phiếu ghi `toi_thieu` bằng chính số bản vừa phát (`PHIEN_BAN`), không viết tay nữa: mọi bản thấp hơn đều phải lên. Bàn Việc xét bản mới ngay khi khởi động, khi cửa sổ vừa mở và khi vừa nối lại công ty, không chờ lượt mỗi phút; thay qua bước dừng, trang khoá bằng màn Đang cập nhật (ghi việc đang chờ). Cửa sổ đang mở từ trước thì đếm ngược 60 giây, không có Để sau. Hỏng thì thử lại sau một phút; ba lần hỏng thì thôi khoá, cho dùng tiếp, nửa giờ sau thử lại. Kênh bàn: câu trả lời `/ban/gui` có thêm `ban_moi` (số bản đang phát); bản đó chưa về trọn thì trang khoá "Đang tải bản mới" tối đa mười phút. `may-nay.json` có thêm `cap_nhat`: `{"ly", "hong", "moi"}`, `ly` thuộc `cho-viec`, `dang-thay`, `dang-tai`, `dem-nguoc`, `hong`, `cho-xet`; trung tâm chỉ lấy ba khoá đó, ghi lên thẻ bàn (chưa lên bản mới vì sao) và mục Cần để ý (bản vừa ra dưới mười phút thì chỉ báo bàn hỏng từ ba lần).
- **Có bản mới thì phải cập nhật mới dùng tiếp.** Bàn Việc xem mỗi phút. Thấy bản mới mà đang có cửa sổ mở thì trang che màn hình bằng một nút Cập nhật (cả ở màn hình đăng nhập), và máy chủ giao diện từ chối mọi thao tác khác với mã 409. Bấm một lần: Bàn Việc tự thay bản mới, chạy lại ngầm, trang tự tải lại; phiên đăng nhập được giữ qua lần thay (file `phien.tam` cạnh BanViec.exe chỉ chứa mã băm của mã phiên, đọc xong là xoá, quá ba phút không nhận). Không có cửa sổ nào mở và không trợ lý nào đang làm dở thì Bàn Việc tự thay luôn. Không thay được (thư mục không cho ghi) thì mở lại cho dùng tiếp và nửa giờ sau mời lại.
- Bàn tự kể là chưa thấy thư mục Chung thì trung tâm đặt bản mới vào `cap-nhat` ngay, không chờ mười lăm phút.
- **File tải về tự thay bản đã cài.** BanViec.exe được bấm chạy ở một chỗ không có `tram.json` nằm cạnh, trên máy đã có một Bàn Việc cài sẵn (đang chạy, hoặc có lối tự chạy lúc bật máy): nó dừng bản đã cài, chép chính mình đè lên, rồi chạy bản ở chỗ đã cài. Người dùng chỉ tải một file và bấm đúp.
- **Mã vấn đề Bàn Việc tự kể (`van_de`).** `may-nay.json` có khoá `van_de`: `[{"ma": "<mã>", "so": <số đếm>}, ...]`, những gì Bàn Việc tự kiểm thấy trên máy (`tram/suc_khoe.py`). Chỉ có mã và số đếm, không tên file, đường dẫn, Gmail hay mã thư mục. Trung tâm lấy nhiều nhất mười mục, chỉ nhận mã có trong `VAN_DE` (`van-phong/thienkhu/mien.py`; mã lạ bỏ qua, nên Bàn Việc mới kể mã mới được với máy chủ cũ), `so` không phải số nguyên thì tính là 1; mỗi mã thành một dòng Cần để ý của bàn đó. Bản 63 thêm bốn mã cho việc Bàn Việc tự cài Google Drive (mục 17c), chỉ thêm, các mã đã có giữ nguyên nghĩa:

| Mã | Khi nào | Dòng Cần để ý của người điều hành |
|---|---|---|
| `drive-can-quan-tri` | hộp xin quyền (UAC) bị từ chối, hay máy cần mật khẩu quản trị | chưa cài được Google Drive vì cần quyền quản trị máy |
| `drive-tai-hong` | tải bộ cài hỏng (mạng, chuyển hướng không phải HTTPS, quá cỡ, hết giờ) | chưa tải được bộ cài Google Drive |
| `drive-bo-cai-hong` | chữ ký không phải của Google LLC hay không hợp lệ; bộ cài thoát lỗi | bộ cài Google Drive tải về không có chữ ký của Google hay cài lỗi |
| `drive-chua-thay-ban` | có ổ Google Drive mà quá 24 giờ chưa thấy thư mục bàn | Google Drive trên máy đó chưa có thư mục bàn (quá một ngày) |
| `drive-loi-tat-lap` | thư mục bàn trên máy có mục mang tên thư mục bàn nằm ngay trong thư mục bàn hay một ngăn (lối tắt lặp) | thư mục bàn trên Drive có lối tắt đặt nhầm bên trong, máy đó mở thư mục bị lặp vòng |

Mã `drive-loi-tat-lap` thêm sau bốn mã trên, chỉ thêm. Từ bản Bàn Việc kể mã này (bản 68), `drive-chua-thay-ban` còn được kể khi thư mục bàn đã thấy qua lối tắt nhưng lối tắt chưa nằm ở ngay Drive của tôi quá 24 giờ; nghĩa với người điều hành không đổi: Drive của tôi trên máy đó chưa có thư mục bàn.

**Claude Code của máy (khoá `claude`, spec 025).** Bàn Việc tự cài Claude Code và kể tình trạng của nó trong một khoá mới của `may-nay.json`; chỉ thêm, các khoá đã có giữ nguyên nghĩa. Bàn Việc cũ không có khoá này; trung tâm cũ bỏ qua nó.

```json
"claude": {"co": true, "ban": "2.1.326", "dang_nhap": "khong", "cach": "none", "email": "", "xac_minh": "da", "buoc": "chua-dang-nhap", "loi": ""}
```

| Trường | Luật (Bàn Việc khi ghi, trung tâm khi đọc) |
|---|---|
| `co` | `true`/`false` kiểu bool; khác thì cả khoá `claude` bị bỏ |
| `ban` | `""` hay dạng `2.1.326` (ba nhóm số 1-4, 1-4, 1-6 chữ số) |
| `dang_nhap` | `co`, `khong`, `khong-ro` (lạ thì tính là `khong-ro`) |
| `cach` | `none`, `claude.ai`, `oauth_token`, `api_key`, `api_key_helper`, `third_party`, `khong-ro` (lạ thì `khong-ro`) |
| `email` | `""` hay một địa chỉ 3-120 ký tự, đúng một `@`, phần trước `@` 1-64 ký tự ASCII in được, phần sau 1-100 ký tự `[A-Za-z0-9.-]` có dấu chấm; không khoảng trắng, `<`, `>`, `"`, `'`, `\`, ký tự điều khiển; sai thì `""` |
| `xac_minh` | `da`, `chua`, `""` |
| `buoc` | `tim`, `kiem-may`, `tai`, `kiem-tep`, `cai`, `kiem-sau-cai`, `kiem-dang-nhap`, `dang-dang-nhap`, `san-sang`, `chua-dang-nhap`, `chua-kiem-duoc`, `tro-ly-nghi`, `loi-cai`, `khong-ho-tro`; lạ thì `""` |
| `loi` | `""` hay `mat-mang`, `bi-chan`, `mang-cham`, `sai-tep`, `o-day`, `cai-hong` |

- Trung tâm chỉ chép tám trường trên. Không có đường dẫn `claude.exe`, hạn đăng nhập, tổ chức, gói, phần trăm tải hay chữ nguyên văn của lệnh nào. Khoá `claude` dài tối đa 400 byte UTF-8; cả tệp vẫn dưới 8000 byte (Bàn Việc rút phần chẩn đoán khi quá 7500 byte, luôn giữ `phien_ban`, `may`, `thay`, `ly_do`, `chan_xoa`, `van_de`, `claude`). Khoá `claude` đổi (và `may-nay.json` được ghi lại ngay) khi một trong tám trường trên đổi; nó không đổi theo phần trăm tải. Trung tâm coi khoá `claude` còn mới theo đúng luật tuổi của cả `may-nay.json` (dưới nửa giờ), tính theo mốc sửa của chính lần mở đã đọc khoá đó.
- **Không có mã `van_de` nào cho Claude.** Tình trạng Claude chỉ đi trong khoá `claude`; Bàn Việc không kể mã nào về Claude trong `van_de`, trung tâm không thêm mã nào vào `VAN_DE`. Dòng Cần để ý về Claude (mức thấp, chỉ nêu tên bàn) do trung tâm tự suy từ khoá `claude` và dấu đã cấp Claude (mục 17e).
- **Email Claude** là tài khoản Claude đang đăng nhập trên máy. Đây là chỗ duy nhất nó rời máy nhân viên: `may-nay.json` → máy chủ → trang điều hành, và trang chỉ thấy khi người xem đã đăng nhập trang điều hành (hay trang chưa đặt mật khẩu). Nó không vào bản trạng thái chung, `ban-nay.json`, nhật ký, báo cáo, tin thông báo hay cửa MCP. Email Claude khác Gmail chuẩn của bàn thì trung tâm chỉ cảnh báo, không chặn. Mục 17d không đổi nghĩa: Gmail chuẩn đi xuống, trung tâm gửi nó trong `tai_khoan_google.gmail` của `ban-nay.json` và Bàn Việc không ghi nó vào tệp nào trong hộp thư; email Claude đi lên, Bàn Việc kể nó trong khoá `claude` của `may-nay.json`.
- Mẫu: `tests/mau-hop-thu/_hop-thu/may-nay.json`.

**Bàn Việc quay về bản cũ (khoá `quay_ve`, spec 027).** Một khoá mới của `may-nay.json`; chỉ thêm, các khoá đã có giữ nguyên nghĩa. Trung tâm cũ bỏ qua nó; Bàn Việc cũ không ghi nó.

```json
"quay_ve": {"tu": 70, "ve": 69, "luc": 1795000180}
```

- **Ai ghi, khi nào.** Bàn Việc ghi khi vừa quay về từ bản `tu` (bản mới chưa chạy được trên máy đó) và đang chạy đúng bản `ve`. Lên được bất kỳ bản nào khác thì thôi ghi. `luc` là lúc quay về (giây). Không có mã băm, đường dẫn, tên người hay tên máy trong khoá này.
- **Ai đọc.** Chỉ trung tâm, qua `hop_thu.may_nay_quay_ve`. Nhận khi đủ cả: tệp không quá 8000 byte; `quay_ve` là đối tượng; `tu`, `ve` là số nguyên (không phải `true`/`false`) trong 1..99.999 và `tu > ve`; `ve` bằng `phien_ban` của cùng tệp; `luc` là số nguyên lớn hơn 0 (không so với đồng hồ máy chủ). Sai bất kỳ điều nào thì như không có khoá. Trung tâm chỉ lấy `tu` và `ve`, không đọc khoá nào khác trong `quay_ve`.
- **Hai cách đọc.** Còn mới (tệp sửa trong nửa giờ, như mọi khoá khác của `may-nay.json`) cho việc cần biết bàn đang sống; và tới 7 ngày theo giờ sửa tệp cho dòng Cần để ý "Bàn X đã quay về bản N-1 (bản N chưa chạy được trên máy đó).", để dòng không mất khi máy bàn tắt qua đêm rồi bị báo lại mỗi sáng. Quá 7 ngày thì dòng tự mất.
- **Quay về là khôi phục bản đã có trên máy, không đổi nghĩa "không bao giờ nhận bản số nhỏ hơn".** Bàn Việc không nhận bản số nhỏ hơn từ `Chung\Claude\tram` hay `cap-nhat`; nó chỉ chạy lại bản trước đã cài sẵn trên chính máy đó khi bản mới không lên được.
- Mẫu: `tests/mau-hop-thu/_hop-thu/may-nay-quay-ve.json` (mẫu cũ `may-nay.json` giữ nguyên, không có khoá này).

**Chờ cập nhật vì đang mở (khoá `cho_cap_nhat`, B60).** Một khoá mới của `may-nay.json`; chỉ thêm, các khoá đã có giữ nguyên nghĩa. Bàn Việc ghi `"cho_cap_nhat": true` khi đã có bản mới hợp lệ mà cửa sổ Bàn Việc đang mở (trang hỏi trạng thái trong 30 giây qua), nên chưa tự thay; không có thì không ghi khoá. Trung tâm chỉ nhận đúng `true` (`hop_thu.may_nay_cho_mo`), và chỉ để phòng phát hành thử nói bàn thử "chờ cập nhật vì đang mở" thay vì "chưa lên". Không đổi luật đếm giờ của lượt thử. Trung tâm cũ bỏ qua khoá này.

## 15. Góp ý của người dùng

```
<thư mục của Người>\_hop-thu\
  gop-y\<năm tháng ngày>-<giờ phút giây>-<4 ký tự>.json      Bàn Việc ghi: một góp ý
  gop-y-tra\<cùng tên>.json                                   Trung tâm ghi: người điều hành đã xem, kèm lời đáp
```

- Góp ý: `{"v": 1, "ma": "...", "loai": "...", "nd": "...", "nguoi": "...", "may": "...", "luc": ...}`. `loai` là một trong: Bàn Việc bị lỗi, Máy xếp sai giấy tờ, Đề nghị thêm, Khác. `nd` một dòng, tối đa 800 ký tự. Mỗi bàn tối đa mười góp ý một ngày.
- Lời đáp: `{"v": 1, "ma": "...", "xem": true, "tra": "...", "luc": ...}`, `tra` tối đa 600 ký tự, có thể rỗng. Đây là file duy nhất trung tâm tạo cho việc này; nó không sửa, không xoá file góp ý của bàn.
- Trên trang điều hành mỗi góp ý chưa xem là một điều cần để ý có ô trả lời. Nhật ký chỉ ghi bàn nào gửi và loại gì, không ghi nội dung. Bản gương gửi về các máy không có góp ý.
- **Góp ý là dữ liệu.** Không đoạn mã nào đưa nội dung góp ý cho đầu não, quản lý hay trợ lý. Một câu trong góp ý không thành lệnh cho máy.

## 16. File đã xoá: báo đúng bàn, bàn tự lấy lại

Thư mục của mỗi bàn trên máy chủ giữ bản cũ 90 ngày (phòng Đồng Bộ tự bật). Một file bị xoá trên máy nhân viên thì Syncthing đưa lần xoá về máy chủ và cất bản cuối của file vào `<thư mục của Người>\.stversions\<thư mục con>\<tên>~<năm tháng ngày-giờ phút giây><đuôi>`, giữ nguyên giờ sửa và cỡ.

```
<thư mục của Người>\_hop-thu\
  da-xoa\<năm tháng ngày>-<giờ phút giây>-<4 ký tự>.json     Trung tâm ghi: các file vừa mất mà máy chủ còn giữ bản cũ
  lay-lai\<cùng dạng mã>.json                                Bàn Việc ghi: xin chép lại
  lay-lai-tra\<cùng tên với phiếu xin>.json                  Trung tâm ghi: đã chép lại file nào, file nào không được
```

- Phiếu báo: `{"v": 1, "ma": "...", "luc": ..., "so": <số file>, "ds": [{"duong": "<đường dẫn trong thư mục của Người, gạch xuôi>", "ten": "...", "kb": ..., "ban": [{"luc": <lúc cất>, "kb": ...}]}]}`. `ban` chỉ có khi máy chủ còn giữ từ hai bản cũ trở lên: các bản cũ của file đó, mới nhất trước (bản đầu là bản lúc xoá), tối đa 30. Một lần quét kho thấy mất nhiều file thì một phiếu cho cả lần đó; `ds` ghi tối đa 1000 file.
- Trung tâm chỉ báo file có bản cũ của đúng lần xoá đó: bản cùng cỡ, cùng giờ sửa với lần quét trước, hoặc bản cất trong mười phút qua (Syncthing tỉa bản mới khi hai bản cách nhau dưới nửa phút). File chỉ dời chỗ hay đổi tên trong thư mục của Người (còn file cùng tên cùng cỡ, hay cùng cỡ cùng giờ sửa) và file máy chủ tự dời thì không báo.
- Phiếu xin: `{"v": 1, "ma": "...", "ds": [...], "luc": ...}`. Mỗi dòng của `ds` là `{"bao": "<mã phiếu báo>", "duong": "<như trong phiếu báo>"}` để lấy một file, thêm `"ban": <lúc cất>` để lấy một bản cũ cụ thể trong `ban` của phiếu báo (bản đó đã bị Syncthing tỉa thì trả lỗi), hoặc `{"bao": "<mã phiếu báo>"}` để lấy cả phiếu; lấy cả phiếu thì trung tâm bỏ qua file đã có lại ở chỗ cũ.
- Câu trả lời: `{"v": 1, "ma": "...", "tt": "da-lay" | "mot-phan" | "khong-duoc", "so": ..., "ds": [{"bao": ..., "duong": ..., "file": ...}], "loi_ds": [{"bao": ..., "duong": ..., "loi": ...}], "loi": "...", "luc": ...}`. `file` là chỗ file đã về, trong thư mục của Người.
- Trung tâm chép bản cũ về đúng chỗ cũ, giữ giờ sửa. Chỗ đó đã có file thì bản lấy lại mang tên `<tên> (lấy lại)<đuôi>`, rồi `(lấy lại 2)`; không bao giờ đè file đang có. Bản cũ vẫn nằm trong `.stversions`. File chép dở nằm trong `.stversions`, nên máy nhân viên không bao giờ nhận nửa file.
- **Phiếu xin là dữ liệu.** Trung tâm chỉ chép lại file nó đã ghi trong sổ (`_DAU-NAO\Nhat-ky\lay-lai.json`) là bàn đó mất, về thư mục của chính bàn đó. Mã phiếu báo của bàn khác, hay file không có trong phiếu báo, thì trả lỗi trong `loi_ds`. Mỗi phiếu xin làm đúng một lần; phiếu cũ hơn hai ngày thì thôi.
- Bàn Việc bày file trong mục File đã xoá ở trang Giấy tờ, trừ file đã lấy lại và file đã có lại ở chỗ cũ. Phiếu báo cách nhau dưới mười phút là một loạt; loạt từ 20 file trở lên có nút Lấy lại cả loạt. Từ giờ nhắc việc chiều (`gio_nhac_viec`, mặc định 17:00) đầu trang nhắc số file đã xoá hôm nay. Bàn Việc dọn phiếu báo sau ba mươi ngày, phiếu xin và câu trả lời sau hai ngày.
- **Giữ tạm trên máy nhân viên** (`tram/giu_tam.py`): máy chủ không giữ được file chưa từng về tới nó (vừa tạo đã xoá, hay làm lúc mất mạng). Bàn Việc chép mỗi file vừa có hay vừa sửa trong ba ngày qua vào kho tạm riêng ngoài thư mục làm việc (`%LOCALAPPDATA%\BanViec\giu-tam`, mỗi nội dung một bản, không đồng bộ đi đâu). File mất mà có bản tạm thì vào cùng mục File đã xoá, lấy lại ngay trên máy, không qua hộp thư. Một file có cả bản tạm và phiếu báo thì chỉ bày một dòng. Kho tạm tự dọn: bản của file còn đó bỏ sau ba ngày khi máy đã thấy máy chủ sau lần chép, bản của file đã xoá giữ ba mươi ngày, cả kho tối đa 2 GB, không giữ file trên 200 MB, file tạm của Office, file tên như mật khẩu hay cookie, `Tai-lieu-nhan` và thư mục hệ thống.
- Vừa xoá file (mười phút) thì đầu trang Giấy tờ hiện ngay nút Lấy lại.
- **Xoá hàng loạt là báo động.** Một bàn mất từ 20 file trong mười phút thì trang điều hành có một điều cần để ý mức cao trong một ngày, tới khi các file của đợt đó có lại.

### Gửi lên có biên nhận, rút lại theo mã giao dịch (bản 59; bản 48 rút theo đường dẫn)

Quy tắc ở `van-phong/thienkhu/giao_dich.py`, máy chủ ở `van-phong/thienkhu/may_chu/lay_lai.py`, Bàn Việc ở `tram/hop_gui.py`.

- **Phiếu gửi.** Mỗi file Bàn Việc đưa vào `Gui-len` (Gửi ngay, tự gửi 16:30, thả file vào trang) là một giao dịch: `_hop-thu\gui-len\<mã>.json` `{"v":1,"ma":"<năm tháng ngày-giờ phút giây-8 ký tự>","duong":"<trong Gui-len, gạch xuôi>","sha256","size","luc"}`. File y hệt bản đã gửi cùng tên thì dùng lại giao dịch đó.
- **Biên nhận.** Máy chủ thấy file ở đúng chỗ, đủ cỡ, đúng sha256 (hay một bản cũ trong `.stversions` đúng sha256, khi bàn đã sửa đè) thì ghi `_hop-thu\bien-nhan\<mã>.json` `{"v":1,"ma","tt":"nhan","luc"}`. Mười phút sau phiếu mà chỗ đó vẫn là nội dung khác thì `"tt":"khac"`. Chưa có biên nhận thì Bàn Việc ghi "đang chờ máy chủ nhận", không bao giờ ghi là máy chủ đã nhận.
- **Phiếu rút lại** `rut-lai\<mã>.json`: `{"v":2,"ma","luc","ds":["<đường dẫn>"],"gd":"<mã giao dịch>","sha256","luc_gui","cu":[{"gd","sha256"}]}`. File đã sửa sau khi gửi thì Bàn Việc lập giao dịch mới cho nội dung đang có và kể các giao dịch cũ trong `cu`.
- **Máy chủ thu hồi gì.** Chỉ trong thư mục của chính bàn đó, chỉ khi `may-nay.json` có `"chan_xoa": true`. Chuỗi của lần rút: giao dịch xin rút, giao dịch cũ hơn cùng chỗ chưa bị rút, các mã trong `cu`. Thu hồi: file ở chỗ đó khi nội dung là của chuỗi (hay là bản bàn sửa sau lúc xin rút); bản cũ trong `.stversions` của chỗ đó khi nội dung là của chuỗi hay cất sau lúc máy chủ ký biên nhận; bản trong `Luu-tru` mà sổ nguồn (bảng `nguon` của sổ tìm kiếm) ghi chép từ chỗ đó và nội dung là của chuỗi. Bản `Luu-tru` chép trước bản 59 chỉ thu hồi khi chắc chắn: cùng mã băm, mang tên rõ ràng của file đó, vào sổ sau file đó, và không có file nào khác giống hệt có trước nó. Mã băm không đứng một mình: file giống hệt của bàn khác ở chỗ khác, không bị đụng.
- **Không xoá.** Mọi bản thu hồi dời vào khu cách ly ngoài kho, `C:\Kho-cach-ly\<bàn>\<mã giao dịch>\{gui-len,ban-cu,luu-tru}\...`, kèm `so.json` ghi từng bản từ đâu tới, lúc nào (`cach_ly` trong `cau-hinh.json` đổi được chỗ, nhưng phải cùng ổ đĩa với kho: máy chủ dời bằng một lần đổi tên, không chép rồi xoá, nên khu cách ly ở ổ khác thì lần rút lại báo lỗi và bản cũ nằm nguyên chỗ). Sổ tìm kiếm không quét chỗ đó, đầu não chỉ đọc trong kho nên không mở được, Syncthing không đưa đi. Dòng trong sổ tìm kiếm, mẫu xếp tay mồ côi, và dòng trong phiếu báo xoá được bỏ.
- **Câu trả lời** `rut-lai-tra\<mã>.json`: `{"v":2,"ma","gd","tt":"da-rut"|"cho"|"khong-duoc","ds":[{"duong","gd","gui","ban_cu","luu"}],"loi","luc"}`. Chỉ `da-rut` khi máy chủ đã thấy và dời đúng nội dung của giao dịch xin rút. File chưa tới (đồng bộ dở) thì `cho`: lệnh thu hồi đã ghi, chỗ đó ra khỏi sổ tìm kiếm ngay, file tới là vào khu cách ly, và máy chủ ghi lại câu trả lời thành `da-rut`.
- **Canh ba mươi ngày.** Nội dung của chuỗi tới lại chỗ đó (đồng bộ muộn) thì máy chủ cách ly ngay và báo người điều hành. Bàn Việc không đặt file mới vào tên vừa rút lại trong ba mươi ngày (thêm (2) vào tên).
- Có câu trả lời `da-rut` thì Bàn Việc chuyển file từ `Gui-len` về `<Gửi lên máy chủ>\_Đã rút lại` (không xoá, không tự gửi lại). Bàn Việc dọn phiếu gửi và biên nhận sau ba mươi lăm ngày.
- Bàn Việc trước bản 59 gửi `{"v":1,"ds":[...]}`: máy chủ coi nội dung đang ở chỗ đó là bản phải thu hồi, cùng quy tắc trên; máy chủ chưa có file thì trả `khong-duoc`, không báo xong.

## 17. Google Drive được chia sẻ cho nhiều bàn: mỗi mục một bàn kéo

Bàn Việc nối Google Drive của người dùng (`tram/drive_ban.py`) kéo Drive của tôi về `Google-Drive\Cua-toi`. Mục trong Được chia sẻ với tôi thì nhiều bàn có thể cùng thấy (người nghỉ việc share cho cả B và C), nên trung tâm chia, để máy chủ chỉ giữ một bản.

- **Chỉ bàn được bật** (bản 58, từ 19/11/2026). Nhân sự làm thẳng trên Drive công ty và máy chủ tự kéo (§17a), nên lối này chỉ còn cho việc bàn giao tài liệu người nghỉ việc. `cau-hinh.json` `drive_ban_giao` = `["<tên bàn>", ...]` (hay một tên); mặc định không bàn nào. Mỗi phút trung tâm ghi `_hop-thu\drive-ban-giao.json` = `{"v": 1, "duoc": true|false}` cho mọi bàn (chỉ khi đổi, rồi đẩy hộp thư đi). Bàn Việc thiếu file hay `duoc` không phải `true` thì ẩn khối Google Drive của tôi, không nối, không kéo, vòng nền không chạy, không gửi phiếu, kể cả máy đã nối từ trước (lần đăng nhập để nguyên, không dùng). Phiếu của bàn không được bật thì trả lời `{"cua_ban": [], ..., "duoc": false}` và không ghi gì vào sổ, nên Bàn Việc bản cũ cũng không kéo gì.
- **Không lấy lại Drive công ty.** Mục (trong `ds`, `cua_toi` hay theo link) mang mã của thứ phòng Tài Liệu Drive đã kéo về kho công ty (chính thư mục đã chọn, thư mục con, file: `TaiLieuDrive.ma_cong_ty()`) thì vào `bo_qua`, không bao giờ lấy qua lối này: không có bản thứ hai, tài liệu đã rút không quay lại. File đi lối này nằm trong thư mục của bàn (`Google-Drive`) và `Luu-tru\_Drive-chung`, không bao giờ vào `Luu-tru\_Drive` hay `drive_chung`, nên không thành tài liệu đã duyệt của công ty. `drive_chu` bỏ qua `@gmail.com`, `@googlemail.com` (khớp mọi tài khoản); `chon_chu` phải là một email, không nhận cả tên miền.

- Phiếu: `drive-chung\<mã>.json` = `{"v": 1, "ma": "...", "ds": [{"id": "<mã Drive>", "ten": "...", "muc": <là thư mục>, "chu": "<email chủ sở hữu, rclone lsjson -M>"}], "cua_toi": [{"id": "<mã Drive>", "duong": "<đường dẫn trong Drive của tôi>"}], "chon_chu": ["<email người dùng bấm Lấy>"], "luc": ...}`. `ds`: các mục ở tầng đầu của Được chia sẻ với tôi (tối đa 2000). `cua_toi`: mọi thư mục trong Drive của tôi, không kể lối tắt (tối đa 20000). Bàn Việc gửi khi một trong hai danh sách đổi, hay mỗi ngày một lần. Trung tâm đọc phiếu tới 8 MB.
- Trả lời: `drive-chung-tra\<cùng tên>.json` = `{"v": 1, "ma": "...", "cua_ban": ["<mã Drive>"], "ban_khac": [{"id", "ten", "ban"}], "thu_muc": {"<mã Drive>": "<tên thư mục>"}, "chu_duoc": ["<email hay @tên-miền>"], "chu_cty": ["<phần do cau-hinh.json chọn>"], "cua_toi": <bàn này được lấy Drive của tôi>, "bo_qua": [{"ten", "chu"}], "luc": ...}`.
- **Chỉ lấy phần được giao lại.** Trung tâm chỉ nhận mục trong `ds` mà `chu` đúng một tài khoản được chọn: `chon_chu` của chính bàn đó (người dùng bấm Lấy cạnh tài khoản trên Bàn Việc; chỉ áp cho bàn đó; trung tâm ghi sự kiện `drive_chia` khi bàn chọn hay thôi), hay `drive_chu` của `cau-hinh.json` cho cả công ty (email; `@tên-miền` là cả tên miền), đọc lại mỗi phiếu. Bàn Việc kể mọi tài khoản đã chia sẻ cho bàn (`nguoi_chia`, theo `chu` của `ds`) để người dùng chọn, không ai phải biết trước email. Gửi phiếu xong Bàn Việc chờ câu trả lời của chính phiếu đó (tới hai phút) rồi lấy luôn. Mục khác vào `bo_qua`: không vào sổ, không ai được xem. Chưa chọn tài khoản nào thì không nhận mục nào. `cua_toi` của phiếu chỉ được nhận khi `drive_cua_toi` bật cho bàn đó (`true` hay danh sách tên bàn); Bàn Việc chỉ kéo Drive của tôi khi câu trả lời mới nhất có `"cua_toi": true`.
- Mã nào bàn nào báo trước thì bàn đó giữ. Bàn giữ mà bảy ngày không báo lại mục đó thì mục đó giao cho bàn báo kế tiếp (tên thư mục giữ nguyên). Sổ chia nằm ở `_DAU-NAO\Nhat-ky\drive-chia-se.json`; ai được xem thêm, ai nhận giữ thay đều ghi sự kiện `drive_chia`.
- **Người sở hữu được ưu tiên.** Thư mục nằm trong `cua_toi` của một bàn đã có bản trên máy chủ (trong `Google-Drive\Cua-toi` của bàn đó), nên đồng nghiệp được chia sẻ chính thư mục ấy hay một thư mục con thì không kéo thêm: mục đó vào `ban_khac`, đồng nghiệp xem bản của người sở hữu. Bàn khác đang giữ mục đó thì thôi giữ từ lần báo sau. Mục vừa ở `cua_toi` vừa ở `ds` của cùng một bàn (thư mục kiểu cũ "thêm vào Drive của tôi") thì không vào `cua_ban` lẫn `ban_khac`: đã kéo cùng Drive của tôi. Thư mục không còn trong `cua_toi` mà chưa ai xem thì bỏ khỏi sổ; đã có người xem thì giữ (bản trên máy chủ vẫn còn).
- Bàn Việc chỉ kéo mục mình giữ, mỗi mục vào thư mục riêng `Google-Drive\Duoc-chia-se\<thu_muc>` (tên do trung tâm đặt, kèm sáu ký tự cuối của mã: hai mục trùng tên không đè nhau, đổi tên trên Drive không sinh bản mới), và dùng câu trả lời mới nhất; mục chưa có câu trả lời thì lượt sau mới kéo. Bàn Việc giữ câu trả lời mới nhất, dọn phiếu và câu trả lời cũ hơn hai ngày.
- **Nhìn để lấy.** Mọi bàn từng báo một mục (tức là được chia sẻ mục đó trên Drive) được xem bản trên máy chủ mãi về sau, kể cả khi tài khoản Drive của người chia sẻ đã đóng. Trung tâm gửi `thu-muc-chung\<mã>.json` = `{"v": 1, "ma", "luc", "muc": [{"id", "ten", "ban": "<bàn giữ bản>", "ds": [{"duong", "kb", "luc"}]}]}` khi danh mục đổi (xem lại mỗi phút); Bàn Việc dùng bản mới nhất, dọn bản cũ. Bấm Lấy về: `xin-chung\<mã>.json` = `{"v": 1, "ma", "id", "duong", "luc"}` (một file) hay `{"v": 1, "ma", "id", "thu_muc", "luc"}` (cả một thư mục, `""` là cả mục); trả lời `xin-chung-tra\<cùng tên>.json` = `{"tt": "da-giao", "file"}` (cả thư mục thì `"file"` là thư mục trong `Tai-lieu-nhan`, kèm `"so"`: số file) hay `{"tt": "khong-duoc", "loi"}`. Cả thư mục giữ nguyên cây thư mục trong `Tai-lieu-nhan\<tên thư mục>` (đã có thì thêm số). Trung tâm đưa file bằng liên kết cứng tới bản máy chủ giữ (cùng ổ: tức thì, không tốn chỗ), không được thì chép; trả lời mọi phiếu đang chờ, cũ trước, mỗi lượt tới ba mươi giây. Trung tâm chép file vào `Tai-lieu-nhan` của bàn xin (trùng tên thì thêm số), chỉ khi bàn đó được xem mục đó và file nằm trong bản của đúng mục đó.
- **Máy chủ là chủ bản.** Mỗi phút trung tâm đưa mọi file của các mục được chia sẻ vào `Luu-tru\_Drive-chung\<tên thư mục>` (chỉ nằm trên máy chủ, không đồng bộ đi đâu) bằng liên kết cứng tới file Syncthing đưa về: không tốn thêm chỗ, và khi người giữ xoá file trên máy mình (hay file đã mất trên Drive) thì bản máy chủ vẫn còn. File sửa thì nhận bản mới; chỉ thêm, không bao giờ xoá. Danh mục `thu-muc-chung`, nút Lấy về và ô xin giấy tờ đọc bản này (khu `chia` trong sổ tài liệu; trùng nội dung với bản trong thư mục nhân viên thì gộp làm một).
- **Không ai duyệt file chung.** Phiếu xin giấy tờ thường (`xin`) mà tài liệu khớp nằm trong bản máy chủ giữ của một mục người xin được chia sẻ (`Google-Drive\Duoc-chia-se\<thu_muc>` của bàn giữ, hay thư mục được chia sẻ trong `Google-Drive\Cua-toi` của người sở hữu) thì giao thẳng, như file của chính mình. Người không được chia sẻ mục đó thì như cũ. Từ 19/11/2026: bàn tự báo mình được chia sẻ mục nào (máy chủ không hỏi được Drive), nên giấy tờ nhạy cảm trong mục đó (lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý, thư mục mật hay riêng; theo mục đã xếp hay theo tên file và thư mục) vẫn phải người điều hành duyệt, trừ khi bàn đó được giao đúng mục ấy trong `phan_quyen`; Lấy về trong danh mục không đưa thẳng những file này mà báo gõ tên vào ô Xin tài liệu. File chương trình và kịch bản chạy được (`.exe`, `.bat`, `.js`, `.msi`...) không vào sổ, không vào danh mục, không giao cho bàn nào.
- Kéo một chiều: người khác sửa hay thêm file trên Drive thì lượt kéo sau đưa bản mới về; sửa bản trong `Google-Drive` trên máy không đẩy ngược lên Drive.

- **Chọn theo link** (bản 45): người dùng dán link thư mục (hay file) được giao lại; phiếu kèm `chon_link` (mã Drive). Mục theo link không nằm trong Được chia sẻ với tôi thì Bàn Việc hỏi Drive nó là thư mục hay file rồi thêm vào `ds`. `cau-hinh.json` `drive_link` (một link hay danh sách) là link công ty đặt sẵn. Có link (của công ty hay của bàn) thì máy chủ chỉ cho lấy đúng các mã đó, không xét chủ sở hữu, không lấy Drive của tôi; câu trả lời có `"theo_link": true`.
- **Chuyển xong thì thôi lấy từ Drive** (bản 44): mỗi phiếu `drive-chung` kèm `sach`, mã các mục bàn đó kéo trọn (không lỗi) ở lượt trước. Mọi mục được giao lại (không tính Drive của tôi) đều đã có bàn báo trọn thì máy chủ chốt (`drive-chia-se.json`, khoá `xong`), báo người điều hành; từ đó câu trả lời có `"xong": true`, `cua_ban` rỗng, `cua_toi` false: không bàn nào kéo nữa, bản đã kéo vẫn giữ. Dán link Drive chỉ giao bản đã có trên máy chủ. Từ 19/11/2026 máy chủ vẫn kéo thư mục Drive của công ty (§17a) dù đã chốt: Drive công ty là chỗ nhân sự làm việc hằng ngày. `cau-hinh.json` `drive_xong`: `true` chốt tay, `false` cứ lấy tiếp; không đặt thì máy tự chốt.

## 17a. Nhân sự làm trên Google Drive của công ty (từ 19/11/2026)

Công ty cấp cho mỗi nhân sự một tài khoản Gmail thường. Một tài khoản Gmail của công ty làm chủ thư mục công ty trên Drive (ví dụ `Bảo Long Scrap`); trong đó mỗi người một thư mục con, chia sẻ quyền Người chỉnh sửa cho đúng Gmail của người đó (tắt "Người chỉnh sửa có thể thay đổi quyền và chia sẻ"). Nhân sự tạo, sửa file trong thư mục của mình.

Cách dựng khuyên dùng (có bước duyệt):

```
Công ty/
  01_LamViec_NhanSu/        mỗi người một thư mục con, đặt đúng tên bàn (NhanvienA, Cuong...)
                            người đó: Người chỉnh sửa; người duyệt của họ: Người xem hay Người nhận xét
  02_BaoCao_DaDuyet/        mọi người: Người xem; người duyệt: Người chỉnh sửa (thư mục con mình phụ trách)
    BaoGia/  HopDong/  BaoCao/ ...
```

- Duyệt: người duyệt bấm "Tạo bản sao" để đưa bản đã duyệt vào `02_BaoCao_DaDuyet`, không kéo file gốc vào (file gốc thuộc tài khoản người làm, người đó vẫn sửa, xoá được). Bản sao thuộc tài khoản người bấm, nên Gmail công ty bấm, hay người duyệt chuyển quyền sở hữu bản sao cho Gmail công ty. Sửa: người làm sửa bản của mình, người duyệt thay bản sao. Thôi dùng: người duyệt xoá bản sao.
- Máy chủ: chọn hai thư mục `Công ty/01_LamViec_NhanSu; Công ty/02_BaoCao_DaDuyet` (chọn cả `Công ty` thì thư mục con đầu tiên là `01_LamViec_NhanSu`, không phải tên người, nên bản làm việc không có chủ). `cau-hinh.json` `drive_chung` = `["02_BaoCao_DaDuyet"]`.

- **Máy chủ kéo.** Phòng Tài Liệu Drive đăng nhập một lần bằng tài khoản chủ (chỉ đọc), người điều hành chọn thư mục công ty. Trong giờ làm máy kéo lại mỗi vài phút, một chiều, không bao giờ xoá; bản bị sửa chuyển vào `Luu-tru\_Drive-cu\<ngày>` (mỗi ngày một bản cũ); Docs, Sheets, Slides thành .docx, .xlsx, .pptx.
- **Của ai.** File trong `Luu-tru\_Drive\<thư mục công ty>\<thư mục con>\...` là của bàn trùng tên thư mục con (không kể dấu, hoa thường, dấu cách: `Nhân viên A` là bàn `NhanvienA`), hay của bàn ghi trong `cau-hinh.json` `drive_ban` = `{"<tên thư mục con>": "<bàn>"}`. Có chủ thì quyền như file trong thư mục của bàn đó (§18): chủ thấy, bàn khác không thấy nếu không được giao mục đó. Đổi `drive_ban` thì lượt quét sau đổi chủ, file không cần đổi.
- **Tên theo mã thư mục** (từ 19/11/2026). Người chỉnh sửa đổi được tên thư mục của mình, nên tên không phải bằng chứng. Trước mỗi lượt kéo máy liệt kê thư mục con kèm mã Drive (`rclone lsjson --dirs-only`) và ghim tên lúc thấy mỗi mã lần đầu (`_so.json` khoá `ghim` = `{<thư mục ở kho>: {<mã>: {goc, ten}}}`). Chủ và `drive_chung` tính theo tên ghim (`goc`): thư mục bị đổi tên thì file trong đó vẫn của bàn cũ, đổi thành tên thư mục chung cũng không thành chung. Đổi tên thì Cần để ý báo mức vừa kèm nút Nhận tên mới (lệnh phòng `nhan-ten`: ghim lại theo tên đang có). Hai thư mục cùng tên (không kể dấu, hoa thường) thì file trong đó không của bàn nào và Cần để ý báo cho tới khi đổi tên một cái. Thư mục không còn trên Drive thì bản đã kéo về theo tên trên ổ.
- **Thư mục chung trên Drive.** `cau-hinh.json` `drive_chung` = `["02_BaoCao_DaDuyet", ...]`: tên một thư mục đã chọn (mọi thứ bên trong đều chung) hay một thư mục con ngay dưới thư mục đã chọn (theo tên ghim). Chia sẻ quyền Người xem cho mọi người, chỉ người duyệt sửa. Mọi bàn thấy và lấy thẳng file trong đó, trừ giấy tờ nhạy cảm.
- **Xoá trên Drive.** Gmail thường: người tạo file vẫn xoá được file của mình. Mỗi lượt máy so mã Drive với lượt trước; thư mục con mất từ 5 file trong 24 giờ (bị xoá hay chuyển ra ngoài) thì Cần để ý báo mức vừa, kèm tên thư mục con. Lượt đầu và lượt cả thư mục biến mất (sai quyền, đổi tên gốc) không tính.
- **Kho đã rút** (từ 19/11/2026). Kho máy chủ theo đúng những gì đang có trên Drive. Sau mỗi lượt kéo và liệt kê đều xong, file ở `Luu-tru\_Drive\<thư mục>` mà Drive không còn (bị xoá, đổi tên, chuyển ra ngoài, người duyệt xoá bản đã duyệt) được chuyển sang `Luu-tru\_Drive-rut\<ngày>\<thư mục>\...` (trùng tên thì thêm số): vẫn giữ, không vào mục lục, không bàn nào tìm ra, không thành hồ sơ. Một lượt định rút từ 20 file và từ 20% số file đang giữ của thư mục đó, hay Drive trả về thư mục rỗng, thì không rút gì: `_so.json` khoá `rut_cho`, Cần để ý báo mức vừa kèm nút Rút theo Drive (lệnh phòng `rut`: lượt kéo kế rút cả khi nhiều). Mỗi lần rút ghi một dòng nhật ký (chỉ số file). Lấy lại: chép file từ `_Drive-rut` lên Drive.
- **File chạy được không về máy chủ.** Lệnh kéo và lệnh liệt kê có `--exclude "*.{exe,bat,js,msi,...}" --ignore-case` theo `tai_lieu.DUOI_CHAY` (cùng danh sách mục lục bỏ qua): file đó không nằm trên máy chủ, không có mã trong `_ma.json` nên dán link cũng không lấy.
- Giấy tờ nhạy cảm, file tạm theo đúng luật của mục lục (§10, §18).

## 17b. Ba ngăn, kệ đã duyệt và hồ sơ của từng bàn (bản 60, từ 20/11/2026)

Thêm vào mục 17a, không đổi gì đã có. Máy chủ vẫn chỉ đọc Drive: không di chuyển, đổi tên hay xoá file của nhân sự.

**Máy chủ gửi cho từng bàn.** `ban-nay.json` trong hộp thư của bàn có thêm hai khoá; Bàn Việc 59 bỏ qua chúng.

- `drive`: `{"tep": [...], "nhac": [...], "ke": [...]}`, tính từ bảng mã của lượt kéo gần nhất (`_ma.json`) và sổ mốc `Luu-tru\_Drive\_nhac.json`.
  - `tep`: file của chính bàn đó trong `01_LamViec_NhanSu/<bàn>`: `{"ma": mã Drive, "ten", "ngan": "lam" | "cho" | "xong" | "" (nằm ngoài ba ngăn), "duong", "tu"}`. `tu` là lúc máy chủ thấy file ở chỗ đó lần đầu, tính theo mã nên đổi tên không mất mốc; kéo sang ngăn khác thì tính lại.
  - `nhac`: lời nhắc cho bàn đó: `{"ma", "loai": "ngan" | "ten" | "cho", "cau"}` (nằm ngoài ba ngăn; tên chưa theo luật `Loai_DoiTac_Ngay`, cho thêm phần ở giữa; ở `2_ChoDuyet` quá 3 ngày).
  - `ke`: file trong `02_BaoCao_DaDuyet` mà `drive_chung` ghi là chung: `{"ma", "ten", "nhom", "tu"}`. Máy chủ chỉ ghi ngày, không suy ra bản nào đang có hiệu lực.
  - Mỗi danh sách nhiều nhất 300 mục, mới nhất trước. Không có file của bàn khác.
- `giao_dien`: `"moi"` khi tên bàn nằm trong `giao_dien_moi` của `cau-hinh.json`. Chỉ bàn có cờ này (và không phải bàn kế toán) mới được Bàn Việc 60 đưa trang mới; người dùng không tự bật được. Giao diện cũ luôn có ở `/cu`.
  - Từ 11/2026 (thêm, không đổi gì đã có): bàn có tên rõ trong `drive_chi_ban` cũng có cờ, trừ bàn kế toán và bàn được ghi rõ tắt. Trần `drive_chi_ban` đọc đúng luật của phòng Drive (chuỗi đơn là danh sách một bàn). Chỉ bật được khi tên trong `drive_chi_ban` trùng tên thư mục bàn trong `Nhan-vien` (so theo NFC); thư mục trên Drive khác tên bàn (ghép qua `drive_ban`, hay khác dấu như `Cuong` với `Cường`) thì vẫn ghi tên bàn vào `giao_dien_moi` như cũ. `[]` (không giới hạn), vắng hay sai dạng thì không bật thêm bàn nào. Không lấy được danh sách bàn kế toán (lỗi khi đọc) thì cũng không bật thêm; còn tệp tài khoản của một bàn hỏng thì máy chủ coi như bàn đó chưa có tài khoản kế toán, và Bàn Việc vẫn tự giữ trang cũ cho tài khoản kế toán.
  - `giao_dien_moi` dạng danh sách giữ nguyên nghĩa cũ: tên trong danh sách là bật, kể cả bàn kế toán và bàn ngoài `drive_chi_ban`. Thêm dạng đối tượng `{"<bàn>": true | false}`: `true` là bật, `false` là ghi rõ tắt (thắng việc bật nhờ `drive_chi_ban`), giá trị khác bỏ qua. Khoá hỏng không bật thêm bàn nào. Tên bàn so theo NFC.
  - Khoá `giao_dien` vẫn chỉ có một giá trị `"moi"` hay vắng; giao thức chỉ thêm. Máy chủ bản cũ coi dạng đối tượng là rỗng nên không bật nhầm bàn nào.
  - Từ Bàn Việc 85 (B24-7, thêm, không đổi dạng khoá): Bàn Việc chỉ còn một trang cho mọi bàn, kể cả bàn kế toán, dù `giao_dien` ghi gì. `/cu` và `/moi` không còn trang cũ, ra màn "không có trang này". Hai câu "Giao diện cũ luôn có ở `/cu`" và "tự giữ trang cũ cho tài khoản kế toán" ở trên chỉ đúng tới bản 84. Từ bản 85 khoá `giao_dien` chỉ quyết luồng Drive của bàn (Chuẩn bị máy, bỏ file lên Drive); bàn kế toán vẫn không chạy luồng Drive.

**Bàn ghi sổ hồ sơ.** `_hop-thu\ho-so.json` do Bàn Việc 60 ghi: `{"v": 1, "ke": số đã cấp, "ho": {"HS-0001": {"ten", "kieu": "duyet" | "viec", "mo", "tep": [{"ma", "ten", "o"}], "bo": [mã không gợi ý nữa], "doi": [[lúc, lời]]}}}`.
Mã hồ sơ cấp theo từng bàn. File chỉ vào hồ sơ khi người dùng gắn, và chỉ gắn được mã máy chủ đã kể trong `drive`; Bàn Việc chỉ gợi ý file có tên gần giống, không tự gắn. Bản đã duyệt là một mục của `ke` người dùng gắn vào hồ sơ. Máy chủ chưa đọc file này.

## 17c. Mã thư mục bàn trên Drive cho đúng bàn (bản 63, từ 24/11/2026)

Thêm vào mục 17a và 17b, không đổi gì đã có. Bàn Việc 63 tự cài Google Drive for desktop trên máy nhân sự và tự tìm thư mục bàn trên ổ Google Drive; để tìm, nó cần mã thư mục bàn. `ban-nay.json` của bàn có thêm một khoá; Bàn Việc 62 trở về trước bỏ qua khoá lạ.

```json
{"v": 1, "ten": "NhanvienD", "...": "...các khoá cũ...",
 "thu_muc_drive": {"ma": "1NhanvienDThuMucBanMau01", "ten": "NhanvienD"}}
```

- **Khi nào có.** Máy chủ ghi khoá khi và chỉ khi nó đang kéo thư mục bàn đó theo mã: sổ của phòng Drive (`Luu-tru\_Drive\_so.json`) có nguồn thư mục bàn theo mã (`noi` là `ma`, tức dòng `ĐỦ`/`ĐÃ LÀM` của bảng điều khiển nhân sự, hay người điều hành chọn theo mã), và tên thư mục đó nằm trong trần `drive_chi_ban` hiện hành, đọc đúng luật của phòng Drive (chuỗi đơn là danh sách một bàn; `[]` không giới hạn; không phải danh sách hay có tên sai luật thì coi là hỏng, không bàn nào có khoá). Thư mục con ghép vào bàn theo `drive_ban` rồi theo tên gọn không dấu, như mục lục (mục 17a). Một bàn ghép được hai thư mục hay hai mã, một mã ghép vào hai bàn, hay một thư mục ghép vào hai bàn: không bàn nào trong đó có khoá. Không đủ điều kiện thì không có khoá (không ghi `null`). Chưa có sổ thì không có khoá. Sổ không mở được trong một nhịp (phòng Drive đang thay sổ) thì máy chủ dùng lần đọc được gần nhất, khoá không mất. Sổ không phải JSON thì không có khoá và máy chủ ghi lỗi vào nhật ký. Sổ là JSON nhưng sai dạng (không phải đối tượng, hay `nguon` không phải danh sách) thì không có khoá.
- **Luật trường** (máy chủ khi ghi, Bàn Việc khi đọc):
  - `ma`: `^[A-Za-z0-9_-]{10,100}$`.
  - `ten`: NFC; 1–80 ký tự; không ký tự điều khiển, không `\ / : * ? " < > |`; không phải `.` hay `..`; không bắt đầu hay kết thúc bằng dấu cách, không kết thúc bằng dấu chấm; không phải tên dành riêng của Windows (`CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`, kể cả khi có đuôi).
  - Máy chủ không ghi khoá có trường sai luật. Bàn Việc coi khoá có trường sai luật như không có khoá.
- Chỉ mã và tên thư mục của chính bàn đó. Không bao giờ có Gmail, mã hay tên thư mục của bàn khác. Máy chủ vẫn chỉ đọc Drive: khoá này lấy từ sổ của phòng Drive, máy chủ không gọi Drive thêm.
- **Bàn Việc.** Coi khoá là dữ liệu: `ten` chỉ dùng để so tên thư mục ngay dưới "Drive của tôi" và hiện chữ, không ghép vào dòng lệnh. Khoá mất (bàn ra khỏi trần, sổ đổi) thì Bàn Việc ngừng luồng, ẩn thẻ, không xoá gì trên máy.
- Mẫu: `tests/mau-hop-thu/_hop-thu/ban-nay.json` (bàn NhanvienD).

## 17d. Họ tên và Gmail chuẩn của bàn (bản 65, từ 24/11/2026)

Thêm vào mục 17c, không đổi gì đã có. Mỗi bàn dùng một Gmail chuẩn dạng `bls.<họ và tên>@gmail.com`, vì thư mục bàn trên Drive chỉ chia sẻ cho đúng Gmail đó. `ban-nay.json` của bàn có thêm một khoá; Bàn Việc 64 trở về trước bỏ qua khoá lạ.

```json
{"v": 1, "ten": "NhanvienD", "...": "...các khoá cũ...",
 "thu_muc_drive": {"ma": "1NhanvienDThuMucBanMau01", "ten": "NhanvienD"},
 "tai_khoan_google": {"ho_ten": "Trần Thị Mẫu", "gmail": "bls.tranthimau@gmail.com"}}
```

- **Khi nào có.** Bàn có `thu_muc_drive` (mục 17c) VÀ máy chủ có họ tên hợp lệ cho thư mục bàn đó từ lần đọc bảng điều khiển nhân sự gần nhất (cột có tiêu đề "Họ và tên", tìm theo tiêu đề). Bảng không có cột đó, hay ô trống: không có khoá (không ghi `null`).
- **Luật trường** (máy chủ khi ghi, Bàn Việc kiểm lại khi đọc):
  - `ho_ten`: chuỗi; NFC, bỏ khoảng trắng hai đầu; 1–120 ký tự; không ký tự điều khiển.
  - `gmail` = Gmail chuẩn tính từ `ho_ten`: `bls.` + họ tên viết thường, bỏ dấu (`đ`, `Đ` thành `d`), chỉ giữ `a-z` và `0-9`, + `@gmail.com`; phần sau `bls.` dài 3–26 ký tự, không thì `gmail` là `""`. Từ spec 019, máy chủ cũng gửi `gmail` là `""` (kèm `ho_ten` của chính bàn) khi Gmail chuẩn của bàn trùng Gmail chuẩn của một dòng khác trên bảng ở lần đọc gần nhất, hay khi máy chủ chưa so được trùng ở lần đọc đó; Bàn Việc báo "chưa tạo được Gmail chuẩn" như dưới đây. Mẫu chung cho mọi bên: `tests/mau-gmail-chuan.json`.
- **Bàn Việc** tự tính lại Gmail từ `ho_ten` và chỉ dùng khi khớp `gmail` máy chủ gửi, so theo dạng rút gọn (viết thường, bỏ khoảng trắng hai đầu, với `gmail.com` bỏ mọi dấu chấm trước `@`). Không khớp hay không tính được thì báo "chưa tạo được Gmail chuẩn", không dùng Gmail nào. Họ tên và Gmail chỉ để hiện chữ và nút mở trang tạo Gmail cố định của Google; không ghép vào dòng lệnh, không ghi vào `lo-drive.json` hay tệp nào trong hộp thư.
- Chỉ họ tên và Gmail của chính bàn đó. Không có trong tệp trạng thái chung, sổ phòng Drive, nhật ký máy chủ, hay `ban-nay.json` của bàn khác. Máy chủ vẫn chỉ đọc Drive.
- Mục này không đổi nghĩa mục 17c: khoá `thu_muc_drive` vẫn không bao giờ có Gmail; Gmail chỉ nằm trong khoá mới `tai_khoan_google` (giao thức chỉ thêm).
- Mẫu: `tests/mau-hop-thu/_hop-thu/ban-nay.json` (bàn NhanvienD).

## 17e. Dấu đã cấp Claude của bàn (spec 025)

Thêm một khoá vào `ban-nay.json`, không đổi nghĩa mục 17c, 17d. Người điều hành bấm "Đánh dấu đã cấp Claude" trên thẻ tài khoản bàn khi người ở bàn đó đã có tài khoản Claude công ty cấp; từ đó Bàn Việc ở bàn đó bắt đăng nhập Claude lần đầu mới vào được màn chính. Bàn Việc cũ bỏ qua khoá lạ.

```json
{"v": 1, "ten": "NhanvienD", "...": "...các khoá cũ...", "claude_da_cap": true}
```

- Có khoá khi và chỉ khi bàn đó đang được đánh dấu. Chưa đánh dấu hay đã bỏ dấu: không có khoá (không ghi `false`, không ghi `null`).
- Bàn Việc chỉ coi là có dấu khi giá trị là `true` kiểu bool; `"true"`, `1` hay thiếu khoá đều là không có dấu.
- Chỉ trong `ban-nay.json` của chính bàn đó; không có trong `Chung\Claude\trang-thai.json` hay `ban-nay.json` của bàn khác. Trung tâm ghi lại `ban-nay.json` khi nội dung đổi hoặc hai phút một lần, nên dấu tới bàn trong vài phút cộng thời gian đồng bộ.
- Trung tâm giữ dấu trong `_DAU-NAO\Nhat-ky\claude-cap.json` (`{"v": 1, "ban": {"<tên bàn>": <lúc đánh dấu>}}`, không có email hay họ tên). Tệp đó hỏng thì coi như không bàn nào có dấu, để không chặn nhầm ai.
- Mẫu: `tests/mau-hop-thu/_hop-thu/ban-nay.json` (bàn NhanvienD).

## 17f. Người duyệt, kết quả duyệt và sổ lấy tài liệu (bản 75, B35)

Thêm vào mục 17b, không đổi gì đã có. Máy chủ vẫn chỉ đọc Drive: quyết định duyệt nằm trong sổ phiên bản trên máy chủ (`Luu-tru\_Drive-ban\so.json`), không chuyển tệp nào trên Drive. Bàn Việc 71 trở về trước bỏ qua khoá và tệp lạ.

**Quyền.** Khoá `nguoi_duyet` trong `cau-hinh.json`: danh sách tên bàn. Thiếu, sai kiểu hay rỗng thì không bàn nào có quyền. Bàn có quyền vừa duyệt được vừa xem được sổ ai lấy tài liệu nào; không tự duyệt tài liệu của chính bàn mình.

- `_hop-thu\duyet.json` (máy chủ ghi, chỉ cho bàn có quyền): `{"v": 1, "quyen": true, "luc", "ds": [...], "so_lay": [...]}`.
  - `ds`: tệp đang ở `2_ChoDuyet` của các bàn khác, đã có trong sổ phiên bản, nhiều nhất 50 tệp, mới nhất trước: `{"tep": mã Drive, "ban", "ten", "n": số bản, "sha": SHA-256 bản mới nhất, "tu", "xem": [≤30 dòng đầu], "khac": [≤40 dòng "+"/"-" so với bản trước], "kq": quyết định cuối của bản này hay null}`. Mỗi dòng tối đa 200 ký tự; tệp không đọc được chữ thì `xem` rỗng; tài liệu kín (dấu lương, chấm công, nhân sự, pháp lý, kế toán, thư mục mật, tên giống bí mật) thì `xem` và `khac` luôn rỗng: chữ bên trong không rời máy chủ.
  - `so_lay`: ≤300 dòng gần nhất `{"ban", "ten", "luc", "cach": "tu-dong" | "duoc-duyet" | "link"}`. Tên giống bí mật đã che thành `•••` kèm đuôi tệp. Không có nội dung tệp.
  - Bàn mất quyền mà còn tệp cũ thì máy chủ ghi đè bằng `{"v": 1, "quyen": false}`. Bàn chưa từng có quyền không có tệp này. Bàn Việc chỉ coi là có quyền khi `quyen` là `true` kiểu bool.
- `_hop-thu\duyet-gui\<mã>.json` (Bàn Việc ghi): `{"ma", "tep", "sha", "q": "duyet" | "tra", "ly"}`. `ma` theo `^[0-9a-z-]{6,40}$` và trùng tên tệp; `sha` 64 chữ hex thường; trả lại phải có lý do 3–300 ký tự. Bàn Việc chỉ gửi tệp và mã băm có trong `duyet.json`.
- `_hop-thu\duyet-tra\<mã>.json` (máy chủ ghi): `{"ma", "tt": "nhan" | "khong", "loi"}`. Máy chủ chỉ đọc phiếu của bàn có quyền, và xét lại: người duyệt là bàn của thư mục chứa phiếu (không lấy tên trong phiếu); tệp còn ở `2_ChoDuyet`; mã băm đúng bản mới nhất; không tự duyệt; một mã phiếu chỉ ghi một lần.
- `ban-nay.json`: mỗi mục `drive.tep` có thể thêm `"kq": {"q", "ai", "luc", "ly", "n"}`, quyết định cuối của bản mới nhất. Không có khoá khi bản mới nhất chưa được xét. Bàn Việc hiện kết quả cạnh tệp.
- Mẫu: `tests/mau-hop-thu/_hop-thu/duyet.json`, `duyet-gui/`, `duyet-tra/`.

## 17g. Bàn tự đăng ký bằng Gmail công ty (bản 79, B36)

Chỉ thêm, không đổi nghĩa gì đã có. Máy không khai Gmail thì vẫn chờ người điều hành duyệt tay như cũ (mục 11). Bàn Việc 78 trở về trước không khai Gmail; máy chủ cũ bỏ qua khoá `xac_minh`.

**Máy khai Gmail.** Màn hình nối máy của Bàn Việc hỏi Gmail công ty dạng `bls.<tên>@gmail.com`.
- Bàn Việc kiểm mẫu (`lo_drive.gmail_noi`): viết thường, bỏ khoảng trắng hai đầu, dài tối đa 40 ký tự; `bls.`, rồi 3–26 ký tự `a-z0-9`, rồi `@gmail.com`.
- Đúng mẫu thì Bàn Việc đặt Gmail đó làm tên thiết bị của chính nó trong Syncthing, qua REST của Syncthing trên máy đó. Nó không sửa thiết bị nào khác, rồi tạm dừng và mở lại kết nối tới máy chủ để lời chào mang tên mới.
- Máy chủ thấy tên này trong danh sách máy xin nối. Bước này không có tệp mới trong hộp thư.

**Máy chủ kiểm lại**, không tin chữ máy gửi (`drive_nhac.gmail_tu_dang_ky`): cùng mẫu trên, tên bàn là phần sau `bls.`. Máy chủ chỉ tự nối khi đủ cả sáu điều:
1. máy chưa đăng ký bàn nào;
2. Gmail chưa có bàn, kể cả bàn đang khoá;
3. kho chưa có bàn hay thư mục Syncthing tên đó;
4. bảng nhân sự đọc được;
5. bảng chưa có dòng của bàn hay Gmail đó, và thư mục nhân sự trên Drive chưa có thư mục tên đó;
6. chưa chạm trần (5 máy mỗi giờ, 20 máy mỗi ngày).

Thiếu một điều thì máy vẫn nằm trong danh sách duyệt tay, kèm một dòng Cần để ý. Một máy đã đăng ký bàn A mà khai Gmail khác thì máy chủ chỉ báo, không tự chuyển bàn.

**Bàn chưa xác minh.** Sổ `tu-dang-ky.json` nằm trong thư mục nhật ký của máy chủ, ngoài kho. Sổ hỏng thì máy chủ ngừng tự nối và coi mọi bàn trong sổ là chưa xác minh.
- Máy chủ tạo `Nhan-vien\<tên>`, có `.stignore` chỉ trao `_hop-thu\may-nay.json`, `_hop-thu\ban-nay.json` và `_hop-thu\tai-khoan`, rồi nối máy vào đúng thư mục đó. Máy chưa có thư mục Chung.
- Tài khoản Bàn Việc (mục 11) là tài khoản văn phòng, có thêm `"tu_dat": true`, và không có mật khẩu tạm nào để trao. Bàn Việc cho vào lần đầu không cần mật khẩu khi máy chưa có mật khẩu riêng. Phiên đó phải đặt tên và mật khẩu trước khi làm gì khác, như mật khẩu tạm.
- `ban-nay.json` của bàn đang chờ có `thu_muc_drive` (mục 17c): mã thư mục bàn lấy từ bảng nhân sự, tức nguồn của công ty, không lấy từ chữ máy gửi. Bàn đang chờ dùng giao diện mới. Bàn chưa xác minh không có kệ đã duyệt và không có `duyet.json` (mục 17f).
- Bàn chưa xác minh không vào mục lục, kho tri thức, báo cáo, hỏi đáp, kéo Drive, sổ sách kế toán hay duyệt tài liệu. Máy chủ không đặt gói cài Bàn Việc vào hộp thư của nó. Thư mục bàn quá 50 mục hay quá 1 MB thì máy chủ gỡ máy. `_hop-thu\tai-khoan` đồng bộ hai chiều nên máy chưa xác minh ghi được tệp vào đó, trong trần này.
- Quyền của bàn tự đăng ký do máy chủ quyết, trước và sau xác minh: văn phòng, trừ khi người điều hành cấp quyền khác trên trang. Quyền máy tự ghi vào tệp tài khoản không có tác dụng.

**Chứng minh là chủ Gmail.**
1. Máy chủ sinh mã 128 bit (32 chữ hex thường), chỉ giữ mã băm SHA-256, rồi mở trang ghi của tài khoản mẹ (`drive_bang_nhan_su.trang_ghi` trong `cau-hinh.json`) với ba tham số `ban`, `gmail`, `ma`, trên trình duyệt của chính máy chủ. Bảng nhân sự đọc lại sau đó mà qua 15 phút vẫn chưa có dòng của bàn thì máy chủ mở lại trang với đúng mã đó, tối đa 3 lần; hết lượt thì báo ở Cần để ý.
2. Apps Script bản 7 thêm dòng bàn vào bảng nhân sự. Lượt định kỳ tạo thư mục bàn, cấp quyền cho đúng Gmail đó, rồi đặt mã vào tệp `ma-xac-minh.txt` ngay trong thư mục bàn trên Drive, chỉ khi ngoài tài khoản mẹ và Gmail đó không ai thấy thư mục và tệp. Chỉ người đăng nhập Drive bằng Gmail đó (và tài khoản mẹ) đọc được tệp này. Script không thay mã còn hạn và không chia sẻ thư mục có sẵn.
3. Bàn Việc đọc tệp qua Google Drive for desktop (tối đa 100 byte, phải đúng 32 chữ hex thường) và báo trong `may-nay.json` (mục 14) bằng một khoá mới:
   ```
   "xac_minh": "<32 chữ hex thường>"
   ```
   `may_nay_gon` không bao giờ rút khoá này.
4. Máy chủ đọc khoá chỉ khi `may-nay.json` còn mới (như mọi khoá khác), so mã băm bằng `hmac.compare_digest`.
   - Khớp thì bàn thành bàn thường: bỏ `.stignore` hạn chế, nối thêm thư mục Chung.
   - Sai 5 lần (cùng một mã sai đọc lại chỉ tính một lần), quá 7 ngày chưa xác minh, hay thư mục quá cỡ thì máy chủ gỡ máy khỏi Syncthing, khoá bàn và ghi nhật ký. Máy chủ không xoá tệp nào.

Mã không bao giờ lên trang, nhật ký, báo cáo hay `ban-nay.json`, và dùng xong là bỏ.

**Khoá và mở khoá** trên trang (lệnh `tdk_khoa`, `tdk_mo`, chỉ nhận tên một bàn có trong sổ):
- Bàn bị khoá ra khỏi mọi phạm vi trên, và máy không tự đăng ký lại được. Syncthing lỗi lúc khoá thì sổ vẫn ghi khoá; máy chủ thử gỡ máy lại mỗi lượt và trang báo chưa gỡ được.
- Bàn đã xác minh vẫn có mục Cần để ý với nút gỡ và khoá.
- Mở khoá một bàn đã xác minh trước đó thì máy cũ được nối lại.
- Mở khoá bàn chưa từng xác minh thì bàn chờ đăng ký lại; máy chủ sinh mã mới. Giới hạn: mã gốc chỉ nằm trong bộ nhớ máy chủ. Máy chủ đã khởi động lại mà mã cũ còn hạn (7 ngày từ lúc Apps Script cất) thì script giữ mã cũ, bàn chưa xác minh được; đợi mã cũ hết hạn, khoá rồi mở khoá lại.

- Mẫu: `tests/mau-hop-thu/_hop-thu/may-nay-xac-minh.json`. Apps Script: `cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs` bản 7 (`docs/HUONG-DAN-DRIVE-CHUAN-BI.md`).

## 17h. Bàn Việc báo vừa bỏ file vào Drive (B57, từ 04/12/2026)

Thêm vào mục 17a, không đổi gì đã có. Bàn Việc 96 trở về trước không ghi tin này (Bàn Việc 97 trở đi ghi): máy chủ kéo theo nhịp như cũ.

- `_hop-thuo-file\<mã>.json` (Bàn Việc ghi, mỗi lần người dùng bỏ một file qua Bàn Việc): `{"v": 1, "ma", "ten", "luc"}`. `ma` dạng `YYYYMMDD-HHMMSS-xxxx` và trùng tên tệp; `ten` là tên file đã nằm trong ngăn `1_DangLam` của thư mục bàn trên ổ Drive (tối đa 200 ký tự); `luc` giờ Unix lúc bỏ. Không có nội dung hay đường dẫn file. Bàn Việc dọn tin cũ hơn một ngày. Kênh bàn chở thư mục này (`mien.KENH_HOP_B`); Syncthing chở như mọi `.json` trong `_hop-thu`.
- Máy chủ chỉ đọc qua `hop_thu.bo_file`: tệp tối đa 2 KB, 50 tệp mới nhất, bỏ tin cũ hơn một ngày. Bàn chưa xác minh (B36) thì không đọc. Tin mới thì phòng Tài Liệu Drive kéo ở lượt hỏi thăm kế (mỗi phút), kể cả ngoài giờ; lượt kéo xong mà file chưa có trong danh sách file của bàn (Google Drive trên máy bàn chưa đẩy xong) thì xin lại sau 1,5; 4; 10; 20; 40 phút; 1; 2; 4 giờ rồi thôi. Mỗi bàn nhiều nhất một lần xin mỗi phút.
- `ban-nay.json`: mỗi mục `drive.tep` có thể thêm `"tim": 1` khi máy chủ đã thấy file trước lượt sổ mục lục sạch gần nhất (trợ lý tìm được). Bàn Việc báo ba chặng của từng file vừa bỏ: Đã lên Drive → Công ty đã nhận (tên có trong `drive.tep`, `tu` từ lúc bỏ trở về sau) → Tìm được (`tim`).
- Mẫu: `tests/mau-hop-thu/_hop-thu/bo-file/`.

## 17i. Gửi duyệt và kết quả duyệt cho người gửi (B59, Bàn Việc 100, từ 04/12/2026)

Thêm vào mục 17f và 17h, không đổi nghĩa gì đã có.

- Người dùng tự bấm "Gửi sếp duyệt" trên một file máy chủ đã kể trong `drive.tep`: Bàn Việc chuyển (không chép) file đó trong thư mục bàn trên ổ Drive của máy sang ngăn `2_ChoDuyet`, rồi ghi tin `bo-file` như mục 17h với tên mới. Chọn "Bỏ vào và gửi sếp duyệt luôn" khi bỏ file thì file vào thẳng `2_ChoDuyet`. Không có tệp hộp thư mới.
- Máy chủ coi tin `bo-file` là đã về khi tên có trong `drive.tep` ở ngăn `lam` hay `cho`.
- `ban-nay.json`: `drive.tep[].kq.q` có thể là `"sua"`: bản mới nhất chưa ai xét, còn lần xét gần nhất của các bản trước là duyệt (sửa sau khi duyệt, chưa duyệt lại); `ai`, `luc` là của lần duyệt đó, `ly` rỗng. Bàn Việc 99 trở về trước bỏ qua giá trị này. Trang Bàn Việc 100 của bàn có thể nhận thêm `tep` (mã Drive) trong mỗi mục `up_drive` khi công ty đã nhận file.
- Trang điều hành: `/api/state` có `nk_duyet` (đã đăng nhập; chưa đăng nhập thì rỗng): `[{"ten", "ban", "ai", "q", "ly", "luc", "n"}]`, mọi quyết định trong sổ phiên bản, mới nhất trước, tối đa 200. Cần để ý `cho-duyet-qua-han` khi tệp ở `2_ChoDuyet` chưa ai xét quá `han_cho_duyet_ngay` ngày (cau-hinh.json, mặc định 2).

## 17j. Sếp đưa file vào kho công ty hay gửi cho bàn khác (B59 phần 2, Bàn Việc 101, từ 04/12/2026)

Chỉ thêm. Người duyệt (bàn có tên trong `nguoi_duyet`) bỏ file lên Drive của chính mình rồi chọn: chỉ mình tôi (không phiếu nào), đưa vào kho công ty, hay gửi cho bàn khác. Không đổi quyền Drive, không chép file sang bàn khác.

- **Phiếu của bàn** `_hop-thu/sep-day/<mã>.json`, mã `sd-YYYYMMDD-HHMMSS-nnn` trùng tên tệp: `{"ma", "lenh", ...}`.
  - `lenh` `kho` (đưa vào kho công ty) hay `gui` (gửi cho bàn khác) kèm `tep` (mã Drive) hay `ten` (tên file vừa bỏ, khi Bàn Việc chưa biết mã). `gui` kèm thêm `den` (1 tới 20 tên bàn), `viec` (tối đa 500 ký tự, có thể rỗng), `han` (`YYYY-MM-DD` hay rỗng). Chỉ bàn người duyệt.
  - `lenh` `thu` kèm `goc` (mã phiếu `kho` hay `gui` của chính bàn đó): thu hồi lần gửi, hay bỏ file khỏi kho công ty.
  - `lenh` `xem`, `lam`, `nho` kèm `goc` (mã lần gửi tới bàn này): đã xem, đã làm xong việc kèm, nhờ sếp chia sẻ thư mục. Mỗi trạng thái giữ lần đầu.
- **Máy chủ xét** phiếu là dữ liệu: người gửi là bàn của thư mục chứa phiếu. File theo tên chưa về máy chủ thì phiếu chờ, xét lại mỗi lượt, quá một ngày thì trả lời không làm được. `kho` ghi một quyết định `duyet` của người duyệt vào bản mới nhất trong sổ phiên bản (mục 17i, nhật ký duyệt); `thu` của lần đưa vào kho ghi thêm `q: "thu"` vào đúng bản đó, bản ấy thôi là bản hiệu lực. `gui` bỏ bàn không có và chính người gửi. Sổ: `Nhat-ky/sep-day.json`; mỗi lần gửi, đưa vào kho, thu hồi, làm xong, nhờ chia sẻ là một sự kiện `duyet` trên trang điều hành.
- **Tệp của máy chủ** `_hop-thu/sep-day.json`: `{"v": 1, "sep", "nhan": [{"ma", "tep", "ten", "tu", "viec", "han", "luc", "xem": [dòng đầu], "da_xem", "da_lam", "nho"}], "tra": {"<mã phiếu>": {"tt": "cho"|"nhan"|"khong", "loi"}}, "luc"}`; bàn người duyệt có thêm `gui` (mỗi lần gửi, `tt` từng bàn), `kho`, `ban` (các bàn gửi được). `xem` lấy từ bản chép trên máy chủ, rỗng với tài liệu kín. Lần gửi đã thu hồi không còn trong `nhan`.
- **Kênh bàn** (mục 22): `sep-day.json` thêm vào bên máy chủ ghi, `sep-day` vào bên bàn ghi.
- Bàn Việc mở file được gửi bằng `https://drive.google.com/file/d/<tep>/view` với quyền Drive của chính người dùng; chỉ mã có trong `nhan`.

## 18. Phân quyền giấy tờ theo mảng

- `cau-hinh.json` của máy chủ: `"phan_quyen": {"<tên bàn>": "*" | ["<mục>", ...]}`, đọc lại mỗi phiếu xin. Mục là tên trong `tai_lieu.LOAI` (`Hợp đồng`, `Hoá đơn`...) hay tên nhóm `Chứng từ` (Hoá đơn, Phiếu thu chi, Phiếu cân, Công nợ).
- Đã đặt `phan_quyen`: bàn `"*"` (người điều hành) thấy mọi giấy tờ. Bàn khác thấy file của chính mình, thư mục `Chung`, mục Drive mình được chia sẻ (§17) và giấy tờ thuộc mục được giao; kho mật chỉ bàn `"*"`. Giấy tờ khác không ra trong kết quả tìm (kể cả tên), xin theo mã thì trả `khong-thay`. Bàn chưa có trong `phan_quyen` chỉ thấy của mình và `Chung`.
- Chưa đặt `phan_quyen`: như cũ, giấy tờ của bàn khác chờ người điều hành duyệt.

- **Máy chủ xoá không lan xuống máy nhân viên** (bản 42): Bàn Việc bật `ignoreDelete` cho thư mục làm việc trong Syncthing của máy nhân viên và báo `"chan_xoa": true` trong `_hop-thu\may-nay.json`. Máy chủ chỉ được xoá bản trên máy chủ trong thư mục của bàn đã báo `chan_xoa`.

## 19. An Giang: gửi email và chốt hợp đồng với 105 xã

Đem từ repo `angiang-checker` (bản đồ Leaflet, Supabase, Vercel) vào máy chủ: dữ liệu nằm trên máy chủ, không còn ra Supabase hay Vercel.

- **Danh sách và bản đồ.** `van-phong/vendor/an-giang.json`, dựng bằng `cong-cu/an_giang_du_lieu.py <file Excel 105 xã> <angiang34.geojson>`: mỗi xã `{ma, ten, loai, sap_nhap, email, d, tam, km, ma_xa, dtich, dan_so}`. `ma` là tên bỏ dấu nối gạch (`xa-an-phu`). `d` là đường SVG đã chiếu và rút gọn (khung `khung`), `km` là đường chim bay tới Rạch Giá. Ba đặc khu đảo (Lại Sơn, An Sơn, Nam Du) không có trong bản đồ gốc nên chỉ có trong danh sách. `nhan`: chỗ đặt tên xã (điểm trong hình xa biên nhất); `chieu`: `{k, x0, y1, tl}` của phép chiếu (`X = (kinh độ·k − x0)·tl`, `Y = (y1 − vĩ độ)·tl`) để trang đặt ô nền OpenStreetMap đúng chỗ. Trang nền tải ô ảnh từ `tile.openstreetmap.org` (máy không có mạng thì chỉ còn các xã); phóng gần (khung hẹp hơn 1000) thì hiện thẻ tên từng xã kèm nhóm việc nên làm, như app cũ. Máy chủ và Bàn Việc đều phục vụ file này ở `/an-giang.json`.
- **Sổ.** `Nhat-ky\an-giang.json` trên máy chủ: mỗi xã `gui` (đã gửi email), `hop_dong` (đã chốt hợp đồng), `dt`, `email` (sửa tay khi danh sách thiếu hay sai), `ghi`, và từ bản 55 `lien_he` (ngày liên hệ lần cuối, `YYYY-MM-DD`), `hen` (ngày hẹn liên hệ lại), `tu_choi` (xã đã từ chối). Mỗi trường giữ lúc sửa và người sửa riêng: lần sửa sau thắng, phiếu cũ tới muộn không đè. Giữ 300 lần sửa gần nhất.
- **Bàn Việc sửa.** `an-giang\<mã>.json` = `{"v": 1, "ma", "luc", "xa", "thay": {trường: giá trị}}`. Trung tâm ghi vào sổ với người sửa là tên bàn (theo thư mục, không theo phiếu), kiểm kiểu, độ dài, dạng email và số điện thoại; phiếu sai bị bỏ. Trang hiện ngay lần sửa của máy này trong lúc chờ.
- **Trung tâm gửi.** `an-giang-tt.json` = `{"v": 1, "duoc": true, "luc", "tt": {mã: {gui, hop_dong, dt, email, ghi, luc, ai}}, "ls": [30 lần sửa gần nhất], "pl": {mã: {nhom, ten, loi, ngay, gan}}, "dx": [đề xuất], "da": [mã phiếu đã nhận]}` khi có đổi (đề xuất có số ngày nên đổi ít nhất mỗi ngày một lần). Bàn Việc dọn phiếu có trong `da`, chỉ hiện `pl` và `dx`, không tự tính.
- **Phân loại** (`pl`, bản 54). Mỗi xã một nhóm theo việc nên làm tiếp: `chot`; `tu_choi`; có `hen` thì `den_hen` (tới hay quá ngày hẹn) hay `hen` (chưa tới); đã gửi email mà chưa chốt thì theo số ngày từ lần chạm gần nhất (ngày đánh dấu đã gửi, hay `lien_he` nếu muộn hơn): dưới 7 ngày `cho_tl`, 7 tới 30 ngày `goi_lai`, hơn 30 ngày `nguoi`; chưa gửi thì `gui_ngay` (có email), `xin_email` (chỉ có số điện thoại), `thieu`. `hd`: số file hợp đồng của xã trong mục lục (bản 55). `gan` là xã đã chốt gần nhất trong 15 km chim bay (toạ độ bản đồ nhân 0,1159 km), để nêu tên khi liên hệ. `loi` là câu việc nên làm.
- **Đề xuất** (`dx`): `{ma, muc, so, tieu, goi_y, xa: [mã theo thứ tự ưu tiên]}`, theo thứ tự `den-hen` (quá hẹn lâu nhất trước), `chot-theo-hd` (kho có file hợp đồng mà chưa đánh dấu chốt), `goi-lai` (chạm lần cuối lâu nhất trước), `gui-lai` (quanh đó nhiều xã đã chốt trước), `gui-ngay` (quanh đó nhiều xã đã chốt trước, rồi gần Rạch Giá), `tim-lien-he` (có số điện thoại trước), `thieu-hd` (đã chốt mà kho chưa có file hợp đồng). Xã từ chối và xã hẹn chưa tới ngày không vào đề xuất. Trên máy chủ, đề xuất vào Cần để ý (`goi-lai`, `gui-lai` mức vừa, còn lại mức thấp) và báo cáo sáng. Nút Giao cho <bàn> (`/api/act` lệnh `ag_giao`, `loai`) đặt một việc vào hộp thư của bàn phụ trách, kèm danh sách xã, email, số điện thoại, ngày gửi; đề xuất đã giao thì ba ngày sau mới nêu lại. Bàn phụ trách: trong các bàn có mục `An Giang` (chưa đặt `phan_quyen` thì mọi bàn), bàn sửa An Giang gần nhất; chưa ai sửa mà chỉ một bàn có mục đó thì bàn đó; không rõ thì không có nút.
- **File hợp đồng** (bản 55). Mười phút một lần máy chủ tìm trong `muc-luc.db` các file mục Hợp đồng (hay chưa xếp mà tên nói là hợp đồng), trừ kho mật, có tên xã kèm chữ xã, phường, đặc khu hay "UBND" trong đường dẫn hay nhãn; hai xã khớp mà tên này nằm trong tên kia thì lấy tên dài. Trang máy chủ thấy tên file và mở được; bàn chỉ thấy số file (`pl.hd`).
- **Đồng bộ với app cũ** (bản 55). App cũ vẫn dùng song song. Người điều hành gõ email, mật khẩu tài khoản đang dùng app cũ một lần ở ô Nối app cũ trên trang An Giang của máy chủ (`/api/act` lệnh `ag_cu_noi`): máy chủ đăng nhập rồi ghi `%APPDATA%\TrungTam\an-giang.khoa` = `{"email", "lam_moi"}` (mã gia hạn; Supabase đổi mã mỗi lần dùng nên máy chủ ghi lại mỗi lần), không ghi mật khẩu; mã hết hạn hay bị thu hồi thì báo nối lại. Ghi tay `{"email", "mat_khau"}` cũng được. Địa chỉ Supabase và khoá công khai lấy ở `https://angiang-checker.vercel.app/api/config` (hay `url`, `anon` trong file khoá). Có khoá thì mỗi 30 giây máy chủ đăng nhập Supabase của app cũ, đọc `commune_states`, so từng trường `gui`/`email_sent`, `hop_dong`/`contracted`, `dt`/`phone`, `ghi`/`note`: bên app cũ mới hơn (`updated_at`) thì ghi vào sổ với người sửa "App cũ", sổ mới hơn hay app cũ chưa có dòng thì đẩy lên (upsert theo `commune_key`, giữ trường sổ không nhận được như số điện thoại có chữ). Trường giống nhau thì bỏ qua nên không quay vòng. Mã đăng nhập chỉ nằm trong bộ nhớ; khoá, mật khẩu không lên trang, không vào nhật ký. Chưa có khoá thì Cần để ý ghi cách nối; nối hỏng quá mười phút thì báo mức vừa. `lien_he`, `hen`, `tu_choi`, `email` chỉ có trên máy chủ.
- **Nhập từ app cũ.** `Nhat-ky\an-giang-cu.json` = `{"v": 1, "ai", "hang": [{"ma", "thay", "luc"}]}`: máy chủ nhập một lần lúc bật rồi đổi tên thành `an-giang-cu.da-nhap.json`. Trường chưa có thì ghi; trường có cùng giá trị mà ghi muộn hơn (lần nhập tay trước đó) thì lùi lúc và người sửa về theo app cũ; trường đã bị sửa khác đi thì giữ.
- **Ai được xem, ai được sửa** (bản 56). Mặc định không bàn nào. Người điều hành cho từng bàn ở mục Bàn được dùng An Giang trên trang máy chủ (`/api/act` lệnh `ag_quyen`, `ban`, `muc`: `""` không dùng, `"xem"` chỉ xem, `"sua"` xem và sửa; lưu trong sổ, khoá `quyen`). Bàn có ghi rõ mục `"An Giang"` trong `phan_quyen` (§18) là `"sua"`, đổi ở `cau-hinh.json`; `"*"` (xem mọi giấy tờ) không tính. Bàn không được dùng nhận `{"v": 1, "duoc": false, "da"}`: trang ẩn. Bàn chỉ xem nhận bản đầy đủ với `"sua": false`: trang không cho sửa, Bàn Việc không ghi phiếu. Phiếu của bàn không được sửa bị bỏ qua (vẫn vào `da` để bàn dọn). Nút Giao chỉ giao cho bàn được sửa.
- **Người điều hành** sửa thẳng trên trang máy chủ (`/api/act` lệnh `ag_sua`, người sửa là "Người điều hành"). Trang có lọc (tất cả, chưa gửi, đã gửi, đã chốt, thiếu email), tìm theo tên, email, ghi chú, và Xuất CSV theo bộ lọc đang chọn.

## 20. Dự kiến cho phiên bản sau

Chưa có hiệu lực, ghi lại để giữ hướng:

- `han:` trong phần đầu: hạn chót của Việc.
- `_hop-thu\xin\` và `_hop-thu\nhan-ve\`: xin và nhận bản sao hồ sơ của người khác qua trung tâm (xem `KIEN-TRUC.md`, mục 8).
- `tu:` nhận giá trị khác `trung-tam`, khi tầng Điều hành tự chia việc.

## 21. Quy tắc, kỹ năng, phản hồi và hồ sơ trạm qua kênh bàn (B46, B47 phần máy chủ)

Máy chủ là nguồn duy nhất phát quy tắc và kỹ năng của công ty xuống các bàn (mỗi bàn đăng nhập Claude bằng tài khoản riêng, gói lẻ không có triển khai kỹ năng toàn tổ chức). Kênh bàn (B44) xác thực phiên của bàn rồi chuyển từng tin JSON vào `may_chu/ky_nang_tt.kenh(bàn, loại, dữ liệu)`. Kênh không nhận file người dùng: chỉ chữ của kỹ năng.

- **Kho trên máy chủ**: `_DAU-NAO\Nhat-ky\quy-tac-ky-nang\` (được sao lưu, không vào sổ mục lục). Ba tầng: `quy-tac/cong-ty/<tên>` (luật cứng, bàn luôn nạp và đặt trên mọi kỹ năng), `ky-nang/cong-ty/<tên>`, `ky-nang/vai-tro/<vai>/<tên>`. Mỗi mục là một thư mục chỉ có `.md`, `.txt`, `.csv`, có `SKILL.md` ở ngoài cùng. Sổ `so.json` = `{"v": 1, "muc": {"<khoá>": {"phien_ban", "sha", "duyet", "luc", "lich_su"}}}`; `sha` là sha256 trên các cặp (đường dẫn, nội dung) xếp theo đường dẫn. Mục có nội dung khác `sha` (sửa tay) thì thôi phát tới khi người điều hành duyệt lại. Vai của bàn: `vai-ban.json` = `{"v": 1, "ban": {"<bàn>": ["<vai>"]}}`, gán bằng lệnh Gán vai của phòng Kỹ Năng. B77 (chỉ thêm): vai phát cho bàn là vai gõ tay trong `vai-ban.json` hợp với vai tự động máy chủ suy từ `so-do-nguoi.json` (bàn của người nào, người đó có tên ở loại việc nào, mã loại việc trùng tên một vai đang có kỹ năng; người quyền `cao-nhat` nhận mọi vai đang có kỹ năng; bàn phụ trong `cung_nguoi` nhận như bàn chính). Phần tử `"-<vai>"` trong `vai-ban.json` loại vai tự động đó khỏi bàn. Khoá cấu hình `ky_nang_tu_gan` = `"0"` tắt phần tự động. Dạng tin trên kênh không đổi; bàn từ bản 86 đã hiểu `vai`.
- **Mọi câu trả lời** có `vai` (vai của bàn) và `phien_ban_luat` (16 ký tự hex, băm của cả bộ mục bàn đó được nhận): khác bản bàn đang giữ thì bàn hỏi lại danh sách. Lỗi: `{"error": "<câu cho người đọc>"}`.
- `ky_nang_ds` — `{"dang_dung": {"<khoá>": <phiên bản>}}` (tuỳ chọn, máy chủ ghi để biết trạm nào dùng bản nào) → `{"ds": [{"khoa", "phien_ban", "sha", "cung", "duyet", "luc", "mo_ta"}]}`, luật cứng (`cung: true`) đứng trước. B52 (chỉ thêm): lời đáp có thêm `"ten_chuan": {"v": 1, "mau": "Loai_DoiTac_Ngay", "loai": [{"ma", "ten", "vi_du"}], "doi_tac", "ngay"}`, bảng tên file chuẩn của công ty (mã loại 2 đến 6 chữ hoa hay số, tên đầy đủ tối đa 40 ký tự, ví dụ là một tên file đúng chuẩn bắt đầu bằng mã; tối đa 30 mã; `doi_tac`, `ngay` là hai câu quy tắc cho người đọc). Nguồn duy nhất là `ten-chuan.json` trong kho trên máy chủ, người điều hành sửa bằng lệnh `ten_chuan` của phòng Kỹ Năng. Bàn lọc lại từng dòng trước khi giữ (dòng sai thì bỏ, bảng rỗng thì giữ bảng cũ) và coi đó là dữ liệu để bày, không phải lời dặn cho trợ lý; bàn bản cũ bỏ qua khoá này.
- `ky_nang_lay` — `{"khoa"}` → `{"khoa", "phien_ban", "sha", "cung", "tep": {"<đường dẫn>": "<chữ>"}}`. Máy chủ băm lại lúc đọc: không bao giờ gửi nội dung khác bản đã duyệt. Bàn kiểm lại `sha` trước khi ghi.
- `phan_hoi` — `{"viec", "cau_sua", "khoa"?}`: "Chưa đúng" kèm câu sửa của người dùng; `cau_sua` ít nhất 8 ký tự, tối đa 30 phản hồi mỗi bàn mỗi ngày. Mỗi tuần trợ lý máy chủ gom thành đề xuất sửa quy tắc hay kỹ năng (kèm khác biệt), người điều hành Duyệt thì phát bản mới.
- `ky_nang_de_xuat` — `{"ten", "tang": "cong-ty"|"vai-tro", "vai"?, "tep", "ly_do"}`: kỹ năng một bàn gửi cho công ty. Máy chủ quét tĩnh (lệnh shell nguy hiểm, mạng ra ngoài, đường dẫn ngoài Drive hay thư mục làm việc, xoá file, file chạy được), trợ lý máy chủ đánh giá, người điều hành duyệt. Quét thấy nguy cơ thì không duyệt được. Tối đa 5 kỹ năng chờ duyệt mỗi bàn. Trả `{"msg", "ma", "quet"}`.
- `ky_nang_xin_xem` (B63, chỉ thêm) — `{"ten", "tep"}`: kỹ năng của riêng bàn (`toi/<tên>`) bị quét tĩnh chặn, người dùng bấm "Gửi người điều hành xem". Máy chủ kiểm tệp và quét lại (sạch thì không nhận: bàn tự bật được), đưa vào hàng chờ `de-xuat.json` loại `xem-ky-nang` kèm từng cảnh báo và đúng dòng chữ đó (máy chủ tự đọc từ `tep`, mỗi dòng tối đa 200 ký tự), không giữ cả tệp. Tối đa 5 kỹ năng chờ xem mỗi bàn. Trả `{"msg", "ma"}`. Người điều hành bấm Duyệt (chỉ bật đúng bản đó, theo mã băm, cho bàn đó và các bàn cùng người; không phát gì cho công ty) hay Từ chối kèm lý do (lệnh `tu_choi` "mã: lý do"; lý do gọn một dòng, tối đa 200 ký tự; Bỏ không lý do cũng là từ chối). Lời đáp `ky_nang_ds` có thêm `"xem": [{"ten", "sha", "kq": "cho"|"duyet"|"tu-choi", "ly_do"}]` của bàn và các bàn cùng người: khoá `cung_nguoi` của `cau-hinh.json` = `{"<bàn phụ>": "<bàn chính>"}` (`mien.cung_nguoi`, một tầng). Bàn chỉ nhận kết quả khớp mã băm nội dung kỹ năng đang có trên máy; duyệt thì bật, sửa kỹ năng sau đó là phải xin lại. Không có đường nào ở bàn bật kỹ năng bị chặn khi chưa có Duyệt, kể cả bàn có quyền duyệt. Bàn bản cũ bỏ qua khoá `xem`; máy chủ bản cũ trả lỗi "Loại tin không hợp lệ." cho tin này.
- **B76 (chỉ thêm)**: lời đáp `ky_nang_ds` có thêm `"tong"` (số mục đang phát của cả thư viện, kể cả mục bàn này không được nhận; `0` là công ty chưa đưa mục nào lên) và `"de_xuat": [{"ma", "kq": "cho"|"duyet"|"bo", "khoa", "phien_ban"}]`: kết quả các kỹ năng bàn này và bàn cùng người đã gửi bằng `ky_nang_de_xuat` (tối đa 60 mục, mới nhất sau cùng; `khoa` là tầng người điều hành chọn lúc duyệt, `phien_ban` là bản máy chủ phát, `0` khi chưa duyệt). Bàn chỉ khớp theo mã đề xuất nó đã gửi, lọc lại từng dòng và coi là dữ liệu để bày. Tin `ky_nang_de_xuat` trùng tên một mục đang phát thì máy chủ ghi lưu ý "Trùng tên với ... đang phát" vào đề xuất và coi là cập nhật (duyệt vào đúng tầng đó thành phiên bản mới, bản cũ dời vào `Cho-xoa`). Người điều hành chọn tầng lúc duyệt bằng `mã: moi ban | quy tac | vai <mã vai>`. Hàng chờ `de-xuat.json` có thêm loại `nap-bo`: người điều hành chọn một thư mục trên trang Host (cổng `/api/skill`, thân `{"phong", "lenh", "files": [{"path", "text"}]}`, cần phiên như `/api/act`; khoá máy của cửa MCP không mở cổng này), mỗi mục của thư mục thành một đề xuất mang chung mã bộ `lo` (6 ký tự hex); không mục nào được phát khi chưa duyệt, mục quét bẩn chỉ bỏ được. Bàn bản cũ bỏ qua hai khoá mới.
- `ho_so` — `{"ho_so": {...}}`: hồ sơ trạm (vai, việc chính, loại giấy tờ, phần mềm; JSON tối đa 4000 byte) → `{"goi_y": [{"khoa", "ly_do"}]}` theo vai của bàn và từ trùng với mô tả kỹ năng.
- **Trợ lý máy chủ** (phòng Kỹ Năng): Claude chạy bằng tài khoản đăng nhập trên máy chủ, phiên không công cụ (`--tools "" --restricted --strict-mcp-config`), chữ đưa vào là bản Drive máy chủ đã kéo (chỉ đọc; giấy tờ nhạy cảm và tệp không có chữ không bao giờ đưa). Chỉ đề xuất vào hàng chờ `Nhat-ky\de-xuat.json`: phân loại và tên chuẩn cho tài liệu Drive mới, kiểm hợp đồng theo `quy-tac/cong-ty/dieu-khoan-hop-dong` (chưa có thì không kiểm), tóm tắt cuối ngày (`gio_tom_tat`, mặc định 17:30), sửa kỹ năng từ phản hồi, đánh giá kỹ năng bàn gửi. Duyệt đề xuất về tài liệu chỉ là ghi nhận: máy chủ không ghi Drive. Trần lượt mỗi ngày `tran_claude_host` (mặc định 40; 0 là không đặt) cộng trần chung `tran_goi_ai`; `claude_host: "0"` tắt hẳn. Nhật ký lượt `Nhat-ky\claude-host-luot.jsonl` = `{"luc", "ngay", "viec", "ok", "giay", "chu_vao", "chu_ra"}`, không có nội dung.

- **Đường hộp thư** (B78, Bàn Việc 131, chỉ thêm). Mạng nào cũng phải chạy, cùng cách mục 23 (B71): kênh bàn là đường nhanh, hộp thư đồng bộ là đường luôn có. Bàn Việc thử kênh bàn trước; không nối được thì dùng hộp thư. Tệp nào cũng là `.json` trong `_hop-thu`, Syncthing chở theo `.stignore` B49, kênh bàn cũng chở (bảng đường mục 22 thêm `kn-ds.json`, `kn-muc` phía máy chủ và `kn-hoi` phía bàn).
  - Bàn ghi phiếu `_hop-thu/kn-hoi/<13 chữ số mili giây>-<mã>.json` = `{"v": 1, "loai", "d", "luc"}` cho `ky_nang_de_xuat`, `ky_nang_xin_xem`, `phan_hoi`, `ho_so` và `ky_nang_ds` (chỉ `dang_dung`, sau mỗi lượt đồng bộ qua hộp thư). Phiếu tối đa 1 MB, quá hai ngày thì máy chủ trả lỗi, không làm.
  - Máy chủ (`may_chu/ky_nang_hop.py`, 5 giây một lượt) xử lý mỗi phiếu một lần bằng đúng hàm kênh mục 21, sổ `Nhat-ky/kn-hop.json` giữ dấu phiếu đã làm 3 ngày. Rồi đẩy `_hop-thu/kn-ds.json` = `{"v": 1, "ds": <lời đáp ky_nang_ds của bàn đó, null khi lỗi>, "tra": {"<tên phiếu bỏ .json>": {"ma"?, "msg"?, "error"?, "quet"?, "goi_y"?}}, "luc"}` cho mọi bàn mỗi phút và ngay khi bàn có phiếu mới; cùng `_hop-thu/kn-muc/<n>.json` = `{"v": 1, "muc": {"<khoá>": {"phien_ban", "sha", "cung", "tep"}}, "luc"}` (chữ các mục bàn đó được nhận, mỗi tệp tối đa 1 MB, dựng lại khi `phien_ban_luat` của bàn đổi; tệp thừa ghi đè `muc` rỗng, không xoá).
  - Bàn đọc `kn-ds.json` như lời đáp `ky_nang_ds`, lấy chữ từng mục ở `kn-muc` thay cho `ky_nang_lay` và kiểm lại `sha` như đi mạng (sai thì bỏ qua mục đó). Có trả lời thì bàn bỏ phiếu của mình.
  - Bàn Việc 131: kỹ năng của tôi quét sạch thì tự gửi `ky_nang_de_xuat` ngay khi thêm (người dùng không phải bấm). `tram.ky_nang` thêm `duong: {kenh: "lan"|"hop-thu"|"chua-noi", luc}` (lần nhận danh sách cuối, giây) và `dx.tt` thêm `gui` (đã ghi phiếu, máy chủ chưa nhận) và `loi` (kèm `dx.ly_do`; bấm Đề xuất để gửi lại). Máy chủ: bàn gửi lại đúng bản đã gửi (cùng khoá và mã băm, đang chờ hay đã duyệt) thì trả đề xuất cũ, không thêm mục; bản mới của kỹ năng cùng tên đang chờ thì thay mục chờ cũ; mỗi bàn tối đa 100 kỹ năng chờ duyệt.
  - Luật chủ chốt 11/12 (chỉ thêm): lời đáp `ky_nang_de_xuat` có thêm `tt`. `duyet`: bàn thuộc `nguoi_duyet` (kể cả bàn cùng người), máy chủ tự duyệt và phát vào tầng Công ty cho mọi bàn, dù bàn gửi tầng khác. `cho`: chờ sếp duyệt. `chan`: quét thấy nguy cơ, không tự duyệt, mục vào hàng Chờ duyệt, `msg` bắt đầu bằng "Bị chặn: ". Trả lời phiếu trong `kn-ds.json` mang cùng khoá `tt`. Bàn Việc 131 trở lên bày `dx.tt` `duyet`, `cho`, `chan`; bàn cũ coi như `cho`.
  - Không nhận trùng, giống (mọi nguồn: đề xuất của bàn, bàn sếp tự duyệt, nạp bộ trên trang Host). Chữ chuẩn hoá của một mục: bỏ dòng `name`, `description` ở phần đầu `SKILL.md`, chữ thường, gộp khoảng trắng, các tệp xếp theo nội dung. Cùng mã băm chữ chuẩn hoá với một mục đang phát hay đang chờ: lỗi "Trùng với kỹ năng <tên> đã có.". Khác tên mà giống từ `kn_giong_nguong` trở lên (cau-hinh.json, 0,5 tới 1, mặc định 0,85; so theo từ bằng difflib, cặp có Jaccard tập từ dưới 0,5 thì bỏ qua): lỗi "Giống <n>% với kỹ năng <tên>.". Cùng tên khác nội dung vẫn là bản cập nhật. Trong một bộ, mục trùng hay giống mục đứng trước cũng bị lọc. Lệnh phòng `nap_bo_ep` nạp bộ mà bỏ qua luật này; không mặc định. Máy chủ ghi sự kiện khi không nhận vì trùng, giống và khi tự duyệt.
  - B78 phần 2 (Bàn Việc 133, chỉ thêm). `ky_nang_de_xuat_lo` `{"lo": "<mã lần quét của bàn>", "ds": [<như ky_nang_de_xuat>]}`: tối đa `LO_TOI_DA` (50) mục một tin, mỗi mục qua đúng luật một đề xuất; trả `{"kq": [{"ten", "tt": "duyet"|"cho"|"chan"|"loi", "ma"?, "ly_do"?}], "lo": "<mã bộ>"}`. Mục mới đang chờ của cùng một lần quét mang chung mã bộ: người điều hành duyệt cả bộ bằng một mã. Trả lời phiếu trong `kn-ds.json` thêm khoá `kq`. Máy chủ không lập được danh sách cho bàn thì `kn-ds.json` vẫn ghi, `"ds": null` kèm `"loi"` (câu cho người đọc, tối đa 300 ký tự); bàn ghi lý do đó, không im lặng.
  - Sếp duyệt trên Bàn Việc (chỉ thêm). Lời đáp `ky_nang_ds` cho bàn thuộc `nguoi_duyet` (kể cả bàn cùng người) có thêm `"cho_duyet": [{"ma", "ten", "khoa", "nguon", "mo_ta", "ly_do", "quet", "luc", "lo", "so_tep", "skill"}]` (kỹ năng các bàn đề xuất đang chờ, cũ trước, tối đa 30; `skill` là chữ `SKILL.md` cắt còn 6.000 ký tự) và `"vai_co": [mã vai]`. Bàn thường không có hai khoá này. Tin mới `ky_nang_quyet` `{"ma", "lenh": "duyet", "tang": "moi ban"|"vai <mã vai>"}` hay `{"ma", "lenh": "bo", "ly_do"}` (cũng đi phiếu hộp thư): máy chủ xét lại quyền (bàn không thuộc `nguoi_duyet` thì lỗi), chỉ nhận đề xuất `ky-nang-moi` đang chờ, tầng chỉ mọi bàn hay một vai đã có; mục bị quét chặn không duyệt được. Trả `{"msg"}` hay `{"error"}`. Không duyệt thì lý do (một dòng, tối đa 200 ký tự) về bàn đã gửi: mục `de_xuat` của `ky_nang_ds` có `kq: "bo"` thêm `"ly_do"`. Máy chủ bản cũ trả "Loại tin không hợp lệ." cho tin này.
  - Phía bàn, Bàn Việc 133: `/api/ky-nang-them` nhận thêm `"gui": false` (lưu, chưa gửi, đánh dấu chờ gửi). `/api/ky-nang` thêm lệnh `de-xuat-lo` (gửi theo lô mọi mục sạch đang bật còn chờ gửi; trả `{"ok", "xep", "lo"}`), `gui-lai` (các mục gửi lỗi), `de-xuat-het` (mọi mục sạch đang bật chưa từng gửi), `duyet` `{"ma", "tang"}` và `khong-duyet` `{"ma", "ly_do"}` (chỉ khi `ma` có trong `cho_duyet`). `tram.ky_nang` thêm `cho_duyet` (null ở bàn thường), `vai_cong_ty`; mỗi kỹ năng của tôi thêm `cho_gui`; `dx.ly_do` có cả lý do sếp không duyệt.
  - Thư viện công ty (chủ chốt 11/12 lúc 11:35, đổi luật 1b; khuôn tin giữ nguyên, chỉ thêm khoá). Tầng mới `ky-nang/thu-vien/<tên>` (tuỳ chọn). Bàn thuộc `nguoi_duyet` đẩy lên (`ky_nang_de_xuat`, `ky_nang_de_xuat_lo`) thì máy chủ vẫn rà, vẫn lọc trùng, giống, rồi lưu vào tầng này, không phát bắt buộc cho bàn nào: `tt` vẫn là `duyet`, `khoa` là khoá thư viện, `msg` "Đã lưu lên công ty. Bàn nào cần thì kéo về.". Bàn đẩy giữ kỹ năng trong Của tôi, đang bật. Quy tắc công ty và các kỹ năng đã duyệt trước đó giữ tầng cũ. Bàn thường đẩy lên vẫn chờ sếp duyệt; `ky_nang_quyet` nhận thêm `"tang": "thu vien"`.
  - Kéo về (chỉ thêm). Lời đáp `ky_nang_ds` cho mọi bàn có thêm `"thu_vien": [{"khoa", "ten", "mo_ta", "duyet", "phien_ban"}]` (tối đa 3.000 mục). Tin `ky_nang_ds` nhận thêm `"keo": [khoá thư viện]`: máy chủ nhớ bàn đã kéo gì (`ho-so-ky-nang.json`, khoá `keo`, tối đa 3.000), tin không kèm `keo` (phiếu hộp thư cũ) giữ danh sách đã nhớ. Mục thư viện chỉ có trong `ds` và `kn-muc` của bàn đã kéo nó; `ky_nang_lay` cho phép mọi khoá thư viện. Bàn Việc 133 ghi lại phiếu `ky_nang_ds` (kèm `keo`) ngay khi người dùng kéo về hay bỏ.
  - Đổi tầng (chỉ thêm). Tin `ky_nang_doi_tang` `{"khoa": "<khoá thư viện>", "tang": "moi ban"|"vai <mã vai>"}`, chỉ bàn thuộc `nguoi_duyet`: máy chủ phát bản đó vào tầng mới (giữ người duyệt cũ) và chuyển thư mục thư viện vào `Cho-xoa`. Chỉ đổi được mục thư viện; tầng đích đã có mục cùng tên thì lỗi. Trang Host làm cùng việc bằng lệnh phòng `duyet` với `<khoá thư viện>: moi ban` (thẻ phòng hiện lệnh này cả khi không có gì chờ duyệt, nếu thư viện có mục).
  - Mục trùng (chủ chốt 11:35, chỉ thêm). Trong `kq` của `ky_nang_de_xuat_lo`, mục không nhận vì trùng hay giống vẫn `"tt": "loi"` (bàn cũ hiểu như trước) và thêm `"trung": {"ten": "<mục đã có>", "giong": <phần trăm, 100 là trùng hết>, "o": "cong-ty"|"cho", "mo_ta"}` (`o`: mục đã có đang phát, hay đang chờ duyệt, kể cả ngay trong lần thả đó). Vài mục trùng không làm hỏng cả lô.
  - Phía bàn, Bàn Việc 133 (thêm): `/api/ky-nang` thêm `keo` `{"ds": [khoá thư viện]}` (trả `{"ok", "them"}`), `bo-keo` `{"ma"}`, `doi-tang` `{"ma", "tang"}` (bàn sếp); `cai` với khoá thư viện là kéo về một mục. `tram.ky_nang.kho` thêm mục thư viện `{"ma", "ten", "mo_ta", "nguoi", "phien_ban", "thu_vien": true, "da_cai", "keo"}`; mục đã kéo về nằm trong `dang` với `nguon: "thu-vien"`. `dx.tt` thêm `trung` (kèm `dx.trung` như trên; bàn đọc cả câu "Trùng với…", "Giống n%…" của máy chủ cũ): không phải lỗi, `gui-lai` không gửi lại.
  - Gợi ý theo việc (chủ 11/12 lúc 12:26, chỉ thêm). Lời đáp `ky_nang_ds` thêm `"goi_y_tv": [{"khoa", "diem", "ly_do"}]` (tối đa 20, hợp nhất trước). Máy chủ tính sẵn cho từng bàn, giữ 10 phút, không gọi AI, không dịch vụ ngoài: khớp cụm hai chữ trong tên và mô tả kỹ năng thư viện với loại việc của người ngồi bàn (sơ đồ người, `loai_viec`), chữ các việc người đó giao, nhận hay phụ trong 30 ngày, và câu người đó tìm tài liệu (sổ học). Chỉ dùng việc và câu tìm của chính người đó; bỏ mục bàn đã kéo; cụm có trong quá nhiều kỹ năng không tính. `ly_do` là câu cho người đọc ("Vì bạn làm công nợ.").
  - Phía bàn, Bàn Việc 133 (thêm): mục thư viện trong `tram.ky_nang.kho` thêm `goi_y` (lý do; rỗng nếu không gợi ý, đã kéo hay đã bỏ), `goi_y_hang`, `cua_toi` (bàn này đã gửi lên). `/api/ky-nang` thêm `bo-goi-y` `{"ma"}`: chỉ nhớ trên bàn, không gửi máy chủ. Mỗi việc xong trong danh sách Việc của tôi thêm `goi_y_kn: [{"ma", "ten"}]` (tối đa 2, khớp tên kỹ năng thư viện chưa kéo với chữ việc), lời đáp của trợ lý thêm một dòng nhắc. Bàn không tự kéo.
- **Trợ lý tự soạn kỹ năng theo thói quen** (B79, Bàn Việc 135, chỉ thêm).
  - Máy chủ (phòng Kỹ Năng, việc `tu-tao` mỗi ngày một lượt) đọc việc đã xong 30 ngày của từng người trong `_hop-thu/viec-xong` (`hop_thu.viec_xong`: tiêu đề, lời giao, kết quả; bỏ việc đã huỷ) và gom theo chữ của tiêu đề, không gọi AI. Cụm từ `kn_tu_tao_n` việc trở lên (cau-hinh.json, 2 tới 50, mặc định 3) mà chưa có kỹ năng thư viện cùng nghĩa thì thành ứng viên. Cụm có việc nhạy cảm (lương, nhân sự, pháp lý, hợp đồng lao động, bảo hiểm xã hội) không bao giờ thành ứng viên.
  - Claude máy chủ soạn `SKILL.md` trong hạn lượt mỗi ngày (tối đa 3 bản mỗi lượt, mỗi người một bản), cùng phiên không công cụ như trợ lý máy chủ. Lời soạn gồm lời giao, kết quả, câu sửa "Chưa đúng" của chính người đó và quy tắc công ty, bọc trong khối DỮ LIỆU. Chỗ thiếu mẫu thật ghi `[CẦN CUNG CẤP: ...]`. Bản nháp có số dài, tên riêng lấy từ việc hay chữ nhạy cảm thì bỏ. Bản nháp qua `kiem_tep`, quét tĩnh và lọc trùng, giống B78 như mọi kỹ năng.
  - Sổ `Nhat-ky/tu-tao-ky-nang.json` = `{"v": 1, "ds": [{ma, ban, viec, n, core, tep, tt, luc, ...}], "tat": [<bàn>]}`. `tt`: `moi`, `hong`, `dung-thu`, `bo`, `luu`. Khoá `ban` là bàn chính của người (`cung_nguoi`); mọi bàn của người đó thấy cùng đề xuất.
  - Lời đáp `ky_nang_ds` thêm `tu_tao`: `[{ma, viec, n, ten, mo_ta, tep, tt, hq}]` chỉ của người hỏi, và `tu_tao_tat` (bool). `tt` chỉ là `moi`, `dung-thu`, `luu`. `hq` = `null` hay `{truoc, sai_truoc, sau, sai_sau, du, tot, giam}` (số việc và số lần "Chưa đúng" trước và sau khi dùng thử, `du` khi đã đủ 7 ngày, `giam` là phần trăm bớt bị sửa). Tắt cho cả công ty (`ky_nang_tu_tao: "0"`) hay tắt cho người này thì `tu_tao` rỗng. Vì đi trong `kn-ds.json`, đề xuất đến bàn qua cả kênh bàn lẫn hộp thư.
  - Loại tin mới `tu_tao_bam` = `{ma, lenh: "dung"|"bo"|"tat"|"bat"}` (kênh bàn và phiếu `kn-hoi`): ghi người dùng đã dùng thử, bỏ, tắt hay bật lại gợi ý của riêng họ. `ky_nang_de_xuat` thêm `tu_tao` (mã đề xuất, tuỳ chọn): máy chủ đánh dấu `luu`, phần duyệt theo luật B78 (bàn sếp tự duyệt, bàn khác chờ duyệt).
  - Bàn Việc 135: `/api/ky-nang` thêm lệnh `tro-ly-dung {ma, chu?}` (bật kỹ năng vào `toi/<tên>` cho riêng người dùng, kèm `tro_ly`, không tự gửi lên công ty; `chu` là `SKILL.md` đã sửa, vẫn qua kiểm tệp và quét), `tro-ly-bo {ma}`, `tro-ly-tat`, `tro-ly-bat`. Giới hạn thân lệnh của `/api/ky-nang` lên 1.200.000 byte. `tram.ky_nang` thêm `tu_tao` (mỗi mục thêm `chu`, `da_dung`), `tu_tao_tat`; mục `toi` thêm `tro_ly`, `hq`. Lệnh `de-xuat-het` của B78 bỏ qua mục có `tro_ly`: kỹ năng trợ lý chỉ lên công ty khi người dùng bấm Lưu lên thư viện công ty (`de-xuat`).
  - Trang điều hành chỉ thấy số đếm (đề xuất đã tạo, đang dùng thử, đã lưu lên thư viện) ở thẻ phòng Kỹ Năng, không thấy tên việc hay nội dung.
- **Kho kỹ năng công ty, kỹ năng chỉ máy tôi, hệ thống soạn** (B81, chỉ thêm; Bàn Việc 139):
  - Dòng sổ thư viện (`ky-nang/thu-vien/<tên>`) thêm hai cờ: `an` (lúc sếp gỡ khỏi kho: mục rời danh mục và không tính trùng, bàn đã kéo về vẫn nhận bản đang có; sếp đẩy lại thì cờ mất) và `he_thong` (`cho`: hệ thống soạn, chờ sếp xem, không phát cho bàn nào, `ky_nang_lay` trả lỗi; `giu`: sếp đã giữ, phát như mục thư viện).
  - Lời đáp `ky_nang_ds`: mục `thu_vien` thêm `he_thong` (`cho`|`giu`, chỉ khi có). Mục `cho` chỉ có trong lời đáp cho bàn sếp, kèm `skill` (6.000 ký tự đầu của `SKILL.md`).
  - Loại tin mới, chỉ bàn sếp (bàn khác nhận `error`), qua kênh bàn và phiếu `kn-hoi`: `ky_nang_go_kho {khoa}` (khoá thư viện) và `ky_nang_he_thong {khoa, lenh: "giu"|"sua"|"bo", chu?}` (`sua` thay `SKILL.md` bằng `chu`, qua kiểm tệp, quét và luật cấm rồi giữ; `bo` dời mục vào Cho-xoa, hệ thống không soạn lại tên đó).
  - Hệ thống soạn mỗi ngày một lần (việc `he-thong` của phòng Kỹ Năng, không cần Claude): bộ khởi đầu theo 6 vai và việc mua phế liệu (`thienkhu/ky_nang_khoi_dau.py`), cộng bản nháp B79 cùng kiểu việc của từ hai người trở lên. Không soạn chủ đề lương, nhân sự, pháp lý cá nhân, không soạn kỹ năng xoá file. Tên đã soạn ghi ở `he-thong-ky-nang.json`.
  - Bàn Việc: `/api/ky-nang-them` thêm `rieng: true` (kỹ năng bật trên máy, không gửi gì lên công ty; mục `toi` mang `rieng`, không vào `de-xuat-lo`, `de-xuat-het`, `gui-lai`, không có trong `ho_so.ky_nang_dang_co`). `/api/ky-nang` thêm lệnh `dua-kho {ds}` (bỏ `rieng` các mục đã chọn rồi gửi theo lô), `go-kho {ma}` (`ma` là khoá thư viện hay `toi/<tên>`; mục của tôi về lại `rieng`), `he-thong {ma, hanh, chu?}`; hai lệnh sau chỉ bàn sếp. `de-xuat` bỏ `rieng`. `tram.ky_nang`: mục `toi` thêm `rieng`; mục `kho` thêm `he_thong`, `cho_sep`, `skill`.
  - Video bắt buộc màn Kỹ năng (chủ 16:34): tin `ky_nang_ds` (kênh bàn và phiếu `kn-hoi`) thêm `video` (số bản video Kỹ năng bàn đã xem hết, 0 khi chưa); lời đáp thêm `video_xem` (số lớn nhất bàn đó từng báo, máy chủ ghi ở hồ sơ bàn khoá `video`). Bàn cài lại nhận `video_xem` thì không bắt xem lại. `/api/ky-nang` thêm lệnh `video {vi_tri}` (giây đang xem, 0 tới 36.000) và `video {het: true}` (đã xem hết bản `VIDEO_BAN` của Bàn Việc). `tram.ky_nang` thêm `video: {ban, xong, vi_tri}`; `xong` sai thì màn Kỹ năng khoá dưới màn xem video tới khi xem hết.
- **Chọn kỹ năng bằng hộp của Windows** (B86, chỉ thêm; Bàn Việc 141): cổng cục bộ `/api/chon-ky-nang {"kieu": "muc"|"zip"}`. Bàn Việc mở hộp chọn của Windows (IFileOpenDialog, chọn nhiều thư mục hay nhiều tệp .zip; một hộp mỗi lúc), đọc tệp chữ `.md` `.txt` `.csv` tới 300 KB mỗi tệp ngay trên máy, bung .zip (tới 20 MB), trả `{"ok", "muc", "tep": [["<thư mục>/<đường trong đó>", "<chữ>"]], "bo": [["<tên>", "<vì sao bỏ qua>"]]}`, `{"ok", "thoi": true}` khi người dùng đóng hộp, hay `{"loi"}`. Không gửi gì lên công ty: trang rà rồi gửi qua `/api/ky-nang-them` như khi thả. Trang không còn ô `input type=file webkitdirectory` (hộp xám "Tải một tệp lên trang web này?" của trình duyệt).

### 21.1 Phía bàn (B46 phần B)

Bàn Việc gọi kênh bằng `kenh.gui(loai, du_lieu)` (tram/kenh.py của B44-2; chưa có thì trang ghi "chưa có" và không lấy gì). Mọi tin bàn gửi kèm `phien_ban_luat` bàn đang giữ.

- **Cổng Chuẩn bị máy**: chỉ khi Google Drive đúng tài khoản và Claude Code đã đăng nhập thì bàn mới đồng bộ luật, kỹ năng và nhận lệnh kỹ năng. Luật tài khoản (bản 90): một tài khoản đang đăng nhập Drive for desktop có email bắt đầu bằng `bls.` (một chỗ: `lo_drive.TIEN_TO_GMAIL`, không phân biệt hoa thường) và, khi máy chủ đã đăng ký Gmail cho bàn (`tai_khoan_google.gmail` của `ban-nay.json`), trùng Gmail đó (Gmail bỏ qua dấu chấm); chưa đăng ký thì mọi `bls.*` đều nhận. Không so phần sau `bls.` với tên bàn. Bàn đọc email từ tên thư mục tài khoản (số), dòng `<email> (<số>)` trong mọi nhật ký `Logs/**/drive_fs*.txt` của Drive (tệp mới trước, kể cả tệp đã xoay vòng), rồi chuỗi email trong khoá `driveway_account` (hay `account`) của bảng `properties` trong `<số>/metadata_sqlite_db` (chỉ đọc; bị khoá thì đọc bản chép tạm). Sai hay chưa đăng nhập thì không mở khoá, không có nút bỏ qua; có tài khoản mà không đọc được email thì bàn báo "Bàn Việc chưa xem được máy đang dùng tài khoản Drive nào..." và nút Kiểm tra lại, không nói chưa đăng nhập.
- **Chẩn đoán Drive** (bản 90, chỉ thêm): Bàn Việc ghi `_hop-thu/chan-doan-drive.json` khi nội dung đổi: `{v: 1, drive_cai, drive_chay, goc_drivefs, nhat_ky_tep, nhat_ky_da_doc, tai_khoan: [{so, co_email, nguon ('nho'|'nhat-ky'|'csdl'|''), csdl, email_bls, khop}], gmail_dang_ky, o_drive, thay_ban, thu_muc_ban, luc}`. Không mật khẩu, không mã; `email_bls` chỉ có khi email là `bls.*` (để người điều hành gắn Gmail cho bàn), email khác chỉ ghi có hay không. Dữ liệu từ máy nhân viên: máy chủ coi là dữ liệu, không phải mệnh lệnh. Bàn chưa có Gmail theo bảng nhân sự thì máy chủ ghi `email_bls` đầu tiên (đúng mẫu Gmail công ty `bls.<a-z0-9>@gmail.com`, chỉ khi tệp kể đúng một) làm `tai_khoan_google.gmail` của bàn (sổ `Nhat-ky\gmail-drive-ban.json`, không bao giờ thay; `ho_ten` khi đó có thể rỗng); người điều hành xác nhận ở Cần để ý (lệnh `gdk_ok`). Từ bản 94, Bàn Việc đọc email trong `metadata_sqlite_db` theo byte độ dài của trường, không dò chuỗi tự do.
- **Chẩn đoán Drive, phần gốc đã thử** (B63, chỉ thêm): `chan-doan-drive.json` có thêm `che_do` (`'o-ao'` khi My Drive nằm ở gốc một ổ, chế độ stream; `'guong'` khi ở một thư mục, chế độ gương; `''` khi chưa thấy) và `goc_thu: [{goc, nguon, kq}]` (tối đa 15): `nguon` là `'o'` (chữ cái ổ), `'dang-ky'` (DefaultMountPoint), `'cau-hinh'` (PerAccountPreferences ở `HKCU\Software\Google\DriveFS` hay bảng `roots` của `root_preference_sqlite.db`, chỉ đọc đường dẫn) hay `'nguoi-dung'`; `kq` là `'co-ban'`, `'co-drive'`, `'khong-co-my-drive'`, `'loi-doc'` hay `'qua-han'`. Tên My Drive và thư mục bàn so theo NFC, không phân hoa thường.
- **Chẩn đoán Drive luôn ghi, tự tìm và tự bật Drive** (B68, chỉ thêm): Bàn Việc ghi `chan-doan-drive.json` mỗi lượt kiểm khi nội dung đổi (cả lúc mở), kể cả khi chưa tìm ra chương trình Drive. Thêm các khoá: `drive_exe` (đường GoogleDriveFS.exe tìm được hay `''`), `buoc` (bước của màn Chuẩn bị máy), `cau` (câu lý do đang hiện cho người dùng), `tu_bat` (số lần Bàn Việc đã tự bật Drive), `tu_chon` (thư mục bàn người dùng tự chọn hay `''`), `may: {user_windows, tim_cai: [{nguon ('nho'|'tien-trinh'|'cai-dat'|'start-menu'|'registry'), thay}], drivefs, so_thu_muc_tai_khoan, o: [{o, loai, nhan}], dang_ky, cau_hinh_goc}`. `goc_thu[].nguon` có thêm `'o-drive'` (ổ mang nhãn Google Drive: là gốc Drive cả khi chưa thấy My Drive) và `'tu-chon'`; `kq` thêm `'sai'`. Luồng Drive không chạy trên máy (thiếu `ban-nay.json`, chưa có `giao_dien: "moi"`, chưa có `thu_muc_drive`, bàn kế toán) thì tệp chỉ có `{v: 1, luong: 'khong-chay', ly_do: 'chua-ban-nay'|'chua-giao-dien-moi'|'chua-thu-muc-drive'|'ke-toan', luc}`. Bàn phụ (`cung_nguoi`) nhận `giao_dien: "moi"` khi bàn chính có. Lệnh `lo-drive` thêm `chon-thu-muc` (lối thoát cuối: hộp chọn thư mục của Windows trên chính máy đó; Bàn Việc chỉ nhận thư mục đúng tên thư mục bàn, có `1_DangLam`, nằm dưới một thư mục của Google Drive và ngoài thư mục làm việc; nhận rồi thì bước Thử bỏ 1 file phải làm lại để công ty xác nhận).
- **Kỹ năng và bỏ file không chờ bước Drive** (B68 phần 2, chỉ thêm): `/api/ky-nang-them` và `/api/ky-nang` (trừ lệnh `cai`) chỉ cần phiên, không cần đủ Chuẩn bị máy; `tram.ky_nang` khi chưa đủ giữ các mục `nguon: 'toi'` trong `dang`, `kho` trống. `/api/up-drive` khi Drive chưa sẵn sàng ở bàn có bước Drive trả `{ok: true, ten, tt: 'cho-drive', cau}`: file nằm trong hàng chờ trên chính máy đó (thư mục `cho-drive` cạnh `lo-drive.json`, không phải Drive), Drive sẵn sàng thì Bàn Việc tự chép vào (không đè) và kể như một lượt bỏ file (`up_drive`, tin `bo-file`). `tram.bo_file` thêm `giu` (có nhận file vào hàng chờ không) và `cho` (số file đang giữ). Bàn kế toán, bàn chưa có luồng Drive: như cũ.
- **Drive chế độ Gương** (B68 phần 3, chỉ thêm): `chan-doan-drive.json` thêm `loi_tat_guong: [{tep, kq}]` (tối đa 5 tệp .lnk trong My Drive gương Bàn Việc đã đọc; `kq`: `hop-le` | `chua-mo` | `sai` | `khong-doc` | `qua-han`). Bàn Việc nhận thư mục bàn qua đích tệp .lnk khi đích nằm dưới `.shortcut-targets-by-id\<mã>\<tên bàn>` (đúng mã của `thu_muc_drive`); ổ ảo không có My Drive (Drive gương) không đòi mục của bàn ở gốc. Drive gương chạy, có gốc Drive mà chưa thấy thư mục bàn thì Bàn Việc tự ghi `can-giup.json` (như nút Gọi người điều hành), tối đa một lần mỗi ngày; `cau` của `can-giup.json` lấy câu lý do (`ly_do`) trước.
- **Gốc Drive lỗi đọc, thẻ một lần bấm** (B69, chỉ thêm): mục `goc_thu` có `kq: 'loi-doc'` thêm `loi` (lý do cụ thể, không đường dẫn: `<loại lỗi>/<mã lỗi Windows hay errno>@<chỗ lỗi>`, chỗ lỗi là `theo-ma` khi đọc `.shortcut-targets-by-id\<mã>`, `theo-ten` khi đọc thư mục bàn trong My Drive) và `lan` (số lần đã thử trong lượt; gốc lỗi đọc được thử lại sau 1 rồi 2 giây). Lỗi ở đường theo mã không che đường theo tên. Còn gốc lỗi đọc thì `buoc` giữ `cho-loi-tat`, không thành `chua-thay`. Lệnh `mo-trang-ban` mở trang thư mục bàn kèm `?authuser=<Gmail đăng ký của bàn>`.
- **Ổ Drive từ chối os.stat (WinError 1314)** (B69 phần 2, chỉ thêm): `goc_thu[].loi` có thêm phần lời gọi đã hỏng sau dấu hai chấm (`OSError/1314@theo-ma:stat+scandir`; `listdir` khi liệt kê thư mục theo mã lỗi). Lỗi 1314 (thiếu quyền) khi đọc thuộc tính một mục thì Bàn Việc đọc lại qua liệt kê thư mục cha (chỉ tên và thuộc tính, không mở mục); lỗi khác vẫn là chưa kiểm được. Chẩn đoán thêm `du_phong` (tối đa 5 dòng của lượt này, ví dụ `OSError/1314@theo-ma:stat>scandir-ok`) và `may.nang_quyen` (Bàn Việc chạy nâng quyền hay không; `null` khi không đọc được). Còn gốc lỗi đọc thì không có `mot_buoc`, câu lý do là `ld-loi-doc` kèm nút Gọi người điều hành.
- **Thư mục bàn chưa chia sẻ** (B69 phần 3, chỉ thêm): máy chủ đọc quyền các thư mục bàn cùng lượt đọc bảng nhân sự (`rclone lsjson -M --drive-metadata-permissions read`, chỉ đọc, chỉ trong bộ nhớ) và so với Gmail đăng ký của bàn (bàn phụ theo bàn chính). `thu_muc_drive` của `ban-nay.json` thêm `chia_se`: `true` (Gmail đó có quyền sửa thư mục bàn), `false` (chưa có), không có khoá khi máy chủ chưa biết. Bàn Việc gặp `false` ở bước `cho-loi-tat`, `chua-thay`, `ngoai-goc` thì không hiện thẻ một lần bấm, không bảo thêm lối tắt, nói `chua-chia-se` / `ld-chua-chia-se` (người dùng không phải làm gì). Máy chủ đưa bàn thiếu quyền lên Cần để ý (`chia-se-<bàn>`, mức cao, lệnh `mo_bang_ns` mở bảng nhân sự trên trình duyệt máy chủ).
- **Một người hai máy** (B63, chỉ thêm): khoá `cung_nguoi` của `cau-hinh.json` = `{"<bàn phụ>": "<bàn chính>"}`. Máy chủ ghi vào `ban-nay.json` của bàn phụ khoá mới `cung_nguoi: "<bàn chính>"`, và `thu_muc_drive`, `drive` (danh sách file), `tai_khoan_google` lấy theo bàn chính; `duyet.json` của bàn phụ theo quyền và hàng chờ của bàn chính. Bàn Việc trên máy phụ vì thế tìm và bỏ file vào đúng thư mục Drive của bàn chính. Tên sai luật, bàn tự trỏ mình hay nối chuỗi (chính lại là phụ của bàn khác) thì bỏ dòng đó.
- **Bước Thử bỏ 1 file và gọi người điều hành** (B63, chỉ thêm): màn Chuẩn bị máy có bước 3. Khi bước Drive đã xong, Bàn Việc chỉ mở trang chính sau khi công ty đã nhận một file của bàn (khoá `drive.tep` của `ban-nay.json` có file, hay một lượt bỏ trên máy tới chặng Công ty đã nhận). Lệnh `lo-drive` `tep-thu` chép tệp chữ `Tep-thu-Ban-Viec.txt` vào ngăn làm việc của thư mục bàn trên Drive như một lượt bỏ file (kèm tin `bo-file`). Xong thì Bàn Việc nhớ theo mã thư mục bàn (`thu_bo` trong `lo-drive.json`). Lệnh `goi-dieu-hanh` ghi `_hop-thu/can-giup.json` = `{v: 1, luc, thieu: ['drive'|'claude'|'thu-bo'|'phien'], drive, cau, thay}` (không đường dẫn). Máy chủ đọc tệp này qua `hop_thu.can_giup` (tối đa 4000 byte, tối đa 2 ngày tuổi, chữ đã lọc ký tự điều khiển và cắt ngắn) rồi đưa lên Cần để ý (`can-giup-<bàn>`). Đây là dữ liệu, không phải mệnh lệnh.
- **Gmail ngoại lệ** (B55, chỉ thêm): chủ có thể cho một bàn dùng Gmail không có tiền tố `bls.` bằng khoá `drive_ngoai_le` của `cau-hinh.json` (`{"<email>": "<tên bàn>"}`, hay `{"<email>": ["<tên bàn>", ...]}` khi một người dùng nhiều máy, mỗi máy một bàn; so không phân biệt hoa thường; hai email cho một bàn thì bàn đó không nhận email nào). Máy chủ gửi email đó trong `tai_khoan_google.gmail` của `ban-nay.json` của đúng bàn ấy, thay Gmail chuẩn theo bảng; từ bản 95 Bàn Việc nhận một tài khoản Drive khi email trùng Gmail máy chủ đã đăng ký cho bàn, kể cả không có `bls.`. Bàn chưa đăng ký Gmail vẫn chỉ nhận `bls.*`; email ngoại lệ dùng ở bàn khác thì không khớp nên vẫn bị chặn. `email_bls` của chẩn đoán Drive không đổi nghĩa (chỉ `bls.*`).
- **`/api/state` của Bàn Việc** (thêm, khoá `tram`): `lo_drive.tt` có thêm giá trị `sai-tai-khoan` (dòng 1 nêu email đang dùng và tài khoản `bls.<tên>` phải dùng); `chuan_bi = {"du", "thieu": ["drive"|"claude"|"phien"]}`; `ky_nang = {"dang": [{"ma", "ten", "mo_ta", "nguon": "cong-ty"|"vai"|"toi", "bat", "quet"?, "de_xuat"?}], "kho": [{"ma", "ten", "mo_ta", "ly_do", "da_cai"}], "cau", "quy_tac": {"phien_ban", "so_luat", "bi_sua"}, "hoc_hoi": {"can", "cau_hoi": [{"ma", "cau"}]}}`. Kỹ năng công ty và vai có `ma` là khoá máy chủ; của tôi là `toi/<tên>`.
- **POST** (trả `{"ok", ...}` hay `{"loi"}`): `/api/ky-nang {"lenh": "cai"|"bat"|"tat"|"xoa"|"de-xuat", "ma"}` (công ty và vai luôn bật; bật và đề xuất từ chối kỹ năng quét thấy nguy cơ); `/api/ky-nang-them {"ten", "tep": {"<đường dẫn>": "<chữ>"}}` (chỉ .md .txt .csv, có SKILL.md, quét tĩnh cùng luật máy chủ; đáng ngờ thì lưu mà không bật, trả `quet`); `/api/ho-so-tram {"tra_loi": {"phong", "viec", "giay_to", "phan_mem"}}` (gửi `ho_so`, giữ `goi_y`); B63 (chỉ thêm): `/api/ky-nang` có thêm lệnh `xin-xem` (gửi `ky_nang_xin_xem`, chỉ kỹ năng của tôi đang bị chặn); mỗi kỹ năng của tôi trong `ky_nang.dang` có thêm `duyet` (người điều hành đã cho bật đúng bản này), `giai_thich: {"vi_sao", "sua"}` (lời thường: kỹ năng muốn làm gì, nêu ổ và lệnh; sửa SKILL.md thế nào) và `xem: {"tt", "ly_do"}` hay null; `/api/ky-nang-them` trả thêm `giai_thich`. `/api/phan-hoi {"viec", "cau_sua"}` (B53, bản 93: nút "Chưa đúng" ở thẻ trả lời của trợ lý và ở việc đã xong; bàn gọn khoảng trắng, cắt `viec` còn 200 và `cau_sua` còn 800 ký tự, `cau_sua` dưới 8 ký tự thì không gửi, rồi gửi tin `phan_hoi` không kèm `khoa`; máy chủ xử lý như mục 21, không đổi gì).
- **Trên máy**: bản đã kiểm mã băm ở `%LOCALAPPDATA%\BanViec\cong-ty\` (sổ `so.json`). Luật cứng ghi thành `<thư mục làm việc>\.claude\quy-tac-cong-ty.md`, chỉ đọc; mã băm lệch với lần ghi trước thì ghi lại và kể mã `quy-tac-bi-sua` về máy chủ. Khối quy tắc trong `CLAUDE.md` đặt luật cứng trên mọi kỹ năng; luật cá nhân ở `LUAT-CUA-TOI.md`, nạp sau cùng. Kỹ năng công ty và vai chép vào `.claude/skills`, trùng tên với kỹ năng của tôi thì của công ty thắng.

## 22. Kênh bàn qua mạng nội bộ (B44)

Thay Syncthing (đã bỏ ở B43) chở hộp thư `_hop-thu`, `Chung\Claude` và `Tai-lieu-nhan` giữa máy chủ và Bàn Việc trong mạng nội bộ. Ý nghĩa mọi tệp trong hộp thư giữ nguyên như các mục trên; kênh chỉ là đường chở. Kênh **không bao giờ chở file người dùng**: file của người dùng chỉ về máy chủ qua lượt kéo Google Drive (B43).

- **Mọi mạng** (B78, chủ đặt 11/12/2026): mọi tính năng giữa Bàn Việc và máy chủ phải chạy ở mọi mạng. Kênh bàn chỉ là đường nhanh.
- Tính năng mới phải có đường hộp thư. Bàn ghi phiếu vào `_hop-thu`, máy chủ đẩy tệp trả lời về (như mục 21, 23, 24).
- Bài `tests/test_b78_moi_mang.py` giữ luật này. Mô-đun Bàn Việc hay loại tin `/ban/tin` chỉ đi mạng nội bộ thì bài hỏng.
- Ngoại lệ phải ghi tên vào danh sách trong bài đó, kèm một dòng lý do.
- **Bật**: tắt mặc định. Chủ đặt `"kenh_ban": "1"` trong `cau-hinh.json`, khởi động lại máy chủ, rồi tự mở tường lửa cho cổng này (TCP và UDP, chỉ mạng con). Cổng `kenh_ban_cong`, mặc định **8770** (8766-8768 là trang Bàn Việc trên một máy); máy chủ không chạy kênh nếu cổng này trùng cổng điều hành 8765. `/api/state` có `kenh_ban` = `{bat, chay, cong, ma_cc, ban, loi}` (`ma_cc` là mã băm chứng chỉ, `ban` là bàn nào nói chuyện lần cuối lúc nào).
- **TLS**: lần đầu bật, máy chủ tự tạo khoá RSA-2048 và chứng chỉ tự ký (`%APPDATA%\TrungTam\kenh-ban.khoa`, `kenh-ban.crt`; không ai đọc, in hay chép khoá). Bàn ghim SHA-256 của chứng chỉ (dạng DER) ở lần nối đầu và so trước khi gửi bất cứ gì; chủ so mã đó với `kenh_ban.ma_cc` trong `/api/state` của máy chủ. Lệch mã thì bàn không gửi, báo "Không tìm thấy máy chủ có đúng mã chứng chỉ đã ghim".
- **Chỉ mạng nội bộ**: địa chỉ ngoài `10/8`, `172.16/12`, `192.168/16` và máy này bị đóng trước khi bắt tay TLS. Mỗi địa chỉ tối đa 240 yêu cầu mỗi 60 giây; 5 lần vào sai trong 300 giây thì chặn tới hết cửa sổ (`mien.KENH_TOC`, `KENH_SAI`).
- **Dò tìm**: bàn thử theo tên máy, rồi địa chỉ lần trước, rồi UDP quảng bá tới cổng 8770 với `TIM-MAY-CHU 1`; máy chủ trả `{"v": 1, "ten", "cong", "ma_cc"}`. Đã ghim thì bàn bỏ qua câu trả lời mang mã khác.
- **Vào** — `POST /ban/vao`: `{"ban", "mat_khau", "xin_the": true}` (lần đầu; mật khẩu Bàn Việc, máy chủ kiểm như bàn: `tai_khoan.kiem`) hay `{"ban", "the"}` → `{"phien", "het", "the"?}`. Thẻ máy chỉ trả một lần; máy chủ giữ mã băm (`Nhat-ky\kenh-the.json`), gắn với lần cấp tài khoản: cấp lại mật khẩu là thẻ cũ hết hiệu lực; tài khoản bị khoá thì không vào được. Bàn giữ thẻ bằng DPAPI trong `_hop-thu\kenh.json`. Phiên sống 900 giây, gửi trong header `X-Phien`.
- **Bảng bên được ghi** (`mien.kenh_duong`, bản chép ở `tram/kenh.py`, kiểm thử giữ hai bản bằng nhau): trong hộp thư máy chủ ghi `viec-moi`, `huy`, `ban-nay.json`, `tai-khoan`, `cap-nhat`, `gop-y-tra`, `ngan-hang`, `quy-trinh`, `duyet.json`, `duyet-tra`, `an-giang-tt.json`, `tra`; bàn ghi `dang-lam`, `viec-xong`, `trang-thai`, `may-nay.json`, `mat-khau`, `gop-y`, `giai-trinh`, `duyet-gui`, `an-giang`, `xin` (và trả việc về `viec-moi`). Bàn chỉ gửi được tệp `.json`, `.md`, tối đa 512 KB, sâu tối đa 4 cấp; `Chung\Claude` và `Tai-lieu-nhan` chỉ máy chủ ghi.
- **Thêm vào bảng** (chỉ thêm): B59 phần 2 máy chủ ghi `sep-day.json`, bàn ghi `sep-day`, `bo-file`; B71 máy chủ ghi `giao-ds.json`, `giao-ql.json`, bàn ghi `giao-hoi` (mục 23, đường hộp thư); B73 máy chủ ghi `tin-nhan.json`, bàn ghi `tin-gui` (mục 24); B72 bàn ghi `tim` (mục 25).
- `POST /ban/ke` `{"goc": "hop"|"chung"|"nhan"}` → `{"tep": {"<đường>": [sha256, giờ sửa, cỡ]}}`; `POST /ban/lay` `{"goc", "duong"}` → nội dung tệp. Bàn lấy tệp đổi, bỏ tệp máy chủ đã bỏ nếu bản trên bàn chưa ai sửa; `Tai-lieu-nhan` người dùng đã dời đi thì không lấy lại.
- `POST /ban/gui` `{"co": {"<đường>": sha}, "gui": {"<đường>": [base64, giờ sửa]}, "bo": ["<đường>"]}` → `{"can": [...]}`. Máy chủ ghi tệp giữ giờ sửa của bàn (không quá lúc này; máy chủ biết trợ lý còn chạy theo giờ này), bỏ bản của mình khi bàn không còn tệp đó, và bỏ `viec-moi`/`tra` bàn báo đã dùng. Tệp trả về `viec-moi` không bao giờ đè bản máy chủ đang có.
- `POST /ban/tin` `{"loai", "d"}`: tin JSON của mục 21.
- **Tải tệp cài cho máy mới** (B51, thay link Drive): `GET /tai-ban-viec` trả `Cai-Ban-Viec.exe` khi tệp khớp sổ và mang bản đang phát cho mọi bàn; `GET /tai-ban-viec-thu` trả `Cai-Ban-Viec-thu.exe` khi lượt thử còn chạy và tệp mang đúng bản thử. Không cần phiên (tệp cài không chứa bí mật); vẫn chỉ địa chỉ nội bộ, cùng giới hạn tần suất. Chưa có tệp khớp thì 404. Link nằm ở thẻ **Link tải Bàn Việc** (`https://<tên máy chủ>:8770/tai-ban-viec`); trình duyệt cảnh báo chứng chỉ tự ký, trang Host hiện mã SHA-256 để đối chiếu.
- **Video hướng dẫn lần đầu** (B133): tin `video_tt` (`POST /ban/tin`, `d` rỗng) trả `{can, sha, co, xong}`: `can` là `day-du` (bàn của người quyền cao nhất), `nhan-vien` hay `''` (bàn thí điểm đầu `drive_chi_ban`, hay các bàn trong khoá `video_bo_qua`; bàn đội máy chủ); `sha` SHA-256 và `co` số byte của tệp, `''` và `0` khi máy chủ chưa có tệp (`app\video\*.mp4`, ngoài git). `POST /ban/video` (cần phiên) trả tệp video của đúng bàn đó, chưa có thì 404. Tin `video_xong` `{sha}` và `video_loi` `{loi}` (tối đa 200 ký tự) ghi vào `Nhat-ky\video-dau.json`; thẻ bàn trên trang Host hiện đã xem lúc nào. Bàn Việc chỉ khoá trang khi tệp đã tải về và khớp `sha`; lỗi hay chưa tải được thì không khoá. B135: thêm `loai` (video bàn tải về, có cả khi `can` rỗng). B136: thêm `thu` `{loại: {sha, co}}` chỉ cho bàn được miễn (bàn người điều hành), `{}` với bàn khác; `POST /ban/video` nhận `{loai}` để bàn đó tải bản xem thử, bàn khác gửi `loai` vẫn chỉ nhận video của mình. Xem thử không ghi sổ đã xem. B138: máy chủ còn đặt video vào `_hop-thu/video/<loại>.mp4` của từng bàn (bàn người điều hành: cả hai loại), rồi phiếu `_hop-thu/video/video.json` cùng dạng `video_tt` (thêm `v`); `.stignore` cho Syncthing chở `*.mp4` trong thư mục đó như `cap-nhat/Tram.exe`. Bàn dùng tệp hộp thư khi khớp `sha`; kênh không nối được thì đọc phiếu, chỉ tải qua `POST /ban/video` khi còn kênh và hộp thư chưa có.
- **Cập nhật Bàn Việc** vẫn theo mục cập nhật đã có: `Tram.exe` và `phien-ban.json` trong `Chung\Claude\tram` về bàn qua kênh; bàn so cỡ và SHA-256 với phiếu trước khi dùng, người dùng bấm Cập nhật.
- **Bàn Việc**: một luồng nền (`tram/kenh.py`, mỗi 15 giây khi thông, nghỉ lâu dần tới 120 giây khi không). Tệp chờ gửi nằm yên trên đĩa tới lượt thông sau. Chưa nối được lần nào thì thẻ Máy chủ báo "Chưa kết nối được máy chủ".
- **Một đường cho hộp thư** (B155, chỉ thêm): kênh bàn và Syncthing đi kèm (B49) chở cùng một `_hop-thu`, nên Bàn Việc chỉ để một đường chạy. Kênh vừa thông thì dừng Syncthing đi kèm (`syncthing cli operations shutdown`, chỉ bản trong `%LOCALAPPDATA%\BanViec\syncthing`; Syncthing người dùng tự cài để yên). Lượt nào không thông thì bật lại như lúc mở (`may_cai.bat_dong_bo`). Ý nghĩa tệp trong hộp thư không đổi.

## 23. Giao việc thông minh qua kênh bàn (B65, máy chủ từ 09/12/2026)

Người quyền cao nhất thả một đoạn chữ (kèm file trong Drive của mình) vào Bàn Việc; máy chủ đọc hiểu, đề xuất người nhận theo **sơ đồ người**, ghi việc và làm trọng tài. Tin đi qua `POST /ban/tin` của kênh bàn (mục 22) với `loai` bắt đầu bằng `giao_`; máy chủ biết bàn gửi từ phiên kênh, không lấy tên người từ tin. Không có tệp mới trong hộp thư (trừ đường hộp thư B71 ở cuối mục này). File không đi qua kênh hay Syncthing, quyền chia sẻ Drive không đổi: người nhận xem trước từ bản máy chủ đã kéo (B43) và mở file trên Drive bằng quyền của chính mình.

- **Sơ đồ người**: `C:\Kho\_DAU-NAO\so-do-nguoi.json` (cạnh `cau-hinh.json`, ngoài git). Chưa có thì máy chủ chép từ `van-phong/so-do-nguoi.mau.json`. `{"v": 1, "hoc_tu_nhan": N, "loai_viec": [{"ma", "ten", "tu": [từ khoá], "nguoi": [người làm được], "buoc": [{"ma", "ten", "tu"}]}], "nguoi": [{"ten", "ban": [tên bàn], "vai_tro", "cap_tren": [tên], "quyen": "cao-nhat"|"thuong", "phu_trach": {"khach", "giay_to", "khu_vuc"}}]}`. Một người nhiều bàn thì kê cả, hay theo `cung_nguoi` của bàn phụ. Người điều hành sửa bằng lệnh của phòng **Giao Việc** trên trang. `hoc_tu_nhan` 0 là đề xuất học luôn chờ duyệt; N > 0 là N lần giao cùng người cho một khách thì tự ghi.
- **Bật**: chỉ khi sơ đồ có ít nhất hai người có bàn thật. Chưa bật thì mọi tin trừ `giao_ds` trả lỗi.
- `giao_ds` `{}` → `{bat, ten, cao_nhat, tu_giao, claude, loai_viec, nguoi: [{ten, co_ban, vai_tro}], luc, cua_toi, cung_lam, da_giao, theo_doi, nhieu_nguoi}`. Bàn ngoài sơ đồ chỉ nhận `{bat: false, ten: "", cao_nhat: false}`. Mỗi việc: `{ma, tu, kieu, den, phu, ung, nhan, chiu, tieu_de, noi_dung, ghi_chu, khach, sdt, loai, han, tep, ten_tep, luc, tt, ly_do, doi, nhac, ket, ket_cu, lan, chuyen, so_chuyen, sua, phai_xem, bo_sung, phan, lich, xem, chuyen_nhieu}`, thêm `ban_ron` trong `da_giao`.
- `giao_doc` `{chu, tep?, khach?, sdt?, loai?, buoc?, han?}` (chỉ người quyền cao nhất) → `{doc, de_xuat, trung, claude_doc, tep}`. `doc` = `{tieu_de, loai, buoc, ten_viec, khach, sdt, sdt_khac, khach_cu, giu, han, ghi_chu, ro, hoi_khach, khach_goi_y, goi_y_loai}`. `de_xuat` = `{chon, ung_vien: [{ten, ly_do, mo, ban_ron}], khac, hoi, khach_moi}`; `chon` rỗng (ngang nhau, khách mới, chưa rõ loại) thì Bàn Việc hỏi, không tự chọn. Ô người giao sửa trên thẻ gửi lại kèm theo.
- `giao_gui` `{noi_dung, tieu_de?, ghi_chu?, khach?, sdt?, loai?, buoc?, han?, tep?, kieu: "mot"|"cung"|"ai_truoc", den?, phu?, ung?, doi?, de_xuat?, gop?, id?}` → `{msg, ma}`. `gop` là mã việc trùng đang mở để gộp vào. `id` (tối đa 40 ký tự) gửi lại sau khi mất mạng thì không giao hai lần.
- `giao_bam` `{ma, lenh, id?, ...}`: `nhan`, `tra` `{ly_do}`, `chuyen` `{cho, ly_do}`, `xong` `{tep?|ten_tep?, ghi_chu?}`, `nop_phan`, `da_xem`; người giao `duyet`, `tra_lai` `{ly_do}`, `sua`, `huy`, `giao_lai` `{cho}`; nhóm quyền cao `gop` `{chu}`. Trả như `giao_ds` của người bấm, kèm `msg` hay `error`. Kiểu ai nhận trước: máy chủ xét theo thứ tự tin tới, người tới sau nhận lỗi "X đã nhận trước lúc HH:MM".
- **Trạng thái** (`tt`): `cho` (chờ nhận), `nhan` (đang làm), `nop` (đã nộp, đang chờ file về máy chủ), `xem` (chờ người giao xem), `xong`, `tra` (về người giao), `huy`. File kết quả lên hàng chờ duyệt B59 như mọi file: Duyệt hay Trả lại ở đó cũng đóng hay mở lại việc.
- **Ai thấy**: người giao, người làm (chính, phụ, người được chuyển tới), cấp trên trực tiếp của người làm, nhóm quyền cao nhất. Bàn khác không thấy.
- **Sổ**: `Nhat-ky\giao-viec.json` (máy chủ). Nhật ký máy chủ (phòng `giao-viec`) ghi ai giao việc gì cho ai, lúc nào, đổi người mấy lần, và từng lần nhận, chuyển, nộp, duyệt.
- **Màn Quản lý** (B70, Bàn Việc 118, chỉ thêm): `giao_ds` thêm `quan_ly` (đúng khi người của bàn có quyền cao nhất trong sơ đồ, hay bàn nằm trong `nguoi_duyet`; bàn phụ theo bàn chính). Bàn ngoài sơ đồ mà là người duyệt nhận `{bat: false, ten: "", cao_nhat: false, quan_ly: true}`. Mỗi việc thêm `uu_tien` (`"gap"` hay `""`) và `nhac_tay` (`{ai, luc, chu}` hay `null`: lời nhắc gần nhất của người quản lý; Bàn Việc của người làm hiện lời nhắc trên thẻ và báo một dòng).
  - `giao_ql` `{}` (chỉ bàn có `quan_ly`; bàn khác nhận `{error}`) → `{can: {duyet: [{ban, nguoi, ten, tu}], cho_nhan: [mã], tra: [mã], chuyen_nhieu: [mã], giup: [{nguoi, ban, luc, cau}]}, chay: {tong, sap_han: [mã], tre_han: [mã]}, nguoi: [{ten, vai_tro, co_ban, giu, gap: {ma, ten, han, uu_tien}|null, cuoi, mo, drive: {nac: 0-5, ket, nac6?, luc?}|null, ban?, phu_trach?: {khach, giay_to, khu_vuc}, lam_duoc?: [tên loại việc]}], viec: [{ma, ten, tu, den, phu, ung, chiu, khach, loai, tt, han, luc, han_tt: "tre"|"sap"|"", uu_tien, so_chuyen, ly_do, nhac_tay, cuoi}], luc}`. Chỉ dùng dữ liệu đã có: sổ giao việc, sơ đồ người, file chờ duyệt chưa ai xét (tên đã che chữ giống bí mật), lần cuối bàn nói với máy chủ, kênh bàn hỏi trong 90 giây (`mo`), `chan-doan-drive.json` (`ket` là nấc đang kẹt: `cai`, `chay`, `tai-khoan`, `thu-muc`, `thu-bo`; B69, chỉ thêm: `ket` có thêm `chia-se`, `nac6` là số nấc đã qua trên sáu nấc có `chia-se` sau `tai-khoan`, `luc` là lúc máy ghi chẩn đoán; `nac` giữ nghĩa năm nấc), `can-giup.json`. Việc đã đóng quá 30 ngày không vào `viec`; tối đa 300 việc. `sap_han`: hạn là hôm nay hay ngày làm việc kế tiếp (thứ hai tới thứ bảy). Bàn Việc hỏi `giao_ql` sau mỗi `giao_ds` khi `quan_ly` đúng và kể ở `/api/state` `tram.giao.ql`; `giao_ql` không xếp hàng khi mất mạng.
  - `giao_ql` thêm `can.ban_cu: [{ai, ban, moi, gio}]` (B171, chỉ thêm, Bàn Việc 159): bàn có `may-nay.json` còn mới mà kể số bản dưới bản đang phát hành, khi bản đó đã ra quá 24 giờ; `ai` là tên bàn, `gio` là số giờ từ lúc bản mới ra. Cùng luật (`mien.ban_cu_lau`) dựng khoá `ban_cu` của `/api/state` máy chủ và mục Cần để ý `ban-cu-<bàn>`.
  - `giao_ql` thêm `nhac_duyet: [{ban, ten, tu}]` (file đã nhắc người duyệt hôm nay mà vẫn chờ) và `cuoi_ngay: [{ngay, luc, dong: [câu], ngan, so: {xong, moi, mo, tre, giup, duyet}}]` (tóm tắt cuối ngày, mới nhất trước, 14 ngày; chỉ người quyền cao nhất, người khác nhận `[]`). `ngan` là bản 2-3 câu Claude máy chủ viết lại chỉ từ `dong` (phiên không công cụ), rỗng khi không có Claude.
  - Nhắc tự động (máy chủ tính theo giờ làm `gio_lam_tu`/`gio_lam_den`, mặc định 07:30-17:30, thứ hai tới thứ bảy): mỗi việc nhiều nhất một lần mỗi ngày, ưu tiên `qua_han` (nhắc lại mỗi ngày làm việc tới khi nộp), rồi `sap_han`, rồi `cho` (chờ Nhận của B65). Dấu nằm trong `nhac` của việc như B65, thêm `nhac.ngay` (`YYYY-MM-DD` lần nhắc tự động cuối); thẻ của người làm và người giao đọc cùng dấu này. File chờ duyệt quá `nhac_duyet_gio` giờ làm (mặc định 4) thì nhắc người duyệt, mỗi file một lần mỗi ngày (sổ `giao-viec.json` khoá `nhac_duyet`). Tóm tắt cuối ngày lập lúc `tom_tat_cuoi_ngay` (mặc định 17:00) mỗi ngày làm việc, ghi `Nhat-ky\tom-tat-cuoi-ngay.json`; không gửi thư.
  - `giao_bam` thêm `uu_tien` `{muc: "gap"|""}` và `nhac` `{chu?}` (tối đa một lần mỗi giờ cho một việc). Nhóm quyền cao nhất làm được `sua`, `huy`, `giao_lai`, `uu_tien`, `nhac` thay người giao, theo đúng luật của các lệnh đó; `duyet`, `tra_lai` vẫn chỉ người giao.
- **Đường hộp thư** (B71, Bàn Việc 120, máy chủ từ 10/12/2026, chỉ thêm). Mạng nào cũng phải chạy: kênh bàn (mục 22) là đường nhanh, hộp thư đồng bộ là đường luôn có. Bàn Việc thử kênh bàn trước; không nối được thì dùng hộp thư, người dùng không phải chọn. Tệp nào cũng là `.json` trong `_hop-thu`, Syncthing chở theo `.stignore` B49, kênh bàn cũng chở (thêm vào bảng đường của mục 22).
  - **Phiếu** (bàn ghi): `_hop-thu\giao-hoi\<13 chữ số mili giây>-<mã>.json` = `{v: 1, loai: "giao_doc"|"giao_gui"|"giao_bam", d, luc}`, tối đa 64 KB. `d` y như tin kênh bàn. `<mã>` là `id` của lệnh (`giao_gui`, `giao_bam`), hay `d` + 16 chữ hex băm của `d` (`giao_doc`: hỏi lại cùng nội dung là cùng phiếu). Tên xếp theo lúc ghi. Còn phiếu lệnh chưa có trả lời thì lệnh mới cũng thành phiếu, xếp sau; kênh bàn nối lại thì bàn gửi các phiếu đó qua kênh theo thứ tự. Bàn bỏ phiếu khi đã có trả lời. `giao_ds`, `giao_ql` không đi phiếu.
  - **Máy chủ xử lý** mỗi 5 giây, phiếu của mọi bàn có thật (trừ bàn tự đăng ký chưa xác minh), theo tên, bằng đúng hàm kênh của tin `giao_*` dưới cùng một khoá. Bàn gửi là bàn có thư mục chứa phiếu. **Ai nhận trước** là theo thứ tự máy chủ xử lý phiếu và tin kênh bàn, không theo giờ trên máy bàn. Mỗi phiếu xử lý một lần (sổ `Nhat-ky\giao-hop.json`, giữ 3 ngày); `id` đã làm thì không làm lại, dù tới qua kênh bàn hay phiếu. Phiếu sai dạng hay ghi quá 2 ngày thì trả `{error}`, không làm.
  - **Máy chủ đẩy** (tệp của máy chủ, ghi khi nội dung đổi, ngay sau khi có phiếu; mọi bàn được xét lại mỗi 20 giây, nội dung không đổi thì mười phút mới ghi lại): `_hop-thu\giao-ds.json` = `{v: 1, ds, tra: {<tên phiếu không đuôi>: trả lời}, luc}` cho mọi bàn. `ds` y như trả lời `giao_ds` của bàn đó (bàn chỉ thấy việc của mình). `tra` giữ 30 phiếu gần nhất của bàn: lệnh thì `{msg?, error?, ma?}`, đọc hiểu thì `{doc, de_xuat, trung, claude_doc, tep}` hay `{error}`. `_hop-thu\giao-ql.json` = `{v: 1, ql, luc}` chỉ cho bàn có `quan_ly`; bàn khác còn tệp cũ thì nhận `{ql: null}`. Tệp quá 3 MB thì không ghi. Bàn Việc dùng `ds`, `ql` của tệp khi kênh bàn không nối được, nên mở lên là có ngay, không phải hỏi.
  - **Trang Bàn Việc**: lệnh đi phiếu trả `{cho_gui: true, msg}` (đang gửi); có trả lời thì `/api/state` `tram.giao.tra` thêm `{luc, ok}` hay `{luc, loi}` và trang báo một lần. Đọc hiểu đi phiếu trả `{cho_hop: true, msg}`, trang hỏi lại mỗi 3 giây (tối đa 2 phút). `tram.giao` thêm `kenh` (`lan`, `hop-thu`, `chua-noi`) và `tu` (lúc bắt đầu chờ). Bàn người quản lý (quyền cao nhất, `quan_ly`, hay có `duyet.json`, `sep-day.json` với quyền) luôn thấy mục Quản lý và Giao việc; chưa có dữ liệu thì màn ghi đang lấy, quá 2 phút thì ghi lý do.
  - **Chẩn đoán**: `may-nay.json` thêm `giao: {kenh: "lan"|"hop-thu"|"chua-noi", luc, cho, mo}` (lần cuối nhận danh sách việc, số lệnh còn chờ trả lời, cửa sổ Bàn Việc mở trong 90 giây). Màn Quản lý tính `mo` của người là đúng khi kênh bàn hỏi trong 90 giây, hay `may-nay.json` sửa trong 3 phút có `giao.mo` đúng. Máy chủ lọc (`hop_thu.may_nay`) và trang điều hành hiện ở màn Bàn làm việc của từng bàn.
- **Giao cho ai, ai đã xem** (B73, Bàn Việc 128, máy chủ từ 11/12/2026, chỉ thêm).
  - `giao_ds` của người quyền cao nhất: mỗi phần tử `nguoi` thêm `mo` (cửa sổ Bàn Việc của người đó đang mở, cùng cách tính với `giao_ql`), `phu_trach` `{khach, giay_to, khu_vuc}` và `lam_duoc` `[tên loại việc]`. Người khác vẫn chỉ nhận `{ten, co_ban, vai_tro}`.
  - `giao_bam` thêm lệnh `thay` `{ma}`: Bàn Việc của người được giao tự gửi một lần khi bày việc lên màn Việc của tôi, không do người dùng bấm. Máy chủ ghi `thay[<tên>] = lúc` vào việc, chỉ cho người làm chính, người phụ, người được gửi kiểu ai nhận trước và người đang được chuyển tới; người khác gửi thì không đổi gì, không lỗi. Mỗi người ghi một lần; không vào `lich`, không lên nhật ký. `giao_lai` xoá `thay` cùng `nhan`. Mỗi việc trong `giao_ds` thêm `thay` `{tên: lúc}` (việc ghi trước bản này là `{}`). Xem chưa phải là nhận: `tt` không đổi.
  - Bàn Việc không báo gì cho người dùng về lệnh `thay`: không vào `tram.giao.cho_gui`, không thêm dòng vào `tram.giao.tra` (kể cả khi máy chủ bản cũ trả "Lệnh không hợp lệ."), không ghi nhật ký. Dấu của một việc đang chờ trong hộp thư thì không ghi thêm phiếu.
  - `giao_gui` cho người chưa có Bàn Việc vẫn được ghi (`tt: "cho"`); `msg` nói rõ người đó chưa có Bàn Việc và việc chờ tới khi họ cài.

## 24. Nhắn tin giữa các Bàn Việc (B73, máy chủ từ 10/12/2026)

Người dùng Bàn Việc nhắn chữ cho nhau. Bàn không bao giờ nói thẳng với bàn: mọi tin đi qua máy chủ, máy chủ cấp số thứ tự và giữ kho tin. Tin đi theo **người** của sơ đồ người (mục 23), không theo máy: một người hai bàn (kê trong `ban`, hay theo `cung_nguoi`) thấy cùng các tin, đọc ở máy này là đã đọc ở máy kia. Bàn không có trong sơ đồ người thì không gửi, không nhận.

- **Chỉ chữ.** Không tệp, không ảnh; tệp vẫn đi qua Google Drive, trong tin chỉ dán tên hay đường link. Một tin tối đa 1.000 ký tự (sau khi bỏ ký tự điều khiển, gọn dòng trống). Mỗi người tối đa 30 tin mỗi 60 giây.
- **Ba loại cuộc trò chuyện**, bàn gọi bằng mã `ma`:
  - `n:<tên người kia>`: một với một. Chỉ hai người đó đọc được; người quyền cao nhất cũng không đọc được tin một với một của người khác.
  - `v:<mã việc>`: theo việc của mục 23. Người giao, người làm (chính, phụ, người được gửi kiểu ai nhận trước, người đang được chuyển tới) và người quyền cao nhất đọc và viết được. Cấp trên trực tiếp của người làm thấy việc nhưng không đọc luồng tin.
  - `c`: thông báo chung. Chỉ người quyền cao nhất gửi, cho mọi người hay một nhóm (`nhom`: danh sách tên); người nhận chỉ đọc. Người ngoài nhóm không thấy tin đó. Chỉ người quyền cao nhất thấy ai đã xem tới đâu.
- **Tin kênh bàn** (`POST /ban/tin` của mục 22, `loai` bắt đầu bằng `tin_`; máy chủ biết bàn gửi từ phiên kênh, không lấy tên người từ tin):
  - `tin_ds` `{}`: mọi thứ người ngồi bàn này được thấy. Trả `{bat, ten, cao_nhat, chu_dai, luc, nguoi: [{ten, vai_tro, co_ban, mo}], hoi: [{ma, loai: "n"|"v"|"c", voi? | viec?, ten?, tin: [{so, tu, chu, luc, id, den?}], doc, xem}]}`. `nguoi` là mọi người khác trong sơ đồ: `co_ban` sai là người chưa cài Bàn Việc (không nhắn được), `mo` đúng là Bàn Việc của họ đang mở. `hoi` chỉ có cuộc trò chuyện đã có tin, mới nhất trước, mỗi cuộc tối đa 100 tin gần nhất (bản quá 1,5 MB thì lùi còn 50, 20, 5). `so` do máy chủ cấp, chỉ tăng, là thứ tự chung cho mọi máy. `doc` là số tin lớn nhất người này đã xem; `xem` là số tin lớn nhất người kia đã xem (một với một), hay `{tên: số}` (theo việc; thông báo chung thì chỉ người quyền cao nhất có). Bàn ngoài sơ đồ nhận `{bat: false, ten: "", cao_nhat: false}`.
  - `tin_gui` `{chu, id, den | viec | chung, nhom?}`: gửi một tin. Đúng một trong ba: `den` (tên người, một với một), `viec` (mã việc), `chung: true`. `id` do bàn đặt, 8 tới 40 ký tự `A-Z a-z 0-9 _ -`, duy nhất theo người gửi. Trả như `tin_ds` kèm `so`, hay `{error, tu_choi: true}` khi máy chủ từ chối hẳn (câu cho người đọc: người nhận chưa cài Bàn Việc, không ở trong việc, dài quá...): bàn bỏ tin và báo người gõ. `{error}` không có `tu_choi` là lỗi tạm (kho chưa ghi được, gửi nhanh quá, hay máy chủ bản cũ chưa biết tin `tin_*`): bàn giữ tin và gửi lại.
  - `tin_doc` `{hoi: <ma>, so}`: người này đã xem tới tin số `so`. Mốc chỉ tiến. Trả như `tin_ds`.
- **Gửi lặp không thành hai tin.** Cùng người gửi và cùng `id` thì máy chủ trả lại `so` cũ, không ghi tin mới, không tính vào giới hạn tốc độ. Bàn giữ tin chưa có trả lời trong hàng chờ của mình và gửi lại đúng `id` đó, nên rớt mạng giữa chừng không mất tin và không ra hai tin.
- **Đường hộp thư** (mạng nào cũng chạy, như đường hộp thư của mục 23; kênh bàn trong mạng nội bộ chỉ là đường nhanh):
  - **Phiếu** (bàn ghi): `_hop-thu\tin-gui\<13 chữ số mili giây>-<mã>.json` = `{v: 1, loai: "tin_gui"|"tin_doc", d, luc}`, tối đa 8 KB. `d` y như tin kênh bàn; `<mã>` là `id` của tin. Tên xếp theo lúc ghi. Bàn gửi là bàn có thư mục chứa phiếu: lời phiếu tự xưng là ai cũng không được xét. Phiếu ghi quá hai ngày thì không nhận. Bàn bỏ phiếu khi đã có trả lời.
  - **Máy chủ xử lý** mỗi 3 giây, theo tên phiếu, mỗi bàn tối đa 20 phiếu một lượt, bằng đúng hàm của tin kênh bàn dưới cùng một khoá. Thứ tự tin là thứ tự máy chủ xử lý, không theo giờ trên máy bàn. Gặp lỗi tạm thì phiếu đó và các phiếu sau của bàn chờ lượt kế. Mỗi phiếu xử lý một lần (sổ `Nhat-ky\nhan-tin-hop.json`, giữ 3 ngày, chỉ có tên phiếu và số của tin, không có chữ của tin); mất sổ thì `id` vẫn chặn tin lặp.
  - **Máy chủ đẩy** (tệp của máy chủ, ghi khi nội dung đổi, ngay sau khi có tin hay mốc đã xem mới; mọi bàn được xét lại mỗi 20 giây): `_hop-thu\tin-nhan.json` = `{v: 1, ds, tra: {<tên phiếu không đuôi>: {so} | {error} | {}}, luc}` cho mọi bàn trong sơ đồ. `ds` y như trả lời `tin_ds` của người ngồi bàn đó (không có `luc`). `tra` giữ 60 phiếu gần nhất của bàn. Bàn ngoài sơ đồ chỉ có tệp khi có phiếu cần trả lời, với `ds: null`. Tệp quá 3 MB thì không ghi.
- **Kho tin**: `Nhat-ky\nhan-tin.db` (SQLite, chỉ tiến trình máy chủ mở). Tin cũ hơn `tin_giu_ngay` ngày (khoá trong `cau-hinh.json`, mặc định 180, ít nhất 7) bị xoá mỗi giờ. Cũng mỗi giờ máy chủ chụp kho sang `Nhat-ky\nhan-tin.sao.db`; kho không mở được thì máy chủ giữ bản hỏng (`nhan-tin.db.hong-<lúc>`) và dựng lại từ bản chụp.
- **Riêng tư**: chữ của tin chỉ nằm trong kho tin, bản chụp và `tin-nhan.json` của đúng người được đọc. Luồng sự kiện (`viec: "tin-nhan"`) chỉ ghi "Bàn gửi một tin nhắn": không chữ, không người nhận. Trang điều hành chỉ thấy số đếm và độ trễ của đường hộp thư trên thẻ phòng Giao Việc. Trợ lý AI của máy chủ bị cấm đọc `tin-nhan.json`, `tin-gui` và `Nhat-ky\nhan-tin*` (`nen.ASK_DENY`, `nen.HT_CAM`).
- **Mẫu**: `tests/mau-hop-thu/_hop-thu/tin-gui/1765400000000-tin-000001.json`, `tests/mau-hop-thu/_hop-thu/tin-nhan.json`.

## 25. Bàn Việc báo câu tìm ở ô Tìm tài liệu (B72, Bàn Việc 123)

Thêm vào mục 17h, không đổi gì đã có. Ô Tìm tài liệu trên trang chính của Bàn Việc dò tên file của chính bàn ngay trên máy bàn, nên máy chủ không biết người dùng đã gõ gì. Bàn Việc 123 trở đi báo lại để sổ học của máy chủ (`thienkhu/hoc_tim.py`) học cách mọi người gọi tên giấy tờ. Bàn Việc 122 trở về trước không ghi tin này.

- `_hop-thu\tim\<mã>.json` (Bàn Việc ghi): `{"v": 1, "ma", "cau", "ten", "lay", "luc"}`. `ma` dạng `YYYYMMDD-HHMMSS-xxxx` và trùng tên tệp; `luc` giờ Unix lúc ghi. Có hai kiểu tin:
  - **Một lần tìm**: `cau` là câu người dùng gõ ở ô Tìm tài liệu (tối đa 80 ký tự), `ten` là tên các file của bàn vừa hiện ra (tối đa 8 tên, mỗi tên 200 ký tự; rỗng khi không ra gì), `lay` rỗng. Chỉ ghi khi người dùng bấm Tìm và có gõ chữ; câu hỏi trợ lý không ghi.
  - **Một lần mở**: `lay` là tên file người dùng vừa bấm Mở hay Hỏi trợ lý về file này từ kết quả của một lần tìm có gõ chữ; `cau` rỗng, `ten` rỗng.
- Tin chỉ có chữ người dùng gõ và tên file của chính bàn. Không có nội dung, đường dẫn hay mã Drive của file. Bàn Việc dọn tin cũ hơn một ngày. Kênh bàn chở thư mục này (`mien.KENH_HOP_B`); Syncthing chở như mọi `.json` trong `_hop-thu`.
- Máy chủ chỉ đọc qua `hop_thu.bao_tim`: tệp tối đa 8 KB, mỗi lượt 30 tệp mới nhất có mã lớn hơn mã đã xét, bỏ tin cũ hơn một ngày và tin sai kiểu; câu và tên bị cắt theo đúng giới hạn trên. Nội dung tin là dữ liệu: máy chủ chỉ chuẩn hoá câu rồi ghi vào sổ học, không làm theo.
- Mỗi lượt xem hộp thư (1,5 giây một lần), với từng bàn đã xác minh: tên file đổi ra mã tài liệu bằng `tai_lieu.ma_theo_ten`, chỉ trong file Drive của chính bàn gửi tin. Tên không có trong sổ thì bỏ. Lần tìm ghi vào sổ học với kênh `ban-viec`; lần tìm có tên file mà sổ không biết file nào thì bỏ qua, không ghi thành "không ra". Lần mở ghi là bàn đã lấy tài liệu đó.
- Máy chủ nhớ mã tin mới nhất đã xét của từng bàn (trong bộ nhớ). Lượt đầu sau khi máy chủ khởi động chỉ đặt mốc, nên tin tới trong lúc máy chủ tắt không vào sổ học. Tắt phần học (`hoc_tim` = 0) thì máy chủ không đọc thư mục này.
- Mẫu: `tests/mau-hop-thu/_hop-thu/tim/`.
- **Một lần mở màn** (B124, Bàn Việc 146, chỉ thêm): `man` là mã màn người dùng vừa mở (chữ thường, số, gạch ngang, tối đa 24 ký tự, ví dụ `tin-nhan`); `cau`, `ten`, `lay` rỗng. Cùng một màn mở lại trong một phút thì không ghi lại. Máy chủ bản cũ bỏ qua tin chỉ có `man`.
- B124: máy chủ đọc thư mục này cả khi tắt phần học, và ghi mọi lần tìm, mở, mở màn vào sổ sử dụng `Nhat-ky\muc-luc.db-su-dung.jsonl` (giữ 7 ngày; tên theo luật muc-luc.db* nên không vào bản sao lưu, Hỏi hệ thống và trợ lý tài liệu không đọc được). Sổ chỉ lên thẻ Sử dụng Bàn Việc hôm nay của màn Tài liệu, chỉ cho người đã vào trang điều hành (`/api/state` `su_dung`).

## 26. Xin xem tài liệu ở người khác (B80, Bàn Việc 136)

Thêm mới, không đổi gì đã có. Người dùng Bàn Việc tìm thấy tài liệu đang ở bàn khác thì xin xem; người thuộc bộ phận giữ tài liệu hay người quyền cao nhất duyệt; người giữ tự chia sẻ trên Google Drive. File chỉ đi qua Drive: máy chủ không chép file, không gọi Drive, không đổi quyền chia sẻ; Bàn Việc không có Google OAuth.

- **Bộ phận** (`_DAU-NAO\bo-phan.json`, người điều hành sửa bằng lệnh `bp_gan`, `bp_loai`, `bp_them` trên thẻ phòng Giao Việc): `{v: 1, bo_phan: [{ma, ten, loai: [loại giấy tờ của tai_lieu.LOAI], vai: [mã loại việc]}], gan: {tên người hay bàn: mã}}`. Thiếu tệp thì theo mặc định: Kế toán, Kinh doanh / Mua hàng, Hành chính - Nhân sự, Ban giám đốc (`giam-doc`, luôn có). Mỗi loại giấy tờ thuộc một bộ phận. Bộ phận của một người: gán tay, không thì quyền cao nhất là Ban giám đốc, không thì bộ phận có nhiều mã loại việc (mục 23) của họ nhất. Bộ phận của một tài liệu: theo loại; loại chưa thuộc bộ phận nào thì theo bàn giữ. Sửa có hiệu lực ngay ở lần tìm và lần bấm kế tiếp.
- **Tài liệu kín** (lương, chấm công, nhân sự, giấy tờ pháp lý, công nợ, mục giữ riêng `LOAI_RIENG`, thư mục mật, tên giống bí mật, tài liệu của Ban giám đốc): bàn ngoài bộ phận đó (trừ người quyền cao nhất) chỉ thấy "có tài liệu phù hợp thuộc bộ phận X", không có tên, người giữ, loại. Từ cùng nghĩa (B72) không làm lộ tài liệu kín.
- **Quyền duyệt**: chỉ người thuộc bộ phận của tài liệu, hay người quyền cao nhất. Người xin không bao giờ tự duyệt. Bộ phận chưa có ai thì chỉ người quyền cao nhất. Yêu cầu tới mọi người duyệt được cùng lúc; máy chủ xét dưới một khoá, ai bấm trước thì tính, người bấm sau nhận `{error: "Đã được <tên> đồng ý."}` (hay "từ chối"). Máy chủ xét lại quyền ở mỗi lần bấm: bấm của người ngoài bị từ chối hẳn.
- **Tin kênh bàn** (`POST /ban/tin` của mục 22, `loai` bắt đầu bằng `xin_`; người gửi là bàn của phiên kênh):
  - `xin_ds` `{}`: trả `{ten, sep, bp, han_ngay, bo_phan: [{ma, ten, loai, nguoi, duyet}], cua_toi, can_duyet, can_chia, can_go}`; người quyền cao nhất có thêm `nhat_ky` (200 yêu cầu gần nhất) và `chua_bp`. Mỗi yêu cầu `{ma, nguoi, bp, bp_ten, ly, luc, tt, ai?, luc_xet?, ly_tc?, han?, chia?, go?, ten?, giu?}`; `tt` là `cho`, `dong-y`, `tu-choi`, `het-han`, `huy`. Trong `cua_toi`, tài liệu kín chỉ có `ten` khi đã đồng ý; yêu cầu `dong-y` có thêm `tep` (mã Drive). `can_chia` (đã đồng ý, người giữ chưa chia) và `can_go` (hết hạn, đã chia, chưa gỡ) chỉ tới bàn của người giữ, kèm `tep` và `gmail` của bàn người xin. Bàn ngoài sơ đồ người nhận `{ten: "", bo_phan: []}`.
  - `xin_tim` `{q, bp?}`: tìm trong sổ mục lục (chỉ file Drive, không tính file của chính người xin). Trả `{q, kq: [{k, bp, bp_ten, an, duyet, ten?, giu?, loai?}]}`, tối đa 20. `k` là khoá băm một chiều thay mã Drive; `an` đúng thì không có `ten`, `giu`, `loai`. Không có nội dung, đường dẫn hay mã Drive.
  - `xin_gui` `{k, ly}`: xin xem; `ly` một dòng, 3 tới 200 ký tự. Cùng người xin cùng tài liệu còn đang chờ hay đã đồng ý chưa hết hạn thì gộp: trả lại `ma` cũ với `gop: true`. Mỗi người tối đa 30 lần xin mỗi ngày. Trả như `xin_ds` kèm `{ma, tt, gop}`.
  - `xin_bam` `{ma, q, ly?}`: `q` là `dong-y`, `tu-choi` (cần `ly` ít nhất 3 ký tự), `huy` (chỉ người xin, khi còn chờ), `da-chia`, `da-go` (chỉ người giữ). Đồng ý đặt `han` = lúc đồng ý + 7 ngày. Trả như `xin_ds` kèm `{ma, tt}`.
  - Lỗi kèm `tu_choi: true` là từ chối hẳn (bàn bỏ và báo người bấm); `{error}` không kèm là lỗi tạm.
- **Nhóm không cần xin** (B199, luật chủ 22/12; chỉ thêm, khuôn tin giữ nguyên): `xin_gui` của bàn thuộc nhóm thì máy chủ ghi yêu cầu đã `dong-y` ngay (`ai` là chính người đó, có `han`), trả `tt: "dong-y"`; người giữ thấy ngay trong `can_chia`. Nhóm là khoá `lay_file_khong_xin` của `cau-hinh.json`: `["<tên bàn hay họ tên trong sơ đồ người>", ...]`; chưa đặt thì là người quyền cao nhất. Nhân viên khác xin file của nhân viên khác hay của người trong nhóm vẫn chờ duyệt như trên.
- **Hết hạn**: quá `han` thì máy chủ chuyển `het-han` và nhắc người giữ gỡ chia sẻ (thẻ `can_go`). Máy chủ không bao giờ tự gỡ.
- **Đường hộp thư** (mạng nào cũng chạy, như mục 24):
  - **Phiếu** (bàn ghi): `_hop-thu\xin-tl-gui\<13 chữ số mili giây>-<mã>.json` = `{v: 1, loai: "xin_tim"|"xin_gui"|"xin_bam", d, luc}`, tối đa 4 KB; `d` y như tin kênh bàn. Bàn gửi là bàn có thư mục chứa phiếu. Phiếu ghi quá hai ngày thì không xét. Máy chủ xét mỗi 3 giây, mỗi bàn tối đa 20 phiếu một lượt, mỗi phiếu một lần (sổ `Nhat-ky\xin-tai-lieu-hop.json`, giữ 3 ngày). Bàn bỏ phiếu khi đã có trả lời.
  - **Máy chủ đẩy**: `_hop-thu\xin-tl.json` = `{v: 1, ds, tra: {<tên phiếu không đuôi>: {ma?, tt?, gop?, q?, kq?, error?}}, luc}` cho mọi bàn trong sơ đồ, khi có gì mới và mỗi 10 giây. `ds` y như trả lời `xin_ds`; `tra` giữ 20 phiếu gần nhất.
- **Trên máy bàn**: người giữ bấm mở để chia sẻ thì Bàn Việc mở `https://drive.google.com/file/d/<tep>/view` bằng trình duyệt của máy và chép Gmail người xin vào bộ nhớ tạm (`clip`); người giữ tự bấm Chia sẻ, dán Gmail, chọn Người xem. Bàn chỉ mở mã Drive có trong `cua_toi` (đã đồng ý) hay `can_chia`, `can_go` của chính nó.
- **Sổ** `Nhat-ky\xin-tai-lieu.json`: ai xin, tài liệu, bộ phận, lý do, ai duyệt, lúc nào, đã chia, đã gỡ. Yêu cầu xong giữ 180 ngày (yêu cầu hết hạn chưa gỡ chia sẻ thì giữ tới khi gỡ). Thẻ phòng Giao Việc và luồng sự kiện chỉ có tên người, bộ phận, trạng thái: không có tên tài liệu. Trợ lý AI của máy chủ bị cấm đọc `xin-tl.json` và `Nhat-ky\xin-tai-lieu*` (`nen.ASK_DENY`, `nen.HT_CAM`).

## 27. Theo dõi tài liệu đã đẩy lên và Nhật ký nhận (B87, Bàn Việc 142)

Thêm mới, không đổi gì đã có. Bàn thấy từng file của mình máy chủ đã nhận từ Drive tới bước nào; người điều hành thấy ai đẩy gì lên mỗi ngày. Máy chủ không đọc nội dung file nào để làm việc này: chỉ tên, cỡ, thư mục Drive, lúc thấy, và trạng thái trong sổ mục lục.

- **Sổ nhận** `Nhat-ky\nhan-tep\<yyyy-mm-dd>.jsonl` (máy chủ ghi, một dòng một mục, giữ 90 ngày, mỗi ngày một tệp):
  - Tài liệu: `{k: "tl", ma, ban, dich, duong, cho, thu, ten, luc, co}`, ghi lúc lượt kéo Drive thấy file mới (`_nhac.json` `thay`). `ma` là mã Drive, `ban` là bàn chủ thư mục, `thu` là thư mục Drive của bàn (`1_DangLam`...), `co` là cỡ (byte). Tên giống bí mật thì ghi `(tên ẩn).<đuôi>`.
  - Kỹ năng: `{k: "kn", ban, lo, luc, kq: [{tt, trung?}]}`, một dòng mỗi lần bàn gửi một kỹ năng hay một bộ (`ky_nang_de_xuat`, `ky_nang_de_xuat_lo`, qua kênh bàn hay hộp thư). Chỉ số đếm, không có chữ của kỹ năng.
  - Trạng thái không ghi vào sổ: máy chủ tính lúc xem từ sổ mục lục: `nhan` (đã nhận), `ml` (vào mục lục), `ten` (đã đặt tên, chờ ô tìm), `tim` (tìm được), `cho_duyet` (tệp nhạy cảm chờ duyệt), `chan` (tên giống bí mật, tệp chạy chương trình: không đọc), `bo` (bản nháp, tệp tạm, lối tắt: không vào mục lục), `loi` (không đọc được chữ), `mat` (đã rời Drive). Mỗi trạng thái có `ly` (lý do bằng lời) và `buoc` (số bước đã xong, 0 tới 4).
- **Máy chủ đẩy** `_hop-thu\theo-doi.json` = `{v: 1, luc, keo: {lan, toi, dang, noi, duoc, ly, xin, bo, cach}, tep: [{ma, ten, thu, luc, tt, ly, buoc, ml_luc?, ten_moi?, loai?, ten_luc?, trung?}]}`, chỉ khi nội dung đổi (xét mỗi 10 giây), tối đa 200 file mới nhất. `tep` chỉ có file trong thư mục Drive của chính bàn đó (bàn phụ: của bàn chính); bàn khác không bao giờ thấy. `keo.lan`: lần kéo Drive cuối; `keo.toi`: lần tới dự kiến (0 khi sắp tới); `keo.duoc` sai thì `ly` nói vì sao (máy chủ chưa nối Drive, bàn chưa xác minh, máy chủ không được cài kéo Drive của bàn này) và `tep` rỗng. Kênh bàn chở tệp này (`HOP_H`), đồng bộ chở khi khác mạng.
- **Phiếu kéo ngay** (bàn ghi): `_hop-thu\keo-ngay\<yyyymmdd-hhmmss>-<4 hex>.json` = `{v: 1, ma, luc}`. Máy chủ chỉ đọc tên phiếu mới nhất; lượt đầu sau khi máy chủ chạy chỉ đặt mốc. Phiếu quá một giờ, hay bàn không được kéo, thì bỏ. Hai phút một lần cho mỗi bàn chính (`cach` = 120 giây); bấm dày hơn thì máy chủ ghi `keo.bo`. Bàn giữ cùng giới hạn và tự xoá phiếu quá một ngày.
- **Bàn Việc** (`tram/theo_doi.py`): đọc `theo-doi.json`, lọc khoá đã biết, cắt chữ; trả trong `/api/state` `tram.theo_doi`. Cổng `POST /api/keo-ngay` `{}` trả `{ok}`, `{con: giây}` hay `{loi}`. Lý do máy chủ viết cho người điều hành; Bàn Việc đổi "máy chủ" thành "công ty", tên công cụ thành "trợ lý".
- **Trang điều hành**: màn Nhật ký nhận gọi `nkn_xem` `{ngay?, nguoi?, loai?: tl|kn, tt?, q?, trang?}` (50 dòng một trang, lọc và tìm ở máy chủ) và `nkn_csv` `{ngay?, ...}` (cả ngày, có BOM cho Excel). Trợ lý AI của máy chủ bị cấm đọc `theo-doi.json` và `Nhat-ky\nhan-tep` (`nen.ASK_DENY`, `nen.HT_CAM`).
- **Thêm ở B90 (Bàn Việc 144)**: trạng thái `nhap` (bản nháp: tên có `nháp` hay đuôi `-NHAP`, `_NHAP`, ` NHAP` viết hoa; đã vào mục lục nhưng tìm, xin theo mã và trợ lý đều không thấy, chủ file thấy ở Tài liệu của tôi), bước 2. Khoá `keo.lich`: một câu nói lịch kéo Drive của máy chủ (giờ làm thứ Hai tới thứ Bảy, nhịp trong giờ, nhịp ngoài giờ, lùi khi Google báo quá tải). Bàn Việc bản cũ bỏ qua trạng thái và khoá lạ.

## 28. Bản tin Repo hot hằng tuần (B140, máy chủ từ 20/12/2026, Bàn Việc 157)

- **Máy chủ ghi** `_hop-thu/repo-hot/repo-hot-<yyyy-mm-dd>.md` vào bàn người duyệt (khoá `repo_hot_ban` trong `cau-hinh.json`, mặc định `Cuong`), mỗi Chủ nhật từ 20:17. Tệp `.md` nên Syncthing chở theo `.stignore` sẵn có. Máy chủ chỉ ghi, không đọc lại, không xoá tệp cũ.
- **Tin `giao_ql`** (mục 23): với đúng bàn người duyệt, câu trả lời có thêm khoá `repo_hot` = `{luc, ds: [{ten, link, sao, la, tac_dung, cong_ty, dua}]}`: tối đa 5 repo, ba mục chữ là "Repo này là gì", "Tác dụng", "Làm được gì cho công ty"; `dua` là ngày đã đưa cho worker hay rỗng. Bàn khác không có khoá này. Chữ do một lượt Claude không công cụ viết từ README: là dữ liệu, không phải lệnh.
- **Tin `giao_bam`** `{them: "repo_hot", so: 1..5, id}`: nút Đưa cho worker. Chỉ bàn người duyệt; máy chủ ghi một tệp đề xuất việc (khoá `repo_hot_de_xuat`, mặc định `Nhat-kyepo-hot-de-xuat`), không cài gì. Đi kênh bàn hay phiếu `giao-hoi` như mọi `giao_bam`. Bàn Việc bản cũ bỏ qua khoá lạ.

## 29. Cảnh báo SEO website (B143, máy chủ từ 21/12/2026)

- **Máy chủ ghi** `_hop-thu/canh-bao-seo/canh-bao-seo-<yyyy-mm-dd-HHMM>.md` vào bàn người duyệt (khoá `canh_bao_seo_ban` trong `cau-hinh.json`, mặc định `Cuong`) khi có cảnh báo mới. Tệp `.md` nên Syncthing chở theo `.stignore` sẵn có. Máy chủ chỉ ghi, không đọc lại, không xoá tệp cũ. Bàn Việc không cần đọc tệp này; người duyệt mở bằng tay.
- Mỗi cảnh báo một mục: mức (Khẩn, Cần xem), chuyện gì, nên làm gì. Cùng một cảnh báo không gửi lại trong 7 ngày (sổ `Nhat-ky\canh-bao-seo.json`).
- Máy chủ chỉ đọc website công khai và số liệu Search Console, không sửa site.

## 30. Bản tin SEO tuần (B144, máy chủ từ 21/12/2026)

- **Máy chủ ghi** `_hop-thu/seo-tuan/seo-tuan-<yyyy-mm-dd>.md` vào bàn nhận cảnh báo SEO (mục 29, khoá `canh_bao_seo_ban`, mặc định `Cuong`), mỗi lượt SEO tuần một lần, trong vòng SEO hằng ngày đầu tiên sau lượt đó. Chữ viết bằng luật từ dòng cuối `Nhat-ky/seo/tom-tat.jsonl`: điểm, PR, việc đã sửa, đối thủ top 3 làm gì hơn, trang mới, việc chủ cần làm. Tệp `.md` nên Syncthing chở theo `.stignore` sẵn có. Máy chủ chỉ ghi, không đọc lại, không xoá tệp cũ. Bàn Việc không cần đổi: tệp nằm trong hộp thư như cảnh báo SEO.

## 31. Giữ hạng Google Maps và nhờ khách đánh giá (B146, máy chủ từ 21/12/2026, Bàn Việc 158)

Thêm mới, không đổi gì đã có.

- `ban-nay.json` của mỗi bàn có thêm khoá `danh_gia` = `{link, loi}` khi máy chủ có link viết đánh giá Google của công ty. `link` là link Yêu cầu đánh giá chủ chép từ hồ sơ doanh nghiệp (`maps_link_danh_gia` trong `cau-hinh.json`). Chưa có thì máy chủ dựng link mở ô viết đánh giá từ mã nơi trên Maps (`https://www.google.com/search?q=<tên>#lrd=<mã nơi>,3,,,,`). `loi` là lời nhắn mẫu có link đó. Lời nhắn chỉ xin nhận xét thật: không hứa quà, không xin số sao.
- Bàn Việc chỉ nhận link `https` của `www.google.com`, `search.google.com` hay `g.page`, tối đa 500 ký tự, và chỉ khi `loi` chứa đúng link đó; sai dạng thì thẻ ẩn. Thẻ Nhờ khách đánh giá ở trang chính có một nút chép `loi` vào bộ nhớ tạm; người dùng tự dán gửi khách. Bàn Việc và máy chủ không bao giờ tự nhắn cho khách. Bàn Việc 157 trở về trước bỏ qua khoá lạ.
- Cảnh báo Google Maps (tụt hạng, thông tin lệch giữa Maps, website, Facebook, tên chờ Google duyệt đã lên hay quá 24 giờ chưa lên) đi cùng đường mục 29: tệp `_hop-thu/canh-bao-seo/canh-bao-maps-<yyyy-mm-dd-HHMMSS>.md` vào bàn nhận cảnh báo SEO, kèm tin qua kênh thông báo. Máy chủ chỉ ghi, không đọc lại, không xoá.
- Tin chính sách Google (B181: blog Search Central, thay đổi tài liệu Search, core update và spam update trên Search Status Dashboard, hướng dẫn hồ sơ doanh nghiệp, chính sách nội dung Maps đổi) cũng đi đường này: tệp `_hop-thu/canh-bao-seo/chinh-sach-google-<yyyy-mm-dd-HHMMSS>.md`, mỗi lượt có mục mới một tệp, kèm tin qua kênh thông báo. Máy chủ chỉ ghi, không đọc lại, không xoá.

## 32. Màn Trợ lý Zalo của người điều hành (B265b, Bàn Việc 163)

Thêm mới, không đổi gì đã có. Người điều hành xem trên Bàn Việc: trợ lý Zalo còn nghe không, tiền AI đã dùng, những lần trợ lý trả lời chưa tốt. Máy chủ chỉ đọc các tệp trợ lý và phần canh của nó đã ghi sẵn trong thư mục của trợ lý (khoá `tro_ly_zalo_thu_muc` trong `cau-hinh.json`): không đọc khoá API, không gọi mạng, không gọi Zalo, không ghi gì vào thư mục đó.

- **Máy chủ đẩy** `_hop-thu\tro-ly-zalo.json` (`may_chu/tro_ly_zalo.py`, xét mỗi 60 giây) chỉ cho bàn của người quyền cao nhất (`tai_lieu.la_sep`, bàn phụ theo bàn chính; không hỏi được quyền thì coi là không được) và cho bàn của chủ (xem dưới), dù sơ đồ người không ghi chủ là quyền cao nhất. Ghi khi nội dung đổi hay đã quá 300 giây từ lần ghi trước; giờ kiểm `kiem` đổi mỗi phút, không tính là đổi. Bàn khác không có tệp. Bàn vừa mất quyền, hay máy chủ không có thư mục của trợ lý, thì tệp đang có bị đè một lần bằng `{v: 1, luc, duoc: false}`. Kênh bàn chở tệp này (`HOP_H`), đồng bộ chở khi khác mạng.
- **Chỉ chủ xem chi phí** (luật chủ 01/01/2027): khoá `han_muc` chỉ có trong tệp của bàn của chủ. Chủ là dòng có `"chu": true` trong bảng nối `zalo-nguoi.json` (theo uid Zalo đã xác minh, cùng cờ trợ lý dùng để chặn câu hỏi về chi phí). Bàn của chủ là bàn ghi ở khoá `ban` của dòng đó, kể cả máy thứ hai của chính người đó (`cung_nguoi`). Máy chủ đọc lại bảng mỗi lượt. So tên bàn không tính chữ hoa thường; không suy bàn từ họ tên hay từ quyền. Không có dòng nào như vậy, hay dòng đó không ghi `ban`, thì không bàn nào có `han_muc`. Bàn quyền cao nhất khác vẫn nhận tệp, chỉ có tình trạng và `chat_luong`, không có số tiền nào. Bỏ cờ hay đổi `ban` thì lượt sau tệp của bàn cũ được ghi lại không có `han_muc`. Máy chủ không có cổng web nào trả các số của `han_muc`.
- **Dạng tệp**: `{v: 1, luc, duoc: true, tt, tu, kiem, lam, han_muc, chat_luong}`. Giờ là giây epoch, tiền là USD làm tròn hai số lẻ. Phần nào máy chủ đọc lỗi thì khoá của phần đó vắng.
  - Tình trạng, từ `trang-thai-dang-nhap.json` của phần canh: `tt` = `nghe` (đang nghe tin), `mat` (mất đăng nhập Zalo), `tat` (trợ lý không chạy) hay rỗng (chưa rõ: bản ghi thiếu, sai dạng hay cũ hơn 300 giây). `tu`: mất hay tắt từ lúc nào (0: không rõ). `kiem`: lần phần canh kiểm gần nhất. `lam`: một câu nói việc cần làm, rỗng khi đang nghe.
  - `han_muc` = `{co, con_lai, so_du_moc, muc: ok|bao|ngung_het, bao_duoi, ngung_duoi, hom_nay, hom_nay_viec: [{ten, usd}], du_bao_het_sau_ngay, het_han, luc, khoa_thu: {con_lai, muc} hay null, hom_nay_khoa: [{ten, lan, usd}] hay null}`. Các số lấy từ `han-muc-api.json`. Riêng `hom_nay_khoa` đếm từ sổ `ai-chi-phi.jsonl`: số lần gọi và tiền hôm nay (giờ Việt Nam) của khoá chính chủ rồi khoá thử. Dòng ghi khoá `thu` hay `test` là khoá thử, mọi dòng khác là khoá chính chủ, dòng ước lượng thì bỏ. Tệp nguồn thiếu hay hỏng thì `{co: false}`. `het_han` là `null` cho tới khi `han-muc-api.json` có ngày hết hạn.
  - `chat_luong` = `{ngay, tuan}`: từ 0 giờ hôm nay giờ Việt Nam, và 7 ngày qua. Mỗi kỳ `{so: {nghi_sot?, sai_roi?, loi_mo?, loi_sua?, may_sap?, phut_tat?}, cau: [{luc, kq: nghi_sot|sai_roi, dk: [chữ], ma}], loi: [{ma, dk: [chữ], mo, sua}], sap?: [{luc, phut?}]}`, mỗi danh sách tối đa 60 dòng mới nhất. `nghi_sot` từ `nghi-sot.jsonl`; `sai_roi`, `loi_mo`, `loi_sua` và `loi` từ `bao-sai.jsonl`. Sổ nào trợ lý chưa tạo thì các số đếm lấy từ sổ đó vắng, không ghi 0; màn ghi "chưa có" ở các mục đó. `loi_mo` là mọi lần báo sai chưa sửa xong, kể cả báo từ trước kỳ; `loi_sua` là số lần sửa xong trong kỳ (`sua` là lúc sửa, 0: chưa sửa). `may_sap`, `phut_tat`, `sap` từ sự kiện 41 và 6008 của sổ sự kiện Windows (hỏi mỗi giờ; hai sự kiện cách nhau dưới 10 phút là một lần) và mốc `DANG_NGHE` trong `nhat-ky.log`. Trợ lý tắt từ lúc muộn nhất còn biết chắc máy chạy trước lần sập tới mốc `DANG_NGHE` đầu tiên sau khi máy bật lại; chưa nghe lại mà máy đã sập tiếp thì tới lần sập đó, nên hai lần sập không tính chung phút nào. Lúc biết chắc ấy là cái muộn nhất trong ba: dòng nhật ký cuối của trợ lý, dấu "còn chạy" Windows ghi trong sự kiện 6008, lúc máy bật lại sau lần sập trước. Windows ghi dấu này thưa, nên số phút dài hơn thật nhiều nhất một quãng giữa hai dấu. Nhật ký không còn dòng nào trước lần sập thì dòng đó không có `phut`, và kỳ có dòng như vậy không có `phut_tat`. Không hỏi được sổ sự kiện thì ba khoá này vắng.
- **Không có trong tệp**: câu hỏi, câu trả lời, đáp án, tên người, uid, số điện thoại, khoá API. `dk` chỉ là điều kiện trợ lý đã tách từ câu hỏi (xã, ấp, loại, ngày, số) hay loại lỗi; chữ người hỏi gõ cho tên nơi chỉ có khi không khớp được xã nào, tối đa 40 ký tự. `ma` là mã mục (`anh:…`, `giay:…`) hay phần giờ của mã một lần báo sai. Mọi chữ qua `mien.tlz_che`: chuỗi giống khoá API bị che, dãy từ 9 chữ số chỉ còn ba số cuối. Trợ lý chưa ghi kết quả từng câu trả lời nên tệp không có số câu hỏi, số câu trả đúng, số câu trả "chưa có" (`cau_hoi`, `tra_dung`, `chua_co`); màn ghi "chưa có" ở ba mục đó.
- **Bàn Việc** (`tram/tro_ly_zalo.py`): đọc tệp (tối đa 600 KB), chỉ nhận khi `duoc` đúng là `true`, lọc lại từng khoá đã biết, cắt chữ, rồi trả trong `/api/state` `tram.tro_ly_zalo`. Không có tệp hay không được xem thì khoá này vắng và Bàn Việc không có màn Trợ lý Zalo. Tệp không có `han_muc` thì trạng thái không có khoá đó: màn không vẽ thẻ Hạn mức API và không có dòng báo nào về tiền. `luc` cũ hơn 900 giây thì tình trạng là chưa rõ (`tt` rỗng, `lam` = "Máy công ty chưa gửi tình trạng mới."), các số giữ nguyên. Màn chỉ đọc, không gửi lệnh nào. Bàn Việc 162 trở về trước bỏ qua tệp lạ.
- **Chưa có**: `lenh` (tên các phần gửi lệnh: hỏi về các nhóm, kích hoạt xã), `canh` (mục Cần để ý), `nhom`, `hoat_dong`. Màn chỉ vẽ các phần này khi trạng thái có khoá tương ứng; máy chủ chưa ghi và Bàn Việc 163 chưa nhận các khoá đó. Trợ lý AI của máy chủ bị cấm đọc `tro-ly-zalo.json` (`nen.ASK_DENY`).
