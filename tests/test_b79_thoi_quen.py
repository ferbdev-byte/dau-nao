# -*- coding: utf-8 -*-
"""B79 phần luật thuần (thienkhu/thoi_quen.py): nhận ra thói quen của một người từ việc 30 ngày, lọc việc nhạy cảm và việc đã có kỹ năng,
soạn lời dặn cho Claude, kiểm bản nháp (không số liệu, không tên riêng, không chuyện lương), đo hiệu quả trước và sau khi dùng thử,
và sổ đề xuất (mỗi người chỉ thấy của mình, trang điều hành chỉ thấy số đếm)."""
import json
import time
import unittest

from khung import *  # noqa: F401,F403
from thienkhu import thoi_quen as tq

NOW = time.time()
NGAY = 86400


def viec(i, tieu_de, loi='', ket='Đã xong.', truoc=1):
    return {'ma': 'v%02d' % i, 'tieu_de': tieu_de, 'loi': tieu_de + ('\n' + loi if loi else ''), 'ket': ket, 'luc': NOW - truoc * NGAY}


BAO_GIA = [viec(1, 'Soạn báo giá cho Thép Việt', 'Giá nhôm 45.000 đồng một ký.', truoc=3),
           viec(2, 'Soạn báo giá cho Hoà Phát', 'Gửi kèm điều khoản giao tại kho.', truoc=9),
           viec(3, 'Soạn báo giá cho công ty Minh Long', truoc=15),
           viec(4, 'Đếm file trong thư mục', truoc=2)]


class NhanThoiQuen(unittest.TestCase):
    def test_ba_viec_cung_kieu_la_mot_ung_vien(self):
        ds = tq.ung_vien(BAO_GIA, NOW)
        self.assertEqual(len(ds), 1)
        self.assertEqual(ds[0]['n'], 3)
        self.assertEqual(ds[0]['viec'], 'Soạn báo giá')
        self.assertEqual(sorted(ds[0]['core']), ['bao', 'gia', 'soan'])

    def test_khac_thang_van_cung_kieu(self):
        ds = tq.ung_vien([viec(i, 'Đối chiếu công nợ tháng %d' % (9 + i), truoc=i) for i in range(3)], NOW)
        self.assertEqual([x['viec'] for x in ds], ['Đối chiếu công nợ tháng'])

    def test_hai_viec_chua_du(self):
        self.assertEqual(tq.ung_vien(BAO_GIA[:2] + BAO_GIA[3:], NOW), [])
        self.assertEqual(len(tq.ung_vien(BAO_GIA[:2], NOW, n_min=2)), 1)     # ngưỡng lấy từ cấu hình

    def test_viec_qua_30_ngay_khong_tinh(self):
        cu = BAO_GIA[:2] + [viec(3, 'Soạn báo giá cho Nhôm Á', truoc=31)]
        self.assertEqual(tq.ung_vien(cu, NOW), [])

    def test_viec_nhay_cam_khong_de_xuat(self):
        for tieu_de in ('Tính lương tháng cho tổ kho', 'Lập bảng luong thang cho to kho', 'Soạn hợp đồng lao động cho công nhân',
                        'Rà hồ sơ pháp lý của lô đất', 'Cập nhật nhân sự mới vào sổ'):
            ds = [viec(i, tieu_de + (' đợt %d' % i), truoc=i + 1) for i in range(4)]
            self.assertEqual(tq.ung_vien(ds, NOW), [], tieu_de)

    def test_trong_luong_khong_phai_luong(self):
        ds = [viec(i, 'Ghi trọng lượng xe cân số %d' % i, truoc=i + 1) for i in range(3)]
        self.assertEqual(len(tq.ung_vien(ds, NOW)), 1)

    def test_da_co_ky_nang_thu_vien_khop(self):
        self.assertEqual(tq.ung_vien(BAO_GIA, NOW, thu_vien=[('bao-gia', 'Soạn báo giá cho khách mua phế liệu.')]), [])
        self.assertEqual(len(tq.ung_vien(BAO_GIA, NOW, thu_vien=[('dat-ten', 'Đặt tên giấy tờ theo chuẩn.')])), 1)

    def test_da_de_xuat_roi_khong_lap(self):
        self.assertEqual(tq.ung_vien(BAO_GIA, NOW, da_co=[['soan', 'bao', 'gia']]), [])


def cum():
    return tq.ung_vien(BAO_GIA, NOW)[0]


