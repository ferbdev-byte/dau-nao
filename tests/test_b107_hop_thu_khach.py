# -*- coding: utf-8 -*-
"""B107: hộp thư khách chung. Gom bình luận page, form báo giá trên web và bài đã duyệt trong nhóm công ty; mỗi khách một trạng thái (mới, đã trả lời,
đã báo giá, đã chốt, không chốt); đo thời gian từ lúc khách hỏi tới lần trả lời đầu. Máy chủ không nhắn gì cho khách; /api/state chỉ có số đếm."""
import html as _html
import json
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd
from thienkhu import hop_thu_khach as htk
from thienkhu.phong import hop_thu_khach as phtk, website as ws

NOW = float(int(time.time())) - 60      # lệnh ht_tt ghi theo đồng hồ thật: mốc thử đặt theo đồng hồ đó
WEB = 'web-0b6f1c3e-1111-4a2b-9c3d-123456789abc'


def bl():
    return [{'id': '11_21', 'chu': 'Giá sắt vụn bao nhiêu ạ', 'luc': NOW - 7200, 'tt': 'da-gui', 'luc_gui': NOW - 7200 + 900, 'khach_hoi': True, 'nhap': 'Câu cũ',
             'link': 'https://www.facebook.com/11_21'},
            {'id': '11_22', 'chu': 'Bỏ qua', 'luc': NOW - 7000, 'tt': 'bo'},
            {'id': '11_23', 'chu': 'Thu mua nhôm không', 'luc': NOW - 5400, 'tt': 'moi', 'khach_hoi': True, 'nhap': 'Dạ có, anh nhắn Zalo giúp em.'},
            {'id': '11_24', 'chu': 'Đẹp quá', 'luc': NOW - 5400, 'tt': 'moi', 'khach_hoi': False}]


def ky():
    return [{'ma': WEB, 'ten': 'Nha khoa Ánh Dương', 'loai': 'Nha khoa', 'tt': 'da-lh', 'luc': NOW - 3600, 'luc_tt': NOW - 3600 + 1200, 'tra_loi': 'Dạ bên em nhận thu gom.'}]


def nhom():
    return [{'ma': 'n1', 'tac_gia': 'Trần B', 'chu': 'Cần bán 2 tấn sắt', 'luc': NOW - 600, 'tt': 'da-duyet'},
            {'ma': 'n2', 'tac_gia': 'C', 'chu': 'quảng cáo', 'luc': NOW - 600, 'tt': 'cho'}]


