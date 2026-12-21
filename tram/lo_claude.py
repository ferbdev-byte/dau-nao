# -*- coding: utf-8 -*-
"""Bàn Việc tự lo Claude Code (spec 025, PR B23-1): tìm bản dùng được, tự tải và cài bản gốc của Anthropic khi máy chưa có,
kiểm đăng nhập bằng lệnh trạng thái chính thức, quyết định màn chờ cài / màn "Đăng nhập Claude" / thanh nhắc.

Mọi chỗ đụng máy đi qua một đối tượng "máy" (MayClaudeWindows trên Windows; kiểm thử truyền máy giả), nên mô-đun nạp được trên mọi nền:
ctypes chỉ dùng bên trong lớp máy (qua lo_drive.TayCam). Chỉ tải từ địa chỉ hằng GOC_TAI, kiểm cỡ, SHA-256 theo manifest của đúng bản
và chữ ký "Anthropic, PBC" rồi mới cho tệp chạy lệnh cài của chính nó. Lệnh tới claude chỉ có `--version` và `auth status --json`
(cộng `auth login` trong cửa sổ riêng khi người dùng bấm nút); không đọc tệp phiên nào của Claude. Kết quả lệnh không vào nhật ký.
Tiến độ riêng ở %LOCALAPPDATA%\\BanViec\\lo-claude.json (không email, không đường dẫn); tệp tải tạm ở %LOCALAPPDATA%\\BanViec\\tam-claude\\.
"""
import datetime
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

import ghi_an_toan as gat
import gop_y
import lo_drive

GOC_TAI = 'https://downloads.claude.ai/claude-code-releases'     # viết cứng: không nhận địa chỉ từ trang, hộp thư hay cấu hình
DOI_CHUNG = 'dl.google.com'                                       # địa chỉ đối chứng: chỉ bắt tay TLS để biết mạng hay bị chặn
TOI_THIEU = (2, 1, 318)
NEN = ('win32-x64', 'win32-arm64')
BUILD_TOI_THIEU = 17763
CHO_TRONG = 1536 * 1024 * 1024
TRAN_BAN, TRAN_MANIFEST, TRAN_EXE = 64, 64 * 1024, 600 * 1024 * 1024
HAN_BAN, HAN_EXE, HAN_CAI, HAN_KIEM = 30, 900, 300, 20
TRAN_LUOT = 1200                  # trần một lượt cài (mọi cách)
CHO_SOT = 300                     # chờ lệnh cài còn sót của lần trước
KIEM = 600                        # kiểm định kỳ
KHONG_RO_LAI, KHONG_RO_SO = 60, 3
DN_NHIP, DN_HAN = 4, 900          # chờ đăng nhập: kiểm 4 giây/lần, tối đa 15 phút
NHAN_LAI = 600                    # chống gửi lại "Nhắn người điều hành"
NGHI = 1800                       # Q4: tác nhân nghỉ 30 phút sau 2 lượt lỗi liên tiếp
GIU_CHAN = 600                    # C8: đang chặn mà kiểm không rõ thì giữ chặn tối đa 10 phút
DA_CAI_HIEN = 600                 # C14: câu "đã cài" hiện 10 phút
NHIP_NEN = (1800, 7200, 21600)
TRAN_NEN = 4
LENH = ('thu-lai', 'dang-nhap', 'nhan-dieu-hanh')
CACH = ('none', 'claude.ai', 'oauth_token', 'api_key', 'api_key_helper', 'third_party')
BUOC = ('tim', 'kiem-may', 'tai', 'kiem-tep', 'cai', 'kiem-sau-cai', 'kiem-dang-nhap', 'dang-dang-nhap', 'san-sang', 'chua-dang-nhap',
        'chua-kiem-duoc', 'tro-ly-nghi', 'loi-cai', 'khong-ho-tro')
BUOC_CAI = ('kiem-may', 'tai', 'kiem-tep', 'cai', 'kiem-sau-cai')
LOI = ('mat-mang', 'bi-chan', 'mang-cham', 'sai-tep', 'o-day', 'cai-hong')

