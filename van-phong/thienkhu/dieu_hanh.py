# -*- coding: utf-8 -*-
"""Báo cáo điều hành: tình hình tài liệu Google Drive do máy tự lập sau mỗi lượt đồng bộ, không cần ai hỏi hay chọn tài liệu.

Dựng trên phần đã có, không làm lại: sổ phiên bản theo File ID và trạng thái ngăn (thienkhu/phien_ban.py, thienkhu/tri_thuc.py), các thay đổi máy chủ
thấy (tri_thuc.su_kien), chỉ mục tri thức (thienkhu/chi_muc.py: loại tài liệu, thực thể, quan hệ, và dữ kiện rút sẵn của từng nội dung: các mục bắt buộc
của hợp đồng, con số có nhãn, hạn hiệu lực), luật phân tích hợp đồng, báo giá (thienkhu/phan_tich.py) và bước kiểm Claude (phan_tich.nhan_xet).

Lập báo cáo KHÔNG đọc lại chữ của tài liệu: chỉ dùng sổ phiên bản và chỉ mục (mỗi nội dung đã đọc một lần ở vòng chỉ mục). Báo cáo chỉ lập lại khi dấu
vết dữ liệu đổi (sổ phiên bản, chỉ mục, sổ mục lục Drive, lượt kéo, ngày): không đổi thì dùng bản đã lưu. Chỉ vòng sổ mục lục của máy chủ ghi
Luu-tru/_Drive-ban/bao-cao-dieu-hanh.json; trang quản trị chỉ đọc (dữ liệu đã đổi mà vòng chưa kịp lập thì lập trong lần xem, không ghi). Nhận xét của
Claude chỉ khi quản trị viên bấm, lưu theo dấu vết dữ liệu: dữ liệu chưa đổi thì trả bản đã lưu, không gọi lại.

Mỗi vấn đề có mức: 'xac_minh' (máy thấy nguyên văn trong chữ hay trong sổ phiên bản) hay 'nghi_van' (dấu hiệu cần người kiểm, máy không khẳng định),
có nguồn: File ID, phiên bản n/tổng, giờ sửa trên Drive, nơi, dòng chữ làm căn cứ. Phê duyệt thực tế tách khỏi trạng thái ngăn: chỉ ghi đã duyệt khi
sổ phiên bản có bằng chứng (phiên bản được đặt vào ngăn đã duyệt, hay trùng nội dung một bản như vậy); "Đã xong" không phải đã duyệt. Không có tài liệu
thì báo cáo ghi chưa có dữ liệu, không bao giờ có số liệu mẫu. Chỉ đọc: không gửi thông báo, không duyệt, không giao việc, không sửa gì trên Drive.
"""
import datetime
import hashlib
import json
import os
import threading
import time

from . import chi_muc, doi_chieu, khai_thac, phan_tich, phien_ban as pb, tai_lieu, tri_thuc as tri

TEP = 'bao-cao-dieu-hanh.json'
TEP_NX = 'nhan-xet-dieu-hanh.json'
LUAT = 2                      # đổi cách lập thì tăng: bản đã lưu không dùng lại (2: đối chiếu hồ sơ)
CUA_SO = 30                   # ngày: số liệu đổi giữa các phiên bản, bản đã duyệt bị rút, xét trong chừng ấy ngày
GAN = 7                       # ngày: biến động
TOI_DA_BIEN_DONG = 150        # số thay đổi ghi tên (tổng số luôn đủ)
TOI_DA_NHOM = 60              # số nhóm công trình, dự án, khách hàng hiện
TOI_DA_VAN_DE_AI = 25         # số vấn đề đưa Claude khi viết nhận xét
HD_QUAN_TRONG = ('so', 'ben_ban', 'ben_mua', 'gia')
NANG = {'cao': 0, 'vua': 1, 'thap': 2}
TEN_NANG = {'cao': 'Cao', 'vua': 'Vừa', 'thap': 'Thấp'}
TEN_MUC = {'xac_minh': 'Máy xác minh', 'nghi_van': 'Nghi vấn, cần kiểm tra'}
TEN_KIEU = {'hd_thieu': 'Hợp đồng thiếu thông tin', 'so_lieu_doi': 'Giá, số liệu đổi qua các phiên bản', 'khac_ban_duyet': 'Bản mới nhất khác bản đã duyệt',
            'mau_thuan': 'Tài liệu liên quan mâu thuẫn', 'bat_thuong': 'Hồ sơ bất thường', 'doc_mot_phan': 'Chỉ đọc một phần, chưa kết luận',
            'doi_chieu': 'Đối chiếu hồ sơ: giá, khối lượng, phép tính, mục trống, thời hạn'}
TEN_DUYET = {'da_duyet': 'Đã duyệt: bản đang có nằm ở ngăn đã duyệt', 'trung_ban_duyet': 'Trùng nội dung một bản đã duyệt',
             'khac_ban_duyet': 'Có bản đã duyệt, nhưng bản mới nhất đã khác', 'sua_sau_duyet': 'Sửa sau khi duyệt, chưa duyệt lại',
             'chua_co': 'Chưa có bằng chứng duyệt'}
TEN_BD = {'moi': 'Tài liệu mới', 'noi_dung': 'Nội dung thay đổi', 'chuyen': 'Di chuyển, đổi tên, chuyển ngăn', 'duyet': 'Đặt vào ngăn đã duyệt',
          'rut': 'Rút khỏi ngăn đã duyệt', 'mat': 'Không còn trong nguồn'}
