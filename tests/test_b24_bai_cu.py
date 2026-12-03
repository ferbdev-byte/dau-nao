# -*- coding: utf-8 -*-
"""B24-7 (T087, FR-041): bài giao diện cũ gỡ ở PR cuối và bài thay của chúng.

Mỗi bài cũ bị gỡ (hay đổi tên khi viết lại cho trang mới) ghi ở BAI_CU kèm các ID dòng bảng kê nó từng giữ. Bài này kiểm:
- bài cũ không còn trong tệp của nó;
- mỗi ID có dòng trong tests/mau-giao-dien/bang-ke.tsv; dòng cần bài (ô ca khác "-") có bài mới: ca đăng ký trong khung.CA, hay ô ca là
  tên một ca có thật trong tests/test_b24_*.py phủ ID đó. Dòng ô ca "-" là chức năng gỡ hẳn (căn cứ ở cột can_cu), không cần bài thay;
  mỗi bài cũ phải có ít nhất một ID có bài mới;
- bài đếm: số dòng có bài ở PR này không ít hơn ở main (DONG_CO_BAI_MAIN).
"""
import re

from khung import *  # noqa: F401,F403
import khung as K
import test_b24_bang_ke as bk

# Số dòng có bài ở main (2169f3f): dòng của tests/mau-giao-dien/bang-ke.tsv ở commit đó có ô ca là tên một ca có thật (khác "-", "(tasks)",
# "(plan)"). CI lấy kho một lớp nên số này ghi sẵn; đếm lại: git show 2169f3f:tests/mau-giao-dien/bang-ke.tsv.
DONG_CO_BAI_MAIN = 412

GD, TM, LD, LC, KP, BV = ('test_giao_dien.py', 'test_trang_moi_de_hieu.py', 'test_trang_lo_drive.py', 'test_trang_lo_claude.py',
                          'test_khay_phien.py', 'test_ban_viec.py')
KHOA = 'W-205..W-213 W-333'
MOI = 'W-342..W-351 W-152'
DRIVE = 'W-059..W-064 W-145..W-151 W-287..W-291'
GMAIL = 'W-053..W-058'
TRANG_DAU = 'W-001 W-004..W-007 W-021'

