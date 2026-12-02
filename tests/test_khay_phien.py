# -*- coding: utf-8 -*-
"""B34 Bàn Việc: bấm X không thoát, nhớ đăng nhập trên máy 30 ngày, màn đăng nhập và trang đầu luôn giao diện mới (specs 034).

Chạy được trên Linux: DPAPI thay bằng bộ bọc giả (khoa.bao_ve / khoa.mo_bao_ve), khay và cửa sổ Windows thay bằng hàm giả.
Một bài DPAPI thật chỉ chạy trên Windows. Chạy riêng: python van-phong/test_server.py test_khay_phien"""
import hashlib
import http.client
import re
import shutil
import urllib.parse

from khung import *  # noqa: F401,F403  (kho tạm, các mô-đun của Bàn Việc: khoa, giao_dien, tram)

MK = 'mat-khau-rieng-B34-2026'          # mật khẩu người dùng tự đặt trong bài, chỉ có trong kho tạm
TAM = 'TAM1-B34X-2026'


def _bam(mk, muoi, vong=100000):
    return hashlib.pbkdf2_hmac('sha256', mk.encode('utf-8'), bytes.fromhex(muoi), vong).hex()


def boc_gia(b):
    """Bộ bọc giả thay DPAPI: đổi từng byte và thêm dấu đầu, để bài thấy được tệp không chứa mã thô."""
    return b'GIA1' + bytes(x ^ 0x5A for x in b)


def mo_gia(b):
    if not b.startswith(b'GIA1'):
        raise OSError('không giải được (giả lập DPAPI)')
    return bytes(x ^ 0x5A for x in b[4:])


class CoBan(unittest.TestCase):
    """Một bàn có tài khoản máy chủ cấp và mật khẩu riêng đã đặt; thư mục dữ liệu Bàn Việc tạm; DPAPI giả."""

    def setUp(self):
        self.nha = tempfile.mkdtemp(prefix='b34-ban-', dir=TMP)
        self.goc = tempfile.mkdtemp(prefix='b34-du-lieu-', dir=TMP)
        cu = (khoa.NHO['goc'], khoa.bao_ve, khoa.mo_bao_ve, dict(khoa.SAI))
        khoa.NHO['goc'], khoa.bao_ve, khoa.mo_bao_ve = self.goc, boc_gia, mo_gia
        khoa.PHIEN.clear()
        khoa.PHIEN_CHO.clear()
        khoa.VAO.clear()
        khoa.SAI.update(so=0, toi=0.0)

        def tra():
            khoa.NHO['goc'], khoa.bao_ve, khoa.mo_bao_ve = cu[0], cu[1], cu[2]
            khoa.SAI.clear()
            khoa.SAI.update(cu[3])
            khoa.PHIEN.clear()
            khoa.PHIEN_CHO.clear()
            khoa.VAO.clear()
        self.addCleanup(tra)
        self.t0 = time.time()
        self.cap(self.t0 - 3600)

    def cap(self, luc, quyen=(), bi_khoa=False, rieng=True, cap=None):
        """Máy chủ cấp (hay cấp lại, khoá, đổi quyền) tài khoản bàn: một bản tài khoản mới mốc `luc`; rieng: người dùng đã đặt mật khẩu riêng."""
        cap = luc if cap is None else cap
        muoi = '11' * 16
        tk = {'v': 1, 'nguoi': 'An', 'kieu': khoa.KIEU, 'vong': 100000, 'muoi': muoi, 'bam': _bam(TAM, muoi), 'quyen': list(quyen),
              'khoa': bi_khoa, 'tam': True, 'cap': cap, 'luc': luc}
        viet(os.path.join(self.nha, '_hop-thu', 'tai-khoan', '%015d.json' % int(luc * 1000)), json.dumps(tk))
        if rieng:
            muoi2 = '22' * 16
            r = {'v': 1, 'kieu': khoa.KIEU, 'vong': 100000, 'muoi': muoi2, 'bam': _bam(MK, muoi2), 'ten': 'Nguyễn Văn An', 'goc': cap, 'luc': luc}
            viet(os.path.join(self.nha, '_hop-thu', 'mat-khau', '%015d.json' % int(luc * 1000)), json.dumps(r, ensure_ascii=False))
        return tk

    def vao(self, now=None):
        ma, loi = khoa.dang_nhap(self.nha, MK, now=now)
        self.assertEqual(loi, '')
        return ma

    def tep(self, ten):
        return os.path.join(self.goc, ten)

    def doc_so(self):
        with open(self.tep(khoa.SO_NHO), encoding='utf-8') as f:
            return json.load(f)

    def ghi_so(self, so):
        with open(self.tep(khoa.SO_NHO), 'w', encoding='utf-8') as f:
            json.dump(so, f)

    def co_tep(self):
        return (os.path.exists(self.tep(khoa.SO_NHO)), os.path.exists(self.tep(khoa.TEP_NHO)))

    def khoi_dong_lai(self):
        """Bàn Việc thoát hay máy khởi động lại: mất hết bộ nhớ, chỉ còn tệp."""
        khoa.PHIEN.clear()
        khoa.PHIEN_CHO.clear()
        khoa.VAO.clear()


