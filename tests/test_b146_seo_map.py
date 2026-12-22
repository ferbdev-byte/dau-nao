# -*- coding: utf-8 -*-
"""B146: giữ hạng Google Maps: hạng 6 cụm mỗi ngày, báo tụt hạng, đối chiếu tên, địa chỉ, số điện thoại, giờ (Maps, website, Facebook),
bài hồ sơ Google mỗi tuần từ bài blog kèm ảnh thật của site, câu trả lời đánh giá không lặp, không nêu giá. Maps và Claude giả: không mở Chrome, không gọi mạng.
Chạy riêng: python van-phong/test_server.py test_b146_seo_map"""
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import seo_map as sm  # noqa: E402
from thienkhu.phong import seo_map as psm  # noqa: E402
from thienkhu.phong import website as ws  # noqa: E402

NOW = 1797566400                # thứ Hai 21/12/2026 (giờ máy)
TEN = 'Công Ty Bảo Long Scrap'
MINH = 'Công Ty TNHH Bảo Long Scrap'
WEB = [{'ma': 'ten', 'chu': 'Bảo Long Scrap'}, {'ma': 'dia_chi', 'chu': 'Đường Số 02 Khu Nam An Hòa, phường Rạch Giá, 920000'},
       {'ma': 'sdt', 'chu': '0876789252'}, {'ma': 'gio', 'chu': 'Thứ Hai đến Thứ Bảy: 08:00–17:00'}]
HS = {'ten': MINH, 'dia_chi': 'Đường Số 02, Khu Nam An Hòa, Rạch Giá, An Giang 920000', 'sdt': '0876789252', 'gio': ['Thứ Hai,Mở cửa cả ngày, Sao chép giờ mở cửa']}
SITE = 'https://site.vn'


class MapsGia:
    def __init__(self, ds, hs=HS, loi=None):
        self.ds, self.hs, self.loi, self.tim_ds = ds, hs, loi, []

    def __enter__(self):
        if self.loi:
            raise self.loi
        return self

    def __exit__(self, *a):
        pass

    def tim(self, cum):
        self.tim_ds.append(cum)
        return self.ds.get(cum, [])

    def ho_so(self, ten):
        return self.hs


def lam(d, maps, **kw):
    bao = []
    s = psm.SeoMap(os.path.join(d, 'seo-map.json'), maps=lambda: maps, ten=lambda: TEN, web=lambda: WEB, bao=lambda c: bao.append(c) or True, **kw)
    return s, bao


