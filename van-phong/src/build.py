#!/usr/bin/env python3
"""Dựng van-phong/index.html của trang điều hành (cũng là trang của Bàn Việc) từ mã nguồn trong src/:

    dau.html    tiêu đề, phông chữ, chọn nền sáng tối
    css/        kiểu trang, ghép theo thứ tự CSS dưới đây: luật đứng sau đè luật đứng trước
    than.html   khung trang: thanh bên, các trang, màn khoá và màn cập nhật
    js/         mã trang, ghép theo thứ tự JS dưới đây; cả trang là một hàm main(), mở ở du-lieu.js và đóng ở trang.js
    ../vendor/  thư viện viết sẵn; trang gọi theo tên, máy chủ và Bàn Việc chỉ đường tới vendor/

    python van-phong/src/build.py           dựng lại index.html
    python van-phong/src/build.py --check   chỉ so với index.html hiện có, không ghi
"""
import pathlib
import sys

SRC = pathlib.Path(__file__).resolve().parent
OUT = SRC.parent / "index.html"
SHELL = ('<!doctype html><html lang="vi"><head><meta charset="utf-8">'
         '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
         '<style>:root{color-scheme:light dark}body{margin:0;font:14px system-ui,sans-serif}'
         'img{max-width:100%}[hidden]{display:none!important}</style></head><body>')
CSS = ("nen",              # biến màu, chữ, bo góc (sáng và tối), nền trang
       "khung",            # thanh bên, đầu trang, mặt trắng chứa các trang
       "van-phong-3d",     # sân khấu 3D, số đo, nút máy quay, thẻ của thứ đang chọn
       "bang",             # nhật ký, danh sách gập, kỹ năng, cần để ý, kế hoạch, sổ quyết định
       "ke-toan",          # bàn kế toán: sổ sách, tiền qua ngân hàng chờ giải trình
       "so-do",            # sơ đồ công ty ở đáy văn phòng, hình đại diện, linh vật AI
       "lenh-va-viec",     # bảng lệnh, cột việc, ô giao việc, đường việc, phiếu bay
       "ban-viec-trang",   # Bàn Việc: ô thả, ô lấy giấy tờ, máy này
       "astryx",           # lớp thành phần dùng chung theo Astryx
       "tong-quan",        # trang Tổng quan: công ty đang chạy
       "trang-chia-doi",   # Phòng ban, Bàn làm việc, Sơ đồ: danh sách và ô chi tiết
       "ban-viec-ban",     # Bàn Việc: bàn của nhân viên
       "an-giang",         # trang An Giang: bản đồ và danh sách 105 xã, máy chủ lẫn Bàn Việc
       "ai-tai-lieu",      # trang AI tài liệu: hỏi, so sánh, kết quả kèm nguồn, lịch sử và đối chiếu phiên bản
       "bao-cao-dieu-hanh",  # trang Báo cáo điều hành: tổng quan, vấn đề, biến động, báo cáo chi tiết
       "khoa",             # màn khoá và màn cập nhật
       "hq",               # Tổng quan kiểu trụ sở và lớp áo vàng đồng của nền tối
       "tc-khung",         # khung mới của trang máy chủ (lớp tc): nền than chì, thanh bên thu gọn được, đầu trang, lưới Tổng quan
       "tc-cot",           # khung mới, cột phải của Tổng quan: Agent đang chạy tác vụ, Hoạt động trực tiếp, Trạng thái hệ thống
       "tc-so",            # khung mới, dải chỉ số dưới sân khấu
       "dna",              # DNA chung của máy chủ và Bàn Việc (B38): token nền đen than, màu phòng, nhãn hoa, thẻ, ô số, bảng, chip
       "ban-do",           # Bản đồ công ty: đầu vào, đồ thị toả tia, thẻ nhóm trợ lý, số liệu, cần anh duyệt, nhật ký, kho tri thức, bản tin
       "h2-dieu-hanh",     # B38-2 nhóm B: Tổng quan, Báo cáo điều hành, An Giang theo DNA (chỉ khi giao diện máy chủ mới bật)
       "h2-cong-viec",     # B38-2 nhóm A theo DNA: Giao việc, Cần để ý, Tài liệu, AI tài liệu (chỉ khi giao diện máy chủ mới bật)
       "h2-cong-ty",       # B38-2C: Phòng ban, Bàn làm việc, Sơ đồ, Quản lý, Định kỳ, Nhật ký theo DNA (chỉ khi giao diện máy chủ mới bật)
       "claude-ban")       # Bàn Việc: màn chờ cài, màn Đăng nhập Claude, thanh nhắc Claude
