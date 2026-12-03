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
import contextlib
import glob
import html
import importlib
import re
import subprocess
import types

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
                # màn khoá chỉ hiện khi chưa đăng nhập (ui.js ép #man=khoa về hom-nay); các ca M02 tự vẽ màn khoá và kiểm nó hiện
                if not r['co'] and m != 'khoa':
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
    url = K.ban_viec_thu(tc, bo='du-man')       # B24-7: không cờ, trang mới là trang duy nhất (T080)
    sp =importlib.util.spec_from_file_location('mau_giao_dien', os.path.join(GOC, 'cong-cu', 'mau-giao-dien.py'))
    cc = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(cc)
    kho = cc.Kho((), cc.doc_loai_tru())
    return dong, dau, url, lambda s: kho.tru({'tep': '', 'ham': '', 'chu': cc.chuan(s)})


def chay_song_song(tc, nhom=NHOM, ngoai=True):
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
        kq = chay_khung(dong, K.ca_cua, dau, K.TrinhDuyet, url, loai_tru, phan=list(nhom[0]), ngoai=ngoai)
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
        kq = chay_song_song(self, ((), ((99, 0, 1),)), ngoai=False)     # chỉ xét tiến trình con: ca ngoài trình duyệt đã chạy ở bài thật
        self.assertEqual(len(kq['loi']), 1, kq['loi'])
        self.assertIn('tiến trình phần ((99, 0, 1),) hỏng (mã 1)', kq['loi'][0])

    def test_tu_kiem_ca_ngoai_trinh_duyet_doc_chu_tim_dau_cu(self):
        ca = {'ma': 'H-901', 'ham': lambda t: 'Hộp: mở /cu để về giao diện cũ', 'bo': 'du-man', 'che_do': K.CHE_DO}
        dong = [{'id': 'H-901', 'loai': 'man-moi', 'man': 'M27'}]
        kq = chay_khung(dong, lambda i: [ca], [('chu', 'giao diện cũ', 'x')], TrinhDuyetGia, 'http://127.0.0.1:1/')
        # trình duyệt giả không có màn nào: điều kiện PR cuối (màn chưa có) không phải việc của ca tự kiểm này
        self.assertEqual([x for x in kq['loi'] if not x.startswith('PR cuối:')], ["H-901: dấu cũ ('chu', 'giao diện cũ', 'x')"])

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
        threading.Thread(target=sv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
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


# ---------- B24-7 (T080): không còn đường về giao diện cũ; mọi ca KHÔNG bật cờ ----------
# Ca dòng M24 (W-006, W-007, H-036, H-037) và M25 (W-001, W-004, W-005, W-021, H-030 đến H-033), mỗi ID một ca: chạy ngoài trình duyệt, hỏi
# thẳng Bàn Việc dựng trong tiến trình, trả chữ màn hiện ra để khung tìm dấu cũ. Lớp B24DuongVeCu có một ca cho mỗi chỗ của bảng "Đường về
# giao diện cũ" ở gốc PR (bang-ke-chuc-nang.md): web #1 đến #15, hộp thoại #1 đến #12, và các ca thêm của T080; chạy cả khi KIEM_GIAO_DIEN=0.
DAU_MOI = '<meta name="ban-viec-giao-dien"'     # dấu trang mới (build_b24)
DAU_LOI = '<meta name="ban-viec-loi"'           # dấu màn lỗi kiểu mới M24 (tram/giao_dien.py)
TRANG = ('/', '/index.html')                    # hai đường của trang (contracts/trang-va-may-chu-ban-viec.md)
HOST_LA = '192.168.1.20:8766'                   # Host lạ: gõ địa chỉ máy, hay trang lạ đổi tên miền sang máy này (DNS rebinding)
KHONG_PHEP = {'loi': 'Không được phép.'}
X_TRAM = {'X-Tram': '1', 'Content-Type': 'application/json'}
ICO = os.path.join(HERE, 'vendor', 'ban-viec.ico')
_KHONG = object()


class Don:
    """Chỗ dọn cho Bàn Việc thử khi không có TestCase (ca của khung, tiến trình con): addCleanup như unittest, xong() chạy ngược thứ tự."""

    def __init__(self):
        self.ds = []

    def addCleanup(self, f, *a):
        self.ds.append((f, a))

    def xong(self):
        while self.ds:
            f, a = self.ds.pop()
            f(*a)


@contextlib.contextmanager
def ban_thu(**k):
    """Bàn Việc thử (khung.ban_viec_thu) cho một ca; trả địa chỉ gốc, dọn khi xong (trả lại cả giao_dien.S và TRAM_WEB)."""
    d = Don()
    try:
        yield K.ban_viec_thu(d, **k)
    finally:
        d.xong()


@contextlib.contextmanager
def doi(obj, **kv):
    """Thay thuộc tính trong tiến trình rồi trả lại (chưa có thì xoá khi xong)."""
    cu = {k: getattr(obj, k, _KHONG) for k in kv}
    for k, v in kv.items():
        setattr(obj, k, v)
    try:
        yield
    finally:
        for k, v in cu.items():
            if v is _KHONG:
                delattr(obj, k)
            else:
                setattr(obj, k, v)


@contextlib.contextmanager
def doi_env(**kv):
    """Thay biến môi trường rồi trả lại; None là bỏ biến."""
    cu = {k: os.environ.get(k) for k in kv}

    def dat(d):
        for k, v in d.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    dat(kv)
    try:
        yield
    finally:
        dat(cu)


@contextlib.contextmanager
def ghi_log():
    """Các dòng Bàn Việc ghi vào tram.log (hop._log) trong lúc ca chạy; không ghi tệp thật."""
    import hop
    ds = []
    with doi(hop, _log=ds.append):
        yield ds


def con_co():
    """Ca hộp thoại: còn cờ thì đường cũ (Tk, messagebox, input) còn chạy được khi cờ tắt. Hỏng ngay, không chạy mã cũ."""
    if not pr_cuoi():
        raise AssertionError('còn cờ tram/kieu_moi.py: cờ tắt thì Bàn Việc vẫn hiện hộp, cửa sổ kiểu cũ (FR-007)')


def lay(url, host=None, phuong='GET', than=None, dau=None):
    """(mã, đầu, thân) của một yêu cầu tới Bàn Việc thử; lỗi HTTP cũng trả về, không ném."""
    h = dict(dau or {})
    if host:
        h['Host'] = host
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=than, headers=h, method=phuong), timeout=10) as r:
            return r.status, r.headers, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode('utf-8', 'replace')


