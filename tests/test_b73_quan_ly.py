# -*- coding: utf-8 -*-
"""B73: màn Quản lý của Bàn Việc. Đóng ngăn bên phải là sạch: màn không chạy lại hoạt cảnh vào (lỗi "bóng": cả màn mờ đi, trang chính
lộ ra phía sau), không còn lớp mờ, không còn gì chặn bấm. Thử trong trình duyệt thật với hiệu ứng đang bật, đủ ba cách đóng."""
from khung import *  # noqa: F401,F403
from unittest import mock

from thienkhu import bang_quan_ly as bql
import test_b65_giao_viec as b65
from test_b65_giao_viec import T0
import test_giao_dien as gd
from test_ban_viec_moi import BOC
from test_b62_responsive import GIAO_QL, DUYET, HAI_KHUNG, xem_quan_ly

# sau khi đóng: hoạt cảnh còn chạy trên màn, độ mờ của màn, ngăn và lớp mờ đã ẩn chưa, chỗ mép phải có còn bị ngăn hay lớp mờ che không
XEM = ("(function(){var m=document.getElementById('hm-man'),e=document.elementFromPoint(innerWidth-30,innerHeight/2);"
       "return JSON.stringify({chay:m.getAnimations().filter(function(a){return a.playState==='running'}).map(function(a){return a.animationName}),"
       "mo:getComputedStyle(m).opacity,ngan:document.getElementById('ql-ngan').hidden,nen:document.getElementById('ql-mo-nen').hidden,"
       "che:!!(e&&e.closest('#ql-ngan,#ql-mo-nen'))})})()")
SACH = {'chay': [], 'mo': '1', 'ngan': True, 'nen': True, 'che': False}
# thẻ xác nhận mẫu của lệnh đọc việc (giao_doc): máy đề xuất Bình
DOC = {'doc': {'tieu_de': 'Soạn báo giá nhôm', 'khach': '', 'loai': '', 'han': '', 'ghi_chu': '', 'ro': True},
       'de_xuat': {'chon': 'Bình', 'ung_vien': [{'ten': 'Bình', 'ly_do': 'Đang có 2 việc'}], 'khac': []}, 'trung': []}


