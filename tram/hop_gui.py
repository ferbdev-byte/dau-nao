# -*- coding: utf-8 -*-
"""Thư mục "Gửi lên máy chủ": chỗ người dùng tự bỏ file cần đưa lên. Bàn Việc không tự lấy file ở chỗ nào khác ngoài thư mục làm việc.

Thư mục nằm ngoài thư mục làm việc (%USERPROFILE%\\Gui-len-may-chu, có lối tắt "Gửi lên máy chủ" trên Desktop), nên chưa có gì lên máy chủ
cho tới khi gửi. Hai cách gửi:
- tự gửi: mỗi ngày, tới GIO (16:30, trước 17:00) Bàn Việc dời mọi file trong đó vào <thư mục làm việc>\\Gui-len, Syncthing đưa lên;
  máy tắt lúc đó thì gửi ngay khi mở lại (kể cả sáng hôm sau). Người dùng tắt được (chỉ gửi khi tự bấm);
- người dùng bấm Gửi ngay trên Bàn Việc.
Bỏ nhầm file thì lấy ra trước giờ gửi là xong. File dời đi giữ nguyên cây thư mục. Bản 51: Gui-len đã có file khác cùng tên thì không đè
(hai khách cùng tên "Hop dong.docx" từng đè nhau): file mới thêm (2), (3) vào tên; y hệt nội dung thì coi như đã gửi. Mỗi lần gửi ghi vào file NHAT_KY trong thư mục, để người dùng biết file đã đi đâu.
Không gửi file khoá của Office (~$), file ẩn, file tạm, lối tắt, file vừa sửa chưa tới 10 giây (đang chép dở).
Bản 48: lượt bất thường (quá NHIEU_FILE file, quá NHIEU_MB, hay toàn ảnh) thì không tự gửi, chờ người dùng xem lại rồi bấm Gửi ngay.
Gửi nhầm thì Rút lại: máy chủ bỏ bản của nó và mọi bản cũ (phiếu rut-lai), xong Bàn Việc cất file về thư mục RUT trong Gửi lên máy chủ
(không tự gửi lại). Không xoá file nào trên máy nhân viên.
Bản 51: menu chuột phải Gửi tới > Gửi lên máy chủ (lối tắt GUI_TOI trong thư mục SendTo, trỏ BanViec.exe --gui-len): file đang nằm ở Zalo,
Tải về, Desktop... được chép (không dời) vào thư mục này, file gốc để nguyên chỗ cũ.
"""
import datetime
import filecmp
import json
import os
import secrets
import shutil
import threading
import time

THU_MUC = 'Gui-len-may-chu'
LOI_TAT = 'Gửi lên máy chủ.url'
GIO = (16, 30)
BO_DUOI = ('.tmp', '.temp', '.part', '.crdownload', '.lnk', '.url', '.ini')
NHAT_KY = '_Đã gửi lên máy chủ.txt'
RUT = '_Đã rút lại'                     # file rút lại cất ở đây, không tự gửi lại
NHIEU_FILE, NHIEU_MB = 200, 1024        # một lượt quá chừng này thì không tự gửi
ANH = ('.jpg', '.jpeg', '.png', '.heic', '.heif', '.gif', '.bmp', '.webp', '.mp4', '.mov', '.avi')
HOP_THU, PHIEU_RUT, TRA_RUT = '_hop-thu', 'rut-lai', 'rut-lai-tra'
GUI_TOI = 'Gửi lên máy chủ.lnk'        # trong thư mục SendTo của Windows: menu chuột phải Gửi tới
SENDTO = '{8983036C-27C0-404B-8F08-102D10DCFD74}'   # mã thư mục SendTo của Windows (Known Folder)
THAM_SO = '--gui-len'


def mac_dinh():
    return os.path.join(os.environ.get('USERPROFILE') or os.path.expanduser('~'), THU_MUC)


def moc_gan_nhat(now):
    """Lúc tự gửi gần nhất đã qua: GIO hôm nay nếu đã qua, không thì GIO hôm qua."""
    t = datetime.datetime.fromtimestamp(now)
    m = t.replace(hour=GIO[0], minute=GIO[1], second=0, microsecond=0)
    return m if t >= m else m - datetime.timedelta(days=1)


def _ten_moi(d, ten):
    """Đường dẫn trong d cho ten mà chưa có gì chiếm: trùng thì thêm (2), (3)..."""
    goc, duoi = os.path.splitext(ten)
    for k in range(1, 1000):
        p = os.path.join(d, ten if k == 1 else '%s (%d)%s' % (goc, k, duoi))
        if not os.path.exists(p):
            return p
    raise OSError('quá nhiều file cùng tên')


