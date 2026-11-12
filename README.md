# Thiên Khu

Mã nguồn và quy tắc của "Thiên Khu", bộ não điều phối kho giấy tờ `C:\Kho`.

- Quy tắc vận hành kho: [HUONG-DAN-DAU-NAO.md](HUONG-DAN-DAU-NAO.md)
- Hướng dẫn cho agent làm việc trong repo: [CLAUDE.md](CLAUDE.md)
- Trang "Thành Thiên Khu": thư mục `van-phong/`

## Chạy trang

```
pythonw C:\Kho\_DAU-NAO\van-phong\server.py
```

Mở `http://localhost:8765` để xem bản trực tiếp, thêm `#mo-phong` để xem bản mô phỏng.

## Sửa trang

Sửa trong `van-phong/src`, rồi dựng lại:

```
python van-phong/src/build.py
```

## Bố cục mã nguồn

- `van-phong/src/head.html`: tiêu đề, CSS và khung trang: thanh chỉ huy, sa bàn 3D kèm bản đồ nhỏ, cột hồ sơ, truyền lệnh, nhật ký và các danh sách bên dưới.
- `van-phong/src/s1.js`: dữ liệu (agent, công trình, trạng thái), giao diện (thẻ hồ sơ, danh sách, nhật ký) và phòng riêng của từng người.
- `van-phong/src/s2.js`: cảnh 3D trong Chính điện: sàn, tường, tháp, nhãn chữ, kho trung tâm, bàn điều phối, bảng tin, trạm sao lưu và cloud, két cookie, màn hình app, trạm sạc.
- `van-phong/src/s3.js`: thế giới trên mây, thành mẹ, Rồng Mây, các đảo phòng xếp xoắn ốc và lưới dẫn đường A*.
- `van-phong/src/s4.js`: người dùng (đi bộ, cưỡi mây), các agent, hồ sơ và hạc giấy, công việc của agent.
- `van-phong/src/s5.js`: lịch trong ngày và bước mô phỏng, ánh sáng và bầu trời theo giờ, camera, bản đồ nhỏ, thao tác, nói chuyện với Thiên Khu.
- `van-phong/src/s6.js`: chế độ trực tiếp với dữ liệu thật từ máy host, cập nhật giao diện và vòng lặp vẽ.
- `van-phong/src/build.py`: dựng `van-phong/index.html` từ `head.html` và `s1.js` … `s6.js`; thêm `--check` thì chỉ so sánh, không ghi.
- `van-phong/server.py`: máy chủ trực tiếp chỉ nghe ở `127.0.0.1`: quét tên file trong kho (không đọc nội dung), đọc trạng thái Syncthing, Claude CLI và sao lưu rồi phát cho trang 3D.

## Tên gọi

Hệ thống này trước đây tên là Đầu Não, nay đổi thành **Thiên Khu** (sao Thiên Khu, ngôi sao trục của chòm Bắc Đẩu).
Tên thư mục `_DAU-NAO`, tên repo `dau-nao` và các biến `DAUNAO_*` giữ nguyên để không làm gãy đường dẫn, Syncthing và Agent Orchestrator.

## Tương tác thật, chòm Nam Đẩu và chạy 24/24

- `van-phong/server.py` nhận việc thật qua `POST /api/act` (chỉ từ chính trang ở 127.0.0.1): mở thư mục trong kho trên màn hình máy host, lập báo cáo vào `Bao-cao/`, bảo Syncthing quét lại, giao việc cho một model.
- Chòm Nam Đẩu là các model trong Agent Orchestrator, mỗi model một ngôi sao (Claude Code, Agy, Codex, Gemini CLI). Giao việc ở sao nào thì máy chủ gọi `ao spawn` cho model đó trong dự án `dau-nao`; kết quả là một PR, không tự gộp.
- Thư Ký tự lập `Bao-cao-YYYY-MM-DD.md` mỗi sáng sau 7h35, chỉ dựa trên tên, kích thước và thời gian sửa của file.
- `van-phong/canh-gac.pyw` là lính canh: 30 giây kiểm tra một lần, máy chủ chết hoặc treo thì khởi động lại. Chạy bằng `pythonw van-phong\canh-gac.pyw`.
- `/api/ask` vẫn chỉ có quyền đọc. Máy chủ vẫn chỉ nghe trên 127.0.0.1.

## Bầu trời sao

Trang 3D không còn là văn phòng hay thành trì mà là một bầu trời sao theo đúng tên gọi:

- Bảy sao Bắc Đẩu là bảy bộ phận: Thiên Khu (điều phối), Thiên Toàn (Giao Liên), Thiên Cơ (Thủ Kho), Thiên Quyền (Thư Ký), Ngọc Hành (Tay Máy), Khai Dương (Két Sắt), Dao Quang (Cloud). Vị trí lấy theo toạ độ thật của chòm sao.
- Kho `C:\Kho` là sao Bắc Cực, nơi Thiên Toàn và Thiên Khu chỉ thẳng tới. Mỗi thư mục trong `Nhan-vien` là một tinh tú quay quanh Bắc Cực.
- Mỗi file mới hoặc vừa sửa là một sao băng bay về Bắc Cực; bản sao lưu là sao băng bay tới Dao Quang.
- Mã nguồn: `s1.js` dữ liệu và thẻ hồ sơ, `s2.js` cảnh 3D, `s3.js` mô phỏng và mệnh lệnh, `s4.js` ống kính và khung chat, `s5.js` đọc trạng thái trực tiếp, `s6.js` giao diện và vòng lặp.
