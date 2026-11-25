# -*- coding: utf-8 -*-
"""Ghi tệp an toàn cho Bàn Việc: máy tắt đột ngột giữa lúc ghi thì tệp vẫn là bản cũ hay bản mới nguyên vẹn, không bao giờ dở.

Cách làm: ghi vào tệp tạm cạnh đích (<tên đích>.<pid>.<n>.tram), flush, fsync, rồi thay đích một bước. Tệp quan trọng có thêm
<đích>.bak (bản cũ đọc được ngay trước lần thay); đọc thấy hỏng thì chép bản hỏng ra <đích>.hong-<giờ> để xem và lấy lại .bak.
Cùng hành vi với bản của máy chủ nhưng không dùng chung mã (hai bên chỉ gặp nhau qua giao thức). Chỉ thư viện chuẩn.
"""
import datetime
import hashlib
import itertools
import json
import os
import re
import shutil
import stat
import threading
import time

BAK_TOI_DA = 20 * 1024 * 1024        # tệp lớn hơn thì bỏ .bak lần đó và báo một lần
MAU_TAM = re.compile(r'^.+\.\d+(\.\d+)?\.tram$')
_DEM = itertools.count(1)
_KHOA = threading.Lock()
_BAO = None
_DA_BAO = set()


def dat_bao(ham):
    """Nơi nhận báo: lấy bản dự phòng, chưa lấy lại được, thay lỗi, tệp quá lớn để làm .bak. Chưa đặt thì im lặng."""
    global _BAO
    _BAO = ham


def _bao(su_kien, mot_lan=False):
    if mot_lan:
        k = (su_kien.get('loai'), su_kien.get('tep'))
        if k in _DA_BAO:
            return
        _DA_BAO.add(k)
    if _BAO:
        try:
            _BAO(su_kien)
        except Exception:
            pass


def ten_tam(dich, thu_muc=False):
    """Tên tệp (hay thư mục) tạm chưa có, cạnh đích: <tên đích>.<pid>.<n>.tram. Định nghĩa duy nhất của tên tạm phía Bàn Việc."""
    while True:
        with _KHOA:
            n = next(_DEM)
        t = '%s.%d.%d.tram' % (dich, os.getpid(), n)
        if not os.path.lexists(t):
            return t


def _byte(du_lieu, ma_hoa, xuong_dong):
    """Chữ → byte đúng như open(..., 'w', encoding=ma_hoa, newline=xuong_dong) sẽ ghi; byte thì giữ nguyên."""
    if isinstance(du_lieu, (bytes, bytearray)):
        return bytes(du_lieu)
    if not ma_hoa:
        raise ValueError('ghi chữ phải nêu mã hoá (ma_hoa)')
    if xuong_dong is None:
        du_lieu = du_lieu.replace('\n', os.linesep)
    elif xuong_dong not in ('', '\n'):
        du_lieu = du_lieu.replace('\n', xuong_dong)
    return du_lieu.encode(ma_hoa)


def _xoa_tep(p):
    """Xoá một tệp tạm. Bản chép từ tệp chỉ đọc (copy2, copytree chép cả cờ) thì Windows không cho xoá: bỏ cờ chỉ đọc rồi xoá.
    Lối tắt thì chỉ xoá lối tắt, không đổi cờ của tệp nó trỏ tới."""
    try:
        os.remove(p)
    except PermissionError:
        if os.path.islink(p):
            raise
        os.chmod(p, stat.S_IMODE(os.stat(p).st_mode) | stat.S_IWRITE)
        os.remove(p)


def xoa_tam(p):
    """Xoá tệp hay thư mục tạm của chính lần gọi, kể cả bản chép chỉ đọc. Không bao giờ ném lỗi: xoá không được (tệp đang bị giữ)
    thì để lại cho don_tam lần vào ca sau, người gọi đi tiếp như chưa có gì."""
    try:
        if os.path.isdir(p) and not os.path.islink(p):
            for goc, _ds, tep in os.walk(p):
                for t in tep:
                    _xoa_tep(os.path.join(goc, t))
            shutil.rmtree(p, ignore_errors=True)
        else:
            _xoa_tep(p)
    except OSError:
        pass


def _ghi_tep(tam, b):
    with open(tam, 'xb') as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())


def _fsync(p):
    if os.path.isdir(p):
        for goc, _, tep in os.walk(p):
            for t in tep:
                _fsync(os.path.join(goc, t))
        return
    try:
        f = open(p, 'r+b')                 # Windows: FlushFileBuffers cần quyền ghi
    except PermissionError:
        mode = os.stat(p).st_mode          # bản chép copy2/copytree của tệp chỉ đọc: tạm bỏ cờ để đồng bộ đĩa, rồi trả lại như copy2 cũ
        if mode & stat.S_IWRITE:
            raise
        os.chmod(p, stat.S_IMODE(mode) | stat.S_IWRITE)
        try:
            with open(p, 'r+b') as f:
                os.fsync(f.fileno())
        finally:
            os.chmod(p, stat.S_IMODE(mode))
        return
    with f:
        os.fsync(f.fileno())


