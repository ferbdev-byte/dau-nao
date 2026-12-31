# -*- coding: utf-8 -*-
"""B265a: cầu nối máy chủ với bot Zalo (thienkhu/zalo_bot.py, may_chu/zalo_bot.py, cổng /api/zalo).

Tên người, bàn, uid trong tệp này đều là giả. Người A, Người B lấy tệp thẳng (B là người duyệt); Người D chỉ được xin, xem được tài liệu;
Người F chỉ được xin, không xem tài liệu. Tệp nằm trong bản Drive công ty máy chủ giữ (Luu-tru\\_Drive\\Cong-ty).
Chạy: python van-phong/test_server.py test_b265_zalo_bot"""
from khung import *  # noqa: F401,F403
from unittest import mock

from thienkhu import tai_lieu, zalo_bot as zb  # noqa: E402

UID_A, UID_B, UID_D, UID_F, UID_LA = '9000000001', '9000000002', '9000000004', '9000000006', '9000000099'
BANG = {'nguoi': [
    {'uid': 'zca:' + UID_A, 'ten': 'Người A', 'ban': 'SepA', 'lay_tep': True, 'xem_tai_lieu': True, 'xem_host': 'day_du'},
    {'uid': UID_B, 'ten': 'Người B', 'ban': 'SepB', 'lay_tep': True, 'xem_tai_lieu': True, 'duyet': True, 'xem_host': 'tom_tat'},
    {'uid': UID_D, 'ten': 'Người D', 'lay_tep': False, 'xem_tai_lieu': True},
    {'uid': UID_F, 'ten': 'Người F', 'lay_tep': False, 'xem_tai_lieu': False},
]}
SO_DO = {'v': 1, 'loai_viec': [], 'hoc_tu_nhan': [], 'nguoi': [{'ten': 'Người A', 'quyen': 'cao-nhat', 'ban': ['SepA'], 'vai_tro': '', 'cap_tren': '', 'phu_trach': ''},
                   {'ten': 'Người B', 'quyen': 'cao-nhat', 'ban': ['SepB'], 'vai_tro': '', 'cap_tren': '', 'phu_trach': ''},
                   {'ten': 'Người D', 'quyen': 'thuong', 'ban': ['NvD'], 'vai_tro': '', 'cap_tren': '', 'phu_trach': ''}]}
KHOA = 'k' * 40 + '0123456789abcdef'


class ZaloQuyTac(unittest.TestCase):
    def test_bang_noi_loc_uid(self):
        ds = zb.doc_nguoi({'nguoi': BANG['nguoi'] + [{'uid': 'abc', 'ten': 'X'}, {'uid': '123', 'ten': 'Ngắn'}, {'uid': UID_LA, 'ten': ''},
                                                     {'uid': '9000000007', 'ten': 'Trùng 1'}, {'uid': '9000000007', 'ten': 'Trùng 2'}]})
        self.assertEqual([x['uid'] for x in ds], [UID_A, UID_B, UID_D, UID_F])
        self.assertIsNone(zb.tim(ds, UID_LA))
        self.assertEqual(zb.tim(ds, 'zca:' + UID_A)['ten'], 'Người A')
        self.assertFalse(ds[2]['lay_tep'])
        self.assertTrue(zb.la_nguoi_duyet(ds, 'người b'))
        self.assertFalse(zb.la_nguoi_duyet(ds, 'Người A'))
        self.assertEqual(zb.doc_nguoi(None), [])

    def test_co_khong_gioi_han_chi_nhan_dung_true_con_nguoi_khac_giu_gioi_han(self):
        ds = zb.doc_nguoi({'nguoi': [{'uid': UID_A, 'ten': 'Người A', 'khong_gioi_han': True}, {'uid': UID_B, 'ten': 'Người B', 'khong_gioi_han': 'true'},
                                     {'uid': UID_D, 'ten': 'Người D', 'khong_gioi_han': 1}, {'uid': UID_F, 'ten': 'Người F'}]})
        self.assertEqual([x['khong_gioi_han'] for x in ds], [True, False, False, False])
        now = luc_an_toan(3600)
        so = [{'luc': now - 60 - i, 'uid': u, 'viec': 'gui_tep'} for u in (UID_A, UID_B) for i in range(zb.TRAN_NGAY + 5)]
        self.assertTrue(zb.con_luot(so, UID_A, now, True))                # có cờ: gửi quá 20 vẫn được
        self.assertFalse(zb.con_luot(so, UID_B, now, False))              # không cờ: vẫn dừng ở 20
        self.assertFalse(zb.con_luot(so, UID_B, now))                     # gọi kiểu cũ (không truyền cờ) giữ nguyên giới hạn
        so += [{'luc': now - 10, 'uid': u, 'viec': 'tu_choi', 'ly': 'qua_han_muc'} for u in (UID_A, UID_B)]
        self.assertEqual(zb.bi_chan(so, now), {UID_A: zb.TRAN_NGAY + 5, UID_B: zb.TRAN_NGAY + 5})
        self.assertEqual(zb.bi_chan(so, now, {UID_A}), {UID_B: zb.TRAN_NGAY + 5})   # dòng từ chối cũ của người có cờ không còn báo chặn

    def test_gioi_han_ngay_va_go_chan(self):
        now = luc_an_toan(3600)
        so = [{'luc': now - 60 - i, 'uid': UID_A, 'viec': 'gui_tep'} for i in range(zb.TRAN_NGAY)]
        so.append({'luc': now - 86400, 'uid': UID_B, 'viec': 'gui_tep'})
        self.assertFalse(zb.con_luot(so, UID_A, now))
        self.assertTrue(zb.con_luot(so, UID_B, now))
        self.assertEqual(zb.bi_chan(so, now), {})                         # chạm giới hạn mà chưa xin thêm: chưa báo
        so.append({'luc': now - 10, 'uid': UID_A, 'viec': 'tu_choi', 'ly': 'qua_han_muc'})
        self.assertEqual(zb.bi_chan(so, now), {UID_A: zb.TRAN_NGAY})
        so.append({'luc': now - 5, 'uid': UID_A, 'viec': 'mo_chan'})
        self.assertTrue(zb.con_luot(so, UID_A, now))
        self.assertEqual(zb.bi_chan(so, now), {})
        self.assertTrue(zb.con_luot(so[:-2], UID_A, now + 86400))         # 0h hôm sau: tính lại

    def test_cau_tim_va_so_chon(self):
        self.assertEqual(zb.cau_tim('gửi anh file hợp đồng Tuấn Phát giúp em nhé'), 'hợp đồng Tuấn Phát')
        self.assertEqual(zb.cau_tim('cho xin tệp báo giá tháng 12'), 'báo giá tháng 12')
        for chu, so in (('2', 2), ('số 3', 3), ('chọn 1', 1), ('lấy số 2', 2), ('hợp đồng 2', None), ('', None)):
            self.assertEqual(zb.so_chon(chu), so, chu)


