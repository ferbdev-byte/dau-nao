# -*- coding: utf-8 -*-
"""An Giang: theo dõi gửi email và chốt hợp đồng với 105 xã, phường, đặc khu của tỉnh An Giang (đem từ angiang-checker vào máy chủ).

Danh sách xã, email gốc và bản đồ đã rút gọn nằm trong van-phong/vendor/an-giang.json (dựng bằng cong-cu/an_giang_du_lieu.py).
Trạng thái của từng xã nằm trên máy chủ, không còn trên Supabase: đã gửi email, đã chốt hợp đồng, số điện thoại, email sửa tay, ghi chú.
Mỗi trường giữ lúc sửa và người sửa riêng: hai bàn sửa hai trường của cùng một xã thì cả hai đều giữ; cùng một trường thì lần sửa sau thắng
(bàn mất mạng rồi gửi phiếu cũ tới muộn thì phiếu cũ không đè lần sửa mới hơn). Đây là mã thuần: đọc ghi file do máy chủ lo (may_chu/an_giang.py).

Máy chủ không chỉ giữ sổ: phan_loai() xếp mỗi xã vào một nhóm theo việc nên làm tiếp (chờ trả lời, cần gọi lại, đã nguội, gửi được ngay, xin email,
thiếu liên hệ), dựa vào số ngày từ lúc gửi email và xã đó có gần xã đã chốt không. de_xuat() gom các nhóm thành đề xuất có thứ tự ưu tiên
(gần xã đã chốt trước, gần Rạch Giá trước) để đưa vào Cần để ý, báo cáo sáng, trang An Giang, và giao thành việc cho bàn phụ trách.
"""
import json
import math
import os
import re

NEN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'vendor', 'an-giang.json')
MUC = 'An Giang'                 # tên mục trong phan_quyen: bàn có mục này (hay "*") mới thấy trang An Giang
TRUONG = {'gui': bool, 'hop_dong': bool, 'dt': str, 'email': str, 'ghi': str}
DAI = {'dt': 40, 'email': 200, 'ghi': 1000}
LICH_SU = 300                    # số lần sửa giữ lại để xem ai sửa gì
DIEU_HANH = 'Người điều hành'    # người sửa của lệnh ag_sua trên trang máy chủ
NGUOI_CU = 'App cũ'              # người sửa ghi cho dấu đem từ angiang-checker
KM = 0.1159                      # km chim bay cho một đơn vị toạ độ bản đồ (khung rộng 2000): đo từ cột km (cách Rạch Giá) của file nền
GAN_KM = 15                      # xã cách một xã đã chốt trong chừng này km là gần xã đã chốt: dễ chốt hơn, nêu tên xã đó khi gọi hay gửi
CHO_NGAY, NGUOI_NGAY = 7, 30     # gửi email chưa tới 7 ngày: chờ xã trả lời; 7 tới 30 ngày: cần gọi lại; hơn 30 ngày: email đã nguội
NGAY = 86400
NHOM = {   # nhóm -> (tên ngắn, việc nên làm)
    'chot': ('Đã chốt', 'Đã chốt hợp đồng.'),
    'cho_tl': ('Chờ trả lời', 'Chờ xã trả lời.'),
    'goi_lai': ('Cần gọi lại', 'Chưa chốt: gọi điện hỏi xã đã nhận email chưa, cần gì thêm để chốt.'),
    'nguoi': ('Đã nguội', 'Email đã nguội: gửi lại kèm hồ sơ năng lực rồi gọi điện.'),
    'gui_ngay': ('Gửi được ngay', 'Đã có email mà chưa gửi: gửi ngay.'),
    'xin_email': ('Xin email', 'Chưa có email nhưng có số điện thoại: gọi xin email.'),
    'thieu': ('Thiếu liên hệ', 'Chưa có email lẫn số điện thoại: tìm trên trang của xã hay gọi UBND xã, ghi lại email hay số tìm được.'),
}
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


def _co_email(x, e):
    return bool((e.get('email') or '').strip() or x.get('email'))


