# -*- coding: utf-8 -*-
"""Kho tri thức: trả lời câu hỏi về tài liệu của công ty bằng bằng chứng, có dẫn nguồn đúng tài liệu và đúng phiên bản.

Không huấn luyện gì, không đổi trọng số mô hình nào. Chỉ mục là sổ mục lục sẵn có (thienkhu/tai_lieu.py). Phiên bản là sổ phiên bản theo
mã File ID của Drive (thienkhu/phien_ban.py, phòng Tài Liệu Drive ghi sau mỗi lượt kéo): mỗi phiên bản có SHA-256, giờ sửa trên Drive, lúc máy chủ
nhận, bản chép riêng, và các ngăn nó từng nằm. Trạng thái theo ngăn: 01_LamViec_NhanSu\\<bàn>\\1_DangLam | 2_ChoDuyet | 3_DaXong (Đã xong chưa
phải đã duyệt), và 02_BaoCao_DaDuyet (chỉ ở đây mới là đã duyệt). Bản trong ngăn đã duyệt trùng nội dung (cùng SHA-256, hay cùng chữ bên trong)
với một phiên bản của file làm việc thì ghi rõ là trùng phiên bản đó. Đã duyệt là lúc người duyệt ĐẶT file vào ngăn đã duyệt (chép hay kéo vào); file bị sửa
ngay trong ngăn đó thì bản sửa là "Đã bị sửa sau khi duyệt", không phải bản đã duyệt, còn bản đã duyệt trước đó vẫn là bản đã duyệt gần nhất.
Bản đã duyệt bị rút (xoá, kéo ra khỏi ngăn) thì ghi rõ lúc rút và không còn tính là đã duyệt; file không còn trên Drive thì không còn là bản đang dùng.
Máy không tự suy ra bản nào đang có hiệu lực.

Sổ mục lục quét lại mỗi phút (và ngay sau mỗi lượt kéo Drive), nên chỉ dùng để tìm: dòng sổ của chỗ cũ (file vừa đổi tên, chuyển, bị rút) vẫn về
đúng File ID, và bản mới nhất, chỗ, trạng thái luôn lấy từ sổ phiên bản. Bằng chứng chỉ đúng tới lượt kéo Drive THÀNH CÔNG gần nhất (du_lieu,
chu_du_lieu): lượt kéo hỏng, hay kéo về mà chưa liệt kê, chưa ghi được sổ phiên bản, không bao giờ được tính là đã cập nhật.

Nguồn duy nhất là Google Drive công ty (khu 'drive' của sổ mục lục): file đồng bộ từ máy nhân sự qua Bàn Việc, thư mục Chung, lưu trữ trên Host
không vào kho tri thức. Câu hỏi tổng hợp nhiều tài liệu (liệt kê, hợp đồng nào đang chờ duyệt, thay đổi gần đây...) không đi qua lời tìm: máy lập
danh sách thẳng từ sổ phiên bản, xét mọi tài liệu (liet_ke). Không có bằng chứng thì trả lời chưa đủ dữ liệu (CHUA_DU), không đoán.

Một câu hỏi đi như sau: tìm tài liệu trong sổ mục lục → chỉ giữ tài liệu người hỏi được đọc ở chỗ hiện tại, và trong đó chỉ giữ phiên bản từng nằm
ở một chỗ người hỏi được đọc (tai_lieu.quyen) → bằng chứng đánh số [N1], [N2]... (File ID, phiên bản n/tổng, thời điểm, ngăn, SHA-256, chữ,
dòng có số, chỗ khác với phiên bản liền trước) → đầu não không công cụ, không đọc kho, chỉ trả lời từ bằng chứng → máy kiểm từng câu: câu có số,
ngày hay trạng thái phải có mã dẫn; mã có thật; mỗi con số có trong chính bằng chứng được dẫn ở câu đó → máy ghi nguồn theo mã đã dẫn.
Tài liệu hay phiên bản người hỏi không được đọc không bao giờ vào lời đưa cho đầu não. Không đổi gì trên Drive hay trong kho.
"""
import datetime
import difflib
import os
import re

from . import drive_nhac, ghi_an_toan as gat, phien_ban as pb, tai_lieu
from .phien_ban import doc_dong, doc_dong_kem, sha256, trang_thai  # noqa: F401  (dùng ở kiểm thử và công cụ diễn tập qua tri_thuc)

TOI_DA_CHU = 3500             # số ký tự chữ của một phiên bản đưa cho đầu não
TOI_DA_KHAC = 40              # số dòng khác nhau giữa hai phiên bản
TOI_DA_HO_SO = 4              # số tài liệu trong một lần hỏi
TOI_DA_BAN = 6                # số phiên bản gần nhất của một tài liệu đưa cho đầu não
TEN_TT = {'dang-lam': 'Đang làm', 'cho-duyet': 'Chờ duyệt', 'da-xong': 'Đã xong (chưa phải đã duyệt)', 'da-duyet': 'Đã duyệt',
          'ngoai-ngan': 'Nằm ngoài ba ngăn', '': 'Không thuộc ngăn nào trên Drive', 'da-rut': 'Đã bị rút khỏi ngăn đã duyệt (không còn là bản đã duyệt)',
          'sua-sau-duyet': 'Đã bị sửa sau khi duyệt, chưa được xác nhận duyệt lại (KHÔNG phải bản đã duyệt)'}
LY_DO_RUT = {'chuyen': 'bị chuyển ra khỏi ngăn đã duyệt', 'xoa': 'không còn trên Drive (bị xoá hay chuyển ra khỏi các thư mục đã chọn)'}
_SO = re.compile(r'\d[\d.,]*\s*(?:đ\b|đồng|vnđ|vnd|/kg|kg\b|tấn|%)|tổng|thành tiền|đơn giá', re.I)
_TRANG_THAI = re.compile(r'duyệt|đang làm|đã xong|mới nhất|hiệu lực', re.I)
_PHU_DINH = re.compile(r'\b(?:không|chưa)\b', re.I)      # câu nói tài liệu không ghi, hay chưa phải đã duyệt: không khẳng định trạng thái nào
_CAU = re.compile(r'(?<=[.!?])\s+|\n+')
# cụm hỏi (đã bỏ dấu) không phải tên tài liệu: bỏ trước khi tìm trong sổ
CUM_HOI = ('bao nhieu', 'hien la', 'hien nay', 'hien gio', 'hien co', 'ban truoc', 'lan truoc', 'truoc day', 'so sanh', 'tong hop', 'gan day', 'con thieu', 'thong tin',
           'moi nhat', 'gan nhat', 'thay doi', 'noi dung', 'duoc duyet', 'da duyet', 'thoi diem', 'phien ban', 'o dau', 'la gi',
           'nhu the nao', 'bang chung', 'nguon thong tin', 'nguon', 'ban cu', 'ban moi', 'ban nao', 'khac gi', 'so voi', 'hien tai', 'truoc do', 'cu',
           'nao', 'nhung', 'la', 'gi', 'co', 'khong', 'cua', 've', 'tai lieu', 'tung', 'chua', 'duyet', 'duoc', 'da', 'ban', 'va', 'giua', 'hieu luc')


def _ngay(t):
    return datetime.datetime.fromtimestamp(t).strftime('%d/%m/%Y %H:%M') if t else ''


def dong_so(dong):
    """Các dòng có số tiền, đơn giá, khối lượng hay tổng."""
    return [d for d in dong if _SO.search(d)]


def khac_nhau(cu, moi):
    """Các dòng khác nhau giữa hai phiên bản: [('-', dòng bản cũ), ('+', dòng bản mới)]."""
    ra = []
    for d in difflib.unified_diff(cu, moi, lineterm='', n=0):
        if d.startswith(('---', '+++', '@@')):
            continue
        ra.append((d[0], d[1:].strip()))
    return ra[:TOI_DA_KHAC]


def cau_tim(hoi):
    """Câu hỏi bỏ các cụm chỉ để hỏi (mới nhất, bao nhiêu, thay đổi...), còn lại tên tài liệu, tên khách, số hiệu để tìm trong sổ."""
    t = ' %s ' % ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(hoi)))
    for c in CUM_HOI:
        t = t.replace(' %s ' % c, ' ')
        t = t.replace(' %s ' % c, ' ')
    return ' '.join(t.split())


def duoc_doc(nguoi, d):
    """Người hỏi được đọc tài liệu này không. nguoi None: người điều hành (đọc mọi thứ). Bàn: chỉ khi sổ mục lục cho lấy thẳng."""
    return not tai_lieu.la_nhap(d) and (nguoi is None or tai_lieu.quyen(nguoi, d) == 'thang')


def _gia(rel, row, chu):
    """Dòng sổ cho một chỗ file từng nằm, để xét quyền theo đúng chỗ đó. Mục (loại) và cách người điều hành xếp tay theo dòng sổ hiện tại của file."""
    return {'duong': rel, 'ten': os.path.basename(rel), 'thu_muc': os.path.dirname(rel), 'khu': 'drive', 'chu': chu(rel),
            'loai': row.get('loai') or tai_lieu.drive_loai(rel), 'sua': row.get('sua') or 0, 'nhan': row.get('nhan') or ''}


def duoc_ban(nguoi, row, v, chu):
    """Người hỏi được đọc phiên bản v không: được đọc file ở chỗ hiện tại (dòng sổ row), và phiên bản đó từng nằm ở một chỗ người hỏi được đọc.
    Bản nháp chỉ từng nằm trong ngăn của một bàn thì bàn khác không thấy, kể cả khi sau đó file được kéo sang thư mục chung."""
    if nguoi is None:
        return True
    if not row or not duoc_doc(nguoi, row):
        return False
    return any(duoc_doc(nguoi, row if os.path.normcase(o['kho']) == os.path.normcase(row['duong']) else _gia(o['kho'], row, chu)) for o in v['o'])


