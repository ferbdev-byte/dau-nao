# -*- coding: utf-8 -*-
"""Cài Bàn Việc bằng một tệp, phần trên máy nhân sự (specs 020-b12-mot-tep-cai, nhóm B): Syncthing đi kèm (tram/syncthing_kem.py),
tệp cài (tram/cai_mot_tep.py) và sáu chỗ sửa của tram/khoi_dong.py.

Mọi việc đụng máy đi qua một máy giả (lớp con của syncthing_kem.May) ghi lại lời gọi: không chạy syncthing.exe hay BanViec.exe thật, không tạo
lối tắt thật trên Desktop thật. Mỗi bài đặt LOCALAPPDATA, APPDATA, USERPROFILE, PROGRAMDATA vào một thư mục tạm riêng rồi mới nạp lại mô-đun,
vì chỗ cài (GOC_CAI, ST_HOME, CAI_TAM) tính lúc nạp. Hàng gói giả dựng theo đúng chuỗi của contracts/hang-so.md mục 3, không nhập mã nhóm A.
Bài chỉ chạy được trên Windows thật (lối tắt thật, đọc lại đường có biến %LOCALAPPDATA%) đánh dấu skipUnless(os.name == 'nt').
"""
import contextlib
import importlib
import re
import subprocess
import types
import xml.etree.ElementTree as ET

from khung import *  # noqa: F401,F403  (kho tạm, các mô-đun Bàn Việc đã nạp)

BAN_GHIM = '2.1.7'                       # contracts/hang-so.md mục 1, 3
RELAY = 'dynamic+https://relays.syncthing.net/endpoint'
AN, TACH, NHOM = 0x08000000, 0x00000008, 0x00000200   # CREATE_NO_WINDOW, DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP
SAU_TEN = ('BanViec.exe', 'syncthing.exe', 'may-chu.txt', 'LICENSE-syncthing.txt', 'NGUON-syncthing.txt', 'ghim.json')
CAU_HINH_GIA = ('<configuration version="51">\n <device id="AAAAAAA" name="may-gia"></device>\n'      # như generate: mặc định, giao diện ra mọi mạng
                ' <gui enabled="true" tls="false"><address>0.0.0.0:18384</address><apikey>khoa-gia</apikey><theme>default</theme></gui>\n'
                ' <options><listenAddress>default</listenAddress><globalAnnounceEnabled>true</globalAnnounceEnabled>'
                '<localAnnounceEnabled>true</localAnnounceEnabled><relaysEnabled>true</relaysEnabled><natEnabled>true</natEnabled>'
                '<urAccepted>0</urAccepted><startBrowser>true</startBrowser><autoUpgradeIntervalH>12</autoUpgradeIntervalH>'
                '<crashReportingEnabled>true</crashReportingEnabled></options>\n</configuration>\n')
CAU_HINH_DUNG = ('<configuration version="51">\n <device id="AAAAAAA" name="may-gia"></device>\n'     # đã đặt đủ R4
                 ' <gui enabled="true" tls="false"><address>127.0.0.1:8384</address><apikey>khoa-gia</apikey></gui>\n'
                 ' <options><listenAddress>' + RELAY + '</listenAddress><globalAnnounceEnabled>true</globalAnnounceEnabled>'
                 '<localAnnounceEnabled>false</localAnnounceEnabled><relaysEnabled>true</relaysEnabled><natEnabled>false</natEnabled>'
                 '<urAccepted>-1</urAccepted><startBrowser>false</startBrowser><autoUpgradeIntervalH>0</autoUpgradeIntervalH>'
                 '<crashReportingEnabled>false</crashReportingEnabled></options>\n</configuration>\n')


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


def _cau_hinh(p, cong):
    _viet(p, '<configuration><gui tls="false"><address>127.0.0.1:%d</address><apikey>k</apikey></gui></configuration>' % cong)


def _cong_dong():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    cong = s.getsockname()[1]
    s.close()
    return cong


