# -*- coding: utf-8 -*-
"""Tệp cài một tệp cho máy mới (specs/020-b12-mot-tep-cai, nhóm A): mã ghim Syncthing, lay_syncthing, goi_tai_ve dựng
app\\Cai-Ban-Viec.exe, lời theo trạng thái khi dựng hỏng, chế độ --tu-dong --chi-tep-cai, tram/dong_goi.py --tep-cai.

Rào (AN-8, research R17): không bài nào tải mạng thật, chạy PyInstaller hay phát hành thật. Mỗi bài đặt TRAM_CHUNG, LOCALAPPDATA,
APPDATA, USERPROFILE vào thư mục tạm ở setUp; sau bài thư mục TRAM_CHUNG đó vẫn không có. REPO của phat-hanh.py là thư mục tạm.
Bộ tải, bước dựng (subprocess) và bộ đọc lại tệp cài luôn là bản giả, nên bài chạy được trên CI không có PyInstaller."""
from khung import *  # noqa: F401,F403
import contextlib
import re
import runpy
import subprocess
import types
from unittest import mock

import lo_drive


def tam_cua(dich):
    """Tệp tạm của ghi an toàn cho đích (B22): <tên đích>.<pid>.<n>.dang-ghi.tmp, cạnh đích hay trong .dang-ghi khi đã đặt chỗ."""
    from thienkhu import ghi_an_toan as gat
    ten, ra = os.path.basename(dich), []
    for d in {os.path.dirname(dich), gat._CHO['thu_muc'] or os.path.dirname(dich)}:
        if os.path.isdir(d):
            ra += [os.path.join(d, t) for t in os.listdir(d) if t.startswith(ten + '.') and gat.MAU_TAM.match(t)]
    return ra

# contracts/hang-so.md mục 1: bài giữ chuỗi của hợp đồng, không lấy từ mã đang kiểm
ST_BAN = '2.1.7'
ST_ZIP = 'syncthing-windows-amd64-v2.1.7.zip'
ST_URL = 'https://github.com/syncthing/syncthing/releases/download/v2.1.7/syncthing-windows-amd64-v2.1.7.zip'
ST_SHA_ZIP = '3ce7da770f546a8d02b65b2e7ee31f2a3b8b7c3f990ede045590cca4172ecfe1'
ST_MUC_EXE = 'syncthing-windows-amd64-v2.1.7/syncthing.exe'
ST_SHA_EXE = 'cd9aea20afda2b9bdba5aff2e6ac964ed5c2e741ed4ceb48ad9e1be096ca7891'
ST_MUC_GIAY_PHEP = 'syncthing-windows-amd64-v2.1.7/LICENSE.txt'
ST_NGUON = 'https://github.com/syncthing/syncthing/releases/tag/v2.1.7'
TEN_TEP_CAI = 'Cai-Ban-Viec.exe'
HANG = {'BanViec.exe', 'syncthing.exe', 'may-chu.txt', 'LICENSE-syncthing.txt', 'NGUON-syncthing.txt', 'ghim.json'}   # mục 3
LOI = {'co': 'tệp cài cũ còn nguyên và còn dùng được: máy mới cài bằng nó rồi tự lên bản mới.',                       # mục 9
       'chi-zip': 'chưa có tệp cài nào; máy mới tạm cài bằng gói zip cũ (cách cũ: cài Syncthing tay, giải nén) rồi tự lên bản mới.',
       'khong': 'chưa có tệp cài nào và không còn gói cũ: chưa cài được máy mới.'}
LAI = 'Máy chủ tự làm lại tệp cài ở các lượt tự phát hành sau (tối đa 3 lượt cho mỗi commit; có commit mới thì máy chủ thử lại).'
ZIP_CU = 'BanViec-Thu.zip'                                      # gói zip cũ: mã dò bằng mẫu app\BanViec-*.zip
MAY_CHU = 'AAAAAAA-BBBBBBB-CCCCCCC-DDDDDDD-EEEEEEE-FFFFFFF-GGGGGGG-HHHHHHH'
EXE_ST = b'MZ syncthing gia, khong chay'
GIAY_PHEP = b'Mozilla Public License Version 2.0 (gia)\n'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def doc(p):
    with open(p, 'rb') as f:
        return f.read()


def zip_gia(exe=EXE_ST, giay_phep=GIAY_PHEP, thieu=()):
    """Zip Syncthing giả: hai mục cần lấy, thêm mục thừa và một mục tên thoát ra ngoài (không được bung)."""
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as zf:
        for ten, nd in ((ST_MUC_EXE, exe), (ST_MUC_GIAY_PHEP, giay_phep), ('syncthing-windows-amd64-v2.1.7/README.txt', b'readme'),
                        ('../thoat-ra-ngoai.txt', b'x')):
            if ten not in thieu:
                zf.writestr(ten, nd)
    return b.getvalue()


def nap_ph():
    spec = importlib.util.spec_from_file_location('phat_hanh_tep_cai_thu', os.path.join(GOC, 'cong-cu', 'phat-hanh.py'))
    ph = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ph)
    return ph


