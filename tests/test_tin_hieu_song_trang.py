# -*- coding: utf-8 -*-
"""Tín hiệu sống trên trang: thẻ "Máy chủ" của bản trực tiếp (không công khai) hiện chữ phụ theo mục tin_hieu_song của /api/state.

Dò các câu cố định trong van-phong/index.html đã dựng từ src (contracts/api-state.md mục "Thẻ Máy chủ"); trang không bao giờ hiện địa chỉ.
Chạy riêng: python van-phong/test_server.py test_tin_hieu_song_trang"""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)


class TinHieuSongTrang(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            self.t = f.read()

    def test_giao_dien_co_chu_tin_hieu_song(self):
        can = ('LIVE.tin_hieu_song',
               'Tín hiệu sống: bật.',
               'Tín hiệu sống: chưa chạy, cần chạy lại lính canh.',
               'Tín hiệu sống: bật, chưa gửi được lần nào.',
               'Tín hiệu sống: chưa biết.',
               'Lần gửi gần nhất',
               '(báo hỏng)')
        self.assertEqual([x for x in can if x not in self.t], [], 'trang thiếu các chữ này')   # báo chữ thiếu, không in cả trang

    def test_trang_khong_doc_dia_chi(self):
        # máy chủ không bao giờ trả địa chỉ; trang cũng không nhắc tới khoá chứa địa chỉ
        self.assertFalse('tin_hieu_song_url' in self.t, 'trang không được nhắc tới khoá chứa địa chỉ')


if __name__ == '__main__':
    unittest.main()
