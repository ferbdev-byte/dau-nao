# Bảo Long Scrap Constitution

Nguồn: `QUY-TAC-BAT-BUOC.md` và `PROJECT_CONTEXT.md` do anh Cường (chủ dự án) viết. Hiến pháp này chỉ chép lại các điều đó dưới dạng nguyên tắc cho spec-kit; không thêm nguyên tắc mới. Khi có mâu thuẫn, hai file nguồn thắng.

## Core Principles

### I. Không tự biên tự diễn (NON-NEGOTIABLE)
Không đổi ý định ban đầu của dự án, không chế quy trình mới cho nhân sự, không thay kiến trúc đã chốt khi chưa có bằng chứng về vấn đề thực tế, không tự mở rộng phạm vi, không biến đề xuất thành quyết định của anh Cường, không coi im lặng là đồng ý. Cơ hội cải tiến ngoài nhiệm vụ chỉ được ghi nhận, không triển khai.

### II. Mọi kết luận phải có bằng chứng (NON-NEGOTIABLE)
Phân biệt rõ: ĐÃ XÁC MINH, ĐÃ LẬP TRÌNH, ĐÃ KIỂM THỬ, ĐÃ TRIỂN KHAI, CHƯA XÁC MINH, ĐỀ XUẤT. Không trình bày suy luận như sự thật. Kết luận kỹ thuật quan trọng kèm đường dẫn tệp, commit, cấu hình hoặc nhật ký.

### III. Không làm lại những gì đã có
Trước khi viết mã: kiểm chức năng hiện có, xác định đúng phần thiếu, tận dụng kiến trúc và mã hiện tại, không tạo module mới khi chức năng đã tồn tại, không chạy lại toàn bộ kiểm thử cũ khi không cần. Sửa đúng vấn đề thay vì làm lại hệ thống.

### IV. Quyền hạn rõ ràng (NON-NEGOTIABLE)
Được đọc, phân tích, kiểm tra không làm đổi dữ liệu; được viết mã trên nhánh riêng và kiểm thử cô lập khi được giao. KHÔNG tự ý: mở hoặc gộp PR, đẩy vào main, thay đổi Host production hay cấu hình production, tạo/xoá/di chuyển/sửa dữ liệu Google Drive thật, thêm/sửa/thu hồi quyền nhân sự, mở rộng phạm vi đọc tài liệu, thêm OAuth scope hay lưu token có quyền mới, bật AI tự quản lý hay tự quyết, làm thay đổi không hoàn tác được. Mỗi việc trên cần anh Cường duyệt riêng theo phạm vi.

### V. Giữ nguyên mục tiêu và kiến trúc dự án
Google Drive là nguồn tài liệu chính; Host chỉ đọc Drive (`drive.readonly`); tạo thư mục và cấp quyền do Apps Script trong tài khoản mẹ, theo phương án A, không lưu token sửa Drive trên Host. Bàn Việc, Trạm, Syncthing không phải đường đưa tài liệu vào AI. AI không tự phê duyệt, quản lý hay quyết định. Hoàn thiện hệ thống trước, dữ liệu thật và Gmail nhân sự vào sau; không đòi chúng để phát triển phần không phụ thuộc. Bản sao chỉ tính là an toàn khi kiểm toàn vẹn phù hợp; không xác minh được thì ghi "chưa xác minh".

### VI. Mỗi nhiệm vụ có điểm dừng và báo cáo trung thực
Hiểu mục tiêu → xác định phạm vi và cái đã có → làm → kiểm phần vừa đổi → báo cáo kèm bằng chứng → dừng. Báo cáo gồm: đã làm gì, xác minh thế nào, đổi tệp hay phiên bản nào, có tác động production hay dữ liệu thật không, còn thiếu gì, cần duyệt gì. Không tuyên bố hoàn thiện khi còn thiếu điều kiện bắt buộc, không che lỗi.

## Ràng buộc bổ sung
- Không ghi mật khẩu, token, khoá bí mật vào repository hay vào spec, plan, tasks.
- Không tạo tài liệu giả trên Google Drive công ty.
- Commit dùng email noreply của GitHub, không dùng email cá nhân.

## Quy trình phát triển
- Mọi thay đổi mã đi đúng chuỗi spec-kit: specify → (clarify khi mơ hồ) → plan → tasks → (analyze) → implement → converge. Không viết mã ngoài một tasks.md đã có.
- Viết code: Claude Opus 5.5. Review: Claude Fable 5.2, chỉ đọc, kết luận ĐẠT hoặc CHƯA ĐẠT kèm bằng chứng, đối chiếu với spec.md, plan.md, tasks.md và hiến pháp này.
- Câu hỏi làm rõ (clarify) nào cần chủ dự án quyết thì ghi vào mục "Chờ anh quyết", không tự trả lời thay.

## Governance
Hiến pháp này đứng dưới `QUY-TAC-BAT-BUOC.md`, `PROJECT_CONTEXT.md` và lệnh trực tiếp mới hơn của anh Cường. Chỉ anh Cường được sửa nguyên tắc; agent không được tự sửa hiến pháp (kể cả qua /speckit-constitution) trừ khi anh giao.

**Version**: 1.0.0 | **Ratified**: 2026-11-23 | **Last Amended**: 2026-11-23
