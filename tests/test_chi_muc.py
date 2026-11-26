# -*- coding: utf-8 -*-
"""Chỉ mục tri thức (thienkhu/chi_muc.py): loại tài liệu theo tiêu đề (xác minh) hay theo tên (suy luận), số hiệu, khách hàng, dự án, quan hệ giữa
tài liệu kèm dòng bằng chứng và mức xác minh, cập nhật theo nội dung, Excel đọc được số khi không có markitdown, câu hỏi tài liệu liên quan trên trang
AI tài liệu. Drive mô phỏng của cong-cu/dien-tap-phan-tich.py cộng vài tài liệu giả lập; không gọi Claude (hàm giả), mạng hay Google.
Chạy riêng: python van-phong/test_server.py test_chi_muc"""
import http.client
import importlib.util
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import chi_muc, phien_ban  # noqa: E402

_sp = importlib.util.spec_from_file_location('dien_tap_phan_tich_cm', os.path.join(GOC, 'cong-cu', 'dien-tap-phan-tich.py'))
dp = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(dp)
F = dp.F
BO = ('Công Ty Bảo Long Scrap',)
DA = '03_DuAn'
G = {x: 'F' + x + '0' * (26 - len(x)) for x in ('da1', 'da2', 'da3', 'hs', 'ten')}
THEM = {   # tài liệu giả lập thêm vào thư mục Drive thứ ba
    'da1': ('BaoCao_TienDo_LongAn.docx', ['BÁO CÁO TIẾN ĐỘ THI CÔNG', 'Dự án: Nhà xưởng Long An', 'Kính gửi: Công ty Phế liệu Hòa Bình',
                                          'Kèm hồ sơ HS-LA-2026-07', 'Căn cứ Nghị định 123/2020/NĐ-CP ngày 19/10/2020',
                                          'Công ty sẽ thanh toán trong 30 ngày', 'Bên mua: Công ty Bảo Long Scrap']),
    'da2': ('BienBan_NghiemThu.docx', ['BIÊN BẢN NGHIỆM THU', 'Công trình: Nhà xưởng Long An', 'Căn cứ Nghị định 123/2020/NĐ-CP',
                                       'Đại diện: Công ty Bảo Long Scrap']),
    'da3': ('BG_SuaChua_GD2.docx', ['BÁO GIÁ SỬA CHỮA', 'Dự án: Nhà xưởng Long An giai đoạn 2', 'Ngày 12/11/2026']),
    'hs': ('HoSo_DuThau.docx', ['HỒ SƠ DỰ THẦU', 'Mã hồ sơ: HS-LA-2026-07', 'Gói thầu: Cải tạo kho Bình Dương']),
    'ten': ('Hop dong thue kho.docx', ['Hai bên thống nhất các điều khoản dưới đây', 'Giá thuê: 15.000.000 đ/tháng']),
}


def them_tai_lieu(kho, db, luc='2026-11-22 08:00', doi=None, khac_byte=False):
    """Ghi các tài liệu THEM (doi: {khoá: dòng mới}) như một lượt kéo thư mục 03_DuAn, rồi quét sổ mục lục. khac_byte: file khác byte, cùng chữ."""
    so_p = os.path.join(kho, dp.G, '_so.json')
    with open(so_p, encoding='utf-8') as f:
        so = json.load(f)
    if DA not in [x['dich'] for x in so['nguon']]:
        so['nguon'].append({'ten': 'Cong ty/' + DA, 'duong': 'Cong ty/' + DA, 'noi': 'toi', 'dich': DA})
        with open(so_p, 'w', encoding='utf-8') as f:
            json.dump(so, f)
    ds = {}
    for x, (ten, dong) in THEM.items():
        rel = os.path.join(dp.G, DA, ten)
        if doi is None or x in doi:
            dp.dt.viet_docx(os.path.join(kho, rel), (doi or {}).get(x) or dong, dp.dt.luc(luc), them=khac_byte)
        ds[G[x]] = (rel, DA + '/' + ten)
    phien_ban.ghi(kho, ds, dp.dt.luc(luc), dich=DA)
    tai_lieu.quet(kho, db)


