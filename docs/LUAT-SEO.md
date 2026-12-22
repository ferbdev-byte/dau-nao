# Luật SEO chung

Mọi việc SEO của công ty đọc tệp này trước khi làm: lượt SEO ngày và bài blog (`seo_ngay.py`, phòng Website), lượt SEO tuần (`seo-tuan.ps1`), lượt Google Maps (B146) và worker SEO trên website. Máy chủ tự đặt tệp này lên đầu lời dặn của các lượt Claude đó.

Tệp có hai phần:

- Phần gốc là tệp này. Người sửa qua PR. Máy không tự sửa.
- Phần máy tự thêm nằm ở `Nhat-ky\luat-seo-tu-dong.md`, ngoài git. Mỗi khi Google có tin mới về tìm kiếm hay Maps, máy chủ nối thêm một mục (B181). Máy chỉ thêm, không xoá, không sửa mục cũ. Đó là tóm tắt từ trang Google, chỉ để tham khảo. Hai phần trái nhau thì theo phần gốc.

## Hồ sơ Google Maps

1. Tên hồ sơ chỉ dùng tên thật trên bảng hiệu, giấy tờ. Không thêm từ khoá, dịch vụ hay địa danh vào tên. Bài học 21/12/2026: đổi tên kèm từ khoá thì Google từ chối.
2. Máy không tự đổi tên, địa chỉ, giờ hay danh mục trên hồ sơ. Thấy lệch thì báo anh Cường.
3. Tên, địa chỉ, số điện thoại, giờ phải giống nhau trên Maps, website và Facebook.
4. Không đánh giá giả. Không đổi quà hay tiền lấy đánh giá. Không nhờ nhân viên tự đánh giá. Không báo cáo đối thủ.
5. Trả lời đánh giá thì lịch sự và đúng chuyện. Không lộ thông tin khách, không hứa giá.
6. Bài cập nhật hồ sơ không nêu giá, không hứa điều công ty không làm. Ảnh phải là ảnh thật của công ty.

## Website

1. Bài viết chỉ dựa trên chữ đã có trên site và việc công ty làm thật. Không bịa số liệu, giấy phép hay cam kết pháp lý.
2. Không nhồi từ khoá. Không làm trang khu vực chỉ khác nhau tên tỉnh. Mỗi cụm từ khoá chỉ có một trang đích.
3. Xoá trang hay đổi đường dẫn thì phải có chuyển hướng 301, sửa sitemap và liên kết trong site.
4. Không mua liên kết, không đổi liên kết, không giấu chữ.

## Khi Google tung core update

1. Theo dõi 2 tuần từ tin mới nhất của đợt đó. Máy chủ tự ghi hạn theo dõi vào sổ `Nhat-ky\chinh-sach-google.json`.
2. Trong thời gian theo dõi, không đổi lớn tiêu đề, đường dẫn hay tên hồ sơ. Sửa lỗi nhỏ thì vẫn được.
3. Ghi hạng Maps và Search mỗi ngày để so trước và sau. Hết đợt mới kết luận được hay mất.

## Nguồn chính thức máy chủ đọc mỗi ngày

- Blog Google Search Central và trang thay đổi tài liệu Google Search.
- Google Search Status Dashboard (core update, spam update).
- Hướng dẫn hồ sơ doanh nghiệp trên Google (tên, địa chỉ, danh mục).
- Chính sách nội dung người dùng Google Maps (đánh giá, nội dung bị cấm).

Địa chỉ cố định nằm trong `van-phong/thienkhu/chinh_sach.py`.
