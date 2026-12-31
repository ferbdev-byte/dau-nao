# -*- coding: utf-8 -*-
"""B265b (bản demo, chưa có phía máy chủ): màn Trợ lý Zalo của Bàn Việc cho người điều hành (van-phong/src/ban-viec/man/tro-ly-zalo.js).

TroLyZaloMa không cần trình duyệt: màn nằm ở nút Thêm và chỉ bàn được công ty cho phép mới thấy, cổng nằm trong danh sách, màn chỉ gửi hai
lệnh (hỏi, kích hoạt; không gửi tin vào nhóm, không duyệt tiền), chữ gọi là trợ lý, kiểu chữ nằm dưới .m-tro-ly-zalo, tên xã khớp cả khi gõ
không dấu.
TroLyZaloTrinhDuyet mở trang thật trên bàn mẫu tạm của khung.ban_viec_thu. Bàn mẫu chưa kể phần này nên bài chèn tram.tro_ly_zalo ngay trong
trình duyệt và giả cổng /api/tro-ly-zalo: ba phần mỗi phần nhiều nhất một nút chính, chữ từ 16 px, chỗ bấm từ 44 px, hỏi một câu, kích hoạt
một nhóm có hỏi lại, dòng báo khi trợ lý mất đăng nhập hay tắt. Bài không gọi Zalo. Không có trình duyệt thì bỏ qua phần sau.
Demo 2 (cũng chưa có phía máy chủ): thẻ Hạn mức API và các số của trợ lý ở phần Tình trạng, đọc tram.tro_ly_zalo.han_muc và .hoat_dong. Kiểm mức của
tiền, cách viết số tiền, việc che khoá và số điện thoại (test_muc_tien_so_tien_va_che_chu), rồi thẻ trên trang thật ở từng mức và dòng báo ở trang
chính (test_the_han_muc_api_va_so_trong_ngay). Bài không gọi API nào tốn tiền."""
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd
from test_ban_viec_moi import BOC, CAM, DO, doc, node

# tên nhóm có dấu < để thấy màn không coi chữ của công ty là HTML
NHOM = [{'ma': 'n1', 'ten': 'Nhóm mẫu 1', 'xa': 'Xã An Phú'}, {'ma': 'n2', 'ten': 'Nhóm mẫu <b>2', 'xa': ''}, {'ma': 'n3', 'ten': 'Nhóm mẫu 3', 'xa': ''}]
CANH = [{'muc': 'canh', 'text': 'Ấp Mẫu 3 báo 180 kg, bảng tổng hợp ghi 145 kg. Lệch 35 kg.'},
        {'muc': 'loi', 'text': 'Nhóm mẫu <b>2 có 3 tin bị sót.', 'goi_y': 'Trợ lý đã lưu bổ sung.'}]
# cổng /api/tro-ly-zalo giả ngay trong trình duyệt: ghi lệnh vào window.__gui; hỏi thì trả một câu hai dòng, kích hoạt thì ghi tên xã vào nhóm
# của trạng thái chèn thêm (như công ty vừa nhận lệnh). window.__tra: câu trả lời thay cho lệnh kế tiếp; window.__cho: số mili giây chờ.
GIA = ("window.__gui=[];(function(){var F=window.fetch;window.fetch=function(u,o){if(String(u).indexOf('/api/tro-ly-zalo')<0)return F.apply(this,arguments);"
       "var b=JSON.parse(String((o||{}).body||'{}')),tra=window.__tra;window.__gui.push(b);window.__tra=null;"
       "if(!tra&&b.lenh==='kich-hoat')(window.__them.tro_ly_zalo.nhom||[]).forEach(function(n){if(n.ma===b.nhom)n.xa=b.xa});"
       "tra=tra||(b.lenh==='hoi'?{ok:true,tl:'Hôm nay 2 nhóm đã báo.\\nTổng 327 kg.',nguon:'tin các nhóm'}:{ok:true});"
       "return new Promise(function(x){setTimeout(function(){x(new Response(JSON.stringify(tra),{status:200,headers:{'Content-Type':'application/json'}}))},window.__cho||0)})}})()")
CHINH = "JSON.stringify([].filter.call(document.querySelectorAll('#hm-man .hm-nut-chinh'),function(e){return e.offsetParent}).map(function(e){return e.textContent}))"
BAO = "document.getElementById('bv-bao').textContent"
GUI = 'JSON.stringify(window.__gui)'


def zalo(**doi):
    luc = time.time()
    z = {'duoc': True, 'mau': True, 'tt': 'nghe', 'tu': 0, 'kiem': luc - 40, 'lam': '',
         'canh': [dict(c, luc=luc - 600 * (i + 1)) for i, c in enumerate(CANH)], 'nhom': [dict(n) for n in NHOM]}
    z.update(doi)
    return {'tro_ly_zalo': z}


