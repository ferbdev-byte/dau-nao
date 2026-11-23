# Feature Specification: Chữ OCR đã nhớ không đi theo bản sao lưu khi tài liệu gốc không được chép

**Feature Branch**: `001-ocr-nho-sao-luu` (tên thư mục spec; bước này chưa tạo nhánh nào. Nhánh mã dự kiến: `de-xuat/ocr-nho-sao-luu`, dựng trên `origin/main` = `792ab5e`)

**Created**: 2026-11-23

**Status**: Draft

**Mã việc trong sổ**: B7 (đề bài đầy đủ: `C:\Users\CUONG\Orca-BaoLong\buoc-tiep\07-ocr-nho-khong-theo-sao-luu.txt`, mục 1 đến 6). Đây là việc vá một chỗ hở trong phần đã lập trình (PDF scan; sao lưu và thử khôi phục; PROJECT_CONTEXT.md mục 6 việc 5 và 6, mục 8 ý 10), **không phải tính năng mới**.

**Input**: User description: "Tên ngắn: ocr-nho-sao-luu (thư mục dự kiến specs/001-ocr-nho-sao-luu). Mã việc trong sổ: B7. Đây là sửa một chỗ hở của việc đã lập trình (PDF scan, sao lưu và thử khôi phục; PROJECT_CONTEXT.md mục 6 việc 5 và 6, mục 8 ý 10), không phải tính năng mới. BỐI CẢNH (đã đọc mã trên origin/main 792ab5e; CHƯA ai chạy thử, đây là SUY LUẬN từ đọc mã, chưa phải sự thật đã xác minh): [...] MỤC TIÊU: 1. Chứng minh có hay không, bằng kiểm thử trên dữ liệu mẫu [...] 2. Nếu có thật: sửa để chữ OCR của tài liệu mà một nơi nhận không được chép thì không nằm trong tệp nào nơi nhận đó chép [...] 3. Xử lý cả tệp nhớ đã ghi TRƯỚC bản sửa [...] 4. Nếu kiểm thử cho thấy chỗ hở KHÔNG có thật: không sửa mã sản phẩm [...] VIỆC PHỤ, CÓ GIỚI HẠN [...] GIỚI HẠN (chép đủ mục 3 đề bài) [...] PHẠM VI TỆP DỰ KIẾN [...] BẰNG CHỨNG ĐỂ BƯỚC ĐỦ [...] Viết spec bằng tiếng Việt, lời thường. Không tự quyết thay anh Cường những điều chạm phạm vi chép dữ liệu lên mạng." (Toàn văn lời giao nằm trong lượt gọi `/speckit-specify` của worker spec; mọi ý của nó được chép lại đủ ở các mục dưới đây.)

## Bối cảnh: tình trạng hiện tại (chỉ đọc mã, chưa chạy thử)

Mục này ghi lại vì sao có bước này. Mọi điều dưới đây là **SUY LUẬN từ đọc mã trên `origin/main` 792ab5e, CHƯA XÁC MINH bằng chạy thử**. Đường dẫn tệp chỉ để làm bằng chứng, không phải cách làm được chọn.

- Máy chủ nhớ chữ đọc được bằng OCR vào thư mục `<kho>\Luu-tru\_Drive-ban\ocr-nho` (`van-phong/thienkhu/may_chu/tai_lieu.py:13`). Mỗi lần OCR xong, chữ được ghi vào một tệp tên là mã băm nội dung tệp gốc, số trang và bộ đọc (`van-phong/thienkhu/ocr.py:150-163`). Bước đọc (`ocr.py:98-121`) không xét tệp gốc nằm ở đâu hay tên gì.
- Sổ mục lục gọi OCR cho PDF scan và ảnh (`van-phong/thienkhu/tai_lieu.py:209, 216, 221`), và theo `docs/PHUC-HOI-HOST.md:38` thì sổ đọc **cả** tài liệu trong kho mật `Luu-tru\Mat` lẫn tệp có tên giống bí mật.
- Luật chép của sao lưu (`van-phong/thienkhu/may_chu/nen.py:146-151`) không có luật nào bỏ `Luu-tru/_Drive-ban/ocr-nho`. Tên tệp nhớ là mã băm nên luật "tên giống bí mật" không bắt được.
- Quy tắc đã có cho bản chụp sổ mục lục: ngay trước mỗi lượt chép, bản chụp bị gỡ hết chữ của tài liệu thuộc kho mật hay có tên giống bí mật (`van-phong/thienkhu/may_chu/sao_luu.py:103-114`, hàm phân loại `khong_vao_anh`; CLAUDE.md mục Sao lưu; `docs/PHUC-HOI-HOST.md:38`: "không chữ nào của chúng đi theo bản chụp lên Drive").
- Suy ra: chữ của một bản scan hay ảnh nằm trong kho mật, hay có tên giống bí mật, đã được OCR thì có thể nằm trong thư mục nhớ và đi theo bản sao lưu (lên cloud, ra ổ ngoài), dù chính tài liệu đó không được chép. Điều này trái với quy tắc đang áp cho bản chụp sổ mục lục.
- Bảng phân loại trong `docs/PHUC-HOI-HOST.md` và bộ kiểm `tests/test_sao_luu_that.py` chưa nhắc tới thư mục nhớ chữ OCR.
- Điều đo được trên máy phát triển này ngày 23/11/2026: máy **không có** công cụ chép của sao lưu (rclone) nên `tests/test_sao_luu_that.py` bị bỏ qua ở đây. Máy cũng **không có** thư viện đọc PDF (pypdf) nên 6 bài của `tests/test_doc_mot_phan.py` bị bỏ qua (dòng 36).
- Sao lưu chép theo kiểu chỉ thêm và đổi, có giữ bản cũ (`van-phong/thienkhu/phong/thu_kho.py:956`: `copy` kèm `--backup-dir`). Tệp đã lên nơi nhận ở lượt trước sẽ không tự mất đi khi trên máy chủ không còn nữa.

## Clarifications

### Session 2026-11-23

Không có người ngồi cạnh. Worker kiểm spec (Claude Fable 5.2) tự trả lời câu nào có căn cứ trong đề bài, tài liệu dự án hay mã nguồn `origin/main` 792ab5e, và ghi căn cứ. Câu nào cần anh Cường quyết thì để nguyên, ghi **CHỜ ANH CƯỜNG QUYẾT**.