def _thay(tam, dich):
    """Thay đích bằng tệp tạm một bước; Windows có thể đang giữ đích (trình quét virus, Syncthing) nên thử 5 lần."""
    loi = None
    for i in range(5):
        try:
            os.replace(tam, dich)
            return
        except PermissionError as e:
            loi = e
            time.sleep(0.05 * (i + 1))
        except OSError as e:
            loi = e
            break
    xoa_tam(tam)
    _bao({'loai': 'thay_loi', 'tep': dich, 'loi': str(loi)})
    raise loi


def thay_tam(tam, dich, khong_de=False):
    """Tệp hay thư mục tạm đã có nội dung → fsync → thay đích một bước. khong_de: đích đã có thì FileExistsError. Lỗi thì xoá tạm."""
    try:
        _fsync(tam)
        if not khong_de:
            return _thay(tam, dich)
        if os.path.lexists(dich):
            raise FileExistsError(17, 'đã có', dich)
        if os.name == 'nt' or os.path.isdir(tam):
            os.rename(tam, dich)          # Windows: đích đã có thì lỗi, không đè
        else:
            os.link(tam, dich)
            os.remove(tam)
    except BaseException:
        if os.path.lexists(tam):
            xoa_tam(tam)
        raise


def _doc_duoc_chu(ma_hoa):
    def kiem(b):
        if not b:
            return False
        try:
            b.decode(ma_hoa)
            return True
        except (UnicodeDecodeError, LookupError):
            return False
    return kiem


def _doc_duoc_json(b):
    if not b:
        return False
    try:
        json.loads(b)
        return True
    except ValueError:
        return False


def _ghi(p, b, bak, doc_duoc):
    tam = ten_tam(p)
    try:
        _ghi_tep(tam, b)
        if bak:
            _lam_bak(p, doc_duoc)
    except BaseException:
        xoa_tam(tam)
        raise
    _thay(tam, p)


def _lam_bak(p, doc_duoc):
    """<p>.bak = bản chính hiện có, chỉ khi bản đó đọc được; bản hỏng không bao giờ thành .bak."""
    try:
        co = os.path.getsize(p)
    except OSError:
        return
    if co > BAK_TOI_DA:
        _bao({'loai': 'bak_lon', 'tep': p, 'co': co}, mot_lan=True)
        return
    try:
        with open(p, 'rb') as f:
            cu = f.read()
    except OSError:
        return
    if not doc_duoc(cu):
        return
    tam = ten_tam(p + '.bak')
    try:
        _ghi_tep(tam, cu)
    except BaseException:
        xoa_tam(tam)
        raise
    _thay(tam, p + '.bak')


def ghi_de(p, du_lieu, bak=False, ma_hoa=None, xuong_dong=None):
    """p luôn là bản cũ nguyên vẹn hoặc bản mới nguyên vẹn. bak: bản cũ đọc được (≤ 20 MB) thành p.bak trước khi thay."""
    b = _byte(du_lieu, ma_hoa, xuong_dong)
    doc_duoc = _doc_duoc_chu(ma_hoa) if isinstance(du_lieu, str) else bool
    _ghi(p, b, bak, doc_duoc)


def ghi_json(p, obj, bak=False, ma_hoa=None, xuong_dong=None, **dump_kw):
    """Như ghi_de cho JSON; dump_kw (ensure_ascii, indent...) giữ đúng như chỗ gọi cũ để tệp không đổi dạng."""
    b = _byte(json.dumps(obj, **dump_kw), ma_hoa, xuong_dong)
    _ghi(p, b, bak, _doc_duoc_json)


def tao_moi(p, du_lieu, ma_hoa=None, xuong_dong=None):
    """p hoặc chưa có, hoặc đầy đủ; không bao giờ đè (đã có thì FileExistsError)."""
    b = _byte(du_lieu, ma_hoa, xuong_dong)
    tam = ten_tam(p)
    try:
        _ghi_tep(tam, b)
    except BaseException:
        xoa_tam(tam)
        raise
    thay_tam(tam, p, khong_de=True)


def chep(nguon, dich, giu_gio=False):
    """dich cũ nguyên vẹn hoặc bản chép đầy đủ."""
    tam = ten_tam(dich)
    try:
        (shutil.copy2 if giu_gio else shutil.copyfile)(nguon, tam)
    except BaseException:
        xoa_tam(tam)
        raise
    thay_tam(tam, dich)


def noi_dong(p, dong, dong_bo=True, ma_hoa=None):
    """Nối một dòng trong một lần write; dòng trước bị cắt dở (máy tắt) thì thêm \\n trước để dòng mới không dính vào."""
    b = _byte(dong, ma_hoa, '\n')
    if not b.endswith(b'\n'):
        b += b'\n'
    with open(p, 'a+b') as f:
        f.seek(0, 2)
        if f.tell():
            f.seek(-1, 2)
            if f.read(1) != b'\n':
                b = b'\n' + b
        f.write(b)
        f.flush()
        if dong_bo:
            os.fsync(f.fileno())


