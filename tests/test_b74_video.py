# -*- coding: utf-8 -*-
"""B74 (chủ 10/12 19:41): video hướng dẫn bỏ file vào Drive nằm sẵn trong Bàn Việc. Giữ: tệp video có thật, đủ nhỏ, được đóng vào BanViec.exe và
được phục vụ có tua (Range); mốc chương trên màn khớp phim nguồn; thẻ mời chỉ hiện một lần, có Xem sau và Bỏ qua, không là hộp thoại, không hiện
trên màn chặn; xem lại được từ thẻ Bỏ file vào Drive và từ bài hướng dẫn; người duyệt có thêm một đoạn."""
import urllib.request

from khung import *  # noqa: F401,F403
import test_giao_dien as gd
from test_ban_viec_moi import BOC

TEN = 'huong-dan-bo-file.mp4'
TEP = os.path.join(HERE, 'vendor', TEN)
NGUON = os.path.join(GOC, 'cong-cu', 'video-bo-file', 'src')
SEP = {'duyet': {'ds': [], 'so_lay': []}, 'sep_day': {'sep': True, 'ban': ['Binh', 'Nga'], 'nhan': [], 'kho': [], 'tra': {}, 'gui': []}}


def doc(*duong):
    with open(os.path.join(GOC, *duong), encoding='utf-8') as f:
        return f.read()


class KhoangTep(unittest.TestCase):
    def test_mot_khoang_hop_le(self):
        k = giao_dien.khoang_tep
        self.assertEqual((k('bytes=0-', 100), k('bytes=10-19', 100), k('bytes=-10', 100), k('bytes=50-999', 100)), ((0, 99), (10, 19), (90, 99), (50, 99)))

    def test_sai_dang_thi_gui_ca_tep(self):
        for dau in (None, '', 'bytes=-', 'bytes=100-', 'bytes=5-2', 'bytes=0-1,5-6', 'items=0-5', 'bytes=a-b', 'bytes=' + '9' * 40 + '-'):
            self.assertIsNone(giao_dien.khoang_tep(dau, 100), dau)
        self.assertIsNone(giao_dien.khoang_tep('bytes=0-', 0))


