# -*- coding: utf-8 -*-
"""B70: màn Quản lý cho người quyền cao nhất. Quyền (bàn thường bị chặn), số liệu bảng tổng quan đúng với sổ giao việc giả, năm nấc Drive,
các thao tác quản lý đi đúng luật B65 (thu hồi & giao lại, đổi hạn, gấp, nhắc, huỷ), và tin giao_ql qua kênh thật của máy chủ."""
from khung import *  # noqa: F401,F403
from unittest import mock

from thienkhu import giao_nguoi as gn, bang_quan_ly as bql
import test_b65_giao_viec as b65
from test_b65_giao_viec import BAN, T0

NGAY = 86400


class TongQuan(b65.Nen):
    def tq(self, may=None, cho=()):
        return bql.tong_quan(self.so, self.sd, may or {}, list(cho), self.now)

    def test_so_lieu_dung_voi_so_giao_viec(self):
        a = self.g(den='Nhân viên D', han='2026-12-08', khach='Thép A')                 # trễ hạn (hôm nay 09/12)
        b = self.g(den='Nhân viên D', han='2026-12-10')                                 # sắp hạn: ngày làm việc kế tiếp
        c = self.g(den='Nhân viên E', han='2026-12-20')                           # còn xa
        d = self.g(den='Nhân viên E')
        e = self.g(den='Nhân viên F')
        self.b('NhanvienD', a, 'nhan')
        self.b('NhanvienE', c, 'nhan')
        self.b('NhanvienF', e, 'tra', ly_do='không phải việc của tôi')
        self.b('NhanvienE', d, 'nhan')
        self.so['viec'][d]['so_chuyen'] = 2
        r = self.tq(cho=[('NhanvienD', 'HD_A.docx', T0 - 5 * 3600)])
        self.assertEqual(r['chay'], {'tong': 4, 'sap_han': [b], 'tre_han': [a]})
        self.assertEqual(r['can']['cho_nhan'], [b])
        self.assertEqual(r['can']['tra'], [e])
        self.assertEqual(r['can']['chuyen_nhieu'], [d])
        self.assertEqual(r['can']['duyet'], [{'ban': 'NhanvienD', 'nguoi': 'Nhân viên D', 'ten': 'HD_A.docx', 'tu': int(T0 - 5 * 3600)}])
        nvd = next(p for p in r['nguoi'] if p['ten'] == 'Nhân viên D')
        self.assertEqual((nvd['giu'], nvd['gap']['ma'], nvd['gap']['han']), (2, a, '2026-12-08'))      # việc hạn sớm nhất là gấp nhất
        self.assertEqual({x['ma'] for x in r['viec']}, {a, b, c, d, e})
        self.assertEqual(next(x for x in r['viec'] if x['ma'] == a)['khach'], 'Thép A')

    def test_sap_han_qua_chu_nhat(self):
        self.now = time.mktime((2026, 12, 12, 9, 0, 0, 0, 0, -1))               # thứ bảy: ngày làm việc kế tiếp là thứ hai 14/12
        a, b = self.g(den='Nhân viên D', han='2026-12-14'), self.g(den='Nhân viên D', han='2026-12-15')
        self.assertEqual(self.tq()['chay']['sap_han'], [a])
        self.assertNotIn(b, self.tq()['chay']['tre_han'])

    def test_viec_dong_cu_khong_vao_va_gap_dung_dau(self):
        a = self.g(den='Nhân viên D', han='2026-12-20')
        b = self.g(den='Nhân viên D', han='2026-12-25')
        self.b('Admin', b, 'uu_tien', muc='gap')
        self.assertEqual(next(p for p in self.tq()['nguoi'] if p['ten'] == 'Nhân viên D')['gap']['ma'], b)
        self.b('Admin', a, 'huy', ly_do='thôi')
        self.now += 40 * NGAY
        self.assertEqual([x['ma'] for x in self.tq()['viec']], [b])              # việc đã đóng quá 30 ngày thôi hiện

    def test_tung_nguoi_may_va_drive(self):
        may = {'NhanvienD': {'luc': T0 - 60, 'mo': True, 'drive': bql.drive_nac({'drive_cai': True, 'drive_chay': True, 'tai_khoan': [{'khop': True}],
                                                                           'thay_ban': True, 'buoc': 'san-sang'}), 'giup': None},
               'NhanvienE': {'luc': T0 - NGAY, 'mo': False, 'drive': bql.drive_nac({'drive_cai': True, 'drive_chay': False}),
                        'giup': {'luc': int(T0 - 600), 'cau': 'Chưa thấy thư mục công ty.', 'thay': ''}}}
        r = self.tq(may)
        p = {x['ten']: x for x in r['nguoi']}
        self.assertEqual((p['Nhân viên D']['mo'], p['Nhân viên D']['drive']), (True, {'nac': 5, 'nac6': 6, 'ket': '', 'luc': 0}))
        self.assertEqual((p['Nhân viên E']['mo'], p['Nhân viên E']['drive']), (False, {'nac': 1, 'nac6': 1, 'ket': 'chay', 'luc': 0}))
        self.assertFalse(p['Nhân viên F']['co_ban'])                                  # không có trong may: "chưa có Bàn Việc"
        self.assertEqual(r['can']['giup'], [{'nguoi': 'Nhân viên E', 'ban': 'NhanvienE', 'luc': int(T0 - 600), 'cau': 'Chưa thấy thư mục công ty.'}])

    def test_drive_nac(self):
        self.assertIsNone(bql.drive_nac(None))
        self.assertIsNone(bql.drive_nac({'v': 1, 'luong': 'khong-chay', 'ly_do': 'ke-toan'}))
        self.assertEqual(bql.drive_nac({'drive_cai': False}), {'nac': 0, 'nac6': 0, 'ket': 'cai', 'luc': 0})
        self.assertEqual(bql.drive_nac({'drive_cai': True, 'drive_chay': True, 'tai_khoan': [{'khop': False}]}), {'nac': 2, 'nac6': 2, 'ket': 'tai-khoan', 'luc': 0})
        self.assertEqual(bql.drive_nac({'drive_cai': True, 'drive_chay': True, 'tai_khoan': [{'khop': True}], 'thay_ban': True, 'buoc': 'thu-bo'}),
                         {'nac': 4, 'nac6': 5, 'ket': 'thu-bo', 'luc': 0})
        self.assertEqual(bql.drive_nac({'drive_cai': 'co', 'tai_khoan': 'x'})['nac'], 0)          # dữ liệu từ máy nhân viên: sai kiểu là chưa qua


