# -*- coding: utf-8 -*-
"""Phân tích nhiều tài liệu Google Drive (thienkhu/phan_tich.py) trên Drive mô phỏng của cong-cu/dien-tap-phan-tich.py: hợp đồng còn thiếu thông tin,
so sánh nhiều báo giá, thay đổi giá trong khoảng thời gian, vấn đề cần chú ý; mỗi kết luận có bằng chứng; quyền xét trước khi đọc chữ; kết quả đầy đủ
hay chưa đầy đủ; nhận xét của Claude chỉ đưa ra khi đạt bước kiểm. Không gọi Claude (hàm giả), không gọi mạng, không gọi Google.
Chạy riêng: python van-phong/test_server.py test_phan_tich"""
import importlib.util
import re
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import phan_tich, phien_ban, tri_thuc  # noqa: E402

_sp = importlib.util.spec_from_file_location('dien_tap_phan_tich', os.path.join(GOC, 'cong-cu', 'dien-tap-phan-tich.py'))
dp = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(dp)                       # Drive mô phỏng dùng chung với công cụ diễn tập
dt, F = dp.dt, dp.F


class _Drive(unittest.TestCase):
    """Mỗi bài một Drive mô phỏng mới; các hàm quyền của sổ mục lục về trống trong bài, trả lại như cũ sau bài."""

    def setUp(self):
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None
        self.kho, self.db = dp.dung(tempfile.mkdtemp(dir=TMP))

    def tearDown(self):
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q

    def pt(self, cau, now=dp.NOW, **k):
        return phan_tich.phan_tich(self.kho, self.db, cau, now=dt.luc(now), **k)

    def binh(self):
        tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}            # bàn Binh: mục Hợp đồng, thư mục đã duyệt, và ngăn của chính mình
        tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']

    def kiem_bang_chung(self, kq):
        """Mọi mã trong kết quả có thật; mọi dòng dẫn ("[N3] dòng 5: “...”") đúng là dòng đó của đúng phiên bản đó."""
        theo = {m['ma']: m for m in kq['muc']}
        for ma in re.findall(r'\[(N\d+)\]', kq['chu']):
            self.assertIn(ma, theo)
        for ma, so, dong in re.findall(r'\[(N\d+)\] dòng (\d+): “([^”]*)”', kq['chu']):
            m = theo[ma]
            chu = phien_ban.doc_dong(os.path.join(self.kho, m['duong']))
            self.assertEqual(chu[int(so) - 1][:160], dong, (ma, so))


class KieuHoi(unittest.TestCase):
    def test_cau_phan_tich_va_cau_khong_phai(self):
        for c, k in (('Hợp đồng nào còn thiếu thông tin?', ['hop_dong']), ('Tài liệu nào còn thiếu thông tin?', ['hop_dong']),
                     ('Hợp đồng nào còn trống ngày ký?', ['hop_dong']), ('So sánh các báo giá đang có', ['bao_gia']),
                     ('Báo giá nào cao nhất?', ['bao_gia']), ('Tổng hợp thay đổi giá 7 ngày qua', ['thay_doi']),
                     ('Tổng hợp thay đổi tuần này', ['thay_doi']), ('Những vấn đề nào cần quản lý chú ý?', list(phan_tich.KIEU)),
                     ('Phân tích các tài liệu tháng này', list(phan_tich.KIEU))):
            self.assertEqual(phan_tich.kieu_hoi(c), k, c)
        for c in [c for _k, c, _s in dt.CAU + dt.CAU_B] + [dt.CAU_BINH, 'So sánh hai phiên bản báo giá Minh Long', 'Báo giá nào đã được duyệt?',
                                                          'Những thay đổi của báo giá Minh Long', 'Có gì mới hôm nay?', 'Hợp đồng nào đang chờ duyệt?']:
            self.assertIsNone(phan_tich.kieu_hoi(c), c)                     # hỏi một tài liệu, hay danh sách theo trạng thái: đi lối cũ

    def test_doc_muc_hop_dong(self):
        kq = phan_tich.kiem_hop_dong(['HỢP ĐỒNG', 'Số: HĐ-01', 'Ngày ký: ....../....../2026', 'Bên A: Công ty X', 'Bên B: Công ty Y',
                                       'Bên mua thanh toán bằng chuyển khoản trong vòng 7 ngày kể từ ngày nhận đủ hàng', '1. Đồng cáp: 210.000 đ/kg',
                                       'Tổng khối lượng dự kiến 1.500 kg', 'Giao hàng: (chưa điền)'])
        self.assertEqual({k: v[0] for k, v in kq.items()}, {'so': 'co', 'ngay_ky': 'trong', 'ben_ban': 'co', 'ben_mua': 'co', 'gia': 'co',
                                                            'khoi_luong': 'co', 'thanh_toan': 'co', 'giao_hang': 'trong'})
        self.assertEqual((kq['ngay_ky'][1], kq['thanh_toan'][1], kq['giao_hang'][1]), (2, 5, 8))
        self.assertEqual(phan_tich.kiem_hop_dong(['Số lượng: 20 tấn'])['so'], ('khong_thay', None))     # "Số lượng" không phải số hợp đồng


