# -*- coding: utf-8 -*-
"""Bộ chuyển Chrome cho việc duyệt bài nhóm Facebook (B96): một Chrome riêng trên máy host, hồ sơ riêng ngoài kho, điều khiển qua DevTools ở 127.0.0.1.

- Chrome chạy thật (không headless: Facebook bắt xác minh với Chrome headless) nhưng cửa sổ nằm ngoài màn hình. Hồ sơ cố định, không xoá: phiên
  đăng nhập giữ qua các lượt. Một Chrome, một thẻ; đóng kết nối không đóng Chrome.
- Lượt đọc gặp trang đăng nhập (ô mật khẩu, /login, /checkpoint) là dừng, không đọc gì trên trang đó. Chủ đăng nhập qua ô Đăng nhập Facebook trên
  màn Host (DangNhap): máy chủ chỉ chụp thẻ đó cho chủ xem và chuyển cú bấm, chữ chủ gõ vào; không lưu, không ghi, không đưa cho Claude; chỉ ở trang
  đăng nhập, xác minh của facebook.com.
- Chỉ đi tới trang Bài viết đang chờ của đúng nhóm đã cài; trước mỗi cú bấm kiểm lại địa chỉ, tên tác giả, 40 ký tự đầu của bài cùng khung với nút,
  nút đúng chữ Duyệt/Từ chối và không bị gì che. Hộp thoại xác nhận lạ, có chữ xoá, gỡ, hoàn tác, chặn: bấm Esc rồi dừng.
- WebSocket tối thiểu bằng thư viện chuẩn (như tests/khung.py)."""
import base64
import json
import os
import random
import socket
import subprocess
import time
import urllib.parse
import urllib.request

from . import duyet_nhom as dn
from . import tuyen_dung as td

GOC = 'https://www.facebook.com'
ANH_TOI_DA = 4 * 1024 * 1024
FB_MAY = ('facebook.com', 'www.facebook.com', 'm.facebook.com', 'web.facebook.com')
DN_DUONG = ('/login', '/checkpoint', '/two_step_verification', '/two_factor', '/auth_platform', '/device-based')
# Cửa sổ ngoài màn hình vẫn phải vẽ: Windows coi nó bị che thì Chrome ngừng vẽ, chụp hình treo.
CO_AN = ['--window-position=-32000,-32000', '--window-size=1280,900', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding',
         '--disable-background-timer-throttling', '--disable-features=CalculateNativeWinOcclusion']
PHIM = {'Enter': 13, 'Backspace': 8, 'Tab': 9, 'Delete': 46, 'ArrowLeft': 37, 'ArrowRight': 39}


def loai_trang(url, mk, goc=GOC):
    """'ngoai' (không phải facebook.com), 'dang-nhap' (trang đăng nhập, xác minh, hay còn ô mật khẩu) hay 'xong' (đã vào Facebook)."""
    u, g = urllib.parse.urlsplit(str(url or '')), urllib.parse.urlsplit(goc)
    may = set(FB_MAY) if g.hostname in FB_MAY else {g.hostname}
    if u.scheme != g.scheme or u.hostname not in may:
        return 'ngoai'
    return 'dang-nhap' if mk or u.path.startswith(DN_DUONG) else 'xong'


def xet_trang(c, goc):
    """(loại trang, JS_TRANG) của thẻ đang mở. 'xong' cần thêm cookie c_user: chưa có thì vẫn là chưa đăng nhập."""
    t = c.jj(JS_TRANG) or {}
    k = loai_trang(t.get('url'), t.get('mk'), goc)
    return ('dang-nhap' if k == 'xong' and not c.co_phien(goc) else k), t


def _an_taskbar():
    """Bỏ cửa sổ Chrome riêng khỏi thanh tác vụ và Alt+Tab: chủ bấm vào là Windows thu nhỏ (Chrome ngừng vẽ) hay kéo cửa sổ ra màn hình.
    Nhận ra cửa sổ theo chỗ ve_an vừa đặt (-32000, -32000, 1280x900, không thu nhỏ): cả Chrome do bản cũ mở cũng được giấu."""
    if os.name != 'nt':
        return 0
    import ctypes
    from ctypes import wintypes
    u, hs = ctypes.windll.user32, []

    def cb(h, _):
        r, lop = wintypes.RECT(), ctypes.create_unicode_buffer(32)
        u.GetWindowRect(h, ctypes.byref(r))
        u.GetClassNameW(h, lop, 32)
        if (u.IsWindowVisible(h) and not u.IsIconic(h) and lop.value == 'Chrome_WidgetWin_1' and (r.left, r.top, r.right - r.left, r.bottom - r.top) == (-32000, -32000, 1280, 900)
                and not u.GetWindowLongW(h, -20) & 0x80):               # GWL_EXSTYLE chưa có WS_EX_TOOLWINDOW
            hs.append(h)
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    for h in hs:
        ex = u.GetWindowLongW(h, -20)
        u.ShowWindow(h, 0)                                              # ẩn rồi hiện lại thì thanh tác vụ mới cập nhật
        u.SetWindowLongW(h, -20, (ex | 0x80) & ~0x40000)                # thêm WS_EX_TOOLWINDOW, bỏ WS_EX_APPWINDOW
        u.ShowWindow(h, 4)                                              # SW_SHOWNOACTIVATE
    return len(hs)


class LoiChrome(Exception):
    pass


class ChanFB(LoiChrome):
    """B126: Facebook báo chặn, spam hay hết hạn mức khi đăng."""


class TrungKhung(LoiChrome):
    """B217: hai khung bài cùng tác giả, cùng chữ đầu (người đăng gửi hai bài y hệt): không biết bấm khung nào, không bấm."""


class ConCho(LoiChrome):
    """B218: bấm xong mà trang vẫn còn một khung cùng tác giả, cùng chữ đầu. Facebook chỉ giữ vài bài gần màn hình nên bài y hệt nằm ngoài trang
    lúc kiểm (JS_NUT thấy đúng một khung) có thể hiện vào chỗ bài vừa bấm."""


