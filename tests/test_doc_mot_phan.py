# -*- coding: utf-8 -*-
"""Tài liệu máy chủ chỉ đọc một phần (PDF scan dài hơn số trang OCR đọc, OCR quá giờ phải đọc lại 3 trang, Word quá dài): nhãn "Chỉ đọc một phần"
đi theo chỉ mục, báo cáo điều hành, phân tích nhiều tài liệu, bằng chứng đưa Claude và trang AI tài liệu; không kết luận hợp đồng thiếu thông tin
dựa trên phần chưa đọc. Drive mô phỏng như test_bao_cao_dh; OCR giả (không nạp mô hình); không gọi Claude, mạng hay Google.
Chạy riêng: python van-phong/test_server.py test_doc_mot_phan"""
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import chi_muc, dieu_hanh, khai_thac, ocr, phan_tich, phien_ban, tri_thuc  # noqa: E402
from test_bao_cao_dh import BO, dp  # noqa: E402  (Drive mô phỏng dùng chung)

# Chữ OCR đọc được ở 10 trang đầu của bản scan: có số, ngày, hai bên; giá, khối lượng, thanh toán, giao hàng nằm ở các trang sau.
HD = ['HỢP ĐỒNG MUA BÁN PHẾ LIỆU', 'Số: HD-2027-077', 'Ngày ký: 22/11/2026', 'Bên bán: Công ty TNHH Thép Nam Phong', 'Bên mua: Công ty Bảo Long Scrap']
FID = 'Fscan' + '0' * 22
LUC, XEM = dp.dt.luc('2026-11-22 10:00'), dp.dt.luc('2026-11-22 12:00')


def pdf_trang(p, n):
    """PDF thật, n trang trắng: không có lớp chữ, như bản scan."""
    import pypdf
    w = pypdf.PdfWriter()
    for _ in range(n):
        w.add_blank_page(595, 842)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        w.write(f)