class ThaoTac(b65.Nen):
    """Thao tác quản lý đi đúng luật B65 (tra_loi): người quyền cao nhất làm được thay người giao; bàn thường bị chặn."""
    def test_cao_nhat_khac_lam_thay_nguoi_giao(self):
        ma = self.g(den='Nhân viên D')                                                  # Nhân viên A giao
        self.b('NhanvienD', ma, 'nhan')
        self.b('NhanvienB', ma, 'sua', han='2026-12-18')                            # Nhân viên B (quyền cao nhất) đổi hạn
        v = self.so['viec'][ma]
        self.assertEqual(v['han'], '2026-12-18')
        self.assertTrue(v['sua'])                                               # người làm được báo đọc lại như B65
        self.b('NhanvienB', ma, 'uu_tien', muc='gap')
        self.assertEqual(v['uu_tien'], 'gap')
        self.b('NhanvienB', ma, 'giao_lai', cho='Nhân viên E')
        self.assertEqual((v['den'], v['tt'], v['nhan']), ('Nhân viên E', 'cho', {}))
        self.b('NhanvienB', ma, 'huy', ly_do='khách huỷ')
        self.assertEqual(v['tt'], 'huy')
        self.b('NhanvienB', ma, 'nhac', loi='Việc này đã đóng.')
        self.chiu_mot(ma)

    def test_ban_thuong_bi_chan(self):
        ma = self.g(den='Nhân viên D')
        for lenh, d in (('huy', {'ly_do': 'x'}), ('uu_tien', {'muc': 'gap'}), ('nhac', {}), ('giao_lai', {'cho': 'Nhân viên F'}), ('sua', {'han': '2026-12-30'})):
            self.b('NhanvienD', ma, lenh, loi='Chỉ người giao việc này mới làm được.', **d)
        self.assertEqual(self.so['viec'][ma]['tt'], 'cho')
        self.b('NhanvienB', ma, 'duyet', loi='Chỉ người giao việc này mới làm được.')     # duyệt kết quả việc vẫn chỉ người giao

    def test_nhac_mot_lan_moi_gio_va_nguoi_lam_thay(self):
        ma = self.g(den='Nhân viên D')
        self.b('NhanvienD', ma, 'nhan')
        self.b('Admin', ma, 'nhac', chu='Chiều nay gửi giúp anh')
        v = self.so['viec'][ma]
        self.assertEqual(v['nhac_tay'], {'ai': 'Nhân viên A', 'luc': int(T0), 'chu': 'Chiều nay gửi giúp anh'})
        self.now += 600
        self.b('Admin', ma, 'nhac', loi='Vừa nhắc lúc 09:00. Chờ một lát rồi nhắc lại.')
        x = next(x for x in self.xem('Nhân viên D')['cua_toi'] if x['ma'] == ma)
        self.assertEqual((x['nhac_tay']['chu'], x['uu_tien']), ('Chiều nay gửi giúp anh', ''))
        self.now += 3600
        self.b('Admin', ma, 'nhac')
        self.assertEqual(v['nhac_tay']['chu'], 'Nhắc bạn làm việc này.')
        self.assertEqual([x[2] for x in v['lich']].count('nhac'), 2)

    def test_bam_lai_cung_y_khong_doi(self):
        ma = self.g(den='Nhân viên D')
        self.b('Admin', ma, 'uu_tien', muc='gap')
        self.assertFalse(gn.tra_loi(self.so, self.sd, 'Admin', {}, ma, 'uu_tien', {'muc': 'gap'}, self.now)[2])
        self.b('Admin', ma, 'uu_tien', muc='')
        self.assertEqual(self.so['viec'][ma]['uu_tien'], '')


