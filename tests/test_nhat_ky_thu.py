# -*- coding: utf-8 -*-
"""Nhật ký lỗi khi kiểm thử: lỗi giả của bộ kiểm vào nhật ký thử trong thư mục tạm (mc.nen.LOG do khung đặt), không vào van-phong/server.log;
máy chủ nạp như thật (không qua khung) thì logerr() vẫn ghi van-phong/server.log. Bài không đo cỡ hay mã băm của tệp thật: máy chủ thật
trên máy host có thể ghi tệp đó đúng lúc bài chạy. Chạy riêng: python van-phong/test_server.py NhatKyThu"""
import re, subprocess, uuid  # noqa: E401
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)

THAT = os.path.join(HERE, 'server.log')   # nhật ký của thư mục mã đang kiểm


def _cung(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


class NhatKyThu(unittest.TestCase):

    def test_loi_gia_vao_nhat_ky_thu(self):
        chuoi = uuid.uuid4().hex
        for k in [k for k in mc.nen.vong.LOI if k[2] and _cung(k[2], __file__)]:
            mc.nen.vong.LOI.pop(k, None)      # lỗi cùng chỗ đã ghi trong giờ này thì bị gộp, không ra dòng mới
        try:
            raise RuntimeError(chuoi)
        except RuntimeError:
            mc.nen.logerr()
        if os.path.exists(THAT):
            with open(THAT, encoding='utf-8', errors='replace') as f:
                self.assertFalse(chuoi in f.read(), 'lỗi giả của bộ kiểm đã vào van-phong/server.log')   # không in nội dung tệp thật
        log = getattr(mc.nen, 'LOG', None)
        self.assertIsNotNone(log, 'máy chủ chưa có mc.nen.LOG')
        self.assertFalse(_cung(log, THAT))
        with open(log, encoding='utf-8') as f:
            self.assertIn(chuoi, f.read())

    def test_dong_thong_tin_phuc_hoi_vao_nhat_ky_thu(self):
        """Dòng thông tin của bước phục hồi (phuc_hoi._ghi_log) theo mc.nen.LOG lúc gọi, như logerr (B22, K43)."""
        chuoi = uuid.uuid4().hex
        mc.phuc_hoi._ghi_log(chuoi)
        if os.path.exists(THAT):
            with open(THAT, encoding='utf-8', errors='replace') as f:
                self.assertFalse(chuoi in f.read(), 'dòng của phuc_hoi đã vào van-phong/server.log')   # không in nội dung tệp thật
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
        tam = tempfile.mkdtemp(dir=TMP)
        kho = os.path.join(tam, 'Kho')
        os.makedirs(kho)
        env = dict(os.environ, DAUNAO_KHO=kho, APPDATA=tam, LOCALAPPDATA=tam, DAUNAO_PORT='1', PYTHONIOENCODING='utf-8')
        ma = ('import importlib.util, os, sys\n'
              'p = os.path.join(sys.argv[1], "server.py")\n'
              's = importlib.util.spec_from_file_location("server", p)\n'
              'm = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n'   # không chạy nhánh __main__: không mở cổng, không chạy vòng
              'from thienkhu import may_chu as mc\n'
              'print(getattr(mc.nen, "LOG", os.path.join(mc.nen.HERE, "server.log")))\n')
        r = subprocess.run([sys.executable, '-c', ma, HERE], cwd=tam, env=env, capture_output=True, text=True, encoding='utf-8', timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        self.assertTrue(_cung(r.stdout.strip().splitlines()[-1], THAT), r.stdout)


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
