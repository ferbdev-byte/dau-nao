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
import datetime
import json
import math
import os
import re
import time
import unicodedata

NEN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'vendor', 'an-giang.json')
MUC = 'An Giang'                 # tên mục trong phan_quyen: bàn có mục này (hay "*") mới thấy trang An Giang
TRUONG = {'gui': bool, 'hop_dong': bool, 'dt': str, 'email': str, 'ghi': str, 'lien_he': str, 'hen': str, 'tu_choi': bool}
DAI = {'dt': 40, 'email': 200, 'ghi': 1000, 'lien_he': 10, 'hen': 10}      # lien_he, hen: ngày 'YYYY-MM-DD' hay rỗng
CU = ('gui', 'hop_dong', 'dt', 'ghi')   # các trường app cũ (angiang-checker trên Supabase) cũng có: email_sent, contracted, phone, note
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
    'den_hen': ('Tới hẹn', 'Liên hệ lại như đã hẹn.'),
    'hen': ('Đã hẹn', 'Chờ tới ngày hẹn, máy chủ sẽ nhắc.'),
    'tu_choi': ('Từ chối', 'Xã đã từ chối: máy chủ thôi đề xuất. Xã đổi ý thì bỏ dấu từ chối.'),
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
            raise ValueError({'dt': 'Số điện thoại dài quá.', 'email': 'Email dài quá.', 'ghi': 'Ghi chú dài quá %d chữ.' % DAI['ghi']}.get(k, 'Ngày không đúng dạng.'))
        if k in ('lien_he', 'hen') and v and not _ngay_iso(v):
            raise ValueError('Ngày không đúng dạng (năm-tháng-ngày).')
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
    if not math.isfinite(luc):          # NaN lọt mọi phép so: sổ giữ nó rồi phan_loai ném lỗi mỗi lần đọc (B160)
        raise ValueError('Giờ sửa không hợp lệ.')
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
                  'lien_he': e.get('lien_he', ''), 'hen': e.get('hen', ''), 'tu_choi': bool(e.get('tu_choi')), 'luc': int(lu.get(k, 0)), 'ai': (e.get('_ai') or {}).get(k, '')}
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


def _ngay_iso(v):
    """'YYYY-MM-DD' -> datetime.date, rỗng hay sai -> None."""
    try:
        return datetime.date.fromisoformat(v) if v else None
    except (TypeError, ValueError):
        return None


