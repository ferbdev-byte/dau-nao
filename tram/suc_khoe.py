# -*- coding: utf-8 -*-
"""Máy này đang gặp chuyện gì: Bàn Việc tự kiểm mỗi phút, nói cho người dùng bằng lời thường kèm việc cần làm,
và kể mã vấn đề về máy chủ (may-nay.json) để người điều hành biết trước khi người dùng phải gọi.

Về máy chủ chỉ đi mã và số đếm, không đi tên file hay đường dẫn (tên file có thể là giấy tờ riêng).
"""
import os
import shutil
import time
import urllib.parse

O_DAY = 2 * 1024 ** 3          # ổ chứa thư mục làm việc còn dưới chừng này thì báo
CHO_LAU = 30 * 60              # file của máy này chưa lên máy chủ quá chừng này giây thì báo

LOI = {   # mã -> (lời cho người dùng, việc cần làm)
    'mat-may-chu': ('Bàn Việc chưa thấy máy chủ.', 'Kiểm mạng của máy. File trong Gửi lên máy chủ vẫn nằm chờ, không mất; có mạng lại là gửi. Lâu không được thì báo người điều hành.'),
    'dong-bo-tat': ('Bộ đồng bộ (Syncthing) trên máy này không chạy, nên file không lên được máy chủ.', 'Khởi động lại máy. Vẫn vậy thì báo người điều hành.'),
    'o-day': ('Ổ đĩa của máy sắp đầy.', 'Dọn bớt file không cần (thùng rác, Tải về). Ổ đầy thì file mới không lưu và không gửi được.'),
    'gui-ket': ('Có file trong Gửi lên máy chủ chưa gửi được.', 'Thường do file đang mở (Excel, Word). Đóng file rồi bấm Gửi ngay.'),
    'dong-bo-loi': ('Có file trong thư mục làm việc không đồng bộ được.', 'Thường do tên file có ký tự lạ hay đường dẫn quá dài. Đổi tên file ngắn lại, bỏ ký tự lạ.'),
    'cho-lau': ('File của máy này chưa lên máy chủ hơn 30 phút.', 'Để máy bật và nối mạng. Lâu không được thì báo người điều hành.'),
}


def kiem(thu_muc, hg=None, st=None, ma_thu_muc=None, ma_may_chu=None, thay=True, now=None, nho=None):
    """Danh sách vấn đề: [{'ma', 'text', 'lam', 'so', 'ten'}]; 'ten' (tên file kẹt) chỉ để hiện trên máy này.
    st: hàm gọi Syncthing trên máy này (st(đường dẫn) -> json). nho: chỗ nhớ giữa các lần kiểm (lúc bắt đầu chờ)."""
    now = time.time() if now is None else now
    nho = {} if nho is None else nho
    ra = []

    def them(ma, so=1, ten=()):
        t, lam = LOI[ma]
        ra.append({'ma': ma, 'text': t, 'lam': lam, 'so': int(so), 'ten': [str(x)[:200] for x in list(ten)[:10]]})

    if not thay:
        them('mat-may-chu')
    try:
        if shutil.disk_usage(thu_muc).free < O_DAY:
            them('o-day')
    except OSError:
        pass
    if hg is not None:
        ket = list(getattr(hg, 'so', {}).get('ket') or [])
        if ket:
            them('gui-ket', len(ket), ket)
    if st is None:
        return ra
    try:
        st('/rest/system/ping')
    except Exception:
        them('dong-bo-tat')
        return ra
    if not ma_thu_muc:
        return ra
    q = urllib.parse.quote(ma_thu_muc, safe='')
    try:
        loi = (st('/rest/folder/errors?folder=' + q) or {}).get('errors') or []
        if loi:
            them('dong-bo-loi', len(loi), [os.path.basename(str(x.get('path', ''))) for x in loi if isinstance(x, dict)])
    except Exception:
        pass
    if ma_may_chu and thay:
        try:
            c = st('/rest/db/completion?folder=%s&device=%s' % (q, urllib.parse.quote(ma_may_chu, safe=''))) or {}
            con = int(c.get('needItems') or 0) + int(c.get('needDeletes') or 0)
        except Exception:
            con = 0
        if con:
            nho.setdefault('cho_tu', now)
            if now - nho['cho_tu'] > CHO_LAU:
                them('cho-lau', con)
        else:
            nho.pop('cho_tu', None)
    return ra


def ma_gui(ds):
    """Phần kể về máy chủ: chỉ mã và số đếm."""
    return [{'ma': x['ma'], 'so': x['so']} for x in ds if x.get('ma') in LOI][:10]