JS = ("du-lieu",           # dữ liệu, thẻ, nhật ký, ô ra lệnh; mở hàm main()
      "canh-3d",           # cảnh 3D
      "mo-phong",          # mô phỏng một ngày và các mệnh lệnh
      "camera",            # máy quay, bấm chọn, khung hỏi
      "truc-tiep",         # dữ liệu thật từ máy chủ, sự kiện
      "bang-dieu-hanh",    # cập nhật giao diện, cần để ý, việc đã giao
      "ke-hoach",          # việc lớn: kế hoạch của đầu não
      "vong-lap",          # vòng lặp, bảng lệnh Ctrl K
      "claude-ban",        # khối vẽ Claude dùng chung với trang Bàn Việc mới (build_ban chép lại nguyên tệp)
      "ban-viec",          # bàn của nhân viên trên Bàn Việc
      "an-giang",          # trang An Giang: gửi email, chốt hợp đồng với 105 xã
      "ai-tai-lieu",       # trang AI tài liệu: chỉ quản trị viên có phiên (máy chủ xét), hỏi, so sánh, lịch sử và đối chiếu phiên bản
      "so-lay",            # trong Kho tài liệu: sổ ai lấy tài liệu nào, lọc theo bàn, ngày, tên tệp
      "bao-cao-dieu-hanh",  # trang Báo cáo điều hành: máy chủ tự lập sau mỗi lượt đồng bộ, chỉ quản trị viên có phiên, nhận xét AI khi bấm
      "bao-cao-dieu-hanh-qd",  # trong Báo cáo điều hành: phân tích hỗ trợ quyết định một vấn đề khi bấm, phương án tham khảo, bản đã lưu
      "ban-do",           # Bản đồ công ty: màn mặc định của máy chủ, chỉ số thật từ /api/state, bản tin sáng ở /#ban-tin
      "h2-dieu-hanh",     # B38-2 nhóm B: lớp DNA cho Tổng quan, Báo cáo điều hành, An Giang; chạy trước trang.js (sân 3D không gắn vào Tổng quan)
      "h2-cong-viec",     # B38-2 nhóm A: lớp DNA cho bốn màn công việc, lối mở trong Ctrl K, số đếm lên, dòng mới mờ dần vào
      "h2-cong-ty",       # B38-2C: sáu màn Công ty và Điều hành theo DNA, lối vào trên bản đồ và Ctrl K
      "trang")           # chuyển động, các trang, đổi trang; đóng hàm main() rồi chạy
OUT_BAN = SRC.parent / "ban-viec.html"      # trang Bàn Việc bản 60 (ban-moi/): một trang riêng, chỉ bàn được máy chủ bật mới thấy
THU_VIEN = ("three.min.js", "OrbitControls.js", "gsap.min.js", "lenis.min.js")   # trong van-phong/vendor; gsap và lenis thiếu thì trang vẫn chạy


