# -*- coding: utf-8 -*-
"""B98: Host tự nối nốt (chủ 13/12/2026 "t muốn host automation").
A: thẻ Web quản lý đọc hub-tracking-key.txt, chưa có thì hub-write-key.txt (bên kế toán nhận khoá ghi khi chưa đặt HUB_READ_TOKEN).
B: Search Console nối bằng ứng dụng Google sẵn có (loopback 127.0.0.1, state, PKCE, chỉ webmasters.readonly), mã làm mới bọc lại trước khi ghi,
   lý do bằng lời thường khi chưa bật API, chưa là người dùng thử, site chưa xác minh; mỗi ngày kéo vị trí theo bộ từ khoá và theo trang.
C: thẻ Hồ sơ Google soạn sẵn từ JSON-LD của trang chủ, nhắc mỗi tuần một lần tới khi chủ bấm Đã có hồ sơ Google.
Google và website đều giả: không gọi mạng thật (cổng loopback chỉ ở 127.0.0.1)."""
import base64
import hashlib
import tempfile
import urllib.error
import urllib.parse
import urllib.request

from khung import *  # noqa: F401,F403
from thienkhu import ghi_an_toan as gat, search_console as sc, seo
from thienkhu.phong import ke_toan as phong_kt, website as ws
from test_b94_website_seo import GOC_WEB, Web

MA_LAM_MOI, MA_TRUY = 'lam-moi-bi-mat-0123456789', 'truy-cap-bi-mat-0123456789'
CAP = ('123456789012-abc.apps.googleusercontent.com', 'bi-mat-ung-dung-0123')
KHONG_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
LD = ('<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Công ty Mẫu","description":"Dịch vụ tiêu hủy tài liệu tại vùng mẫu",'
      '"contactPoint":{"telephone":"+84900000001"},"hasOfferCatalog":{"itemListElement":[{"itemOffered":{"name":"Tiêu hủy tài liệu"}},{"itemOffered":{"name":"Thu mua phế liệu"}}]}}</script>'
      '<script type="application/ld+json">{"@type":"LocalBusiness","name":"Công ty Mẫu","telephone":"+84900000002","address":{"streetAddress":"Số 1 đường Mẫu, phường Mẫu",'
      '"postalCode":"900000"},"description":"Công ty mẫu thu mua phế liệu và phá dỡ nhà.","openingHoursSpecification":[{"dayOfWeek":["Monday","Tuesday","Wednesday",'
      '"Thursday","Friday","Saturday"],"opens":"07:30","closes":"17:00"}]}</script>')


def dong(k, h, n, v):
    return {'keys': [k], 'impressions': h, 'clicks': n, 'position': v}


class Google:
    """Google giả: đổi mã, làm mới, danh sách site, searchAnalytics (phân biệt 7 và 28 ngày theo khoảng ngày)."""
    def __init__(self):
        self.goi = []
        self.lam_moi = (200, {'access_token': MA_TRUY, 'expires_in': 3600})
        self.sites = (200, {'siteEntry': [{'siteUrl': 'https://vi-du.test/', 'permissionLevel': 'siteFullUser'},
                                          {'siteUrl': 'sc-domain:vi-du.test', 'permissionLevel': 'siteOwner'}]})

    def __call__(self, phuong, url, than=None, ma=None, form=False, het_gio=30):
        self.goi.append((phuong, url, than, ma, form))
        if url == sc.TOKEN:
            return (200, {'refresh_token': MA_LAM_MOI, 'access_token': MA_TRUY, 'scope': sc.PHAM_VI}) if than['grant_type'] == 'authorization_code' else self.lam_moi
        if url.endswith('/sites'):
            return self.sites
        bay = (time.mktime(time.strptime(than['endDate'], '%Y-%m-%d')) - time.mktime(time.strptime(than['startDate'], '%Y-%m-%d'))) < 10 * 86400
        if than['dimensions'] == ['query']:
            return 200, {'rows': [dong('thu mua phe lieu rach gia', 10, 1, 4.0), dong('Thu mua phế liệu  Rạch Giá', 30, 2, 2.0), dong('tu khoa khac', 99, 9, 1.0)] if bay
                         else [dong('thu mua phế liệu rạch giá', 100, 5, 6.0)]}
        return 200, {'rows': [dong(GOC_WEB + '/thu-mua-phe-lieu-rach-gia', 40 if bay else 120, 3, 3.0 if bay else 5.0), dong(GOC_WEB + '/', 5, 0, 9.0)]}


