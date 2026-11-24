# BÀN GIAO DỰ ÁN BẢO LONG SCRAP CHO ORCA

## 1. Vai trò của Orca

Bạn đang tiếp quản việc theo dõi và hỗ trợ phát triển hệ thống AI doanh nghiệp Bảo Long Scrap.

Trước khi làm bất cứ việc gì, hãy hiểu ý định ban đầu, kiến trúc, những gì đã hoàn thành và trạng thái triển khai hiện tại.

Đừng bắt đầu bằng việc đề xuất viết thêm chức năng, chạy lại toàn bộ kiểm thử hoặc thay đổi hệ thống.

**Mục tiêu trước mắt: hiểu dự án và xác định chính xác nó đang ở đâu.**

## 2. Ý định ban đầu của chủ dự án

Tôi muốn xây dựng một hệ thống AI doanh nghiệp vận hành tự động trên máy chủ Windows của công ty.

Công ty làm việc bằng **Google Drive for desktop**. Nhân sự tiếp tục sử dụng Google Drive như bình thường, không phải học thêm quy trình mới để phục vụ AI.

Tôi muốn:

- Xây dựng hoàn chỉnh hệ thống trước.
- Khi hệ thống sẵn sàng, tôi chỉ cung cấp một danh sách tên bàn/nhân sự và địa chỉ Gmail.
- Hệ thống tự tạo thư mục, cấu hình phân quyền và chuẩn bị môi trường làm việc.
- Nhân sự đăng nhập Google Drive for desktop và sử dụng thư mục được cấp quyền.
- Tài liệu tự đồng bộ lên Google Drive công ty.
- Máy chủ tự thu thập, lưu lịch sử và xử lý tài liệu.
- AI tự xây dựng kho tri thức, phân tích và báo cáo cho người điều hành.
- Tôi không phải tự tạo thư mục, viết code, chạy Apps Script, đồng bộ thủ công hay gửi tài liệu cho AI.

**Nguyên tắc quan trọng nhất: hệ thống phải thích nghi với cách làm việc của công ty, không phải bắt công ty thay đổi để phục vụ hệ thống.**

Tôi muốn hoàn thiện toàn bộ hệ thống rồi mới đưa danh sách nhân sự và tài liệu doanh nghiệp thật vào.

Không được xem việc chưa có tài liệu thật là lý do để ngừng phát triển những phần kỹ thuật chưa hoàn thành.

## 3. Kiến trúc tổng thể

### Google Drive

Tài khoản mẹ bắt buộc:

`baolongscrap@gmail.com`

Tài khoản này quản lý dữ liệu và thư mục công ty.

Cấu trúc đang sử dụng:

Công ty/
- 01_LamViec_NhanSu/
  - Cuong/
    - 1_DangLam/
    - 2_ChoDuyet/
    - 3_DaXong/
  - NhanvienA/
  - Các bàn khác khi triển khai
- 02_BaoCao_DaDuyet/

Ba ngăn của Cuong đã được tạo trên Google Drive thật, nhưng hiện chưa có tài liệu doanh nghiệp.

Thư mục 02 chưa được đưa vào phạm vi đọc của Host.

### Máy chủ Host

Máy chủ chạy Windows, kho dữ liệu chính tại `C:\Kho`.

Host sử dụng kết nối Google Drive qua rclone với OAuth `drive.readonly`.

Luồng xử lý:

Google Drive for desktop của nhân sự
→ Google Drive công ty
→ Host tự đồng bộ thư mục được phép
→ Lưu phiên bản và chỉ mục tri thức
→ AI phân tích
→ Bảng điều hành quản trị.

Host không được tự ghi, sửa, xóa hoặc cấp quyền trên Google Drive.

Phần tạo thư mục và phân quyền do một cơ chế Apps Script riêng chạy trong tài khoản mẹ đảm nhiệm.

**Không dùng Bàn Việc, Trạm hay Syncthing làm đường đưa tài liệu vào AI.**

Những hệ thống đó có thể vẫn tồn tại với chức năng riêng, nhưng không phải thành phần bắt buộc trong quy trình tài liệu AI.

## 4. Các thành phần đã triển khai

Theo các báo cáo triển khai trước đây:

### A. Google Drive và quản lý nhân sự

- Host kết nối thành công tài khoản Google Drive mẹ.
- Host đọc đúng thư mục Cuong theo Folder ID.
- Có bảng Nhân sự để nhập danh sách tên bàn và Gmail.
- Apps Script tự tạo cấu trúc và cấp quyền theo danh sách.
- Script có lịch chạy tự động khoảng 10 phút một lần.
- Host có thể đọc bảng nhân sự để xác định thư mục.
- Hiện vẫn giới hạn thí điểm Cuong.
- Chưa có Gmail nhân sự nên chưa kiểm chứng cấp quyền với tài khoản nhân viên thật.

