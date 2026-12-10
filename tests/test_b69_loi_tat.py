# -*- coding: utf-8 -*-
"""B69 (chủ 10/12 14:28-14:33): máy có Drive mà thư mục bàn chưa có lối tắt trong Drive của tôi. Chẩn đoán thật máy Admin bản 115: Drive cài,
chạy, đúng tài khoản; G:\\ nhãn Google Drive là 'loi-doc'; bước 'cho-loi-tat'. Thêm lối tắt chỉ tài khoản của người dùng làm được, nên:
mục 2, thẻ một lần bấm (mot_buoc, mở thẳng trang thư mục kèm authuser); mục 4, gốc Drive lỗi đọc thì thử lại có giãn cách, ghi lý do lỗi cụ thể,
không kết luận "chưa thấy" khi còn gốc lỗi đọc. Máy giả, không đụng Drive thật."""
from unittest import mock

from khung import *  # noqa: F401,F403
import lo_drive
import test_lo_drive as tld
import test_giao_dien as gd
from test_b68_may_sep_drive import MayB68
from test_ban_viec_moi import BOC, DRIVE_MOT, TL_CHUA

MA = tld.MA
TK = tld.TK
GMAIL = 'bls.cuong@gmail.com'


class UrlBan(unittest.TestCase):
    def test_kem_authuser_la_gmail_dang_ky(self):
        self.assertEqual(lo_drive.url_ban(MA, GMAIL), lo_drive.URL_BAN + MA + '?authuser=bls.cuong@gmail.com')
        self.assertEqual(lo_drive.url_ban(MA, ''), lo_drive.URL_BAN + MA)
        self.assertEqual(lo_drive.url_ban(MA, 'a+b@gmail.com'), lo_drive.URL_BAN + MA + '?authuser=a%2Bb@gmail.com')


class _NenB69(tld._NenLoDrive):
    def setUp(self):
        super().setUp()
        j = {'v': 1, 'ten': 'Cuong', 'giao_dien': 'moi', 'luc': 1, 'thu_muc_drive': {'ma': MA, 'ten': 'Cuong'},
             'tai_khoan_google': {'ho_ten': 'Cuong', 'gmail': GMAIL}}
        viet(os.path.join(self.nha, '_hop-thu', 'ban-nay.json'), json.dumps(j, ensure_ascii=False))
        self.may = MayB68(self.dt)
        self.may.dong_ho = self.dong
        self.may.cai, self.may.chay, self.may.goc = 'C:/x/GoogleDriveFS.exe', True, [self.o]
        self.ld = self.tao()
        self.ld.tai_khoan_drive = lambda: (True, '')

    def chan_doan(self):
        with open(os.path.join(self.nha, '_hop-thu', lo_drive.TEP_CHAN_DOAN), encoding='utf-8') as f:
            return json.load(f)


class MotBuoc(_NenB69):
    def test_the_tu_hien_khi_cho_loi_tat_va_bat_xong_khi_thay(self):
        self.ld.kiem()
        t = self.tt()
        self.assertEqual(t['buoc'], 'cho-loi-tat')
        m = t['mot_buoc']
        self.assertEqual((m['cau'], m['nut'], m['gmail'], m['doc']), (lo_drive.CAU['mot-buoc'], lo_drive.NUT_MOT, GMAIL, ''))
        self.assertIn('Trang thư mục Cuong mở ra', m['phu'])
        self.ban_theo_ten()
        self.ld.kiem()
        t = self.tt()
        self.assertEqual((t['buoc'], t['mot_buoc']), ('san-sang', None))

    def test_khong_hien_khi_sai_tai_khoan(self):
        self.ld.tai_khoan_drive = lambda: (None, 'sai')
        self.ld.kiem()
        self.assertIsNone(self.tt()['mot_buoc'])

    def test_nut_mo_thang_trang_thu_muc_dung_gmail_va_kiem_3_giay(self):
        self.ld.kiem()
        self.assertEqual(self.ld.lenh('mo-trang-ban', TK), {'ok': True})
        self.assertIn(('mo_web', lo_drive.URL_BAN + MA + '?authuser=' + GMAIL), self.may.goi)
        self.assertLessEqual(self.ld._kiem_toi, self.dong.gio() + lo_drive.NHIP_TRANG)
        self.dong.t += lo_drive.NHANH * 3      # trang đã chờ lâu: bấm nút thì kiểm lại 3 giây một lần như đợt chờ mới
        self.ld.lenh('mo-trang-ban', TK)
        self.ld._kiem_toi = float('inf')
        self.ld.cho_trang()
        self.assertEqual(self.ld._kiem_toi, self.dong.gio() + lo_drive.NHIP_TRANG)

    def test_guong_cung_mot_nut(self):
        self.ld.thay_cuoi = {'ban': False, 'cai': True, 'chay': True, 'goc': True, 'che_do': 'guong'}
        self.assertEqual(self.ld.ly_do('Cuong')[1], lo_drive.NUT_BAN)
        self.assertNotIn('không cần làm gì', lo_drive.CAU['ld-guong'])


