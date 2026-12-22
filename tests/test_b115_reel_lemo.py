# -*- coding: utf-8 -*-
"""B115: bộ tạo Reel của máy chủ vẽ theo kiểu Lemo Mid-century Cartoon. Bộ vẽ chép nguyên văn (giấy phép MIT) vào reels/lemo, nạp dạng mô-đun
qua lemo/nap.js; dựng video thì chép cả thư mục lemo; nút Tạo ảnh khác không dựng lại video làm tay (kịch bản khác khung)."""
import re
import subprocess

from khung import *  # noqa: F401,F403
import test_b101_reels as b101
from thienkhu import reels

LEMO = os.path.join(reels.GOC_MAU, 'lemo')


def doc(*p):
    with open(os.path.join(reels.GOC_MAU, *p), encoding='utf-8') as f:
        return f.read()


def kb_may():
    """Kịch bản bộ tạo dựng được: một lượt chọn thật, Claude giả điền chữ."""
    lr = reels.chon_luot({'bai': []}, b101.THANG12)
    kb, ly = reels.doc_kich_ban(b101.dien_mau(reels.loi_dan_reel(lr, '', [])), lr)
    assert not ly, ly
    return kb


def kb_lam_tay():
    """Kịch bản của 7 video làm tay 15-21/12: chỉ có chữ và thoại từng cảnh, không có khung của bộ tạo."""
    return {'phong_cach': 'lemo-mid-century', 'kieu': 'hai-lap-3', 'bang_mau': 'lemo-giay-in', 'chu_de': 'tieu-huy-ho-so',
            'canh': [{'chu': 'Hồ sơ hết hạn để đâu?', 'thoai': 'Bỏ thùng rác nha'}, {'chu': 'Gọi bên tiêu hủy', 'thoai': ''}]}


class BoVeLemo(unittest.TestCase):
    def test_chep_nguyen_van_kem_giay_phep_mit_khong_kem_tai_lieu(self):
        for x in ('toon.js', 'chars.js', 'scrapoo.js', 'nap.js', 'LICENSE-MIT.txt'):
            self.assertTrue(os.path.isfile(os.path.join(LEMO, x)), x)
        lic = doc('lemo', 'LICENSE-MIT.txt')
        self.assertIn('MIT License', lic)
        self.assertIn('LemoLab', lic)
        self.assertEqual([x for x in os.listdir(LEMO) if x.endswith('.md')], [])     # tài liệu của Lemo là CC BY-NC: không chép vào kho mã

    def test_trang_nap_mo_dun_truoc_thu_vien(self):
        h = doc('index.html')
        self.assertIn('<script type="module" src="lemo/nap.js"></script>', h)
        self.assertLess(h.index('lemo/nap.js'), h.index('thu-vien.js'))
        tv = doc('thu-vien.js')
        self.assertIn('globalThis.TOON', tv)                  # init() chờ mô-đun nạp xong mới vẽ
        self.assertIn('paperFinish', tv)
        self.assertNotIn('BẢO LONG', tv.upper())              # tên công ty lấy từ cấu hình (XEM.cty)

    @unittest.skipUnless(b101.NODE, 'không có node')
    def test_mo_dun_lemo_nap_duoc(self):
        r = subprocess.run([b101.NODE, '--input-type=module', '-e',
                            "await import('./nap.js'); if (typeof globalThis.TOON.paperFinish !== 'function' || typeof globalThis.SCRAPOO.drawScrapoo !== 'function') process.exit(3);"],
                           cwd=LEMO, capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])

    def test_film_tat_hau_ky_cu_va_kich_ban_ghi_phong_cach(self):
        kb = kb_may()
        self.assertEqual(kb['phong_cach'], reels.PHONG_CACH)
        self.assertIn('post: { vignette: 0, grain: 0, paper: 0 }', reels.sinh_film(kb))
        self.assertTrue(reels.dung_duoc(kb))
        self.assertFalse(reels.dung_duoc(kb_lam_tay()))
        self.assertFalse(reels.dung_duoc({}))

    def test_bang_mau_doi_mau_giu_khoa(self):
        self.assertEqual(set(reels.BANG_MAU), {'kem-xanh', 'troi-xanh', 'cam-chieu', 'bac-ha', 'tim-nhat', 'vang-nang'})
        for v in reels.BANG_MAU.values():
            self.assertEqual(len(v), 5)
            self.assertTrue(all(re.fullmatch(r'#[0-9A-F]{6}', x) for x in v), v)

    def test_dung_chep_thu_muc_lemo(self):
        thay = []

        def chay(lenh, cwd, env, het_gio):
            thay.append(os.path.isfile(os.path.join(cwd, 'lemo', 'nap.js')) and os.path.isfile(os.path.join(cwd, 'lemo', 'toon.js')))
            raise reels.LoiDung('dừng thử')
        kb, cu = kb_may(), reels._chay
        reels._chay = chay
        try:
            with self.assertRaises(reels.LoiDung):
                reels.dung(kb, os.path.join(tempfile.mkdtemp(dir=TMP), 'v'), 'Cty Ví Dụ', '', chrome=sys.executable, node=sys.executable, ffmpeg=sys.executable)
        finally:
            reels._chay = cu
        self.assertEqual(thay, [True])