class QuaKenhQL(b65.QuaKenh):
    def setUp(self):
        super().setUp()
        for x in (mock.patch.object(mc.duyet, 'dv_quyen', return_value={'nhanviend-duyet'}), mock.patch.object(mc.giao_nguoi, '_cho_duyet', return_value=[])):
            x.start()
            self.addCleanup(x.stop)

    def test_quyen_giao_ql(self):
        self.dien_ban()
        self.assertTrue(self.k('Admin', 'giao_ds')['quan_ly'])
        self.assertFalse(self.k('NhanvienD', 'giao_ds')['quan_ly'])
        self.assertEqual(self.k('NhanvienD', 'giao_ql'), {'error': 'Chỉ người quản lý xem được bảng này.'})     # bàn thường bị chặn
        self.assertEqual(self.k('BanLa', 'giao_ql'), {'error': 'Chỉ người quản lý xem được bảng này.'})
        self.assertEqual(self.k('NhanvienD-Duyet', 'giao_ds'), {'bat': False, 'ten': '', 'cao_nhat': False, 'quan_ly': True})   # người duyệt ngoài sơ đồ
        self.assertIn('nguoi', self.k('NhanvienD-Duyet', 'giao_ql'))
        r = self.k('Admin', 'giao_gui', noi_dung='soạn hợp đồng abc', den='Nhân viên D', han='2026-12-01')
        ma = r['ma']
        q = self.k('NhanvienB', 'giao_ql')
        self.assertEqual((q['chay']['tong'], q['chay']['tre_han'], q['can']['cho_nhan']), (1, [ma], [ma]))
        self.assertEqual({p['ten'] for p in q['nguoi']}, set(BAN))
        self.assertNotIn('noi_dung', q['viec'][0])                              # bảng gọn: không chở nội dung dài
        r = self.k('NhanvienB', 'giao_bam', ma=ma, lenh='nhac', chu='gấp nhé')
        self.assertEqual(r['msg'], 'Đã ghi.')
        self.assertEqual(self.k('NhanvienD', 'giao_ds')['cua_toi'][0]['nhac_tay']['chu'], 'gấp nhé')
        self.assertIn('Chỉ người giao', self.k('NhanvienD', 'giao_bam', ma=ma, lenh='huy', ly_do='x')['error'])

    def test_kenh_ban_chuyen_giao_ql(self):
        self.dien_ban()
        code, r = mc.kenh_ban.tin('Admin', {'loai': 'giao_ql', 'd': {}})
        self.assertEqual(code, 200)
        self.assertEqual(set(r), {'can', 'chay', 'nguoi', 'viec', 'luc', 'nhac_duyet', 'cuoi_ngay'})