def doc_dong(p, toi_da_byte=None):
    """Các dòng của một tệp nhật ký (UTF-8); dòng cắt giữa chữ có dấu vẫn đọc được. toi_da_byte: chỉ phần cuối, bỏ dòng bị cắt đầu."""
    try:
        with open(p, 'rb') as f:
            f.seek(0, 2)
            co = f.tell()
            if toi_da_byte and co > toi_da_byte:
                f.seek(co - toi_da_byte - 1)
                b = f.read()
                if b[:1] == b'\n':
                    b = b[1:]
                else:
                    b = b.split(b'\n', 1)[1] if b'\n' in b else b''
            else:
                f.seek(0)
                b = f.read()
    except FileNotFoundError:
        return []
    dong = [x[:-1] if x.endswith('\r') else x for x in b.decode('utf-8', 'replace').split('\n')]
    if dong and dong[-1] == '':
        dong.pop()
    return dong


def _chep_hong(p, b):
    """Bước a: chép bản hỏng ra p.hong-<giờ> (qua tệp tạm), trừ khi đã có một bản cùng cỡ, cùng mã băm. Đúng khi vừa chép bản mới."""
    d, ten = os.path.split(p)
    bam = hashlib.sha256(b).digest()
    try:
        co_san = [t for t in os.listdir(d or '.') if t.startswith(ten + '.hong-') and not MAU_TAM.match(t)]   # tạm dở của chính bước này không tính
    except OSError:
        co_san = []
    for t in co_san:
        q = os.path.join(d, t)
        try:
            if os.path.getsize(q) == len(b):
                with open(q, 'rb') as f:
                    if hashlib.sha256(f.read()).digest() == bam:
                        return False
        except OSError:
            pass
    goc = '%s.hong-%s' % (p, datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    for i in range(100):
        try:
            tao_moi(goc if i == 0 else '%s-%d' % (goc, i), b)
            return True
        except FileExistsError:
            continue
        except OSError:
            return False
    return False


def _doc(p, giai, mac_dinh):
    """Bảng chuyển trạng thái khi đọc một tệp quan trọng. giai(byte) → giá trị, ValueError khi hỏng.
    Phục hồi (a: chép bản hỏng, b: luôn lấy .bak đọc được) tách khỏi luật báo; mỗi bước làm lại được nếu bị giết giữa chừng."""
    try:
        with open(p, 'rb') as f:
            b = f.read()
    except FileNotFoundError:
        return mac_dinh, 'mac_dinh'          # bản chính không có: không lấy .bak
    try:
        return giai(b), 'chinh'
    except ValueError:
        pass
    moi = _chep_hong(p, b)
    try:
        with open(p + '.bak', 'rb') as f:
            bb = f.read()
        gia = giai(bb)
    except (OSError, ValueError):
        if moi:
            _bao({'loai': 'chua_lay_lai', 'tep': p})
        return mac_dinh, 'hong'
    tam = ten_tam(p)
    try:
        _ghi_tep(tam, bb)
        _thay(tam, p)
    except OSError:
        xoa_tam(tam)                              # _thay đã báo; lần đọc sau thử lại
    else:
        _bao({'loai': 'lay_bak', 'tep': p})    # chỉ báo khi bước b đã thay bản chính
    return gia, 'bak'


def doc_json(p, mac_dinh=None, kiem=None):
    """(giá trị, nguồn) với nguồn ∈ chinh, bak, mac_dinh, hong. Hỏng = không phân tích được, rỗng 0 byte, hay kiem() trả sai."""
    def giai(b):
        if not b:
            raise ValueError('rỗng')
        o = json.loads(b)
        if kiem is not None and not kiem(o):
            raise ValueError('sai dạng')
        return o
    return _doc(p, giai, mac_dinh)


def doc_chu(p, mac_dinh=None, ma_hoa=None):
    """Như doc_json cho tệp chữ quan trọng; giải mã chặt, rỗng 0 byte là hỏng."""
    if not ma_hoa:
        raise ValueError('đọc chữ phải nêu mã hoá (ma_hoa)')

    def giai(b):
        if not b:
            raise ValueError('rỗng')
        return b.decode(ma_hoa).replace('\r\n', '\n').replace('\r', '\n')   # như open() chế độ chữ; UnicodeDecodeError là ValueError
    return _doc(p, giai, mac_dinh)


def don_tam(thu_muc_ds, cu_hon=60):
    """Xoá tệp tạm sót của Bàn Việc (*.<pid>[.<n>].tram) cũ hơn cu_hon giây, chỉ ngay trong các thư mục được truyền. Trả số tệp đã xoá."""
    n = 0
    bay_gio = time.time()
    for d in thu_muc_ds:
        try:
            ds = os.listdir(d)
        except OSError:
            continue
        for t in ds:
            if not MAU_TAM.match(t):
                continue
            q = os.path.join(d, t)
            try:
                if os.path.isfile(q) and bay_gio - os.path.getmtime(q) > cu_hon:
                    _xoa_tep(q)
                    n += 1
            except OSError:
                pass
    return n
