# -*- coding: utf-8 -*-
"""Bàn Việc khi máy chủ tạm vắng (máy chủ khởi động lại sau một lần sập): 10 phút đầu báo "Máy chủ đang khởi động lại" thay cho lời báo lỗi,
tự nối lại không cần bấm gì, nhật ký một dòng mỗi lần đổi.

Chạy riêng: python van-phong/test_server.py test_ban_viec_noi_lai"""
from khung import *  # noqa: F401,F403

NOW = 1_800_000_000.0


class BanViecNoiLai(unittest.TestCase):
    def setUp(self):
        self.nhat = list(giao_dien.NHAT)
        giao_dien.NHAT.clear()
        cu = dict(giao_dien._VANG)
        self.addCleanup(giao_dien._VANG.update, cu)
        giao_dien._VANG.update(ket_noi=None, tu=0.0)
        self.addCleanup(lambda: (giao_dien.NHAT.clear(), giao_dien.NHAT.extend(self.nhat)))

    def test_bang_du_moi_o(self):
        # data-model §5: tuổi bản trạng thái × Syncthing nối / mất / không rõ
        bang = {None: ('cu', 'cu', 'cu'), 0: ('cu', 'tam', 'cu'), 300: ('cu', 'tam', 'cu'), 301: ('cu', 'tam', 'tam'), 600: ('cu', 'tam', 'tam'),
                601: ('cu', 'tam', 'tam'), 720: ('cu', 'tam', 'tam'), 721: ('cu', 'cu', 'cu'), 5000: ('cu', 'cu', 'cu')}
        for tuoi, mong in bang.items():
            for noi_tt, tt in zip(('noi', 'mat', None), mong):
                v = giao_dien.tinh_vang(tuoi, noi_tt, NOW)
                self.assertEqual(v['tt'], tt, (tuoi, noi_tt))
                self.assertEqual(v['tu'], NOW - tuoi if tt == 'tam' else None, (tuoi, noi_tt))
        self.assertEqual(giao_dien.tinh_vang(300.5, None, NOW)['tt'], 'tam')
        self.assertEqual(giao_dien.tinh_vang(720.5, 'mat', NOW)['tt'], 'cu')

    def test_ve_da_ket_noi_ngay_lan_doc_dau_va_nhat_ky_mot_dong_moi_lan_doi(self):
        theo = giao_dien.theo_doi_vang
        self.assertEqual(theo(20, None, NOW)['tt'], 'cu')                 # đang nối: chưa ghi gì (lần đầu chỉ ghi nhận)
        self.assertEqual(list(giao_dien.NHAT), [])
        for i in range(5):                                                # máy chủ sập: bản trạng thái già dần, Syncthing không rõ
            self.assertEqual(theo(400 + 60 * i, None, NOW + 60 * i)['tt'], 'tam')
        self.assertEqual(len(giao_dien.NHAT), 1)
        self.assertIn('Máy chủ vắng từ', giao_dien.NHAT[0][2])
        self.assertIn('tự nối lại', giao_dien.NHAT[0][2])
        v = theo(3, None, NOW + 300)                                      # bản trạng thái mới về: lần đọc đầu là về lối cũ "Đã kết nối"
        self.assertEqual(v, {'tt': 'cu', 'tu': None})
        self.assertEqual(len(giao_dien.NHAT), 2)
        self.assertIn('Đã nối lại máy chủ sau', giao_dien.NHAT[1][2])
        for i in range(3):
            theo(10 + i, 'noi', NOW + 310 + i)
        self.assertEqual(len(giao_dien.NHAT), 2)                          # không ghi lặp mỗi lần đọc
        theo(800, 'mat', NOW + 2000)                                      # quá 12 phút: lối cũ báo lỗi, vẫn chỉ một dòng
        theo(900, 'mat', NOW + 2100)
        self.assertEqual(len(giao_dien.NHAT), 3)
        self.assertEqual([x[1] for x in giao_dien.NHAT], ['tram'] * 3)

    def test_trang_thai_co_vang(self):
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        giao_dien.S.update(thu_muc=os.path.join(TMP, 'noi-lai'), tac_nhan=[], luong=[], bat_dau=time.time(), noi={'tt': 'mat'})
        t = giao_dien.trang_thai_chung()['tram']                          # chưa đăng nhập: không có bản trạng thái, lối cũ
        self.assertEqual(t['vang'], {'tt': 'cu', 'tu': None})

    def test_trang_da_dang_nhap_tam_roi_ve_cu(self):
        # SC-004 phần 1: phiên đã vào hẳn, bản trạng thái máy chủ cũ 400 giây, Syncthing không rõ → tam; bản mới về → lối cũ
        goc = tempfile.mkdtemp(prefix='noi-lai-tk-', dir=TMP)
        self.addCleanup(shutil.rmtree, goc, True)
        tm, chung = os.path.join(goc, 'lam-viec'), os.path.join(goc, 'Chung')
        os.makedirs(tm)
        tt = os.path.join(chung, 'trang-thai.json')
        viet(tt, json.dumps({'staff': [], 'name': 'x', 'org': 'x'}))
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        giao_dien.S.update(thu_muc=tm, chung=chung, tac_nhan=[], luong=[], bat_dau=time.time(), noi={})
        luc = time.time() - 400
        os.utime(tt, (luc, luc))
        v = giao_dien.trang_thai_chung({'quyen': []})['tram']['vang']
        self.assertEqual(v['tt'], 'tam')
        self.assertAlmostEqual(v['tu'], luc, delta=5)
        os.utime(tt, None)                                                # bản trạng thái mới về
        self.assertEqual(giao_dien.trang_thai_chung({'quyen': []})['tram']['vang'], {'tt': 'cu', 'tu': None})
        self.assertEqual([x[2].startswith('Đã nối lại máy chủ') for x in giao_dien.NHAT], [True])   # lần đọc đầu đã vắng: chỉ dòng nối lại

    def test_ban_70_bao_nguoi_dung_thay_gi(self):
        # gộp là phát cho mọi bàn: bản mới phải lớn hơn bản 69 đang chạy (B28), và màn hình cập nhật nói bằng lời thường chuyện máy chủ khởi động lại
        self.assertGreaterEqual(tram.PHIEN_BAN, 70)
        dong = tram.THAY_DOI[70]
        self.assertTrue(any('Máy chủ đang khởi động lại' in d and 'tự nối lại' in d for d in dong), dong)
        self.assertTrue(all(len(d) <= 200 for d in dong))            # Bàn Việc chỉ lấy tối đa 200 ký tự mỗi dòng (GIAO-THUC)
        thap = ' '.join(dong).lower()
        for x in ('syncthing', 'fsync', '.tram', 'json', 'bảo long', 'bao long', 'scrap', 'thiên khu', 'thienkhu'):
            self.assertNotIn(x, thap, 'THAY_DOI[70] có chữ kỹ thuật hay tên viết cứng: %s' % x)

    def test_trang_dung_ra_co_chu_may_chu_dang_khoi_dong_lai(self):
        # Chức năng bản 70 (máy chủ khởi động lại, Bàn Việc tự nối lại) nằm ở giao diện mới (ban-viec.html). B24-7 T084 gỡ hẳn lớp 2 (chế độ
        # Bàn Việc) khỏi trang điều hành, nên index.html KHÔNG còn mang chữ này: còn là lớp cũ quay lại.
        doc = {}
        for ten in ('ban-viec.html', 'index.html'):
            with open(os.path.join(HERE, ten), encoding='utf-8') as f:
                doc[ten] = f.read()
        # B45: trang viết lại nói bằng lời thường, không nhắc "máy chủ": lúc vắng tạm (vang.tt == 'tam') chip trên cùng ghi "Đang kết nối lại…",
        # trang chính và màn Máy này dặn "em tự nối lại"; quá 30 phút mới có một dòng nhờ báo người điều hành. Không còn băng đỏ.
        for c in ("(t.vang||{}).tt!=='tam'", 'Đang kết nối lại…', 'em tự nối lại', 'Chưa kết nối lại được hơn 30 phút rồi'):
            self.assertIn(c, doc['ban-viec.html'], 'ban-viec.html')
        for c in ('Máy chủ đang khởi động lại', 'Đang nối lại', 'bạn không cần bấm gì', 'Đang kết nối lại…', 'em tự nối lại'):
            self.assertNotIn(c, doc['index.html'], 'index.html: lớp Bàn Việc cũ quay lại trang điều hành (B24-7 T084)')
        self.assertNotIn('Máy chủ đang khởi động lại', doc['ban-viec.html'], 'trang Bàn Việc không dùng chữ "máy chủ" (README của src/ban-viec)')
