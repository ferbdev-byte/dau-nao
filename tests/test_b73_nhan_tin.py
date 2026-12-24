# -*- coding: utf-8 -*-
"""B73: nhắn tin giữa các Bàn Việc, phần máy chủ. Kho tin SQLite riêng (thienkhu/kho_tin.py), quy tắc thuần (thienkhu/nhan_tin.py), tin
kênh tin_ds / tin_gui / tin_doc và đường hộp thư đồng bộ (may_chu/nhan_tin.py). Kiểm: nhắn 1-1 hai chiều, luồng theo việc, thông báo chung,
quyền đọc, một người hai máy, người chưa cài Bàn Việc, giới hạn, gửi lặp không thành hai tin, kênh bàn tắt hẳn (chỉ hộp thư), rớt mạng
giữa chừng, 500 tin, nhật ký sự kiện không có nội dung, hàng rào trợ lý, số liệu cho trang điều hành."""
from khung import *  # noqa: F401,F403
from unittest import mock
import sqlite3

import test_b65_giao_viec as t65
from test_b65_giao_viec import T0

from thienkhu import hop_thu, kho_tin, nhan_tin as nt  # noqa: E402


def ma(i):
    return 'tin-%06d' % i


class KhoTinNhan(unittest.TestCase):
    """Kho tin SQLite: thứ tự do kho quyết, gửi lặp cùng mã là một tin, mốc đã xem chỉ tiến, dọn theo ngày, bản chụp mở lại được."""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='b73-kho-', dir=TMP)
        self.kho = kho_tin.KhoTin(os.path.join(self.d, 'nhan-tin.db'))
        self.addCleanup(self.kho.dong)

    def test_cau_hinh_va_bang(self):
        c = sqlite3.connect(os.path.join(self.d, 'nhan-tin.db'))
        self.addCleanup(c.close)
        self.assertEqual(c.execute('PRAGMA journal_mode').fetchone()[0], 'wal')
        sql = dict(c.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall())
        self.assertIn('STRICT', sql['tin'])
        self.assertIn('WITHOUT ROWID', sql['doc'])                       # khoá chính ghép hai cột chữ: một cây B duy nhất
        ke = ' '.join(r[3] for r in c.execute("EXPLAIN QUERY PLAN SELECT so FROM tin WHERE hoi='x' ORDER BY so DESC LIMIT 5"))
        self.assertIn('USING', ke)                                       # đọc một cuộc trò chuyện đi theo chỉ mục, không quét cả bảng
        self.assertNotIn('SCAN tin', ke)
        with self.assertRaises(sqlite3.Error):                           # bảng STRICT: chữ không vào được cột số
            c.execute("INSERT INTO tin(hoi, tu, chu, luc, id) VALUES('x', 'a', 'b', 'không phải số', 'id-000001')")

    def test_gui_lap_la_mot_tin_va_thu_tu(self):
        a = self.kho.them('h', 'Nhân viên D', 'một', 100, ma(1))
        b = self.kho.them('h', 'Nhân viên F', 'hai', 90, ma(2))                # lúc bàn ghi sớm hơn nhưng tới sau: thứ tự là của kho
        self.assertEqual(self.kho.them('h', 'Nhân viên D', 'một (gửi lại)', 300, ma(1)), (a[0], False))
        self.assertEqual((a[1], b[1], b[0] > a[0]), (True, True, True))
        self.assertEqual([(x['tu'], x['chu']) for x in self.kho.tin('h', 10)], [('Nhân viên D', 'một'), ('Nhân viên F', 'hai')])
        self.assertEqual(self.kho.cac_hoi(), {'h': b[0]})
        self.assertEqual(self.kho.so_cua('Nhân viên D', ma(1)), a[0])
        self.assertEqual(self.kho.so_cua('Nhân viên D', ma(9)), 0)

    def test_moc_da_xem_chi_tien(self):
        self.kho.xem('h', 'nhân viên d', 5, 100)
        self.kho.xem('h', 'nhân viên d', 3, 200)                                 # máy thứ hai báo mốc cũ hơn: giữ mốc lớn
        self.kho.xem('h', 'nhân viên f', 2, 100)
        self.assertEqual(self.kho.da_xem('h'), {'nhân viên d': 5, 'nhân viên f': 2})

    def test_don_theo_ngay_va_so_khong_dung_lai(self):
        cu = self.kho.them('h', 'Nhân viên D', 'cũ', 100, ma(1))[0]
        moi = self.kho.them('h', 'Nhân viên D', 'mới', 5000, ma(2))[0]
        self.assertEqual(self.kho.don(1000), 1)
        self.assertEqual([x['so'] for x in self.kho.tin('h', 10)], [moi])
        self.kho.don(9999)                                               # xoá hết: số tin kế tiếp vẫn lớn hơn mọi số đã cấp (mốc đã xem còn đúng)
        self.assertGreater(self.kho.them('h', 'Nhân viên D', 'sau', 10000, ma(3))[0], moi)
        self.assertGreater(moi, cu)

    def test_ban_chup_mo_lai_duoc(self):
        self.kho.them('h', 'Nhân viên D', 'giữ lại', 100, ma(1))
        dich = os.path.join(self.d, 'nhan-tin.sao.db')
        self.kho.chup(dich)
        c = sqlite3.connect(dich)
        self.addCleanup(c.close)
        self.assertEqual(c.execute('SELECT chu FROM tin').fetchall(), [('giữ lại',)])
        self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0], 'ok')

    def test_500_tin(self):
        t = time.time()
        for i in range(500):
            self.kho.them('h', 'Nhân viên D' if i % 2 else 'Nhân viên F', 'tin số %d' % i, 1000 + i, ma(i))
        x = self.kho.tin('h', 100)
        self.assertEqual((len(x), x[0]['chu'], x[-1]['chu']), (100, 'tin số 400', 'tin số 499'))
        self.assertEqual([y['so'] for y in x], sorted(y['so'] for y in x))
        self.assertEqual(self.kho.dem(0), (500, 500))
        self.assertLess(time.time() - t, 20)


