# -*- coding: utf-8 -*-
"""Bộ chuyển ghi an toàn của máy chủ: mọi lần ghi tệp đi qua đây để một lần mất điện giữa chừng không để lại tệp dở mang tên thật.

Cách làm: ghi tệp tạm, flush, fsync, (tệp quan trọng: làm bản dự phòng .bak từ bản cũ đọc được), rồi thay đích một bước bằng os.replace.
Tệp tạm của đích trong kho nằm ở <kho>/_DAU-NAO/.dang-ghi (ngoài vùng sao lưu chép, ngoài git); đích ngoài kho (bí mật, khu cách ly)
hay khác ổ thì tạm cạnh đích. Đọc tệp quan trọng qua doc_json / doc_chu: bản chính hỏng thì giữ một bản chép .hong-<giờ> và lấy .bak.

Chỉ thư viện chuẩn. Bàn Việc có bản riêng (tram/ghi_an_toan.py), không dùng chung mã. Hợp đồng: specs 023, contracts/ghi-an-toan.md.
"""
import datetime
import glob
import hashlib
import itertools
import json
import os
import re
import shutil
import stat
import threading
import time
import weakref

MAU_TAM = re.compile(r'^.+\.\d+\.\d+\.dang-ghi\.tmp$')   # mẫu duy nhất bước dọn của máy chủ dùng để nhận tệp tạm
BAK_TOI_DA = 20 * 1024 * 1024                            # bản cũ lớn hơn thì không làm .bak lần đó (báo một lần)
THU_THAY = 6                                             # Windows từ chối thay (tệp đang bị mở): thử lại, giãn cách 0,1 0,2 0,4 0,8 1,6 giây (B274)

_dem = itertools.count(1)
_khoa_dem = threading.Lock()
_CHO = {'kho': None, 'thu_muc': None}
_BAO = {'ham': None}
_da_bao = set()
_khoa_bao = threading.Lock()
_khoa_dich = weakref.WeakValueDictionary()   # khoá theo đích; hết người giữ thì tự bỏ, bảng không phình theo số tệp đã ghi
_khoa_bang = threading.Lock()


# ---------- chỗ đặt tệp tạm và nơi nhận báo ----------
def dat_cho_tam(kho, thu_muc):
    """Gọi một lần ngay sau khi máy chủ giữ được cổng: từ đó đích trong kho (cùng ổ) có tạm trong thu_muc. Thử tạo hẳn một tệp trong đó
    (thư mục có mà thiếu quyền tạo tệp vẫn là hỏng). Hỏng thì ném OSError; kho vẫn được nhớ: tạm của đích trong kho nằm cạnh đích như lúc
    chưa đặt chỗ, và bản chụp chưa lọc trong kho không dựng (tai_lieu.chup xét can_cho_rieng)."""
    _CHO['kho'] = os.path.normcase(os.path.abspath(kho))
    _CHO['thu_muc'] = None
    thu_muc = os.path.abspath(thu_muc)
    os.makedirs(thu_muc, exist_ok=True)
    with _khoa_dem:
        n = next(_dem)
    thu = os.path.join(thu_muc, 'thu-cho.%d.%d.dang-ghi.tmp' % (os.getpid(), n))     # đúng MAU_TAM: sập giữa chừng thì bước dọn gỡ
    os.close(os.open(thu, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0)))
    os.remove(thu)
    _CHO['thu_muc'] = thu_muc


def _khoa(p):
    """Khoá (RLock) của một đích trong tiến trình: mọi lần thay đích và bước lấy .bak của _doc_q (đối chiếu rồi thay) đi qua nó."""
    k = os.path.normcase(os.path.abspath(p))
    with _khoa_bang:
        kh = _khoa_dich.get(k)
        if kh is None:
            kh = _khoa_dich[k] = threading.RLock()
        return kh


def dat_bao(ham):
    """ham(su_kien: dict) nhận báo của doc_json/doc_chu và lỗi một lần. None: im lặng."""
    _BAO['ham'] = ham


