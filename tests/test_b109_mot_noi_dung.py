# -*- coding: utf-8 -*-
"""B109: một nội dung, nhiều nơi. Mỗi video Reel đã lên page thêm một bài blog ngắn trên website (mục Xem video dẫn sang video, thẻ Video
dựng trang /categories/video của site), nhắm chủ đề video kèm địa danh, qua cùng cổng kiểm và luật chống ăn thịt từ khoá. Bài video đếm riêng
mỗi tuần, không lấy chỗ của bài SEO. TikTok, YouTube Shorts chỉ là đề xuất. Website giả, Claude giả: không gọi mạng thật."""
import threading
from unittest import mock

from khung import *  # noqa: F401,F403
import test_b94_website_seo as b94
from thienkhu import ghi_an_toan as gat, seo
from thienkhu.phong import facebook as fbm, website as ws

THU2 = time.mktime((2026, 12, 14, 9, 0, 0, 0, 0, -1))
LINK = 'https://www.facebook.com/reel/1234567890'
REEL = {'ma': 'f1', 'link': LINK, 'tieu_de': 'Hồ sơ hết hạn: đừng vứt bừa! 📁', 'luc_dang': THU2 - 3600, 'de_tai': 'hồ sơ hết hạn, tiêu hủy kín',
        'hook': 'Núi hồ sơ này xử lý sao?', 'chu_bai': 'Giấy tờ cũ vẫn chứa thông tin.', 'ket': 'Tiêu hủy kín đáo!', 'thoai': ['Thôi, đốt đại đi!', 'Đừng!']}


def bai_video():
    j = json.loads(b94.bai_json(slug='ho-so-het-han-rach-gia'))
    j['tieu_de'] = 'Hồ sơ hết hạn ở Rạch Giá: đừng tự đốt'
    return json.dumps(j, ensure_ascii=False)


class Ve:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def fb_gia(ds):
    goi = []
    return Ve(goi=goi, reel_da_dang=lambda now=None, ngay=3: goi.append(ngay) or [dict(r) for r in ds], kiem=lambda truoc, now: {}, hen=lambda tt, now: [],
              lenh=lambda tt: [], nghi=lambda tt, now: 600)


class ChenVideo(unittest.TestCase):
    def test_them_muc_xem_video_va_the(self):
        bai, _ = seo.doc_bai(b94.bai_json(), b94.DocBai.TRANG, ['/blogs/anh-bai.jpg'])
        v = seo.chen_video(bai, LINK, 'Hồ sơ [cũ] {x} <b>', b94.GOC_WEB)
        self.assertIn('## Xem video', v['noi_dung'])
        self.assertIn('[![Ảnh video: Hồ sơ cũ x b](https://vi-du.test/blogs/anh-bai.jpg)](%s)' % LINK, v['noi_dung'])
        self.assertEqual(v['the'][-1], seo.THE_VIDEO)
        self.assertEqual(seo.kiem_dang(v, b94.DocBai.TRANG), '')        # ảnh ghi địa chỉ đầy đủ: không bị tính là liên kết nội bộ lạ, không dấu MDX
        self.assertEqual(seo.chen_video(v, LINK, 't', b94.GOC_WEB)['the'].count(seo.THE_VIDEO), 1)
        for la in ('http://www.facebook.com/reel/1', 'https://vi-du-gia.test/reel/1', 'https://www.facebook.com/reel/1)<x>', ''):
            self.assertIsNone(seo.chen_video(bai, la, 't', b94.GOC_WEB))

    def test_de_xuat_kenh_moi_chi_la_chu(self):
        ma = [m for m, _, _ in seo.NGOAI_SITE]
        self.assertIn('kenh-video', ma)
        self.assertIn('video-web', ma)


class ReelDaDang(unittest.TestCase):
    def test_kem_chu_cua_video(self):
        so = {'bai': [{'ma': 'f1', 'media': 'video', 'tt': 'da-dang', 'link': LINK, 'tieu_de': 'T', 'luc_dang': THU2 - 5 * 86400,
                       'kich_ban': {'de_tai': 'Đề tài', 'hook': 'Mở', 'canh': [{'thoai': 'Câu một'}, {'chu': 'x'}, 'lạ']}},
                      {'ma': 'f2', 'media': 'video', 'tt': 'nhap', 'link': LINK, 'luc_dang': THU2}]}
        ve = Ve(_khoa=threading.Lock(), _doc=lambda: so)
        self.assertEqual(fbm.TruyenThong.reel_da_dang(ve, THU2), [])                # mặc định 3 ngày như B104
        r = fbm.TruyenThong.reel_da_dang(ve, THU2, ngay=7)
        self.assertEqual([x['ma'] for x in r], ['f1'])
        self.assertEqual((r[0]['de_tai'], r[0]['hook'], r[0]['ket'], r[0]['thoai']), ('Đề tài', 'Mở', '', ['Câu một']))


