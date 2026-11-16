# Nối trung tâm với tài khoản ngân hàng của công ty

Máy chủ tự ghi mọi khoản tiền vào, ra của tài khoản ngân hàng công ty. Kế toán không chép lại những khoản đó; kế toán chỉ nói mỗi khoản là khoản gì, ngay trong Bàn Việc. Người nghỉ thì sổ vẫn ở công ty, và không ai giấu được một khoản đã qua tài khoản.

Máy chủ đọc biến động qua **SePay**, dịch vụ công ty đang dùng để nhận biến động số dư. SePay chỉ đọc: nó không chuyển tiền, không rút tiền, và trung tâm cũng chỉ gọi đúng một địa chỉ đọc của nó.

## Người điều hành cần làm gì

Chỉ một việc, một lần:

1. Đăng nhập tài khoản SePay của công ty, tạo một khoá API (API Token) cho trung tâm.
2. Trên máy host, bấm nút **Mở thư mục đặt khoá** ở toà Ngân Hàng (thư mục đó là `%APPDATA%\TrungTam`).
3. Tạo trong đó file `sepay.khoa`, nội dung là đúng một dòng: khoá vừa tạo. Tạo bằng Notepad mà file thành `sepay.khoa.txt` cũng được.

Chừng một phút sau toà Ngân Hàng sáng đèn và bắt đầu ghi, tính từ đầu ngày hôm đó. Không phải khởi động lại gì.

Khoá do chính người điều hành đặt. Máy chủ chỉ đọc file đó để gọi SePay; nó không tạo, không ghi, không in khoá ra trang, nhật ký hay báo cáo. File nằm ngoài kho nên không đồng bộ sang máy nào và không vào bản sao lưu. Muốn ngừng: xoá file, máy ngừng hỏi ngân hàng ở lượt sau; các khoản đã ghi vẫn nguyên.

## Máy chủ làm gì

- Ba phút hỏi SePay một lần: `GET https://userapi.sepay.vn/v2/transactions`, kèm khoá ở đầu `Authorization`. Mỗi lượt lùi lại ba ngày so với khoản mới nhất đã ghi, để khoản ngân hàng ghi muộn không lọt; trùng mã thì không ghi lại.
- Mỗi khoản thành một dòng trong `Luu-tru\_Ke-toan\_ngan-hang\bien-dong-<năm-tháng>.jsonl`: mã, ngày giờ, chiều tiền, số tiền, số dư sau đó, nội dung chuyển khoản, mã tham chiếu. Kho này chỉ thêm.
- Mỗi khoản được đặt xuống hộp thư của bàn kế toán để giải trình (`GIAO-THUC.md` mục 13). Lời giải trình về tới nơi được chép vào `giai-trinh.jsonl`, sửa là thêm dòng.
- Trang `bien-dong.html` trong cùng thư mục, mở bằng nút **Xem biến động và giải trình** của toà Ngân Hàng: từng khoản của tháng này và tháng trước, tổng theo loại, ai giải trình lúc nào.

## Máy tự canh ba điều

| Điều | Máy báo khi | Ý nghĩa |
|---|---|---|
| Quá hạn giải trình | Một khoản quá hai ngày chưa ai nói là gì | Nhắc kế toán; hoặc chưa có bàn nào là tài khoản kế toán |
| Việc riêng | Một khoản được ghi là việc riêng, trong bảy ngày | Tài khoản là của công ty; người điều hành xem từng khoản |
| Số dư không nối liền | Số dư sau một khoản khác số dư trước đó cộng trừ đúng khoản ấy | Có khoản máy chưa ghi được, hoặc ngân hàng báo số dư chậm; so với sao kê quanh lúc đó |

Ngoài ra: SePay từ chối khoá, hoặc không trả lời quá mười phút, thì có dòng trong Cần để ý. Nối lại là máy tự ghi bù.

## Két tiền mặt

Tiền mặt không qua ngân hàng nên kế toán vẫn ghi trong sổ quỹ. Máy nối hai bên và canh thêm hai điều:

| Điều | Máy báo khi | Ý nghĩa |
|---|---|---|
| Rút, nộp không khớp sổ quỹ | Ngân hàng ghi rút (hoặc nộp) tiền mặt mà sổ quỹ của tháng đó ghi ít hơn sau hai ngày, ghi nhiều hơn, hoặc chưa có sổ | Tiền rời tài khoản nhưng không vào két trên sổ, hoặc ngược lại |
| Kiểm két lệch | Số tiền đếm được trong két khác tồn quỹ trong sổ tới hết ngày đếm | Sổ chưa ghi đủ, hoặc két thiếu, dư |

Kiểm két: một người **không phải kế toán** đếm tiền trong két, rồi ở toà Ngân Hàng bấm **Ghi kiểm két** và gõ số tiền (ví dụ `15.000.000`). Nên làm định kỳ, và bất chợt. Nếu hôm đó kế toán chưa ghi đủ sổ thì ghi cho xong; máy tự so lại, không phải đếm lại.

Trong sổ quỹ, rút tiền về két là dòng loại "Rút ngân hàng" ở cột Thu, nộp tiền vào tài khoản là dòng loại "Nộp ngân hàng" ở cột Chi (file mẫu có sẵn hai loại này).

## Cấu hình thêm (không bắt buộc)

Trong `cau-hinh.json` của máy host:

| Khoá | Ý nghĩa | Mặc định |
|---|---|---|
| `ngan_hang_tu` | Ngày bắt đầu ghi, dạng `2026-11-01`. Dùng khi muốn kéo cả những khoản trước ngày nối | Đầu ngày nối lần đầu |
| `sepay_api` | Địa chỉ cổng SePay. Chỉ nhận `https` | `https://userapi.sepay.vn` |

## Điều phần này không làm

- Không chuyển tiền, không lập lệnh chi, không đụng tới ngân hàng ngoài việc đọc.
- Không tự ghi tiền mặt: tiền mặt không qua ngân hàng nên vẫn do kế toán ghi trong sổ quỹ. Máy chỉ so sổ quỹ với ngân hàng và với số tiền đếm được trong két.
- Không thay sao kê của ngân hàng khi làm việc với cơ quan thuế; đây là sổ nội bộ để công ty tự kiểm soát.
