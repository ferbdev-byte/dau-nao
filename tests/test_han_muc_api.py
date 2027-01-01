# -*- coding: utf-8 -*-
"""B265a-2: thẻ Hạn mức API. Quy tắc lọc (mien.han_muc_api_sach) và cổng chỉ đọc GET /api/han-muc-api (may_chu/han_muc_api.py).
Số tiền trong tệp mẫu là giả. Ba mã "Cần để ý" của tệp canh ngoài (PR #470) chưa vào nhánh này nên bài của chúng cũng chưa có ở đây.
B265b thêm hai trường cho màn Trợ lý Zalo của Bàn Việc: hom_nay_viec và het_han.
Chạy: python van-phong/test_server.py test_han_muc_api"""
from khung import *  # noqa: F401,F403
import tempfile

HM = mc.han_muc_api

MAU = {'thang': '2026-12', 'cap_nhat': '2026-12-31T00:29:32.187Z', 'so_du_moc': 26.38, 'gio_moc': '2026-12-30T23:49:00.000Z',
       'chi_thang_luc_moc': 173.63, 'da_dung_tu_moc': 1.11, 'con_lai': 25.27, 'chi_thang_uoc': 174.74, 'muc': 'ok', 'bao_duoi': 10, 'ngung_duoi': 3,
       'tat': ['cham-dem'], 'hom_nay': {'usd': 1.11, 'theo_viec': {'thu': 1.11}},
       'theo_viec': {'tro_ly': 0.5, 'cham_dem': 0, 'doc_hop_dong': 0.11, 'thu': 0.5, 'khac': 0}, 'toc_do_7_ngay': 1.11, 'du_bao_het_sau_ngay': 20.14,
       'khoa_la': 'sk-khong-duoc-lot-ra', 'usage_trang_api': {'dau_vao': 138900000}}


class LocHanMuc(unittest.TestCase):
    def test_tep_day_du_ra_dung_hinh(self):
        j = mien.han_muc_api_sach(MAU)
        self.assertEqual((j['co'], j['mau'], j['muc']), (True, False, 'ok'))
        self.assertEqual((j['so_du_moc'], j['con_lai'], j['da_dung_tu_moc'], j['hom_nay']), (26.38, 25.27, 1.11, 1.11))
        self.assertEqual(j['gio_moc'], 1798674540)                                          # 2026-12-30T23:49:00Z, giây epoch
        self.assertEqual(j['luc'], 1798676972)
        self.assertEqual([x['ten'] for x in j['viec']], ['Trợ lý', 'Chấm đêm', 'Đọc hợp đồng', 'Thử', 'Khác'])
        self.assertAlmostEqual(sum(x['usd'] for x in j['viec']), j['da_dung_tu_moc'], places=2)
        self.assertEqual((j['toc_do_7_ngay'], j['du_bao_het_sau_ngay'], j['chi_thang']), (1.11, 20.14, 174.74))
        self.assertNotIn('khoa_la', json.dumps(j))                                          # khoá lạ bị bỏ
        self.assertNotIn('usage_trang_api', j)

    def test_khoa_thu_la_so_rieng(self):
        kt = {'so_du_dau': 500, 'da_dung': 3.456, 'con_lai': 496.54, 'hom_nay': 3.456, 'so_loi_goi': 12, 'muc': 'bao', 'bao_duoi': 50, 'ngung_duoi': 5, 'khoa_la': 'sk-khong-duoc-lot-ra'}
        j = mien.han_muc_api_sach(dict(MAU, khoa_thu=kt))
        self.assertEqual(j['khoa_thu'], {'so_du_dau': 500, 'da_dung': 3.46, 'con_lai': 496.54, 'hom_nay': 3.46, 'so_loi_goi': 12, 'muc': 'bao', 'bao_duoi': 50, 'ngung_duoi': 5})
        self.assertEqual((j['con_lai'], j['da_dung_tu_moc']), (25.27, 1.11))                   # khoá vận hành không đổi
        self.assertNotIn('sk-khong-duoc-lot-ra', json.dumps(j))
        self.assertIsNone(mien.han_muc_api_sach(MAU)['khoa_thu'])                              # không có khoá thử
        for xau in ('x', [], {'con_lai': 1}, {'da_dung': 'nhiều'}, {'da_dung': float('nan')}):
            self.assertIsNone(mien.han_muc_api_sach(dict(MAU, khoa_thu=xau))['khoa_thu'], xau)
        cu = mien.han_muc_api_sach(dict(MAU, khoa_thu={'da_dung': 2.73, 'so_loi_goi': -4, 'muc': '<b>'}))['khoa_thu']   # tệp cũ chỉ có vài trường
        self.assertEqual((cu['da_dung'], cu['so_loi_goi'], cu['muc'], cu['con_lai']), (2.73, 0, 'ok', None))

    def test_thieu_hay_sai_thi_khong_co(self):
        trang = {'mau': False, 'co': False}
        for x in (None, [], 'x', {}, dict(MAU, con_lai='25'), dict(MAU, con_lai=float('nan')), dict(MAU, con_lai=True),
                  dict(MAU, gio_moc='hôm qua'), {k: v for k, v in MAU.items() if k != 'so_du_moc'}):
            self.assertEqual(mien.han_muc_api_sach(x), trang, x)

    def test_muc_la_coi_nhu_ok_va_du_bao_am_bo(self):
        j = mien.han_muc_api_sach(dict(MAU, muc='<script>', du_bao_het_sau_ngay=-3, hom_nay='x', theo_viec=None))
        self.assertEqual((j['muc'], j['du_bao_het_sau_ngay'], j['hom_nay']), ('ok', None, 0))
        self.assertEqual([x['usd'] for x in j['viec']], [0] * 5)
        for muc in ('bao', 'ngung_het'):
            self.assertEqual(mien.han_muc_api_sach(dict(MAU, muc=muc))['muc'], muc)

    def test_tien_hom_nay_theo_viec_va_ngay_het_han(self):
        j = mien.han_muc_api_sach(MAU)
        self.assertEqual([(x['ten'], x['usd']) for x in j['hom_nay_viec']], [('Trợ lý', 0), ('Chấm đêm', 0), ('Đọc hợp đồng', 0), ('Thử', 1.11), ('Khác', 0)])
        self.assertIsNone(j['het_han'])                                                     # tệp chưa ghi ngày hết hạn: không bịa
        self.assertEqual(mien.han_muc_api_sach(dict(MAU, het_han='2027-01-31T00:00:00.000Z'))['het_han'], 1801353600)
        self.assertEqual(mien.han_muc_api_sach(dict(MAU, het_han=1801353600))['het_han'], 1801353600)
        for xau in ('sắp hết', -5, float('nan'), True, ['2027-01-31'], {'ngay': 1}):
            self.assertIsNone(mien.han_muc_api_sach(dict(MAU, het_han=xau))['het_han'], xau)
        self.assertEqual([x['usd'] for x in mien.han_muc_api_sach(dict(MAU, hom_nay={'usd': 1, 'theo_viec': 'x'}))['hom_nay_viec']], [0] * 5)