- Q: Bản sao lưu ra ổ ngoài có mang theo chữ OCR của tài liệu trong kho mật `Luu-tru\Mat` không? → A: Không. Ổ ngoài áp cùng một luật với cloud, ngang mức `khong_vao_anh`. Để ổ ngoài mang theo là mở rộng ngoài mức tối thiểu của đề bài: chỉ ghi nhận, không làm trong B7. (căn cứ: đề bài `07-ocr-nho-khong-theo-sao-luu.txt` dòng 20, "Tối thiểu ngang mức khong_vao_anh"; `van-phong/thienkhu/may_chu/sao_luu.py:103-107`, `khong_vao_anh` gỡ khu `mat` không phân biệt nơi nhận; `van-phong/thienkhu/phong/thu_kho.py:941-943`, bước trước lượt chép chạy một lần cho mọi nơi nhận nên một bản chụp dùng chung cho cloud và ổ ngoài; `docs/PHUC-HOI-HOST.md:38`, "Dựng lại từ ổ ngoài thì máy chủ đọc lại kho mật vào sổ": cái giá đọc lại đã được chấp nhận cho sổ mục lục.)
- Q: Mã băm nội dung mà sổ mục lục đang giữ có dùng thẳng được để biết một tệp nhớ thuộc tài liệu nào không? → A: Không. Sổ mục lục giữ mã băm SHA-1, còn tên tệp nhớ là mã băm SHA-256 của nội dung: hai mã không so thẳng được. Sổ mục lục vẫn là nguồn cho đường dẫn và khu. Chỉ sổ phiên bản Drive có sẵn SHA-256 (cho tài liệu Drive). Với tài liệu khác, mối nối giữa tệp nhớ và tài liệu phải lập bằng cách tính SHA-256 của tệp theo đường dẫn sổ biết, hoặc ghi lại lúc đọc; plan chọn. (căn cứ: `van-phong/thienkhu/tai_lieu.py:321-330`, `bam_file` dùng `hashlib.sha1`; `van-phong/thienkhu/ocr.py:124-130`, `_khoa_nho` dùng `hashlib.sha256` cộng số trang và bộ đọc; `van-phong/thienkhu/phien_ban.py:13-17` và `:165-170`, mỗi phiên bản ghi `sha` là SHA-256, `ten`, và các chỗ `o`.)
- Q: Khi một tài liệu vừa bị chuyển vào kho mật hay đổi sang tên giống bí mật mà sổ mục lục chưa kịp quét lại, lượt chép bắt đầu ngay lúc đó có buộc phải chặn được chữ OCR của nó không? → A: Không buộc. Bước trước lượt chép tính theo những gì máy chủ đã ghi trong sổ mục lục và sổ phiên bản Drive đúng lúc nó chạy, ngang mức bản chụp sổ mục lục; không buộc quét lại cả kho. Sổ đã quét lại thì lượt chép kế tiếp phải chặn được. Tệp nhớ mà lúc đó máy chủ không gắn được với tài liệu nào thì coi như không được chép, ở mọi lượt chép chứ không riêng tệp nhớ cũ; nhờ vậy tài liệu đổi sang tên giống bí mật viết không dấu (sổ bỏ hẳn khỏi sổ) cũng được chặn. (căn cứ: đề bài dòng 20; `van-phong/thienkhu/may_chu/sao_luu.py:110-114` và `van-phong/thienkhu/tai_lieu.py:238`, bản chụp gỡ theo các dòng sổ đang có, không quét lại; `van-phong/thienkhu/may_chu/tai_lieu.py:282-283`, sổ quét lại khi đã quá 60 giây; `van-phong/thienkhu/tai_lieu.py:95` và `:361-364`, sổ không nhận tệp tên giống bí mật viết không dấu, và `:650-653` gạch dòng của tệp không còn được liệt kê; `van-phong/thienkhu/phong/thu_kho.py:6` và `:956`, sao lưu chỉ chép một chiều và không xoá ở đích, nên chữ của một tài liệu từng là tài liệu thường đã được phép đi theo các lượt trước.)
- Q: Hai phần bằng chứng phải chạy bằng công cụ chép thật (thêm mẫu chữ nhớ OCR vào `tests/test_sao_luu_that.py`, và diễn tập `cong-cu/dien-tap-phuc-hoi.py`) có bắt buộc cho bước này không, khi máy phát triển không có công cụ đó? → A: Có, cả hai bắt buộc theo quy tắc repo. Mẫu trong `tests/test_sao_luu_that.py` phải viết; bài tự bỏ qua khi máy không có công cụ chép. Diễn tập và mục "Đã chứng minh" của `docs/PHUC-HOI-HOST.md` thì chạy khi máy có công cụ chép. Máy không có: không cài, không tìm đường khác; ghi **CHƯA XÁC MINH** và nêu là điều kiện còn thiếu trước khi gộp. Bài kiểm chứng minh của FR-001 vẫn phải chạy được không cần công cụ chép. (căn cứ: CLAUDE.md mục Sao lưu, "cập nhật bảng phân loại trong `docs/PHUC-HOI-HOST.md` cùng `tests/test_sao_luu_that.py`" và "Sửa phần sao lưu hay phục hồi thì chạy thêm `python cong-cu/dien-tap-phuc-hoi.py` [...] và cập nhật mục Đã chứng minh"; `tests/test_sao_luu_that.py:42` và `:70`, bộ kiểm đi theo bảng phân loại và bị bỏ qua khi không có rclone; `cong-cu/dien-tap-phuc-hoi.py:525-527`, không có rclone thì dừng; đo trên máy phát triển 23/11/2026 17:33: không có rclone ở PATH, `C:\rclone`, WinGet; đặt rclone trên máy này đang chờ anh Cường, đã có trong `SO-BUOC.md` mục "Sao lưu, dòng 3".)
- Q: Chữ nhớ OCR của tài liệu thường có buộc phải tiếp tục nằm trong bản sao lưu không, hay cả thư mục nhớ được xếp vào loại "dựng lại được: không chép"? → A: **CHỜ ANH CƯỜNG QUYẾT** (Deferred; không chặn việc lập plan). Worker kiểm spec không tự trả lời, vì bỏ cả thư mục nhớ khỏi bản sao lưu là đổi dữ liệu đi theo bản sao lưu. Trong lúc chờ, spec giữ mặc định không bớt gì của tài liệu thường (FR-007). Câu hỏi đã ghi vào mục "Chờ anh Cường quyết / duyệt" của `C:\Users\CUONG\Orca-BaoLong\SO-BUOC.md`, mã việc B7. (căn cứ để hỏi: đề bài dòng 15, bảng phân loại chưa nhắc tới `ocr-nho`; `docs/PHUC-HOI-HOST.md:18-55`, bảng chia loại A "có trong bản sao lưu" và loại B "dựng lại được: không chép", chưa có dòng cho thư mục nhớ; CLAUDE.md mục Sao lưu, đổi phạm vi chép phải được anh Cường duyệt; mục Assumptions của spec này, chữ nhớ là thứ dựng lại được bằng cách OCR lại.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Biết chắc chỗ hở có hay không (Priority: P1)

Anh Cường (người điều hành) cần biết, bằng một bài kiểm chạy được chứ không bằng suy luận: chữ đọc ra từ một bản scan trong kho mật, hay từ một ảnh có tên giống bí mật, có nằm trong tệp nào mà sao lưu sẽ chép lên cloud hay ra ổ ngoài không. Bài kiểm chạy trên dữ liệu mẫu trong thư mục tạm, dùng thợ OCR giả theo mẫu có sẵn ở `tests/test_tai_lieu.py:319-342`: không nạp mô hình, trả về một chuỗi chữ đánh dấu riêng, không trùng chữ nào khác trong kho mẫu.

**Why this priority**: Mọi việc sửa sau đều phụ thuộc vào kết quả này. Quy tắc 2 cấm trình bày suy luận như sự thật. Không có bài kiểm thì không được sửa mã, cũng không được nói là không có chỗ hở.

**Independent Test**: Chạy riêng bài kiểm mới trên bản `792ab5e`. Bài kiểm dựng một kho mẫu, cho sổ mục lục đọc (OCR giả), rồi xét theo đúng luật chép đang dùng cho từng nơi nhận xem những tệp nào sẽ được chép. Sau đó tìm chữ đánh dấu trong nội dung các tệp đó.

**Acceptance Scenarios**:

1. **Given** kho mẫu có một bản scan trong `Luu-tru\Mat`, được OCR giả đọc ra chữ đánh dấu A, **When** xét những tệp cloud sẽ chép trên bản `792ab5e`, **Then** bài kiểm HỎNG nếu có tệp nào cloud chép mà chứa chữ A (chỗ hở có thật). Nếu không có tệp như vậy thì bài kiểm ĐẠT, kèm lý do cụ thể vì sao chữ không đi theo.
2. **Given** kho mẫu có một ảnh tên giống bí mật (ví dụ "Mật khẩu ngân hàng.png") ở một thư mục thường, được OCR giả đọc ra chữ đánh dấu B, **When** xét những tệp cloud và ổ ngoài sẽ chép, **Then** bài kiểm HỎNG nếu bất kỳ nơi nhận nào chép một tệp chứa chữ B.
3. **Given** máy chạy kiểm thử không có công cụ chép của sao lưu (như máy phát triển này), **When** chạy bộ kiểm chung, **Then** bài kiểm chứng minh vẫn chạy và cho kết quả, không bị bỏ qua.
4. **Given** kho mẫu có một bản scan thường (được chép) đọc ra chữ đánh dấu C, **When** xét những tệp được chép, **Then** bài kiểm không coi chữ C là lỗi. Đây là bên đối chứng: chứng minh bài kiểm thấy được thư mục nhớ, chứ không ĐẠT chỉ vì không có gì để thấy.

---

### User Story 2 - Chữ đọc từ nay về sau của tài liệu không được chép thì không đi theo sao lưu (Priority: P2)

Chỉ làm khi User Story 1 cho thấy chỗ hở có thật. Sau bản sửa, chữ OCR của một tài liệu mà một nơi nhận không chép thì không nằm trong tệp nào nơi nhận đó chép. Mức tối thiểu ngang với `khong_vao_anh` đang áp cho bản chụp sổ mục lục. Hai nơi nhận khác nhau nên phải tính riêng từng nơi:

| Loại tài liệu gốc | Cloud có chép tài liệu không | Ổ ngoài có chép tài liệu không | Chữ OCR được đi theo cloud | Chữ OCR được đi theo ổ ngoài |
|---|---|---|---|---|
| Tài liệu thường | Có | Có | Có (như hôm nay) | Có (như hôm nay) |
| Trong kho mật `Luu-tru\Mat` (tên không giống bí mật) | Không | Có | **Không** (bắt buộc) | **Không** (bắt buộc, ngang `khong_vao_anh`; đã chốt ở Clarifications 2026-11-23) |
| Tên giống bí mật, kể cả tên thư mục chứa nó, ở bất kỳ đâu (cả trong kho mật) | Không | Không | **Không** (bắt buộc) | **Không** (bắt buộc) |

**Why this priority**: Đây là phần vá chính. Nó đứng sau P1 vì chỉ được làm khi đã có bằng chứng chỗ hở có thật.

**Independent Test**: Chạy lại bài kiểm của User Story 1 trên bản sửa: mọi trường hợp HỎNG trước đây nay ĐẠT, bên đối chứng vẫn đúng. Thêm các bài cho từng dòng của bảng trên.

**Acceptance Scenarios**:

1. **Given** bản sửa đã có, một bản scan trong kho mật được OCR, **When** xét những tệp cloud sẽ chép, **Then** không tệp nào chứa chữ của nó. **And** xét những tệp ổ ngoài sẽ chép thì cũng không tệp nào chứa chữ của nó.
2. **Given** một ảnh hay PDF scan có tên, hoặc nằm trong thư mục có tên, giống bí mật, ở thư mục nhân viên, `Chung`, `Luu-tru` hay trong kho mật, **When** xét những tệp cloud và ổ ngoài sẽ chép, **Then** không tệp nào của nơi nào chứa chữ của nó.
3. **Given** một tài liệu thường được OCR, **When** xét những tệp được chép, **Then** chữ của nó vẫn đi theo như hôm nay. **And** sau khi máy chủ khởi động lại, đọc lại tài liệu đó không phải OCR thêm lần nào.
4. **Given** một tài liệu thuộc loại không được chép đã OCR một lần, **When** máy chủ khởi động lại rồi đọc lại tài liệu đó, **Then** máy chủ dùng lại chữ đã nhớ trên máy, không OCR lại.
5. **Given** cùng một nội dung tệp nằm cả ở thư mục thường lẫn trong kho mật (hay dưới tên giống bí mật), **When** một trong hai được đọc, theo thứ tự nào cũng vậy, **Then** áp mức chặt hơn: chữ không nằm trong tệp nào mà nơi nhận bị cấm sẽ chép.
6. **Given** một tài liệu được OCR khi còn ở thư mục thường, sau đó bị chuyển vào kho mật hay đổi sang tên giống bí mật, và sổ mục lục đã quét lại sau lần đổi đó, **When** lượt chép kế tiếp bắt đầu, **Then** chữ của nó đã không còn nằm trong tệp nào mà nơi nhận bị cấm sẽ chép. Điều này đúng cả khi tên mới làm sổ mục lục bỏ hẳn tài liệu khỏi sổ (tên giống bí mật viết không dấu).

---

### User Story 3 - Chữ đã nhớ từ trước bản sửa không còn đi theo sao lưu (Priority: P3)

Chỉ làm khi User Story 1 cho thấy chỗ hở có thật. Trên máy chủ có thể đã có tệp nhớ chữ được ghi trước bản sửa, nằm ở chỗ sao lưu chép. Sau bản sửa, những tệp nhớ thuộc tài liệu loại không được chép không được tiếp tục đi theo bất kỳ lượt sao lưu nào.

**Why this priority**: Nếu không làm, bản sửa chỉ chặn được chữ đọc mới, còn chữ cũ vẫn lên cloud ở mỗi lượt chép. Nó đứng sau P2 vì cần cách phân loại của P2.

**Independent Test**: Dựng một kho mẫu có sẵn tệp nhớ theo đúng cách ghi của bản `792ab5e`, cho một bản scan kho mật, một ảnh tên giống bí mật và một tài liệu thường. Chạy bước trước lượt chép của bản sửa, rồi xét những tệp từng nơi nhận sẽ chép.

**Acceptance Scenarios**:

1. **Given** trước bản sửa đã có tệp nhớ của một bản scan kho mật và của một ảnh tên giống bí mật, **When** lượt sao lưu đầu tiên sau bản sửa bắt đầu (cloud hay ổ ngoài), **Then** không tệp nào nơi đó sẽ chép chứa chữ của hai tài liệu này.
2. **Given** trước bản sửa đã có tệp nhớ của một tài liệu thường, **When** bản sửa chạy, **Then** chữ đó vẫn dùng được (đọc lại không phải OCR) và vẫn đi theo sao lưu như hôm nay.
3. **Given** một tệp nhớ có từ trước mà máy chủ không còn biết thuộc tài liệu nào (tài liệu đã xoá, chưa vào sổ), **When** bản sửa chạy, **Then** tệp nhớ đó được coi như thuộc loại không chép ở cả hai nơi và không đi theo lượt chép nào.
4. **Given** những tệp nhớ thuộc loại không chép có thể đã lên cloud hay ổ ngoài ở các lượt trước bản sửa, **When** bản sửa chạy, **Then** không có lệnh xoá hay sửa nào lên nơi nhận sao lưu. Báo cáo ghi rõ việc dọn các bản đã lên đó là **CHỜ ANH QUYẾT**.

---

### User Story 4 - Chạy thật bộ kiểm PDF scan trong môi trường Python riêng (Priority: P4)

Việc phụ, có giới hạn. Máy này không có thư viện đọc PDF nên 6 bài kiểm PDF scan bị bỏ qua, chưa thấy nơi nào chứng minh chúng đã từng chạy. Worker thực hiện dựng một môi trường Python riêng **nằm ngoài repo**, trong thư mục tạm của chính worker đó. Chỉ cài đúng `pypdf==7.1.0`, bản máy Host đang chạy theo `docs/PHUC-HOI-HOST.md:85`. Rồi dùng Python của môi trường đó chạy ba bộ `test_doc_mot_phan`, `test_tai_lieu`, `test_khoi_phuc`.

**Why this priority**: Việc này có giá trị bằng chứng nhưng không phải phần vá chính, và không được làm chậm hay đổi hướng phần vá.

**Independent Test**: Làm được tách riêng khỏi ba câu chuyện trên. Kết quả là số bài chạy, đạt, hỏng, bỏ qua của từng bộ, kèm đầu ra.

**Acceptance Scenarios**:

1. **Given** dựng được môi trường riêng và cài được đúng bản thư viện, **When** chạy ba bộ kiểm bằng Python của môi trường đó, **Then** báo cáo ghi số bài chạy, đạt, hỏng, bỏ qua của từng bộ kèm đầu ra. Bài nào hỏng thì **chỉ ghi nhận**, không sửa trong bước này, trừ khi đó đúng là chỗ hở của User Story 2.
2. **Given** lệnh cài bị chặn hay không dựng được môi trường, **When** worker gặp chặn, **Then** worker không tìm đường khác, ghi **CHƯA XÁC MINH** kèm lý do.
3. **Given** bất kỳ kết quả nào, **When** xong việc phụ, **Then** Python của máy không bị cài thêm gì, và repo không có tệp nào của môi trường riêng.

---

### Edge Cases

- **Cùng nội dung ở nhiều chỗ.** Chữ nhớ gắn với nội dung tệp chứ không gắn với chỗ, nên một bản scan nằm cả ở thư mục thường lẫn trong kho mật dùng chung một chữ nhớ. Áp mức chặt hơn, theo thứ tự đọc nào cũng vậy (FR-008).
- **Tài liệu đổi chỗ hay đổi tên sau khi đã đọc.** Vào kho mật, hay đổi sang tên hoặc thư mục giống bí mật, thì chậm nhất trước lượt chép kế tiếp sau khi sổ mục lục đã quét lại, chữ của nó phải ra khỏi phần nơi nhận bị cấm sẽ chép (FR-009). Tên mới làm sổ mục lục bỏ hẳn tài liệu khỏi sổ (tên giống bí mật viết không dấu) thì chữ nhớ thành không rõ nguồn và cũng phải ra (FR-012). Lượt chép bắt đầu trước khi sổ kịp quét lại thì chưa bắt buộc chặn được: ngang mức bản chụp sổ mục lục (xem mục Ngoài phạm vi). Đi theo chiều ngược lại, từ kho mật ra thư mục thường, thì không bắt buộc đưa chữ trở lại phần được chép.
- **Tên giống bí mật nằm ở tên thư mục** (ví dụ `Mật khẩu\gmail.png`), có dấu hay không dấu, hoa hay thường (Mật Khẩu, MAT-KHAU, mật_khẩu): phân loại đúng như cách `khong_vao_anh` đang làm, không tạo danh sách thứ hai (FR-002).
- **Tên giống bí mật nằm trong kho mật**: không nơi nào được chép chữ của nó.
- **Chữ đọc qua bản chép mang tên mã băm** (bản chép trong sổ phiên bản Drive, do kho tri thức đọc): phân loại theo tài liệu gốc mà máy chủ biết có cùng nội dung, không theo tên mã băm của bản chép. Sổ phiên bản Drive giữ sẵn SHA-256, tên và các chỗ từng nằm của từng phiên bản.
- **PDF scan chỉ đọc được một phần** (đọc lại 3 trang đầu khi quá giờ): phân loại như mọi lần đọc khác; nhãn "Chỉ đọc một phần" và số trang không đổi.
- **OCR không ra chữ nào (chữ rỗng)**: không có gì lộ ra, nhưng vẫn được phân loại như thường, không có ngoại lệ riêng.
- **Ghi chữ nhớ ở chỗ không chép bị lỗi** (đĩa đầy, không có quyền): không được rơi về ghi vào phần được chép. Cùng lắm thì chỉ nhớ trong bộ nhớ, lần sau đọc lại.
- **Bước trước lượt chép không bảo đảm được quy tắc** (không đọc được sổ mục lục, không chuyển được tệp nhớ): lượt chép đó không được mang theo chữ của tài liệu loại không chép, và lỗi được báo qua kênh báo lỗi sao lưu đang có, bằng tiếng Việt (FR-011).
  - Lời báo phải nói rõ việc cần làm:
    - lượt này không chép thư mục nhớ, các hồ sơ khác vẫn chép;
    - máy chủ tự thử lại ở lượt sau;
    - chưa nên thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.
  - Hệ quả phải biết (phần thử khôi phục không được sửa, FR-019): nếu có người thử khôi phục ngay sau một lượt như vậy, thử khôi phục có thể không đạt vì thiếu chữ nhớ ghi sau lượt đạt trước đó. Cho tới khi có một lượt chép sạch rồi thử khôi phục lại đạt:
    - nơi nhận đó ra khỏi lịch sao lưu tự động;
    - việc tự chuẩn bị Google Drive không tới được bước bật tự động.
  - Hỏng lâu dài:
    - Chỗ giữ chữ không được chép mà hỏng thì máy chủ tự để riêng tệp hỏng (đổi tên, vẫn ở chỗ không chép, không xoá) rồi dùng tệp mới, người điều hành không phải làm gì.
    - Hỏng vì đĩa đầy, mất quyền hay sổ mục lục không đọc được thì lượt nào cũng báo lại cho tới khi hết nguyên nhân.

  (Thêm theo checklist CHK027.)
- **Tệp lạ trong thư mục nhớ** (tệp không do máy chủ ghi theo mẫu tên của chữ nhớ): máy chủ dời chúng sang `_DAU-NAO\Cho-xoa` kèm lý do, không xoá. Lượt chép ghi số tệp đã dời mà không ghi tên (FR-012; thêm theo checklist CHK006).
  - Hệ quả phải biết (analyze F1): nếu chỉ bỏ chúng khỏi lượt chép mà để nguyên trong kho, kiểm toàn bộ của thử khôi phục sẽ báo thiếu chừng nào chúng còn đó. Thử khôi phục khi ấy không đạt, và nơi nhận ra khỏi lịch sao lưu tự động cho tới khi có người tự dời tệp. Dời sang `Cho-xoa` tránh được việc này mà không phải sửa phần thử khôi phục (FR-019).
  - Dời không được: đi đường của mục trên (bỏ cả thư mục nhớ ở lượt đó, báo kèm việc cần làm).
- **Lượt chép bắt đầu đúng lúc sổ mục lục đang OCR**: chữ đọc mới của tài liệu loại không chép không bao giờ được ghi vào phần được chép, kể cả trong chốc lát. Vì vậy không có kẽ hở thời gian cho chữ đọc mới.
- **Chưa có thư mục nhớ, hay máy không có bộ OCR**: mọi thứ chạy như cũ, không báo lỗi.
  - Thư mục nhớ chưa có hay không có gì thì bước trước lượt chép bỏ qua phần chữ nhớ: không xét sổ, không đọc tệp nào, không lời báo.
  - Thư mục nhớ có tệp mà **chưa có sổ mục lục** là trường hợp riêng: thiếu thông tin để xếp. Không chuyển tệp nào, vì chuyển rồi thì không quay lại. Cả thư mục nhớ không được chép ở lượt đó, và lời của lượt ghi lý do.
    - Lời có việc cần làm: máy chủ tự xếp ở lượt sau khi sổ đã có; chưa nên thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.
    - Hệ quả giống mục "Bước trước lượt chép không bảo đảm được quy tắc": nếu có người thử khôi phục ngay sau lượt đó, nơi nhận có thể tạm ra khỏi lịch tự động.
    - Trường hợp này tự hết khi sổ có.

    (Sửa theo analyze F1.)

  (Thêm theo checklist CHK028.)
- **Máy không có công cụ chép của sao lưu**: bài kiểm chứng minh vẫn chạy (User Story 1, kịch bản 3). Bài kiểm thêm dùng công cụ chép thật (FR-028) thì được bỏ qua ở máy không có công cụ, nhưng không phải là bằng chứng duy nhất; kết quả của nó trên máy đó ghi **CHƯA XÁC MINH**.

## Requirements *(mandatory)*

### Functional Requirements

**Chứng minh trước (User Story 1)**

- **FR-001**: Phải có một bài kiểm tự động trên dữ liệu mẫu trong thư mục tạm. Bài dùng thợ OCR giả theo mẫu `tests/test_tai_lieu.py:319-342` (không nạp mô hình). Bài xét theo đúng luật chép hiện hành cho **từng nơi nhận** (cloud, ổ ngoài) xem tệp nào sẽ được chép, rồi tìm chữ đánh dấu trong **nội dung** các tệp đó. Bài phải có bên đối chứng (tài liệu thường mà chữ được phép đi theo) để chứng minh bài thấy được thư mục nhớ.
- **FR-002**: "Tài liệu loại không được chép" được xác định bằng đúng cách phân loại đang dùng cho bản chụp sổ mục lục (`khong_vao_anh`): kho mật; tên tệp hay tên một thư mục chứa nó giống bí mật, theo cùng danh sách và cùng cách bỏ dấu. Không lập một danh sách hay một luật thứ hai.
- **FR-003**: Bài kiểm ở FR-001 phải chạy được (không bị bỏ qua) trên máy không có công cụ chép của sao lưu, như máy phát triển này, và phải chạy trong bộ kiểm chung `python van-phong/test_server.py`.
- **FR-004**: Nếu chỗ hở có thật thì bài kiểm ở FR-001 phải **HỎNG trên `origin/main` 792ab5e** và **ĐẠT trên commit cuối** của bản sửa, có lệnh và đầu ra làm bằng chứng.

**Vá chỗ hở (User Story 2, chỉ khi chỗ hở có thật)**

- **FR-005**: Cloud: không tệp nào mà cloud chép được chứa chữ OCR của tài liệu trong kho mật hay tài liệu tên giống bí mật.
- **FR-006**: Ổ ngoài: không tệp nào mà ổ ngoài chép được chứa chữ OCR của tài liệu tên giống bí mật. Với tài liệu kho mật, bản này áp cùng mức với `khong_vao_anh`: ổ ngoài cũng không mang chữ OCR của chúng (đã chốt ở Clarifications 2026-11-23).
- **FR-007**: Tài liệu thường: chữ nhớ vẫn đi theo sao lưu như hôm nay, vẫn chỉ OCR một lần cho mỗi nội dung, kể cả sau khi máy chủ khởi động lại. Không bớt và không thêm gì vào phần được chép cho loại này, trừ ba trường hợp đã nêu: mức chặt hơn khi cùng nội dung (FR-008); tệp nhớ không gắn được với tài liệu nào (FR-012); và lượt chép mà bước trước lượt chép không bảo đảm được quy tắc, khi đó cả thư mục nhớ không được chép ở riêng lượt đó (FR-011).
- **FR-008**: Chữ của tài liệu loại không được chép vẫn được nhớ trên máy chủ, ở chỗ mà không nơi nhận nào chép, để không phải OCR lại sau khi máy chủ khởi động lại. Chữ đó không bao giờ được ghi vào phần được chép, kể cả tạm thời. Cùng một nội dung mà vừa thuộc chỗ được chép vừa thuộc chỗ không được chép thì áp mức chặt hơn.
- **FR-009**: Ngay trước mỗi lượt chép, ở cả cloud và ổ ngoài, mọi chữ nhớ thuộc tài liệu loại không được chép đã phải nằm ngoài phần nơi nhận đó sẽ chép. Chữ nhớ thuộc tài liệu nào thì tính theo những gì máy chủ đã ghi trong sổ mục lục và sổ phiên bản Drive đúng lúc bước này chạy; không buộc quét lại cả kho trước mỗi lượt (ngang mức bản chụp sổ mục lục). Một chữ nhớ chỉ được ở lại phần được chép khi lúc đó máy chủ biết ít nhất một tài liệu có đúng nội dung ấy và mọi tài liệu như vậy đều thuộc loại nơi nhận đó được chép; chữ nhớ không gắn được với tài liệu nào thì theo FR-012. Điều này gồm cả tài liệu đã đổi chỗ, đổi tên sau khi được đọc, và chữ đọc qua bản chép mang tên mã băm. Cách phân loại là cách của FR-002. Làm thế nào và móc vào đâu thì plan chọn.
- **FR-010**: Chỗ giữ chữ của tài liệu loại không được chép **không được rộng hơn** chỗ đang giữ hôm nay (`Luu-tru\_Drive-ban\ocr-nho`). Cụ thể, chỗ đó không bị sổ mục lục quét thành tài liệu, không được đồng bộ ra máy nào, không nằm trong thư mục nhân viên hay `Chung`, và không nằm trong vùng mà Claude ở chế độ "hỏi hệ thống" được phép đọc.
- **FR-011**: Khi bước trước lượt chép không bảo đảm được FR-009 thì lượt chép đó không được mang theo chữ của tài liệu loại không được chép, và lỗi được báo bằng tiếng Việt qua kênh báo lỗi sao lưu đang có. Không thêm màn hình, nút hay kênh báo mới.

**Chữ đã nhớ từ trước (User Story 3, chỉ khi chỗ hở có thật)**

- **FR-012**: Tệp nhớ ghi trước bản sửa được xử lý theo FR-009, chậm nhất trước lượt chép đầu tiên sau bản sửa. Tệp nhớ mà lúc bước trước lượt chép chạy máy chủ không gắn được với tài liệu nào (tài liệu đã xoá, chưa vào sổ, hay bị sổ mục lục bỏ khỏi sổ vì tên giống bí mật) thì coi như thuộc loại không được chép ở cả hai nơi. Luật này áp cho mọi lượt chép, không riêng tệp nhớ ghi trước bản sửa. Sau đó nếu máy chủ biết tệp nhớ ấy thuộc một tài liệu thường thì không bắt buộc đưa nó trở lại phần được chép. Chữ nhớ của tài liệu thường từ trước vẫn dùng được.
  - "Tệp nhớ" là tệp do máy chủ ghi theo đúng mẫu tên của chữ nhớ. Mọi thứ khác nằm trong thư mục nhớ là **tệp lạ**. Không biết tệp lạ chứa gì, nên tệp lạ không được chép ở lượt nào. Máy chủ dời chúng sang `_DAU-NAO\Cho-xoa` kèm lý do, không xoá, đúng cách dọn của dự án.
    - Ở đó chúng không còn trong phạm vi sao lưu, và không làm thử khôi phục báo thiếu.
    - Lượt chép ghi số tệp đã dời, không ghi tên.
    - Dời không được thì cả thư mục nhớ không được chép ở lượt đó (FR-011).

    (Thêm theo checklist CHK006; sửa theo analyze F1.)
- **FR-013**: Không xoá và không sửa tài liệu gốc nào. Chữ nhớ được ưu tiên giữ lại trên máy chủ, ở chỗ không chép, thay vì xoá.
  - Chỉ được xoá một tệp nhớ khi nó không đọc ra được (hỏng, hay ghi dở) **và** chữ của nó không được ở lại phần được chép.
  - Tệp lạ không bao giờ bị xoá, chỉ được dời sang `_DAU-NAO\Cho-xoa` kèm lý do (sửa theo analyze F1).
  - Chỗ giữ chữ không được chép mà hỏng thì đổi tên để riêng (vẫn ở chỗ không chép), không xoá.

  (Thêm theo checklist CHK014.)
- **FR-014**: Không chạy lệnh xoá hay sửa nào lên nơi nhận sao lưu. Các bản tệp nhớ có thể đã lên cloud hay ổ ngoài từ trước bản sửa được ghi vào báo cáo là **CHỜ ANH QUYẾT**, không tự dọn.

**Trường hợp chỗ hở không có thật**

- **FR-015**: Nếu bài kiểm ở FR-001 cho thấy chỗ hở không có thật: không sửa mã sản phẩm. Vẫn giữ bài kiểm, bài này ĐẠT trên `origin/main` 792ab5e, kèm lời giải thích cụ thể vì sao chỗ hở không có. Cập nhật sổ: `PROGRESS.md`, `TASKS.md`, và dòng B7 trong sổ bước do điều phối ghi.

**Giới hạn bắt buộc (chép đủ mục 3 đề bài)**

- **FR-016**: KHÔNG đổi bốn hằng phạm vi chép `BK_LOC`, `BK_TAI_TAO`, `BK_LOC_CLOUD`, `SENS`, vì đổi phạm vi chép phải được anh Cường duyệt. Phải tìm cách sửa không đụng các hằng này. Nếu cách đúng duy nhất là đổi chúng thì dừng ở bài kiểm hỏng, báo cáo, ghi **CHỜ ANH DUYỆT**, và không sửa.
- **FR-017**: Không chạy công cụ chép với remote sao lưu thật (`saoluu`, `saoluu-ma`). Không đụng kho thật, máy Host, Drive thật, Apps Script. Không cài gì vào Python của máy.
- **FR-018**: Không đổi cách OCR đọc, số trang đọc, nhãn "Chỉ đọc một phần", hay chữ mà sổ mục lục nhận được từ OCR.
- **FR-019**: Không sửa `cong-cu/drive-chuan-bi/*` (đang chờ anh Cường chọn bản Thu hồi). Không sửa phần thử khôi phục trong `thu_kho.py` (nhánh `de-xuat/toan-ven-tich-hop` 96d723e chưa vào main).
- **FR-020**: Dựng trên `origin/main` mới nhất sau `git fetch`. Phần sửa `PROGRESS.md`, `TASKS.md`, `docs/KIEN-TRUC.md` giữ gọn, vì nhánh `de-xuat/toan-ven-tich-hop` cũng sửa ba tệp này. Không tự ghép hai nhánh.
- **FR-021**: Không mở PR, không gộp, không push. Không thêm tính năng, không đổi giao diện, không mở vòng rà soát ngoài phạm vi này. Câu hỏi nào cần anh Cường quyết thì ghi vào mục "Chờ anh quyết" của `SO-BUOC.md`, không tự trả lời thay.

**Tài liệu, rà an ninh, bằng chứng**

- **FR-022**: Phạm vi tệp dự kiến (plan chốt): `van-phong/thienkhu/ocr.py`; `van-phong/thienkhu/tai_lieu.py`; `van-phong/thienkhu/may_chu/tai_lieu.py`; `van-phong/thienkhu/may_chu/sao_luu.py` (chỉ khi cần móc vào bước trước mỗi lượt chép); `tests/` (bài mới; thêm mẫu chữ nhớ OCR vào `tests/test_sao_luu_that.py`, bắt buộc theo FR-028); `docs/KIEN-TRUC.md`; `docs/PHUC-HOI-HOST.md`; `PROGRESS.md`; `TASKS.md`. Tệp ngoài danh sách này chỉ được sửa khi plan nêu lý do.
- **FR-023**: Bảng phân loại trong `docs/PHUC-HOI-HOST.md` phải nói rõ chữ nhớ OCR nằm ở đâu, phần nào được chép, được chép tới nơi nào, và phần nào không được chép. Dòng cho chữ nhớ của tài liệu thường ghi theo mặc định của FR-007 (được chép như hôm nay). Xếp cả thư mục nhớ vào loại "dựng lại được: không chép" là **CHỜ ANH CƯỜNG QUYẾT** (Clarifications 2026-11-23); chưa có quyết định thì không làm.
- **FR-024**: Trước khi báo xong phải rà theo `docs/ky-nang-dev/security-review/SKILL.md`, vì đổi chỗ này là đổi dữ liệu được đưa lên mạng. Kết quả rà ghi trong báo cáo.
- **FR-025**: Bằng chứng để bước được tính đủ: bài kiểm mới HỎNG trên `origin/main` và ĐẠT trên commit cuối (hoặc ĐẠT trên `origin/main` kèm lý do, theo FR-015); `python van-phong/src/build.py --check` khớp; `python van-phong/test_server.py` có mã thoát 0, kèm số bài chạy, đạt, bỏ qua và lý do bỏ qua. Phần cần công cụ chép thật thì theo FR-028. Phần chỉ chạy trên dữ liệu mẫu phải ghi rõ là chạy trên dữ liệu mẫu. Trạng thái trên máy Host ghi **CHƯA XÁC MINH**.
- **FR-026**: Báo cáo dùng đúng các mức của Quy tắc 2. Bản sửa chạy trên dữ liệu mẫu là **ĐÃ KIỂM THỬ**, không phải **ĐÃ TRIỂN KHAI**. Việc máy Host đang có hay không có tệp nhớ thuộc loại không được chép là **CHƯA XÁC MINH**.
- **FR-028**: Bằng chứng cần công cụ chép thật (Clarifications 2026-11-23). (a) Thêm mẫu chữ nhớ OCR vào `tests/test_sao_luu_that.py`, theo đúng bảng phân loại đã cập nhật ở FR-023: một tệp nhớ của tài liệu thường (được chép) và tệp nhớ của tài liệu loại không được chép (không nơi nào chép). Bài này tự bỏ qua trên máy không có công cụ chép. (b) Chạy `python cong-cu/dien-tap-phuc-hoi.py` trên dữ liệu mẫu, thư mục riêng, và cập nhật mục "Đã chứng minh" của `docs/PHUC-HOI-HOST.md`. Máy không có công cụ chép thì không cài, không tìm đường khác: ghi **CHƯA XÁC MINH** kèm lý do cho cả (a) và (b), và nêu trong báo cáo là điều kiện còn thiếu trước khi gộp. Không chạy diễn tập trỏ vào kho thật.

**Việc phụ (User Story 4)**

- **FR-027**: Dựng **một** môi trường Python riêng, nằm ngoài repo, trong thư mục tạm của worker thực hiện. Chỉ cài `pypdf==7.1.0`. Dùng Python của môi trường đó chạy `test_doc_mot_phan`, `test_tai_lieu`, `test_khoi_phuc`. Ghi số bài chạy, đạt, hỏng, bỏ qua kèm đầu ra. Bài hỏng chỉ ghi nhận, không sửa, trừ khi đúng là chỗ hở của FR-005 đến FR-009. Cài bị chặn hay không dựng được môi trường thì không tìm đường khác, ghi **CHƯA XÁC MINH** kèm lý do.

### Key Entities *(include if feature involves data)*

- **Chữ nhớ OCR**: kết quả một lần đọc chữ bằng OCR, gắn với nội dung tệp gốc (mã băm SHA-256), số trang đã xin đọc và bộ đọc. Mỗi chữ nhớ gồm chữ đọc được và số trang thật sự đã đọc. Hôm nay nó nằm ở hai chỗ: bộ nhớ của máy chủ (mất khi khởi động lại) và thư mục nhớ trên đĩa. Một chữ nhớ có thể thuộc nhiều tài liệu nếu các tài liệu đó cùng nội dung.
- **Tài liệu gốc**: tệp mà sổ mục lục, sổ phiên bản Drive hay kho tri thức đưa đi OCR. Tài liệu có đường dẫn trong kho, có khu (chung, riêng, lưu trữ, mật, Drive...) và có mã băm nội dung. Từ đường dẫn và khu suy ra loại chép.
- **Loại chép của tài liệu**: (a) chép tới mọi nơi nhận; (b) không chép lên cloud, có chép ra ổ ngoài (kho mật); (c) không chép tới nơi nào (tên giống bí mật). Cách phân loại là cách của `khong_vao_anh`.
- **Nơi nhận sao lưu**: cloud (remote mã hoá trên Google Drive) và ổ ngoài. Mỗi nơi có bộ luật chép riêng; cloud bỏ thêm kho mật và mã băm mật khẩu Bàn Việc.
- **Lượt chép và bước trước lượt chép**: mỗi lượt sao lưu tới một nơi nhận. Ngay trước lượt chép, máy chủ đang chụp sổ mục lục và gỡ chữ của tài liệu loại không chép khỏi bản chụp. Bản sửa phải bảo đảm quy tắc tương tự cho chữ nhớ OCR.
- **Sổ mục lục**: biết đường dẫn và khu của mọi tài liệu nó đã đọc. Đây là nguồn để biết một tài liệu thuộc loại chép nào. Mã băm nó giữ là SHA-1, khác loại với SHA-256 trong tên tệp nhớ, nên không so thẳng được (Clarifications 2026-11-23). Muốn biết một tệp nhớ thuộc tài liệu nào thì phải tính SHA-256 của tài liệu theo đường dẫn sổ biết, hoặc ghi lại mối nối lúc đọc; plan chọn. Mối nối nào ghi ra đĩa mà nhắc tới đường dẫn hay tên của tài liệu loại không được chép thì cũng nằm ở chỗ không nơi nhận nào chép, như bản chụp sổ mục lục đã gỡ cả dòng của các tài liệu đó (`van-phong/thienkhu/tai_lieu.py:232-253`).
- **Sổ phiên bản Drive**: với từng phiên bản của tài liệu kéo từ Drive, giữ sẵn SHA-256 của tệp, tên lúc đó và các chỗ từng nằm. Đây là nguồn nối cho chữ đọc qua bản chép mang tên mã băm.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Trên kho mẫu, bài kiểm chứng minh cho kết quả rõ ràng trên bản 792ab5e: HỎNG nếu chỗ hở có thật, hoặc ĐẠT kèm lý do. Trên commit cuối của bản sửa thì ĐẠT. Kết quả có lệnh và đầu ra làm bằng chứng.
- **SC-002**: Trên kho mẫu sau bản sửa, có **0** tệp trong phần cloud sẽ chép chứa chữ OCR của tài liệu kho mật hay tài liệu tên giống bí mật, và **0** tệp trong phần ổ ngoài sẽ chép chứa chữ OCR của tài liệu tên giống bí mật hay tài liệu kho mật.
- **SC-003**: Trên kho mẫu, chữ OCR của tài liệu thường vẫn có trong phần được chép (bên đối chứng đúng). Đọc lại một tài liệu đã OCR, thường hay loại không được chép, sau khi máy chủ khởi động lại thì có **0** lần OCR thêm.
- **SC-004**: Trên kho mẫu có tệp nhớ ghi theo cách của bản 792ab5e, sau bước trước lượt chép đầu tiên của bản sửa thì **100%** tệp nhớ thuộc tài liệu loại không được chép hay không rõ nguồn nằm ngoài phần nơi nhận bị cấm sẽ chép.
- **SC-005**: Bài kiểm chứng minh chạy và cho kết quả, không bị bỏ qua, trên máy phát triển không có công cụ chép của sao lưu.
- **SC-006**: Bộ kiểm chung có mã thoát 0, ghi số bài chạy, đạt, bỏ qua và lý do bỏ qua. Bản dựng trang khớp với mã nguồn. Bốn hằng phạm vi chép đổi **0** dòng.
- **SC-007**: Có **0** lệnh nào chạy với remote sao lưu thật, kho thật, máy Host, Drive thật hay Apps Script. Có **0** gói nào được cài vào Python của máy.
- **SC-008**: Việc phụ có kết quả cho đủ ba bộ kiểm (số bài chạy, đạt, hỏng, bỏ qua kèm đầu ra), hoặc ghi CHƯA XÁC MINH kèm lý do.
- **SC-009**: Bộ kiểm chạy bằng công cụ chép thật có mẫu chữ nhớ OCR (FR-028). Bài đó và diễn tập phục hồi mỗi thứ có một trong hai: kết quả chạy kèm đầu ra, hoặc dòng CHƯA XÁC MINH kèm lý do (máy không có công cụ chép).

## Assumptions

- **Ổ ngoài và tài liệu kho mật (đã chốt ở Clarifications 2026-11-23)**: ổ ngoài có nhận chính tài liệu kho mật, nên chép chữ OCR của chúng ra ổ ngoài không lộ thêm gì. Dù vậy bản này **không** chép, để ngang mức `khong_vao_anh`: bản chụp sổ mục lục hôm nay cũng bỏ chữ kho mật cho cả hai nơi nhận. Cách này dùng chung một luật cho hai nơi và không cần đặt tệp hệ thống vào kho mật. Cái giá duy nhất: dựng lại máy chủ từ ổ ngoài thì bản scan kho mật phải OCR lại, chừng 15 giây một trang theo số đo trên máy Host ngày 23/11/2026, máy tự làm. Lựa chọn này chỉ làm bớt dữ liệu ra ổ ngoài, không đụng dữ liệu lên mạng.
- **Mức chặt hơn thắng khi cùng nội dung**: chữ nhớ không biết bản thường của cùng nội dung có còn ở chỗ được chép tới lượt chép sau không (có thể bị xoá hay chuyển). Vì vậy áp mức chặt hơn. Cái giá: dựng lại từ bản sao lưu thì có thể phải OCR lại tài liệu thường có cùng nội dung.
- **Tệp nhớ không rõ nguồn coi như không được chép**: chữ nhớ là thứ dựng lại được bằng cách OCR lại, nên bớt nó khỏi bản sao lưu chỉ tốn thời gian đọc lại, không mất dữ liệu.
- **Các loại "không chép" khác** của luật sao lưu (thứ dựng lại được, tệp tạm, thư mục hệ thống, mã trong `_DAU-NAO`) không phải tài liệu mà sổ mục lục đưa đi OCR, nên không có chữ OCR. Plan kiểm lại giả định này. Thấy khác thì ghi lại, không tự mở rộng phạm vi.
- **Cloud được mã hoá không đổi quy tắc**: bản chụp sổ mục lục cũng bị gỡ chữ dù cloud được mã hoá. Chữ nhớ OCR áp cùng quy tắc.
- **Tình trạng trên máy Host là CHƯA XÁC MINH**: theo `docs/PHUC-HOI-HOST.md`, đo ngày 21/11/2026, `Luu-tru\Mat` đang trống, và sổ có 2 tài liệu, không cái nào thuộc kho mật hay tên giống bí mật. Theo PROJECT_CONTEXT.md mục 7, sao lưu mã hoá chưa có cấu hình đích và khoá hoàn chỉnh. Vì vậy có thể chưa có chữ nhớ nào thuộc loại không được chép đã lên nơi nhận, nhưng điều này chưa được kiểm trên máy Host.
- **Môi trường phát triển**: máy này không có công cụ chép của sao lưu và không có thư viện đọc PDF (đo ngày 23/11/2026). Bài kiểm chứng minh vì vậy không được dựa vào công cụ chép thật. Bài thêm vào `tests/test_sao_luu_that.py` (bắt buộc viết, FR-028) sẽ bị bỏ qua ở đây và chỉ là bằng chứng bổ sung; diễn tập phục hồi cũng không chạy được ở đây. Cả hai ghi **CHƯA XÁC MINH** cho tới khi chạy trên máy có công cụ chép.
- **Không thêm tính năng**: không thêm màn hình, nút, cấu hình hay kênh báo mới. Lỗi, nếu có, báo qua kênh báo lỗi sao lưu đang có.

### Ngoài phạm vi: chỉ ghi nhận, không làm (Quy tắc 1)

- **Bản chép tên mã băm của tài liệu Drive tên giống bí mật** (sổ phiên bản `Luu-tru\_Drive-ban\<2 ký tự>\<mã băm><đuôi>`): đọc `van-phong/thienkhu/phong/drive.py` và `van-phong/thienkhu/phien_ban.py` không thấy chỗ nào xét tên giống bí mật. Bản chép này mang tên mã băm nên luật tên giống bí mật không bắt được, và có thể **cả tệp** đi theo sao lưu. Đây là SUY LUẬN, **CHƯA XÁC MINH**, nằm ngoài B7. Ghi vào "Chờ anh quyết".
- **Ai đọc được chữ nhớ OCR trên máy chủ**: chỗ nhớ hôm nay nằm trong `Luu-tru`. Hàng rào đọc của Claude khi mở trong kho cấm đọc `Luu-tru\Mat` nhưng có thể không cấm `Luu-tru\_Drive-ban`, nên chữ của tài liệu kho mật có thể đọc được qua đường này. Đây là SUY LUẬN, **CHƯA XÁC MINH**, nằm ngoài B7. Bản sửa chỉ bắt buộc không làm rộng hơn (FR-010). Ghi vào "Chờ anh quyết".
- **Dọn các bản tệp nhớ đã lên cloud hay ổ ngoài trước bản sửa**: cần lệnh xoá trên nơi nhận sao lưu, mà CLAUDE.md cấm. **CHỜ ANH QUYẾT** (FR-014).
- **Khoảng hở tới một nhịp quét của sổ mục lục** (Clarifications 2026-11-23): tài liệu vừa chuyển vào kho mật hay vừa đổi sang tên giống bí mật mà sổ mục lục chưa quét lại thì lượt chép bắt đầu đúng lúc đó vẫn có thể mang chữ OCR đã nhớ từ lúc nó còn là tài liệu thường. Bản chụp sổ mục lục hôm nay có đúng khoảng hở này, và các lượt chép trước đã được phép mang chữ đó. Làm chặt hơn (quét lại kho ngay trước mỗi lượt chép) là cải tiến ngoài B7: chỉ ghi nhận.
- **Ổ ngoài mang theo chữ OCR của tài liệu kho mật** (Clarifications 2026-11-23): ổ ngoài được nhận chính tài liệu kho mật nên có thể cho nó mang cả chữ OCR, đỡ phải OCR lại khi dựng lại máy chủ từ ổ ngoài. Đây là mở rộng ngoài mức tối thiểu của đề bài: chỉ ghi nhận.
- **Bỏ cả thư mục nhớ chữ OCR khỏi mọi bản sao lưu** (Clarifications 2026-11-23): coi chữ nhớ là thứ dựng lại được như loại B của bảng phân loại. Bản vá sẽ gọn hơn và không còn chữ OCR nào đi theo sao lưu; đổi lại, dựng lại máy chủ xong phải OCR lại mọi bản scan. Đây là đổi dữ liệu đi theo bản sao lưu: **CHỜ ANH CƯỜNG QUYẾT**, đã ghi sổ B7. Chưa có quyết định thì B7 làm theo FR-007.