class DocMotPhan(unittest.TestCase):
    MAU = None      # (gốc, kho, sổ mục lục) Drive mô phỏng dựng một lần; mỗi kiểm thử chép ra một kho riêng (dựng lại mỗi lần chậm)

    def setUp(self):
        try:
            import pypdf  # noqa: F401
        except ImportError:
            self.skipTest('máy không có pypdf')
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None
        if DocMotPhan.MAU is None:
            goc = tempfile.mkdtemp(dir=TMP)
            DocMotPhan.MAU = (goc,) + tuple(dp.dung(goc))
        goc, kho, db = DocMotPhan.MAU
        rieng = tempfile.mkdtemp(dir=TMP)
        shutil.copytree(goc, rieng, dirs_exist_ok=True)
        self.kho, self.db = os.path.join(rieng, os.path.relpath(kho, goc)), os.path.join(rieng, os.path.relpath(db, goc))
        cu = ocr.doc_kem
        self.addCleanup(lambda: setattr(ocr, 'doc_kem', cu))
        self.da = 99                                          # OCR giả đọc được mọi trang được xin; 3: như quá giờ phải đọc lại 3 trang đầu
        ocr.doc_kem = lambda p, trang=3: ('\n'.join(HD), min(trang, self.da))

    def tearDown(self):
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q

    def nap(self, so_trang):
        rel = dp.lam('Binh', '1_DangLam', 'HD_Scan.pdf')
        pdf_trang(os.path.join(self.kho, rel), so_trang)
        phien_ban.ghi(self.kho, {FID: (rel, dp._drive(rel))}, LUC)
        tai_lieu.quet(self.kho, self.db)
        chi_muc.cap_nhat(self.kho, han=60)

    def vd(self, r, kieu):
        return [x for x in r['van_de'] if x['kieu'] == kieu and 'HD_Scan' in x['chu']]

    def test_bo_doc_bao_dung_phan_da_doc(self):
        p = os.path.join(self.kho, 'x', 'a.pdf')
        for n, da, mp in ((23, 99, 'Chỉ đọc một phần: %d/23 trang (bản scan)' % ocr.TRANG_PDF), (ocr.TRANG_PDF, 99, ''),
                          (23, 3, 'Chỉ đọc một phần: 3/23 trang (bản scan)'), (8, 3, 'Chỉ đọc một phần: 3/8 trang (bản scan)')):
            self.da = da
            pdf_trang(p, n)
            chu, mp2 = tai_lieu.doc_chu_kem(p)
            self.assertEqual((chu.splitlines()[0], mp2), (HD[0], mp), (n, da))
            self.assertEqual(phien_ban.doc_dong_kem(p), (HD, mp))
            self.assertEqual(tai_lieu.doc_chu(p), chu)
        w = os.path.join(self.kho, 'x', 'dai.docx')
        dp.dt.viet_docx(w, ['Điều %d. Nội dung' % i for i in range(1, 451)], LUC)
        dong, mp = phien_ban.doc_dong_kem(w)
        self.assertEqual((len(dong), mp), (phien_ban.TOI_DA_DONG, 'Chỉ đọc một phần: %d/450 đoạn đầu' % phien_ban.TOI_DA_DONG))
        self.assertEqual(phien_ban.doc_dong(w), dong)

    def test_hop_dong_doc_mot_phan_khong_bi_ket_luan_thieu(self):
        self.nap(23)
        mp = 'Chỉ đọc một phần: %d/23 trang (bản scan)' % ocr.TRANG_PDF
        r = dieu_hanh.xem(self.kho, self.db, BO, XEM)
        self.assertEqual(self.vd(r, 'hd_thieu'), [])
        x = self.vd(r, 'doc_mot_phan')
        self.assertEqual(len(x), 1, r['van_de'])
        self.assertIn(mp, x[0]['chu'])
        self.assertIn('chưa kết luận hợp đồng thiếu hay đủ thông tin', x[0]['chu'])
        self.assertEqual(x[0]['ten_kieu'], 'Chỉ đọc một phần, chưa kết luận')
        self.assertIn(mp + ', chưa kết luận thiếu hay đủ', [y['chu_ly_do'] for y in r['chua_xet'] if y['fid'] == FID])
        kq = phan_tich.phan_tich(self.kho, self.db, 'Hợp đồng nào còn thiếu thông tin?', now=XEM)
        self.assertEqual([v for v in kq['van_de'] if 'HD_Scan' in v['chu']], [])
        self.assertIn('doc_mot_phan', [c[2] for c in kq['chua_xet'] if c[0] == 'HD_Scan.pdf'])
        self.assertIn('HD_Scan.pdf', kq['chu'])
        self.assertIn(mp + ' nên chưa kết luận thiếu hay đủ', kq['chu'])

    def test_doc_du_thi_van_ket_luan_thieu_nhu_cu(self):
        self.nap(ocr.TRANG_PDF)                                    # đọc hết các trang: thiếu giá, khối lượng... là kết luận được
        r = dieu_hanh.xem(self.kho, self.db, BO, XEM)
        self.assertEqual(len(self.vd(r, 'hd_thieu')), 1, r['van_de'])
        self.assertEqual(self.vd(r, 'doc_mot_phan'), [])

    def test_ocr_qua_gio_doc_lai_3_trang_cung_la_doc_mot_phan(self):
        self.da = 3
        self.nap(ocr.TRANG_PDF)
        r = dieu_hanh.xem(self.kho, self.db, BO, XEM)
        self.assertEqual(self.vd(r, 'hd_thieu'), [])
        self.assertIn('Chỉ đọc một phần: 3/%d trang (bản scan)' % ocr.TRANG_PDF, self.vd(r, 'doc_mot_phan')[0]['chu'])

    def test_nhan_tren_trang_va_trong_bang_chung_dua_claude(self):
        self.nap(23)
        mp = 'Chỉ đọc một phần: %d/23 trang (bản scan)' % ocr.TRANG_PDF
        x = next(d for d in khai_thac.danh_muc(self.kho, self.db)['ds'] if d['fid'] == FID)
        self.assertEqual(x['mot_phan'], mp)
        self.assertEqual(khai_thac.lich_su(self.kho, self.db, FID)['ban'][0]['mot_phan'], mp)
        muc = tri_thuc.bang_chung(self.kho, self.db, 'Hợp đồng HD-2027-077 với Thép Nam Phong')
        m = next(m for m in muc if m['fid'] == FID)
        self.assertEqual(m['mot_phan'], mp)
        self.assertIn(mp + '. Máy chủ chưa đọc phần còn lại: không kết luận tài liệu này thiếu thông tin dựa trên phần chưa đọc.', tri_thuc.chu_bang_chung(muc))
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            t = f.read()
        for y in ('id="ai-mat"', 'Chỉ tài liệu không còn trên Drive', "'ai-mp'", 'chưa kết luận thiếu thông tin từ phần chưa đọc'):
            self.assertIn(y, t)

    def test_loc_tai_lieu_khong_con_tren_drive(self):
        self.nap(ocr.TRANG_PDF)
        so = phien_ban.doc(self.kho)
        so['tep'][FID]['mat'] = int(dp.dt.luc('2026-11-23 08:00'))          # nhân sự xoá hay chuyển tệp khỏi bàn: lượt kéo không còn thấy
        phien_ban._ghi_so(self.kho, so)
        x = next(d for d in khai_thac.danh_muc(self.kho, self.db)['ds'] if d['fid'] == FID)
        self.assertEqual((x['trang_thai'], bool(x['mat'])), ('mat', True))
        self.assertTrue(khai_thac.lich_su(self.kho, self.db, FID)['ban'][0]['con_ban'])   # máy chủ còn giữ bản: lấy ra được
