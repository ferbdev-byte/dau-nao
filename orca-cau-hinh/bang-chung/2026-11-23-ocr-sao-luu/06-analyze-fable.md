Đã gọi skill /speckit-analyze bằng công cụ Skill (chỉ đọc) trên spec.md, plan.md, tasks.md và các tệp thiết kế của B7, rồi rà lại 13 mục chưa đạt của checklist bao-mat-sao-luu.md và soi các điều cấm cùng các nhóm [P]. Kết quả: 0 CRITICAL, 2 HIGH, 6 MEDIUM, 4 LOW; checklist nay 40/40 đạt, CHK019 ĐẠT; không task nào đổi bốn hằng, sửa phần thử khôi phục hay cong-cu/drive-chuan-bi, và các nhóm [P] sửa tệp rời nhau. KẾT LUẬN: ĐƯỢC IMPLEMENT (không còn CRITICAL); còn lại là đề nghị sửa hai mục HIGH (F1, E1) trong spec/plan/tasks trước khi giao nhóm B và D, và một câu mới chờ anh Cường trong SO-BUOC.md về 6 chỗ spec sửa tay.

== 1. Bảng phát hiện của /speckit-analyze ==

| ID | Loại | Mức | Chỗ | Tóm tắt | Đề nghị |
|---|---|---|---|---|---|
| F1 | Mâu thuẫn, thiếu hệ quả | HIGH | spec.md:138, :171, :142; research.md:148-152; contracts/truoc-chep.md:34-36, :39-40; van-phong/thienkhu/phong/thu_kho.py:1083-1086, :392-399, :926 | Tệp lạ bị bỏ khỏi mọi lượt chép nhưng vẫn nằm trong kho. Kiểm toàn bộ của thử khôi phục dùng bộ lọc riêng (không được sửa) nên báo thiếu chừng nào tệp lạ còn đó; thử khôi phục không đạt thì nơi nhận ra khỏi lịch tự động. Spec và plan mới nêu hệ quả này cho đường thất bại thì đóng (spec.md:130-132), chưa nêu cho tệp lạ và cho trường hợp chưa có sổ mục lục. Lời của lượt khi có tệp lạ không dặn việc cần làm. Cách xử lý tệp lạ này do checklist của tôi gợi ý ở CHK006; lượt trước tôi chưa xét tới thử khôi phục | Nêu hệ quả ở Edge Cases của spec và research R6. Lời của lượt khi có tệp lạ thêm việc cần làm (dời tệp lạ ra khỏi thư mục chữ nhớ OCR; chưa bấm Thử khôi phục khi còn lời này), sửa ở contracts/truoc-chep.md:40, tasks T022 và T009. Hoặc plan chọn cách khác cho tệp lạ (đổi tên sang chỗ không chép), khi đó phải sửa spec.md:171, :174 |
| E1 | Thiếu phủ | HIGH | spec.md:121, :164; tasks.md:199, :251 (mã); tasks.md:119-134, quickstart.md:50-68 (bài kiểm) | Đường "bản chép mang tên mã băm của sổ phiên bản Drive" có task viết mã (kin_ocr luật 2; nguồn sổ phiên bản của ocr_lop) nhưng không có bài kiểm nào. Đây là một trong hai đường sinh chữ OCR | Thêm một bài vào T008 hay T009 và một dòng ở quickstart mục 2: dựng so.json mẫu, đọc OCR qua Luu-tru/_Drive-ban/<2>/<sha>.png; kín khi có một chỗ o.kho tên giống bí mật, thường khi mọi chỗ được chép; sau bước xếp chữ ở đúng ngăn |
| C1 | Chưa đủ rõ | MEDIUM | contracts/truoc-chep.md:14, :17; tasks.md:214; spec.md:171 | Hợp đồng bỏ qua phần tử "có `..`" mà không nói là một đoạn đường dẫn hay chuỗi con. Nếu là chuỗi con thì tệp lạ có tên chứa `..` bị loại khỏi danh sách bỏ và vẫn được chép | Ghi rõ "một đoạn đường dẫn đúng bằng `..`". truoc_chep gặp tệp lạ mà hợp đồng sẽ từ chối thì bỏ cả thư mục nhớ ở lượt đó. Thêm một ca kiểm |
| E2 | Thiếu phủ | MEDIUM | tasks.md:196-201, :16; data-model.md:58-62 | Luật so gốc kho của kin_ocr (khác hoa thường, khác ổ đĩa, không tính được đường dẫn tương đối thì kín, có lỗi thì kín) không có bài kiểm. Nhóm D không có tệp kiểm riêng, lệch với dòng "bài kiểm của mỗi nhóm viết trước mã của nhóm đó" | Thêm các ca này vào NghiemThuOcrSaoLuu (T008), hoặc cho nhóm D một tệp kiểm riêng và ghi vào plan |
| C3 | Chưa đủ rõ | MEDIUM | tasks.md:118, :119-134; van-phong/test_server.py:24-25 | Chỉ lớp ChungMinhChoHo bị cấm dùng tên mới. Bộ chạy nhập mọi tệp test_*.py trước khi chọn lớp, nên một tham chiếu tên mới ở mức mô-đun hay thân lớp NghiemThuOcrSaoLuu sẽ làm lệnh cổng không chạy được trên 792ab5e | Thêm một dòng vào T008 và T009: tên mới chỉ được dùng bên trong thân bài kiểm; tệp phải nhập được trên 792ab5e |
| C2 | Chưa đủ rõ | MEDIUM | tasks.md:94-112; research.md:199; tests/khung.py:15-22 | T006 chỉ ghi dọn trạng thái OCR. Việc dọn kho tạm dùng chung (bốn ảnh B7, dòng sổ, tệp trong ocr-nho, tệp muc-luc.db-ocr) chỉ có ở research. Ảnh mẫu (3) mang tên giống bí mật; sót lại thì lớp khác có thể hỏng khi chạy cả bộ ở T033 | Thêm việc dọn vào T006 (tearDownClass) |
| F2 | Mâu thuẫn | MEDIUM | tasks.md:322, :339; plan.md:159-181; spec.md:190, :195 | T030 cho chuyển dòng cũ của PROGRESS.md sang docs/tien-do/2026-11.md. Tệp này không có trong danh sách của plan nên trái FR-022 và chính phép kiểm ở T034; trái FR-020 (giữ gọn). PROGRESS.md hiện 77 dòng (tôi đếm), nên điều kiện "vượt chừng 30 dòng" đúng ngay từ đầu | T030 chỉ thêm một dòng, không chuyển dòng cũ (ghi nhận cho điều phối); hoặc thêm tệp đó vào plan kèm lý do và nới T034 |
| F3 | Mâu thuẫn thứ tự | MEDIUM | tasks.md:145-149, :294-296, :322-324, :332-334 | Nhánh FR-015 (T012) nói "chạy Phase 9", nhưng T033 chờ T032, T032 chờ T027 đến T031, T030 và T031 chờ T026, T026 chờ các task đã bị bỏ. T012 còn tự ghi PROGRESS.md và TASKS.md, trùng việc T030, T031 | Ghi rõ ở T012: T013 đến T022, T025, T026, T028 đến T031 đánh dấu không áp dụng; T032 chỉ gộp nhóm G |
| F4 | Lệch chữ | LOW | research.md:247; plan.md:122; plan.md:149 | R9 còn ghi "hai ngoại lệ" (spec nay có ba); plan ghi "sáu nhóm" trong khi bảy nhóm có tệp; chú thích hợp đồng còn ghi "[thư mục]" | Sửa chữ khi tiện |
| C4 | Chưa đủ rõ | LOW | tasks.md:51 | T002 chỉ kiểm git status không có .specify hay specs sau `specify init --force` | Đòi git status --short rỗng |
| E3 | Thiếu phủ | LOW | spec.md:226; spec.md:123-124 | SC-007 (0 lệnh với hệ thống thật, 0 gói cài vào Python của máy) không có task đo, chỉ là lời cam kết trong báo cáo T037. Hai trường hợp biên "chữ rỗng" và "ghi chỗ không chép lỗi lúc đọc" không có ca kiểm riêng | Ghi nhận; thêm ca nếu tiện |
| F5 | Quy trình | LOW | spec.md:162, :170-177, :125-144 | Sáu chỗ spec sửa tay không qua skill. Nội dung không mâu thuẫn Clarifications (spec.md:26-36 không đổi). Có đúng luật SPEC-KIT của CLAUDE.local.md hay không là việc anh Cường quyết | Đã ghi SO-BUOC.md |

