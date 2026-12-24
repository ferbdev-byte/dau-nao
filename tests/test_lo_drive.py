# -*- coding: utf-8 -*-
"""Bàn Việc tự lo Google Drive cho nhân sự (tram/lo_drive.py, specs 005-tram-lo-drive, nhóm W2).

Mọi việc đụng máy đi qua một "máy" giả ghi lại lời gọi: tải, giữ tệp, kiểm chữ ký, chạy nâng quyền, tiến trình, gốc ổ Drive, mở trình duyệt,
mở Explorer, mở Google Drive, Desktop. Ổ Drive giả là một thư mục tạm có My Drive\\<bàn>\\1_DangLam, 2_ChoDuyet, 3_DaXong.
Đồng hồ và hàm chờ tiêm được: không bài nào ngủ thật (bài ổ treo chờ thật đúng 0,05 giây). Không mạng, không Google, không bộ cài thật.
Bài chỉ chạy được trên Windows thật (giữ tệp chặn tráo, thư mục hệ thống) đánh dấu skipUnless(os.name == 'nt'); CI Ubuntu báo bỏ qua.
"""
import ast
import contextlib
import hashlib
import subprocess
import urllib.request
from unittest import mock

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun Bàn Việc đã nạp)

try:
    import lo_drive
except ImportError:          # bản trước 63 chưa có mô-đun này: các bài báo hỏng từng bài một, không làm hỏng cả bộ kiểm thử
    lo_drive = None

TEP_LO_DRIVE = os.path.join(GOC, 'tram', 'lo_drive.py')
MA = '1AbCdEfGhIjK_lmnOP'
MA2 = '1ZyXwVuTsRqP_onmLK'
TK = {'quyen': [], 'luc': 1}
DANG = ('kiem', 'dang-tai', 'dang-kiem-ky', 'cho-uac', 'dang-cai')
BANG = ('kiem', 'dang-tai', 'dang-kiem-ky', 'cho-uac', 'dang-cai', 'loi-cai', 'thieu-cai', 'chua-chay', 'cho-dang-nhap', 'cho-loi-tat', 'chua-thay',
        'chua-du-ngan', 'san-sang', 'loi-tat-lap', 'ngoai-goc')


class Dong:
    """Đồng hồ giả: ngu() chỉ đẩy giờ đi, không chờ thật. hook: gọi mỗi lần ngu (máy giả đổi trạng thái theo thời gian)."""

    def __init__(self, t=1_000_000.0):
        self.t, self.hook, self.so_ngu = t, None, 0

    def gio(self):
        return self.t

    def ngu(self, s):
        self.so_ngu += 1
        self.t += s
        if self.hook:
            self.hook(self.t)