class _TepCaiRao(unittest.TestCase):
    """Rào chung: biến môi trường trỏ vào thư mục tạm, REPO tạm, bộ tải mạng thật bị chặn."""

    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.tram_chung = os.path.join(self.goc, 'khong-co')
        moi = {'TRAM_CHUNG': self.tram_chung, 'LOCALAPPDATA': os.path.join(self.goc, 'la'), 'APPDATA': os.path.join(self.goc, 'ad'),
               'USERPROFILE': os.path.join(self.goc, 'nha')}
        p = mock.patch.dict(os.environ, moi)
        p.start()
        self.addCleanup(p.stop)
        self.assertTrue(os.environ.get('TRAM_CHUNG', '').startswith(self.goc))           # thiếu rào thì bài hỏng ngay
        self.addCleanup(lambda: self.assertFalse(os.path.exists(self.tram_chung), 'thư mục TRAM_CHUNG tạm bị tạo'))

        def cam(*a, **k):
            raise AssertionError('bài không được tải mạng thật')
        p = mock.patch.object(lo_drive, 'tai_https', cam)
        p.start()
        self.addCleanup(p.stop)
        ph = self.ph = nap_ph()
        ph.REPO = self.repo = os.path.join(self.goc, 'repo')
        self.app = os.path.join(self.repo, 'app')
        os.makedirs(self.app)
        viet(os.path.join(self.app, 'may-chu.txt'), MAY_CHU)
        # mã ghim của bản giả: bài lấy và dựng đi qua đúng đường so mã, với tệp nhỏ trong thư mục tạm
        self.zip = zip_gia()
        ph.ST_SHA_ZIP, ph.ST_SHA_EXE = sha(self.zip), sha(EXE_ST)
        self.tai_goi = []
        self.dung_goi = []
        self.hang_luc_dung = {}
        that_run = subprocess.run

        def run(cmd, **k):
            if not (len(cmd) > 1 and str(cmd[1]).endswith('dong_goi.py')):
                return that_run(cmd, **k)
            self.dung_goi.append((list(cmd), dict(k.get('env') or {})))
            i = cmd.index('--tep-cai') if '--tep-cai' in cmd else None
            if i is not None:
                h = cmd[i + 1]
                self.hang_luc_dung.clear()
                self.hang_luc_dung.update({n: doc(os.path.join(h, n)) for n in os.listdir(h)})
                ra = os.path.join(self.app, 'build', TEN_TEP_CAI)
                os.makedirs(os.path.dirname(ra), exist_ok=True)
                with open(ra, 'wb') as f:
                    f.write(b'tep cai gia|' + b'|'.join(self.hang_luc_dung[n] for n in sorted(self.hang_luc_dung)))
            return subprocess.CompletedProcess(cmd, 0, b'', b'')
        ph.subprocess = types.SimpleNamespace(run=run, PIPE=subprocess.PIPE, STDOUT=subprocess.STDOUT, call=subprocess.call)
        ph.doc_tep_cai = self.doc_lai                                                     # bộ đọc lại mặc định của mã cũng là bản giả
        self.exe = os.path.join(self.goc, 'BanViec.exe')
        with open(self.exe, 'wb') as f:
            f.write(b'MZ ban viec ban moi da thu')

    def tai(self, url, dich, *a):
        self.tai_goi.append((url, dich) + a)
        with open(dich, 'wb') as f:
            f.write(self.zip)

    def doc_lai(self, p, ten):
        return self.hang_luc_dung[ten]

    def tep_cai(self):
        return os.path.join(self.app, TEN_TEP_CAI)

    def so(self):
        return os.path.join(self.app, 'Cai-Ban-Viec.json')

    def st_dir(self):
        return os.path.join(self.app, 'syncthing', 'v' + ST_BAN)

    def dat_san_syncthing(self, exe=EXE_ST, giay_phep=GIAY_PHEP):
        os.makedirs(self.st_dir(), exist_ok=True)
        with open(os.path.join(self.st_dir(), 'syncthing.exe'), 'wb') as f:
            f.write(exe)
        if giay_phep is not None:
            with open(os.path.join(self.st_dir(), 'LICENSE.txt'), 'wb') as f:
                f.write(giay_phep)

    def goi(self, *a, **k):
        """Gọi goi_tai_ve, giữ lỗi lại để bài khẳng định kết quả trên đĩa (mã cũ không nhận tham số mới thì cũng ra lỗi ở đây)."""
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return self.ph.goi_tai_ve(*a, **k), None
        except (Exception, SystemExit) as e:
            return None, e


class TepCaiHangSo(_TepCaiRao):
    """contracts/hang-so.md mục 1: mã ghim và tên tệp cài là hằng trong phat-hanh.py."""

    def test_ma_ghim_dung_hop_dong(self):
        ph = nap_ph()
        for ten, gt in (('ST_BAN', ST_BAN), ('ST_ZIP', ST_ZIP), ('ST_URL', ST_URL), ('ST_SHA_ZIP', ST_SHA_ZIP), ('ST_MUC_EXE', ST_MUC_EXE),
                        ('ST_SHA_EXE', ST_SHA_EXE), ('ST_MUC_GIAY_PHEP', ST_MUC_GIAY_PHEP), ('ST_NGUON', ST_NGUON),
                        ('ST_TAI_HAN', 180), ('ST_TAI_TOI_DA', 64 * 1024 * 1024), ('TEN_TEP_CAI', TEN_TEP_CAI)):
            self.assertEqual(getattr(ph, ten, None), gt, ten)

    def test_khong_con_doc_pdf_hay_lam_zip(self):
        with open(os.path.join(GOC, 'cong-cu', 'phat-hanh.py'), encoding='utf-8') as f:
            nd = f.read()
        self.assertFalse('.pdf' in nd.lower(), 'phat-hanh.py còn đọc PDF')                # PDF đã gỡ khỏi tram/goi (nhóm C)
        self.assertFalse('ZIP_DEFLATED' in nd, 'phat-hanh.py còn dựng gói zip')
        self.assertFalse('Bao-Long' in nd, 'phat-hanh.py viết cứng tên công ty')        # CLAUDE.md: mã không chứa tên công ty


