# -*- coding: utf-8 -*-
"""Bộ kiểm không bao giờ treo vô hạn (sửa gấp 04/12: lượt tự phát hành trên máy host kẹt >25 phút sau bài cuối).
Mỗi bài có hạn (KIEM_HAN_BAI); quá hạn thì in ngăn xếp mọi luồng rồi thoát mã 1."""
import os
import subprocess
import sys
import time
import unittest

VP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'van-phong')

MA = r'''
import sys, threading, time, unittest
sys.path.insert(0, sys.argv[1])
import test_server as ts
class T(unittest.TestCase):
    def test_treo_mai(self):
        threading.Event().wait()
ts.canh(ts.han_bai())
unittest.TextTestRunner(resultclass=ts.KetQua).run(unittest.defaultTestLoader.loadTestsFromTestCase(T))
'''


class BoKiemHanBai(unittest.TestCase):
    def test_bai_treo_thi_in_ngan_xep_roi_hong(self):
        bd = time.time()
        r = subprocess.run([sys.executable, '-c', MA, VP], capture_output=True, timeout=60, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, KIEM_HAN_BAI='5'))
        loi = r.stderr.decode('utf-8', 'replace')
        self.assertEqual(r.returncode, 1, loi)
        self.assertLess(time.time() - bd, 45)
        self.assertIn('Timeout', loi)
        self.assertIn('test_treo_mai', loi)        # ngăn xếp chỉ ra bài nào treo

    def test_han_sai_dang_thi_dung_mac_dinh(self):
        sys.path.insert(0, VP)
        import test_server as ts
        cu = os.environ.get('KIEM_HAN_BAI')
        try:
            for v, mong in (('abc', 300), ('', 300), ('1', 5), ('900', 900)):
                os.environ['KIEM_HAN_BAI'] = v
                self.assertEqual(ts.han_bai(), mong)
        finally:
            if cu is None:
                os.environ.pop('KIEM_HAN_BAI', None)
            else:
                os.environ['KIEM_HAN_BAI'] = cu
