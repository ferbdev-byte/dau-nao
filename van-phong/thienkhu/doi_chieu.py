# -*- coding: utf-8 -*-
"""Đối chiếu hồ sơ: các tài liệu cùng một hợp đồng (biên bản, phiếu cân, đề nghị thanh toán, kế hoạch, báo giá...) được so với nhau bằng luật cố
định, không gọi AI. Máy chỉ nêu điều cần người kiểm, kèm đúng dòng chữ ở từng tài liệu; không kết luận sai phạm, không tự làm việc gì.

Hai phần:
  rut(dong): dữ kiện của một phiên bản, rút một lần ở vòng chỉ mục (thienkhu/chi_muc.py, khoá 'dc'): số hiệu của chính tài liệu, các số hợp đồng
    tài liệu dẫn, các bảng (đọc được cả bảng markdown của Excel lẫn bảng Word, PDF bị trải mỗi ô một dòng), các mục có nhãn còn để trống, hạn hoàn
    tất, ngày dự kiến, mức chênh lệch cho phép.
  kiem(ds): các điều cần kiểm giữa các tài liệu cùng hồ sơ: đơn giá khác hợp đồng; thành tiền khác khối lượng × đơn giá; khối lượng giữa các chứng
    từ lệch quá mức hợp đồng cho phép; ô hay mục còn để trống; ngày dự kiến sau hạn hợp đồng.
Một hồ sơ là một hợp đồng (tài liệu loại hợp đồng mang số đó) và các tài liệu dẫn số hợp đồng ấy (máy thấy nguyên văn); tài liệu không dẫn số hợp
đồng nào mà cùng khách hàng và cùng một mã công trình với hợp đồng thì vào hồ sơ đó ở mức máy suy luận. Giấy tờ nhạy cảm không vào đối chiếu
(người gọi lọc trước).
"""
import datetime
import re

from . import tai_lieu

LUAT = 1
DUNG_SAI_MAC_DINH = 0.0       # % khi hợp đồng không ghi mức chênh lệch cho phép
TOI_DA_HANG = 60              # số hàng giữ của một bảng
_SO = re.compile(r'^\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?\s*(kg|tấn|tan|t|đ|đồng|vnđ|vnd)?\s*$', re.I)
_NGAY = re.compile(r'(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})')
_MA = re.compile(r'[A-Z][A-Z0-9]*(?:[-./][A-Z0-9]+)*-\d[A-Z0-9]*(?:[-./][A-Z0-9]+)*')
_HD_DAN = re.compile(r'(?:(?<!\w)HĐ|hợp đồng)(?:\s+số)?\s*[:：]?\s*(' + _MA.pattern + ')', re.I)
_SO_MINH = re.compile(r'^\s*(?:số|số hiệu)\s*[:：]\s*(' + _MA.pattern + ')', re.I)
_NHAN = re.compile(r'([^:：.;]{2,60}?)\s*[:：]\s*([^:：]*?)(?=(?:\.\s+[A-ZÀ-Ỹ])|$|\.$)')
_TRONG = re.compile(r'^\s*$|^\(\s*(?:chưa|để trống|trống|bỏ trống)[^)]*\)\s*\.?$|^\.{3,}$|^…+$|^_{3,}$|^(?:chưa (?:ghi|điền|có|rõ))\.?$', re.I)
# tiêu đề cột: (vai trò, các cụm đã bỏ dấu mà nhãn cột bắt đầu bằng)
COT = (
    ('stt', ('stt', 'tt', 'luot', 'so tt')),
    ('ten', ('loai', 'noi dung', 'ten hang', 'mat hang', 'hang hoa', 'ten', 'dien giai', 'vat tu')),
    ('dk', ('so luong du kien', 'khoi luong du kien')),
    ('tong', ('can tong', 'trong luong tong', 'tong kg')),
    ('bi', ('bi', 'trong luong bi')),
    ('kl', ('khoi luong', 'so luong', 'trong luong', 'hang kg', 'hang', 'kl')),
    ('gia', ('don gia', 'gia')),
    ('tien', ('thanh tien', 'so tien', 'gia tri')),
    ('dv', ('don vi', 'dvt')),
    ('bien_so', ('bien so', 'so xe', 'bks')),
    ('xac_nhan', ('nguoi xac nhan', 'xac nhan', 'nguoi can', 'ky xac nhan')),
    ('ngay', ('ngay', 'thoi gian', 'ngay gio')),
    ('ghi_chu', ('ghi chu', 'can cu', 'tinh trang', 'chu thich')),
)
TEN_COT = {'bien_so': 'Biển số xe', 'xac_nhan': 'Người xác nhận', 'ten': 'Tên hàng', 'kl': 'Khối lượng', 'gia': 'Đơn giá', 'tien': 'Thành tiền',
           'tong': 'Cân tổng', 'bi': 'Bì', 'ngay': 'Ngày', 'dv': 'Đơn vị'}
