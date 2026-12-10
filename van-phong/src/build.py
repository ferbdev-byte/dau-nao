#!/usr/bin/env python3
"""Dựng van-phong/index.html của trang điều hành từ mã nguồn trong src/, cùng trang Bàn Việc (ban-viec.html) và app Host mới (host-moi.html):

    dau.html    tiêu đề, phông chữ, chọn nền sáng tối
    css/        kiểu trang, ghép theo thứ tự CSS dưới đây: luật đứng sau đè luật đứng trước
    than.html   khung trang: thanh bên, các trang, màn khoá và màn cập nhật
    js/         mã trang, ghép theo thứ tự JS dưới đây; cả trang là một hàm main(), mở ở du-lieu.js và đóng ở trang.js
    ../vendor/  thư viện viết sẵn; trang gọi theo tên, máy chủ và Bàn Việc chỉ đường tới vendor/

    python van-phong/src/build.py           dựng lại index.html, ban-viec.html, host-moi.html
    python van-phong/src/build.py --check   chỉ so với các tệp hiện có, không ghi
"""
import base64
import html
import json
import pathlib
import re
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
       "astryx",           # lớp thành phần dùng chung theo Astryx
       "tong-quan",        # trang Tổng quan: công ty đang chạy
       "trang-chia-doi",   # Phòng ban, Bàn làm việc, Sơ đồ: danh sách và ô chi tiết
       "an-giang",         # trang An Giang: bản đồ và danh sách 105 xã, máy chủ lẫn Bàn Việc
       "ai-tai-lieu",      # trang AI tài liệu: hỏi, so sánh, kết quả kèm nguồn, lịch sử và đối chiếu phiên bản
       "bao-cao-dieu-hanh",  # trang Báo cáo điều hành: tổng quan, vấn đề, biến động, báo cáo chi tiết
       "hq",               # Tổng quan kiểu trụ sở và lớp áo vàng đồng của nền tối
       "tc-khung",         # khung mới của trang máy chủ (lớp tc): nền than chì, thanh bên thu gọn được, đầu trang, lưới Tổng quan
       "tc-cot",           # khung mới, cột phải của Tổng quan: Agent đang chạy tác vụ, Hoạt động trực tiếp, Trạng thái hệ thống
       "tc-so")            # khung mới, dải chỉ số dưới sân khấu
JS = ("du-lieu",           # dữ liệu, thẻ, nhật ký, ô ra lệnh; mở hàm main()
      "canh-3d",           # cảnh 3D
      "mo-phong",          # mô phỏng một ngày và các mệnh lệnh
      "camera",            # máy quay, bấm chọn, khung hỏi
      "truc-tiep",         # dữ liệu thật từ máy chủ, sự kiện
      "bang-dieu-hanh",    # cập nhật giao diện, cần để ý, việc đã giao
      "ke-hoach",          # việc lớn: kế hoạch của đầu não
      "vong-lap",          # vòng lặp, bảng lệnh Ctrl K
      "an-giang",          # trang An Giang: gửi email, chốt hợp đồng với 105 xã
      "ai-tai-lieu",       # trang AI tài liệu: chỉ quản trị viên có phiên (máy chủ xét), hỏi, so sánh, lịch sử và đối chiếu phiên bản
      "so-lay",            # trong Kho tài liệu: sổ ai lấy tài liệu nào, lọc theo bàn, ngày, tên tệp
      "bao-cao-dieu-hanh",  # trang Báo cáo điều hành: máy chủ tự lập sau mỗi lượt đồng bộ, chỉ quản trị viên có phiên, nhận xét AI khi bấm
      "bao-cao-dieu-hanh-qd",  # trong Báo cáo điều hành: phân tích hỗ trợ quyết định một vấn đề khi bấm, phương án tham khảo, bản đã lưu
      "trang")           # chuyển động, các trang, đổi trang; đóng hàm main() rồi chạy
THU_VIEN = ("three.min.js", "OrbitControls.js", "gsap.min.js", "lenis.min.js")   # trong van-phong/vendor; gsap và lenis thiếu thì trang vẫn chạy