class ChuaChiaSe(_NenB69):
    """B69 phần 3: máy chủ báo thư mục bàn chưa chia sẻ cho Gmail của bàn (thu_muc_drive.chia_se false): không bảo thêm lối tắt."""
    def chia_se(self, co):
        p = os.path.join(self.nha, '_hop-thu', 'ban-nay.json')
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
        j['thu_muc_drive']['chia_se'] = co
        viet(p, json.dumps(j, ensure_ascii=False))

    def test_chua_chia_se_khong_the_khong_loi_tat(self):
        self.chia_se(False)
        self.ld.kiem()
        t = self.tt()
        self.assertEqual(t['buoc'], 'cho-loi-tat')
        self.assertIsNone(t['mot_buoc'])
        self.assertEqual((t['dong'][1]['cau'], t['nut']), (lo_drive.CAU['chua-chia-se'], None))
        self.assertEqual(t['ly_do'], lo_drive.CAU['ld-chua-chia-se'] % 'Cuong')
        self.assertNotIn('lối tắt', json.dumps([t['dong'], t['ly_do']], ensure_ascii=False))
        self.assertIn('không cần làm gì', t['ly_do'])

    def test_da_chia_se_van_hien_the(self):
        self.chia_se(True)
        self.ld.kiem()
        self.assertEqual(self.tt()['mot_buoc']['nut'], lo_drive.NUT_MOT)

    def test_san_sang_khong_doi(self):
        self.chia_se(False)                  # báo cũ của máy chủ mà máy đã thấy thư mục: không chặn
        self.ban_theo_ten()
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'san-sang')