# (tệp, bài cũ, ID dòng). Dải "W-205..W-213" là mọi ID cùng loại trong khoảng có trong bảng kê.
BAI_CU = (
    (GD, 'test_ban_viec_chua_dang_nhap', KHOA),
    (GD, 'test_ban_viec_tai_khoan_van_phong', 'W-224..W-243 W-248..W-251 W-265..W-268 W-277..W-286 W-315..W-321'),
    (GD, 'test_ban_viec_ban_60_trang_moi_cho_ban_duoc_bat', 'W-022 W-072..W-078 W-103 W-116 W-131 W-139 W-181..W-183'),
    (GD, 'test_ban_viec_tai_khoan_ke_toan', 'W-252..W-264'),
    (BV, 'test_cong_api_va_chi_ban_duoc_bat_moi_thay_trang_moi', TRANG_DAU),
    (KP, 'test_ban_ke_toan_van_vao_man_so_sach', TRANG_DAU + ' W-252'),
    (KP, 'test_trang_cu_chi_khi_nguoi_dung_tu_bam', TRANG_DAU + ' W-181..W-183 W-322 W-323'),
    (KP, 'test_ma_trang_khong_co_duong_tu_dong_ve_trang_cu', TRANG_DAU + ' W-181..W-183'),
    (TM, 'test_trang_dung_duoc_tu_src', 'W-022'),
    (TM, 'test_khoi_san_sang_ve_duoc_hom_nay', 'W-049..W-052 W-064'),
    (TM, 'test_chuong_liet_ke_du_va_bam_lai_khong_lap', 'W-173'),
    (TM, 'test_chuong_qua_muoi_loi_nhac_va_ma_la', 'W-173'),
    (TM, 'test_nut_mo_thu_muc_o_chan_thanh_trai', 'W-064 W-100'),
    (TM, 'test_nut_sua_bao_cau_nhac', 'W-068 W-173'),
    (TM, 'test_o_tro_ly_mot_va_nhieu', 'W-069'),
    (TM, 'test_o_tro_ly_co_lop_rieng', 'W-069'),
    (TM, 'test_o_phu_co_title_da_thoat', 'W-068'),
    (TM, 'test_dong_phu_hai_dong', 'W-068'),
    (TM, 'test_hop_moi_nut_da_hieu_luon_thay', MOI),
    (TM, 'test_hop_moi_an_that_khi_hidden', MOI),
    (TM, 'test_nut_mo_thu_muc_sang_len_khi_re_chuot', 'W-064 W-100'),
    (TM, 'test_ten_o_tro_ly_xuong_dong', 'W-069'),
    (TM, 'test_hop_hien_dung_dong_va_da_hieu', MOI),
    (TM, 'test_khong_hop_khi_thieu_hay_sai_du_lieu', MOI),
    (TM, 'test_ban_lon_hon_ban_dang_chay_va_cat_muoi', MOI),
    (TM, 'test_co_gi_moi_o_may_nay', 'W-152'),
    (TM, 'test_file_da_xoa_khi_drive_san_sang', 'W-131..W-138'),
    (TM, 'test_file_da_xoa_chua_san_sang_giu_chu_cu', 'W-131..W-138'),
    (TM, 'test_gui_file_noi_ro_thu_muc', 'W-116 W-121 W-125'),
    (TM, 'test_may_nay_tro_ly_dung', 'W-142 W-144'),
    (TM, 'test_hoi_thoat_noi_drive_van_dong_bo', 'W-161'),
    (TM, 'test_ho_so_trong_mo_san_gan_file', 'W-079..W-097'),
    (TM, 'test_giu_trang_thai_nguoi_dung_tu_mo_gap', 'W-079..W-097'),
    (TM, 'test_chu_drive_chua_du_ngan', DRIVE),
    (TM, 'test_cau_kiem_hai_viec_thanh_gach_dau_dong', 'W-059 W-063'),
    (TM, 'test_cau_khac_giu_mot_dong', 'W-059 W-063'),
    (TM, 'test_cau_tach_van_thoat_chu', 'W-059 W-063'),
    (TM, 'test_co_ban_moi_voi_dong_cua_buoc_nay', MOI),
    (TM, 'test_the_khoa_co_trong_trang_va_dung_bien_cua_trang_moi', KHOA),
    (TM, 'test_dang_nhap_tren_trang_moi', KHOA),
    (TM, 'test_dat_ten_va_mat_khau_moi', 'W-214..W-218 W-334'),
    (TM, 'test_chua_co_tai_khoan_va_bi_khoa_khong_co_o_mat_khau', KHOA),
    (TM, 'test_ban_moi_cap_nhat_ngay_tren_trang_moi', 'W-219..W-223 W-335'),
    (TM, 'test_ban_ke_toan_ve_trang_dau_cua_no', TRANG_DAU + ' W-252'),
    (TM, 'test_het_phien_khi_dang_dung_thi_tai_lai_sach', KHOA),
    (TM, 'test_chi_them_api_da_hieu', TRANG_DAU),
    (LD, 'test_trang_khop_voi_src', 'W-022'),
    (LD, 'test_the_doc_lo_drive_va_gui_dung_mot_khoa', DRIVE),
    (LD, 'test_dong_cho_to_mau_can_lam', DRIVE),
    (LD, 'test_bon_chu_drive_o_chan_man_hinh', DRIVE + ' W-098..W-102'),
    (LD, 'test_tep_lon_chi_doi_cach_goi_ten', DRIVE),
    (LD, 'test_gmail_chu_lon_thu_gon_giu_16', GMAIL),
    (LD, 'test_the_ba_dong_dung_thu_tu_loi_qua_esc', DRIVE),
    (LD, 'test_nut_phu_va_thu_lai', DRIVE),
    (LD, 'test_lenh_la_khong_ve_khong_gui', DRIVE),
    (LD, 'test_bam_nut_gui_chi_khoa_lenh', DRIVE),
    (LD, 'test_chu_drive_theo_tt_va_null_giu_chu_cu', DRIVE),
    (LD, 'test_sang_san_sang_thu_gon_mot_dong_toi_khi_roi_man', DRIVE),
    (LD, 'test_mo_trang_luc_da_san_sang_khong_hien_the', DRIVE),
    (LD, 'test_co_ho_so_the_nam_tren_tiep_tuc_cong_viec', DRIVE + ' W-049..W-052'),
    (LD, 'test_san_sang_nam_cho_chi_toi_noi_lam', DRIVE + ' W-098..W-102'),
    (LD, 'test_theo_ten_bao_nguoi_dieu_hanh', DRIVE),
    (LD, 'test_lo_drive_sai_dang_coi_nhu_khong_co', DRIVE),
    (LD, 'test_trang_thai_dong_co_chu_cho_trinh_doc_man_hinh', DRIVE),
    (LD, 'test_dong_cho_la_can_lam', DRIVE),
    (LD, 'test_chua_san_sang_hay_null_giu_nhu_cu', DRIVE),
    (LD, 'test_the_day_du_dung_loi_va_nam_tren_the_chuan_bi', GMAIL),
    (LD, 'test_tao_gmail_gui_dung_lenh_roi_hien_huong_dan', GMAIL),
    (LD, 'test_da_co_hay_da_tao_xong_thi_thu_gon', GMAIL),
    (LD, 'test_bam_chep_khong_gui_lenh_khong_vo_trang', GMAIL),
    (LD, 'test_thieu_ho_ten_va_gmail_loi', GMAIL),
    (LD, 'test_san_sang_hay_khong_co_khoa_thi_khong_hien', GMAIL),
    (LD, 'test_ho_ten_va_gmail_duoc_thoat', GMAIL),
    (LD, 'test_chua_thay_da_ghep_ra_gach_dau_dong_roi_cau_cho_quan_tri', GMAIL),
    (LC, 'test_hai_trang_co_khoi_ve_chung', 'W-337..W-339'),
    (LC, 'test_hai_trang_co_cho_ve', 'W-337..W-339'),
    (LC, 'test_trang_xu_ly_423_va_lenh_chi_gui_ten', 'W-338 W-339'),
    (LC, 'test_trang_cu_ve_claude_ca_tren_man_khoa', 'W-338 W-339 W-205'),
    (LC, 'test_trang_moi_hoi_nhanh_khi_dang_cai_hay_chan', 'W-338'),
    (LC, 'test_man_cho_cai', 'W-338'),
    (LC, 'test_man_chan', 'W-338'),
    (LC, 'test_thanh_nhac_co_nut', 'W-339'),
    (LC, 'test_man_khoa_tien_trinh_va_nhac_khong_nut', 'W-338 W-339 W-205'),
    (LC, 'test_thoat_chu', 'W-337..W-339'),
    (LC, 'test_yen_thi_khong_ve', 'W-337..W-339'),
)


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def mo_rong(chuoi, co):
    """'W-205..W-213 W-333' → các ID có trong `co` (dải lấy mọi ID cùng loại trong khoảng)."""
    ra = []
    for phan in chuoi.split():
        a, _, b = phan.partition('..')
        if not b:
            ra.append(a)
            continue
        loai, dau, cuoi = a[:2], int(a[2:]), int(b[2:])
        if b[:2] != loai or cuoi < dau:
            raise AssertionError('dải sai: ' + phan)
        ra += sorted(i for i in co if i[:2] == loai and re.fullmatch(r'\d{3}', i[2:]) and dau <= int(i[2:]) <= cuoi)
    return ra


