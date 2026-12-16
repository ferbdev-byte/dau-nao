# -*- coding: utf-8 -*-
"""Quy tắc thuần của vòng SEO hằng ngày (B99): bản đồ từ khoá toàn tỉnh (mỗi cụm một trang đích), luật chống ăn thịt từ khoá,
chọn một việc mỗi ngày từ số liệu Search Console, đo trước và sau, báo cáo tuần, đối chiếu tên và số điện thoại, gợi ý chữ cho video Reel.
Không đụng đĩa, không đụng mạng: phần đó ở phong/website.py.

Máy chủ chỉ tự làm được việc đi qua cổng ghi bài blog (viết bài mới cho cụm chưa có trang đích, giữ bài nháp ăn thịt lại). Sửa tiêu đề, mô tả,
schema hay thêm trang khu vực là sửa mã của website: vòng này soạn việc đó thành đề xuất cụ thể cho chủ, không tự làm."""
import re
import time

from . import seo

# dịch vụ của bản đồ: bốn trang dịch vụ đang có trên site, thêm chất thải nguy hại (page Facebook có nói, website chưa có trang nào)
DICH_VU = seo.DICH_VU + (('chat-thai', 'thu gom chất thải nguy hại'),)
KHOP = {'phe-lieu': 'phe lieu', 'tieu-huy': 'tieu huy', 'pha-do': 'pha do', 'thanh-ly': 'thanh ly', 'chat-thai': 'chat thai'}
CO_TRANG = {m for m, _ in seo.DICH_VU}       # dịch vụ site có trang: chỉ những dịch vụ này được viết bài (bài chỉ viết từ chữ trên site)
SCHEMA_CAN = ('LocalBusiness', 'Service', 'FAQPage')
DO_SAU = 7 * 86400          # đo lại sau chừng ấy
KHONG_LAP = 14 * 86400      # một đề xuất không nêu lại trong chừng ấy
GIU_VIEC, GIU_TUAN = 60, 8
NGOAI_TRANG = re.compile(r'/(?:blogs?$|categories|careers|chinh-sach|about$|contact$)')


def so(x):
    """'5,3' -> 5.3; '—' hay rỗng -> None."""
    try:
        return float(str(x).replace(',', '.'))
    except ValueError:
        return None


def hang(p):
    """Thứ bậc làm trang đích: trang dịch vụ khu vực 0, trang chủ 1, bài blog 2."""
    return 2 if p.startswith('/blogs/') else 1 if p == '/' else 0


def nhan(p, tieu=''):
    """Chữ nhận diện một trang: tiêu đề cộng chữ trong đường dẫn, không dấu."""
    return seo.bo_dau(tieu + ' ' + p.replace('-', ' ').replace('/', ' '))


def _khop(c, t):
    return KHOP[c['ma'].rsplit('-', 1)[0]] in t and seo.bo_dau(c['dia_danh']) in t


def ban_do(trang, bang):
    """Bản đồ từ khoá: mỗi dịch vụ nhân mỗi địa danh một cụm, trang đích là trang mạnh nhất có cả dịch vụ và địa danh trong tiêu đề hay đường dẫn.
    trang: {đường dẫn: tiêu đề} các trang trên site (bài blog có thể rỗng tiêu đề); bang: bảng Search Console (seo.bang_gsc).
    'trung': bài blog trên site cùng nhắm cụm đã có trang đích (ăn thịt từ khoá)."""
    gsc = {seo.bo_dau(r[0]): r for r in (bang or {}).get('tu_khoa') or []}
    nd = {p: nhan(p, t) for p, t in (trang or {}).items()}
    ra = []
    for ma, cum in DICH_VU:
        for i, (ten, nhom) in enumerate(seo.DIA_DANH):
            c = {'ma': '%s-%d' % (ma, i), 'cum': '%s %s' % (cum, ten), 'dich_vu': cum, 'dia_danh': ten, 'nhom': nhom, 'co_trang': ma in CO_TRANG}
            khop = sorted((p for p in nd if _khop(c, nd[p])), key=lambda p: (hang(p), len(p), p))
            r = gsc.get(seo.bo_dau(c['cum']))
            c.update(dich=khop[0] if khop else '', trung=[p for p in khop[1:] if hang(p) == 2],
                     vt7=so(r[1]) if r else None, vt28=so(r[2]) if r else None, hien=int(r[4]) if r else 0, nhap=int(r[5]) if r else 0)
            ra.append(c)
    return ra


