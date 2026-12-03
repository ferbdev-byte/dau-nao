# -*- coding: utf-8 -*-
"""B24 (T005): khung "không roll back": bấm qua MỌI dòng của tests/mau-giao-dien/bang-ke.tsv, sau mỗi bước không còn dấu nào của giao diện cũ.

- Sổ ca tests/khung.py CA: mỗi PR màn đăng ký ca theo ID hay dải ID (khung.dang_ky_ca), kèm bộ dữ liệu và các chế độ ca chạy.
- Khung truyền cho ca chế độ (che_do) và cỡ (co) của lần mở đang chạy; hai giá trị này là tham số khung dùng để mở trình duyệt, không đọc
  từ trang (analyze-4 C15).
- Đọc kết quả theo loại màn của dòng (research R-04): màn web đọc DOM; phục vụ trang, hộp, khay, dòng lệnh, biểu tượng, tài liệu thì ca trả
  về chữ nó đọc được (lời máy chủ, hop._ve, khay._ve, chữ in ra, lệnh dựng, tệp tài liệu) và khung tìm dấu cũ trong chữ đó.
- Gom lần mở (research R-05): mỗi tổ hợp chế độ × cỡ mở trình duyệt MỘT lần, đi qua mọi màn bằng #man=; tối đa 6 lần mở.
- PR trung gian: dòng chưa có ca ghi "chưa có ca", bài không hỏng. PR cuối (không còn tram/kieu_moi.py): dòng chưa có ca là HỎNG.
"""
import glob
import importlib
import re

from khung import *  # noqa: F401,F403
import khung as K

MAU = os.path.join(GOC, 'tests', 'mau-giao-dien')
LAN_MO = ((1, 'thuong', '1366x768'), (2, 'thuong', '1366x690'), (3, 'thuong', '1280x720'), (4, 'thuong', 'phong-200'),
          (5, 'khong-webgl', '1366x768'), (6, 'giam', '1366x768'))
CHE_DO_CUA_LAN = {1: 'thuong', 5: 'khong-webgl', 6: 'giam'}           # lần 2 đến 4 chỉ chạy phép "bấm được" và dấu cũ, không chạy ca
MAN = ('khoa', 'hom-nay', 'ho-so', 'de-file', 'kho', 'gui', 'xoa', 'may-nay', 'tro-ly', 'gap-chuyen', 'so-sach', 'chia-se', 'viec-giao',
       'an-giang', 'van-phong', 'duyet')                                       # tên màn ở contracts/trang-va-may-chu-ban-viec.md (analyze-1 C8)
MAN_CUA = {'M02': 'khoa', 'M06': 'hom-nay', 'M07': 'ho-so', 'M08': 'de-file', 'M09': 'kho', 'M10': 'gui', 'M11': 'xoa', 'M13': 'may-nay',
           'M14': 'tro-ly', 'M16': 'gap-chuyen', 'M17': 'so-sach', 'M18': 'chia-se', 'M19': 'viec-giao', 'M20': 'an-giang', 'M21': 'van-phong',
           'M35': 'duyet'}
WEB = {'M%02d' % i for i in range(1, 24)} | {'M26', 'M35'}                 # M01 đến M23, M26: màn web, đọc DOM


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def pr_cuoi():
    return not os.path.exists(os.path.join(GOC, 'tram', 'kieu_moi.py'))


def doc_bang_ke():
    p = os.path.join(MAU, 'bang-ke.tsv')
    if not os.path.isfile(p):
        raise AssertionError('thiếu tests/mau-giao-dien/bang-ke.tsv: chạy python cong-cu/mau-giao-dien.py')
    with open(p, encoding='utf-8') as f:
        ds = [d.rstrip('\n').split('\t') for d in f if d.strip() and not d.startswith('# ')]
    return [dict(zip(ds[0], d)) for d in ds[1:]]