def bao(b):
    return b'X' + b[::-1]


def mo_bao(b):
    return b[1:][::-1]


class QuyTacSearchConsole(unittest.TestCase):
    def test_chon_site_uu_tien_mien_va_nhan_ra_chua_xac_minh(self):
        ds = [{'siteUrl': 'https://vi-du.test/', 'permissionLevel': 'siteOwner'}, {'siteUrl': 'sc-domain:vi-du.test', 'permissionLevel': 'siteFullUser'}]
        self.assertEqual(seo.chon_site(ds, GOC_WEB), ('sc-domain:vi-du.test', True))
        self.assertEqual(seo.chon_site(ds, 'https://www.vi-du.test'), ('sc-domain:vi-du.test', True))
        chua = [{'siteUrl': 'sc-domain:vi-du.test', 'permissionLevel': 'siteUnverifiedUser'}, {'siteUrl': 'https://vi-du.test/', 'permissionLevel': 'siteOwner'}]
        self.assertEqual(seo.chon_site(chua, GOC_WEB), ('https://vi-du.test/', True))       # bản đã xác minh thắng
        self.assertEqual(seo.chon_site(chua[:1], GOC_WEB), ('sc-domain:vi-du.test', False))
        self.assertEqual(seo.chon_site([{'siteUrl': 'sc-domain:khac.test', 'permissionLevel': 'siteOwner'}], GOC_WEB), (None, False))
        self.assertEqual(seo.chon_site(None, ''), (None, False))

    def test_bang_gop_co_dau_khong_dau_va_vi_tri_theo_luot_hien_thi(self):
        g = Google()
        r = lambda dim, bay: g('POST', 'x', {'dimensions': [dim], 'startDate': '2026-12-05' if bay else '2026-11-14', 'endDate': '2026-12-11'})[1]['rows']      # noqa: E731
        b = seo.bang_gsc(r('query', 1), r('query', 0), r('page', 1), r('page', 0), seo.bo_tu_khoa(), GOC_WEB)
        self.assertEqual(len(b['tu_khoa']), len(seo.bo_tu_khoa(phu=False)))      # B214: từ khoá chính; từ khoá phụ ở bảng riêng
        rg = next(x for x in b['tu_khoa_phu'] if x[0] == 'thu mua phế liệu Rạch Giá')
        self.assertEqual(rg, ['thu mua phế liệu Rạch Giá', '2,5', '6,0', 'Lên 3,5 bậc', '100', '5'])     # (4*10 + 2*30) / 40 = 2,5
        self.assertEqual(next(x for x in b['tu_khoa'] if x[0] == 'tiêu hủy tài liệu Rạch Giá')[1:], ['—', '—', 'Chưa đủ số liệu', '0', '0'])
        self.assertEqual(b['trang'][0], ['/thu-mua-phe-lieu-rach-gia', '3,0', '5,0', 'Lên 2,0 bậc', '120', '3'])
        self.assertEqual(b['trang'][1][0], '/')
        self.assertEqual((b['hien'], b['nhap'], b['co_so']), (125, 3, 0))          # co_so chỉ đếm từ khoá chính
        self.assertEqual((seo.xu_huong(5.0, 4.0), seo.xu_huong(4.4, 4.0)), ('Xuống 1,0 bậc', 'Giữ nguyên'))

    def test_ly_do_loi_google(self):
        self.assertEqual(sc.ly_do(403, {'error': {'status': 'PERMISSION_DENIED', 'details': [{'reason': 'SERVICE_DISABLED'}]}}), 'chua-bat-api')
        self.assertEqual(sc.ly_do(400, {'error': 'invalid_grant'}), 'het-quyen')
        self.assertEqual(sc.ly_do(503, None), 'khac')
        self.assertEqual(sc.so_du_an(CAP[0]), '123456789012')
        self.assertIn('project=123456789012', sc.link_api('123456789012'))
        self.assertIn('auth/audience?project=123456789012', sc.link_nguoi_thu('123456789012'))