class SyncthingKemHoSo(unittest.TestCase):
    """Hồ sơ người dùng giả cho mỗi bài: biến môi trường trỏ vào thư mục tạm, mô-đun nạp lại theo chỗ mới, máy giả ghi lời gọi. Không có bài riêng."""

    def setUp(self):
        import khoi_dong
        import ghi_an_toan
        self.kd = khoi_dong
        self.addCleanup(ghi_an_toan.dat_bao, None)          # khoi_dong.main() đặt nơi báo ghi tram.log: không để lan sang bài sau (ghi vào thư mục mã)
        self.T = tempfile.mkdtemp(prefix='st-kem-', dir=TMP)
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
        for ten in ('syncthing_kem', 'cai_mot_tep'):
            if ten in sys.modules:
                importlib.reload(sys.modules[ten])
            elif importlib.util.find_spec(ten):
                importlib.import_module(ten)

    def ho_so(self, nha):
        self.nha = nha
        self.local = os.path.join(nha, 'AppData', 'Local')
        self.roaming = os.path.join(nha, 'AppData', 'Roaming')
        self.desk = os.path.join(nha, 'Desktop')
        os.makedirs(self.desk, exist_ok=True)
        for k in list(os.environ):
            if k.upper().startswith(('STHOME', 'STCONF', 'STDATA', 'STGUI')):
                del os.environ[k]
        os.environ.update(LOCALAPPDATA=self.local, APPDATA=self.roaming, USERPROFILE=nha, HOME=nha, PROGRAMDATA=os.path.join(self.T, 'ProgramData'))
        self.kd.KHOI_DONG = os.path.join(self.roaming, 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup', os.path.basename(self.kd.KHOI_DONG))
        self.goc_cai = os.path.join(self.local, 'BanViec')                             # contracts/hang-so.md mục 4
        self.st_home = os.path.join(self.goc_cai, 'syncthing', 'cau-hinh')
        self.nap_lai()

    def nap(self, ten):
        self.assertIsNotNone(importlib.util.find_spec(ten), 'chưa có tram/%s.py' % ten)
        return importlib.import_module(ten)

    def sk(self):
        sk = self.nap('syncthing_kem')
        self.assertEqual((sk.GOC_CAI, sk.ST_HOME), (self.goc_cai, self.st_home))
        return sk

    def may(self, sk):
        desk, tep_khoa = self.desk, os.path.join(self.local, 'khoa-thu', 'mot-tien-trinh.khoa')   # trong LOCALAPPDATA như thật, ngoài GOC_CAI

        class MayGia(sk.May):
            def __init__(s):
                s.may_chu, s.dang, s.da_cai, s.cong, s.goi, s.loi, s.tat, s.hoi_cong = False, [], [], False, [], [], [], []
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

            def syncthing_dang_chay(s):
                return list(s.dang)

            def ban_viec_da_cai(s):
                return list(s.da_cai)

            def chay_ngam(s, argv, cwd, env, co, im=False):
                s.goi.append(('ngam', list(argv), cwd, dict(env), co))
                if os.path.basename(argv[0]).lower() == 'syncthing.exe':
                    s.dang.append((99, argv[0]))

            def chay_cho(s, argv, env, het_gio):
                s.goi.append(('cho', list(argv), None, dict(env), het_gio))
                if argv[1:2] == ['generate']:
                    _viet(os.path.join(argv[2].split('=', 1)[1], 'config.xml'), CAU_HINH_GIA)
                return 0

            def bao(s, chu):
                s.loi.append(chu)

            def desktop(s):
                return desk

            def viet_loi_tat(s, p, dich):
                s.tat.append((p, dich))
                _viet(p, dich)

            def cong_tra_loi(s, cong):
                s.hoi_cong.append(cong)
                return s.cong

            def ping(s, het_gio=None):
                return True

            def ngu(s, giay):
                s.gio += giay
        return MayGia()

    def goi(self, sua=None, ban_viec=b'ban-viec-gia', st=b'syncthing-gia'):
        """Hàng gói giả đúng sáu tên của contracts mục 3. sua(ghim) đổi ghim.json trước khi ghi."""
        g = os.path.join(self.T, 'goi')
        _viet(os.path.join(g, 'BanViec.exe'), ban_viec)
        _viet(os.path.join(g, 'syncthing.exe'), st)
        _viet(os.path.join(g, 'may-chu.txt'), 'AAAAAAA-BBBBBBB-CCCCCCC-DDDDDDD-EEEEEEE-FFFFFFF-GGGGGGG-HHHHHHH')
        _viet(os.path.join(g, 'LICENSE-syncthing.txt'), 'Mozilla Public License Version 2.0\n')
        _viet(os.path.join(g, 'NGUON-syncthing.txt'), 'Syncthing 2.1.7, MPL-2.0, https://github.com/syncthing/syncthing/releases/tag/v2.1.7\n')
        ghim = {'v': 1, 'syncthing_ban': BAN_GHIM, 'syncthing_sha256': _sha(st), 'ban_viec_sha256': _sha(ban_viec), 'phien_ban': 67}
        if sua:
            ghim = sua(ghim)
        _viet(os.path.join(g, 'ghim.json'), ghim if isinstance(ghim, (str, bytes)) else json.dumps(ghim))
        return g


# ---------------------------------------------------------------- cổng T001-B: hai mô-đun mới có, st_tep biết cấu hình đi kèm
class SyncthingKemCong(SyncthingKemHoSo):
    def test_co_hai_mo_dun_moi(self):
        self.assertIsNotNone(importlib.util.find_spec('syncthing_kem'), 'chưa có tram/syncthing_kem.py')
        self.assertIsNotNone(importlib.util.find_spec('cai_mot_tep'), 'chưa có tram/cai_mot_tep.py')

    def test_st_tep_them_cau_hinh_di_kem_o_cuoi(self):
        tep = self.kd.st_tep()
        self.assertEqual(tep[0], os.path.join(self.local, 'Syncthing', 'config.xml'))       # chỗ cài kiểu thường vẫn xét trước (máy đang dùng không đổi)
        self.assertEqual(tep[-1], os.path.join(self.st_home, 'config.xml'))


# ---------------------------------------------------------------- T005: bật Syncthing đi kèm
class SyncthingKemBat(SyncthingKemHoSo):
    def cai_st(self, sk, cau_hinh=True):
        _viet(sk.ST_EXE, b'syncthing-gia')
        if cau_hinh:
            _viet(os.path.join(sk.ST_HOME, 'config.xml'), CAU_HINH_DUNG)

    def lan_bat(self, may):
        return [g for g in may.goi if g[0] == 'ngam']

    def test_cho_cai_dung_hop_dong(self):
        sk = self.sk()
        self.assertEqual((sk.ST_DIR, sk.ST_EXE, sk.CAI_TAM, sk.TEN_LOI_TAT),
                         (os.path.join(self.goc_cai, 'syncthing'), os.path.join(self.goc_cai, 'syncthing', 'syncthing.exe'),
                          os.path.join(self.goc_cai, 'cai-tam'), 'Bàn Việc.lnk'))
        self.assertTrue(sk.la_goc_cai(self.goc_cai) and sk.la_goc_cai(self.goc_cai + os.sep))
        self.assertFalse(sk.la_goc_cai(os.path.join(self.T, 'BanViec')) or sk.la_goc_cai(''))

    def test_fr005_lenh_co_va_moi_truong(self):
        sk = self.sk()
        self.cai_st(sk)
        os.environ.update(STGUIADDRESS='0.0.0.0:8384', STHOMEDIR=os.path.join(self.T, 'la'), STNOUPGRADE='')
        may = self.may(sk)
        sk.bat_neu_can(may)
        bat = self.lan_bat(may)
        self.assertEqual(len(bat), 1)
        _l, argv, cwd, env, co = bat[0]
        self.assertEqual(argv, [sk.ST_EXE, 'serve', '--home=' + sk.ST_HOME, '--no-browser', '--no-console', '--no-upgrade'])
        self.assertEqual(co, AN | NHOM)                      # không DETACHED_PROCESS (R20)
        self.assertEqual((env.get('STNOUPGRADE'), env.get('STNODEFAULTFOLDER')), ('1', '1'))
        self.assertFalse([k for k in env if k.upper().startswith(('STHOME', 'STCONF', 'STDATA', 'STGUI'))])

    def test_chua_cai_thi_khong_lam_gi(self):
        sk = self.sk()
        may = self.may(sk)
        sk.bat_neu_can(may)
        self.assertEqual(may.goi, [])

    def test_fr006_khong_bat_tren_may_chu(self):
        sk = self.sk()
        self.cai_st(sk)
        may = self.may(sk)
        may.may_chu = True
        sk.bat_neu_can(may)
        self.assertEqual(may.goi, [])

    def test_fr006_dang_co_syncthing_chay_thi_khong_bat(self):
        sk = self.sk()
        self.cai_st(sk)
        may = self.may(sk)
        may.dang = [(4321, os.path.join(self.T, 'Khac', 'syncthing.exe'))]
        sk.bat_neu_can(may)
        self.assertEqual(self.lan_bat(may), [])

    def test_fr006_khong_bat_hai_lan(self):
        sk = self.sk()
        self.cai_st(sk)
        may = self.may(sk)
        sk.bat_neu_can(may)
        sk.bat_neu_can(may)
        self.assertEqual(len(self.lan_bat(may)), 1)

    def test_r7_khong_thay_tien_trinh_ma_co_cau_hinh_khac_thi_khong_bat(self):
        sk = self.sk()
        self.cai_st(sk)
        _viet(os.path.join(self.local, 'Syncthing', 'config.xml'), CAU_HINH_GIA)
        may = self.may(sk)
        sk.bat_neu_can(may)
        self.assertEqual(may.goi, [])

    def test_r7_khong_thay_tien_trinh_khong_cau_hinh_khac_thi_bat_mot_lan(self):
        sk = self.sk()
        self.cai_st(sk)
        may = self.may(sk)
        sk.bat_neu_can(may)
        self.assertEqual(len(self.lan_bat(may)), 1)

    def test_a1_cong_giao_dien_tra_loi_thi_khong_bat(self):
        sk = self.sk()
        self.cai_st(sk)
        may = self.may(sk)
        may.cong = True
        sk.bat_neu_can(may)
        self.assertEqual((may.hoi_cong, self.lan_bat(may)), ([8384], []))

    def test_fr007_an2_an7_cau_hinh_sinh_ra(self):
        sk = self.sk()
        self.cai_st(sk, cau_hinh=False)
        may = self.may(sk)
        sk.bat_neu_can(may)
        sinh = [g for g in may.goi if g[0] == 'cho']
        self.assertEqual(len(sinh), 1)
        self.assertEqual(sinh[0][1], [sk.ST_EXE, 'generate', '--home=' + sk.ST_HOME])
        self.assertEqual(sinh[0][3].get('STNOUPGRADE'), '1')
        goc = ET.parse(os.path.join(sk.ST_HOME, 'config.xml')).getroot()
        o = goc.find('options')
        self.assertEqual([x.text for x in o.findall('listenAddress')], [RELAY])
        for ten, gia_tri in (('localAnnounceEnabled', 'false'), ('natEnabled', 'false'), ('relaysEnabled', 'true'), ('globalAnnounceEnabled', 'true'),
                             ('startBrowser', 'false'), ('autoUpgradeIntervalH', '0'), ('urAccepted', '-1'), ('crashReportingEnabled', 'false')):
            self.assertEqual(o.findtext(ten), gia_tri, ten)
        self.assertEqual(goc.find('gui').findtext('address'), '127.0.0.1:18384')       # generate giả để 0.0.0.0: phải ép về 127.0.0.1, giữ cổng
        self.assertEqual(goc.find('gui').findtext('apikey'), 'khoa-gia')       # khoá của chính máy này giữ nguyên
        self.assertEqual(len(self.lan_bat(may)), 1)

    def test_da_co_cau_hinh_thi_khong_sua(self):
        sk = self.sk()
        self.cai_st(sk)
        truoc = _doc(os.path.join(sk.ST_HOME, 'config.xml'))
        may = self.may(sk)
        sk.bat_neu_can(may)
        self.assertEqual(_doc(os.path.join(sk.ST_HOME, 'config.xml')), truoc)
        self.assertEqual([g for g in may.goi if g[0] == 'cho'], [])

    def test_fr008_an3_khong_lenh_quyen_may(self):
        cam = {'sc', 'sc.exe', 'netsh', 'netsh.exe', 'runas', 'runas.exe', 'reg', 'reg.exe', 'schtasks', 'schtasks.exe'}
        for ten in ('syncthing_kem.py', 'cai_mot_tep.py'):
            p = os.path.join(GOC, 'tram', ten)
            self.assertTrue(os.path.isfile(p), ten)
            with open(p, encoding='utf-8') as f:
                cay = ast.parse(f.read())
            chu = [n.value for n in ast.walk(cay) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
            self.assertFalse([c for c in chu if c.strip().lower() in cam], ten)
            self.assertFalse([c for c in chu if 'HKLM' in c or 'HKEY_LOCAL_MACHINE' in c or 'Program Files' in c], ten)


# ---------------------------------------------------------------- T006: tệp cài
class CaiMotTep(SyncthingKemHoSo):
    def cmt(self):
        sk = self.sk()
        return sk, self.nap('cai_mot_tep')

    def bat_ban_viec(self, may):
        return [g for g in may.goi if g[0] == 'ngam' and os.path.basename(g[1][0]) == 'BanViec.exe']

    def test_may_moi_chua_co_syncthing(self):
        sk, cm = self.cmt()
        os.environ.update(_MEIPASS2=os.path.join(self.T, '_MEI1'), _PYI_APPLICATION_HOME_DIR='x')
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        exe = os.path.join(sk.GOC_CAI, 'BanViec.exe')
        self.assertEqual(_doc(exe), b'ban-viec-gia')
        self.assertTrue(os.path.isfile(os.path.join(sk.GOC_CAI, 'may-chu.txt')))
        self.assertEqual(_doc(sk.ST_EXE), b'syncthing-gia')
        self.assertEqual(_doc(os.path.join(sk.ST_DIR, 'LICENSE-syncthing.txt')), _doc(os.path.join(self.T, 'goi', 'LICENSE-syncthing.txt')))   # C2
        self.assertIn('MPL-2.0', _doc(os.path.join(sk.ST_DIR, 'NGUON-syncthing.txt')).decode('utf-8'))
        self.assertTrue(os.path.isfile(os.path.join(sk.ST_HOME, 'config.xml')))
        self.assertFalse(os.path.exists(os.path.join(sk.GOC_CAI, 'tram.json')))
        self.assertEqual(may.tat, [(os.path.join(self.desk, 'Bàn Việc.lnk'), exe)])
        bat = self.bat_ban_viec(may)
        self.assertEqual(len(bat), 1)
        _l, argv, cwd, env, co = bat[0]
        self.assertEqual((argv, cwd, co), ([exe], sk.GOC_CAI, AN | TACH))
        self.assertFalse([k for k in env if k.upper().startswith(('_MEI', '_PYI'))])        # FR-019
        self.assertEqual(env.get('PYINSTALLER_RESET_ENVIRONMENT'), '1')
        self.assertEqual([g for g in may.goi if g[0] == 'ngam' and 'syncthing' in g[1][0].lower()], [])   # BanViec.exe tự bật Syncthing

    def test_n5_co_syncthing_dang_chay_thi_khong_cai_syncthing(self):
        sk, cm = self.cmt()
        may = self.may(sk)
        may.dang = [(77, os.path.join(self.T, 'Programs', 'Syncthing', 'syncthing.exe'))]
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertFalse(os.path.exists(sk.ST_EXE))
        self.assertEqual([g for g in may.goi if g[0] == 'cho'], [])          # không generate
        self.assertEqual(len(self.bat_ban_viec(may)), 1)

    def test_n5_co_cau_hinh_syncthing_khac_thi_khong_cai_syncthing(self):
        sk, cm = self.cmt()
        _viet(os.path.join(self.local, 'Syncthing', 'config.xml'), CAU_HINH_GIA)
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertFalse(os.path.exists(sk.ST_EXE) or os.path.exists(sk.ST_HOME))
        self.assertEqual([g for g in may.goi if g[0] == 'cho'], [])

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
        self.assertEqual(sorted(_anh(sk.GOC_CAI)), [tam])                                # chỉ chép vào CAI_TAM
        self.assertEqual((may.tat, os.listdir(self.desk)), ([], []))
        bat = self.bat_ban_viec(may)
        self.assertEqual([(g[1], g[2]) for g in bat], [([tam], sk.CAI_TAM)])
        self.assertEqual([g for g in may.goi if g[0] == 'cho'], [])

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
        _viet(sk.ST_EXE, b'syncthing-gia')
        os.utime(sk.ST_EXE, (1_000_000, 1_000_000))
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(os.path.getmtime(sk.ST_EXE), 1_000_000)
        self.assertEqual(_tam_sot(os.path.dirname(sk.ST_EXE)), [])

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
        hong = (lambda g: dict(g, v=2), lambda g: dict(g, v=True), lambda g: dict(g, syncthing_ban='2.1.8'), lambda g: dict(g, phien_ban=0),
                lambda g: dict(g, phien_ban=True), lambda g: dict(g, phien_ban='67'), lambda g: dict(g, syncthing_sha256=g['syncthing_sha256'].upper()),
                lambda g: dict(g, ban_viec_sha256=g['ban_viec_sha256'][:63]), lambda g: {k: v for k, v in g.items() if k != 'phien_ban'},
                lambda g: dict(g, ban_viec_sha256=_sha(b'khac')), lambda g: dict(g, syncthing_sha256=_sha(b'khac')), lambda g: [g], lambda g: '{khong phai json')
        for i, sua in enumerate(hong):
            g = self.goi(sua)
            truoc = _anh(self.T)
            may = self.may(sk)
            self.assertEqual(cm.cai(may, g), 3, i)
            self.assertEqual((_anh(self.T), may.goi, len(may.loi)), (truoc, [], 1), i)
        for ten in SAU_TEN:                                                                # thiếu một tệp
            g = self.goi()
            os.remove(os.path.join(g, ten))
            may = self.may(sk)
            self.assertEqual(cm.cai(may, g), 3, ten)
            self.assertFalse(os.path.exists(sk.GOC_CAI), ten)

    def test_u11_thu_tu_kiem(self):
        sk, cm = self.cmt()
        g = self.goi(lambda x: dict(x, v=2))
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


# ---------------------------------------------------------------- T007: sáu chỗ của khoi_dong.py
class _MaySyncthingGia(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.hit.append(self.path)
        self.send_response(self.server.ma)
        self.end_headers()
        self.wfile.write(b'{"ping": "pong"}')

    def log_message(self, *a):
        pass


class SyncthingKemKhoiDong(SyncthingKemHoSo):
    def may_http(self, ma):
        s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _MaySyncthingGia)
        s.ma, s.hit = ma, []
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (s.shutdown(), s.server_close()))
        return s

    def test_fr011_st_may_nay_loi_noi_thi_thu_cau_hinh_ke(self):
        s = self.may_http(200)
        _cau_hinh(os.path.join(self.local, 'Syncthing', 'config.xml'), _cong_dong())     # bản thường đã tắt: nối không được
        _cau_hinh(os.path.join(self.st_home, 'config.xml'), s.server_address[1])
        self.assertEqual(self.kd.st_may_nay('/rest/system/ping'), {'ping': 'pong'})
        self.assertEqual(s.hit, ['/rest/system/ping'])

    def test_fr011_st_may_nay_http_error_khong_thu_tiep(self):
        a, b = self.may_http(403), self.may_http(200)
        _cau_hinh(os.path.join(self.local, 'Syncthing', 'config.xml'), a.server_address[1])
        _cau_hinh(os.path.join(self.roaming, 'Syncthing', 'config.xml'), b.server_address[1])
        self.assertRaises(urllib.error.HTTPError, self.kd.st_may_nay, '/rest/system/ping')
        self.assertEqual((a.hit, b.hit), (['/rest/system/ping'], []))

    def cai_dat(self, goc, lam=True):
        kd, ghi = self.kd, {'hoi': [], 'bao': []}
        kd.GOC, kd.CAU_HINH = goc, os.path.join(self.T, 'tram.json')
        tm = os.path.join(self.T, 'lam')
        os.makedirs(tm, exist_ok=True)
        cu = (kd.thu_muc_syncthing, kd.hoi_co, kd.bao, kd.xin_noi, kd.chon_thu_muc)
        self.addCleanup(lambda: (setattr(kd, 'thu_muc_syncthing', cu[0]), setattr(kd, 'hoi_co', cu[1]), setattr(kd, 'bao', cu[2]),
                                 setattr(kd, 'xin_noi', cu[3]), setattr(kd, 'chon_thu_muc', cu[4])))
        kd.thu_muc_syncthing = lambda: (([tm] if lam else []), '')
        kd.hoi_co = lambda chu: (ghi['hoi'].append(chu), True)[1]
        kd.bao = lambda chu: ghi['bao'].append(chu)
        kd.xin_noi = lambda: None
        kd.chon_thu_muc = lambda t: ''
        that = os.path.isdir                                 # bài chạy được cả trên máy chủ: chỉ chốt C:\Kho\_DAU-NAO trả False
        os.path.isdir = lambda p: False if str(p).lower() == r'c:\kho\_dau-nao' else that(p)
        try:
            return kd.cai_dat(), ghi
        finally:
            os.path.isdir = that

    def test_r11_goc_co_dinh_khong_hoi_tu_chay(self):
        c, ghi = self.cai_dat(self.goc_cai)
        self.assertEqual(ghi['hoi'], [])
        self.assertTrue(c and c['tu_chay'])
        self.assertTrue(os.path.isfile(self.kd.KHOI_DONG))
        self.assertIn('lối tắt Bàn Việc trên Desktop', ghi['bao'][-1])                  # CHK019 (:602)

    def test_r11_cho_khac_van_hoi_nhu_cu(self):
        c, ghi = self.cai_dat(os.path.join(self.T, 'BanViec-tay'))
        self.assertEqual(len(ghi['hoi']), 1)
        self.assertTrue(c and c['tu_chay'])
        # B24 T085, FR-022: tên tệp chương trình là chữ cấm (tests/mau-giao-dien/chu-cam.txt); lời vẫn chỉ đúng cách mở lại bằng lời thường
        self.assertIn('Bấm đúp tệp chương trình Bàn Việc', ghi['bao'][-1])
        self.assertNotIn('BanViec.exe', ghi['bao'][-1])

    def test_loi_591_chi_toi_tep_cai(self):
        c, ghi = self.cai_dat(os.path.join(self.T, 'BanViec-tay'), lam=False)
        self.assertIsNone(c)
        # sự cố 591: lời chỉ tới tệp cài người điều hành gửi. B24 T085, FR-022: tên tệp cài là chữ cấm (chu-cam.txt), nên nói bằng lời thường
        self.assertIn('bấm đúp tệp cài Bàn Việc người điều hành gửi', ghi['bao'][0])
        self.assertNotIn('Cai-Ban-Viec.exe', ghi['bao'][0])
        self.assertNotIn('syncthing', ghi['bao'][0].lower())                           # luật 24/11: Syncthing vô hình với nhân sự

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
        cu = kd.subprocess

        class _KhongChay:
            DEVNULL = PIPE = None

            @staticmethod
            def run(*a, **k):
                raise OSError('bài không hỏi Windows tiến trình thật')
        kd.subprocess = _KhongChay
        self.addCleanup(setattr, kd, 'subprocess', cu)
        self.assertEqual(kd.ban_da_cai(), [(os.path.join(self.goc_cai, 'BanViec.exe'), [])])

    def test_main_bat_syncthing_sau_kiem_dang_truc(self):
        kd = self.kd
        self.assertTrue(hasattr(kd, 'syncthing_kem'), 'khoi_dong chưa nạp syncthing_kem')
        sk, goi = kd.syncthing_kem, []
        cu = (sk.bat_neu_can, kd.tiep_quan, kd.giao_dien.dang_chay, kd.doc_cau_hinh, kd.cai_dat, list(sys.argv))

        def tra():
            sk.bat_neu_can, kd.tiep_quan, kd.giao_dien.dang_chay, kd.doc_cau_hinh, kd.cai_dat = cu[:5]
            sys.argv[:] = cu[5]
        self.addCleanup(tra)
        khong_cai_claude(self, kd)
        kd.GOC = self.T
        sys.argv[:] = ['BanViec.exe', '--nen']
        sk.bat_neu_can = lambda *a, **k: goi.append('bat') or 'chua-cai'
        kd.tiep_quan = lambda nen=False: False
        kd.giao_dien.dang_chay = lambda cong: True
        with contextlib.redirect_stdout(io.StringIO()):                                # main đổi bảng mã luồng ra: không để lan sang bài khác
            self.assertEqual((kd.main(), goi), (0, []))                                # đang trực rồi: không bật gì
        kd.giao_dien.dang_chay = lambda cong: False
        kd.doc_cau_hinh = lambda: (goi.append('doc'), None)[1]
        kd.cai_dat = lambda: None
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(kd.main(), 2)
        self.assertEqual(goi, ['bat', 'doc'])


# ---------------------------------------------------------------- review vòng 1 (review-b-v1.md): P1, P2, NÊN SỬA 1-3, 5, 6, 9
class SyncthingKemSuaV1(SyncthingKemHoSo):
    def cmt(self):
        sk = self.sk()
        return sk, self.nap('cai_mot_tep')

    def doi(self, mo_dun, ten, gia_tri):
        cu = getattr(mo_dun, ten)
        setattr(mo_dun, ten, gia_tri)
        self.addCleanup(setattr, mo_dun, ten, cu)
        return cu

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

    def bat_ban_viec(self, may):
        return [g for g in may.goi if g[0] == 'ngam' and os.path.basename(g[1][0]) == 'BanViec.exe']

    def test_p1_dat_r4_hong_thi_khong_con_cau_hinh_mac_dinh_va_co_loi(self):
        sk, cm = self.cmt()
        lan = self.thay_replace('config.xml', PermissionError('tệp đang bị giữ'))
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 4)                                   # không nuốt lỗi: lời thường, mã của contracts mục 6
        self.assertEqual((len(lan), len(may.loi)), (5, 1))
        self.assertEqual(self.bat_ban_viec(may), [])
        tep = os.path.join(sk.ST_HOME, 'config.xml')
        self.assertFalse(os.path.exists(tep) or _tam_sot(sk.ST_HOME))                # không để cấu hình mặc định nằm lại
        may2 = self.may(sk)
        sk.bat_neu_can(may2)                                                           # lần sau: sinh lại, đặt đủ R4 rồi mới bật
        self.assertEqual(len([g for g in may2.goi if g[0] == 'cho']), 1)
        self.assertEqual(len([g for g in may2.goi if g[0] == 'ngam']), 1)
        o = ET.parse(tep).getroot().find('options')
        self.assertEqual(([x.text for x in o.findall('listenAddress')], o.findtext('natEnabled')), ([RELAY], 'false'))

    def test_p1_bat_neu_can_kiem_cau_hinh_truoc_khi_bat(self):
        sk = self.sk()
        _viet(sk.ST_EXE, b'syncthing-gia')
        tep = os.path.join(sk.ST_HOME, 'config.xml')
        sai = [CAU_HINH_GIA, '<configuration', CAU_HINH_DUNG.replace('127.0.0.1:8384', '0.0.0.0:8384'),
               CAU_HINH_DUNG.replace('<localAnnounceEnabled>false', '<localAnnounceEnabled>true'),
               CAU_HINH_DUNG.replace('<natEnabled>false', '<natEnabled>true'),
               CAU_HINH_DUNG.replace('<listenAddress>' + RELAY, '<listenAddress>default'),
               CAU_HINH_DUNG.replace('</listenAddress>', '</listenAddress><listenAddress>tcp://0.0.0.0:22000</listenAddress>'),
               CAU_HINH_DUNG.replace('<autoUpgradeIntervalH>0', '<autoUpgradeIntervalH>12')]
        for i, chu in enumerate(sai):
            _viet(tep, chu)
            may = self.may(sk)
            sk.bat_neu_can(may)
            self.assertEqual(may.goi, [], i)                                            # thiếu một điều R4 là không bật, không sửa
            self.assertEqual(_doc(tep), chu.encode('utf-8'), i)
        _viet(tep, CAU_HINH_DUNG)
        may = self.may(sk)
        sk.bat_neu_can(may)
        self.assertEqual(len(may.goi), 1)

    def ghi_lenh(self):
        """subprocess giả của khoi_dong: ghi argv, trả rỗng. Thư mục hệ thống giả để bài chạy được trên mọi nền."""
        import types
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

    @unittest.skipUnless(os.name == 'nt', '_st_dang_chay chỉ hỏi Windows')
    def test_p2_st_dang_chay_goi_powershell_bang_duong_day_du(self):
        goi, ps = self.ghi_lenh()
        self.kd._st_dang_chay()
        self.assertEqual([g[0] for g in goi], [ps])

    def test_p2_tiep_quan_goi_taskkill_bang_duong_day_du(self):
        import types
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
        import hashlib
        import types
        kd = self.kd
        kd.GOC = self.T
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
        for ten in ('khoi_dong.py', 'syncthing_kem.py', 'cai_mot_tep.py'):
            with open(os.path.join(GOC, 'tram', ten), encoding='utf-8') as f:
                cay = ast.parse(f.read())
            tran = [n.lineno for n in ast.walk(cay) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and n.func.attr in ('run', 'Popen', 'call', 'check_call', 'check_output', 'system') and n.args
                    and isinstance(n.args[0], ast.List) and n.args[0].elts and isinstance(n.args[0].elts[0], ast.Constant)]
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
        import types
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
        self.assertFalse([c for c in loi if 'syncthing' in c.lower()])

    def test_v3_ca_bien_tu_xoa_thu_muc_dong_bo_thi_bam_lai_la_cai_lai(self):
        sk, cm = self.cmt()
        exe = os.path.join(sk.GOC_CAI, 'BanViec.exe')                                    # máy cài bằng tệp cài, Bàn Việc đang chạy
        _viet(exe, b'ban dang chay')
        _viet(os.path.join(sk.GOC_CAI, 'tram.json'), '{"thu_muc": "x"}')
        truoc = _doc(os.path.join(sk.GOC_CAI, 'tram.json'))
        may = self.may(sk)
        may.da_cai = [(exe, [12])]
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertTrue(os.path.isfile(sk.ST_EXE))                                       # spec Edge Cases: cài lại từ chính tệp cài
        self.assertEqual(_doc(sk.ST_EXE), b'syncthing-gia')
        self.assertTrue(sk.cau_hinh_dung(os.path.join(sk.ST_HOME, 'config.xml')))
        self.assertEqual(_doc(os.path.join(sk.GOC_CAI, 'tram.json')), truoc)
        self.assertEqual([(g[1], g[2]) for g in self.bat_ban_viec(may)], [([os.path.join(sk.CAI_TAM, 'BanViec.exe')], sk.CAI_TAM)])
        self.assertEqual(may.tat, [])
        may = self.may(sk)                                                               # N5 vẫn giữ: có Syncthing khác thì không cài
        may.da_cai, may.dang = [(exe, [12])], [(5, os.path.join(self.T, 'Khac', 'syncthing.exe'))]
        shutil.rmtree(sk.ST_DIR)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertFalse(os.path.exists(sk.ST_DIR))

    def test_v3_nen1_cau_hinh_sai_nam_lai_thi_bam_lai_dat_lai_r4_khong_im_lang(self):
        sk, cm = self.cmt()
        tep = os.path.join(sk.ST_HOME, 'config.xml')
        _viet(tep, CAU_HINH_GIA)                                                         # lần trước đặt R4 hỏng, xoá cũng hỏng
        self.thay_replace('config.xml', PermissionError('tệp đang bị giữ'))
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 4)                                     # không trả 0 im lặng
        self.assertEqual(len(may.loi), 1)
        self.assertEqual(_doc(tep), CAU_HINH_GIA.encode('utf-8'))                        # tệp có sẵn không bị xoá
        may2 = self.may(sk)
        sk.bat_neu_can(may2)
        self.assertEqual(may2.goi, [])                                                   # chiều đóng: vẫn không bật
        may = self.may(sk)                                                               # bấm lại khi không còn gì giữ tệp
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual([g for g in may.goi if g[0] == 'cho'], [])                      # không sinh lại: giữ khoá, thiết bị, thư mục
        self.assertTrue(sk.cau_hinh_dung(tep))
        self.assertEqual(ET.parse(tep).getroot().find('gui').findtext('apikey'), 'khoa-gia')

    def test_nen6_nhat_ky_tren_giao_dien_khong_ten_syncthing(self):
        import contextlib
        kd = self.kd
        sk = kd.syncthing_kem
        khong_cai_claude(self, kd)
        kd.GOC = self.T
        self.doi(sys, 'argv', ['BanViec.exe', '--nen'])
        self.doi(kd, 'tiep_quan', lambda nen=False: False)
        self.doi(kd.giao_dien, 'dang_chay', lambda cong: False)
        self.doi(kd, 'doc_cau_hinh', lambda: None)
        self.doi(kd, 'cai_dat', lambda: None)
        for kq in ('da-bat', 'cau-hinh-sai'):
            self.doi(sk, 'bat_neu_can', lambda *a, **k: kq)
            ra = io.StringIO()
            with contextlib.redirect_stdout(ra):
                self.assertEqual(kd.main(), 2)
            self.assertNotIn('syncthing', ra.getvalue().lower())
            self.assertNotIn(kq, ra.getvalue())
            with open(os.path.join(self.T, 'tram.log'), encoding='utf-8') as f:
                self.assertIn(kq, f.read())                                             # mã máy chỉ vào tram.log
        self.assertIn('đồng bộ', ra.getvalue())                                         # hỏng thì người dùng thấy lời thường

    def test_nen9_chi_mo_rong_bien_khi_ghi_localappdata(self):
        kd = self.kd
        self.ghi_lenh()
        os.environ['X'] = 'khac'
        d = os.path.join(self.T, 'a$X')
        _viet(os.path.join(d, 'BanViec.exe'), b'x')
        _viet(os.path.join(d, 'tram.json'), '{}')
        _viet(kd.KHOI_DONG, '@echo off\r\ncd /d "%s"\r\nstart "BanViec" "%s" --nen\r\n' % (d, os.path.join(d, 'BanViec.exe')))
        self.assertEqual(kd.ban_da_cai(), [(os.path.join(d, 'BanViec.exe'), [])])     # máy cài kiểu cũ: đường có $ đọc nguyên

    # ------------------------------------------------------------ giao lại lần 1 (review-b-v3.md): P1, NÊN 1
    def test_gl1_p1_bat_ban_viec_khong_truyen_luong_bat_syncthing_ba_devnull(self):
        """Đi qua May.chay_ngam thật, chỉ thay subprocess. BanViec.exe bật như tiep_quan (khoi_dong.py:724): không luồng vào ra nào, để bản
        --windowed tự ghi nhật ký vào tram.log; Syncthing thì đủ ba DEVNULL (contracts mục 5)."""
        sk, cm = self.cmt()
        ghi = []
        self.doi(sk, 'subprocess', types.SimpleNamespace(DEVNULL=subprocess.DEVNULL, Popen=lambda argv, **k: ghi.append((list(argv), k))))
        may = self.may(sk)
        may.chay_ngam = sk.May.chay_ngam.__get__(may)                                  # bỏ bản ghi của máy giả, dùng hàm thật
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(sk.bat_neu_can(may), 'da-bat')
        self.assertEqual([g[0] for g in ghi], [[os.path.join(sk.GOC_CAI, 'BanViec.exe')], [sk.ST_EXE, 'serve', '--home=' + sk.ST_HOME,
                                                                                         '--no-browser', '--no-console', '--no-upgrade']])
        ban, st = ghi[0][1], ghi[1][1]
        self.assertEqual(sorted(k for k in ban if k in ('stdin', 'stdout', 'stderr')), [])
        self.assertEqual((ban['cwd'], ban['creationflags'], ban['close_fds'], ban['env'].get('PYINSTALLER_RESET_ENVIRONMENT')), (sk.GOC_CAI, AN | TACH, True, '1'))
        self.assertEqual({k: st.get(k) for k in ('stdin', 'stdout', 'stderr')}, dict.fromkeys(('stdin', 'stdout', 'stderr'), subprocess.DEVNULL))
        self.assertEqual((st['cwd'], st['creationflags'], st['close_fds'], st['env'].get('STNOUPGRADE')), (sk.ST_DIR, AN | NHOM, True, '1'))

    def test_gl1_nen1_cho_syncthing_toi_da_60_giay_theo_dong_ho(self):
        """Syncthing không lên: chờ theo đồng hồ, tính cả thời gian các lần ping, không quá 60 giây (data-model mục 3 điều 5)."""
        sk = self.sk()
        _viet(sk.ST_EXE, b'syncthing-gia')
        _viet(os.path.join(sk.ST_HOME, 'config.xml'), CAU_HINH_DUNG)
        may, gio, lan = self.may(sk), [1000.0], []

        def ping(het_gio=None):                     # đo trên Windows: nối tới cổng đóng ở 127.0.0.1 mất 2,08 giây mới báo hỏng
            lan.append((gio[0], het_gio))
            gio[0] += 2.08 if het_gio is None else min(2.08, het_gio)
            return False
        may.dong_ho = lambda: gio[0]
        may.ping = ping
        may.ngu = lambda giay: gio.__setitem__(0, gio[0] + giay)
        self.assertEqual(sk.bat_neu_can(may), 'chua-tra-loi')
        self.assertLessEqual(gio[0] - 1000.0, 60)
        self.assertGreaterEqual(gio[0] - 1000.0, 57)                                    # không bỏ cuộc sớm
        self.assertGreater(len(lan), 1)
        self.assertEqual([(t, h) for t, h in lan if h is None or h > 1060.0 - t + 1e-9], [])   # mỗi lần ping không chờ quá phần còn lại

    def test_gl1_nen1_ping_that_khong_cho_qua_han(self):
        """May.ping thật: cổng giao diện của bản đi kèm chưa mở thì thôi trong hạn được cho; mở và trả lời thì đúng."""
        sk = self.sk()
        tep = os.path.join(sk.ST_HOME, 'config.xml')
        _cau_hinh(tep, _cong_dong())
        may = sk.May()
        dau = time.monotonic()
        try:
            kq = may.ping(0.3)
        except TypeError:
            self.fail('ping chưa nhận hạn chờ')
        self.assertEqual((kq, time.monotonic() - dau < 1.5), (False, True))
        s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _MaySyncthingGia)
        s.ma, s.hit = 200, []
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (s.shutdown(), s.server_close()))
        _cau_hinh(tep, s.server_address[1])
        self.assertTrue(may.ping(0.3))
        self.assertEqual(s.hit, ['/rest/system/ping'])


