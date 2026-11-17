# -*- coding: utf-8 -*-
"""Thư mục "Gửi lên máy chủ": chỗ người dùng tự bỏ file cần đưa lên. Bàn Việc không tự lấy file ở chỗ nào khác ngoài thư mục làm việc.

Thư mục nằm ngoài thư mục làm việc (%USERPROFILE%\\Gui-len-may-chu, có lối tắt "Gửi lên máy chủ" trên Desktop), nên chưa có gì lên máy chủ
cho tới khi gửi. Hai cách gửi:
- tự gửi: mỗi ngày làm việc, tới GIO (16:30, trước 17:00) Bàn Việc dời mọi file trong đó vào <thư mục làm việc>\\Gui-len, Syncthing đưa lên;
  máy tắt lúc đó thì gửi khi mở lại sau giờ đó trong ngày. Người dùng tắt được (chỉ gửi khi tự bấm);
- người dùng bấm Gửi ngay trên Bàn Việc.
Bỏ nhầm file thì lấy ra trước giờ gửi là xong. File dời đi giữ nguyên cây thư mục, không đè file đang có (trùng tên thì thêm số).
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


def mac_dinh():
    return os.path.join(os.environ.get('USERPROFILE') or os.path.expanduser('~'), THU_MUC)


def _ten_trong(d, ten):
    goc, duoi = os.path.splitext(ten)
    p, i = os.path.join(d, ten), 1
    while os.path.exists(p):
        i += 1
        p = os.path.join(d, '%s (%d)%s' % (goc, i, duoi))
    return p


class HopGui:
    def __init__(self, thu_muc, so_file, hop=None, dich='Gui-len'):
        self.thu_muc, self.so_file = thu_muc, so_file
        self.hop = hop or mac_dinh()
        self.dich = os.path.join(thu_muc, dich)
        self.khoa = threading.Lock()
        self.so = {'tu_gui': True, 'ngay': '', 'luc': 0, 'so': 0}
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
                if f.startswith(('~$', '.')) or f.lower().endswith(BO_DUOI):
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
        n = 0
        with self.khoa:
            for rel, _c in self._ds(now):
                d = os.path.join(self.dich, os.path.dirname(rel))
                try:
                    os.makedirs(d, exist_ok=True)
                    shutil.move(os.path.join(self.hop, rel), _ten_trong(d, os.path.basename(rel)))
                    n += 1
                except OSError:
                    continue
            for thu, _ds, _fs in sorted(os.walk(self.hop), key=lambda x: -len(x[0])):
                if os.path.normcase(thu) != os.path.normcase(self.hop):
                    try:
                        os.rmdir(thu)          # thư mục con đã trống
                    except OSError:
                        pass
            if tu:
                self.so['ngay'] = datetime.date.fromtimestamp(now).isoformat()
            if n:
                self.so['luc'], self.so['so'] = now, n
            self._luu()
        return n

    def dat(self, tu_gui):
        with self.khoa:
            self.so['tu_gui'] = bool(tu_gui)
            self._luu()

    def den_gio(self, now=None):
        """Tới lượt tự gửi chưa: đang bật, đã qua GIO, hôm nay chưa tự gửi."""
        now = time.time() if now is None else now
        t = datetime.datetime.fromtimestamp(now)
        return self.so['tu_gui'] and (t.hour, t.minute) >= GIO and self.so['ngay'] != t.date().isoformat()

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
