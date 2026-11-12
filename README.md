# Đầu Não

Mã nguồn và quy tắc của "Đầu Não", bộ não điều phối kho giấy tờ `C:\Kho`.

- Quy tắc vận hành kho: [HUONG-DAN-DAU-NAO.md](HUONG-DAN-DAU-NAO.md)
- Hướng dẫn cho agent làm việc trong repo: [CLAUDE.md](CLAUDE.md)
- Trang "Thành Đầu Não": thư mục `van-phong/`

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
- `van-phong/src/s5.js`: lịch trong ngày và bước mô phỏng, ánh sáng và bầu trời theo giờ, camera, bản đồ nhỏ, thao tác, nói chuyện với Đầu Não.
- `van-phong/src/s6.js`: chế độ trực tiếp với dữ liệu thật từ máy host, cập nhật giao diện và vòng lặp vẽ.
- `van-phong/src/build.py`: dựng `van-phong/index.html` từ `head.html` và `s1.js` … `s6.js`; thêm `--check` thì chỉ so sánh, không ghi.
- `van-phong/server.py`: máy chủ trực tiếp chỉ nghe ở `127.0.0.1`: quét tên file trong kho (không đọc nội dung), đọc trạng thái Syncthing, Claude CLI và sao lưu rồi phát cho trang 3D.