class PhanTich(_Drive):
    def test_hop_dong_thieu_thong_tin_co_bang_chung(self):
        kq = self.pt('Hợp đồng nào còn thiếu thông tin?')
        hd = {h['fid']: h for h in kq['hop_dong']}
        self.assertEqual(set(hd), {F['hdML'], F['hdHB'], F['hdAP']})
        self.assertEqual(hd[F['hdML']]['khong_thay'], ['Ngày ký', 'Khối lượng', 'Thanh toán'])
        self.assertEqual([n for n, _d in hd[F['hdHB']]['trong']], ['Ngày ký', 'Thanh toán'])
        self.assertEqual((hd[F['hdAP']]['trong'], hd[F['hdAP']]['khong_thay']), ([], []))
        for x in ('Kết quả: ĐẦY ĐỦ trong phạm vi bạn được đọc: đã xét 3/3 tài liệu.', 'thiếu 3/8 mục: không thấy Ngày ký; không thấy Khối lượng; không thấy Thanh toán',
                  'dòng 3: “Ngày ký: ....../....../2026”', 'đủ 8/8 mục', 'File ID ' + F['hdHB'], tri_thuc.GIOI_HAN_KEO):
            self.assertIn(x, kq['chu'])
        self.assertTrue(kq['day_du'])
        self.kiem_bang_chung(kq)

    def test_so_sanh_nhieu_bao_gia(self):
        kq = self.pt('So sánh các báo giá đang có')
        ss = {s['hang']: s for s in kq['so_sanh']}
        self.assertEqual(set(ss), {'Nhôm thanh', 'Đồng cáp', 'Sắt vụn'})                          # Inox chỉ có ở một báo giá: không so
        n = ss['Nhôm thanh']
        self.assertEqual((n['so_bao_gia'], n['cao'][0], n['thap'][0], n['chenh']), (3, '60.000', '53.000', '+13,2%'))
        self.assertEqual([x[1] for x in n['dong']], ['60.000', '55.000', '53.000', '52.000'])
        self.assertEqual([x[5] for x in n['dong']], [True, True, True, False])                    # bản đã duyệt cùng số BG-2026-118: không tính là báo giá thứ tư
        self.assertIn('52.000 [N3] dòng 5 (BG_MinhLong_2026-11-10.docx, Đã duyệt, bản khác của cùng số báo giá)', kq['chu'])
        self.assertEqual(ss['Đồng cáp']['chenh'], '+3,8%')
        self.kiem_bang_chung(kq)

    def test_thay_doi_gia_trong_khoang_thoi_gian(self):
        kq = self.pt('Tổng hợp thay đổi giá 7 ngày qua')
        self.assertEqual([(d['fid'], tri_thuc._ngay(d['luc'])) for d in kq['doi_gia']],
                         [(F['bc11'], '21/11/2026 21:30'), (F['bgHB'], '20/11/2026 21:30'), (F['bgML'], '18/11/2026 21:30'), (F['bgML'], '18/11/2026 12:00')])
        for x in ('Nhôm thanh 58.000 → 60.000 đ/kg (+3,4%)', 'Sắt vụn 9.500 → 9.800 đ/kg (+3,2%)', 'Sản lượng thu mua 389 → 396 tấn (+1,8%)',
                  'CÁC THAY ĐỔI MÁY CHỦ THẤY (7 ngày qua): 10 thay đổi ở 7 tài liệu'):
            self.assertIn(x, kq['chu'])
        self.assertEqual(self.pt('Tổng hợp thay đổi giá hôm nay')['doi_gia'], [])                 # 22/11: chưa có gì
        r = self.pt('Tổng hợp thay đổi giá báo giá Hòa Bình 30 ngày qua')                          # lọc theo loại và tên
        self.assertEqual([d['fid'] for d in r['doi_gia']], [F['bgHB']])
        self.kiem_bang_chung(kq)

    def test_van_de_can_chu_y(self):
        kq = self.pt('Những vấn đề nào cần quản lý chú ý?')
        vd = kq['van_de']
        self.assertEqual([x['muc'] for x in vd], sorted([x['muc'] for x in vd], key=lambda m: m != 'cao'))   # Cao trước
        chu = [x['chu'] for x in vd]
        for cum in ('Hợp đồng HD_HoaBinh_2026-11-21.docx', 'Hợp đồng HD_MinhLong_2026-11-20.docx', 'KHÁC bản đã duyệt', 'đã hết hiệu lực',
                    'Nhôm thanh (đ/kg): giá chênh 13,2% giữa 3 báo giá', 'BG_AnPhat_2026-11-14.docx [N', 'Bang luong T11.docx [N'):
            self.assertTrue(any(cum in x for x in chu), cum)
        self.assertFalse(any('Bao cao san luong T11' in x for x in chu))                          # số liệu báo cáo đổi: không phải "giá đổi"
        self.assertFalse(any('HD_HoaBinh' in x and 'Chờ duyệt từ' in x for x in chu))             # mới vào Chờ duyệt 21/11: chưa lâu
        self.assertTrue(all(x['ma'] for x in vd))
        moi = next(x for x in vd if 'KHÁC bản đã duyệt' in x['chu'])
        self.assertIn('Nhôm thanh 52.000 → 55.000 đ/kg; Sắt vụn 9.500 → 9.800 đ/kg; Tổng giá trị dự kiến 1.131.000.000 → 1.164.000.000 đ', moi['chu'])
        self.assertIn('Tài liệu không ghi bản nào đang có hiệu lực.', moi['chu'])
        self.assertTrue(kq['day_du'])
        self.kiem_bang_chung(kq)

    def test_bang_luong_khong_bao_gio_doc_chu(self):
        doc = []
        cu = phien_ban.doc_dong
        phien_ban.doc_dong = lambda p: (doc.append(os.path.normcase(p)), cu(p))[1]
        try:
            kq = self.pt('Những vấn đề nào cần quản lý chú ý?')
            loi = phan_tich.loi_nhan_xet('x', kq)
        finally:
            phien_ban.doc_dong = cu
        luong = [os.path.normcase(os.path.join(self.kho, v['tep'])) for v in phien_ban.doc(self.kho)['tep'][F['luong']]['ban']]
        self.assertFalse(set(doc) & set(luong))     # B41: loại theo tiêu đề đã vào mục lục lúc quét, nên câu này có thể không phải mở chữ nào                                                  # máy không mở chữ của bảng lương
        for x in ('8.550.000', '9.000.000', 'thực lĩnh'):
            self.assertNotIn(x, kq['chu'])
            self.assertNotIn(x, loi)
        self.assertIn('Bang luong T11.docx [N', kq['chu'])                                        # chỉ tên và ngăn (người điều hành được đọc)

    def test_quyen_xet_truoc_khi_doc(self):
        self.binh()
        doc = []
        cu = phien_ban.doc_dong
        phien_ban.doc_dong = lambda p: (doc.append(os.path.normcase(p)), cu(p))[1]
        try:
            kq = self.pt('Những vấn đề nào cần quản lý chú ý?', nguoi='Binh')
            loi = phan_tich.loi_nhan_xet('x', kq)
        finally:
            phien_ban.doc_dong = cu
        so = phien_ban.doc(self.kho)['tep']
        cam = [os.path.normcase(os.path.join(self.kho, v['tep'])) for f in ('bgML', 'bgAP', 'bc11', 'luong') for v in so[F[f]]['ban']]
        self.assertFalse(set(doc) & set(cam))                                                     # tài liệu bàn Binh không được đọc: không mở
        for x in ('53.000', '55.000', 'BG_AnPhat', 'Bang luong', '389 tấn', '396 tấn', F['bgML'], F['bgAP'], F['luong'], F['bc11']):
            self.assertNotIn(x, kq['chu'], x)
            self.assertNotIn(x, loi, x)
        self.assertEqual({h['fid'] for h in kq['hop_dong']}, {F['hdML'], F['hdHB'], F['hdAP']})   # mục Hợp đồng: được đọc
        duoc = {F[x] for x in ('hdML', 'hdHB', 'hdAP', 'bgHB', 'bgMLduyet', 'bc10')}                # sáu tài liệu bàn Binh được đọc
        self.assertEqual((kq['pham_vi'], kq['xet']), (6, 6))                                       # phạm vi, số đã xét: tính sau phân quyền
        self.assertIn('Kết quả: ĐẦY ĐỦ trong phạm vi bạn được đọc: đã xét 6/6 tài liệu.', kq['chu'])
        self.assertIn('4 thay đổi ở 4 tài liệu', kq['chu'])
        self.assertLessEqual({m['fid'] for m in kq['muc']}, duoc)                                 # bằng chứng, nguồn: chỉ tài liệu được đọc
        self.assertEqual(len(kq['nguon']), len(kq['muc']))
        n = next(s for s in kq['so_sanh'] if s['hang'] == 'Nhôm thanh')
        self.assertEqual([x[1] for x in n['dong']], ['60.000', '52.000'])                          # báo giá của chính mình và bản đã duyệt
        self.assertTrue(kq['day_du'])
        self.kiem_bang_chung(kq)

    def test_vuot_gioi_han_dot_thi_chua_day_du_khong_sot(self):
        cu = phan_tich.TOI_DA_DOT
        phan_tich.TOI_DA_DOT = 2
        try:
            d1, d2 = self.pt('Hợp đồng nào còn thiếu thông tin?'), self.pt('Hợp đồng nào còn thiếu thông tin? đợt 2')
            vd = self.pt('Những vấn đề nào cần quản lý chú ý?')
        finally:
            phan_tich.TOI_DA_DOT = cu
        self.assertEqual((d1['day_du'], d1['pham_vi'], d1['xet'], d1['dot']), (False, 3, 2, (1, 2)))
        self.assertTrue(d1['chu'].split('\n')[2].startswith('Kết quả: CHƯA ĐẦY ĐỦ (đây là đợt 1/2: còn 1 tài liệu ở các đợt sau, hỏi lại kèm "đợt 2")'))
        self.assertIn('Đã đọc được 2/3 tài liệu trong phạm vi', d1['chu'])
        self.assertEqual((d2['day_du'], d2['xet'], d2['dot']), (False, 1, (2, 2)))                # đợt sau một mình cũng không phải đầy đủ
        self.assertNotIn('ĐẦY ĐỦ trong phạm vi', d1['chu'] + d2['chu'])
        fid = [h['fid'] for h in d1['hop_dong'] + d2['hop_dong']]
        self.assertEqual(sorted(fid), sorted([F['hdML'], F['hdHB'], F['hdAP']]))                  # hai đợt: đủ ba hợp đồng, không sót, không trùng
        self.assertEqual((vd['day_du'], vd['pham_vi'], vd['xet']), (False, 9, 2))
        tron = self.pt('Hợp đồng nào còn thiếu thông tin?')
        self.assertEqual((tron['day_du'], tron['pham_vi'], tron['xet']), (True, 3, 3))

    def test_chua_day_du(self):
        rel = dp.lam('An', '1_DangLam', 'HD_ThanhCong_ban_scan.docx')                             # bản scan: không có lớp chữ
        dt.viet_docx(os.path.join(self.kho, rel), [], dt.luc('2026-11-21 08:00'))
        lam = {m: r for m, r in ((F['bgML'], dp.BG_ML3), (F['bgAP'], dp.BG_AP), (F['bgHB'], dp.BG_HB), (F['hdML'], dp.HD_ML), (F['hdHB'], dp.HD_HB),
                                 (F['bc11'], dp.BC11), (F['luong'], dp.LUONG2), ('FhdTC' + '0' * 22, rel))}
        phien_ban.ghi(self.kho, {m: (r, dp._drive(r)) for m, r in lam.items()}, dt.luc(dp.KEO_CUOI), dich='01_LamViec_NhanSu')
        tai_lieu.quet(self.kho, self.db)
        kq = self.pt('Hợp đồng nào còn thiếu thông tin?')
        self.assertFalse(kq['day_du'])
        self.assertTrue(kq['chu'].split('\n')[2].startswith('Kết quả: CHƯA ĐẦY ĐỦ (1 tài liệu không đọc được chữ'), kq['chu'][:400])
        self.assertIn('Đã đọc được 3/4 tài liệu trong phạm vi', kq['chu'])
        self.assertIn('CHƯA PHÂN TÍCH ĐƯỢC (1)\n- HD_ThanhCong_ban_scan.docx [N', kq['chu'])
        self.assertNotIn('HD_ThanhCong_ban_scan.docx [N1] (Đang làm): thiếu', kq['chu'])          # không có chữ: không kết luận thiếu
        cu = phan_tich.TOI_DA_DOT
        phan_tich.TOI_DA_DOT = 2
        try:
            d1, d2 = self.pt('Hợp đồng nào còn thiếu thông tin?'), self.pt('Hợp đồng nào còn thiếu thông tin? đợt 2')
        finally:
            phan_tich.TOI_DA_DOT = cu
        self.assertEqual((d1['dot'], d1['xet'], d2['dot'], d2['xet']), ((1, 2), 2, (2, 2), 2))
        self.assertIn('đây là đợt 1/2: còn 2 tài liệu ở các đợt sau, hỏi lại kèm "đợt 2"', d1['chu'])
        self.assertIn('đây là đợt 2/2: các đợt trước đã xét 2 tài liệu', d2['chu'])
        self.assertEqual({h['fid'] for h in d1['hop_dong'] + d2['hop_dong']}, {F['hdML'], F['hdHB'], F['hdAP']})
        p = os.path.join(self.kho, dp.G, '_so.json')                                               # lượt kéo sau đó hỏng: chưa đầy đủ
        with open(p, encoding='utf-8') as f:
            so = json.load(f)
        so['lan'] = {'luc': dt.luc('2026-11-22 08:00'), 'ma': 1, 'ngay': '2026-11-22'}
        viet(p, json.dumps(so))
        kq = self.pt('So sánh các báo giá đang có')
        self.assertFalse(kq['day_du'])
        self.assertIn('lượt kéo Drive gần nhất (22/11/2026 08:00) không xong', kq['chu'])


