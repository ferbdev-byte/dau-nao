# -*- coding: utf-8 -*-
"""B87: Nhật ký nhận. Hôm nào ai đẩy gì lên máy chủ (tài liệu kéo từ Drive và kỹ năng các bàn gửi), từng tệp đang ở bước nào, vì sao còn chờ.

Hai phần:
- So: sổ nhỏ trên đĩa, mỗi ngày một tệp JSON lines (`<thư mục>/<YYYY-MM-DD>.jsonl`), giữ GIU_NGAY ngày. Mỗi dòng là một lần máy chủ thấy một
  tệp Drive ở một chỗ mới (ai, thư mục, lúc, dung lượng) hay một lần một bàn gửi kỹ năng (chỉ số đếm). Không có nội dung tệp.
- Các hàm thuần (không đụng đĩa, mạng): trạng thái một tệp theo dòng của nó trong sổ mục lục, tổng theo người, tiến trình lô lớn, lọc và
  chia trang, CSV, giờ kéo Drive kế tiếp. Máy chủ ghép ở thienkhu/may_chu/nhat_ky_nhan.py.
"""
import csv
import io
import json
import os
import re
import time

from . import tai_lieu

GIU_NGAY = 90
NHIEU_TEP, NHIEU_BYTE = 500, 2 * 1024 ** 3      # một người đẩy hơn chừng này trong một ngày thì cảnh báo
MOI_TRANG = 50
# trạng thái của một tệp, theo thứ tự bốn bước: nhận → mục lục → đặt tên và xếp loại → tìm được
TT = {'nhan': 'Đã nhận', 'ml': 'Đã vào mục lục', 'ten': 'Đã đặt tên', 'tim': 'Tìm được', 'cho_duyet': 'Chờ duyệt', 'chan': 'Bị chặn',
      'bo': 'Không vào mục lục', 'loi': 'Không đọc được', 'mat': 'Đã chuyển hay xoá', 'phat': 'Đã phát', 'trung': 'Trùng', 'nhap': 'Bản nháp'}
BUOC = {'nhan': 1, 'ml': 2, 'ten': 3, 'tim': 4, 'cho_duyet': 2, 'bo': 1, 'chan': 1, 'loi': 2, 'mat': 1, 'nhap': 2}   # số bước đã xong
DANG = ('nhan', 'ml', 'ten')       # đang xử lý
HONG = ('chan', 'loi')             # lỗi hay bị chặn
TU_DUYET = 'Tự duyệt theo luật chủ 17/12'     # B122: lý do hiện cạnh tệp nhạy cảm của bàn sếp máy đã tự duyệt
XONG = ('tim','cho_duyet', 'bo', 'chan', 'loi', 'mat', 'nhap')   # máy chủ không làm gì thêm (chờ người hay đã xong)
CHUNG = 'Drive chung'              # người của tệp nằm ngoài thư mục bàn nào


def ngay_cua(luc):
    return time.strftime('%Y-%m-%d', time.localtime(luc))


def _dau_ngay(ngay):
    return time.mktime(time.strptime(ngay, '%Y-%m-%d'))


_NGAY = re.compile(r'^\d{4}-\d{2}-\d{2}$')


