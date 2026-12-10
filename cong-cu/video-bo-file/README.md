# Video hướng dẫn bỏ file vào Drive (B74)

Nguồn của tệp `van-phong/vendor/huong-dan-bo-file.mp4`, video đi kèm Bàn Việc, có nhạc nền nhẹ và tiếng bấm (màn `xem-video`, `van-phong/src/ban-viec/man/video.js`).

Phim là mã, không phải bản quay màn hình: mỗi cảnh là một hàm vẽ theo giây, đặt trên ảnh chụp các màn thật của Bàn Việc với dữ liệu mẫu (bàn mẫu "Mai", người nhận mẫu Binh, Nga, Dung: không trùng tên nhân viên nào; tên file mẫu, không email, không dữ liệu thật). Phần Drive trong trình duyệt là hình vẽ. Dựng bằng skill `claude-motion` cài trên máy host; không dịch vụ ngoài, không khoá.

## Có gì ở đây

- `src/scenes.json`: thứ tự và độ dài từng cảnh. Tổng các cảnh trước `sep` là phần cho mọi người (126 giây); cảnh `sep` là đoạn thêm cho người duyệt.
- `src/scene-*.js`: mỗi cảnh một tệp, phụ đề nằm ngay trong tệp (`loi`).
- `src/shared.js`, `src/base.css`: khung chung (tiêu đề chương, phụ đề, con trỏ, vùng sáng, thẻ ba thư mục).
- `src/score.js`: nhạc nền và tiếng tương tác, ghi bằng nốt và giây (xem mục Tiếng).
- `src/khung.json`: hộp bao các chỗ máy quay và con trỏ cần tới, do `chup.mjs` đo trên trang thật.
- `src/chup.mjs`: chụp các màn thật của Bàn Việc làm hình nền.
- `src/nap.mjs`: nạp nguồn vào kho phim của `claude-motion`.

Kho phim (`db/`, `_blobs/`, `history/`, `exports/`) dựng lại được từ `src/` nên không nằm trong git.

## Dựng lại khi giao diện hay lời đổi

Chạy từ gốc repo, trên máy host. `A` là `scripts/artifact.mjs` trong thư mục skill `claude-motion`.

1. Chụp lại màn thật: `node cong-cu/video-bo-file/src/chup.mjs --ra <thư mục ảnh>`.
2. Nạp vào kho phim: `node cong-cu/video-bo-file/src/nap.mjs <A> <thư mục ảnh>`. Chỉ sửa lời hay mã cảnh thì bỏ tham số thư mục ảnh.
3. Xem trước: `node <A> open cong-cu/video-bo-file`, hay rút vài khung: `node <A> stills cong-cu/video-bo-file --every 12`.
4. Xuất bản gốc: `node <A> export cong-cu/video-bo-file --out cong-cu/video-bo-file/exports/goc.mp4 --height 720 --fps 20 --quality high` (chừng 17 MB), và tiếng riêng: `node <A> export cong-cu/video-bo-file --audio-only --out cong-cu/video-bo-file/exports/tieng.wav`.
5. Nén lại bằng ffmpeg cho vừa 8 MB, chạy trong `cong-cu/video-bo-file/exports`: `ffmpeg -i goc.mp4 -i tieng.wav -map 0:v -map 1:a -t 150 -c:v libx264 -preset veryslow -crf 24 -g 100 -pix_fmt yuv420p -c:a aac -b:a 80k -ac 2 -movflags +faststart huong-dan-bo-file.mp4`. Chép tệp ra thành `van-phong/vendor/huong-dan-bo-file.mp4`.
6. Đổi độ dài cảnh thì sửa `CHUONG` và `HET` trong `man/video.js` cho khớp; `tests/test_b74_video.py` giữ chỗ này và giữ tệp không quá 8 MB.

Bộ xuất của `claude-motion` không cho đặt lượng bit: bản 600p có tiếng ra 10,4 MB (tiếng luôn 128 kbps). Vì vậy xuất bản gốc chất lượng cao rồi nén bằng ffmpeg: 720p, 20 khung mỗi giây, tiếng AAC 80 kbps, ra chừng 7,4 MB. Máy host không cài sẵn ffmpeg; lượt B74 lấy bản chạy rời bằng `pip install --target <thư mục tạm> imageio-ffmpeg` (tệp `ffmpeg-win-x86_64-*.exe` trong `imageio_ffmpeg/binaries`), không cài vào hệ thống và không thành phụ thuộc của máy chủ hay Bàn Việc.

## Tiếng

Nhạc nền và tiếng tương tác đều tự tạo trong `src/score.js`, do bộ tổng hợp của `claude-motion` phát ra từ nốt nhạc ghi trong tệp. Không dùng bản thu, bài hát, mẫu tiếng hay dịch vụ nào của người khác, nên không vướng bản quyền và không cần ghi nguồn.

- Nhạc: hợp âm đệm ấm và một giai điệu ngũ cung thưa, 60 nhịp mỗi phút, soạn suốt chiều dài phim (không có điểm lặp), nhỏ dần trong 3 giây cuối.
- Tiếng tương tác: tiếng bấm ở đúng giây con trỏ bấm (`BAM`, phải khớp mảng `bam` của `W.tro` trong từng cảnh; `tests/test_b74_video.py` giữ), tiếng thả file, tiếng dấu tick, tiếng sang chương.
- Mức đo trên tệp đi kèm (10/12/2026): cả bài -24,3 LUFS, đỉnh -7,5 dBFS, đỉnh tiếng bấm chừng -9 dBFS trên nền nhạc chừng -26 dBFS, tiếng bấm tới sau khung hình 10 đến 12 mili giây. Đo lại: `node <A> score cong-cu/video-bo-file --levels`.
- Màn xem trong Bàn Việc luôn mở tắt tiếng; người xem bấm Bật tiếng mới nghe.

## Luật nội dung

Lời trong phim phải khớp trang đang chạy và các bài trong `docs/huong-dan-ban-viec/` (`04-bo-file.md`, `02-sep-gui.md`, `13-mat-mang.md`). Tên nút trong phụ đề phải có thật trên màn. Không thêm tính năng trang chưa có.
