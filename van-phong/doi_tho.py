# -*- coding: utf-8 -*-
"""Chạy một Bàn Việc của đội máy chủ và tự thoát khi máy chủ (tiến trình cha) không còn.

Máy chủ được canh gác khởi động lại mỗi lần cập nhật. Không có file này thì các Bàn Việc con sẽ sống tiếp sau khi máy chủ cũ chết,
và máy chủ mới lại mở thêm một bộ nữa: hai trợ lý cùng tên giành việc của nhau.

Dùng: python doi_tho.py <pid máy chủ> <các tham số của tram.py>"""
import os
import sys
import threading
import time


def cha_con_song(pid):
    if os.name != 'nt':
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    import ctypes
    h = ctypes.windll.kernel32.OpenProcess(0x100000, False, pid)        # SYNCHRONIZE
    if not h:
        return False
    try:
        return ctypes.windll.kernel32.WaitForSingleObject(h, 0) != 0     # 0 = tiến trình đã kết thúc
    finally:
        ctypes.windll.kernel32.CloseHandle(h)


def canh(pid):
    while cha_con_song(pid):
        time.sleep(5)
    os._exit(0)


if __name__ == '__main__':
    cha = int(sys.argv[1])
    threading.Thread(target=canh, args=(cha,), daemon=True).start()
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tram'))
    import tram
    sys.exit(tram.main(sys.argv[2:]))
