# -*- coding: utf-8 -*-
"""Google Drive của người dùng về máy chủ: người dùng tự đăng nhập Google trên máy mình, Bàn Việc kéo Drive về thư mục làm việc, Syncthing đưa về máy chủ.

Vì sao. Tài liệu công ty nằm trên Drive của người sắp nghỉ (A); A chia sẻ lại cho B, C. B bấm Nối Google Drive trên Bàn Việc của mình là
các mục A chia sẻ thành file thật trong <thư mục làm việc>\\Google-Drive, về máy chủ như mọi file khác. Docs thành .docx, Sheets thành .xlsx, Slides thành .pptx.

Chỉ lấy đúng phần được giao lại. Máy chủ quyết lấy gì (cau-hinh.json, khoá drive_chu: email tài khoản được lấy, hay @tên-miền): chỉ mục trong
Được chia sẻ với tôi mà chủ sở hữu (rclone đọc từ Drive) đúng tài khoản đó mới được kéo, cả thư mục và mọi thứ bên trong; mục của người khác
chia sẻ cho B (bạn bè, công ty khác) thì bỏ qua và kể tên. Chưa chọn tài khoản nào thì không lấy gì. Drive của tôi (của chính B) không lấy,
trừ khi người điều hành bật cho bàn đó (khoá drive_cua_toi).

Quyền. Đăng nhập chỉ đọc (drive.readonly), người dùng tự làm trong trình duyệt trên máy mình. Mã truy cập do rclone cất trong
%LOCALAPPDATA%\\BanViec\\rclone.conf, ngoài thư mục làm việc: không đồng bộ đi đâu, Bàn Việc không đọc file đó. Ngắt là xoá lần đăng nhập
khỏi máy này; file đã kéo về vẫn giữ.

Mục người khác chia sẻ: nhiều bàn cùng được chia sẻ một mục (người nghỉ việc share cho cả B và C) thì chỉ một bàn kéo về, khỏi trùng trên máy chủ.
Bàn Việc gửi máy chủ danh sách mã Drive của các mục trong Được chia sẻ với tôi, và mã mọi thư mục trong Drive của tôi (đồng nghiệp được chia sẻ
chính thư mục đó thì khỏi kéo, xem bản của người sở hữu); máy chủ chia: mã nào bàn nào báo trước thì bàn đó giữ, bàn giữ mà bảy ngày
không báo lại thì giao bàn khác. Bàn Việc chỉ kéo mục mình giữ, và kể ra mục nào bàn nào đã giữ.

Chỉ kéo một chiều và không bao giờ xoá: file bị xoá trên Drive vẫn còn trong thư mục làm việc; file bị sửa thì máy chủ giữ bản cũ như mọi file.
Mỗi mười lăm phút kéo lại (rclone chỉ tải file mới hay vừa sửa). File lớn hơn 1 GB không kéo, chỉ kể tên để chép tay. Đo trước khi kéo:
không đủ chỗ (phải chừa 5 GB) thì báo chứ không kéo nửa chừng làm đầy ổ. Mỗi mục được chia sẻ nằm trong thư mục riêng do máy chủ đặt tên, hai mục trùng tên không đè nhau.
rclone lấy ở chỗ cài sẵn, hay bản máy chủ đặt trong Chung\\Claude\\cong-cu (đúng mã băm trong rclone.json mới dùng).

Chỉ bàn được bật (bản 58). Nhân sự làm thẳng trên Drive công ty, máy chủ tự kéo, nên lối này chỉ còn cho việc bàn giao tài liệu người nghỉ việc.
Máy chủ ghi _hop-thu\\drive-ban-giao.json {"duoc": true/false}; chưa có hay false thì khối Google Drive ẩn, không nối, không kéo, kể cả máy
đã nối từ trước (lần đăng nhập để nguyên, không dùng). Máy chủ cũng trả lời rỗng cho phiếu của bàn chưa được bật.
"""
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import threading
import time

