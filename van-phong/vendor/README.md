# Thư viện viết sẵn

Trang điều hành dùng bốn thư viện, đặt sẵn ở đây để trang chạy không cần mạng. Trang gọi chúng theo tên (`three.min.js`...); máy chủ (`thienkhu/may_chu/web.py`) chỉ đường tới thư mục này. Trang Bàn Việc (`ban-viec.html`) chỉ dùng `three.min.js` và `OrbitControls.js`: Bàn Việc (`tram/giao_dien.py`, đóng gói bằng `tram/dong_goi.py`) chỉ mang hai tệp đó, cùng `an-giang.json` và biểu tượng `ban-viec.ico`. Không sửa các file này; muốn đổi bản thì thay cả file và ghi lại ở bảng dưới.

| File | Thư viện | Bản | Giấy phép | Nguồn |
|---|---|---|---|---|
| `three.min.js` | three.js | r128 | MIT (Three.js Authors) | https://github.com/mrdoob/three.js |
| `OrbitControls.js` | OrbitControls, phần `examples/js` của three.js | r128 | MIT (Three.js Authors) | https://github.com/mrdoob/three.js |
| `gsap.min.js` | GSAP | 3.15.1 | GreenSock Standard License, miễn phí | https://gsap.com/standard-license |
| `lenis.min.js` | Lenis (cuộn mượt) | 1.3.27 | MIT (darkroom.engineering) | https://github.com/darkroomengineering/lenis |

GSAP và Lenis thiếu thì trang vẫn chạy, chỉ mất chuyển động và cuộn mượt. three.js và OrbitControls thì trang cần.

`huong-dan-bo-file.mp4` cũng không phải thư viện ngoài: video hướng dẫn bỏ file vào Drive của Bàn Việc (B74), có nhạc nền và tiếng bấm tự tổng hợp (không dùng nhạc hay mẫu tiếng của ai, xem `cong-cu/video-bo-file/README.md`), chữ nằm sẵn trong hình. Bàn Việc phục vụ nó ở `/huong-dan-bo-file.mp4` (`tram/giao_dien.py`, có tua) và `tram/dong_goi.py` đóng vào exe; trang điều hành không dùng. Nguồn và cách dựng lại ở `cong-cu/video-bo-file/README.md`; `tests/test_b74_video.py` giữ tệp không quá 8 MB.

`ban-viec.ico` không phải thư viện ngoài: biểu tượng của BanViec.exe và Cai-Ban-Viec.exe (B24, FR-042; hình mới B54: lõi sáng, ba chấm cam, xanh dương, xanh lá trên một quỹ đạo), dựng từ token màu của `van-phong/src/css/dna.css` bằng `python cong-cu/bieu-tuong.py` (`--check` so với tệp đang có). Đổi token màu hay hình thì dựng lại. Cùng bộ dựng đó ghi `khay-lam.ico`, `khay-mat.ico`, `khay-moi.ico` (biểu tượng khay của Bàn Việc khi trợ lý đang làm, khi mất kết nối, khi có việc mới; `tram/dong_goi.py` đóng vào exe), `ban-viec-512.png` (thẻ Link tải Bàn Việc) và hai bản vẽ `van-phong/src/anh/ban-viec.svg`, `ban-viec-nho.svg` (bản gọn là favicon và logo của trang Bàn Việc). `python cong-cu/bieu-tuong.py --xem <thư mục>` ghi ảnh xem trước mọi cỡ trên nền sáng và tối; `--kiem-exe <exe>` đọc tài nguyên của một exe xem có mang đủ biểu tượng không.
