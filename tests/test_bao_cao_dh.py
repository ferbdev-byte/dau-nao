# -*- coding: utf-8 -*-
"""Báo cáo điều hành (thienkhu/dieu_hanh.py, thẻ Báo cáo điều hành): tổng quan, phê duyệt thực tế tách khỏi ngăn, vấn đề máy xác minh và nghi vấn kèm
nguồn, mâu thuẫn giữa tài liệu liên quan, nhóm theo khách hàng, dự án, biến động, không đọc lại chữ, dùng bản đã lưu, không lặp cảnh báo cũ, nhận xét
Claude chỉ khi bấm và có lưu, không có tài liệu thì chưa có dữ liệu. Drive mô phỏng của cong-cu/dien-tap-phan-tich.py cộng vài tài liệu giả lập;
không gọi Claude (hàm giả), mạng hay Google.
Chạy riêng: python van-phong/test_server.py test_bao_cao_dh"""
import http.client
import importlib.util
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import chi_muc, dieu_hanh, phien_ban  # noqa: E402

_sp = importlib.util.spec_from_file_location('dien_tap_phan_tich_dh', os.path.join(GOC, 'cong-cu', 'dien-tap-phan-tich.py'))
dp = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(dp)
F = dp.F
BO = ('Công Ty Bảo Long Scrap',)
DA = '03_DuAn'
G = {x: 'F' + x + '0' * (26 - len(x)) for x in ('bgX', 'hdX', 'scan', 'nham', 'hb2')}
THEM = {   # tài liệu giả lập thêm vào thư mục Drive thứ ba
    'bgX': ('BG_ThepViet.docx', ['BÁO GIÁ THU MUA PHẾ LIỆU', 'Số: BG-2027-001', 'Kính gửi: Công ty TNHH Thép Việt', '1. Nhôm thanh: 50.000 đ/kg',
                                 'Hiệu lực báo giá: đến hết ngày 31/12/2026']),
    'hdX': ('HD_ThepViet.docx', ['HỢP ĐỒNG MUA BÁN PHẾ LIỆU', 'Số: HĐ-2027-002', 'Ngày ký: 20/11/2026', 'Bên bán: Công ty TNHH Thép Việt Mới',
                                 'Bên mua: Công ty Bảo Long Scrap', 'Hàng hoá theo báo giá BG-2027-001', 'Nhôm thanh: 52.000 đ/kg', 'Khối lượng: 3.000 kg',
                                 'Giá trị hợp đồng: 156.000.000 đ', 'Thanh toán: chuyển khoản trong 7 ngày', 'Giao hàng: tại bãi Bảo Long Scrap']),
    'scan': ('Hop dong scan.docx', []),
    'nham': ('Bao gia thep.docx', ['HỢP ĐỒNG NGUYÊN TẮC', 'Số: HĐNT-2027-003', 'Ngày ký: 21/11/2026', 'Bên bán: Công ty TNHH Thép Việt',
                                   'Bên mua: Công ty Bảo Long Scrap', 'Giá trị hợp đồng: 10.000.000 đ', 'Khối lượng: 100 kg', 'Thanh toán: tiền mặt',
                                   'Giao hàng: tại kho']),
    'hb2': ('BienBan_HoaBinh.docx', ['BIÊN BẢN GIAO NHẬN', 'Bên giao: Công ty Phế liệu Hòa Bình', 'Khối lượng: 500 kg']),
}
NOW = dp.dt.luc(dp.NOW)


def them_tai_lieu(kho, db, luc='2026-11-21 20:00', doi=None, bo=()):
    """Ghi các tài liệu THEM (doi: {khoá: dòng mới}; bo: khoá không còn trên Drive) như một lượt kéo thư mục 03_DuAn, rồi quét sổ mục lục."""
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
        if x in bo:
            if os.path.exists(os.path.join(kho, rel)):
                os.remove(os.path.join(kho, rel))
            continue
        if doi is None or x in doi:
            dp.dt.viet_docx(os.path.join(kho, rel), (doi or {}).get(x) or dong, dp.dt.luc(luc))
        ds[G[x]] = (rel, DA + '/' + ten)
    phien_ban.ghi(kho, ds, dp.dt.luc(luc), dich=DA)
    tai_lieu.quet(kho, db)


class _BaoCaoDh(unittest.TestCase):
    def setUp(self):
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None
        self.kho, self.db = dp.dung(tempfile.mkdtemp(dir=TMP))
        them_tai_lieu(self.kho, self.db)
        chi_muc.cap_nhat(self.kho, han=60)                                  # vòng chỉ mục của máy chủ đọc chữ mỗi nội dung một lần

    def tearDown(self):
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q