NGAY = 86400


def chay_ngay(n, now, nk=None):
    """n video, mỗi ngày một video, ghi nhật ký như máy chủ ghi (nhạc dạng chuỗi "thể loại nhịp")."""
    nk = nk or {'bai': []}
    for i in range(n):
        lr = reels.chon_luot(nk, now + i * NGAY)
        nk['bai'].append(dict(lr, ma='f%d' % (2000000 + i), tt='nhap', luc=now + i * NGAY, nhac='%s %d' % (lr['nhac']['the_loai'], lr['nhac']['tempo'])))
    return nk['bai']


class KhongNham(unittest.TestCase):
    def test_khong_lap_to_hop_va_cap_chu_de_kieu_trong_14_ngay(self):
        ds = chay_ngay(60, b101.THANG12)
        for i, b in enumerate(ds):
            truoc = [x for x in ds[:i] if b['luc'] - x['luc'] < 14 * NGAY]
            self.assertNotIn(reels.to_hop(b), {reels.to_hop(x) for x in truoc}, i)
            self.assertNotIn((b['chu_de'], b['kieu']), {(x['chu_de'], x['kieu']) for x in truoc}, i)
            self.assertNotIn((b['bang_mau'], b['nhac']), {(x['bang_mau'], x['nhac']) for x in truoc}, i)      # màu và nhạc không đi thành cặp cố định
            self.assertNotIn(b['chu_de'], {x['chu_de'] for x in ds[max(0, i - reels.GAN):i]}, i)

    def test_moi_video_doi_mau_nhan_vat_kieu_dua_nhac_kieu_ke(self):
        ds = chay_ngay(42, b101.THANG7)
        for a, b in zip(ds, ds[1:]):
            for k in ('bang_mau', 'cau_dua', 'nhac', 'kieu'):
                self.assertNotEqual(a[k], b[k], (k, b['ma']))
            if 'co-chu-pk' not in (a['nhan_vat'], b['nhan_vat']):
                self.assertNotEqual(a['nhan_vat'], b['nhan_vat'], b['ma'])
        hai_tuan = ds[:14]
        self.assertEqual({b['bang_mau'] for b in hai_tuan}, set(reels.BANG_MAU))         # xoay đủ mọi lựa chọn trong 14 ngày
        self.assertEqual({b['cau_dua'] for b in hai_tuan}, set(reels.CAU_DUA))
        self.assertEqual({b['nhac'] for b in hai_tuan}, {'%s %d' % x for x in reels.NHAC})
        self.assertLessEqual(set(reels.NHAN_VAT), {b['nhan_vat'] for b in hai_tuan})
        self.assertGreaterEqual(len({b['boi_canh'] for b in hai_tuan}), 5)
        self.assertGreaterEqual(len({b['kieu'] for b in hai_tuan}), 5)

    def test_hai_kien_thuc_mot_vui(self):
        loai = [b['loai'] for b in chay_ngay(30, b101.THANG7)]
        self.assertEqual(loai, ['kien-thuc', 'kien-thuc', 'vui'] * 10)

    def test_doc_nhat_ky_that_co_video_lam_tay(self):
        """Nhật ký như máy chủ thật: 7 video cũ đã bỏ (cùng màu, cùng nhạc), 7 video làm tay với giá trị ngoài danh sách."""
        now = b101.THANG12
        cu = [{'ma': 'c%d' % i, 'tt': 'bo', 'loai': 'kien-thuc', 'chu_de': 'phan-loai', 'kieu': 'truoc-sau', 'boi_canh': 'phong-khach',
               'bang_mau': 'troi-xanh', 'nhan_vat': 'anh-ba', 'nhac': 'afrobeats 108', 'luc': now - NGAY} for i in range(7)]
        tay = [{'ma': 't%d' % i, 'tt': 'nhap', 'loai': ('kien-thuc', 'kien-thuc', 'vui')[i % 3], 'chu_de': c, 'kieu': k, 'boi_canh': 'san-khau',
                'bang_mau': 'lemo-giay-in', 'nhan_vat': 'scrapoo', 'nhac': 'cool-jazz %d' % (110 + i), 'luc': now - 3600}
               for i, (c, k) in enumerate([('tieu-huy-ho-so', 'hai-lap-3'), ('phan-loai', 'truoc-sau'), ('do-cu-biet-noi', 'meo-3-buoc'),
                                           ('nhan-biet-kim-loai', 'do-vui'), ('dien-tu-cu', 'hieu-lam'), ('doi-tra-sua', 'mot-ngay'), ('ban-thay-vut', 'theo-mua')])]
        ds = chay_ngay(14, now, {'bai': cu + tay})[14:]
        self.assertEqual(len(ds), 14)
        self.assertGreaterEqual(len({b['bang_mau'] for b in ds}), 6)
        self.assertGreaterEqual(len({b['nhac'] for b in ds}), 6)
        self.assertFalse({b['chu_de'] for b in ds[:2]} & {'ban-thay-vut', 'doi-tra-sua', 'dien-tu-cu'})      # chủ đề vừa làm tay không lặp ngay
        self.assertIn('Kiểu đùa cho thoại và chữ', reels.loi_dan_reel(reels.chon_luot({'bai': cu + tay}, now), ''))

    def test_to_hop_trung_thi_doi_mau(self):
        """Mọi kiểu kể của chủ đề đã dùng trong 14 ngày và mọi lựa chọn khác đều trùng: máy đổi màu cho tổ hợp mới."""
        now = b101.THANG7
        cd = next(c for c in reels.CHU_DE if c[0] == 'tai-lieu-mat')
        dau = {'boi_canh': cd[4][0], 'bang_mau': list(reels.BANG_MAU)[0], 'nhan_vat': reels.NHAN_VAT[0], 'cau_dua': list(reels.CAU_DUA)[0],
               'nhac': '%s %d' % reels.NHAC[0]}
        nk = {'bai': [dict(dau, ma='p%d' % i, tt='nhap', loai='kien-thuc', chu_de='tai-lieu-mat', kieu=k, luc=now - NGAY) for i, k in enumerate(reels.KIEU)]}
        cu = reels._it_dung
        reels._it_dung = lambda ds_chon, *a, **k: ds_chon[0]
        try:
            lr = reels.chon_luot(nk, now, chu_de='tai-lieu-mat')
        finally:
            reels._it_dung = cu
        self.assertEqual({k: lr[k] for k in ('boi_canh', 'nhan_vat', 'cau_dua')}, {k: dau[k] for k in ('boi_canh', 'nhan_vat', 'cau_dua')})
        self.assertNotEqual(lr['bang_mau'], dau['bang_mau'])
        self.assertNotIn(reels.to_hop(lr), {reels.to_hop(b) for b in nk['bai']})

    def test_nhat_ky_ghi_kieu_dua(self):
        p, _, _, _, d = b101.reel_moi()
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        dong = b101.nk_cua(d)['bai'][-1]
        self.assertIn(dong['cau_dua'], reels.CAU_DUA)
        self.assertEqual(dong['cau_dua'], b101.bai(p)['kich_ban']['cau_dua'])


class TaoAnhKhacVideoLamTay(unittest.TestCase):
    def test_video_lam_tay_khong_dung_lai(self):
        p, _, _, _, _ = b101.reel_moi()
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        p._dung_nen()
        b101.cho_dung(p)
        so = p._doc()
        b = so['bai'][0]
        b['kich_ban'] = kb_lam_tay()
        p._ghi(so)
        truoc = dict(b101.bai(p, b['ma']))
        r = p.lam('fb_anh_khac', {}, b['ma'])
        self.assertIn('làm tay', r.get('error', ''), r)
        self.assertIn('Nhờ viết lại', r['error'])
        sau = b101.bai(p, b['ma'])
        self.assertEqual((sau['video'], sau['anh'], sau.get('anh_lan', 0), sau['kich_ban']),
                         (truoc['video'], truoc['anh'], truoc.get('anh_lan', 0), truoc['kich_ban']))
        self.assertEqual(sau['video']['tt'], 'xong')


if __name__ == '__main__':
    unittest.main()
