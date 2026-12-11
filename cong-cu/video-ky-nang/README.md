# Video hướng dẫn màn Kỹ năng (B81)

Nguồn của tệp `van-phong/vendor/huong-dan-ky-nang.mp4`. Màn `#/man/xem-video/ky-nang` phát tệp này (`van-phong/src/ban-viec/man/video.js`). Nút **Xem video hướng dẫn** ở đầu màn Kỹ năng mở màn đó. Lần đầu vào màn Kỹ năng, video hiện ngay trên màn và phải xem hết mới dùng được.

Phim dựng đúng cách của video bỏ file (`cong-cu/video-bo-file`, B74), bằng skill `claude-motion` cài trên máy host. Phim là mã, không phải bản quay màn hình: mỗi cảnh là một hàm vẽ theo giây, đặt trên ảnh chụp màn Kỹ năng thật với dữ liệu mẫu. Bàn mẫu là "Mai" (nhân viên) và "An" (sếp), tên kỹ năng mẫu, không dữ liệu thật. Không dịch vụ ngoài, không khoá. Bản quay màn cũ (`quay.py`, `buoc.json`) đã bỏ theo lời chủ.

## Có gì ở đây

- `src/scenes.json`: thứ tự và độ dài từng cảnh. Các cảnh trước `sep` là phần cho mọi người (149 giây). Cảnh `sep` là đoạn thêm cho người duyệt (30 giây).
- `src/scene-*.js`: mỗi cảnh một tệp. Phụ đề nằm ngay trong tệp.
- `src/shared.js`, `src/base.css`: chép từ video bỏ file. `shared.js` thêm hai tuỳ chọn: `tong` (số chương trên thanh mốc) và `so_hien` (ẩn số chương ở cảnh chốt).
- `src/score.js`: nhạc nền và tiếng tương tác, ghi bằng nốt và giây.
- `src/khung.json`: hộp bao các chỗ máy quay và con trỏ cần tới, do `chup.py` đo trên trang thật.
- `src/chup.py`: chụp các màn thật của Bàn Việc làm hình nền.
- `src/nap.mjs`: nạp nguồn vào kho phim của `claude-motion`.

Kho phim (`db/`, `_blobs/`, `history/`, `exports/`) dựng lại được từ `src/` nên không nằm trong git.

Video bỏ file chụp bằng `chup.mjs` (Node mở trang mẫu). Ở đây dùng `chup.py`, vì màn Kỹ năng cần hai bàn thật (nhân viên và sếp) nói chuyện với máy chủ kỹ năng. `chup.py` dựng chúng bằng khung kiểm thử của `tests/test_b81_kho_ky_nang.py`: máy chủ chạy trong cùng tiến trình, kho tạm, không đụng kho thật. Ảnh chụp ở 1280x720, độ nét gấp đôi.

## Dựng lại khi giao diện hay lời đổi

Chạy từ gốc repo, trên máy host. `A` là `scripts/artifact.mjs` trong thư mục skill `claude-motion`.

1. Chụp lại màn thật: `python cong-cu/video-ky-nang/src/chup.py --ra <thư mục ảnh>`. Đặt `PYTHONIOENCODING=utf-8` nếu cửa sổ lệnh báo lỗi chữ.
2. Nạp vào kho phim: `node cong-cu/video-ky-nang/src/nap.mjs <A> <thư mục ảnh>`. Chỉ sửa lời hay mã cảnh thì bỏ tham số thư mục ảnh.
3. Xem trước: `node <A> open cong-cu/video-ky-nang`, hay rút vài khung: `node <A> stills cong-cu/video-ky-nang --every 12`.
4. Xuất bản gốc: `node <A> export cong-cu/video-ky-nang --out cong-cu/video-ky-nang/exports/goc.mp4 --height 720 --fps 20 --quality high`, và tiếng riêng: `node <A> export cong-cu/video-ky-nang --audio-only --out cong-cu/video-ky-nang/exports/tieng.wav`.
5. Nén bằng ffmpeg cho vừa 8 MB, chạy trong `cong-cu/video-ky-nang/exports`: `ffmpeg -i goc.mp4 -i tieng.wav -map 0:v -map 1:a -t 179 -c:v libx264 -preset veryslow -crf 24 -g 100 -pix_fmt yuv420p -c:a aac -b:a 80k -ac 2 -movflags +faststart huong-dan-ky-nang.mp4`. Chép tệp ra thành `van-phong/vendor/huong-dan-ky-nang.mp4`. Máy host không cài sẵn ffmpeg: lấy bản chạy rời như README của video bỏ file.
6. Đổi độ dài cảnh thì sửa `CHUONG_KN` và `HET_KN` trong `man/video.js` cho khớp. Đổi hẳn nội dung video thì tăng `VIDEO_BAN` trong `tram/luat_ky_nang.py`: mọi bàn phải xem lại một lần. `tests/test_b81_kho_ky_nang.py` giữ chỗ khớp chương, giữ tiếng bấm khớp hình và giữ tệp không quá 8 MB.

## Tiếng

Nhạc nền và tiếng tương tác đều tự tạo trong `src/score.js`, cùng bộ nốt với video bỏ file. Không dùng bản thu, bài hát, mẫu tiếng hay dịch vụ nào của người khác.

- Nhạc: hợp âm đệm ấm và một giai điệu ngũ cung thưa, 60 nhịp mỗi phút, nhỏ dần trong 3 giây cuối. Cảnh chốt chỉ còn một hợp âm ngân.
- Tiếng tương tác: tiếng bấm ở đúng giây con trỏ bấm (`BAM` phải khớp mảng bấm của `W.tro` trong từng cảnh), tiếng thả thư mục, tiếng dấu tick, tiếng sang chương.
- Đo lại: `node <A> score cong-cu/video-ky-nang --levels`.
- Màn xem luôn mở tắt tiếng. Người xem bấm Bật tiếng mới nghe.

## Luật nội dung

Lời trong phim phải khớp màn Kỹ năng đang chạy và bài `docs/huong-dan-ban-viec/10-ky-nang.md`. Tên nút trong phụ đề phải có thật trên màn. Không thêm tính năng trang chưa có.
