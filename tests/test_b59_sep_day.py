# -*- coding: utf-8 -*-
"""B59 phần 2: người duyệt (An) bỏ file rồi chọn đưa vào kho công ty hay gửi cho bàn khác (Binh); Binh xem trước, báo đã xem, đã làm,
nhờ chia sẻ thư mục; An thu hồi. Chạy mã thật của cả hai phía (tram/ho_so.py ghi phiếu, may_chu/sep_day.py xét) với thư mục tạm."""
from khung import *  # noqa: F401,F403
from thienkhu import sep_day as sd_quy, phien_ban  # noqa: E402
import test_duyet  # noqa: E402
import ho_so  # noqa: E402

LAM = test_duyet.LAM
TEN = 'TB_LichNghi_2026-12-04.txt'


class SepDay(test_duyet.NenDuyet):
    def setUp(self):
        super().setUp()
        self.conf['nguoi_duyet'] = ['An']
        self.id_s = 'B59sepSSSS%d' % id(self)
        self.dr_s = '%s/An/1_DangLam/%s' % (LAM, TEN)
        self.tep(self.dr_s, 'THÔNG BÁO LỊCH NGHỈ\nNghỉ từ 30/12\n')
        phien_ban.ghi(KHO, {self.id_s: (self.rel(self.dr_s), self.dr_s)}, self.now)
        self.ngan['An']['tep'].append({'ma': self.id_s, 'ten': TEN, 'ngan': 'lam', 'tu': self.now})
        self.nha_a, self.nha_b = os.path.join(KHO, 'Nhan-vien', 'An'), os.path.join(KHO, 'Nhan-vien', 'Binh')
        self.cu_sd = (mc.sep_day.SD_FILE, mc.ban.tdk_chan)
        mc.sep_day.SD_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'sep-day.json')       # sổ riêng mỗi bài
        mc.ban.tdk_chan = lambda: set()
        mc.sep_day.SD_GHI.clear()
        self.t = self.now

    def tearDown(self):
        mc.sep_day.SD_FILE, mc.ban.tdk_chan = self.cu_sd
        super().tearDown()

    def tick(self, buoc=1):
        self.t += buoc
        mc.sep_day.SD_GHI.clear()
        mc.sep_day.sd_tick(self.t)

    def tra(self, nha, ma):
        return (ho_so.doc_sep_day(nha) or {}).get('tra', {}).get(ma)

    def test_gui_xem_lam_nho_roi_thu_hoi(self):
        self.tick()
        a = ho_so.doc_sep_day(self.nha_a)
        self.assertTrue(a['sep'])
        self.assertIn('Binh', a['ban'])
        self.assertNotIn('An', a['ban'])                                     # không gửi cho chính mình
        b = ho_so.doc_sep_day(self.nha_b)
        self.assertFalse(b and b['sep'])
        ma = ho_so.gui_sep_day(self.nha_a, {'lenh': 'gui', 'ten': TEN, 'den': ['Binh'], 'viec': 'Đọc và   báo lại', 'han': '2026-12-10'}, self.t)
        self.tick()
        self.assertEqual(self.tra(self.nha_a, ma)['tt'], 'nhan')
        b = ho_so.doc_sep_day(self.nha_b)
        self.assertEqual(len(b['nhan']), 1)
        x = b['nhan'][0]
        self.assertEqual((x['ten'], x['tu'], x['viec'], x['han'], x['tep']), (TEN, 'An', 'Đọc và báo lại', '2026-12-10', self.id_s))
        self.assertEqual(x['xem'], ['THÔNG BÁO LỊCH NGHỈ', 'Nghỉ từ 30/12'])        # xem trước từ bản chép trên máy chủ
        self.assertEqual((x['da_xem'], x['da_lam'], x['nho']), (0, 0, 0))
        self.assertEqual(ho_so.doc_sep_day(self.nha_a)['gui'][0]['tt'], [{'ban': 'Binh', 'xem': 0, 'lam': 0, 'nho': 0}])
        dau = self.t + 1
        for q in ('xem', 'lam', 'nho', 'xem'):
            ho_so.gui_sep_day(self.nha_b, {'lenh': q, 'goc': x['ma']}, self.t)
            self.tick()
        tt = ho_so.doc_sep_day(self.nha_a)['gui'][0]['tt'][0]
        self.assertTrue(tt['xem'] and tt['lam'] and tt['nho'])
        self.assertEqual(tt['xem'], dau)                                     # giữ lần xem đầu
        with self.assertRaises(ValueError):
            ho_so.gui_sep_day(self.nha_b, {'lenh': 'thu', 'goc': x['ma']}, self.t)      # bàn không phải người duyệt không thu hồi
        ho_so.gui_sep_day(self.nha_a, {'lenh': 'thu', 'goc': x['ma']}, self.t)
        self.tick()
        self.assertEqual(ho_so.doc_sep_day(self.nha_b)['nhan'], [])          # thu hồi: Binh không còn thấy
        self.assertTrue(ho_so.doc_sep_day(self.nha_a)['gui'][0]['thu'])
        with self.assertRaises(ValueError):
            ho_so.gui_sep_day(self.nha_b, {'lenh': 'lam', 'goc': x['ma']}, self.t)
        with open(mc.sep_day.SD_FILE, encoding='utf-8') as f:
            so = json.load(f)
        self.assertEqual(so['gui'][x['ma']]['den'], ['Binh'])                # máy chủ giữ sổ lần gửi và thu hồi

    def test_dua_vao_kho_roi_bo_khoi_kho(self):
        self.tick()
        ma = ho_so.gui_sep_day(self.nha_a, {'lenh': 'kho', 'ten': TEN}, self.t)
        self.tick()
        self.assertEqual(self.tra(self.nha_a, ma)['tt'], 'nhan')
        s = phien_ban.doc(KHO)['tep'][self.id_s]
        self.assertEqual(phien_ban.hieu_luc(s)['n'], 1)                      # bản hiệu lực: người duyệt đã duyệt
        self.assertEqual(phien_ban.ket_qua(s)['ai'], 'An')
        mc.duyet.DV_NHO['luc'] = 0
        self.assertIn((TEN, 'An', 'duyet'), [(x['ten'], x['ai'], x['q']) for x in mc.duyet.dv_nk(self.t)])
        k = ho_so.doc_sep_day(self.nha_a)['kho']
        self.assertEqual([(x['ma'], x['thu']) for x in k], [(ma, 0)])
        ho_so.gui_sep_day(self.nha_a, {'lenh': 'thu', 'goc': ma}, self.t)
        self.tick()
        s = phien_ban.doc(KHO)['tep'][self.id_s]
        self.assertIsNone(phien_ban.hieu_luc(s))                             # bỏ khỏi kho: không còn bản đã duyệt
        mc.duyet.DV_NHO['luc'] = 0
        self.assertIn((TEN, 'thu'), [(x['ten'], x['q']) for x in mc.duyet.dv_nk(self.t)])      # nhật ký duyệt ghi lần thu hồi
        self.assertTrue(ho_so.doc_sep_day(self.nha_a)['kho'][0]['thu'])

    def test_ban_khong_quyen_va_phieu_gia(self):
        self.tick()
        with self.assertRaises(ValueError):
            ho_so.gui_sep_day(self.nha_b, {'lenh': 'kho', 'ten': TEN}, self.t)   # Bàn Việc của bàn thường từ chối ngay
        d = os.path.join(self.nha_b, '_hop-thu', 'sep-day')
        os.makedirs(d, exist_ok=True)
        gia = [('sd-20261204-100000-001', {'lenh': 'gui', 'ten': 'HD_KhachA_2026-11-20.txt', 'den': ['An']}),     # bàn thường tự gửi
               ('sd-20261204-100000-002', {'lenh': 'kho', 'tep': self.id_b}),
               ('sd-20261204-100000-003', {'lenh': 'xem', 'goc': 'sd-20261204-090000-001'}),                   # lần gửi không có
               ('sd-20261204-100000-004', {'lenh': 'xoa'})]
        for ma, j in gia:
            with open(os.path.join(d, ma + '.json'), 'w', encoding='utf-8') as f:
                json.dump(dict(j, ma=ma), f)
        with open(os.path.join(d, 'sd-20261204-100000-005.json'), 'w', encoding='utf-8') as f:
            json.dump({'ma': 'sd-khac', 'lenh': 'xem'}, f)                   # tên tệp khác mã
        self.tick()
        b = ho_so.doc_sep_day(self.nha_b)
        self.assertEqual({k: v['tt'] for k, v in b['tra'].items()}, {'sd-20261204-100000-00%d' % i: 'khong' for i in range(1, 6)})
        with open(mc.sep_day.SD_FILE, encoding='utf-8') as f:
            so = json.load(f)
        self.assertEqual((so['gui'], so['kho']), ({}, {}))
        self.assertIsNone(phien_ban.hieu_luc(phien_ban.doc(KHO)['tep'][self.id_b]))
        self.assertEqual((b['sep'], b['ban']), (False, []))                  # bàn thường không nhận danh sách bàn

    def test_cho_file_ve_roi_qua_han(self):
        self.tick()
        moi = 'TB_Moi_2026-12-04.txt'
        ma = ho_so.gui_sep_day(self.nha_a, {'lenh': 'gui', 'ten': moi, 'den': ['Binh', 'An', 'KhongCo']}, self.t)
        self.tick()
        self.assertEqual(self.tra(self.nha_a, ma)['tt'], 'cho')               # máy chủ chưa thấy file: chờ, không báo lỗi
        dr = '%s/An/1_DangLam/%s' % (LAM, moi)
        self.tep(dr, 'mới\n')
        id_m = 'B59moiMMMM%d' % id(self)
        phien_ban.ghi(KHO, {id_m: (self.rel(dr), dr)}, self.t)
        self.ngan['An']['tep'].append({'ma': id_m, 'ten': moi, 'ngan': 'lam', 'tu': self.t})
        self.tick()
        self.assertEqual(self.tra(self.nha_a, ma)['tt'], 'nhan')
        g = ho_so.doc_sep_day(self.nha_a)['gui'][0]
        self.assertEqual(g['den'], ['Binh'])                                 # bàn không có và chính mình bị bỏ
        ma2 = ho_so.gui_sep_day(self.nha_a, {'lenh': 'kho', 'ten': 'ChuaBaoGio.txt'}, self.t)
        self.tick()
        self.assertEqual(self.tra(self.nha_a, ma2)['tt'], 'cho')
        self.tick(sd_quy.CHO_TOI_DA + 5)
        self.assertEqual(self.tra(self.nha_a, ma2)['tt'], 'khong')

    def test_doc_phieu(self):
        m = 'sd-20261204-100000-001'
        ok = sd_quy.doc_phieu({'ma': m, 'lenh': 'gui', 'tep': self.id_s, 'den': ['Binh', 'Binh '], 'viec': '', 'han': ''}, m)
        self.assertEqual(ok['den'], ['Binh'])
        for j in ({'lenh': 'gui', 'tep': self.id_s, 'den': []}, {'lenh': 'gui', 'tep': self.id_s, 'den': ['B'] * 21},
                  {'lenh': 'gui', 'tep': self.id_s, 'den': ['Binh'], 'han': '2026-13-40'}, {'lenh': 'gui', 'tep': self.id_s, 'den': ['Binh'], 'viec': 'x' * 501},
                  {'lenh': 'kho', 'ten': '..\\a.txt'}, {'lenh': 'kho'}, {'lenh': 'thu', 'goc': '../x'}, {'lenh': 'lam'}):
            self.assertIsInstance(sd_quy.doc_phieu(dict(j, ma=m), m), str, j)
        self.assertIsInstance(sd_quy.doc_phieu({'ma': 'sd-x', 'lenh': 'xem', 'goc': m}, m), str)
        self.assertIsNone(sd_quy.ma_tu_ten('x.json'))


