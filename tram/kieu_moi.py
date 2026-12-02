# -*- coding: utf-8 -*-
"""Cờ giao diện mới của Bàn Việc (B24, research R-01).

BAT là hằng trong tiến trình: không đọc tệp, biến môi trường hay dòng lệnh, nên không bật được từ ngoài. Chỉ bài kiểm trong tests/ bật nó
(tests/khung.py, bat_co). Cờ tắt thì Bàn Việc y như trước. Mô-đun này gỡ hẳn ở PR cuối của B24, khi giao diện mới thay giao diện cũ.
"""
BAT = False


def chu(cu, moi):
    """Chữ cho người đọc: chữ mới khi cờ bật, không thì chữ cũ."""
    return moi if BAT else cu
