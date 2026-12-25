# -*- coding: utf-8 -*-
"""Truyền thông Facebook (B95), một phần của phòng Website & SEO: page của công ty qua Graph API, ảnh minh họa, tự đăng ba bài một tuần.

- Mã: chủ lưu mã người dùng dài hạn vào %APPDATA%\\TrungTam\\facebook-key.txt bằng tệp Luu-ma-Facebook.cmd (đọc cả bản trong vùng riêng của ứng dụng
  Claude). Lúc máy chủ khởi động, hay khi tệp đó đổi, máy chủ hỏi /me/accounts lấy mã Page (mã Page lấy từ mã dài hạn không hết hạn) và chỉ giữ mã Page,
  bọc DPAPI theo tài khoản Windows, trong facebook-page.khoa. Mã chỉ đi trong header Authorization, không bao giờ nằm trong địa chỉ, trạng thái hay nhật ký.
- Bài page: mỗi lượt soạn là MỘT lượt Claude không công cụ, viết từ hồ sơ page, bài cũ và bài blog đã lên website. Ảnh: Gemini (gemini-key.txt) trước; Gemini lỗi
  (khoá miễn phí bị từ chối) thì Claude vẽ ảnh vector có logo ở góc (chủ 14/12/2026); chỉ khi cả hai lỗi mới dùng thẻ đồ họa máy chủ tự dựng.
  Chỗ sẵn cho Muse Image (muse-key.txt). Ảnh AI luôn gắn chữ "Ảnh minh họa".
- Tự đăng đúng giờ hẹn, không chờ duyệt (chủ 13/12/2026), sau cổng kiểm truyen_thong.cong_kiem; tối đa 1 bài một ngày, 4 bài một tuần; nút Tạm dừng
  tự đăng dừng ngay; mỗi bài đã đăng gỡ được.
- Bình luận: máy chủ chỉ soạn sẵn câu trả lời, người bấm Gửi mới gửi. Tin nhắn Messenger cần quyền pages_messaging mà ứng dụng chưa có: chỉ ghi rõ.
- Nhóm: Meta đã bỏ Groups API (22/4/2024), nên chỉ có nút chép bài, mở nhóm và tải ảnh để người tự dán. Không tự động hoá tài khoản cá nhân.
- Video Reel (B101, chủ 14/12/2026; media = 'video', mặc định ở phong.py): mỗi bài page là một video dọc. Máy chủ chọn chủ đề, kiểu kể, phong cách
  theo luật chống nhàm (thienkhu/reels.py, đọc nhật ký Reel); Claude chỉ viết kịch bản JSON; một luồng nền dựng video (mỗi lúc một video).
  Dựng lỗi thì bài nằm nháp kèm lý do, không bao giờ thay bằng thẻ chữ. Đăng dạng Reel (/video_reels), Meta không cho thì đăng video thường.
Sổ: Nhat-ky\\truyen-thong.json (dữ liệu chạy, được sao lưu), ảnh và video trong Nhat-ky\\truyen-thong\\, nhật ký Reel Nhat-ky\\reels-nhat-ky.json."""
import base64
import calendar
import glob
import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from .. import ghi_an_toan as gat
from .. import hoi_dap as hd
from .. import reels
from .. import truyen_thong as ttg
from . import THAP, VUA, gio_chu

GRAPH = 'https://graph.facebook.com/v24.0'
GEMINI = 'https://generativelanguage.googleapis.com/v1beta'
TEP_MA, TEP_GEMINI, TEP_MUSE, TEP_PAGE = 'facebook-key.txt', 'gemini-key.txt', 'muse-key.txt', 'facebook-page.khoa'
MA_NGUOI = re.compile(r'EA[A-Za-z0-9]{40,1000}')
MA_GEMINI = re.compile(r'(?:AIza[0-9A-Za-z_\-]{30,}|AQ\.[0-9A-Za-z_\-.]{30,})')
MA_MUSE = re.compile(r'[A-Za-z0-9_\-.|]{20,1000}')
MODEL = re.compile(r'models/[\w.\-]{1,100}')      # tên model Gemini trả về, trước khi ghép vào đường gọi
DUNG_TOI_DA = 80        # phần trăm hạn mức gọi API Meta báo trong header: từ mức này máy chủ chỉ làm việc cần (đăng, gỡ, gửi), nghỉ phần đọc
REEL_TRUOC = 7 * 86400        # bài video: lịch mỗi ngày một bài, soạn trước 7 ngày (chủ 14/12/2026, B103)
VIDEO_XEM_TOI_DA = 20 * 1024 * 1024   # video Reel 15-30 giây chừng 3-4 MB; lớn hơn mức này thì không gửi sang app
LAM_LAI_TRUOC = 2 * 86400              # B243: video kiểu cũ được làm lại theo kiểu giấy cắt khi còn chừng ấy tới giờ đăng
TRUONG_PAGE = 'name,about,description,phone,emails,website,single_line_address,followers_count,link,category,hours'
BUOC_NOI = ('Mở trang developers.facebook.com/tools/explorer bằng tài khoản quản lý page. Chọn ứng dụng của công ty, bấm Generate Access Token, '
            'đồng ý mọi quyền về page. Rồi mở Access Token Debugger, bấm Extend Access Token để lấy mã dài hạn và bấm chép mã đó.',
            'Trên máy host, nhấp đúp tệp Luu-ma-Facebook.cmd ngoài Desktop. Tệp lấy mã từ bộ nhớ chép, lưu vào chỗ riêng của máy chủ rồi xoá bộ nhớ chép.',
            'Quay lại màn này bấm Nối lại Facebook (hay khởi động lại máy chủ). Máy chủ đổi mã đó lấy mã của page; không ai phải dán mã vào trang.')
BAO_HONG = 'Facebook mất kết nối, page ngưng đăng. Làm 3 bước trên màn Truyền thông.'      # B118: câu chủ đặt, đẩy ngay một lần mỗi lần mã hỏng
NHAN_TIN = ('Tin nhắn Messenger: ứng dụng Facebook của công ty chưa có quyền pages_messaging nên máy chủ chưa đọc được. '
            'Máy chủ không tự xin thêm quyền. Muốn đọc tin nhắn ở đây thì báo người làm kỹ thuật.')
TT_CHU = {'nhap': 'Chờ tới giờ đăng', 'dang-dang': 'Đang đăng', 'da-dang': 'Đã đăng', 'truot': 'Không đăng', 'bo': 'Đã bỏ', 'go': 'Đã gỡ khỏi page',
          'khong-ro': 'Không rõ đã lên page chưa'}


class LoiFB(Exception):
    """Lỗi từ Graph API. het_han: mã hỏng hay hết hạn (mã 190); gioi_han: Meta báo gọi quá nhiều."""
    def __init__(self, chu, ma=0, het_han=False, gioi_han=False):
        Exception.__init__(self, chu)
        self.chu, self.ma, self.het_han, self.gioi_han = chu, ma, het_han, gioi_han


class LoiAnh(Exception):
    pass


def _bo_ma(chu):
    """Chữ lỗi từ ngoài trước khi lên trang hay nhật ký: bỏ mọi chuỗi giống mã."""
    return re.sub(r'(?:EA[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_\-]{20,}|AQ\.[0-9A-Za-z_\-.]{20,})', '…', str(chu or ''))[:200]


# ---------- khoá ----------
def thu_muc_khoa(goc):
    """Chỗ chủ lưu khoá: %APPDATA%\\TrungTam, rồi bản trong vùng riêng của ứng dụng Claude (đóng gói MSIX ghi %APPDATA% vào đó)."""
    la = os.environ.get('LOCALAPPDATA', '')
    return [goc] + sorted(glob.glob(os.path.join(la, 'Packages', 'Claude_*', 'LocalCache', 'Roaming', os.path.basename(goc)))) if la else [goc]


def doc_khoa(ten, thu_muc, mau):
    """(khoá, lúc sửa) của tệp khoá mới nhất trong các thư mục; khoá sai dạng thì bỏ qua. Máy chủ chỉ đọc, không tạo, không ghi, không in."""
    tot = ('', 0.0)
    for d in thu_muc:
        p = os.path.join(d, ten)
        try:
            moc = os.path.getmtime(p)
            with open(p, encoding='utf-8-sig') as f:
                k = f.read(2000).strip()
        except OSError:
            continue
        if mau.fullmatch(k) and moc > tot[1]:
            tot = (k, moc)
    return tot


def _dpapi(b, giai):
    """CryptProtectData / CryptUnprotectData của Windows qua ctypes (như tram/khoa.py; Bàn Việc và máy chủ không dùng chung mã)."""
    if os.name != 'nt':
        raise OSError('DPAPI chỉ có trên Windows')
    import ctypes
    from ctypes import wintypes as w

    class BLOB(ctypes.Structure):
        _fields_ = [('cbData', w.DWORD), ('pbData', ctypes.POINTER(ctypes.c_char))]
    c32, k32 = ctypes.WinDLL('crypt32', use_last_error=True), ctypes.WinDLL('kernel32')
    f = c32.CryptUnprotectData if giai else c32.CryptProtectData
    f.argtypes = (ctypes.POINTER(BLOB), ctypes.c_void_p, ctypes.POINTER(BLOB), ctypes.c_void_p, ctypes.c_void_p, w.DWORD, ctypes.POINTER(BLOB))
    f.restype = w.BOOL
    k32.LocalFree.argtypes = (ctypes.c_void_p,)
    k32.LocalFree.restype = ctypes.c_void_p
    en = b'truyen-thong-page'
    vao, ent = ctypes.create_string_buffer(b, len(b)), ctypes.create_string_buffer(en, len(en))
    ra = BLOB()
    if not f(ctypes.byref(BLOB(len(b), ctypes.cast(vao, ctypes.POINTER(ctypes.c_char)))), None,
             ctypes.byref(BLOB(len(en), ctypes.cast(ent, ctypes.POINTER(ctypes.c_char)))), None, None, 0x1, ctypes.byref(ra)):
        raise OSError('DPAPI lỗi %d' % ctypes.get_last_error())
    try:
        return ctypes.string_at(ra.pbData, ra.cbData)
    finally:
        k32.LocalFree(ctypes.cast(ra.pbData, ctypes.c_void_p))


def bao_ve(b):
    return _dpapi(b, False)


def mo_bao_ve(b):
    return _dpapi(b, True)


