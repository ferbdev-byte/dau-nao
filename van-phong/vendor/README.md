# Thư viện viết sẵn

Trang điều hành (cũng là trang của Bàn Việc) dùng bốn thư viện, đặt sẵn ở đây để trang chạy không cần mạng. Trang gọi chúng theo tên (`three.min.js`...); máy chủ (`thienkhu/may_chu/web.py`) và Bàn Việc (`tram/giao_dien.py`, đóng gói bằng `tram/dong_goi.py`) chỉ đường tới thư mục này. Không sửa các file này; muốn đổi bản thì thay cả file và ghi lại ở bảng dưới.

| File | Thư viện | Bản | Giấy phép | Nguồn |
|---|---|---|---|---|
| `three.min.js` | three.js | r128 | MIT (Three.js Authors) | https://github.com/mrdoob/three.js |
| `OrbitControls.js` | OrbitControls, phần `examples/js` của three.js | r128 | MIT (Three.js Authors) | https://github.com/mrdoob/three.js |
| `gsap.min.js` | GSAP | 3.15.1 | GreenSock Standard License, miễn phí | https://gsap.com/standard-license |
| `lenis.min.js` | Lenis (cuộn mượt) | 1.3.27 | MIT (darkroom.engineering) | https://github.com/darkroomengineering/lenis |

GSAP và Lenis thiếu thì trang vẫn chạy, chỉ mất chuyển động và cuộn mượt. three.js và OrbitControls thì trang cần.
