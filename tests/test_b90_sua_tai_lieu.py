# -*- coding: utf-8 -*-
"""B90: bốn lỗi tài liệu chủ thấy ngày 12/12/2026.

1. Xếp loại sai: đúng 11 tệp mẫu THU_* trên máy chủ (tên thật, chữ giả). "Khối lượng thực nhận" của biên bản không phải "lương thực nhận";
   mã loại PC_, BG_ đứng sau tiền tố THU_ vẫn nói rõ loại. Bảng lương thật (có dấu hay không dấu) vẫn bị giữ. Máy chủ xếp lại các tệp cũ.
2. Lịch kéo Drive: 15 phút trong giờ làm thứ Hai tới thứ Bảy, 60 phút ngoài giờ; Google báo quá tải thì lùi; đếm lượt gọi rclone.
3. Bản nháp: không ra khi tìm, không tới trợ lý; chủ thấy ở Tài liệu của tôi với nhãn Bản nháp.
4. Bàn không được kéo Drive: nói rõ dòng bảng nhân sự thiếu; bàn của đội máy chủ không vào danh sách cảnh báo.
Chạy: python van-phong/test_server.py test_b90_sua_tai_lieu"""
import sqlite3

from khung import *  # noqa: F401,F403
from unittest import mock

import test_b57_gia_lap as t57
import test_b87_nhat_ky_nhan as t87
from thienkhu import nhat_ky_nhan as nkn, tri_thuc  # noqa: E402
from thienkhu.phong import drive as drv  # noqa: E402

NK = mc.nhat_ky_nhan
DM = {'HD': 'Hợp đồng', 'BG': 'Báo giá', 'PC': 'Phiếu cân'}      # bảng tên chuẩn trên máy chủ
# 11 tệp mẫu của chủ: tên thật, chữ giả viết như người làm (có dấu), loại đúng
THU = [
    ('THU_bang-luong-thu.xlsx', 'BẢNG LƯƠNG THÁNG 11/2026. Họ tên, Lương cơ bản, Phụ cấp, Thực lĩnh.', 'Bảng lương'),
    ('THU_BG_KimLong_2026-12-10-NHAP.docx', 'BÁO GIÁ thép phế cho Công ty Kim Long. Đơn giá theo kg, giao tại kho.', 'Báo giá'),
    ('THU_BG_PheLieuHungPhat_2026-12-01.xlsx', 'Mặt hàng, đơn giá, số lượng, thành tiền. Giá áp dụng tới hết tháng 12.', 'Báo giá'),
    ('THU_Bien-ban-giao-nhan-KimLong_2026-11-07.docx', 'BIÊN BẢN GIAO NHẬN HÀNG HOÁ. Bên giao: Kim Long. Khối lượng thực nhận: 12,5 tấn thép phế. '
                                                        'Số lượng thực nhận khớp phiếu cân.', 'Biên bản'),
    ('THU_Cong-no-khach-hang_11-2026.xlsx', 'Khách hàng, số dư đầu kỳ, phát sinh, đã trả, còn nợ.', 'Công nợ'),
    ('THU_Cong-van-12-2026.docx', 'Kính gửi Sở Tài nguyên. Công ty xin báo về việc thu gom phế liệu tháng 12.', 'Công văn'),
    ('THU_HD_ThepKimLong_2026-11-05.docx', 'HỢP ĐỒNG MUA BÁN PHẾ LIỆU giữa hai bên, số lượng, đơn giá, thời hạn thanh toán.', 'Hợp đồng'),
    ('THU_Hoa-don-VAT-MinhTam_11-2026.xlsx', 'Hoá đơn giá trị gia tăng. Ký hiệu, số hoá đơn, thuế suất 10%.', 'Hoá đơn'),
    ('THU_PC_0912_2026-12-03.xlsx', 'Biển số xe 51C-482.17. Cân lần 1, cân lần 2, khối lượng hàng.', 'Phiếu cân'),
    ('THU_Phieu-mua-hang-PM0045.pdf', 'Phiếu mua hàng số PM0045. Người bán, mặt hàng, khối lượng, đơn giá.', 'Khác'),      # chưa có mục riêng
    ('THU_Phieu-thu-chi_11-2026.xlsx', 'Phiếu thu, phiếu chi tháng 11. Ngày, nội dung, số tiền.', 'Phiếu thu chi'),
]


def duong(ten, ban='Cuong'):
    return os.path.join(tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, '01_LamViec_NhanSu', ban, '1_DangLam', ten)


