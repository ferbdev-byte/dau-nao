# -*- coding: utf-8 -*-
"""Sổ ai lấy tài liệu nào (B35): mỗi lần máy chủ giao một tài liệu cho một bàn ghi một dòng: bàn, tên tệp, lúc, cách lấy.

Không có nội dung tệp. Tên tệp giống bí mật (luật quét tên nhạy cảm của máy chủ) chỉ hiện dạng che ở mọi chỗ xem; lọc theo tên chạy trên tên đã che,
nên gõ chữ không dò ra được tên thật. Sổ là JSONL theo tháng trong thư mục nhật ký của máy chủ, chỉ nối thêm.
"""
import json
import os
import time

from . import ghi_an_toan as gat

CACH = {'tu-dong': 'Tự động', 'duoc-duyet': 'Được duyệt', 'link': 'Theo link', 'zalo': 'Qua Zalo'}
CHE = '•••'


def tep_thang(thu, luc):
    return os.path.join(thu, time.strftime('so-lay-%Y-%m.jsonl', time.localtime(luc)))


def ghi(thu, ban, ten, cach, luc):
    d = {'ban': str(ban)[:80], 'ten': str(ten)[:200], 'luc': int(luc), 'cach': cach if cach in CACH else 'tu-dong'}
    os.makedirs(thu, exist_ok=True)
    gat.noi_dong(tep_thang(thu, luc), json.dumps(d, ensure_ascii=False), ma_hoa='utf-8')
    return d


def doc(thu, now, toi_da=5000):
    """Các dòng của tháng này và tháng trước, mới nhất trước. Dòng hỏng thì bỏ."""
    dau_thang = time.mktime(time.localtime(now)[:2] + (1, 0, 0, 0, 0, 0, -1))
    ds = []
    for p in (tep_thang(thu, dau_thang - 86400), tep_thang(thu, now)):
        for d in gat.doc_dong(p, toi_da_byte=4 * 1024 * 1024):
            try:
                j = json.loads(d)
            except ValueError:
                continue
            if isinstance(j, dict) and isinstance(j.get('luc'), int) and isinstance(j.get('ban'), str) and isinstance(j.get('ten'), str):
                ds.append(j)
    ds.sort(key=lambda j: -j['luc'])
    return ds[:toi_da]


def che(ten, nhay):
    """Tên che khi nhay(tên) đúng: giữ đuôi tệp để biết loại, bỏ phần tên."""
    if not nhay(ten):
        return ten
    duoi = os.path.splitext(ten)[1]
    return CHE + (duoi if len(duoi) <= 8 else '')


def xem(ds, nhay):
    return [{'ban': d['ban'], 'ten': che(d['ten'], nhay), 'luc': d['luc'], 'cach': d.get('cach') if d.get('cach') in CACH else 'tu-dong'} for d in ds]


def loc(ds, ban='', ngay='', ten=''):
    """Lọc các dòng ĐÃ CHE theo bàn (đúng tên), ngày (YYYY-MM-DD giờ máy chủ), chữ trong tên (không phân biệt hoa thường)."""
    ten = (ten or '').lower()
    return [d for d in ds if (not ban or d['ban'] == ban) and (not ngay or time.strftime('%Y-%m-%d', time.localtime(d['luc'])) == ngay)
            and (not ten or ten in d['ten'].lower())]