# Demo 2: số bịa cho thẻ Hạn mức API (cùng hình với cổng /api/han-muc-api của công ty, thêm het_han và hom_nay_viec) và số của trợ lý trong ngày.
# Chuỗi giống khoá và số điện thoại (đầu số 010 không còn dùng) cũng là chữ bịa, ghép lúc chạy, để thấy màn không đưa chúng lên.
KHOA_GIA = 'sk-' + 'ant-' + 'khongphaikhoathat0000'
SDT_GIA = '0100000678'
HOAT = {'tra_ma': 42, 'goi_mo_hinh': 7, 'tran_mo_hinh': 30, 'sai_roi': 2}
# đọc hai thẻ của phần Tình trạng: màu thẻ, số dư, chip hạn dùng, thanh và hai vạch mốc, các câu, các dòng số [nhãn, số, lớp]
THE = """JSON.stringify((function(){var q=function(s,g){return [].slice.call((g||document).querySelectorAll(s))},hm=document.getElementById('tlz-hm'),tl=document.getElementById('tlz-tt'),
  dong=function(g){return q('.m-tro-ly-zalo-so li',g).map(function(li){return [li.children[0].textContent,li.children[1].textContent,li.className]})},
  du=hm.querySelector('.m-tro-ly-zalo-du'),th=hm.querySelector('.m-tro-ly-zalo-thanh'),tt=hm.querySelector('.tp-tt'),the=hm.querySelector('.tp-the'),o=function(e){return e?e.textContent:''};
  return {mau:the?the.getAttribute('style'):'',so:du?o(du.querySelector('b')):'',du:du?du.className:'',han:tt?[tt.className.trim(),tt.textContent]:null,
    thanh:th?[th.className.trim(),th.querySelector('i').style.width].concat(q('b',th).map(function(b){return b.style.left})):null,
    cau:q('p',hm).map(function(p){return [p.className,p.textContent]}),dong:dong(hm),tl:dong(tl),goi:q('.m-tro-ly-zalo-thanh i',tl).map(function(i){return i.style.width}),
    nho:o(tl.querySelector('small')),phai:o(hm.querySelector('.bd-pb-dau em')),dem:o(document.querySelector('#tlz-the .bv-dem')),an:getComputedStyle(hm).display,
    rong:tl.offsetWidth,chu:document.getElementById('hm-man').innerText}})())"""


def han_muc(**doi):
    luc = time.time()
    h = {'mau': False, 'co': True, 'so_du_moc': 20.0, 'con_lai': 14.0, 'da_dung_tu_moc': 6.0, 'muc': 'ok', 'bao_duoi': 10.0, 'ngung_duoi': 3.0, 'hom_nay': 0.3,
         'hom_nay_viec': [{'ten': 'Trợ lý', 'usd': 0.21}, {'ten': 'Chấm đêm', 'usd': 0}, {'ten': 'Đọc hợp đồng', 'usd': 0.08}, {'ten': '<b>' + SDT_GIA, 'usd': 0.01}],
         'du_bao_het_sau_ngay': 12.7, 'luc': luc - 120, 'het_han': luc + 20 * 86400, 'khoa_thu': {'da_dung': 12.4, 'con_lai': 487.6, 'muc': 'ok'},
         'khoa': KHOA_GIA, 'sdt': SDT_GIA}      # hai trường lạ: màn không được vẽ
    h.update(doi)
    return h


