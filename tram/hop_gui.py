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
Bản 59: mỗi file đưa vào Gui-len là một giao dịch: mã riêng, mã băm sha256, cỡ, lúc gửi, ghi trong phiếu _hop-thu\\gui-len\\<mã>.json.
Máy chủ nhận đủ file, đúng mã băm thì ghi biên nhận _hop-thu\\bien-nhan\\<mã>.json; chưa có biên nhận thì không nói máy chủ đã nhận.
Rút lại đi theo mã giao dịch: máy chủ chỉ thu hồi bản của đúng lần gửi đó, cất vào khu cách ly, không xoá. Máy chủ chưa nhận xong file
(đồng bộ dở) thì trả lời "chờ": nó đã ghi lệnh thu hồi, file tới là cách ly ngay. Chỉ khi máy chủ báo đã thu hồi xong, Bàn Việc mới cất
file của người dùng về RUT. Hợp đồng với máy chủ: docs/GIAO-THUC.md, mục 16.
"""
import datetime
import errno
import filecmp
import hashlib
import json
import os
import secrets
import shutil
import threading
import time

import ghi_an_toan as gat

THU_MUC = 'Gui-len-may-chu'
LOI_TAT = 'Gửi lên máy chủ.url'
GIO = (16, 30)
BO_DUOI = ('.tmp', '.temp', '.part', '.crdownload', '.lnk', '.url', '.ini', '.tram')    # .tram: tệp tạm của Bàn Việc (ghi_an_toan)
NHAT_KY = '_Đã gửi lên máy chủ.txt'
RUT = '_Đã rút lại'                     # file rút lại cất ở đây, không tự gửi lại
NHIEU_FILE, NHIEU_MB = 200, 1024        # một lượt quá chừng này thì không tự gửi
ANH = ('.jpg', '.jpeg', '.png', '.heic', '.heif', '.gif', '.bmp', '.webp', '.mp4', '.mov', '.avi')
HOP_THU, PHIEU_RUT, TRA_RUT = '_hop-thu', 'rut-lai', 'rut-lai-tra'
PHIEU_GUI, BIEN_NHAN = 'gui-len', 'bien-nhan'   # bản 59: phiếu gửi Bàn Việc ghi cho từng file, biên nhận máy chủ ghi cho từng file
GIU_DA_RUT = 86400                      # file đã rút lại xong còn hiện trong Đã gửi gần đây một ngày, rồi thôi
CHO_TRA_LOI = 600                       # phiếu rút lại chưa có trả lời quá chừng này giây thì báo
GIU_CHO = 30 * 86400                    # tên file đã rút lại không dùng lại trong Gui-len chừng này (máy chủ còn canh chỗ đó, file tới lại là cách ly)
GIU_PHIEU_GUI = 35 * 86400              # phiếu gửi và biên nhận cũ hơn chừng này thì dọn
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


def sha256_tep(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for khoi in iter(lambda: f.read(1 << 20), b''):
            h.update(khoi)
    return h.hexdigest()


def ma_giao_dich(now):
    """Mã một lần gửi: giờ trên máy này và tám chữ ngẫu nhiên, không trùng giữa các bàn."""
    return '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(4))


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
                tam = gat.ten_tam(dich, thu_muc=True)            # chép đủ cả thư mục rồi mới hiện ra một bước, không bao giờ gửi một thư mục chép dở
                try:
                    shutil.copytree(p, tam, ignore=shutil.ignore_patterns('~$*', '*.lnk', '*.url', '*.tmp', 'desktop.ini', 'Thumbs.db'))
                except BaseException:
                    gat.xoa_tam(tam)                             # cả bản chép chỉ đọc: rmtree không xoá được, don_tam không xoá thư mục
                    raise
                gat.thay_tam(tam, dich, khong_de=True)
                n += sum(len(fs) for _t, _d, fs in os.walk(dich))
            elif os.path.isfile(p):
                if ten.lower().endswith(BO_DUOI) or ten.startswith('~$'):
                    loi.append('%s: lối tắt hay file tạm, không phải tài liệu' % ten)
                    continue
                gat.chep(p, _ten_moi(hop, ten), giu_gio=True)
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
        self._doc_luc = 0
        self.so = {'tu_gui': True, 'ngay': moc_gan_nhat(time.time()).date().isoformat(), 'luc': 0, 'so': 0,   # lần đầu: không gửi bù mốc đã qua
                   'da_gui': [], 'rut': {}, 'giu': '', 'ket': [], 'gui_toi': '', 'gd': {}, 'cam': {}, 'don': 0}
        # ket: file lượt vừa rồi chưa gửi được (đang mở...). da_gui: [[đường dẫn trong Gui-len, lúc, mã giao dịch]] mới trước (dòng cũ không có mã).
        # gd: mã giao dịch -> {duong, sha256, size, luc, nhan: lúc máy chủ ký biên nhận hay 0, khac}. rut: mã giao dịch (dòng cũ: đường dẫn)
        # -> {ma: mã phiếu rút, duong, tt: dang|cho|xong|loi, luc, loi}. giu: lý do không tự gửi. cam: tên trong Gui-len đã rút lại -> hết giữ lúc
        try:
            j = gat.doc_json(so_file)[0]
            if isinstance(j, dict):
                self.so.update({k: j[k] for k in self.so if k in j and type(j[k]) is type(self.so[k])})
        except (OSError, ValueError):
            pass
        os.makedirs(self.hop, exist_ok=True)

    def _luu(self):
        now = time.time()
        self.so['cam'] = {r: h for r, h in self.so['cam'].items() if h > now}
        os.makedirs(os.path.dirname(self.so_file), exist_ok=True)
        gat.ghi_json(self.so_file, self.so, bak=True, ma_hoa='utf-8')

    def _ds(self, now):
        ra = []
        for thu, ds, fs in os.walk(self.hop):
            ds[:] = [d for d in ds if not d.startswith(('.', '~')) and not d.lower().endswith('.tram') and not (d == RUT and thu == self.hop)]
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

    def cam(self, r):
        """Tên r (đường dẫn trong Gui-len, viết xuôi) đang giữ vì vừa rút lại: không đặt file mới vào đó (máy chủ còn canh chỗ đó)."""
        return self.so['cam'].get(str(r).replace('\\', '/'), 0) > time.time()

    @staticmethod
    def _ten_dich(d, ten, nguon, cam=lambda t: False):
        """Tên trong Gui-len cho file nguon: (tên, đã có y hệt). Chưa có thì giữ tên; đã có file khác cùng tên, hay tên vừa rút lại (cam),
        thì thêm (2), (3)..."""
        goc, duoi = os.path.splitext(ten)
        for k in range(1, 1000):
            t = ten if k == 1 else '%s (%d)%s' % (goc, k, duoi)
            p = os.path.join(d, t)
            if cam(t):
                continue
            if not os.path.exists(p):
                return t, False
            try:
                if os.path.isfile(p) and filecmp.cmp(p, nguon, shallow=False):
                    return t, True
            except OSError:
                pass
        raise OSError('quá nhiều file cùng tên')

    def _ghi_phieu(self, ten, j):
        d = os.path.join(self.thu_muc, HOP_THU, ten)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, j['ma'] + '.json')
        gat.ghi_json(p, j, ma_hoa='utf-8', ensure_ascii=False)     # thư mục đồng bộ: không .bak

    def _dang_ky(self, r, sha, size, luc, now):
        """Lập giao dịch cho file r (đường dẫn trong Gui-len) và ghi phiếu gửi cho máy chủ. Gọi khi đang giữ khoá. Trả về mã giao dịch."""
        ma = ma_giao_dich(now)
        self._ghi_phieu(PHIEU_GUI, {'v': 1, 'ma': ma, 'duong': r, 'sha256': sha, 'size': int(size), 'luc': int(luc)})
        self.so['gd'][ma] = {'duong': r, 'sha256': sha, 'size': int(size), 'luc': int(luc), 'nhan': 0, 'khac': False}
        return ma

    def _gd_cua(self, r):
        """Giao dịch mới nhất của file r trong Gui-len, hay ''. Gọi khi đang giữ khoá."""
        ds = [(g['luc'], m) for m, g in self.so['gd'].items() if g.get('duong') == r]
        return max(ds)[1] if ds else ''

    def _ghi_da_gui(self, ds, now):
        moi = [r for r, _m in ds]
        self.so['da_gui'] = ([[r, now, m] for r, m in ds] + [x for x in self.so['da_gui'] if x[0] not in moi])[:100]

    def dang_ky(self, rel, sha, size, now=None):
        """File người dùng thả vào Bàn Việc đã nằm trong Gui-len (rel): lập giao dịch như file gửi từ thư mục Gửi lên máy chủ. Trả về mã."""
        now = time.time() if now is None else now
        r = str(rel).replace('\\', '/').strip('/')
        with self.khoa:
            ma = self._dang_ky(r, sha, size, now, now)
            self._ghi_da_gui([(r, ma)], now)
            self._luu()
        return ma

    def gui(self, now=None, tu=False):
        """Dời mọi file đang chờ vào Gui-len, mỗi file một giao dịch có phiếu gửi. Trả về số file đã dời."""
        now = time.time() if now is None else now
        n, da, ket = 0, [], []
        with self.khoa:
            for rel, _c in self._ds(now):
                d = os.path.join(self.dich, os.path.dirname(rel))
                nguon = os.path.join(self.hop, rel)
                try:
                    os.makedirs(d, exist_ok=True)
                    ten, co = self._ten_dich(d, os.path.basename(rel), nguon, lambda t: self.cam(os.path.join(os.path.dirname(rel), t)))
                    r = os.path.join(os.path.dirname(rel), ten).replace('\\', '/')
                    dich = os.path.join(d, ten)
                    if not co:                     # file khác cùng tên đã gửi trước đó thì giữ cả hai, không đè
                        tam = gat.ten_tam(dich)
                        try:
                            shutil.copy2(nguon, tam)
                            sha, size = sha256_tep(tam), os.path.getsize(tam)
                            gat.thay_tam(tam, dich)
                        finally:
                            gat.xoa_tam(tam)
                        ma = self._dang_ky(r, sha, size, now, now)
                    else:                          # y hệt bản đã gửi: dùng giao dịch của bản đó (gửi trước bản 59 thì lập mới)
                        ma = self._gd_cua(r) or self._dang_ky(r, sha256_tep(dich), os.path.getsize(dich), now, now)
                    os.remove(nguon)
                    n += 1
                    da.append((r, ma))
                except OSError:
                    ket.append(rel.replace('\\', '/'))
                    continue
            if da:
                self._ghi_nhat_ky(now, [r for r, _m in da])
                self._ghi_da_gui(da, now)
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
            gat.ghi_de(p, '\n'.join(dau + moi[::-1] + cu[:200 - len(moi)]) + '\n', ma_hoa='utf-8-sig')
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

    def doc_bien_nhan(self):
        """Đọc biên nhận máy chủ ghi cho từng giao dịch chưa có biên nhận. Trả về True khi có gì mới."""
        with self.khoa:
            cho = [m for m, g in self.so['gd'].items() if not g.get('nhan')]
        doi = False
        for m in cho:
            p = os.path.join(self.thu_muc, HOP_THU, BIEN_NHAN, m + '.json')
            try:
                with open(p, encoding='utf-8') as f:
                    j = json.load(f)
            except (OSError, ValueError):
                continue
            if not isinstance(j, dict) or j.get('ma') != m or j.get('tt') not in ('nhan', 'khac'):
                continue
            with self.khoa:
                g = self.so['gd'].get(m)
                if g and not g.get('nhan'):
                    g['nhan'], g['khac'] = int(j.get('luc') or time.time()), j['tt'] == 'khac'
                    doi = True
        if doi:
            with self.khoa:
                self._luu()
        return doi

    def rut(self, rel, now=None):
        """Rút lại một file đã gửi: phiếu cho máy chủ mang mã giao dịch và mã băm của lần gửi đó. Máy chủ chỉ thu hồi bản của đúng lần gửi ấy;
        xong thì xong_rut cất file về RUT. File gửi trước bản 59 chưa có giao dịch thì lập giao dịch ngay lúc rút."""
        now = time.time() if now is None else now
        r = str(rel or '').replace('\\', '/').strip('/')
        p = os.path.normpath(os.path.join(self.dich, *r.split('/'))) if r else ''
        if not r or '..' in r.split('/') or not os.path.normcase(p).startswith(os.path.join(os.path.normcase(os.path.normpath(self.dich)), '')):
            raise ValueError('Chỉ rút lại được file đã gửi trong Gửi lên máy chủ.')
        if not os.path.isfile(p):
            raise ValueError('Không thấy file này trong Gửi lên máy chủ nữa.')
        sha, size = sha256_tep(p), os.path.getsize(p)
        with self.khoa:
            gd = self._gd_cua(r)
            luc_cu = next((x[1] for x in self.so['da_gui'] if x[0] == r), 0)
            if not gd or self.so['gd'][gd]['sha256'] != sha:
                # gửi trước bản 59 (chưa có giao dịch), hay đã sửa file sau khi gửi: nội dung đang có là một lần gửi mới, rút cả nó
                gd = self._dang_ky(r, sha, size, (luc_cu or os.path.getmtime(p)) if not gd else now, now)
                for y in self.so['da_gui']:
                    if y[0] == r:
                        y[2:] = [gd]                       # dòng trong Đã gửi gần đây từ giờ đi theo giao dịch vừa lập
            cu = [{'gd': m, 'sha256': g['sha256']} for m, g in self.so['gd'].items()
                  if g.get('duong') == r and m != gd and self.so['rut'].get(m, {}).get('tt') != 'xong'][:20]
            ma = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))
            g = self.so['gd'][gd]
            self._ghi_phieu(PHIEU_RUT, {'v': 2, 'ma': ma, 'luc': int(now), 'ds': [r], 'gd': gd, 'sha256': g['sha256'], 'luc_gui': g['luc'], 'cu': cu})
            self.so['rut'].pop(r, None)                    # dòng cũ của bản trước 59 (khoá theo đường dẫn)
            for m in [m for m, x in self.so['rut'].items() if x.get('duong') == r and m != gd and x.get('tt') != 'xong']:
                del self.so['rut'][m]                      # lần rút trước của nội dung cũ: phiếu mới đã mang theo nó (cu)
            self.so['rut'][gd] = {'ma': ma, 'duong': r, 'tt': 'dang', 'luc': int(now)}
            self._luu()
        return ma

    def xong_rut(self, now=None):
        """Đọc câu trả lời rút lại. Máy chủ báo đã thu hồi xong bản của lần gửi đó thì cất file từ Gui-len về RUT trong Gửi lên máy chủ
        (không xoá, không tự gửi lại). Máy chủ trả lời "chờ" (file chưa tới máy chủ, đồng bộ dở) thì đợi tiếp: chưa đụng file, chưa báo xong."""
        now = time.time() if now is None else now
        doi = False
        with self.khoa:
            for k, x in list(self.so['rut'].items()):
                r = x.get('duong') or k
                if x.get('tt') == 'xong':
                    if now - x.get('luc', now) > GIU_DA_RUT:
                        del self.so['rut'][k]
                        self.so['da_gui'] = [y for y in self.so['da_gui'] if not (y[0] == r and (len(y) < 3 or y[2] in ('', k)))]
                        doi = True
                    continue
                if x.get('tt') not in ('dang', 'cho') and not x.get('het_gio') or now - x.get('luc', now) > 7 * 86400:
                    if now - x.get('luc', now) > 7 * 86400:
                        del self.so['rut'][k]
                        doi = True
                    continue                               # het_gio: báo chậm nhưng vẫn nghe câu trả lời (file lớn: máy chủ chỉ trả lời khi nhận xong)
                src = os.path.join(self.dich, *r.split('/'))
                p = os.path.join(self.thu_muc, HOP_THU, TRA_RUT, x['ma'] + '.json')
                try:
                    mt = os.path.getmtime(p)
                except OSError:
                    mt = None
                if mt is None or mt == x.get('mt'):
                    if x['tt'] == 'dang' and mt is None and now - x.get('luc', now) > CHO_TRA_LOI:
                        x.update(tt='loi', het_gio=True, loi='Máy chủ chưa xác nhận sau 10 phút. File lớn đang đồng bộ thì máy chủ trả lời khi nhận xong, '
                                                            'Bàn Việc vẫn chờ và tự cất file khi có xác nhận. Máy chủ không chạy thì báo người điều hành.')
                        doi = True
                    elif x['tt'] == 'cho' and not os.path.isfile(src):
                        x.setdefault('mat_tu', now)
                        if now - x['mat_tu'] > CHO_TRA_LOI:
                            x.update(tt='loi', het_gio=True, loi='File không còn trong Gửi lên máy chủ trên máy này mà máy chủ chưa nhận bản nào. Báo người điều hành kiểm lại.')
                            doi = True
                    continue
                try:
                    with open(p, encoding='utf-8') as f:
                        tra = json.load(f)
                except (OSError, ValueError):
                    continue
                x['mt'] = mt
                if not isinstance(tra, dict):
                    continue
                x.pop('het_gio', None)
                if tra.get('tt') == 'cho':                 # máy chủ chưa có file: đã ghi lệnh thu hồi, file tới là cách ly
                    if x['tt'] != 'cho':
                        x['tt'] = 'cho'
                        doi = True
                    continue
                if tra.get('tt') in ('da-rut', 'mot-phan') and any(isinstance(y, dict) and y.get('duong') == r for y in tra.get('ds') or []):
                    dst = os.path.join(self.hop, RUT, *r.split('/'))
                    try:
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        if os.path.exists(dst):
                            dst = '%s (%d)%s' % (os.path.splitext(dst)[0], int(now), os.path.splitext(dst)[1])
                        if os.path.isfile(src):
                            try:
                                os.rename(src, dst)          # cùng ổ: đổi tên một bước
                            except OSError as e:
                                if e.errno != errno.EXDEV:
                                    raise
                                gat.chep(src, dst, giu_gio=True)   # Gui-len (thư mục làm việc) khác ổ với %USERPROFILE%: chép đủ rồi mới bỏ bản cũ
                                os.remove(src)
                        x.update(tt='xong', luc=int(now), loi='')
                        self.so['cam'][r] = int(now + GIU_CHO)
                    except OSError:
                        x.update(tt='loi', loi='Máy chủ đã thu hồi bản của nó, nhưng chưa cất được file trên máy này (file đang mở?). Đóng file rồi bấm Rút lại lần nữa.')
                else:
                    x.update(tt='loi', loi=str(tra.get('loi') or 'Máy chủ không rút lại được file này.')[:300])
                doi = True
            if doi:
                self._luu()
        return doi

    def don(self, now=None):
        """Dọn phiếu gửi và biên nhận cũ hơn GIU_PHIEU_GUI, và giao dịch đã quá hạn trong sổ (sáu giờ làm một lần)."""
        now = time.time() if now is None else now
        if now - self.so.get('don', 0) < 6 * 3600:
            return 0
        n = 0
        for con in (PHIEU_GUI, BIEN_NHAN):
            d = os.path.join(self.thu_muc, HOP_THU, con)
            try:
                ten = os.listdir(d)
            except OSError:
                continue
            for f in ten:
                p = os.path.join(d, f)
                try:
                    if f.endswith(('.json', '.tam', '.tram')) and now - os.path.getmtime(p) > GIU_PHIEU_GUI:
                        os.remove(p)
                        n += 1
                except OSError:
                    pass
        with self.khoa:
            con = {x[2] for x in self.so['da_gui'] if len(x) > 2} | set(self.so['rut'])
            for m in [m for m, g in self.so['gd'].items() if now - g.get('luc', now) > GIU_PHIEU_GUI and m not in con]:
                del self.so['gd'][m]
            self.so['don'] = now
            self._luu()
        return n

    def dat(self, tu_gui):
        with self.khoa:
            self.so['tu_gui'] = bool(tu_gui)
            self._luu()

    def den_gio(self, now=None):
        """Tới lượt tự gửi chưa: đang bật và mốc GIO gần nhất chưa gửi (máy tắt lúc 16:30 thì mở lại là gửi bù, kể cả sáng hôm sau)."""
        now = time.time() if now is None else now
        return self.so['tu_gui'] and self.so['ngay'] < moc_gan_nhat(now).date().isoformat()

    def _tt(self, r, ma):
        """Trạng thái một file đã gửi cho trang: cho-nhan, da-nhan, khac (máy chủ nhận bản khác bản đã gửi), dang-rut, cho-thu-hoi, da-rut, loi."""
        x = self.so['rut'].get(ma) if ma else self.so['rut'].get(r)      # dòng gửi trước bản 59 không có mã: phiếu rút cũ khoá theo đường dẫn
        if x:
            return {'dang': 'dang-rut', 'cho': 'cho-thu-hoi', 'xong': 'da-rut'}.get(x.get('tt'), 'loi'), x
        g = self.so['gd'].get(ma) or {}
        return ('khac' if g.get('khac') else 'da-nhan' if g.get('nhan') else 'cho-nhan'), {}

    def tt_tep(self, r):
        """Trạng thái lần gửi mới nhất của file r trong Gui-len: như _tt, '' khi file không có giao dịch."""
        with self.khoa:
            ma = self._gd_cua(r)
            return self._tt(r, ma)[0] if ma else ''

    def xem(self, now=None):
        now = time.time() if now is None else now
        if now - self._doc_luc > 3:                      # trang hỏi hai giây một lần: biên nhận và câu trả lời rút lại đọc vài giây một lần
            self._doc_luc = now
            try:
                self.doc_bien_nhan()
                self.xong_rut(now)
            except OSError:
                pass
        with self.khoa:
            ds = self._ds(now)
            gan = []
            for y in self.so['da_gui'][:15]:
                r, l, ma = y[0], y[1], (y[2] if len(y) > 2 else '')
                if now - l >= 30 * 86400:
                    continue
                tt, x = self._tt(r, ma)
                g = self.so['gd'].get(ma) or {}
                gan.append({'ten': r, 'luc': int(l), 'tt': tt, 'nhan': int(g.get('nhan') or 0), 'xong': int(x.get('luc') or 0) if tt == 'da-rut' else 0,
                            'rut': x.get('tt', ''), 'loi': x.get('loi', '') if tt == 'loi' else ''})
            return {'thu_muc': self.hop, 'cho': [{'ten': r.replace('\\', '/'), 'kb': max(1, c // 1024)} for r, c in ds[:20]], 'so_cho': len(ds),
                    'tu_gui': self.so['tu_gui'], 'gio': '%02d:%02d' % GIO, 'luc': self.so['luc'], 'so': self.so['so'], 'giu': self.so['giu'], 'da_gui': gan,
                    'cho_nhan': sum(1 for x in gan if x['tt'] == 'cho-nhan')}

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
                gat.ghi_de(p, moi, ma_hoa='utf-8')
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
                self.doc_bien_nhan()
                if self.xong_rut():
                    day()
                self.don()
            except Exception as e:
                ghi('Gửi lên máy chủ gặp lỗi: %s' % str(e)[:200])
            time.sleep(60)
