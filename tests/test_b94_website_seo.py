# -*- coding: utf-8 -*-
"""B94: phòng Website & SEO. Bộ từ khoá khu vực, lịch hai bài nháp mỗi tuần, kiểm bài Claude trả về (không giá tiền, không trỏ trang không có),
một lượt Claude không công cụ mỗi bài, duyệt đăng không ghi sang website (chỉ đổi trạng thái; sitemap có bài thì tự ghi đã lên), Search Console chưa nối.
Website giả và Claude giả: không gọi mạng thật."""
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import seo
from thienkhu.phong import website as ws

GOC_WEB = 'https://vi-du.test'
SITEMAP = ('<urlset><url><loc>https://vi-du.test</loc></url><url><loc>https://vi-du.test/about</loc></url>'
           '<url><loc>https://vi-du.test/thu-mua-phe-lieu-rach-gia</loc></url><url><loc>https://vi-du.test/blogs/bai-cu</loc></url></urlset>')
TRANG = '<html><head><title>Thu mua phế liệu</title><meta name="description" content="Mô tả trang"></head><body><main><h1>Thu mua phế liệu tận nơi</h1>' \
        '<p>Gọi 0900.000.000. Văn phòng ở khu vực ví dụ. Thu gom tận nơi miễn phí.</p>' + '<p>Chữ mô tả dịch vụ thật trên site. </p>' * 30 + \
        '<img src="/_next/image?url=%2Fblogs%2Fanh-bai.jpg&amp;w=640" alt="x"><script>var bi_mat=1</script></main></body></html>'


def bai_json(slug='thu-mua-phe-lieu-long-xuyen', them='', lk=('/thu-mua-phe-lieu-rach-gia', '/blogs/bai-cu')):
    noi = '## Thu mua phế liệu Long Xuyên\n\n' + 'Câu văn bình thường về dịch vụ thu gom tận nơi. ' * 40 + '\n\n' + \
          ' '.join('[trang %d](%s)' % (i, x) for i, x in enumerate(lk)) + them
    return json.dumps({'tieu_de': 'Thu mua phế liệu Long Xuyên tận nơi', 'mo_ta': 'Cần bán phế liệu ở Long Xuyên? Gọi để được thu gom tận nơi, báo giá nhanh qua Zalo.',
                       'slug': slug, 'noi_dung': noi, 'anh': '/blogs/anh-bai.jpg', 'the': ['phế liệu', 'Long Xuyên']}, ensure_ascii=False)


class Web:
    """Website giả: sitemap và các trang; đếm lần hỏi."""
    def __init__(self):
        self.sitemap, self.hoi = SITEMAP, []

    def __call__(self, url):
        self.hoi.append(url)
        return self.sitemap if url.endswith('/sitemap.xml') else TRANG


