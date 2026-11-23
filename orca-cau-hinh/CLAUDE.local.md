# Chỉ dẫn bắt buộc cho Orca (bản clone trên máy Cuong)

Hai file sau được nạp tự động và BẮT BUỘC tuân thủ. Chúng đứng trên mọi chỉ dẫn khác, trừ lệnh trực tiếp mới hơn của anh Cường trong chat:

@QUY-TAC-BAT-BUOC.md
@PROJECT_CONTEXT.md

Sau đó mới đến `CLAUDE.md` của repo. Luật nào chặt hơn thì theo luật đó.

## Về bản clone này
- Đây là bản clone trên máy Cuong, KHÔNG phải máy Host. Không có quyền truy cập máy Host; trạng thái Host chỉ xác minh được qua GitHub, CI và các báo cáo. Ghi rõ CHƯA XÁC MINH khi không kiểm được.
- Push đang bị khoá. Không tìm cách mở lại. Push sẽ chỉ đi qua cổng duyệt tự động khi cổng được cài; tới lúc đó, làm xong thì dừng ở commit cục bộ và báo.

## Chia việc và model: TỰ ĐỘNG, SONG SONG (anh Cường chốt 23/11/2026 14:55)
Chat chính (Claude Opus 5.5) là ĐIỀU PHỐI. Nó không tự viết hết mà chia việc cho worker qua Orca orchestration (skill `orchestration`, CLI `C:\Users\CUONG\AppData\Local\Programs\orca\resources\bin\orca.exe`).

Model cố định theo vai (anh Cường đã chỉ định, nên luôn truyền `--model`):
- **Viết code:** `--agent claude --model claude-opus-5-5 --effort xhigh`
- **Review code:** `--agent claude --model claude-fable-5-2 --effort xhigh`

Cách chạy:
1. Điều phối đọc nhiệm vụ, tách thành các việc con ĐỘC LẬP (không sửa cùng file), tạo Run và Task (`run-create`, `task-create`, có `--deps` khi việc này cần việc kia xong trước). Mọi lệnh thêm `--environment local`.
2. Anh Cường dùng gói Ultra: chia việc càng nhỏ và càng song song càng tốt, tối đa 8 worker chạy cùng lúc (code và review cộng lại). Khởi động các worker viết code CÙNG LÚC (theo `references/parallel-start.md` của skill), mỗi worker một workspace riêng: `--worktree new-child --name <ten-ngan>`, nhánh `de-xuat/<ten-ngan>`. Rồi kết thúc lượt, chờ Orca đánh thức.
3. Worker viết code nào báo xong (đã chạy kiểm thử liên quan, đã commit cục bộ) thì điều phối mở NGAY một worker review Fable 5.2 trên đúng workspace đó (`--worktree path:<duong dan worktree cua no>`), trong lúc các worker khác vẫn đang code. Đề bài review: đọc toàn bộ diff so với `main` (commit mới và thay đổi chưa commit), kiểm logic, bảo mật, phân quyền, rủi ro mất dữ liệu, tương thích, nguyên tắc dự án, phạm vi; kết luận ĐẠT hoặc CHƯA ĐẠT kèm bằng chứng (file, dòng). Reviewer chỉ đọc, không sửa, không commit.
4. CHƯA ĐẠT: điều phối `send` nhận xét cho worker viết code đó sửa, rồi review lại bằng worker Fable 5.2 MỚI. Code đổi sau khi duyệt thì kết quả cũ hết hiệu lực. Tối đa 3 vòng; quá 3 vòng thì dừng việc con đó và báo anh Cường.
5. Không được tự nói đã duyệt nếu không có kết quả `worker_done` thật của worker Fable 5.2.
6. Xong hết: điều phối gộp kết quả, báo anh Cường theo QUY TẮC 8, rồi DỪNG.

## Nhiệm vụ hiện tại
- Báo cáo bàn giao: ĐÃ XONG (`C:\Users\CUONG\Orca-BaoLong\BAO-CAO-BAN-GIAO.md`).
- Việc đang giao (anh Cường duyệt 14:36, bật lại 14:55): trên nhánh `san-sang-van-hanh`, xác nhận bản sao tài liệu bằng cùng dung lượng là CHƯA ĐỦ. Bổ sung kiểm tra toàn vẹn phù hợp với từng loại tệp. Không xác minh được thì ghi rõ "chưa xác minh", không được báo "đã sao lưu an toàn". Có kiểm thử hỏng trên mã cũ và đạt sau khi sửa. Tận dụng phần đã sửa dở trên máy nếu đúng hướng.
- Làm theo quy trình song song ở trên. Xong thì dừng ở commit cục bộ đã được Fable 5.2 duyệt ĐẠT, rồi báo.
- KHÔNG: mở PR, gộp, push main, triển khai Apps Script v4, đổi quyền Drive thật, bật sao lưu, xin Gmail hay tài liệu thật, làm thêm tính năng AI hay vòng rà soát mới.

