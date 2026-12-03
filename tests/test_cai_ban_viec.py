# -*- coding: utf-8 -*-
"""Cài Bàn Việc bằng một tệp, phần trên máy nhân sự (specs 020-b12-mot-tep-cai, nhóm B; B43): chỗ cài và máy Windows của tệp cài
(tram/may_cai.py), tệp cài (tram/cai_mot_tep.py) và phần cài đặt lần đầu của tram/khoi_dong.py.

B49 (chủ): Syncthing đi kèm trở lại, chỉ chở tin nhắn; tệp cài có BanViec.exe, syncthing.exe ghim mã, giấy phép, nguồn và ghim.json bản 3.
Phần .stignore danh sách trắng và bật Syncthing ở tests/test_b49_syncthing_tin_nhan.py.

Mọi việc đụng máy đi qua một máy giả (lớp con của may_cai.May) ghi lại lời gọi: không chạy BanViec.exe thật, không tạo lối tắt thật trên
Desktop thật. Mỗi bài đặt LOCALAPPDATA, APPDATA, USERPROFILE vào một thư mục tạm riêng rồi mới nạp lại mô-đun, vì chỗ cài (GOC_CAI, CAI_TAM)
tính lúc nạp. Hàng gói giả dựng theo đúng tên của contracts/hang-so.md mục 3 (bản B43), không nhập mã nhóm A.
Bài chỉ chạy được trên Windows thật (lối tắt thật, đọc lại đường có biến %LOCALAPPDATA%) đánh dấu skipUnless(os.name == 'nt').
"""
import contextlib
import importlib
import re
import subprocess
import types

from khung import *  # noqa: F401,F403  (kho tạm, các mô-đun Bàn Việc đã nạp)

AN, TACH = 0x08000000, 0x00000008       # CREATE_NO_WINDOW, DETACHED_PROCESS
HAI_TEN = ('BanViec.exe', 'syncthing.exe', 'LICENSE-syncthing.txt', 'NGUON-syncthing.txt', 'ghim.json')   # B49: Syncthing đi kèm trở lại


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def khong_cai_claude(bai, kd):
    """Spec 025 ca 62: bài gọi kd.main() không chạy lượt cài Claude Code thật (không tiến trình, không mạng); kết quả cũ không đổi."""
    cu = kd.__dict__.get('bat_lo_claude')
    kd.bat_lo_claude = lambda *a, **k: None
    bai.addCleanup(lambda: setattr(kd, 'bat_lo_claude', cu) if cu else kd.__dict__.pop('bat_lo_claude', None))


def _viet(p, chu):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(chu if isinstance(chu, bytes) else chu.encode('utf-8'))


def _doc(p):
    with open(p, 'rb') as f:
        return f.read()


def _anh(goc):
    """Ảnh của một cây thư mục: {đường: byte}."""
    ra = {}
    for d, _ds, ts in os.walk(goc):
        for t in ts:
            ra[os.path.join(d, t)] = _doc(os.path.join(d, t))
    return ra


def _tam_sot(goc):
    """Tệp tạm còn sót trong một cây thư mục: tên cũ <đích>.moi và tên của ghi_an_toan <đích>.<pid>.<n>.tram."""
    return [p for p in _anh(goc) if p.endswith('.moi') or re.match(r'^.+\.\d+(\.\d+)?\.tram$', os.path.basename(p))]