class TepCaiLaySyncthing(_TepCaiRao):
    """lay_syncthing (research R2): dùng lại khi đủ exe đúng mã và LICENSE.txt; không thì tải zip vào .tam, so mã zip, chỉ lấy hai mục
    cố định, so mã exe; lệch hay hỏng thì xoá tạm, không để lại exe lệch."""

    def lay(self, tai=None):
        f = getattr(self.ph, 'lay_syncthing', None)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return (f(tai=tai or self.tai) if f else None), None
        except (Exception, SystemExit) as e:
            return None, e

    def khong_con_tam(self):
        d = os.path.join(self.app, 'syncthing')
        tam = [os.path.join(r, n) for r, _, fs in os.walk(d) for n in fs if n.endswith(('.tam', '.dang-ghi.tmp'))] if os.path.isdir(d) else []
        self.assertEqual(tam, [])

    def test_tai_dung_ma_thi_lay_dung_hai_muc(self):
        with mock.patch.object(zipfile.ZipFile, 'extractall', side_effect=AssertionError('không được bung cả zip')):
            v, loi = self.lay()
        self.assertIsNone(loi)
        self.assertEqual(v, self.st_dir())
        self.assertEqual(len(self.tai_goi), 1)
        url, dich = self.tai_goi[0][:2]
        self.assertEqual(url, ST_URL)
        self.assertEqual(os.path.dirname(dich), os.path.join(self.app, 'syncthing'))                    # tải vào tệp tạm của ghi an toàn
        self.assertTrue(os.path.basename(dich).startswith(ST_ZIP + '.') and dich.endswith('.dang-ghi.tmp'), dich)
        self.assertEqual(self.tai_goi[0][2:], (180, 64 * 1024 * 1024))                     # hạn giờ và cỡ tối đa
        self.assertEqual(sorted(os.listdir(self.st_dir())), ['LICENSE.txt', 'syncthing.exe'])
        self.assertEqual(doc(os.path.join(self.st_dir(), 'syncthing.exe')), EXE_ST)
        self.assertEqual(doc(os.path.join(self.st_dir(), 'LICENSE.txt')), GIAY_PHEP)
        self.assertFalse(os.path.exists(os.path.join(self.app, 'thoat-ra-ngoai.txt')))
        self.assertFalse(os.path.exists(os.path.join(self.goc, 'thoat-ra-ngoai.txt')))
        self.khong_con_tam()
        del self.tai_goi[:]
        v, loi = self.lay()                                                               # lượt sau: dùng lại, không tải
        self.assertEqual((v, loi, self.tai_goi), (self.st_dir(), None, []))

    def test_lech_ma_zip_thi_khong_co_exe(self):
        self.zip = zip_gia() + b'lech'
        v, loi = self.lay()
        self.assertIsInstance(loi, SystemExit)
        self.assertIn('lệch mã', str(loi))
        self.assertFalse(os.path.exists(os.path.join(self.st_dir(), 'syncthing.exe')))
        self.khong_con_tam()

    def test_lech_ma_exe_thi_khong_co_exe(self):
        self.zip = zip_gia(exe=b'MZ syncthing khac')
        self.ph.ST_SHA_ZIP = sha(self.zip)
        v, loi = self.lay()
        self.assertIsInstance(loi, SystemExit)
        self.assertIn('lệch mã', str(loi))
        self.assertFalse(os.path.exists(os.path.join(self.st_dir(), 'syncthing.exe')))
        self.khong_con_tam()

    def test_thieu_muc_thi_hong(self):
        for thieu in (ST_MUC_EXE, ST_MUC_GIAY_PHEP):
            self.zip = zip_gia(thieu=(thieu,))
            self.ph.ST_SHA_ZIP = sha(self.zip)
            v, loi = self.lay()
            self.assertIsInstance(loi, SystemExit, thieu)
            self.assertIn('Syncthing', str(loi))
            self.assertFalse(os.path.exists(os.path.join(self.st_dir(), 'syncthing.exe')), thieu)
            self.khong_con_tam()

    def test_tai_nem_loi_thi_hong_va_xoa_tam(self):
        def tai(url, dich, *a):
            self.tai_goi.append(url)
            with open(dich, 'wb') as f:
                f.write(b'dang tai do')
            raise lo_drive.LoiTai('tải quá giờ')
        v, loi = self.lay(tai)
        self.assertEqual(len(self.tai_goi), 1)
        self.assertIsInstance(loi, SystemExit)
        self.assertIn('tải quá giờ', str(loi))
        self.assertFalse(os.path.exists(os.path.join(self.st_dir(), 'syncthing.exe')))
        self.khong_con_tam()

    def test_co_san_dung_ma_thi_khong_tai_thieu_giay_phep_hay_lech_thi_tai_lai(self):
        self.dat_san_syncthing()
        v, loi = self.lay()
        self.assertEqual((v, loi, self.tai_goi), (self.st_dir(), None, []))
        os.remove(os.path.join(self.st_dir(), 'LICENSE.txt'))                             # C2: thiếu LICENSE.txt thì tải lại
        v, loi = self.lay()
        self.assertEqual((v, loi, len(self.tai_goi)), (self.st_dir(), None, 1))
        self.assertEqual(doc(os.path.join(self.st_dir(), 'LICENSE.txt')), GIAY_PHEP)
        self.dat_san_syncthing(exe=b'MZ bi sua')                                         # exe có sẵn lệch mã thì tải lại
        v, loi = self.lay()
        self.assertEqual((v, loi, len(self.tai_goi)), (self.st_dir(), None, 2))
        self.assertEqual(doc(os.path.join(self.st_dir(), 'syncthing.exe')), EXE_ST)


