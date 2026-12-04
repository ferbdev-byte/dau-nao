# -*- coding: utf-8 -*-
"""B52: bảng tên chuẩn Loai_DoiTac_Ngay. Một nguồn trên máy chủ (drive_nhac.ten_chuan, người điều hành sửa bằng lệnh ten_chuan của phòng
Kỹ Năng), phát xuống bàn kèm danh sách kỹ năng (kênh, mục 21), trạm kiểm lại rồi kể ở tram.ten_chuan, trang tách tên, gợi ý tên và tìm theo
chuẩn (man/_chung.js, chạy bằng node). Phần bấm trên trang thật nằm ở tests/test_ban_viec_moi.py."""
from khung import *  # noqa: F401,F403
from unittest import mock

import giao_dien
import luat_ky_nang as lkn
from thienkhu import drive_nhac, kho_ky_nang as kkn
import test_b46_ky_nang_host as b46
import test_b46b_tram as b46b
import test_ban_viec_moi as bvm

MAC_DINH = [{'ma': 'HD', 'ten': 'Hợp đồng', 'vi_du': 'HD_ThepTuanPhat_2026-11-05'}, {'ma': 'BG', 'ten': 'Báo giá', 'vi_du': 'BG_KhachB_2026-12-01'},
            {'ma': 'PC', 'ten': 'Phiếu cân', 'vi_du': 'PC_0457_2026-12-03'}]


class BangTenChuan(unittest.TestCase):
    def test_mac_dinh_chi_ma_da_co_va_vi_du_dung_luat(self):
        t = drive_nhac.ten_chuan()
        self.assertEqual(t['loai'], MAC_DINH)                      # chỉ ba mã đã dùng trong hệ thống, không bịa mã mới
        self.assertEqual(t['mau'], 'Loai_DoiTac_Ngay')
        self.assertTrue(t['doi_tac'] and t['ngay'])
        for x in t['loai']:
            self.assertTrue(drive_nhac.TEN.match(x['vi_du']), x)   # ví dụ qua đúng luật máy chủ dùng để nhắc tên file

    def test_doc_tu_dia_bo_dong_sai_va_trung(self):
        ds = [{'ma': 'hd', 'ten': 'x', 'vi_du': 'HD_A_2026-01-01'}, {'ma': 'BB', 'ten': 'Biên bản', 'vi_du': 'BB_A_2026-01-01'},
              {'ma': 'BB', 'ten': 'trùng', 'vi_du': 'BB_A_2026-01-01'}, {'ma': 'PT', 'ten': 'Phiếu thu', 'vi_du': 'PT_../x_2026-01-01'},
              {'ma': 'PT', 'ten': 'Phiếu thu', 'vi_du': 'HD_A_2026-01-01'}, 5, {'ma': 'XX', 'ten': 'a\nb', 'vi_du': 'XX_A_2026-01-01'}]
        self.assertEqual(drive_nhac.ten_chuan(ds)['loai'], [{'ma': 'BB', 'ten': 'Biên bản', 'vi_du': 'BB_A_2026-01-01'}])
        for hong in (None, 'x', [], [{}], {'loai': 1}):
            self.assertEqual(drive_nhac.ten_chuan(hong)['loai'], MAC_DINH)
        self.assertEqual(len(drive_nhac.ten_chuan([{'ma': 'M%02d' % i, 'ten': 'x', 'vi_du': 'M%02d_A_2026-01-01' % i} for i in range(60)])['loai']),
                         drive_nhac.TC_TOI_DA)

    def test_sua_them_bo(self):
        s = drive_nhac.ten_chuan_sua
        ds, cau = s(MAC_DINH, 'bb: Biên bản')
        self.assertEqual((ds[-1], len(ds)), ({'ma': 'BB', 'ten': 'Biên bản', 'vi_du': 'BB_KhachA_2026-11-20'}, 4))
        self.assertIn('BB', cau)
        ds, _ = s(ds, 'HD: Hợp đồng mua bán: HD_TanA_PL01_2026-11-16')
        self.assertEqual(ds[0], {'ma': 'HD', 'ten': 'Hợp đồng mua bán', 'vi_du': 'HD_TanA_PL01_2026-11-16'})     # sửa tại chỗ, giữ thứ tự
        self.assertEqual([x['ma'] for x in s(ds, 'BG:')[0]], ['HD', 'PC', 'BB'])
        for sai in ('HD Hợp đồng', ': x', 'XX:', 'h: x', 'TOODAIQUA: x', 'H D: x', 'HD: ' + 'x' * 41, 'HD: Hợp đồng: BG_A_2026-01-01',
                    'HD: Hợp đồng: HD_a b_2026-01-01', 'HD: Hợp đồng: HD_2026-01-01', 'HD: Hợp đồng: HD_A/B_2026-01-01'):
            with self.assertRaises(ValueError, msg=sai):
                s(MAC_DINH, sai)
        with self.assertRaises(ValueError):
            s(MAC_DINH[:1], 'HD:')                                  # bảng không bao giờ rỗng
        day = [{'ma': 'M%02d' % i, 'ten': 'x', 'vi_du': 'M%02d_A_2026-01-01' % i} for i in range(drive_nhac.TC_TOI_DA)]
        with self.assertRaises(ValueError):
            s(day, 'ZZ: thêm')