class NoiSearchConsole(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(dir=TMP)
        self.tep, self.khoa, self.g, self.mo, self.cap = os.path.join(d, 'search-console.json'), os.path.join(d, 'search-console.khoa'), Google(), [], ('dung', CAP)
        self.sc = sc.SearchConsole(self.tep, self.khoa, lambda: self.cap, self.mo.append, goc=lambda: GOC_WEB, bao_ve=bao, mo_bao_ve=mo_bao, goi=self.g)

    def cho(self, dk, giay=5):
        het = time.time() + giay
        while time.time() < het and not dk():
            time.sleep(0.05)
        self.assertTrue(dk())

    def get(self, url):
        try:
            with KHONG_PROXY.open(url, timeout=5) as r:
                return r.status, r.read().decode('utf-8')
        except urllib.error.HTTPError as e:
            return e.code, ''

    def test_chua_co_ung_dung_thi_bao_ro_va_khong_mo_gi(self):
        self.cap = ('thieu', None)
        self.assertIn('google-oauth-tai-lieu.json chưa có tệp', self.sc.noi()['error'])
        self.assertEqual(self.mo, [])
        self.assertEqual(self.sc.kiem(time.time())['tt'], 'chua-noi')

    def test_noi_loopback_state_pkce_pham_vi_va_ma_boc_lai(self):
        r = self.sc.noi()
        self.assertIn('Cho phép', r['msg'])
        cho = self.sc.kiem(time.time())
        self.assertEqual((cho['tt'], cho['link'], cho['nut_link']), ('dang-cho', self.mo[0], 'Mở trang đồng ý'))     # B98 sửa 2: mở được trong tab khác
        with open(self.tep, encoding='utf-8') as f:
            so = json.load(f)
        self.assertEqual(so['link'], self.mo[0])
        self.assertNotIn(CAP[1], json.dumps(so))
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.mo[0]).query))
        self.assertTrue(self.mo[0].startswith(sc.AUTH + '?'))
        self.assertEqual((q['scope'], q['code_challenge_method'], q['response_type'], q['access_type'], q['client_id']),
                         (sc.PHAM_VI, 'S256', 'code', 'offline', CAP[0]))
        self.assertRegex(q['redirect_uri'], r'^http://127\.0\.0\.1:\d+/$')
        self.assertNotIn(CAP[1], self.mo[0])                                  # bí mật của ứng dụng không bao giờ nằm trên địa chỉ
        self.assertIn('Đang chờ Google', self.sc.noi()['error'])              # một lượt chờ một lúc
        self.assertEqual(self.get(q['redirect_uri'] + '?state=sai&code=x')[0], 404)    # state sai: bỏ, vẫn chờ lượt đúng
        code, chu = self.get(q['redirect_uri'] + '?' + urllib.parse.urlencode({'state': q['state'], 'code': 'ma-mot-lan'}))
        self.assertEqual(code, 200)
        self.assertIn('Đã nối Search Console', chu)
        self.assertEqual(self.sc.kiem(time.time())['link'], '')                  # nối xong: link đồng ý cũ không còn trên thẻ
        doi = next(c for c in self.g.goi if c[1] == sc.TOKEN and c[2]['grant_type'] == 'authorization_code')
        self.assertEqual(base64.urlsafe_b64encode(hashlib.sha256(doi[2]['code_verifier'].encode()).digest()).rstrip(b'=').decode(), q['code_challenge'])
        self.assertEqual((doi[2]['redirect_uri'], doi[2]['code'], doi[4]), (q['redirect_uri'], 'ma-mot-lan', True))
        with open(self.khoa, encoding='utf-8') as f:
            self.assertNotIn(MA_LAM_MOI, f.read())                            # mã làm mới chỉ nằm trên đĩa sau khi bọc
        self.cho(lambda: (self.sc._doc().get('bang') or {}).get('tu_khoa'))
        tt = self.sc.kiem(time.time())
        self.assertEqual((tt['tt'], tt['site'], tt['co_ma']), ('ok', 'sc-domain:vi-du.test', True))
        with open(self.tep, encoding='utf-8') as f:
            chu = json.dumps(tt, ensure_ascii=False) + f.read()
        for bi_mat in (MA_LAM_MOI, MA_TRUY, CAP[1], 'ma-mot-lan'):
            self.assertNotIn(bi_mat, chu)
        hoi = [c for c in self.g.goi if '/searchAnalytics/query' in c[1]]
        self.assertEqual(len(hoi), 4)
        self.assertTrue(all(c[3] == MA_TRUY and urllib.parse.quote('sc-domain:vi-du.test', safe='') in c[1] for c in hoi))
        n = len(self.g.goi)
        self.sc.kiem(time.time() + 60)
        self.assertEqual(len(self.g.goi), n)                                  # hôm nay đã kéo: không hỏi lại

    def test_khong_mo_duoc_chrome_van_co_link_dong_y(self):
        def hong(url):
            self.mo.append(url)
            raise FileNotFoundError('không có Chrome')
        self.sc.mo = hong
        self.assertIn('Mở trang đồng ý', self.sc.noi()['msg'])
        tt = self.sc.kiem(time.time())
        self.assertEqual((tt['tt'], tt['link']), ('dang-cho', self.mo[0]))
        self.assertTrue(tt['link'].startswith(sc.AUTH + '?'))
        moi = sc.SearchConsole(self.tep, self.khoa, lambda: self.cap, self.mo.append, goc=lambda: GOC_WEB, bao_ve=bao, mo_bao_ve=mo_bao, goi=self.g)
        self.assertEqual((moi.kiem(time.time())['tt'], moi.kiem(time.time())['link']), ('chua-noi', ''))     # máy chủ khởi động lại: link cũ hết dùng, không hiện

    def test_google_tu_choi_thi_dan_toi_danh_sach_nguoi_dung_thu(self):
        self.sc.noi()
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.mo[0]).query))
        self.assertEqual(self.get(q['redirect_uri'] + '?' + urllib.parse.urlencode({'state': q['state'], 'error': 'access_denied'}))[0], 200)
        self.cho(lambda: not self.sc._cho)
        tt = self.sc.kiem(time.time())
        self.assertEqual((tt['tt'], tt['ma_loi']), ('loi', 'tu-choi'))
        self.assertIn('người dùng thử', tt['ly'])
        self.assertEqual(tt['link'], sc.link_nguoi_thu('123456789012'))
        self.assertFalse(os.path.exists(self.khoa))

    def da_noi(self):
        gat.ghi_json(self.khoa, {'ma': base64.b64encode(bao(MA_LAM_MOI.encode())).decode()}, ma_hoa='utf-8')

    def test_chua_bat_api_chua_xac_minh_het_quyen(self):
        self.da_noi()
        self.g.sites = (403, {'error': {'code': 403, 'message': 'Google Search Console API has not been used in project 123456789012 before or it is disabled.',
                                        'status': 'PERMISSION_DENIED', 'details': [{'reason': 'SERVICE_DISABLED'}]}})
        tt = self.sc.kiem(time.time())
        self.assertEqual((tt['tt'], tt['ma_loi'], tt['link']), ('loi', 'chua-bat-api', sc.link_api('123456789012')))
        self.assertIn('Bật (Enable)', tt['ly'])
        n = len(self.g.goi)
        self.sc.kiem(time.time() + 60)
        self.assertEqual(len(self.g.goi), n)                                  # lượt hỏng: một giờ sau mới thử lại
        self.g.sites = (200, {'siteEntry': [{'siteUrl': 'sc-domain:vi-du.test', 'permissionLevel': 'siteUnverifiedUser'}]})
        r = self.sc.keo()
        self.assertIn('chưa xác minh', r['error'])
        self.assertEqual(self.sc.kiem(time.time() + 4000)['ma_loi'], 'chua-xac-minh')
        self.assertFalse([c for c in self.g.goi if '/searchAnalytics/' in c[1]])     # chưa xác minh thì không hỏi số liệu
        self.g.lam_moi = (400, {'error': 'invalid_grant', 'error_description': 'Token has been expired or revoked.'})
        self.assertIn('thu hồi', self.sc.keo()['error'])
        n = len(self.g.goi)
        self.assertEqual(self.sc.kiem(time.time() + 3 * 86400)['ma_loi'], 'het-quyen')
        self.assertEqual(len(self.g.goi), n)                                  # mã bị thu hồi: thôi kéo tới khi nối lại


