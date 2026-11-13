# -*- coding: utf-8 -*-
"""Giao diện của Trạm: một trang nhỏ chạy trên chính máy này, mở trong cửa sổ riêng. Không còn cửa sổ lệnh.

Trang chỉ nghe ở 127.0.0.1. Lệnh ghi (xin tài liệu, mở file, dừng Trạm) phải có đầu X-Tram, nên trang web lạ trong trình duyệt
không gọi được. Mở file chỉ mở được file nằm trong Tai-lieu-nhan của thư mục làm việc.
"""
import collections
import http.server
import json
import os
import socketserver
import subprocess
import threading
import time
import urllib.request
import webbrowser

import tram

CONG = 8766
NHAT = collections.deque(maxlen=120)      # nhật ký của Trạm: (giờ, ai, lời)
VIEC = {}                                 # tác nhân -> lời gần nhất
S = {'thu_muc': '', 'tac_nhan': [], 'luong': [], 'bat_dau': time.time(), 'cong': CONG}


def ghi(ai, loi):
    loi = str(loi).strip()
    if loi:
        NHAT.append((time.strftime('%H:%M'), ai, loi))
        if ai != 'tram':
            VIEC[ai] = loi


def _viec(d, trang_thai, n=6):
    """Việc trong một ngăn hộp thư, mới nhất trước: [{ten, luc, ket_qua}]."""
    ds = []
    cho = [d] + ([os.path.join(d, x) for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))] if os.path.isdir(d) else [])
    for thu in cho:
        try:
            ten = [f for f in os.listdir(thu) if f.endswith('.md')]
        except OSError:
            continue
        for f in ten:
            p = os.path.join(thu, f)
            try:
                with open(p, encoding='utf-8-sig', errors='replace') as fh:
                    text = fh.read(6000)
                mt = os.path.getmtime(p)
            except OSError:
                continue
            _meta, than = tram.tach(text)
            kq = ''
            if '## Kết quả' in than:
                than, kq = than.split('## Kết quả', 1)
            ds.append({'ten': tram.tieu_de(than, 90), 'luc': mt, 'ket_qua': ' '.join(kq.split())[:200], 'tt': trang_thai,
                       'ai': os.path.basename(thu) if thu != d else ''})
    ds.sort(key=lambda x: -x['luc'])
    return len(ds), ds[:n]