# ---------------------------------------------------------------- B28 (specs/029): bấm đúp là lên
class BamDupLaLen(SyncthingKemSuaV1):
    """Khoá một tiến trình ở tệp cài và Bàn Việc; cửa sổ chờ đóng trước mọi hộp báo (FR-001..FR-005)."""

    def bat_ban_viec(self, may):
        return [g for g in may.goi if g[0] == 'ngam' and os.path.basename(g[1][0]) == 'BanViec.exe']

    def test_tep_cai_khoa_ban_dua_cua_so_ben_kia_len_khong_ghi_gi(self):
        sk, cm = self.cmt()
        may = self.may(sk)
        may.khoa, may.ben_kia = False, True                                              # tệp cài khác đang cài
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertFalse(os.path.exists(sk.GOC_CAI))                                     # không chép, không sinh cấu hình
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
        cho_that, ngam_that = may.chay_cho, may.chay_ngam

        def cho(argv, env, het_gio):
            luc['sinh'] = bool(mot_tien_trinh._GIU)
            return cho_that(argv, env, het_gio)

        def ngam(argv, cwd, env, co, im=False):
            if os.path.basename(argv[0]) == 'BanViec.exe':
                luc['mo'] = (bool(mot_tien_trinh._GIU), may.su[-1:])
            return ngam_that(argv, cwd, env, co, im)
        may.chay_cho, may.chay_ngam = cho, ngam
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(luc, {'sinh': True, 'mo': (False, ['dong-cho'])})                # Bàn Việc vừa mở lấy được khoá ngay
        self.assertEqual(mot_tien_trinh._GIU, {})

    def test_hop_bao_hien_sau_khi_cua_so_cho_dong(self):
        sk, cm = self.cmt()
        _viet(sk.GOC_CAI, b'mot tep chan cho thu muc')                                  # không ghi được: LOI_GHI
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 4)
        self.assertEqual([x for x in may.su if x != ('lay-khoa', 'cai.khoa')], ['mo-cho', 'dong-cho'])
        self.assertEqual(len(may.loi), 1)

    def test_ban_viec_khoa_ban_mo_cua_so_ben_kia_khong_bat_gi(self):
        import contextlib
        kd, goi = self.kd, []
        sk = kd.syncthing_kem
        may = self.may(sk)
        may.khoa, may.ban = False, (8766, 68)
        self.doi(kd, 'GOC', self.T)                                                      # mã cũ đi tiếp thì tram.log vào chỗ tạm, không vào tram/
        self.doi(sk, 'May', lambda: may)
        self.doi(sys, 'argv', ['BanViec.exe'])
        self.doi(kd, 'tiep_quan', lambda nen=False: goi.append('tiep') or False)
        self.doi(kd.giao_dien, 'dang_chay', lambda cong: False)                        # bên giữ chưa mở cổng lúc hỏi lần đầu
        self.doi(sk, 'bat_neu_can', lambda *a, **k: goi.append('bat') or 'da-bat')
        self.doi(kd, 'doc_cau_hinh', lambda: goi.append('doc'))
        self.doi(kd, 'cai_dat', lambda: None)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(kd.main(), 0)
        self.assertEqual(goi, [])                                                        # không thay bản, không bật đồng bộ, không cài
        self.assertIn(('mo-cua-so', 8766), may.su)