def chu_man(b):
    """Chữ người dùng thấy trên một trang trả về (bỏ thẻ, kiểu, mã)."""
    b = re.sub(r'(?is)<(script|style)\b.*?</\1\s*>', ' ', b)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', b))).strip()


def no_store(dau, duong):
    if 'no-store' not in (dau.get('Cache-Control') or ''):
        raise AssertionError('%s: tệp giao diện thiếu Cache-Control: no-store (FR-005)' % duong)


def trang_moi(goc, duong):
    """GET một đường trang: phải là trang mới (dấu ban-viec-giao-dien), HTML, no-store. Trả thân trang."""
    ma, dau, b = lay(goc.rstrip('/') + duong)
    if ma != 200 or DAU_MOI not in b or not (dau.get('Content-Type') or '').startswith('text/html'):
        raise AssertionError('GET %s phải ra trang mới (dấu ban-viec-giao-dien); được mã %s, %s: %r' % (duong, ma, dau.get('Content-Type'), b[:120]))
    no_store(dau, duong)
    return b


def man_loi(goc, duong, ma_mong, host=None):
    """GET một đường trang phải ra màn lỗi kiểu mới M24 với mã ma_mong: HTML có dấu ban-viec-loi, no-store, tiêu đề bắt đầu "Bàn Việc"
    (H-032: bấm đúp lần nữa vẫn tìm thấy cửa sổ đang hiện màn này). Trả chữ của màn."""
    ma, dau, b = lay(goc.rstrip('/') + duong, host)
    if ma != ma_mong or DAU_LOI not in b or not (dau.get('Content-Type') or '').startswith('text/html'):
        raise AssertionError('GET %s phải ra màn lỗi kiểu mới M24 mã %d; được mã %s, %s: %r' % (duong, ma_mong, ma, dau.get('Content-Type'), b[:120]))
    no_store(dau, duong)
    if not re.search(r'<title>\s*Bàn Việc', b):
        raise AssertionError('GET %s: tiêu đề màn lỗi phải bắt đầu bằng "Bàn Việc" (H-032)' % duong)
    return chu_man(b)


def loi_json(goc, duong, ma_mong, mong=None, **k):
    """Đường /api: lời lỗi vẫn là JSON, mã như main (FR-002). mong: thân JSON phải đúng bằng."""
    ma, dau, b = lay(goc.rstrip('/') + duong, **k)
    try:
        j = json.loads(b)
    except ValueError:
        j = None
    if ma != ma_mong or not (dau.get('Content-Type') or '').startswith('application/json') or j is None or (mong is not None and j != mong):
        raise AssertionError('%s %s: /api phải trả JSON mã %d %r như main; được mã %s, %s: %r'
                             % (k.get('phuong', 'GET'), duong, ma_mong, mong, ma, dau.get('Content-Type'), b[:120]))
    return j


