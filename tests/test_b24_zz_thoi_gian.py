# -*- coding: utf-8 -*-
"""B24 (T008): phần bài B24 chạy không quá 240 giây (FR-041 CHK018; analyze-1 E18; SC-018).

tests/khung.py ghi giờ của bài B24 đầu tiên (khung.bat_dau_b24, mỗi tệp test_b24_*.py gọi trong setUpModule). Bộ kiểm chạy các lớp theo
thứ tự tên; mọi lớp B24 tên bắt đầu bằng "B24", lớp này tên "B24Zz…" nên chạy sau cùng trong khối B24. In thời gian và số lần mở trình duyệt.
"""
from khung import *  # noqa: F401,F403
import khung as K

TRAN = 240


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


class B24ZzThoiGian(unittest.TestCase):

    def test_phan_b24_khong_qua_240_giay(self):
        b24 = getattr(K, 'B24', None)
        self.assertTrue(b24 and b24.get('bat_dau'), 'tests/khung.py chưa ghi giờ của bài B24 đầu tiên')
        giay = time.time() - b24['bat_dau']
        print('\nPhần B24: %.1f giây, %d lần mở trình duyệt' % (giay, b24.get('lan_mo', 0)), file=sys.stderr)
        self.assertLessEqual(giay, TRAN, 'phần bài B24 chạy quá %d giây' % TRAN)
