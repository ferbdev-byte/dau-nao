# -*- coding: utf-8 -*-
"""Sổ Sách: nơi máy chủ nhận sổ sách kế toán và giữ bản riêng của công ty.

Kế toán làm số liệu bằng công cụ quen dùng, cuối ngày bỏ file vào thư mục Ke-toan trong thư mục làm việc của mình (bàn có tài khoản kế toán).
Syncthing đưa về máy chủ, nằm ở Nhan-vien\\<Tên>\\Ke-toan. Thư mục đó đồng bộ hai chiều: người dùng xoá hay sửa trên máy mình thì bản ở đây
đổi theo. Sổ sách là của công ty, không phải của người đang ngồi bàn đó, nên mỗi file về tới nơi được chép ngay một bản vào kho của công ty,
Luu-tru\\_Ke-toan\\<năm-tháng>\\<ngày>\\<bàn>\\, chỉ nằm trên máy chủ. Kho này chỉ thêm: mỗi file mỗi ngày một bản (bản cuối của ngày đó),
bản của ngày đã qua không bao giờ bị đổi, và không gì bị xoá theo người dùng. Người nghỉ, máy hỏng, thư mục bị xoá thì công ty vẫn còn đủ.

Phòng này không đưa tên file hay con số nào lên trang (thẻ phòng ban đi cả về máy nhân viên). Máy chủ không lập mục lục cả hai thư mục
nên bàn khác không xin lấy được.

Quy trình sổ quỹ. Khi công ty đã cài quy trình sổ quỹ (kỹ năng chung so-quy: tờ hướng dẫn và file mẫu, người điều hành cài bằng một lần bấm),
mỗi bản sổ quỹ vừa vào kho được kiểm bằng mã (thienkhu/so_quy.py) và kết quả nằm trong Luu-tru\\_Ke-toan\\_kiem, chỉ trên máy chủ.
Chưa cài thì phòng này không mở file nào ra đọc. Các file sổ sách khác vẫn chỉ được đếm và giữ, không đọc nội dung.
"""
import datetime
import json
import os
import re
import shutil

from .. import hop_thu, so_quy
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


QT = 'quy-trinh'                              # trong hộp thư của bàn kế toán: bản các quy trình của công ty dành cho bàn kế toán
_MA = re.compile(r'[a-z0-9][a-z0-9\-]{0,39}$')
MAU_TOI_DA = 5000000


def _cua_ke_toan(p):
    """Tờ hướng dẫn này có dòng `ban: ke-toan` ở phần đầu không."""
    try:
        with open(p, encoding='utf-8-sig', errors='replace') as f:
            chu = f.read(4000).replace('\r\n', '\n')
    except OSError:
        return False
    cuoi = chu.find('\n---', 4) if chu.startswith('---\n') else -1
    return cuoi > 0 and any(re.fullmatch(r'ban:\s*["\']?ke-toan["\']?\s*', ln) for ln in chu[4:cuoi].split('\n'))


def dua_quy_trinh(kn, hop):
    """Đặt vào hộp thư của một bàn kế toán bản các quy trình công ty soạn cho bàn kế toán (tờ hướng dẫn và file mẫu), và giữ cho khớp với kỹ năng chung.

    Bàn Việc vốn lấy quy trình từ thư mục Chung. Máy nào chưa thấy thư mục đó thì bàn kế toán trắng trơn. Thư mục làm việc của bàn thì luôn đồng bộ được,
    nên bản trong hộp thư bảo đảm người ngồi bàn luôn có mẫu và tờ hướng dẫn. Chỉ ghi khi nội dung khác; danh-sach.json nói những quy trình nào còn dùng.
    Trả về số file vừa ghi."""
    try:
        ma_ds = [m for m in sorted(os.listdir(kn)) if _MA.match(m) and _cua_ke_toan(os.path.join(kn, m, 'SKILL.md'))][:12]
    except OSError:
        ma_ds = []
    dich, n = os.path.join(hop, QT), 0
    if not ma_ds and not os.path.isdir(dich):
        return 0

    def dat(p, du):
        try:
            with open(p, 'rb') as f:
                if f.read(MAU_TOI_DA + 1) == du:
                    return 0
        except OSError:
            pass
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + '.tam', 'wb') as f:
            f.write(du)
        os.replace(p + '.tam', p)
        return 1
    for m in ma_ds:
        for f in sorted(os.listdir(os.path.join(kn, m))):
            nguon = os.path.join(kn, m, f)
            if not (f == 'SKILL.md' or (f.lower().startswith('mau-') and f.lower().endswith(('.csv', '.xlsx')))) or not os.path.isfile(nguon) or os.path.getsize(nguon) > MAU_TOI_DA:
                continue
            with open(nguon, 'rb') as fh:
                n += dat(os.path.join(dich, m, f), fh.read())
    n += dat(os.path.join(dich, 'danh-sach.json'), json.dumps({'v': 1, 'ds': ma_ds}).encode('utf-8'))
    return n