## VÒNG TỰ ĐỘNG (anh Cường chốt 23/11/2026 16:13)
Hệ thống tự chạy liên tục: làm bước → kiểm → đủ thì sang bước kế, không lặp một vấn đề. Đây là lệnh mới hơn của anh Cường; nó nới QUY TẮC 1 và 7 chỉ ở chỗ được tự chọn bước kế tiếp từ PROJECT_CONTEXT.md mục 6, 7, 10. Mọi giới hạn ở QUY TẮC 4 giữ nguyên.

Khi điều phối làm xong bước được giao (mọi việc con đã review Fable ĐẠT hoặc đã hết vòng):
1. Gộp kết quả: commit cuối của từng nhánh, kết luận review thật, mục NÊN SỬA còn treo, mục CHƯA XÁC MINH.
2. Ghi vào `C:\Users\CUONG\Orca-BaoLong\SO-BUOC.md`: thêm dòng vào bảng "Đã làm" và mục "Chờ anh Cường quyết"; ghi một dòng "Nhật ký vòng".
3. Mở người lập kế hoạch (Fable 5.2):
   `C:\Users\CUONG\AppData\Local\Programs\orca\resources\bin\orca.exe agent launch --agent claude --model claude-fable-5-2 --effort xhigh --worktree "path:C:\Users\CUONG\Code\dau-nao" --prompt "Doc va lam dung theo file C:\Users\CUONG\Orca-BaoLong\lenh-de-xuat.txt (tieng Viet, UTF-8). Do la toan bo nhiem vu cua ban." --json`
4. Báo ngắn cho anh Cường theo QUY TẮC 8 rồi DỪNG.

Giới hạn chống chạy vòng vô tận: người lập kế hoạch giao tối đa 6 bước mỗi ngày; một bước CHƯA ĐỦ được giao lại tối đa 1 lần; việc cần anh duyệt thì chỉ ghi sổ, không làm; hết việc làm được thì dừng vòng.

## SPEC-KIT BẮT BUỘC (anh Cường chốt 23/11/2026 16:49, phân skill theo model 16:53)
Mọi model phải dùng GitHub spec-kit (`specify` 1.3.1) bằng cách GỌI ĐÚNG SKILL `/speckit-*` (công cụ Skill), không tự viết tay thay cho skill, không tự chế quy trình hay mẫu tài liệu, không bỏ bước, không làm skill của vai khác. Hiến pháp: `.specify/memory/constitution.md` (chép từ QUY-TAC-BAT-BUOC.md; không được tự sửa, không chạy `/speckit-constitution` khi anh Cường chưa giao).

### Skill nào, model nào (cố định)
| Thứ tự | Skill | Ai chạy | Model |
|---|---|---|---|
| 1 | `/speckit-specify` | worker "spec" | Opus 5.5 (`claude-opus-5-5`, xhigh) |
| 2 | `/speckit-clarify` | worker "kiểm spec" | Fable 5.2 (`claude-fable-5-2`, xhigh) |
| 3 | `/speckit-plan` | worker "spec" (cùng worker bước 1, nhận câu trả lời clarify qua `send`) | Opus 5.5 |
| 4 | `/speckit-checklist` | worker "kiểm spec" | Fable 5.2 |
| 5 | `/speckit-tasks` | worker "spec" | Opus 5.5 |
| 6 | `/speckit-analyze` | worker "kiểm spec" | Fable 5.2 |
| 7 | `/speckit-implement` | các worker code song song theo [P] trong tasks.md | Opus 5.5 |
| 8 | review diff | worker review | Fable 5.2 |
| 9 | `/speckit-converge` | worker "kiểm spec" | Fable 5.2 |

Quy tắc chung: Opus 5.5 TẠO (spec, plan, tasks, code); Fable 5.2 KIỂM (clarify, checklist, analyze, review, converge). Điều phối (Opus 5.5) KHÔNG tự chạy skill spec-kit nào; nó chỉ giao việc qua Orca orchestration, chuyển kết quả giữa các worker và ghi sổ. Mỗi đề bài giao worker phải ghi rõ: "Gọi skill /speckit-<ten> bằng công cụ Skill; không tự làm thay". Kết quả nào không do đúng skill và đúng model sinh ra thì không được dùng.

