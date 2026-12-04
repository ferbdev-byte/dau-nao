# -*- coding: utf-8 -*-
"""Bàn Việc tự cài Claude Code và bắt đăng nhập Claude lần đầu (tram/lo_claude.py, specs 025-b23-claude-bat-buoc, PR B23-1).

Mọi việc đụng máy đi qua một "máy" giả (research R9): tải, đối chứng, giữ tệp, chữ ký, chạy lệnh của claude giả, mở cửa sổ đăng nhập,
chỗ trống, số dựng Windows, nền máy, proxy. Claude giả là tệp rỗng trong thư mục tạm; mọi lời gọi tới nó đi qua máy giả và được ghi lại.
Không mạng (urlopen, create_connection bị chặn), không sinh tiến trình (subprocess của lo_claude bị chặn), không claude thật.
Đồng hồ và hàm chờ tiêm được: không bài nào ngủ thật. Số ca theo quickstart.md của spec 025.
"""
import ast
import inspect
import socket
from unittest import mock

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun Bàn Việc đã nạp)

try:
    import lo_claude
except ImportError:          # bản trước B23-1 chưa có mô-đun này: các bài báo hỏng từng bài một
    lo_claude = None

TEP = os.path.join(GOC, 'tram', 'lo_claude.py')
TK = {'quyen': [], 'luc': 1}
GOC_TAI = 'https://downloads.claude.ai/claude-code-releases'
EXE = b'claude-exe-gia-' * 64
BAM = hashlib.sha256(EXE).hexdigest()
NEN = 'win32-x64'
KY_DUNG = ('Valid', 'CN="Anthropic, PBC", O="Anthropic, PBC", L=San Francisco, S=California, C=US')
KHONG = object()
_NOI_THAT = socket.create_connection        # nối tới máy chủ giao diện thử ở 127.0.0.1 (các bài chặn create_connection)


def aj(**k):
    """Đầu ra JSON của `claude auth status --json`."""
    d = {'loggedIn': True, 'authMethod': 'claude.ai', 'email': 'bls.tranthimau@gmail.com', 'orgId': 'org-x', 'orgName': 'Cty', 'subscriptionType': 'max'}
    d.update(k)
    return json.dumps({a: b for a, b in d.items() if b is not KHONG})


DA_VAO, CHUA_VAO = (0, aj()), (1, aj(loggedIn=False, authMethod='none', email=KHONG))


def can():
    if lo_claude is None:
        raise AssertionError('thiếu tram/lo_claude.py (Bàn Việc chưa tự lo Claude Code)')


def doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


class Dong:
    def __init__(self, t=1_800_000_000.0):
        self.t = t

    def gio(self):
        return self.t

    def ngu(self, s):
        self.t += s