class PhongSuaBang(b46._NenB46):
    def test_lenh_ten_chuan_ghi_mot_nguon_va_len_the(self):
        ph = self.phong()
        self.assertIn('ten_chuan', [x[0] for x in ph.lenh({'so_cho': 0})])
        self.assertEqual(kkn.doc_ten_chuan(self.goc)['loai'], MAC_DINH)             # chưa ai sửa: bảng mặc định
        self.assertIn('error', ph.lam('ten_chuan', {}, 'bien ban'))
        self.assertFalse(os.path.exists(os.path.join(self.goc, kkn.TEN_CHUAN)))     # lệnh sai không ghi gì
        self.assertEqual(ph.lam('ten_chuan', {}, 'BB: Biên bản')['hoi_ngay'], True)
        self.assertEqual([x['ma'] for x in kkn.doc_ten_chuan(self.goc)['loai']], ['HD', 'BG', 'PC', 'BB'])
        tt = ph.kiem(ph.dau(), b46.T)
        self.assertEqual(tt['ten_chuan'][-1], {'ma': 'BB', 'ten': 'Biên bản', 'vi_du': 'BB_KhachA_2026-11-20'})
        self.assertIn('BB là Biên bản (BB_KhachA_2026-11-20)', ph.the(tt, b46.T)['detail'])
        ph.lam('ten_chuan', {}, 'BB:')
        self.assertEqual(kkn.doc_ten_chuan(self.goc)['loai'], MAC_DINH)
        viet(os.path.join(self.goc, kkn.TEN_CHUAN), '{hỏng')                         # tệp hỏng: lấy bản lưu trước đó (còn mã BB), không phát bậy
        self.assertEqual([x['ma'] for x in kkn.doc_ten_chuan(self.goc)['loai']], ['HD', 'BG', 'PC', 'BB'])

    def test_kenh_phat_bang_kem_danh_sach_ky_nang(self):
        goc = mc.ky_nang_tt.KN_GOC
        self.addCleanup(shutil.rmtree, goc, True)
        kkn.ghi_ten_chuan(goc, MAC_DINH + [{'ma': 'BB', 'ten': 'Biên bản', 'vi_du': 'BB_KhachA_2026-11-20'}])
        with mock.patch.object(mc.ky_nang_tt, 'ten_ban', return_value=['An']):
            r = mc.ky_nang_tt.kenh('An', 'ky_nang_ds', {})
            self.assertNotIn('ten_chuan', mc.ky_nang_tt.kenh('Khach', 'ky_nang_ds', {}))    # bàn lạ không nhận gì
        self.assertEqual([x['ma'] for x in r['ten_chuan']['loai']], ['HD', 'BG', 'PC', 'BB'])
        self.assertEqual(lkn.loc_ten_chuan(r['ten_chuan'])['loai'], r['ten_chuan']['loai'])  # trạm nhận nguyên bảng máy chủ phát


