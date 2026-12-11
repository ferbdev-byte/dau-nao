# Video hướng dẫn màn Kỹ năng (B81)

Nguồn của `van-phong/vendor/huong-dan-ky-nang.mp4`. Màn `#/man/xem-video/ky-nang` phát tệp này; nút **Hướng dẫn** trên màn Kỹ năng mở màn đó.

Video là bản quay màn Bàn Việc thật, không vẽ lại. `quay.py` dựng Bàn Việc của bản đang có trong repo bằng khung kiểm thử: máy chủ kỹ năng chạy trong cùng tiến trình với kho tạm và dữ liệu mẫu, hai bàn mẫu An (sếp) và NhanvienD (nhân viên). Trình duyệt không giao diện mở trang thật và bấm chuột thật. Mỗi khung là một ảnh chụp màn. Sau khi chụp chỉ thêm dải chú thích dưới hình và vòng sáng chỗ bấm. Tiếng bấm và tiếng thả do `quay.py` tự tổng hợp, không có nhạc. Bước thả thư mục chọn tệp .zip qua ô chọn tệp, vì trình duyệt không giao diện không kéo được thư mục từ Explorer.

## Quay lại khi giao diện đổi

Chạy từ gốc repo, trên máy host:

1. Lấy ffmpeg chạy rời: `pip install --target <thư mục tạm> imageio-ffmpeg` (tệp `imageio_ffmpeg/binaries/ffmpeg-win-x86_64-*.exe`). Không cài vào hệ thống.
2. `python cong-cu/video-ky-nang/quay.py --ra <thư mục ra> --ffmpeg <ffmpeg.exe>`.
3. Chép `<thư mục ra>/huong-dan-ky-nang.mp4` thành `van-phong/vendor/huong-dan-ky-nang.mp4`, và `buoc.json` thành `cong-cu/video-ky-nang/buoc.json`.
4. Sửa `CHUONG_KN` trong `van-phong/src/ban-viec/man/video.js` theo giây của `buoc.json`, rồi dựng lại trang. `tests/test_b81_kho_ky_nang.py` giữ chỗ khớp này và giữ tệp không quá 8 MB.

Thư mục ra còn có `khung/` (từng khung đã thêm chú thích), `tieng.wav` và bốn ảnh màn thật không thêm gì (`anh-*.png`).
