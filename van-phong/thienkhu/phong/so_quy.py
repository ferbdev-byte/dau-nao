# -*- coding: utf-8 -*-
"""Sổ Quỹ: sổ thu chi của công ty, do bàn có quyền kế toán ghi ngay trong Bàn Việc (tram/so_quy.py).

Máy chủ không đọc cuốn sổ. Nó chỉ đọc bản tóm tắt Bàn Việc ghi cạnh sổ (Nhan-vien\\<Tên>\\_so-quy\\tom-tat.json): tiền đang có ở từng quỹ,
thu chi trong tháng, công nợ. Bản tóm tắt chỉ có số; tên người và nội dung từng khoản không rời máy của kế toán ngoài đường đồng bộ.
Phòng này không có lệnh nào: máy chủ không ghi được vào sổ.
"""
import json
import os

from ..mien import khoang
from . import Phong

THU_MUC, TOM = '_so-quy', 'tom-tat.json'
TRAN = 10 ** 13


def tien(n):
    return format(int(n), ',').replace(',', '.') + ' đ'


class SoQuy(Phong):
    ma, ten, mau, nhip = 'soquy', 'Sổ Quỹ', '#0f9d7a', 30
    vai_tro = 'Sổ thu chi của công ty: tiền vào, tiền ra, tiền đang có và công nợ, do kế toán ghi trong Bàn Việc'

    def __init__(self, kho, nguoi=lambda: []):
        self.kho, self.nguoi = kho, nguoi          # nguoi(): tên các bàn trong kho

    def _doc(self, ten):
        p = os.path.join(self.kho, 'Nhan-vien', ten, THU_MUC, TOM)
        try:
            with open(p, encoding='utf-8') as f:
                d = json.loads(f.read(4000))
            so = lambda v: v if isinstance(v, int) and not isinstance(v, bool) and abs(v) <= TRAN else 0     # noqa: E731
            q = d.get('quy') if isinstance(d.get('quy'), dict) else {}
            return {'ten': ten, 'tien_mat': so(q.get('tien-mat')), 'ngan_hang': so(q.get('ngan-hang')), 'thu': so(d.get('thu')), 'chi': so(d.get('chi')),
                    'phai_thu': so(d.get('phai_thu')), 'phai_tra': so(d.get('phai_tra')), 'so_khoan': so(d.get('so_khoan')),
                    'thang': str(d.get('thang') or '')[:7], 'luc': os.path.getmtime(p)}
        except (OSError, ValueError, AttributeError):
            return None

    def kiem(self, truoc, now):
        return {'ban': [b for b in (self._doc(n) for n in self.nguoi()) if b]}

    def su_kien(self, truoc, tt, now):
        cu = {b['ten']: b['so_khoan'] for b in (truoc or {}).get('ban', [])}
        return ['Sổ quỹ: bàn %s ghi thêm %d khoản' % (b['ten'], b['so_khoan'] - cu[b['ten']]) for b in tt.get('ban', []) if b['ten'] in cu and b['so_khoan'] > cu[b['ten']]]

    def the(self, tt, now):
        ban = tt.get('ban') or []
        if not ban:
            return {'st': 'wait', 'off': False, 'pill': 'Chưa mở sổ', 'text': 'Chưa bàn nào ghi sổ thu chi',
                    'detail': 'Sổ thu chi là giao diện của tài khoản kế toán. Ở thẻ Quản lý, mục Tài khoản Bàn Việc, chọn loại Kế toán cho một bàn rồi cấp mật khẩu tạm; '
                              'người đó mở Bàn Việc sẽ ra màn hình Sổ thu chi. Máy chủ chỉ đọc các con số tổng, không ghi được vào sổ.'}
        tm, nh = sum(b['tien_mat'] for b in ban), sum(b['ngan_hang'] for b in ban)
        dong = ['Bàn %s: tiền mặt %s, ngân hàng %s; tháng %s thu %s, chi %s; phải thu %s, phải trả %s; %d khoản đã ghi, sổ đổi lần cuối %s trước.' % (
            b['ten'], tien(b['tien_mat']), tien(b['ngan_hang']), '/'.join(reversed(b['thang'].split('-'))) or 'này', tien(b['thu']), tien(b['chi']),
            tien(b['phai_thu']), tien(b['phai_tra']), b['so_khoan'], khoang(max(0, now - b['luc']))) for b in ban]
        return {'st': 'ready', 'off': False, 'pill': 'Đang ghi', 'text': 'Tiền mặt %s, ngân hàng %s' % (tien(tm), tien(nh)),
                'detail': ' '.join(dong) + ' Đây là số theo sổ do kế toán ghi; máy chủ không ghi được vào sổ.'}

    def bao_cao(self, tt):
        ban = tt.get('ban') or []
        if not ban:
            return ''
        return 'Sổ quỹ: tiền mặt %s, ngân hàng %s, phải thu %s, phải trả %s' % tuple(tien(sum(b[k] for b in ban)) for k in ('tien_mat', 'ngan_hang', 'phai_thu', 'phai_tra'))
