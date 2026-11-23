Đã gọi skill /speckit-checklist bằng công cụ Skill, sinh tệp mới specs/001-ocr-nho-sao-luu/checklists/bao-mat-sao-luu.md (40 mục, mọi ô để trống), rồi theo yêu cầu của điều phối đánh giá từng mục đối chiếu spec.md, plan.md, các tệp thiết kế và mã origin/main 792ab5e. Kết quả: 27 đạt, 13 chưa đạt, gồm 1 CRITICAL (cổng "hỏng trên bản gốc" viết theo cả tệp kiểm thử nên nhánh FR-015 không tới được), 7 NÊN SỬA và 5 GHI NHẬN; ba điểm điều phối hỏi đều đã đo bằng git và đọc mã, không điểm nào chặn. Còn lại: worker spec sửa plan.md, quickstart.md, research.md (và vài câu trong spec.md, contracts) theo danh sách dưới; không có câu mới nào cần anh Cường quyết nên lượt này tôi không ghi gì vào SO-BUOC.md.

== 1. Tệp checklist ==

- C:/Users/CUONG/Code/dau-nao/specs/001-ocr-nho-sao-luu/checklists/bao-mat-sao-luu.md (tệp mới, CHK001 đến CHK040; 40/40 mục có tham chiếu Spec, Plan hay Gap).
- 40 mục: 27 đạt [x], 13 chưa đạt [ ]. Mỗi mục chưa đạt có ghi chú ngay dưới, kèm mức và tệp:dòng.
- Cuối tệp có mục "Kết quả đánh giá" và "Kết luận cho ba điểm điều phối hỏi".
- Không có .specify/extensions.yml nên không có hook.

== 2. CRITICAL (1) ==

CHK019. Cổng quyết định "có sửa mã sản phẩm hay không" viết theo cả tệp test_ocr_sao_luu (plan.md:179; quickstart.md:22, :27). Cùng tệp đó chứa các bài nghiệm thu US2, US3, FR-011 được ghi là "đều hỏng trên bản gốc" vì chưa có hàm mới (research.md:170). Cả tệp vì vậy không bao giờ đạt trên 792ab5e: nhánh FR-015 (spec.md:159, đề bài mục 2.4) không tới được, và riêng chữ "hỏng" không còn chứng minh chỗ hở có thật.
Đề nghị sửa (plan.md:179, quickstart.md:20-27, research.md:170): đặt các bài chứng minh US1 vào một lớp có tên riêng; cổng chỉ xét lớp đó; "hỏng" nghĩa là khẳng định thấy chữ đánh dấu trong tệp được chép của từng nơi nhận, trong khi bên đối chứng vẫn đạt; các bài nghiệm thu khác hỏng vì chưa có hàm thì không tính vào cổng.

== 3. NÊN SỬA (7) ==

- CHK006, tệp lạ trong thư mục nhớ. Spec đòi tệp nhớ không gắn được với tài liệu nào phải ra khỏi phần được chép (spec.md:153, :200); thiết kế để nguyên tệp có tên khác mẫu, chỉ đếm (research.md:117; contracts/ocr-nho.md:33, :41; data-model.md:11), số đếm không tới người điều hành (contracts/truoc-chep.md:34). Đề nghị: spec nói rõ tệp lạ có tính là tệp nhớ không; plan đưa số tệp lạ vào lời của lượt chép hoặc bỏ riêng chúng khỏi lượt.
- CHK016, FR-007 thiếu ngoại lệ thứ ba. spec.md:145 chỉ kể FR-008 và FR-012; thiết kế còn bỏ cả thư mục nhớ khi bước xếp hỏng (plan.md:78, research.md:62). Đề nghị thêm ngoại lệ FR-011 vào FR-007.
- CHK027, hậu quả của đường thất bại thì đóng. research.md:72 mới nói thử khôi phục sẽ không đạt. Chưa nói: khi đó nơi nhận bị coi là chưa thử đạt (thu_kho.py:392-399, :1117-1119, :1142), lịch sao lưu tự động bỏ nơi nhận đó (thu_kho.py:926), luồng tự chuẩn bị Drive không bật được tự động (thu_kho.py:719-721). Ngược với lý do ở research.md:69. Đề nghị: ghi hệ quả vào Edge Cases của spec và plan; lời báo ở contracts/truoc-chep.md:35 nói rõ việc cần làm; nói cách gỡ khi tệp của chỗ không chép hỏng lâu dài.
- CHK028, chưa có sổ mục lục hay thư mục nhớ. spec.md:127 đòi không báo lỗi; hợp đồng lập bảng nối trước rồi mới xếp (contracts/truoc-chep.md:31-36) và ném lỗi khi không đọc được sổ (:48), trong khi bản gốc trả lời không lỗi (may_chu/sao_luu.py:113-114). Đề nghị hợp đồng ghi thứ tự: thư mục nhớ chưa có hay trống thì bỏ qua, không lập bảng, không báo; định nghĩa riêng trường hợp chưa có sổ.
- CHK030 (nhỏ), tài liệu phục hồi. Spec đã nêu và chấp nhận việc mất chữ nhớ khi dựng lại (spec.md:209), nhưng FR-023 (spec.md:173) và nhóm F (plan.md:152) không đòi ghi điều đó vào docs/PHUC-HOI-HOST.md như dòng 38 đang ghi cho sổ mục lục. Đề nghị thêm một câu vào việc của nhóm F.
- CHK031, dòng "Ném lỗi" của hợp đồng. contracts/truoc-chep.md:15 là đường thất bại mà mở; :29 nói truoc_chep không ném lỗi nhưng chưa thành bất biến kiểm được, quickstart.md:50 chỉ kiểm chiều mở. Đề nghị thêm bất biến "mọi lỗi trong phần xếp đều cho ra danh sách bỏ có thư mục nhớ" kèm một bài kiểm.
- CHK034, công cụ diễn tập. Hàm phân loại của cong-cu/dien-tap-phuc-hoi.py:326 chỉ nhận đúng tên muc-luc.db, nên muc-luc.db-ocr sẽ là "không rõ loại" nếu xuất hiện; hợp đồng chưa nói tệp đó được tạo lúc nào (contracts/ocr-nho.md:10, :16). Diễn tập không chạy được ở máy này: CHƯA XÁC MINH. Đề nghị plan chọn và ghi rõ: chỉ tạo tệp khi có chữ kín cần ghi, hoặc đưa tệp diễn tập vào phạm vi kèm lý do.