class MapsQuyTac(unittest.TestCase):
    def test_hang_khop_ten_khong_tnhh(self):
        self.assertEqual(sm.hang(['Vựa Phế Liệu Hoài Thảo', MINH, 'Phế Liệu'], TEN), 2)
        self.assertEqual(sm.hang(['Vựa A', 'Vựa B'], TEN), 0)
        self.assertEqual(sm.hang(['x'] * sm.TOI_DA + [MINH], TEN), 0)      # ngoài 20 kết quả đầu là không thấy

    def test_tut(self):
        c = sm.CUM
        self.assertEqual(sm.tut({c[0]: 1, c[1]: 2, c[2]: 0, c[3]: 3}, {c[0]: 2, c[1]: 1, c[2]: 5, c[3]: 0}), [(c[0], 1, 2), (c[3], 3, 0)])

    def test_nap_bat_gio_va_dia_chi(self):
        lech = sm.nap(dict(HS, gio='ca-ngay', dia_chi='Đường Số 02, Khu Nam, Rạch Giá'), WEB, {'page': 'Bảo Long Scrap', 'sdt': '+84 876 789 252'})
        self.assertEqual(len(lech), 2, lech)
        self.assertIn('Mở cửa cả ngày', lech[1])
        self.assertIn('không tự đổi giờ', lech[1])
        self.assertIn('Đường Số 02 Khu Nam An Hòa', lech[0])

    def test_nap_sdt_va_ten(self):
        lech = sm.nap(dict(HS, gio=''), WEB, {'page': 'Vựa Khác', 'sdt': '0911111111'})
        self.assertTrue(any('Số điện thoại' in x and '0911111111' in x for x in lech))
        self.assertTrue(any('Tên page Facebook' in x for x in lech))
        self.assertEqual(sm.nap({}, WEB, {}), [])          # chưa đọc được Maps: không so

    def test_gio_maps(self):
        self.assertEqual(sm.gio_maps(HS['gio']), 'ca-ngay')
        self.assertEqual(sm.gio_maps(['Thứ Hai, 08:00 đến 17:00']), 'Thứ Hai, 08:00 đến 17:00')

    def test_anh_trang_bo_logo_va_anh_ngoai(self):
        trang = ('<img src="/_next/image?url=%2Flogo.png&amp;w=1200"><img src="/_next/image?url=/blogs/cong-ty.jpg&amp;w=256">'
                 '<img src="https://cdn.khac.com/a.jpg"><meta property="og:image" content="https://site.vn/blogs/logo-x.png">')
        self.assertEqual(sm.anh_trang(trang, SITE), ['https://site.vn/blogs/cong-ty.jpg'])

    def test_chon_anh_xoay_vong(self):
        chung = ['a', 'b', 'c']
        self.assertEqual(sm.chon_anh(['r'], chung, []), 'r')
        self.assertEqual(sm.chon_anh([], chung, ['a']), 'b')
        self.assertEqual(sm.chon_anh([], chung, ['c', 'b', 'a']), 'a')      # đã dùng hết: ảnh dùng lâu nhất
        self.assertEqual(sm.chon_anh([], [], []), '')

    def test_kiem_bai_khong_gia(self):
        self.assertEqual(sm.kiem_bai('Thu mua phế liệu tận nơi ở Rạch Giá. ' * 10), '')
        self.assertIn('giá', sm.kiem_bai('Thu mua sắt 12.000đ/kg tận nơi. ' * 10))
        self.assertIn('ngắn', sm.kiem_bai('ngắn'))

    def test_kiem_tl_khong_lap(self):
        cu = ['Cảm ơn anh đã tin dùng dịch vụ thu mua phế liệu của công ty ở Rạch Giá.']
        self.assertIn('giống', sm.kiem_tl('Cảm ơn anh đã tin dùng dịch vụ thu mua phế liệu của công ty tại Rạch Giá.', cu))
        self.assertEqual(sm.kiem_tl('Rất vui vì chị hài lòng với việc tiêu hủy tài liệu kín đáo, hẹn gặp lại chị ở Rạch Giá.', cu), '')
        self.assertIn('giá', sm.kiem_tl('Lần sau giảm còn 5 triệu.', []))


class MapsMotLuot(unittest.TestCase):
    def test_ghi_so_hang_va_bao_lech_mot_lan(self):
        d = tempfile.mkdtemp(dir=TMP)
        ds = {c: ['Vựa Phế Liệu Hoài Thảo', MINH] for c in sm.CUM}
        s, bao = lam(d, MapsGia(ds))
        moi = s.chay(NOW + 86400)              # thứ Ba: không soạn bài tuần
        self.assertEqual(set(moi['hang'].values()), {2})
        self.assertEqual(moi['dau'][sm.CUM[0]], 'Vựa Phế Liệu Hoài Thảo')
        self.assertEqual(len(bao), 1)
        self.assertIn('Mở cửa cả ngày', bao[0])
        s.chay(NOW + 2 * 86400)
        self.assertEqual(len(bao), 1)           # cùng bộ lệch: không báo lại
        with open(os.path.join(d, 'seo-map.json'), encoding='utf-8') as f:
            so = json.load(f)
        self.assertEqual(len(so['luot']), 2)

    def test_tut_hang_bao_khan(self):
        d = tempfile.mkdtemp(dir=TMP)
        s, _ = lam(d, MapsGia({c: [MINH] for c in sm.CUM}))
        s.chay(NOW + 86400)
        truoc = s.kiem(None, NOW + 86400)
        s.maps = lambda: MapsGia({c: ['Vựa Phế Liệu Hoài Thảo', MINH] for c in sm.CUM})
        s.chay(NOW + 2 * 86400)
        tt = s.kiem(truoc, NOW + 2 * 86400)
        self.assertEqual(len(tt['tut']), len(sm.CUM))
        sk = s.su_kien(truoc, tt, NOW)
        khan = [x for x in sk if isinstance(x, tuple)]
        self.assertEqual(khan[0][0], 'khan')
        self.assertIn('từ hạng 1 xuống hạng 2', khan[0][1])
        # B214: từ khoá chính trước, từ khoá phụ (phế liệu) ở dòng riêng và có nhãn
        self.assertTrue(sk[0].startswith('Hạng Google Maps, từ khoá chính: ' + sm.CHINH[0]))
        self.assertTrue(sk[1].startswith('Hạng Google Maps, từ khoá phụ (chỉ theo dõi): thu mua phế liệu Rạch Giá'))
        self.assertLess(khan[0][1].index(sm.CHINH[-1]), khan[0][1].index('thu mua phế liệu Rạch Giá (từ khoá phụ)'))
        self.assertIn('từ khoá chính, 0/3 từ khoá phụ', s.bao_cao(tt))
        self.assertTrue(any(x['ma'] == 'maps-tut' for x in s.can_de_y(tt, NOW)))

    def test_chrome_loi_van_ghi_luot(self):
        d = tempfile.mkdtemp(dir=TMP)
        s, _ = lam(d, MapsGia({}, loi=RuntimeError('Không thấy Chrome trên máy host.')))
        s.chay(NOW + 86400)
        tt = s.kiem(None, NOW + 86400)
        self.assertIn('Chrome', tt['loi'])
        self.assertEqual(s.hen(tt, NOW + 86400 + 60), [])     # lượt lỗi vẫn ghi: lịch không chạy lại liên tục
        self.assertTrue(any(x['ma'] == 'maps-loi' for x in s.can_de_y(tt, NOW)))

    def test_hen_07h(self):
        s, _ = lam(tempfile.mkdtemp(dir=TMP), MapsGia({}))
        moc = psm.moc(NOW, psm.GIO)
        self.assertEqual(s.hen({'luc': 0}, NOW), ['sm_chay'])
        self.assertEqual(s.hen({'luc': moc - 86400}, moc - 60), [])
        self.assertEqual(s.hen({'luc': moc - 86400}, moc + 60), ['sm_chay'])