class VietVideo(unittest.TestCase):
    def setUp(self):
        self.tep = os.path.join(tempfile.mkdtemp(dir=TMP), 'web.json')
        self.web, self.goi, self.tra = b94.Web(), [], bai_video()
        self.fb = fb_gia([REEL])
        self.p = ws.Website(self.tep, goc=lambda: b94.GOC_WEB, nghi=lambda loi: self.goi.append(loi) or (self.tra, ''), lay=self.web, fb=self.fb)

    def lam(self, lenh, now=THU2):
        with mock.patch.object(ws.time, 'time', return_value=now):
            return self.p.lam(lenh, self.p.kiem(None, now))

    def test_reel_moi_thanh_bai_blog_co_the_video(self):
        tt = self.p.kiem(None, THU2)
        self.assertIn('vd_viet', self.p.hen(tt, THU2))
        self.assertNotIn('vd_viet', self.p.hen(tt, THU2 - 2 * 3600))          # trước 8 giờ
        self.assertIn('vd_viet', [x[0] for x in self.p.lenh(tt)])
        r = self.lam('vd_viet')
        self.assertIn('thẻ Video', r['msg'])
        self.assertEqual(self.fb.goi[-1], 7)
        loi = self.goi[-1]
        self.assertIn('=== CHỮ CỦA VIDEO ===', loi)
        self.assertIn('Núi hồ sơ này xử lý sao?', loi)
        self.assertIn('Thôi, đốt đại đi!', loi)
        self.assertIn('địa danh "Rạch Giá"', loi)                                 # địa danh đầu của bộ khu vực
        self.assertIn('thu mua phế liệu Rạch Giá', loi.split('đã có trang riêng')[1].split('\n')[0])     # cụm đã có trang: tiêu đề không được giành
        n = gat.doc_json(self.tep)[0]['nhap'][0]
        self.assertEqual((n['video'], n['reel_ma'], n['tt'], n['the'][-1]), (LINK, 'f1', 'nhap', 'Video'))
        self.assertIn(LINK, n['noi_dung'])
        tt = self.p.kiem(None, THU2 + 86400)
        self.assertNotIn('vd_viet', self.p.hen(tt, THU2 + 86400))               # video đã có bài
        self.assertIn('error', self.lam('vd_viet', THU2 + 86400))

    def test_claude_hong_thi_khong_thu_lai_video_do(self):
        self.tra = 'Xin lỗi.'
        self.assertIn('không viết lại bài cho video này', self.lam('vd_viet')['error'])
        self.assertEqual(gat.doc_json(self.tep)[0]['nhap'], [])
        tt = self.p.kiem(None, THU2 + 86400)
        self.assertEqual(tt['reel_thu'], ['f1'])
        self.assertNotIn('vd_viet', self.p.hen(tt, THU2 + 86400))

    def test_moi_ngay_thu_mot_lan(self):
        self.fb.reel_da_dang = lambda now=None, ngay=3: [dict(REEL), dict(REEL, ma='f2')]
        self.lam('vd_viet')
        tt = self.p.kiem(None, THU2 + 600)
        self.assertNotIn('vd_viet', self.p.hen(tt, THU2 + 600))                 # hôm nay đã thử
        self.assertIn('vd_viet', self.p.hen(tt, THU2 + 86400))                  # mai viết video f2

    def test_bai_gianh_cum_cua_trang_dich_vu_thi_bo(self):
        self.tra = b94.bai_json(slug='ho-so-het-han-rach-gia')      # tiêu đề "Thu mua phế liệu ..." giành cụm của trang dịch vụ Rạch Giá
        self.assertIn('ăn thịt từ khoá', self.lam('vd_viet')['error'])
        self.assertEqual(gat.doc_json(self.tep)[0]['nhap'], [])

    def test_link_video_la_thi_khong_ghi_bai(self):
        self.fb.reel_da_dang = lambda now=None, ngay=3: [dict(REEL, link='https://gia.test/x')]
        self.assertIn('không đúng dạng', self.lam('vd_viet')['error'])

    def test_khong_co_phan_facebook_thi_khong_co_lenh(self):
        p = ws.Website(self.tep, goc=lambda: b94.GOC_WEB, lay=self.web)
        tt = p.kiem(None, THU2)
        self.assertNotIn('vd_viet', p.hen(tt, THU2))
        self.assertNotIn('vd_viet', [x[0] for x in p.lenh(tt)])


class DemRieng(unittest.TestCase):
    def test_bai_video_khong_lay_cho_bai_seo(self):
        p = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'w.json'))
        cu = THU2 - 2 * 86400
        seo_da = [{'ma': 'b1', 'tt': 'da-len', 'luc_dang': THU2 - 600}, {'ma': 'b2', 'tt': 'da-len', 'luc_dang': THU2 - 500}]
        so = {'nhap': seo_da + [{'ma': 'b3', 'tt': 'nhap', 'luc': cu}, {'ma': 'b4', 'tt': 'nhap', 'luc': cu, 'video': LINK}]}
        self.assertEqual(p._cho_dang(so, THU2)['ma'], 'b4')                      # bài SEO đủ 2 tuần này, bài video vẫn tới lượt
        so['nhap'] += [{'ma': 'v%d' % i, 'tt': 'da-len', 'luc_dang': THU2 - 100, 'video': LINK} for i in range(seo.VIDEO_TUAN)]
        self.assertIsNone(p._cho_dang(so, THU2))
        self.assertEqual(p._cho_dang(so, THU2, ca_du=True)['ma'], 'b3')
        self.assertEqual(p._da_tuan(so, THU2), 2)


if __name__ == '__main__':
    unittest.main()
