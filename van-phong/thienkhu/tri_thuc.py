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
đúng File ID, và bản mới nhất, chỗ, trạng thái luôn lấy từ sổ phiên bản. Bằng chứng chỉ đúng tới lượt kéo Drive gần nhất (lan_keo).

Một câu hỏi đi như sau: tìm tài liệu trong sổ mục lục → chỉ giữ tài liệu người hỏi được đọc ở chỗ hiện tại, và trong đó chỉ giữ phiên bản từng nằm
ở một chỗ người hỏi được đọc (tai_lieu.quyen) → bằng chứng đánh số [N1], [N2]... (File ID, phiên bản n/tổng, thời điểm, ngăn, SHA-256, chữ,
dòng có số, chỗ khác với phiên bản liền trước) → đầu não không công cụ, không đọc kho, chỉ trả lời từ bằng chứng → máy kiểm từng câu: câu có số,
ngày hay trạng thái phải có mã dẫn; mã có thật; mỗi con số có trong chính bằng chứng được dẫn ở câu đó → máy ghi nguồn theo mã đã dẫn.
Tài liệu hay phiên bản người hỏi không được đọc không bao giờ vào lời đưa cho đầu não. Không đổi gì trên Drive hay trong kho.
"""
import datetime
import difflib
import json
import os
import re

from . import phien_ban as pb, tai_lieu
from .phien_ban import doc_dong, sha256, trang_thai  # noqa: F401  (dùng ở kiểm thử và công cụ diễn tập qua tri_thuc)

TOI_DA_CHU = 3500             # số ký tự chữ của một phiên bản đưa cho đầu não
TOI_DA_KHAC = 40              # số dòng khác nhau giữa hai phiên bản
TOI_DA_HO_SO = 4              # số tài liệu trong một lần hỏi
TOI_DA_BAN = 6                # số phiên bản gần nhất của một tài liệu đưa cho đầu não
TEN_TT = {'dang-lam': 'Đang làm', 'cho-duyet': 'Chờ duyệt', 'da-xong': 'Đã xong (chưa phải đã duyệt)', 'da-duyet': 'Đã duyệt',
          'ngoai-ngan': 'Nằm ngoài ba ngăn', '': 'Không thuộc ngăn nào trên Drive', 'da-rut': 'Đã bị rút khỏi ngăn đã duyệt (không còn là bản đã duyệt)',
          'sua-sau-duyet': 'Đã bị sửa sau khi duyệt, chưa được xác nhận duyệt lại (KHÔNG phải bản đã duyệt)',
          'ngoai-drive': 'Không có trạng thái duyệt (không phải tài liệu trong các ngăn Google Drive)'}
LY_DO_RUT = {'chuyen': 'bị chuyển ra khỏi ngăn đã duyệt', 'xoa': 'không còn trên Drive (bị xoá hay chuyển ra khỏi các thư mục đã chọn)'}
_SO = re.compile(r'\d[\d.,]*\s*(?:đ\b|đồng|vnđ|vnd|/kg|kg\b|tấn|%)|tổng|thành tiền|đơn giá', re.I)
_TRANG_THAI = re.compile(r'duyệt|đang làm|đã xong|mới nhất|hiệu lực', re.I)
_PHU_DINH = re.compile(r'\b(?:không|chưa)\b', re.I)      # câu nói tài liệu không ghi, hay chưa phải đã duyệt: không khẳng định trạng thái nào
_CAU = re.compile(r'(?<=[.!?])\s+|\n+')
# cụm hỏi (đã bỏ dấu) không phải tên tài liệu: bỏ trước khi tìm trong sổ
CUM_HOI = ('bao nhieu', 'hien la', 'hien nay', 'hien gio', 'ban truoc', 'lan truoc', 'truoc day', 'so sanh', 'tong hop', 'gan day', 'con thieu', 'thong tin',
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
    return nguoi is None or tai_lieu.quyen(nguoi, d) == 'thang'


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


def _ngoai_drive(d):
    """Tài liệu không đến từ Google Drive của công ty (không có sổ phiên bản, không có trạng thái duyệt): (nó từ đâu tới Host, nơi viết cho người đọc).
    File Drive thì ('', '')."""
    k, chu = d.get('khu'), d.get('chu') or ''
    if k == 'drive':
        return '', ''
    phan = os.path.normpath(d['duong']).split(os.sep)
    if k == 'rieng' and len(phan) > 2:
        con = '/'.join(phan[2:-1])
        if phan[2].lower() == 'google-drive':
            return ('bản Google Drive cá nhân của bàn %s, Bàn Việc kéo về máy rồi đồng bộ lên Host, không phải Drive công ty' % chu,
                    'Máy bàn %s: %s' % (chu, con))
        return 'bản đồng bộ từ máy của bàn %s qua Bàn Việc, không phải Google Drive' % chu, 'Máy bàn %s: %s' % (chu, con or '(thư mục làm việc)')
    if k == 'chung':
        return 'thư mục Chung trên Host, không phải Google Drive', 'Host: ' + d['thu_muc']
    if k == 'chia':
        return 'mục Drive được chia sẻ cho bàn, bản Host giữ, không có sổ phiên bản', tai_lieu.thu_muc_xem(d)
    return 'lưu trữ trên Host, không phải Google Drive', 'Host: ' + d['thu_muc']


def _muc(kho, i, d, v, truoc, nguoi):
    dong = doc_dong(os.path.join(kho, v['tep']))
    o = v['o'][-1]
    tt = o['tt']
    if tt == 'da-duyet':                      # còn nằm ở ngăn đã duyệt: đã bị rút (bị xoá, bị kéo ra), là bản đã duyệt, hay chỉ là bản sửa sau khi duyệt
        tt = 'da-rut' if v.get('rut') else 'da-duyet' if v.get('duyet_luc') is not None else 'sua-sau-duyet'
    ngoai, noi = _ngoai_drive(d) if not v['fid'] else ('', '')
    if ngoai:                                 # đồng bộ từ máy nhân sự qua Bàn Việc, thư mục Chung...: không bao giờ có trạng thái duyệt
        tt = 'ngoai-drive'
    return {'ma': 'N%d' % i, 'ten': _ten(o, v, d), 'fid': v['fid'], 'n': v['n'], 'tong': v['tong'], 'duong': v['tep'], 'drive': noi or _xem(o, d), 'ngoai': ngoai,
            'trang_thai': tt, 'lich': [(x['tu'], x['tt'], _xem(x, d), _ten(x, v, d)) for x in v['o']], 'luc': v['luc'], 'thay': v['thay'], 'sha': v['sha'],
            'hien_tai': v['hien_tai'], 'mat': v.get('mat') or 0, 'rut': v.get('rut'), 'duyet_luc': v.get('duyet_luc'), 'bi_sua': v.get('bi_sua'),
            'khop': '', 'kieu_khop': '', 'duyet': [], 'tung_duyet': [],
            'dong': dong, 'so': dong_so(dong), 'khac': khac_nhau(truoc['dong'], dong) if truoc else [], 'cua': truoc['ma'] if truoc else '', 'nguoi': nguoi}


def bang_chung(kho, db, hoi, nguoi=None, n=TOI_DA_HO_SO):
    """Bằng chứng cho một câu hỏi: danh sách mục, mỗi mục một phiên bản (của file làm việc hay của bản đã duyệt), đánh số N1, N2...
    Mỗi mục: ma, ten, fid (File ID trên Drive), n/tong (phiên bản thứ mấy trên tổng số), duong (bản chép trong kho), drive (nơi trên Drive),
    trang_thai (ngăn ở chỗ gần nhất của phiên bản; 'da-rut' khi bản đã duyệt đã bị rút; 'sua-sau-duyet' khi phiên bản chỉ có do file bị sửa ngay trong
    ngăn đã duyệt: không phải bản đã duyệt), lich [(lúc, trạng thái, nơi, tên file)], luc (giờ sửa trên Drive), thay (lúc máy chủ nhận), sha, hien_tai,
    mat (lúc file không còn trên Drive), rut ((lúc, lý do) khi phiên bản từng là bản đã duyệt mà nay không còn), duyet_luc (lúc phiên bản được đặt vào
    ngăn đã duyệt), bi_sua ((lúc, số thứ tự bản sửa) khi bản đã duyệt này sau đó bị sửa ngay trong ngăn đã duyệt), khop/kieu_khop (bản đã duyệt: trùng phiên bản nào, theo SHA-256 hay theo chữ), duyet (mã các bản đã duyệt đang còn trùng phiên bản này),
    tung_duyet (mã các bản đã duyệt đã bị rút trùng phiên bản này), dong (chữ), so (dòng có số), khac/cua (chỗ khác với phiên bản liền trước),
    nguoi (người hỏi mà bằng chứng này dựng cho). Sổ mục lục chỉ để tìm; phiên bản, chỗ, trạng thái lấy từ sổ phiên bản."""
    k = _Kho(kho, db)
    ds, _chac = tai_lieu.tim(db, cau_tim(hoi) or hoi, n=8)
    ho = []                                   # (khoá, dòng sổ, File ID) của từng tài liệu; bản đã duyệt tìm ra thì đổi sang file làm việc của nó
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
    muc, da, ban_duyet, so_ho_so, kem = [], set(), {}, 0, []
    for khoa, d, ma in ho:
        if so_ho_so >= n or khoa in da or k.la_duyet(d, ma):
            continue                          # bản đã duyệt không chép từ file làm việc nào người hỏi đọc được: xét ở lượt sau
        bs = [v for v in k.ban(d, ma) if duoc_ban(nguoi, d, v, k.chu)]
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
        bs = [v for v in k.ban(d, ma) if duoc_ban(nguoi, d, v, k.chu)]
        if not bs:
            continue
        so_ho_so += 1
        da.add(khoa)
        truoc = None
        for v in bs:
            truoc = _muc(kho, len(muc) + 1, d, v, truoc, nguoi)
            muc.append(truoc)
    return muc


def chu_bang_chung(muc):
    """Bằng chứng viết thành chữ cho đầu não."""
    ra, theo_ma = [], {m['ma']: m for m in muc}
    for m in muc:
        if m.get('ngoai'):                    # không đến từ Google Drive: không File ID, không sổ phiên bản, không trạng thái duyệt
            dau = ['[%s] %s' % (m['ma'], m['ten']),
                   'Nguồn: %s. Không có File ID, Host chỉ giữ bản đang có của file này, không giữ các bản trước' % m['ngoai'],
                   'Bản đang có, sửa lúc %s (giờ sửa của file)' % _ngay(m['luc']),
                   'Nơi: %s' % m['drive'],
                   'Trạng thái: %s' % TEN_TT['ngoai-drive']]
            dau.append('SHA-256: %s' % m['sha'])
            dau.append('Nội dung:\n' + '\n'.join(m['dong'])[:TOI_DA_CHU])
            ra.append('\n'.join(dau))
            continue
        dau = ['[%s] %s' % (m['ma'], m['ten']),
               'Mã File ID trên Drive: %s' % (m['fid'] or 'không có (file chưa vào sổ phiên bản)'),
               'Phiên bản: %d/%d (%s), sửa trên Drive lúc %s%s' % (m['n'], m['tong'], 'bản đang có' if m['hien_tai'] else 'bản cũ', _ngay(m['luc']),
                                                                ('; máy chủ nhận lúc %s' % _ngay(m['thay'])) if m['thay'] else ''),
               'Nơi: %s' % m['drive'],
               ('Trạng thái hiện tại: %s' if m['hien_tai'] else 'Trạng thái lúc còn là bản mới nhất: %s') % TEN_TT.get(m['trang_thai'], m['trang_thai'])]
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
        'Tài liệu có dòng "Nguồn: ... không phải Google Drive" (như bản đồng bộ từ máy nhân sự qua Bàn Việc) không có trạng thái duyệt: '
        'không bao giờ nói nó đã duyệt, chờ duyệt hay đã xong, chỉ nói nguồn của nó; Host không giữ các bản trước của nó, nên khi được hỏi so với bản trước '
        'thì nói rõ không có bản trước để so, không đoán bản trước. '
        'Không tự kết luận bản nào đang có hiệu lực: được hỏi thì nói tài liệu không ghi, chỉ nêu bản mới nhất và bản đã duyệt (nếu còn) kèm mã.',
        '4. Khi so hai phiên bản, nêu từng dòng đổi: giá trị cũ, giá trị mới, kèm mã của cả hai phiên bản.',
        '5. Nêu nguồn bằng tên tài liệu, số phiên bản (ví dụ phiên bản 2/3), thời điểm và mã bằng chứng; không cần chép mã File ID hay SHA-256 '
        'trừ khi được hỏi (máy tự ghi nguồn đầy đủ bên dưới câu trả lời).',
        '6. Trả lời tiếng Việt, ngắn, chữ thường không markdown (không #, không **, không bảng), không chép lại cả tài liệu.',
        '', '=== BẰNG CHỨNG ===', chu_bang_chung(muc), '=== HẾT BẰNG CHỨNG ===', '', 'Câu hỏi: ' + ' '.join(str(hoi).split())[:500]])


def _so(s):
    """Các con số (từ 3 chữ số) trong một đoạn chữ, bỏ dấu ngăn nghìn: 1.164.000.000 → 1164000000."""
    return {re.sub(r'[.,\s]', '', x) for x in re.findall(r'\d{1,3}(?:[.,]\d{3})+|\d{3,}', s)}


def _nen(m):
    """Mọi chữ và số của một mục bằng chứng mà câu trả lời được phép nhắc lại."""
    return ' '.join(['\n'.join(m['dong']), m['ten'], m['fid'], m['sha'], _ngay(m['luc']), _ngay(m['thay']), _ngay(m['mat']),
                     _ngay(m['rut'][0]) if m['rut'] else '', _ngay(m.get('duyet_luc')), _ngay(m['bi_sua'][0]) if m.get('bi_sua') else '']
                    + [_ngay(x[0]) + ' ' + x[3] for x in m['lich']])


def kiem(tra_loi, muc):
    """Kiểm một câu trả lời với bằng chứng, từng câu một: câu có con số, ngày hay trạng thái mà không có mã dẫn (thieu_dan); mã dẫn không có thật
    (ma_la); con số không có trong bằng chứng nào (so_khong_co); con số có ở bằng chứng khác nhưng không có trong bằng chứng câu đó dẫn (so_sai_nguon)."""
    theo_ma = {m['ma']: m for m in muc}
    t = tra_loi or ''
    dan = re.findall(r'\[(N\d+)\]', t)
    tat_ca = _so(' '.join(_nen(m) for m in muc))
    khong_co, sai, thieu = set(), set(), []
    for cau in _CAU.split(t):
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
    return {'hop_le': bool(dan) and not la and not khong_co and not sai and not thieu, 'dan': sorted(set(dan), key=lambda x: int(x[1:])),
            'ma_la': la, 'so_khong_co': sorted(khong_co), 'so_sai_nguon': sorted(sai), 'thieu_dan': thieu}


def nguon(muc, dan):
    """Nguồn máy ghi cho các mã câu trả lời đã dẫn: tài liệu, phiên bản, File ID, thời điểm, nơi, trạng thái. Không do đầu não viết."""
    theo_ma = {m['ma']: m for m in muc}
    ra = []
    for x in dan:
        m = theo_ma.get(x)
        if m and m.get('ngoai'):
            ra.append('[%s] %s, bản đang có, không phải file Google Drive (%s), sửa lúc %s, %s, %s' % (
                m['ma'], m['ten'], m['ngoai'], _ngay(m['luc']), m['drive'], TEN_TT['ngoai-drive']))
        elif m:
            ra.append('[%s] %s, phiên bản %d/%d%s, File ID %s, sửa trên Drive %s, %s, %s%s%s%s' % (
                m['ma'], m['ten'], m['n'], m['tong'], '' if m['hien_tai'] else ' (bản cũ)', m['fid'] or 'không có', _ngay(m['luc']), m['drive'],
                TEN_TT.get(m['trang_thai'], m['trang_thai']), (', trùng nội dung [%s]' % m['khop']) if m['khop'] else '',
                (', rút lúc %s' % _ngay(m['rut'][0])) if m['rut'] else '', (', không còn trên Drive từ %s' % _ngay(m['mat'])) if m['mat'] else '')
                + ((', bị sửa trong ngăn đã duyệt lúc %s, chưa được duyệt lại' % _ngay(m['bi_sua'][0])) if m.get('bi_sua') and not m['rut'] else ''))
    return ra


def lan_keo(kho):
    """Lượt kéo Drive gần nhất của phòng Tài Liệu Drive: (lúc, mã thoát), hay (0, None) khi chưa kéo lần nào. Bằng chứng chỉ đúng tới lúc đó."""
    try:
        with open(os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO), encoding='utf-8') as f:
            lan = json.load(f).get('lan') or {}
        return float(lan.get('luc') or 0), lan.get('ma')
    except (OSError, ValueError, AttributeError, TypeError):
        return 0, None


def hoi(kho, db, cau, nghi, nguoi=None, muc=None):
    """Trả lời một câu hỏi. nghi(lời) -> (câu trả lời, lỗi): đầu não không công cụ (tro_ly.dau_nao_nghi(..., doc_kho=False)).
    muc: bằng chứng đã dựng sẵn cho đúng người hỏi này (không có thì dựng); bằng chứng dựng cho người khác thì không gọi đầu não.
    Không có bằng chứng thì không gọi đầu não. Trả về {'tra_loi', 'loi', 'bang_chung': [mục gọn], 'kiem', 'nguon': [dòng nguồn máy ghi cho các mã
    đã dẫn], 'keo': (lúc, mã thoát) của lượt kéo Drive gần nhất}."""
    muc = bang_chung(kho, db, cau, nguoi) if muc is None else muc
    keo = lan_keo(kho)
    if any(m.get('nguoi') != nguoi for m in muc):
        return {'tra_loi': '', 'loi': 'Bằng chứng không dựng cho đúng người hỏi nên không gửi cho đầu não.', 'bang_chung': [], 'kiem': kiem('', []), 'nguon': [], 'keo': keo}
    gon = [dict({x: m[x] for x in ('ma', 'ten', 'fid', 'n', 'tong', 'drive', 'ngoai', 'trang_thai', 'sha', 'hien_tai', 'khop', 'duyet', 'tung_duyet')},
                luc=_ngay(m['luc']), thay=_ngay(m['thay']), mat=_ngay(m['mat']), rut=_ngay(m['rut'][0]) if m['rut'] else '') for m in muc]
    if not muc:
        return {'tra_loi': 'Không tìm thấy tài liệu nào bạn được đọc khớp với câu hỏi.', 'loi': '', 'bang_chung': [], 'kiem': kiem('', []), 'nguon': [], 'keo': keo}
    tra_loi, loi = nghi(loi_hoi(cau, muc))
    tra_loi = (tra_loi or '').strip()
    k = kiem(tra_loi, muc)
    return {'tra_loi': tra_loi, 'loi': loi, 'bang_chung': gon, 'kiem': k, 'nguon': nguon(muc, k['dan']), 'keo': keo}
