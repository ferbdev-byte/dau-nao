---
name: so-quy
description: Sổ quỹ hằng ngày của kế toán nội bộ. Mọi khoản thu chi (lương, ứng lương, chi hoạt động) ghi vào một file Excel theo mẫu của công ty; máy chủ tự kiểm mỗi ngày.
ban: ke-toan
---

# Sổ quỹ hằng ngày

Đây là bản đầu tiên, soạn để chạy thử. Người điều hành và kế toán sửa lại cho đúng cách làm thật của công ty. Sửa ở đây thì cả người lẫn máy làm theo.

## Việc này là gì

Sổ quỹ ghi mỗi lần tiền của công ty vào hoặc ra, và sau mỗi lần còn lại bao nhiêu. Mỗi tháng một file Excel.

Tồn đầu kỳ cộng tổng thu, trừ tổng chi, phải bằng tồn cuối kỳ, và phải khớp tiền thật công ty đang có.

## Người làm

1. Đầu tháng, trong Bàn Việc bấm "Tạo sổ tháng này từ mẫu". File mới nằm trong thư mục Ke-toan, tên là So-quy-năm-tháng.xlsx. Ghi số tiền đang có vào ô Tồn quỹ của dòng "Tồn đầu kỳ".
2. Mỗi lần tiền vào hoặc ra, ghi một dòng:
   - Ngày: ngày tiền thật sự vào hoặc ra.
   - Loại khoản: chọn trong danh sách (Thu, Chi lương, Ứng lương, Chi hoạt động, Khác).
   - Nội dung: viết đủ để người khác đọc là hiểu. Ví dụ "Trả lương tháng 10", "Xăng xe tải 51C".
   - Người nhận hoặc nộp: bắt buộc với Chi lương và Ứng lương. Mỗi người chỉ dùng một cách viết tên.
   - Thu hoặc Chi: chỉ ghi một trong hai ô, số dương, đơn vị đồng.
   - Tồn quỹ: không gõ, ô tự tính.
   - Số chứng từ: số phiếu thu, phiếu chi hoặc hoá đơn nếu có.
3. Cuối ngày lưu file. File nằm sẵn trong thư mục Ke-toan nên tự về máy chủ, không phải gửi.
4. Ghi nhầm thì sửa thẳng vào dòng đó và viết lý do ở cột Ghi chú. Máy chủ giữ bản của từng ngày nên vẫn biết trước đó đã ghi gì.
5. Trả lương cho người đã ứng trong tháng: số tiền trả là lương trừ phần đã ứng. Ghi rõ ở Nội dung, ví dụ "Lương tháng 11, đã trừ ứng 2.000.000".

## Máy kiểm

Mỗi khi file về, máy chủ tự kiểm bằng mã. Người điều hành xem kết quả ở toà Sổ Sách:

- Dòng thiếu ngày, thiếu số tiền, ghi cả Thu lẫn Chi, số âm hoặc không phải số.
- Tồn quỹ bị âm; tồn quỹ ghi trong file khác số máy tính lại.
- Dòng thiếu loại khoản, thiếu nội dung; lương và ứng lương thiếu tên người.
- Ngày ngoài tháng của sổ, ngày ở tương lai, hai dòng giống hệt nhau.
- Tổng ứng lương của từng người trong tháng; nhắc khi trả lương cho người đã ứng.

Sau đó trợ lý đọc sổ và nhận xét thêm theo các điều dưới đây. Trợ lý chỉ đọc và nhận xét, không sửa sổ, không quyết định thay người.

- Khoản chi lớn bất thường so với các khoản cùng loại trong sổ.
- Nội dung quá chung chung, không biết tiền chi cho việc gì (ví dụ chỉ ghi "chi", "tiền", "khác").
- Một người có nhiều cách viết tên (ví dụ "Nam" và "Nguyễn Văn Nam").
- Chi lương mà nội dung không nói đã trừ ứng, trong khi người đó có ứng trong tháng.
- Nhiều khoản chi hoạt động giống nhau trong cùng một ngày.
- Loại khoản đã chọn có vẻ không khớp với nội dung.