Không có phát hiện loại trùng lặp. Mơ hồ: 2 (C1; "chừng 30 dòng" ở F2).

== 2. Bảng phủ yêu cầu ==

| Yêu cầu | Có task | Task | Ghi chú |
|---|---|---|---|
| FR-001, FR-003 | Có | T003-T007, T011 | Bộ so không cần rclone; lớp ChungMinhChoHo |
| FR-002 | Có | T015, T008 | Dùng khong_vao_anh |
| FR-004, FR-015 | Có | T010, T011, T012, T026 | Cổng và nhánh FR-015 (F3) |
| FR-005, FR-006 | Có | T014-T016, T007, T008 | |
| FR-007, FR-008 | Có | T013, T014, T008 | |
| FR-009 | Có | T019-T022, T009 | Thiếu bài kiểm cho bản chép của sổ phiên bản (E1) |
| FR-010 | Có | T016, T008 | |
| FR-011 | Có | T017, T018, T022, T008 | |
| FR-012, FR-013 | Có | T019-T022, T009, T013 | Tệp lạ: F1, C1 |
| FR-014 | Có | T009, T037 | |
| FR-016, FR-019, FR-022 | Có | T034 | Kiểm bằng git diff |
| FR-017, FR-021 | Có | Điều cấm chung, T035, T038 | SC-007 không có task đo (E3) |
| FR-018 | Có | T013, T014 | |
| FR-020 | Có | T001, T029-T031 | T030: F2 |
| FR-023 | Có | T028 | |
| FR-024 | Có | T036 | |
| FR-025, FR-026 | Có | T011, T026, T033, T037 | |
| FR-027 | Có | T023, T024 | |
| FR-028 | Có | T027, T035, T028 | CHƯA XÁC MINH vì không có rclone |
| SC-001 đến SC-006, SC-008, SC-009 | Có | T011, T026, T008, T009, T033, T034, T023, T024, T027, T035 | |
| SC-007 | Không | | E3 |