class LoiDoc(_NenB69):
    """Mục 4: đường theo mã (.shortcut-targets-by-id) trên ổ Drive nêu lỗi đọc (máy Admin: G:\\ 'loi-doc')."""

    def setUp(self):
        super().setUp()
        that = lo_drive._loai

        def loai(p):
            if lo_drive.LOI_TAT_ID in p:
                raise PermissionError(13, 'Access is denied')
            return that(p)
        p = mock.patch.object(lo_drive, '_loai', loai)
        p.start()
        self.addCleanup(p.stop)

    def test_loi_o_duong_theo_ma_khong_che_duong_theo_ten(self):
        self.ban_theo_ten()
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'san-sang')

    def test_thu_lai_gian_cach_ghi_ly_do_khong_ket_luan_chua_thay(self):
        ngu = []
        that = self.dong.ngu
        self.ld.ngu = lambda s: (ngu.append(s), that(s))
        self.ld.kiem()
        self.assertEqual(ngu[:2], list(lo_drive.THU_LAI_DOC))
        g = [x for x in self.chan_doan()['goc_thu'] if x['goc'] == self.o][0]
        self.assertEqual((g['kq'], g['loi'], g['lan']), ('loi-doc', 'PermissionError/13@theo-ma', 3))
        t = self.tt()
        self.assertEqual(t['buoc'], 'cho-loi-tat')
        self.assertIsNone(t['mot_buoc'])               # B69-2: chưa đọc được gốc thì không bảo thêm lối tắt như chắc chắn
        self.assertEqual(t['dong'][1]['cau'], lo_drive.CAU['mot-buoc-doc'])
        self.assertEqual((t['ly_do'], t['ly_nut']), (lo_drive.CAU['ld-loi-doc'], None))
        self.assertIn('chưa đọc được', t['thay'])
        self.dong.t += lo_drive.CHO * 3                  # quá 10 phút: còn gốc lỗi đọc thì vẫn chưa kết luận chưa thấy
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'cho-loi-tat')

    def test_mo_ta_loi_khong_co_duong_dan(self):
        e = PermissionError(5, 'Access is denied', r'G:\.shortcut-targets-by-id\x')
        e.buoc = 'theo-ma'
        self.assertEqual(lo_drive.mo_ta_loi(e), 'PermissionError/5@theo-ma')


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class TheTrinhDuyet(unittest.TestCase):
    """Thẻ tự hiện giữa màn hình (không phải tìm), một nút chính, ba khung hình có chữ Việt và Anh; Drive xong thì báo Xong rồi tự đóng."""

    def cho(self, js, han=8):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def dat(self, them):
        self.td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps(them, ensure_ascii=False))

    def test_the_hien_roi_bao_xong(self):
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1')")
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao')")
        td.tinh(BOC)
        self.dat({'lo_drive': DRIVE_MOT, 'claude': TL_CHUA})
        self.cho("document.querySelector('#cd-mot .hm-nut-chinh')")
        o = json.loads(td.tinh("(function(){var c=document.getElementById('cd-mot'),r=c.getBoundingClientRect(),b=c.querySelector('.hm-nut-chinh'),W=document.documentElement.clientWidth,H=document.documentElement.clientHeight;"
                               "return JSON.stringify({giua:Math.abs(r.left+r.width/2-W/2)<2&&Math.abs(r.top+r.height/2-H/2)<2,"
                               "nut:b.textContent,lenh:b.dataset.lenh,so:c.querySelectorAll('.hm-nut-chinh').length,focus:document.activeElement===b,"
                               "chu:c.querySelector('svg').textContent,hop:[r.left,r.top,r.width,r.height,W,H]})})()"))
        self.assertTrue(o['giua'], o['hop'])
        self.assertEqual((o['nut'], o['lenh'], o['so'], o['focus']), ('Mở trang, bấm Thêm lối tắt', 'mo-trang-ban', 1, True))
        for chu in ('Thêm lối tắt', 'Add shortcut', 'Drive của tôi', 'My Drive', 'Organize'):
            self.assertIn(chu, o['chu'])
        xong = dict(DRIVE_MOT, tt='san-sang', buoc='san-sang', mot_buoc=None)
        self.dat({'lo_drive': xong, 'claude': TL_CHUA})
        self.cho("document.querySelector('#cd-mot.xong')")
        self.assertIn('Xong', td.tinh("document.getElementById('cd-mot').textContent"))
        self.cho("!document.getElementById('cd-mot')", han=6)
        self.assertEqual(td.loi, [], td.loi)


def loi_1314():
    """OSError như máy sếp bản 116 (ERROR_PRIVILEGE_NOT_HELD); trên Linux (CI) gắn winerror bằng tay."""
    e = OSError(None, 'A required privilege is not held by the client', None, 1314)
    if getattr(e, 'winerror', None) != 1314:
        e.winerror = 1314
    return e