def _dong_drive(db):
    """Mọi tài liệu Drive trong sổ mục lục."""
    c = tai_lieu.mo(db)
    try:
        return [tai_lieu._dong(r) for r in c.execute('SELECT ' + tai_lieu.COT + " FROM tl WHERE khu='drive'").fetchall()]
    finally:
        c.close()


def _drive_cua(rel):
    """Đường dẫn "<thư mục ở kho>/<đường dẫn>" của một file trong Luu-tru\\_Drive, hay '' khi file không nằm ở đó."""
    phan = os.path.normpath(rel).split(os.sep)
    return '/'.join(phan[2:]) if len(phan) > 2 and phan[0].lower() == tai_lieu.LUU_TRU.lower() and phan[1] == tai_lieu.DRIVE_GOC else ''


def _vao_duyet(bs, i):
    """Lúc phiên bản thứ i (bs: mọi phiên bản, cũ trước) được ĐẶT vào ngăn đã duyệt: người duyệt chép hay kéo file vào ngăn đó với đúng nội dung này.
    None khi phiên bản này chưa từng nằm ở ngăn đã duyệt, hay chỉ có do file bị sửa ngay trong ngăn đã duyệt (bản trước nó đã nằm sẵn ở đó):
    sửa trong ngăn đã duyệt không phải duyệt mới."""
    o = bs[i]['o']
    truoc = bs[i - 1]['o'][-1]['tt'] if i > 0 else ''
    for j, x in enumerate(o):
        if x['tt'] == 'da-duyet' and (o[j - 1]['tt'] if j else truoc) != 'da-duyet':
            return x['tu']
    return None


def _rut(t, bs, i):
    """Phiên bản thứ i đã được duyệt (đặt vào ngăn đã duyệt) mà nay không còn là bản đã duyệt: (lúc, lý do); chưa từng được duyệt, hay vẫn là bản
    đã duyệt: None. Lý do: 'chuyen' (file bị kéo ra khỏi ngăn đã duyệt), 'xoa' (không còn trên Drive). File bị sửa ngay trong ngăn đã duyệt thì
    bản đã duyệt KHÔNG bị rút: nó vẫn là bản đã duyệt gần nhất, còn bản sửa là "sửa sau khi duyệt" (xem _bi_sua)."""
    if _vao_duyet(bs, i) is None:
        return None
    o = bs[i]['o']
    k = max(j for j, x in enumerate(o) if x['tt'] == 'da-duyet')
    if k < len(o) - 1:
        return o[k + 1]['tu'], 'chuyen'
    for w in bs[i + 1:]:                      # file vẫn ở ngăn đã duyệt khi bị sửa, rồi sau đó mới bị kéo ra
        x = next((x for x in w['o'] if x['tt'] != 'da-duyet'), None)
        if x:
            return x['tu'], 'chuyen'
    if t.get('mat'):
        return t['mat'], 'xoa'
    return None


def _bi_sua(bs, i):
    """Phiên bản thứ i đã được duyệt, rồi file bị sửa ngay trong ngăn đã duyệt: (lúc máy chủ nhận bản sửa, số thứ tự bản sửa); không thì None."""
    if _vao_duyet(bs, i) is None or i >= len(bs) - 1:
        return None
    w = bs[i + 1]
    return (w['thay'], w['n']) if w['o'][0]['tt'] == 'da-duyet' and _vao_duyet(bs, i + 1) is None else None


def _ban_so(so, ma):
    """Các phiên bản của một File ID trong sổ phiên bản, cũ trước."""
    t = so['tep'][ma]
    bs = t['ban']
    return [dict(v, fid=ma, tong=len(bs), hien_tai=(i == len(bs) - 1 and not t.get('mat')), mat=t.get('mat') or 0, rut=_rut(t, bs, i),
                 duyet_luc=_vao_duyet(bs, i), bi_sua=_bi_sua(bs, i)) for i, v in enumerate(bs)]


def _ban_mot(kho, d):
    """File chưa có trong sổ phiên bản (không phải file Drive, hay chưa có lượt kéo nào ghi): chỉ bản đang có, không có File ID.
    File không còn ở đó (sổ mục lục chưa kịp quét lại) thì không có phiên bản nào."""
    p = os.path.join(kho, d['duong'])
    try:
        luc, sha = os.path.getmtime(p), sha256(p)
    except OSError:
        return []
    dr = _drive_cua(d['duong']) if d['khu'] == 'drive' else ''
    tt = trang_thai(dr) if dr else ''
    return [{'fid': '', 'n': 1, 'tong': 1, 'sha': sha, 'sha_chu': pb.sha_chu(p), 'luc': luc, 'thay': 0, 'tep': d['duong'], 'ten': d['ten'],
             'o': [{'tu': 0, 'drive': dr, 'kho': d['duong'], 'tt': tt}], 'hien_tai': True, 'mat': 0, 'rut': None,
             'duyet_luc': luc if tt == 'da-duyet' else None, 'bi_sua': None}]


def _khoa_nd(v):
    """Khoá nội dung của một phiên bản: SHA-256 của file, và SHA-256 của chữ bên trong khi có chữ."""
    return [('sha', v['sha'])] + ([('chu', v['sha_chu'])] if v.get('sha_chu') else [])


def _xem(o, d):
    if o['drive']:
        thu = o['drive'].split('/')[:-1]
        return 'Drive: ' + '/'.join(thu) if thu else 'Drive'
    return tai_lieu.thu_muc_xem(d)


class _Kho:
    """Những gì một lần hỏi cần: sổ phiên bản, sổ mục lục Drive, chỉ mục nội dung các bản đã duyệt (đang còn, và đã bị rút)."""

    def __init__(self, kho, db):
        self.kho, self.so = kho, pb.doc(kho)
        self.idx, self.cu = pb.theo_kho(self.so), pb.moi_cho(self.so)
        self.dong = _dong_drive(db)
        self.theo_duong = {os.path.normcase(d['duong']): d for d in self.dong}
        self.chu = tai_lieu.chu_drive(kho)
        self.duyet, self.da_rut = {}, {}    # khoá nội dung -> [(File ID hay '', phiên bản, dòng sổ)]: bản đang là bản đã duyệt / bản đã duyệt đã bị rút
        for ma in self.so['tep']:
            for v in _ban_so(self.so, ma):
                if v['duyet_luc'] is not None:      # chỉ phiên bản được đặt vào ngăn đã duyệt; bản sửa ngay trong ngăn đó không phải bản đã duyệt
                    for k in _khoa_nd(v):
                        (self.da_rut if v['rut'] else self.duyet).setdefault(k, []).append((ma, v, self.dong_cua(ma)))
        for d in self.dong:
            if not self.ma_cua(d) and trang_thai(d['duong']) == 'da-duyet':
                for v in _ban_mot(kho, d):
                    for k in _khoa_nd(v):
                        self.duyet.setdefault(k, []).append(('', v, d))

    def dong_cua(self, ma):
        t = self.so['tep'][ma]
        return self.theo_duong.get(os.path.normcase(t['ban'][-1]['o'][-1]['kho'])) if t['ban'] and not t.get('mat') else None

    def ma_cua(self, d):
        """File ID của một dòng sổ: theo chỗ hiện tại, rồi theo mọi chỗ file từng nằm (dòng sổ của chỗ cũ khi sổ chưa kịp quét lại)."""
        if d['khu'] != 'drive':
            return ''
        k = os.path.normcase(d['duong'])
        return self.idx.get(k) or self.cu.get(k, '')

    def dong_hien(self, d, ma):
        """Dòng sổ ở chỗ hiện tại của file: dòng sổ mới nếu đã quét; chưa quét thì dựng theo chỗ hiện tại (giữ mục và cách xếp tay của dòng cũ);
        file đã không còn trên Drive thì giữ dòng cũ."""
        if not ma:
            return d
        t = self.so['tep'][ma]
        if t.get('mat') or not t['ban']:
            return d
        rel = t['ban'][-1]['o'][-1]['kho']
        return self.dong_cua(ma) or dict(_gia(rel, d, self.chu), khu='drive')

    def la_duyet(self, d, ma):
        """Tài liệu này là bản trong ngăn đã duyệt (đang còn hay đã bị rút) chứ không phải file làm việc: theo chỗ gần nhất trong sổ phiên bản."""
        if ma:
            bs = self.so['tep'][ma]['ban']
            return bool(bs) and bs[-1]['o'][-1]['tt'] == 'da-duyet'
        return d['khu'] == 'drive' and trang_thai(d['duong']) == 'da-duyet'

    def ban(self, d, ma):
        """Các phiên bản của một tài liệu, tối đa TOI_DA_BAN bản gần nhất; bản chép hỏng hay mất (SHA-256 lệch sổ) thì bỏ."""
        bs = _ban_so(self.so, ma) if ma else _ban_mot(self.kho, d)
        return [v for v in bs if not ma or pb.ban_dung(self.kho, v)][-TOI_DA_BAN:]

    def file_lam(self, b, ma_b, nguoi):
        """File làm việc mà bản đã duyệt b được chép từ đó: một file khác có phiên bản trùng nội dung với b và từng nằm ngoài ngăn đã duyệt.
        Người hỏi phải được đọc file làm việc đó; không có thì None. Chỉ nối theo nội dung, không bao giờ theo tên đối tác."""
        khoa = {k for v in self.ban(b, ma_b) for k in _khoa_nd(v)}
        for ma, t in self.so['tep'].items():
            if ma == ma_b or t.get('mat'):
                continue
            if any(k in khoa for v in t['ban'] if any(o['tt'] != 'da-duyet' for o in v['o']) for k in _khoa_nd(v)):
                row = self.dong_hien({'duong': '', 'khu': 'drive', 'loai': '', 'sua': 0}, ma)
                if row and row.get('duong') and not self.la_duyet(row, ma) and duoc_doc(nguoi, row):
                    return row, ma
        return None


