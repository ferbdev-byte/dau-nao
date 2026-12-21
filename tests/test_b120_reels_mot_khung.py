# -*- coding: utf-8 -*-
"""B120: lịch Reel mỗi ngày một khung (08:00, hay giờ có số liệu xem tốt nhất). Giờ vàng đổi (như 10:00 của B119) không sinh thêm khung trong
ngày đã có bài. Video đã xong mà hôm nay đã đăng đủ thì dời sang ngày trống kế tiếp, trừ bài hết thời sự hay trùng tổ hợp trong 14 ngày.
Không gọi Facebook thật: Graph giả của B95/B101."""
from khung import *  # noqa: F401,F403
from unittest import mock
import test_b101_reels as b101
from thienkhu import truyen_thong as ttg
from thienkhu.phong import facebook as fbm


def _ngay(t):
    return time.strftime('%Y%m%d', time.localtime(t))


def _luc_7_gio(f):
    """Dời đồng hồ về 07:00 hôm nay (vẫn trôi): giữa 08:00 và 10:00 khung 10:00 hôm nay còn trống nên kết quả đổi theo giờ chạy (B148)."""
    def boc(self):
        t = time.localtime()
        lech = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 7, 0, 0, 0, 0, -1)) - time.time()
        that = time.time
        with mock.patch('time.time', side_effect=lambda: that() + lech):
            f(self)
    return boc


def _hai_video(p):
    """Hai video đã dựng xong, cả hai tới giờ; hôm nay page đã đăng một bài."""
    p.kiem(None, time.time())
    for _ in range(2):
        p.soan(time.time(), tay=True)
        b101.cho_dung(p)
    now = time.time()
    so = p._doc()
    for b in so['bai']:
        b['cho_luc'] = now - 60
    so['bai'].append({'ma': 'f1000000000000', 'tt': 'da-dang', 'luc_dang': now - 120, 'cho_luc': now - 120, 'media': 'video'})
    p._ghi(so)
    return [b['ma'] for b in so['bai'][:2]]


class MotKhungMoiNgay(unittest.TestCase):
    def test_ngay_da_co_bai_thi_khac_gio_cung_khong_soan(self):
        now = time.mktime((2026, 12, 14, 7, 0, 0, 0, 0, -1))
        tam = time.mktime((2026, 12, 15, 8, 0, 0, 0, 0, -1))
        luot = [{'luc': tam + 2 * 3600}]                                            # giờ vàng đổi sang 10:00
        bai = [{'cho_luc': tam, 'tt': 'nhap'}]
        self.assertEqual(ttg.luot_can_soan(now, luot, bai, [], 7 * 86400), luot[0])            # bài ảnh: như cũ
        self.assertIsNone(ttg.luot_can_soan(now, luot, bai, [], 7 * 86400, mot_ngay=True))
        self.assertIsNone(ttg.luot_can_soan(now, luot, [], [tam], 7 * 86400, mot_ngay=True))   # đã thử soạn ngày đó cũng tính

    def test_gio_mac_dinh_tam_gio_co_so_lieu_thi_gio_xem_tot(self):
        p, _, _, _, _ = b101.reel_moi()
        self.assertEqual(p._gio_reel(), (8, 0))
        t = time.mktime((2026, 12, 10, 10, 0, 0, 0, 0, -1))
        p._ghi_nk({'bai': [{'ma': 'a%d' % i, 'luc_dang': t + i * 86400 + h * 3600, 'so': {'xem_3s': d}}
                           for i, (h, d) in enumerate([(0, 900), (0, 700), (-2, 100), (-2, 200), (9, 5000)])]})
        self.assertEqual(p._gio_reel(), (10, 0))                                   # 19:00 chỉ một video: chưa tính
        self.assertEqual({time.strftime('%H:%M', time.localtime(x['luc'])) for x in p.cac_luot(p._doc(), time.time())}, {'10:00'})

    @_luc_7_gio
    def test_gio_vang_doi_khong_tao_them_khung_trung(self):
        p, _, _, _, d = b101.reel_moi()
        p.kiem(None, time.time())
        for _ in range(7):
            self.assertIn('Đã soạn', p.lam('fb_soan_hen', {}).get('msg', ''))
        b101.cho_dung(p)
        self.assertEqual({time.strftime('%H:%M', time.localtime(b['cho_luc'])) for b in p._doc()['bai']}, {'08:00'})
        t = time.mktime((2026, 12, 10, 10, 0, 0, 0, 0, -1))                       # số liệu mới: 10:00 xem tốt nhất (B119)
        nk = b101.nk_cua(d)
        nk['bai'] += [{'ma': 'a%d' % i, 'luc_dang': t + i * 86400, 'so': {'xem_3s': 999}} for i in range(2)]
        p._ghi_nk(nk)
        self.assertEqual(p._gio_reel(), (10, 0))
        self.assertIn('error', p.lam('fb_soan_hen', {}))
        self.assertEqual(p.kiem({}, time.time())['soan'], 0)
        b101.cho_dung(p.soan(time.time(), tay=True) and p)                         # bấm tay: ngày trống kế tiếp (tuần sau), không chen vào ngày đã có
        ngay = [_ngay(b['cho_luc']) for b in p._doc()['bai']]
        self.assertEqual(len(ngay), len(set(ngay)))


