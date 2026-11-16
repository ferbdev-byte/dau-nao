# -*- coding: utf-8 -*-
"""Chạy mọi kiểm thử của repo: python van-phong/test_server.py   (CI và cong-cu/kiem-thu.py gọi đúng lệnh này)

Kiểm thử nằm trong thư mục tests/ ở gốc repo, mỗi vùng một file test_*.py; tests/khung.py dựng kho tạm và máy chủ tạm dùng chung.
Các lớp chạy theo thứ tự tên, như khi tất cả còn nằm trong một file (có kiểm thử dựa vào việc lớp trước đã chạy).
Chạy một phần: python van-phong/test_server.py test_ke_toan     (một file)
               python van-phong/test_server.py KeToan           (một lớp)
               python van-phong/test_server.py KeToan.test_x    (một kiểm thử)
"""
import glob
import importlib
import os
import sys
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(GOC, 'tests')
sys.path.insert(0, TESTS)


def cac_lop():
    """Mọi lớp kiểm thử trong tests/test_*.py: {tên lớp: (lớp, tên file)}. Hai file không được có lớp trùng tên."""
    lop = {}
    for p in sorted(glob.glob(os.path.join(TESTS, 'test_*.py'))):
        m = importlib.import_module(os.path.splitext(os.path.basename(p))[0])
        for k, v in vars(m).items():
            if isinstance(v, type) and issubclass(v, unittest.TestCase) and v.__module__ == m.__name__:
                if k in lop:
                    raise SystemExit('Lớp kiểm thử %s có ở cả %s và %s' % (k, lop[k][1], m.__name__))
                lop[k] = (v, m.__name__)
    return lop


def bo(lop, chon):
    nap = unittest.TestLoader()
    s = unittest.TestSuite()
    for ten in sorted(lop):
        cls, tep = lop[ten]
        if not chon or ten in chon or tep in chon:
            s.addTests(nap.loadTestsFromTestCase(cls))
        else:
            for c in chon:
                if c.startswith(ten + '.'):
                    s.addTest(cls(c.split('.', 1)[1]))
    return s


if __name__ == '__main__':
    ok = False
    try:
        import khung   # dựng kho tạm và máy chủ tạm
        lop = cac_lop()
        chon = sys.argv[1:]
        con = [c for c in chon if c not in lop and c.split('.')[0] not in lop and c not in {t for _, t in lop.values()}]
        if con:
            raise SystemExit('Không có kiểm thử: %s' % ', '.join(con))
        kq = unittest.TextTestRunner(verbosity=1, warnings=None if sys.warnoptions else 'default').run(bo(lop, chon))   # như unittest.main
        for t, ly_do in kq.skipped:
            print('bỏ qua %s: %s' % (t.id(), ly_do), file=sys.stderr)
        ok = kq.wasSuccessful()
    finally:
        if 'khung' in sys.modules:
            sys.modules['khung'].don()
    sys.exit(0 if ok else 1)