def phan_loai(so, now, ds=None):
    """{mã xã: {'nhom', 'ten' (tên nhóm), 'loi' (việc nên làm), 'ngay' (số ngày từ lúc đánh dấu đã gửi email, None khi chưa gửi),
    'gan' (mã xã đã chốt gần nhất trong GAN_KM, '' khi không có), 'gan_km', 'gan_so' (số xã đã chốt trong GAN_KM)}} cho mọi xã trong danh sách."""
    ds = danh_sach() if ds is None else ds
    tt = so.get('tt') or {}
    chot = [m for m in ds if (tt.get(m) or {}).get('hop_dong') and ds[m].get('tam')]
    ra = {}
    for m, x in ds.items():
        e = tt.get(m) or {}
        r = {'nhom': 'chot', 'ngay': None, 'gan': '', 'gan_km': None, 'gan_so': 0}
        if not e.get('hop_dong'):
            kc = sorted((math.dist(x['tam'], ds[c]['tam']) * KM, c) for c in chot) if x.get('tam') else []
            kc = [(k, c) for k, c in kc if k <= GAN_KM]
            if kc:
                r.update(gan=kc[0][1], gan_km=round(kc[0][0], 1), gan_so=len(kc))
            if e.get('gui'):
                r['ngay'] = max(0, int((now - float((e.get('_luc') or {}).get('gui', now))) // NGAY))
                r['nhom'] = 'cho_tl' if r['ngay'] < CHO_NGAY else 'goi_lai' if r['ngay'] <= NGUOI_NGAY else 'nguoi'
            elif _co_email(x, e):
                r['nhom'] = 'gui_ngay'
            else:
                r['nhom'] = 'xin_email' if (e.get('dt') or '').strip() else 'thieu'
        loi = NHOM[r['nhom']][1]
        if r['ngay'] is not None:
            loi = ('Gửi email %d ngày trước. ' % r['ngay'] if r['ngay'] else 'Gửi email hôm nay. ') + loi
        if r['gan']:
            loi += ' Gần %s (%s km) đã chốt: nêu tên xã đó khi liên hệ.' % (ds[r['gan']].get('ten', r['gan']), r['gan_km'])
        r.update(ten=NHOM[r['nhom']][0], loi=loi)
        ra[m] = r
    return ra


DE_XUAT = (   # (mã, các nhóm, mức trong Cần để ý, lời mở ({n}: số xã), gợi ý). Thứ tự xã trong mỗi đề xuất: xem _THU_TU
    ('goi-lai', ('goi_lai',), 'vua', '{n} xã đã gửi email quá %d ngày mà chưa chốt' % CHO_NGAY,
     'Gọi điện hỏi xã đã nhận email chưa, cần gì thêm để chốt. Gọi xong ghi kết quả vào ghi chú của xã.'),
    ('gui-lai', ('nguoi',), 'vua', '{n} xã đã gửi email hơn %d ngày mà chưa chốt' % NGUOI_NGAY,
     'Email đã nguội: gửi lại kèm hồ sơ năng lực rồi gọi điện. Xã gần xã đã chốt thì nêu tên xã đó.'),
    ('gui-ngay', ('gui_ngay',), 'thap', '{n} xã đã có email mà chưa gửi',
     'Gửi trước cho xã đứng đầu danh sách: quanh đó đã có nhiều xã chốt, lại gần Rạch Giá.'),
    ('tim-lien-he', ('xin_email', 'thieu'), 'thap', '{n} xã chưa có email',
     'Xã có số điện thoại thì gọi xin email; còn lại tìm trên trang của xã hay gọi UBND xã. Tìm được thì ghi vào ô Email của xã.'),
)

_THU_TU = {   # khoá xếp xã trong từng đề xuất (r: phân loại của xã, km: cách Rạch Giá)
    'goi-lai': lambda r, km: (-r['ngay'], -r['gan_so'], km),                       # gửi lâu nhất trước: sắp nguội
    'gui-lai': lambda r, km: (-r['gan_so'], r['ngay'], km),                        # quanh đó nhiều xã đã chốt trước, rồi email mới nguội trước
    'gui-ngay': lambda r, km: (-r['gan_so'], km),                                   # quanh đó nhiều xã đã chốt trước, rồi gần Rạch Giá trước
    'tim-lien-he': lambda r, km: (r['nhom'] != 'xin_email', -r['gan_so'], km),     # có số điện thoại để xin email trước
}


def de_xuat(so, now, ds=None, pl=None):
    """Đề xuất việc nên làm tiếp, nặng trước nhẹ sau: [{'ma', 'muc', 'so', 'tieu', 'text', 'goi_y', 'xa': [mã xã theo thứ tự ưu tiên]}]."""
    ds = danh_sach() if ds is None else ds
    pl = phan_loai(so, now, ds) if pl is None else pl
    ra = []
    for ma, nhom, muc, mo, goi_y in DE_XUAT:
        xa = [m for m in ds if pl[m]['nhom'] in nhom]
        if not xa:
            continue
        xa.sort(key=lambda m: (_THU_TU[ma](pl[m], ds[m].get('km', 999)), m))
        tieu = mo.format(n=len(xa))
        ten = []
        for m in xa[:5]:
            r, t = pl[m], []
            if r['ngay'] is not None:
                t.append('%d ngày' % r['ngay'])
            if r['gan_so'] > 1:
                t.append('quanh đó %d xã đã chốt' % r['gan_so'])
            elif r['gan']:
                t.append('gần %s đã chốt' % ds[r['gan']].get('ten', r['gan']))
            ten.append(ds[m].get('ten', m) + (' (%s)' % ', '.join(t) if t else ''))
        text = tieu + ': ' + ', '.join(ten) + (' và %d xã khác.' % (len(xa) - 5) if len(xa) > 5 else '.')
        ra.append({'ma': ma, 'muc': muc, 'so': len(xa), 'tieu': tieu, 'text': text, 'goi_y': goi_y, 'xa': xa})
    return ra


def loi_giao(so, d, now, ds=None):
    """Lời giao việc cho bàn phụ trách từ một đề xuất: việc cần làm, danh sách xã kèm email, số điện thoại, ngày gửi, xã đã chốt ở gần."""
    ds = danh_sach() if ds is None else ds
    pl, tt = phan_loai(so, now, ds), so.get('tt') or {}
    L = ['# An Giang: ' + d['tieu'], '', d['goi_y'], '', 'Danh sách, làm từ trên xuống:', '']
    for m in d['xa'][:60]:
        x, e, r = ds[m], tt.get(m) or {}, pl[m]
        em = (e.get('email') or '').strip() or ', '.join(x.get('email') or [])
        t = ['email: ' + (em or 'chưa có')]
        if (e.get('dt') or '').strip():
            t.append('điện thoại: ' + e['dt'].strip())
        if r['ngay'] is not None:
            t.append('đã gửi email %d ngày trước' % r['ngay'] if r['ngay'] else 'đã gửi email hôm nay')
        if r['gan']:
            t.append('gần %s (%s km) đã chốt' % (ds[r['gan']].get('ten', r['gan']), r['gan_km']))
        if (e.get('ghi') or '').strip():
            t.append('ghi chú: ' + ' '.join(e['ghi'].split())[:200])
        L.append('- %s: %s' % (x.get('ten', m), '; '.join(t)))
    L += ['', 'Làm xong xã nào thì mở Bàn Việc, thẻ An Giang, bấm xã đó: đánh dấu đã gửi email hay đã chốt hợp đồng, ghi số điện thoại, email tìm được '
          'và kết quả vào ghi chú. Máy chủ tự xếp lại đề xuất theo đó.']
    return '\n'.join(L)


def bao_cao(so, now, ds=None):
    """Mục An Giang trong báo cáo sáng: số đếm rồi các đề xuất."""
    ds = danh_sach() if ds is None else ds
    if not ds:
        return []
    d, pl = dem(so, ds), phan_loai(so, now, ds)
    L = ['', '## An Giang', '', '- Đã chốt %d/%d xã, %d xã đã gửi email đang chờ chốt, %d xã chưa gửi.' % (
        d['chot'], d['tat'], d['gui'] - d['chot'], d['cho'])]
    return L + ['- %s %s' % (x['text'], x['goi_y']) for x in de_xuat(so, now, ds, pl)]


def nhap_cu(so, hang, ai=NGUOI_CU, ds=None):
    """Đem dấu của app cũ vào sổ, giữ đúng ngày đánh dấu bên đó: hang = [{'ma', 'thay', 'luc'}].
    Trường chưa có thì ghi; trường đã có cùng giá trị mà ghi muộn hơn (lần nhập tay trước đó) thì lùi lúc và người sửa về theo app cũ
    để biết xã đã gửi email từ bao giờ, và bỏ dòng lịch sử của lần nhập tay đó. Trường đã bị sửa khác đi thì giữ nguyên. Trả về số xã đã nhập."""
    ds = danh_sach() if ds is None else ds
    n, ai = 0, str(ai)[:60]
    for h in hang if isinstance(hang, list) else []:
        try:
            ma, luc, thay = str(h['ma']), float(h['luc']), kiem(h['thay'])
        except (KeyError, TypeError, ValueError):
            continue
        if ma not in ds:
            continue
        e = so.setdefault('tt', {}).setdefault(ma, {})
        lu, ng = e.setdefault('_luc', {}), e.setdefault('_ai', {})
        dung = {}
        for k, v in thay.items():
            if k in lu and not (e.get(k) == v and lu[k] > luc):
                continue
            e[k], lu[k], ng[k] = v, luc, ai
            dung[k] = v
        if dung:
            n += 1
            ls = so.setdefault('ls', [])
            ls[:] = [x for x in ls if not (x.get('ai') == DIEU_HANH and x.get('ma') == ma
                                           and all(f in dung and dung[f] == g for f, g in (x.get('thay') or {}).items()))]
            ls.append({'luc': int(luc), 'ai': ai, 'ma': ma, 'ten': ds[ma].get('ten', ma), 'thay': dung})
    ls = so.setdefault('ls', [])
    ls.sort(key=lambda x: x.get('luc', 0))
    del ls[:-LICH_SU]
    return n