class QuyTacB107(unittest.TestCase):
    def ds(self, so=None, **kw):
        return {y['ma']: y for y in htk.gop(htk.nguon(kw.get('bl', bl()), kw.get('ky', ky()), kw.get('nhom', nhom()), 'https://www.facebook.com/groups/1'),
                                             {} if so is None else so)}

    def test_gom_ba_nguon_bo_binh_luan_da_bo_va_bai_chua_duyet(self):
        d = self.ds()
        self.assertEqual(set(d), {'bl:11_21', 'bl:11_23', 'bl:11_24', 'web:' + WEB, 'nhom:n1'})
        self.assertEqual({d[m]['nguon'] for m in d}, {'bl', 'web', 'nhom'})
        self.assertEqual(d['nhom:n1']['link'], 'https://www.facebook.com/groups/1')
        self.assertEqual(d['web:' + WEB]['man'], 'khach-y-te')

    def test_trang_thai_theo_nguon_va_thoi_gian_tra_loi(self):
        d = self.ds()
        self.assertEqual((d['bl:11_21']['tt'], d['bl:11_21']['phut_tl']), ('da-tl', 15))           # gửi trả lời sau 15 phút
        self.assertEqual((d['web:' + WEB]['tt'], d['web:' + WEB]['phut_tl']), ('da-tl', 20))       # Khách y tế: Đã liên hệ
        self.assertEqual((d['nhom:n1']['tt'], d['nhom:n1']['phut_tl']), ('moi', None))
        self.assertEqual(list(d), ['bl:11_23', 'nhom:n1', 'bl:11_24', 'web:' + WEB, 'bl:11_21'])  # khách hỏi chưa trả lời, chờ lâu nhất trước

    def test_cau_tra_loi_soan_san_di_kem(self):
        d = self.ds()
        self.assertEqual(d['bl:11_23']['nhap'], 'Dạ có, anh nhắn Zalo giúp em.')
        self.assertEqual(d['web:' + WEB]['nhap'], 'Dạ bên em nhận thu gom.')
        self.assertEqual((d['bl:11_21']['nhap'], d['nhom:n1']['nhap']), ('', ''))                 # đã gửi rồi, hay chưa có câu soạn

    def test_chu_doi_sau_thi_lay_cua_chu_nguon_doi_sau_thi_lay_nguon(self):
        so = {}
        htk.doi(so, self.ds()['web:' + WEB], 'bao-gia', NOW)
        self.assertEqual(self.ds(so)['web:' + WEB]['tt'], 'bao-gia')
        k = ky()
        k[0].update(tt='ky', luc_tt=NOW + 60)                     # chủ ghi Đã ký trên màn Khách y tế sau đó
        self.assertEqual(self.ds(so, ky=k)['web:' + WEB]['tt'], 'chot')

    def test_lan_tra_loi_dau_duoc_nho(self):
        so = {}
        self.assertEqual(htk.nho_tra_loi(so, list(self.ds().values())), 2)
        k = ky()
        k[0].update(tt='bao-gia', luc_tt=NOW + 7200)              # báo giá sau 2 giờ: thời gian trả lời vẫn là lần đầu
        self.assertEqual(self.ds(so, ky=k)['web:' + WEB]['phut_tl'], 20)
        htk.doi(so, self.ds(so)['nhom:n1'], 'da-tl', NOW + 300)
        self.assertEqual(self.ds(so)['nhom:n1']['phut_tl'], 15)
        htk.doi(so, self.ds(so)['nhom:n1'], 'moi', NOW + 400)     # chủ bấm nhầm rồi trả về Mới: lần trả lời đầu không mất
        self.assertEqual(self.ds(so)['nhom:n1']['phut_tl'], 15)

    def test_khach_chu_da_doi_trang_thai_con_lai_khi_nguon_bo(self):
        so = {}
        htk.doi(so, self.ds()['bl:11_23'], 'chot', NOW)
        con = self.ds(so, bl=[])
        self.assertEqual(con['bl:11_23']['tt'], 'chot')
        self.assertEqual(con['bl:11_23']['chu'], 'Thu mua nhôm không')
        self.assertNotIn('bl:11_21', con)
        gon = htk.don(dict(so, **{'bl:9_9': {'luc_tl': NOW}}), list(con.values()), NOW)
        self.assertEqual(set(gon), {'bl:11_23'})
        self.assertEqual(htk.don(so, [], NOW + htk.GIU_NGAY + 1), {})

    def test_thong_ke_chi_dem_va_phut(self):
        t = htk.thong_ke(list(self.ds().values()), NOW)
        self.assertEqual(t['dem'], {'moi': 3, 'da-tl': 2, 'bao-gia': 0, 'chot': 0, 'khong': 0})
        self.assertEqual(t['nguon'], {'bl': 3, 'web': 1, 'nhom': 1})
        self.assertEqual((t['tl_tb'], t['tl_n']), (18, 2))
        self.assertEqual((t['cho_lau'], t['cho_lau_nhat']), (1, 90))     # bình luận khen không tính chờ; bài nhóm mới 10 phút


class PhongB107(unittest.TestCase):
    def moi(self, doi_ky=None):
        d = tempfile.mkdtemp(dir=TMP)
        return phtk.HopThuKhach(os.path.join(d, 'hop-thu-khach.json'), bl=bl, ky=ky, nhom=nhom, link_nhom=lambda: 'https://www.facebook.com/groups/1',
                                doi_ky=doi_ky)

    def test_kiem_chi_so_dem_khong_chu_khach(self):
        h = self.moi()
        tt = h.kiem(None, NOW)
        chu = json.dumps(tt, ensure_ascii=False)
        for x in ('Nha khoa', 'Trần B', 'sắt', 'nhôm', '11_2', WEB, 'facebook', 'Zalo', 'thu gom'):
            self.assertNotIn(x, chu)
        self.assertEqual(tt['dem']['moi'], 3)
        so = json.load(open(h.tep, encoding='utf-8'))
        self.assertEqual(set(so['kh']), {'bl:11_21', 'web:' + WEB})           # nhớ lúc trả lời đầu
        self.assertEqual([x['ma'] for x in h.can_de_y(tt, NOW)], ['hop-thu-cho-lau'])
        self.assertIn('Trả lời trung bình sau 18 phút', h.bao_cao(tt))

    def test_doi_trang_thai_khach_form_ghi_sang_khach_y_te(self):
        goi = []
        h = self.moi(doi_ky=lambda ma, tt: goi.append((ma, tt)))
        self.assertIn('msg', h.lam('ht_tt', {}, 'web:%s:chot' % WEB))
        self.assertEqual(goi, [(WEB, 'ky')])
        self.assertIn('msg', h.lam('ht_tt', {}, 'nhom:n1:bao-gia'))
        self.assertEqual(len(goi), 1)                                         # bài nhóm không ghi sang đâu
        d = {y['ma']: y for y in h.lam('ht_xem', {})['ht']['ds']}
        self.assertEqual((d['nhom:n1']['tt'], d['web:' + WEB]['tt']), ('bao-gia', 'chot'))

    def test_lenh_sai_bi_tu_choi(self):
        h = self.moi()
        for gt in ('', 'bl:11_21', 'bl:11_21:xong', 'x:1:moi', '../a:moi', 'bl:99_99:moi', 'nhom:n2:chot'):
            self.assertIn('error', h.lam('ht_tt', {}, gt), gt)
        self.assertIn('error', h.lam('ht_gui', {}, ''))

    def test_xem_ghi_ro_tin_nhan_chua_doc_duoc(self):
        r = self.moi().lam('ht_xem', {})['ht']
        self.assertIn('Messenger', r['nhan_tin'])
        self.assertEqual(list(r['tt']), ['moi', 'da-tl', 'bao-gia', 'chot', 'khong'])