class TepVaGoi(unittest.TestCase):
    def test_tep_la_mp4_va_du_nho(self):
        with open(TEP, 'rb') as f:
            dau = f.read(12)
        self.assertEqual(dau[4:8], b'ftyp', 'không phải tệp MP4')
        self.assertLessEqual(os.path.getsize(TEP), 8 * 1024 * 1024, 'video quá 8 MB: giảm độ phân giải hay số khung rồi xuất lại (cong-cu/video-bo-file/README.md)')

    def test_dong_vao_exe_va_co_duong_phuc_vu(self):
        self.assertRegex(doc('tram', 'dong_goi.py'), r"'vendor', '%s'\) \+ os\.pathsep \+ 'web/vendor'" % re.escape(TEN))
        self.assertEqual(giao_dien.TEP['/' + TEN], ('vendor/' + TEN, 'video/mp4'))

    def test_moc_chuong_khop_phim_nguon(self):
        canh = json.loads(doc('cong-cu', 'video-bo-file', 'src', 'scenes.json'))['scenes']
        bat_dau, t = {}, 0
        for c in canh:
            bat_dau[c['id']] = t
            t += c['dur']
        js = doc('van-phong', 'src', 'ban-viec', 'man', 'video.js')
        moc = [int(x) for x in re.findall(r"\[(\d+),'", re.search(r'const CHUONG=(\[.*?\]);', js).group(1))]
        self.assertEqual(moc, [bat_dau[i] for i in ('mo', 'ngan', 'keo', 'sau', 'loi', 'sep')])
        het = int(re.search(r'HET=(\d+)', js).group(1))
        self.assertEqual(het, bat_dau['sep'])          # người không có quyền duyệt dừng đúng trước đoạn của người duyệt
        self.assertTrue(60 <= het <= 130, het)         # bản cho mọi người: chừng 2 phút
        self.assertLessEqual(t, 150)                   # cả phim không quá 150 giây
        self.assertTrue(20 <= t - het <= 30, t - het)  # đoạn thêm cho người duyệt: 20 tới 30 giây

    def test_tieng_bam_khop_giay_bam_cua_hinh(self):
        """Tiếng bấm trong score.js đặt theo giây: mỗi giây phải là một lần con trỏ bấm trong cảnh đó (mảng bam của W.tro), không thừa không thiếu."""
        bam = json.loads(re.sub(r'(\w+):', r'"\1":', re.search(r'const BAM = (\{.*?\});', doc('cong-cu', 'video-bo-file', 'src', 'score.js')).group(1)))
        hinh = {}
        for ten in os.listdir(NGUON):
            m = re.match(r'scene-(\w+)\.js$', ten)
            giay = [float(x) for g in re.findall(r'\]\], \[([\d., ]+)\]\);', doc('cong-cu', 'video-bo-file', 'src', ten)) for x in g.split(',')] if m else []
            if giay:
                hinh[m.group(1)] = sorted(giay)
        self.assertEqual(bam, hinh)

    def test_bai_huong_dan_co_loi_xem_video(self):
        self.assertIn('[Xem video hướng dẫn](#/man/xem-video)', doc('docs', 'huong-dan-ban-viec', '04-bo-file.md'))
        self.assertIn('[Xem video hướng dẫn](#/man/xem-video/sep)', doc('docs', 'huong-dan-ban-viec', '02-sep-gui.md'))
        trang = doc('van-phong', 'ban-viec.html')      # assertTrue chứ không assertIn: hỏng thì đừng in cả trang ra
        self.assertTrue('<a class="dna-nut m-chinh-video" href="#/man/xem-video">Xem video hướng dẫn</a>' in trang, 'thẻ Bỏ file vào Drive thiếu nút xem video')
        self.assertTrue('#/man/xem-video/sep' in trang, 'bài hướng dẫn của người duyệt thiếu lời dẫn tới video')


