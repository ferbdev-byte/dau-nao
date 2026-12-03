# -*- coding: utf-8 -*-
"""B38-3: app Host mới (van-phong/host-moi.html, dựng từ src/host-moi) chạy thật trong trình duyệt không cửa sổ, trên máy chủ thử.

Bài ManTungMan (cách của test_ban_do.py: chèn đoạn kiểm tra, --dump-dom; chạy cả trên CI):
- vào TỪNG màn đã đăng ký qua địa chỉ #/man/<ten>: khung màn hiện, tiêu đề đúng tên màn, có chữ, không có `undefined`, `NaN`, `[object ...]`;
- vào từng màn qua bảng lệnh: Ctrl K mở bảng, gõ tên màn, chọn dòng đúng tên → đúng màn;
- vào từng màn qua bản đồ (màn gốc) hay thanh trên: mọi lối vào bấm được (thẻ <a href="#/man/..."> hay nút gọi dh.mo); lúc bấm thử
  lệnh gửi máy chủ bị chặn ở trang, không đi đâu;
- tên công ty trên thanh trên là `org` thật của /api/state; không lỗi JavaScript, console.error hay promise hỏng; HM.loi rỗng.
Chưa có màn nào ngoài bản đồ thì bỏ qua (app mới đang dựng).

Bài MayYeu (chỉ trên máy host, đặt DO_HOST_MOI=<thư mục ảnh>): cong-cu/do-host-moi.mjs mở app trong Edge với CPU chậm 4 lần,
đo lúc có số liệu đầu và lúc mở từng màn (mỗi cái < 2 giây), chụp ảnh <thư mục>/b38-3t-<màn>.png, không lỗi console.
"""
import html as _html
import re
import subprocess

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

