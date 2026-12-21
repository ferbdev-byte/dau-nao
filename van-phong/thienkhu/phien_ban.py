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
  {"v": 1, "tep": {"<File ID>": {"mat": 0 hay lúc lượt liệt kê không còn thấy file, "vang": lúc không còn thấy mà chưa ghi là mất (mất nhiều bất thường; chống phá đếm), "kt": [cỡ, giờ sửa, đường dẫn trong kho] lúc băm gần nhất,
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
import time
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
            han = {'con': tai_lieu.TOI_DA_BUNG, 'cat': False}
            with zipfile.ZipFile(p) as z:
                x = tai_lieu._xml(z, 'word/document.xml', han)      # có trần: tệp nén nhỏ có thể bung ra rất lớn (B160)
            # Mỗi đoạn: từ thẻ mở <w:p đầu tiên tới </w:p> kế tiếp, như regex lười trước đây (sha_chu các bản đã ghi tính theo nó), nhưng cắt bằng
            # split và khớp trong một thẻ ([^<>]) nên chạy tuyến tính: tệp lạ có thẻ không đóng không làm treo trong lúc giữ khoá sổ.
            dong = []
            for d in x.split('</w:p>')[:-1]:
                m = re.search(r'<w:p[\s>]', d)
                if m:
                    dong.append(html.unescape(''.join(re.findall(r'<w:t(?:\s[^<>]*)?>([^<]*)</w:t>', d[m.start():]))).strip())
            dong = [d for d in dong if d]
            if dong:
                return dong[:TOI_DA_DONG], ('Chỉ đọc một phần: %d/%d đoạn đầu' % (TOI_DA_DONG, len(dong)) if len(dong) > TOI_DA_DONG
                                            else tai_lieu.MOT_PHAN_BUNG if han['cat'] else '')
        except Exception:       # tệp hỏng mọi kiểu (dòng nén hỏng ném zlib.error, có mật khẩu ném RuntimeError): đọc theo bộ đọc của sổ mục lục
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


TOI_DA_CO = 200 * 2 ** 20      # B35: tệp lớn hơn thì lượt kéo không băm, không chép: vào hàng chờ, vòng nền làm dần từng tệp
TOI_DA_MOI = 2000              # B35: số tệp mới một nhóm (<thư mục ở kho>/<bàn>) vào sổ trong một ngày; quá thì vào hàng chờ
LO_HANG = 200                  # mỗi lượt hàng chờ làm tối đa chừng này tệp thường, hay một tệp lớn


def _nhom(dr):
    return '/'.join(str(dr).split('/')[:2])


def ghi(kho, ds, now, dich=None, ep=False, bo=()):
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
        doi_hang = False
        hang = so.setdefault('hang', {})
        ngay = time.strftime('%Y-%m-%d', time.localtime(now))
        dm = so.get('dem_moi') if isinstance(so.get('dem_moi'), dict) and ngay in so['dem_moi'] else {ngay: {}}
        so['dem_moi'] = dm
        for ma, (rel, dr) in ds.items():
            if not _MA.match(str(ma)):
                continue
            t = so['tep'].setdefault(ma, {'mat': 0, 'kt': None, 'ban': []})
            if t.get('mat'):
                t['mat'], doi = 0, doi + 1
            if t.pop('vang', None):
                doi_hang = True
            if not rel:
                continue
            p = os.path.join(kho, rel)
            try:
                st = os.stat(p)
            except OSError:
                if bo and hang.pop(ma, None):        # tệp trong hàng chờ không còn trong kho: bỏ khỏi hàng (lượt kéo sau thấy lại thì xếp lại)
                    doi_hang = True
                continue
            kt = [st.st_size, round(st.st_mtime, 3), os.path.normcase(rel)]
            tt, cuoi = trang_thai(dr), (t['ban'][-1] if t['ban'] else None)
            cho = {'tu': int(now), 'drive': dr, 'kho': rel, 'tt': tt}
            if cuoi is None or t.get('kt') != kt:
                # lượt kéo: tệp quá lớn hay quá nhiều tệp mới trong ngày thì xếp hàng, không làm nghẽn lượt; bo: lý do vòng hàng chờ đang làm
                ly = ('lon' if st.st_size > TOI_DA_CO and 'lon' not in bo else
                      'nhieu' if cuoi is None and dm[ngay].get(_nhom(dr), 0) >= TOI_DA_MOI and 'nhieu' not in bo else '')
                if ly:
                    if (hang.get(ma) or [None, None, 0, ''])[:2] != [rel, dr] or hang[ma][3] != ly:
                        hang[ma], doi_hang = [rel, dr, int(now), ly], True
                    continue
                if hang.pop(ma, None):
                    doi_hang = True
                sha = sha256(p)
                if cuoi is None or sha != cuoi['sha']:
                    tep = _chep(kho, p, sha)
                    if tep:
                        t['ban'].append({'n': len(t['ban']) + 1, 'sha': sha, 'sha_chu': sha_chu(p), 'luc': st.st_mtime, 'thay': int(now), 'tep': tep,
                                         'ten': os.path.basename(rel), 'o': [cho]})
                        t['kt'], moi = kt, moi + 1
                        if cuoi is None:
                            dm[ngay][_nhom(dr)] = dm[ngay].get(_nhom(dr), 0) + 1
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
                    t.pop('vang', None)
            else:                            # vẫn đánh dấu lúc vắng (một lần) để chống phá đếm đợt xoá hàng loạt
                for t in vang:
                    if not t.get('vang'):
                        t['vang'], doi_hang = int(now), True
        if moi or doi or doi_hang or not os.path.isfile(p_so):
            _ghi_so(kho, so)
        return moi, doi


def ghi_hang(kho, now):
    """Làm một phần hàng chờ (B35): một tệp lớn, hay tối đa LO_HANG tệp xếp vì quá nhiều tệp mới trong ngày.
    Gọi từ vòng nền, không từ lượt kéo. Trả về số tệp đã làm."""
    with _khoa:
        hang = dict(doc(kho).get('hang') or {})
    lon = [(m, x) for m, x in sorted(hang.items(), key=lambda kv: kv[1][2]) if x[3] == 'lon'][:1]
    ds = lon or [(m, x) for m, x in sorted(hang.items(), key=lambda kv: kv[1][2]) if x[3] == 'nhieu'][:LO_HANG]
    if not ds:
        return 0
    ghi(kho, {m: (x[0], x[1]) for m, x in ds}, now, bo=('lon', 'nhieu') if lon else ('nhieu',))   # tệp xếp vì nhiều mà lớn thì về hàng 'lon'
    return len(ds)


def so_hang(so):
    """{'lon': số tệp lớn đang chờ, 'nhieu': số tệp chờ vì quá nhiều trong ngày}."""
    h = so.get('hang') or {}
    return {'lon': sum(1 for x in h.values() if x[3] == 'lon'), 'nhieu': sum(1 for x in h.values() if x[3] == 'nhieu')}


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


# ---------- B35: quyết định duyệt ghi ở đúng bản trong sổ (Host không ghi Drive) ----------
# Mỗi bản có thể có "duyet": [{"q": "duyet"|"tra", "ai": bàn duyệt, "luc", "sha", "ly": lý do, "phieu": mã phiếu}]; quyết định cuối là quyết định đang giữ.

def ket_qua(t):
    """Quyết định cuối của bản mới nhất một tệp (kèm 'n' là số bản), hay None khi bản mới nhất chưa ai xét."""
    b = (t or {}).get('ban') or []
    d = (b[-1].get('duyet') or []) if b else []
    return dict(d[-1], n=b[-1]['n']) if d else None


def hieu_luc(t):
    """Bản hiệu lực: bản mới nhất có quyết định cuối là duyệt; None khi chưa bản nào được duyệt."""
    for v in reversed((t or {}).get('ban') or []):
        d = v.get('duyet') or []
        if d and d[-1].get('q') == 'duyet':
            return v
    return None


def da_dung_phieu(so, phieu):
    return any(x.get('phieu') == phieu for t in so['tep'].values() for v in t.get('ban') or [] for x in v.get('duyet') or [])


def ghi_duyet(kho, ma, sha, q, ai, luc, ly, phieu):
    """Ghi một quyết định vào bản mới nhất của tệp ma. Chỉ ghi khi sha đúng là mã băm bản mới nhất và mã phiếu chưa dùng.
    Trả về '' khi ghi xong, hay câu lý do không ghi cho người duyệt."""
    with _khoa:
        so = doc(kho)
        t = so['tep'].get(ma)
        if not t or not t.get('ban'):
            return 'Máy chủ không có tệp này trong sổ phiên bản.'
        if da_dung_phieu(so, phieu):
            return 'Phiếu này máy chủ đã xét rồi.'
        cuoi = t['ban'][-1]
        if cuoi['sha'] != sha:
            return 'Tệp đã có bản mới sau lúc bạn xem. Xem lại bản mới rồi duyệt.'
        cuoi.setdefault('duyet', []).append({'q': q, 'ai': ai, 'luc': int(luc), 'sha': sha, 'ly': ly, 'phieu': phieu})
        _ghi_so(kho, so)
        return ''


def thu_duyet(kho, ma, phieu, ai, luc, phieu_thu):
    """B59: người duyệt thu hồi quyết định duyệt mang mã phiếu phieu (ghi q 'thu' vào đúng bản đó; bản ấy thôi là bản hiệu lực).
    Trả về '' khi ghi xong (hay đã ghi từ trước), hay câu lý do."""
    with _khoa:
        so = doc(kho)
        v = next((v for v in (so['tep'].get(ma) or {}).get('ban') or [] if any(x.get('phieu') == phieu for x in v.get('duyet') or [])), None)
        if v is None:
            return 'Máy chủ không thấy quyết định duyệt này trong sổ phiên bản.'
        if da_dung_phieu(so, phieu_thu):
            return ''
        v['duyet'].append({'q': 'thu', 'ai': ai, 'luc': int(luc), 'sha': v['sha'], 'ly': 'Người duyệt thu hồi', 'phieu': phieu_thu})
        _ghi_so(kho, so)
        return ''


def ban_dung(kho, v):
    """Bản chép của phiên bản v còn nguyên không (SHA-256 khớp sổ). Hỏng hay mất thì không dùng làm bằng chứng."""
    p = os.path.join(kho, v.get('tep') or '')
    try:
        return bool(v.get('tep')) and os.path.isfile(p) and sha256(p) == v['sha']
    except OSError:
        return False
