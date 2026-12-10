# Sức chịu tải của sổ mục lục khi kho lớn

Viết cho người điều hành và người sửa máy chủ. Số trong bài đo ngày 10/12/2026 trên máy host, bằng kho giả trong thư mục tạm. Kho thật không bị đụng tới.

## Tóm tắt

- Kho 100.000 tài liệu máy vẫn chạy được. Một lần tìm mất 0,05 đến 0,16 giây. Ở 10.000 tài liệu là 0,006 đến 0,015 giây.
- Chỗ nghẽn gặp trước nhất là người tìm bị khoá khi sổ đang ghi nhiều. Ở 100.000 tệp có lần tìm chờ 28 giây rồi báo lỗi. Chỗ này đã sửa.
- Các truy vấn nền của máy chủ quét cả bảng. Chỗ này cũng đã sửa bằng bốn chỉ mục.
- Kho mới nối vào thì máy cần nhiều giờ mới đọc xong. Với 100.000 tệp: đọc chữ 18 phút, đặt tên chừng 41 giờ, OCR chừng 50 giờ. Đây là khối lượng việc máy phải làm một lần.
- Mỗi phút máy đi lại cả kho một lần. Ở 100.000 tệp việc này tốn 15 giây máy. Chưa sửa, xem mục Việc để bước sau.

## Màn Tài liệu báo gì

Dưới dòng đếm số tài liệu có thêm một dòng, ví dụ: "Sổ mục lục nặng 15,3 MB. File mới vào kho tìm được sau khoảng 1 phút."

Bình thường con số thứ hai là 1 đến 2 phút. Máy đo nó ở mỗi lượt quét.

Khi một trong ba số vượt mức đã đo thử, màn Tài liệu và mục Cần để ý hiện một dòng cảnh báo.

| Số | Mức cảnh báo | Vì sao chọn mức này |
|---|---|---|
| Số tài liệu trong sổ | hơn 100.000 | Lượt đo lớn nhất là 100.000 tệp. |
| Cỡ sổ mục lục | hơn 150 MB | Sổ của kho giả 100.000 tệp nặng 141 MB. |
| File mới chờ tới lúc tìm được | hơn 10 phút | Ở 100.000 tệp con số đo được là 84 giây. |

Gặp cảnh báo thì làm như sau.

- Cảnh báo về số tài liệu hay cỡ sổ: việc tìm vẫn chạy. Quá mức này chưa ai đo, nên tìm có thể chậm dần. Báo người sửa máy chủ đo lại theo mục Cách đo lại.
- Cảnh báo về thời gian chờ: thường gặp khi nhiều file về cùng lúc, ví dụ vừa nối một Drive lớn. Máy chủ tự đọc dần. Qua một ngày chưa hết thì báo người sửa máy chủ.

## Số đo

Kho giả gồm Word, Excel, PDF, txt, ảnh, PDF scan và file lạ. Tên file lộn xộn như người dùng hay đặt. Mỗi tệp chỉ có vài dòng chữ, nên sổ của kho thật sẽ nặng hơn sổ ở đây. Tệp kết quả đầy đủ nằm trong `docs/thu-tai/`, tên có chữ `b72`.

### 10.000 tệp, trước và sau khi sửa

| Việc | Trước | Sau |
|---|---|---|
| Đọc cả kho lần đầu | 117 giây | 104 giây |
| Một lượt quét khi kho không đổi | 1,7 giây | 2,0 giây |
| Tìm câu 1 từ (giữa / chậm) | 6,0 / 15,4 ms | 6,2 / 14,6 ms |
| Tìm câu 3 từ | 9,4 / 14,4 ms | 9,5 / 17,2 ms |
| Tìm câu không ra gì | 12,9 / 14,2 ms | 14,6 / 27,0 ms |
| Tìm khúc giữa tên file | 13,1 / 14,2 ms | 13,6 / 20,6 ms |
| Tìm trong lúc sổ đọc cả kho lần đầu, lần chậm nhất | 14.519 ms | 26 ms |
| Số lần tìm được trong lúc đó | 17 lần trong 18 giây | 94 lần trong 20 giây |
| Đếm số tài liệu cho trang | 15,9 ms | 2,2 ms |
| Tìm tên đã đặt cho bản giống hệt | 18,3 ms | 1,4 ms |
| Tìm bản lưu cùng mã băm | 4,9 ms | 0,8 ms |
| Liệt kê file nhận trong ngày | 4,6 ms | 0,8 ms |
| Lấy hàng chờ đặt tên | 38,2 ms | 29,0 ms |
| Cỡ sổ | 15,3 MB | 16,2 MB |
| Bộ nhớ lúc cao nhất | 206 MB | 204 MB |
| File mới chờ tới lúc tìm được, chậm nhất | 62 giây | 62 giây |

"Giữa" là mức mà một nửa số lần tìm nhanh hơn (p50). "Chậm" là mức mà 95% số lần tìm nhanh hơn (p95). Thời gian tìm dao động vài mili giây giữa hai lượt đo. Chênh lệch cỡ đó không do lần sửa gây ra.

### 100.000 tệp, trước khi sửa