def _bao(su_kien, mot_lan=None):
    if mot_lan is not None:
        with _khoa_bao:
            if mot_lan in _da_bao:
                return
            _da_bao.add(mot_lan)
    ham = _BAO['ham']
    if ham:
        try:
            ham(su_kien)
        except Exception:
            pass   # nơi nhận báo hỏng không được làm hỏng lần ghi hay lần đọc


def _trong_kho(p):
    kho = _CHO['kho']
    if not kho:
        return False
    a = os.path.normcase(os.path.abspath(p))
    return a == kho or a.startswith(kho.rstrip('\\/') + os.sep)


def _o_dia(p):
    """Mã ổ của thư mục gần nhất đang có trên đường dẫn p."""
    d = os.path.abspath(p)
    while not os.path.exists(d):
        cha = os.path.dirname(d)
        if cha == d:
            break
        d = cha
    try:
        return os.stat(d).st_dev
    except OSError:
        return None


def can_cho_rieng(dich):
    """Đúng khi dich nằm trong kho mà máy chủ đã đặt (hay đã thử mà hỏng) chỗ tạm riêng: ở đó tạm cạnh đích nằm trong vùng sao lưu chép."""
    return _trong_kho(dich)


def cho_rieng(dich):
    """Đúng khi tạm của dich sẽ nằm trong chỗ tạm riêng của máy chủ (.dang-ghi): đã đặt chỗ, dich trong kho, cùng ổ."""
    cho = _CHO['thu_muc']
    return bool(cho) and _trong_kho(dich) and _o_dia(cho) == _o_dia(os.path.dirname(os.path.abspath(dich)))


def ten_tam(dich, thu_muc=False, giu=True):
    """Định nghĩa duy nhất của tên và chỗ tệp (hay thư mục, thu_muc=True) tạm cho đích: <tên>.<pid>.<n>.dang-ghi.tmp.
    giu=True (mặc định): giữ chỗ ngay bằng phép chỉ tạo (tệp rỗng tạo O_EXCL; thư mục mkdir), trùng thì tên kế: trả đường dẫn đã có trên đĩa,
    của chính lượt này, người gọi ghi vào đó. giu=False: chỉ trả tên chưa có, người gọi tự tạo bằng phép chỉ tạo (open 'x', os.link)."""
    goc = os.path.dirname(os.path.abspath(dich))
    cho = _CHO['thu_muc']
    if cho and _trong_kho(dich):
        if _o_dia(cho) == _o_dia(goc):
            os.makedirs(cho, exist_ok=True)
            goc = cho
        else:
            _bao({'loai': 'khac_o', 'tep': os.path.basename(dich)}, mot_lan=('khac_o', goc))
    os.makedirs(goc, exist_ok=True)       # tạm cạnh đích: thư mục của đích, cả khi giu=False (_ghi_tam mở 'x' ngay sau; trước B22 vẫn tạo)
    while True:                           # tên đã có (tạm sót trùng số tiến trình, có thể là liên kết cứng tới tệp khác): chọn tên khác
        with _khoa_dem:
            n = next(_dem)
        p = os.path.join(goc, '%s.%d.%d.dang-ghi.tmp' % (os.path.basename(os.path.abspath(dich)), os.getpid(), n))
        if os.path.lexists(p):
            continue
        if not giu:
            return p
        try:                              # giữ chỗ: tên bị chiếm giữa phép kiểm và lúc tạo thì phép tạo hỏng, chọn tên kế
            if thu_muc:
                os.mkdir(p)
            else:
                os.close(os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0)))
            return p
        except FileExistsError:
            continue


