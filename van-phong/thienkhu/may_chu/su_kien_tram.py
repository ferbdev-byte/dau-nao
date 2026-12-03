# -*- coding: utf-8 -*-
"""Luồng sự kiện bàn ⇄ máy chủ cho trang (B44, hình động của B45): GET /api/su-kien-tram, kiểu text/event-stream.

Mỗi sự kiện chỉ có loai, ban, viec, nhan (một câu ngắn máy chủ tự soạn), luc: không bao giờ có nội dung file hay nguyên câu hỏi
(mien.su_kien_tram lọc). Chỉ giữ trong bộ nhớ, không ghi đĩa. Ai làm gì thì gọi phat(); trang nghe qua phuc_vu().
"""
import collections
import json
import threading
import time

from thienkhu import mien

GIU = 200           # số sự kiện giữ lại cho trang nối lại (Last-Event-ID) bắt kịp
TOI_DA_NGHE = 8     # mỗi người nghe giữ một luồng của máy chủ: giới hạn để không ai chiếm hết
NHIP = 15           # giây: không có gì thì gửi một dòng chú thích để kết nối không bị cắt
SONG = 600          # giây: mỗi kết nối tự đóng sau chừng này, trình duyệt tự nối lại

_cv = threading.Condition()
_ds = collections.deque(maxlen=GIU)
_tt = {'so': 0, 'nghe': 0}


def phat(loai, ban, viec, nhan, luc=None):
    """Đưa một sự kiện vào luồng. Sai loại hay việc thì bỏ, trả None; không bao giờ làm hỏng việc của người gọi."""
    e = mien.su_kien_tram(loai, ban, viec, nhan, time.time() if luc is None else luc)
    if e is None:
        return None
    with _cv:
        _tt['so'] += 1
        _ds.append((_tt['so'], e))
        _cv.notify_all()
        return _tt['so']


def sau(id_cu):
    """Các sự kiện có số lớn hơn id_cu, cũ trước."""
    with _cv:
        return [(i, e) for i, e in _ds if i > id_cu]


def nhan_cho():
    """Giữ một chỗ nghe. Hết chỗ thì False."""
    with _cv:
        if _tt['nghe'] >= TOI_DA_NGHE:
            return False
        _tt['nghe'] += 1
        return True


def tra_cho():
    with _cv:
        _tt['nghe'] = max(0, _tt['nghe'] - 1)


def khung(i, e):
    """Một khung SSE: id để nối lại, data là JSON một dòng."""
    return ('id: %d\ndata: %s\n\n' % (i, json.dumps(e, ensure_ascii=False))).encode('utf-8')


def tu_dau(last_id):
    """Số sự kiện bắt đầu gửi. Kết nối mới (không có Last-Event-ID) chỉ nhận sự kiện từ giờ, không vẽ lại chuyện cũ;
    nối lại thì bắt kịp phần đã lỡ. Số lạ hay lớn hơn số hiện có (máy chủ vừa khởi động lại) thì coi như kết nối mới."""
    with _cv:
        so = _tt['so']
    try:
        i = int(last_id)
    except (TypeError, ValueError):
        return so
    return i if 0 <= i <= so else so


def phuc_vu(viet, id_cu, song=None, nhip=NHIP):
    """Gửi sự kiện sau id_cu cho một người nghe tới khi hết hạn hay người nghe đóng (viet ném OSError). Người gọi đã giữ chỗ (nhan_cho)."""
    het = time.monotonic() + (SONG if song is None else song)     # đọc SONG lúc gọi: kiểm thử đặt 0 để trình duyệt không cửa sổ không chờ mãi
    viet(b'retry: 3000\n\n')
    while time.monotonic() < het:
        moi = sau(id_cu)
        if not moi:
            with _cv:
                _cv.wait(min(nhip, max(0.0, het - time.monotonic())))
            moi = sau(id_cu)
            if not moi:
                viet(b': nhip\n\n')
                continue
        for i, e in moi:
            viet(khung(i, e))
            id_cu = i
