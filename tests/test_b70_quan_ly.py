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
        a = self.g(den='NhanvienD', han='2026-12-08', khach='Thép A')                 # trễ hạn (hôm nay 09/12)
        b = self.g(den='NhanvienD', han='2026-12-10')                                 # sắp hạn: ngày làm việc kế tiếp
        c = self.g(den='Nhân viên E', han='2026-12-20')                           # còn xa
        d = self.g(den='Nhân viên E')
        e = self.g(den='Cường')
        self.b('NhanvienD', a, 'nhan')
        self.b('NhanvienE', c, 'nhan')
        self.b('Cuong', e, 'tra', ly_do='không phải việc của tôi')
        self.b('NhanvienE', d, 'nhan')
        self.so['viec'][d]['so_chuyen'] = 2
        r = self.tq(cho=[('NhanvienD', 'HD_A.docx', T0 - 5 * 3600)])
        self.assertEqual(r['chay'], {'tong': 4, 'sap_han': [b], 'tre_han': [a]})
        self.assertEqual(r['can']['cho_nhan'], [b])
        self.assertEqual(r['can']['tra'], [e])
        self.assertEqual(r['can']['chuyen_nhieu'], [d])
        self.assertEqual(r['can']['duyet'], [{'ban': 'NhanvienD', 'nguoi': 'NhanvienD', 'ten': 'HD_A.docx', 'tu': int(T0 - 5 * 3600)}])
        lan = next(p for p in r['nguoi'] if p['ten'] == 'NhanvienD')
        self.assertEqual((lan['giu'], lan['gap']['ma'], lan['gap']['han']), (2, a, '2026-12-08'))      # việc hạn sớm nhất là gấp nhất
        self.assertEqual({x['ma'] for x in r['viec']}, {a, b, c, d, e})
        self.assertEqual(next(x for x in r['viec'] if x['ma'] == a)['khach'], 'Thép A')

    def test_sap_han_qua_chu_nhat(self):
        self.now = time.mktime((2026, 12, 12, 9, 0, 0, 0, 0, -1))               # thứ bảy: ngày làm việc kế tiếp là thứ hai 14/12
        a, b = self.g(den='NhanvienD', han='2026-12-14'), self.g(den='NhanvienD', han='2026-12-15')
        self.assertEqual(self.tq()['chay']['sap_han'], [a])
        self.assertNotIn(b, self.tq()['chay']['tre_han'])

    def test_viec_dong_cu_khong_vao_va_gap_dung_dau(self):
        a = self.g(den='NhanvienD', han='2026-12-20')
        b = self.g(den='NhanvienD', han='2026-12-25')
        self.b('Admin', b, 'uu_tien', muc='gap')
        self.assertEqual(next(p for p in self.tq()['nguoi'] if p['ten'] == 'NhanvienD')['gap']['ma'], b)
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
        self.assertEqual((p['NhanvienD']['mo'], p['NhanvienD']['drive']), (True, {'nac': 5, 'ket': ''}))
        self.assertEqual((p['Nhân viên E']['mo'], p['Nhân viên E']['drive']), (False, {'nac': 1, 'ket': 'chay'}))
        self.assertFalse(p['Cường']['co_ban'])                                  # không có trong may: "chưa có Bàn Việc"
        self.assertEqual(r['can']['giup'], [{'nguoi': 'Nhân viên E', 'ban': 'NhanvienE', 'luc': int(T0 - 600), 'cau': 'Chưa thấy thư mục công ty.'}])

    def test_drive_nac(self):
        self.assertIsNone(bql.drive_nac(None))
        self.assertIsNone(bql.drive_nac({'v': 1, 'luong': 'khong-chay', 'ly_do': 'ke-toan'}))
        self.assertEqual(bql.drive_nac({'drive_cai': False}), {'nac': 0, 'ket': 'cai'})
        self.assertEqual(bql.drive_nac({'drive_cai': True, 'drive_chay': True, 'tai_khoan': [{'khop': False}]}), {'nac': 2, 'ket': 'tai-khoan'})
        self.assertEqual(bql.drive_nac({'drive_cai': True, 'drive_chay': True, 'tai_khoan': [{'khop': True}], 'thay_ban': True, 'buoc': 'thu-bo'}),
                         {'nac': 4, 'ket': 'thu-bo'})
        self.assertEqual(bql.drive_nac({'drive_cai': 'co', 'tai_khoan': 'x'})['nac'], 0)          # dữ liệu từ máy nhân viên: sai kiểu là chưa qua


