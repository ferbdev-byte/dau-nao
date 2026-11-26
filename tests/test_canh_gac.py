# -*- coding: utf-8 -*-
"""Kiểm thử lính canh van-phong/canh-gac.pyw: tín hiệu sống và một nhịp của vòng canh gác.

Lính canh được nạp như một mô-đun tên khác __main__, nên khối __main__ (khoá cổng 8764, vòng while) không bao giờ chạy.
Máy chủ giả /api/ping và đích giả đều nằm trên 127.0.0.1 cổng 0; không gọi mạng thật, không đụng %APPDATA% thật.
Mỗi lần đổi trạng thái chung (thuộc tính của mô-đun lính canh, os.environ['APPDATA']) có addCleanup ngay dòng sau.
"""
import copy
import importlib.machinery
import importlib.util

from khung import *  # noqa: F401,F403

_DUONG = os.path.join(HERE, 'canh-gac.pyw')
_nap = importlib.machinery.SourceFileLoader('canh_gac_thu', _DUONG)
cg = importlib.util.module_from_spec(importlib.util.spec_from_loader('canh_gac_thu', _nap))
_nap.exec_module(cg)
TSH_GOC = copy.deepcopy(getattr(cg, 'TSH', None))   # bộ nhớ tín hiệu sống lúc vừa nạp; mỗi bài bắt đầu từ bản chép của nó

KHOA_TRANG_THAI = {'phien_ban', 'bat', 'ly_do', 'bat_dau', 'bat_tu', 'cap_nhat', 'lan_cuoi', 'lan_duoc'}
KHOA_LAN_CUOI = {'luc', 'loai', 'ket_qua', 'loi', 'ma'}


