# -*- coding: utf-8 -*-
"""Phòng Sao Lưu: chép kho ra cloud và ổ ngoài bằng rclone.

Đây là một toà có sẵn trên trang (mã `backup`): trang vẽ nó ở lô cố định, nên phòng này không nằm trong `server.PHONG`.
Vòng lặp chung của phòng ban chạy nó; sao lưu đêm là lịch hẹn giờ của chính phòng (`hen`), mỗi ngày một lần trong năm phút đầu của giờ đã đặt.
Sao lưu chỉ chép một chiều từ kho ra; bản cũ của file bị ghi đè được giữ trong `Kho-cu`. Phòng không bao giờ xoá gì trong kho.

Nối cloud: phòng chỉ bảo rclone mở trang đăng nhập của Google trong trình duyệt trên máy chủ. Người điều hành tự đăng nhập ở đó.
Phòng không bao giờ thấy mật khẩu hay mã truy cập: rclone tự cất mã trong file cấu hình của nó, ngoài kho, và phòng không đọc file đó.
"""
import datetime
import os
import threading

from . import Phong, gio_chu, luc_truoc


class ThuKho(Phong):
    ma, ten, mau, nhip, co_san = 'backup', 'Sao Lưu', '#e3a008', 3, True
    vai_tro = 'Phòng Sao Lưu: chép kho ra cloud và ổ ngoài'
    HAN_DANG_NHAP = 300      # giây chờ người điều hành đăng nhập Google trong trình duyệt

    def __init__(self, kho, dich, nhat_ky, remote, bo_qua, chay, bao, nhan, bao_loi, chay_noi=None, gio=(22, 0)):
        self.kho, self.dich, self.nhat_ky, self.remote, self.bo_qua = kho, dich, nhat_ky, remote, tuple(bo_qua)
        self.chay, self.bao, self.nhan, self.bao_loi = chay, bao, nhan, bao_loi
        # dich() → (đường dẫn rclone hoặc None, có remote cloud không, (gốc ổ ngoài, nhãn) hoặc None)
        # chay(lệnh, hết giờ) → mã thoát; bao(loại, chữ) ghi nhật ký; nhan(chữ) báo người điều hành; bao_loi() ghi lỗi
        self.khoa = threading.Lock()            # mỗi lúc chỉ một lượt sao lưu
        # chay_noi(lệnh, hết giờ, thay_link) → mã thoát; ném TimeoutExpired khi quá giờ. thay_link(đường link) được gọi khi rclone in ra link đăng nhập
        self.chay_noi, self.khoa_noi = chay_noi, threading.Lock()
        self._noi = {'tt': '', 'loi': '', 'link': ''}   # tt: rỗng, 'dang-cho', 'xong' hoặc 'loi'
        self._dich, self._dich_luc = (None, False, None), 0
        self.gio, self._tu_dong = tuple(gio), None     # giờ sao lưu tự động mỗi đêm; ngày đã tới lượt tự động gần nhất

    def dau(self):
        return {'installed': False, 'last': None, 'cloud': False, 'ext': None, 'running': False, 'noi': '', 'noi_loi': '', 'noi_link': ''}

    def kiem(self, truoc, now):
        if now - self._dich_luc > 60:           # dò rclone và ổ ngoài mỗi phút một lần là đủ
            self._dich_luc, self._dich = now, self.dich()
        tg = self._dich
        return {'installed': bool(tg[0]), 'last': os.path.getmtime(self.nhat_ky) if os.path.exists(self.nhat_ky) else None,
                'cloud': tg[1], 'ext': tg[2][1] if tg[2] else None, 'running': self.khoa.locked(),
                'noi': self._noi['tt'], 'noi_loi': self._noi['loi'], 'noi_link': self._noi['link']}

    def the(self, tt, now):
        if not tt.get('installed'):
            return {'st': 'off', 'off': True, 'text': 'Chưa cài rclone',
                    'detail': 'Chưa cài rclone nên kho chưa được sao lưu lên cloud. Cho Claude biết cloud đang dùng là hãng nào.'}
        last = tt.get('last')
        cu = not last or now - last > 93600
        st = 'wait' if cu else 'ready'
        chu = (('Bản sao lưu đã cũ: ' if cu else 'Sao lưu gần nhất ') + luc_truoc(last, now)) if last else 'Đã cài rclone, chưa có lần sao lưu nào'
        ct = 'rclone đã cài.' + ((' Nhật ký sao lưu cập nhật %s.' % luc_truoc(last, now)) if last else ' Chưa có nhật ký sao lưu.')
        ct += ' Nơi nhận: %s; %s. Máy chủ tự sao lưu lúc %s.' % (
            'Google Drive đã nối' if tt.get('cloud') else 'cloud chưa nối, đăng nhập Google Drive ở toà Cloud',
            ('ổ ngoài %s đang cắm' % tt['ext']) if tt.get('ext') else 'chưa cắm ổ ngoài nhãn SAOLUU', gio_chu(self.gio))
        if not tt.get('cloud') and not tt.get('ext'):
            st, chu = 'wait', 'Đã cài rclone, chưa có nơi nhận bản sao lưu'
        if tt.get('running'):
            chu = 'Đang sao lưu'
        return {'st': st, 'off': False, 'text': chu, 'detail': ct}

    def hen(self, tt, now):
        """Sao lưu tự động: một lần mỗi ngày, trong năm phút đầu của giờ đã đặt. Lúc đó chưa có nơi nhận thì bỏ qua ngày đó."""
        d = datetime.datetime.fromtimestamp(now)
        if not self.gio <= (d.hour, d.minute) < (self.gio[0], self.gio[1] + 5) or self._tu_dong == d.date():
            return []
        self._tu_dong = d.date()
        return ['sao-luu-tu-dong'] if tt.get('cloud') or tt.get('ext') else []

    def lenh(self, tt):
        return [('sao-luu', 'Sao lưu ngay')] + ([('ngat-drive', 'Ngắt Google Drive')] if tt.get('cloud') else [('noi-drive', 'Đăng nhập Google Drive')])

    def lam(self, lenh, tt):
        lam = {'sao-luu': self.sao_luu, 'noi-drive': self.noi_drive, 'ngat-drive': self.ngat_drive, 'sao-luu-tu-dong': lambda: self.sao_luu(True)}.get(lenh)
        return lam() if lam else Phong.lam(self, lenh, tt)

    def noi_drive(self):
        """Nối Google Drive làm nơi nhận bản sao lưu. rclone mở trang đăng nhập của Google trong trình duyệt trên máy chủ.

        Phạm vi xin là drive.file: rclone chỉ thấy những file do chính nó đưa lên, không thấy phần còn lại của Drive."""
        rc, cloud, _ext = self.dich()
        if not rc:
            return {'error': 'Chưa cài rclone trên máy host.'}
        if cloud:
            return {'msg': 'Google Drive đã nối rồi. Muốn đổi tài khoản thì ngắt trước rồi đăng nhập lại.'}
        if not self.chay_noi or not self.khoa_noi.acquire(blocking=False):
            return {'error': 'Đang chờ đăng nhập Google trong trình duyệt trên máy host. Đăng nhập cho xong, hoặc chờ %d phút rồi bấm lại.' % (self.HAN_DANG_NHAP // 60)}
        self._noi = {'tt': 'dang-cho', 'loi': '', 'link': ''}

        def thay_link(u):
            self._noi = dict(self._noi, link=str(u)[:200])

        def work():
            loi = ''
            try:
                ma = self.chay_noi([rc, 'config', 'create', self.remote, 'drive', 'scope=drive.file'], self.HAN_DANG_NHAP, thay_link)
                if ma != 0:
                    loi = 'rclone không nối được Google Drive (mã %d).' % ma
                elif self.chay([rc, 'lsd', self.remote + ':'], 60) != 0:      # hỏi Drive một lần: mã truy cập dùng được thật
                    loi = 'Đăng nhập xong nhưng chưa đọc được Google Drive. Thử đăng nhập lại.'
            except Exception as e:
                if type(e).__name__ == 'TimeoutExpired':
                    loi = 'Quá %d phút chưa đăng nhập xong nên máy chủ dừng chờ. Bấm đăng nhập lại khi sẵn sàng.' % (self.HAN_DANG_NHAP // 60)
                else:
                    self.bao_loi()
                    loi = 'Gặp lỗi khi nối Google Drive, xem server.log.'
            if loi:
                try:
                    self.chay([rc, 'config', 'delete', self.remote], 30)      # dọn mục cấu hình dở dang, để lần sau bắt đầu sạch
                except Exception:
                    pass
            self._dich_luc = 0
            self._noi = {'tt': 'loi' if loi else 'xong', 'loi': loi, 'link': ''}
            self.khoa_noi.release()
            self.bao('backup', ('Nối Google Drive chưa xong: ' + loi) if loi else 'Phòng Sao Lưu đã nối Google Drive: từ giờ bản sao lưu lên cloud')

        threading.Thread(target=work, daemon=True).start()
        return {'msg': 'Trình duyệt trên máy host đang mở trang đăng nhập của Google. Đăng nhập và bấm cho phép; xong thì trang này tự báo.'}

    def ngat_drive(self):
        """Gỡ Google Drive khỏi rclone trên máy chủ. Không xoá gì trên Drive."""
        rc, cloud, _ext = self.dich()
        if not rc or not cloud:
            return {'error': 'Chưa nối Google Drive nào.'}
        if self.khoa.locked():
            return {'error': 'Phòng Sao Lưu đang chép dở, chờ xong lượt này rồi ngắt.'}
        try:
            ma = self.chay([rc, 'config', 'delete', self.remote], 30)
        except Exception:
            self.bao_loi()
            ma = 1
        self._dich_luc, self._noi = 0, {'tt': '', 'loi': '', 'link': ''}
        if ma != 0:
            return {'error': 'Không ngắt được Google Drive, xem server.log.'}
        self.bao('backup', 'Người điều hành ngắt Google Drive khỏi máy chủ. Các bản sao lưu đã có trên Drive vẫn nằm đó')
        return {'msg': 'Đã ngắt Google Drive. Các bản sao lưu đã có trên Drive vẫn nằm đó; máy chủ không còn vào được.'}

    def sao_luu(self, auto=False):
        rc, cloud, ext = self.dich()
        if not rc:
            return {'error': 'Chưa cài rclone trên máy host.'}
        if not cloud and not ext:
            return {'error': 'Chưa có nơi nhận bản sao lưu: rclone chưa có remote tên "%s" và chưa cắm ổ ngoài có nhãn SAOLUU. Xem docs\\HUONG-DAN-SAO-LUU.md.' % self.remote}
        if not self.khoa.acquire(blocking=False):
            return {'error': 'Phòng Sao Lưu đang chép dở, chờ xong lượt này đã.'}

        def work():
            res = []
            try:
                os.makedirs(os.path.dirname(self.nhat_ky), exist_ok=True)
                day = datetime.datetime.now().strftime('%Y-%m-%d-%H%M')
                opts = ['--log-file', self.nhat_ky, '--log-level', 'INFO', '--transfers', '4']
                for g in self.bo_qua:
                    opts += ['--exclude', g]
                jobs = []
                if cloud:
                    jobs.append(('cloud', self.remote + ':Kho', self.remote + ':Kho-cu/' + day))
                if ext:
                    jobs.append(('ổ ngoài ' + ext[1], ext[0] + 'SaoLuu\\Kho', ext[0] + 'SaoLuu\\Kho-cu\\' + day))
                for name, dst, old in jobs:
                    # chỉ chép một chiều từ kho ra; bản cũ của file bị ghi đè được giữ trong Kho-cu
                    ma = self.chay([rc, 'copy', self.kho, dst, '--backup-dir', old] + opts, 6 * 3600)
                    res.append(name + (' xong' if ma == 0 else ' LỖI (mã %d, xem C:\\rclone\\backup.log)' % ma))
            except Exception:
                self.bao_loi()
                res.append('gặp lỗi, xem server.log')
            finally:
                self.khoa.release()
            self.bao('backup', 'Phòng Sao Lưu chép kho' + (' tự động 22h' if auto else '') + ': ' + ', '.join(res))
            if any('LỖI' in x or 'lỗi' in x for x in res):
                self.nhan('Sao lưu có lỗi: ' + ', '.join(res))

        threading.Thread(target=work, daemon=True).start()
        return {'msg': 'Phòng Sao Lưu bắt đầu chép kho ra ' + ' và '.join((['cloud'] if cloud else []) + (['ổ ngoài ' + ext[1]] if ext else [])) + '.'}

    def bao_cao(self, tt):
        if tt.get('last'):
            return 'Sao lưu: rclone đã cài, lần gần nhất ' + datetime.datetime.fromtimestamp(tt['last']).strftime('%d/%m %H:%M')
        return 'Sao lưu: ' + ('rclone đã cài, chưa có lần sao lưu nào' if tt.get('installed') else 'chưa cài rclone, kho chưa được sao lưu lên cloud')