class MapsBaiTuan(unittest.TestCase):
    def test_soan_bai_tu_blog_anh_that(self):
        d = tempfile.mkdtemp(dir=TMP)
        trang = {SITE + '/blogs/b1': '<meta property="og:title" content="Phân loại phế liệu"><meta property="og:description" content="Tách sắt, nhôm.">'
                                    '<img src="/_next/image?url=/logo.png"><img src="/doi-tac.png">',
                 SITE + '/': '<img src="/doi-tac.png">', SITE + '/blog': '<img src="/blogs/xe-cho-hang.jpg">'}
        loi = []
        s, bao = lam(d, MapsGia({}), blog=lambda: [SITE + '/blogs/b1'], goc=lambda: SITE, lay=trang.get,
                     nghi=lambda l: (loi.append(l), ('Bà con Rạch Giá nên tách sắt, nhôm, giấy trước khi bán. ' * 6, ''))[1])
        bai = s.soan_bai(NOW)
        self.assertEqual(bai['anh'], SITE + '/blogs/xe-cho-hang.jpg')      # ảnh đối tác ở trang chủ không phải ảnh của bài
        self.assertIn('Không nêu giá', loi[0])
        self.assertIn('0876789252', loi[0])
        self.assertIn('xe-cho-hang.jpg', bao[0])
        self.assertIsNone(s.soan_bai(NOW + 3600))                     # một bài mỗi tuần
        self.assertIsNone(s.soan_bai(NOW + 7 * 86400, ep=True))       # hết bài blog mới: không soạn lại bài cũ

    def test_bai_neu_gia_khong_gui(self):
        d = tempfile.mkdtemp(dir=TMP)
        s, bao = lam(d, MapsGia({}), blog=lambda: [SITE + '/blogs/b1'], goc=lambda: SITE,
                     lay=lambda u: '<meta property="og:title" content="T">', nghi=lambda l: ('Sắt giá 9.000đ một ký. ' * 20, ''))
        self.assertIn('giá', s.soan_bai(NOW)['loi'])
        self.assertEqual(bao, [])