def trang_thai():
    hop = os.path.join(S['thu_muc'], tram.HOP_THU)
    viec = {}
    for k, tt in (('viec-moi', 'cho'), ('dang-lam', 'lam'), ('viec-xong', 'xong')):
        so, ds = _viec(os.path.join(hop, k), tt)
        viec[tt] = {'so': so, 'ds': ds}
    nhan = []
    d = os.path.join(S['thu_muc'], tram.NHAN)
    try:
        for f in os.listdir(d):
            p = os.path.join(d, f)
            if os.path.isfile(p):
                nhan.append({'ten': f, 'kb': max(1, os.path.getsize(p) // 1024), 'luc': os.path.getmtime(p)})
    except OSError:
        pass
    nhan.sort(key=lambda x: -x['luc'])
    song = sum(1 for th in S['luong'] if th.is_alive())
    return {'thu_muc': S['thu_muc'], 'ten': os.path.basename(S['thu_muc'].rstrip('\\/')), 'phien_ban': tram.PHIEN_BAN, 'now': time.time(),
            'bat_dau': S['bat_dau'], 'song': song,
            'tac_nhan': [dict(t, viec=VIEC.get(t['ten'], 'Đang chờ việc')) for t in S['tac_nhan']],
            'viec': viec, 'nhan': nhan[:12], 'so_nhan': len(nhan),
            'nhat_ky': [{'luc': a, 'ai': b, 'loi': c} for a, b, c in list(NHAT)[-40:]][::-1]}


def _mo(p):
    try:
        os.startfile(p)
        return True
    except Exception:
        return False


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == '/' or self.path.startswith('/?'):
            b = TRANG.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(b)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(b)
        elif self.path == '/api/ping':
            self._json(200, {'tram': True, 'thu_muc': S['thu_muc']})
        elif self.path == '/api/tt':
            self._json(200, trang_thai())
        elif self.path.startswith('/api/tra?ma='):
            ma = self.path.split('=', 1)[1][:60]
            j = tram.doc_tra(S['thu_muc'], ma) if all(c.isalnum() or c == '-' for c in ma) else None
            if j:
                chinh, ds = tram.noi_tra(j)
                j = dict(j, chinh=chinh)
            self._json(200, j or {})
        else:
            self._json(404, {'loi': 'Không có trang này.'})

    def do_POST(self):
        if self.headers.get('X-Tram') != '1' or self.headers.get('Host', '').split(':')[0] not in ('127.0.0.1', 'localhost'):
            return self._json(403, {'loi': 'Không được phép.'})
        try:
            b = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length') or 0), 4000)).decode('utf-8') or '{}')
        except ValueError:
            return self._json(400, {'loi': 'Yêu cầu không đọc được.'})
        if self.path == '/api/xin':
            try:
                if 'chon' in b:
                    ma = tram.xin_tai_lieu(S['thu_muc'], chon=int(b['chon']))
                else:
                    hoi = ' '.join(str(b.get('hoi', '')).split())
                    if len(hoi) < 2:
                        return self._json(200, {'loi': 'Viết tên khách, số hợp đồng hoặc địa chỉ của tài liệu cần lấy.'})
                    ma = tram.xin_tai_lieu(S['thu_muc'], hoi=hoi)
                    ghi('tram', 'Xin tài liệu: ' + hoi[:80])
            except (OSError, ValueError) as e:
                return self._json(200, {'loi': 'Không ghi được phiếu xin: %s' % e})
            return self._json(200, {'ma': ma})
        if self.path == '/api/mo':
            goc = os.path.join(S['thu_muc'], tram.NHAN)
            os.makedirs(goc, exist_ok=True)
            ten = os.path.basename(str(b.get('ten', '')))
            p = os.path.join(goc, ten) if ten else goc
            if b.get('noi') == 'lam':
                p = S['thu_muc']
            ok = os.path.exists(p) and _mo(p)
            return self._json(200, {'ok': ok} if ok else {'loi': 'Không mở được. Thư mục: ' + goc})
        if self.path == '/api/dung':
            self._json(200, {'ok': True})
            threading.Timer(0.4, lambda: os._exit(0)).start()
            return None
        return self._json(404, {'loi': 'Không có lệnh này.'})


class Sv(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = False


def dang_chay(cong=CONG):
    """Trạm đã chạy sẵn trên máy này chưa. Bấm đúp Tram.exe lần nữa thì chỉ mở lại cửa sổ, không chạy Trạm thứ hai."""
    try:
        j = json.loads(urllib.request.urlopen('http://127.0.0.1:%d/api/ping' % cong, timeout=1.5).read().decode('utf-8'))
        return bool(j.get('tram'))
    except Exception:
        return False


def mo_cua_so(cong=CONG):
    """Mở giao diện trong cửa sổ riêng của Edge hoặc Chrome (không thanh địa chỉ); không có thì mở bằng trình duyệt mặc định."""
    url = 'http://127.0.0.1:%d/' % cong
    for goc in (os.environ.get('ProgramFiles(x86)', ''), os.environ.get('ProgramFiles', ''), os.environ.get('LOCALAPPDATA', '')):
        for duoi in (r'Microsoft\Edge\Application\msedge.exe', r'Google\Chrome\Application\chrome.exe'):
            p = os.path.join(goc, duoi)
            if goc and os.path.isfile(p):
                try:
                    subprocess.Popen([p, '--app=' + url, '--window-size=1040,760'], close_fds=True)
                    return True
                except OSError:
                    continue
    try:
        return bool(webbrowser.open(url))
    except Exception:
        return False


def bat(thu_muc, tac_nhan, luong):
    """Bật máy chủ giao diện. Trả về cổng, hoặc 0 nếu không mở được cổng nào."""
    S.update(thu_muc=thu_muc, tac_nhan=tac_nhan, luong=luong, bat_dau=time.time())
    for cong in (CONG, CONG + 1, CONG + 2):
        try:
            sv = Sv(('127.0.0.1', cong), H)
        except OSError:
            continue
        S['cong'] = cong
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        return cong
    return 0


TRANG = r'''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Trạm Bảo Long Scrap</title>
<style>
:root{--bg:#eef1f6;--panel:#fff;--panel2:#f3f5f9;--line:#dde3ec;--fg:#0f1b2d;--muted:#586981;--accent:#1f4fd8;--on:#fff;--mark:#e3a008;
 --ready:#14804a;--ready-bg:#dff3e7;--wait:#946000;--wait-bg:#fcefc7;--danger:#c5362c;--blue-bg:#e5edff;--off:#66758a;--off-bg:#e9edf2;
 --shadow:0 1px 2px #0f1b2d12,0 8px 24px #0f1b2d12;--font:"Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;--display:"Segoe UI Variable Display","Segoe UI",system-ui,sans-serif}
@media (prefers-color-scheme:dark){:root{--bg:#0d131b;--panel:#161e29;--panel2:#1e2835;--line:#2b3848;--fg:#e6ebf2;--muted:#96a4b7;--accent:#7aa5ff;--on:#06142e;--mark:#f2b90f;
 --ready:#5bd69c;--ready-bg:#10382a;--wait:#f0ba4e;--wait-bg:#3b2f10;--danger:#ff8f82;--blue-bg:#172b48;--off:#9aa6b1;--off-bg:#222c37;--shadow:0 1px 2px #0006,0 8px 24px #0005;color-scheme:dark}}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--fg);font-family:var(--font);font-size:15px;line-height:1.5}
button{font:inherit}
.top{display:flex;align-items:center;gap:12px;padding:12px 22px;background:var(--panel);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5}
.top h1{font-family:var(--display);font-size:18px;font-weight:600;margin:0;display:flex;align-items:center;gap:10px}
.top h1::before{content:"";width:14px;height:14px;border-radius:4px;background:var(--mark)}
.top .noi{color:var(--muted);font-size:13px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.top .day{margin-left:auto;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
@media (max-width:700px){.top{flex-wrap:wrap;padding:10px 14px}.top .noi{display:none}.page{padding:14px}.phieu label{font-size:23px;padding:18px 18px 0}.phieu input{padding:8px 18px 16px;font-size:17px}}
.pill{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:600;border-radius:999px;padding:3px 11px;white-space:nowrap;background:var(--ready-bg);color:var(--ready)}
.pill::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
.pill.nghi{background:var(--wait-bg);color:var(--wait)}
.btn{font-size:13.5px;font-weight:600;color:var(--fg);background:var(--panel);border:1px solid var(--line);border-radius:999px;padding:6px 14px;cursor:pointer;white-space:nowrap}
.btn:hover{border-color:var(--accent);color:var(--accent)}
.btn:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.btn:disabled{opacity:.55;cursor:default}
.btn.go{background:var(--accent);border-color:var(--accent);color:var(--on)}
.btn.go:hover{filter:brightness(1.1);color:var(--on)}
.page{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:24px;padding:22px;max-width:1180px;margin:0 auto;align-items:start}
@media (max-width:860px){.page{grid-template-columns:minmax(0,1fr)}}
.chinh{display:flex;flex-direction:column;gap:24px;min-width:0}
h2{font-family:var(--display);font-weight:600;font-size:17px;line-height:1.25;margin:0 0 10px;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
h2 small{font-family:var(--font);font-weight:400;font-size:13px;color:var(--muted)}
/* tờ phiếu xin tài liệu: thân phiếu là câu hỏi, cuống phiếu là nút gửi */
.phieu{background:var(--panel);border:1px solid var(--line);border-radius:20px;box-shadow:var(--shadow);position:relative}
.phieu:focus-within{border-color:var(--accent);box-shadow:0 0 0 3px var(--blue-bg),var(--shadow)}
.phieu label{display:block;font-family:var(--display);font-weight:600;font-size:28px;line-height:1.15;letter-spacing:-.01em;padding:22px 26px 0}
.phieu input{display:block;width:100%;border:0;background:none;color:var(--fg);font:inherit;font-size:19px;padding:10px 26px 20px;outline:none}
.phieu input::placeholder{color:var(--muted);opacity:1}
.cuong{position:relative;border-top:2px dashed var(--line);padding:14px 22px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.cuong::before,.cuong::after{content:"";position:absolute;top:-12px;width:22px;height:22px;border-radius:50%;background:var(--bg);border:1px solid var(--line)}
.cuong::before{left:-12px;clip-path:inset(0 0 0 50%)}.cuong::after{right:-12px;clip-path:inset(0 50% 0 0)}
.cuong .btn{font-size:15px;padding:9px 24px}
.cuong p{margin:0;font-size:13px;color:var(--muted);flex:1 1 240px}
.tra{border-radius:14px;padding:12px 16px;background:var(--panel);box-shadow:var(--shadow);font-weight:500}
.tra.cho{color:var(--muted);font-weight:400}
.tra.tot{background:var(--ready-bg);color:var(--ready)}
.tra.xau{background:var(--wait-bg);color:var(--wait)}
.tra .btn{margin-left:10px}
.ds{list-style:none;margin:10px 0 0;padding:0;display:flex;flex-direction:column;gap:8px}
/* một tài liệu là một tấm phiếu; cuống phiếu bên phải là việc làm được với nó */
.ve{display:grid;grid-template-columns:minmax(0,1fr) auto;background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow:hidden;position:relative}
.ve .nd{padding:10px 14px 11px;min-width:0;border-left:4px solid var(--accent)}
.ve.da .nd{border-left-color:var(--ready)}
.ve b{display:block;font-weight:600;overflow-wrap:anywhere;line-height:1.35}
.ve span{font-size:12.5px;color:var(--muted)}
.ve em{font-style:normal;font-size:12px;font-weight:600;color:var(--accent);background:var(--blue-bg);border-radius:999px;padding:0 8px;margin-right:6px}
.ve .cu{position:relative;border-left:2px dashed var(--line);display:grid;place-items:center;padding:8px 12px}
.ve .cu::before,.ve .cu::after{content:"";position:absolute;left:-8px;width:14px;height:14px;border-radius:50%;background:var(--bg);border:1px solid var(--line)}
.ve .cu::before{top:-8px}.ve .cu::after{bottom:-8px}
.trong{border:1.5px dashed var(--line);border-radius:12px;padding:12px 14px;color:var(--muted);font-size:13.5px}
.ben{background:var(--panel);border:1px solid var(--line);border-radius:20px;box-shadow:var(--shadow);min-width:0}
.ben section{padding:16px 18px 18px}.ben section+section{border-top:1px solid var(--line)}
.ben h2{font-size:15.5px}
.tn{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}
.tn li{display:grid;grid-template-columns:30px minmax(0,1fr);gap:10px;align-items:start}
.tn i{font-style:normal;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font-weight:600;font-size:13px;background:var(--blue-bg);color:var(--accent)}
.tn b{font-weight:600;font-size:14px}.tn small{color:var(--muted);font-size:12px;margin-left:6px}
.tn p{margin:0;font-size:13px;color:var(--muted);overflow-wrap:anywhere}
.dem{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:10px}
.dem div{background:var(--panel2);border-radius:12px;padding:8px 10px}
.dem b{display:block;font-family:var(--display);font-size:24px;font-weight:600;line-height:1.1;font-variant-numeric:tabular-nums}
.dem span{font-size:12.5px;color:var(--muted)}
.dem .lam b{color:var(--accent)}.dem .xong b{color:var(--ready)}
.vl{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:7px;max-height:220px;overflow-y:auto;scrollbar-width:thin}
.vl li{font-size:13.5px;line-height:1.4;padding-left:12px;border-left:3px solid var(--off);overflow-wrap:anywhere}
.vl li.lam{border-left-color:var(--accent)}.vl li.xong{border-left-color:var(--ready)}
.vl small{display:block;color:var(--muted);font-size:12px}
.nk{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px;max-height:260px;overflow-y:auto;scrollbar-width:thin;font-size:13px;line-height:1.4}
.nk li{display:grid;grid-template-columns:38px minmax(0,1fr);gap:8px}
.nk time{color:var(--muted);font-variant-numeric:tabular-nums;font-size:12px;padding-top:1px}
.nk span{overflow-wrap:anywhere}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
</style></head><body>
<header class="top">
  <h1>Trạm Bảo Long Scrap</h1>
  <span class="noi" id="noi"></span>
  <div class="day"><span class="pill" id="tt">Đang trực</span><button class="btn" id="mo-lam" type="button">Mở thư mục làm việc</button><button class="btn" id="dung" type="button">Dừng Trạm</button></div>
</header>
<main class="page">
  <div class="chinh">
    <form class="phieu" id="f" novalidate>
      <label for="q">Cần tài liệu gì?</label>
      <input id="q" autocomplete="off" maxlength="300" placeholder="Ví dụ: hợp đồng Nguyễn Văn A, báo giá công ty ABC phường Tân Định">
      <div class="cuong"><button class="btn go" id="tim" type="submit">Tìm và lấy về</button><p>Gõ không dấu cũng được. Chỉ một tài liệu khớp thì máy chủ đưa về luôn; nhiều tài liệu thì anh chị chọn.</p></div>
    </form>
    <div id="kq" hidden><div class="tra" id="tra" role="status" aria-live="polite"></div><ul class="ds" id="ds"></ul></div>
    <section>
      <h2>Tài liệu đã lấy <small id="so-nhan"></small></h2>
      <ul class="ds" id="nhan"></ul>
    </section>
  </div>
  <aside class="ben">
    <section><h2>Trợ lý trên máy này</h2><ul class="tn" id="tn"></ul></section>
    <section><h2>Việc anh Cường giao</h2>
      <div class="dem"><div><b id="n-cho">0</b><span>Chờ nhận</span></div><div class="lam"><b id="n-lam">0</b><span>Đang làm</span></div><div class="xong"><b id="n-xong">0</b><span>Đã xong</span></div></div>
      <ul class="vl" id="vl"></ul></section>
    <section><h2>Vừa xảy ra</h2><ol class="nk" id="nk"></ol></section>
  </aside>
</main>
<script>
const $=i=>document.getElementById(i),esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const post=(u,b)=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json','X-Tram':'1'},body:JSON.stringify(b||{})}).then(r=>r.json()).catch(()=>({loi:'Trạm không trả lời. Mở lại Tram.exe.'}));
const ago=t=>{const s=Math.max(0,Date.now()/1000-t);return s<90?'vừa xong':s<3600?Math.round(s/60)+' phút trước':s<86400?Math.round(s/3600)+' giờ trước':Math.round(s/86400)+' ngày trước'};
let cho=null,het=0,khoa='';
function bao(cls,html){$('kq').hidden=false;$('tra').className='tra '+cls;$('tra').innerHTML=html}
function ve(x,nut){return'<li class="ve"><div class="nd"><b>'+esc(x.ten)+'</b><span>'+(x.loai?'<em>'+esc(x.loai)+'</em>':'')+esc(x.thu_muc)+', '+esc(x.ngay)+', '+x.kb+' KB'+(x.quyen==='duyet'?', cần anh Cường duyệt':'')+'</span></div><div class="cu">'+nut+'</div></li>'}
async function gui(b){
  $('tim').disabled=true;$('ds').innerHTML='';bao('cho','Đã gửi về máy chủ, đang chờ trả lời. Thường mất 10 đến 30 giây.');
  const j=await post('/api/xin',b);if(j.loi){bao('xau',esc(j.loi));$('tim').disabled=false;return}
  cho=j.ma;het=Date.now()+180000}
async function xem(){
  if(!cho)return;
  let j={};try{j=await (await fetch('/api/tra?ma='+cho)).json()}catch(e){}
  if(!j.tt){if(Date.now()>het){cho=null;$('tim').disabled=false;bao('xau','Máy chủ chưa trả lời. Kiểm tra Syncthing đang chạy và máy chủ đang bật, rồi thử lại.')}return}
  cho=null;$('tim').disabled=false;const ds=j.ds||[];
  if(j.tt==='da-giao'){const ten=String(j.file||'').split('/').pop();bao('tot','Đã lấy về: '+esc(ten)+' <button class="btn" type="button" data-mo="'+esc(ten)+'">Mở file</button>');$('q').value='';tai()}
  else if(j.tt==='chon'){bao('','Có '+ds.length+' tài liệu khớp. Bấm Lấy ở tài liệu anh chị cần.');$('ds').innerHTML=ds.map(x=>ve(x,'<button class="btn go" type="button" data-chon="'+x.id+'">Lấy</button>')).join('')}
  else bao(j.tt==='cho-duyet'?'':'xau',esc(j.loi||j.chinh||'Máy chủ chưa trả lời được.'))}
$('f').addEventListener('submit',e=>{e.preventDefault();const q=$('q').value.trim();if(q.length<2){bao('xau','Viết tên khách, số hợp đồng hoặc địa chỉ của tài liệu cần lấy.');return}gui({hoi:q})});
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;
  if(b.dataset.chon)gui({chon:+b.dataset.chon});
  else if(b.dataset.mo!=null){const j=await post('/api/mo',{ten:b.dataset.mo});if(j.loi)bao('xau',esc(j.loi))}
  else if(b.id==='mo-lam')post('/api/mo',{noi:'lam'});
  else if(b.id==='dung'){if(confirm('Dừng Trạm? Trợ lý trên máy này sẽ thôi nhận việc cho tới khi mở lại Tram.exe.')){await post('/api/dung');document.body.innerHTML='<p style="padding:40px;font-size:18px">Trạm đã dừng. Đóng cửa sổ này; bấm đúp Tram.exe để chạy lại.</p>'}}});
async function tai(){
  let s;try{s=await (await fetch('/api/tt')).json()}catch(e){$('tt').className='pill nghi';$('tt').textContent='Trạm đã dừng';return}
  $('noi').textContent=s.thu_muc;$('tt').className='pill'+(s.song?'':' nghi');$('tt').textContent=s.song?'Đang trực':'Trợ lý đã dừng';
  const k=JSON.stringify([s.tac_nhan,s.viec,s.nhan,s.nhat_ky.length&&s.nhat_ky[0],Math.floor(Date.now()/60000)]);if(k===khoa)return;khoa=k;
  $('tn').innerHTML=s.tac_nhan.map(t=>'<li><i aria-hidden="true">'+esc(t.ten.slice(-1).toUpperCase())+'</i><div><b>'+esc(t.ten)+'</b><small>'+(t.vai?'vai '+esc(t.vai):'việc chung')+'</small><p>'+esc(t.viec)+'</p></div></li>').join('')||'<li class="trong">Chưa có trợ lý nào vào ca.</li>';
  ['cho','lam','xong'].forEach(x=>{$('n-'+x).textContent=s.viec[x].so});
  const vs=s.viec.lam.ds.concat(s.viec.cho.ds,s.viec.xong.ds).slice(0,10);
  $('vl').innerHTML=vs.map(v=>'<li class="'+v.tt+'">'+esc(v.ten)+'<small>'+({cho:'chờ nhận',lam:'đang làm',xong:'xong'}[v.tt])+', '+ago(v.luc)+(v.ket_qua?'. '+esc(v.ket_qua):'')+'</small></li>').join('')||'<li class="trong" style="border-left:1.5px dashed var(--line)">Chưa có việc nào. Việc anh Cường giao sẽ hiện ở đây, trợ lý tự nhận và làm.</li>';
  $('so-nhan').textContent=s.so_nhan?s.so_nhan+' file':'';
  $('nhan').innerHTML=s.nhan.map(x=>'<li class="ve da"><div class="nd"><b>'+esc(x.ten)+'</b><span>lấy '+ago(x.luc)+', '+x.kb+' KB</span></div><div class="cu"><button class="btn" type="button" data-mo="'+esc(x.ten)+'">Mở</button></div></li>').join('')+(s.so_nhan?'<li><button class="btn" type="button" data-mo="">Mở thư mục tài liệu đã lấy</button></li>':'<li class="trong">Chưa lấy tài liệu nào. Gõ tên tài liệu ở ô trên; file lấy về sẽ nằm ở đây.</li>');
  $('nk').innerHTML=s.nhat_ky.map(n=>'<li><time>'+esc(n.luc)+'</time><span>'+(n.ai!=='tram'?'<b>'+esc(n.ai)+'</b> ':'')+esc(n.loi)+'</span></li>').join('')||'<li>Chưa có gì.</li>'}
tai();setInterval(tai,2500);setInterval(xem,1500);$('q').focus();
</script></body></html>
'''
