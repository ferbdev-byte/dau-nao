# -*- coding: utf-8 -*-
"""Khoá của Bàn Việc: phải đăng nhập mới vào được.

Tài khoản do người điều hành cấp trên máy chủ, mỗi bàn một tài khoản. Máy chủ ghi file tài khoản vào _hop-thu\\tai-khoan của đúng bàn đó
(van-phong/thienkhu/tai_khoan.py); Syncthing đưa về máy này. File chỉ có muối và mã băm PBKDF2 của mật khẩu, không có mật khẩu.
File có tên lớn nhất là bản đang dùng.

Mật khẩu máy chủ cấp là mật khẩu TẠM. Đăng nhập bằng mật khẩu tạm thì chưa vào được gì: người dùng buộc phải đặt tên của mình và một
mật khẩu mới. Bàn Việc ghi mã băm của mật khẩu mới vào _hop-thu\\mat-khau, gắn với đúng lần cấp đó (khoá 'goc' bằng 'cap' của bản máy chủ).
Từ đó chỉ mật khẩu mới dùng được. Máy chủ cấp lại mật khẩu tạm thì bản của người dùng hết hiệu lực và phải đặt lại.
Máy chủ khoá hay đổi quyền thì mọi phiên đang mở ở đây hết hiệu lực, mật khẩu của người dùng vẫn giữ.

Khoá này chặn người ngồi vào máy mở Bàn Việc. Nó không mã hoá gì: ai mở được thư mục làm việc bằng Windows thì vẫn đọc được file trong đó.
Các trợ lý trực hộp thư không qua khoá này; chúng làm việc được giao dù chưa ai đăng nhập.

Nhớ đăng nhập (B34): đăng nhập trọn xong thì máy nhớ đúng một phiên 30 ngày, qua đóng cửa sổ, thoát, khởi động lại. Sổ phiên (phien-nho.json, cạnh
BanViec.exe) chỉ giữ bản băm của mã, mốc tạo, hạn, mốc tài khoản; mã thô nằm trong phien-nho.bin, bọc bằng DPAPI theo tài khoản Windows (chép sang
máy hay tài khoản Windows khác là vô dụng). Không bao giờ lưu mật khẩu. Phiên nhớ hết khi Đăng xuất, quá 30 ngày, hay máy chủ đổi tài khoản bàn
(cấp lại, khoá, đổi quyền); khi đó cả sổ lẫn tệp bị xoá. Cửa sổ do chính Bàn Việc mở nhận phiên qua một mã vào dùng một lần (ma_vao).
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time

import ghi_an_toan as gat

THU_MUC = 'tai-khoan'          # bản do máy chủ cấp
RIENG = 'mat-khau'             # bản người dùng tự đặt, do Bàn Việc ghi
KIEU = 'pbkdf2-sha256'
VONG = 600000
HET_PHIEN = 12 * 3600          # không dùng quá lâu thì phải đăng nhập lại
HET_NHO = 30 * 86400           # phiên nhớ: hạn tuyệt đối kể từ lúc đăng nhập, không gia hạn khi dùng
SAI_TOI_DA = 5                 # gõ sai tới lần này thì phải chờ
PHIEN = {}                     # mã phiên -> {'luc': lần dùng gần nhất, 'tk': mốc 'luc' của tài khoản lúc đăng nhập, 'doi': còn phải đặt tên và mật khẩu mới,
                               #              'nho': phiên nhớ của máy (mỗi lúc tối đa một), 'het': hạn của phiên nhớ}
SAI = {'so': 0, 'toi': 0.0}
NHO = {'goc': ''}              # thư mục dữ liệu Bàn Việc (khoi_dong đặt); rỗng thì không nhớ phiên
SO_NHO, TEP_NHO = 'phien-nho.json', 'phien-nho.bin'
VAO = {}                       # mã vào dùng một lần -> hạn
_ENTROPY = b'ban-viec/phien-nho/1'
_KHOA = threading.Lock()


def con_han(p, now):
    """Phiên còn dùng được không: phiên nhớ theo hạn tuyệt đối, phiên thường theo lần dùng gần nhất."""
    return now < float(p.get('het') or 0) if p.get('nho') else now - p['luc'] <= HET_PHIEN


def _dpapi(b, giai):
    """CryptProtectData / CryptUnprotectData của Windows qua ctypes, theo tài khoản Windows đang chạy. Lỗi hay không phải Windows: OSError."""
    if os.name != 'nt':
        raise OSError('DPAPI chỉ có trên Windows')
    import ctypes
    from ctypes import wintypes as w

    class BLOB(ctypes.Structure):
        _fields_ = [('cbData', w.DWORD), ('pbData', ctypes.POINTER(ctypes.c_char))]
    c32, k32 = ctypes.WinDLL('crypt32', use_last_error=True), ctypes.WinDLL('kernel32')
    f = c32.CryptUnprotectData if giai else c32.CryptProtectData
    f.argtypes = (ctypes.POINTER(BLOB), ctypes.c_void_p, ctypes.POINTER(BLOB), ctypes.c_void_p, ctypes.c_void_p, w.DWORD, ctypes.POINTER(BLOB))
    f.restype = w.BOOL
    k32.LocalFree.argtypes = (ctypes.c_void_p,)
    k32.LocalFree.restype = ctypes.c_void_p
    vao, en = ctypes.create_string_buffer(b, len(b)), ctypes.create_string_buffer(_ENTROPY, len(_ENTROPY))
    ra = BLOB()
    if not f(ctypes.byref(BLOB(len(b), ctypes.cast(vao, ctypes.POINTER(ctypes.c_char)))), None,
             ctypes.byref(BLOB(len(_ENTROPY), ctypes.cast(en, ctypes.POINTER(ctypes.c_char)))), None, None, 0x1, ctypes.byref(ra)):   # 0x1: không hiện hộp hỏi
        raise OSError('DPAPI lỗi %d' % ctypes.get_last_error())
    try:
        return ctypes.string_at(ra.pbData, ra.cbData)
    finally:
        k32.LocalFree(ctypes.cast(ra.pbData, ctypes.c_void_p))


def bao_ve(b):
    """Bọc bytes cho riêng tài khoản Windows này trên máy này. Bài kiểm thay hàm này bằng bộ bọc giả."""
    return _dpapi(b, False)


def mo_bao_ve(b):
    return _dpapi(b, True)


def _moi_nhat(thu_muc, con):
    """Bản có tên lớn nhất trong _hop-thu\\<con>, hoặc None. Bản đó hỏng thì coi như không có, không lùi về bản cũ."""
    d = os.path.join(thu_muc, '_hop-thu', con)
    try:
        ten = sorted(f for f in os.listdir(d) if f.endswith('.json') and f[:-5].isdigit())
    except OSError:
        return None
    if not ten:
        return None
    try:
        with open(os.path.join(d, ten[-1]), encoding='utf-8') as f:
            tk = json.load(f)
        vong = int(tk.get('vong') or 0)
        bytes.fromhex(tk['muoi'])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return tk if tk.get('kieu') == KIEU and tk.get('bam') and 100000 <= vong <= 5000000 else None


def doc(thu_muc):
    """Bản tài khoản máy chủ cấp đang dùng, hoặc None."""
    return _moi_nhat(thu_muc, THU_MUC)


def doc_rieng(thu_muc, tk):
    """Bản mật khẩu người dùng tự đặt cho đúng lần cấp của `tk`, hoặc None."""
    r = _moi_nhat(thu_muc, RIENG)
    return r if r and tk and tk.get('cap') is not None and r.get('goc') == tk.get('cap') else None


def _khop(mat_khau, ban):
    return isinstance(mat_khau, str) and 0 < len(mat_khau) <= 200 and hmac.compare_digest(
        hashlib.pbkdf2_hmac('sha256', mat_khau.encode('utf-8'), bytes.fromhex(ban['muoi']), int(ban['vong'])).hex(), str(ban['bam']))


def tinh_trang(thu_muc):
    """Cho màn hình khoá: bàn này có tài khoản chưa, có đang bị khoá không, người dùng đã đặt tên gì."""
    tk = doc(thu_muc)
    r = doc_rieng(thu_muc, tk)
    t = {'co_tk': bool(tk), 'bi_khoa': bool(tk and tk.get('khoa')), 'ten': ' '.join(str((r or {}).get('ten') or '').split())[:40]}
    if tk and tk.get('tu_dat') is True and not r:
        t['tu_dat'] = True               # B36: bàn tự đăng ký, chưa đặt mật khẩu: lần đầu vào không cần mật khẩu
    return t


def dang_nhap(thu_muc, mat_khau, now=None):
    """Kiểm mật khẩu. Trả về (mã phiên, '') khi đúng, ('', lời báo) khi không. Vào bằng mật khẩu tạm thì phiên còn phải đặt tên và mật khẩu mới (phai_doi)."""
    now = time.time() if now is None else now
    with _KHOA:
        if now < SAI['toi']:
            return '', 'Gõ sai nhiều lần. Chờ %d giây rồi thử lại.' % max(1, int(SAI['toi'] - now))
    tk = doc(thu_muc)
    if not tk:
        return '', 'Bàn này chưa có tài khoản. Nhờ người điều hành cấp mật khẩu cho bàn này trên máy chủ.'
    if tk.get('khoa'):
        return '', 'Tài khoản của bàn này đang bị khoá. Hỏi người điều hành.'
    r = doc_rieng(thu_muc, tk)
    # B36: tài khoản bàn tự đăng ký (tu_dat) không có mật khẩu tạm nào để trao: chưa đặt mật khẩu riêng thì vào không cần mật khẩu, và phiên đó
    # phải đặt tên và mật khẩu mới ngay (doi). Đã đặt mật khẩu riêng thì chỉ mật khẩu đó dùng được, mật khẩu tạm hết tác dụng.
    dung = (tk.get('tu_dat') is True and not r) or _khop(mat_khau, r or tk)
    with _KHOA:
        if not dung:
            SAI['so'] += 1
            if SAI['so'] >= SAI_TOI_DA:
                SAI['toi'] = now + min(900, 30 * 2 ** (SAI['so'] - SAI_TOI_DA))
            return '', 'Mật khẩu không đúng.'
        SAI.update(so=0, toi=0.0)
        for k in [k for k, p in PHIEN.items() if not con_han(p, now)]:
            del PHIEN[k]
        ma = secrets.token_urlsafe(32)
        PHIEN[ma] = {'luc': now, 'tk': tk.get('luc'), 'doi': not r and (bool(tk.get('tam')) or tk.get('tu_dat') is True)}
        tron = not PHIEN[ma]['doi']
    if tron:
        nho(ma, now)
    return ma, ''


PHIEN_CHO = {}                 # mã băm của mã phiên -> phiên, nhận lại từ bản Bàn Việc vừa tự thay mình (cat_phien, nhan_phien)


def _bam_ma(ma):
    return hashlib.sha256(str(ma).encode('utf-8')).hexdigest()


def cat_phien(p, now=None):
    """Ngay trước khi Bàn Việc tự thay bản mới: cất các phiên đang mở vào một file nhỏ để bản mới nhận lại, người dùng khỏi đăng nhập lại sau một lần cập nhật.
    File chỉ chứa mã băm của mã phiên (cầm file không vào được), bản mới đọc xong là xoá, và quá ba phút thì không nhận."""
    now = time.time() if now is None else now
    with _KHOA:
        ds = {_bam_ma(k): dict(v) for k, v in PHIEN.items() if con_han(v, now)}
    try:
        gat.ghi_json(p, {'luc': now, 'ds': ds}, ma_hoa='utf-8')       # bí mật: không .bak
    except OSError:
        pass


def nhan_phien(p, now=None):
    """Bản mới vừa chạy lên: nhận lại các phiên bản cũ cất, rồi xoá file. Trả về số phiên nhận được."""
    now = time.time() if now is None else now
    try:
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        j = None
    try:
        os.remove(p)
    except OSError:
        pass
    if not isinstance(j, dict) or not isinstance(j.get('ds'), dict) or not isinstance(j.get('luc'), (int, float)) or not 0 <= now - j['luc'] <= 180:
        return 0
    n = 0
    with _KHOA:
        for k, v in j['ds'].items():
            if isinstance(k, str) and len(k) == 64 and isinstance(v, dict) and isinstance(v.get('luc'), (int, float)):
                PHIEN_CHO[k] = {'luc': float(v['luc']), 'tk': v.get('tk'), 'doi': bool(v.get('doi'))}
                if v.get('nho') is True and isinstance(v.get('het'), (int, float)):
                    PHIEN_CHO[k].update(nho=True, het=min(float(v['het']), now + HET_NHO))
                n += 1
    return n


def _phien(thu_muc, ma, now):
    """(phiên, tài khoản) của một mã phiên còn hiệu lực, hoặc (None, None). Tài khoản đổi trên máy chủ (cấp lại, khoá, quyền) thì phiên cũ hết hiệu lực."""
    with _KHOA:
        p = PHIEN.get(ma or '')
        if not p and ma and PHIEN_CHO:
            p = PHIEN_CHO.pop(_bam_ma(ma), None)       # phiên mở từ trước lần tự cập nhật: nhận lại đúng một lần
            if p:
                PHIEN[ma] = p
        if not p:
            return None, None
        het = not con_han(p, now)
        if het:
            del PHIEN[ma]
    if het:
        if p.get('nho'):
            quen()
        return None, None
    tk = doc(thu_muc)
    with _KHOA:
        thu_hoi = not tk or tk.get('khoa') or tk.get('luc') != p['tk']
        if thu_hoi:
            PHIEN.pop(ma, None)
        else:
            p['luc'] = now
    if thu_hoi:
        if p.get('nho'):           # máy chủ cấp lại, khoá hay đổi quyền bàn: phiên nhớ của máy cũng hết
            quen()
        return None, None
    return p, tk


def phien(thu_muc, ma, now=None):
    """Tài khoản của một phiên đã vào hẳn (không còn phải đổi mật khẩu), hoặc None."""
    p, tk = _phien(thu_muc, ma, time.time() if now is None else now)
    return tk if p and not p['doi'] else None


def phai_doi(thu_muc, ma, now=None):
    """Phiên này đã gõ đúng mật khẩu tạm nhưng chưa đặt tên và mật khẩu mới."""
    p, _tk = _phien(thu_muc, ma, time.time() if now is None else now)
    return bool(p and p['doi'])


def doi_mat_khau(thu_muc, ma, ten, mat_khau, now=None):
    """Người dùng đặt tên của mình và mật khẩu mới. Cần một phiên còn hiệu lực. Trả về lời báo lỗi, hoặc chuỗi rỗng khi xong."""
    now = time.time() if now is None else now
    p, tk = _phien(thu_muc, ma, now)
    if not p:
        return 'Phiên đã hết. Gõ lại mật khẩu được cấp.'
    ten = ' '.join(str(ten or '').split())
    if not 2 <= len(ten) <= 40:
        return 'Viết tên của bạn, từ 2 đến 40 ký tự.'
    if not isinstance(mat_khau, str) or len(mat_khau) < 8:
        return 'Mật khẩu mới cần ít nhất 8 ký tự.'
    if len(mat_khau) > 200 or mat_khau.strip() != mat_khau:
        return 'Mật khẩu mới không quá 200 ký tự và không bắt đầu hay kết thúc bằng dấu cách.'
    if _khop(mat_khau, tk):
        return 'Mật khẩu mới phải khác mật khẩu được cấp.'
    muoi = secrets.token_hex(16)
    ban = {'v': 1, 'kieu': KIEU, 'vong': VONG, 'muoi': muoi, 'bam': hashlib.pbkdf2_hmac('sha256', mat_khau.encode('utf-8'), bytes.fromhex(muoi), VONG).hex(),
           'ten': ten, 'goc': tk.get('cap'), 'luc': now}
    d = os.path.join(thu_muc, '_hop-thu', RIENG)
    os.makedirs(d, exist_ok=True)
    so = int(now * 1000)
    while True:
        try:
            gat.tao_moi(os.path.join(d, '%015d.json' % so), json.dumps(ban, ensure_ascii=False), ma_hoa='utf-8', xuong_dong='\n')
            break
        except FileExistsError:
            so += 1
    with _KHOA:
        p['doi'] = False
    nho(ma, now)
    return ''


def dang_xuat(ma):
    """Đăng xuất: bỏ phiên này và quên phiên nhớ của máy (cả sổ lẫn tệp), lần mở sau phải đăng nhập."""
    with _KHOA:
        PHIEN.pop(ma or '', None)
        for k in [k for k, p in PHIEN.items() if p.get('nho')]:
            del PHIEN[k]
        PHIEN_CHO.clear()                # phiên cất qua lần tự cập nhật (cả bản băm phiên nhớ): không sống lại sau Đăng xuất
        VAO.clear()
    quen()


def _duong(ten):
    return os.path.join(NHO['goc'], ten) if NHO['goc'] else ''


def quen():
    """Bỏ phiên nhớ trên máy: xoá tệp bọc rồi sổ phiên. Bộ nhớ (PHIEN) do nơi gọi lo."""
    for ten in (TEP_NHO, SO_NHO):
        p = _duong(ten)
        if p:
            try:
                os.remove(p)
            except OSError:
                pass


def nho(ma, now=None):
    """Một phiên vừa vào trọn: nhớ nó trên máy HET_NHO giây, thay phiên nhớ cũ. Bọc không được (không phải Windows, DPAPI lỗi) hay chưa có
    thư mục dữ liệu: không nhớ, phiên vẫn là phiên thường. Trả về True khi đã nhớ."""
    now = time.time() if now is None else now
    if not NHO['goc']:
        return False
    with _KHOA:
        p = PHIEN.get(ma)
        if not p or p['doi']:
            return False
        for k in [k for k, v in PHIEN.items() if v.get('nho') and k != ma]:
            del PHIEN[k]                 # mỗi máy một phiên nhớ: đăng nhập lại thì phiên nhớ cũ hết
        for k in [k for k, v in PHIEN_CHO.items() if v.get('nho')]:
            del PHIEN_CHO[k]             # kể cả bản băm của nó cất qua lần tự cập nhật
        so = {'v': 1, 'bam': _bam_ma(ma), 'tao': now, 'het': now + HET_NHO, 'tk': p['tk']}
    quen()
    try:
        boc = bao_ve(ma.encode('ascii'))
        gat.ghi_json(_duong(SO_NHO), so, ma_hoa='utf-8')      # bí mật: không .bak
        gat.ghi_de(_duong(TEP_NHO), boc)
    except Exception:
        quen()
        return False
    with _KHOA:
        p.update(nho=True, het=so['het'])
    return True


def nap_nho(thu_muc, now=None):
    """Bàn Việc vừa chạy lên: nhận lại phiên nhớ của máy. Giải tệp bọc, đối chiếu bản băm trong sổ (so hằng thời gian), hạn, mốc tài khoản.
    Trả về mã phiên; lỗi gì (giải không được, tệp hỏng, không khớp, hết hạn, bị thu hồi) cũng xoá cả sổ lẫn tệp rồi trả về '' (màn đăng nhập)."""
    now = time.time() if now is None else now
    if not NHO['goc'] or not (os.path.exists(_duong(TEP_NHO)) or os.path.exists(_duong(SO_NHO))):
        return ''
    try:
        with open(_duong(TEP_NHO), 'rb') as f:
            ma = mo_bao_ve(f.read(4096)).decode('ascii')
        with open(_duong(SO_NHO), encoding='utf-8') as f:
            so = json.load(f)
        tao, het = float(so['tao']), float(so['het'])
        hop = (re.fullmatch(r'[A-Za-z0-9_-]{20,100}', ma) and hmac.compare_digest(_bam_ma(ma), str(so['bam']))
               and 0 <= now - tao and now < het and het - tao <= HET_NHO)
    except Exception:
        hop = False
    tk = doc(thu_muc) if hop else None
    if not hop or not tk or tk.get('khoa') or tk.get('luc') != so.get('tk'):
        quen()
        return ''
    with _KHOA:
        PHIEN[ma] = {'luc': now, 'tk': so['tk'], 'doi': False, 'nho': True, 'het': het}
    return ma


def ma_vao(now=None):
    """Mã vào dùng một lần, sống 60 giây, cho cửa sổ Bàn Việc sắp tự mở khi máy đang có phiên nhớ; '' khi không có phiên nhớ.
    Chỉ tiến trình Bàn Việc tự mở cửa sổ mới gọi hàm này; chương trình khác gọi tới 127.0.0.1 không lấy được phiên."""
    now = time.time() if now is None else now
    with _KHOA:
        if not any(p.get('nho') and con_han(p, now) for p in PHIEN.values()):
            return ''
        for k in [k for k, h in VAO.items() if h <= now]:
            del VAO[k]
        while len(VAO) >= 8:
            del VAO[min(VAO, key=VAO.get)]
        m = secrets.token_urlsafe(24)
        VAO[m] = now + 60
    return m


def doi_ma_vao(thu_muc, vao, now=None):
    """Đổi một mã vào lấy mã phiên nhớ, đúng một lần. '' khi mã sai, hết hạn, đã dùng, hay phiên nhớ không còn."""
    now = time.time() if now is None else now
    if not isinstance(vao, str) or not vao:
        return ''
    b = vao.encode('utf-8', 'replace')[:100]
    with _KHOA:
        khop = ''
        for k in list(VAO):
            if hmac.compare_digest(k.encode('ascii'), b):
                khop = k
        het = VAO.pop(khop, 0) if khop else 0
        ma = next((k for k, p in PHIEN.items() if p.get('nho')), '') if het > now else ''
    return ma if ma and phien(thu_muc, ma, now) else ''
