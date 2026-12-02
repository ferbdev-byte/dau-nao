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


class CoBanB34(unittest.TestCase):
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


class PhienNhoB34(CoBanB34):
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

    def test_sau_tu_cap_nhat_dang_xuat_hay_dang_nhap_lai_thu_hoi_ma_cu(self):
        """Review B34: bản mới chạy lên nhận phiên nhớ hai đường (nap_nho, rồi nhan_phien giữ bản băm trong PHIEN_CHO, như khoi_dong).
        Đăng xuất hay đăng nhập lại phải thu hồi cả bản băm đang chờ: mã cũ không sống lại, không có mã vào."""
        tam = os.path.join(self.goc, 'phien.tam')
        for cach in ('dang-xuat', 'dang-nhap-lai'):
            self.khoi_dong_lai()
            ma = self.vao(self.t0)
            khoa.cat_phien(tam, now=self.t0 + 5)
            self.khoi_dong_lai()
            self.assertEqual(khoa.nap_nho(self.nha, now=self.t0 + 10), ma, cach)
            self.assertEqual(khoa.nhan_phien(tam, now=self.t0 + 10), 1, cach)
            if cach == 'dang-xuat':
                khoa.dang_xuat(ma)
            else:
                ma2 = self.vao(self.t0 + 20)
                self.assertNotEqual(ma2, ma)
            for luc in (self.t0 + 30, self.t0 + 86400):
                self.assertIsNone(khoa.phien(self.nha, ma, now=luc), cach)                         # mã cũ bị từ chối
            self.assertEqual(khoa.PHIEN_CHO, {}, cach)
            if cach == 'dang-xuat':
                self.assertEqual((khoa.ma_vao(now=self.t0 + 40), self.co_tep()), ('', (False, False)))
            else:
                self.assertIsNotNone(khoa.phien(self.nha, ma2, now=self.t0 + 40))                  # phiên mới vẫn dùng được
                self.assertEqual(khoa.nap_nho(self.nha, now=self.t0 + 50), ma2)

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


class MayChuB34(CoBanB34):
    """Máy chủ giao diện Bàn Việc thật (giao_dien.Sv) trên cổng tạm, cửa sổ và trình duyệt giả: không bao giờ mở cửa sổ thật trên máy chạy bài."""

    def setUp(self):
        super().setUp()
        cu = (dict(giao_dien.S), giao_dien.tim_cua_so, giao_dien.dua_len, giao_dien._mo_url, giao_dien.CHO_CUA_SO)
        giao_dien._MO['luc'] = 0.0                                                           # B37: bài trước vừa "mở cửa sổ" không tính sang bài này
        self.mo, self.len = [], []
        giao_dien.tim_cua_so = lambda: None
        giao_dien.dua_len = lambda h: self.len.append(h) or True
        giao_dien._mo_url = lambda u: self.mo.append(u) or True
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.cong = sv.server_address[1]
        giao_dien.S.update(thu_muc=self.nha, chung='', tac_nhan=[], luong=[], ten='An', ban_moi=False, cong=self.cong, sv=True)

        def tra():
            sv.shutdown()
            sv.server_close()
            giao_dien.S.clear()
            giao_dien.S.update(cu[0])
            giao_dien.tim_cua_so, giao_dien.dua_len, giao_dien._mo_url, giao_dien.CHO_CUA_SO = cu[1], cu[2], cu[3], cu[4]
            giao_dien._MO['luc'] = 0.0
        self.addCleanup(tra)

    def cho_mo(self, n=1, giay=5):
        """B37: /api/mo-cua-so trả lời ngay rồi mở ở luồng riêng: chờ đủ n lần mở (hay hết giờ)."""
        het = time.time() + giay
        while len(self.mo) < n and time.time() < het:
            time.sleep(0.02)

    def goi(self, phuong, duong, than=None, dau=None):
        """(mã, header, thân) của một yêu cầu, không tự đi theo chuyển hướng."""
        c = http.client.HTTPConnection('127.0.0.1', self.cong, timeout=10)
        h = dict(dau or {})
        if than is not None:
            h.setdefault('X-Tram', '1')
            h['Content-Type'] = 'application/json'
        c.request(phuong, duong, body=None if than is None else json.dumps(than).encode('utf-8'), headers=h)
        r = c.getresponse()
        b = r.read()
        c.close()
        return r.status, r.headers, b

    def trang_thai(self, cookie=''):
        return json.loads(self.goi('GET', '/api/state', dau={'Cookie': cookie} if cookie else None)[2].decode('utf-8'))['tram']


