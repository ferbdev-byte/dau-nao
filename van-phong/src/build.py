#!/usr/bin/env python3
"""Dựng van-phong/index.html của trang điều hành từ src/head.html và src/s1.js … s6.js.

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
THU_VIEN = ("three.min.js", "OrbitControls.js", "gsap.min.js", "lenis.min.js")   # file nằm cạnh index.html; gsap và lenis thiếu thì trang vẫn chạy


def read(name):
    return (SRC / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def build():
    js = "".join(read("s%d.js" % i) for i in range(1, 7))
    page = (read("head.html").rstrip("\n") + "\n"
            + "".join('<script src="%s"></script>\n' % t for t in THU_VIEN)
            + "<script>\n" + js + "</script>\n")
    return SHELL + page + "</body></html>\n"


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # bảng mã mặc định của Windows không in được tiếng Việt
    except Exception:
        pass
    html = build()
    if "--check" in sys.argv:
        old = OUT.read_text(encoding="utf-8").replace("\r\n", "\n") if OUT.exists() else ""
        print("KHỚP" if old == html else "KHÁC: index.html không khớp với src, hãy chạy build.py")
        sys.exit(0 if old == html else 1)
    OUT.write_text(html, encoding="utf-8", newline="\n")
    print("Đã dựng %s (%d ký tự)" % (OUT, len(html)))


if __name__ == "__main__":
    main()
