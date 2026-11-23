Đã gọi skill /speckit-clarify bằng công cụ Skill cho specs/001-ocr-nho-sao-luu/spec.md: hỏi 5 câu, tự trả lời 4 câu có căn cứ (tệp:dòng), để 1 câu CHỜ ANH CƯỜNG QUYẾT, ghi cả 5 vào mục Clarifications và sửa các mục liên quan của spec. Tìm ra ba chỗ spec chưa đúng hoặc còn thiếu: sổ mục lục giữ SHA-1 còn tên tệp nhớ là SHA-256 nên không nối thẳng được; quy tắc repo còn đòi mẫu trong tests/test_sao_luu_that.py và diễn tập phục hồi mà spec chưa ghi; bảng phân loại chưa có dòng nào cho thư mục nhớ. Không câu nào chặn /speckit-plan; còn câu 5 chờ anh Cường (đã ghi SO-BUOC.md, spec giữ mặc định FR-007), và FR-011 cùng chỗ đặt "chỗ không chép" thì plan phải chọn và ghi rõ.

== 1. Câu hỏi: 5 đã hỏi, 4 tự trả lời, 1 chờ anh Cường ==

1. Ổ ngoài có mang chữ OCR của tài liệu kho mật không? → KHÔNG, một luật cho cả hai nơi nhận, ngang mức khong_vao_anh. Căn cứ: đề bài dòng 20; van-phong/thienkhu/may_chu/sao_luu.py:103-107; van-phong/thienkhu/phong/thu_kho.py:941-943; docs/PHUC-HOI-HOST.md:38. Phương án ngược lại chỉ ghi nhận ở mục Ngoài phạm vi.

2. Mã băm sổ mục lục giữ có dùng thẳng để biết tệp nhớ thuộc tài liệu nào không? → KHÔNG. Sổ mục lục giữ SHA-1 (van-phong/thienkhu/tai_lieu.py:321-330), tên tệp nhớ là SHA-256 (van-phong/thienkhu/ocr.py:124-130). Chỉ sổ phiên bản Drive có sẵn SHA-256 (van-phong/thienkhu/phien_ban.py:13-17, 165-170). Mối nối phải lập bằng cách tính SHA-256 theo đường dẫn sổ biết hoặc ghi lúc đọc; plan chọn. Spec cũ ghi sai điểm này ở Key Entities, đã sửa.

3. Tài liệu vừa chuyển vào kho mật hay đổi sang tên giống bí mật mà sổ chưa quét lại: lượt chép ngay lúc đó có buộc chặn được không? → KHÔNG BUỘC. Tính theo điều máy chủ đã ghi trong sổ mục lục và sổ phiên bản Drive lúc bước trước lượt chép chạy (ngang bản chụp sổ mục lục); sổ đã quét lại thì lượt kế tiếp phải chặn. Tệp nhớ không gắn được với tài liệu nào thì coi như không được chép, ở mọi lượt chép. Căn cứ: đề bài dòng 20; may_chu/sao_luu.py:110-114; tai_lieu.py:238; may_chu/tai_lieu.py:282-283; tai_lieu.py:95, 361-364, 650-653; phong/thu_kho.py:6, 956. Câu này gỡ chỗ lệch giữa FR-009 ("mà máy chủ biết") và kịch bản 6 của User Story 2.

4. Mẫu trong tests/test_sao_luu_that.py và diễn tập cong-cu/dien-tap-phuc-hoi.py có bắt buộc không khi máy này không có rclone? → CÓ, theo quy tắc repo; máy không có rclone thì không cài, ghi CHƯA XÁC MINH và nêu là điều kiện còn thiếu trước khi gộp. Căn cứ: CLAUDE.md mục Sao lưu; tests/test_sao_luu_that.py:42, 70; cong-cu/dien-tap-phuc-hoi.py:525-527; tôi đo trên máy này 23/11 17:33: không có rclone ở PATH, C:/rclone, WinGet. Thành FR-028 và SC-009.

