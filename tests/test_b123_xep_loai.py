"""B123: bộ xếp loại nhận thêm tên văn bản hành chính (CV, TB, QĐ, TTr, NQ, BB, BG, ĐKMT, GPMT, số hiệu 652-QĐ-UBND)
và phần đầu văn bản có quốc hiệu; lượt xếp lại (LUAT_TEN) đưa các tệp Khác cũ về đúng mục, không dời tệp."""
import os
import sqlite3

from khung import *  # noqa: F401,F403

import test_b90_sua_tai_lieu as t90

QH = 'CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM Độc lập - Tự do - Hạnh phúc '

TEN = [
    ('(800). CV xác nhận ĐKMT Cơ sở Trạm cấp nước ấp A.pdf', 'Công văn'),
    ('(807) CV tiep nhan DKMT Tram cap nuoc B.pdf', 'Công văn'),
    ('5. TB chấp thuận chủ trương TTr 92 của Phòng Kinh tế.pdf', 'Công văn'),
    ('15. QĐ chỉ định thầu.pdf', 'Công văn'),
    ('QĐ thanh lap chi nhanh.pdf', 'Công văn'),
    ('4. 92-TTr-KT giao nhiệm vụ thu gom.pdf', 'Công văn'),
    ('9 tham khảo 652-QĐ-UBND.signed.pdf', 'Công văn'),
    ('81-KH-UBND .signed.pdf', 'Công văn'),
    ('1.KH-UBND 81.signed.pdf', 'Công văn'),
    ('1086-UBND-KT.signed.pdf', 'Công văn'),
    ('NQ-10-2025 phan cap nhiem vu.pdf', 'Công văn'),
    ('GPMT Cong ty A - LẦN 4.pdf', 'Giấy tờ pháp lý'),
    ('797 - DKMT_Xa A.docx', 'Giấy tờ pháp lý'),
    ('Bia DKMT Tram B.docx', 'Giấy tờ pháp lý'),
    ('GPKD thay doi lan 3.pdf', 'Giấy tờ pháp lý'),
    ('BBGN.pdf', 'Biên bản'),
    ('BB nghiem thu kho.docx', 'Biên bản'),
    ('BG thep phe thang 12.xlsx', 'Báo giá'),
    # chữ viết tắt giữa tên, hay KH, CT đầu tên: không phải loại văn bản
    ('KH Tran Van A.xlsx', 'Khác'),
    ('CT nha kho moi.pdf', 'Khác'),
    ('Danh sách TB phòng máy.xlsx', 'Danh sách'),
    ('Hop dong CV thep.pdf', 'Hợp đồng'),
]


class TenVanBan(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, tai_lieu, 'DANH_MUC', tai_lieu.DANH_MUC)
        tai_lieu.DANH_MUC = lambda: t90.DM

    def test_ten_ro_loai(self):
        self.assertEqual({t: tai_lieu.drive_loai(t90.duong(t)) for t, _l in TEN}, dict(TEN))

    def test_ho_so_moi_truong_la_kin_cong_van_thi_khong(self):
        self.assertTrue(tai_lieu.drive_kin(t90.duong('797 - DKMT_Xa A.docx')))
        self.assertFalse(tai_lieu.drive_kin(t90.duong('(800). CV xác nhận ĐKMT Cơ sở Trạm cấp nước ấp A.pdf')))

    def test_cv_la_ly_lich_thi_la_ho_so_nhan_su(self):
        chu = 'SƠ YẾU LÝ LỊCH. Họ tên: Nguyễn Văn A. Học vấn: đại học. Kinh nghiệm làm việc: 3 năm.'
        self.assertEqual(tai_lieu.drive_loai(t90.duong('CV Nguyen Van A.pdf'), chu), 'Hồ sơ nhân sự')
        self.assertEqual(tai_lieu.drive_loai(t90.duong('CV Nguyen Van A.pdf')), 'Công văn')    # không có chữ thì theo tên


