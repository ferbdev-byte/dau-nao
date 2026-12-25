# Dựng video Reel (B101, B243)

Từ B243 (chủ 25/12/2026), mọi Reel tự động làm theo kiểu giấy cắt dán của video mẫu chủ đã duyệt: video dọc 9:16 1080x1920, 30 tới 40 giây, linh vật Scrapoo, logo góc trên bên phải, nhãn "Video minh họa", phụ đề lớn có cụm nhấn màu vàng chanh, giọng đọc VieNeu Mỹ Duyên x1,20, tiếng -14 LUFS. Bộ vẽ cũ (engine animation-studio, kiểu Lemo Mid-century Cartoon) đã gỡ.

## Các tệp

- `giay/index.html`: trang cảnh của một video. Nó nạp `du-lieu.js`, tệp máy chủ sinh cho từng video lúc dựng (lịch cảnh, phụ đề, kịch bản, tên, logo), không nằm trong repo.
- `giay/chung.js`: đồ nghề giấy cắt (mảnh giấy, bóng đổ, hạt giấy, phụ đề, nhãn, logo, linh vật, đồ vật, thẻ kết) và phần lắp cảnh, chuyển cảnh, nạp phông. Mọi hình là hàm của thời gian, không số ngẫu nhiên thật.
- `giay/canh.js`: các mẫu cảnh (`MAU.<tên>`). Máy chủ chọn mẫu theo kiểu kể (`KHUNG_CANH` trong `thienkhu/reels.py`), Claude chỉ viết chữ và tham số, máy chủ kiểm theo `MAU_CANH` trước khi dựng. Thêm mẫu cảnh: viết hàm trong `canh.js`, ghi mô tả và tham số vào `MAU_CANH`, thêm vào `KHUNG_CANH`, viết kiểm thử.
- `giay/soat.mjs`: soát chữ mỗi 0,1 giây (chữ sát mép, chữ đè chữ) và xuất danh sách tiếng động cho bộ trộn. Sau đó máy chủ chạy thêm `readcheck` của engine, phải ra `"passed": true`.
- `giay/tron.py`: trộn giọng, nhạc nền và tiếng động bằng `mix_master.py` của engine. Chạy bằng Python có numpy và scipy, không phải Python của máy chủ.
- `giay/fonts/`: Baloo 2 ExtraBold đổi tên (`BalooBLS.ttf`, giấy phép `OFL-Baloo2.txt`) và Be Vietnam Pro (giấy phép `OFL-BeVietnamPro.txt`), đều SIL Open Font License.

Ảnh linh vật không nằm trong repo. Chủ đặt bốn ảnh `linh-vat-cuoi.jpg`, `linh-vat-giat.jpg`, `linh-vat-lo.jpg`, `linh-vat-quyet.jpg` (1080x1920, linh vật nằm trong vòng tròn tâm 540, 1012, bán kính 388) vào thư mục khai ở `linh_vat`. Logo lấy từ thư mục ảnh của phòng Facebook lúc dựng: `logo-goc.jpg` (logo gốc chủ đặt) nếu có, không thì `logo.png` lấy từ page.

## Cấu hình

Khoá `reels_cong_cu` trong `cau-hinh.json` (ngoài git), mỗi mục là một đường dẫn trên máy host:

| Khoá | Là gì |
|---|---|
| `explainer` | thư mục skill explainer-video đã quét (có `core/runtime`, `core/render`, `core/audio`) |
| `python` | Python có numpy, scipy, PIL: trộn tiếng, soát hình |
| `giong` | Python của bộ đọc VieNeu |
| `doc_giong` | tệp `doc-ban.py` đọc `loi.json`, ghi mỗi đoạn một `.wav` và một `.json` mốc từng từ |
| `linh_vat` | thư mục bốn ảnh linh vật |
| `ten_giong`, `toc` | tuỳ chọn, mặc định `Mỹ Duyên` và `1.2` |
| `node`, `ffmpeg` | tuỳ chọn, mặc định lấy trên PATH |

Thiếu mục nào thì video báo lỗi "Máy chủ thiếu ... (cấu hình reels_cong_cu)" và không dựng. Không có khoá hay mật khẩu nào trong cấu hình này.

## Các bước dựng

Máy chủ dựng ở luồng nền, mỗi lúc một video (`phong/facebook.py`, `_dung_cho`), gọi `reels.dung()`:

1. Giọng đọc: mỗi cảnh một đoạn. Mốc câu thật của giọng quyết lịch cảnh và phụ đề (`xep_lich`, `lich_video`): video ngắn hơn 30 giây thì thêm đều vào mỗi cảnh, dài hơn 40 giây thì không dựng.
2. Soát chữ (`soat.mjs`) rồi `readcheck` của engine. Chưa đạt thì không dựng tiếp.
3. Trộn tiếng (`tron.py`), dựng hình bằng Chrome ẩn (`render-video.mjs` của engine).
4. Ghép bằng ffmpeg, chuẩn màu bt709, đưa tiếng về -14 LUFS (đo trước, chỉnh một lần), đo lại; lệch quá 0,5 thì báo lỗi. Ảnh đầu video lấy ở giây thứ 3.

Video kiểu cũ (`kich_ban.phong_cach` khác `giay-cat` và `giay-cat-dan`) không bao giờ được đăng. Video tự động kiểu cũ còn nằm nháp thì trong hai ngày trước giờ đăng máy chủ tự làm lại theo kiểu giấy cắt, giữ giờ đăng và đề tài. Video làm tay thì giữ lại, chờ người viết lại.