def doc_dau_cu():
    p = os.path.join(MAU, 'dau-cu.txt')
    if not os.path.isfile(p):
        raise AssertionError('thiếu tests/mau-giao-dien/dau-cu.txt: chạy python cong-cu/mau-giao-dien.py')
    with open(p, encoding='utf-8') as f:
        return [tuple(d.rstrip('\n').split('\t')) for d in f if d.strip() and not d.startswith('# ')]


def nap_ca():
    """Nạp mọi tests/test_b24_*.py để các PR màn kịp đăng ký ca vào khung.CA (chạy riêng bài này cũng đủ ca)."""
    for p in sorted(glob.glob(os.path.join(GOC, 'tests', 'test_b24_*.py'))):
        importlib.import_module(os.path.splitext(os.path.basename(p))[0])
    return K.CA


def lich(dong, ca_cua):
    """Lịch chạy, hàm thuần. Trả về ({lần mở: [(id, ca)]}, [(id, ca)] chạy ngoài trình duyệt, [id chưa có ca]).
    Lần 1 chạy ca 'thuong' của mọi dòng màn web; lần 5, 6 chạy ca 'khong-webgl', 'giam' của dòng màn web; lần 2-4 không chạy ca."""
    lan, ngoai, chua = {n: [] for n, _, _ in LAN_MO}, [], []
    for d in dong:
        if d['loai'] not in ('man-moi', 'c'):
            continue
        ds = ca_cua(d['id'])
        if not ds:
            chua.append(d['id'])
            continue
        for c in ds:
            if d['man'] not in WEB:
                ngoai.append((d['id'], c))
                continue
            for n, cd in CHE_DO_CUA_LAN.items():
                if cd in c['che_do']:
                    lan[n].append((d['id'], c))
    return lan, ngoai, chua


def thieu_che_do(dong, ca_cua):
    """Dòng W màn web có ca mà không ca nào chạy ở lần mở 5 (khong-webgl) hay lần mở 6 (giam) (analyze-4 C15)."""
    ra = []
    for d in dong:
        if d['id'].startswith('W-') and d['man'] in WEB and d['loai'] in ('man-moi', 'c'):
            ds = ca_cua(d['id'])
            if ds and not all(any(cd in c['che_do'] for c in ds) for cd in ('khong-webgl', 'giam')):
                ra.append(d['id'])
    return ra


class Ctx:
    """Cái khung đưa cho ca: che_do, co, lan là tham số của lần mở (không đọc từ trang), cùng vài thao tác trên trang thử."""

    def __init__(self, td, lan, che_do, co):
        self.td, self.lan, self.che_do, self.co, self.bo_dang = td, lan, che_do, co, 'du-man'

    def tinh(self, js):
        return self.td.tinh(js)

    def phim(self, ten):
        return self.td.phim(ten)

    def man(self, ten):
        # cùng #man= thì trình duyệt không làm gì (không có hashchange): khỏi chờ, khung gọi việc này trước mọi dòng (giữ phần B24 dưới trần)
        self.td.tinh("(function(h){if(location.hash==='#'+h)return 0;location.hash=h;return new Promise(function(r){requestAnimationFrame(function(){"
                     "requestAnimationFrame(function(){setTimeout(r,50)})})})})('man=%s')" % ten)

    def bo(self, ten):
        """Đổi bộ dữ liệu trong cùng lần mở: trang thử gọi đường thử /__thu/bo rồi tải lại trong cùng cửa sổ (research R-05)."""
        if ten != self.bo_dang:
            self.td.tinh("fetch('/__thu/bo?ten=%s').then(function(r){if(!r.ok)throw new Error('đường thử /__thu/bo: '+r.status)})" % ten)
            self.td.tai_lai()
            self.bo_dang = ten