MOC = (('24h', 1, 'Trong 24 giờ'), ('7d', 7, 'Trong 7 ngày'), ('30d', 30, 'Trong 30 ngày'), ('cu', None, 'Cũ hơn 30 ngày'))
CHUA_XET = {'chua_chi_muc': 'chưa vào chỉ mục (vòng chỉ mục đang đọc dần)', 'khong_co_chu': 'không đọc được chữ', 'ban_hong': 'bản chép trên máy chủ hỏng hay mất',
            'chu_bi_cat': 'chữ dài quá %d dòng, máy chỉ đọc phần đầu' % pb.TOI_DA_DONG,
            'doc_mot_phan': 'chỉ đọc một phần (PDF dài hơn số trang máy chủ đọc, hay chữ quá dài): chưa kết luận thiếu hay đủ'}
CAU_NX = ('Viết nhận xét điều hành: điều quan trọng nhất quản trị viên cần chú ý trong các vấn đề và thay đổi máy đã lập, và vì sao; ưu tiên vấn đề '
          'máy xác minh, nói rõ điều nào chỉ là nghi vấn.')
_khoa, _khoa_nx = threading.Lock(), threading.Lock()


def _p(kho, ten):
    return os.path.join(pb.goc(kho), ten)


def _doc(p):
    try:
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
        return j if isinstance(j, dict) else {}
    except (OSError, ValueError):
        return {}


def _ghi(p, j):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(j, f, ensure_ascii=False)
    os.replace(p + '.tmp', p)


def _ngay(t):
    return tri._ngay(t)


def _rec(bd, v):
    x = bd.get(chi_muc._khoa_ban(v))
    return x if x and x.get('luat') == chi_muc.LUAT else None


def _tt(v):
    return khai_thac._tt_ban(v)


def _chu_tt(tt):
    return tri.TEN_TT_LK.get(tt, tt).split(' (')[0]