def khong_duong_cu(b, ten):
    """Trang không có lệnh nào dẫn về đường cũ: liên kết hay chuyển trang sang /cu, /moi, index.html; sessionStorage gd-moi; nút đổi giao diện."""
    m = re.search(r"""['"]/cu['"?#]|location\.(replace|assign)\(\s*['"]/(cu|moi|index\.html)|href\s*=\s*['"]/(cu|moi|index\.html)|gd-moi|"""
                  r"""Về giao diện mới|\(giao diện cũ\)""", b)
    if m:
        raise AssertionError('%s: trang còn đường về giao diện cũ: %r' % (ten, b[max(0, m.start() - 60):m.end() + 60]))


def dat_giao_dien(gd):
    """Đặt cờ giao_dien máy chủ ghi trong phần riêng của bàn (_hop-thu/ban-nay.json) của Bàn Việc thử đang chạy; '' là bỏ cờ."""
    p = os.path.join(giao_dien.S['thu_muc'], '_hop-thu', 'ban-nay.json')
    with open(p, encoding='utf-8') as f:
        j = json.load(f)
    j.pop('giao_dien', None)
    j.update({'giao_dien': gd} if gd else {})
    viet(p, json.dumps(j, ensure_ascii=False))


def kiem_dong_goi():
    """Lệnh dựng tram/dong_goi.py: không đóng trang điều hành hay thư viện chỉ trang cũ dùng; BanViec.exe và Cai-Ban-Viec.exe cùng có --icon
    van-phong/vendor/ban-viec.ico (FR-042, E13), tệp đó là ICO thật."""
    with open(os.path.join(GOC, 'tram', 'dong_goi.py'), encoding='utf-8') as f:
        s = f.read()
    for t in ('index.html', 'gsap.min.js', 'lenis.min.js', 'ban-viec-b24.html'):
        if t in s:
            raise AssertionError('tram/dong_goi.py còn nhắc %s: gói BanViec.exe không mang tệp của giao diện cũ (FR-007)' % t)
    if len(re.findall(r"""['"]--icon['"]""", s)) != 2 or 'ban-viec.ico' not in s:
        raise AssertionError('tram/dong_goi.py: BanViec.exe và Cai-Ban-Viec.exe phải cùng dựng với --icon van-phong/vendor/ban-viec.ico (FR-042)')
    if not os.path.isfile(ICO):
        raise AssertionError('thiếu van-phong/vendor/ban-viec.ico')
    with open(ICO, 'rb') as f:
        dau = f.read(6)
    if dau[:4] != b'\x00\x00\x01\x00' or int.from_bytes(dau[4:6], 'little') < 1:
        raise AssertionError('van-phong/vendor/ban-viec.ico không phải tệp ICO')


def test_W_001_moi_ca_mot_trang_moi(t=None):
    """W-001, M25 (chỗ web #1, #13): GET / và /index.html ra trang mới cho mọi ca: bàn kế toán, bàn không kế toán, chưa đăng nhập; phần riêng
    của bàn không có cờ, cờ mới hay cờ cũ (máy chủ không còn chọn được trang cũ)."""
    b = ''
    for bo, dn in (('du-man', True), ('chua-chuyen', True), ('chua-chuyen', False)):
        with ban_thu(bo=bo, dang_nhap=dn) as goc:
            for gd in ('', 'moi', 'cu'):
                dat_giao_dien(gd)
                for d in TRANG:
                    b = trang_moi(goc, d)
    return chu_man(b)


def test_W_004_thu_vien_cuc_bo(t=None):
    """W-004, M25: thư viện của trang (three.js, OrbitControls, bản đồ An Giang) phục vụ từ máy này, no-store; hai thư viện chỉ trang cũ dùng
    không còn đường (ra M24, gói cũng không mang)."""
    with ban_thu() as goc:
        for d in ('/three.min.js', '/OrbitControls.js', '/an-giang.json'):
            ma, dau, _ = lay(goc + d[1:])
            if ma != 200:
                raise AssertionError('W-004: GET %s phải 200, được %s' % (d, ma))
            no_store(dau, d)
        return '\n'.join(man_loi(goc, d, 404) for d in ('/gsap.min.js', '/lenis.min.js'))


def ca_thieu_tep(ma_dong):
    """Thư mục web thiếu tệp giao diện: GET đường trang ra M24 (404), tram.log có đúng một dòng; /api vẫn chạy."""
    with ban_thu() as goc, doi_env(TRAM_WEB=tempfile.mkdtemp(dir=TMP)), ghi_log() as log, doi(giao_dien, _DA_GHI_THIEU=set()):   # mỗi tiến trình ghi một lần: ca riêng sổ riêng
        c = man_loi(goc, '/', 404)
        man_loi(goc, '/index.html', 404)
        loi_json(goc, '/api/ping', 200)
    if len([x for x in log if 'thiếu tệp giao diện' in x]) != 1:
        raise AssertionError('%s: thiếu tệp giao diện thì tram.log ghi đúng một dòng (lỗi hiện ở M24 và tram.log); được %r' % (ma_dong, log))
    return c