class QuyTacTin(unittest.TestCase):
    def test_chu_sach(self):
        self.assertEqual(nt.chu('  chào\r\nbạn\x00\x07  \n\n\n\nhẹn mai  '), 'chào\nbạn\n\nhẹn mai')
        self.assertEqual(nt.chu(None), '')
        self.assertEqual(nt.chu({'a': 1}), '')

    def test_ma_cuoc_tro_chuyen_khong_theo_thu_tu_ten(self):
        self.assertEqual(nt.ma_doi('Nhân viên D', 'Nhân viên F'), nt.ma_doi('nhân viên f', 'NHÂN VIÊN D'))
        self.assertNotEqual(nt.ma_doi('Nhân viên D', 'Nhân viên F'), nt.ma_doi('Nhân viên D', 'Nhân viên E'))

    def test_phieu(self):
        ok = {'v': 1, 'loai': 'tin_gui', 'd': {'den': 'Nhân viên D', 'chu': 'a', 'id': ma(1)}, 'luc': T0}
        self.assertEqual(nt.doc_phieu(ok, T0 + 5), ('tin_gui', ok['d']))
        self.assertIsInstance(nt.doc_phieu(dict(ok, loai='giao_gui'), T0), str)          # phiếu nhắn tin không chở lệnh giao việc
        self.assertIsInstance(nt.doc_phieu(dict(ok, loai='tin_ds'), T0), str)            # hỏi danh sách không cần phiếu: máy chủ tự đẩy
        self.assertIsInstance(nt.doc_phieu(dict(ok, luc=T0 - 3 * 86400), T0), str)
        self.assertIsInstance(nt.doc_phieu([1, 2], T0), str)


class NenTin(unittest.TestCase):
    """Sơ đồ mẫu của B65 (6 người, Nhân viên A quyền cao nhất và có hai bàn NhanvienA, Admin), kho tin tạm, sổ giao việc tạm."""

    def setUp(self):
        t65.QuaKenh.setUp(self)
        t65.QuaKenh.dien_ban(self)
        self.d = tempfile.mkdtemp(prefix='b73-tin-', dir=TMP)
        g = mc.nhan_tin
        self.sk = []
        for x in (mock.patch.object(g, 'NT_DB', os.path.join(self.d, 'nhan-tin.db')), mock.patch.object(g, 'NT_SO', os.path.join(self.d, 'nhan-tin-hop.json')),
                  mock.patch.object(g, 'NT', g.nt_moi()),
                  mock.patch.object(mc.su_kien_tram, 'phat', side_effect=lambda *a, **k: self.sk.append(a))):
            x.start()
            self.addCleanup(x.stop)
        self.addCleanup(lambda: g.NT['kho'] and g.NT['kho'].dong())
        self.n, self.now = 0, T0

    def k(self, ban, tin, /, **d):
        self.now += 1
        return mc.nhan_tin.kenh(ban, tin, d, self.now)

    def gui(self, ban, chu='chào', **d):
        self.n += 1
        return self.k(ban, 'tin_gui', chu=chu, id=d.pop('id', ma(self.n)), **d)

    def hoi(self, ban, m):
        return next((h for h in self.k(ban, 'tin_ds')['hoi'] if h['ma'] == m), None)

    def chu(self, ban, m):
        h = self.hoi(ban, m)
        return [x['chu'] for x in h['tin']] if h else None


