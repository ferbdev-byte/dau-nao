# -*- coding: utf-8 -*-
"""Góp ý của người dùng Bàn Việc gửi người điều hành.

Mỗi góp ý là một file nhỏ trong _hop-thu\\gop-y của thư mục làm việc; Syncthing đưa về máy chủ, người điều hành đọc trên trang điều hành.
Lời đáp của người điều hành về theo đường ngược lại, trong _hop-thu\\gop-y-tra\\<mã>.json. Bàn Việc không sửa file máy chủ đặt xuống.
Góp ý là lời nhắn cho người, không phải lệnh cho máy: không trợ lý nào đọc hay làm theo nó.
Danh sách loại ở đây phải khớp với thienkhu/gop_y.py trên máy chủ (hai bên không dùng chung mã; hợp đồng nằm trong docs/GIAO-THUC.md).
"""
import json
import os
import re
import secrets
import time

HOP_THU, GUI, TRA = '_hop-thu', 'gop-y', 'gop-y-tra'
LOAI = ('Bàn Việc bị lỗi', 'Máy xếp sai giấy tờ', 'Đề nghị thêm', 'Khác')
DAI, NGAN, MOI_NGAY = 800, 5, 10
_MA = re.compile(r'\d{8}-\d{6}-[0-9a-f]{4}$')


def _chu(v, n):
    return ' '.join(''.join(c if c >= ' ' and c != '\x7f' else ' ' for c in str(v if v is not None else '')).split())[:n]


def _doc(p, toi_da=8000):
    try:
        if os.path.islink(p) or not 0 < os.path.getsize(p) <= toi_da:
            return None
        with open(p, encoding='utf-8-sig') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    return j if isinstance(j, dict) else None


def gui(thu_muc, loai, noi_dung, nguoi='', may='', now=None):
    """Ghi một góp ý. Trả về mã. Ném ValueError kèm câu nói cho người dùng khi không nhận."""
    now = time.time() if now is None else now
    nd = _chu(noi_dung, DAI + 1)
    if loai not in LOAI:
        raise ValueError('Chọn góp ý này thuộc loại nào.')
    if len(nd) < NGAN:
        raise ValueError('Viết vài chữ để người điều hành hiểu bạn muốn nói gì.')
    if len(nd) > DAI:
        raise ValueError('Góp ý dài quá %d ký tự. Viết gọn lại, hoặc chia làm hai lần gửi.' % DAI)
    d = os.path.join(thu_muc, HOP_THU, GUI)
    os.makedirs(d, exist_ok=True)
    ngay = time.strftime('%Y%m%d', time.localtime(now))
    if sum(1 for f in os.listdir(d) if f.startswith(ngay) and f.endswith('.json') and _MA.match(f[:-5])) >= MOI_NGAY:
        raise ValueError('Hôm nay bạn đã gửi %d góp ý. Việc gấp thì nhắn thẳng người điều hành.' % MOI_NGAY)
    ma = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))
    p = os.path.join(d, ma + '.json')
    with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'v': 1, 'ma': ma, 'loai': loai, 'nd': nd, 'nguoi': _chu(nguoi, 60), 'may': _chu(may, 40), 'luc': int(now)}, f, ensure_ascii=False)
    os.replace(p + '.tmp', p)
    return ma


def xem(thu_muc, n=8):
    """Những góp ý bàn này đã gửi, mới nhất trước, kèm lời đáp nếu người điều hành đã xem."""
    d, t = os.path.join(thu_muc, HOP_THU, GUI), os.path.join(thu_muc, HOP_THU, TRA)
    try:
        ten = sorted((f for f in os.listdir(d) if f.endswith('.json') and _MA.match(f[:-5])), reverse=True)[:n]
    except OSError:
        ten = []
    ra = []
    for f in ten:
        j = _doc(os.path.join(d, f))
        if not j or j.get('ma') != f[:-5] or j.get('loai') not in LOAI:
            continue
        tr = _doc(os.path.join(t, f)) or {}
        ra.append({'ma': j['ma'], 'loai': j['loai'], 'nd': _chu(j.get('nd'), DAI), 'luc': j.get('luc') if isinstance(j.get('luc'), int) else 0,
                   'xem': bool(tr.get('xem')), 'tra': _chu(tr.get('tra'), 600)})
    return {'ds': ra, 'loai': list(LOAI), 'dai': DAI}
