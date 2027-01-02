# -*- coding: utf-8 -*-
"""B274: tối ưu máy chủ. Sổ lượt cập nhật vẫn cắt gọn và vẫn nối dòng mới (trước đây cắt gọn hỏng là sổ đứng), thay tệp thử lại giãn cách."""
import json
import os
import tempfile
from unittest import mock

from khung import *  # noqa: F401,F403

from thienkhu import ghi_an_toan as gat  # noqa: E402

CN = mc.cap_nhat


class SoLuotCatGon(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='b274-', dir=TMP)
        self.p = os.path.join(self.d, CN.SO_LUOT)
        with open(self.p, 'w', encoding='utf-8') as f:
            for i in range(2500):
                f.write(json.dumps({'luc': i, 'ly': 'x' * 230}) + '\n')     # ~600 KB, quá 512 KB
        p = mock.patch.object(CN, 'LOG_DIR', self.d)
        p.start()
        self.addCleanup(p.stop)

    def doc(self):
        with open(self.p, encoding='utf-8') as f:
            return [json.loads(x) for x in f]

    def test_qua_512kb_thi_giu_1000_dong_cuoi_va_noi_dong_moi(self):
        CN.ghi_luot(kq='thu')
        ds = self.doc()
        self.assertEqual(len(ds), 1001)
        self.assertEqual((ds[0]['luc'], ds[-1]['kq']), (1500, 'thu'))

    def test_cat_gon_loi_thi_van_noi_dong_moi(self):
        with mock.patch.object(gat, 'ghi_de', side_effect=PermissionError(5, 'Access is denied')), mock.patch.object(CN, 'logerr'):
            CN.ghi_luot(kq='thu')
        ds = self.doc()
        self.assertEqual((len(ds), ds[-1]['kq']), (2501, 'thu'))            # không mất lượt dù cắt gọn hỏng


class ThayThuLaiGianCach(unittest.TestCase):
    def test_nghi_tang_dan_roi_thanh_cong(self):
        d = tempfile.mkdtemp(prefix='b274g-', dir=TMP)
        p = os.path.join(d, 'a.json')
        that, lan = os.replace, []

        def thay(a, b):
            lan.append(1)
            if len(lan) < 4:
                raise PermissionError(5, 'đang bị giữ')
            return that(a, b)
        nghi = []
        with mock.patch('os.replace', thay), mock.patch('time.sleep', nghi.append):
            gat.ghi_de(p, b'{"a": 1}')
        self.assertEqual([round(x, 2) for x in nghi], [0.1, 0.2, 0.4])
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'{"a": 1}')


if __name__ == '__main__':
    unittest.main()
