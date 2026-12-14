# -*- coding: utf-8 -*-
"""B106: màn Hôm nay. Mỗi phòng khai việc chủ cần bấm hôm nay (khách mới hỏi, chờ duyệt, sắp đăng, lỗi, việc tới hạn), mỗi việc một nút
(lệnh phòng đã khai hay mở một màn); việc xong thì phòng không trả nữa. /api/state chỉ mang số đếm và giờ, không chữ khách."""
import html as _html
import json
import re
import shutil
import subprocess

from khung import *  # noqa: F401,F403
import test_giao_dien as gd
from thienkhu import phong
from thienkhu.phong import website as ws

NOW = time.mktime((2026, 12, 15, 10, 0, 0, 0, 0, -1))


class PhongGia(phong.Phong):
    ma, ten = 'gia', 'Phòng giả'

    def __init__(self, ds):
        self.ds = ds

    def lenh(self, tt):
        return [('gia_lam', 'Làm')]

    def hom_nay(self, tt, now):
        return self.ds


class DieuHomNayB106(unittest.TestCase):
    def test_chi_nhan_viec_dung_khuon(self):
        p = PhongGia([{'nhom': 'duyet', 'ma': 'a', 'text': 'Một việc', 'nut': 'Làm', 'lenh': 'gia_lam'},
                      {'nhom': 'khach', 'ma': 'b', 'text': 'Mở màn', 'nut': 'Mở', 'man': 'khach-y-te'},
                      {'nhom': 'la', 'ma': 'c', 'text': 'Nhóm lạ', 'nut': 'Mở', 'man': 'x-y'},
                      {'nhom': 'loi', 'ma': 'd', 'text': 'Lệnh không khai', 'nut': 'Làm', 'lenh': 'gia_xoa'},
                      {'nhom': 'loi', 'ma': 'e', 'text': 'Màn sai tên', 'nut': 'Mở', 'man': '../ngoai'},
                      {'nhom': 'loi', 'ma': 'f', 'text': 'Không nút', 'man': 'x-y'}])
        p.ds[0]['luc'], p.ds[1]['luc'] = 'chữ khách', NOW - 600
        ra = phong.dieu_hom_nay(p, {}, NOW)
        self.assertEqual([x['ma'] for x in ra], ['a', 'b'])
        self.assertEqual([x['luc'] for x in ra], [0, NOW - 600])              # lúc bắt đầu chờ chỉ nhận số
        self.assertEqual(ra[0]['do'], {'do': 'phong', 'ma': 'gia', 'lenh': 'gia_lam'})
        self.assertEqual((ra[1]['man'], ra[1]['do']), ('khach-y-te', None))

    def test_phong_loi_thi_khong_co_viec(self):
        class Hong(PhongGia):
            def hom_nay(self, tt, now):
                raise ValueError('hỏng')
        bao = []
        self.assertEqual(phong.dieu_hom_nay(Hong([]), {}, NOW, lambda: bao.append(1)), [])
        self.assertEqual(bao, [1])


class WebsiteHomNayB106(unittest.TestCase):
    def w(self):
        return ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'w.json'), fb=object(), ky=object())

    def test_viec_theo_trang_thai_va_tu_bien_mat(self):
        w = self.w()
        tt = {'fb': {'noi': True, 'khach_hoi': 2, 'khach_luc': NOW - 7200, 'bl_moi': 5, 'ke': NOW + 3 * 3600, 'can_noi': False, 'truot': ['f1']},
              'ky': {'dem': {'moi': 1}, 'moi_luc': NOW - 600, 'loi': ''}, 'nhap': [{'ma': 'n1', 'tt': 'nhap', 'tieu_de': 'Bài nháp bí mật', 'luc': NOW}], 'noi': 'tat'}
        ra = w.hom_nay(tt, NOW)
        nhom = {x['ma']: x['nhom'] for x in ra}
        self.assertEqual(nhom, {'khach-y-te-moi': 'khach', 'facebook-khach': 'khach', 'facebook-bl': 'duyet', 'seo-nhap': 'duyet',
                                'facebook-ke': 'dang', 'facebook-truot': 'loi'})
        self.assertIn('3 bình luận', next(x['text'] for x in ra if x['ma'] == 'facebook-bl'))
        luc = {x['ma']: x.get('luc') for x in ra}
        self.assertEqual((luc['facebook-khach'], luc['khach-y-te-moi']), (NOW - 7200, NOW - 600))     # màn xếp khách chờ lâu lên trước
        self.assertNotIn('Bài nháp bí mật', json.dumps(ra, ensure_ascii=False))       # chỉ số đếm
        self.assertTrue(all(len([k for k in ('man', 'lenh') if x.get(k)]) == 1 for x in ra))     # mỗi việc đúng một nút
        xong = {'fb': {'noi': True, 'khach_hoi': 0, 'bl_moi': 0, 'ke': 0}, 'ky': {'dem': {'moi': 0}}, 'nhap': [{'ma': 'n1', 'tt': 'da-len'}]}
        self.assertEqual(w.hom_nay(xong, NOW), [])                                         # việc xong thì không còn

    def test_bai_blog_tu_dang_chi_khi_chu_bat(self):
        """Luật chủ 14/12/2026: tự đăng blog tắt mặc định, màn không báo "bài blog tự đăng" khi đang tắt."""
        tt = {'noi': 'ok', 'nhap': [{'ma': 'n1', 'tt': 'nhap', 'hen': NOW + 3600}]}
        tat = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'w.json'))
        bat = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'w.json'), tu_dang=lambda: True)
        self.assertNotIn('seo-hen', [x['ma'] for x in tat.hom_nay(tt, NOW)])
        self.assertIn('seo-hen', [x['ma'] for x in bat.hom_nay(tt, NOW)])

    def test_noi_lai_facebook_la_loi(self):
        ra = self.w().hom_nay({'fb': {'can_noi': True}}, NOW)
        self.assertEqual([(x['ma'], x['nhom'], x['man']) for x in ra], [('facebook-noi', 'loi', 'truyen-thong')])

    def test_api_state_co_viec_hom_nay(self):
        s = mc.web.snapshot(0)
        self.assertIsInstance(s.get('hom_nay'), list)


