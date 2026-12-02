# -*- coding: utf-8 -*-
"""Sổ phiên bản của tài liệu kéo từ Google Drive, theo mã File ID của Drive chứ không theo đường dẫn.

Phòng Tài Liệu Drive (thienkhu/phong/drive.py) gọi ghi() sau mỗi lượt liệt kê một thư mục đã chọn, và sau khi lấy riêng một file theo link.
Với từng File ID: file trong kho đổi nội dung (SHA-256) so với phiên bản cuối đã ghi thì chép một bản vào Luu-tru\\_Drive-ban\\<2 ký tự đầu
của SHA-256>\\<SHA-256><đuôi> và thêm một phiên bản; file chỉ đổi chỗ (kéo sang ngăn khác, đổi tên, đổi thư mục) thì ghi thêm một chỗ cho
phiên bản cuối, kèm trạng thái theo ngăn lúc đó. Vì vậy một ngày sửa nhiều lần vẫn giữ đủ từng bản mà các lượt kéo đã thấy (Luu-tru\\_Drive-cu\\<ngày>
chỉ giữ một bản cũ mỗi ngày cho một đường dẫn), và file đổi chỗ hay đổi tên vẫn chung một lịch sử.

Chỉ ghi vào Luu-tru\\_Drive-ban: không sửa, không xoá file nào trong Luu-tru\\_Drive, không gọi Drive. Bản đã chép không bao giờ bị xoá hay ghi
đè; cùng nội dung thì dùng lại. Bản sửa rồi sửa tiếp giữa hai lượt kéo thì lượt kéo không thấy nên không có: độ mịn là nhịp kéo.

Sổ: Luu-tru\\_Drive-ban\\so.json
  {"v": 1, "tep": {"<File ID>": {"mat": 0 hay lúc lượt liệt kê không còn thấy file, "kt": [cỡ, giờ sửa, đường dẫn trong kho] lúc băm gần nhất,
   "ban": [{"n": 1, "sha": SHA-256 của file, "sha_chu": SHA-256 của chữ bên trong ("" khi không có chữ), "luc": giờ sửa trên Drive,
            "thay": lúc máy chủ thấy, "tep": bản chép (đường dẫn trong kho), "ten": tên file lúc đó,
            "o": [{"tu": lúc thấy ở chỗ này, "drive": "<thư mục ở kho>/<đường dẫn trên Drive>", "kho": đường dẫn trong kho, "tt": trạng thái}]}]}}}
"""
import hashlib
import html
import os
import re
import shutil
import threading
import zipfile

from . import drive_nhac, ghi_an_toan as gat, tai_lieu

GOC_BAN = '_Drive-ban'
SO = 'so.json'
TOI_DA_DONG = 400
MAT_TOI_THIEU, MAT_TI_LE = 20, 0.2       # như RUT_TOI_THIEU, RUT_TI_LE của phòng Tài Liệu Drive
_MA = re.compile(r'^[A-Za-z0-9_\-]{10,100}$')
_NGAN_TT = {'1_DangLam': 'dang-lam', '2_ChoDuyet': 'cho-duyet', '3_DaXong': 'da-xong'}
_khoa = threading.Lock()


def goc(kho):
    return os.path.join(kho, tai_lieu.LUU_TRU, GOC_BAN)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for k in iter(lambda: f.read(1 << 20), b''):
            h.update(k)
    return h.hexdigest()


def trang_thai(duong):
    """Trạng thái của một file Drive theo ngăn chứa nó: 'da-duyet', 'dang-lam', 'cho-duyet', 'da-xong', 'ngoai-ngan', hoặc '' khi không thuộc khuôn
    01_LamViec_NhanSu\\<bàn>\\1_DangLam | 2_ChoDuyet | 3_DaXong và 02_BaoCao_DaDuyet (thienkhu/drive_nhac.py). Chỉ 02_BaoCao_DaDuyet là đã duyệt."""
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
    return doc_dong_kem(p)[0]