class MoLaiB34(MayChuB34):
    """Mục 2: mở lại khi Bàn Việc đang chạy thì không hỏi mật khẩu. Phiên nhớ chỉ trao cho cửa sổ do chính Bàn Việc mở, qua mã vào dùng một lần."""

    def test_cua_so_do_ban_viec_mo_vao_thang_khong_hoi_mat_khau(self):
        ma = self.vao()
        self.assertTrue(giao_dien.mo_cua_so(self.cong))                                       # bấm biểu tượng khay sau khi đã bấm X
        self.assertEqual(len(self.mo), 1)
        u = urllib.parse.urlsplit(self.mo[0])
        self.assertEqual((u.hostname, u.port, u.path), ('127.0.0.1', self.cong, '/'))
        vao = urllib.parse.parse_qs(u.query)['vao'][0]
        self.assertNotEqual(vao, ma)                                                         # địa chỉ không mang mã phiên
        ma_tra, h, _b = self.goi('GET', '/?vao=' + urllib.parse.quote(vao))
        self.assertEqual((ma_tra, h['Location']), (303, '/'))
        ck = h['Set-Cookie']
        self.assertEqual(ck, 'banviec=%s; Path=/; HttpOnly; SameSite=Strict' % ma)
        t = self.trang_thai('banviec=' + ma)
        self.assertFalse(t['khoa']['can'])                                                   # vào thẳng
        ma_tra, h, _b = self.goi('GET', '/?vao=' + urllib.parse.quote(vao))                  # mã vào chỉ dùng một lần
        self.assertEqual(ma_tra, 200)
        self.assertIsNone(h['Set-Cookie'])

    def test_ma_vao_sai_het_han_hay_khong_co_phien_nho_thi_phai_dang_nhap(self):
        self.vao()
        cu = khoa.ma_vao(now=time.time() - 61)                                               # sinh từ 61 giây trước: hết hạn
        for vao in (cu, 'ma-vao-bia-ra-khong-co-that', 'ă' * 30, ''):
            ma_tra, h, _b = self.goi('GET', '/?vao=' + urllib.parse.quote(vao))
            self.assertEqual((ma_tra, h['Set-Cookie']), (200, None), vao)
        self.assertTrue(self.trang_thai()['khoa']['can'])                                    # không cookie: màn đăng nhập
        khoa.dang_xuat(next(iter(khoa.PHIEN)))
        self.assertEqual(khoa.ma_vao(), '')
        giao_dien.mo_cua_so(self.cong)
        self.assertEqual(self.mo[-1], 'http://127.0.0.1:%d/' % self.cong)                    # đã đăng xuất: cửa sổ mở ra màn đăng nhập

    def test_cua_so_dang_mo_thi_chi_dua_len(self):
        self.vao()
        giao_dien.tim_cua_so = lambda: 4242
        self.assertTrue(giao_dien.mo_cua_so(self.cong))
        self.assertEqual((self.len, self.mo), ([4242], []))                                 # không mở cửa sổ thứ hai, không hỏi mật khẩu

    def test_tien_trinh_thu_hai_nho_tien_trinh_dang_chay_mo_cua_so(self):
        """Bấm đúp BanViec.exe lần nữa (B28): tiến trình mới không giữ phiên nhớ, nó nhờ tiến trình đang chạy tự mở cửa sổ của mình."""
        self.vao()
        giao_dien.S['sv'] = False                                                            # giả làm tiến trình thứ hai (cùng mô-đun trong bài)
        self.assertTrue(giao_dien.mo_cua_so(self.cong))
        self.cho_mo()
        self.assertEqual(len(self.mo), 1)
        self.assertIn('?vao=', self.mo[0])                                                   # cửa sổ do tiến trình đang chạy mở, kèm mã vào
        self.assertEqual(self.goi('POST', '/api/mo-cua-so', {}, {'X-Tram': ''})[0], 403)     # thiếu đầu X-Tram (trang web lạ): từ chối

    def test_tien_trinh_thu_hai_khong_goi_duoc_thi_mo_dia_chi_thuong(self):
        giao_dien.S['sv'] = False
        giao_dien.mo_cua_so(1)                                                                # cổng không ai nghe
        self.assertEqual(self.mo, ['http://127.0.0.1:1/'])

    def test_ma_phien_khong_ra_ngoai(self):
        ma = self.vao()
        giao_dien.mo_cua_so(self.cong)
        vao = urllib.parse.parse_qs(urllib.parse.urlsplit(self.mo[0]).query)['vao'][0]
        _m, _h, b = self.goi('GET', '/?vao=' + vao)
        self.assertNotIn(ma.encode(), b)
        for duong in ('/api/state', '/api/ping', '/'):
            self.assertNotIn(ma.encode(), self.goi('GET', duong, dau={'Cookie': 'banviec=' + ma})[2], duong)
        self.assertNotIn(ma, json.dumps(list(giao_dien.NHAT), ensure_ascii=False))
        self.assertNotIn(ma, json.dumps(self.goi('POST', '/api/mo-cua-so', {})[2].decode('utf-8')))