class NhanXetClaude(_Drive):
    def test_chi_dua_ra_khi_dat_buoc_kiem(self):
        kq = self.pt('Những vấn đề nào cần quản lý chú ý?')
        ma_hd = next(h['ma'] for h in kq['hop_dong'] if h['fid'] == F['hdML'])
        ma_bg = next(b['ma'] for b in kq['bao_gia'] if b['fid'] == F['bgML'])
        loi = []
        tot = ('Hợp đồng [%s] còn thiếu ngày ký, khối lượng và thanh toán. Giá trị hợp đồng 1.160.000.000 đ [%s] khác tổng giá trị 1.164.000.000 đ của báo giá '
               '[%s].' % (ma_hd, ma_hd, ma_bg))
        nx = phan_tich.nhan_xet('Vấn đề cần chú ý?', kq, lambda x: (loi.append(x), (tot, ''))[1])
        self.assertEqual((nx['xac_minh'], nx['lan'], len(loi)), (True, 1, 1))
        for x in ('=== BẰNG CHỨNG ===', '=== KẾT QUẢ MÁY LẬP', 'Không tự tính ra con số mới', '- Giá trị hợp đồng tạm tính: 1.160.000.000 đ',
                  '[%s] HD_MinhLong_2026-11-20.docx\nPhiên bản: 1/1 (bản đang có), sửa trên Drive lúc 20/11/2026 10:00\nTrạng thái hiện tại: Đang làm\n'
                  'Chữ: toàn văn\n- HỢP ĐỒNG MUA BÁN PHẾ LIỆU' % ma_hd):
            self.assertIn(x, loi[0])
        luong = next(m for m in kq['muc'] if m['fid'] == F['luong'])
        self.assertEqual((luong['dong'], luong['toan_van']), ([], False))                         # bảng lương: chỉ tên và ngăn
        cu = phan_tich.TOI_DA_TOAN_VAN
        phan_tich.TOI_DA_TOAN_VAN = 100                                                           # tài liệu dài: chỉ dòng trích, Claude được dặn rõ
        try:
            dai = self.pt('Hợp đồng nào còn thiếu thông tin?')
        finally:
            phan_tich.TOI_DA_TOAN_VAN = cu
        m = next(m for m in dai['muc'] if m['fid'] == F['hdML'])
        self.assertFalse(m['toan_van'])
        self.assertNotIn('HỢP ĐỒNG MUA BÁN PHẾ LIỆU', m['dong'])
        self.assertIn('Chữ: chỉ các dòng máy trích, KHÔNG phải toàn văn', phan_tich.chu_bang_chung(dai['muc']))
        r = phan_tich.tra_loi('x', kq, nx)
        self.assertTrue(r.startswith('PHÂN TÍCH NHIỀU TÀI LIỆU'))
        self.assertIn('\n\nNHẬN XÉT CỦA CLAUDE (đã qua bước kiểm của máy):\n' + tot + '\n\nVẤN ĐỀ CẦN CHÚ Ý', r)
        sai = 'Hợp đồng [%s] chênh 7.300.000 đ so với báo giá [%s].' % (ma_hd, ma_bg)              # tự tính con số: hai lần đều sai
        loi.clear()
        nx = phan_tich.nhan_xet('x', kq, lambda x: (loi.append(x), (sai, ''))[1])
        self.assertEqual((nx['xac_minh'], nx['lan'], len(loi)), (False, 2, 2))
        self.assertIn('Con số không có trong bằng chứng nào: 7300000', loi[1])
        r = phan_tich.tra_loi('x', kq, nx)
        self.assertNotIn('7.300.000', r)
        self.assertIn('Nhận xét của Claude không đạt bước kiểm của máy sau 2 lần nên máy không đưa ra; kết quả bên dưới do máy lập.', r)
        for tra in ('Theo file %s thì cần xem lại [%s].' % (dp.os.path.basename(dp.HD_ML), ma_hd), 'Hợp đồng còn thiếu 3 mục.'):
            nx = phan_tich.nhan_xet('x', kq, lambda x: (tra, ''))
            self.assertFalse(nx['xac_minh'], tra)                                                 # tự viết tên file; câu có số không có mã


