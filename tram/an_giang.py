# -*- coding: utf-8 -*-
"""An Giang trên Bàn Việc: xem và sửa trạng thái 105 xã, phường, đặc khu (đã gửi email, đã chốt hợp đồng, số điện thoại, email, ghi chú).

Máy chủ giữ sổ. Bàn Việc đọc bản máy chủ gửi về (_hop-thu\\an-giang-tt.json), và mỗi lần người dùng lưu thì ghi một phiếu
_hop-thu\\an-giang\\<mã>.json để máy chủ ghi vào sổ. Trong lúc chờ máy chủ, lần sửa của máy này hiện ngay trên trang (đè lên bản cũ của máy chủ).
Phiếu máy chủ đã nhận (danh sách "da") thì Bàn Việc dọn. Chưa có file của máy chủ, hay máy chủ báo bàn này không được xem, thì trang ẩn.
Máy chủ báo "sua": false (bàn chỉ được xem) thì trang chỉ xem và Bàn Việc không ghi phiếu (bản 56).
"""
import json
import os
import secrets
import time

HOP_THU, PHIEU, TT = '_hop-thu', 'an-giang', 'an-giang-tt.json'
TRUONG = {'gui': bool, 'hop_dong': bool, 'dt': str, 'email': str, 'ghi': str, 'lien_he': str, 'hen': str, 'tu_choi': bool}
DAI = {'dt': 40, 'email': 200, 'ghi': 1000, 'lien_he': 10, 'hen': 10}     # lien_he, hen: ngày 'YYYY-MM-DD' (máy chủ kiểm lại)
CHO = {}          # thư mục làm việc -> {mã phiếu: {'xa', 'thay', 'luc'}}: lần sửa của máy này máy chủ chưa nhận


def _doc(p):
    try:
        if not 0 < os.path.getsize(p) <= 2000000:
            return None
        with open(p, encoding='utf-8-sig') as f:
            j = json.load(f)
        return j if isinstance(j, dict) else None
    except (OSError, ValueError):
        return None


def xem(thu_muc):
    """{'duoc': bool, 'tt': {mã xã: trạng thái}, 'ls': [...], 'pl': phân loại, 'dx': đề xuất, 'luc'}: bản của máy chủ, cộng các lần sửa máy chủ
    chưa nhận. Phân loại và đề xuất là của máy chủ (máy chủ xếp lại sau khi nhận phiếu). Dọn phiếu máy chủ đã nhận."""
    j = _doc(os.path.join(thu_muc, HOP_THU, TT))
    da = {str(x) for x in (j or {}).get('da') or []}
    d = os.path.join(thu_muc, HOP_THU, PHIEU)
    cho = CHO.setdefault(thu_muc, {})
    for ma in list(cho):
        if ma in da:
            cho.pop(ma, None)
    try:
        for f in os.listdir(d):
            if f.endswith('.json') and f[:-5] in da:
                try:
                    os.remove(os.path.join(d, f))
                except OSError:
                    pass
    except OSError:
        pass
    if not j or j.get('duoc') is not True:
        return {'duoc': False}
    tt = {k: dict(v) for k, v in (j.get('tt') or {}).items() if isinstance(v, dict)}
    for ma, p in sorted(cho.items(), key=lambda x: x[1]['luc']):
        e = tt.setdefault(p['xa'], {})
        if p['luc'] >= e.get('luc', 0):
            e.update(p['thay'], luc=int(p['luc']), ai='Máy này', cho=True)
    return {'duoc': True, 'sua': j.get('sua') is True, 'tt': tt, 'ls': [x for x in j.get('ls') or [] if isinstance(x, dict)][-30:], 'luc': j.get('luc', 0),
            'pl': j.get('pl') if isinstance(j.get('pl'), dict) else {}, 'dx': [x for x in j.get('dx') or [] if isinstance(x, dict)][:10]}


def sua(thu_muc, xa, thay, now=None):
    """Ghi một phiếu sửa cho máy chủ. Trả về mã phiếu. Sai kiểu hay quá dài thì ném ValueError (máy chủ kiểm lại kỹ hơn)."""
    now = time.time() if now is None else now
    xa = str(xa or '')[:80]
    if not xa or not isinstance(thay, dict):
        raise ValueError('Không rõ xã nào.')
    ra = {}
    for k, v in thay.items():
        if k in TRUONG:
            if not isinstance(v, TRUONG[k]) or (TRUONG[k] is str and len(v) > DAI[k]):
                raise ValueError('Giá trị không hợp lệ.')
            ra[k] = v
    if not ra:
        raise ValueError('Không có gì để lưu.')
    ma = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))
    d = os.path.join(thu_muc, HOP_THU, PHIEU)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, ma + '.json')
    with open(p + '.tam', 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'v': 1, 'ma': ma, 'luc': int(now), 'xa': xa, 'thay': ra}, f, ensure_ascii=False)
    os.replace(p + '.tam', p)
    CHO.setdefault(thu_muc, {})[ma] = {'xa': xa, 'thay': ra, 'luc': now}
    return ma