class SoSach(Phong):
    ma, ten, mau, nhip = 'sosach', 'Sổ Sách', '#0f9d7a', 30
    vai_tro = 'Sổ sách kế toán: kế toán làm số liệu như thường, cuối ngày bỏ file vào thư mục Ke-toan, máy tự đồng bộ về đây và công ty giữ bản riêng'

    def __init__(self, kho, ban=lambda: [], mo=None, kn=None, cai=None):
        self.kho, self.ban, self.mo = kho, ban, mo         # ban(): tên các bàn có tài khoản kế toán; mo(đường dẫn): mở thư mục hay file trên màn hình máy chủ
        self.kn, self.cai = kn, cai                        # kn: thư mục kỹ năng chung của công ty; cai(): cài quy trình sổ quỹ vào đó, trả về {'msg'} hoặc {'error'}
        self.luu, self._so = os.path.join(kho, LUU), None
        self.thu_kiem, self._da_kiem = os.path.join(self.luu, so_quy.THU_KIEM), None   # _da_kiem: sổ -> (bản đã kiểm, số chỗ sai, số chỗ nên xem, lúc kiểm)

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

    def _co_quy_trinh(self):
        return bool(self.kn) and os.path.isfile(os.path.join(self.kn, so_quy.MA, 'SKILL.md'))

    def _soat(self, ten, ds, so, now):
        """Kiểm những sổ quỹ của một bàn mà bản trong kho chưa được kiểm. Trả về số đếm cho thẻ: {'so', 'sai', 'nhac', 'luc'}, chỉ tính sổ còn nằm ở bàn đó."""
        if self._da_kiem is None:
            self._da_kiem = {b['khoa']: (list(b.get('dau') or []), b['kq'].get('so_sai', 0), b['kq'].get('so_nhac', 0), b.get('luc', 0)) for b in so_quy.liet_ke(self.thu_kiem)}
        ra = {'so': 0, 'sai': 0, 'nhac': 0, 'luc': 0}
        for rel, _size, _mtime, _luc in ds:
            khoa = ten + '/' + rel.replace(os.sep, '/')
            ban = so.get(khoa)
            if not ban or not so_quy.la_so_quy(rel):
                continue
            if (self._da_kiem.get(khoa) or [None])[0] != ban[:2]:
                try:
                    b = so_quy.soat(self.thu_kiem, khoa, ten, os.path.join(self.luu, ban[2][:7], ban[2], ten, rel), ban[:2], now)
                except Exception:
                    continue                                 # ổ đầy, file kết quả đang bị mở, hay một lỗi chưa lường: bỏ sổ này lượt này, các sổ khác và việc giữ file không bị kéo theo
                self._da_kiem[khoa] = (ban[:2], b['kq']['so_sai'], b['kq']['so_nhac'], now)
            _dau, sai, nhac, luc = self._da_kiem[khoa]
            ra = {'so': ra['so'] + 1, 'sai': ra['sai'] + sai, 'nhac': ra['nhac'] + nhac, 'luc': max(ra['luc'], luc)}
        return ra

    def kiem(self, truoc, now):
        so, ra, doi, qt = self._doc_so(), [], 0, self._co_quy_trinh()
        for ten in self.ban():
            goc = self._goc(ten)
            ds = liet_ke(goc)
            tong, hom_nay, moi = dem(ds, now)
            vua, loi = giu(goc, ds, self.luu, ten, so, now)
            doi += vua
            if self.kn and os.path.isdir(os.path.join(self.kho, 'Nhan-vien', ten)):
                try:
                    dua_quy_trinh(self.kn, os.path.join(self.kho, 'Nhan-vien', ten, hop_thu.TEN))
                except OSError:
                    pass                                     # ổ đầy hay file đang bị giữ: lượt sau đặt lại, việc giữ sổ sách không bị kéo theo
            ra.append({'ten': str(ten)[:40], 'tong': tong, 'hom_nay': hom_nay, 'moi': moi, 'giu': sum(1 for k in so if k.startswith(ten + '/')), 'loi': loi,
                       'soat': self._soat(ten, ds, so, now) if qt else None})
        if doi:
            self._ghi_so()
        return {'ban': ra, 'giu': len(so), 'quy_trinh': qt}

    def su_kien(self, truoc, tt, now):
        cu = {b['ten']: b for b in (truoc or {}).get('ban', [])}
        ra = ['Sổ sách kế toán: bàn %s vừa đưa về thêm %d file' % (b['ten'], b['tong'] - cu[b['ten']]['tong']) for b in tt.get('ban', []) if b['ten'] in cu and b['tong'] > cu[b['ten']]['tong']]
        for b in tt.get('ban', []):                              # nhật ký chỉ nằm trên máy chủ, nhưng vẫn chỉ ghi số đếm
            s, t = b.get('soat') or {}, (cu.get(b['ten']) or {}).get('soat') or {}
            if s.get('so') and s.get('luc', 0) > t.get('luc', 0) and truoc is not None:
                ra.append('Sổ quỹ của bàn %s: máy kiểm xong, %s' % (b['ten'], ('%d chỗ sai cần sửa, %d chỗ nên xem lại' % (s['sai'], s['nhac'])) if s['sai'] or s['nhac'] else 'sổ khớp'))
        return ra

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
        so, sai, nhac = (sum((b.get('soat') or {}).get(k, 0) for b in ban) for k in ('so', 'sai', 'nhac'))
        if not tt.get('quy_trinh'):                              # thẻ đi cả về máy nhân viên: chỉ có số đếm, không có số tiền hay tên người
            quy = ' Công ty chưa cài quy trình sổ quỹ nên máy chủ chưa đọc file nào; cài thì có file mẫu, tờ hướng dẫn, và máy tự kiểm sổ mỗi khi file về.' if self.cai else ''
        elif so:
            quy = ' Sổ quỹ: máy đã kiểm %d sổ, %d chỗ sai cần sửa, %d chỗ nên xem lại.' % (so, sai, nhac)
        else:
            quy = ' Sổ quỹ: chưa thấy file sổ quỹ nào để kiểm.'
        return {'st': 'ready' if hom_nay and not sai else 'wait', 'off': False, 'pill': 'Sổ quỹ có chỗ sai' if sai else 'Đã nhận' if hom_nay else 'Chưa nhận hôm nay',
                'text': ('Hôm nay đã nhận %d file sổ sách' % hom_nay) if hom_nay else 'Hôm nay chưa nhận file sổ sách nào',
                'detail': ' '.join(dong) + quy + kho + ' Máy chủ không đưa cho bàn khác.'}

    def can_de_y(self, tt, now):
        ban = tt.get('ban') or []
        return [{'muc': VUA, 'ma': 'sosach-chua-giu', 'text': 'Có %d file sổ sách của bàn %s chưa chép được vào kho của công ty.' % (b['loi'], b['ten']),
                 'goi_y': 'Thường do ổ đầy hoặc tên file quá dài. Máy chủ tự thử lại mỗi nửa phút; còn mãi thì xem server.log.'} for b in ban if b.get('loi')] + [
                {'muc': VUA, 'ma': 'sosach-so-quy-sai', 'text': 'Sổ quỹ của bàn %s có %d chỗ sai cần sửa.' % (b['ten'], b['soat']['sai']),
                 'goi_y': 'Xem kết quả rồi báo người ghi sổ sửa trong file Excel. File mới về là máy kiểm lại.', 'lenh': 'xem-kiem' if self.mo else '', 'nut': 'Xem kết quả'}
                for b in ban if (b.get('soat') or {}).get('sai')]

    def lenh(self, tt):
        ban = tt.get('ban') or []
        ra = [('cai-so-quy', 'Cài quy trình sổ quỹ')] if self.cai and not tt.get('quy_trinh') and 'quy_trinh' in tt else []
        if not self.mo:
            return ra
        return ([('xem-kiem', 'Xem kết quả kiểm sổ quỹ')] if any((b.get('soat') or {}).get('so') for b in ban) else []) + ra + (
            [('mo-kho', 'Mở kho sổ sách của công ty')] if tt.get('giu') else []) + [('mo-%d' % i, 'Mở sổ sách của bàn %s' % b['ten']) for i, b in enumerate(ban[:3])]

    def lam(self, lenh, tt):
        if lenh == 'cai-so-quy' and self.cai:
            return dict(self.cai() or {}, hoi_ngay=True)
        if lenh == 'xem-kiem' and self.mo:
            con = [k for k, v in (self._da_kiem or {}).items() if any(k.startswith(b['ten'] + '/') for b in tt.get('ban') or [])]
            tep = [os.path.join(self.thu_kiem, so_quy.ten_tep(k) + '.html') for k in con]
            tep = [p for p in tep if os.path.isfile(p)]
            if not tep:
                return {'error': 'Chưa có kết quả kiểm sổ quỹ nào.'}
            self.mo(tep[0] if len(tep) == 1 else self.thu_kiem)
            return {'msg': 'Đã mở kết quả kiểm sổ quỹ trên màn hình máy host.' if len(tep) == 1 else 'Có %d sổ quỹ đã kiểm. Đã mở thư mục kết quả trên màn hình máy host; bấm đúp file .html của sổ cần xem.' % len(tep)}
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
