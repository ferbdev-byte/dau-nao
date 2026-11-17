# -*- coding: utf-8 -*-
"""Thư mục "Gửi lên máy chủ": chỗ người dùng tự bỏ file cần đưa lên. Bàn Việc không tự lấy file ở chỗ nào khác ngoài thư mục làm việc.

Thư mục nằm ngoài thư mục làm việc (%USERPROFILE%\\Gui-len-may-chu, có lối tắt "Gửi lên máy chủ" trên Desktop), nên chưa có gì lên máy chủ
cho tới khi gửi. Hai cách gửi:
- tự gửi: mỗi ngày, tới GIO (16:30, trước 17:00) Bàn Việc dời mọi file trong đó vào <thư mục làm việc>\\Gui-len, Syncthing đưa lên;
  máy tắt lúc đó thì gửi ngay khi mở lại (kể cả sáng hôm sau). Người dùng tắt được (chỉ gửi khi tự bấm);
- người dùng bấm Gửi ngay trên Bàn Việc.
Bỏ nhầm file thì lấy ra trước giờ gửi là xong. File dời đi giữ nguyên cây thư mục. Gửi lại file cùng tên (bản sửa) thì thay bản cũ trong Gui-len: máy chủ có một bản mới nhất,
bản cũ máy chủ vẫn giữ trong lịch sử phiên bản. Mỗi lần gửi ghi vào file NHAT_KY trong thư mục, để người dùng biết file đã đi đâu.
Không gửi file khoá của Office (~$), file ẩn, file tạm, lối tắt, file vừa sửa chưa tới 10 giây (đang chép dở).
"""
import datetime
import json
import os
import shutil
import threading
import time

THU_MUC = 'Gui-len-may-chu'
LOI_TAT = 'Gửi lên máy chủ.url'
GIO = (16, 30)
BO_DUOI = ('.tmp', '.temp', '.part', '.crdownload', '.lnk', '.url', '.ini')
NHAT_KY = '_Đã gửi lên máy chủ.txt'


def mac_dinh():
    return os.path.join(os.environ.get('USERPROFILE') or os.path.expanduser('~'), THU_MUC)


def moc_gan_nhat(now):
    """Lúc tự gửi gần nhất đã qua: GIO hôm nay nếu đã qua, không thì GIO hôm qua."""
    t = datetime.datetime.fromtimestamp(now)
    m = t.replace(hour=GIO[0], minute=GIO[1], second=0, microsecond=0)
    return m if t >= m else m - datetime.timedelta(days=1)