class PhienNhoB34(CoBan):
    """Mục 3: nhớ đăng nhập trên máy. Mã do Bàn Việc cấp, sổ chỉ giữ bản băm, mã thô bọc DPAPI; hết khi đăng xuất, 30 ngày, máy chủ thu hồi."""

    def test_dang_nhap_tron_thi_nho_va_khoi_dong_lai_van_vao_thang(self):
        ma = self.vao(self.t0)
        self.assertEqual(self.co_tep(), (True, True))
        self.khoi_dong_lai()
        self.assertIsNone(khoa.phien(self.nha, ma, now=self.t0 + 60))
        self.assertEqual(khoa.nap_nho(self.nha, now=self.t0 + 86400), ma)                    # bật máy hôm sau: nhận lại đúng phiên
        self.assertEqual(khoa.phien(self.nha, ma, now=self.t0 + 86400)['nguoi'], 'An')
        self.assertIsNotNone(khoa.phien(self.nha, ma, now=self.t0 + 86400 + 13 * 3600))       # phiên nhớ không chết vì bỏ không 12 giờ
        so = self.doc_so()
        self.assertEqual(so['het'] - so['tao'], 30 * 86400)

    def test_het_30_ngay_thi_ve_man_dang_nhap(self):
        ma = self.vao(self.t0)
        self.assertIsNone(khoa.phien(self.nha, ma, now=self.t0 + khoa.HET_NHO + 1))          # đang chạy mà quá hạn: đá ra, xoá tệp
        self.assertEqual(self.co_tep(), (False, False))
        ma = self.vao(self.t0)
        self.khoi_dong_lai()
        self.assertEqual(khoa.nap_nho(self.nha, now=self.t0 + khoa.HET_NHO + 1), '')
        self.assertEqual(self.co_tep(), (False, False))
        self.assertIsNone(khoa.phien(self.nha, ma, now=self.t0 + khoa.HET_NHO + 2))

    def test_may_chu_thu_hoi_cap_lai_hay_khoa_hay_doi_quyen(self):
        for i, doi in enumerate(({}, {'bi_khoa': True}, {'quyen': ['ke-toan']})):
            luc = self.t0 + 100 * i
            khoa.PHIEN.clear()
            self.cap(luc)
            ma = self.vao(luc + 1)
            self.cap(luc + 10, cap=luc, **doi)                         # máy chủ cấp lại / khoá / đổi quyền: mốc luc đổi
            self.assertIsNone(khoa.phien(self.nha, ma, now=luc + 11), doi)
            self.assertEqual(self.co_tep(), (False, False), doi)
            self.cap(luc + 20)
            ma = self.vao(luc + 21)
            self.khoi_dong_lai()
            self.cap(luc + 30, cap=luc + 20, **doi)
            self.assertEqual(khoa.nap_nho(self.nha, now=luc + 31), '', doi)
            self.assertEqual(self.co_tep(), (False, False), doi)

    def test_tep_hong_giai_loi_bam_khong_khop_thi_xoa_va_ve_man_dang_nhap(self):
        def hong_bin():
            with open(self.tep(khoa.TEP_NHO), 'wb') as f:
                f.write(b'\x00\x01rac')

        def hong_so():
            with open(self.tep(khoa.SO_NHO), 'w') as f:
                f.write('{khong phai json')

        def doi_bam():
            self.ghi_so(dict(self.doc_so(), bam=hashlib.sha256(b'ma-khac').hexdigest()))

        def bam_khong_ascii():
            self.ghi_so(dict(self.doc_so(), bam='ă' * 64))

        def tuong_lai():                                                              # đồng hồ máy bị chỉnh lùi
            so = self.doc_so()
            self.ghi_so(dict(so, tao=so['tao'] + 86400, het=so['het'] + 86400))

        def han_dai():                                                                # sổ bị sửa cho sống lâu hơn 30 ngày
            so = self.doc_so()
            self.ghi_so(dict(so, het=so['tao'] + 400 * 86400))

        def mat_so():
            os.remove(self.tep(khoa.SO_NHO))

        def mat_bin():
            os.remove(self.tep(khoa.TEP_NHO))

        def giai_loi():
            def hong(b):
                raise OSError('DPAPI hỏng')
            khoa.mo_bao_ve = hong

        def ma_la():
            with open(self.tep(khoa.TEP_NHO), 'wb') as f:
                f.write(boc_gia('không phải mã phiên <>'.encode('utf-8')))
        for lam in (hong_bin, hong_so, doi_bam, bam_khong_ascii, tuong_lai, han_dai, mat_so, mat_bin, giai_loi, ma_la):
            khoa.mo_bao_ve = mo_gia
            self.vao(self.t0)
            self.khoi_dong_lai()
            lam()
            self.assertEqual(khoa.nap_nho(self.nha, now=self.t0 + 5), '', lam.__name__)   # không treo, không ném lỗi
            self.assertEqual(self.co_tep(), (False, False), lam.__name__)
            self.assertEqual(khoa.PHIEN, {}, lam.__name__)

    def test_dang_xuat_xoa_phien_ca_hai_phia(self):
        ma = self.vao(self.t0)
        khoa.dang_xuat(ma)
        self.assertEqual((khoa.PHIEN, self.co_tep()), ({}, (False, False)))
        self.khoi_dong_lai()
        self.assertEqual(khoa.nap_nho(self.nha, now=self.t0 + 5), '')
        self.assertIsNone(khoa.phien(self.nha, ma, now=self.t0 + 5))

    def test_dang_nhap_lai_thi_phien_nho_cu_het(self):
        ma1 = self.vao(self.t0)
        ma2 = self.vao(self.t0 + 10)
        self.assertNotEqual(ma1, ma2)
        self.assertIsNone(khoa.phien(self.nha, ma1, now=self.t0 + 20))
        self.assertEqual(self.doc_so()['bam'], hashlib.sha256(ma2.encode()).hexdigest())
        self.assertEqual(sum(1 for p in khoa.PHIEN.values() if p.get('nho')), 1)

    def test_mat_khau_tam_chua_doi_thi_chua_nho(self):
        shutil.rmtree(os.path.join(self.nha, '_hop-thu', 'mat-khau'))
        ma, loi = khoa.dang_nhap(self.nha, TAM, now=self.t0)
        self.assertTrue(ma and not loi and khoa.phai_doi(self.nha, ma, now=self.t0))
        self.assertEqual(self.co_tep(), (False, False))                                        # vào bằng mật khẩu tạm: chưa nhớ gì
        self.assertEqual(khoa.doi_mat_khau(self.nha, ma, 'Nguyễn Văn An', MK, now=self.t0 + 5), '')
        self.assertEqual(self.co_tep(), (True, True))                                          # đặt xong tên và mật khẩu mới: nhớ
        self.khoi_dong_lai()
        self.assertEqual(khoa.nap_nho(self.nha, now=self.t0 + 10), ma)

    def test_tep_phien_khong_chua_mat_khau_so_khong_chua_ma_tho(self):
        ma = self.vao(self.t0)
        with open(self.tep(khoa.TEP_NHO), 'rb') as f:
            bin_ = f.read()
        with open(self.tep(khoa.SO_NHO), 'rb') as f:
            so = f.read()
        for b in (bin_, so):
            for bi_mat in (MK, TAM, _bam(MK, '22' * 16)):
                self.assertNotIn(bi_mat.encode('utf-8'), b)
        self.assertNotIn(ma.encode(), bin_)                                                    # tệp trên máy chỉ có bản đã bọc
        self.assertNotIn(ma.encode(), so)                                                      # sổ phiên chỉ có bản băm
        self.assertEqual(set(json.loads(so)), {'v', 'bam', 'tao', 'het', 'tk'})

    def test_khong_boc_duoc_thi_khong_nho_nhung_van_vao(self):
        def hong(b):
            raise OSError('không phải Windows')
        khoa.bao_ve = hong
        ma = self.vao(self.t0)
        self.assertEqual(self.co_tep(), (False, False))
        self.assertEqual(khoa.phien(self.nha, ma, now=self.t0 + 5)['nguoi'], 'An')          # đăng nhập vẫn chạy như cũ, chỉ không nhớ
        self.assertFalse(khoa.PHIEN[ma].get('nho'))

    def test_khong_dat_thu_muc_du_lieu_thi_khong_ghi_gi(self):
        khoa.NHO['goc'] = ''
        ma = self.vao(self.t0)
        self.assertEqual(os.listdir(self.goc), [])
        self.assertEqual(khoa.nap_nho(self.nha, now=self.t0), '')
        self.assertIsNotNone(khoa.phien(self.nha, ma, now=self.t0 + 5))

    def test_tu_cap_nhat_giu_phien_nho(self):
        ma = self.vao(self.t0)
        p = os.path.join(self.goc, 'phien.tam')
        khoa.cat_phien(p, now=self.t0 + 13 * 3600)                                            # phiên nhớ bỏ không hơn 12 giờ vẫn được cất
        self.khoi_dong_lai()
        self.assertEqual(khoa.nhan_phien(p, now=self.t0 + 13 * 3600 + 5), 1)
        self.assertTrue(khoa.phien(self.nha, ma, now=self.t0 + 13 * 3600 + 10))
        self.assertTrue(khoa.PHIEN[ma].get('nho'))

    def test_vong_nen_coi_phien_nho_la_da_vao(self):
        self.vao(self.t0)
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        giao_dien.S['thu_muc'] = self.nha
        self.assertEqual(giao_dien.phien_hop_le(now=self.t0 + 20 * 3600)['nguoi'], 'An')

    @unittest.skipUnless(os.name == 'nt', 'DPAPI thật chỉ có trên Windows')
    def test_dpapi_that_boc_roi_giai_lai_dung(self):
        b = b'ma-phien-thu-B34-' + os.urandom(16).hex().encode()
        boc = khoa._dpapi(b, False)
        self.assertNotIn(b, boc)
        self.assertEqual(khoa._dpapi(boc, True), b)
        self.assertRaises(OSError, khoa._dpapi, boc[:-8] + b'\x00' * 8, True)
