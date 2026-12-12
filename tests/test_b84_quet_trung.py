# -*- coding: utf-8 -*-
"""B84: sổ Drive có hai nguồn kéo về cùng một thư mục đích (hai thư mục con của một vùng Drive) làm lượt quét mục lục đi một file hai lần,
lần thứ hai vấp UNIQUE(duong); quet để kết nối mở giữa giao dịch nên sổ bị khoá ('database is locked') tới khi máy chủ khởi động lại.

Chạy: python van-phong/test_server.py test_b84_quet_trung"""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
import sqlite3


class QuetNguonTrungDich(unittest.TestCase):
    def setUp(self):
        from thienkhu import tai_lieu as tl
        self.tl = tl
        self.kho = tempfile.mkdtemp(prefix='tl-trung-dich-', dir=TMP)
        self.db = os.path.join(self.kho, 'muc-luc.db')
        goc = os.path.join(self.kho, tl.LUU_TRU, tl.DRIVE_GOC)
        viet(os.path.join(goc, tl.DRIVE_SO), json.dumps({'nguon': [{'ten': 'Vung/An', 'dich': 'Vung'}, {'ten': 'Vung/Binh', 'dich': 'Vung'}]}))
        for ban in ('An', 'Binh'):
            viet(os.path.join(goc, 'Vung', ban, 'Hop dong %s.txt' % ban), 'hợp đồng mẫu ' * 20)

    def test_hai_nguon_cung_dich_chi_quet_mot_lan(self):
        self.assertEqual(self.tl.drive_thu_muc(self.kho), ['Vung'])
        them, gach, tong, cho = self.tl.quet(self.kho, self.db)
        self.assertEqual((them, gach, tong, cho), (2, 0, 2, 0))
        self.assertEqual(self.tl.quet(self.kho, self.db)[2], 2)

    def test_quet_hong_giua_chung_khong_khoa_so(self):
        cu = self.tl._doc_vao

        def hong(*a, **k):
            raise RuntimeError('hỏng giữa lượt')
        self.tl._doc_vao = hong
        self.addCleanup(setattr, self.tl, '_doc_vao', cu)
        with self.assertRaises(RuntimeError) as cm:      # cm giữ traceback, tức giữ cả khung của quet: kết nối rò sẽ còn sống
            self.tl.quet(self.kho, self.db)
        c = sqlite3.connect(self.db, timeout=0)
        try:
            c.execute('BEGIN IMMEDIATE')                  # sổ còn bị khoá thì dòng này báo 'database is locked'
            c.rollback()
        finally:
            c.close()
        self.assertIsNotNone(cm.exception)
        self.tl._doc_vao = cu
        self.assertEqual(self.tl.quet(self.kho, self.db)[2], 2)

    def test_quet_mot_chen_giua_luot_quet(self):
        """B91: bàn dán link một file vừa kéo về (quet_mot, kết nối khác) trong lúc lượt quét đang đọc file đó: lượt quét chèn trùng,
        vấp UNIQUE(duong) và bỏ cả lượt (server.log 10-11/12)."""
        from unittest import mock
        self.tl.quet(self.kho, self.db)
        rel = os.path.join(self.tl.LUU_TRU, self.tl.DRIVE_GOC, 'Vung', 'An', 'Bien ban.txt')
        viet(os.path.join(self.kho, rel), 'biên bản giao hàng ' * 20)
        doc, da = self.tl.doc_chu, []

        def chen(p):
            if p.endswith('Bien ban.txt') and not da:
                da.append(1)
                self.assertIsNotNone(self.tl.quet_mot(self.kho, self.db, rel))
            return doc(p)
        with mock.patch.object(self.tl, 'doc_chu', chen):
            them, gach, tong, cho = self.tl.quet(self.kho, self.db)
        self.assertEqual(da, [1])
        self.assertEqual((gach, tong, cho), (0, 3, 0))
        self.assertEqual(self.tl.quet(self.kho, self.db)[2], 3)


if __name__ == '__main__':
    unittest.main()
