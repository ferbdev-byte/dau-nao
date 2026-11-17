# -*- coding: utf-8 -*-
"""Google Drive của người dùng về máy chủ: người dùng tự đăng nhập Google trên máy mình, Bàn Việc kéo Drive về thư mục làm việc, Syncthing đưa về máy chủ.

Vì sao. Người sắp nghỉ có tài liệu trên Drive riêng; đóng tài khoản Google là file của họ mất, cả với người được chia sẻ. Bấm Nối Google Drive
trên Bàn Việc của chính họ là toàn bộ Drive (Drive của tôi và Được chia sẻ với tôi) thành file thật trong <thư mục làm việc>\\Google-Drive,
về máy chủ như mọi file khác. Docs thành .docx, Sheets thành .xlsx, Slides thành .pptx.

Quyền. Đăng nhập chỉ đọc (drive.readonly), người dùng tự làm trong trình duyệt trên máy mình. Mã truy cập do rclone cất trong
%LOCALAPPDATA%\\BanViec\\rclone.conf, ngoài thư mục làm việc: không đồng bộ đi đâu, Bàn Việc không đọc file đó. Ngắt là xoá lần đăng nhập
khỏi máy này; file đã kéo về vẫn giữ.

Chỉ kéo một chiều và không bao giờ xoá: file bị xoá trên Drive vẫn còn trong thư mục làm việc; file bị sửa thì máy chủ giữ bản cũ như mọi file.
Mỗi mười lăm phút kéo lại (rclone chỉ tải file mới hay vừa sửa). Bỏ file lớn hơn 200 MB; ổ còn dưới 5 GB thì thôi kéo.
rclone lấy ở chỗ cài sẵn, hay bản máy chủ đặt trong Chung\\Claude\\cong-cu (đúng mã băm trong rclone.json mới dùng).
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time

REMOTE = 'banviec-drive'
THU_MUC = 'Google-Drive'
NGUON = (('Cua-toi', []), ('Duoc-chia-se', ['--drive-shared-with-me']))
NHIP, HAN_NOI, HAN_KEO = 900, 300, 3 * 3600
CON_TRONG = 5 * 2 ** 30
_LINK = re.compile(r'https?://127\.0\.0\.1:\d+/auth\?state=[\w-]+')
_KHONG_CUA_SO = 0x08000000 if os.name == 'nt' else 0


def _goc():
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), '.ban-viec'), 'BanViec')


def _bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def tim_rclone(chung=''):
    """Đường dẫn rclone dùng được trên máy này, hay None. Bản máy chủ đặt trong thư mục Chung chỉ dùng khi đúng mã băm, và chép sang chỗ của Bàn Việc trước khi chạy."""
    la = os.environ.get('LOCALAPPDATA', '')
    for p in (r'C:\rclone\rclone.exe', os.path.join(la, 'Microsoft', 'WinGet', 'Links', 'rclone.exe'), os.path.join(_goc(), 'rclone.exe')):
        if os.path.isfile(p):
            return p
    nguon = os.path.join(chung, 'cong-cu', 'rclone.exe') if chung else ''
    try:
        with open(os.path.join(chung, 'cong-cu', 'rclone.json'), encoding='utf-8') as f:
            bam = json.load(f).get('sha256')
        if nguon and os.path.isfile(nguon) and bam and _bam(nguon) == bam:
            dich = os.path.join(_goc(), 'rclone.exe')
            os.makedirs(_goc(), exist_ok=True)
            shutil.copyfile(nguon, dich + '.moi')
            if _bam(dich + '.moi') == bam:
                os.replace(dich + '.moi', dich)
                return dich
    except (OSError, ValueError, AttributeError):
        pass
    return None


class DriveBan:
    def __init__(self, thu_muc, chung='', chay=None):
        self.thu_muc, self._chung = thu_muc, chung       # chung: đường dẫn thư mục Chung, hay hàm trả về nó (Bàn Việc có thể tìm ra Chung sau lúc mở)
        self.conf, self.tep_tt = os.path.join(_goc(), 'rclone.conf'), os.path.join(_goc(), 'drive.json')
        self.chay = chay or self._chay            # chay(lệnh, hết giờ, thay_dong) -> mã thoát; thay_dong(dòng) với từng dòng rclone in ra
        self.tt = {'noi': False, 'luc': 0, 'loi': '', 'so': 0, 'dang': ''}
        self.link = ''
        self.khoa = threading.Lock()
        try:
            with open(self.tep_tt, encoding='utf-8') as f:
                j = json.load(f)
            if isinstance(j, dict):
                self.tt.update({k: j[k] for k in ('noi', 'luc', 'loi', 'so') if k in j})
        except (OSError, ValueError):
            pass

    @property
    def chung(self):
        return (self._chung() if callable(self._chung) else self._chung) or ''

    def _luu(self):
        try:
            os.makedirs(_goc(), exist_ok=True)
            with open(self.tep_tt + '.tam', 'w', encoding='utf-8') as f:
                json.dump({k: self.tt[k] for k in ('noi', 'luc', 'loi', 'so')}, f, ensure_ascii=False)
            os.replace(self.tep_tt + '.tam', self.tep_tt)
        except OSError:
            pass

    @staticmethod
    def _chay(lenh, het_gio, thay_dong=lambda s: None):
        p = subprocess.Popen(lenh, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, creationflags=_KHONG_CUA_SO,
                             text=True, encoding='utf-8', errors='replace')
        han = threading.Timer(het_gio, p.kill)
        han.start()
        try:
            for dong in p.stdout:
                thay_dong(dong.rstrip())
            return p.wait()
        finally:
            han.cancel()

    def xem(self):
        rc = bool(tim_rclone(self.chung))
        with self.khoa:
            return dict(self.tt, rclone=rc, link=self.link if self.tt['dang'] == 'noi' else '', thu_muc=THU_MUC)

    def _nen(self, viec, lam):
        with self.khoa:
            if self.tt['dang']:
                raise ValueError('Bàn Việc đang %s, chờ xong đã.' % ('chờ đăng nhập Google' if self.tt['dang'] == 'noi' else 'lấy Drive về'))
            self.tt['dang'] = viec

        def chay():
            try:
                lam()
            except Exception as e:
                with self.khoa:
                    self.tt['loi'] = str(e)[:200]
            finally:
                with self.khoa:
                    self.tt['dang'] = ''
                    self._luu()
        threading.Thread(target=chay, daemon=True).start()

    def noi(self):
        """Mở trang đăng nhập Google trong trình duyệt của máy này; người dùng đăng nhập xong thì lấy Drive về ngay."""
        rc = tim_rclone(self.chung)
        if not rc:
            raise ValueError('Máy này chưa có công cụ lấy Drive. Chờ máy chủ đặt sẵn (vài phút) rồi bấm lại, hay báo người điều hành.')

        def lam():
            self.link = ''
            os.makedirs(_goc(), exist_ok=True)
            ma = self.chay([rc, 'config', 'create', REMOTE, 'drive', 'scope=drive.readonly', '--config', self.conf], HAN_NOI,
                           lambda d: setattr(self, 'link', (_LINK.search(d).group(0) if _LINK.search(d) else self.link)))
            with self.khoa:
                self.tt.update(noi=ma == 0, loi='' if ma == 0 else 'Chưa đăng nhập được Google (hết giờ hay bị từ chối). Bấm Nối Google Drive để thử lại.')
            if ma == 0:
                self._keo(rc)
        self._nen('noi', lam)

    def keo(self):
        rc = tim_rclone(self.chung)
        if not rc or not self.tt['noi']:
            raise ValueError('Chưa nối Google Drive.')
        self._nen('keo', lambda: self._keo(rc))

    def _keo(self, rc):
        with self.khoa:
            self.tt['dang'] = 'keo'
        if shutil.disk_usage(self.thu_muc).free < CON_TRONG:
            raise ValueError('Ổ đĩa máy này còn dưới 5 GB nên chưa lấy Drive về. Dọn bớt ổ rồi bấm Lấy về ngay.')
        loi = []
        for con, them in NGUON:
            dich = os.path.join(self.thu_muc, THU_MUC, con)
            ma = self.chay([rc, 'copy', REMOTE + ':', dich, '--drive-export-formats', 'docx,xlsx,pptx', '--drive-skip-shortcuts', '--max-size', '200M',
                            '--transfers', '4', '--config', self.conf] + them, HAN_KEO)
            if ma != 0:
                loi.append(con)
        so = sum(len(fs) for _, _, fs in os.walk(os.path.join(self.thu_muc, THU_MUC)))
        with self.khoa:
            self.tt.update(luc=time.time(), so=so, loi=('Lấy chưa trọn phần %s; lượt sau lấy tiếp.' % ', '.join(loi)) if loi else '')

    def ngat(self):
        rc = tim_rclone(self.chung)
        if rc:
            self.chay([rc, 'config', 'delete', REMOTE, '--config', self.conf], 60)
        with self.khoa:
            self.tt.update(noi=False, loi='')
            self._luu()

    def vong(self):
        """Đã nối thì cứ mười lăm phút lấy lại một lượt (chỉ tải file mới hay vừa sửa)."""
        while True:
            time.sleep(60)
            try:
                if self.tt['noi'] and not self.tt['dang'] and time.time() - self.tt['luc'] > NHIP:
                    self.keo()
            except Exception:
                pass