class HopGui:
    def __init__(self, thu_muc, so_file, hop=None, dich='Gui-len'):
        self.thu_muc, self.so_file = thu_muc, so_file
        self.hop = hop or mac_dinh()
        self.dich = os.path.join(thu_muc, dich)
        self.khoa = threading.Lock()
        self.so = {'tu_gui': True, 'ngay': moc_gan_nhat(time.time()).date().isoformat(), 'luc': 0, 'so': 0}   # lần đầu: không gửi bù mốc đã qua
        try:
            with open(so_file, encoding='utf-8') as f:
                j = json.load(f)
            if isinstance(j, dict):
                self.so.update({k: j[k] for k in self.so if k in j and type(j[k]) is type(self.so[k])})
        except (OSError, ValueError):
            pass
        os.makedirs(self.hop, exist_ok=True)

    def _luu(self):
        os.makedirs(os.path.dirname(self.so_file), exist_ok=True)
        with open(self.so_file + '.tam', 'w', encoding='utf-8') as f:
            json.dump(self.so, f)
        os.replace(self.so_file + '.tam', self.so_file)

    def _ds(self, now):
        ra = []
        for thu, ds, fs in os.walk(self.hop):
            ds[:] = [d for d in ds if not d.startswith(('.', '~'))]
            for f in fs:
                if f.startswith(('~$', '.')) or f.lower().endswith(BO_DUOI) or (f == NHAT_KY and thu == self.hop):
                    continue
                p = os.path.join(thu, f)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                if st.st_size > 0 and now - st.st_mtime >= 10:
                    ra.append((os.path.relpath(p, self.hop), st.st_size))
        return sorted(ra)

    def gui(self, now=None, tu=False):
        """Dời mọi file đang chờ vào Gui-len. Trả về số file đã dời."""
        now = time.time() if now is None else now
        n, da = 0, []
        with self.khoa:
            for rel, _c in self._ds(now):
                d = os.path.join(self.dich, os.path.dirname(rel))
                try:
                    os.makedirs(d, exist_ok=True)
                    shutil.copy2(os.path.join(self.hop, rel), os.path.join(d, os.path.basename(rel)) + '.tam-gui')
                    os.replace(os.path.join(d, os.path.basename(rel)) + '.tam-gui', os.path.join(d, os.path.basename(rel)))   # bản sửa thay bản cũ
                    os.remove(os.path.join(self.hop, rel))
                    n += 1
                    da.append(rel)
                except OSError:
                    continue
            if da:
                self._ghi_nhat_ky(now, da)
            for thu, _ds, _fs in sorted(os.walk(self.hop), key=lambda x: -len(x[0])):
                if os.path.normcase(thu) != os.path.normcase(self.hop):
                    try:
                        os.rmdir(thu)          # thư mục con đã trống
                    except OSError:
                        pass
            if tu:
                self.so['ngay'] = moc_gan_nhat(now).date().isoformat()
            if n:
                self.so['luc'], self.so['so'] = now, n
            self._luu()
        return n

    def _ghi_nhat_ky(self, now, da):
        p = os.path.join(self.hop, NHAT_KY)
        try:
            with open(p, encoding='utf-8-sig') as f:
                cu = f.read().splitlines()[2:]
        except OSError:
            cu = []
        moi = ['%s  %s' % (datetime.datetime.fromtimestamp(now).strftime('%d/%m %H:%M'), r.replace('\\', '/')) for r in da]
        dau = ['File trong thư mục này đã gửi lên máy chủ thì chuyển sang %s. Mới nhất ở trên:' % self.dich, '']
        try:
            with open(p, 'w', encoding='utf-8-sig') as f:
                f.write('\n'.join(dau + moi[::-1] + cu[:200 - len(moi)]) + '\n')
        except OSError:
            pass

    def dat(self, tu_gui):
        with self.khoa:
            self.so['tu_gui'] = bool(tu_gui)
            self._luu()

    def den_gio(self, now=None):
        """Tới lượt tự gửi chưa: đang bật và mốc GIO gần nhất chưa gửi (máy tắt lúc 16:30 thì mở lại là gửi bù, kể cả sáng hôm sau)."""
        now = time.time() if now is None else now
        return self.so['tu_gui'] and self.so['ngay'] < moc_gan_nhat(now).date().isoformat()

    def xem(self, now=None):
        now = time.time() if now is None else now
        with self.khoa:
            ds = self._ds(now)
            return {'thu_muc': self.hop, 'cho': [{'ten': r.replace('\\', '/'), 'kb': max(1, c // 1024)} for r, c in ds[:20]], 'so_cho': len(ds),
                    'tu_gui': self.so['tu_gui'], 'gio': '%02d:%02d' % GIO, 'luc': self.so['luc'], 'so': self.so['so']}

    def loi_tat(self, desktop, cu=()):
        """Lối tắt "Gửi lên máy chủ" trên Desktop mở thẳng thư mục này. Chưa có thì tạo; có rồi mà trỏ chỗ cũ của Bàn Việc (cu) thì sửa; khác thì để nguyên."""
        if not desktop or not os.path.isdir(desktop):
            return
        p = os.path.join(desktop, LOI_TAT)
        moi = '[InternetShortcut]\nURL=file:///%s\n' % os.path.abspath(self.hop).replace('\\', '/')
        try:
            with open(p, encoding='utf-8') as f:
                co = f.read()
        except OSError:
            co = None
        if co is None or (co != moi and any(co == '[InternetShortcut]\nURL=file:///%s\n' % os.path.abspath(x).replace('\\', '/') for x in cu)):
            try:
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(moi)
            except OSError:
                pass

    def vong(self, ghi=lambda s: None, day=lambda: None):
        while True:
            try:
                if self.den_gio():
                    n = self.gui(tu=True)
                    if n:
                        ghi('Tới giờ gửi: đã đưa %d file trong thư mục Gửi lên máy chủ vào %s' % (n, os.path.basename(self.dich)))
                        day()
            except Exception as e:
                ghi('Gửi lên máy chủ gặp lỗi: %s' % str(e)[:200])
            time.sleep(60)