class SepDayTrang(unittest.TestCase):
    """Trang Bàn Việc: khối chọn của người duyệt khi bỏ file, khối file được gửi ở Việc của tôi, khối Bạn đã gửi ở màn Duyệt; cổng mới trong CONG
    của trang, và Bàn Việc biết hai tệp mới của hộp thư trên kênh bàn."""

    def test_trang(self):
        src = os.path.join(HERE, 'src', 'ban-viec')

        def doc(*p):
            with open(os.path.join(src, *p), encoding='utf-8') as f:
                return f.read()
        self.assertIn("'sep-day'", doc('api.js'))
        c = doc('man', 'chinh.js')
        for chu in ('Chỉ mình tôi', 'Đã duyệt, đưa vào kho công ty', 'Gửi cho người khác', 'id="c-sd-o" hidden', 'o.hidden=!la'):
            self.assertIn(chu, c)
        v = doc('man', 'viec.js')
        for chu in ('File được gửi cho bạn', 'Mở trên Drive', 'Nhờ sếp chia sẻ thư mục', 'Đã làm xong'):
            self.assertIn(chu, v)
        d = doc('man', 'duyet.js')
        self.assertIn('Bạn đã gửi', d)
        self.assertIn("'sd-thu'", d)
        import kenh
        self.assertIn('sep-day.json', kenh.HOP_H)
        self.assertIn('sep-day', kenh.HOP_B)


if __name__ == '__main__':
    unittest.main()