Số liệu: 37 yêu cầu (28 FR, 9 SC); 38 task, 13 [P]; phủ 36/37 (97%); mơ hồ 2; trùng lặp 0; CRITICAL 0.
Vi phạm hiến pháp: không thấy. Task không gắn yêu cầu nào: T001, T002, T005, T010, T025, T026, T032, T038, đều là việc dựng nhánh, gộp và chạy lại.

== 3. Rà lại checklist bao-mat-sao-luu.md ==

- 40/40 đạt. Cả 13 mục cũ nay đạt; căn cứ ghi ngay dưới từng mục trong tệp, và có mục "Rà lại lượt 3" ở cuối tệp.
- CHK019 (CRITICAL cũ): ĐẠT. Cổng chỉ xét lớp ChungMinhChoHo (năm bài, chỉ dùng hàm đã có ở 792ab5e); bảng đọc cổng có đủ ba kết quả; "hỏng" là hỏng theo khẳng định, có ERROR thì chưa kết luận; lớp NghiemThuOcrSaoLuu không tính. Căn cứ: plan.md:21-24, :124-127, :205; quickstart.md:12-38; research.md:213-233; tasks.md:113-118, :139-149, :436. Còn điều kiện C3.
- Sáu chỗ sửa tay trong spec.md: không mâu thuẫn mục Clarifications.

== 4. Điều cấm và các nhóm [P] ==