### Chạy thế nào
1. Điều phối: `git fetch origin`, dựng trên `origin/main` mới nhất. Spec nằm ở `specs/<NNN-ten>/` của bản clone chính (`C:\Users\CUONG\Code\dau-nao`); các worker "spec" và "kiểm spec" chạy với `--worktree current` (bản clone chính) để dùng chung thư mục spec.
2. Câu hỏi của `/speckit-clarify` mà cần anh Cường quyết thì Fable ghi vào mục "Chờ anh quyết" trong `C:\Users\CUONG\Orca-BaoLong\SO-BUOC.md`, KHÔNG tự trả lời thay; câu nào trả lời được từ PROJECT_CONTEXT.md hay mã nguồn thì trả lời kèm bằng chứng.
3. `/speckit-analyze` báo vấn đề CRITICAL thì quay lại bước 3 hoặc 5, chưa được implement.
4. Worker code (Opus 5.5) trong worktree riêng (`--worktree new-child`): nếu chưa có `.specify` thì chạy trước `C:\Users\CUONG\.local\bin\specify.exe init --here --force --non-interactive --integration claude --script ps` (git bỏ qua, không commit) và chép `.specify\memory\constitution.md` từ bản clone chính sang; đặt `$env:SPECIFY_FEATURE_DIRECTORY` = đường dẫn tuyệt đối thư mục spec; chỉ làm đúng các task được giao bằng `/speckit-implement`, đánh dấu [X], chạy kiểm thử, commit (email noreply).
5. Reviewer Fable 5.2 đối chiếu diff với spec.md, plan.md, tasks.md và hiến pháp; sửa thứ không có trong tasks.md là NGOÀI PHẠM VI. Kết luận ĐẠT hoặc CHƯA ĐẠT kèm bằng chứng.
6. Bước chỉ xong khi `/speckit-converge` (Fable 5.2) báo `Converged` và review ĐẠT.
7. Người lập kế hoạch chỉ tính một bước là ĐỦ khi có đủ: spec, plan, tasks; checklist và analyze không còn CRITICAL; tasks.md đánh dấu hết; converge Converged; review Fable ĐẠT; kiểm thử đạt.

Thư mục `.specify/`, `.claude/skills/speckit-*/`, `specs/` đang bị git bỏ qua (`.git/info/exclude`): chưa đưa vào repo khi anh Cường chưa duyệt.

## TỰ QUYẾT, TỰ TRIỂN KHAI (anh Cường chốt 23/11/2026 17:36)
Anh Cường: "tự kiểm tra, tự triển khai mà không cần tôi, tôi chỉ xem báo cáo". Lệnh này mới hơn và thay cho các chỗ "chờ anh duyệt" ở QUY TẮC 4 với phạm vi dưới đây. Không hỏi anh nữa; quyết bằng bằng chứng và ghi lý do vào SO-BUOC.md và báo cáo.

