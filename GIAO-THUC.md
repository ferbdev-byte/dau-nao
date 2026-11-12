# Giao thức hộp thư, phiên bản 1

Đặc tả cách trung tâm và các Tác nhân (Claude trên máy từng người) trao đổi Việc và trạng thái. Hai bên không gọi nhau qua mạng; chúng đọc và ghi file trong một thư mục được Syncthing đồng bộ.

Bên phía nhân viên có hai cách làm đúng giao thức này. Cách chính là Trạm (`tram/tram.py`): một chương trình nhỏ tự làm các bước nhận, báo, trả, và chỉ nhờ Claude làm phần việc. Cách thứ hai là người dùng mở Claude và bảo nó làm theo các bước trong `C:\Kho\Chung\Claude\CLAUDE.md`. Tài liệu này là bản gốc; có gì lệch thì bản này đúng.

## 1. Bố cục

Mỗi Người có một hộp thư trong thư mục đã đồng bộ của mình:

```
<thư mục của Người>\_hop-thu\
    viec-moi\                  Việc chờ nhận
    dang-lam\<tên-tác-nhân>\   Việc đang làm, mỗi Tác nhân một thư mục
    viec-xong\                 Việc đã xong (được phép nằm trong viec-xong\<tên-tác-nhân>\)
    trang-thai\<tên>.json      Nhịp tim của từng Tác nhân
    ban-chu\                   Bản chữ của file Word và Excel, do Trạm chép ra để Claude đọc; trung tâm bỏ qua
    ky-nang\                   Bản chép kỹ năng chung của công ty, do Trạm chép ra để Claude đọc; trung tâm bỏ qua
```

| Thư mục | Bên được ghi |
|---|---|
| `viec-moi` | Chỉ trung tâm, và chỉ tạo file mới |
| `dang-lam`, `viec-xong`, `trang-thai` | Chỉ Tác nhân của Người đó |

Trung tâm không bao giờ sửa, chuyển hay xoá file trong hộp thư.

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

Phần sau dòng `---` thứ hai là lời giao việc nguyên văn. Dòng đầu tiên có chữ được dùng làm tiêu đề.

Tác nhân **không sửa phần đầu**. Tác nhân chỉ được thêm vào cuối file.

## 3. Vòng đời

```
CHỜ ──(Tác nhân chuyển file vào dang-lam\<tên>\)──► ĐANG LÀM ──(thêm kết quả, chuyển vào viec-xong\)──► XONG
```

Trạng thái của một Việc là thư mục chứa file của nó. Không có nơi nào khác ghi trạng thái.