class TepCaiDung(_TepCaiRao):
    """goi_tai_ve mới (research R3, data-model mục 1): hàng sáu tệp, dựng bằng dong_goi.py --tep-cai có TRAM_CHUNG không có, đọc lại,
    .tam rồi os.replace, ghi sổ mục 7; không làm zip nữa."""

    def test_n1_dung_ra_tep_cai_hang_sau_ten_khong_ra_zip(self):
        kq, loi = self.goi(self.exe, tai=self.tai, doc_lai=self.doc_lai)
        self.assertIsNone(loi, 'goi_tai_ve hỏng: %r' % (loi,))
        tc = self.tep_cai()
        self.assertTrue(os.path.isfile(tc), 'không ra app\\Cai-Ban-Viec.exe')
        self.assertEqual(kq, (tc, sha(doc(tc))))
        self.assertEqual([n for n in os.listdir(self.app) if n.endswith('.zip')], [], 'vẫn làm gói zip')
        self.assertEqual(tam_cua(tc), [])
        self.assertEqual(set(self.hang_luc_dung), HANG)
        h = self.hang_luc_dung
        self.assertEqual(h['BanViec.exe'], doc(self.exe))
        self.assertEqual(h['syncthing.exe'], EXE_ST)
        self.assertEqual(h['may-chu.txt'], MAY_CHU.encode())
        self.assertEqual(h['LICENSE-syncthing.txt'], GIAY_PHEP)                          # C2: trùng byte LICENSE.txt của zip
        nguon = h['NGUON-syncthing.txt'].decode('utf-8')
        self.assertIn('MPL-2.0', nguon)
        self.assertIn(ST_NGUON, nguon)
        self.assertIn(ST_BAN, nguon)
        self.assertEqual(json.loads(h['ghim.json'].decode('utf-8')), {'v': 1, 'syncthing_ban': ST_BAN, 'syncthing_sha256': sha(EXE_ST),
                                                                       'ban_viec_sha256': sha(doc(self.exe)), 'phien_ban': tram.PHIEN_BAN})
        cmd, env = self.dung_goi[-1]
        self.assertEqual(os.path.normcase(cmd[1]), os.path.normcase(os.path.join(self.repo, 'tram', 'dong_goi.py')))
        self.assertEqual(cmd[2], '--tep-cai')
        self.assertEqual(env.get('TRAM_CHUNG'), os.path.join(self.repo, 'app', 'build', 'khong-dat'))   # U2: như dung()
        with open(self.so(), encoding='utf-8') as f:
            so = json.load(f)
        self.assertEqual(set(so), {'v', 'ban_viec_sha256', 'phien_ban', 'sha256', 'co', 'luc'})
        self.assertEqual((so['v'], so['ban_viec_sha256'], so['phien_ban'], so['sha256'], so['co']),
                         (1, sha(doc(self.exe)), tram.PHIEN_BAN, sha(doc(tc)), os.path.getsize(tc)))
        self.assertEqual(tam_cua(self.so()), [])

    def test_n2_lech_ma_zip_hay_exe_thi_khong_co_tep_cai_moi(self):
        cu = os.path.join(self.app, TEN_TEP_CAI)
        with open(cu, 'wb') as f:
            f.write(b'tep cai cu')
        for zp, sha_zip in ((zip_gia() + b'x', sha(zip_gia())), (zip_gia(exe=b'MZ khac'), None)):
            self.zip = zp
            self.ph.ST_SHA_ZIP = sha_zip or sha(zp)
            kq, loi = self.goi(self.exe, tai=self.tai, doc_lai=self.doc_lai)
            self.assertIsInstance(loi, SystemExit, 'phải dừng có lời')
            self.assertIn('lệch mã', str(loi))
            self.assertEqual(doc(cu), b'tep cai cu')                                     # tệp cài cũ nguyên byte
            self.assertFalse(os.path.exists(self.so()))
            self.assertEqual(self.dung_goi, [])                                          # không dựng
            self.assertEqual([n for n in os.listdir(self.app) if n.endswith('.zip')], [])

    def test_doc_lai_lech_hay_khong_doc_duoc_thi_chieu_dong(self):
        self.dat_san_syncthing()
        with open(self.tep_cai(), 'wb') as f:
            f.write(b'tep cai cu')

        def lech(p, ten):
            return b'khac' if ten == 'BanViec.exe' else self.hang_luc_dung[ten]

        def khong_co(p, ten):
            raise ImportError('PyInstaller')
        for d in (lech, khong_co):
            kq, loi = self.goi(self.exe, tai=self.tai, doc_lai=d)
            self.assertIsInstance(loi, SystemExit, d.__name__)
            self.assertEqual(doc(self.tep_cai()), b'tep cai cu', d.__name__)
            self.assertEqual(tam_cua(self.tep_cai()), [])
            self.assertFalse(os.path.exists(self.so()))
        self.assertEqual(len(self.dung_goi), 2)

    def test_thay_tep_cai_hong_thi_khong_sot_tam(self):
        self.dat_san_syncthing()
        with open(self.tep_cai(), 'wb') as f:
            f.write(b'tep cai cu')
        that = os.replace

        def thay(a, b):
            if b == self.tep_cai():
                raise PermissionError('tệp cài đang mở')
            return that(a, b)
        with mock.patch.object(os, 'replace', thay):
            kq, loi = self.goi(self.exe, tai=self.tai, doc_lai=self.doc_lai)
        self.assertIsNotNone(loi)
        self.assertEqual(doc(self.tep_cai()), b'tep cai cu')
        self.assertEqual(tam_cua(self.tep_cai()), [], 'sót tệp tạm của app\\Cai-Ban-Viec.exe')
        self.assertFalse(os.path.exists(self.so()))

    def test_chep_tam_hong_giua_chung_thi_khong_sot_tam(self):
        # review-a-v2 NÊN SỬA 1 (a): chép sang app\Cai-Ban-Viec.exe.tam ghi dở rồi ổ đầy: không sót bản dở, tệp cài cũ nguyên byte
        self.dat_san_syncthing()
        with open(self.tep_cai(), 'wb') as f:
            f.write(b'tep cai cu')
        that = shutil.copyfile

        def chep(a, b, *x, **k):
            if os.path.basename(b).startswith(os.path.basename(self.tep_cai()) + '.') and b.endswith('.dang-ghi.tmp'):
                with open(b, 'wb') as f:
                    f.write(b'do')
                raise OSError(28, 'No space left on device')
            return that(a, b, *x, **k)
        with mock.patch.object(self.ph.shutil, 'copyfile', chep):
            kq, loi = self.goi(self.exe, tai=self.tai, doc_lai=self.doc_lai)
        self.assertIsNotNone(loi)
        self.assertEqual(doc(self.tep_cai()), b'tep cai cu')
        self.assertEqual(tam_cua(self.tep_cai()), [], 'sót tệp tạm của app\\Cai-Ban-Viec.exe')
        self.assertFalse(os.path.exists(self.so()))

    def test_ghi_so_hong_giua_chung_thi_khong_sot_tam(self):
        # review-a-v2 NÊN SỬA 1 (b): tệp cài đã thay mà ghi sổ ổ đầy: không sót app\Cai-Ban-Viec.json.tam
        self.dat_san_syncthing()

        from thienkhu import ghi_an_toan as gat           # sổ ghi qua ghi an toàn (B22): ổ đầy giữa lúc ghi tệp tạm của sổ
        that = open

        class Do:
            def __init__(s, f):
                s.f = f

            def write(s, x):
                s.f.write(x[:9])
                raise OSError(28, 'No space left on device')

            def __enter__(s):
                return s

            def __exit__(s, *a):
                s.f.close()

        def mo(p, mode='r', *a, **k):
            f = that(p, mode, *a, **k)
            return Do(f) if ('w' in mode or 'x' in mode) and os.path.basename(p).startswith('Cai-Ban-Viec.json.') else f   # chỉ sổ (ghim.json vẫn ghi được); tạm mở 'x'
        with mock.patch.object(gat, 'open', mo, create=True):
            kq, loi = self.goi(self.exe, tai=self.tai, doc_lai=self.doc_lai)
        self.assertIsInstance(loi, OSError)
        self.assertTrue(os.path.isfile(self.tep_cai()))                               # tệp cài đã thay xong trước bước ghi sổ
        self.assertEqual(tam_cua(self.so()), [], 'sót tệp tạm của app\\Cai-Ban-Viec.json')
        self.assertFalse(os.path.exists(self.so()))

    def test_buoc_dung_hong_thi_khong_thay(self):
        self.dat_san_syncthing()
        self.ph.subprocess.run = lambda cmd, **k: subprocess.CompletedProcess(cmd, 1, b'PyInstaller loi\n', b'')
        kq, loi = self.goi(self.exe, tai=self.tai, doc_lai=self.doc_lai)
        self.assertIsInstance(loi, SystemExit)
        self.assertFalse(os.path.exists(self.tep_cai()))
        self.assertFalse(os.path.exists(self.so()))

    def test_lay_ma_may_chu_tu_goi_zip_cu_khi_chua_co(self):
        os.remove(os.path.join(self.app, 'may-chu.txt'))
        with zipfile.ZipFile(os.path.join(self.app, ZIP_CU), 'w') as zf:
            zf.writestr('BanViec-Thu/may-chu.txt', MAY_CHU)
        kq, loi = self.goi(self.exe, tai=self.tai, doc_lai=self.doc_lai)
        self.assertIsNone(loi, repr(loi))
        self.assertEqual(self.hang_luc_dung['may-chu.txt'], MAY_CHU.encode())
        self.assertEqual(doc(os.path.join(self.app, 'may-chu.txt')), MAY_CHU.encode())


