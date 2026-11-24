# -*- coding: utf-8 -*-
"""Phân tích nhiều tài liệu Google Drive cùng lúc (Hỏi tài liệu Drive, khi bật kho tri thức): hợp đồng còn thiếu thông tin, so sánh nhiều báo giá,
thay đổi giá và các thay đổi khác trong một khoảng thời gian, danh sách vấn đề cần quản lý chú ý.

Dựng trên kho tri thức có sẵn (thienkhu/tri_thuc.py), không thêm kiến trúc AI nào. Tài liệu, phiên bản, ngăn, trạng thái lấy từ sổ phiên bản theo
File ID. Quyền xét TRƯỚC khi đọc chữ (tri_thuc.ho_so_doc): tài liệu hay phiên bản người hỏi không được đọc thì máy không mở, không đếm, không nhắc tên.
Máy tự đọc chữ, tách các mục (số hợp đồng, bên bán, đơn giá...) theo luật cố định và lập kết quả; mỗi kết luận kèm mã bằng chứng [N1], [N2]... (File ID,
phiên bản n/tổng, giờ sửa, ngăn, và đúng dòng chữ làm căn cứ). Chỉ đọc chữ của hợp đồng, báo giá, báo cáo (LOAI_PT): bảng lương, giấy tờ nhân sự không
bao giờ vào phân tích. Claude (đầu não không công cụ, như khi hỏi một tài liệu) chỉ viết phần nhận xét từ bằng chứng và kết quả máy lập; máy kiểm từng
câu (tri_thuc.kiem), không đạt thì viết lại đúng một lần, vẫn không đạt thì không đưa chữ nào của Claude ra.

Kết quả luôn ghi ĐẦY ĐỦ hay CHƯA ĐẦY ĐỦ. Chưa đầy đủ khi còn tài liệu chưa xét (quá số tài liệu một đợt, không đọc được chữ, chữ bị cắt, bản chép
hỏng), hay dữ liệu Drive chưa mới tới lượt kéo gần nhất. "Thiếu" chỉ nghĩa là máy không tìm thấy mục đó trong chữ của phiên bản đã xét, không phải khẳng
định về bản giấy. Máy không tự kết luận bản nào đang có hiệu lực. Không đổi gì trên Drive hay trong kho.
"""
import datetime
import os
import re

from . import doi_chieu, phien_ban as pb, tai_lieu, tri_thuc as tri

TOI_DA_DOT = 30               # số tài liệu đọc chữ trong một đợt phân tích; còn lại sang đợt sau ("đợt 2"), kết quả ghi chưa đầy đủ
TOI_DA_DONG_MUC = 30          # số dòng trích của một phiên bản dài đưa vào bằng chứng cho Claude
TOI_DA_TOAN_VAN = 4000        # phiên bản có chữ ngắn hơn chừng này ký tự (và không quá 120 dòng) thì Claude được xem toàn văn
TOI_DA_SU_KIEN = 20           # số thay đổi ghi tên trong phần tổng hợp thay đổi (tổng số luôn ghi đủ)
NGUONG_CHENH = 10             # % chênh giữa giá cao nhất và thấp nhất của cùng mặt hàng ở các báo giá: thành vấn đề cần chú ý
CHO_LAU = 3                   # số ngày nằm ở ngăn Chờ duyệt thì thành vấn đề cần chú ý
LOAI_PT = ('Hợp đồng', 'Báo giá', 'Báo cáo')
# Các mục một hợp đồng mua bán phải có: (khoá, tên, nhãn đã bỏ dấu ('=' đầu: phải đúng cả nhãn, không thì nhãn bắt đầu bằng), cụm tìm trong câu không có nhãn)
HD_CAN = (
    ('so', 'Số hợp đồng', ('=so', '=so hop dong', '=so hd', '=hop dong so'), ()),
    ('ngay_ky', 'Ngày ký', ('ngay ky', 'ky ngay'), ('ky ngay', 'ngay ky')),
    ('ben_ban', 'Bên bán', ('ben ban', '=ben a'), ()),
    ('ben_mua', 'Bên mua', ('ben mua', '=ben b'), ()),
    ('gia', 'Giá hay giá trị hợp đồng', ('gia tri', 'tong gia tri', 'don gia', '=gia', 'gia mua', 'gia ban'), ()),
    ('khoi_luong', 'Khối lượng', ('khoi luong', 'so luong', 'trong luong'), ()),
    ('thanh_toan', 'Thanh toán', ('thanh toan', 'phuong thuc thanh toan', 'thoi han thanh toan', 'dieu khoan thanh toan'), ('thanh toan',)),
    ('giao_hang', 'Giao nhận hàng', ('giao hang', 'thoi han giao hang', 'dia diem giao hang', 'giao nhan'), ('giao hang', 'giao nhan')),
)
KIEU = ('hop_dong', 'bao_gia', 'thay_doi', 'van_de')
TEN_KIEU = {'hop_dong': 'hợp đồng còn thiếu thông tin', 'bao_gia': 'so sánh báo giá', 'thay_doi': 'thay đổi trong khoảng thời gian',
            'van_de': 'vấn đề cần chú ý'}
LY_DO = {'ngoai_dot': 'quá %d tài liệu một đợt' % TOI_DA_DOT, 'khong_co_chu': 'không đọc được chữ (bản scan chưa có lớp chữ, hay định dạng chưa đọc được)',
         'chu_bi_cat': 'chữ dài quá %d dòng, máy chỉ đọc phần đầu' % pb.TOI_DA_DONG, 'ban_hong': 'bản chép trên máy chủ hỏng hay mất (SHA-256 lệch sổ)',
         'doc_mot_phan': 'chỉ đọc một phần (PDF dài hơn số trang máy chủ đọc, hay chữ quá dài), chưa kết luận thiếu hay đủ'}

_NHAN = re.compile(r'^\s*(?:\d{1,2}\s*[.)]\s*)?([^:：]{1,80}?)\s*[:：]\s*(.*)$')
_TRONG = re.compile(r'^[\s.…_\-–—x×*/?]*$|\.{3,}|…|_{3,}|\(\s*(?:chưa|để trống|trống|bỏ trống)|\bchưa (?:điền|ghi|có|ký|xác định|thống nhất|rõ|chốt)'
                    r'|\btbd\b|\?\?|\[\s*\]', re.I)
_TIEN = re.compile(r'\d{1,3}(?:\.\d{3})+\s*(?:đ|đồng|vnđ|vnd)\b|\d{4,}\s*(?:đ|đồng|vnđ|vnd)\b', re.I)
_KHOI = re.compile(r'\d[\d.,]*\s*(?:kg|tấn|tan)\b', re.I)
_NGAY = re.compile(r'(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(\d{4})')
_SO_LIEU = re.compile(r'^\s*(?:\d{1,2}\s*[.)]\s*)?(?P<ten>[^\d:：][^:：]{0,60}?)\s*[:：]\s*(?P<so>\d{1,3}(?:\.\d{3})+|\d+)(?:,(?P<le>\d+))?\s*'
                      r'(?P<dv>(?:đ|đồng|vnđ|vnd)\s*/\s*(?:kg|tấn|tan|cái|chiếc|m3|m)\b|đồng\b|vnđ\b|vnd\b|đ\b|kg\b|tấn\b|tan\b|%)', re.I)


def _t(s):
    """Chữ đã bỏ dấu, chỉ còn chữ và số, có dấu cách hai đầu: để so cụm từ."""
    return ' %s ' % ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(s)))


def _ngay(t):
    return tri._ngay(t)


