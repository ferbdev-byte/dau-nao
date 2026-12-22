# -*- coding: utf-8 -*-
"""B143: cảnh báo SEO bằng luật (Search Console giảm, từ khoá chính tụt, noindex, robots.txt chặn, chuyển hướng lạ, trang rác trong sitemap,
trang chủ đổi bất thường), gửi tệp .md vào hộp thư bàn người duyệt, không gửi lại trong 7 ngày. Website, Search Console giả: không gọi mạng.
Chạy riêng: python van-phong/test_server.py test_b143_canh_bao_seo"""
from khung import *  # noqa: F401,F403
from thienkhu import seo_ngay as sn  # noqa: E402
from thienkhu.phong import website as ws  # noqa: E402

GOC = 'https://vi-du.test'
CHU = '<html><head><title>Thu mua phế liệu An Giang</title></head><body><main>' + ' '.join('chu%d' % i for i in range(200)) + '</main></body></html>'
SITEMAP = '<urlset>' + ''.join('<url><loc>%s%s</loc></url>' % (GOC, p) for p in ('/', '/thu-mua-phe-lieu-rach-gia', '/blogs/bai-cu')) + '</urlset>'


def trang(p, chu=CHU, url=None, xr=''):
    return {'url': url or GOC + p, 'xr': xr, 'chu': chu}


def ma(ds):
    return sorted(c['ma'] for c in ds)


class CanhBaoLuatGsc(unittest.TestCase):
    def test_giam_hon_30_phan_tram_so_trung_binh_4_tuan(self):
        ds = sn.canh_gsc({'hien': 4000, 'nhap': 200, 'hien7': 600, 'nhap7': 30})      # trung bình 1000 và 50 mỗi tuần
        self.assertEqual(ma(ds), ['gsc-hien', 'gsc-nhap'])
        self.assertIn('giảm 40%', ds[0]['chu'])
        self.assertEqual(sn.canh_gsc({'hien': 4000, 'nhap': 200, 'hien7': 750, 'nhap7': 36}), [])     # giảm 25%, 28%: chưa tới
        self.assertEqual(sn.canh_gsc({'hien': 40, 'nhap': 4, 'hien7': 0, 'nhap7': 0}), [])           # quá ít số liệu
        self.assertEqual(sn.canh_gsc({'hien': 4000, 'nhap': 200}), [])                                # bảng cũ chưa có số 7 ngày

    def test_tu_khoa_chinh_tut_hon_5_bac(self):
        bang = {'tu_khoa': [['tiêu hủy tài liệu Kiên Giang', '19,6', '11,6', '', '56', '0'], ['tiêu hủy tài liệu An Giang', '10,0', '6,0', '', '4', '0'],
                            ['thu mua phế liệu An Giang', '30,0', '5,0', '', '9', '0']],
                'tu_khoa_phu': [['thu mua phế liệu Rạch Giá', '12,0', '1,0', '', '80', '5']]}
        ds = sn.canh_gsc(bang)
        # An Giang tụt 4 bậc; "thu mua phế liệu An Giang" không còn trong bộ từ khoá (B214); từ khoá phụ báo mức vừa, ở mục riêng
        self.assertEqual(ma(ds), ['tu-khoa:thu mua phe lieu rach gia', 'tu-khoa:tieu huy tai lieu kien giang'])
        self.assertEqual([(c['muc'], c.get('phu', False)) for c in ds], [('cao', False), ('vua', True)])
        tin = sn.ban_tin_canh(ds, 1797210000)
        self.assertLess(tin.index('tiêu hủy tài liệu Kiên Giang'), tin.index('## Từ khoá phụ'))
        self.assertLess(tin.index('## Từ khoá phụ'), tin.index('thu mua phế liệu Rạch Giá'))


