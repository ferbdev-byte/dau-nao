# -*- coding: utf-8 -*-
"""Kho tri thức: trả lời câu hỏi về tài liệu của công ty bằng bằng chứng, có dẫn nguồn và đúng phiên bản.

Không huấn luyện gì, không đổi trọng số mô hình nào. Chỉ mục là sổ mục lục sẵn có (thienkhu/tai_lieu.py); phiên bản là những bản phòng
Tài Liệu Drive (thienkhu/phong/drive.py) đã giữ: bản đang có trong Luu-tru\\_Drive\\<thư mục>\\..., các bản bị thay trong
Luu-tru\\_Drive-cu\\<ngày>\\<thư mục>\\... (cùng đường dẫn). Trạng thái lấy từ ngăn trên Drive theo khuôn của thienkhu/drive_nhac.py:
01_LamViec_NhanSu\\<bàn>\\1_DangLam | 2_ChoDuyet | 3_DaXong, và 02_BaoCao_DaDuyet (chỉ ở đây mới là đã duyệt). Bản đã duyệt nào trùng nội
dung (SHA-256) với một phiên bản của file làm việc thì ghi rõ là bản đó; máy không tự suy ra bản nào đang có hiệu lực.

Một câu hỏi đi như sau: tìm tài liệu trong sổ, chỉ lấy tài liệu người hỏi được đọc (tai_lieu.quyen) → mọi phiên bản của từng tài liệu,
trạng thái, thời điểm, SHA-256, chữ bên trong, các dòng có số tiền, chỗ khác nhau giữa hai phiên bản liền nhau → bằng chứng đánh số [N1], [N2]...
→ đầu não không công cụ, không đọc kho, chỉ trả lời từ bằng chứng, mỗi ý kèm mã bằng chứng → máy kiểm câu trả lời: mã dẫn có thật,
mỗi con số có trong bằng chứng. Tài liệu người hỏi không được đọc không bao giờ vào lời đưa cho đầu não.
"""
import datetime
import difflib
import hashlib
import html
import os
import re
import zipfile

from . import drive_nhac, tai_lieu

CU = '_Drive-cu'
TOI_DA_DONG = 400             # số dòng chữ đọc từ một phiên bản
TOI_DA_CHU = 3500             # số ký tự chữ của một phiên bản đưa cho đầu não
TOI_DA_KHAC = 40              # số dòng khác nhau giữa hai phiên bản
TOI_DA_HO_SO = 4              # số tài liệu (kể cả các phiên bản của nó) trong một lần hỏi
TEN_TT = {'dang-lam': 'Đang làm', 'cho-duyet': 'Chờ duyệt', 'da-xong': 'Đã xong (chưa phải đã duyệt)', 'da-duyet': 'Đã duyệt',
          'ngoai-ngan': 'Nằm ngoài ba ngăn', '': 'Không thuộc ngăn nào trên Drive'}
_NGAN_TT = {'1_DangLam': 'dang-lam', '2_ChoDuyet': 'cho-duyet', '3_DaXong': 'da-xong'}
_SO = re.compile(r'\d[\d.,]*\s*(?:đ\b|đồng|vnđ|vnd|/kg|kg\b|tấn|%)|tổng|thành tiền|đơn giá', re.I)
# cụm hỏi (đã bỏ dấu) không phải tên tài liệu: bỏ trước khi tìm trong sổ
CUM_HOI = ('bao nhieu', 'moi nhat', 'gan nhat', 'thay doi', 'noi dung', 'duoc duyet', 'da duyet', 'thoi diem', 'phien ban', 'o dau', 'la gi',
           'nhu the nao', 'bang chung', 'nguon thong tin', 'nguon', 'ban cu', 'ban moi', 'ban nao', 'khac gi', 'so voi', 'hien tai', 'truoc do', 'cu',
           'nao', 'nhung', 'la', 'gi', 'co', 'khong', 'cua', 've', 'tai lieu', 'tung', 'chua', 'duyet', 'duoc', 'da', 'ban', 'va', 'giua')


def _ngay(t):
    return datetime.datetime.fromtimestamp(t).strftime('%d/%m/%Y %H:%M')


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for k in iter(lambda: f.read(1 << 20), b''):
            h.update(k)
    return h.hexdigest()


def trang_thai(duong):
    """Trạng thái của một file Drive theo ngăn chứa nó: 'da-duyet', 'dang-lam', 'cho-duyet', 'da-xong', 'ngoai-ngan', hoặc '' khi không thuộc khuôn."""
    phan = [p for p in str(duong).replace('\\', '/').split('/') if p]
    gon = [drive_nhac._gon(p) for p in phan]
    if drive_nhac._gon(drive_nhac.DUYET) in gon:
        return 'da-duyet'
    if drive_nhac._gon(drive_nhac.LAM) in gon:
        i = gon.index(drive_nhac._gon(drive_nhac.LAM))
        ngan = phan[i + 2] if len(phan) > i + 3 else ''         # 01_LamViec_NhanSu/<bàn>/<ngăn>/.../<file>
        return _NGAN_TT.get(ngan, 'ngoai-ngan')
    return ''