def _ten(o, v, d):
    """Tên file trên Drive ở một chỗ phiên bản từng nằm (file đổi tên thì mỗi chỗ một tên)."""
    return o['drive'].split('/')[-1] if o['drive'] else (v.get('ten') or d['ten'])


def _muc(kho, i, d, v, truoc, nguoi):
    dong, mp = doc_dong_kem(os.path.join(kho, v['tep']))
    o = v['o'][-1]
    tt = o['tt']
    if tt == 'da-duyet':                      # còn nằm ở ngăn đã duyệt: đã bị rút (bị xoá, bị kéo ra), là bản đã duyệt, hay chỉ là bản sửa sau khi duyệt
        tt = 'da-rut' if v.get('rut') else 'da-duyet' if v.get('duyet_luc') is not None else 'sua-sau-duyet'
    return {'ma': 'N%d' % i, 'ten': _ten(o, v, d), 'fid': v['fid'], 'n': v['n'], 'tong': v['tong'], 'duong': v['tep'], 'drive': _xem(o, d),
            'trang_thai': tt, 'lich': [(x['tu'], x['tt'], _xem(x, d), _ten(x, v, d)) for x in v['o']], 'luc': v['luc'], 'thay': v['thay'], 'sha': v['sha'],
            'hien_tai': v['hien_tai'], 'mat': v.get('mat') or 0, 'rut': v.get('rut'), 'duyet_luc': v.get('duyet_luc'), 'bi_sua': v.get('bi_sua'),
            'khop': '', 'kieu_khop': '', 'duyet': [], 'tung_duyet': [],
            'dong': dong, 'so': dong_so(dong), 'khac': khac_nhau(truoc['dong'], dong) if truoc else [], 'cua': truoc['ma'] if truoc else '', 'nguoi': nguoi,
            'mot_phan': mp}


def bang_chung(kho, db, hoi, nguoi=None, n=TOI_DA_HO_SO, ket=None, uu_tien=()):
    """Bằng chứng cho một câu hỏi: danh sách mục, mỗi mục một phiên bản (của file làm việc hay của bản đã duyệt), đánh số N1, N2...
    Mỗi mục: ma, ten, fid (File ID trên Drive), n/tong (phiên bản thứ mấy trên tổng số), duong (bản chép trong kho), drive (nơi trên Drive),
    trang_thai (ngăn ở chỗ gần nhất của phiên bản; 'da-rut' khi bản đã duyệt đã bị rút; 'sua-sau-duyet' khi phiên bản chỉ có do file bị sửa ngay trong
    ngăn đã duyệt: không phải bản đã duyệt), lich [(lúc, trạng thái, nơi, tên file)], luc (giờ sửa trên Drive), thay (lúc máy chủ nhận), sha, hien_tai,
    mat (lúc file không còn trên Drive), rut ((lúc, lý do) khi phiên bản từng là bản đã duyệt mà nay không còn), duyet_luc (lúc phiên bản được đặt vào
    ngăn đã duyệt), bi_sua ((lúc, số thứ tự bản sửa) khi bản đã duyệt này sau đó bị sửa ngay trong ngăn đã duyệt), khop/kieu_khop (bản đã duyệt: trùng phiên bản nào, theo SHA-256 hay theo chữ), duyet (mã các bản đã duyệt đang còn trùng phiên bản này),
    tung_duyet (mã các bản đã duyệt đã bị rút trùng phiên bản này), dong (chữ), so (dòng có số), khac/cua (chỗ khác với phiên bản liền trước),
    nguoi (người hỏi mà bằng chứng này dựng cho). Sổ mục lục chỉ để tìm; phiên bản, chỗ, trạng thái lấy từ sổ phiên bản.
    Chỉ tìm tài liệu kéo từ Google Drive (khu 'drive'): file đồng bộ từ máy nhân sự, thư mục Chung, lưu trữ trên Host không vào kho tri thức.
    Câu hỏi không còn từ nào để tìm (chỉ toàn cụm hỏi) thì không có bằng chứng. ket (dict, tuỳ chọn): máy ghi 'con' = số tài liệu khớp mà
    người hỏi được đọc nhưng không xét vì quá n tài liệu, 'het' = True khi lời tìm có thể còn tài liệu khớp nữa.
    uu_tien: File ID các tài liệu xét trước những tài liệu lời tìm thấy (chỉ mục tri thức: tài liệu câu hỏi nêu đích danh số hiệu, khách hàng,
    dự án, và tài liệu nối với chúng bằng số hiệu; thienkhu/chi_muc.py), vẫn xét quyền như mọi tài liệu."""
    k = _Kho(kho, db)
    tu = cau_tim(hoi)
    if not tu and not uu_tien:
        return []
    ket_tim = {}
    ds = tai_lieu.tim(db, tu, n=8, khu='drive', ket=ket_tim)[0] if tu else []
    ho = []                                   # (khoá, dòng sổ, File ID) của từng tài liệu; bản đã duyệt tìm ra thì đổi sang file làm việc của nó
    for ma in uu_tien:
        t = k.so['tep'].get(ma)
        if not t or t.get('mat') or not t.get('ban') or ma in [x[0] for x in ho]:
            continue
        d = k.dong_hien({'duong': '', 'khu': 'drive', 'loai': '', 'sua': 0}, ma)
        if d and d.get('duong') and duoc_doc(nguoi, d):
            ho.append((ma, d, ma))
    for d in ds:
        ma = k.ma_cua(d)
        d = k.dong_hien(d, ma)
        if not duoc_doc(nguoi, d):
            continue
        if k.la_duyet(d, ma):
            d, ma = k.file_lam(d, ma, nguoi) or (d, ma)
        khoa = ma or os.path.normcase(d['duong'])
        if khoa not in [x[0] for x in ho]:
            ho.append((khoa, d, ma))
    if tu and tai_lieu.HOC:                   # B72: câu hỏi kho tri thức cũng vào nhật ký tìm; chỉ ghi tài liệu người hỏi được đọc
        tai_lieu.HOC.ghi(nguoi or '', 'hoi', tu, ket_tim['bac'], [d['id'] for _k, d, _m in ho if d.get('id')])
    muc, da = bang_chung_ho(kho, k, ho, nguoi, n)
    if ket is not None:                       # tài liệu khớp mà không xét vì đã đủ n tài liệu: báo cho người hỏi, không lặng lẽ bỏ
        ket['con'] = sum(1 for khoa, d, ma in ho if khoa not in da and any(duoc_ban(nguoi, d, v, k.chu) for v in k.ban(d, ma)))
        ket['het'] = len(ds) >= 8
    return muc


def bang_chung_ho(kho, k, ho, nguoi=None, n=TOI_DA_HO_SO, so_ban=None):
    """Dựng mục bằng chứng cho các tài liệu đã chọn ho [(khoá, dòng sổ, File ID)] (k: _Kho của lần hỏi), như bang_chung: các phiên bản người hỏi
    được đọc, bản đã duyệt trùng nội dung, các phiên bản khác của bản đã duyệt đó. Dùng chung cho câu hỏi (bang_chung) và cho tài liệu người điều
    hành chọn để so sánh (thienkhu/khai_thac.py). so_ban: chỉ lấy chừng ấy phiên bản gần nhất của mỗi tài liệu (None: như câu hỏi, TOI_DA_BAN).
    Trả về (muc, tập khoá tài liệu đã xét)."""
    muc, da, ban_duyet, so_ho_so, kem = [], set(), {}, 0, []
    for khoa, d, ma in ho:
        if so_ho_so >= n or khoa in da or k.la_duyet(d, ma):
            continue                          # bản đã duyệt không chép từ file làm việc nào người hỏi đọc được: xét ở lượt sau
        bs = [v for v in k.ban(d, ma) if duoc_ban(nguoi, d, v, k.chu)][-(so_ban or TOI_DA_BAN):]
        if not bs:
            continue
        so_ho_so += 1
        da.add(khoa)
        truoc, cac = None, []
        for v in bs:
            m = _muc(kho, len(muc) + 1, d, v, truoc, nguoi)
            muc.append(m)
            cac.append((v, m))
            ban_duyet.setdefault((ma or v['tep'], v['n']), m['ma'])     # phiên bản đã có mục: tài liệu khác trùng nội dung thì dẫn sang mục này, không chép lại
            truoc = m
        for v, m in cac:
            for kn in _khoa_nd(v):
                for nhom, ds2 in (('duyet', k.duyet.get(kn, [])), ('tung_duyet', k.da_rut.get(kn, []))):
                    for ma2, w, r2 in ds2:
                        if (ma2, w['n'], w['sha']) == (ma, v['n'], v['sha']):
                            continue          # chính phiên bản này từng nằm ở ngăn đã duyệt: lịch của nó đã ghi
                        kd = (ma2 or w['tep'], w['n'])
                        if kd in ban_duyet:
                            if ban_duyet[kd] not in m[nhom]:
                                m[nhom].append(ban_duyet[kd])
                            continue
                        if (ma2 and not pb.ban_dung(kho, w)) or not duoc_ban(nguoi, r2, w, k.chu):
                            continue
                        b = _muc(kho, len(muc) + 1, r2 or d, w, None, nguoi)
                        b['khop'], b['kieu_khop'] = m['ma'], kn[0]
                        if nhom == 'duyet':
                            b['trang_thai'] = 'da-duyet'
                        muc.append(b)
                        ban_duyet[kd] = b['ma']
                        m[nhom].append(b['ma'])
                        da.add(ma2 or os.path.normcase(w['tep']))
                        if ma2 and ma2 not in [x[0] for x in kem]:
                            kem.append((ma2, r2, d))
    for ma2, r2, d in kem:                    # bản đã duyệt vào bằng chứng vì trùng một phiên bản: thêm các phiên bản khác của chính nó
        truoc = None                          # (người duyệt sửa ngay bản trong ngăn đã duyệt, như đối tác đổi điều khoản sau khi duyệt)
        for w in k.ban(r2 or d, ma2):
            kd = (ma2, w['n'])
            if kd in ban_duyet:
                truoc = muc[int(ban_duyet[kd][1:]) - 1]
                continue
            if not duoc_ban(nguoi, r2, w, k.chu):
                continue
            truoc = _muc(kho, len(muc) + 1, r2 or d, w, truoc, nguoi)
            muc.append(truoc)
            ban_duyet[kd] = truoc['ma']
    for khoa, d, ma in ho:                    # bản đã duyệt không trùng phiên bản nào ở trên: một tài liệu riêng
        if so_ho_so >= n or khoa in da or not k.la_duyet(d, ma):
            continue
        bs = [v for v in k.ban(d, ma) if duoc_ban(nguoi, d, v, k.chu)][-(so_ban or TOI_DA_BAN):]
        if not bs:
            continue
        so_ho_so += 1
        da.add(khoa)
        truoc = None
        for v in bs:
            truoc = _muc(kho, len(muc) + 1, d, v, truoc, nguoi)
            muc.append(truoc)
    return muc, da