def xlsx(p, chu, hang):
    """File Excel tối giản: chu là sharedStrings, hang là các hàng [(kiểu ô, giá trị)]."""
    ss = ''.join('<si><t>%s</t></si>' % x for x in chu)
    o = {'s': '<c r="A1" t="s"><v>%s</v></c>', 'n': '<c r="A1"><v>%s</v></c>', 'i': '<c r="A1" t="inlineStr"><is><t>%s</t></is></c>'}
    rows = ''.join('<row r="%d">%s</row>' % (i + 1, ''.join(o[k] % v for k, v in h)) for i, h in enumerate(hang))
    with zipfile.ZipFile(p, 'w') as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr('xl/sharedStrings.xml', '<?xml version="1.0"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">%s</sst>' % ss)
        z.writestr('xl/worksheets/sheet1.xml', '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   '<sheetData>%s</sheetData></worksheet>' % rows)


class _ChiMuc(unittest.TestCase):
    def setUp(self):
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None

    def tearDown(self):
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q


class ChiMucRut(_ChiMuc):
    def setUp(self):
        super().setUp()
        self.kho, self.db = dp.dung(tempfile.mkdtemp(dir=TMP))
        them_tai_lieu(self.kho, self.db)
        self.moi = chi_muc.cap_nhat(self.kho, han=60)                       # vòng sổ mục lục của máy chủ dựng chỉ mục
        self.ds = chi_muc.tai_lieu_doc(self.kho, self.db, bo=BO)
        self.theo = {d['fid']: d for d in self.ds}

    def test_loai_tai_lieu_xac_minh_theo_tieu_de_suy_luan_theo_ten(self):
        for ma, loai, nhom in ((F['bc10'], 'Báo cáo', 'Báo cáo'), (F['luong'], 'Bảng lương', 'Khác'), (F['hdAP'], 'Hợp đồng', 'Hợp đồng'),
                               (F['bgAP'], 'Báo giá', 'Báo giá'), (G['hs'], 'Hồ sơ', 'Hồ sơ'), (G['da2'], 'Biên bản', 'Khác'), (G['da1'], 'Báo cáo', 'Báo cáo')):
            r = self.theo[ma]['loai']
            self.assertEqual((r['loai'], r['nhom'], r['theo'], r['muc'], r['dong']), (loai, nhom, 'noi_dung', 'xac_minh', 1), ma)
        self.assertIn('máy xác minh theo tiêu đề, dòng 1: “BÁO CÁO SẢN LƯỢNG THÁNG 10/2026”', chi_muc.chu_loai(self.theo[F['bc10']]['loai']))
        r = self.theo[G['ten']]['loai']                                         # không có tiêu đề: chỉ đoán theo tên file, ghi là suy luận
        self.assertEqual((r['loai'], r['nhom'], r['theo'], r['muc']), ('Hợp đồng', 'Hợp đồng', 'ten', 'suy_luan'))
        self.assertIn('CHƯA xác minh', chi_muc.chu_loai(r))
        self.assertEqual(chi_muc.phan_loai('Hồ sơ nhân sự', {'loai': 'Hợp đồng', 'dong': 1, 'chu': 'HỢP ĐỒNG'})['loai'], 'Hồ sơ nhân sự')   # dấu nhạy cảm thắng
        self.assertEqual(chi_muc.phan_loai('Báo giá', {'loai': 'Hợp đồng', 'dong': 1, 'chu': 'x'}, tay=True)['theo'], 'tay')           # người xếp tay

    def test_quan_he_xac_minh_va_suy_luan_tach_rieng(self):
        qh = chi_muc.quan_he(self.ds)
        co = {(frozenset((r['a'], r['b'])), r['kieu'], r['muc']) for r in qh}
        for a, b, kieu, muc in ((F['hdAP'], F['bgAP'], 'ma', 'xac_minh'), (F['hdAP'], F['bgAP'], 'to_chuc', 'xac_minh'),
                                (F['bgHB'], F['hdHB'], 'to_chuc', 'xac_minh'), (F['bgML'], F['hdML'], 'to_chuc', 'xac_minh'),
                                (G['da1'], G['da2'], 'du_an', 'xac_minh'), (G['da1'], G['hs'], 'ma', 'xac_minh'),
                                (G['da1'], G['da3'], 'du_an', 'suy_luan'), (G['da2'], G['da3'], 'du_an', 'suy_luan'),
                                (G['da1'], F['bgHB'], 'to_chuc', 'suy_luan'), (G['da1'], F['hdHB'], 'to_chuc', 'suy_luan')):
            self.assertIn((frozenset((a, b)), kieu, muc), co, (a, b, kieu, muc))
        dan = {(r['dan'], r['goc']) for r in qh if r['dan']}
        self.assertIn((F['hdAP'], F['bgAP']), dan)                               # hợp đồng dẫn số hiệu của báo giá
        self.assertIn((G['da1'], G['hs']), dan)                                  # báo cáo dẫn mã hồ sơ
        cap = {frozenset((r['a'], r['b'])) for r in qh}
        for a, b in ((F['hdAP'], F['hdML']), (F['hdML'], F['hdHB']), (G['da1'], F['hdAP']), (F['bgAP'], F['bgHB']), (G['da2'], G['hs'])):
            self.assertNotIn(frozenset((a, b)), cap, (a, b))                     # chỉ chung bên mua là công ty mình, chung nghị định: không phải quan hệ
        for r in qh:
            for x in (r['x'], r['y']):
                self.assertNotIn('bao long', chi_muc._cum(x['gia_tri']))
                self.assertNotIn('NĐ-CP', x['gia_tri'])
                self.assertNotIn('thanh toán', x['gia_tri'])
            d = self.theo[r['a']]                                                # dòng bằng chứng đúng là dòng trong phiên bản đó
            ban = [v for v in phien_ban.doc(self.kho)['tep'][r['a']]['ban'] if v['sha'] == d['sha']][0]
            self.assertEqual(phien_ban.doc_dong(os.path.join(self.kho, ban['tep']))[r['x']['dong'] - 1][:200], r['x']['chu'])
        self.assertFalse([r for r in chi_muc.quan_he(self.ds) if r['muc'] == 'xac_minh' and r['kieu'] == 'to_chuc'
                          and frozenset((r['a'], r['b'])) == frozenset((G['da1'], F['bgHB']))])     # khác loại hình: chỉ suy luận
        lq = chi_muc.lien_quan(self.kho, self.db, F['hdAP'], bo=BO)
        self.assertEqual({x['fid'] for x in lq['lien_quan']}, {F['bgAP']})
        self.assertTrue(any('tài liệu này dẫn số hiệu BG-2026-121, là số hiệu của “BG_AnPhat_2026-11-14.docx” (máy xác minh)' in x['chu']
                            for x in lq['lien_quan']), lq['lien_quan'])
        self.assertIn('Không có tài liệu này', chi_muc.lien_quan(self.kho, self.db, 'K' * 25)['loi'])

    def test_cap_nhat_chi_doc_noi_dung_moi_hay_doi(self):
        p = os.path.join(phien_ban.goc(self.kho), chi_muc.TEP)
        self.assertTrue(os.path.isfile(p))
        self.assertEqual(self.moi, {'moi': len(chi_muc.doc(self.kho)['ban']), 'con': 0})
        self.assertEqual(chi_muc.cap_nhat(self.kho, han=60), {'moi': 0, 'con': 0})              # đã đọc hết: lượt sau không đọc lại gì
        them_tai_lieu(self.kho, self.db, '2026-11-23 08:00', doi={'da2': THEM['da2'][1]}, khac_byte=True)   # lưu lại, chữ không đổi: phiên bản mới, không đọc lại
        self.assertEqual(phien_ban.doc(self.kho)['tep'][G['da2']]['ban'][-1]['n'], 2)
        self.assertEqual(chi_muc.cap_nhat(self.kho, han=60)['moi'], 0)
        them_tai_lieu(self.kho, self.db, '2026-11-23 09:00', doi={'da3': ['BÁO GIÁ SỬA CHỮA', 'Dự án: Nhà xưởng Long An giai đoạn 3']})
        self.assertEqual(chi_muc.cap_nhat(self.kho, han=60), {'moi': 1, 'con': 0})               # chỉ đọc phiên bản có chữ mới
        x = [t for t in chi_muc.tai_lieu_doc(self.kho, self.db, bo=BO) if t['fid'] == G['da3']][0]
        self.assertEqual((x['n'], x['the'][0]['gia_tri']), (2, 'Dự án Nhà xưởng Long An giai đoạn 3'))
        cu = chi_muc.LUAT
        try:
            chi_muc.LUAT = cu + 1                                                               # đổi luật rút: đọc lại mọi nội dung một lần
            self.assertEqual(chi_muc.cap_nhat(self.kho, han=60)['moi'], len(chi_muc.doc(self.kho)['ban']))
        finally:
            chi_muc.LUAT = cu

    def test_tai_lieu_lien_quan_may_lap_va_tai_lieu_uu_tien(self):
        r = chi_muc.tim(self.kho, self.db, 'Tài liệu nào liên quan tới BG-2026-121?', bo=BO)
        self.assertEqual({(x['fid'], x['muc']) for x in r['dong']}, {(F['bgAP'], 'xac_minh'), (F['hdAP'], 'xac_minh')})
        self.assertIn('[L2] dẫn số hiệu BG-2026-121, là số hiệu của [L1] (máy xác minh)', r['chu'])
        r = chi_muc.tim(self.kho, self.db, 'Những tài liệu nào liên quan đến dự án Nhà xưởng Long An?', bo=BO)
        muc = {x['fid']: x['muc'] for x in r['dong']}
        self.assertEqual(muc, {G['da1']: 'xac_minh', G['da2']: 'xac_minh', G['hs']: 'xac_minh', G['da3']: 'suy_luan'})
        self.assertIn('Máy suy luận, CHƯA xác minh: chỉ khớp một phần tên', r['chu'])
        self.assertIn('Nối với các tài liệu trên bằng số hiệu (máy xác minh)', r['chu'])
        r = chi_muc.tim(self.kho, self.db, 'Hồ sơ của khách hàng Minh Long gồm những gì?', bo=BO)
        self.assertEqual({x['fid'] for x in r['dong']}, {F['bgML'], F['bgMLduyet'], F['hdML']})
        self.assertIn('câu hỏi ghi tên rút gọn “minh long”', r['chu'])
        for q in ('Báo giá An Phát giá nhôm bao nhiêu?', 'Tài liệu nào liên quan tới Vũ Trụ Xanh?', 'Tài liệu nào liên quan tới công ty mình?'):
            self.assertIsNone(chi_muc.tim(self.kho, self.db, q, bo=BO), q)
        self.assertEqual(chi_muc.ho_lien(self.kho, self.db, 'Hợp đồng HĐ-2026-027 có đúng giá theo báo giá không?', bo=BO), [F['hdAP'], F['bgAP']])
        self.assertEqual(chi_muc.ho_lien(self.kho, self.db, 'Thời tiết hôm nay thế nào?', bo=BO), [])
        tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}                                    # bàn: chỉ tài liệu được đọc, xét trước khi đọc chữ
        tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']
        binh = {d['fid'] for d in chi_muc.tai_lieu_doc(self.kho, self.db, 'Binh', BO)}
        self.assertLess(binh, set(self.theo))
        self.assertNotIn(F['luong'], binh)

    def test_excel_khong_co_markitdown_van_giu_so_va_hang(self):
        p = os.path.join(tempfile.mkdtemp(dir=TMP), 'bao-gia.xlsx')
        xlsx(p, ['BÁO GIÁ THU MUA', 'Nhôm thanh', 'Số: BG-2027-005'], [[('s', 0)], [('s', 2)], [('s', 1), ('n', 53000), ('i', 'đ/kg')]])
        cu = list(tai_lieu._MID)
        try:
            tai_lieu._MID[:] = [None]
            chu = tai_lieu.doc_chu(p)
        finally:
            tai_lieu._MID[:] = cu
        self.assertEqual(chu.splitlines(), ['BÁO GIÁ THU MUA', 'Số: BG-2027-005', 'Nhôm thanh | 53000 | đ/kg'])
        r = chi_muc.rut(chu.splitlines())
        self.assertEqual((r['loai']['loai'], r['the'][0]['gia_tri'], r['the'][0]['vai']), ('Báo giá', 'BG-2027-005', 'cua'))