class So:
    """Sổ nhận trên đĩa. Ghi thêm dòng (append), đọc cả ngày. Chỉ máy chủ ghi."""

    def __init__(self, thu_muc):
        self.thu_muc = thu_muc
        self._khoa = {}        # ngày -> tập khoá đã ghi (tệp Drive: mã|chỗ), để không ghi một tệp hai lần
        self._doc = {}         # ngày -> (mtime, cỡ, dòng)

    def _p(self, ngay):
        return os.path.join(self.thu_muc, ngay + '.jsonl')

    def khoa(self, ngay):
        if ngay not in self._khoa:
            self._khoa = {k: v for k, v in self._khoa.items() if k >= ngay_cua(time.time() - 2 * 86400)}
            self._khoa[ngay] = {r['k'] + '|' + r.get('ma', '') + '|' + r.get('cho', '') for r in self.doc(ngay) if r['k'] == 'tl'}
        return self._khoa[ngay]

    def ghi(self, ds):
        """Ghi các dòng, mỗi dòng vào tệp của ngày theo 'luc'. Dòng tệp Drive đã có (cùng mã và chỗ trong ngày đó) thì bỏ. Trả số dòng đã ghi."""
        theo = {}
        for r in ds:
            ngay = ngay_cua(r['luc'])
            if r['k'] == 'tl':
                k = 'tl|%s|%s' % (r['ma'], r['cho'])
                kh = self.khoa(ngay)
                if k in kh:
                    continue
                kh.add(k)
            theo.setdefault(ngay, []).append(r)
        if not theo:
            return 0
        os.makedirs(self.thu_muc, exist_ok=True)
        for ngay, rs in theo.items():
            with open(self._p(ngay), 'a', encoding='utf-8', newline='\n') as f:
                f.write(''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rs))
        return sum(len(x) for x in theo.values())

    def doc(self, ngay):
        """Mọi dòng của một ngày (dòng hỏng bỏ qua). Đọc lại chỉ khi tệp đổi."""
        if not _NGAY.match(str(ngay)):
            return []
        p = self._p(ngay)
        try:
            st = os.stat(p)
        except OSError:
            return []
        cu = self._doc.get(ngay)
        if cu and cu[0] == st.st_mtime_ns and cu[1] == st.st_size:
            return cu[2]
        ds = []
        with open(p, encoding='utf-8', errors='replace') as f:
            for dong in f:
                try:
                    r = json.loads(dong)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get('k') in ('tl', 'kn') and isinstance(r.get('luc'), (int, float)):
                    ds.append(r)
        self._doc = {k: v for k, v in self._doc.items() if k >= ngay_cua(time.time() - 3 * 86400)}
        self._doc[ngay] = (st.st_mtime_ns, st.st_size, ds)
        return ds

    def cac_ngay(self):
        try:
            return sorted((f[:10] for f in os.listdir(self.thu_muc) if _NGAY.match(f[:10]) and f.endswith('.jsonl')), reverse=True)
        except OSError:
            return []

    def don(self, now):
        """Bỏ tệp của ngày cũ hơn GIU_NGAY ngày."""
        moc = ngay_cua(now - GIU_NGAY * 86400)
        for n in self.cac_ngay():
            if n < moc:
                try:
                    os.remove(self._p(n))
                except OSError:
                    pass


# ---------- các hàm thuần ----------
def dong_drive(m, dich, rel, chu, luc, co):
    """Một dòng sổ cho tệp Drive mã m ở dich/rel (đường dẫn trong thư mục đã chọn). chu: bàn chủ ('' khi không của ai). Tên giống bí mật thì che."""
    phan = [p for p in str(rel).replace('\\', '/').split('/') if p]
    ten = phan[-1] if phan else ''
    thu = phan[1:-1] if chu and len(phan) > 1 else phan[:-1]       # thư mục trong thư mục bàn (1_DangLam...), hay trong thư mục đã chọn
    return {'k': 'tl', 'ma': m, 'ban': chu, 'dich': dich, 'duong': '/'.join(phan), 'cho': '%s/%s' % (dich, '/'.join(phan[:-1])),
            'thu': '/'.join(thu), 'ten': che(ten), 'luc': int(luc), 'co': int(co or 0)}


def che(ten):
    """Tên giống mật khẩu, khoá, cookie: chỉ giữ đuôi. Tên đó không bao giờ vào sổ hay lên trang."""
    if not tai_lieu.BI_MAT.search(ten):
        return ten
    duoi = os.path.splitext(ten)[1]
    return '(tên ẩn)' + (duoi if len(duoi) <= 8 else '')


def ly_bo(ten):
    """Tệp không bao giờ vào mục lục: (trạng thái, lý do) hay None."""
    t = ten.lower()
    if ten == '(tên ẩn)' or ten.startswith('(tên ẩn).') or tai_lieu.BI_MAT.search(ten):
        return 'chan', 'Tên giống mật khẩu hay khoá nên máy chủ không đọc'
    if tai_lieu.CHAY.search(ten):
        return 'chan', 'Tệp chạy chương trình nên máy chủ không đọc'
    if ten.startswith(('~$', '.')) or tai_lieu.RAC.search(ten):
        return 'bo', 'Bản nháp hay tệp tạm, không vào mục lục'
    if t.endswith(tai_lieu.LOI_TAT):
        return 'bo', 'Lối tắt, không có nội dung để đọc'
    if ten in ('CLAUDE.md', 'AGENTS.md', 'GEMINI.md'):
        return 'bo', 'Lời dặn cho trợ lý, không phải tài liệu'
    return None