CAU = {
    'dang-tim': 'Đang kiểm Claude Code trên máy này…',
    'dang-tai': 'Đang tải Claude Code: {phan_tram}%',
    'dang-kiem-tep': 'Đang kiểm tệp Claude Code tải về…',
    'dang-cai': 'Đang cài Claude Code…',
    'man-cho-cai': 'Bàn Việc đang cài Claude Code cho bạn. Cài xong sẽ tới bước Đăng nhập Claude.',
    'dang-cai-nen': 'Bàn Việc đang cài Claude Code trong nền. Bạn cứ làm việc như thường.',
    'da-cai': 'Đã cài Claude Code {ban}.',
    'mat-mang': 'Chưa cài được Claude Code vì máy không vào được mạng. Kiểm mạng rồi bấm Thử lại.',
    'bi-chan': 'Mạng của máy đang chặn trang tải Claude Code. Bấm Thử lại; vẫn vậy thì báo người điều hành.',
    'mang-cham': 'Mạng chậm nên chưa tải xong Claude Code. Bàn Việc sẽ tự thử lại sau; muốn thử ngay thì bấm Thử lại.',
    'sai-tep': 'Tệp Claude Code tải về không đúng bản gốc của Anthropic. Bấm Thử lại; vẫn vậy thì báo người điều hành.',
    'o-day': 'Ổ đĩa không đủ chỗ để cài Claude Code (cần khoảng 1,5 GB trống). Dọn bớt rồi bấm Thử lại.',
    'cai-hong': 'Cài Claude Code chưa xong. Bấm Thử lại; vẫn vậy thì báo người điều hành.',
    'khong-ho-tro': 'Máy này không chạy được Claude Code. Báo người điều hành.',
    'thay-ban-npm': 'Bản Claude Code cũ trên máy đã được thay bằng bản mới của Anthropic.',
    'man-chan': 'Công ty đã cấp cho bạn một tài khoản Claude. Đăng nhập để trợ lý làm việc cho bạn.',
    'cau-dan-dang-nhap': 'Một cửa sổ đen của Claude sẽ mở cùng trình duyệt. Bạn đăng nhập trong trình duyệt. Nếu trình duyệt hiện một mã, '
                         'chép mã đó dán vào cửa sổ đen rồi bấm Enter.',
    'chua-thay-dang-nhap': 'Chưa thấy đăng nhập Claude. Bấm Đăng nhập Claude để thử lại.',
    'chua-dang-nhap': 'Claude chưa đăng nhập hoặc đã hết hạn: trợ lý tạm nghỉ. Bấm Đăng nhập Claude để bật lại.',
    'chua-cap': 'Chưa có tài khoản Claude? Bấm Nhắn người điều hành.',
    'chua-kiem-duoc': 'Chưa kiểm được Claude trên máy này. Bàn Việc sẽ thử lại sau ít phút.',
    'tro-ly-chua-lam-duoc': 'Trợ lý chưa làm việc được. Bấm Đăng nhập Claude để đăng nhập lại; vẫn vậy thì báo người điều hành.',
    'tro-ly-khong-vao-ca': 'Trợ lý chưa vào ca được: {ly_do}. Việc khác của Bàn Việc vẫn chạy.',
    'da-nhan-dieu-hanh': 'Đã nhắn người điều hành.',
    'dang-cai-roi': 'Đang cài, chờ chút.',
    'dang-mo-dang-nhap': 'Cửa sổ đăng nhập Claude đang mở.',
    'chua-co-claude': 'Máy chưa có Claude Code. Chờ Bàn Việc cài xong rồi đăng nhập.',
    'can-dang-nhap': 'Đăng nhập Claude trước đã.',
}
ND_NHAN = 'Bàn này chưa có tài khoản Claude để đăng nhập.'
_BAN = re.compile(r'^\d+\.\d+\.\d+$')
_BAM = re.compile(r'^[0-9a-f]{64}$')
_PROXY = re.compile(r'^(http://)?[A-Za-z0-9.-]{1,200}:\d{1,5}$')


class LoiMang(Exception):
    """Tải hỏng. loai: 'ket-noi' (không nối được), 'cham' (nối rồi mà hết giờ, đứt), 'la' (lỗi HTTP, chuyển hướng không an toàn, quá cỡ, trả lạ)."""

    def __init__(self, loai):
        super().__init__(loai)
        self.loai = loai


class LoiTep(Exception):
    """Tệp tải về không khớp cỡ, SHA-256 hay chữ ký."""


class QuaTran(Exception):
    """Lượt cài chạm trần 20 phút."""


# ---------------------------------------------------------------- hàm thuần

def loc_email(e):
    """Email theo luật contract may-nay-claude mục 1, sai thì ''."""
    if not isinstance(e, str) or not 3 <= len(e) <= 120 or e.count('@') != 1:
        return ''
    a, b = e.split('@')
    if not 1 <= len(a) <= 64 or any(not 33 <= ord(c) <= 126 or c in '<>"\'\\' for c in a):
        return ''
    if not 1 <= len(b) <= 100 or not re.fullmatch(r'[A-Za-z0-9.-]+', b) or '.' not in b:
        return ''
    return e


def loc_proxy(p):
    """Chỉ dạng http://máy:cổng hay máy:cổng; khác thì '' (không cho tham số lạ chen vào lệnh curl)."""
    return p if isinstance(p, str) and _PROXY.match(p) else ''


def tham_so_curl(curl, url, dich, toi_da, het_gio, proxy, lan):
    a = [curl, '--proto', '=https', '--proto-redir', '=https', '--fail', '--location', '--max-redirs', '5', '--max-filesize', str(int(toi_da)),
         '--max-time', str(int(het_gio)), '--silent', '--show-error', '--output', dich]
    if lan:
        a.append('--ssl-revoke-best-effort')            # mạng công ty chặn máy chủ thu hồi chứng thư (như trình cài chính thức)
    p = loc_proxy(proxy)
    if p:
        a += ['--proxy', p]
    return a + [url]


def _so_ban(s):
    return tuple(int(x) for x in s.split('.'))


def _da_qua(v, now):
    """loginExpiresAt đã qua theo đồng hồ máy. Không đọc được thì coi như chưa qua."""
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        t = v / 1000 if v > 1e11 else v
    elif isinstance(v, str):
        try:
            d = datetime.datetime.fromisoformat(v.strip().replace('Z', '+00:00'))
        except ValueError:
            return False
        if d.tzinfo is None:
            d = d.replace(tzinfo=datetime.timezone.utc)
        t = d.timestamp()
    else:
        return False
    return t < now


