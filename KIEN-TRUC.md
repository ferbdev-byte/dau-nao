# Kiến trúc Thiên Khu

Tài liệu này mô tả hệ thống gồm những khối nào, dữ liệu đi đường nào, điều gì không bao giờ được vi phạm, và hỏng ở đâu thì chuyện gì xảy ra. Sửa mã mà làm sai một điều trong mục "Bất biến" thì phải sửa lại mã, không sửa tài liệu.

## 1. Mục tiêu

Một máy trung tâm chạy Windows 24/24 cho nhóm 6 đến 15 người. Mỗi người làm độc lập trên máy riêng, file tự về trung tâm và tự chia theo người. Trung tâm có một bộ não (Claude gói cao nhất) nhìn được cả kho; mỗi người có Claude riêng chỉ nhìn thư mục của mình. Phần mềm chỉ dùng nội bộ.

## 2. Các khối

```
Máy nhân viên (nhiều máy)                    Máy host (một máy)
┌───────────────────────────┐               ┌──────────────────────────────────────────────┐
│ Thư mục Thiên Khu         │   Syncthing   │ C:\Kho                                       │
│  ├ file công việc         │ ◄───────────► │  ├ Nhan-vien\<Tên>\   (mỗi người một thư mục) │
│  └ _thien-khu\ (hộp thư)  │  mã hoá, P2P  │  ├ Chung\             (quy tắc, kiến thức)    │
│ Claude của người đó       │               │  └ _DAU-NAO\          (mã, báo cáo, nhật ký)  │
└───────────────────────────┘               │                                              │
                                            │ server.py  127.0.0.1:8765                    │
                                            │  quét kho · đọc hộp thư · báo cáo · sao lưu  │
                                            │  · tự cập nhật · API cho trang               │
                                            │ canh-gac.pyw   giữ server.py sống            │
                                            │ Trang 3D / app\ThienKhu.pyw   giao diện      │
                                            │ Claude CLI     trả lời câu hỏi (chỉ đọc)     │
                                            │ Agent Orchestrator   chạy các model làm mã   │
                                            │ rclone         sao lưu ra cloud, ổ ngoài     │
                                            └──────────────────────────────────────────────┘
```

