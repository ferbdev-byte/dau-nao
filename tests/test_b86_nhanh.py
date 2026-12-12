# -*- coding: utf-8 -*-
"""B86: đẩy nhiều kỹ năng lên công ty nhanh, không cần nén zip.

Trước đây Bàn Việc đi hộp thư chỉ xem trả lời của công ty (kn-ds.json) mỗi phút một lần, nên một kỹ năng gửi đi phải chờ tới một phút mới thấy
"Host đã nhận". Giờ ghi phiếu là vòng nền thức ngay (LuatKyNang.thuc), còn phiếu chờ thì xem kn-ds.json mỗi NHIP_HOP giây và chỉ đọc khi tệp đổi
(khoi_dong.cho_tra). Bài đo từng chặng cho 1, 20, 100 kỹ năng: rà và bật trên máy, xếp lô gửi, Host xử lý, Bàn Việc đọc trả lời; qua hộp thư
(thư mục bàn dùng chung như Syncthing chở tức thì: chặng Syncthing không đo ở đây) và qua kênh (gọi thẳng hàm kênh của máy chủ).
Đặt B86_DO=<tệp> thì ghi số đo vào tệp đó."""
import threading
import time
from unittest import mock

from khung import *  # noqa: F401,F403
import khoi_dong
import luat_ky_nang as lkn
import test_b78_hop_thu_ky_nang as b78
from test_b63_ky_nang import SACH
from test_b78_nhieu_ky_nang import ky


class NhanhQuaHopThu(unittest.TestCase):
    setUp, nha, hop, tick = b78.QuaHopThu.setUp, b78.QuaHopThu.nha, b78.QuaHopThu.hop, b78.QuaHopThu.tick

    def test_ghi_phieu_la_thuc_va_doc_tra_loi_trong_vai_giay(self):
        self.tick()
        self.an.dong_bo()
        self.tick()
        self.an.nhan_hop()                                                       # phiếu ky_nang_ds của lượt đồng bộ đã có trả lời
        self.an.thuc.clear()
        self.assertIsNone(self.an.con_cho())
        self.assertEqual(self.an.them('Báo giá riêng', SACH)['dx']['tt'], 'gui')
        self.assertTrue(self.an.thuc.is_set())                                   # vừa ghi phiếu: vòng nền thức ngay
        self.assertIsNotNone(self.an.con_cho())
        dung = []
        gio = lambda: float('inf') if dung else time.time()                      # noqa: E731
        t = threading.Thread(target=khoi_dong.cho_tra, args=(self.an, time.time() + 60, gio), daemon=True)
        t.start()
        self.addCleanup(lambda: (dung.append(1), self.an.thuc.set(), t.join(5)))
        time.sleep(0.3)
        t0 = time.time()
        self.tick()                                                              # Host làm phiếu, ghi trả lời vào kn-ds.json
        tt = lambda: [x['dx']['tt'] for x in self.an.trang_thai()['dang'] if x['nguon'] == 'toi'][0]      # noqa: E731
        while tt() == 'gui':
            self.assertLess(time.time() - t0, lkn.NHIP_HOP + 3, 'Bàn Việc chưa đọc trả lời của công ty')
            time.sleep(0.05)
        self.assertEqual(tt(), 'cho')
        self.assertIsNone(self.an.con_cho())                                     # hết phiếu chờ: lại chờ cả phút như cũ
        self.assertTrue(t.is_alive())

    def test_cho_tra_khong_doc_lai_khi_tep_khong_doi(self):
        self.tick()
        self.an.dong_bo()
        self.an.them('Báo giá riêng', SACH)
        goi = []
        that = self.an.nhan_hop
        self.an.nhan_hop = lambda: goi.append(1) or that()
        self.an.thuc.set()
        con = [3]

        def gio():
            con[0] -= 1
            return 0 if con[0] > 0 else 1
        with mock.patch.object(lkn, 'NHIP_HOP', 0.01):
            khoi_dong.cho_tra(self.an, 1, gio)
        self.assertEqual(len(goi), 1)                                            # kn-ds.json chưa đổi: không đọc lại

    def do(self, lk, n, tick):
        t0 = time.time()
        for i in range(n):
            r = lk.them('kn-%03d' % i, ky('kn-%03d' % i), gui=False)
            self.assertTrue(r.get('bat'), r)
        t1 = time.time()
        lk.lenh('de-xuat-lo', '')
        t2 = time.time()
        tick()
        t3 = time.time()
        lk.nhan_hop()
        t4 = time.time()
        dx = [x['dx']['tt'] for x in lk.trang_thai()['dang'] if x['nguon'] == 'toi']
        self.assertEqual(len(dx), n)
        self.assertEqual([x for x in dx if x not in ('cho', 'duyet')], [], dx)  # Host đã nhận n/n
        return t1 - t0, t2 - t1, t3 - t2, t4 - t3

    def test_do_thoi_gian_1_20_100(self):
        dong = []
        for n in (1, 20, 100):
            self.setUp()
            self.tick()
            self.an.dong_bo()
            ra, xep, host, doc = self.do(self.an, n, self.tick)
            so_phieu = n // lkn.LO_GUI + (1 if n % lkn.LO_GUI else 0)
            dong.append('hop-thu %3d ky nang: ra+bat tren may %.2fs, xep %d lo %.2fs, Host xu ly %.2fs, Ban Viec doc tra loi %.2fs (cong %.2fs; them toi da %ds cho vong nen)'
                        % (n, ra, so_phieu, xep, host, doc, ra + xep + host + doc, lkn.NHIP_HOP))
            self.assertLess(ra, 10)                                              # mục tiêu: 100 kỹ năng rà và bật trên máy dưới 10 giây
        for n in (1, 20, 100):
            self.setUp()
            kenh = lambda loai, d: mc.ky_nang_tt.kenh('An', loai, d)            # noqa: E731  kênh bàn: máy chủ làm ngay trong lời gọi
            lk = lkn.LuatKyNang(self.nha('An'), goc=os.path.join(self.tmp, 'An-kenh'), kenh=kenh)
            lk.dong_bo()
            ra, xep, host, doc = self.do(lk, n, lambda: None)
            dong.append('kenh    %3d ky nang: ra+bat tren may %.2fs, gui va Host xac nhan %.2fs (cong %.2fs)' % (n, ra, xep, ra + xep))
            self.assertLess(ra + xep, 30)                                        # mục tiêu: qua kênh Host xác nhận dưới 30 giây
        print('\n' + '\n'.join(dong))
        p = os.environ.get('B86_DO')
        if p:
            with open(p, 'w', encoding='utf-8') as f:
                f.write('\n'.join(dong) + '\n')

if __name__ == '__main__':
    unittest.main()