def an_thit(tieu, slug, cum_ma, bd):
    """Luật chống ăn thịt từ khoá cho một bài blog: (trang đích bị giành, cụm) hay None.
    Bài giành cụm khi nhắm đúng cụm đã có trang đích khác, khi tiêu đề chứa nguyên cụm đó, hay khi tiêu đề có cả dịch vụ và địa danh
    của một trang dịch vụ khu vực."""
    minh = '/blogs/' + (slug or '')
    t = nhan(minh, tieu)
    for c in bd or []:
        p = c.get('dich')
        if p and p != minh and (c['ma'] == cum_ma or seo.bo_dau(c['cum']) in t or (hang(p) == 0 and _khop(c, t))):
            return p, c['cum']
    return None


def cum_trong(bd):
    """Mã các cụm chưa có trang đích, dịch vụ có trang trên site: chỉ những cụm này được viết bài mới."""
    return {c['ma'] for c in bd if c['co_trang'] and not c['dich']}


def trang_dv(bd, cum_ma):
    """Trang dịch vụ khu vực cùng dịch vụ với cụm (bài mới phải dẫn liên kết về đó), '' nếu site chưa có."""
    dv = str(cum_ma or '').rsplit('-', 1)[0] + '-'
    return min((c['dich'] for c in bd or [] if c['ma'].startswith(dv) and c['dich'] and hang(c['dich']) == 0), key=len, default='')


def _ty(n, h):
    return ('%.1f%%' % (100.0 * n / h)).replace('.', ',') if h else '0%'


def ung_vien(bd, bang, thieu_schema, viet_duoc):
    """Mọi việc có thể làm hôm nay, mỗi việc kèm điểm tác động (theo lượt hiển thị 28 ngày). tu_dong: máy chủ tự làm được qua cổng ghi bài."""
    ra = []
    for c in bd:
        if c['trung'] and c['dich']:
            ra.append({'loai': 'trung', 'muc': c['dich'], 'cum': c['cum'], 'diem': 2 * c['hien'] + 5, 'tu_dong': False,
                       'chu': 'Bài %s cùng nhắm cụm "%s" với trang %s nên Google chia điểm cho cả hai. Trong trang quản trị website, đổi tiêu đề bài sang '
                              'góc khác (hỏi đáp, kinh nghiệm) và thêm liên kết về %s, hay ẩn bài.' % (', '.join(c['trung'][:3]), c['cum'], c['dich'], c['dich'])})
        v7, v28 = c['vt7'], c['vt28']
        if c['dich'] and c['hien'] >= 20 and v7 is not None and v28 is not None and v7 - v28 >= 3:
            ra.append({'loai': 'noi-dung', 'muc': c['dich'], 'cum': c['cum'], 'diem': c['hien'] + 10, 'tu_dong': False,
                       'chu': 'Cụm "%s" tụt từ vị trí %s (28 ngày) xuống %s (7 ngày). Bổ sung trang %s: thêm đoạn nói rõ khu vực %s, thêm câu hỏi đáp, '
                              'và thêm liên kết về trang này từ các bài blog cùng dịch vụ.' % (c['cum'], seo._vt(v28), seo._vt(v7), c['dich'], c['dia_danh'])})
        if c['co_trang'] and not c['dich'] and viet_duoc:
            ra.append({'loai': 'bai-moi', 'muc': '', 'cum': c['cum'], 'ma_cum': c['ma'], 'diem': c['hien'] + 3, 'tu_dong': True,
                       'chu': 'Viết bài blog cho cụm "%s" (chưa có trang nào nhắm cụm này).' % c['cum']})
    if not any(c['dich'] for c in bd if not c['co_trang']):
        ra.append({'loai': 'trang-dich-vu', 'muc': '', 'cum': DICH_VU[-1][1], 'diem': 8, 'tu_dong': False,
                   'chu': 'Website chưa có trang dịch vụ %s. Nếu công ty làm dịch vụ này, thêm một trang dịch vụ (cách làm, khu vực phục vụ, hỏi đáp) '
                          'giống ba trang khu vực đang có. Có trang rồi máy chủ mới viết bài cho từng khu vực.' % DICH_VU[-1][1]})
    for r in (bang or {}).get('trang') or []:
        h, n, v = int(r[4] or 0), int(r[5] or 0), so(r[2])
        if h >= 100 and v is not None and v <= 10 and n < 0.03 * h:
            ra.append({'loai': 'tieu-de', 'muc': r[0], 'cum': '', 'diem': round(h * (1 - n / (0.03 * h))), 'tu_dong': False,
                       'chu': 'Trang %s có %d lượt hiện, đứng khoảng %s nhưng chỉ %d lượt bấm (%s). Viết lại tiêu đề và mô tả cho rõ dịch vụ, khu vực '
                              'và lời mời gọi, giữ nguyên cụm chính.' % (r[0], h, seo._vt(v), n, _ty(n, h))})
    for p, thieu in sorted((thieu_schema or {}).items()):
        ra.append({'loai': 'schema', 'muc': p, 'cum': '', 'diem': 15, 'tu_dong': False,
                   'chu': 'Trang %s chưa có dữ liệu có cấu trúc %s. Thêm vào trang để Google hiểu đây là dịch vụ tại địa phương.' % (p, ', '.join(thieu))})
    return ra