class ChiNeuDiemCanKiemTra(_Drive):
    def test_khong_ket_luan_sai_pham_khong_tu_lam(self):
        kq = self.pt('Những vấn đề nào cần quản lý chú ý?')
        ma = {m['fid']: m['ma'] for m in kq['muc'] if m['hien_tai']}
        hd, bg = ma[F['hdAP']], ma[F['bgAP']]
        self.assertIn('điểm cần quản lý kiểm tra, có bằng chứng; máy không kết luận sai phạm, không tự làm việc gì', kq['chu'])
        self.assertIn('không kết luận ai sai phạm, vi phạm, gian lận hay cố ý', phan_tich.loi_nhan_xet('x', kq))
        tot = 'Hợp đồng [%s] ghi hàng hoá theo báo giá BG-2026-121, mà báo giá [%s] vẫn ở trạng thái Chờ duyệt: cần kiểm tra.' % (hd, bg)
        self.assertTrue(phan_tich.nhan_xet('x', kq, lambda x: (tot, ''))['xac_minh'])
        for sai in ('Hợp đồng [%s] có dấu hiệu sai phạm vì dựa trên báo giá [%s] chưa duyệt.' % (hd, bg),
                    'Em đã gửi yêu cầu bổ sung thanh toán cho hợp đồng [%s].' % hd):
            loi = []
            nx = phan_tich.nhan_xet('x', kq, lambda x: (loi.append(x), (sai, ''))[1])
            self.assertEqual((nx['xac_minh'], nx['lan']), (False, 2), sai)
            self.assertIn('Câu tự kết luận sai phạm hay nói tự làm việc gì', loi[1])
            self.assertNotIn(sai, phan_tich.tra_loi('x', kq, nx))

    def test_khong_doi_gi_trong_kho(self):
        def anh():
            ra = {}
            for goc, _ds, fs in os.walk(os.path.join(self.kho, 'Luu-tru')):
                for f in fs:
                    p = os.path.join(goc, f)
                    ra[p] = (os.path.getmtime(p), phien_ban.sha256(p))
            return ra
        truoc = anh()
        for c in ('Những vấn đề nào cần quản lý chú ý?', 'So sánh các báo giá đang có', 'Tổng hợp thay đổi giá 30 ngày qua'):
            kq = self.pt(c)
            phan_tich.nhan_xet(c, kq, lambda x: ('Cần kiểm tra [N1].', ''))
        self.assertEqual(anh(), truoc)                                                             # Drive bản kéo về, sổ phiên bản, bản chép: không đổi


