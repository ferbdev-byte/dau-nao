# -*- coding: utf-8 -*-
"""Luật chủ 14/12/2026: máy chỉ được tự đăng bài lên page Facebook của công ty (website công ty không tính là nơi khác), không đăng vào nhóm hay trang
khác. Chia sẻ Reel vào nhóm (B104) tắt mặc định, chủ bật bằng khoá nhom_chia_se_reel trong cau-hinh.json. Kiểm duyệt nhóm công ty (đọc, chấm, duyệt,
từ chối bài chờ, chế độ tự động) giữ nguyên."""
import time

from khung import *  # noqa: F401,F403
from thienkhu import duyet_nhom as dn
from thienkhu.phong import nhom_fb as nf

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

    def test_kiem_duyet_nhom_van_chay_khi_chia_se_tat(self):
        p = nf.DuyetNhom(os.path.join(tempfile.mkdtemp(dir=TMP), 'n.json'), TMP, nhom='123456789012', reel=lambda: [REEL])
        now = time.mktime((2026, 12, 15, 10, 0, 0, 0, 0, -1))
        tt = p.kiem(None, now)
        self.assertTrue(dn.den_gio(now, 0))
        self.assertEqual(p.hen(dict(tt, co=True, tam_dung=False, dang_nhap=False, lan_cuoi=0), now), ['nh_luot_hen'])    # lượt đọc và chấm bài chờ vẫn hẹn
        chu = io.open(nf.__file__, encoding='utf-8').read()
        self.assertEqual(chu.count('self.chia_se_bat()'), 2)       # chỉ chặn lượt chia sẻ và báo màn, không chạm lượt duyệt

    def test_may_chu_doc_khoa_cau_hinh_mac_dinh_tat(self):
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
