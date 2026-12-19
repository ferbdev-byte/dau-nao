# -*- coding: utf-8 -*-
"""B74 (Range khi phục vụ video) và B134 (chủ 19/12): video bỏ file cũ đã bỏ, mọi lối xem video hướng dẫn chuyển sang video theo vai của B133
(#/man/video-ban-viec). Giữ: khoang_tep đúng, Bàn Việc phục vụ video có tua (Range), không còn đóng gói hay phục vụ video cũ, không còn link tới nó."""
import urllib.request

from khung import *  # noqa: F401,F403

TEN = 'huong-dan-ky-nang.mp4'          # video còn đi kèm Bàn Việc (B81), dùng để thử Range
TEP = os.path.join(HERE, 'vendor', TEN)


def doc(*duong):
    with open(os.path.join(GOC, *duong), encoding='utf-8') as f:
        return f.read()


class KhoangTep(unittest.TestCase):
    def test_mot_khoang_hop_le(self):
        k = giao_dien.khoang_tep
        self.assertEqual((k('bytes=0-', 100), k('bytes=10-19', 100), k('bytes=-10', 100), k('bytes=50-999', 100)), ((0, 99), (10, 19), (90, 99), (50, 99)))

    def test_sai_dang_thi_gui_ca_tep(self):
        for dau in (None, '', 'bytes=-', 'bytes=100-', 'bytes=5-2', 'bytes=0-1,5-6', 'items=0-5', 'bytes=a-b', 'bytes=' + '9' * 40 + '-'):
            self.assertIsNone(giao_dien.khoang_tep(dau, 100), dau)
        self.assertIsNone(giao_dien.khoang_tep('bytes=0-', 0))


class BoVideoCu(unittest.TestCase):
    def test_khong_dong_goi_khong_phuc_vu(self):
        self.assertNotIn('huong-dan-bo-file', doc('tram', 'dong_goi.py'))
        self.assertNotIn('/huong-dan-bo-file.mp4', giao_dien.TEP)

    def test_moi_loi_xem_video_tro_video_moi(self):
        for ten in ('02-sep-gui.md', '04-bo-file.md'):
            bai = doc('docs', 'huong-dan-ban-viec', ten)
            self.assertIn('(#/man/video-ban-viec)', bai, ten)
            self.assertNotIn('#/man/xem-video', bai, ten)
        trang = doc('van-phong', 'ban-viec.html')
        self.assertTrue('href="#/man/video-ban-viec" hidden>Xem video hướng dẫn</a>' in trang, 'thẻ Bỏ file vào Drive thiếu nút xem video mới')
        self.assertFalse('Video 2 phút' in trang or 'bv-video-moi' in trang or 'huong-dan-bo-file' in trang, 'còn dấu video cũ trên trang')
        self.assertIn("location.replace('#/man/video-ban-viec')", doc('van-phong', 'src', 'ban-viec', 'man', 'video.js'))      # link cũ trong nhật ký vẫn tới đúng chỗ


class PhucVu(unittest.TestCase):
    """Máy chủ nhỏ của Bàn Việc trả video có tua: thiếu Range trả 200 cả tệp, có Range trả 206 đúng khoảng."""

    def hoi(self, goc, range_=None):
        with urllib.request.urlopen(urllib.request.Request(goc + TEN, headers={'Range': range_} if range_ else {}), timeout=10) as r:
            return r.status, dict(r.headers), r.read()

    def test_200_va_206(self):
        goc = ban_viec_thu(self, trang=False)
        with open(TEP, 'rb') as f:
            that = f.read()
        ma, dau, b = self.hoi(goc)
        self.assertEqual((ma, dau['Content-Type'], dau['Accept-Ranges'], len(b)), (200, 'video/mp4', 'bytes', len(that)))
        ma, dau, b = self.hoi(goc, 'bytes=100-299')
        self.assertEqual((ma, dau['Content-Range'], b), (206, 'bytes 100-299/%d' % len(that), that[100:300]))
        ma, dau, b = self.hoi(goc, 'bytes=-50')
        self.assertEqual((ma, b), (206, that[-50:]))

    def test_nut_chuong_chi_o_man_xem_lai(self):
        js = doc('van-phong', 'src', 'ban-viec', 'man', 'video-dau.js')
        ch = {k: [int(x) for x in re.findall(r"\[(\d+),'", re.search(r"'%s':(\[\[.*?\]\])" % k, js, re.S).group(1))] for k in ('day-du', 'nhan-vien')}
        self.assertEqual((len(ch['day-du']), len(ch['nhan-vien'])), (11, 9))
        for k, toi_da in (('day-du', 786), ('nhan-vien', 548)):
            self.assertEqual(ch[k], sorted(ch[k]))
            self.assertLess(ch[k][-1], toi_da)
        lop = js[js.index('function vdMo'):js.index('HM.api.nghe')]
        self.assertNotIn('m-video-ch', lop)                    # lần xem bắt buộc đầu: không có nút nhảy chương
        self.assertIn('m-video-ch', js[js.index("HM.dangKy({ten:'video-ban-viec'"):])
