# Chỉ dẫn bắt buộc cho mọi agent (bản clone trên máy Cuong)

Trước mọi việc, đọc và BẮT BUỘC tuân thủ hai file trong thư mục này:
1. `QUY-TAC-BAT-BUOC.md`
2. `PROJECT_CONTEXT.md`
Rồi mới đến `CLAUDE.md` và `CLAUDE.local.md`.

Phân vai (anh Cường chốt): Claude Opus 5.5 viết code, Claude Fable 5.2 review. Agent khác (kể cả Codex) chỉ làm khi anh Cường giao trực tiếp, và không sửa code, không commit, không push, không mở PR nếu không được giao rõ.

SPEC-KIT BẮT BUỘC (anh Cường chốt 23/11/2026 16:49): mọi agent phải làm theo GitHub spec-kit (`specify`, các lệnh `speckit-*`) và hiến pháp `.specify/memory/constitution.md`, đúng chuỗi specify → plan → tasks → implement → converge mô tả trong `CLAUDE.local.md`. Không tự chế quy trình, không bỏ bước, không làm task ngoài tasks.md.