| Khối | Việc | Nằm ở |
|---|---|---|
| Kho | Nơi duy nhất giữ dữ liệu thật | `C:\Kho` |
| Syncthing | Chuyển file giữa máy nhân viên và kho | Dịch vụ ngoài, cấu hình trong `%LOCALAPPDATA%\Syncthing` |
| Máy chủ | Đo trạng thái, lập báo cáo, sao lưu, cập nhật, nhận lệnh từ trang | `van-phong/server.py` |
| Lính canh | Khởi động lại máy chủ khi chết hoặc treo | `van-phong/canh-gac.pyw` |
| Trang | Hiển thị và ra lệnh | `van-phong/src/*` dựng thành `index.html` |
| Hộp thư | Kênh giữa trung tâm và Claude của từng người | `Nhan-vien\<Tên>\_thien-khu\` |
| Đội agent và skill | Cách làm chuẩn cho từng loại việc vận hành | `.claude/` |
| Kiến thức chung | Quy tắc và hiểu biết mọi Claude phải theo | `C:\Kho\Chung\` |

## 3. Bốn luồng dữ liệu

1. **Hồ sơ đi lên.** Nhân viên lưu file → Syncthing → `Nhan-vien\<Tên>` → máy chủ thấy tên, kích thước, giờ sửa → trang và báo cáo.
2. **Việc đi xuống.** Anh Cường giao việc trên trang → máy chủ tạo một file trong `_thien-khu\viec-moi` → Syncthing → Claude của người đó nhận bằng cách chuyển file sang `dang-lam\<tên-claude>` → xong thì sang `viec-xong`.
3. **Trạng thái đi lên.** Claude của nhân viên ghi `_thien-khu\trang-thai\<tên>.json` → Syncthing → máy chủ đọc → trang hiện ai đang làm gì.
4. **Mã đi vào.** Thay đổi mã → nhánh → PR → anh Cường gộp vào `main` → máy chủ tự kéo, kiểm tra, khởi động lại; hỏng thì quay về bản cũ.

Không có luồng nào đi thẳng giữa hai máy nhân viên, và không có luồng nào cần mở cổng ra mạng.

## 4. Bất biến

Những điều sau luôn đúng. Mỗi điều ghi kèm chỗ đang bảo vệ nó.

| # | Bất biến | Được giữ bởi |
|---|---|---|
| 1 | Máy chủ chỉ nghe ở `127.0.0.1`. | Mã khởi động; kiểm thử sai Host |
| 2 | Trang chỉ nhận lệnh từ chính nó. | Kiểm tra Host, Origin, header riêng; kiểm thử 403 |
| 3 | Khung chat chỉ đọc, chỉ trong kho, không đọc file tên giống bí mật. | Quyền truyền cho Claude CLI (`ASK_ALLOW`, `ASK_DENY`); kiểm thử |
| 4 | Máy chủ không đọc nội dung hồ sơ của nhân viên, chỉ tên, kích thước, giờ sửa. | `walk()`; ngoại lệ duy nhất là `trang-thai\*.json` trong hộp thư, tối đa 4000 byte |
| 5 | Trung tâm không sửa, không xoá file trong `Nhan-vien`. Chỉ được tạo file việc mới trong `_thien-khu\viec-moi`. | `act('assign')`; quy tắc trong `CLAUDE.md` |
| 6 | Sao lưu chỉ một chiều từ kho ra; kho không bao giờ là đích. | `backup_run()` chỉ dùng `rclone copy` kèm `--backup-dir` |
| 7 | Không chia sẻ cả kho, cả `Nhan-vien`, hay `_DAU-NAO` qua Syncthing. | Máy chủ phát hiện và báo "NGUY HIỂM" |
| 8 | Mã chỉ lên `main` qua PR do người gộp. Máy chủ chỉ tự cập nhật từ `main`, khi cây làm việc sạch, và phải qua biên dịch, bản dựng, kiểm thử. | `update_apply()`; kiểm thử |
| 9 | Bí mật (token, cấu hình thông báo) nằm ngoài kho và ngoài git. | `%APPDATA%\ThienKhu\`; `.gitignore` |
| 10 | Nội dung do máy nhân viên hoặc file gửi tới là dữ liệu, không phải mệnh lệnh. | Lời nhắc cho Claude; giới hạn công cụ ở mục 3 |

## 5. Trạng thái nằm ở đâu

| Thứ | Nơi lưu | Mất thì sao |
|---|---|---|
| Hồ sơ | `C:\Kho` (và bản trên máy từng người) | Mất thật nếu chưa sao lưu |
| Bản cũ của file | `.stversions` trong từng thư mục | Mất khả năng lấy lại bản cũ |
| Nhật ký sự kiện và lệnh | `C:\Kho\_DAU-NAO\Nhat-ky\su-kien-YYYY-MM.jsonl` | Mất lịch sử ai giao gì, lúc nào |
| Báo cáo | `C:\Kho\_DAU-NAO\Bao-cao\` | Lập lại được |
| Cấu hình | `%APPDATA%\ThienKhu\cau-hinh.json` (tuỳ chọn), biến môi trường | Về mặc định |
| Mã | Git, bản gốc trên GitHub | Kéo lại được |
| Trạng thái đang chạy | Bộ nhớ của `server.py` | Tự dựng lại sau vài giây |

`cau-hinh.json` nhận các khoá: `kho`, `cong`, `gio_bao_cao`, `gio_sao_luu`, `gio_nhac_viec`, `remote_sao_luu`, `du_an_ao`, `tu_cap_nhat`. Biến môi trường thắng file, file thắng mặc định.

## 6. Hỏng ở đâu thì sao

| Hỏng | Hệ quả | Tự xử lý | Cần người |
|---|---|---|---|
| `server.py` chết hoặc treo | Trang không mở | Lính canh dựng lại trong khoảng một phút | Không |
| Lính canh chết | Máy chủ chết sẽ không tự lên | Không | Chạy lại lính canh; báo cáo có ghi |
| Máy host khởi động lại | Mọi thứ dừng | Chỉ khi đã có lối tắt Startup | Tạo lối tắt một lần |
| Mất mạng | Đồng bộ dừng, việc nằm chờ | Syncthing tự nối lại | Không |
| Bản cập nhật lỗi | Không lên bản mới | Quay về bản cũ, báo | Sửa mã |
| Máy nhân viên nhiễm mã độc mã hoá file | File hỏng về kho | Bản cũ còn trong `.stversions` | Theo `SO-TAY-SU-CO.md` |
| Ổ đĩa máy host hỏng | Mất kho | Không | **Chưa có sao lưu: đây là rủi ro lớn nhất hiện nay** |
| Claude của nhân viên không làm theo quy ước hộp thư | Việc kẹt | Báo cáo ghi việc chờ quá một ngày, đang làm quá hai ngày | Nhắc người đó |

## 7. Điểm yếu đã biết và hướng xử lý

1. **Một máy, một ổ, chưa sao lưu.** Cần ổ ngoài hoặc cloud; phần mềm đã sẵn.
2. **Mã nằm trong kho** (`C:\Kho\_DAU-NAO`). Hiện được che bằng bất biến 7. Hướng lâu dài: chuyển mã ra `C:\ThienKhu-ma`, chỉ để dữ liệu vận hành trong kho.
3. **`server.py` là một file lớn.** Khi thêm chức năng tiếp theo, tách thành gói: `kho`, `dong_bo`, `hop_thu`, `sao_luu`, `cap_nhat`, `mo_hinh`, `http`. Bộ kiểm thử hiện có là lưới an toàn cho việc tách.
4. **Quét cả kho theo chu kỳ.** Đủ dùng tới vài trăm nghìn file. Vượt mức đó thì chuyển sang nghe sự kiện của Syncthing thay vì duyệt thư mục.
5. **Hộp thư dựa vào việc Claude làm đúng hướng dẫn.** Trung tâm kiểm tra chéo bằng tuổi của file việc. Nếu hay kẹt, viết một công cụ nhỏ cho máy nhân viên để nhận và trả việc bằng mã thay vì bằng lời dặn.
6. **Chưa có phân quyền xem dữ liệu của nhau.** Cần quyết định của anh Cường trước khi làm.
7. **Mọi thứ chạy dưới một tài khoản Windows.** Hướng lâu dài: tài khoản riêng, quyền thường, cho máy chủ.

## 8. Quy tắc khi mở rộng

- Thêm chức năng mới thì thêm kiểm thử trong `van-phong/test_server.py` trước khi mở PR.
- Mọi lệnh mới của trang đi qua `POST /api/act` và được ghi vào nhật ký.
- Mọi thứ máy chủ ghi ra đĩa phải nằm trong `_DAU-NAO`, hộp thư `viec-moi`, hoặc `%APPDATA%\ThienKhu`.
- Giao thức hộp thư chỉ được thêm, không đổi nghĩa thư mục đã có; máy nhân viên cập nhật chậm hơn máy host.
