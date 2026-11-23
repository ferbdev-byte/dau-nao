# -*- coding: utf-8 -*-
"""Tự kiểm bộ so luật lọc rclone (tests/loc_rclone.py), không cần rclone nên không bao giờ bị bỏ qua.

Mỗi điểm 1 đến 5 của hợp đồng (specs/001-ocr-nho-sao-luu/contracts/loc-rclone.md) có ca riêng. Rồi đối chiếu với bảng phân loại của
docs/PHUC-HOI-HOST.md đúng như bài rclone thật tests/test_sao_luu_that.py đòi: dựng kho tạm bằng chính các hằng của bài đó, lấy luật đúng
như ThuKho dựng, và khẳng định cùng kết quả mà rclone thật phải cho ra. Chạy riêng: python van-phong/test_server.py test_loc_rclone"""
import types

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu.phong import thu_kho  # noqa: E402
from thienkhu.phong.thu_kho import ThuKho  # noqa: E402
import loc_rclone  # noqa: E402  (tests/loc_rclone.py)
from test_sao_luu_that import NGHIEP_VU, CHI_O_NGOAI, TAI_TAO, BI_MAT, TAM, HE_THONG  # noqa: E402  (chỉ tên hằng, không nhập lớp)


def _luat(*ds):
    return loc_rclone.luat_tu_ds(ds)