def chep_vao(hop, ds):
    """Gửi tới > Gửi lên máy chủ: chép (không dời) các file hay thư mục người dùng chọn vào thư mục Gửi lên máy chủ; gốc để nguyên.
    Trùng tên với file đang chờ thì thêm (2). Trả về (số file đã chép, [lời báo file không chép được])."""
    os.makedirs(hop, exist_ok=True)
    goc = os.path.normcase(os.path.abspath(hop))
    n, loi = 0, []
    for x in ds:
        p = os.path.abspath(str(x).strip().strip('"'))
        ten = os.path.basename(p.rstrip('\\/')) or p
        if os.path.normcase(p) == goc or os.path.normcase(p).startswith(goc + os.sep):
            continue                                     # đã nằm trong Gửi lên máy chủ
        try:
            if os.path.isdir(p):
                dich = _ten_moi(hop, ten)
                shutil.copytree(p, dich, ignore=shutil.ignore_patterns('~$*', '*.lnk', '*.url', '*.tmp', 'desktop.ini', 'Thumbs.db'))
                n += sum(len(fs) for _t, _d, fs in os.walk(dich))
            elif os.path.isfile(p):
                if ten.lower().endswith(BO_DUOI) or ten.startswith('~$'):
                    loi.append('%s: lối tắt hay file tạm, không phải tài liệu' % ten)
                    continue
                shutil.copy2(p, _ten_moi(hop, ten))
                n += 1
            else:
                loi.append('%s: không thấy file' % ten)
        except OSError as e:
            loi.append('%s: %s' % (ten, e.strerror or e))
    return n, loi


def lnk(p, dich, doi_so=''):
    """Viết lối tắt Windows p chạy dich kèm doi_so, qua COM IShellLinkW của Windows (gọi bằng ctypes, không cần thư viện thêm)."""
    import ctypes
    from ctypes import wintypes
    ole = ctypes.OleDLL('ole32')

    class GUID(ctypes.Structure):
        _fields_ = [('a', ctypes.c_ulong), ('b', ctypes.c_ushort), ('c', ctypes.c_ushort), ('d', ctypes.c_ubyte * 8)]

    def guid(x):
        g = GUID()
        ole.CLSIDFromString(ctypes.c_wchar_p(x), ctypes.byref(g))
        return g

    def goi(obj, i, *args, kieu=()):            # gọi hàm thứ i trong bảng hàm của một đối tượng COM
        vt = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *kieu)(vt[i])(obj, *args)
    try:
        ole.CoInitialize(None)
        mo = True
    except OSError:                              # luồng này đã khởi động COM kiểu khác: dùng luôn
        mo = False
    sl, pf = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        ole.CoCreateInstance(ctypes.byref(guid('{00021401-0000-0000-C000-000000000046}')), None, 1,
                             ctypes.byref(guid('{000214F9-0000-0000-C000-000000000046}')), ctypes.byref(sl))     # ShellLink, IShellLinkW
        goi(sl, 20, dich, kieu=(ctypes.c_wchar_p,))                            # SetPath
        if doi_so:
            goi(sl, 11, doi_so, kieu=(ctypes.c_wchar_p,))                      # SetArguments
        goi(sl, 9, os.path.dirname(dich), kieu=(ctypes.c_wchar_p,))            # SetWorkingDirectory
        goi(sl, 17, dich, 0, kieu=(ctypes.c_wchar_p, ctypes.c_int))            # SetIconLocation
        goi(sl, 0, ctypes.byref(guid('{0000010b-0000-0000-C000-000000000046}')), ctypes.byref(pf), kieu=(ctypes.c_void_p, ctypes.c_void_p))  # IPersistFile
        goi(pf, 6, p, True, kieu=(ctypes.c_wchar_p, wintypes.BOOL))            # Save
    finally:
        for x in (pf, sl):
            if x.value:
                goi(x, 2)                                                      # Release
        if mo:
            ole.CoUninitialize()