TRANG = os.path.join(HERE, 'host-moi.html')
# màn không cần lối vào trên bản đồ trực tiếp (vẫn phải vào được qua địa chỉ và Ctrl K): mã màn → lý do
NGOAI_BAN_DO = {'mo-phong': 'bản mô phỏng: mở bằng ?mo-phong=1 hay Ctrl K; bản đồ trực tiếp chỉ bày số thật (host-moi/README.md, nhóm D)'}
CHEN = r"""<script>(function(){var loi=[];
addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message);else if(e.target&&(e.target.src||e.target.href))loi.push('TAI: '+(e.target.src||e.target.href))},true);
addEventListener('unhandledrejection',function(e){loi.push('PROMISE: '+(e.reason&&e.reason.message||e.reason))});
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
var ngu=function(ms){return new Promise(function(r){setTimeout(r,ms)})};
addEventListener('load',async function(){var kq={man:{},ck:{},loi_vao:[]};try{
 for(var i=0;i<60&&!HM.api.trang();i++)await ngu(100);
 var s=HM.api.trang();kq.org=s&&s.org||'';kq.cty=HM.$('hm-cty').textContent;kq.co_so=!!s;
 var tat=Object.values(HM.man),ds=tat.filter(function(o){return!o.goc&&!o.an});kq.ds=ds.map(function(o){return o.ten});
 kq.goc=tat.filter(function(o){return o.goc}).map(function(o){return o.ten});
 /* 1. lối vào trên bản đồ và thanh trên: bấm thử mọi nút, dh.mo và api.lam bị thay bằng hàm ghi lại */
 var den={},mo=HM.dh.mo,lam=HM.api.lam,vung=[HM.$('hm-chinh'),document.querySelector('.hm-tren')];
 HM.dh.mo=function(t){den[t]=1};HM.api.lam=async function(){return{msg:'thử'}};
 vung.forEach(function(v){if(!v)return;v.querySelectorAll('a[href^="#/man/"]').forEach(function(a){den[a.getAttribute('href').split('/')[2]]=1});
  v.querySelectorAll('button,[role=button],[data-man]').forEach(function(b){if(b.id!=='hm-tim')try{b.click()}catch(e){}})});
 var d=document.getElementById('hm-lenh');if(d&&d.open)d.close();
 await ngu(300);var h=/^#\/man\/([a-z0-9-]+)/.exec(location.hash);if(h)den[h[1]]=1;
 HM.dh.mo=mo;HM.api.lam=lam;location.hash='#/';await ngu(300);kq.loi_vao=Object.keys(den).sort();
 /* 2. từng màn qua địa chỉ */
 for(var o of ds){location.hash='#/man/'+o.ten;await ngu(700);var noi=HM.$('hm-man-noi'),t=(noi.innerText||noi.textContent||'').trim();
  kq.man[o.ten]={hien:!HM.$('hm-man').hidden,tieu:HM.$('hm-man-t').textContent===o.nhan,chu:t.length,xau:(t.match(/\bundefined\b|\bNaN\b|\[object \w+\]/g)||[]).slice(0,3)};
  location.hash='#/';await ngu(250)}
 /* 3. từng màn qua bảng lệnh Ctrl K */
 for(var o2 of ds){document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true,cancelable:true}));await ngu(100);
  var dl=HM.$('hm-lenh'),o_=HM.$('hm-lenh-o'),mo_=!!dl.open;o_.value=o2.nhan;o_.dispatchEvent(new Event('input',{bubbles:true}));await ngu(80);
  var li=[].slice.call(HM.$('hm-lenh-ds').querySelectorAll('li[data-i]'));var j=li.findIndex(function(x){var b=x.querySelector('b');return b&&b.textContent===o2.nhan});
  if(j===0)o_.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}));else if(j>0)li[j].click();else if(dl.open)dl.close();
  await ngu(700);kq.ck[o2.ten]={mo:mo_,thay:j>=0,den:location.hash.indexOf('#/man/'+o2.ten)===0&&!HM.$('hm-man').hidden};
  location.hash='#/';await ngu(250)}
 }catch(e){loi.push('KIEM: '+(e&&e.stack||e))}
 kq.hm_loi=(window.HM&&HM.loi||[]).map(function(x){return x.chu});kq.loi=loi;
 var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
@unittest.skipUnless(os.path.isfile(TRANG), 'chưa có van-phong/host-moi.html')
class ManTungMan(unittest.TestCase):
    chay = gd.GiaoDien.chay

    @classmethod
    def setUpClass(cls):
        cls.tam = tempfile.mkdtemp(dir=TMP)
        with open(TRANG, encoding='utf-8') as f:
            goc = f.read()
        cls.trang = os.path.join(cls.tam, 'host-moi.html')
        with open(cls.trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN, 1))
        cu = srv.STATIC.get('/host-moi')
        srv.STATIC['/host-moi'] = (cls.trang, 'text/html; charset=utf-8')
        try:
            ra, loi_tr = cls.chay(cls, BASE + '/host-moi', ['--window-size=1440,900', '--dump-dom'], 120000)
        finally:
            if cu:
                srv.STATIC['/host-moi'] = cu
            else:
                srv.STATIC.pop('/host-moi', None)
        if b'<html' not in ra[:2000].lower():
            raise unittest.SkipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        cls.kq = json.loads(_html.unescape(m.group(1).decode('utf-8'))) if m else None

    def setUp(self):
        self.assertTrue(self.kq, 'trang không chạy tới cuối đoạn kiểm tra')
        if not self.kq.get('ds'):
            self.skipTest('app mới chưa có màn nào ngoài bản đồ')

    def test_khong_loi(self):
        loi = [x for x in self.kq['loi'] if not (x.startswith('TAI: ') and not x[5:].startswith(BASE))]   # mạng ngoài bị chặn
        self.assertEqual((loi, self.kq['hm_loi']), ([], []))

    def test_du_lieu_that(self):
        self.assertTrue(self.kq['co_so'], 'app không đọc được /api/state')
        self.assertTrue(self.kq['org'])
        self.assertEqual(self.kq['cty'], self.kq['org'], 'thanh trên phải mang tên công ty từ /api/state')

    def test_tung_man_qua_dia_chi(self):
        hong = {t: m for t, m in self.kq['man'].items() if not (m['hien'] and m['tieu'] and m['chu'] > 0 and not m['xau'])}
        self.assertEqual(hong, {}, 'màn không mở được, sai tiêu đề, trống hay lộ chữ máy')

    def test_tung_man_qua_ctrl_k(self):
        hong = {t: c for t, c in self.kq['ck'].items() if not (c['mo'] and c['thay'] and c['den'])}
        self.assertEqual(hong, {}, 'Ctrl K không mở bảng, không thấy màn hay chọn không tới màn')

    def test_tung_man_qua_ban_do(self):
        if not self.kq['goc']:
            self.skipTest('chưa có bản đồ (màn gốc)')
        self.assertEqual(sorted(set(self.kq['ds']) - set(self.kq['loi_vao']) - set(NGOAI_BAN_DO)), [], 'màn không có lối vào trên bản đồ hay thanh trên')


@unittest.skipUnless(os.environ.get('DO_HOST_MOI'), 'đo máy yếu và chụp ảnh chỉ chạy trên máy host: đặt DO_HOST_MOI=<thư mục ảnh>')
@unittest.skipUnless(os.path.isfile(TRANG), 'chưa có van-phong/host-moi.html')
class MayYeu(unittest.TestCase):
    def test_mo_duoi_2_giay(self):
        r = subprocess.run(['node', os.path.join(GOC, 'cong-cu', 'do-host-moi.mjs'), '--url', BASE + '/host-moi', '--ra', os.environ['DO_HOST_MOI']],
                           capture_output=True, timeout=600)
        out = r.stdout.decode('utf-8', 'replace')
        self.assertEqual(r.returncode, 0, out[-3000:] + r.stderr.decode('utf-8', 'replace')[-2000:])
        kq = json.loads(out.strip().splitlines()[-1])
        print('\n' + json.dumps(kq, ensure_ascii=False))
        self.assertLess(kq['so_lieu_ms'], 2000, kq)
        self.assertEqual({t: ms for t, ms in kq['man'].items() if ms >= 2000}, {}, kq)
        self.assertEqual(kq['loi'], [], kq)


if __name__ == '__main__':
    unittest.main()