# ---------- phần đĩa dùng chung ----------
def _lien_ket_cung(p):
    """p là liên kết mềm hay junction, hoặc tệp còn tên khác (st_nlink > 1): cờ thuộc tính nằm ở chỗ khác hay trên bản ghi tệp chung với tệp
    gốc, có thể là tệp hay thư mục của nhân viên. Không bao giờ đổi cờ qua p."""
    try:
        if os.path.islink(p) or os.path.isjunction(p):
            return True
        return not os.path.isdir(p) and os.stat(p).st_nlink > 1
    except OSError:
        return True                       # không xác định được số liên kết: coi như có thể là tệp của người khác, không đổi cờ


def _bo_chi_doc(ham, p, loi=None):
    """Xoá lại sau khi bỏ cờ chỉ đọc của tạm do copy2 (bản riêng của máy chủ). Tạm là liên kết cứng thì không bao giờ bỏ cờ: bỏ là sửa tệp
    gốc (quy tắc bắt buộc 2, bất biến 5); ném lại lỗi, tạm ở lại trong .dang-ghi tới khi tệp gốc thôi chỉ đọc hay không còn."""
    if _lien_ket_cung(p):
        raise loi if loi is not None else PermissionError(13, 'tạm là liên kết cứng tới tệp chỉ đọc, không bỏ cờ', p)
    os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
    ham(p)


def _bo_qua_lien_ket(ham, p, loi):
    if not _lien_ket_cung(p):     # liên kết cứng chỉ đọc: để lại, dọn tiếp phần còn lại; bước xoá thư mục sau đó ném OSError
        _bo_chi_doc(ham, p, loi)


def xoa_tam(p):
    """Xoá một tệp hay thư mục tạm của chính máy chủ, kể cả bản copy2 mang cờ chỉ đọc; không xoá được thì ném OSError.
    Liên kết mềm hay junction thì không bao giờ đi theo: máy chủ không tạo chúng làm tạm."""
    if os.path.islink(p) or os.path.isjunction(p):
        raise OSError(1, 'tạm là liên kết hay junction: không đi theo, không xoá', p)
    if os.path.isdir(p):
        shutil.rmtree(p, onexc=_bo_qua_lien_ket)
        return
    try:
        os.remove(p)
    except PermissionError as e:
        _bo_chi_doc(os.remove, p, e)


def _xoa(p):
    try:
        xoa_tam(p)
    except OSError:
        pass


def _dong_bo_tep(p):
    if os.stat(p).st_nlink > 1:     # liên kết cứng: nội dung là của tệp nguồn đã có trên đĩa; không mở để ghi, không đụng cờ của nguồn
        return
    try:
        f = open(p, 'r+b')          # Windows: FlushFileBuffers cần quyền ghi
    except PermissionError:
        st = os.stat(p)             # bản chép copy2 hay liên kết cứng của tệp chỉ đọc: tạm bỏ cờ chỉ đọc để đồng bộ, rồi trả lại
        if st.st_mode & stat.S_IWRITE:
            raise
        os.chmod(p, st.st_mode | stat.S_IWRITE)
        try:
            with open(p, 'r+b') as f:
                os.fsync(f.fileno())
        finally:
            os.chmod(p, st.st_mode)
        return
    with f:
        os.fsync(f.fileno())


def dong_bo(p):
    """fsync một tệp (hay mọi tệp trong thư mục) tạm do người gọi tạo, chịu được tệp chỉ đọc và liên kết cứng."""
    _dong_bo(p)


def _dong_bo(p):
    if os.path.isdir(p):
        for goc, _, tep in os.walk(p):
            for t in tep:
                _dong_bo_tep(os.path.join(goc, t))
    else:
        _dong_bo_tep(p)


def _bao_loi(dich, e):
    """Lần ghi hỏng (ổ đầy, đích bị giữ): báo một lần mỗi đích và loại lỗi; bản chính vẫn là bản cũ (FR-011)."""
    _bao({'loai': 'loi_ghi', 'tep': os.path.basename(dich), 'chu': '%s: %s' % (type(e).__name__, e)},
         mot_lan=('loi_ghi', os.path.normcase(os.path.abspath(dich)), type(e).__name__))