== 4. GHI NHẬN (5) ==

CHK012 (research.md:39 gọi nhầm "/api/ask chung"; hàng rào đọc cả kho là của phiên quản lý, kế hoạch, sổ sách: quan_ly.py:466, :532; ke_hoach.py:67; so_sach.py:102; tro_ly.py:532-537). CHK014 (spec.md:154 còn chữ "ưu tiên"; plan đã rõ ở research.md:119). CHK015 (chưa nói cách so gốc kho: research.md:83-86, data-model.md:42). CHK023 (quickstart.md:48 chưa kiểm "sổ mục lục không quét", "không đồng bộ"). CHK040 (nhãn CHƯA XÁC MINH rải rác, thiếu: _DAU-NAO có bị đồng bộ trên Host không; lần thử khôi phục đầu sau triển khai).

== 5. Ba điểm điều phối hỏi ==

1. Sửa _chay_luot của thu_kho.py: TRONG phạm vi (đề bài mục 4 ghi "dự kiến; spec và plan chốt"; FR-022 cho phép khi plan nêu lý do, plan.md:169 có nêu; mục 3 chỉ cấm phần thử khôi phục). KHÔNG đụng dòng nào của phần thử khôi phục: _chay_luot ở 936-994, phần thử khôi phục từ 996. Có tác động gián tiếp tới kết quả thử khôi phục (CHK027). Xung đột với nhánh: git diff -U0 origin/main de-xuat/toan-ven-tich-hop cho 23 khúc ở các dòng gốc 24, 87, 251, 399, 522 đến 548, 588, 619, 1052, 1094 đến 1144, 1180; không khúc nào trong 620-1051, nên không chồng dòng. Chưa gộp thử được vì chưa có mã B7: CHƯA XÁC MINH bằng gộp thử.
2. muc-luc.db-ocr: KHÔNG phải đổi phạm vi chép trá hình. Bốn hằng không đổi, dữ liệu rời máy chỉ bớt đúng phần đề bài mục 2.2 giao, bảng phân loại và bộ kiểm rclone thật được cập nhật. Cần nói rõ khi báo anh Cường: luật đó vốn viết cho tệp mục lục đang mở (nen.py:142-145), nay được dùng với nghĩa rộng hơn. Chỗ khác đọc hay chép: sao lưu và kiểm toàn bộ bỏ (nen.py:147-148, thu_kho.py:323, :1084); bản chụp sổ không đọc; sổ mục lục không quét; Hỏi hệ thống bị cấm và không liệt kê (nen.py:175, :251, :272); phiên quản lý, kế hoạch, sổ sách đọc được, ngang hôm nay; Nhat-ky bị git bỏ qua (.gitignore:13); _DAU-NAO không đồng bộ theo bất biến 7, trên Host CHƯA XÁC MINH; diễn tập chưa biết tệp mới (CHK034).
3. Mất chữ OCR nhớ của tài liệu kho mật khi khôi phục host: spec nêu rõ và chấp nhận (spec.md:209 và hai mục kế tiếp); chấp nhận được theo đề bài mục 2.2; ngang việc sổ đọc lại kho mật (docs/PHUC-HOI-HOST.md:38). Thiếu: chưa đưa vào tài liệu phục hồi (CHK030). Chi phí thật trên Host: CHƯA XÁC MINH.

== 6. Việc ngoài phạm vi, điều phối cần biết ==

Nhật ký ref cục bộ ghi: refs/remotes/origin/de-xuat/toan-ven-tich-hop được "update by push" lúc 2026-11-23 17:40:47, ở 96d723e. Sổ bước và CLAUDE.local.md đang ghi nhánh này chưa push. Tôi không push và không ra mạng để kiểm; ai push, đã có PR chưa: CHƯA XÁC MINH.

== 7. Model, phiên, git ==

- Model theo lời nhắc hệ thống: Claude Fable 5.2 (claude-fable-5-2). Dòng lệnh tiến trình: claude.exe --effort=xhigh --model=claude-fable-5-2.
- ORCA_AGENT_SESSION_ID = f71733e0-75ba-4691-9aff-eca07ac2330a.
- git status --short của bản clone chính (chạy sau lần sửa cuối): rỗng. Nhánh main, HEAD 792ab5e. Không đổi nhánh, không commit, không sửa mã.
- Không sửa spec.md (vẫn 17:33:34) và plan.md (vẫn 17:54:42). Lượt này không ghi SO-BUOC.md (lần sửa cuối vẫn 17:33:33).
- Không chạy kiểm thử hay build. Trạng thái máy Host: CHƯA XÁC MINH.