class MapsTraLoi(unittest.TestCase):
    def test_tra_loi_khong_lap_soan_lai(self):
        d = tempfile.mkdtemp(dir=TMP)
        cau = iter(['Cảm ơn anh đã chọn dịch vụ thu mua phế liệu ở Rạch Giá.', 'Cảm ơn anh đã chọn dịch vụ thu mua phế liệu ở Rạch Giá.',
                    'Rất vui vì chị hài lòng, tiêu hủy tài liệu kín đáo là việc công ty làm mỗi ngày ở Rạch Giá.'])
        loi = []
        s, _ = lam(d, MapsGia({}), nghi=lambda l: (loi.append(l), (next(cau), ''))[1])
        self.assertIn('chu', s.tra_loi('5: Thu mua nhanh, cân đúng'))
        kq = s.tra_loi('5: Nhân viên nhiệt tình')
        self.assertIn('tiêu hủy', kq['chu'])                           # lần đầu lặp câu cũ: soạn lại
        self.assertIn('Thu mua nhanh', loi[0])
        self.assertIn('thu mua phế liệu', loi[2])                      # câu đã dùng đưa vào lời dặn
        self.assertIn('error', s.tra_loi('tuyệt vời'))

    def test_khong_tu_dang_khong_doi_ten(self):
        """Không có lệnh nào ghi lên Google: chỉ đọc Maps công khai và soạn chữ cho chủ dán."""
        s, _ = lam(tempfile.mkdtemp(dir=TMP), MapsGia({}))
        self.assertEqual({m[0] for m in s.lenh({})}, {'sm_chay', 'sm_xem', 'sm_bai', 'sm_tl'})
        with open(os.path.join(HERE, 'thienkhu', 'phong', 'seo_map.py'), encoding='utf-8') as f:
            src = f.read()
        for cam in ('dispatchMouseEvent', 'insertText', '.click()', 'Input.'):
            self.assertNotIn(cam, src)


class MapsGanWebsite(unittest.TestCase):
    def test_website_goi_sm(self):
        s, _ = lam(tempfile.mkdtemp(dir=TMP), MapsGia({}))
        w = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'w.json'), sm=s)
        self.assertIn('sm', w.dau())
        self.assertIn('sm_chay', [m[0] for m in w.lenh(w.dau())])
        self.assertIn('maps', w.lam('sm_xem', w.dau()))



FT = '0x31a0b554b75f0c41:0xbd4d768eeec11fb3'
CHO = 'Công Ty TNHH Bảo Long Scrap - Phế Liệu -Tv Xử lý rác thải y tế - Nguy hại - Công nghiệp'


class MapsDanhGia(unittest.TestCase):
    def test_link_tu_ma_noi(self):
        self.assertEqual(sm.ftid('https://www.google.com/maps/place/X/data=!4m6!3m5!1s' + FT + '!8m2'), FT)
        l = sm.link_danh_gia(MINH, FT)
        self.assertTrue(l.startswith('https://www.google.com/search?q=') and l.endswith('#lrd=' + FT + ',3,,,,'))
        self.assertEqual(sm.link_danh_gia(MINH, ''), '')
        loi = sm.loi_nhan(MINH, l)
        self.assertIn(l, loi)
        for cam in ('quà', 'tặng', '5 sao', 'giảm giá'):
            self.assertNotIn(cam, loi)

    def test_danh_gia_tu_so_va_cau_hinh(self):
        d = tempfile.mkdtemp(dir=TMP)
        s, _ = lam(d, MapsGia({c: [MINH] for c in sm.CUM}, hs=dict(HS, ftid=FT)))
        self.assertEqual(s.danh_gia(), {})                       # chưa đọc Maps lần nào
        s.chay(NOW + 86400)
        self.assertIn(FT, s.danh_gia()['link'])
        s.link = lambda: 'https://g.page/r/abc/review'
        self.assertEqual(s.danh_gia()['link'], 'https://g.page/r/abc/review')

    def test_ban_viec_chi_nhan_link_google(self):
        import giao_dien as gd
        l = sm.link_danh_gia(MINH, FT)
        self.assertEqual(gd.danh_gia({'danh_gia': {'link': l, 'loi': sm.loi_nhan(MINH, l)}})['link'], l)
        for xau in ({'link': 'https://lua-dao.vn/x', 'loi': 'https://lua-dao.vn/x'}, {'link': 'javascript:alert(1)', 'loi': 'javascript:alert(1)'},
                    {'link': l, 'loi': 'không có link'}, 'chuoi', None):
            self.assertIsNone(gd.danh_gia({'danh_gia': xau}))
        self.assertIsNone(gd.danh_gia(None))

    def test_the_ban_viec_khong_tu_nhan(self):
        with open(os.path.join(HERE, 'src', 'ban-viec', 'man', 'chinh.js'), encoding='utf-8') as f:
            js = f.read()
        i = js.index("'dg-chep'")
        doan = js[i:i + 400]
        self.assertIn('clipboard.writeText(d.loi)', doan)
        self.assertNotIn('fetch', doan)


