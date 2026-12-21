# Chức năng SEO trên Host (B144)

Host dùng plugin claude-seo 3.0.0 (`%USERPROFILE%\.claude\plugins\cache\agricidaniel-claude-seo`). Bảng dưới liệt kê từng chức năng của plugin, chỗ Host dùng, và chỗ không dùng.

Có ba lượt chạy:
- **Vòng ngày** (`thienkhu/phong/website.py` → `ngay()`, máy chủ chạy mỗi sáng từ 8h): chỉ dùng luật và script của plugin, không tốn lượt Claude, trừ lượt viết bài blog đã có từ B99.
- **Kiểm nhỏ** (trong vòng ngày, B144): mỗi ngày từ thứ Ba tới Chủ nhật chạy một script luật của plugin (`seo_ngay.VIEC_NHO`). Kết quả ghi vào `Nhat-ky\seo\ngay\`.
- **Lượt tuần** (`van-phong/seo-tuan.ps1`, Task Scheduler `BLS-SEO-tuan`, thứ Hai 02:37): một lượt Claude Opus sửa repo website, mở PR, chờ Vercel build xanh rồi tự gộp.

## Bảng chức năng

| Skill / script | Làm gì | Trước B144 | Từ B144 |
|---|---|---|---|
| seo-audit, seo-technical | Chấm điểm 7 phần, crawl, robots, sitemap | Lượt tuần | Lượt tuần |
| `crawl_site.py` | Liên kết hỏng, trang lỗi | Lượt tuần | Lượt tuần, thêm kiểm nhỏ Chủ nhật |
| seo-page, `page_checks.py` | 49 mục on-page của một trang | Chưa dùng | Kiểm nhỏ thứ Ba: trang chủ và 4 trang dịch vụ |
| seo-images, `image_duplicates.py` | Ảnh trùng, ảnh nặng, alt | Chỉ alt trong crawl | Kiểm nhỏ thứ Tư, lượt tuần sửa |
| seo-cluster, `keyword_discover.py` | Gom cụm từ khoá, tìm trang tranh từ khoá (không mạng) | Chưa dùng | Lượt tuần (`keywords.json`), kiểm nhỏ thứ Năm |
| seo-drift, `drift_baseline.py`, `drift_compare.py` | Mốc tiêu đề, canonical, schema; báo khi mất | Chưa dùng | Lượt tuần đặt mốc sau khi gộp, kiểm nhỏ thứ Sáu so lại |
| seo-agentic, `agent_ux_check.py` | Trang cho trợ lý AI đọc được | Chỉ `agentic_check.py` | Thêm kiểm nhỏ thứ Bảy |
| seo-geo, llms.txt | AI search, `public/llms.txt` | Lượt tuần | Lượt tuần, có mục rà riêng |
| seo-schema | JSON-LD LocalBusiness, Service, FAQPage | Đề xuất cho chủ | Vòng ngày đưa vào hàng sửa site, lượt tuần sửa |
| Trang dịch vụ còn thiếu | Thêm trang dịch vụ theo khuôn trang khu vực | Đề xuất cho chủ | Hàng sửa site; thiếu giấy phép thật thì bỏ qua, ghi vào bản tin |
| On-page tiêu đề, mô tả | CTR thấp so với vị trí | Đề xuất cho chủ | Hàng sửa site, lượt tuần sửa |
| Trang tranh từ khoá | Hai trang cùng nhắm một cụm | Đề xuất cho chủ | Hàng sửa site: đổi góc bài, liên kết về trang đích, canonical hay gộp nội dung |
| seo-local | Tên, địa chỉ, số điện thoại giống nhau, khu vực phục vụ | Lượt tuần (điểm Local) | Lượt tuần, có mục rà riêng |
| Liên kết nội bộ | Bài blog trỏ về trang dịch vụ | Luật viết bài (B99) | Thêm mục rà ở lượt tuần |
| seo-competitor-pages, seo-sxo | Xem đối thủ trên Google | Chưa dùng | Lượt tuần: top 3 cho "thu mua phế liệu" Kiên Giang, An Giang, Rạch Giá, ghi `DOI-THU.md` |
| seo-content-brief, seo-content | Brief rồi viết trang | Chưa dùng | Lượt tuần: một brief (`BRIEF.md`) và một trang hay mục địa phương mới |
| Bài blog | Viết bài cho cụm chưa có trang đích | Vòng ngày (B99), 2 bài mỗi tuần | Giữ nguyên |
| seo-google (GSC) | Vị trí, lượt hiện, nhấp | Máy chủ kéo mỗi ngày (B98) | Giữ nguyên |

## Không dùng, và vì sao

| Skill / script | Lý do |
|---|---|
| seo-dataforseo, seo-backlinks (trả phí), seo-maps (DataForSEO), keyword_planner | Cần khoá trả tiền. Dự án không thêm dịch vụ ngoài. |
| seo-google PageSpeed, CrUX, GA4, nlp_analyze | Cần khoá Google. Chủ chưa tạo khoá; lượt tuần ghi "chưa đo". |
| seo-bing, `indexnow_submit.py` | Cần đặt khoá lên site và gửi dữ liệu ra ngoài. Chờ chủ quyết. |
| seo-posthog, Matomo | Công ty không dùng. |
| seo-ecommerce, seo-shopify | Site không bán hàng online. |
| seo-hreflang | Site chỉ có tiếng Việt. |
| seo-programmatic | Tạo hàng loạt trang theo mẫu. Trái luật không làm trang cửa ngõ. |
| seo-image-gen | Luật dự án không tạo ảnh. |
| seo-publish | Bài blog đã đi qua cổng ghi riêng (B97). |
| `parasite_risk.py` | Site không có mục cho bên thứ ba đăng bài. |
| `keyword_discover.py --autocomplete` | Gọi Google autocomplete. Chỉ dùng chế độ không mạng. |

## Việc nào máy tự làm, việc nào chờ chủ

Chủ dặn 21/12: SEO tự làm hết, không còn bước chờ duyệt.
- Máy tự sửa và tự gộp ở lượt tuần: schema, tiêu đề, mô tả, trang tranh từ khoá (đổi góc bài, liên kết, gộp nội dung), bổ sung nội dung, trang dịch vụ mới.
- Xoá trang, ẩn trang, đổi URL, gộp trang: máy tự làm, nhưng bắt buộc 301 về trang đúng, cập nhật sitemap và liên kết nội bộ, không để 404.
- Thiếu thông tin thật về giá, số liệu, giấy phép, cam kết pháp lý: bỏ qua mục đó, ghi vào `bo_qua`, lên bản tin tuần mục "Bỏ qua vì thiếu thông tin thật".
- Việc cần người thật (xác minh Google Business, xin đánh giá khách, chụp ảnh thật, khoá API): chỉ liệt kê trong bản tin tuần gửi bàn Cuong.
- Không bao giờ làm: mua link, chữ ẩn, trang cửa ngõ, đánh giá giả, schema Review không có đánh giá thật, chép chữ hay giá của đối thủ.

## Luật chung và chính sách Google (B181)

- Mọi lượt SEO đọc `docs/LUAT-SEO.md` trước khi làm. Lượt blog và lượt Maps do máy chủ tự ghép, lượt tuần do `seo-tuan.ps1` ghép.
- Mỗi ngày 06:00 máy chủ đọc nguồn chính thức của Google. Có tin mới thì báo bàn Cường và nối mục vào `Nhat-ky\luat-seo-tu-dong.md`.

## Tệp

- `Nhat-ky\chinh-sach-google.json`: sổ chính sách Google: `{luc, loi, moc: [nguồn đã có mốc], da: {mã băm: giờ thấy}, trang: {gbp, maps-ugc: {bam, chu, luc}}, muc: [{nguon, tieu, link, ngay, tom, core}], theo_doi: [{dot, ten, tu, den}]}`.
- `Nhat-ky\luat-seo-tu-dong.md`: phần luật SEO máy tự thêm, chỉ nối thêm.
- `Nhat-ky\seo\hang-sua.json`: hàng sửa site, vòng ngày ghi mỗi ngày: `{luc, viec: [{ma, loai, trang, cum, ngay, viec}]}`.
- `Nhat-ky\seo\ngay\<ngày>-<script>[-n].json`: kết quả kiểm nhỏ.
- `Nhat-ky\seo\tom-tat.jsonl`: mỗi lượt tuần một dòng; từ B144 thêm `hang_sua_xong`, `doi_thu`, `trang_moi`, `bo_qua`.
- `Nhat-ky\seo\<ngày>\audit\`: `FULL-AUDIT-REPORT.md`, `DOI-THU.md`, `BRIEF.md`, `raw\`.
- `_hop-thu\seo-tuan\seo-tuan-<ngày>.md` trong bàn nhận cảnh báo SEO (khoá `canh_bao_seo_ban`, mặc định bàn Cuong; B143): bản tin tuần, máy chủ viết bằng luật từ dòng cuối `tom-tat.jsonl`.