def _may_gia(tc, xu_ly):
    """Một máy HTTP giả trên 127.0.0.1 cổng 0; xu_ly(handler) trả (mã, thân) hay (mã, thân, dict tiêu đề thêm). Trả cổng. Tự đóng khi bài xong."""
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            kq = xu_ly(self)
            ma, than = kq[0], kq[1]
            them = kq[2] if len(kq) > 2 else {}
            self.send_response(ma)
            for k, v in them.items():
                self.send_header(k, v)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(than)))
            self.end_headers()
            self.wfile.write(than)

        def log_message(self, *a):
            pass

    may = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    may.daemon_threads = True
    threading.Thread(target=may.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()   # đóng nhanh khi bài xong
    tc.addCleanup(may.server_close)
    tc.addCleanup(may.shutdown)
    return may.server_address[1]


class _TraLoi:
    """Câu trả lời giả của urlopen: dùng được trong with, có status và read()."""

    def __init__(self, ma):
        self.status = ma

    def read(self, n=-1):
        return b'OK'

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _NenCanhGac(unittest.TestCase):
    """Dựng chung: thư mục tạm, máy chủ giả /api/ping, đích giả, tệp cấu hình riêng có khoá."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.ping_dung = True
        self.so_hoi = 0
        self.ma_dich = 200
        self.duong_nhan = []

        def ping(h):
            self.so_hoi += 1
            if self.ping_dung:
                return 200, json.dumps({'app': 'thien-khu'}).encode('utf-8')
            return 500, b'{}'

        def dich(h):
            self.duong_nhan.append(h.path)
            return self.ma_dich, b'OK'

        self.cong_ping = _may_gia(self, ping)
        self.cong_dich = _may_gia(self, dich)
        self.dat('PORT', self.cong_ping)
        self.dat('BEAT', os.path.join(self.tmp, 'canh-gac.beat'))
        self.dat('LOG', os.path.join(self.tmp, 'canh-gac.log'))
        self.dat('TRANG_THAI', os.path.join(self.tmp, 'tin-hieu-song.json'))
        self.dat('CONF_KHO', os.path.join(self.tmp, 'kho-cau-hinh.json'))
        self.dat('TSH', copy.deepcopy(TSH_GOC))
        cu = os.environ.get('APPDATA')
        os.environ['APPDATA'] = os.path.join(self.tmp, 'appdata')
        self.addCleanup(os.environ.__setitem__, 'APPDATA', cu)
        self.rieng = os.path.join(self.tmp, 'appdata', 'TrungTam')
        os.makedirs(self.rieng)
        self.url = 'http://127.0.0.1:%d/ma-bi-mat-123' % self.cong_dich
        self.dat_khoa(self.url)
        self.addCleanup(self.kiem_rieng)   # chạy sau cùng trong các việc dọn của setUp: lính canh không ghi gì vào thư mục riêng
        self.addCleanup(self.cho)    # chạy trước khi trả các tên: luồng gửi còn lại không ghi vào bài sau

    def kiem_rieng(self):
        """Thư mục riêng chỉ có cau-hinh.json bài đã ghi (hay không có gì), nội dung giữ nguyên: lính canh chỉ đọc khoá."""
        self.assertLessEqual(set(os.listdir(self.rieng)), {'cau-hinh.json'})
        p = os.path.join(self.rieng, 'cau-hinh.json')
        if os.path.exists(p):
            with open(p, 'rb') as f:
                self.assertEqual(f.read(), self.noi_dung_rieng)

    def dat(self, ten, gia_tri):
        """Gán một tên của mô-đun lính canh cho bài này; trả lại khi bài xong. Tên chưa có thì ném AttributeError như mã cũ."""
        cu = getattr(cg, ten)
        setattr(cg, ten, gia_tri)
        self.addCleanup(setattr, cg, ten, cu)

    def dat_khoa(self, gia_tri, tep=None):
        """Ghi cau-hinh.json riêng (hay tệp tep) với khoá tin_hieu_song_url; gia_tri None thì tệp không có khoá đó."""
        c = {'ten_cong_ty': 'Công ty thử'}
        if gia_tri is not None:
            c['tin_hieu_song_url'] = gia_tri
        p = tep or os.path.join(self.rieng, 'cau-hinh.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(c, f, ensure_ascii=False)
        if tep is None:
            with open(p, 'rb') as f:
                self.noi_dung_rieng = f.read()

    def thay_urlopen(self, nem=None, ma=200):
        """Thay lời gọi ra mạng của lính canh bằng hàm ghi lại (dich, timeout); nem: lỗi ném ra, không thì trả mã ma. Trả danh sách lời gọi."""
        goi = []

        def gia(dich, timeout=None, **_k):
            goi.append((dich, timeout))
            if nem is not None:
                raise nem
            return _TraLoi(ma)
        self.dat('urlopen', gia)
        return goi

    def cho(self, han=5):
        """Chờ luồng gửi đang chạy (nếu có) xong, tối đa han giây."""
        t = (getattr(cg, 'TSH', None) or {}).get('luong')
        if t is not None:
            t.join(han)

    def nhip(self, now):
        """Một bước tín hiệu sống như vòng canh gác: hỏi máy chủ giả thật, rồi nhip_tin_hieu_song, rồi chờ luồng gửi."""
        ok = cg.alive()
        cg.nhip_tin_hieu_song(ok, now)
        self.cho()
        return ok

    def trang_thai(self):
        with open(cg.TRANG_THAI, encoding='utf-8') as f:
            return json.load(f)


class CanhGacTinHieuSong(_NenCanhGac):
    """US1: khoá đặt đúng chỗ thì gửi "còn sống" mỗi 300 giây, gửi /fail khi máy chủ hỏng liên tục từ 300 giây."""

    def test_may_chu_dung_nhip_dau_gui_con_song(self):
        t0 = time.time()
        self.assertTrue(self.nhip(t0))
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123'])

    def test_gui_lai_sau_dung_300_giay(self):
        t0 = time.time()
        self.nhip(t0)
        self.nhip(t0 + 30)
        self.nhip(t0 + 299)
        self.assertEqual(len(self.duong_nhan), 1)
        self.nhip(t0 + 300)
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123', '/ma-bi-mat-123'])

    def test_hong_du_300_giay_moi_gui_fail(self):
        self.ping_dung = False
        t0 = time.time()
        for d in (0, 30, 120, 299):
            self.assertFalse(self.nhip(t0 + d))
        self.assertEqual(self.duong_nhan, [])
        self.nhip(t0 + 300)
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123/fail'])

    def test_dia_chi_co_gach_cuoi_chi_mot_fail(self):
        self.dat_khoa(self.url + '/')
        self.ping_dung = False
        t0 = time.time()
        self.nhip(t0)
        self.nhip(t0 + 300)
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123/fail'])
        self.assertNotIn('//fail', ''.join(self.duong_nhan))

    def test_hong_ngan_roi_dung_lai_la_con_song(self):
        self.ping_dung = False
        t0 = time.time()
        self.nhip(t0)
        self.nhip(t0 + 120)
        self.ping_dung = True
        self.nhip(t0 + 150)
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123'])
        self.ping_dung = False      # hỏng lại: tính từ lần hỏng mới, không từ t0
        self.nhip(t0 + 200)
        self.nhip(t0 + 460)
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123'])

    def test_chuyen_huong_khong_di_theo_la_ma_tra_ve(self):
        """NS1: đích trả 302 thì lính canh không đi theo; lần gửi là lỗi ma-tra-ve mã 302, nơi được chuyển tới không nhận gì."""
        nhan_b = []

        def dich_b(h):
            nhan_b.append(h.path)
            return 200, b'OK'
        cong_b = _may_gia(self, dich_b)
        nhan_a = []

        def dich_a(h):
            nhan_a.append(h.path)
            return 302, b'', {'Location': 'http://127.0.0.1:%d/noi-khac' % cong_b}
        cong_a = _may_gia(self, dich_a)
        self.dat_khoa('http://127.0.0.1:%d/ma-bi-mat-123' % cong_a)
        self.nhip(time.time())
        tt = self.trang_thai()
        lc = tt['lan_cuoi']
        self.assertEqual((lc['ket_qua'], lc['loi'], lc['ma']), ('loi', 'ma-tra-ve', 302))
        self.assertIsNone(tt['lan_duoc'])
        self.assertEqual(nhan_a, ['/ma-bi-mat-123'])
        self.assertEqual(nhan_b, [])

    def test_tep_trang_thai_ten_tam_co_dinh_va_dong_bo_dia(self):
        """Tệp trạng thái ghi qua tên tạm cố định tin-hieu-song.json.tmp (không theo số tiến trình) và fsync trước khi thay (B22 T004)."""
        from unittest import mock
        goi = []
        that_fsync, that_replace = os.fsync, os.replace
        with mock.patch('os.fsync', lambda fd: (goi.append('fsync'), that_fsync(fd))[1]), \
                mock.patch('os.replace', lambda a, b: (goi.append(('replace', os.path.basename(a))), that_replace(a, b))[1]):
            self.assertTrue(cg.ghi_trang_thai())
        self.assertEqual(goi, ['fsync', ('replace', 'tin-hieu-song.json.tmp')])
        with mock.patch('os.replace', side_effect=OSError('đang mở')):
            self.assertFalse(cg.ghi_trang_thai())
            self.assertFalse(cg.ghi_trang_thai())
        self.assertEqual(sorted(t for t in os.listdir(self.tmp) if t.startswith('tin-hieu-song')), ['tin-hieu-song.json', 'tin-hieu-song.json.tmp'])

    def test_tep_trang_thai_dung_hop_dong(self):
        t0 = time.time()
        cg.bat_dau_tin_hieu_song(t0)
        self.nhip(t0)
        tt = self.trang_thai()
        self.assertEqual(set(tt), KHOA_TRANG_THAI)
        self.assertEqual(tt['phien_ban'], 1)
        self.assertIs(tt['bat'], True)
        self.assertIsNone(tt['ly_do'])
        for k in ('bat_dau', 'bat_tu', 'cap_nhat', 'lan_duoc'):
            self.assertIs(type(tt[k]), int, k)
        lc = tt['lan_cuoi']
        self.assertEqual(set(lc), KHOA_LAN_CUOI)
        self.assertIs(type(lc['luc']), int)
        self.assertEqual((lc['loai'], lc['ket_qua'], lc['loi'], lc['ma']), ('song', 'duoc', None, None))
        self.assertEqual(tt['lan_duoc'], int(t0))
        # /fail gửi được cũng là một lần gửi được (lan_duoc tính mọi loại)
        self.ping_dung = False
        self.nhip(t0 + 300)
        self.nhip(t0 + 600)
        tt = self.trang_thai()
        self.assertEqual(self.duong_nhan[-1], '/ma-bi-mat-123/fail')
        self.assertEqual((tt['lan_cuoi']['loai'], tt['lan_cuoi']['ket_qua']), ('hong', 'duoc'))
        self.assertEqual(tt['lan_duoc'], int(t0 + 600))
        self.assertEqual(set(tt), KHOA_TRANG_THAI)
        # đích trả lỗi: ket_qua loi, lan_duoc giữ lần được trước
        self.ma_dich = 404
        self.nhip(t0 + 900)
        tt = self.trang_thai()
        self.assertEqual(tt['lan_cuoi']['ket_qua'], 'loi')
        self.assertIn(tt['lan_cuoi']['loai'], ('song', 'hong'))
        self.assertEqual(tt['lan_duoc'], int(t0 + 600))

    def test_dia_chi_khong_ra_khoi_linh_canh(self):
        t0 = time.time()
        cg.bat_dau_tin_hieu_song(t0)
        self.nhip(t0)
        self.ma_dich = 500
        self.nhip(t0 + 300)
        self.ping_dung = False
        self.nhip(t0 + 600)
        self.nhip(t0 + 900)
        with open(cg.BEAT, 'w') as f:      # lính canh ghi nhịp ở vòng chính; ở đây chỉ chắc tệp có mặt để dò
            f.write(str(int(t0)))
        self.assertTrue(self.duong_nhan)
        for p in (cg.LOG, cg.BEAT, cg.TRANG_THAI):
            with open(p, encoding='utf-8') as f:
                chu = f.read()
            self.assertNotIn('ma-bi-mat-123', chu, p)
            self.assertNotIn('127.0.0.1:%d' % self.cong_dich, chu, p)

    # --- US2: tắt thì không gọi gì; lỗi mạng không làm hỏng nhịp ---

    def test_khong_co_tep_cau_hinh_rieng_thi_tat(self):
        os.remove(os.path.join(self.rieng, 'cau-hinh.json'))
        goi = self.thay_urlopen()
        t0 = time.time()
        for d in (0, 30, 300, 600):
            self.nhip(t0 + d)
        self.assertEqual((goi, self.duong_nhan), ([], []))
        tt = self.trang_thai()
        self.assertEqual((tt['bat'], tt['ly_do'], tt['bat_tu']), (False, 'chua-dat', None))

    def test_khoa_rong_hay_khong_phai_chuoi_la_chua_dat(self):
        for gt in ('', '   ', 123):
            with self.subTest(khoa=gt):
                self.dat('TSH', copy.deepcopy(TSH_GOC))
                self.dat_khoa(gt)
                goi = self.thay_urlopen()
                t0 = time.time()
                self.nhip(t0)
                self.nhip(t0 + 300)
                self.assertEqual((goi, self.duong_nhan), ([], []))
                tt = self.trang_thai()
                self.assertEqual((tt['bat'], tt['ly_do']), (False, 'chua-dat'))

    def test_khoa_chi_trong_cau_hinh_kho_la_sai_cho(self):
        self.dat_khoa(None)
        self.dat_khoa(self.url, tep=cg.CONF_KHO)
        goi = self.thay_urlopen()
        t0 = time.time()
        self.nhip(t0)
        self.nhip(t0 + 300)
        self.assertEqual((goi, self.duong_nhan), ([], []))
        tt = self.trang_thai()
        self.assertEqual((tt['bat'], tt['ly_do']), (False, 'sai-cho'))

    def test_dia_chi_khong_hop_le_thi_tat(self):
        for u in ('http://vi-du.invalid/x', 'ftp://vi-du.invalid/x', 'file:///C:/x', 'https://vi-du.invalid/x?a=1',
                  'https://vi-du.invalid/x#b', 'https:///x', 'https://user:pw@vi-du.invalid/ma', 'https://user@vi-du.invalid/ma',
                  'http://vi-du.invalid\\@127.0.0.1/ma', 'https://vi-du.invalid:abc/ma'):
            with self.subTest(dia_chi=u):
                self.dat('TSH', copy.deepcopy(TSH_GOC))
                self.dat_khoa(u)
                self.assertFalse(cg.hop_le(u))
                goi = self.thay_urlopen()
                t0 = time.time()
                self.nhip(t0)
                self.nhip(t0 + 300)
                self.assertEqual(goi, [])
                tt = self.trang_thai()
                self.assertEqual((tt['bat'], tt['ly_do']), (False, 'khong-hop-le'))

    def test_https_dich_dung_tung_ky_tu(self):
        u = 'https://vi-du.invalid/ma'
        self.dat_khoa(u)
        self.assertTrue(cg.hop_le(u))
        goi = self.thay_urlopen()
        t0 = time.time()
        self.nhip(t0)
        self.ping_dung = False
        self.nhip(t0 + 300)
        self.nhip(t0 + 600)
        self.assertEqual(goi, [(u, cg.TSH_HAN), (u + '/fail', cg.TSH_HAN)])
        self.assertEqual(self.trang_thai()['lan_cuoi']['ket_qua'], 'duoc')

    def _cong_dong(self):
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        cong = s.getsockname()[1]
        s.close()
        return cong

    def test_dich_cong_dong_la_tu_choi_va_van_gui_lai(self):
        self.dat_khoa('http://127.0.0.1:%d/ma-bi-mat-123' % self._cong_dong())
        t0 = time.time()
        self.nhip(t0)
        lc = self.trang_thai()['lan_cuoi']
        self.assertEqual((lc['ket_qua'], lc['loi'], lc['ma']), ('loi', 'tu-choi', None))
        self.nhip(t0 + 300)
        lc = self.trang_thai()['lan_cuoi']
        self.assertEqual((lc['luc'], lc['loi']), (int(t0 + 300), 'tu-choi'))
        self.assertIsNone(self.trang_thai()['lan_duoc'])

    def test_dich_khong_tra_loi_la_qua_gio(self):
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        s.listen(5)
        self.addCleanup(s.close)
        self.dat('TSH_HAN', 1)
        self.dat_khoa('http://127.0.0.1:%d/ma-bi-mat-123' % s.getsockname()[1])
        bd = time.time()
        self.nhip(bd)
        self.assertLess(time.time() - bd, 5)
        self.assertEqual(self.trang_thai()['lan_cuoi']['loi'], 'qua-gio')

    def test_dich_tra_404_la_ma_tra_ve(self):
        self.ma_dich = 404
        self.nhip(time.time())
        lc = self.trang_thai()['lan_cuoi']
        self.assertEqual((lc['ket_qua'], lc['loi'], lc['ma']), ('loi', 'ma-tra-ve', 404))
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123'])

    def test_loi_ten_mien(self):
        self.thay_urlopen(nem=urllib.error.URLError(socket.gaierror()))
        self.nhip(time.time())
        self.assertEqual(self.trang_thai()['lan_cuoi']['loi'], 'ten-mien')

    def test_dns_treo_khong_lam_tre_nhip(self):
        tha = threading.Event()
        goi = []

        def treo(dich, timeout=None, **_k):
            goi.append(dich)
            tha.wait(10)
            raise urllib.error.URLError(socket.gaierror())
        self.dat('urlopen', treo)
        self.addCleanup(tha.set)    # chạy trước self.cho của setUp: thả luồng rồi mới chờ nó
        t0 = time.time()
        ok = cg.alive()
        bd = time.time()
        cg.nhip_tin_hieu_song(ok, t0)
        self.assertLess(time.time() - bd, 1)
        luong = cg.TSH['luong']
        self.assertTrue(luong.is_alive())
        ok = cg.alive()
        bd = time.time()
        cg.nhip_tin_hieu_song(ok, t0 + 300)
        self.assertLess(time.time() - bd, 1)
        self.assertIs(cg.TSH['luong'], luong)     # không mở luồng thứ hai
        self.assertEqual(len(goi), 1)
        lc = self.trang_thai()['lan_cuoi']
        self.assertEqual((lc['luc'], lc['ket_qua'], lc['loi']), (int(t0 + 300), 'loi', 'chua-xong'))

    def test_loi_bat_ngo_la_khac_va_khong_lo_chu_cua_loi(self):
        chu = 'http://127.0.0.1/ma-bi-mat-123'
        self.thay_urlopen(nem=RuntimeError(chu))
        cg.bat_dau_tin_hieu_song(time.time())
        self.nhip(time.time())
        self.assertEqual(self.trang_thai()['lan_cuoi']['loi'], 'khac')
        for p in (cg.LOG, cg.TRANG_THAI):
            with open(p, encoding='utf-8') as f:
                noi_dung = f.read()
            self.assertNotIn(chu, noi_dung, p)
            self.assertNotIn('ma-bi-mat-123', noi_dung, p)

    def test_doi_khoa_giua_hai_nhip(self):
        t0 = time.time()
        self.nhip(t0)
        self.dat_khoa(None)                       # xoá khoá
        self.nhip(t0 + 30)
        self.assertEqual(self.trang_thai()['ly_do'], 'chua-dat')
        self.dat_khoa('http://127.0.0.1:%d/ma-moi-456' % self.cong_dich)    # thêm lại, địa chỉ mới: gửi ngay
        self.nhip(t0 + 60)
        self.dat_khoa('http://127.0.0.1:%d/ma-khac-789' % self.cong_dich)   # đổi địa chỉ: lần gửi tới hạn dùng địa chỉ mới
        self.nhip(t0 + 360)
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123', '/ma-moi-456', '/ma-khac-789'])
        self.assertIs(self.trang_thai()['bat'], True)

    def test_ghi_tep_loi_mot_lan_thi_nhip_ke_ghi_lai(self):
        self.dat_khoa(None)
        thay_that = os.replace
        lan = []

        def hong_mot_lan(a, b, *k, **kw):
            if b == cg.TRANG_THAI and not lan:
                lan.append(1)
                raise OSError('dia ban')
            return thay_that(a, b, *k, **kw)
        os.replace = hong_mot_lan
        self.addCleanup(setattr, os, 'replace', thay_that)
        t0 = time.time()
        cg.bat_dau_tin_hieu_song(t0)
        self.assertEqual(lan, [1])
        self.assertFalse(os.path.exists(cg.TRANG_THAI))
        self.nhip(t0 + 30)
        self.assertEqual(self.trang_thai()['ly_do'], 'chua-dat')


class CanhGacMotNhip(_NenCanhGac):
    """US2: một nhịp của vòng canh gác (mot_nhip) giữ đúng việc giữ máy chủ sống, kể cả khi phần tín hiệu sống lỗi."""

    def setUp(self):
        super().setUp()
        self.goi_start = []
        self.dat('start', lambda: self.goi_start.append(1))
        self.dat('port_busy', lambda: False)
        self.dat('stuck_pid', lambda: None)

    def mot(self, tt):
        """Một lần mot_nhip; kiểm tệp nhịp được ghi ở lần này. Trả số giây nghỉ."""
        try:
            os.remove(cg.BEAT)
        except OSError:
            pass
        r = cg.mot_nhip(tt)
        self.assertTrue(os.path.exists(cg.BEAT))
        self.cho()
        return r

    def test_khoa_thieu_may_chu_hong_thi_dung_lai_nhu_cu(self):
        self.dat_khoa(None)
        self.ping_dung = False
        tt = {'fails': 0}
        self.assertEqual(self.mot(tt), 30)
        self.assertEqual(self.goi_start, [])
        self.assertEqual(self.mot(tt), 45)
        self.assertEqual(self.goi_start, [1])
        self.assertEqual(tt['fails'], 0)
        self.assertEqual(self.duong_nhan, [])

    def test_may_chu_dung_moi_nhip_hoi_mot_lan_va_gui_con_song(self):
        tt = {'fails': 0}
        for _ in range(2):
            truoc = self.so_hoi
            self.assertEqual(self.mot(tt), 30)
            self.assertEqual(self.so_hoi - truoc, 1)
        self.assertEqual(self.goi_start, [])
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123'])

    def test_tin_hieu_song_loi_khong_lam_hong_nhip(self):
        def nem(*a, **k):
            raise RuntimeError('loi thu')
        self.dat('nhip_tin_hieu_song', nem)
        self.ping_dung = False
        tt = {'fails': 0}
        self.mot(tt)
        self.mot(tt)
        self.assertEqual(self.goi_start, [1])

    def test_ghi_tep_loi_luc_bat_dau_van_chay_nhip_sau(self):
        def nem(*a, **k):
            raise TypeError('loi thu')
        self.dat('ghi_trang_thai', nem)
        nem_ra = False
        try:                                  # như khối __main__
            cg.bat_dau_tin_hieu_song(time.time())
        except Exception:
            nem_ra = True
        self.assertTrue(nem_ra)
        self.assertEqual(self.mot({'fails': 0}), 30)
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-123'])
        with open(_DUONG, encoding='utf-8') as f:
            chinh = f.read().split("if __name__ == '__main__':", 1)[1]
        self.assertRegex(chinh, r'try:\s*\n\s*bat_dau_tin_hieu_song\(time\.time\(\)\)\s*\n\s*except Exception:')
        self.assertIn('time.sleep(mot_nhip(tt))', chinh)
