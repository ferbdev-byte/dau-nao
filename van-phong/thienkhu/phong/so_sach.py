# -*- coding: utf-8 -*-
"""Sổ Sách: nơi máy chủ nhận sổ sách kế toán và giữ bản riêng của công ty.

Kế toán làm số liệu bằng công cụ quen dùng, cuối ngày bỏ file vào thư mục Ke-toan trong thư mục làm việc của mình (bàn có tài khoản kế toán).
Syncthing đưa về máy chủ, nằm ở Nhan-vien\\<Tên>\\Ke-toan. Thư mục đó đồng bộ hai chiều: người dùng xoá hay sửa trên máy mình thì bản ở đây
đổi theo. Sổ sách là của công ty, không phải của người đang ngồi bàn đó, nên mỗi file về tới nơi được chép ngay một bản vào kho của công ty,
Luu-tru\\_Ke-toan\\<năm-tháng>\\<ngày>\\<bàn>\\, chỉ nằm trên máy chủ. Kho này chỉ thêm: mỗi file mỗi ngày một bản (bản cuối của ngày đó),
bản của ngày đã qua không bao giờ bị đổi, và không gì bị xoá theo người dùng. Người nghỉ, máy hỏng, thư mục bị xoá thì công ty vẫn còn đủ.

Phòng này không đọc nội dung, không đưa tên file lên trang (thẻ phòng ban đi cả về máy nhân viên). Máy chủ không lập mục lục cả hai thư mục
nên bàn khác không xin lấy được. Lệnh của phòng chỉ là mở các thư mục đó trên màn hình máy chủ.
"""
import datetime
import json
import os
import shutil

from . import VUA, Phong

THU_MUC = 'Ke-toan'
LUU = os.path.join('Luu-tru', '_Ke-toan')     # kho sổ sách của công ty; tên bắt đầu bằng gạch dưới nên sổ mục lục tài liệu bỏ qua
SO = '_so.json'                               # sổ ghi bản nào của file nào đã được giữ, để không chép lại
_BO = ('~$', '.', '~syncthing~')


def liet_ke(goc):
    """Mọi file trong thư mục sổ sách của một bàn: [(đường dẫn tương đối, số byte, giờ sửa, lúc về)]. Bỏ file tạm và file ẩn."""
    ra = []
    for d, con, tep in os.walk(goc):
        con[:] = [c for c in con if not c.startswith('.')]
        for f in tep:
            if f.startswith(_BO) or f.lower() in ('desktop.ini', 'thumbs.db') or f.endswith('.tmp'):
                continue
            p = os.path.join(d, f)
            try:
                if os.path.islink(p):
                    continue
                st = os.stat(p)
            except OSError:
                continue
            ra.append((os.path.relpath(p, goc), st.st_size, st.st_mtime, max(st.st_mtime, st.st_ctime)))   # chép một file cũ vào hôm nay thì vẫn tính là hôm nay
    return ra


def dem(ds, now):
    """(tổng số file, số file về hoặc sửa hôm nay, lúc của file mới nhất) từ danh sách của liet_ke."""
    nay = datetime.date.fromtimestamp(now)
    return len(ds), sum(1 for x in ds if datetime.date.fromtimestamp(x[3]) == nay), max((x[3] for x in ds), default=0.0)


def giu(goc, ds, luu, ban, so, now):
    """Chép vào kho của công ty những file sổ sách mới về hoặc vừa đổi của một bàn. Trả về (số bản vừa giữ, số file chép không được).

    Bản mới luôn vào thư mục của ngày hôm nay (ngày máy chủ nhận), nên bản của ngày đã qua không bao giờ bị đè. File bị xoá ở nguồn thì không
    làm gì; file bị làm rỗng thì không chép, bản đã giữ vẫn còn. `so` là sổ {bàn/đường dẫn: [số byte, giờ sửa, ngày giữ]}, được sửa tại chỗ."""
    nay = datetime.date.fromtimestamp(now)
    thu = os.path.join(luu, nay.strftime('%Y-%m'), nay.isoformat(), ban)
    moi = loi = 0
    for rel, size, mtime, _luc in ds:
        khoa, dau = ban + '/' + rel.replace(os.sep, '/'), [size, int(mtime * 1000)]
        if not size or (so.get(khoa) or [])[:2] == dau:
            continue
        dich = os.path.join(thu, rel)
        try:
            os.makedirs(os.path.dirname(dich), exist_ok=True)
            shutil.copyfile(os.path.join(goc, rel), dich + '.tam')
            if os.path.getsize(dich + '.tam') != size:      # file đang đổi dở: lượt sau chép lại
                os.remove(dich + '.tam')
                continue
            os.replace(dich + '.tam', dich)
        except OSError:                                     # ổ đầy, tên quá dài, bản trong kho đang được mở: lượt sau thử lại
            loi += 1
            try:
                os.remove(dich + '.tam')
            except OSError:
                pass
            continue
        try:
            os.utime(dich, (mtime, mtime))                  # giữ giờ sửa của bản gốc cho dễ đối chiếu
        except OSError:
            pass
        so[khoa] = dau + [nay.isoformat()]
        moi += 1
    return moi, loi


