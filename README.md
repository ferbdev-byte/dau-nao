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