def chu_bang_chung(muc):
    """Bằng chứng viết thành chữ cho đầu não."""
    ra, theo_ma = [], {m['ma']: m for m in muc}
    for m in muc:
        dau = ['[%s] %s' % (m['ma'], m['ten']),
               'Mã File ID trên Drive: %s' % (m['fid'] or 'không có (file chưa vào sổ phiên bản)'),
               'Phiên bản: %d/%d (%s), sửa trên Drive lúc %s%s' % (m['n'], m['tong'], 'bản đang có' if m['hien_tai'] else 'bản cũ', _ngay(m['luc']),
                                                                ('; máy chủ nhận lúc %s' % _ngay(m['thay'])) if m['thay'] else ''),
               'Nơi: %s' % m['drive'],
               ('Trạng thái hiện tại: %s' if m['hien_tai'] else 'Trạng thái lúc còn là bản mới nhất: %s') % TEN_TT.get(m['trang_thai'], m['trang_thai'])]
        if m.get('mot_phan'):
            dau.append('%s. Máy chủ chưa đọc phần còn lại: không kết luận tài liệu này thiếu thông tin dựa trên phần chưa đọc.' % m['mot_phan'])
        if m['mat']:
            dau.append('Tài liệu này không còn trên Drive từ %s (bị xoá hay chuyển ra khỏi các thư mục đã chọn): chỉ còn bản máy chủ giữ, '
                       'không phải bản đang dùng.' % _ngay(m['mat']))
        if len(m['lich']) > 1:
            dau.append('Các ngăn phiên bản này đã nằm: ' + '; '.join('%s (%s%s) từ %s' % (TEN_TT.get(t, t), noi, (', tên ' + ten) if ten != m['ten'] else '', _ngay(tu))
                                                                    for tu, t, noi, ten in m['lich']))
        rut = ('đã bị rút lúc %s: %s. KHÔNG còn là bản đã duyệt' % (_ngay(m['rut'][0]), LY_DO_RUT.get(m['rut'][1], m['rut'][1]))) if m['rut'] else ''
        kieu = 'cùng SHA-256' if m['kieu_khop'] == 'sha' else 'cùng chữ bên trong'
        if m['trang_thai'] == 'da-duyet' and m.get('duyet_luc'):
            dau.append('Được đặt vào ngăn đã duyệt lúc %s' % _ngay(m['duyet_luc']))
        if m.get('bi_sua') and not m['rut']:
            sua = next((x for x in muc if x['fid'] == m['fid'] and x['n'] == m['bi_sua'][1]), None)
            dau.append('Sau khi duyệt, lúc %s file này bị sửa ngay trong ngăn đã duyệt (phiên bản %d/%d%s) mà chưa có xác nhận duyệt lại: nội dung hiện tại '
                       'của file KHÁC bản đã duyệt này; bản này vẫn là bản đã duyệt gần nhất' % (_ngay(m['bi_sua'][0]), m['bi_sua'][1], m['tong'],
                                                                                         (', [%s]' % sua['ma']) if sua else ''))
        if m['trang_thai'] == 'sua-sau-duyet':
            goc = [x for x in muc if x['fid'] == m['fid'] and x['n'] < m['n'] and x['trang_thai'] == 'da-duyet']
            dau.append('Phiên bản này chỉ có do file bị sửa ngay trong ngăn đã duyệt; chưa có xác nhận duyệt lại nên KHÔNG phải bản đã duyệt'
                       + ('; bản đã duyệt gần nhất của file này: [%s]' % goc[-1]['ma'] if goc else ''))
        if m['khop'] and not m['rut']:
            dau.append('Bản trong ngăn đã duyệt, nội dung trùng hệt phiên bản [%s] (%s)' % (m['khop'], kieu))
        elif m['khop']:
            dau.append('Từng là bản đã duyệt, nội dung trùng hệt phiên bản [%s] (%s); %s' % (m['khop'], kieu, rut))
        else:
            if rut:
                dau.append('Phiên bản này từng nằm ở ngăn đã duyệt; ' + rut)
            if m['trang_thai'] not in ('da-duyet', 'da-rut', 'sua-sau-duyet'):
                bi_sua = [x for x in m['duyet'] if (theo_ma.get(x) or {}).get('bi_sua')]
                dau.append('Bản đã duyệt (đang còn) trùng nội dung phiên bản này: ' + (', '.join('[%s]' % x for x in m['duyet'] if x not in bi_sua) or 'không thấy bản nào'))
                if bi_sua:
                    dau.append('Bản đã duyệt trùng nội dung phiên bản này nhưng sau đó bị sửa ngay trong ngăn đã duyệt (bản sửa chưa được xác nhận duyệt lại): '
                               + ', '.join('[%s]' % x for x in bi_sua))
            if m['tung_duyet']:
                dau.append('Từng có bản đã duyệt trùng nội dung phiên bản này nhưng đã bị rút: ' + ', '.join('[%s]' % x for x in m['tung_duyet']))
        if m.get('loai_may'):
            dau.append('Loại tài liệu: %s' % m['loai_may'])
        if m.get('lien'):
            dau.append('Liên hệ với tài liệu khác trong bằng chứng (máy lập từ chữ trong tài liệu, ghi rõ mức xác minh):\n'
                       + '\n'.join('- ' + x for x in m['lien']))
        if m.get('doi_chieu'):
            dau.append('Máy đối chiếu hồ sơ (máy đọc bảng, tính và so giữa các tài liệu trong bằng chứng; ghi rõ mức xác minh):\n'
                       + '\n'.join('- ' + x for x in m['doi_chieu']))
        dau.append('SHA-256: %s' % m['sha'])
        dau.append('Nội dung:\n' + '\n'.join(m['dong'])[:TOI_DA_CHU])
        if m['khac']:
            dau.append('Khác với phiên bản liền trước [%s]:\n' % m['cua'] + '\n'.join('%s %s' % (x, d) for x, d in m['khac']))
        ra.append('\n'.join(dau))
    return '\n\n'.join(ra)