class KenhBang(b46b.KenhGia):
    """Kênh giả của B46 phần B, thêm bảng tên chuẩn vào câu trả lời ky_nang_ds khi self.bang có."""
    bang = None

    def __call__(self, loai, d):
        r = super().__call__(loai, d)
        return dict(r, ten_chuan=self.bang) if loai == 'ky_nang_ds' and self.bang else r


class TramNhanBang(b46b._NenLuat):
    def test_dong_bo_giu_bang_va_ke_o_trang_thai(self):
        self.assertIsNone(self.lk.ten_chuan())                                       # chưa lấy lần nào: chưa có
        self.kenh.__class__ = KenhBang
        self.kenh.bang = {'v': 1, 'loai': MAC_DINH, 'doi_tac': 'Viết liền.', 'ngay': 'Năm trước.'}
        self.assertTrue(self.lk.dong_bo())
        self.assertEqual(self.lk.ten_chuan(), {'loai': MAC_DINH, 'doi_tac': 'Viết liền.', 'ngay': 'Năm trước.'})
        self.kenh.bang = None                                                        # máy chủ bản cũ không gửi bảng: giữ bảng đang có
        self.assertTrue(self.lk.dong_bo())
        self.assertEqual(self.tao().ten_chuan()['loai'], MAC_DINH)                   # còn sau khi mở lại Bàn Việc
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        giao_dien.S.update(luat_ky_nang=self.lk)
        self.assertEqual(giao_dien._ten_chuan()['loai'], MAC_DINH)
        giao_dien.S.update(luat_ky_nang=None)
        self.assertIsNone(giao_dien._ten_chuan())

    def test_loc_bang_may_chu_gui_la_du_lieu(self):
        loc = lkn.loc_ten_chuan
        self.assertEqual(loc({'loai': [{'ma': 'HD', 'ten': 'Hợp đồng', 'vi_du': 'HD_A_2026-01-01'}, {'ma': 'BG', 'ten': 'x', 'vi_du': '..\\BG_A_2026-01-01'},
                                       {'ma': 'PC', 'ten': 'x' * 41, 'vi_du': 'PC_A_2026-01-01'}, {'ma': 'BB', 'ten': 'x', 'vi_du': 'BB_A B_2026-01-01'},
                                       {'ma': 'PT', 'ten': 'x', 'vi_du': 'PT_A'}, {'ma': 'H<', 'ten': 'x', 'vi_du': 'H<_A_2026-01-01'}, 'x', None],
                              'doi_tac': 'a' * 500})['loai'], [{'ma': 'HD', 'ten': 'Hợp đồng', 'vi_du': 'HD_A_2026-01-01'}])
        for hong in (None, 'x', [], {}, {'loai': 'x'}, {'loai': [{'ma': 1}]}):
            self.assertEqual(loc(hong), {})