5. Chữ nhớ OCR của tài liệu thường có buộc phải tiếp tục nằm trong bản sao lưu không, hay cả thư mục nhớ xếp vào loại "dựng lại được: không chép"? → CHỜ ANH CƯỜNG QUYẾT, tôi không tự trả lời (đổi dữ liệu đi theo bản sao lưu). Căn cứ để hỏi: đề bài dòng 15; docs/PHUC-HOI-HOST.md:18-55 (bảng chưa có dòng cho thư mục nhớ); CLAUDE.md mục Sao lưu. Đã ghi vào SO-BUOC.md mục "Chờ anh Cường quyết / duyệt", dòng 68-72, mã việc B7. Trong spec: Deferred, mặc định giữ FR-007.

== 2. Mục của spec đã chạm ==

- Thêm "## Clarifications" / "### Session 2026-11-23": 5 dòng Q/A (đã đếm lại: 5).
- User Story 2: bảng (dòng kho mật), kịch bản 1 và 6.
- Edge Cases: "Tài liệu đổi chỗ hay đổi tên sau khi đã đọc", "Chữ đọc qua bản chép mang tên mã băm", "Máy không có công cụ chép".
- Functional Requirements: sửa FR-006, FR-007, FR-009, FR-012, FR-022, FR-023, FR-025; thêm FR-028.
- Key Entities: "Chữ nhớ OCR", "Sổ mục lục" (viết lại), thêm "Sổ phiên bản Drive".
- Success Criteria: sửa SC-002; thêm SC-009.
- Assumptions: mục ổ ngoài và kho mật, mục môi trường phát triển.
- "Ngoài phạm vi: chỉ ghi nhận": thêm 3 mục (khoảng hở một nhịp quét; ổ ngoài mang theo chữ kho mật; bỏ cả thư mục nhớ khỏi sao lưu).
- checklists/requirements.md: rà lại 16 ô, không ô nào đổi trạng thái (16/16 → 16/16), không sửa tệp.
- Không có .specify/extensions.yml nên không có hook nào để chạy.

== 3. Bảng coverage ==

| Nhóm | Trạng thái |
|---|---|
| Mục tiêu và tiêu chí thành công | Resolved (câu 1) |
| Ngoài phạm vi | Clear (thêm 3 mục ghi nhận) |
| Vai người dùng | Clear |
| Thực thể, quan hệ | Resolved (câu 2) |
| Định danh, tính duy nhất | Resolved (câu 2) |
| Vòng đời, chuyển trạng thái | Resolved (câu 3) |
| Khối lượng dữ liệu | Outstanding, ảnh hưởng thấp: chưa nêu số tệp nhớ hay giới hạn thời gian của bước trước lượt chép |
| Luồng chính, giao diện | Clear (không đổi giao diện) |
| Trạng thái lỗi, rỗng | Deferred: FR-011 (xem mục 5) |
| Ngôn ngữ | Clear |
| Hiệu năng, quy mô | Outstanding, ảnh hưởng thấp |
| Độ tin cậy | Deferred: FR-011, plan chọn cách làm |
| Quan sát được | Outstanding, ảnh hưởng thấp: FR-011 chưa nói thông báo lỗi chứa gì |
| Bảo mật, riêng tư | Resolved (câu 1, 3); câu 5 Deferred chờ anh Cường |
| Tuân thủ quy tắc repo | Resolved (câu 4) |
| Phụ thuộc bên ngoài | Clear |
| Trường hợp biên, lỗi | Resolved (câu 3) |
| Ràng buộc kỹ thuật | Clear (FR-016 đến FR-021) |
| Đánh đổi, phương án bị loại | Deferred: câu 5 chờ anh Cường |
| Thuật ngữ | Clear |
| Dấu hiệu hoàn thành | Resolved (câu 4: FR-028, SC-009) |
| Chỗ còn treo | Resolved ("chờ clarify xác nhận", "nếu hợp" đã gỡ); Outstanding thấp: FR-013 "ưu tiên giữ lại thay vì xoá" chưa nói khi nào được xoá |

