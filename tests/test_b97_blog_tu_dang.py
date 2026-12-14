# -*- coding: utf-8 -*-
"""B97: phòng Website & SEO tự đăng blog qua cổng ghi của hệ thống quản trị (chủ 13/12/2026 "tự làm hết đi").
Chưa có khoá hay Render chưa nhận khoá: chỉ soạn nháp như B94, thẻ Chưa nối có ba bước. Nối được: bài nằm trên màn 24 giờ, rồi tự đăng sau cổng kiểm
(không giá, không giấy phép hay chứng nhận, liên kết nội bộ đúng, có ảnh), tối đa 2 bài một tuần, nút tạm dừng, ẩn hay hiện lại (không xoá), kiểm bài
sống trên site rồi đưa bài lên đầu danh sách cho Facebook. Website, Claude và cổng ghi đều giả: không gọi mạng thật."""
import http.server
import threading
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import ke_toan, seo
from thienkhu.phong import website as ws
from test_b94_website_seo import GOC_WEB, SITEMAP, Web, bai_json

THU_HAI = time.mktime((2026, 12, 14, 9, 0, 0, 0, 0, -1))        # thứ Hai, 9 giờ


class Cong:
    """Cổng ghi giả: GET /posts, POST /posts, POST /posts/<id>/status. ma: mã trả cho mọi lời gọi khi khác 200 (0 = chưa có khoá,
    404 = Render chưa nhận khoá); hong: mã trả cho lời gọi ghi (None = đứt mạng)."""
    def __init__(self, ma=200):
        self.ma, self.goi, self.bai, self.hong = ma, [], {}, 'khong'

    def __call__(self, phuong, duong, than=None):
        self.goi.append((phuong, duong, than))
        if self.ma != 200:
            return self.ma, None
        if phuong == 'GET':
            return 200, {'v': 1, 'posts': [dict(b, id=i) for i, b in self.bai.items()]}
        if self.hong != 'khong':
            return self.hong, None
        if duong == '/posts':
            moi = than['id'] not in self.bai
            self.bai.setdefault(than['id'], {'slug': than['slug'], 'status': than['status'], 'version': 1, 'hub': True})
            return (201 if moi else 200), {'id': than['id'], 'created': moi}
        b = self.bai[duong.split('/')[2]]
        if b['version'] != than['version']:
            return 409, {'error': 'cũ'}
        b.update(status=than['status'], version=b['version'] + 1)
        return 200, {'id': duong.split('/')[2], 'version': b['version']}

    def dang(self):
        return [c for c in self.goi if c[0] == 'POST' and c[1] == '/posts']


class KiemDangB97(unittest.TestCase):
    TRANG = ['/', '/thu-mua-phe-lieu-rach-gia', '/blogs/bai-cu']

    def bai(self, them='', anh='/blogs/anh-bai.jpg'):
        return {'tieu_de': 'Thu mua phế liệu Long Xuyên', 'mo_ta': 'Mô tả', 'anh': anh,
                'noi_dung': 'Chữ thường. ' + them + ' [a](/thu-mua-phe-lieu-rach-gia) [b](/blogs/bai-cu)'}

    def test_bai_dung_qua_cong(self):
        self.assertEqual(seo.kiem_dang(self.bai(), self.TRANG), '')

    def test_chan_giay_phep_chung_nhan_xep_hang_mdx_va_thieu_anh(self):
        for them, tu in (('Công ty áp dụng ISO 14001.', 'ISO'), ('Hệ thống đạt chuẩn môi trường.', 'đạt chuẩn'), ('Có giấy phép môi trường.', 'giấy phép'), ('Uy tín #1 tại An Giang.', '#1'),
                         ('Đơn vị hàng đầu.', 'hàng đầu'), ('Được cấp chứng nhận.', 'chứng nhận'), ('Giá chỉ từ 8.000đ/kg.', 'giá tiền'),
                         ('Ký hiệu <b>đậm</b>.', '< > { }'), ('Biến {x}.', '< > { }')):
            self.assertIn(tu, seo.kiem_dang(self.bai(them), self.TRANG), them)
        self.assertIn('ảnh', seo.kiem_dang(self.bai(anh=''), self.TRANG))
        self.assertIn('ảnh', seo.kiem_dang(self.bai(anh='//ngoai.test/a.jpg'), self.TRANG))
        self.assertIn('không có trên site', seo.kiem_dang(self.bai(), ['/', '/blogs/bai-cu']))      # trang bị gỡ khỏi sitemap sau khi soạn

    def test_bai_claude_viet_nhac_chung_nhan_thi_bo_ngay(self):
        bai, ly = seo.doc_bai(bai_json(them=' Chúng tôi theo ISO 14001.'), ['/', '/about', '/thu-mua-phe-lieu-rach-gia', '/blogs/bai-cu'], ['/blogs/anh-bai.jpg'])
        self.assertIsNone(bai)
        self.assertIn('ISO', ly)
        self.assertIn('Không bao giờ nhắc giấy phép', seo.loi_dan(seo.bo_tu_khoa()[0], 'x', [], []))

    def test_dau_tuan_la_thu_hai_0_gio(self):
        self.assertEqual(seo.dau_tuan(THU_HAI + 3 * 86400 + 5), THU_HAI - 9 * 3600)


