# -*- coding: utf-8 -*-
"""Thư mục được chia sẻ, xem ngay trên Bàn Việc: máy chủ giữ bản, bàn nhìn danh mục rồi lấy file mình cần, không phải nhớ tên.

Mục Google Drive người khác chia sẻ cho bàn này (kể cả người đã nghỉ, tài khoản đã đóng) nằm trên máy chủ. Máy chủ gửi danh mục vào
_hop-thu\\thu-muc-chung (tên, thư mục, cỡ, ngày từng file). Bấm Lấy về (một file, hay cả một thư mục): Bàn Việc ghi phiếu vào _hop-thu\\xin-chung, máy chủ chép file vào
Tai-lieu-nhan và trả lời trong _hop-thu\\xin-chung-tra. Bàn Việc dùng danh mục mới nhất, dọn bản cũ; không sửa file máy chủ đặt xuống.
Hợp đồng: docs/GIAO-THUC.md mục 17.
"""
import json
import os
import re
import secrets
import time

HOP_THU, DANH_MUC, XIN, TRA = '_hop-thu', 'thu-muc-chung', 'xin-chung', 'xin-chung-tra'
_MA = re.compile(r'^\d{8}-\d{6}-[0-9a-f]{4}$')


def _cac(d):
    try:
        return sorted(f for f in os.listdir(d) if f.endswith('.json') and _MA.match(f[:-5]))
    except OSError:
        return []


def _doc(p, toi_da=8 * 2 ** 20):
    try:
        if not 0 < os.path.getsize(p) <= toi_da:
            return None
        with open(p, encoding='utf-8-sig') as f:
            j = json.load(f)
        return j if isinstance(j, dict) else None
    except (OSError, ValueError):
        return None


_NHO = {}


def danh_muc(thu_muc):
    """Danh mục mới nhất máy chủ gửi: [{id, ten, ban, ds: [{duong, kb, luc}]}]. Bản cũ (trừ bản mới nhất) thì dọn. Nhớ theo tên file mới nhất."""
    d = os.path.join(thu_muc, HOP_THU, DANH_MUC)
    ten = _cac(d)
    khoa = (thu_muc, ten[-1] if ten else '')
    if _NHO.get('khoa') == khoa:
        return _NHO['ra']
    _NHO.update(khoa=khoa, ra=_danh_muc(d, ten))
    return _NHO['ra']


def _danh_muc(d, ten):
    for f in ten[:-1]:
        try:
            os.remove(os.path.join(d, f))
        except OSError:
            pass
    j = _doc(os.path.join(d, ten[-1])) if ten else None
    ra = []
    for m in (j or {}).get('muc') or []:
        if isinstance(m, dict) and isinstance(m.get('ds'), list):
            ra.append({'id': str(m.get('id', ''))[:120], 'ten': str(m.get('ten', ''))[:200], 'ban': str(m.get('ban', ''))[:60],
                       'ds': [{'duong': str(x.get('duong', ''))[:500], 'kb': int(x.get('kb') or 0), 'luc': int(x.get('luc') or 0)}
                              for x in m['ds'][:50000] if isinstance(x, dict) and x.get('duong')]})
    return ra


def tom(thu_muc):
    """Gọn cho trang (mỗi giây): số mục, số file. Danh mục đủ thì trang hỏi riêng khi mở."""
    dm = danh_muc(thu_muc)
    return {'so_muc': len(dm), 'so_tep': sum(len(m['ds']) for m in dm)}


def xin(thu_muc, ma, duong, now=None, thu=None):
    """Ghi phiếu xin một file, hay cả một thư mục (thu: đường dẫn thư mục trong mục, '' là cả mục). Trả về mã phiếu. ValueError khi không có trong danh mục."""
    if thu is not None:
        thu = thu.strip('/')
        if '..' in thu.split('/') or not any(m['id'] == ma and any(x['duong'].startswith(thu + '/' if thu else '') for x in m['ds']) for m in danh_muc(thu_muc)):
            raise ValueError('Thư mục này không còn file nào trên máy chủ.')
    elif not any(m['id'] == ma and any(x['duong'] == duong for x in m['ds']) for m in danh_muc(thu_muc)):
        raise ValueError('File này không còn trong thư mục được chia sẻ.')
    now = time.time() if now is None else now
    p = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))
    d = os.path.join(thu_muc, HOP_THU, XIN)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, p + '.json.tam'), 'w', encoding='utf-8') as f:
        json.dump(dict({'v': 1, 'ma': p, 'id': ma, 'luc': int(now)}, **({'thu_muc': thu} if thu is not None else {'duong': duong})), f, ensure_ascii=False)
    os.replace(os.path.join(d, p + '.json.tam'), os.path.join(d, p + '.json'))
    don(thu_muc, now)
    return p


def tra(thu_muc, ma):
    return _doc(os.path.join(thu_muc, HOP_THU, TRA, ma + '.json'), 8000)


def don(thu_muc, now=None):
    """Phiếu xin và câu trả lời cũ hơn hai ngày thì dọn."""
    now = time.time() if now is None else now
    for con in (XIN, TRA):
        d = os.path.join(thu_muc, HOP_THU, con)
        for f in _cac(d):
            try:
                if now - time.mktime(time.strptime(f[:15], '%Y%m%d-%H%M%S')) > 2 * 86400:
                    os.remove(os.path.join(d, f))
            except (OSError, ValueError):
                continue
