# -*- coding: utf-8 -*-
"""B24 (T005): khung "không roll back": bấm qua MỌI dòng của tests/mau-giao-dien/bang-ke.tsv, sau mỗi bước không còn dấu nào của giao diện cũ.

- Sổ ca tests/khung.py CA: mỗi PR màn đăng ký ca theo ID hay dải ID (khung.dang_ky_ca), kèm bộ dữ liệu và các chế độ ca chạy.
- Khung truyền cho ca chế độ (che_do) và cỡ (co) của lần mở đang chạy; hai giá trị này là tham số khung dùng để mở trình duyệt, không đọc
  từ trang (analyze-4 C15).
- Đọc kết quả theo loại màn của dòng (research R-04): màn web đọc DOM; phục vụ trang, hộp, khay, dòng lệnh, biểu tượng, tài liệu thì ca trả
  về chữ nó đọc được (lời máy chủ, hop._ve, khay._ve, chữ in ra, lệnh dựng, tệp tài liệu) và khung tìm dấu cũ trong chữ đó.
- Gom lần mở (research R-05): mỗi tổ hợp chế độ × cỡ mở trình duyệt MỘT lần, đi qua mọi màn bằng #man=; tối đa 6 lần mở.
- Chạy song song (B24-NHANH): bài thật chia các lần mở thành phần (NHOM), mỗi nhóm một tiến trình con có kho tạm, Bàn Việc thử và trình
  duyệt riêng, nên ca đổi trạng thái máy chủ không giẫm nhau. Một lần mở có thể chia ca theo hàm ca cho hai tiến trình; lần 2-4 dùng chung
  một trình duyệt (đổi cỡ bằng DevTools). Tổng số lần mở vẫn không quá 6.
- PR trung gian: dòng chưa có ca ghi "chưa có ca", bài không hỏng. PR cuối (không còn tram/kieu_moi.py): dòng chưa có ca là HỎNG.
"""
import glob
import importlib
import re
import subprocess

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
# Phần của bài thật: (lần mở, phần k, chia K): phần k của K lần mở n chạy các hàm ca thứ i với i % K == k; phần k=0 chạy thêm phép kiểm theo
# màn. Mỗi nhóm một tiến trình (nhóm đầu ở tiến trình bộ kiểm, kèm ca ngoài trình duyệt); các phần liền nhau cùng chế độ dùng chung trình
# duyệt. Máy nhiều lõi (máy host): 6 tiến trình, mở 1 + 1 (lần 2-4 và lần 1 phần 2 chung một trình duyệt) + 2 + 2 = 6 lần. Máy ít lõi (CI 2
# lõi vẽ WebGL bằng CPU): 2 tiến trình, mỗi tiến trình mở 3 lần; 6 trình duyệt cùng lúc trên 2 lõi thì giành nhau tới quá hạn chờ.
NHOM_6 = (((1, 0, 2),), ((2, 0, 1), (3, 0, 1), (4, 0, 1), (1, 1, 2)), ((5, 0, 2),), ((5, 1, 2),), ((6, 0, 2),), ((6, 1, 2),))
NHOM_2 = (((1, 0, 2), (5, 0, 2), (6, 0, 2)), ((2, 0, 1), (3, 0, 1), (4, 0, 1), (1, 1, 2), (5, 1, 2), (6, 1, 2)))
NHOM = NHOM_6 if (os.cpu_count() or 1) >= 8 else NHOM_2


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