class DoiNgayKhiDaDangDu(unittest.TestCase):
    def test_da_dang_du_thi_doi_sang_ngay_trong(self):
        p, _, _, _, _ = b101.reel_moi()
        a, b = _hai_video(p)
        for _ in range(2):
            r = p.dang_den_han(time.time())
            self.assertIn('dời sang', r.get('msg', ''), r)
        so = p._doc()
        x, y = [next(v for v in so['bai'] if v['ma'] == m) for m in (a, b)]
        self.assertEqual((x['tt'], y['tt']), ('nhap', 'nhap'))
        ngay = {_ngay(x['cho_luc']), _ngay(y['cho_luc'])}
        self.assertEqual(len(ngay), 2)                                              # hai ngày khác nhau
        self.assertNotIn(_ngay(time.time()), ngay)
        self.assertEqual({time.strftime('%H:%M', time.localtime(v['cho_luc'])) for v in (x, y)}, {'08:00'})
        self.assertIn('Không có bài', p.dang_den_han(time.time())['msg'])

    def test_bai_theo_mua_het_thoi_su_thi_bo(self):
        p, _, _, _, _ = b101.reel_moi()
        a, _ = _hai_video(p)
        so = p._doc()
        x = next(v for v in so['bai'] if v['ma'] == a)
        x['kich_ban'] = dict(x['kich_ban'], kieu='theo-mua', mua='khong-co-mua-nay')
        p._ghi(so)
        r = p.dang_den_han(time.time())
        self.assertIn('hết thời sự', r.get('error', ''), r)
        self.assertEqual(b101.bai(p, a)['tt'], 'truot')

    def test_doi_ma_trung_to_hop_trong_14_ngay_thi_bo(self):
        p, _, _, _, d = b101.reel_moi()
        a, b = _hai_video(p)
        nk = b101.nk_cua(d)
        hang = {v['ma']: v for v in nk['bai']}
        for k in ('chu_de', 'kieu', 'boi_canh', 'bang_mau', 'nhan_vat', 'cau_dua', 'nhac'):
            hang[b][k] = hang[a].get(k)
        p._ghi_nk(nk)
        so = p._doc()
        next(v for v in so['bai'] if v['ma'] == b)['cho_luc'] = time.time() + 5 * 86400   # b còn chờ, cách 5 ngày
        p._ghi(so)
        r = p.dang_den_han(time.time())
        self.assertIn('14 ngày', r.get('error', ''), r)
        self.assertEqual(b101.bai(p, a)['tt'], 'truot')

    def test_video_loi_khong_doi_ma_truot(self):
        p, _, _, _, _ = b101.reel_moi()
        a, _ = _hai_video(p)
        so = p._doc()
        x = next(v for v in so['bai'] if v['ma'] == a)
        x['video'] = dict(x['video'], tt='loi')
        p._ghi(so)
        self.assertIn('error', p.dang_den_han(time.time()))
        self.assertEqual(b101.bai(p, a)['tt'], 'truot')

    def test_doi_vao_ngay_chi_co_bai_truot_hay_bo(self):
        p, _, _, _, _ = b101.reel_moi()
        a, _ = _hai_video(p)
        t = time.localtime()
        mai = time.mktime((t.tm_year, t.tm_mon, t.tm_mday + 1, 8, 0, 0, 0, 0, -1))
        so = p._doc()
        so['bai'] += [{'ma': 'f100000000000%d' % i, 'tt': tt, 'cho_luc': mai + i * 3600, 'media': 'video'} for i, tt in enumerate(('truot', 'bo'))]
        p._ghi(so)
        self.assertIn('dời sang', p.dang_den_han(time.time()).get('msg', ''))
        self.assertEqual(_ngay(b101.bai(p, a)['cho_luc']), _ngay(mai))

    @_luc_7_gio
    def test_man_xem_page_video_dung_gio_va_ngay_co_bai(self):
        p, _, _, _, d = b101.reel_moi()
        p.kiem(None, time.time())
        for _ in range(3):
            p.lam('fb_soan_hen', {})
        b101.cho_dung(p)
        nk = b101.nk_cua(d)
        t = time.mktime((2026, 12, 10, 10, 0, 0, 0, 0, -1))
        nk['bai'] += [{'ma': 'a%d' % i, 'luc_dang': t + i * 86400, 'so': {'xem_3s': 999}} for i in range(2)]
        p._ghi_nk(nk)
        x = p.xem({})
        self.assertEqual(len(x['gio_vang']), 1)
        self.assertEqual(x['gio_vang'][0], fbm.gio_chu((10, 0)))
        self.assertEqual([v['co'] for v in x['lich']][:3], [True] * 3)            # 3 ngày đã có bài lúc 08:00, khung nay là 10:00

    def test_bai_anh_van_truot_nhu_cu(self):
        p, _, _, _, _ = b101.reel_moi()
        _hai_video(p)
        so = p._doc()
        for v in so['bai']:
            v['media'] = 'anh'
        p._ghi(so)
        self.assertIn('đã đăng đủ', p.dang_den_han(time.time()).get('error', ''))


if __name__ == '__main__':
    unittest.main()
