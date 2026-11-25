# -*- coding: utf-8 -*-
"""Đọc chữ trong ảnh chụp và bản scan cho sổ tài liệu. Việc nặng nằm ở tiến trình thợ (ocr_tho.py); ở đây chỉ gọi, canh giờ và nhớ kết quả.

Máy không có PaddleOCR thì co() trả False và sổ chạy như cũ. Thợ treo hoặc chết thì bị dừng, lần gọi sau mở thợ mới.
Chữ đã đọc được nhớ theo SHA-256 nội dung tệp, số trang và bộ đọc (trong bộ nhớ, và trên đĩa khi máy chủ đặt NHO): cùng một bản scan nằm ở kho,
ở bản chép của sổ phiên bản, hay được hỏi lại nhiều lần thì chỉ OCR một lần.
Trên đĩa có hai ngăn: ngăn chung (thư mục NHO, đi theo bản sao lưu) cho chữ của tài liệu được chép, và ngăn kín (tệp SQLite NHO_KIN, không nơi nào
chép) cho chữ của tài liệu không được chép (máy chủ quyết qua KIN). Chữ của tài liệu kín không bao giờ được ghi vào ngăn chung."""
import collections
import errno
import hashlib
import importlib.util
import json
import os
import queue
import re
import sqlite3
import stat
import subprocess
import sys
import threading
import time

from . import ghi_an_toan as gat

DUOI_ANH = ('.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp')
TOI_DA_ANH = 25 * 1024 * 1024
GIO_NAP = 300          # giây cho lần đọc đầu (nạp mô hình, lần đầu tiên còn phải tải mô hình về)
GIO_DOC = 120          # giây cho mỗi file sau đó
TRANG_PDF = 10         # số trang đầu đọc với PDF scan: hợp đồng, biên bản scan thường dài hơn 3 trang
GIO_TRANG = 20         # giây thêm cho mỗi trang quá 3 trang (đo trên máy host 23/11/2026: EasyOCR CPU chừng 15 giây một trang A4 dày chữ)
NHO = None             # thư mục nhớ chữ OCR trên đĩa (máy chủ đặt, nằm trong Luu-tru\_Drive-ban nên sổ mục lục không quét); None: chỉ nhớ trong bộ nhớ
NHO_KIN = None         # tệp SQLite của ngăn kín (máy chủ đặt cạnh sổ mục lục trong _DAU-NAO\Nhat-ky, không nơi nào chép); None: chữ kín chỉ nhớ trong bộ nhớ
KIN = None             # hàm (đường dẫn) -> bool do máy chủ đặt: True là chữ đọc từ tệp này không được đi theo bản sao lưu; None: mọi tệp là thường
CHO_KIN = 5            # giây chờ khi ngăn kín đang bị một tiến trình khác khoá
NHO_RAM = 200          # số kết quả nhớ trong bộ nhớ
_nho = collections.OrderedDict()
_khoa_dia = threading.RLock()   # mọi việc trên hai ngăn đĩa đi qua khoá này; khác _khoa của thợ để không phải chờ một lần OCR lâu
_BANG_KIN = 'CREATE TABLE IF NOT EXISTS nho(khoa TEXT PRIMARY KEY, chu TEXT NOT NULL, da INTEGER NOT NULL)'
_DAU_SQLITE = b'SQLite format 3\x00'
GIO_RANH = 300         # thợ không có việc chừng này giây thì tự nghỉ, trả lại bộ nhớ (mô hình chiếm gần 500 MB)
THO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ocr_tho.py')
# Môi trường Python riêng cho EasyOCR tiếng Việt (app\ocr-vi, ngoài git). Có nó thì dùng nó; không thì dùng PaddleOCR cài trong Python chính.
PY_VIET = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'app', 'ocr-vi', 'Scripts', 'python.exe')


def tieng_viet():
    """Máy này có bộ đọc đúng dấu tiếng Việt không."""
    return os.path.isfile(PY_VIET)
