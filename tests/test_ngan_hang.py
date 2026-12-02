# -*- coding: utf-8 -*-
"""Ngân hàng: biến động qua SePay (cổng giả chạy trên máy thử) và két tiền mặt.

Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_ngan_hang)."""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)


class _SePayGia(http.server.BaseHTTPRequestHandler):
    """Cổng SePay giả chạy ngay trên máy thử: trả giao dịch theo trang, từ chối khoá sai, và có một đường dẫn chuyển hướng để thử khoá không đi theo."""
    ds, khoa, goi = [], 'khoa-thu-nghiem-sepay-0123456789', []

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        type(self).goi.append((u.path, self.headers.get('Authorization'), q))
        if u.path.startswith('/chuyen'):
            self.send_response(302)
            self.send_header('Location', 'http://127.0.0.1:%d/v2/transactions?%s' % (self.server.server_address[1], u.query))
            self.end_headers()
            return
        if self.headers.get('Authorization') != 'Bearer ' + self.khoa:
            code, than = 401, {'status': 'error'}
        else:
            ds = sorted((x for x in self.ds if x['transaction_date'] >= q['transaction_date_from']), key=lambda x: x['transaction_date'])
            trang, moi = int(q.get('page', 1)), int(q['per_page'])
            code, than = 200, {'status': 'success', 'data': ds[(trang - 1) * moi:trang * moi],
                               'meta': {'pagination': {'total': len(ds), 'per_page': moi, 'current_page': trang, 'has_more': trang * moi < len(ds)}}}
        than = json.dumps(than).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(than)))
        self.end_headers()
        self.wfile.write(than)


def _gd(i, luc, vao=0, ra=0, du=0, nd='', tk='0123456789'):
    """Một giao dịch đúng hình dạng SePay API v2 trả về."""
    return {'id': '0000aaaa-0000-4000-8000-%012d' % i, 'transaction_date': luc, 'account_number': tk, 'va': None, 'transfer_type': 'in' if vao else 'out', 'amount_in': vao,
            'amount_out': ra, 'accumulated': du, 'transaction_content': nd, 'reference_number': 'FT%06d' % i, 'code': None, 'bank_brand_name': 'ACB', 'bank_account_id': 'bbbb', 'va_id': None,
            'webhook_success': None}