class ZaloCong(unittest.TestCase):
    def setUp(self):
        self.kho = tempfile.mkdtemp(prefix='b265-', dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        self.nk = os.path.join(self.kho, 'Nhat-ky')
        d = os.path.join(self.kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC)
        viet(os.path.join(d, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': 'Cong-ty'}]}))
        viet(os.path.join(d, 'Cong-ty', 'HD_TuanPhat_2026-12-01.txt'), 'HỢP ĐỒNG MUA BÁN\nThép Tuấn Phát, giao hàng trong 10 ngày.')
        viet(os.path.join(d, 'Cong-ty', 'BG_HoaPhat_thang12.txt'), 'BÁO GIÁ\nHoà Phát tháng 12 bản một')
        viet(os.path.join(d, 'Cong-ty', 'BG_HoaPhat_thang12_sua.txt'), 'BÁO GIÁ\nHoà Phát tháng 12 bản sửa')
        viet(os.path.join(d, 'Cong-ty', 'Bang luong Hoa Phat T12.txt'), 'BẢNG LƯƠNG\nHoà Phát thực lĩnh')
        viet(os.path.join(d, 'Cong-ty', '02_BaoCao_DaDuyet', 'Thanh ly Kim Long.txt'), 'BIÊN BẢN THANH LÝ Kim Long')
        viet(os.path.join(d, 'Cong-ty', 'Ban ve Minh Chau.txt'), 'BẢN VẼ Minh Châu ' + 'x' * (2 * 1024 * 1024))
        tai_lieu.quet(self.kho, self.db)
        self.anh = os.path.join(self.kho, 'anh')
        viet(os.path.join(self.anh, 'nhom1', '2026-12-29', 'a1.jpg'), 'anh')
        self.khoa = os.path.join(self.kho, 'khoa.txt')
        viet(self.khoa, KHOA)
        viet(os.path.join(self.kho, 'zalo-nguoi.json'), json.dumps(BANG, ensure_ascii=False))
        self.sl = []
        Z = mc.zalo_bot
        for o, k, v in ((Z, 'KHO', self.kho), (Z, 'LOG_DIR', self.nk), (Z, 'ZB_XIN', os.path.join(self.nk, 'zalo-xin.json')),
                        (Z, 'ZB_NGUOI', os.path.join(self.kho, 'zalo-nguoi.json')), (Z, 'ZB_KHOA', self.khoa),
                        (Z, 'ZB_ANH', os.path.normcase(os.path.abspath(self.anh))), (mc.tai_lieu, 'TL_DB', self.db),
                        (tai_lieu, 'SEP', lambda ban: ban in ('SepA', 'SepB')), (tai_lieu, 'CHINH', None), (tai_lieu, 'PHAN_QUYEN', lambda: {}),
                        (tai_lieu, 'CHUNG', None), (tai_lieu, 'DRIVE_CHUNG', None), (tai_lieu, 'HOC', None),
                        (mc.duyet, 'sl_ghi', lambda ban, ten, cach, now=None: self.sl.append((ban, ten, cach))),
                        (mc.giao_nguoi, 'so_do', lambda: json.loads(json.dumps(SO_DO))),
                        (mc.xin_tai_lieu, 'XL_SO', os.path.join(self.nk, 'xin-tai-lieu.json'))):
            p = mock.patch.object(o, k, v)
            p.start()
            self.addCleanup(p.stop)
        Z.ZB.update(so=None, chon={})
        self.addCleanup(Z.ZB.update, so=None, chon={})
        self.now = luc_an_toan(3600)

    def goi(self, loai, uid=UID_A, khoa=KHOA, **k):
        return mc.zalo_bot.zb_api(khoa, dict(k, loai=loai, uid=uid), self.now)

    def so(self):
        with open(mc.zalo_bot._tep_so(self.now), encoding='utf-8') as f:
            return [json.loads(x) for x in f]

    def test_khoa_sai_hay_thieu_tep_khoa_thi_tu_choi(self):
        self.assertEqual(self.goi('tim_tep', khoa='sai', q='hợp đồng Tuấn Phát'), (401, {'error': 'khoa_sai'}))
        self.assertEqual(self.goi('tim_tep', khoa='', q='hợp đồng Tuấn Phát')[0], 401)
        os.remove(self.khoa)
        self.assertEqual(self.goi('tim_tep', q='hợp đồng Tuấn Phát')[0], 401)
        self.assertEqual(self.sl, [])

    # ---- B265a-3: tóm tắt về Host, chỉ đọc, chia mức xem theo xem_host ----
    GIA = {'luc': 1.0, 'may': {'cpu_5_phut_pct': 12.0, 'ram_pct': 40}, 'orca': {'so_kho': 3, 'so_cay_lam_viec': 9, 'so_dang_chay': 1, 'dang_nhap': [], 'dang_chay': [{'kho': 'k', 'nhanh': 'b1'}]},
           'tep': {'tong': 7, 'theo_khu': {'Chung': 7}},
           'skill': {'tong': 3, 'nhom': {'nguoi_dung': {'so': 2, 'ten': ['x1', 'x2'], 'con': 0}, 'plugin': {'so': 1, 'ten': ['p1'], 'con': 0}}, 'quet_gan_nhat': '31/12 06:13 sach: 43'}}

    def host(self, uid):
        with mock.patch.object(mc.host_tom_tat, 'ht_tom_tat', return_value=self.GIA) as m:
            r = self.goi('host_tom_tat', uid=uid)
        return r, m

    def test_host_tom_tat_theo_muc_xem(self):
        (code, r), _ = self.host(UID_A)
        self.assertEqual((code, r['host']['muc']), (200, 'day_du'))
        self.assertEqual(r['host']['skill']['nhom']['nguoi_dung']['ten'], ['x1', 'x2'])
        self.assertEqual(r['host']['orca']['dang_chay'], [{'kho': 'k', 'nhanh': 'b1'}])
        (code, r), _ = self.host(UID_B)                                            # sếp: số lượng và tình trạng chung, không tên skill, không tên nhánh
        h = r['host']
        self.assertEqual(h['muc'], 'tom_tat')
        self.assertEqual(h['skill'], {'tong': 3, 'nhom': {'nguoi_dung': 2, 'plugin': 1}, 'quet_gan_nhat': '31/12 06:13 sach: 43'})
        self.assertEqual(h['orca'], {'so_kho': 3, 'so_dang_chay': 1})
        self.assertEqual(h['tep'], {'tong': 7})
        self.assertEqual(h['may'], self.GIA['may'])
        self.assertNotIn('b1', json.dumps(h))

    def test_host_tom_tat_nguoi_khac_khong_xem(self):
        for uid in (UID_D, UID_F, UID_LA):                                          # có tên trong bảng nhưng không có xem_host, hay người lạ
            (code, r), m = self.host(uid)
            self.assertEqual((code, r), (200, {'khong_quyen': True}))
            m.assert_not_called()
        self.assertEqual(self.goi('host_tom_tat', khoa='sai', uid=UID_A)[0], 401)
        self.assertEqual([x['ly'] for x in self.so() if x['tep'] == 'host_tom_tat'], ['khong_duoc_xem_host'] * 2)   # Người D và F; người lạ ghi theo luật cũ

    def test_host_tom_tat_quy_tac_thuan(self):
        d = zb.doc_nguoi({'nguoi': [{'uid': UID_A, 'ten': 'A', 'xem_host': 'day_du'}, {'uid': UID_B, 'ten': 'B', 'xem_host': 'toan_quyen'},
                                    {'uid': UID_D, 'ten': 'D'}]})
        self.assertEqual([x['xem_host'] for x in d], ['day_du', '', ''])           # giá trị lạ hay thiếu là không xem được
        self.assertIsNone(zb.host_theo_quyen(self.GIA, ''))
        r = zb.host_theo_quyen({'luc': 2, 'skill': None, 'tep': None, 'may': None, 'orca': None}, 'tom_tat')   # nguồn nào đọc lỗi thì phần đó None, không văng
        self.assertEqual((r['skill'], r['tep'], r['orca']), (None, None, None))

    def test_host_tom_tat_nguon_that(self):
        H = mc.host_tom_tat
        goc = os.path.join(self.kho, 'home')
        for duong in (('.claude', 'skills', 'nd1'), ('.claude', 'skills', 'nd2'), ('.claude', 'plugins', 'cache', 'cho', 'pl', '1.0', 'skills', 'p1'),
                      ('.claude', 'plugins', 'cache', 'cho', 'pl', '2.0', 'skills', 'p1')):          # hai bản của một plugin: đếm một
            viet(os.path.join(goc, *duong, 'SKILL.md'), '# x')
        viet(os.path.join(self.kho, '_DAU-NAO', '.claude', 'skills', 'da1', 'SKILL.md'), '# x')
        os.makedirs(os.path.join(goc, '.claude', 'skills', 'khong-co-skill-md'))
        log = os.path.join(self.kho, 'quet.log')
        viet(log, '30/12 06:13 sach: 42\n31/12 06:13 sach: 43 thu muc skill/plugin\n')
        lenh = {'tasklist': '"pythonw.exe","1","x"\n"node.exe","2","x"\n"node.exe","3","x"\n',
                'orca': json.dumps({'result': {'worktrees': [{'repoId': 'r1', 'repo': 'dau-nao', 'branch': 'b1', 'status': 'working', 'path': 'C:/x/secret'},
                                                              {'repoId': 'r1', 'repo': 'dau-nao', 'branch': 'main', 'status': 'inactive'},
                                                              {'repoId': 'r2', 'repo': 'web', 'branch': 'b2', 'status': 'inactive'}]}})}
        with mock.patch.multiple(H, HT_NHA=goc, KHO=self.kho, HT_QUET_LOG=log, HT_ORCA='orca', _nho={}), \
             mock.patch.object(H.may_tinh, '_lenh', side_effect=lambda a, *_: lenh['tasklist' if a[0] == 'tasklist' else 'orca']), \
             mock.patch.object(mc.suc_khoe, 'api', return_value={'may': {'cpu5': 9.5, 'ram': 30, 'bat_luc': 5, 'o': [{'o': 'C:', 'trong': 100}]},
                                                                  'su_kien': {'xanh': {'tuan': 1, 'cuoi': 7.0}}, 'internet': True}):
            t = H.ht_tom_tat(self.now)
            with mock.patch.object(H.may_tinh, '_lenh', side_effect=AssertionError('lời gọi chỉ đọc bộ nhớ, không chạy lệnh')):
                t0 = time.time()
                self.assertEqual(H.ht_tom_tat(self.now)['orca'], t['orca'])        # lần sau chỉ đọc bộ nhớ đệm: nhanh, không chạy lệnh
                self.assertLess(time.time() - t0, 0.3)
        sk = t['skill']
        self.assertEqual((sk['tong'], sk['nhom']['nguoi_dung']['so'], sk['nhom']['plugin']['so'], sk['nhom']['du_an']['so']), (4, 2, 1, 1))
        self.assertEqual(sk['quet_gan_nhat'], '31/12 06:13 sach: 43 thu muc skill/plugin')
        self.assertEqual(t['tep']['tong'], 6)
        self.assertEqual(t['may']['man_hinh_xanh'], {'trong_7_ngay': 1, 'gan_nhat': 7.0})
        self.assertEqual((t['may']['dich_vu_dang_chay']['Máy chủ điều hành'], t['may']['dich_vu_dang_chay']['Tiến trình Node (trợ lý Zalo, công cụ)'],
                          t['may']['dich_vu_dang_chay']['Claude']), (1, 2, 0))
        self.assertEqual(t['orca'], {'so_kho': 2, 'so_cay_lam_viec': 3, 'dang_chay': [{'kho': 'dau-nao', 'nhanh': 'b1'}], 'so_dang_chay': 1})
        self.assertNotIn('secret', json.dumps(t))                                    # không đường dẫn
        with mock.patch.multiple(H, _nho={}), mock.patch.object(H.may_tinh, '_lenh', return_value=None), mock.patch.object(mc.suc_khoe, 'api', side_effect=OSError):
            self.assertIsNone(H.ht_tom_tat(self.now)['orca'])                           # nguồn lỗi: phần đó None, các phần khác vẫn có
            self.assertIsNone(H.ht_tom_tat(self.now)['may'])

    def test_mot_tep_khop_ro_gui_dung_tep_va_ghi_so(self):
        code, r = self.goi('tim_tep', q='gửi anh file hợp đồng Tuấn Phát', toi_da_mb=100)
        self.assertEqual(code, 200)
        self.assertEqual(len(r['gui']), 1, r)
        self.assertTrue(r['gui'][0]['duong'].endswith('HD_TuanPhat_2026-12-01.txt'))
        self.assertTrue(os.path.isfile(r['gui'][0]['duong']))
        self.assertEqual(self.sl, [('SepA', r['gui'][0]['ten'], 'zalo')])
        d = self.so()[-1]
        self.assertEqual((d['uid'], d['viec'], d['nguoi']), (UID_A, 'gui_tep', 'Người A'))

    def test_nhieu_tep_gan_giong_cho_chon_khong_doan(self):
        _, r = self.goi('tim_tep', q='báo giá Hoà Phát tháng 12')
        self.assertNotIn('gui', r)
        self.assertIn('1. ', r['chu'])
        self.assertIn('2. ', r['chu'])
        self.assertNotIn('luong', zb.kd(r['chu']))                        # giấy tờ kín không tới tay ai qua Zalo
        _, r2 = self.goi('chon', q='9')
        self.assertIn('Chọn số từ 1', r2['chu'])
        _, r2 = self.goi('chon', q='2')
        self.assertEqual(len(r2['gui']), 1)
        self.assertEqual(self.goi('chon', q='2')[1], {'chu': ''})          # danh sách đã dùng
        self.assertEqual(self.goi('chon', uid=UID_B, q='1')[1], {'chu': ''})   # danh sách của người khác không dùng được

    def test_khong_co_thi_noi_khong_co(self):
        for q in ('hợp đồng Kim Long', 'thanh lý Kim Long'):                 # tệp chỉ nằm trong 02_BaoCao_DaDuyet: chủ không cho mở
            _, r = self.goi('tim_tep', q=q)
            self.assertIn('không có tệp', r['chu'].lower(), r)
            self.assertNotIn('gui', r)                                    # khớp lỏng (chỉ chữ "hợp đồng"): chỉ nêu tệp gần nhất, không gửi thay
            self.assertNotIn('Thanh ly Kim Long.txt', r['chu'])
        self.assertEqual(self.so()[-1]['viec'], 'khong_co')

    def test_tu_khong_ton_tai_thi_khong_vo_tep_khac(self):
        # "xyz", "2030" không có ở tài liệu nào: máy nới câu (bỏ từ đó) sẽ ra tệp Tuấn Phát / Hoà Phát không liên quan, bot phải nói không có
        for q in ('hợp đồng Tuấn Phát xyz', 'báo giá Hoà Phát năm 2030'):
            _, r = self.goi('tim_tep', q=q)
            self.assertIn('Máy chủ không có tệp nào khớp', r['chu'], q)
            self.assertNotIn('gui', r)
            self.assertNotIn('1. ', r['chu'])
            self.assertEqual(self.so()[-1]['viec'], 'khong_co')
        _, r = self.goi('hoi_tai_lieu', q='hợp đồng Tuấn Phát xyz')                  # hỏi nội dung cũng không lấy tệp thay
        self.assertEqual(r, {'ds': []})
        _, r = self.goi('tim_tep', q='hợp đồng Tuấn Phát')                          # câu đủ từ vẫn gửi như cũ
        self.assertEqual(len(r['gui']), 1)

    def test_cau_nem_mot_nam_khong_tep_nao_co_thi_khong_co(self):
        _, r = self.goi('tim_tep', q='hợp đồng Tuấn Phát năm 2030')                 # tệp Tuấn Phát mang năm 2026, không có tệp năm 2030
        self.assertIn('Máy chủ không có tệp nào khớp', r['chu'])
        self.assertNotIn('gui', r)
        _, r = self.goi('tim_tep', q='hợp đồng Tuấn Phát năm 2026')
        self.assertEqual(len(r['gui']), 1)

    def test_tep_qua_lon_thi_bao(self):
        _, r = self.goi('tim_tep', q='bản vẽ Minh Châu', toi_da_mb=1)
        self.assertNotIn('gui', r)
        self.assertIn('quá giới hạn 1 MB', r['chu'])
        self.assertEqual(self.so()[-1]['ly'], 'qua_lon')

    def test_uid_gia_doi_ten_khong_lay_duoc(self):
        # người lạ đặt tên Zalo trùng tên người được lấy tệp: máy chủ chỉ xét uid
        _, r = self.goi('tim_tep', uid=UID_LA, q='hợp đồng Tuấn Phát', ten='Người A')
        self.assertEqual(r, {'khong_quyen': True})
        d = self.so()[-1]
        self.assertEqual((d['uid'], d['viec'], d['ly']), (UID_LA, 'tu_choi', 'khong_trong_bang'))
        self.assertEqual(self.sl, [])
        # bot hỏi 'ai' kèm câu xin (đường bot thật đi): cũng ghi sổ từ chối; hỏi 'ai' trơn thì không
        n = len(self.so())
        self.assertEqual(self.goi('ai', uid=UID_LA)[1], {'khong_quyen': True})
        self.assertEqual(len(self.so()), n)
        self.goi('ai', uid=UID_LA, q='gửi hợp đồng Tuấn Phát')
        self.assertEqual((self.so()[-1]['viec'], self.so()[-1]['tep']), ('tu_choi', 'gửi hợp đồng Tuấn Phát'))

    def test_nguoi_co_khong_gioi_han_gui_qua_20_lan_nguoi_khac_van_dung_o_20(self):
        for _ in range(zb.TRAN_NGAY):                                     # A chạm 20 khi chưa có cờ: bị chặn, báo Cần để ý
            self.goi('tim_tep', q='hợp đồng Tuấn Phát')
        self.assertNotIn('gui', self.goi('tim_tep', q='hợp đồng Tuấn Phát')[1])
        self.assertEqual([x['ma'] for x in mc.zalo_bot.zb_can_de_y(self.now)], ['zalo-chan-' + UID_A])
        b = json.loads(json.dumps(BANG))
        b['nguoi'][0]['khong_gioi_han'] = True                            # chủ bật cờ cho A (sửa tệp bảng nối, không cần khởi động lại)
        viet(os.path.join(self.kho, 'zalo-nguoi.json'), json.dumps(b, ensure_ascii=False))
        for _ in range(zb.TRAN_NGAY + 5):
            self.assertIn('gui', self.goi('tim_tep', q='hợp đồng Tuấn Phát')[1])
        self.assertIn('gui', self.goi('gui_anh', ds=[os.path.join(self.anh, 'nhom1', '2026-12-29', 'a1.jpg')], mo_ta='ảnh nhóm 1')[1])
        self.assertEqual(mc.zalo_bot.zb_can_de_y(self.now), [])           # dòng từ chối cũ của A không còn báo chặn
        for _ in range(zb.TRAN_NGAY):                                     # B không cờ: vẫn dừng ở 20
            self.assertIn('gui', self.goi('tim_tep', uid=UID_B, q='hợp đồng Tuấn Phát')[1])
        _, r = self.goi('tim_tep', uid=UID_B, q='hợp đồng Tuấn Phát')
        self.assertNotIn('gui', r)
        self.assertIn('đủ %d' % zb.TRAN_NGAY, r['chu'])

    def test_qua_20_lan_ngung_toi_0h_va_go_chan(self):
        for _ in range(zb.TRAN_NGAY):
            self.assertIn('gui', self.goi('tim_tep', q='hợp đồng Tuấn Phát')[1])
        _, r = self.goi('tim_tep', q='hợp đồng Tuấn Phát')
        self.assertNotIn('gui', r)
        self.assertIn('đủ %d' % zb.TRAN_NGAY, r['chu'])
        w = mc.zalo_bot.zb_can_de_y(self.now)
        self.assertEqual([x['ma'] for x in w], ['zalo-chan-' + UID_A])
        self.assertIn('Người A', w[0]['text'])
        self.assertEqual(w[0]['do'], {'do': 'zalo_mo', 'uid': UID_A})
        self.assertIn('msg', mc.zalo_bot.mo_chan(UID_A, self.now + 1))
        self.assertEqual(mc.zalo_bot.zb_can_de_y(self.now + 1), [])
        self.assertIn('gui', mc.zalo_bot.zb_api(KHOA, {'loai': 'tim_tep', 'uid': UID_A, 'q': 'hợp đồng Tuấn Phát'}, self.now + 2)[1])
        self.assertIn('error', mc.zalo_bot.mo_chan(UID_LA, self.now))

    def test_nguoi_chi_xin_tao_yeu_cau_nguoi_duyet_bam_tren_ban_viec(self):
        _, r = self.goi('tim_tep', uid=UID_D, q='hợp đồng Tuấn Phát')
        self.assertEqual(r, {'chu': 'Đã gửi yêu cầu cho người duyệt.'})
        self.assertEqual(self.sl, [])                                     # chưa gửi tệp nào
        self.assertIn('rồi', self.goi('tim_tep', uid=UID_D, q='hợp đồng Tuấn Phát')[1]['chu'])    # xin lại thì gộp
        self.assertEqual(mc.zalo_bot.viec(self.now), {'ds': []})
        # người duyệt (Người B) thấy yêu cầu trong "Cần tôi duyệt"; Người A (sếp nhưng không được giao duyệt Zalo) không thấy
        ds_b = mc.xin_tai_lieu.kenh('SepB', 'xin_ds', {}, self.now)
        zl = [v for v in ds_b['can_duyet'] if v['ma'].startswith('zl-')]
        self.assertEqual([(v['nguoi'], v['tt'], v['bp_ten']) for v in zl], [('Người D', 'cho', 'Qua Zalo')])
        self.assertFalse([v for v in mc.xin_tai_lieu.kenh('SepA', 'xin_ds', {}, self.now)['can_duyet'] if v['ma'].startswith('zl-')])
        ma = zl[0]['ma']
        self.assertIn('error', mc.xin_tai_lieu.kenh('SepA', 'xin_bam', {'ma': ma, 'q': 'dong-y'}, self.now))
        self.assertIn('error', mc.xin_tai_lieu.kenh('NvD', 'xin_bam', {'ma': ma, 'q': 'dong-y'}, self.now))
        r = mc.xin_tai_lieu.kenh('SepB', 'xin_bam', {'ma': ma, 'q': 'dong-y'}, self.now)
        self.assertEqual(r.get('tt'), 'dong-y', r)
        self.assertIn('error', mc.xin_tai_lieu.kenh('SepB', 'xin_bam', {'ma': ma, 'q': 'tu-choi', 'ly': 'đổi ý rồi'}, self.now))
        v = mc.zalo_bot.viec(self.now)['ds']
        self.assertEqual([(x['uid'], len(x['gui'])) for x in v], [(UID_D, 1)])       # gửi vào tin riêng của chính người xin
        self.assertTrue(v[0]['gui'][0]['duong'].endswith('HD_TuanPhat_2026-12-01.txt'))
        self.assertEqual(self.sl[-1][2], 'zalo')
        self.assertEqual(mc.zalo_bot.viec(self.now), {'ds': []})                       # mỗi việc ra một lần

    def _xin_duyet_sau_20_lan(self, co_khong_gioi_han):
        b = json.loads(json.dumps(BANG))
        b['nguoi'][2]['khong_gioi_han'] = co_khong_gioi_han                # Người D chỉ được xin
        viet(os.path.join(self.kho, 'zalo-nguoi.json'), json.dumps(b, ensure_ascii=False))
        p = zb.tim(mc.zalo_bot.nguoi(), UID_D)
        for _ in range(zb.TRAN_NGAY):
            mc.zalo_bot.ghi('gui_tep', p, self.now - 30, 'x')
        self.goi('tim_tep', uid=UID_D, q='hợp đồng Tuấn Phát')
        ma = next(v['ma'] for v in mc.xin_tai_lieu.kenh('SepB', 'xin_ds', {}, self.now)['can_duyet'] if v['ma'].startswith('zl-'))
        self.assertEqual(mc.xin_tai_lieu.kenh('SepB', 'xin_bam', {'ma': ma, 'q': 'dong-y'}, self.now).get('tt'), 'dong-y')
        return mc.zalo_bot.viec(self.now)['ds']

    def test_yeu_cau_da_duyet_cua_nguoi_co_khong_gioi_han_van_gui_sau_20_lan(self):
        v = self._xin_duyet_sau_20_lan(True)
        self.assertEqual([(x['uid'], len(x['gui'])) for x in v], [(UID_D, 1)])

    def test_yeu_cau_da_duyet_cua_nguoi_khong_co_co_dung_o_20_lan(self):
        v = self._xin_duyet_sau_20_lan(False)
        self.assertEqual([(x['uid'], x['gui']) for x in v], [(UID_D, [])])
        self.assertIn('đủ %d' % zb.TRAN_NGAY, v[0]['chu'])

    def test_tu_choi_bao_mot_dong(self):
        self.goi('tim_tep', uid=UID_F, q='hợp đồng Tuấn Phát')
        ma = next(v['ma'] for v in mc.zalo_bot.can_duyet({'ten': 'Người B'}))
        self.assertIn('error', mc.zalo_bot.bam({'ten': 'Người B'}, {'ma': ma, 'q': 'tu-choi', 'ly': ''}, self.now))
        self.assertEqual(mc.zalo_bot.bam({'ten': 'Người B'}, {'ma': ma, 'q': 'tu-choi', 'ly': 'chưa cần'}, self.now), {'ma': ma, 'tt': 'tu-choi'})
        v = mc.zalo_bot.viec(self.now)['ds']
        self.assertEqual((v[0]['uid'], v[0]['gui']), (UID_F, []))
        self.assertIn('không được duyệt: chưa cần', v[0]['chu'])

    def test_hoi_noi_dung_theo_quyen(self):
        _, r = self.goi('hoi_tai_lieu', uid=UID_D, q='hợp đồng Tuấn Phát')
        self.assertTrue(r['ds'], r)
        self.assertIn('10 ngày', r['ds'][0]['doan'])
        _, r = self.goi('hoi_tai_lieu', uid=UID_A, q='bảng lương Hoà Phát')
        self.assertFalse([x for x in r['ds'] if 'luong' in x['ten'].lower()])     # giấy tờ nhạy cảm không đưa cho Claude
        self.assertEqual(self.goi('hoi_tai_lieu', uid=UID_F, q='hợp đồng Tuấn Phát')[1], {'ds': []})

    def test_anh_chi_nhan_trong_thu_muc_anh(self):
        trong = os.path.join(self.anh, 'nhom1', '2026-12-29', 'a1.jpg')
        ngoai = os.path.join(self.kho, 'zalo-nguoi.json')
        _, r = self.goi('gui_anh', ds=[trong, ngoai, os.path.join(self.anh, '..', 'zalo-nguoi.json')], mo_ta='ảnh nhóm 1')
        self.assertEqual([x['duong'] for x in r['gui']], [os.path.abspath(trong)])
        self.assertEqual(self.so()[-1]['viec'], 'gui_anh')
        _, r = self.goi('gui_anh', uid=UID_D, ds=[trong], mo_ta='ảnh nhóm 1')
        self.assertEqual(r['chu'], 'Đã gửi yêu cầu cho người duyệt.')
        self.assertEqual(self.goi('gui_anh', ds=[ngoai])[1]['chu'], 'Không có ảnh nào để gửi.')
        db = os.path.join(self.anh, 'chi-muc.db')
        with open(db, 'w') as f:
            f.write('x')
        self.assertEqual(self.goi('gui_anh', ds=[db])[1]['chu'], 'Không có ảnh nào để gửi.')

    def _anh(self, n, goc='nhom2'):
        """n ảnh giả trong thư mục ảnh của bot, đường dẫn đã chuẩn."""
        ra = []
        for i in range(n):
            p = os.path.join(self.anh, goc, '2026-12-29', 'b%03d.jpg' % i)
            viet(p, 'anh')
            ra.append(p)
        return ra

    def test_hon_10_anh_gui_du_chia_dot_kem_nghi_va_tin_dau_noi_tong_so(self):
        ds = self._anh(12)
        _, r = self.goi('gui_anh', ds=ds, mo_ta='ảnh hiện trường')
        self.assertEqual([x['duong'] for x in r['gui']], [os.path.abspath(x) for x in ds])          # đủ 12, đúng thứ tự, không cắt
        self.assertEqual([x['dot'] for x in r['gui']], [1] * 10 + [2] * 2)
        self.assertEqual({x['so_dot'] for x in r['gui']}, {2})
        nghi = [x['nghi_truoc'] for x in r['gui']]
        self.assertEqual(nghi[:10], [0] * 10)                                                        # đợt đầu gửi ngay
        self.assertTrue(zb.NGHI_DOT[0] <= nghi[10] <= zb.NGHI_DOT[1], nghi)                           # nghỉ trước đợt hai
        self.assertEqual(nghi[11], 0)
        self.assertIn('12 ảnh', r['chu'])
        self.assertIn('2 đợt', r['chu'])
        d = self.so()[-1]
        self.assertEqual((d['viec'], d['tep']), ('gui_anh', '12 ảnh: ảnh hiện trường'))             # một lần xin là một lượt

    def test_dung_10_anh_hay_it_hon_gui_mot_dot_khong_nghi_khong_tin_bao(self):
        for n in (1, 10):
            _, r = self.goi('gui_anh', ds=self._anh(n), mo_ta='ảnh')
            self.assertEqual(r['chu'], '')
            self.assertEqual(len(r['gui']), n)
            self.assertEqual({(x['dot'], x['so_dot'], x['nghi_truoc']) for x in r['gui']}, {(1, 1, 0)})

    def test_25_anh_ba_dot_moi_dot_co_nghi(self):
        _, r = self.goi('gui_anh', ds=self._anh(25), mo_ta='ảnh')
        self.assertEqual(len(r['gui']), 25)
        self.assertEqual([x['dot'] for x in r['gui']][::10], [1, 2, 3])
        self.assertIn('3 đợt', r['chu'])
        co_nghi = [i for i, x in enumerate(r['gui']) if x['nghi_truoc']]
        self.assertEqual(co_nghi, [10, 20])

    def test_qua_muc_mot_lan_gui_tai_muc_va_bao_con_bao_nhieu(self):
        _, r = self.goi('gui_anh', ds=self._anh(zb.ANH_TOI_DA_LAN + 7), mo_ta='ảnh')
        self.assertEqual(len(r['gui']), zb.ANH_TOI_DA_LAN)
        self.assertIn('còn 7 ảnh chưa gửi', r['chu'])
        self.assertIn('%d ảnh' % zb.ANH_TOI_DA_LAN, r['chu'])

    def test_anh_khong_con_trong_kho_duoc_bao_khong_bo_im(self):
        ds = self._anh(12)
        os.remove(ds[3])
        os.remove(ds[7])
        _, r = self.goi('gui_anh', ds=ds, mo_ta='ảnh')
        self.assertEqual(len(r['gui']), 10)
        self.assertIn('2 ảnh không còn trong kho', r['chu'])
        self.assertNotIn('đợt', r['chu'])                                                            # còn 10 thì một đợt

    def test_nguoi_chi_duoc_xin_xin_nhieu_anh_giu_du_cho_nguoi_duyet_roi_gui_theo_dot(self):
        ds = self._anh(12)
        _, r = self.goi('gui_anh', uid=UID_D, ds=ds, mo_ta='ảnh hiện trường')
        self.assertTrue(r['chu'].startswith('Đã gửi yêu cầu cho người duyệt.'))
        self.assertIn('12 ảnh', r['chu'])
        ma = next(v['ma'] for v in mc.xin_tai_lieu.kenh('SepB', 'xin_ds', {}, self.now)['can_duyet'] if v['ma'].startswith('zl-'))
        self.assertEqual(mc.xin_tai_lieu.kenh('SepB', 'xin_bam', {'ma': ma, 'q': 'dong-y'}, self.now).get('tt'), 'dong-y')
        v = mc.zalo_bot.viec(self.now)['ds']
        self.assertEqual([(x['uid'], len(x['gui'])) for x in v], [(UID_D, 12)])
        self.assertEqual([x['dot'] for x in v[0]['gui']], [1] * 10 + [2] * 2)
        self.assertGreaterEqual(v[0]['gui'][10]['nghi_truoc'], zb.NGHI_DOT[0])
        self.assertIn('2 đợt', v[0]['chu'])

    def test_quy_tac_thuan_chia_dot_va_tin_bao(self):
        self.assertEqual([zb.so_dot(n) for n in (1, 10, 11, 20, 21)], [1, 1, 2, 2, 3])
        g = zb.xep_dot([{'duong': str(i)} for i in range(21)], nghi=lambda a, b: b)
        self.assertEqual([(x['dot'], x['nghi_truoc']) for x in g if x['nghi_truoc'] or x['dot'] != 1], [(2, zb.NGHI_DOT[1])] + [(2, 0)] * 9 + [(3, zb.NGHI_DOT[1])])
        self.assertEqual(zb.chu_dot(10), '')
        self.assertEqual(zb.chu_dot(0), '')
        self.assertIn('15 ảnh, gửi làm 2 đợt', zb.chu_dot(15))

    def test_cong_http_that(self):
        h = {'Content-Type': 'application/json', 'X-DauNao': '1'}
        self.assertEqual(post('/api/zalo', {'loai': 'ai', 'uid': UID_A}, h)[0], 401)
        code, r = post('/api/zalo', {'loai': 'ai', 'uid': UID_A}, dict(h, **{'X-Khoa-Zalo': KHOA}))
        self.assertEqual((code, r['ten'], r['lay_tep']), (200, 'Người A', True))
        self.assertEqual(post('/api/zalo', {'loai': 'ai', 'uid': UID_A}, {'Content-Type': 'application/json', 'X-Khoa-Zalo': KHOA})[0], 403)   # thiếu X-DauNao


class TimTep(unittest.TestCase):
    """tai_lieu.tim_tep: số tháng viết kiểu nào cũng ra; từ không ai có và năm không ai mang thì không có tệp. Dữ liệu giả, sổ tạm."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(prefix='b265t-', dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        d = os.path.join(self.kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC)
        viet(os.path.join(d, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': 'Cong-ty'}]}))
        for ten, chu in (('BG_BaoBiMau_2026-07-14.txt', 'BÁO GIÁ\nXử lý bao bì mẫu, phiếu số 7.'),
                         ('BG_BaoBiMau_2026-03-27.txt', 'BÁO GIÁ\nXử lý bao bì mẫu, phiếu số 73.'),
                         ('BG_BaoBiMau_2026-04-17.txt', 'BÁO GIÁ\nXử lý bao bì mẫu, phiếu số 70.'),
                         ('KE_CongNo_11-2026.txt', 'CÔNG NỢ KHÁCH HÀNG\nKỳ 11-2026, các khoản phải thu.'),
                         ('KH_GiaiDoan_2026-2030.txt', 'Quyết toán vốn giai đoạn 2026-2030.'),
                         ('QT_QuyetToanVon_2026-12-05.txt', 'Quyết toán vốn, kế hoạch đến năm 2030.'),
                         ('BC_BaoCaoTaiChinhMau_2026-12-01.txt', 'Báo cáo tài chính mẫu năm 2026.'),
                         ('TL_HoSoNoiBo_2026-01-02.txt', 'Báo giá thép Kim Long tháng 12 đã gửi. Bảng lương nhân viên.'),     # tên không có chữ nào của câu, chỉ nội dung
                         ('KHKD_2026-02-01.txt', 'Kế hoạch kinh doanh của năm nay.')):
            viet(os.path.join(d, 'Cong-ty', ten), chu)
        tai_lieu.quet(self.kho, self.db)

    def tim(self, q):
        ket = {}
        ds, chac = tai_lieu.tim_tep(self.db, q, 30, ket=ket)
        return [x['ten'] for x in ds], ket.get('bac')

    def test_so_thang_tran_thanh_thang(self):
        ten, bac = self.tim('báo giá bao bì mẫu 7')                                # "7" là tháng 7: tệp ngày 2026-07-14 lên đầu và chỉ nó
        self.assertEqual((ten, bac), (['BG_BaoBiMau_2026-07-14.txt'], 'du-tu'))
        self.assertGreater(len(tai_lieu.tim(self.db, 'báo giá bao bì mẫu 7')[0]), 1)   # tim như cũ ra cả ba, đúng tệp chỉ là một trong ba
        self.assertEqual(self.tim('báo giá bao bì mẫu tháng 7')[0], ['BG_BaoBiMau_2026-07-14.txt'])   # gõ đủ chữ tháng vẫn đúng

    def test_chu_thang_thua_thi_bo(self):
        ten, bac = self.tim('công nợ khách hàng tháng 11')                         # tên tệp ghi 11-2026, không có dấu tháng 11 (ngày sửa là tháng 12)
        self.assertEqual((ten, bac), (['KE_CongNo_11-2026.txt'], 'du-tu'))
        self.assertEqual(self.tim('công nợ khách hàng 11')[0], ['KE_CongNo_11-2026.txt'])

    def test_tu_khong_ai_co_thi_khong_co_tep(self):
        self.assertTrue(tai_lieu.tim(self.db, 'báo giá bao bì mẫu xyz')[0])        # tim vẫn nới câu và ra tệp
        self.assertEqual(self.tim('báo giá bao bì mẫu xyz'), ([], 'khong-ra'))

    def test_chi_co_chu_trong_noi_dung_thi_khong_dua_tep(self):
        # câu #68 vòng 12: không có tệp tên Kim Long (chỉ bản nháp bị giấu); tệp có đủ chữ trong nội dung nhưng tên chẳng liên quan thì không đưa
        self.assertEqual([x['ten'] for x in tai_lieu.tim(self.db, 'báo giá kim long tháng 12')[0]], ['TL_HoSoNoiBo_2026-01-02.txt'])   # tim ra nó nhờ nội dung
        self.assertEqual(self.tim('báo giá kim long tháng 12'), ([], 'khong-ra'))
        self.assertTrue(tai_lieu.tim(self.db, 'lương')[0])
        self.assertEqual(self.tim('lương'), ([], 'khong-ra'))                      # một chữ cũng vậy

    def test_chu_viet_tat_trong_ten_tinh_la_khop(self):
        # "kế hoạch kinh doanh" ~ KHKD trong tên tệp (tên không có chữ nào của câu)
        self.assertTrue(tai_lieu.tim(self.db, 'kế hoạch kinh doanh')[0])
        self.assertEqual(self.tim('kế hoạch kinh doanh')[0], ['KHKD_2026-02-01.txt'])

    def test_nam_phai_co_trong_ten_hay_ngay_cua_tep(self):
        # hai tệp có chữ "quyết toán vốn" trong nội dung: một mang năm 2026 trong tên (QT_...2026-12-05, nội dung nhắc 2030), một mang 2030 trong tên (KH_...2026-2030) mà tên không có chữ nào của câu
        self.assertEqual(sorted(x['ten'] for x in tai_lieu.tim(self.db, 'quyết toán vốn 2030')[0]), ['KH_GiaiDoan_2026-2030.txt', 'QT_QuyetToanVon_2026-12-05.txt'])   # tim ra cả hai
        self.assertEqual(self.tim('quyết toán vốn 2030'), ([], 'khong-ra'))                               # năm 2030: QT không mang 2030, KH mang nhưng tên không khớp chữ
        self.assertEqual(self.tim('quyết toán vốn năm 2030'), ([], 'khong-ra'))                          # gõ "năm" cũng vậy
        self.assertEqual(self.tim('quyết toán vốn năm 2026')[0], ['QT_QuyetToanVon_2026-12-05.txt'])      # năm 2026: chỉ tệp mang 2026 và tên khớp chữ
        self.assertEqual(self.tim('báo cáo tài chính năm 2026')[0][:1], ['BC_BaoCaoTaiChinhMau_2026-12-01.txt'])