class NguoiDayDu(b65.Nen):
    """Dòng người của bảng tổng quan đủ cho ngăn người: bản Bàn Việc đang chạy, mảng phụ trách và loại việc làm được (sơ đồ người)."""

    def test_ban_phu_trach_va_loai_viec(self):
        lan = next(p for p in self.sd['nguoi'] if p['ten'] == 'Nhân viên D')
        lan['phu_trach'] = {'khach': ['Thép A'], 'giay_to': ['Hợp đồng'], 'khu_vuc': []}
        may = {'NhanvienD': {'luc': T0 - 60, 'mo': True, 'drive': None, 'giup': None, 'ban': 120},
               'NhanvienA': {'luc': T0, 'mo': False, 'drive': None, 'giup': None, 'ban': 118}, 'Admin': {'luc': T0, 'mo': True, 'drive': None, 'giup': None, 'ban': 121}}
        r = {p['ten']: p for p in bql.tong_quan(self.so, self.sd, may, [], self.now)['nguoi']}
        self.assertEqual(r['Nhân viên D']['ban'], 120)
        self.assertEqual(r['Nhân viên A']['ban'], 121)                                # hai máy: bản mới nhất
        self.assertEqual(r['Nhân viên E']['ban'], 0)                                  # chưa có bàn kể: 0, trang ghi "chưa rõ"
        self.assertEqual(r['Nhân viên D']['phu_trach'], {'khach': ['Thép A'], 'giay_to': ['Hợp đồng'], 'khu_vuc': []})
        self.assertEqual(r['Nhân viên D']['lam_duoc'], [x['ten'] for x in self.sd['loai_viec'] if 'Nhân viên D' in x['nguoi']])
        self.assertTrue(r['Nhân viên D']['lam_duoc'])

    def test_may_ke_ban_tu_may_nay(self):
        """may-nay.json của bàn (hop_thu.may_nay) có bản đang chạy: _may đưa vào dòng của bàn."""
        mn = {'may': 'PC-NHANVIEND', 'ban': 120, 'thay': True, 'luc': T0, 'van_de': []}
        with mock.patch.object(mc.giao_nguoi, 'cac_ban', return_value=['Nhân viên D']), mock.patch.object(mc.giao_nguoi, 'luc_ban', return_value={'Nhân viên D': T0}), \
                mock.patch.object(hop_thu, 'may_nay', return_value=mn), mock.patch.object(hop_thu, 'can_giup', return_value=None), \
                mock.patch.object(mc.ban, 'drive_ban', return_value=None):
            self.assertEqual(mc.giao_nguoi._may(self.sd, T0)['Nhân viên D']['ban'], 120)


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class DongNgan(unittest.TestCase):

    def cho(self, js, han=10):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def mo_quan_ly(self, giao=GIAO_QL, kich='1366x768'):
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', kich)
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1');localStorage.removeItem('hm-hieu-ung')")      # hiệu ứng bật: lỗi chỉ có khi màn có hoạt cảnh vào
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        td.tinh(BOC)
        td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps({'giao': giao, 'duyet': DUYET}, ensure_ascii=False))
        td.tinh("location.hash='#/man/quan-ly'")
        self.cho("document.querySelector('.m-ql-ng')&&document.querySelector(%s)" % json.dumps('.m-ql-v' if giao['ql']['viec'] else '.m-ql-cots'))
        self.cho("!document.getElementById('hm-man').getAnimations().some(function(a){return a.playState==='running'})")      # hoạt cảnh vào màn đã xong
        return td

    def ngan(self, ten):
        """Mở ngăn của một người, trả chữ trong ngăn (khoảng trắng đã gọn)."""
        self.td.tinh("document.querySelector('[data-lam=ql-mo][data-ng=%s]').click()" % json.dumps(ten, ensure_ascii=False))
        self.cho("!document.getElementById('ql-ngan').hidden&&document.getElementById('ql-ngan-t').textContent===%s" % json.dumps(ten, ensure_ascii=False))
        return ' '.join(self.td.tinh("document.getElementById('ql-ngan-than').innerText").split())

    def test_ngan_nguoi_tra_loi_duoc_ngay(self):
        """Ngăn người: người này đang thế nào (Bàn Việc, lần cuối thấy, phiên bản, Drive bằng lời thường, việc theo nhóm, mảng phụ trách) và
        tôi làm gì được với họ (Giao việc cho người này, Xem việc của người này). Người chưa cài Bàn Việc: nói rõ lý do và bước tiếp."""
        td = self.mo_quan_ly()
        chi = self.ngan('Chi')
        for x in ('Đang tắt', 'Thấy lần cuối', 'Phiên bản 25', 'Google Drive Sẵn sàng', '4 đang giữ', '1 trễ hạn', 'Trễ hạn', 'Xác nhận số dư với Thép Việt',
                  'Đang làm', 'Làm được Báo giá, Công nợ', 'Khách phụ trách Nhôm Tân Á', 'Giao việc cho người này', 'Xem việc của người này'):
            self.assertIn(x, chi)
        self.assertIn('Vừa xong Báo cáo tồn kho tháng 11', self.ngan('Em'))
        dung = self.ngan('Dung')
        self.assertIn('Chờ nhận Đối chiếu công nợ tháng 11', dung)
        self.assertIn('Máy chưa thấy thư mục công ty.', dung)                       # nấc Drive đang kẹt, nói bằng lời thường
        giang = self.ngan('Giang')
        for x in ('chưa cài Bàn Việc', 'chưa nhận tin nhắn', 'người điều hành cài', 'Giao việc cho người này', 'việc chờ tới khi họ có Bàn Việc'):
            self.assertIn(x, giang)                                                 # B73: vẫn giao được, kèm lời báo việc phải chờ
        self.assertEqual(td.tinh("document.querySelector('#ql-ngan a[href^=\"#/man/giao/\"]').getAttribute('href')"), '#/man/giao/Giang')
        for x in ('Xem việc của người này', 'Thấy lần cuối'):
            self.assertNotIn(x, giang)
        self.ngan('Chi')
        td.tinh("document.querySelector('#ql-ngan [data-lam=ql-xem-viec]').click();" + HAI_KHUNG)
        self.assertTrue(td.tinh("document.getElementById('ql-ngan').hidden&&document.querySelector('.m-ql-loc select[data-k=nguoi]').value==='Chi'"))
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-bang .m-ql-v-ai'),function(e){return e.textContent}).filter(function(x){return x.indexOf('Chi')<0}).length"), 0)
        self.ngan('Chi')
        td.tinh("document.querySelector('#ql-ngan a[href^=\"#/man/giao/\"]').click()")
        self.cho("location.hash==='#/man/giao/Chi'&&document.getElementById('g-cho')")
        self.assertIn('Chi', td.tinh("document.getElementById('g-cho').textContent"))
        # đọc việc xong (máy giả trả thẻ xác nhận đề xuất Bình), người chọn sẵn vẫn là Chi ở ô Hay người khác
        td.tinh("var F=window.fetch;window.fetch=function(u,o){return String(u).indexOf('/api/giao-viec')>=0&&String((o||{}).body).indexOf('giao_doc')>=0"
                "?Promise.resolve(new Response(%s,{status:200,headers:{'Content-Type':'application/json'}})):F.apply(this,arguments)};"
                "document.getElementById('g-chu').value='Soạn báo giá nhôm';document.querySelector('[data-lam=g-doc]').click()" % json.dumps(json.dumps(DOC, ensure_ascii=False), ensure_ascii=False))
        self.cho("document.querySelector('[name=khac]')")
        self.assertEqual(td.tinh("document.querySelector('[name=khac]').value"), 'Chi')
        self.assertEqual(td.loi, [], td.loi)

    def test_bo_cuc_theo_mat_nguoi_quan_ly(self):
        """Thứ nhìn đầu tiên là thứ phải làm: thẻ Cần bạn quyết đứng trước bản đồ, cột Trễ hạn đứng đầu bảng việc, người có việc trễ hay
        máy cần giúp đứng đầu lưới người, người chưa cài Bàn Việc gom thành một hàng gọn ở cuối."""
        td = self.mo_quan_ly()
        self.assertTrue(td.tinh("document.getElementById('ql-k-can').getBoundingClientRect().left<document.querySelector('.m-ql-sao').getBoundingClientRect().left"))
        self.assertEqual(td.tinh("document.querySelector('#ql-bang .m-ql-cot h3').textContent.replace(/\\d+$/,'')"), 'Trễ hạn')
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-ng .m-ql-ng'),function(e){return e.dataset.ng}).join('|')"), 'Bình|Chi|Dung|Nhân viên A|Em')
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-ng .m-ql-ngc'),function(e){return e.dataset.ng}).join('|')"), 'Giang')
        self.assertIn('Chưa cài Bàn Việc', td.tinh("document.querySelector('#ql-ng .m-ql-chua').textContent"))
        self.assertEqual(td.loi, [], td.loi)

    # khung của các khối đứng trực tiếp trong lưới: có viền liền và có nền không
    KHOI = ("[].map.call(document.querySelectorAll('#ql-than>section:not([hidden]),#ql-than>.m-ql-sao'),function(e){var s=getComputedStyle(e);"
            "return (e.id||'sao')+':'+(parseFloat(s.borderTopWidth)>=1&&s.borderTopStyle==='solid'&&(s.backgroundColor!=='rgba(0, 0, 0, 0)'||s.backgroundImage!=='none'))}).join(' ')")
    # vị trí các khối so với lưới: lệch trên giữa hai khối cùng hàng, khoảng hở tới mép phải của lưới
    LUOI = ("JSON.stringify((function(){var B=function(s){return document.querySelector(s).getBoundingClientRect()},t=B('#ql-than'),v=B('#ql-k-viec'),c=B('#ql-cuoi'),k=B('#ql-k-can'),s=B('.m-ql-sao');"
            "return {viec_cuoi:Math.round(Math.abs(v.top-c.top)),cuoi_sau:c.left>=v.right,cuoi_duoi:c.top>=v.bottom,ho_cuoi:Math.round(t.right-c.right),ho_viec:Math.round(t.right-v.right),"
            "can_sao:Math.round(Math.abs(k.top-s.top)+Math.abs(k.bottom-s.bottom)),ho_sao:Math.round(t.right-s.right),rong:Math.round(t.width),ngang:Math.max(0,document.documentElement.scrollWidth-innerWidth)}})())")

    def test_moi_khoi_mot_the_phu_het_be_ngang(self):
        """Chủ (10/12): khối Việc và Tóm tắt cuối ngày "trống trải, lỏng lẻo", dồn về bên trái. Mỗi khối là một thẻ có viền và nền; trên màn rộng
        Tóm tắt nằm cạnh khối Việc và chạm mép phải của lưới; Cần bạn quyết và bản đồ cao bằng nhau."""
        td = self.mo_quan_ly()
        self.assertEqual(td.tinh(self.KHOI), 'ql-k-tl:true ql-k-can:true sao:true ql-k-ng:true ql-k-viec:true ql-cuoi:true')
        r = json.loads(td.tinh(self.LUOI))
        self.assertGreater(r['rong'], 1200, r)                                      # màn dùng hết bề ngang, không bó ở 1040 px của vỏ
        self.assertEqual((r['viec_cuoi'], r['cuoi_sau'], r['ho_cuoi']), (0, True, 0), r)
        self.assertEqual((r['can_sao'], r['ho_sao'], r['ngang']), (0, 0, 0), r)
        self.assertEqual(td.loi, [], td.loi)

    def test_man_hep_xep_doc(self):
        """Dưới 1340 px (thử ở 1280): Tóm tắt xuống dưới khối Việc, cả hai dài hết bề ngang; không có thanh cuộn ngang."""
        td = self.mo_quan_ly(kich='1280x720')
        r = json.loads(td.tinh(self.LUOI))
        self.assertEqual((r['cuoi_duoi'], r['ho_cuoi'], r['ho_viec'], r['ngang']), (True, 0, 0, 0), r)
        self.assertEqual(td.loi, [], td.loi)

    def test_thanh_loc_mot_hang(self):
        """Thanh lọc gọn một hàng: ô tìm, hộp chọn người, nhóm nút liền nhau (ngày và hạn), hộp chọn loại việc. Chọn người ở hộp chọn là lọc
        ngay và tiêu điểm vẫn ở hộp chọn."""
        td = self.mo_quan_ly()
        r = json.loads(td.tinh("JSON.stringify((function(){var L=document.querySelector('.m-ql-loc'),o=[].map.call(L.querySelectorAll('#ql-tim,select,.m-ql-doan'),function(e){var b=e.getBoundingClientRect();return Math.round(b.top+b.height/2)});"
                               "return {so:o.length,lech:Math.max.apply(0,o)-Math.min.apply(0,o),nut:[].map.call(L.querySelectorAll('.m-ql-doan button'),function(b){return b.textContent}).join('|'),"
                               "nguoi:[].map.call(L.querySelector('select[data-k=nguoi]').options,function(x){return x.textContent}).join('|'),loai:L.querySelector('select[data-k=loai]').options[0].textContent,"
                               "thap:Math.min.apply(0,[].map.call(L.querySelectorAll('input,select,button'),function(e){return e.getBoundingClientRect().height}))}})())"))
        self.assertEqual((r['so'], r['nut'], r['loai']), (4, 'Hôm nay|Tuần này|Trễ hạn|Đã xong', 'Mọi loại việc'), r)
        self.assertLessEqual(r['lech'], 2, r)                                       # cả bốn nằm trên một hàng
        self.assertEqual(r['nguoi'], 'Mọi người|Nhân viên A|Bình|Chi|Dung|Em|Giang', r)
        self.assertGreaterEqual(r['thap'], 44, r)
        td.tinh("var s=document.querySelector('.m-ql-loc select[data-k=nguoi]');s.focus();s.value='Chi';s.dispatchEvent(new Event('change',{bubbles:true}));" + HAI_KHUNG)
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-bang .m-ql-v-ai'),function(e){return e.textContent}).filter(function(x){return x.indexOf('Chi')<0}).length+'|'"
                                 "+document.querySelectorAll('#ql-bang .m-ql-v').length+'|'+document.activeElement.dataset.k+'|'+document.activeElement.value"), '0|4|nguoi|Chi')
        td.tinh("document.querySelector('.m-ql-doan [data-k=tre]').click();" + HAI_KHUNG)
        self.assertEqual(td.tinh("document.querySelector('.m-ql-doan [data-k=tre]').getAttribute('aria-pressed')+'|'+document.querySelectorAll('#ql-bang .m-ql-v').length"
                                 "+'|'+document.querySelectorAll('#ql-bang .m-ql-v.tre').length"), 'true|1|1')
        self.assertEqual(td.loi, [], td.loi)

    def test_tom_tat_cuoi_ngay_khong_noi_hai_lan(self):
        """Tóm tắt cuối ngày: bốn ô số có nhãn (trễ hạn đỏ khi lớn hơn 0); ý đã nằm trong ô số thì không kể lại thành dòng; "Cần giúp" là một
        hàng cảnh báo, mỗi người một nút mở ngăn của người đó; ngày khác chọn ở hộp chọn góc thẻ."""
        td = self.mo_quan_ly()
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-cuoi .m-ql-tom li'),function(e){return e.querySelector('b').textContent+' '+e.querySelector('span').textContent+' '+e.className}).join('|')"),
                         '2 xong ok|3 giao mới p4|11 còn mở |3 trễ hạn loi')
        chu = td.tinh("document.getElementById('ql-cuoi-than').textContent")
        for x in ('Giao mới hôm nay', 'Còn mở:', 'Cần giúp:'):
            self.assertNotIn(x, chu)
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-cuoi .m-ql-giup [data-lam=ql-mo]'),function(b){return b.textContent}).join('|')"), 'Dung: máy cần giúp|Bình: 2 việc trễ')
        td.tinh("document.querySelector('#ql-cuoi .m-ql-giup [data-ng=Dung]').click()")
        self.cho("!document.getElementById('ql-ngan').hidden&&document.getElementById('ql-ngan-t').textContent==='Dung'")
        td.tinh("document.querySelector('#ql-ngan [data-lam=ql-dong]').click();" + HAI_KHUNG)
        n = td.tinh("document.querySelector('#ql-cuoi-goc select').options.length")
        self.assertGreater(n, 1)
        td.tinh("var s=document.querySelector('#ql-cuoi-goc select');s.value='1';s.dispatchEvent(new Event('change',{bubbles:true}));" + HAI_KHUNG)
        self.assertEqual(td.tinh("document.querySelector('#ql-cuoi-goc select').value"), '1')
        self.assertNotEqual(td.tinh("document.getElementById('ql-cuoi-than').textContent"), chu)
        self.assertEqual(td.loi, [], td.loi)

    def test_chua_co_viec_van_thay_bo_cuc(self):
        """Công ty chưa giao việc nào: khối Việc vẫn vẽ khung bốn cột ở dạng mờ, một dòng hướng dẫn và nút Giao việc (không còn khung nét đứt
        trống); thanh lọc ẩn; Tóm tắt thu thành một dòng thay cho bốn số 0, vẫn giữ hàng Cần giúp."""
        ql = xem_quan_ly.mau_trong(time.time())
        td = self.mo_quan_ly({'ds': xem_quan_ly.ds_cua(ql, 'Nhân viên A'), 'ql': ql, 'cho_gui': [], 'tra': []})
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-bang .m-ql-cots.mo .m-ql-cot h3'),function(e){return e.textContent}).join('|')"), 'Trễ hạn|Chờ nhận|Đang làm|Chờ duyệt')
        self.assertEqual(td.tinh("document.querySelector('#ql-bang .m-ql-cots').getAttribute('aria-hidden')+'|'+document.querySelector('.m-ql-loc').hidden"
                                 "+'|'+document.querySelectorAll('#ql-bang a.hm-nut-chinh[href=\"#/man/giao\"]').length+'|'+document.querySelectorAll('#ql-than .m-ql-khoi .m-ql-rong').length"), 'true|true|1|0')
        self.assertIn('Chưa có việc nào đang chạy.', td.tinh("document.querySelector('#ql-bang .m-ql-huong').textContent"))
        self.assertEqual(td.tinh("document.querySelectorAll('#ql-cuoi .m-ql-tom').length+'|'+document.querySelector('#ql-cuoi .m-ql-tom-khong').textContent"
                                 "+'|'+document.querySelector('#ql-cuoi .m-ql-giup [data-lam=ql-mo]').textContent"), '0|Hôm nay chưa có việc nào.|Nhân viên F: máy cần giúp')
        self.assertEqual(td.tinh(self.KHOI), 'ql-k-tl:true ql-k-can:true sao:true ql-k-ng:true ql-k-viec:true ql-cuoi:true')
        r = json.loads(td.tinh(self.LUOI))
        self.assertEqual((r['viec_cuoi'], r['ho_cuoi'], r['ngang']), (0, 0, 0), r)
        self.assertEqual(td.loi, [], td.loi)

    def test_dong_ngan_khong_ve_lai_man(self):
        """Đóng ngăn chỉ ẩn ngăn (lỗi "chớp như F5"): mọi nút DOM của màn vẫn là chính nút cũ, không nút nào bị dựng lại; màn không cuộn đi
        đâu; không hoạt cảnh nào mới chạy. Thử ngăn người và ngăn việc."""
        td = self.mo_quan_ly()
        time.sleep(1.2)                                                             # hoạt cảnh vào của hàng số (0,5 giây, trễ dần) đã xong
        td.tinh("var m=document.getElementById('hm-man');m.scrollTop=420;window.__cuon=m.scrollTop;window.__nut=[].slice.call(document.querySelectorAll('#ql-than *'));"
                "window.__hc=new Set(document.getAnimations());1")
        self.assertGreater(td.tinh("window.__cuon"), 100)
        self.assertGreater(td.tinh("window.__nut.length"), 150)
        for loai, js_mo in (('người', "document.querySelector('.m-ql-ng').click()"), ('việc', "document.querySelector('.m-ql-v').click()")):
            td.tinh(js_mo)
            self.cho("!document.getElementById('ql-ngan').hidden")
            td.tinh("document.querySelector('#ql-ngan [data-lam=ql-dong]').click();" + HAI_KHUNG)
            r = json.loads(td.tinh("JSON.stringify({mat:window.__nut.filter(function(e){return !e.isConnected}).length,"
                                   "so:document.querySelectorAll('#ql-than *').length-window.__nut.length,cuon:document.getElementById('hm-man').scrollTop-window.__cuon,"
                                   "moi:document.getAnimations().filter(function(a){return !window.__hc.has(a)&&a.playState==='running'}).map(function(a){return a.animationName||'chuyển tiếp'})})"))
            self.assertEqual(r, {'mat': 0, 'so': 0, 'cuon': 0, 'moi': []}, 'mở ngăn %s rồi đóng' % loai)
        self.assertEqual(td.loi, [], td.loi)

    def test_dong_la_sach(self):
        td = self.mo_quan_ly()
        mo = {'người': "document.querySelector('.m-ql-ng').click()", 'việc': "document.querySelector('.m-ql-v').click()"}
        dong = {'nút Đóng': "document.querySelector('#ql-ngan [data-lam=ql-dong]').click()", 'bấm ra ngoài': "document.getElementById('ql-mo-nen').click()", 'Esc': ''}
        for loai, js_mo in mo.items():
            for cach, js_dong in dong.items():
                td.tinh(js_mo)
                self.cho("!document.getElementById('ql-ngan').hidden")
                if not js_dong:
                    td.phim('Escape')      # phím thật: Esc chỉ đóng ngăn, màn Quản lý vẫn ở lại (vỏ cũng nghe Esc để về trang chính)
                td.tinh((js_dong or '0') + ';' + HAI_KHUNG)
                self.assertEqual(td.tinh("location.hash"), '#/man/quan-ly', 'đóng ngăn %s bằng %s mà rời màn Quản lý' % (loai, cach))
                self.assertEqual(json.loads(td.tinh(XEM)), SACH, 'mở ngăn %s rồi đóng bằng %s' % (loai, cach))
        self.assertEqual(td.loi, [], td.loi)
