# -*- coding: utf-8 -*-
"""B108: báo cáo tuần một trang (thienkhu/bao_cao_tuan.py), lập 7 giờ sáng thứ Hai trong phòng website, màn Báo cáo tuần của app."""
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import ghi_an_toan as gat
from thienkhu import bao_cao_tuan as bct
from thienkhu.phong import website as ws

T = lambda *d: time.mktime(d[:6] + (0, 0, -1))      # noqa: E731
THU2 = T(2026, 12, 14, 8, 0, 0, 0)              # thứ Hai 14/12/2026 8 giờ
TRONG = T(2026, 12, 10, 9, 0, 0, 0)            # thứ Năm tuần trước
NGOAI = T(2026, 12, 3, 9, 0, 0, 0)             # tuần trước nữa

NK = {'bai': [{'luc_dang': TRONG, 'tieu_de': 'Phân loại phế liệu', 'kieu': list(bct.reels.KIEU)[0], 'so': {'xem_3s': 300, 'xem_het': 40, 'tuong_tac': 12, 'tin_moi': 2}},
              {'luc_dang': TRONG + 86400, 'tieu_de': 'Bãi cân', 'kieu': list(bct.reels.KIEU)[1], 'so': {'xem_3s': 100, 'xem_het': 10, 'tuong_tac': 1}},
              {'luc_dang': TRONG + 2 * 86400, 'tieu_de': 'Chưa có số', 'so': {}},
              {'luc_dang': NGOAI, 'tieu_de': 'Tuần trước nữa', 'so': {'xem_3s': 9999}}]}
BL = [{'khach_hoi': True, 'luc': TRONG, 'tt': 'moi'}, {'khach_hoi': True, 'luc': TRONG, 'tt': 'da-gui'},
      {'khach_hoi': False, 'luc': TRONG, 'tt': 'moi'}, {'khach_hoi': True, 'luc': NGOAI, 'tt': 'moi'}]
KY = [{'ma': 'web-1', 'luc': TRONG, 'tt': 'ky', 'luc_tt': TRONG + 3600, 'ten': 'Phòng khám A', 'sdt': '0900000000'},
      {'ma': 'web-2', 'luc': TRONG, 'tt': 'bao-gia', 'luc_tt': TRONG + 3600}, {'ma': 'ds-3', 'luc': TRONG, 'tt': 'chua'}]
BANG = {'tu_khoa': [['thu mua phế liệu rạch giá', '8,5', '12,0', 'Lên 3,5 bậc', '120', '4'], ['phế liệu an giang', '30,0', '11,8', 'Xuống 18,2 bậc', '300', '2'],
                    ['hủy hàng phú quốc', '—', '—', 'Chưa đủ số liệu', '0', '0']],
        'trang': [['/blogs/cong-ty-tuyen-dung', '20,0', '22,0', 'Giữ nguyên', '15', '0']], 'hien': 435, 'nhap': 6}
NHOM = [{'tt': 'da-duyet', 'luc_lam': TRONG}, {'tt': 'da-duyet', 'luc_lam': TRONG}, {'tt': 'da-tu-choi', 'luc_lam': TRONG}, {'tt': 'da-duyet', 'luc_lam': NGOAI}]
TRANG = ['/', '/blogs/cong-ty-tuyen-dung', '/blogs/khac']


class Lap(unittest.TestCase):
    def test_so_lieu_tuan_truoc(self):
        b = bct.lap(THU2, NK, BL, KY, BANG, NHOM, TRANG)
        self.assertEqual((b['tu'], b['den']), (T(2026, 12, 7, 0, 0, 0, 0), T(2026, 12, 14, 0, 0, 0, 0)))
        r = b['reel']
        self.assertEqual((r['so'], r['co_so'], r['xem_3s'], r['xem_het'], r['tuong_tac'], r['tin_moi']), (3, 2, 400, 50, 13, 2))
        self.assertEqual(r['tot']['tieu_de'], 'Phân loại phế liệu')
        self.assertEqual(b['khach'], {'fb': 2, 'web': 2, 'hoi': 4, 'cho': 1, 'bao_gia': 1, 'chot': 1})
        self.assertEqual([x['tu_khoa'] for x in b['tu_khoa']], ['phế liệu an giang', 'thu mua phế liệu rạch giá'])     # nhiều lượt hiển thị trước
        self.assertEqual((b['tu_khoa'][0]['vt'], b['tu_khoa'][0]['bac']), (30.0, -18.2))
        self.assertEqual((b['chua_len'], b['tong_tu_khoa']), (1, 3))
        self.assertEqual(b['nhom'], {'duyet': 2, 'tu_choi': 1})
        self.assertEqual(b['tuyen_dung'], [{'duong': '/blogs/cong-ty-tuyen-dung', 'hien': 15, 'nhap': 0}])
        self.assertEqual(len(b['de_xuat']), 3)
        self.assertIn('còn chờ trả lời', b['de_xuat'][0])            # khách chờ là việc gấp nhất
        self.assertTrue(any('phế liệu an giang' in x and 'tụt 18,2' in x for x in b['de_xuat']))
        # không mang tên khách, số điện thoại sang báo cáo
        self.assertNotIn('Phòng khám A', json.dumps(b, ensure_ascii=False))
        self.assertNotIn('0900000000', json.dumps(b))

    def test_khong_co_gi(self):
        b = bct.lap(THU2, {}, [], [], {}, None, [])
        self.assertEqual(b['reel']['so'], 0)
        self.assertIsNone(b['reel']['tot'])
        self.assertIsNone(b['reel']['xem_3s'])
        self.assertIsNone(b['nhom'])
        self.assertFalse(b['gsc'])
        self.assertEqual(len(b['de_xuat']), 3)
        self.assertTrue(any('không có video Reel' in x for x in b['de_xuat']))
        self.assertTrue(any('Search Console' in x for x in b['de_xuat']))
        self.assertTrue(any('chưa có bài tuyển dụng' in x for x in b['de_xuat']))

    def test_den_gio_va_giu(self):
        self.assertFalse(bct.den_gio(T(2026, 12, 14, 6, 59, 0, 0), []))
        self.assertTrue(bct.den_gio(THU2, []))
        self.assertFalse(bct.den_gio(T(2026, 12, 15, 8, 0, 0, 1), []))     # thứ Ba: không lập bù
        b = bct.lap(THU2, {}, [], [], {}, None, [])
        self.assertFalse(bct.den_gio(THU2 + 3600, [b]))
        ds = []
        for i in range(15):
            ds = bct.them(ds, dict(b, den=b['den'] - i * bct.TUAN))
        self.assertEqual(len(ds), bct.GIU)
        self.assertEqual(len(bct.them(ds, dict(b, luc=1))), bct.GIU)         # lập lại cùng tuần: thay, không thêm
        self.assertEqual(bct.them(ds, dict(b, luc=1))[0]['luc'], 1)


