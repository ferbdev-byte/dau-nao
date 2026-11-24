# -*- coding: utf-8 -*-
"""Đối chiếu hồ sơ (thienkhu/doi_chieu.py) và các chỗ sửa đi cùng (lần giả lập H9 trên máy host, 24/11/2026): đọc bảng Excel (markdown, ô NaN) và
bảng Word, PDF bị trải mỗi ô một dòng; đơn giá khác hợp đồng; thành tiền khác khối lượng × đơn giá; khối lượng lệch quá mức hợp đồng cho phép (phiếu
cân tính cân tổng − bì); ô, mục để trống; ngày dự kiến sau hạn; hồ sơ sạch thì không báo gì. Nhãn "Bên A (Bên bán)" và đơn giá trong bảng của hợp
đồng; con số trong bảng thành số có nhãn (đổi giá giữa phiên bản); tên tổ chức cắt ở cuối câu; báo cáo điều hành, phân tích vấn đề, câu hỏi lấy tài
liệu cùng hồ sơ; giấy tờ nhạy cảm không vào đối chiếu. Dữ liệu tự đặt, không phải bộ giả lập của máy host; không gọi Claude, mạng hay Google.
Chạy riêng: python van-phong/test_server.py test_doi_chieu"""
import importlib.util
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import chi_muc, dieu_hanh, doi_chieu as dc, phan_tich, phien_ban  # noqa: E402

_sp = importlib.util.spec_from_file_location('dien_tap_phan_tich_dc', os.path.join(GOC, 'cong-cu', 'dien-tap-phan-tich.py'))
dp = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(dp)
BO = ('Công Ty Bảo Long Scrap',)
HD = ['HỢP ĐỒNG MUA BÁN PHẾ LIỆU', 'Số: AK-HD-2026-005 — Ngày ký: 02/11/2026',
      'Bên A (Bên bán): Công ty TNHH Thép An Khang. MST: 0101 222 333. Đại diện:', 'Bà Phạm Thu Hà – Giám đốc.',
      'Bên B (Bên mua): Công ty Bảo Long Scrap.', 'Điều 1. Hàng hoá tại công trình CT-LA-03.', 'STT', 'Loại hàng', 'Số lượng dự kiến', 'Đơn giá (đ/kg)',
      'Ghi chú', '1', 'Nhôm thanh định hình', '10 tấn', '52.000', 'Đã gồm VAT', '2', 'Đồng dây', '2 tấn', '170.000', 'Đã gồm VAT',
      'Điều 2. Khối lượng theo phiếu cân. Chênh lệch giữa phiếu cân và biên bản giao nhận không quá', '1%.',
      'Điều 3. Giao nhận nhiều đợt, hoàn tất trước ngày 30/11/2026.', 'Điều 4. Thanh toán chuyển khoản trong 5 ngày.']
BB = ['BIÊN BẢN GIAO NHẬN', 'Số: AK-BB-2026-011 — Căn cứ HĐ số AK-HD-2026-005', 'Bên giao: Công ty TNHH Thép An Khang. Bên nhận: Công ty Bảo Long Scrap.',
      'Loại', 'Khối lượng (kg)', 'Căn cứ', 'Tình trạng', 'Nhôm thanh định hình', '5.000', 'Phiếu cân AK-PC-2026-07', 'Đạt']
DN = ['ĐỀ NGHỊ THANH TOÁN', 'Số: AK-DN-2026-004 — Ngày: 20/11/2026', 'Thanh toán cho Công ty TNHH Thép An Khang theo HĐ AK-HD-2026-005.',
      'Nội dung', 'Khối lượng (kg)', 'Đơn giá (đ/kg)', 'Thành tiền (đ)', 'Nhôm thanh định hình', '5.000', '50.000', '260.000.000',
      'Tạm ứng 30%: 78.000.000 đ. Số tài khoản người nhận: (chưa ghi).']