REMOTE = 'banviec-drive'
THU_MUC = 'Google-Drive'
NGUON = (('Cua-toi', []), ('Duoc-chia-se', ['--drive-shared-with-me']))
NHIP, HAN_NOI, HAN_KEO = 900, 300, 3 * 3600
XUAT, TOI_DA = 'docx,xlsx,pptx,svg', '1G'      # Docs, Sheets, Slides, Drawings thành file thật; file lớn hơn TOI_DA không kéo, chỉ kể tên
CON_TRONG = 5 * 2 ** 30
_LINK = re.compile(r'https?://127\.0\.0\.1:\d+/auth\?state=[\w-]+')
HOP_THU, XIN_CHUNG, TRA_CHUNG = '_hop-thu', 'drive-chung', 'drive-chung-tra'
QUYEN = 'drive-ban-giao.json'          # máy chủ ghi: {"duoc": true} thì bàn này được dùng Google Drive (bàn giao tài liệu người nghỉ việc)
CHUA_BAT = 'Người điều hành chưa bật Google Drive cho bàn này. Tài liệu công ty trên Drive máy chủ tự lấy, không cần nối gì ở đây.'
_ID = re.compile(r'^[\w-]{10,120}$')
_LINK_DRIVE = (re.compile(r'/folders/([A-Za-z0-9_\-]{10,100})'), re.compile(r'/d/(?!e/)([A-Za-z0-9_\-]{10,100})'), re.compile(r'[?&]id=([A-Za-z0-9_\-]{10,100})'))


def ma_link(url):
    """Mã Drive trong link thư mục hay file (drive.google.com/drive/folders/<mã>, .../d/<mã>, ...?id=<mã>), hoặc None."""
    for r in _LINK_DRIVE:
        m = r.search(str(url or ''))
        if m:
            return m.group(1)
    return None
_MA = re.compile(r'^\d{8}-\d{6}-[0-9a-f]{4}$')
_KHONG_CUA_SO = 0x08000000 if os.name == 'nt' else 0
_NHAT_KY = re.compile(r'^\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2} ')      # dòng nhật ký rclone in lẫn vào: bỏ khi đọc kết quả


def _gb(n):
    return '%.1f GB' % (n / 2 ** 30)


def _da_co(d):
    """Số byte đã nằm trong một thư mục (đã kéo về các lượt trước)."""
    tong = 0
    for goc, _ds, fs in os.walk(d):
        for f in fs:
            try:
                tong += os.path.getsize(os.path.join(goc, f))
            except OSError:
                pass
    return tong


def _goc():
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), '.ban-viec'), 'BanViec')