def _pt(cu, moi):
    """Phần trăm thay đổi do máy tính, viết kiểu Việt Nam: +3,2%."""
    return ('%+.1f%%' % ((moi - cu) * 100.0 / cu)).replace('.', ',') if cu else ''


# ---------- câu hỏi nào là câu phân tích nhiều tài liệu ----------
def kieu_hoi(hoi):
    """Các kiểu phân tích câu hỏi cần (trong KIEU), hay None khi không phải câu phân tích nhiều tài liệu (hỏi một tài liệu, hay liệt kê theo trạng thái)."""
    t = _t(hoi)
    k = []
    if re.search(r' (thieu|con trong|chua dien|chua ghi|du thong tin|day du thong tin) ', t) or re.search(r' ra soat (cac |nhung )?hop dong ', t):
        k.append('hop_dong')
    if ' bao gia ' in t and not re.search(r' (phien ban|ban truoc|ban cu|ban moi) ', t) and (
            re.search(r' so sanh (cac |nhieu |nhung |hai |ba )?bao gia ', t) or re.search(r' bao gia nao (cao|thap|re|dat|tot) ', t)
            or (re.search(r' (cac|nhieu|nhung) bao gia ', t) and re.search(r' (so sanh|cao nhat|thap nhat|re nhat|dat nhat|chenh) ', t))):
        k.append('bao_gia')
    if (re.search(r' (thay doi|bien dong|tang|giam|doi) gia ', t) or re.search(r' gia (thay doi|bien dong|tang|giam) ', t)
            or (' tong hop ' in t and ' thay doi ' in t) or re.search(r' (bao cao|tom tat) (cac |nhung )?thay doi ', t)):
        k.append('thay_doi')
    if re.search(r' van de ', t) or re.search(r' can (chu y|luu y|xu ly|quan tam) ', t) or ' phan tich ' in t or re.search(r' ra soat (tat ca|toan bo|cac|nhung) ', t):
        k = list(KIEU)
    return k or None


_BO = set(('phan tich so sanh thieu thong tin con trong chua dien ghi day du kiem tra ra soat van de can chu y luu xu ly quan tam nhat cao thap re '
           'dat tot chenh lech bien dong gia doi tang giam tung moi loai nhieu cung luc mat hang giua voi nhau khac muc dot hai ba hop dong bao cao '
           'tong hop thay doi tom tat ky ngay ben mua ban khoi luong thanh toan giao nhan so').split()) | tri._BO_LK


# ---------- đọc chữ: các mục của hợp đồng, giá của báo giá, các con số có nhãn ----------
def _khop_nhan(nhan, syn):
    return nhan == syn[1:] if syn.startswith('=') else (nhan == syn or nhan.startswith(syn + ' '))


def _nhan(dong):
    """[(chỉ số dòng, nhãn đã bỏ dấu, giá trị)] của các dòng dạng "nhãn: giá trị". Nhãn có phần trong ngoặc ("Bên A (Bên bán)") ghi thêm phần ngoài
    ngoặc và từng phần trong ngoặc, mỗi phần một nhãn cùng dòng, cùng giá trị."""
    ra = []
    for i, d in enumerate(dong):
        m = _NHAN.match(d)
        if m:
            gt = m.group(2).strip()
            nh = [m.group(1)]
            if '(' in m.group(1):
                nh += [re.sub(r'\([^)]*\)', ' ', m.group(1))] + re.findall(r'\(([^)]*)\)', m.group(1))
            for x in nh:
                k = ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(x)))
                if k and (i, k, gt) not in ra:
                    ra.append((i, k, gt))
    return ra


def _trong(gia_tri):
    return not gia_tri.strip() or bool(_TRONG.search(gia_tri))


def kiem_hop_dong(dong):
    """{khoá mục: (tình trạng, chỉ số dòng hay None)} cho các mục HD_CAN. Tình trạng: 'co' (có, kèm dòng), 'trong' (có nhãn mà còn để trống, kèm dòng),
    'khong_thay' (máy không tìm thấy trong chữ). Có ở một dòng là đủ, kể cả khi dòng nhãn khác còn trống."""
    nh = _nhan(dong)
    ra = {}
    for khoa, _ten, syn, cum in HD_CAN:
        co = trong = None
        for i, nhan, gt in nh:
            if any(_khop_nhan(nhan, s) for s in syn):
                bo = _trong(gt) or (khoa == 'ngay_ky' and not re.search(r'\d', gt))
                if not bo and co is None:
                    co = i
                elif bo and trong is None:
                    trong = i
        if co is None and khoa == 'gia':
            co = next((i for i, d in enumerate(dong) if _TIEN.search(d)), None)
        if co is None and khoa == 'gia':              # đơn giá trong bảng (cột "Đơn giá (đ/kg)" của hợp đồng Word, PDF)
            co = next((x['dong'] for b in doi_chieu.bang(dong) for x in doi_chieu.hang_cua(b) if x['gia'] is not None), None)
        if co is None and khoa == 'khoi_luong':
            co = next((i for i, d in enumerate(dong) if _KHOI.search(d)), None)
        if co is None and cum:
            for i, d in enumerate(dong):
                t = _t(d)
                if any(' %s ' % c in t for c in cum) and len(t.split()) >= 6 and not _TRONG.search(d) and (khoa != 'ngay_ky' or _NGAY.search(d)):
                    co = i
                    break
        ra[khoa] = ('co', co) if co is not None else ('trong', trong) if trong is not None else ('khong_thay', None)
    return ra


def _so(s, le=None):
    return float(s.replace('.', '')) + (float('0.' + le) if le else 0.0)


def so_lieu(dong):
    """{nhãn đã bỏ dấu: (chỉ số dòng, nhãn như tài liệu ghi, giá trị, chữ số như tài liệu ghi, đơn vị)} của các dòng "nhãn: số đơn vị"
    (tiền, đơn giá theo kg hay tấn, khối lượng, phần trăm). Nhãn lặp lại thì giữ dòng đầu."""
    ra = {}
    for i, d in enumerate(dong):
        m = _SO_LIEU.match(d)
        if not m:
            continue
        k = ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(m.group('ten'))))
        if k and k not in ra:
            dv = re.sub(r'\s+', '', m.group('dv').lower()).replace('tan', 'tấn').replace('đồng', 'đ').replace('vnđ', 'đ').replace('vnd', 'đ')
            ra[k] = (i, m.group('ten').strip(), _so(m.group('so'), m.group('le')), m.group('so') + ((',' + m.group('le')) if m.group('le') else ''), dv)
    for b in doi_chieu.bang(dong):                    # con số trong bảng (Excel, Word, PDF): mỗi ô đơn giá, khối lượng, thành tiền là một số có nhãn
        dv_gia = re.search(r'đ\s*/\s*(kg|tấn|tan|cái|chiếc|m3|m)\b', b['dau'][b['cot']['gia']], re.I) if 'gia' in b['cot'] else None
        for x in doi_chieu.hang_cua(b):
            if not x['ten']:
                continue
            don_vi = (dv_gia.group(1).lower().replace('tan', 'tấn') if dv_gia else (x['o'].get('dv') or '').strip().lower())
            for vai, nhan, dv in (('gia', 'Đơn giá', 'đ/' + don_vi if don_vi else 'đ'), ('kl', 'Khối lượng', 'kg'), ('tien', 'Thành tiền', 'đ')):
                o = (x['o'].get(vai) or '').strip()
                if x.get(vai) is None or not o or (vai == 'kl' and x['tinh']):
                    continue
                ten = '%s %s' % (nhan, x['ten'])
                k = ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(ten)))
                if k and k not in ra:
                    ra[k] = (x['dong'], ten, x[vai], o, dv)
    return ra