def _cha_cua(dich):
    """Tạo thư mục cha của đích khi chưa có: tạm ở .dang-ghi nên không còn ai tạo nó (trước B22 makedirs(tạm cạnh đích) tạo luôn)."""
    os.makedirs(os.path.dirname(os.path.abspath(dich)), exist_ok=True)


def _thay(tam, dich, con_dung=None):
    """os.replace có thử lại; hỏng hẳn thì xoá tạm, báo, rồi ném lỗi cho người gọi. con_dung: xét ngay trước mỗi lần thử (kể cả lần đầu);
    trả False thì bỏ lần thay, xoá tạm, trả False. Thay xong trả True."""
    try:
        _cha_cua(dich)
    except OSError as e:
        _xoa(tam)
        _bao_loi(dich, e)
        raise
    for i in range(THU_THAY):
        if con_dung is not None and not con_dung():
            _xoa(tam)
            return False
        try:
            os.replace(tam, dich)
            return True
        except PermissionError as e:
            if i == THU_THAY - 1:
                _xoa(tam)
                _bao_loi(dich, e)
                raise
            time.sleep(0.1 * 2 ** i)
        except OSError as e:
            _xoa(tam)
            _bao_loi(dich, e)
            raise


def _ghi_tam(dich, du_lieu, ma_hoa, xuong_dong):
    """Ghi du_lieu vào một tệp tạm mới của dich, flush, fsync; trả đường dẫn tạm. Chữ ghi qua open() để byte giống hệt cách ghi cũ."""
    nhi_phan = isinstance(du_lieu, (bytes, bytearray))
    if not nhi_phan and not ma_hoa:
        raise ValueError('ghi chữ phải nêu ma_hoa')
    for _ in range(100):
        tam = ten_tam(dich, giu=False)     # tự tạo bằng phép chỉ tạo ở dưới
        try:                              # chỉ tạo mới ('x'): không bao giờ cắt ngắn hay ghi xuyên qua một tên đã có
            f = open(tam, 'xb') if nhi_phan else open(tam, 'x', encoding=ma_hoa, newline=xuong_dong)
            break
        except FileExistsError:
            continue                      # tên vừa bị chiếm: không đụng, chọn tên khác
        except OSError as e:
            _bao_loi(dich, e)
            raise
    else:
        raise FileExistsError(dich)
    try:
        with f:
            f.write(du_lieu)
            f.flush()
            os.fsync(f.fileno())
    except OSError as e:
        _xoa(tam)
        _bao_loi(dich, e)
        raise
    except BaseException:
        _xoa(tam)
        raise
    return tam


def _doc_byte(p):
    with open(p, 'rb') as f:
        return f.read()


def _hieu_json(b, kiem=None):
    """(True, obj) khi b là JSON đọc được (và qua kiem); tệp rỗng 0 byte là hỏng."""
    if not b:
        return False, None
    try:
        obj = json.loads(b)
    except ValueError:
        return False, None
    if kiem is not None:
        try:
            if not kiem(obj):
                return False, None
        except Exception:
            return False, None
    return True, obj


def _hieu_chu(b, ma_hoa):
    """(True, chữ) khi b giải mã chặt được; xuống dòng đổi như open() đọc chữ. Rỗng 0 byte là hỏng."""
    if not b:
        return False, None
    try:
        s = b.decode(ma_hoa)
    except (UnicodeDecodeError, LookupError):
        return False, None
    return True, s.replace('\r\n', '\n').replace('\r', '\n')


def _lam_bak(p, hieu):
    """Chép bản chính đọc được (≤ 20 MB) sang p.bak, qua tạm + fsync + thay. Bản chính hỏng hay không có thì giữ .bak cũ. Bản chính có mà
    không đọc được (đang bị giữ, thiếu quyền) thì ném lỗi: người gọi không được thay bản chính, kẻo mất thế hệ cuối dùng được."""
    try:
        if os.path.getsize(p) > BAK_TOI_DA:
            _bao({'loai': 'bak_lon', 'tep': os.path.basename(p)}, mot_lan=('bak_lon', os.path.normcase(os.path.abspath(p))))
            return
        b = _doc_byte(p)
    except FileNotFoundError:
        return
    except OSError as e:
        _bao_loi(p, e)
        raise
    if not hieu(b)[0]:
        return
    _thay(_ghi_tam(p + '.bak', b, None, None), p + '.bak')


