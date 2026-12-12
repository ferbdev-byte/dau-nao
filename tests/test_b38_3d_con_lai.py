# -*- coding: utf-8 -*-
"""B38-3 nhóm D: màn Máy chủ (may-chu) và bản mô phỏng (mo-phong) của app Host mới (host-moi/man).
Mở app thật (van-phong/host-moi.html) trong trình duyệt không cửa sổ như test_b38_3b: màn Máy chủ vẽ đủ thẻ từ /api/state của máy chủ kiểm thử,
nút gửi đúng lệnh /api/act (bài chặn /api/act để không mở thư mục thật); bản mô phỏng không gọi máy chủ lần nào, có dải báo, lệnh trả lời "mô phỏng".
Không có trình duyệt thì bỏ qua phần trình duyệt."""
import html as _html
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

MAN = os.path.join(HERE, 'src', 'host-moi', 'man')

# chèn trước mã của app: ghi lại mọi lời gọi máy chủ, /api/act trả lời giả; rồi chạy các bước, ghi kết quả vào <pre id="__ket-qua">
CHEN = r"""<script>(function(){var loi=[],kq={},goi=[],act=[];addEventListener('error',function(e){loi.push('JS: '+e.message)},true);
var f0=window.fetch;window.fetch=function(u,o){u=String(u);goi.push(u.split('?')[0]);
  if(u==='/api/act'){act.push(JSON.parse(o.body));return Promise.resolve({ok:true,status:200,json:function(){return Promise.resolve({msg:'Bài kiểm đã nhận lệnh.'})}})}
  if(u.indexOf('/api/state')===0)return f0.apply(this,arguments).then(function(r){return r.json().then(function(j){(__SUA__)(j);return{ok:true,status:200,json:function(){return Promise.resolve(j)}}})});
  return f0.apply(this,arguments)};
var n=function(s){return document.querySelectorAll(s).length},q=function(s){return document.querySelector(s)},mo=function(h){location.hash=h},buoc=__BUOC__,i=0;
function xong(){kq.loi=loi.concat(HM.loi.map(function(x){return 'VO: '+x.chu}));kq.goi=goi;kq.act=act;kq.man=Object.keys(HM.man).sort();
  var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)}
addEventListener('load',function cho(){if(!HM.api.trang())return setTimeout(cho,100);(function chay(){try{buoc[i++](kq,n,q,mo)}catch(e){loi.push('BUOC '+i+': '+e.message);i=buoc.length}if(i<buoc.length)setTimeout(chay,900);else xong()})()})})();</script>"""

BUOC_MAY_CHU = r"""[
 function(kq,n,q,mo){mo('#/man/may-chu')},
 function(kq,n,q,mo){kq.the=n('.m-may-chu .mc-the');kq.tieu=q('#hm-man-t').textContent;kq.nut=[].map.call(document.querySelectorAll('.m-may-chu button[data-mc]'),function(b){return b.dataset.mc});
   kq.chu=q('.m-may-chu .mc-ds').textContent;var a=q('.m-may-chu a[href^="http://127.0.0.1:53682/"]');kq.link=a&&a.getAttribute('href');
   q('.m-may-chu button[data-mc="mo-kho"]').click()},
 function(kq,n,q,mo){kq.kq=q('.m-may-chu .mc-kq').textContent;kq.lenh=HM.man['may-chu'].lenh(HM.api.trang(),HM.api,HM.dh).map(function(x){return x.nhan});mo('#/')},
 function(kq,n,q,mo){kq.ve={an:q('#hm-man').hidden,con:q('#hm-man-noi').children.length}}]"""

# trạng thái thật của máy chủ kiểm thử, đổi vài khoá: kho đếm 4242 tệp, Drive đang chờ đăng nhập với link rclone đúng khuôn (sao_luu._LINK_DN)
SUA_MAY_CHU = r"""function(j){j.kho=j.kho||{};j.kho.files=4242;j.backup=Object.assign({},j.backup||{},{installed:true,goc:false,cloud:false,noi:'dang-cho',
  noi_link:'http://127.0.0.1:53682/auth?state=abc-123'})}"""

