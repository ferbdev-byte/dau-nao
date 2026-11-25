# -*- coding: utf-8 -*-
"""Nhật ký lỗi khi kiểm thử: lỗi giả của bộ kiểm vào nhật ký thử trong thư mục tạm (mc.nen.LOG do khung đặt), không vào van-phong/server.log;
máy chủ nạp như thật (không qua khung) thì logerr() vẫn ghi server.log cạnh mã của nó. Bài không bao giờ mở, đọc hay đo tệp thật (review Codex
gói 2 mục 4: trong lượt tự cập nhật đó là nhật ký thật của Host): trong lúc gọi, mọi lần mở, thay tên và nối dòng nhắm vào van-phong/server.log
(hay bản xoay vòng của nó) bị ghi lại và chặn; bài nạp máy chủ như thật chạy trên một bản chép mã trong thư mục tạm.
Chạy riêng: python van-phong/test_server.py NhatKyThu"""
import builtins, re, subprocess, uuid  # noqa: E401
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from test_san_sang import env_gon
from thienkhu import ghi_an_toan as gat

THAT = os.path.join(HERE, 'server.log')   # nhật ký của thư mục mã đang kiểm: chỉ so tên, không bao giờ mở


def _cung(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _la_that(p, that=THAT):
    """p là tệp that (mặc định van-phong/server.log thật) hay một bản xoay vòng của nó (server.log.1...)."""
    try:
        a = os.path.normcase(os.path.abspath(os.fspath(p)))
    except TypeError:
        return False                              # số mô tả tệp, không phải đường dẫn
    t = os.path.normcase(os.path.abspath(that))
    return a == t or a.startswith(t + '.')


class ChanTepThat:
    """Trong khối with: mọi open, os.replace, ghi_an_toan.noi_dong nhắm vào that (mặc định server.log thật) được ghi vào self.dung và
    KHÔNG làm."""

    def __init__(self, that=THAT):
        self.that = that

    def __enter__(self):
        self.dung = []
        self._cu = builtins.open, os.replace, gat.noi_dong
        mo, thay, noi = self._cu
        la = lambda p: _la_that(p, self.that)  # noqa: E731

        def _mo(p, *a, **k):
            if la(p):
                self.dung.append('open %s' % os.path.basename(os.fspath(p)))
                raise PermissionError(13, 'bài kiểm chặn tệp thật', os.fspath(p))
            return mo(p, *a, **k)

        def _thay(a, b, *x, **k):
            if la(a) or la(b):
                self.dung.append('replace %s %s' % (os.path.basename(os.fspath(a)), os.path.basename(os.fspath(b))))
                return None
            return thay(a, b, *x, **k)

        def _noi(p, *a, **k):
            if la(p):
                self.dung.append('noi_dong %s' % os.path.basename(os.fspath(p)))
                return None
            return noi(p, *a, **k)

        builtins.open, os.replace, gat.noi_dong = _mo, _thay, _noi
        return self

    def __exit__(self, *a):
        builtins.open, os.replace, gat.noi_dong = self._cu
        return False


class NhatKyThu(unittest.TestCase):

    def test_chan_tep_that_bat_duoc_moi_loi_ghi(self):
        """Tự kiểm trên một server.log mẫu (không phải tệp thật): ba đường ghi nhật ký (nối dòng, xoay vòng, mở thẳng) nhắm vào nó đều bị ghi
        lại và chặn, byte của nó không đổi; tệp khác đi qua bình thường."""
        d = tempfile.mkdtemp(dir=TMP)
        mau, p = os.path.join(d, 'server.log'), os.path.join(d, 'nhat-ky-khac.log')
        viet(mau, 'dòng cũ\n')
        with ChanTepThat(mau) as c:
            gat.noi_dong(mau, 'x', ma_hoa='utf-8')
            os.replace(mau, mau + '.1')
            with self.assertRaises(PermissionError):
                open(mau, 'rb')
            gat.noi_dong(p, 'y', ma_hoa='utf-8')
        self.assertEqual(c.dung, ['noi_dong server.log', 'replace server.log server.log.1', 'open server.log'])
        self.assertEqual(sorted(os.listdir(d)), ['nhat-ky-khac.log', 'server.log'])
        with open(mau, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'dòng cũ\n')
        with open(p, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'y\n')

    def test_loi_gia_vao_nhat_ky_thu(self):
        chuoi = uuid.uuid4().hex
        for k in [k for k in mc.nen.vong.LOI if k[2] and _cung(k[2], __file__)]:
            mc.nen.vong.LOI.pop(k, None)      # lỗi cùng chỗ đã ghi trong giờ này thì bị gộp, không ra dòng mới
        with ChanTepThat() as c:
            try:
                raise RuntimeError(chuoi)
            except RuntimeError:
                mc.nen.logerr()
        self.assertEqual(c.dung, [], 'lỗi giả của bộ kiểm nhắm vào van-phong/server.log')
        log = getattr(mc.nen, 'LOG', None)
        self.assertIsNotNone(log, 'máy chủ chưa có mc.nen.LOG')
        self.assertFalse(_cung(log, THAT))
        with open(log, encoding='utf-8') as f:
            self.assertIn(chuoi, f.read())

    def test_dong_thong_tin_phuc_hoi_vao_nhat_ky_thu(self):
        """Dòng thông tin của bước phục hồi (phuc_hoi._ghi_log) theo mc.nen.LOG lúc gọi, như logerr (B22, K43)."""
        chuoi = uuid.uuid4().hex
        with ChanTepThat() as c:
            mc.phuc_hoi._ghi_log(chuoi)
        self.assertEqual(c.dung, [], 'dòng của phuc_hoi nhắm vào van-phong/server.log')
        with open(mc.nen.LOG, encoding='utf-8') as f:
            self.assertIn(chuoi, f.read())

    def test_khong_mo_dun_nao_giu_ban_chep_ten_LOG(self):
        """'from ...nen import *' chép tên LOG lúc nạp; khung chỉ đổi mc.nen.LOG. Ngoài nen.py, mã máy chủ chỉ được đọc nen.LOG lúc gọi."""
        la = []
        for goc, dirs, fs in os.walk(os.path.join(HERE, 'thienkhu')):
            dirs[:] = [d for d in dirs if d != '__pycache__']
            for f in fs:
                if f.endswith('.py') and not (f == 'nen.py' and os.path.basename(goc) == 'may_chu'):
                    with open(os.path.join(goc, f), encoding='utf-8') as fh:
                        la += ['%s:%d' % (f, i) for i, d in enumerate(fh, 1) if re.search(r'(?<![\w.])LOG\b', d)]
        self.assertEqual(la, [])

    def test_may_chu_that_ghi_server_log(self):
        """Nạp server.py như thật (không qua khung) từ một bản chép mã trong thư mục tạm: nhật ký là server.log cạnh bản chép đó."""
        tam = tempfile.mkdtemp(dir=TMP)
        ma = os.path.join(tam, 'van-phong')
        shutil.copytree(os.path.join(HERE, 'thienkhu'), os.path.join(ma, 'thienkhu'), ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copy2(os.path.join(HERE, 'server.py'), ma)
        kho = os.path.join(tam, 'Kho')
        os.makedirs(kho)
        env = env_gon(os.path.join(tam, 'nha'), DAUNAO_KHO=kho, DAUNAO_PORT='1', THIENKHU_AUTO_UPDATE='0')
        nap = ('import importlib.util, os, sys\n'
               'p = os.path.join(sys.argv[1], "server.py")\n'
               's = importlib.util.spec_from_file_location("server", p)\n'
               'm = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n'   # không chạy nhánh __main__: không mở cổng, không chạy vòng
               'from thienkhu import may_chu as mc\n'
               'print(getattr(mc.nen, "LOG", os.path.join(mc.nen.HERE, "server.log")))\n')
        r = subprocess.run([sys.executable, '-c', nap, ma], cwd=tam, env=env, capture_output=True, text=True, encoding='utf-8', timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        log = r.stdout.strip().splitlines()[-1]
        self.assertTrue(_cung(log, os.path.join(ma, 'server.log')), log)
        self.assertFalse(_la_that(log))


class NhatKyDienTap(unittest.TestCase):
    """Máy chủ diễn tập tri thức (cong-cu/dien-tap-tri-thuc.py, may_chu_dien_tap) nạp server.py của thư mục mã không qua khung: nhật ký lỗi
    của nó phải nằm trong thư mục diễn tập R. Bài không chạy diễn tập, không cần rclone."""

    def test_nhat_ky_trong_thu_muc_dien_tap(self):
        tam = tempfile.mkdtemp(dir=TMP)
        R, kho = os.path.join(tam, 'dt'), os.path.join(tam, 'Kho')
        os.makedirs(R)
        os.makedirs(kho)
        ma = ('import importlib.util, os, sys\n'
              'goc, R, kho = sys.argv[1:4]\n'
              's = importlib.util.spec_from_file_location("dien_tap_tri_thuc", os.path.join(goc, "cong-cu", "dien-tap-tri-thuc.py"))\n'
              'm = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n'
              'srv, httpd, _ = m.may_chu_dien_tap(R, kho)\n'
              'print(sys.modules["thienkhu.may_chu.nen"].LOG if hasattr(sys.modules["thienkhu.may_chu.nen"], "LOG") '
              'else os.path.join(sys.modules["thienkhu.may_chu.nen"].HERE, "server.log"), flush=True)\n'
              'httpd.shutdown(); httpd.server_close()\n')
        r = subprocess.run([sys.executable, '-I', '-c', ma, GOC, R, kho], cwd=tam, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        log = os.path.normcase(os.path.abspath(r.stdout.strip().splitlines()[-1]))
        self.assertTrue(log.startswith(os.path.normcase(os.path.abspath(R)) + os.sep), 'nhật ký máy chủ diễn tập không nằm trong R: ' + log)