KIEM_JS = r"""(function(o){
 var r={co:false,dau:[],bam:[],ten:[],cat:[],trang_thai:null,phim:null,chu:''};
 var hien=function(e){if(!e.getClientRects().length)return false;var s=getComputedStyle(e);return s.visibility!=='hidden'&&s.display!=='none'};
 var m=document.querySelector('[data-man="'+o.man+'"]');r.co=!!(m&&!m.hidden&&hien(m));
 var noi=document.body?document.body.innerText:'';r.chu=o.chu?noi:'';
 var thuoc=[].map.call(document.querySelectorAll('[src],[href],[action],[data]'),function(e){return ['src','href','action','data'].map(function(a){return e.getAttribute(a)||''})}).reduce(function(a,b){return a.concat(b)},[]);
 var tai=performance.getEntriesByType('resource').map(function(e){return e.name});
 o.dau.forEach(function(d){var t=d[0],v=d[1],c=false;
  if(t==='id')c=!!document.getElementById(v);
  else if(t==='chu')c=noi.indexOf(v)>=0;
  else if(t==='duong'&&v.charAt(0)==='/')c=thuoc.some(function(x){return x===v||x.indexOf(v+'?')===0||x.indexOf(v+'#')===0})||tai.some(function(x){try{return new URL(x).pathname===v}catch(e){return false}});
  else c=thuoc.concat(tai).some(function(x){return x.indexOf(v)>=0});
  if(c)r.dau.push(d)});
 var mo=function(e){return e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(e.className&&typeof e.className==='string'?'.'+e.className.trim().split(/\s+/).join('.'):'')+' "'+(e.textContent||'').trim().slice(0,40)+'"'};
 var ten=function(e){var l=e.getAttribute('aria-labelledby');if(l){var x=l.split(/\s+/).map(function(i){var n=document.getElementById(i);return n?n.textContent:''}).join(' ').trim();if(x)return x}
  var a=(e.getAttribute('aria-label')||'').trim();if(a)return a;if(e.labels&&e.labels.length)return [].map.call(e.labels,function(x){return x.textContent}).join(' ').trim();
  if(/^(submit|button|reset)$/.test(e.type||'')&&e.value)return e.value;var t=(e.innerText||e.textContent||'').trim();if(t)return t;
  var i=e.querySelector&&e.querySelector('img[alt]');return (i&&i.alt)||(e.getAttribute('title')||'').trim()||(e.getAttribute('placeholder')||'').trim()};
 var bam=[].filter.call(document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[tabindex]:not([tabindex="-1"])'),function(e){return hien(e)&&!e.disabled&&!e.closest('[inert],[aria-hidden=true]')});
 if(o.bam)bam.forEach(function(e){var ok=function(){var b=e.getBoundingClientRect(),p=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);return !!p&&(p===e||e.contains(p))};
  if(!ok()){e.scrollIntoView({block:'center',inline:'center'});if(!ok())r.bam.push(mo(e))}});
 if(o.ten){bam.forEach(function(e){if(!ten(e))r.ten.push(mo(e))});r.trang_thai=!!document.querySelector('[role=status],[role=alert],[aria-live]');r.so_bam=bam.length}
 if(o.cat)[].forEach.call(document.querySelectorAll('body *'),function(e){if(!hien(e))return;var cs=getComputedStyle(e);
  if([].some.call(e.childNodes,function(n){return n.nodeType===3&&n.textContent.trim()})&&e.scrollWidth>e.clientWidth+1&&/hidden|clip/.test(cs.overflowX))r.cat.push(mo(e))});
 return r})"""


def kiem_trang(ctx, man, dau, bam=False, ten=False, cat=False, chu=False):
    return ctx.tinh('%s(%s)' % (KIEM_JS, json.dumps({'man': man, 'dau': dau, 'bam': bam, 'ten': ten, 'cat': cat, 'chu': chu}, ensure_ascii=False)))


def tim_dau(chu, dau):
    """Dấu cũ trong chữ một ca ngoài trình duyệt trả về (lời máy chủ, hop._ve, khay._ve, chữ in ra, lệnh dựng, tài liệu)."""
    chu = chu or ''
    # dấu id ngắn ("o", "san") là chuỗi con của mọi câu tiếng Việt: trong chữ, id chỉ tính khi được trỏ tới (id="o", #o)
    return [d for d in dau if (re.search('id=["\']%s["\']|#%s(?![\\w-])' % ((re.escape(d[1]),) * 2), chu) if d[0] == 'id' else d[1] in chu)]