KH = ['KẾ HOẠCH GIAO ĐỢT 2', 'Số: AK-KH-2026-002 — Theo HĐ AK-HD-2026-005', 'Thời gian dự kiến: 03/12/2026 – 05/12/2026.']
PC = ['## Phieu can', '| PHIẾU CÂN — Theo HĐ: AK-HD-2026-005 | Unnamed: 1 | Unnamed: 2 | Unnamed: 3 | Unnamed: 4 | Unnamed: 5 |', '| --- | --- | --- | --- | --- | --- |',
      '| NaN | NaN | NaN | NaN | NaN | NaN |', '| Lượt | Biển số xe | Loại | Cân tổng (kg) | Bì (kg) | Người xác nhận |',
      '| 1 | 51C-111.22 | Nhôm thanh | 9000 | 4100 | Ngô Văn Tú |', '| 2 | NaN | Nhôm thanh | 4300 | 4250 | NaN |', '| NaN | NaN | NaN | TỔNG | NaN | NaN |']
BG = ['## Bao gia', '| BÁO GIÁ — Số: AK-BG-2026-001 | Unnamed: 1 | Unnamed: 2 | Unnamed: 3 |', '| --- | --- | --- | --- |',
      '| Kính gửi: Công ty TNHH Thép An Khang — Công trình CT-LA-03 | NaN | NaN | NaN |', '| STT | Loại phế liệu | Đơn vị | Đơn giá (đ) |',
      '| 1 | Nhôm thanh định hình | kg | 51000 |', '| 2 | Đồng dây | kg | 170000 |']


def ds_mau(**sua):
    tl = {'HD': ('Hợp đồng', HD), 'BB': ('Khác', BB), 'DN': ('Khác', DN), 'KH': ('Khác', KH), 'PC': ('Khác', PC), 'BG': ('Báo giá', BG)}
    tl.update(sua)
    return [{'fid': 'F' + k, 'ten': k, 'loai': loai, 'dc': dc.rut(dong)} for k, (loai, dong) in tl.items()]


class DoiChieuDoc(unittest.TestCase):
    def test_bang_trai_moi_o_mot_dong(self):
        b = dc.bang(DN)
        self.assertEqual(len(b), 1)
        self.assertEqual(sorted(b[0]['cot']), ['gia', 'kl', 'ten', 'tien'])
        h = dc.hang_cua(b[0])
        self.assertEqual([(x['khoa'], x['kl'], x['gia'], x['tien']) for x in h], [('nhom thanh dinh hinh', 5000.0, 50000.0, 260000000.0)])
        self.assertTrue(dc.cung_hang('nhom thanh', 'nhom thanh dinh hinh') and not dc.cung_hang('nhom phe', 'nhom thanh'))

    def test_bang_hop_dong_doi_tan_ra_kg_va_tach_so_du_kien(self):
        h = dc.hang_cua(dc.bang(HD)[0])
        self.assertEqual([(x['khoa'], x['dk'], x['kl'], x['gia']) for x in h], [('nhom thanh dinh hinh', 10000.0, None, 52000.0), ('dong day', 2000.0, None, 170000.0)])

    def test_bang_markdown_nan_va_tinh_can_tong_tru_bi(self):
        h = dc.hang_cua(dc.bang(PC)[0])
        self.assertEqual([(x['kl'], x['tinh']) for x in h], [(4900.0, True), (50.0, True)])     # hàng "TỔNG" không phải hàng dữ liệu
        self.assertEqual(h[1]['trong'], ['bien_so', 'xac_nhan'])
        self.assertNotIn('trong', h[0])

    def test_so_kieu_viet_nam(self):
        self.assertEqual([dc.so(x) for x in ('42.150', '1,5 tấn', '24380', '8.450 đ', 'abc', '12/11/2026')],
                         [(42150.0, ''), (1.5, 'tấn'), (24380.0, ''), (8450.0, 'đ'), None, None])

    def test_rut_so_hieu_han_dung_sai_du_kien_muc_trong(self):
        r = dc.rut(HD)
        self.assertEqual((r['so'][0], r['han'][2], r['dung_sai'][1], r['trong']), ('AK-HD-2026-005', '30/11/2026', 1.0, []))   # "Đại diện:" ↵ tên: không trống
        self.assertEqual([x[0] for x in dc.rut(BB)['hd']], ['AK-HD-2026-005'])
        self.assertEqual(dc.rut(KH)['du_kien'][0][2], '05/12/2026')
        self.assertEqual([x[1] for x in dc.rut(DN)['trong']], ['Số tài khoản người nhận'])