# ---------- Graph API ----------
def _dung(h):
    """Phần trăm hạn mức cao nhất trong các header X-App-Usage, X-Page-Usage, X-Business-Use-Case-Usage."""
    cao = [0]

    def quet(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ('call_count', 'total_time', 'total_cputime') and isinstance(v, (int, float)):
                    cao[0] = max(cao[0], v)
                else:
                    quet(v)
        elif isinstance(x, list):
            for v in x:
                quet(v)
    for k in ('X-App-Usage', 'X-Page-Usage', 'X-Business-Use-Case-Usage'):
        try:
            quet(json.loads((h.get(k) if h is not None else None) or 'null'))
        except ValueError:
            pass
    return cao[0]


def nhieu_phan(truong, tep):
    """Thân multipart/form-data: truong {tên: chữ}, tep (tên, bytes PNG hay MP4 theo đuôi tên) hay None. Trả (bytes, Content-Type)."""
    ranh = uuid.uuid4().hex
    b = b''
    for k, v in truong.items():
        b += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n' % (ranh, k)).encode() + str(v).encode('utf-8') + b'\r\n'
    if tep:
        kieu = 'video/mp4' if tep[0].endswith('.mp4') else 'image/png'
        b += ('--%s\r\nContent-Disposition: form-data; name="source"; filename="%s"\r\nContent-Type: %s\r\n\r\n' % (ranh, tep[0], kieu)).encode() + tep[1] + b'\r\n'
    return b + ('--%s--\r\n' % ranh).encode(), 'multipart/form-data; boundary=' + ranh


class Graph:
    """Gọi Graph API. Mã chỉ ở header Authorization. mo: hàm mở Request (bài kiểm thay bằng hàm giả, không gọi mạng)."""
    def __init__(self, goc=GRAPH, mo=urllib.request.urlopen, het_gio=40):
        self.goc, self.mo, self.het_gio, self.dung = goc.rstrip('/'), mo, het_gio, 0

    def goi(self, ma, duong, tham=None, phuong='GET', truong=None, tep=None):
        url = self.goc + duong + ('?' + urllib.parse.urlencode(tham) if tham else '')
        dau = {'Authorization': 'Bearer ' + ma, 'User-Agent': 'may-chu-noi-bo'}
        than = None
        if tep or truong:
            than, dau['Content-Type'] = nhieu_phan(truong or {}, tep)
        try:
            with self.mo(urllib.request.Request(url, data=than, headers=dau, method=phuong), timeout=self.het_gio) as r:
                self.dung = _dung(r.headers)
                chu = r.read(8 * 1024 * 1024)
        except urllib.error.HTTPError as e:
            self.dung = _dung(e.headers)
            try:
                loi = json.loads(e.read(65536).decode('utf-8', 'replace')).get('error') or {}
            except ValueError:
                loi = {}
            ma_loi = int(loi.get('code') or 0)
            raise LoiFB(_bo_ma(loi.get('message') or 'Facebook trả lỗi %d.' % e.code), ma_loi, het_han=ma_loi == 190 or e.code == 401,
                        gioi_han=ma_loi in (4, 17, 32, 613) or 80000 <= ma_loi < 80100)
        except (OSError, ValueError) as e:
            raise LoiFB('Không nối được tới Facebook (%s).' % type(e).__name__)
        try:
            return json.loads(chu.decode('utf-8'))
        except ValueError:
            raise LoiFB('Facebook trả về chữ không đọc được.')

    def tai_len(self, ma, url, du_lieu):
        """Gửi tệp video tới địa chỉ tải lên Meta trả ở bước start của Reel. Chỉ nhận https://rupload.facebook.com (mã không đi nơi khác)."""
        u = urllib.parse.urlparse(url or '')
        if u.scheme != 'https' or u.hostname != 'rupload.facebook.com':
            raise LoiFB('Facebook trả địa chỉ tải lên lạ.')
        dau = {'Authorization': 'OAuth ' + ma, 'offset': '0', 'file_size': str(len(du_lieu)), 'User-Agent': 'may-chu-noi-bo'}
        try:
            with self.mo(urllib.request.Request(url, data=du_lieu, headers=dau, method='POST'), timeout=max(self.het_gio, 300)) as r:
                j = json.loads(r.read(65536).decode('utf-8'))
        except urllib.error.HTTPError as e:
            raise LoiFB('Facebook không nhận tệp video (lỗi %d).' % e.code, e.code)
        except (OSError, ValueError) as e:
            raise LoiFB('Không gửi được tệp video tới Facebook (%s).' % type(e).__name__)
        if not j.get('success'):
            raise LoiFB('Facebook không nhận tệp video.', 1)


def lay(url, toi_da=4 * 1024 * 1024):
    """GET một tệp công khai (ảnh đại diện page trên CDN), không gửi khoá. bytes hay None."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'may-chu-noi-bo'}), timeout=30) as r:
            return r.read(toi_da) if r.status == 200 else None
    except Exception:
        return None


# ---------- nguồn ảnh ----------
def chon_model(ds):
    """Model ảnh Gemini rẻ nhất trong danh sách /models: tên có "image" (không phải Imagen), có generateContent; lite trước flash trước pro,
    bản chính thức trước bản thử. None nếu không có."""
    hop = []
    for m in ds or []:
        ten = str(m.get('name') or '')
        t = ten.lower()
        if 'image' in t and 'imagen' not in t and 'generateContent' in (m.get('supportedGenerationMethods') or []):
            hop.append(((0 if 'lite' in t else 1 if 'flash' in t else 2), (1 if 'preview' in t or 'exp' in t else 0), ten))
    return min(hop)[2] if hop else None


class Gemini:
    ma, nhan = 'gemini', 'Gemini (Google)'

    def __init__(self, doc=lambda: '', mo=urllib.request.urlopen):
        self.doc, self.mo, self._model = doc, mo, (None, 0)

    def co_khoa(self):
        return bool(self.doc())

    def _goi(self, duong, than=None):
        k = self.doc()
        if not k:
            raise LoiAnh('Chưa có khoá Gemini.')
        dau = {'x-goog-api-key': k, 'Content-Type': 'application/json'}       # khoá chỉ trong header, không trong địa chỉ
        try:
            with self.mo(urllib.request.Request(GEMINI + duong, data=json.dumps(than).encode() if than else None, headers=dau,
                                                method='POST' if than else 'GET'), timeout=120) as r:
                return json.loads(r.read(30 * 1024 * 1024).decode('utf-8'))
        except urllib.error.HTTPError as e:
            raise LoiAnh('Gemini trả lỗi %d.' % e.code)
        except (OSError, ValueError) as e:
            raise LoiAnh('Không gọi được Gemini (%s).' % type(e).__name__)

    def model(self):
        """Dò model ảnh đang có lúc chạy, nhớ một ngày."""
        if not self._model[0] or time.time() - self._model[1] > 86400:
            ten = chon_model(self._goi('/models?pageSize=200').get('models'))
            if not ten or not MODEL.fullmatch(ten):
                raise LoiAnh('Gemini chưa có model tạo ảnh nào cho khoá này.')
            self._model = (ten, time.time())
        return self._model[0]

    def tao(self, loi):
        """Một lần gọi tạo một ảnh dọc 4:5. Trả (bytes, mime)."""
        j = self._goi('/%s:generateContent' % self.model(), {'contents': [{'parts': [{'text': loi}]}],
                                                              'generationConfig': {'responseModalities': ['IMAGE'], 'imageConfig': {'aspectRatio': '4:5'}}})
        for c in j.get('candidates') or []:
            for p in (c.get('content') or {}).get('parts') or []:
                d = p.get('inlineData') or p.get('inline_data') or {}
                mime = str(d.get('mimeType') or d.get('mime_type') or '')
                if d.get('data') and mime.startswith('image/'):
                    return base64.b64decode(d['data']), mime
        raise LoiAnh('Gemini không trả về ảnh.')


class Muse:
    """Chỗ sẵn cho Muse Image của Meta: có khoá thì chọn được trên trang; Meta chưa mở cách gọi công khai nên tạo ảnh báo lỗi và bài dùng thẻ đồ họa."""
    ma, nhan = 'muse', 'Muse Image (Meta)'

    def __init__(self, doc=lambda: ''):
        self.doc = doc

    def co_khoa(self):
        return bool(self.doc())

    def tao(self, loi):
        raise LoiAnh('Máy chủ chưa gọi được Muse Image: Meta chưa mở cách gọi cho ứng dụng ngoài. Bài này dùng thẻ đồ họa.')


class ClaudeVe:
    """Claude trên máy host vẽ ảnh minh họa vector (SVG), một lượt Claude không công cụ; không cần khoá riêng, không tốn tiền thêm (chủ 14/12/2026)."""
    ma, nhan = 'claude', 'Claude vẽ minh họa'

    def __init__(self, nghi=lambda loi: ('', 'Chưa nối Claude.')):
        self.nghi = nghi

    def co_khoa(self):
        return True

    def tao(self, loi):
        chu, loi_ai = self.nghi(loi)
        if loi_ai:
            raise LoiAnh('Claude chưa vẽ được ảnh: ' + loi_ai)
        svg = ttg.doc_svg(chu)
        if not svg:
            raise LoiAnh('Claude vẽ ra ảnh không dùng được.')
        return svg.encode('utf-8'), 'image/svg+xml'


def tim_trinh_duyet():
    for goc in (os.environ.get('ProgramFiles(x86)', ''), os.environ.get('ProgramFiles', ''), os.environ.get('LOCALAPPDATA', '')):
        for duoi in (r'Microsoft\Edge\Application\msedge.exe', r'Google\Chrome\Application\chrome.exe'):
            p = os.path.join(goc, duoi)
            if goc and os.path.isfile(p):
                return p
    return ''


def kich_thuoc_png(b):
    return (int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big')) if b[:8] == b'\x89PNG\r\n\x1a\n' and len(b) > 24 else (0, 0)


def chup(html, thu_muc, chay=subprocess.run, trinh=None, kho=None):
    """Dựng HTML thành PNG khổ kho (mặc định 1080x1350) bằng Edge hay Chrome chạy ẩn trên máy host. bytes hay None. HTML có CSP chặn mọi nguồn ngoài."""
    kho = kho or (ttg.RONG, ttg.CAO)
    trinh = trinh or tim_trinh_duyet()
    if not trinh or not html:
        return None
    os.makedirs(thu_muc, exist_ok=True)
    ten = os.path.join(thu_muc, 'dung-%d' % time.time_ns())
    try:
        with open(ten + '.html', 'w', encoding='utf-8') as f:
            f.write(html)
        chay([trinh, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check', '--mute-audio',
              '--user-data-dir=' + os.path.join(thu_muc, 'ho-so'), '--force-device-scale-factor=1', '--window-size=%d,%d' % kho,
              '--screenshot=' + ten + '.png', 'file:///' + (ten + '.html').replace('\\', '/')],
             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        with open(ten + '.png', 'rb') as f:
            b = f.read()
        return b if kich_thuoc_png(b) == tuple(kho) else None
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        for duoi in ('.html', '.png'):
            try:
                os.remove(ten + duoi)
            except OSError:
                pass


def _gio(t):
    return time.strftime('%H:%M %d/%m', time.localtime(t))


def _luc(s):
    """Giờ Graph API (2026-12-13T05:55:00+0000) thành giây Unix; sai dạng thì 0."""
    try:
        return calendar.timegm(time.strptime(str(s)[:19], '%Y-%m-%dT%H:%M:%S'))
    except (ValueError, TypeError):
        return 0


def _tong(x):
    try:
        return int(((x or {}).get('summary') or {}).get('total_count') or 0)
    except (TypeError, ValueError, AttributeError):
        return 0


class TruyenThong:
    """Phần Facebook của phòng Website & SEO. Có các việc như một phòng (dau, kiem, the, can_de_y, lenh, lam, hen, bao_cao) nhưng chạy trong vòng
    của phòng website: trang thấy một khu Website & SEO, màn Truyền thông nằm trong đó."""

    def __init__(self, tep, thu_muc, khoa_page, doc_ma=lambda: ('', 0), graph=None, nghi=lambda loi: ('', 'Chưa nối Claude.'), nguon_anh=(),
                 chup=lambda html, kho=None: None, page_id='', lien_he='', hotline='', linh_vat='', nhom=(), blog=lambda: [], web='', mau='#0b6b4f',
                 bao_ve=bao_ve, mo_bao_ve=mo_bao_ve, lay=lay, media='anh', nhat_ky_reel='', dung_video=reels.dung, chrome=lambda: '',
                 nhat_ky_hs='', cau_hoi=lambda: [], dan_tl=lambda: [], tu_khoa=lambda: []):
        # B105: nhat_ky_hs: nhật ký sửa hồ sơ page (trước/sau); cau_hoi: dòng khách y tế (câu cho bài hỏi đáp); dan_tl: lời dặn chỉnh mẫu trả lời
        self.nhat_ky_hs, self.cau_hoi, self.dan_tl = nhat_ky_hs, cau_hoi, dan_tl
        self.tu_khoa = tu_khoa      # B119: bản đồ từ khoá SEO (cụm và lượt hiển thị) cho video kiến thức mỗi tuần
        self.tep, self.thu_muc, self.khoa_page, self.doc_ma, self.g = tep, thu_muc, khoa_page, doc_ma, graph or Graph()
        self.nghi_ai, self.nguon_anh, self.chup, self.page_id = nghi, {n.ma: n for n in nguon_anh}, chup, str(page_id or '')
        self.lien_he, self.hotline, self.linh_vat, self.nhom, self.blog, self.web, self.mau = lien_he, hotline, linh_vat, list(nhom or []), blog, web, mau
        self.bao_ve, self.mo_bao_ve, self.lay = bao_ve, mo_bao_ve, lay
        self.media, self.nhat_ky_reel, self.dung_video, self.chrome = media, nhat_ky_reel, dung_video, chrome
        self._khoa = threading.Lock()
        self._dang_dung = threading.Lock()      # mỗi lúc một video được dựng
        self._page, self._moc, self._ma_hong = None, None, False
        self._phien = os.urandom(6).hex()      # B231: bài "đang đăng" mang mã này; mã khác là của lần chạy trước đã tắt giữa lúc đăng

    # ---------- sổ ----------
    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        so['bai'] = [b for b in so.get('bai') or [] if isinstance(b, dict) and ttg.MA_BAI.match(str(b.get('ma', '')))]
        so['bl'] = [b for b in so.get('bl') or [] if isinstance(b, dict) and ttg.MA_BL.match(str(b.get('id', '')))]
        so['thu'] = [x for x in so.get('thu') or [] if isinstance(x, (int, float))][-30:]
        for k in ('ho_so', 'anh_thang'):
            so[k] = so.get(k) if isinstance(so.get(k), dict) else {}
        for k in ('lich_su', 'kho_anh'):
            so[k] = [x for x in so.get(k) or [] if isinstance(x, dict)]
        return so

    def _ghi(self, so):
        so['bai'] = sorted(so['bai'], key=lambda b: b.get('cho_luc') or b.get('luc') or 0, reverse=True)[:60]
        so['bl'] = sorted(so['bl'], key=lambda b: (b.get('tt') == 'moi', b.get('luc', 0)), reverse=True)[:200]
        so['kho_anh'] = so['kho_anh'][-80:]
        gat.ghi_json(self.tep, so, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    def _anh_p(self, ten):
        return os.path.join(self.thu_muc, os.path.basename(ten))

    def _nk(self):
        """Nhật ký Reel: {'bat_dau', 'bai': [một dòng mỗi video, theo thứ tự soạn], 'cai_tien': [bậc cải tiến hình, lúc dùng lần đầu]}."""
        nk = gat.doc_json(self.nhat_ky_reel, mac_dinh={})[0] if self.nhat_ky_reel else {}
        nk = nk if isinstance(nk, dict) else {}
        nk['bai'] = [b for b in nk.get('bai') or [] if isinstance(b, dict)][-300:]
        nk['cai_tien'] = [x for x in nk.get('cai_tien') or [] if isinstance(x, dict)]
        return nk

    def _ghi_nk(self, nk):
        if self.nhat_ky_reel:
            gat.ghi_json(self.nhat_ky_reel, nk, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    def _nk_doi(self, ma, **kw):
        """Đổi dòng nhật ký Reel của một bài (gọi khi đã giữ self._khoa)."""
        nk = self._nk()
        for x in nk['bai']:
            if x.get('ma') == ma:
                x.update(kw)
                self._ghi_nk(nk)
                return

    # ---------- mã ----------
    def _nap_page(self):
        """Mã Page đã lưu (DPAPI) vào bộ nhớ; hỏng hay không có thì None."""
        try:
            k = gat.doc_json(self.khoa_page, mac_dinh=None)[0]
            if isinstance(k, dict) and k.get('id') and k.get('ma'):
                return {'id': str(k['id']), 'ten': str(k.get('ten') or ''), 'ma': self.mo_bao_ve(base64.b64decode(k['ma'])).decode('utf-8')}
        except (OSError, ValueError, TypeError):
            pass
        return None

    def noi(self, ep=False):
        """Lấy mã Page từ mã người dùng khi khởi động (ep), khi tệp mã đổi, hay khi chưa có mã Page. Trả (page hay None, lỗi bằng chữ)."""
        if self._page is None:
            self._page = self._nap_page()
        if self._page and self.page_id and self._page['id'] != self.page_id:      # mã page đã lưu của page khác page trong cấu hình: bỏ
            self._page = None
        ma, moc = self.doc_ma()
        if not ma:
            return self._page, '' if self._page else 'Chưa có mã Facebook.'
        if not (ep or moc != self._moc or self._page is None):
            return self._page, ''
        try:
            ds = self.g.goi(ma, '/me/accounts', {'fields': 'id,name,access_token', 'limit': '50'}).get('data') or []
        except LoiFB as e:
            self._moc, self._ma_hong = moc, e.het_han
            return self._page, '' if self._page else 'Mã Facebook không dùng được (lỗi %d).' % e.ma
        # Luật chủ 14/12/2026: chỉ đăng lên page công ty. Ghim page: mã trong cấu hình, không có thì page đã nối trước; chưa nối page nào
        # thì chỉ nhận khi tài khoản quản lý đúng một page (nhiều page mà không ghim thì không đoán, không đăng)
        ghim = self.page_id or (self._page or {}).get('id', '')
        p = next((x for x in ds if str(x.get('id')) == ghim), None) if ghim else (ds[0] if len(ds) == 1 else None)
        if not p or not p.get('access_token'):
            self._moc = moc
            ly = ('Tài khoản Facebook này không quản lý page có mã %s. Máy chủ chỉ đăng lên page đã ghim.' % ghim if ghim
                  else 'Tài khoản Facebook này quản lý %d page. Đặt facebook_page_id trong cau-hinh.json để máy chủ chỉ đăng lên page công ty.' % len(ds) if ds
                  else 'Tài khoản Facebook này không quản lý page nào.')
            return self._page, '' if self._page else ly      # mã page cũ (nếu có) vẫn là của page đã ghim
        self._page, self._moc, self._ma_hong = {'id': str(p['id']), 'ten': str(p.get('name') or ''), 'ma': p['access_token']}, moc, False
        try:
            gat.ghi_json(self.khoa_page, {'id': self._page['id'], 'ten': self._page['ten'],
                                          'ma': base64.b64encode(self.bao_ve(self._page['ma'].encode('utf-8'))).decode()}, ma_hoa='utf-8')
        except OSError:
            pass            # không bọc được (không phải Windows): vẫn dùng mã trong bộ nhớ tới lần khởi động sau, không ghi mã thô
        return self._page, ''

    def _g(self, duong, tham=None, **kw):
        return self.g.goi(self._page['ma'], duong, tham, **kw)

    # ---------- hỏi thăm ----------
    def dau(self):
        return {'noi': False, 'can_noi': False, 'loi': '', 'tam_dung': False}

    def kiem(self, truoc, now):
        page, loi = self.noi(ep=truoc is None)
        with self._khoa:
            so = self._doc()
        cap, can_noi = {}, False
        if page:
            try:
                if truoc is None or now - so.get('ho_so_luc', 0) > 6 * 3600 or not so['ho_so']:
                    cap['ho_so'] = self._ho_so(page)           # cũng là lần thử mã Page còn dùng được không
                    cap.update(self._sua_ho_so(cap['ho_so'], so, now))     # B105: hồ sơ page dễ tìm, mỗi bản đề xuất tự thử một lần
                    if not os.path.isfile(self._anh_p('logo.png')):
                        self._logo(page)
                if self.g.dung < DUNG_TOI_DA and now >= so.get('nghi_toi', 0):
                    if now - so.get('ls_luc', 0) > 12 * 3600:
                        cap['lich_su'], cap['so_bai'] = self._lich_su(page, so, now)
                        cap['so_reel'] = {b['ma']: s for b in so['bai'] if b.get('video_id') and b.get('tt') == 'da-dang'
                                          and now - b.get('luc_dang', 0) <= 30 * 86400 for s in [self._so_reel(b['video_id'])] if s}
                        tin = self._tin_moi(page, now) if any(b.get('media') == 'video' and b.get('tt') == 'da-dang' for b in so['bai']) else {}
                        for b in so['bai']:         # B104: mỗi ngày một video nên tin nhắn mới của ngày đăng tính cho video đó
                            ngay = time.strftime('%Y-%m-%d', time.localtime(b.get('luc_dang') or 0))
                            if b.get('ma') in cap['so_reel'] and ngay in tin:
                                cap['so_reel'][b['ma']]['tin_moi'] = tin[ngay]
                    cap['bl'] = self._binh_luan(page, now)
            except LoiFB as e:
                if e.het_han:
                    can_noi, loi = True, 'Mã Facebook hỏng hay đã hết hạn.'
                elif e.gioi_han:
                    cap['nghi_toi'], loi = now + 3600, 'Facebook báo máy chủ gọi quá nhiều. Máy chủ nghỉ phần đọc một giờ.'
                else:
                    loi = 'Facebook trả lỗi %d. Máy chủ thử lại ở lượt sau.' % e.ma if e.ma else e.chu     # câu gốc của Meta có thể mang tên tài khoản: không lên trạng thái
        hong, bao_moi = can_noi or (not page and self._ma_hong), False
        with self._khoa:
            so = self._doc()
            if hong and not so.get('hong_bao'):      # B118: mỗi lần mã hỏng chỉ báo người điều hành một lần, khởi động lại cũng không báo lại
                cap['hong_bao'] = bao_moi = True
                so['hong_bao'] = now
            elif page and not hong and so.get('hong_bao') and ('ho_so' in cap or 'bl' in cap):     # chỉ coi là nối lại khi lượt này gọi Facebook được thật
                cap['hong_bao'] = True
                so.pop('hong_bao')
            if 'ho_so' in cap:
                so['ho_so'], so['ho_so_luc'] = cap['ho_so'], now
            if 'hs_thu' in cap:
                so['hs_thu'], so['hs_loi'] = cap['hs_thu'], cap['hs_loi']
            if 'lich_su' in cap:
                so['lich_su'], so['ls_luc'] = cap['lich_su'], now
                for b in so['bai']:
                    if b.get('post_id') in cap['so_bai']:
                        b['so'] = cap['so_bai'][b['post_id']]
            if cap.get('so_reel'):          # số liệu video vào sổ bài và nhật ký Reel (luật tạm bỏ, nhân kiểu kể đọc từ đó)
                nk = self._nk()
                for b in so['bai'] + nk['bai']:
                    if b.get('ma') in cap['so_reel']:
                        b['so'] = dict(b.get('so') or {}, **cap['so_reel'][b['ma']])
                ngay = time.strftime('%Y-%m-%d', time.localtime(now))
                if nk.get('so_ngay') != ngay:       # B119: mỗi ngày một dòng cho mỗi video vào reels-so-lieu.jsonl (để so theo thời gian)
                    try:
                        tep = os.path.join(os.path.dirname(self.nhat_ky_reel), 'reels-so-lieu.jsonl')
                        gat.noi_dong(tep, '\n'.join(json.dumps(reels.dong_so_lieu(b, ngay), ensure_ascii=False) for b in nk['bai']
                                                        if b.get('ma') in cap['so_reel']), ma_hoa='utf-8')      # một lần ghi cả khối: lỗi giữa chừng không ra dòng trùng
                        nk['so_ngay'] = ngay
                    except OSError:
                        pass            # ghi không được thì lượt đọc sau thử lại; số liệu vẫn nằm trong nhật ký Reel
                self._ghi_nk(nk)
            if 'nghi_toi' in cap:
                so['nghi_toi'] = cap['nghi_toi']
            if 'bl' in cap:
                co = {b['id'] for b in so['bl']}
                so['bl'] += [b for b in cap['bl'] if b['id'] not in co]
            for b in so['bai']:         # B231: lần chạy trước tắt giữa lúc đăng: không biết Facebook đã nhận chưa nên không tự đăng lại
                if b.get('tt') == 'dang-dang' and b.get('dang_boi') != self._phien:
                    cap['dang_do'] = True
                    b.update(tt='khong-ro', luc_dang=b.get('cho_luc') or time.time(), ly='Máy chủ tắt giữa lúc đăng bài này nên không biết Facebook '
                             'đã nhận chưa. Mở page xem bài đã lên chưa; nếu lên rồi thì gỡ hay giữ ngay trên Facebook.')
                    if b.get('media') == 'video':
                        self._nk_doi(b['ma'], tt='khong-ro', luc_dang=b['luc_dang'])
            if cap:
                self._ghi(so)
        if any(self._cho_dung(b) for b in so['bai']) or (page and self._bai_thu(so)):
            self._dung_nen()            # cả video bỏ dở khi máy chủ khởi động lại, và lượt thử tải lên còn thiếu
        return dict(self._tom(so, now, page, hong, loi), **({'bao_hong': True} if bao_moi else {}))

    def _tom(self, so, now, page, can_noi, loi):
        """Trạng thái gọn cho thẻ và lịch: không có chữ bài, chữ bình luận hay mã."""
        luot = self.cac_luot(so, now)
        nhap = [b for b in so['bai'] if b.get('tt') == 'nhap']
        ke = min([b['cho_luc'] for b in nhap if b.get('cho_luc')] + [x['luc'] for x in luot if x['luc'] > now] or [0])
        soan = ttg.luot_can_soan(now, luot, so['bai'], so['thu'], self._truoc(), self.media == 'video')
        doi = self._can_doi(so, now)
        da = [b for b in so['bai'] if b.get('tt') == 'da-dang']
        return {'noi': bool(page) and not can_noi, 'can_noi': bool(can_noi), 'loi': loi, 'page': (page or {}).get('ten', ''), 'sdt': so['ho_so'].get('sdt', ''),
                'theo_doi': int(so['ho_so'].get('theo_doi') or 0), 'tam_dung': bool(so.get('tam_dung')), 'nhap': len(nhap),
                'truot': [b['ma'] for b in so['bai'] if b.get('tt') in ('truot', 'khong-ro') and now - (b.get('cho_luc') or 0) < 2 * 86400],
                'da_dang_tuan': sum(1 for b in da if b.get('luc_dang', 0) >= ttg.dau_tuan(now)), 'dang_cuoi': max([b.get('luc_dang', 0) for b in da] or [0]),
                'bl_moi': sum(1 for b in so['bl'] if b.get('tt') == 'moi'), 'khach_hoi': sum(1 for b in so['bl'] if b.get('tt') == 'moi' and b.get('khach_hoi')),
                'khach_luc': min((b.get('luc') or 0 for b in so['bl'] if b.get('tt') == 'moi' and b.get('khach_hoi')), default=0),     # B106: khách chờ lâu nhất, chỉ giờ
                'tl_can': any(b.get('tt') == 'moi' and not b.get('nhap') and not b.get('tl_thu') for b in so['bl']),
                'soan': (soan['luc'] if soan else 0) or (doi['cho_luc'] if doi else 0), 'den_han': any(b.get('cho_luc', now + 1) <= now for b in nhap), 'ke': ke, 'luc': now}

    def cac_luot(self, so, now):
        ls = [{'luc': x.get('luc'), 'tuong_tac': ttg.tuong_tac(x.get('so'))} for x in so['lich_su']]
        if self.media == 'video':       # mỗi ngày một video, một khung giờ (B120)
            return ttg.cac_luot(now, [self._gio_reel()], bool(self.linh_vat), ngay=range(7))
        return ttg.cac_luot(now, ttg.gio_vang(ls), bool(self.linh_vat))

    def _gio_reel(self):
        """Khung đăng video (B120): giờ có điểm xem trung bình cao nhất trong số liệu Reel (từ hai video trở lên ở giờ đó), chưa đủ thì 08:00."""
        nhom = {}
        for b in self._nk().get('bai') or []:
            d = reels.diem(b.get('so'))
            if d is not None and isinstance(b.get('luc_dang'), (int, float)):
                nhom.setdefault(time.localtime(b['luc_dang']).tm_hour, []).append(d)
        tot = sorted((-sum(v) / len(v), h) for h, v in nhom.items() if len(v) >= 2)
        return (tot[0][1], 0) if tot else (8, 0)

    def _doi_ngay(self, so, b, now):
        """B120: video đã xong mà đã đăng đủ thì dời sang ngày trống kế tiếp, cùng khung giờ. Trả (giờ mới, '') hay (None, lý do bỏ):
        bài theo mùa mà ngày mới hết mùa đó (hết thời sự), hay ngày mới trùng tổ hợp một video khác trong 14 ngày."""
        h, m = self._gio_reel()
        hoat = [x for x in so['bai'] if x['ma'] != b['ma'] and x.get('tt') in ('nhap', 'dang-dang', 'da-dang')]
        co = {ttg.ngay(x.get('luc_dang') or x.get('cho_luc') or 0) for x in hoat}     # không tính so['thu']: ngày soạn hỏng không tự soạn lại, video dời vào được
        t = time.localtime(now)
        moi = next((u for i in range(1, 61) for u in [time.mktime((t.tm_year, t.tm_mon, t.tm_mday + i, h, m, 0, 0, 0, -1))]
                    if ttg.ngay(u) not in co), None)
        if not moi:
            return None, '60 ngày tới không còn ngày trống.'
        kb = b.get('kich_ban') or {}
        if kb.get('kieu') == 'theo-mua' and reels.MUA.get(time.localtime(moi).tm_mon, '') != kb.get('mua'):
            return None, 'Ngày trống kế tiếp đã hết dịp %s (hết thời sự).' % reels.TEN_MUA.get(kb.get('mua'), 'theo mùa')
        nk = {x.get('ma'): x for x in self._nk().get('bai') or []}
        if b['ma'] in nk:
            th = reels.to_hop(nk[b['ma']])
            if any(abs((x.get('luc_dang') or x.get('cho_luc') or 0) - moi) < reels.GAN_NGAY and x['ma'] in nk and reels.to_hop(nk[x['ma']]) == th for x in hoat):
                return None, 'Dời đi thì trùng một video khác trong 14 ngày.'
        return moi, ''

    def _truoc(self):
        return REEL_TRUOC if self.media == 'video' else ttg.SOAN_TRUOC

    def _tuan(self):
        return 7 if self.media == 'video' else ttg.TOI_DA_TUAN

    def _can_doi(self, so, now):
        """Bài ảnh còn chờ đăng khi page đã chuyển sang video: máy chủ làm lại thành video, giữ giờ đăng và chủ đề (thử tối đa 3 lần).
        B243: video kiểu cũ máy chủ soạn cũng được làm lại theo kiểu giấy cắt, khi còn dưới LAM_LAI_TRUOC tới giờ đăng (dựng rải ra, máy đỡ nặng)."""
        if self.media != 'video':
            return None
        return next((b for b in sorted(so['bai'], key=lambda x: x.get('cho_luc', 0)) if b.get('tt') == 'nhap' and (b.get('cho_luc') or 0) > now
                     and b.get('doi_lan', 0) < 3 and (b.get('media') != 'video' or reels.kieu_cu(b) and (b.get('kich_ban') or {}).get('kieu') in reels.KIEU
                                                       and b['cho_luc'] - now < LAM_LAI_TRUOC)), None)

    def _ho_so(self, page):
        j = self._g('/' + page['id'], {'fields': TRUONG_PAGE})
        return {'ten': str(j.get('name') or '')[:200], 'gioi_thieu': str(j.get('about') or '')[:1000], 'mo_ta': str(j.get('description') or '')[:3000],
                'sdt': str(j.get('phone') or '')[:40], 'emails': [str(x)[:120] for x in (j.get('emails') or [])][:5], 'web': str(j.get('website') or '')[:300],
                'dia_chi': str(j.get('single_line_address') or '')[:300], 'theo_doi': int(j.get('followers_count') or 0), 'link': str(j.get('link') or '')[:300],
                'danh_muc': str(j.get('category') or '')[:120], 'gio': bool(j.get('hours'))}

    # ---------- hồ sơ page (B105) ----------
    def _nk_hs(self):
        ds = gat.doc_json(self.nhat_ky_hs, mac_dinh=[])[0] if self.nhat_ky_hs else []
        return [x for x in ds if isinstance(x, dict)] if isinstance(ds, list) else []

    def _sua_ho_so(self, h, so, now, ep=False):
        """Sửa Giới thiệu, Mô tả, Website của page theo hoi_dap.de_xuat: mỗi trường một lần gọi (trường Facebook không cho thì trường khác vẫn sửa),
        nhật ký trước/sau trong nhat_ky_hs. Mỗi bản đề xuất chỉ tự thử một lần (ep: chủ bấm thử lại). Trả phần cập nhật cho sổ."""
        can = hd.can_sua(h, hd.de_xuat(h, self.hotline, self.web))
        k = hd.khoa(can)
        if not can or not self._page or not self.nhat_ky_hs or (not ep and so.get('hs_thu') == k):      # không có nhật ký trước/sau thì không sửa
            return {}
        kq = {}
        for t, v in can.items():
            try:
                self._g('/' + self._page['id'], phuong='POST', truong={t: v})
                kq[t] = ''
            except LoiFB as e:
                if e.het_han or e.gioi_han:
                    raise
                kq[t] = 'Facebook không cho sửa (lỗi %d).' % e.ma if e.ma else e.chu
        gat.ghi_json(self.nhat_ky_hs, (self._nk_hs() + [{'luc': now, 'truoc': {t: h.get(hd.TRUONG[t], '') for t in can}, 'sau': can, 'kq': kq}])[-50:],
                     bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
        ra = {'hs_thu': k, 'hs_loi': {t: can[t] for t, v in kq.items() if v}}
        if any(v == '' for v in kq.values()):
            ra['ho_so'] = self._ho_so(self._page)
        return ra

    def _hoan_ho_so(self, now):
        """Đưa các trường của lần sửa thành công gần nhất về chữ cũ (ghi nhật ký như một lần sửa)."""
        x = next((x for x in self._nk_hs()[::-1] if not x.get('hoan') and any(v == '' for v in (x.get('kq') or {}).values())), None)
        if not x:
            return {'error': 'Chưa có lần sửa hồ sơ page nào để hoàn lại.'}
        if not self._page:
            return {'error': 'Chưa nối Facebook.'}
        kq = {}
        for t, v in (x.get('truoc') or {}).items():
            if t in hd.TRUONG and (x.get('kq') or {}).get(t) == '':
                try:
                    self._g('/' + self._page['id'], phuong='POST', truong={t: str(v or '')})
                    kq[t] = ''
                except LoiFB as e:
                    kq[t] = 'Facebook không nhận (lỗi %d).' % e.ma if e.ma else e.chu
        gat.ghi_json(self.nhat_ky_hs, (self._nk_hs() + [{'luc': now, 'truoc': x.get('sau'), 'sau': {t: x['truoc'][t] for t in kq}, 'kq': kq, 'hoan': True}])[-50:],
                     bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
        with self._khoa:
            so = self._doc()
            so['ho_so'], so['ho_so_luc'] = self._ho_so(self._page), now
            self._ghi(so)
        hong = [hd.TEN_TRUONG[t] for t, v in kq.items() if v]
        return {'error': 'Chưa hoàn lại được: ' + ', '.join(hong) + '.'} if hong else {'msg': 'Đã đưa hồ sơ page về chữ trước lần sửa.', 'hoi_ngay': True}

    def _lenh_hs(self, lenh):
        now = time.time()
        if not self._page:
            return {'error': 'Chưa nối Facebook.'}
        if lenh == 'fb_hs_hoan':
            return self._hoan_ho_so(now)
        with self._khoa:
            so = self._doc()
        try:
            h = self._ho_so(self._page)
            cap = self._sua_ho_so(h, so, now, ep=True)
        except LoiFB as e:
            return {'error': 'Facebook trả lỗi %d.' % e.ma if e.ma else e.chu}
        if not cap:
            return {'msg': 'Hồ sơ page đã đúng đề xuất, không có gì cần sửa.'}
        with self._khoa:
            so = self._doc()
            so['ho_so'], so['ho_so_luc'], so['hs_thu'], so['hs_loi'] = cap.get('ho_so', h), now, cap['hs_thu'], cap['hs_loi']
            self._ghi(so)
        hong = [hd.TEN_TRUONG[t] for t in cap['hs_loi']]
        return {'msg': ('Facebook không cho máy chủ sửa: %s. Xem việc chủ cần bấm trên thẻ Hồ sơ Facebook.' % ', '.join(hong)) if hong
                else 'Đã sửa hồ sơ page. Nhật ký trước và sau nằm trên thẻ Hồ sơ Facebook.', 'hoi_ngay': True}

    def ho_so_ra(self):
        """Kết quả rà hồ sơ page cho thẻ Hồ sơ Facebook: từng mục, việc chủ cần bấm, phần máy chủ còn định sửa, nhật ký sửa gần đây."""
        with self._khoa:
            so = self._doc()
        h = so['ho_so']
        if not h:
            return None
        return {'muc': hd.ra(h, self.hotline, self.web), 'viec_chu': hd.viec_chu(h, so.get('hs_loi')), 'de_xuat': hd.can_sua(h, hd.de_xuat(h, self.hotline, self.web)),
                'nhat_ky': self._nk_hs()[-5:][::-1], 'luc': so.get('ho_so_luc', 0), 'link': h.get('link', '')}

    def binh_luan(self):
        """Bình luận trong sổ (cho phần Khách hỏi): bản chép, không giữ khoá."""
        with self._khoa:
            return [dict(b) for b in self._doc()['bl']]

    def _logo(self, page):
        """Ảnh đại diện page làm logo cho thẻ đồ họa; lỗi thì thẻ không có logo."""
        try:
            u = (self._g('/%s/picture' % page['id'], {'type': 'large', 'redirect': 'false'}).get('data') or {}).get('url') or ''
        except LoiFB:
            return
        b = self.lay(u) if u.startswith('https://') else None
        if b and (b[:8] == b'\x89PNG\r\n\x1a\n' or b[:3] == b'\xff\xd8\xff'):
            os.makedirs(self.thu_muc, exist_ok=True)
            gat.ghi_de(self._anh_p('logo.png'), b)

    def _lich_su(self, page, so, now):
        """50 bài gần nhất của page (để tính giờ vàng, làm mẫu, so trùng) và số liệu các bài máy chủ đã đăng trong 30 ngày."""
        j = self._g('/%s/posts' % page['id'], {'fields': 'id,message,created_time,permalink_url,reactions.summary(total_count).limit(0),'
                                                         'comments.summary(total_count).limit(0),shares', 'limit': '50'})
        ls = [{'id': str(x.get('id')), 'luc': _luc(x.get('created_time')), 'chu': str(x.get('message') or '')[:1500], 'link': str(x.get('permalink_url') or '')[:300],
               'so': {'cam_xuc': _tong(x.get('reactions')), 'binh_luan': _tong(x.get('comments')), 'chia_se': int((x.get('shares') or {}).get('count') or 0)}}
              for x in j.get('data') or []]
        so_bai = {}
        for b in so['bai']:
            if b.get('post_id') and now - b.get('luc_dang', 0) <= 30 * 86400:
                s = dict(next((x['so'] for x in ls if x['id'] == b['post_id']), b.get('so') or {}))
                tc = self._tiep_can(b['post_id'])
                if tc is not None:
                    s['tiep_can'] = tc
                so_bai[b['post_id']] = s
        return ls, so_bai

    def _so_reel(self, vid):
        """Số liệu một video (video_insights): lượt xem 3 giây, xem hết, tương tác. Meta đổi tên chỉ số theo loại video và theo thời gian:
        thử lần lượt, chỉ số nào không đọc được thì bỏ. {} khi không đọc được gì."""
        ra = {}
        for k, ds in (('xem_3s', ('total_video_views', 'blue_reels_play_count', 'fb_reels_total_plays')), ('xem_het', ('total_video_complete_views',)),
                      ('xem_tb', ('total_video_avg_time_watched', 'post_video_avg_time_watched')),       # B119: thời gian xem trung bình, mili giây
                      ('tuong_tac', ('post_video_social_actions', 'total_video_reactions_by_type_total'))):
            for m in ds:
                try:
                    d = self._g('/%s/video_insights' % vid, {'metric': m}).get('data') or []
                except LoiFB as e:
                    if e.het_han or e.gioi_han:
                        raise
                    continue
                v = ((d[0].get('values') or [{}])[0].get('value')) if d else None
                v = sum(x for x in v.values() if isinstance(x, int)) if isinstance(v, dict) else v
                if isinstance(v, int):
                    ra[k] = v
                    break
        return ra

    def _tin_moi(self, page, now):
        """B104: số cuộc trò chuyện mới trên Messenger của page theo ngày, 30 ngày gần đây ({'2026-12-15': 2}). Chỉ đếm, không đọc tin.
        Meta không cho đọc chỉ số này (thiếu quyền, chỉ số đã bỏ) thì {}: thẻ Reel tuần này ghi chưa đọc được."""
        try:
            d = self._g('/%s/insights' % page['id'], {'metric': 'page_messages_new_conversations_unique', 'period': 'day',
                                                       'since': str(int(now - 30 * 86400)), 'until': str(int(now))}).get('data') or []
        except LoiFB as e:
            if e.het_han or e.gioi_han:
                raise
            return {}
        ra = {}
        for v in (d[0].get('values') or []) if d else []:
            if isinstance(v.get('value'), int) and v.get('end_time'):
                ra[time.strftime('%Y-%m-%d', time.localtime(_luc(v['end_time']) - 86400))] = v['value']     # end_time là nửa đêm cuối ngày đó
        return ra

    def reel_da_dang(self, now=None, ngay=3):
        """B104: video Reel đã lên page trong `ngay` ngày gần đây, cũ trước: phần duyệt nhóm chia sẻ vào nhóm công ty.
        B109: kèm chữ của video (đề tài, câu mở, chữ bài, câu kết, lời thoại) cho bài blog ngắn đi kèm video."""
        now = now or time.time()
        with self._khoa:
            so = self._doc()
        kb = lambda b: b.get('kich_ban') if isinstance(b.get('kich_ban'), dict) else {}     # noqa: E731
        return sorted(({'ma': b['ma'], 'link': b['link'], 'tieu_de': str(b.get('tieu_de') or '')[:120], 'luc_dang': b['luc_dang'],
                        **{k: str(kb(b).get(k) or '')[:600] for k in ('de_tai', 'hook', 'chu_bai', 'ket')},
                        'thoai': [str(c.get('thoai'))[:200] for c in kb(b).get('canh') or [] if isinstance(c, dict) and c.get('thoai')][:12]} for b in so['bai']
                       if b.get('media') == 'video' and b.get('tt') == 'da-dang' and b.get('link') and 0 <= now - (b.get('luc_dang') or 0) < ngay * 86400),
                      key=lambda x: x['luc_dang'])

    def _tiep_can(self, post_id):
        """Số người tiếp cận một bài (read_insights). Meta đổi tên chỉ số theo thời gian: thử lần lượt, chỉ số nào không còn thì bỏ."""
        for m in ('post_total_media_view_unique', 'post_impressions_unique'):
            try:
                d = self._g('/%s/insights' % post_id, {'metric': m}).get('data') or []
            except LoiFB as e:
                if e.het_han or e.gioi_han:
                    raise
                continue
            for x in d:
                v = (x.get('values') or [{}])[0].get('value')
                if isinstance(v, int):
                    return v
        return None

    def _binh_luan(self, page, now):
        """Bình luận mới (14 ngày qua) trên 15 bài gần nhất của page; bỏ bình luận của chính page."""
        j = self._g('/%s/feed' % page['id'], {'fields': 'id,message,permalink_url,comments.limit(25).order(reverse_chronological)'
                                                        '{id,message,created_time,from{id},permalink_url}', 'limit': '15'})
        ra = []
        for p in j.get('data') or []:
            for c in (p.get('comments') or {}).get('data') or []:
                luc, chu = _luc(c.get('created_time')), str(c.get('message') or '').strip()
                if not chu or not ttg.MA_BL.match(str(c.get('id'))) or str((c.get('from') or {}).get('id')) == page['id'] or now - luc > 14 * 86400:
                    continue
                ra.append({'id': str(c['id']), 'chu': chu[:1000], 'luc': luc, 'link': str(c.get('permalink_url') or p.get('permalink_url') or '')[:300],
                           'bai': ttg.bo_dam(str(p.get('message') or '').split('\n')[0])[:120], 'khach_hoi': ttg.la_khach_hoi(chu), 'nhap': '', 'tt': 'moi'})
        return ra

    # ---------- thẻ ----------
    def nghi(self, tt, now):
        """Giây tới việc kế của phần này (giờ soạn, giờ đăng), để vòng của phòng thức đúng lúc."""
        ke = (tt or {}).get('ke', 0)
        if (tt or {}).get('soan') and self.media == 'video':
            return 60           # còn lượt cần soạn (lịch 7 ngày, bài ảnh cần đổi): lượt kế sau một phút, mỗi lượt một bài
        moc = [x for x in (ke, ke - self._truoc()) if ke and x > now]
        return max(60, min(moc) - now + 5) if moc else 3600

    def the(self, tt, now):
        tt = tt or {}
        if tt.get('can_noi'):
            return {'st': 'wait', 'pill': 'Cần nối lại', 'text': 'Cần nối lại Facebook', 'detail': 'Facebook: %s Làm ba bước trên màn Truyền thông.' % (tt.get('loi') or '')}
        if not tt.get('noi'):
            return {'st': 'off', 'pill': 'Chưa nối', 'text': 'Chưa nối Facebook', 'detail': 'Facebook: chưa nối. Làm ba bước trên màn Truyền thông.'}
        chi = ('Facebook %s: %d người theo dõi. Tuần này đã tự đăng %d bài, %d bài chờ giờ đăng. %d bình luận chờ trả lời (%d khách hỏi). Tự đăng %s.'
               % (tt.get('page', ''), tt.get('theo_doi', 0), tt.get('da_dang_tuan', 0), tt.get('nhap', 0), tt.get('bl_moi', 0), tt.get('khach_hoi', 0),
                  'đang tạm dừng' if tt.get('tam_dung') else 'đang bật'))
        if tt.get('bl_moi'):
            return {'st': 'wait', 'pill': 'Có bình luận', 'text': '%d bình luận Facebook chờ trả lời' % tt['bl_moi'], 'detail': chi}
        return {'st': 'ready', 'pill': '', 'text': 'Facebook: %d bài tuần này' % tt.get('da_dang_tuan', 0), 'detail': chi}

    def can_de_y(self, tt, now):
        tt, ra = tt or {}, []
        if tt.get('can_noi'):
            ra.append({'muc': VUA, 'ma': 'facebook-noi', 'text': 'Cần nối lại Facebook', 'goi_y': 'Mở màn Truyền thông, làm ba bước nối lại. Chưa nối thì máy chủ không đăng bài.'})
        if tt.get('truot'):
            ra.append({'muc': THAP, 'ma': 'facebook-truot', 'text': '%d bài Facebook không được đăng' % len(tt['truot']), 'goi_y': 'Mở màn Truyền thông xem lý do từng bài.'})
        if tt.get('khach_hoi'):
            ra.append({'muc': THAP, 'ma': 'facebook-khach', 'text': '%d khách hỏi trên Facebook chờ văn phòng' % tt['khach_hoi'], 'goi_y': 'Mở màn Truyền thông, mục Khách hỏi.'})
        return ra

    def su_kien(self, truoc, tt, now):
        ra = [('khan', BAO_HONG)] if (tt or {}).get('bao_hong') else []
        if truoc and (tt or {}).get('dang_cuoi', 0) > truoc.get('dang_cuoi', 0):
            ra.append('Máy chủ vừa tự đăng một bài lên page Facebook')
        return ra

    def bao_cao(self, tt):
        tt = tt or {}
        if not (tt.get('noi') or tt.get('can_noi')):
            return ''
        return 'Facebook: %d bài đã đăng tuần này, %d bình luận chờ trả lời, %d khách hỏi.%s' % (
            tt.get('da_dang_tuan', 0), tt.get('bl_moi', 0), tt.get('khach_hoi', 0), ' Cần nối lại Facebook.' if tt.get('can_noi') else '')

    def hen(self, tt, now):
        tt = tt or {}
        if not tt.get('noi') or tt.get('tam_dung'):
            return []
        return (['fb_dang_hen'] if tt.get('den_han') else []) + (['fb_soan_hen'] if tt.get('soan') else []) + (['fb_tl_hen'] if tt.get('tl_can') else [])

    def lenh(self, tt):
        tt = tt or {}
        return [('fb_xem', 'Xem truyền thông Facebook'), ('fb_tam_dung', 'Bật lại tự đăng Facebook' if tt.get('tam_dung') else 'Tạm dừng tự đăng Facebook'),
                ('fb_noi', 'Nối lại Facebook'), ('fb_soan', 'Soạn bài Facebook ngay'),
                ('fb_sua', 'Nhờ viết lại bài Facebook', 'Mã bài, dấu hai chấm, rồi điều cần sửa. Ví dụ: f123456: ngắn hơn, nói thêm về pin'),
                ('fb_bo', 'Bỏ bài Facebook', 'Mã bài muốn bỏ'), ('fb_anh_khac', 'Tạo ảnh khác cho bài', 'Mã bài'), ('fb_anh', 'Lấy ảnh của bài', 'Mã bài'),
                ('fb_video', 'Lấy video Reel của bài', 'Mã bài'),
                ('fb_go', 'Gỡ bài khỏi page', 'Mã bài đã đăng muốn gỡ'), ('fb_gui', 'Gửi trả lời bình luận', 'Mã bình luận, dấu hai chấm, rồi câu trả lời'),
                ('fb_bo_bl', 'Bỏ qua bình luận', 'Mã bình luận'), ('fb_nguon', 'Chọn nguồn ảnh', 'gemini, claude, muse hay the'),
                ('fb_hs_sua', 'Sửa hồ sơ page theo đề xuất'), ('fb_hs_hoan', 'Hoàn lại hồ sơ page trước lần sửa')]

    # ---------- lệnh ----------
    def lam(self, lenh, tt, gia_tri=''):
        gt = str(gia_tri or '').strip()
        if lenh == 'fb_xem':
            return {'msg': 'Đã lấy dữ liệu truyền thông.', 'fb': self.xem(tt)}
        if lenh == 'fb_tam_dung':
            with self._khoa:
                so = self._doc()
                so['tam_dung'] = not so.get('tam_dung')
                self._ghi(so)
            return {'msg': 'Đã tạm dừng tự đăng. Máy chủ không đăng bài nào tới khi bật lại.' if so['tam_dung'] else 'Đã bật lại tự đăng.', 'hoi_ngay': True}
        if lenh == 'fb_noi':
            page, loi = self.noi(ep=True)
            return {'error': loi or 'Chưa nối được Facebook.'} if loi or not page else {'msg': 'Đã nối page "%s".' % page['ten'], 'hoi_ngay': True}
        if lenh == 'fb_nguon':
            if gt not in ('the',) + tuple(self.nguon_anh):
                return {'error': 'Nguồn ảnh không có.'}
            if gt != 'the' and not self.nguon_anh[gt].co_khoa():
                return {'error': 'Chưa có khoá cho nguồn ảnh này.'}
            with self._khoa:
                so = self._doc()
                so['nguon_anh'] = gt
                self._ghi(so)
            return {'msg': 'Bài mới sẽ lấy ảnh từ %s.' % ('thẻ đồ họa' if gt == 'the' else self.nguon_anh[gt].nhan)}
        if lenh == 'fb_anh':
            return self._lay_anh(gt)
        if lenh == 'fb_video':
            return self._lay_video(gt)
        if lenh in ('fb_gui', 'fb_bo_bl'):
            return self._bl(lenh, gt)
        if lenh == 'fb_dang_hen':
            return self.dang_den_han(time.time())
        if lenh == 'fb_tl_hen':
            return self.soan_tra_loi()
        if lenh in ('fb_hs_sua', 'fb_hs_hoan'):
            return self._lenh_hs(lenh)
        if lenh in ('fb_soan', 'fb_soan_hen'):
            return self.soan(time.time(), tay=lenh == 'fb_soan')
        if lenh not in ('fb_sua', 'fb_bo', 'fb_anh_khac', 'fb_go'):
            return {'error': 'Phần Facebook không nhận lệnh đó.'}
        ma, _, them = gt.partition(':')
        ma = ma.strip()
        if not ttg.MA_BAI.match(ma):
            return {'error': 'Mã bài không đúng. Mã có dạng f và một dãy số, xem trên màn Truyền thông.'}
        with self._khoa:
            so = self._doc()
            b = next((x for x in so['bai'] if x['ma'] == ma), None)
            if not b:
                return {'error': 'Không thấy bài đó.'}
            if lenh == 'fb_bo':
                if b.get('tt') not in ('nhap', 'truot'):
                    return {'error': 'Chỉ bỏ được bài chưa đăng. Bài đã đăng thì dùng Gỡ bài.'}
                b['tt'] = 'bo'
                self._ghi(so)
                if b.get('media') == 'video':
                    self._nk_doi(ma, tt='bo')       # video bỏ không tính vào luật chống lặp
                return {'msg': 'Đã bỏ bài "%s". Lượt đăng này sẽ trống.' % b.get('tieu_de', '')[:60], 'hoi_ngay': True}
            b = dict(b)
        if lenh == 'fb_go':
            return self._go(b)
        if b.get('tt') not in ('nhap', 'truot'):
            return {'error': 'Bài này đã đăng hay đã bỏ.'}
        if lenh == 'fb_anh_khac':
            return self._anh_khac(b)
        if b.get('sua', 0) >= ttg.SUA_TOI_DA:
            return {'error': 'Bài này đã viết lại %d lần. Bỏ bài này rồi bấm Soạn bài ngay.' % ttg.SUA_TOI_DA}
        if len(them.strip()) < 4:
            return {'error': 'Ghi điều cần sửa sau dấu hai chấm.'}
        return self.soan(time.time(), sua=(b, them.strip()))

    def _lay_anh(self, ma):
        with self._khoa:
            b = next((x for x in self._doc()['bai'] if x['ma'] == ma), None)
        if not b or not (b.get('anh') or {}).get('tep'):
            return {'error': 'Bài này chưa có ảnh.'}
        try:
            with open(self._anh_p(b['anh']['tep']), 'rb') as f:
                d = f.read(6 * 1024 * 1024)
        except OSError:
            return {'error': 'Không đọc được ảnh của bài.'}
        return {'msg': 'Đã lấy ảnh.', 'anh': 'data:image/png;base64,' + base64.b64encode(d).decode(), 'ma': ma, 'tep': b['anh']['tep']}

    def _lay_video(self, ma):
        """Video Reel đã dựng, dạng data URI để xem ngay trong app (không mở trình duyệt riêng)."""
        with self._khoa:
            b = next((x for x in self._doc()['bai'] if x['ma'] == ma), None)
        vd = (b or {}).get('video') or {}
        if vd.get('tt') != 'xong' or not vd.get('tep'):
            return {'error': 'Bài này chưa có video dựng xong.'}
        try:
            with open(self._anh_p(vd['tep']), 'rb') as f:
                d = f.read(VIDEO_XEM_TOI_DA + 1)
        except OSError:
            return {'error': 'Tệp video đã được dọn (bài đăng quá 3 ngày) hay không đọc được.'}
        if len(d) > VIDEO_XEM_TOI_DA:
            return {'error': 'Video quá lớn để xem trong app.'}
        return {'msg': 'Đã lấy video.', 'video': 'data:video/mp4;base64,' + base64.b64encode(d).decode(), 'ma': ma, 'tep': vd['tep']}

    # ---------- soạn bài ----------
    def _nguon_chu(self, so):
        """Dữ kiện được phép (SỰ THẬT): hồ sơ page, bài cũ của page."""
        h = so['ho_so']
        dong = ['Tên page: ' + h.get('ten', ''), 'Giới thiệu: ' + h.get('gioi_thieu', ''), 'Mô tả: ' + h.get('mo_ta', ''), 'Điện thoại: ' + h.get('sdt', ''),
                'Email: ' + ', '.join(h.get('emails') or []), 'Website: ' + h.get('web', ''), 'Địa chỉ: ' + h.get('dia_chi', '')]
        if self.lien_he:
            dong.append('Người nghe hotline: ' + self.lien_he)
        tot = sorted(so['lich_su'], key=lambda x: -ttg.tuong_tac(x.get('so')))[:6]
        return '\n'.join(dong) + '\n\n--- Bài cũ của page ---\n' + '\n\n'.join(x['chu'][:1500] for x in tot if x.get('chu'))

    def _chan(self, so):
        sdt = self.hotline or so['ho_so'].get('sdt') or next(iter(sorted(ttg.ho_so_so(so['ho_so'])[0])), '')
        return ttg.chan_bai(sdt, self.lien_he)

    def _gan_day(self, so, now, tru=''):
        """Chữ các bài trong TRUNG_NGAY ngày qua: bài máy chủ đã đăng hay đang chờ, và bài trên page."""
        ds = [b['chu'] for b in so['bai'] if b.get('ma') != tru and b.get('chu') and b.get('tt') in ('nhap', 'da-dang', 'dang-dang')
              and now - (b.get('luc_dang') or b.get('cho_luc') or b.get('luc', 0)) < ttg.TRUNG_NGAY * 86400]
        return ds + [x['chu'] for x in so['lich_su'] if x.get('chu') and now - x.get('luc', 0) < ttg.TRUNG_NGAY * 86400]

    def _mien(self):
        return [urllib.parse.urlparse(self.web).hostname or '', 'facebook.com', 'fb.com', 'zalo.me']

    def _kiem(self, so, b, now):
        video = b.get('media') == 'video'
        chu = b.get('chu', '') + ('\n' + reels.chu_tren_man(b.get('kich_ban') or {}) if video else '')       # chữ trong video cũng qua cổng kiểm
        ly = ttg.cong_kiem(chu, b.get('giong', 'A'), b.get('anh'), self._nguon_chu(so) + '\n' + '\n'.join(self.blog()),
                           so['ho_so'], self._gan_day(so, now, tru=b.get('ma')), self._mien(), self.lien_he)
        if not video:
            return ly + (['Bài page phải là video Reel. Máy chủ đang làm lại bài này thành video.'] if self.media == 'video' else [])
        vd = b.get('video') or {}
        # Reel: chữ ngắn hay chỉ tiêu đề (chủ 14/12/2026), không theo khuôn bài ảnh dài (tiêu đề, "_____", chân Hotline); luật dấu cách, emoji xét trên chữ bài
        dinh_dang = set(ttg.kiem_dinh_dang(chu, 'A'))
        ly = [x for x in ly if x != 'Bài chưa có ảnh.' and not x.startswith('Bài dài ') and x not in dinh_dang]
        ly += [x for x in ttg.kiem_dinh_dang(b.get('chu', ''), 'A') if not x.startswith(('Đầu bài', 'Thiếu chân bài', 'Ý phải'))]
        if vd.get('tt') != 'xong' or not vd.get('tep'):
            ly.insert(0, 'Dựng video không được: %s' % vd.get('ly', '') if vd.get('tt') == 'loi' else 'Video chưa dựng xong.')
        if reels.kieu_cu(b):        # B243 (chủ 25/12/2026): mọi video page theo kiểu giấy cắt, video kiểu cũ giữ ở nháp
            ly.insert(0, 'Video kiểu cũ, không đăng nữa. ' + ('Gần giờ đăng máy chủ tự làm lại theo kiểu giấy cắt.' if (b.get('kich_ban') or {}).get('kieu') in reels.KIEU
                                                             else 'Video này làm tay nên máy chủ không làm lại được.'))
        return ly

    def soan(self, now, tay=False, sua=None):
        """MỘT lượt Claude soạn bài cho lượt đăng kế (hay viết lại bài sua = (bài, yêu cầu)), rồi làm ảnh và chạy cổng kiểm. Lượt soạn ghi lần thử
        trước khi gọi nên lượt hỏng không tự lặp."""
        if not self._page:
            return {'error': 'Chưa nối Facebook nên chưa soạn được (cần hồ sơ page làm dữ kiện).'}
        doi = None
        with self._khoa:
            so = self._doc()
            if sua:
                luot = {'luc': sua[0].get('cho_luc'), 'giong': sua[0].get('giong', 'A'), 'tru_cot': sua[0].get('tru_cot', 'kien-thuc')}
            elif not tay and self._can_doi(so, now):
                doi = self._can_doi(so, now)
                doi['doi_lan'] = doi.get('doi_lan', 0) + 1     # ghi lần thử trước khi gọi Claude: hỏng không lặp mãi
                self._ghi(so)
                doi, luot = dict(doi), {'luc': doi['cho_luc'], 'giong': 'A', 'tru_cot': doi.get('tru_cot', 'kien-thuc')}
            else:
                luot = ttg.luot_can_soan(now, self.cac_luot(so, now), so['bai'], [] if tay else so['thu'], self._truoc(), self.media == 'video')
                if not luot and tay:     # bấm tay: lượt sắp tới gần nhất chưa có bài, dù còn xa
                    co = {b.get('cho_luc') for b in so['bai'] if b.get('tt') != 'bo'}
                    co_ngay = {ttg.ngay(t) for t in co if t} if self.media == 'video' else set()     # B120: video mỗi ngày một bài
                    luot = next((x for x in self.cac_luot(so, now) if x['luc'] > now and x['luc'] not in co and ttg.ngay(x['luc']) not in co_ngay), None)
                if not luot:
                    return {'error': 'Các lượt đăng sắp tới đều đã có bài.'}
                so['thu'].append(luot['luc'])
                self._ghi(so)
        if not so['ho_so'].get('ten'):
            return {'error': 'Chưa đọc được hồ sơ page. Thử lại sau.'}
        if self.media == 'video' and (not sua or sua[0].get('media') == 'video'):
            return self._soan_reel(so, luot, now, tay, sua, doi)
        chu_de =(sua[0].get('chu_de'), sua[0].get('de_tai', '')) if sua else ttg.chon_chu_de(luot['tru_cot'], so['bai'], self.linh_vat)
        lv = self.linh_vat.lower()
        mau = [x['chu'] for x in sorted(so['lich_su'], key=lambda x: -ttg.tuong_tac(x.get('so')))
               if x.get('chu') and (not lv or (lv in x['chu'].lower()) == (luot['giong'] == 'B'))]
        gan = [ttg.bo_dam(c.split('\n')[0])[:100] for c in self._gan_day(so, now)]
        loi = ttg.loi_dan_bai(luot, chu_de[1], self._nguon_chu(so), mau, self.blog(), self.linh_vat, gan, sua=(sua[0].get('chu', ''), sua[1]) if sua else None)
        chu, loi_ai = self.nghi_ai(loi)
        if loi_ai:
            return {'error': loi_ai}
        bai, ly = ttg.doc_bai(chu, luot['giong'])
        if not bai:
            return {'error': ('Bản viết lại chưa dùng được: %s' % ly) if sua else ('Bài Claude viết chưa dùng được: %s Bấm Soạn bài ngay để thử lại.' % ly)}
        chu_bai = ttg.dinh_dang(bai, luot['giong'], self._chan(so) if luot['giong'] == 'A' else '', self.linh_vat)
        ma = sua[0]['ma'] if sua else 'f%d' % int(now * 1000)
        anh = (sua[0].get('anh') if sua else None) or self._tao_anh(ma, chu_de[0], luot['tru_cot'], bai['tieu_de'], so, 0)
        with self._khoa:
            so = self._doc()
            moi = {'tieu_de': bai['tieu_de'], 'chu': chu_bai, 'anh': anh}
            if sua:
                cu = next((x for x in so['bai'] if x['ma'] == ma), None)
                if not cu or cu.get('tt') not in ('nhap', 'truot'):
                    return {'error': 'Bài đó vừa đổi trạng thái, bản viết lại không được ghi.'}
                cu.update(moi, sua=cu.get('sua', 0) + 1, luc_sua=now, ly='', tt='nhap' if (cu.get('cho_luc') or 0) > now else cu.get('tt'))
            else:
                cu = dict(moi, ma=ma, luc=now, cho_luc=luot['luc'], giong=luot['giong'], tru_cot=luot['tru_cot'], chu_de=chu_de[0], de_tai=chu_de[1],
                          tt='nhap', sua=0, anh_lan=0, tu_dong=not tay)
                so['bai'].append(cu)
            cu['kiem'] = self._kiem(so, cu, now)
            self._ghi(so)
        them = (' Cổng kiểm chưa qua: %s' % ' '.join(cu['kiem'][:2])) if cu['kiem'] else ''
        return {'msg': '%s bài "%s", giờ đăng %s.%s' % ('Đã viết lại' if sua else 'Đã soạn', bai['tieu_de'][:60], _gio(cu['cho_luc']), them), 'hoi_ngay': True}

    # ---------- video Reel (B101) ----------
    def _sdt(self, so):
        return self.hotline or so['ho_so'].get('sdt') or next(iter(sorted(ttg.ho_so_so(so['ho_so'])[0])), '')

    def _hoi_dap(self, lr, so, nk, now):
        """B105: mỗi tuần một video hỏi đáp trả lời câu khách hay hỏi (bình luận hỏi giá, form Nhận báo giá; chưa có thì câu chung). Thay một lượt
        kiến thức không phải video y tế, nên luật 2 kiến thức : 1 vui và video y tế mỗi tuần của B102 giữ nguyên; kiểu kể, màu, nhạc vẫn theo luật."""
        if lr.get('loai') != 'kien-thuc' or lr.get('chu_de') in reels.Y_TE:
            return lr
        ds = [b for b in nk['bai'] if b.get('tt') != 'bo']
        if any(b.get('hoi_dap') and reels.tuan(b.get('luc') or 0) == reels.tuan(now) for b in ds):
            return lr
        try:
            kyd = list(self.cau_hoi() or [])
        except Exception:
            kyd = []
        cau = hd.chon_cau(hd.cau_hoi(so['bl'], kyd, now), [b['hoi_dap'] for b in ds if b.get('hoi_dap')])
        return dict(lr, chu_de='hoi-dap', de_tai=hd.de_tai(cau), hoi_dap=cau)

    def _tu_khoa_seo(self, lr, nk, now):
        """B119: mỗi tuần một video kiến thức theo một cụm từ khoá SEO của khu vực (người đang tìm thật). Thay một lượt kiến thức không phải
        y tế, không phải hỏi đáp, nên luật 2 kiến thức : 1 vui và các luật tuần khác giữ nguyên."""
        if lr.get('loai') != 'kien-thuc' or lr.get('chu_de') in reels.Y_TE or lr.get('hoi_dap'):
            return lr
        ds = [b for b in nk['bai'] if b.get('tt') != 'bo']
        if any(b.get('tu_khoa') and reels.tuan(b.get('luc') or 0) == reels.tuan(now) for b in ds):
            return lr
        try:
            cum = reels.chon_tu_khoa(self.tu_khoa() or [], [b['tu_khoa'] for b in ds if b.get('tu_khoa')])
        except Exception:
            cum = ''
        return dict(lr, chu_de='tu-khoa-seo', de_tai=reels.de_tai_seo(cum), tu_khoa=cum) if cum else lr

    def _soan_reel(self, so, luot, now, tay, sua, doi=None):
        """Kịch bản video cho lượt đăng: máy chủ chọn chủ đề, kiểu kể, phong cách theo nhật ký (luật chống nhàm), MỘT lượt Claude viết chữ vào khung,
        rồi giao luồng nền dựng. Bài nằm nháp, video "chờ dựng"; cổng kiểm chặn đăng tới khi video xong."""
        with self._khoa:
            nk = self._nk()
        if sua:
            lr = dict(sua[0].get('kich_ban') or {})
            if not lr.get('kieu') in reels.KIEU:
                return {'error': 'Bài này không có kịch bản video để viết lại.'}
        else:
            lr = reels.chon_luot(nk, now, nk.get('bat_dau'), (doi or {}).get('chu_de', ''))
            if not doi:
                lr = self._hoi_dap(lr, so, nk, now)
                lr = self._tu_khoa_seo(lr, nk, now)
        gan =[ttg.bo_dam(c.split('\n')[0])[:100] for c in self._gan_day(so, now, tru=(sua or [doi or {}])[0].get('ma', ''))]
        chu, loi_ai = self.nghi_ai(reels.loi_dan_reel(lr, self._nguon_chu(so), gan, sua=(sua[0]['kich_ban'], sua[1]) if sua else None))
        if loi_ai:
            return {'error': loi_ai}
        kb, ly = reels.doc_kich_ban(chu, lr)
        if not kb:
            return {'error': ('Bản viết lại chưa dùng được: %s' % ly) if sua else ('%s Bấm Soạn bài ngay để thử lại.' % ly)}
        ma = (sua or [doi])[0]['ma'] if sua or doi else 'f%d' % int(now * 1000)
        moi = {'tieu_de': kb['tieu_de'], 'chu': reels.chu_bai(kb, self._sdt(so)), 'media': 'video', 'kich_ban': kb, 'video': {'tt': 'cho'}, 'anh': None}
        with self._khoa:
            so = self._doc()
            if sua:
                cu = next((x for x in so['bai'] if x['ma'] == ma), None)
                if not cu or cu.get('tt') not in ('nhap', 'truot'):
                    return {'error': 'Bài đó vừa đổi trạng thái, bản viết lại không được ghi.'}
                cu.update(moi, sua=cu.get('sua', 0) + 1, luc_sua=now, ly='', tt='nhap' if (cu.get('cho_luc') or 0) > now else cu.get('tt'))
            elif doi:
                cu = next((x for x in so['bai'] if x['ma'] == ma), None)
                if not cu or cu.get('tt') != 'nhap' or (cu.get('media') == 'video' and not reels.kieu_cu(cu)):
                    return {'error': 'Bài đó vừa đổi trạng thái, video không được ghi.'}
                cu.update(moi, giong='A', tru_cot='kien-thuc' if kb['loai'] == 'kien-thuc' else 'linh-vat', chu_de=kb['chu_de'], de_tai=kb['de_tai'],
                          ly='', luc_doi=now, anh_lan=0)
            else:
                cu = dict(moi, ma=ma, luc=now, cho_luc=luot['luc'], giong='A', tru_cot='kien-thuc' if kb['loai'] == 'kien-thuc' else 'linh-vat', chu_de=kb['chu_de'], de_tai=kb['de_tai'],
                          tt='nhap', sua=0, anh_lan=0, tu_dong=not tay)
                so['bai'].append(cu)
            cu['kiem'] = self._kiem(so, cu, now)
            self._ghi(so)
            nk = self._nk()
            nk.setdefault('bat_dau', now)
            dong = next((x for x in nk['bai'] if x.get('ma') == ma), None)
            if not dong:
                dong = {'ma': ma}
                nk['bai'].append(dong)
            dong.update({k: kb.get(k) for k in ('chu_de', 'loai', 'kieu', 'mua', 'bang_mau', 'boi_canh', 'nhan_vat', 'cau_dua', 'cap', 'bien_the', 'hoi_dap', 'tu_khoa') if k not in ('hoi_dap', 'tu_khoa') or kb.get(k)},
                        nhac='%s %d' % (kb['nhac']['the_loai'], kb['nhac']['tempo']), tieu_de=kb['tieu_de'], luc=now, tt='nhap')
            if kb['cap'] not in {x.get('cap') for x in nk['cai_tien']}:
                nk['cai_tien'].append({'cap': kb['cap'], 'luc': now, 'mo_ta': reels.CAI_TIEN[kb['cap']]})
            self._ghi_nk(nk)
        self._dung_nen()
        return {'msg': '%s kịch bản video "%s" (%s), giờ đăng %s. Video đang dựng.' % ('Đã viết lại' if sua else 'Đã làm lại thành video' if doi else 'Đã soạn', kb['tieu_de'][:60],
                                                                                     reels.KIEU[kb['kieu']][0], _gio(cu['cho_luc'])), 'hoi_ngay': True}

    @staticmethod
    def _cho_dung(b):
        return b.get('media') == 'video' and b.get('tt') in ('nhap', 'truot') and (b.get('video') or {}).get('tt') in ('cho', 'dang')

    def _dung_nen(self):
        """Giao luồng nền dựng các video đang chờ; đang có luồng dựng thì thôi (mỗi lúc một video, không chặn máy chủ)."""
        if self._dang_dung.acquire(blocking=False):
            try:
                threading.Thread(target=self._dung_cho, name='dung-reel', daemon=True).start()
            except RuntimeError:
                self._dang_dung.release()

    def _dung_cho(self):
        try:
            while True:
                with self._khoa:
                    so = self._doc()
                    b = next((x for x in sorted(so['bai'], key=lambda x: x.get('cho_luc', 0)) if self._cho_dung(x)), None)
                    thu = None if b or not self._page else self._bai_thu(so)       # hết video chờ dựng: lượt thử tải lên còn thiếu (nếu có)
                    if b:
                        b['video'] = {'tt': 'dang', 'luc': time.time()}
                        self._ghi(so)
                        b = dict(b)
                if not b:
                    if thu:
                        self._thu_tai(dict(thu))
                    return
                os.makedirs(self.thu_muc, exist_ok=True)
                ra = self._anh_p('%s-%d' % (b['ma'], time.time_ns()))
                try:
                    cty = so['ho_so'].get('ten', '').split(' - ')[0].strip()        # tên page thường kèm mô tả sau " - ": thẻ cuối chỉ lấy tên
                    giay = self.dung_video(b['kich_ban'], ra, cty, self._sdt(so), logo=self._logo_bytes(), chrome=self.chrome(), web=self.web)
                    vd = {'tt': 'xong', 'tep': os.path.basename(ra) + '.mp4', 'giay': giay, 'luc': time.time()}
                    anh = {'tep': os.path.basename(ra) + '.png', 'ai': True, 'nhan': True, 'nguon': 'video', 'ghi_chu': 'Ảnh đầu video.'}
                except reels.LoiDung as e:
                    vd, anh = {'tt': 'loi', 'ly': str(e), 'luc': time.time()}, None
                except Exception as e:      # lỗi lạ của bộ dựng: bài vẫn nằm nháp có lý do, luồng không chết
                    vd, anh = {'tt': 'loi', 'ly': 'Dựng video lỗi (%s).' % type(e).__name__, 'luc': time.time()}, None
                with self._khoa:
                    so = self._doc()
                    cu = next((x for x in so['bai'] if x['ma'] == b['ma']), None)
                    if cu and cu.get('kich_ban') == b['kich_ban'] and (cu.get('video') or {}).get('tt') == 'dang':
                        cu.update(video=vd, anh=anh, ly='' if anh else 'Dựng video không được: %s Bài giữ ở nháp.' % vd['ly'])
                        cu['kiem'] = self._kiem(so, cu, time.time())
                        self._ghi(so)
                    elif anh:       # bài đã bỏ hay viết lại trong lúc dựng: video này không dùng
                        for duoi in ('.mp4', '.png'):
                            try:
                                os.remove(ra + duoi)
                            except OSError:
                                pass
        finally:
            self._dang_dung.release()

    def _bai_thu(self, so):
        """Bài có video dựng xong để thử tải lên, khi còn cần thử: chưa thử được, mỗi mã Facebook (tệp mã) tối đa 3 lần, cách nhau từ một giờ.
        Mã mới (chủ nối lại Facebook) thì thử lại từ đầu. None nếu không cần thử."""
        t = so.get('thu_tai') or {}
        if t.get('kq') == 'ok' or (t.get('moc') == self._moc and (t.get('lan', 0) >= 3 or time.time() - t.get('luc', 0) < 3600)):
            return None
        return next((x for x in so['bai'] if x.get('media') == 'video' and x.get('tt') == 'nhap' and (x.get('video') or {}).get('tt') == 'xong'
                     and os.path.isfile(self._anh_p(x['video']['tep']))), None)

    def _thu_tai(self, bai):
        """Thử đường đăng video thật một lần, không công khai (B103): tải video vừa dựng lên dạng Reel NHÁP, không được thì video thường
        không đăng (published=false), rồi xoá ngay bản thử. Kết quả ghi vào sổ, hiện trên màn Truyền thông."""
        kq, self._buoc_thu = {'luc': time.time(), 'lan': 0, 'moc': self._moc}, []
        try:
            vid, cach = self._dang_reel(bai, nhap=True)
            kq.update(kq='ok', kieu=cach, ly='')
            try:
                self._g('/' + vid, phuong='DELETE')
                kq['xoa'] = True
            except LoiFB as e:
                kq.update(xoa=False, ly='Tải lên được nhưng chưa xoá được bản thử: %s' % e.chu)
        except OSError:
            kq.update(kq='loi', ly='Không đọc được tệp video.')
        except LoiFB as e:
            self._buoc_thu.append(('Video thường', e))
            kq.update(kq='loi', ly=' '.join('%s: %s (mã lỗi %d).' % (ten, x.chu.rstrip('.'), x.ma) for ten, x in self._buoc_thu))
        with self._khoa:
            so = self._doc()
            cu = so.get('thu_tai') or {}
            kq['lan'] = (cu.get('lan', 0) if cu.get('moc') == self._moc else 0) + 1
            so['thu_tai'] = kq
            self._ghi(so)

    def _dang_reel(self, bai, nhap=False):
        """Tải video lên page dạng Reel: start, gửi tệp tới rupload.facebook.com, finish (đăng luôn). Bước start Meta không cho (page chưa mở Reel,
        ứng dụng thiếu quyền) thì đăng video thường qua /videos. Trả (mã video, 'reel' hay 'video'). nhap: Reel nháp, video không đăng (chỉ để thử)."""
        with open(self._anh_p(bai['video']['tep']), 'rb') as f:
            du_lieu = f.read()
        pid = self._page['id']
        try:
            j = self._g('/%s/video_reels' % pid, phuong='POST', truong={'upload_phase': 'start'})
        except LoiFB as e:
            if e.het_han or e.gioi_han or not e.ma:
                raise
            if nhap:
                self._buoc_thu.append(('Reel', e))
            j = {}
        vid = str(j.get('video_id') or '')
        if re.fullmatch(r'\d{1,30}', vid):
            try:
                self.g.tai_len(self._page['ma'], j.get('upload_url'), du_lieu)
                k = self._g('/%s/video_reels' % pid, phuong='POST', truong={'upload_phase': 'finish', 'video_id': vid,
                                                                               'video_state': 'DRAFT' if nhap else 'PUBLISHED', 'description': bai['chu']})
                if not k.get('success'):
                    raise LoiFB('Facebook trả lời lạ ở bước đăng Reel.')
                return vid, 'reel'
            except LoiFB as e:
                if not nhap or e.het_han or e.gioi_han:
                    raise
                self._buoc_thu.append(('Reel nháp', e))
                try:            # thử nháp hỏng giữa chừng: xoá bản dở, rồi thử đường video không đăng
                    self._g('/' + vid, phuong='DELETE')
                except LoiFB:
                    pass
        j = self._g('/%s/videos' % pid, phuong='POST', truong={'description': bai['chu'], 'published': 'false' if nhap else 'true'}, tep=('video.mp4', du_lieu))
        vid = str(j.get('id') or '')
        if not re.fullmatch(r'\d{1,30}', vid):
            raise LoiFB('Facebook trả lời lạ, không có mã video.')
        return vid, 'video'

    # ---------- ảnh ----------
    def chon_nguon(self, so):
        """Nguồn ảnh đầu tiên cho bài mới: nguồn chủ chọn nếu còn khoá, không thì nguồn đầu có khoá (Gemini, rồi Claude vẽ), không có thì thẻ đồ họa;
        chạm ANH_AI_THANG ảnh AI trong tháng thì thẻ đồ họa."""
        if so['anh_thang'].get(time.strftime('%Y-%m'), 0) >= ttg.ANH_AI_THANG:
            return 'the'
        c = so.get('nguon_anh')
        if c == 'the' or (c in self.nguon_anh and self.nguon_anh[c].co_khoa()):
            return c
        return next((m for m, n in self.nguon_anh.items() if n.co_khoa()), 'the')

    def _tao_anh(self, ma, chu_de, tru_cot, tieu, so, bien, moi=False):
        """Ảnh cho một bài: ảnh AI (dùng lại ảnh cùng đề tài chưa dùng trong 60 ngày, không thì gọi đúng một lần; moi: luôn gọi ảnh mới) gắn chữ
        "Ảnh minh họa", không được thì thẻ đồ họa (bien: màu nền). Trả {'tep', 'ai', 'nhan', 'nguon', 'ghi_chu'} hay None khi không dựng được ảnh nào."""
        os.makedirs(self.thu_muc, exist_ok=True)
        nguon, ghi_chu, now = self.chon_nguon(so), '', time.time()
        if nguon != 'the' and bien == 0:
            cu = None if moi else next((k for k in reversed(so['kho_anh']) if k.get('chu_de') == chu_de and now - max(k.get('dung') or [0]) > ttg.TRUNG_NGAY * 86400
                                        and os.path.isfile(self._anh_p(k.get('tep', '')))), None)
            raw, loi = None, []
            if cu:
                with open(self._anh_p(cu['tep']), 'rb') as f:
                    raw = (f.read(), cu.get('mime', 'image/png'))
            else:       # nguồn đầu lỗi (Gemini đòi trả tiền...) thì thử nguồn kế (Claude vẽ); hết nguồn mới về thẻ đồ họa
                for m in [nguon] + [m for m, n in self.nguon_anh.items() if m != nguon and n.co_khoa()]:
                    try:
                        raw = self.nguon_anh[m].tao(ttg.loi_svg(chu_de, tieu) if m == ClaudeVe.ma else ttg.loi_anh(chu_de, tru_cot))
                        nguon = m
                        break
                    except LoiAnh as e:
                        loi.append(str(e))
                ghi_chu = ' '.join(loi)
            if raw:
                mime = raw[1] if raw[1] in ('image/png', 'image/jpeg', 'image/webp', 'image/svg+xml') else 'image/png'
                svg = mime == 'image/svg+xml'       # ảnh Claude vẽ: khổ vuông, gắn logo ở góc
                kho = ttg.SVG_KHO if svg else (ttg.RONG, ttg.CAO)
                png = self.chup(ttg.anh_ai_html('data:%s;base64,%s' % (mime, base64.b64encode(raw[0]).decode()), self._logo_uri() if svg else '', kho), kho)
                with self._khoa:
                    so2 = self._doc()
                    if not cu:      # ảnh mới gọi: đếm vào tháng và cất để dùng lại
                        k = time.strftime('%Y-%m')
                        so2['anh_thang'][k] = so2['anh_thang'].get(k, 0) + 1
                        cu = {'tep': 'ai-%s-%d.bin' % (re.sub(r'[^a-z0-9\-]', '', chu_de or 'chung'), time.time_ns()), 'chu_de': chu_de, 'mime': mime, 'luc': now, 'dung': [],
                              'nguon': nguon}
                        gat.ghi_de(self._anh_p(cu['tep']), raw[0])
                        so2['kho_anh'].append(cu)
                    for k in so2['kho_anh']:
                        if k.get('tep') == cu['tep']:
                            k['dung'] = (k.get('dung') or [])[-5:] + [now]
                    self._ghi(so2)
                if png:
                    ten = '%s-%d.png' % (ma, time.time_ns())
                    gat.ghi_de(self._anh_p(ten), png)
                    return {'tep': ten, 'ai': True, 'nhan': True, 'nguon': cu.get('nguon', nguon), 'ghi_chu': ''}
                ghi_chu = 'Không dựng được ảnh trên máy host.'
        png = self.chup(ttg.the_html(tieu, ttg.TEN_TRU_COT.get(tru_cot, ''), self._chan(so), urllib.parse.urlparse(self.web).hostname or '', self.mau, self._logo_uri(), bien))
        if not png:
            return None
        ten = '%s-%d.png' % (ma, time.time_ns())
        gat.ghi_de(self._anh_p(ten), png)
        return {'tep': ten, 'ai': False, 'nhan': False, 'nguon': 'the', 'ghi_chu': ghi_chu}

    def _logo_bytes(self):
        """logo-goc.jpg (logo gốc chủ đưa, đặt tay trong thư mục ảnh) nếu có, không thì logo.png lấy từ page; b'' khi không có."""
        for ten in ('logo-goc.jpg', 'logo.png'):
            try:
                with open(self._anh_p(ten), 'rb') as f:
                    return f.read(2 * 1024 * 1024)
            except OSError:
                pass
        return b''

    def _logo_uri(self):
        d = self._logo_bytes()
        return 'data:image/%s;base64,%s' % ('png' if d[:4] == b'\x89PNG' else 'jpeg', base64.b64encode(d).decode()) if d else ''

    def _anh_khac(self, b):
        """Nút Tạo ảnh khác (tối đa ANH_KHAC_TOI_DA lần một bài): nguồn AI thì gọi một ảnh mới, thẻ đồ họa thì đổi màu nền."""
        if b.get('anh_lan', 0) >= ttg.ANH_KHAC_TOI_DA:
            return {'error': 'Bài này đã tạo ảnh khác %d lần.' % ttg.ANH_KHAC_TOI_DA}
        if b.get('media') == 'video':       # video: dựng lại với bảng màu kế tiếp, cùng kịch bản
            with self._khoa:
                so = self._doc()
                cu = next((x for x in so['bai'] if x['ma'] == b['ma']), None)
                if not cu or cu.get('tt') not in ('nhap', 'truot'):
                    return {'error': 'Bài đó vừa đổi trạng thái.'}
                if (cu.get('video') or {}).get('tt') == 'dang':
                    return {'error': 'Video của bài này đang dựng. Chờ dựng xong rồi bấm lại.'}
                if not reels.dung_duoc(cu.get('kich_ban') or {}):     # B115: video làm tay, dựng lại thì mất video đang có. B243: kiểu cũ cũng vậy
                    return {'error': 'Video kiểu cũ không dựng lại được. Bấm Nhờ viết lại để làm theo kiểu giấy cắt.' if reels.kieu_cu(cu)
                            and (cu.get('kich_ban') or {}).get('kieu') in reels.KIEU else 'Video này làm tay nên máy chủ không dựng lại được. Muốn đổi thì bấm Nhờ viết lại.'}
                ds = list(reels.BANG_MAU)
                mau = ds[(ds.index(cu['kich_ban'].get('bang_mau')) + 1) % len(ds)] if cu['kich_ban'].get('bang_mau') in ds else ds[0]
                cu.update(kich_ban=dict(cu['kich_ban'], bang_mau=mau), video={'tt': 'cho'}, anh=None, anh_lan=b.get('anh_lan', 0) + 1, ly='')
                cu['kiem'] = self._kiem(so, cu, time.time())
                self._ghi(so)
                self._nk_doi(b['ma'], bang_mau=mau)
            self._dung_nen()
            return {'msg': 'Đang dựng lại video, giọng đọc mới (lần %d trên %d).' % (cu['anh_lan'], ttg.ANH_KHAC_TOI_DA), 'hoi_ngay': True}
        with self._khoa:
            so = self._doc()
        lan = b.get('anh_lan', 0) + 1
        anh = None
        if self.chon_nguon(so) != 'the':
            anh = self._tao_anh(b['ma'], b.get('chu_de', ''), b.get('tru_cot', ''), b.get('tieu_de', ''), so, 0, moi=True)
        if not anh or not anh.get('ai'):
            the = self._tao_anh(b['ma'], b.get('chu_de', ''), b.get('tru_cot', ''), b.get('tieu_de', ''), dict(so, nguon_anh='the', anh_thang={}), lan)
            anh = dict(the, ghi_chu=(anh or {}).get('ghi_chu', '')) if the else anh       # giữ lý do nguồn AI lỗi
        if not anh:
            return {'error': 'Không dựng được ảnh trên máy host.'}
        with self._khoa:
            so = self._doc()
            cu = next((x for x in so['bai'] if x['ma'] == b['ma']), None)
            if not cu or cu.get('tt') not in ('nhap', 'truot'):
                return {'error': 'Bài đó vừa đổi trạng thái.'}
            cu.update(anh=anh, anh_lan=lan)
            cu['kiem'] = self._kiem(so, cu, time.time())
            self._ghi(so)
        return {'msg': 'Đã tạo ảnh khác (lần %d trên %d).' % (lan, ttg.ANH_KHAC_TOI_DA), 'hoi_ngay': True}

    # ---------- đăng, gỡ ----------
    def dang_den_han(self, now):
        """Đăng bài đã tới giờ: lỡ giờ quá QUA_GIO, quá hạn mức ngày hay tuần, cổng kiểm trượt thì không đăng và ghi lý do. Mỗi lần gọi tối đa một bài."""
        with self._khoa:
            so = self._doc()
            if so.get('tam_dung') or not self._page:
                return {'msg': 'Tự đăng đang tạm dừng hay chưa nối Facebook.'}
            b = next((x for x in sorted(so['bai'], key=lambda x: x.get('cho_luc', 0)) if x.get('tt') == 'nhap' and x.get('cho_luc', now + 1) <= now), None)
            if not b:
                return {'msg': 'Không có bài nào tới giờ.'}
            ok, ly = ttg.duoc_dang(now, so['bai'], self._tuan())
            b['kiem'] = self._kiem(so, b, now)
            ly = 'Lỡ giờ đăng quá %d giờ.' % (ttg.QUA_GIO // 3600) if now - b['cho_luc'] > ttg.QUA_GIO else ly if not ok else ' '.join(b['kiem'])
            if not ok and not b['kiem'] and b.get('media') == 'video' and now - b['cho_luc'] <= ttg.QUA_GIO:     # B120: video xong mà đã đăng đủ thì dời, không bỏ
                moi, vi = self._doi_ngay(so, b, now)
                if moi:
                    b.update(cho_luc=moi, ly='')
                    self._ghi(so)
                    return {'msg': '%s Video "%s" dời sang %s.' % (ly, b.get('tieu_de', '')[:60], _gio(moi))}
                ly = '%s %s' % (ly, vi)
            if ly:
                b.update(tt='truot', ly=ly)
                self._ghi(so)
                return {'error': 'Bài "%s" không được đăng: %s' % (b.get('tieu_de', '')[:60], ly)}
            b.update(tt='dang-dang', dang_boi=self._phien)      # giữ chỗ: lần gọi khác không đăng trùng
            self._ghi(so)
            bai = dict(b)
        ro = True           # False: chưa chắc Facebook đã nhận hay chưa (đứt mạng giữa chừng, trả lời lạ)
        video, dang = bai.get('media') == 'video', {}
        try:
            if video:
                vid, cach = self._dang_reel(bai)
                pid, loi = vid, ''
                dang = {'video_id': vid, 'dang_kieu': cach,
                        'link': ('https://www.facebook.com/reel/%s' if cach == 'reel' else 'https://www.facebook.com/watch/?v=%s') % vid}
            else:
                with open(self._anh_p(bai['anh']['tep']), 'rb') as f:
                    anh = f.read()
                j = self._g('/%s/photos' % self._page['id'], phuong='POST', truong={'message': bai['chu'], 'published': 'true'}, tep=('anh.png', anh))
                pid = str(j.get('post_id') or '')
                ro = bool(ttg.MA_BL.match(pid))
                pid, loi = (pid, '') if ro else ('', 'Facebook trả lời lạ, không có mã bài.')
                dang = {'post_id': pid, 'link': 'https://www.facebook.com/' + pid}
        except OSError:
            pid, loi = '', 'Không đọc được %s của bài.' % ('video' if video else 'ảnh')
        except LoiFB as e:
            pid, loi, ro = '', e.chu, bool(e.ma)
        with self._khoa:
            so = self._doc()
            b = next((x for x in so['bai'] if x['ma'] == bai['ma']), None)
            if b:
                if video:
                    self._nk_doi(b['ma'], tt='da-dang' if pid else 'truot' if ro else 'khong-ro', luc_dang=time.time())
                if pid:
                    b.update(dang, tt='da-dang', luc_dang=time.time())
                    for x in so['bai']:         # thư mục ảnh được sao lưu: tệp video bài đã xong quá 3 ngày thì xoá, giữ ảnh đầu video
                        vd = x.get('video') or {}
                        if vd.get('tep') and x.get('tt') in ('da-dang', 'go', 'bo') and now - (x.get('luc_dang') or x.get('luc') or now) > 3 * 86400:
                            try:
                                os.remove(self._anh_p(vd.pop('tep')))
                            except OSError:
                                pass
                elif ro:
                    b.update(tt='truot', ly='Facebook không nhận bài: ' + loi)
                else:           # tính vào hạn mức ngày, tuần; không tự đăng lại
                    b.update(tt='khong-ro', luc_dang=time.time(), ly=loi + ' Mở page xem bài đã lên chưa; nếu lên rồi thì gỡ hay giữ ngay trên Facebook.')
                self._ghi(so)
        return {'msg': 'Đã đăng bài "%s" lên page.' % bai.get('tieu_de', '')[:60], 'hoi_ngay': True} if pid else {'error': 'Đăng bài không được: ' + loi}

    def _go(self, b):
        ma_fb = b.get('post_id') or b.get('video_id')
        if b.get('tt') != 'da-dang' or not ma_fb:
            return {'error': 'Chỉ gỡ được bài đã đăng.'}
        if not self._page:
            return {'error': 'Chưa nối Facebook.'}
        try:
            self._g('/' + ma_fb, phuong='DELETE')
        except LoiFB as e:
            return {'error': 'Facebook không gỡ được bài: ' + e.chu}
        with self._khoa:
            so = self._doc()
            for x in so['bai']:
                if x['ma'] == b['ma']:
                    x.update(tt='go', luc_go=time.time())
            self._ghi(so)
            if b.get('media') == 'video':
                self._nk_doi(b['ma'], tt='go')
        return {'msg': 'Đã gỡ bài "%s" khỏi page.' % b.get('tieu_de', '')[:60], 'hoi_ngay': True}

    # ---------- bình luận ----------
    def soan_tra_loi(self):
        """MỘT lượt Claude soạn sẵn câu trả lời cho tối đa TRA_LOI_MOI_LUOT bình luận mới. Ghi lần thử trước khi gọi: hỏng không lặp."""
        with self._khoa:
            so = self._doc()
            ds = [b for b in so['bl'] if b.get('tt') == 'moi' and not b.get('nhap') and not b.get('tl_thu')][:ttg.TRA_LOI_MOI_LUOT]
            if not ds:
                return {'msg': 'Không có bình luận mới.'}
            for b in ds:
                b['tl_thu'] = time.time()
            self._ghi(so)
        chu, loi = self.nghi_ai(hd.them_dan(ttg.loi_dan_tra_loi(ds, self._nguon_chu(so), self._chan(so)), self.dan_tl()))
        if loi:
            return {'error': loi}
        tl = ttg.doc_tra_loi(chu, {b['id'] for b in ds})
        with self._khoa:
            so = self._doc()
            for b in so['bl']:
                if b['id'] in tl:
                    b['nhap'], kh = tl[b['id']]
                    b['khach_hoi'] = bool(b.get('khach_hoi') or kh)
            self._ghi(so)
        return {'msg': 'Đã soạn sẵn %d câu trả lời.' % len(tl), 'hoi_ngay': True}

    def _bl(self, lenh, gt):
        ma, _, chu = gt.partition(':')
        ma, chu = ma.strip(), chu.strip()
        if not ttg.MA_BL.match(ma):
            return {'error': 'Mã bình luận không đúng.'}
        with self._khoa:
            so = self._doc()
            b = next((x for x in so['bl'] if x['id'] == ma), None)
            if not b:
                return {'error': 'Không thấy bình luận đó.'}
            if b.get('tt') != 'moi':
                return {'error': 'Bình luận này đã xử lý rồi.'}
            if lenh == 'fb_bo_bl':
                b['tt'] = 'bo'
                self._ghi(so)
                return {'msg': 'Đã bỏ qua bình luận.', 'hoi_ngay': True}
            ly = ttg.kiem_tra_loi(chu, so['ho_so'], self._mien())
        if ly:
            return {'error': ly}
        if not self._page:
            return {'error': 'Chưa nối Facebook.'}
        try:
            self._g('/%s/comments' % ma, phuong='POST', truong={'message': chu})
        except LoiFB as e:
            return {'error': 'Facebook không nhận câu trả lời: ' + e.chu}
        with self._khoa:
            so = self._doc()
            for x in so['bl']:
                if x['id'] == ma:
                    x.update(tt='da-gui', tra_loi=chu, luc_gui=time.time())
            self._ghi(so)
        return {'msg': 'Đã gửi câu trả lời.', 'hoi_ngay': True}

    # ---------- màn Truyền thông ----------
    def xem(self, tt):
        """Dữ liệu cho màn Truyền thông. Chữ bài và bình luận chỉ đi qua lệnh này (trang có đăng nhập), không vào /api/state."""
        tt, now = tt or {}, time.time()
        with self._khoa:
            so = self._doc()

        def bai(b):
            r = {k: b.get(k) for k in ('ma', 'cho_luc', 'luc', 'giong', 'tru_cot', 'de_tai', 'tieu_de', 'chu', 'tt', 'ly', 'kiem', 'link', 'luc_dang', 'so', 'sua', 'anh_lan')}
            r['anh'] = {k: (b.get('anh') or {}).get(k) for k in ('tep', 'ai', 'nguon', 'ghi_chu')}
            if b.get('media') == 'video':       # tình trạng dựng đi trong ghi chú ảnh; video xem trong app qua lệnh fb_video
                vd, kb = b.get('video') or {}, b.get('kich_ban') or {}
                r['anh']['ghi_chu'] = 'Video Reel %s, kiểu kể %s. %s' % (
                    kb.get('chu_de', ''), reels.KIEU.get(kb.get('kieu'), ('',))[0],
                    {'cho': 'Chờ dựng.', 'dang': 'Đang dựng.', 'xong': 'Đã dựng xong, dài %s giây.' % vd.get('giay', '')}.get(vd.get('tt'), 'Dựng không được: %s' % vd.get('ly', '')))
                r['video_tt'] = vd.get('tt', '')
            r['tt_chu'] = TT_CHU.get(b.get('tt'), '')
            return r

        def bl(b):
            return {k: b.get(k) for k in ('id', 'chu', 'luc', 'link', 'bai', 'khach_hoi', 'nhap', 'tt', 'tra_loi', 'luc_gui')}
        cho = sorted((b for b in so['bai'] if b.get('tt') in ('nhap', 'truot', 'dang-dang', 'khong-ro')), key=lambda b: b.get('cho_luc', 0))
        xong = [b for b in so['bai'] if b.get('tt') in ('da-dang', 'go', 'bo')][:20]
        ls = [{'luc': x.get('luc'), 'tuong_tac': ttg.tuong_tac(x.get('so'))} for x in so['lich_su']]
        co = {b.get('cho_luc') for b in so['bai'] if b.get('tt') != 'bo'}
        return {'noi': bool(tt.get('noi')), 'can_noi': bool(tt.get('can_noi')), 'loi': tt.get('loi', ''), 'buoc': list(BUOC_NOI),
                'page': {'ten': tt.get('page', ''), 'theo_doi': tt.get('theo_doi', 0), 'link': so['ho_so'].get('link', '')}, 'tam_dung': bool(so.get('tam_dung')),
                'cho': [bai(b) for b in cho], 'xong': [bai(b) for b in xong], 'bl': [bl(b) for b in so['bl'] if b.get('tt') == 'moi'],
                'khach_hoi': [bl(b) for b in so['bl'] if b.get('khach_hoi')][:50], 'nhan_tin': NHAN_TIN, 'tuan': ttg.tom_tat_tuan(so['bai'], now),
                'gio_vang': [gio_chu(g) for g in ([self._gio_reel()] if self.media == 'video' else ttg.gio_vang(ls))],
                'lich': [dict(x, co=x['luc'] in co or (self.media == 'video' and ttg.ngay(x['luc']) in {ttg.ngay(t) for t in co if t})) for x in self.cac_luot(so, now) if x['luc'] > now][:7 if self.media == 'video' else 4],
                'nguon_anh': {'chon': self.chon_nguon(so), 'co': [{'ma': 'the', 'nhan': 'Thẻ đồ họa', 'co_khoa': True}] +
                              [{'ma': m, 'nhan': n.nhan, 'co_khoa': n.co_khoa()} for m, n in self.nguon_anh.items()],
                              'thang': so['anh_thang'].get(time.strftime('%Y-%m'), 0), 'tran': ttg.ANH_AI_THANG},
                'nhom': [u for u in self.nhom if re.match(r'https://(?:www\.|m\.)?facebook\.com/groups/[\w.\-]+/?$', str(u))],
                'gioi_han': {'ngay': ttg.TOI_DA_NGAY, 'tuan': self._tuan()}, 'video': self.media == 'video',
                'thu_tai': {k: so['thu_tai'].get(k) for k in ('luc', 'kq', 'kieu', 'ly', 'xoa')} if so.get('thu_tai') else None, 'linh_vat': self.linh_vat,
                'reel_tuan': self._reel_tuan(so, now) if self.media == 'video' else None}

    def _reel_tuan(self, so, now):
        """Thẻ Reel tuần này kèm bộ hiệu ứng (B119): dòng mô tả bậc mới nhất và bài có ảnh đầu video của video đầu tiên dùng bậc đó (khung mẫu)."""
        nk = self._nk()
        r = reels.bang_tuan(nk, now)
        hu = reels.bo_hieu_ung(nk)
        mau = next((b for b in sorted(so['bai'], key=lambda b: b.get('luc', 0)) if b.get('media') == 'video' and (b.get('kich_ban') or {}).get('cap') == hu['cap']
                    and (b.get('anh') or {}).get('tep') and (b.get('video') or {}).get('tt') == 'xong'), None)
        r['hieu_ung'] = dict(hu, ma=mau['ma'] if mau else '', tep=mau['anh']['tep'] if mau else '')
        return r

