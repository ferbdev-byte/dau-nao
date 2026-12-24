# -*- coding: utf-8 -*-
"""B221: chữ trên màn Bàn Việc gọi máy chủ là "công ty", như mục Hướng dẫn (10-ky-nang.md: cột "Ở công ty") và các chỗ khác của Bàn Việc;
"máy chủ" là từ cấm trên màn (CAM của test_ban_viec_moi), "Host" là chữ kỹ thuật. Lượt chạy lại luồng B84 trong hộp cát thấy bảng Của tôi
ở màn Kỹ năng ghi "Trên Host", "Đã lên Host", và màn Video hướng dẫn ghi "Máy chủ chưa có video hướng dẫn".
Chạy: python van-phong/test_server.py test_b221_chu_ban_viec"""
from khung import *  # noqa: F401,F403
from unittest import mock
import re
import types

import luat_ky_nang as lkn  # noqa: E402  (tram/)
import video_dau as tram_vd  # noqa: E402  (tram/)

CAM = ('máy chủ', 'host')       # so với chữ đã hạ thường


def _sach(chu):
    return not any(x in chu.casefold() for x in CAM)


class ChuBanViecGoiCongTy(unittest.TestCase):
    def test_cau_man_ky_nang(self):
        self.assertEqual([k for k, v in lkn.CAU.items() if not _sach(v)], [])

    def test_cai_muc_cong_ty_khong_phat(self):
        d = tempfile.mkdtemp(prefix='b221-kn-', dir=TMP)
        os.makedirs(os.path.join(d, 'nha'))
        lk = lkn.LuatKyNang(os.path.join(d, 'nha'), goc=os.path.join(d, 'cong-ty'), kenh=lambda loai, x: {'error': 'thử'})
        lk.loi = ''
        with mock.patch.object(lk, 'dong_bo'):
            r = lk.lenh('cai', 'ky-nang/cong-ty/khong-co-muc-nay')
        self.assertEqual(r, {'loi': 'Công ty không phát kỹ năng này cho bàn của bạn.'})

    def test_video_chua_co_tren_cong_ty(self):
        k = types.SimpleNamespace(gui=lambda loai, x: {'can': 'nhan-vien', 'loai': 'nhan-vien', 'sha': '', 'co': 0, 'thu': {}}, _K={})
        v = tram_vd.VideoDau(tempfile.mkdtemp(prefix='b221-vd-', dir=TMP), k)
        self.assertFalse(v.luot())
        self.assertEqual(v.xem()['loi'], 'Công ty chưa có video hướng dẫn. Báo người điều hành.')

    def test_bang_cua_toi_khong_ghi_host(self):
        with open(os.path.join(HERE, 'src', 'ban-viec', 'man', 'ky-nang.js'), encoding='utf-8') as f:
            ma = re.sub(r'/\*.*?\*/', '', f.read(), flags=re.S)      # chú thích được nhắc app Host; chữ lên màn thì không
        self.assertEqual(re.findall(r'.{0,30}Host.{0,30}', ma), [])


if __name__ == '__main__':
    unittest.main()