class BoTuKhoa(unittest.TestCase):
    def test_tu_khoa_chinh_hai_nhom_roi_tu_khoa_phu(self):
        """B214: từ khoá chính trước (hai nhóm, mỗi nhóm một trang đích), từ khoá phụ phế liệu sau và chỉ theo dõi."""
        bo = seo.bo_tu_khoa()
        self.assertEqual(len({c['ma'] for c in bo}), len(bo))
        self.assertEqual([c['phu'] for c in bo], sorted(c['phu'] for c in bo))
        self.assertEqual({c['trang'] for c in bo if not c['phu']}, {seo.TRANG_TIEU_HUY, seo.TRANG_Y_TE})
        self.assertEqual(seo.bo_tu_khoa(phu=False), [c for c in bo if not c['phu']])
        self.assertTrue(all(c['theo_doi'] for c in bo if c['phu']))
        self.assertEqual({c['cum'] for c in bo if not c['phu'] and c['theo_doi']}, set(seo.CHI_THEO_DOI))
        c = next(c for c in bo if c['cum'] == 'tiêu hủy tài liệu Kiên Giang')
        self.assertEqual((c['dia_danh'], c['nhom']), ('Kiên Giang', 'Tỉnh cũ'))
        self.assertEqual(next(c for c in bo if c['cum'] == 'dịch vụ tiêu hủy tài liệu')['dia_danh'], '')

    def test_khoa_b214_khong_phe_lieu_trong_tu_khoa_chinh_va_chu_de_blog(self):
        """B214 (chủ 22/12/2026): bỏ phế liệu khỏi trọng tâm SEO. Khoá lại để lần sửa sau không đưa phế liệu về."""
        chinh = [c['cum'] for c in seo.bo_tu_khoa(phu=False)]
        phu = [c['cum'] for c in seo.bo_tu_khoa() if c['phu']]
        self.assertFalse([x for x in chinh if 'phe lieu' in seo.bo_dau(x)])
        self.assertIn('thu mua phế liệu Rạch Giá', phu)
        self.assertTrue(all('phe lieu' in seo.bo_dau(x) for x in phu))
        for c in seo.CHU_DE_BLOG:
            self.assertNotIn('phe lieu', seo.bo_dau(c['cum']), c['cum'])
            self.assertIsNone(seo.XU_LY_CHAT_THAI.search(c['cum']), c['cum'])      # chủ đề không nói xử lý hay tiêu hủy chất thải
            self.assertIn(c['dich'], (seo.TRANG_TIEU_HUY, seo.TRANG_Y_TE))
        from thienkhu import reels
        self.assertFalse([c[0] for c in reels.CHU_DE if re.search(r'phe lieu|do cu', seo.bo_dau(c[2]))])
        loi = seo.loi_dan(seo.CHU_DE_BLOG[0], 'x', [], [], dich=seo.TRANG_TIEU_HUY)
        self.assertIn(seo.LUAT_PHE_LIEU, loi)
        self.assertIn(seo.LUAT_CHAT_THAI, loi)
        self.assertIn(seo.LUAT_CHAT_THAI, seo.loi_dan_video({'tieu_de': 'x'}, 'Rạch Giá', 'x', [], []))

    def test_chon_cum_theo_chu_de_moi_chu_de_mot_lan(self):
        bo, nhap = list(seo.CHU_DE_BLOG), []
        dv = []
        for _ in range(len(bo)):
            c = seo.chon_cum(bo, nhap)
            nhap.append({'cum_ma': c['ma']})
            dv.append(c['dich'])
        self.assertEqual(dv[:4], [seo.TRANG_TIEU_HUY, seo.TRANG_Y_TE] * 2)          # hai nhóm viết xen nhau
        self.assertEqual(len({n['cum_ma'] for n in nhap}), len(nhap))
        self.assertIsNone(seo.chon_cum(bo, nhap))                                      # hết chủ đề thì thôi, không viết trùng
        self.assertIsNone(seo.chon_cum([], []))

    def test_cong_kiem_chan_noi_xu_ly_chat_thai(self):
        # chủ 23/12: được nói xử lý chất thải y tế (nguy hại); không nói chất thải nguy hại chung chung hay công nghiệp
        bai = {'tieu_de': 'Phân loại chất thải y tế', 'mo_ta': 'x', 'noi_dung': 'Công ty xử lý chất thải nguy hại cho phòng khám.', 'anh': '/blogs/a.jpg'}
        chan = 'chất thải nguy hại chung chung'
        self.assertIn(chan, seo.kiem_dang(bai, []))
        self.assertIn(chan, seo.kiem_dang(dict(bai, noi_dung='Bên em tiêu hủy rác thải nguy hại.'), []))
        self.assertIn(chan, seo.kiem_dang(dict(bai, noi_dung='Bên em thu gom chất thải nguy hại công nghiệp.'), []))
        for ok in ('Công ty xử lý chất thải y tế nguy hại cho phòng khám.', 'Bên em xử lý rác thải y tế ở Rạch Giá.',
                   'Bên em tiêu hủy tài liệu và thu gom chất thải y tế.'):
            self.assertNotIn(chan, seo.kiem_dang(dict(bai, noi_dung=ok), []), ok)

    def test_lich_hai_bai_moi_tuan_va_khong_thu_lai_trong_ngay(self):
        thu_hai = time.mktime((2026, 12, 14, 9, 0, 0, 0, 0, -1))
        self.assertEqual(time.localtime(thu_hai).tm_wday, 0)
        self.assertTrue(seo.den_gio_viet([], [], thu_hai))
        self.assertFalse(seo.den_gio_viet([], [], thu_hai - 2 * 3600))            # trước 8h
        self.assertFalse(seo.den_gio_viet([], [], thu_hai + 86400))              # thứ Ba
        self.assertFalse(seo.den_gio_viet([], [thu_hai - 600], thu_hai))           # sáng nay đã thử (dù hỏng)
        thu_nam = thu_hai + 3 * 86400
        self.assertTrue(seo.den_gio_viet([{'tu_dong': True, 'luc': thu_hai}], [thu_hai], thu_nam))
        hai = [{'tu_dong': True, 'luc': thu_hai}, {'tu_dong': True, 'luc': thu_hai + 60}]
        self.assertFalse(seo.den_gio_viet(hai, [thu_hai], thu_nam))              # tuần này đủ hai bài


