# -*- coding: utf-8 -*-
"""B99: vòng SEO hằng ngày. Bản đồ từ khoá (mỗi cụm một trang đích), luật chống ăn thịt từ khoá (vụ bài nháp "Thu mua phế liệu Rạch Giá" giành cụm
của trang /thu-mua-phe-lieu-rach-gia), chọn một việc mỗi ngày từ số liệu Search Console, đo trước và sau, báo cáo tuần, đối chiếu tên và số điện thoại,
gợi ý chữ cho video Reel. Website, Claude, Search Console và cổng ghi đều giả: không gọi mạng thật."""
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import ghi_an_toan as gat, seo, seo_ngay as sn
from thienkhu.phong import website as ws
from test_b94_website_seo import GOC_WEB, TRANG, bai_json
from test_b97_blog_tu_dang import THU_HAI, Cong

SITEMAP = ''.join('<url><loc>%s%s</loc></url>' % (GOC_WEB, p) for p in (
    '', '/about', '/thu-mua-phe-lieu-rach-gia', '/tieu-huy-tai-lieu-an-giang', '/blogs/bai-cu', '/blogs/tieu-huy-tai-lieu-kien-giang-nay-thuoc-an-giang'))
TIEU = {'/': 'Thu Mua Phế Liệu Tiêu Hủy Tài Liệu An Giang | Công ty ví dụ', '/thu-mua-phe-lieu-rach-gia': 'Thu Mua Phế Liệu Rạch Giá, Kiên Giang | Công ty ví dụ',
        '/tieu-huy-tai-lieu-an-giang': 'Tiêu Hủy Tài Liệu An Giang, Kiên Giang | Công ty ví dụ'}
SCHEMA = '<script type="application/ld+json">{"@graph":[{"@type":"LocalBusiness"},{"@type":"Service"},{"@type":"FAQPage"}]}</script>'
# bảng Search Console như seo.bang_gsc trả: [cụm/trang, vị trí 7 ngày, 28 ngày, xu hướng, hiện 28 ngày, nhấp 28 ngày]
BANG = {'hien': 1389, 'nhap': 43, 'co_so': 2,
        'tu_khoa': [['tiêu hủy tài liệu Kiên Giang', '19,6', '11,6', 'Xuống 8,0 bậc', '56', '0'], ['tiêu hủy tài liệu An Giang', '85,0', '66,8', 'Xuống 18,2 bậc', '4', '0']],
        'tu_khoa_phu': [['thu mua phế liệu Kiên Giang', '19,6', '11,6', 'Xuống 8,0 bậc', '90', '3']],
        'trang': [['/', '6,6', '5,3', 'Xuống 1,3 bậc', '442', '8'], ['/tieu-huy-tai-lieu-an-giang', '5,3', '6,3', 'Lên 1,0 bậc', '172', '7']]}
AN_THIT = {'tieu_de': 'Tiêu hủy tài liệu Rạch Giá: hủy kín tận nơi', 'slug': 'tieu-huy-tai-lieu-rach-gia-huy-kin-tan-noi', 'cum_ma': 'tieu-huy-2'}


def tieu_site():
    return dict({p: '' for p in ('/blogs/bai-cu', '/blogs/tieu-huy-tai-lieu-kien-giang-nay-thuoc-an-giang')}, **TIEU)


class Web:
    """Website giả: mỗi trang có tiêu đề riêng (trang dịch vụ khu vực có schema), bài blog dùng trang mẫu."""
    def __init__(self):
        self.hoi = []

    def __call__(self, url):
        self.hoi.append(url)
        if url.endswith('/sitemap.xml'):
            return '<urlset>' + SITEMAP + '</urlset>'
        p = url[len(GOC_WEB):] or '/'
        return TRANG.replace('<title>Thu mua phế liệu</title>', '<title>%s</title>' % TIEU.get(p, 'Bài')) + (SCHEMA if p in TIEU and p != '/' else '')


class Gsc:
    def __init__(self, tt='ok'):
        self.tt = tt

    def kiem(self, now):
        return {'tt': self.tt, 'bang': BANG if self.tt == 'ok' else {}}


