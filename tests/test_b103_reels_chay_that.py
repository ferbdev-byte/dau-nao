"""B103: chạy thật luồng video Reel. Bài ảnh còn chờ đăng thì làm lại thành video (giữ giờ, giữ chủ đề), lịch mỗi ngày một video soạn trước
7 ngày (2 kiến thức : 1 vui, không lặp), và một lượt thử tải video lên dạng nháp không công khai rồi xoá ngay."""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_b101_reels as b101                      # noqa: E402
from test_b101_reels import fbm, b95                # noqa: E402

LY_ANH = 'Bài page phải là video Reel. Máy chủ đang làm lại bài này thành video.'


def bai_anh(p, cho_luc, ma='f1797188406377'):
    """Bài ảnh đã soạn từ trước khi page chuyển sang video (như bài 15/12)."""
    so = p._doc()
    so['bai'].append({'ma': ma, 'tt': 'nhap', 'cho_luc': cho_luc, 'luc': time.time() - 3600, 'giong': 'A', 'tru_cot': 'dich-vu',
                      'chu_de': 'tieu-huy-ho-so', 'de_tai': 'tiêu hủy hồ sơ, tài liệu dạng giấy', 'tieu_de': 'Hồ Sơ Giấy Hết Hạn',
                      'chu': 'Hồ Sơ Giấy Hết Hạn\n\nBài ảnh cũ.', 'anh': {'tep': 'cu.png', 'ai': False}, 'kiem': [], 'sua': 0, 'anh_lan': 0})
    p._ghi(so)
    return ma


class DoiBaiAnhThanhVideo(unittest.TestCase):
    def test_bai_anh_cho_dang_lam_lai_thanh_video_giu_gio_va_chu_de(self):
        p, g, goi, the, d = b101.reel_moi()
        now = time.time()
        p.kiem(None, now)
        gio = now + 13 * 3600
        ma = bai_anh(p, gio)
        self.assertIn(LY_ANH, p._kiem(p._doc(), b101.bai(p, ma), now))
        self.assertTrue(p.kiem({}, now)['soan'])                 # vòng của phòng gọi fb_soan_hen; soan() đổi bài ảnh trước
        r = p.lam('fb_soan_hen', {})
        self.assertIn('Đã làm lại thành video', r.get('msg', ''), r)
        b101.cho_dung(p)
        b = b101.bai(p, ma)
        self.assertEqual((b['tt'], b['media'], b['cho_luc'], b['video']['tt'], b['doi_lan']), ('nhap', 'video', gio, 'xong', 1))
        self.assertEqual((b['kich_ban']['chu_de'], b['kich_ban']['loai'], b['tru_cot']), ('tieu-huy-ho-so', 'kien-thuc', 'kien-thuc'))
        self.assertEqual(len([x for x in p._doc()['bai'] if x['cho_luc'] == gio]), 1)      # cùng bài, không thêm bài thứ hai cho giờ đó
        self.assertEqual(b['kiem'], [], b['kiem'])
        self.assertIn('Kiểu kể:', goi[0])
        self.assertEqual(the, [])
        self.assertEqual(b101.nk_cua(d)['bai'][0]['ma'], ma)

    def test_doi_hong_thi_thu_toi_da_ba_lan_va_bai_anh_khong_len(self):
        p, g, goi, _, _ = b101.reel_moi(tra=lambda loi: 'không phải JSON')
        now = time.time()
        p.kiem(None, now)
        ma = bai_anh(p, now + 13 * 3600)
        for _ in range(5):
            p.soan(now, tay=False)
        self.assertEqual(b101.bai(p, ma)['doi_lan'], 3)
        self.assertEqual(sum('Kiểu kể:' in x for x in goi[:3]), 3)
        self.assertNotEqual(b101.bai(p, ma).get('media'), 'video')
        self.assertIn(LY_ANH, p._kiem(p._doc(), b101.bai(p, ma), now))      # cổng kiểm chặn: bài ảnh không lên page

    def test_page_anh_khong_doi(self):
        p, _, _, _, _ = b101.reel_moi()
        p.media = 'anh'
        p.kiem(None, time.time())
        ma = bai_anh(p, time.time() + 13 * 3600)
        self.assertIsNone(p._can_doi(p._doc(), time.time()))
        self.assertNotIn(LY_ANH, p._kiem(p._doc(), b101.bai(p, ma), time.time()))