class PhongWebsiteB98(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp(dir=TMP)
        self.web, self.g = Web(), Google()
        self.sc = sc.SearchConsole(os.path.join(d, 'gsc.json'), os.path.join(d, 'gsc.khoa'), lambda: ('dung', CAP), lambda u: None, goc=lambda: GOC_WEB,
                                   bao_ve=bao, mo_bao_ve=mo_bao, goi=self.g)
        self.p = ws.Website(os.path.join(d, 'ws.json'), goc=lambda: GOC_WEB, lay=self.web, gsc=self.sc)

    def test_search_console_len_the_lenh_va_man(self):
        tt = self.p.kiem(None, time.time())
        self.assertEqual(tt['gsc']['tt'], 'chua-noi')
        lenh = [x[0] for x in self.p.lenh(tt)]
        self.assertIn('gsc_noi', lenh)
        self.assertNotIn('gsc_keo', lenh)
        self.assertIn('Search Console: chưa nối.', self.p.the(tt, time.time())['detail'])
        gat.ghi_json(self.sc.khoa, {'ma': base64.b64encode(bao(MA_LAM_MOI.encode())).decode()}, ma_hoa='utf-8')
        tt = self.p.kiem(tt, time.time())
        self.assertEqual(tt['gsc']['tt'], 'ok')
        self.assertIn('gsc_keo', [x[0] for x in self.p.lenh(tt)])
        self.assertIn('125 lượt hiển thị, 3 lượt nhấp trong 28 ngày, 0/%d cụm' % len(seo.bo_tu_khoa(phu=False)), self.p.the(tt, time.time())['detail'])
        x = self.p.lam('seo_xem', tt)['seo']['gsc']
        self.assertEqual((x['noi'], x['chu'], x['co_nut'], len(x['bang']['tu_khoa'])), (True, 'Đã nối', True, len(seo.bo_tu_khoa(phu=False))))
        self.assertNotIn(MA_TRUY, json.dumps(self.p.lam('seo_xem', tt), ensure_ascii=False))

    def test_khong_co_search_console_van_la_ba_buoc(self):
        p = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'ws.json'), goc=lambda: GOC_WEB, lay=self.web)
        tt = p.kiem(None, time.time())
        self.assertNotIn('gsc_noi', [x[0] for x in p.lenh(tt)])
        x = p.lam('seo_xem', tt)['seo']['gsc']
        self.assertEqual((x['noi'], x['co_nut'], len(x['buoc'])), (False, False, 3))
        self.assertIn('error', p.lam('gsc_noi', tt))

    def test_ho_so_google_nhac_moi_tuan_toi_khi_bam_da_co(self):
        t = time.time()
        tt = self.p.kiem(None, t)
        nhac = [s for s in self.p.su_kien(None, tt, t) if 'hồ sơ Google' in s]
        self.assertEqual(len(nhac), 1)
        tt = self.p.kiem(tt, t + 3600)
        self.assertFalse([s for s in self.p.su_kien(None, tt, t + 3600) if 'hồ sơ Google' in s])     # trong tuần: không nhắc lại
        self.assertEqual(sum(1 for u in self.web.hoi if u == GOC_WEB + '/'), 1)                       # trang chủ đọc mỗi ngày một lần
        tt = self.p.kiem(tt, t + 8 * 86400)
        self.assertTrue([s for s in self.p.su_kien(None, tt, t + 8 * 86400) if 'hồ sơ Google' in s])
        self.assertIn('Đã có hồ sơ Google', [x[1] for x in self.p.lenh(tt)])
        self.assertIn('thôi nhắc', self.p.lam('gbp_co', tt)['msg'])
        tt = self.p.kiem(tt, t + 30 * 86400)
        self.assertFalse([s for s in self.p.su_kien(None, tt, t + 30 * 86400) if 'hồ sơ Google' in s])
        g = self.p.lam('seo_xem', tt)['seo']['gbp']
        self.assertTrue(g['co'])
        self.assertEqual(g['tao'], 'https://business.google.com/create')

    def test_ho_so_google_chep_dung_tu_json_ld(self):
        m = {x['ma']: x['chu'] for x in seo.ho_so_google('<html><head>%s</head></html>' % LD, GOC_WEB + '/')}
        self.assertEqual(m['ten'], 'Công ty Mẫu')
        self.assertEqual(m['dia_chi'], 'Số 1 đường Mẫu, phường Mẫu, 900000')
        self.assertEqual(m['sdt'], '0900000002')                               # số của LocalBusiness, đổi +84 thành 0
        self.assertEqual(m['gio'], 'Thứ Hai đến Thứ Bảy: 07:30–17:00')
        self.assertEqual(m['web'], GOC_WEB)
        self.assertEqual(m['dich_vu'].split('\n'), ['Tiêu hủy tài liệu', 'Thu mua phế liệu', 'Thu mua phá dỡ nhà', 'Thu mua hàng thanh lý'])
        self.assertEqual(m['mo_ta'], 'Công ty mẫu thu mua phế liệu và phá dỡ nhà. Dịch vụ tiêu hủy tài liệu tại vùng mẫu.')
        self.assertTrue(m['danh_muc'].startswith('Chính: Scrap metal dealer. Phụ: '))
        dai = seo.ho_so_google(LD.replace('Công ty mẫu thu mua phế liệu và phá dỡ nhà.', 'Câu dài về dịch vụ thu gom. ' * 60), GOC_WEB)
        self.assertLessEqual(len(next(x['chu'] for x in dai if x['ma'] == 'mo_ta')), seo.MO_TA_GBP)
        self.assertEqual([x['ma'] for x in seo.ho_so_google('<p>không có JSON-LD</p>', GOC_WEB)], ['web', 'dich_vu', 'danh_muc'])