def loi_hoi(hoi, muc):
    """Lời đưa cho đầu não: luật trả lời, bằng chứng, câu hỏi."""
    return '\n'.join([
        'Bạn là trợ lý tra cứu tài liệu của công ty. Chỉ dùng BẰNG CHỨNG bên dưới; không dùng hiểu biết riêng, không đoán.',
        'Luật:',
        '1. MỖI câu có số liệu, ngày, số hiệu, trạng thái hay khẳng định về tài liệu phải có mã bằng chứng trong ngoặc vuông ngay trong câu đó, ví dụ [N1]; '
        'câu mở đầu, câu tóm tắt, câu kết cũng vậy. Chỉ câu nói tài liệu không ghi điều gì mới không cần mã. Con số nào thì dẫn đúng phiên bản ghi con số đó.',
        '2. Bằng chứng không có thì nói rõ: "Không có trong tài liệu". Không suy ra con số hay điều khoản không ghi trong bằng chứng, '
        'không tự tính ra con số mới (không cộng, nhân, chia): chỉ trích đúng con số tài liệu ghi.',
        '3. "Mới nhất" là phiên bản có giờ sửa trên Drive muộn nhất trong số tài liệu còn trên Drive. Trạng thái là ngăn ghi trong bằng chứng. "Đã duyệt" chỉ khi '
        'bằng chứng ghi Trạng thái: Đã duyệt, hoặc ghi một bản đã duyệt đang còn trùng nội dung kèm mã; Đang làm, Chờ duyệt, Đã xong đều KHÔNG phải đã duyệt. '
        'Bản ghi "đã bị rút" hay "Đã bị rút khỏi ngăn đã duyệt" KHÔNG còn là bản đã duyệt; tài liệu ghi "không còn trên Drive" không phải bản đang dùng. '
        'Bản ghi "Đã bị sửa sau khi duyệt" KHÔNG phải bản đã duyệt dù nằm trong ngăn đã duyệt: hỏi bản đã duyệt thì nêu bản đã duyệt gần nhất kèm mã, '
        'và nói rõ file đã bị sửa sau đó, bản sửa chưa được xác nhận duyệt lại. '
        'Không tự kết luận bản nào đang có hiệu lực: được hỏi thì nói tài liệu không ghi, chỉ nêu bản mới nhất và bản đã duyệt (nếu còn) kèm mã.',
        '4. Khi so hai phiên bản, nêu từng dòng đổi: giá trị cũ, giá trị mới, kèm mã của cả hai phiên bản.',
        '5. KHÔNG tự viết thông tin nguồn: tên file, File ID, SHA-256, nơi lưu, lượt kéo, lúc máy chủ nhận, thời điểm cập nhật dữ liệu, danh sách nguồn. '
        'Máy tự ghi phần Nguồn (tên, phiên bản, File ID, giờ sửa, nơi, trạng thái) và thời điểm dữ liệu dưới câu trả lời. Gọi tài liệu, phiên bản bằng mã, '
        'ví dụ "phiên bản 2/3 [N2]". Giờ sửa của một phiên bản chỉ nêu khi câu hỏi hỏi tới, và câu đó phải có mã.',
        '6. Trả lời tiếng Việt, ngắn, chữ thường không markdown (không #, không **, không bảng), không chép lại cả tài liệu.',
        '7. Loại tài liệu và liên hệ giữa các tài liệu: chỉ theo dòng "Loại tài liệu" và mục "Liên hệ" của bằng chứng, nói đúng mức máy ghi: "máy xác '
        'minh" là thấy nguyên văn trong tài liệu, "máy suy luận, CHƯA xác minh" thì phải nói là suy luận chưa xác minh. Không tự nối hai tài liệu khi '
        'bằng chứng không ghi liên hệ (cùng tên gần giống, cùng loại hàng, cùng thời gian không phải bằng chứng); thiếu thì nói chưa đủ dữ liệu để xác định.',
        '8. Mục "Máy đối chiếu hồ sơ" là số máy đã tính và so (không phải bạn tự tính): được nhắc lại con số ở đó, kèm mã tài liệu ghi điều đó, và nói rõ '
        'là máy tính hay máy đối chiếu; "máy suy luận, CHƯA xác minh" thì nói là nghi vấn cần người kiểm. Câu hỏi về một tài liệu mà mục này có điều về '
        'tài liệu đó thì phải nêu điều đó. Không kết luận sai phạm, không tự duyệt hay đề nghị thay người duyệt.',
        '', '=== BẰNG CHỨNG ===', chu_bang_chung(muc), '=== HẾT BẰNG CHỨNG ===', '', 'Câu hỏi: ' + ' '.join(str(hoi).split())[:500]])


def _so(s):
    """Các con số (từ 3 chữ số) trong một đoạn chữ, bỏ dấu ngăn nghìn: 1.164.000.000 → 1164000000."""
    return {re.sub(r'[.,\s]', '', x) for x in re.findall(r'\d{1,3}(?:[.,]\d{3})+|\d{3,}', s)}


def _nen(m):
    """Mọi chữ và số của một mục bằng chứng mà câu trả lời được phép nhắc lại."""
    return ' '.join(['\n'.join(m['dong']), '\n'.join(m.get('doi_chieu') or []), m['ten'], m['fid'], m['sha'], _ngay(m['luc']), _ngay(m['thay']), _ngay(m['mat']),
                     _ngay(m['rut'][0]) if m['rut'] else '', _ngay(m.get('duyet_luc')), _ngay(m['bi_sua'][0]) if m.get('bi_sua') else '']
                    + [_ngay(x[0]) + ' ' + x[3] for x in m['lich']])


_TU_VIET = re.compile(r'lượt kéo|dữ liệu (?:trên |của )?(?:google )?drive|máy chủ (?:đã )?(?:nhận|kéo|cập nhật)|sha-?256|file id', re.I)


def kiem(tra_loi, muc):
    """Kiểm một câu trả lời với bằng chứng, từng câu một: câu có con số, ngày hay trạng thái mà không có mã dẫn (thieu_dan); mã dẫn không có thật
    (ma_la); con số không có trong bằng chứng nào (so_khong_co); con số có ở bằng chứng khác nhưng không có trong bằng chứng câu đó dẫn (so_sai_nguon);
    câu tự viết thông tin nguồn, việc của máy (nguon_tu_viet): tên file, File ID, SHA-256 của bằng chứng, lượt kéo, lúc máy chủ nhận, dữ liệu Drive."""
    theo_ma = {m['ma']: m for m in muc}
    t = tra_loi or ''
    dan = re.findall(r'\[(N\d+)\]', t)
    tat_ca = _so(' '.join(_nen(m) for m in muc))
    dau_nguon = {x.lower() for m in muc for x in (m['fid'], m['sha'][:12], m['ten'], *(x[3] for x in m['lich'])) if x and len(x) >= 6}
    khong_co, sai, thieu, tu_viet = set(), set(), [], []
    for cau in _CAU.split(t):
        if _TU_VIET.search(cau) or any(x in cau.lower() for x in dau_nguon):
            tu_viet.append(' '.join(cau.split())[:120])
        co_ma = re.findall(r'\[(N\d+)\]', cau)
        so = _so(re.sub(r'\[N\d+\]|SHA-?256', ' ', cau, flags=re.I))
        if not co_ma and (so or (_TRANG_THAI.search(cau) and not _PHU_DINH.search(cau) and len(cau.split()) >= 5)):
            thieu.append(' '.join(cau.split())[:120])
        co = _so(' '.join(_nen(theo_ma[x]) for x in co_ma if x in theo_ma))
        for x in so:
            if x not in tat_ca:
                khong_co.add(x)
            elif co_ma and x not in co:
                sai.add(x)
    la = sorted({x for x in dan if x not in theo_ma})
    return {'hop_le': bool(dan) and not la and not khong_co and not sai and not thieu and not tu_viet, 'dan': sorted(set(dan), key=lambda x: int(x[1:])),
            'ma_la': la, 'so_khong_co': sorted(khong_co), 'so_sai_nguon': sorted(sai), 'thieu_dan': thieu, 'nguon_tu_viet': tu_viet}


def chu_sua(tra_loi, k):
    """Lời báo cho đầu não vì sao lần trả lời trước không đạt bước kiểm, để viết lại một lần. Chỉ chỉ ra chỗ sai; bước kiểm không đổi."""
    ly = []
    if k['thieu_dan']:
        ly.append('Câu có con số, ngày hay trạng thái mà không có mã: ' + ' | '.join('"%s"' % x for x in k['thieu_dan']))
    if k['nguon_tu_viet']:
        ly.append('Câu tự viết thông tin nguồn (tên file, File ID, SHA-256, lượt kéo, lúc máy chủ nhận, dữ liệu Drive), việc này của máy: '
                  + ' | '.join('"%s"' % x for x in k['nguon_tu_viet']))
    if k['so_khong_co']:
        ly.append('Con số không có trong bằng chứng nào: ' + ', '.join(k['so_khong_co']))
    if k['so_sai_nguon']:
        ly.append('Con số không có trong bằng chứng được dẫn ở chính câu đó: ' + ', '.join(k['so_sai_nguon']))
    if k['ma_la']:
        ly.append('Mã không có trong bằng chứng: ' + ', '.join(k['ma_la']))
    if not k['dan']:
        ly.append('Không dẫn mã bằng chứng nào.')
    return '\n'.join(['', '=== LẦN TRẢ LỜI TRƯỚC KHÔNG ĐẠT BƯỚC KIỂM CỦA MÁY ===', 'Bản trả lời trước:', (tra_loi or '')[:3000], 'Lỗi:']
                     + ['- ' + x for x in ly] + ['Viết lại TOÀN BỘ câu trả lời theo đúng luật ở trên. Câu nào không dẫn được mã thì bỏ câu đó. '
                                                 'Không viết thông tin nguồn.'])


def nguon(muc, dan):
    """Nguồn máy ghi cho các mã câu trả lời đã dẫn: tài liệu, phiên bản, File ID, thời điểm, nơi, trạng thái. Không do đầu não viết."""
    theo_ma = {m['ma']: m for m in muc}
    ra = []
    for x in dan:
        m = theo_ma.get(x)
        if m:
            ra.append('[%s] %s, phiên bản %d/%d%s, File ID %s, sửa trên Drive %s, %s, %s%s%s%s' % (
                m['ma'], m['ten'], m['n'], m['tong'], '' if m['hien_tai'] else ' (bản cũ)', m['fid'] or 'không có', _ngay(m['luc']), m['drive'],
                TEN_TT.get(m['trang_thai'], m['trang_thai']), (', trùng nội dung [%s]' % m['khop']) if m['khop'] else '',
                (', rút lúc %s' % _ngay(m['rut'][0])) if m['rut'] else '', (', không còn trên Drive từ %s' % _ngay(m['mat'])) if m['mat'] else '')
                + ((', bị sửa trong ngăn đã duyệt lúc %s, chưa được duyệt lại' % _ngay(m['bi_sua'][0])) if m.get('bi_sua') and not m['rut'] else ''))
    return ra


def lan_keo(kho):
    """Lượt kéo Drive gần nhất của phòng Tài Liệu Drive: (lúc, mã thoát), hay (0, None) khi chưa kéo lần nào. Lượt đó có thể không xong: xem du_lieu."""
    d = du_lieu(kho)
    return d['keo'], d['ma']