class ManHomNayB106(unittest.TestCase):
    def doc(self, *p):
        with io.open(os.path.join(GOC, 'van-phong', 'src', 'host-moi', *p), encoding='utf-8') as f:
            return f.read()

    def test_man_nam_nhom_va_mo_app_la_vao(self):
        js = self.doc('man', 'hom-nay.js')
        for x in ('Khách mới hỏi', 'Chờ duyệt', 'Sắp đăng', 'Lỗi cần xử lý', 'Việc văn phòng tới hạn', "ten:'hom-nay'", 'Làm trước', 'Làm theo thứ tự này'):
            self.assertIn(x, js)
        self.assertIn("'#/man/hom-nay'", self.doc('vo.js'))
        with io.open(os.path.join(GOC, 'van-phong', 'host-moi.html'), encoding='utf-8') as f:
            self.assertIn("ten:'hom-nay'", f.read())

    @unittest.skipUnless(shutil.which('node'), 'máy không có node')
    def test_cu_phap_js(self):
        r = subprocess.run(['node', '--check', os.path.join(GOC, 'van-phong', 'src', 'host-moi', 'man', 'hom-nay.js')], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


# chèn trước mã của app: /api/state và /api/act giả. Mở app không có địa chỉ màn, đếm việc theo nhóm, bấm nút chạy lệnh,
# rồi đổi trạng thái thành không còn việc và xem màn tự bỏ.
CHEN = r"""<script>(function(){var loi=[],kq={},act=[];addEventListener('error',function(e){loi.push('JS: '+e.message)},true);
var ST={org:'Công ty mẫu',now:Date.now()/1000,started:Date.now()/1000-60,staff:[],tasks:[],events:[],toa:[],phong:[],ke_hoach:[],lich:[{id:'l1',bat:true,ten:'Báo cáo tuần',toi:'08:00 hôm nay 15/12'},{id:'l2',bat:true,ten:'Sao lưu',toi:'22:00 ngày mai 16/12'}],
 watch:[{muc:'cao',ma:'w1',text:'Ổ đĩa sắp đầy',goi_y:'',do:null,nut:'',ai:''},{muc:'vua',ma:'w2',text:'Tài liệu chờ duyệt',goi_y:'',do:{do:'doc_ok',ma:'x'},nut:'Duyệt và giao',ai:''},
        {muc:'thap',ma:'w3',text:'Ghi nhận',goi_y:'',do:null,nut:'',ai:''},{muc:'vua',ma:'khach-y-te-moi',text:'Trùng việc phòng',goi_y:'',do:null,nut:'',ai:''}],
 hom_nay:[{nhom:'khach',ma:'facebook-khach',text:'2 khách hỏi trên Facebook chờ trả lời',nut:'Trả lời khách',man:'truyen-thong',phong:'Website & SEO',do:null,luc:Date.now()/1000-7300},
          {nhom:'khach',ma:'khach-y-te-moi',text:'1 khách y tế mới hỏi báo giá qua website',nut:'Trả lời khách',man:'khach-y-te',phong:'Website & SEO',do:null},
          {nhom:'dang',ma:'facebook-ke',text:'Bài Facebook tự đăng lúc 18:00 hôm nay',nut:'Xem bài',man:'truyen-thong',phong:'Website & SEO',do:null}]};
var f0=window.fetch;window.fetch=function(u,o){u=String(u);var j=null;
  if(u.indexOf('/api/state')===0){ST.now=Date.now()/1000;j=ST}else if(u==='/api/act'){act.push(JSON.parse(o.body));j={msg:'Đã duyệt.'}}
  if(j)return Promise.resolve({ok:true,status:200,json:function(){return Promise.resolve(JSON.parse(JSON.stringify(j)))}});return f0.apply(this,arguments)};
var n=function(s){return document.querySelectorAll(s).length},q=function(s){return document.querySelector(s)},
  buoc=[function(){},
   function(){kq.hash=location.hash;kq.nhom={};['khach','duyet','dang','loi','han'].forEach(function(k){kq.nhom[k]=n('.m-hom-nay .hn-viec.hn-'+k)});
     kq.thu_tu=[].map.call(document.querySelectorAll('.m-hom-nay .hn-viec'),function(li){return li.dataset.ma});
     kq.dau=(q('.m-hom-nay .hn-viec.hn-dau')||{}).textContent||'';
     kq.nut=[].map.call(document.querySelectorAll('.m-hom-nay .hn-viec'),function(li){return li.querySelectorAll('button,a').length});
     kq.lich=(q('.m-hom-nay .hn-han')||{}).textContent||'';var b=q('.m-hom-nay [data-hn]');if(b)b.click()},
   function(){kq.act=act.slice();kq.tt=q('.m-hom-nay .hn-tt').textContent;ST.hom_nay=[];ST.watch=[];ST.lich=[]},
   function(){},
   function(){kq.con=n('.m-hom-nay .hn-viec');kq.rong=(q('.m-hom-nay .hn-ds')||{}).textContent||'';kq.loi=loi;
     var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)}],i=0;
addEventListener('load',function(){(function chay(){try{buoc[i++]()}catch(e){loi.push('BUOC '+i+': '+e.message)}if(i<buoc.length)setTimeout(chay,1500)})()})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class TrinhDuyetB106(unittest.TestCase):
    chay = gd.GiaoDien.chay

    def setUp(self):
        self.tam = tempfile.mkdtemp(dir=TMP)

    def test_mo_app_vao_hom_nay_bam_mot_nut_viec_xong_tu_bo(self):
        tam = self.tam
        with io.open(os.path.join(GOC, 'van-phong', 'host-moi.html'), encoding='utf-8') as f:
            goc = f.read()
        trang = os.path.join(tam, 'trang.html')
        with io.open(trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN, 1))
        cu = srv.STATIC['/host-moi']
        srv.STATIC['/host-moi'] = (trang, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.__setitem__, '/host-moi', cu)
        ra, loi_tr = self.chay(BASE + '/host-moi', ['--disable-3d-apis', '--window-size=1280,900', '--dump-dom'], 9500)
        if b'<html' not in ra[:2000].lower():
            self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        self.assertTrue(m, 'trang không chạy tới cuối đoạn kiểm tra')
        kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
        self.assertEqual(kq['loi'], [], kq)
        self.assertEqual(kq['hash'], '#/man/hom-nay', kq)                              # mở app là vào màn Hôm nay
        self.assertEqual(kq['nhom'], {'khach': 2, 'duyet': 1, 'dang': 1, 'loi': 1, 'han': 1}, kq)     # ghi nhận và mục trùng không vào
        self.assertEqual(kq['thu_tu'], ['facebook-khach', 'khach-y-te-moi', 'w-w1', 'w-w2', 'lich-l1', 'facebook-ke'], kq)   # khách chờ lâu trước, rồi lỗi
        self.assertIn('Làm trước', kq['dau'])
        self.assertIn('đã chờ 2 giờ', kq['dau'])
        self.assertEqual(set(kq['nut']), {1}, kq)                                       # mỗi việc đúng một nút
        self.assertIn('Báo cáo tuần', kq['lich'])
        self.assertNotIn('Sao lưu', kq['lich'])                                         # lịch ngày mai không phải việc hôm nay
        self.assertEqual([a for a in kq['act'] if a.get('do') == 'doc_ok'], [{'do': 'doc_ok', 'ma': 'x'}], kq)   # app tự gửi lệnh xem khác lúc mở
        self.assertEqual(kq['tt'], 'Đã duyệt.', kq)
        self.assertEqual(kq['con'], 0, kq)                                              # việc xong thì tự biến mất
        self.assertIn('chưa có việc nào', kq['rong'])
