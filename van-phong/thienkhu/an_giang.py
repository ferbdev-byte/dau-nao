# -*- coding: utf-8 -*-
"""An Giang: theo dõi gửi email và chốt hợp đồng với 105 xã, phường, đặc khu của tỉnh An Giang (đem từ angiang-checker vào máy chủ).

Danh sách xã, email gốc và bản đồ đã rút gọn nằm trong van-phong/vendor/an-giang.json (dựng bằng cong-cu/an_giang_du_lieu.py).
Trạng thái của từng xã nằm trên máy chủ, không còn trên Supabase: đã gửi email, đã chốt hợp đồng, số điện thoại, email sửa tay, ghi chú.
Mỗi trường giữ lúc sửa và người sửa riêng: hai bàn sửa hai trường của cùng một xã thì cả hai đều giữ; cùng một trường thì lần sửa sau thắng
(bàn mất mạng rồi gửi phiếu cũ tới muộn thì phiếu cũ không đè lần sửa mới hơn). Đây là mã thuần: đọc ghi file do máy chủ lo (may_chu/an_giang.py).
"""
import json
import os
import re

NEN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'vendor', 'an-giang.json')
MUC = 'An Giang'                 # tên mục trong phan_quyen: bàn có mục này (hay "*") mới thấy trang An Giang
TRUONG = {'gui': bool, 'hop_dong': bool, 'dt': str, 'email': str, 'ghi': str}
DAI = {'dt': 40, 'email': 200, 'ghi': 1000}
LICH_SU = 300                    # số lần sửa giữ lại để xem ai sửa gì
_EMAIL = re.compile(r'^[^\s@<>"]+@[^\s@<>"]+\.[^\s@<>"]+$')
_DT = re.compile(r'^[0-9+ ().\-/,;]*$')
_NAP = {}


def danh_sach(nen=NEN):
    """{mã xã: thông tin gốc} từ file nền. Đọc một lần, đổi file thì đọc lại."""
    try:
        mt = os.path.getmtime(nen)
    except OSError:
        return {}
    if _NAP.get('p') != (nen, mt):
        try:
            with open(nen, encoding='utf-8') as f:
                xa = json.load(f).get('xa') or []
        except (OSError, ValueError, AttributeError):
            xa = []
        _NAP.update(p=(nen, mt), ds={str(x['ma']): x for x in xa if isinstance(x, dict) and x.get('ma')})
    return _NAP['ds']


def kiem(thay):
    """Các trường hợp lệ của một lần sửa: {trường: giá trị đã gọn}. Sai kiểu, quá dài, email hay số điện thoại không đúng dạng thì ném ValueError."""
    if not isinstance(thay, dict) or not thay:
        raise ValueError('Không có gì để lưu.')
    ra = {}
    for k, v in thay.items():
        if k not in TRUONG:
            continue
        if TRUONG[k] is bool:
            if not isinstance(v, bool):
                raise ValueError('Giá trị không hợp lệ.')
            ra[k] = v
            continue
        if not isinstance(v, str):
            raise ValueError('Giá trị không hợp lệ.')
        v = ' '.join(v.split()) if k != 'ghi' else v.strip().replace('\r\n', '\n')
        if len(v) > DAI[k]:
            raise ValueError({'dt': 'Số điện thoại dài quá.', 'email': 'Email dài quá.', 'ghi': 'Ghi chú dài quá %d chữ.' % DAI['ghi']}[k])
        if k == 'dt' and not _DT.match(v):
            raise ValueError('Số điện thoại chỉ gồm chữ số, dấu cách, + và dấu gạch.')
        if k == 'email' and v and not all(_EMAIL.match(e) for e in re.split(r'[\s,;]+', v) if e):
            raise ValueError('Email không đúng dạng (ví dụ ten@angiang.gov.vn).')
        ra[k] = v
    if not ra:
        raise ValueError('Không có gì để lưu.')
    return ra


def sua(so, ma, thay, ai, luc, ds=None):
    """Ghi một lần sửa vào sổ so = {'tt': {mã: {trường: giá trị, '_luc': {trường: lúc}, '_ai': {trường: người}}}, 'ls': [...]}.
    Trả về các trường thật sự đổi (rỗng khi lần sửa này cũ hơn lần đã ghi). Mã xã lạ hay giá trị sai thì ném ValueError."""
    ds = danh_sach() if ds is None else ds
    ma = str(ma or '')
    if ma not in ds:
        raise ValueError('Không có xã này trong danh sách An Giang.')
    thay = kiem(thay)
    luc = float(luc)
    e = so.setdefault('tt', {}).setdefault(ma, {})
    lu, ng = e.setdefault('_luc', {}), e.setdefault('_ai', {})
    doi = {}
    for k, v in thay.items():
        if lu.get(k, 0) > luc:
            continue                     # đã có lần sửa mới hơn
        lu[k], ng[k] = luc, str(ai)[:60]
        if e.get(k, '' if TRUONG[k] is str else False) != v:
            e[k] = v
            doi[k] = v
    if doi:
        so.setdefault('ls', []).append({'luc': int(luc), 'ai': str(ai)[:60], 'ma': ma, 'ten': ds[ma].get('ten', ma), 'thay': doi})
        del so['ls'][:-LICH_SU]
    return doi


def gon(so):
    """Bản gọn cho trang: {mã: {gui, hop_dong, dt, email, ghi, luc, ai}} (luc, ai: lần sửa gần nhất của xã đó)."""
    ra = {}
    for ma, e in (so.get('tt') or {}).items():
        lu = e.get('_luc') or {}
        k = max(lu, key=lu.get) if lu else ''
        ra[ma] = {'gui': bool(e.get('gui')), 'hop_dong': bool(e.get('hop_dong')), 'dt': e.get('dt', ''), 'email': e.get('email', ''), 'ghi': e.get('ghi', ''),
                  'luc': int(lu.get(k, 0)), 'ai': (e.get('_ai') or {}).get(k, '')}
    return ra


def dem(so, ds=None):
    """Số xã: tất cả, đã gửi email, đã chốt hợp đồng, chưa gửi."""
    ds = danh_sach() if ds is None else ds
    tt = so.get('tt') or {}
    chot = sum(1 for m in ds if (tt.get(m) or {}).get('hop_dong'))
    gui = sum(1 for m in ds if (tt.get(m) or {}).get('gui') or (tt.get(m) or {}).get('hop_dong'))
    return {'tat': len(ds), 'gui': gui, 'chot': chot, 'cho': len(ds) - gui}
