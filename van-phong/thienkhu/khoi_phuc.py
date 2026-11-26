# -*- coding: utf-8 -*-
"""Lấy một phiên bản tài liệu Drive máy chủ đã giữ ra ngoài kho, để người điều hành tự đưa lại lên Drive khi tài liệu bị xoá, bị sửa hỏng
hay bị chuyển đi (trang AI tài liệu → Lịch sử → Lấy bản này ra).

Dựng trên phần đã có, không làm lại: sổ phiên bản theo File ID (thienkhu/phien_ban.py; tài liệu đã mất khỏi Drive vẫn còn trong sổ) và cách tìm
tài liệu, xét quyền của trang AI tài liệu (khai_thac._tim). Chỉ lấy phiên bản có bản chép còn nguyên (SHA-256 khớp sổ). Mỗi lần lấy chép ra một
thư mục mới trong dich (máy chủ đặt ở Luu-tru\\_Khoi-phuc: sao lưu mã hoá chép cùng kho, sổ mục lục không quét), đặt lại tên tài liệu.
Thư mục dich chỉ tài khoản đang chạy máy chủ, SYSTEM và nhóm Administrators mở được (bao_ve); không khoá được thì không chép ra.
Không ghi đè gì, không sửa sổ phiên bản hay bản chép, không gọi Drive: máy chủ vẫn chỉ đọc Drive, người điều hành tự kéo tệp lên lại."""
import os
import re
import shutil
import subprocess
import tempfile
import time

from . import ghi_an_toan as gat, khai_thac, phien_ban as pb, tri_thuc as tri

_CAM = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_TEN_HE = {'CON', 'PRN', 'AUX', 'NUL'} | {'COM%d' % i for i in range(1, 10)} | {'LPT%d' % i for i in range(1, 10)}


def ten_an_toan(ten, duoi=''):
    """Tên tệp đặt được trên Windows: bỏ ký tự cấm, dấu chấm và khoảng trắng cuối, tên dành riêng của Windows; thêm đuôi của bản chép khi thiếu
    (Google Docs trên Drive không có đuôi, bản kéo về là .docx)."""
    t = _CAM.sub('_', str(ten or '')).strip().rstrip('. ')
    if duoi and not t.lower().endswith(duoi.lower()):
        t += duoi
    goc, d = os.path.splitext(t)
    goc = goc[:150 - len(d)] if len(t) > 150 else goc
    if goc.split('.')[0].upper() in _TEN_HE or not goc.strip(' .'):
        goc = '_' + goc
    return goc + d


_HE, _QUAN_TRI = 'S-1-5-18', 'S-1-5-32-544'          # SYSTEM, nhóm Administrators
_TEN_SDDL = {'SY': _HE, 'BA': _QUAN_TRI}