class NganHangBienDong(unittest.TestCase):
    """Tiền qua ngân hàng: máy chủ tự ghi từng khoản vào kho chỉ thêm của công ty, kế toán chỉ giải trình trong Bàn Việc, và máy canh ba điều
    (quá hạn giải trình, việc riêng, số dư không nối liền). Không ai giấu được một khoản đã qua tài khoản, và người nghỉ thì sổ vẫn ở công ty."""

    T0 = time.mktime((2026, 11, 16, 10, 0, 0, 0, 0, -1))

    @classmethod
    def setUpClass(cls):
        cls.sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _SePayGia)
        threading.Thread(target=cls.sv.serve_forever, daemon=True).start()
        cls.goc = 'http://127.0.0.1:%d' % cls.sv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.sv.shutdown()
        cls.sv.server_close()

    def setUp(self):
        self.nha, self.thu = os.path.join(KHO, 'Nhan-vien', 'An'), os.path.join(KHO, 'Luu-tru', '_Ke-toan', '_ngan-hang')
        for d in (self.thu, os.path.join(self.nha, '_hop-thu', 'ngan-hang'), os.path.join(self.nha, '_hop-thu', 'giai-trinh')):
            shutil.rmtree(d, ignore_errors=True)
            self.addCleanup(shutil.rmtree, d, True)
        _SePayGia.ds, _SePayGia.goi = [], []
        nh_bv._da_doc.clear()

    def test_chi_giu_truong_can_va_bo_giao_dich_khong_co_ma_gio_hay_tien(self):
        g = ngan_hang.chuan(dict(_gd(7, '2026-11-16T08:30:05+07:00', ra=1500000, du=98500000, nd='  TT   tien\nxang  '), thua='x'))
        self.assertEqual(g, {'id': '0000aaaa-0000-4000-8000-000000000007', 'luc': '2026-11-16 08:30:05', 'tk': '0123456789', 'nh': 'ACB', 'chieu': 'ra', 'tien': 1500000, 'du': 98500000,
                             'nd': 'TT tien xang', 'ma': 'FT000007'})
        self.assertEqual(ngan_hang.chuan(dict(_gd(8, '2026-11-16 08:30:05', vao=0), amount_in='250000'))['chieu'], 'vao')     # số tiền dạng chuỗi vẫn nhận
        for hong in (None, 'x', {}, dict(_gd(1, '2026-11-16 08:00:00', vao=5), id='../../x'), dict(_gd(1, '2026-13-40 08:00:00', vao=5)), _gd(1, '2026-11-16 08:00:00'),
                     dict(_gd(1, '2026-11-16 08:00:00'), amount_out=-5), dict(_gd(1, '2026-11-16 08:00:00'), amount_in=True), dict(_gd(1, '2026-11-16 08:00:00'), amount_in=1.5),
                     dict(_gd(1, '2026-11-16 08:00:00'), amount_in=float('inf'))):
            self.assertIsNone(ngan_hang.chuan(hong), hong)
        self.assertEqual(ngan_hang.dia_chi('http://sepay.vn.ke-xau.example'), ngan_hang.GOC)       # địa chỉ lạ không thay được địa chỉ thật
        self.assertEqual(ngan_hang.dia_chi(self.goc + '/'), self.goc)

    def test_hoi_sepay_doc_het_cac_trang_va_khoa_khong_di_theo_chuyen_huong(self):
        _SePayGia.ds = [_gd(i, '2026-11-%02d 08:%02d:00' % (1 + i // 60, i % 60), vao=1000 + i) for i in range(250)]
        r = ngan_hang.lay(_SePayGia.khoa, '2026-11-01 00:00:00', self.goc)
        self.assertEqual((r['ok'], r['code'], len(r['ds']), r['con']), (True, 200, 250, False))
        self.assertEqual([(d, q['page'], q['per_page'], q['transaction_date_sort']) for d, _k, q in _SePayGia.goi], [('/v2/transactions', str(i), '100', 'asc') for i in (1, 2, 3)])
        r = ngan_hang.lay(_SePayGia.khoa, '2026-11-01 00:00:00', self.goc, trang_toi_da=2)
        self.assertEqual((len(r['ds']), r['con']), (200, True))                 # nhiều quá một lượt thì báo còn, lượt sau đọc tiếp
        self.assertEqual(len(ngan_hang.lay(_SePayGia.khoa, '2026-11-05 00:00:00', self.goc)['ds']), 10)
        r = ngan_hang.lay('khoa-sai-0123456789abcdef', '2026-11-01 00:00:00', self.goc)
        self.assertEqual((r['ok'], r['code'], r['ds']), (False, 401, []))
        _SePayGia.goi = []
        r = ngan_hang.lay(_SePayGia.khoa, '2026-11-01 00:00:00', self.goc + '/chuyen')
        self.assertEqual((r['ok'], r['code']), (False, 302))
        self.assertEqual([d for d, _k, _q in _SePayGia.goi], ['/chuyen/v2/transactions'])   # bị bảo chuyển sang địa chỉ khác thì dừng: khoá không được gửi tới nơi thứ hai
        s = socket.socket(); s.bind(('127.0.0.1', 0)); cong = s.getsockname()[1]; s.close()
        r = ngan_hang.lay(_SePayGia.khoa, '2026-11-01 00:00:00', 'http://127.0.0.1:%d' % cong, het_gio=3)
        self.assertEqual((r['ok'], r['code']), (False, None))

    def test_so_du_khong_noi_lien_thi_bao_con_cung_mot_giay_thi_khong_bao_nham(self):
        c = lambda *a, **k: ngan_hang.chuan(_gd(*a, **k))                         # noqa: E731
        lien = [c(1, '2026-11-16 08:00:00', vao=100, du=1100), c(2, '2026-11-16 08:05:00', ra=300, du=800), c(3, '2026-11-16 08:05:00', vao=50, du=850), c(4, '2026-11-16 09:00:00', ra=100, du=750)]
        self.assertEqual(ngan_hang.lech_du(lien), [])
        self.assertEqual(ngan_hang.lech_du([lien[0], lien[2], lien[1], lien[3]]), [])      # hai khoản cùng một giây về theo thứ tự nào cũng được
        self.assertEqual(ngan_hang.lech_du([lien[2], lien[1], lien[3]]), [])               # chuỗi bắt đầu bằng một nhóm cùng giây
        ho = lien[:3] + [c(4, '2026-11-16 09:00:00', ra=100, du=700), c(5, '2026-11-16 09:30:00', vao=10, du=710)]
        self.assertEqual(ngan_hang.lech_du(ho), [{'tk': '0123456789', 'luc': '2026-11-16 09:00:00', 'lech': -50}])    # thiếu một khoản ra 50 đồng: báo đúng chỗ, và chỉ một lần
        khac = [c(6, '2026-11-16 08:00:00', vao=5, du=999, tk='999'), c(7, '2026-11-16 08:01:00', vao=5, du=1004, tk='999')]
        self.assertEqual(ngan_hang.lech_du(lien + khac), [])                                # mỗi tài khoản một chuỗi riêng
        self.assertEqual(ngan_hang.lech_du([lien[0], c(8, '2026-11-16 08:30:00', ra=5), lien[3]]), [])   # khoản không kèm số dư làm đứt chuỗi, không báo bừa

    def test_may_chu_ghi_bien_dong_ke_toan_giai_trinh_va_the_chi_co_so_dem(self):
        now, khoa_o, mo = self.T0, [''], []
        ph = PhongNganHang(KHO, doc_khoa=lambda: khoa_o[0], ban=lambda: ['An'], mo=mo.append, mo_khoa=lambda: mo.append('khoa'), goc=self.goc, ten_cong_ty=lambda: 'Công ty Thử')
        _SePayGia.ds = [_gd(1, '2026-11-15 09:00:00', ra=5, du=50000005),
                        _gd(2, '2026-11-16 08:00:00', vao=80000000, du=130000000, nd='HOA PHAT tt tien hang <script>alert(1)</script>'),
                        _gd(3, '2026-11-16 08:30:00', ra=9000000, du=121000000, nd='Chuyen luong T10 Nguyen Van Nam'),
                        _gd(4, '2026-11-16 09:00:00', ra=20000000, du=101000000, nd='RUT TIEN ATM'), _gd(5, '2026-11-16 09:10:00', ra=1500000, du=99500000, nd='abc')]
        ma = lambda i: _gd(i, '')['id']                                           # noqa: E731
        tt = ph.kiem(None, now)                                                   # chưa có khoá: không gọi ra mạng, không tạo gì
        self.assertEqual((tt, _SePayGia.goi, os.path.exists(self.thu)), ({'noi': False, 'kiem': now}, [], False))
        self.assertEqual((ph.the(tt, now)['pill'], ph.lenh(tt), ph.can_de_y(tt, now), ph.bao_cao(tt), ph.nghi(tt)), ('Chưa nối', [('mo-khoa', 'Mở thư mục đặt khoá')], [], '', 60))
        self.assertIn('msg', ph.lam('mo-khoa', tt))
        self.assertEqual(mo, ['khoa'])
        khoa_o[0] = _SePayGia.khoa                                                # người điều hành đặt khoá: máy ghi từ đầu ngày hôm đó, không kéo lịch sử cũ về
        truoc, tt = tt, ph.kiem(tt, now)
        self.assertEqual((tt['ok'], tt['vua'], tt['tong'], tt['thang'], tt['cho'], tt['qua_han'], tt['lech'], tt['rieng'], tt['ban']), (True, 4, 4, 4, 4, 0, 0, 0, 1))
        self.assertEqual(_SePayGia.goi[0][2]['transaction_date_from'], '2026-11-16 00:00:00')
        self.assertEqual(ph.su_kien(truoc, tt, now), ['Ngân hàng: đã nối được SePay, máy bắt đầu ghi biến động của tài khoản công ty', 'Ngân hàng: ghi thêm 4 khoản vào kho của công ty'])
        the = ph.the(tt, now)
        self.assertEqual((the['st'], the['pill'], the['text']), ('wait', 'Chờ giải trình', '4 khoản chờ giải trình'))
        lo = json.dumps([tt, the, ph.can_de_y(tt, now), ph.bao_cao(tt), phong.mo_ta(ph, tt, now)], ensure_ascii=False)
        for cam in ('80000000', '80.000.000', 'HOA PHAT', 'Nguyen Van Nam', '0123456789', '130000000', _SePayGia.khoa):
            self.assertNotIn(cam, lo)                                             # thẻ đi cả về máy nhân viên: không số tiền, không nội dung, không số tài khoản, không khoá
        hop = os.path.join(self.nha, '_hop-thu', 'ngan-hang', '2026-11')
        self.assertEqual(sorted(os.listdir(hop)), [ma(i) + '.json' for i in (2, 3, 4, 5)])
        with open(os.path.join(hop, ma(3) + '.json'), encoding='utf-8') as f:
            self.assertEqual(json.load(f), {'v': 1, 'id': ma(3), 'luc': '2026-11-16 08:30:00', 'chieu': 'ra', 'tien': 9000000, 'nd': 'Chuyen luong T10 Nguyen Van Nam', 'ma': 'FT000003',
                                            'nh': 'ACB', 'tk': '6789', 'goi_y': 'Chi lương'})     # bàn kế toán nhận đủ để giải trình: không số dư, số tài khoản chỉ bốn số cuối
        gio = {f: os.stat(os.path.join(hop, f)).st_mtime_ns for f in os.listdir(hop)}
        d = nh_bv.xem(self.nha, now)                                              # Bàn Việc của kế toán: bốn khoản chờ, cũ trước, máy đoán sẵn loại khi đoán được
        self.assertEqual((d['co'], d['so_cho'], [(x['id'], x['goi_y']) for x in d['cho']]), (True, 4, [(ma(2), 'Thu'), (ma(3), 'Chi lương'), (ma(4), 'Rút tiền mặt'), (ma(5), '')]))
        for sai, loai, chu in ((ma(5), 'Chi hoạt động', ''), (ma(2), 'Chi lương', ''), (ma(3), 'Thu', ''), ('../../tai-khoan/ban', 'Thu', ''), (ma(9), 'Thu', ''), (ma(5), 'Khác', 'x' * 301),
                               (ma(5), '', 'abc'), (ma(5), None, 'abc')):
            self.assertRaises(ValueError, nh_bv.giai_trinh, self.nha, sai, loai, chu, 'Kế toán An', now)
        self.assertFalse(os.path.exists(os.path.join(self.nha, '_hop-thu', 'giai-trinh')))
        nh_bv.giai_trinh(self.nha, ma(3), 'Chi lương', '', 'Kế toán An', now + 60)
        nh_bv.giai_trinh(self.nha, ma(5), 'Việc riêng', 'Mua đồ cho nhà', 'Kế toán An', now + 70)
        d = nh_bv.xem(self.nha, now + 80)
        self.assertEqual((d['so_cho'], [(x['id'], x['loai'], x['ghi_chu']) for x in d['xong']]), (2, [(ma(5), 'Việc riêng', 'Mua đồ cho nhà'), (ma(3), 'Chi lương', '')]))
        truoc, tt = tt, ph.kiem(tt, now + 200)                                     # Syncthing đưa lời giải trình về: máy chủ chép vào sổ của công ty
        self.assertEqual((tt['vua'], tt['vua_gt'], tt['cho'], tt['rieng'], tt['tong']), (0, 2, 2, 1, 4))
        self.assertEqual(ph.su_kien(truoc, tt, now + 200), ['Ngân hàng: kế toán vừa giải trình 2 khoản'])
        self.assertEqual([(w['ma'], w['muc'], w['do']) for w in phong.dieu_can_de_y(ph, tt, now + 200)], [('nganhang-rieng', 'thap', {'do': 'phong', 'ma': 'nganhang', 'lenh': 'xem'})])
        self.assertEqual(gio, {f: os.stat(os.path.join(hop, f)).st_mtime_ns for f in os.listdir(hop)})   # trung tâm chỉ tạo file mới trong thư mục nhân viên, không ghi lại
        nh_bv.giai_trinh(self.nha, ma(5), 'Chi hoạt động', 'Mua xăng xe tải', 'Kế toán An', now + 300)   # kế toán sửa lời giải trình
        tt = ph.kiem(tt, now + 400)
        self.assertEqual((tt['vua_gt'], tt['rieng'], tt['cho']), (1, 0, 2))
        with open(os.path.join(self.thu, 'giai-trinh.jsonl'), encoding='utf-8') as f:
            so = [json.loads(x) for x in f]
        self.assertEqual([(x['id'], x['loai'], x['ghi_chu'], x['nguoi'], x['ban']) for x in so], [(ma(3), 'Chi lương', '', 'Kế toán An', 'An'), (ma(5), 'Việc riêng', 'Mua đồ cho nhà', 'Kế toán An', 'An'),
                         (ma(5), 'Chi hoạt động', 'Mua xăng xe tải', 'Kế toán An', 'An')])               # sửa là thêm dòng: lời cũ vẫn còn trong sổ của công ty
        viet(os.path.join(self.nha, '_hop-thu', 'giai-trinh', '2026-11', ma(2) + '.json'), json.dumps({'id': ma(2), 'loai': 'Chi lương', 'ghi_chu': ''}))   # file lời giải trình bị sửa tay cho sai chiều
        viet(os.path.join(self.nha, '_hop-thu', 'giai-trinh', '2026-11', ma(9) + '.json'), json.dumps({'id': ma(9), 'loai': 'Thu', 'ghi_chu': ''}))          # và một khoản không có thật
        tt = ph.kiem(tt, now + 500)
        self.assertEqual((tt['vua_gt'], tt['cho']), (0, 2))                        # máy chủ tự kiểm lại, không tin file từ máy nhân viên
        sau = now + 3 * 86400                                                      # ba ngày sau vẫn còn hai khoản chưa ai nói là gì
        tt = ph.kiem(tt, sau)
        self.assertEqual((tt['cho'], tt['qua_han'], tt['vua']), (2, 2, 0))
        self.assertEqual([(w['ma'], w['muc'], w['nut']) for w in phong.dieu_can_de_y(ph, tt, sau)], [('nganhang-qua-han', 'vua', 'Xem biến động')])
        self.assertIn('2 khoản quá hai ngày', ph.the(tt, sau)['detail'])
        self.assertEqual([x[0] for x in ph.lenh(tt)], ['xem', 'hoi', 'kiem-ket'])
        self.assertIn('msg', ph.lam('xem', tt))
        self.assertEqual(mo[-1], os.path.join(self.thu, 'bien-dong.html'))
        with open(mo[-1], encoding='utf-8') as f:
            trang = f.read()
        self.assertTrue('&lt;script&gt;alert(1)&lt;/script&gt;' in trang and '<script' not in trang)       # nội dung chuyển khoản là chữ của người ngoài: không thành mã
        self.assertTrue('80.000.000' in trang and 'Mua xăng xe tải' in trang and 'Quá hạn giải trình' in trang and 'Công ty Thử' in trang and _SePayGia.khoa not in trang)
        with open(os.path.join(self.thu, 'bien-dong-2026-11.jsonl'), encoding='utf-8') as f:
            self.assertEqual([json.loads(x)['id'] for x in f], [ma(i) for i in (2, 3, 4, 5)])           # hỏi lại nhiều lượt, mỗi khoản vẫn chỉ một dòng
        khoa_o[0] = 'khoa-da-bi-thu-hoi-0123456789'                               # khoá bị thu hồi: báo rõ, số liệu đã ghi vẫn nguyên
        truoc, tt = tt, ph.kiem(tt, sau + 100)
        self.assertEqual((tt['ok'], tt['code'], tt['hong'], tt['tong'], ph.the(tt, sau + 100)['pill'], ph.nghi(tt)), (False, 401, 1, 4, 'Khoá bị từ chối', 120))
        self.assertEqual(ph.su_kien(truoc, tt, sau + 100), ['Ngân hàng: SePay từ chối khoá của máy chủ'])
        self.assertIn('nganhang-khoa', [w['ma'] for w in ph.can_de_y(tt, sau + 100)])
        khoa_o[0] = _SePayGia.khoa                                                # máy chủ khởi động lại: đọc lại kho, không ghi trùng, lời giải trình vẫn còn
        _SePayGia.ds.append(_gd(6, '2026-11-19 09:00:00', ra=500000, du=98000000, nd='ck'))              # 99.500.000 trừ 500.000 phải là 99.000.000: hở một triệu
        ph2 = PhongNganHang(KHO, doc_khoa=lambda: khoa_o[0], ban=lambda: ['An', 'Binh'], goc=self.goc)
        tt = ph2.kiem(None, sau + 200)
        self.assertEqual((tt['tong'], tt['vua'], tt['cho'], tt['lech'], tt['ban']), (5, 1, 3, 1, 2))
        self.assertEqual(_SePayGia.goi[-1][2]['transaction_date_from'], '2026-11-16 00:00:00')            # mỗi lượt lùi ba ngày, nhưng không sớm hơn ngày bắt đầu ghi
        self.assertEqual([w['ma'] for w in ph2.can_de_y(tt, sau + 200)], ['nganhang-lech', 'nganhang-qua-han'])
        self.assertEqual(sorted(os.listdir(os.path.join(KHO, 'Nhan-vien', 'Binh', '_hop-thu', 'ngan-hang', '2026-11'))), [ma(i) + '.json' for i in (2, 4, 6)])   # bàn kế toán mới nhận khoản còn chờ
        self.addCleanup(shutil.rmtree, os.path.join(KHO, 'Nhan-vien', 'Binh', '_hop-thu', 'ngan-hang'), True)
        self.assertEqual(ph2.bao_cao(tt), 'Ngân hàng: hôm qua ghi 0 khoản, 3 khoản đang chờ giải trình')
        khoa_o[0] = ''                                                            # gỡ khoá: ngừng ghi khoản mới, không gọi mạng, kế toán vẫn giải trình tiếp được
        so_goi = len(_SePayGia.goi)
        nh_bv.giai_trinh(self.nha, ma(6), 'Khác', 'Phí chuyển tiền', 'Kế toán An', sau + 250)
        tt = ph2.kiem(tt, sau + 300)
        self.assertEqual((tt['noi'], len(_SePayGia.goi), tt['vua_gt'], tt['cho'], ph2.the(tt, sau + 300)['pill']), (False, so_goi, 1, 2, 'Đã ngắt'))

    def test_may_chu_doc_khoa_tu_file_nguoi_dieu_hanh_dat_va_tro_ly_khong_doc_duoc_bien_dong(self):
        self.assertIn('nganhang', [p.ma for p in srv.PHONG])
        the = next(p for p in srv.snapshot(0)['phong'] if p['ma'] == 'nganhang')
        self.assertEqual((the['pill'], the['off'], [x['ma'] for x in the['lenh']]), ('Chưa nối', False, ['mo-khoa']))   # toà không tắt hẳn, để nút mở thư mục đặt khoá bấm được     # chưa có khoá thì phòng này nằm yên
        self.assertEqual(srv.sepay_khoa(), '')
        os.makedirs(srv.CONF_DIR, exist_ok=True)
        for ten, du, mong in (('sepay.khoa', b'\xef\xbb\xbfABCdef0123456789_-.|:xyz\r\n', 'ABCdef0123456789_-.|:xyz'), ('sepay.khoa', 'Bearer ABCdef0123456789xyz\n'.encode('utf-16'), 'ABCdef0123456789xyz'),
                              ('sepay.khoa.txt', b'  ABCdef0123456789xyz  ', 'ABCdef0123456789xyz'), ('sepay.khoa', b'khoa co dau cach 0123456789', ''), ('sepay.khoa', b'ngan', ''),
                              ('sepay.khoa', b'ABCdef0123456789xyz\nX-Them: 1', '')):
            p = os.path.join(srv.CONF_DIR, ten)
            with open(p, 'wb') as f:
                f.write(du)
            try:
                self.assertEqual(srv.sepay_khoa(), mong, du)
            finally:
                os.remove(p)
        cho, cam = tram.quyen(self.nha)
        for thu_muc in ('ngan-hang', 'giai-trinh'):                               # nội dung chuyển khoản là chữ của người ngoài, và giải trình là việc của người
            self.assertIn('Read(%s/_hop-thu/%s/**)' % (tram.quy_tac(self.nha), thu_muc), cam)
        self.assertIn('Edit(%s/_hop-thu/**)' % tram.quy_tac(self.nha), cam)
        self.assertEqual((nh_bv.LOAI_RA, nh_bv.LOAI_VAO, nh_bv.CAN_GHI_CHU), (ngan_hang.LOAI_RA, ngan_hang.LOAI_VAO, ngan_hang.CAN_GHI_CHU))   # hai bên không dùng chung mã nên phải khớp nhau
        g = {'chieu': 'ra', 'nd': ''}
        self.assertEqual([ngan_hang.goi_y(dict(g, nd=n)) for n in ('TAM UNG LUONG T11 anh Nam', 'Ứng lương', 'thanh toán lương tháng 10', 'Rút tiền ATM', 'mua luong thuc', 'chuyen tien')],
                         ['Ứng lương', 'Ứng lương', 'Chi lương', 'Rút tiền mặt', 'Chi lương', ''])
        self.assertEqual([ngan_hang.goi_y({'chieu': 'vao', 'nd': n}) for n in ('NOP TIEN vao tk', 'Hoa Phat tt')], ['Nộp tiền mặt', 'Thu'])


class NganHangGhiAnToan(unittest.TestCase):
    """Sổ biến động nối dòng có đồng bộ đĩa; mất điện để lại dòng dở thì dòng mới vẫn tách riêng. Sổ khu cách ly là tệp quan trọng (B22 T002)."""

    def test_noi_sau_dong_do_va_so_cach_ly(self):
        from thienkhu import giao_dich
        d = tempfile.mkdtemp(prefix='nh-gat-', dir=TMP)
        p = os.path.join(d, 'bien-dong-2026-11.jsonl')
        with open(p, 'wb') as f:
            f.write(b'{"id": "a1"}\n{"id": "a2", "nd": "chuy')                 # dòng cuối ghi dở
        ngan_hang._them_dong(p, [{'id': 'b1'}, {'id': 'b2'}])
        self.assertEqual([j['id'] for j in ngan_hang._doc_dong(p)], ['a1', 'b1', 'b2'])
        goc = os.path.join(d, 'Kho-cach-ly')
        giao_dich.ghi_so_cach_ly(goc, 'An', 'm1', {'ma': 'm1'}, [{'tu': 'a'}])
        giao_dich.ghi_so_cach_ly(goc, 'An', 'm1', {}, [{'tu': 'b'}])
        so = os.path.join(goc, 'An', 'm1', 'so.json')
        with open(so, 'wb') as f:
            f.write(b'{"ma": "m1", "da_d')
        giao_dich.ghi_so_cach_ly(goc, 'An', 'm1', {}, [{'tu': 'c'}])
        with open(so, encoding='utf-8') as f:
            self.assertEqual([x['tu'] for x in json.load(f)['da_doi']], ['a', 'c'])   # lấy lại từ .bak, không mất cả sổ
        self.assertEqual(sorted(t for t in os.listdir(os.path.dirname(so)) if not t.startswith('so.json.hong-')), ['so.json', 'so.json.bak'])


class KetTienMat(unittest.TestCase):
    """Tiền mặt không qua ngân hàng nên do người ghi trong sổ quỹ. Máy nối hai bên ở khoản rút và nộp tiền mặt, và so tiền đếm được trong két với sổ:
    rút từ ngân hàng bao nhiêu thì sổ quỹ phải ghi bấy nhiêu, và trong két phải còn đúng số sổ ghi."""

    T0 = time.mktime((2026, 11, 16, 10, 0, 0, 0, 0, -1))
    DAU = 'Ngày,Loại khoản,Nội dung,Người nhận hoặc nộp,Thu,Chi,Tồn quỹ,Số chứng từ,Ghi chú\n,Tồn đầu kỳ,Tiền đầu tháng,,,,5000000,,\n'

    def setUp(self):
        self.luu = os.path.join(KHO, 'Luu-tru', '_Ke-toan')
        self.thu, self.kiem = os.path.join(self.luu, '_ngan-hang'), os.path.join(self.luu, '_kiem')
        shutil.rmtree(self.luu, ignore_errors=True)
        self.addCleanup(shutil.rmtree, self.luu, True)
        for d in ('ngan-hang', 'giai-trinh'):
            self.addCleanup(shutil.rmtree, os.path.join(KHO, 'Nhan-vien', 'An', '_hop-thu', d), True)

    def so(self, dong, ten='An/So-quy-2026-11.xlsx', now=None):
        """Một sổ quỹ đã được toà Sổ Sách kiểm: kết quả nằm trong _kiem như khi chạy thật."""
        p = os.path.join(self.luu, '2026-11', '2026-11-16', ten)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(tram.csv_sang_xlsx(self.DAU + dong))
        return so_quy.soat(self.kiem, ten, 'An', p, [os.path.getsize(p), 1], now or self.T0)['kq']

    def test_so_quy_dem_rut_nop_ngan_hang_va_ton_quy_cuoi_tung_ngay(self):
        kq = so_quy.kiem(so_quy.doc_xlsx(tram.csv_sang_xlsx(self.DAU + '2026-11-03,Rút ngân hàng,Rút về quỹ,,20000000,,,,\n2026-11-03,Chi hoạt động,Xăng xe tải,,,1500000,,,\n'
                                                            '2026-11-10,Nộp ngân hàng,Nộp tiền bán hàng,,,5000000,,,\n2026-11-12,Rút ngân hàng,Rút thêm,,3000000,,,,\n')), datetime.date(2026, 11, 16))
        self.assertEqual((kq['so_sai'], kq['so_nhac'], kq['rut'], kq['nop'], kq['ton_cuoi']), (0, 0, 23000000, 5000000, 21500000))
        self.assertEqual(kq['ton_ngay'], [['2026-11-03', 23500000], ['2026-11-10', 18500000], ['2026-11-12', 21500000]])
        kq = so_quy.kiem(so_quy.doc_xlsx(tram.csv_sang_xlsx(self.DAU + '2026-11-03,Rút ngân hàng,Rút về quỹ,,,2000000,,,\n2026-11-04,Nộp ngân hàng,Nộp,,1000000,,,,\n')), datetime.date(2026, 11, 16))
        self.assertEqual([x['loi'] for x in kq['nhac']], ['Rút ngân hàng là tiền vào quỹ: ghi ở cột Thu.', 'Nộp ngân hàng là tiền ra khỏi quỹ: ghi ở cột Chi.'])
        self.assertEqual((kq['rut'], kq['nop']), (0, 0))                          # ghi sai cột thì không được tính là đã rút, đã nộp
        with open(os.path.join(srv.SQ_NGUON, 'mau-so-quy.csv'), encoding='utf-8') as f:
            self.assertIn('|Rút ngân hàng|Nộp ngân hàng|', f.readline())          # file mẫu của công ty có sẵn hai loại khoản này
        self.assertEqual([ngan_hang.so_tien(x) for x in ('15.000.000', '15,000,000 đ', ' 15000000 ', '0', '1 500 000 vnd', '15tr', '-5', '1.5', '', None, '9' * 15, '<b>')],
                         [15000000, 15000000, 15000000, 0, 1500000, None, None, None, None, None, None, None])

    def test_rut_nop_theo_ngan_hang_phai_khop_so_quy_va_tre_hai_ngay_moi_bao_thieu(self):
        now = self.T0
        g = lambda i, luc, chieu, tien: {'id': 'g%07d' % i, 'luc': luc, 'chieu': chieu, 'tien': tien, 'tk': '1'}     # noqa: E731
        gd = {x['id']: x for x in (g(1, '2026-11-03 09:00:00', 'ra', 20000000), g(2, '2026-11-10 09:00:00', 'vao', 5000000), g(3, '2026-11-16 08:00:00', 'ra', 3000000),
                                   g(4, '2026-11-05 09:00:00', 'ra', 7000000), g(5, '2026-10-20 09:00:00', 'ra', 4000000))}
        gt = {'g0000001': {'loai': 'Rút tiền mặt'}, 'g0000002': {'loai': 'Nộp tiền mặt'}, 'g0000003': {'loai': 'Rút tiền mặt'}, 'g0000004': {'loai': 'Chi lương'}, 'g0000005': {'loai': 'Rút tiền mặt'}}
        ket = ngan_hang.doi_chieu_ket(gd, gt, [], now)                           # chưa có sổ quỹ nào
        self.assertEqual([(k['thang'], k['co_so'], k['nh_rut'], k['nh_nop'], len(k['lech'])) for k in ket], [('2026-11', False, 23000000, 5000000, 2), ('2026-10', False, 4000000, 0, 1)])
        self.assertIn('chưa có sổ quỹ', ket[0]['lech'][0])
        du = [{'kq': self.so('2026-11-03,Rút ngân hàng,Rút về quỹ,,20000000,,,,\n2026-11-10,Nộp ngân hàng,Nộp,,,5000000,,,\n')}]
        k = ngan_hang.doi_chieu_ket(gd, gt, du, now)[0]                           # sổ ghi đủ hai khoản đã quá hai ngày; khoản rút sáng nay chưa ghi thì chưa bị báo
        self.assertEqual((k['co_so'], k['so_rut'], k['so_nop'], k['ton'], k['lech']), (True, 20000000, 5000000, 20000000, []))
        k = ngan_hang.doi_chieu_ket(gd, gt, du, now + 3 * 86400)[0]               # ba ngày sau vẫn chưa ghi khoản rút 3 triệu
        self.assertEqual(len(k['lech']), 1)
        self.assertTrue('sổ quỹ thiếu 3.000.000 đồng' in k['lech'][0] and 'Rút ngân hàng' in k['lech'][0])
        thieu = [{'kq': self.so('2026-11-03,Rút ngân hàng,Rút về quỹ,,15000000,,,,\n2026-11-10,Nộp ngân hàng,Nộp,,,6000000,,,\n')}]
        k = ngan_hang.doi_chieu_ket(gd, gt, thieu, now)[0]                        # rút 20 triệu mà sổ chỉ ghi 15; nộp 5 triệu mà sổ ghi 6
        self.assertEqual(len(k['lech']), 2)
        self.assertTrue('sổ quỹ thiếu 5.000.000 đồng' in k['lech'][0] and 'sổ quỹ ghi dư 1.000.000 đồng' in k['lech'][1])
        self.assertEqual(ngan_hang.doi_chieu_ket({}, {}, [], now), [])            # không có sổ, không có rút nộp: không có gì để so
        self.assertEqual((ngan_hang.ton_so(du, '2026-11-02'), ngan_hang.ton_so(du, '2026-11-05'), ngan_hang.ton_so(du, '2026-11-30'), ngan_hang.ton_so(du, '2026-12-01')),
                         (5000000, 25000000, 20000000, None))                     # tồn quỹ theo sổ tới hết từng ngày; tháng chưa có sổ thì không có số để so

    def test_kiem_ket_so_voi_so_quy_toi_het_ngay_dem_va_the_chi_co_so_dem(self):
        now, mo = self.T0, []
        ph = PhongNganHang(KHO, doc_khoa=lambda: '', ban=lambda: ['An'], mo=mo.append, ten_cong_ty=lambda: 'Công ty Thử')
        ngan_hang.them(ph.thu, {}, [ngan_hang.chuan(_gd(1, '2026-11-03 09:00:00', ra=20000000, du=80000000, nd='RUT TIEN'))], now - 86400)
        tt = ph.kiem(None, now)
        self.assertEqual(([x[0] for x in ph.lenh(tt)], tt['ket_co'], tt['dem_luc']), (['xem', 'kiem-ket'], False, 0))
        nh_bv._da_doc.clear()
        nh_bv.giai_trinh(os.path.join(KHO, 'Nhan-vien', 'An'), _gd(1, '')['id'], 'Rút tiền mặt', '', 'Kế toán An', now)
        self.so('2026-11-03,Rút ngân hàng,Rút về quỹ,,20000000,,,,\n2026-11-16,Chi hoạt động,Xăng xe tải,,,1500000,,,\n')
        cu = (srv.PHONG, srv.phong_tt.get('nganhang'))                           # đặt phòng thử vào máy chủ thử, để lệnh đi đúng đường từ trang
        srv.PHONG = [ph if p.ma == 'nganhang' else p for p in srv.PHONG]
        self.addCleanup(lambda: (setattr(srv, 'PHONG', cu[0]), srv.phong_tt.__setitem__('nganhang', cu[1])))
        tt = srv.phong_tt['nganhang'] = ph.kiem(tt, now)
        self.assertEqual((tt['cho'], tt['ket_co'], tt['ket_lech']), (0, True, 0))
        nut = next(p for p in srv.snapshot(0)['phong'] if p['ma'] == 'nganhang')['lenh']
        self.assertEqual([x for x in nut if x['ma'] == 'kiem-ket'], [{'ma': 'kiem-ket', 'nut': 'Ghi kiểm két', 'hoi': 'Đếm tiền mặt trong két rồi gõ số tiền đếm được, tính bằng đồng:'}])
        for xau in ('', 'mười lăm triệu', '15tr', '<script>'):
            self.assertIn('error', post('/api/act', {'do': 'phong', 'ma': 'nganhang', 'lenh': 'kiem-ket', 'gia_tri': xau})[1])
        self.assertFalse(os.path.exists(os.path.join(self.thu, 'kiem-ket.jsonl')))
        self.assertIn('msg', post('/api/act', {'do': 'phong', 'ma': 'nganhang', 'lenh': 'kiem-ket', 'gia_tri': '23.000.000'})[1])   # đếm được 23 triệu; sổ tới hết hôm nay còn 23.500.000
        with open(os.path.join(self.thu, 'kiem-ket.jsonl'), encoding='utf-8') as f:
            dem = [json.loads(x) for x in f]
        self.assertEqual([(x['dem'], x['ngay']) for x in dem], [(23000000, time.strftime('%Y-%m-%d'))])
        self.assertEqual([(x['dem'], x['ngay']) for x in ngan_hang.doc_kiem_ket(self.thu)], [(23000000, time.strftime('%Y-%m-%d'))])
        ket = [{'luc': now, 'ngay': '2026-11-16', 'dem': 23000000}]              # lần đếm thật mang ngày của máy đang chạy thử; phần so sánh dùng một lần đếm ngày cố định
        self.assertEqual([(x['so'], x['lech']) for x in ngan_hang.kiem_ket(ket, so_quy.liet_ke(self.kiem))], [(23500000, -500000)])   # sổ tới hết ngày đếm còn 23.500.000: két thiếu 500.000
        self.assertEqual([(x['so'], x['lech']) for x in ngan_hang.kiem_ket([dict(ket[0], ngay='2026-12-02')], so_quy.liet_ke(self.kiem))], [(None, None)])   # tháng chưa có sổ quỹ thì không có số để so
        du = [{'kq': self.so('2026-11-03,Rút ngân hàng,Rút,,20000000,,,,\n2026-11-16,Chi hoạt động,Xăng,,,1500000,,,\n2026-11-16,Chi hoạt động,Mua văn phòng phẩm,,,500000,,,\n2026-11-17,Chi hoạt động,Hôm sau,,,900000,,,\n')}]
        self.assertEqual([(x['so'], x['lech']) for x in ngan_hang.kiem_ket(ket, du)], [(23000000, 0)])    # kế toán ghi bù khoản của ngày đếm thì hết lệch; khoản ngày hôm sau không làm lệch lại
        tt = dict(tt, noi=True, ok=True)
        the = json.dumps([tt, ph.the(tt, now), ph.can_de_y(tt, now)], ensure_ascii=False)
        self.assertTrue('Két tiền mặt: rút, nộp khớp với sổ quỹ; chưa kiểm két lần nào.' in the and '20000000' not in the and '20.000.000' not in the)
        lech = dict(tt, ket_lech=2, dem_luc=now, dem_lech=True, dem_so=True)
        self.assertEqual([w['ma'] for w in ph.can_de_y(lech, now)], ['nganhang-ket', 'nganhang-dem'])
        self.assertEqual((ph.the(lech, now)['pill'], ph.the(lech, now)['st']), ('Két lệch', 'wait'))
        self.assertIn('kiểm két lần cuối ngày 16/11, lệch với sổ quỹ', ph.the(lech, now)['detail'])
        trang = ngan_hang.trang(ph._gd, ph._gt, now, 'Công ty Thử', ngan_hang.doi_chieu_ket(ph._gd, ph._gt, du, now), ngan_hang.kiem_ket(ket + [dict(ket[0], dem=22000000, luc=now + 60)], du))
        self.assertTrue('Két tiền mặt' in trang and 'két thiếu 1.000.000' in trang and '>khớp<' in trang and '<script' not in trang)

    def test_ban_quy_trinh_da_cai_con_nguyen_ban_goc_cu_thi_duoc_thay_ban_cong_ty_da_sua_thi_khong(self):
        dich = os.path.join(srv.KN_CHUNG, 'so-quy')
        shutil.rmtree(dich, ignore_errors=True)
        self.addCleanup(shutil.rmtree, dich, True)
        self.assertEqual(srv.so_quy_nang(), 0)                                    # chưa cài thì không có gì để thay
        self.assertIn('msg', srv.so_quy_cai())
        self.assertEqual(srv.so_quy_nang(), 0)                                    # vừa cài bản mới nhất
        import hashlib
        cu = b'ban goc cu cua mau\n'
        srv.SQ_BAN_CU, giu = {'mau-so-quy.csv': (hashlib.sha256(cu).hexdigest(),), 'SKILL.md': ('0' * 64,)}, srv.SQ_BAN_CU
        self.addCleanup(setattr, srv, 'SQ_BAN_CU', giu)
        with open(os.path.join(dich, 'mau-so-quy.csv'), 'wb') as f:
            f.write(b'\xef\xbb\xbf' + cu.replace(b'\n', b'\r\n'))            # bản gốc cũ, qua Windows nên có BOM và xuống dòng kiểu Windows
        with open(os.path.join(dich, 'SKILL.md'), 'a', encoding='utf-8') as f:
            f.write('\nCông ty tự thêm: phiếu chi phải có chữ ký.\n')              # tờ hướng dẫn thì công ty đã sửa
        self.assertEqual(srv.so_quy_nang(), 1)
        with open(os.path.join(dich, 'mau-so-quy.csv'), encoding='utf-8') as f:
            self.assertIn('Rút ngân hàng', f.read())
        with open(os.path.join(dich, 'SKILL.md'), encoding='utf-8') as f:
            self.assertIn('Công ty tự thêm', f.read())                            # bản công ty đã sửa không bị đụng tới
        self.assertEqual(sorted(os.listdir(dich)), ['SKILL.md', 'mau-so-quy.csv'])
        self.assertEqual(srv.so_quy_nang(), 0)
        with open(os.path.join(srv.HERE, 'quy-trinh', 'so-quy', 'SKILL.md'), 'rb') as f:
            self.assertNotIn(hashlib.sha256(f.read().replace(b'\r\n', b'\n')).hexdigest(), giu['SKILL.md'])   # bản gốc hiện tại không nằm trong danh sách bản cũ