def ket_qua_auth(rc, out, now):
    """Bảng FR-010: kết quả của `auth status --json`. Chỉ giữ bốn trường; email đã lọc. ghi_dau: được ghi dấu da_dang_nhap (C11)."""
    r = {'dang_nhap': 'khong-ro', 'cach': '', 'email': '', 'ghi_dau': False}
    if rc not in (0, 1):
        return r
    j = None
    if isinstance(out, str) and len(out.encode('utf-8', 'replace')) <= 16384:
        try:
            j = json.loads(out)
        except ValueError:
            j = None
    if not isinstance(j, dict):
        j = None
    if j is not None:
        m = j.get('authMethod')
        r['cach'] = m if m in CACH else 'khong-ro'
        r['email'] = loc_email(j.get('email'))
    if rc == 1:
        r['dang_nhap'] = 'khong'
        return r
    if j is None:
        r.update(dang_nhap='co', ghi_dau=True)
        return r
    li = j.get('loggedIn')
    if li is False:
        return r
    het = _da_qua(j.get('loginExpiresAt'), now)
    r['dang_nhap'] = 'khong' if het else 'co'
    r['ghi_dau'] = li is True or not het
    return r


def quyet_chan(da_cap, co, dang_nhap, da_dang_nhap, cai_dau):
    """data-model mục 6: '' / 'cho-cai' / 'dang-nhap'."""
    if da_cap and not da_dang_nhap and cai_dau:
        return 'cho-cai'
    if da_cap and co and dang_nhap == 'khong' and not da_dang_nhap:
        return 'dang-nhap'
    return ''


def _trong():
    return {'v': 2, 'da_dang_nhap': False, 'luc_dang_nhap': 0, 'cai_dau_xong': False, 'luc_cai': 0, 'ban_cai': '', 'xac_minh': '',
            'nen': {'ngay': '', 'so_luot': 0, 'lan_sau': 0}}


# ---------------------------------------------------------------- máy Windows thật

class MayClaudeWindows:
    _AN = 0x08000000                     # CREATE_NO_WINDOW
    CREATE_NEW_CONSOLE = 0x00000010      # cửa sổ đăng nhập riêng, nhìn thấy được, không nối ống

    def tai(self, url, dich, het_gio, toi_da, tien=None):
        if not str(url).startswith('https://'):
            raise LoiMang('la')
        han = time.monotonic() + het_gio
        mo = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()), lo_drive.ChiHttps())
        try:
            with mo.open(urllib.request.Request(url, headers={'User-Agent': 'BanViec'}), timeout=min(60, het_gio)) as r, open(dich, 'wb') as f:
                if not str(r.geturl()).startswith('https://'):
                    raise LoiMang('la')
                n = 0
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    n += len(b)
                    if n > toi_da:
                        raise LoiMang('la')
                    if time.monotonic() > han:
                        raise LoiMang('cham')
                    f.write(b)
                    if tien:
                        tien(n)
        except (LoiMang, QuaTran):
            raise
        except (lo_drive.LoiTai, urllib.error.HTTPError, ssl.SSLError, ValueError):
            raise LoiMang('la')
        except urllib.error.URLError as e:
            raise LoiMang('cham' if isinstance(e.reason, (socket.timeout, TimeoutError)) else 'la' if isinstance(e.reason, ssl.SSLError) else 'ket-noi')
        except (socket.timeout, TimeoutError, ConnectionResetError):
            raise LoiMang('cham')
        except OSError:
            raise LoiMang('ket-noi')
        except Exception:
            raise LoiMang('cham')

    def tai_curl(self, url, dich, het_gio, toi_da, lan):
        curl = os.path.join(lo_drive.thu_muc_he_thong(), 'curl.exe')
        if not os.path.isfile(curl):
            raise LoiMang('ket-noi')
        try:
            r = subprocess.run(tham_so_curl(curl, url, dich, toi_da, het_gio, self.proxy(), lan), stdin=subprocess.DEVNULL, capture_output=True,
                               timeout=het_gio + 30, creationflags=self._AN)
        except subprocess.TimeoutExpired:
            raise LoiMang('cham')
        except OSError:
            raise LoiMang('ket-noi')
        if r.returncode:
            raise LoiMang('ket-noi' if r.returncode in (5, 6, 7) else 'cham' if r.returncode in (18, 28, 56) else 'la')

    def doi_chung(self):
        try:
            with socket.create_connection((DOI_CHUNG, 443), timeout=10) as s, ssl.create_default_context().wrap_socket(s, server_hostname=DOI_CHUNG):
                return True
        except Exception:
            return False

    def khoa_tep(self, p):
        return lo_drive.TayCam(p)

    def chu_ky(self, p):
        return lo_drive.MayWindows().chu_ky(p)

    def chay(self, args, het_gio):
        try:
            r = subprocess.run(list(args), stdin=subprocess.DEVNULL, capture_output=True, timeout=het_gio, creationflags=self._AN)
        except (subprocess.TimeoutExpired, OSError):
            return None, ''
        return r.returncode, r.stdout[:16384].decode('utf-8', 'replace')

    def mo_dang_nhap(self, args):
        return subprocess.Popen(list(args), creationflags=self.CREATE_NEW_CONSOLE, cwd=os.path.expanduser('~'))

    def cho_trong(self, p):
        return shutil.disk_usage(p).free

    def phien_ban_windows(self):
        return sys.getwindowsversion().build

    def nen_may(self):
        a = (os.environ.get('PROCESSOR_ARCHITEW6432') or os.environ.get('PROCESSOR_ARCHITECTURE') or '').upper()
        return {'AMD64': 'win32-x64', 'ARM64': 'win32-arm64'}.get(a, '')

    def proxy(self):
        return urllib.request.getproxies().get('https', '')

    def con_chay(self, p):
        """Tệp còn bị một tiến trình giữ (lệnh cài của lần trước chưa thoát)."""
        if not os.path.isfile(p):
            return False
        try:
            with open(p, 'r+b'):
                return False
        except PermissionError:
            return True
        except OSError:
            return False