class Ve:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class BaoCaoTuanPhongWebsite(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(dir=TMP)
        con = dict(kiem=lambda truoc, now: {}, hen=lambda tt, now: [], lenh=lambda tt: [])     # phần con giả: chỉ số liệu báo cáo cần
        self.w = ws.Website(os.path.join(d, 'web.json'), fb=Ve(_nk=lambda: NK, binh_luan=lambda: BL, nghi=lambda tt, now: 60, **con),
                            ky=Ve(ds=lambda: KY, **con), nhom=Ve(xem=lambda: {'bai': NHOM}, **con))
        self.tep = os.path.join(d, 'bao-cao-tuan.json')
        self.tt = {'gsc': {'tt': 'ok', 'bang': BANG}, 'trang': TRANG}

    def test_lap_ghi_xem(self):
        self.assertEqual(self.w.hen({}, THU2), ['bc_tuan'])
        self.assertTrue({'bc_xem', 'bc_lap'} <= {x[0] for x in self.w.lenh({})})       # trang chỉ gửi được lệnh có trong lenh()
        tron = ws.Website(self.w.tep)        # không Facebook, không khách: không có báo cáo tuần
        self.assertEqual((tron.hen({}, THU2), tron.lenh({})), ([], []))
        with mock.patch.object(ws.time, 'time', return_value=THU2):
            r = self.w.lam('bc_tuan', self.tt)
        self.assertIn('07/12 tới 13/12', r['msg'])
        ds = gat.doc_json(self.tep)[0]
        self.assertEqual(ds[0]['khach']['chot'], 1)
        self.assertEqual(self.w.lam('bc_xem', {})['bc'][0]['den'], ds[0]['den'])
        self.assertEqual(self.w.hen({}, THU2 + 60), [])     # đã lập tuần này
        self.assertEqual(self.w.kiem(None, THU2)['bc_den'], ds[0]['den'])

    def test_gsc_chua_noi_thi_khong_lay_bang(self):
        with mock.patch.object(ws.time, 'time', return_value=THU2):
            self.w.lam('bc_lap', {'gsc': {'tt': 'loi', 'bang': BANG}, 'trang': TRANG})
        self.assertFalse(gat.doc_json(self.tep)[0][0]['gsc'])

    def test_su_kien_va_can_de_y(self):
        w = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'w.json'))
        tt = {'bc_den': 5, 'bc_luc': THU2}
        self.assertIn('Báo cáo tuần mới ở màn Báo cáo tuần trong app.', w.su_kien({'bc_den': 4}, tt, THU2))
        self.assertNotIn('Báo cáo tuần mới ở màn Báo cáo tuần trong app.', w.su_kien({'bc_den': 5}, tt, THU2))
        self.assertIn('bao-cao-tuan', [x['ma'] for x in w.can_de_y(tt, THU2 + 3600)])
        self.assertNotIn('bao-cao-tuan', [x['ma'] for x in w.can_de_y(tt, THU2 + 2 * 86400)])


class ManApp(unittest.TestCase):
    def test_man_co_trong_app(self):
        s = open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8').read()
        self.assertIn("ten:'bao-cao-tuan'", s)
        self.assertIn("['bao-cao-tuan','Báo cáo tuần']", s)
        self.assertNotIn('127.0.0.1', open(os.path.join(HERE, 'src', 'host-moi', 'man', 'bao-cao-tuan.js'), encoding='utf-8').read())


if __name__ == '__main__':
    unittest.main()