class MotCuaSoB37(MayChuB34):
    """B37: bấm Bàn Việc 2-3 lần liền khi cửa sổ chưa kịp hiện (máy chậm, Edge mất vài giây) chỉ ra một cửa sổ."""

    def test_bam_ba_lan_lien_chi_mo_mot_cua_so(self):
        self.vao()
        giao_dien.CHO_CUA_SO = 1.0
        giao_dien.tim_cua_so = lambda: 4242 if self.mo and time.time() - giao_dien._MO['luc'] > 0.3 else None   # cửa sổ hiện sau 0,3 giây
        ls = [threading.Thread(target=giao_dien.mo_cua_so, args=(self.cong,)) for _ in range(3)]
        for x in ls:
            x.start()
        for x in ls:
            x.join(10)
        self.assertEqual(len(self.mo), 1)

    def test_bam_lai_khi_cua_so_dang_len_thi_dua_cua_so_do_len(self):
        self.vao()
        self.assertTrue(giao_dien.mo_cua_so(self.cong))
        giao_dien.tim_cua_so = lambda: 4242                                                   # cửa sổ vừa mở đã hiện
        self.assertTrue(giao_dien.mo_cua_so(self.cong))
        self.assertEqual((len(self.mo), self.len), (1, [4242]))

    def test_qua_thoi_gian_cho_ma_khong_co_cua_so_thi_mo_lai(self):
        self.vao()
        giao_dien.CHO_CUA_SO = 0.3
        giao_dien.mo_cua_so(self.cong)
        time.sleep(0.4)                                                                      # Edge không lên (hỏng, bị tắt): lần bấm sau mở lại
        giao_dien.mo_cua_so(self.cong)
        self.assertEqual(len(self.mo), 2)

    def test_tien_trinh_khac_bam_ba_lan_qua_may_chu_chi_mo_mot(self):
        self.vao()
        giao_dien.CHO_CUA_SO = 1.0
        giao_dien.tim_cua_so = lambda: 4242 if self.mo and time.time() - giao_dien._MO['luc'] > 0.3 else None   # cửa sổ hiện sau 0,3 giây
        giao_dien.S['sv'] = False                                                            # ba lần bấm đúp BanViec.exe: ba tiến trình nhờ qua /api/mo-cua-so
        for _ in range(3):
            self.assertTrue(giao_dien.mo_cua_so(self.cong))
        time.sleep(1.5)
        self.assertEqual(len(self.mo), 1)
        self.assertIn('?vao=', self.mo[0])

    def test_nhan_cua_so_dang_tai(self):
        f = giao_dien.la_cua_so_ban_viec
        self.assertTrue(f('Chrome_WidgetWin_1', 'Bàn Việc · An'))
        self.assertTrue(f('Chrome_WidgetWin_1', '127.0.0.1:8766/?vao=abc'))                  # cửa sổ vừa mở, trang chưa đặt tiêu đề
        self.assertTrue(f('Chrome_WidgetWin_1', 'http://127.0.0.1:8766/'))
        self.assertFalse(f('Chrome_WidgetWin_1', 'Bàn Việc · An - Microsoft Edge'))          # thẻ trong trình duyệt thường
        self.assertFalse(f('Chrome_WidgetWin_1', 'Google - Google Chrome'))
        self.assertFalse(f('Notepad', 'Bàn Việc.txt'))