class BaoCaoDhLap(_BaoCaoDh):
    def vd(self, r, kieu, muc=None, co=''):
        return [x for x in r['van_de'] if x['kieu'] == kieu and (muc is None or x['muc'] == muc) and co in x['chu']]

    def test_khong_co_tai_lieu_thi_chua_co_du_lieu(self):
        kho = tempfile.mkdtemp(dir=TMP)
        db = os.path.join(kho, 'muc-luc.db')
        tai_lieu.quet(kho, db)
        r = dieu_hanh.xem(kho, db, BO, NOW)
        self.assertTrue(r['trong'])
        self.assertEqual((r['van_de'], r['nhom'], r['bien_dong']['tong'], r['tong_quan']['tai_lieu']), ([], [], 0, 0))
        self.assertIn('CHƯA CÓ DỮ LIỆU', r['chu'])
        goi = []
        self.assertIn('loi', dieu_hanh.nhan_xet(kho, db, lambda loi: (goi.append(loi), ('x', ''))[1], BO, NOW))
        self.assertEqual(goi, [])                                           # không có gì để nhận xét: không gọi Claude

    def test_tong_quan_va_phe_duyet_thuc_te_tach_khoi_ngan(self):
        r, lai = dieu_hanh.cap_nhat(self.kho, self.db, BO, NOW)
        self.assertTrue(lai)
        tq, so = r['tong_quan'], phien_ban.doc(self.kho)['tep']
        self.assertEqual(tq['tai_lieu'], sum(1 for t in so.values() if t['ban'] and not t.get('mat')))
        for khoa in ('nhom', 'ban', 'trang_thai', 'duyet', 'cap_nhat', 'cach_loai'):
            self.assertEqual(sum(n for _x, n in tq[khoa]), tq['tai_lieu'], khoa)
        duyet = dict(tq['duyet'])
        self.assertEqual(duyet[dieu_hanh.TEN_DUYET['da_duyet']], 3)          # ba tài liệu đang nằm ở ngăn đã duyệt
        self.assertEqual(duyet[dieu_hanh.TEN_DUYET['khac_ban_duyet']], 1)
        ml = [t for g in r['nhom'] for t in g['tai_lieu'] if t['fid'] == F['bgML']][0]
        self.assertEqual((ml['chu_tt'], ml['duyet']), ('Đã xong', 'khac_ban_duyet'))      # ngăn Đã xong không phải đã duyệt
        self.assertIn('An', dict(tq['ban']))
        self.assertTrue(r['day_du'] is False and any('không đọc được chữ' in x for x in r['ly_do']))
        self.assertEqual({x['fid'] for x in r['chua_xet']}, {G['scan']})
        self.assertTrue(r['dong_bo']['xong'] and r['luc'])

    def test_van_de_xac_minh_va_nghi_van_co_nguon(self):
        r = dieu_hanh.cap_nhat(self.kho, self.db, BO, NOW)[0]
        x = self.vd(r, 'khac_ban_duyet', 'xac_minh')
        self.assertEqual([(y['nang'], y['nguon'][-1]['fid']) for y in x], [('cao', F['bgML'])])
        self.assertIn('Nhôm thanh 52.000 đ/kg → 55.000 đ/kg', x[0]['chu'])
        self.assertTrue(self.vd(r, 'hd_thieu', 'xac_minh', 'HD_HoaBinh_2026-11-21.docx'))
        self.assertTrue(self.vd(r, 'so_lieu_doi', 'xac_minh', 'BG_HoaBinh_2026-11-05.docx'))
        mt = self.vd(r, 'mau_thuan', 'xac_minh', 'BG-2027-001')
        self.assertEqual(len(mt), 1)
        self.assertEqual(mt[0]['nang'], 'cao')
        self.assertIn('Nhôm thanh: 52.000 đ/kg ở “HD_ThepViet.docx”, 50.000 đ/kg ở “BG_ThepViet.docx”', mt[0]['chu'])
        self.assertTrue(self.vd(r, 'mau_thuan', 'nghi_van', 'tên đối tác hai bên khác nhau'))
        ten = self.vd(r, 'mau_thuan', 'nghi_van', 'Tên đối tác ghi khác nhau')
        self.assertEqual(len(ten), 1)                                       # một cặp tên chỉ báo một lần
        self.assertIn('Công ty Phế liệu Hòa Bình', ten[0]['chu'])
        self.assertTrue(self.vd(r, 'bat_thuong', 'nghi_van', 'không đọc được chữ'))
        self.assertTrue(self.vd(r, 'bat_thuong', 'nghi_van', 'tiêu đề trong chữ ghi hợp đồng'))
        self.assertTrue(self.vd(r, 'bat_thuong', 'xac_minh', 'nằm ở ngăn Chờ duyệt'))
        self.assertTrue(self.vd(r, 'bat_thuong', 'xac_minh', 'đã hết hiệu lực'))
        self.assertFalse([y for y in r['van_de'] if 'Bảo Long' in y['chu'] and y['kieu'] == 'mau_thuan'])   # công ty mình không là đối tác
        so = phien_ban.doc(self.kho)['tep']
        for y in r['van_de']:
            self.assertTrue(y['nguon'] and y['luc'] and y['khoa'], y)
            for s in y['nguon']:
                self.assertTrue(s['fid'] and s['n'] and s['tong'] and s['luc'], s)
                if s['fid'] == F['luong']:
                    self.assertIsNone(s['dong'])                            # bảng lương: chỉ theo ngăn, không trích chữ
                if s['dong']:
                    v = [w for w in so[s['fid']]['ban'] if w['n'] == s['n']][0]
                    self.assertEqual(phien_ban.doc_dong(os.path.join(self.kho, v['tep']))[s['dong'] - 1][:200], s['chu'])
        self.assertEqual(r['tong_quan']['xac_minh'] + r['tong_quan']['nghi_van'], len(r['van_de']))
        self.assertEqual(r['van_de'][0]['nang'], 'cao')

    def test_nhom_theo_khach_hang_du_an(self):
        r = dieu_hanh.cap_nhat(self.kho, self.db, BO, NOW)[0]
        nhom = {g['ten']: {t['fid'] for t in g['tai_lieu']} for g in r['nhom']}
        self.assertEqual(nhom['Công ty TNHH Thép An Phát'], {F['bgAP'], F['hdAP']})
        self.assertEqual(nhom['Công ty CP Phế liệu Hòa Bình'], {F['bgHB'], F['hdHB']})
        self.assertFalse([g for g in nhom if 'Bảo Long' in g])
        hd = self.vd(r, 'hd_thieu', 'xac_minh', 'HD_HoaBinh_2026-11-21.docx')[0]
        self.assertIn('Công ty CP Phế liệu Hòa Bình', hd['nhom'])

    def test_khong_doc_lai_chu_dung_ban_da_luu_khong_lap_canh_bao_cu(self):
        r1, lai = dieu_hanh.cap_nhat(self.kho, self.db, BO, NOW)
        self.assertTrue(lai and all(x['moi'] for x in r1['van_de']))
        cu = (phien_ban.doc_dong, tai_lieu.doc_chu)

        def cam(*_a, **_k):
            raise AssertionError('báo cáo không được đọc lại chữ tài liệu')
        try:
            phien_ban.doc_dong = tai_lieu.doc_chu = cam
            r2, lai = dieu_hanh.cap_nhat(self.kho, self.db, BO, NOW + 60)
            self.assertFalse(lai)                                           # dữ liệu chưa đổi: bản đã lưu
            self.assertEqual(r2['t'], r1['t'])
            self.assertTrue(dieu_hanh.xem(self.kho, self.db, BO, NOW + 60)['luu'])
            dieu_hanh.lap(self.kho, self.db, NOW, BO)                       # lập lại cũng chỉ dùng sổ phiên bản và chỉ mục
        finally:
            phien_ban.doc_dong, tai_lieu.doc_chu = cu
        moi = list(THEM['bgX'][1])
        moi[3] = '1. Nhôm thanh: 51.000 đ/kg'
        them_tai_lieu(self.kho, self.db, '2026-11-22 08:00', doi={'bgX': moi}, bo=('scan',))
        self.assertEqual(chi_muc.cap_nhat(self.kho, han=60)['moi'], 1)      # chỉ nội dung mới được đọc
        r3, lai = dieu_hanh.cap_nhat(self.kho, self.db, BO, NOW + 3600)
        self.assertTrue(lai)
        doi = self.vd(r3, 'so_lieu_doi', co='BG_ThepViet.docx')
        self.assertTrue(doi and doi[0]['moi'])
        hd = self.vd(r3, 'hd_thieu', 'xac_minh', 'HD_HoaBinh_2026-11-21.docx')[0]
        self.assertEqual((hd['moi'], hd['tu']), (False, r1['luc']))         # cảnh báo cũ: ghi đã báo từ lúc nào, không thành mới
        self.assertFalse(self.vd(r3, 'bat_thuong', co='Hop dong scan.docx'))
        self.assertEqual((r3['tong_quan']['mat'], r3['bien_dong']['dem']['mat']), (1, 1))
        self.assertLess(r3['van_de'].index(doi[0]), r3['van_de'].index(hd))   # mới trước cũ


