# Video hướng dẫn bỏ file vào Drive (B74)

Nguồn của tệp `van-phong/vendor/huong-dan-bo-file.mp4`, video không tiếng đi kèm Bàn Việc (màn `xem-video`, `van-phong/src/ban-viec/man/video.js`).

Phim là mã, không phải bản quay màn hình: mỗi cảnh là một hàm vẽ theo giây, đặt trên ảnh chụp các màn thật của Bàn Việc với dữ liệu mẫu (bàn mẫu "NhanvienD", tên file mẫu, không email, không dữ liệu thật). Phần Drive trong trình duyệt là hình vẽ. Dựng bằng skill `claude-motion` cài trên máy host; không dịch vụ ngoài, không khoá.

## Có gì ở đây

- `src/scenes.json`: thứ tự và độ dài từng cảnh. Tổng các cảnh trước `sep` là phần cho mọi người (120 giây); cảnh `sep` là đoạn thêm cho người duyệt.
- `src/scene-*.js`: mỗi cảnh một tệp, phụ đề nằm ngay trong tệp (`loi`).
- `src/shared.js`, `src/base.css`: khung chung (tiêu đề chương, phụ đề, con trỏ, vùng sáng, thẻ ba thư mục).
- `src/khung.json`: hộp bao các chỗ máy quay và con trỏ cần tới, do `chup.mjs` đo trên trang thật.
- `src/chup.mjs`: chụp các màn thật của Bàn Việc làm hình nền.
- `src/nap.mjs`: nạp nguồn vào kho phim của `claude-motion`.

Kho phim (`db/`, `_blobs/`, `history/`, `exports/`) dựng lại được từ `src/` nên không nằm trong git.

## Dựng lại khi giao diện hay lời đổi

Chạy từ gốc repo, trên máy host. `A` là `scripts/artifact.mjs` trong thư mục skill `claude-motion`.

1. Chụp lại màn thật: `node cong-cu/video-bo-file/src/chup.mjs --ra <thư mục ảnh>`.
2. Nạp vào kho phim: `node cong-cu/video-bo-file/src/nap.mjs <A> <thư mục ảnh>`. Chỉ sửa lời hay mã cảnh thì bỏ tham số thư mục ảnh.
3. Xem trước: `node <A> open cong-cu/video-bo-file`, hay rút vài khung: `node <A> stills cong-cu/video-bo-file --every 12`.
4. Xuất: `node <A> export cong-cu/video-bo-file --out cong-cu/video-bo-file/exports/huong-dan-bo-file.mp4 --height 600 --fps 20 --quality low`.
5. Chép tệp vừa xuất thành `van-phong/vendor/huong-dan-bo-file.mp4`.
6. Đổi độ dài cảnh thì sửa `CHUONG` và `HET` trong `man/video.js` cho khớp; `tests/test_b74_video.py` giữ chỗ này và giữ tệp không quá 8 MB.

Bộ xuất của `claude-motion` đặt lượng bit theo cỡ hình: 720p ra chừng 10 MB, nên bản đi kèm dùng 600p. Màn xem trong Bàn Việc rộng tối đa 960 điểm.

## Luật nội dung

Lời trong phim phải khớp trang đang chạy và các bài trong `docs/huong-dan-ban-viec/` (`04-bo-file.md`, `02-sep-gui.md`, `13-mat-mang.md`). Tên nút trong phụ đề phải có thật trên màn. Không thêm tính năng trang chưa có.