def read(name):
    return (SRC / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def build():
    css = "".join(read("css/%s.css" % t) for t in CSS)
    anh = "".join((SRC / "anh" / "tru-so.b64").read_text(encoding="ascii").split())     # ảnh trụ sở (JPEG) làm sân khấu, giữ trong kho mã dạng base64 để không hỏng khi chép giữa các máy; nhúng thẳng vào trang
    css = css.replace("url(ANH_TRU_SO)", "url(data:image/jpeg;base64,%s)" % anh)
    js = "".join(read("js/%s.js" % t) for t in JS)
    page = ((read("dau.html") + "<style>\n" + css + "</style>\n\n" + read("than.html")).rstrip("\n") + "\n"
            + "".join('<script src="%s"></script>\n' % t for t in THU_VIEN)
            + "<script>\n" + js + "</script>\n")
    return SHELL + page + "</body></html>\n"


def build_ban():
    """Trang Bàn Việc bản 60: ban-moi/kieu.css, than.html, canh.js (cảnh nền), js/claude-ban.js (khối vẽ Claude chung
    với trang cũ), ui.js. Thư viện three gọi theo tên như trang chính."""
    dau = ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           '<title>Bàn Việc</title>\n'
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:ital,wght@0,400;0,500;0,600;1,500;1,600&display=swap">\n')
    return (dau + "<style>\n" + read("ban-moi/kieu.css") + "</style></head><body>\n" + read("ban-moi/than.html")
            + '<script src="three.min.js"></script>\n<script src="OrbitControls.js"></script>\n'
            + "<script>\n" + read("ban-moi/canh.js") + "</script>\n<script>\n" + read("js/claude-ban.js") + read("ban-moi/ui.js")
            + "</script>\n</body></html>\n")


OUT_B24 = SRC.parent / "ban-viec-b24.html"  # giao diện mới của Bàn Việc (B24): chỉ bài kiểm bật (tram/kieu_moi.py), chưa đóng vào BanViec.exe
B24 = ("canh.js", "hop.js", "ui.js")


def build_b24():
    """Giao diện mới của Bàn Việc từ ban-viec/: kieu.css, than.html, canh.js, hop.js, ui.js (tệp nào chưa có thì bỏ qua), rồi mọi man/*.js
    xếp theo tên. Không phông từ mạng; three.js theo tuyến /three.min.js, chỉ khi có cảnh 3D (canh.js). Dấu ban-viec-giao-dien cho máy chủ Bàn Việc."""
    d = SRC / "ban-viec"
    co = lambda t: (d / t).is_file()  # noqa: E731
    js = [read("ban-viec/" + t) for t in B24 if co(t)] + [read("ban-viec/man/" + p.name) for p in sorted((d / "man").glob("*.js"))]
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="ban-viec-giao-dien" content="2"><title>Bàn Việc</title>\n'
            "<style>\n" + (read("ban-viec/kieu.css") if co("kieu.css") else "") + "</style></head><body>\n"
            + (read("ban-viec/than.html") if co("than.html") else "")
            + ('<script src="/three.min.js"></script>\n' if co("canh.js") else "")
            + "".join("<script>\n" + j + "</script>\n" for j in js) + "</body></html>\n")


OUT_HM = SRC.parent / "host-moi.html"    # app Host mới (B38-3): viết từ đầu trong src/host-moi/, máy chủ phục vụ ở /host-moi; đủ bảng kê thì thay index.html


def build_host_moi():
    """App Host mới từ host-moi/: css/dna.css, vo.css, ban-do/*.css, man/*.css; thân vo.html; JS ui.js, api.js, vo.js, ban-do/*.js, man/*.js
    (mỗi tệp một khối { } riêng, chỉ dùng chung qua HM), cuối cùng HM.chay(). Hợp đồng màn: host-moi/README.md."""
    d = SRC / "host-moi"
    ds = lambda thu, duoi: sorted((d / thu).glob("*" + duoi)) if (d / thu).is_dir() else []  # noqa: E731
    tep = lambda p: p.read_text(encoding="utf-8").replace(chr(13) + chr(10), chr(10))  # noqa: E731
    css = read("css/dna.css") + read("host-moi/vo.css") + "".join(tep(p) for p in ds("ban-do", ".css") + ds("man", ".css"))
    js = [read("host-moi/" + t) for t in ("ui.js", "api.js", "vo.js")] + [tep(p) for p in ds("ban-do", ".js") + ds("man", ".js")]
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<meta name="color-scheme" content="dark"><title>Bản đồ công ty</title>\n<style>\n[hidden]{display:none!important}\n' + css + "</style></head><body>\n"
            + read("host-moi/vo.html") + "<script>\n" + "".join("{\n" + j + "}\n" for j in js) + "HM.chay();\n</script>\n</body></html>\n")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # bảng mã mặc định của Windows không in được tiếng Việt
    except Exception:
        pass
    trang = ((OUT, build()), (OUT_BAN, build_ban()), (OUT_B24, build_b24()), (OUT_HM, build_host_moi()))
    if "--check" in sys.argv:
        khop = True
        for ra, html in trang:
            old = ra.read_text(encoding="utf-8").replace("\r\n", "\n") if ra.exists() else ""
            print("KHỚP" if old == html else "KHÁC: %s không khớp với src, hãy chạy build.py" % ra.name)
            khop = khop and old == html
        sys.exit(0 if khop else 1)
    for ra, html in trang:
        ra.write_text(html, encoding="utf-8", newline="\n")
        print("Đã dựng %s (%d ký tự)" % (ra, len(html)))


if __name__ == "__main__":
    main()