CAN_DU = ('bien_so', 'xac_nhan', 'ten', 'kl', 'gia', 'tien', 'tong', 'bi', 'ngay')     # cột này có ở hàng khác mà trống ở một hàng: cần kiểm


def _c(s):
    return ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(s or '')))


def vai_cot(nhan):
    """Vai trò của một cột theo tiêu đề, hay None."""
    t = _c(nhan)
    if not t or len(t.split()) > 7:
        return None
    for vai, cum in COT:
        if any(t == x or t.startswith(x + ' ') for x in cum):
            return vai
    return None


def so(s):
    """(giá trị, đơn vị đã gọn: 'kg', 'tấn', 'đ' hay '') của một ô số kiểu Việt Nam (42.150; 8.150; 1,5 tấn; 24380), hay None."""
    m = _SO.match((s or '').replace('\xa0', ' '))
    if not m:
        return None
    v = float(m.group(1).replace('.', '')) + (float('0.' + m.group(2)) if m.group(2) else 0.0)
    dv = (m.group(3) or '').lower()
    dv = 'tấn' if dv in ('tấn', 'tan', 't') else 'đ' if dv in ('đ', 'đồng', 'vnđ', 'vnd') else dv
    return v, dv


def _o_trong(s):
    return not s.strip() or s.strip().lower() in ('nan', 'none', '-', '—', '–')


def _bang_md(dong):
    """Bảng markdown (Excel đọc bằng markitdown): [(chỉ số dòng, [ô])], ô 'NaN' thành rỗng, bỏ dòng kẻ."""
    ra = []
    for i, d in enumerate(dong):
        s = d.strip()
        if not (s.startswith('|') and s.endswith('|')) or re.match(r'^\|(\s*:?-{3,}:?\s*\|)+$', s):
            continue
        o = [x.strip() for x in s[1:-1].split('|')]
        ra.append((i, ['' if _o_trong(x) else x for x in o]))
    return ra


def _tieu_de(o):
    """Hàng tiêu đề: từ hai ô có vai trò, không ô nào là số."""
    co = [x for x in o if x]
    return len([x for x in co if vai_cot(x)]) >= 2 and not any(so(x) for x in co) and len([x for x in co if vai_cot(x)]) * 2 >= len(co)


def _dung_bang(dau, hang):
    cot = {}
    for j, x in enumerate(dau):
        v = vai_cot(x)
        if v and v not in cot:
            cot[v] = j
    dv_kl = 'tấn' if 'kl' in cot and re.search(r'\(\s*tấn\s*\)', dau[cot['kl']], re.I) else ''
    return {'dau': dau, 'cot': cot, 'dv_kl': dv_kl, 'hang': hang[:TOI_DA_HANG]}


def bang(dong):
    """Các bảng của một tài liệu: [{'dau': [tiêu đề], 'cot': {vai trò: cột}, 'hang': [(chỉ số dòng, [ô])]}]. Hai dạng: bảng markdown, và bảng bị
    trải mỗi ô một dòng (Word, PDF): một dãy từ ba dòng tiêu đề cột liền nhau, sau đó các hàng mỗi hàng đúng chừng ấy dòng."""
    ra = []
    md = _bang_md(dong)
    i = 0
    while i < len(md):
        if _tieu_de(md[i][1]):
            dau, hang, j = md[i][1], [], i + 1
            while j < len(md) and not _tieu_de(md[j][1]):
                o = md[j][1]
                if sum(1 for x in o if x) >= 2:
                    hang.append((md[j][0], o + [''] * (len(dau) - len(o))))
                j += 1
            ra.append(_dung_bang(dau, hang))
            i = j
        else:
            i += 1
    i = 0
    while i < len(dong):
        j = i
        while j < len(dong) and len(dong[j]) <= 40 and not dong[j].strip().startswith('|') and vai_cot(dong[j]) and not so(dong[j]):
            j += 1
        n = j - i
        if n >= 3:
            dau, hang, k = [dong[x].strip() for x in range(i, j)], [], j
            while k + n <= len(dong):
                o = [dong[x].strip() for x in range(k, k + n)]
                if any(len(x) > 80 for x in o) or not any(so(x) for x in o) or any(vai_cot(x) and not so(x) and len(x) <= 20 and x.lower() == x for x in o[:1]):
                    break
                hang.append((k, o))
                k += n
            if hang:
                ra.append(_dung_bang(dau, hang))
            i = max(k, j)
        else:
            i += 1
    return ra