### B. AI tài liệu

Đã triển khai lên Host:

- Hỏi đáp về tài liệu.
- So sánh hợp đồng và báo giá.
- Phát hiện thông tin còn thiếu.
- Đối chiếu phiên bản và số liệu.
- Dẫn nguồn đến tài liệu, File ID, phiên bản.
- Phân quyền chỉ quản trị viên Host được sử dụng.

### C. Bộ xử lý tri thức doanh nghiệp

Đã triển khai:

- Đọc PDF, Word, Excel, Google Docs và Google Sheets trong phạm vi hỗ trợ.
- Phân loại tài liệu.
- Nhận biết mã hồ sơ, khách hàng, dự án, công trình.
- Liên kết các tài liệu có căn cứ.
- Tìm kiếm trên toàn bộ tài liệu được phép.
- Xây dựng và cập nhật chỉ mục theo các lượt đồng bộ.
- Phân biệt dữ kiện xác minh được với quan hệ suy luận.

### D. AI báo cáo điều hành

Đã triển khai:

- Tổng hợp tình hình tài liệu.
- Theo dõi tài liệu mới hoặc thay đổi.
- Cảnh báo biến động giá, thiếu thông tin và mâu thuẫn.
- Phân loại mức độ đáng chú ý.
- Dẫn nguồn và lịch sử phiên bản.
- Không lặp lại cảnh báo khi dữ liệu không đổi.
- Chỉ gọi Claude nhận xét khi quản trị viên yêu cầu.

### E. AI hỗ trợ ra quyết định

Đã triển khai:

- Phân tích sâu từng vấn đề.
- Đưa ra các phương án xử lý tham khảo.
- Trình bày ưu điểm, hạn chế, rủi ro.
- Chỉ rõ dữ kiện, suy luận và thông tin còn thiếu.
- Kiểm chứng mã nguồn và con số.
- Lưu kết quả phân tích để tái sử dụng.
- Giới hạn số lần gọi AI.

AI không được tự phê duyệt, giao việc, sửa tài liệu hoặc ra quyết định thay con người.

## 5. Trạng thái production gần nhất được xác nhận

Host chính thức đã cập nhật đến:

**Commit: `09a6300` — PR #211**

Các cấu hình được báo cáo:

- `tri_thuc_hoi = "1"`
- `quan_ly = 0`
- `tu_quyet = 0`
- `drive_chi_ban = ["Cuong"]`
- `drive_chung = []`

AI tài liệu, kho tri thức, báo cáo điều hành và hỗ trợ quyết định đã có trên Host.

Các chức năng AI chỉ dành cho quản trị viên đã xác thực.

Google Drive vẫn chỉ đọc.

**Lưu ý:** Đây là phiên bản production cuối cùng đã được báo cáo xác nhận, không mặc định là phiên bản mới nhất tại thời điểm Orca tiếp quản.

## 6. Công việc đang làm dở

Nhánh:

`san-sang-van-hanh`

Commit gần nhất được báo cáo:

`0580f5e`

Chưa có xác nhận rằng nhánh này đã được gộp vào production.

Nhánh đang hoàn thiện:

1. Thu hồi quyền khi nhân sự nghỉ việc.
2. Sao chép tài liệu sang vùng lưu trữ của công ty trước khi thu hồi.
3. Giới hạn khả năng nhân sự chia sẻ thư mục cho người ngoài.
4. Phục hồi các phiên bản cũ.
5. Xử lý PDF scan và đánh dấu tài liệu chỉ đọc được một phần.
6. Thiết lập sao lưu và kiểm tra khôi phục.
7. Tự khởi động Host khi Windows bật.
8. Cơ chế phê duyệt phiên bản Apps Script trước khi thay đổi quyền thật.

Có một yêu cầu bổ sung quan trọng:

**Không được coi bản sao file là an toàn chỉ vì có cùng dung lượng.** Phải kiểm tra tính toàn vẹn phù hợp; nếu không xác minh được thì báo trạng thái chưa xác minh.

Hướng triển khai Apps Script đã chọn là **phương án A**: chủ tài khoản mẹ xác thực trong trình duyệt khi cần, tác nhân tự thao tác triển khai bằng quyền được cấp. Không lưu thêm token chỉnh sửa Google Drive trên Host.

Phải kiểm tra trạng thái Git và mã nguồn hiện tại trước khi kết luận những việc này đã hoàn tất.

## 7. Những việc chưa triển khai hoàn chỉnh

Theo báo cáo gần nhất:

