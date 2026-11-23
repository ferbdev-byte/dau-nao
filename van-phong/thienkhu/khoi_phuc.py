# -*- coding: utf-8 -*-
"""Lấy một phiên bản tài liệu Drive máy chủ đã giữ ra ngoài kho, để người điều hành tự đưa lại lên Drive khi tài liệu bị xoá, bị sửa hỏng
hay bị chuyển đi (trang AI tài liệu → Lịch sử → Lấy bản này ra).

Dựng trên phần đã có, không làm lại: sổ phiên bản theo File ID (thienkhu/phien_ban.py; tài liệu đã mất khỏi Drive vẫn còn trong sổ) và cách tìm
tài liệu, xét quyền của trang AI tài liệu (khai_thac._tim). Chỉ lấy phiên bản có bản chép còn nguyên (SHA-256 khớp sổ). Mỗi lần lấy chép ra một
thư mục mới trong dich (ngoài kho: sổ mục lục không quét, sao lưu không chép), đặt lại tên tài liệu. Không ghi đè gì, không sửa sổ phiên bản hay
bản chép, không gọi Drive: máy chủ vẫn chỉ đọc Drive, người điều hành tự kéo tệp lên lại."""
import os
import re
import shutil
import time

from . import khai_thac, phien_ban as pb, tri_thuc as tri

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
    now = time.time() if now is None else now
    goc = os.path.join(dich, '%s %s v%d' % (time.strftime('%Y-%m-%d_%H%M%S', time.localtime(now)), fid[:10], v['n']))
    thu, i = goc, 1
    while os.path.exists(thu):
        i += 1
        thu = '%s (%d)' % (goc, i)
    os.makedirs(thu)
    den = os.path.join(thu, ten)
    shutil.copy2(os.path.join(kho, v['tep']), den + '.tam')
    if pb.sha256(den + '.tam') != v['sha']:          # bản chép vừa hỏng giữa chừng: không đưa ra bản sai
        os.remove(den + '.tam')
        os.rmdir(thu)
        return {'loi': 'Bản chép phiên bản %d/%d đọc ra không khớp SHA-256 sổ phiên bản nên không lấy ra được.' % (v['n'], v['tong'])}
    os.replace(den + '.tam', den)
    return {'duong': den, 'thu_muc': thu, 'ten': ten,
            'msg': 'Đã lấy phiên bản %d/%d của "%s" (sửa trên Drive %s) ra %s. Kéo tệp này vào đúng ngăn của bàn trên Drive (Drive for desktop '
                   'hay drive.google.com) để khôi phục; máy chủ không ghi gì lên Drive.' % (v['n'], v['tong'], ten, tri._ngay(v['luc']), den)}