def goi(duong, than):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=30)
    try:
        c.request('POST', duong, body=json.dumps(than).encode('utf-8'), headers=dict({'Content-Type': 'application/json', 'X-DauNao': '1'}, **PHIEN))
        r = c.getresponse()
        return r.status, json.loads(r.read().decode('utf-8'))
    finally:
        c.close()


class ChiMucTrenTrang(_ChiMuc):
    """Trang AI tài liệu: câu hỏi tài liệu liên quan, liên hệ của một tài liệu, thống kê chỉ mục, bằng chứng có loại và liên hệ; chỉ quản trị viên."""

    def setUp(self):
        super().setUp()
        self.kho, self.db = dp.dung(tempfile.mkdtemp(dir=TMP))
        self.cu = (srv.KHO, srv.TL_DB, srv.CLAUDE, srv.AI_FILE, srv.dau_nao_nghi, dict(srv.AI), os.environ.get('DAUNAO_TRI_THUC'))
        srv.KHO, srv.TL_DB, srv.CLAUDE = self.kho, self.db, __file__
        srv.AI_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'goi-ai.json')
        self.loi = []
        srv.dau_nao_nghi = lambda loi, **k: (self.loi.append(loi), ('', ''))[1]
        os.environ['DAUNAO_TRI_THUC'] = '1'
        dang_nhap_quan_tri(self)

    def tearDown(self):
        srv.KHO, srv.TL_DB, srv.CLAUDE, srv.AI_FILE, srv.dau_nao_nghi, ai, bat = self.cu
        srv.AI.clear()
        srv.AI.update(ai)
        if bat is None:
            os.environ.pop('DAUNAO_TRI_THUC', None)
        else:
            os.environ['DAUNAO_TRI_THUC'] = bat
        super().tearDown()

    def api(self, viec, **than):
        ma, j = goi('/api/tai-lieu', dict(than, viec=viec))
        self.assertEqual(ma, 200, j)
        return j

    def test_hoi_tai_lieu_lien_quan_may_lap_khong_goi_claude(self):
        j = self.api('hoi', q='Tài liệu nào liên quan tới BG-2026-121?')
        self.assertEqual({x['fid'] for x in j['tri_thuc']['liet_ke']}, {F['bgAP'], F['hdAP']})
        self.assertIn('không qua Claude', j['answer'])
        self.assertEqual(self.loi, [])

    def test_bang_chung_co_tai_lieu_noi_bang_so_hieu_loai_va_lien_he(self):
        self.api('hoi', q='Hợp đồng HĐ-2026-027 có đúng giá theo báo giá không?')
        self.assertTrue(self.loi)
        loi = self.loi[0]
        self.assertIn(F['hdAP'], loi)
        self.assertIn(F['bgAP'], loi)                                                           # báo giá được hợp đồng dẫn số hiệu: vào bằng chứng
        self.assertIn('Loại tài liệu: Hợp đồng (máy xác minh theo tiêu đề, dòng 1: “HỢP ĐỒNG MUA BÁN PHẾ LIỆU”)', loi)
        self.assertRegex(loi, r'- \[N\d+\] dẫn số hiệu BG-2026-121, là số hiệu của \[N\d+\] \(máy xác minh\)')
        self.assertIn('7. Loại tài liệu và liên hệ giữa các tài liệu', loi)
        self.assertNotIn(F['luong'], loi)

    def test_lien_quan_chi_muc_danh_muc_chi_doc(self):
        def anh():
            ra = []
            for g, _d, ds in os.walk(os.path.join(self.kho, 'Luu-tru')):
                for x in ds:
                    if x != chi_muc.TEP:
                        with open(os.path.join(g, x), 'rb') as f:
                            ra.append((os.path.join(g, x), hashlib.sha256(f.read()).hexdigest()))
            return sorted(ra)
        truoc = anh()
        j = self.api('lien_quan', fid=F['hdAP'])
        self.assertTrue(j['chu_loai'].startswith('Hợp đồng (máy xác minh theo tiêu đề'))
        self.assertEqual({(x['fid'], x['muc']) for x in j['lien_quan']}, {(F['bgAP'], 'xac_minh')})
        self.assertIn('Không có tài liệu này', self.api('lien_quan', fid='K' * 25)['error'])
        j = self.api('chi_muc')
        self.assertEqual((j['tai_lieu'], j['nhom']['Báo cáo'], j['suy_luan']), (10, 2, 0))
        self.assertGreaterEqual(j['xac_minh'], 4)
        theo = {x['fid']: x for x in self.api('danh_muc')['ds']}
        self.assertEqual((theo[F['bc10']]['loai'], theo[F['bc10']]['nhom'], theo[F['bc10']]['loai_muc']), ('Báo cáo (xác minh theo tiêu đề)', 'Báo cáo', 'xac_minh'))
        self.assertEqual(anh(), truoc)                                                          # chỉ ghi chỉ mục, không đổi bản Drive nào
        os.environ['DAUNAO_TRI_THUC'] = '0'
        for viec in ('lien_quan', 'chi_muc'):
            self.assertIn('Kho tri thức đang tắt', self.api(viec, fid=F['hdAP'])['error'])
        self.assertEqual(self.loi, [])