def phan_loai(so, now, ds=None, hd=None):
    """{mã xã: {'nhom', 'ten' (tên nhóm), 'loi' (việc nên làm), 'ngay' (số ngày từ lần chạm gần nhất: gửi email hay liên hệ; quá hẹn bao nhiêu ngày;
    None khi chưa gửi), 'gan' (mã xã đã chốt gần nhất trong GAN_KM, '' khi không có), 'gan_km', 'gan_so' (số xã đã chốt trong GAN_KM),
    'hd' (số file hợp đồng của xã trong kho, None khi chưa có mục lục)}} cho mọi xã trong danh sách. hd: {mã xã: [file hợp đồng]} (tim_hd)."""
    ds = danh_sach() if ds is None else ds
    tt = so.get('tt') or {}
    hom_nay = datetime.date.fromtimestamp(now)
    chot = [m for m in ds if (tt.get(m) or {}).get('hop_dong') and ds[m].get('tam')]
    ra = {}
    for m, x in ds.items():
        e = tt.get(m) or {}
        lu = e.get('_luc') or {}
        r = {'nhom': 'chot', 'ngay': None, 'gan': '', 'gan_km': None, 'gan_so': 0, 'hd': None if hd is None else len(hd.get(m) or ())}
        loi = ''
        if not e.get('hop_dong'):
            kc = sorted((math.dist(x['tam'], ds[c]['tam']) * KM, c) for c in chot) if x.get('tam') else []
            kc = [(k, c) for k, c in kc if k <= GAN_KM]
            if kc:
                r.update(gan=kc[0][1], gan_km=round(kc[0][0], 1), gan_so=len(kc))
            hen, lh = _ngay_iso(e.get('hen')), _ngay_iso(e.get('lien_he'))
            if e.get('tu_choi'):
                r['nhom'] = 'tu_choi'
            elif hen:
                r['ngay'] = (hom_nay - hen).days
                r['nhom'] = 'den_hen' if r['ngay'] >= 0 else 'hen'
                loi = 'Hẹn liên hệ lại ngày %s%s. ' % (hen.strftime('%d/%m'), ' (quá %d ngày)' % r['ngay'] if r['ngay'] > 0 else '')
                r['ngay'] = max(r['ngay'], 0)
            elif e.get('gui'):
                moc, cach = float(lu.get('gui', now)), 'Gửi email'
                if lh and time.mktime(lh.timetuple()) > moc:
                    moc, cach = time.mktime(lh.timetuple()), 'Liên hệ lần cuối'
                r['ngay'] = max(0, (hom_nay - datetime.date.fromtimestamp(moc)).days)
                r['nhom'] = 'cho_tl' if r['ngay'] < CHO_NGAY else 'goi_lai' if r['ngay'] <= NGUOI_NGAY else 'nguoi'
                loi = '%s %s. ' % (cach, '%d ngày trước' % r['ngay'] if r['ngay'] else 'hôm nay')
            elif _co_email(x, e):
                r['nhom'] = 'gui_ngay'
            else:
                r['nhom'] = 'xin_email' if (e.get('dt') or '').strip() else 'thieu'
        loi += NHOM[r['nhom']][1]
        if r['gan'] and r['nhom'] not in ('tu_choi', 'hen'):
            loi += ' Gần %s (%s km) đã chốt: nêu tên xã đó khi liên hệ.' % (ds[r['gan']].get('ten', r['gan']), r['gan_km'])
        if r['hd'] and r['nhom'] != 'chot':
            loi += ' Kho đã có %d file hợp đồng của xã này: mở kiểm rồi đánh dấu đã chốt.' % r['hd']
        elif r['hd'] == 0 and r['nhom'] == 'chot':
            loi += ' Kho chưa có file hợp đồng của xã này: gửi bản scan lên máy chủ.'
        r.update(ten=NHOM[r['nhom']][0], loi=loi)
        ra[m] = r
    return ra


DE_XUAT = (   # (mã, chọn xã theo phân loại, mức trong Cần để ý, lời mở ({n}: số xã), gợi ý). Thứ tự xã trong mỗi đề xuất: xem _THU_TU
    ('den-hen', lambda r: r['nhom'] == 'den_hen', 'vua', '{n} xã tới ngày hẹn liên hệ lại',
     'Liên hệ lại như đã hẹn. Xong thì ghi kết quả, bấm Hôm nay ở ô Liên hệ lần cuối, và hẹn ngày mới nếu cần.'),
    ('chot-theo-hd', lambda r: bool(r['hd']) and r['nhom'] != 'chot', 'vua', '{n} xã đã có file hợp đồng trong kho mà chưa đánh dấu chốt',
     'Mở file hợp đồng kiểm lại; đúng là đã ký thì đánh dấu đã chốt hợp đồng.'),
    ('goi-lai', lambda r: r['nhom'] == 'goi_lai', 'vua', '{n} xã đã gửi email hay liên hệ quá %d ngày mà chưa chốt' % CHO_NGAY,
     'Gọi điện hỏi xã đã nhận email chưa, cần gì thêm để chốt. Gọi xong ghi kết quả vào ghi chú, bấm Hôm nay ở ô Liên hệ lần cuối.'),
    ('gui-lai', lambda r: r['nhom'] == 'nguoi', 'vua', '{n} xã đã gửi email hay liên hệ hơn %d ngày mà chưa chốt' % NGUOI_NGAY,
     'Email đã nguội: gửi lại kèm hồ sơ năng lực rồi gọi điện. Xã gần xã đã chốt thì nêu tên xã đó.'),
    ('gui-ngay', lambda r: r['nhom'] == 'gui_ngay', 'thap', '{n} xã đã có email mà chưa gửi',
     'Gửi trước cho xã đứng đầu danh sách: quanh đó đã có nhiều xã chốt, lại gần Rạch Giá.'),
    ('tim-lien-he', lambda r: r['nhom'] in ('xin_email', 'thieu'), 'thap', '{n} xã chưa có email',
     'Xã có số điện thoại thì gọi xin email; còn lại tìm trên trang của xã hay gọi UBND xã. Tìm được thì ghi vào ô Email của xã.'),
    ('thieu-hd', lambda r: r['hd'] == 0 and r['nhom'] == 'chot', 'thap', '{n} xã đã chốt mà kho chưa có file hợp đồng',
     'Gửi bản scan hợp đồng đã ký lên máy chủ (thư mục Gửi lên máy chủ), đặt tên có tên xã, ví dụ "HĐ thu mua phế liệu xã Vĩnh Hậu".'),
)