def doc_dong(p):
    """Các dòng chữ của một tài liệu, giữ xuống dòng để so hai phiên bản: Word theo từng đoạn; loại khác theo bộ đọc của sổ mục lục."""
    if p.lower().endswith('.docx'):
        try:
            with zipfile.ZipFile(p) as z:
                x = z.read('word/document.xml').decode('utf-8', 'replace')
            dong = [html.unescape(''.join(re.findall(r'<w:t(?:\s[^>]*)?>([^<]*)</w:t>', d))).strip() for d in re.findall(r'<w:p[\s>].*?</w:p>', x, re.S)]
            dong = [d for d in dong if d]
            if dong:
                return dong[:TOI_DA_DONG]
        except (OSError, KeyError, zipfile.BadZipFile):
            pass
    return [d.strip() for d in tai_lieu.doc_chu(p).splitlines() if d.strip()][:TOI_DA_DONG]


def phien_ban(kho, duong):
    """Mọi phiên bản máy chủ đang giữ của một file Drive (đường dẫn trong kho, dạng Luu-tru\\_Drive\\<thư mục>\\...), cũ trước:
    [{'duong', 'luc' (giờ sửa trên Drive), 'sha', 'hien_tai', 'thay' (ngày bị thay, bản cũ)}]. File ngoài Luu-tru\\_Drive: chỉ bản đang có."""
    rel = os.path.normpath(duong)
    phan = rel.split(os.sep)
    ra = []
    if len(phan) > 2 and phan[0].lower() == tai_lieu.LUU_TRU.lower() and phan[1] == tai_lieu.DRIVE_GOC:
        sau = os.path.join(*phan[2:])
        goc_cu = os.path.join(kho, tai_lieu.LUU_TRU, CU)
        for ngay in sorted(os.listdir(goc_cu)) if os.path.isdir(goc_cu) else []:
            p = os.path.join(goc_cu, ngay, sau)
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}', ngay) and os.path.isfile(p):
                ra.append({'duong': os.path.relpath(p, kho), 'luc': os.path.getmtime(p), 'sha': sha256(p), 'hien_tai': False, 'thay': ngay})
    p = os.path.join(kho, rel)
    if os.path.isfile(p):
        ra.append({'duong': rel, 'luc': os.path.getmtime(p), 'sha': sha256(p), 'hien_tai': True, 'thay': ''})
    bo, gon = set(), []
    for v in sorted(ra, key=lambda v: (v['luc'], v['hien_tai'])):
        if v['sha'] not in bo:                 # hai ngày cùng giữ một nội dung: một phiên bản
            bo.add(v['sha'])
            gon.append(v)
    return gon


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


def _dong_drive(db):
    """Mọi tài liệu Drive trong sổ."""
    c = tai_lieu.mo(db)
    try:
        return [tai_lieu._dong(r) for r in c.execute('SELECT ' + tai_lieu.COT + " FROM tl WHERE khu='drive'").fetchall()]
    finally:
        c.close()


def _ban_duyet(kho, drive):
    """Các file trong ngăn đã duyệt: {sha256: [dòng sổ]}."""
    ra = {}
    for d in drive:
        p = os.path.join(kho, d['duong'])
        if trang_thai(d['duong']) == 'da-duyet' and os.path.isfile(p):
            ra.setdefault(sha256(p), []).append(d)
    return ra


def _file_lam(kho, drive, b, nguoi):
    """File làm việc mà bản đã duyệt `b` được chép từ đó: cùng tên file và một phiên bản của nó trùng SHA-256 với `b`. Không có, hay người hỏi
    không được đọc file làm việc đó, thì None. Chỉ nối theo tên file và nội dung, không bao giờ theo tên đối tác."""
    sha = sha256(os.path.join(kho, b['duong']))
    for d in drive:
        if d['ten'] == b['ten'] and trang_thai(d['duong']) not in ('da-duyet', '') and duoc_doc(nguoi, d) \
                and any(v['sha'] == sha for v in phien_ban(kho, d['duong'])):
            return d
    return None


