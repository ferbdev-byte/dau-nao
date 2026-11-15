# -*- coding: utf-8 -*-
"""Tài Liệu Drive: mỗi đêm kéo tài liệu của công ty trên Google Drive về kho thành file thật.

Vì sao. Google Docs, Sheets chỉ là đường link: không phải file trên máy nên không bỏ vào thư mục để đồng bộ được, và ai có quyền trên Drive
cũng xoá hay sửa được. Phòng này kéo một thư mục Drive của công ty về Luu-tru\\_Drive trên máy chủ; Docs thành .docx, Sheets thành .xlsx,
Slides thành .pptx. Chỉ kéo một chiều và không bao giờ xoá ở đây: file bị xoá trên Drive vẫn còn trong kho, file bị sửa thì bản cũ được chuyển
vào Luu-tru\\_Drive-cu\\<ngày> trước khi bản mới vào.

Quyền. Phần sao lưu của Thủ Kho đăng nhập Google với quyền hẹp nhất (chỉ thấy file do chính nó tạo), nên không đọc được tài liệu của công ty.
Phòng này dùng một lần đăng nhập riêng, chỉ đọc (scope drive.readonly), cất dưới một tên remote khác. Người điều hành tự đăng nhập trong trình
duyệt trên máy chủ; phòng không thấy mật khẩu hay mã truy cập (rclone tự cất trong file cấu hình của nó, ngoài kho) và không đọc file đó.

Thẻ chỉ có số đếm. Thư mục kéo về không vào mục lục tài liệu và không đưa cho bàn nào: trong đó có thể có cả bảng lương, hợp đồng.
"""
import json
import os
import threading
import time

from . import THAP, VUA, Phong

GOC, CU, SO = '_Drive', '_Drive-cu', '_so.json'
HAN_DANG_NHAP = 300          # giây chờ người điều hành đăng nhập Google trong trình duyệt
TRE = 2 * 86400              # đã đủ điều kiện mà quá hai ngày không kéo được lần nào thì báo


def ten_thu_muc(chuoi):
    """Tên (hoặc đường dẫn) thư mục trên Drive do người điều hành gõ, đã làm gọn; None khi không dùng được."""
    s = ' '.join(str(chuoi if chuoi is not None else '').replace('\\', '/').split()).strip('/ ')
    phan = [p.strip() for p in s.split('/')]
    if not s or len(s) > 200 or any(ord(c) < 32 for c in s) or any(p in ('', '.', '..') for p in phan):
        return None
    return '/'.join(phan)


def ten_dich(thu_muc):
    """Tên thư mục trên máy chủ cho một thư mục Drive: phần cuối của đường dẫn, bỏ ký tự Windows không nhận."""
    t = ''.join('_' if c in '<>:"|?*' else c for c in thu_muc.split('/')[-1]).rstrip('. ')
    return t[:80] or 'Drive'


def dem_tep(goc, toi_da=200000):
    n = 0
    for _d, _con, tep in os.walk(goc):
        n += len(tep)
        if n > toi_da:
            break
    return n