def chay_khung(dong, ca_cua, dau, mo, url, loai_tru=lambda s: False):
    """Chạy khung. mo(che_do, co) mở một trình duyệt (có tinh, phim, den, tai_lai, dong, loi). Trả về bản tổng kết; mọi lỗi nằm ở 'loi'."""
    lan, ngoai, chua = lich(dong, ca_cua)
    kq = {'lan_mo': 0, 'da_bam': set(), 'chua_co_ca': chua, 'loi': [], 'man_chua_co': set()}
    for ma, c in ngoai:                     # ca ngoài trình duyệt: một lần, không chế độ, không cỡ
        try:
            chu = c['ham'](Ctx(None, None, None, None))
            kq['loi'] += ['%s: dấu cũ %s' % (ma, d) for d in tim_dau(chu, dau)]
            kq['da_bam'].add(ma)
        except AssertionError as e:
            kq['loi'].append('%s: %s' % (ma, e))
    for n, che_do, co in LAN_MO:
        td = mo(che_do, co)
        kq['lan_mo'] += 1
        try:
            ctx = Ctx(td, n, che_do, co)
            td.den(url)
            for m in MAN:
                ctx.man(m)
                r = kiem_trang(ctx, m, dau, bam=n <= 4, ten=n == 1, cat=n == 4)
                if not r['co']:
                    kq['man_chua_co'].add(m)
                kq['loi'] += ['lần %d, màn %s: dấu cũ %s' % (n, m, d) for d in r['dau']]
                kq['loi'] += ['lần %d (%s), màn %s: không bấm được %s' % (n, co, m, e) for e in r['bam']]
                kq['loi'] += ['lần %d, màn %s: chữ bị cắt mất %s' % (n, m, e) for e in r['cat']]
                if n == 1 and r['co']:
                    kq['loi'] += ['màn %s: phần tử không có tên truy cập %s' % (m, e) for e in r['ten']]
                    if not r['trang_thai']:
                        kq['loi'].append('màn %s: không có vùng trạng thái (role=status, aria-live)' % m)
                    if r.get('so_bam'):
                        ctx.phim('Tab')
                        if not ctx.tinh("(function(e){return !!e&&e!==document.body&&e.getClientRects().length>0})(document.activeElement)"):
                            kq['loi'].append('màn %s: phím Tab không đưa tiêu điểm tới phần tử nào' % m)
            for ma, c in sorted(lan[n], key=lambda x: (x[1]['bo'] != 'du-man', x[1]['bo'])):   # ca cùng bộ dữ liệu đi liền: ít lần đổi bộ (tải lại trang)
                ctx.bo(c['bo'])
                ctx.man(MAN_CUA.get(next((d['man'] for d in dong if d['id'] == ma), ''), 'hom-nay'))
                try:
                    c['ham'](ctx)
                    kq['da_bam'].add(ma)
                except AssertionError as e:
                    kq['loi'].append('lần %d (%s), %s: %s' % (n, che_do, ma, e))
                r = kiem_trang(ctx, '', dau)
                kq['loi'] += ['lần %d, %s: dấu cũ %s' % (n, ma, d) for d in r['dau']]
            ctx.bo('du-man')                # lần mở sau bắt đầu ở bộ mặc định (Ctx mới coi máy chủ đang ở du-man)
            if n == 1:                      # bộ "đã lên Drive": không câu nào giới thiệu "thư mục làm việc" là nơi làm việc (FR-043; analyze-2 E24)
                ctx.bo('da-len-drive')
                for m in MAN:
                    ctx.man(m)
                    for cau in re.split(r'(?<=[.!?])\s+|\n', kiem_trang(ctx, m, [], chu=True)['chu']):
                        if re.search('thư mục làm việc', cau, re.I) and not loai_tru(cau):
                            kq['loi'].append('bộ đã lên Drive, màn %s: "%s"' % (m, cau.strip()[:120]))
                ctx.bo('du-man')
            kq['loi'] += ['lần %d: lỗi JavaScript %s' % (n, x) for x in td.loi if not (che_do == 'khong-webgl' and 'WebGL' in x)]
        finally:
            td.dong()
    if pr_cuoi():
        kq['loi'] += ['PR cuối: dòng chưa có ca %s' % i for i in chua]
        kq['loi'] += ['PR cuối: màn chưa có %s' % m for m in sorted(kq['man_chua_co'])]
    return kq


