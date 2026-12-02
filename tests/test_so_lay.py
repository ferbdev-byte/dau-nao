# -*- coding: utf-8 -*-
"""B35 sổ ai lấy tài liệu nào: mỗi lần máy chủ giao tài liệu ghi bàn, tên tệp, lúc, cách lấy. Trang Host và bàn có quyền (nguoi_duyet) xem được;
bàn thường không nhận. Tên giống bí mật chỉ hiện dạng che, lọc theo tên cũng không dò ra tên thật."""
from khung import *  # noqa: F401,F403
from thienkhu import so_lay  # noqa: E402


class SoLayQuyTac(unittest.TestCase):
    def setUp(self):
        self.thu = tempfile.mkdtemp(dir=TMP)
        self.now = time.mktime((2026, 12, 2, 10, 0, 0, 0, 0, -1))

    def test_ghi_doc_loc(self):
        so_lay.ghi(self.thu, 'An', 'HD_KhachA.docx', 'tu-dong', self.now - 20 * 86400)    # tháng trước
        so_lay.ghi(self.thu, 'Binh', 'BG_KhachB.pdf', 'link', self.now - 86400)
        so_lay.ghi(self.thu, 'An', 'Bảng giá.xlsx', 'duoc-duyet', self.now)
        so_lay.ghi(self.thu, 'An', 'x.txt', 'la', self.now + 1)
        ds = so_lay.doc(self.thu, self.now + 2)
        self.assertEqual([d['ten'] for d in ds], ['x.txt', 'Bảng giá.xlsx', 'BG_KhachB.pdf', 'HD_KhachA.docx'])
        self.assertEqual(ds[0]['cach'], 'tu-dong')                                    # cách lạ thì ghi tự động
        self.assertEqual(len(so_lay.loc(ds, ban='An')), 3)
        self.assertEqual([d['ten'] for d in so_lay.loc(ds, ngay='2026-12-01')], ['BG_KhachB.pdf'])
        self.assertEqual([d['ten'] for d in so_lay.loc(ds, ten='GIÁ')], ['Bảng giá.xlsx'])
        with open(so_lay.tep_thang(self.thu, self.now), 'a', encoding='utf-8') as f:
            f.write('{hỏng\n')
        self.assertEqual(len(so_lay.doc(self.thu, self.now + 2)), 4)

    def test_che_ten_nhay_cam(self):
        ds = [{'ban': 'An', 'ten': 'Mật khẩu ngân hàng.txt', 'luc': 1, 'cach': 'tu-dong'}, {'ban': 'An', 'ten': 'HD.docx', 'luc': 2, 'cach': 'link'}]
        x = so_lay.xem(ds, lambda t: srv.sensitive_path([t]))
        self.assertEqual([d['ten'] for d in x], ['•••.txt', 'HD.docx'])
        self.assertEqual(so_lay.loc(x, ten='khau'), [])                               # gõ chữ không dò ra tên thật
        self.assertNotIn('khẩu', json.dumps(x, ensure_ascii=False))