class TuDangB97(unittest.TestCase):
    def setUp(self):
        self.tep = os.path.join(TMP, 'website-b97-%d.json' % time.time_ns())
        self.web, self.cong, self.so_bai = Web(), Cong(), 0

        def nghi(loi):
            self.so_bai += 1
            return bai_json(slug='thu-mua-phe-lieu-long-xuyen-%d' % self.so_bai), ''
        self.p = ws.Website(self.tep, goc=lambda: GOC_WEB, nghi=nghi, lay=self.web, ten_cong_ty=lambda: 'Công ty ví dụ', ghi=self.cong,
                            tu_dang=lambda: True)     # luật 14/12/2026: tự đăng blog tắt mặc định; bài này kiểm khi chủ bật

    def viet(self, now, tt=None):
        tt = self.p.kiem(tt, now)
        with mock.patch.object(ws.time, 'time', return_value=now):
            self.assertIn('msg', self.p.lam('seo_viet', tt))
        return self.p.kiem(tt, now)

    def luot(self, tt, now):
        """Một lượt của vòng phòng: hỏi thăm rồi làm việc tới giờ (như may_chu.phong.phong_luot)."""
        tt = self.p.kiem(tt, now)
        with mock.patch.object(ws.time, 'time', return_value=now):
            for lenh in self.p.hen(tt, now):
                self.p.lam(lenh, tt)
        return self.p.kiem(tt, now)

    def test_chua_co_khoa_hay_render_chua_nhan_khoa_thi_chi_soan_nhap(self):
        for ma, noi in ((0, 'chua-khoa'), (404, 'chua-dan'), (None, 'mat-mang')):
            cong = Cong(ma)
            p = ws.Website(self.tep + str(ma), goc=lambda: GOC_WEB, nghi=lambda loi: (bai_json(), ''), lay=self.web, ghi=cong, tu_dang=lambda: True)
            tt = p.kiem(None, THU_HAI)
            self.assertEqual(tt['noi'], noi)
            self.assertEqual(p.hen(tt, THU_HAI), ['seo_viet'])
            with mock.patch.object(ws.time, 'time', return_value=THU_HAI):
                p.lam('seo_viet', tt)
            tt = p.kiem(tt, THU_HAI + 3 * 86400)
            self.assertNotIn('seo_tu_dang', p.hen(tt, THU_HAI + 3 * 86400))
            self.assertIn('Chép bài', p.lam('seo_dang', tt, tt['nhap'][0]['ma'])['msg'])        # Duyệt đăng như B94
            x = p.lam('seo_xem', tt)['seo']['blog']
            self.assertEqual((x['noi'], x['chu'], len(x['buoc']), x['render']), (noi, ws.NOI_CHU[noi], 3, ws.RENDER))
            self.assertIn('HUB_WRITE_TOKEN', ' '.join(x['buoc']))
            self.assertFalse([c for c in cong.goi if c[0] != 'GET'])                          # không ghi gì sang hệ thống quản trị
        self.assertEqual(ws.Website(self.tep, goc=lambda: GOC_WEB, lay=self.web).kiem(None, THU_HAI)['noi'], 'tat')

    def test_bai_nam_tren_man_24_gio_roi_tu_dang_va_len_site(self):
        tt = self.viet(THU_HAI)
        n = tt['nhap'][0]
        self.assertEqual(tt['noi'], 'ok')
        x = self.p.lam('seo_xem', tt)['seo']
        self.assertEqual((x['nhap'][0]['hen'], x['nhap'][0]['tt_chu']), (n['luc'] + 86400, 'Tự đăng khi tới giờ'))
        tt = self.luot(tt, THU_HAI + 23 * 3600)
        self.assertEqual((self.cong.dang(), tt['nhap'][0]['tt']), ([], 'nhap'))             # chưa đủ 24 giờ: chưa đăng
        tt = self.luot(tt, THU_HAI + 86400 + 60)
        [(_, _, than)] = self.cong.dang()
        self.assertEqual((than['slug'], than['title'], than['status'], than['author'], than['image']), (n['slug'], n['tieu_de'], 'PUBLISHED', 'Công ty ví dụ', n['anh']))
        self.assertEqual(than['content'], n['noi_dung'])
        self.assertEqual(than['id'], str(ws.uuid.uuid5(ws.uuid.NAMESPACE_URL, 'may-chu-blog:' + n['ma'])))
        n = tt['nhap'][0]
        self.assertEqual((n['tt'], n['ma_web']), ('da-dang', than['id']))
        self.assertEqual(self.p.blog(), [GOC_WEB + '/blogs/bai-cu'])                         # chưa thấy trên site: Facebook chưa dẫn
        self.web.sitemap = SITEMAP.replace('</urlset>', '<url><loc>%s/blogs/%s</loc></url></urlset>' % (GOC_WEB, n['slug']))
        tt2 = self.p.kiem(tt, THU_HAI + 90000)
        self.assertEqual(tt2['nhap'][0]['tt'], 'da-len')
        self.assertIn(GOC_WEB + '/blogs/' + n['slug'], self.web.hoi)                          # đã mở trang bài trên site
        self.assertEqual(self.p.blog()[0], GOC_WEB + '/blogs/' + n['slug'])                  # bài mới lên đầu cho phần Facebook
        self.assertEqual(self.p.su_kien(tt, tt2, THU_HAI + 90000), ['Bài "%s" đã lên website' % n['tieu_de']])
        self.assertIn('error', self.p.lam('seo_bo', tt2, n['ma']))                           # đã lên site thì chỉ ẩn được, không bỏ

    def test_toi_da_hai_bai_mot_tuan(self):
        tt = self.viet(THU_HAI)
        tt = self.viet(THU_HAI + 3 * 86400, tt)                  # thứ Năm
        tt = self.viet(THU_HAI + 3 * 86400 + 60, tt)             # bấm Viết một bài nháp ngay: bài thứ ba trong tuần
        self.assertEqual(len(tt['nhap']), 3)
        now = THU_HAI + 5 * 86400                                # thứ Bảy: cả ba bài đã quá 24 giờ
        for _ in range(3):
            tt = self.luot(tt, now)
        self.assertEqual(len(self.cong.dang()), 2)
        self.assertNotIn('seo_tu_dang', self.p.hen(tt, now))
        con = next(n for n in tt['nhap'] if n['tt'] == 'nhap')
        with mock.patch.object(ws.time, 'time', return_value=now):
            self.assertIn('đủ 2 bài', self.p.lam('seo_dang', tt, con['ma'])['error'])        # Đăng ngay cũng giữ trần
            self.assertIn('đủ 2 bài', self.p.lam('seo_tu_dang', tt)['error'])
        self.luot(tt, THU_HAI + 7 * 86400 + 60)                  # tuần sau
        self.assertEqual(len(self.cong.dang()), 3)

    def test_dang_ngay_truoc_gio_hen(self):
        tt = self.viet(THU_HAI)
        with mock.patch.object(ws.time, 'time', return_value=THU_HAI + 60):
            r = self.p.lam('seo_dang', tt, tt['nhap'][0]['ma'])
        self.assertIn('Đã đăng', r['msg'])
        self.assertEqual(len(self.cong.dang()), 1)

    def test_tam_dung_thi_khong_dang(self):
        tt = self.viet(THU_HAI)
        self.assertIn('Đã tạm dừng', self.p.lam('seo_tam_dung', tt)['msg'])
        tt = self.luot(tt, THU_HAI + 2 * 86400)
        self.assertEqual((self.cong.dang(), tt['tam_dung']), ([], True))
        self.assertIn('Bật lại tự đăng blog', [x[1] for x in self.p.lenh(tt)])
        self.assertIn('tạm dừng', self.p.lam('seo_tu_dang', tt)['error'])
        self.assertIn('Đã bật lại', self.p.lam('seo_tam_dung', tt)['msg'])
        self.luot(tt, THU_HAI + 2 * 86400)
        self.assertEqual(len(self.cong.dang()), 1)

    def test_loi_mang_thu_lai_cung_ma_khong_ra_bai_doi(self):
        tt = self.viet(THU_HAI)
        self.cong.hong = None
        now = THU_HAI + 86400 + 60
        tt = self.luot(tt, now)
        self.assertEqual((tt['nhap'][0]['tt'], tt['nhap'][0]['thu_dang']), ('nhap', 1))
        tt = self.luot(tt, now + 3600)
        tt = self.luot(tt, now + 7200)
        self.assertEqual(tt['nhap'][0]['tt'], 'khong-ro')                                   # quá 3 lần: thôi, báo chủ
        self.assertIn('chưa thấy trên site', ' '.join(x['text'] for x in self.p.can_de_y(tt, now + 7200)))
        self.assertEqual(len({c[2]['id'] for c in self.cong.dang()}), 1)                    # mọi lần gửi cùng một mã bài
        self.cong.hong = 'khong'                                                             # mạng lại: bài gửi được thật lúc trước thì lên site
        self.web.sitemap = SITEMAP.replace('</urlset>', '<url><loc>%s/blogs/%s</loc></url></urlset>' % (GOC_WEB, tt['nhap'][0]['slug']))
        self.assertEqual(self.p.kiem(tt, now + 9000)['nhap'][0]['tt'], 'da-len')

    def test_cong_kiem_luc_dang_truot_thi_khong_gui(self):
        tt = self.viet(THU_HAI)
        self.web.sitemap = SITEMAP.replace('<url><loc>https://vi-du.test/thu-mua-phe-lieu-rach-gia</loc></url>', '')      # trang được dẫn tới đã gỡ
        tt = self.luot(tt, THU_HAI + 86400 + 60)
        self.assertEqual((self.cong.dang(), tt['nhap'][0]['tt']), ([], 'truot'))
        self.assertIn('không có trên site', tt['nhap'][0]['ly'])
        self.assertIn('không được đăng', ' '.join(x['text'] for x in self.p.can_de_y(tt, THU_HAI + 86400 + 60)))

    def test_he_thong_quan_tri_tu_choi_bai(self):
        tt = self.viet(THU_HAI)
        self.cong.hong = 409
        tt = self.luot(tt, THU_HAI + 86400 + 60)
        self.assertEqual(tt['nhap'][0]['tt'], 'truot')
        self.assertIn('không nhận bài', tt['nhap'][0]['ly'])

    def test_an_va_hien_lai_khong_xoa(self):
        tt = self.viet(THU_HAI)
        tt = self.luot(tt, THU_HAI + 86400 + 60)
        ma = tt['nhap'][0]['ma']
        self.assertIn('Đã ẩn', self.p.lam('seo_an', tt, ma)['msg'])
        tt = self.p.kiem(tt, THU_HAI + 90000)
        self.assertEqual(tt['nhap'][0]['tt'], 'an')
        id_web = tt['nhap'][0]['ma_web']
        self.assertEqual(self.cong.goi[-1], ('POST', '/posts/%s/status' % id_web, {'status': 'ARCHIVED', 'version': 1}))
        self.assertIn('error', self.p.lam('seo_an', tt, ma))
        self.assertIn('Đã hiện lại', self.p.lam('seo_hien', tt, ma)['msg'])
        self.assertEqual(self.cong.goi[-1], ('POST', '/posts/%s/status' % id_web, {'status': 'PUBLISHED', 'version': 2}))
        self.assertEqual(self.p.kiem(tt, THU_HAI + 90060)['nhap'][0]['tt'], 'da-dang')
        self.assertFalse([c for c in self.cong.goi if c[0] not in ('GET', 'POST')])          # không có lời gọi xoá nào
        for sai in ('', 'b12', '../x'):
            self.assertIn('error', self.p.lam('seo_an', tt, sai))

    def test_hoi_cong_ghi_moi_gio_mot_lan(self):
        tt = self.p.kiem(None, THU_HAI)
        for i in range(5):
            tt = self.p.kiem(tt, THU_HAI + 60 * i)
        self.assertEqual(len([c for c in self.cong.goi if c[0] == 'GET']), 1)
        self.p.lam('seo_kiem', tt)
        self.assertEqual(len([c for c in self.cong.goi if c[0] == 'GET']), 2)