class HoiTrenTrang(_Drive):
    """POST /api/ask chế độ "Hỏi tài liệu Drive": câu phân tích đi phan_tich, Claude không công cụ chỉ viết nhận xét; kho tri thức tắt thì báo tắt."""

    def setUp(self):
        super().setUp()
        dang_nhap_quan_tri(self)                  # Hỏi tài liệu Drive chỉ dành cho quản trị viên có phiên (xét ở máy chủ, test_khai_thac)
        import subprocess as sp
        self.sp = sp
        self.cu = (srv.KHO, srv.TL_DB, srv.CLAUDE, srv.AI_FILE, srv.dau_nao_nghi, dict(srv.AI), sp.run, os.environ.get('DAUNAO_TRI_THUC'))
        srv.KHO, srv.TL_DB, srv.CLAUDE = self.kho, self.db, __file__
        srv.AI_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'goi-ai.json')
        self.loi, self.cu_cli, self.tra = [], [], ''
        srv.dau_nao_nghi = lambda loi, **k: (self.loi.append((loi, k)), (self.tra, ''))[1]
        class Ok:
            stdout, stderr, returncode = 'Trả lời kiểu cũ.'.encode('utf-8'), b'', 0
        sp.run = lambda lenh, **k: (self.cu_cli.append(lenh), Ok())[1]

    def tearDown(self):
        srv.KHO, srv.TL_DB, srv.CLAUDE, srv.AI_FILE, srv.dau_nao_nghi, ai, self.sp.run, bat = self.cu
        srv.AI.clear()
        srv.AI.update(ai)
        if bat is None:
            os.environ.pop('DAUNAO_TRI_THUC', None)
        else:
            os.environ['DAUNAO_TRI_THUC'] = bat
        super().tearDown()

    def test_cau_phan_tich_tren_trang(self):
        os.environ['DAUNAO_TRI_THUC'] = '1'
        self.tra = 'Hợp đồng [N1] còn để trống ngày ký và thanh toán.'
        ma, j = post('/api/ask', {'q': 'Hợp đồng nào còn thiếu thông tin?', 'che_do': 'tai-lieu'})
        self.assertEqual(ma, 200)
        self.assertTrue(j['answer'].startswith('PHÂN TÍCH NHIỀU TÀI LIỆU GOOGLE DRIVE'), j)
        self.assertIn('NHẬN XÉT CỦA CLAUDE (đã qua bước kiểm của máy):\n' + self.tra, j['answer'])
        self.assertEqual(len(self.loi), 1)
        self.assertEqual(self.loi[0][1], {'doc_kho': False, 'het_gio': 240})                     # đầu não không công cụ, không đọc kho
        self.assertEqual(self.cu_cli, [])                                                         # không đi lối Hỏi hệ thống
        self.assertEqual((j['tri_thuc']['phan_tich']['kieu'], j['tri_thuc']['phan_tich']['day_du'], j['tri_thuc']['xac_minh']), (['hop_dong'], True, True))
        os.environ['DAUNAO_TRI_THUC'] = '0'
        self.loi.clear()
        _ma, j = post('/api/ask', {'q': 'Hợp đồng nào còn thiếu thông tin?', 'che_do': 'tai-lieu'})
        self.assertIn('Kho tri thức đang tắt', j['error'])
        self.assertEqual((self.loi, self.cu_cli), ([], []))

    def test_khong_co_claude_van_tra_ket_qua_may(self):
        os.environ['DAUNAO_TRI_THUC'] = '1'
        srv.CLAUDE = os.path.join(TMP, 'khong-co-claude.exe')
        _ma, j = post('/api/ask', {'q': 'So sánh các báo giá đang có', 'che_do': 'tai-lieu'})
        self.assertTrue(j['answer'].startswith('PHÂN TÍCH NHIỀU TÀI LIỆU'), j)
        self.assertIn('Chưa có nhận xét của Claude (chưa tìm thấy Claude CLI trên máy host); kết quả bên dưới do máy lập.', j['answer'])
        self.assertIn('SO SÁNH BÁO GIÁ (4 báo giá, 3 mặt hàng có ở từ hai báo giá; mỗi số báo giá tính một lần', j['answer'])
        self.assertEqual(self.loi, [])