class BanDoB99(unittest.TestCase):
    def setUp(self):
        self.bd = sn.ban_do(tieu_site(), BANG)
        self.c = {c['cum']: c for c in self.bd}

    def test_moi_cum_mot_trang_dich_la_trang_cua_nhom(self):
        """B214: mỗi cụm của bộ từ khoá theo dõi một dòng; trang đích là trang dịch vụ của nhóm khi site có trang đó."""
        self.assertEqual(len(self.bd), len(seo.bo_tu_khoa()))
        self.assertEqual(self.c['tiêu hủy tài liệu Rạch Giá']['dich'], '/tieu-huy-tai-lieu-an-giang')
        self.assertEqual(self.c['dịch vụ tiêu hủy tài liệu']['dich'], '/tieu-huy-tai-lieu-an-giang')
        self.assertEqual(self.c['thu mua phế liệu Kiên Giang']['dich'], '/thu-mua-phe-lieu-rach-gia')
        self.assertEqual(self.c['thu gom chất thải y tế An Giang']['dich'], '')                  # site giả chưa có trang chất thải y tế
        self.assertEqual(self.c['tiêu hủy tài liệu Kiên Giang']['trung'], ['/blogs/tieu-huy-tai-lieu-kien-giang-nay-thuoc-an-giang'])
        self.assertEqual((self.c['tiêu hủy tài liệu Kiên Giang']['hien'], self.c['tiêu hủy tài liệu Kiên Giang']['vt7']), (56, 19.6))
        self.assertEqual(self.c['thu mua phế liệu Kiên Giang']['hien'], 90)                       # từ khoá phụ lấy số ở bảng riêng
        self.assertTrue(self.c['thu mua phế liệu Kiên Giang']['phu'])

    def test_bai_nhap_rach_gia_an_thit_trang_tieu_huy(self):
        self.assertEqual(sn.an_thit(AN_THIT['tieu_de'], AN_THIT['slug'], AN_THIT['cum_ma'], self.bd), ('/tieu-huy-tai-lieu-an-giang', 'tiêu hủy tài liệu Rạch Giá'))
        # nhắm chủ đề khác nhưng tiêu đề có dịch vụ và địa danh của trang khu vực
        self.assertEqual(sn.an_thit('Tiêu hủy hồ sơ ở Kiên Giang nay thuộc An Giang', 'x', 'th-0', self.bd)[0], '/tieu-huy-tai-lieu-an-giang')
        self.assertEqual(sn.an_thit('Thu mua phế liệu Rạch Giá tận nơi', 'x', 'th-0', self.bd)[0], '/thu-mua-phe-lieu-rach-gia')     # cụm phụ cũng được giữ
        self.assertIsNone(sn.an_thit('Cách lập danh mục hồ sơ trước khi đem hủy', 'cach-lap-danh-muc-ho-so', 'th-0', self.bd))
        self.assertIsNone(sn.an_thit('Bài nào đó', 'bai-cu', 'tieu-huy-0', [dict(self.c['tiêu hủy tài liệu An Giang'], dich='/blogs/bai-cu')]))   # chính nó
        loi = seo.loi_dan(seo.CHU_DE_BLOG[0], 'x', [], [], dich=seo.TRANG_TIEU_HUY)
        self.assertIn('liên kết tới trang dịch vụ /tieu-huy-tai-lieu-an-giang', loi)
        self.assertIn('tiêu hủy chứng từ kế toán', loi)                                              # tiêu đề không được chứa cụm của trang đích
        # chủ 23/12: được viết xử lý chất thải y tế; lời dặn mang luật đó, và cổng kiểm vẫn chặn chất thải nguy hại chung chung
        loi_y_te = seo.loi_dan(seo.BAI_Y_TE[0], 'x', [], [], dich=seo.TRANG_Y_TE)
        self.assertIn(seo.LUAT_CHAT_THAI, loi_y_te)
        self.assertIsNone(seo.XU_LY_CHAT_THAI.search(loi_y_te.split('=== TRANG')[0].replace(seo.LUAT_CHAT_THAI, '')))

    def test_chon_viec_tac_dong_lon_nhat_khong_lap_de_xuat(self):
        u = sn.ung_vien(self.bd, BANG, {'/tieu-huy-tai-lieu-an-giang': ['FAQPage']})
        loai = {(x['loai'], x['muc'] or x['cum']) for x in u}
        for k in (('tieu-de', '/'), ('trung', '/tieu-huy-tai-lieu-an-giang'), ('noi-dung', '/tieu-huy-tai-lieu-an-giang'), ('schema', '/tieu-huy-tai-lieu-an-giang'),
                  ('trang-dich-vu', seo.TRANG_Y_TE)):
            self.assertIn(k, loai)
        self.assertNotIn(('tieu-de', '/tieu-huy-tai-lieu-an-giang'), loai)        # 7/172 lượt bấm là 4%: không đề xuất
        self.assertFalse([x for x in u if x['tu_dong'] or x['loai'] == 'bai-moi'])     # B214: vòng ngày không viết bài; bài viết theo lịch và chủ đề
        self.assertFalse([x for x in u if 'phe lieu' in seo.bo_dau(x['cum'])])          # từ khoá phụ không ra việc nội dung
        a = sn.chon(u, [], THU_HAI)
        self.assertEqual((a['loai'], a['muc']), ('tieu-de', '/'))
        self.assertIn('442 lượt hiện', a['chu'])
        b = sn.chon(u, [dict(a, luc=THU_HAI)], THU_HAI + 86400)
        self.assertEqual(b['loai'], 'trung')                                         # đề xuất hôm qua không nêu lại
        self.assertEqual(sn.chon(u, [dict(a, luc=THU_HAI)], THU_HAI + 15 * 86400)['loai'], 'tieu-de')
        self.assertIsNone(sn.chon([], [], THU_HAI))

    def test_do_truoc_va_sau_7_ngay(self):
        v = {'loai': 'trung', 'muc': '/tieu-huy-tai-lieu-an-giang', 'cum': 'tiêu hủy tài liệu Kiên Giang', 'luc': THU_HAI, 'sau': None}
        v['truoc'] = sn.do(v, self.bd, BANG)
        self.assertEqual(v['truoc'], {'vt7': 19.6, 'vt28': 11.6, 'hien': 56, 'nhap': 0})
        self.assertFalse(sn.do_lai([v], self.bd, BANG, THU_HAI + 6 * 86400))
        self.assertTrue(sn.do_lai([v], self.bd, BANG, THU_HAI + 7 * 86400))
        self.assertEqual(v['sau']['hien'], 56)
        self.assertEqual(sn.do({'muc': '/', 'cum': ''}, self.bd, BANG)['hien'], 442)

    def test_nap_va_reel(self):
        gbp = [{'ma': 'ten', 'chu': 'Công ty ví dụ'}, {'ma': 'sdt', 'chu': '0900000000'}]
        self.assertEqual(sn.nap_lech(gbp, 'Công Ty Ví Dụ', '+84 900 000 000'), [])
        self.assertEqual(len(sn.nap_lech(gbp, 'Trang khác', '0911111111')), 2)
        self.assertEqual(sn.nap_lech([], 'x', '1'), [])
        r = sn.reel(self.bd, gbp)
        self.assertEqual(len(r), len(seo.CHINH))                                     # B214: hai nhóm chính, không gợi ý cho phế liệu
        self.assertEqual(r[0]['tieu_de'], 'Tiêu hủy tài liệu An Giang')               # địa danh nhiều lượt tìm nhất, tên mới (không dùng tên tỉnh cũ)
        self.assertEqual(r[1]['tieu_de'], 'Thu gom chất thải y tế ở Rạch Giá, An Giang')  # chưa có lượt tìm: Rạch Giá
        for x in r:
            self.assertIn('0900000000', x['mo_ta'])
            self.assertEqual(set(re.findall(r'\d+', x['mo_ta'])), {'0900000000'})       # không số liệu nào ngoài số điện thoại của site