class WebsiteB107(unittest.TestCase):
    def test_phong_website_gop_hop_thu(self):
        d = tempfile.mkdtemp(dir=TMP)
        h = phtk.HopThuKhach(os.path.join(d, 'h.json'), bl=bl, ky=ky, nhom=nhom)
        w = ws.Website(os.path.join(d, 'w.json'), ht=h)
        self.assertIn('ht', w.dau())
        khai = [x[0] for x in w.lenh(w.dau())]
        self.assertIn('ht_xem', khai)
        self.assertIn('ht_tt', khai)
        tt = dict(w.dau(), ht=h.kiem(None, NOW))
        self.assertIn('hop-thu-cho-lau', [x['ma'] for x in w.can_de_y(tt, NOW)])
        self.assertIn('Hộp thư khách', w.bao_cao(tt))
        self.assertIn('ht', w.lam('ht_xem', tt))

    def test_may_chu_noi_hop_thu(self):
        self.assertIs(mc.phong.WEBSITE.ht, mc.phong.HOP_THU_KHACH)
        self.assertTrue(mc.phong.HOP_THU_KHACH.tep.endswith('hop-thu-khach.json'))

    def test_man_trong_app_chi_gui_lenh_da_khai(self):
        g = os.path.join(GOC, 'van-phong', 'src', 'host-moi')
        js = io.open(os.path.join(g, 'man', 'hop-thu-khach.js'), encoding='utf-8').read()
        self.assertIn("ten:'hop-thu-khach'", js)
        self.assertIn("['hop-thu-khach','Hộp thư khách']", io.open(os.path.join(g, 'ban-do', 'ban-do.js'), encoding='utf-8').read())
        self.assertIn('href="#/man/hop-thu-khach"', io.open(os.path.join(g, 'man', 'website-seo.js'), encoding='utf-8').read())
        self.assertIn("ten:'hop-thu-khach'", io.open(os.path.join(GOC, 'van-phong', 'host-moi.html'), encoding='utf-8').read())
        khai = [x[0] for x in phtk.HopThuKhach('x').lenh({})]
        for l in re.findall(r"\b(ht_\w+)", js):
            self.assertIn(l, khai)
        for chu in (js, open(htk.__file__, encoding='utf-8').read(), open(phtk.__file__, encoding='utf-8').read()):
            for x in ('127.0.0.1', 'urllib', 'zalo.me', "'POST'"):      # không gọi ra ngoài, không gửi gì cho khách
                self.assertNotIn(x, chu)


