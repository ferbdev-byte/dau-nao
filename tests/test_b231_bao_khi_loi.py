# -*- coding: utf-8 -*-
"""B231: giả lập lỗi trên bản chép Host. Các ca máy chủ im lặng không báo người điều hành: tin Telegram gửi không được (mất mạng)
mà vẫn đánh dấu là đã báo; một phòng lỗi ở mọi lượt hỏi thăm mà không mục Cần để ý nào nói."""
import types
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu.phong import Phong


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


class PhongHong(Phong):
    ma, ten = 'thu-hong', 'Thử hỏng'

    def __init__(self):
        self.hong = True

    def kiem(self, truoc, now):
        if self.hong:
            raise OSError(28, 'There is not enough space on the disk')     # như ổ đầy: phòng ghi sổ không được ở mọi lượt
        return {'luc': now}


class Cho:
    """Thay Event của vòng phòng: n lượt rồi dừng vòng."""
    def __init__(self, n):
        self.n = n

    def clear(self):
        pass

    def wait(self, _giay):
        self.n -= 1
        if self.n <= 0:
            raise Dung()


class PhongLoiMoiLuot(unittest.TestCase):
    """kiem() của một phòng lỗi mỗi lượt: trước chỉ ghi server.log mười phút một lần, thẻ giữ trạng thái cũ, không mục nào báo."""

    def de_y(self):
        with mc.nen.lock:
            s0 = json.loads(json.dumps(mc.nen.snap))
        return {w['ma']: w for w in mc.bao_cao.attention(s0)}

    def test_loi_lien_tuc_thi_len_can_de_y_het_loi_thi_mat(self):
        p = PhongHong()
        with mock.patch.object(mc.phong, 'PHONG', mc.phong.PHONG + [p]), mock.patch.dict(mc.phong.phong_goi, {p.ma: Cho(3)}), \
                mock.patch.object(mc.phong, 'time', types.SimpleNamespace(time=lambda: 1000.0, sleep=lambda _s: None)), \
                mock.patch.object(mc.phong, 'logerr', lambda *a, **k: None), mock.patch.dict(mc.phong.phong_tt), \
                mock.patch.dict(mc.phong.phong_loi_luc), mock.patch.dict(mc.phong.phong_kiem_loi):   # trả ba sổ chung về như cũ sau bài
            with self.assertRaises(Dung):
                mc.phong.phong_loop(p)                      # ba lượt lỗi, lượt đầu lúc 1000 (đã lâu)
            w = self.de_y()
            self.assertIn('phong-loi-luot-' + p.ma, w)
            self.assertIn('Thử hỏng', w['phong-loi-luot-' + p.ma]['text'])
            p.hong = False
            mc.phong.phong_goi[p.ma] = Cho(1)
            with self.assertRaises(Dung):
                mc.phong.phong_loop(p)
            self.assertNotIn('phong-loi-luot-' + p.ma, self.de_y())


if __name__ == '__main__':
    unittest.main()