class DocBai(unittest.TestCase):
    TRANG = ['/', '/about', '/thu-mua-phe-lieu-rach-gia', '/blogs/bai-cu']

    def test_bai_dung_duoc_nhan(self):
        bai, ly = seo.doc_bai('```json\n%s\n```' % bai_json(), self.TRANG, ['/blogs/anh-bai.jpg'])
        self.assertEqual(ly, '')
        self.assertEqual(bai['slug'], 'thu-mua-phe-lieu-long-xuyen')
        self.assertEqual(bai['lien_ket'], ['/blogs/bai-cu', '/thu-mua-phe-lieu-rach-gia'])

    def test_bai_sai_bi_bo_kem_ly_do(self):
        for chu, tu in ((bai_json(them=' Giá chỉ từ 8.000đ/kg.'), 'giá tiền'), (bai_json(lk=('/khong-co', '/blogs/bai-cu')), 'không có trên site'),
                        (bai_json(lk=('/about',)), 'hai liên kết'), ('Xin lỗi, tôi không viết được.', 'đúng dạng'),
                        (bai_json(slug='bai-cu'), 'trùng')):
            bai, ly = seo.doc_bai(chu, self.TRANG, [], slug_cu=['bai-cu'])
            self.assertIsNone(bai)
            self.assertIn(tu, ly)

    def test_anh_ngoai_danh_sach_thi_lay_anh_co_san(self):
        bai, _ = seo.doc_bai(bai_json(), self.TRANG, ['/blogs/khac.jpg'])
        self.assertEqual(bai['anh'], '/blogs/khac.jpg')

    def test_chu_trang_bo_script_va_lay_anh_that(self):
        chu = seo.chu_trang(TRANG)
        self.assertIn('Thu mua phế liệu tận nơi', chu)
        self.assertNotIn('bi_mat', chu)
        self.assertEqual(seo.anh_trong(TRANG), ['/blogs/anh-bai.jpg'])
        self.assertEqual(seo.doc_sitemap(SITEMAP, GOC_WEB), self.TRANG)

    def test_schema_article(self):
        s = seo.schema_bai({'tieu_de': 'T', 'mo_ta': 'M', 'slug': 'a-b', 'anh': '/blogs/x.jpg'}, GOC_WEB, 'Công ty ví dụ')
        self.assertEqual((s['@type'], s['mainEntityOfPage'], s['image'], s['author']['name']), ('Article', GOC_WEB + '/blogs/a-b', GOC_WEB + '/blogs/x.jpg', 'Công ty ví dụ'))