class LichMoiNgay(unittest.TestCase):
    def test_bay_ngay_bay_video_dung_luat(self):
        p, g, goi, _, d = b101.reel_moi()
        now = time.time()
        p.kiem(None, now)
        luot = [x['luc'] for x in p.cac_luot(p._doc(), now) if now < x['luc'] <= now + fbm.REEL_TRUOC]
        self.assertEqual(p.nghi(p.kiem({}, now), now), 60)                                       # còn lượt cần soạn: quay lại sau một phút
        self.assertEqual(len(luot), 7)
        self.assertEqual(len({time.strftime('%Y%m%d', time.localtime(x)) for x in luot}), 7)       # mỗi ngày một lượt
        self.assertEqual(len({time.strftime('%H:%M', time.localtime(x)) for x in luot}), 1)
        for _ in range(7):
            r = p.lam('fb_soan_hen', {})
            self.assertIn('Đã soạn', r.get('msg', ''), r)
        self.assertIn('error', p.lam('fb_soan_hen', {}))                                          # đủ 7 ngày: thôi
        self.assertEqual(p.kiem({}, time.time())['soan'], 0)
        self.assertGreater(p.nghi(p.kiem({}, time.time()), time.time()), 60)
        b101.cho_dung(p)
        so = p._doc()
        self.assertEqual(sorted(b['cho_luc'] for b in so['bai']), sorted(luot))
        self.assertTrue(all(b['tt'] == 'nhap' and b['video']['tt'] == 'xong' for b in so['bai']))
        nk = b101.nk_cua(d)['bai']
        self.assertEqual([b['loai'] for b in nk], ['kien-thuc', 'kien-thuc', 'vui'] * 2 + ['kien-thuc'])
        self.assertEqual(len({b['chu_de'] for b in nk}), 7)
        for a, b in zip(nk, nk[1:]):
            self.assertNotEqual(a['kieu'], b['kieu'])
        x = p.xem({})
        self.assertEqual((len(x['lich']), x['gioi_han']['tuan'], x['video']), (7, 7, True))

    def test_bay_bai_mot_tuan_duoc_dang(self):
        p, _, _, _, _ = b101.reel_moi()
        t0 = fbm.ttg.dau_tuan(time.time()) + 8 * 3600
        da = [{'luc_dang': t0 + i * 86400} for i in range(6)]
        self.assertTrue(fbm.ttg.duoc_dang(t0 + 6 * 86400 + 60, da, p._tuan())[0])
        self.assertFalse(fbm.ttg.duoc_dang(t0 + 6 * 86400 + 60, da)[0])                         # bài ảnh vẫn 4 bài một tuần