def doc_bao_gia(dong):
    """Các mục của một báo giá: {'hang': {mặt hàng đã bỏ dấu: (dòng, tên, giá, chữ số, đơn vị)} (chỉ đơn giá đ/kg, đ/tấn...), 'so', 'khach', 'ngay',
    'tong': (dòng, giá trị) hay None, 'hieu_luc': (dòng, lúc hết hiệu lực) hay None}."""
    sl = so_lieu(dong)
    ra = {'hang': {k: v for k, v in sl.items() if '/' in v[4] and not k.startswith('tong')}, 'so': None, 'khach': None, 'ngay': None, 'tong': None,
          'hieu_luc': None}
    for i, nhan, gt in _nhan(dong):
        if ra['so'] is None and (nhan in ('so', 'so bao gia') or nhan.startswith('so bao gia ')) and gt:
            ra['so'] = (i, gt)
        elif ra['khach'] is None and nhan.split()[:2] in (['kinh', 'gui'], ['khach', 'hang'], ['ben', 'ban'], ['nguoi', 'ban'], ['don', 'vi']) and gt:
            ra['khach'] = (i, gt)
        elif ra['ngay'] is None and nhan.startswith('ngay bao gia') and gt:
            ra['ngay'] = (i, gt)
        elif ra['hieu_luc'] is None and nhan.startswith('hieu luc'):
            ds = _NGAY.findall(gt)
            if ds:
                d, m, y = (int(x) for x in ds[-1])
                try:
                    ra['hieu_luc'] = (i, datetime.datetime(y, m, d, 23, 59).timestamp())
                except ValueError:
                    pass
    tong = [v for k, v in sl.items() if k.startswith('tong') and '/' not in v[4]]
    ra['tong'] = tong[0] if tong else None
    return ra


def khac_so_lieu(cu, moi):
    """Các con số có nhãn đã đổi giữa hai phiên bản: [(nhãn, dòng cũ, dòng mới, chữ số cũ, chữ số mới, đơn vị, % đổi do máy tính hay '')], và các
    nhãn có số chỉ ở một bên: thêm [(nhãn, dòng mới, chữ số, đơn vị)], bỏ [(nhãn, dòng cũ, chữ số, đơn vị)]."""
    return khac_sl(so_lieu(cu), so_lieu(moi))


def khac_sl(a, b):
    """Như khac_so_lieu, trên hai kết quả so_lieu đã có (chỉ mục tri thức lưu sẵn cho từng nội dung, không phải đọc lại chữ)."""
    doi = [(b[k][1], a[k][0], b[k][0], a[k][3], b[k][3], b[k][4], _pt(a[k][2], b[k][2]) if a[k][4] == b[k][4] else '')
           for k in b if k in a and (a[k][2], a[k][4]) != (b[k][2], b[k][4])]
    them = [(b[k][1], b[k][0], b[k][3], b[k][4]) for k in b if k not in a]
    bo = [(a[k][1], a[k][0], a[k][3], a[k][4]) for k in a if k not in b]
    return doi, them, bo


# ---------- sổ bằng chứng của một lần phân tích ----------
class _BangChung:
    """Mỗi phiên bản được dẫn một mã N1, N2... (cùng dạng mục bằng chứng của tri_thuc, để tri_thuc.kiem và tri_thuc.nguon dùng được). Mỗi mã giữ các
    dòng chữ đã dẫn và các dòng có số của phiên bản đó: chỉ những dòng này được đưa cho Claude."""

    def __init__(self, kho, nguoi):
        self.kho, self.nguoi, self.muc, self.theo, self.chu, self.duoc, self.mp = kho, nguoi, [], {}, {}, set(), {}

    def cho_doc(self, v):
        """Phiên bản này được đọc chữ: tài liệu thuộc LOAI_PT và người hỏi được đọc phiên bản này (gọi sau ho_so_doc / duoc_ban)."""
        self.duoc.add((v['fid'], v['n'], v['sha']))

    def doc(self, v):
        """Chữ của một phiên bản đã được cho_doc: [dòng], [] khi không có chữ, None khi bản chép hỏng hay mất."""
        k = (v['fid'], v['n'], v['sha'])
        assert k in self.duoc, 'đọc chữ một phiên bản chưa được cho phép'
        if k not in self.chu:
            self.chu[k], self.mp[k] = pb.doc_dong_kem(os.path.join(self.kho, v['tep'])) if pb.ban_dung(self.kho, v) else (None, '')
        return self.chu[k]

    def mot_phan(self, v):
        """'' hay câu "Chỉ đọc một phần: ..." của phiên bản đã doc()."""
        return self.mp.get((v['fid'], v['n'], v['sha']), '')

    def ma(self, row, v):
        k = (v['fid'], v['n'], v['sha'])
        if k in self.theo:
            return self.theo[k]
        o = v['o'][-1]
        tt = o['tt']
        if tt == 'da-duyet':
            tt = 'da-rut' if v.get('rut') else 'da-duyet' if v.get('duyet_luc') is not None else 'sua-sau-duyet'
        m = {'ma': 'N%d' % (len(self.muc) + 1), 'ten': tri._ten(o, v, row), 'fid': v['fid'], 'n': v['n'], 'tong': v['tong'], 'duong': v['tep'],
             'drive': tri._xem(o, row), 'trang_thai': tt, 'lich': [(x['tu'], x['tt'], tri._xem(x, row), tri._ten(x, v, row)) for x in v['o']],
             'luc': v['luc'], 'thay': v['thay'], 'sha': v['sha'], 'hien_tai': v['hien_tai'], 'mat': v.get('mat') or 0, 'rut': v.get('rut'),
             'duyet_luc': v.get('duyet_luc'), 'bi_sua': v.get('bi_sua'), 'khop': '', 'kieu_khop': '', 'duyet': [], 'tung_duyet': [],
             'dong': [], 'nguoi': self.nguoi, '_v': v, 'mot_phan': self.mot_phan(v)}
        self.muc.append(m)
        self.theo[k] = m['ma']
        return m['ma']

    def dan(self, row, v, i):
        """Mã của phiên bản và câu dẫn đúng dòng i của nó: ('N3', 'N3 dòng 5: “...”'); i None thì chỉ mã."""
        ma = self.ma(row, v)
        if i is None:
            return ma, '[%s]' % ma
        dong = self.doc(v) or []
        d = dong[i] if i < len(dong) else ''
        m = self.muc[int(ma[1:]) - 1]
        if d and d not in m['dong']:
            m['dong'].append(d)
        return ma, '[%s] dòng %d: “%s”' % (ma, i + 1, d[:160])

    def xong(self):
        """Chữ của mỗi mục cho Claude: phiên bản ngắn (TOI_DA_TOAN_VAN) thì toàn văn (toan_van True); dài thì các dòng đã dẫn và các dòng có số (tiền,
        đơn giá, khối lượng), tới TOI_DA_DONG_MUC dòng. Tài liệu chỉ có trong vấn đề theo trạng thái (bảng lương...) không có chữ nào."""
        for m in self.muc:
            v = m['_v']
            m['toan_van'] = False
            if (v['fid'], v['n'], v['sha']) not in self.duoc:
                continue
            chu = self.doc(v) or []
            if chu and len(chu) <= 120 and len('\n'.join(chu)) <= TOI_DA_TOAN_VAN:
                m['dong'], m['toan_van'] = list(chu), True
                continue
            for d in tri.dong_so(chu):
                if len(m['dong']) >= TOI_DA_DONG_MUC:
                    break
                if d not in m['dong']:
                    m['dong'].append(d)
        return [dict((k, x) for k, x in m.items() if k != '_v') for m in self.muc]