class ThaoTac(b65.Nen):
    """Thao tác quản lý đi đúng luật B65 (tra_loi): người quyền cao nhất làm được thay người giao; bàn thường bị chặn."""
    def test_cao_nhat_khac_lam_thay_nguoi_giao(self):
        ma = self.g(den='NhanvienD')                                                  # Nhân viên A giao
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
        ma = self.g(den='NhanvienD')
        for lenh, d in (('huy', {'ly_do': 'x'}), ('uu_tien', {'muc': 'gap'}), ('nhac', {}), ('giao_lai', {'cho': 'Cường'}), ('sua', {'han': '2026-12-30'})):
            self.b('NhanvienD', ma, lenh, loi='Chỉ người giao việc này mới làm được.', **d)
        self.assertEqual(self.so['viec'][ma]['tt'], 'cho')
        self.b('NhanvienB', ma, 'duyet', loi='Chỉ người giao việc này mới làm được.')     # duyệt kết quả việc vẫn chỉ người giao

    def test_nhac_mot_lan_moi_gio_va_nguoi_lam_thay(self):
        ma = self.g(den='NhanvienD')
        self.b('NhanvienD', ma, 'nhan')
        self.b('Admin', ma, 'nhac', chu='Chiều nay gửi giúp anh')
        v = self.so['viec'][ma]
        self.assertEqual(v['nhac_tay'], {'ai': 'Nhân viên A', 'luc': int(T0), 'chu': 'Chiều nay gửi giúp anh'})
        self.now += 600
        self.b('Admin', ma, 'nhac', loi='Vừa nhắc lúc 09:00. Chờ một lát rồi nhắc lại.')
        x = next(x for x in self.xem('NhanvienD')['cua_toi'] if x['ma'] == ma)
        self.assertEqual((x['nhac_tay']['chu'], x['uu_tien']), ('Chiều nay gửi giúp anh', ''))
        self.now += 3600
        self.b('Admin', ma, 'nhac')
        self.assertEqual(v['nhac_tay']['chu'], 'Nhắc bạn làm việc này.')
        self.assertEqual([x[2] for x in v['lich']].count('nhac'), 2)

    def test_bam_lai_cung_y_khong_doi(self):
        ma = self.g(den='NhanvienD')
        self.b('Admin', ma, 'uu_tien', muc='gap')
        self.assertFalse(gn.tra_loi(self.so, self.sd, 'Admin', {}, ma, 'uu_tien', {'muc': 'gap'}, self.now)[2])
        self.b('Admin', ma, 'uu_tien', muc='')
        self.assertEqual(self.so['viec'][ma]['uu_tien'], '')


class QuaKenhQL(b65.QuaKenh):
    def setUp(self):
        super().setUp()
        for x in (mock.patch.object(mc.duyet, 'dv_quyen', return_value={'lan-duyet'}), mock.patch.object(mc.giao_nguoi, '_cho_duyet', return_value=[])):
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
        r = self.k('Admin', 'giao_gui', noi_dung='soạn hợp đồng abc', den='NhanvienD', han='2026-12-01')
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
        self.assertEqual(set(r), {'can', 'chay', 'nguoi', 'viec', 'luc'})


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


if __name__ == '__main__':
    unittest.main()