def trang_thai(r, row, ctx):
    """(trạng thái, lý do) của dòng tệp Drive r theo dòng của nó trong sổ mục lục (row, None khi chưa có).
    ctx: {'con': hàm(mã, chỗ) -> tệp còn ở chỗ đó trên Drive (None: không biết), 'cho_doc': số tệp máy chủ còn chờ đọc,
    'nghi': '' | 'tat' | 'tran' | 'loi' (việc đặt tên), 'tri': lúc chỉ mục tri thức cập nhật gần nhất (None: tri thức tắt)}."""
    bo = ly_bo(r.get('ten') or '')
    if bo:
        return bo
    con = ctx.get('con')
    if row is None:
        if con and not con(r.get('ma'), r.get('cho')):
            return 'mat', 'Đã chuyển chỗ hay xoá trên Drive'
        n = ctx.get('cho_doc') or 0
        return 'nhan', ('Chờ vào mục lục, máy chủ còn %d tệp phải đọc trước' % n) if n else 'Chờ lượt đọc kế tiếp (khoảng 1 phút)'
    if tai_lieu.la_nhap(r):       # B90: đã vào mục lục nhưng tìm, xin hay trợ lý đều không thấy
        return 'nhap', 'Bản nháp - không ai tìm thấy'
    if row.get('gan') == 2:
        return 'loi', 'Không đọc được chữ trong tệp. Người điều hành đặt tên tay ở màn Tài liệu'
    if tai_lieu.la_kin(row) and not row.get('sua') and not row.get('tu_duyet'):      # B122: tệp bàn sếp máy đã tự duyệt thì không chờ
        return 'cho_duyet', 'Tệp nhạy cảm (lương, chấm công, nhân sự...): chờ người điều hành duyệt'
    if row.get('gan') != 1:
        return 'ml', {'tat': 'Việc đặt tên đang tắt trên máy chủ', 'tran': 'Claude trên máy chủ hết lượt hôm nay, sẽ làm khi có lại',
                      'loi': 'Claude trên máy chủ đang lỗi, sẽ làm khi có lại'}.get(ctx.get('nghi') or '', 'Đang xếp hàng chờ đặt tên')
    tri = ctx.get('tri')
    if tri is not None and tri < (row.get('gan_luc') or 0):
        return 'ten', 'Đang cập nhật ô tìm (khoảng 1 phút)'
    return 'tim', TU_DUYET if row.get('tu_duyet') else ''


def xem_tl(r, row, ctx):
    """Một tệp cho trang: dòng sổ, cộng trạng thái, bước đã xong, tên mới và loại khi đã đặt."""
    tt, ly = trang_thai(r, row, ctx)
    x = {'k': 'tl', 'luc': r['luc'], 'ban': r.get('ban') or '', 'ten': r.get('ten') or '', 'thu': r.get('thu') or '', 'co': r.get('co') or 0,
         'tt': tt, 'ly': ly, 'buoc': BUOC[tt]}
    if row:
        x['ml_luc'] = int(row.get('them') or 0)
        if row.get('gan') == 1:
            x.update(ten_moi=row.get('nhan') or '', loai=row.get('loai') or '', ten_luc=int(row.get('gan_luc') or 0))
        if (row.get('n_bam') or 0) > 1:
            x['trung'] = 1           # nội dung giống hệt một tệp khác đã có trong sổ
    return x


def xem_kn(r):
    """Một lần gửi kỹ năng (một bộ hay một kỹ năng) cho trang: chỉ số đếm."""
    dem = {k: int(r.get(k) or 0) for k in ('phat', 'cho', 'chan', 'trung', 'loi')}
    tt = 'cho_duyet' if dem['cho'] else 'chan' if dem['chan'] else 'phat' if dem['phat'] else 'trung' if dem['trung'] else 'loi'
    ly = ', '.join('%d %s' % (dem[k], t) for k, t in (('phat', 'tự phát'), ('cho', 'chờ duyệt'), ('chan', 'bị chặn'), ('trung', 'trùng'),
                                                      ('loi', 'không nhận')) if dem[k])
    return {'k': 'kn', 'luc': r['luc'], 'ban': r.get('ban') or '', 'ten': ('Bộ %s' % r['lo']) if r.get('lo') else 'Một kỹ năng',
            'thu': 'bộ gửi' if r.get('lo') else '', 'co': 0, 'so': int(r.get('so') or 0), 'tt': tt, 'ly': ly, **dem}