class Loi1314(_NenB69):
    """B69-2: chẩn đoán máy sếp 15:20: goc_thu G:\ = loi-doc, 'OSError/1314@theo-ma', lan 3. os.stat (CreateFileW) trên ổ Drive bị từ chối
    vì thiếu quyền; liệt kê thư mục cha (FindFirstFileW) không mở mục nên đọc được. Giả lỗi 1314 ở từng lời gọi."""

    def gia(self, stat_khi, scandir_khi=lambda p: False):
        that_stat, that_sd = os.stat, os.scandir

        def st(p, *a, **k):
            if threading.current_thread() is not threading.main_thread() and stat_khi(os.fspath(p)):
                raise loi_1314()
            return that_stat(p, *a, **k)

        def sd(p='.'):
            if threading.current_thread() is not threading.main_thread() and scandir_khi(os.fspath(p)):
                raise loi_1314()
            return that_sd(p)
        for x in (mock.patch('os.stat', st), mock.patch('os.scandir', sd)):
            x.start()
            self.addCleanup(x.stop)

    def an(self):
        return os.path.join(self.o, lo_drive.LOI_TAT_ID)

    def test_stat_bi_tu_choi_doc_qua_liet_ke_thay_thu_muc(self):
        lam = self.ban_theo_ma(ngan=('1_DangLam', '2_ChoDuyet', '3_DaXong'), goc_muc='lnk')
        self.gia(lambda p: p.startswith(self.an()))
        self.ld.kiem()
        t = self.tt()
        self.assertEqual((t['buoc'], self.ld.thu_muc_lam(TK)), ('san-sang', lam))
        cd = self.chan_doan()
        self.assertIn('OSError/1314@theo-ma:stat>scandir-ok', cd['du_phong'])
        self.assertEqual([x['kq'] for x in cd['goc_thu'] if x['goc'] == self.o], ['co-ban'])

    def test_that_su_chua_co_loi_tat_thi_moi_hien_the(self):
        os.makedirs(self.an())                         # ổ Drive có thư mục lối tắt nhưng không có mã của bàn này
        self.gia(lambda p: p.startswith(self.an()))
        self.ld.kiem()
        t = self.tt()
        self.assertEqual(t['buoc'], 'cho-loi-tat')
        self.assertIsNotNone(t['mot_buoc'])
        self.assertEqual(self.ld.thay_cuoi['loi_doc'], 0)

    def test_ca_liet_ke_cung_bi_tu_choi_la_loi_doc_khong_hien_the(self):
        os.makedirs(self.an())
        self.gia(lambda p: p.startswith(self.an()), lambda p: os.path.normpath(p) == self.an())
        self.ld.kiem()
        t = self.tt()
        g = [x for x in self.chan_doan()['goc_thu'] if x['goc'] == self.o][0]
        self.assertEqual((g['kq'], g['loi'], g['lan']), ('loi-doc', 'OSError/1314@theo-ma:stat+scandir', 3))
        self.assertEqual((t['buoc'], t['mot_buoc'], t['ly_do']), ('cho-loi-tat', None, lo_drive.CAU['ld-loi-doc']))
        self.assertNotIn('Thêm lối tắt', t['ly_do'] + ' '.join(d['cau'] for d in t['dong']))

    def test_my_drive_bi_tu_choi_van_tim_theo_ten(self):
        lam = self.ban_theo_ten()
        md = os.path.join(self.o, 'My Drive')
        that = lo_drive._la_thu_muc
        p = mock.patch.object(lo_drive, '_la_thu_muc', lambda x: False if os.path.normpath(x) == md else that(x))     # isdir nuốt lỗi 1314
        p.start()
        self.addCleanup(p.stop)
        self.gia(lambda x: os.path.normpath(x) in (md, os.path.join(md, 'Cuong')))
        self.ld.kiem()
        self.assertEqual((self.tt()['buoc'], self.ld.thu_muc_lam(TK)), ('san-sang', lam))

    def test_loi_khac_1314_van_la_chua_kiem_duoc(self):
        self.assertEqual(lo_drive.KHONG_QUYEN, (1314,))

    @unittest.skipUnless(os.name == 'nt', 'chỉ máy Windows có IsUserAnAdmin')
    def test_chan_doan_may_ke_nang_quyen(self):
        self.assertIn(lo_drive.MayWindows().chan_doan_may()['nang_quyen'], (True, False))
