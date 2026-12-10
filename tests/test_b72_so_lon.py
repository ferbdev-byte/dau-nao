# -*- coding: utf-8 -*-
"""Sổ mục lục khi kho lớn (B72, phần đo tải): các truy vấn nền đi theo chỉ mục thay vì quét cả bảng, và người tìm không bị một lượt quét
đang ghi nhiều khoá lại. Chạy riêng: python van-phong/test_server.py test_b72_so_lon"""
import sqlite3
import threading

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)


class SoMucLucLon(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.mkdtemp(prefix='b72-so-lon-')
        self.addCleanup(shutil.rmtree, self.tam, ignore_errors=True)
        self.kho, self.db = os.path.join(self.tam, 'Kho'), os.path.join(self.tam, 'Nhat-ky', 'muc-luc.db')

    def ke_hoach(self, sql, ts=()):
        c = sqlite3.connect(self.db)
        try:
            return ' | '.join(r[3] for r in c.execute('EXPLAIN QUERY PLAN ' + sql, ts))
        finally:
            c.close()

    def test_truy_van_nen_di_theo_chi_muc(self):
        viet(os.path.join(self.kho, 'Luu-tru', 'Chung', 'Hợp đồng mua bán Tuấn Phát.txt'), 'Nội dung hợp đồng')
        tai_lieu.quet(self.kho, self.db)
        # tìm bản giống hệt theo mã băm (mỗi tệp gửi lên, rút lại, xếp kho hỏi một lần): trước đây quét cả bảng
        self.assertIn('tl_bam', self.ke_hoach("SELECT duong FROM tl WHERE bam=? AND khu IN ('luu','mat')", ('x',)))
        self.assertIn('tl_bam', self.ke_hoach("SELECT a.id, b.nhan FROM tl a JOIN tl b ON b.bam = a.bam AND b.gan = 1 AND b.nhan != '' WHERE a.gan = 0 AND a.bam != ''"))
        # số liệu cho trang (mỗi lượt quét và mỗi lần trang hỏi): đếm theo gan, theo mục
        self.assertIn('COVERING INDEX tl_gan', self.ke_hoach('SELECT COUNT(*) FROM tl WHERE gan = 0'))
        self.assertIn('COVERING INDEX tl_gan', self.ke_hoach('SELECT loai, COUNT(*) FROM tl WHERE gan = 1 GROUP BY loai'))
        # file Drive mới về sau một mốc; bản chép của một file nguồn
        self.assertIn('tl_khu_them', self.ke_hoach("SELECT duong, ten, loai, them FROM tl WHERE khu = 'drive' AND them > ? ORDER BY them LIMIT ?", (0, 5)))
        self.assertIn('nguon_nguon', self.ke_hoach('SELECT dich, bam, luc FROM nguon WHERE nguon=?', ('x',)))

    def test_nguoi_tim_khong_bi_luot_quet_ghi_nhieu_khoa(self):
        self.quet_do_va_tim(so_co_san=True)

    def test_ca_luot_dau_tien_tren_so_moi(self):
        # lượt đầu trên sổ mới mở giao dịch sớm hơn (ghi bảng luat): SQLite chỉ nhận cache_spill khi chưa ở trong giao dịch
        self.quet_do_va_tim(so_co_san=False)

    def quet_do_va_tim(self, so_co_san):
        for i in range(40):     # 40 tệp x 150.000 chữ: nhiều hơn hẳn bộ nhớ đệm mặc định của SQLite (2 MB), lượt ghi phải đẩy trang ra đĩa giữa chừng
            viet(os.path.join(self.kho, 'Luu-tru', 'Chung', 'Biên bản dài %02d.txt' % i), ' '.join('chu%d%d' % (i, j) for j in range(18000)))
        if so_co_san:
            tai_lieu.quet(self.kho, self.db, 0)             # dựng sổ rỗng trước (hết giờ đọc ngay: chưa đọc tệp nào)
        goc, toi, xong, kq = tai_lieu._doc_vao, threading.Event(), threading.Event(), {}
        dem = [0]

        def cham(*a, **k):
            ra = goc(*a, **k)
            dem[0] += 1
            if dem[0] == 35:                                # lượt quét đã ghi 35 tệp và còn giữ giao dịch: dừng ở đây cho người tìm vào
                toi.set()
                xong.wait(20)
            return ra
        tai_lieu._doc_vao = cham
        self.addCleanup(setattr, tai_lieu, '_doc_vao', goc)
        th = threading.Thread(target=lambda: kq.update(quet=tai_lieu.quet(self.kho, self.db, 20)))
        th.start()
        try:
            self.assertTrue(toi.wait(60))
            c = sqlite3.connect(self.db, timeout=0.5)       # người tìm: đọc sổ ngay lúc lượt quét còn dở
            try:
                self.assertEqual(c.execute('SELECT COUNT(*) FROM tl').fetchone()[0], 0)    # đọc được, thấy sổ như trước lượt quét
            finally:
                c.close()
            bd = time.monotonic()
            self.assertEqual(tai_lieu.tim(self.db, 'biên bản dài 07')[0], [])              # đường tìm thật cũng không phải chờ
            self.assertLess(time.monotonic() - bd, 5)
        finally:
            xong.set()
            th.join(60)
        self.assertEqual(kq['quet'][0], 40)
        self.assertEqual(len(tai_lieu.tim(self.db, 'biên bản dài 07')[0]), 1)


class SoLonCanhBao(unittest.TestCase):
    """Màn Tài liệu hiện cỡ sổ mục lục và độ trễ "file vào, tìm được theo nội dung"; vượt mức đã đo thì có cảnh báo."""

    def test_luat_nguong(self):
        n = mien.SO_NGUONG
        self.assertEqual(mien.so_qua_nguong(dict(n)), [])                                   # đúng bằng mức đã đo: chưa vượt
        self.assertEqual(mien.so_qua_nguong({'tong': n['tong'] + 1, 'so_mb': 1.5, 'tre': n['tre'] + 1}), ['tong', 'tre'])
        self.assertEqual(mien.so_qua_nguong({'so_mb': n['so_mb'] + 0.1}), ['so_mb'])
        self.assertEqual(mien.so_qua_nguong({'tong': 0, 'tre': None}), [])                  # chưa đo được thì không báo

    def test_thong_ke_co_co_so(self):
        tam = tempfile.mkdtemp(prefix='b72-co-so-')
        self.addCleanup(shutil.rmtree, tam, ignore_errors=True)
        kho, db = os.path.join(tam, 'Kho'), os.path.join(tam, 'Nhat-ky', 'muc-luc.db')
        viet(os.path.join(kho, 'Luu-tru', 'Chung', 'Báo giá sắt vụn.txt'), 'Nội dung báo giá')
        tai_lieu.quet(kho, db)
        self.assertEqual(tai_lieu.thong_ke(db)['so_mb'], round(os.path.getsize(db) / 1048576, 1))

    def test_do_tre_tinh_tu_luot_doc_het_hang_gan_nhat(self):
        from unittest import mock
        tl = sys.modules['thienkhu.may_chu.tai_lieu']
        cu, vong = dict(tl.TL), dict(tl.TL_VONG)
        self.addCleanup(lambda: (tl.TL.clear(), tl.TL.update(cu), tl.TL_VONG.clear(), tl.TL_VONG.update(vong)))
        tra, n = [0, 7, 7, 0, 0], mien.SO_NGUONG['tre']
        with mock.patch.object(tai_lieu, 'quet', lambda kho, db, han=None, bo=(): (1, 0, 9, tra.pop(0))), \
                mock.patch.object(tai_lieu, 'thong_ke', lambda db: {'tong': 9, 'so_mb': 0.1}), mock.patch.object(mc.tro_ly, 'tri_thuc_bat', lambda: False):
            tl.TL['quet'] = 0
            tl.TL_VONG.update(cho_doc=0, tri=0, sach=0)
            tl.TL_VONG.pop('dau', None)
            now = time.time() + 100
            tl.tl_luot(now)                                     # máy chủ vừa chạy, lượt đầu đọc hết hàng: chưa có gì phải chờ
            self.assertEqual(tl.TL['tre'], 0)
            tl.tl_luot(now + 61)                                # lượt thường: file vào ngay sau lượt trước đã chờ 61 giây
            self.assertEqual((tl.TL['tre'], tl.tl_canh_suc()), (61, []))
            tl.tl_luot(now + n + 5)                             # còn 7 file chờ đọc: độ trễ tính từ lượt đọc hết hàng gần nhất
            self.assertEqual(tl.TL['tre'], n + 5)
            canh = tl.tl_canh_suc()
            self.assertEqual([c['ma'] for c in canh], ['tl-suc-tre'])
            self.assertIn('%d phút' % round((n + 5) / 60), canh[0]['text'])
            self.assertIn('7 file', canh[0]['text'])
            self.assertIn(canh[0], tl.tl_can_de_y())           # lên mục Cần để ý
            tl.tl_luot(now + n + 70)                            # lượt này đọc hết hàng: file cuối đã chờ từng ấy
            self.assertEqual(tl.TL['tre'], n + 70)
            tl.tl_luot(now + n + 131)                           # trở lại nhịp thường: hết cảnh báo
            self.assertEqual((tl.TL['tre'], tl.tl_canh_suc()), (61, []))

    def test_vuot_so_tai_lieu_va_co_so_thi_bao(self):
        tl = sys.modules['thienkhu.may_chu.tai_lieu']
        cu = dict(tl.TL)
        self.addCleanup(lambda: (tl.TL.clear(), tl.TL.update(cu)))
        n = mien.SO_NGUONG
        tl.TL.update(tong=n['tong'] + 20000, so_mb=n['so_mb'] + 50, tre=61)
        canh = tl.tl_canh_suc()
        self.assertEqual([c['ma'] for c in canh], ['tl-suc-tong', 'tl-suc-so_mb'])
        self.assertIn('{:,}'.format(n['tong'] + 20000).replace(',', '.'), canh[0]['text'])     # 120.000: số viết kiểu Việt
        self.assertTrue(all(c['goi_y'] and c['muc'] == 'thap' for c in canh))
        ck = dang_nhap_quan_tri(self)
        r = urllib.request.Request(BASE + '/api/state', headers={'Cookie': ck})
        m = json.loads(urllib.request.urlopen(r, timeout=10).read().decode('utf-8'))['muc_luc']
        self.assertEqual((m['so_mb'], m['tre'], m['vuot']), (n['so_mb'] + 50, 61, [c['text'] for c in canh]))