class BoChuyenGhiB97(unittest.TestCase):
    """ke_toan.bai_blog: chỉ đường bài blog, khoá trong header, JSON trong thân; thử trên máy chủ giả ở 127.0.0.1."""
    def test_chi_nhan_duong_bai_blog(self):
        for phuong, duong in (('DELETE', '/posts'), ('GET', '/../accounting'), ('POST', '/posts/x'), ('GET', '/khac'), ('PUT', '/posts')):
            with self.assertRaises(ValueError):
                ke_toan.bai_blog('https://vi-du.test', 'k' * 40, phuong, duong)

    def test_gui_dung_va_doc_cau_tra_loi(self):
        nhan = []

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                nhan.append((self.path, self.headers.get('Authorization'), json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
                self.send_response(201)
                self.end_headers()
                self.wfile.write(b'{"id":"a","created":true}')

            def log_message(self, *a):
                pass
        s = http.server.HTTPServer(('127.0.0.1', 0), H)
        threading.Thread(target=s.handle_request, daemon=True).start()
        khoa = 'k' * 48
        code, j = ke_toan.bai_blog('http://127.0.0.1:%d' % s.server_port, khoa, 'POST', '/posts', {'title': 'Bài thử'})
        s.server_close()
        self.assertEqual((code, j), (201, {'id': 'a', 'created': True}))
        self.assertEqual(nhan, [('/api/v1/hub/website/posts', 'Bearer ' + khoa, {'title': 'Bài thử'})])
        self.assertEqual(ke_toan.bai_blog('http://127.0.0.1:9', khoa, 'GET', '/posts', het_gio=2), (None, None))


class LapVaoMayChuB97(unittest.TestCase):
    def test_chua_co_tep_khoa_thi_khong_goi_ra_ngoai(self):
        with mock.patch.object(mc.phong, '_khoa_fb', return_value=('', 0.0)) as k, mock.patch.object(ke_toan, 'bai_blog') as g:
            self.assertEqual(mc.phong._blog_ghi('GET', '/posts'), (0, None))
        self.assertEqual(k.call_args.args[0], 'hub-write-key.txt')
        g.assert_not_called()
        self.assertTrue(ws.MA_KHOA_GHI.fullmatch('a' * 48))
        self.assertFalse(ws.MA_KHOA_GHI.fullmatch('a' * 31))

    def test_tep_tao_khoa_cho_chu_tu_chay(self):
        """Luật 6: Claude không tạo khoá. Chủ nhấp đúp tệp này: khoá ngẫu nhiên 48 ký tự, ghi cả vùng riêng của ứng dụng Claude, không in khoá."""
        with open(os.path.join(GOC, 'cong-cu', 'Tao-khoa-ghi-blog.cmd'), encoding='utf-8') as f:
            cmd = f.read()
        for x in ('hub-write-key.txt', 'RandomNumberGenerator', r'LocalCache\Roaming\TrungTam', 'Set-Clipboard -Value $k', 'HUB_WRITE_TOKEN', '-lt 48', '%% 62'):
            self.assertIn(x, cmd)
        self.assertNotRegex(cmd, r'Write-Host[^;]*\$k')                                 # khoá không ra màn hình
        self.assertIn('Tao-khoa-ghi-blog.cmd', seo.BUOC_NOI_BLOG[0])

    def test_man_website_co_the_tu_dang(self):
        with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
            chu = f.read()
        for x in ("tieu:'Tự đăng blog'", 'Tạm dừng tự đăng blog', 'Mở trang Render', "ws:'an'", 'seo_tam_dung'):
            self.assertIn(x, chu)


if __name__ == '__main__':
    unittest.main()
