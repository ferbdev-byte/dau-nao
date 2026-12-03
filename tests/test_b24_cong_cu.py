# -*- coding: utf-8 -*-
"""B24 (T012): tự kiểm của cong-cu/mau-giao-dien.py: một dòng loại trừ chỉ khớp đúng một chuỗi, loai-tru.txt sai dạng bị từ chối.
Phần bảng kê của công cụ (dựng mẫu từ thư mục spec, --kiem-bang-ke, --kiem-id, --kiem-diff) đã bỏ ở B45 cùng trang cũ."""

from khung import *  # noqa: F401,F403
import khung as K
from test_b24_chu_python import cong_cu


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


class B24CongCu(unittest.TestCase):

    def test_loai_tru_dung_mot_chuoi(self):
        m = cong_cu()
        kho = m.Kho((), [('=Đang làm:', 'thử', 'B24-1a')])
        mot = lambda s: m.tach_chu("print(%r)" % s, 'py', 'tram/thu.py')[0]  # noqa: E731
        self.assertEqual(kho.tru(mot('Đang làm:')), 'thử')
        self.assertIsNone(kho.tru(mot('Đang làm: việc mới thêm sau này')), 'mẫu = chỉ khớp đúng chuỗi đó')
        self.assertEqual(kho.lot(mot('Đang làm: việc mới thêm sau này')), ['Đang làm: việc mới thêm sau này'])

    def test_loai_tru_sai_dang_bi_tu_choi(self):
        m = cong_cu()
        p = os.path.join(tempfile.mkdtemp(dir=TMP), 'loai-tru.txt')
        viet(p, 'mẫu không có lý do\n')
        with self.assertRaises(ValueError):
            m.doc_loai_tru(p)
        viet(p, 'tram/tram.py:main\tloại cả hàm\tB24-1a\n')
        with self.assertRaises(ValueError):
            m.doc_loai_tru(p)
        m.doc_loai_tru(os.path.join(GOC, 'tests', 'mau-giao-dien', 'loai-tru.txt'))