def gop_kn(ds):
    """Các dòng kỹ năng cùng bàn cùng bộ gộp thành một (một lần thả nhiều kỹ năng đi nhiều lô)."""
    ra, bo = [], {}
    for r in sorted(ds, key=lambda r: r['luc']):
        if not r.get('lo'):
            ra.append(dict(r))
            continue
        k = (r.get('ban'), r['lo'])
        if k not in bo:
            bo[k] = dict(r)
            ra.append(bo[k])
            continue
        x = bo[k]
        for c in ('so', 'phat', 'cho', 'chan', 'trung', 'loi'):
            x[c] = int(x.get(c) or 0) + int(r.get(c) or 0)
        x['luc'] = r['luc']
    return ra


def tong_nguoi(ds):
    """Bảng tổng theo người trong ngày: [{nguoi, tl, co, kn, dang, cho_duyet, hong, cuoi}], người đẩy nhiều trước."""
    t = {}
    for x in ds:
        n = x['ban'] or CHUNG
        y = t.setdefault(n, {'nguoi': n, 'tl': 0, 'co': 0, 'kn': 0, 'dang': 0, 'cho_duyet': 0, 'hong': 0, 'cuoi': 0})
        y['cuoi'] = max(y['cuoi'], x['luc'])
        if x['k'] == 'kn':
            y['kn'] += x['so']
            y['cho_duyet'] += x['cho']
            y['hong'] += x['chan']
            continue
        y['tl'] += 1
        y['co'] += x['co']
        y['dang'] += x['tt'] in DANG
        y['cho_duyet'] += x['tt'] == 'cho_duyet'
        y['hong'] += x['tt'] in HONG
    return sorted(t.values(), key=lambda y: (-y['tl'] - y['kn'], y['nguoi']))


def tien_trinh(ds, now, keo_dang=False):
    """Tiến trình xử lý trên máy chủ cho các tệp trong ds (một người hay cả ngày): đã nhận, đã vào mục lục, đã đặt tên, xong, còn lại, tốc độ
    (tệp/phút tính trên 15 phút gần nhất), dự kiến xong (None khi chưa đo được), lỗi. Chỉ số đo thật."""
    tl = [x for x in ds if x['k'] == 'tl']
    n = len(tl)
    ml = sum(1 for x in tl if x['buoc'] >= 2 or x['tt'] in ('cho_duyet', 'loi'))
    ten = sum(1 for x in tl if x['buoc'] >= 3)
    xong = [x for x in tl if x['tt'] in XONG]
    luc_xong = [x.get('ten_luc') or x.get('ml_luc') or x['luc'] for x in xong]
    gan = sum(1 for t in luc_xong if now - 900 <= t <= now + 60)
    toc = round(gan / 15.0, 1)
    con = n - len(xong)
    du_kien = int(now + con / toc * 60) if con and toc > 0 else None
    return {'nhan': n, 'ml': ml, 'ten': ten, 'xong': len(xong), 'con': con, 'toc': toc, 'du_kien': du_kien,
            'hong': sum(1 for x in tl if x['tt'] in HONG), 'keo': bool(keo_dang)}


def canh_bao(tong, free=None, tong_dia=None):
    """Cảnh báo: một người đẩy bất thường nhiều trong ngày; ổ đĩa máy chủ sắp đầy (free, tong_dia: byte; None thì không xét)."""
    ra = ['%s đẩy %d tệp trong ngày, nhiều bất thường. Xem có đúng việc được giao không.' % (y['nguoi'], y['tl']) for y in tong if y['tl'] > NHIEU_TEP]
    ra += ['%s đẩy %.1f GB trong ngày, nhiều bất thường.' % (y['nguoi'], y['co'] / 1024 ** 3) for y in tong if y['co'] > NHIEU_BYTE and y['tl'] <= NHIEU_TEP]
    if isinstance(free, (int, float)) and free >= 0 and (free < 5 * 1024 ** 3 or (tong_dia and free < tong_dia * 0.1)):
        ra.append('Ổ đĩa máy chủ còn %.1f GB trống. Tệp kéo về có thể không vào được nữa.' % (free / 1024 ** 3))
    return ra