class TinQuaKenh(NenTin):
    def test_mot_mot_hai_chieu_va_da_xem(self):
        r = self.gui('NhanvienD', 'anh Cường ơi, hợp đồng xong chưa?', den='Nhân viên F')
        self.assertNotIn('error', r)
        self.assertEqual((r['ten'], r['so'] > 0), ('Nhân viên D', True))
        self.gui('NhanvienF', 'Xong rồi chị.', den='Nhân viên D')
        self.assertEqual(self.chu('NhanvienD', 'n:Nhân viên F'), ['anh Cường ơi, hợp đồng xong chưa?', 'Xong rồi chị.'])
        self.assertEqual(self.chu('NhanvienF', 'n:Nhân viên D'), ['anh Cường ơi, hợp đồng xong chưa?', 'Xong rồi chị.'])
        h = self.hoi('NhanvienD', 'n:Nhân viên F')
        self.assertEqual((h['loai'], h['voi'], [x['tu'] for x in h['tin']]), ('n', 'Nhân viên F', ['Nhân viên D', 'Nhân viên F']))
        self.assertEqual(h['doc'], h['tin'][0]['so'])                                # gửi là đã xem tới tin của mình; tin Nhân viên F trả lời còn chưa xem
        self.assertEqual(h['xem'], h['tin'][1]['so'])                                # Nhân viên F đã xem tới tin Nhân viên F gửi
        self.k('NhanvienD', 'tin_doc', hoi='n:Nhân viên F', so=h['tin'][1]['so'])
        self.assertEqual(self.hoi('NhanvienF', 'n:Nhân viên D')['xem'], h['tin'][1]['so'])       # "đã xem" tới bên kia
        self.k('NhanvienD', 'tin_doc', hoi='n:Nhân viên F', so=10 ** 9)                          # mốc không vượt quá tin cuối
        self.assertEqual(self.hoi('NhanvienD', 'n:Nhân viên F')['doc'], h['tin'][1]['so'])

    def test_mot_mot_chi_hai_nguoi_doc_duoc(self):
        self.gui('NhanvienD', 'chuyện riêng', den='Nhân viên F')
        for ban in ('NhanvienE', 'Admin', 'NhanvienA'):                                    # người khác, kể cả người quyền cao nhất, không thấy
            self.assertEqual(self.k(ban, 'tin_ds')['hoi'], [])
            self.assertNotIn('chuyện riêng', json.dumps(self.k(ban, 'tin_ds'), ensure_ascii=False))
        self.assertIsNone(self.hoi('NhanvienE', 'n:Nhân viên D'))
        self.assertIn('error', self.k('Khach-la', 'tin_gui', den='Nhân viên D', chu='x', id=ma(900)))      # bàn ngoài sơ đồ
        self.assertEqual(self.k('Khach-la', 'tin_ds'), {'bat': False, 'ten': '', 'cao_nhat': False})

    def test_danh_sach_nguoi_kem_trang_thai(self):
        with mock.patch.object(mc.giao_nguoi, 'cac_ban', return_value=[b for b in t65.CAC_BAN if b != 'NhanvienE']), \
                mock.patch.object(mc.nhan_tin, '_dang_mo', return_value={'NhanvienF'}):
            r = self.k('NhanvienD', 'tin_ds')
            ng = {p['ten']: p for p in r['nguoi']}
            self.assertNotIn('Nhân viên D', ng)                                              # không có chính mình
            self.assertEqual((ng['Nhân viên F']['co_ban'], ng['Nhân viên F']['mo']), (True, True))
            self.assertEqual((ng['Nhân viên A']['co_ban'], ng['Nhân viên A']['mo']), (True, False))
            self.assertEqual((ng['Nhân viên E']['co_ban'], ng['Nhân viên E']['mo']), (False, False))
            r = self.gui('NhanvienD', den='Nhân viên E')                                     # người chưa cài Bàn Việc: không gửi được, nói rõ vì sao
            self.assertIn('chưa cài Bàn Việc', r['error'])
        self.assertIn('error', self.gui('NhanvienD', den='Không Có Ai'))
        self.assertIn('chính mình', self.gui('NhanvienD', den='Nhân viên D')['error'])

    def test_mot_nguoi_hai_may(self):
        """Theo NGƯỜI: Nhân viên A có hai bàn (NhanvienA, Admin); Nhân viên D thêm bàn phụ qua cung_nguoi. Đọc ở máy này là đã đọc ở máy kia."""
        self.gui('NhanvienD', 'báo cáo anh', den='Nhân viên A')
        a, b = self.hoi('Admin', 'n:Nhân viên D'), self.hoi('NhanvienA', 'n:Nhân viên D')
        self.assertEqual(a, b)
        self.k('Admin', 'tin_doc', hoi='n:Nhân viên D', so=a['tin'][0]['so'])
        self.assertEqual(self.hoi('NhanvienA', 'n:Nhân viên D')['doc'], a['tin'][0]['so'])
        self.gui('NhanvienA', 'anh nhận rồi', den='Nhân viên D')
        self.assertEqual(self.chu('Admin', 'n:Nhân viên D'), ['báo cáo anh', 'anh nhận rồi'])
        with mock.patch.object(mc.ban, 'cung_nguoi', return_value={'NhanvienD-Nha': 'NhanvienD'}):
            self.assertEqual(self.chu('NhanvienD-Nha', 'n:Nhân viên A'), ['báo cáo anh', 'anh nhận rồi'])
            self.assertEqual(self.gui('NhanvienD-Nha', 'em gửi từ máy ở nhà', den='Nhân viên A')['ten'], 'Nhân viên D')
        self.assertEqual(self.hoi('Admin', 'n:Nhân viên D')['tin'][-1]['tu'], 'Nhân viên D')

    def test_luong_theo_viec(self):
        g = mc.giao_nguoi.kenh('Admin', 'giao_gui', {'noi_dung': t65.CAU1, 'den': 'Nhân viên D', 'id': 'giao-b73-1'})
        self.assertNotIn('error', g)
        v = g['ma']
        self.assertNotIn('error', self.gui('NhanvienD', 'em cần số hợp đồng cũ', viec=v))
        self.assertNotIn('error', self.gui('Admin', 'số 12/2026', viec=v))
        h = self.hoi('NhanvienD', 'v:' + v)
        self.assertEqual((h['loai'], h['viec'], [x['chu'] for x in h['tin']]), ('v', v, ['em cần số hợp đồng cũ', 'số 12/2026']))
        self.assertTrue(h['ten'])                                                    # tên việc để trang ghi đầu luồng
        self.assertEqual(self.chu('NhanvienA', 'v:' + v), ['em cần số hợp đồng cũ', 'số 12/2026'])      # người giao, cũng là người quyền cao nhất
        self.assertIsNone(self.hoi('NhanvienF', 'v:' + v))                               # người ngoài việc không thấy
        self.assertIn('không ở trong việc', self.gui('NhanvienF', 'cho em hỏi', viec=v)['error'])
        self.assertIn('error', self.k('NhanvienF', 'tin_doc', hoi='v:' + v, so=1))
        self.assertIn('error', self.gui('NhanvienD', viec='khong-co-viec'))

    def test_thong_bao_chung_mot_chieu(self):
        self.assertIn('quyền cao nhất', self.gui('NhanvienD', 'nghỉ lễ', chung=True)['error'])
        self.gui('Admin', 'Thứ bảy này công ty nghỉ.', chung=True)
        self.gui('Admin', 'Kế toán nộp báo cáo trước 15 giờ.', chung=True, nhom=['Nhân viên D', 'Nhân viên E'])
        self.assertEqual(self.chu('NhanvienD', 'c'), ['Thứ bảy này công ty nghỉ.', 'Kế toán nộp báo cáo trước 15 giờ.'])
        self.assertEqual(self.chu('NhanvienF', 'c'), ['Thứ bảy này công ty nghỉ.'])       # ngoài nhóm: không thấy tin gửi riêng nhóm
        self.assertNotIn('xem', self.hoi('NhanvienD', 'c'))                                # người nhận không thấy ai đã xem
        so = self.hoi('NhanvienD', 'c')['tin'][-1]['so']
        self.k('NhanvienD', 'tin_doc', hoi='c', so=so)
        h = self.hoi('NhanvienA', 'c')
        self.assertEqual(h['xem'].get('Nhân viên D'), so)                                    # người gửi thấy ai đã xem tới đâu
        self.assertEqual(h['tin'][-1]['den'], ['Nhân viên D', 'Nhân viên E'])
        self.assertIn('error', self.gui('Admin', 'x', chung=True, nhom=['Không Có Ai']))

    def test_gioi_han_va_ma(self):
        self.assertIn('trống', self.gui('NhanvienD', '   \n ', den='Nhân viên F')['error'])
        self.assertIn('dài quá', self.gui('NhanvienD', 'a' * (nt.CHU_DAI + 1), den='Nhân viên F')['error'])
        self.assertNotIn('error', self.gui('NhanvienD', 'a' * nt.CHU_DAI, den='Nhân viên F'))
        self.assertIn('error', self.k('NhanvienD', 'tin_gui', den='Nhân viên F', chu='x', id='ngắn'))
        self.assertIn('error', self.k('NhanvienD', 'tin_gui', den='Nhân viên F', chu='x', id='../../tin-000001'))
        self.assertIn('error', self.k('NhanvienD', 'tin_gui', chu='x', id=ma(901)))                       # không nói gửi cho ai
        self.assertIn('error', self.k('NhanvienD', 'tin_gui', den='Nhân viên F', chung=True, chu='x', id=ma(902)))   # hai đích một lúc
        self.assertIn('error', self.k('NhanvienD', 'tin_gui', den='Nhân viên F', chu={'tep': 'a.pdf'}, id=ma(903)))  # chỉ chữ
        self.assertEqual(self.k('NhanvienD', 'tin_xoa', so=1), {'error': 'Loại tin không hợp lệ.', 'tu_choi': True})
        self.assertTrue(self.gui('NhanvienD', '', den='Nhân viên F')['tu_choi'])                               # máy chủ từ chối hẳn: bàn bỏ tin, báo người gõ
        self.assertEqual(mc.nhan_tin.kenh('NhanvienD', 'tin_gui', 'không phải dict')['error'], 'Tin nhắn còn trống.')

    def test_gui_lap_cung_ma_la_mot_tin(self):
        a = self.gui('NhanvienD', 'một lần thôi', den='Nhân viên F', id=ma(77))
        b = self.gui('NhanvienD', 'một lần thôi', den='Nhân viên F', id=ma(77))
        self.assertEqual(a['so'], b['so'])
        self.assertEqual(self.chu('NhanvienF', 'n:Nhân viên D'), ['một lần thôi'])
        self.assertNotIn('error', self.gui('NhanvienF', 'tôi cũng dùng mã này', den='Nhân viên D', id=ma(77)))   # mã là của từng người gửi
        self.assertEqual(len(self.chu('NhanvienD', 'n:Nhân viên F')), 2)

    def test_gui_qua_nhanh_thi_cham_lai(self):
        with mock.patch.object(nt, 'TOC', (3, 60)):
            for i in range(3):
                self.assertNotIn('error', self.gui('NhanvienD', 'tin %d' % i, den='Nhân viên F'))
            r = self.gui('NhanvienD', 'tin thứ tư', den='Nhân viên F', id=ma(500))
            self.assertIn('nhanh quá', r['error'])
            self.assertNotIn('tu_choi', r)                                                 # lỗi tạm: bàn giữ tin, lát gửi lại
            self.assertNotIn('error', self.gui('NhanvienD', 'tin 0', den='Nhân viên F', id=ma(1)))     # gửi lại tin đã nhận (rớt mạng) không bị tính là tin mới
            self.now += 61
            self.assertNotIn('error', self.gui('NhanvienD', 'tin thứ tư', den='Nhân viên F', id=ma(500)))

    def test_500_tin_ban_gui_ve_co_tran(self):
        with mock.patch.object(nt, 'TOC', (10 ** 6, 60)):
            for i in range(500):
                self.assertNotIn('error', self.gui('NhanvienD' if i % 2 else 'NhanvienF', 'tin số %d' % i, den='Nhân viên F' if i % 2 else 'Nhân viên D'))
        t = time.time()
        r = self.k('NhanvienD', 'tin_ds')
        self.assertLess(time.time() - t, 2)
        x = r['hoi'][0]['tin']
        self.assertEqual((len(x), x[-1]['chu']), (nt.HOI_GIU[0], 'tin số 499'))
        self.assertEqual([y['so'] for y in x], sorted(y['so'] for y in x))
        self.assertLess(len(json.dumps(r, ensure_ascii=False).encode('utf-8')), nt.DS_CO)

    def test_ban_gui_ve_qua_co_thi_rut_bot_tin_cu(self):
        with mock.patch.object(nt, 'TOC', (10 ** 6, 60)), mock.patch.object(nt, 'DS_CO', 30000):
            for i in range(60):
                self.gui('NhanvienD', 'x' * 900, den='Nhân viên F')
            r = self.k('NhanvienF', 'tin_ds')
            self.assertLess(len(json.dumps(r, ensure_ascii=False).encode('utf-8')), 30000)
            self.assertIn(len(r['hoi'][0]['tin']), nt.HOI_GIU[1:])
            self.assertEqual(r['hoi'][0]['tin'][-1]['so'], self.hoi('NhanvienD', 'n:Nhân viên F')['tin'][-1]['so'])     # tin mới nhất luôn còn

    def test_su_kien_chi_ghi_co_tin(self):
        self.gui('NhanvienD', 'lương tháng này bao nhiêu', den='Nhân viên F')
        self.assertEqual(self.sk, [('tram-gui', 'NhanvienD', 'tin-nhan', 'Bàn gửi một tin nhắn')])
        self.gui('NhanvienD', 'lương tháng này bao nhiêu', den='Nhân viên F', id=ma(1))          # gửi lặp: không thêm sự kiện
        self.assertEqual(len(self.sk), 1)
        self.assertIsNotNone(mien.su_kien_tram('tram-gui', 'NhanvienD', 'tin-nhan', 'Bàn gửi một tin nhắn', T0))

    def test_tin_kenh_ban_chuyen_toi_nhan_tin(self):
        ma_http, r = mc.kenh_ban.tin('NhanvienD', {'loai': 'tin_gui', 'd': {'den': 'Nhân viên F', 'chu': 'qua mạng nội bộ', 'id': ma(1)}})
        self.assertEqual((ma_http, r['ten']), (200, 'Nhân viên D'))
        self.assertEqual(mc.kenh_ban.tin('NhanvienF', {'loai': 'tin_ds'})[1]['hoi'][0]['tin'][0]['chu'], 'qua mạng nội bộ')

    def test_so_lieu_cho_trang_dieu_hanh_chi_co_so(self):
        self.gui('NhanvienD', 'nội dung kín đáo', den='Nhân viên F')
        tk = mc.nhan_tin.thong_ke(self.now)
        self.assertEqual((tk['tong'], tk['hom_nay']), (1, 1))
        self.assertTrue(all(isinstance(v, (int, float)) for v in tk.values()), tk)
        tt = mc.giao_nguoi.tinh_trang(self.now)
        self.assertEqual(tt['tin'], tk)
        the = next(p for p in mc.phong.PHONG if p.ma == 'giao-viec').the(tt, self.now)
        self.assertIn('Tin nhắn giữa các bàn: 1 tin', the['detail'])
        self.assertNotIn('kín đáo', json.dumps([tt, the], ensure_ascii=False))

    def test_don_tin_cu_theo_cau_hinh(self):
        self.gui('NhanvienD', 'tin cũ', den='Nhân viên F')
        self.now += 40 * 86400
        self.gui('NhanvienD', 'tin mới', den='Nhân viên F')
        with mock.patch.object(mc.nhan_tin, 'NT_GIU', 30):
            mc.nhan_tin.nt_don(self.now)
        self.assertEqual(self.chu('NhanvienF', 'n:Nhân viên D'), ['tin mới'])
        self.assertTrue(os.path.exists(os.path.join(self.d, 'nhan-tin.sao.db')))     # bản chụp nguyên vẹn cho sao lưu


    def test_kho_hong_thi_dung_lai_tu_ban_chup(self):
        """Mất điện hay bản khôi phục lệch làm kho không mở được: giữ bản hỏng để xem, dựng lại từ bản chụp gần nhất, tin không mất."""
        self.gui('NhanvienD', 'tin trước khi hỏng', den='Nhân viên F')
        g = mc.nhan_tin
        g.nt_don(self.now)
        g.NT['kho'].dong()
        g.NT['kho'] = None
        for duoi in ('-wal', '-shm'):
            if os.path.exists(g.NT_DB + duoi):
                os.remove(g.NT_DB + duoi)
        with open(g.NT_DB, 'wb') as f:
            f.write(b'day khong phai sqlite' * 300)
        self.assertEqual(self.chu('NhanvienD', 'n:Nhân viên F'), ['tin trước khi hỏng'])
        self.assertTrue([f for f in os.listdir(self.d) if f.startswith('nhan-tin.db.hong-')])
        self.assertNotIn('error', self.gui('NhanvienD', 'tin sau khi dựng lại', den='Nhân viên F'))

    def test_loi_tam_luc_mo_kho_khong_thay_kho_lanh(self):
        """B231: kho lành mà lúc mở SQLite báo lỗi tạm (đĩa đầy, tệp bị giữ, khoá): không coi là hỏng, không thay bằng bản chụp cũ
        (mất tin sau lần chụp). Bàn nhận lỗi tạm và gửi lại; lượt sau mở đúng kho cũ, đủ tin."""
        g = mc.nhan_tin
        self.gui('NhanvienD', 'tin đã có trong bản chụp', den='Nhân viên F')
        g.nt_don(self.now)
        self.gui('NhanvienD', 'tin sau lần chụp', den='Nhân viên F')
        g.NT['kho'].dong()
        g.NT['kho'] = None                                  # như máy chủ vừa chạy lại
        that, lan = kho_tin.KhoTin, []

        def mo(duong):
            lan.append(duong)
            if len(lan) == 1:
                raise sqlite3.OperationalError('database or disk is full')
            return that(duong)
        with mock.patch.object(kho_tin, 'KhoTin', side_effect=mo):
            r = self.gui('NhanvienD', 'tin lúc đĩa đầy', den='Nhân viên F')
            self.assertEqual(('error' in r, 'tu_choi' in r), (True, False))
            self.assertFalse([f for f in os.listdir(self.d) if f.startswith('nhan-tin.db.hong-')])
            self.assertEqual(self.chu('NhanvienD', 'n:Nhân viên F'), ['tin đã có trong bản chụp', 'tin sau lần chụp'])