class CaiBanViecHoSo(unittest.TestCase):
    """Hồ sơ người dùng giả cho mỗi bài: biến môi trường trỏ vào thư mục tạm, mô-đun nạp lại theo chỗ mới, máy giả ghi lời gọi. Không có bài riêng."""

    def setUp(self):
        import khoi_dong
        import ghi_an_toan
        self.kd = khoi_dong
        self.addCleanup(ghi_an_toan.dat_bao, None)          # khoi_dong.main() đặt nơi báo ghi tram.log: không để lan sang bài sau (ghi vào thư mục mã)
        self.T = tempfile.mkdtemp(prefix='cai-bv-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.T, True)
        cu_env, cu_kd = dict(os.environ), (khoi_dong.KHOI_DONG, khoi_dong.GOC, khoi_dong.CAU_HINH)

        def tra():
            os.environ.clear()
            os.environ.update(cu_env)
            khoi_dong.KHOI_DONG, khoi_dong.GOC, khoi_dong.CAU_HINH = cu_kd
            self.nap_lai()                                  # chỗ cài trở về theo hồ sơ của khung
        self.addCleanup(tra)
        self.ho_so(os.path.join(self.T, 'nha'))

    @staticmethod
    def nap_lai():
        for ten in ('may_cai', 'cai_mot_tep'):
            if ten in sys.modules:
                importlib.reload(sys.modules[ten])
            else:
                importlib.import_module(ten)

    def ho_so(self, nha):
        self.nha = nha
        self.local = os.path.join(nha, 'AppData', 'Local')
        self.roaming = os.path.join(nha, 'AppData', 'Roaming')
        self.desk = os.path.join(nha, 'Desktop')
        os.makedirs(self.desk, exist_ok=True)
        os.environ.update(LOCALAPPDATA=self.local, APPDATA=self.roaming, USERPROFILE=nha, HOME=nha)
        self.kd.KHOI_DONG = os.path.join(self.roaming, 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup', os.path.basename(self.kd.KHOI_DONG))
        self.goc_cai = os.path.join(self.local, 'BanViec')                             # contracts/hang-so.md mục 4
        self.nap_lai()

    def nap(self, ten):
        self.assertIsNotNone(importlib.util.find_spec(ten), 'chưa có tram/%s.py' % ten)
        return importlib.import_module(ten)

    def sk(self):
        sk = self.nap('may_cai')
        self.assertEqual(sk.GOC_CAI, self.goc_cai)
        return sk

    def doi(self, mo_dun, ten, gia_tri):
        cu = getattr(mo_dun, ten)
        setattr(mo_dun, ten, gia_tri)
        self.addCleanup(setattr, mo_dun, ten, cu)
        return cu

    def may(self, sk):
        desk, tep_khoa = self.desk, os.path.join(self.local, 'khoa-thu', 'mot-tien-trinh.khoa')   # trong LOCALAPPDATA như thật, ngoài GOC_CAI

        class MayGia(sk.May):
            def __init__(s):
                s.may_chu, s.da_cai, s.goi, s.loi, s.tat = False, [], [], [], []
                s.khoa, s.ban, s.ben_kia, s.su, s.gio = None, None, False, [], 0.0     # B28: None = khoá thật (ở chỗ riêng của bài, ngoài GOC_CAI)
                s.khoa_cai = None                                                       # khoá riêng của tệp cài (review v1 NÊN SỬA 1); None = khoá thật

            def lay_khoa(s, tep=None):
                import mot_tien_trinh
                if tep:
                    s.su.append(('lay-khoa', os.path.basename(tep)))
                    return s.khoa_cai if s.khoa_cai is not None else mot_tien_trinh.lay(os.path.join(os.path.dirname(tep_khoa), os.path.basename(tep)))
                if s.khoa is not None:
                    return s.khoa
                return mot_tien_trinh.lay(tep_khoa)

            def ban_viec_tra_loi(s):
                return s.ban

            def dua_len_ben_kia(s, tep=None):
                if tep:
                    s.su.append(('dua-len', os.path.basename(tep)))
                    return True
                if s.ben_kia:
                    s.su.append('dua-len-ben-kia')
                return s.ben_kia

            def mo_cua_so(s, cong):
                s.su.append(('mo-cua-so', cong))

            def cua_so_cho(s, chu):
                s.su.append('mo-cho')

                class Cho:
                    def doi(c, chu):
                        pass

                    def dong(c):
                        if s.su[-1:] != ['dong-cho']:
                            s.su.append('dong-cho')
                return Cho()

            def dong_ho(s):
                return s.gio

            def la_may_chu(s):
                return s.may_chu

            def ban_viec_da_cai(s):
                return list(s.da_cai)

            def chay_ngam(s, argv, cwd, env, co, im=False):
                s.goi.append(('ngam', list(argv), cwd, dict(env), co))

            def bao(s, chu):
                s.loi.append(chu)

            def desktop(s):
                return desk

            def viet_loi_tat(s, p, dich):
                s.tat.append((p, dich))
                _viet(p, dich)

            def ngu(s, giay):
                s.gio += giay
        return MayGia()

    def goi(self, sua=None, ban_viec=b'ban-viec-gia'):
        """Hàng gói giả đúng năm tên (B49: Syncthing đi kèm trở lại), ghim.json bản 3. sua(ghim) đổi ghim.json trước khi ghi."""
        g = os.path.join(self.T, 'goi')
        _viet(os.path.join(g, 'BanViec.exe'), ban_viec)
        _viet(os.path.join(g, 'syncthing.exe'), b'syncthing-gia')
        _viet(os.path.join(g, 'LICENSE-syncthing.txt'), b'MPL-2.0')
        _viet(os.path.join(g, 'NGUON-syncthing.txt'), b'nguon')
        ghim = {'v': 3, 'syncthing_ban': '2.1.7', 'syncthing_sha256': _sha(b'syncthing-gia'), 'ban_viec_sha256': _sha(ban_viec), 'phien_ban': 67}
        if sua:
            ghim = sua(ghim)
        _viet(os.path.join(g, 'ghim.json'), ghim if isinstance(ghim, (str, bytes)) else json.dumps(ghim))
        return g

    def cmt(self):
        sk = self.sk()
        return sk, self.nap('cai_mot_tep')

    def bat_ban_viec(self, may):
        return [g for g in may.goi if g[0] == 'ngam' and os.path.basename(g[1][0]) == 'BanViec.exe']

    def cai_dat(self, goc, chon='', cau_hinh=None):
        """cai_dat() với GOC = goc. chon: thư mục hộp chọn trả về (hộp thật không bao giờ mở trong bài)."""
        kd, ghi = self.kd, {'hoi': [], 'bao': [], 'chon': []}
        self.doi(kd, 'GOC', goc)
        self.doi(kd, 'CAU_HINH', cau_hinh or os.path.join(self.T, 'tram.json'))
        self.doi(kd, 'THU_MUC_MAC_DINH', os.path.join(self.nha, 'Ban-Viec'))           # hằng tính lúc nạp: trỏ vào hồ sơ giả của bài
        self.doi(kd, 'la_may_chu', lambda: False)                                        # bài chạy được cả trên máy chủ
        self.doi(kd, 'hoi_co', lambda chu: (ghi['hoi'].append(chu), True)[1])
        self.doi(kd, 'bao', lambda chu: ghi['bao'].append(chu))
        self.doi(kd, 'chon_thu_muc', lambda t: (ghi['chon'].append(t), chon)[1])
        return kd.cai_dat(), ghi


# ---------------------------------------------------------------- chỗ cài và luật chung của hai mô-đun
class CaiBanViecCho(CaiBanViecHoSo):
    def test_co_hai_mo_dun(self):
        self.assertIsNotNone(importlib.util.find_spec('may_cai'), 'chưa có tram/may_cai.py')
        self.assertIsNotNone(importlib.util.find_spec('cai_mot_tep'), 'chưa có tram/cai_mot_tep.py')
        self.assertIsNone(importlib.util.find_spec('syncthing_kem'))                    # B43: đổi tên, không còn bản cũ

    def test_cho_cai_dung_hop_dong(self):
        sk = self.sk()
        self.assertEqual((sk.CAI_TAM, sk.TEN_LOI_TAT), (os.path.join(self.goc_cai, 'cai-tam'), 'Bàn Việc.lnk'))
        self.assertEqual(sk.ST_EXE, os.path.join(self.goc_cai, 'syncthing', 'syncthing.exe'))   # B49: Syncthing đi kèm
        self.assertTrue(sk.la_goc_cai(self.goc_cai) and sk.la_goc_cai(self.goc_cai + os.sep))
        self.assertFalse(sk.la_goc_cai(os.path.join(self.T, 'BanViec')) or sk.la_goc_cai(''))

    def test_fr008_an3_khong_lenh_quyen_may(self):
        cam = {'sc', 'sc.exe', 'netsh', 'netsh.exe', 'runas', 'runas.exe', 'reg', 'reg.exe', 'schtasks', 'schtasks.exe'}
        for ten in ('may_cai.py', 'cai_mot_tep.py'):
            p = os.path.join(GOC, 'tram', ten)
            self.assertTrue(os.path.isfile(p), ten)
            with open(p, encoding='utf-8') as f:
                cay = ast.parse(f.read())
            chu = [n.value for n in ast.walk(cay) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
            self.assertFalse([c for c in chu if c.strip().lower() in cam], ten)
            self.assertFalse([c for c in chu if 'HKLM' in c or 'HKEY_LOCAL_MACHINE' in c or 'Program Files' in c], ten)


# ---------------------------------------------------------------- T006: tệp cài
class CaiMotTep(CaiBanViecHoSo):
    def test_may_moi(self):
        sk, cm = self.cmt()
        os.environ.update(_MEIPASS2=os.path.join(self.T, '_MEI1'), _PYI_APPLICATION_HOME_DIR='x')
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        exe = os.path.join(sk.GOC_CAI, 'BanViec.exe')
        self.assertEqual(_doc(exe), b'ban-viec-gia')
        self.assertEqual(sorted(_anh(sk.GOC_CAI)), sorted([exe, sk.ST_EXE] + [os.path.join(sk.ST_DIR, t) for t in ('LICENSE-syncthing.txt', 'NGUON-syncthing.txt')]))
        self.assertEqual(_doc(sk.ST_EXE), b'syncthing-gia')                               # B49: Syncthing đi kèm; cấu hình do Bàn Việc tạo lúc bật
        self.assertEqual(may.tat, [(os.path.join(self.desk, 'Bàn Việc.lnk'), exe)])
        bat = self.bat_ban_viec(may)
        self.assertEqual(len(bat), 1)
        _l, argv, cwd, env, co = bat[0]
        self.assertEqual((argv, cwd, co), ([exe], sk.GOC_CAI, AN | TACH))
        self.assertFalse([k for k in env if k.upper().startswith(('_MEI', '_PYI'))])        # FR-019
        self.assertEqual(env.get('PYINSTALLER_RESET_ENVIRONMENT'), '1')
        self.assertEqual(may.goi, bat)                                                    # không bật gì khác

    def test_us2_ban_viec_cai_san_chi_chep_vao_cai_tam(self):
        sk, cm = self.cmt()
        cu = os.path.join(self.T, 'BanViec-cu')
        _viet(os.path.join(cu, 'BanViec.exe'), b'ban-cu')
        _viet(os.path.join(cu, 'tram.json'), '{"thu_muc": "x"}')
        _viet(os.path.join(cu, 'lam', '_hop-thu', 'mat-khau', 'mk.json'), '{"bam": "gia"}')
        truoc = _anh(cu)
        may = self.may(sk)
        may.da_cai = [(os.path.join(cu, 'BanViec.exe'), [12])]
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(_anh(cu), truoc)                                                # tram.json, mật khẩu nguyên byte
        tam = os.path.join(sk.CAI_TAM, 'BanViec.exe')
        self.assertEqual(_doc(tam), b'ban-viec-gia')
        self.assertEqual(sorted(_anh(sk.GOC_CAI)), sorted([tam, sk.ST_EXE] + [os.path.join(sk.ST_DIR, t) for t in ('LICENSE-syncthing.txt', 'NGUON-syncthing.txt')]))   # Bàn Việc chỉ vào CAI_TAM
        self.assertEqual((may.tat, os.listdir(self.desk)), ([], []))
        self.assertEqual([(g[1], g[2]) for g in may.goi], [([tam], sk.CAI_TAM)])

    def test_fr017_chay_lai_khong_them_loi_tat(self):
        sk, cm = self.cmt()
        may, g = self.may(sk), self.goi()
        self.assertEqual(cm.cai(may, g), 0)
        self.assertEqual(cm.cai(may, g), 0)
        self.assertEqual(len(may.tat), 1)
        self.assertEqual(os.listdir(self.desk), ['Bàn Việc.lnk'])

    def test_loi_tat_co_san_tro_cho_khac_de_nguyen(self):
        sk, cm = self.cmt()
        _viet(os.path.join(self.desk, 'Bàn Việc.lnk'), 'cu')
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual((may.tat, _doc(os.path.join(self.desk, 'Bàn Việc.lnk'))), ([], b'cu'))

    def test_chk022_dich_dung_ma_thi_khong_chep_lai(self):
        sk, cm = self.cmt()
        exe = os.path.join(sk.GOC_CAI, 'BanViec.exe')
        _viet(exe, b'ban-viec-gia')
        os.utime(exe, (1_000_000, 1_000_000))
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(os.path.getmtime(exe), 1_000_000)
        self.assertEqual(_tam_sot(sk.GOC_CAI), [])

    def test_ma_2_may_chu_khong_ghi_gi(self):
        sk, cm = self.cmt()
        g = self.goi()
        truoc = _anh(self.T)
        may = self.may(sk)
        may.may_chu = True
        self.assertEqual(cm.cai(may, g), 2)
        self.assertEqual(_anh(self.T), truoc)
        self.assertFalse(os.path.exists(sk.GOC_CAI))
        self.assertEqual((len(may.loi), may.goi), (1, []))
        self.assertIn('máy chủ', may.loi[0])

    def test_ma_3_hang_goi_hong_khong_ghi_gi(self):
        sk, cm = self.cmt()
        hong = (lambda g: dict(g, v=1), lambda g: dict(g, v=2), lambda g: dict(g, syncthing_ban='2.1.6'),
                lambda g: dict(g, syncthing_sha256=_sha(b'khac')), lambda g: {k: v for k, v in g.items() if k != 'syncthing_sha256'}, lambda g: dict(g, v=True), lambda g: dict(g, phien_ban=0),
                lambda g: dict(g, phien_ban=True), lambda g: dict(g, phien_ban='67'), lambda g: dict(g, ban_viec_sha256=g['ban_viec_sha256'].upper()),
                lambda g: dict(g, ban_viec_sha256=g['ban_viec_sha256'][:63]), lambda g: {k: v for k, v in g.items() if k != 'phien_ban'},
                lambda g: {k: v for k, v in g.items() if k != 'v'}, lambda g: dict(g, ban_viec_sha256=_sha(b'khac')), lambda g: [g],
                lambda g: '{khong phai json')
        for i, sua in enumerate(hong):
            g = self.goi(sua)
            truoc = _anh(self.T)
            may = self.may(sk)
            self.assertEqual(cm.cai(may, g), 3, i)
            self.assertEqual((_anh(self.T), may.goi, len(may.loi)), (truoc, [], 1), i)
        for ten in HAI_TEN:                                                                # thiếu một tệp
            g = self.goi()
            os.remove(os.path.join(g, ten))
            may = self.may(sk)
            self.assertEqual(cm.cai(may, g), 3, ten)
            self.assertFalse(os.path.exists(sk.GOC_CAI), ten)

    def test_u11_thu_tu_kiem(self):
        sk, cm = self.cmt()
        g = self.goi(lambda x: dict(x, v=1))
        may = self.may(sk)
        may.may_chu = True
        self.assertEqual(cm.cai(may, g), 2)                                              # máy chủ trước hàng gói
        _viet(os.path.join(sk.CAI_TAM, 'BanViec.exe'), b'cu')
        self.assertEqual(cm.cai(self.may(sk), g), 3)
        self.assertTrue(os.path.isfile(os.path.join(sk.CAI_TAM, 'BanViec.exe')))       # hàng gói hỏng thì chưa dọn CAI_TAM
        self.assertEqual(cm.cai(self.may(sk), self.goi()), 0)
        self.assertFalse(os.path.exists(os.path.join(sk.CAI_TAM, 'BanViec.exe')))       # hàng gói đúng thì dọn

    def test_don_cai_tam_chi_hai_tep(self):
        sk, cm = self.cmt()
        for t in ('BanViec.exe', 'BanViec.exe.moi', 'khac.txt'):
            _viet(os.path.join(sk.CAI_TAM, t), b'cu')
        self.assertEqual(cm.cai(self.may(sk), self.goi()), 0)
        self.assertEqual(os.listdir(sk.CAI_TAM), ['khac.txt'])

    def test_ma_4_ghi_khong_duoc(self):
        sk, cm = self.cmt()
        _viet(sk.GOC_CAI, b'mot tep chan cho thu muc')                                 # GOC_CAI là tệp: không tạo được thư mục
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 4)
        self.assertEqual((self.bat_ban_viec(may), len(may.loi)), ([], 1))
        self.assertEqual(_doc(sk.GOC_CAI), b'mot tep chan cho thu muc')

    def test_c6_fr008_chi_ghi_duoi_localappdata_va_desktop(self):
        sk, cm = self.cmt()
        g = self.goi()
        truoc = set(_anh(self.T))
        self.assertEqual(cm.cai(self.may(sk), g), 0)
        moi = set(_anh(self.T)) - truoc
        self.assertTrue(moi)
        self.assertFalse([p for p in moi if not (p.startswith(self.local + os.sep) or p.startswith(self.desk + os.sep))])

    @unittest.skipUnless(os.name == 'nt', 'lối tắt thật cần COM của Windows')
    def test_loi_tat_that_tro_dung_ban_viec(self):
        sk = self.sk()
        p = os.path.join(self.T, 'that', 'Bàn Việc.lnk')
        os.makedirs(os.path.dirname(p))
        dich = os.path.join(self.goc_cai, 'BanViec.exe')
        _viet(dich, b'x')
        may = sk.May()
        may.viet_loi_tat(p, dich)
        self.assertEqual(os.path.normcase(may.doc_loi_tat(p)), os.path.normcase(dich))


# ---------------------------------------------------------------- T007: phần cài đặt lần đầu của khoi_dong.py
class CaiBanViecKhoiDong(CaiBanViecHoSo):
    def test_r11_goc_co_dinh_khong_hoi_tu_chay(self):
        c, ghi = self.cai_dat(self.goc_cai)
        self.assertEqual(ghi['hoi'], [])
        self.assertTrue(c and c['tu_chay'])
        self.assertTrue(os.path.isfile(self.kd.KHOI_DONG))
        self.assertIn('lối tắt Bàn Việc trên Desktop', ghi['bao'][-1])                  # CHK019 (:602)

    def test_b43_goc_co_dinh_dung_thu_muc_rieng_khong_hop_chon(self):
        """B28 FR-006 giữ: máy cài bằng tệp cài không bao giờ hỏi chọn thư mục. B43: thư mục làm việc là Ban-Viec trong thư mục riêng."""
        c, ghi = self.cai_dat(self.goc_cai)
        tm = os.path.join(self.nha, 'Ban-Viec')
        self.assertEqual((c['thu_muc'], ghi['chon']), (tm, []))
        self.assertTrue(os.path.isdir(tm))
        self.assertEqual(json.loads(_doc(self.kd.CAU_HINH).decode('utf-8'))['thu_muc'], tm)

    def test_b43_goc_co_dinh_khong_tao_duoc_thu_muc_thi_khong_cai(self):
        _viet(os.path.join(self.nha, 'Ban-Viec'), b'mot tep chan cho thu muc')
        c, ghi = self.cai_dat(self.goc_cai)
        self.assertIsNone(c)
        self.assertEqual(ghi['chon'], [])
        self.assertFalse(os.path.exists(self.kd.CAU_HINH))

    def test_r11_cho_khac_van_hoi_nhu_cu(self):
        tm = os.path.join(self.T, 'lam')
        os.makedirs(tm)
        c, ghi = self.cai_dat(os.path.join(self.T, 'BanViec-tay'), chon=tm)
        self.assertEqual(len(ghi['hoi']), 1)
        self.assertEqual(len(ghi['chon']), 1)                                           # chép tay: người dùng chọn thư mục
        self.assertTrue(c and c['tu_chay'])
        self.assertEqual(c['thu_muc'], tm)
        # B24 T085, FR-022: tên tệp chương trình là chữ cấm (tests/mau-giao-dien/chu-cam.txt); lời vẫn chỉ đúng cách mở lại bằng lời thường
        self.assertIn('Bấm đúp tệp chương trình Bàn Việc', ghi['bao'][-1])
        self.assertNotIn('BanViec.exe', ghi['bao'][-1])

    def test_chep_tay_bo_chon_thi_khong_cai(self):
        c, ghi = self.cai_dat(os.path.join(self.T, 'BanViec-tay'))
        self.assertIsNone(c)
        self.assertEqual(len(ghi['chon']), 1)
        self.assertFalse(os.path.exists(self.kd.CAU_HINH))
        self.assertFalse([b for b in ghi['bao'] if 'syncthing' in b.lower() or 'đồng bộ' in b])   # B43: không còn lời về đồng bộ

    def test_c1_ten_co_dau_tep_khoi_dong_khong_hong(self):
        self.ho_so(os.path.join(self.T, 'Nguyễn'))
        self.kd.GOC = self.goc_cai
        self.assertTrue(self.kd.cai_tu_chay())
        b = _doc(self.kd.KHOI_DONG)
        self.assertNotIn(b'?', b)
        self.assertIn(b'"%LOCALAPPDATA%\\BanViec\\BanViec.exe" --nen', b)

    @unittest.skipUnless(os.name == 'nt', 'đường có biến %LOCALAPPDATA% chỉ mở rộng được trên Windows')
    def test_c1_ban_da_cai_doc_lai_dung_duong_co_dau(self):
        self.ho_so(os.path.join(self.T, 'Nguyễn'))
        kd = self.kd
        kd.GOC = self.goc_cai
        self.assertTrue(kd.cai_tu_chay())
        _viet(os.path.join(self.goc_cai, 'BanViec.exe'), b'x')
        _viet(os.path.join(self.goc_cai, 'tram.json'), '{}')

        class _KhongChay:
            DEVNULL = PIPE = None

            @staticmethod
            def run(*a, **k):
                raise OSError('bài không hỏi Windows tiến trình thật')
        self.doi(kd, 'subprocess', _KhongChay)
        self.assertEqual(kd.ban_da_cai(), [(os.path.join(self.goc_cai, 'BanViec.exe'), [])])

    def test_main_go_loi_tat_cu_sau_kiem_dang_truc(self):
        """B43, B49: mở Bàn Việc thì gỡ lối tắt cũ ở luồng nền, sau phép thử "đang trực rồi"; kết quả chỉ vào tram.log, không lên luồng ra."""
        kd, goi = self.kd, []
        khong_cai_claude(self, kd)
        self.doi(kd, 'GOC', self.T)
        self.doi(sys, 'argv', ['BanViec.exe', '--nen'])
        self.doi(kd, 'la_may_chu', lambda: False)
        self.doi(kd.may_cai, 'go_loi_tat_cu', lambda *a, **k: goi.append('go') or 'go-Gửi lên máy chủ.lnk')
        self.doi(kd.may_cai, 'bat_dong_bo', lambda *a, **k: goi.append('bat') or 'chua-cai')
        self.doi(kd, 'tiep_quan', lambda nen=False: False)
        self.doi(kd.giao_dien, 'dang_chay', lambda cong: True)
        with contextlib.redirect_stdout(io.StringIO()):                                # main đổi bảng mã luồng ra: không để lan sang bài khác
            self.assertEqual((kd.main(), goi), (0, []))                                # đang trực rồi: không làm gì
        kd.giao_dien.dang_chay = lambda cong: False
        self.doi(kd, 'doc_cau_hinh', lambda: (goi.append('doc'), None)[1])
        self.doi(kd, 'cai_dat', lambda: None)
        ra = io.StringIO()
        with contextlib.redirect_stdout(ra):
            self.assertEqual(kd.main(), 2)
        self.assertNotIn('syncthing', ra.getvalue().lower())
        if os.name != 'nt':                                                            # chỉ máy Windows có bản cũ để gỡ
            self.assertEqual(goi, ['doc'])
            return
        log, het = os.path.join(self.T, 'tram.log'), time.time() + 10
        while time.time() < het and not (os.path.isfile(log) and 'go-loi-tat-cu:' in _doc(log).decode('utf-8')):
            time.sleep(0.05)                                                           # luồng nền: chờ dòng nhật ký
        self.assertEqual(sorted(goi), ['doc', 'go'])
        self.assertIn('go-loi-tat-cu: go-', _doc(log).decode('utf-8'))                 # mã máy chỉ vào tram.log; không cấu hình thì không bật Syncthing


# ---------------------------------------------------------------- review vòng 1 (review-b-v1.md): P2, NÊN SỬA 1-3, 5, 6, 9
class CaiBanViecSuaV1(CaiBanViecHoSo):
    def thay_replace(self, duoi, loi):
        """os.replace từ chối suốt một lượt thay cho đích có tên duoi (tệp đang bị giữ): ghi_an_toan thử 5 lần rồi mới báo lỗi; lượt sau thì cho."""
        that, lan = os.replace, []

        def hong(a, b):
            if os.path.basename(b) == duoi and len(lan) < 5:
                lan.append(b)
                raise loi
            return that(a, b)
        self.doi(os, 'replace', hong)
        return lan

    def ghi_lenh(self):
        """subprocess giả của khoi_dong: ghi argv, trả rỗng. Thư mục hệ thống giả để bài chạy được trên mọi nền."""
        kd, goi, he = self.kd, [], os.path.join(self.T, 'Windows', 'System32')

        class _Ghi:
            DEVNULL = PIPE = None

            @staticmethod
            def run(argv, **k):
                goi.append(list(argv))
                return types.SimpleNamespace(stdout=b'', returncode=0)

            @staticmethod
            def Popen(argv, **k):
                goi.append(list(argv))
        self.doi(kd, 'subprocess', _Ghi)
        self.doi(kd.lo_drive, 'thu_muc_he_thong', lambda: he)
        return goi, os.path.join(he, 'WindowsPowerShell', 'v1.0', 'powershell.exe')

    def test_p2_ban_da_cai_goi_powershell_bang_duong_day_du(self):
        goi, ps = self.ghi_lenh()
        self.kd.ban_da_cai()
        self.assertEqual([g[0] for g in goi], [ps])

    def test_p2_syncthing_dang_chay_goi_powershell_bang_duong_day_du(self):
        if os.name != 'nt':
            self.skipTest('chỉ Windows hỏi tiến trình')
        sk = self.sk()
        _goi, ps = self.ghi_lenh()
        goi = []
        self.doi(sk.subprocess, 'run', lambda argv, **k: goi.append(list(argv)) or types.SimpleNamespace(stdout=b'', returncode=0))
        sk.May().syncthing_dang_chay()
        self.assertEqual([g[0] for g in goi], [ps])

    def test_p2_tiep_quan_goi_taskkill_bang_duong_day_du(self):
        kd = self.kd
        goi, ps = self.ghi_lenh()
        tai, dich = os.path.join(self.T, 'Tai ve', 'BanViec.exe'), os.path.join(self.T, 'Da cai', 'BanViec.exe')
        _viet(tai, b'ban moi')
        _viet(dich, b'ban cu')
        self.doi(kd, 'sys', types.SimpleNamespace(frozen=True, executable=tai))
        self.doi(kd, '_TOI', {})
        self.doi(kd, 'CAU_HINH', os.path.join(self.T, 'Tai ve', 'tram.json'))
        self.doi(kd, 'ban_da_cai', lambda: [(dich, [4321])])
        self.assertTrue(kd.tiep_quan())
        self.assertEqual(goi[0], [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(ps))), 'taskkill.exe'), '/F', '/PID', '4321'])

    def test_p2_cap_nhat_mo_nguoi_canh_bang_duong_day_du(self):
        """B27: không còn tệp lệnh cmd; bản cũ mở người canh bằng đường dẫn đầy đủ tới bản trước vừa cất (contracts/tep-lenh-thay-ban.md mục 1)."""
        kd = self.kd
        self.doi(kd, 'GOC', self.T)
        toi = os.path.join(self.T, 'BanViec.exe')
        _viet(toi, b'ban dang chay')
        self.doi(kd, 'sys', types.SimpleNamespace(frozen=True, executable=toi))
        self.doi(kd, 'TEN_EXE', 'BanViec.exe')
        self.doi(kd, '_TOI', {})
        self.doi(kd, '_thoat', lambda: None)                                            # không thoát tiến trình bài
        moi = os.path.join(self.T, 'moi', 'Tram.exe')
        _viet(moi, b'ban moi')
        with open(os.path.join(self.T, 'moi', 'phien-ban.json'), 'w', encoding='utf-8') as f:
            json.dump({'phien_ban': kd.tram.PHIEN_BAN + 1, 'sha256': hashlib.sha256(b'ban moi').hexdigest(), 'size': 7}, f)
        goi = []

        class _May:
            def gio(self):
                return 0

            def ngu(self, s):
                pass

            def mo(self, args):
                goi.append(list(args))
                kd.ghi_canh(4242)
                return types.SimpleNamespace(pid=4242, poll=lambda: None)
        with contextlib.redirect_stdout(io.StringIO()):                                # cap_nhat in chữ có dấu: không phụ thuộc bảng mã của luồng ra thật
            self.assertTrue(kd.cap_nhat(moi, may=_May()))
        self.assertEqual(goi[0][0], os.path.join(self.T, 'BanViec.truoc.exe'))
        self.assertTrue(os.path.isabs(goi[0][0]))
        self.assertFalse(os.path.exists(os.path.join(self.T, 'cap-nhat.cmd')))

    def test_p2_khong_lenh_he_thong_ten_tran(self):
        """subprocess.run/Popen/call trong ba tệp: phần tử đầu của danh sách lệnh không bao giờ là một chuỗi viết sẵn (tên trần)."""
        for ten in ('khoi_dong.py', 'may_cai.py', 'cai_mot_tep.py'):
            with open(os.path.join(GOC, 'tram', ten), encoding='utf-8') as f:
                cay = ast.parse(f.read())
            tran = [n.lineno for n in ast.walk(cay) if isinstance(n, ast.Call) and isinstance(n.func, (ast.Attribute, ast.Name))
                    and (n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id) in ('run', 'Popen', 'call', 'check_call', 'check_output', 'system', 'chay')
                    and n.args and isinstance(n.args[0], ast.List) and n.args[0].elts and isinstance(n.args[0].elts[0], ast.Constant)]
            self.assertEqual(tran, [], ten)

    def test_nen1_bat_ban_viec_hong_thi_loi_thuong(self):
        sk, cm = self.cmt()
        may = self.may(sk)
        may.chay_ngam = lambda *a, **k: (_ for _ in ()).throw(OSError('bị chặn'))
        self.assertEqual(cm.cai(may, self.goi()), 4)
        self.assertEqual(len(may.loi), 1)
        self.assertIn('lối tắt Bàn Việc', may.loi[0])
        self.assertTrue(os.path.isfile(os.path.join(sk.GOC_CAI, 'BanViec.exe')))

    def test_nen2_khong_co_desktop_thi_bo_loi_tat(self):
        sk, cm = self.cmt()
        may = self.may(sk)
        may.desktop = lambda: None
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual((may.tat, len(self.bat_ban_viec(may))), ([], 1))

    def test_nen3b_chep_lech_byte_thi_ma_4_khong_de_moi(self):
        sk, cm = self.cmt()
        self.doi(cm, 'shutil', types.SimpleNamespace(copyfile=lambda a, b: _viet(b, b'lech')))
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 4)
        self.assertFalse(os.path.exists(os.path.join(sk.GOC_CAI, 'BanViec.exe')))
        self.assertEqual(_tam_sot(sk.GOC_CAI), [])

    def test_nen5_dich_bi_khoa_thi_bao_dong_ban_viec(self):
        sk, cm = self.cmt()
        _viet(os.path.join(sk.GOC_CAI, 'BanViec.exe'), b'ban cu dang chay')                # bản cũ đang chạy: Windows không cho thay
        self.thay_replace('BanViec.exe', PermissionError('đang chạy'))
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 4)
        self.assertIn('đóng bàn việc', may.loi[0].lower())

    def test_v3_nen2_khong_quyen_ghi_khong_bao_ban_viec_dang_chay(self):
        sk, cm = self.cmt()
        that = os.makedirs

        def cam(p, *a, **k):
            if os.path.normcase(p).startswith(os.path.normcase(sk.GOC_CAI)):
                raise PermissionError('không có quyền ghi')
            return that(p, *a, **k)
        self.doi(os, 'makedirs', cam)
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 4)                                     # thư mục không ghi được
        self.assertNotIn('đóng bàn việc', may.loi[0].lower())
        self.assertIn('quyền ghi', may.loi[0])
        os.makedirs = that
        cu = os.path.join(sk.GOC_CAI, 'BanViec.exe')
        _viet(cu, b'ban cu chi doc')
        os.chmod(cu, 0o444)                                                              # tệp chỉ đọc, không có ai chạy
        self.addCleanup(os.chmod, cu, 0o666)
        self.thay_replace('BanViec.exe', PermissionError('không có quyền'))
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 4)
        self.assertNotIn('đóng bàn việc', may.loi[0].lower())

    def test_v3_nen6_loi_cho_nguoi_doc_khong_nhac_syncthing(self):
        sk, cm = self.cmt()
        loi = [v for k, v in vars(cm).items() if k.startswith('LOI_')]
        self.assertTrue(loi)
        self.assertFalse([c for c in loi if 'syncthing' in c.lower() or 'đồng bộ' in c.lower()])

    def test_nen9_chi_mo_rong_bien_khi_ghi_localappdata(self):
        kd = self.kd
        self.ghi_lenh()
        os.environ['X'] = 'khac'
        d = os.path.join(self.T, 'a$X')
        _viet(os.path.join(d, 'BanViec.exe'), b'x')
        _viet(os.path.join(d, 'tram.json'), '{}')
        _viet(kd.KHOI_DONG, '@echo off\r\ncd /d "%s"\r\nstart "BanViec" "%s" --nen\r\n' % (d, os.path.join(d, 'BanViec.exe')))
        self.assertEqual(kd.ban_da_cai(), [(os.path.join(d, 'BanViec.exe'), [])])     # máy cài kiểu cũ: đường có $ đọc nguyên

    # ------------------------------------------------------------ giao lại lần 1 (review-b-v3.md): P1
    def test_gl1_p1_bat_ban_viec_khong_truyen_luong(self):
        """Đi qua May.chay_ngam thật, chỉ thay subprocess. BanViec.exe bật như tiep_quan (khoi_dong.py:724): không luồng vào ra nào, để bản
        --windowed tự ghi nhật ký vào tram.log (contracts mục 5)."""
        sk, cm = self.cmt()
        ghi = []
        self.doi(sk, 'subprocess', types.SimpleNamespace(DEVNULL=subprocess.DEVNULL, Popen=lambda argv, **k: ghi.append((list(argv), k))))
        may = self.may(sk)
        may.chay_ngam = sk.May.chay_ngam.__get__(may)                                  # bỏ bản ghi của máy giả, dùng hàm thật
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual([g[0] for g in ghi], [[os.path.join(sk.GOC_CAI, 'BanViec.exe')]])
        ban = ghi[0][1]
        self.assertEqual(sorted(k for k in ban if k in ('stdin', 'stdout', 'stderr')), [])
        self.assertEqual((ban['cwd'], ban['creationflags'], ban['close_fds'], ban['env'].get('PYINSTALLER_RESET_ENVIRONMENT')), (sk.GOC_CAI, AN | TACH, True, '1'))