_THU_TU = {   # khoá xếp xã trong từng đề xuất (r: phân loại của xã, km: cách Rạch Giá)
    'den-hen': lambda r, km: (-r['ngay'], km),                                     # quá hẹn lâu nhất trước
    'goi-lai': lambda r, km: (-r['ngay'], -r['gan_so'], km),                       # chạm lần cuối lâu nhất trước: sắp nguội
    'gui-lai': lambda r, km: (-r['gan_so'], r['ngay'], km),                        # quanh đó nhiều xã đã chốt trước, rồi email mới nguội trước
    'gui-ngay': lambda r, km: (-r['gan_so'], km),                                   # quanh đó nhiều xã đã chốt trước, rồi gần Rạch Giá trước
    'tim-lien-he': lambda r, km: (r['nhom'] != 'xin_email', -r['gan_so'], km),     # có số điện thoại để xin email trước
}


def de_xuat(so, now, ds=None, pl=None, hd=None):
    """Đề xuất việc nên làm tiếp, nặng trước nhẹ sau: [{'ma', 'muc', 'so', 'tieu', 'text', 'goi_y', 'xa': [mã xã theo thứ tự ưu tiên]}].
    Xã từ chối và xã đã hẹn mà chưa tới ngày không vào đề xuất nào. Hai đề xuất về file hợp đồng chỉ có khi đã có mục lục (hd)."""
    ds = danh_sach() if ds is None else ds
    pl = phan_loai(so, now, ds, hd) if pl is None else pl
    ra = []
    for ma, chon, muc, mo, goi_y in DE_XUAT:
        xa = [m for m in ds if chon(pl[m])]
        if not xa:
            continue
        xa.sort(key=lambda m: (_THU_TU.get(ma, lambda r, km: (km,))(pl[m], ds[m].get('km', 999)), m))
        tieu = mo.format(n=len(xa))
        ten = []
        for m in xa[:5]:
            r, t = pl[m], []
            if r['ngay'] is not None and ma != 'chot-theo-hd':
                t.append(('quá hẹn %d ngày' % r['ngay'] if r['ngay'] else 'hẹn hôm nay') if ma == 'den-hen' else '%d ngày' % r['ngay'])
            if ma not in ('thieu-hd', 'den-hen', 'chot-theo-hd'):
                if r['gan_so'] > 1:
                    t.append('quanh đó %d xã đã chốt' % r['gan_so'])
                elif r['gan']:
                    t.append('gần %s đã chốt' % ds[r['gan']].get('ten', r['gan']))
            ten.append(ds[m].get('ten', m) + (' (%s)' % ', '.join(t) if t else ''))
        text = tieu + ': ' + ', '.join(ten) + (' và %d xã khác.' % (len(xa) - 5) if len(xa) > 5 else '.')
        ra.append({'ma': ma, 'muc': muc, 'so': len(xa), 'tieu': tieu, 'text': text, 'goi_y': goi_y, 'xa': xa})
    return ra