class TinQuaHopThu(NenTin):
    """Kênh bàn (mạng nội bộ) tắt hẳn: bàn ghi phiếu vào _hop-thu\\tin-gui, máy chủ xử lý rồi đẩy _hop-thu\\tin-nhan.json cho từng bàn."""

    def setUp(self):
        super().setUp()
        self.kho = tempfile.mkdtemp(prefix='b73-hop-', dir=TMP)
        for b in t65.CAC_BAN:
            os.makedirs(os.path.join(self.kho, 'Nhan-vien', b, hop_thu.TEN))
        for x in (mock.patch.object(mc.giao_hop, 'KHO', self.kho), mock.patch.object(mc.giao_hop, 'GH_GHI', {}),
                  mock.patch.object(mc.sep_day, '_cac_ban', return_value=list(t65.CAC_BAN))):
            x.start()
            self.addCleanup(x.stop)
        self.ms = int(T0 * 1000)

    def hop(self, ban, *ten):
        return os.path.join(self.kho, 'Nhan-vien', ban, hop_thu.TEN, *ten)

    def phieu(self, ban, loai, id_, nd=None, **d):
        """Bàn ghi một phiếu (như tram sẽ ghi). Trả tên phiếu (không đuôi)."""
        self.ms += 1
        ten = '%013d-%s' % (self.ms, id_)
        os.makedirs(self.hop(ban, 'tin-gui'), exist_ok=True)
        with open(self.hop(ban, 'tin-gui', ten + '.json'), 'w', encoding='utf-8') as f:
            f.write(nd if nd is not None else json.dumps({'v': 1, 'loai': loai, 'd': dict(d, id=id_) if loai == 'tin_gui' else d, 'luc': self.now}, ensure_ascii=False))
        return ten

    def tick(self, them=5):
        self.now += them
        mc.nhan_tin.nt_tick(self.now)

    def nhan(self, ban):
        with open(self.hop(ban, 'tin-nhan.json'), encoding='utf-8') as f:
            return json.load(f)

    def chu_ve(self, ban, m):
        return [x['chu'] for h in self.nhan(ban)['ds']['hoi'] if h['ma'] == m for x in h['tin']]

    def test_mau_hop_thu(self):
        """tests/mau-hop-thu giữ một phiếu tin-gui và một tệp tin-nhan.json (GIAO-THUC mục 24): máy chủ đọc được phiếu mẫu và ghi ra đúng dạng mẫu."""
        goc, ten = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu'), '1765400000000-tin-000001'
        with open(os.path.join(goc, 'tin-gui', ten + '.json'), encoding='utf-8') as f:
            nd = f.read()
        self.now = json.loads(nd)['luc']
        os.makedirs(self.hop('NhanvienD', 'tin-gui'))
        with open(self.hop('NhanvienD', 'tin-gui', ten + '.json'), 'w', encoding='utf-8') as f:
            f.write(nd)
        self.tick()
        with open(os.path.join(goc, 'tin-nhan.json'), encoding='utf-8') as f:
            mau = json.load(f)

        def dang(x):
            return {k: dang(v) for k, v in x.items()} if isinstance(x, dict) else [dang(x[0])] if isinstance(x, list) and x else type(x).__name__
        j = self.nhan('NhanvienD')
        self.assertEqual(dang(j), dang(mau))
        self.assertEqual((j['tra'], j['ds']['hoi'][0]['tin'][0]['chu']), (mau['tra'], mau['ds']['hoi'][0]['tin'][0]['chu']))

    def test_loi_tam_thi_phieu_cho_luot_sau(self):
        """Người gửi đang quá giới hạn tốc độ (hay kho chưa ghi được): phiếu không bị ghi là đã xử lý, lượt sau làm tiếp, giữ thứ tự."""
        p1 = self.phieu('NhanvienD', 'tin_gui', ma(1), den='Nhân viên F', chu='tin một')
        p2 = self.phieu('NhanvienD', 'tin_gui', ma(2), den='Nhân viên F', chu='tin hai')
        with mock.patch.object(nt, 'TOC', (0, 60)):
            self.tick()
        self.assertEqual(self.nhan('NhanvienD')['tra'], {})
        self.tick()
        self.assertEqual(self.chu_ve('NhanvienF', 'n:Nhân viên D'), ['tin một', 'tin hai'])
        self.assertEqual(sorted(self.nhan('NhanvienD')['tra']), [p1, p2])

    def test_hai_ban_khac_mang_nhan_qua_lai(self):
        p1 = self.phieu('NhanvienD', 'tin_gui', ma(1), den='Nhân viên F', chu='em đang ở kho Bình Dương')
        self.tick()
        self.assertEqual(self.chu_ve('NhanvienF', 'n:Nhân viên D'), ['em đang ở kho Bình Dương'])
        j = self.nhan('NhanvienD')
        self.assertEqual((j['v'], j['ds']['ten'], list(j['tra'])), (1, 'Nhân viên D', [p1]))
        self.assertEqual(j['tra'][p1], {'so': j['ds']['hoi'][0]['tin'][0]['so']})     # trả lời phiếu chỉ có số của tin, không có chữ
        self.phieu('NhanvienF', 'tin_gui', ma(1), den='Nhân viên D', chu='anh ghi nhận, chiều anh qua')
        self.tick()
        self.assertEqual(self.chu_ve('NhanvienD', 'n:Nhân viên F'), ['em đang ở kho Bình Dương', 'anh ghi nhận, chiều anh qua'])
        so = self.nhan('NhanvienD')['ds']['hoi'][0]['tin'][-1]['so']
        self.phieu('NhanvienD', 'tin_doc', 'doc-000001', hoi='n:Nhân viên F', so=so)
        self.tick()
        self.assertEqual(self.nhan('NhanvienF')['ds']['hoi'][0]['xem'], so)              # "đã xem" cũng đi qua hộp thư
        self.assertFalse(os.path.exists(self.hop('NhanvienE', 'tin-gui')))                # máy chủ không tạo, không sửa, không xoá gì của bàn
        self.assertTrue(os.path.exists(self.hop('NhanvienD', 'tin-gui', p1 + '.json')))    # phiếu là của bàn: bàn tự bỏ khi thấy trả lời
        with open(mc.nhan_tin.NT_SO, encoding='utf-8') as f:
            self.assertNotIn('Bình Dương', f.read())    # sổ phiếu không giữ nội dung tin

    def test_rot_mang_giua_chung_khong_mat_khong_lap(self):
        """Phiếu còn nằm đó qua nhiều lượt (bàn mất mạng chưa kịp bỏ), bàn ghi lại phiếu mới cùng mã tin, rồi gửi lại lần nữa qua kênh bàn:
        vẫn chỉ một tin. Máy chủ khởi động lại (mất sổ trong bộ nhớ) cũng không làm đôi."""
        self.phieu('NhanvienD', 'tin_gui', ma(1), den='Nhân viên F', chu='chỉ một lần')
        self.tick()
        self.tick()
        self.phieu('NhanvienD', 'tin_gui', ma(1), den='Nhân viên F', chu='chỉ một lần')          # bàn không thấy trả lời nên ghi lại
        self.tick()
        self.assertNotIn('error', self.k('NhanvienD', 'tin_gui', den='Nhân viên F', chu='chỉ một lần', id=ma(1)))       # có mạng nội bộ lại: gửi thẳng
        os.remove(mc.nhan_tin.NT_SO)                                                 # như máy chủ mất sổ phiếu
        mc.nhan_tin.NT.update(mc.nhan_tin.nt_moi(), kho=mc.nhan_tin.NT['kho'])
        self.tick()
        self.assertEqual(self.chu_ve('NhanvienF', 'n:Nhân viên D'), ['chỉ một lần'])
        self.phieu('NhanvienD', 'tin_gui', ma(2), den='Nhân viên F', chu='tin thứ hai')          # ghi lúc mất mạng, tới sau: không mất
        self.tick()
        self.assertEqual(self.chu_ve('NhanvienF', 'n:Nhân viên D'), ['chỉ một lần', 'tin thứ hai'])

    def test_phieu_xau_bi_tu_choi_co_ly_do(self):
        to = self.phieu('NhanvienD', 'tin_gui', ma(1), nd='{"v":1,"loai":"tin_gui","d":{"den":"Nhân viên F","id":"%s","chu":"%s"},"luc":%d}' % (ma(1), 'a' * nt.PHIEU_CO, self.now))
        rac = self.phieu('NhanvienD', 'tin_gui', ma(2), nd='không phải json')
        self.now += 3 * 86400
        cu = self.phieu('NhanvienD', 'tin_gui', ma(3), nd=json.dumps({'v': 1, 'loai': 'tin_gui', 'd': {'den': 'Nhân viên F', 'chu': 'x', 'id': ma(3)}, 'luc': self.now - 3 * 86400}))
        gia = self.phieu('NhanvienE', 'tin_gui', ma(4), den='Nhân viên F', chu='tôi là Nhân viên D đây', tu='Nhân viên D')      # người gửi là chủ thư mục, không theo lời phiếu
        with open(self.hop('NhanvienD', 'tin-gui', 'ten-sai.json'), 'w') as f:
            f.write('{}')
        self.tick()
        tra = self.nhan('NhanvienD')['tra']
        self.assertEqual(sorted(tra), sorted([to, rac, cu]))
        self.assertTrue(all('error' in v for v in tra.values()), tra)
        self.assertEqual([x['tu'] for h in self.nhan('NhanvienF')['ds']['hoi'] for x in h['tin']], ['Nhân viên E'])
        self.assertEqual(list(self.nhan('NhanvienE')['tra']), [gia])

    def test_moi_luot_co_tran_phieu(self):
        with mock.patch.object(nt, 'TOC', (10 ** 6, 60)):
            for i in range(25):
                self.phieu('NhanvienD', 'tin_gui', ma(i), den='Nhân viên F', chu='tin %d' % i)
            self.tick()
            self.assertEqual(len(self.chu_ve('NhanvienF', 'n:Nhân viên D')), nt.PHIEU_LUOT)
            self.tick()
            self.assertEqual(self.chu_ve('NhanvienF', 'n:Nhân viên D'), ['tin %d' % i for i in range(25)])       # đủ, đúng thứ tự bàn ghi

    def test_ban_ngoai_so_do_khong_co_tep(self):
        os.makedirs(os.path.join(self.kho, 'Nhan-vien', 'Khach-la', hop_thu.TEN))
        with mock.patch.object(mc.sep_day, '_cac_ban', return_value=list(t65.CAC_BAN) + ['Khach-la']):
            self.phieu('NhanvienD', 'tin_gui', ma(1), den='Nhân viên F', chu='x')
            self.tick()
        self.assertFalse(os.path.exists(self.hop('Khach-la', 'tin-nhan.json')))
        self.assertTrue(os.path.exists(self.hop('NhanvienE', 'tin-nhan.json')))           # bàn trong sơ đồ có tệp (danh sách người), dù chưa có tin

    def test_do_tre_va_khong_ghi_lai_khi_khong_doi(self):
        self.phieu('NhanvienD', 'tin_gui', ma(1), den='Nhân viên F', chu='x')
        self.tick(them=40)
        tk = mc.nhan_tin.thong_ke(self.now)
        self.assertEqual((tk['tre_max'], tk['tre_tb']), (40, 40))
        m = os.path.getmtime(self.hop('NhanvienF', 'tin-nhan.json'))
        os.utime(self.hop('NhanvienF', 'tin-nhan.json'), (m - 100, m - 100))
        self.tick(them=30)                                                           # không có gì mới: tệp không bị ghi lại (Syncthing không phải chở)
        self.assertEqual(os.path.getmtime(self.hop('NhanvienF', 'tin-nhan.json')), m - 100)

    def test_duong_hop_thu_va_bo_loc_dong_bo(self):
        self.assertIn('tin-nhan.json', mien.KENH_HOP_H)
        self.assertIn('tin-gui', mien.KENH_HOP_B)
        self.assertEqual(mien.kenh_duong('hop', 'tin-gui/1796900000000-' + ma(1) + '.json', 'B'), ['tin-gui', '1796900000000-' + ma(1) + '.json'])
        self.assertIsNone(mien.kenh_duong('hop', 'tin-nhan.json', 'B'))              # tệp của máy chủ: bàn không ghi đè được qua kênh
        self.assertEqual(mien.kenh_duong('hop', 'tin-nhan.json', 'H'), ['tin-nhan.json'])
        self.assertIn('!/_hop-thu/**.json', mien.STIGNORE_BAN)                       # Syncthing chở cả hai nhờ luật có sẵn