class NhacHan(b65.Nen):
    """Mục 3: nhắc tự động theo giờ làm, mỗi việc nhiều nhất một lần mỗi ngày; quá hạn nhắc lại mỗi ngày làm việc; gộp nhắc chờ Nhận."""
    def nhac(self, t):
        return [(x[0], x[2]) for x in gn.nhac(self.so, self.sd, {b: t for b in b65.CAC_BAN}, t)]

    def test_qua_han_moi_ngay_mot_lan(self):
        ma = self.g(den='Nhân viên D', han='2026-12-08')
        self.b('NhanvienD', ma, 'nhan')
        self.assertEqual(self.nhac(T0), [(ma, 'qua_han')])
        self.assertEqual(self.nhac(T0 + 3600), [])                                         # cùng ngày: không nhắc lại
        self.assertEqual(self.nhac(time.mktime((2026, 12, 9, 22, 0, 0, 0, 0, -1))), [])     # ngoài giờ làm
        self.assertEqual(self.nhac(T0 + NGAY), [(ma, 'qua_han')])                          # ngày làm việc sau: nhắc lại
        self.assertEqual(self.nhac(time.mktime((2026, 12, 13, 9, 0, 0, 0, 0, -1))), [])     # chủ nhật
        self.assertEqual(self.so['viec'][ma]['nhac']['ngay'], '2026-12-10')

    def test_cho_nhan_va_sap_han_khong_nhac_hai_lan_mot_ngay(self):
        ma = self.g(den='Nhân viên D', han='2026-12-10')                                           # sắp hạn và chưa ai nhận
        r = self.nhac(T0 + 3600)
        self.assertEqual(r, [(ma, 'sap_han')])                                             # ưu tiên sắp hạn, chờ Nhận để mai
        self.assertEqual(self.nhac(T0 + 7200), [])
        self.assertEqual(self.nhac(T0 + NGAY), [(ma, 'cho')])

    def test_sap_han_tinh_qua_chu_nhat(self):
        self.now = time.mktime((2026, 12, 12, 9, 0, 0, 0, 0, -1))                          # thứ bảy
        ma = self.g(den='Nhân viên D', han='2026-12-14')                                           # thứ hai là ngày làm việc kế tiếp
        self.b('NhanvienD', ma, 'nhan')
        self.assertEqual(self.nhac(self.now), [(ma, 'sap_han')])


class NhacDuyet(unittest.TestCase):
    def test_moi_file_moi_ngay_mot_lan(self):
        cho, da = [('NhanvienD', 'HD_A.docx', T0 - 20 * 3600), ('NhanvienE', 'BG.xlsx', T0 - 600)], {}
        self.assertEqual(bql.nhac_duyet(cho, da, T0, 4), [cho[0]])                         # từ 13 giờ hôm trước: 6 giờ làm
        self.assertEqual(bql.nhac_duyet(cho, da, T0 + 3600, 4), [])
        self.assertEqual(bql.duyet_hom_nay(cho, da, T0), [{'ban': 'NhanvienD', 'ten': 'HD_A.docx', 'tu': int(T0 - 20 * 3600)}])
        self.assertEqual(bql.nhac_duyet(cho, da, time.mktime((2026, 12, 9, 20, 0, 0, 0, 0, -1)), 4), [])     # ngoài giờ làm
        self.assertEqual(bql.nhac_duyet(cho, da, T0 + NGAY, 4), cho)                       # hôm sau: nhắc lại cả file mới đủ giờ
        da['cu'] = '2026-11-01'
        bql.nhac_duyet([], da, T0, 4)
        self.assertNotIn('cu', da)