class MapsTenCho(unittest.TestCase):
    def test_xet_ten(self):
        self.assertEqual(sm.xet_ten('', MINH, 0, NOW), '')
        self.assertEqual(sm.xet_ten(CHO, CHO.replace(' -Tv', ' - Tv'), NOW, NOW), 'len')     # khác dấu cách, gạch vẫn là đã lên
        self.assertEqual(sm.xet_ten(CHO, MINH, NOW, NOW + 3600), 'cho')
        self.assertEqual(sm.xet_ten(CHO, MINH, NOW, NOW + 86400), 'qua_han')

    def test_qua_24_gio_bao_mot_lan_roi_canh_moi_gio(self):
        d = tempfile.mkdtemp(dir=TMP)
        s, bao = lam(d, MapsGia({c: [MINH] for c in sm.CUM}), ten_cho=lambda: CHO)
        s.chay(NOW + 86400)
        tt = s.kiem(None, NOW + 86400)
        self.assertEqual(tt['ten']['kq'], 'cho')
        self.assertEqual(s.hen(tt, NOW + 86400 + 600), [])
        self.assertEqual(s.hen(tt, NOW + 86400 + 3600), ['sm_ten'])
        s.kiem_ten(NOW + 2 * 86400 + 60)
        tt = s.kiem(None, NOW)
        self.assertEqual(tt['ten']['kq'], 'qua_han')
        bao_ten = [b for b in bao if 'quá 24 giờ' in b]
        self.assertEqual(len(bao_ten), 1)
        self.assertIn(MINH, bao_ten[0])
        self.assertTrue(any(x['ma'] == 'maps-ten' and x['muc'] == 'cao' for x in s.can_de_y(tt, NOW)))
        self.assertNotIn('sm_ten', s.hen(tt, NOW + 2 * 86400 + 7200))       # đã báo: thôi xem mỗi giờ, lượt hằng ngày vẫn xem
        s.kiem_ten(NOW + 2 * 86400 + 7200)
        self.assertEqual(len([b for b in bao if 'quá 24 giờ' in b]), 1)

    def test_ten_len_bao_tin_vui(self):
        d = tempfile.mkdtemp(dir=TMP)
        s, bao = lam(d, MapsGia({}, hs=dict(HS, ten=CHO)), ten_cho=lambda: CHO)
        s.kiem_ten(NOW)
        self.assertEqual(s.kiem(None, NOW)['ten']['kq'], 'len')
        self.assertTrue(any('đã lên Google Maps' in b for b in bao))

    def test_bao_khong_toi_thi_bao_lai(self):
        d = tempfile.mkdtemp(dir=TMP)
        s = psm.SeoMap(os.path.join(d, 'm.json'), maps=lambda: MapsGia({}, hs=dict(HS, ten=CHO)), ten=lambda: TEN, ten_cho=lambda: CHO, bao=lambda c: False)
        s.kiem_ten(NOW)
        self.assertNotEqual(s.kiem(None, NOW)['ten']['kq'], 'len')



class MapsBaoBanCuong(unittest.TestCase):
    def test_bao_vao_hop_thu_ban_cuong(self):
        hop = os.path.join(KHO, 'Nhan-vien', 'Cuong', '_hop-thu')
        os.makedirs(hop, exist_ok=True)
        with mock.patch.object(mc.phong, 'notify', lambda chu: False):
            self.assertTrue(mc.phong._bao_maps('Google Maps tụt hạng: phế liệu Rạch Giá từ hạng 1 xuống hạng 2.'))
        ds = os.listdir(os.path.join(hop, 'canh-bao-seo'))
        tep = [x for x in ds if x.startswith('canh-bao-maps-') and x.endswith('.md')]
        self.assertEqual(len(tep), 1)
        with open(os.path.join(hop, 'canh-bao-seo', tep[0]), encoding='utf-8') as f:
            self.assertIn('từ hạng 1 xuống hạng 2', f.read())
        self.assertIs(mc.phong.SEO_MAP.bao, mc.phong._bao_maps)


if __name__ == '__main__':
    unittest.main()
