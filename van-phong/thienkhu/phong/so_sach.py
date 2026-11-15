# -*- coding: utf-8 -*-
"""Sổ Sách: nơi máy chủ nhận sổ sách kế toán.

Kế toán làm số liệu bằng công cụ quen dùng, cuối ngày bỏ file vào thư mục Ke-toan trong thư mục làm việc của mình (bàn có tài khoản kế toán).
Syncthing đưa về máy chủ, nằm ở Nhan-vien\\<Tên>\\Ke-toan. Phòng này chỉ đếm: hôm nay về mấy file, file mới nhất về lúc nào.
Nó không đọc nội dung, không đưa tên file lên trang (thẻ phòng ban đi cả về máy nhân viên), và máy chủ không lập mục lục thư mục này
nên bàn khác không xin lấy được. Lệnh duy nhất là mở thư mục đó trên màn hình máy chủ.
"""
import datetime
import os

from . import Phong

THU_MUC = 'Ke-toan'
_BO = ('~$', '.', '~syncthing~')


def dem(goc, now):
    """(tổng số file, số file về hoặc sửa hôm nay, lúc của file mới nhất) trong một thư mục sổ sách."""
    nay, tong, hom_nay, moi = datetime.date.fromtimestamp(now), 0, 0, 0.0
    for d, con, tep in os.walk(goc):
        con[:] = [c for c in con if not c.startswith('.')]
        for f in tep:
            if f.startswith(_BO) or f.lower() in ('desktop.ini', 'thumbs.db') or f.endswith('.tmp'):
                continue
            try:
                st = os.stat(os.path.join(d, f))
            except OSError:
                continue
            luc = max(st.st_mtime, st.st_ctime)      # chép một file cũ vào hôm nay thì vẫn tính là hôm nay
            tong, moi = tong + 1, max(moi, luc)
            if datetime.date.fromtimestamp(luc) == nay:
                hom_nay += 1
    return tong, hom_nay, moi


class SoSach(Phong):
    ma, ten, mau, nhip = 'sosach', 'Sổ Sách', '#0f9d7a', 30
    vai_tro = 'Sổ sách kế toán: kế toán làm số liệu như thường, cuối ngày bỏ file vào thư mục Ke-toan, máy tự đồng bộ về đây'

    def __init__(self, kho, ban=lambda: [], mo=None):
        self.kho, self.ban, self.mo = kho, ban, mo         # ban(): tên các bàn có tài khoản kế toán; mo(đường dẫn): mở thư mục trên màn hình máy chủ

    def _goc(self, ten):
        return os.path.join(self.kho, 'Nhan-vien', ten, THU_MUC)

    def kiem(self, truoc, now):
        ra = []
        for ten in self.ban():
            tong, hom_nay, moi = dem(self._goc(ten), now)
            ra.append({'ten': str(ten)[:40], 'tong': tong, 'hom_nay': hom_nay, 'moi': moi})
        return {'ban': ra}

    def su_kien(self, truoc, tt, now):
        cu = {b['ten']: b['tong'] for b in (truoc or {}).get('ban', [])}
        return ['Sổ sách kế toán: bàn %s vừa đưa về thêm %d file' % (b['ten'], b['tong'] - cu[b['ten']]) for b in tt.get('ban', []) if b['ten'] in cu and b['tong'] > cu[b['ten']]]

    def the(self, tt, now):
        ban = tt.get('ban') or []
        if not ban:
            return {'st': 'wait', 'off': False, 'pill': 'Chưa có kế toán', 'text': 'Chưa bàn nào là tài khoản kế toán',
                    'detail': 'Ở thẻ Quản lý, mục Tài khoản Bàn Việc, chọn loại Kế toán cho một bàn rồi cấp mật khẩu tạm. Người đó làm số liệu như thường, '
                              'cuối ngày bỏ file vào thư mục Ke-toan trong thư mục làm việc; file tự đồng bộ về máy chủ.'}
        hom_nay = sum(b['hom_nay'] for b in ban)
        dong = ['Bàn %s: hôm nay %d file, cả thư mục %d file%s.' % (
            b['ten'], b['hom_nay'], b['tong'], (', file mới nhất về lúc ' + datetime.datetime.fromtimestamp(b['moi']).strftime('%H:%M ngày %d/%m')) if b['moi'] else '') for b in ban]
        return {'st': 'ready' if hom_nay else 'wait', 'off': False, 'pill': 'Đã nhận' if hom_nay else 'Chưa nhận hôm nay',
                'text': ('Hôm nay đã nhận %d file sổ sách' % hom_nay) if hom_nay else 'Hôm nay chưa nhận file sổ sách nào',
                'detail': ' '.join(dong) + ' File nằm trong Nhan-vien\\<tên bàn>\\Ke-toan trên máy chủ; máy chủ không đọc nội dung và không đưa cho bàn khác.'}

    def lenh(self, tt):
        return [('mo-%d' % i, 'Mở sổ sách của bàn %s' % b['ten']) for i, b in enumerate((tt.get('ban') or [])[:4])] if self.mo else []

    def lam(self, lenh, tt):
        ban = tt.get('ban') or []
        try:
            b = ban[int(str(lenh).split('-', 1)[1])] if str(lenh).startswith('mo-') else None
        except (ValueError, IndexError):
            b = None
        if not b or not self.mo:
            return Phong.lam(self, lenh, tt)
        goc = self._goc(b['ten'])
        if not os.path.isdir(goc):
            return {'error': 'Bàn %s chưa đưa file sổ sách nào về.' % b['ten']}
        self.mo(goc)
        return {'msg': 'Đã mở thư mục sổ sách của bàn %s trên màn hình máy host.' % b['ten']}

    def bao_cao(self, tt):
        ban = tt.get('ban') or []
        if not ban:
            return ''
        n = sum(b['hom_nay'] for b in ban)
        return 'Sổ sách kế toán: hôm nay %s' % ('đã nhận %d file' % n if n else 'chưa nhận file nào')