GOC_HIEN_THI = re.search(r"^GOC_HIEN_THI = (\d+)$", (SRC.parent / "thienkhu" / "mien.py").read_text(encoding="utf-8"), re.M).group(1)   # B58: mốc số phiên bản hiển thị, một chỗ


def read(name):
    return (SRC / name).read_text(encoding="utf-8").replace("\r\n", "\n").replace("GOC_HIEN_THI_TU_MIEN", GOC_HIEN_THI)


def build():
    css = "".join(read("css/%s.css" % t) for t in CSS)
    anh = "".join((SRC / "anh" / "tru-so.b64").read_text(encoding="ascii").split())     # ảnh trụ sở (JPEG) làm sân khấu, giữ trong kho mã dạng base64 để không hỏng khi chép giữa các máy; nhúng thẳng vào trang
    css = css.replace("url(ANH_TRU_SO)", "url(data:image/jpeg;base64,%s)" % anh)
    js = "".join(read("js/%s.js" % t) for t in JS)
    page = ((read("dau.html") + "<style>\n" + css + "</style>\n\n" + read("than.html")).rstrip("\n") + "\n"
            + "".join('<script src="%s"></script>\n' % t for t in THU_VIEN)
            + "<script>\n" + js + "</script>\n")
    return SHELL + page + "</body></html>\n"


OUT_B24 = SRC.parent / "ban-viec.html"      # trang Bàn Việc (mọi bàn): tram/giao_dien.py phục vụ, tram/dong_goi.py đóng vào BanViec.exe
HD = SRC.parent.parent / "docs" / "huong-dan-ban-viec"      # B56: một nguồn chữ và ảnh cho màn Hướng dẫn của Bàn Việc
KIEU_ANH = {".webp": "image/webp", ".png": "image/png", ".svg": "image/svg+xml"}
ANH_MD = re.compile(r"!\[(.*?)\]\((anh/[\w.-]+)\)$")


def _md_chu(s):
    """Chữ trong một dòng: thoát HTML, **đậm**, [chữ](#/man/...) thành liên kết trong trang, [chữ](#lam:<việc>) thành nút của màn."""
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(s, quote=False))
    s = re.sub(r"\[([^\]]+)\]\(#lam:([a-z-]+)\)", r'<button type="button" class="dna-nut" data-lam="\2">\1</button>', s)
    return re.sub(r"\[([^\]]+)\]\((#/man/[a-z0-9/-]+)\)", r'<a class="bv-lien" href="\2">\1</a>', s)


TT_MD = re.compile(r"^(nhom|vai|moi|mo-ta): (.+)$", re.M)      # B66: dòng phụ của một mục: nhóm trên trang đầu của màn Hướng dẫn, và mục chỉ dành cho một vai. B75: moi (ngày thêm bài, yyyy-mm-dd: thẻ mang nhãn Mới 30 ngày), mo-ta (một câu trên thẻ khi đoạn mở đầu không hợp)
KT_MD = "Kỹ thuật: "


