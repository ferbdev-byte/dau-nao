# -*- coding: utf-8 -*-
"""Tìm rclone (may_chu/sao_luu.find_rclone): ba chỗ cũ theo thứ tự, rồi từng thư mục tuyệt đối trên PATH; không xét thư mục hiện hành.
Máy chủ thử không bao giờ thấy rclone thật (khung ghim find_rclone về None, giữ hàm thật ở FIND_RCLONE_THAT). Tệp rclone giả là tệp rỗng,
không bài nào chạy rclone. Mỗi bài đặt hẳn PATH và LOCALAPPDATA về thư mục do bài tạo và trả lại sau bài (máy host có rclone thật trên PATH).
Chạy riêng: python van-phong/test_server.py test_tim_rclone"""
import tempfile

import khung
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)

tim = getattr(khung, 'FIND_RCLONE_THAT', mc.sao_luu.find_rclone)
TEN = 'rclone.exe' if os.name == 'nt' else 'rclone'      # tên tệp rclone trên PATH theo hệ điều hành
CHO_CU_1 = r'C:\rclone\rclone.exe'


class _MoiTruong(unittest.TestCase):
    """Thư mục riêng của bài dưới TMP; PATH, LOCALAPPDATA và thư mục hiện hành trả lại như cũ sau bài."""

    def setUp(self):
        self.d = tempfile.mkdtemp(dir=TMP)
        cu, cwd = {k: os.environ.get(k) for k in ('PATH', 'LOCALAPPDATA')}, os.getcwd()

        def tra():
            os.chdir(cwd)
            for k, v in cu.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        self.addCleanup(tra)
        self.la = self.thu_muc('la')
        os.environ['LOCALAPPDATA'] = self.la

    def thu_muc(self, *ten):
        p = os.path.join(self.d, *ten)
        os.makedirs(p, exist_ok=True)
        return p

    def gia(self, thu_muc, ten=TEN):
        """Tệp rclone giả (rỗng) trong thư mục; ngoài Windows thì cho quyền chạy."""
        os.makedirs(thu_muc, exist_ok=True)
        p = os.path.join(thu_muc, ten)
        open(p, 'wb').close()
        if os.name != 'nt':
            os.chmod(p, 0o755)
        return p

    def path(self, *muc):
        os.environ['PATH'] = os.pathsep.join(muc)


@unittest.skipIf(os.path.isfile(CHO_CU_1), r'máy có C:\rclone\rclone.exe: chỗ cũ thứ nhất thắng, không cô lập được')
class TimRclone(_MoiTruong):

    def test_thay_tren_path(self):
        a = self.thu_muc('a')
        g = self.gia(a)
        self.path(a)
        self.assertEqual(os.path.normcase(tim() or ''), os.path.normcase(g))

    def test_path_nhieu_rclone_lay_cai_dau(self):
        a, b = self.thu_muc('a'), self.thu_muc('b')
        g = self.gia(a)
        self.gia(b)
        self.path(self.thu_muc('trong'), a, b)
        self.assertEqual(os.path.normcase(tim() or ''), os.path.normcase(g))

    def test_cho_cu_uu_tien(self):
        # chỗ WinGet tìm đúng tên rclone.exe ở mọi hệ điều hành
        w = self.gia(os.path.join(self.la, 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone_x', 'y'), 'rclone.exe')
        a = self.thu_muc('a')
        self.gia(a)
        self.path(a)
        self.assertEqual(os.path.normcase(tim() or ''), os.path.normcase(w))

    def test_khong_lay_thu_muc_hien_hanh(self):
        hh = self.thu_muc('hien-hanh')
        self.gia(hh)
        os.chdir(hh)
        self.path(self.thu_muc('trong'))
        self.assertIsNone(tim())

    def test_bo_muc_path_rong_va_tuong_doi(self):
        hh = self.thu_muc('hien-hanh')
        self.gia(hh)
        self.gia(os.path.join(hh, 'con'))
        os.chdir(hh)
        self.path('', '.', 'con')
        self.assertIsNone(tim())

    @unittest.skipUnless(os.name == 'nt', r'chỉ Windows có mục PATH dạng \thu-muc (thiếu ổ đĩa, theo ổ hiện hành)')
    def test_bo_muc_path_thieu_o_dia(self):
        a = self.thu_muc('a')
        self.gia(a)
        khong_o = os.path.splitdrive(a)[1]
        os.chdir(self.d)                                    # cùng ổ với a: mục thiếu ổ trỏ đúng tệp giả, mà vẫn phải bị bỏ
        self.assertTrue(os.path.isfile(os.path.join(khong_o, TEN)))
        self.path(khong_o)
        self.assertIsNone(tim())

    def test_path_thu_muc_ten_rclone_khong_lay(self):
        a, b = self.thu_muc('a'), self.thu_muc('b')
        os.makedirs(os.path.join(a, TEN))                   # thư mục mang tên rclone: không phải tệp chạy được
        g = self.gia(b)
        self.path(a, b)
        self.assertEqual(os.path.normcase(tim() or ''), os.path.normcase(g))


class MayChuThu(_MoiTruong):

    def test_may_chu_thu_khong_thay_rclone(self):
        a = self.thu_muc('a')
        self.gia(a)
        self.path(a)
        self.assertIsNone(mc.sao_luu.find_rclone())


if __name__ == '__main__':
    unittest.main()