def du_lieu(kho):
    """Dữ liệu Drive của kho tri thức tính tới lúc nào: {'keo': lúc lượt kéo gần nhất, 'ma': mã thoát của nó, 'xong': lúc lượt kéo THÀNH CÔNG trọn
    gần nhất (kéo về, liệt kê và ghi sổ phiên bản đều xong; 0 khi chưa có)}. Lượt kéo hỏng không bao giờ được tính là đã cập nhật."""
    try:
        j, _ = gat.doc_json(os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO), mac_dinh={},
                            kiem=lambda x: isinstance(x, dict))     # sổ Q: hỏng thì lấy .bak (FR-037)
        lan = j.get('lan') or {}
        xong = j.get('xong')
        return {'keo': float(lan.get('luc') or 0), 'ma': lan.get('ma'), 'xong': float(xong) if isinstance(xong, (int, float)) else 0.0}
    except (OSError, ValueError, AttributeError, TypeError):
        return {'keo': 0.0, 'ma': None, 'xong': 0.0}


GIOI_HAN_KEO = 'Máy chỉ thấy Drive ở từng lượt kéo: thay đổi xảy ra rồi đổi tiếp giữa hai lượt kéo (sửa rồi sửa tiếp, chuyển ngăn rồi chuyển lại) thì không thấy.'


def chu_du_lieu(kho):
    """Dòng ghi cuối mọi câu trả lời về tài liệu: dữ liệu Drive tính tới lượt kéo thành công nào, lượt sau đó có hỏng không, và giới hạn quan sát."""
    d = du_lieu(kho)
    if not d['xong']:
        s = 'Chưa ghi nhận lượt kéo Google Drive nào thành công trọn (kéo về, liệt kê, ghi sổ phiên bản), nên chưa xác nhận được dữ liệu Drive mới tới lúc nào.'
        if d['keo']:
            s += ' Lượt kéo gần nhất lúc %s %s.' % (_ngay(d['keo']), 'chưa ghi được sổ phiên bản' if d['ma'] == 0 else 'không xong')
    else:
        s = 'Dữ liệu Drive tính tới lượt kéo thành công lúc %s.' % _ngay(d['xong'])
        if d['keo'] > d['xong']:
            s += ' Lượt kéo sau đó lúc %s %s: thay đổi trên Drive sau %s có thể chưa có.' % (
                _ngay(d['keo']), 'chưa ghi được sổ phiên bản' if d['ma'] == 0 else 'không xong', _ngay(d['xong']))
    return s + ' ' + GIOI_HAN_KEO


CHUA_DU = ('Chưa đủ dữ liệu để trả lời: không tìm thấy tài liệu Google Drive nào bạn được đọc khớp với câu hỏi. Máy không tự đọc kho để đoán: '
           'hỏi kèm tên tài liệu, tên khách hay số hiệu, hoặc hỏi dạng danh sách (ví dụ: hợp đồng nào đang chờ duyệt, tài liệu thay đổi tuần này).')


# ---------- câu hỏi tổng hợp nhiều tài liệu: truy vấn có cấu trúc thẳng trên sổ phiên bản, không qua lời tìm, không giới hạn bốn tài liệu ----------
TOI_DA_DONG_LK = 40           # số dòng hiện trong một danh sách (tổng số luôn ghi đủ)
GAN_DAY = 7                   # "gần đây" khi không nói rõ: 7 ngày
TOI_DA_DOI = 8                # số dòng đổi nội dung ghi kèm mỗi phiên bản mới trong danh sách thay đổi
_DANH = ('tai lieu', 'file', 'ho so', 'giay to', 'van ban')
_LOAI_HOI = tuple((tai_lieu.chuan(x).strip(), x) for x in tai_lieu.LOAI if x not in ('Khác', 'Danh sách'))
_TT_HOI = (('sua sau khi duyet', ('sua-sau-duyet',)), ('sua sau duyet', ('sua-sau-duyet',)), ('bi sua sau', ('sua-sau-duyet',)),
           ('bi rut', ('da-rut',)), ('da rut', ('da-rut',)), ('chua duoc duyet', ('dang-lam', 'cho-duyet', 'da-xong', 'sua-sau-duyet')),
           ('chua duyet', ('dang-lam', 'cho-duyet', 'da-xong', 'sua-sau-duyet')), ('cho duyet', ('cho-duyet',)), ('dang lam', ('dang-lam',)),
           ('da xong', ('da-xong',)), ('da duoc duyet', ('da-duyet',)), ('da duyet', ('da-duyet',)), ('duoc duyet', ('da-duyet',)))
_NOI_DUNG_HOI = ('thieu', 'con trong', 'chua dien', 'chua ghi', 'sai', 'het han', 'loi')     # hỏi về nội dung của nhiều tài liệu: chưa làm được
_BO_LK = set(('liet ke danh sach tong hop thong ke nhung cac nao bao nhieu co gi moi thay doi cap nhat hom nay qua tuan thang ngay gan day vua roi '
              'dang o trong tren drive cho toi em anh chi hien con lai tat ca het xem giup hay nhe a tai lieu file ho so giay to van ban nay truoc '
              'la cua ve va da duoc chua khong nhat sau khi bi trang thai ngan nhu the nao').split())
TEN_TT_LK = dict(TEN_TT, mat='Không còn trên Drive (bị xoá hay chuyển ra khỏi các thư mục đã chọn)')


def _khoang(t, now):
    """(từ lúc, lời) của khoảng thời gian câu hỏi nêu (t: câu hỏi đã bỏ dấu, có dấu cách hai đầu); (None, '') khi không nêu."""
    d = datetime.datetime.fromtimestamp(now)
    dau = d.replace(hour=0, minute=0, second=0, microsecond=0)
    m = re.search(r' (\d{1,3}) ngay ', t)
    if m and 0 < int(m.group(1)) <= 366:
        return now - int(m.group(1)) * 86400, '%s ngày qua' % m.group(1)
    for cum, tu, loi in ((' hom nay ', dau, 'hôm nay'), (' hom qua ', dau - datetime.timedelta(days=1), 'từ đầu hôm qua'),
                         (' tuan nay ', dau - datetime.timedelta(days=dau.weekday()), 'tuần này (từ thứ hai)'),
                         (' thang nay ', dau.replace(day=1), 'tháng này')):
        if cum in t:
            return tu.timestamp(), loi
    for cum, ngay in ((' tuan qua ', 7), (' tuan truoc ', 7), (' thang qua ', 30), (' thang truoc ', 30), (' gan day ', GAN_DAY), (' moi day ', GAN_DAY),
                      (' vua roi ', GAN_DAY)):
        if cum in t:
            return now - ngay * 86400, '%d ngày qua' % ngay + (' (gần đây)' if ngay == GAN_DAY else '')
    return None, ''


def la_tong_hop(hoi):
    """Câu hỏi muốn một danh sách nhiều tài liệu (liệt kê, những hợp đồng..., tài liệu nào..., có gì mới...) chứ không hỏi một tài liệu."""
    t = ' %s ' % ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(hoi)))
    danh = '|'.join(_DANH + tuple(c for c, _l in _LOAI_HOI) + ('thay doi',))
    return bool(re.search(r' (liet ke|danh sach|tong hop|thong ke) ', t) or re.search(r' (nhung|cac) (%s) ' % danh, t)
                or re.search(r' (%s) nao ' % danh, t) or re.search(r' bao nhieu (%s) ' % danh, t) or re.search(r' (co gi|nhung gi) (moi|thay doi) ', t))


def _tt_hien(t, vs):
    """Trạng thái hiện tại của một tài liệu trong sổ phiên bản: 'mat' khi không còn trên Drive; trong ngăn đã duyệt thì 'da-duyet' chỉ khi phiên bản
    đang có là bản được đặt vào ngăn đó, không thì 'sua-sau-duyet'."""
    if t.get('mat'):
        return 'mat'
    tt = vs[-1]['o'][-1]['tt']
    if tt == 'da-duyet':
        return 'da-duyet' if vs[-1]['duyet_luc'] is not None and not vs[-1]['rut'] else 'sua-sau-duyet'
    return tt


_KHUON = {drive_nhac._gon(x) for x in (drive_nhac.LAM, drive_nhac.DUYET) + tuple(drive_nhac.NGAN)}     # thư mục khuôn của công ty: không nói loại giấy tờ


def _chu_drive(db):
    """{id dòng sổ mục lục: chữ của tài liệu (đã bỏ dấu, như bảng tìm kiếm giữ)} cho mọi tài liệu Drive. Cột 'chu' của dòng sổ là bàn chủ, không phải chữ."""
    c = tai_lieu.mo(db)
    try:
        return dict(c.execute("SELECT tl.id, tim.chu FROM tl JOIN tim ON tim.rowid = tl.id WHERE tl.khu='drive'").fetchall())
    finally:
        c.close()


def _loai_cua(row, o, chu=''):
    """Các mục một tài liệu có thể thuộc: mục trong sổ mục lục, mục đoán theo tên file và thư mục, mục theo tiêu đề (đầu chữ của tài liệu), và thư mục
    nhóm viết liền (BaoGia, HopDong). Tên file kiểu BG_MinhLong thường bị xếp Khác: lọc theo một nguồn thì danh sách sót tài liệu.
    Thư mục khuôn (01_LamViec_NhanSu, 02_BaoCao_DaDuyet, 1_DangLam...) không tính: "BaoCao" trong 02_BaoCao_DaDuyet không phải loại Báo cáo."""
    ra = {row.get('loai') or '', tai_lieu.drive_loai(o['kho'])}
    if chu:
        ra.add(tai_lieu.loai_theo_ten(chu[:120]))
    lien = ''.join(drive_nhac._gon(p) for p in o['drive'].split('/')[:-1] if drive_nhac._gon(p) not in _KHUON)
    ra.update(ten for c, ten in _LOAI_HOI if c.replace(' ', '') in lien)
    return ra - {'', 'Khác'}