def dau_vet(kho, db, now=None, bo=()):
    """Dấu vết dữ liệu của báo cáo: sổ phiên bản, các nội dung đã vào chỉ mục, các dòng Drive của sổ mục lục (bàn, mục xếp tay), lượt kéo, ngày (vấn đề
    theo thời gian: chờ duyệt lâu, hết hiệu lực), cách lập. Không đổi thì báo cáo đã lưu còn đúng."""
    try:
        with open(os.path.join(pb.goc(kho), pb.SO), 'rb') as f:
            so = f.read()
    except OSError:
        so = b''
    c = chi_muc.doc(kho)
    rows = sorted((d['duong'], d.get('chu') or '', d.get('loai') or '', bool(d.get('sua'))) for d in tri._dong_drive(db))
    ngay = datetime.date.fromtimestamp(now or time.time()).isoformat()
    phu = [sorted(k for k, x in c['ban'].items() if x.get('luat') == chi_muc.LUAT), sorted(c.get('hong') or {}), rows, tri.du_lieu(kho), ngay,
           LUAT, chi_muc.LUAT, list(bo)]
    return hashlib.sha256(so + json.dumps(phu, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def _nguon(d, v, i=None, row=None):
    """Nguồn của một nhận định: File ID, tên, phiên bản, giờ sửa trên Drive, lúc máy chủ nhận, nơi, ngăn, dòng chữ làm căn cứ (i: chỉ số dòng)."""
    row = d['row'] if row is None else row
    o = v['o'][-1]
    rec = d['bd'].get(chi_muc._khoa_ban(v)) or {}
    tt = _tt(v)
    return {'fid': v['fid'], 'ten': tri._ten(o, v, row), 'n': v['n'], 'tong': v['tong'], 'luc': _ngay(v['luc']), 'thay': _ngay(v['thay']),
            'noi': tri._xem(o, row), 'tt': tt, 'chu_tt': _chu_tt(tt), 'dong': (i + 1) if i is not None else None,
            'chu': ((rec.get('dong') or {}).get(str(i)) or '') if i is not None else ''}


def _duyet(k, ma, d):
    """Phê duyệt thực tế theo sổ phiên bản (không theo tên ngăn hay tên file)."""
    if d['tt'] == 'da-duyet':
        return 'da_duyet', None
    if d['tt'] == 'sua-sau-duyet':
        return 'sua_sau_duyet', None

    def khac(w):
        return [x for kn in tri._khoa_nd(w) for x in k.duyet.get(kn, []) if x[0] != ma]
    if khac(d['v']):
        return 'trung_ban_duyet', None
    cu = [(w, khac(w)[0]) for w in d['doc'][:-1] if khac(w)]
    return ('khac_ban_duyet', max(cu, key=lambda x: x[0]['n'])) if cu else ('chua_co', None)


def _the_sl(chu_so, dv):
    return '%s %s' % (chu_so, dv) if dv else chu_so


def _pt_so(a, b):
    return abs(b - a) * 100.0 / a if a else 0.0


def lap(kho, db, now=None, bo=(), thay=None, dau=None):
    """Lập báo cáo điều hành từ sổ phiên bản và chỉ mục (không đọc chữ tài liệu). thay: {khoá vấn đề: lúc máy thấy lần đầu} của báo cáo đã lưu, để
    vấn đề cũ không thành cảnh báo mới. Người xem là quản trị viên (mọi tài liệu Host đọc được)."""
    now = now or time.time()
    thay = thay or {}
    dl = tri.du_lieu(kho)
    k = tri._Kho(kho, db)
    hs = tri.ho_so_doc(k, None)
    c = chi_muc.doc(kho)
    bd, hong, minh = c['ban'], c.get('hong') or {}, chi_muc._minh(bo)
    ds, chua, vd = [], [], []
    for ma, row, doc, tt, vs in hs:
        v = doc[-1]
        o = v['o'][-1]
        rec = _rec(bd, v)
        ten_loai = row.get('loai') or tai_lieu.drive_loai(o['kho'])
        d = {'fid': ma, 'row': row, 'v': v, 'doc': doc, 'vs': vs, 'tt': tt, 'rec': rec, 'bd': bd, 'ten': tri._ten(o, v, row), 'ten_loai': ten_loai,
             'loai': chi_muc.phan_loai(ten_loai, rec['loai'] if rec else None, bool(row.get('sua'))), 'ban': row.get('chu') or '',
             'the': [t for t in (rec or {}).get('the') or [] if not chi_muc._cua_minh(t, minh)]}
        d['duyet'], d['ban_duyet'] = _duyet(k, ma, d)
        ds.append(d)
        if tt != 'mat':
            ly = ('ban_hong' if v['sha'] in hong else 'chua_chi_muc') if not rec else 'khong_co_chu' if not rec['so_dong'] else (
                'doc_mot_phan' if rec.get('mot_phan') else 'chu_bi_cat' if rec['so_dong'] >= pb.TOI_DA_DONG else '')
            if ly:
                chua.append({'fid': ma, 'ten': d['ten'], 'n': v['n'], 'tong': v['tong'], 'ly_do': ly,
                             'chu_ly_do': rec['mot_phan'] + ', chưa kết luận thiếu hay đủ' if ly == 'doc_mot_phan' else CHUA_XET[ly]})
    hien = [d for d in ds if d['tt'] != 'mat']
    theo = {d['fid']: d for d in ds}

    def them(kieu, muc, nang, chu, nguon, khoa, luc):
        vd.append({'khoa': '%s:%s' % (kieu, khoa), 'kieu': kieu, 'ten_kieu': TEN_KIEU[kieu], 'muc': muc, 'chu_muc': TEN_MUC[muc], 'nang': nang,
                   'chu_nang': TEN_NANG[nang], 'chu': chu, 'nguon': nguon, 't': luc, 'luc': _ngay(luc)})

    # ---------- hợp đồng thiếu thông tin (các mục bắt buộc của phan_tich.HD_CAN, rút sẵn trong chỉ mục) ----------
    for d in hien:
        rec = d['rec']
        if d['loai']['loai'] != 'Hợp đồng' or not rec or not rec['so_dong']:
            continue
        mp = rec.get('mot_phan') or ('Chỉ đọc một phần: %d dòng đầu' % pb.TOI_DA_DONG if rec['so_dong'] >= pb.TOI_DA_DONG else '')
        if mp:                                  # phần chưa đọc có thể chứa các mục đó: không kết luận thiếu, nói rõ là chỉ đọc một phần
            them('doc_mot_phan', 'xac_minh', 'thap',
                 'Hợp đồng “%s” (%s): %s. Máy chưa kết luận hợp đồng thiếu hay đủ thông tin; phần chưa đọc cần người xem.' % (d['ten'], _chu_tt(d['tt']), mp),
                 [_nguon(d, d['v'])], '%s:%s:mot-phan' % (d['fid'], chi_muc._khoa_ban(d['v'])), d['v']['thay'])
            continue
        hd = rec['hd']
        trong = [(ten, hd[kh][1]) for kh, ten, _s, _c in phan_tich.HD_CAN if (hd.get(kh) or ['khong_thay'])[0] == 'trong']
        khong = [ten for kh, ten, _s, _c in phan_tich.HD_CAN if (hd.get(kh) or ['khong_thay'])[0] == 'khong_thay']
        if not trong and not khong:
            continue
        xm = d['loai']['muc'] == 'xac_minh'
        them('hd_thieu', 'xac_minh' if xm else 'nghi_van', 'cao' if any((hd.get(x) or ['khong_thay'])[0] != 'co' for x in HD_QUAN_TRONG) else 'vua',
             'Hợp đồng “%s” (%s) thiếu %d/%d mục bắt buộc: %s.%s' % (
                 d['ten'], _chu_tt(d['tt']), len(trong) + len(khong), len(phan_tich.HD_CAN),
                 '; '.join(['%s còn để trống' % n for n, _i in trong] + ['máy không thấy %s trong chữ' % n for n in khong]),
                 '' if xm else ' Tài liệu chỉ được đoán là hợp đồng theo tên file, chưa xác minh trong chữ.'),
             [_nguon(d, d['v'], i) for _n, i in trong] or [_nguon(d, d['v'])],
             '%s:%s:%s' % (d['fid'], chi_muc._khoa_ban(d['v']), ','.join(sorted([n for n, _i in trong] + khong))), d['v']['thay'])

    # ---------- giá, số liệu đổi qua các phiên bản (báo giá, hợp đồng) ----------
    for d in hien:
        if d['loai']['loai'] not in ('Báo giá', 'Hợp đồng'):
            continue
        for a, b in zip(d['doc'], d['doc'][1:]):
            ra, rb = _rec(bd, a), _rec(bd, b)
            if b['n'] != a['n'] + 1 or b['thay'] < now - CUA_SO * 86400 or not ra or not rb:
                continue
            doi, _them, _bo = phan_tich.khac_sl(ra['sl'], rb['sl'])
            if not doi:
                continue
            gia = [x for x in doi if '/' in x[5] or x[5] == 'đ']
            lon = max([_pt_so(ra['sl'][kh][2], rb['sl'][kh][2]) for kh in ra['sl'] if kh in rb['sl'] and ra['sl'][kh][4] == rb['sl'][kh][4]
                       and ('/' in rb['sl'][kh][4] or rb['sl'][kh][4] == 'đ')] or [0])     # % đổi giá lớn nhất, do máy tính
            them('so_lieu_doi', 'xac_minh', 'cao' if lon >= phan_tich.NGUONG_CHENH else 'vua' if gia else 'thap',
                 '%s “%s”: phiên bản %d/%d (máy chủ nhận lúc %s) đổi %d con số so với phiên bản %d/%d: %s.' % (
                     d['loai']['loai'], d['ten'], b['n'], b['tong'], _ngay(b['thay']), len(doi), a['n'], a['tong'],
                     '; '.join('%s %s → %s%s' % (n, _the_sl(sa, dv), _the_sl(sb, dv), (' (%s)' % p) if p else '') for n, _ia, _ib, sa, sb, dv, p in doi[:8])),
                 [s for n, ia, ib, *_r in doi[:4] for s in (_nguon(d, a, ia), _nguon(d, b, ib))],
                 '%s:%s:%s' % (d['fid'], chi_muc._khoa_ban(a), chi_muc._khoa_ban(b)), b['thay'])

    # ---------- bản mới nhất khác bản đã duyệt (theo nội dung, sổ phiên bản) ----------
    for d in hien:
        if d['duyet'] != 'khac_ban_duyet':
            continue
        w0, (ma2, w, r2) = d['ban_duyet']
        rw, rv = _rec(bd, w), d['rec']
        doi = phan_tich.khac_sl(rw['sl'], rv['sl'])[0] if rw and rv else []
        r2 = r2 or {}
        nd = [_nguon(d, w, ia, r2) for _n, ia, _ib, *_r in doi[:3]] or [_nguon(d, w, None, r2)]
        them('khac_ban_duyet', 'xac_minh', 'cao',
             '“%s”: phiên bản mới nhất %d/%d KHÁC bản đã duyệt “%s” (bản đã duyệt trùng nội dung phiên bản %d/%d của tài liệu này)%s. '
             'Máy không kết luận bản nào đang có hiệu lực.' % (
                 d['ten'], d['v']['n'], d['v']['tong'], tri._ten(w['o'][-1], w, r2), w0['n'], w0['tong'],
                 (': ' + '; '.join('%s %s → %s' % (n, _the_sl(sa, dv), _the_sl(sb, dv)) for n, _ia, _ib, sa, sb, dv, _p in doi[:6])) if doi else ''),
             nd + ([_nguon(d, d['v'], ib) for _n, _ia, ib, *_r in doi[:3]] or [_nguon(d, d['v'])]),
             '%s:%s:%s' % (d['fid'], chi_muc._khoa_ban(d['v']), chi_muc._khoa_ban(w)), d['v']['thay'])

    # ---------- tài liệu liên quan mâu thuẫn (quan hệ của chỉ mục) ----------
    co_the = [d for d in hien if d['rec'] and d['the']]
    qh = chi_muc.quan_he([{'fid': d['fid'], 'the': d['the']} for d in co_the])
    da_ten = set()
    for r in qh:
        a, b = theo[r['a']], theo[r['b']]
        if r['kieu'] == 'ma' and r['muc'] == 'xac_minh':
            if {kn for w in a['doc'] for kn in tri._khoa_nd(w)} & {kn for w in b['doc'] for kn in tri._khoa_nd(w)}:
                continue                      # bản chép của nhau (bản đã duyệt và file làm việc): phần "khác bản đã duyệt" lo
            sa, sb = a['rec']['sl'], b['rec']['sl']
            lech = [(kh, sa[kh], sb[kh]) for kh in sa if kh in sb and sa[kh][4] == sb[kh][4] and sa[kh][2] != sb[kh][2]]
            ten_so = r['x']['gia_tri']
            if r['dan']:
                dan, goc = theo[r['dan']], theo[r['goc']]
                if dan['fid'] != a['fid']:
                    lech = [(kh, y, x) for kh, x, y in lech]
                if lech:
                    them('mau_thuan', 'xac_minh', 'cao',
                         '%s “%s” dẫn số hiệu %s của %s “%s” nhưng ghi khác: %s.' % (
                             dan['loai']['loai'], dan['ten'], ten_so, goc['loai']['loai'].lower(), goc['ten'],
                             '; '.join('%s: %s ở “%s”, %s ở “%s”' % (x[1], _the_sl(x[3], x[4]), dan['ten'], _the_sl(y[3], y[4]), goc['ten']) for _kh, x, y in lech[:6])),
                         [s for _kh, x, y in lech[:3] for s in (_nguon(dan, dan['v'], x[0]), _nguon(goc, goc['v'], y[0]))],
                         '%s:%s:%s:%s' % (dan['fid'], goc['fid'], chi_muc._khoa_ban(dan['v']), chi_muc._khoa_ban(goc['v'])), max(dan['v']['thay'], goc['v']['thay']))
                to_a = {t['loi'] for t in dan['the'] if t['kieu'] == 'to_chuc'}
                to_b = {t['loi'] for t in goc['the'] if t['kieu'] == 'to_chuc'}
                if to_a and to_b and not to_a & to_b:
                    them('mau_thuan', 'nghi_van', 'vua',
                         '%s “%s” dẫn số hiệu %s của “%s” nhưng tên đối tác hai bên khác nhau: %s và %s. Cần người kiểm có đúng là cùng giao dịch.' % (
                             dan['loai']['loai'], dan['ten'], ten_so, goc['ten'],
                             ', '.join('“%s”' % t['gia_tri'] for t in dan['the'] if t['kieu'] == 'to_chuc'),
                             ', '.join('“%s”' % t['gia_tri'] for t in goc['the'] if t['kieu'] == 'to_chuc')),
                         [_nguon(dan, dan['v'], r['x']['dong'] - 1 if dan['fid'] == r['a'] else r['y']['dong'] - 1),
                          _nguon(goc, goc['v'], r['y']['dong'] - 1 if goc['fid'] == r['b'] else r['x']['dong'] - 1)],
                         'doi_tac:%s:%s:%s' % (dan['fid'], goc['fid'], ','.join(sorted(to_a | to_b))), max(dan['v']['thay'], goc['v']['thay']))
            elif r['x']['vai'] != 'nhac' and r['y']['vai'] != 'nhac':
                if lech:
                    them('mau_thuan', 'xac_minh', 'vua',
                         'Hai tài liệu cùng mang số hiệu %s nhưng ghi khác nhau: “%s” và “%s”: %s.' % (
                             ten_so, a['ten'], b['ten'], '; '.join('%s: %s và %s' % (x[1], _the_sl(x[3], x[4]), _the_sl(y[3], y[4])) for _kh, x, y in lech[:6])),
                         [s for _kh, x, y in lech[:3] for s in (_nguon(a, a['v'], x[0]), _nguon(b, b['v'], y[0]))],
                         'cung_so:%s:%s:%s:%s' % (a['fid'], b['fid'], chi_muc._khoa_ban(a['v']), chi_muc._khoa_ban(b['v'])), max(a['v']['thay'], b['v']['thay']))
                elif a['loai']['nhom'] != b['loai']['nhom']:
                    them('mau_thuan', 'nghi_van', 'thap',
                         'Hai tài liệu khác loại cùng mang số hiệu %s: %s “%s” và %s “%s”. Cần người kiểm có trùng số không.' % (
                             ten_so, a['loai']['loai'], a['ten'], b['loai']['loai'].lower(), b['ten']),
                         [_nguon(a, a['v'], r['x']['dong'] - 1), _nguon(b, b['v'], r['y']['dong'] - 1)],
                         'trung_so:%s:%s:%s' % (a['fid'], b['fid'], r['x']['khoa']), max(a['v']['thay'], b['v']['thay']))
        elif r['kieu'] == 'to_chuc' and r['muc'] == 'suy_luan':
            cap = tuple(sorted((r['x']['khoa'], r['y']['khoa'])))
            if cap in da_ten:
                continue                      # một cặp tên chỉ báo một lần, dù nhiều tài liệu cùng ghi
            da_ten.add(cap)
            them('mau_thuan', 'nghi_van', 'thap',
                 'Tên đối tác ghi khác nhau giữa các tài liệu: “%s” (ở “%s”) và “%s” (ở “%s”): cùng tên riêng, khác loại hình. Cần người kiểm có phải '
                 'cùng một đơn vị.' % (r['x']['gia_tri'], a['ten'], r['y']['gia_tri'], b['ten']),
                 [_nguon(a, a['v'], r['x']['dong'] - 1), _nguon(b, b['v'], r['y']['dong'] - 1)], 'ten:%s:%s' % cap, max(a['v']['thay'], b['v']['thay']))

    # ---------- hồ sơ bất thường (sổ phiên bản, chỉ mục) ----------
    for d in hien:
        v, rec = d['v'], d['rec']
        if d['tt'] == 'sua-sau-duyet':
            goc = next((x for x in reversed(d['doc']) if x['duyet_luc'] is not None and not x['rut']), None)
            them('bat_thuong', 'xac_minh', 'cao', '“%s” bị sửa ngay trong ngăn đã duyệt lúc %s, chưa được xác nhận duyệt lại: KHÔNG phải bản đã duyệt%s.' % (
                d['ten'], _ngay(v['thay']), ('; bản đã duyệt gần nhất là phiên bản %d/%d' % (goc['n'], goc['tong'])) if goc else ''),
                [_nguon(d, v)] + ([_nguon(d, goc)] if goc else []), 'sua_sau_duyet:%s:%d' % (d['fid'], v['n']), v['thay'])
        r = next((x['rut'] for x in reversed(d['vs']) if x['rut']), None)
        if r and r[0] >= now - CUA_SO * 86400 and d['tt'] != 'da-duyet':
            them('bat_thuong', 'xac_minh', 'vua', '“%s”: bản đã duyệt bị rút lúc %s (%s), hiện ở ngăn %s, không còn là bản đã duyệt.' % (
                d['ten'], _ngay(r[0]), tri.LY_DO_RUT.get(r[1], r[1]), _chu_tt(d['tt'])), [_nguon(d, v)], 'rut:%s:%d' % (d['fid'], int(r[0])), r[0])
        if d['tt'] == 'cho-duyet':
            tu = tri._tu_khi(d['vs'], 'cho-duyet')
            if tu and now - tu >= phan_tich.CHO_LAU * 86400:
                them('bat_thuong', 'xac_minh', 'vua', '“%s” nằm ở ngăn Chờ duyệt từ %s (%d ngày), chưa được duyệt.' % (d['ten'], _ngay(tu), int((now - tu) // 86400)),
                     [_nguon(d, v)], 'cho_lau:%s:%d' % (d['fid'], int(tu)), tu)
        if rec and d['loai']['loai'] == 'Báo giá' and rec.get('hieu_luc') and rec['hieu_luc'][1] < now:
            them('bat_thuong', 'xac_minh', 'vua', 'Báo giá “%s” đã hết hiệu lực, đang ở ngăn %s.' % (d['ten'], _chu_tt(d['tt'])),
                 [_nguon(d, v, rec['hieu_luc'][0])], 'het_hieu_luc:%s:%s' % (d['fid'], chi_muc._khoa_ban(v)), rec['hieu_luc'][1])
        nhom_ten = chi_muc.NHOM.get(d['ten_loai'], 'Khác')
        if v['sha'] in hong or (rec and not rec['so_dong'] and (nhom_ten != 'Khác' or d['loai']['nhom'] != 'Khác')):
            them('bat_thuong', 'nghi_van', 'thap', '“%s”: máy %s nên chưa kiểm được nội dung; cần người mở xem.' % (
                d['ten'], 'thấy bản chép trên máy chủ hỏng hay mất' if v['sha'] in hong else 'không đọc được chữ (bản scan chưa có lớp chữ, hay định dạng chưa đọc được)'),
                [_nguon(d, v)], 'khong_doc:%s:%s' % (d['fid'], v['sha']), v['thay'])
        if d['loai']['theo'] == 'noi_dung' and nhom_ten != 'Khác' and d['loai']['nhom'] != nhom_ten:
            them('bat_thuong', 'nghi_van', 'thap', '“%s”: tên file hay thư mục cho thấy là %s, nhưng tiêu đề trong chữ ghi %s. Cần người kiểm xếp đúng loại.' % (
                d['ten'], d['ten_loai'].lower(), d['loai']['loai'].lower()), [_nguon(d, v, d['loai']['dong'] - 1)],
                'ten_khac:%s:%s' % (d['fid'], chi_muc._khoa_ban(v)), v['thay'])

    # ---------- đối chiếu hồ sơ: tài liệu cùng hợp đồng so với nhau (thienkhu/doi_chieu.py, dữ kiện rút sẵn trong chỉ mục) ----------
    # giấy tờ nhạy cảm (tai_lieu.KIN_DRIVE) không vào đối chiếu
    ds_dc = [{'fid': d['fid'], 'ten': d['ten'], 'loai': d['loai']['loai'], 'dc': d['rec']['dc'], '_d': d} for d in hien
             if d['rec'] and d['rec'].get('dc') and d['ten_loai'] not in tai_lieu.KIN_DRIVE and d['loai']['loai'] not in tai_lieu.KIN_DRIVE]
    for x in doi_chieu.kiem(ds_dc):
        dd = [(y['_d'], i) for y, i in x['nguon']]
        them('doi_chieu', x['muc'], x['nang'], x['chu'] + ('' if x['muc'] == 'xac_minh' else ' Máy suy luận cùng hồ sơ, cần người kiểm.'),
             [_nguon(d, d['v'], i) for d, i in dd], '%s:%s' % (x['khoa'], ':'.join(chi_muc._khoa_ban(d['v']) for d, _i in dd)),
             max(d['v']['thay'] for d, _i in dd))

    # ---------- chống lặp cảnh báo, ưu tiên ----------
    gap = {}
    for x in vd:                              # cùng một khoá chỉ giữ một lần
        gap.setdefault(x['khoa'], x)
    vd = list(gap.values())
    for x in vd:
        x['tu_t'] = thay.get(x['khoa'], now)
        x['moi'] = x['tu_t'] >= now
        x['tu'] = _ngay(x['tu_t'])
    vd.sort(key=lambda x: (not x['moi'], NANG[x['nang']], x['muc'] != 'xac_minh', -x['t']))

    # ---------- nhóm theo công trình, dự án, khách hàng (thực thể máy thấy nguyên văn trong chữ) ----------
    nhom = {}
    for d in hien:
        for t in d['the']:
            if t['kieu'] in ('to_chuc', 'du_an'):
                g = nhom.setdefault((t['kieu'], t['khoa']), {'kieu': t['kieu'], 'chu_kieu': chi_muc.TEN_KIEU[t['kieu']], 'ten': t['gia_tri'], 'fid': []})
                if d['fid'] not in g['fid']:
                    g['fid'].append(d['fid'])
    co_nhom = {f for g in nhom.values() for f in g['fid']}
    nhom_ds = []
    for g in nhom.values():
        fs = set(g['fid'])
        cac = [x for x in vd if fs & {s['fid'] for s in x['nguon']}]
        nhom_ds.append({'kieu': g['kieu'], 'chu_kieu': g['chu_kieu'], 'ten': g['ten'], 'so_van_de': len(cac),
                        'cao': sum(1 for x in cac if x['nang'] == 'cao'),
                        'tai_lieu': [{'fid': f, 'ten': theo[f]['ten'], 'loai': chi_muc.chu_loai_gon(theo[f]['loai']), 'nhom': theo[f]['loai']['nhom'],
                                      'n': theo[f]['v']['n'], 'tong': theo[f]['v']['tong'], 'luc': _ngay(theo[f]['v']['luc']), 'chu_tt': _chu_tt(theo[f]['tt']),
                                      'duyet': theo[f]['duyet'], 'chu_duyet': TEN_DUYET[theo[f]['duyet']]} for f in g['fid']]})
    nhom_ds.sort(key=lambda g: (-g['cao'], -g['so_van_de'], -len(g['tai_lieu']), g['ten']))
    for x in vd:
        fs = {s['fid'] for s in x['nguon']}
        x['nhom'] = [g['ten'] for g in nhom_ds if fs & {t['fid'] for t in g['tai_lieu']}][:4]

    # ---------- biến động (tri_thuc.su_kien) ----------
    su = tri.su_kien(hs, now - GAN * 86400)
    dem_bd = {x: 0 for x in TEN_BD}
    bd_ds = []
    for luc, ma, row, v, o, viec, _tr in su:
        lo = ('moi' if 'thấy lần đầu' in viec else 'noi_dung' if viec.startswith('nội dung mới') else 'duyet' if 'đặt vào ngăn đã duyệt' in viec
              else 'rut' if 'kéo ra khỏi ngăn đã duyệt' in viec else 'mat' if 'không còn trên Drive' in viec else 'chuyen')
        dem_bd[lo] += 1
        if len(bd_ds) < TOI_DA_BIEN_DONG:
            bd_ds.append({'t': luc, 'luc': _ngay(luc), 'loai': lo, 'chu_loai': TEN_BD[lo], 'fid': ma, 'ten': tri._ten(o, v, row), 'n': v['n'], 'tong': v['tong'],
                          'viec': viec, 'noi': tri._xem(o, row)})

    # ---------- tổng quan ----------
    def dem(f, thu=None):
        ra = {}
        for d in hien:
            x = f(d)
            ra[x] = ra.get(x, 0) + 1
        ds2 = sorted(ra.items(), key=lambda z: (thu.index(z[0]) if thu and z[0] in thu else 99, -z[1], z[0]))
        return [[x, n] for x, n in ds2]

    def moc(d):
        tuoi = now - d['v']['luc']
        return next((ten for _k, ngay, ten in MOC if ngay is None or tuoi <= ngay * 86400), MOC[-1][2])
    tq = {'tai_lieu': len(hien), 'mat': len(ds) - len(hien), 'da_phan_tich': len(hien) - len(chua),
          'nhom': dem(lambda d: d['loai']['nhom'], list(chi_muc.NHOM_TEN)), 'loai': dem(lambda d: d['loai']['loai']),
          'cach_loai': dem(lambda d: {'noi_dung': 'Theo tiêu đề trong chữ (xác minh)', 'tay': 'Người điều hành xếp tay',
                                       'ten': 'Theo tên file, thư mục (suy luận)'}.get(d['loai']['theo'], 'Chưa nhận ra loại')),
          'ban': dem(lambda d: d['ban'] or 'Chưa rõ bàn'), 'trang_thai': dem(lambda d: _chu_tt(d['tt'])),
          'duyet': dem(lambda d: TEN_DUYET[d['duyet']], [TEN_DUYET[x] for x in TEN_DUYET]), 'cap_nhat': dem(moc, [x[2] for x in MOC]),
          'van_de': len(vd), 'xac_minh': sum(1 for x in vd if x['muc'] == 'xac_minh'), 'nghi_van': sum(1 for x in vd if x['muc'] == 'nghi_van'),
          'moi': sum(1 for x in vd if x['moi']), 'cao': sum(1 for x in vd if x['nang'] == 'cao'), 'bien_dong': len(su)}
    ly = ['%d tài liệu %s' % (n, CHUA_XET[l]) for l, n in ((l, sum(1 for x in chua if x['ly_do'] == l)) for l in CHUA_XET) if n]
    if not dl['xong']:
        ly.append('chưa có lượt kéo Google Drive nào thành công trọn')
    elif dl['keo'] > dl['xong']:
        ly.append('lượt kéo Drive gần nhất (%s) không xong, thay đổi trên Drive sau %s có thể chưa có' % (_ngay(dl['keo']), _ngay(dl['xong'])))
    r = {'v': LUAT, 't': now, 'luc': _ngay(now), 'dau': dau or '', 'trong': not ds, 'du_lieu': tri.chu_du_lieu(kho),
         'dong_bo': {'xong': _ngay(dl['xong']), 'keo': _ngay(dl['keo']), 'loi': bool(dl['keo'] > dl['xong'])},
         'day_du': not ly, 'ly_do': ly, 'chua_xet': chua, 'tong_quan': tq, 'van_de': vd, 'nhom': nhom_ds[:TOI_DA_NHOM], 'so_nhom': len(nhom_ds),
         'chua_nhom': len([d for d in hien if d['fid'] not in co_nhom]), 'bien_dong': {'tong': len(su), 'dem': dem_bd, 'ds': bd_ds, 'ngay': GAN}}
    r['chu'] = chu_bao_cao(r)
    return r


def chu_bao_cao(r):
    """Báo cáo viết thành chữ (máy lập), để đọc, chép, và đưa Claude khi viết nhận xét."""
    if r['trong']:
        return '\n'.join(['BÁO CÁO ĐIỀU HÀNH (máy lập lúc %s)' % r['luc'],
                          'CHƯA CÓ DỮ LIỆU: chưa có tài liệu Google Drive nào trong sổ phiên bản. Máy chỉ lập báo cáo từ tài liệu thật, không tạo số liệu mẫu.',
                          r['du_lieu']])
    tq = r['tong_quan']
    ra = ['BÁO CÁO ĐIỀU HÀNH (máy lập lúc %s từ sổ phiên bản và chỉ mục tri thức; chỉ đọc, không tự làm việc gì)' % r['luc'],
          ('Kết quả: ĐẦY ĐỦ.' if r['day_du'] else 'Kết quả: CHƯA ĐẦY ĐỦ (%s).' % '; '.join(r['ly_do'])), r['du_lieu'], '',
          'TỔNG QUAN: %d tài liệu đang có trên Drive, %d không còn trong nguồn; %d đã phân tích.' % (tq['tai_lieu'], tq['mat'], tq['da_phan_tich'])]
    for ten, khoa in (('Theo loại', 'nhom'), ('Theo bàn', 'ban'), ('Theo ngăn', 'trang_thai'), ('Phê duyệt thực tế', 'duyet'), ('Cập nhật trên Drive', 'cap_nhat')):
        ra.append('- %s: %s.' % (ten, ', '.join('%s %d' % (x, n) for x, n in tq[khoa]) or 'không có'))
    ra += ['', 'VẤN ĐỀ CẦN CHÚ Ý (%d; %d máy xác minh, %d nghi vấn; %d mới):' % (tq['van_de'], tq['xac_minh'], tq['nghi_van'], tq['moi'])]
    for i, x in enumerate(r['van_de']):
        ra.append('%d. [%s, %s%s] %s Nguồn: %s.' % (i + 1, x['chu_nang'], x['chu_muc'].lower(), ', mới' if x['moi'] else ', đã báo từ ' + x['tu'], x['chu'],
                                                  '; '.join(chu_nguon(s) for s in x['nguon'])))
    if not r['van_de']:
        ra.append('Không thấy vấn đề nào theo các luật của máy.')
    bd = r['bien_dong']
    ra += ['', 'BIẾN ĐỘNG %d NGÀY QUA (%d): %s.' % (bd['ngay'], bd['tong'], ', '.join('%s %d' % (TEN_BD[x], n) for x, n in bd['dem'].items() if n) or 'không có')]
    ra += ['- %s, %s “%s” (phiên bản %d/%d, File ID %s): %s.' % (x['luc'], x['chu_loai'], x['ten'], x['n'], x['tong'], x['fid'], x['viec']) for x in bd['ds'][:40]]
    if r['nhom']:
        ra += ['', 'THEO CÔNG TRÌNH, DỰ ÁN, KHÁCH HÀNG (máy thấy nguyên văn trong chữ; %d tài liệu chưa xác định được nhóm):' % r['chua_nhom']]
        for g in r['nhom']:
            ra.append('- %s “%s”: %d tài liệu (%s), %d vấn đề.' % (g['chu_kieu'], g['ten'], len(g['tai_lieu']), ', '.join(t['ten'] for t in g['tai_lieu'][:6]),
                                                             g['so_van_de']))
    if r['chua_xet']:
        ra += ['', 'CHƯA PHÂN TÍCH ĐƯỢC (%d): %s.' % (len(r['chua_xet']), '; '.join('“%s” (%s)' % (x['ten'], x['chu_ly_do']) for x in r['chua_xet'][:20]))]
    return '\n'.join(ra)


def chu_nguon(s):
    return '“%s” phiên bản %d/%d, File ID %s, sửa trên Drive %s%s' % (s['ten'], s['n'], s['tong'], s['fid'], s['luc'],
                                                                   (', dòng %d: “%s”' % (s['dong'], s['chu'][:120])) if s['dong'] else '')


def cap_nhat(kho, db, bo=(), now=None):
    """Vòng sổ mục lục của máy chủ gọi sau chỉ mục: lập và lưu báo cáo khi dấu vết dữ liệu đổi; không đổi thì không làm gì. Trả về (báo cáo, đã lập lại)."""
    now = now or time.time()
    with _khoa:
        cu = _doc(_p(kho, TEP))
        dau = dau_vet(kho, db, now, bo)
        if cu.get('dau') == dau and (cu.get('bao_cao') or {}).get('v') == LUAT:
            return cu['bao_cao'], False
        r = lap(kho, db, now, bo, cu.get('thay') or {}, dau)
        _ghi(_p(kho, TEP), {'dau': dau, 'bao_cao': r, 'thay': {x['khoa']: x['tu_t'] for x in r['van_de']}})
        return r, True


def xem(kho, db, bo=(), now=None):
    """Báo cáo cho trang quản trị: bản đã lưu khi dữ liệu chưa đổi ('luu' True); đã đổi mà vòng chưa kịp lập thì lập ngay trong lần xem, không ghi."""
    cu = _doc(_p(kho, TEP))
    dau = dau_vet(kho, db, now, bo)
    if cu.get('dau') == dau and (cu.get('bao_cao') or {}).get('v') == LUAT:
        return dict(cu['bao_cao'], luu=True)
    return dict(lap(kho, db, now, bo, cu.get('thay') or {}, dau), luu=False)


def nhan_xet_luu(kho, dau):
    """Nhận xét của Claude đã lưu cho đúng dấu vết dữ liệu này, hay None."""
    c = _doc(_p(kho, TEP_NX))
    return c if c.get('dau') == dau and dau else None


def bang_chung(kho, db, r):
    """Bằng chứng và kết quả máy lập đưa Claude (như phan_tich): mỗi nguồn của các vấn đề đứng đầu thành một mã N1, N2... với đúng dòng dẫn."""
    k = tri._Kho(kho, db)
    theo = {ma: (row, vs) for ma, row, _doc, _tt, vs in tri.ho_so_doc(k, None)}
    bc = phan_tich._BangChung(kho, None)
    tq = r['tong_quan']
    dong = ['BÁO CÁO ĐIỀU HÀNH (máy lập lúc %s). Kết quả: %s.' % (r['luc'], 'ĐẦY ĐỦ' if r['day_du'] else 'CHƯA ĐẦY ĐỦ (%s)' % '; '.join(r['ly_do'])),
            'Tổng quan: %d tài liệu đang có; theo loại: %s; phê duyệt thực tế: %s.' % (
                tq['tai_lieu'], ', '.join('%s %d' % (x, n) for x, n in tq['nhom']), ', '.join('%s %d' % (x, n) for x, n in tq['duyet'])),
            'Vấn đề (%d, xếp quan trọng trước; mức máy xác minh hay nghi vấn):' % tq['van_de']]
    for x in r['van_de'][:TOI_DA_VAN_DE_AI]:
        ref = []
        for s in x['nguon']:
            h = theo.get(s['fid'])
            v = next((w for w in h[1] if w['n'] == s['n']), None) if h else None
            if v is None:
                continue
            bc.cho_doc(v)
            ref.append(bc.dan(h[0], v, s['dong'] - 1 if s['dong'] else None)[1])
        dong.append('- [%s, %s] %s Nguồn: %s' % (x['chu_nang'], x['chu_muc'].lower(), x['chu'], '; '.join(ref) or 'không có'))
    bd = r['bien_dong']
    dong.append('Biến động %d ngày qua: %s.' % (bd['ngay'], ', '.join('%s %d' % (TEN_BD[x], n) for x, n in bd['dem'].items() if n) or 'không có'))
    return {'muc': bc.xong(), 'tom': '\n'.join(dong)}


def nhan_xet(kho, db, nghi, bo=(), now=None):
    """Claude viết nhận xét điều hành từ báo cáo máy lập (phan_tich.nhan_xet: máy kiểm từng câu, viết lại một lần, không đạt thì không đưa ra). Lưu theo
    dấu vết dữ liệu. {'loi'} khi chưa có gì để nhận xét (không gọi Claude)."""
    r = xem(kho, db, bo, now)
    if r['trong'] or not r['van_de']:
        return {'loi': 'Chưa có dữ liệu hay vấn đề nào để nhận xét: máy không gọi Claude.'}
    kq = bang_chung(kho, db, r)
    nx = phan_tich.nhan_xet(CAU_NX, kq, nghi)
    if not nx or not nx['tra_loi']:
        return {'loi': 'Claude trên máy host không trả lời được (%s).' % ((nx or {}).get('loi') or 'không có câu trả lời')}
    ra = {'dau': r['dau'], 'luc': _ngay(time.time()), 'xac_minh': nx['xac_minh'], 'lan': nx['lan'],
          'tra_loi': nx['tra_loi'][:2000] if nx['xac_minh'] else '', 'nguon': tri.nguon(kq['muc'], nx['kiem']['dan']) if nx['xac_minh'] else []}
    if r['dau']:
        with _khoa_nx:
            _ghi(_p(kho, TEP_NX), ra)
    return ra