# ---------- ghi ----------
def thay_tam(tam, dich, khong_de=False):
    """Đồng bộ đĩa tệp (thư mục: từng tệp trong đó) tạm do người gọi tạo, rồi thay đích một bước. khong_de: đích đã có thì FileExistsError."""
    try:
        _dong_bo(tam)
    except BaseException:
        _xoa(tam)
        raise
    if not khong_de:
        _thay(tam, dich)
        return
    try:
        _cha_cua(dich)
        if os.name == 'nt':
            os.rename(tam, dich)          # Windows: rename không đè
        elif os.path.isdir(tam):
            if os.path.lexists(dich):
                raise FileExistsError(dich)
            os.rename(tam, dich)
        else:
            os.link(tam, dich)            # hệ khác: link không đè, rồi bỏ tên tạm
            os.remove(tam)
    except BaseException:
        _xoa(tam)
        raise


def ghi_de(p, du_lieu, bak=False, ma_hoa=None, xuong_dong=None, _hieu=None):
    """p luôn là bản cũ nguyên vẹn hoặc bản mới nguyên vẹn. bak=True (chỉ tệp hạng Q): bản cũ đọc được thì thành p.bak."""
    tam = _ghi_tam(p, du_lieu, ma_hoa, xuong_dong)
    if bak:
        if _hieu is None:
            _hieu = (lambda b: (bool(b), b)) if isinstance(du_lieu, (bytes, bytearray)) else (lambda b: _hieu_chu(b, ma_hoa))
    with _khoa(p):
        if bak:
            try:
                _lam_bak(p, _hieu)
            except BaseException:
                _xoa(tam)
                raise
        _thay(tam, p)


def ghi_json(p, obj, bak=False, ma_hoa=None, xuong_dong=None, **dump_kw):
    """Như ghi_de với json.dumps(obj, **dump_kw); dump_kw giữ ensure_ascii, indent... như chỗ gọi cũ."""
    ghi_de(p, json.dumps(obj, **dump_kw), bak=bak, ma_hoa=ma_hoa, xuong_dong=xuong_dong, _hieu=_hieu_json)


def tao_moi(p, du_lieu, ma_hoa=None, xuong_dong=None):
    """p hoặc chưa có, hoặc đầy đủ; không bao giờ đè (FileExistsError như mở 'x')."""
    if os.path.lexists(p):
        raise FileExistsError(p)
    tam = _ghi_tam(p, du_lieu, ma_hoa, xuong_dong)
    with _khoa(p):
        thay_tam(tam, p, khong_de=True)


def noi_dong(p, dong, dong_bo=True, ma_hoa=None, xuong_dong=None):
    """Nối một bản ghi; thiếu '\\n' cuối thì thêm; byte cuối tệp không phải '\\n' (dòng dở) thì xuống dòng trước. Một lần write.
    xuong_dong như newline= của open() ở chỗ cũ, để byte không đổi."""
    if isinstance(dong, (bytes, bytearray)):
        nl = b'\n'
    else:
        if not ma_hoa:
            raise ValueError('ghi chữ phải nêu ma_hoa')
        nl = '\n'
    if not dong.endswith(nl):
        dong += nl
    try:
        with open(p, 'rb') as f:
            f.seek(0, 2)
            if f.tell():
                f.seek(-1, 2)
                if f.read(1) != b'\n':
                    dong = nl + dong
    except FileNotFoundError:
        pass
    f = open(p, 'ab') if nl == b'\n' else open(p, 'a', encoding=ma_hoa, newline=xuong_dong)
    with f:
        f.write(dong)
        f.flush()
        if dong_bo:
            os.fsync(f.fileno())