class CanhBaoLuatSite(unittest.TestCase):
    def test_site_lanh_khong_bao_gi_va_ghi_moc(self):
        ds, moc = sn.canh_site(GOC, {'/': trang('/'), '/thu-mua-phe-lieu-rach-gia': trang('/thu-mua-phe-lieu-rach-gia')},
                               'User-agent: *\nDisallow: /api/\n', SITEMAP, {})
        self.assertEqual(ds, [])
        self.assertEqual(len(moc['sitemap']), 3)
        self.assertEqual(sn.canh_site(GOC, {'/': trang('/')}, None, SITEMAP, moc)[0], [])

    def test_noindex_robots_chuyen_huong(self):
        t = {'/': trang('/', chu=CHU.replace('<head>', '<head><meta name="robots" content="noindex, nofollow">')),
             '/thu-mua-phe-lieu-rach-gia': trang('/thu-mua-phe-lieu-rach-gia', url='https://lua-dao.test/x'),
             '/tieu-huy-tai-lieu-an-giang': trang('/tieu-huy-tai-lieu-an-giang', xr='noindex')}
        ds = sn.canh_site(GOC, t, 'User-agent: Googlebot\nDisallow: /tieu-huy\n\nUser-agent: *\nDisallow: /\n', None, {})[0]
        self.assertEqual(ma(ds), ['chuyen:/thu-mua-phe-lieu-rach-gia', 'noindex:/', 'noindex:/tieu-huy-tai-lieu-an-giang', 'robots:/tieu-huy-tai-lieu-an-giang'])
        self.assertTrue(all(c['muc'] == 'cao' and c['lam'] for c in ds))

    def test_robots_allow_dai_hon_thang(self):
        r = 'User-agent: *\nDisallow: /\nAllow: /thu-mua\n'
        self.assertFalse(sn._robots_chan(r, '/thu-mua-phe-lieu-rach-gia'))
        self.assertTrue(sn._robots_chan(r, '/'))
        self.assertFalse(sn._robots_chan('User-agent: *\nDisallow:\n', '/'))
        that = 'User-Agent: *\nAllow: /\nDisallow: /*?*sort=*\nDisallow: /*?*filter=*\n\nUser-Agent: PerplexityBot\nAllow: /\n'     # robots.txt của site 21/12
        self.assertFalse(sn._robots_chan(that, '/'))
        self.assertFalse(sn._robots_chan(that, '/thu-mua-phe-lieu-rach-gia'))
        self.assertTrue(sn._robots_chan(that, '/blogs?sort=moi'))
        self.assertTrue(sn._robots_chan('User-agent: *\nDisallow: /*.php$\n', '/a.php'))
        self.assertFalse(sn._robots_chan('User-agent: *\nDisallow: /*.php$\n', '/a.php/b'))

    def test_sitemap_trang_rac_va_trang_ngoai(self):
        moc = sn.canh_site(GOC, {}, None, SITEMAP, {})[1]
        xml = SITEMAP.replace('</urlset>', '<url><loc>%s/blogs/nha-cai-uy-tin-2026</loc></url><url><loc>https://spam.test/a</loc></url></urlset>' % GOC)
        ds = sn.canh_site(GOC, {}, None, xml, moc)[0]
        self.assertEqual(ma(ds), ['sitemap-ngoai:https://spam.test/a', 'sitemap-spam:%s/blogs/nha-cai-uy-tin-2026' % GOC])
        nhieu = SITEMAP.replace('</urlset>', ''.join('<url><loc>%s/blogs/p%d</loc></url>' % (GOC, i) for i in range(12)) + '</urlset>')
        self.assertEqual(ma(sn.canh_site(GOC, {}, None, nhieu, moc)[0]), ['sitemap-tang'])

    def test_trang_chu_doi_bat_thuong(self):
        moc = sn.canh_site(GOC, {'/': trang('/')}, None, None, {})[1]
        khac = '<html><head><title>Thu mua phế liệu An Giang</title></head><body><main>' + ' '.join('moi%d' % i for i in range(200)) + '</main></body></html>'
        self.assertEqual(ma(sn.canh_site(GOC, {'/': trang('/', chu=khac)}, None, None, moc)[0]), ['trang-chu-doi'])
        doi_tieu = CHU.replace('An Giang</title>', 'Giá rẻ</title>')
        self.assertEqual(ma(sn.canh_site(GOC, {'/': trang('/', chu=doi_tieu)}, None, None, moc)[0]), ['trang-chu-tieu'])
        rac = CHU.replace('</main>', ' nhà cái casino</main>')
        self.assertIn('trang-chu-spam', ma(sn.canh_site(GOC, {'/': trang('/', chu=rac)}, None, None, moc)[0]))

    def test_khong_gui_lai_trong_7_ngay(self):
        c = [{'ma': 'noindex:/', 'muc': 'cao', 'chu': 'x', 'lam': 'y'}]
        self.assertEqual(sn.loc_moi(c, {'noindex:/': 1000}, 1000 + 6 * 86400), [])
        self.assertEqual(len(sn.loc_moi(c, {'noindex:/': 1000}, 1000 + 7 * 86400)), 1)
        md = sn.ban_tin_canh(c + [{'ma': 'b', 'muc': 'vua', 'chu': 'z', 'lam': 'w'}], 1000)
        self.assertLess(md.index('Khẩn: x'), md.index('Cần xem: z'))
        self.assertIn('Nên làm: y', md)