class CongHanMuc(unittest.TestCase):
    def dat_tep(self, noi_dung):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, 'han-muc-api.json')
        if noi_dung is not None:
            with open(p, 'wb') as f:
                f.write(noi_dung)
        cu = HM.HM_TEP
        HM.HM_TEP = p
        self.addCleanup(setattr, HM, 'HM_TEP', cu)

    def test_doc_tep_thieu_hong_to(self):
        self.dat_tep(None)
        self.assertEqual(HM.hm_api(), {'mau': False, 'co': False})
        self.dat_tep(b'{hong')
        self.assertEqual(HM.hm_api(), {'mau': False, 'co': False})
        self.dat_tep(b' ' * (HM.HM_TOI_DA + 10))
        self.assertEqual(HM.hm_api(), {'mau': False, 'co': False})
        self.dat_tep(b'\xef\xbb\xbf' + json.dumps(MAU).encode('utf-8'))                      # PowerShell hay ghi BOM
        self.assertEqual(HM.hm_api()['con_lai'], 25.27)

    def test_cong_can_dang_nhap_va_chi_doc(self):
        self.dat_tep(json.dumps(MAU).encode('utf-8'))
        dang_nhap_quan_tri(self)
        try:
            urllib.request.urlopen(BASE + '/api/han-muc-api', timeout=10)
            self.fail('phải cần đăng nhập')
        except urllib.error.HTTPError as e:
            self.assertEqual((e.code, e.headers.get('X-Can-Dang-Nhap')), (401, '1'))
        req = urllib.request.Request(BASE + '/api/han-muc-api', headers={'Cookie': PHIEN['Cookie']})
        with urllib.request.urlopen(req, timeout=30) as r:
            j = json.loads(r.read().decode('utf-8'))
        self.assertEqual((j['co'], j['con_lai'], j['muc']), (True, 25.27, 'ok'))
        ghi = urllib.request.Request(BASE + '/api/han-muc-api', data=b'{}', headers={'Cookie': PHIEN['Cookie'], 'Content-Type': 'application/json', 'X-DauNao': '1'})
        with self.assertRaises(urllib.error.HTTPError):                                      # không có đường ghi
            urllib.request.urlopen(ghi, timeout=10)