class PhongWebsite(unittest.TestCase):
    def setUp(self):
        self.tep = os.path.join(TMP, 'website-seo-%d.json' % time.time_ns())
        self.web, self.goi = Web(), []

        def nghi(loi):
            self.goi.append(loi)
            return self.tra
        self.tra = (bai_json(), '')
        self.p = ws.Website(self.tep, goc=lambda: GOC_WEB, nghi=nghi, lay=self.web, ten_cong_ty=lambda: 'Công ty ví dụ', quan_tri=lambda: 'https://quan-tri.test/website')

    def test_chua_dat_dia_chi_thi_tat_va_khong_hoi_mang(self):
        p = ws.Website(self.tep, lay=self.web)
        tt = p.kiem(None, time.time())
        self.assertTrue(p.the(tt, time.time())['off'])
        self.assertEqual((p.lenh(tt), p.hen(tt, time.time()), self.web.hoi), ([], [], []))
        self.assertIn('error', p.lam('seo_viet', tt))

    def test_viet_mot_luot_duyet_roi_len_site(self):
        tt = self.p.kiem(None, time.time())
        self.assertEqual(tt['trang'], DocBai.TRANG)
        r = self.p.lam('seo_viet', tt)
        self.assertIn('Đã viết', r['msg'])
        self.assertEqual(len(self.goi), 1)                                    # đúng một lượt Claude cho một bài
        self.assertIn('Chữ mô tả dịch vụ thật trên site', self.goi[0])        # viết từ chữ lấy trên website
        self.assertIn('Không viết giá cả', self.goi[0])
        self.assertNotIn('bi_mat', self.goi[0])
        tt = self.p.kiem(tt, time.time())
        n = tt['nhap'][0]
        self.assertEqual((n['tt'], n['tu_dong'], len(tt['thu'])), ('nhap', True, 1))
        self.assertEqual(self.p.the(tt, time.time())['st'], 'wait')
        hoi = len(self.web.hoi)
        self.assertIn('Chép bài', self.p.lam('seo_dang', tt, n['ma'])['msg'])
        self.assertEqual(len(self.web.hoi), hoi)                                # duyệt đăng không gọi ra ngoài
        tt2 = self.p.kiem(tt, time.time())
        self.assertEqual(tt2['nhap'][0]['tt'], 'duyet')
        self.web.sitemap = SITEMAP.replace('</urlset>', '<url><loc>https://vi-du.test/blogs/%s</loc></url></urlset>' % n['slug'])
        tt3 = self.p.kiem(tt2, time.time())
        self.assertEqual(tt3['nhap'][0]['tt'], 'da-len')
        self.assertEqual(self.p.su_kien(tt2, tt3, time.time()), ['Bài "%s" đã lên website' % n['tieu_de']])
        self.assertIn('error', self.p.lam('seo_bo', tt3, n['ma']))             # bài đã lên site thì gỡ ở trang quản trị

    def test_viet_lai_va_bo(self):
        tt = self.p.kiem(None, time.time())
        self.p.lam('seo_viet', tt)
        tt = self.p.kiem(tt, time.time())
        ma = tt['nhap'][0]['ma']
        self.assertIn('error', self.p.lam('seo_sua', tt, ma))                  # thiếu điều cần sửa
        self.tra = (bai_json(slug='thu-mua-phe-lieu-long-xuyen-tan-noi'), '')
        self.assertIn('Đã viết lại', self.p.lam('seo_sua', tt, ma + ': nói thêm về thu gom tận nơi')['msg'])
        self.assertIn('nói thêm về thu gom tận nơi', self.goi[-1])
        tt = self.p.kiem(tt, time.time())
        self.assertEqual((tt['nhap'][0]['sua'], tt['nhap'][0]['slug'], len(tt['thu'])), (1, 'thu-mua-phe-lieu-long-xuyen-tan-noi', 1))
        self.assertIn('Đã bỏ', self.p.lam('seo_bo', tt, ma)['msg'])
        self.assertIn('error', self.p.lam('seo_dang', self.p.kiem(tt, time.time()), ma))
        for sai in ('', '../x', 'b12', 'b123456789; rm'):
            self.assertIn('error', self.p.lam('seo_bo', tt, sai))

    def test_claude_hong_thi_bao_va_khong_thu_lai_trong_ngay(self):
        self.tra = ('', 'Claude trên máy chủ dừng giữa chừng (mã 1).')
        thu_hai = time.mktime((2026, 12, 14, 9, 0, 0, 0, 0, -1))
        tt = self.p.kiem(None, thu_hai)
        self.assertEqual(self.p.hen(tt, thu_hai), ['seo_viet'])
        with mock.patch.object(ws.time, 'time', return_value=thu_hai):
            self.assertIn('dừng giữa chừng', self.p.lam('seo_viet', tt)['error'])
        tt = self.p.kiem(tt, thu_hai + 60)
        self.assertEqual((tt['nhap'], self.p.hen(tt, thu_hai + 60)), ([], []))
        self.tra = ('không phải JSON', '')
        with mock.patch.object(ws.time, 'time', return_value=thu_hai + 3 * 86400):
            self.assertIn('chưa dùng được', self.p.lam('seo_viet', tt)['error'])

    def test_xem_cho_man_website(self):
        tt = self.p.kiem(None, time.time())
        self.p.lam('seo_viet', tt)
        x = self.p.lam('seo_xem', self.p.kiem(tt, time.time()))['seo']
        self.assertEqual((x['goc'], x['quan_tri'], x['trang'], x['bai_site']), (GOC_WEB, 'https://quan-tri.test/website', 4, 1))
        self.assertFalse(x['gsc']['noi'])
        self.assertEqual(len(x['gsc']['buoc']), 3)
        self.assertEqual(sum(len(g['cum']) for g in x['tu_khoa']), len(seo.bo_tu_khoa()))
        self.assertIn('"@type": "Article"', x['nhap'][0]['schema'])
        self.assertTrue({'gbp', 'danh-gia', 'danh-ba'} <= {v['ma'] for v in x['ngoai_site']})


class LapVaoMayChu(unittest.TestCase):
    def test_phong_website_co_trong_may_chu_va_goi_claude_khong_cong_cu(self):
        p = next(x for x in mc.phong.PHONG if x.ma == 'website')
        self.assertEqual(mc.phong.WEB_URL, '')                                  # máy chủ thử không có website_url: phòng tắt
        with mock.patch.object(mc.tro_ly, 'dau_nao_nghi', return_value=('x', '')) as m:
            p.nghi_ai('lời dặn')
        self.assertEqual(m.call_args.kwargs.get('doc_kho'), False)             # KHONG_CONG_CU: không cấp công cụ nào cho phiên này
        self.assertEqual(m.call_args.kwargs.get('viec'), 'seo-blog')

    def test_ma_moi_khong_viet_cung_ten_cong_ty(self):
        for tep in ('van-phong/thienkhu/seo.py', 'van-phong/thienkhu/phong/website.py', 'van-phong/src/host-moi/man/website-seo.js'):
            with open(os.path.join(GOC, tep), encoding='utf-8') as f:
                chu = f.read().lower()
            for ten in (mc.nen.TEN_CONG_TY_MD.lower(), 'bảo long', 'baolong'):
                self.assertNotIn(ten, chu, tep)

    def test_man_website_co_trong_trang_host(self):
        with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
            chu = f.read()
        self.assertIn("ten:'website-seo'", chu)
        self.assertIn('.m-website-seo', chu)


if __name__ == '__main__':
    unittest.main()