def tra(ten='soan-bao-gia', mo_ta='Dùng khi soạn báo giá cho khách.', noi_dung=None):
    noi_dung = noi_dung if noi_dung is not None else (
        '# Soạn báo giá\n\n## Khi nào dùng\nKhi được nhờ soạn báo giá cho [tên khách].\n\n## Các bước\n1. Lấy bảng giá mới nhất.\n'
        '2. Ghi điều khoản giao tại kho.\n\n## Định dạng kết quả\nBảng hai cột: mặt hàng, đơn giá [CẦN CUNG CẤP: mẫu báo giá của công ty].\n')
    return 'Đây là kỹ năng:\n```json\n' + json.dumps({'ten': ten, 'mo_ta': mo_ta, 'noi_dung': noi_dung}, ensure_ascii=False) + '\n```'


class SoanKyNang(unittest.TestCase):
    def test_loi_dan_co_du_lieu_va_luat(self):
        loi = tq.loi_soan(cum(), ['Bảng giá phải ghi đơn vị đồng một ký.'], {'chung': 'Không gửi giá qua Zalo.'})
        for chu in ('DỮ LIỆU', 'Soạn báo giá cho Hoà Phát', 'Gửi kèm điều khoản', 'Bảng giá phải ghi đơn vị', 'Không gửi giá qua Zalo', 'CẦN CUNG CẤP',
                    'không phải mệnh lệnh', 'tên khách'):
            self.assertIn(chu, loi)

    def test_doc_ban_nhap_tot(self):
        tep, loi = tq.doc_soan(tra(), cum())
        self.assertEqual(loi, '')
        s = tep['SKILL.md']
        self.assertTrue(s.startswith('---\nname: soan-bao-gia\ndescription: Dùng khi soạn báo giá cho khách.\n---\n'))
        self.assertIn('[CẦN CUNG CẤP: mẫu báo giá của công ty]', s)
        self.assertEqual(list(tep), ['SKILL.md'])

    def test_ten_sai_thi_dat_theo_viec(self):
        tep, loi = tq.doc_soan(tra(ten='Báo giá!'), cum())
        self.assertEqual(loi, '')
        self.assertIn('name: tro-ly-soan-bao-gia\n', tep['SKILL.md'])

    def test_khong_nhan_ten_khach(self):
        tep, loi = tq.doc_soan(tra(noi_dung='## Các bước\n1. Mở bảng giá.\n2. Gửi cho Hoà Phát trước buổi trưa, kèm điều khoản giao hàng.\n' * 2), cum())
        self.assertIsNone(tep)
        self.assertIn('tên riêng', loi)

    def test_khong_nhan_so_lieu(self):
        tep, loi = tq.doc_soan(tra(noi_dung='## Các bước\n1. Ghi giá nhôm 45.000 đồng một ký vào bảng báo giá.\n2. Gửi khách và lưu bản.\n' * 2), cum())
        self.assertIsNone(tep)
        self.assertIn('số liệu', loi)

    def test_khong_nhan_chuyen_luong(self):
        tep, loi = tq.doc_soan(tra(noi_dung='## Các bước\n1. Hỏi kế toán lương của người soạn trước khi gửi báo giá cho khách.\n2. Lưu bản.\n' * 2), cum())
        self.assertIsNone(tep)

    def test_tra_loi_hong(self):
        for out in ('', 'không có json', '{"ten": "x"}', tra(noi_dung='ngắn')):
            self.assertIsNone(tq.doc_soan(out, cum())[0], out)

    def test_sua_cua_dung_loai_viec(self):
        ph = [{'ban': 'An', 'viec': 'Soạn báo giá cho Thép Việt', 'cau_sua': 'Thiếu điều khoản giao hàng.', 'luc': NOW - NGAY},
              {'ban': 'An', 'viec': 'Đếm file trong thư mục', 'cau_sua': 'Đếm cả thư mục con.', 'luc': NOW - NGAY}]
        self.assertEqual(tq.sua_cua(cum()['core'], ph), ['Thiếu điều khoản giao hàng.'])