class TayGia:
    def __init__(self, may, p):
        self.may, self.p = may, p

    def bam(self):
        with open(self.p, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()

    def duong(self):
        return os.path.abspath(self.p)

    def dong(self):
        self.may.goi.append(('dong',))


class CuaSoGia:
    def __init__(self):
        self.ma, self.da_tat = None, False

    def poll(self):
        return self.ma

    def terminate(self):
        self.da_tat = True
        self.ma = 1


class MayGia:
    """Máy giả: ghi mọi lời gọi vào goi. claude: đường -> {'ver': (rc, out) | 'treo', 'auth': [(rc, out) | 'treo', ...]} (phần tử cuối lặp lại)."""

    def __init__(self, nha):
        self.nha, self.goi, self.claude = nha, [], {}
        self.stable, self.ban_cai = '2.1.326', '2.1.326'
        self.manifest = {'version': '2.1.326', 'platforms': {NEN: {'checksum': BAM, 'size': len(EXE)}}}
        self.exe = EXE
        self.loi = {}                     # 'stable' / 'manifest' / 'exe' -> mã loại LoiMang, hay danh sách mã (dùng lần lượt)
        self.loi_curl = None              # None: curl như urllib; khác: mã loại cho mọi lần curl
        self.doi_chung_ok, self.ky = True, KY_DUNG
        self.cai_rc, self.auth_sau_cai = 0, CHUA_VAO
        self.trong, self.build, self.nen, self.px = 10 * 1024 ** 3, 19045, NEN, ''
        self.sot = lambda: False
        self.cua_so = []
        self.cham = None                  # hàm(i) gọi giữa các khúc tải (đẩy đồng hồ giả, chụp trạng thái)
        self.buoc = None                  # hàm() gọi ở mỗi việc của máy (chụp bước)

    def _b(self):
        if self.buoc:
            self.buoc()

    def dat_claude(self, p, ban='2.1.326', ver=None, auth=DA_VAO):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').close()
        self.claude[p] = {'ver': ver if ver is not None else (0, '%s (Claude Code)' % ban), 'auth': list(auth) if isinstance(auth, list) else [auth]}

    @staticmethod
    def loai(url):
        return 'stable' if url.endswith('/stable') else 'manifest' if url.endswith('manifest.json') else 'exe'

    def _nd(self, loai):
        return self.stable.encode() if loai == 'stable' else json.dumps(self.manifest).encode() if loai == 'manifest' else self.exe

    def _tai(self, url, dich, toi_da, tien, loi):
        self._b()
        l = self.loai(url)
        e = loi.get(l) if isinstance(loi, dict) else loi
        if isinstance(e, list):
            e = e.pop(0) if e else None
        if e:
            raise lo_claude.LoiMang(e)
        b = self._nd(l)
        if len(b) > toi_da:
            raise lo_claude.LoiMang('la')
        k = max(1, len(b) // 4)
        with open(dich, 'wb') as f:
            for i in range(0, len(b), k):
                f.write(b[i:i + k])
                if tien:
                    tien(min(len(b), i + k))
                if self.cham:
                    self.cham(i)

    def tai(self, url, dich, het_gio, toi_da, tien=None):
        self.goi.append(('tai', url, toi_da, het_gio))
        self._tai(url, dich, toi_da, tien, self.loi)

    def tai_curl(self, url, dich, het_gio, toi_da, lan):
        self.goi.append(('curl', url, toi_da, lan))
        self._tai(url, dich, toi_da, None, self.loi if self.loi_curl is None else {'stable': self.loi_curl})

    def doi_chung(self):
        self.goi.append(('doi-chung',))
        return self.doi_chung_ok

    def khoa_tep(self, p):
        self.goi.append(('khoa', p))
        return TayGia(self, p)

    def chu_ky(self, p):
        self._b()
        self.goi.append(('ky', p))
        return self.ky

    def chay(self, args, het_gio):
        self._b()
        args = list(args)
        self.goi.append(('chay', tuple(args)))
        p = args[0]
        if args[1:] == ['install', 'stable']:
            if self.cai_rc != 0:
                return self.cai_rc, ''
            self.dat_claude(os.path.join(self.nha, '.local', 'bin', 'claude.exe'), self.ban_cai, auth=self.auth_sau_cai)
            return 0, 'Claude Code successfully installed!'
        c = self.claude.get(p)
        if c is None or not os.path.isfile(p):
            return None, ''
        if args[1:] == ['--version']:
            return (None, '') if c['ver'] == 'treo' else c['ver']
        if args[1:] == ['auth', 'status', '--json']:
            a = c['auth'][0] if len(c['auth']) == 1 else c['auth'].pop(0)
            return (None, '') if a == 'treo' else a
        raise AssertionError('lệnh lạ tới claude giả: %r' % (args,))

    def mo_dang_nhap(self, args):
        self.goi.append(('dang-nhap', tuple(args)))
        w = CuaSoGia()
        self.cua_so.append(w)
        return w

    def cho_trong(self, p):
        self._b()
        return self.trong

    def phien_ban_windows(self):
        return self.build

    def nen_may(self):
        return self.nen

    def proxy(self):
        return self.px

    def con_chay(self, p):
        return self.sot()

    # tiện cho bài
    def lenh_claude(self):
        return [x[1] for x in self.goi if x[0] == 'chay']

    def so_cai(self):
        return sum(1 for a in self.lenh_claude() if list(a[1:]) == ['install', 'stable'])

    def so_tai(self, loai='stable'):
        return sum(1 for x in self.goi if x[0] in ('tai', 'curl') and self.loai(x[1]) == loai)


class _Nen(unittest.TestCase):
    """Một LoClaude với máy giả, đồng hồ giả, thư mục làm việc tạm có hộp thư. Mạng và tiến trình thật bị chặn suốt bài."""

    def setUp(self):
        can()
        self.T = tempfile.mkdtemp(prefix='lo-claude-', dir=TMP)
        self.nha = os.path.join(self.T, 'nha')
        self.goc = os.path.join(self.T, 'BanViec')
        self.thu_muc = os.path.join(self.T, 'NhanvienD')
        os.makedirs(os.path.join(self.thu_muc, '_hop-thu'))
        self.local = os.path.join(self.nha, '.local', 'bin', 'claude.exe')
        self.npm = os.path.join(self.T, 'AppData', 'npm', 'claude.cmd')
        self.winget = os.path.join(self.T, 'WinGet', 'Links', 'claude.exe')
        self.ung = [self.winget, self.local, self.npm]
        self.dong = Dong()
        self.may = MayGia(self.nha)
        for p in (mock.patch('urllib.request.urlopen', side_effect=AssertionError('bài không được lên mạng')),
                  mock.patch('socket.create_connection', side_effect=AssertionError('bài không được lên mạng')),
                  mock.patch.object(lo_claude.subprocess, 'run', side_effect=AssertionError('bài không được chạy tiến trình thật')),
                  mock.patch.object(lo_claude.subprocess, 'Popen', side_effect=AssertionError('bài không được chạy tiến trình thật'))):
            p.start()
            self.addCleanup(p.stop)
        self.nhat = []
        self.lo = self.tao()

    def tao(self, **k):
        d = dict(may=self.may, goc=self.goc, nha=self.nha, ung_vien=lambda: list(self.ung), gio=self.dong.gio, ngu=self.dong.ngu,
                 nen=lambda f: f(), ghi=self.nhat.append)
        d.update(k)
        return lo_claude.LoClaude(**d)

    def ban_nay(self, **k):
        with open(os.path.join(self.thu_muc, '_hop-thu', 'ban-nay.json'), 'w', encoding='utf-8') as f:
            json.dump(dict({'v': 1, 'ten': 'NhanvienD'}, **k), f)

    def cap(self, co=True):
        """Bàn đã đánh dấu "đã cấp Claude" (hay bỏ dấu), thư mục đã đặt."""
        if co:
            self.ban_nay(claude_da_cap=True)
        else:
            self.ban_nay()
        self.lo.dat_thu_muc(self.thu_muc)

    def tep_tt(self):
        return json.loads(doc(os.path.join(self.goc, 'lo-claude.json')))

    def ghi_tt(self, **k):
        os.makedirs(self.goc, exist_ok=True)
        with open(os.path.join(self.goc, 'lo-claude.json'), 'w', encoding='utf-8') as f:
            json.dump(dict({'v': 2, 'da_dang_nhap': False, 'luc_dang_nhap': 0, 'cai_dau_xong': False, 'luc_cai': 0, 'ban_cai': '', 'xac_minh': '',
                            'nen': {'ngay': '', 'so_luot': 0, 'lan_sau': 0}}, **k), f)

    def co_claude(self, auth=CHUA_VAO, **k):
        self.may.dat_claude(self.local, '2.1.326', auth=auth, **k)

    def mat_mang(self, doi_chung=False):
        self.may.loi, self.may.loi_curl, self.may.doi_chung_ok = {'stable': ['ket-noi'] * 1000}, 'ket-noi', doi_chung


# ================================================================ T012: phần cài (ca 1-20, 36, 41, 42, 62)

class LoClaudeCai(_Nen):

    def test_ca1_may_sach_cai_ban_goc_dung_lenh_va_xac_minh(self):
        buoc = []
        self.may.buoc = lambda: buoc.append(self.lo.buoc)
        self.lo.luot()
        dl = os.path.join(self.goc, 'tam-claude', 'claude.exe')
        self.assertIn(('chay', (dl, 'install', 'stable')), self.may.goi)
        self.assertEqual(self.may.so_cai(), 1)
        self.assertEqual((self.lo.co, self.lo.duong, self.lo.ban, self.lo.xac_minh, self.lo.cach_cai), (True, self.local, '2.1.326', 'da', 'chinh'))
        ds = [b for i, b in enumerate(buoc) if i == 0 or buoc[i - 1] != b]
        self.assertEqual([b for b in ds if b != 'tim'], ['kiem-may', 'tai', 'kiem-tep', 'cai', 'kiem-sau-cai', 'kiem-dang-nhap'])
        self.assertFalse(os.path.exists(dl))                                            # tệp tạm đã xoá
        self.assertEqual((self.lo.dang_nhap, self.lo.buoc), ('khong', 'chua-dang-nhap'))

    def test_ca1_giu_tep_tu_luc_kiem_toi_khi_cai_xong(self):
        self.lo.luot()
        g = [x[0] if x[0] != 'chay' else 'cai' if x[1][1:] == ('install', 'stable') else 'chay' for x in self.may.goi]
        self.assertLess(g.index('khoa'), g.index('ky'))
        self.assertLess(g.index('ky'), g.index('cai'))
        self.assertLess(g.index('cai'), g.index('dong'))                                  # giữ tệp tới khi lệnh cài thoát

    def test_ca2_phan_tram_va_khong_chan_ban_chua_danh_dau(self):
        self.cap(False)
        thay = []
        self.may.cham = lambda i: (self.dong.ngu(2), thay.append((self.lo.phan_tram, self.lo.chan())))
        self.lo.luot()
        self.assertGreaterEqual(len({p for p, _ in thay if p is not None}), 2)
        self.assertEqual({c for _, c in thay}, {''})

    def test_ca3_ca8_nguon_treo_mang_cham_tran_20_phut(self):
        self.may.loi = {'exe': ['cham'] * 10}
        self.lo.luot()
        self.assertEqual((self.lo.buoc, self.lo.loi, self.may.so_cai()), ('loi-cai', 'mang-cham', 0))
        self.assertEqual(self.lo.trang_thai(None)['cau'], lo_claude.CAU['mang-cham'])
        self.may = MayGia(self.nha)                                                      # nguồn treo: đồng hồ chạy quá 20 phút giữa lượt
        self.may.cham = lambda i: self.dong.ngu(400)
        lo = self.tao()
        bat = self.dong.t
        lo.luot(thu_lai=True)
        self.assertEqual((lo.buoc, lo.loi, self.may.so_cai()), ('loi-cai', 'mang-cham', 0))
        self.assertLess(self.dong.t - bat, 1200 + 3 * 400)

    def test_ca4_dia_chi_hang_va_chuyen_huong_http(self):
        self.lo.luot()
        url = [x[1] for x in self.may.goi if x[0] in ('tai', 'curl')]
        self.assertEqual(url, [GOC_TAI + '/stable', GOC_TAI + '/2.1.326/manifest.json', GOC_TAI + '/2.1.326/win32-x64/claude.exe'])
        nd = doc(TEP)
        self.assertIn("'https://downloads.claude.ai/claude-code-releases'", nd)
        self.assertIn('ChiHttps', nd)                                                     # chuyển hướng sang http:// bị từ chối như lo_drive
        import lo_drive
        with self.assertRaises(lo_drive.LoiTai):
            lo_drive.ChiHttps().redirect_request(None, None, 302, 'Found', {}, 'http://downloads.claude.ai/x')

    def test_ca5_tran_co_urllib_va_curl(self):
        self.lo.luot()
        toi = {self.may.loai(x[1]): x[2] for x in self.may.goi if x[0] == 'tai'}
        self.assertEqual(toi, {'stable': 64, 'manifest': 64 * 1024, 'exe': len(EXE)})
        ts = lo_claude.tham_so_curl(r'C:\Windows\System32\curl.exe', GOC_TAI + '/stable', r'C:\t\stable', 64, 30, '', 0)
        self.assertEqual(ts[0], r'C:\Windows\System32\curl.exe')
        self.assertEqual(ts[ts.index('--max-filesize') + 1], '64')
        self.assertEqual(ts[ts.index('--proto') + 1], '=https')
        self.assertEqual(ts[ts.index('--proto-redir') + 1], '=https')
        self.assertEqual(ts[ts.index('--max-redirs') + 1], '5')
        self.assertEqual(ts[ts.index('--max-time') + 1], '30')
        for c in ('--fail', '--location'):
            self.assertIn(c, ts)
        self.assertNotIn('--ssl-revoke-best-effort', ts)
        self.assertIn('--ssl-revoke-best-effort', lo_claude.tham_so_curl('curl.exe', GOC_TAI + '/stable', 'x', 64, 30, '', 1))
        for sua in (lambda m: setattr(m, 'stable', '2.1.326' + ' ' * 80),                 # số bản quá 64 byte
                    lambda m: m.manifest.update(pad='x' * 70000),                          # manifest quá 64 KB
                    lambda m: m.manifest['platforms'][NEN].update(size=601 * 1024 * 1024),  # exe quá 600 MB
                    lambda m: setattr(m, 'exe', EXE + b'thua')):                           # exe khác size
            self.may = MayGia(self.nha)
            if os.path.exists(self.local):
                os.remove(self.local)                                                     # máy sạch cho từng ca quá cỡ
            sua(self.may)
            lo = self.tao()
            lo.luot(thu_lai=True)
            self.assertEqual((self.may.so_cai(), lo.buoc), (0, 'loi-cai'))
            self.assertEqual(self.may.so_tai('exe') if self.may.manifest['platforms'][NEN]['size'] > 600 * 1024 * 1024 else 0, 0)

    def test_ca6_mat_mang_3_lan_chinh_2_lan_curl(self):
        self.mat_mang()
        self.cap(True)
        self.lo.luot()
        self.assertEqual([x[0] for x in self.may.goi if x[0] in ('tai', 'curl')], ['tai'] * 3 + ['curl'] * 2)
        self.assertEqual([x[3] for x in self.may.goi if x[0] == 'curl'], [0, 1])
        self.assertEqual((self.lo.buoc, self.lo.loi), ('loi-cai', 'mat-mang'))
        t = self.lo.trang_thai(TK)
        self.assertEqual((t['chan'], t['nhac_ma'], t['nhac']), ('', 'mat-mang', lo_claude.CAU['mat-mang']))
        self.assertIn('thu-lai', t['nut'])

    def test_ca7_bi_chan(self):
        self.mat_mang(doi_chung=True)                                                     # đối chứng được, Anthropic không vào được
        self.lo.luot()
        self.assertEqual(self.lo.loi, 'bi-chan')
        self.may = MayGia(self.nha)
        self.may.stable = '<html>trang chặn</html>'                                       # trả HTML: không đúng dạng số bản
        lo = self.tao()
        lo.luot(thu_lai=True)
        self.assertEqual((lo.loi, self.may.so_cai()), ('bi-chan', 0))
        self.may = MayGia(self.nha)
        self.may.loi, self.may.loi_curl = {'stable': ['la'] * 10}, 'la'                   # chuyển hướng http, lỗi HTTP
        lo = self.tao()
        lo.luot(thu_lai=True)
        self.assertEqual(lo.loi, 'bi-chan')

    def test_ca9_nhip_luot_nen_va_tran_4_luot(self):
        self.dong.t = t0 = time.mktime(time.strptime('2027-01-15 00:10', '%Y-%m-%d %H:%M'))   # cả bài trong một ngày theo giờ máy
        self.mat_mang()
        self.lo.luot()                                                                    # lượt đầu của máy: không tính trần
        self.assertEqual(self.may.so_tai(), 5)
        self.assertTrue(self.tep_tt()['cai_dau_xong'])

        def luot_sau(giay):
            self.dong.t = t0 + giay
            n = self.may.so_tai()
            self.lo.luot()
            return self.may.so_tai() > n
        self.assertFalse(luot_sau(600))                                                   # chưa đủ 30 phút: chỉ kiểm
        self.assertTrue(luot_sau(1900))                                                   # lượt nền 1 sau 30 phút
        self.assertFalse(luot_sau(1900 + 3600))
        self.assertTrue(luot_sau(1900 + 7300))                                            # lượt nền 2 sau 2 giờ
        self.assertFalse(luot_sau(1900 + 7300 + 14400))
        self.assertTrue(luot_sau(1900 + 7300 + 21700))                                    # lượt nền 3 sau 6 giờ
        self.assertTrue(luot_sau(1900 + 7300 + 21700 * 2))                                # lượt nền 4
        self.assertFalse(luot_sau(1900 + 7300 + 21700 * 3))                               # quá 4 lượt nền trong ngày
        n = self.may.so_tai()
        self.lo.luot(thu_lai=True)                                                        # Thử lại chạy ngay, không tính trần
        self.assertGreater(self.may.so_tai(), n)
        self.assertEqual(self.tep_tt()['nen']['so_luot'], 4)
        self.dong.t = t0 + 86400 + 600                                                    # hôm sau: lượt nền chạy lại
        lo = self.tao()
        lo.luot()
        self.assertEqual(self.tep_tt()['nen']['so_luot'], 1)

    def test_ca9b_mo_lai_sau_tran_giu_loi_va_thu_lai(self):
        # review PHẢI SỬA 2 (FR-006): hết trần lượt nền trong ngày, mở lại Bàn Việc vẫn còn câu lỗi và nút Thử lại
        self.dong.t = t0 = time.mktime(time.strptime('2027-01-15 00:10', '%Y-%m-%d %H:%M'))
        self.mat_mang()
        self.lo.luot()
        for giay in (1900, 9200, 30900, 52600):                                          # bốn lượt nền theo nhịp, như ca 9
            self.dong.t = t0 + giay
            self.lo.luot()
        self.assertEqual(self.tep_tt()['nen']['so_luot'], 4)
        self.dong.t = t0 + 74300                                                          # vẫn trong ngày
        n = self.may.so_tai()
        lo = self.tao()                                                                   # tắt rồi mở lại Bàn Việc cùng ngày
        lo.luot()
        self.assertEqual(self.may.so_tai(), n)                                            # trần ngày giữ nguyên
        tt = lo.trang_thai(True)
        self.assertEqual((tt['buoc'], tt['loi']), ('loi-cai', 'cai-hong'))
        self.assertIn('thu-lai', tt['nut'])
        self.may.build = 10000                                                            # máy không hỗ trợ: nói đúng là không hỗ trợ
        lo = self.tao()
        lo.luot()
        self.assertEqual(lo.trang_thai(True)['buoc'], 'khong-ho-tro')

    def test_ca10_thu_lai_hai_lan_lien(self):
        self.cap(True)
        r = []
        self.may.cham = lambda i: r.append(self.lo.lenh('thu-lai')) if not r else None
        self.assertEqual(self.lo.lenh('thu-lai'), {'ok': True})
        self.assertEqual(r, [{'loi': 'Đang cài, chờ chút.'}])
        self.assertEqual(self.may.so_cai(), 1)

    def test_ca11_tep_sai_khong_cai(self):
        self.may.manifest['platforms'][NEN]['checksum'] = '0' * 64
        self.lo.luot()
        self.assertEqual((self.may.so_cai(), self.lo.loi), (0, 'sai-tep'))
        self.assertEqual(self.may.so_tai('exe'), 4)                                       # mỗi cách thử lại tối đa một lần rồi sang cách kế
        for ky in (('Valid', 'CN="x, O=Anthropic, PBC, y", O=Evil'), ('NotSigned', 'O="Anthropic, PBC"'), ('Valid', 'O=Anthropic')):
            self.may = MayGia(self.nha)
            self.may.ky = ky
            lo = self.tao()
            lo.luot(thu_lai=True)
            self.assertEqual((self.may.so_cai(), lo.loi), (0, 'sai-tep'), ky)
        self.may = MayGia(self.nha)
        lo = self.tao()
        lo.luot(thu_lai=True)
        self.assertEqual((self.may.so_cai(), lo.xac_minh), (1, 'da'))

    def test_ca12_du_phong_khong_lay_duoc_manifest_ban_da_cai(self):
        self.may.loi = {'stable': ['ket-noi'] * 3}                                        # cách chính hỏng, curl được
        self.may.ban_cai = '2.1.330'                                                      # lệnh cài lên bản khác bản đã kiểm
        cu_curl, cu_tai = self.may.tai_curl, self.may.tai

        def curl(url, *a):
            if '2.1.330' in url:
                raise lo_claude.LoiMang('ket-noi')
            return cu_curl(url, *a)

        def tai(url, *a, **k):
            if '2.1.330' in url:
                raise lo_claude.LoiMang('ket-noi')
            return cu_tai(url, *a, **k)
        self.may.tai_curl, self.may.tai = curl, tai
        self.lo.luot()
        self.assertTrue(self.lo.co)
        self.assertEqual((self.lo.cach_cai, self.lo.xac_minh, self.lo.ban), ('du-phong', 'chua', '2.1.330'))

    def test_ca13_ra_ma_cam(self):
        nd = doc(TEP)
        for cam in ('install.ps1', 'install.cmd', 'iex ', 'Invoke-Expression', 'settings.json', 'Set-ExecutionPolicy', '.credentials', '.claude.json',
                    'runas', 'setup-token', '--console', '--email', 'shell=True'):
            self.assertNotIn(cam, nd, cam)

    def test_ca14_proxy_cho_curl(self):
        ts = lo_claude.tham_so_curl('curl.exe', GOC_TAI + '/stable', 'x', 64, 30, 'http://10.0.0.1:3128', 0)
        self.assertEqual(ts[ts.index('--proxy') + 1], 'http://10.0.0.1:3128')
        ts = lo_claude.tham_so_curl('curl.exe', GOC_TAI + '/stable', 'x', 64, 30, '10.0.0.1:3128', 0)
        self.assertEqual(ts[ts.index('--proxy') + 1], '10.0.0.1:3128')
        for la in ('socks5://x:1', 'http://x:1 --output C:\\x', '-K C:\\x', 'http://x', 'http://u:p@x:1', '', None, 5):
            self.assertNotIn('--proxy', lo_claude.tham_so_curl('curl.exe', GOC_TAI + '/stable', 'x', 64, 30, la, 0), la)
        self.assertEqual(lo_claude.loc_proxy('http://proxy.cty.vn:8080'), 'http://proxy.cty.vn:8080')
        self.assertEqual(lo_claude.loc_proxy('ftp://x:1'), '')
        self.may.px = 'http://10.0.0.1:3128'
        self.assertEqual(self.may.proxy(), 'http://10.0.0.1:3128')

    def test_ca15_o_day(self):
        self.may.trong = 1024 ** 3
        self.lo.luot()
        self.assertEqual((self.lo.buoc, self.lo.loi, self.may.so_tai()), ('loi-cai', 'o-day', 0))

    def test_ca16_may_khong_ho_tro(self):
        self.cap(True)
        for build, nen in ((16299, NEN), (19045, 'win32-ia32'), (19045, '')):
            self.may.build, self.may.nen = build, nen
            self.lo.luot(thu_lai=True)
            self.assertEqual((self.lo.buoc, self.may.so_tai()), ('khong-ho-tro', 0))
            t = self.lo.trang_thai(TK)
            self.assertEqual((t['chan'], t['nhac_ma'], t['nhac']), ('', 'khong-ho-tro', lo_claude.CAU['khong-ho-tro']))
            self.assertEqual(self.lo.ke()['buoc'], 'khong-ho-tro')

    def test_ca17_da_co_ban_dung_duoc(self):
        self.co_claude(auth=DA_VAO)
        self.lo.luot()
        self.assertEqual((self.may.so_tai(), self.may.so_cai(), self.lo.duong, self.lo.co), (0, 0, self.local, True))
        self.assertEqual((self.lo.dang_nhap, self.lo.buoc), ('co', 'san-sang'))

    def test_ca18_moi_duong_ung_vien(self):
        self.may.dat_claude(self.winget, '2.1.200')                                       # bản duy nhất dưới tối thiểu: cài bản gốc
        self.lo.luot()
        self.assertEqual((self.may.so_cai(), self.lo.duong), (1, self.local))
        self.may = MayGia(self.nha)                                                       # auth status thoát 2: không dùng được
        os.remove(self.local)
        self.may.dat_claude(self.winget, '2.1.326', auth=(2, ''))
        self.tao().luot()
        self.assertEqual(self.may.so_cai(), 1)
        self.may = MayGia(self.nha)                                                       # WinGet hỏng đứng trước + .local tốt: dùng .local
        self.may.dat_claude(self.winget, '2.1.326', ver=(1, 'lỗi'))
        self.co_claude()
        lo = self.tao()
        lo.luot()
        self.assertEqual((self.may.so_cai(), lo.duong), (0, self.local))
        self.may = MayGia(self.nha)                                                       # npm dùng được: dùng npm
        os.remove(self.local)
        os.remove(self.winget)
        self.may.dat_claude(self.npm, '2.1.320')
        lo = self.tao()
        lo.luot()
        self.assertEqual((self.may.so_cai(), lo.duong), (0, self.npm))
        self.may = MayGia(self.nha)                                                       # npm dưới tối thiểu: cài bản gốc, câu thay-ban-npm
        self.may.dat_claude(self.npm, '2.1.100')
        lo = self.tao()
        lo.luot()
        self.assertEqual((self.may.so_cai(), lo.duong), (1, self.local))
        self.assertEqual(lo.trang_thai(None)['cau'], 'Đã cài Claude Code 2.1.326. ' + lo_claude.CAU['thay-ban-npm'])
        self.dong.t += 601
        self.assertNotIn('Đã cài', lo.trang_thai(None)['cau'])                           # câu đã cài hiện 10 phút rồi thôi (C14)

    def test_ca18_ba_ket_qua_khong_ro_thi_khong_cai(self):
        self.co_claude(ver='treo')                                                        # --version treo: không rõ
        self.lo.luot()
        self.assertEqual((self.may.so_cai(), self.may.so_tai(), self.lo.buoc), (0, 0, 'chua-kiem-duoc'))
        self.assertEqual(self.lo.trang_thai(None)['nhac_ma'], 'chua-kiem-duoc')
        n = len(self.may.lenh_claude())
        for _ in range(3):                                                                # thử lại 3 lần cách 1 phút
            self.dong.t += 61
            self.lo.nhip()
        self.assertEqual(len(self.may.lenh_claude()), n + 3)
        self.dong.t += 61
        self.lo.nhip()
        self.assertEqual(len(self.may.lenh_claude()), n + 3)                              # rồi theo nhịp kiểm 10 phút
        self.dong.t += 600
        self.lo.nhip()
        self.assertEqual((len(self.may.lenh_claude()), self.may.so_cai()), (n + 4, 0))
        self.may = MayGia(self.nha)                                                       # auth status hết giờ: không cài
        self.co_claude(auth='treo')
        lo = self.tao()
        lo.luot()
        self.assertEqual((self.may.so_cai(), lo.dang_nhap), (0, 'khong-ro'))
        self.may = MayGia(self.nha)                                                       # tệp ở đường đang dùng mất: lượt kiểm kế cài lại
        self.co_claude()
        lo = self.tao()
        lo.luot()
        self.assertEqual((lo.co, self.may.so_cai()), (True, 0))
        os.remove(self.local)
        self.dong.t += 601
        lo.nhip()
        self.assertEqual((self.may.so_cai(), lo.co), (1, True))

    def test_ca19_lenh_cai_cu_con_sot(self):
        bat = self.dong.t
        self.may.sot = lambda: True
        self.lo.luot()
        self.assertEqual((self.may.so_cai(), self.lo.loi), (0, 'cai-hong'))
        self.assertGreaterEqual(self.dong.t - bat, 300)
        self.assertLess(self.dong.t - bat, 400)
        self.may = MayGia(self.nha)
        het = self.dong.t + 120
        self.may.sot = lambda: self.dong.t < het                                          # lệnh cũ thoát sau 2 phút: lượt chạy tiếp
        self.tao().luot(thu_lai=True)
        self.assertEqual(self.may.so_cai(), 1)

    def test_ca20_lenh_kiem_chi_hai_dang(self):
        self.may.dat_claude(self.winget, '2.1.200')
        self.cap(True)
        self.lo.luot()
        self.dong.t += 601
        self.lo.nhip()
        self.lo.sau_loi(False)
        dl = os.path.join(self.goc, 'tam-claude', 'claude.exe')
        for a in self.may.lenh_claude():
            if a[0] == dl:
                self.assertEqual(list(a[1:]), ['install', 'stable'])
            else:
                self.assertIn(list(a[1:]), (['--version'], ['auth', 'status', '--json']), a)
        self.assertEqual(tram.CO_RAO, ('--tools', 'Read,Glob,Edit,Write', '--restricted', '--strict-mcp-config'))

    def test_ca36_vao_ca_muon_sau_khi_cai(self):
        import khoi_dong as kd
        st = {'luong': [], 'vao': [], 'loi_ca': [], 'da_vao': False}
        ds = [{'ten': 'claude-1', 'vai': '', 'nguon': 'claude'}]
        goi = []
        self.addCleanup(giao_dien.S.pop, 'tro_ly', None)
        with mock.patch.object(kd.tram, 'vao_ca', lambda *a, **k: []), mock.patch.object(kd.tram, 'chay', lambda *a, **k: goi.append((a, k))):
            kd.nhip_tro_ly(st, {'thu_muc': self.thu_muc}, ds, None, [], None, lambda t: print, self.lo)    # chưa có Claude: chưa vào ca
            self.assertEqual((st['luong'], goi), ([], []))
            self.assertIs(giao_dien.S.get('tro_ly'), False)                                # trang nói chưa có trợ lý, không nói trợ lý đã dừng (review PHẢI SỬA 1)
            self.lo.luot()                                                                # Bàn Việc vừa cài xong
            self.assertTrue(self.lo.co)
            kd.nhip_tro_ly(st, {'thu_muc': self.thu_muc}, ds, None, [], None, lambda t: print, self.lo)
            for th in st['luong']:
                th.join(5)
        self.assertEqual(len(st['luong']), 1)
        self.assertEqual(goi[0][0][2], self.local)                                         # tác nhân dùng đúng đường vừa cài
        self.assertTrue(callable(goi[0][1]['duoc_nhan']) and callable(goi[0][1]['sau_loi']))
        self.assertTrue(st['da_vao'])
        self.assertIs(giao_dien.S.get('tro_ly'), True)

    def test_ca41_khong_sinh_tien_trinh_that(self):
        self.lo.luot()
        self.lo.lenh('dang-nhap')
        lo = lo_claude.LoClaude(may=None, goc=self.goc, nha=self.nha, ung_vien=lambda: list(self.ung), gio=self.dong.gio, ngu=self.dong.ngu, nen=lambda f: f())
        lo.luot(thu_lai=True)
        lo.nhip()
        self.assertFalse(lo.co)
        if os.name != 'nt':
            self.assertIsNone(lo_claude.LoClaude(goc=self.goc).may)                       # máy khác Windows: không có máy thật

    def test_tep_trang_thai_v2_va_tep_hong(self):
        self.lo.luot()
        j = self.tep_tt()
        self.assertEqual(set(j), {'v', 'da_dang_nhap', 'luc_dang_nhap', 'cai_dau_xong', 'luc_cai', 'ban_cai', 'xac_minh', 'nen'})
        self.assertEqual((j['v'], j['ban_cai'], j['xac_minh'], set(j['nen'])), (2, '2.1.326', 'da', {'ngay', 'so_luot', 'lan_sau'}))
        txt = json.dumps(j)
        self.assertNotIn('@', txt)
        self.assertNotIn('claude.exe', txt)
        with open(os.path.join(self.goc, 'lo-claude.json'), 'w', encoding='utf-8') as f:
            f.write('{hỏng')
        lo = self.tao()
        self.assertTrue(lo.tt['da_dang_nhap'] and lo.tt['cai_dau_xong'])
        self.assertEqual(self.tep_tt()['v'], 2)                                           # ghi lại đúng dạng


class LoClaudeKhoiDong(unittest.TestCase):
    """khoi_dong.main dựng LoClaude ngay đầu (R3), không trên máy chủ (C9); lượt cài lỗi hay treo không làm Bàn Việc thoát."""

    def setUp(self):
        can()
        import khoi_dong
        self.kd = khoi_dong
        cu = list(sys.argv)
        self.addCleanup(lambda: sys.argv.__setitem__(slice(None), cu))
        self.addCleanup(giao_dien.S.pop, 'lo_claude', None)
        sys.argv[:] = ['BanViec.exe', '--nen']

    def _main(self, la_may_chu):
        kd, goi = self.kd, []

        class LoGia:
            def __init__(self, *a, **k):
                goi.append('dung')

            def bat_dau(self):
                goi.append('bat_dau')
        with mock.patch.object(kd, 'GOC', tempfile.mkdtemp(dir=TMP)), \
                mock.patch.object(kd, 'tiep_quan', lambda nen=False: False), \
                mock.patch.object(kd.giao_dien, 'dang_chay', lambda cong: False), \
                mock.patch.object(kd.may_cai, 'go_loi_tat_cu', lambda *a, **k: 'khong-co'), \
                mock.patch.object(kd, 'doc_cau_hinh', lambda: (goi.append('doc_cau_hinh'), None)[1]), \
                mock.patch.object(kd, 'cai_dat', lambda: (goi.append('cai_dat'), None)[1]), \
                mock.patch.object(kd, 'la_may_chu', lambda: la_may_chu, create=True), \
                mock.patch.object(lo_claude, 'LoClaude', LoGia), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(kd.main(), 2)
        return goi

    def test_ca1_luot_cai_bat_dau_truoc_cai_dat(self):
        self.assertEqual(self._main(False), ['dung', 'bat_dau', 'doc_cau_hinh', 'cai_dat'])

    def test_ca64_khong_bat_tren_may_chu(self):
        self.assertEqual(self._main(True), ['doc_cau_hinh', 'cai_dat'])
        self.assertIn('la_may_chu()', inspect.getsource(self.kd.cai_dat))                # cùng một phép thử "đây là máy chủ"

    def test_ca64_truoc_dat_thu_muc_khong_doc_ban_nay(self):
        doc_bn = []
        lo = lo_claude.LoClaude(may=None, ban_nay=lambda tm: (doc_bn.append(tm), {'claude_da_cap': True})[1], goc=tempfile.mkdtemp(dir=TMP))
        self.assertEqual((lo.chan(), lo.da_cap(), doc_bn), ('', False, []))

    def test_luot_cai_loi_hay_treo_khong_lam_bang_viec_thoat(self):
        """Giao ước người canh (spec 027 FR-034, FR-035; R3 spec 025): lượt cài chạy ở luồng riêng, lỗi hay treo không chặn main."""
        kd = self.kd
        cho = threading.Event()
        self.addCleanup(cho.set)

        class LoTreo:
            def __init__(self, *a, **k):
                pass

            def bat_dau(self):
                threading.Thread(target=cho.wait, daemon=True).start()
        with mock.patch.object(kd, 'la_may_chu', lambda: False, create=True), mock.patch.object(lo_claude, 'LoClaude', LoTreo):
            t = time.time()
            lo = kd.bat_lo_claude()
            self.assertLess(time.time() - t, 2)
            self.assertIs(giao_dien.S.get('lo_claude'), lo)

        class LoHong:
            def __init__(self, *a, **k):
                raise RuntimeError('hỏng')
        giao_dien.S.pop('lo_claude', None)
        with mock.patch.object(kd, 'la_may_chu', lambda: False, create=True), mock.patch.object(lo_claude, 'LoClaude', LoHong), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(kd.bat_lo_claude())
        self.assertIsNone(giao_dien.S.get('lo_claude'))

    def test_b27_khong_bat_dau_truoc_dau_da_len(self):
        """LoClaude không bắt đầu trước dấu đã lên; chưa đăng nhập Claude không chặn dấu (spec 025 FR-030, FR-032; spec 027 FR-034, FR-035).
        Từ B28, main() chỉ giữ khoá, phần chạy ở _main_giu_khoa: bản mới của một lượt thay không bật LoClaude ở đó mà ở chay_ca, sau dấu.
        Bài theo hành vi: test_ban_viec.ChotMainB27 (test_b23_lo_claude_chi_bat_sau_dau, test_rieng_b27_vao_ca_hong_khong_chan_dau)."""
        src = inspect.getsource(self.kd._main_giu_khoa)
        self.assertLess(src.index('chot_luot('), src.index('bat_lo_claude('))
        src = inspect.getsource(self.kd.chay_ca)
        self.assertLess(src.index('ghi_da_len()'), src.index('bat_lo_claude('))


# ================================================================ T013: đăng nhập, chặn, nhắc, tác nhân, khoá (ca 21-35, 37-40, 44, 58-61, 63, 65, 66)

class LoClaudeAuth(unittest.TestCase):
    """Bảng FR-010: mỗi dòng một ca (hàm thuần ket_qua_auth)."""

    def setUp(self):
        can()

    def kq(self, rc, out, now=1_800_000_000):
        return lo_claude.ket_qua_auth(rc, out, now)

    def test_ca21_bang_fr010(self):
        qua, con = '2026-01-01T00:00:00Z', '2027-12-31T00:00:00Z'
        bang = [((0, aj()), 'co'), ((0, aj(loginExpiresAt=con)), 'co'), ((0, aj(loginExpiresAt=qua)), 'khong'),
                ((0, aj(loggedIn=KHONG)), 'co'), ((0, aj(loggedIn=KHONG, loginExpiresAt=qua)), 'khong'), ((0, aj(loggedIn='yes')), 'co'),
                ((0, aj(loggedIn=False)), 'khong-ro'), ((0, '{hỏng'), 'co'), ((0, ''), 'co'), ((1, aj(loggedIn=False)), 'khong'), ((1, 'x'), 'khong'),
                ((2, aj()), 'khong-ro'), ((None, ''), 'khong-ro'), ((127, ''), 'khong-ro')]
        for (rc, out), mong in bang:
            self.assertEqual(self.kq(rc, out)['dang_nhap'], mong, (rc, out))
        self.assertEqual(self.kq(0, aj(loginExpiresAt=1_700_000_000_000))['dang_nhap'], 'khong')     # mốc dạng mili giây
        self.assertEqual(self.kq(0, aj(loginExpiresAt=1_900_000_000))['dang_nhap'], 'co')

    def test_ca21_ghi_dau_da_dang_nhap(self):
        self.assertTrue(self.kq(0, aj())['ghi_dau'])
        self.assertTrue(self.kq(0, aj(loginExpiresAt='2026-01-01T00:00:00Z'))['ghi_dau'])           # C11: loggedIn đúng mà mốc đã qua
        self.assertTrue(self.kq(0, '{hỏng')['ghi_dau'])
        for rc, out in ((0, aj(loggedIn=False)), (1, aj(loggedIn=False)), (None, ''), (2, aj()), (0, aj(loggedIn=KHONG, loginExpiresAt='2026-01-01T00:00:00Z'))):
            self.assertFalse(self.kq(rc, out)['ghi_dau'], (rc, out))

    def test_ca22_loc_truong(self):
        k = self.kq(0, aj())
        self.assertEqual(set(k), {'dang_nhap', 'cach', 'email', 'ghi_dau'})
        self.assertEqual((k['cach'], k['email']), ('claude.ai', 'bls.tranthimau@gmail.com'))
        self.assertEqual(self.kq(0, aj(authMethod='la-lam'))['cach'], 'khong-ro')
        for e in ("a'b@x.vn", 'a b@x.vn', 'a@b', '@x.vn', 'a@@x.vn', 'a@x.vn<', 'x' * 65 + '@x.vn', 'a@' + 'x' * 100 + '.vn', 'a\x01@x.vn', 'à@x.vn',
                  'a\\b@x.vn', 'a@x_y.vn', None, 5):
            self.assertEqual(lo_claude.loc_email(e), '', e)
        self.assertEqual(lo_claude.loc_email('NhanvienD.Tran+1@cty.com.vn'), 'NhanvienD.Tran+1@cty.com.vn')

    def test_quyet_chan_thuan(self):
        q = lo_claude.quyet_chan
        self.assertEqual(q(True, False, 'khong-ro', False, True), 'cho-cai')
        self.assertEqual(q(True, True, 'khong', False, False), 'dang-nhap')
        for a in ((False, True, 'khong', False, False), (True, True, 'khong', True, False), (True, True, 'khong-ro', False, False),
                  (True, True, 'co', False, False), (True, False, 'khong', False, False), (False, False, 'khong-ro', False, True),
                  (True, False, 'khong-ro', True, True)):
            self.assertEqual(q(*a), '', a)


class LoClaudeChan(_Nen):
    """Bảng FR-012, màn chờ cài, đăng nhập, nhắn người điều hành, sau lỗi (Q4), khoá claude của may-nay.json."""

    def test_ca23_ca25_bang_fr012(self):
        self.cap(True)
        self.co_claude()                                                                  # bàn đã đánh dấu, chưa từng đăng nhập, thoát 1
        self.assertEqual(self.lo.chan(), '')                                              # lượt kiểm đầu chưa xong: không chặn (R1)
        self.lo.luot()
        self.assertEqual(self.lo.chan(), 'dang-nhap')
        self.cap(False)                                                                   # bàn chưa đánh dấu: chỉ thanh nhắc
        t = self.lo.trang_thai(TK)
        self.assertEqual((t['chan'], t['nhac_ma']), ('', 'chua-dang-nhap'))
        self.assertEqual(t['nhac'], lo_claude.CAU['chua-dang-nhap'] + ' ' + lo_claude.CAU['chua-cap'])
        self.assertIn('nhan-dieu-hanh', t['nut'])
        self.may = MayGia(self.nha)                                                       # máy đã đăng nhập sẵn lúc lên bản mới: ghi dấu ngay
        self.co_claude(auth=[DA_VAO, CHUA_VAO])
        lo = self.tao()
        self.ban_nay(claude_da_cap=True)
        lo.dat_thu_muc(self.thu_muc)
        lo.luot()
        self.assertTrue(self.tep_tt()['da_dang_nhap'])
        self.dong.t += 601
        lo.nhip()
        self.assertEqual((lo.dang_nhap, lo.chan()), ('khong', ''))
        self.assertEqual(lo.trang_thai(TK)['nhac_ma'], 'chua-dang-nhap')

    def test_ca23_ba_dong_moi_cua_bang(self):
        self.cap(True)
        self.ghi_tt(cai_dau_xong=True)                                                    # lượt nền + chưa từng đăng nhập: không màn chờ cài
        lo = self.tao()
        lo.dat_thu_muc(self.thu_muc)
        thay = []
        self.may.cham = lambda i: thay.append(lo.chan())
        lo.luot()
        self.assertEqual(set(thay), {''})
        self.assertEqual(lo.chan(), 'dang-nhap')                                          # cài xong, chưa đăng nhập
        self.may = MayGia(self.nha)                                                       # lượt đầu + đã từng đăng nhập: không màn chờ cài
        os.remove(self.local)
        self.ghi_tt(da_dang_nhap=True)
        lo = self.tao()
        lo.dat_thu_muc(self.thu_muc)
        thay = []
        self.may.cham = lambda i: thay.append(lo.chan())
        lo.luot()
        self.assertEqual(set(thay), {''})
        self.may = MayGia(self.nha)                                                       # đang dò: không chặn
        self.co_claude(ver='treo')
        os.remove(os.path.join(self.goc, 'lo-claude.json'))
        lo = self.tao()
        lo.dat_thu_muc(self.thu_muc)
        thay = []
        self.may.buoc = lambda: thay.append((lo.buoc, lo.chan()))
        lo.luot()
        self.assertTrue(thay)
        self.assertEqual({c for _, c in thay}, {''})

    def test_ca26_ca38_dau_ve_giua_phien(self):
        self.ban_nay()
        self.lo.dat_thu_muc(self.thu_muc)
        self.co_claude()
        self.lo.luot()
        self.assertEqual(self.lo.chan(), '')
        self.ban_nay(claude_da_cap=True)                                                  # dấu về giữa phiên
        self.assertEqual(self.lo.chan(), 'dang-nhap')
        for v in ('true', 1, None):                                                       # ca 38: chỉ true kiểu bool là có dấu
            self.ban_nay(claude_da_cap=v)
            self.assertFalse(self.lo.da_cap(), v)
            self.assertEqual(self.lo.chan(), '')

    def test_ca27_thoat_mo_lai(self):
        self.cap(True)
        self.co_claude()
        self.lo.luot()
        lo = self.tao()
        lo.dat_thu_muc(self.thu_muc)
        lo.luot()
        self.assertEqual(lo.chan(), 'dang-nhap')
        with open(os.path.join(self.goc, 'lo-claude.json'), 'w') as f:
            f.write('[]')
        lo = self.tao()
        lo.dat_thu_muc(self.thu_muc)
        lo.luot()
        self.assertEqual(lo.chan(), '')

    def test_ca28_ca29_bam_dang_nhap_va_dang_nhap_xong(self):
        self.cap(True)
        self.co_claude(auth=[CHUA_VAO, CHUA_VAO, CHUA_VAO, DA_VAO])
        self.lo.luot()
        self.assertEqual(self.lo.chan(), 'dang-nhap')
        self.assertEqual(self.lo.lenh('dang-nhap'), {'ok': True})
        self.assertEqual([x for x in self.may.goi if x[0] == 'dang-nhap'], [('dang-nhap', (self.local, 'auth', 'login'))])
        self.assertEqual(self.lo.lenh('dang-nhap'), {'loi': 'Cửa sổ đăng nhập Claude đang mở.'})
        self.assertEqual(len(self.may.cua_so), 1)
        self.assertTrue(self.lo.trang_thai(TK)['dang_mo_dang_nhap'])
        bat = self.dong.t
        while self.lo.chan() and self.dong.t - bat < 30:
            self.lo.nhip()
            self.dong.t += 1
        self.assertLessEqual(self.dong.t - bat, 10)
        self.assertEqual((self.lo.chan(), self.lo.dang_nhap), ('', 'co'))
        self.assertTrue(self.tep_tt()['da_dang_nhap'])
        self.assertTrue(self.may.cua_so[0].da_tat)                                        # Bàn Việc tự kết thúc cửa sổ nó mở
        self.assertTrue(self.lo.duoc_nhan())                                              # tác nhân nhận việc không cần mở lại
        self.assertIn('CREATE_NEW_CONSOLE', doc(TEP))

    def test_ca28_nhat_ky_khong_co_chu_cua_luong(self):
        self.cap(True)
        self.co_claude(auth=[(1, 'Mở https://claude.ai/oauth/authorize?code=MA-MAU-123 rồi dán mã'), DA_VAO])
        self.lo.luot()
        self.lo.lenh('dang-nhap')
        for _ in range(10):
            self.lo.nhip()
            self.dong.t += 1
        nk = ' '.join(self.nhat)
        for c in ('MA-MAU-123', 'oauth', 'bls.tranthimau', '@'):
            self.assertNotIn(c, nk)

    def test_ca30_cua_so_dong_som_hay_qua_gio(self):
        self.cap(True)
        self.co_claude()
        self.lo.luot()
        self.lo.lenh('dang-nhap')
        self.may.cua_so[0].ma = 0
        self.lo.nhip()
        t = self.lo.trang_thai(TK)
        self.assertEqual((t['chan'], t['cau'], t['dang_mo_dang_nhap']), ('dang-nhap', lo_claude.CAU['chua-thay-dang-nhap'], False))
        self.lo.lenh('dang-nhap')
        bat = self.dong.t
        while self.dong.t - bat < 905:
            self.dong.t += 4
            self.lo.nhip()
        t = self.lo.trang_thai(TK)
        self.assertEqual((t['chan'], t['cau'], t['dang_mo_dang_nhap']), ('dang-nhap', lo_claude.CAU['chua-thay-dang-nhap'], False))
        self.assertTrue(self.may.cua_so[1].da_tat)

    def test_dang_nhap_khi_chua_co_claude_va_lenh_la(self):
        self.mat_mang()
        self.lo.luot()
        self.assertEqual(self.lo.lenh('dang-nhap'), {'loi': 'Máy chưa có Claude Code. Chờ Bàn Việc cài xong rồi đăng nhập.'})
        self.assertEqual(self.lo.lenh('la'), {'loi': 'Lệnh không đúng.'})
        self.assertEqual(lo_claude.LENH, ('thu-lai', 'dang-nhap', 'nhan-dieu-hanh'))

    def test_ca31_nhan_nguoi_dieu_hanh(self):
        self.cap(True)
        d = os.path.join(self.thu_muc, '_hop-thu', 'gop-y')
        self.assertEqual(self.lo.lenh('nhan-dieu-hanh', 'NhanvienD', 'MAY-NHANVIEND'), {'ok': True, 'cau': 'Đã nhắn người điều hành.'})
        ds = os.listdir(d)
        self.assertEqual(len(ds), 1)
        j = json.loads(doc(os.path.join(d, ds[0])))
        self.assertEqual((j['loai'], j['nd'], j['nguoi'], j['may']), ('Khác', 'Bàn này chưa có tài khoản Claude để đăng nhập.', 'NhanvienD', 'MAY-NHANVIEND'))
        self.dong.t += 300
        self.assertTrue(self.lo.lenh('nhan-dieu-hanh').get('ok'))
        self.assertEqual(len(os.listdir(d)), 1)                                           # bấm lại trong 10 phút: không thêm tệp
        self.dong.t += 301
        cau = 'Hôm nay bạn đã gửi 10 góp ý. Việc gấp thì nhắn thẳng người điều hành.'
        with mock.patch.object(lo_claude.gop_y, 'gui', side_effect=ValueError(cau)):
            self.assertEqual(self.lo.lenh('nhan-dieu-hanh'), {'loi': cau})

    def test_ca32_dang_xuat_ve_sau(self):
        self.cap(True)
        self.co_claude(auth=[DA_VAO, CHUA_VAO])
        self.lo.luot()
        self.assertTrue(self.lo.duoc_nhan())
        self.dong.t += 601
        self.lo.nhip()
        t = self.lo.trang_thai(TK)
        self.assertEqual((t['chan'], t['nhac_ma']), ('', 'chua-dang-nhap'))
        self.assertIn('dang-nhap', t['nut'])
        self.assertFalse(self.lo.duoc_nhan())
        hop = os.path.join(self.thu_muc, '_hop-thu')
        os.makedirs(os.path.join(hop, 'viec-moi'))
        with open(os.path.join(hop, 'viec-moi', 'v1.md'), 'w', encoding='utf-8') as f:
            f.write('---\ncho: claude-1\n---\n# Việc mẫu\n')
        self.assertIsNone(tram.mot_viec(self.thu_muc, 'claude-1', self.local, ghi=lambda s: None, doi=False, duoc_nhan=self.lo.duoc_nhan,
                                        sau_loi=self.lo.sau_loi))
        self.assertEqual(os.listdir(os.path.join(hop, 'viec-moi')), ['v1.md'])            # việc mẫu nằm yên

    def test_ca33_loi_claude_p_q4_c1(self):
        self.co_claude(auth=[DA_VAO, CHUA_VAO])
        self.lo.luot()
        self.assertEqual(self.lo.sau_loi(False), 'tra-ve')                                # lỗi + kiểm ra khong: về viec-moi ngay
        self.assertFalse(self.lo.duoc_nhan())
        self.may = MayGia(self.nha)
        self.co_claude(auth=DA_VAO)
        lo = self.tao()
        lo.luot()
        self.assertEqual((lo.sau_loi(False), lo.lo_lan_lien), ('nhu-cu', 1))             # lượt 1: trả kèm lỗi như cũ
        self.assertEqual((lo.sau_loi(False), lo.lo_lan_lien), ('tra-ve', 0))             # lượt 2 liền: về hàng chờ, nghỉ 30 phút
        self.assertFalse(lo.duoc_nhan())
        self.assertEqual(lo.trang_thai(TK)['nhac_ma'], 'tro-ly-chua-lam-duoc')
        self.assertEqual(lo.ke()['buoc'], 'tro-ly-nghi')
        self.dong.t += 1801
        self.assertTrue(lo.duoc_nhan())
        self.assertEqual(lo.sau_loi(False), 'nhu-cu')                                     # "việc độc" nhận lại sau khi nghỉ: trả kèm lỗi
        self.assertEqual((lo.sau_loi(True), lo.lo_lan_lien), ('nhu-cu', 0))              # một lượt thành công: về 0

    def test_ca33_mot_viec_tra_ve_viec_moi(self):
        hop = os.path.join(self.thu_muc, '_hop-thu')
        os.makedirs(os.path.join(hop, 'viec-moi'))
        with open(os.path.join(hop, 'viec-moi', 'v1.md'), 'w', encoding='utf-8') as f:
            f.write('---\ncho: claude-1\n---\n# Việc mẫu\n')
        with mock.patch.object(tram, 'chay_claude', lambda *a, **k: (False, 'Chưa làm được: Claude dừng giữa chừng (mã 1).')):
            r = tram.mot_viec(self.thu_muc, 'claude-1', self.local, ghi=lambda s: None, doi=False, duoc_nhan=lambda: True, sau_loi=lambda ok: 'tra-ve')
        self.assertIsNone(r)
        self.assertEqual(os.listdir(os.path.join(hop, 'viec-moi')), ['v1.md'])
        xong = os.path.join(hop, 'viec-xong', 'claude-1')
        self.assertFalse(os.path.isdir(xong) and os.listdir(xong))
        with mock.patch.object(tram, 'chay_claude', lambda *a, **k: (False, 'Chưa làm được.')):
            r = tram.mot_viec(self.thu_muc, 'claude-1', self.local, ghi=lambda s: None, doi=False, duoc_nhan=lambda: True, sau_loi=lambda ok: 'nhu-cu')
        self.assertTrue(r and os.path.isfile(r) and os.sep + 'viec-xong' + os.sep in r)

    def test_ca34_khong_ro(self):
        self.co_claude(auth=[DA_VAO, (2, ''), 'treo'])
        self.lo.luot()
        for _ in range(2):                                                                # đã biết co: thoát 2, hết giờ đều là không rõ
            self.dong.t += 601
            self.lo.nhip()
            self.assertEqual(self.lo.dang_nhap, 'khong-ro')
            self.assertEqual(self.lo.trang_thai(TK)['nhac_ma'], '')
            self.assertTrue(self.lo.duoc_nhan())
        self.assertEqual(self.may.so_cai(), 0)
        self.may = MayGia(self.nha)                                                       # chưa từng biết co
        self.co_claude(auth='treo')
        lo = self.tao()
        lo.luot()
        t = lo.trang_thai(TK)
        self.assertEqual((t['chan'], t['nhac_ma'], t['nhac']), ('', 'chua-kiem-duoc', lo_claude.CAU['chua-kiem-duoc']))
        self.assertFalse(lo.duoc_nhan())

    def test_ca35_tro_ly_khong_vao_ca(self):
        import khoi_dong as kd
        self.co_claude(auth=DA_VAO)
        self.lo.luot()
        st = {'luong': [], 'vao': [], 'loi_ca': [], 'da_vao': False}

        def hong(*a, **k):
            raise ValueError('thiếu vai bao-gia')
        with mock.patch.object(kd.tram, 'vao_ca', hong), contextlib.redirect_stdout(io.StringIO()):
            kd.nhip_tro_ly(st, {'thu_muc': self.thu_muc}, [{'ten': 'claude-1', 'vai': 'bao-gia', 'nguon': 'claude'}], None, ['bao-gia'], None,
                           lambda t: print, self.lo)
        self.assertEqual(st['luong'], [])
        t = self.lo.trang_thai(TK)
        self.assertEqual(t['nhac_ma'], 'tro-ly-khong-vao-ca')
        self.assertEqual(t['nhac'], 'Trợ lý chưa vào ca được: claude-1: thiếu vai bao-gia. Việc khác của Bàn Việc vẫn chạy.')
        src = inspect.getsource(kd.chay_ca)
        self.assertFalse([n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Return) and isinstance(n.value, ast.Constant) and n.value.value == 2])
        self.assertNotIn('while not claude or any(', src)                                 # vòng chính không theo luồng trợ lý
        self.assertIn('nhip_tro_ly(', src)

    def test_ca37_may_nay_gon(self):
        import khoi_dong as kd
        self.co_claude(auth=(0, aj(authMethod='api_key_helper', email='a' * 64 + '@' + 'b' * 50 + '.cccc')))
        self.lo.luot()
        k = self.lo.ke()
        self.assertEqual(set(k), {'co', 'ban', 'dang_nhap', 'cach', 'email', 'xac_minh', 'buoc', 'loi'})
        self.assertEqual(len(k['email']), 120)
        self.assertLessEqual(len(json.dumps(k, ensure_ascii=False).encode('utf-8')), 400)
        dai = 'Đường dẫn có dấu tiếng Việt ở đây ' * 10
        d = {'phien_ban': 69, 'may': 'M' * 40, 'thu_muc': dai[:200], 'chung': dai[:200], 'thay': False, 'ly_do': 'x' * 80, 'chan_xoa': True, 'van_de': ['a', 'b'],
             'st': {'tep': dai[:200], 'thu_muc': [{'nhan': 'n' * 40, 'duong': dai[:200], 'co': False, 'may_chu': False}] * 8, 'goc': [dai[:200]] * 8},
             'canh': dai[:200], 'nha': [dai[:200]] * 8, 'co_ma_may_chu': True, 'claude': k}
        self.assertGreater(len(json.dumps(d, ensure_ascii=False).encode('utf-8')), 7500)
        g = kd.may_nay_gon(d)
        self.assertLessEqual(len(json.dumps(dict(g, v=1, luc=1800000000), ensure_ascii=False).encode('utf-8')), 7500)
        for c in ('phien_ban', 'may', 'thay', 'ly_do', 'chan_xoa', 'van_de', 'claude'):
            self.assertEqual(g[c], d[c], c)
        self.assertIn('st', d)                                                            # không sửa dict gốc
        txt = json.dumps(g, ensure_ascii=False)
        self.assertNotIn(self.local, txt)
        self.assertNotIn('loginExpiresAt', txt)
        self.assertEqual(kd.may_nay_gon({'a': 1}), {'a': 1})

    def test_ca39_khong_ma_van_de(self):
        import khoi_dong as kd
        import suc_khoe
        self.assertFalse([m for m in getattr(suc_khoe, 'LOI', {}) if 'claude' in str(m)])
        ham = [n.name for n in ast.walk(ast.parse(doc(TEP))) if isinstance(n, ast.FunctionDef)]
        self.assertFalse([h for h in ham if 'van_de' in h])
        self.assertNotIn('van_de', doc(TEP))
        self.assertNotIn('claude', inspect.getsource(kd.gop_van_de))

    def test_ca58_man_cho_cai(self):
        self.cap(True)
        thay = []
        self.may.cham = lambda i: thay.append(self.lo.chan())
        self.lo.luot()
        self.assertEqual(set(thay), {'cho-cai'})
        self.assertEqual(self.lo.chan(), 'dang-nhap')                                     # cài xong, claude giả thoát 1
        # lượt đầu hết cách: nhả ra màn chính kèm thanh nhắc và Thử lại; lượt nền về sau không ra cho-cai
        self.may = MayGia(self.nha)
        os.remove(self.local)
        os.remove(os.path.join(self.goc, 'lo-claude.json'))
        self.mat_mang()
        lo = self.tao()
        lo.dat_thu_muc(self.thu_muc)
        thay = []
        self.may.buoc = lambda: thay.append(lo.chan())
        lo.luot()
        self.assertIn('cho-cai', thay)
        t = lo.trang_thai(TK)
        self.assertEqual((t['chan'], t['nhac_ma']), ('', 'mat-mang'))
        self.assertIn('thu-lai', t['nut'])
        self.may.loi, self.may.loi_curl = {}, None
        thay = []
        lo.luot(thu_lai=True)
        self.assertEqual(set(thay), {''})
        # quá trần 20 phút ở lượt đầu: nhả màn chờ cài
        os.remove(self.local)
        os.remove(os.path.join(self.goc, 'lo-claude.json'))
        self.may = MayGia(self.nha)
        lo = self.tao()
        lo.dat_thu_muc(self.thu_muc)
        thay = []
        self.may.cham = lambda i: (self.dong.ngu(400), thay.append(lo.chan()))
        lo.luot()
        self.assertEqual(thay[0], 'cho-cai')
        self.assertEqual(lo.chan(), '')
        self.assertTrue(self.tep_tt()['cai_dau_xong'])
        # mở lại Bàn Việc sau khi lượt cài đầu của máy đã hết cách: không màn chờ cài, lượt mới tính vào trần
        self.may = MayGia(self.nha)
        lo = self.tao()
        lo.dat_thu_muc(self.thu_muc)
        thay = []
        self.may.cham = lambda i: thay.append(lo.chan())
        lo.luot()
        self.assertEqual(set(thay), {''})
        self.assertEqual(self.tep_tt()['nen']['so_luot'], 1)

    def test_ca58_ban_chua_danh_dau_dang_cai(self):
        self.cap(False)
        thay = []
        self.may.cham = lambda i: thay.append((self.lo.chan(), self.lo.trang_thai(TK)['nhac_ma']))
        self.lo.luot()
        self.assertEqual(set(thay), {('', 'dang-cai-nen')})

    def test_ca60_truoc_khi_luot_kiem_dau_xong(self):
        self.cap(True)
        self.co_claude()
        t = self.lo.trang_thai(TK)
        self.assertEqual((t['dang_nhap'], t['chan'], t['nhac_ma']), ('khong-ro', '', 'chua-kiem-duoc'))
        self.lo.luot()
        self.assertEqual(self.lo.trang_thai(TK)['chan'], 'dang-nhap')

    def test_ca61_tat_chan(self):
        self.cap(True)
        self.co_claude()
        self.lo.luot()
        self.assertEqual(self.lo.chan(), 'dang-nhap')
        self.cap(False)
        self.assertEqual(self.lo.chan(), '')
        self.assertEqual(self.lo.trang_thai(TK)['nhac_ma'], 'chua-dang-nhap')
        self.cap(True)
        self.assertEqual(self.lo.chan(), 'dang-nhap')
        os.remove(self.local)                                                             # Claude hết chạy được
        self.mat_mang(doi_chung=True)
        self.dong.t += 601
        self.lo.nhip()
        self.assertEqual(self.lo.chan(), '')
        self.assertEqual(self.lo.trang_thai(TK)['nhac_ma'], 'bi-chan')

    def test_ca65_dong_ho_may_sai(self):
        self.cap(True)
        self.co_claude(auth=(0, aj(loginExpiresAt='2020-01-01T00:00:00Z')))
        self.lo.luot()
        self.assertTrue(self.tep_tt()['da_dang_nhap'])
        t = self.lo.trang_thai(TK)
        self.assertEqual((t['dang_nhap'], t['chan'], t['nhac_ma']), ('khong', '', 'chua-dang-nhap'))

    def test_ca66_khong_nhap_nhay(self):
        self.cap(True)
        self.co_claude(auth=[CHUA_VAO, 'treo'])
        self.lo.luot()
        self.assertEqual(self.lo.chan(), 'dang-nhap')
        self.dong.t += 601
        self.lo.nhip()
        self.assertEqual((self.lo.dang_nhap, self.lo.chan()), ('khong-ro', 'dang-nhap'))
        for _ in range(2):
            self.dong.t += 301
            self.lo.nhip()
        t = self.lo.trang_thai(TK)
        self.assertEqual((t['chan'], t['nhac_ma']), ('', 'chua-kiem-duoc'))

    def test_trang_thai_rut_gon_va_khong_email_duong(self):
        self.cap(True)
        self.co_claude(auth=DA_VAO)
        self.lo.luot()
        r = self.lo.trang_thai(None)
        self.assertEqual(set(r), {'buoc', 'phan_tram', 'cau', 'nhac', 'nhac_ma'})
        t = self.lo.trang_thai(TK)
        self.assertEqual(set(t), {'buoc', 'phan_tram', 'loi', 'cau', 'chan', 'nhac', 'nhac_ma', 'ban', 'xac_minh', 'co', 'dang_nhap', 'da_cap',
                                  'dang_mo_dang_nhap', 'nut'})
        for x in (r, t):
            s = json.dumps(x, ensure_ascii=False)
            self.assertNotIn('@', s)
            self.assertNotIn(self.local, s)
        self.assertEqual(self.lo.ke()['email'], 'bls.tranthimau@gmail.com')

    def test_bang_cau_chu_dung_data_model(self):
        c = lo_claude.CAU
        self.assertEqual(c['man-chan'], 'Công ty đã cấp cho bạn một tài khoản Claude. Đăng nhập để trợ lý làm việc cho bạn.')
        self.assertEqual(c['cau-dan-dang-nhap'], 'Một cửa sổ đen của Claude sẽ mở cùng trình duyệt. Bạn đăng nhập trong trình duyệt. Nếu trình duyệt hiện '
                                                 'một mã, chép mã đó dán vào cửa sổ đen rồi bấm Enter.')
        self.assertEqual(c['man-cho-cai'], 'Bàn Việc đang cài Claude Code cho bạn. Cài xong sẽ tới bước Đăng nhập Claude.')
        self.assertEqual(c['can-dang-nhap'], 'Đăng nhập Claude trước đã.')
        self.assertEqual(c['dang-tai'], 'Đang tải Claude Code: {phan_tram}%')
        self.assertEqual(c['chua-dang-nhap'], 'Claude chưa đăng nhập hoặc đã hết hạn: trợ lý tạm nghỉ. Bấm Đăng nhập Claude để bật lại.')
        for k in ('dang-tim', 'dang-kiem-tep', 'dang-cai', 'dang-cai-nen', 'da-cai', 'mat-mang', 'bi-chan', 'mang-cham', 'sai-tep', 'o-day', 'cai-hong',
                  'khong-ho-tro', 'thay-ban-npm', 'chua-thay-dang-nhap', 'chua-cap', 'chua-kiem-duoc', 'tro-ly-chua-lam-duoc',
                  'tro-ly-khong-vao-ca', 'da-nhan-dieu-hanh', 'dang-cai-roi', 'dang-mo-dang-nhap', 'chua-co-claude'):
            self.assertTrue(c[k], k)
        self.assertNotIn('một lần', ' '.join(c.values()))


class LoClaudeGiaoDien(_Nen):
    """/api/state khoá claude, POST /api/claude, chốt 423 (contracts/ban-viec-api-claude.md; ca 23, 24, 26, 59)."""

    def setUp(self):
        super().setUp()
        cu = dict(giao_dien.S)
        giao_dien.S.update(thu_muc=self.thu_muc, chung='', tac_nhan=[], luong=[], ten='NhanvienD', ban_moi=False, lo_claude=self.lo)
        self.tk = [None]
        cu_k = (khoa.phien, khoa.phai_doi)
        khoa.phien = lambda thu_muc, ma, now=None: self.tk[0] if ma == 'phien-thu' else None
        khoa.phai_doi = lambda thu_muc, ma, now=None: False
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()

        def don():
            sv.shutdown()
            sv.server_close()
            giao_dien.S.clear()
            giao_dien.S.update(cu)
            khoa.phien, khoa.phai_doi = cu_k
        self.addCleanup(don)
        self.web = 'http://127.0.0.1:%d' % sv.server_address[1]

    def goi(self, duong, body=None):
        h = {'X-Tram': '1', 'Content-Type': 'application/json', 'Cookie': 'banviec=phien-thu'}
        rq = urllib.request.Request(self.web + duong, data=None if body is None else json.dumps(body).encode('utf-8'), headers=h,
                                    method='GET' if body is None else 'POST')
        mo = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with mock.patch('socket.create_connection', _NOI_THAT), mo.open(rq, timeout=20) as r:
                return r.status, json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode('utf-8') or '{}')

    def test_ca59_state_rut_gon_khi_chua_dang_nhap_va_day_du_khi_co_phien(self):
        self.cap(True)
        self.co_claude()
        self.lo.luot()
        s = self.goi('/api/state')[1]['tram']['claude']
        self.assertEqual(set(s), {'buoc', 'phan_tram', 'cau', 'nhac', 'nhac_ma'})
        self.tk[0] = TK                                                                   # phiên trao lại sau tự cập nhật cũng chỉ là một phiên hợp lệ
        s = self.goi('/api/state')[1]['tram']['claude']
        self.assertEqual(s['chan'], 'dang-nhap')
        self.assertNotIn('email', s)
        self.assertNotIn('duong', s)

    def test_ca23_ca24_chot_423_va_mien(self):
        self.cap(True)
        self.co_claude()
        self.lo.luot()
        self.tk[0] = TK
        body = {'loai': 'Khác', 'noi_dung': 'thử chặn'}
        self.assertEqual(self.goi('/api/gop-y', body), (423, {'loi': 'Đăng nhập Claude trước đã.', 'dang_nhap_claude': True}))
        self.assertEqual(self.goi('/api/gui', {})[0], 423)
        for p in ('/api/lo-drive', '/api/drive', '/api/claude', '/api/da-hieu', '/api/cap-nhat'):
            self.assertNotEqual(self.goi(p, {'lenh': 'la'})[0], 423, p)
        self.assertEqual(self.goi('/api/state')[0], 200)
        giao_dien.S['ban_moi'] = True                                                     # B60: bản mới không chặn, chốt 423 vẫn đứng
        self.assertEqual(self.goi('/api/gop-y', body)[0], 423)
        giao_dien.S['ban_moi'] = False
        self.cap(False)                                                                   # tắt chặn ở lần hỏi kế tiếp (C2)
        self.assertNotEqual(self.goi('/api/gop-y', body)[0], 423)

    def test_post_api_claude(self):
        self.cap(True)
        self.tk[0] = TK
        self.assertEqual(self.goi('/api/claude', {'lenh': 'nhan-dieu-hanh', 'thu_muc': 'C:\\khac'}), (200, {'ok': True, 'cau': 'Đã nhắn người điều hành.'}))
        self.assertEqual(len(os.listdir(os.path.join(self.thu_muc, '_hop-thu', 'gop-y'))), 1)
        self.assertEqual(self.goi('/api/claude', {'lenh': 'chay', 'duong': 'C:\\x.exe'}), (200, {'loi': 'Lệnh không đúng.'}))
        self.tk[0] = None
        self.assertEqual(self.goi('/api/claude', {'lenh': 'thu-lai'})[0], 401)