class CanhBaoPhongWeb(unittest.TestCase):
    def test_gui_vao_hop_thu_mot_lan_khong_sua_site(self):
        d = tempfile.mkdtemp(dir=TMP)
        hop = os.path.join(d, 'Cuong', '_hop-thu')
        os.makedirs(hop)
        hoi = []

        def lay_day(url):
            hoi.append(url)
            return None if url.endswith('/robots.txt') else trang(url[len(GOC):] or '/', chu=CHU.replace('<head>', '<head><meta name="robots" content="noindex">'))

        w = ws.Website(os.path.join(d, 'web.json'), goc=lambda: GOC, lay=lambda u: SITEMAP if u.endswith('sitemap.xml') else CHU, hop=lambda: hop, lay_day=lay_day)
        gsc = {'tt': 'ok', 'luc_keo': 5, 'bang': {'hien': 4000, 'nhap': 200, 'hien7': 100, 'nhap7': 10}}
        now = time.mktime((2026, 12, 21, 9, 0, 0, 0, 0, -1))
        tt = w._kiem_web(None, now)
        self.assertEqual(w.canh(dict(tt, gsc=gsc), now), 4)       # noindex ở / và trang dịch vụ, lượt hiện, lượt nhấp
        tep = os.listdir(os.path.join(hop, 'canh-bao-seo'))
        self.assertEqual(len(tep), 1)
        with open(os.path.join(hop, 'canh-bao-seo', tep[0]), encoding='utf-8') as f:
            md = f.read()
        self.assertIn('Khẩn: Trang / đang bị đặt noindex', md)
        self.assertTrue(all(u.startswith(GOC) for u in hoi))       # chỉ GET site công khai
        self.assertEqual(w.canh(dict(tt, gsc=gsc), now + 4 * 3600), 0)       # 4 giờ sau: còn noindex nhưng đã báo, chưa đủ 7 ngày
        self.assertEqual(w.canh(dict(tt, gsc=gsc), now + 8 * 86400), 2)       # 8 ngày sau: noindex báo lại; số Search Console cũ không xét lại

    def test_trang_chu_khong_mo_duoc_thi_khong_xet(self):
        d = tempfile.mkdtemp(dir=TMP)
        w = ws.Website(os.path.join(d, 'web.json'), goc=lambda: GOC, lay=lambda u: SITEMAP, hop=lambda: d, lay_day=lambda u: None)
        self.assertEqual(w.canh(w._kiem_web(None, 100.0), 100.0), 0)
        self.assertFalse(os.path.isdir(os.path.join(d, 'canh-bao-seo')))

    def test_khong_co_hop_thi_kiem_khong_chay_canh_bao(self):
        goi = []
        w = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'web.json'), goc=lambda: GOC, lay=lambda u: SITEMAP, lay_day=lambda u: goi.append(u))
        w.kiem(None, 100.0)
        self.assertEqual(goi, [])


if __name__ == '__main__':
    unittest.main()