def test_W_005_thieu_tep_giao_dien(t=None):
    """W-005, M25 loại (c): thiếu tệp giao diện không còn là JSON thô 404 mà là màn lỗi kiểu mới, lời thường (FR-022)."""
    return ca_thieu_tep('W-005')


def test_H_036_thieu_tep_ra_m24(t=None):
    """H-036, M24 loại (c): cửa sổ Bàn Việc không còn trang trắng chữ JSON thô khi thiếu tệp trang."""
    return ca_thieu_tep('H-036')


def ca_host_la(ma_dong):
    """Host lạ: GET đường trang ra M24 (403); /api vẫn JSON 403 như main; POST thiếu X-Tram vẫn JSON 403."""
    with ban_thu() as goc:
        c = man_loi(goc, '/', 403, host=HOST_LA)
        for d in ('/index.html', '/khong-co'):
            man_loi(goc, d, 403, host=HOST_LA)
        for d in ('/api/state', '/api/ping'):
            loi_json(goc, d, 403, KHONG_PHEP, host=HOST_LA)
        loi_json(goc, '/api/dang-xuat', 403, KHONG_PHEP, phuong='POST', than=b'{}', dau={'Content-Type': 'application/json'})
    return c


def test_W_006_khong_duoc_phep(t=None):
    """W-006, M24: "Không được phép." ở đường trang là màn lỗi kiểu mới; ở /api giữ JSON như main (FR-002)."""
    return ca_host_la('W-006')


def test_H_037_host_la_ra_m24(t=None):
    """H-037, M24 loại (c): mở bằng địa chỉ khác không còn trang chữ JSON thô."""
    return ca_host_la('H-037')


def test_W_007_khong_co_trang(t=None):
    """W-007, M24 (chỗ web #2): đường không có, /cu, /moi ra màn "không có trang này" kiểu mới (404); /api không có vẫn JSON 404."""
    with ban_thu() as goc:
        c = man_loi(goc, '/khong-co-trang-nay', 404)
        for d in ('/cu', '/cu?gd=1', '/moi', '/thu-3d', '/ban-viec.html', '/ban-viec-b24.html'):
            man_loi(goc, d, 404)
        loi_json(goc, '/api/khong-co', 404, {'loi': 'Không có trang này.'})
    return c


def test_W_021_ban_nay_hong_van_trang_moi(t=None):
    """W-021, M25 loại (c) (chỗ web #3): phần riêng của bàn quá 500.000 byte, JSON hỏng hay thiếu tên: vẫn trang mới, và Bàn Việc báo phần
    riêng hỏng (phần Drive báo rõ, FR-006)."""
    import suc_khoe
    with ban_thu() as goc:
        tm = giao_dien.S['thu_muc']
        for ten, noi in (('quá 500.000 byte', json.dumps({'ten': 'NhanvienD', 'giao_dien': 'moi', 'dem': 'x' * 500001})), ('JSON hỏng', '{"ten": "NhanvienD",'),
                         ('thiếu tên', json.dumps({'giao_dien': 'moi'}))):
            viet(os.path.join(tm, '_hop-thu', 'ban-nay.json'), noi)
            for d in TRANG:
                b = trang_moi(goc, d)
            if not suc_khoe.ban_nay_hong(tm):
                raise AssertionError('W-021: phần riêng của bàn %s mà Bàn Việc không báo hỏng (FR-006)' % ten)
    return chu_man(b)


def test_H_030_cua_so_rieng_vua_man_hinh(t=None):
    """H-030, M25 (P10): cửa sổ ứng dụng riêng của Edge hay Chrome, không thanh địa chỉ, cỡ min(1360x900, vùng làm việc), mở đường / (trang mới)."""
    if not hasattr(giao_dien, 'vung_lam_viec'):
        raise AssertionError('H-030, P10: giao_dien chưa có vung_lam_viec(): cửa sổ luôn 1360x900, máy màn nhỏ bị tràn')
    g = tempfile.mkdtemp(dir=TMP)
    exe = os.path.join(g, r'Microsoft\Edge\Application\msedge.exe')
    viet(exe, '')
    goi = []
    sp = types.SimpleNamespace(Popen=lambda lenh, **k: goi.append(lenh))
    for vung, mong in (((1280, 680), '1280,680'), ((1920, 1040), '1360,900'), ((1366, 1040), '1360,900'), (None, '1360,900')):
        del goi[:]
        with doi_env(**{'ProgramFiles(x86)': g, 'ProgramFiles': None, 'LOCALAPPDATA': None}), doi(giao_dien, vung_lam_viec=lambda: vung, subprocess=sp):
            ok = giao_dien._mo_url('http://127.0.0.1:8766/')
        if not ok or len(goi) != 1 or goi[0][0] != exe or '--app=http://127.0.0.1:8766/' not in goi[0] or '--window-size=' + mong not in goi[0]:
            raise AssertionError('H-030: vùng làm việc %r phải mở cửa sổ ứng dụng cỡ %s; lệnh %r' % (vung, mong, goi))
    with ban_thu() as goc:
        return chu_man(trang_moi(goc, '/'))