class TepCaiTuDong(_TepCaiRao):
    """N7: main --tu-dong mà thiếu Syncthing (tải hỏng): Tram.exe và phiếu đã đặt, mã 16, lời đúng trạng thái (contracts mục 9)."""

    def setUp(self):
        super().setUp()
        ph = self.ph
        self.kho = os.path.join(self.goc, 'Kho')
        self.d = os.path.join(self.kho, 'Chung', 'Claude', 'tram')
        os.makedirs(self.d)
        with open(os.path.join(self.d, 'Tram.exe'), 'wb') as f:
            f.write(b'exe ban cu')
        viet(os.path.join(self.d, 'phien-ban.json'), json.dumps({'sha256': sha(b'exe ban cu'), 'size': 10, 'luc': 1.0, 'phien_ban': tram.PHIEN_BAN - 1}))
        ph.dung = lambda: self.exe
        ph.dat_rclone = lambda k: None
        tcn = types.ModuleType('thu_cap_nhat')
        tcn.thu = lambda exe, k: (8, 8)
        tcn._diet = lambda g: None
        cu = sys.modules.get('thu_cap_nhat')                                            # không dùng patch.dict: nó xoá mô-đun nạp trong bài
        sys.modules['thu_cap_nhat'] = tcn
        self.addCleanup(lambda: sys.modules.__setitem__('thu_cap_nhat', cu) if cu else sys.modules.pop('thu_cap_nhat', None))
        ph.time = types.SimpleNamespace(time=time.time, sleep=lambda s: None)

        def tai_hong(*a, **k):
            raise lo_drive.LoiTai('không có mạng')
        p = mock.patch.object(lo_drive, 'tai_https', tai_hong)                          # Syncthing chưa có và tải không được
        p.start()
        self.addCleanup(p.stop)

    def chay(self, *them):
        argv = sys.argv
        sys.argv = ['phat-hanh.py', '--kho', self.kho] + list(them)
        ra = io.StringIO()
        try:
            with contextlib.redirect_stdout(ra):
                ma = self.ph.main()
        except SystemExit as e:
            ma = ('SystemExit', e.code)
        except Exception as e:                                                           # lỗi lọt ra ngoài main cũng là kết quả sai
            ma = ('loi', repr(e))
        finally:
            sys.argv = argv
        self.ra = ra.getvalue()
        return ma

    def da_dat(self):
        with open(os.path.join(self.d, 'phien-ban.json'), encoding='utf-8') as f:
            p = json.load(f)
        self.assertEqual((p['phien_ban'], p['sha256']), (tram.PHIEN_BAN, sha(doc(self.exe))))
        self.assertEqual(doc(os.path.join(self.d, 'Tram.exe')), doc(self.exe))

    def test_n7_khong_co_gi(self):
        self.assertEqual(self.chay('--tu-dong'), 16)
        self.da_dat()
        self.assertIn(LOI['khong'], self.ra)
        self.assertIn(LAI, self.ra)
        self.assertNotIn('còn nguyên', self.ra)
        self.assertFalse(os.path.exists(self.tep_cai()))
        self.assertEqual([n for n in os.listdir(self.app) if n.endswith('.zip')], [])

    def test_n7_chi_con_zip(self):
        z = os.path.join(self.app, ZIP_CU)
        with zipfile.ZipFile(z, 'w') as zf:
            zf.writestr('BanViec-Thu/may-chu.txt', MAY_CHU)
        truoc = doc(z)
        self.assertEqual(self.chay('--tu-dong'), 16)
        self.da_dat()
        self.assertIn(LOI['chi-zip'], self.ra)
        self.assertIn(LAI, self.ra)
        self.assertNotIn('còn nguyên', self.ra)
        self.assertEqual(doc(z), truoc)                                                 # gói cũ không bị đụng
        self.assertFalse(os.path.exists(self.tep_cai()))

    def test_n7_co_tep_cai_cu(self):
        with open(self.tep_cai(), 'wb') as f:
            f.write(b'tep cai cu')
        self.assertEqual(self.chay('--tu-dong'), 16)
        self.da_dat()
        self.assertIn(LOI['co'], self.ra)
        self.assertIn(LAI, self.ra)
        self.assertEqual(doc(self.tep_cai()), b'tep cai cu')

    def test_duong_tay_cung_noi_dung_trang_thai(self):
        self.assertEqual(self.chay(), 1)
        self.da_dat()
        self.assertIn(LOI['khong'], self.ra)
        self.assertNotIn('còn nguyên', self.ra)