class LocRclone(unittest.TestCase):
    def kho_tam(self, ds):
        kho = os.path.join(tempfile.mkdtemp(dir=TMP), 'Kho')
        for p in ds:
            viet(os.path.join(kho, *p.split('/')), 'mẫu %s\n' % p)
        return kho

    def chep(self, luat, *ds):
        return [loc_rclone.duoc_chep(luat, p) for p in ds]

    # Điểm 1: luật đầu tiên khớp thì quyết; không luật nào khớp thì chép
    def test_1_luat_dau_tien_khop_thi_quyet(self):
        l = _luat('+ /a/giu.txt', '- /a/**')
        self.assertEqual(self.chep(l, 'a/giu.txt', 'a/bo.txt', 'a/con/bo.txt', 'b/x.txt'), [True, False, False, True])
        l = _luat('- /a/**', '+ /a/giu.txt')                         # đổi thứ tự: luật bỏ đứng trước nên quyết
        self.assertEqual(self.chep(l, 'a/giu.txt', 'b/x.txt'), [False, True])
        self.assertTrue(loc_rclone.duoc_chep([], 'x/y.txt'))           # không có luật: chép
        # bộ luật thật của ổ ngoài: luật bỏ muc-luc.db* đứng trước '+ /_DAU-NAO/Nhat-ky/**', '+ /_DAU-NAO/*' đứng trước '- /_DAU-NAO/**'
        l = loc_rclone.luat_tu_ds(thu_kho.luat(srv.BK_LOC))
        self.assertEqual(self.chep(l, '_DAU-NAO/Nhat-ky/muc-luc.db', '_DAU-NAO/Nhat-ky/muc-luc.db-ocr', '_DAU-NAO/Nhat-ky/su-kien-2026-11.jsonl',
                                   '_DAU-NAO/cau-hinh.json', '_DAU-NAO/Cho-xoa/a.txt'), [False, False, True, True, False])

    # Điểm 2: '/' đầu là neo ở gốc kho và khớp tới hết đường dẫn; không có thì khớp một đuôi tại ranh giới '/'
    def test_2_neo_o_goc_va_khop_duoi(self):
        l = _luat('- /a/b.txt')
        self.assertEqual(self.chep(l, 'a/b.txt', 'c/a/b.txt', 'a/b.txt.bak', 'xa/b.txt'), [False, True, True, True])
        l = _luat('- b.txt')
        self.assertEqual(self.chep(l, 'b.txt', 'c/b.txt', 'c/d/b.txt', 'cb.txt', 'c/xb.txt', 'b.txt/c'), [False, False, False, True, True, True])
        l = _luat('- a/b.txt')                                         # không neo, có '/': đuôi bắt đầu ngay sau một '/'
        self.assertEqual(self.chep(l, 'a/b.txt', 'x/a/b.txt', 'xa/b.txt'), [False, False, True])
        l = _luat('- /a')                                              # neo: khớp cả đường dẫn, không phải tiền tố
        self.assertEqual(self.chep(l, 'a', 'a/b.txt', 'ab'), [False, True, True])

    # Điểm 3: ** qua '/'; * và ? không qua '/'; [...]; {a,b}; \x là đúng ký tự x
    def test_3_ky_tu_dai_dien(self):
        self.assertEqual(self.chep(_luat('- /a/**'), 'a/b', 'a/b/c/d.txt', 'ab/c'), [False, False, True])
        self.assertEqual(self.chep(_luat('- /a/*'), 'a/b', 'a/b/c'), [False, True])
        self.assertEqual(self.chep(_luat('- *.partial'), 'x.partial', 'n/a/x.partial', 'n/a.partial/x'), [False, False, True])
        self.assertEqual(self.chep(_luat('- /a?c'), 'abc', 'a/c', 'abbc', 'ac'), [False, True, True, True])
        self.assertEqual(self.chep(_luat('- /x[0-9].txt'), 'x5.txt', 'xa.txt', 'x55.txt'), [False, True, True])
        self.assertEqual(self.chep(_luat('- /x[a\\-c].txt'), 'x-.txt', 'xb.txt', 'xa.txt'), [False, True, False])   # '\-' trong lớp: đúng dấu '-'
        self.assertEqual(self.chep(_luat('- /{Chung,Luu-tru}/**'), 'Chung/x', 'Luu-tru/y/z', 'Nhan-vien/z', 'ChungLuu-tru/x'),
                         [False, False, True, True])
        self.assertEqual(self.chep(_luat('- /a\\*b', '- /c\\?d'), 'a*b', 'aXb', 'c?d', 'cXd'), [False, True, False, True])

    def test_3_mau_rclone_hieu_khac_thi_nem_loi(self):
        """Review vòng 1 (N4): rclone 1.76.0 coi '[!...]', '[^...]' là lớp phủ định không khớp '/', và chép '\\' trước chữ cái hay chữ số thẳng vào
        biểu thức chính quy ('\\d' là một chữ số). Bộ so chưa làm đúng như vậy nên ném lỗi, không âm thầm kết luận khác rclone."""
        for mau in ('- /x[!0-9].txt', '- /x[^0-9].txt', '- x[!a]'):
            with self.assertRaisesRegex(ValueError, loc_rclone.LOI_PHU_DINH):
                loc_rclone.luat_tu_ds([mau])
        for mau in ('- /a\\d', '- /a\\5', '- *\\w*', '- /x[\\d].txt'):
            with self.assertRaisesRegex(ValueError, 'không hỗ trợ "\\\\" trước chữ cái hay chữ số'):
                loc_rclone.luat_tu_ds([mau])
        with self.assertRaisesRegex(ValueError, loc_rclone.LOI_PHU_DINH):
            loc_rclone.duoc_chep([('-', '/x[^0-9].txt')], 'x/.txt')
        self.assertEqual(self.chep(_luat('- /x[0-9!^].txt'), 'x!.txt', 'x^.txt', 'x5.txt', 'xa.txt'), [False, False, False, True])  # ! ^ không đứng đầu: ký tự thường
        # bộ luật thật của dự án không có mẫu nào như vậy: dịch được hết, kể cả luật bí mật dựng bằng thoat() trên tên có ký tự đặc biệt
        ds = thu_kho.luat(srv.BK_LOC_CLOUD) + thu_kho.luat(srv.BK_LOC) + ['- /' + thu_kho.thoat('Chung/[!x] {^y} a\\b*?.txt')]
        self.assertEqual(len(loc_rclone.luat_tu_ds(ds)), len(ds))

    def test_3_thoat_ten_co_ky_tu_dac_biet(self):
        """thu_kho.thoat() trên tên có [ ] { } * ?: luật '- /<thoát>' bỏ đúng tệp đó; mẫu không thoát thì hiểu thành glob, khớp tệp khác."""
        for that, khac in (('Nhan-vien/An/Hop dong [02] {b}.docx', 'Nhan-vien/An/Hop dong 0 b.docx'), ('Chung/a*b.txt', 'Chung/aXYb.txt'),
                           ('Chung/x?y {1,2}.txt', 'Chung/xQy 1.txt')):
            l = _luat('- /' + thu_kho.thoat(that))
            self.assertEqual(self.chep(l, that, khac), [False, True], that)
            self.assertFalse(loc_rclone.duoc_chep(_luat('- /' + that), khac), that)           # chưa thoát: glob, khớp nhầm tệp khác
        l = _luat('- /' + thu_kho.thoat('Chung/[cu] {x}') + '/**')     # thư mục tên giống bí mật, dựng như ThuKho._luat_bi_mat
        self.assertEqual(self.chep(l, 'Chung/[cu] {x}/a/b.txt', 'Chung/c {x}/a.txt', 'Chung/[cu] {x}.txt'), [False, True, True])
        # trên đĩa: tên có [ ] { } (Windows không cho * ? trong tên tệp)
        that, khac = 'Nhan-vien/An/Hop dong [02] {b}.docx', 'Nhan-vien/An/Hop dong 0 b.docx'
        kho = self.kho_tam((that, khac))
        self.assertEqual(loc_rclone.tep_duoc_chep(kho, _luat('- /' + thu_kho.thoat(that))), {khac})
        self.assertEqual(loc_rclone.tep_duoc_chep(kho, _luat('- /' + that)), {that})

    # Điểm 4: không phân biệt hoa thường, kể cả chữ có dấu
    def test_4_khong_phan_biet_hoa_thuong_co_dau(self):
        self.assertEqual(self.chep(_luat('- /Nhan-Vien/AN/ĐƠN Giá.txt'), 'nhan-vien/an/đơn giá.txt', 'NHAN-VIEN/An/ĐƠN GIÁ.TXT', 'nhan-vien/an/don gia.txt'),
                         [False, False, True])
        l = _luat('- *mật khẩu*')
        self.assertEqual(self.chep(l, 'Nhan-vien/An/MẬT KHẨU ngân hàng.txt', 'Nhan-vien/An/mẬt KhẨu.txt'), [False, False])
        self.assertTrue(loc_rclone.duoc_chep(l, 'Nhan-vien/An/Mật Khẩu/gmail.txt'))   # '*' không qua '/': glob chỉ xét tên tệp cuối
        # bộ luật thật: SENS_GLOBS chỉ kê vài dạng hoa thường; dạng khác vẫn bị bỏ nhờ --ignore-case
        l = loc_rclone.luat_tu_ds(thu_kho.luat(srv.BK_LOC))
        self.assertFalse(loc_rclone.duoc_chep(l, 'Nhan-vien/An/ghi chú mẬt KhẨu.txt'))
        self.assertFalse(loc_rclone.duoc_chep(l, 'Nhan-vien/An/CoOkIeS.json'))

    # Điểm 5: luật thư mục (mẫu kết thúc bằng '/') thì ném lỗi, không âm thầm kết luận sai
    def test_5_luat_thu_muc_nem_loi(self):
        with self.assertRaisesRegex(ValueError, 'không hỗ trợ luật thư mục'):
            loc_rclone.luat_tu_ds(['- /a/'])
        with self.assertRaisesRegex(ValueError, 'không hỗ trợ luật thư mục'):
            loc_rclone.luat_tu_ds(['+ a/b/'])
        with self.assertRaisesRegex(ValueError, 'không hỗ trợ luật thư mục'):
            loc_rclone.duoc_chep([('-', 'b/')], 'b/x.txt')
        p = os.path.join(tempfile.mkdtemp(dir=TMP), 'loc.txt')
        viet(p, '- /x/**\n+ /y/\n')
        with self.assertRaisesRegex(ValueError, 'không hỗ trợ luật thư mục'):
            loc_rclone.doc_tep_loc(p)
        kho = self.kho_tam(('a/x.txt',))
        with self.assertRaisesRegex(ValueError, 'không hỗ trợ luật thư mục'):
            loc_rclone.tep_duoc_chep(kho, [('-', '/b/**'), ('-', '/a/')])

    def test_doc_tep_loc_cua_viet_loc(self):
        """Đọc đúng tệp --filter-from mà ThuKho._viet_loc ghi; dòng rỗng bỏ qua; dòng sai dạng thì ném lỗi."""
        goc = tempfile.mkdtemp(dir=TMP)
        ds = ['- /Nhan-vien/An/' + thu_kho.thoat('Mật khẩu [1].txt')] + thu_kho.luat(srv.BK_LOC_CLOUD) + thu_kho.luat(srv.BK_LOC)
        p = ThuKho._viet_loc(types.SimpleNamespace(nhat_ky=os.path.join(goc, 'rclone', 'backup.log')), 'cloud', ds)
        self.assertEqual(loc_rclone.doc_tep_loc(p), [(x[0], x[2:]) for x in ds])
        self.assertEqual(loc_rclone.doc_tep_loc(p), loc_rclone.luat_tu_ds(ds))
        p2 = os.path.join(goc, 'co-dong-rong.loc')
        with open(p2, 'w', encoding='utf-8', newline='') as f:
            f.write('\r\n+ /a/giu.txt\r\n\r\n   \r\n- /a/**\r\n')
        self.assertEqual(loc_rclone.doc_tep_loc(p2), [('+', '/a/giu.txt'), ('-', '/a/**')])
        for sai in ('/a/**', '-/a/**', '* /a'):
            with self.assertRaises(ValueError):
                loc_rclone.luat_tu_ds([sai])
        with self.assertRaises(ValueError):
            loc_rclone.duoc_chep([], 'Nhan-vien\\An\\x.txt')         # đường dẫn phải viết bằng '/'

    def test_khong_theo_loi_tat(self):
        """tep_duoc_chep không đi vào lối tắt (junction trên Windows, liên kết tượng trưng nơi khác) trỏ ra ngoài kho."""
        kho = self.kho_tam(('Chung/a.txt',))
        ngoai = os.path.join(os.path.dirname(kho), 'Ngoai')
        viet(os.path.join(ngoai, 'b.txt'), 'ngoài kho\n')
        loi = os.path.join(kho, 'Chung', 'loi-tat')
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(ngoai, loi)
        else:
            os.symlink(ngoai, loi)
        self.addCleanup(lambda: os.path.lexists(loi) and (os.rmdir(loi) if os.name == 'nt' else os.remove(loi)))
        self.assertTrue(os.path.exists(os.path.join(loi, 'b.txt')))
        self.assertEqual(loc_rclone.tep_duoc_chep(kho, []), {'Chung/a.txt'})

    def test_doi_chieu_bang_phan_loai(self):
        """Kho tạm dựng bằng các hằng của tests/test_sao_luu_that.py; luật đúng như ThuKho dựng (luật bí mật quét kho, rồi loc hay loc_cloud),
        ghi bằng ThuKho._viet_loc, đọc lại bằng doc_tep_loc. Kết quả phải đúng phân loại mà bài rclone thật đòi."""
        tat_ca = NGHIEP_VU + CHI_O_NGOAI + TAI_TAO + BI_MAT + TAM + HE_THONG
        kho = self.kho_tam(tat_ca)
        self.assertEqual(loc_rclone.tep_duoc_chep(kho, []), set(tat_ca))    # kho tạm có đúng các tệp mẫu
        # luật như ThuKho dựng: máy chủ thử dùng đúng bộ luật này
        loc, loc_cloud = thu_kho.luat(srv.BK_LOC), thu_kho.luat(srv.BK_LOC_CLOUD) + thu_kho.luat(srv.BK_LOC)
        self.assertEqual((mc.sao_luu.THU_KHO.loc, mc.sao_luu.THU_KHO.loc_cloud), (loc, loc_cloud))
        bi_mat = ['- /' + thu_kho.thoat(p) + ('/**' if la_tm else '') for p, la_tm in thu_kho.quet_bi_mat(kho, srv.sensitive, srv.SENS_HE_THONG)]
        self.assertTrue(bi_mat)
        tk = types.SimpleNamespace(nhat_ky=os.path.join(os.path.dirname(kho), 'rclone', 'backup.log'))
        ra = {}
        for key, ds in (('ngoai', bi_mat + loc), ('cloud', bi_mat + loc_cloud)):
            ra[key] = loc_rclone.tep_duoc_chep(kho, loc_rclone.doc_tep_loc(ThuKho._viet_loc(tk, key, ds)))
        ngoai, cloud = ra['ngoai'], ra['cloud']
        for p in NGHIEP_VU + HE_THONG:
            self.assertIn(p, ngoai, 'ổ ngoài phải chép: ' + p)
            self.assertIn(p, cloud, 'cloud phải chép: ' + p)
        for p in CHI_O_NGOAI:
            self.assertIn(p, ngoai, 'ổ ngoài phải chép: ' + p)
            self.assertNotIn(p, cloud, 'cloud không được chép: ' + p)
        for p in TAI_TAO + BI_MAT + TAM:
            self.assertNotIn(p, ngoai, 'ổ ngoài không được chép: ' + p)
            self.assertNotIn(p, cloud, 'cloud không được chép: ' + p)
        self.assertEqual(ngoai, set(NGHIEP_VU + HE_THONG + CHI_O_NGOAI))
        self.assertEqual(cloud, set(NGHIEP_VU + HE_THONG))