def doi_ten(nguon, dich):
    """Dời tệp hay thư mục một bước (cùng ổ), không đè: dich đã có thì FileExistsError. Không bao giờ lùi sang chép rồi xoá như shutil.move:
    khác ổ hay bị giữ thì OSError, nguồn còn nguyên (một lần chép bị ngắt sẽ để lại đích dở mang tên thật)."""
    if os.name == 'nt':
        os.rename(nguon, dich)            # Windows: rename không đè
        return
    if os.path.lexists(dich):
        raise FileExistsError(dich)
    os.rename(nguon, dich)


def chep(nguon, dich, giu_gio=False, khong_de=False):
    """dich cũ nguyên vẹn hoặc bản chép đầy đủ. giu_gio: chép cả giờ sửa như shutil.copy2. khong_de: đặt bằng phép chỉ tạo, dich đã có
    (kể cả vừa xuất hiện trong lúc chép) thì FileExistsError, tạm đã xoá."""
    tam = ten_tam(dich)
    try:
        shutil.copyfile(nguon, tam)
        if giu_gio:
            shutil.copystat(nguon, tam)
    except BaseException:
        _xoa(tam)
        raise
    with _khoa(dich):
        thay_tam(tam, dich, khong_de=khong_de)


# ---------- đọc ----------
def doc_dong(p, toi_da_byte=None):
    """Các dòng của tệp nhật ký; không bao giờ ném UnicodeDecodeError: dòng UTF-8 hỏng (cắt giữa chữ có dấu) bị bỏ riêng. toi_da_byte: chỉ đọc
    phần đuôi chừng ấy byte (bỏ dòng dở ở đầu chỗ cắt). Không có tệp: []."""
    return list(duyet_dong(p, toi_da_byte))


def duyet_dong(p, toi_da_byte=None):
    """Như doc_dong nhưng duyệt từng dòng byte (không đọc cả tệp vào bộ nhớ một lần): sổ chỉ thêm như sổ ngân hàng dài theo năm tháng."""
    try:
        f = open(p, 'rb')
    except FileNotFoundError:
        return
    with f:
        bo_dau = False
        if toi_da_byte:
            f.seek(0, 2)
            n = f.tell()
            if n > toi_da_byte:
                f.seek(n - toi_da_byte - 1)   # lùi thêm một byte: dòng đầu đọc được luôn là phần dở (hay chỉ '\n' khi cắt đúng đầu dòng)
                bo_dau = True
            else:
                f.seek(0)
        for d in f:                    # file nhị phân chỉ tách ở \n: U+2028, U+0085 trong chuỗi JSON (ensure_ascii=False) không làm gãy dòng
            if bo_dau:
                bo_dau = False
                continue
            d = d[:-1] if d.endswith(b'\n') else d
            try:                       # dòng UTF-8 hỏng (ghi dở, cắt giữa chữ có dấu) bị bỏ riêng, không thay ký tự rồi nhận vào sổ
                yield (d[:-1] if d.endswith(b'\r') else d).decode('utf-8')
            except UnicodeDecodeError:
                continue


def _giu_hong(p, b):
    """Bước a: chép bản hỏng sang p.hong-<giờ> nếu chưa có bản cùng cỡ, cùng mã băm. True khi vừa chép một bản mới."""
    bam = hashlib.sha256(b).hexdigest()
    for cu in glob.glob(glob.escape(p) + '.hong-*'):
        if MAU_TAM.match(os.path.basename(cu)):
            continue
        try:
            if os.path.getsize(cu) == len(b) and hashlib.sha256(_doc_byte(cu)).hexdigest() == bam:
                return False
        except OSError:
            continue
    goc = p + '.hong-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    ten, i = goc, 1
    while os.path.lexists(ten):
        i += 1
        ten = '%s-%d' % (goc, i)
    thay_tam(_ghi_tam(ten, b, None, None), ten, khong_de=True)
    return True


