# -*- coding: utf-8 -*-
"""B265a-3: tìm tài liệu theo ý người hỏi qua tin nhắn (thienkhu/tim_y.py, nối ở may_chu/zalo_bot._tim).

Câu hỏi thật của người dùng: "công văn mới nhất", "biên bản nghiệm thu", "giấy phép môi trường", "hồ sơ năng lực gửi a",
"có hd mua bán phế liệu bia lâm sơn ko", "hóa đơn đã cấp số". Tên, khách, nội dung trong tệp này đều là dữ liệu giả, sổ tạm.
Chạy: python van-phong/test_server.py test_b265_tim_y"""
from khung import *  # noqa: F401,F403
import datetime
import re

from thienkhu import tai_lieu, tim_y  # noqa: E402

HOM_NAY = datetime.date(2026, 12, 20)
NOW = datetime.datetime(2026, 12, 20, 9, 0).timestamp()


class HieuCau(unittest.TestCase):
    """Quy tắc thuần: bỏ chữ đệm, nhận loại, "mới nhất", khoá."""

    def h(self, q):
        y = tim_y.hieu(q)
        return y and (y['loai'], y['moi'], [k[0] for k in y['khoa']])

    def test_sau_cau_kieu_nguoi_dung(self):
        self.assertEqual(self.h('công văn mới nhất'), ('Công văn', True, []))
        self.assertEqual(self.h('biên bản nghiệm thu'), ('Biên bản', False, ['nghiem thu']))
        self.assertEqual(self.h('giấy phép môi trường'), ('Giấy tờ pháp lý', False, ['giay phep moi truong']))
        self.assertEqual(self.h('hồ sơ năng lực gửi a'), ('', False, ['ho so nang luc']))
        self.assertEqual(self.h('có hd mua bán phế liệu bia lâm sơn ko'), ('Hợp đồng', False, ['mua', 'ban', 'phe lieu', 'bia', 'lam', 'son']))
        self.assertEqual(self.h('hóa đơn đã cấp số'), ('Hoá đơn', False, ['da', 'cap', 'so']))

    def test_moi_co_dau_khac_moi_truong(self):
        self.assertFalse(tim_y.hieu('giấy phép môi trường')['moi'])        # "môi" bỏ dấu trùng "mới": chỉ "mới nhất", "mới" có dấu mới là ý mới nhất
        self.assertTrue(tim_y.hieu('báo giá mới')['moi'])
        self.assertTrue(tim_y.hieu('gửi em báo giá gần đây nhất ạ')['moi'])

    def test_cau_co_thang_ngay_de_duong_cu_lo(self):
        self.assertIsNone(tim_y.hieu('báo giá tháng 12'))
        self.assertIsNone(tim_y.hieu('công nợ 11/2026'))
        self.assertIsNone(tim_y.hieu('gửi em ạ'))                           # chỉ còn chữ đệm: không có gì để tìm

    def test_chu_dem_giua_cau_khong_bo_ten_nguoi(self):
        self.assertEqual(self.h('hợp đồng Minh Châu'), ('Hợp đồng', False, ['minh', 'chau']))    # "minh" đứng giữa: là tên
        self.assertEqual(self.h('hợp đồng Bảo Long'), ('Hợp đồng', False, ['bao', 'long']))           # Long, Lâm là tên: không là chữ đệm
        self.assertEqual(self.h('anh gửi em hợp đồng Tuấn Phát nhé ạ'), ('Hợp đồng', False, ['tuan', 'phat']))


class NgayGiayTo(unittest.TestCase):
    def test_ngay_trong_ten_roi_noi_dung_roi_ngay_sua(self):
        mt = datetime.datetime(2026, 12, 17).timestamp()
        self.assertEqual(tim_y.ngay_giay_to('BG_AhXuLy_2026-07-14.pdf', '', mt, HOM_NAY), (datetime.date(2026, 7, 14), 'ten'))
        self.assertEqual(tim_y.ngay_giay_to('CV.pdf', 'An Giang, ngày 5 tháng 11 năm 2026', mt, HOM_NAY), (datetime.date(2026, 11, 5), 'chu'))
        self.assertEqual(tim_y.ngay_giay_to('CV.pdf', 'Hạn nộp 05/11/2026', mt, HOM_NAY), (datetime.date(2026, 11, 5), 'chu'))
        self.assertEqual(tim_y.ngay_giay_to('CV.pdf', 'không có ngày', mt, HOM_NAY), (datetime.date(2026, 12, 17), 'sua'))
        self.assertEqual(tim_y.ngay_giay_to('CV.pdf', 'ngày 5 tháng 11 năm 2099', mt, HOM_NAY)[1], 'sua')     # ngày ở tương lai: không tin