class TayGia:
    def __init__(self, may, p):
        self.may, self.p = may, p

    def bam(self):
        self.may.goi.append(('bam',))
        with open(self.p, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()

    def dong(self):
        self.may.goi.append(('dong',))

    def duong(self):
        self.may.goi.append(('duong',))
        return self.may.duong_tay_cam or os.path.abspath(self.p)


class MayGia:
    """Máy giả: ghi lại mọi lời gọi vào goi; các trường đặt được để dựng từng ca máy."""

    def __init__(self, dt):
        self.goi, self.cai, self.chay, self.goc, self.dt = [], '', False, [], dt
        self.loi_tai, self.ky_dat, self.ma_cai, self.bo_cai_chay, self.drive_tu_chay = None, True, 0, 0, True
        self.ld, self.luc_uac, self.tai_xong, self.duong_tay_cam = None, None, None, None
        self.t_tai = self.t_uac = self.p_ky = self.p_uac = None
        self.dong_ho = None

    def tai(self, url, dich, het_gio, toi_da):
        self.goi.append(('tai', url))
        self.t_tai = self.dong_ho.gio() if self.dong_ho else None
        if self.loi_tai:
            raise lo_drive.LoiTai(self.loi_tai)
        with open(dich, 'wb') as f:
            f.write(b'MZ bo cai gia')
        if self.tai_xong:
            self.tai_xong()

    def khoa_tep(self, p):
        self.goi.append(('khoa_tep',))
        return TayGia(self, p)

    def ky(self, p):
        self.goi.append(('ky',))
        self.p_ky = p
        return self.ky_dat

    def chay_quyen(self, p, tham_so, het_gio, khi_chay=None):
        self.goi.append(('chay_quyen', tuple(tham_so)))
        self.p_uac = p
        self.t_uac = self.dong_ho.gio() if self.dong_ho else None
        self.luc_uac = self.ld.trang_thai(TK) if self.ld else None
        if self.ma_cai == 0:
            if khi_chay:
                khi_chay()
            self.cai = os.path.join(self.dt, 'GoogleDriveFS.exe')
            self.chay = self.drive_tu_chay
        return self.ma_cai

    def dang_chay(self, ten):
        self.goi.append(('dang_chay', ten))
        if ten == 'GoogleDriveSetup.exe':
            if self.bo_cai_chay > 0:
                self.bo_cai_chay -= 1
                if not self.bo_cai_chay:
                    self.cai = os.path.join(self.dt, 'GoogleDriveFS.exe')      # bộ cài chạy sẵn từ trước đã cài xong
                return True
            return False
        return self.chay

    def ban_cai(self):
        return self.cai

    def goc_o(self):
        self.goi.append(('goc_o',))
        return list(self.goc)

    def mo_web(self, url):
        self.goi.append(('mo_web', url))

    def mo_thu_muc(self, p):
        self.goi.append(('mo_thu_muc', p))

    def mo_drive(self, p):
        self.goi.append(('mo_drive',))
        self.chay = self.drive_tu_chay

    def desktop(self):
        return self.dt

    def viet_loi_tat(self, p, dich):
        self.goi.append(('viet_loi_tat', dich))
        with open(p, 'w', encoding='utf-8') as f:
            f.write(dich)

    def doc_loi_tat(self, p):
        """Đích của lối tắt; None khi chưa có tệp. Tệp không đọc được thì nêu lỗi (kiểm bước lối tắt không chặn bước chính)."""
        if not os.path.exists(p):
            return None
        with open(p, encoding='utf-8') as f:
            return f.read()

    def cua_so(self):
        """Những lời gọi làm hiện cửa sổ hay hộp trên màn hình người dùng."""
        return [g for g in self.goi if g[0] in ('tai', 'chay_quyen', 'mo_web', 'mo_thu_muc', 'mo_drive')]


class _NenLoDrive(unittest.TestCase):
    """Khung chung: thư mục làm việc giả có ban-nay.json, chỗ tiến độ riêng, ổ Drive giả, Desktop giả, máy giả, đồng hồ giả."""

    def setUp(self):
        if lo_drive is None:
            self.fail('chưa có tram/lo_drive.py')
        self.goc = tempfile.mkdtemp(prefix='lo-drive-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.goc, True)
        self.nha = os.path.join(self.goc, 'BanViec-lam')
        self.banviec = os.path.join(self.goc, 'LocalAppData', 'BanViec')
        self.o = os.path.join(self.goc, 'G')
        self.dt = os.path.join(self.goc, 'Desktop')
        for d in (self.nha, self.banviec, self.dt, os.path.join(self.o, 'My Drive')):
            os.makedirs(d)
        self.ban_nay()
        self.tai_khoan = {'quyen': []}
        self.dong = Dong()
        self.may = MayGia(self.dt)
        self.may.dong_ho = self.dong
        self.phien = [TK]
        self.ld = self.tao()

    def tao(self, **k):
        k.setdefault('may', self.may)
        tk = k.pop('tai_khoan', lambda: self.tai_khoan)
        ld = lo_drive.LoDrive(self.nha, goc=self.banviec, gio=self.dong.gio, ngu=self.dong.ngu, nen=lambda f: f(),
                              phien=lambda: self.phien[0], han_goc=k.pop('han_goc', 2), **k)
        ld.tai_khoan = tk                                                  # tài khoản của bàn trên máy này (bàn kế toán?): khoi_dong đưa khoa.doc
        if isinstance(k['may'], MayGia):
            k['may'].ld = ld
        return ld

    def ban_nay(self, thu_muc=None, giao_dien='moi', bo_khoa=False):
        j = {'v': 1, 'ten': 'Cuong', 'giao_dien': giao_dien, 'luc': 1}
        if not bo_khoa:
            j['thu_muc_drive'] = thu_muc if thu_muc is not None else {'ma': MA, 'ten': 'Cuong'}
        viet(os.path.join(self.nha, '_hop-thu', 'ban-nay.json'), json.dumps(j, ensure_ascii=False))

    def ban_theo_ten(self, ngan=('1_DangLam', '2_ChoDuyet', '3_DaXong'), ten='Cuong', drive='My Drive'):
        for n in ngan:
            os.makedirs(os.path.join(self.o, drive, ten, n), exist_ok=True)
        return os.path.join(self.o, drive, ten, '1_DangLam')

    def ban_theo_ma(self, ma=MA, ngan=('1_DangLam',), goc_muc='lnk'):
        """Thư mục ẩn của lối tắt, kèm mục của bàn ở gốc "Drive của tôi" có sẵn (spec 021, research R1): 'lnk' tệp Cuong.lnk,
        'thu-muc' thư mục Cuong\\1_DangLam, None không có (lối tắt nằm chỗ khác)."""
        d = os.path.join(self.o, '.shortcut-targets-by-id', ma, 'Cuong')
        os.makedirs(d, exist_ok=True)
        for n in ngan:
            os.makedirs(os.path.join(d, n), exist_ok=True)
        md = next((os.path.join(self.o, x) for x in ('My Drive', 'Drive của tôi') if os.path.isdir(os.path.join(self.o, x))), None)
        if md and goc_muc == 'lnk':
            viet(os.path.join(md, 'Cuong.lnk'), '')
        elif md and goc_muc == 'thu-muc':
            os.makedirs(os.path.join(md, 'Cuong', '1_DangLam'), exist_ok=True)
        return os.path.join(d, '1_DangLam')

    def tt(self):
        return self.ld.trang_thai(TK)


class LoDriveNap(_NenLoDrive):
    """Mô-đun nạp được trên mọi nền: không nhập winreg hay ctypes.windll ở đầu tệp (CI chạy Ubuntu)."""

    def test_chi_nhap_mo_dun_da_nen_o_dau_tep(self):
        with open(TEP_LO_DRIVE, encoding='utf-8') as f:
            cay = ast.parse(f.read())
        dau = set()
        for n in cay.body:
            if isinstance(n, ast.Import):
                dau |= {a.name.split('.')[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                dau.add((n.module or '').split('.')[0])
        self.assertFalse(dau & {'winreg', 'ctypes', 'msvcrt', '_winapi'}, dau)

    def test_nap_duoc_khi_khong_co_winreg_va_windll(self):
        ma = ("import sys, ctypes\nsys.modules['winreg'] = None\n"
              "hasattr(ctypes, 'windll') and delattr(ctypes, 'windll')\nhasattr(ctypes, 'WinDLL') and delattr(ctypes, 'WinDLL')\n"
              "sys.path.insert(0, %r)\nimport lo_drive\nprint('ok', lo_drive.URL_CAI)\n") % os.path.join(GOC, 'tram')
        r = subprocess.run([sys.executable, '-I', '-c', ma], capture_output=True, text=True, timeout=60)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, 'ok https://dl.google.com/drive-file-stream/GoogleDriveSetup.exe'), r.stderr)

    @unittest.skipIf(os.name == 'nt', 'trên Windows máy thật được dùng')
    def test_ngoai_windows_khong_co_may_gia_thi_luong_khong_chay(self):
        ld = lo_drive.LoDrive(self.nha, goc=self.banviec)
        self.assertIsNone(ld.trang_thai(TK))
        self.assertFalse(ld.co_the_bat_dau(TK))

    def test_khong_rclone_khong_dang_nhap_google_khong_ma_truy_cap(self):
        with open(TEP_LO_DRIVE, encoding='utf-8') as f:
            ma = f.read().lower()
        # ngoại lệ duy nhất: URL cố định mở trang tạo Gmail (contracts/ban-viec-gmail.md mục 3, spec 018), không đăng nhập, không OAuth
        gan = "url_tao_gmail = 'https://accounts.google.com/signup'"
        self.assertEqual(ma.count(gan), 1)
        ma = ma.replace(gan, '', 1)
        self.assertEqual(lo_drive.URL_TAO_GMAIL, 'https://accounts.google.com/signup')
        for cam in ('rclone', 'oauth', 'accounts.google', 'access_token', 'refresh_token', 'client_secret', 'googleapis'):
            self.assertNotIn(cam, ma)
        self.assertEqual(lo_drive.URL_CAI, 'https://dl.google.com/drive-file-stream/GoogleDriveSetup.exe')


class LoDriveLuat(_NenLoDrive):
    """Khoá thu_muc_drive của ban-nay.json là dữ liệu: sai luật là coi như không có (data-model mục 1)."""

    def test_luat_ma_va_ten(self):
        doc = lo_drive.doc_thu_muc_drive
        self.assertEqual(doc({'thu_muc_drive': {'ma': MA, 'ten': 'Cuong'}}), {'ma': MA, 'ten': 'Cuong'})
        self.assertEqual(doc({'thu_muc_drive': {'ma': MA, 'ten': 'Nguye\u0302\u0303n'}})['ten'], 'Nguyễn')          # NFC
        for sai in (MA + '\n', MA + '\r\n', '\n' + MA, 'short', 'a' * 101, '1AbCdEfGhIjK/lmnOP', '1AbCdEfGhIjK lmnOP', '../../x/yyyyyyyy', 12345678901, None):
            self.assertIsNone(doc({'thu_muc_drive': {'ma': sai, 'ten': 'Cuong'}}), sai)
        for sai in ('', 'x' * 81, '.', '..', 'Cuong.', 'Cuong ', ' Cuong', 'a/b', 'a\\b', 'a:b', 'a*b', 'a?b', 'a"b', 'a<b', 'a>b', 'a|b', 'a\x01b', 'a\x7fb',
                    'CON', 'con', 'PRN', 'AUX', 'NUL', 'COM1', 'COM9', 'LPT1', 'lpt9', 'CON.txt', 'nul.tar.gz', None, 5):
            self.assertIsNone(doc({'thu_muc_drive': {'ma': MA, 'ten': sai}}), repr(sai))
        for sai in (None, [], 'x', {'ma': MA}, {'ten': 'Cuong'}):
            self.assertIsNone(doc({'thu_muc_drive': sai}))
        self.assertIsNone(doc({}))
        self.assertIsNone(doc(None))
        self.assertEqual(doc({'thu_muc_drive': {'ma': MA, 'ten': 'COM10'}})['ten'], 'COM10')                       # chỉ COM1 tới COM9 là tên dành riêng

    def test_thieu_mot_dieu_kien_thi_khong_co_luong(self):
        self.assertIsNotNone(self.tt())
        self.assertIsNone(self.ld.trang_thai(None))                                    # chưa đăng nhập
        self.assertIsNone(self.ld.trang_thai({'quyen': ['ke-toan']}))                  # bàn kế toán
        for k in ({'giao_dien': ''}, {'bo_khoa': True}, {'thu_muc': {'ma': MA, 'ten': '..'}}, {'thu_muc': {'ma': 'ngan', 'ten': 'Cuong'}}):
            self.ban_nay(**k)
            self.assertIsNone(self.tt(), k)
            self.assertFalse(self.ld.co_the_bat_dau(TK), k)
        self.assertEqual(self.may.goi, [])
        self.assertIsNone(self.tao(may=None).trang_thai(TK))

    def test_danh_gia_chu_ky(self):
        dg = lo_drive.danh_gia_ky
        self.assertTrue(dg('{"s":"Valid","n":"CN=Google LLC, O=Google LLC, L=Mountain View, S=California, C=US"}'))
        self.assertTrue(dg('\r\n{"s":"Valid","n":"CN=Google LLC, O=Google LLC, C=US"}\r\n'))
        self.assertTrue(dg(json.dumps({'s': 'Valid', 'n': 'CN=Google LLC, O="Google LLC", L="Mountain View, CA", C=US'})))
        for sai in ('{"s":"NotSigned","n":"CN=Google LLC, O=Google LLC"}', '{"s":"HashMismatch","n":"O=Google LLC"}',
                    '{"s":"Valid","n":"CN=Google LLC, O=Google LLC Fake"}', '{"s":"Valid","n":"CN=X, OU=O=Google LLC"}', '{"s":"Valid","n":"CN=Evil, O=Evil"}',
                    '{"s":"Valid"}', 'khong phai json', '', '[1]', '{"s":"Valid","n":5}',
                    json.dumps({'s': 'Valid', 'n': 'CN="Evil, O=Google LLC, x", O=Evil Corp, C=US'}),       # E2 của review: dấu phẩy trong ngoặc kép
                    json.dumps({'s': 'Valid', 'n': 'CN=Google LLC, O=Google LLC, O=Evil Corp, C=US'}),        # hai tổ chức: không nhận
                    json.dumps({'s': 'Valid', 'n': 'CN="Google LLC", O="Google LLC'})):                       # ngoặc kép không đóng
            self.assertFalse(dg(sai), sai)

    def test_danh_gia_chu_ky_to_chuc_mac_dinh_va_anthropic(self):
        """B23-1 (spec 025 research R4): danh_gia_ky(ra, to_chuc='Google LLC'); nơi gọi cũ không đổi, Claude Code dùng 'Anthropic, PBC'."""
        import inspect
        dg = lo_drive.danh_gia_ky
        self.assertEqual(inspect.signature(dg).parameters['to_chuc'].default, 'Google LLC')
        g = json.dumps({'s': 'Valid', 'n': 'CN=Google LLC, O=Google LLC, C=US'})
        a = json.dumps({'s': 'Valid', 'n': 'CN="Anthropic, PBC", O="Anthropic, PBC", L=San Francisco, S=California, C=US'})
        self.assertTrue(dg(g))
        self.assertFalse(dg(a))
        self.assertTrue(dg(a, 'Anthropic, PBC'))
        self.assertFalse(dg(g, 'Anthropic, PBC'))
        for sai in ({'s': 'Valid', 'n': 'CN="x, O=Anthropic, PBC, y", O=Evil'}, {'s': 'Valid', 'n': 'O=Anthropic, PBC'},
                    {'s': 'NotSigned', 'n': 'O="Anthropic, PBC"'}, {'s': 'Valid', 'n': 'O="Anthropic, PBC", O=Evil'}):
            self.assertFalse(dg(json.dumps(sai), 'Anthropic, PBC'), sai)

    def test_tai_chi_https_ke_ca_chuyen_huong(self):
        h = lo_drive.ChiHttps()
        self.assertLessEqual(h.max_redirections, 5)
        rq = urllib.request.Request(lo_drive.URL_CAI)
        for sai in ('http://dl.google.com/x.exe', 'ftp://x/y', 'file:///C:/x.exe', 'HTTP://x'):
            with self.assertRaises(lo_drive.LoiTai):
                h.redirect_request(rq, None, 302, 'Found', {}, sai)
        self.assertIsNotNone(h.redirect_request(rq, None, 302, 'Found', {}, 'https://dl.google.com/khac/GoogleDriveSetup.exe'))
        with self.assertRaises(lo_drive.LoiTai):
            lo_drive.tai_https('http://dl.google.com/drive-file-stream/GoogleDriveSetup.exe', os.path.join(self.goc, 'x.tai'))
        self.assertFalse(os.path.exists(os.path.join(self.goc, 'x.tai')))


class LoDriveLuong(_NenLoDrive):
    """Bốn ca máy, các lỗi cài, thứ tự giữ tệp, nhận thư mục bàn, kiểm định kỳ, mất Sẵn sàng (contracts/tram-api-lo-drive.md, data-model mục 3)."""

    def test_ca_1_chua_cai_tai_giu_tep_ky_chay_bang_dung_thu_tu(self):
        self.assertTrue(self.ld.co_the_bat_dau(TK))
        g = [x for x in self.may.goi if x[0] in ('tai', 'khoa_tep', 'bam', 'ky', 'chay_quyen', 'dong')]
        self.assertEqual(g, [('tai', lo_drive.URL_CAI), ('khoa_tep',), ('bam',), ('ky',), ('chay_quyen', ('--silent',)), ('bam',), ('dong',)])
        self.assertEqual(self.may.luc_uac['buoc'], 'cho-uac')                                                    # đúng lúc hộp UAC hiện, thẻ nói cách bấm
        self.assertEqual(self.may.luc_uac['dong'][0]['cau'], 'Windows hiện hộp hỏi có cho cài Google Drive không. Thấy dòng Nhà phát hành đã xác minh ghi Google LLC thì bấm Có.')
        self.assertEqual(os.listdir(os.path.join(self.banviec, 'tam')), [])                                       # bộ cài tạm đã xoá
        t = self.tt()
        self.assertEqual((t['buoc'], t['tt'], t['nut']['lenh'], t['thu_lai'], t['dang_chay']), ('cho-dang-nhap', 'dang', 'mo-google-drive', True, False))
        self.assertGreater(self.ld.tt['luc_cai'], 0)
        self.assertEqual([x for x in self.may.goi if x[0] in ('mo_web', 'mo_thu_muc')], [])                       # không tự mở trình duyệt

    def test_ca_2_da_cai_chua_dang_nhap(self):
        self.may.cai, self.may.chay = os.path.join(self.dt, 'GoogleDriveFS.exe'), True
        self.ld.co_the_bat_dau(TK)
        t = self.tt()
        self.assertEqual((t['buoc'], t['nut'], t['dong'][0]['tt']), ('cho-dang-nhap', {'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive'}, 'cho'))
        self.assertEqual(t['dong'][0]['cau'], 'Đăng nhập Google Drive: bấm Đăng nhập bằng trình duyệt rồi đăng nhập Gmail công ty cấp cho bạn.')
        self.assertEqual(self.may.cua_so(), [])                                                                   # không tải, không cài lại, không mở gì
        self.assertGreaterEqual(self.dong.t - 1_000_000, lo_drive.CHO)                                            # đã chờ đủ 10 phút trong lượt

    def test_ca_3_co_goc_chua_thay_thu_muc_ban(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        buoc = []
        self.dong.hook = lambda t: buoc.append(self.ld.tt['buoc'])
        self.ld.co_the_bat_dau(TK)
        self.assertIn('cho-loi-tat', buoc)
        t = self.tt()
        self.assertEqual((t['buoc'], t['tt'], t['nut']['lenh'], t['nut_phu'], t['thu_lai']),
                         ('chua-thay', 'chua-thay', 'mo-trang-ban', lo_drive.NUT_CHON, True))      # B68: Drive đã chạy: lối thoát cuối là tự chọn thư mục
        self.assertIn('Chưa thấy thư mục bàn Cuong trên ổ Google Drive', t['dong'][1]['cau'])
        self.assertEqual(self.may.cua_so(), [])                                                                   # trang thư mục bàn chỉ mở khi người dùng bấm

    def test_ca_4_thu_muc_co_san_san_sang_ngay_khong_cua_so_nao(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        lam = self.ban_theo_ten()
        self.ld.co_the_bat_dau(TK)
        t = self.tt()
        self.assertEqual((t['buoc'], t['tt'], t['nut'], t['noi_lam'], t['theo'], t['thu_lai']),
                         ('san-sang', 'san-sang', {'lenh': 'mo-thu-muc', 'nhan': 'Mở thư mục của tôi'}, lam, 'ten', False))
        self.assertEqual([d['tt'] for d in t['dong']], ['xong', 'xong', 'xong'])
        self.assertIn('Nếu đây không phải thư mục công ty chia sẻ cho bạn, báo người điều hành.', t['dong'][2]['cau'])
        self.assertEqual(self.may.cua_so(), [])
        self.assertEqual(self.dong.so_ngu, 0)                                                                     # không chờ gì
        self.assertGreater(self.ld.tt['luc_san_sang'], 0)
        self.assertEqual(self.ld.lenh('mo-thu-muc', TK), {'ok': True})
        self.assertEqual(self.may.goi[-1], ('mo_thu_muc', lam))

    def test_da_cai_khong_chay_thi_mo_google_drive(self):
        self.may.cai, self.may.drive_tu_chay = 'C:/x/GoogleDriveFS.exe', False
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(self.may.cua_so(), [('mo_drive',)])
        t = self.tt()
        self.assertEqual((t['buoc'], t['nut']['lenh'], t['thu_lai']), ('chua-chay', 'mo-google-drive', True))
        self.assertEqual(t['dong'][0]['cau'], 'Google Drive trên máy chưa chạy. Bấm Mở Google Drive.')

    def test_bo_cai_dang_chay_san_thi_khong_chay_lan_hai(self):
        self.may.bo_cai_chay = 3
        buoc = []
        self.dong.hook = lambda t: buoc.append(self.ld.tt['buoc'])
        self.ld.co_the_bat_dau(TK)
        self.assertIn('dang-cai', buoc)
        self.assertEqual([x for x in self.may.goi if x[0] in ('tai', 'chay_quyen')], [])

    def test_chu_ky_sai_khong_chay_xoa_tep(self):
        self.may.ky_dat = False
        self.ld.co_the_bat_dau(TK)
        self.assertEqual([x[0] for x in self.may.goi if x[0] in ('khoa_tep', 'bam', 'ky', 'chay_quyen', 'dong')], ['khoa_tep', 'bam', 'ky', 'dong'])
        self.assertEqual(os.listdir(os.path.join(self.banviec, 'tam')), [])
        t = self.tt()
        self.assertEqual((t['buoc'], t['thu_lai'], self.ld.tt['loi']), ('loi-cai', True, 'bo-cai-hong'))
        self.assertIn('Tệp cài vừa tải không phải của Google', t['dong'][0]['cau'])
        self.assertEqual([v['ma'] for v in self.ld.van_de()], ['drive-bo-cai-hong'])

    def test_tai_hong_va_chuyen_huong_khong_an_toan(self):
        self.may.loi_tai = 'chuyển hướng không an toàn'
        self.ld.co_the_bat_dau(TK)
        t = self.tt()
        self.assertEqual((t['buoc'], self.ld.tt['loi'], t['thu_lai']), ('loi-cai', 'tai-hong', True))
        self.assertEqual(t['dong'][0]['cau'], 'Chưa tải được bộ cài Google Drive. Kiểm mạng rồi bấm Thử lại.')
        self.assertEqual([x[0] for x in self.may.goi if x[0] in ('khoa_tep', 'ky', 'chay_quyen')], [])
        self.assertEqual([v['ma'] for v in self.ld.van_de()], ['drive-tai-hong'])

    def test_uac_tu_choi_bo_cai_loi_het_gio(self):
        for ma_cai, loi, ma_vd in ((1223, 'can-quan-tri', ['drive-can-quan-tri']), (1603, 'bo-cai-hong', ['drive-bo-cai-hong']), (None, 'het-gio', [])):
            self.may.goi, self.may.ma_cai = [], ma_cai
            self.assertTrue(self.ld.lenh('thu-lai', TK)['ok'])
            t = self.tt()
            self.assertEqual((t['buoc'], self.ld.tt['loi'], t['thu_lai'], t['nut']), ('loi-cai', loi, True, None), ma_cai)
            self.assertEqual([v['ma'] for v in self.ld.van_de()], ma_vd)
            self.assertEqual(os.listdir(os.path.join(self.banviec, 'tam')), [])
        self.assertEqual(t['dong'][0]['cau'], 'Cài Google Drive quá lâu chưa xong. Bấm Thử lại.')
        self.may.ma_cai = 1223
        self.ld.lenh('thu-lai', TK)
        self.assertEqual(self.tt()['dong'][0]['cau'], 'Chưa cài được Google Drive. Hộp của Windows cần người giữ mật khẩu quản lý máy bấm Có. Nhờ người đó, hay báo người điều hành.')

    def test_loi_cai_giu_nguyen_qua_luot_dinh_ky(self):
        self.may.ma_cai = 1223
        self.ld.co_the_bat_dau(TK)
        self.may.goi = []
        for _ in range(3):
            self.dong.t += 400
            self.ld.nhip(lambda: TK)
        self.assertEqual((self.tt()['buoc'], self.ld.tt['loi'], self.may.cua_so()), ('loi-cai', 'can-quan-tri', []))

    def test_luot_dinh_ky_chi_doc(self):
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'thieu-cai')
        self.may.cai = 'x'
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'chua-chay')
        self.may.chay, self.may.goc = True, [self.o]
        self.ld.kiem()
        self.assertEqual((self.tt()['buoc'], self.tt()['nut']['lenh']), ('cho-loi-tat', 'mo-trang-ban'))    # còn dòng hướng dẫn thêm lối tắt
        self.dong.t += lo_drive.CHO
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'chua-thay')                                                   # quá 10 phút: nêu hai việc cần kiểm
        self.assertEqual(self.may.cua_so(), [('mo_drive',)])          # B68: Drive đã cài mà chưa chạy thì lượt kiểm tự bật, một lần; không cài, không mở gì khác
        self.ban_theo_ten()
        self.ld.kiem()                                                    # lối tắt vừa thêm: lượt định kỳ tự chuyển sang Sẵn sàng, không cần bấm
        self.assertEqual((self.tt()['buoc'], self.may.cua_so()), ('san-sang', [('mo_drive',)]))

    def test_kiem_nhanh_sau_khi_bam_nut(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ld.co_the_bat_dau(TK)
        self.ld.nhip()
        self.ban_theo_ten()
        self.dong.t += 15
        self.ld.nhip()
        self.assertEqual(self.tt()['buoc'], 'chua-thay')                 # chưa bấm gì: 15 giây sau chưa kiểm lại (nhịp 5 phút)
        self.assertEqual(self.ld.lenh('mo-trang-ban', TK), {'ok': True})
        self.assertEqual(self.may.goi[-1], ('mo_web', 'https://drive.google.com/drive/folders/' + MA))
        self.dong.t += 11
        self.ld.nhip()
        self.assertEqual(self.tt()['buoc'], 'san-sang')                  # đã bấm: kiểm lại sau chừng mười giây
        self.assertEqual(lo_drive.NHANH, 600)

    def test_theo_ma_truoc_theo_ten_can_du_ba_ngan(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ban_theo_ten(ngan=('1_DangLam',))
        self.ld.kiem()
        t = self.tt()
        self.assertEqual((t['buoc'], t['tt'], t['nut'], t['thu_lai']), ('chua-du-ngan', 'chua-thay', None, True))
        self.assertEqual(t['dong'][2]['cau'], 'Đã thấy thư mục Cuong nhưng bên trong chưa đủ ba thư mục 1_DangLam, 2_ChoDuyet, 3_DaXong. Chờ ít phút; lâu vẫn vậy thì báo người điều hành.')
        self.ban_theo_ma(ngan=())
        self.ld.kiem()
        self.assertEqual(self.tt()['dong'][2]['cau'], 'Đã thấy thư mục bàn nhưng bên trong chưa có thư mục 1_DangLam. Chờ ít phút; lâu vẫn vậy thì báo người điều hành.')
        lam = self.ban_theo_ma()
        self.ban_theo_ten()
        self.ld.kiem()
        t = self.tt()
        self.assertEqual((t['buoc'], t['theo'], t['noi_lam'], t['dong'][2]['cau']), ('san-sang', 'ma', lam, 'Sẵn sàng làm việc.'))

    def test_drive_cua_toi_tieng_viet_va_ma_khac_khong_nhan(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        os.rmdir(os.path.join(self.o, 'My Drive'))
        os.makedirs(os.path.join(self.o, 'Drive của tôi'))
        self.ban_theo_ma(ma=MA2)                                         # lối tắt của thư mục khác: không phải bàn này
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'cho-loi-tat')
        lam = self.ban_theo_ten(drive='Drive của tôi')
        self.ld.kiem()
        self.assertEqual((self.tt()['buoc'], self.tt()['noi_lam']), ('san-sang', lam))

    def test_goc_treo_ma_co_ung_vien_la_chua_kiem_duoc(self):
        treo = os.path.join(self.goc, 'treo')
        su = threading.Event()
        self.addCleanup(su.set)
        that = lo_drive._la_thu_muc

        def la(p):
            if p.startswith(treo):
                su.wait(30)
            return that(p)
        lo_drive._la_thu_muc = la
        self.addCleanup(setattr, lo_drive, '_la_thu_muc', that)
        ld = self.tao(han_goc=0.05)
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [treo, self.o]
        lam = self.ban_theo_ten()
        t0 = time.monotonic()
        ld.kiem()
        self.assertLess(time.monotonic() - t0, 5)
        # spec 021 R-B20-2 mục 3: một gốc quá hạn mà không thấy lặp là lượt chưa kiểm được (gốc treo có thể là chính ổ có thư mục bàn
        # đang lặp): chưa lên Sẵn sàng; ổ hết treo thì lượt sau lên
        self.assertNotEqual(ld.trang_thai(TK)['buoc'], 'san-sang')
        su.set()
        ld.kiem()
        self.assertEqual((ld.trang_thai(TK)['buoc'], ld.trang_thai(TK)['noi_lam']), ('san-sang', lam))
        self.assertEqual(lo_drive.HAN_GOC, 2)

    def test_mat_san_sang_chi_sau_hai_luot_va_ba_phut(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ban_theo_ten()
        self.ld.co_the_bat_dau(TK)
        shutil.rmtree(os.path.join(self.o, 'My Drive', 'Cuong'))
        for _ in range(3):                                               # chưa qua ba phút từ lúc Trạm mở: chưa báo mất
            self.dong.t += 30
            self.ld.kiem()
            self.assertEqual(self.tt()['buoc'], 'san-sang')
        self.dong.t += 200
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'san-sang')                  # mới một lượt liên tiếp không thấy
        self.ld.kiem()
        t = self.tt()
        self.assertEqual((t['buoc'], t['nut']['lenh']), ('cho-loi-tat', 'mo-trang-ban'))              # về đúng bước thiếu, có nút của bước đó
        self.assertEqual(self.may.cua_so(), [])

    def test_mat_san_sang_khong_tu_bat_dau_luot_chay(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ban_theo_ten()
        self.ld.co_the_bat_dau(TK)
        self.may.cai, self.may.chay, self.may.goc = '', False, []        # Drive for desktop bị gỡ
        shutil.rmtree(os.path.join(self.o, 'My Drive', 'Cuong'))
        self.dong.t += 400
        self.ld.kiem()
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'thieu-cai')
        self.may.goi = []
        ld = self.tao()                                                   # Trạm mở lại: chưa tự bắt đầu lần nào, nhưng máy đã từng Sẵn sàng
        self.dong.t += 400
        ld.kiem()
        self.assertFalse(ld.co_the_bat_dau(TK))
        ld.nhip(lambda: TK)
        t = ld.trang_thai(TK)
        self.assertEqual((t['buoc'], t['thu_lai']), ('thieu-cai', True))
        self.assertEqual(self.may.cua_so(), [])                           # không tải, không UAC, không mở cửa sổ nào
        self.assertTrue(ld.lenh('thu-lai', TK)['ok'])                     # người dùng bấm Thử lại thì mới cài
        self.assertIn(('tai', lo_drive.URL_CAI), self.may.goi)

    def test_ngoai_luot_ma_con_thieu_buoc_cai_thi_co_thu_lai(self):
        self.may.tai_xong = lambda: self.phien.__setitem__(0, None)       # đăng xuất giữa lúc tải
        self.ld.co_the_bat_dau(TK)
        self.assertEqual([x[0] for x in self.may.goi if x[0] in ('ky', 'chay_quyen')], [])   # bước tải làm cho xong, không vào bước mới
        self.assertEqual(os.listdir(os.path.join(self.banviec, 'tam')), [])
        self.phien[0] = TK                                                # đăng nhập lại: mã này đã tự bắt đầu một lần
        self.assertFalse(self.ld.co_the_bat_dau(TK))
        t = self.tt()
        self.assertEqual((t['buoc'], t['tt'], t['thu_lai'], t['dang_chay']), ('thieu-cai', 'chua', True, False))
        self.assertEqual(t['dong'][0]['cau'], 'Chưa cài xong Google Drive trên máy này. Bấm Thử lại để Bàn Việc cài tiếp.')
        ld = self.tao(may=MayGia(self.dt))                                # lượt dừng vì lỗi bất ngờ
        ld.may.ld = ld
        ld.may.khoa_tep = lambda p: (_ for _ in ()).throw(RuntimeError('lỗi bất ngờ'))
        ld.lenh('thu-lai', TK)
        self.assertEqual((ld.trang_thai(TK)['buoc'], ld.trang_thai(TK)['thu_lai']), ('thieu-cai', True))
        for b in DANG:                                                    # tiến độ còn ghi một bước "đang" mà không còn lượt nào chạy
            ld.tt['buoc'] = b
            self.assertEqual((ld.trang_thai(TK)['buoc'], ld.trang_thai(TK)['thu_lai']), ('thieu-cai', True), b)

    def test_moi_trang_thai_deu_co_nut_hay_thu_lai_hay_dang_chay(self):
        self.may.goc = [self.o]
        self.ban_theo_ten()
        self.ld.co_the_bat_dau(TK)
        for b in BANG:
            for loi in ('', 'can-quan-tri', 'tai-hong', 'bo-cai-hong', 'het-gio'):
                for dang_chay in (False, True):
                    for theo in ('ma', 'ten'):
                        if b == 'loi-cai' and not loi:
                            continue
                        self.ld.tt.update(buoc=b, loi=loi if b == 'loi-cai' else '')
                        self.ld.dang_chay = dang_chay
                        self.ld.ban = dict(self.ld.ban or {}, theo=theo)
                        t = self.tt()
                        self.assertTrue(t['nut'] or t['thu_lai'] or t['dang_chay'], (b, loi, dang_chay))
                        self.assertEqual(len(t['dong']), 3)
                        self.assertEqual([d['ten'] for d in t['dong']], ['Google Drive trên máy', 'Thư mục bàn trong Drive của tôi', 'Thư mục bàn trên máy'])
                        self.assertIn(t['tt'], ('chua', 'dang', 'chua-thay', 'san-sang'))
                        for d in t['dong']:
                            self.assertIn(d['tt'], ('xong', 'dang', 'cho', 'loi', 'chua'))
                            self.assertNotIn(self.goc, d['cau'])
                            self.assertNotIn(MA, d['cau'])
                            self.assertNotRegex(d['cau'], r'[A-Za-z]:\\|\\\\|/tmp|Traceback|Error')
                        if t['buoc'] != 'san-sang':
                            self.assertEqual((t['noi_lam'], t['theo']), ('', ''))
        self.ld.dang_chay = False

    def test_mot_luot_mot_luc(self):
        self.ld.dang_chay = True
        self.assertFalse(self.ld.co_the_bat_dau(TK))
        self.assertIn('loi', self.ld.lenh('thu-lai', TK))
        self.ld.dang_chay = False

    def test_van_de_chua_thay_ban_sau_mot_ngay_chi_ma_va_so(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ld.kiem()
        self.assertEqual(self.ld.van_de(), [])
        self.dong.t += 86401
        self.ld.kiem()
        vd = self.ld.van_de()
        self.assertEqual([(v['ma'], v['so']) for v in vd], [('drive-chua-thay-ban', 1)])
        self.assertEqual(set(vd[0]), {'ma', 'text', 'lam', 'so', 'ten'})
        self.assertEqual((vd[0]['text'], vd[0]['lam']), suc_khoe_bv().LOI['drive-chua-thay-ban'])
        self.assertEqual(suc_khoe_bv().ma_gui(vd), [{'ma': 'drive-chua-thay-ban', 'so': 1}])
        self.assertNotIn(self.goc, json.dumps(suc_khoe_bv().ma_gui(vd)))
        self.ban_theo_ten()
        self.ld.kiem()
        self.assertEqual(self.ld.van_de(), [])

    def test_khong_ghi_gi_vao_thu_muc_lam_viec_va_hop_thu(self):
        def chup():
            return sorted((os.path.relpath(os.path.join(g, f), self.nha), os.path.getmtime(os.path.join(g, f)), os.path.getsize(os.path.join(g, f)))
                          for g, _ds, fs in os.walk(self.nha) for f in fs)
        truoc = chup()
        self.may.goc = [self.o]
        self.ld.co_the_bat_dau(TK)
        self.ban_theo_ten()
        for lenh in ('mo-trang-ban', 'mo-google-drive', 'thu-lai', 'mo-thu-muc', 'la'):
            self.ld.lenh(lenh, TK)
        self.dong.t += 400
        self.ld.nhip(lambda: TK)
        self.ld.van_de()
        self.assertEqual(self.tt()['buoc'], 'san-sang')
        self.assertEqual(chup(), truoc)
        self.assertTrue(os.path.isfile(os.path.join(self.banviec, 'lo-drive.json')))     # tiến độ nằm ngoài thư mục làm việc

    def test_tien_do_luu_dung_truong_tep_hong_coi_nhu_trong(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ban_theo_ten()
        self.ld.co_the_bat_dau(TK)
        with open(os.path.join(self.banviec, 'lo-drive.json'), encoding='utf-8') as f:
            j = json.load(f)
        self.assertEqual(set(j), {'v', 'ma', 'buoc', 'loi', 'luc_cai', 'luc_san_sang', 'luc_co_o', 'loi_tat', 'luc', 'tk_ok', 'thu_bo', 'tu_chon'})   # B46 phần B: tk_ok chỉ số tài khoản; B63: thu_bo là mã thư mục; B68: tu_chon
        self.assertEqual(j['tk_ok'], [])
        self.assertEqual((j['v'], j['ma'], j['buoc']), (1, MA, 'san-sang'))
        self.assertNotIn('Gmail', json.dumps(j))
        viet(os.path.join(self.banviec, 'lo-drive.json'), '{hong')
        ld = self.tao()
        ld.kiem()
        self.assertEqual(ld.trang_thai(TK)['buoc'], 'san-sang')             # kiểm thực tế vẫn đúng

    def test_doi_ma_thi_bat_dau_lai(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.assertTrue(self.ld.co_the_bat_dau(TK))
        self.assertFalse(self.ld.co_the_bat_dau(TK))                       # mỗi mã chỉ tự bắt đầu một lần
        self.ban_nay({'ma': MA2, 'ten': 'Cuong'})
        self.assertTrue(self.ld.co_the_bat_dau(TK))
        self.assertEqual(self.ld.tt['ma'], MA2)


class LoDriveLoiTat(_NenLoDrive):
    """Lối tắt Desktop "Thư mục của tôi" (research R12, sửa vòng 1 NS5: tệp .lnk qua Windows): tạo khi chưa có, sửa chỉ bản Trạm ghi,
    khác thì để nguyên, không bao giờ xoá."""

    def setUp(self):
        super().setUp()
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.assertEqual(lo_drive.LOI_TAT, 'Thư mục của tôi.lnk')
        self.p = os.path.join(self.dt, lo_drive.LOI_TAT)
        self.gui = os.path.join(self.dt, 'Gửi lên máy chủ.url')
        viet(self.gui, '[InternetShortcut]\nURL=file:///C:/BanViec/Gui-len\n')

    def doc(self):
        with open(self.p, encoding='utf-8') as f:
            return f.read()

    def test_tao_sua_de_nguyen_khong_xoa(self):
        lam = self.ban_theo_ten()
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(self.doc(), lam)
        self.assertEqual(self.ld.tt['loi_tat'], lam)
        lam2 = self.ban_theo_ma()                                          # đường dẫn đổi (nay nhận theo mã): bản Trạm ghi thì sửa
        self.ld.kiem()
        self.assertEqual(self.doc(), lam2)
        viet(self.p, 'D:\\cua-toi')                                         # người dùng tự sửa: để nguyên
        shutil.rmtree(os.path.join(self.o, '.shortcut-targets-by-id'))
        self.ld.kiem()
        self.assertEqual(self.doc(), 'D:\\cua-toi')
        shutil.rmtree(os.path.join(self.o, 'My Drive', 'Cuong'))           # mất Sẵn sàng: không xoá lối tắt
        self.dong.t += 400
        self.ld.kiem()
        self.ld.kiem()
        self.assertNotEqual(self.tt()['buoc'], 'san-sang')
        self.assertTrue(os.path.isfile(self.p))
        with open(self.gui, encoding='utf-8') as f:
            self.assertEqual(f.read(), '[InternetShortcut]\nURL=file:///C:/BanViec/Gui-len\n')   # lối tắt Gửi lên máy chủ không đụng

    def test_chua_san_sang_thi_khong_tao(self):
        self.ld.co_the_bat_dau(TK)
        self.assertFalse(os.path.exists(self.p))


def suc_khoe_bv():
    import suc_khoe
    return suc_khoe


class LoDriveSucKhoe(unittest.TestCase):
    """Bốn mã vấn đề mới có lời cho người dùng (contracts/ma-van-de.md); Bàn Việc 63 có một dòng thay đổi."""

    def test_bon_ma_loi(self):
        sk = suc_khoe_bv()
        self.assertEqual(sk.LOI['drive-can-quan-tri'], ('Chưa cài được Google Drive: Windows cần người giữ mật khẩu quản lý máy bấm Có.',
                                                         'Nhờ người đó ngồi cạnh, rồi bấm Thử lại ở màn Chuẩn bị máy.'))
        self.assertEqual(sk.LOI['drive-tai-hong'], ('Chưa tải được bộ cài Google Drive.', 'Kiểm mạng của máy rồi bấm Thử lại.'))
        self.assertEqual(sk.LOI['drive-bo-cai-hong'], ('Tệp cài Google Drive vừa tải không phải của Google, hoặc cài bị lỗi.', 'Bấm Thử lại. Vẫn vậy thì báo người điều hành.'))
        self.assertEqual(sk.LOI['drive-chua-thay-ban'], ('Google Drive trên máy chưa có thư mục bàn của bạn.',
                                                          'Bấm Mở trang thư mục bàn và thêm lối tắt; kiểm Google Drive trên máy đang dùng Gmail công ty cấp.'))
        self.assertFalse({'drive-can-quan-tri', 'drive-tai-hong', 'drive-bo-cai-hong', 'drive-chua-thay-ban'} & sk.CHI_MAY)

    def test_phien_ban_63(self):
        self.assertGreaterEqual(tram.PHIEN_BAN, 63)
        self.assertEqual(tram.THAY_DOI[63], ['Bàn Việc tự cài Google Drive, mở trang thư mục bàn để bạn thêm lối tắt, và báo khi máy sẵn sàng làm việc.'])


class LoDriveTrang(_NenLoDrive):
    """Trạm phục vụ lo_drive trong /api/state và POST /api/lo-drive; bốn đường tự bắt đầu (contracts/tram-api-lo-drive.md mục 1, 4, 5)."""

    def setUp(self):
        super().setUp()
        self.may.cai, self.may.chay = 'x', True                               # đã cài, chưa đăng nhập: lượt chạy chờ rồi dừng ở cho-dang-nhap
        self.so = []
        cu_chay = self.ld._luot
        self.ld._luot = lambda *a, **k: (self.so.append(1), cu_chay(*a, **k))[1]
        cu = dict(giao_dien.S)
        giao_dien.S.update(thu_muc=self.nha, chung='', tac_nhan=[], luong=[], ten='Cuong', ban_moi=False, lo_drive=self.ld)
        self.tk = [None]
        self.doi = [False]
        cu_k = (khoa.phien, khoa.phai_doi, khoa.dang_nhap, khoa.doi_mat_khau)
        khoa.phien = lambda thu_muc, ma, now=None: self.tk[0] if ma == 'phien-thu' else None
        khoa.phai_doi = lambda thu_muc, ma, now=None: self.doi[0] and ma == 'phien-thu'
        khoa.dang_nhap = lambda thu_muc, mk, now=None: (('phien-thu', '') if mk == 'dung' else ('', 'Mật khẩu không đúng.'))
        khoa.doi_mat_khau = lambda thu_muc, ma, ten, mk, now=None: (self.doi.__setitem__(0, False), self.tk.__setitem__(0, TK), '')[2]
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()

        def don():
            sv.shutdown()
            sv.server_close()
            giao_dien.S.clear()
            giao_dien.S.update(cu)
            khoa.phien, khoa.phai_doi, khoa.dang_nhap, khoa.doi_mat_khau = cu_k
        self.addCleanup(don)
        self.goc_web = 'http://127.0.0.1:%d' % sv.server_address[1]

    def goi(self, duong, body=None, cookie='banviec=phien-thu'):
        h = {'X-Tram': '1', 'Content-Type': 'application/json', 'Cookie': cookie}
        rq = urllib.request.Request(self.goc_web + duong, data=None if body is None else json.dumps(body).encode('utf-8'), headers=h,
                                    method='GET' if body is None else 'POST')
        try:
            with urllib.request.urlopen(rq, timeout=20) as r:
                return r.status, json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode('utf-8') or '{}')

    def test_trang_dang_cho_thi_tu_kiem_lai(self):
        """B53: màn Chuẩn bị máy đang mở (trang hỏi /api/state, bước Drive chưa xong) thì lượt kiểm chỉ đọc chạy theo nhịp nhanh: người dùng không phải bấm
        Kiểm tra lại. Hỏi dày không đẩy lùi lượt kiểm; chờ quá NHANH giây thì kiểm thưa lại; chưa có phiên hay bước đã xong thì không kéo gần."""
        ld, D = self.ld, lo_drive
        ld._kiem_toi = self.dong.t + D.DINH_KY
        self.goi('/api/state')                                                  # chưa đăng nhập Bàn Việc: không đụng
        self.assertEqual(ld._kiem_toi, self.dong.t + D.DINH_KY)
        self.tk[0] = TK
        self.assertEqual(self.goi('/api/state')[1]['tram']['lo_drive']['buoc'], 'cho-dang-nhap')
        ld.nhanh_den = 0                                                        # lượt chạy vừa rồi tự bật kiểm nhanh: tắt để chỉ đo phần của trang
        t0 = self.dong.t
        ld._kiem_toi = t0 + D.DINH_KY
        self.goi('/api/state')
        self.assertEqual(ld._kiem_toi, t0 + D.NHIP_TRANG)                       # B63: 3 giây một lần
        self.dong.t += 2
        self.goi('/api/state')
        self.assertEqual(ld._kiem_toi, t0 + D.NHIP_TRANG)                       # hỏi dày không đẩy lùi
        so = []
        cu = ld.kiem
        ld.kiem = lambda *a, **k: (so.append(self.dong.t), cu(*a, **k))[1]
        self.dong.t = t0 + D.NHIP
        ld.nhip()
        self.assertEqual(so, [t0 + D.NHIP])                                     # tới giờ thì kiểm, chỉ đọc (không mở lượt cài)
        self.assertEqual(len(self.so), 1)
        while self.dong.t < t0 + D.NHANH + 5:                                   # trang vẫn mở và hỏi đều: chờ đã lâu thì thưa lại
            self.dong.t += 50
            ld.cho_trang()
        ld._kiem_toi = self.dong.t + D.DINH_KY
        self.goi('/api/state')
        self.assertEqual(ld._kiem_toi, self.dong.t + D.CHO_TRANG_THUA)
        self.dong.t += 3 * D.CHO_TRANG_THUA                                     # trang đóng một lúc rồi mở lại: đợt chờ mới, lại nhanh
        ld._kiem_toi = self.dong.t + D.DINH_KY
        self.goi('/api/state')
        self.assertEqual(ld._kiem_toi, self.dong.t + D.NHIP_TRANG)
        ld.xong = lambda tk: True                                               # bước Drive đã xong: thôi kéo gần
        ld._kiem_toi = self.dong.t + D.DINH_KY
        self.goi('/api/state')
        self.assertEqual(ld._kiem_toi, self.dong.t + D.DINH_KY)

    def test_chua_dang_nhap_khong_co_lo_drive_va_401(self):
        code, s = self.goi('/api/state')
        self.assertEqual(code, 200)
        self.assertNotIn('lo_drive', s['tram'])
        self.assertEqual(self.goi('/api/lo-drive', {'lenh': 'thu-lai'})[0], 401)
        self.doi[0], self.tk[0] = True, None                                   # phiên còn phải đổi mật khẩu: vẫn khoá
        self.assertNotIn('lo_drive', self.goi('/api/state')[1]['tram'])
        self.assertEqual(self.goi('/api/lo-drive', {'lenh': 'mo-trang-ban'})[0], 401)
        self.assertEqual((self.so, self.may.cua_so()), ([], []))

    def test_duong_2_phuc_vu_state_cho_phien_hop_le_mot_lan_moi_ma(self):
        self.tk[0] = TK
        s = self.goi('/api/state')[1]
        self.assertEqual(len(self.so), 1)
        self.assertEqual((s['tram']['lo_drive']['buoc'], s['tram']['lo_drive']['dang_chay']), ('cho-dang-nhap', False))
        self.goi('/api/state')
        self.goi('/api/state')
        self.assertEqual(len(self.so), 1)
        lo = self.goi('/api/state')[1]['tram']['lo_drive']
        self.assertEqual(set(lo), {'tt', 'buoc', 'dang_chay', 'dong', 'nut', 'nut_phu', 'thu_lai', 'ten_ban', 'noi_lam', 'theo',
                                   'ho_ten', 'gmail', 'gmail_loi', 'thieu_ho_ten', 'thay', 'ly_do', 'ly_nut', 'ly_nut_phu', 'mot_buoc'})     # B68: câu lý do; B69: thẻ một lần bấm
        self.assertEqual((lo['buoc'], lo['ten_ban']), ('cho-dang-nhap', 'Cuong'))
        self.ban_nay({'ma': MA2, 'ten': 'Cuong'})
        self.goi('/api/state')
        self.assertEqual(len(self.so), 2)
        self.ban_nay(giao_dien='')
        self.assertIsNone(self.goi('/api/state')[1]['tram']['lo_drive'])

    def test_duong_1_dang_nhap_va_doi_mat_khau(self):
        self.tk[0] = TK
        self.assertEqual(self.goi('/api/dang-nhap', {'mat_khau': 'sai'}, cookie='')[1], {'loi': 'Mật khẩu không đúng.'})
        self.assertEqual(self.so, [])
        self.assertEqual(self.goi('/api/dang-nhap', {'mat_khau': 'dung'}, cookie='')[1], {'ok': True, 'doi': False})
        self.assertEqual(len(self.so), 1)
        ld = self.tao()                                                        # lần chạy Trạm khác: đặt mật khẩu mới cũng bắt đầu
        so = []
        cu = ld._luot
        ld._luot = lambda *a, **k: (so.append(1), cu(*a, **k))[1]
        giao_dien.S['lo_drive'] = ld
        self.tk[0], self.doi[0] = None, True
        self.assertEqual(self.goi('/api/dang-nhap', {'mat_khau': 'dung'}, cookie='')[1], {'ok': True, 'doi': True})
        self.assertEqual(so, [])                                               # còn phải đổi mật khẩu: chưa
        self.assertEqual(self.goi('/api/doi-mat-khau', {'ten': 'Cường', 'mat_khau': 'mat-khau-moi-1'})[1], {'ok': True})
        self.assertEqual(len(so), 1)

    def test_duong_3_khoa_ve_sau_khi_co_phien(self):
        self.ban_nay(bo_khoa=True)
        self.ld.nhip(lambda: TK)
        self.assertEqual(self.so, [])
        self.ban_nay()                                                         # máy chủ vừa gửi mã thư mục bàn
        self.dong.t += lo_drive.DINH_KY + 1
        self.ld.nhip(lambda: None)                                             # không còn phiên nào: chỉ kiểm, không bắt đầu
        self.assertEqual(self.so, [])
        self.dong.t += lo_drive.DINH_KY + 1
        self.ld.nhip(lambda: TK)
        self.assertEqual(len(self.so), 1)

    def test_duong_4_thu_lai_luon_bat_dau(self):
        self.tk[0] = TK
        self.goi('/api/state')
        self.assertEqual(self.goi('/api/lo-drive', {'lenh': 'thu-lai'}), (200, {'ok': True}))
        self.assertEqual(len(self.so), 2)

    def test_chi_bon_lenh_bo_truong_la_loi_khong_duong_dan(self):
        self.tk[0] = TK
        self.goi('/api/state')
        self.assertEqual(self.goi('/api/lo-drive', {'lenh': 'mo-trang-ban', 'url': 'https://trang-la.example/', 'ma': 'xxxxxxxxxxxxxxxx'}), (200, {'ok': True}))
        self.assertEqual([g for g in self.may.goi if g[0] == 'mo_web'], [('mo_web', 'https://drive.google.com/drive/folders/' + MA)])
        self.assertEqual(self.goi('/api/lo-drive', {'lenh': 'mo-google-drive', 'duong': 'C:\\Windows\\System32\\cmd.exe'}), (200, {'ok': True}))
        self.assertEqual([g for g in self.may.goi if g[0] == 'mo_drive'], [('mo_drive',)])
        for lenh in ('mo-thu-muc', 'xoa', '', None, 5, ['thu-lai'], 'thu-lai ', 'cai'):
            code, j = self.goi('/api/lo-drive', {'lenh': lenh, 'duong': self.goc})
            self.assertEqual((code, set(j)), (200, {'loi'}), lenh)
            self.assertNotIn(self.goc, j['loi'])
            self.assertNotRegex(j['loi'], r'[A-Za-z]:\\|Traceback|Error')
        self.assertEqual([g for g in self.may.goi if g[0] == 'mo_thu_muc'], [])
        nk = ' '.join(x[2] for x in giao_dien.NHAT)
        self.assertNotIn(MA, nk)
        self.assertNotIn(self.goc, nk)
        self.assertNotIn('C:\\Windows', nk)

    def test_khoi_dong_dung_lo_drive_va_gop_van_de(self):
        import khoi_dong
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        ld = khoi_dong.bat_lo_drive(self.nha, may=self.may, vong=False, goc=self.banviec, gio=self.dong.gio, ngu=self.dong.ngu)
        self.assertIs(giao_dien.S['lo_drive'], ld)
        self.assertIsInstance(ld, lo_drive.LoDrive)
        ld.tt.update(buoc='loi-cai', loi='can-quan-tri')
        vd = khoi_dong.gop_van_de([{'ma': 'o-day', 'text': 'a', 'lam': 'b', 'so': 1, 'ten': []}])
        self.assertEqual([v['ma'] for v in vd], ['o-day', 'drive-can-quan-tri'])
        self.assertEqual(suc_khoe_bv().ma_gui(vd), [{'ma': 'o-day', 'so': 1}, {'ma': 'drive-can-quan-tri', 'so': 1}])
        cu_doc = khoa.doc                                                     # sửa vòng 1 NS6: bàn kế toán (theo tài khoản trên máy) không kể mã nào
        khoa.doc = lambda thu_muc: {'luc': 1, 'quyen': ['ke-toan']}
        self.addCleanup(setattr, khoa, 'doc', cu_doc)
        self.assertEqual([v['ma'] for v in khoi_dong.gop_van_de([])], [])
        khoa.doc = cu_doc
        giao_dien.S['lo_drive'] = None
        self.assertEqual([v['ma'] for v in khoi_dong.gop_van_de([])], [])

    def test_phien_hop_le_chi_doc(self):
        cu = dict(khoa.PHIEN)
        self.addCleanup(lambda: (khoa.PHIEN.clear(), khoa.PHIEN.update(cu)))
        cu_doc = khoa.doc
        khoa.doc = lambda thu_muc: {'luc': 7, 'quyen': []}
        self.addCleanup(setattr, khoa, 'doc', cu_doc)
        khoa.PHIEN.clear()
        self.assertIsNone(giao_dien.phien_hop_le())
        khoa.PHIEN['a'] = {'luc': time.time(), 'tk': 7, 'doi': True}
        self.assertIsNone(giao_dien.phien_hop_le())                           # còn phải đổi mật khẩu
        khoa.PHIEN['b'] = {'luc': time.time() - khoa.HET_PHIEN - 5, 'tk': 7, 'doi': False}
        self.assertIsNone(giao_dien.phien_hop_le())                           # đã hết hạn
        luc = time.time() - 100
        khoa.PHIEN['c'] = {'luc': luc, 'tk': 7, 'doi': False}
        self.assertEqual(giao_dien.phien_hop_le(), {'luc': 7, 'quyen': []})
        self.assertEqual(khoa.PHIEN['c']['luc'], luc)                         # vòng nền không gia hạn phiên
        khoa.PHIEN['c']['tk'] = 6                                             # tài khoản đã đổi trên máy chủ
        self.assertIsNone(giao_dien.phien_hop_le())


TEP_KY = ('gh', 'node', 'git-lfs', 'uv', 'rclone', 'code')


def _tep_ky_hop_le(may, d):
    """Một tệp chạy có chữ ký Authenticode nhúng (không theo catalog), chạy được một mình với --version: chép vào d. (đường dẫn, tên) hoặc (None, lý do)."""
    da = []
    for ten in TEP_KY + (sys.executable,):
        p = shutil.which(ten) if not os.path.isabs(ten) else ten
        if not p or not os.path.isfile(p) or os.path.getsize(p) > 200 * 1024 * 1024:
            continue
        q = os.path.join(d, 'thu-%d-%s' % (len(da), os.path.basename(p)))
        shutil.copyfile(p, q)
        da.append(os.path.basename(p))
        try:
            s, _n = may.chu_ky(q)
            ok = s == 'Valid' and subprocess.run([q, '--version'], capture_output=True, timeout=30).returncode == 0
        except Exception:
            ok = False
        if ok:
            return q, os.path.basename(p)
    return None, 'không có tệp chạy có chữ ký nhúng chạy được một mình (đã thử: %s)' % (', '.join(da) or 'không có')


@unittest.skipUnless(os.name == 'nt', 'chỉ chạy trên Windows thật')
class LoDriveWindows(unittest.TestCase):
    """Phần chỉ kiểm được trên Windows thật: tay cầm chỉ chia sẻ đọc chặn tráo tệp; vẫn kiểm chữ ký và chạy được tệp đang giữ; thư mục hệ thống."""

    def setUp(self):
        if lo_drive is None:
            self.fail('chưa có tram/lo_drive.py')
        self.d = tempfile.mkdtemp(prefix='lo-drive-win-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.d, True)
        self.may = lo_drive.MayWindows()

    def test_tay_cam_chi_doc_chan_ghi_xoa_doi_ten(self):
        p, q = os.path.join(self.d, 'bo-cai.exe'), os.path.join(self.d, 'gia.exe')
        for x, b in ((p, b'that' * 1000), (q, b'gia')):
            with open(x, 'wb') as f:
                f.write(b)
        h = self.may.khoa_tep(p)
        try:
            with self.assertRaises(OSError):
                os.replace(q, p)
            with self.assertRaises(OSError):
                os.remove(p)
            with self.assertRaises(OSError):
                open(p, 'r+b').close()
            with self.assertRaises(OSError):
                os.rename(p, p + '.khac')
            with open(p, 'rb') as f:                                             # đọc thì vẫn được
                self.assertEqual(f.read(4), b'that')
            self.assertEqual(h.bam(), hashlib.sha256(b'that' * 1000).hexdigest())
            self.assertEqual(h.bam(), hashlib.sha256(b'that' * 1000).hexdigest())   # băm lại qua chính tay cầm
        finally:
            h.dong()
        os.remove(p)

    def test_powershell_tasklist_trong_thu_muc_he_thong(self):
        ht = lo_drive.thu_muc_he_thong()
        self.assertTrue(os.path.isabs(ht) and os.path.isdir(ht))
        for ten, cuoi in (('powershell', os.path.join('WindowsPowerShell', 'v1.0', 'powershell.exe')), ('tasklist', 'tasklist.exe')):
            p = lo_drive.duong_he_thong(ten)
            self.assertEqual(os.path.normcase(p), os.path.normcase(os.path.join(ht, cuoi)))
            self.assertTrue(os.path.isfile(p), p)
        self.assertTrue(self.may.dang_chay(os.path.basename(sys.executable)))
        self.assertFalse(self.may.dang_chay('khong-co-tien-trinh-nay-0815.exe'))

    def test_dang_giu_tay_cam_van_kiem_chu_ky_va_chay_duoc(self):
        p, ten = _tep_ky_hop_le(self.may, self.d)
        if not p:
            self.skipTest('CHƯA XÁC MINH: ' + ten)
        h = self.may.khoa_tep(p)
        try:
            with self.assertRaises(OSError):
                os.remove(p)
            self.assertEqual(self.may.chu_ky(p)[0], 'Valid', ten)                  # PowerShell đọc được tệp đang bị giữ chỉ chia sẻ đọc
            r = subprocess.run([p, '--version'], capture_output=True, timeout=30)   # trình nạp của Windows chạy được tệp đó (không nâng quyền)
            self.assertEqual(r.returncode, 0, ten)
        finally:
            h.dong()
        print('LoDriveWindows: đã kiểm giữ tay cầm + chữ ký + chạy trên tệp %s' % ten, file=sys.stderr)


class LoDriveSuaVong1(_NenLoDrive):
    """Sửa vòng 1 của review W2 (review-w2-vong-1.md): C1 tệp chạy nâng quyền phải đúng tệp đang giữ; NS1 dòng dặn UAC kịp hiện;
    NS2 tên bộ cài; NS3 thư mục bàn có sẵn thì không cài; NS4 lỗi lối tắt không chặn; NS5 lối tắt qua máy; NS6 chỉ làm khi đủ FR-001."""

    def tam(self):
        return os.path.join(os.path.realpath(self.banviec), 'tam')

    def cung(self, a, b):
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))

    def test_c1_banviec_hay_tam_la_diem_noi_thi_khong_tai_khong_chay(self):
        for noi in (self.banviec, self.tam()):
            self.may.goi = []
            that = lo_drive.la_diem_noi
            lo_drive.la_diem_noi = lambda p, noi=noi: self.cung(p, noi)
            try:
                self.assertTrue(self.ld.lenh('thu-lai', TK)['ok'])
            finally:
                lo_drive.la_diem_noi = that
            self.assertEqual([g for g in self.may.goi if g[0] in ('tai', 'khoa_tep', 'ky', 'chay_quyen')], [], noi)
            self.assertEqual((self.tt()['buoc'], self.ld.tt['loi']), ('loi-cai', 'bo-cai-hong'))
            self.assertEqual([v['ma'] for v in self.ld.van_de()], ['drive-bo-cai-hong'])

    def test_c1_duong_cuoi_cua_tay_cam_khac_thi_khong_ky_khong_chay(self):
        self.may.duong_tay_cam = os.path.join(self.goc, 'cho-khac', 'GoogleDriveSetup.exe')
        self.ld.co_the_bat_dau(TK)
        self.assertEqual([g[0] for g in self.may.goi if g[0] in ('khoa_tep', 'duong', 'ky', 'chay_quyen', 'dong')], ['khoa_tep', 'duong', 'dong'])
        self.assertEqual((self.tt()['buoc'], self.ld.tt['loi']), ('loi-cai', 'bo-cai-hong'))
        self.assertEqual(os.listdir(self.tam()), [])

    def test_c1_ky_va_chay_dung_duong_da_xac_nhan(self):
        self.may.duong_tay_cam = '\\\\?\\' + os.path.join(self.tam(), 'GoogleDriveSetup.exe')     # dạng GetFinalPathNameByHandleW trả về
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(self.may.p_ky, os.path.join(self.tam(), 'GoogleDriveSetup.exe'))
        self.assertEqual(self.may.p_uac, self.may.p_ky)
        self.assertEqual(self.ld.tt['loi'], '')

    def test_la_diem_noi(self):
        d = os.path.join(self.goc, 'that')
        os.makedirs(d)
        self.assertFalse(lo_drive.la_diem_noi(d))
        self.assertFalse(lo_drive.la_diem_noi(os.path.join(self.goc, 'chua-co')))
        noi = os.path.join(self.goc, 'noi')
        try:
            os.symlink(d, noi, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('máy này không cho tạo symlink (Windows: bài junction ở LoDriveWindowsSua)')
        self.assertTrue(lo_drive.la_diem_noi(noi))

    def test_ns1_giu_cho_uac_toi_khi_trang_da_lay(self):
        self.ld.co_the_bat_dau(TK)                                            # trang không hỏi: chờ đủ hạn rồi mới hiện hộp UAC
        self.assertGreaterEqual(self.may.t_uac - self.may.t_tai, lo_drive.CHO_UAC)
        self.assertEqual(lo_drive.CHO_UAC, 10)
        for tk, du in ((None, True), (TK, False)):                            # trang chưa đăng nhập hỏi thì không tính
            self.may = MayGia(self.dt)
            self.may.dong_ho = self.dong
            ld = self.ld = self.tao()
            self.dong.hook = lambda t, tk=tk, ld=ld: ld.trang_thai(tk) if ld.tt['buoc'] == 'cho-uac' else None
            ld.lenh('thu-lai', TK)
            self.dong.hook = None
            self.assertEqual(self.may.t_uac - self.may.t_tai >= lo_drive.CHO_UAC, du, tk)
            self.assertEqual(self.may.luc_uac['buoc'], 'cho-uac')

    def test_ns2_bo_cai_mang_ten_tasklist_hoi(self):
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(os.path.basename(self.may.p_uac), 'GoogleDriveSetup.exe')
        self.assertIn(('dang_chay', os.path.basename(self.may.p_uac)), self.may.goi)
        self.assertTrue(self.cung(os.path.dirname(self.may.p_uac), self.tam()))

    def test_ns3_thu_muc_ban_co_san_thi_khong_cai(self):
        self.may.goc = [self.o]                                               # không tìm thấy GoogleDriveFS.exe nhưng thư mục bàn đã có
        for dung in (lambda: self.ban_theo_ten(), lambda: self.ban_theo_ma()):
            shutil.rmtree(os.path.join(self.o, 'My Drive'))
            os.makedirs(os.path.join(self.o, 'My Drive'))
            shutil.rmtree(os.path.join(self.o, '.shortcut-targets-by-id'), True)
            lam = dung()
            self.may.goi = []
            self.ld.lenh('thu-lai', TK)
            self.assertEqual((self.tt()['buoc'], self.tt()['noi_lam']), ('san-sang', lam))
            self.assertEqual(self.may.cua_so(), [])

    def test_ns4_loi_tat_hong_khong_chan_san_sang(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        p = os.path.join(self.dt, lo_drive.LOI_TAT)
        with open(p, 'wb') as f:
            f.write(b'\xe0')                                                  # tệp trùng tên, không đọc được
        self.ban_theo_ten()
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(self.tt()['buoc'], 'san-sang')
        self.ld.tt['buoc'] = 'cho-loi-tat'
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'san-sang')
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'\xe0')                               # không đè tệp không phải của Bàn Việc
        self.may.viet_loi_tat = lambda p, d: (_ for _ in ()).throw(OSError('không ghi được'))
        self.ld.tt['buoc'] = 'cho-loi-tat'
        os.remove(p)
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'san-sang')

    def test_ns5_loi_tat_ghi_qua_may_dung_duong_co_dau(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ban_nay({'ma': MA, 'ten': 'Nguyễn'})
        os.rmdir(os.path.join(self.o, 'My Drive'))
        lam = self.ban_theo_ten(ten='Nguyễn', drive='Drive của tôi')
        self.ld.co_the_bat_dau(TK)
        self.assertEqual([g for g in self.may.goi if g[0] == 'viet_loi_tat'], [('viet_loi_tat', lam)])
        self.assertTrue(lo_drive.LOI_TAT.endswith('.lnk'))

    def test_ns6_khong_du_fr001_thi_khong_do_o_khong_loi_tat_khong_ma(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ban_theo_ten()
        p = os.path.join(self.dt, lo_drive.LOI_TAT)
        for ca in ('giao-dien-cu', 'ke-toan', 'khoa-sai'):
            self.ban_nay(giao_dien='' if ca == 'giao-dien-cu' else 'moi', thu_muc={'ma': 'ngan', 'ten': 'Cuong'} if ca == 'khoa-sai' else None)
            self.tai_khoan = {'quyen': ['ke-toan']} if ca == 'ke-toan' else {'quyen': []}
            self.may.goi = []
            ld = self.tao()
            ld.tt.update(buoc='loi-cai', loi='can-quan-tri', luc_co_o=1)
            ld.nhip(lambda: None)                                             # lượt nền khi chưa có phiên
            ld.kiem()
            self.assertEqual(self.may.goi, [], ca)                            # không dò ổ, không gì cả
            self.assertFalse(os.path.exists(p), ca)
            self.assertFalse(os.path.exists(os.path.join(self.banviec, 'lo-drive.json')), ca)
            self.assertEqual(ld.van_de(), [], ca)
        self.ban_nay()                                                        # đủ FR-001: lượt nền chưa có phiên vẫn kiểm (hợp đồng mục 5)
        self.tai_khoan = {'quyen': []}
        ld = self.tao()
        ld.nhip(lambda: None)
        self.assertIn(('goc_o',), self.may.goi)
        self.assertEqual(ld.trang_thai(TK)['buoc'], 'san-sang')
        self.assertTrue(os.path.exists(p))

    def test_ns7_dong_nguoi_dung_tu_lam_la_cho(self):
        """Bảng hợp đồng mục 2: "!" ở bốn dòng người dùng phải tự làm; Trạm trả tt 'cho' (trang vẽ thành "!")."""
        for buoc, i in (('cho-uac', 0), ('chua-chay', 0), ('cho-dang-nhap', 0), ('cho-loi-tat', 1)):
            self.ld.tt.update(buoc=buoc, ma=MA)
            self.ld.dang_chay = buoc == 'cho-uac'
            self.assertEqual(self.tt()['dong'][i]['tt'], 'cho', buoc)
        self.ld.dang_chay = False


def _junction(noi, dich):
    """Điểm nối thư mục (junction) như thí nghiệm E3 của review: mklink /J không cần quyền quản trị."""
    r = subprocess.run(['cmd', '/c', 'mklink', '/J', noi, dich], capture_output=True, timeout=30)
    if r.returncode or not os.path.isdir(noi):
        raise unittest.SkipTest('CHƯA XÁC MINH: không tạo được junction trên máy này')


class MayNoi(MayGia):
    """Máy giả nhưng giữ tệp bằng tay cầm thật của Windows (TayCam), để kiểm đường dẫn cuối của tay cầm."""

    def khoa_tep(self, p):
        self.goi.append(('khoa_tep',))
        return lo_drive.MayWindows().khoa_tep(p)


@unittest.skipUnless(os.name == 'nt', 'chỉ chạy trên Windows thật')
class LoDriveWindowsSua(_NenLoDrive):
    """Sửa vòng 1 trên Windows thật: junction ở tam (C1, như E3), lối tắt .lnk với đường dẫn có dấu đọc lại qua Windows (NS5)."""

    def setUp(self):
        super().setUp()
        self.may = MayNoi(self.dt)
        self.may.dong_ho = self.dong
        self.ld = self.tao()
        self.a = os.path.join(self.goc, 'A')
        os.makedirs(self.a)

    def test_c1_tam_la_junction_thi_khong_tai_khong_chay(self):
        _junction(os.path.join(self.banviec, 'tam'), self.a)
        self.addCleanup(os.rmdir, os.path.join(self.banviec, 'tam'))
        viet(os.path.join(self.a, 'cua-ke-khac.txt'), 'x')
        self.assertTrue(lo_drive.la_diem_noi(os.path.join(self.banviec, 'tam')))
        self.ld.co_the_bat_dau(TK)
        self.assertEqual([g for g in self.may.goi if g[0] in ('tai', 'khoa_tep', 'ky', 'chay_quyen')], [])
        self.assertEqual(self.ld.tt['loi'], 'bo-cai-hong')
        self.assertEqual(os.listdir(self.a), ['cua-ke-khac.txt'])               # không dọn thư mục đích của điểm nối

    def test_c1_junction_lot_qua_lan_kiem_thi_duong_cuoi_cua_tay_cam_bat_duoc(self):
        _junction(os.path.join(self.banviec, 'tam'), self.a)
        self.addCleanup(os.rmdir, os.path.join(self.banviec, 'tam'))
        that = lo_drive.la_diem_noi
        lo_drive.la_diem_noi = lambda p: False                                # giả kẻ tạo điểm nối ngay sau lần kiểm
        self.addCleanup(setattr, lo_drive, 'la_diem_noi', that)
        self.ld.co_the_bat_dau(TK)
        self.assertIn(('khoa_tep',), self.may.goi)
        self.assertEqual([g for g in self.may.goi if g[0] in ('ky', 'chay_quyen')], [])
        self.assertEqual(self.ld.tt['loi'], 'bo-cai-hong')

    def test_c1_tay_cam_cho_duong_cuoi_dung(self):
        p = os.path.join(self.a, 'tep.exe')
        viet(p, 'x')
        h = lo_drive.MayWindows().khoa_tep(p)
        try:
            self.assertEqual(os.path.normcase(lo_drive.bo_tien_to(h.duong())), os.path.normcase(os.path.realpath(p)))
        finally:
            h.dong()

    def test_ns5_lnk_duong_co_dau_doc_lai_qua_windows(self):
        dich = os.path.join(self.goc, 'G', 'Drive của tôi', 'Nguyễn', '1_DangLam')
        os.makedirs(dich)
        p = os.path.join(self.dt, lo_drive.LOI_TAT)
        mw = lo_drive.MayWindows()
        self.assertIsNone(mw.doc_loi_tat(p))
        mw.viet_loi_tat(p, dich)
        self.assertEqual(mw.doc_loi_tat(p), dich)
        r = subprocess.run([lo_drive.duong_he_thong('powershell'), '-NoProfile', '-NonInteractive', '-Command',
                            '[Console]::OutputEncoding=[Text.Encoding]::UTF8; $f=Get-Item -LiteralPath $env:BV_TEP; '      # Explorer (Shell.Application) đọc lối tắt;
                            '(New-Object -ComObject Shell.Application).NameSpace($f.DirectoryName).ParseName($f.Name).GetLink.Path'],   # WScript.Shell chỉ đọc chữ ANSI
                           env=dict(os.environ, BV_TEP=p), capture_output=True, timeout=60)
        dau = r.stdout.decode('utf-8', 'replace').strip()
        self.assertEqual(dau, dich, r.stderr.decode('utf-8', 'replace'))      # Explorer đọc ra đúng đường dẫn có dấu
        self.assertTrue(os.path.isdir(dau))
        with open(p, 'wb') as f:
            f.write(b'\xe0 khong phai lnk')
        self.assertEqual(mw.doc_loi_tat(p), '')                               # tệp không đọc được: không nêu lỗi, không phải của Bàn Việc


class LoDriveChuaThayGmailKhac(_NenLoDrive):
    """Converge T016 (spec Edge Cases "đang đăng nhập một Gmail khác", FR-015): hàng chua-thay nêu đủ hai việc cần kiểm, chỉ cách thêm
    Gmail công ty cấp làm tài khoản thứ hai, không khẳng định sai tài khoản, không đường dẫn hay mã (contracts/tram-api-lo-drive.md mục 2)."""

    LOI = ('Chưa thấy thư mục bàn Cuong trên ổ Google Drive. Kiểm hai việc. Một: đã thêm lối tắt vào Drive của tôi chưa. Hai: Google Drive trên máy '
           'có đang dùng Gmail công ty cấp không. Đang dùng Gmail khác thì thêm Gmail công ty cấp làm tài khoản thứ hai, không cần đăng xuất.')

    def test_loi_chua_thay_chi_cach_them_tai_khoan_thu_hai(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'cho-loi-tat')
        self.dong.t += lo_drive.CHO
        self.ld.kiem()
        t = self.tt()
        self.assertEqual(t['buoc'], 'chua-thay')
        self.assertEqual((t['dong'][1]['tt'], t['dong'][1]['cau']), ('loi', self.LOI))
        self.assertNotIn(MA, t['dong'][1]['cau'])
        self.assertNotIn(self.o, t['dong'][1]['cau'])


MAU_GMAIL = os.path.join(GOC, 'tests', 'mau-gmail-chuan.json')
MAU_BAN_NAY = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu', 'ban-nay.json')
HO_TEN = 'Nguyễn Văn Mẫu'
GMAIL = 'bls.nguyenvanmau@gmail.com'


class LoDriveGmailChuan(_NenLoDrive):
    """B16 (spec 018): Bàn Việc đọc tai_khoan_google của ban-nay.json, chỉ dùng Gmail khớp phép tính lại từ họ tên (research R8,
    data-model mục 1, 2, 4, 5); lệnh tao-gmail mở đúng một URL cố định; lời các bước nêu đúng Gmail (contracts/ban-viec-gmail.md mục 3, 4)."""

    CHO_DANG_NHAP = 'Đăng nhập Google Drive: bấm Đăng nhập bằng trình duyệt rồi đăng nhập ' + GMAIL + '.'
    # B24 T085 (plan P11): lời các bước kèm nhãn tiếng Anh của Google Drive trong ngoặc, cho máy cài Drive tiếng Anh; các bước giữ nguyên
    CHO_LOI_TAT = ('Bấm Mở trang thư mục bàn. Được hỏi thì đăng nhập ' + GMAIL + '. Trên trang đó, bấm tên thư mục ở đầu trang → Sắp xếp (Organize) → '
                   'Thêm lối tắt (Add shortcut) → Tất cả vị trí (All locations) → Drive của tôi (My Drive) (đừng chọn thư mục bàn hay thư mục con đang mở) '
                   '→ Thêm (Add). Google báo không có quyền thì đổi sang ' + GMAIL + '.')
    NOI = (' Đã dùng đúng ' + GMAIL + ' mà vẫn chưa thấy thì có thể công ty chưa chia sẻ thư mục cho bạn. Việc này thường xong trong một giờ. '
           'Lâu hơn thì báo người điều hành. Bàn Việc tự kiểm lại.')
    CHUA_THAY = ('Chưa thấy thư mục bàn Cuong trên ổ Google Drive. Kiểm hai việc. Một: đã thêm lối tắt vào Drive của tôi chưa. Hai: Google Drive trên máy '
                 'có đang dùng ' + GMAIL + ' không. Đang dùng Gmail khác thì thêm ' + GMAIL + ' làm tài khoản thứ hai, không cần đăng xuất.' + NOI)

    def ban_gmail(self, tg='mac-dinh'):
        j = {'v': 1, 'ten': 'Cuong', 'giao_dien': 'moi', 'luc': 1, 'thu_muc_drive': {'ma': MA, 'ten': 'Cuong'}}
        if tg == 'mac-dinh':
            tg = {'ho_ten': HO_TEN, 'gmail': GMAIL}
        if tg is not None:
            j['tai_khoan_google'] = tg
        viet(os.path.join(self.nha, '_hop-thu', 'ban-nay.json'), json.dumps(j, ensure_ascii=False))

    def gmail4(self, tk=TK):
        t = self.ld.trang_thai(tk)
        return (t['ho_ten'], t['gmail'], t['gmail_loi'], t['thieu_ho_ten'])

    def cau(self, buoc):
        """Lời của bước buoc trên thẻ Chuẩn bị máy làm việc (đặt tiến độ thẳng, không chạy lượt)."""
        self.ld.tt.update(buoc=buoc, ma=MA)
        t = self.tt()
        self.assertEqual(t['buoc'], buoc)
        return {'cho-dang-nhap': t['dong'][0]['cau'], 'chua-chay': t['dong'][0]['cau'], 'cho-loi-tat': t['dong'][1]['cau'],
                'chua-thay': t['dong'][1]['cau']}[buoc]

    # ---- T006: quy tắc, đọc khoá, trạng thái, lệnh, không lưu

    def test_gmail_chuan_va_rut_gon_dung_bo_mau_chung(self):
        with open(MAU_GMAIL, encoding='utf-8') as f:
            mau = json.load(f)
        for m in mau['gmail']:
            self.assertEqual(lo_drive.gmail_chuan(m['ho_ten']), m['gmail'], m.get('vi_sao'))
        for m in mau['so_sanh']:
            self.assertEqual(lo_drive.gmail_rut_gon(m['a']) == lo_drive.gmail_rut_gon(m['b']), m['bang'], m)
        for sai in (None, 5, 1.5, True, ['Nguyễn Văn Mẫu'], {'ho_ten': 'x'}, b'Nguyen Van Mau'):
            self.assertEqual(lo_drive.gmail_chuan(sai), '', repr(sai))
            self.assertEqual(lo_drive.gmail_rut_gon(sai), '', repr(sai))

    def test_doc_tai_khoan_google(self):
        doc = lo_drive.doc_tai_khoan_google
        with open(MAU_BAN_NAY, encoding='utf-8') as f:
            self.assertEqual(doc(json.load(f)), {'ho_ten': 'Trần Thị Mẫu', 'gmail': 'bls.tranthimau@gmail.com'})
        self.assertEqual(doc({'tai_khoan_google': {'ho_ten': HO_TEN, 'gmail': GMAIL}}), {'ho_ten': HO_TEN, 'gmail': GMAIL})
        self.assertEqual(doc({'tai_khoan_google': {'ho_ten': HO_TEN, 'gmail': 'BLSnguyenvanmau@gmail.com'}}),
                         {'ho_ten': HO_TEN, 'gmail': GMAIL})                                    # khớp theo dạng rút gọn, trả bản tự tính có dấu chấm
        self.assertEqual(doc({'tai_khoan_google': {'ho_ten': '  Nguyễn Nhân viên A ', 'gmail': GMAIL}}), {'ho_ten': HO_TEN, 'gmail': GMAIL})
        self.assertEqual(doc({'tai_khoan_google': {'ho_ten': HO_TEN, 'gmail': 'Nguyenvanmau@gmail.com'}}),
                         {'ho_ten': HO_TEN, 'gmail': 'nguyenvanmau@gmail.com'})               # B55: máy chủ gửi Gmail ngoại lệ (không bls.)
        for khac in ('bls.nguyenvanmau2@gmail.com', 'bls.nguyenvanmau@congty.vn', 'bls.vongoccuong@gmail.com',
                     '', None, 5, ['x']):
            self.assertEqual(doc({'tai_khoan_google': {'ho_ten': HO_TEN, 'gmail': khac}}), {'ho_ten': HO_TEN, 'gmail': ''}, repr(khac))
        self.assertEqual(doc({'tai_khoan_google': {'ho_ten': HO_TEN}}), {'ho_ten': HO_TEN, 'gmail': ''})
        self.assertEqual(doc({'tai_khoan_google': {'ho_ten': 'Ab', 'gmail': ''}}), {'ho_ten': 'Ab', 'gmail': ''})     # đúng luật, không tính được Gmail
        self.assertEqual(doc({'tai_khoan_google': {'ho_ten': 'x' * 120, 'gmail': ''}})['gmail'], '')
        for sai in ('', '   ', 'a\x01b', 'NhanvienD\nAnh', 'NhanvienD\x7f', 'x' * 121, None, 5, ['NhanvienD']):
            self.assertIsNone(doc({'tai_khoan_google': {'ho_ten': sai, 'gmail': GMAIL}}), repr(sai))
        for sai in (None, [], 'x', {}, {'gmail': GMAIL}):
            self.assertIsNone(doc({'tai_khoan_google': sai}), repr(sai))
        self.assertIsNone(doc({}))
        self.assertIsNone(doc(None))

    def test_trang_thai_co_bon_khoa_moi(self):
        self.ban_gmail()
        self.assertEqual(self.gmail4(), (HO_TEN, GMAIL, False, False))
        self.assertEqual(self.gmail4({'quyen': [], 'luc': 1, 'ten': 'Nhân viên A Kho'}), (HO_TEN, GMAIL, False, False))   # tên tự đặt không đổi Gmail
        self.ban_gmail({'ho_ten': HO_TEN, 'gmail': 'bls.khac@gmail.com'})
        self.assertEqual(self.gmail4(), (HO_TEN, '', True, False))
        self.ban_gmail({'ho_ten': 'Ab', 'gmail': ''})
        self.assertEqual(self.gmail4(), ('Ab', '', True, False))
        self.ban_gmail(None)
        self.assertEqual(self.gmail4(), ('', '', False, True))
        self.ban_gmail({'ho_ten': 'a\x01b', 'gmail': GMAIL})
        self.assertEqual(self.gmail4(), ('', '', False, True))

    def test_lenh_tao_gmail_mo_dung_url_co_dinh(self):
        self.ban_gmail()
        self.assertIn('tao-gmail', lo_drive.LENH)
        self.assertEqual(lo_drive.URL_TAO_GMAIL, 'https://accounts.google.com/signup')
        self.assertEqual(self.ld.lenh('tao-gmail', TK), {'ok': True})
        self.assertEqual([g for g in self.may.goi if g[0] in ('mo_web', 'mo_thu_muc', 'mo_drive')], [('mo_web', 'https://accounts.google.com/signup')])
        self.assertEqual(self.ld.nhanh_den, 0)                                                   # không kiểm nhanh
        for la in ('tao-gmail ', 'TAO-GMAIL', 'tao_gmail', 'tao-gmail-khac', 'mo-gmail', None, ['tao-gmail']):
            self.assertEqual(self.ld.lenh(la, TK), {'loi': 'Lệnh không hợp lệ.'}, repr(la))
        self.assertEqual(self.ld.lenh('tao-gmail', None), {'loi': 'Bàn này chưa được chuẩn bị máy làm việc.'})
        self.assertEqual(len([g for g in self.may.goi if g[0] == 'mo_web']), 1)                  # đúng một lần, không mở trang bàn

        def hong(url):
            raise OSError('khong mo duoc')
        self.may.mo_web = hong
        self.assertEqual(self.ld.lenh('tao-gmail', TK), {'loi': 'Không mở được. Bấm lại sau ít phút.'})
        g = lo_drive.LoDrive.ghi_lenh('tao-gmail')
        self.assertEqual(g, 'Chuẩn bị máy làm việc: mở trang tạo Gmail')
        for cam in ('@', HO_TEN, 'nguyenvanmau'):
            self.assertNotIn(cam, g)

    def test_khong_luu_gmail_hay_ho_ten(self):
        """L9: họ tên và Gmail chỉ ở trong bộ nhớ, không vào lo-drive.json hay tệp nào khác trong hộp thư."""
        self.ban_gmail()
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ld.co_the_bat_dau(TK)
        self.tt()
        self.ld.lenh('tao-gmail', TK)
        self.ld.lenh('mo-trang-ban', TK)
        self.tt()
        self.assertTrue(os.path.isfile(self.ld.tep))
        tep = [self.ld.tep] + [os.path.join(r, f) for d in (self.banviec, os.path.join(self.nha, '_hop-thu'))
                               for r, _, fs in os.walk(d) for f in fs]
        for p in tep:
            if os.path.basename(p) == 'ban-nay.json':                                            # đầu vào máy chủ gửi, không phải Bàn Việc ghi
                continue
            with open(p, encoding='utf-8', errors='replace') as f:
                s = f.read()
            for cam in ('@gmail', HO_TEN, 'nguyenvanmau'):
                self.assertNotIn(cam, s, p)

    # ---- T007: lời các bước

    def test_loi_cac_buoc_neu_dung_gmail(self):
        self.ban_gmail()
        self.assertEqual(self.cau('cho-dang-nhap'), self.CHO_DANG_NHAP)
        self.assertEqual(self.cau('cho-loi-tat'), self.CHO_LOI_TAT)
        self.assertEqual(self.cau('chua-thay'), self.CHUA_THAY)
        self.assertEqual(self.cau('chua-chay'), lo_drive.CAU['chua-chay'])                     # bước khác không đổi
        self.assertFalse(set(self.NOI) & set(':;'))                                             # trang tách câu theo ":" và ";" (ui.js): phần nối đứng sau

    def test_khong_co_gmail_giu_loi_cu(self):
        for tg in (None, {'ho_ten': HO_TEN, 'gmail': 'bls.khac@gmail.com'}, {'ho_ten': 'Ab', 'gmail': ''}):
            self.ban_gmail(tg)
            self.assertEqual(self.cau('cho-dang-nhap'), lo_drive.CAU['cho-dang-nhap'], tg)
            self.assertEqual(self.cau('cho-loi-tat'), lo_drive.CAU['cho-loi-tat'], tg)
            self.assertEqual(self.cau('chua-thay'), lo_drive.CAU['chua-thay'] % 'Cuong', tg)

    def test_co_gmail_khong_ra_san_sang_khi_chua_co_thu_muc(self):
        self.ban_gmail()
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        buoc = []
        self.dong.hook = lambda t: buoc.append(self.ld.tt['buoc'])
        self.ld.co_the_bat_dau(TK)
        self.assertNotIn('san-sang', buoc)
        t = self.tt()
        self.assertEqual((t['buoc'], t['dong'][1]['cau']), ('chua-thay', self.CHUA_THAY))
        self.ban_theo_ten()                                                                      # quản trị đã chia sẻ, thư mục hiện ra
        self.dong.t += lo_drive.DINH_KY + 1
        self.ld.nhip()
        self.assertEqual(self.tt()['buoc'], 'san-sang')


class LoDriveHoTenKyTuAn(_NenLoDrive):
    """B16 PR-2 S2 (QĐ-27, research R20, data-model mục 1 hàng Bàn Việc): họ tên có ký tự ẩn hay đảo chiều (loại Cf, Zl, Zp) là sai
    luật như ký tự điều khiển: không hiện Gmail, báo thiếu họ tên."""

    AN = ('Nguyễn‮Nhân viên A', 'Nguyễn Văn​Mẫu', 'Nguyễn Nhân viên A', 'Nguyễn Văn Mẫu x')

    def test_doc_tai_khoan_google_chan_cf_zl_zp(self):
        doc = lo_drive.doc_tai_khoan_google
        for h in self.AN:
            self.assertIsNone(doc({'tai_khoan_google': {'ho_ten': h, 'gmail': GMAIL}}), repr(h))
        self.assertEqual(doc({'tai_khoan_google': {'ho_ten': HO_TEN, 'gmail': GMAIL}}), {'ho_ten': HO_TEN, 'gmail': GMAIL})   # họ tên thường vẫn đạt

    def test_trang_thai_nhu_thieu_ho_ten(self):
        for h in self.AN:
            LoDriveGmailChuan.ban_gmail(self, {'ho_ten': h, 'gmail': GMAIL})
            t = self.ld.trang_thai(TK)
            self.assertEqual((t['ho_ten'], t['gmail'], t['gmail_loi'], t['thieu_ho_ten']), ('', '', False, True), repr(h))


NGAN3 = ('1_DangLam', '2_ChoDuyet', '3_DaXong')
CHO_LAP = ('', '1_DangLam', '2_ChoDuyet', '3_DaXong')     # bốn chỗ dò lối tắt lặp: thư mục bàn và ba ngăn


class LoDriveLoiTatLap(_NenLoDrive):
    """B14 (spec 021, quickstart.md ca 1-25, 27-29): chỉ "Sẵn sàng" khi thư mục bàn có mục ở gốc "Drive của tôi" và không có lối tắt
    lặp trong thư mục bàn; bước loi-tat-lap, ngoai-goc; mã drive-loi-tat-lap; gỡ lối tắt Desktop do Bàn Việc ghi. Mọi lượt kiểm đi qua
    self.kiem(): chụp cây ổ giả trước và sau, không được đổi một mục nào (ca 25, SC-005)."""

    L1 = ('Trong thư mục bàn có một lối tắt trùng tên với chính thư mục bàn, nên mở thư mục ra thì bị lặp vòng. Đừng xoá nó trên máy, vì Google Drive '
          'sẽ trả lại. Hãy báo người điều hành gỡ. Nếu đó là tệp hay thư mục chính bạn chép vào thì đổi tên nó, đừng xoá. Bàn Việc tạm gỡ lối tắt Thư mục của tôi '
          'trên Desktop, xong thì tạo lại. Trong lúc chờ, bạn vẫn làm việc được trong thư mục bàn trên ổ Google Drive. Gỡ xong mà Drive của tôi chưa '
          'có thư mục bàn thì thêm lối tắt ở đó: Thêm lối tắt (Add shortcut) → Tất cả vị trí (All locations) → Drive của tôi (My Drive) → Thêm (Add).')
    L2 = 'Chưa thấy lối tắt thư mục bàn nằm ngay trong Drive của tôi. Có thể nó đang nằm trong thư mục khác, hay đã bị đổi tên. '
    # B24 T085 (plan P11): nhãn tiếng Anh của Google Drive trong ngoặc cho máy cài Drive tiếng Anh; các bước của sự cố 24/11 giữ nguyên
    L3 = ('Bấm Mở trang thư mục bàn. Được hỏi thì đăng nhập Gmail công ty cấp. Trên trang đó, bấm tên thư mục ở đầu trang → Sắp xếp (Organize) → '
          'Thêm lối tắt (Add shortcut) → Tất cả vị trí (All locations) → Drive của tôi (My Drive) (đừng chọn thư mục bàn hay thư mục con đang mở) '
          '→ Thêm (Add). Google báo không có quyền thì đổi sang Gmail công ty cấp.')
    LOI = ('Thư mục bàn có một lối tắt đặt nhầm bên trong, làm thư mục lặp vòng.',
           'Đừng xoá trên máy; báo người điều hành gỡ. Nếu là tệp hay thư mục bạn tự chép vào thì đổi tên nó.')

    def setUp(self):
        super().setUp()
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.p = os.path.join(self.dt, lo_drive.LOI_TAT)
        self.gui = os.path.join(self.dt, 'Gửi lên máy chủ.url')
        viet(self.gui, '[InternetShortcut]\nURL=file:///C:/BanViec/Gui-len\n')

    # ---- dựng ổ giả, chụp cây, kiểm

    def an(self, ma=MA):
        """Thư mục bàn nhận theo mã (thư mục ẩn của lối tắt)."""
        return os.path.join(self.o, '.shortcut-targets-by-id', ma, 'Cuong')

    def lap(self, cho='1_DangLam', dang='lnk', ban=None):
        """Đặt lối tắt lặp ở chỗ cho ('' = ngay trong thư mục bàn): tệp Cuong.lnk hay thư mục Cuong\\1_DangLam."""
        d = os.path.join(ban or self.an(), cho) if cho else (ban or self.an())
        if dang == 'lnk':
            viet(os.path.join(d, 'Cuong.lnk'), '')
            return os.path.join(d, 'Cuong.lnk')
        os.makedirs(os.path.join(d, 'Cuong', '1_DangLam'))
        return os.path.join(d, 'Cuong')

    def moi_o(self):
        """Ổ giả trống (chỉ có My Drive) và tiến độ trống: cho từng ca của subTest."""
        shutil.rmtree(self.o, True)
        os.makedirs(os.path.join(self.o, 'My Drive'))
        if os.path.exists(os.path.join(self.banviec, 'lo-drive.json')):
            os.remove(os.path.join(self.banviec, 'lo-drive.json'))

    def chup_o(self):
        ra = []
        for goc in self.may.goc:
            for g, ds, fs in os.walk(goc):
                for x in ds + fs:
                    st = os.stat(os.path.join(g, x))
                    ra.append((os.path.relpath(os.path.join(g, x), self.goc), st.st_size if x in fs else 0, st.st_mtime_ns))
        return sorted(ra)

    def kiem(self, ld=None):
        ld = ld or self.ld
        truoc = self.chup_o()
        ld.kiem()
        self.assertEqual(self.chup_o(), truoc)                           # SC-005: không ghi, đổi tên, tạo, xoá gì trên ổ Drive
        return ld.trang_thai(TK)

    def nb(self, ld=None):
        ld = ld or self.ld
        return ld._nhan_biet(ld.thu_muc_ban())

    def ma(self, ld=None):
        return [v['ma'] for v in (ld or self.ld).van_de()]

    def doc(self, p=None):
        with open(p or self.p, encoding='utf-8') as f:
            return f.read()

    def chup_dt(self):
        return sorted((x, self.doc(os.path.join(self.dt, x))) for x in os.listdir(self.dt))

    @contextlib.contextmanager
    def hoi_duong(self, ban=None, treo=False, loi=None, chon=None):
        """Đụng vào các phép hỏi đường của lượt dò (luồng phụ của _co_han; lượt chụp cây ở luồng chính không bị đụng) ở cả hai tầng:
        _la_thu_muc của mô-đun và os.stat (tầng đọc thuộc tính thật, R-B20-2 mục 5). chon(p): đường bị đụng; mặc định mọi đường
        bên trong thư mục bàn ban, trừ các ngăn mà việc nhận thư mục bàn hỏi. Ghi lại mọi lần hỏi ở cả hai tầng và mọi lần liệt kê thư mục.
        treo: các lần hỏi đó chờ tới khi ra khỏi khối (ổ treo); loi: isfile/isdir trả False (như máy thật nuốt lỗi), os.stat nêu loi."""
        hoi, liet, su = [], [], threading.Event()
        if chon is None:
            ngan = {os.path.join(ban, n) for n in NGAN3}

            def chon(p):
                return p.startswith(ban + os.sep) and p not in ngan

        def boc(that, la_stat):
            def f(p, *a, **k):
                s = os.fspath(p)
                if threading.current_thread() is not threading.main_thread() and chon(s):
                    hoi.append(os.path.relpath(s, ban) if ban else s)
                    if treo:
                        su.wait(30)
                    if loi is not None:
                        if la_stat:
                            raise loi
                        return False
                return that(p, *a, **k)
            return f
        lt, sd = os.listdir, os.scandir

        def liet_ke(that):
            def f(p='.'):
                liet.append(os.fspath(p))
                return that(p)
            return f
        try:
            with mock.patch.object(lo_drive, '_la_thu_muc', boc(lo_drive._la_thu_muc, False)), \
                    mock.patch('os.stat', boc(os.stat, True)), \
                    mock.patch('os.listdir', liet_ke(lt)), mock.patch('os.scandir', liet_ke(sd)):
                yield hoi, liet
        finally:
            su.set()

    def hai_goc(self):
        """Gốc B có My Drive\\Cuong đủ ba ngăn (nhận được theo tên), đứng trước gốc A (self.o) trong danh sách gốc."""
        o2 = os.path.join(self.goc, 'G2')
        for n in NGAN3:
            os.makedirs(os.path.join(o2, 'My Drive', 'Cuong', n))
        self.may.goc = [o2, self.o]
        return o2

    # ---- mức nhận biết (T004): ứng viên, o_goc, lap

    def nhan(self, duong, theo, o_goc, lap):
        nb = self.nb()
        self.assertIsNotNone(nb['ban'])                                  # ứng viên luôn được giữ khi đã thấy trên ổ (CHK036)
        self.assertEqual((nb['ban']['duong'], nb['ban']['theo'], nb['ban']['o_goc'], nb['lap']), (duong, theo, o_goc, lap))

    def test_nb_ca_1_lap_goc_trong(self):
        self.ban_theo_ma(goc_muc=None)
        self.lap('1_DangLam')
        self.nhan(self.an(), 'ma', False, True)

    def test_nb_ca_2_lap_dang_thu_muc(self):
        self.ban_theo_ma(goc_muc=None)
        self.lap('2_ChoDuyet', 'thu-muc')
        self.nhan(self.an(), 'ma', False, True)

    def test_nb_ca_3_lap_ngay_trong_thu_muc_ban(self):
        self.ban_theo_ma()
        self.lap('')
        self.nhan(self.an(), 'ma', True, True)

    def test_nb_ca_4_dat_dung(self):
        self.ban_theo_ma()
        self.nhan(self.an(), 'ma', True, False)

    def test_nb_ca_5_muc_o_goc_dang_thu_muc(self):
        self.ban_theo_ma(goc_muc='thu-muc')
        self.nhan(self.an(), 'ma', True, False)

    def test_nb_ca_17_thu_muc_thuong_trung_ten(self):
        self.ban_theo_ma(ngan=NGAN3)
        os.makedirs(os.path.join(self.an(), '2_ChoDuyet', 'Cuong'))
        self.nhan(self.an(), 'ma', True, False)

    def test_nb_ca_19_hai_goc_lap_khong_nhan_theo_ten(self):
        self.hai_goc()
        self.ban_theo_ma()
        self.lap('1_DangLam')
        self.nhan(self.an(), 'ma', True, True)

    def test_nb_ca_20_hai_goc_ngoai_goc_khong_nhan_theo_ten(self):
        self.hai_goc()
        self.ban_theo_ma(goc_muc=None)
        self.nhan(self.an(), 'ma', False, False)

    def test_nb_ca_29_theo_ten_co_lap(self):
        self.ban_theo_ten()
        self.lap('1_DangLam', ban=os.path.join(self.o, 'My Drive', 'Cuong'))
        self.nhan(os.path.join(self.o, 'My Drive', 'Cuong'), 'ten', True, True)

    def test_nb_ca_28_tam_duong_hoi_toi_da_tam_lan_khong_liet_ke(self):
        ban = self.an()
        for cho in CHO_LAP + (None,):
            for dang in (('lnk', 'thu-muc') if cho is not None else ('khong',)):
                with self.subTest(cho=cho, dang=dang):
                    self.moi_o()
                    self.ban_theo_ma(ngan=NGAN3)
                    if cho is not None:
                        self.lap(cho, dang)
                    with self.hoi_duong(ban) as (hoi, liet):
                        nb = self.nb()
                    self.assertIs(nb['lap'], cho is not None)
                    self.assertLessEqual(len(hoi), 8, hoi)
                    for h in hoi:
                        p = h.split(os.sep)
                        self.assertTrue(len(p) <= 2 or (len(p) == 3 and p[1:] == ['Cuong', '1_DangLam']), h)   # không sâu hơn <chỗ>\Cuong\1_DangLam
                    for x in liet:                                       # không liệt kê thư mục bàn hay ngăn nào
                        self.assertFalse(os.path.normcase(os.path.abspath(x)).startswith(os.path.normcase(os.path.abspath(ban))), x)
                    if cho is None:
                        self.assertEqual(len(hoi), 8, hoi)               # không lặp: đi hết 8 đường

    # ---- câu chuyện 1: bước thẻ (T005)

    def test_ca_1_lap_goc_trong_su_co_24_11(self):
        self.ban_theo_ma(goc_muc=None)
        self.lap('1_DangLam')
        t = self.kiem()
        self.assertEqual((t['buoc'], t['tt'], t['noi_lam'], t['theo'], t['nut'], t['thu_lai']), ('loi-tat-lap', 'chua-thay', '', '', None, True))
        self.assertEqual([(d['tt'], d['cau']) for d in t['dong']],
                         [('xong', 'Google Drive đã đăng nhập.'), ('loi', self.L1), ('chua', '')])
        vd = self.ld.van_de()
        self.assertIn('drive-loi-tat-lap', [v['ma'] for v in vd])
        gui = suc_khoe_bv().ma_gui(vd)
        self.assertTrue(all(set(x) == {'ma', 'so'} for x in gui), gui)
        self.assertIn({'ma': 'drive-loi-tat-lap', 'so': 1}, gui)
        self.assertNotIn(self.goc, json.dumps(gui))
        self.assertNotIn(self.goc.replace('\\', '\\\\'), json.dumps(gui))
        self.assertEqual(suc_khoe_bv().LOI['drive-loi-tat-lap'], self.LOI)
        self.assertNotIn('drive-loi-tat-lap', suc_khoe_bv().CHI_MAY)

    def test_ca_2_lap_dang_thu_muc(self):
        self.ban_theo_ma(goc_muc=None)
        self.lap('2_ChoDuyet', 'thu-muc')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')

    def test_ca_3_lap_ngay_trong_thu_muc_ban(self):
        self.ban_theo_ma()
        self.lap('')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')

    def test_ca_4_dat_dung_san_sang_theo_ma(self):
        lam = self.ban_theo_ma()
        t = self.kiem()
        self.assertEqual((t['buoc'], t['theo'], t['noi_lam']), ('san-sang', 'ma', lam))

    def test_ca_5_muc_o_goc_dang_thu_muc(self):
        lam = self.ban_theo_ma(goc_muc='thu-muc')
        t = self.kiem()
        self.assertEqual((t['buoc'], t['theo'], t['noi_lam']), ('san-sang', 'ma', lam))

    def test_ca_6_lap_trong_ngan_3(self):
        self.ban_theo_ma()
        self.lap('3_DaXong')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')

    def test_ca_8_ngoai_goc_qua_mot_ngay_ke_ma_cu(self):
        self.ban_theo_ma(goc_muc=None)
        self.assertEqual(self.kiem()['buoc'], 'ngoai-goc')
        self.assertEqual(self.ma(), [])
        self.dong.t += 86401
        self.kiem()
        self.assertEqual(self.ma(), ['drive-chua-thay-ban'])

    def test_ca_9_lap_goc_co_muc_khong_ke_ma_cu(self):
        self.ban_theo_ma()
        self.lap('3_DaXong')
        self.kiem()
        self.dong.t += 86401
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        self.assertIn('drive-loi-tat-lap', self.ma())
        self.assertNotIn('drive-chua-thay-ban', self.ma())

    def test_ca_10_dang_san_sang_trong_ba_phut_dau_thay_lap_doi_ngay(self):
        self.ban_theo_ma()
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(self.tt()['buoc'], 'san-sang')
        self.assertLess(self.dong.t - self.ld.mo_luc, lo_drive.KHOI_DONG)
        self.lap('1_DangLam')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')

    def test_ca_11_dang_loi_tat_lap_do_lap_treo_thi_giu(self):
        self.ld = self.tao(han_goc=0.05)
        self.ban_theo_ma()
        self.lap('1_DangLam')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        viet(self.p, 'D:\\khac')
        dt = self.chup_dt()
        with self.hoi_duong(self.an(), treo=True):
            t = self.kiem()
        self.assertEqual(t['buoc'], 'loi-tat-lap')
        self.assertIn('drive-loi-tat-lap', self.ma())
        self.assertEqual(self.chup_dt(), dt)

    def test_ca_12_chua_san_sang_do_lap_treo(self):
        self.ld = self.tao(han_goc=0.05)
        self.ban_theo_ma()
        dt = self.chup_dt()
        with self.hoi_duong(self.an(), treo=True):
            t = self.kiem()
        self.assertNotIn(t['buoc'], ('san-sang', 'loi-tat-lap'))
        self.assertEqual(self.chup_dt(), dt)

    def test_ca_13_dang_san_sang_do_lap_treo_hai_luot(self):
        self.ld = self.tao(han_goc=0.05)
        self.ban_theo_ma()
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(self.tt()['buoc'], 'san-sang')
        self.dong.t += 200
        with self.hoi_duong(self.an(), treo=True):
            self.assertEqual(self.kiem()['buoc'], 'san-sang')            # lượt mất đầu: giữ
            self.assertNotIn(self.kiem()['buoc'], ('san-sang', 'loi-tat-lap'))   # lượt mất thứ hai liền: rời Sẵn sàng
            self.assertEqual(self.ld.tt['luc_co_o'], 0)                  # thư mục bàn vẫn thấy: đồng hồ 24 giờ không chạy (analyze U1)
            self.dong.t += 86401
            self.kiem()
        self.assertNotIn('drive-chua-thay-ban', self.ma())

    def test_ca_17_thu_muc_thuong_trung_ten_khong_phai_lap(self):
        self.ban_theo_ma(ngan=NGAN3)
        os.makedirs(os.path.join(self.an(), '2_ChoDuyet', 'Cuong'))
        self.assertEqual(self.kiem()['buoc'], 'san-sang')

    def test_ca_18_theo_ten_o_goc_giu_cau_dan(self):
        lam = self.ban_theo_ten()
        t = self.kiem()
        self.assertEqual((t['buoc'], t['theo'], t['noi_lam']), ('san-sang', 'ten', lam))
        self.assertEqual(t['dong'][2]['cau'], lo_drive.CAU['san-sang'] + lo_drive.CAU['theo-ten'])

    def test_ca_19_hai_goc_lap_khong_nhan_theo_ten(self):
        self.hai_goc()
        self.ban_theo_ma()
        self.lap('1_DangLam')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')

    def test_ca_20_hai_goc_ngoai_goc_khong_nhan_theo_ten(self):
        self.hai_goc()
        self.ban_theo_ma(goc_muc=None)
        self.assertEqual(self.kiem()['buoc'], 'ngoai-goc')

    def test_ca_21_luot_chay_ngoai_goc_khong_cai_drive(self):
        self.may.cai, self.may.chay = '', False
        self.ban_theo_ma(goc_muc=None)
        truoc = self.chup_o()
        self.assertTrue(self.ld.lenh('thu-lai', TK)['ok'])
        self.assertEqual(self.chup_o(), truoc)
        self.assertEqual([g for g in self.may.goi if g[0] in ('tai', 'khoa_tep', 'ky', 'chay_quyen')], [])
        self.assertEqual(self.may.cua_so(), [])
        self.assertEqual(self.tt()['buoc'], 'ngoai-goc')

    def test_ca_22_go_lap_thi_san_sang_va_het_ma(self):
        self.ban_theo_ma()
        lap = self.lap('3_DaXong')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        self.assertIn('drive-loi-tat-lap', self.ma())
        os.remove(lap)
        self.assertEqual(self.kiem()['buoc'], 'san-sang')
        self.assertNotIn('drive-loi-tat-lap', self.ma())

    def test_ca_27_luot_chay_khi_do_lap_treo_giu_buoc_truoc(self):
        self.ld = self.tao(han_goc=0.05)
        self.ban_theo_ma()
        self.lap('1_DangLam')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        with self.hoi_duong(self.an(), treo=True):
            self.assertTrue(self.ld.lenh('thu-lai', TK)['ok'])
        self.assertEqual(self.tt()['buoc'], 'loi-tat-lap')               # không ra thieu-cai
        self.assertIn('drive-loi-tat-lap', self.ma())
        os.remove(os.path.join(self.banviec, 'lo-drive.json'))            # bàn mới: bước trước lượt rỗng
        ld = self.tao(han_goc=0.05)
        with self.hoi_duong(self.an(), treo=True):
            self.assertTrue(ld.lenh('thu-lai', TK)['ok'])
        self.assertEqual(ld.trang_thai(TK)['buoc'], 'cho-loi-tat')

    def test_ca_28_tam_duong_deu_ra_loi_tat_lap(self):
        for cho in CHO_LAP:
            for dang in ('lnk', 'thu-muc'):
                with self.subTest(cho=cho, dang=dang):
                    self.moi_o()
                    self.ban_theo_ma(ngan=NGAN3)
                    self.lap(cho, dang)
                    self.assertEqual(self.kiem(self.tao())['buoc'], 'loi-tat-lap')

    def test_ca_29_theo_ten_co_lap(self):
        self.ban_theo_ten()
        self.lap('1_DangLam', ban=os.path.join(self.o, 'My Drive', 'Cuong'))
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')

    # ---- câu chuyện 2: lời đúng chỗ (T006)

    def test_ca_7_ngoai_goc_loi_va_nut(self):
        self.ban_theo_ma(goc_muc=None)
        t = self.kiem()
        self.assertEqual((t['buoc'], t['tt'], t['nut'], t['thu_lai'], t['noi_lam'], t['theo']),
                         ('ngoai-goc', 'chua-thay', {'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'}, True, '', ''))
        self.assertEqual([(d['tt'], d['cau']) for d in t['dong']],
                         [('xong', 'Google Drive đã đăng nhập.'), ('loi', self.L2 + self.L3), ('dang', 'Chờ thư mục hiện trên máy.')])
        self.assertIn('Tất cả vị trí', t['dong'][1]['cau'])
        self.assertEqual(self.ma(), [])
        LoDriveGmailChuan.ban_gmail(self)                                 # có Gmail của bàn: lời nêu đúng Gmail, không thêm câu chờ chia sẻ
        self.assertEqual(self.tt()['dong'][1]['cau'], self.L2 + LoDriveGmailChuan.CHO_LOI_TAT)

    def test_ca_23_loi_cac_buoc(self):
        self.assertEqual(lo_drive.CAU['loi-tat-lap'], self.L1)
        self.assertEqual(lo_drive.CAU['ngoai-goc'], self.L2)
        self.assertEqual(lo_drive.CAU['cho-loi-tat'], self.L3)
        for y in ('Đừng xoá nó trên máy', 'Hãy báo người điều hành gỡ', 'đổi tên nó', 'tạm gỡ lối tắt Thư mục của tôi trên Desktop',
                  'vẫn làm việc được', 'Tất cả vị trí (All locations) → Drive của tôi (My Drive) → Thêm (Add).'):
            self.assertIn(y, self.L1)
        for y in ('Tất cả vị trí', 'Drive của tôi (My Drive) (đừng chọn thư mục bàn hay thư mục con đang mở) → Thêm (Add).', 'Gmail công ty cấp'):
            self.assertIn(y, self.L3)                                    # lời dặn đứng trước "Thêm": đọc trước khi bấm
        self.ld.tt.update(buoc='cho-loi-tat', ma=MA)
        self.assertEqual(self.tt()['dong'][1]['cau'], self.L3)

    # ---- câu chuyện 4: lối tắt Desktop (T010)

    def test_ca_14_go_loi_tat_desktop_cua_ban_viec_roi_tao_lai(self):
        lam = self.ban_theo_ma()
        self.ld.co_the_bat_dau(TK)
        self.assertEqual((self.tt()['buoc'], self.doc()), ('san-sang', lam))
        gui = self.doc(self.gui)
        lap = self.lap('2_ChoDuyet')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        self.assertFalse(os.path.exists(self.p))                          # gỡ đúng tệp Bàn Việc ghi
        self.assertEqual(self.doc(self.gui), gui)                         # lối tắt Gửi lên máy chủ không đụng
        self.assertEqual(self.ld.tt['loi_tat'], lam)                      # nhớ để tạo lại
        os.remove(lap)
        self.assertEqual(self.kiem()['buoc'], 'san-sang')
        self.assertEqual(self.doc(), lam)

    def test_ca_15_loi_tat_desktop_khong_phai_cua_ban_viec_de_nguyen(self):
        self.ban_theo_ma()
        self.ld.co_the_bat_dau(TK)
        for dich in ('D:\\cua-toi', ''):
            with self.subTest(dich=dich):
                viet(self.p, dich)
                lap = self.lap('1_DangLam')
                self.kiem()
                self.assertEqual(self.doc(), dich)
                os.remove(lap)
                self.kiem()

    def test_ca_16_khong_lap_mat_goc_khong_go(self):
        lam = self.ban_theo_ma()
        self.ld.co_the_bat_dau(TK)
        self.may.goc = []
        self.dong.t += 400
        self.kiem()
        self.kiem()
        self.assertNotEqual(self.tt()['buoc'], 'san-sang')
        self.assertEqual(self.doc(), lam)

    # ---- ca 25: cả cây ổ giả không đổi qua lượt chạy, lượt kiểm, lệnh, mã vấn đề

    def test_ca_25_khong_ghi_doi_ten_xoa_gi_tren_o_drive(self):
        self.ban_theo_ma(goc_muc=None)
        lap = self.lap('1_DangLam')
        o2 = self.hai_goc()
        truoc = self.chup_o()
        self.ld.co_the_bat_dau(TK)
        for lenh in ('mo-trang-ban', 'mo-google-drive', 'thu-lai', 'mo-thu-muc'):
            self.ld.lenh(lenh, TK)
        self.dong.t += 400
        self.ld.nhip(lambda: TK)
        self.ld.van_de()
        self.tt()
        self.assertEqual(self.chup_o(), truoc)
        os.remove(lap)
        viet(os.path.join(self.o, 'My Drive', 'Cuong.lnk'), '')
        truoc = self.chup_o()
        self.ld.lenh('thu-lai', TK)
        self.dong.t += 400
        self.ld.nhip(lambda: TK)
        self.assertEqual(self.tt()['buoc'], 'san-sang')
        self.assertEqual(self.chup_o(), truoc)
        self.assertTrue(os.path.isdir(o2))

    # ---- T016: sửa sau duyệt chéo Codex lượt 1 (review-codex.md; quickstart ca 30-33)

    def test_ca_30_ngan_tu_choi_truy_cap_la_chua_kiem_duoc(self):
        """Codex 1: lỗi đọc khác "không có" (từ chối truy cập, I/O) không được coi là không lặp. os.path.isfile/isdir nuốt lỗi đó và
        trả False; giả lỗi ở tầng os.stat như máy thật."""
        self.ban_theo_ma(ngan=NGAN3)
        cam = os.path.join(self.an(), '2_ChoDuyet') + os.sep
        dt = self.chup_dt()
        for loi in (PermissionError(13, 'Access is denied'), OSError(5, 'Input/output error')):
            with self.subTest(loi=type(loi).__name__):
                that = os.stat

                def stat(p, *a, loi=loi, **k):
                    if os.fspath(p).startswith(cam):
                        raise loi
                    return that(p, *a, **k)
                ld = self.tao()
                with mock.patch('os.stat', stat):
                    self.assertIsNone(self.nb(ld)['lap'])
                    t = self.kiem(ld)
                self.assertNotIn(t['buoc'], ('san-sang', 'loi-tat-lap'))
                self.assertEqual(self.chup_dt(), dt)

    def test_ca_31_desktop_nam_trong_o_drive_khong_go(self):
        """Codex 4a, FR-010; ca 40 (R-B20-2 mục 1): Desktop nằm dưới ổ Drive thì Bàn Việc không tạo, không trỏ lại, không gỡ lối tắt nào ở
        đó: cây ổ giả chụp từ trước khi khởi động, giữ nguyên qua Sẵn sàng và loi-tat-lap."""
        self.dt = self.may.dt = os.path.join(self.o, 'My Drive', 'Desktop')
        os.makedirs(self.dt)
        self.p = os.path.join(self.dt, lo_drive.LOI_TAT)
        self.ban_theo_ma()
        truoc = self.chup_o()
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(self.tt()['buoc'], 'san-sang')
        self.assertEqual(self.chup_o(), truoc)
        self.assertFalse(os.path.exists(self.p))
        self.lap('1_DangLam')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')               # kiem() chụp cả cây ổ giả trước/sau: không đổi
        self.assertFalse(os.path.exists(self.p))

    def test_ca_31_kiem_desktop_trong_drive_co_han_khi_o_treo(self):
        """review-a-v2 NÊN SỬA 1: phép kiểm "tệp Desktop có nằm trong ổ Drive không" hỏi ổ, nên cũng có hạn HAN_GOC (ổ treo không làm
        treo lượt kiểm); chưa kiểm xong thì không gỡ gì. Gốc thứ hai là gốc Drive (có My Drive) để phép kiểm vùng phải hỏi tới nó."""
        o2 = os.path.join(self.goc, 'G2')
        os.makedirs(os.path.join(o2, 'My Drive'))
        self.ld = self.tao(han_goc=0.05)
        lam = self.ban_theo_ma()
        self.ld.co_the_bat_dau(TK)
        self.assertEqual((self.tt()['buoc'], self.doc()), ('san-sang', lam))
        self.may.goc = [self.o, o2]
        self.lap('1_DangLam')
        su = threading.Event()
        self.addCleanup(su.set)
        that = os.path.realpath

        def rp(p, *a, **k):
            if os.fspath(p).startswith(o2):
                su.wait(3)
            return that(p, *a, **k)
        with mock.patch('os.path.realpath', rp):
            t0 = time.monotonic()
            t = self.kiem()
            lau = time.monotonic() - t0
        su.set()
        self.assertEqual(t['buoc'], 'loi-tat-lap')
        self.assertLess(lau, 2)
        self.assertEqual(self.doc(), lam)                                 # chưa kiểm xong vùng Drive: tệp Desktop để nguyên

    def test_ca_32_trong_luc_luot_chay_van_ke_ma(self):
        """Codex 5: bấm Thử lại khi đang loi-tat-lap, dò lặp treo: bản tin tự kiểm giữa lượt vẫn có mã."""
        self.ld = self.tao(han_goc=0.05)
        self.ban_theo_ma()
        self.lap('1_DangLam')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        giua = []
        self.dong.hook = lambda t: giua.append((self.ld.dang_chay, self.ma()))
        with self.hoi_duong(self.an(), treo=True):
            self.assertTrue(self.ld.lenh('thu-lai', TK)['ok'])
        self.dong.hook = None
        self.assertTrue(giua)
        for dang, ma in giua:
            self.assertTrue(dang)
            self.assertIn('drive-loi-tat-lap', ma)
        self.assertIn('drive-loi-tat-lap', self.ma())

    def test_ca_33_goc_trong_lap_qua_mot_ngay_ke_ca_hai_ma(self):
        """Codex 6a, FR-006: gốc trống và lặp suốt hơn 24 giờ: gửi cả hai mã, chỉ mã và số."""
        self.ban_theo_ma(goc_muc=None)
        self.lap('1_DangLam')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        self.dong.t += 86401
        self.kiem()
        vd = self.ld.van_de()
        self.assertEqual([v['ma'] for v in vd], ['drive-loi-tat-lap', 'drive-chua-thay-ban'])
        self.assertEqual(suc_khoe_bv().ma_gui(vd), [{'ma': 'drive-loi-tat-lap', 'so': 1}, {'ma': 'drive-chua-thay-ban', 'so': 1}])

    # ---- T018: luật R-B20-2 sau duyệt chéo Codex lượt 2 (review-codex-2.md; quickstart ca 35-41)

    def o_ma(self, ten='G2'):
        """Gốc thứ hai có cùng thư mục ẩn của mã MA (cùng thư mục Drive, hai ổ đồng bộ lệch nhau) và mục ở gốc; trả (gốc, thư mục bàn)."""
        o2 = os.path.join(self.goc, ten)
        b = os.path.join(o2, '.shortcut-targets-by-id', MA, 'Cuong')
        for n in NGAN3:
            os.makedirs(os.path.join(b, n))
        viet(os.path.join(o2, 'My Drive', 'Cuong.lnk'), '')
        return o2, b

    def test_ca_35_loi_hay_treo_o_goc_la_chua_kiem_duoc(self):
        """R-B20-2 mục 3: gốc quá hạn hay lỗi đọc (không phải "không có") mà không thấy lặp là chưa kiểm được: giữ bước, mã vẫn kể,
        không Sẵn sàng hay ngoai-goc mới, không nhận theo tên ở ổ khác."""
        an = os.path.join(self.o, '.shortcut-targets-by-id', MA)
        goc_muc = {os.path.join(self.o, 'My Drive', 'Cuong.lnk'), os.path.join(self.o, 'My Drive', 'Cuong', '1_DangLam')}
        for ten, chon in (('treo-muc-o-goc', lambda p: p in goc_muc), ('treo-thu-muc-an', lambda p: p == an)):
            with self.subTest(a=ten):                                     # (a) một ổ, đang loi-tat-lap
                self.moi_o()
                self.ban_theo_ma()
                self.lap('1_DangLam')
                ld = self.tao(han_goc=0.05)
                self.assertEqual(self.kiem(ld)['buoc'], 'loi-tat-lap')
                with self.hoi_duong(treo=True, chon=chon):
                    t = self.kiem(ld)
                self.assertEqual(t['buoc'], 'loi-tat-lap')
                self.assertIn('drive-loi-tat-lap', self.ma(ld))
        with self.subTest(a='san-sang-loi-doc-muc-o-goc'):               # (a) một ổ, đang Sẵn sàng; mục ở gốc bị từ chối truy cập
            self.moi_o()
            self.ban_theo_ma()
            ld = self.tao(han_goc=0.05)
            self.assertEqual(self.kiem(ld)['buoc'], 'san-sang')
            self.dong.t += 200
            with self.hoi_duong(loi=PermissionError(13, 'Access is denied'), chon=lambda p: p in goc_muc):
                buoc = [self.kiem(ld)['buoc'] for _ in range(2)]
            self.assertEqual(buoc[0], 'san-sang')
            self.assertNotIn('ngoai-goc', buoc)
        with self.subTest(b='hai-o'):                                     # (b) ổ A theo mã treo ở gốc, ổ B có thư mục thật cùng tên
            self.moi_o()
            self.hai_goc()
            self.ban_theo_ma()
            ld = self.tao(han_goc=0.05)
            with self.hoi_duong(treo=True, chon=lambda p: p == an):
                t = self.kiem(ld)
            self.assertNotEqual(t['buoc'], 'san-sang')

    def test_ca_35_loi_doc_thu_muc_an_hay_thu_muc_ten_la_chua_kiem_duoc(self):
        """review-a-v3 PHẢI SỬA 1 (R-B20-2 mục 3): lỗi đọc ở thư mục ẩn của mã hay ở My Drive\\<tên> (không phải "không có") là chưa
        kiểm được: giữ bước, mã vẫn kể, không Sẵn sàng theo tên ở ổ khác."""
        an = os.path.join(self.o, '.shortcut-targets-by-id', MA)
        lt = os.listdir

        @contextlib.contextmanager
        def liet_ke_loi():                                                # liệt kê thư mục ẩn bị từ chối truy cập (luồng dò)
            def f(p='.'):
                if os.fspath(p) == an and threading.current_thread() is not threading.main_thread():
                    raise PermissionError(13, 'Access is denied')
                return lt(p)
            with mock.patch('os.listdir', f):
                yield
        loi_doc = lambda chon: self.hoi_duong(loi=PermissionError(13, 'Access is denied'), chon=chon)   # noqa: E731
        ban_an = os.path.join(an, 'Cuong')
        lam_an = os.path.join(ban_an, '1_DangLam')
        for ten, khoi in (('liet-ke-thu-muc-an', liet_ke_loi), ('doc-thu-muc-an', lambda: loi_doc(lambda p: p == an)),
                          # review-gop-v1 PHẢI SỬA 1: lỗi đọc ngay bên trong thư mục ẩn của mã (ngăn 1_DangLam, hay thư mục bàn và mọi đường dưới)
                          ('doc-ngan-trong-thu-muc-an', lambda: loi_doc(lambda p: p == lam_an)),
                          ('doc-thu-muc-ban-trong-thu-muc-an', lambda: loi_doc(lambda p: p == ban_an or p.startswith(ban_an + os.sep)))):
            with self.subTest(a=ten):                                     # (a) một ổ, đang loi-tat-lap theo mã
                self.moi_o()
                self.ban_theo_ma()
                self.lap('1_DangLam')
                ld = self.tao(han_goc=0.05)
                self.assertEqual(self.kiem(ld)['buoc'], 'loi-tat-lap')
                with khoi():
                    t = self.kiem(ld)
                self.assertEqual(t['buoc'], 'loi-tat-lap')
                self.assertIn('drive-loi-tat-lap', self.ma(ld))
        with self.subTest(c='doc-thu-muc-ten'):                           # (c) theo tên, đang loi-tat-lap; My Drive\Cuong lỗi đọc
            self.moi_o()
            self.ban_theo_ten()
            ten_ban = os.path.join(self.o, 'My Drive', 'Cuong')
            self.lap('1_DangLam', ban=ten_ban)
            ld = self.tao(han_goc=0.05)
            self.assertEqual(self.kiem(ld)['buoc'], 'loi-tat-lap')
            with loi_doc(lambda p: p == ten_ban):
                t = self.kiem(ld)
            self.assertEqual(t['buoc'], 'loi-tat-lap')
            self.assertIn('drive-loi-tat-lap', self.ma(ld))
        with self.subTest(b='hai-o'):                                     # (b) ổ A theo mã đang lặp, liệt kê thư mục ẩn lỗi; ổ B đủ ba ngăn
            self.moi_o()
            self.hai_goc()
            self.ban_theo_ma()
            self.lap('1_DangLam')
            ld = self.tao(han_goc=0.05)
            with liet_ke_loi():
                t = self.kiem(ld)
            self.assertNotEqual(t['buoc'], 'san-sang')
        with self.subTest(b='hai-o-doc-ngan-trong-thu-muc-an'):           # review-gop-v1 R2: ổ A đang lặp, 1_DangLam lỗi đọc; ổ B đủ ba ngăn
            self.moi_o()
            shutil.rmtree(os.path.join(self.goc, 'G2'), True)
            self.hai_goc()
            self.ban_theo_ma()
            self.lap('1_DangLam')
            ld = self.tao(han_goc=0.05)
            self.assertEqual(self.kiem(ld)['buoc'], 'loi-tat-lap')
            with loi_doc(lambda p: p == lam_an):
                t = self.kiem(ld)
            self.assertEqual(t['buoc'], 'loi-tat-lap')
            self.assertIn('drive-loi-tat-lap', self.ma(ld))

    def test_ca_36_hai_o_cung_ma_dao_thu_tu_van_loi_tat_lap(self):
        """R-B20-2 mục 4: dò lặp mọi ứng viên cùng mức; ổ A sạch, ổ B đang hiện lối tắt lặp: thứ tự gốc nào cũng ra loi-tat-lap."""
        o2, b = self.o_ma()
        self.ban_theo_ma()
        self.lap('1_DangLam', ban=b)
        for thu_tu in ((self.o, o2), (o2, self.o)):
            with self.subTest(thu_tu=[os.path.basename(x) for x in thu_tu]):
                self.may.goc = list(thu_tu)
                self.assertEqual(self.kiem(self.tao())['buoc'], 'loi-tat-lap')

    def test_ca_36_hai_o_theo_ten_dao_thu_tu_van_loi_tat_lap(self):
        o2 = self.hai_goc()
        self.ban_theo_ten()
        self.lap('1_DangLam', ban=os.path.join(o2, 'My Drive', 'Cuong'))
        for thu_tu in ((self.o, o2), (o2, self.o)):
            with self.subTest(thu_tu=[os.path.basename(x) for x in thu_tu]):
                self.may.goc = list(thu_tu)
                self.assertEqual(self.kiem(self.tao())['buoc'], 'loi-tat-lap')

    def test_ca_37_mot_lan_doc_moi_duong_loi_tam_thoi(self):
        """R-B20-2 mục 5: mỗi đường một lần đọc loại mục; lỗi ở lần đọc đó là chưa kiểm được, không lấy lần đọc khác bù."""
        self.ban_theo_ma(ngan=NGAN3)
        ban = self.an()
        dau, da, that = os.path.join(ban, 'Cuong.lnk'), [], os.stat

        def stat(p, *a, **k):                                             # lần đầu đọc đường này ném lỗi, lần sau "không có"
            if os.fspath(p) == dau and threading.current_thread() is not threading.main_thread() and not da:
                da.append(1)
                raise OSError(5, 'Input/output error')
            return that(p, *a, **k)
        with mock.patch('os.stat', stat):
            t = self.kiem()
        self.assertTrue(da)
        self.assertNotEqual(t['buoc'], 'san-sang')
        with self.hoi_duong(ban) as (hoi, liet):                          # đếm ở cả hai tầng (isfile/isdir và os.stat)
            self.assertIs(self.nb()['lap'], False)
        self.assertEqual(len(hoi), 8, hoi)
        self.assertEqual(len(set(hoi)), len(hoi), hoi)                    # mỗi đường đúng một lần đọc
        ngan = {os.path.join(ban, n) for n in NGAN3}
        self.lap('2_ChoDuyet')
        with mock.patch.object(lo_drive, '_la_thu_muc', lambda p, that=lo_drive._la_thu_muc: (
                False if p.startswith(ban + os.sep) and p not in ngan else that(p))):
            self.assertEqual(self.kiem(self.tao())['buoc'], 'loi-tat-lap')    # isdir lỡ trả False: lần đọc thật vẫn thấy lặp

    def test_ca_38_desktop_duoi_shared_drives_cua_diem_gan_thu_muc(self):
        """R-B20-2 mục 2: gốc là thư mục (điểm gắn có My Drive) thì vùng Drive là các thư mục con biết của Drive, trong đó có Shared drives,
        nên Desktop dưới Shared drives cũng là trong Drive."""
        self.dt = self.may.dt = os.path.join(self.o, 'Shared drives', 'Kho chung', 'Desktop')
        os.makedirs(self.dt)
        self.p = os.path.join(self.dt, lo_drive.LOI_TAT)
        lam = self.ban_theo_ma()
        viet(self.p, lam)                                                 # lối tắt Bàn Việc ghi từ trước
        self.ld.tt['loi_tat'] = lam
        truoc = self.chup_o()
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(self.tt()['buoc'], 'san-sang')
        self.assertEqual(self.chup_o(), truoc)
        self.lap('1_DangLam')
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        self.assertEqual(self.doc(), lam)

    def test_ca_38_che_do_guong_desktop_canh_my_drive_van_co_loi_tat(self):
        """Điều phối B20 (R-B20-2 mục 2 bản sửa): gốc là thư mục (chế độ gương: thư mục người dùng có My Drive) thì vùng Drive chỉ là các
        thư mục con biết của Drive; Desktop nằm cạnh My Drive vẫn được tạo và gỡ lối tắt như bản trước (không đổi thói quen hằng ngày)."""
        nguoi = os.path.join(self.goc, 'NguoiDung')
        md = os.path.join(nguoi, 'My Drive')
        for n in NGAN3:
            os.makedirs(os.path.join(md, 'Cuong', n))
        self.dt = self.may.dt = os.path.join(nguoi, 'Desktop')
        os.makedirs(self.dt)
        self.p = os.path.join(self.dt, lo_drive.LOI_TAT)
        self.may.goc = [nguoi]
        lam = os.path.join(md, 'Cuong', '1_DangLam')

        def chup_md():
            return sorted((os.path.relpath(os.path.join(g, x), md), os.stat(os.path.join(g, x)).st_mtime_ns)
                          for g, ds, fs in os.walk(md) for x in ds + fs)
        self.ld.co_the_bat_dau(TK)
        self.assertEqual((self.tt()['buoc'], self.doc()), ('san-sang', lam))       # tạo lối tắt Desktop như bản trước
        self.lap('1_DangLam', ban=os.path.join(md, 'Cuong'))
        truoc = chup_md()
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'loi-tat-lap')
        self.assertFalse(os.path.exists(self.p))                                   # gỡ được: Desktop ngoài vùng Drive
        self.assertEqual(chup_md(), truoc)
        for con in ('Shared drives', 'Other computers'):                          # Desktop dưới thư mục con khác của Drive: trong vùng
            with self.subTest(con=con):
                d = os.path.join(nguoi, con, 'X', 'Desktop')
                os.makedirs(d)
                self.assertTrue(lo_drive._trong_drive(d, [nguoi]))

    def test_ca_38_goc_o_thi_ca_o_la_vung_drive(self):
        """Gốc là gốc ổ (G:\\) có My Drive: cả ổ là vùng Drive (giả My Drive ở gốc ổ chứa thư mục tạm bằng hàm đọc loại mục giả)."""
        o = os.path.splitdrive(os.path.abspath(self.goc))[0] + os.sep
        that = lo_drive._loai                                            # My Drive ở gốc đọc chặt (data-model mục 5, review-gop-v2 PHẢI SỬA 1)
        with mock.patch.object(lo_drive, '_loai', lambda p: 'thu-muc' if p == os.path.join(o, 'My Drive') else that(p)):
            self.assertTrue(lo_drive._trong_drive(self.dt, [o]))
        self.assertFalse(lo_drive._trong_drive(self.dt, [self.o]))               # gốc thư mục: Desktop ngoài các thư mục con của Drive

    def test_ca_39_goc_o_loi_hay_rong_thi_khong_tao_khong_go(self):
        """R-B20-2 mục 2: không lấy được danh sách gốc khi xác định vùng Drive là chưa xác nhận: không tạo, không gỡ."""
        that = self.may.goc_o
        self.addCleanup(setattr, self.may, 'goc_o', that)

        def hong():
            raise OSError('không đọc được ổ')
        for ten, xau in (('loi', hong), ('rong', lambda: [])):
            with self.subTest(goc_o=ten):
                self.moi_o()
                if os.path.exists(self.p):
                    os.remove(self.p)
                n = [0]

                def goc_o(xau=xau, n=n):                                  # lần lẻ: dò ổ; lần chẵn: xác định vùng Drive
                    n[0] += 1
                    return xau() if n[0] % 2 == 0 else that()
                self.may.goc_o = goc_o
                lam = self.ban_theo_ma()
                ld = self.tao()
                ld.co_the_bat_dau(TK)
                self.assertEqual(ld.trang_thai(TK)['buoc'], 'san-sang')
                self.assertFalse(os.path.exists(self.p))                  # không tạo
                viet(self.p, lam)
                ld.tt['loi_tat'] = lam
                self.lap('1_DangLam')
                n[0] = 0
                self.assertEqual(self.kiem(ld)['buoc'], 'loi-tat-lap')
                self.assertEqual(self.doc(), lam)                         # không gỡ

    def test_ca_41_tep_desktop_bi_thay_trong_luc_kiem_vung(self):
        """R-B20-2 mục 6: kiểm vùng Drive trước, rồi mới đọc đích và xoá liền: tệp bị thay giữa lúc kiểm vùng thì tệp mới còn nguyên."""
        lam = self.ban_theo_ma()
        self.ld.co_the_bat_dau(TK)
        self.assertEqual(self.doc(), lam)
        self.lap('1_DangLam')
        that, n = self.may.goc_o, [0]
        self.addCleanup(setattr, self.may, 'goc_o', that)

        def goc_o():
            n[0] += 1
            if n[0] == 2:                                                 # lần thứ hai trong lượt kiểm: lúc xác định vùng Drive
                viet(self.p, 'D:\\khac')
            return that()
        self.may.goc_o = goc_o
        self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        self.assertEqual(self.doc(), 'D:\\khac')

    # ---- leo thang T018 theo review-gop-v1 (quickstart ca 43, 44; NÊN SỬA 1, 2 ý 1, 3)

    def test_ca_43_ban_moi_chua_dang_nhap_goc_treo_bi_bo_qua(self):
        """review-gop-v1 NÊN SỬA 1 (R3): bàn mới, chưa có ứng viên và chưa từng thấy thư mục bàn: gốc treo bị bỏ qua như main, không coi
        là chưa kiểm được. Drive đang chạy mà chưa đăng nhập (không có My Drive ở đâu) thì thẻ không được ghi "Google Drive đã đăng nhập."."""
        treo = os.path.join(self.goc, 'treo')
        os.makedirs(treo)
        shutil.rmtree(os.path.join(self.o, 'My Drive'))
        self.may.goc = [treo, self.o]
        ld = self.tao(han_goc=0.05)
        with self.hoi_duong(treo=True, chon=lambda p: p == treo or p.startswith(treo + os.sep)):
            self.assertTrue(ld.lenh('thu-lai', TK)['ok'])
            t = ld.trang_thai(TK)
            sau = self.kiem(ld)['buoc']
        self.assertEqual((t['buoc'], sau), ('cho-dang-nhap', 'cho-dang-nhap'))
        self.assertNotIn('Google Drive đã đăng nhập.', [d['cau'] for d in t['dong']])

    def test_ca_44_hai_o_cung_ma_chon_ung_vien_co_muc_o_goc(self):
        """review-gop-v1 NÊN SỬA 2 ý 3: hai gốc cùng mã, một có mục ở gốc, một không: chọn ứng viên có mục ở gốc, không theo thứ tự gốc."""
        o2, b = self.o_ma()
        self.ban_theo_ma(goc_muc=None)
        j = os.path.join(self.banviec, 'lo-drive.json')
        for thu_tu in ((self.o, o2), (o2, self.o)):
            with self.subTest(thu_tu=[os.path.basename(x) for x in thu_tu]):
                if os.path.exists(j):
                    os.remove(j)
                self.may.goc = list(thu_tu)
                t = self.kiem(self.tao())
                self.assertEqual((t['buoc'], t.get('noi_lam')), ('san-sang', os.path.join(b, '1_DangLam')))

    def test_vung_drive_goc_khac_loi_doc_hay_realpath_phia_drive_loi_van_tao_loi_tat(self):
        """review-gop-v1 NÊN SỬA 2 ý 1 (review-a-v3 NÊN SỬA 1, máy thật CHƯA XÁC MINH): chỉ phía Desktop (ổ máy) cần realpath chặt. Một gốc
        không đọc được (ví dụ ổ khoá BitLocker) chỉ chặn khi Desktop nằm dưới chính nó (review-gop-v2 PHẢI SỬA 1), và realpath của gốc
        Drive lỗi thì so bằng đường gốc nguyên: lối tắt Desktop vẫn được tạo như bản trước."""
        khoa = os.path.join(self.goc, 'Khoa')
        os.makedirs(os.path.join(khoa, 'My Drive'))
        that = os.path.realpath

        def rp(p, *a, **k):                                               # realpath ở phía Drive (luồng kiểm vùng) lỗi như ổ ảo không hỗ trợ
            if threading.current_thread() is not threading.main_thread() and os.fspath(p).startswith(self.o):
                raise OSError(1, 'Incorrect function')
            return that(p, *a, **k)
        for ten, goc, khoi in (('o-khac-khong-doc-duoc', [self.o, khoa],
                                lambda: self.hoi_duong(loi=PermissionError(13, 'Access is denied'), chon=lambda p: p.startswith(khoa))),
                               ('realpath-phia-drive-loi', [self.o], lambda: mock.patch('os.path.realpath', rp))):
            with self.subTest(ca=ten):
                self.moi_o()
                if os.path.exists(self.p):
                    os.remove(self.p)
                self.may.goc = goc
                lam = self.ban_theo_ma()
                ld = self.tao()
                with khoi():
                    ld.co_the_bat_dau(TK)
                self.assertEqual(ld.trang_thai(TK)['buoc'], 'san-sang')
                self.assertTrue(os.path.exists(self.p))
                self.assertEqual(self.doc(), lam)

    def test_vung_drive_desktop_realpath_loi_khong_tao_khong_go(self):
        """review-gop-v1 NÊN SỬA 2 ý 1: không xác nhận được Desktop (realpath chặt phía Desktop lỗi) thì vẫn không tạo, không gỡ."""
        that = os.path.realpath

        def rp(p, *a, **k):
            if threading.current_thread() is not threading.main_thread() and os.fspath(p).startswith(self.dt):
                raise OSError(5, 'Access is denied')
            return that(p, *a, **k)
        lam = self.ban_theo_ma()
        with mock.patch('os.path.realpath', rp):
            self.ld.co_the_bat_dau(TK)
            self.assertEqual(self.tt()['buoc'], 'san-sang')
            self.assertFalse(os.path.exists(self.p))                      # không tạo
            viet(self.p, lam)
            self.ld.tt['loi_tat'] = lam
            self.lap('1_DangLam')
            self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')
        self.assertEqual(self.doc(), lam)                                 # không gỡ

    # ---- T018 sửa theo review-gop-v2

    def test_vung_drive_my_drive_o_goc_loi_doc_khi_desktop_nam_duoi_goc_do(self):
        """review-gop-v2 PHẢI SỬA 1 (data-model mục 5, R-B20-2 mục 2): lỗi đọc My Drive ở gốc khi kiểm vùng Drive là chưa xác nhận cho
        Desktop nằm dưới gốc đó: (a) bàn đặt đúng, không tạo lối tắt trong ổ; (b) có lối tắt Bàn Việc ghi và lối tắt lặp, không gỡ."""
        o2 = os.path.join(self.goc, 'G2')
        md2 = os.path.join(o2, 'My Drive')
        self.dt = self.may.dt = os.path.join(md2, 'Desktop')
        os.makedirs(self.dt)
        self.p = os.path.join(self.dt, lo_drive.LOI_TAT)
        self.may.goc = [self.o, o2]
        loi = lambda: self.hoi_duong(loi=PermissionError(13, 'Access is denied'), chon=lambda p: p == md2)   # noqa: E731
        lam = self.ban_theo_ma()
        with self.subTest(ca='a-khong-tao'):
            truoc = self.chup_o()
            with loi():
                self.ld.co_the_bat_dau(TK)
            self.assertEqual(self.tt()['buoc'], 'san-sang')
            self.assertEqual(self.chup_o(), truoc)
            self.assertFalse(os.path.exists(self.p))
        with self.subTest(ca='b-khong-go'):
            viet(self.p, lam)                                             # lối tắt Bàn Việc ghi từ trước
            self.ld.tt['loi_tat'] = lam
            self.lap('1_DangLam')
            with loi():
                self.assertEqual(self.kiem()['buoc'], 'loi-tat-lap')      # kiem() chụp cả cây hai ổ giả: không đổi
            self.assertEqual(self.doc(), lam)

    def test_ban_moi_loi_doc_trong_goc_drive_van_la_goc_drive(self):
        """review-gop-v2 NÊN SỬA 1: bàn chưa từng thấy thư mục bàn, Drive đã đăng nhập, lỗi đọc bên trong gốc Drive (sau khi đã thấy My
        Drive): gốc đó vẫn là gốc Drive (cho-loi-tat, "Google Drive đã đăng nhập."), không cho-dang-nhap. B69: còn gốc lỗi đọc thì không
        kết luận chua-thay, vẫn cho-loi-tat; chẩn đoán ghi lý do lỗi cụ thể."""
        an = os.path.join(self.o, '.shortcut-targets-by-id', MA)
        ten = os.path.join(self.o, 'My Drive', 'Cuong')
        for ca, chon in (('thu-muc-an-cua-ma', lambda p: p == an), ('my-drive-ten', lambda p: p == ten),
                         ('ma-ten', lambda p: p == self.an() or p.startswith(self.an() + os.sep))):
            with self.subTest(ca=ca):
                self.moi_o()
                if ca == 'ma-ten':
                    os.makedirs(self.an())
                ld = self.tao()
                with self.hoi_duong(loi=PermissionError(13, 'Access is denied'), chon=chon):
                    t = self.kiem(ld)
                    self.assertTrue(ld.lenh('thu-lai', TK)['ok'])
                    sau = ld.trang_thai(TK)['buoc']
                self.assertEqual((t['buoc'], sau), ('cho-loi-tat', 'cho-loi-tat'))
                self.assertIn('Google Drive đã đăng nhập.', [d['cau'] for d in t['dong']])