| Việc | Số đo |
|---|---|
| Kéo Drive lần đầu (20.000 tệp) | 466 giây |
| Đi hết kho một lượt | 13 giây |
| Đọc cả kho lần đầu | 1.104 giây (18 phút) |
| Một lượt quét khi kho không đổi | 14,9 giây |
| Một lượt quét sau khi 1% tệp đổi | 35 giây |
| Chỉ mục tri thức đọc hết | 129 giây máy, 15 lượt |
| Dựng `/api/state`, lần đầu sau một phút nghỉ | 0,78 giây |
| Đặt tên, không tính giờ gọi AI | 1.168 giây cho 3.312 lô |
| Đặt tên, ước cả giờ gọi AI (30 giây một lô) | 41 giờ |
| OCR 12.070 ảnh và PDF scan (15 giây một trang) | 50 giờ |
| Tìm câu 1 từ (giữa / chậm) | 51 / 158 ms |
| Tìm câu 3 từ | 84 / 130 ms |
| Tìm câu không ra gì | 101 / 111 ms |
| Tìm khúc giữa tên file | 102 / 108 ms |
| Tìm trong lúc một lượt quét đang ghi | một lần chờ 28 giây rồi báo sổ bị khoá |
| Cỡ sổ | 141 MB |
| Bộ nhớ lúc cao nhất | 544 MB |
| File mới chờ tới lúc tìm được, chậm nhất | 84 giây |

Thời gian tìm tăng gần đúng theo số tài liệu: gấp 10 lần tệp thì chậm chừng 8 lần.

OCR đo thật trên máy host với 3 trang A4 dày chữ: 8,7 giây một trang, cộng 21 giây nạp lần đầu.

## Đã sửa

1. Người tìm không còn bị lượt quét khoá. Lượt quét ghi nhiều làm đầy bộ đệm 2 MB của SQLite. Khi đó SQLite đẩy trang ra đĩa giữa chừng và khoá mọi người đọc tới lúc lượt đó xong. Lượt quét có hạn giờ nay giữ trang trong bộ nhớ tới lúc commit (`PRAGMA cache_spill = 0`). Người tìm đọc sổ như trước lượt quét, không phải chờ.
2. Bốn chỉ mục cho truy vấn nền: `tl(bam)`, `tl(gan, loai)`, `tl(khu, them)`, `nguon(nguon)`. Lượt quét đầu tiên sau khi cập nhật tự tạo chúng. Sổ nặng thêm chừng 6%.
3. Màn Tài liệu hiện cỡ sổ, thời gian chờ và cảnh báo khi vượt mức đã đo.

## Việc để bước sau

Những việc dưới đây cần sửa lớn hơn nên chưa làm.

- Quét tăng dần. Mỗi phút máy đi lại cả kho và so từng tệp: 2 giây ở 10.000 tệp, 15 giây ở 100.000 tệp. Hướng sửa: chỉ đi những thư mục có thay đổi, hoặc dùng danh sách thay đổi mà lượt kéo Drive đã có. Nên làm trước khi kho vượt 50.000 tệp.
- Chuyển sổ sang chế độ WAL. Lần này chưa làm vì ba lý do. Bản chụp sổ đi theo bản sao lưu sẽ mang cờ WAL và để lại tệp `-wal`, `-shm` cạnh nó. Mỗi lần mở sổ chậm thêm chừng 1 mili giây. Mọi chỗ xoá hay thay sổ phải dọn cả tệp `-wal` cũ. Cách giữ trang trong bộ nhớ đã hết chỗ khoá đo được. Chỉ cần WAL khi lượt quét không hạn giờ (đọc lại cả kho sau khi thêm bộ đọc mới) gây khoá.
- Tìm khúc giữa tên file. Bậc này quét cả bảng: 13 ms ở 10.000 tệp, 102 ms ở 100.000 tệp. Hướng sửa: thêm bảng FTS5 kiểu trigram cho tên file.
- Chỉ mục tri thức. Tệp chỉ mục của 100.000 tệp nặng 24 MB và được đọc cả vào bộ nhớ, đẩy bộ nhớ lên 544 MB. Hướng sửa: chuyển sang SQLite.
- Hàng chờ đặt tên. Mỗi lô máy đọc lại chữ của mọi tệp đang chờ: 30 ms ở 10.000 tệp. Ở 100.000 tệp cả phần việc của máy cho một lô là chừng 350 ms. Con số này nhỏ so với 30 giây gọi AI nên chưa đáng sửa.
- Đọc kho lần đầu. Đọc chữ, OCR và đặt tên cho 100.000 tệp mất nhiều ngày. Nên nối kho lớn từng phần, hoặc cho OCR chạy ban đêm.

## Cách đo lại

- Đo: `python cong-cu/thu-tai-kho.py --so-tep 10000 --gia-claude --ra kq.json`. Cờ và ý nghĩa từng số ghi ở đầu tệp công cụ và trong `cong-cu/README.md`.
- Từ 30.000 tệp trở lên: giữ khoá bộ kiểm, chạy ở mức ưu tiên thấp, mỗi lúc một bản. Lượt 100.000 tệp mất chừng một giờ.
- Đo xong thì chép tệp kết quả vào `docs/thu-tai/` và sửa bảng trong bài này.
- Mức cảnh báo nằm ở `SO_NGUONG` trong `van-phong/thienkhu/mien.py`. Đo tới mức lớn hơn thì nâng số ở đó.
