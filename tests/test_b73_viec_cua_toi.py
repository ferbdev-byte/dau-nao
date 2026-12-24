# -*- coding: utf-8 -*-
"""B73: màn Việc của tôi xếp theo "tôi cần làm gì bây giờ". Đầu màn là khối Cần bạn làm (việc chờ bạn nhận, việc bạn đang giữ xếp theo hạn,
trễ hạn lên đầu, kết quả trợ lý mới chưa xem); dưới là ba tab có số đếm: Người giao, Trợ lý, Đã xong. Mỗi việc một thẻ: tên ngắn một dòng,
dòng phụ, nhãn trạng thái, đúng một nút chính; việc phụ nằm trong menu ba chấm; bấm thẻ mở ngăn bên phải mà không vẽ lại màn."""
from khung import *  # noqa: F401,F403
import datetime

import test_giao_dien as gd
from test_ban_viec_moi import BOC
from test_b62_responsive import HAI_KHUNG
from test_b73_giao_viec import GIA, viec_mau

HOM_NAY = time.mktime(datetime.date.today().timetuple())      # 0 giờ hôm nay theo giờ máy: việc xong "hôm nay", "hôm qua" không lệch khi bài chạy lúc nửa đêm
NGAY = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
DAI = ('Lập bảng công nợ tháng 11 cho toàn bộ khách mua phế liệu nhôm, đồng, inox và thép của kho Bình Dương\n'
       'Đọc hết từng dòng trong sổ rồi ghi lại số còn nợ của từng khách.')
LICH = [{'luc': int(HOM_NAY) - 7200, 'ai': 'Nhân viên A', 'lam': 'giao', 'ly': ''}, {'luc': int(HOM_NAY) - 3600, 'ai': 'Nhân viên D', 'lam': 'nhan', 'ly': ''}]


def mau():
    """Bàn của Nhân viên D: năm việc người giao (chờ nhận, trễ hạn, đang làm, đã nộp, làm cùng) và việc trợ lý (đang làm, chờ, xong hôm nay,
    xong hôm qua hai lần liền nhau, xong từ 23 ngày trước)."""
    nhan = {'Nhân viên D': int(HOM_NAY) - 3600}
    ds = {'bat': True, 'ten': 'Nhân viên D', 'cao_nhat': False, 'quan_ly': False, 'tu_giao': False, 'claude': False, 'loai_viec': [], 'nguoi': [], 'luc': int(time.time()),
          'cua_toi': [viec_mau('gv-lam', tt='nhan', nhan=nhan, han=NGAY(5), lich=LICH, noi_dung='Soạn hợp đồng gv-lam\nGhi rõ điều khoản giao hàng tại kho.'),
                      viec_mau('gv-nop', tt='xem', nhan=nhan, ket={'ten_tep': 'HD.docx', 'ghi_chu': '', 'tep': ''}),
                      viec_mau('gv-cho', han=NGAY(3), khach='Thép Việt'),
                      viec_mau('gv-tre', tt='nhan', nhan=nhan, han=NGAY(-1))],
          'cung_lam': [viec_mau('gv-phu', den='Nhân viên E', phu=['Nhân viên D'], kieu='cung')], 'da_giao': [], 'theo_doi': []}
    xong = [{'ten': DAI, 'luc': HOM_NAY + 60, 'ket_qua': 'Đã lập xong bảng công nợ, 14 khách.'},
            {'ten': 'Đếm file trong thư mục làm việc', 'luc': HOM_NAY - 3600, 'ket_qua': '12 file.'},
            {'ten': 'Đếm file trong thư mục làm việc', 'luc': HOM_NAY - 7200, 'ket_qua': '12 file.'},
            {'ten': 'Rà phiếu cân tháng 10', 'luc': HOM_NAY - 23 * 86400, 'ket_qua': 'Khớp.'},
            {'ten': 'Gom báo giá quý 3', 'luc': HOM_NAY - 24 * 86400, 'ket_qua': ''}]
    return {'giao': {'ds': ds, 'cho_gui': [], 'tra': []},
            'viec': {'lam': {'so': 1, 'ds': [{'ten': 'Rà hợp đồng mua phế liệu Hoà Phát', 'luc': time.time() - 300}]},
                     'cho': {'so': 1, 'ds': [{'ten': 'Đối chiếu phiếu cân tháng 11', 'luc': time.time() - 900}]},
                     'xong': {'so': 9, 'ds': xong}}}