def _bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def _ten(ten):
    """Tên thư mục trên Drive thành tên dùng được trên Windows."""
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', ten).strip(' .')
    return t[:120] or 'khong-ten'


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
        self.tt = {'noi': False, 'luc': 0, 'loi': '', 'so': 0, 'dang': '', 'ban_khac': [], 'lon': [], 'chia_ids': [], 'chia_luc': 0,
                   'chu_duoc': None, 'bo_qua': [], 'cua_toi': False, 'chu_cty': [], 'chon_chu': [], 'nguoi_chia': [], 'chon_link': [], 'sach': [], 'xong': False}
        self.cho_tra = 120                         # giây chờ máy chủ trả lời phiếu vừa gửi (khỏi chờ lượt sau mười lăm phút)
        self._lai = False
        self.day = None                            # day(): bảo Syncthing đưa phiếu đi ngay
        self.link = ''
        self.khoa = threading.Lock()
        try:
            with open(self.tep_tt, encoding='utf-8') as f:
                j = json.load(f)
            if isinstance(j, dict):
                self.tt.update({k: j[k] for k in ('noi', 'luc', 'loi', 'so', 'ban_khac', 'lon', 'chia_ids', 'chia_luc', 'chu_duoc', 'bo_qua', 'cua_toi', 'chu_cty', 'chon_chu', 'nguoi_chia', 'chon_link', 'sach', 'xong') if k in j})
        except (OSError, ValueError):
            pass

    @property
    def chung(self):
        return (self._chung() if callable(self._chung) else self._chung) or ''

    def _luu(self):
        try:
            os.makedirs(_goc(), exist_ok=True)
            with open(self.tep_tt + '.tam', 'w', encoding='utf-8') as f:
                json.dump({k: self.tt[k] for k in ('noi', 'luc', 'loi', 'so', 'ban_khac', 'lon', 'chia_ids', 'chia_luc', 'chu_duoc', 'bo_qua', 'cua_toi', 'chu_cty', 'chon_chu', 'nguoi_chia', 'chon_link', 'sach', 'xong')}, f, ensure_ascii=False)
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

    def duoc(self):
        """Người điều hành đã bật Google Drive cho bàn này chưa (máy chủ ghi vào hộp thư). Chưa có câu trả lời thì coi như chưa."""
        try:
            with open(os.path.join(self.thu_muc, HOP_THU, QUYEN), encoding='utf-8-sig') as f:
                j = json.load(f)
        except (OSError, ValueError):
            return False
        return isinstance(j, dict) and j.get('duoc') is True

    def xem(self):
        if not self.duoc():
            return {'duoc': False}
        rc = bool(tim_rclone(self.chung))
        with self.khoa:
            return dict({k: v for k, v in self.tt.items() if k not in ('chia_ids', 'chia_luc', 'sach')}, rclone=rc, link=self.link if self.tt['dang'] == 'noi' else '', thu_muc=THU_MUC,
                        duoc=True)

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
                if self._lai and self.tt['noi']:      # người dùng vừa chọn lấy thêm tài khoản trong lúc đang lấy: lấy lại ngay một lượt
                    self._lai = False
                    try:
                        self.keo()
                    except ValueError:
                        pass
        threading.Thread(target=chay, daemon=True).start()

    def _ra(self, lenh, het_gio):
        """Chạy rclone, lấy chữ nó in ra (bỏ dòng nhật ký). Trả về (mã thoát, chữ)."""
        ra = []
        ma = self.chay(lenh, het_gio, lambda d: ra.append(d) if not _NHAT_KY.match(d) else None)
        return ma, '\n'.join(ra)

    def noi(self):
        """Mở trang đăng nhập Google trong trình duyệt của máy này; người dùng đăng nhập xong thì lấy Drive về ngay."""
        if not self.duoc():
            raise ValueError(CHUA_BAT)
        rc = tim_rclone(self.chung)
        if not rc:
            raise ValueError('Máy này chưa có công cụ lấy Drive. Chờ máy chủ đặt sẵn (vài phút) rồi bấm lại, hay báo người điều hành.')

        def lam():
            self.link = ''
            os.makedirs(_goc(), exist_ok=True)
            self.chay([rc, 'config', 'delete', REMOTE, '--config', self.conf], 60)     # lần nối trước hỏng dở: bỏ đi, nối lại từ đầu
            ma = self.chay([rc, 'config', 'create', REMOTE, 'drive', 'scope=drive.readonly', '--config', self.conf], HAN_NOI,
                           lambda d: setattr(self, 'link', (_LINK.search(d).group(0) if _LINK.search(d) else self.link)))
            with self.khoa:
                self.tt.update(noi=ma == 0, loi='' if ma == 0 else 'Chưa đăng nhập được Google (hết giờ hay bị từ chối). Bấm Nối Google Drive để thử lại.')
            if ma == 0:
                self._keo(rc)
        self._nen('noi', lam)

    def chon(self, chu, lay=True):
        """Người dùng chọn lấy (hay thôi lấy) các mục do một tài khoản chia sẻ: tài khoản của người giao lại tài liệu (người nghỉ việc).
        Không cần biết trước email: Bàn Việc kể ra mọi tài khoản đã chia sẻ cho bàn này, người dùng bấm Lấy cạnh đúng người. Thôi lấy thì
        không kéo thêm; bản đã về máy chủ vẫn giữ."""
        if not self.duoc():
            raise ValueError(CHUA_BAT)
        chu = str(chu or '').strip().lower()[:200]
        if '@' not in chu or chu.startswith('@'):
            raise ValueError('Không rõ tài khoản nào.')
        with self.khoa:
            ds = [x for x in self.tt.get('chon_chu') or [] if x != chu] + ([chu] if lay else [])
            self.tt.update(chon_chu=ds[:20], chia_ids=[])      # gửi phiếu mới ngay
            self._luu()
            dang = self.tt['dang']
        if dang:
            self._lai = True
        elif self.tt['noi']:
            self.keo()

    def chon_link(self, url, lay=True):
        """Lấy đúng một thư mục (hay file) theo link người giao lại tài liệu đã gửi: chỉ mục mang mã đó và mọi thứ bên trong được kéo,
        không lấy gì khác trong Drive, kể cả mục khác cùng người đó chia sẻ. Thôi lấy thì không kéo thêm; bản đã về máy chủ vẫn giữ."""
        if not self.duoc():
            raise ValueError(CHUA_BAT)
        ma = ma_link(url) if lay else (str(url or '') if _ID.match(str(url or '')) else ma_link(url))
        if not ma:
            raise ValueError('Đây không phải link thư mục hay file Google Drive. Mở thư mục trên Drive, bấm Chia sẻ rồi Sao chép đường liên kết, và dán lại.')
        with self.khoa:
            ds = [x for x in self.tt.get('chon_link') or [] if x != ma] + ([ma] if lay else [])
            self.tt.update(chon_link=ds[:20], chia_ids=[])      # gửi phiếu mới ngay
            self._luu()
            dang = self.tt['dang']
        if dang:
            self._lai = True
        elif self.tt['noi']:
            self.keo()
        return ma

    def keo(self):
        if not self.duoc():
            raise ValueError(CHUA_BAT)
        rc = tim_rclone(self.chung)
        if not rc or not self.tt['noi']:
            raise ValueError('Chưa nối Google Drive.')
        self._nen('keo', lambda: self._keo(rc))

    def _du_cho(self, lenh_do, dich):
        """Đo trước một nguồn: còn đủ chỗ trên ổ thì None, không thì câu báo. Đo không được thì cứ kéo (rclone tự dừng khi ổ đầy)."""
        ma, chu = self._ra(lenh_do + ['--json', '--max-size', TOI_DA, '--config', self.conf], 1800)
        m = re.search(r'"bytes"\s*:\s*(\d+)', chu)
        if ma != 0 or not m:
            return None
        can, trong = int(m.group(1)) - _da_co(dich), shutil.disk_usage(self.thu_muc).free
        if can > trong - CON_TRONG:
            return 'Cần thêm khoảng %s mà ổ máy này chỉ còn %s (phải chừa 5 GB). Dọn bớt ổ, hay báo người điều hành.' % (_gb(can), _gb(trong))
        return None

    def _lon(self, lenh_liet_ke):
        """Tên các file lớn hơn TOI_DA không kéo về, để người dùng biết mà chép tay."""
        ma, chu = self._ra(lenh_liet_ke + ['-R', '--files-only', '--min-size', TOI_DA, '--config', self.conf], 1800)
        return [d.strip() for d in chu.splitlines() if d.strip()][:50] if ma == 0 else []

    def _keo(self, rc):
        with self.khoa:
            self.tt['dang'] = 'keo'
        if not self.duoc():                     # người điều hành vừa tắt: không kéo gì nữa
            raise ValueError(CHUA_BAT)
        if shutil.disk_usage(self.thu_muc).free < CON_TRONG:
            raise ValueError('Ổ đĩa máy này còn dưới 5 GB nên chưa lấy Drive về. Dọn bớt ổ rồi bấm Lấy về ngay.')
        goc, loi, lon = os.path.join(self.thu_muc, THU_MUC), [], []
        # --inplace: ghi thẳng vào file đích, không qua file tạm .partial (Syncthing sẽ đồng bộ rồi xoá file tạm, máy chủ tưởng là file bị xoá)
        xuat = ['--drive-export-formats', XUAT, '--drive-skip-shortcuts', '--max-size', TOI_DA, '--transfers', '4', '--inplace', '--config', self.conf]
        # Lấy gì là máy chủ quyết (câu trả lời mới nhất): chỉ mục do tài khoản người điều hành chọn chia sẻ; Drive của tôi chỉ khi được bật cho bàn này
        tra = self._tra_moi(os.path.join(self.thu_muc, HOP_THU))
        cua_toi = []
        if tra.get('cua_toi') is True:
            dich_ct = os.path.join(goc, NGUON[0][0])
            het_cho = self._du_cho([rc, 'size', REMOTE + ':'], dich_ct)
            if het_cho:
                loi.append('Drive của tôi: ' + het_cho)
            elif self.chay([rc, 'copy', REMOTE + ':', dich_ct] + xuat, HAN_KEO) != 0:
                loi.append('Drive của tôi chưa lấy trọn; lượt sau lấy tiếp.')
            lon += ['Drive của tôi/' + x for x in self._lon([rc, 'lsf', REMOTE + ':'])]
            # mọi thư mục trong Drive của tôi, kèm mã: báo máy chủ để đồng nghiệp được chia sẻ chính thư mục đó khỏi kéo thêm một bản
            ma, chu = self._ra([rc, 'lsjson', REMOTE + ':', '-R', '--dirs-only', '--drive-skip-shortcuts', '--config', self.conf], 1800)
            try:
                cua_toi = [{'id': str(x['ID']), 'duong': str(x['Path'])[:1000]} for x in json.loads(chu or '[]')
                           if isinstance(x, dict) and _ID.match(str(x.get('ID', ''))) and x.get('Path')][:20000] if ma == 0 else []
            except ValueError:
                cua_toi = []
        # -M: kèm chủ sở hữu của từng mục (email), để máy chủ chỉ cho lấy mục của đúng tài khoản được giao lại
        ma, chu = self._ra([rc, 'lsjson', REMOTE + ':', '--drive-shared-with-me', '--max-depth', '1', '-M', '--drive-metadata-owner', 'read', '--config', self.conf], 600)
        try:
            ds = [{'id': str(x['ID']), 'ten': str(x['Name'])[:200], 'muc': bool(x.get('IsDir')),
                   'chu': str((x.get('Metadata') or {}).get('owner') or '').strip().lower()[:200]} for x in json.loads(chu or '[]')
                  if isinstance(x, dict) and _ID.match(str(x.get('ID', '')))] if ma == 0 else None
        except ValueError:
            ds = None
        if ds is not None:              # thư mục chọn theo link mà không nằm trong Được chia sẻ với tôi (mở bằng link, chưa được thêm): hỏi Drive nó là thư mục hay file
            co = {x['id'] for x in ds}
            for ma_l in [m for m in self.tt.get('chon_link') or [] if m not in co][:20]:
                la_tm = self._ra([rc, 'lsjson', REMOTE + ':', '--drive-root-folder-id', ma_l, '--max-depth', '1', '--files-only', '--config', self.conf], 300)[0] == 0
                ds.append({'id': ma_l, 'ten': ('Thư mục theo link' if la_tm else 'File theo link') + ' ' + ma_l[-6:], 'muc': la_tm, 'chu': ''})
        if ds is not None:              # ai đã chia sẻ gì cho bàn này: để người dùng chọn đúng người giao lại tài liệu
            nhom = {}
            for x in ds:
                nhom.setdefault(x['chu'], []).append(x['ten'])
            with self.khoa:
                self.tt['nguoi_chia'] = [{'chu': c, 'so': len(t), 'ten': t[:3]} for c, t in sorted(nhom.items(), key=lambda a: (-len(a[1]), a[0]))][:30]
        if ds is None:
            loi.append('Chưa đọc được danh sách Được chia sẻ với tôi; lượt sau thử lại.')
            if cua_toi:
                self._chia([], cua_toi)
        else:                                     # "Được chia sẻ với tôi": mỗi mục chỉ một bàn kéo về, máy chủ chia (docs/GIAO-THUC.md mục 17)
            cua_ban, khac, ten_tm = self._chia(ds, cua_toi)
            sach = []                             # mục kéo trọn ở lượt này: báo máy chủ ở phiếu sau, đủ hết thì máy chủ chốt, thôi lấy từ Drive
            for x in ds:
                if x['id'] not in cua_ban:
                    continue
                dich = os.path.join(goc, NGUON[1][0], _ten(ten_tm.get(x['id']) or '%s (%s)' % (x['ten'], x['id'][-6:])))   # mỗi mục một thư mục riêng: hai mục trùng tên không đè nhau
                nguon = [REMOTE + ':', '--drive-root-folder-id', x['id']] if x['muc'] else None
                het_cho = self._du_cho([rc, 'size'] + nguon, dich) if nguon else None
                if het_cho:
                    loi.append('%s: %s' % (x['ten'], het_cho))
                    continue
                if x['muc']:
                    ma = self.chay([rc, 'copy', REMOTE + ':', dich, '--drive-root-folder-id', x['id']] + xuat, HAN_KEO)
                    lon += [x['ten'] + '/' + f for f in self._lon([rc, 'lsf', REMOTE + ':', '--drive-root-folder-id', x['id']])]
                else:
                    os.makedirs(dich, exist_ok=True)
                    ma = self.chay([rc, 'backend', 'copyid', REMOTE + ':', x['id'], dich + os.sep] + xuat, HAN_KEO)
                if ma != 0:
                    loi.append('%s chưa lấy trọn; lượt sau lấy tiếp.' % x['ten'])
                else:
                    sach.append(x['id'])
            tra = self._tra_moi(os.path.join(self.thu_muc, HOP_THU))
            with self.khoa:
                self.tt['ban_khac'] = khac
                self.tt['chu_duoc'] = [str(x)[:200] for x in tra.get('chu_duoc') or [] if isinstance(x, str)][:20] if 'chu_duoc' in tra else None
                self.tt['bo_qua'] = [{'ten': str(x.get('ten', ''))[:200], 'chu': str(x.get('chu', ''))[:200]} for x in tra.get('bo_qua') or [] if isinstance(x, dict)][:50]
                self.tt['cua_toi'] = tra.get('cua_toi') is True
                self.tt['chu_cty'] = [str(x)[:200] for x in tra.get('chu_cty') or [] if isinstance(x, str)][:20]
                self.tt['xong'] = tra.get('xong') is True
                self.tt['theo_link'] = tra.get('theo_link') is True
                if not loi and sach:
                    self.tt['sach'] = sorted(sach)
        so = sum(len(fs) for _, _, fs in os.walk(goc))
        with self.khoa:
            self.tt.update(luc=time.time(), so=so, lon=lon[:50], loi=' '.join(loi)[:600])

    def _chia(self, ds, cua_toi=(), now=None):
        """Hỏi máy chủ mục chia sẻ nào bàn này giữ. Gửi phiếu khi danh sách đổi hay đã quá một ngày; dùng câu trả lời mới nhất đã có.
        Trả về (mã các mục bàn này kéo, [{ten, ban}] các mục bàn khác đã giữ, {mã: tên thư mục máy chủ đặt}). Chưa có câu trả lời cho mục nào thì lượt sau mới kéo."""
        now = time.time() if now is None else now
        hop = os.path.join(self.thu_muc, HOP_THU)
        chon = sorted(self.tt.get('chon_chu') or [])
        sach = sorted(self.tt.get('sach') or [])
        link = sorted(self.tt.get('chon_link') or [])
        ids = [hashlib.sha256(json.dumps([sorted((x['id'], x.get('chu', '')) for x in ds), sorted((x['id'], x['duong']) for x in cua_toi), chon, sach, link]).encode('utf-8')).hexdigest()]
        tra = self._tra_moi(hop)
        if (ds or cua_toi) and (self.tt.get('chia_ids') != ids or now - self.tt.get('chia_luc', 0) > 86400):
            ma = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))
            d = os.path.join(hop, XIN_CHUNG)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, ma + '.json.tam'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump({'v': 1, 'ma': ma, 'ds': ds[:2000], 'cua_toi': list(cua_toi)[:20000], 'chon_chu': chon, 'sach': sach[:2000], 'chon_link': link, 'luc': int(now)}, f, ensure_ascii=False)
            os.replace(os.path.join(d, ma + '.json.tam'), os.path.join(d, ma + '.json'))
            self.tt.update(chia_ids=ids, chia_luc=now)
            self._luu()
            if callable(self.day):
                self.day()
            het = time.time() + self.cho_tra          # chờ câu trả lời của chính phiếu này (thường vài chục giây) rồi lấy luôn
            while time.time() < het:
                time.sleep(3)
                t = self._tra_moi(hop)
                if t.get('ma') == ma:
                    tra = t
                    break
        cua = set(x for x in tra.get('cua_ban', []) if isinstance(x, str))
        khac = [{'ten': str(x.get('ten', ''))[:200], 'ban': str(x.get('ban', ''))[:60]} for x in tra.get('ban_khac', []) if isinstance(x, dict)][:200]
        tm = {str(k): str(v) for k, v in (tra.get('thu_muc') or {}).items()} if isinstance(tra.get('thu_muc'), dict) else {}
        self._don(hop, now)
        return cua, khac, tm

    @staticmethod
    def _tra_moi(hop):
        d = os.path.join(hop, TRA_CHUNG)
        try:
            ten = sorted(f for f in os.listdir(d) if f.endswith('.json') and _MA.match(f[:-5]))
        except OSError:
            return {}
        for f in reversed(ten):
            try:
                with open(os.path.join(d, f), encoding='utf-8-sig') as fh:
                    j = json.load(fh)
                if isinstance(j, dict):
                    return j
            except (OSError, ValueError):
                continue
        return {}

    @staticmethod
    def _don(hop, now):
        """Giữ câu trả lời mới nhất; phiếu và câu trả lời cũ hơn hai ngày thì dọn."""
        for con in (XIN_CHUNG, TRA_CHUNG):
            d = os.path.join(hop, con)
            try:
                ten = sorted(f for f in os.listdir(d) if f.endswith('.json') and _MA.match(f[:-5]))
            except OSError:
                continue
            for f in ten[:-1]:
                try:
                    if now - time.mktime(time.strptime(f[:15], '%Y%m%d-%H%M%S')) > 2 * 86400:
                        os.remove(os.path.join(d, f))
                except (OSError, ValueError):
                    continue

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
                if self.tt['noi'] and not self.tt['dang'] and time.time() - self.tt['luc'] > NHIP and self.duoc():
                    self.keo()
            except Exception:
                pass