class DoiChieuKiem(unittest.TestCase):
    def kq(self, ds):
        return {x['loai']: x for x in dc.kiem(ds)}, dc.kiem(ds)

    def test_ho_so_gom_tai_lieu_dan_so_hop_dong_va_bao_gia_suy_luan(self):
        g = dc.ho_so(ds_mau())
        self.assertEqual(len(g), 1)
        self.assertEqual(g[0]['hd']['ten'], 'HD')
        self.assertEqual(sorted((d['ten'], m) for d, m in g[0]['cac']),
                         [('BB', 'xac_minh'), ('BG', 'suy_luan'), ('DN', 'xac_minh'), ('KH', 'xac_minh'), ('PC', 'xac_minh')])

    def test_bat_du_nam_loai(self):
        _k, ra = self.kq(ds_mau())
        loai = sorted({x['loai'] for x in ra})
        self.assertEqual(loai, ['gia', 'han', 'khoi_luong', 'tinh', 'trong'])
        tinh = [x for x in ra if x['loai'] == 'tinh'][0]
        self.assertIn('lệch 10.000.000 đ', tinh['chu'])                               # 5.000 × 50.000 = 250.000.000, ghi 260.000.000
        gia = sorted((x['muc'], x['nguon'][0][0]['ten']) for x in ra if x['loai'] == 'gia')
        self.assertEqual(gia, [('nghi_van', 'BG'), ('xac_minh', 'DN')])               # báo giá không dẫn số HĐ: nghi vấn
        kl = [x for x in ra if x['loai'] == 'khoi_luong'][0]
        self.assertIn('không quá 1%', kl['chu'])
        self.assertIn('máy cộng cân tổng − bì', kl['chu'])
        han = [x for x in ra if x['loai'] == 'han'][0]
        self.assertIn('05/12/2026', han['chu'])
        trong = sorted(x['chu'] for x in ra if x['loai'] == 'trong')
        self.assertEqual(len(trong), 2)
        self.assertTrue(any('Số tài khoản người nhận' in x for x in trong) and any('Biển số xe, Người xác nhận' in x for x in trong))
        for x in ra:                                                                  # mọi điều đều có nguồn: tài liệu và dòng
            self.assertTrue(x['nguon'] and all(isinstance(i, int) for _d, i in x['nguon']))

    def test_ho_so_sach_khong_bao_gi(self):
        sach = dict(
            DN=('Khác', DN[:8] + ['4.900', '52.000', '254.800.000', 'Số tài khoản người nhận: 0123456789 tại ACB.']),
            KH=('Khác', KH[:2] + ['Thời gian dự kiến: 25/11/2026 – 28/11/2026.']),
            PC=('Khác', PC[:6] + ['| 2 | 51C-333.44 | Nhôm thanh | 4300 | 4300 | Ngô Văn Tú |']),
            BB=('Khác', BB[:8] + ['4.900'] + BB[9:]),
            BG=('Báo giá', BG[:5] + ['| 1 | Nhôm thanh định hình | kg | 52000 |', '| 2 | Đồng dây | kg | 170000 |']))
        self.assertEqual(dc.kiem(ds_mau(**sach)), [])

    def test_trong_dung_sai_thi_khong_bao_khoi_luong(self):
        pc = PC[:6] + ['| 2 | 51C-333.44 | Nhôm thanh | 4250 | 4200 | Ngô Văn Tú |']    # 4.950 kg so với 5.000: lệch 1,01% > 1%
        self.assertIn('khoi_luong', {x['loai'] for x in dc.kiem(ds_mau(PC=('Khác', pc)))})
        pc = PC[:6] + ['| 2 | 51C-333.44 | Nhôm thanh | 4260 | 4200 | Ngô Văn Tú |']    # 4.960 kg: lệch 0,81%
        self.assertNotIn('khoi_luong', {x['loai'] for x in dc.kiem(ds_mau(PC=('Khác', pc)))})


