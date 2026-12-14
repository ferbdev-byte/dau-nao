# -*- coding: utf-8 -*-
"""B102: nạp đợt cơ sở y tế theo lịch tuần (đúng luồng thêm tay của B100: lọc trùng, tối đa 50, Chưa liên hệ), mục Cần để ý nhắc khu đến lượt,
ba mẫu tin (chào, nhắc sau một tuần, sau báo giá) không giá, không giấy phép, không dọa thanh tra. Sổ nằm trong thư mục tạm."""
import subprocess

from khung import *  # noqa: F401,F403
from thienkhu import khach_y_te as ky
from thienkhu.phong import khach_y_te as pky

NOW = 1797300000.0          # 14/12/2026, trước tuần đầu của lịch
DONG = ['Nha khoa Số %d | Nha khoa | %d Nguyễn Trung Trực, Rạch Giá | 0297 386 %04d | https://www.facebook.com/nhakhoa%d' % (i, i, i, i) for i in range(60)]


def so_moi():
    d = tempfile.mkdtemp()
    return pky.KhachYTe(os.path.join(d, 'khach-y-te.json')), d


class LichTuanB102(unittest.TestCase):
    def test_khu_theo_tuan(self):
        self.assertEqual(ky.khu_tuan(NOW), ky.KHU_DAU)
        self.assertEqual(ky.khu_tuan(ky.TUAN_DAU), 'Long Xuyên')
        self.assertEqual(ky.khu_tuan(ky.TUAN_DAU + ky.TUAN + 5), 'Châu Đốc')
        self.assertEqual(ky.khu_tuan(ky.TUAN_DAU + len(ky.LICH_KHU) * ky.TUAN), 'Long Xuyên')     # hết vòng thì quay lại
        l = ky.lich(NOW)
        self.assertEqual([x['khu'] for x in l[:3]], [ky.KHU_DAU, 'Long Xuyên', 'Châu Đốc'])
        self.assertEqual(len(l), 6)
        self.assertEqual(ky.lich(ky.TUAN_DAU + 3 * 86400)[0], {'khu': 'Long Xuyên', 'tu': ky.TUAN_DAU})

    def test_tu_nap(self):
        ds, loi = ky.tu_nap('# ghi chú\n\n' + DONG[0] + '\n' + DONG[1] + '\nPhòng khám X | Khác | | | http://x.vn', NOW)
        self.assertEqual(len(ds), 2)
        self.assertEqual(len({c['ma'] for c in ds}), 2)
        self.assertEqual(ds[0]['nguon'], 'Facebook')
        self.assertEqual(ds[0]['sdt'], '02973860000')
        self.assertEqual([i for i, _ in loi], [5])


class NapDotB102(unittest.TestCase):
    def test_nap_loc_trung_toi_da_chua_lien_he(self):
        k, _ = so_moi()
        n, loi = k.nap('\n'.join(DONG), ky.KHU_DAU, NOW)
        self.assertEqual((n, loi), (ky.DOT, []))
        x = k.xem()
        self.assertEqual({c['tt'] for c in x['ds']}, {'chua'})
        self.assertEqual({c['khu'] for c in x['ds']}, {ky.KHU_DAU})
        self.assertEqual(x['nap'], {ky.KHU_DAU: NOW})
        self.assertEqual(k.nap('\n'.join(DONG[:50]), ky.KHU_DAU, NOW + 1)[0], 0)        # nạp lại: trùng hết
        self.assertEqual(k.nap('\n'.join(DONG), ky.KHU_DAU, NOW + 2)[0], 10)
        self.assertEqual(k.nap(DONG[0], '../khac', NOW)[0], 0)

    def test_nhac_khu_den_luot_trong_can_de_y(self):
        k, _ = so_moi()
        t = ky.TUAN_DAU + 3600
        tt = k.kiem(None, t)
        self.assertEqual((tt['khu'], tt['nap_tuan']), ('Long Xuyên', False))
        c = [x for x in k.can_de_y(tt, t) if x['ma'] == 'khach-y-te-nap-tuan']
        self.assertEqual(len(c), 1)
        self.assertIn('Long Xuyên', c[0]['text'])
        k.nap(DONG[0], 'Long Xuyên', t)
        tt = k.kiem(None, t)
        self.assertTrue(tt['nap_tuan'])
        self.assertNotIn('khach-y-te-nap-tuan', [x['ma'] for x in k.can_de_y(tt, t)])
        for v in tt.values():                       # trạng thái lên trang: không tên, không số điện thoại
            self.assertNotIn('Nha khoa Số', str(v))

    def test_cong_cu_nap(self):
        k, d = so_moi()
        tep = os.path.join(d, 'ds.txt')
        with open(tep, 'w', encoding='utf-8') as f:
            f.write('\n'.join(DONG[:3]))
        cc = os.path.join(GOC, 'cong-cu', 'nap-khach-y-te.py')
        r = subprocess.run([sys.executable, cc, tep, '--khu', ky.KHU_DAU, '--so', k.tep], capture_output=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Đã thêm 3', r.stdout)
        self.assertEqual(len(k.xem()['ds']), 3)


class MauTinB102(unittest.TestCase):
    def test_ba_mau_khong_gia_khong_doa(self):
        m = ky.mau_tin({'ten': 'Nha khoa Ánh Dương'}, 'Công ty ví dụ', '0876789252', 'https://vi-du.test/x')
        for k in ('zalo', 'nhac', 'sau_bao_gia'):
            self.assertIn('Nha khoa Ánh Dương', m[k])
            self.assertIn('0876789252', m[k])
        self.assertIn('Tuần trước', m['nhac'])
        self.assertIn('đã gửi báo giá', m['sau_bao_gia'])
        chu = ' '.join(m.values()).lower()
        for khong in ('giấy phép', 'chứng nhận', 'phạt', 'thanh tra', 'xử lý vi phạm', 'vnđ'):
            self.assertNotIn(khong, chu)
        self.assertNotRegex(chu, r'\d\s*(?:đ\b|đồng|nghìn|triệu|k\b)')


if __name__ == '__main__':
    unittest.main()
