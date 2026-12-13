# -*- coding: utf-8 -*-
"""Bộ chuyển Chrome cho việc duyệt bài nhóm Facebook (B96): một Chrome riêng trên máy host, hồ sơ riêng ngoài kho, điều khiển qua DevTools ở 127.0.0.1.

- Chủ tự đăng nhập tài khoản quản trị viên trong cửa sổ Chrome này. Máy chủ không gõ phím, không lưu hay đọc mật khẩu: gặp trang đăng nhập
  (ô mật khẩu, /login, /checkpoint) là dừng, không đọc gì trên trang đó.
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

GOC = 'https://www.facebook.com'
ANH_TOI_DA = 4 * 1024 * 1024


class LoiChrome(Exception):
    pass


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
const la=(e,q)=>NH[q].includes(L(nhan(e)));
function cacKhung(){const ra=[];
  for(const d of nuts(document).filter(e=>la(e,'duyet'))){let k=d.parentElement,tot=null;
    while(k&&k!==document.body){if(nuts(k).filter(e=>la(e,'duyet')).length>1)break;if(nuts(k).some(e=>la(e,'tu-choi')))tot=k;k=k.parentElement}
    if(tot&&!ra.includes(tot))ra.push(tot)}
  return ra}
function tacGia(k){const a=k.querySelector('h2 a,h3 a,h4 a,strong a,a strong,h2,h3,h4,strong');const l=a&&(a.closest('a')||a.querySelector('a'));
  const h=l?l.getAttribute('href')||'':'';
  return {ten:N(a&&a.innerText||''),loai:/\/user\/\d|profile\.php|\/people\//.test(h)?'ca-nhan':/\/pages\//.test(h)?'trang':'khong-ro'}}
function chu(k,ten){const m=k.querySelector('[data-ad-preview="message"],[data-ad-comet-preview="message"]');if(m)return N(m.innerText);
  let tot='';for(const d of k.querySelectorAll('div[dir=auto],span[dir=auto],p')){const t=N(d.innerText);if(t.length>tot.length&&t!==ten&&!nuts(d).length)tot=t}
  return tot}
function docKhung(k){const tg=tacGia(k),c=chu(k,tg.ten);
  const anh=[...k.querySelectorAll('img')].filter(i=>i.naturalWidth>=150&&i.naturalHeight>=150&&/^https?:/.test(i.src)).map(i=>i.src);
  const them=[...k.querySelectorAll('div,span')].map(e=>N(e.innerText)).filter(t=>/^\+\d{1,3}$/.test(t)).map(t=>+t.slice(1))[0]||0;
  const gio=[...k.querySelectorAll('a,span,abbr')].map(e=>N(e.innerText)).find(t=>t.length<40&&/^(\d+\s*(giây|phút|giờ|ngày|tuần|tháng|năm|s|m|h|d|w|min|mins|hr|hrs)(?!\p{L})|vừa xong|just now|hôm qua|yesterday)/iu.test(t))||'';
  return {tac_gia:tg.ten,loai:tg.loai,chu:c.slice(0,3000),anh:[...new Set(anh)].slice(0,10),so_anh:anh.length+them,gio}}
function timKhung(tg,d40){return cacKhung().filter(k=>{const x=docKhung(k);return L(x.tac_gia)===tg&&Array.from(L(x.chu)).slice(0,40).join('')===d40})}
'''
JS_TRANG = "JSON.stringify({url:location.href,duong:location.pathname,mk:!!document.querySelector('input[type=password]')})"
JS_DOC = '(function(){%s;return JSON.stringify(cacKhung().slice(0,%d).map(docKhung))})()'
JS_KHUNG = '(function(){%s;const k=cacKhung()[%d];if(!k)return null;k.scrollIntoView({block:"start",behavior:"instant"});const r=k.getBoundingClientRect();' \
           'return JSON.stringify({x:r.left+scrollX,y:r.top+scrollY,w:r.width,h:Math.min(r.height,4000)})})()'
# Trước cú bấm: đúng một khung có cùng tác giả và 40 ký tự đầu, trong khung đúng một nút loại đó, đưa nút vào giữa màn, không bị gì che.
JS_NUT = '''(function(){%s;const ds=timKhung(%s,%s);if(ds.length!==1)return JSON.stringify({kq:ds.length?'nhieu':'mat'});
  const n=nuts(ds[0]).filter(e=>la(e,%s));if(n.length!==1)return JSON.stringify({kq:'nut'});const b=n[0],t=nhan(b);
  if(CAM.some(c=>L(t).includes(c)))return JSON.stringify({kq:'cam'});
  b.scrollIntoView({block:'center',behavior:'instant'});const r=b.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;
  const o=document.elementFromPoint(x,y);if(!o||!(b===o||b.contains(o)))return JSON.stringify({kq:'che'});
  return JSON.stringify({kq:'ok',x,y,nhan:t})})()'''
# Sau cú bấm: hộp thoại (nếu có) và bài đó còn nút chưa.
JS_SAU = '''(function(){%s;const XN=%s;const h=[...document.querySelectorAll('[role=dialog],[role=alertdialog]')].filter(e=>e.offsetParent!==null||e.getClientRects().length);
  const con=timKhung(%s,%s).some(k=>nuts(k).some(e=>la(e,%s)));
  if(!h.length)return JSON.stringify({hop:false,con});const d=h[h.length-1];
  const nx=nuts(d).map(e=>({e,t:nhan(e)})).filter(x=>XN.includes(L(x.t)));
  const cam=CAM.find(c=>L(d.innerText).includes(c))||'';
  if(cam||nx.length!==1)return JSON.stringify({hop:true,con,cam,so:nx.length});
  const r=nx[0].e.getBoundingClientRect();return JSON.stringify({hop:true,con,x:r.left+r.width/2,y:r.top+r.height/2,nhan:nx[0].t})})()'''


def _js_chung():
    return JS_CHUNG % {'nhan': json.dumps(dn.NHAN, ensure_ascii=False), 'cam': json.dumps(dn.CAM, ensure_ascii=False)}


class Chrome:
    """Một Chrome hồ sơ riêng. Đóng kết nối không đóng Chrome: phiên đăng nhập của chủ còn đó cho lượt sau."""

    def __init__(self, trinh, ho_so, ngu=None, them_co=()):
        self.trinh, self.ho_so, self.ws, self.id, self.them_co, self.tt = trinh, ho_so, None, 0, list(them_co), None     # them_co: bài kiểm chạy Chrome ẩn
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
        """Mở Chrome (cửa sổ thật, để chủ đăng nhập) nếu chưa chạy, rồi nối vào thẻ đầu. Trả True khi vừa mở."""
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
            self.tt = subprocess.Popen([self.trinh, '--user-data-dir=' + self.ho_so, '--remote-debugging-port=0', '--no-first-run', '--no-default-browser-check'] + self.them_co + [url],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
        return moi

    def gui(self, phuong, **tham):
        self.id += 1
        n = self.id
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

    def bam(self, x, y):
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
        t = self.c.jj(JS_TRANG)
        u = urllib.parse.urlsplit(t.get('url', ''))
        if t.get('mk') or '/login' in u.path or '/checkpoint' in u.path:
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
        """Đọc các bài chờ, cuộn dần (tối đa năm lần) cho trang nạp thêm."""
        truoc = -1
        for _ in range(5):
            ds = self.c.jj(JS_DOC % (_js_chung(), toi_da)) or []
            if len(ds) == truoc or len(ds) >= toi_da:
                break
            truoc = len(ds)
            self.c.js('window.scrollBy(0, innerHeight * 0.8)')
            self.c.ngu(2, 4)
        self.c.js('window.scrollTo(0, 0)')
        return ds

    def chup(self, stt):
        r = self.c.jj(JS_KHUNG % (_js_chung(), stt))
        if not r or r['w'] < 10 or r['h'] < 10:
            return None
        self.c.ngu(0.5, 1)
        kq = self.c.gui('Page.captureScreenshot', format='jpeg', quality=70, captureBeyondViewport=True,
                        clip={'x': r['x'], 'y': r['y'], 'width': r['w'], 'height': r['h'], 'scale': 1})
        return base64.b64decode(kq.get('data') or '') or None

    def bam(self, tac_gia, chu, quyet):
        """Bấm một nút sau khi kiểm lại. Trả 'xong', 'mat' (bài không còn chờ, không bấm); lạ thì ném LoiChrome."""
        self._dung_cho()
        tg, d40 = json.dumps(dn.chuan(tac_gia), ensure_ascii=False), json.dumps(dn.dau40(chu), ensure_ascii=False)
        r = self.c.jj(JS_NUT % (_js_chung(), tg, d40, json.dumps(quyet)))
        if r.get('kq') == 'mat':
            return 'mat'
        if r.get('kq') != 'ok' or not dn.nhan_dung(r.get('nhan'), quyet):
            raise LoiChrome({'nhieu': 'Có hai bài trùng tác giả và chữ đầu, máy chủ không bấm.', 'nut': 'Không thấy đúng một nút %s trong khung bài.' % dn.CHU_QUYET[quyet],
                             'cam': 'Nút có chữ cấm, máy chủ không bấm.', 'che': 'Nút đang bị che, máy chủ không bấm.'}.get(r.get('kq'), 'Nút không đúng chữ.'))
        self.c.bam(r['x'], r['y'])
        self.c.ngu(2, 4)
        js_sau = JS_SAU % (_js_chung(), json.dumps(dn.NHAN_XAC_NHAN[quyet], ensure_ascii=False), tg, d40, json.dumps(quyet))
        s = self.c.jj(js_sau)
        if s.get('hop'):
            if s.get('cam') or 'x' not in s or not dn.nhan_dung(s.get('nhan'), quyet, xac_nhan=True):
                self.c.esc()
                raise LoiChrome('Facebook hiện hộp thoại lạ%s sau khi bấm, máy chủ đóng nó và dừng.' % (' (có chữ "%s")' % s['cam'] if s.get('cam') else ''))
            self.c.bam(s['x'], s['y'])
            self.c.ngu(2, 4)
            s = self.c.jj(js_sau)
            if s.get('hop'):
                self.c.esc()
                raise LoiChrome('Hộp thoại xác nhận không đóng sau khi bấm, máy chủ dừng.')
        if s.get('con'):
            raise LoiChrome('Bấm rồi mà bài vẫn còn chờ, máy chủ dừng để người xem.')
        return 'xong'
