# -*- coding: utf-8 -*-
"""Nhật ký lỗi khi kiểm thử: lỗi giả của bộ kiểm vào nhật ký thử trong thư mục tạm (mc.nen.LOG do khung đặt), không vào van-phong/server.log;
máy chủ nạp như thật (không qua khung) thì logerr() vẫn ghi van-phong/server.log. Bài không đo cỡ hay mã băm của tệp thật: máy chủ thật
trên máy host có thể ghi tệp đó đúng lúc bài chạy. Chạy riêng: python van-phong/test_server.py NhatKyThu"""
import subprocess, uuid  # noqa: E401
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