class VongNgayB99(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.tep = os.path.join(self.goc, 'website-seo.json')
        self.web, self.cong, self.claude = Web(), Cong(), []

        def nghi(loi):
            self.claude.append(loi)
            return bai_json(slug='thu-mua-phe-lieu-long-xuyen-%d' % len(self.claude)), ''
        self.p = ws.Website(self.tep, goc=lambda: GOC_WEB, nghi=nghi, lay=self.web, ten_cong_ty=lambda: 'Công ty ví dụ', ghi=self.cong, gsc=Gsc())
        # bài nháp hôm qua giành cụm của trang Rạch Giá, như sổ thật ngày 14/12/2026
        gat.ghi_json(self.tep, {'nhap': [dict(AN_THIT, ma='b1797210045351', tt='nhap', cum='thu mua phế liệu Rạch Giá', luc=THU_HAI - 86400, mo_ta='m',
                                              noi_dung='[a](/thu-mua-phe-lieu-rach-gia) [b](/blogs/bai-cu)', anh='/blogs/anh-bai.jpg', tu_dong=True)], 'thu': [THU_HAI - 86400]}, ma_hoa='utf-8')

    def luot(self, now, tt=None):
        tt = self.p.kiem(tt, now)
        hen = self.p.hen(tt, now)
        with mock.patch.object(ws.time, 'time', return_value=now):
            for lenh in hen:
                self.p.lam(lenh, tt)
        return hen, self.p.kiem(tt, now)

    def test_vong_ngay_giu_bai_an_thit_lam_mot_viec_ghi_ban_do_va_bao_cao_tuan(self):
        hen, tt = self.luot(THU_HAI)
        self.assertEqual(hen[:2], ['seo_ngay', 'seo_viet'])
        n = next(x for x in tt['nhap'] if x['ma'] == 'b1797210045351')
        self.assertEqual(n['tt'], 'truot')
        self.assertIn('ăn thịt từ khoá', n['ly'])
        self.assertFalse(self.cong.dang())                                            # bài ăn thịt không được đăng
        so = gat.doc_json(self.tep)[0]
        self.assertEqual([v['loai'] for v in so['viec']], ['an-thit', 'tieu-de'])
        self.assertEqual(so['viec'][1]['truoc']['hien'], 442)
        self.assertEqual(so['ngay_seo'], time.strftime('%Y-%m-%d', time.localtime(THU_HAI)))
        moi = [x for x in tt['nhap'] if x['ma'] != 'b1797210045351']
        self.assertEqual(len(moi), 1)                                                 # lượt viết thứ Hai vẫn chạy, theo chủ đề blog đầu tiên (B214)
        self.assertEqual(moi[0]['cum_ma'], seo.CHU_DE_BLOG[0]['ma'])
        self.assertIn('liên kết tới trang dịch vụ /tieu-huy-tai-lieu-an-giang', self.claude[0])
        bd = gat.doc_json(os.path.join(self.goc, 'seo-ban-do.json'))[0]
        self.assertEqual(next(c for c in bd['cum'] if c['ma'] == 'phe-lieu-0')['dich'], '/thu-mua-phe-lieu-rach-gia')
        self.assertEqual(bd['thieu_schema'], {})
        bt = gat.doc_json(os.path.join(self.goc, 'seo-tuan.json'))[0]['tuan'][0]
        self.assertEqual((bt['tuan'], bt['hien'], bt['nhap']), ('2026-12-14', 1389, 43))
        self.assertEqual(bt['tu_khoa'][0]['cum'], 'tiêu hủy tài liệu Kiên Giang')
        self.assertEqual([c['cum'] for c in bt['tu_khoa_phu']][:1], ['thu mua phế liệu Kiên Giang'])      # từ khoá phụ ở mục riêng
        self.assertFalse(any('442 lượt hiện' in x for x in bt['viec_chu']))           # B144: sửa tiêu đề là việc máy, không phải của chủ
        hs = gat.doc_json(os.path.join(self.goc, 'seo', 'hang-sua.json'))[0]['viec']
        self.assertEqual([(v['loai'], v['trang']) for v in hs], [('tieu-de', '/')])
        self.assertTrue(any('Google Maps' in x for x in bt['viec_chu']))
        x = self.p.lam('seo_xem', tt)['seo']['ngay']
        self.assertTrue(x['chay'])
        self.assertEqual(x['tuan']['tuan'], '2026-12-14')
        self.assertEqual(len(x['reel']), len(seo.CHINH))
        self.assertEqual(len(x['ban_do']), len(seo.bo_tu_khoa()))
        # cùng ngày không chạy lại; hôm sau chạy, đề xuất hôm qua không nêu lại
        self.assertNotIn('seo_ngay', self.p.hen(tt, THU_HAI + 3600))
        hen, tt = self.luot(THU_HAI + 86400, tt)
        self.assertIn('seo_ngay', hen)
        so = gat.doc_json(self.tep)[0]
        self.assertEqual(so['viec'][-1]['loai'], 'trung')
        self.assertEqual(so['viec'][-1]['kq'], sn.KQ['sua'])

    def test_ngay_khong_co_de_xuat_moi_thi_khong_tu_viet_bai(self):
        """B214: cụm nào cũng thuộc trang dịch vụ của nhóm, nên vòng ngày không viết bài; bài viết theo lịch thứ Hai, thứ Năm."""
        now = THU_HAI + 86400                                                         # thứ Ba: hôm nay chưa viết, tuần còn chỗ
        tt = self.p.kiem(None, now)
        da = [{'loai': u['loai'], 'muc': u['muc'], 'cum': u['cum'], 'luc': now - 3600, 'tu_dong': False, 'chu': u['chu']}
              for u in sn.ung_vien(sn.ban_do(tieu_site(), BANG), BANG, {})]
        so = gat.doc_json(self.tep)[0]
        so['viec'] = da
        gat.ghi_json(self.tep, so, ma_hoa='utf-8')
        with mock.patch.object(ws.time, 'time', return_value=now):
            self.assertIn('không còn việc nào mới', self.p.lam('seo_ngay', tt)['msg'])
        self.assertEqual(len(self.claude), 0)

    def test_chua_noi_search_console_thi_khong_chay_vong_ngay(self):
        p = ws.Website(self.tep, goc=lambda: GOC_WEB, lay=self.web, gsc=Gsc('chua-noi'))
        self.assertNotIn('seo_ngay', p.hen(p.kiem(None, THU_HAI), THU_HAI))
        self.assertNotIn('seo_ngay', self.p.hen(self.p.kiem(None, THU_HAI - 2 * 3600), THU_HAI - 2 * 3600))     # trước 8 giờ

    def test_cong_dang_chan_bai_an_thit(self):
        tt = self.p.kiem(None, THU_HAI)
        with mock.patch.object(ws.time, 'time', return_value=THU_HAI):
            r = self.p.lam('seo_dang', tt, 'b1797210045351')
        self.assertIn('ăn thịt từ khoá', r['error'])
        self.assertFalse(self.cong.dang())
        self.assertEqual(gat.doc_json(self.tep)[0]['nhap'][0]['tt'], 'truot')

    def test_claude_viet_bai_an_thit_thi_bo(self):
        self.p.nghi_ai = lambda loi: (bai_json(slug='thu-mua-phe-lieu-rach-gia-moi').replace('Thu mua phế liệu Long Xuyên tận nơi', 'Thu mua phế liệu Rạch Giá tận nơi'), '')
        tt = self.p.kiem(None, THU_HAI)
        with mock.patch.object(ws.time, 'time', return_value=THU_HAI):
            r = self.p.lam('seo_viet', tt)
        self.assertIn('ăn thịt từ khoá', r['error'])
        self.assertEqual(len(gat.doc_json(self.tep)[0]['nhap']), 1)


class TrongAppB99(unittest.TestCase):
    def test_the_seo_hang_ngay_mo_trong_app_khong_lien_ket_ra_ngoai(self):
        """Luật chủ 14/12/2026: mọi thứ người dùng thấy nằm trong app, không bắt mở 127.0.0.1 trên trình duyệt."""
        js = io.open(os.path.join(GOC, 'van-phong', 'src', 'host-moi', 'man', 'website-seo.js'), encoding='utf-8').read()
        the = js[js.index('function ngay('):js.index('function blog(')]
        self.assertNotIn('href', the)
        self.assertNotIn('target=', the)
        for chu in (the, open(sn.__file__, encoding='utf-8').read()):
            self.assertNotIn('127.0.0.1', chu)
            self.assertNotIn('8765', chu)