class DongBoChuaLen(SyncthingKemSuaV1):
    """B28 FR-006, FR-007: máy cài bằng tệp cài không bao giờ hỏi chọn thư mục; cấu hình đồng bộ cũ không chạy thì nói rõ."""

    def cai_dat(self, goc, lam_ds, cho_ds, cau_hinh=None, xin=None):
        kd, ghi = self.kd, {'chon': [], 'cho': [], 'bao': []}
        tm = os.path.join(self.T, 'lam')
        os.makedirs(tm, exist_ok=True)
        lam_ds = [[tm] if x else [] for x in lam_ds]
        self.doi(kd, 'GOC', goc)
        self.doi(kd, 'CAU_HINH', cau_hinh or os.path.join(self.T, 'tram.json'))
        self.doi(kd, 'thu_muc_syncthing', lambda: ((lam_ds.pop(0) if len(lam_ds) > 1 else lam_ds[0]), ''))
        self.doi(kd, 'xin_noi', lambda: xin)                                             # None: đồng bộ chưa trả lời; []: Thôi, để sau
        self.doi(kd, 'chon_thu_muc', lambda t: ghi['chon'].append(t) or '')
        cu = getattr(kd, 'cho_dong_bo', None)                                            # mã cũ chưa có: bài vẫn chạy để thấy hộp chọn thư mục
        kd.cho_dong_bo = lambda: ghi['cho'].append(1) or cho_ds.pop(0)
        self.addCleanup(lambda: setattr(kd, 'cho_dong_bo', cu) if cu else delattr(kd, 'cho_dong_bo'))
        self.doi(kd, 'bao', lambda chu: ghi['bao'].append(chu))
        self.doi(kd, 'hoi_co', lambda chu: True)
        self.doi(kd, 'cai_tu_chay', lambda: True)
        that = os.path.isdir
        os.path.isdir = lambda p: False if str(p).lower() == r'c:\kho\_dau-nao' else that(p)
        try:
            return kd.cai_dat(), ghi, tm
        finally:
            os.path.isdir = that

    def test_goc_co_dinh_dong_bo_chua_len_khong_hop_chon_thu_muc(self):
        c, ghi, _tm = self.cai_dat(self.goc_cai, [False], [False])
        self.assertIsNone(c)
        self.assertEqual((ghi['chon'], ghi['cho']), ([], [1]))

    def test_goc_co_dinh_dong_bo_len_thi_cai_tiep(self):
        c, ghi, tm = self.cai_dat(self.goc_cai, [False, True], [True])
        self.assertEqual((c or {}).get('thu_muc'), tm)
        self.assertEqual((ghi['chon'], ghi['cho']), ([], [1]))

    def test_chep_tay_giu_cach_cu(self):
        c, ghi, _tm = self.cai_dat(os.path.join(self.T, 'BanViec-tay'), [False], [False])
        self.assertIsNone(c)
        self.assertEqual((len(ghi['chon']), ghi['cho']), (1, []))

    def test_cau_hinh_dong_bo_cu_khong_chay_thi_noi_ro(self):
        sk = self.sk()
        _viet(sk.ST_EXE, b'syncthing-gia')
        _viet(os.path.join(self.local, 'Syncthing', 'config.xml'), CAU_HINH_GIA)
        may = self.may(sk)
        self.assertEqual(sk.bat_neu_can(may), 'co-ban-khac-khong-chay')
        may.dang = [(77, os.path.join(self.T, 'Programs', 'Syncthing', 'syncthing.exe'))]
        self.assertEqual(sk.bat_neu_can(may), 'co-ban-khac')
        self.assertEqual(may.goi, [])


