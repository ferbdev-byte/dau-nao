# -*- coding: utf-8 -*-
"""Thủ Kho: sao lưu kho ra cloud và ổ ngoài bằng rclone.

Đây là một toà có sẵn trên trang (mã `backup`): trang tự vẽ nó, nên phòng này không nằm trong `server.PHONG`.
Sao lưu chỉ chép một chiều từ kho ra; bản cũ của file bị ghi đè được giữ trong `Kho-cu`. Phòng không bao giờ xoá gì trong kho.
"""
import datetime
import os
import threading

from . import Phong


class ThuKho(Phong):
    ma, ten, mau, nhip, co_san = 'backup', 'Thủ Kho', '#e3a008', 3, True
    vai_tro = 'Thủ Kho: sao lưu kho ra cloud và ổ ngoài'

    def __init__(self, kho, dich, nhat_ky, remote, bo_qua, chay, bao, nhan, bao_loi):
        self.kho, self.dich, self.nhat_ky, self.remote, self.bo_qua = kho, dich, nhat_ky, remote, tuple(bo_qua)
        self.chay, self.bao, self.nhan, self.bao_loi = chay, bao, nhan, bao_loi
        # dich() → (đường dẫn rclone hoặc None, có remote cloud không, (gốc ổ ngoài, nhãn) hoặc None)
        # chay(lệnh, hết giờ) → mã thoát; bao(loại, chữ) ghi nhật ký; nhan(chữ) báo người điều hành; bao_loi() ghi lỗi
        self.khoa = threading.Lock()            # mỗi lúc chỉ một lượt sao lưu
        self._dich, self._dich_luc = (None, False, None), 0

    def dau(self):
        return {'installed': False, 'last': None, 'cloud': False, 'ext': None, 'running': False}

    def kiem(self, truoc, now):
        if now - self._dich_luc > 60:           # dò rclone và ổ ngoài mỗi phút một lần là đủ
            self._dich_luc, self._dich = now, self.dich()
        tg = self._dich
        return {'installed': bool(tg[0]), 'last': os.path.getmtime(self.nhat_ky) if os.path.exists(self.nhat_ky) else None,
                'cloud': tg[1], 'ext': tg[2][1] if tg[2] else None, 'running': self.khoa.locked()}

    def lenh(self, tt):
        return [('sao-luu', 'Sao lưu ngay')]

    def lam(self, lenh, tt):
        return self.sao_luu() if lenh == 'sao-luu' else Phong.lam(self, lenh, tt)

    def sao_luu(self, auto=False):
        rc, cloud, ext = self.dich()
        if not rc:
            return {'error': 'Chưa cài rclone trên máy host.'}
        if not cloud and not ext:
            return {'error': 'Chưa có nơi nhận bản sao lưu: rclone chưa có remote tên "%s" và chưa cắm ổ ngoài có nhãn SAOLUU. Xem HUONG-DAN-SAO-LUU.md.' % self.remote}
        if not self.khoa.acquire(blocking=False):
            return {'error': 'Thủ Kho đang sao lưu dở, chờ xong lượt này đã.'}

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
            self.bao('backup', 'Thủ Kho sao lưu' + (' tự động 22h' if auto else '') + ': ' + ', '.join(res))
            if any('LỖI' in x or 'lỗi' in x for x in res):
                self.nhan('Sao lưu có lỗi: ' + ', '.join(res))

        threading.Thread(target=work, daemon=True).start()
        return {'msg': 'Thủ Kho bắt đầu sao lưu ra ' + ' và '.join((['cloud'] if cloud else []) + (['ổ ngoài ' + ext[1]] if ext else [])) + '.'}

    def bao_cao(self, tt):
        if tt.get('last'):
            return 'Sao lưu (Thủ Kho): rclone đã cài, lần gần nhất ' + datetime.datetime.fromtimestamp(tt['last']).strftime('%d/%m %H:%M')
        return 'Sao lưu (Thủ Kho): ' + ('rclone đã cài, chưa có lần sao lưu nào' if tt.get('installed') else 'chưa cài rclone, kho chưa được sao lưu lên cloud')