class DoiChieuSuaDi(unittest.TestCase):
    def test_hop_dong_ben_trong_ngoac_va_don_gia_trong_bang(self):
        kq = phan_tich.kiem_hop_dong(HD)
        self.assertEqual({k: v[0] for k, v in kq.items() if k in ('ben_ban', 'ben_mua', 'gia')}, {'ben_ban': 'co', 'ben_mua': 'co', 'gia': 'co'})

    def test_doi_gia_trong_bang_excel_giua_hai_phien_ban(self):
        moi = BG[:5] + ['| 1 | Nhôm thanh định hình | kg | 52000 |', BG[6]]
        doi, _them, _bo = phan_tich.khac_so_lieu(BG, moi)
        self.assertEqual([(x[3], x[4], x[5]) for x in doi], [('51000', '52000', 'đ/kg')])
        self.assertIn('don gia nhom thanh dinh hinh', phan_tich.doc_bao_gia(BG)['hang'])

    def test_ten_to_chuc_cat_o_cuoi_cau_nhung_giu_ten_rieng_viet_hoa(self):
        the = [t['gia_tri'] for t in chi_muc.rut(['Bên giao: Công ty TNHH Thép An Khang. Bên nhận: kho bãi.',
                                                  'Công ty TNHH Thép An Khang dự kiến giao đợt 2 tại bãi.',
                                                  'Đối tác: Công ty TNHH Giao Nhận Phú Tài'])['the'] if t['kieu'] == 'to_chuc']
        self.assertEqual(the, ['Công ty TNHH Thép An Khang', 'Công ty TNHH Thép An Khang', 'Công ty TNHH Giao Nhận Phú Tài'])


DA = '04_HoSo'
TL = {'HD': ('HD_AnKhang.docx', HD), 'BB': ('BB_AnKhang_dot1.docx', BB), 'DN': ('DeNghi_AnKhang.docx', DN), 'KH': ('KeHoach_AnKhang.docx', KH),
      'LU': ('Bang luong thang 11.docx', ['BẢNG LƯƠNG THÁNG 11', 'Theo HĐ AK-HD-2026-005', 'Nội dung', 'Khối lượng (kg)', 'Đơn giá (đ/kg)', 'Thành tiền (đ)',
                                          'Nhôm thanh định hình', '1', '1', '999', 'Thực lĩnh: 5.000.000 đ'])}
G = {x: 'F' + x + '0' * (31 - len(x)) for x in TL}