class TepCaiChiTepCai(TepCaiTuDong):
    """--tu-dong --chi-tep-cai (contracts mục 8, research R16): chỉ đọc phiếu và Tram.exe, dựng tệp cài từ chính byte Tram.exe,
    không ghi gì vào Chung."""

    def setUp(self):
        super().setUp()
        self.tram = b'MZ tram exe dang phat hanh'
        with open(os.path.join(self.d, 'Tram.exe'), 'wb') as f:
            f.write(self.tram)
        viet(os.path.join(self.d, 'phien-ban.json'), json.dumps({'sha256': sha(self.tram), 'size': len(self.tram), 'luc': 1.0,
                                                                 'phien_ban': tram.PHIEN_BAN}))
        self.dat_san_syncthing()
        self.ph.dung = lambda: self.fail('chế độ chỉ làm tệp cài không được dựng BanViec.exe')
        sys.modules['thu_cap_nhat'].thu = lambda exe, k: self.fail('chế độ chỉ làm tệp cài không thử cập nhật')

    def chup(self):
        return sorted((os.path.relpath(os.path.join(r, n), self.kho), doc(os.path.join(r, n))) for r, _, fs in os.walk(self.kho) for n in fs)

    def test_dat_thi_dung_tu_byte_tram_exe_khong_doi_chung(self):
        truoc = self.chup()
        ma = self.chay('--tu-dong', '--chi-tep-cai')
        self.assertEqual(ma, 0, self.ra)
        self.assertEqual(self.chup(), truoc)                                             # phiếu và Tram.exe nguyên byte, không thêm gì
        self.assertEqual(self.hang_luc_dung.get('BanViec.exe'), self.tram)
        with open(self.so(), encoding='utf-8') as f:
            so = json.load(f)
        self.assertEqual((so['ban_viec_sha256'], so['phien_ban'], so['sha256'], so['co']),
                         (sha(self.tram), tram.PHIEN_BAN, sha(doc(self.tep_cai())), os.path.getsize(self.tep_cai())))
        self.assertFalse(os.path.exists(os.path.join(self.app, 'build', 'Tram-chi-tep-cai.exe')))   # bản chép riêng đã xoá

    def test_tram_lech_phieu_hay_khac_ban_thi_10_khong_ghi_gi(self):
        that = os.path.join(self.d, 'phien-ban.json')
        for p in ({'sha256': sha(b'khac'), 'size': 3, 'phien_ban': tram.PHIEN_BAN},
                  {'sha256': sha(self.tram), 'size': len(self.tram), 'phien_ban': tram.PHIEN_BAN - 1}, None, 'hong{', 'vang-tram'):
            if p == 'vang-tram':                                                         # phiếu đúng mà Tram.exe vắng
                viet(that, json.dumps({'sha256': sha(self.tram), 'size': len(self.tram), 'phien_ban': tram.PHIEN_BAN}))
                os.remove(os.path.join(self.d, 'Tram.exe'))
            elif p is None:
                os.remove(that)
            else:
                viet(that, p if isinstance(p, str) else json.dumps(p))
            truoc = self.chup()
            self.assertEqual(self.chay('--tu-dong', '--chi-tep-cai'), 10, p)
            self.assertEqual(self.chup(), truoc, p)
            self.assertFalse(os.path.exists(self.tep_cai()), p)
            self.assertFalse(os.path.exists(self.so()), p)
            self.assertEqual(self.dung_goi, [], p)

    def test_thieu_tu_dong_hay_di_cung_co_cam_thi_2(self):
        for them in (('--chi-tep-cai',), ('--tu-dong', '--chi-tep-cai', '--khong-thu'), ('--tu-dong', '--chi-tep-cai', '--dat-ngay', 'An')):
            truoc = self.chup()
            self.assertEqual(self.chay(*them), 2, them)                                  # main TRẢ 2, không ném SystemExit của argparse
            self.assertIn('--chi-tep-cai', self.ra)
            self.assertEqual(self.chup(), truoc)
            self.assertFalse(os.path.exists(self.tep_cai()))

    def test_ghi_ban_chep_hong_o_may_dung_thi_16_khong_phai_10(self):
        ban = os.path.join(self.app, 'build', 'Tram-chi-tep-cai.exe')
        os.makedirs(ban)                                                                 # chỗ ghi bản chép bị chiếm: lỗi ở máy dựng
        truoc = self.chup()
        self.assertEqual(self.chay('--tu-dong', '--chi-tep-cai'), 16)                   # phiếu và Tram.exe đúng: không phải mã 10
        self.assertNotIn('Phiếu phát hành vắng', self.ra)
        self.assertIn(LOI['khong'], self.ra)
        self.assertEqual(self.chup(), truoc)
        self.assertFalse(os.path.exists(self.tep_cai()))

    def test_dung_hong_thi_16_tep_cai_cu_con_nguyen(self):
        with open(self.tep_cai(), 'wb') as f:
            f.write(b'tep cai cu')
        self.ph.subprocess.run = lambda cmd, **k: subprocess.CompletedProcess(cmd, 1, b'', b'')
        truoc = self.chup()
        self.assertEqual(self.chay('--tu-dong', '--chi-tep-cai'), 16)
        self.assertEqual(self.chup(), truoc)
        self.assertEqual(doc(self.tep_cai()), b'tep cai cu')
        self.assertIn(LOI['co'], self.ra)

    # các bài N7 của lớp cha không thuộc chế độ này
    test_n7_khong_co_gi = test_n7_chi_con_zip = test_n7_co_tep_cai_cu = test_duong_tay_cung_noi_dung_trang_thai = None


class TepCaiDongGoi(unittest.TestCase):
    """tram/dong_goi.py --tep-cai thoát trước khối đặt vào Chung (R17, R23): TRAM_CHUNG trỏ một thư mục tạm CÓ SẴN có phiếu và
    Tram.exe giả, subprocess.call giả trả 0; hai tệp nguyên byte, lệnh PyInstaller đưa hàng vào goi/."""

    def test_tep_cai_khong_dat_vao_chung(self):
        goc = tempfile.mkdtemp(dir=TMP)
        chung = os.path.join(goc, 'chung-co-san')
        d = os.path.join(chung, 'tram')
        viet(os.path.join(d, 'phien-ban.json'), '{"phien_ban": 1, "sha256": "x"}')
        viet(os.path.join(d, 'Tram.exe'), 'exe gia')
        truoc = {n: doc(os.path.join(d, n)) for n in os.listdir(d)}
        hang = os.path.join(goc, 'hang')
        os.makedirs(hang)
        lenh = []
        with mock.patch.dict(os.environ, {'TRAM_CHUNG': chung, 'LOCALAPPDATA': goc, 'APPDATA': goc, 'USERPROFILE': goc}), \
                mock.patch.object(subprocess, 'call', lambda c, **k: lenh.append(list(c)) or 0), \
                mock.patch.object(sys, 'argv', ['dong_goi.py', '--tep-cai', hang]):
            self.assertTrue(os.environ['TRAM_CHUNG'].startswith(goc))
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    runpy.run_path(os.path.join(GOC, 'tram', 'dong_goi.py'), run_name='__main__')
                ma = None
            except SystemExit as e:
                ma = e.code
            except Exception as e:
                ma = e
        self.assertEqual({n: doc(os.path.join(d, n)) for n in os.listdir(d)}, truoc)    # phiếu và Tram.exe nguyên byte
        self.assertEqual(ma, 0)
        self.assertEqual(len(lenh), 1, 'chỉ một lệnh dựng: tệp cài')
        c = lenh[0]
        self.assertIn(hang + os.pathsep + 'goi', c)
        self.assertEqual(c[c.index('--name') + 1], 'Cai-Ban-Viec')
        self.assertIn('--onefile', c)
        self.assertIn('--noupx', c)                                                     # UPX nén exe trong hàng thì đọc lại luôn lệch
        self.assertTrue(c[-1].endswith('cai_mot_tep.py'))