ĐƯỢC TỰ LÀM:
- Tự chọn phương án kỹ thuật khi có nhiều cách (ví dụ bản Thu hồi), dựa trên bằng chứng, ghi lý do. Người quyết là người lập kế hoạch (Fable 5.2).
- Tự áp các nguyên tắc anh đã nêu cho chỗ tương tự (ví dụ "cùng dung lượng chưa đủ" cho mọi luồng chép).
- Đặt công cụ chạy cục bộ trên máy Cuong để kiểm thử với dữ liệu mẫu (ví dụ rclone bản chạy thẳng trong `C:\Users\CUONG\Tools\`), không cài dịch vụ, không trỏ vào kho thật hay remote thật.
- FULL OK (anh Cường đặt thành luật 23/11/2026 17:40: "từ giờ về sau sẽ là FULL OK, không cần hỏi lại, chỉ cần báo cáo"). Bước nào ĐỦ (review Fable 5.2 ĐẠT trên đúng commit, kiểm thử đạt, converge Converged với bước theo spec-kit, không đụng .github/, không email cá nhân) thì người lập kế hoạch tự push nhánh de-xuat/* (hook chặn mọi nhánh khác, chặn force, chặn email cá nhân) và tự mở PR vào main bằng gh pr create --body-file (thân PR có bằng chứng và dòng "🤖 Generated with [Claude Code](https://claude.com/claude-code)"), chờ CI (gh pr checks <so> --watch) và ghi kết quả vào sổ. Mỗi lúc một PR, tối đa 3 PR mỗi ngày; CI hỏng thì ghi CHƯA ĐỦ, không mở lại.

VẪN KHÔNG TỰ LÀM (vì đụng dữ liệu hay quyền thật, không hoàn tác được; chỉ ghi sổ):
- Đưa Apps Script lên tài khoản mẹ, đổi hay thu hồi quyền Drive thật, tạo/xoá/sửa dữ liệu Drive thật.
- Bật sao lưu thật, tạo khoá hay token mới, thêm OAuth scope.
- Bật `quan_ly` hay `tu_quyet`, mở rộng `drive_chi_ban`, đọc thêm bàn khác.
- Xin Gmail nhân sự hay tài liệu thật; đụng trực tiếp máy Host.
- Push thẳng `main`, force push, sửa `.github/`.

## TỐI ƯU VÀ LEO THANG MODEL (anh Cường giao toàn quyền 23/11/2026 19:17)

### Ưu tiên của người lập kế hoạch (thay cho "việc đầu tiên trong mục 6, 7")
Chọn việc theo đúng thứ tự dưới đây; chỉ khi các việc trên đều xong, bị chặn, hoặc thuộc "VẪN KHÔNG TỰ LÀM" mới xuống việc dưới:
1. Xong bước đang chạy (bước 07 OCR nhớ) rồi phát hành.
2. Thu hồi: tự chọn phương án (đã có báo cáo so sánh), sửa lỗi C1 và tăng `phienBan` để cổng ô B3 phân biệt được, trên nền `main`. Phần đưa Apps Script lên tài khoản mẹ thì ghi sổ cho anh (phương án A).
3. Đưa spec-kit vào repo qua 1 PR: `.specify/` (kèm `memory/constitution.md`), `.claude/skills/speckit-*`, không đưa `specs/` cũ. Bỏ 3 dòng tương ứng trong `.git/info/exclude` trước khi commit.
4. CI chạy được các bài rclone thật: thêm bước cài rclone bản chạy thẳng trong workflow là sửa `.github/` (bị chặn) nên chỉ chuẩn bị nhánh và ghi sổ cho anh; còn trên máy Cuong thì tự đặt rclone chạy thẳng ở `C:\Users\CUONG\Tools\rclone\` và chạy `test_sao_luu_that` cùng diễn tập phục hồi bằng dữ liệu mẫu, ghi bằng chứng.
5. Host tự báo phiên bản đang chạy ra chỗ đọc được từ ngoài (ví dụ một tệp trạng thái trong repo hay một dòng trong báo cáo sáng); chỉ phần code, phần cài trên Host ghi sổ.
6. Các mục NÊN SỬA và ngoài phạm vi còn treo.
Việc phải làm trên máy Host (kiểm Host đã chạy bản mới, cài tự khởi động, Telegram, rclone thật trên kho thật, đích và khoá sao lưu) ghi vào sổ mục "Cho phiên Claude chính / anh Cường", không làm.

### Kích thước bước
- Mỗi bước tối đa khoảng 15 task. Việc lớn hơn thì người lập kế hoạch tách thành nhiều bước.
- Sửa nhỏ (một chỗ hở, dưới 5 tệp): bỏ `/speckit-clarify` và `/speckit-checklist`; vẫn bắt buộc specify → plan → tasks → analyze → implement → review → converge.
- Review tối đa 2 vòng cho sửa nhỏ, 3 vòng cho việc lớn.

### Leo thang khi model không xử lý được
Bậc thang (anh Cường chốt): bắt đầu ở bậc 1; bị kẹt thì lên một bậc, không quay xuống trong cùng việc.
- Viết code / tạo spec: 1) `claude-opus-5-5` high → 2) `claude-opus-5-5` xhigh → 3) `claude-opus-5-5` max → 4) `claude-fable-5-2` xhigh → 5) `claude-fable-5-2` max.
- Kiểm / review / converge: 1) `claude-fable-5-2` xhigh → 2) `claude-fable-5-2` max.
Coi là "kẹt" khi có một trong các dấu hiệu: review CHƯA ĐẠT 2 vòng liền cùng một lỗi; kiểm thử hỏng sau 2 lần sửa; worker báo không làm được hoặc `worker_done` thất bại; quá 45 phút không có commit hay tiến triển; analyze vẫn còn CRITICAL sau 1 lần sửa plan/tasks. Leo thang bằng worker mới ở bậc cao hơn (`--model`, `--effort`), kèm toàn bộ nhận xét và bằng chứng của lần trước. Đã ở bậc cao nhất mà vẫn kẹt thì dừng việc con đó, ghi sổ CHƯA ĐỦ kèm lý do.
Ghi vào sổ mỗi lần leo thang: việc nào, từ bậc nào lên bậc nào, vì sao.
