# -*- coding: utf-8 -*-
"""Chạy toàn bộ kiểm thử của repo: python cong-cu/kiem-thu.py   (thêm tên file, tên lớp hay Lớp.kiểm_thử để chạy một phần)

Công cụ triển khai và người sửa mã gọi lệnh này; CI gọi thẳng van-phong/test_server.py, là cùng một bộ.
In dòng "Ran N tests" và "OK" (hay "FAILED") như unittest; mã thoát 0 khi đạt."""
import os
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    env = dict(os.environ, PYTHONIOENCODING='utf-8', THIENKHU_AUTO_UPDATE='0')
    ma = subprocess.call([sys.executable, os.path.join(GOC, 'van-phong', 'test_server.py')] + sys.argv[1:], cwd=GOC, env=env)
    return ma


if __name__ == '__main__':
    sys.exit(main())
