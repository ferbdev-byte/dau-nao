# -*- coding: utf-8 -*-
"""Hỗ trợ ra quyết định (thienkhu/quyet_dinh.py, trong thẻ Báo cáo điều hành): phân tích sâu một vấn đề khi quản trị viên bấm, dữ kiện có mã tách
khỏi nhận định của AI, 2 đến 3 phương án hay không đủ cơ sở, không tự đặt số liệu hay chi phí, bằng chứng có File ID, phiên bản, nội dung, lưu theo
dữ liệu, trần gọi mỗi ngày, bản tham khảo không phải quyết định. Drive mô phỏng như test_bao_cao_dh; không gọi Claude (hàm giả), mạng hay Google.
Chạy riêng: python van-phong/test_server.py test_quyet_dinh"""
import http.client
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import chi_muc, dieu_hanh, quyet_dinh  # noqa: E402
from test_bao_cao_dh import BO, G, NOW, THEM, dp, them_tai_lieu  # noqa: E402  (Drive mô phỏng và tài liệu giả lập dùng chung)

F = dp.F
PA = {'uu_diem': ['Rõ ràng trước khi thực hiện'], 'han_che': ['Mất thêm thời gian'], 'rui_ro': ['Bên bán giữ giá cao hơn'], 'dieu_kien': ['Hợp đồng chưa thực hiện']}
TOT = {'du_co_so': True,
       'du_kien': ['Hợp đồng [N1] ghi nhôm thanh 52.000 đ/kg, báo giá [N2] mà hợp đồng dẫn ghi 50.000 đ/kg.'],
       'nguyen_nhan': ['Hợp đồng [N1] dẫn số hiệu báo giá [N2] nhưng ghi đơn giá khác báo giá đó.'],
       'nhan_dinh': ['Có thể giá đã được thương lượng lại sau báo giá nhưng chưa có văn bản ghi nhận.'],
       'anh_huong': ['Thanh toán có thể phát sinh tranh chấp nếu hai bên hiểu giá khác nhau.'],
       'phuong_an': [dict(PA, ten='Xác nhận lại giá với bên bán', mo_ta='Người điều hành đề nghị bên bán xác nhận đơn giá bằng văn bản.'),
                     dict(PA, ten='Điều chỉnh hợp đồng theo báo giá', mo_ta='Sửa đơn giá hợp đồng theo báo giá [N2] nếu bên bán đồng ý.')],
       'thieu': ['Không có văn bản thương lượng giá giữa hai bên.']}


def js(**doi):
    return json.dumps(dict(TOT, **doi), ensure_ascii=False)


class _QuyetDinh(unittest.TestCase):
    def setUp(self):
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None
        self.kho, self.db = dp.dung(tempfile.mkdtemp(dir=TMP))
        them_tai_lieu(self.kho, self.db)
        chi_muc.cap_nhat(self.kho, han=60)
        self.goi, self.tra = [], js()

    def tearDown(self):
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q

    def nghi(self, loi):
        self.goi.append(loi)
        return (self.tra.pop(0) if isinstance(self.tra, list) else self.tra), ''

    def vd(self, co, kieu='mau_thuan'):
        return next(x for x in dieu_hanh.xem(self.kho, self.db, BO, NOW)['van_de'] if x['kieu'] == kieu and co in x['chu'])