def loi_giao(so, d, now, ds=None, hd=None):
    """Lời giao việc cho bàn phụ trách từ một đề xuất: việc cần làm, danh sách xã kèm email, số điện thoại, ngày gửi, xã đã chốt ở gần."""
    ds = danh_sach() if ds is None else ds
    pl, tt = phan_loai(so, now, ds, hd), so.get('tt') or {}
    L = ['# An Giang: ' + d['tieu'], '', d['goi_y'], '', 'Danh sách, làm từ trên xuống:', '']
    for m in d['xa'][:60]:
        x, e, r = ds[m], tt.get(m) or {}, pl[m]
        em = (e.get('email') or '').strip() or ', '.join(x.get('email') or [])
        t = ['email: ' + (em or 'chưa có')]
        if (e.get('dt') or '').strip():
            t.append('điện thoại: ' + e['dt'].strip())
        hom_nay = datetime.date.fromtimestamp(now)
        ngay = [('gửi email', datetime.date.fromtimestamp(e['_luc']['gui']) if e.get('gui') and (e.get('_luc') or {}).get('gui') else None),
                ('liên hệ lần cuối', _ngay_iso(e.get('lien_he'))), ('hẹn liên hệ lại', _ngay_iso(e.get('hen')))]
        for nhan, d0 in ngay:
            if d0:
                k = (hom_nay - d0).days
                t.append('%s ngày %s (%s)' % (nhan, d0.strftime('%d/%m/%Y'), '%d ngày trước' % k if k > 0 else 'hôm nay' if k == 0 else 'còn %d ngày' % -k))
        if r.get('hd'):
            t.append('kho có %d file hợp đồng' % r['hd'])
        if r['gan']:
            t.append('gần %s (%s km) đã chốt' % (ds[r['gan']].get('ten', r['gan']), r['gan_km']))
        if (e.get('ghi') or '').strip():
            t.append('ghi chú: ' + ' '.join(e['ghi'].split())[:200])
        L.append('- %s: %s' % (x.get('ten', m), '; '.join(t)))
    L += ['', 'Làm xong xã nào thì mở Bàn Việc, thẻ An Giang, bấm xã đó: đánh dấu đã gửi email hay đã chốt hợp đồng, ghi số điện thoại, email tìm được '
          'và kết quả vào ghi chú. Máy chủ tự xếp lại đề xuất theo đó.']
    return '\n'.join(L)


def bao_cao(so, now, ds=None, hd=None):
    """Mục An Giang trong báo cáo sáng: số đếm rồi các đề xuất."""
    ds = danh_sach() if ds is None else ds
    if not ds:
        return []
    d, pl = dem(so, ds), phan_loai(so, now, ds, hd)
    L = ['', '## An Giang', '', '- Đã chốt %d/%d xã, %d xã đã gửi email đang chờ chốt, %d xã chưa gửi.' % (
        d['chot'], d['tat'], d['gui'] - d['chot'], d['cho'])]
    return L + ['- %s %s' % (x['text'], x['goi_y']) for x in de_xuat(so, now, ds, pl, hd)]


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


# ---------- file hợp đồng trong kho ----------
def _chu(s):
    """Chữ thường không dấu, chỉ chữ và số, cách nhau một dấu cách, có dấu cách hai đầu: để tìm cả cụm từ."""
    s = unicodedata.normalize('NFD', str(s or '').lower().replace('đ', 'd'))
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return ' ' + ' '.join(''.join(c if c.isalnum() else ' ' for c in s).split()) + ' '


def tim_hd(ds, hang):
    """{mã xã: [{'id', 'ten'}]} từ các file hợp đồng trong mục lục: hang = [(id, đường dẫn, tên, nhãn)].
    Một file thuộc một xã khi đường dẫn hay nhãn có nguyên tên xã kèm chữ xã, phường, đặc khu (\"HĐ thu mua xã Vĩnh Hậu\"), hay "UBND" kèm tên.
    Hai xã khớp mà tên này nằm trong tên kia (Vĩnh Hòa, Vĩnh Hòa Hưng) thì lấy tên dài hơn."""
    mau = {}
    for m, x in ds.items():
        ten = _chu(x.get('ten', ''))
        loi = _chu(x.get('loai', ''))
        loi_bo = ten[len(loi) - 1:] if loi.strip() and ten.startswith(loi) else ten
        mau[m] = (ten, ' ubnd' + loi_bo)
    ra = {}
    for h in hang:
        try:
            rid, duong, ten, nhan = h[0], h[1], h[2], (h[3] if len(h) > 3 else '')
        except (TypeError, IndexError):
            continue
        chu = _chu('%s %s' % (duong, nhan))
        khop = {m: max((p for p in pp if p in chu), key=len) for m, pp in mau.items() if any(p in chu for p in pp)}
        for m, p in khop.items():
            if any(p != q and p.strip() in q for q in khop.values()):
                continue
            ra.setdefault(m, []).append({'id': rid, 'ten': ten})
    return ra


# ---------- đồng bộ với app cũ (angiang-checker trên Supabase, bảng commune_states) ----------
_TIEN_TO = re.compile(r'(đặc khu|xac khu|xã|phường|thị trấn|tp\.|thành phố|thị xã|huyện|tphcm\.|district|commune|ward)')