def _khoa_hang(ten):
    """Khoá so mặt hàng: bốn từ đầu của tên đã bỏ dấu, bỏ phần trong ngoặc."""
    return ' '.join(_c(re.sub(r'\([^)]*\)', ' ', ten or '')).split()[:4])


def cung_hang(a, b):
    """Hai khoá mặt hàng là một: khoá ngắn hơn (từ hai từ) là phần đầu của khoá dài hơn ("nhom thanh" và "nhom thanh dinh hinh";
    "sat thep phe" và "sat thep phe dot", nhưng không "nhom phe" và "nhom thanh")."""
    wa, wb = (a or '').split(), (b or '').split()
    n = min(len(wa), len(wb))
    return n >= 2 and wa[:n] == wb[:n]


def _kg(gt, dv, dv_cot=''):
    return gt * 1000 if (dv or dv_cot) == 'tấn' else gt


def hang_cua(b):
    """Các hàng dữ liệu của một bảng đã hiểu: [{'dong', 'ten', 'khoa', 'kl' (kg), 'dk' (kg, dự kiến), 'gia', 'tien', 'tinh' (True: khối lượng do máy
    tính = cân tổng − bì), 'o': {vai trò: ô}, 'trong': [vai trò còn trống]}]."""
    cot, ra = b['cot'], []
    for i, o in b['hang']:
        def lay(v):
            return o[cot[v]] if v in cot and cot[v] < len(o) else ''
        x = {'dong': i, 'ten': lay('ten'), 'khoa': _khoa_hang(lay('ten')), 'o': {v: lay(v) for v in cot}, 'tinh': False}
        for v in ('kl', 'dk', 'tong', 'bi'):
            s = so(lay(v))
            x[v] = _kg(s[0], s[1], b['dv_kl'] if v == 'kl' else '') if s else None
        for v in ('gia', 'tien'):
            s = so(lay(v))
            x[v] = s[0] if s else None
        if x['kl'] is None and x['tong'] is not None and x['bi'] is not None:
            x['kl'], x['tinh'] = x['tong'] - x['bi'], True
        if not x['ten'] and x['kl'] is None and x['gia'] is None and x['tong'] is None:
            continue                                    # hàng tổng, hàng chú thích: không phải hàng dữ liệu
        ra.append(x)
    for v in CAN_DU:                                    # cột có giá trị ở hàng khác mà trống ở hàng này
        if v not in cot:
            continue
        co = [x for x in ra if x['o'].get(v)]
        if not co or len(co) == len(ra):
            continue
        for x in ra:
            if not x['o'].get(v) and not (v == 'kl' and x['tinh']):
                x.setdefault('trong', []).append(v)
    return ra


def _ngay(d, m, y):
    try:
        return datetime.datetime(int(y), int(m), int(d), 23, 59).timestamp()
    except ValueError:
        return None