class QuyetDinhPhanTich(_QuyetDinh):
    def chay(self, khoa, **k):
        return quyet_dinh.phan_tich_vd(self.kho, self.db, khoa, self.nghi, BO, now=k.pop('now', NOW), **k)

    def test_phan_tich_dat_buoc_kiem_luu_theo_du_lieu(self):
        x = self.vd('BG-2027-001')
        r = self.chay(x['khoa'])
        self.assertTrue(r['xac_minh'], r['loi_kiem'])
        self.assertEqual((r['luu'], len(self.goi), r['ket']['du_co_so'], len(r['ket']['phuong_an'])), (False, 1, True, 2))
        self.assertIn('KHÔNG phải quyết định đã phê duyệt', r['tham_khao'])
        bc = {m['ma']: m for m in r['bang_chung']}
        self.assertEqual((bc['N1']['fid'], bc['N2']['fid'], bc['N1']['dan'], bc['N2']['dan']), (G['hdX'], G['bgX'], True, True))
        self.assertIn('Nhôm thanh: 52.000 đ/kg', bc['N1']['dong'])
        self.assertTrue(bc['N1']['n'] and bc['N1']['tong'] and bc['N1']['luc'])
        self.assertTrue(any(m['fid'] == G['nham'] and not m['dan'] for m in r['bang_chung']))     # tài liệu liên quan máy xác minh qua chỉ mục
        self.assertTrue(r['nguon'][0].startswith('[N1] HD_ThepViet.docx, phiên bản 1/1'))
        loi = self.goi[0]
        for y in ('=== BẰNG CHỨNG ===', '1. Nhôm thanh: 50.000 đ/kg', 'Bao gia thep.docx', 'VẤN ĐỀ (máy lập trong báo cáo điều hành)', '"du_co_so"'):
            self.assertIn(y, loi)
        r2 = self.chay(x['khoa'])
        self.assertEqual((r2['luu'], r2['id'], len(self.goi)), (True, r['id'], 1))          # dữ liệu chưa đổi: bản đã lưu, không gọi lại
        r3 = self.chay(x['khoa'], ep=True, now=NOW + 5)
        self.assertNotEqual(r3['id'], r['id'])
        self.assertEqual(len(self.goi), 2)
        ds = quyet_dinh.danh_sach(self.kho, self.db, BO, now=NOW)
        self.assertEqual(([y['trang'] for y in ds['ds']], ds['goi']), (['hien_hanh', 'hien_hanh'], 2))
        self.assertEqual(quyet_dinh.moi_nhat(self.kho)[x['khoa']]['id'], r3['id'])
        self.assertEqual(quyet_dinh.xem(self.kho, self.db, r['id'], BO, NOW)['ket'], r['ket'])

    def test_kiem_tach_du_kien_nhan_dinh_khong_tu_dat_so_lieu(self):
        x = self.vd('BG-2027-001')
        t = quyet_dinh.tim(self.kho, self.db, x['khoa'], BO, NOW)
        kq = quyet_dinh.bang_chung(self.kho, t['theo'], t['dung'], t['lien'], t['x'])

        def kiem(**doi):
            return quyet_dinh.kiem(quyet_dinh.doc_ket(js(**doi)), kq['muc'], kq['tom'])
        self.assertTrue(kiem()['hop_le'])
        for doi, loi in (
                ({'phuong_an': [dict(TOT['phuong_an'][0], mo_ta='Chi phí khoảng 5.000.000 đ để kiểm lại.'), TOT['phuong_an'][1]]}, 'không có trong bằng chứng'),
                ({'anh_huong': ['Chậm thanh toán khoảng 12% giá trị.']}, 'con số 12'),     # 12 có ở ngày tháng, vẫn không được dùng làm tỷ lệ tự đặt
                ({'nhan_dinh': ['Bên bán cho trả trong 7 ngày.']}, 'mà không dẫn mã'),          # số có trong tài liệu vẫn phải dẫn mã
                ({'du_kien': ['Hợp đồng ghi giá khác báo giá.']}, 'không có mã bằng chứng'),
                ({'du_kien': ['Hợp đồng [N1] ghi nhôm thanh 50.000 đ/kg.']}, 'không có trong phiên bản được dẫn'),
                ({'du_kien': ['Hợp đồng [N9] ghi giá khác.']}, 'mã không có trong bằng chứng'),
                ({'phuong_an': TOT['phuong_an'][:1]}, 'phải có 2 hoặc 3 phương án'),
                ({'du_co_so': False}, 'không được đưa phương án'),
                ({'du_co_so': False, 'phuong_an': [], 'thieu': []}, 'phải nêu thông tin còn thiếu'),
                ({'nhan_dinh': ['Bên bán đã vi phạm hợp đồng [N1].']}, 'kết luận sai phạm'),
                ({'anh_huong': ['Máy sẽ gửi thông báo cho bên bán.']}, 'tự làm việc gì'),
                ({'du_kien': ['Hợp đồng [N1] là file HD_ThepViet.docx.']}, 'thông tin nguồn')):
            k = kiem(**doi)
            self.assertFalse(k['hop_le'], doi)
            self.assertTrue(any(loi in y for y in k['loi']), (doi, k['loi']))
        self.assertFalse(quyet_dinh.kiem(quyet_dinh.doc_ket('Đây là phân tích, không phải JSON.'), kq['muc'])['hop_le'])
        k = kiem(du_co_so=False, phuong_an=[], nguyen_nhan=[], thieu=['Không có văn bản thương lượng giá giữa hai bên.'])
        self.assertTrue(k['hop_le'], k['loi'])                              # không đủ cơ sở: nói rõ thiếu gì, không phương án

    def test_khong_dat_thi_khong_dua_chu_cua_claude(self):
        x = self.vd('BG-2027-001')
        sai = js(phuong_an=[dict(TOT['phuong_an'][0], mo_ta='Chi phí khoảng 5.000.000 đ.'), TOT['phuong_an'][1]])
        self.tra = [sai, sai]
        r = self.chay(x['khoa'])
        self.assertEqual((r['xac_minh'], r['ket'], r['lan'], len(self.goi)), (False, None, 2, 2))
        self.assertIn('LẦN TRẢ LỜI TRƯỚC KHÔNG ĐẠT BƯỚC KIỂM CỦA MÁY', self.goi[1])
        luu = json.dumps(quyet_dinh.doc(self.kho), ensure_ascii=False)
        for y in ('5.000.000', '5000000', 'Chi phí khoảng'):
            self.assertNotIn(y, json.dumps(r, ensure_ascii=False))
            self.assertNotIn(y, luu)
        self.tra = [sai, js()]                                              # phân tích lại: lần đầu sai, viết lại đạt
        r = self.chay(x['khoa'], ep=True, now=NOW + 5)
        self.assertEqual((r['xac_minh'], r['lan']), (True, 2))

    def test_tran_goi_moi_ngay_va_van_de_khong_co(self):
        r = self.chay(self.vd('BG-2027-001')['khoa'], tran=1)
        self.assertTrue(r['xac_minh'])
        hd = self.vd('HD_HoaBinh_2026-11-21.docx', 'hd_thieu')
        r = self.chay(hd['khoa'], tran=1)
        self.assertIn('chạm trần 1 lần', r['loi'])
        self.assertEqual(len(self.goi), 1)                                  # hết trần: không gọi Claude
        self.assertIn('không còn trong báo cáo', self.chay('khong-co')['loi'])
        self.assertEqual(len(self.goi), 1)

    def test_du_lieu_doi_thi_ban_luu_ghi_da_cu(self):
        x = self.vd('BG-2027-001')
        r = self.chay(x['khoa'])
        them_tai_lieu(self.kho, self.db, '2026-11-22 08:00', doi={'nham': THEM['nham'][1] + ['Ghi chú: bản sửa']})
        chi_muc.cap_nhat(self.kho, han=60)
        self.assertEqual(quyet_dinh.xem(self.kho, self.db, r['id'], BO, NOW)['trang'], 'du_lieu_doi')     # tài liệu liên quan đã đổi
        r2 = self.chay(x['khoa'], now=NOW + 5)
        self.assertEqual((r2['luu'], len(self.goi)), (False, 2))            # dữ liệu đổi: phân tích mới, không dùng bản cũ
        moi = list(THEM['bgX'][1])
        moi[3] = '1. Nhôm thanh: 52.000 đ/kg'
        them_tai_lieu(self.kho, self.db, '2026-11-22 09:00', doi={'bgX': moi})
        chi_muc.cap_nhat(self.kho, han=60)
        self.assertEqual({y['trang'] for y in quyet_dinh.danh_sach(self.kho, self.db, BO, now=NOW)['ds']}, {'khong_con'})   # giá đã khớp: hết mâu thuẫn
        self.assertIn('không còn trong báo cáo', self.chay(x['khoa'])['loi'])