class TrinhDuyetGia:
    """Trình duyệt giả cho bài tự kiểm khung: ghi lại lần mở và trả về trang trống."""
    mo = []

    def __init__(self, che_do, co):
        self.che_do, self.co, self.loi = che_do, co, []
        TrinhDuyetGia.mo.append((che_do, co))

    def den(self, url):
        pass

    def tai_lai(self):
        pass

    def phim(self, ten):
        pass

    def dong(self):
        pass

    def tinh(self, js):
        return {'co': False, 'dau': [], 'bam': [], 'ten': [], 'cat': [], 'trang_thai': None, 'chu': ''} if js.startswith(KIEM_JS[:20]) else None


class B24KhongLui(unittest.TestCase):

    def test_tu_kiem_ca_chi_khai_khong_webgl_chi_chay_o_lan_mo_5(self):
        self.assertTrue(hasattr(K, 'CA') and hasattr(K, 'dang_ky_ca'), 'thiếu sổ ca CA ở tests/khung.py')
        goi = []
        ca = {'ma': 'W-901', 'ham': lambda t: goi.append((t.lan, t.che_do, t.co)), 'bo': 'du-man', 'che_do': ('khong-webgl',)}
        dong = [{'id': 'W-901', 'loai': 'man-moi', 'man': 'M06'}, {'id': 'W-902', 'loai': 'man-moi', 'man': 'M06'}]
        TrinhDuyetGia.mo = []
        kq = chay_khung(dong, lambda i: [ca] if i == 'W-901' else [], [], TrinhDuyetGia, 'http://127.0.0.1:1/')
        self.assertEqual(goi, [(5, 'khong-webgl', '1366x768')], 'ca khai riêng khong-webgl chỉ chạy ở lần mở 5, nhận che_do và co từ khung')
        self.assertEqual(kq['lan_mo'], 6)
        self.assertEqual(TrinhDuyetGia.mo, [(c, s) for _, c, s in LAN_MO])
        self.assertEqual((kq['chua_co_ca'], kq['da_bam']), (['W-902'], {'W-901'}))
        self.assertEqual(thieu_che_do(dong, lambda i: [ca] if i == 'W-901' else []), ['W-901'], 'dòng W thiếu ca ở lần mở 6 thì bài thấy')

    def test_tu_kiem_ca_ngoai_trinh_duyet_doc_chu_tim_dau_cu(self):
        ca = {'ma': 'H-901', 'ham': lambda t: 'Hộp: mở /cu để về giao diện cũ', 'bo': 'du-man', 'che_do': K.CHE_DO}
        dong = [{'id': 'H-901', 'loai': 'man-moi', 'man': 'M27'}]
        kq = chay_khung(dong, lambda i: [ca], [('chu', 'giao diện cũ', 'x')], TrinhDuyetGia, 'http://127.0.0.1:1/')
        self.assertEqual(kq['loi'], ["H-901: dấu cũ ('chu', 'giao diện cũ', 'x')"])

    def test_tu_kiem_dau_id_chi_tinh_khi_tro_toi(self):
        dau = [('id', 'o', 'x'), ('id', 'san', 'x')]
        self.assertEqual(tim_dau('Chọn thư mục đồng bộ, sẵn sàng, o san', dau), [], 'id ngắn nằm trong lời thường thì không phải dấu cũ')
        self.assertEqual(tim_dau('<div id="o">', dau), [dau[0]])
        self.assertEqual(tim_dau("document.querySelector('#san')", dau), [dau[1]])
        self.assertEqual(tim_dau('#san-moi', dau), [])

    def test_moi_dong_w_co_ca_o_moi_che_do(self):
        dong = doc_bang_ke()
        nap_ca()
        self.assertEqual(thieu_che_do(dong, K.ca_cua), [], 'mỗi dòng W phải có ít nhất một ca chạy ở mỗi chế độ (analyze-4 C15)')

    def test_dau_cu_con_trong_nguon_cu(self):
        if pr_cuoi() and not os.path.isdir(os.path.join(GOC, 'van-phong', 'src', 'ban-moi')):
            self.skipTest('sau PR cuối không còn nguồn giao diện cũ: dau-cu.txt ở lại cho bài hồi quy')
        mat = []
        for loai, gt, nguon in doc_dau_cu():
            with open(os.path.join(GOC, nguon), encoding='utf-8') as f:
                if gt not in f.read():
                    mat.append((loai, gt, nguon))
        self.assertEqual(mat, [], 'dấu cũ không còn trong nguồn cũ ở HEAD: chạy python cong-cu/mau-giao-dien.py để dựng lại dau-cu.txt')

    @unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
    def test_tai_xong_cho_api_state_ve_roi_moi_doc(self):
        """Review B24-1b PHẢI SỬA 1: trang vẽ trạng thái sau khi /api/state trả lời, tức sau sự kiện load. Khung (den, tai_lai) phải chờ lời trả đó
        rồi mới cho ca đọc, kể cả khi máy chủ trả chậm; không thì ca đọc chữ có sẵn trong HTML."""
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0')

        class Cham(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path == '/api/state':
                    time.sleep(1.5)
                    b = json.dumps({'chu': 'đã về'}).encode('utf-8')
                    kieu = 'application/json'
                else:
                    b = ("<!doctype html><html><head><meta charset='utf-8'></head><body><p id='x'>chưa rõ</p><script>"
                         "fetch('/api/state').then(function(r){return r.json()}).then(function(j){document.getElementById('x').textContent=j.chu})"
                         "</script></body></html>").encode('utf-8')
                    kieu = 'text/html; charset=utf-8'
                self.send_response(200)
                self.send_header('Content-Type', kieu)
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)
        sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Cham)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close()))
        td = K.TrinhDuyet('thuong', '1366x768')
        try:
            td.den('http://127.0.0.1:%d/' % sv.server_address[1])
            self.assertEqual(td.tinh("document.getElementById('x').textContent"), 'đã về', 'den() về trước khi trang vẽ lời /api/state')
            td.tai_lai()
            self.assertEqual(td.tinh("document.getElementById('x').textContent"), 'đã về', 'tai_lai() về trước khi trang vẽ lời /api/state')
        finally:
            td.dong()

    @unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
    def test_bam_qua_moi_dong_khong_con_dau_cu(self):
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0 (analyze-2 C11)')
        dong, dau = doc_bang_ke(), doc_dau_cu()
        nap_ca()
        url = K.ban_viec_thu(self, bo='du-man')
        K.bat_co(self)
        sp = importlib.util.spec_from_file_location('mau_giao_dien', os.path.join(GOC, 'cong-cu', 'mau-giao-dien.py'))
        cc = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(cc)
        kho = cc.Kho((), cc.doc_loai_tru())
        t0 = time.time()
        kq = chay_khung(dong, K.ca_cua, dau, K.TrinhDuyet, url, lambda s: kho.tru({'tep': '', 'ham': '', 'chu': cc.chuan(s)}))
        print('\nKhung không lùi: %d dòng đã bấm, %d dòng chưa có ca, %d màn chưa có, %d lần mở trình duyệt, %.1f giây'
              % (len(kq['da_bam']), len(kq['chua_co_ca']), len(kq['man_chua_co']), kq['lan_mo'], time.time() - t0), file=sys.stderr)
        self.assertLessEqual(kq['lan_mo'], 6, 'khung mở trình duyệt tối đa 6 lần (research R-05)')
        self.assertEqual(kq['loi'], [])