class LoClaudeTaiLieu(unittest.TestCase):
    """Ca 63 (E4): ba tài liệu nhân viên nói đúng luật mới (T022 sửa tài liệu; bài viết trước)."""

    def test_ca63_ba_tai_lieu(self):
        for t in ('docs/HUONG-DAN-NHAN-VIEN.md', 'docs/DUNG-HANG-NGAY.md', 'tram/goi/HUONG-DAN.txt'):
            nd = doc(os.path.join(GOC, t))
            self.assertIn('Đăng nhập Claude', nd, t)
            self.assertRegex(nd, r'bắt buộc[^.\n]*(cấp|công ty)|(cấp|công ty)[^.\n]*bắt buộc', t)
            self.assertIn('cửa sổ đen', nd, t)
            for cam in ('không bắt buộc', 'bỏ qua được', 'claude.com/download', 'đăng nhập Claude một lần', 'Đăng nhập Claude một lần'):
                self.assertNotIn(cam, nd, (t, cam))


class LoClaudePhienBan(unittest.TestCase):
    """Ca 44 (FR-024): dòng THAY_DOI của bản mới."""

    def test_ca44_thay_doi(self):
        self.assertEqual(tram.THAY_DOI.get(72),                                                       # B23-1 là bản 72; bản sau có dòng riêng
                         ['Bàn Việc tự cài Claude Code. Công ty đã cấp tài khoản Claude cho bạn thì đăng nhập Claude ngay sau khi vào Bàn Việc; '
                          'Claude đăng xuất hay hết hạn thì có thanh nhắc đỏ, việc khác vẫn chạy.'])   # THAY_DOI mỗi bản là danh sách dòng


if __name__ == '__main__':
    unittest.main()