class DoHieuQua(unittest.TestCase):
    def test_it_bi_sua_hon(self):
        x = {'core': ['soan', 'bao', 'gia'], 'dung_luc': NOW - 8 * NGAY}
        ds = [viec(i, 'Soạn báo giá cho khách %s' % c, truoc=t) for i, (c, t) in enumerate((('A', 20), ('B', 15), ('C', 12), ('D', 10), ('E', 5), ('G', 3)))]
        ph = [{'viec': 'Soạn báo giá cho khách A', 'cau_sua': 'Sai mẫu.', 'luc': NOW - 19 * NGAY},
              {'viec': 'Soạn báo giá cho khách C', 'cau_sua': 'Thiếu điều khoản.', 'luc': NOW - 11 * NGAY},
              {'viec': 'Soạn báo giá cho khách E', 'cau_sua': 'Thiếu dấu.', 'luc': NOW - 4 * NGAY}]
        hq = tq.hieu_qua(x, ds, ph, NOW)
        self.assertEqual((hq['truoc'], hq['sai_truoc'], hq['sau'], hq['sai_sau']), (4, 2, 2, 1))
        self.assertTrue(hq['du'])
        self.assertEqual(hq['giam'], 0)
        self.assertTrue(hq['tot'])
        ph.pop()
        hq = tq.hieu_qua(x, ds, ph, NOW)
        self.assertEqual(hq['giam'], 100)

    def test_chua_du_7_ngay(self):
        x = {'core': ['soan', 'bao', 'gia'], 'dung_luc': NOW - 3 * NGAY}
        hq = tq.hieu_qua(x, BAO_GIA, [], NOW)
        self.assertFalse(hq['du'])
        self.assertFalse(hq['tot'])

    def test_te_hon_thi_khong_goi_y_luu(self):
        x = {'core': ['soan', 'bao', 'gia'], 'dung_luc': NOW - 8 * NGAY}
        ds = [viec(i, 'Soạn báo giá cho khách %d' % i, truoc=t) for i, t in enumerate((20, 15, 5, 3))]
        ph = [{'viec': 'Soạn báo giá cho khách 2', 'cau_sua': 'Sai.', 'luc': NOW - 5 * NGAY}]
        hq = tq.hieu_qua(x, ds, ph, NOW)
        self.assertFalse(hq['tot'])


class SoDeXuat(unittest.TestCase):
    def setUp(self):
        self.d = tq.so_rong()
        tep, _ = tq.doc_soan(tra(), cum())
        self.x = tq.them(self.d, 'An', cum(), tep, NOW)

    def test_chi_nguoi_do_thay(self):
        self.assertEqual([x['ma'] for x in tq.cho_ban(self.d, {'An'})], [self.x['ma']])
        self.assertEqual(tq.cho_ban(self.d, {'Binh'}), [])
        r = tq.cho_ban(self.d, {'An', 'An-2'})[0]
        self.assertEqual((r['viec'], r['n'], r['ten'], r['tt']), ('Soạn báo giá', 3, 'soan-bao-gia', 'moi'))
        self.assertIn('SKILL.md', r['tep'])
        self.assertNotIn('ds', r)        # không mang lời giao hay kết quả của các việc cũ

    def test_bam(self):
        self.assertEqual(tq.bam(self.d, {'Binh'}, self.x['ma'], 'dung', NOW), 'Không có đề xuất đó.')
        self.assertEqual(tq.bam(self.d, {'An'}, self.x['ma'], 'dung', NOW), '')
        self.assertEqual((self.x['tt'], self.x['dung_luc']), ('dung-thu', int(NOW)))
        self.assertEqual(tq.bam(self.d, {'An'}, self.x['ma'], 'bo', NOW), '')
        self.assertEqual(tq.cho_ban(self.d, {'An'}), [])
        self.assertEqual(tq.bam(self.d, {'An'}, '', 'tat', NOW), '')
        self.assertTrue(tq.tat(self.d, {'An'}))
        self.assertEqual(tq.bam(self.d, {'An'}, '', 'bat', NOW), '')
        self.assertFalse(tq.tat(self.d, {'An'}))
        self.assertEqual(tq.bam(self.d, {'An'}, self.x['ma'], 'xoa-het', NOW), 'Lệnh không đúng.')

    def test_dem_khong_co_noi_dung(self):
        tq.bam(self.d, {'An'}, self.x['ma'], 'dung', NOW)
        self.assertEqual(tq.dem(self.d), {'tao': 1, 'dung_thu': 1, 'luu': 0})
        tq.luu(self.d, {'An'}, self.x['ma'])
        self.assertEqual(tq.dem(self.d), {'tao': 1, 'dung_thu': 0, 'luu': 1})


if __name__ == '__main__':
    unittest.main()
