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
"""
import hashlib
import hmac
import json
import os
import secrets
import threading
import time

THU_MUC = 'tai-khoan'          # bản do máy chủ cấp
RIENG = 'mat-khau'             # bản người dùng tự đặt, do Bàn Việc ghi
KIEU = 'pbkdf2-sha256'
VONG = 600000
HET_PHIEN = 12 * 3600          # không dùng quá lâu thì phải đăng nhập lại
SAI_TOI_DA = 5                 # gõ sai tới lần này thì phải chờ
PHIEN = {}                     # mã phiên -> {'luc': lần dùng gần nhất, 'tk': mốc 'luc' của tài khoản lúc đăng nhập, 'doi': còn phải đặt tên và mật khẩu mới}
SAI = {'so': 0, 'toi': 0.0}
_KHOA = threading.Lock()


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
    return {'co_tk': bool(tk), 'bi_khoa': bool(tk and tk.get('khoa')), 'ten': ' '.join(str((r or {}).get('ten') or '').split())[:40]}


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
    dung = _khop(mat_khau, r or tk)        # đã đặt mật khẩu riêng thì chỉ mật khẩu đó dùng được, mật khẩu tạm hết tác dụng
    with _KHOA:
        if not dung:
            SAI['so'] += 1
            if SAI['so'] >= SAI_TOI_DA:
                SAI['toi'] = now + min(900, 30 * 2 ** (SAI['so'] - SAI_TOI_DA))
            return '', 'Mật khẩu không đúng.'
        SAI.update(so=0, toi=0.0)
        for k in [k for k, p in PHIEN.items() if now - p['luc'] > HET_PHIEN]:
            del PHIEN[k]
        ma = secrets.token_urlsafe(32)
        PHIEN[ma] = {'luc': now, 'tk': tk.get('luc'), 'doi': not r and bool(tk.get('tam'))}
    return ma, ''


PHIEN_CHO = {}                 # mã băm của mã phiên -> phiên, nhận lại từ bản Bàn Việc vừa tự thay mình (cat_phien, nhan_phien)


def _bam_ma(ma):
    return hashlib.sha256(str(ma).encode('utf-8')).hexdigest()


def cat_phien(p, now=None):
    """Ngay trước khi Bàn Việc tự thay bản mới: cất các phiên đang mở vào một file nhỏ để bản mới nhận lại, người dùng khỏi đăng nhập lại sau một lần cập nhật.
    File chỉ chứa mã băm của mã phiên (cầm file không vào được), bản mới đọc xong là xoá, và quá ba phút thì không nhận."""
    now = time.time() if now is None else now
    with _KHOA:
        ds = {_bam_ma(k): dict(v) for k, v in PHIEN.items() if now - v['luc'] <= HET_PHIEN}
    try:
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({'luc': now, 'ds': ds}, f)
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
        if now - p['luc'] > HET_PHIEN:
            del PHIEN[ma]
            return None, None
    tk = doc(thu_muc)
    with _KHOA:
        if not tk or tk.get('khoa') or tk.get('luc') != p['tk']:
            PHIEN.pop(ma, None)
            return None, None
        p['luc'] = now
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
            with open(os.path.join(d, '%015d.json' % so), 'x', encoding='utf-8', newline='\n') as f:
                json.dump(ban, f, ensure_ascii=False)
            break
        except FileExistsError:
            so += 1
    with _KHOA:
        p['doi'] = False
    return ''


def dang_xuat(ma):
    with _KHOA:
        PHIEN.pop(ma or '', None)
