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


class GiuRender(unittest.TestCase):
    """Vòng giữ Render: mỗi lượt một GET /health, một dòng sổ; lỗi liền 6 lượt thì tự tắt; có cấu hình tắt thì không gọi gì."""
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='b274r-', dir=TMP)
        self.gr = mc.giu_render
        for p in (mock.patch.object(self.gr, 'LOG_DIR', self.d), mock.patch.object(self.gr.time, 'sleep')):
            p.start()
            self.addCleanup(p.stop)

    def so_dong(self):
        with open(os.path.join(self.d, self.gr.GR_SO), encoding='utf-8') as f:
            return [json.loads(x) for x in f]

    def test_thanh_cong_ghi_mot_dong_va_dat_lai_dem(self):
        with mock.patch.object(self.gr._kt, 'song', return_value={'ok': True, 'ms': 120, 'code': 200}) as s:
            self.assertEqual(self.gr.gr_mot_luot('https://x.example', 3), 0)
        s.assert_called_once_with('https://x.example/health', self.gr.GR_HET_GIO)
        d = self.so_dong()
        self.assertEqual((len(d), d[0]['ok'], d[0]['ma'], d[0]['loi_lien']), (1, True, 200, 0))

    def test_loi_lien_6_luot_thi_tu_tat(self):
        with mock.patch.object(self.gr._kt, 'song', return_value={'ok': False, 'ms': 5, 'code': None}) as s:
            self.gr.gr_loop('https://x.example', 1)
        self.assertEqual(s.call_count, self.gr.GR_TAT_SAU)
        d = self.so_dong()
        self.assertEqual((len(d), d[-1].get('tu_tat')), (self.gr.GR_TAT_SAU + 1, True))

    def test_chua_cau_hinh_thi_khong_goi(self):
        with mock.patch.object(self.gr._kt, 'song') as s:
            self.gr.gr_loop('', 1)
        s.assert_not_called()

    def test_so_qua_lon_thi_cat_con_300_dong(self):
        p = os.path.join(self.d, self.gr.GR_SO)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(''.join(json.dumps({'luc': i, 'x': 'y' * 100}) + '\n' for i in range(1000)))
        self.gr.gr_ghi({'ok': True})
        d = self.so_dong()
        self.assertEqual((len(d), d[0]['luc'], d[-1]['ok']), (self.gr.GR_GIU + 1, 700, True))


class NenSuKienCu(unittest.TestCase):
    def test_chi_nen_thang_cu_va_giu_noi_dung(self):
        import gzip
        d = tempfile.mkdtemp(prefix='b274n-', dir=TMP)
        ten = ('su-kien-2026-10.jsonl', 'su-kien-2026-11.jsonl', 'su-kien-2026-12.jsonl', 'su-kien-2027-01.jsonl')
        for t in ten:
            with open(os.path.join(d, t), 'wb') as f:
                f.write(('{"id": 1, "text": "%s"}' % t).encode('utf-8') + bytes([10]))
        with mock.patch.object(mc.nen, 'LOG_DIR', d):
            self.assertEqual(mc.nen.nen_su_kien_cu(), 2)
            self.assertEqual(mc.nen.nen_su_kien_cu(), 0)                   # lần hai không còn gì để nén
        self.assertEqual(sorted(os.listdir(d)), ['su-kien-2026-10.jsonl.gz', 'su-kien-2026-11.jsonl.gz', 'su-kien-2026-12.jsonl', 'su-kien-2027-01.jsonl'])
        with gzip.open(os.path.join(d, 'su-kien-2026-10.jsonl.gz'), 'rb') as f:
            self.assertIn(b'su-kien-2026-10.jsonl', f.read())


class ThuTuKhoiDong(unittest.TestCase):
    """Máy sập rồi lính canh dựng lại server.py: nạp lại sự kiện trước khi chạy vòng nền nào; bộ lọc Syncthing và nhịp tim lên trước
    các vòng khác; vòng giữ Render đứng sau bộ lọc Syncthing (và tự chờ 60 giây)."""
    def test_nap_truoc_vong_va_vong_dung_thu_tu(self):
        with open(os.path.join(HERE, 'server.py'), encoding='utf-8') as f:
            dong = f.read().split(chr(10))

        def dau(mau):
            return next(i for i, x in enumerate(dong) if x.strip().startswith(mau))
        self.assertLess(dau("nap('restore_events'"), dau('vong.chay('))       # nạp lại sự kiện trước mọi vòng nền
        ten = [dau("vong.chay('%s'" % t) for t in ('nhip', 'stignore', 'scan')]
        self.assertEqual(ten, sorted(ten))
        self.assertLess(dau("vong.chay('stignore'"), dau("vong.chay('giu_render'"))
        self.assertLess(dau("nap('restore_events'"), dau("nap('nen_su_kien_cu'"))


if __name__ == '__main__':
    unittest.main()