class TomTatNgay(b65.Nen):
    def test_so_va_cau(self):
        a = self.g(den='Nhân viên D', han='2026-12-08')
        self.b('NhanvienD', a, 'nhan')
        x = self.g(den='Nhân viên E')
        self.b('NhanvienE', x, 'nhan')
        self.b('NhanvienE', x, 'xong', ten_tep='KQ.docx')
        self.so['viec'][x]['tt'] = 'xem'
        self.b('Admin', x, 'duyet')
        cu = self.g(den='Nhân viên F')
        self.so['viec'][cu]['luc'] = T0 - 3 * NGAY                                          # giao hôm trước
        tt = bql.tom_tat_ngay(self.so, self.sd, {'NhanvienF': {'giup': {'luc': T0}}}, [('NhanvienD', 'HD.docx', T0)], self.now)
        self.assertEqual(tt['so'], {'xong': 1, 'moi': 2, 'mo': 2, 'tre': 1, 'giup': 2, 'duyet': 1})
        self.assertEqual(tt['ngay'], '2026-12-09')
        chu = '\n'.join(tt['dong'])
        self.assertIn('Xong hôm nay: 1 việc', chu)
        self.assertIn('hạn 08/12', chu)
        self.assertIn('Cần giúp: Nhân viên F (máy cần giúp), Nhân viên D (1 việc trễ).', chu)
        self.assertNotIn('noi_dung', tt)
        self.assertTrue(bql.loi_tom_tat(tt).endswith(tt['dong'][-1]))                      # Claude chỉ nhận các câu đã tính

    def test_giu_14_ngay(self):
        ds = []
        for i in range(20):
            t = T0 + i * NGAY
            ds = bql.giu_tom_tat(ds, {'ngay': datetime.date.fromtimestamp(t).isoformat(), 'dong': [str(i)]}, t)
        self.assertEqual(len(ds), 14)
        self.assertEqual(ds[0]['dong'], ['19'])
        ds = bql.giu_tom_tat(ds, dict(ds[0], dong=['lại']), T0 + 19 * NGAY)                 # cùng ngày thì thay
        self.assertEqual((len(ds), ds[0]['dong']), (14, ['lại']))


class TickQL(b65.QuaKenh):
    """gn_tick: nhắc người duyệt chạy cả khi chưa có việc; tóm tắt lập một lần lúc 17:00 ngày làm việc, chỉ người cao nhất xem được."""
    def setUp(self):
        super().setUp()
        d = tempfile.mkdtemp(prefix='b70-', dir=TMP)
        g = mc.giao_nguoi
        for x in (mock.patch.object(mc.duyet, 'dv_quyen', return_value={'nhanviend'}), mock.patch.object(g, 'GN_TOM_TAT', os.path.join(d, 'tt.json')),
                  mock.patch.object(g, '_cho_duyet', return_value=[('NhanvienD', 'HD_A.docx', T0 - 20 * 3600)]),
                  mock.patch.object(g, '_may', return_value={}), mock.patch.object(g, 'emit')):
            x.start()
            self.addCleanup(x.stop)

    def test_tick(self):
        self.dien_ban()
        g = mc.giao_nguoi
        g.gn_tick(T0)
        g.gn_tick(T0 + 60)
        nhac = [c for c in g.emit.call_args_list if 'chờ duyệt' in c[0][1]]
        self.assertEqual(len(nhac), 1)                                                       # chưa có việc nào vẫn nhắc, và chỉ một lần
        self.assertEqual(g.kenh('NhanvienD', 'giao_ql', {}, T0 + 120)['nhac_duyet'][0]['ten'], 'HD_A.docx')
        self.assertFalse(os.path.exists(g.GN_TOM_TAT))
        chieu = time.mktime((2026, 12, 9, 17, 5, 0, 0, 0, -1))
        g.gn_tick(chieu)
        g.gn_tick(chieu + 60)
        self.assertEqual(len(g.tt_doc()), 1)
        self.assertEqual(g.kenh('Admin', 'giao_ql', {}, chieu)['cuoi_ngay'][0]['ngay'], '2026-12-09')
        self.assertEqual(self.k('NhanvienD', 'giao_ql')['cuoi_ngay'], [])                         # người duyệt không phải cao nhất: không có tóm tắt
        g.gn_tick(time.mktime((2026, 12, 13, 17, 5, 0, 0, 0, -1)))                        # chủ nhật: không lập
        self.assertEqual(len(g.tt_doc()), 1)