def chon(ung, viec, now):
    """Việc có điểm cao nhất, bỏ đề xuất đã nêu trong KHONG_LAP ngày qua. None khi không còn việc nào."""
    da = {(v.get('loai'), v.get('muc'), v.get('cum')) for v in viec or [] if now - v.get('luc', 0) < KHONG_LAP}
    con = [u for u in ung if (u['loai'], u['muc'], u['cum']) not in da]
    return max(con, key=lambda u: (u['diem'], u['tu_dong'])) if con else None


def do(v, bd, bang):
    """Số đo của mục tiêu một việc lúc này: cụm (vị trí 7 và 28 ngày, hiện, nhấp) hay trang (theo bảng trang)."""
    c = next((c for c in bd or [] if c['cum'] == v.get('cum')), None)
    if c:
        return {'vt7': c['vt7'], 'vt28': c['vt28'], 'hien': c['hien'], 'nhap': c['nhap']}
    r = next((r for r in (bang or {}).get('trang') or [] if r[0] == v.get('muc')), None)
    return {'vt7': so(r[1]), 'vt28': so(r[2]), 'hien': int(r[4] or 0), 'nhap': int(r[5] or 0)} if r else {}


def do_lai(viec, bd, bang, now):
    """Ghi số đo sau cho các việc đã đủ DO_SAU ngày. Trả True nếu có việc được ghi."""
    doi = False
    for v in viec or []:
        if v.get('sau') is None and now - v.get('luc', now) >= DO_SAU:
            v['sau'], v['luc_sau'], doi = do(v, bd, bang), now, True
    return doi


def _sdt(s):
    d = re.sub(r'\D', '', str(s or ''))
    return '0' + d[2:] if d.startswith('84') and len(d) > 10 else d


def nap_lech(gbp, fb_ten, fb_sdt):
    """Tên và số điện thoại trên page Facebook so với website (thẻ Hồ sơ Google). [câu lệch]; thiếu dữ liệu một bên thì không so."""
    m = {x['ma']: x['chu'] for x in gbp or []}
    ra = []
    if m.get('sdt') and fb_sdt and _sdt(m['sdt']) != _sdt(fb_sdt):
        ra.append('Số điện thoại trên page Facebook (%s) khác website (%s). Sửa mục Giới thiệu của page cho giống website.' % (fb_sdt, m['sdt']))
    a, b = seo.bo_dau(m.get('ten')), seo.bo_dau(fb_ten)
    if a and b and a not in b and b not in a:
        ra.append('Tên page Facebook (%s) khác tên trên website (%s).' % (fb_ten, m['ten']))
    return ra


def _hoa(s):
    return s[:1].upper() + s[1:]