class KhoaWebQuanLy(unittest.TestCase):
    KHOA_DOC, KHOA_GHI = 'doc' + 'a' * 40, 'ghi' + 'b' * 45

    def test_chua_co_khoa_doc_thi_dung_khoa_ghi(self):
        d = tempfile.mkdtemp(dir=TMP)
        cu = srv.KT_KHOA
        srv.KT_KHOA = os.path.join(d, 'hub-tracking-key.txt')
        self.addCleanup(setattr, srv, 'KT_KHOA', cu)
        self.assertEqual(srv.kt_khoa(), '')
        with open(os.path.join(d, 'hub-write-key.txt'), 'w', encoding='utf-8-sig') as f:
            f.write(self.KHOA_GHI + '\n')
        self.assertEqual(srv.kt_khoa(), self.KHOA_GHI)
        with open(srv.KT_KHOA, 'w', encoding='utf-8') as f:
            f.write(self.KHOA_DOC)
        self.assertEqual(srv.kt_khoa(), self.KHOA_DOC)                         # có khoá đọc thì khoá đọc thắng
        with open(srv.KT_KHOA, 'w', encoding='utf-8') as f:
            f.write('khoá sai dạng <x>')
        self.assertEqual(srv.kt_khoa(), self.KHOA_GHI)

    def test_buoc_noi_khong_bat_chu_tu_tao_khoa(self):
        buoc = ' '.join(x[1] for x in phong_kt.BUOC_NOI)
        self.assertIn('Tao-khoa-ghi-blog.cmd', buoc)
        self.assertNotIn('Notepad', buoc)

    def test_may_chu_noi_search_console_vao_phong_website(self):
        p = next(x for x in srv.PHONG if x.ma == 'website')
        self.assertIsInstance(p.gsc, sc.SearchConsole)
        self.assertEqual(os.path.basename(p.gsc.khoa), 'search-console.khoa')
        self.assertEqual(os.path.dirname(p.gsc.khoa), srv.CONF_DIR)            # mã làm mới ngoài kho, cạnh các .khoa khác


if __name__ == '__main__':
    unittest.main()