def test_H_031_khong_edge_chrome(t=None):
    """H-031, M25: máy không có Edge hay Chrome: trình duyệt mặc định mở đường / của Bàn Việc, và đường đó là trang mới (không trang cũ)."""
    g, mo = tempfile.mkdtemp(dir=TMP), []
    with doi_env(**{'ProgramFiles(x86)': g, 'ProgramFiles': g, 'LOCALAPPDATA': g}), \
            doi(giao_dien, webbrowser=types.SimpleNamespace(open=lambda u, *a, **k: mo.append(u) or True)):
        ok = giao_dien._mo_url('http://127.0.0.1:8766/')
    if not ok or mo != ['http://127.0.0.1:8766/']:
        raise AssertionError('H-031: không có Edge hay Chrome thì mở trình duyệt mặc định ở đường /: %r' % mo)
    with ban_thu() as goc:
        return chu_man(trang_moi(goc, '/'))


def giu_khoa(nen):
    """khoi_dong._main_giu_khoa khi Bàn Việc đang trực ở cổng đầu (bấm đúp lần nữa, hay tự chạy lúc bật máy): trả (mã, các lần nhờ mở cửa sổ)."""
    import khoi_dong
    nho = []
    with doi(khoi_dong, doc_ket_qua_luot=lambda: None, tiep_quan=lambda nen: False), doi(khoi_dong.gat, xoa_tam=lambda *a, **k: None), \
            doi(giao_dien, dang_chay=lambda cong=giao_dien.CONG: cong == giao_dien.CONG, mo_cua_so=lambda cong=giao_dien.CONG, man='': nho.append(cong)):
        return khoi_dong._main_giu_khoa(nen), nho


def test_H_032_bam_lan_nua_dua_cua_so_len(t=None):
    """H-032, M25 (điểm tốt FR-004, cần FR-036): bấm đúp lần nữa khi Bàn Việc đang chạy thì chỉ đưa cửa sổ đang mở lên, không mở cửa sổ thứ hai,
    không chạy Bàn Việc thứ hai. Trang mới mở với tiêu đề bắt đầu "Bàn Việc" để tìm thấy cửa sổ."""
    kq, nho = giu_khoa(False)
    if kq != 0 or nho != [giao_dien.CONG]:
        raise AssertionError('H-032: Bàn Việc đang trực thì tiến trình mới chỉ nhờ mở cửa sổ một lần rồi thoát: %r %r' % (kq, nho))
    len_, mo = [], []
    with doi(giao_dien, tim_cua_so=lambda: 4242, dua_len=len_.append, _mo_url=lambda u: mo.append(u) or True):
        giao_dien.mo_cua_so(giao_dien.CONG)
    if len_ != [4242] or mo:
        raise AssertionError('H-032: cửa sổ đang mở phải được đưa lên, không mở thêm: đưa lên %r, mở %r' % (len_, mo))
    with ban_thu() as goc:
        b = trang_moi(goc, '/')
    if not re.search(r'<title>\s*Bàn Việc', b):
        raise AssertionError('H-032: trang mới phải mở với tiêu đề bắt đầu bằng "Bàn Việc" (tim_cua_so tìm theo tiêu đề)')
    return chu_man(b)


def test_H_033_tu_chay_khong_mo_cua_so(t=None):
    """H-033, M25 (FR-030): tự chạy lúc bật máy (--nen) không mở cửa sổ; chỉ khay."""
    kq, nho = giu_khoa(True)
    if kq != 0 or nho:
        raise AssertionError('H-033: chạy nền thì không mở cửa sổ: %r %r' % (kq, nho))
    return 'Bàn Việc chạy nền, không mở cửa sổ.'


CA_DUONG = (('W-001', test_W_001_moi_ca_mot_trang_moi), ('W-004', test_W_004_thu_vien_cuc_bo), ('W-005', test_W_005_thieu_tep_giao_dien),
            ('W-006', test_W_006_khong_duoc_phep), ('W-007', test_W_007_khong_co_trang), ('W-021', test_W_021_ban_nay_hong_van_trang_moi),
            ('H-030', test_H_030_cua_so_rieng_vua_man_hinh), ('H-031', test_H_031_khong_edge_chrome), ('H-032', test_H_032_bam_lan_nua_dua_cua_so_len),
            ('H-033', test_H_033_tu_chay_khong_mo_cua_so), ('H-036', test_H_036_thieu_tep_ra_m24), ('H-037', test_H_037_host_la_ra_m24))