def _doc_q(p, mac_dinh, hieu):
    try:
        b = _doc_byte(p)
    except FileNotFoundError:
        return mac_dinh, 'mac_dinh'      # bản chính không có: không lấy .bak
    ok, gt = hieu(b)
    if ok:
        return gt, 'chinh'
    try:
        moi, da_giu = _giu_hong(p, b), True
    except OSError as e:                     # chép bản hỏng không được: không thay bản chính (không mất bản hỏng), báo lỗi
        moi, da_giu = False, False
        _bao_loi(p + '.hong', e)
    bak = p + '.bak'
    try:
        bb = _doc_byte(bak)
        bak_luc = os.path.getmtime(bak)
    except OSError:
        bb = None
    khong_giu = ('khong_giu', os.path.normcase(os.path.abspath(p)), hashlib.sha256(b).hexdigest())
    if bb is not None:
        ok, gt = hieu(bb)
        if ok and not da_giu:                # dùng dữ liệu .bak, bản chính hỏng để nguyên tới khi chép được bản hỏng; báo mức cao một lần
            _bao({'loai': 'chua_lay_lai', 'tep': p, 'khong_thay': True, 'khong_giu': True}, mot_lan=khong_giu)
            return gt, 'bak'
        if ok:
            def van_the():                   # bản chính vẫn đúng byte hỏng đã đọc: không luồng nào, không trình soạn thảo nào vừa lưu bản mới
                try:
                    return _doc_byte(p) == b
                except OSError:
                    return False
            with _khoa(p):                   # đối chiếu và thay trong cùng khoá: lần ghi sổ mới của luồng khác chờ tới sau bước b
                try:                         # bước b: luôn thay bản chính bằng .bak, không làm .bak; tạm ghi trước để lần đối chiếu cuối sát
                    da_thay = _thay(_ghi_tam(p, bb, None, None), p, con_dung=van_the)   # phép thay, xét lại trước mỗi lần thử
                except OSError as e:         # bản chính chỉ đọc hay đang bị giữ: dùng .bak trong bộ nhớ, báo sổ chưa lấy lại được (một lần)
                    _bao_loi(p, e)
                    _bao({'loai': 'chua_lay_lai', 'tep': p, 'khong_thay': True},
                         mot_lan=('khong_thay', os.path.normcase(os.path.abspath(p)), hashlib.sha256(b).hexdigest()))
                    return gt, 'bak'
                if not da_thay:              # bản chính vừa đổi (luồng khác, trình soạn thảo ngoài): không ghi lùi bằng .bak
                    try:
                        hien = _doc_byte(p)
                    except OSError:
                        hien = None
                    ok2, gt2 = hieu(hien) if hien else (False, None)
                    return (gt2, 'chinh') if ok2 else (gt, 'bak')
            _bao({'loai': 'lay_bak', 'tep': p, 'bak_luc': bak_luc})
            return gt, 'bak'
    if moi:
        _bao({'loai': 'chua_lay_lai', 'tep': p})
    elif not da_giu:
        _bao({'loai': 'chua_lay_lai', 'tep': p, 'khong_giu': True}, mot_lan=khong_giu)
    return mac_dinh, 'hong'


def doc_json(p, mac_dinh=None, kiem=None):
    """(giá trị, nguồn) với nguồn ∈ chinh, bak, mac_dinh, hong. Bảng chuyển trạng thái: data-model.md §2."""
    return _doc_q(p, mac_dinh, lambda b: _hieu_json(b, kiem))


def doc_chu(p, mac_dinh=None, ma_hoa=None):
    """Như doc_json cho tệp quan trọng dạng chữ; giải mã chặt, rỗng là hỏng."""
    if not ma_hoa:
        raise ValueError('đọc chữ phải nêu ma_hoa')
    return _doc_q(p, mac_dinh, lambda b: _hieu_chu(b, ma_hoa))