def _tu_khi(bs, tt):
    """Lúc tài liệu vào ngăn hiện tại (đầu đợt liền nhau gần nhất mang trạng thái ngăn này)."""
    lich = [(o['tu'], o['tt']) for v in bs for o in v['o']]
    i = len(lich) - 1
    while i > 0 and lich[i - 1][1] == tt:
        i -= 1
    return lich[i][0] if lich else 0


def ho_so_doc(k, nguoi):
    """Mọi tài liệu trong sổ phiên bản mà người hỏi được đọc, xét quyền TRƯỚC khi đọc chữ nào: [(File ID, dòng sổ ở chỗ hiện tại, các phiên bản
    người hỏi được đọc, trạng thái hiện tại (_tt_hien), mọi phiên bản)]. Tài liệu không được đọc ở chỗ hiện tại, hay không có phiên bản nào người hỏi
    được đọc, thì không có trong danh sách. Dùng chung cho câu hỏi tổng hợp (liet_ke) và phân tích nhiều tài liệu (thienkhu/phan_tich.py)."""
    ra = []
    for ma, tep in k.so['tep'].items():
        if not tep.get('ban'):
            continue
        vs = _ban_so(k.so, ma)
        o = vs[-1]['o'][-1]
        row = (k.dong_cua(ma) or k.theo_duong.get(os.path.normcase(o['kho']))) or _gia(o['kho'], {}, k.chu)
        if not duoc_doc(nguoi, row):
            continue
        doc = [v for v in vs if duoc_ban(nguoi, row, v, k.chu)]
        if doc:
            ra.append((ma, row, doc, _tt_hien(tep, vs), vs))
    return ra


def su_kien(hs, tu):
    """Các thay đổi máy chủ thấy từ lúc tu trên các tài liệu hs (ho_so_doc), mới trước: [(lúc, File ID, dòng sổ, phiên bản, chỗ, việc, phiên bản liền
    trước người hỏi đọc được hay None)]. Chỉ phiên bản người hỏi được đọc: chuyển ngăn, đổi tên hay đổi chỗ, được đặt vào hay bị kéo ra khỏi ngăn đã duyệt,
    nội dung mới (kể cả bị sửa ngay trong ngăn đã duyệt), không còn trên Drive."""
    ev = []
    for ma, row, doc, tt, vs in hs:
        co = {(v['n'], v['sha']) for v in doc}
        truoc = None
        for v in vs:
            for j, o in enumerate(v['o']):
                p = v['o'][j - 1] if j else (truoc['o'][-1] if truoc else None)
                if (v['n'], v['sha']) in co and o['tu'] >= tu and p and (p['drive'], p['tt']) != (o['drive'], o['tt']):
                    if o['tt'] == 'da-duyet' and p['tt'] != 'da-duyet':
                        viec = 'được đặt vào ngăn đã duyệt'
                    elif p['tt'] == 'da-duyet' and o['tt'] != 'da-duyet':
                        viec = 'bị kéo ra khỏi ngăn đã duyệt (không còn là bản đã duyệt)'
                    elif p['tt'] != o['tt']:
                        viec = 'chuyển ngăn: %s → %s' % (TEN_TT_LK.get(p['tt'], p['tt']).split(' (')[0], TEN_TT_LK.get(o['tt'], o['tt']).split(' (')[0])
                    else:
                        viec = 'đổi tên hay đổi chỗ: %s → %s' % (p['drive'].split('/')[-1], o['drive'].split('/')[-1])
                    ev.append((o['tu'], ma, row, v, o, viec, None))
            if (v['n'], v['sha']) in co and v['thay'] >= tu:
                if v['n'] == 1:
                    viec = ('được đặt vào ngăn đã duyệt (máy chủ thấy lần đầu)' if v['o'][0]['tt'] == 'da-duyet' else
                            'máy chủ thấy lần đầu (phiên bản 1), ngăn %s' % TEN_TT_LK.get(v['o'][0]['tt'], v['o'][0]['tt']).split(' (')[0])
                elif v['o'][0]['tt'] == 'da-duyet' and v['duyet_luc'] is None:
                    viec = 'nội dung mới, phiên bản %d/%d: bị sửa ngay trong ngăn đã duyệt, chưa được xác nhận duyệt lại' % (v['n'], v['tong'])
                else:
                    viec = 'nội dung mới, phiên bản %d/%d' % (v['n'], v['tong'])
                ev.append((v['thay'], ma, row, v, v['o'][0], viec, truoc if truoc and (truoc['n'], truoc['sha']) in co else None))
            truoc = v
        if tt == 'mat' and vs[-1]['mat'] >= tu:
            ev.append((vs[-1]['mat'], ma, row, doc[-1], doc[-1]['o'][-1], 'không còn trên Drive (bị xoá hay chuyển ra khỏi các thư mục đã chọn)'
                       + ('; bản đã duyệt bị rút, không còn là bản đã duyệt' if any(v['rut'] and v['rut'][1] == 'xoa' for v in vs) else ''), None))
    ev.sort(key=lambda x: -x[0])
    return ev