class KhayB34(unittest.TestCase):
    """Mục 1: bấm X thì cửa sổ đóng nhưng Bàn Việc ở lại khay; lần đầu trên máy khay nhắc "Bàn Việc vẫn chạy ở đây", cờ nằm trong thư mục dữ liệu."""

    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b34-khay-', dir=TMP)
        cu = (dict(giao_dien.S), os._exit)
        self.thoat = []
        os._exit = lambda n=0: self.thoat.append(n)                    # bấm X không bao giờ được làm Bàn Việc thoát
        self.dat_lai()
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu[0]), setattr(os, '_exit', cu[1])))
        self.bao = []

    def dat_lai(self):
        """Bàn Việc chạy lên (lần đầu hay sau khởi động lại): bộ nhớ trống, cờ vẫn nằm trên đĩa."""
        for k in ('co_cua_so', 'vang', 'da_bao_khay'):
            giao_dien.S.pop(k, None)
        giao_dien.S['co_khay'] = os.path.join(self.goc, 'da-bao-khay')

    def chay(self, *luot):
        return [giao_dien.canh_cua_so(co, lambda: self.bao.append(1)) for co in luot]

    def test_dong_cua_so_lan_dau_nhac_mot_lan_va_khong_thoat(self):
        self.assertEqual(self.chay(True, True, False, False, False), [False, False, False, True, False])   # hai lượt vắng liền mới tính là đã đóng
        self.assertEqual((self.bao, self.thoat), ([1], []))
        self.assertTrue(os.path.exists(os.path.join(self.goc, 'da-bao-khay')))
        self.chay(True, False, False, True, False, False)                   # mở lại, đóng lại nhiều lần: không nhắc nữa
        self.assertEqual(self.bao, [1])
        self.dat_lai()                                                     # khởi động lại máy: cờ còn, không nhắc
        self.chay(True, False, False)
        self.assertEqual((self.bao, self.thoat), ([1], []))

    def test_tai_lai_trang_hay_thu_nho_khong_tinh_la_dong(self):
        self.chay(True, False, True, True, False, True)                    # một lượt vắng (trang đang tải lại, tiêu đề tạm đổi)
        self.assertEqual(self.bao, [])

    def test_chay_nen_luc_bat_may_chua_tung_co_cua_so_thi_khong_nhac(self):
        self.chay(False, False, False, False)
        self.assertEqual(self.bao, [])

    def test_khong_ghi_duoc_co_van_chi_nhac_mot_lan_trong_tien_trinh(self):
        giao_dien.S['co_khay'] = os.path.join(self.goc, 'khong-co-thu-muc', 'da-bao-khay')
        self.chay(True, False, False, True, False, False)
        self.assertEqual(self.bao, [1])

    def test_khay_bao_khong_loi_khi_chua_gan(self):
        import khay
        self.assertIsNone(khay.bao('Bàn Việc vẫn chạy ở đây', 'thử'))    # máy không phải Windows hay khay chưa gắn: thôi, không lỗi
        tieu_de, loi = giao_dien.BAO_KHAY
        self.assertEqual(tieu_de, 'Bàn Việc vẫn chạy ở đây')
        self.assertLessEqual(len(tieu_de), 63)
        self.assertLessEqual(len(loi), 255)
        self.assertIn('Thoát Bàn Việc', loi)