def bang_chung(kho, db, hoi, nguoi=None, n=TOI_DA_HO_SO):
    """Bằng chứng cho một câu hỏi: danh sách mục, mỗi mục một phiên bản hay một bản đã duyệt, đánh số N1, N2...
    Mỗi mục: ma, ten, duong (trong kho), drive (đường dẫn trên Drive), trang_thai, luc, sha, hien_tai, thay, khop (mã phiên bản cùng nội dung),
    dong (chữ), so (dòng có số), khac (so với phiên bản liền trước: [(dấu, dòng)]), cua (mã phiên bản liền trước)."""
    ds, _chac = tai_lieu.tim(db, cau_tim(hoi) or hoi, n=8)
    ds = [d for d in ds if duoc_doc(nguoi, d)]
    drive = _dong_drive(db)
    duyet = _ban_duyet(kho, drive)
    lam = []                                  # tài liệu chính của từng hồ sơ: bản đã duyệt tìm ra thì đổi sang file làm việc nó được chép từ đó
    for d in ds:
        if d['khu'] == 'drive' and trang_thai(d['duong']) == 'da-duyet':
            d = _file_lam(kho, drive, d, nguoi) or d
        if d['duong'] not in [x['duong'] for x in lam]:
            lam.append(d)
    ds = lam
    muc, da, so_ho_so = [], set(), 0
    for d in ds:
        if so_ho_so >= n or d['duong'] in da:
            continue
        tt = trang_thai(d['duong']) if d['khu'] == 'drive' else ''
        if tt == 'da-duyet':
            continue                         # bản đã duyệt không chép từ file làm việc nào người hỏi đọc được: xét ở lượt sau
        so_ho_so += 1
        da.add(d['duong'])
        truoc, ma_sha = None, {}
        for v in phien_ban(kho, d['duong']):
            p = os.path.join(kho, v['duong'])
            dong = doc_dong(p)
            m = {'ma': 'N%d' % (len(muc) + 1), 'ten': d['ten'], 'duong': v['duong'], 'drive': tai_lieu.thu_muc_xem(d), 'trang_thai': tt,
                 'luc': v['luc'], 'sha': v['sha'], 'hien_tai': v['hien_tai'], 'thay': v['thay'], 'khop': '', 'dong': dong, 'so': dong_so(dong),
                 'khac': khac_nhau(truoc['dong'], dong) if truoc else [], 'cua': truoc['ma'] if truoc else ''}
            if not v['hien_tai']:
                m['trang_thai'] = ''           # bản cũ: ngăn của nó lúc đó không biết chắc (file có thể đã được kéo sang ngăn khác)
            muc.append(m)
            ma_sha[v['sha']] = m['ma']
            truoc = m
        for sha, ma in ma_sha.items():
            for b in duyet.get(sha, []):
                if b['duong'] in da or not duoc_doc(nguoi, b):
                    continue
                da.add(b['duong'])
                p = os.path.join(kho, b['duong'])
                dong = doc_dong(p)
                muc.append({'ma': 'N%d' % (len(muc) + 1), 'ten': b['ten'], 'duong': b['duong'], 'drive': tai_lieu.thu_muc_xem(b), 'trang_thai': 'da-duyet',
                            'luc': os.path.getmtime(p), 'sha': sha, 'hien_tai': True, 'thay': '', 'khop': ma, 'dong': dong, 'so': dong_so(dong),
                            'khac': [], 'cua': ''})
    for d in ds:                              # bản đã duyệt không trùng phiên bản nào ở trên: một tài liệu riêng
        if so_ho_so >= n or d['duong'] in da or d['khu'] != 'drive' or trang_thai(d['duong']) != 'da-duyet':
            continue
        so_ho_so += 1
        da.add(d['duong'])
        p = os.path.join(kho, d['duong'])
        dong = doc_dong(p)
        muc.append({'ma': 'N%d' % (len(muc) + 1), 'ten': d['ten'], 'duong': d['duong'], 'drive': tai_lieu.thu_muc_xem(d), 'trang_thai': 'da-duyet',
                    'luc': os.path.getmtime(p), 'sha': sha256(p), 'hien_tai': True, 'thay': '', 'khop': '', 'dong': dong, 'so': dong_so(dong), 'khac': [], 'cua': ''})
    return muc


def chu_bang_chung(muc):
    """Bằng chứng viết thành chữ cho đầu não."""
    ra = []
    for m in muc:
        dau = ['[%s] %s' % (m['ma'], m['ten']),
               'Nơi: %s' % m['drive'],
               'Phiên bản: %s, sửa lúc %s%s' % ('bản đang có' if m['hien_tai'] else 'bản cũ', _ngay(m['luc']),
                                                (', bị thay ngày %s' % m['thay']) if m['thay'] else ''),
               'Trạng thái: %s' % (TEN_TT.get(m['trang_thai'], m['trang_thai']) if m['hien_tai'] else 'bản cũ, ngăn lúc đó không ghi lại'),
               'SHA-256: %s' % m['sha']]
        if m['khop']:
            dau.append('Nội dung trùng hệt (cùng SHA-256) phiên bản [%s]' % m['khop'])
        chu = '\n'.join(m['dong'])[:TOI_DA_CHU]
        dau.append('Nội dung:\n' + chu)
        if m['khac']:
            dau.append('Khác với phiên bản liền trước [%s]:\n' % m['cua'] + '\n'.join('%s %s' % (x, d) for x, d in m['khac']))
        ra.append('\n'.join(dau))
    return '\n\n'.join(ra)


