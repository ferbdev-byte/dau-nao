# -*- coding: utf-8 -*-
"""B265b (bản demo, chưa có phía máy chủ): màn Trợ lý Zalo của Bàn Việc cho người điều hành (van-phong/src/ban-viec/man/tro-ly-zalo.js).

TroLyZaloMa không cần trình duyệt: màn nằm ở nút Thêm và chỉ bàn được công ty cho phép mới thấy, cổng nằm trong danh sách, màn chỉ gửi hai
lệnh (hỏi, kích hoạt; không gửi tin vào nhóm, không duyệt tiền), chữ gọi là trợ lý, kiểu chữ nằm dưới .m-tro-ly-zalo, tên xã khớp cả khi gõ
không dấu.
TroLyZaloTrinhDuyet mở trang thật trên bàn mẫu tạm của khung.ban_viec_thu. Bàn mẫu chưa kể phần này nên bài chèn tram.tro_ly_zalo ngay trong
trình duyệt và giả cổng /api/tro-ly-zalo: ba phần mỗi phần nhiều nhất một nút chính, chữ từ 16 px, chỗ bấm từ 44 px, hỏi một câu, kích hoạt
một nhóm có hỏi lại, dòng báo khi trợ lý mất đăng nhập hay tắt. Bài không gọi Zalo. Không có trình duyệt thì bỏ qua phần sau."""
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
        luat = re.findall(r'([^{}]+)\{', c)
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


if __name__ == '__main__':
    unittest.main()