def reel(bd, gbp):
    """Gợi ý tiêu đề và mô tả video Reel cho từng dịch vụ có trang: địa danh có nhiều lượt tìm nhất (chưa có thì Rạch Giá), tên và số điện thoại
    đúng như website. Chỉ là chữ gợi ý để người đăng chép, không có dữ kiện nào ngoài website."""
    m = {x['ma']: x['chu'] for x in gbp or []}
    ra = []
    for ma, cum in seo.DICH_VU:
        c = max((c for c in bd if c['ma'].startswith(ma + '-') and c['nhom'] != 'Tỉnh cũ'), key=lambda c: (c['hien'], c['dia_danh'] == 'Rạch Giá'))
        noi = c['dia_danh']
        ra.append({'dich_vu': cum, 'tieu_de': '%s %s' % (_hoa(cum), noi) if noi == 'An Giang' else '%s ở %s, An Giang' % (_hoa(cum), noi),
                   'mo_ta': ' '.join(x for x in (
                       '%s nhận %s %s, kể cả vùng Kiên Giang cũ.' % (m.get('ten') or 'Chúng tôi', cum,
                                                                     'khắp tỉnh An Giang' if noi == 'An Giang' else 'ở %s và các nơi khác trong tỉnh An Giang' % noi),
                       ('Gọi hoặc nhắn Zalo %s.' % m['sdt']) if m.get('sdt') else '',
                       '#%s #AnGiang #KienGiang' % ''.join(w.capitalize() for w in seo.bo_dau(cum).split())) if x)})
    return ra


def tuan(cu, bd, bang, viec, viec_chu, now):
    """Báo cáo tuần (giữ GIU_TUAN tuần, tuần này cập nhật mỗi ngày): tổng hiện và nhấp 28 ngày, các cụm chính, việc đã làm, việc chủ cần làm."""
    dau = seo.dau_tuan(now)
    chinh = sorted((c for c in bd if c['hien'] or c['dich']), key=lambda c: (-c['hien'], c['ma']))[:15]
    moi = {'tuan': time.strftime('%Y-%m-%d', time.localtime(dau)), 'luc': now, 'hien': int((bang or {}).get('hien') or 0), 'nhap': int((bang or {}).get('nhap') or 0),
           'tu_khoa': [{'cum': c['cum'], 'dich': c['dich'], 'vt7': c['vt7'], 'vt28': c['vt28'], 'xu_huong': seo.xu_huong(c['vt7'], c['vt28']),
                        'hien': c['hien'], 'nhap': c['nhap']} for c in chinh],
           'viec': [v for v in viec or [] if v.get('luc', 0) >= dau], 'viec_chu': list(viec_chu)}
    ds = [t for t in (cu or {}).get('tuan') or [] if isinstance(t, dict) and t.get('tuan') != moi['tuan']]
    return {'tuan': sorted(ds + [moi], key=lambda t: t['tuan'], reverse=True)[:GIU_TUAN]}


# B117: trạng thái một lượt van-phong/seo-tuan.ps1 (dòng cuối Nhat-ky/seo/tom-tat.jsonl) -> câu cho người đọc
SEO_TUAN_LOI = {'loi': 'chạy lỗi', 'chan': 'dừng vì sửa ra ngoài phần được sửa', 'build-hong': 'bản build hỏng, PR để mở',
                'chua-gop': 'chưa gộp được PR', 'cho-gop': 'PR chờ gộp'}


def dong_seo_tuan(ban_ghi):
    """Dòng "SEO tuần" của thẻ Website & SEO: ngày chạy, điểm (so tuần trước), số mục đã sửa. Bản ghi sai dạng thì ''."""
    if not isinstance(ban_ghi, dict) or not re.fullmatch(r'\d{4}-\d\d-\d\d', str(ban_ghi.get('ngay', ''))):
        return ''
    ngay = '%s/%s' % (ban_ghi['ngay'][8:], ban_ghi['ngay'][5:7])
    tt = ban_ghi.get('trang_thai')
    if tt == 'mat-mang':
        return 'SEO tuần %s: bỏ qua vì mất mạng.' % ngay
    diem, truoc, sau = ban_ghi.get('diem'), ban_ghi.get('diem_truoc'), ban_ghi.get('diem_sau')
    cau = 'SEO tuần %s: ' % ngay
    if isinstance(diem, int):
        len_ = ' lên %d sau khi sửa' % sau if tt == 'xong' and isinstance(sau, int) and sau != diem else ''
        cau += 'điểm %d%s%s, ' % (diem, len_, ' (tuần trước %d)' % truoc if isinstance(truoc, int) else '')
    if tt in SEO_TUAN_LOI:
        return cau + SEO_TUAN_LOI[tt] + '. Xem Nhat-ky\\seo\\seo-tuan.log.'
    n = ban_ghi.get('so_muc_sua') if isinstance(ban_ghi.get('so_muc_sua'), int) else 0
    return cau + ('đã sửa %d mục trên website.' % n if n else 'không có mục nào cần sửa.')
