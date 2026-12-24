# -*- coding: utf-8 -*-
"""B236: canh Syncthing của máy chủ. Năm phút một lần hỏi Syncthing tại chỗ (syncthing_tai_cho, chỉ GET 127.0.0.1) và giữ trạng thái;
Syncthing chết hay mất nối quá 15 phút thì bao_cao.attention đưa lên Cần để ý (quy tắc ở mien.syncthing_do_moi, mien.syncthing_can_de_y).
Trước đây Syncthing chết chỉ lộ ra khi các bàn im trong giờ làm."""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import syncthing_tai_cho  # noqa: E402

NHIP_STC = 300
STC = {}      # trạng thái canh mới nhất (mien.syncthing_do_moi); không có khoá API


def stc_luot(now=None, do=syncthing_tai_cho.do):
    """Một lượt đo: cập nhật STC."""
    tt = mien.syncthing_do_moi(dict(STC) or None, do(), time.time() if now is None else now)
    with lock:
        STC.clear()
        STC.update(tt)


def stc_can_de_y(now):
    with lock:
        tt = dict(STC)
    return mien.syncthing_can_de_y(tt, now)


def stc_loop():
    while True:
        try:
            stc_luot()
        except Exception:
            logerr()
        time.sleep(NHIP_STC)