def chay_khung(dong, ca_cua, dau, mo, url, loai_tru=lambda s: False, phan=None, ngoai=True):
    """Chạy khung. mo(che_do, co) mở một trình duyệt (có tinh, phim, den, tai_lai, doi_co, dong, loi). Trả về bản tổng kết; mọi lỗi nằm ở 'loi'.
    phan: chỉ chạy các phần (lần mở, k, K) này, phần liền nhau cùng chế độ dùng chung trình duyệt, không xét điều kiện PR cuối (người gộp xét).
    ngoai: chạy ca ngoài trình duyệt."""
    lan, ca_ngoai, chua = lich(dong, ca_cua)
    kq = {'lan_mo': 0, 'da_bam': set(), 'chua_co_ca': chua, 'loi': [], 'man_chua_co': set(), 'chay': []}
    for ma, c in ca_ngoai if ngoai else ():   # ca ngoài trình duyệt: một lần, không chế độ, không cỡ
        try:
            chu = c['ham'](Ctx(None, None, None, None))
            kq['loi'] += ['%s: dấu cũ %s' % (ma, d) for d in tim_dau(chu, dau)]
            kq['da_bam'].add(ma)
        except AssertionError as e:
            kq['loi'].append('%s: %s' % (ma, e))
    cua = {n: (cd, co) for n, cd, co in LAN_MO}
    ds = [(n, 0, 1) for n, _, _ in LAN_MO] if phan is None else phan
    td = None
    for i, (n, k, chia) in enumerate(ds):
        che_do, co = cua[n]
        dung_lai = td and phan is not None and cua[ds[i - 1][0]][0] == che_do
        if not dung_lai:
            td = mo(che_do, co)
            kq['lan_mo'] += 1
        cuoi = i + 1 == len(ds) or phan is None or cua[ds[i + 1][0]][0] != che_do
        try:
            if dung_lai:
                td.doi_co(co)               # cùng chế độ: dùng lại trình duyệt, đổi cỡ rồi tải lại trang (den)
            ctx = Ctx(td, n, che_do, co)
            td.den(url)
            for m in MAN if k == 0 else ():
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
            goc = lambda c: getattr(c['ham'], '__wrapped__', c['ham'])   # noqa: E731  chia theo hàm gốc: một hàm bọc mot_lan nhiều lần vẫn ở một phần
            thu_tu = {h: j % chia for j, h in enumerate(dict.fromkeys(goc(c) for _, c in lan[n]))}
            cua_phan = [x for x in lan[n] if thu_tu[goc(x[1])] == k]
            for ma, c in sorted(cua_phan, key=lambda x: (x[1]['bo'] != 'du-man', x[1]['bo'])):   # ca cùng bộ dữ liệu đi liền: ít lần đổi bộ (tải lại trang)
                kq['chay'].append(dau_ca(n, ma, c))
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
            if n == 1 and k == 0:           # bộ "đã lên Drive": không câu nào giới thiệu "thư mục làm việc" là nơi làm việc (FR-043; analyze-2 E24)
                ctx.bo('da-len-drive')
                for m in MAN:
                    ctx.man(m)
                    for cau in re.split(r'(?<=[.!?])\s+|\n', kiem_trang(ctx, m, [], chu=True)['chu']):
                        if re.search('thư mục làm việc', cau, re.I) and not loai_tru(cau):
                            kq['loi'].append('bộ đã lên Drive, màn %s: "%s"' % (m, cau.strip()[:120]))
                ctx.bo('du-man')
            kq['loi'] += ['lần %d: lỗi JavaScript %s' % (n, x) for x in td.loi if not (che_do == 'khong-webgl' and 'WebGL' in x)]
            del td.loi[:]
        except BaseException:
            cuoi = True
            raise
        finally:
            if cuoi:
                td.dong()
    if phan is None:
        xet_pr_cuoi(kq)
    return kq


def dau_ca(n, ma, c):
    return '%d %s %s %s' % (n, ma, c['ham'].__name__, c['bo'])


def giet(p):
    """Dừng tiến trình con cùng các trình duyệt nó mở: kill thường chỉ dừng Python, Chrome con ở lại vẽ trang 3D và hỏi máy chủ mãi."""
    if os.name == 'nt':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        os.killpg(p.pid, 9)
    p.wait()


def xet_pr_cuoi(kq):
    if pr_cuoi():
        kq['loi'] += ['PR cuối: dòng chưa có ca %s' % i for i in kq['chua_co_ca']]
        kq['loi'] += ['PR cuối: màn chưa có %s' % m for m in sorted(kq['man_chua_co'])]