class HopGui:
    def __init__(self, thu_muc, so_file, hop=None, dich='Gui-len'):
        self.thu_muc, self.so_file = thu_muc, so_file
        self.hop = hop or mac_dinh()
        self.dich = os.path.join(thu_muc, dich)
        self.khoa = threading.Lock()
        self.so = {'tu_gui': True, 'ngay': moc_gan_nhat(time.time()).date().isoformat(), 'luc': 0, 'so': 0,   # lần đầu: không gửi bù mốc đã qua
                   'da_gui': [], 'rut': {}, 'giu': '', 'ket': [], 'gui_toi': ''}   # ket: file lượt vừa rồi chưa gửi được (đang mở...)   # da_gui: [[đường dẫn, lúc]] mới trước; rut: đường dẫn -> {ma, tt, loi}; giu: lý do không tự gửi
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
            ds[:] = [d for d in ds if not d.startswith(('.', '~')) and not (d == RUT and thu == self.hop)]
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

    @staticmethod
    def _ten_dich(d, ten, nguon):
        """Tên trong Gui-len cho file nguon: (tên, đã có y hệt). Chưa có thì giữ tên; đã có file khác cùng tên thì thêm (2), (3)..."""
        goc, duoi = os.path.splitext(ten)
        for k in range(1, 1000):
            t = ten if k == 1 else '%s (%d)%s' % (goc, k, duoi)
            p = os.path.join(d, t)
            if not os.path.exists(p):
                return t, False
            try:
                if os.path.isfile(p) and filecmp.cmp(p, nguon, shallow=False):
                    return t, True
            except OSError:
                pass
        raise OSError('quá nhiều file cùng tên')

    def gui(self, now=None, tu=False):
        """Dời mọi file đang chờ vào Gui-len. Trả về số file đã dời."""
        now = time.time() if now is None else now
        n, da, ket = 0, [], []
        with self.khoa:
            for rel, _c in self._ds(now):
                d = os.path.join(self.dich, os.path.dirname(rel))
                nguon = os.path.join(self.hop, rel)
                try:
                    os.makedirs(d, exist_ok=True)
                    ten, co = self._ten_dich(d, os.path.basename(rel), nguon)
                    if not co:                     # file khác cùng tên đã gửi trước đó thì giữ cả hai, không đè
                        shutil.copy2(nguon, os.path.join(d, ten) + '.tam-gui')
                        os.replace(os.path.join(d, ten) + '.tam-gui', os.path.join(d, ten))
                    os.remove(nguon)
                    n += 1
                    da.append(os.path.join(os.path.dirname(rel), ten))
                except OSError:
                    ket.append(rel.replace('\\', '/'))
                    continue
            if da:
                self._ghi_nhat_ky(now, da)
                moi = [r.replace('\\', '/') for r in da]
                self.so['da_gui'] = ([[r, now] for r in moi] + [x for x in self.so['da_gui'] if x[0] not in moi])[:100]
                self.so['giu'] = ''
            for thu, _ds, _fs in sorted(os.walk(self.hop), key=lambda x: -len(x[0])):
                if os.path.normcase(thu) != os.path.normcase(self.hop):
                    try:
                        os.rmdir(thu)          # thư mục con đã trống
                    except OSError:
                        pass
            self.so['ket'] = ket[:50]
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

    def bat_thuong(self, now=None):
        """Lượt đang chờ có bất thường không (lỡ kéo cả thư mục, cả kho ảnh): trả về lý do, hay rỗng."""
        ds = self._ds(time.time() if now is None else now)
        if len(ds) > NHIEU_FILE:
            return '%d file một lượt' % len(ds)
        mb = sum(c for _r, c in ds) / 1048576
        if mb > NHIEU_MB:
            return '%.1f GB một lượt' % (mb / 1024)
        anh = sum(1 for r, _c in ds if r.lower().endswith(ANH))
        if len(ds) >= 20 and anh >= 0.8 * len(ds):
            return '%d trong %d file là ảnh hay video' % (anh, len(ds))
        return ''

    def rut(self, rel, now=None):
        """Rút lại một file đã gửi: gửi phiếu cho máy chủ bỏ bản của nó và mọi bản cũ. Máy chủ làm xong thì xong_rut cất file về RUT."""
        now = time.time() if now is None else now
        r = str(rel or '').replace('\\', '/').strip('/')
        p = os.path.normpath(os.path.join(self.dich, *r.split('/'))) if r else ''
        if not r or '..' in r.split('/') or not os.path.normcase(p).startswith(os.path.join(os.path.normcase(os.path.normpath(self.dich)), '')):
            raise ValueError('Chỉ rút lại được file đã gửi trong Gui-len.')
        if not os.path.isfile(p):
            raise ValueError('Không thấy file này trong Gui-len nữa.')
        ma = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))
        d = os.path.join(self.thu_muc, HOP_THU, PHIEU_RUT)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, ma + '.json.tam'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ma': ma, 'luc': int(now), 'ds': [r]}, f, ensure_ascii=False)
        os.replace(os.path.join(d, ma + '.json.tam'), os.path.join(d, ma + '.json'))
        with self.khoa:
            self.so['rut'][r] = {'ma': ma, 'tt': 'dang', 'luc': int(now)}
            self._luu()
        return ma

    def xong_rut(self, now=None):
        """Đọc câu trả lời rút lại. Máy chủ đã bỏ bản của nó thì cất file từ Gui-len về RUT trong Gửi lên máy chủ (không xoá, không tự gửi lại)."""
        now = time.time() if now is None else now
        doi = False
        with self.khoa:
            for r, x in list(self.so['rut'].items()):
                if x.get('tt') != 'dang':
                    if now - x.get('luc', now) > 7 * 86400:
                        del self.so['rut'][r]
                        doi = True
                    continue
                try:
                    with open(os.path.join(self.thu_muc, HOP_THU, TRA_RUT, x['ma'] + '.json'), encoding='utf-8') as f:
                        tra = json.load(f)
                except (OSError, ValueError):
                    if now - x.get('luc', now) > 600:
                        x.update(tt='loi', loi='Máy chủ chưa trả lời. Kiểm tra máy chủ còn chạy rồi bấm Rút lại lần nữa.')
                        doi = True
                    continue
                if any(isinstance(y, dict) and y.get('duong') == r for y in tra.get('ds') or []):
                    src = os.path.join(self.dich, *r.split('/'))
                    dst = os.path.join(self.hop, RUT, *r.split('/'))
                    try:
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        if os.path.exists(dst):
                            dst = '%s (%d)%s' % (os.path.splitext(dst)[0], int(now), os.path.splitext(dst)[1])
                        if os.path.isfile(src):
                            shutil.move(src, dst)
                        x.update(tt='xong', luc=int(now))
                    except OSError:
                        x.update(tt='loi', loi='Máy chủ đã bỏ bản của nó, nhưng chưa cất được file trên máy này (file đang mở?). Đóng file rồi bấm Rút lại lần nữa.')
                    self.so['da_gui'] = [y for y in self.so['da_gui'] if y[0] != r]
                else:
                    x.update(tt='loi', loi=str(tra.get('loi') or 'Máy chủ không rút lại được file này.')[:300])
                doi = True
            if doi:
                self._luu()
        return doi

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
            gan = [{'ten': r, 'luc': int(l), 'rut': (self.so['rut'].get(r) or {}).get('tt', ''), 'loi': (self.so['rut'].get(r) or {}).get('loi', '')}
                   for r, l in self.so['da_gui'][:15] if now - l < 30 * 86400]
            return {'thu_muc': self.hop, 'cho': [{'ten': r.replace('\\', '/'), 'kb': max(1, c // 1024)} for r, c in ds[:20]], 'so_cho': len(ds),
                    'tu_gui': self.so['tu_gui'], 'gio': '%02d:%02d' % GIO, 'luc': self.so['luc'], 'so': self.so['so'], 'giu': self.so['giu'], 'da_gui': gan}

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

    def menu_gui_toi(self, sendto, exe, viet=lnk):
        """Lối tắt Gửi lên máy chủ trong thư mục SendTo (menu chuột phải Gửi tới), chạy exe --gui-len. Chưa có, hay exe đã dời chỗ, thì viết."""
        if not sendto or not os.path.isdir(sendto) or not exe or not os.path.isfile(exe):
            return False
        p = os.path.join(sendto, GUI_TOI)
        if os.path.isfile(p) and self.so.get('gui_toi') == exe:
            return False
        try:
            viet(p, exe, THAM_SO)
        except OSError:
            return False
        with self.khoa:
            self.so['gui_toi'] = exe
            self._luu()
        return True

    def vong(self, ghi=lambda s: None, day=lambda: None):
        while True:
            try:
                if self.den_gio():
                    ly = self.bat_thuong()
                    if ly:                         # lỡ kéo cả thư mục ảnh hay vài nghìn file: không tự gửi, chờ người dùng xem lại
                        with self.khoa:
                            if self.so['giu'] != ly:
                                self.so['giu'] = ly
                                self._luu()
                                ghi('Không tự gửi lúc %02d:%02d: %s. Xem lại thư mục Gửi lên máy chủ rồi bấm Gửi ngay nếu đúng là cần gửi' % (GIO + (ly,)))
                    else:
                        n = self.gui(tu=True)
                        if n:
                            ghi('Tới giờ gửi: đã đưa %d file trong thư mục Gửi lên máy chủ vào %s' % (n, os.path.basename(self.dich)))
                            day()
                if self.xong_rut():
                    day()
            except Exception as e:
                ghi('Gửi lên máy chủ gặp lỗi: %s' % str(e)[:200])
            time.sleep(60)