class SoLayMayChu(unittest.TestCase):
    def setUp(self):
        self.thu = tempfile.mkdtemp(dir=TMP)
        self.cu = (mc.duyet.LOG_DIR, mc.duyet.SL['ds'], mc.duyet._conf, mc.ban.ngan_xem)
        mc.duyet.LOG_DIR, mc.duyet.SL['ds'] = self.thu, None
        self.conf = {}
        mc.duyet._conf = lambda k: self.conf.get(k)
        mc.ban.ngan_xem = lambda now: ({}, [])

    def tearDown(self):
        mc.duyet.LOG_DIR, mc.duyet.SL['ds'], mc.duyet._conf, mc.ban.ngan_xem = self.cu

    def test_chi_ban_co_quyen_nhan_so(self):
        t = time.time()                                    # sl_ds đọc tháng này và tháng trước theo giờ máy: ghi gần giờ máy
        mc.duyet.sl_ghi('Binh', 'Mật khẩu ngân hàng.txt', 'tu-dong', t - 100)
        mc.duyet.sl_ghi('Binh', 'HD_KhachA.docx', 'link', t - 50)
        self.assertEqual([d['ten'] for d in mc.duyet.sl_xem()], ['HD_KhachA.docx', '•••.txt'])
        with open(so_lay.tep_thang(self.thu, t), encoding='utf-8') as f:
            self.assertNotIn('khẩu', f.read())                                         # sổ đi theo bản sao lưu: tên thật không nằm trên đĩa
        self.assertEqual(mc.duyet.dv_noi_dung('Binh', 300), {'v': 1, 'quyen': False})
        self.conf['nguoi_duyet'] = ['An']
        self.assertEqual(mc.duyet.dv_noi_dung('Binh', 300), {'v': 1, 'quyen': False})
        nd = mc.duyet.dv_noi_dung('An', 300, ngan={}, so={'v': 1, 'tep': {}})
        self.assertEqual([(d['ban'], d['ten'], d['cach']) for d in nd['so_lay']], [('Binh', 'HD_KhachA.docx', 'link'), ('Binh', '•••.txt', 'tu-dong')])
        mc.duyet.SL['ds'] = None                                                      # đọc lại từ đĩa như sau khởi động lại
        self.assertEqual(len(mc.duyet.sl_ds()), 2)

    def test_duyet_tren_trang_ghi_so_duoc_duyet(self):
        tl = mc.tai_lieu
        cu = (tl.tai_lieu.lay, tl.tai_lieu.giao, tl.tai_lieu.tra_loi, mc.dong_bo.st_day, dict(tl.TL_CHO))
        p = os.path.join(KHO, 'Chung', 'Ke-toan', 'Bao cao B35.docx')
        with open(p, 'w') as f:
            f.write('x')
        try:
            tl.tai_lieu.lay = lambda db, i: {'id': 7, 'duong': os.path.relpath(p, KHO), 'ten': 'Bao cao B35.docx', 'khu': 'chung', 'nhan': '', 'loai': '',
                                             'thu_muc': 'Chung', 'ngay': '', 'kb': 1, 'chu': ''}
            tl.tai_lieu.giao = lambda kho, n, d: 'Tai-lieu-nhan/Bao cao B35.docx'
            tl.tai_lieu.tra_loi = lambda *a, **k: None
            mc.dong_bo.st_day = lambda *a, **k: None
            tl.TL_CHO['b35-phieu'] = {'nguoi': 'An', 'id': 7, 'ten': 'Bao cao B35.docx', 'chu': 'kho', 'luc': 1}
            tl.tl_act('doc_ok', {'ma': 'b35-phieu'})
        finally:
            tl.tai_lieu.lay, tl.tai_lieu.giao, tl.tai_lieu.tra_loi, mc.dong_bo.st_day = cu[:4]
            tl.TL_CHO.clear(); tl.TL_CHO.update(cu[4])        # noqa: E702
            tl.tl_luu()
        d = mc.duyet.sl_ds()[0]
        self.assertEqual((d['ban'], d['ten'], d['cach']), ('An', 'Bao cao B35.docx', 'duoc-duyet'))

    def test_api_state_co_so_lay_da_che(self):
        mc.duyet.sl_ghi('An', 'token.json', 'tu-dong', 100)
        s = mc.web.snapshot(0)
        self.assertEqual(s['so_lay'][0]['ten'], '•••.json')

    def test_api_state_chi_nguoi_da_vao_trang(self):
        mc.duyet.sl_ghi('An', 'HD.docx', 'link', time.time())
        cu = mc.dang_nhap.duoc_vao
        try:
            for vao, so in ((True, 1), (False, 0)):                                   # trang có mật khẩu mà chưa đăng nhập: không có sổ
                mc.dang_nhap.duoc_vao = lambda ck, v=vao: v
                with urllib.request.urlopen(BASE + '/api/state', timeout=10) as r:
                    self.assertEqual(len(json.loads(r.read().decode('utf-8'))['so_lay']), so)
        finally:
            mc.dang_nhap.duoc_vao = cu