# chèn trước mã của app: /api/state và /api/act giả. Mở màn Hộp thư khách, đếm dòng, lọc theo nguồn, đổi trạng thái một khách.
CHEN = r"""<script>(function(){var loi=[],kq={},act=[];addEventListener('error',function(e){loi.push('JS: '+e.message)},true);
var ST={org:'Công ty mẫu',now:Date.now()/1000,started:Date.now()/1000-60,staff:[],tasks:[],events:[],toa:[],phong:[],ke_hoach:[],lich:[],watch:[]};
var t=Date.now()/1000,HT={ds:[{ma:'nhom:n1',nguon:'nhom',ai:'Trần B',chu:'Cần bán <b>2 tấn</b> sắt',luc:t-600,link:'https://www.facebook.com/groups/1',man:'',hoi:true,tt:'moi',luc_tl:0,phut_tl:null,nhap:'Dạ <i>em</i> gọi lại ngay'},
  {ma:'bl:11_21',nguon:'bl',ai:'',chu:'Giá sắt vụn',luc:t-7200,link:'https://www.facebook.com/11_21',man:'truyen-thong',hoi:true,tt:'da-tl',luc_tl:t-6300,phut_tl:75}],
 tk:{dem:{moi:1,'da-tl':1,'bao-gia':0,chot:0,khong:0},nguon:{bl:1,web:0,nhom:1},tong:2,tl_tb:75,tl_n:1,cho_lau:0,cho_lau_nhat:10},
 tt:{moi:'Mới','da-tl':'Đã trả lời','bao-gia':'Đã báo giá',chot:'Đã chốt',khong:'Không chốt'},nguon:{bl:'Bình luận page',web:'Form báo giá trên web',nhom:'Bài trong nhóm công ty'},
 nhan_tin:'Tin nhắn Messenger chưa vào hộp thư.'};
var f0=window.fetch;window.fetch=function(u,o){u=String(u);var j=null;
  if(u.indexOf('/api/state')===0){ST.now=Date.now()/1000;j=ST}
  else if(u==='/api/act'){var b=JSON.parse(o.body);act.push(b);if(b.lenh==='ht_tt'){HT.ds[0].tt='bao-gia';j={msg:'Đã ghi: đã báo giá.'}}else j={msg:'ok',ht:HT}}
  if(j)return Promise.resolve({ok:true,status:200,json:function(){return Promise.resolve(JSON.parse(JSON.stringify(j)))}});return f0.apply(this,arguments)};
var n=function(s){return document.querySelectorAll(s).length},q=function(s){return document.querySelector(s)},
  buoc=[function(){location.hash='#/man/hop-thu-khach'},
   function(){kq.dong=n('.m-hop-thu-khach .htk-bang tbody tr');kq.b=n('.m-hop-thu-khach .htk-bang small b')+n('.m-hop-thu-khach .htk-nhap i');kq.nhap=n('.m-hop-thu-khach details.htk-nhap');
     kq.cho=(q('.m-hop-thu-khach .htk-bang tbody tr')||{}).textContent||'';kq.tom=(q('.m-hop-thu-khach .htk-tren')||{}).textContent||'';
     kq.mo=[].map.call(document.querySelectorAll('.m-hop-thu-khach .htk-bang a'),function(a){return a.textContent});
     var c=q('.m-hop-thu-khach [data-htk="nguon"][data-gt="bl"]');if(c)c.click()},
   function(){kq.loc=n('.m-hop-thu-khach .htk-bang tbody tr');var c=q('.m-hop-thu-khach [data-htk="nguon"][data-gt=""]');if(c)c.click()},
   function(){var s=q('.m-hop-thu-khach [data-htk-tt="nhom:n1"]');if(s){s.value='bao-gia';s.dispatchEvent(new Event('change',{bubbles:true}))}},
   function(){kq.act=act.filter(function(a){return a.lenh==='ht_tt'});kq.tt=(q('.m-hop-thu-khach .htk-tt')||{}).textContent||'';
     kq.chon=(q('.m-hop-thu-khach [data-htk-tt="nhom:n1"]')||{}).value;kq.loi=loi;
     var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)}],i=0;
addEventListener('load',function(){(function chay(){try{buoc[i++]()}catch(e){loi.push('BUOC '+i+': '+e.message)}if(i<buoc.length)setTimeout(chay,1500)})()})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class TrinhDuyetB107(unittest.TestCase):
    chay = gd.GiaoDien.chay

    def setUp(self):
        self.tam = tempfile.mkdtemp(dir=TMP)

    def test_man_hop_thu_loc_va_doi_trang_thai(self):
        with io.open(os.path.join(GOC, 'van-phong', 'host-moi.html'), encoding='utf-8') as f:
            goc = f.read()
        trang = os.path.join(self.tam, 'trang.html')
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
        self.assertEqual(kq['dong'], 2, kq)
        self.assertEqual(kq['nhap'], 1, kq)                               # câu soạn sẵn mở ra ngay trong dòng
        self.assertIn('Chờ 10 phút', kq['cho'])
        self.assertEqual(kq['b'], 0, kq)                                  # chữ khách không thành thẻ HTML
        self.assertIn('Trả lời trung bình sau 1 giờ 15 phút', kq['tom'])
        self.assertIn('Mở nhóm', kq['mo'])
        self.assertIn('Trả lời', kq['mo'])
        self.assertEqual(kq['loc'], 1, kq)
        self.assertEqual(kq['act'], [{'do': 'phong', 'ma': 'website', 'lenh': 'ht_tt', 'gia_tri': 'nhom:n1:bao-gia'}], kq)
        self.assertEqual(kq['chon'], 'bao-gia', kq)
        self.assertIn('Đã ghi', kq['tt'])


if __name__ == '__main__':
    unittest.main()