class DaCaiXongLaThat(DongBoChuaLen):
    """B28 FR-008..FR-010: "Đã cài xong" chỉ khi đọc lại được tram.json; bản cài dở có đường làm tiếp; chờ duyệt lâu đổi lời."""

    def test_da_cai_xong_khi_doc_lai_duoc(self):
        c, ghi, tm = self.cai_dat(self.goc_cai, [True], [])
        self.assertEqual(c['thu_muc'], tm)
        self.assertIn('Đã cài xong', ghi['bao'][-1])

    def test_ghi_tram_json_hong_thi_khong_bao_da_cai_xong(self):
        c, ghi, tm = self.cai_dat(self.goc_cai, [True], [], cau_hinh=os.path.join(self.T, 'khong-co', 'tram.json'))
        self.assertEqual((c or {}).get('thu_muc'), tm)                                   # lần này vẫn chạy
        self.assertFalse([b for b in ghi['bao'] if 'Đã cài xong' in b])
        self.assertIn('chưa lưu được', ghi['bao'][-1])

    def test_thoi_de_sau_thi_noi_cach_mo_lai(self):
        c, ghi, _tm = self.cai_dat(self.goc_cai, [False], [], xin=[])
        self.assertIsNone(c)
        self.assertIn('lối tắt Bàn Việc', ghi['bao'][-1])

    def test_cho_duyet_qua_10_phut_doi_loi(self):
        kd = self.kd
        self.assertTrue(hasattr(kd, 'loi_cho_duyet'), 'chưa có loi_cho_duyet')
        truoc, sau = kd.loi_cho_duyet('ABCDEFG', 599), kd.loi_cho_duyet('ABCDEFG', 601)
        self.assertIn('ABCDEFG', truoc)
        self.assertNotIn('chưa duyệt', truoc)
        self.assertIn('chưa duyệt', sau)
        self.assertIn('cứ để máy bật', sau.lower())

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

    def bat_ban_viec(self, may):
        return [g for g in may.goi if g[0] == 'ngam' and os.path.basename(g[1][0]) == 'BanViec.exe']