def loc(ds, nguoi='', loai='', tt='', q=''):
    """Lọc theo người (tên trong bảng tổng), loại ('tl' tài liệu, 'kn' kỹ năng), trạng thái (mã TT, 'dang' đang xử lý, 'hong' lỗi/chặn),
    chữ trong tên (không cần dấu)."""
    q = tai_lieu.chuan(q or '').strip()
    ra = []
    for x in ds:
        if nguoi and (x['ban'] or CHUNG) != nguoi:
            continue
        if loai and x['k'] != loai:
            continue
        if tt == 'dang' and x['tt'] not in DANG or tt == 'hong' and x['tt'] not in HONG or tt and tt not in ('dang', 'hong') and x['tt'] != tt \
                and not (tt == 'trung' and x.get('trung')):
            continue
        if q and q not in tai_lieu.chuan(' '.join((x['ten'], x.get('ten_moi') or '', x['thu']))):
            continue
        ra.append(x)
    return ra


def trang(ds, so, co=MOI_TRANG):
    """Trang số `so` (đếm từ 1) của ds đã xếp mới nhất trước: (dòng, số trang, số trang đang xem)."""
    st = max(1, -(-len(ds) // co))
    so = min(max(1, int(so or 1)), st)
    return ds[(so - 1) * co: so * co], st, so


def _o_csv(v):
    """Ô chữ không mở thành công thức trong Excel: tên tệp do người dùng đặt có thể bắt đầu bằng = + - @."""
    return "'" + v if isinstance(v, str) and v[:1] in ('=', '+', '-', '@', '\t', '\r') else v


def csv_ngay(ds):
    """CSV của các dòng (mở được bằng Excel: có BOM, dấu phẩy)."""
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(['Giờ', 'Người', 'Loại', 'Tên', 'Thư mục', 'Dung lượng (byte)', 'Trạng thái', 'Lý do', 'Tên mới', 'Loại giấy tờ'])
    for x in ds:
        w.writerow([_o_csv(v) for v in (time.strftime('%H:%M:%S', time.localtime(x['luc'])), x['ban'] or CHUNG, 'Kỹ năng' if x['k'] == 'kn' else 'Tài liệu',
                    x['ten'] + ((' (%d kỹ năng)' % x['so']) if x['k'] == 'kn' else ''), x['thu'], x['co'], TT.get(x['tt'], x['tt']), x['ly'],
                    x.get('ten_moi', ''), x.get('loai', ''))])
    return '﻿' + f.getvalue()


NGAY_LAM = range(6)        # thứ Hai tới thứ Bảy (tm_wday 0..5)


def nhip_keo(now, lap, lap_ngoai, gio_lam):
    """B90: số giây giữa hai lượt kéo Drive ở thời điểm `now`: `lap` trong giờ làm (thứ Hai tới thứ Bảy, gio_lam), `lap_ngoai` ngoài giờ. 0: không kéo theo nhịp."""
    lt = time.localtime(now)
    trong = lt.tm_wday in NGAY_LAM and tuple(gio_lam[0]) <= (lt.tm_hour, lt.tm_min) < tuple(gio_lam[1])
    return lap if trong else lap_ngoai


def lan_keo_toi(now, lan, lap, gio, gio_lam, lap_ngoai=0, lui=0):
    """Lúc máy chủ kéo Drive lần kế (theo nhịp của phòng Tài Liệu Drive): kéo khi đã qua nhip_keo() + lui giây sau lần trước (lui: đang lùi vì Google
    báo quá tải), và lúc `gio` mỗi ngày nếu hôm đó chưa kéo. lan: lúc kéo lần trước (0: chưa kéo). gio, gio_lam: (giờ, phút) và ((giờ, phút), (giờ, phút)).
    Lượt kiểm chạy mỗi phút: cộng 60 giây."""
    def luc(ngay_lt, hm):
        return time.mktime((ngay_lt.tm_year, ngay_lt.tm_mon, ngay_lt.tm_mday, hm[0], hm[1], 0, 0, 0, -1))
    lt, mai = time.localtime(now), time.localtime(now + 86400)
    ung = [luc(mai, gio)]
    if not lan or ngay_cua(lan) != ngay_cua(now):        # phòng Drive kéo lúc `gio` khi hôm nay chưa kéo lần nào
        ung.append(max(now, luc(lt, gio)))
    if lap or lap_ngoai:
        a = lan or 0        # lưới từng phút tính từ lần trước: kết quả không trôi theo giây của now (theo-doi.json chỉ ghi khi đổi)
        t, het = a + -(-(now - a) // 60) * 60, min(ung)
        while t < het:      # điều kiện đạt muộn nhất sau max(lap, lap_ngoai) + lui giây
            n = nhip_keo(t, lap, lap_ngoai, gio_lam)
            if n and t - (lan or 0) >= n + lui:
                ung.append(t)
                break
            t += 60
    return int(min(ung) + 60)