_khoa = threading.Lock()
_tt = {'p': None, 'q': None, 'nong': False, 'co': None, 'luc': 0.0, 'canh': False}


def co():
    """Máy này có PaddleOCR không. Chỉ dò xem gói có đó không, không nạp nó vào máy chủ."""
    if tieng_viet():
        return True
    if _tt['co'] is None:
        try:
            _tt['co'] = bool(importlib.util.find_spec('paddleocr') and importlib.util.find_spec('paddle'))
        except Exception:
            _tt['co'] = False
    return _tt['co']


def _mo():
    exe = sys.executable
    if os.path.basename(exe).lower() == 'pythonw.exe':
        exe = os.path.join(os.path.dirname(exe), 'python.exe')
    may = 'paddle'
    if tieng_viet():
        exe, may = PY_VIET, 'easy'
    p = subprocess.Popen([exe, '-X', 'utf8', THO, may], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    q = queue.Queue()

    def doc_dong():
        for dong in p.stdout:
            q.put(dong)
        q.put(None)
    threading.Thread(target=doc_dong, daemon=True).start()
    _tt.update(p=p, q=q, nong=False, luc=time.time())
    if not _tt['canh']:
        _tt['canh'] = True
        threading.Thread(target=_canh_ranh, daemon=True).start()


def _canh_ranh():
    while True:
        time.sleep(30)
        with _khoa:
            if _tt['p'] is not None and time.time() - _tt['luc'] > GIO_RANH:
                dung()


def dung():
    p = _tt['p']
    _tt.update(p=None, q=None, nong=False)
    if p:
        for dong_lai in (p.kill, p.stdin.close, p.stdout.close):
            try:
                dong_lai()
            except OSError:
                pass


def doc(duong, trang=3):
    """Chữ đọc được trong một ảnh hoặc trong trang số trang đầu của PDF scan; rỗng nếu không đọc được."""
    return doc_kem(duong, trang)[0]


def doc_kem(duong, trang=3):
    """(chữ, số trang đầu thật sự đã đọc). Đọc nhiều trang mà quá giờ thì đọc lại 3 trang đầu, để một PDF dài hay một trang khó không làm mất cả
    phần đầu; khi đó số trang đã đọc là 3, để sổ báo đúng là chỉ đọc một phần. Không đọc được: ('', 0)."""
    if not co():
        return '', 0
    try:
        if os.path.getsize(duong) > TOI_DA_ANH:
            return '', 0
    except OSError:
        return '', 0
    try:
        k = _khoa_nho(duong, trang)
    except OSError:
        return '', 0
    kin = _la_kin(duong)
    x = _nho_doc(k, kin)
    if x is not None:
        return x
    chu, da = _doc(duong, trang), trang
    if chu is None and trang > 3:
        chu, da = _doc(duong, 3), 3
    if chu is None:                         # thợ không chạy được: không nhớ, lần sau đọc lại
        return '', 0
    _nho_ghi(k, (chu, da), kin=kin)         # thợ có trả lời (kể cả rỗng): nhớ, ở ngăn hợp với loại tài liệu
    return chu, da


def _la_kin(duong):
    """Chữ đọc từ tệp này có phải giữ ngoài bản sao lưu không (máy chủ quyết qua KIN; KIN ném lỗi thì coi là có). Không dùng đĩa thì không cần hỏi."""
    if not NHO or KIN is None:
        return False
    try:
        return bool(KIN(duong))
    except Exception:
        return True


def _khoa_nho(duong, trang):
    h = hashlib.sha256()
    with open(duong, 'rb') as f:
        for k in iter(lambda: f.read(1 << 20), b''):
            h.update(k)
    may = hashlib.sha256((('easy' if tieng_viet() else 'paddle') + '|' + os.path.normcase(THO)).encode('utf-8')).hexdigest()[:8]
    return '%s-%d-%s' % (h.hexdigest(), trang, may)


def _nho_doc(k, kin=False):
    """(chữ, số trang đã đọc) đã nhớ, hay None. Tìm ở bộ nhớ, rồi ngăn kín, rồi ngăn chung. Tài liệu kín (kin): chữ tìm thấy được đưa về ngăn kín
    và gỡ khỏi ngăn chung; tài liệu thường thấy chữ ở ngăn kín thì dùng, không ghi gì."""
    if k in _nho:
        _nho.move_to_end(k)
        x = _nho[k]
        if kin:
            _ve_kin(k, x)
        return x
    if not NHO:
        return None
    with _khoa_dia:
        x = _kin_doc(k)
        if x is not None:
            if kin:
                _ve_kin(k, x, co_kin=True)
        else:
            x = _chung_doc(k)
            if x is not None and kin:
                _ve_kin(k, x)
    if x is not None:
        _nho_ghi(k, x, dia=False)
    return x


def _nho_ghi(k, x, dia=True, kin=False):
    _nho[k] = x
    _nho.move_to_end(k)
    while len(_nho) > NHO_RAM:
        _nho.popitem(last=False)
    if not (dia and NHO):
        return
    if kin:                                 # chữ của tài liệu kín: chỉ ngăn kín, không bao giờ ngăn chung, kể cả tạm
        _ve_kin(k, x)
        return
    with _khoa_dia:
        try:
            if _kin_doc(k) is not None:     # cùng nội dung đã ở ngăn kín (một tài liệu kín): không đưa ra ngăn chung
                return
            p = os.path.join(NHO, k[:2], k + '.json')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            gat.ghi_json(p, {'chu': x[0], 'da': x[1]}, ma_hoa='utf-8', ensure_ascii=False)
        except OSError:
            pass


def _nho_hop_le(b):
    """(chữ, số trang) từ nội dung một tệp nhớ, hay None khi nội dung lạ, tức không đọc ra được một mục ghi được vào ngăn kín: JSON hỏng hay sai
    dạng (không phải đối tượng, thiếu chu hay da, tệp rỗng), số trang không phải số nguyên vừa SQLite (vô cực, NaN, quá lớn, chuỗi chữ), chữ không
    mã hoá được UTF-8 (contracts/ocr-nho.md mục xep, NS-2). Đường đọc và bước xếp dùng chung một nghĩa "đọc được" này."""
    try:
        j = json.loads(b.decode('utf-8'))
        x = (str(j['chu']), int(j['da']))
        x[0].encode('utf-8')
    except (ValueError, KeyError, TypeError, ArithmeticError):
        return None
    return x if -(1 << 63) <= x[1] < (1 << 63) else None


def _chung_doc(k):
    """(chữ, số trang) của khoá k ở ngăn chung, hay None: chưa có, không mở được, hay nội dung lạ (coi như chưa nhớ, không ném lỗi)."""
    try:
        with open(os.path.join(NHO, k[:2], k + '.json'), 'rb') as f:
            b = f.read()
    except OSError:
        return None
    return _nho_hop_le(b)


def _chung_xoa(k):
    """Xoá các tệp của khoá k ở ngăn chung (cả tệp ghi dở). Không xoá được thì ném OSError."""
    d = os.path.join(NHO, k[:2])
    try:
        tam_moi = [os.path.join(d, t) for t in os.listdir(d) if t.startswith(k + '.json.') and _MAU_TEP_NHO.fullmatch(t)]
    except FileNotFoundError:
        tam_moi = []
    for p in [os.path.join(d, k + '.json'), os.path.join(d, k + '.json.tam')] + tam_moi:
        try:
            os.remove(p)
        except FileNotFoundError:
            pass


def _ve_kin(k, x, co_kin=False):
    """Bảo đảm chữ của khoá k nằm ở ngăn kín (co_kin: vừa thấy ở đó), rồi mới gỡ nó khỏi ngăn chung. Không ghi kín được (chưa có NHO_KIN, đang
    khoá, đĩa hỏng, hay chữ lấy từ một tệp chung có nội dung lạ mà SQLite không nhận) thì chữ chỉ ở bộ nhớ, tệp chung (nếu có) để nguyên cho bước
    xếp trước lượt chép làm lại (bước xếp coi tệp đó là tệp hỏng)."""
    if not (NHO and NHO_KIN):
        return
    with _khoa_dia:
        try:
            if not co_kin and _kin_doc(k) is None:
                _kin_ghi(k, x)
            _chung_xoa(k)
        except (OSError, ValueError, ArithmeticError, sqlite3.Error):
            pass


def _hong_that(e):
    """Lỗi cho thấy chính tệp ngăn kín hỏng: đầu tệp không phải SQLite (_kin_mo), hay SQLite báo SQLITE_CORRUPT (11), SQLITE_NOTADB (26); lỗi không
    mang mã thì xét lời báo. Mọi lỗi khác (đang khoá, bận, chỉ đọc, đầy đĩa, lỗi đọc ghi, không mở được, quyền) không phải: không đổi tên tệp, xử
    lý như đang khoá (research R3: máy chủ không tự chuyển gì để cho qua)."""
    ma = getattr(e, 'sqlite_errorcode', None)
    if isinstance(ma, int):
        return (ma & 0xff) in (11, 26)
    s = str(e).lower()
    return 'not a database' in s or 'malformed' in s


def _kin_mo():
    """Kết nối tới tệp ngăn kín đang có. Đầu tệp không phải SQLite thì ném DatabaseError trước khi SQLite kịp đụng tệp -journal đi kèm."""
    with open(NHO_KIN, 'rb') as f:
        dau = f.read(len(_DAU_SQLITE))
    if dau and dau != _DAU_SQLITE:
        raise sqlite3.DatabaseError('file is not a database')
    return sqlite3.connect(NHO_KIN, timeout=CHO_KIN)


def _kin_doc(k):
    """(chữ, số trang) của khoá k ở ngăn kín, hay None: chưa có, chưa có tệp (không tạo tệp), đang bị khoá hay lỗi khác (coi như chưa nhớ, không
    đổi tên), hay tệp hỏng thật (tệp hỏng được đổi tên)."""
    if not (NHO and NHO_KIN):
        return None
    with _khoa_dia:
        try:
            if not os.path.isfile(NHO_KIN):
                return None
            c = _kin_mo()
            try:
                r = c.execute('SELECT chu, da FROM nho WHERE khoa = ?', (k,)).fetchone()
            finally:
                c.close()
            return (str(r[0]), int(r[1])) if r else None
        except sqlite3.DatabaseError as e:
            if _hong_that(e):
                try:
                    _kin_hong()
                except OSError:
                    pass
            return None
        except (OSError, ValueError, TypeError):
            return None


def _kin_ghi(k, x):
    """Ghi chữ của khoá k vào ngăn kín, tạo tệp khi chưa có. Tệp hỏng thật thì đổi tên rồi ghi vào tệp mới. Không ghi được (kể cả đang khoá, chỉ
    đọc, đầy đĩa: không đổi tên) thì ném OSError hay sqlite3.Error."""
    if not (NHO and NHO_KIN):
        raise OSError('chưa có ngăn kín')
    with _khoa_dia:
        for lan in range(2):
            try:
                if os.path.dirname(NHO_KIN):
                    os.makedirs(os.path.dirname(NHO_KIN), exist_ok=True)
                if not os.path.isfile(NHO_KIN) and os.path.lexists(NHO_KIN + '-journal'):
                    _kin_hong()             # tệp nhật ký lạc không có sổ: SQLite sẽ xoá nó khi tạo sổ mới, nên đổi tên trước
                c = _kin_mo() if os.path.isfile(NHO_KIN) else sqlite3.connect(NHO_KIN, timeout=CHO_KIN)
                try:
                    with c:
                        c.execute(_BANG_KIN)
                        c.execute('INSERT OR REPLACE INTO nho(khoa, chu, da) VALUES (?, ?, ?)', (k, str(x[0]), int(x[1])))
                finally:
                    c.close()
                return
            except sqlite3.DatabaseError as e:
                if lan or not _hong_that(e) or not os.path.isfile(NHO_KIN):
                    raise
                _kin_hong()


def _kin_hong():
    """Đổi tên tệp ngăn kín hỏng (và tệp -journal đi kèm) thành <NHO_KIN>-hong-<NămThángNgày-GiờPhútGiây>. Không xoá, không đè tệp hỏng trước."""
    goc = NHO_KIN + '-hong-' + time.strftime('%Y%m%d-%H%M%S')
    ten, i = goc, 1
    while os.path.lexists(ten) or os.path.lexists(ten + '-journal'):
        i += 1
        ten = '%s-%d' % (goc, i)
    for duoi in ('', '-journal'):
        if os.path.lexists(NHO_KIN + duoi):
            os.rename(NHO_KIN + duoi, ten + duoi)


# --- Xếp ngăn chung trước mỗi lượt chép. Tệp nhớ là <2 ký tự>\<khoá>.json do máy chủ ghi, cùng tệp ghi dở của nó (.json.tam cũ, hay tạm của
# ghi_an_toan <khoá>.json.<pid>.<n>.dang-ghi.tmp khi tạm nằm cạnh đích); mọi thứ khác trong NHO là tệp lạ. ---
_MAU_TEP_NHO = re.compile(r'[0-9a-f]{64}-[0-9]+-[0-9a-f]{8}\.json(?:\.tam|\.\d+\.\d+\.dang-ghi\.tmp)?')
_MAU_THU_MUC = re.compile(r'[0-9a-fA-F]{2}')


def _loi_tat(e):
    """Mục là lối tắt (symlink, junction hay reparse point khác): không đi theo, không coi là tệp nhớ."""
    try:
        if e.is_symlink() or getattr(e, 'is_junction', lambda: False)():
            return True
        return bool(getattr(e.stat(follow_symlinks=False), 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError:
        return True


def _thu_muc_nho(e):
    """Thư mục 2 ký tự thập lục phân (so không phân biệt hoa thường, như Windows) thật, không phải lối tắt."""
    return bool(_MAU_THU_MUC.fullmatch(e.name)) and not _loi_tat(e) and e.is_dir(follow_symlinks=False)


def _liet_ke():
    """Các mục của ngăn chung: ([(khoá, đường dẫn, là tệp ghi dở .tam)] của tệp nhớ, [(đường dẫn tính từ NHO viết bằng '/', đường dẫn)] của tệp
    lạ). Không đọc nội dung tệp nào, không theo lối tắt; thư mục lạ là một mục, không đi vào trong."""
    nho, la = [], []
    with os.scandir(NHO) as it:
        goc = sorted(it, key=lambda e: e.name)
    for e in goc:
        if not _thu_muc_nho(e):
            la.append((e.name, e.path))
            continue
        with os.scandir(e.path) as it:
            con = sorted(it, key=lambda f: f.name)
        for f in con:
            if (_MAU_TEP_NHO.fullmatch(f.name) and f.name[:2] == e.name.lower() and not _loi_tat(f)
                    and f.is_file(follow_symlinks=False)):
                nho.append((f.name[:f.name.index('.json')], f.path, not f.name.endswith('.json')))
            else:
                la.append((e.name + '/' + f.name, f.path))
    return nho, la


def _tep_nho_doc(p):
    """(chữ, số trang) trong một tệp nhớ; None khi tệp hỏng (nội dung lạ, xem _nho_hop_le). Tệp mang đúng mẫu tên nên vẫn là tệp nhớ, không phải
    tệp lạ (data-model.md 2a). Không mở được tệp thì ném OSError (không coi là hỏng, không xoá)."""
    with open(p, 'rb') as f:
        b = f.read()
    return _nho_hop_le(b)


def co_muc():
    """Ngăn chung có ít nhất một mục để xếp: tệp nhớ hay tệp lạ (thư mục 2 ký tự rỗng không phải mục). Không đọc nội dung tệp nào. Không xem
    được thư mục thì trả True, để bước xếp chạy và tự đi đường thất bại thì đóng."""
    if not NHO:
        return False
    with _khoa_dia:
        try:
            if not os.path.lexists(NHO):
                return False
            with os.scandir(NHO) as it:
                for e in it:
                    if not _thu_muc_nho(e):
                        return True
                    with os.scandir(e.path) as con:
                        if next(con, None) is not None:
                            return True
            return False
        except OSError:
            return True


def xep(giu_chung, noi_la=None):
    """Xếp lại ngăn chung trước một lượt chép (contracts/ocr-nho.md). giu_chung(khoá) sai thì tệp nhớ đọc được được ghi vào ngăn kín rồi mới xoá ở
    chung; tệp hỏng hay ghi dở (.tam) thì xoá. Tệp lạ không bị đọc, chuyển hay xoá: có noi_la thì dời nguyên vẹn sang noi_la\\<đường dẫn trong NHO>
    (noi_la chỉ được tạo khi có tệp lạ), không ghi đè ở đích, lỗi giữa chừng thì không dời ngược.
    Trả về {'giu', 'chuyen', 'xoa_hong', 'la', 'da_doi'}. Ném OSError hay sqlite3.Error khi không ghi được ngăn kín, không xoá được tệp phải bỏ,
    NHO_KIN là None mà có tệp phải chuyển, hay không dời được một tệp lạ; khi đó tệp chung chưa ghi kín được thì không bị xoá.
    Không ghi nhật ký, và lỗi ném ra không mang tên tệp lạ: hàm chỉ biết khoá, không biết tài liệu nào."""
    kq = {'giu': 0, 'chuyen': 0, 'xoa_hong': 0, 'la': [], 'da_doi': 0}
    if not NHO:
        return kq
    with _khoa_dia:
        if not os.path.lexists(NHO):
            return kq
        nho, la = _liet_ke()
        kq['la'] = [r for r, _ in la]
        for k, p, tam in nho:
            if giu_chung(k):
                kq['giu'] += 1
                continue
            x = None if tam else _tep_nho_doc(p)
            if x is None:
                os.remove(p)
                kq['xoa_hong'] += 1
                continue
            _kin_ghi(k, x)                  # không ghi kín được thì ném lỗi ở đây, tệp chung còn nguyên
            os.remove(p)
            kq['chuyen'] += 1
        if noi_la:
            for r, p in la:
                dich = os.path.join(noi_la, *r.split('/'))
                if os.path.lexists(dich):   # os.replace trên Windows ghi đè tệp không báo: kiểm trước
                    raise FileExistsError(errno.EEXIST, 'chỗ dời tệp lạ đã có tệp cùng tên; không ghi đè')
                try:
                    os.makedirs(os.path.dirname(dich), exist_ok=True)
                    os.replace(p, dich)
                except OSError as e:
                    raise OSError(e.errno, 'không dời được một tệp lạ khỏi thư mục nhớ chữ OCR') from None
                kq['da_doi'] += 1
    return kq


def _doc(duong, trang):
    """Một lần nhờ thợ đọc; None khi thợ quá giờ hay chết (thợ đã bị dừng, lần gọi sau mở thợ mới)."""
    with _khoa:
        try:
            if _tt['p'] is None or _tt['p'].poll() is not None:
                _mo()
            _tt['p'].stdin.write((json.dumps({'p': duong, 'trang': trang}) + '\n').encode('utf-8'))
            _tt['p'].stdin.flush()
            dong = _tt['q'].get(timeout=(GIO_DOC if _tt['nong'] else GIO_NAP) + GIO_TRANG * max(0, trang - 3))
            if dong is None:
                dung()
                return None
            _tt['nong'] = True
            _tt['luc'] = time.time()
            return str(json.loads(dong.decode('utf-8', 'replace')).get('chu') or '')
        except Exception:
            dung()
            return None