BUOC_MO_PHONG = r"""[
 function(kq,n,q,mo){},
 function(kq,n,q,mo){var s=HM.api.trang();kq.bat=HM.moPhong.bat;kq.dai=n('.hm-mo-phong');kq.org=s&&s.org;kq.ban=s&&s.staff.length;mo('#/man/mo-phong')},
 function(kq,n,q,mo){kq.nut=n('.m-mo-phong button[data-mp]');q('.m-mo-phong button[data-mp="mp_them_ban"]').click()},
 function(kq,n,q,mo){kq.kq=q('.m-mo-phong .mp-kq').textContent;kq.ban2=HM.api.trang().staff.length;HM.api.lam({do:'backup'}).then(function(j){kq.sao=j.msg});mo('#/man/may-chu')},
 function(kq,n,q,mo){kq.mc=n('.m-may-chu .mc-the');kq.mat=HM.api.mat()}]"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class HaiManNhomD(unittest.TestCase):
    chay = gd.GiaoDien.chay

    def mo(self, buoc, duoi, sua='function(j){}'):
        self.tam = tam = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
            goc = f.read()
        trang = os.path.join(tam, 'trang.html')
        with open(trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN.replace('__BUOC__', buoc).replace('__SUA__', sua), 1))
        cu = srv.STATIC['/']
        srv.STATIC['/'] = (trang, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.__setitem__, '/', cu)
        ra, loi_tr = self.chay(BASE + '/' + duoi, ['--disable-3d-apis', '--window-size=1280,900', '--dump-dom'], 8000)
        if b'<html' not in ra[:2000].lower():
            self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        self.assertTrue(m, 'trang không chạy tới cuối đoạn kiểm tra')
        kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
        self.assertEqual(kq['loi'], [], kq)
        self.assertIn('may-chu', kq['man'])
        self.assertIn('mo-phong', kq['man'])
        return kq

    def test_may_chu(self):
        kq = self.mo(BUOC_MAY_CHU, '', SUA_MAY_CHU)
        self.assertEqual(kq['tieu'], 'Máy chủ', kq)
        self.assertGreaterEqual(kq['the'], 7, kq)                                    # Claude, sao lưu, tín hiệu sống, mã, đồng bộ, kho, thông báo
        self.assertIn('4242 tệp', kq['chu'], kq)                                    # số đo lấy đúng khoá kho.files của /api/state
        self.assertIn('Đang chờ đăng nhập Google', kq['chu'], kq)
        self.assertEqual(kq['link'], 'http://127.0.0.1:53682/auth?state=abc-123', kq)   # link đăng nhập rclone đúng khuôn máy chủ thì có nút mở lại
        self.assertIn('mo-kho', kq['nut'], kq)
        self.assertIn('sao-luu', kq['nut'], kq)
        self.assertEqual([a for a in kq['act'] if a != {'do': 'nkn_xem'}], [{'do': 'open', 'target': 'kho'}], kq)      # B89: nút Nhật ký nhận ở thanh trên tự hỏi nkn_xem (chỉ đọc)          # bấm Mở kho: đúng một lệnh có sẵn, không tham số tự do
        self.assertEqual(kq['kq'], 'Bài kiểm đã nhận lệnh.', kq)                    # lời máy chủ hiện trong dòng kết quả của màn
        self.assertIn('Sao lưu ngay', kq['lenh'], kq)                               # bảng lệnh Ctrl K có việc hay làm
        self.assertIn('/api/state', kq['goi'], kq)
        self.assertEqual((kq['ve']['an'], kq['ve']['con']), (True, 0), kq)

    def test_mo_phong_khong_goi_may_chu(self):
        kq = self.mo(BUOC_MO_PHONG, '?mo-phong=1#/')
        self.assertTrue(kq['bat'], kq)
        self.assertEqual(kq['dai'], 1, kq)                                           # dải "Bản mô phỏng" luôn hiện
        self.assertIn('mô phỏng', kq['org'], kq)
        self.assertEqual(kq['ban'], 4, kq)
        self.assertGreaterEqual(kq['nut'], 5, kq)
        self.assertEqual(kq['ban2'], 5, kq)                                          # Kê thêm một bàn: công ty mẫu có thêm bàn
        self.assertIn('mô phỏng', kq['kq'].lower(), kq)
        self.assertIn('mô phỏng', kq['sao'].lower(), kq)
        self.assertGreaterEqual(kq['mc'], 7, kq)                                     # màn khác vẽ được từ trạng thái mẫu
        self.assertFalse(kq['mat'], kq)
        self.assertEqual([g for g in kq['goi'] if g.startswith('/api/')], [], kq)   # không lời gọi nào tới máy chủ


class NguonNhomD(unittest.TestCase):
    """Không cần trình duyệt: hai màn đúng chỗ, đúng khuôn, không viết cứng tên công ty, chỉ gửi lệnh /api/act có sẵn."""

    def doc(self, ten):
        with open(os.path.join(MAN, ten), encoding='utf-8') as f:
            return f.read()

    def test_khuon(self):
        for ten in ('may-chu', 'mo-phong'):
            js = self.doc(ten + '.js')
            self.assertIn("HM.dangKy({ten:'%s'" % ten, js)
            self.assertNotIn('fetch(', js)                                           # chỉ api.js gọi máy chủ
            self.assertNotIn('Bảo Long', js)
            css = self.doc(ten + '.css')
            self.assertNotRegex(css, r'#[0-9a-fA-F]{3,6}\b')                         # chỉ token --dna-*

    def test_lenh_may_chu_co_san(self):
        lenh = set(re.findall(r"do:'([a-z_]+)'", self.doc('may-chu.js')))
        self.assertGreaterEqual(len(lenh), 8)
        with open(os.path.join(HERE, 'thienkhu', 'may_chu', 'web.py'), encoding='utf-8') as f:
            web = f.read()
        for d in lenh:
            self.assertRegex(web, r"do (== |in \([^)]*)'%s'" % d)                     # mọi lệnh màn gửi đều đã có ở /api/act

    def test_api_chan_khi_mo_phong(self):
        with open(os.path.join(HERE, 'src', 'host-moi', 'api.js'), encoding='utf-8') as f:
            api = f.read()
        self.assertEqual(api.count('HM.moPhong&&HM.moPhong.bat'), api.count('fetch(') + api.count('new EventSource('), api)   # mỗi chỗ gọi máy chủ (kể cả dòng sự kiện trạm, B45) đều có nhánh mô phỏng


if __name__ == '__main__':
    unittest.main()
