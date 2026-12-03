# Thư viện viết sẵn

Trang điều hành dùng bốn thư viện, đặt sẵn ở đây để trang chạy không cần mạng. Trang gọi chúng theo tên (`three.min.js`...); máy chủ (`thienkhu/may_chu/web.py`) chỉ đường tới thư mục này. Trang Bàn Việc (`ban-viec.html`) chỉ dùng `three.min.js` và `OrbitControls.js`: Bàn Việc (`tram/giao_dien.py`, đóng gói bằng `tram/dong_goi.py`) chỉ mang hai tệp đó, cùng `an-giang.json` và biểu tượng `ban-viec.ico`. Không sửa các file này; muốn đổi bản thì thay cả file và ghi lại ở bảng dưới.

| File | Thư viện | Bản | Giấy phép | Nguồn |
|---|---|---|---|---|
| `three.min.js` | three.js | r128 | MIT (Three.js Authors) | https://github.com/mrdoob/three.js |
| `OrbitControls.js` | OrbitControls, phần `examples/js` của three.js | r128 | MIT (Three.js Authors) | https://github.com/mrdoob/three.js |
| `gsap.min.js` | GSAP | 3.15.1 | GreenSock Standard License, miễn phí | https://gsap.com/standard-license |
| `lenis.min.js` | Lenis (cuộn mượt) | 1.3.27 | MIT (darkroom.engineering) | https://github.com/darkroomengineering/lenis |

GSAP và Lenis thiếu thì trang vẫn chạy, chỉ mất chuyển động và cuộn mượt. three.js và OrbitControls thì trang cần.

`ban-viec.ico` không phải thư viện ngoài: biểu tượng của BanViec.exe và Cai-Ban-Viec.exe (B24, FR-042), dựng từ token màu của `van-phong/src/css/dna.css` bằng `python cong-cu/bieu-tuong.py` (`--check` so với tệp đang có). Đổi token màu thì dựng lại.