for _ma, _ham in CA_DUONG:
    K.dang_ky_ca(_ma, K.mot_lan(_ham))


class B24DuongVeCu(unittest.TestCase):
    """Mỗi chỗ trong bảng "Đường về giao diện cũ" ở gốc PR có một ca, tên ca mang số chỗ (T080)."""

    # ---- phần web ----
    def test_duong_ve_web_01_chon_trang(self):
        test_W_001_moi_ca_mot_trang_moi()

    def test_duong_ve_web_02_cu(self):
        with ban_thu() as goc:
            for d in ('/cu', '/cu?x=1', '/cu/'):
                man_loi(goc, d, 404)

    def test_duong_ve_web_03_ban_nay_hong(self):
        test_W_021_ban_nay_hong_van_trang_moi()

    def test_duong_ve_web_04_05_06_khoa_cap_nhat(self):
        """/api/state, /api/ho-so báo khoá hay có bản mới: lời /api như main, trang tự lo trong cùng trang, không lệnh nào sang đường cũ."""
        with ban_thu(dang_nhap=False) as goc:
            khong_duong_cu(trang_moi(goc, '/'), 'chưa đăng nhập')
            self.assertTrue(loi_json(goc, '/api/state', 200)['tram']['khoa']['can'])
            loi_json(goc, '/api/ho-so', 401, giao_dien.CHUA_VAO, phuong='POST', than=b'{}', dau=X_TRAM)
        with ban_thu() as goc:
            giao_dien.S['ban_moi'] = True                # ban_thu trả lại giao_dien.S khi xong
            for d in TRANG:
                khong_duong_cu(trang_moi(goc, d), 'có bản mới')
            self.assertTrue(loi_json(goc, '/api/state', 200)['tram']['ban_moi'])
            self.assertTrue(loi_json(goc, '/api/ho-so', 409, phuong='POST', than=b'{}', dau=X_TRAM).get('cap_nhat'))

    def test_duong_ve_web_07_xem_viec(self):
        with ban_thu() as goc:
            b = trang_moi(goc, '/')
        khong_duong_cu(b, 'ô trợ lý')
        self.assertIn('tro-ly', b, 'nút Xem việc mở màn Trợ lý trong cùng trang')

    def test_duong_ve_web_08_so_do_van_phong(self):
        with ban_thu() as goc:
            b = trang_moi(goc, '/')
        self.assertNotIn('giao diện cũ', chu_man(b))
        self.assertIn('van-phong', b, 'mục Sơ đồ văn phòng mở màn Văn phòng (M21) trong cùng trang')

    def test_duong_ve_web_09_dang_xuat(self):
        with ban_thu() as goc:
            trang_moi(goc, '/')
            loi_json(goc, '/api/dang-xuat', 200, phuong='POST', than=b'{}', dau=X_TRAM)
            khong_duong_cu(trang_moi(goc, '/'), 'sau đăng xuất')
            self.assertTrue(loi_json(goc, '/api/state', 200)['tram']['khoa']['can'], 'đăng xuất xong là màn khoá của trang mới')

    def test_duong_ve_web_10_khoa_mat_khau_cap_nhat(self):
        with ban_thu(dang_nhap=False) as goc:
            b = trang_moi(goc, '/')
        for c in ('data-man="khoa"', 'data-mat', 'ban_moi'):
            self.assertIn(c, b, 'màn khoá, đặt mật khẩu, cập nhật nằm trong trang mới')

    def test_duong_ve_web_11_ver_tu_trang_moi(self):
        """Khoá đổi hay ver đổi thì trang tải lại ở đường đang mở (/, trang mới); ver lấy giờ sửa ban-viec.html (C7)."""
        web = tempfile.mkdtemp(dir=TMP)
        for t, luc in (('ban-viec.html', 1500000000), ('index.html', 1000000000)):
            shutil.copyfile(os.path.join(HERE, t), os.path.join(web, t))
            os.utime(os.path.join(web, t), (luc, luc))
        with ban_thu() as goc, doi_env(TRAM_WEB=web):
            self.assertEqual(loi_json(goc, '/api/state', 200)['tram']['ver'], 1500000000, 'ver phải lấy từ ban-viec.html')

    def test_duong_ve_web_12_gd_moi(self):
        with ban_thu() as goc:
            b = trang_moi(goc, '/')
        self.assertNotIn('gd-moi', b)
        khong_duong_cu(b, 'trang mới')

    def test_duong_ve_web_13_ban_ke_toan(self):
        with ban_thu(bo='du-man') as goc:
            for d in TRANG:
                trang_moi(goc, d)
            loi_json(goc, '/api/ke-toan', 200)
        with ban_thu(bo='chua-chuyen') as goc:
            loi_json(goc, '/api/ke-toan', 403, giao_dien.KHONG_KT)

    def test_duong_ve_web_14_mo_tu_khay_hay_exe(self):
        mo, luc = [], giao_dien._MO['luc']
        try:
            with doi(khoa, ma_vao=lambda: 'ma-thu'), doi(giao_dien, _mo_url=lambda u: mo.append(u) or True):
                giao_dien.mo_tai_day('')
                giao_dien.mo_tai_day('may-nay')
        finally:
            giao_dien._MO['luc'] = luc
        self.assertEqual([urllib.parse.urlsplit(u).path for u in mo], ['/', '/'])
        with ban_thu() as goc:
            trang_moi(goc, '/?vao=ma-khong-dung')
        test_H_030_cua_so_rieng_vua_man_hinh()
        test_H_032_bam_lan_nua_dua_cua_so_len()
        test_H_033_tu_chay_khong_mo_cua_so()

    def test_duong_ve_web_15_thieu_tep(self):
        test_W_005_thieu_tep_giao_dien()

    # ---- phần hộp thoại (mọi ca hỏi con_co() trước: còn cờ thì hỏng ngay, không chạy Tk hay messagebox cũ) ----
    def test_duong_ve_hop_01_bao(self):
        con_co()
        import hop
        import khoi_dong
        import test_b24_hop as th
        ve = th.Ve()
        with doi(hop, _ve=ve, _mb=lambda c: None, _log=lambda c: None):
            khoi_dong.bao('Lời thử.')
        self.assertEqual(ve.loai(), ['bao'])

    def test_duong_ve_hop_02_hoi_co(self):
        con_co()
        import builtins
        import hop
        import khoi_dong
        import test_b24_hop as th
        ve = th.Ve(tra=0)
        with doi(hop, _ve=ve, _mb=lambda c: None, _log=lambda c: None):
            self.assertTrue(khoi_dong.hoi_co('Hỏi thử?'))
        self.assertEqual(ve.loai(), ['hoi'])
        with doi(hop, _ve=th.Ve(loi=True), _mb=lambda c: None, _log=lambda c: None), doi(builtins, input=self.khong_hoi):
            self.assertFalse(khoi_dong.hoi_co('Hỏi thử?'), 'Tk hỏng thì là Không, không hỏi ở dòng lệnh')

    def test_duong_ve_hop_03_chon_mot(self):
        con_co()
        import hop
        import khoi_dong
        import test_b24_hop as th
        ve = th.Ve(tra=1)
        with doi(hop, _ve=ve, _mb=lambda c: None, _log=lambda c: None):
            self.assertEqual(khoi_dong.chon_mot('Chọn thư mục', ['a', 'b']), 'b')
        self.assertEqual(ve.loai(), ['chon'])

    def test_duong_ve_hop_04_xin_noi(self):
        """B43: cửa sổ nối máy (M30) và cửa sổ chờ đồng bộ gỡ cùng Syncthing; cai_dat không còn đường nào tới chúng."""
        con_co()
        import khoi_dong
        self.assertEqual([t for t in ('xin_noi', 'cho_dong_bo', 'thu_muc_syncthing') if hasattr(khoi_dong, t)], [])

    def test_duong_ve_hop_05_chon_thu_muc(self):
        """Hộp chọn thư mục của Windows giữ (loại b); Tk hỏng thì báo bằng hộp tự vẽ rồi trả rỗng, không hỏi ở dòng lệnh."""
        con_co()
        import builtins
        import hop
        import khoi_dong
        import test_b24_hop as th
        ve = th.Ve()
        with doi(hop, _ve=ve, _mb=lambda c: None, _log=lambda c: None), doi(khoi_dong, _tk=lambda: (None, None, None)), \
                doi(builtins, input=self.khong_hoi):
            self.assertEqual(khoi_dong.chon_thu_muc('Chọn thư mục làm việc'), '')
        self.assertEqual(ve.loai(), ['bao'])
        self.assertIn(th.CHON_LOI, th.chu_hop(ve.ds[0][1]))

    def test_duong_ve_hop_06_khay_hoi_thoat(self):
        con_co()
        import test_b24_khay as tk
        tk.test_H_043_H_044_H_091_hoi_thoat()

    def test_duong_ve_hop_07_khay_chu(self):
        con_co()
        import test_b24_khay as tk
        tk.test_H_039_H_040_H_041_H_042_H_047_H_094_chu_khay()

    def test_duong_ve_hop_08_khong_hoi_o_dong_lenh(self):
        """BanViec.exe đóng gói --windowed không có dòng lệnh: không còn input() nào trong tram/ (H-025)."""
        ra = []
        for p in sorted(glob.glob(os.path.join(GOC, 'tram', '*.py'))):
            with open(p, encoding='utf-8') as f:
                for n in ast.walk(ast.parse(f.read())):
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'input':
                        ra.append('%s:%d' % (os.path.basename(p), n.lineno))
        self.assertEqual(ra, [])

    def test_duong_ve_hop_09_trang_json_tho(self):
        con_co()
        test_H_036_thieu_tep_ra_m24()
        test_H_037_host_la_ra_m24()

    def test_duong_ve_hop_10_the_trinh_duyet(self):
        con_co()
        test_H_031_khong_edge_chrome()

    def test_duong_ve_hop_11_bieu_tuong(self):
        con_co()
        kiem_dong_goi()

    def test_duong_ve_hop_12_python_chon_trang_cu(self):
        con_co()
        self.assertEqual([d for d, (t, _) in giao_dien.TEP.items() if t != 'ban-viec.html' and t.endswith('.html')], [],
                         'không đường nào phục vụ trang khác trang mới')
        self.assertEqual(sorted(d for d, (t, _) in giao_dien.TEP.items() if t == 'ban-viec.html'), ['/', '/index.html'])
        self.assertFalse(hasattr(giao_dien, 'trang_dau'), 'không còn hàm chọn trang theo đăng nhập, quyền')

    @staticmethod
    def khong_hoi(*a):
        raise AssertionError('Bàn Việc hỏi ở dòng lệnh (input): BanViec.exe không có dòng lệnh')

    # ---- các ca thêm của T080 ----
    def test_them_loi_api_van_la_json(self):
        with ban_thu() as goc:
            loi_json(goc, '/api/khong-co', 404, {'loi': 'Không có trang này.'})
            loi_json(goc, '/api/state', 403, KHONG_PHEP, host=HOST_LA)
            loi_json(goc, '/api/xin', 403, KHONG_PHEP, phuong='POST', than=b'{}', dau={'Content-Type': 'application/json'})
        with ban_thu(bo='chua-chuyen') as goc:
            loi_json(goc, '/api/ke-toan', 403, giao_dien.KHONG_KT)
        with ban_thu(dang_nhap=False) as goc:
            loi_json(goc, '/api/tt', 401, giao_dien.CHUA_VAO)
            loi_json(goc, '/api/khong-co', 401, giao_dien.CHUA_VAO)

    def test_them_moi_khong_co_host_la_ra_m24(self):
        test_W_007_khong_co_trang()
        test_W_006_khong_duoc_phep()

    def test_them_tram_web_chi_trang_cu(self):
        web = tempfile.mkdtemp(dir=TMP)
        shutil.copyfile(os.path.join(HERE, 'index.html'), os.path.join(web, 'index.html'))
        viet(os.path.join(web, 'ban-viec.html'), '<!doctype html><html><head><meta charset="utf-8"><title>Bàn Việc</title></head><body>cũ</body></html>')
        with ban_thu() as goc, doi_env(TRAM_WEB=web), ghi_log():
            for d in TRANG:
                man_loi(goc, d, 404)

    def test_them_chay_tu_ma_nguon(self):
        """Chạy từ mã nguồn, thư mục web là van-phong (cạnh trang điều hành): / và /index.html là trang mới, /cu là M24 (FR-007; E25)."""
        with doi_env(TRAM_WEB=None), ban_thu(trang=False) as goc:
            self.assertEqual(os.path.normcase(os.path.abspath(giao_dien.thu_muc_web())), os.path.normcase(HERE))
            for d in TRANG:
                trang_moi(goc, d)
            man_loi(goc, '/cu', 404)

    def test_them_tep_giao_dien_no_store(self):
        test_W_004_thu_vien_cuc_bo()

    def test_them_dong_goi(self):
        kiem_dong_goi()


if __name__ == '__main__':          # tiến trình con của chay_song_song: chạy các phần ở argv[1], ghi kết quả JSON vào argv[2]
    _tc = Don()
    try:
        _dong, _dau, _url, _lt = chuan_bi(_tc)
        _kq = chay_khung(_dong, K.ca_cua, _dau, K.TrinhDuyet, _url, _lt, phan=[tuple(x) for x in json.loads(sys.argv[1])], ngoai=False)
        _kq.update(da_bam=sorted(_kq['da_bam']), man_chua_co=sorted(_kq['man_chua_co']))
        with open(sys.argv[2], 'w', encoding='utf-8') as _f:
            json.dump(_kq, _f, ensure_ascii=False)
    finally:
        _tc.xong()
        K.don()