def rut(dong):
    """Dữ kiện đối chiếu của một phiên bản (lưu trong chỉ mục, không chứa gì ngoài chữ của chính tài liệu)."""
    so_minh, hd = None, []
    for i, d in enumerate(dong[:15]):
        m = _SO_MINH.match(d)
        if m and so_minh is None:
            so_minh = [m.group(1), i]
    for i, d in enumerate(dong):
        for m in _HD_DAN.finditer(d):
            if m.group(1) not in [x[0] for x in hd]:
                hd.append([m.group(1), i])
    ma = []
    for i, d in enumerate(dong[:40]):
        for m in _MA.finditer(d):
            if m.group(0) not in [x[0] for x in ma]:
                ma.append([m.group(0), i])
    to_chuc = []
    for i, d in enumerate(dong[:40]):
        for m in re.finditer(r'(?<!\w)công ty\s+((?:TNHH|CP|cổ phần)?[^.,;:()—–\-|]{3,60})', d, re.I):
            k = ' '.join(_c(m.group(1)).split()[:6])
            k = re.sub(r'^(tnhh|cp|co phan)( mot thanh vien| mtv)? ', '', k)
            if len(k.split()) >= 2 and k not in [x[0] for x in to_chuc]:
                to_chuc.append([k, i])
    bs = []
    for b in bang(dong):
        hs = hang_cua(b)
        if hs:
            bs.append({'dau': b['dau'], 'cot': sorted(b['cot']), 'hang': [{k: v for k, v in x.items() if k != 'o'} for x in hs]})
    trong = []
    for i, d in enumerate(dong):
        if d.strip().startswith('|'):
            continue
        for m in _NHAN.finditer(d):
            nhan, gt = m.group(1).strip(), m.group(2).strip().rstrip('.').strip()
            if len(nhan.split()) > 8 or not _TRONG.match(gt) or vai_cot(nhan) == 'stt':
                continue
            if not gt and m.end() >= len(d.rstrip()) and i + 1 < len(dong) and dong[i + 1].strip() and not _NHAN.match(dong[i + 1]):
                continue                                # nhãn ở cuối dòng, giá trị xuống dòng sau ("Đại diện:" ↵ "Ông ..."): không phải để trống
            trong.append([i, nhan])
    han = None
    for i, d in enumerate(dong):
        t = _c(d)
        if re.search(r' (hoan tat|hoan thanh|ket thuc|giao xong) (truoc|cham nhat|trong han)', ' %s ' % t) or ' thoi han giao ' in ' %s ' % t:
            ds = _NGAY.findall(d)
            if ds:
                ts = _ngay(*ds[-1])
                if ts:
                    han = [i, ts, '%s/%s/%s' % ds[-1]]
                    break
    du_kien = []
    for i, d in enumerate(dong):
        t = ' %s ' % _c(d)
        if (' du kien ' in t or ' thoi gian ' in t or ' ke hoach ' in t) and ' ngay lap ' not in t and not _SO_MINH.match(d):
            ds = [x for x in _NGAY.findall(d)]
            if ds:
                ts = max(filter(None, (_ngay(*x) for x in ds)), default=None)
                if ts:
                    du_kien.append([i, ts, '%s/%s/%s' % max(ds, key=lambda x: _ngay(*x) or 0)])
    dung_sai = None
    for i, d in enumerate(dong):
        if ' chenh lech ' in ' %s ' % _c(d):
            ghep = ' '.join(dong[i:i + 3])
            m = re.search(r'không (?:quá|vượt quá)\s*(\d+(?:,\d+)?)\s*%', ghep, re.I)
            if m:
                dung_sai = [i, float(m.group(1).replace(',', '.'))]
                break
    return {'luat': LUAT, 'so': so_minh, 'hd': hd, 'ma': ma, 'to_chuc': to_chuc, 'bang': bs, 'trong': trong, 'han': han, 'du_kien': du_kien,
            'dung_sai': dung_sai}


def dong_dan(dc):
    """Chỉ số các dòng dữ kiện đối chiếu dẫn tới (để chỉ mục giữ chữ của chúng làm nguồn)."""
    ra = {x[1] for k in ('hd', 'ma', 'to_chuc') for x in dc.get(k) or []} | {x[0] for x in dc.get('trong') or []} | {x[0] for x in dc.get('du_kien') or []}
    ra |= {x['dong'] for b in dc.get('bang') or [] for x in b['hang']}
    for k in ('so', 'han', 'dung_sai'):
        if dc.get(k):
            ra.add(dc[k][1] if k == 'so' else dc[k][0])
    return ra


def _so_vn(x, le=0):
    s = ('{:,.%df}' % le).format(x).replace(',', '#').replace('.', ',').replace('#', '.')
    return s.rstrip('0').rstrip(',') if le else s


