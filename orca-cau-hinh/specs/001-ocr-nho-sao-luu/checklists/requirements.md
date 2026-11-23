# Specification Quality Checklist: Chữ OCR đã nhớ không đi theo bản sao lưu khi tài liệu gốc không được chép

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-11-23
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

Kết quả rà, lượt 1 (2026-11-23, worker spec Opus 5.5): đạt 16/16 mục. Một chỗ đã sửa trong lượt: FR-009 có câu định sẵn chỗ móc vào mã ("đi cùng chỗ đang chụp sổ mục lục"), đã đổi thành "plan chọn".

Ghi chú cho từng mục, để người kiểm spec (Fable 5.2, `/speckit-clarify`, `/speckit-checklist`) xét lại:

- **No implementation details / No implementation details leak**: ĐẠT, có ghi chú.
  - Spec có nhắc đường dẫn tệp và tên hàm ở hai chỗ:
    - Mục "Bối cảnh": để làm bằng chứng cho tình trạng hiện tại, theo Quy tắc 2.
    - FR-022: phạm vi tệp do đề bài giao.
  - Spec có nhắc tên bốn hằng phạm vi chép (FR-016) và `pypdf==7.1.0` (FR-027). Đây là giới hạn anh Cường và người lập kế hoạch đặt, cần nêu đích danh để kiểm được.
  - Không yêu cầu nào định sẵn cách làm: chỗ giữ chữ, cách chuyển, chỗ móc vào lượt chép đều để plan chọn.
- **Written for non-technical stakeholders**: ĐẠT, có ghi chú. Việc vá bản chất là kỹ thuật (sao lưu, OCR). Spec viết lời thường tiếng Việt và có bảng "nơi nào nhận gì" cho anh Cường đọc được, nhưng vẫn phải dùng vài từ như OCR, mã băm.
- **No [NEEDS CLARIFICATION] markers remain**: ĐẠT, không còn dấu nào (0). Những chỗ có thể hỏi đều đã chọn mặc định và ghi trong Assumptions. Các mặc định này chỉ làm bớt dữ liệu đi ra, không thêm, nên không tự quyết thay anh Cường điều gì về phạm vi chép lên mạng:
  1. Ổ ngoài có mang chữ OCR của tài liệu kho mật không. Mặc định: không, ngang `khong_vao_anh`.
  2. Cùng nội dung ở chỗ được chép và chỗ không được chép. Mặc định: mức chặt hơn thắng.
  3. Tệp nhớ cũ không rõ nguồn. Mặc định: coi như không được chép.

  Việc thật sự cần anh Cường quyết đã tách ra mục "Ngoài phạm vi: chỉ ghi nhận" để ghi vào "Chờ anh quyết":
  - dọn bản cũ trên nơi nhận;
  - bản chép tên mã băm của tài liệu Drive tên giống bí mật;
  - ai đọc được chữ nhớ.

  Cả ba đều ngoài B7 hoặc bị CLAUDE.md cấm làm thay.
- **Success criteria technology-agnostic**: ĐẠT. Các tiêu chí viết theo kết quả đếm được: số tệp chứa chữ, số lần OCR thêm, số lệnh chạm hệ thống thật. Không nêu công cụ.
- **Scope is clearly bounded**: ĐẠT. Có FR-016 đến FR-021 (giới hạn chép đủ mục 3 đề bài), FR-015 (nhánh "chỗ hở không có thật") và mục "Ngoài phạm vi".

Items marked incomplete require spec updates before `/speckit-clarify` or `/speckit-plan`. (Không còn mục nào chưa đạt.)