class HangRaoTin(unittest.TestCase):
    """Nội dung tin không tới trợ lý AI: tệp tin nhắn trong hộp thư và kho tin nằm trong danh sách cấm đọc của cả hai chế độ hỏi."""

    def test_tro_ly_khong_doc_duoc_tin(self):
        for x in ('_hop-thu/tin-nhan.json)', '_hop-thu/tin-gui/**)', '_DAU-NAO/Nhat-ky/nhan-tin*)'):
            self.assertIn(x, srv.ASK_DENY)
        self.assertIn('Nhat-ky/nhan-tin*', srv.HT_CAM)

    def test_danh_muc_he_thong_khong_ke_kho_tin(self):
        d = tempfile.mkdtemp(prefix='b73-ht-', dir=TMP)
        os.makedirs(os.path.join(d, '_DAU-NAO', 'Nhat-ky'))
        for t in ('nhan-tin.db', 'nhan-tin.db-wal', 'nhan-tin.sao.db', 'nhan-tin-hop.json', 'su-kien.log'):
            with open(os.path.join(d, '_DAU-NAO', 'Nhat-ky', t), 'w') as f:
                f.write('x')
        ten = srv.danh_muc_he_thong(d)
        self.assertTrue(any('su-kien.log' in str(x) for x in ten), ten)
        self.assertFalse(any('nhan-tin' in str(x) for x in ten), ten)


if __name__ == '__main__':
    unittest.main()
