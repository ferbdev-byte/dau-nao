# -*- coding: utf-8 -*-
"""Góp ý của các bàn gửi người điều hành, phía máy chủ.

Bàn Việc ghi mỗi góp ý thành một file trong _hop-thu\\gop-y của bàn đó. Ở đây đọc các file đó, và ghi lời đáp của người điều hành vào
_hop-thu\\gop-y-tra\\<mã>.json của đúng bàn đó (file duy nhất trung tâm tạo cho việc này; không sửa, không xoá file của bàn).
Góp ý là dữ liệu do máy nhân viên gửi lên: chỉ hiện cho người điều hành đọc. Không đoạn nào ở đây đưa nội dung góp ý cho đầu não hay quản lý,
nên một câu trong góp ý không thể thành lệnh cho máy.
Danh sách loại phải khớp với tram/gop_y.py (hai bên không dùng chung mã; hợp đồng nằm trong docs/GIAO-THUC.md).
"""
import json
import os
import re

HOP_THU, GUI, TRA = '_hop-thu', 'gop-y', 'gop-y-tra'
LOAI = ('Bàn Việc bị lỗi', 'Máy xếp sai giấy tờ', 'Đề nghị thêm', 'Khác')
DAI, DAI_TRA, MOI_BAN = 800, 600, 40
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


def doc(kho, ban_ds):
    """Mọi góp ý của các bàn, mới nhất trước: [{'ban', 'ma', 'loai', 'nd', 'nguoi', 'may', 'luc', 'xem', 'tra'}]. File không đúng dạng thì bỏ qua."""
    ra = []
    for ban in ban_ds:
        goc = os.path.join(kho, 'Nhan-vien', ban, HOP_THU)
        try:
            ten = sorted((f for f in os.listdir(os.path.join(goc, GUI)) if f.endswith('.json') and _MA.match(f[:-5])), reverse=True)[:MOI_BAN]
        except OSError:
            continue
        for f in ten:
            j = _doc(os.path.join(goc, GUI, f))
            if not j or j.get('ma') != f[:-5]:
                continue
            tr = _doc(os.path.join(goc, TRA, f)) or {}
            ra.append({'ban': ban, 'ma': f[:-5], 'loai': j.get('loai') if j.get('loai') in LOAI else 'Khác', 'nd': _chu(j.get('nd'), DAI), 'nguoi': _chu(j.get('nguoi'), 60),
                       'may': _chu(j.get('may'), 40), 'luc': j.get('luc') if isinstance(j.get('luc'), int) and not isinstance(j.get('luc'), bool) else 0,
                       'xem': bool(tr.get('xem')), 'tra': _chu(tr.get('tra'), DAI_TRA)})
    ra.sort(key=lambda x: (-x['luc'], x['ban'], x['ma']))
    return ra


def da_xem(kho, ban, ma, tra, now):
    """Người điều hành đã xem một góp ý, kèm lời đáp nếu có. Ném ValueError kèm câu nói khi không nhận."""
    if not _MA.match(str(ma or '')) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9\-]{0,39}', str(ban or '')):
        raise ValueError('Không có góp ý đó.')
    goc = os.path.join(kho, 'Nhan-vien', ban, HOP_THU)
    if not _doc(os.path.join(goc, GUI, ma + '.json')):
        raise ValueError('Góp ý đó không còn.')
    loi = _chu(tra, DAI_TRA + 1)
    if len(loi) > DAI_TRA:
        raise ValueError('Lời đáp dài quá %d ký tự.' % DAI_TRA)
    cu = _doc(os.path.join(goc, TRA, ma + '.json')) or {}
    os.makedirs(os.path.join(goc, TRA), exist_ok=True)
    p = os.path.join(goc, TRA, ma + '.json')
    with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'v': 1, 'ma': ma, 'xem': True, 'tra': loi or _chu(cu.get('tra'), DAI_TRA), 'luc': int(now)}, f, ensure_ascii=False)
    os.replace(p + '.tmp', p)
    return bool(loi)


def tom(ds, tu):
    """(số góp ý mới từ lúc `tu`, số góp ý chưa xem)."""
    return sum(1 for g in ds if g['luc'] >= tu), sum(1 for g in ds if not g['xem'])