def md_html(md):
    """Markdown gọn của hướng dẫn -> (tiêu đề, HTML). Chỉ nhận: dòng # (tên mục), dòng ## (mục con, bọc trong m-hd-doan để ô tìm lọc tới
    từng câu hỏi), đoạn văn, danh sách số (các bước), gạch đầu dòng, bảng, ảnh riêng một dòng (ảnh ngay sau một bước thì nằm trong bước đó;
    ảnh thiếu thì dừng dựng). Dòng trống đóng danh sách và bảng. B66: dòng "Kỹ thuật: ..." thành khối thu gọn (bấm mới mở), ngay sau một
    bước hay một gạch đầu dòng thì nằm trong dòng đó; dòng "nhom: ..." và "vai: ..." là của huong_dan(), ở đây bỏ qua."""
    ten, ra, mo, doan = "", [], "", False
    MO = {"ol": '<ol class="m-hd-buoc">', "ul": '<ul class="m-tg-ds">', "table": '<table class="m-hd-bang">'}
    DONG = {"ol": "</ol>", "ul": "</ul>", "table": "</tbody></table>"}

    def sang(the):
        nonlocal mo
        if mo != the:
            ra.append((DONG[mo] if mo else "") + (MO[the] if the else ""))
            mo = the
        return the

    for d in (x.strip() for x in md.splitlines()):
        a = ANH_MD.match(d)
        kt = d.startswith(KT_MD)
        if a or kt:
            if kt:
                h = '<details class="m-hd-kt"><summary>Kỹ thuật</summary><p>%s</p></details>' % _md_chu(d[len(KT_MD):])
            else:
                p = HD / a.group(2)
                h = '<figure class="m-hd-anh"><img alt="%s" src="data:%s;base64,%s"></figure>' % (
                    html.escape(a.group(1)), KIEU_ANH[p.suffix], base64.b64encode(p.read_bytes()).decode())
            if mo == "ol" or kt and mo == "ul":
                ra[-1] = ra[-1][:-5] + h + "</li>"
            else:
                sang("")
                ra.append(h)
        elif TT_MD.match(d):
            pass
        elif d.startswith("# "):
            ten = d[2:]
        elif d.startswith("## "):
            sang("")
            ra.append(("</div>" if doan else "") + '<div class="m-hd-doan"><h3>%s</h3>' % _md_chu(d[3:]))
            doan = True
        elif re.match(r"\d+\. ", d):
            sang("ol")
            ra.append("<li>%s</li>" % _md_chu(d.split(". ", 1)[1]))
        elif d.startswith("- "):
            sang("ul")
            ra.append("<li>%s</li>" % _md_chu(d[2:]))
        elif d.startswith("|"):
            o = [_md_chu(x.strip()) for x in d.strip("|").split("|")]
            if mo != "table":
                sang("table")
                ra.append("<thead><tr>%s</tr></thead><tbody>" % "".join('<th scope="col">%s</th>' % x for x in o))
            elif not set(d) <= set("|-: "):
                ra.append("<tr>%s</tr>" % "".join("<td>%s</td>" % x for x in o))
        else:
            sang("")
            if d:
                ra.append("<p>%s</p>" % _md_chu(d))
    sang("")
    return ten, "".join(ra) + ("</div>" if doan else "")


def huong_dan():
    """B56: các mục của màn Hướng dẫn (ban-viec/man/huong-dan.js) dựng từ docs/huong-dan-ban-viec/NN-<mã>.md, xếp theo số đầu tên tệp;
    ảnh nhúng thẳng vào trang. Sửa hướng dẫn là sửa tệp .md rồi dựng lại, không viết chữ hướng dẫn trong mã trang.
    B66: mỗi mục là một việc người dùng muốn làm; dòng "nhom: <tên nhóm>" xếp mục vào một nhóm trên trang đầu (bắt buộc), dòng
    "vai: sep" hay "vai: nhan-vien" là mục chỉ bàn người duyệt hay chỉ bàn thường mới thấy; "vai: quan-ly" là mục chỉ bàn được giao việc thấy.
    B75: "moi: yyyy-mm-dd" (ngày thêm bài) và "mo-ta: <một câu>" (câu trên thẻ của bài) là tuỳ chọn; không có mo-ta thì thẻ lấy câu đầu của bài."""
    ds = []
    for p in sorted(HD.glob("[0-9]*.md")):
        md = p.read_text(encoding="utf-8")
        tt = dict(TT_MD.findall(md))
        ten, h = md_html(md)
        ds.append({"ma": p.stem.split("-", 1)[1], "ten": ten, "nhom": tt["nhom"], "vai": tt.get("vai", ""), "moi": tt.get("moi", ""), "mo_ta": tt.get("mo-ta", ""), "html": h})
    return "HM.hdMuc=" + json.dumps(ds, ensure_ascii=False).replace("</", "<\\/") + ";\n"


