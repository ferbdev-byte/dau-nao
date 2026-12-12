# -*- coding: utf-8 -*-
"""B91 (Bàn Việc): vòng Claude Code hỏng liền thì trước đây mỗi giây một dòng, nhật ký trên màn (120 dòng) trôi hết sau hai phút.
Giờ cùng một lỗi chỉ ghi một lần; lỗi khác loại hay hỏng lại sau một nhịp lành thì ghi tiếp.
Chạy: python van-phong/test_server.py test_b91_ban_viec"""
from khung import *  # noqa: F401,F403

import lo_claude  # noqa: E402


class _Dung(Exception):
    pass


class B91BanViec(unittest.TestCase):
    def test_loi_lap_chi_ghi_mot_lan(self):
        nhat, loi = [], [OSError, OSError, OSError, None, OSError, ValueError, ValueError]
        lo = lo_claude.LoClaude(may=None, goc=TMP, ghi=nhat.append)

        def nhip():
            e = loi.pop(0)
            if e:
                raise e('x')

        def ngu(_):
            if not loi:
                raise _Dung()
        lo.nhip, lo.ngu = nhip, ngu
        with self.assertRaises(_Dung):
            lo.vong()
        self.assertEqual(nhat, ['Claude Code: nhịp kiểm hỏng (OSError).'] * 2 + ['Claude Code: nhịp kiểm hỏng (ValueError).'])


if __name__ == '__main__':
    unittest.main()