class TaiLieuDrive(Phong):
    ma, ten, mau, noi, nhip = 'drive', 'Tài Liệu Drive', '#2f9aa0', 'cloud', 60
    vai_tro = 'Tài liệu Google Docs, Sheets của công ty: mỗi đêm kéo về kho thành file Word, Excel thật; file bị xoá hay sửa trên Drive thì công ty vẫn còn bản'

    def __init__(self, kho, rclone=lambda: None, co_remote=lambda: False, remote='tailieu', chay=None, chay_noi=None, gio=(21, 30), mo=None, nhat_ky='', bao_loi=None):
        # rclone(): đường dẫn rclone hoặc None; co_remote(): đã đăng nhập phần đọc tài liệu chưa; chay(lệnh, hết giờ) → mã thoát;
        # chay_noi(lệnh, hết giờ, thay_link) → mã thoát, gọi thay_link(đường link) khi rclone in link đăng nhập; mo(đường dẫn hoặc link): mở trên màn hình máy chủ
        self.kho, self.rclone, self.co_remote, self.remote, self.chay, self.chay_noi = kho, rclone, co_remote, remote, chay, chay_noi
        self.gio, self.mo, self.nhat_ky, self.bao_loi = gio, mo, nhat_ky, bao_loi or (lambda: None)
        self.goc, self.cu = os.path.join(kho, 'Luu-tru', GOC), os.path.join(kho, 'Luu-tru', CU)
        self._so, self._dem, self._ngay = None, None, ''
        self._keo, self._noi_khoa = threading.Lock(), threading.Lock()
        self._noi = {'tt': '', 'loi': '', 'link': ''}       # tt: rỗng, 'dang-cho', 'loi'
        self._xin_keo = False

    # ---------- sổ nhỏ của phòng: thư mục đã chọn và lần kéo gần nhất ----------
    def _doc_so(self):
        if self._so is None:
            try:
                with open(os.path.join(self.goc, SO), encoding='utf-8') as f:
                    j = json.load(f)
            except (OSError, ValueError):
                j = {}
            j = j if isinstance(j, dict) else {}
            lan = j.get('lan') if isinstance(j.get('lan'), dict) else {}
            self._so = {'thu_muc': ten_thu_muc(j.get('thu_muc')) or '', 'lan': {'luc': lan.get('luc') or 0, 'ma': lan.get('ma'), 'ngay': str(lan.get('ngay') or '')}}
        return self._so

    def _ghi_so(self):
        os.makedirs(self.goc, exist_ok=True)
        p = os.path.join(self.goc, SO)
        with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
            json.dump(dict(self._so, v=1), f, ensure_ascii=False)
        os.replace(p + '.tmp', p)

    # ---------- kéo về ----------
    def lenh_keo(self, rc, thu_muc, ngay):
        """Lệnh rclone cho một lượt kéo. `copy` không xoá gì ở đích; bản bị thay được chuyển vào thư mục của ngày hôm đó trước khi bản mới vào."""
        return [rc, 'copy', '%s:%s' % (self.remote, thu_muc), os.path.join(self.goc, ten_dich(thu_muc)), '--backup-dir', os.path.join(self.cu, ngay),
                '--drive-export-formats', 'docx,xlsx,pptx', '--transfers', '4'] + (['--log-file', self.nhat_ky, '--log-level', 'NOTICE'] if self.nhat_ky else [])

    def _lam_keo(self, rc, thu_muc, now):
        ngay = time.strftime('%Y-%m-%d', time.localtime(now))
        try:
            try:
                if self.nhat_ky:
                    os.makedirs(os.path.dirname(self.nhat_ky), exist_ok=True)       # rclone không tự tạo thư mục của file nhật ký; thiếu là nó dừng ngay
                ma = self.chay(self.lenh_keo(rc, thu_muc, ngay), 3600)
            except Exception as e:
                ma = -2 if type(e).__name__ == 'TimeoutExpired' else -1
                if ma == -1:
                    self.bao_loi()
            self._so['lan'] = {'luc': int(time.time()), 'ma': ma, 'ngay': ngay}
            self._dem = None
            try:
                self._ghi_so()
            except OSError:
                self.bao_loi()
        finally:
            self._keo.release()                 # nhả khoá sau khi kết quả đã ghi xong, để lượt hỏi thăm kế thấy đúng kết quả của lượt kéo này

    def kiem(self, truoc, now):
        so, rc = self._doc_so(), self.rclone()
        co = bool(rc) and bool(self.co_remote())
        nay, gio = time.strftime('%Y-%m-%d', time.localtime(now)), time.localtime(now)
        den_gio = (gio.tm_hour, gio.tm_min) >= tuple(self.gio) and so['lan']['ngay'] != nay
        if co and so['thu_muc'] and (self._xin_keo or den_gio) and self.chay and self._keo.acquire(blocking=False):
            self._xin_keo = False
            threading.Thread(target=self._lam_keo, args=(rc, so['thu_muc'], now), daemon=True).start()
        if self._dem is None or self._ngay != nay:
            dich = os.path.join(self.goc, ten_dich(so['thu_muc'])) if so['thu_muc'] else ''
            self._dem = (dem_tep(dich) if dich and os.path.isdir(dich) else 0, dem_tep(os.path.join(self.cu, nay)) if os.path.isdir(os.path.join(self.cu, nay)) else 0)
            self._ngay = nay
        lan = so['lan']
        return {'rclone': bool(rc), 'noi': co, 'cho_noi': self._noi['tt'] == 'dang-cho', 'loi_noi': self._noi['loi'][:160], 'chon': bool(so['thu_muc']), 'dang': self._keo.locked(),
                'lan': lan['luc'], 'ma': lan['ma'], 'tong': self._dem[0], 'cu': self._dem[1], 'co_dich': self._dem[0] > 0, 'kiem': now,
                'tu': (truoc or {}).get('tu') or now if (co and so['thu_muc']) else 0}      # tu: đủ điều kiện để kéo từ lúc nào, để biết đã trễ bao lâu

    # ---------- chữ cho trang ----------
    def the(self, tt, now):
        gio = '%02d:%02d' % tuple(self.gio)
        chung = (' Kéo một chiều, chỉ đọc Drive, không xoá gì ở kho: file bị xoá trên Drive vẫn còn, file bị sửa thì bản cũ nằm trong Luu-tru\\_Drive-cu. '
                 'Thư mục kéo về không vào mục lục tài liệu và không đưa cho bàn nào.')
        if not tt.get('rclone'):
            return {'st': 'off', 'off': True, 'pill': 'Chưa cài', 'text': 'Máy chủ chưa có rclone', 'detail': 'Chưa cài rclone trên máy host nên chưa kéo được tài liệu từ Google Drive. Xem HUONG-DAN-SAO-LUU.md.'}
        if not tt.get('noi'):
            cho = tt.get('cho_noi')
            return {'st': 'wait', 'off': False, 'pill': 'Chờ đăng nhập' if cho else 'Chưa đăng nhập', 'text': 'Đang chờ đăng nhập Google trong trình duyệt trên máy host' if cho else 'Chưa đăng nhập Google để đọc tài liệu',
                    'detail': ((tt.get('loi_noi') + ' ') if tt.get('loi_noi') else '') + 'Phần sao lưu chỉ thấy file do chính nó tạo, nên đọc tài liệu của công ty cần một lần đăng nhập riêng, '
                              'chỉ đọc. Bấm nút đăng nhập, trình duyệt trên máy host mở trang của Google; người điều hành tự đăng nhập bằng tài khoản Google của công ty. '
                              'Máy chủ không thấy mật khẩu.' + chung}
        if not tt.get('chon'):
            return {'st': 'wait', 'off': False, 'pill': 'Chưa chọn thư mục', 'text': 'Chưa chọn thư mục Drive của công ty',
                    'detail': 'Đã đăng nhập Google. Bấm "Chọn thư mục Drive" rồi gõ tên thư mục chứa tài liệu của công ty trên Drive. Từ đó mỗi đêm lúc %s máy tự kéo về.' % gio + chung}
        dem = 'Đang giữ %d file%s.' % (tt.get('tong') or 0, (', hôm nay giữ thêm %d bản cũ của file bị sửa' % tt['cu']) if tt.get('cu') else '')
        if tt.get('dang'):
            return {'st': 'wait', 'off': False, 'pill': 'Đang kéo', 'text': 'Đang kéo tài liệu từ Drive về', 'detail': dem + chung}
        if not tt.get('lan'):
            return {'st': 'wait', 'off': False, 'pill': 'Chờ tới giờ', 'text': 'Sẽ kéo tài liệu về lúc %s' % gio, 'detail': 'Chưa kéo lần nào. Bấm "Kéo về ngay" nếu không muốn chờ.' + chung}
        luc = time.strftime('%H:%M ngày %d/%m', time.localtime(tt['lan']))
        if tt.get('ma') != 0:
            vi = {3: 'không thấy thư mục đó trên Drive; chọn lại thư mục cho đúng tên', -2: 'quá một giờ chưa xong; lượt sau kéo tiếp phần còn lại'}.get(tt.get('ma'), 'rclone báo mã %s' % tt.get('ma'))
            return {'st': 'off', 'off': False, 'pill': 'Kéo hỏng', 'text': 'Lần kéo lúc %s không xong' % luc, 'detail': 'Lần kéo gần nhất không xong: %s. %s' % (vi, dem) + chung}
        return {'st': 'ready', 'off': False, 'pill': 'Đã kéo', 'text': 'Đã kéo tài liệu về lúc %s' % luc, 'detail': dem + ' Mỗi đêm lúc %s máy tự kéo.' % gio + chung}

    def su_kien(self, truoc, tt, now):
        cu = truoc or {}
        if truoc is None or not tt.get('lan') or tt['lan'] == cu.get('lan'):
            return ['Tài liệu Drive: đã đăng nhập Google, phần đọc tài liệu'] if tt.get('noi') and truoc is not None and not cu.get('noi') else []
        return ['Tài liệu Drive: kéo về xong, đang giữ %d file' % (tt.get('tong') or 0) if tt.get('ma') == 0 else 'Tài liệu Drive: lần kéo vừa rồi không xong (mã %s)' % tt.get('ma')]

    def can_de_y(self, tt, now):
        if not (tt.get('noi') and tt.get('chon')):
            return []
        if tt.get('lan') and tt.get('ma') != 0:
            return [{'muc': VUA, 'ma': 'drive-hong', 'text': 'Lần kéo tài liệu từ Google Drive gần nhất không xong.',
                     'goi_y': 'Mã 3 là sai tên thư mục: chọn lại. Mã khác thường do mạng; bấm kéo lại, còn hỏng thì xem nhật ký rclone.', 'lenh': 'keo', 'nut': 'Kéo lại'}]
        if not tt.get('dang') and now - max(tt.get('lan') or 0, tt.get('tu') or now) > TRE:
            return [{'muc': THAP, 'ma': 'drive-tre', 'text': 'Đã quá hai ngày chưa kéo tài liệu từ Google Drive về.', 'goi_y': 'Máy host có bật vào giờ kéo không? Bấm kéo ngay.', 'lenh': 'keo', 'nut': 'Kéo ngay'}]
        return []

    def lenh(self, tt):
        if not tt.get('rclone'):
            return []
        if not tt.get('noi'):
            return ([('noi', 'Đăng nhập Google để đọc tài liệu')] if self.chay_noi else []) + ([('mo-link', 'Mở lại trang đăng nhập')] if tt.get('cho_noi') and self.mo else [])
        chon = [('chon', 'Chọn thư mục Drive', 'Gõ tên thư mục trên Google Drive chứa tài liệu của công ty:')]
        return ([('keo', 'Kéo về ngay')] if tt.get('chon') and not tt.get('dang') else []) + ([('mo', 'Mở thư mục đã kéo về')] if tt.get('co_dich') and self.mo else []) + chon + [
            ('ngat', 'Ngắt phần đọc tài liệu')]

    def _dang_nhap(self, rc):
        loi = ''
        try:
            ma = self.chay_noi([rc, 'config', 'create', self.remote, 'drive', 'scope=drive.readonly'], HAN_DANG_NHAP, lambda u: self._noi.update(link=str(u)[:200]))
            if ma != 0:
                loi = 'rclone không nối được Google Drive (mã %d).' % ma
            elif self.chay([rc, 'lsd', self.remote + ':'], 60) != 0:        # hỏi Drive một lần: mã truy cập dùng được thật
                loi = 'Đăng nhập xong nhưng chưa đọc được Google Drive. Thử đăng nhập lại.'
        except Exception as e:
            if type(e).__name__ == 'TimeoutExpired':
                loi = 'Quá %d phút chưa đăng nhập xong nên máy chủ dừng chờ. Bấm đăng nhập lại khi sẵn sàng.' % (HAN_DANG_NHAP // 60)
            else:
                self.bao_loi()
                loi = 'Gặp lỗi khi nối Google Drive, xem server.log.'
        finally:
            self._noi_khoa.release()
        self._noi = {'tt': 'loi' if loi else '', 'loi': loi, 'link': ''}

    def lam(self, lenh, tt, gia_tri=''):
        rc = self.rclone()
        if not rc:
            return {'error': 'Máy chủ chưa có rclone.'}
        if lenh == 'noi' and self.chay_noi:
            if not self._noi_khoa.acquire(blocking=False):
                return {'error': 'Đang chờ đăng nhập Google trong trình duyệt trên máy host. Đăng nhập cho xong, hoặc chờ %d phút rồi bấm lại.' % (HAN_DANG_NHAP // 60)}
            self._noi = {'tt': 'dang-cho', 'loi': '', 'link': ''}
            threading.Thread(target=self._dang_nhap, args=(rc,), daemon=True).start()
            return {'msg': 'Trình duyệt trên máy host đang mở trang đăng nhập của Google. Đăng nhập bằng tài khoản Google của công ty; phần này chỉ xin quyền đọc.', 'hoi_ngay': True}
        if lenh == 'mo-link' and self.mo:
            if not self._noi.get('link'):
                return {'error': 'Chưa có trang đăng nhập nào đang chờ. Bấm đăng nhập lại.'}
            self.mo(self._noi['link'])
            return {'msg': 'Đã mở lại trang đăng nhập trên màn hình máy host.'}
        if lenh == 'chon':
            ten = ten_thu_muc(gia_tri)
            if not ten:
                return {'error': 'Tên thư mục không dùng được. Gõ đúng tên thư mục trên Drive, ví dụ: Tai lieu cong ty.'}
            self._doc_so()['thu_muc'] = ten
            self._dem = None
            try:
                self._ghi_so()
            except OSError:
                return {'error': 'Không ghi được lựa chọn vào kho.'}
            return {'msg': 'Đã chọn thư mục Drive. Máy kéo về mỗi đêm; bấm "Kéo về ngay" nếu muốn thử luôn.', 'hoi_ngay': True}
        if lenh == 'keo':
            if not (tt.get('noi') and tt.get('chon')):
                return {'error': 'Cần đăng nhập Google và chọn thư mục Drive trước.'}
            self._xin_keo = True
            return {'msg': 'Bắt đầu kéo tài liệu từ Drive về. Lần đầu có thể lâu; kết quả hiện trên thẻ.', 'hoi_ngay': True}
        if lenh == 'mo' and self.mo:
            p = os.path.join(self.goc, ten_dich(self._doc_so()['thu_muc'])) if self._doc_so()['thu_muc'] else ''
            if not p or not os.path.isdir(p):
                return {'error': 'Chưa kéo được file nào về.'}
            self.mo(p)
            return {'msg': 'Đã mở thư mục tài liệu kéo về trên màn hình máy host.'}
        if lenh == 'ngat':
            try:
                ma = self.chay([rc, 'config', 'delete', self.remote], 30)
            except Exception:
                self.bao_loi()
                ma = -1
            return {'msg': 'Đã gỡ lần đăng nhập đọc tài liệu khỏi máy host. File đã kéo về vẫn nguyên. Muốn thu hồi hẳn quyền thì vào tài khoản Google, mục ứng dụng có quyền truy cập, gỡ rclone.',
                    'hoi_ngay': True} if ma == 0 else {'error': 'Không gỡ được lần đăng nhập (mã %s).' % ma}
        return Phong.lam(self, lenh, tt)

    def bao_cao(self, tt):
        if not (tt.get('noi') and tt.get('chon') and tt.get('lan')):
            return ''
        return 'Tài liệu Drive: %s, đang giữ %d file' % ('lần kéo gần nhất xong' if tt.get('ma') == 0 else 'lần kéo gần nhất không xong', tt.get('tong') or 0)