# ---------------------------------------------------------------- B28 (specs/029): bấm đúp là lên
class BamDupLaLen(CaiBanViecHoSo):
    """Khoá một tiến trình ở tệp cài và Bàn Việc; cửa sổ chờ đóng trước mọi hộp báo (FR-001..FR-005)."""

    def test_tep_cai_khoa_ban_dua_cua_so_ben_kia_len_khong_ghi_gi(self):
        sk, cm = self.cmt()
        may = self.may(sk)
        may.khoa, may.ben_kia = False, True                                              # tệp cài khác đang cài
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertFalse(os.path.exists(sk.GOC_CAI))                                     # không chép gì
        self.assertEqual((may.loi, may.goi), ([], []))                                  # không hộp lỗi
        self.assertIn('dua-len-ben-kia', may.su)

    def test_tep_cai_ban_viec_cung_ban_dang_chay_chi_mo_cua_so(self):
        sk, cm = self.cmt()
        may = self.may(sk)
        may.khoa, may.ban = False, (8767, 67)                                            # hàng gói giả ghi phien_ban 67
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertFalse(os.path.exists(sk.GOC_CAI))
        self.assertEqual((may.loi, may.goi), ([], []))
        self.assertIn(('mo-cua-so', 8767), may.su)

    def test_tep_cai_ban_viec_cu_hon_dang_chay_thi_thay_ban_nhu_truoc(self):
        sk, cm = self.cmt()
        may = self.may(sk)
        may.khoa, may.ban = False, (8767, 60)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(len(self.bat_ban_viec(may)), 1)                                 # đi đường thay bản có sẵn (tiep_quan)

    def test_hai_tep_cai_khi_ban_viec_cu_hon_dang_chay_lan_hai_thoat_im(self):
        """Review v1 NÊN SỬA 1 (Codex 7 ở ca cập nhật): Bàn Việc bản cũ hơn giữ khoá chung thì tệp cài đi đường thay bản không khoá chung;
        tệp cài thứ hai vẫn phải gặp khoá riêng của tệp cài, chỉ đưa cửa sổ của tệp cài kia lên, không chép, không hộp lỗi, không mở Bàn Việc."""
        sk, cm = self.cmt()
        may = self.may(sk)
        may.khoa, may.ban, may.khoa_cai = False, (8767, 60), False                     # tệp cài thứ nhất đang giữ cai.khoa
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual((may.loi, may.goi), ([], []))
        self.assertFalse(os.path.exists(sk.CAI_TAM))                                    # không tranh cai-tam
        self.assertIn(('dua-len', 'cai.khoa'), may.su)

    def test_tep_cai_lay_khoa_rieng_truoc_khoa_chung_va_nha_het(self):
        import mot_tien_trinh
        sk, cm = self.cmt()
        may = self.may(sk)
        may.khoa, may.ban = False, (8767, 60)                                           # khoá riêng là khoá thật: lượt này giữ được
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(len(self.bat_ban_viec(may)), 1)                                # vẫn thay bản như trước
        self.assertEqual(may.su[:2], ['mo-cho', ('lay-khoa', 'cai.khoa')])
        self.assertEqual(mot_tien_trinh._GIU, {})                                       # nhả trước khi mở Bàn Việc
        self.assertEqual(os.path.basename(mot_tien_trinh.tep_khoa_cai()), 'cai.khoa')
        self.assertEqual(os.path.dirname(mot_tien_trinh.tep_khoa_cai()), os.path.dirname(mot_tien_trinh.tep_khoa()))

    def test_tep_cai_giu_khoa_luc_chep_nha_truoc_khi_mo_ban_viec(self):
        import mot_tien_trinh
        sk, cm = self.cmt()
        may = self.may(sk)
        luc = {}
        chep_that, ngam_that = cm._chep, may.chay_ngam

        def chep(nguon, dich, bam=None):
            luc['chep'] = bool(mot_tien_trinh._GIU)
            return chep_that(nguon, dich, bam)

        def ngam(argv, cwd, env, co, im=False):
            if os.path.basename(argv[0]) == 'BanViec.exe':
                luc['mo'] = (bool(mot_tien_trinh._GIU), may.su[-1:])
            return ngam_that(argv, cwd, env, co, im)
        self.doi(cm, '_chep', chep)
        may.chay_ngam = ngam
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(luc, {'chep': True, 'mo': (False, ['dong-cho'])})                # Bàn Việc vừa mở lấy được khoá ngay
        self.assertEqual(mot_tien_trinh._GIU, {})

    def test_hop_bao_hien_sau_khi_cua_so_cho_dong(self):
        sk, cm = self.cmt()
        _viet(sk.GOC_CAI, b'mot tep chan cho thu muc')                                  # không ghi được: LOI_GHI
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 4)
        self.assertEqual([x for x in may.su if x != ('lay-khoa', 'cai.khoa')], ['mo-cho', 'dong-cho'])
        self.assertEqual(len(may.loi), 1)

    def test_ban_viec_khoa_ban_mo_cua_so_ben_kia_khong_bat_gi(self):
        kd, goi = self.kd, []
        sk = kd.may_cai
        may = self.may(sk)
        may.khoa, may.ban = False, (8766, 68)
        self.doi(kd, 'GOC', self.T)                                                      # mã cũ đi tiếp thì tram.log vào chỗ tạm, không vào tram/
        self.doi(sk, 'May', lambda: may)
        self.doi(sys, 'argv', ['BanViec.exe'])
        self.doi(kd, 'tiep_quan', lambda nen=False: goi.append('tiep') or False)
        self.doi(kd.giao_dien, 'dang_chay', lambda cong: False)                        # bên giữ chưa mở cổng lúc hỏi lần đầu
        self.doi(sk, 'go_loi_tat_cu', lambda *a, **k: goi.append('go') or 'khong-co')
        self.doi(sk, 'bat_dong_bo', lambda *a, **k: goi.append('bat') or 'chua-cai')
        self.doi(kd, 'doc_cau_hinh', lambda: goi.append('doc'))
        self.doi(kd, 'cai_dat', lambda: None)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(kd.main(), 0)
        self.assertEqual(goi, [])                                                        # không thay bản, không gỡ gì, không cài
        self.assertIn(('mo-cua-so', 8766), may.su)