class BanViecChoQL(unittest.TestCase):
    """Bàn Việc trên máy chở giao_ql: chỉ hỏi khi máy chủ báo bàn này là người quản lý, giữ bảng cho /api/state."""
    def test_lam_moi(self):
        sys.path.insert(0, os.path.join(GOC, 'tram'))
        import giao_viec
        goi, co = [], [False]

        def gui(loai, d):
            goi.append(loai)
            return {'cua_toi': [], 'quan_ly': co[0]} if loai == 'giao_ds' else {'can': {}, 'chay': {}, 'nguoi': [], 'viec': [], 'luc': 1}
        gv = giao_viec.GiaoViec(tempfile.mkdtemp(prefix='b70-', dir=TMP), gui=gui)
        gv.lam_moi()
        self.assertEqual((goi, gv.xem()['ql']), (['giao_ds'], None))
        co[0] = True
        gv.lam_moi()
        self.assertEqual(goi[1:], ['giao_ds', 'giao_ql'])
        self.assertEqual(gv.xem()['ql']['luc'], 1)
        self.assertIn('giao_ql', giao_viec.LOAI)
        self.assertNotIn('giao_ql', giao_viec.GHI)                              # chỉ đọc: mất mạng thì không xếp hàng



class HuongDanQL(unittest.TestCase):
    """Mục Hướng dẫn "Tôi muốn quản lý công việc của mọi người": đủ các phần chủ yêu cầu, tên nút in đậm có thật trên màn,
    câu thường không quá 20 từ, có ảnh màn thật."""
    PHAN = ('Ai thấy màn này', 'Đọc bốn ô số', 'Đọc bản đồ người', 'Xử lý thẻ Cần bạn quyết', 'Xem việc của một người', 'Đọc bảng việc',
            'Đổi một việc', 'Lọc và tìm việc', 'Công ty tự nhắc', 'Tóm tắt cuối ngày', 'Khi có chuyện phát sinh')

    def setUp(self):
        import re
        self.re = re
        with open(os.path.join(GOC, 'docs', 'huong-dan-ban-viec', '03-quan-ly.md'), encoding='utf-8') as f:
            self.md = f.read()

    def test_du_phan(self):
        self.assertTrue(self.md.startswith('# Tôi muốn quản lý công việc của mọi người\n'))
        self.assertIn('\nvai: quan-ly\n', self.md)
        self.assertEqual(self.re.findall(r'(?m)^## (.+)$', self.md), list(self.PHAN))
        self.assertIn('| Tình huống | Bàn Việc làm gì | Bạn cần làm gì |', self.md)
        for x in ('Nhắc người làm', 'Đổi hạn', 'Giao lại', 'Đặt gấp', 'Bỏ gấp', 'Huỷ việc', 'Bị trả về', 'Chuyển nhiều lần', 'Chưa ai nhận',
                  'Máy cần giúp', 'File chờ duyệt', 'chưa có bàn', '17:00', '14 ngày'):
            self.assertIn(x, self.md)
        self.assertGreaterEqual(len(self.re.findall(r'!\[[^\]]+\]\(anh/ql-[a-z-]+\.webp\)', self.md)), 8)

    def test_nut_in_dam_co_that(self):
        nguon = ''
        for t in ('man/quan-ly.js', 'man/chinh.js', 'man/duyet.js', 'vo.js'):
            with open(os.path.join(HERE, 'src', 'ban-viec', *t.split('/')), encoding='utf-8') as f:
                nguon += f.read()
        dam = set(self.re.findall(r'\*\*([^*]+)\*\*', self.md))
        self.assertGreaterEqual(len(dam), 15)
        for x in dam:
            self.assertIn(x, nguon, 'nút in đậm không có trên màn: ' + x)

    def test_cau_ngan(self):
        for d in self.md.split('\n'):
            if d and not d.startswith(('Kỹ thuật:', '|', '![', 'nhom: ', 'vai: ')):
                d = self.re.sub(r'^(?:- |\d+\. |#+ )', '', d).replace('**', '')
                for cau in self.re.split(r'(?<=[.?!:;]) ', d):
                    self.assertLessEqual(len(cau.split()), 20, cau)


if __name__ == '__main__':
    unittest.main()