class ChiMucGhiAnToan(unittest.TestCase):
    """Sổ trong kho phiên bản (chỉ mục, phân tích quyết định, sổ phiên bản, điều hành) là tệp quan trọng: ghi có .bak, đọc hỏng thì lấy .bak,
    không để tệp tạm cạnh sổ (B22 T002)."""

    def test_so_hong_thi_lay_ban_du_phong(self):
        from thienkhu import dieu_hanh, quyet_dinh
        kho = tempfile.mkdtemp(prefix='cm-gat-', dir=TMP)
        dh = dieu_hanh._p(kho, 'thu.json')
        for ghi, doc, p, a, b in (
                (chi_muc._ghi, chi_muc.doc, chi_muc._p(kho), {'v': 1, 'ban': {'a': 1}}, {'v': 1, 'ban': {'b': 2}}),
                (quyet_dinh._ghi, quyet_dinh.doc, quyet_dinh._p(kho), {'v': 1, 'ds': [1]}, {'v': 1, 'ds': [2]}),
                (phien_ban._ghi_so, phien_ban.doc, os.path.join(phien_ban.goc(kho), phien_ban.SO), {'v': 1, 'tep': {'a': 1}}, {'v': 1, 'tep': {}}),
                (lambda k, j: dieu_hanh._ghi(dh, j), lambda k: dieu_hanh._doc(dh), dh, {'x': 1}, {'x': 2})):
            ghi(kho, a)
            ghi(kho, b)
            with open(p + '.bak', 'rb') as f:
                self.assertEqual(json.loads(f.read()), a, p)
            with open(p, 'wb') as f:
                f.write(b'{"v": 1, "ban')                                    # ghi dở mang tên thật (như trước B22 khi mất điện)
            self.assertEqual(doc(kho), a, p)
            self.assertEqual(len([t for t in os.listdir(os.path.dirname(p)) if t.startswith(os.path.basename(p) + '.hong-')]), 1, p)
        self.assertEqual([t for t in os.listdir(phien_ban.goc(kho)) if t.endswith(('.tmp', '.tam'))], [])