class NoiDung(unittest.TestCase):
    def test_dau_van_ban_hanh_chinh(self):
        ca = [
            ('ỦY BAN NHÂN DÂN XÃ A ' + QH + 'Số: 950/UBND-KT V/v tiếp nhận đăng ký môi trường của cơ sở trạm cấp nước', 'Công văn'),
            ('ỦY BAN NHÂN DÂN XÃ A ' + QH + 'Số: 26/QĐ-UBND QUYẾT ĐỊNH về việc chỉ định thầu', 'Công văn'),
            ('UBND XÃ A PHÒNG KINH TẾ ' + QH + 'Số: 92/TTr-KT Xã A, ngày 3 tháng 6', 'Công văn'),
            ('CÔNG TY CỔ PHẦN A ' + QH + 'HỢP ĐỒNG KINH TẾ Số 12/2026 về việc thu gom chất thải', 'Hợp đồng'),
            ('CÔNG TY CỔ PHẦN A ' + QH + 'BIÊN BẢN NGHIỆM THU khối lượng hoàn thành', 'Biên bản'),
            ('CÔNG TY A ' + QH + 'PHIẾU ĐĂNG KÝ MÔI TRƯỜNG của cơ sở', 'Giấy tờ pháp lý'),
            ('cong ty a ' + tai_lieu.chuan(QH) + 'so: 81/kh-ubnd ke hoach thu gom', 'Công văn'),       # chữ trong sổ đã bỏ dấu
            ('Bảng tính dự toán: nội dung, đơn vị, số lượng, đơn giá. Thông báo cho khách sau.', 'Khác'),     # không có quốc hiệu
            ('CÔNG TY A ' + QH + 'Ngày 3 tháng 6 năm 2026', 'Khác'),
        ]
        self.assertEqual({c[:60]: tai_lieu.drive_loai(t90.duong('scan_0012.pdf'), c) for c, _l in ca}, {c[:60]: l for c, l in ca})

    def test_ten_ro_thang_noi_dung(self):
        chu = 'ỦY BAN NHÂN DÂN XÃ A ' + QH + 'Số: 950/UBND-KT'
        self.assertEqual(tai_lieu.drive_loai(t90.duong('BG thep.pdf'), chu), 'Báo giá')


class XepLai(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, tai_lieu, 'DANH_MUC', tai_lieu.DANH_MUC)
        tai_lieu.DANH_MUC = lambda: t90.DM

    def test_xep_lai_tep_khac_cu_khong_doi_tep(self):
        kho, db = t90.kho_drive()
        tep = {'(800). CV xác nhận ĐKMT A.txt': ('Chữ thường.', 'Công văn'),
               '797 - DKMT_Xa A.txt': ('Chữ thường.', 'Giấy tờ pháp lý'),
               'scan797.txt': ('ỦY BAN NHÂN DÂN XÃ A ' + QH + 'Số: 950/UBND-KT V/v tiếp nhận', 'Công văn'),
               'Ho so nang luc.txt': ('Giới thiệu công ty, năng lực, khách hàng tiêu biểu.', 'Khác'),
               'BG thep.txt': ('Đơn giá theo kg.', 'Biên bản')}       # người điều hành đã tự xếp Biên bản: giữ nguyên
        for t, (c, _l) in tep.items():
            t90.viet(os.path.join(kho, t90.duong(t)), c)
        tai_lieu.quet(kho, db)
        c = t90.bo_luat(db)
        c.execute("UPDATE tl SET loai='Khác'")
        c.execute("UPDATE tl SET loai='Biên bản', sua=1 WHERE ten='BG thep.txt'")
        c.commit()
        c.close()
        truoc = {f: os.path.getmtime(os.path.join(kho, t90.duong(f))) for f in tep}
        self.assertEqual(tai_lieu.xep_lai_theo_ten(db, kho), 3)
        c = sqlite3.connect(db)
        self.assertEqual(dict(c.execute('SELECT ten, loai FROM tl')), {t: l for t, (_c, l) in tep.items()})
        c.close()
        self.assertEqual({f: os.path.getmtime(os.path.join(kho, t90.duong(f))) for f in tep}, truoc)
        self.assertIsNone(tai_lieu.xep_lai_theo_ten(db, kho))


if __name__ == '__main__':
    unittest.main()