class TrangDauB34(MayChuB34):
    """Mục 5-7: trang đầu luôn là ban-viec.html, sau cài mới, sau cập nhật từ bản cũ, sau đăng nhập lại, sau khởi động lại; bỏ qua cờ giao_dien của
    máy chủ. Trang cũ chỉ mở khi người dùng tự bấm (/cu). Ngoại lệ đã chốt: bàn kế toán giữ trang cũ vì sổ sách chỉ có ở đó."""
    MOI, CU = b'id="m-ho"', b'id="xin-kq"'

    def trang(self, duong='/', cookie=''):
        ma, _h, b = self.goi('GET', duong, dau={'Cookie': cookie} if cookie else None)
        self.assertEqual(ma, 200, duong)
        return 'moi' if self.MOI in b else 'cu' if self.CU in b else '?'

    def ban_nay(self, **them):
        viet(os.path.join(self.nha, '_hop-thu', 'ban-nay.json'), json.dumps(dict({'ten': 'An'}, **them)))

    def test_sau_cai_moi_trang_dau_la_trang_moi(self):
        shutil.rmtree(os.path.join(self.nha, '_hop-thu'))                  # vừa cài: chưa tài khoản, chưa ban-nay.json
        self.assertEqual(self.trang(), 'moi')
        t = self.trang_thai()
        self.assertEqual((t['trang'], t['khoa']['can'], t['khoa']['co_tk']), ('moi', True, False))
        self.cap(self.t0)                                                   # máy chủ cấp tài khoản, chưa đăng nhập
        self.assertEqual((self.trang(), self.trang('/index.html'), self.trang_thai()['trang']), ('moi', 'moi', 'moi'))

    def test_sau_cap_nhat_tu_ban_cu_van_trang_moi(self):
        """Bàn từ bản cũ: ban-nay.json không có cờ giao_dien hay cờ khác 'moi' (trước B34 rơi về trang cũ); tự thay bản mới giữ phiên."""
        ma = self.vao()
        for co in ({}, {'giao_dien': ''}, {'giao_dien': 'cu'}, {'giao_dien': 'moi'}):
            self.ban_nay(**co)
            for duong in ('/', '/index.html', '/moi'):
                self.assertEqual(self.trang(duong, 'banviec=' + ma), 'moi', (co, duong))
            self.assertEqual(self.trang_thai('banviec=' + ma)['trang'], 'moi', co)
        tep = os.path.join(self.goc, 'phien.tam')
        khoa.cat_phien(tep)
        self.khoi_dong_lai()
        khoa.nhan_phien(tep)
        self.assertEqual(self.trang('/', 'banviec=' + ma), 'moi')

    def test_sau_dang_nhap_lai_va_khoi_dong_lai_van_trang_moi(self):
        khoa.dang_xuat(self.vao())
        self.assertEqual(self.trang(), 'moi')                              # đăng xuất: màn đăng nhập của trang mới
        ma = self.vao()
        self.assertEqual(self.trang('/', 'banviec=' + ma), 'moi')
        self.khoi_dong_lai()                                                # khởi động lại máy: nhận phiên nhớ, cửa sổ mở kèm mã vào
        self.assertEqual(khoa.nap_nho(self.nha), ma)
        giao_dien.mo_cua_so(self.cong)
        u = urllib.parse.urlsplit(self.mo[-1])
        _m, h, _b = self.goi('GET', u.path + '?' + u.query)
        self.assertEqual(self.trang(h['Location'], h['Set-Cookie'].split(';')[0]), 'moi')

    def test_ban_ke_toan_van_vao_man_so_sach(self):
        self.cap(self.t0, quyen=['ke-toan'])
        self.assertEqual((self.trang(), self.trang_thai()['trang']), ('cu', 'cu'))     # chưa vào: màn khoá trang cũ, vào xong là sổ sách
        ma = self.vao()
        for duong in ('/', '/index.html', '/moi', '/cu'):
            self.assertEqual(self.trang(duong, 'banviec=' + ma), 'cu', duong)
        self.assertEqual(self.trang_thai('banviec=' + ma)['trang'], 'cu')

    def test_trang_cu_chi_khi_nguoi_dung_tu_bam(self):
        ma = self.vao()
        self.assertEqual((self.trang('/cu', 'banviec=' + ma), self.trang('/cu')), ('cu', 'cu'))
        self.assertEqual(self.trang('/', 'banviec=' + ma), 'moi')          # đóng cửa sổ rồi mở lại: về trang mới

    def test_ma_trang_khong_co_duong_tu_dong_ve_trang_cu(self):
        with open(os.path.join(giao_dien.thu_muc_web(), 'ban-viec.html'), encoding='utf-8') as f:
            moi = f.read()
        self.assertEqual(re.findall(r"location\.replace\([^)]*/cu[^)]*\)", moi), [])
        for d in re.findall(r".{0,40}['\"]/cu['\"]", moi):                 # chỉ còn nút do người dùng bấm
            self.assertTrue('href="/cu"' in d or "location.assign('/cu'" in d, d)
        self.assertEqual(re.findall(r".{0,30}giao_dien.{0,30}", moi), [])  # trang mới không theo cờ của máy chủ nữa
        with open(os.path.join(giao_dien.thu_muc_web(), 'index.html'), encoding='utf-8') as f:
            cu = f.read()
        self.assertTrue("t.trang==='moi'" in cu.replace(' ', ''), 'trang cũ chưa theo t.trang')              # trang cũ bị khoá hay vừa cập nhật thì về trang mới