== 4. Có câu nào chặn việc lập plan không: KHÔNG ==

Bốn câu đã có trả lời kèm căn cứ. Câu 5 chờ anh Cường nhưng spec có mặc định không cần duyệt (FR-007: không bớt gì của tài liệu thường). Rủi ro cần biết: nếu sau này anh chọn "bỏ cả thư mục nhớ khỏi sao lưu" thì phần phân loại từng tệp nhớ làm theo mặc định thành thừa.

== 5. Điều điều phối và worker spec cần biết ==

- Tôi có thêm ba ý vượt quá việc chép câu trả lời, đều suy từ "ngang mức khong_vao_anh"; worker spec xem lại khi lập plan: (a) Key Entities, Sổ mục lục: mối nối nào ghi ra đĩa mà nhắc tới đường dẫn hay tên tài liệu loại không được chép thì cũng nằm ở chỗ không nơi nhận nào chép (căn cứ tai_lieu.py:232-253); (b) FR-009: chữ nhớ chỉ ở lại phần được chép khi máy chủ biết ít nhất một tài liệu cùng nội dung và mọi tài liệu như vậy đều được chép; (c) FR-007: nêu hai ngoại lệ FR-008 và FR-012 để khỏi mâu thuẫn.
- Chưa hỏi vì là cách làm, plan phải chọn và ghi rõ: (1) FR-011, khi bước trước lượt chép hỏng thì lượt chép có chạy tiếp cho dữ liệu khác không; mã hiện tại chạy tiếp (phong/thu_kho.py:941-946) và có sẵn kiểu bỏ riêng thứ không được chép rồi báo (thu_kho.py:948-955, 978-983). (2) Chỗ đặt "chỗ không chép": trong _DAU-NAO thì chế độ Hỏi hệ thống đọc được trừ Cho-xoa và Nhat-ky/muc-luc* (may_chu/nen.py:173-178), nên FR-010 cùng FR-016 thu hẹp lựa chọn. (3) Mã sản phẩm không có bộ so luật lọc rclone bằng Python; tests/test_khoi_phuc.py:146-149 chỉ có bản so mẫu tối giản (không xét thứ tự luật, không bỏ hoa thường), nên bài kiểm chứng minh của FR-001 cần một bộ so đúng thứ tự luật.
- Ba mục "Ngoài phạm vi" có sẵn của spec ghi là sẽ đưa vào "Chờ anh quyết" (bản chép tên mã băm của tài liệu Drive tên giống bí mật; ai đọc được chữ nhớ; dọn bản đã lên nơi nhận) hiện CHƯA có trong SO-BUOC.md. Tôi chỉ thêm đúng câu 5; phần còn lại để điều phối gom.
- Nhánh de-xuat/toan-ven-tich-hop không chạm 6 tệp: tests/test_sao_luu_that.py, docs/PHUC-HOI-HOST.md, may_chu/sao_luu.py, ocr.py, tai_lieu.py, may_chu/tai_lieu.py (git diff --stat so với origin/main: rỗng).
- Lượt này tôi không chạy kiểm thử hay build (ngoài việc được giao). Trạng thái máy Host: CHƯA XÁC MINH.

== 6. Model, phiên, git ==

- Model theo lời nhắc hệ thống: Claude Fable 5.2 (claude-fable-5-2). Dòng lệnh tiến trình cha: claude.exe --effort=xhigh --model=claude-fable-5-2.
- ORCA_AGENT_SESSION_ID = f71733e0-75ba-4691-9aff-eca07ac2330a.
- git status --short của bản clone chính (chạy lại sau lần sửa cuối): rỗng. Nhánh main, HEAD = origin/main = 792ab5e. Không đổi nhánh, không commit, không sửa mã.
- Tệp đã sửa: specs/001-ocr-nho-sao-luu/spec.md (git bỏ qua); C:/Users/CUONG/Orca-BaoLong/SO-BUOC.md (chỉ thêm dòng 68-72, không sửa dòng nào của người khác).