def loi_hoi(hoi, muc):
    """Lời đưa cho đầu não: luật trả lời, bằng chứng, câu hỏi."""
    return '\n'.join([
        'Bạn là trợ lý tra cứu tài liệu của công ty. Chỉ dùng BẰNG CHỨNG bên dưới; không dùng hiểu biết riêng, không đoán.',
        'Luật:',
        '1. Mỗi câu có số liệu, ngày, trạng thái hay khẳng định về tài liệu phải kèm mã bằng chứng trong ngoặc vuông, ví dụ [N1].',
        '2. Bằng chứng không có thì nói rõ: "Không có trong tài liệu". Không suy ra con số hay điều khoản không ghi trong bằng chứng, '
        'không tự tính ra con số mới (không cộng, nhân, chia): chỉ trích đúng con số tài liệu ghi.',
        '3. "Mới nhất" là phiên bản có thời điểm sửa muộn nhất. "Đã duyệt" chỉ khi bằng chứng ghi Trạng thái: Đã duyệt; Chờ duyệt, Đang làm, '
        'Đã xong đều KHÔNG phải đã duyệt. Không tự kết luận bản nào đang có hiệu lực.',
        '4. Khi so hai phiên bản, nêu từng dòng đổi: giá trị cũ, giá trị mới, kèm mã của cả hai phiên bản.',
        '5. Nêu nguồn: tên tài liệu, nơi trên Drive, thời điểm phiên bản. Trả lời tiếng Việt, ngắn, không chép lại cả tài liệu.',
        '', '=== BẰNG CHỨNG ===', chu_bang_chung(muc), '=== HẾT BẰNG CHỨNG ===', '', 'Câu hỏi: ' + ' '.join(str(hoi).split())[:500]])


def _so(s):
    """Các con số (từ 3 chữ số) trong một đoạn chữ, bỏ dấu ngăn nghìn: 1.164.000.000 → 1164000000."""
    return {re.sub(r'[.,\s]', '', x) for x in re.findall(r'\d{1,3}(?:[.,]\d{3})+|\d{3,}', s)}


def kiem(tra_loi, muc):
    """Kiểm một câu trả lời với bằng chứng: mã dẫn có thật không, có dẫn không, con số nào không có trong bằng chứng."""
    ma = {m['ma'] for m in muc}
    dan = re.findall(r'\[(N\d+)\]', tra_loi or '')
    nen = ' '.join(['\n'.join(m['dong']) + ' ' + _ngay(m['luc']) + ' ' + m['thay'] + ' ' + m['sha'] for m in muc])
    co = _so(nen)
    con_lai = re.sub(r'\[N\d+\]|SHA-?256', ' ', tra_loi or '', flags=re.I)        # mã bằng chứng và tên thuật toán băm không phải con số
    so_la = sorted(x for x in _so(con_lai) if x not in co)
    la = sorted({x for x in dan if x not in ma})
    return {'hop_le': bool(dan) and not la and not so_la, 'dan': sorted(set(dan), key=lambda x: int(x[1:])), 'ma_la': la, 'so_khong_co': so_la}


def hoi(kho, db, cau, nghi, nguoi=None):
    """Trả lời một câu hỏi. nghi(lời) -> (câu trả lời, lỗi): đầu não không công cụ (tro_ly.dau_nao_nghi(..., doc_kho=False)).
    Trả về {'tra_loi', 'loi', 'bang_chung': [mục gọn], 'kiem'}. Không có bằng chứng thì không gọi đầu não."""
    muc = bang_chung(kho, db, cau, nguoi)
    gon = [{k: m[k] for k in ('ma', 'ten', 'drive', 'trang_thai', 'sha', 'hien_tai', 'thay', 'khop')} for m in muc]
    for g, m in zip(gon, muc):
        g['luc'] = _ngay(m['luc'])
    if not muc:
        return {'tra_loi': 'Không tìm thấy tài liệu nào bạn được đọc khớp với câu hỏi.', 'loi': '', 'bang_chung': [], 'kiem': kiem('', [])}
    tra_loi, loi = nghi(loi_hoi(cau, muc))
    tra_loi = (tra_loi or '').strip()
    return {'tra_loi': tra_loi, 'loi': loi, 'bang_chung': gon, 'kiem': kiem(tra_loi, muc)}