class PhucVu(unittest.TestCase):
    """Máy chủ nhỏ của Bàn Việc trả video có tua: thiếu Range trả 200 cả tệp, có Range trả 206 đúng khoảng."""

    def hoi(self, goc, range_=None):
        with urllib.request.urlopen(urllib.request.Request(goc + TEN, headers={'Range': range_} if range_ else {}), timeout=10) as r:
            return r.status, dict(r.headers), r.read()

    def test_200_va_206(self):
        goc = ban_viec_thu(self, trang=False)
        with open(TEP, 'rb') as f:
            that = f.read()
        ma, dau, b = self.hoi(goc)
        self.assertEqual((ma, dau['Content-Type'], dau['Accept-Ranges'], len(b)), (200, 'video/mp4', 'bytes', len(that)))
        ma, dau, b = self.hoi(goc, 'bytes=100-299')
        self.assertEqual((ma, dau['Content-Range'], b), (206, 'bytes 100-299/%d' % len(that), that[100:300]))
        ma, dau, b = self.hoi(goc, 'bytes=-50')
        self.assertEqual((ma, b), (206, that[-50:]))


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class TrenTrang(unittest.TestCase):
    THE = "document.querySelector('.bv-video-moi')"
    NHO = "localStorage.getItem('bv-video-bo-file')"

    def cho(self, js, han=8):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def mo(self, url, nho=None):
        """Mở lại trang như một lần mở Bàn Việc mới; chờ trang chính và trạng thái đầu tiên."""
        if nho is not None:
            self.td.tinh("localStorage.setItem('bv-hd','1');" + ("localStorage.removeItem('bv-video-bo-file')" if nho == '' else "localStorage.setItem('bv-video-bo-file','%s')" % nho))
        self.td.tinh("location.hash='#/'")
        self.td.tai_lai()
        self.cho("window.HM&&HM.api&&HM.api.trang()&&document.querySelector('#bd-sao .bd-nut')")

    def bam(self, gt):
        self.td.tinh(self.THE + ".querySelector('[value=%s]').click()" % gt)

    def trinh_duyet(self, url):
        web = os.path.join(os.environ['TRAM_WEB'], 'vendor', TEN)      # thư mục trang thử chỉ chép vài tệp vendor: thêm video để màn phát được
        if not os.path.exists(web):
            shutil.copyfile(TEP, web)
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        return td

    def test_moi_mot_lan_xem_sau_bo_qua_xem_lai(self):
        url = ban_viec_thu(self, 'du-man')
        td = self.trinh_duyet(url)
        # người mới, chưa qua ba bước lần đầu: hộp ba bước hiện, thẻ video chưa chen vào
        self.cho("document.querySelector('dialog.bv-hd[open]')")
        time.sleep(0.3)
        self.assertFalse(td.tinh('!!' + self.THE))
        # lần mở đầu sau khi lên bản này: thẻ hiện, có đủ ba nút, không phải hộp thoại, không tính là đang bận
        self.mo(url, '')
        self.cho(self.THE)
        o = json.loads(td.tinh("JSON.stringify({nut:[].map.call(%s.querySelectorAll('button'),function(b){return b.textContent}),hop:!!document.querySelector('dialog[open]'),"
                               "ban:HM.dangBan(),chinh:!!document.querySelector('#bd-sao .bd-nut'),the:%s.tagName})" % (self.THE, self.THE)))
        self.assertEqual(o, {'nut': ['Bỏ qua', 'Xem sau', 'Xem ngay'], 'hop': False, 'ban': False, 'chinh': True, 'the': 'SECTION'})
        # Xem sau: thẻ đóng, lần mở sau mời lại; quá ba lần thì thôi
        self.bam('sau')
        self.assertEqual((td.tinh('!!' + self.THE), td.tinh(self.NHO)), (False, '1'))
        self.mo(url)
        self.cho(self.THE)
        self.mo(url, '2')
        self.cho(self.THE)
        self.bam('sau')
        self.assertEqual(td.tinh(self.NHO), 'xong')
        # Bỏ qua: không mời nữa
        self.mo(url, '')
        self.cho(self.THE)
        self.bam('bo')
        self.assertEqual((td.tinh('!!' + self.THE), td.tinh(self.NHO), td.tinh('location.hash')), (False, 'xong', '#/'))      # vẫn ở trang chính
        self.mo(url)
        time.sleep(0.3)
        self.assertFalse(td.tinh('!!' + self.THE))
        # sang màn khác khi thẻ còn đó: thẻ rút như Xem sau, không đè lên màn kia
        self.mo(url, '')
        self.cho(self.THE)
        td.tinh("location.hash='#/man/viec'")
        self.cho('!' + self.THE)
        self.assertEqual(td.tinh(self.NHO), '1')
        # Xem ngay: mở màn video; người thường có năm đoạn, không có đoạn của người duyệt
        self.mo(url, '')
        self.cho(self.THE)
        self.bam('xem')
        self.cho("document.querySelector('.m-video video')")
        o = json.loads(td.tinh("JSON.stringify({hash:location.hash,src:document.querySelector('.m-video video').getAttribute('src'),tieng:document.querySelector('.m-video video').muted,"
                               "nut:document.querySelector('.m-video video').controls,moc:[].map.call(document.querySelectorAll('.m-video-ch button'),function(b){return +b.dataset.t})})"))
        self.assertEqual(o, {'hash': '#/man/xem-video', 'src': '/' + TEN, 'tieng': True, 'nut': True, 'moc': [0, 16, 51, 85, 99]})
        # tiếng: mở ra luôn tắt tiếng, có nút Bật tiếng; bấm thì có tiếng và máy nhớ, lần mở sau khỏi bấm lại; tắt đi thì nhớ là tắt
        V, NUT = "document.querySelector('.m-video video')", "document.querySelector('[data-lam=v-tieng]')"
        tieng = lambda: json.loads(td.tinh("JSON.stringify([%s.muted,%s.textContent,localStorage.getItem('bv-video-tieng')])" % (V, NUT)))
        self.assertEqual(tieng(), [True, 'Bật tiếng', None])
        # bấm bằng chuột thật: trình duyệt chỉ cho phát có tiếng khi người dùng đã bấm vào trang
        x, y = json.loads(td.tinh("(function(){var b=%s;b.scrollIntoView({block:'center'});var r=b.getBoundingClientRect();return JSON.stringify([r.left+r.width/2,r.top+r.height/2])})()" % NUT))
        for kieu in ('mousePressed', 'mouseReleased'):
            td.gui('Input.dispatchMouseEvent', type=kieu, x=x, y=y, button='left', clickCount=1)
        self.cho(NUT + ".textContent==='Tắt tiếng'")
        self.assertEqual(tieng(), [False, 'Tắt tiếng', '1'])
        td.tinh("location.hash='#/'")
        self.cho("!document.querySelector('.m-video')")
        td.tinh("location.hash='#/man/xem-video'")
        self.cho(NUT + "&&" + NUT + ".textContent==='Tắt tiếng'")
        self.assertFalse(td.tinh(V + '.muted'))
        td.tinh(NUT + '.click()')
        self.cho(NUT + ".textContent==='Bật tiếng'")
        self.assertEqual(tieng(), [True, 'Bật tiếng', '0'])
        self.assertEqual((td.tinh('!!' + self.THE), td.tinh(self.NHO)), (False, 'xong'))
        # xem lại bất cứ lúc nào: nút trên thẻ Bỏ file vào Drive
        td.tinh("location.hash='#/'")
        self.cho("document.querySelector('.m-chinh-video')&&!document.querySelector('.m-video')")
        self.assertEqual(td.tinh("document.querySelector('.m-chinh-video').textContent"), 'Xem video hướng dẫn')
        td.tinh("document.querySelector('.m-chinh-video').click()")
        self.cho("document.querySelector('.m-video video')")
        # người duyệt (có khung Sau khi bỏ file): thêm đoạn thứ sáu
        td.tinh("location.hash='#/'")
        self.cho("!document.querySelector('.m-video')")
        td.tinh(BOC)
        td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps(SEP))
        self.cho("HM.api.ban().sep_day&&HM.api.ban().sep_day.sep")
        td.tinh("location.hash='#/man/xem-video/sep'")
        self.cho("document.querySelectorAll('.m-video-ch button').length===6")
        self.assertEqual(td.tinh("document.querySelector('.m-video-ch li:last-child button').textContent"), 'Dành cho người duyệt')
        self.assertEqual(td.loi, [], td.loi)

    def test_khong_hien_tren_man_chan(self):
        url = ban_viec_thu(self, 'du-man', dang_nhap=False)      # bàn chưa đăng nhập: màn khoá đứng chặn
        td = self.trinh_duyet(url)
        td.tinh("localStorage.setItem('bv-hd','1');localStorage.removeItem('bv-video-bo-file')")
        td.tai_lai()
        self.cho("window.HM&&HM.api&&HM.api.trang()&&HM.dh.hien()&&HM.dh.hien()!=='chinh'")
        time.sleep(0.4)
        self.assertEqual((td.tinh('!!' + self.THE), td.tinh(self.NHO)), (False, None))
        # màn video vẫn mở được từ bài hướng dẫn khi đang kẹt ở màn chặn
        td.tinh("location.hash='#/man/xem-video'")
        self.cho("document.querySelector('.m-video video')")