def chuan_bi(tc):
    """Bàn Việc thử, cờ giao diện mới và luật loại trừ cho bài thật. Trả về (dòng bảng kê, dấu cũ, địa chỉ, loai_tru)."""
    dong, dau = doc_bang_ke(), doc_dau_cu()
    nap_ca()
    url = K.ban_viec_thu(tc, bo='du-man')
    K.bat_co(tc)
    sp = importlib.util.spec_from_file_location('mau_giao_dien', os.path.join(GOC, 'cong-cu', 'mau-giao-dien.py'))
    cc = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(cc)
    kho = cc.Kho((), cc.doc_loai_tru())
    return dong, dau, url, lambda s: kho.tru({'tep': '', 'ham': '', 'chu': cc.chuan(s)})


def chay_song_song(tc, nhom=NHOM):
    """Bài thật: nhóm đầu chạy ở đây (kèm ca ngoài trình duyệt), mỗi nhóm sau một tiến trình con (python test_b24_khong_lui.py <phần> <tệp ra>).
    Gộp kết quả rồi xét điều kiện PR cuối. Tiến trình con hỏng hay quá hạn là một lỗi trong 'loi', không im lặng; ca theo lịch mà không phần
    nào chạy (hai bên chia khác nhau) cũng là lỗi."""
    con, thu = [], tempfile.mkdtemp(dir=TMP)
    try:
        for i, nh in enumerate(nhom[1:]):
            ra, nk = os.path.join(thu, 'khung-%d.json' % i), os.path.join(thu, 'khung-%d.log' % i)
            with open(nk, 'w', encoding='utf-8') as f:
                con.append((nh, ra, nk, subprocess.Popen([sys.executable, os.path.abspath(__file__), json.dumps(nh), ra], cwd=GOC, stdout=f,
                                                         stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING='utf-8'),
                                                         start_new_session=os.name != 'nt')))
        dong, dau, url, loai_tru = chuan_bi(tc)
        kq = chay_khung(dong, K.ca_cua, dau, K.TrinhDuyet, url, loai_tru, phan=list(nhom[0]))
        for nh, ra, nk, p in con:
            try:
                p.wait(300)
            except subprocess.TimeoutExpired:
                giet(p)
            if p.returncode != 0 or not os.path.isfile(ra):
                with open(nk, encoding='utf-8', errors='replace') as f:
                    kq['loi'].append('tiến trình phần %s hỏng (mã %s): %s' % (nh, p.returncode, f.read()[-3000:]))
                continue
            with open(ra, encoding='utf-8') as f:
                r = json.load(f)
            kq['loi'] += r['loi']
            kq['da_bam'] |= set(r['da_bam'])
            kq['man_chua_co'] |= set(r['man_chua_co'])
            kq['lan_mo'] += r['lan_mo']
            kq['chay'] += r['chay']
            K.B24['lan_mo'] += r['lan_mo']
    finally:
        for _, _, _, p in con:          # phần ở đây hỏng: đợi tiến trình con tự xong (tự đóng trình duyệt, dọn kho tạm), quá hạn thì dừng cả cây
            try:
                p.wait(300)
            except subprocess.TimeoutExpired:
                giet(p)
    lich_ca, lan_cua = lich(dong, K.ca_cua)[0], {x[0] for nh in nhom for x in nh}
    can = {dau_ca(n, ma, c) for n in lan_cua & set(lich_ca) for ma, c in lich_ca[n]}
    kq['loi'] += ['ca theo lịch không phần nào chạy: %s' % x for x in sorted(can - set(kq['chay']))]
    xet_pr_cuoi(kq)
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

    def doi_co(self, co):
        self.co = co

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

    def test_tu_kiem_chia_nhom_chay_dung_moi_ca_nhu_mot_luot(self):
        """Các nhóm NHOM gộp lại chạy đúng những (lần mở, chế độ, cỡ, ca) như một lượt không chia, mở trình duyệt không quá 6 lần."""
        def ca(ten, che_do=K.CHE_DO):
            def ham(t):
                goi.append((t.lan, t.che_do, t.co, ten))
            ham.__name__ = ten
            return {'ma': ten, 'ham': ham, 'bo': 'du-man', 'che_do': che_do}
        bo_ca = {'W-901': [ca('a')], 'W-902': [ca('b')], 'W-903': [ca('c', ('khong-webgl',))], 'W-904': [ca('d')], 'H-905': [ca('e')]}
        dong = [{'id': i, 'loai': 'man-moi', 'man': 'M27' if i[0] == 'H' else 'M06'} for i in bo_ca]
        goi, TrinhDuyetGia.mo = [], []
        mot = chay_khung(dong, lambda i: bo_ca.get(i, []), [], TrinhDuyetGia, 'http://127.0.0.1:1/')
        mot_luot = sorted(goi, key=str)
        for nhom in (NHOM_6, NHOM_2):
            goi[:], TrinhDuyetGia.mo, lan_mo, da = [], [], 0, set()
            for j, nh in enumerate(nhom):
                kq = chay_khung(dong, lambda i: bo_ca.get(i, []), [], TrinhDuyetGia, 'http://127.0.0.1:1/', phan=list(nh), ngoai=j == 0)
                lan_mo, da = lan_mo + kq['lan_mo'], da | kq['da_bam']
            self.assertEqual(sorted(goi, key=str), mot_luot, 'chia nhóm phải chạy mỗi ca đúng như một lượt')
            self.assertEqual(da, mot['da_bam'])
            self.assertLessEqual(lan_mo, 6, 'chia nhóm vẫn mở trình duyệt tối đa 6 lần (research R-05)')
            self.assertEqual(len(TrinhDuyetGia.mo), lan_mo)

    @unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
    def test_tu_kiem_tien_trinh_con_hong_thi_bao_loi(self):
        """Tiến trình con của chay_song_song hỏng (ở đây: lần mở không có) thì bài thật có lỗi, không im lặng bỏ qua phần đó."""
        kq = chay_song_song(self, ((), ((99, 0, 1),)))
        self.assertEqual(len(kq['loi']), 1, kq['loi'])
        self.assertIn('tiến trình phần ((99, 0, 1),) hỏng (mã 1)', kq['loi'][0])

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
        t0 = time.time()
        kq = chay_song_song(self)
        print('\nKhung không lùi: %d dòng đã bấm, %d dòng chưa có ca, %d màn chưa có, %d lần mở trình duyệt, %.1f giây'
              % (len(kq['da_bam']), len(kq['chua_co_ca']), len(kq['man_chua_co']), kq['lan_mo'], time.time() - t0), file=sys.stderr)
        self.assertLessEqual(kq['lan_mo'], 6, 'khung mở trình duyệt tối đa 6 lần (research R-05)')
        self.maxDiff = None
        self.assertEqual(kq['loi'], [])


if __name__ == '__main__':          # tiến trình con của chay_song_song: chạy các phần ở argv[1], ghi kết quả JSON vào argv[2]
    class _Tc:
        def __init__(self):
            self.don = []

        def addCleanup(self, f, *a):
            self.don.append((f, a))
    _tc = _Tc()
    try:
        _dong, _dau, _url, _lt = chuan_bi(_tc)
        _kq = chay_khung(_dong, K.ca_cua, _dau, K.TrinhDuyet, _url, _lt, phan=[tuple(x) for x in json.loads(sys.argv[1])], ngoai=False)
        _kq.update(da_bam=sorted(_kq['da_bam']), man_chua_co=sorted(_kq['man_chua_co']))
        with open(sys.argv[2], 'w', encoding='utf-8') as _f:
            json.dump(_kq, _f, ensure_ascii=False)
    finally:
        for _f, _a in reversed(_tc.don):
            _f(*_a)
        K.don()