class TimY(unittest.TestCase):
    def setUp(self):
        self.kho = tempfile.mkdtemp(prefix='b265y-', dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        d = os.path.join(self.kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC)
        viet(os.path.join(d, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': 'Cong-ty'}]}))
        for ten, chu in (('CV_ThongBaoCu_2026-03-01.txt', 'CÔNG VĂN\nV/v thông báo lịch làm việc.'),
                         ('CV_ThongBaoMoi_2026-11-20.txt', 'CÔNG VĂN\nV/v thông báo lịch nghỉ cuối năm.'),
                         ('CV_KhongNgayTrongTen_A.txt', 'CÔNG VĂN\nAn Giang, ngày 05 tháng 10 năm 2026\nV/v đề nghị xác nhận.'),
                         ('CV_KhongNgayTrongTen_B.txt', 'CÔNG VĂN\nAn Giang, ngày 02 tháng 12 năm 2026\nV/v đề nghị xác nhận.'),
                         ('BB_NghiemThuCongTrinhA_2026-06-10.txt', 'BIÊN BẢN NGHIỆM THU\nCông trình A đạt yêu cầu.'),
                         ('BB_GiaoNhanKhoB_2026-09-10.txt', 'BIÊN BẢN GIAO NHẬN\nGiao nhận kho B.'),
                         ('GPMT_CoSoXyz_2026-04-15.txt', 'GIẤY PHÉP MÔI TRƯỜNG\nCơ sở Xyz được cấp phép.'),
                         ('TL_DangKyKhac_2026-05-01.txt', 'Đăng ký khác, không liên quan.'),
                         ('HSNL_2025.txt', 'HỒ SƠ NĂNG LỰC\nCông ty có nhiều năm kinh nghiệm.'),
                         ('HDTL - KHACH HANG BIA LAM SON 2024.txt', 'HỢP ĐỒNG THANH LÝ\nMua bán phế liệu, bên B là Bia Lâm Sơn, ngày 10 tháng 5 năm 2024.'),
                         ('HD_MuaBanPheLieuKimLong_2026-08-01.txt', 'HỢP ĐỒNG MUA BÁN\nPhế liệu sắt, bên B là Kim Long.'),
                         ('HD_CungCapDichVuHoaPhat_2026-10-05.txt', 'HỢP ĐỒNG DỊCH VỤ\nDịch vụ xử lý, bên B là Hoà Phát.')):
            viet(os.path.join(d, 'Cong-ty', ten), chu)
        tai_lieu.quet(self.kho, self.db)

    def tim(self, q):
        y = tim_y.hieu(q)
        ket = {}
        ds, chac = tim_y.tim(self.db, y, 30, ket=ket, now=NOW) if y else ([], False)
        return [x['ten'] for x in ds], chac

    def test_cong_van_moi_nhat_theo_ngay_cua_giay_to(self):
        ten, chac = self.tim('công văn mới nhất')
        self.assertEqual(ten[0], 'CV_KhongNgayTrongTen_B.txt')             # ngày 02/12 ghi trong nội dung, mới hơn 20/11 trong tên của tệp kia
        self.assertEqual(ten[1], 'CV_ThongBaoMoi_2026-11-20.txt')
        self.assertTrue(chac)
        self.assertEqual(set(ten), {'CV_ThongBaoCu_2026-03-01.txt', 'CV_ThongBaoMoi_2026-11-20.txt', 'CV_KhongNgayTrongTen_A.txt', 'CV_KhongNgayTrongTen_B.txt'})

    def test_bien_ban_nghiem_thu_khong_vo_bien_ban_khac(self):
        self.assertEqual(self.tim('biên bản nghiệm thu')[0], ['BB_NghiemThuCongTrinhA_2026-06-10.txt'])
        self.assertTrue(self.tim('gửi em biên bản nghiệm thu ạ')[1])      # một tệp, khớp ở tên: chắc

    def test_giay_phep_moi_truong_ra_tep_viet_tat_gpmt(self):
        ten, _ = self.tim('giấy phép môi trường')
        self.assertEqual(ten[0], 'GPMT_CoSoXyz_2026-04-15.txt')
        self.assertNotIn('TL_DangKyKhac_2026-05-01.txt', ten)

    def test_ho_so_nang_luc_gui_a(self):
        self.assertEqual(self.tim('hồ sơ năng lực gửi a'), (['HSNL_2025.txt'], True))        # "gửi", "a" là chữ đệm, không là khoá; tên tệp viết tắt HSNL khớp, chỉ một tệp: chắc

    def test_hd_mua_ban_phe_lieu_bia_sai_gon_ra_tep_hdtl(self):
        ten, chac = self.tim('có hd mua bán phế liệu bia lâm sơn ko')
        self.assertEqual(ten, ['HDTL - KHACH HANG BIA LAM SON 2024.txt'])                   # "mua bán phế liệu" không có trong tên tệp nhưng chỉ chữ hiếm (bia, sài, gòn) quyết
        self.assertTrue(chac)

    def test_khong_co_thi_khong_vo_tep_khac(self):
        self.assertEqual(self.tim('có hd mua bán phế liệu bia hà nội ko'), ([], False))      # "hà nội" không ai có; hợp đồng mua bán phế liệu khác không được đưa thay
        self.assertEqual(self.tim('hợp đồng Kim Long xyz'), ([], False))
        self.assertEqual(self.tim('biên bản nghiệm thu công trình Q'), ([], False))

    def test_chi_co_loai_thi_tra_cac_tep_cua_loai_do_moi_truoc(self):
        self.assertEqual(self.tim('hóa đơn qwv'), ([], False))            # không có hoá đơn nào, khoá qwv không ai có: rỗng
        self.assertEqual(self.tim('hóa đơn Kim Long'), (['HD_MuaBanPheLieuKimLong_2026-08-01.txt'], False))   # không có hoá đơn: đưa hợp đồng cùng tên để chọn, không gửi ngay
        ten, _ = self.tim('hợp đồng')
        self.assertEqual(ten[0], 'HD_CungCapDichVuHoaPhat_2026-10-05.txt')


class LocTepThu(unittest.TestCase):
    """Tệp thử của người làm nằm lẫn trong Drive (THU_*, thunghiem, ảnh finalcheck/recheck): trợ lý không đưa ra, công văn mới nhất là công văn thật."""

    def test_nhan_ra_tep_thu(self):
        for ten in ('THU_Cong-van-12-2026.docx', 'thu_bg_x.xlsx', 'THU_HD_Xyz.docx', 'thunghiem.docx', 'finalcheck-03.png', 'recheck2-11.png'):
            self.assertTrue(tim_y.la_tep_thu(ten), ten)
        for ten in ('Thu moi 2026.docx', 'CV_Thu_Moi.docx', 'Thư mời họp.docx', 'BB_NghiemThu_2026.docx', 'thunghiem-khach.docx'):
            self.assertFalse(tim_y.la_tep_thu(ten), ten)

    def test_cong_van_moi_nhat_bo_qua_tep_thu(self):
        kho = tempfile.mkdtemp(prefix='b265y-thu-', dir=TMP)
        db = os.path.join(kho, 'so.db')
        d = os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC)
        viet(os.path.join(d, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': 'Cong-ty'}]}))
        for ten, chu in (('THU_Cong-van-12-2026.docx', 'CÔNG VĂN\nThử nghiệm.'),
                         ('CV_ThongBaoThat_2026-11-20.txt', 'CÔNG VĂN\nV/v thông báo lịch nghỉ cuối năm.'),
                         ('THU_HD_Xyz_2026-11-05.txt', 'HỢP ĐỒNG\nThử nghiệm.')):
            viet(os.path.join(d, 'Cong-ty', ten), chu)
        tai_lieu.quet(kho, db)
        ds, chac = tim_y.tim(db, tim_y.hieu('công văn mới nhất'), 30, now=NOW)
        self.assertEqual([x['ten'] for x in ds], ['CV_ThongBaoThat_2026-11-20.txt'])
        self.assertTrue(chac)
        self.assertEqual(tim_y.tim(db, tim_y.hieu('hợp đồng'), 30, now=NOW), ([], False))      # chỉ còn tệp thử: nói không có


class ChuBotTrongCauTraLoi(unittest.TestCase):
    def test_cau_may_chu_tra_xung_em_khong_co_chu_bot(self):
        goc = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'van-phong', 'thienkhu', 'may_chu', 'zalo_bot.py')
        with open(goc, encoding='utf-8') as f:
            chu = f.read()
        cau = re.findall(r"'(?:chu|msg|text)': '([^']*)'", chu)
        self.assertTrue(cau)
        self.assertEqual([x for x in cau if re.search(r'\b[Bb]ot\b', x)], [])
        self.assertIn('Em không gửi tệp khác thay', chu)
        self.assertIn('Em ngừng gửi tệp tới 0h', chu)


if __name__ == '__main__':
    unittest.main()