def kho_drive():
    """Kho tạm có sổ Drive (nguồn 01_LamViec_NhanSu) và thư mục bàn Cuong, để quet() xếp các tệp vào khu drive."""
    kho = tempfile.mkdtemp(dir=TMP)
    viet(os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': '01_LamViec_NhanSu'}]}))
    os.makedirs(os.path.join(kho, 'Nhan-vien', 'Cuong'), exist_ok=True)
    return kho, os.path.join(kho, 'so.db')


def bo_luat(db):
    c = tai_lieu.mo(db)
    c.execute('DELETE FROM luat') if c.execute("SELECT name FROM sqlite_master WHERE name='luat'").fetchone() else None
    return c


class XepLoai(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, tai_lieu, 'DANH_MUC', tai_lieu.DANH_MUC)
        tai_lieu.DANH_MUC = lambda: DM

    def test_muoi_mot_tep_mau_dung_loai(self):
        self.assertEqual({t: tai_lieu.drive_loai(duong(t), c) for t, c, _l in THU}, {t: l for t, _c, l in THU})

    def test_luong_that_van_bi_giu(self):
        for chu in ('Tổng hợp tháng 11. Lương thực nhận của từng người.', 'Tong hop thang 11. luong thuc nhan cua tung nguoi.',
                    'LƯƠNG CƠ BẢN và THỰC LĨNH', 'Biên bản giao nhận. Khối lượng thực nhận 12 tấn. Tổng lương tháng 11.',
                    'Ngày công 26, phụ cấp xăng xe'):
            self.assertEqual(tai_lieu.drive_loai(duong('Tong-hop-thang-11.xlsx'), chu), 'Bảng lương', chu)
            self.assertEqual(tai_lieu.nhay_cam('Nhan-vien/NhanvienD/Tong hop thang 11.xlsx', 'nv', chu), 'Bảng lương', chu)
        self.assertNotEqual(tai_lieu.nhay_cam('Nhan-vien/NhanvienD/Bien ban giao nhan.docx', 'nv', THU[3][1]), 'Bảng lương')
        self.assertTrue(tai_lieu.drive_kin(duong('THU_bang-luong-thu.xlsx')))

    def test_ma_loai_sau_tien_to(self):
        self.assertEqual(tai_lieu.drive_loai(duong('Scan_BG_KhachB.pdf')), 'Báo giá')
        self.assertEqual(tai_lieu.drive_loai(duong('THU_pc_0912.xlsx')), 'Khác')           # mã viết thường giữa tên: không đoán
        tai_lieu.DANH_MUC = lambda: {}
        self.assertEqual(tai_lieu.drive_loai(duong('THU_PC_0912_2026-12-03.xlsx')), 'Khác')   # chưa có bảng tên chuẩn: không đoán mã

    def test_may_chu_xep_lai_cac_tep_cu(self):
        """Sổ giữ chữ đã bỏ dấu: lượt xếp lại đọc lại file gốc cho tệp chỉ thành Bảng lương nhờ chữ bên trong."""
        kho, db = kho_drive()
        for t, c, _l in THU:
            viet(os.path.join(kho, os.path.splitext(duong(t))[0] + '.txt'), c)       # đuôi .txt để đọc được chữ
        tai_lieu.quet(kho, db)
        c = bo_luat(db)
        c.execute("UPDATE tl SET loai='Bảng lương' WHERE ten LIKE 'THU_Bien-ban%' OR ten LIKE 'THU_bang-luong%'")      # xếp theo luật cũ
        c.execute("UPDATE tl SET loai='Khác' WHERE ten LIKE 'THU_PC_%' OR ten LIKE 'THU_BG_PheLieu%'")
        c.commit()
        c.close()
        self.assertEqual(tai_lieu.xep_lai_theo_ten(db, kho), 3)
        c = tai_lieu.mo(db)
        ra = {os.path.splitext(t)[0]: l for t, l in c.execute('SELECT ten, loai FROM tl')}
        c.close()
        self.assertEqual(ra, {os.path.splitext(t)[0]: l for t, _c, l in THU})
        self.assertIsNone(tai_lieu.xep_lai_theo_ten(db, kho))

    def test_xep_lai_khong_doc_duoc_file_thi_giu_bang_luong(self):
        kho, db = kho_drive()
        p = os.path.join(kho, duong('THU_Bien-ban-giao-nhan.txt'))
        viet(p, THU[3][1])
        tai_lieu.quet(kho, db)
        c = bo_luat(db)
        c.execute("UPDATE tl SET loai='Bảng lương'")
        c.commit()
        c.close()
        os.remove(p)
        self.assertEqual(tai_lieu.xep_lai_theo_ten(db, kho), 0)
        c = tai_lieu.mo(db)
        self.assertEqual(c.execute('SELECT loai FROM tl').fetchone()[0], 'Bảng lương')
        c.close()


class BanNhap(unittest.TestCase):
    def test_nhan_ra_ban_nhap(self):
        ra = {t: tai_lieu.la_nhap({'ten': t}) for t in ('THU_BG_KimLong_2026-12-10-NHAP.docx', 'Bao gia ban nháp.docx', 'Hop dong_NHAP.pdf',
                                                         'phieu-nhap-kho.xlsx', 'Phieu NHAP kho 12.xlsx', 'Bao gia.docx')}
        self.assertEqual(ra, {'THU_BG_KimLong_2026-12-10-NHAP.docx': True, 'Bao gia ban nháp.docx': True, 'Hop dong_NHAP.pdf': True,
                              'phieu-nhap-kho.xlsx': False, 'Phieu NHAP kho 12.xlsx': False, 'Bao gia.docx': False})

    def test_khong_ra_khi_tim_va_khong_toi_tro_ly(self):
        kho, db = kho_drive()
        for t in ('THU_BG_KimLong_2026-12-10-NHAP.txt', 'THU_BG_KimLong_2026-12-01.txt'):
            viet(os.path.join(kho, duong(t)), 'Báo giá thép phế Kim Long')
        tai_lieu.quet(kho, db)
        ten = [d['ten'] for d in tai_lieu.tim(db, 'Kim Long')[0]]
        self.assertIn('THU_BG_KimLong_2026-12-01.txt', ten)
        self.assertNotIn('THU_BG_KimLong_2026-12-10-NHAP.txt', ten)
        c = tai_lieu.mo(db)
        c.row_factory = sqlite3.Row
        d = dict(c.execute("SELECT * FROM tl WHERE ten LIKE '%NHAP%'").fetchone())
        c.close()
        self.assertEqual(tai_lieu.quyen('Cuong', d), 'an')
        self.assertFalse(tri_thuc.duoc_doc(None, d))           # trợ lý của người điều hành
        self.assertFalse(tri_thuc.duoc_doc('Cuong', d))
        self.assertEqual(nkn.TT['nhap'], 'Bản nháp')


class LichKeo(unittest.TestCase):
    def lt(self, *a):
        return time.mktime(a + (0, 0, -1))

    def test_nhip_theo_gio_lam_thu_hai_toi_thu_bay(self):
        g = ((7, 0), (19, 0))
        n = lambda *a: nkn.nhip_keo(self.lt(*a), 900, 3600, g)     # noqa: E731
        self.assertEqual([n(2026, 12, 12, 10, 0, 0), n(2026, 12, 12, 19, 0, 0), n(2026, 12, 13, 10, 0, 0), n(2026, 12, 14, 6, 59, 0), n(2026, 12, 14, 7, 0, 0)],
                         [900, 3600, 3600, 3600, 900])      # thứ Bảy trong giờ; 19:00; Chủ nhật; thứ Hai trước giờ và đầu giờ

    def test_lan_keo_toi(self):
        g = lambda now, lan, lap, ngoai=0, lui=0: time.strftime('%d %H:%M', time.localtime(        # noqa: E731
            nkn.lan_keo_toi(now, lan, lap, (21, 30), ((7, 0), (19, 0)), ngoai, lui)))
        t = self.lt(2026, 12, 12, 10, 0, 0)          # thứ Bảy
        self.assertEqual(g(t, t - 300, 900, 3600), '12 10:11')
        self.assertEqual(g(t, t - 300, 900, 3600, 900), '12 10:26')                 # Google vừa báo quá tải: lùi thêm 15 phút
        self.assertEqual(g(t + 10 * 3600, t + 9 * 3600 + 2640, 900, 3600), '12 20:45')   # lần cuối 19:44, ngoài giờ: 60 phút sau
        self.assertEqual(g(t + 10 * 3600, t + 9 * 3600 + 2640, 900, 0), '13 21:31')      # ngoài giờ chỉ kéo đêm; mai là Chủ nhật
        self.assertEqual(g(t, 0, 0), '12 21:31')

    def phong(self, **k):
        kho = tempfile.mkdtemp(dir=TMP)
        return drv.TaiLieuDrive(kho, chay=lambda lenh, het: 0, nhat_ky=os.path.join(kho, 'drive.log'), **k)

    def test_chu_lich(self):
        self.assertEqual(self.phong(lap=900, lap_ngoai=3600)._nhip(),
                         'Giờ làm từ 07:00 đến 19:00, thứ Hai tới thứ Bảy: máy chủ kéo mỗi 15 phút. Ngoài giờ: mỗi 60 phút.')
        self.assertEqual(self.phong(lap=900)._nhip(), 'Giờ làm từ 07:00 đến 19:00, thứ Hai tới thứ Bảy: máy chủ kéo mỗi 15 phút. Ngoài giờ: lúc 21:30 mỗi đêm.')
        self.assertEqual(self.phong()._nhip(), 'Mỗi đêm lúc 21:30 máy tự kéo.')
        self.assertEqual(mc.nen.DRIVE_LAP_NGOAI, 300)
        self.assertLessEqual(mc.nen.DRIVE_LAP + 60 + 60, 300)      # B265a-3: nhịp + lượt kiểm mỗi phút + kéo và quét: file mới trên Drive có trong danh mục dưới 5 phút

    def test_lui_khi_google_bao_qua_tai_va_dem_luot_goi(self):
        ph = self.phong(lap=900, lap_ngoai=3600)
        viet(ph.nhat_ky, 'cu: rateLimitExceeded\n')         # dòng của lượt trước: không tính
        loi = '2026/12/12 10:00:01 ERROR : googleapi: Error 403: User Rate Limit Exceeded, userRateLimitExceeded\n'

        def mot_luot(qua_tai):
            def keo(rc, nguon, now):
                ph._chay(['rclone', 'copy'], 60)
                if qua_tai:
                    with open(ph.nhat_ky, 'a', encoding='utf-8') as f:
                        f.write(loi)
            ph._keo.acquire()
            with mock.patch.object(ph, '_keo_het', keo):
                ph._lam_keo('rclone', [{'ten': 'x'}], time.time())
            return ph._lui
        self.assertEqual([mot_luot(True), mot_luot(True), mot_luot(False), mot_luot(False)], [drv.LUI_DAU, 2 * drv.LUI_DAU, 0, 0])
        for _ in range(8):
            mot_luot(True)
        self.assertEqual(ph._lui, drv.LUI_TOI_DA)
        self.assertEqual(ph._goi['so'], 12)
        self.assertIn('Google vừa báo quá tải nên lượt kế lùi thêm 240 phút.', ph._nhip())


class TheoDoiB90(t87._NenB87):
    def test_ban_nhap_va_lich_tren_tai_lieu_cua_toi(self):
        s = self.s
        viet(os.path.join(s.xa, t57.LAM, t57.BAN, '1_DangLam', THU[1][0]), THU[1][1])
        self.keo()
        s.quet(s.t)
        j = NK.theo_doi('An', 'An', s.ph, s.t)
        self.assertEqual(next(t['tt'] for t in j['tep'] if t['ten'] == THU[1][0]), 'nhap')
        self.assertIn('Giờ làm từ', j['keo']['lich'])

    def test_ly_do_theo_bang_nhan_su_va_bo_doi_may_chu(self):
        s = self.s
        with mock.patch.object(s.ph, 'cau_hinh_bang', lambda: {'bang': 'x', 'ten': 'Bang'}), mock.patch.object(s.ph, 'ds_chi_ban', lambda: ['Binh']), \
                mock.patch.object(s.ph, '_bang_ds', ['Binh', 'NhanvienD']), mock.patch.object(s.ph, 'bang_dong', lambda: {'ban': {'binh', 'nhanviend'}}):
            self.assertEqual(NK.duoc_keo(s.ph, 'An')[1], 'Bảng nhân sự trên Drive chưa có dòng của bàn này. Nhờ người điều hành thêm.')
            with mock.patch.object(s.ph, 'bang_dong', lambda: {'ban': {'binh', 'an'}}), mock.patch.object(s.ph, '_bang_ds', ['Binh']):
                self.assertEqual(NK.duoc_keo(s.ph, 'An')[1], 'Dòng của bàn này trong bảng nhân sự chưa đủ: cần đúng mã thư mục bàn và trạng thái ĐỦ.')
        with mock.patch.object(s.ph, 'chi_ban', lambda: ['An']), \
                mock.patch.dict(NK.snap, {'staff_base': [{'name': 'An'}, {'name': 'Admin'}, {'name': mc.doi_may.DOI_NGUOI}]}):
            self.assertEqual(NK.nkn_act('nkn_xem', {})['bo_qua'], ['Admin'])

    def test_ban_phu_dung_chung_thu_muc_ban_chinh(self):
        """Admin là máy thứ hai của NhanvienA (cung_nguoi): thẻ Tài Liệu Drive nói rõ vì sao Admin không có dòng riêng."""
        s = self.s
        tt = dict(s.ph.kiem(None, s.t), bang={'luc': int(s.t), 'ban': ['An'], 'ngoai': 0, 'loi': ''})
        with mock.patch.object(s.ph, 'cung_nguoi', lambda: {'Maylai': 'An', 'Khac': 'Binh'}):
            ct = s.ph.the(tt, s.t)['detail']
        self.assertIn('đang kéo 1 bàn (An). Bàn Maylai dùng chung thư mục của An (một người hai máy), nên không có dòng riêng.', ct)
        self.assertNotIn('Khac', ct)