- Không task nào đổi BK_LOC, BK_TAI_TAO, BK_LOC_CLOUD, SENS; không task nào sửa nen.py (T034 kiểm bằng git diff rỗng).
- Không task nào sửa thu_kho.py từ dòng 996: T018 chỉ sửa _chay_luot (936-995), T034 kiểm lại.
- Không task nào sửa cong-cu/drive-chuan-bi hay tệp nào trong cong-cu (T034). T035 chạy công cụ diễn tập: nó tạo một thư mục tạm trống rồi dừng ở "Chưa có rclone" (cong-cu/dien-tap-phuc-hoi.py:519-527), không đụng kho thật.
- Không task nào push, mở PR, chạy rclone với remote thật, hay cài vào Python của máy. T001 có git fetch, T023 có pip install vào venv ngoài repo: đều được đề bài cho.
- Lệch duy nhất về phạm vi tệp: T030 có thể chạm docs/tien-do/2026-11.md (F2).
- Các nhóm sửa tệp rời nhau (tasks.md:378-388): A hai tệp tests; B tests/test_ocr_sao_luu.py; C ocr.py và tests/test_ocr_nho.py; D may_chu/sao_luu.py và may_chu/tai_lieu.py; E phong/thu_kho.py và tests/test_sao_luu_truoc.py; G tests/test_sao_luu_that.py; F bốn tệp, mỗi task một tệp; H không tệp nào. 13 task [P] đúng với số tôi đếm; mỗi worker một worktree là giao được.
- Bốn điều cần nhớ khi giao song song: (a) D và E phải gộp cùng một lượt (T025, tasks.md:437); (b) nhóm D không tự kiểm được trong worktree của mình vì chưa có mã của C, lỗi chỉ lộ ở T026; (c) bài của nhóm A đọc các hằng trong tệp của nhóm G, không trùng tệp sửa, và T032 chạy lại sau khi gộp; (d) T012 sửa tệp của nhóm B và F, nhưng chỉ ở nhánh FR-015.

== 5. KẾT LUẬN: ĐƯỢC IMPLEMENT ==

Lý do: analyze không có CRITICAL; checklist 40/40; CHK019 ĐẠT; không task nào phạm điều cấm của đề bài.
Đề nghị của người kiểm (không phải điều kiện theo luật): cho worker spec sửa F1 và E1 trước khi giao nhóm B và D, vì cả hai chạm bài kiểm của B và lời báo của D; sửa sau khi đã viết mã sẽ phải làm lại. Nhóm A (T003-T005), G (T027), H (T023) không bị ảnh hưởng, giao ngay được.

Danh sách nên sửa (tệp:dòng):
1. F1: spec.md:138 và :142 (thêm hệ quả với thử khôi phục); research.md:148-152; contracts/truoc-chep.md:40 (lời có việc cần làm); tasks.md:132 (T009) và :259 (T022).
2. E1: tasks.md:119-134 (thêm bài cho bản chép của sổ phiên bản); quickstart.md:50-68 (thêm một dòng).
3. C1: contracts/truoc-chep.md:17; tasks.md:214.
4. C3: tasks.md:119, :129. C2: tasks.md:94-97.
5. E2: tasks.md:119-128 hoặc thêm tệp kiểm cho nhóm D.
6. F2: tasks.md:322. F3: tasks.md:145-149.

== 6. Sổ bước ==

Đã thêm một câu vào mục "Chờ anh Cường quyết / duyệt" của SO-BUOC.md, trong khối B7 của tôi (không sửa dòng của ai): anh có chấp nhận 6 chỗ spec sửa tay ngoài skill không, hay muốn ghi lại qua skill. Không chặn việc viết mã.

== 7. Model, phiên, git ==

- Model theo lời nhắc hệ thống: Claude Fable 5.2 (claude-fable-5-2); effort xhigh theo dòng lệnh tiến trình.
- ORCA_AGENT_SESSION_ID = f71733e0-75ba-4691-9aff-eca07ac2330a.
- git status --short của bản clone chính: rỗng. Nhánh main, HEAD 792ab5e. Không đổi nhánh, không commit, không sửa mã.
- Không sửa spec.md (18:20:29), plan.md (18:20:10), tasks.md (18:25:17). Tệp tôi sửa: checklists/bao-mat-sao-luu.md và SO-BUOC.md.
- Không chạy kiểm thử hay build. Trạng thái máy Host: CHƯA XÁC MINH.