class DoiChieuNoi(unittest.TestCase):
    """Báo cáo điều hành, phân tích vấn đề và câu hỏi trên Drive mô phỏng (cong-cu/dien-tap-phan-tich.py) cộng một hồ sơ hợp đồng tự đặt."""

    def setUp(self):
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None
        self.kho, self.db = dp.dung(tempfile.mkdtemp(dir=TMP))
        so_p = os.path.join(self.kho, dp.G, '_so.json')
        with open(so_p, encoding='utf-8') as f:
            so = json.load(f)
        so['nguon'].append({'ten': 'Cong ty/' + DA, 'duong': 'Cong ty/' + DA, 'noi': 'toi', 'dich': DA})
        with open(so_p, 'w', encoding='utf-8') as f:
            json.dump(so, f)
        ds = {}
        for x, (ten, dong) in TL.items():
            rel = os.path.join(dp.G, DA, ten)
            dp.dt.viet_docx(os.path.join(self.kho, rel), dong, dp.dt.luc('2026-11-21 20:00'))
            ds[G[x]] = (rel, DA + '/' + ten)
        phien_ban.ghi(self.kho, ds, dp.dt.luc('2026-11-21 20:00'), dich=DA)
        tai_lieu.quet(self.kho, self.db)
        chi_muc.cap_nhat(self.kho, han=60)

    def tearDown(self):
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q

    def test_bao_cao_dieu_hanh_co_doi_chieu_kem_nguon_dong(self):
        r = dieu_hanh.xem(self.kho, self.db, BO, dp.dt.luc(dp.NOW))
        vd = [x for x in r['van_de'] if x['kieu'] == 'doi_chieu']
        chu = ' | '.join(x['chu'] for x in vd)
        for co in ('lệch 10.000.000 đ', 'Số tài khoản người nhận', 'sau hạn hoàn tất 30/11/2026', 'khác hợp đồng'):
            self.assertIn(co, chu)
        for x in vd:
            self.assertTrue(x['nguon'] and all(n['dong'] and n['chu'] for n in x['nguon']), x)
        self.assertNotIn('Bang luong', chu)                                            # bảng lương không vào đối chiếu dù dẫn số HĐ
        self.assertNotIn('999', chu)

    def test_phan_tich_van_de_co_doi_chieu_khong_doc_bang_luong(self):
        pt = phan_tich.phan_tich(self.kho, self.db, 'Rà soát các vấn đề cần chú ý', now=dp.dt.luc(dp.NOW))
        chu = ' | '.join(x['chu'] for x in pt['van_de'])
        self.assertIn('lệch 10.000.000 đ', chu)
        self.assertIn('Căn cứ: [N', chu)
        lu = {m['ma'] for m in pt['muc'] if m['fid'] == G['LU']}                       # bảng lương chỉ có thể hiện ở dòng sự kiện (tên tệp), không đọc chữ
        self.assertFalse(any(lu & set(x['ma']) for x in pt['van_de']))
        self.assertNotIn('Thực lĩnh', json.dumps(pt['muc'], ensure_ascii=False))
        self.assertNotIn('Thực lĩnh', pt['chu'])

    def test_cau_hoi_lay_tai_lieu_cung_ho_so(self):
        noi = chi_muc.noi_so_hieu(self.kho, self.db, [G['BB']], bo=BO, n=6)
        self.assertIn(G['HD'], noi)
        self.assertIn(G['DN'], noi)
        self.assertNotIn(G['BB'], noi)

    def test_bang_chung_cau_hoi_co_doi_chieu_va_kiem_cho_nhac_so_may_tinh(self):
        from thienkhu import tri_thuc as tri
        muc = tri.bang_chung(self.kho, self.db, 'Đề nghị thanh toán AK-DN-2026-004 có đúng không?', uu_tien=list(G.values()), n=len(G))
        chi_muc.gan_bang_chung(self.kho, muc, BO)
        theo = {m['fid']: m for m in muc}
        self.assertEqual(set(theo), set(G.values()))
        dn = theo[G['DN']]
        chu = ' | '.join(dn.get('doi_chieu') or [])
        self.assertIn('lệch 10.000.000 đ', chu)
        self.assertIn('[%s]' % dn['ma'], chu)                                          # tài liệu gọi bằng mã bằng chứng, không bằng tên tệp
        self.assertNotIn('DeNghi_AnKhang', chu)
        self.assertIn('khác hợp đồng [%s]' % theo[G['HD']]['ma'], chu)
        self.assertTrue(theo[G['HD']].get('doi_chieu'))                                # điều gắn vào mọi tài liệu nguồn của nó
        self.assertFalse(theo[G['LU']].get('doi_chieu'))                               # bảng lương không vào đối chiếu
        self.assertNotIn('999', json.dumps([m.get('doi_chieu') for m in muc], ensure_ascii=False))
        self.assertIn('Máy đối chiếu hồ sơ', tri.chu_bang_chung(muc))
        k = tri.kiem('Máy tính khối lượng nhân đơn giá ra 250.000.000 đ, lệch 10.000.000 đ so với thành tiền ghi [%s].' % dn['ma'], muc)
        self.assertTrue(k['hop_le'], k)                                                # số máy tính trong mục đối chiếu được nhắc lại kèm mã