class TroLyZaloMa(unittest.TestCase):

    def test_man_o_nut_them_chi_ban_duoc_phep_moi_thay(self):
        m = doc('man', 'tro-ly-zalo.js')
        self.assertIn("HM.dangKy({ten:'tro-ly-zalo',nhan:'Trợ lý Zalo',them:true,", m)
        self.assertIn('duoc:t=>!!zl(t)', m)
        self.assertIn('const zl=t=>t&&t.tro_ly_zalo&&t.tro_ly_zalo.duoc?t.tro_ly_zalo:null;', m)
        self.assertIn("'tro-ly-zalo'", re.search(r'const CONG=\[(.*?)\];', doc('api.js'), re.S).group(1))
        with open(os.path.join(HERE, 'ban-viec.html'), encoding='utf-8') as f:
            self.assertIn("HM.dangKy({ten:'tro-ly-zalo'", f.read())            # trang đã dựng có màn này

    def test_chi_hoi_va_kich_hoat(self):
        """Chủ đã bỏ phần nhắn vào nhóm và để phần duyệt tiền lại sau: màn chỉ gửi hai lệnh, qua một cổng."""
        m = doc('man', 'tro-ly-zalo.js')
        self.assertEqual(re.findall(r"HM\.lam\(nut,'([a-z-]+)',\{lenh:'([a-z-]+)'", m), [('tro-ly-zalo', 'hoi'), ('tro-ly-zalo', 'kich-hoat')])
        self.assertEqual(len(re.findall(r'\blam\(', m)), 2)

    def test_chu_goi_la_tro_ly_kieu_nam_duoi_lop_cua_man(self):
        bo = lambda s: re.sub(r'/\*.*?\*/', '', s, flags=re.S)      # noqa: E731  không tính lời chú thích
        m, c = bo(doc('man', 'tro-ly-zalo.js')), bo(doc('man', 'tro-ly-zalo.css'))
        for x in ('bot', 'Bot', 'BOT', 'sếp'):
            self.assertNotIn(x, m, x)
        self.assertEqual(re.findall(r'@keyframes ([\w-]+)', c), ['m-tro-ly-zalo-day'])      # chuyển động của màn mang tên màn
        luat = re.findall(r'([^{}]+)\{', re.sub(r'@keyframes[^{]*\{(?:[^{}]*\{[^{}]*\})*\}', '', c))
        self.assertGreater(len(luat), 5)
        for l in luat:
            for s in l.split(','):
                self.assertIn('.m-tro-ly-zalo', s, s)                           # README: kiểu của một màn nằm dưới lớp .m-<tên màn>

    def test_ten_xa_khop_ca_khi_go_khong_dau(self):
        """Trùng cả tên thì chỉ lấy tên đó, không thì các tên có chứa chữ gõ; chữ Xã, Phường, Đặc khu ở đầu không tính."""
        m, ch = doc('man', 'tro-ly-zalo.js'), doc('man', '_chung.js')
        js = ('const HM={bv:{}};Object.assign(HM.bv,{' + ch[ch.index('  kd:s=>'):ch.rindex('};')] + '});'
              "const Z={xa:['Xã Mẫu','Xã Mẫu Đông','Phường Mẫu Tây','Đặc khu Thử']};" + m[m.index('const zBo='):m.index('const KHUNG=')]
              + "console.log(JSON.stringify(['mau','MẪU đông','xã mẫu','tay','thu','phuong','khong co','  ',''].map(zXa)))")
        self.assertEqual(node(self, js), [['Xã Mẫu'], ['Xã Mẫu Đông'], ['Xã Mẫu'], ['Phường Mẫu Tây'], ['Đặc khu Thử'], [], [], [], []])

    def test_muc_tien_so_tien_va_che_chu(self):
        """Demo 2. Mức của tiền API: 1 khi công ty báo sắp hết hay số dư hết hạn trong ba ngày, 2 khi đã ngừng hay đã hết hạn, chưa có số liệu thì 0.
        Số tiền viết kiểu Việt; số đếm thiếu thì ghi chưa có; chữ công ty soạn bị che khoá và số điện thoại, ngày giờ và số cân thì còn nguyên."""
        m = doc('man', 'tro-ly-zalo.js')
        che = ['Số 0100 000 678 nhắn 3 tin.', 'gọi +84100000678 nhé', '(' + SDT_GIA + ')', 'Lỗi ' + KHOA_GIA + ' hết.',
               'Lệch 35 kg, ghi 145 kg lúc 09:41 ngày 01-01-2027.', 'Tổng 1.200.000 đ, mã 20261231, 0,5 tấn.', None]
        js = ('const HM={esc:s=>String(s)},ZE=HM.esc;' + m[m.index('const Z_HAN='):m.index('/* tên xã khớp chữ gõ')]
              + "const n=1e6,h=o=>({han_muc:Object.assign({co:true,muc:'ok'},o)});console.log(JSON.stringify({"
              "tien:[zTien(null,n),zTien({},n),zTien({han_muc:{co:false,muc:'ngung_het'}},n),zTien(h({}),n),zTien(h({muc:'bao'}),n),zTien(h({muc:'ngung_het'}),n),"
              "zTien(h({het_han:n+4*86400}),n),zTien(h({het_han:n+2*86400}),n),zTien(h({het_han:n-1}),n),zTien(h({muc:'bao',het_han:n-1}),n)],"
              "so:[zSo({canh:[1,2],tt:'nghe'},n),zSo(Object.assign({canh:[1,2],tt:'tat'},h({muc:'bao'})),n),zSo(null,n)],"
              "usd:[zUsd(14),zUsd(0.294),zUsd(1234.5),zUsd(10,1),zUsd(2.5,1),zUsd('x')],con:[zCon(86400),zCon(86400+3599),zCon(2*86400+5*3600+59)],"
              "dem:[zDem(42,'câu'),zDem(0,'câu'),zDem(1234,'câu'),zDem(undefined,'câu'),zDem(null,'câu'),zDem('7','câu'),zDem(-1,'câu')],"
              "che:" + json.dumps(che, ensure_ascii=False) + ".map(zChe)}))")
        kq = node(self, js)
        self.assertEqual(kq['tien'], [0, 0, 0, 0, 1, 2, 0, 1, 2, 2])
        self.assertEqual(kq['so'], [2, 4, 0])
        self.assertEqual(kq['usd'], ['14,00 USD', '0,29 USD', '1.234,50 USD', '10 USD', '2,5 USD', '0,00 USD'])
        self.assertEqual(kq['con'], ['1 ngày', '1 ngày', '2 ngày 5 giờ'])      # từ một ngày: kể cả giờ lẻ; dưới một ngày thì HM.dai lo
        self.assertEqual(kq['dem'], ['42 câu', '0 câu', '1.234 câu', 'chưa có', 'chưa có', 'chưa có', 'chưa có'])
        self.assertEqual(kq['che'], ['Số •••• ••• 678 nhắn 3 tin.', 'gọi •••• ••• 678 nhé', '(•••• ••• 678)', 'Lỗi (khoá đã che) hết.', che[4], che[5], ''])


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class TroLyZaloTrinhDuyet(unittest.TestCase):

    def cho(self, js, han=10):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def dat(self, them):
        self.td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps(them, ensure_ascii=False))

    def do(self, ten):
        kq = json.loads(self.td.tinh(DO + "('#hm-man')"))
        self.assertEqual(kq['nho'], [], ten + ': chữ nhỏ hơn 16 px')
        self.assertEqual(kq['thap'], [], ten + ': chỗ bấm thấp hơn 44 px')
        for x in CAM + ('bot', 'Bot', 'sếp', 'Hồ sơ', 'hồ sơ'):
            self.assertNotIn(x, kq['chu'], ten)

    def mo(self):
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1')")
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        td.tinh(BOC)
        td.tinh(GIA)
        return td.tinh

    def test_ba_phan_moi_phan_nhieu_nhat_mot_nut_chinh(self):
        T = self.mo()
        VAO = "document.querySelector('#bv-them-bang a[href=\"#/man/tro-ly-zalo\"]')"
        THEM = "document.getElementById('bv-them').click()"
        # bàn chưa được công ty cho phép: nút Thêm không có mục này
        T(THEM)
        self.assertFalse(T('!!' + VAO))
        T(THEM)
        self.dat(zalo())
        T(THEM)
        self.assertEqual(json.loads(T("JSON.stringify([%s.firstChild.textContent,%s.querySelector('.bv-dem').textContent])" % (VAO, VAO))), ['Trợ lý Zalo', '2'])
        T(VAO + '.click()')
        self.cho("document.querySelector('#tlz-canh li')")
        self.assertEqual(T("document.getElementById('hm-man-t').textContent"), 'Trợ lý Zalo')
        kq = json.loads(T("""JSON.stringify({the:[].map.call(document.querySelectorAll('#tlz-the a'),function(a){return a.firstChild.textContent+(a.getAttribute('aria-current')?'*':'')}),
          dem:document.querySelector('#tlz-the .bv-dem').textContent,mau:document.querySelector('#tlz-the .tp-tt').textContent,tt:document.querySelector('#tlz-tt .bv-t').textContent,
          tieu:document.getElementById('tlz-canh-t').textContent,canh:[].map.call(document.querySelectorAll('#tlz-canh li>span'),function(e){return e.textContent}),
          cham:[].map.call(document.querySelectorAll('#tlz-canh .dna-cham'),function(e){return e.className}),b:document.querySelectorAll('#tlz-canh b').length})"""))
        self.assertEqual(kq['the'], ['Tình trạng*', 'Hỏi về các nhóm', 'Kích hoạt xã'])
        self.assertEqual((kq['dem'], kq['mau'], kq['tt'], kq['tieu']), ('2', 'Dữ liệu mẫu', 'Đang nghe tin nhắn', 'Cần để ý (2)'), kq)
        self.assertEqual(kq['canh'], [CANH[0]['text'], CANH[1]['text'] + CANH[1]['goi_y']])
        self.assertEqual((kq['cham'], kq['b']), (['dna-cham cho', 'dna-cham loi'], 0), kq)
        self.assertEqual(json.loads(T(CHINH)), [])                                # phần tình trạng chỉ để xem
        self.do('tình trạng')

        T("location.hash='#/man/tro-ly-zalo/hoi'")
        self.cho("document.getElementById('tlz-q')")
        self.assertEqual(json.loads(T(CHINH)), ['Hỏi'])
        self.assertEqual(T("document.querySelectorAll('#tlz-hoi-f [data-lam=mau]').length"), 3)
        self.do('hỏi về các nhóm')

        T("location.hash='#/man/tro-ly-zalo/kich-hoat'")
        self.cho("document.querySelector('#tlz-nhom option')")
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#tlz-nhom option'),function(o){return o.value+':'+o.textContent}))")),
                         ['n2:Nhóm mẫu <b>2', 'n3:Nhóm mẫu 3'])                   # chỉ nhóm chưa kích hoạt
        self.assertEqual(json.loads(T(CHINH)), ['Kích hoạt'])
        self.assertEqual(T("document.getElementById('tlz-da').textContent"), 'Đã kích hoạt 1 nhóm.')
        self.do('kích hoạt xã')
        # không còn nhóm nào chờ: ô nhập ẩn đi, có một dòng nói vì sao
        self.dat(zalo(nhom=[NHOM[0]], canh=[]))
        self.cho("document.querySelector('#tlz-kh-rong .tp-rong')")
        self.assertTrue(T("document.getElementById('tlz-kh-f').hidden"))
        self.assertEqual(json.loads(T(CHINH)), [])
        self.assertIn('Không có nhóm nào chờ kích hoạt.', T("document.getElementById('tlz-kh-rong').textContent"))
        self.do('không có nhóm chờ')

        T("location.hash='#/man/tro-ly-zalo'")
        self.cho("document.querySelector('#tlz-canh li')")
        self.assertEqual(T("document.getElementById('tlz-canh').textContent"), 'Không có gì cần để ý.')
        self.assertFalse(T("!!document.querySelector('#tlz-the .bv-dem')"))
        # mất đăng nhập: thẻ nói từ lúc nào, bao lâu, cần làm gì; đang mở màn này thì không có dòng báo ở đáy trang
        T("HM.bao('')")
        self.dat(zalo(tt='mat', tu=time.time() - 1745, lam='Cần quét mã QR bằng Zalo trên điện thoại của trợ lý.', canh=[]))
        self.cho("document.querySelector('#tlz-tt .bv-t').textContent.indexOf('Mất đăng nhập từ ')===0")
        chu = T("document.getElementById('tlz-tt').innerText")
        self.assertRegex(chu, r'Mất đăng nhập từ \d\d:\d\d( ngày [\d/]+)?, đã 29 phút')
        self.assertIn('Trợ lý chưa nhận được tin. Cần quét mã QR bằng Zalo trên điện thoại của trợ lý.', chu)
        self.assertEqual(T("document.querySelector('#tlz-the .bv-dem').textContent"), '1')
        self.assertEqual(T(BAO), '')
        self.do('mất đăng nhập')
        # ở trang chính: trợ lý nghe lại rồi tắt thì có một dòng báo, nói chỗ xem
        T("location.hash='#/'")
        self.dat(zalo())
        self.dat(zalo(tt='tat', tu=time.time() - 300, lam='Cần chạy lại trợ lý trên máy của công ty.'))
        self.assertEqual(T(BAO), 'Trợ lý Zalo đang tắt. Bấm Thêm, chọn Trợ lý Zalo để xem.')
        self.assertTrue(T("document.getElementById('bv-bao').classList.contains('loi')"))
        # bàn thôi được phép: ai mở thẳng địa chỉ thì thấy một dòng, không có nút nào
        self.dat({'tro_ly_zalo': {'duoc': False}})
        T("location.hash='#/man/tro-ly-zalo/kich-hoat'")
        self.cho("document.getElementById('tlz-mat')&&!document.getElementById('tlz-mat').hidden")
        self.assertTrue(T("document.getElementById('tlz-than').hidden"))
        self.assertEqual(json.loads(T(CHINH)), [])
        self.assertEqual(self.td.loi, [], self.td.loi)

    def test_vua_mo_trang_ma_tro_ly_dang_tat(self):
        """Lần báo trạng thái đầu tiên đã nói trợ lý tắt: ở trang chính có dòng báo; mở thẳng màn Trợ lý Zalo thì không, vì thẻ trên màn đã nói rõ.
        Lần báo đầu về trước khi vỏ mở màn, nên bài chèn trạng thái từ lúc trang bắt đầu tải."""
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1')")
        td.gui('Page.addScriptToEvaluateOnNewDocument', source=BOC + ';window.__them=' + json.dumps(
            zalo(tt='tat', tu=time.time() - 300, lam='Cần chạy lại trợ lý trên máy của công ty.'), ensure_ascii=False))
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        self.assertEqual(td.tinh(BAO), 'Trợ lý Zalo đang tắt. Bấm Thêm, chọn Trợ lý Zalo để xem.')
        self.assertIn('Trợ lý Zalo: 3', td.tinh("document.getElementById('bv-them').title"))      # số trên nút Thêm: hai điều cần để ý, thêm một vì trợ lý không nghe
        td.tinh("location.hash='#/man/tro-ly-zalo'")
        td.tai_lai()
        self.cho("document.querySelector('#tlz-tt .bv-t')")
        self.assertRegex(td.tinh("document.getElementById('tlz-tt').innerText"), r'Đang tắt từ \d\d:\d\d( ngày [\d/]+)?, đã 5 phút')
        self.assertEqual(td.tinh(BAO), '')
        self.assertEqual(td.loi, [], td.loi)

    def test_hoi_mot_cau_va_kich_hoat_mot_nhom(self):
        T = self.mo()
        self.dat(zalo())
        T("location.hash='#/man/tro-ly-zalo/hoi'")
        self.cho("document.getElementById('tlz-q')")
        # bấm một câu mẫu là hỏi luôn; đang chờ thì bấm câu khác không gửi thêm
        T("window.__cho=400;var m=document.querySelectorAll('#tlz-hoi-f [data-lam=mau]');m[0].click();m[1].click()")
        self.assertTrue(T("document.querySelector('#tlz-hoi-f [type=submit]').disabled"))
        self.cho("document.querySelectorAll('#tlz-tra li').length===1")
        self.assertEqual(json.loads(T(GUI)), [{'lenh': 'hoi', 'q': 'Hôm nay các nhóm báo bao nhiêu kg?'}])
        self.assertEqual(json.loads(T("JSON.stringify([document.querySelector('#tlz-tra li b').textContent,document.querySelector('#tlz-tra li p').innerText,"
                                      "document.querySelector('#tlz-tra li small').textContent,document.getElementById('tlz-q').value])")),
                         ['Hôm nay các nhóm báo bao nhiêu kg?', 'Hôm nay 2 nhóm đã báo.\nTổng 327 kg.', 'Nguồn: tin các nhóm', ''])
        self.do('câu trả lời')
        # câu tự gõ; công ty báo chưa làm được thì hiện đúng lời đó, câu đang gõ còn nguyên
        T("window.__cho=0;window.__tra={loi:'Trợ lý đang bận. Hỏi lại sau một phút.'};document.getElementById('tlz-q').value='Nhóm nào chưa báo?';"
          "document.querySelector('#tlz-hoi-f [type=submit]').click()")
        self.cho(BAO + "==='Trợ lý đang bận. Hỏi lại sau một phút.'")
        self.assertEqual(json.loads(T(GUI))[1], {'lenh': 'hoi', 'q': 'Nhóm nào chưa báo?'})
        self.assertEqual(T("document.getElementById('tlz-q').value"), 'Nhóm nào chưa báo?')
        self.assertEqual(T("document.querySelectorAll('#tlz-tra li').length"), 1)
        # hỏi lại câu đó; trả lời về lúc người dùng đã gõ câu khác: chữ đang gõ còn nguyên
        T("window.__cho=300;document.querySelector('#tlz-hoi-f [type=submit]').click();document.getElementById('tlz-q').value='Câu đang gõ dở'")
        self.cho("document.querySelectorAll('#tlz-tra li').length===2")
        self.assertEqual(json.loads(T(GUI))[2], {'lenh': 'hoi', 'q': 'Nhóm nào chưa báo?'})
        self.assertEqual(T("document.getElementById('tlz-q').value"), 'Câu đang gõ dở')
        T("window.__cho=0")

        T("location.hash='#/man/tro-ly-zalo/kich-hoat'")
        self.cho("document.querySelector('#tlz-nhom option')")
        LOI = "document.getElementById('tlz-kh-loi').textContent"
        NUT = "document.querySelector('#tlz-kh-f [type=submit]').click()"
        GO = "(function(c){var o=document.getElementById('tlz-xa');o.value=c;o.dispatchEvent(new Event('input',{bubbles:true}))})"
        HOP = "document.querySelector('dialog.bv-hop[open]')"
        T(NUT)
        self.assertEqual(T(LOI), 'Gõ tên xã, phường của nhóm này.')
        self.cho(GO + "('phu')||!document.getElementById('tlz-goi').hidden")         # gõ không dấu: gợi ý hiện khi danh sách tên xã đã tải
        goi = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#tlz-goi button'),function(b){return b.textContent}))"))
        self.assertTrue(1 < len(goi) <= 8, goi)
        self.assertIn('Xã An Phú', goi)
        T(NUT)
        self.assertRegex(T(LOI), r'^Có \d+ xã, phường khớp\. Chọn một nơi, hay gõ thêm chữ\.$')
        T(GO + "('khong co xa nay')")
        T(NUT)
        self.assertEqual(T(LOI), 'Không thấy xã, phường nào tên như vậy. Gõ lại tên.')
        # bấm một gợi ý: điền đúng tên, hỏi lại trước khi gửi; Thôi thì không gửi
        T(GO + "('phu')")
        T("[].find.call(document.querySelectorAll('#tlz-goi button'),function(b){return b.textContent==='Xã An Phú'}).click()")
        self.assertEqual(json.loads(T("JSON.stringify([document.getElementById('tlz-xa').value,document.getElementById('tlz-goi').hidden,%s])" % LOI)), ['Xã An Phú', True, ''])
        T(NUT)
        self.cho(HOP)
        self.assertEqual(T("document.querySelector('dialog.bv-hop p').textContent"), 'Kích hoạt nhóm “Nhóm mẫu <b>2” cho Xã An Phú? Trợ lý sẽ trả lời trong nhóm này.')
        T("document.querySelector('dialog.bv-hop [value=khong]').click()")
        self.cho("!document.querySelector('dialog.bv-hop')")
        self.assertEqual(len(json.loads(T(GUI))), 3)
        # gõ không dấu đúng một tên: gửi tên đủ dấu; xong thì nhóm rời danh sách chờ
        T(GO + "('an phu')")
        T(NUT)
        self.cho(HOP)
        T("document.querySelector('dialog.bv-hop [value=co]').click()")
        self.cho("document.querySelectorAll('#tlz-nhom option').length===1")
        self.assertEqual(json.loads(T(GUI))[3], {'lenh': 'kich-hoat', 'nhom': 'n2', 'xa': 'Xã An Phú'})
        self.assertEqual(T(BAO), 'Đã kích hoạt nhóm “Nhóm mẫu <b>2” cho Xã An Phú.')
        self.assertEqual(json.loads(T("JSON.stringify([document.getElementById('tlz-xa').value,document.getElementById('tlz-da').textContent,document.getElementById('tlz-nhom').value])")),
                         ['', 'Đã kích hoạt 2 nhóm.', 'n3'])
        # hộp hỏi lại đang mở thì nhóm đó được kích hoạt ở nơi khác: lệnh vẫn mang đúng nhóm đã nêu trong câu hỏi; công ty từ chối thì hiện
        # đúng lời đó, tên đang gõ còn nguyên
        T(GO + "('xã tây phú')")
        T(NUT)
        self.cho(HOP)
        self.dat(zalo(nhom=[dict(n, xa=n['xa'] or 'Xã An Phú') for n in NHOM]))
        self.cho("!document.querySelector('#tlz-nhom option')")
        T("window.__tra={loi:'Nhóm này đã kích hoạt rồi.'}")
        T("document.querySelector('dialog.bv-hop [value=co]').click()")
        self.cho(BAO + "==='Nhóm này đã kích hoạt rồi.'")
        self.assertEqual(json.loads(T(GUI))[4], {'lenh': 'kich-hoat', 'nhom': 'n3', 'xa': 'Xã Tây Phú'})
        self.assertEqual(T("document.getElementById('tlz-xa').value"), 'Xã Tây Phú')
        self.assertEqual(self.td.loi, [], self.td.loi)

    def test_the_han_muc_api_va_so_trong_ngay(self):
        """Demo 2: phần Tình trạng có thêm thẻ Hạn mức API và các số của trợ lý. Thẻ chỉ vẽ số, giờ và tên việc đã biết; tiền xuống mức xấu hơn thì
        thẻ đổi màu, số trên chip tăng một, ở trang chính có một dòng báo."""
        T = self.mo()
        luc = time.time()
        hd = dict(HOAT, chay_lai=luc - 9000, vang=luc - 40 * 3600, vang_dai=720)
        canh = CANH + [{'muc': 'canh', 'text': 'Số 0100 000 678 nhắn 3 tin ngoài giờ.', 'goi_y': 'Tin có chuỗi ' + KHOA_GIA + '.'}]
        xem = lambda: json.loads(T(THE))      # noqa: E731
        GIO = r'\d\d:\d\d ngày \d\d/\d\d'
        self.dat(zalo(han_muc=han_muc(), hoat_dong=hd, canh=canh))
        T("location.hash='#/man/tro-ly-zalo'")
        self.cho("document.querySelector('#tlz-hm .m-tro-ly-zalo-du')")
        kq = xem()
        # tiền còn nhiều, hạn còn xa: thẻ xanh, chip hạn dùng màu xám, thanh đầy 14 phần 20, hai vạch mốc ở 3 và 10 USD
        self.assertEqual((kq['mau'], kq['so'], kq['du'], kq['an']), ('--mau:var(--dna-ok)', '14,00 USD', 'm-tro-ly-zalo-du ok', 'grid'), kq)
        self.assertEqual(kq['han'][0], 'tp-tt')
        self.assertRegex(kq['han'][1], '^Hết hạn ' + GIO + '$')
        self.assertEqual(kq['thanh'], ['m-tro-ly-zalo-thanh ok', '70%', '15%', '50%'])
        self.assertEqual(kq['cau'], [['bv-phu', 'Khoá chính chủ còn'], ['bv-phu', 'Báo khi còn dưới 10 USD. Dưới 3 USD thì trợ lý ngừng gọi AI.']])
        self.assertEqual(kq['dong'], [['Hôm nay đã dùng', '0,30 USD', ''], ['Trợ lý', '0,21 USD', 'con'], ['Đọc hợp đồng', '0,08 USD', 'con'], ['Khác', '0,01 USD', 'con'],
                                      ['Đủ dùng khoảng', '12 ngày', ''], ['Khoá thử còn', '487,60 USD', '']])
        self.assertRegex(kq['phai'], r'^cập nhật \d\d:\d\d')
        # thẻ Trợ lý Zalo: lần khởi động lại và lần mất đăng nhập gần nhất, rồi ba số trong ngày; lượt gọi AI có thanh 7 phần 30
        self.assertEqual([d[0] for d in kq['tl']], ['Khởi động lại gần nhất', 'Mất đăng nhập gần nhất', 'Trả lời không gọi AI', 'Trả lời có gọi AI', 'Bị báo “sai rồi”'])
        self.assertRegex(kq['tl'][0][1], r'^\d\d:\d\d( ngày \d\d/\d\d)?$')
        self.assertRegex(kq['tl'][1][1], '^' + GIO + ', trong 12 phút$')
        self.assertEqual([d[1:] for d in kq['tl'][2:]], [['42 câu', ''], ['7 trên 30 lượt', ''], ['2 câu', '']])
        self.assertEqual((kq['goi'], kq['nho']), (['23.3%'], ''))
        # khoá và số điện thoại: hai trường lạ và tên việc lạ không lên thẻ; chữ công ty soạn thì bị che
        for x in (KHOA_GIA, SDT_GIA, '0100 000 678', 'sk-'):
            self.assertNotIn(x, kq['chu'], x)
        self.assertIn('Số •••• ••• 678 nhắn 3 tin ngoài giờ.', kq['chu'])
        self.assertIn('Tin có chuỗi (khoá đã che).', kq['chu'])
        self.assertEqual(kq['dem'], '3')                                          # ba điều cần để ý; tiền ổn nên không cộng thêm
        self.assertEqual(json.loads(T(CHINH)), [])
        self.do('hạn mức API')

        # số dư hết hạn trong ba ngày: chip vàng có thời gian còn lại, thẻ vàng, số trên chip tăng một; không nêu số ngày đủ dùng nữa
        self.dat(zalo(han_muc=han_muc(het_han=luc + 36 * 3600 + 900), hoat_dong=hd, canh=canh))
        self.cho("document.querySelector('#tlz-hm .tp-tt.cho')")
        kq = xem()
        self.assertRegex(kq['han'][1], '^Hết hạn ' + GIO + ', còn 1 ngày 12 giờ$')
        self.assertEqual((kq['mau'], kq['du'], kq['dem']), ('--mau:var(--dna-cho)', 'm-tro-ly-zalo-du ok', '4'), kq)
        self.assertNotIn('Đủ dùng khoảng', [d[0] for d in kq['dong']])
        # công ty báo sắp hết: số dư, thanh và câu dưới thanh màu vàng
        self.dat(zalo(han_muc=han_muc(con_lai=8.4, muc='bao'), hoat_dong=hd))
        self.cho("document.querySelector('#tlz-hm .m-tro-ly-zalo-du.cho')")
        kq = xem()
        self.assertEqual((kq['mau'], kq['so'], kq['thanh'][:2]), ('--mau:var(--dna-cho)', '8,40 USD', ['m-tro-ly-zalo-thanh cho', '42%']), kq)
        self.assertEqual(kq['cau'][1], ['bv-canh', 'Còn dưới 10 USD. Dưới 3 USD thì trợ lý ngừng gọi AI.'])
        # dưới mức ngừng: màu đỏ, câu nói trợ lý đã ngừng gọi AI
        self.dat(zalo(han_muc=han_muc(con_lai=2.1, muc='ngung_het'), hoat_dong=hd))
        self.cho("document.querySelector('#tlz-hm .m-tro-ly-zalo-du.loi')")
        kq = xem()
        self.assertEqual((kq['mau'], kq['so'], kq['thanh'][:2]), ('--mau:var(--dna-loi)', '2,10 USD', ['m-tro-ly-zalo-thanh loi', '10.5%']), kq)
        self.assertEqual(kq['cau'][1], ['bv-loi', 'Còn dưới 3 USD nên trợ lý đã ngừng gọi AI. Có thêm tiền thì trợ lý tự gọi lại.'])
        self.assertNotIn('Đủ dùng khoảng', [d[0] for d in kq['dong']])            # trợ lý đã ngừng gọi AI: không nêu số ngày còn đủ dùng
        self.do('dưới mức ngừng')
        # số dư đã hết hạn: chip, số dư và thẻ đều đỏ dù tiền còn nhiều; thanh và câu về mức báo hết nghĩa nên không vẽ
        self.dat(zalo(han_muc=han_muc(het_han=luc - 60), hoat_dong=hd))
        self.cho("document.querySelector('#tlz-hm .tp-tt.loi')")
        kq = xem()
        self.assertRegex(kq['han'][1], r'^Đã hết hạn \d\d:\d\d( ngày \d\d/\d\d)?$')
        self.assertEqual((kq['mau'], kq['du'], kq['thanh'], kq['cau']), ('--mau:var(--dna-loi)', 'm-tro-ly-zalo-du loi', None, [['bv-phu', 'Khoá chính chủ còn']]), kq)
        # đã hết hạn và công ty cũng đã báo ngừng: vẫn có thanh và câu nói trợ lý đã ngừng gọi AI
        self.dat(zalo(han_muc=han_muc(het_han=luc - 60, con_lai=2.1, muc='ngung_het'), hoat_dong=hd))
        self.cho("document.querySelector('#tlz-hm .m-tro-ly-zalo-thanh.loi')")
        self.assertEqual(xem()['cau'][1][0], 'bv-loi')
        # đủ trần lượt gọi AI của ngày: dòng đó màu vàng, có một câu nói rõ; khoá thử dưới mức ngừng thì số của nó màu đỏ
        self.dat(zalo(han_muc=han_muc(khoa_thu={'con_lai': 2.0, 'muc': 'ngung_het'}), hoat_dong=dict(hd, goi_mo_hinh=30)))
        self.cho("document.querySelector('#tlz-tt small')")
        kq = xem()
        self.assertEqual((kq['tl'][3], kq['goi'], kq['nho']), (['Trả lời có gọi AI', '30 trên 30 lượt', 'cho'], ['100%'], 'Hôm nay đã đủ 30 lượt nên trợ lý không gọi AI thêm. Câu không cần gọi AI vẫn được trả lời.'), kq)
        self.assertEqual(kq['dong'][-1], ['Khoá thử còn', '2,00 USD', 'loi'])
        self.do('đủ trần lượt gọi')
        # công ty chưa có số liệu: thẻ nói rõ, không vẽ số; số của trợ lý thiếu thì ghi chưa có
        self.dat(zalo(han_muc={'mau': False, 'co': False}, hoat_dong={}))
        self.cho("!document.querySelector('#tlz-hm .m-tro-ly-zalo-du')")
        kq = xem()
        self.assertEqual((kq['so'], kq['thanh'], kq['cau']), ('', None, [['bv-phu', 'Chưa có số liệu về tiền API.']]), kq)
        self.assertEqual([d[1] for d in kq['tl']], ['chưa có'] * 5)
        self.assertEqual(kq['goi'], [])
        # công ty không gửi hai phần mới: thẻ Hạn mức API không chiếm chỗ, thẻ Trợ lý Zalo rộng hết hàng như bản trước
        hep = kq['rong']
        self.dat(zalo())
        self.cho("!document.querySelector('#tlz-tt .m-tro-ly-zalo-so')")
        kq = xem()
        self.assertEqual((kq['an'], kq['tl'], kq['dem']), ('none', [], '2'), kq)
        self.assertGreater(kq['rong'], hep * 1.8)

        # ở trang chính: tiền xuống mức báo thì có dòng báo màu vàng; xuống mức ngừng cùng lúc trợ lý tắt thì một dòng màu đỏ nói cả hai
        LOP = "document.getElementById('bv-bao').className"
        CUOI = ' Bấm Thêm, chọn Trợ lý Zalo để xem.'
        T("location.hash='#/'")
        T("HM.bao('')")
        self.dat(zalo(han_muc=han_muc(con_lai=8.4, muc='bao')))
        self.assertEqual(T(BAO), 'Tiền API của trợ lý Zalo còn dưới 10 USD.' + CUOI)
        self.assertRegex(T(LOP), r'\bcho\b')
        self.assertNotRegex(T(LOP), r'\bloi\b')
        self.assertIn('Trợ lý Zalo: 3', T("document.getElementById('bv-them').title"))      # hai điều cần để ý, thêm một vì tiền
        self.dat(zalo(tt='tat', tu=luc - 300, han_muc=han_muc(con_lai=2.1, muc='ngung_het')))
        self.assertEqual(T(BAO), 'Trợ lý Zalo đang tắt. Tiền API của trợ lý Zalo còn dưới 3 USD.' + CUOI)
        self.assertRegex(T(LOP), r'\bloi\b')
        # tiền ổn lại rồi số dư sắp hết hạn, rồi hết hạn: mỗi lần xấu hơn một dòng báo
        self.dat(zalo(han_muc=han_muc()))
        T("HM.bao('')")
        self.dat(zalo(han_muc=han_muc(het_han=luc + 36 * 3600)))
        self.assertRegex(T(BAO), '^Tiền API của trợ lý Zalo hết hạn lúc ' + GIO + r'\.' + CUOI + '$')
        self.assertNotRegex(T(LOP), r'\bloi\b')
        self.dat(zalo(han_muc=han_muc(het_han=luc - 60)))
        self.assertEqual(T(BAO), 'Tiền API của trợ lý Zalo đã hết hạn.' + CUOI)
        self.assertRegex(T(LOP), r'\bloi\b')
        self.assertEqual(self.td.loi, [], self.td.loi)


if __name__ == '__main__':
    unittest.main()