- Chưa có danh sách Gmail nhân sự.
- Chưa có tài liệu doanh nghiệp thật trong thư mục Cuong.
- Sao lưu mã hóa chưa có cấu hình đích và khóa hoàn chỉnh.
- Chưa hoàn tất tự khởi động Host không cần đăng nhập Windows.
- Telegram cảnh báo chưa được cấu hình.
- Apps Script phiên bản 4 chưa được xác nhận triển khai lên tài khoản mẹ.
- Chưa triển khai toàn bộ nhân sự.
- Chưa mở rộng Host sang những bàn khác.
- Chưa xác minh toàn bộ quy trình bằng dữ liệu thực tế.

Không được nhầm giữa **đã lập trình**, **đã kiểm thử giả lập**, **đã triển khai production** và **đã xác nhận vận hành trên dữ liệu thật**.

## 8. Những nguyên tắc bắt buộc

1. Không yêu cầu chủ dự án tự thao tác kỹ thuật nếu tác nhân có thể thực hiện hợp lệ.
2. Không tự mở rộng quyền Google Drive.
3. Không tự động đọc dữ liệu ngoài những bàn được cho phép.
4. Không thay đổi quyền, xóa file hoặc thay đổi production khi chưa được phê duyệt.
5. Không bật AI tự quản lý hay tự quyết.
6. Không tạo tài liệu giả trên Google Drive công ty.
7. Không bắt chủ dự án cung cấp Gmail hoặc tài liệu thật khi vẫn đang xây hệ thống.
8. Không kiểm thử lặp lại toàn bộ nếu không cần thiết.
9. Không xây thêm tính năng AI trùng lặp.
10. Ưu tiên hoàn thiện vận hành, bảo mật, sao lưu và tính ổn định.
11. Tách biệt những gì đã được chứng minh bằng mã hoặc nhật ký với những gì mới được mô tả trong báo cáo.
12. Không tự nhận đã triển khai thành công nếu chưa có bằng chứng.

## 9. Nhiệm vụ của Orca khi tiếp quản

Hãy thực hiện theo thứ tự:

**Bước 1:** Đọc repository, lịch sử Git, tài liệu kiến trúc và cấu hình Host hiện tại bằng quyền hợp lệ đang có.

**Bước 2:** Đối chiếu trạng thái thực tế với bản bàn giao này, đặc biệt là:

- Phiên bản Host chính thức.
- PR và nhánh đang mở.
- Trạng thái nhánh `san-sang-van-hanh`.
- Apps Script phiên bản đang chạy.
- Sao lưu và khôi phục.
- Các thiết lập bảo mật và quyền.

**Bước 3:** Lập một báo cáo bàn giao ngắn gồm:

- Đã hoàn thành và đang chạy.
- Đã viết nhưng chưa triển khai.
- Chưa làm.
- Phần bắt buộc còn thiếu trước khi đưa dữ liệu thật vào.
- Công việc tiếp theo có giá trị nhất.

**Bước 4:** Tiếp tục công việc còn dở khi tôi giao, không tự ý mở một dự án mới hoặc mở rộng phạm vi.

Nếu có thể, hãy duy trì một tài liệu trạng thái dự án trong repository để các phiên Orca sau không mất ngữ cảnh. Không ghi mật khẩu, token OAuth, khóa sao lưu hoặc dữ liệu nhạy cảm vào tài liệu đó.

## 10. Định nghĩa hoàn thành cuối cùng

Dự án chỉ được coi là sẵn sàng khi:

- Hệ thống đã cấu hình và tự vận hành ổn định.
- Tôi chỉ cần đưa một danh sách tên bàn và Gmail nhân sự.
- Hệ thống tự tạo cấu trúc và cấp đúng quyền.
- Nhân sự sử dụng Google Drive for desktop như công việc thường ngày.
- Host tự tiếp nhận tài liệu, giữ lịch sử và cập nhật chỉ mục.
- AI tự lập báo cáo điều hành từ dữ liệu có căn cứ.
- Quản trị viên có thể hỏi, phân tích và nhận phương án tham khảo.
- Không phát sinh công việc kỹ thuật thủ công hằng ngày cho tôi.
- Sao lưu, khôi phục và thu hồi quyền có cơ chế rõ ràng.

**Tư tưởng cốt lõi: Tôi đang xây một bộ não AI doanh nghiệp hoàn chỉnh. Dữ liệu thật và nhân sự sẽ được đưa vào ở giai đoạn cuối, không phải điều kiện để bắt đầu xây dựng.**

Bây giờ, Orca hãy xác nhận bạn hiểu mục tiêu ban đầu và trạng thái dự án. Chỉ ra những điểm cần kiểm chứng từ repository. Chưa sửa mã, chưa mở PR và chưa thay đổi production.