class ThuTaiNhap(unittest.TestCase):
    def test_thu_mot_lan_dang_reel_nhap_roi_xoa(self):
        p, g, _, _, _ = b101.reel_moi()
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        b101.cho_dung(p)
        st = [x for x in g.goi_ds if x[1].endswith('/video_reels')]
        self.assertEqual([(x[3]['upload_phase'], x[3].get('video_state')) for x in st], [('start', None), ('finish', 'DRAFT')])
        self.assertIn(('DELETE', '/777'), [x[:2] for x in g.goi_ds])
        t = p._doc()['thu_tai']
        self.assertEqual((t['kq'], t['kieu'], t['xoa'], t['lan']), ('ok', 'reel', True, 1))
        self.assertEqual(b101.bai(p)['tt'], 'nhap')                                               # bài thật vẫn chờ giờ
        self.assertEqual(p.xem({})['thu_tai']['kq'], 'ok')
        p.soan(time.time(), tay=True)
        b101.cho_dung(p)
        self.assertEqual(len([x for x in g.goi_ds if x[1].endswith('/video_reels')]), 2)        # đã thử được: không thử lại

    def test_reel_bi_tu_choi_thi_thu_video_khong_dang(self):
        g = b101.GraphReel()
        g.loi[('POST', '/%s/video_reels' % b95.PAGE)] = fbm.LoiFB('Reels chưa mở cho page này', 100)
        p, g, _, _, _ = b101.reel_moi(graph=g)
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        b101.cho_dung(p)
        v = [x for x in g.goi_ds if x[1].endswith('/videos')]
        self.assertEqual([x[3]['published'] for x in v], ['false'])
        self.assertEqual(p._doc()['thu_tai']['kieu'], 'video')
        self.assertIn(('DELETE', '/888'), [x[:2] for x in g.goi_ds])

    def test_nhap_bi_tu_choi_o_buoc_cuoi_thi_xoa_ban_do_va_thu_video(self):
        class KhongNhap(b101.GraphReel):
            def goi(self, ma, duong, tham=None, phuong='GET', truong=None, tep=None):
                if duong.endswith('/video_reels') and (truong or {}).get('video_state') == 'DRAFT':
                    self.goi_ds.append((phuong, duong, ma, truong, tep))
                    raise fbm.LoiFB('video_state không hợp lệ', 100)
                return b101.GraphReel.goi(self, ma, duong, tham, phuong, truong, tep)
        p, g, _, _, _ = b101.reel_moi(graph=KhongNhap())
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        b101.cho_dung(p)
        xoa = [x[:2] for x in g.goi_ds if x[0] == 'DELETE']
        self.assertEqual(xoa, [('DELETE', '/777'), ('DELETE', '/888')])                          # bản Reel dở và bản video thử đều xoá
        self.assertEqual([x[3]['published'] for x in g.goi_ds if x[1].endswith('/videos')], ['false'])
        self.assertEqual((p._doc()['thu_tai']['kq'], p._doc()['thu_tai']['kieu']), ('ok', 'video'))

    def test_thu_hong_ghi_tung_buoc_moi_gio_mot_lan_toi_da_ba_lan_ma_moi_thi_thu_lai(self):
        g = b101.GraphReel()
        g.loi[('POST', '/%s/video_reels' % b95.PAGE)] = fbm.LoiFB('Thiếu quyền', 100)
        g.loi[('POST', '/%s/videos' % b95.PAGE)] = fbm.LoiFB('Cannot call API for app 1 on behalf of user 2', 200)
        p, g, _, _, _ = b101.reel_moi(graph=g)
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        b101.cho_dung(p)
        dem = lambda: len([x for x in g.goi_ds if x[1].endswith('/videos')])
        t = p._doc()['thu_tai']
        self.assertEqual((t['kq'], t['lan'], dem()), ('loi', 1, 1))
        self.assertEqual(t['ly'], 'Reel: Thiếu quyền (mã lỗi 100). Video thường: Cannot call API for app 1 on behalf of user 2 (mã lỗi 200).')
        p.kiem({}, time.time())                                                    # chưa tới một giờ: không thử lại
        b101.cho_dung(p)
        self.assertEqual(dem(), 1)

        def lui_gio():
            so = p._doc()
            so['thu_tai']['luc'] -= 3700
            p._ghi(so)
        for _ in range(4):                                                         # thử lại bằng video đã dựng, không cần dựng mới
            lui_gio()
            p.kiem({}, time.time())
            b101.cho_dung(p)
        self.assertEqual((p._doc()['thu_tai']['lan'], dem()), (3, 3))
        p.doc_ma = lambda: (b95.MA_NGUOI, 2.0)                                     # chủ lưu mã Facebook mới (tệp mã đổi giờ sửa): thử lại từ đầu
        p.kiem({}, time.time())
        b101.cho_dung(p)
        self.assertEqual((p._doc()['thu_tai']['lan'], dem()), (1, 4))
        self.assertIn('Cannot call API', p.xem({})['thu_tai']['ly'])

if __name__ == '__main__':
    unittest.main()