def tim_chrome():
    """Chrome trước (chủ dặn), không có thì Edge."""
    for duoi in (r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe'):
        for goc in (os.environ.get('ProgramFiles', ''), os.environ.get('ProgramFiles(x86)', ''), os.environ.get('LOCALAPPDATA', '')):
            p = os.path.join(goc, duoi)
            if goc and os.path.isfile(p):
                return p
    return ''


def tai_fbcdn(url):
    """Tải một ảnh của bài từ máy chủ ảnh công khai của Facebook (không gửi cookie). Địa chỉ khác thì bỏ."""
    u = urllib.parse.urlsplit(str(url))
    if u.scheme != 'https' or not (u.hostname or '').endswith('.fbcdn.net'):
        return None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as r:
            b = r.read(ANH_TOI_DA + 1)
        return b if len(b) <= ANH_TOI_DA and b[:3] in (b'\xff\xd8\xff', b'\x89PN', b'RIF', b'GIF') else None
    except Exception:
        return None


class _Ws:
    def __init__(self, url, het_gio=60):
        u = urllib.parse.urlsplit(url)
        if u.hostname not in ('127.0.0.1', 'localhost'):
            raise LoiChrome('DevTools không ở máy này')
        self.s = socket.create_connection(('127.0.0.1', u.port), timeout=het_gio)
        self.s.sendall(('GET %s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\n'
                        'Sec-WebSocket-Version: 13\r\n\r\n' % (u.path, u.port, base64.b64encode(os.urandom(16)).decode())).encode())
        dau = b''
        while b'\r\n\r\n' not in dau:
            c = self.s.recv(4096)
            if not c:
                raise LoiChrome('DevTools đóng kết nối')
            dau += c
        if b' 101 ' not in dau.split(b'\r\n', 1)[0]:
            raise LoiChrome('DevTools không nhận kết nối')
        self.du = dau.split(b'\r\n\r\n', 1)[1]

    def _doc(self, n):
        while len(self.du) < n:
            c = self.s.recv(65536)
            if not c:
                raise LoiChrome('DevTools đóng kết nối')
            self.du += c
        r, self.du = self.du[:n], self.du[n:]
        return r

    def gui(self, chu):
        b = chu.encode('utf-8')
        n = len(b)
        dai = bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + n.to_bytes(2, 'big') if n < 65536 else bytes([0x80 | 127]) + n.to_bytes(8, 'big')
        m = os.urandom(4)
        self.s.sendall(bytes([0x81]) + dai + m + bytes(x ^ m[i % 4] for i, x in enumerate(b)))

    def nhan(self):
        ra = b''
        while True:
            a, b = self._doc(2)
            n = b & 0x7f
            n = int.from_bytes(self._doc(2), 'big') if n == 126 else int.from_bytes(self._doc(8), 'big') if n == 127 else n
            tai = self._doc(n)
            if a & 0x0f == 8:
                raise LoiChrome('DevTools đóng kết nối')
            if a & 0x0f in (0, 1, 2):
                ra += tai
                if a & 0x80:
                    return ra.decode('utf-8')

    def dong(self):
        try:
            self.s.close()
        except OSError:
            pass


# Tìm khung từng bài chờ: mỗi nút Duyệt, leo lên tổ tiên lớn nhất vẫn chỉ chứa đúng một nút Duyệt và có nút Từ chối.
JS_CHUNG = r'''
const N=s=>String(s||'').normalize('NFC').replace(/\s+/g,' ').trim();
const L=s=>N(s).toLowerCase();
const NH=%(nhan)s, CAM=%(cam)s;
const nhan=e=>N(e.getAttribute('aria-label')||e.innerText||e.textContent);
const nuts=k=>[...k.querySelectorAll('[role=button],button')];
const la=(e,q)=>{const t=L(nhan(e));return NH[q].includes(t)||NH[q].some(n=>t.startsWith(n+' bài viết của '))};
function cacKhung(){const ra=[];
  for(const d of nuts(document).filter(e=>la(e,'duyet'))){let k=d.parentElement,tot=null;
    while(k&&k!==document.body){if(nuts(k).filter(e=>la(e,'duyet')).length>1)break;if(nuts(k).some(e=>la(e,'tu-choi')))tot=k;k=k.parentElement}
    if(tot&&!ra.includes(tot))ra.push(tot)}
  return ra}
function tacGia(k){const a=k.querySelector('h2 a,h3 a,h4 a,strong a,a strong,h2,h3,h4,strong');const l=a&&(a.closest('a')||a.querySelector('a'));
  const h=l?l.getAttribute('href')||'':'';
  return {ten:N(a&&a.innerText||''),loai:/\/user\/\d|profile\.php|\/people\//.test(h)?'ca-nhan':/\/pages\//.test(h)?'trang':'khong-ro'}}
function chu(k,ten){const m=k.querySelector('[data-ad-preview="message"],[data-ad-comet-preview="message"]');if(m)return N(m.innerText);
  let tot='';for(const d of k.querySelectorAll('div[dir=auto],span[dir=auto],p')){const t=N(d.innerText);if(t.length>tot.length&&t!==ten&&!nuts(d).length&&!t.includes('͏'))tot=t}
  return tot}
function docKhung(k){const tg=tacGia(k),c=chu(k,tg.ten);
  const anh=[...k.querySelectorAll('img')].filter(i=>i.naturalWidth>=150&&i.naturalHeight>=150&&/^https?:/.test(i.src)).map(i=>i.src);
  const them=[...k.querySelectorAll('div,span')].map(e=>N(e.innerText)).filter(t=>/^\+\d{1,3}$/.test(t)).map(t=>+t.slice(1))[0]||0;
  return {tac_gia:tg.ten,loai:tg.loai,chu:c.slice(0,3000),anh:[...new Set(anh)].slice(0,10),so_anh:anh.length+them,gio:gioK(k)}}
function gioK(k){return [...k.querySelectorAll('a,span,abbr')].map(e=>N(e.innerText)).find(t=>t.length<40&&(/^(\d+\s*(giây|phút|giờ|ngày|tuần|tháng|năm|s|m|h|d|w|min|mins|hr|hrs)(?!\p{L})|vừa xong|just now|hôm qua|yesterday)/iu.test(t)
  ||/^\d{1,2} tháng \d{1,2}(?!\d)|^(january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}(?!\d)/iu.test(t)))||''}
function timKhung(tg,d40){return cacKhung().filter(k=>{const x=docKhung(k);return L(x.tac_gia)===tg&&Array.from(L(x.chu)).slice(0,40).join('')===d40})}
function hopMo(){const h=[...document.querySelectorAll('[role=dialog],[role=alertdialog]')].filter(e=>e.offsetParent!==null||e.getClientRects().length);return h[h.length-1]||null}
function nutXN(d,XN){return nuts(d).filter(e=>XN.includes(L(nhan(e)).split(' bài viết của ')[0]))}
function danh(b){document.querySelectorAll('[data-may-bam]').forEach(e=>e.removeAttribute('data-may-bam'));b.setAttribute('data-may-bam','1');
  if(!window.__chan){window.__chan=e=>{const k=window.__bam;if(!k)return;
      if(e.target instanceof Element&&e.target.closest('[data-may-bam]'))k[e.type]=1;else{e.stopImmediatePropagation();e.preventDefault();k.lech=1}};
    for(const t of ['pointerdown','mousedown','pointerup','mouseup','click'])addEventListener(t,window.__chan,true)}
  window.__bam={}}
'''
JS_TRANG = "JSON.stringify({url:location.href,duong:location.pathname,mk:!!document.querySelector('input[type=password]'),w:innerWidth,h:innerHeight})"
# Tên tài khoản: Facebook nhúng CurrentUserInitialData (NAME) vào mọi trang đã đăng nhập. Không lấy h1: trên /me h1 là chữ "Thông báo" của thanh menu.
JS_TEN = r'''(function(){for(const s of document.querySelectorAll('script')){const t=s.textContent,i=t.indexOf('"CurrentUserInitialData"');if(i<0)continue;
  const m=t.slice(i,i+4000).match(/"NAME":"((?:[^"\\]|\\.)*)"/);if(m)try{return JSON.parse('"'+m[1]+'"')}catch(e){}}return ''})()'''
JS_DOC = '(function(){%s;return JSON.stringify(cacKhung().slice(0,%d).map(docKhung))})()'
# Khung bài có thể lớn hơn bài (trang chỉ còn một bài thì khung leo tới cả danh sách): cuộn và cắt ảnh theo dòng tác giả tới hàng nút của bài.
JS_KHUNG = '''(function(){%s;const k=timKhung(%s,%s)[0];if(!k)return null;const b=nuts(k).find(e=>la(e,'duyet'));
  const h=k.querySelector('h2 a,h3 a,h4 a,strong a,a strong,h2,h3,h4,strong')||k;h.scrollIntoView({block:'start',behavior:'instant'});
  const rk=k.getBoundingClientRect(),y0=h.getBoundingClientRect().top,y1=b?b.getBoundingClientRect().bottom:rk.bottom;
  return JSON.stringify({x:rk.left+scrollX,y:Math.max(0,y0+scrollY-10),w:rk.width,h:Math.min(y1-y0+20,4000)})})()'''
JS_CO = '''(function(){%s;const k=timKhung(%s,%s);if(k.length)(nuts(k[0]).find(e=>la(e,'duyet'))||k[0]).scrollIntoView({block:'center',behavior:'instant'});
  return k.length})()'''
JS_CUOI = 'Math.ceil(scrollY+innerHeight)>=document.documentElement.scrollHeight-5'
CUON_TOI_DA = 40        # trang bài chờ 14 bài trên Host cần ~20 lần cuộn
# Trước cú bấm: đúng một khung có cùng tác giả và 40 ký tự đầu, trong khung đúng một nút loại đó, đưa nút vào giữa màn, không bị gì che.
JS_NUT = '''(function(){%s;const ds=timKhung(%s,%s);if(ds.length!==1)return JSON.stringify({kq:ds.length?'nhieu':'mat'});
  const n=nuts(ds[0]).filter(e=>la(e,%s));if(n.length!==1)return JSON.stringify({kq:'nut'});const b=n[0],t=nhan(b);
  if(CAM.some(c=>L(t).includes(c)))return JSON.stringify({kq:'cam'});
  b.scrollIntoView({block:'center',behavior:'instant'});const r=b.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;
  const o=document.elementFromPoint(x,y);if(!o||!(b===o||b.contains(o)))return JSON.stringify({kq:'che'});
  danh(b);return JSON.stringify({kq:'ok',x,y,nhan:t})})()'''
# Nút đã đánh dấu: đo lại ngay trước cú bấm (trang có thể vừa xê dịch), phải còn trúng nút.
JS_DIEM = '''(function(){const b=document.querySelector('[data-may-bam]');if(!b)return JSON.stringify({});const r=b.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;
  const o=document.elementFromPoint(x,y);return JSON.stringify(o&&(o===b||b.contains(o))?{x,y}:{})})()'''
JS_XONG_BAM = '''(function(){const k=window.__bam;window.__bam=null;document.querySelectorAll('[data-may-bam]').forEach(e=>e.removeAttribute('data-may-bam'));
  return JSON.stringify(k||{})})()'''
# Sau cú bấm: hộp thoại (nếu có), tên người trong hộp, nút xác nhận, và bài đó còn nút chưa.
JS_SAU = r'''(function(){%s;const XN=%s;const d=hopMo();const con=timKhung(%s,%s).some(k=>nuts(k).some(e=>la(e,%s)));
  if(!d)return JSON.stringify({hop:false,con});
  const nx=nutXN(d,XN),cam=CAM.find(c=>L(d.innerText).includes(c))||'';
  const m=String(d.innerText||'').match(/bài viết của ([^?\n]+)/i),ten=m?N(m[1]):'';
  if(cam||nx.length!==1)return JSON.stringify({hop:true,con,cam,so:nx.length,ten});
  const b=nx[0];return JSON.stringify({hop:true,con,ten,nhan:nhan(b),tat:b.getAttribute('aria-disabled')==='true'||!!b.disabled})})()'''
JS_DANH_XN = '(function(){%s;const d=hopMo(),nx=d?nutXN(d,%s):[];if(nx.length!==1)return false;danh(nx[0]);return true})()'
SAU_BAM = 10            # số lần xem lại sau cú bấm (1-2 giây mỗi lần): Facebook có khi mở hộp xác nhận hay gỡ bài chậm


def _js_chung():
    return JS_CHUNG % {'nhan': json.dumps(dn.NHAN, ensure_ascii=False), 'cam': json.dumps(dn.CAM, ensure_ascii=False)}


class Chrome:
    """Một Chrome hồ sơ riêng. Đóng kết nối không đóng Chrome: phiên đăng nhập của chủ còn đó cho lượt sau."""

    def __init__(self, trinh, ho_so, ngu=None, them_co=None):
        self.trinh, self.ho_so, self.ws, self.id, self.tt = trinh, ho_so, None, 0, None
        self.them_co = list(CO_AN if them_co is None else them_co)          # bài kiểm thay bằng Chrome headless
        self.ngu = ngu or (lambda a, b: time.sleep(random.uniform(a, b)))     # nhịp chậm như người thật

    def _cong(self):
        try:
            with open(os.path.join(self.ho_so, 'DevToolsActivePort'), encoding='utf-8') as f:
                cong = int((f.read().split() or [0])[0])
            with urllib.request.urlopen('http://127.0.0.1:%d/json/list' % cong, timeout=5) as r:
                return cong, json.loads(r.read())
        except (OSError, ValueError):
            return None, []

    def mo(self, url):
        """Mở Chrome (cửa sổ thật ngoài màn hình) nếu chưa chạy, rồi nối vào thẻ đầu. Chrome đang chạy hồ sơ này thì dùng lại. Trả True khi vừa mở."""
        self.dong()
        cong, ds = self._cong()
        moi = False
        if not cong:
            if not self.trinh:
                raise LoiChrome('Không thấy Chrome trên máy host.')
            os.makedirs(self.ho_so, exist_ok=True)
            try:
                os.remove(os.path.join(self.ho_so, 'DevToolsActivePort'))     # tệp cũ của lần Chrome trước: cổng đã chết
            except OSError:
                pass
            si = None
            if os.name == 'nt':                                         # mở mà không giành focus: chủ đang gõ ở cửa sổ khác thì chữ không lạc vào Chrome
                si = subprocess.STARTUPINFO()
                si.dwFlags, si.wShowWindow = subprocess.STARTF_USESHOWWINDOW, 4
            self.tt = subprocess.Popen([self.trinh, '--user-data-dir=' + self.ho_so, '--remote-debugging-port=0', '--no-first-run', '--no-default-browser-check'] + self.them_co + [url],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, startupinfo=si)
            het, moi = time.time() + 40, True
            while not cong or not ds:
                if time.time() > het:
                    raise LoiChrome('Chrome không mở cổng điều khiển sau 40 giây.')
                time.sleep(0.5)
                cong, ds = self._cong()
        trang = next((t for t in ds if t.get('type') == 'page' and '/groups/' in t.get('url', '')), None) or next((t for t in ds if t.get('type') == 'page'), None)
        if not trang:
            raise LoiChrome('Chrome không có thẻ nào để mở trang nhóm.')
        self.ws = _Ws(trang['webSocketDebuggerUrl'])
        self.ve_an()
        return moi

    def ve_an(self):
        """Đưa cửa sổ về ngoài màn hình, cỡ thường. Bị thu nhỏ thì Chrome ngừng vẽ (chụp hình treo); bị phóng to thì hiện kín màn hình."""
        if self.them_co != CO_AN:                                       # Chrome headless của bài kiểm: không có cửa sổ
            return
        w = self.gui('Browser.getWindowForTarget')
        b = w.get('bounds') or {}
        if b.get('windowState') != 'normal':
            self.gui('Browser.setWindowBounds', windowId=w['windowId'], bounds={'windowState': 'normal'})
        if b.get('windowState') != 'normal' or (b.get('left'), b.get('top')) != (-32000, -32000):
            self.gui('Browser.setWindowBounds', windowId=w['windowId'], bounds={'left': -32000, 'top': -32000, 'width': 1280, 'height': 900})
        _an_taskbar()

    def co_phien(self, url):
        """Facebook đã đăng nhập: thẻ có cookie c_user. Chỉ xét tên cookie, giá trị bỏ ngay, không ghi."""
        return any(k.get('name') == 'c_user' for k in self.gui('Network.getCookies', urls=[url]).get('cookies', []))

    def gui(self, phuong, het_gio=60, **tham):
        self.id += 1
        n = self.id
        self.ws.s.settimeout(het_gio)
        self.ws.gui(json.dumps({'id': n, 'method': phuong, 'params': tham}))
        while True:
            m = json.loads(self.ws.nhan())
            if m.get('id') == n:
                if 'error' in m:
                    raise LoiChrome('DevTools từ chối %s' % phuong)
                return m.get('result', {})

    def js(self, bieu_thuc):
        r = self.gui('Runtime.evaluate', expression=bieu_thuc, returnByValue=True, awaitPromise=True)
        if r.get('exceptionDetails'):
            raise LoiChrome('Mã đọc trang gặp lỗi.')
        return (r.get('result') or {}).get('value')

    def jj(self, bieu_thuc):
        """Biểu thức trả JSON.stringify(...): giải ra đối tượng."""
        v = self.js(bieu_thuc)
        return json.loads(v) if isinstance(v, str) else v

    def den(self, url):
        self.gui('Page.navigate', url=url)
        het = time.time() + 40
        time.sleep(1)
        while self.js('document.readyState') != 'complete':
            if time.time() > het:
                raise LoiChrome('Trang nhóm không tải xong sau 40 giây.')
            time.sleep(0.5)
        self.ngu(3, 6)

    def bam(self, x, y, cho=True):
        if cho:
            self.ngu(0.4, 1.2)
        for kieu in ('mouseMoved', 'mousePressed', 'mouseReleased'):
            self.gui('Input.dispatchMouseEvent', type=kieu, x=x, y=y, button='left', clickCount=1)

    def esc(self):
        for kieu in ('keyDown', 'keyUp'):
            self.gui('Input.dispatchKeyEvent', type=kieu, key='Escape', code='Escape', windowsVirtualKeyCode=27)

    def dong(self):
        if self.ws:
            self.ws.dong()
            self.ws = None


class TrangNhom:
    """Trang Bài viết đang chờ của một nhóm: đọc bài, chụp khung, bấm Duyệt/Từ chối có kiểm lại. Lỗi lạ thì ném LoiChrome."""

    def __init__(self, chrome, url):
        self.c, self.url, self.duong = chrome, url, ''

    def vao(self):
        """Mở trang chờ. Trả 'ok', hay 'dang-nhap' khi Chrome đang ở trang đăng nhập (không đọc gì thêm)."""
        self.c.den(self.url)
        k, t = xet_trang(self.c, self.url)
        if k == 'ngoai':
            raise LoiChrome('Trang nhóm chuyển sang một trang ngoài Facebook, máy chủ dừng lượt này.')
        if k == 'dang-nhap':
            return 'dang-nhap'
        if '/groups/' not in t.get('duong', '') or '/pending_posts' not in t.get('duong', ''):
            raise LoiChrome('Facebook không mở trang Bài viết đang chờ (có thể tài khoản này không phải quản trị viên nhóm).')
        self.duong = t['duong']
        return 'ok'

    def _dung_cho(self):
        t = self.c.jj(JS_TRANG)
        if t.get('duong') != self.duong or t.get('mk'):
            raise LoiChrome('Trang đã rời khỏi Bài viết đang chờ, máy chủ dừng lượt này.')

    def doc(self, toi_da=dn.TOI_DA_DOC):
        """Đọc các bài chờ, cuộn tới cuối trang. Facebook chỉ giữ vài bài gần màn hình trong trang: cộng dồn theo tác giả và 40 chữ đầu."""
        ra, gap = [], set()
        self.c.js('window.scrollTo(0, 0)')
        self.c.ngu(1, 2)                    # chờ trang nạp lại các bài đầu sau khi cuộn lên
        for _ in range(CUON_TOI_DA):
            moi = 0
            for x in self.c.jj(JS_DOC % (_js_chung(), toi_da)) or []:
                k = (dn.chuan(x.get('tac_gia')), dn.dau40(x.get('chu')))
                if k not in gap:
                    gap.add(k)
                    ra.append(x)
                    moi += 1
            if len(ra) >= toi_da or (not moi and self.c.js(JS_CUOI)):
                break
            self.c.js('window.scrollBy(0, innerHeight * 0.8)')
            self.c.ngu(2, 4)
        self.c.js('window.scrollTo(0, 0)')
        return ra[:toi_da]

    def _den_bai(self, tg, d40):
        """Đưa khung bài (tg, d40 đã json) vào trang: bài đã trôi khỏi trang thì cuộn từ đầu tìm. False khi cuộn hết trang không thấy."""
        if self.c.js(JS_CO % (_js_chung(), tg, d40)):
            return True
        self.c.js('window.scrollTo(0, 0)')
        for _ in range(CUON_TOI_DA):
            self.c.ngu(1, 2)
            if self.c.js(JS_CO % (_js_chung(), tg, d40)):
                return True
            if self.c.js(JS_CUOI):
                return False
            self.c.js('window.scrollBy(0, innerHeight * 0.8)')
        return False

    def chup(self, bai):
        """Ảnh chụp khung của một bài doc() trả về."""
        tg, d40 = json.dumps(dn.chuan(bai.get('tac_gia')), ensure_ascii=False), json.dumps(dn.dau40(bai.get('chu')), ensure_ascii=False)
        if not self._den_bai(tg, d40):
            return None
        r = self.c.jj(JS_KHUNG % (_js_chung(), tg, d40))
        if not r or r['w'] < 10 or r['h'] < 10:
            return None
        self.c.ngu(0.5, 1)
        kq = self.c.gui('Page.captureScreenshot', format='jpeg', quality=70, captureBeyondViewport=True,
                        clip={'x': r['x'], 'y': r['y'], 'width': r['w'], 'height': r['h'], 'scale': 1})
        return base64.b64decode(kq.get('data') or '') or None

    def bam(self, tac_gia, chu, quyet, can_ten=False):
        """Bấm một nút sau khi kiểm lại. Trả 'xong', 'mat' (bài không còn chờ, không bấm); lạ thì ném LoiChrome.
        can_ten (chế độ tự động): nút phải ghi "... bài viết của <tên>" và tên khớp tác giả; nút không ghi tên thì không bấm."""
        self._dung_cho()
        tg, d40 = json.dumps(dn.chuan(tac_gia), ensure_ascii=False), json.dumps(dn.dau40(chu), ensure_ascii=False)
        if not self._den_bai(tg, d40):          # cuộn hết trang không thấy: bài thật sự không còn chờ
            return 'mat'
        r = self.c.jj(JS_NUT % (_js_chung(), tg, d40, json.dumps(quyet)))
        if r.get('kq') == 'mat':
            return 'mat'
        ly_do = ({'nhieu': 'Có hai bài trùng tác giả và chữ đầu, máy chủ không bấm.', 'nut': 'Không thấy đúng một nút %s trong khung bài.' % dn.CHU_QUYET[quyet],
                  'cam': 'Nút có chữ cấm, máy chủ không bấm.', 'che': 'Nút đang bị che, máy chủ không bấm.'}.get(r.get('kq'), 'Nút không đúng chữ.') if r.get('kq') != 'ok'
                 else 'Nút không đúng chữ hay không đúng tên người đăng, máy chủ không bấm.' if not dn.nhan_dung(r.get('nhan'), quyet, tac_gia=tac_gia)
                 else 'Nút không ghi tên người đăng, máy chủ không tự bấm.' if can_ten and dn.CUA not in dn.chuan(r.get('nhan')) else '')
        if ly_do:
            self.c.jj(JS_XONG_BAM)              # JS_NUT đã bật lớp chặn: tắt trước khi dừng
            raise (TrungKhung if r.get('kq') == 'nhieu' else LoiChrome)(ly_do)
        self._bam_dau()
        xn = json.dumps(dn.NHAN_XAC_NHAN[quyet], ensure_ascii=False)
        js_sau = JS_SAU % (_js_chung(), xn, tg, d40, json.dumps(quyet))
        s = self._cho(js_sau, lambda s: s.get('hop') or not s.get('con'))
        if s.get('hop'):
            ly_do = ('Facebook hiện hộp thoại lạ (có chữ "%s") sau khi bấm' % s['cam'] if s.get('cam')
                     else 'Hộp xác nhận ghi tên người khác, không phải người đăng bài này' if s.get('ten') and not dn.ten_khop(s['ten'], tac_gia)
                     else 'Facebook hiện hộp thoại lạ sau khi bấm' if not dn.nhan_dung(s.get('nhan'), quyet, xac_nhan=True, tac_gia=tac_gia)
                     else 'Facebook bắt chọn lý do mới cho %s, máy chủ không tự chọn lý do' % dn.CHU_QUYET[quyet].lower() if s.get('tat') else '')
            if ly_do or not self.c.js(JS_DANH_XN % (_js_chung(), xn)):
                self.c.jj(JS_XONG_BAM)
                self.c.esc()
                raise LoiChrome((ly_do or 'Không thấy đúng một nút xác nhận trong hộp') + '. Máy chủ đóng hộp và dừng.')
            self._bam_dau()
            s = self._cho(js_sau, lambda s: not s.get('hop') and not s.get('con'))
            if s.get('hop'):
                self.c.esc()
                raise LoiChrome('Hộp thoại xác nhận không đóng sau khi bấm, máy chủ dừng.')
        if s.get('con'):
            raise ConCho('Bấm rồi mà bài vẫn còn chờ, máy chủ dừng để người xem.')
        return 'xong'

    def _bam_dau(self):
        """Bấm nút đã đánh dấu (danh() trong trang). Đo lại ngay trước khi bấm; lớp chặn trong trang bỏ mọi cú bấm không trúng nút đó
        (Facebook nạp bài và xê dịch trang bất chợt: cú bấm theo toạ độ cũ có thể rơi vào nút của bài khác)."""
        try:
            self.c.ngu(0.4, 1.2)
            d = self.c.jj(JS_DIEM)
            if 'x' not in d:
                raise LoiChrome('Nút vừa bị che hay xê dịch, máy chủ không bấm và dừng.')
            self.c.bam(d['x'], d['y'], cho=False)
        finally:
            k = self.c.jj(JS_XONG_BAM)
        if k.get('lech'):
            raise LoiChrome('Trang xê dịch đúng lúc bấm. Máy chủ đã chặn cú bấm lệch (không trúng nút nào) và dừng.')
        if not k.get('click'):
            raise LoiChrome('Cú bấm không tới được nút, máy chủ dừng.')

    def _cho(self, js, du):
        """Xem lại trang sau cú bấm tới khi du(s) đúng hay hết SAU_BAM lần."""
        for _ in range(SAU_BAM):
            self.c.ngu(1, 2)
            s = self.c.jj(js)
            if du(s):
                break
        return s


# B104: ô soạn bài của trang nhóm. Nút mở ô nằm ngoài mọi hộp thoại, chữ đúng một trong SOAN (bỏ dấu chấm cuối).
SOAN = ('bạn viết gì đi', 'viết gì đó', 'write something', 'bạn đang nghĩ gì', "what's on your mind")
NUT_DANG = ('đăng', 'post')
JS_MO_SOAN = r'''(function(){%s;const S=%s;if(hopMo())return JSON.stringify({kq:'hop'});
  const ds=nuts(document).filter(e=>S.includes(L(nhan(e)).replace(/[.…\s]+$/,'')));if(ds.length!==1)return JSON.stringify({kq:ds.length?'nhieu':'mat'});
  const b=ds[0];b.scrollIntoView({block:'center',behavior:'instant'});const r=b.getBoundingClientRect(),o=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
  if(!o||!(o===b||b.contains(o)))return JSON.stringify({kq:'che'});danh(b);return JSON.stringify({kq:'ok'})})()'''
# Hộp soạn: đúng một hộp có ô chữ, trong đó đúng một ô chữ, đúng một nút Đăng. danh_o: đánh dấu ô chữ để bấm vào; danh_dang: đánh dấu nút Đăng khi nút đã bật.
# Facebook mở hai hộp thoại cùng lúc ("Tạo bài viết" rỗng nằm sau, hộp có ô chữ nằm trước): chỉ xét hộp đang hiện có ô chữ.
JS_HOP_SOAN = r'''(function(){%s;const ND=%s,viec=%s;
  const ds=[...document.querySelectorAll('[role=dialog],[role=alertdialog]')].filter(e=>(e.offsetParent!==null||e.getClientRects().length)&&e.querySelector('[contenteditable=true][role=textbox]'));
  if(!ds.length)return JSON.stringify({hop:false});if(ds.length>1)return JSON.stringify({hop:true,o:ds.length,nut:0});const d=ds[0];
  const o=[...d.querySelectorAll('[contenteditable=true][role=textbox]')],n=nutXN(d,ND);
  const ra={hop:true,o:o.length,nut:n.length,chu:o.length===1?N(o[0].innerText):'',tat:n.length===1&&(n[0].getAttribute('aria-disabled')==='true'||!!n[0].disabled),
    tro:o.length===1&&!!document.activeElement&&o[0].contains(document.activeElement),img:d.querySelectorAll('img').length,
    tep:d.querySelectorAll('input[type=file]').length,hinh:[...d.querySelectorAll('img,video,canvas,[style*="background-image"]')].filter(e=>{const r=e.getBoundingClientRect();
      return /^(blob|data):/.test(e.currentSrc||e.src||'')||/url\(["']?(blob|data):/.test(e.style.backgroundImage||'')||(r.width>=80&&r.height>=80)}).length};
  if(viec==='khung'){document.querySelectorAll('[data-may-soan]').forEach(e=>e.removeAttribute('data-may-soan'));d.setAttribute('data-may-soan','1')}
  if(viec==='nut-anh'){const b=nuts(d).filter(e=>%s.includes(L(nhan(e))));ra.nut_anh=b.length;if(b.length===1)danh(b[0])}
  if(viec==='o'&&o.length===1)danh(o[0]);if(viec==='dang'&&o.length===1&&n.length===1&&!ra.tat)danh(n[0]);return JSON.stringify(ra)})()'''
NUT_ANH = ('ảnh/video', 'photo/video')
# B141: ảnh xem trước trong hộp soạn (hinh): ảnh, video, canvas hay nền ảnh nguồn blob:/data: (tệp vừa chọn), hoặc hình từ 80x80 px (ảnh đại diện, biểu tượng nhỏ hơn).
ANH_THU = 3             # số lần chọn tệp: Facebook có khi bỏ qua lần chọn đầu
ANH_CHO = 20            # số lần xem lại (1-2 giây mỗi lần) chờ ảnh hiện
# B126: chữ của các hộp thoại, thông báo đang hiện (xét dấu hiệu Facebook chặn, báo spam, hết hạn mức). Không đọc chữ của trang nhóm: nội quy nhóm hay có chữ spam.
JS_CHU_HOP = r'''(function(){return [...document.querySelectorAll('[role=dialog],[role=alertdialog],[role=alert]')].filter(e=>e.offsetParent!==null||e.getClientRects().length)
  .map(e=>String(e.innerText||'')).join('\n').slice(0,3000)})()'''
# B126: nhóm đã tham gia (trang /groups/joins/): mỗi link tới trang chính một nhóm, tên là dòng đầu chữ của link.
JS_NHOM_DS = r'''(function(){const BO=['feed','discover','joins','create','notifications','search','browse','category','your_groups'];const ra=[];
  for(const a of document.querySelectorAll('a[href*="/groups/"]')){const m=(a.getAttribute('href')||'').match(/\/groups\/([A-Za-z0-9.\-_]{3,80})\/?(?:[?#].*)?$/);
    if(!m||BO.includes(m[1]))continue;const t=String(a.innerText||'').split('\n')[0].replace(/\s+/g,' ').trim();if(t&&t.length<=150)ra.push({id:m[1],ten:t})}
  return JSON.stringify(ra)})()'''
# B126: các bài trong mục Nội dung của bạn của nhóm (đang chờ hay đã đăng): mỗi khung bài ngoài cùng một dòng, kèm chữ giờ đăng.
JS_BAI_TOI = '''(function(){%s;const m=document.querySelector('[role=main]')||document.body;
  return JSON.stringify([...m.querySelectorAll('[role=article]')].filter(e=>!e.parentElement.closest('[role=article]')).slice(0,30).map(k=>({gio:gioK(k)})))})()'''


class DangNhom(TrangNhom):
    """B104: đăng một bài chữ (câu dẫn và link video Reel của page) vào trang nhóm đã cài. Chỉ trang chính của nhóm đó; trang đăng nhập thì dừng.
    Mọi cú bấm qua _bam_dau (đánh dấu, đo lại, chặn cú bấm lệch). Hộp soạn lạ (không đúng một ô chữ, một nút Đăng), chữ trong ô không khớp: Esc rồi dừng.
    thu=True: mở hộp soạn, kiểm rồi Esc, không gõ, không đăng (thử chỗ bấm trên trang thật)."""

    def vao(self):
        self.c.den(self.url)
        k, t = xet_trang(self.c, self.url)
        if k == 'ngoai':
            raise LoiChrome('Trang nhóm chuyển sang một trang ngoài Facebook, máy chủ dừng lượt này.')
        if k == 'dang-nhap':
            return 'dang-nhap'
        goc = urllib.parse.urlsplit(self.url).path.rstrip('/')
        if t.get('duong', '').rstrip('/') != goc:
            raise LoiChrome('Facebook không mở trang chính của nhóm, máy chủ không đăng.')
        self.duong = t['duong']
        return 'ok'

    def _hop(self, viec=''):
        return self.c.jj(JS_HOP_SOAN % (_js_chung(), json.dumps(list(NUT_DANG)), json.dumps(viec), json.dumps(list(NUT_ANH), ensure_ascii=False))) or {}

    def _thoi(self, ly_do):
        self.c.esc()
        self._xet_chan()
        raise LoiChrome(ly_do + ' Máy chủ đóng hộp soạn, không đăng.')

    def _xet_chan(self):
        """Facebook hiện hộp thoại hay thông báo chặn, spam, hết hạn mức: ném ChanFB (cả ngày không đăng nữa)."""
        c = td.bi_chan(self.c.js(JS_CHU_HOP))
        if c:
            self.c.esc()
            raise ChanFB('Facebook báo "%s".' % c)

    def _o_tep(self):
        goc = self.c.gui('DOM.getDocument', depth=0)['root']['nodeId']
        return self.c.gui('DOM.querySelectorAll', nodeId=goc, selector='[data-may-soan] input[type=file][accept*="image"]').get('nodeIds') or []

    def _gan_anh(self, duong):
        """B126: gắn một ảnh vào hộp soạn qua ô chọn tệp của chính hộp đó (chưa có ô thì bấm nút Ảnh/video của hộp). Ảnh phải hiện trong hộp.
        B141: chờ tới ANH_CHO lần xem, chưa hiện thì chọn tệp lại (tối đa ANH_THU lần, lần sau dùng ô tệp kế tiếp nếu hộp có nhiều ô)."""
        h0 = None
        for lan in range(ANH_THU):
            self._hop('khung')
            o = self._o_tep()
            if not o:
                if self._hop('nut-anh').get('nut_anh') != 1:
                    self.c.jj(JS_XONG_BAM)
                    self._thoi('Không thấy nút gắn ảnh trong hộp soạn.')
                self._bam_dau()
                self.c.ngu(1, 2)
                self._hop('khung')
                o = self._o_tep()
            if not o:
                self._thoi('Không thấy chỗ gắn ảnh trong hộp soạn.')
            if h0 is None:                      # mốc đo sau khi mở chỗ gắn ảnh, trước lần chọn tệp đầu: lần thử sau vẫn so với mốc này
                h0 = self._hop()
            else:                               # chọn lại đúng tệp cũ thì Chrome không báo change: xoá ô trước
                self.c.js("document.querySelectorAll('[data-may-soan] input[type=file]').forEach(i=>i.value='')")
            self.c.gui('DOM.setFileInputFiles', files=[os.path.abspath(duong)], nodeId=o[lan % len(o)])
            h = self._cho_hop(lambda h: h.get('hinh', 0) > h0.get('hinh', 0), ANH_CHO)
            if h.get('hinh', 0) > h0.get('hinh', 0):
                return
        self._thoi('Ảnh chưa hiện trong hộp soạn (đã thử %d lần, hộp có %d ô chọn tệp, %d hình).' % (ANH_THU, h.get('tep', 0), h.get('hinh', 0)))

    def dang(self, chu, thu=False, anh=''):
        """Trả 'xong' (đã đăng), 'thu' (thu=True, hộp soạn đúng như mong đợi); lạ thì ném LoiChrome, Facebook chặn thì ChanFB.
        anh (B126): đường dẫn một ảnh trên máy host gắn kèm bài."""
        self._dung_cho()
        r = self.c.jj(JS_MO_SOAN % (_js_chung(), json.dumps(list(SOAN), ensure_ascii=False))) or {}
        if r.get('kq') != 'ok':
            self.c.jj(JS_XONG_BAM)
            raise LoiChrome({'hop': 'Trang nhóm đang mở một hộp thoại khác, máy chủ không đăng.', 'nhieu': 'Thấy nhiều ô viết bài trên trang nhóm, máy chủ không đăng.',
                             'che': 'Ô viết bài đang bị che, máy chủ không đăng.'}.get(r.get('kq'), 'Không thấy ô viết bài trên trang nhóm (tài khoản có thể chưa vào nhóm).'))
        self._bam_dau()
        h = self._cho_hop(lambda h: h.get('hop') and h.get('o') == 1)
        if not (h.get('hop') and h.get('o') == 1 and h.get('nut') == 1):
            self._thoi('Hộp soạn bài của nhóm không như mong đợi.')
        if thu:
            self._thoi_thu()
            return 'thu'
        if anh:
            self._gan_anh(anh)
            h = self._hop()
        if not h.get('tro'):                    # Facebook thường đặt con trỏ sẵn vào ô chữ; chưa có thì bấm vào ô
            self._hop('o')
            self._bam_dau()
        self.c.gui('Input.insertText', text=chu)
        self.c.ngu(3, 5)                                                # chờ Facebook nạp khung xem trước của link
        h = self._hop('dang')
        if dn.chuan(h.get('chu')) != dn.chuan(chu) or h.get('tat') or not h.get('hop'):
            self.c.jj(JS_XONG_BAM)
            self._thoi('Chữ trong hộp soạn không khớp câu cần đăng hay nút Đăng chưa bật.')
        self._bam_dau()
        h = self._cho_hop(lambda h: not h.get('hop'))
        if h.get('hop'):
            self._xet_chan()
            self._thoi('Bấm Đăng rồi mà hộp soạn chưa đóng.')
        self._xet_chan()                        # hộp soạn đóng rồi Facebook mới báo chặn: bài không lên
        return 'xong'

    def _thoi_thu(self):
        self.c.esc()
        self.c.ngu(1, 2)
        if self._hop().get('hop'):              # Facebook hỏi bỏ bài nháp: hộp rỗng nên thường không hỏi; còn hộp thì Esc lần nữa
            self.c.esc()

    def _cho_hop(self, du, lan=SAU_BAM):
        for _ in range(lan):
            self.c.ngu(1, 2)
            h = self._hop()
            if du(h):
                break
        return h


class NhomViec(DangNhom):
    """B126: đăng tin tuyển dụng vào nhóm việc làm. Thêm hai việc chỉ đọc: danh sách nhóm tài khoản đã tham gia, và các bài của chính tài khoản
    trong mục Nội dung của bạn của một nhóm (đang chờ duyệt, đã đăng). Trang đăng nhập thì trả None, không đọc gì."""

    def ds_nhom(self, goc=GOC):
        self.c.den(goc.rstrip('/') + '/groups/joins/?nav_source=tab')
        k, t = xet_trang(self.c, goc)
        if k == 'ngoai':
            raise LoiChrome('Trang nhóm đã tham gia chuyển sang một trang ngoài Facebook, máy chủ dừng lượt này.')
        if k == 'dang-nhap':
            return None
        ra = {}
        for _ in range(12):
            for x in self.c.jj(JS_NHOM_DS) or []:
                ra.setdefault(x['id'], x['ten'])
            if self.c.js(JS_CUOI):
                break
            self.c.js('window.scrollBy(0, innerHeight * 0.8)')
            self.c.ngu(1, 2)
        return [{'id': i, 'ten': t} for i, t in ra.items()]

    def bai_toi(self, muc):
        """muc 'my_pending_content' hay 'my_posted_content': [{gio}] các bài của tài khoản trong nhóm; trang đăng nhập thì None."""
        self.c.den(self.url.rstrip('/') + '/' + muc)
        k, t = xet_trang(self.c, self.url)
        if k == 'ngoai':
            raise LoiChrome('Trang nhóm chuyển sang một trang ngoài Facebook, máy chủ dừng lượt này.')
        if k == 'dang-nhap':
            return None
        if not t.get('duong', '').rstrip('/').endswith('/' + muc):
            raise LoiChrome('Facebook không mở mục Nội dung của bạn trong nhóm, máy chủ không đăng vào nhóm này.')
        self.c.ngu(2, 3)                        # bài trong mục này nạp sau khi trang tải xong
        return self.c.jj(JS_BAI_TOI % _js_chung()) or []


class DangNhap:
    """Ô Đăng nhập Facebook trên màn Host: chụp thẻ Chrome cho chủ xem, chuyển cú bấm và chữ chủ gõ vào thẻ đó.
    Chữ gõ đi thẳng vào Chrome: không lưu, không ghi nhật ký. Chỉ làm khi thẻ đang ở trang đăng nhập, xác minh của facebook.com;
    thẻ lạc sang trang khác thì đưa về trang đăng nhập. Máy chủ không tự giải mã xác minh hay captcha: chủ tự làm trên hình."""

    def __init__(self, chrome, goc=GOC):
        self.c, self.goc = chrome, goc.rstrip('/')

    def mo(self):
        """Nối Chrome. Trả 'xong' khi Chrome đã có phiên Facebook (không đi đâu); thẻ đang ở trang đăng nhập, xác minh thì giữ nguyên
        (bước xác minh đang dở); không thì đi tới trang đăng nhập."""
        self.c.mo(self.goc + '/login')
        k = self._xem()[0]
        if k == 'ngoai':
            self.c.den(self.goc + '/login')
            k = self._xem()[0]
        return k

    def _xem(self):
        return xet_trang(self.c, self.goc)

    def _o_trang(self):
        k, t = self._xem()
        if k == 'ngoai':
            self.c.gui('Page.navigate', url=self.goc + '/login')
            raise LoiChrome('Ô đăng nhập chỉ mở trang đăng nhập của Facebook. Máy chủ đã đưa về trang đăng nhập.')
        return k, t

    def anh(self):
        """('dang-nhap', JPEG) khi còn ở trang đăng nhập; ('xong', None) khi đã vào Facebook."""
        k, t = self._o_trang()
        if k == 'xong':
            return k, None
        self.c.ve_an()
        r = self.c.gui('Page.captureScreenshot', het_gio=10, format='jpeg', quality=60)       # không giữ ô chờ cả phút khi Chrome không vẽ
        return k, base64.b64decode(r.get('data') or '')

    def bam(self, fx, fy):
        """Cú bấm của chủ, vị trí tính theo phần của hình (0..1)."""
        k, t = self._o_trang()
        if k == 'dang-nhap':
            x, y = fx * (t.get('w') or 0), fy * (t.get('h') or 0)
            for kieu in ('mouseMoved', 'mousePressed', 'mouseReleased'):
                self.c.gui('Input.dispatchMouseEvent', type=kieu, x=x, y=y, button='left', clickCount=1)
        return k

    def go(self, chu):
        k, t = self._o_trang()
        if k == 'dang-nhap':
            self.c.gui('Input.insertText', text=chu)
        return k

    def phim(self, ten):
        k, t = self._o_trang()
        if k == 'dang-nhap':
            ma = {'type': 'keyDown', 'text': '\r'} if ten == 'Enter' else {'type': 'rawKeyDown'}
            self.c.gui('Input.dispatchKeyEvent', key=ten, code=ten, windowsVirtualKeyCode=PHIM[ten], **ma)
            self.c.gui('Input.dispatchKeyEvent', type='keyUp', key=ten, code=ten, windowsVirtualKeyCode=PHIM[ten])
        return k

    def ten(self):
        """Tên tài khoản vừa đăng nhập: chữ h1 của trang cá nhân (facebook.com/me), không có thì tiêu đề trang. Không đọc được tên thật thì rỗng."""
        self.c.den(self.goc + '/me')
        for _ in range(15):                                             # Facebook điền tên sau khi trang tải xong
            if self._xem()[0] != 'xong':
                return ''
            t = dn.ten_that(self.c.js(JS_TEN))
            if t:
                return t
            time.sleep(1)
        return ''