class DaCaiXongLaThat(CaiBanViecHoSo):
    """B28 FR-008, FR-009: "Đã cài xong" chỉ khi đọc lại được tram.json; bản cài dở có đường làm tiếp."""

    def test_da_cai_xong_khi_doc_lai_duoc(self):
        c, ghi = self.cai_dat(self.goc_cai)
        self.assertEqual(c['thu_muc'], os.path.join(self.nha, 'Ban-Viec'))
        self.assertIn('Đã cài xong', ghi['bao'][-1])

    def test_ghi_tram_json_hong_thi_khong_bao_da_cai_xong(self):
        c, ghi = self.cai_dat(self.goc_cai, cau_hinh=os.path.join(self.T, 'khong-co', 'tram.json'))
        self.assertEqual((c or {}).get('thu_muc'), os.path.join(self.nha, 'Ban-Viec'))   # lần này vẫn chạy
        self.assertFalse([b for b in ghi['bao'] if 'Đã cài xong' in b])
        self.assertIn('chưa lưu được', ghi['bao'][-1])

    def test_cai_tam_dang_dung_thi_thay_ban_o_do_giu_thu_muc_lam_viec(self):
        sk, cm = self.cmt()
        _viet(os.path.join(sk.CAI_TAM, 'BanViec.exe'), b'ban-tu-cai')
        _viet(os.path.join(sk.CAI_TAM, 'tram.json'), '{"thu_muc": "C:\\Lam"}')
        truoc = _doc(os.path.join(sk.CAI_TAM, 'tram.json'))
        tam_moi = os.path.join(sk.CAI_TAM, 'tram.json.4242.1.tram')     # bản ở cai-tam có thể đang ghi tram.json (B22-2): tạm vừa tạo không bị xoá
        _viet(tam_moi, '{}')
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertTrue(os.path.exists(tam_moi))
        self.assertEqual(may.loi, [])                                                    # không còn hộp "báo người điều hành"
        tam = os.path.join(sk.CAI_TAM, 'BanViec.exe')
        self.assertEqual(_doc(tam), b'ban-viec-gia')                                     # bản mới vào đúng chỗ đang dùng
        self.assertEqual(_doc(os.path.join(sk.CAI_TAM, 'tram.json')), truoc)             # thư mục làm việc giữ nguyên
        self.assertEqual([(g[1], g[2]) for g in self.bat_ban_viec(may)], [([tam], sk.CAI_TAM)])


if __name__ == '__main__':
    unittest.main()