def goi(duong, than, h=None):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=30)
    try:
        c.request('POST', duong, body=json.dumps(than).encode('utf-8'),
                  headers=dict({'Content-Type': 'application/json', 'X-DauNao': '1'}, **(PHIEN if h is None else h)))
        r = c.getresponse()
        return r.status, json.loads(r.read().decode('utf-8'))
    finally:
        c.close()


class QuyetDinhTrang(_QuyetDinh):
    def setUp(self):
        super().setUp()
        self.cu = (srv.KHO, srv.TL_DB, srv.CLAUDE, srv.AI_FILE, srv.dau_nao_nghi, dict(srv.AI), os.environ.get('DAUNAO_TRI_THUC'))
        srv.KHO, srv.TL_DB, srv.CLAUDE = self.kho, self.db, __file__
        srv.AI_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'goi-ai.json')
        srv.dau_nao_nghi = lambda loi, **k: self.nghi(loi)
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

    def test_chi_quan_tri_moi_dung_duoc(self):
        for viec in ('qd_phan_tich', 'qd_ds', 'qd_xem'):
            self.assertEqual(goi('/api/tai-lieu', {'viec': viec, 'khoa': 'x', 'id': 'x'}, {})[0], 401, viec)
        self.assertEqual(self.goi, [])

    def test_phan_tich_tren_trang_luu_xem_lai(self):
        bc = self.api('dieu_hanh')
        x = next(y for y in bc['van_de'] if y['kieu'] == 'mau_thuan' and 'BG-2027-001' in y['chu'])
        self.assertEqual((bc['qd'], bc['qd_tran']['goi']), ({}, 0))
        r = self.api('qd_phan_tich', khoa=x['khoa'])
        self.assertTrue(r['xac_minh'] and not r['luu'], r)
        self.assertEqual(len(self.goi), 1)
        r2 = self.api('qd_phan_tich', khoa=x['khoa'])
        self.assertEqual((r2['luu'], r2['id'], len(self.goi)), (True, r['id'], 1))
        bc = self.api('dieu_hanh')
        self.assertEqual((bc['qd'][x['khoa']]['id'], bc['qd_tran']['goi']), (r['id'], 1))
        self.assertEqual(self.api('qd_ds')['ds'][0]['id'], r['id'])
        self.assertEqual(self.api('qd_xem', id=r['id'])['ket'], r['ket'])
        self.assertIn('Không có bản phân tích này.', self.api('qd_xem', id='qd-0')['error'])
        self.assertIn('không còn trong báo cáo', self.api('qd_phan_tich', khoa='khong-co')['error'])
        self.assertEqual(len(self.goi), 1)
        os.environ['DAUNAO_TRI_THUC'] = '0'
        for viec in ('qd_phan_tich', 'qd_ds', 'qd_xem'):
            self.assertIn('Kho tri thức đang tắt', self.api(viec, khoa=x['khoa'], id=r['id'])['error'])

    def test_giao_dien_trong_the_bao_cao_dieu_hanh(self):
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            t = f.read()
        for y in ('id="dh-qd"', 'id="dh-qd-ds"', "viec:'qd_phan_tich'", "viec:'qd_ds'", 'Phân tích sâu (AI)', 'không phải quyết định đã phê duyệt',
                  'Nhận định của AI: suy luận, chưa xác minh', 'Thông tin còn thiếu', 'KHÔNG có nghĩa nội dung AI diễn giải đã được xác minh'):
            self.assertIn(y, t)