def _chay(lenh):
    return subprocess.run(lenh, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def sid_toi():
    """SID của tài khoản đang chạy máy chủ (whoami), '' khi không đọc được."""
    m = re.search(rb'"(S-1-5-[0-9-]+)"', _chay(['whoami', '/user', '/fo', 'csv', '/nh']).stdout)
    return m.group(1).decode('ascii') if m else ''


def _dat_quyen(p, sid):
    """Đặt lại toàn bộ quyền bằng icacls (không cần quyền quản trị): bỏ mọi mục đang có, bỏ kế thừa từ ổ đĩa, chỉ cấp đúng ba mục."""
    _chay(['icacls', p, '/reset', '/q'])
    _chay(['icacls', p, '/inheritance:r', '/grant:r', '*%s:(OI)(CI)F' % sid, '*%s:(OI)(CI)F' % _HE, '*%s:(OI)(CI)F' % _QUAN_TRI, '/q'])


def doc_quyen(p):
    """(đã bỏ kế thừa chưa, {SID của mọi mục quyền}) đọc lại bằng icacls /save (SDDL, không phụ thuộc ngôn ngữ của Windows)."""
    d = tempfile.mkdtemp(prefix='quyen-')
    try:
        _chay(['icacls', p, '/save', os.path.join(d, 'acl'), '/q'])
        with open(os.path.join(d, 'acl'), 'rb') as f:
            s = f.read().decode('utf-16-le', 'replace').lstrip('﻿')
    except OSError:
        return False, set()
    finally:
        shutil.rmtree(d, ignore_errors=True)
    m = re.search(r'D:([A-Z]*)((?:\([^)]*\))*)', s)
    if not m:
        return False, set()
    muc = [x.split(';') for x in re.findall(r'\(([^)]*)\)', m.group(2))]
    if any(len(x) < 6 or x[0] != 'A' for x in muc):     # mục lạ hay mục cấm: không coi là đúng
        return False, {'?'}
    return 'P' in m.group(1), {_TEN_SDDL.get(x[5], x[5]) for x in muc}


def bao_ve(thu_muc):
    """Chỉ tài khoản đang chạy máy chủ, SYSTEM và Administrators mở được thu_muc và mọi thứ bên trong: đặt lại toàn bộ quyền, bỏ kế thừa từ ổ đĩa
    (trên ổ C, mọi tài khoản trên máy được đọc), không giữ mục cũ nào. Trả về True khi đã đặt và đọc lại thấy đúng ba mục đó."""
    os.makedirs(thu_muc, exist_ok=True)
    if os.name != 'nt':
        os.chmod(thu_muc, 0o700)
        return (os.stat(thu_muc).st_mode & 0o077) == 0
    try:
        p, toi = os.path.abspath(thu_muc), sid_toi()
        if not toi:
            return False
        _dat_quyen(p, toi)
        bo_ke_thua, co = doc_quyen(p)
    except (OSError, subprocess.SubprocessError):
        return False
    return bo_ke_thua and co == {toi, _HE, _QUAN_TRI}


def lay_ban(kho, db, fid, n, dich, now=None, nguoi=None):
    """Chép phiên bản n của tài liệu fid ra dich\\<ngày giờ> <10 ký tự đầu File ID> v<n>\\<tên tài liệu>.
    Trả về {'duong', 'thu_muc', 'ten', 'msg'}, hay {'loi'} khi không có, không được đọc, hay bản chép trên máy chủ hỏng."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return {'loi': 'Chọn một phiên bản để lấy ra.'}
    k = tri._Kho(kho, db)
    h, loi = khai_thac._tim(k, nguoi, fid)
    if not h:
        return {'loi': loi}
    row, doc, _tt, _vs = h
    v = next((x for x in doc if x['n'] == n), None)
    if v is None:
        return {'loi': 'Không có phiên bản đó, hoặc bạn không được đọc phiên bản đó.'}
    if not pb.ban_dung(kho, v):
        return {'loi': 'Bản chép phiên bản %d/%d trên máy chủ hỏng hay mất (lệch SHA-256 sổ phiên bản) nên không lấy ra được.' % (v['n'], v['tong'])}
    ten = ten_an_toan(tri._ten(v['o'][-1], v, row), os.path.splitext(v['tep'])[1])
    if not bao_ve(dich):
        return {'loi': 'Không khoá được quyền truy cập thư mục %s (chỉ tài khoản chạy máy chủ và quản trị máy được mở) nên không chép tài liệu ra.' % dich}
    now = time.time() if now is None else now
    goc = os.path.join(dich, '%s %s v%d' % (time.strftime('%Y-%m-%d_%H%M%S', time.localtime(now)), fid[:10], v['n']))
    thu, i = goc, 1
    while os.path.exists(thu):
        i += 1
        thu = '%s (%d)' % (goc, i)
    os.makedirs(thu)
    den = os.path.join(thu, ten)
    tam = os.path.join(thu, os.path.basename(gat.ten_tam(den, giu=False)))   # tạm nằm trong thư mục đã khoá quyền, không ra .dang-ghi
    shutil.copy2(os.path.join(kho, v['tep']), tam)
    if pb.sha256(tam) != v['sha']:          # bản chép vừa hỏng giữa chừng: không đưa ra bản sai
        gat._xoa(tam)                       # chỉ bản tạm của lượt chép này (copy2 có thể mang cờ chỉ đọc của bản trong kho)
        try:
            os.rmdir(thu)                   # thư mục vừa tạo: chỉ bỏ khi đã trống, không xoá đệ quy
        except OSError:
            pass
        return {'loi': 'Bản chép phiên bản %d/%d đọc ra không khớp SHA-256 sổ phiên bản nên không lấy ra được.' % (v['n'], v['tong'])}
    gat.thay_tam(tam, den)
    return {'duong': den, 'thu_muc': thu, 'ten': ten,
            'msg': 'Đã lấy phiên bản %d/%d của "%s" (sửa trên Drive %s) ra %s. Kéo tệp này vào đúng ngăn của bàn trên Drive (Drive for desktop '
                   'hay drive.google.com) để khôi phục; máy chủ không ghi gì lên Drive.' % (v['n'], v['tong'], ten, tri._ngay(v['luc']), den)}