class TepCaiGit(unittest.TestCase):
    """FR-003: tệp Syncthing và tệp cài ngoài git."""

    def git(self, *a):
        import shutil
        if not shutil.which('git'):
            self.skipTest('không có git trên PATH')
        return subprocess.run(['git'] + list(a), cwd=GOC, capture_output=True)

    def test_gitignore_phu_tep_moi_va_giu_tep_cu(self):
        for p in ('app/syncthing/v2.1.7/syncthing.exe', 'app/syncthing/v2.1.7/LICENSE.txt', 'app/syncthing/syncthing-windows-amd64-v2.1.7.zip.4242.7.dang-ghi.tmp',
                  'app/Cai-Ban-Viec.exe', 'app/Cai-Ban-Viec.exe.4242.8.dang-ghi.tmp', 'app/Cai-Ban-Viec.json', 'app/build/tep-cai/ghim.json',
                  'app/may-chu.txt'):
            self.assertEqual(self.git('check-ignore', '-q', p).returncode, 0, p)       # mỗi đường một lần: nhiều đường thì một cái khớp là 0

    def test_goi_khong_co_claude_exe(self):
        """B23-1 ca 42 (spec 025 FR-008): Bàn Việc tải Claude Code từ Anthropic lúc chạy, không đóng gói lại claude.exe."""
        with open(os.path.join(GOC, 'tram', 'dong_goi.py'), encoding='utf-8') as f:
            nd = f.read().lower()
        self.assertNotIn('claude.exe', nd)
        self.assertNotIn('claude-code', nd)
        r = self.git('ls-files')
        self.assertEqual(r.returncode, 0)
        self.assertEqual([p for p in r.stdout.decode('utf-8', 'replace').lower().splitlines() if os.path.basename(p) == 'claude.exe'], [])

    def test_git_khong_co_syncthing_exe(self):
        r = self.git('ls-files')
        self.assertEqual(r.returncode, 0)
        ds = r.stdout.decode('utf-8', 'replace').lower().splitlines()
        self.assertEqual([p for p in ds if os.path.basename(p).startswith('syncthing') and p.endswith(('.exe', '.zip'))], [])


class TepCaiDienTap(unittest.TestCase):
    """Diễn tập phục hồi bước 9 (research R9): kiểm app\\Cai-Ban-Viec.exe thay gói zip; không đổi BK_*, SENS."""

    def test_buoc_9_kiem_tep_cai(self):
        with open(os.path.join(GOC, 'cong-cu', 'dien-tap-phuc-hoi.py'), encoding='utf-8') as f:
            nd = f.read()
        b9 = nd[nd.index('# bước 9'):nd.index('# ============ MÁY MỚI THỨ HAI')]
        self.assertTrue("'Cai-Ban-Viec.exe'" in b9, 'bước 9 chưa kiểm app\\Cai-Ban-Viec.exe')
        self.assertIsNone(re.search(r"BanViec-[^'\"]*\.zip", b9), 'bước 9 còn kiểm gói zip')
        self.assertTrue("'syncthing'" in b9, 'bước 9 chưa chép sẵn app\\syncthing từ repo đang chạy')


class TepCaiBanGhim(unittest.TestCase):
    """review-b-v1 NÊN SỬA 4 (T010b): số bản Syncthing tệp cài chấp nhận trùng số bản bước dựng ghim (contracts mục 1, 3)."""

    def test_ban_ghim_cua_tep_cai_trung_ban_cua_buoc_dung(self):
        import cai_mot_tep
        self.assertEqual(cai_mot_tep.BAN_GHIM, nap_ph().ST_BAN)


class TepCaiThayDoi67(unittest.TestCase):
    """FR-016 (N9, I4, research R28): bản 67, lời THAY_DOI[67] cho máy đang dùng, lời thường, không chữ kỹ thuật hay tên viết cứng."""

    def test_ban_67_loi_thuong(self):
        import tram
        self.assertGreaterEqual(tram.PHIEN_BAN, 67)                  # bản sau (68 đến 70) giữ nguyên lời của bản 67
        loi = tram.THAY_DOI.get(67)
        self.assertTrue(isinstance(loi, list) and loi and all(isinstance(x, str) and x.strip() for x in loi), loi)
        chu = ' '.join(loi)
        self.assertIn('một tệp', chu)
        thap = chu.lower()
        for x in ('lối tắt', 'syncthing', 'pyinstaller', 'sha'):
            self.assertNotIn(x, thap, 'THAY_DOI[67] có chữ kỹ thuật: %s' % x)
        for x in ('bảo long', 'bao long', 'bao-long', 'scrap', 'thiên khu', 'thien khu', 'thienkhu'):
            self.assertNotIn(x, thap, 'THAY_DOI[67] viết cứng tên: %s' % x)


import test_syncthing_kem as tsk  # noqa: E402  (hồ sơ người dùng giả và máy giả của tệp cài)


