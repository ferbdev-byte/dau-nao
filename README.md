# Bảo Long Scrap

Mã nguồn và quy tắc của hệ thống điều hành nội bộ Công Ty Bảo Long Scrap: bộ não điều phối kho giấy tờ `C:\Kho`.

- Quy tắc vận hành kho: [docs/HUONG-DAN-DAU-NAO.md](docs/HUONG-DAN-DAU-NAO.md)
- Quy tắc của repo, cho người và agent làm việc trong repo: [CLAUDE.md](CLAUDE.md)
- Tài liệu (kiến trúc, giao thức hộp thư, hướng dẫn, sổ tay sự cố): thư mục [docs/](docs)
- Trang điều hành: thư mục `van-phong/`
- Nối với hệ thống kế toán của công ty: [docs/KET-NOI-KE-TOAN.md](docs/KET-NOI-KE-TOAN.md)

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

- `van-phong/src/`: mã nguồn của trang. `dau.html` (tiêu đề, phông chữ, nền sáng tối), `css/` (kiểu trang, mỗi phần một file), `than.html` (khung trang: thanh bên, các trang, màn khoá), `js/` (mã trang, mỗi việc một file: dữ liệu và thẻ, cảnh 3D, mô phỏng, máy quay, dữ liệu trực tiếp, bảng điều hành, kế hoạch, vòng lặp và bảng lệnh, Bàn Việc, các trang).
- `van-phong/src/build.py`: ghép các file trên theo thứ tự ghi trong nó thành `van-phong/index.html`; thêm `--check` thì chỉ so sánh, không ghi.
- `van-phong/vendor/`: thư viện viết sẵn (three.js, OrbitControls, GSAP, Lenis), bản và giấy phép trong `vendor/README.md`.
- `van-phong/server.py`: máy chủ trực tiếp chỉ nghe ở `127.0.0.1`: quét tên file trong kho (không đọc nội dung), đọc trạng thái Syncthing, Claude CLI và sao lưu rồi phát cho trang 3D.

## Tên gọi

Hệ thống mang tên công ty: **Bảo Long Scrap**. Tên hiển thị lấy từ khoá `ten_cong_ty` trong `cau-hinh.json`. Tên cũ là Đầu Não rồi tới một tên khác; vài mã kỹ thuật còn giữ dấu tên cũ (`_DAU-NAO`, gói `thienkhu`, `thien-khu` trong `/api/ping`) và không đổi. Xem mục "Tên gọi" trong `docs/KIEN-TRUC.md`.
Tên thư mục `_DAU-NAO`, tên repo `dau-nao` và các biến `DAUNAO_*` giữ nguyên để không làm gãy đường dẫn, Syncthing và Agent Orchestrator.

## Tương tác thật, AI Lab và chạy 24/24

- `van-phong/server.py` nhận việc thật qua `POST /api/act` (chỉ từ chính trang ở 127.0.0.1): mở thư mục trong kho trên màn hình máy host, lập báo cáo vào `Bao-cao/`, bảo Syncthing quét lại, giao việc cho một model.
- AI Lab là các model trong Agent Orchestrator, mỗi model một tủ máy (Claude Code, Agy, Codex, Gemini CLI). Giao việc ở tủ nào thì máy chủ gọi `ao spawn` cho model đó trong dự án `dau-nao`; kết quả là một PR, không tự gộp.
- Phòng Báo Cáo tự lập `Bao-cao-YYYY-MM-DD.md` mỗi sáng sau 7h35, chỉ dựa trên tên, kích thước và thời gian sửa của file.
- `van-phong/canh-gac.pyw` là lính canh: 30 giây kiểm tra một lần, máy chủ chết hoặc treo thì khởi động lại. Chạy bằng `pythonw van-phong\canh-gac.pyw`.
- `/api/ask` vẫn chỉ có quyền đọc. Máy chủ vẫn chỉ nghe trên 127.0.0.1.
- Trang điều hành có mật khẩu do người điều hành đặt ở `/dang-nhap` (menu hình người, mục Mật khẩu và đăng xuất). Đặt rồi thì trang và mọi lệnh đổi trạng thái cần đăng nhập; `/api/state` và `/api/ping` vẫn mở để đọc. Quên mật khẩu: `docs/SO-TAY-SU-CO.md`.

## Khuôn viên công ty

Trang 3D vẽ hệ thống thành khuôn viên một công ty công nghệ:

- Toà Điều hành mang tên công ty. Năm phòng ban: Đồng Bộ (Syncthing), Sao Lưu (rclone), Báo Cáo (báo cáo sáng, nhắc việc), Tự Động (điều khiển ứng dụng), Bảo Mật (giữ cookie). Cloud là hạ tầng thuê ngoài.
- Kho `C:\Kho` là trung tâm dữ liệu ở giữa. Mỗi thư mục trong `Nhan-vien` là một bàn trong khu làm việc; bàn sáng đèn và có người ngồi khi máy của người đó đang kết nối.
- Mỗi file mới hoặc vừa sửa là một gói dữ liệu bay từ bàn về trung tâm dữ liệu; bản sao lưu bay lên Cloud.

## Đội agent và skill

Claude Code mở trong repo này có sẵn một đội agent (`.claude/agents/`) và các skill hướng dẫn từng việc (`.claude/skills/`).

| Agent | Việc | Skill đi kèm |
|---|---|---|
| `giao-lien` | Ghép máy nhân viên vào Syncthing, kiểm tra đồng bộ | `ghep-may-nhan-vien` |
| `thu-kho` | Sao lưu bằng rclone lên cloud và ra ổ ngoài, thử khôi phục | `sao-luu-kho` |
| `thu-ky` | Báo cáo, kiểm tra sức khoẻ, ai vắng quá 3 ngày làm việc | `kiem-tra-suc-khoe` |
| `ket-sat` | Rà tên file nhạy cảm, rà quyền chia sẻ | `quet-file-nhay-cam` |
| `tho-trang` | Sửa `van-phong/src` và máy chủ (`van-phong/server.py`, `van-phong/thienkhu/may_chu`) | `sua-trang-van-phong` |
| `kiem-duyet` | Duyệt mọi thay đổi theo quy tắc bắt buộc trong `CLAUDE.md` | |

Skill `thien-khu-dieu-phoi` chọn agent cho từng yêu cầu, gom kết quả và hỏi người điều hành trước việc khó hoàn tác. Việc sửa mã luôn đi theo cặp: `tho-trang` làm, `kiem-duyet` duyệt.
