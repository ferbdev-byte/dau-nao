# Dựng video Reel (B101)

Dự án animation-studio chủ đưa (`scrapoo-reels-du-an.tgz`, 14/12/2026): mọi khung hình và mọi âm thanh đều là mã. Máy chủ dùng nó để dựng video Reel 9:16 cho page Facebook.

- `engine/`: bộ dựng của mẫu (Node, Chrome ẩn, ffmpeg). Giữ nguyên văn, không sửa.
- `thu-vien.js`: thư viện cảnh, vẽ theo kiểu Lemo Mid-century Cartoon (B115). Mỗi loại cảnh (mở đầu, chồng đồ, ẦM, Scrapoo nói, bước, lựa chọn, đáp án, hiểu lầm, sự thật, trước, sau, giờ, thẻ cuối) là một hàm vẽ thuần theo thời gian `t`. Cũng có linh vật Scrapoo, sáu nhân vật phụ, 19 vật, tám bối cảnh, lớp theo mùa và nhãn "Video minh họa".
- `lemo/`: bộ vẽ của kiểu Lemo Mid-century Cartoon: mảng màu phẳng, nét mực có chỗ ngắt, màu in lệch khỏi nét, rung 12 hình mỗi giây, hạt giấy. `toon.js` và `chars.js` chép nguyên văn từ thư viện Lemo-Opuscar của Lemomo (LemoLab), bản `439b98af`, thư mục `styles/midcentury-toon/demo/engine/`; không sửa. Giấy phép MIT trong `lemo/LICENSE-MIT.txt`. Tài liệu của thư viện (các tệp `.md`) theo giấy phép khác (CC BY-NC) nên không chép vào đây. `scrapoo.js` là linh vật Scrapoo vẽ bằng bộ này, mã của mình. `nap.js` nạp các mô-đun đó cho `thu-vien.js`.
- `song.js`: nhạc và tiếng động theo `score.js`. Không có giọng đọc.
- `dung.js`: chạy `engine/render.js` trên Windows mà không sửa engine. Nó đếm khung và đọc độ dài bằng ffmpeg vì gói pip `imageio-ffmpeg` không có ffprobe, và chạy mọi tiến trình con ẩn cửa sổ.
- `score.js`, `film.js`: không nằm trong repo. `thienkhu/reels.py` sinh hai tệp này từ kịch bản JSON cho từng video, trong một thư mục tạm.

Máy chủ dựng ở luồng nền, mỗi lúc một video (`phong/facebook.py`, `_dung_cho`). Dựng tay một video để thử: xem `reels.dung()`.

Thêm một bậc cải tiến hình: viết phần vẽ trong `thu-vien.js` (điều kiện `CAP >= n`), ghi một dòng vào `CAI_TIEN` trong `thienkhu/reels.py`. Máy chủ mở mỗi tuần một bậc và ghi vào nhật ký Reel.

Phông: `assets/BalooBLS.ttf` là Baloo 2 ExtraBold đổi tên (SIL Open Font License, `assets/OFL-Baloo2.txt`). Phông của engine kèm giấy phép trong `engine/fonts/`.
