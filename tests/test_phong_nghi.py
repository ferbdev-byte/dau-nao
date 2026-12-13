# -*- coding: utf-8 -*-
"""Phong.nghi(tt) là số giây vòng lặp chờ tới lượt kế (may_chu/phong.py: p.nghi(truoc or p.dau())).
Lỗi B94 (server.log 13/12 14:07, 15:02): phòng Website gán self.nghi = hàm gọi Claude, đè lên phương thức đó,
vòng lặp gọi Claude với trạng thái dict -> AttributeError 'dict' object has no attribute 'encode'. B95 đổi tên thành nghi_ai.
Bài này giữ cho không phòng nào (kể cả phần con fb, nhom) đè lại tên nghi."""
from unittest import mock

from khung import *  # noqa: F401,F403


def _cac_phong():
    for p in list(mc.phong.PHONG) + list(mc.phong.co_san()):
        yield p
        for con in ('fb', 'nhom'):
            if callable(getattr(getattr(p, con, None), 'kiem', None)):         # phần con chạy trong vòng của phòng (Website: fb, nhom); KyNang.nhom là hàm, bỏ qua
                yield getattr(p, con)


class NghiLaGioChoKhongPhaiClaude(unittest.TestCase):
    def test_khong_phong_nao_de_ten_nghi(self):
        ds = list(_cac_phong())
        self.assertTrue(any(getattr(p, 'ma', '') == 'website' for p in ds))
        for p in ds:
            self.assertNotIn('nghi', vars(p), type(p).__name__)                   # thuộc tính của đối tượng che phương thức của lớp
        for p in mc.phong.PHONG:
            self.assertTrue(callable(getattr(type(p), 'nghi', None)), p.ma)

    def test_vong_lap_hoi_gio_cho_khong_goi_claude(self):
        with mock.patch.object(mc.tro_ly, 'dau_nao_nghi', side_effect=AssertionError('vòng lặp gọi Claude')):
            for p in mc.phong.PHONG:
                giay = p.nghi(p.dau())
                self.assertIsInstance(giay, (int, float), p.ma)
                self.assertGreater(giay, 0, p.ma)


if __name__ == '__main__':
    unittest.main()