def build_b24():
    """Trang Bàn Việc (B45) từ ban-viec/, viết trên nền app Host mới: css/dna.css, host-moi/vo.css (vỏ và khối dùng chung), host-moi/ban-do/ban-do.css
    (nền lưới, nút tròn, thẻ bên của bản đồ), ban-viec/vo.css, man/*.css; thân ban-viec/vo.html; JS host-moi/ui.js (HM.ui dùng chung),
    host-moi/chuyen-dong.js (HM.cd: bộ vẽ và chuyển động của bản đồ, một bản cho cả hai trang), ban-viec/api.js, ban-viec/vo.js, HM.hdMuc (huong_dan(): chữ và ảnh
    hướng dẫn từ docs/huong-dan-ban-viec), man/*.js xếp theo tên (mỗi tệp một
    khối { } riêng, chỉ dùng chung qua HM), cuối cùng HM.chay(). Không phông, không thư viện, không cảnh 3D. Dấu ban-viec-giao-dien cho máy chủ
    Bàn Việc (tram/giao_dien.py)."""
    d = SRC / "ban-viec"
    man = lambda duoi: [read("ban-viec/man/" + p.name) for p in sorted((d / "man").glob("*" + duoi))]  # noqa: E731
    bt = "data:image/svg+xml;base64," + base64.b64encode((SRC / "anh" / "ban-viec-nho.svg").read_bytes()).decode()   # biểu tượng Bàn Việc (B54, cong-cu/bieu-tuong.py): favicon (cả cửa sổ --app) và logo góc trái
    css = (read("css/dna.css") + read("host-moi/vo.css") + read("host-moi/ban-do/ban-do.css") + read("ban-viec/vo.css") + "".join(man(".css"))).replace("url(BIEU_TUONG)", "url(%s)" % bt)
    js = [read("host-moi/ui.js"), read("host-moi/chuyen-dong.js"), read("ban-viec/api.js"), read("ban-viec/vo.js"), huong_dan()] + man(".js")
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="color-scheme" content="dark"><meta name="ban-viec-giao-dien" content="3"><title>Bàn Việc</title><link rel="icon" href="%s">\n' % bt
            + "<style>\n[hidden]{display:none!important}\n" + css + "</style></head><body>\n"
            + read("ban-viec/vo.html") + "<script>\n" + "".join("{\n" + j + "}\n" for j in js) + "HM.chay();\n</script>\n</body></html>\n")


OUT_HM = SRC.parent / "host-moi.html"    # app Host mới (B38-3): viết từ đầu trong src/host-moi/, máy chủ phục vụ ở /host-moi; đủ bảng kê thì thay index.html


def build_host_moi():
    """App Host mới từ host-moi/: css/dna.css, vo.css, ban-do/*.css, man/*.css; thân vo.html; JS ui.js, chuyen-dong.js (HM.cd, dùng chung
    với trang Bàn Việc), api.js, vo.js, ban-do/*.js, man/*.js
    (mỗi tệp một khối { } riêng, chỉ dùng chung qua HM), cuối cùng HM.chay(). Hợp đồng màn: host-moi/README.md."""
    d = SRC / "host-moi"
    ds = lambda thu, duoi: sorted((d / thu).glob("*" + duoi)) if (d / thu).is_dir() else []  # noqa: E731
    tep = lambda p: p.read_text(encoding="utf-8").replace(chr(13) + chr(10), chr(10))  # noqa: E731
    css = read("css/dna.css") + read("host-moi/vo.css") + "".join(tep(p) for p in ds("ban-do", ".css") + ds("man", ".css"))
    js = [read("host-moi/" + t) for t in ("ui.js", "chuyen-dong.js", "api.js", "vo.js")] + [tep(p) for p in ds("ban-do", ".js") + ds("man", ".js")]
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<meta name="color-scheme" content="dark"><title>Bản đồ công ty</title>\n<style>\n[hidden]{display:none!important}\n' + css + "</style></head><body>\n"
            + read("host-moi/vo.html") + "<script>\n" + "".join("{\n" + j + "}\n" for j in js) + "HM.chay();\n</script>\n</body></html>\n")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # bảng mã mặc định của Windows không in được tiếng Việt
    except Exception:
        pass
    trang = ((OUT, build()), (OUT_B24, build_b24()), (OUT_HM, build_host_moi()))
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