# ---------------------------------------------------------------- luồng tự lo Claude

class LoClaude:
    """Một mỗi tiến trình Bàn Việc. luot() một lượt tìm (và cài khi đủ điều kiện); nhip() gọi mỗi giây; chan() và trang_thai(tk) cho
    trang; lenh() ba lệnh của trang; duoc_nhan(), sau_loi(ok) cho tác nhân (Q4); ke() khoá claude của may-nay.json.

    may: đối tượng máy (MayClaudeWindows trên Windows, None trên nền khác: luồng không chạy). ung_vien(): các đường có thể có Claude
    (mặc định tram.ung_vien_claude). gio, ngu, nen: đồng hồ, hàm chờ, chạy ở nền (kiểm thử tiêm vào). ban_nay(thu_muc): đọc ban-nay.json."""

    def __init__(self, may='mac-dinh', goc=None, nha=None, ung_vien=None, gio=time.time, ngu=time.sleep, nen=None, ban_nay=None, ghi=None):
        self.may = (MayClaudeWindows() if os.name == 'nt' else None) if may == 'mac-dinh' else may
        self.goc = goc or os.path.join(os.environ.get('LOCALAPPDATA') or tempfile.gettempdir(), 'BanViec')
        self.nha = nha or os.path.expanduser('~')
        self.local = os.path.join(self.nha, '.local', 'bin', 'claude.exe')
        self.tep = os.path.join(self.goc, 'lo-claude.json')
        self.tam = os.path.join(self.goc, 'tam-claude')
        self.ung_vien = ung_vien or self._ung_vien_tram
        self.gio, self.ngu = gio, ngu
        self.nen = nen or (lambda f: threading.Thread(target=f, daemon=True).start())
        self.ban_nay = ban_nay or lo_drive.doc_ban_nay
        self.ghi = ghi or (lambda s: None)
        self._khoa = threading.Lock()
        self.thu_muc = None
        self.co, self.duong, self.ban, self.dang_nhap, self.da_biet_co = False, '', '', 'khong-ro', False
        self.cach, self.email, self.xac_minh = '', '', ''
        self.buoc, self.phan_tram, self.loi, self.cach_cai = '', None, '', ''
        self.lo_lan_lien, self.nghi_toi, self.nhan_luc, self.khong_ro_tu = 0, 0, 0, 0
        self.loi_ca = ''                  # khoi_dong ghi: lý do không trợ lý nào vào ca được (FR-030)
        self.dang_chay = False
        self._cai_dau = False             # lượt đang chạy là lượt cài đầu của máy
        self._mo = True                   # lượt đầu của tiến trình (lúc mở Bàn Việc)
        self._kiem_toi, self._kr = 0, 0
        self._dn_chac, self._chan_cu = '', ''
        self._cua_so, self._dn_bat, self._dn_lan, self.cau_dn = None, 0, 0, False
        self._da_cai_luc, self._npm = 0, False
        self.tt = self._doc()

    @staticmethod
    def _ung_vien_tram():
        import tram
        return tram.ung_vien_claude()

    # ---- tệp trạng thái riêng (data-model mục 2)

    def _doc(self):
        tt = _trong()
        try:
            with open(self.tep, encoding='utf-8') as f:
                j = json.load(f)
        except FileNotFoundError:
            return tt
        except (OSError, ValueError):
            j = None
        if not isinstance(j, dict) or j.get('v') != 2:
            tt.update(da_dang_nhap=True, cai_dau_xong=True)       # tệp hỏng: nghiêng về không chặn, không màn chờ cài
            self.tt = tt
            self._luu()
            return tt
        for k in ('da_dang_nhap', 'cai_dau_xong'):
            tt[k] = j.get(k) if isinstance(j.get(k), bool) else True
        for k in ('luc_dang_nhap', 'luc_cai'):
            if isinstance(j.get(k), (int, float)) and not isinstance(j.get(k), bool):
                tt[k] = j[k]
        for k in ('ban_cai', 'xac_minh'):
            if isinstance(j.get(k), str):
                tt[k] = j[k][:20]
        n = j.get('nen')
        if isinstance(n, dict):
            if isinstance(n.get('ngay'), str):
                tt['nen']['ngay'] = n['ngay'][:10]
            for k in ('so_luot', 'lan_sau'):
                if isinstance(n.get(k), (int, float)) and not isinstance(n.get(k), bool):
                    tt['nen'][k] = n[k]
        return tt

    def _luu(self):
        try:
            os.makedirs(self.goc, exist_ok=True)
            gat.ghi_json(self.tep, self.tt, ma_hoa='utf-8', ensure_ascii=False)
        except OSError:
            pass

    # ---- điều kiện

    def dat_thu_muc(self, thu_muc):
        self.thu_muc = thu_muc

    def da_cap(self):
        """Dấu "đã cấp Claude" của bàn: chỉ true kiểu bool. Trước khi có thư mục làm việc là không (C9)."""
        if not self.thu_muc:
            return False
        bn = self.ban_nay(self.thu_muc)
        return isinstance(bn, dict) and bn.get('claude_da_cap') is True

    def _nghi(self):
        return self.gio() < self.nghi_toi

    def chan(self):
        dn = self.dang_nhap
        if dn == 'khong-ro' and self.khong_ro_tu and self._dn_chac == 'khong' and self.gio() - self.khong_ro_tu < GIU_CHAN:
            dn = 'khong'                  # C8: giữ chặn theo kết quả khong gần nhất
        c = quyet_chan(self.da_cap(), self.co, dn, self.tt['da_dang_nhap'], self._cai_dau and self.buoc in BUOC_CAI)
        self._chan_cu = c
        return c

    def duoc_nhan(self):
        return self.co and (self.dang_nhap == 'co' or (self.dang_nhap == 'khong-ro' and self.da_biet_co)) and not self._nghi()

    # ---- kiểm

    def _thu(self, p, kiem_dn=False):
        """Phép thử FR-031: ('dung', ban, kq) / ('khong', ...) / ('khong-ro', ...)."""
        if not p or not os.path.isfile(p):
            return 'khong', '', None
        rc, out = self.may.chay([p, '--version'], HAN_KIEM)
        if rc is None:
            return 'khong-ro', '', None
        m = re.search(r'\d+\.\d+\.\d+', out or '')
        if rc != 0 or not m or _so_ban(m.group()) < TOI_THIEU:
            return 'khong', '', None
        if kiem_dn:
            self.buoc = 'kiem-dang-nhap'
        rc, out = self.may.chay([p, 'auth', 'status', '--json'], HAN_KIEM)
        if rc is None:
            return 'khong-ro', '', None
        if rc not in (0, 1):
            return 'khong', '', None
        return 'dung', m.group(), ket_qua_auth(rc, out, self.gio())

    def _ap(self, kq):
        dn = kq['dang_nhap']
        if dn == 'khong-ro':
            if self._dn_chac == 'khong' and self._chan_cu == 'dang-nhap' and not self.khong_ro_tu:
                self.khong_ro_tu = self.gio()
        else:
            self._dn_chac, self.khong_ro_tu = dn, 0
            self.cach, self.email = kq['cach'], kq['email']
        self.dang_nhap = dn
        if dn == 'co':
            self.da_biet_co, self.cau_dn = True, False
        if kq['ghi_dau'] and not self.tt['da_dang_nhap']:
            self.tt.update(da_dang_nhap=True, luc_dang_nhap=int(self.gio()))
            self._luu()
        self.buoc = {'co': 'san-sang', 'khong': 'chua-dang-nhap'}.get(dn, 'chua-kiem-duoc')
        self._hen(dn != 'khong-ro')

    def _hen(self, chac):
        if chac:
            self._kr = 0
            self._kiem_toi = self.gio() + KIEM
        else:
            self._kr += 1
            self._kiem_toi = self.gio() + (KHONG_RO_LAI if self._kr <= KHONG_RO_SO else KIEM)

    def _kiem_dang_nhap(self):
        rc, out = self.may.chay([self.duong, 'auth', 'status', '--json'], HAN_KIEM)
        self._ap(ket_qua_auth(rc, out, self.gio()))

    def _tim(self):
        self.buoc = 'tim'
        ds, thay = [], set()
        for p in [self.local] + [x for x in (self.ung_vien() or []) if x]:
            k = os.path.normcase(os.path.abspath(p))
            if k not in thay:
                thay.add(k)
                ds.append(p)
        self._npm = False
        khong_ro = False
        for p in ds:
            kq, ban, auth = self._thu(p)
            if kq == 'dung':
                self.co, self.duong, self.ban = True, p, ban
                self._ap(auth)
                return 'dung'
            khong_ro = khong_ro or kq == 'khong-ro'
            if kq == 'khong' and os.path.isfile(p) and p.lower().endswith('.cmd'):
                self._npm = True
        self.co, self.duong = False, ''
        return 'khong-ro' if khong_ro else 'khong'

    # ---- lượt

    def luot(self, thu_lai=False):
        if self.may is None:
            return
        with self._khoa:
            if self.dang_chay:
                return
            self.dang_chay = True
        self._chay(thu_lai)

    def _bat(self, thu_lai):
        with self._khoa:
            if self.dang_chay:
                return False
            self.dang_chay = True
        self.nen(lambda: self._chay(thu_lai))
        return True

    def _chay(self, thu_lai):
        truoc = (self.buoc, self.loi)
        try:
            kq = self._tim()
            if kq == 'khong-ro':
                self.buoc = 'chua-kiem-duoc'
                self._hen(False)
            elif kq == 'khong':
                self._hen(True)
                self._luot_cai(thu_lai, truoc)
        except Exception as e:
            self.buoc, self.loi = 'loi-cai', 'cai-hong'
            self.ghi('Claude Code: lượt kiểm hỏng (%s).' % type(e).__name__)
        finally:
            self._mo = False
            self._cai_dau = False
            self.phan_tram = None
            self._luu()
            self.dang_chay = False

    def _luot_cai(self, thu_lai, truoc):
        now, nen = self.gio(), self.tt['nen']
        ngay = time.strftime('%Y-%m-%d', time.localtime(now))
        if nen['ngay'] != ngay:
            nen.update(ngay=ngay, so_luot=0)
        dau = not self.tt['cai_dau_xong']
        if not dau and not thu_lai:
            if nen['so_luot'] >= TRAN_NEN or (not self._mo and now < nen['lan_sau']):
                if truoc[0] in ('loi-cai', 'khong-ho-tro'):
                    self.buoc, self.loi = truoc
                elif self.may.phien_ban_windows() < BUILD_TOI_THIEU or self.may.nen_may() not in NEN:
                    self.buoc, self.loi = 'khong-ho-tro', ''
                else:                                                   # vừa mở lại sau trần ngày: tệp không giữ mã lỗi, vẫn báo hỏng kèm Thử lại (FR-006)
                    self.buoc, self.loi = 'loi-cai', 'cai-hong'
                return
            nen['so_luot'] += 1
        self._cai_dau = dau
        xong = False
        try:
            xong = self._cai()
        except QuaTran:
            self._don()
            self.buoc, self.loi = 'loi-cai', 'mang-cham'
        if dau:
            self.tt['cai_dau_xong'] = True
        if not xong and not thu_lai:
            nen['lan_sau'] = self.gio() + NHIP_NEN[min(nen['so_luot'], len(NHIP_NEN) - 1)]
        self._luu()
        if self.buoc == 'loi-cai':
            self.ghi('Claude Code: chưa cài được (%s).' % self.loi)

    def _tran(self, bat):
        if self.gio() - bat > TRAN_LUOT:
            raise QuaTran()

    def _cai(self):
        m, bat = self.may, self.gio()
        self.buoc, self.loi, self.phan_tram, self.cach_cai = 'kiem-may', '', None, ''
        nen = m.nen_may()
        if m.phien_ban_windows() < BUILD_TOI_THIEU or nen not in NEN:
            self.buoc = 'khong-ho-tro'
            return False
        if m.cho_trong(self.nha if os.path.isdir(self.nha) else os.path.dirname(os.path.abspath(self.goc))) < CHO_TRONG:
            self.buoc, self.loi = 'loi-cai', 'o-day'
            return False
        tep = os.path.join(self.tam, 'claude.exe')
        while m.con_chay(tep):
            if self.gio() - bat >= CHO_SOT:
                self.buoc, self.loi = 'loi-cai', 'cai-hong'
                return False
            self.ngu(5)
        os.makedirs(self.tam, exist_ok=True)
        cuoi = 'ket-noi'
        for cach, so_lan in (('chinh', 3), ('du-phong', 2)):
            self.cach_cai, sai = cach, 0
            for lan in range(so_lan):
                if lan and cach == 'chinh':
                    self.ngu((5, 15)[lan - 1])
                self._tran(bat)
                try:
                    tay, ban = self._mot_lan(cach, lan, tep, nen, bat)
                except LoiMang as e:
                    cuoi = e.loai
                    continue
                except LoiTep:
                    cuoi, sai = 'sai-tep', sai + 1
                    if sai >= 2:
                        break
                    continue
                finally:
                    self.phan_tram = None
                return self._cai_tep(tay, ban, tep, cach, nen, bat)
        self._don()
        if cuoi == 'ket-noi':
            cuoi = 'bi-chan' if m.doi_chung() else 'mat-mang'
        self.buoc, self.loi = 'loi-cai', {'cham': 'mang-cham', 'la': 'bi-chan'}.get(cuoi, cuoi)
        return False

    def _tai(self, cach, lan, url, dich, het, toi, tien=None):
        if cach == 'chinh':
            self.may.tai(url, dich, het, toi, tien)
        else:
            self.may.tai_curl(url, dich, het, toi, lan)

    def _doc_tai(self, cach, lan, url, het, toi, bat):
        p = os.path.join(self.tam, 'tai.tam')
        try:
            self._tai(cach, lan, url, p, het, toi, lambda n: self._tran(bat))
            with open(p, 'rb') as f:
                b = f.read(toi + 1)
        except OSError:
            raise LoiMang('la')
        finally:
            lo_drive._xoa(p)
        if len(b) > toi:
            raise LoiMang('la')
        return b.decode('utf-8', 'replace')

    def _manifest(self, cach, lan, ban, nen, bat):
        try:
            j = json.loads(self._doc_tai(cach, lan, '%s/%s/manifest.json' % (GOC_TAI, ban), HAN_BAN, TRAN_MANIFEST, bat))
            p = j['platforms'][nen]
            bam, co = p['checksum'], p['size']
        except (ValueError, KeyError, TypeError):
            raise LoiMang('la')
        if not isinstance(bam, str) or not _BAM.match(bam) or isinstance(co, bool) or not isinstance(co, int) or not 0 < co <= TRAN_EXE:
            raise LoiMang('la')
        return bam, co

    def _mot_lan(self, cach, lan, tep, nen, bat):
        self.buoc, self.phan_tram = 'tai', None
        ban = self._doc_tai(cach, lan, GOC_TAI + '/stable', HAN_BAN, TRAN_BAN, bat).strip()
        if not _BAN.match(ban):
            raise LoiMang('la')
        bam, co = self._manifest(cach, lan, ban, nen, bat)
        lo_drive._xoa(tep)
        self.phan_tram = 0

        def tien(n):
            self._tran(bat)
            self.phan_tram = min(100, n * 100 // co)
        self._tai(cach, lan, '%s/%s/%s/claude.exe' % (GOC_TAI, ban, nen), tep, HAN_EXE, co, tien)
        try:
            if os.path.getsize(tep) != co:
                raise LoiMang('la')
        except OSError:
            raise LoiMang('la')
        self.buoc = 'kiem-tep'
        tay = self.may.khoa_tep(tep)
        try:
            if not lo_drive.cung_duong(lo_drive.bo_tien_to(tay.duong()), tep) or tay.bam() != bam:
                raise LoiTep()
            s, n = self.may.chu_ky(tep)
            if not lo_drive.danh_gia_ky(json.dumps({'s': s, 'n': n}), 'Anthropic, PBC'):
                raise LoiTep()
        except (LoiTep, OSError, ValueError, TypeError):
            tay.dong()
            lo_drive._xoa(tep)
            raise LoiTep()
        return tay, ban

    def _cai_tep(self, tay, ban, tep, cach, nen, bat):
        try:
            self.buoc = 'cai'
            self._tran(bat)
            rc, _ = self.may.chay([tep, 'install', 'stable'], HAN_CAI)
        finally:
            tay.dong()
            self._don()
        if rc != 0:
            self.buoc, self.loi = 'loi-cai', 'cai-hong'
            return False
        self.buoc = 'kiem-sau-cai'
        kq, ban_moi, auth = self._thu(self.local, kiem_dn=True)
        if kq != 'dung':
            self.buoc, self.loi = 'loi-cai', 'cai-hong'
            return False
        self.co, self.duong, self.ban = True, self.local, ban_moi
        self.xac_minh = 'da' if ban_moi == ban else self._xac_minh(cach, ban_moi, nen, bat)
        self._da_cai_luc = self.gio()
        self.tt.update(luc_cai=int(self._da_cai_luc), ban_cai=ban_moi, xac_minh=self.xac_minh)
        self.ghi('Claude Code: đã cài bản %s.' % ban_moi)
        self._ap(auth)
        return True

    def _xac_minh(self, cach, ban, nen, bat):
        """Lệnh cài đặt bản khác bản đã kiểm: so tệp đã cài với manifest của đúng bản đó; không lấy được thì 'chua'."""
        try:
            os.makedirs(self.tam, exist_ok=True)
            bam, _ = self._manifest(cach, 1, ban, nen, bat)
            tay = self.may.khoa_tep(self.local)
            try:
                ok = tay.bam() == bam
            finally:
                tay.dong()
            s, n = self.may.chu_ky(self.local)
            return 'da' if ok and lo_drive.danh_gia_ky(json.dumps({'s': s, 'n': n}), 'Anthropic, PBC') else 'chua'
        except Exception:
            return 'chua'
        finally:
            self._don()

    def _don(self):
        shutil.rmtree(self.tam, ignore_errors=True)

    # ---- nhịp nền

    def nhip(self):
        if self.may is None:
            return
        self._nhip_dang_nhap()
        if self.dang_chay or self.gio() < self._kiem_toi:
            return
        if self.co and self.duong and os.path.isfile(self.duong):
            self._kiem_dang_nhap()
        else:
            self._bat(False)

    def _nhip_dang_nhap(self):
        w = self._cua_so
        if w is None:
            return
        now = self.gio()
        dong = w.poll() is not None
        if dong or now - self._dn_lan >= DN_NHIP:
            self._dn_lan = now
            self._kiem_dang_nhap()
            if self.dang_nhap == 'co':
                if not dong:
                    w.terminate()
                self._cua_so = None
                return
        if dong or now - self._dn_bat >= DN_HAN:
            if not dong:
                w.terminate()
            self._cua_so, self.cau_dn = None, True

    def vong(self):
        cu = None
        while True:
            try:
                self.nhip()
                if cu is not None:      # B151: lỗi kéo dài thì phải có dòng báo đã hết, không để người đọc tưởng còn hỏng
                    self.ghi('Claude Code: nhịp kiểm chạy lại bình thường.')
                cu = None
            except Exception as e:
                if type(e).__name__ != cu:      # B91: cùng lỗi lặp mỗi giây chỉ ghi một lần, không đẩy trôi nhật ký 120 dòng trên màn
                    self.ghi('Claude Code: nhịp kiểm hỏng (%s).' % type(e).__name__)
                cu = type(e).__name__
            self.ngu(1)

    def bat_dau(self):
        threading.Thread(target=self.vong, daemon=True, name='lo-claude').start()

    # ---- tác nhân (Q4)

    def sau_loi(self, ok):
        """Sau một lượt claude -p: 'tra-ve' (đưa việc về hàng chờ) hay 'nhu-cu' (trả kèm lỗi như cũ)."""
        if ok:
            self.lo_lan_lien = 0
            return 'nhu-cu'
        if self.co and self.duong:
            self._kiem_dang_nhap()
        if self.dang_nhap == 'khong':
            return 'tra-ve'
        self.lo_lan_lien += 1
        if self.lo_lan_lien >= 2:
            self.lo_lan_lien, self.nghi_toi = 0, self.gio() + NGHI
            return 'tra-ve'
        return 'nhu-cu'

    # ---- lệnh của trang

    def lenh(self, ten, nguoi='', may=''):
        if ten == 'thu-lai':
            if self.may is None or not self._bat(True):
                return {'loi': CAU['dang-cai-roi']}
            return {'ok': True}
        if ten == 'dang-nhap':
            if self.may is None or not self.co or not self.duong:
                return {'loi': CAU['chua-co-claude']}
            if self._cua_so is not None and self._cua_so.poll() is None:
                return {'loi': CAU['dang-mo-dang-nhap']}
            try:
                self._cua_so = self.may.mo_dang_nhap([self.duong, 'auth', 'login'])
            except OSError:
                return {'loi': CAU['chua-co-claude']}
            self._dn_bat, self._dn_lan, self.cau_dn = self.gio(), 0, False
            return {'ok': True}
        if ten == 'nhan-dieu-hanh':
            now = self.gio()
            if self.nhan_luc and now - self.nhan_luc < NHAN_LAI:
                return {'ok': True, 'cau': CAU['da-nhan-dieu-hanh']}
            if not self.thu_muc:
                return {'loi': CAU['chua-co-claude']}
            try:
                gop_y.gui(self.thu_muc, 'Khác', ND_NHAN, nguoi, may, now=now)
            except ValueError as e:
                return {'loi': str(e)}
            self.nhan_luc = now
            return {'ok': True, 'cau': CAU['da-nhan-dieu-hanh']}
        return {'loi': 'Lệnh không đúng.'}

    # ---- trạng thái cho trang và may-nay.json

    def _buoc_ke(self):
        if self.co and self._nghi():
            return 'tro-ly-nghi'
        if self._cua_so is not None:
            return 'dang-dang-nhap'
        return self.buoc if self.buoc in BUOC else ''

    def _nhac_ma(self):
        b = self.buoc
        if b == 'loi-cai' and self.loi in LOI:
            return self.loi
        if b == 'khong-ho-tro':
            return 'khong-ho-tro'
        if self.dang_chay and b in BUOC_CAI[1:]:
            return 'dang-cai-nen'
        if self.dang_chay and b in ('tim', 'kiem-may') and not self.co:
            return 'dang-tim'
        if self.co and self._nghi():
            return 'tro-ly-chua-lam-duoc'
        if self.co and self.loi_ca:
            return 'tro-ly-khong-vao-ca'
        if self.co and self.dang_nhap == 'khong':
            return 'chua-dang-nhap'
        if self.dang_nhap == 'khong-ro' and not self.da_biet_co:
            return 'chua-kiem-duoc'
        return ''

    def _nhac(self, ma):
        if ma == 'tro-ly-khong-vao-ca':
            return CAU[ma].format(ly_do=self.loi_ca)
        if ma == 'chua-dang-nhap' and not self.da_cap():
            return CAU[ma] + ' ' + CAU['chua-cap']
        return CAU.get(ma, '')

    def _cau(self):
        b = self.buoc
        if self.dang_chay and b in ('tim', 'kiem-may', 'kiem-dang-nhap'):
            return CAU['dang-tim']
        if b == 'tai':
            return CAU['dang-tai'].format(phan_tram=self.phan_tram or 0)
        if b == 'kiem-tep':
            return CAU['dang-kiem-tep']
        if b in ('cai', 'kiem-sau-cai'):
            return CAU['dang-cai']
        if b == 'loi-cai' and self.loi in LOI:
            return CAU[self.loi]
        if b == 'khong-ho-tro':
            return CAU['khong-ho-tro']
        if self.cau_dn:
            return CAU['chua-thay-dang-nhap']
        if self._da_cai_luc and self.gio() - self._da_cai_luc < DA_CAI_HIEN:
            return CAU['da-cai'].format(ban=self.ban) + (' ' + CAU['thay-ban-npm'] if self._npm else '')
        return ''

    def _nut(self, c):
        nut = []
        if self.buoc == 'loi-cai' and not self.dang_chay:
            nut.append('thu-lai')
        if self.co and (self.dang_nhap != 'co' or self._nghi()) and c != 'cho-cai':
            nut.append('dang-nhap')
        if c or (self.co and self.dang_nhap == 'khong' and not self.da_cap()):
            nut.append('nhan-dieu-hanh')
        return nut

    def trang_thai(self, tk):
        """Khoá claude của /api/state (contracts/ban-viec-api-claude.md). Chưa đăng nhập Bàn Việc: bản rút gọn. Không bao giờ có email, đường dẫn."""
        c = self.chan()
        ma = '' if c else self._nhac_ma()
        r = {'buoc': self._buoc_ke(), 'phan_tram': self.phan_tram, 'cau': self._cau(), 'nhac': self._nhac(ma) if ma else '', 'nhac_ma': ma}
        if not tk:
            return r
        r.update(loi=self.loi if self.buoc == 'loi-cai' else '', chan=c, ban=self.ban, xac_minh=self.xac_minh, co=self.co, dang_nhap=self.dang_nhap,
                 da_cap=self.da_cap(), dang_mo_dang_nhap=self._cua_so is not None, nut=self._nut(c))
        return r

    def ke(self):
        """Khoá claude của may-nay.json (contracts/may-nay-claude.md mục 1, ≤ 400 byte)."""
        return {'co': bool(self.co), 'ban': self.ban if re.match(r'^\d{1,4}\.\d{1,4}\.\d{1,6}$', self.ban or '') else '',
                'dang_nhap': self.dang_nhap, 'cach': self.cach if self.cach in CACH else 'khong-ro', 'email': loc_email(self.email),
                'xac_minh': self.xac_minh if self.xac_minh in ('da', 'chua') else '', 'buoc': self._buoc_ke(),
                'loi': self.loi if self.buoc == 'loi-cai' and self.loi in LOI else ''}
