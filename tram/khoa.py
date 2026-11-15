# -*- coding: utf-8 -*-
"""Khoá của Bàn Việc: phải đăng nhập mới vào được.

Tài khoản do người điều hành đặt trên máy chủ, mỗi bàn một tài khoản. Máy chủ ghi file tài khoản vào _hop-thu\\tai-khoan của đúng bàn đó
(van-phong/thienkhu/tai_khoan.py); Syncthing đưa về máy này. File chỉ có muối và mã băm PBKDF2 của mật khẩu, không có mật khẩu.
File có tên lớn nhất là bản đang dùng. Máy chủ đổi mật khẩu, khoá hay đổi quyền thì mọi phiên đang mở ở đây hết hiệu lực.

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

THU_MUC = 'tai-khoan'
KIEU = 'pbkdf2-sha256'
HET_PHIEN = 12 * 3600          # không dùng quá lâu thì phải đăng nhập lại
SAI_TOI_DA = 5                 # gõ sai tới lần này thì phải chờ
PHIEN = {}                     # mã phiên -> {'luc': lần dùng gần nhất, 'tk': mốc 'luc' của tài khoản lúc đăng nhập}
SAI = {'so': 0, 'toi': 0.0}
_KHOA = threading.Lock()


def doc(thu_muc):
    """Bản tài khoản đang dùng, hoặc None. Chỉ xét file có tên lớn nhất: nó hỏng thì coi như chưa có tài khoản, không lùi về bản cũ."""
    d = os.path.join(thu_muc, '_hop-thu', THU_MUC)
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


def tinh_trang(thu_muc):
    """Cho màn hình khoá: bàn này có tài khoản chưa, có đang bị khoá không."""
    tk = doc(thu_muc)
    return {'co_tk': bool(tk), 'bi_khoa': bool(tk and tk.get('khoa'))}


def dang_nhap(thu_muc, mat_khau, now=None):
    """Kiểm mật khẩu. Trả về (mã phiên, '') khi đúng, ('', lời báo) khi không."""
    now = time.time() if now is None else now
    with _KHOA:
        if now < SAI['toi']:
            return '', 'Gõ sai nhiều lần. Chờ %d giây rồi thử lại.' % max(1, int(SAI['toi'] - now))
    tk = doc(thu_muc)
    if not tk:
        return '', 'Bàn này chưa có tài khoản. Nhờ người điều hành đặt mật khẩu cho bàn này trên máy chủ.'
    if tk.get('khoa'):
        return '', 'Tài khoản của bàn này đang bị khoá. Hỏi người điều hành.'
    mat_khau = mat_khau if isinstance(mat_khau, str) else ''
    dung = bool(mat_khau) and len(mat_khau) <= 200 and hmac.compare_digest(
        hashlib.pbkdf2_hmac('sha256', mat_khau.encode('utf-8'), bytes.fromhex(tk['muoi']), int(tk['vong'])).hex(), str(tk['bam']))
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
        PHIEN[ma] = {'luc': now, 'tk': tk.get('luc')}
    return ma, ''


def phien(thu_muc, ma, now=None):
    """Tài khoản của một phiên còn hiệu lực, hoặc None. Tài khoản đổi trên máy chủ (mật khẩu, khoá, quyền) thì phiên cũ hết hiệu lực."""
    now = time.time() if now is None else now
    with _KHOA:
        p = PHIEN.get(ma or '')
        if not p:
            return None
        if now - p['luc'] > HET_PHIEN:
            del PHIEN[ma]
            return None
    tk = doc(thu_muc)
    with _KHOA:
        if not tk or tk.get('khoa') or tk.get('luc') != p['tk']:
            PHIEN.pop(ma, None)
            return None
        p['luc'] = now
    return tk


def dang_xuat(ma):
    with _KHOA:
        PHIEN.pop(ma or '', None)