**Nhận việc.** Tác nhân chuyển (đổi tên) file từ `viec-moi\` sang `dang-lam\<tên của mình>\`. Chuyển file là thao tác nguyên tử trên cùng một ổ đĩa, nên khi nhiều Tác nhân cùng nhận một việc thì chỉ một thành công. Tác nhân nào thấy file không còn ở `viec-moi` thì bỏ qua việc đó. Mỗi lần chỉ nhận một việc.

**Trả việc.** Tác nhân thêm vào cuối file một mục, rồi chuyển file sang `viec-xong\`:

```
## Kết quả
Báo giá ở Bao-gia\2026-11-13 Bao gia Cong ty A.docx. Giá lấy theo bảng 01/11.
```

Mục kết quả ghi: đã làm gì, file kết quả ở đâu, và điều gì người giao cần biết. Việc không làm được cũng trả theo đúng cách này, ghi rõ lý do. Trạm trả việc vào `viec-xong\<tên của mình>\` để trung tâm biết ai đã làm.

**Bị ngắt giữa chừng.** Tác nhân khởi động lại thì xem `dang-lam\<tên của mình>\` trước. File đã có mục kết quả thì chỉ chuyển đi; chưa có thì làm lại từ đầu.

**Kết quả thật** (văn bản, bảng tính) lưu như Hồ sơ bình thường trong thư mục của Người, không lưu trong hộp thư.

## 4. Nhịp tim

Mỗi Tác nhân có một file `trang-thai\<tên>.json`:

```json
{"viec": "Đang soạn báo giá cho công ty A"}
```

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

## 7. Kỹ năng

Một kỹ năng là một thư mục có file `SKILL.md`: cách làm soạn sẵn cho một loại việc (soạn báo giá, đối chiếu công nợ), kèm mẫu và tài liệu. Định dạng giống kỹ năng của Claude: phần đầu có `name` và `description`, phần thân là lời hướng dẫn. Tên thư mục chỉ gồm chữ thường không dấu, số và gạch ngang.

```
<thư mục của Người>\_ky-nang\<tên-kỹ-năng>\SKILL.md      kỹ năng riêng, Người đó tự đặt vào
Chung\Claude\ky-nang\<tên-kỹ-năng>\SKILL.md             kỹ năng chung của công ty, chỉ chủ đưa vào
```

| Việc | Ai làm | Bằng cách nào |
|---|---|---|
| Thêm, sửa, gỡ kỹ năng riêng | Người đó | Chép thư mục kỹ năng vào `_ky-nang` trong thư mục làm việc; đồng bộ đưa về trung tâm |
| Dùng kỹ năng | Trạm của Người đó | Trước mỗi Việc, Trạm nêu tên, mô tả và đường dẫn các kỹ năng trong lời dặn; Claude đọc `SKILL.md` của kỹ năng khớp với Việc |
| Đưa một kỹ năng thành kỹ năng chung | Chỉ chủ | Bấm trên thẻ của Người đó ở trang điều hành; trung tâm chép phần chữ sang `Chung\Claude\ky-nang` |
| Nhận kỹ năng chung | Trạm trên từng máy | Chạy Trạm kèm `--chung <thư mục Chung\Claude đã đồng bộ>`; Trạm chép phần chữ vào `_hop-thu\ky-nang` |

Quy tắc:

1. **Kỹ năng là lời dặn, nên đi theo vùng tin cậy.** Kỹ năng riêng chỉ chạy trên Claude của chính người đặt nó. Nó chỉ tới Claude của người khác sau khi chủ bấm đưa sang phần chung.
2. **Kỹ năng là chữ, không phải mã.** Chỉ file `.md`, `.txt`, `.csv` được chép sang phần chung và sang `_hop-thu\ky-nang`. File chạy được ở lại chỗ cũ; Claude trong Trạm vốn không chạy được lệnh.
3. **Kỹ năng không cho thêm quyền.** Hàng rào cứng của Trạm giữ nguyên: chỉ đọc ghi trong thư mục làm việc, không lệnh, không mạng.
4. **Một Việc không sửa được kỹ năng.** Trạm cấm Claude ghi vào `_ky-nang` và `_hop-thu`. Chỉ người mới sửa kỹ năng.
5. Kỹ năng riêng trùng tên với kỹ năng chung thì bản riêng thắng trên máy người đó.
6. Trung tâm chỉ đọc phần đầu của `SKILL.md` (tên, mô tả) để lập danh mục, và không bao giờ ghi vào `_ky-nang` của ai. `_ky-nang` không được tính là hồ sơ.

## 8. Dự kiến cho phiên bản sau

Chưa có hiệu lực, ghi lại để giữ hướng:

- `han:` trong phần đầu: hạn chót của Việc.
- `can:` trong phần đầu: tên kỹ năng cần có, để Tác nhân có kỹ năng đó mới nhận.
- `_hop-thu\xin\` và `_hop-thu\nhan-ve\`: xin và nhận bản sao hồ sơ của người khác qua trung tâm (xem `KIEN-TRUC.md`, mục 8).
- `tu:` nhận giá trị khác `trung-tam`, khi tầng Điều hành tự chia việc.
