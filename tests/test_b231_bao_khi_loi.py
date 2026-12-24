# -*- coding: utf-8 -*-
"""B231: giả lập lỗi trên bản chép Host. Các ca máy chủ im lặng không báo người điều hành: tin Telegram gửi không được (mất mạng)
mà vẫn đánh dấu là đã báo."""
import types
from unittest import mock

from khung import *  # noqa: F401,F403


class Dung(BaseException):
    pass


class BaoLaiKhiGuiHong(unittest.TestCase):
    def chay(self, ket_qua, so_luot):
        """Chạy auto_loop so_luot lượt mười phút (giờ giả), notify giả trả lần lượt ket_qua. Trả các tin đã thử gửi."""
        gio, tin, luot = [10000.0], [], []

        def ngu(_giay):
            luot.append(1)
            gio[0] += 601
            if len(luot) >= so_luot:
                raise Dung()

        def gui(chu):
            tin.append(chu)
            return ket_qua[len(tin) - 1]
        muc = [{'muc': mien.VUA, 'ma': 'o-day', 'text': 'Ổ đĩa sắp đầy', 'goi_y': ''}]
        with mock.patch.object(mc.bao_cao, 'time', types.SimpleNamespace(time=lambda: gio[0], sleep=ngu)), \
                mock.patch.object(mc.bao_cao, 'notify', gui), mock.patch.object(mc.bao_cao, 'attention', lambda s: muc), \
                mock.patch.dict(mc.nen.snap, started=gio[0] - 1000):
            with self.assertRaises(Dung):
                mc.bao_cao.auto_loop()
        return tin

    def test_mat_mang_luc_bao_thi_luot_sau_gui_lai(self):
        tin = self.chay([False, True, True], 3)
        self.assertEqual(len(tin), 2)                       # lượt 1 hỏng, lượt 2 gửi lại, lượt 3 không gửi trùng
        self.assertIn('Ổ đĩa sắp đầy', tin[1])

    def test_gui_duoc_thi_khong_gui_lai(self):
        self.assertEqual(len(self.chay([True, True, True], 3)), 1)


if __name__ == '__main__':
    unittest.main()