class TrangTenChuan(unittest.TestCase):
    """Bộ tách tên, gợi ý tên và tìm theo chuẩn của trang (man/_chung.js), chạy bằng node."""

    def chay(self, js):
        m = bvm.doc('man', '_chung.js')
        return bvm.node(self, 'const HM={bv:{},esc:s=>String(s)};Object.assign(HM.bv,{' + m[m.index('  kd:s=>'):m.rindex('};')] + '});const B=HM.bv,dm=B.tc({ten_chuan:'
                        + json.dumps({'loai': MAC_DINH}, ensure_ascii=False) + '});' + js)

    def test_tach_cung_luat_voi_may_chu(self):
        ten = ['HD_ThepTuanPhat_2026-11-05.docx', 'HD_KhachA_PL01_2026-11-20.docx', 'HD_2026-11-20.docx', 'bao gia.xlsx', 'Scan001.pdf', ' HD_A_2026-11-20', '_A_2026-11-20',
               'HD__2026-11-20', 'HD_A_2026-1-2', 'Hợp đồng_Khách A_2026-11-20.pdf']
        kq = self.chay('console.log(JSON.stringify([%s.map(t=>B.tach(t)),B.tc({}),B.tc({ten_chuan:{loai:[{ma:"HD"}]}}),B.tachTu("ThepTuanPhat")]))' % json.dumps(ten, ensure_ascii=False))
        self.assertEqual([bool(x) for x in kq[0]], [bool(drive_nhac.TEN.match(t)) for t in ten])     # trang và máy chủ cùng hiểu thế nào là tên chuẩn
        self.assertEqual(kq[0][0], {'loai': 'HD', 'doi': 'ThepTuanPhat', 'ngay': '2026-11-05', 'duoi': '.docx'})
        self.assertEqual(kq[0][1]['doi'], 'KhachA_PL01')
        self.assertEqual(kq[1:], [None, None, 'Thep Tuan Phat'])                                    # chưa có bảng: null, trang ghi "chưa có"

    def test_goi_y_ten_khong_doan_bua(self):
        ten = ['báo giá Thép Tuấn Phát 05-11-2026.pdf', 'Hop dong KhachA.docx', 'PhieuCan thanh dat 2026.12.01.pdf', 'scan_0012.pdf', 'hd.docx',
               'BG_KhachB_2026-12-01.txt', 'bao gia <b>x.pdf']
        kq = self.chay('console.log(JSON.stringify(%s.map(t=>B.goiYTen(t,dm,"2026-12-04")).concat(B.goiYTen("bao gia a.pdf",null,"2026-12-04"))))' % json.dumps(ten, ensure_ascii=False))
        self.assertEqual(kq, ['BG_ThepTuanPhat_2026-11-05.pdf',       # loại theo tên đầy đủ, ngày trong tên, bỏ dấu, viết liền
                              'HD_KhachA_2026-12-04.docx',            # tên không có ngày: lấy ngày đưa vào
                              'PC_ThanhDat_2026-12-01.pdf',
                              '', '',                                 # không nhận ra loại, hay không còn chữ nào làm tên khách: không gợi ý
                              '',                                     # đã đúng chuẩn
                              'BG_BX_2026-12-04.pdf',                 # ký tự lạ không lọt vào tên gợi ý
                              ''])                                    # chưa có bảng
        for g in kq:
            self.assertTrue(not g or drive_nhac.TEN.match(g), g)

    def test_tim_theo_chuan_uu_tien_file_dung_chuan(self):
        ds = ['HD_ThepTuanPhat_2026-11-05.docx', 'HD_ThepHoaPhat_2026-12-01.docx', 'BG_ThepTuanPhat_2026-10-02.xlsx', 'hop dong thep tuan phat cu.docx',
              'HopDong_TuanPhat_2026-09-09.pdf', 'ghi chu.txt']
        kq = self.chay('const ds=%s.map((ten,i)=>({ma:"m"+i,ten})),T=bo=>B.tim(ds,bo,dm).map(f=>f.ten+(f.chuan?"*":""));' % json.dumps(ds)
                       + 'console.log(JSON.stringify([T({loai:"HD"}),T({doi:"tuan phat"}),T({loai:"HD",doi:"Tuấn Phát",tu:"2026-10",den:"2026-11"}),T({q:"thep",loai:"BG"}),'
                         'T({tu:"2026-12"}),T({q:"ghi chu"}),T({loai:"XX",q:"zz"})]))')
        self.assertEqual(kq[0], ['HD_ThepHoaPhat_2026-12-01.docx*', 'HD_ThepTuanPhat_2026-11-05.docx*', 'HopDong_TuanPhat_2026-09-09.pdf*',
                                 'hop dong thep tuan phat cu.docx'])                                # đúng chuẩn trước (mới nhất trước), tên tự do sau
        self.assertEqual(kq[1], ['HD_ThepTuanPhat_2026-11-05.docx*', 'BG_ThepTuanPhat_2026-10-02.xlsx*', 'HopDong_TuanPhat_2026-09-09.pdf*', 'hop dong thep tuan phat cu.docx'])
        self.assertEqual(kq[2], ['HD_ThepTuanPhat_2026-11-05.docx*'])                               # ba ô ghép lại; lọc tháng thì bỏ file không biết ngày
        self.assertEqual(kq[3], ['BG_ThepTuanPhat_2026-10-02.xlsx*'])                               # chữ gõ tự do ghép với chip loại
        self.assertEqual(kq[4], ['HD_ThepHoaPhat_2026-12-01.docx*'])
        self.assertEqual(kq[5:], [['ghi chu.txt'], []])                                             # ô gõ tự do vẫn tìm như cũ


if __name__ == '__main__':
    unittest.main()