def khoa_cu(ten):
    """commune_key của app cũ: như normalizeCommuneName trong app.js (chữ thường, bỏ chữ xã, phường..., bỏ mọi dấu cách, giữ dấu)."""
    return re.sub(r'\s+', '', _TIEN_TO.sub('', str(ten or '').lower())).strip()


def _tu_cu(dong):
    """Giá trị của một dòng app cũ theo trường của sổ, đã gọn như kiem(). Trường sổ không nhận được (số điện thoại có chữ...) thì bỏ: không so, không đè."""
    ra = {}
    for k, v in (('gui', dong.get('email_sent')), ('hop_dong', dong.get('contracted')), ('dt', dong.get('phone')), ('ghi', dong.get('note'))):
        v = bool(v) if TRUONG[k] is bool else str(v or '')
        if k == 'ghi':
            v = v[:DAI['ghi']]
        try:
            ra.update(kiem({k: v}))
        except ValueError:
            pass
    return ra


def luc_iso(v):
    """Giây từ chuỗi giờ của Postgres (2026-11-10T02:22:58.655+00:00). Sai thì 0."""
    try:
        return datetime.datetime.fromisoformat(str(v).replace('Z', '+00:00')).timestamp()
    except (TypeError, ValueError):
        return 0.0


def doi_chieu(so, dong, ds=None):
    """So sổ với các dòng của app cũ. Trả về (keo, day):
    keo = [(mã xã, {trường: giá trị}, lúc)]: bên app cũ mới hơn, ghi vào sổ (lần sửa sau thắng như mọi phiếu);
    day = {mã xã: dòng app cũ hay None}: sổ mới hơn ở ít nhất một trường, hay app cũ chưa có dòng của xã đó: đẩy lên.
    Trường giống nhau thì bỏ qua, nên lần đẩy lên không quay về thành lần sửa của app cũ."""
    ds = danh_sach() if ds is None else ds
    tt = so.get('tt') or {}
    theo_khoa = {khoa_cu(x.get('ten', '')): m for m, x in ds.items()}
    theo_chu = {_chu(k): m for k, m in theo_khoa.items()}          # khác cách dựng dấu (Hòa, Hoà) vẫn khớp
    keo, day, thay_dong = [], {}, set()
    for d in dong if isinstance(dong, list) else []:
        if not isinstance(d, dict):
            continue
        k1, k2 = str(d.get('commune_key') or ''), khoa_cu(d.get('commune_name'))
        m = theo_khoa.get(k1) or theo_khoa.get(k2) or theo_chu.get(_chu(k1)) or theo_chu.get(_chu(k2))
        if not m:
            continue
        thay_dong.add(m)
        luc, cu, e = luc_iso(d.get('updated_at')), _tu_cu(d), tt.get(m) or {}
        lu = e.get('_luc') or {}
        khac = {k: v for k, v in cu.items() if e.get(k, False if TRUONG[k] is bool else '') != v}
        moi = {k: v for k, v in khac.items() if lu.get(k, 0) <= luc}
        if moi:
            keo.append((m, moi, luc))
        if len(moi) < len(khac):
            day[m] = d
    for m, e in tt.items():
        if m in ds and m not in thay_dong and any(e.get(k) for k in CU):
            day[m] = None
    return keo, day


def dong_cu(so, m, cu=None, ds=None):
    """Dòng để đẩy lên app cũ cho một xã: dòng hiện có bên đó, đè các trường sổ nhận được bằng giá trị trong sổ."""
    ds = danh_sach() if ds is None else ds
    e, cu = (so.get('tt') or {}).get(m) or {}, dict(cu or {})
    nhan = _tu_cu(cu) if cu else {k: None for k in CU}
    d = {'commune_key': str(cu.get('commune_key') or khoa_cu(ds[m].get('ten', m))), 'commune_name': ds[m].get('ten', m), 'email_sent': bool(cu.get('email_sent')),
         'contracted': bool(cu.get('contracted')), 'phone': str(cu.get('phone') or ''), 'note': str(cu.get('note') or '')}
    for k, f in (('gui', 'email_sent'), ('hop_dong', 'contracted'), ('dt', 'phone'), ('ghi', 'note')):
        if k in nhan:
            d[f] = e.get(k, False if TRUONG[k] is bool else '')
    return d