class SoSach(Phong):
    ma, ten, mau, nhip = 'sosach', 'Sổ Sách', '#0f9d7a', 30
    vai_tro = 'Sổ sách kế toán: kế toán làm số liệu như thường, cuối ngày bỏ file vào thư mục Ke-toan, máy tự đồng bộ về đây và công ty giữ bản riêng'

    def __init__(self, kho, ban=lambda: [], mo=None):
        self.kho, self.ban, self.mo = kho, ban, mo         # ban(): tên các bàn có tài khoản kế toán; mo(đường dẫn): mở thư mục trên màn hình máy chủ
        self.luu, self._so = os.path.join(kho, LUU), None

    def _goc(self, ten):
        return os.path.join(self.kho, 'Nhan-vien', ten, THU_MUC)

    def _doc_so(self):
        if self._so is None:
            try:
                with open(os.path.join(self.luu, SO), encoding='utf-8') as f:
                    d = json.load(f).get('ds')
                self._so = d if isinstance(d, dict) else {}
            except (OSError, ValueError, AttributeError):
                self._so = {}       # mất sổ thì chép lại một lượt vào ngày hôm nay: thừa bản, không mất gì
        return self._so

    def _ghi_so(self):
        p = os.path.join(self.luu, SO)
        try:
            os.makedirs(self.luu, exist_ok=True)
            with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
                json.dump({'v': 1, 'ds': self._so}, f, ensure_ascii=False)
            os.replace(p + '.tmp', p)
        except OSError:
            pass

    def kiem(self, truoc, now):
        so, ra, doi = self._doc_so(), [], 0
        for ten in self.ban():
            goc = self._goc(ten)
            ds = liet_ke(goc)
            tong, hom_nay, moi = dem(ds, now)
            vua, loi = giu(goc, ds, self.luu, ten, so, now)
            doi += vua
            ra.append({'ten': str(ten)[:40], 'tong': tong, 'hom_nay': hom_nay, 'moi': moi, 'giu': sum(1 for k in so if k.startswith(ten + '/')), 'loi': loi})
        if doi:
            self._ghi_so()
        return {'ban': ra, 'giu': len(so)}

    def su_kien(self, truoc, tt, now):
        cu = {b['ten']: b['tong'] for b in (truoc or {}).get('ban', [])}
        return ['Sổ sách kế toán: bàn %s vừa đưa về thêm %d file' % (b['ten'], b['tong'] - cu[b['ten']]) for b in tt.get('ban', []) if b['ten'] in cu and b['tong'] > cu[b['ten']]]

    def the(self, tt, now):
        ban = tt.get('ban') or []
        kho = ' Công ty giữ bản riêng của từng file trong Luu-tru\\_Ke-toan trên máy chủ, xếp theo ngày: người dùng xoá hay sửa trên máy mình thì bản đã giữ vẫn còn.'
        if not ban:
            return {'st': 'wait', 'off': False, 'pill': 'Chưa có kế toán', 'text': 'Chưa bàn nào là tài khoản kế toán',
                    'detail': 'Ở thẻ Quản lý, mục Tài khoản Bàn Việc, chọn loại Kế toán cho một bàn rồi cấp mật khẩu tạm. Người đó làm số liệu như thường, '
                              'cuối ngày bỏ file vào thư mục Ke-toan trong thư mục làm việc; file tự đồng bộ về máy chủ.' + kho}
        hom_nay = sum(b['hom_nay'] for b in ban)
        dong = ['Bàn %s: hôm nay %d file, đang có %d file, công ty đã giữ %d file%s.' % (
            b['ten'], b['hom_nay'], b['tong'], b.get('giu', 0), (', file mới nhất về lúc ' + datetime.datetime.fromtimestamp(b['moi']).strftime('%H:%M ngày %d/%m')) if b['moi'] else '') for b in ban]
        return {'st': 'ready' if hom_nay else 'wait', 'off': False, 'pill': 'Đã nhận' if hom_nay else 'Chưa nhận hôm nay',
                'text': ('Hôm nay đã nhận %d file sổ sách' % hom_nay) if hom_nay else 'Hôm nay chưa nhận file sổ sách nào',
                'detail': ' '.join(dong) + kho + ' Máy chủ không đọc nội dung và không đưa cho bàn khác.'}

    def can_de_y(self, tt, now):
        return [{'muc': VUA, 'ma': 'sosach-chua-giu', 'text': 'Có %d file sổ sách của bàn %s chưa chép được vào kho của công ty.' % (b['loi'], b['ten']),
                 'goi_y': 'Thường do ổ đầy hoặc tên file quá dài. Máy chủ tự thử lại mỗi nửa phút; còn mãi thì xem server.log.'} for b in (tt.get('ban') or []) if b.get('loi')]

    def lenh(self, tt):
        if not self.mo:
            return []
        return ([('mo-kho', 'Mở kho sổ sách của công ty')] if tt.get('giu') else []) + [('mo-%d' % i, 'Mở sổ sách của bàn %s' % b['ten']) for i, b in enumerate((tt.get('ban') or [])[:4])]

    def lam(self, lenh, tt):
        if lenh == 'mo-kho' and self.mo:
            if not os.path.isdir(self.luu):
                return {'error': 'Kho sổ sách của công ty chưa có file nào.'}
            self.mo(self.luu)
            return {'msg': 'Đã mở kho sổ sách của công ty trên màn hình máy host.'}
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