def doc_dong_kem(p):
    """(các dòng chữ, '' hay câu "Chỉ đọc một phần: ..."): tài liệu dài hơn TOI_DA_DONG dòng, PDF dài hơn số trang được đọc, chữ quá dài
    (tai_lieu.doc_chu_kem). Ai dùng các dòng này để kết luận "thiếu" thì phải xét câu đó trước."""
    if p.lower().endswith('.docx'):
        try:
            with zipfile.ZipFile(p) as z:
                x = z.read('word/document.xml').decode('utf-8', 'replace')
            dong = [html.unescape(''.join(re.findall(r'<w:t(?:\s[^>]*)?>([^<]*)</w:t>', d))).strip() for d in re.findall(r'<w:p[\s>].*?</w:p>', x, re.S)]
            dong = [d for d in dong if d]
            if dong:
                return dong[:TOI_DA_DONG], ('Chỉ đọc một phần: %d/%d đoạn đầu' % (TOI_DA_DONG, len(dong)) if len(dong) > TOI_DA_DONG else '')
        except (OSError, KeyError, zipfile.BadZipFile):
            pass
    chu, mp = tai_lieu.doc_chu_kem(p, zip_truoc=False)      # giữ bộ đọc cũ: sha_chu các bản đã ghi tính theo nó (tai_lieu.doc_chu_kem)
    dong = [d.strip() for d in chu.splitlines() if d.strip()]
    if len(dong) > TOI_DA_DONG and not mp:
        mp = 'Chỉ đọc một phần: %d/%d dòng đầu' % (TOI_DA_DONG, len(dong))
    return dong[:TOI_DA_DONG], mp


def sha_chu(p):
    """SHA-256 của chữ bên trong (các dòng nối bằng xuống dòng): hai bản xuất .docx của cùng một nội dung Google Docs có thể khác byte, chữ thì như nhau."""
    dong = doc_dong(p)
    return hashlib.sha256('\n'.join(dong).encode('utf-8')).hexdigest() if dong else ''


def doc(kho):
    """Sổ phiên bản, hay sổ rỗng khi chưa có hoặc hỏng (sổ hỏng thì lượt ghi kế tiếp không ghi đè: xem ghi)."""
    try:
        j, _ = gat.doc_json(os.path.join(goc(kho), SO), kiem=lambda j: isinstance(j, dict) and isinstance(j.get('tep'), dict))
    except OSError:
        return {'v': 1, 'tep': {}}
    return j if j is not None else {'v': 1, 'tep': {}}


def _ghi_so(kho, so):
    os.makedirs(goc(kho), exist_ok=True)
    gat.ghi_json(os.path.join(goc(kho), SO), so, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)


def _chep(kho, p, sha):
    """Chép file p vào kho bản theo nội dung; đã có bản cùng SHA-256 thì dùng lại. Trả về đường dẫn trong kho, hay None khi file vừa đổi giữa chừng."""
    duoi = os.path.splitext(p)[1].lower()[:10]
    duoi = duoi if re.fullmatch(r'\.[a-z0-9]{1,9}', duoi) else ''
    den = os.path.join(goc(kho), sha[:2], sha + duoi)
    if os.path.isfile(den) and sha256(den) == sha:
        return os.path.relpath(den, kho)
    os.makedirs(os.path.dirname(den), exist_ok=True)
    tam = gat.ten_tam(den)
    shutil.copy2(p, tam)
    if sha256(tam) != sha:            # rclone vừa thay file trong lúc chép: bỏ, lượt sau ghi
        gat._xoa(tam)                 # copy2 chép cả cờ chỉ đọc của nguồn
        return None
    gat.thay_tam(tam, den)
    return os.path.relpath(den, kho)