class TepCaiKhongDeBanMoiB27(tsk.SyncthingKemHoSo):
    """B27 US5 (FR-017): tệp cài ở cả hai nhánh không đè bản đã cài có da-len.json số lớn hơn ghim.json phien_ban, chỉ mở bản đã cài."""

    def cmt(self):
        return self.sk(), self.nap('cai_mot_tep')

    def dau(self, exe, du, **sua):
        tsk._viet(os.path.join(os.path.dirname(exe), 'da-len.json'), json.dumps(dict({'v': 1, 'ban': 68, 'bam': tsk._sha(du), 'luc': 1795000000}, **sua)))

    def bat(self, may):
        return [(g[1], g[2]) for g in may.goi if g[0] == 'ngam' and os.path.basename(g[1][0]) == 'BanViec.exe']

    def test_da_thay_ban_cai_so_lon_hon_thi_khong_chep_vao_cai_tam(self):
        sk, cm = self.cmt()
        cu = os.path.join(self.T, 'BanViec-cu')
        exe, du = os.path.join(cu, 'BanViec.exe'), b'ban-da-tu-len-68'
        tsk._viet(exe, du)
        tsk._viet(os.path.join(cu, 'tram.json'), '{"thu_muc": "x"}')
        self.dau(exe, du)
        may = self.may(sk)
        may.da_cai = [(exe, [12])]
        self.assertEqual(cm.cai(may, self.goi()), 0)                                                # ghim.json phien_ban 67
        self.assertEqual(tsk._doc(exe), du)
        self.assertFalse(os.path.exists(os.path.join(sk.CAI_TAM, 'BanViec.exe')))
        self.assertEqual(self.bat(may), [([exe], cu)])

    def test_chep_thang_vao_cho_cai_co_dinh_khong_de_ban_so_lon_hon(self):
        sk, cm = self.cmt()
        exe, du = os.path.join(sk.GOC_CAI, 'BanViec.exe'), b'ban-da-tu-len-68'
        tsk._viet(exe, du)
        self.dau(exe, du)
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(tsk._doc(exe), du)
        self.assertEqual(self.bat(may), [([exe], sk.GOC_CAI)])

    def test_cai_tam_dang_dung_khong_de_ban_so_lon_hon(self):
        """Nhánh B28 "bản ở cai-tam đang dùng" (lần trước tiep_quan hỏng) cũng giữ FR-017: bản ở đó đã tự lên số lớn hơn thì chỉ mở nó."""
        sk, cm = self.cmt()
        exe, du = os.path.join(sk.CAI_TAM, 'BanViec.exe'), b'ban-da-tu-len-68'
        tsk._viet(exe, du)
        tsk._viet(os.path.join(sk.CAI_TAM, 'tram.json'), '{"thu_muc": "x"}')
        self.dau(exe, du)
        may = self.may(sk)
        self.assertEqual(cm.cai(may, self.goi()), 0)
        self.assertEqual(tsk._doc(exe), du)
        self.assertEqual(self.bat(may), [([exe], sk.CAI_TAM)])

    def test_dau_khong_dang_tin_thi_cai_nhu_hom_nay(self):
        for ten, sua in (('so-bang-ghim', {'ban': 67}), ('lech-ma', {'bam': 'a' * 64}), ('so-chu', {'ban': '68'})):
            for nhanh in ('da-thay', 'thang'):
                with self.subTest(ten=ten, nhanh=nhanh):
                    sk, cm = self.cmt()
                    may = self.may(sk)
                    if nhanh == 'da-thay':
                        cu = os.path.join(self.T, 'BanViec-cu-' + ten)
                        exe = os.path.join(cu, 'BanViec.exe')
                        tsk._viet(os.path.join(cu, 'tram.json'), '{"thu_muc": "x"}')
                        may.da_cai = [(exe, [12])]
                        moi = os.path.join(sk.CAI_TAM, 'BanViec.exe')
                    else:
                        exe = moi = os.path.join(sk.GOC_CAI, 'BanViec.exe')
                    tsk._viet(exe, b'ban-cu')
                    self.dau(exe, b'ban-cu', **sua)
                    self.assertEqual(cm.cai(may, self.goi()), 0)
                    self.assertEqual(tsk._doc(moi), b'ban-viec-gia')
                    self.assertEqual(self.bat(may), [([moi], os.path.dirname(moi))])


class ThuCapNhatDuongLuiB27(unittest.TestCase):
    """B27 US6 (T020): cổng của công cụ thử cập nhật khi gọi thẳng. Chạy thật năm ca ở T022; bài này chỉ giữ C6, K1 và --ban-cu, không dựng, không mở gì."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location('thu_cap_nhat_b27_thu', os.path.join(GOC, 'cong-cu', 'thu_cap_nhat.py'))
        self.t = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.t)
        self.T = tempfile.mkdtemp(prefix='tcn-b27-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.T, True)
        self.kho = os.path.join(self.T, 'Kho')
        pb = os.path.join(self.kho, 'Chung', 'Claude', 'tram')
        os.makedirs(pb)
        for t in ('phien-ban.json', 'Tram.exe'):
            viet(os.path.join(pb, t), 'ban dang phat hanh')
        self.local = os.path.join(self.T, 'Local')
        p = mock.patch.dict(os.environ, {'LOCALAPPDATA': self.local})
        p.start()
        self.addCleanup(p.stop)
        self.goi = []
        self.t.thu = lambda moi, kho: (self.goi.append(('thu', moi, kho)), (6, 6))[1]
        self.t.thu_duong_lui = lambda moi, ban_cu=None: (self.goi.append(('duong_lui', moi, ban_cu)), (12, 12, [] if ban_cu else ['nhảy từ bản cũ']))[1]

    def chay(self, *a):
        with contextlib.redirect_stdout(io.StringIO()) as ra:
            return self.t.main(list(a) + ['--kho', self.kho]), ra.getvalue()

    def test_c6_co_drive_that_thi_khong_chay(self):
        for ten in ('rclone.conf', 'drive.json'):
            with self.subTest(ten):
                viet(os.path.join(self.local, 'BanViec', ten), 'không mở tệp này')
                ma, ra = self.chay('moi.exe')
                self.assertEqual((ma, self.goi), (2, []))
                self.assertIn('Báo điều phối', ra)
                os.remove(os.path.join(self.local, 'BanViec', ten))

    def test_k1_va_ban_cu(self):
        self.assertEqual(self.chay('moi.exe')[0], 0)                                               # không --ban-cu: ca đó bỏ qua, không tính trượt
        self.assertEqual(self.goi, [('thu', 'moi.exe', self.kho), ('duong_lui', 'moi.exe', None)])
        self.goi.clear()
        self.assertEqual(self.chay('moi.exe', '--ban-cu', 'cu.exe')[0], 0)
        self.assertEqual(self.goi[1], ('duong_lui', 'moi.exe', 'cu.exe'))
        that = self.t.thu
        self.t.thu = lambda moi, kho: (viet(os.path.join(self.kho, 'Chung', 'Claude', 'tram', 'Tram.exe'), 'bị ghi đè'), that(moi, kho))[1]
        ma, ra = self.chay('moi.exe')
        self.assertEqual(ma, 1)                                                                     # K1: thư mục Chung thật đổi giữa lúc thử là trượt
        self.assertIn('TRUOT K1', ra)
