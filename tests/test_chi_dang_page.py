# -*- coding: utf-8 -*-
"""Luật chủ 14/12/2026: máy chỉ được tự đăng bài lên page Facebook của công ty, không đăng nơi nào khác. Chia sẻ Reel vào nhóm (B104) và tự đăng
blog lên website (B97) tắt mặc định, chủ bật bằng khoá trong cau-hinh.json. Duyệt, từ chối bài chờ trong nhóm vẫn chạy."""
import time

from khung import *  # noqa: F401,F403
from thienkhu.phong import nhom_fb as nf, website as ws

REEL = {'ma': 'f1', 'link': 'https://www.facebook.com/reel/777', 'tieu_de': 'Video', 'luc_dang': time.time() - 3600}


class ChiDangPage(unittest.TestCase):
    def test_chia_se_reel_vao_nhom_tat_mac_dinh(self):
        p = nf.DuyetNhom(os.path.join(tempfile.mkdtemp(dir=TMP), 'n.json'), TMP, nhom='123456789012', reel=lambda: [REEL])
        self.assertIsNone(p._reel_cho({}, time.time()))
        tt = p.kiem(None, time.time())
        self.assertFalse(tt['chia_se_cho'])
        self.assertNotIn('nh_chia_se_hen', p.hen(dict(tt, dang_nhap=True), time.time()))
        self.assertFalse(p.xem()['chia_se_bat'])
        khai = [x[0] for x in p.lenh(tt)]
        for l in ('nh_lam_theo', 'nh_duyet', 'nh_tu_choi'):        # duyệt bài chờ vẫn giữ
            self.assertIn(l, khai)

    def test_tu_dang_blog_tat_mac_dinh(self):
        w = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'w.json'), goc=lambda: 'https://vi-du.test', ghi=lambda *a: (200, {}))
        now = time.time()
        tt = {'goc': 'https://vi-du.test', 'noi': 'ok', 'tam_dung': False, 'nhap': [{'ma': 'n1', 'tt': 'nhap', 'luc': now - 3 * 86400}]}
        self.assertNotIn('seo_tu_dang', w._hen_web(tt, now))
        self.assertIn('đang tắt', w.dang(tt)['error'])
        self.assertFalse(w.xem(tt)['blog']['tu_dang'])
        self.assertEqual(w.xem(tt)['nhap'][0]['hen'], 0)

    def test_may_chu_doc_khoa_cau_hinh_mac_dinh_tat(self):
        self.assertFalse(mc.phong.WEBSITE.tu_dang())
        self.assertFalse(mc.phong.NHOM_FB.chia_se_bat())

    def test_page_la_noi_duy_nhat_tu_dang(self):
        """Mọi lời gọi đăng bài của phần Facebook đi tới page đã nối (self._page), không tới nhóm hay trang khác."""
        chu = io.open(os.path.join(GOC, 'van-phong', 'thienkhu', 'phong', 'facebook.py'), encoding='utf-8').read()
        goi = [d for d in chu.splitlines() if "phuong='POST'" in d and 'self._g(' in d]
        self.assertTrue(goi)
        for d in goi:                       # pid = self._page['id']; ma = mã bình luận (chủ bấm Gửi); '/' + page id: sửa hồ sơ page
            self.assertRegex(d, r"self\._g\('/%s/\w+' % (pid|ma|self\._page\['id'\])|self\._g\('/' \+ self\._page\['id'\]", d)
        self.assertIn("pid = self._page['id']", chu)


if __name__ == '__main__':
    unittest.main()