def ghi(kho, ds, now, dich=None, ep=False):
    """Ghi một lượt thấy. ds: {File ID: (đường dẫn trong kho hay None khi file chưa về, "<thư mục ở kho>/<đường dẫn trên Drive>")}.
    dich: ds là trọn danh sách của thư mục đã chọn này ("<thư mục ở kho>", hay "<thư mục ở kho>/<bàn>" với thư mục bàn kéo theo mã), nên File ID nào
    lần trước ở đó mà nay không có thì ghi là mất (không xoá gì); trừ khi Drive
    trả về rỗng, hay số file mất từ MAT_TOI_THIEU trở lên và chiếm từ MAT_TI_LE số file (có thể tài khoản mất quyền): khi đó chỉ ghi là mất khi ep
    (người điều hành đã bấm Rút theo Drive), cùng một luật với việc rút file của phòng Tài Liệu Drive.
    Trả về (số phiên bản mới, số lần đổi chỗ)."""
    with _khoa:
        p_so = os.path.join(goc(kho), SO)
        so = doc(kho)
        if os.path.isfile(p_so) and not so['tep']:
            try:
                if os.path.getsize(p_so) > 40:
                    raise ValueError('sổ phiên bản đọc không được: không ghi đè')
            except OSError:
                pass
        moi = doi = 0
        for ma, (rel, dr) in ds.items():
            if not _MA.match(str(ma)):
                continue
            t = so['tep'].setdefault(ma, {'mat': 0, 'kt': None, 'ban': []})
            if t.get('mat'):
                t['mat'], doi = 0, doi + 1
            if not rel:
                continue
            p = os.path.join(kho, rel)
            try:
                st = os.stat(p)
            except OSError:
                continue
            kt = [st.st_size, round(st.st_mtime, 3), os.path.normcase(rel)]
            tt, cuoi = trang_thai(dr), (t['ban'][-1] if t['ban'] else None)
            cho = {'tu': int(now), 'drive': dr, 'kho': rel, 'tt': tt}
            if cuoi is None or t.get('kt') != kt:
                sha = sha256(p)
                if cuoi is None or sha != cuoi['sha']:
                    tep = _chep(kho, p, sha)
                    if tep:
                        t['ban'].append({'n': len(t['ban']) + 1, 'sha': sha, 'sha_chu': sha_chu(p), 'luc': st.st_mtime, 'thay': int(now), 'tep': tep,
                                         'ten': os.path.basename(rel), 'o': [cho]})
                        t['kt'], moi = kt, moi + 1
                    continue
                t['kt'] = kt
            o = cuoi['o'][-1]
            if (o['drive'], os.path.normcase(o['kho']), o['tt']) != (dr, os.path.normcase(rel), tt):
                cuoi['o'].append(cho)
                doi += 1
        if dich:
            pv = dich.split('/')
            vang = [t for ma, t in so['tep'].items() if ma not in ds and not t.get('mat') and t['ban'] and t['ban'][-1]['o'][-1]['drive'].split('/')[:len(pv)] == pv]
            nhieu = bool(vang) and (not ds or (len(vang) >= MAT_TOI_THIEU and len(vang) >= MAT_TI_LE * (len(vang) + len(ds))))
            if ep or not nhieu:              # Drive trả về rỗng hay mất nhiều bất thường: chưa ghi là mất, như phòng Tài Liệu Drive chưa rút file nào
                for t in vang:
                    t['mat'], doi = int(now), doi + 1
        if moi or doi or not os.path.isfile(p_so):
            _ghi_so(kho, so)
        return moi, doi


def theo_kho(so):
    """{đường dẫn trong kho (normcase): File ID} theo chỗ gần nhất của từng file còn trên Drive."""
    ra = {}
    for ma, t in so['tep'].items():
        if t.get('ban') and not t.get('mat'):
            ra[os.path.normcase(t['ban'][-1]['o'][-1]['kho'])] = ma
    return ra


def moi_cho(so):
    """{đường dẫn trong kho (normcase): File ID} của mọi chỗ file từng nằm, chỗ thấy sau ghi đè chỗ thấy trước. Sổ mục lục quét lại mỗi phút nên có lúc
    còn dòng của chỗ cũ (file vừa đổi tên, chuyển thư mục, bị rút): nhờ bảng này dòng đó vẫn về đúng File ID, và lịch sử trong sổ phiên bản cho biết
    bản nào mới nhất."""
    ra = []
    for ma, t in so['tep'].items():
        for v in t.get('ban') or []:
            ra += [(o['tu'], os.path.normcase(o['kho']), ma) for o in v['o']]
    return {k: ma for _tu, k, ma in sorted(ra)}


def ban_dung(kho, v):
    """Bản chép của phiên bản v còn nguyên không (SHA-256 khớp sổ). Hỏng hay mất thì không dùng làm bằng chứng."""
    p = os.path.join(kho, v.get('tep') or '')
    try:
        return bool(v.get('tep')) and os.path.isfile(p) and sha256(p) == v['sha']
    except OSError:
        return False