RONG = {'giao': {'ds': {'bat': True, 'ten': 'Nhân viên D', 'cao_nhat': False, 'quan_ly': False, 'tu_giao': False, 'claude': False, 'loai_viec': [], 'nguoi': [], 'luc': 0,
                        'cua_toi': [], 'cung_lam': [], 'da_giao': [], 'theo_doi': []}, 'cho_gui': [], 'tra': []},
        'viec': {'lam': {'so': 0, 'ds': []}, 'cho': {'so': 0, 'ds': []}, 'xong': {'so': 0, 'ds': []}}}
# các thẻ việc trong một khối: khoá, tên, nhãn trạng thái, chữ các nút chính, có nút ba chấm không
THE = ("(function(goc){return JSON.stringify([].map.call(document.querySelectorAll(goc+' .m-v-the'),function(e){var c=e.querySelector('.m-v-chip');"
       "return {k:e.dataset.k,ten:e.querySelector('.m-v-ten').textContent,chip:c?c.textContent:'',"
       "chinh:[].map.call(e.querySelectorAll('.hm-nut-chinh'),function(b){return b.textContent}).join('|'),ba:!!e.querySelector('[data-lam=v-menu]')}}))})")
NGAN_MO = "!document.getElementById('v-ngan').hidden"
MO_THE = "document.querySelector('#v-p-giao .m-v-the[data-k=\"g:gv-lam\"] .m-v-mo').click()"


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class ManViecCuaToi(unittest.TestCase):
    def cho(self, js, han=10):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def mo(self, them=None, kich='1366x768', man='viec', thay="document.getElementById('v-can')"):
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', kich)
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1');localStorage.removeItem('hm-hieu-ung');localStorage.removeItem('bv-v-xem')")
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        td.tinh(BOC)
        td.tinh(GIA)
        td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps(them or mau(), ensure_ascii=False))
        if man:
            td.tinh("location.hash='#/man/%s'" % man)
        self.cho(thay)
        self.cho("!document.getElementById('hm-man').getAnimations().some(function(a){return a.playState==='running'})")
        return td

    def the(self, goc):
        return json.loads(self.td.tinh(THE + '(%s)' % json.dumps(goc)))

    def test_can_ban_lam_o_dau_man_xep_theo_viec_gap(self):
        """Trễ hạn lên đầu, rồi việc chờ bạn nhận, việc đang giữ theo hạn, cuối là kết quả trợ lý mới chưa xem. Việc đã nộp và việc trợ lý
        xong từ lâu không nằm ở đây."""
        td = self.mo()
        the = self.the('#v-can-ds')
        self.assertEqual([x['k'] for x in the[:4]], ['g:gv-tre', 'g:gv-cho', 'g:gv-phu', 'g:gv-lam'], the)
        self.assertEqual([(x['k'][0], x['ten'][:16], x['chip']) for x in the[4:]], [('t', 'Lập bảng công nợ', 'Kết quả mới'), ('t', 'Đếm file trong t', 'Kết quả mới')], the)
        self.assertEqual([x['chip'] for x in the[:4]], ['Trễ hạn', 'Chờ nhận', 'Chờ nhận', 'Đang làm'], the)
        self.assertEqual(td.tinh("document.getElementById('v-can-dem').textContent"), '6 việc')
        self.assertTrue(td.tinh("document.querySelector('#v-can-ds .m-v-the').classList.contains('tre')"))
        self.assertTrue(td.tinh("var a=document.getElementById('v-can').getBoundingClientRect(),b=document.getElementById('v-tab').getBoundingClientRect();a.bottom<=b.top+1"))
        self.assertEqual(td.loi, [], td.loi)

    def test_khong_co_gi_thi_mot_dong(self):
        td = self.mo(RONG)
        self.assertEqual(self.the('#v-than'), [])
        self.assertEqual(td.tinh("document.getElementById('v-can-ds').textContent"), 'Không có gì cần làm lúc này. Có việc mới thì trang chính báo và việc hiện ở đây.')      # B131: nói làm gì tiếp
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#v-tab [role=tab]'),function(b){return b.textContent}).join('|')"),
                         'Người giao (0)|Trợ lý (0)|Đã xong (0)')
        self.assertLess(td.tinh("document.getElementById('v-than').offsetHeight"), 420)      # màn rỗng gọn, không ba thẻ lớn trống
        self.assertEqual(td.loi, [], td.loi)

    def test_ba_tab_co_so_dem_doi_tab_khong_ve_lai(self):
        td = self.mo()
        tab = "[].map.call(document.querySelectorAll('#v-tab [role=tab]'),function(b){return b.textContent+(b.getAttribute('aria-selected')==='true'?'*':'')}).join('|')"
        self.assertEqual(td.tinh(tab), 'Người giao (5)*|Trợ lý (2)|Đã xong (9)')
        self.assertEqual(len(self.the('#v-p-giao')), 5)
        td.tinh("window.__nut=[].slice.call(document.querySelectorAll('#v-than *'));document.querySelector('[data-lam=v-tab][data-k=tro-ly]').click();" + HAI_KHUNG)
        self.assertEqual(td.tinh(tab), 'Người giao (5)|Trợ lý (2)*|Đã xong (9)')
        self.assertEqual(td.tinh("[document.getElementById('v-p-giao').hidden,document.getElementById('v-p-tro-ly').hidden,document.getElementById('v-p-xong').hidden].join()"), 'true,false,true')
        self.assertEqual([(x['chip'], x['chinh']) for x in self.the('#v-p-tro-ly')], [('Trợ lý đang làm', ''), ('Chờ tới lượt', '')])
        self.assertEqual(td.tinh("window.__nut.filter(function(e){return !e.isConnected}).length+'/'+(document.querySelectorAll('#v-than *').length-window.__nut.length)"), '0/0')
        self.assertEqual(td.loi, [], td.loi)

    def test_the_viec_mot_nut_chinh_va_menu_phu(self):
        """Mỗi thẻ: tên một dòng không quá 80 ký tự, nhiều nhất một nút chính đúng theo trạng thái; việc phụ nằm trong menu ba chấm."""
        td = self.mo()
        the = {x['k']: x for x in self.the('#v-p-giao')}
        self.assertEqual({k: v['chinh'] for k, v in the.items()},
                         {'g:gv-tre': 'Đã làm xong', 'g:gv-cho': 'Nhận', 'g:gv-phu': 'Nhận', 'g:gv-lam': 'Đã làm xong', 'g:gv-nop': ''}, the)
        xong = self.the('#v-p-xong')
        self.assertEqual((xong[0]['chinh'], len(xong[0]['ten']) <= 80, xong[0]['ten'].endswith('…')), ('Xem kết quả', True, True), xong[0])
        self.assertTrue(td.tinh("[].every.call(document.querySelectorAll('#v-than .m-v-the'),function(e){return e.querySelectorAll('.hm-nut-chinh').length<=1})"))
        self.assertLess(td.tinh("document.querySelector('#v-can-ds .m-v-ten').offsetHeight"), 34)      # tên việc một dòng
        self.assertIn('Nhân viên A giao', td.tinh("document.querySelector('#v-p-giao .m-v-the[data-k=\"g:gv-cho\"] .m-v-phu').textContent"))
        self.assertIn('Trợ lý', td.tinh("document.querySelector('#v-p-xong .m-v-phu').textContent"))
        td.tinh("document.querySelector('#v-p-giao .m-v-the[data-k=\"g:gv-tre\"] [data-lam=v-menu]').click()")
        self.cho("!document.getElementById('v-menu').hidden")
        muc = json.loads(td.tinh("JSON.stringify([].map.call(document.querySelectorAll('#v-menu a,#v-menu button'),function(e){return [e.textContent,e.getAttribute('href')||e.dataset.gv||'']}))"))
        self.assertEqual(muc, [['Chuyển', 'chuyen'], ['Trả lại (không phải việc của tôi)', 'tra'], ['Hỏi lại người giao', '#/man/tin-nhan/v%3Agv-tre']], muc)
        self.assertTrue(td.tinh("document.getElementById('v-menu').contains(document.activeElement)"))
        td.phim('Escape')                                                           # Esc chỉ đóng menu, màn còn nguyên, tiêu điểm về nút ba chấm
        td.tinh(HAI_KHUNG)
        self.assertEqual((td.tinh("document.getElementById('v-menu').hidden"), td.tinh("location.hash"), td.tinh("document.activeElement.dataset.lam")), (True, '#/man/viec', 'v-menu'))
        td.tinh("document.querySelector('#v-p-giao .m-v-the[data-k=\"g:gv-tre\"] [data-lam=v-menu]').click()")
        self.cho("!document.getElementById('v-menu').hidden")
        td.tinh("document.querySelector('#v-menu [data-gv=tra]').click()")
        self.cho("document.querySelector('dialog.m-giao-hop[open]')")                 # mục menu chạy đúng việc của nó: hộp hỏi lý do trả lại
        self.assertTrue(td.tinh("document.getElementById('v-menu').hidden"))
        self.assertEqual(td.loi, [], td.loi)

    def test_bam_the_mo_ngan_dong_ngan_khong_ve_lai_man(self):
        """Ngăn bên phải có lời dặn đầy đủ và lịch sử. Mở rồi đóng (nút Đóng, bấm ra ngoài, Esc) chỉ ẩn ngăn: không nút nào của màn bị dựng lại,
        màn không cuộn đi đâu, vẫn ở màn Việc của tôi."""
        td = self.mo()
        td.tinh("var m=document.getElementById('hm-man');m.scrollTop=160;window.__cuon=m.scrollTop;window.__nut=[].slice.call(document.querySelectorAll('#v-than *'));1")
        self.assertGreater(td.tinh("window.__nut.length"), 80)
        for cach, dong in (('nút Đóng', "document.querySelector('#v-ngan [data-lam=v-dong]').click()"), ('bấm ra ngoài', "document.getElementById('v-nen').click()"), ('Esc', '')):
            td.tinh(MO_THE)
            self.cho(NGAN_MO)
            chu = td.tinh("document.getElementById('v-ngan').textContent")
            for x in ('Soạn hợp đồng gv-lam', 'Ghi rõ điều khoản giao hàng tại kho.', 'Lịch sử', 'Nhân viên A'):
                self.assertIn(x, chu)
            self.assertTrue(td.tinh("document.getElementById('v-ngan').contains(document.activeElement)"))
            if not dong:
                td.phim('Escape')
            td.tinh((dong or '0') + ';' + HAI_KHUNG)
            r = json.loads(td.tinh("JSON.stringify({an:document.getElementById('v-ngan').hidden&&document.getElementById('v-nen').hidden,bam:location.hash,"
                                   "mat:window.__nut.filter(function(e){return !e.isConnected}).length,so:document.querySelectorAll('#v-than *').length-window.__nut.length,"
                                   "cuon:document.getElementById('hm-man').scrollTop-window.__cuon,ve:(document.activeElement.closest('.m-v-the')||{dataset:{}}).dataset.k||''})"))
            self.assertEqual(r, {'an': True, 'bam': '#/man/viec', 'mat': 0, 'so': 0, 'cuon': 0, 've': 'g:gv-lam'}, 'đóng ngăn bằng %s' % cach)
        self.assertEqual(td.loi, [], td.loi)

    def test_xem_ket_qua_mo_ngan_va_thoi_la_viec_moi(self):
        td = self.mo()
        td.tinh("document.querySelector('#v-can-ds .m-v-the[data-k^=\"t:\"] .hm-nut-chinh').click()")
        self.cho(NGAN_MO)
        chu = td.tinh("document.getElementById('v-ngan').textContent")
        for x in ('Đọc hết từng dòng trong sổ rồi ghi lại số còn nợ của từng khách.', 'Đã lập xong bảng công nợ, 14 khách.', 'Chưa đúng'):
            self.assertIn(x, chu)
        td.tinh("document.querySelector('#v-ngan [data-lam=v-dong]').click();" + HAI_KHUNG)
        self.assertEqual(td.tinh("document.getElementById('v-can-dem').textContent"), '5 việc')      # kết quả đã xem thì rời khối Cần bạn làm
        self.assertEqual(td.loi, [], td.loi)

    def test_chua_dung_hoi_sai_cho_nao_va_noi_ro_dieu_se_xay_ra(self):
        td = self.mo()
        td.tinh("window.__goi=[];var l0=HM.api.lam;HM.api.lam=function(c,t){if(c==='phan-hoi'){window.__goi.push([c,t]);return Promise.resolve({ok:true})}return l0(c,t)};"
                "document.querySelector('[data-lam=v-tab][data-k=xong]').click();document.querySelector('#v-p-xong .m-v-the [data-lam=v-menu]').click()")
        self.cho("!document.getElementById('v-menu').hidden")
        td.tinh("document.querySelector('#v-menu [data-lam=chua-dung]').click()")
        cd = "document.querySelector('dialog.bv-cd[open]')"
        self.cho(cd)
        chu = td.tinh(cd + ".textContent")
        for x in ('Sai chỗ nào?', 'Trợ lý không tự làm lại việc này.', 'Người điều hành'):
            self.assertIn(x, chu)
        self.assertGreaterEqual(td.tinh(cd + ".querySelectorAll('[data-nhanh]').length"), 3)
        td.tinh(cd + ".querySelector('[data-nhanh]').click()")
        nhanh = td.tinh(cd + ".querySelector('textarea').value")
        self.assertEqual(nhanh, td.tinh(cd + ".querySelector('[data-nhanh]').textContent"))
        td.tinh(cd + ".querySelector('form').requestSubmit()")
        self.cho("!%s&&window.__goi.length===1" % cd)
        kq = json.loads(td.tinh("JSON.stringify(window.__goi[0])"))
        self.assertEqual((kq[0], kq[1]['cau_sua'], kq[1]['viec'].startswith('Việc được giao: Lập bảng công nợ')), ('phan-hoi', nhanh, True), kq)
        self.assertEqual(td.loi, [], td.loi)

    def test_da_xong_bay_ngay_nhom_theo_ngay_gop_viec_trung(self):
        td = self.mo()
        td.tinh("document.querySelector('[data-lam=v-tab][data-k=xong]').click();" + HAI_KHUNG)
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#v-p-xong .m-v-ngay'),function(e){return e.textContent}).join('|')"), 'Hôm nay|Hôm qua')
        gan = json.loads(td.tinh("JSON.stringify([].map.call(document.querySelectorAll('#v-p-xong>.m-v-ds .m-v-the'),function(e){var l=e.querySelector('.m-v-lan');return [e.querySelector('.m-v-ten').textContent.slice(0,8),l?l.textContent:'']}))"))
        self.assertEqual(gan, [['Lập bảng', ''], ['Đếm file', '×2']], gan)
        cu = json.loads(td.tinh("var d=document.querySelector('#v-p-xong details.m-v-cu');JSON.stringify([d.open,d.querySelector('summary').textContent,d.querySelectorAll('.m-v-the').length,d.textContent.indexOf('Còn 4 việc cũ hơn chưa kể ở đây')>=0])"))
        self.assertEqual(cu, [False, 'Xem việc cũ (6)', 2, True], cu)
        self.assertEqual(td.loi, [], td.loi)

    def test_trang_chinh_co_cham_so_va_viec_gap_nhat(self):
        td = self.mo(man='', thay="!document.getElementById('c-viec-dem').hidden")
        self.assertEqual(td.tinh("document.getElementById('c-viec-dem').textContent"), '6')
        dong = json.loads(td.tinh("JSON.stringify([].map.call(document.querySelectorAll('#c-viec>span'),function(e){return e.textContent}))"))
        self.assertEqual(len(dong), 2, dong)
        self.assertTrue('Soạn hợp đồng gv-tre' in dong[0] and 'Trễ hạn' in dong[0] and 'Soạn hợp đồng gv-cho' in dong[1] and 'Chờ nhận' in dong[1], dong)
        td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps(RONG, ensure_ascii=False))
        self.cho("document.getElementById('c-viec-dem').hidden")                      # không còn gì cần làm thì không chấm số
        self.assertEqual(td.loi, [], td.loi)

    def test_ban_phim_len_xuong_enter_esc(self):
        td = self.mo()
        k = "(document.activeElement.closest('.m-v-the')||{dataset:{}}).dataset.k"
        td.tinh("document.querySelector('#v-can-ds .m-v-mo').focus();1")
        td.phim('ArrowDown')
        self.assertEqual(td.tinh(k), 'g:gv-cho')
        td.phim('ArrowDown')
        td.phim('ArrowUp')
        self.assertEqual(td.tinh(k), 'g:gv-cho')
        td.phim('Enter')
        self.cho(NGAN_MO)
        self.assertIn('Soạn hợp đồng gv-cho', td.tinh("document.getElementById('v-ngan').textContent"))
        td.phim('Escape')
        td.tinh(HAI_KHUNG)
        self.assertEqual((td.tinh("document.getElementById('v-ngan').hidden"), td.tinh("location.hash"), td.tinh(k)), (True, '#/man/viec', 'g:gv-cho'))
        self.assertEqual(td.loi, [], td.loi)

    def test_luoi_day_man_va_man_hep_khong_tran(self):
        td = self.mo()
        r = json.loads(td.tinh("var a=[].map.call(document.querySelectorAll('#v-can-ds .m-v-the'),function(e){var b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top)]});"
                               "var t=document.getElementById('v-than').getBoundingClientRect();JSON.stringify({a:a.slice(0,2),rong:Math.round(t.width)})"))
        self.assertEqual(r['a'][0][1], r['a'][1][1], r)                              # màn rộng: thẻ xếp hai cột, không một cột dài bỏ trống nửa màn
        self.assertLess(r['a'][0][0], r['a'][1][0], r)
        self.assertGreater(r['rong'], 1200, r)
        td2 = self.mo(kich='phong-200')
        r = json.loads(td2.tinh("var m=document.getElementById('hm-man');JSON.stringify({tran:m.scrollWidth-m.clientWidth,ngang:document.documentElement.scrollWidth-document.documentElement.clientWidth,"
                                "thap:[].filter.call(document.querySelectorAll('#v-than button,#v-than a.dna-nut'),function(e){return e.offsetParent&&e.offsetHeight<44}).map(function(e){return e.textContent}),"
                                "cat:[].filter.call(document.querySelectorAll('#v-than .m-v-ten'),function(e){return e.offsetParent&&e.scrollWidth>e.clientWidth+1}).map(function(e){return e.textContent}),"      # màn hẹp: tên việc xuống dòng, không cắt bằng dấu ba chấm (B62)
                                "co:[].every.call(document.querySelectorAll('#v-than .m-v-ten,#v-than .m-v-phu,#v-than .m-v-chip'),function(e){return parseFloat(getComputedStyle(e).fontSize)>=16})})"))
        self.assertEqual(r, {'tran': 0, 'ngang': 0, 'thap': [], 'cat': [], 'co': True}, r)
        self.assertEqual(td2.loi, [], td2.loi)


if __name__ == '__main__':
    unittest.main()