def ho_so(ds):
    """Nhóm các tài liệu thành hồ sơ theo hợp đồng. ds: [{'fid', 'ten', 'loai', 'dc'}]. Trả về [{'so': số hợp đồng, 'hd': tài liệu hợp đồng hay None,
    'cac': [(tài liệu, 'xac_minh'|'suy_luan')]}]."""
    theo_so = {}
    for d in ds:
        dc = d['dc']
        if d['loai'] == 'Hợp đồng' and dc.get('so'):
            theo_so.setdefault(dc['so'][0], {'so': dc['so'][0], 'hd': None, 'cac': []})['hd'] = d
    for d in ds:
        for so_hd, _i in d['dc'].get('hd') or []:
            g = theo_so.setdefault(so_hd, {'so': so_hd, 'hd': None, 'cac': []})
            if d is not g['hd'] and d not in [x[0] for x in g['cac']]:
                g['cac'].append((d, 'xac_minh'))
    for g in theo_so.values():
        h = g['hd']
        if not h:
            continue
        tc_h = {x[0] for x in h['dc'].get('to_chuc') or []}
        ma_h = {x[0] for x in h['dc'].get('ma') or []} - {g['so']}
        for d in ds:
            if d is h or d in [x[0] for x in g['cac']] or d['dc'].get('hd'):
                continue
            if tc_h & {x[0] for x in d['dc'].get('to_chuc') or []} and ma_h & {x[0] for x in d['dc'].get('ma') or []}:
                g['cac'].append((d, 'suy_luan'))
    return [g for g in theo_so.values() if g['hd'] or len(g['cac']) >= 2]