def liet_ke(kho, db, hoi, nguoi=None, now=None):
    """Câu hỏi tổng hợp nhiều tài liệu, trả lời thẳng từ sổ phiên bản (truy vấn có cấu trúc, không qua đầu não): lọc theo trạng thái hiện tại
    (Đang làm, Chờ duyệt, Đã xong, Đã duyệt, Đã bị rút, Sửa sau khi duyệt), theo khoảng thời gian (các thay đổi máy chủ thấy trong khoảng đó),
    theo loại (hợp đồng, báo giá...) và theo các từ còn lại trong tên hay nơi. Xét MỌI tài liệu trong sổ, không giới hạn bốn tài liệu; danh sách
    hiện tối đa TOI_DA_DONG_LK dòng và luôn ghi tổng số. Quyền như bằng chứng: tài liệu, phiên bản người hỏi không được đọc thì không có trong danh sách.
    None khi câu hỏi không phải câu tổng hợp. Trả về {'chu': lời trả lời có nguồn từng dòng, 'loc': lời mô tả bộ lọc, 'tong': số tài liệu hay số
    thay đổi khớp, 'dong': [mục gọn]}."""
    if not la_tong_hop(hoi):
        return None
    now = now or datetime.datetime.now().timestamp()
    t = ' %s ' % ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(hoi)))
    con, tts = t, []
    for cum, ds in _TT_HOI:
        if ' %s ' % cum in con:
            tts += [x for x in ds if x not in tts]
            con = con.replace(' %s ' % cum, ' ')
    loai = [ten for c, ten in _LOAI_HOI if ' %s ' % c in t]
    for c, _l in _LOAI_HOI:
        con = con.replace(' %s ' % c, ' ')
    tu, loi_tg = _khoang(t, now)
    if tu is None and ' thay doi ' in t:      # hỏi các thay đổi mà không nói khoảng nào: mọi thay đổi máy chủ đã thấy
        tu, loi_tg = 0, 'mọi lượt kéo'
    noi_dung = [x for x in _NOI_DUNG_HOI if ' %s ' % x in t]
    chu_loc = [w for w in con.split() if w not in _BO_LK and not w.isdigit() and w not in noi_dung]
    loc = '; '.join(x for x in ('trạng thái ' + ', '.join(TEN_TT_LK[x].split(' (')[0] for x in tts) if tts else '',
                                'loại ' + ', '.join(loai) if loai else '', 'thay đổi máy chủ thấy trong ' + loi_tg if tu is not None else '',
                                'tên hay nơi có "%s"' % ' '.join(chu_loc) if chu_loc else '') if x) or 'không có'
    if noi_dung or not (tts or loai or tu is not None or chu_loc):
        return {'chu': 'Chưa đủ để trả lời câu hỏi tổng hợp này. Máy lập được danh sách từ sổ phiên bản Drive theo trạng thái (Đang làm, Chờ duyệt, Đã xong, '
                       'Đã duyệt, Đã bị rút, Sửa sau khi duyệt), theo thời gian (hôm nay, tuần này, N ngày, gần đây), theo loại (hợp đồng, báo giá...) và theo tên; '
                       'chưa kiểm được nội dung của nhiều tài liệu cùng lúc (ví dụ tài liệu nào còn thiếu thông tin): hỏi theo từng tài liệu.',
                'loc': loc, 'tong': 0, 'dong': []}
    k = _Kho(kho, db)
    noi_dung_drive = _chu_drive(db) if (loai or chu_loc) else {}
    hs = []                                   # (File ID, dòng sổ, các phiên bản người hỏi đọc được, trạng thái hiện tại, mọi phiên bản)
    for ma, row, doc, tt, vs in ho_so_doc(k, nguoi):
        o = vs[-1]['o'][-1]
        chu = noi_dung_drive.get(row.get('id'), '') or ''
        if loai and not (_loai_cua(row, o, chu) & set(loai)):
            continue
        if chu_loc:                           # tên khách, số hiệu...: có trong tên file, nơi trên Drive hay chữ của tài liệu (theo sổ mục lục)
            tk = re.findall(r'[0-9a-z]+', tai_lieu.chuan(' '.join([o['drive'], o['kho'], chu] + [v.get('ten') or '' for v in doc])))
            bo = set(tk)
            if not (all(w in bo or any(x.startswith(w) for x in bo) for w in chu_loc) or ''.join(chu_loc) in ''.join(tk)):
                continue
        if tts:
            rut = any(v['rut'] for v in vs) and tt != 'da-duyet'
            if not (('da-rut' in tts and rut) or (tt in tts and tt != 'mat') or ('da-duyet' in tts and tt == 'sua-sau-duyet')):
                continue
        elif tu is None and tt == 'mat':
            continue
        hs.append((ma, row, doc, tt, vs))
    nguon_dl = chu_du_lieu(kho)
    dau = 'Danh sách do máy lập thẳng từ sổ phiên bản Google Drive (xét mọi tài liệu bạn được đọc, không qua Claude). Lọc: %s.' % loc
    dong, ra = [], []
    if tu is None:                            # danh sách theo trạng thái hiện tại
        ds = []
        for ma, row, doc, tt, vs in hs:
            v, o = doc[-1], doc[-1]['o'][-1]
            r = next((x['rut'] for x in reversed(vs) if x['rut']), None)
            if r and tt != 'da-duyet' and (tt == 'mat' or 'da-rut' in tts):
                tt_chu, luc = 'Đã bị rút khỏi ngăn đã duyệt lúc %s: %s' % (_ngay(r[0]), LY_DO_RUT.get(r[1], r[1])), r[0]
                if tt != 'mat':
                    tt_chu += '; hiện ở ngăn %s' % TEN_TT_LK.get(tt, tt)
            elif tt == 'mat':
                tt_chu, luc = TEN_TT_LK['mat'] + ' từ %s' % _ngay(vs[-1]['mat']), vs[-1]['mat']
            elif tt == 'da-duyet':
                tt_chu, luc = 'Đã duyệt, đặt vào ngăn đã duyệt lúc %s' % _ngay(vs[-1]['duyet_luc']), vs[-1]['duyet_luc']
            elif tt == 'sua-sau-duyet':
                goc = next((x for x in reversed(vs) if x['duyet_luc'] is not None and not x['rut']), None)
                tt_chu, luc = ('Đã bị sửa sau khi duyệt lúc %s, chưa được xác nhận duyệt lại (KHÔNG phải bản đã duyệt)%s' % (
                    _ngay(vs[-1]['thay']), ('; bản đã duyệt gần nhất là phiên bản %d/%d' % (goc['n'], goc['tong'])) if goc else '')), vs[-1]['thay']
            else:
                luc = _tu_khi(vs, o['tt'])
                tt_chu = '%s từ %s' % (TEN_TT_LK.get(tt, tt), _ngay(luc))
            ds.append((luc or 0, {'ten': _ten(o, v, row), 'fid': ma, 'n': v['n'], 'tong': v['tong'], 'luc': _ngay(v['luc']), 'noi': _xem(o, row),
                                  'trang_thai': tt, 'chu_tt': tt_chu}))
        ds.sort(key=lambda x: -x[0])
        for i, (_l, x) in enumerate(ds[:TOI_DA_DONG_LK]):
            x['ma'] = 'L%d' % (i + 1)
            dong.append(x)
            ra.append('[%s] %s: %s. Phiên bản %d/%d, sửa trên Drive %s, %s, File ID %s.' % (x['ma'], x['ten'], x['chu_tt'], x['n'], x['tong'], x['luc'], x['noi'], x['fid']))
        tong, sua = len(ds), sum(1 for _l, x in ds if x['trang_thai'] == 'sua-sau-duyet' and 'sua-sau-duyet' not in tts)
        dau += ' Tổng %d tài liệu%s%s.' % (tong, (' (trong đó %d tài liệu nằm trong ngăn đã duyệt nhưng đã bị sửa sau khi duyệt, KHÔNG phải bản đã duyệt)' % sua) if sua else '',
                                          (', hiện %d tài liệu mới nhất' % TOI_DA_DONG_LK) if tong > TOI_DA_DONG_LK else '')
    else:                                     # danh sách các thay đổi máy chủ thấy trong khoảng thời gian
        ev = su_kien(hs, tu)
        for i, (luc, ma, row, v, o, viec, truoc) in enumerate(ev[:TOI_DA_DONG_LK]):
            x = {'ma': 'L%d' % (i + 1), 'ten': _ten(o, v, row), 'fid': ma, 'n': v['n'], 'tong': v['tong'], 'luc': _ngay(luc), 'noi': _xem(o, row),
                 'viec': viec, 'doi': []}
            if truoc and pb.ban_dung(kho, truoc) and pb.ban_dung(kho, v):
                doi = khac_nhau(doc_dong(os.path.join(kho, truoc['tep'])), doc_dong(os.path.join(kho, v['tep'])))
                x['doi'] = ['%s %s' % d for d in doi[:TOI_DA_DOI]] + (['... và %d dòng khác' % (len(doi) - TOI_DA_DOI)] if len(doi) > TOI_DA_DOI else [])
            dong.append(x)
            ra.append('[%s] %s, %s: %s. Phiên bản %d/%d, %s, File ID %s.%s' % (x['ma'], x['luc'], x['ten'], viec, x['n'], x['tong'], x['noi'], ma,
                                                                         ''.join('\n    ' + d for d in x['doi'])))
        tong = len(ev)
        dau += ' Tổng %d thay đổi ở %d tài liệu%s.' % (tong, len({e[1] for e in ev}), (', hiện %d thay đổi mới nhất' % TOI_DA_DONG_LK) if tong > TOI_DA_DONG_LK else '')
    if not ra:
        ra = ['Không có tài liệu nào khớp bộ lọc này.']
    return {'chu': '\n'.join([dau] + ra + [nguon_dl]), 'loc': loc, 'tong': tong, 'dong': dong}


def hoi(kho, db, cau, nghi, nguoi=None, muc=None):
    """Trả lời một câu hỏi. nghi(lời) -> (câu trả lời, lỗi): đầu não không công cụ (tro_ly.dau_nao_nghi(..., doc_kho=False)).
    muc: bằng chứng đã dựng sẵn cho đúng người hỏi này (không có thì dựng); bằng chứng dựng cho người khác thì không gọi đầu não.
    Không có bằng chứng thì không gọi đầu não. Lần trả lời đầu không đạt bước kiểm thì đầu não viết lại đúng một lần, kèm lời báo chỗ sai (chu_sua);
    bước kiểm không đổi. Trả về {'tra_loi' (lần trả lời cuối), 'loi', 'bang_chung': [mục gọn], 'kiem' (của lần cuối), 'xac_minh': True chỉ khi lần
    cuối đạt bước kiểm (chưa đạt thì không được trình bày như kết quả đã xác minh), 'lan': số lần gọi đầu não, 'nguon': [dòng nguồn máy ghi cho các
    mã đã dẫn], 'keo': (lúc, mã thoát) của lượt kéo Drive gần nhất, 'du_lieu': dòng "dữ liệu Drive tính tới lúc nào" (chu_du_lieu)}."""
    muc = bang_chung(kho, db, cau, nguoi) if muc is None else muc
    keo, du = lan_keo(kho), chu_du_lieu(kho)
    if any(m.get('nguoi') != nguoi for m in muc):
        return {'tra_loi': '', 'loi': 'Bằng chứng không dựng cho đúng người hỏi nên không gửi cho đầu não.', 'bang_chung': [], 'kiem': kiem('', []), 'nguon': [],
                'keo': keo, 'du_lieu': du, 'xac_minh': False, 'lan': 0}
    gon = [dict({x: m[x] for x in ('ma', 'ten', 'fid', 'n', 'tong', 'drive', 'trang_thai', 'sha', 'hien_tai', 'khop', 'duyet', 'tung_duyet')},
                luc=_ngay(m['luc']), thay=_ngay(m['thay']), mat=_ngay(m['mat']), rut=_ngay(m['rut'][0]) if m['rut'] else '') for m in muc]
    if not muc:
        return {'tra_loi': CHUA_DU, 'loi': '', 'bang_chung': [], 'kiem': kiem('', []), 'nguon': [], 'keo': keo, 'du_lieu': du, 'xac_minh': False, 'lan': 0}
    loi_dau = loi_hoi(cau, muc)
    tra_loi, loi = nghi(loi_dau)
    tra_loi, lan = (tra_loi or '').strip(), 1
    k = kiem(tra_loi, muc)
    if tra_loi and not k['hop_le']:           # viết lại đúng một lần, biết rõ chỗ sai; vẫn không đạt thì không xác minh
        tra2, loi2 = nghi(loi_dau + '\n' + chu_sua(tra_loi, k))
        tra2, lan = (tra2 or '').strip(), 2
        if tra2:
            tra_loi, loi, k = tra2, loi2, kiem(tra2, muc)
    return {'tra_loi': tra_loi, 'loi': loi, 'bang_chung': gon, 'kiem': k, 'xac_minh': bool(tra_loi) and k['hop_le'], 'lan': lan,
            'nguon': nguon(muc, k['dan']), 'keo': keo, 'du_lieu': du}


def chu_tu_choi(r, muc):
    """Lời máy đưa ra khi câu trả lời không đạt bước kiểm sau khi đã viết lại: không có chữ nào của đầu não, chỉ lý do và các tài liệu đã xét (máy ghi)."""
    k = r['kiem']
    ly = [x for x, co in (('câu thiếu mã bằng chứng', k['thieu_dan']), ('tự viết thông tin nguồn', k['nguon_tu_viet']),
                          ('con số không có trong tài liệu', k['so_khong_co']), ('con số dẫn sai phiên bản', k['so_sai_nguon']),
                          ('mã bằng chứng không có thật', k['ma_la']), ('không dẫn bằng chứng nào', not k['dan'])) if co]
    xet = nguon(muc, [m['ma'] for m in muc])
    return '\n'.join(['Chưa trả lời được bằng câu đã kiểm chứng: câu trả lời của Claude không đạt bước kiểm của máy sau %d lần (%s), nên máy KHÔNG đưa nội '
                      'dung đó ra. Anh chị hỏi cụ thể hơn, hoặc mở trực tiếp các tài liệu máy đã xét:' % (r['lan'], '; '.join(ly) or 'không rõ')]
                     + xet[:12] + (['... và %d phiên bản khác' % (len(xet) - 12)] if len(xet) > 12 else []))
