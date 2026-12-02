# -*- coding: utf-8 -*-
"""B28 (specs/029): khoá "chỉ một tiến trình" dùng chung cho tệp cài và Bàn Việc (tram/mot_tien_trinh.py).

Khoá thử bằng tiến trình con thật nên chạy được cả trên CI Linux (fcntl) lẫn Windows (msvcrt). Phần đụng Windows (cửa sổ, cổng) thử qua máy giả.
"""
from khung import *  # noqa: F401,F403
import importlib
import subprocess

CON = r'''
import sys
sys.path.insert(0, sys.argv[1])
import mot_tien_trinh
k = mot_tien_trinh.lay(sys.argv[2])
print('co' if k else 'khong', flush=True)
sys.stdin.readline()
'''


class MotTienTrinh(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('mot_tien_trinh'), 'chưa có tram/mot_tien_trinh.py')
        self.m = importlib.import_module('mot_tien_trinh')
        self.T = tempfile.mkdtemp(prefix='mot-tt-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.T, True)
        self.tep = os.path.join(self.T, 'BanViec', 'mot-tien-trinh.khoa')

    def con(self):
        p = subprocess.Popen([sys.executable, '-c', CON, os.path.join(GOC, 'tram'), self.tep], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), p.wait(), p.stdin.close(), p.stdout.close()))
        return p, p.stdout.readline().strip()

    def test_hai_tien_trinh_chi_mot_giu_khoa(self):
        a, kq_a = self.con()
        b, kq_b = self.con()
        self.assertEqual((kq_a, kq_b), ('co', 'khong'))
        self.assertEqual(self.m.ai_giu(self.tep), a.pid)                     # bên đến sau biết ai giữ để đưa cửa sổ của nó lên
        a.kill()                                                             # chết đột ngột: hệ điều hành nhả khoá, không khoá mồ côi
        a.wait()
        c, kq_c = self.con()
        self.assertEqual(kq_c, 'co')

    def test_trong_mot_tien_trinh_lay_lai_cung_vat_va_tha(self):
        k = self.m.lay(self.tep)
        self.assertTrue(k)
        self.assertIs(self.m.lay(self.tep), k)                              # Windows khoá theo handle: lấy lần hai không được tự chặn mình
        self.assertEqual(self.m.ai_giu(self.tep), os.getpid())
        self.m.tha(k)
        _b, kq = self.con()
        self.assertEqual(kq, 'co')

    def test_khong_tao_duoc_tep_khoa_thi_chay_nhu_cu(self):
        with open(os.path.join(self.T, 'BanViec'), 'w') as f:                # chỗ của thư mục là một tệp
            f.write('x')
        k = self.m.lay(self.tep)
        self.assertIs(k, self.m.KHONG_GIU)
        self.assertTrue(k)
        self.m.tha(k)


class MayCho:
    """Máy giả cho vòng chờ: kịch bản theo từng lượt."""

    def __init__(self, khoa=(), ban=(), cua_so=()):
        self.khoa, self.ban, self.cua_so, self.gio, self.mo = list(khoa), list(ban), list(cua_so), 0.0, []

    def lay_khoa(self):
        return self.khoa.pop(0) if self.khoa else None

    def ban_viec_tra_loi(self):
        return self.ban.pop(0) if self.ban else None

    def dua_len_ben_kia(self):
        kq = self.cua_so.pop(0) if self.cua_so else False
        if kq:
            self.mo.append('ben-kia')
        return kq

    def dong_ho(self):
        return self.gio

    def ngu(self, giay):
        self.gio += giay


class ChoBenKia(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec('mot_tien_trinh'), 'chưa có tram/mot_tien_trinh.py')
        self.m = importlib.import_module('mot_tien_trinh')

    def test_ben_giu_co_cua_so_thi_dua_len(self):
        may = MayCho(cua_so=[False, True])
        self.assertEqual(self.m.cho(may), ('cua-so', None))
        self.assertEqual(may.mo, ['ben-kia'])

    def test_ban_viec_tra_loi_cong(self):
        self.assertEqual(self.m.cho(MayCho(ban=[None, (8767, 68)])), ('ban', (8767, 68)))

    def test_ben_kia_nha_khoa_thi_lay(self):
        self.assertEqual(self.m.cho(MayCho(khoa=[None, None, 'K'])), ('khoa', 'K'))

    def test_het_gio(self):
        may = MayCho()
        self.assertEqual(self.m.cho(may, het=5), ('het', None))
        self.assertGreaterEqual(may.gio, 5)

    def test_chay_ngam_khong_dua_cua_so_len(self):
        may = MayCho(cua_so=[True] * 10, khoa=[None, 'K'])
        self.assertEqual(self.m.cho(may, nen=True), ('khoa', 'K'))
        self.assertEqual(may.mo, [])


if __name__ == '__main__':
    unittest.main()