# ---------- phân tích ----------
def _hoat_dong(vs):
    return max([v['thay'] for v in vs] + [o['tu'] for v in vs for o in v['o']] + [vs[-1].get('mat') or 0])


def _ten_tt(tt):
    return tri.TEN_TT_LK.get(tt, tt).split(' (')[0]


def phan_tich(kho, db, hoi, nguoi=None, now=None, kieu=None):
    """Phân tích nhiều tài liệu Drive cho một câu hỏi. None khi câu hỏi không phải câu phân tích (kieu_hoi). Trả về {'kieu', 'chu': kết quả máy lập
    (có mã bằng chứng từng kết luận), 'tom': phần kết quả đưa cho Claude, 'muc': các mục bằng chứng (dạng tri_thuc), 'day_du': bool, 'ly_do': [lý do
    chưa đầy đủ], 'van_de': [{'muc': 'cao'|'vua', 'chu', 'ma': [mã]}], 'hop_dong', 'bao_gia', 'thay_doi', 'chua_xet', 'dot': (đợt, số đợt), 'xet', 'pham_vi'}."""
    kieu = kieu or kieu_hoi(hoi)
    if not kieu:
        return None
    now = now or datetime.datetime.now().timestamp()
    t = _t(hoi)
    m = re.search(r' dot (\d{1,3}) ', t)
    dot = max(1, int(m.group(1))) if m else 1
    loai_hoi = [ten for c, ten in tri._LOAI_HOI if ' %s ' % c in t and ten in LOAI_PT]
    tu, loi_tg = tri._khoang(t, now)
    if tu is None:
        tu, loi_tg = now - tri.GAN_DAY * 86400, '%d ngày qua, mặc định khi câu hỏi không nêu khoảng nào' % tri.GAN_DAY
    chu_loc = [w for w in t.split() if w not in _BO and not w.isdigit() and len(w) > 1]
    k = tri._Kho(kho, db)
    hs = tri.ho_so_doc(k, nguoi)                       # quyền xét trước: chỉ tài liệu, phiên bản người hỏi được đọc
    bc = _BangChung(kho, nguoi)

    def loai_cua(ma, row, doc):
        o = doc[-1]['o'][-1]
        ls = tri._loai_cua(row, o, '')
        if not ls:                                     # tên file không nói loại: máy xem tiêu đề (đầu chữ) của phiên bản người hỏi được đọc
            p = os.path.join(kho, doc[-1]['tep'])
            ls = tri._loai_cua(row, o, ' '.join(pb.doc_dong(p)[:3])) if pb.ban_dung(kho, doc[-1]) else set()
        return ls

    def khop_ten(row, doc):
        if not chu_loc:
            return True
        o = doc[-1]['o'][-1]
        tk = set(re.findall(r'[0-9a-z]+', tai_lieu.chuan(' '.join([o['drive'], o['kho']] + [v.get('ten') or '' for v in doc]))))
        if all(w in tk or any(x.startswith(w) for x in tk) for w in chu_loc):
            return True
        if not pb.ban_dung(kho, doc[-1]):
            return False
        tk |= set(re.findall(r'[0-9a-z]+', tai_lieu.chuan(' '.join(pb.doc_dong(os.path.join(kho, doc[-1]['tep']))))))
        return all(w in tk or any(x.startswith(w) for x in tk) for w in chu_loc)

    can = set()                                        # loại cần đọc chữ
    if 'hop_dong' in kieu:
        can.add('Hợp đồng')
    if 'bao_gia' in kieu:
        can.add('Báo giá')
    if 'thay_doi' in kieu or 'van_de' in kieu:
        can.update(loai_hoi or LOAI_PT)
    ung = []                                           # (hoạt động, File ID, dòng sổ, phiên bản đọc được, trạng thái, mọi phiên bản, loại)
    for ma, row, doc, tt, vs in hs:
        ls = loai_cua(ma, row, doc) & can
        if not ls or not khop_ten(row, doc):
            continue
        moi_trong_ky = any(v['thay'] >= tu and v['n'] > 1 for v in doc)
        if tt == 'mat' and not moi_trong_ky:
            continue
        if not (('Hợp đồng' in ls and 'hop_dong' in kieu) or ('Báo giá' in ls and 'bao_gia' in kieu) or 'van_de' in kieu
                or ('thay_doi' in kieu and moi_trong_ky)):
            continue
        ung.append((_hoat_dong(vs), ma, row, doc, tt, vs, ls))
    ung.sort(key=lambda x: -x[0])
    so_dot = max(1, (len(ung) + TOI_DA_DOT - 1) // TOI_DA_DOT)
    dot = min(dot, so_dot)
    xet, sau = ung[(dot - 1) * TOI_DA_DOT:dot * TOI_DA_DOT], len(ung) - min(len(ung), dot * TOI_DA_DOT)
    truoc_dot = (dot - 1) * TOI_DA_DOT
    chua, hop_dong, bao_gia, bao_cao, doi_gia, van_de = [], [], [], [], [], []

    def ghi_vd(muc, chu, ma):
        van_de.append({'muc': muc, 'chu': chu, 'ma': sorted(set(ma), key=lambda x: int(x[1:]))})

    khong_doc = 0
    for _hd, ma, row, doc, tt, vs, ls in xet:
        for w in doc:
            bc.cho_doc(w)
        v = doc[-1]
        dong = bc.doc(v)
        ten = tri._ten(v['o'][-1], v, row)
        if dong is None or not dong:
            chua.append((ten, bc.ma(row, v), 'ban_hong' if dong is None else 'khong_co_chu'))
            khong_doc += 1
            continue
        mp = bc.mot_phan(v)
        cat = len(dong) >= pb.TOI_DA_DONG or bool(mp)
        if cat:
            chua.append((ten, bc.ma(row, v), 'doc_mot_phan' if mp else 'chu_bi_cat'))
        hien = tt != 'mat'
        if hien and 'Hợp đồng' in ls and ('hop_dong' in kieu):
            kq = kiem_hop_dong(dong)
            co = [(x[1], bc.dan(row, v, kq[x[0]][1])[1]) for x in HD_CAN if kq[x[0]][0] == 'co']
            trong = [(x[1], bc.dan(row, v, kq[x[0]][1])[1]) for x in HD_CAN if kq[x[0]][0] == 'trong']
            khong = [x[1] for x in HD_CAN if kq[x[0]][0] == 'khong_thay']
            ma_v = bc.ma(row, v)
            hop_dong.append({'ten': ten, 'ma': ma_v, 'fid': ma, 'trang_thai': tt, 'co': co, 'trong': trong, 'khong_thay': khong, 'cat': cat, 'mot_phan': mp})
            if (trong or khong) and not cat:
                ghi_vd('cao', 'Hợp đồng %s [%s] (%s) còn thiếu %d/%d mục: %s.' % (
                    ten, ma_v, _ten_tt(tt), len(trong) + len(khong), len(HD_CAN),
                    '; '.join(['%s còn để trống (%s)' % (n, d) for n, d in trong] + ['không thấy %s trong chữ của tài liệu' % n for n in khong])),
                    [ma_v])
        if hien and 'Báo giá' in ls and ('bao_gia' in kieu or 'van_de' in kieu):
            bg = doc_bao_gia(dong)
            bao_gia.append({'ten': ten, 'ma': bc.ma(row, v), 'fid': ma, 'trang_thai': tt, 'row': row, 'v': v, 'bg': bg})
            if bg['hieu_luc'] and bg['hieu_luc'][1] < now:
                _m, d = bc.dan(row, v, bg['hieu_luc'][0])
                ghi_vd('vua', 'Báo giá %s đã hết hiệu lực (%s), đang ở ngăn %s.' % (ten, d, _ten_tt(tt)), [_m])
        if hien and 'Báo cáo' in ls and 'van_de' in kieu:
            sl = sorted(so_lieu(dong).values())[:4]
            bao_cao.append({'ten': ten, 'ma': bc.ma(row, v), 'trang_thai': tt, 'so': [bc.dan(row, v, x[0])[1] for x in sl]})
        # giá đổi giữa các phiên bản trong khoảng thời gian (mọi phiên bản người hỏi được đọc, liền nhau)
        if 'thay_doi' in kieu or 'van_de' in kieu:
            for a, b in zip(doc, doc[1:]):
                if b['thay'] < tu or b['n'] != a['n'] + 1:
                    continue
                da, db_ = bc.doc(a), bc.doc(b)
                if not da or not db_:
                    x = (ten, bc.ma(row, a if not da else b), 'ban_hong' if (da if not da else db_) is None else 'khong_co_chu')
                    if x not in chua:
                        chua.append(x)
                    continue
                doi, them, bo = khac_so_lieu(da, db_)
                if not (doi or them or bo):
                    continue
                ca, cb = bc.ma(row, a), bc.ma(row, b)
                for nhan, ia, ib, sa, sb, dv, p in doi:
                    bc.dan(row, a, ia)
                    bc.dan(row, b, ib)
                doi_gia.append({'ten': ten, 'fid': ma, 'cu': ca, 'moi': cb, 'luc': b['thay'], 'doi': doi, 'them': them, 'bo': bo, 'loai': sorted(ls)})
                for _x in them:
                    bc.dan(row, b, _x[1])
                for _x in bo:
                    bc.dan(row, a, _x[1])
                gia = [x for x in doi if '/' in x[5] or x[5] == 'đ']
                if gia and 'van_de' in kieu and ls & {'Báo giá', 'Hợp đồng'}:          # báo cáo: số liệu đổi ghi ở phần thay đổi, không phải "giá đổi"
                    ghi_vd('vua', '%s: giá đổi ở phiên bản %d/%d [%s] so với phiên bản %d/%d [%s], máy chủ nhận lúc %s: %s.' % (
                        ten, b['n'], b['tong'], cb, a['n'], a['tong'], ca, _ngay(b['thay']),
                        '; '.join('%s %s → %s %s%s' % (n, sa, sb, dv, (' (%s)' % p) if p else '') for n, _ia, _ib, sa, sb, dv, p in gia)), [ca, cb])
        # bản mới nhất khác bản đã duyệt (chỉ so với bản đã duyệt người hỏi được đọc; không kết luận bản nào có hiệu lực)
        if hien and ('van_de' in kieu or 'bao_gia' in kieu) and not k.la_duyet(row, ma):
            khop = []
            for w0 in doc:
                for kn in tri._khoa_nd(w0):
                    for ma2, w, r2 in k.duyet.get(kn, []):
                        if ma2 != ma and tri.duoc_ban(nguoi, r2, w, k.chu) and (not ma2 or pb.ban_dung(kho, w)) and r2:
                            khop.append((w0, ma2, w, r2))
            if khop and not any(w0['n'] == v['n'] for w0, _a, _b, _c in khop):
                w0, ma2, w, r2 = max(khop, key=lambda x: x[0]['n'])
                bc.cho_doc(w)                          # bản đã duyệt cùng nội dung một phiên bản của tài liệu này, người hỏi được đọc (duoc_ban)
                dw = bc.doc(w)
                if dw:
                    doi, _them, _bo = khac_so_lieu(dw, dong)
                    cd, cm = bc.ma(r2, w), bc.ma(row, v)
                    for _n, ia, ib, *_r in doi:
                        bc.dan(r2, w, ia)
                        bc.dan(row, v, ib)
                    ghi_vd('cao', '%s: phiên bản mới nhất %d/%d [%s] KHÁC bản đã duyệt [%s] (bản đã duyệt trùng nội dung phiên bản %d/%d của tài liệu này)%s. '
                           'Tài liệu không ghi bản nào đang có hiệu lực.' % (
                               ten, v['n'], v['tong'], cm, cd, w0['n'], w0['tong'],
                               (': ' + '; '.join('%s %s → %s %s' % (n, sa, sb, dv) for n, _ia, _ib, sa, sb, dv, _p in doi)) if doi else ''), [cd, cm])

    # so sánh báo giá: mỗi mặt hàng (cùng đơn vị) có ở từ hai báo giá
    so_sanh = []
    if 'bao_gia' in kieu or 'van_de' in kieu:
        hang = {}
        for b in bao_gia:
            for kh, (i, ten_h, gia, chu_so, dv) in b['bg']['hang'].items():
                hang.setdefault((kh, dv), []).append((gia, chu_so, b, i, ten_h))
        def nhom(b):
            g = b['bg']['so']
            return ('so', ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(g[1])))) if g else ('fid', b['fid'])

        for (kh, dv), ds in sorted(hang.items()):
            dai = {}                                   # mỗi báo giá (theo số báo giá) một dòng đại diện: bản sửa trên Drive muộn nhất
            for x in ds:
                g = nhom(x[2])
                if g not in dai or x[2]['v']['luc'] > dai[g][2]['v']['luc']:
                    dai[g] = x
            if len(dai) < 2:
                continue
            ds.sort(key=lambda x: -x[0])
            dong_ss = []
            for x in ds:
                gia, chu_so, b, i, _ten_h = x
                ma_b, _d = bc.dan(b['row'], b['v'], i)
                dong_ss.append((gia, chu_so, b, ma_b, i, any(x is y for y in dai.values())))
            dd = sorted(dai.values(), key=lambda x: -x[0])
            cao, thap = dd[0], dd[-1]
            ma_cao, ma_thap = bc.ma(cao[2]['row'], cao[2]['v']), bc.ma(thap[2]['row'], thap[2]['v'])
            chenh = _pt(thap[0], cao[0])
            so_sanh.append({'hang': ds[0][4], 'dv': dv, 'dong': dong_ss, 'chenh': chenh, 'cao': (cao[1], ma_cao, cao[2]['ten']),
                            'thap': (thap[1], ma_thap, thap[2]['ten']), 'so_bao_gia': len(dai)})
            if thap[0] and (cao[0] - thap[0]) * 100.0 / thap[0] >= NGUONG_CHENH:
                ghi_vd('vua', '%s (%s): giá chênh %s giữa %d báo giá, cao nhất %s [%s] (%s), thấp nhất %s [%s] (%s).' % (
                    ds[0][4], dv, chenh.lstrip('+'), len(dai), cao[1], ma_cao, cao[2]['ten'], thap[1], ma_thap, thap[2]['ten']), [ma_cao, ma_thap])

    # đối chiếu hồ sơ (thienkhu/doi_chieu.py): tài liệu cùng hợp đồng so với nhau. Mọi tài liệu còn trên Drive người hỏi được đọc, khớp tên,
    # trừ giấy tờ nhạy cảm (bảng lương, chấm công, hồ sơ nhân sự, giấy tờ pháp lý: tai_lieu.KIN_DRIVE) không bao giờ được đọc ở đây
    doi_chieu_xet = 0
    if 'van_de' in kieu:
        ds_dc = []
        for ma, row, doc, tt, vs in hs:
            if tt == 'mat' or (chu_loc and not khop_ten(row, doc)):
                continue
            o = doc[-1]['o'][-1]
            if (row.get('loai') or '') in tai_lieu.KIN_DRIVE or tri._loai_cua(row, o, '') & set(tai_lieu.KIN_DRIVE):
                continue
            v = doc[-1]
            bc.cho_doc(v)
            dong = bc.doc(v)
            if not dong:
                continue
            ls = loai_cua(ma, row, doc)
            ds_dc.append({'fid': ma, 'ten': tri._ten(o, v, row), 'loai': 'Hợp đồng' if 'Hợp đồng' in ls else 'Báo giá' if 'Báo giá' in ls else 'Khác',
                          'dc': doi_chieu.rut(dong), 'row': row, 'v': v})
        doi_chieu_xet = len(ds_dc)
        for x in doi_chieu.kiem(ds_dc):
            dan = [bc.dan(d['row'], d['v'], i) for d, i in x['nguon']]
            ghi_vd('cao' if x['nang'] == 'cao' else 'vua', '%s%s Căn cứ: %s.' % (
                x['chu'], '' if x['muc'] == 'xac_minh' else ' (Nghi vấn: máy suy luận, cần người kiểm.)', '; '.join(c for _m, c in dan)), [m for m, _c in dan])

    # vấn đề theo trạng thái (sổ phiên bản, không đọc chữ): mọi tài liệu người hỏi được đọc, khớp tên
    if 'van_de' in kieu:
        for ma, row, doc, tt, vs in hs:
            if chu_loc and not khop_ten(row, doc):
                continue
            v = doc[-1]
            ten = tri._ten(v['o'][-1], v, row)
            if tt == 'sua-sau-duyet':
                goc = next((x for x in reversed(doc) if x['duyet_luc'] is not None and not x['rut']), None)
                ma_v = bc.ma(row, v)
                ma_g = bc.ma(row, goc) if goc else ''
                ghi_vd('cao', '%s [%s]: bị sửa ngay trong ngăn đã duyệt lúc %s, chưa được xác nhận duyệt lại: KHÔNG phải bản đã duyệt%s.' % (
                    ten, ma_v, _ngay(v['thay']), ('; bản đã duyệt gần nhất là phiên bản %d/%d [%s]' % (goc['n'], goc['tong'], ma_g)) if goc else ''),
                    [ma_v] + ([ma_g] if ma_g else []))
            elif tt == 'cho-duyet':
                tu_khi = tri._tu_khi(vs, 'cho-duyet')
                if tu_khi and now - tu_khi >= CHO_LAU * 86400:
                    ma_v = bc.ma(row, v)
                    ghi_vd('vua', '%s [%s]: nằm ở ngăn Chờ duyệt từ %s (%d ngày), chưa được duyệt.' % (ten, ma_v, _ngay(tu_khi), int((now - tu_khi) // 86400)),
                           [ma_v])
            elif tt != 'mat' and tt != 'da-duyet':
                r = next((x['rut'] for x in reversed(vs) if x['rut']), None)
                if r and r[0] >= tu:
                    ma_v = bc.ma(row, v)
                    ghi_vd('vua', '%s [%s]: bản đã duyệt bị rút lúc %s (%s), hiện ở ngăn %s, không còn là bản đã duyệt.' % (
                        ten, ma_v, _ngay(r[0]), tri.LY_DO_RUT.get(r[1], r[1]), _ten_tt(tt)), [ma_v])

    # thay đổi trong khoảng thời gian (sổ phiên bản): mọi tài liệu người hỏi được đọc, theo loại câu hỏi nêu và theo tên
    su = []
    if 'thay_doi' in kieu:
        hs_tg = []
        for ma, row, doc, tt, vs in hs:
            if loai_hoi and not (loai_cua(ma, row, doc) & set(loai_hoi)):
                continue
            if chu_loc and not khop_ten(row, doc):
                continue
            hs_tg.append((ma, row, doc, tt, vs))
        su = tri.su_kien(hs_tg, tu)

    # đầy đủ hay chưa
    dl = tri.du_lieu(kho)
    ly = []
    if sau or truoc_dot:
        ly.append('đây là đợt %d/%d: %s' % (dot, so_dot, ('còn %d tài liệu ở các đợt sau, hỏi lại kèm "đợt %d"' % (sau, dot + 1)) if sau
                                            else 'các đợt trước đã xét %d tài liệu' % truoc_dot))
    for ly_do in ('khong_co_chu', 'chu_bi_cat', 'doc_mot_phan', 'ban_hong'):
        n = sum(1 for x in chua if x[2] == ly_do)
        if n:
            ly.append('%d tài liệu %s' % (n, LY_DO[ly_do]))
    if not dl['xong']:
        ly.append('chưa có lượt kéo Google Drive nào thành công trọn')
    elif dl['keo'] > dl['xong']:
        ly.append('lượt kéo Drive gần nhất (%s) không xong, thay đổi trên Drive sau %s có thể chưa có' % (_ngay(dl['keo']), _ngay(dl['xong'])))
    day_du = not ly
    van_de.sort(key=lambda x: x['muc'] != 'cao')
    doi_gia.sort(key=lambda x: -x['luc'])

    # ---------- viết kết quả ----------
    pham = ', '.join(sorted(can, key=LOAI_PT.index)) if can else ''
    dau = ['PHÂN TÍCH NHIỀU TÀI LIỆU GOOGLE DRIVE (máy lập thẳng từ sổ phiên bản; chỉ xét tài liệu bạn được đọc).',
           'Phân tích: %s. Loại tài liệu đọc chữ: %s.%s%s' % (', '.join(TEN_KIEU[x] for x in kieu if x in TEN_KIEU),
                                                         (pham or 'không có') + ((' (đối chiếu hồ sơ: %d tài liệu mọi loại, trừ giấy tờ nhạy cảm)' % doi_chieu_xet)
                                                                                 if 'van_de' in kieu else ''),
                                                         (' Khoảng thời gian: %s.' % loi_tg) if ('thay_doi' in kieu or 'van_de' in kieu) else '',
                                                         (' Lọc theo tên: "%s".' % ' '.join(chu_loc)) if chu_loc else ''),
           ('Kết quả: ĐẦY ĐỦ trong phạm vi bạn được đọc: đã xét %d/%d tài liệu.' % (len(xet), len(ung))) if day_du else
           ('Kết quả: CHƯA ĐẦY ĐỦ (%s). Đã đọc được %d/%d tài liệu trong phạm vi; kết luận bên dưới chỉ đúng cho phần đã xét.' % (
               '; '.join(ly), len(xet) - khong_doc, len(ung)))]
    if not ung:
        dau.append('Không có tài liệu nào trong phạm vi này mà bạn được đọc.')
    phan = []
    if 'van_de' in kieu:
        phan.append(['VẤN ĐỀ CẦN CHÚ Ý (%d): điểm cần quản lý kiểm tra, có bằng chứng; máy không kết luận sai phạm, không tự làm việc gì' % len(van_de)] + (['%d. [%s] %s' % (i + 1, 'Cao' if x['muc'] == 'cao' else 'Vừa', x['chu'])
                                                                for i, x in enumerate(van_de)] or ['Không thấy vấn đề nào theo các luật của máy.']))
    if 'hop_dong' in kieu or 'van_de' in kieu:
        p = ['HỢP ĐỒNG: KIỂM %d MỤC BẮT BUỘC (%d hợp đồng)' % (len(HD_CAN), len(hop_dong))]
        for h in hop_dong:
            thieu = ['%s còn để trống (%s)' % (n, d) for n, d in h['trong']] + ['không thấy %s' % n for n in h['khong_thay']]
            if h['cat']:
                p.append('- %s [%s] (%s): %s nên chưa kết luận thiếu hay đủ.' % (h['ten'], h['ma'], _ten_tt(h['trang_thai']),
                                                                             h['mot_phan'] or 'chữ dài quá, máy chỉ đọc phần đầu'))
            elif thieu:
                p.append('- %s [%s] (%s): thiếu %d/%d mục: %s. Có: %s.' % (h['ten'], h['ma'], _ten_tt(h['trang_thai']), len(thieu), len(HD_CAN), '; '.join(thieu),
                                                                     ', '.join(n for n, _d in h['co']) or 'không mục nào'))
            else:
                p.append('- %s [%s] (%s): đủ %d/%d mục.' % (h['ten'], h['ma'], _ten_tt(h['trang_thai']), len(HD_CAN), len(HD_CAN)))
        if len(p) == 1:
            p.append('Không có hợp đồng nào trong phạm vi.')
        phan.append(p)
    if 'bao_gia' in kieu or 'van_de' in kieu:
        p = ['SO SÁNH BÁO GIÁ (%d báo giá, %d mặt hàng có ở từ hai báo giá; mỗi số báo giá tính một lần theo bản sửa trên Drive muộn nhất, bản khác '
             'cùng số báo giá chỉ ghi để đối chiếu, không tính vào cao nhất, thấp nhất)' % (len(bao_gia), len(so_sanh))]
        for s in so_sanh:
            p.append('- %s (%s), %d báo giá: %s. Cao nhất %s [%s], thấp nhất %s [%s], chênh %s (máy tính).' % (
                s['hang'], s['dv'], s['so_bao_gia'], '; '.join('%s [%s] dòng %d (%s, %s%s)' % (cs, mb, i + 1, b['ten'], _ten_tt(b['trang_thai']),
                                                                                    '' if dai else ', bản khác của cùng số báo giá')
                                                              for _g, cs, b, mb, i, dai in s['dong']),
                s['cao'][0], s['cao'][1], s['thap'][0], s['thap'][1], s['chenh'].lstrip('+')))
        if not so_sanh:
            p.append('Không có mặt hàng nào có đơn giá ở từ hai báo giá trong phạm vi.' if bao_gia else 'Không có báo giá nào trong phạm vi.')
        for b in bao_gia:
            g = b['bg']
            if g['tong']:
                bc.dan(b['row'], b['v'], g['tong'][0])
            p.append('  %s [%s] (%s)%s%s%s.' % (b['ten'], b['ma'], _ten_tt(b['trang_thai']), (': số %s' % g['so'][1]) if g['so'] else '',
                                              (', khách %s' % g['khach'][1]) if g['khach'] else '', (', %s %s' % (g['tong'][1], g['tong'][3] + ' ' + g['tong'][4]))
                                              if g['tong'] else ''))
        phan.append(p)
    if 'van_de' in kieu and bao_cao:
        phan.append(['BÁO CÁO: SỐ LIỆU CHÍNH (%d báo cáo)' % len(bao_cao)] + ['- %s [%s] (%s): %s.' % (
            b['ten'], b['ma'], _ten_tt(b['trang_thai']), '; '.join(b['so']) or 'không thấy dòng nào dạng "nhãn: số"') for b in bao_cao])
    if 'thay_doi' in kieu or 'van_de' in kieu:
        p = ['THAY ĐỔI GIÁ VÀ SỐ LIỆU GIỮA CÁC PHIÊN BẢN (%s; %d lần)' % (loi_tg, len(doi_gia))]
        for d in doi_gia:
            ct = ['%s %s → %s %s%s' % (n, sa, sb, dv, (' (%s)' % pt) if pt else '') for n, _ia, _ib, sa, sb, dv, pt in d['doi']]
            ct += ['thêm %s %s %s' % (n, s, dv) for n, _i, s, dv in d['them']] + ['bỏ %s %s %s' % (n, s, dv) for n, _i, s, dv in d['bo']]
            p.append('- %s, %s: [%s] → [%s]: %s.' % (_ngay(d['luc']), d['ten'], d['cu'], d['moi'], '; '.join(ct)))
        if not doi_gia:
            p.append('Không có con số có nhãn nào đổi giữa các phiên bản trong khoảng này.')
        phan.append(p)
    if 'thay_doi' in kieu:
        dem = {}
        for e in su:
            nhom = ('mới' if 'thấy lần đầu' in e[5] else 'nội dung mới' if e[5].startswith('nội dung mới') else 'duyệt' if 'đặt vào ngăn đã duyệt' in e[5]
                    else 'rút' if 'kéo ra khỏi ngăn đã duyệt' in e[5] else 'mất' if 'không còn trên Drive' in e[5] else 'chuyển')
            dem[nhom] = dem.get(nhom, 0) + 1
        p = ['CÁC THAY ĐỔI MÁY CHỦ THẤY (%s): %d thay đổi ở %d tài liệu%s' % (
            loi_tg, len(su), len({e[1] for e in su}), (': ' + ', '.join('%d %s' % (n, x) for x, n in (
                ('tài liệu mới', dem.get('mới', 0)), ('phiên bản nội dung mới', dem.get('nội dung mới', 0)), ('lần chuyển ngăn hay đổi tên', dem.get('chuyển', 0)),
                ('lần đặt vào ngăn đã duyệt', dem.get('duyệt', 0)), ('lần rút khỏi ngăn đã duyệt', dem.get('rút', 0)), ('tài liệu không còn trên Drive', dem.get('mất', 0)))
                if n)) if su else '')]
        for luc, ma, row, v, o, viec, _tr in su[:TOI_DA_SU_KIEN]:
            p.append('- %s, %s [%s]: %s.' % (_ngay(luc), tri._ten(o, v, row), bc.ma(row, v), viec))
        if len(su) > TOI_DA_SU_KIEN:
            p.append('... và %d thay đổi khác (hỏi dạng danh sách để xem hết).' % (len(su) - TOI_DA_SU_KIEN))
        phan.append(p)
    if chua:
        phan.append(['CHƯA PHÂN TÍCH ĐƯỢC (%d)' % len(chua)] + ['- %s [%s]: %s.' % (ten, ma_c, LY_DO[ly_do]) for ten, ma_c, ly_do in chua])
    muc = bc.xong()
    nguon = tri.nguon(muc, [m['ma'] for m in muc])
    tom = '\n\n'.join('\n'.join(x) for x in [dau] + phan)
    chu = tom + ('\n\nBằng chứng (máy ghi):\n' + '\n'.join(nguon) if nguon else '') + '\n' + tri.chu_du_lieu(kho)
    return {'kieu': kieu, 'chu': chu, 'tom': tom, 'muc': muc, 'day_du': day_du, 'ly_do': ly, 'van_de': van_de, 'hop_dong': hop_dong,
            'bao_gia': [dict((k2, x) for k2, x in b.items() if k2 not in ('row', 'v')) for b in bao_gia], 'bao_cao': bao_cao, 'so_sanh': so_sanh, 'doi_gia': doi_gia,
            'su_kien': [(e[0], e[1], e[5]) for e in su], 'chua_xet': chua, 'dot': (dot, so_dot), 'xet': len(xet), 'pham_vi': len(ung), 'nguon': nguon}


# ---------- nhận xét của Claude: chỉ từ bằng chứng và kết quả máy lập, máy kiểm từng câu ----------
def chu_bang_chung(muc):
    """Bằng chứng viết cho Claude: mỗi mã một phiên bản, chỉ các dòng đã dẫn và các dòng có số."""
    ra = []
    for m in muc:
        ra.append('\n'.join(['[%s] %s' % (m['ma'], m['ten']),
                             'Phiên bản: %d/%d (%s), sửa trên Drive lúc %s' % (m['n'], m['tong'], 'bản đang có' if m['hien_tai'] else 'bản cũ', _ngay(m['luc'])),
                             ('Trạng thái hiện tại: %s' if m['hien_tai'] else 'Trạng thái lúc còn là bản mới nhất: %s') % tri.TEN_TT.get(m['trang_thai'], m['trang_thai'])]
                            + (['%s. Không kết luận tài liệu này thiếu thông tin dựa trên phần chưa đọc.' % m['mot_phan']] if m.get('mot_phan') else [])
                            + ['Chữ: toàn văn' if m.get('toan_van') else 'Chữ: chỉ các dòng máy trích, KHÔNG phải toàn văn' if m['dong'] else
                             'Chữ: máy không đưa (chỉ có tên và ngăn)'] + ['- ' + d for d in m['dong']]))
    return '\n\n'.join(ra)


def loi_nhan_xet(hoi, kq):
    return '\n'.join([
        'Bạn là trợ lý phân tích tài liệu của công ty, viết cho người quản lý. Chỉ dùng BẰNG CHỨNG và KẾT QUẢ MÁY LẬP bên dưới; không dùng hiểu biết riêng, '
        'không đoán.',
        'Nhiệm vụ: viết phần nhận xét ngắn, tối đa 6 câu: điều quan trọng nhất cần chú ý và vì sao. Được nêu điều máy chưa nêu nếu bằng chứng ghi rõ '
        '(ví dụ giá trị hợp đồng khác tổng giá trị của báo giá cùng khách, điều khoản hai tài liệu không khớp). Không chép lại cả danh sách máy đã lập.',
        'Luật:',
        '1. MỖI câu có số liệu, ngày, số hiệu, trạng thái hay khẳng định về tài liệu phải có mã bằng chứng trong ngoặc vuông ngay trong câu đó, ví dụ [N1]; '
        'con số nào thì dẫn đúng mã của phiên bản ghi con số đó.',
        '2. Không tự tính ra con số mới (không cộng, trừ, nhân, chia, không tính phần trăm): chỉ trích đúng con số bằng chứng ghi. Không suy ra điều bằng '
        'chứng không ghi. Chỉ nói một tài liệu không ghi điều gì khi bằng chứng của nó ghi "Chữ: toàn văn"; bằng chứng chỉ có dòng trích thì không kết luận '
        'về phần không có, điều còn thiếu lấy từ kết quả máy lập.',
        '3. "Đã duyệt" chỉ khi bằng chứng ghi Trạng thái: Đã duyệt; Đang làm, Chờ duyệt, Đã xong KHÔNG phải đã duyệt. Không tự kết luận bản nào đang có hiệu lực.',
        '4. KHÔNG viết thông tin nguồn: tên file, File ID, SHA-256, nơi lưu, lượt kéo, thời điểm cập nhật dữ liệu. Gọi tài liệu bằng mã và loại, '
        'ví dụ "báo giá [N3]", "hợp đồng [N5]". Máy tự ghi nguồn.',
        '5. Kết quả máy lập ghi CHƯA ĐẦY ĐỦ thì câu đầu nói nhận xét chỉ dựa trên phần đã xét. Kết quả máy lập theo luật cố định đã ghi trong đó (ví dụ so '
        'sánh báo giá tính mỗi số báo giá một lần): không bác bỏ, không sửa kết quả đó; chỉ nêu thêm điều máy chưa nêu.',
        '6. Mỗi điều nêu ra là điểm cần quản lý kiểm tra, kèm mã: không kết luận ai sai phạm, vi phạm, gian lận hay cố ý; không nói đã làm hay sẽ tự '
        'làm việc gì (duyệt, gửi, sửa, xoá, liên hệ). Máy và Claude chỉ đọc tài liệu.',
        '7. Trả lời tiếng Việt, chữ thường không markdown (không #, không **, không bảng, không gạch đầu dòng).',
        '', '=== BẰNG CHỨNG ===', chu_bang_chung(kq['muc']), '=== HẾT BẰNG CHỨNG ===', '',
        '=== KẾT QUẢ MÁY LẬP (máy đã kiểm, dẫn mã như bằng chứng) ===', kq['tom'], '=== HẾT KẾT QUẢ ===', '',
        'Câu hỏi của người quản lý: ' + ' '.join(str(hoi).split())[:500]])


# câu tự kết luận sai phạm, hay nói đã làm, sẽ tự làm một việc: nhận xét chỉ được nêu điểm cần kiểm tra
_KET_LUAN = re.compile(r'\b(?:sai phạm|vi phạm|gian lận|cố ý|cố tình|lừa đảo|trái phép|phạm luật|thủ phạm)\b'
                       r'|\b(?:em|tôi|máy|claude|hệ thống) (?:đã|sẽ) (?:tự )?(?:duyệt|gửi|sửa|xoá|xóa|chuyển|liên hệ|ký|báo|yêu cầu)', re.I)


def kiem_nhan_xet(tra, muc):
    """Bước kiểm của tri_thuc.kiem, thêm 'ket_luan': các câu tự kết luận sai phạm hay nói tự làm việc gì (không đạt)."""
    k = tri.kiem(tra, muc)
    kl = [' '.join(c.split())[:120] for c in tri._CAU.split(tra or '') if _KET_LUAN.search(c)]
    return dict(k, ket_luan=kl, hop_le=k['hop_le'] and not kl)


def _sua(tra, k):
    s = tri.chu_sua(tra, k)
    if k.get('ket_luan'):
        s += ('\nCâu tự kết luận sai phạm hay nói tự làm việc gì (chỉ được nêu điểm cần kiểm tra, kèm mã): '
              + ' | '.join('"%s"' % x for x in k['ket_luan']))
    return s


def nhan_xet(hoi, kq, nghi):
    """Claude viết nhận xét từ bằng chứng và kết quả máy lập; nghi(lời) -> (câu trả lời, lỗi) là đầu não không công cụ. Máy kiểm từng câu (tri_thuc.kiem);
    và câu tự kết luận sai phạm hay nói tự làm việc gì (kiem_nhan_xet); không đạt thì viết lại đúng một lần kèm lời báo chỗ sai; vẫn không đạt thì
    xac_minh False và không được đưa chữ nào ra. None khi không có bằng chứng."""
    if not kq or not kq['muc']:
        return None
    loi = loi_nhan_xet(hoi, kq)
    tra, l = nghi(loi)
    tra, lan = (tra or '').strip(), 1
    k = kiem_nhan_xet(tra, kq['muc'])
    if tra and not k['hop_le']:
        tra2, l2 = nghi(loi + '\n' + _sua(tra, k))
        tra2, lan = (tra2 or '').strip(), 2
        if tra2:
            tra, l, k = tra2, l2, kiem_nhan_xet(tra2, kq['muc'])
    return {'tra_loi': tra, 'loi': l, 'kiem': k, 'xac_minh': bool(tra) and k['hop_le'], 'lan': lan}


def tra_loi(hoi, kq, nx):
    """Câu trả lời cuối: dòng đầy đủ hay chưa, nhận xét của Claude (chỉ khi đạt bước kiểm), rồi kết quả máy lập, bằng chứng, thời điểm dữ liệu."""
    dong = kq['chu'].split('\n')
    dau, than = dong[:3], dong[3:]
    if nx is None:
        giua = []
    elif nx['xac_minh']:
        giua = ['', 'NHẬN XÉT CỦA CLAUDE (đã qua bước kiểm của máy):', nx['tra_loi'][:2000]]
    elif not nx['lan'] or not nx['tra_loi']:
        giua = ['', 'Chưa có nhận xét của Claude (%s); kết quả bên dưới do máy lập.' % (nx.get('loi') or 'Claude không trả lời')]
    else:
        giua = ['', 'Nhận xét của Claude không đạt bước kiểm của máy sau %d lần nên máy không đưa ra; kết quả bên dưới do máy lập.' % nx['lan']]
    return '\n'.join(dau + giua + than)