def co_bai():
    """{ID: True/False}: dòng có bài (ca đăng ký trong khung.CA, hay ô ca là ca có thật phủ ID), với mọi dòng của bảng kê."""
    import test_b24_khong_lui
    test_b24_khong_lui.nap_ca()
    _, _, ds = bk.doc_tsv()
    that = bk.ten_ca_co_that()
    return {d['id']: bool(K.ca_cua(d['id'])) or (d['ca'] in that and bk.ca_phu(d['ca'], d['id'])) for d in ds}, {d['id']: d for d in ds}


class B24BaiCu(unittest.TestCase):

    def test_bai_cu_da_go(self):
        con = []
        for tep, bai, _ in BAI_CU:
            p = os.path.join(GOC, 'tests', tep)
            if os.path.isfile(p):
                with open(p, encoding='utf-8') as f:
                    if re.search(r'^\s*def %s\(' % bai, f.read(), re.M):
                        con.append(tep + ': ' + bai)
        self.assertEqual(con, [], 'bài cũ còn trong tệp: bỏ khỏi BAI_CU hay gỡ bài')
        self.assertEqual(len({(t, b) for t, b, _ in BAI_CU}), len(BAI_CU), 'BAI_CU trùng dòng')

    def test_moi_bai_cu_co_bai_thay(self):
        bai, dong = co_bai()
        sai = []
        for tep, ten, ids in BAI_CU:
            ds = mo_rong(ids, dong)
            sai += ['%s %s: không có dòng %s' % (tep, ten, i) for i in ds if i not in dong]
            sai += ['%s %s: dòng %s chưa có bài thay' % (tep, ten, i) for i in ds if i in dong and dong[i]['ca'] != '-' and not bai[i]]
            if not any(bai.get(i) for i in ds):
                sai.append('%s %s: không ID nào có bài thay' % (tep, ten))
        self.assertEqual(sai, [])

    def test_so_dong_co_bai_khong_giam(self):
        bai, _ = co_bai()
        self.assertGreaterEqual(sum(bai.values()), DONG_CO_BAI_MAIN, 'số dòng có bài ở PR này ít hơn ở main')

    def test_mo_rong_dai(self):
        co = {'W-205', 'W-206', 'W-213', 'W-214', 'H-205', 'W-333'}
        self.assertEqual(mo_rong('W-205..W-213 W-333', co), ['W-205', 'W-206', 'W-213', 'W-333'])
        with self.assertRaises(AssertionError):
            mo_rong('W-213..W-205', co)