def kiem(ds):
    """Các điều cần kiểm: [{'loai': 'gia'|'tinh'|'khoi_luong'|'trong'|'han', 'nang': 'cao'|'vua', 'muc': 'xac_minh'|'nghi_van', 'chu', 'nguon': [(tài
    liệu, chỉ số dòng)], 'khoa'}]. ds như ho_so; 'ten' là tên hiện của tài liệu."""
    ra, da = [], set()

    def them(loai, nang, muc, chu, nguon, khoa):
        if khoa in da:
            return
        da.add(khoa)
        ra.append({'loai': loai, 'nang': nang, 'muc': muc, 'chu': chu, 'nguon': nguon, 'khoa': khoa})

    def hang(d):
        return [x for b in d['dc'].get('bang') or [] for x in b['hang']]

    # thành tiền khác khối lượng × đơn giá; ô, mục còn để trống (mọi tài liệu, kể cả không thuộc hồ sơ nào)
    for d in ds:
        for x in hang(d):
            if x.get('kl') is not None and x.get('gia') is not None and x.get('tien') is not None:
                dung = round(x['kl'] * x['gia'])
                if abs(dung - x['tien']) > 1:
                    them('tinh', 'cao', 'xac_minh', '“%s”, dòng %d: thành tiền ghi %s đ, nhưng khối lượng × đơn giá = %s × %s = %s đ (máy tính), lệch %s đ.' % (
                        d['ten'], x['dong'] + 1, _so_vn(x['tien']), _so_vn(x['kl'], 3), _so_vn(x['gia'], 2), _so_vn(dung), _so_vn(abs(dung - x['tien']))),
                        [(d, x['dong'])], 'tinh:%s:%d' % (d['fid'], x['dong']))
            if x.get('trong'):
                them('trong', 'vua', 'xac_minh', '“%s”, dòng %d%s: còn trống %s trong khi các dòng khác có.' % (
                    d['ten'], x['dong'] + 1, (' (%s)' % x['ten']) if x['ten'] else '', ', '.join(TEN_COT.get(v, v) for v in x['trong'])),
                    [(d, x['dong'])], 'trong_o:%s:%d:%s' % (d['fid'], x['dong'], ','.join(x['trong'])))
        if d['loai'] != 'Hợp đồng':                     # hợp đồng: các mục bắt buộc đã có phần riêng (phan_tich.HD_CAN)
            for i, nhan in d['dc'].get('trong') or []:
                them('trong', 'vua', 'xac_minh', '“%s”, dòng %d: mục “%s” còn để trống.' % (d['ten'], i + 1, nhan), [(d, i)],
                     'trong_muc:%s:%d:%s' % (d['fid'], i, _c(nhan)))
    for g in ho_so(ds):
        h, cac = g['hd'], g['cac']
        nhan_hs = 'hồ sơ hợp đồng %s' % g['so']
        if h:
            gia_h = {x['khoa']: x for x in hang(h) if x.get('gia') is not None and x['khoa']}
            for d, muc in cac:
                for x in hang(d):
                    y = next((v for k, v in gia_h.items() if cung_hang(k, x['khoa'])), None)
                    if y and x.get('gia') is not None and abs(x['gia'] - y['gia']) > 0.5:
                        them('gia', 'cao' if x.get('tien') is not None else 'vua', 'xac_minh' if muc == 'xac_minh' else 'nghi_van',
                             '%s: đơn giá “%s” ở “%s” là %s đ, khác hợp đồng “%s” (%s đ, dòng %d)%s.' % (
                                 nhan_hs, x['ten'], d['ten'], _so_vn(x['gia']), h['ten'], _so_vn(y['gia']), y['dong'] + 1,
                                 '' if muc == 'xac_minh' else '; tài liệu này không dẫn số hợp đồng, máy suy luận cùng hồ sơ vì cùng khách hàng và mã công trình'),
                             [(d, x['dong']), (h, y['dong'])], 'gia:%s:%s:%s' % (d['fid'], h['fid'], x['khoa']))
            han = h['dc'].get('han')
            if han:
                for d, muc in cac:
                    for i, ts, chu in d['dc'].get('du_kien') or []:
                        if ts > han[1]:
                            them('han', 'cao', 'xac_minh' if muc == 'xac_minh' else 'nghi_van',
                                 '%s: “%s” ghi ngày dự kiến tới %s, sau hạn hoàn tất %s của hợp đồng “%s”.' % (nhan_hs, d['ten'], chu, han[2], h['ten']),
                                 [(d, i), (h, han[0])], 'han:%s:%s:%d' % (d['fid'], h['fid'], i))
        # khối lượng thực giao lệch giữa các chứng từ (không tính hợp đồng, kế hoạch: số dự kiến)
        ds_g = [d for d, _m in cac if d['loai'] not in ('Hợp đồng', 'Báo giá')]
        ds_ = h['dc'].get('dung_sai') if h else None
        nguong = ds_[1] if ds_ else DUNG_SAI_MAC_DINH
        tong, dai = {}, []                              # dai: khoá đại diện của từng mặt hàng (khoá ngắn nhất cùng hàng)
        for d in ds_g:
            for x in hang(d):
                if x.get('kl') is not None and x['khoa']:
                    kh = next((k for k in dai if cung_hang(k, x['khoa'])), None)
                    if kh is None:
                        dai.append(x['khoa'])
                        kh = x['khoa']
                    elif len(x['khoa'].split()) < len(kh.split()):
                        dai[dai.index(kh)] = x['khoa']
                        for t in tong.values():
                            if t[1] == kh:
                                t[1] = x['khoa']
                        tong = {(f, x['khoa'] if k == kh else k): t for (f, k), t in tong.items()}
                        kh = x['khoa']
                    t = tong.setdefault((d['fid'], kh), [d, kh, 0.0, [], x['ten'], False])
                    t[2] += x['kl']
                    t[3].append(x['dong'])
                    t[5] = t[5] or x['tinh']
        theo_hang = {}
        for t in tong.values():
            theo_hang.setdefault(t[1], []).append(t)
        for kh, cac_t in theo_hang.items():
            if len(cac_t) < 2:
                continue
            cac_t.sort(key=lambda t: t[2])
            thap, cao = cac_t[0], cac_t[-1]
            if not thap[2] or cao[2] == thap[2]:
                continue
            pt = (cao[2] - thap[2]) * 100.0 / thap[2]
            if pt > nguong + 1e-9:
                them('khoi_luong', 'cao', 'xac_minh',
                     '%s: khối lượng “%s” lệch %s%% giữa các chứng từ: %s; %s%s.' % (
                         nhan_hs, min((t[4] for t in cac_t if t[4]), key=len, default=kh), _so_vn(pt, 2),
                         '; '.join('“%s” %s kg%s' % (t[0]['ten'], _so_vn(t[2], 3), ' (máy cộng cân tổng − bì)' if t[5] else '') for t in cac_t),
                         ('hợp đồng “%s” cho phép chênh lệch không quá %s%% (dòng %d)' % (h['ten'], _so_vn(nguong, 2), ds_[0] + 1)) if ds_ else
                         'hợp đồng không ghi mức chênh lệch cho phép', ''),
                     [(t[0], t[3][0]) for t in cac_t] + ([(h, ds_[0])] if ds_ else []), 'kl:%s:%s:%s' % (g['so'], kh, ','.join(sorted(t[0]['fid'] for t in cac_t))))
    return ra