def goi(duong, than, h=None):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=30)
    try:
        c.request('POST', duong, body=json.dumps(than).encode('utf-8'),
                  headers=dict({'Content-Type': 'application/json', 'X-DauNao': '1'}, **(PHIEN if h is None else h)))
        r = c.getresponse()
        return r.status, json.loads(r.read().decode('utf-8'))
    finally:
        c.close()


class BaoCaoDhTrang(_BaoCaoDh):
    """Thẻ Báo cáo điều hành trên trang quản trị: chỉ quản trị viên, bản máy lập không gọi Claude, nhận xét AI chỉ khi bấm và có lưu."""

    def setUp(self):
        super().setUp()
        self.cu = (srv.KHO, srv.TL_DB, srv.CLAUDE, srv.AI_FILE, srv.dau_nao_nghi, dict(srv.AI), os.environ.get('DAUNAO_TRI_THUC'))
        srv.KHO, srv.TL_DB, srv.CLAUDE = self.kho, self.db, __file__
        srv.AI_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'goi-ai.json')
        self.loi, self.tra = [], ''
        srv.dau_nao_nghi = lambda loi, **k: (self.loi.append(loi), (self.tra, ''))[1]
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

    def test_bao_cao_chi_quan_tri_chi_doc_khong_goi_claude(self):
        for viec in ('dieu_hanh', 'nhan_xet_dh'):
            self.assertEqual(goi('/api/tai-lieu', {'viec': viec}, {})[0], 401, viec)      # không phiên quản trị: không xem được
        def anh():
            ra = []
            for g, _d, ds in os.walk(os.path.join(self.kho, 'Luu-tru')):
                for x in ds:
                    with open(os.path.join(g, x), 'rb') as f:
                        ra.append((os.path.join(g, x), hashlib.sha256(f.read()).hexdigest()))
            return sorted(ra)
        truoc = anh()
        j = self.api('dieu_hanh')
        self.assertFalse(j['trong'])
        self.assertTrue(j['van_de'] and j['luc'] and j['dong_bo']['xong'] and j['tong_quan']['tai_lieu'])
        self.assertIsNone(j['nhan_xet'])
        self.assertEqual(self.loi, [])
        self.assertEqual(anh(), truoc)                                      # xem báo cáo không ghi gì
        os.environ['DAUNAO_TRI_THUC'] = '0'
        for viec in ('dieu_hanh', 'nhan_xet_dh'):
            self.assertIn('Kho tri thức đang tắt', self.api(viec)['error'])

    def test_nhan_xet_ai_qua_buoc_kiem_va_luu_theo_du_lieu(self):
        self.tra = 'Báo giá [N1] có phiên bản mới nhất khác bản đã duyệt [N2], cần kiểm trước khi dùng.'
        j = self.api('nhan_xet_dh')
        self.assertTrue(j['xac_minh'], j)
        self.assertEqual((j['tra_loi'], j['luu'], len(self.loi)), (self.tra, False, 1))
        self.assertIn('Viết nhận xét điều hành', self.loi[0])
        self.assertIn('=== BẰNG CHỨNG ===', self.loi[0])
        j = self.api('nhan_xet_dh')
        self.assertEqual((j['tra_loi'], j['luu'], len(self.loi)), (self.tra, True, 1))     # dữ liệu chưa đổi: bản đã lưu, không gọi lại
        self.assertEqual(self.api('dieu_hanh')['nhan_xet']['tra_loi'], self.tra)

    def test_nhan_xet_ai_khong_dat_thi_khong_dua_ra(self):
        self.tra = 'Tổng giá trị là 9.999.999 đ [N1].'
        j = self.api('nhan_xet_dh')
        self.assertEqual((j['xac_minh'], j['lan'], j['tra_loi']), (False, 2, ''))
        self.assertNotIn('9.999.999', json.dumps(j, ensure_ascii=False))

    def test_giao_dien_co_the_bao_cao_dieu_hanh(self):
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            t = f.read()
        for x in ('id="the-bcdh"', 'id="bcdh"', 'Báo cáo điều hành', 'data-dh-loc="nghi_van"', 'function renderDh', "viec:'dieu_hanh'", "viec:'nhan_xet_dh'"):
            self.assertIn(x, t)
